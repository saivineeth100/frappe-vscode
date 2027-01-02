import assert from 'node:assert/strict';
import * as cp from 'node:child_process';
import * as fs from 'node:fs';
import * as path from 'node:path';
import test from 'node:test';
import { pathToFileURL } from 'node:url';
import { NOTEBOOK_TABLE_MIME, NotebookTableShape, type NotebookTablePayload } from '../../src/notebook/tablePayload.ts';
import { REPO_ROOT } from '../_helpers/paths.ts';

/**
 * Minimal in-memory DOM shim sufficient to exercise the compiled ESM
 * `dist/notebook-renderer/renderer.js` bundle inside Node without jsdom.
 * Fails loudly if the renderer ever touches `innerHTML` or `outerHTML`.
 */
class FakeNode {
    public readonly childNodes: FakeNode[] = [];
    public parentNode: FakeNode | null = null;
    private rawText = '';

    public get textContent(): string {
        if (this.childNodes.length === 0) {
            return this.rawText;
        }
        return this.rawText + this.childNodes.map((c) => c.textContent).join('');
    }

    public set textContent(value: string) {
        this.childNodes.length = 0;
        this.rawText = String(value ?? '');
    }

    public appendChild<T extends FakeNode>(child: T): T {
        child.parentNode = this;
        this.childNodes.push(child);
        return child;
    }

    public replaceChildren(...nodes: FakeNode[]): void {
        this.childNodes.length = 0;
        this.rawText = '';
        for (const n of nodes) {
            this.appendChild(n);
        }
    }
}

class FakeElement extends FakeNode {
    public readonly tagName: string;
    public readonly namespaceURI: string | undefined;
    public readonly attributes = new Map<string, string>();
    public readonly listeners = new Map<string, Array<() => void>>();
    public className = '';
    public type = '';
    public placeholder = '';
    public value = '';
    public title = '';
    public colSpan = 1;
    public checked = false;
    public disabled = false;
    public selected = false;
    public shadowRoot: FakeShadowRoot | null = null;

    constructor(tagName: string, namespaceURI?: string) {
        super();
        this.tagName = tagName.toLowerCase();
        this.namespaceURI = namespaceURI;
    }

    public set innerHTML(_val: string) {
        throw new Error('Security violation: notebook renderer must never write innerHTML');
    }

    public set outerHTML(_val: string) {
        throw new Error('Security violation: notebook renderer must never write outerHTML');
    }

    public setAttribute(name: string, val: string): void {
        this.attributes.set(name, String(val));
    }

    public getAttribute(name: string): string | undefined {
        return this.attributes.get(name);
    }

    public addEventListener(event: string, fn: () => void): void {
        const list = this.listeners.get(event) ?? [];
        list.push(fn);
        this.listeners.set(event, list);
    }

    public dispatch(event: string): void {
        for (const fn of this.listeners.get(event) ?? []) {
            fn();
        }
    }

    public click(): void {
        this.dispatch('click');
    }

    public focus(): void {}
    public setSelectionRange(): void {}

    public attachShadow(_init: { mode: 'open' | 'closed' }): FakeShadowRoot {
        this.shadowRoot = new FakeShadowRoot();
        return this.shadowRoot;
    }

    public querySelectorAll(predicate: (el: FakeElement) => boolean): FakeElement[] {
        const results: FakeElement[] = [];
        const walk = (node: FakeNode) => {
            for (const child of node.childNodes) {
                if (child instanceof FakeElement) {
                    if (predicate(child)) {
                        results.push(child);
                    }
                    walk(child);
                }
            }
        };
        walk(this);
        return results;
    }
}

class FakeShadowRoot extends FakeNode {
    public adoptedStyleSheets: unknown[] = [];

    public querySelector(selector: string): FakeElement | null {
        if (selector === 'input[type="search"]') {
            return this.findAll((e) => e.tagName === 'input' && e.type === 'search')[0] ?? null;
        }
        return null;
    }

    public findAll(predicate: (el: FakeElement) => boolean): FakeElement[] {
        const results: FakeElement[] = [];
        const walk = (node: FakeNode) => {
            for (const child of node.childNodes) {
                if (child instanceof FakeElement) {
                    if (predicate(child)) {
                        results.push(child);
                    }
                    walk(child);
                }
            }
        };
        walk(this);
        return results;
    }
}

interface RendererModule {
    activate(): {
        renderOutputItem(item: { id: string; mime: string; json(): unknown }, el: HTMLElement): void;
    };
}

function installFakeDom(clipboardWrites: string[]): () => void {
    const prevDocument = Object.getOwnPropertyDescriptor(globalThis, 'document');
    const prevWindow = Object.getOwnPropertyDescriptor(globalThis, 'window');
    const prevNavigator = Object.getOwnPropertyDescriptor(globalThis, 'navigator');
    const prevStyleSheet = Object.getOwnPropertyDescriptor(globalThis, 'CSSStyleSheet');

    const fakeDoc = {
        createElement: (tag: string) => new FakeElement(tag),
        createElementNS: (ns: string, tag: string) => new FakeElement(tag, ns),
    };
    const fakeWin = {
        setTimeout: (fn: () => void, _ms?: number) => {
            fn();
            return 1;
        },
        clearTimeout: (_id: number) => {},
    };
    const fakeNav = {
        clipboard: {
            writeText: async (text: string) => {
                clipboardWrites.push(text);
            },
        },
    };
    class FakeStyleSheet {
        public css = '';
        public replaceSync(css: string): void {
            this.css = css;
        }
    }

    Object.defineProperty(globalThis, 'document', { value: fakeDoc, configurable: true, writable: true });
    Object.defineProperty(globalThis, 'window', { value: fakeWin, configurable: true, writable: true });
    Object.defineProperty(globalThis, 'navigator', { value: fakeNav, configurable: true, writable: true });
    Object.defineProperty(globalThis, 'CSSStyleSheet', { value: FakeStyleSheet, configurable: true, writable: true });

    return () => {
        if (prevDocument) {
            Object.defineProperty(globalThis, 'document', prevDocument);
        } else {
            delete (globalThis as Record<string, unknown>).document;
        }
        if (prevWindow) {
            Object.defineProperty(globalThis, 'window', prevWindow);
        } else {
            delete (globalThis as Record<string, unknown>).window;
        }
        if (prevNavigator) {
            Object.defineProperty(globalThis, 'navigator', prevNavigator);
        } else {
            delete (globalThis as Record<string, unknown>).navigator;
        }
        if (prevStyleSheet) {
            Object.defineProperty(globalThis, 'CSSStyleSheet', prevStyleSheet);
        } else {
            delete (globalThis as Record<string, unknown>).CSSStyleSheet;
        }
    };
}

function findButtonByText(shadow: FakeShadowRoot, label: string): FakeElement {
    const match = shadow.findAll((el) => el.tagName === 'button' && el.textContent === label)[0];
    assert.ok(match, `Expected button "${label}" to exist`);
    return match;
}

function ensureRendererBundle(entryPath: string): void {
    if (fs.existsSync(entryPath)) {
        return;
    }
    const webpackCli = path.join(REPO_ROOT, 'node_modules', 'webpack-cli', 'bin', 'cli.js');
    cp.execFileSync(
        process.execPath,
        [
            webpackCli,
            '--mode',
            'production',
            '--config',
            path.join(REPO_ROOT, 'webpack.config.js'),
            '--config-name',
            'notebook-renderer',
        ],
        { cwd: REPO_ROOT, stdio: 'pipe' },
    );
}

test('package.json contributes notebookRenderer pointing to built zero-messaging ESM bundle', () => {
    const pkg = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'package.json'), 'utf8')) as {
        contributes: {
            notebookRenderer?: Array<{
                id: string;
                entrypoint: string;
                mimeTypes: string[];
                requiresMessaging?: string;
            }>;
        };
    };
    const renderers = pkg.contributes.notebookRenderer ?? [];
    const tableRenderer = renderers.find((r) => r.id === 'frappe-vscode.table-renderer');
    assert.ok(tableRenderer, 'Expected frappe-vscode.table-renderer in contributes.notebookRenderer');
    assert.deepEqual(tableRenderer.mimeTypes, [NOTEBOOK_TABLE_MIME]);
    assert.equal(tableRenderer.requiresMessaging, 'never');
    const entryPath = path.join(REPO_ROOT, tableRenderer.entrypoint);
    ensureRendererBundle(entryPath);
    assert.ok(fs.existsSync(entryPath), `Built renderer bundle missing at ${entryPath}`);
});

test('renderer bundle renders interactive table, guards XSS, sorts, filters, paginates, opens drawer, copies CSV/JSON/MD, and renders SVG charts', async () => {
    const rendererPath = path.join(REPO_ROOT, 'dist', 'notebook-renderer', 'renderer.js');
    ensureRendererBundle(rendererPath);
    assert.ok(fs.existsSync(rendererPath), 'dist/notebook-renderer/renderer.js must be built before DOM test');
    const clipboardWrites: string[] = [];
    const restoreDom = installFakeDom(clipboardWrites);

    try {
        const mod = (await import(pathToFileURL(rendererPath).href)) as RendererModule;
        const renderer = mod.activate();

        // 1. Malformed JSON / invalid schema handled inertly without throwing or attaching XSS.
        const badHost = new FakeElement('div');
        renderer.renderOutputItem(
            {
                id: 'bad-1',
                mime: NOTEBOOK_TABLE_MIME,
                json: () => {
                    throw new Error('corrupt');
                },
            },
            badHost as unknown as HTMLElement,
        );
        assert.ok(badHost.textContent.includes('Invalid Frappe table'));

        const badSchemaHost = new FakeElement('div');
        renderer.renderOutputItem(
            { id: 'bad-2', mime: NOTEBOOK_TABLE_MIME, json: () => ({ version: 99 }) },
            badSchemaHost as unknown as HTMLElement,
        );
        assert.ok(badSchemaHost.textContent.includes('Unsupported Frappe table'));

        // 2. Empty table state
        const emptyHost = new FakeElement('div');
        const emptyPayload: NotebookTablePayload = {
            version: 1,
            shape: NotebookTableShape.Records,
            columns: [],
            rows: [],
            totalRows: 0,
            truncated: false,
        };
        renderer.renderOutputItem(
            { id: 'empty-1', mime: NOTEBOOK_TABLE_MIME, json: () => emptyPayload },
            emptyHost as unknown as HTMLElement,
        );
        assert.ok(emptyHost.shadowRoot!.textContent.includes('Empty result set'));

        // 3. Full table with 30 rows (triggers pagination), hostile HTML string, truncation badge, numeric column
        const rows = Array.from({ length: 30 }, (_, i) => [
            `INV-${String(i + 1).padStart(2, '0')}`,
            (30 - i) * 10,
            i === 0 ? `<script>alert(1)</script> ${'long'.repeat(60)}` : `note-${i}`,
        ]);
        const payload: NotebookTablePayload = {
            version: 1,
            shape: NotebookTableShape.Records,
            title: 'Invoices',
            columns: [
                { name: 'name', inferredType: 'string' },
                { name: 'amount', inferredType: 'number' },
                { name: 'note', inferredType: 'string' },
            ],
            rows,
            totalRows: 600,
            truncated: true,
            truncationReason: 'row_limit',
        };

        const host = new FakeElement('div');
        renderer.renderOutputItem(
            { id: 'tbl-1', mime: NOTEBOOK_TABLE_MIME, json: () => payload },
            host as unknown as HTMLElement,
        );
        const shadow = host.shadowRoot!;
        assert.equal(shadow.adoptedStyleSheets.length, 1, 'Shadow DOM stylesheet must be attached');
        assert.ok(shadow.textContent.includes('Invoices'));
        assert.ok(shadow.textContent.includes('Truncated (row cap)'));
        assert.ok(shadow.textContent.includes('Page 1 / 2'));
        assert.ok(shadow.textContent.includes('<script>alert(1)</script>'), 'Hostile markup must render as inert text');

        // Sort ascending by amount (second header) -> smallest row (INV-30, amount=10) moves first
        const headers = shadow.findAll((el) => el.tagName === 'th');
        assert.equal(headers.length, 3);
        headers[1].click();
        assert.ok(headers[1].textContent.includes('amount'));
        const firstBodyRowAfterAsc = shadow.findAll((el) => el.tagName === 'tbody')[0].childNodes[0] as FakeElement;
        assert.ok(firstBodyRowAfterAsc.textContent.includes('INV-30'));

        // Click row to open Row Detail Drawer showing full untruncated text
        firstBodyRowAfterAsc.click();
        assert.ok(shadow.textContent.includes('Row #30 Details'));
        findButtonByText(shadow, 'Close').click();
        assert.ok(!shadow.textContent.includes('Row #30 Details'));

        // Switch to page 2 and verify INV-01 (amount=300) appears
        findButtonByText(shadow, 'Next').click();
        assert.ok(shadow.textContent.includes('Page 2 / 2'));
        assert.ok(shadow.textContent.includes('INV-01'));

        // Column visibility toggle hides `note`, blocks hiding the last column
        findButtonByText(shadow, 'Columns').click();
        const checkboxes = shadow.findAll((el) => el.tagName === 'input' && el.type === 'checkbox');
        assert.equal(checkboxes.length, 3);
        checkboxes[2].dispatch('change');
        assert.equal(shadow.findAll((el) => el.tagName === 'th').length, 2, 'Expected note column hidden');

        // Live search filters rows across all values
        const search = shadow.querySelector('input[type="search"]')!;
        search.value = 'alert(1)';
        search.dispatch('input');
        assert.ok(shadow.textContent.includes('1 / 30 rows'));
        search.value = '';
        search.dispatch('input');

        // Copy CSV / JSON / MD buttons
        findButtonByText(shadow, 'CSV').click();
        findButtonByText(shadow, 'Copy JSON').click();
        findButtonByText(shadow, 'MD').click();
        await Promise.resolve();
        assert.equal(clipboardWrites.length, 3);
        assert.ok(clipboardWrites[0].startsWith('name,amount,note'));
        assert.ok(clipboardWrites[1].includes('"INV-01"'));
        assert.ok(clipboardWrites[2].includes('| name | amount | note |'));
        assert.ok(clipboardWrites[2].includes('&lt;script&gt;'));

        // Chart mode renders pure SVG Bar chart, then Line chart with <title> tooltips
        findButtonByText(shadow, 'Chart').click();
        const barSvgs = shadow.findAll((el) => el.tagName === 'svg');
        assert.equal(barSvgs.length, 1);
        assert.equal(
            shadow.findAll((el) => el.tagName === 'rect').length,
            30,
            'Expected 30 SVG bars for 30 numeric rows',
        );
        assert.equal(shadow.findAll((el) => el.tagName === 'title').length, 30);

        findButtonByText(shadow, 'Line').click();
        assert.equal(shadow.findAll((el) => el.tagName === 'path').length, 1);
        assert.equal(shadow.findAll((el) => el.tagName === 'circle').length, 30);

        // JSON mode renders pretty-printed <pre>
        findButtonByText(shadow, 'JSON').click();
        const pre = shadow.findAll((el) => el.tagName === 'pre')[0];
        assert.ok(pre && pre.textContent.includes('"INV-01"'));

        // Key-value shape uses fn-kv-table class
        const kvHost = new FakeElement('div');
        const kvPayload: NotebookTablePayload = {
            version: 1,
            shape: NotebookTableShape.KeyValue,
            columns: [
                { name: 'key', inferredType: 'string' },
                { name: 'value', inferredType: 'string' },
            ],
            rows: [
                ['name', 'TODO-1'],
                ['status', 'Open'],
            ],
            totalRows: 2,
            truncated: false,
        };
        renderer.renderOutputItem(
            { id: 'kv-1', mime: NOTEBOOK_TABLE_MIME, json: () => kvPayload },
            kvHost as unknown as HTMLElement,
        );
        assert.ok(
            kvHost.shadowRoot!.findAll((el) => el.tagName === 'table' && el.className.includes('fn-kv-table'))
                .length === 1,
        );
    } finally {
        restoreDom();
    }
});

test('notebook renderer sources stay strictly inert (no innerHTML, eval, Function, or fetch)', () => {
    for (const file of ['renderer.ts', 'renderCore.ts']) {
        const src = fs.readFileSync(path.join(REPO_ROOT, 'typescript', 'webview', 'notebook-renderer', file), 'utf8');
        for (const forbidden of ['innerHTML', 'outerHTML', 'insertAdjacentHTML', 'eval(', 'new Function', 'fetch(']) {
            assert.ok(!src.includes(forbidden), `${file} must not use ${forbidden}`);
        }
    }
});

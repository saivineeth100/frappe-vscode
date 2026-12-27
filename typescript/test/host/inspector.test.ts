import assert from 'node:assert/strict';
import test from 'node:test';
import { renderDocTypeInspectorHtml, type DocTypeInspectorPayload } from '../../src/views/doctype_inspector_html.ts';
import { createWebviewPanelOptions } from '../../src/views/webview_session.ts';

test('F063 5-Tab DocType Inspector enforces retainContextWhenHidden=false, strict CSP, escaping, and explicit F069 handoff', () => {
    const opts = createWebviewPanelOptions();
    assert.equal(opts.retainContextWhenHidden, false);

    const payload: DocTypeInspectorPayload = {
        doctype: 'Sales Invoice <script>alert(1)</script>',
        app_name: 'erpnext',
        module: 'Selling',
        read_only_static: true,
        tabs: {
            fields: [
                {
                    fieldname: 'customer',
                    fieldtype: 'Link',
                    label: 'Customer',
                    options: 'Customer',
                    reqd: true,
                    is_custom: false,
                    source_app: 'erpnext',
                },
            ],
            property_overrides: 0,
            hooks: {
                doc_events: [],
                override_doctype_class: [],
                client_scripts: [],
                permission_hooks: [],
                has_ambiguous_chain: false,
            },
            files: [{ label: 'Schema JSON', path: '/bench/apps/erpnext/sales_invoice.json' }],
            tests: [],
            graph: {
                root: 'Sales Invoice',
                nodes: [{ id: 'Customer', app: 'erpnext', module: 'Selling' }],
                edges: [{ from: 'Sales Invoice', to: 'Customer', fieldname: 'customer', fieldtype: 'Link' }],
                truncated: false,
            },
        },
    };

    const html = renderDocTypeInspectorHtml(payload, 'vscode-webview:');
    assert.match(html, /script-src 'nonce-[A-Za-z0-9+/=]+'/);
    assert.ok(!html.includes('<script>alert(1)</script>'), 'XSS payload must be escaped');
    assert.match(html, /role="tablist"/);
    assert.match(html, /id="tab-fields"[^>]*role="tabpanel"/);
    assert.match(html, /id="tab-hooks"[^>]*role="tabpanel"/);
    assert.match(html, /id="tab-files"[^>]*role="tabpanel"/);
    assert.match(html, /id="tab-tests"[^>]*role="tabpanel"/);
    assert.match(html, /id="tab-graph"[^>]*role="tabpanel"/);
    assert.match(html, /aria-selected/);
    assert.match(html, /ArrowRight/);
    assert.match(html, /compareSiteMetadata/);
    assert.match(html, /vscode\.getState\(\)/);
});

test('SLA-4 zero retainContextWhenHidden: true anywhere in typescript/src and apps_webview.ts is retired', async () => {
    const fs = await import('node:fs');
    const path = await import('node:path');
    const srcRoot = path.resolve(process.cwd(), 'typescript', 'src');
    const offenders: string[] = [];

    const frappeAppsOffenders: string[] = [];
    const walk = (dir: string) => {
        for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
            const full = path.join(dir, entry.name);
            if (entry.isDirectory()) {
                walk(full);
            } else if (entry.name.endsWith('.ts')) {
                const content = fs.readFileSync(full, 'utf8');
                if (/retainContextWhenHidden\s*:\s*true/.test(content)) {
                    offenders.push(path.relative(srcRoot, full));
                }
                if (content.includes('frappe_apps')) {
                    frappeAppsOffenders.push(path.relative(srcRoot, full));
                }
            }
        }
    };
    walk(srcRoot);
    assert.deepEqual(offenders, [], `Found forbidden retainContextWhenHidden: true in ${offenders.join(', ')}`);
    assert.deepEqual(
        frappeAppsOffenders,
        [],
        `Found retired frappe_apps references in typescript/src/: ${frappeAppsOffenders.join(', ')}`,
    );
    assert.equal(
        fs.existsSync(path.join(srcRoot, 'views', 'apps_webview.ts')),
        false,
        'Legacy apps_webview.ts must be retired',
    );
    const pkg = fs.readFileSync(path.resolve(process.cwd(), 'package.json'), 'utf8');
    assert.equal(pkg.includes('frappe_apps'), false, 'package.json must not reference retired frappe_apps view');
});

test('F015 paginated explorer loader follows nextCursor without calling legacy dataType: app', async () => {
    const { loadAllPaginatedItems } = await import('../../src/explorer/frappeExplorerCore.ts');
    const seenRequests: Array<{ dataType: string; cursor?: string }> = [];
    const items = await loadAllPaginatedItems<{ name: string }>(
        async (req) => {
            seenRequests.push(req);
            if (!req.cursor) {
                return { items: [{ name: 'a' }, { name: 'b' }], nextCursor: 'c2' };
            }
            return { items: [{ name: 'c' }], nextCursor: null };
        },
        { dataType: 'app-summary' },
    );

    assert.deepEqual(
        items.map((i) => i.name),
        ['a', 'b', 'c'],
    );
    assert.equal(seenRequests.length, 2);
    assert.equal(seenRequests[0].dataType, 'app-summary');
    assert.equal(seenRequests[1].cursor, 'c2');
});

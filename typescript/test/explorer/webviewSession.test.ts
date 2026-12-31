import assert from 'node:assert/strict';
import test from 'node:test';
import {
    MAX_ACTIVE_WEBVIEWS,
    MAX_WEBVIEW_DTO_BYTES,
    MAX_WEBVIEW_INGRESS_BYTES,
    WebviewRegistry,
    WebviewSession,
    buildStrictCsp,
    createWebviewPanelOptions,
    escapeHtml,
    validateClosedMessage,
} from '../../src/views/webview_session.ts';
import { renderDocTypeInspectorHtml, type DocTypeInspectorPayload } from '../../src/views/doctype_inspector_html.ts';

test('buildStrictCsp generates nonce-based CSP and escapeHtml neutralizes markup', () => {
    const { nonce, csp } = buildStrictCsp('vscode-webview://abc');
    assert.ok(nonce.length >= 16);
    assert.ok(csp.includes("default-src 'none'"));
    assert.ok(csp.includes(`script-src 'nonce-${nonce}'`));
    assert.ok(csp.includes('style-src vscode-webview://abc'));
    assert.ok(!csp.includes('unsafe-eval'));

    const escaped = escapeHtml(`<script>alert("x" & 'y')</script>`);
    assert.equal(escaped, '&lt;script&gt;alert(&quot;x&quot; &amp; &#39;y&#39;)&lt;/script&gt;');
});

test('createWebviewPanelOptions enforces retainContextWhenHidden === false (SLA-4)', () => {
    const opts = createWebviewPanelOptions();
    assert.equal(opts.retainContextWhenHidden, false);
    assert.equal(opts.enableScripts, true);
});

test('validateClosedMessage accepts allowlisted typed messages and rejects unknown or oversized payloads', () => {
    const allowed = new Set(['refresh', 'selectSite', 'action']);
    const valid = validateClosedMessage({ type: 'refresh', generation: 2 }, allowed);
    assert.equal(valid.ok, true);
    assert.equal(valid.message?.type, 'refresh');

    const unknown = validateClosedMessage({ type: 'evalArbitraryShell' }, allowed);
    assert.equal(unknown.ok, false);

    const malformed = validateClosedMessage('not-an-object', allowed);
    assert.equal(malformed.ok, false);
});

test('WebviewSession discards stale generations, cancels in-flight reads on hide/dispose, and enforces 4 MiB DTO cap', async () => {
    const posted: unknown[] = [];
    const session = new WebviewSession({
        viewId: 'bench-dashboard',
        allowedMessageTypes: ['refresh'],
        postMessage: (msg) => {
            posted.push(msg);
            return true;
        },
    });

    const gen1 = session.nextGeneration();
    const signal1 = session.createReadSignal();
    assert.equal(signal1.aborted, false);

    // Posting with current generation succeeds
    const ok1 = session.postProjection(gen1, { type: 'state', items: [1, 2, 3] });
    assert.equal(ok1.status, 'posted');
    assert.equal(posted.length, 1);

    // Next generation invalidates gen1 and aborts previous in-flight read signal
    const gen2 = session.nextGeneration();
    assert.equal(signal1.aborted, true);
    const stale = session.postProjection(gen1, { type: 'state', items: ['late'] });
    assert.equal(stale.status, 'stale');
    assert.equal(posted.length, 1);

    // Oversized DTO (> 4 MiB) is rejected
    const oversized = session.postProjection(gen2, { blob: 'x'.repeat(MAX_WEBVIEW_DTO_BYTES + 16) });
    assert.equal(oversized.status, 'oversized');
    assert.equal(posted.length, 1);

    // Hide cancels active read signal without throwing
    const signal2 = session.createReadSignal();
    session.handleVisibilityChange(false);
    assert.equal(signal2.aborted, true);

    // Dispose cleans up registered disposables and blocks further posts
    let cleaned = false;
    session.registerDisposable({
        dispose() {
            cleaned = true;
        },
    });
    session.dispose();
    assert.equal(cleaned, true);
    const afterDispose = session.postProjection(gen2, { type: 'state' });
    assert.equal(afterDispose.status, 'disposed');
});

test('WebviewRegistry enforces MAX_ACTIVE_WEBVIEWS (8) per host', () => {
    assert.equal(MAX_ACTIVE_WEBVIEWS, 8);
    const registry = new WebviewRegistry(2);
    const s1 = new WebviewSession({ viewId: 'v1', allowedMessageTypes: [], postMessage: () => true });
    const s2 = new WebviewSession({ viewId: 'v2', allowedMessageTypes: [], postMessage: () => true });
    const s3 = new WebviewSession({ viewId: 'v3', allowedMessageTypes: [], postMessage: () => true });

    registry.register(s1);
    registry.register(s2);
    assert.throws(() => registry.register(s3), /active webview limit/i);

    s1.dispose();
    registry.unregister('v1');
    registry.register(s3);
    assert.equal(registry.activeCount, 2);
});

test('validateClosedMessage rejects extra top-level keys and oversized ingress payloads', () => {
    const allowed = new Set(['refresh', 'openFile']);
    const valid = validateClosedMessage({ type: 'refresh', generation: 2, payload: { tab: 'fields' } }, allowed);
    assert.equal(valid.ok, true);

    const extraKey = validateClosedMessage({ type: 'refresh', malicious: true }, allowed);
    assert.equal(extraKey.ok, false);
    assert.match(extraKey.reason ?? '', /Unexpected envelope key/i);

    const oversized = validateClosedMessage(
        { type: 'openFile', payload: { blob: 'x'.repeat(MAX_WEBVIEW_INGRESS_BYTES + 64) } },
        allowed,
    );
    assert.equal(oversized.ok, false);
    assert.match(oversized.reason ?? '', /exceeds/i);
});

test('WebviewSession enforces queue cap (B08), opaque nav tokens, and aggregate registry cap (B09)', async () => {
    const registry = new WebviewRegistry(4, 1024);
    const posted: unknown[] = [];
    const sessionA = new WebviewSession({
        viewId: 'view-a',
        allowedMessageTypes: ['ping'],
        postMessage: (m) => posted.push(m),
        maxQueueDepth: 2,
        maxDtoBytes: 800,
    });
    const sessionB = new WebviewSession({
        viewId: 'view-b',
        allowedMessageTypes: ['ping'],
        postMessage: (m) => posted.push(m),
        maxQueueDepth: 2,
        maxDtoBytes: 800,
    });
    registry.register(sessionA);
    registry.register(sessionB);

    const tok = sessionA.registerNavigationToken({ filePath: '/bench/apps/erpnext/doc.py', line: 12 });
    assert.ok(typeof tok === 'string' && tok.length >= 6 && !tok.includes('erpnext'));
    assert.deepEqual(sessionA.resolveNavigationToken(tok), { filePath: '/bench/apps/erpnext/doc.py', line: 12 });
    assert.equal(sessionA.resolveNavigationToken('nav:unknown'), undefined);

    let release!: () => void;
    const gate = new Promise<void>((r) => {
        release = r;
    });
    const p1 = sessionA.handleBoundedMessage({ type: 'ping' }, () => gate);
    const p2 = sessionA.handleBoundedMessage({ type: 'ping' }, () => gate);
    const rejected = await sessionA.handleBoundedMessage({ type: 'ping' }, () => undefined);
    assert.equal(rejected.ok, false);
    assert.match(rejected.reason ?? '', /queue cap/i);
    release();
    await Promise.all([p1, p2]);

    const genA = sessionA.nextGeneration();
    assert.equal(sessionA.postProjection(genA, { data: 'a'.repeat(600) }).status, 'posted');

    const genB = sessionB.nextGeneration();
    const resB = sessionB.postProjection(genB, { data: 'b'.repeat(600) });
    assert.equal(resB.status, 'oversized');
    assert.equal(resB.limit, 1024);

    sessionA.dispose();
    assert.equal(sessionA.resolveNavigationToken(tok), undefined);
    assert.equal(sessionB.postProjection(genB, { data: 'b'.repeat(600) }).status, 'posted');
});

test('SLA-4 Webview lifecycle memory check: 1,000 open/close cycles stay <= 64 MiB settled heap growth', () => {
    const samplePayload: DocTypeInspectorPayload = {
        doctype: 'Sales Invoice',
        app_name: 'erpnext',
        module: 'Selling',
        read_only_static: true,
        tabs: {
            fields: Array.from({ length: 20 }, (_, i) => ({
                fieldname: `field_${i}`,
                fieldtype: 'Data',
                label: `Field ${i}`,
                options: '',
                reqd: false,
                is_custom: false,
                source_app: 'erpnext',
            })),
            property_overrides: 0,
            hooks: {
                doc_events: [],
                override_doctype_class: [],
                client_scripts: [],
                permission_hooks: [],
                has_ambiguous_chain: false,
            },
            files: [],
            tests: [],
            graph: { root: 'Sales Invoice', nodes: [], edges: [], truncated: false },
        },
    };

    const registry = new WebviewRegistry();
    const beforeHeap = process.memoryUsage().heapUsed;
    for (let i = 0; i < 1000; i += 1) {
        const session = new WebviewSession({
            viewId: `inspector-${i}`,
            allowedMessageTypes: ['compareSiteMetadata'],
            postMessage: () => undefined,
        });
        registry.register(session);
        assert.equal(registry.activeCount, 1);
        const html = renderDocTypeInspectorHtml(samplePayload, 'vscode-webview:');
        assert.ok(html.length > 0);
        session.dispose();
        registry.unregister(session.viewId);
        assert.equal(registry.activeCount, 0);
    }
    const afterHeap = process.memoryUsage().heapUsed;
    const growthMiB = Math.max(0, (afterHeap - beforeHeap) / (1024 * 1024));
    assert.equal(registry.activeCount, 0);
    assert.ok(growthMiB <= 64, `SLA-4 breached: 1,000 webview cycles grew heap by ${growthMiB.toFixed(2)} MiB`);
});

test('renderReactWebviewHtml enforces strict nonce CSP, preloads active chunk, filters rootDataAttrs, and never leaks nonce in data-*', async () => {
    const { renderReactWebviewHtml, VIEW_CHUNK_FILE, WEBVIEW_ENTRY_JS, WEBVIEW_STYLE_CSS, WebviewKind } =
        await import('../../src/views/webview_shell_html.ts');

    const security = buildStrictCsp('vscode-webview://origin');
    const html = renderReactWebviewHtml({
        viewKind: WebviewKind.DocTypeGraph,
        title: 'Graph "Quotes" <script>alert(1)</script>',
        loadingMessage: 'Loading <b>graph</b>…',
        security,
        assets: {
            scriptUri: `vscode-webview://origin/dist/webview/${WEBVIEW_ENTRY_JS}`,
            styleUri: `vscode-webview://origin/dist/webview/${WEBVIEW_STYLE_CSS}`,
            assetBaseUri: 'vscode-webview://origin/dist/webview/',
            chunkUri: `vscode-webview://origin/dist/webview/${VIEW_CHUNK_FILE[WebviewKind.DocTypeGraph]}`,
        },
        rootDataAttrs: {
            'initial-mode': 'graph',
            'bad key" onclick="evil': 'ignored',
        },
    });

    // Strict CSP keeps single quotes intact (never entity-encoded as &#39;)
    assert.match(html, /content="default-src 'none';[^"]*script-src 'nonce-[A-Za-z0-9+/=]+'/);
    assert.ok(!html.includes('&#39;nonce-'), 'CSP single quotes must never be HTML-encoded');
    assert.ok(html.includes('data-view="doctype-graph"'));
    assert.ok(html.includes('data-asset-base="vscode-webview://origin/dist/webview/"'));
    assert.ok(html.includes('data-initial-mode="graph"'));
    assert.ok(!html.includes('onclick'), 'Unsafe rootDataAttrs keys must be dropped');
    assert.ok(!html.includes('data-nonce'), 'CSP nonce must never be duplicated into data-* attributes');
    assert.match(
        html,
        new RegExp(
            `<link rel="preload" as="script" nonce="${security.nonce.replace(/[+/=]/g, '\\$&')}" href="vscode-webview://origin/dist/webview/view-doctype-graph\\.js" />`,
        ),
    );
    assert.ok(!html.includes('<script>alert(1)</script>'));
    assert.ok(!html.includes('<b>graph</b>'));
});

test('unified React webview entrypoint lazy-loads every WebviewKind chunk and reads nonce via document.currentScript', async () => {
    const fs = await import('node:fs');
    const path = await import('node:path');
    const { VIEW_CHUNK_FILE, WebviewKind } = await import('../../src/views/webview_shell_html.ts');
    const { REPO_ROOT } = await import('../_helpers/paths.ts');

    const indexSrc = fs.readFileSync(path.join(REPO_ROOT, 'typescript', 'webview', 'index.tsx'), 'utf8');
    const bootstrapSrc = fs.readFileSync(path.join(REPO_ROOT, 'typescript', 'webview', 'webpackBootstrap.ts'), 'utf8');
    const kindSrc = fs.readFileSync(path.join(REPO_ROOT, 'typescript', 'src', 'views', 'webview_kind.ts'), 'utf8');

    assert.ok(
        indexSrc.trimStart().startsWith("import './webpackBootstrap';"),
        'webpackBootstrap must be imported first before any dynamic import()',
    );
    assert.ok(bootstrapSrc.includes('document.currentScript'), 'webpackBootstrap must read nonce from currentScript');
    assert.ok(bootstrapSrc.includes('__webpack_nonce__'), 'webpackBootstrap must set __webpack_nonce__');
    assert.ok(bootstrapSrc.includes('__webpack_public_path__'), 'webpackBootstrap must set __webpack_public_path__');
    assert.ok(!kindSrc.includes('node:'), 'webview_kind.ts must remain browser-safe with zero Node imports');
    assert.ok(!kindSrc.includes("'vscode'"), 'webview_kind.ts must remain browser-safe with zero vscode imports');

    for (const kind of Object.values(WebviewKind)) {
        const chunkBase = VIEW_CHUNK_FILE[kind].replace(/\.js$/, '');
        assert.ok(
            indexSrc.includes(`webpackChunkName: "${chunkBase}"`),
            `typescript/webview/index.tsx must lazy-load chunk "${chunkBase}" for WebviewKind "${kind}"`,
        );
    }
});

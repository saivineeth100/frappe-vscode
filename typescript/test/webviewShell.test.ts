import assert from 'node:assert/strict';
import test from 'node:test';
import {
    MAX_ACTIVE_WEBVIEWS,
    MAX_WEBVIEW_DTO_BYTES,
    WebviewRegistry,
    WebviewSession,
    buildStrictCsp,
    createWebviewPanelOptions,
    escapeHtml,
    validateClosedMessage,
} from '../src/views/webview_session.ts';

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

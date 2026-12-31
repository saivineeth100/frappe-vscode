import assert from 'node:assert/strict';
import * as http from 'node:http';
import * as net from 'node:net';
import test from 'node:test';
import {
    executeNotebookCellWithConfirmation,
    type NotebookCellExecutionRequest,
} from '../../src/notebook/frappeNotebookCore.ts';
import {
    executeConfirmedEndpointHttp,
    MAX_LIVE_RESPONSE_BYTES,
    MAX_PEEK_ROWS,
    MAX_REQUEST_BODY_BYTES,
    renderSiteWorkbenchHtml,
    SingleUseTicketStore,
    WORKBENCH_ALLOWED_MESSAGES,
} from '../../src/views/site_workbench_core.ts';
import { validateClosedMessage } from '../../src/views/webview_session.ts';

test('F066 notebook execution requires Tier-2 confirmation, honours cancellation, and redacts/bounds output', async () => {
    let confirmCalls = 0;
    let runnerCalls = 0;

    const req: NotebookCellExecutionRequest = {
        hostId: 'local',
        benchRoot: '/tmp/bench',
        site: 'dev.local',
        cellId: 'cell-1',
        source: 'print("api_secret=super_secret_value")',
    };

    // Cancelled by user -> never executes
    const cancelled = await executeNotebookCellWithConfirmation(req, {
        isWorkspaceTrusted: () => true,
        confirmTier2: async (ctx) => {
            confirmCalls += 1;
            assert.equal(ctx.site, 'dev.local');
            assert.equal(ctx.benchRoot, '/tmp/bench');
            assert.ok(!ctx.redactedSourcePreview.includes('super_secret_value'));
            return false;
        },
        runCell: async () => {
            runnerCalls += 1;
            return { exitCode: 0, output: 'should not run' };
        },
    });
    assert.equal(cancelled.status, 'cancelled');
    assert.equal(confirmCalls, 1);
    assert.equal(runnerCalls, 0);

    // Untrusted workspace -> rejected before confirmation
    const untrusted = await executeNotebookCellWithConfirmation(req, {
        isWorkspaceTrusted: () => false,
        confirmTier2: async () => true,
        runCell: async () => ({ exitCode: 0, output: 'nope' }),
    });
    assert.equal(untrusted.status, 'rejected');

    // Confirmed -> executes once, redacts secrets, caps output at 1 MiB
    const huge = 'api_secret=topsecret ' + 'A'.repeat(MAX_LIVE_RESPONSE_BYTES + 2048);
    const executed = await executeNotebookCellWithConfirmation(req, {
        isWorkspaceTrusted: () => true,
        confirmTier2: async () => true,
        runCell: async () => {
            runnerCalls += 1;
            return { exitCode: 0, output: huge };
        },
    });
    assert.equal(executed.status, 'succeeded');
    assert.equal(runnerCalls, 1);
    assert.ok(!executed.output.includes('topsecret'));
    assert.ok(Buffer.byteLength(executed.output, 'utf8') <= MAX_LIVE_RESPONSE_BYTES);
    assert.ok(executed.omittedBytes > 0);
});

test('F080 SingleUseTicketStore prevents replay and payload tampering', () => {
    const store = new SingleUseTicketStore();
    store.issue('ticket-1', {
        url: 'http://127.0.0.1:8000/api/method/my_app.api.ping',
        method: 'POST',
        site: 'dev.local',
        dottedEndpoint: 'my_app.api.ping',
    });

    // Tampered URL fails without consuming
    const bad = store.consume('ticket-1', {
        url: 'http://127.0.0.1:8000/api/method/my_app.api.other',
        method: 'POST',
        site: 'dev.local',
        dottedEndpoint: 'my_app.api.ping',
    });
    assert.equal(bad.ok, false);

    // Exact match succeeds once
    const ok = store.consume('ticket-1', {
        url: 'http://127.0.0.1:8000/api/method/my_app.api.ping',
        method: 'POST',
        site: 'dev.local',
        dottedEndpoint: 'my_app.api.ping',
    });
    assert.equal(ok.ok, true);

    // Replay is rejected
    const replay = store.consume('ticket-1', {
        url: 'http://127.0.0.1:8000/api/method/my_app.api.ping',
        method: 'POST',
        site: 'dev.local',
        dottedEndpoint: 'my_app.api.ping',
    });
    assert.equal(replay.ok, false);
});

test('F080 executeConfirmedEndpointHttp blocks redirects, arbitrary URLs, redacts secrets, caps at 1 MiB, and classifies exc', async () => {
    const server = http.createServer((req, res) => {
        if (req.url === '/api/method/my_app.api.ok') {
            res.writeHead(200, {
                'content-type': 'application/json',
                'set-cookie': 'sid=secret_session_cookie',
            });
            res.end(JSON.stringify({ message: { ok: true, api_secret: 'leak123' } }));
            return;
        }
        if (req.url === '/api/method/my_app.api.exc') {
            res.writeHead(200, { 'content-type': 'application/json' });
            res.end(JSON.stringify({ exc_type: 'PermissionError', exc: 'traceback' }));
            return;
        }
        if (req.url === '/api/method/my_app.api.redirect') {
            res.writeHead(302, { location: 'https://evil.example/steal' });
            res.end();
            return;
        }
        if (req.url === '/api/method/my_app.api.huge') {
            res.writeHead(200, { 'content-type': 'text/plain' });
            res.end('X'.repeat(MAX_LIVE_RESPONSE_BYTES + 4096));
            return;
        }
        res.writeHead(404);
        res.end('not found');
    });

    await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', () => resolve()));
    const addr = server.address();
    assert.ok(addr && typeof addr === 'object');
    const base = `http://127.0.0.1:${addr.port}`;

    try {
        // Rejects raw arbitrary non-/api/method URL
        const badUrl = await executeConfirmedEndpointHttp({
            url: `${base}/arbitrary/path`,
            method: 'GET',
        });
        assert.equal(badUrl.ok, false);

        // Clean 200 redacts headers and body
        const okRes = await executeConfirmedEndpointHttp({
            url: `${base}/api/method/my_app.api.ok`,
            method: 'POST',
            headers: { Authorization: 'token abc:def' },
            body: '{}',
        });
        assert.equal(okRes.ok, true);
        assert.equal(okRes.httpStatus, 200);
        assert.equal(okRes.businessOk, true);
        assert.equal(okRes.redactedResponseHeaders['set-cookie'], '<redacted>');
        assert.ok(!okRes.bodyPreview.includes('leak123'));

        // HTTP 200 with Frappe exc_type -> businessOk === false
        const excRes = await executeConfirmedEndpointHttp({
            url: `${base}/api/method/my_app.api.exc`,
            method: 'POST',
        });
        assert.equal(excRes.httpStatus, 200);
        assert.equal(excRes.businessOk, false);

        // 302 redirect is NOT followed automatically
        const redirRes = await executeConfirmedEndpointHttp({
            url: `${base}/api/method/my_app.api.redirect`,
            method: 'GET',
        });
        assert.equal(redirRes.httpStatus, 302);
        assert.equal(redirRes.redirectBlocked, true);
        assert.equal(redirRes.businessOk, false);

        // > 1 MiB response is truncated cleanly
        const hugeRes = await executeConfirmedEndpointHttp({
            url: `${base}/api/method/my_app.api.huge`,
            method: 'GET',
        });
        assert.equal(hugeRes.truncated, true);
        assert.ok(Buffer.byteLength(hugeRes.bodyPreview, 'utf8') <= MAX_LIVE_RESPONSE_BYTES);
    } finally {
        await new Promise<void>((resolve) => server.close(() => resolve()));
    }
});

test('Site Workbench HTML uses strict nonce CSP, escapes markup, enforces closed messages, and caps peek rows at 100', async () => {
    const fs = await import('node:fs');
    const path = await import('node:path');
    assert.equal(MAX_PEEK_ROWS, 100);
    const html = renderSiteWorkbenchHtml(
        {
            activeMode: 'peek',
            site: 'dev.local',
            doctype: '<script>alert(1)</script>',
            endpoint: 'my_app.api.ping',
            origin: 'http://dev.local:8000',
        },
        'vscode-resource:',
    );
    assert.ok(html.includes('Content-Security-Policy'));
    assert.ok(html.includes('&lt;script&gt;alert(1)&lt;/script&gt;'));
    assert.ok(!html.includes('<script>alert(1)</script>'));
    assert.ok(html.includes('data-view="site-workbench"'));

    const shellSrc = fs.readFileSync(
        path.resolve(process.cwd(), 'typescript', 'webview', 'site-workbench', 'SiteWorkbenchShell.tsx'),
        'utf8',
    );
    assert.ok(shellSrc.includes('getState'));
    assert.ok(shellSrc.includes('setState'));

    assert.equal(validateClosedMessage({ type: 'runPeek' }, WORKBENCH_ALLOWED_MESSAGES).ok, true);
    assert.equal(validateClosedMessage({ type: 'evilCmd' }, WORKBENCH_ALLOWED_MESSAGES).ok, false);
});

test('executeConfirmedEndpointHttp catches synchronous transport throws and parses JSON top-level exc', async () => {
    const badHeaderRes = await executeConfirmedEndpointHttp({
        url: 'http://127.0.0.1:9/api/method/frappe.ping',
        method: 'GET',
        headers: { 'X-Bad': 'bad\r\nheader' },
        timeoutMs: 1000,
    });
    assert.equal(badHeaderRes.ok, false);
    assert.ok(badHeaderRes.error);

    let mode: 'ok_msg' | 'err_exc' = 'ok_msg';
    const srv = http.createServer((_req, res) => {
        res.statusCode = 200;
        res.setHeader('Content-Type', 'application/json');
        if (mode === 'ok_msg') {
            res.end(JSON.stringify({ message: 'literal "exc" and "exc_type" in body text' }));
        } else {
            res.end(JSON.stringify({ exc: 'Traceback...', exc_type: 'ValidationError' }));
        }
    });
    await new Promise<void>((resolve) => srv.listen(0, '127.0.0.1', () => resolve()));
    const addr = srv.address();
    assert.ok(addr && typeof addr === 'object');
    try {
        mode = 'ok_msg';
        const okResp = await executeConfirmedEndpointHttp({
            url: `http://127.0.0.1:${addr.port}/api/method/frappe.ping`,
            method: 'GET',
        });
        assert.equal(okResp.ok, true);
        assert.equal(okResp.businessOk, true);

        mode = 'err_exc';
        const errResp = await executeConfirmedEndpointHttp({
            url: `http://127.0.0.1:${addr.port}/api/method/frappe.ping`,
            method: 'GET',
        });
        assert.equal(errResp.ok, true);
        assert.equal(errResp.businessOk, false);
    } finally {
        await new Promise<void>((resolve) => srv.close(() => resolve()));
    }
});

test('Site Workbench enforces 256 KiB body cap, AbortSignal cancellation, peekStart guard, initialMode, and structured tables', async () => {
    const oversized = await executeConfirmedEndpointHttp({
        url: 'http://127.0.0.1:1/api/method/demo.api.ping',
        method: 'POST',
        body: 'a'.repeat(MAX_REQUEST_BODY_BYTES + 16),
    });
    assert.equal(oversized.ok, false);
    assert.match(oversized.error ?? '', /262144/);

    const server = http.createServer((_req, res) => {
        setTimeout(() => {
            res.writeHead(200, { 'Content-Type': 'application/json' });
            res.end('{"message":"slow"}');
        }, 5000).unref();
    });
    await new Promise<void>((r) => server.listen(0, '127.0.0.1', () => r()));
    const port = (server.address() as net.AddressInfo).port;
    try {
        const ac = new AbortController();
        setTimeout(() => ac.abort(), 30);
        const aborted = await executeConfirmedEndpointHttp({
            url: `http://127.0.0.1:${port}/api/method/demo.api.slow`,
            method: 'GET',
            signal: ac.signal,
        });
        assert.equal(aborted.ok, false);
        assert.match(aborted.error ?? '', /cancelled/i);
    } finally {
        server.close();
    }

    const fs = await import('node:fs');
    const path = await import('node:path');
    const { applyPeekResultPagination } = await import('../../src/views/site_workbench/protocol.ts');
    const initState = {
        activeMode: 'endpoint' as const,
        site: 'dev.local',
        doctype: 'ToDo',
        endpoint: 'demo.api.ping',
        origin: 'http://localhost:8000',
    };
    const html = renderSiteWorkbenchHtml(initState, 'vscode-webview:');
    assert.match(html, /data-view="site-workbench"/);
    assert.match(html, /data-initial-mode="endpoint"/);

    // Cancelling or failing a page turn leaves peekStart unchanged; success advances it
    const afterCancel = applyPeekResultPagination(
        { peekStart: 0, pendingPeekStart: 20 },
        { ok: false, cancelled: true, error: 'Cancelled' },
    );
    assert.equal(afterCancel.peekStart, 0);
    assert.equal(afterCancel.pendingPeekStart, null);
    const afterOk = applyPeekResultPagination(
        { peekStart: 0, pendingPeekStart: 20 },
        { ok: true, rows: [], start: 20 },
    );
    assert.equal(afterOk.peekStart, 20);

    const React = await import('react');
    const { renderToStaticMarkup } = await import('react-dom/server');
    const { SiteWorkbenchApp } = await import('../../webview/site-workbench/SiteWorkbenchApp.tsx');
    const peekMarkup = renderToStaticMarkup(
        React.createElement(SiteWorkbenchApp, {
            initialState: initState,
            activeMode: 'peek',
            onModeChange: () => {},
            peekStart: 0,
            onRunPeek: () => {},
            onRunCompare: () => {},
            onPrepareEndpoint: () => {},
            onSendEndpoint: () => {},
        }),
    );
    const compareMarkup = renderToStaticMarkup(
        React.createElement(SiteWorkbenchApp, {
            initialState: initState,
            activeMode: 'compare',
            onModeChange: () => {},
            peekStart: 0,
            onRunPeek: () => {},
            onRunCompare: () => {},
            onPrepareEndpoint: () => {},
            onSendEndpoint: () => {},
        }),
    );
    const endpointMarkup = renderToStaticMarkup(
        React.createElement(SiteWorkbenchApp, {
            initialState: initState,
            activeMode: 'endpoint',
            onModeChange: () => {},
            peekStart: 0,
            onRunPeek: () => {},
            onRunCompare: () => {},
            onPrepareEndpoint: () => {},
            onSendEndpoint: () => {},
        }),
    );
    assert.match(peekMarkup, /id="table-peek"/);
    assert.match(peekMarkup, /id="btn-peek-next"/);
    assert.match(compareMarkup, /id="table-compare"/);
    assert.match(endpointMarkup, /id="ep-auth"/);
    const tabBarSrc = fs.readFileSync(
        path.resolve(process.cwd(), 'typescript', 'webview', 'shared', 'TabBar.tsx'),
        'utf8',
    );
    assert.match(tabBarSrc, /ArrowRight/);
});

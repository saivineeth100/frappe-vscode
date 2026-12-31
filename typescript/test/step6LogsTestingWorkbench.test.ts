import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as http from 'node:http';
import * as net from 'node:net';
import * as os from 'node:os';
import * as path from 'node:path';
import { test } from 'node:test';
import {
    buildDebugpyConfig,
    checkDebugpyLaunchReady,
    checkTcpPortAvailable,
    probeDebugpyImportable,
} from '../src/commands/debug_commands';
import { EffectGateway } from '../src/commands/effects';
import { BoundedLogRing, readBoundedLogChunk, redactLogLine } from '../src/views/log_streamer_core';
import {
    executeConfirmedEndpointHttp,
    MAX_REQUEST_BODY_BYTES,
    renderSiteWorkbenchHtml,
} from '../src/views/site_workbench_core';

test('Step 6: BoundedLogRing monotonic seq survives wraparound, preserves gap markers, filters ERROR|CRITICAL & correlation, redacts underscore secrets, and steps back UTF-8 boundaries', () => {
    // 1. Underscore-prefixed secret redaction
    const redacted = redactLogLine('db_password=supersecret client_secret="abc" access_token=tok123');
    assert.doesNotMatch(redacted, /supersecret|abc|tok123/);
    assert.match(redacted, /db_password=<redacted>/);
    assert.match(redacted, /client_secret=<redacted>/);
    assert.match(redacted, /access_token=<redacted>/);

    // 2. Monotonic seq cursor survives ring eviction past cap without freezing
    const ring = new BoundedLogRing(120);
    let lastSeq = 0;
    for (let i = 0; i < 15; i += 1) {
        ring.appendChunk('web', `ERROR req-${i} ${'x'.repeat(30)}\n`, (i + 1) * 45);
        const fresh = ring.filter({ process: 'web', severities: ['ERROR', 'CRITICAL'], afterSeq: lastSeq });
        assert.equal(fresh.length, 1, `Iteration ${i} must emit new line even after ring wraparound`);
        lastSeq = fresh[fresh.length - 1].seq;
    }

    // 3. Single rotation gap marker preserved under ERROR|CRITICAL + correlation filter
    ring.pushGapMarker('web', '--- rotated ---', { resetCursor: true });
    ring.appendChunk('web', 'CRITICAL req-99 fatal crash\nINFO req-99 ignored\n', 48);
    const filtered = ring.filter({
        process: 'web',
        severities: ['ERROR', 'CRITICAL'],
        correlation: 'req-99',
        afterSeq: lastSeq,
    });
    assert.equal(filtered.filter((e) => e.isGapMarker).length, 1);
    assert.equal(filtered.filter((e) => !e.isGapMarker).length, 1);
    assert.match(filtered[1].text, /CRITICAL req-99/);

    // 4. Multi-byte UTF-8 boundary step-back in readBoundedLogChunk (no replacement chars)
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-step6-utf8-'));
    try {
        const logFile = path.join(tmp, 'web.log');
        // 3-byte UTF-8 chars: '€' is 0xE2 0x82 0xAC
        const content = 'A'.repeat(5) + '€€€' + 'B'.repeat(4);
        fs.writeFileSync(logFile, content, 'utf8');
        // Cut right inside the first '€' (offset 0, maxBytes 6 => 5 'A' + 1 byte of '€')
        const c1 = readBoundedLogChunk(logFile, 0, 6);
        assert.equal(c1.text, 'AAAAA');
        assert.equal(c1.nextOffset, 5);
        assert.equal(c1.hasMore, true);
        assert.ok(!c1.text.includes('\uFFFD'));
        const c2 = readBoundedLogChunk(logFile, c1.nextOffset, 64);
        assert.equal(c2.text, '€€€BBBB');
        assert.equal(c2.hasMore, false);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('Step 6: debugpy multi-target selectors, import probe, and TCP port availability probe', async () => {
    const built = buildDebugpyConfig({
        targetKind: 'test',
        benchRoot: '/bench',
        site: 'site1.local',
        pythonPath: '/bench/env/bin/python',
        moduleDotted: 'erpnext.tests.test_inv',
        testClass: 'TestInv',
        testMethods: ['test_a', 'test_b'],
    });
    assert.equal(built.ok, true);
    assert.deepEqual(built.config?.args, [
        'frappe',
        '--site',
        'site1.local',
        '--verbose',
        'run-tests',
        '--module',
        'erpnext.tests.test_inv',
        '--case',
        'TestInv',
        '--test',
        'test_a',
        '--test',
        'test_b',
    ]);

    const okProbe = await probeDebugpyImportable('/bench/env/bin/python', () => ({ status: 0 }));
    assert.equal(okProbe.importable, true);

    const missingProbe = await probeDebugpyImportable('/bench/env/bin/python', () => ({
        status: 1,
        stderr: 'Traceback (most recent call last):\n  File "<string>", line 1, in <module>\nModuleNotFoundError: No module named \'debugpy\'\n',
    }));
    assert.equal(missingProbe.importable, false);
    assert.match(missingProbe.error ?? '', /debugpy/);
    assert.ok(!(missingProbe.error ?? '').includes('Traceback (most recent call last)'));

    const bundledReady = await checkDebugpyLaunchReady('/bench/env/bin/python', true, async () => {
        throw new Error('should not probe bench venv when debugpy adapter extension is installed');
    });
    assert.equal(bundledReady.ready, true);

    const missingAdapter = await checkDebugpyLaunchReady('/bench/env/bin/python', false, async () => ({
        importable: false,
        error: 'missing',
    }));
    assert.equal(missingAdapter.ready, false);
    assert.equal(missingAdapter.missingExtensionId, 'ms-python.debugpy');

    const blocker = net.createServer();
    await new Promise<void>((r) => blocker.listen(0, '127.0.0.1', () => r()));
    const port = (blocker.address() as net.AddressInfo).port;
    try {
        const busy = await checkTcpPortAvailable(port, '127.0.0.1');
        assert.equal(busy.available, false);
    } finally {
        await new Promise<void>((r) => blocker.close(() => r()));
    }
    const free = await checkTcpPortAvailable(port, '127.0.0.1');
    assert.equal(free.available, true);
});

test('Step 6: EffectGateway alreadyConfirmed skips repeat modal, streams redacted live output, and tryAcquireBenchLock prevents overlapping mutating effects', async () => {
    let confirmCalls = 0;
    const streamed: string[] = [];
    const gateway = new EffectGateway(
        {
            runFinite: async (_req, _sig, onChunk) => {
                onChunk('line 1 api_secret=topsecret123\nline 2 ok\n');
                return { exitCode: 0 };
            },
            spawnProcessGroup: () => {
                throw new Error('unused');
            },
        },
        {
            isWorkspaceTrusted: () => true,
            confirmTier2: async () => {
                confirmCalls += 1;
                return true;
            },
        },
    );

    const res = await gateway.executeFinite(
        {
            hostId: 'local',
            benchRoot: '/tmp/bench-step6',
            site: 'site1.local',
            operation: 'run-tests',
            executable: 'bench',
            argv: ['--site', 'site1.local', 'run-tests', '--app', 'demo'],
            alreadyConfirmed: true,
        },
        undefined,
        (chunk) => streamed.push(chunk),
    );
    assert.equal(res.status, 'succeeded');
    assert.equal(confirmCalls, 0);
    assert.ok(streamed.join('').includes('line 2 ok'));
    assert.ok(!streamed.join('').includes('topsecret123'), 'Streamed live output must redact secrets');

    const release = gateway.tryAcquireBenchLock('local', '/tmp/bench-step6');
    assert.ok(release);
    assert.equal(gateway.tryAcquireBenchLock('local', '/tmp/bench-step6'), undefined);

    const blocked = await gateway.executeFinite({
        hostId: 'local',
        benchRoot: '/tmp/bench-step6',
        site: 'site1.local',
        operation: 'migrate',
        executable: 'bench',
        argv: ['--site', 'site1.local', 'migrate'],
        alreadyConfirmed: true,
    });
    assert.equal(blocked.status, 'busy');

    release!();
    const afterRelease = await gateway.executeFinite({
        hostId: 'local',
        benchRoot: '/tmp/bench-step6',
        site: 'site1.local',
        operation: 'migrate',
        executable: 'bench',
        argv: ['--site', 'site1.local', 'migrate'],
        alreadyConfirmed: true,
    });
    assert.equal(afterRelease.status, 'succeeded');
});

test('Step 6: Site Workbench enforces 256 KiB body cap, AbortSignal cancellation, explicit initialMode precedence, and structured tables', async () => {
    const oversized = await executeConfirmedEndpointHttp({
        url: 'http://127.0.0.1:1/api/method/demo.api.ping',
        method: 'POST',
        body: 'a'.repeat(MAX_REQUEST_BODY_BYTES + 16),
    });
    assert.equal(oversized.ok, false);
    assert.match(oversized.error ?? '', /262144/);

    // In-flight AbortSignal cancellation against slow local HTTP server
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

    const initState = {
        activeMode: 'endpoint' as const,
        site: 'dev.local',
        doctype: 'ToDo',
        endpoint: 'demo.api.ping',
        origin: 'http://localhost:8000',
    };
    const html = renderSiteWorkbenchHtml(initState, 'vscode-webview:');
    assert.match(html, /data-initial-mode="endpoint"/);

    const React = await import('react');
    const { renderToStaticMarkup } = await import('react-dom/server');
    const { SiteWorkbenchApp } = await import('../webview/site-workbench/SiteWorkbenchApp.tsx');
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

import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as http from 'node:http';
import * as os from 'node:os';
import * as path from 'node:path';
import test from 'node:test';
import { inspectBenchAppInventory, validateGetAppArgs } from '../src/commands/app_commands';
import { checkBackupDiskSpace, listSiteBackupArtifacts, verifyBackupArtifact } from '../src/commands/backup_commands';
import { buildDebugpyConfig } from '../src/commands/debug_commands';
import { RedactedOutputRing } from '../src/commands/effects';
import { inspectSiteEffectiveModes } from '../src/commands/site_commands';
import { loadAllPaginatedItems } from '../src/explorer/frappeExplorerCore';
import { executeNotebookCellWithConfirmation } from '../src/notebook/frappeNotebookCore';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { DashboardTab } from '../src/views/bench_dashboard/protocol';
import { BenchDashboardApp } from '../webview/bench-dashboard/App.tsx';
import { BoundedLogRing, mapTracebackPathToLocal, redactLogLine } from '../src/views/log_streamer_core';
import { executeConfirmedEndpointHttp, renderSiteWorkbenchHtml } from '../src/views/site_workbench_core';

test('10c.5: executeConfirmedEndpointHttp catches synchronous transport.request throw and parses JSON top-level exc', async () => {
    // 1. Synchronous throw on invalid CRLF header value must resolve { ok: false }, not reject
    const badHeaderRes = await executeConfirmedEndpointHttp({
        url: 'http://127.0.0.1:9/api/method/frappe.ping',
        method: 'GET',
        headers: { 'X-Bad': 'bad\r\nheader' },
        timeoutMs: 1000,
    });
    assert.equal(badHeaderRes.ok, false);
    assert.ok(badHeaderRes.error);

    // 2. Top-level JSON exc/exc_type classification (substring '"exc"' inside message must remain businessOk: true)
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

test('10c.5: Site Workbench does not mutate peekStart before confirmation result', async () => {
    const { applyPeekResultPagination } = await import('../src/views/site_workbench/protocol.ts');
    const html = renderSiteWorkbenchHtml(
        { activeMode: 'peek', site: 'demo.local', doctype: 'User', origin: 'http://localhost:8000', endpoint: '' },
        'vscode-resource:',
    );
    assert.ok(html.includes('data-view="site-workbench"'));

    // Cancelling or failing a page turn leaves peekStart unchanged
    const afterCancel = applyPeekResultPagination(
        { peekStart: 0, pendingPeekStart: 20 },
        { ok: false, cancelled: true, error: 'Cancelled' },
    );
    assert.equal(afterCancel.peekStart, 0);
    assert.equal(afterCancel.pendingPeekStart, null);

    // Confirming a successful page turn advances peekStart
    const afterOk = applyPeekResultPagination(
        { peekStart: 0, pendingPeekStart: 20 },
        { ok: true, rows: [], start: 20 },
    );
    assert.equal(afterOk.peekStart, 20);
});

test('10c.5: log_streamer_core redacts JSON cookie/Set-Cookie, buffers partial lines, and enforces traceback containment', () => {
    // 1. JSON cookie / Set-Cookie redaction
    const jsonLine = '{"cookie": "sid=super_secret_sid", "Set-Cookie": "sid=other_secret"}';
    const redacted = redactLogLine(jsonLine);
    assert.ok(!redacted.includes('super_secret_sid'), `cookie leaked: ${redacted}`);
    assert.ok(!redacted.includes('other_secret'), `Set-Cookie leaked: ${redacted}`);

    // 2. Partial line buffered across chunk boundary before redacting
    const ring = new BoundedLogRing();
    const c1 = 'INFO auth header password=';
    const c2 = 'top_secret_pw_999\n';
    ring.appendChunk('web', c1, Buffer.byteLength(c1, 'utf8'));
    ring.appendChunk('web', c2, Buffer.byteLength(c1 + c2, 'utf8'));
    const entries = ring.filter({ process: 'web' });
    const joined = entries.map((e) => e.text).join('\n');
    assert.ok(!joined.includes('top_secret_pw_999'), `split secret leaked in BoundedLogRing: ${joined}`);
    assert.ok(joined.includes('<redacted>'), `expected <redacted> marker in BoundedLogRing: ${joined}`);

    // 3. RedactedOutputRing buffers partial line across chunk boundaries before redacting
    const outRing = new RedactedOutputRing();
    outRing.append('Authorization: Bearer ');
    outRing.append('split_bearer_token_abc\n');
    const outText = outRing.toString();
    assert.ok(!outText.includes('split_bearer_token_abc'), `split secret leaked in RedactedOutputRing: ${outText}`);

    // 4. mapTracebackPathToLocal rejects files outside authorized benchRoot/appPaths
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-10c5-tb-'));
    try {
        const bench = path.join(tmp, 'bench');
        const appFile = path.join(bench, 'apps', 'demo', 'demo', 'api.py');
        const outsideFile = path.join(tmp, 'outside.py');
        fs.mkdirSync(path.dirname(appFile), { recursive: true });
        fs.writeFileSync(appFile, 'pass\n', 'utf8');
        fs.writeFileSync(outsideFile, 'secret\n', 'utf8');

        assert.equal(mapTracebackPathToLocal(outsideFile, bench, []), undefined);
        assert.equal(fs.realpathSync(mapTracebackPathToLocal(appFile, bench, []) ?? ''), fs.realpathSync(appFile));
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('10c.5: validateGetAppArgs rejects option injection and unsafe git schemes', () => {
    for (const bad of [
        '--upload-pack=sh',
        '-u',
        'ext::sh -c id',
        'file:///etc/passwd',
        'javascript:alert(1)',
        'http://user:pass@evil.test/repo.git;id',
    ]) {
        const res = validateGetAppArgs(bad);
        assert.equal(res.ok, false, `Expected validateGetAppArgs to reject "${bad}"`);
    }
    assert.equal(validateGetAppArgs('erpnext').ok, true);
    assert.equal(validateGetAppArgs('frappe/erpnext').ok, true);
    assert.equal(validateGetAppArgs('https://github.com/frappe/erpnext.git', 'version-15').ok, true);
    assert.equal(validateGetAppArgs('git@github.com:frappe/erpnext.git').ok, true);
});

test('10c.5: site/app/backup path helpers reject traversal site names', () => {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-10c5-site-'));
    try {
        const bench = path.join(tmp, 'bench');
        fs.mkdirSync(path.join(bench, 'sites'), { recursive: true });
        fs.writeFileSync(path.join(tmp, 'site_config.json'), JSON.stringify({ developer_mode: 1 }), 'utf8');
        fs.writeFileSync(path.join(tmp, 'apps.txt'), 'secret_app\n', 'utf8');

        const modes = inspectSiteEffectiveModes(bench, '../..');
        assert.equal(modes.developerMode.value, undefined);

        const inv = inspectBenchAppInventory(bench, '../..');
        assert.deepEqual(inv.siteInstalledApps, []);
        assert.equal(inv.siteInstalledKnown, false);

        assert.deepEqual(listSiteBackupArtifacts(bench, '../..'), []);
        const disk = checkBackupDiskSpace(bench, '../..');
        assert.equal(disk.ok, false);

        const ver = verifyBackupArtifact(bench, '../..', path.join(tmp, 'apps.txt'));
        assert.equal(ver.ok, false);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('10c.5: loadAllPaginatedItems breaks on repeated cursor', async () => {
    let calls = 0;
    const items = await loadAllPaginatedItems(
        async () => {
            calls += 1;
            return { items: [{ name: `item-${calls}` }], nextCursor: 'stuck-cursor' };
        },
        { dataType: 'children' },
        32,
    );
    assert.equal(calls, 2, 'Should stop immediately upon seeing a duplicate cursor');
    assert.equal(items.length, 2);
});

test('10c.5: executeNotebookCellWithConfirmation re-checks workspace trust and context post-confirmation', async () => {
    let trusted = true;
    let ran = false;
    const resTrust = await executeNotebookCellWithConfirmation(
        { hostId: 'local', benchRoot: '/bench', site: 'demo.local', cellId: 'c1', source: 'print(1)' },
        {
            isWorkspaceTrusted: () => trusted,
            confirmTier2: async () => {
                trusted = false;
                return true;
            },
            runCell: async () => {
                ran = true;
                return { exitCode: 0, output: '1' };
            },
        },
    );
    assert.equal(resTrust.status, 'rejected');
    assert.equal(ran, false);
});

test('10c.5: debugpy web config and bench dashboard honor common_site_config webserver_port', () => {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-10c5-port-'));
    try {
        const sitesDir = path.join(tmp, 'sites');
        fs.mkdirSync(sitesDir, { recursive: true });
        fs.writeFileSync(
            path.join(sitesDir, 'common_site_config.json'),
            JSON.stringify({ webserver_port: 8005 }),
            'utf8',
        );

        const built = buildDebugpyConfig({
            targetKind: 'web',
            benchRoot: tmp,
            site: 'demo.local',
            pythonPath: '/usr/bin/python3',
        });
        assert.equal(built.ok, true);
        assert.ok(
            built.config?.args?.includes('8005'),
            `Expected port 8005 in debugpy args: ${JSON.stringify(built.config?.args)}`,
        );

        const html = renderToStaticMarkup(
            React.createElement(BenchDashboardApp, {
                state: {
                    viewState: 'ready',
                    generation: 1,
                    availableSites: ['demo.local'],
                    processes: [],
                    apps: [],
                    healthChecks: [],
                    externalServerDetected: true,
                    webserverPort: 8005,
                },
                initialTab: DashboardTab.Processes,
                onAction: () => {},
            }),
        );
        assert.ok(html.includes('port 8005'), 'Dashboard HTML should show configured webserver_port');
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

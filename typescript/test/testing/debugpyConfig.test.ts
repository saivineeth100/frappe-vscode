import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as net from 'node:net';
import * as os from 'node:os';
import * as path from 'node:path';
import test from 'node:test';
import {
    buildDebugpyConfig,
    checkDebugpyLaunchReady,
    checkTcpPortAvailable,
    mergeLaunchConfigAdditively,
    probeDebugpyImportable,
} from '../../src/commands/debug_commands.ts';
import { TS_SRC_DIR } from '../_helpers/paths.ts';

test('F064 One-Click debugpy builds web/worker/test/patch configs with Stop vs Detach and additive launch.json merge', () => {
    const testCfg = buildDebugpyConfig({
        targetKind: 'test',
        benchRoot: '/bench',
        site: 'test.local',
        pythonPath: '/bench/env/bin/python',
        moduleDotted: 'erpnext.selling.doctype.sales_invoice.test_sales_invoice',
        testClass: 'TestSalesInvoice',
        testMethod: 'test_totals',
    });
    assert.equal(testCfg.ok, true);
    assert.equal(testCfg.config?.stopMode, 'stop');
    assert.ok(testCfg.config?.args?.includes('--case'));
    assert.ok(testCfg.config?.args?.includes('TestSalesInvoice'));
    assert.ok(testCfg.config?.args?.includes('test_totals'));

    const attachCfg = buildDebugpyConfig({
        targetKind: 'web',
        benchRoot: '/bench',
        site: 'dev.local',
        pythonPath: '/bench/env/bin/python',
        port: 5679,
        attachExternal: true,
    });
    assert.equal(attachCfg.ok, true);
    assert.equal(attachCfg.config?.request, 'attach');
    assert.equal(attachCfg.config?.stopMode, 'detach');

    const existing = JSON.stringify({
        version: '0.2.0',
        configurations: [{ name: 'User Custom Script', type: 'python', request: 'launch' }],
    });
    const merged = mergeLaunchConfigAdditively(existing, testCfg.config!);
    assert.equal(merged.ok, true);
    const parsed = JSON.parse(merged.updatedText!);
    assert.equal(parsed.configurations.length, 2);
    assert.equal(parsed.configurations[0].name, 'User Custom Script');
    assert.equal(parsed.configurations[1].name, testCfg.config!.name);
});

test('debugpy multi-target selectors, async import probe, and TCP port availability probe', async () => {
    const src = fs.readFileSync(path.join(TS_SRC_DIR, 'commands', 'debug_commands.ts'), 'utf8');
    assert.ok(!src.includes('spawnSync'), 'debug_commands.ts must not use blocking spawnSync');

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

    const resultPromise = probeDebugpyImportable('/bench/env/bin/python', async () => ({ status: 0 }));
    assert.ok(resultPromise instanceof Promise, 'probeDebugpyImportable must return a Promise');
    assert.equal((await resultPromise).importable, true);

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

test('debugpy web config honors common_site_config webserver_port', () => {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-debugpy-port-'));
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
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import {
    dispatchTerminalCommand,
    formatBenchCommand,
    type TerminalDispatchAdapter,
} from '../src/commands/bench_terminal_core.ts';
import { buildFixturesSnippet, insertPatchIntoPatchesTxt, sanitizePatchName } from '../src/commands/scaffold_core.ts';
import { FrappeMajorVersion, inferAppAndModule, parseFrappeTestFile } from '../src/testing/frappeTestCore.ts';
import { parseBenchTestOutput, TestOutcomeStatus } from '../src/testing/testResultParser.ts';
import { isAllowedBenchLogFile, mapTracebackPathToLocal, parseTracebackLinks } from '../src/views/log_streamer_core.ts';

test('parseFrappeTestFile discovers FrappeTestCase, IntegrationTestCase, and UnitTestCase methods', () => {
    const src = [
        'from frappe.tests.utils import FrappeTestCase',
        'from frappe.tests import IntegrationTestCase, UnitTestCase',
        '',
        'class TestSalesOrder(IntegrationTestCase):',
        '    def setUp(self):',
        '        pass',
        '    def test_totals(self):',
        '        pass',
        '',
        'class TestMath(UnitTestCase):',
        '    def test_rounding(self):',
        '        pass',
    ].join('\n');

    const parsed = parseFrappeTestFile(src);
    assert.equal(parsed.length, 2);
    assert.equal(parsed[0].name, 'TestSalesOrder');
    assert.deepEqual(
        parsed[0].methods.map((m) => m.name),
        ['test_totals'],
    );
    assert.equal(parsed[1].name, 'TestMath');
    assert.deepEqual(
        parsed[1].methods.map((m) => m.name),
        ['test_rounding'],
    );
});

test('inferAppAndModule and parseBenchTestOutput resolve modules and failures', () => {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-test-core-'));
    try {
        const appPath = path.join(tmp, 'apps', 'my_app');
        const testFile = path.join(appPath, 'my_app', 'billing', 'doctype', 'invoice', 'test_invoice.py');
        const mod = inferAppAndModule(testFile, [{ name: 'my_app', path: appPath }]);
        assert.deepEqual(mod, {
            appName: 'my_app',
            moduleDotted: 'my_app.billing.doctype.invoice.test_invoice',
        });

        const benchOut = [
            '======================================================================',
            'FAIL: test_totals (my_app.billing.doctype.invoice.test_invoice.TestSalesOrder)',
            'AssertionError: 1 != 2',
            '----------------------------------------------------------------------',
            'Ran 2 tests in 0.412s',
            'FAILED (failures=1)',
        ].join('\n');
        const outcome = parseBenchTestOutput(benchOut, FrappeMajorVersion.V15);
        assert.equal(outcome.sawFailedSummary, true);
        assert.equal(outcome.testsRan, 2);
        assert.ok(
            outcome.outcomes.some((o) => o.methodName === 'test_totals' && o.status === TestOutcomeStatus.Failed),
        );
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('insertPatchIntoPatchesTxt handles sectioned, empty, and duplicate patches cleanly', () => {
    assert.equal(sanitizePatchName('Fix Customer-Tier!'), 'fix_customer_tier');

    const emptyRes = insertPatchIntoPatchesTxt('', 'my_app.patches.v1_0.fix_tier', 'post_model_sync');
    assert.equal(emptyRes.alreadyPresent, false);
    assert.ok(emptyRes.updated.includes('[post_model_sync]\nmy_app.patches.v1_0.fix_tier'));

    const dupRes = insertPatchIntoPatchesTxt(emptyRes.updated, 'my_app.patches.v1_0.fix_tier', 'post_model_sync');
    assert.equal(dupRes.alreadyPresent, true);

    const preRes = insertPatchIntoPatchesTxt(emptyRes.updated, 'my_app.patches.v1_0.pre_step', 'pre_model_sync');
    assert.ok(preRes.updated.includes('[pre_model_sync]\nmy_app.patches.v1_0.pre_step'));

    const fixSnippet = buildFixturesSnippet(['Sales Invoice', 'Custom Field'], 'Customizations');
    assert.ok(fixSnippet.includes('"dt": "Custom Field"'));
    assert.ok(fixSnippet.includes('"dt": "Sales Invoice"'));
});

test('log_streamer_core enforces bench logs boundary and maps container traceback paths', () => {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-log-core-'));
    try {
        const bench = path.join(tmp, 'bench');
        const logsDir = path.join(bench, 'logs');
        const siteLogsDir = path.join(bench, 'sites', 'site1.local', 'logs');
        const appFile = path.join(bench, 'apps', 'my_app', 'my_app', 'api.py');
        fs.mkdirSync(logsDir, { recursive: true });
        fs.mkdirSync(siteLogsDir, { recursive: true });
        fs.mkdirSync(path.dirname(appFile), { recursive: true });

        const webLog = path.join(logsDir, 'web.error.log');
        const siteLog = path.join(siteLogsDir, 'web.error.log');
        const cfgFile = path.join(bench, 'sites', 'site_config.json');
        fs.writeFileSync(webLog, 'err\n');
        fs.writeFileSync(siteLog, 'err\n');
        fs.writeFileSync(cfgFile, '{}');
        fs.writeFileSync(appFile, 'def ok(): pass\n');

        assert.equal(isAllowedBenchLogFile(webLog, bench), true);
        assert.equal(isAllowedBenchLogFile(siteLog, bench), false);
        assert.equal(isAllowedBenchLogFile(cfgFile, bench), false);

        const spans = parseTracebackLinks('  File "/home/frappe/bench-data/apps/my_app/my_app/api.py", line 42, in ok');
        assert.equal(spans.length, 1);
        assert.equal(spans[0].lineNumber, 42);

        const mapped = mapTracebackPathToLocal(spans[0].rawPath, bench, [
            { name: 'my_app', path: path.join(bench, 'apps', 'my_app') },
        ]);
        assert.equal(mapped, appFile);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('formatBenchCommand quotes safely across shells without mutating simple commands', () => {
    assert.equal(
        formatBenchCommand('bench', ['--site', 'frappe-vscode.localhost', 'console'], '/bin/bash', 'linux'),
        'bench --site frappe-vscode.localhost console',
    );
    assert.equal(
        formatBenchCommand('/opt/my bench/bin/bench', ['--site', "o'hare.localhost", 'migrate'], '/bin/bash', 'linux'),
        "'/opt/my bench/bin/bench' --site 'o'\\''hare.localhost' migrate",
    );
    assert.equal(
        formatBenchCommand('C:\\Program Files\\bench.exe', ['build'], 'C:\\Windows\\System32\\pwsh.exe', 'win32'),
        "& 'C:\\Program Files\\bench.exe' build",
    );
});

test('dispatchTerminalCommand prefers shellIntegration, falls back once, and cancels on close', async () => {
    const createMock = (initiallyReady: boolean) => {
        const executed: string[] = [];
        const sent: string[] = [];
        let readyCb: (() => void) | undefined;
        let closeCb: (() => void) | undefined;
        let disposedCount = 0;

        const adapter: TerminalDispatchAdapter = {
            hasShellIntegration: () => initiallyReady,
            executeCommand: (cmd) => executed.push(cmd),
            sendText: (cmd) => sent.push(cmd),
            onShellIntegrationReady: (listener) => {
                readyCb = listener;
                return {
                    dispose: () => {
                        disposedCount += 1;
                    },
                };
            },
            onClosed: (listener) => {
                closeCb = listener;
                return {
                    dispose: () => {
                        disposedCount += 1;
                    },
                };
            },
        };
        return {
            adapter,
            executed,
            sent,
            fireReady: () => readyCb?.(),
            fireClose: () => closeCb?.(),
            getDisposed: () => disposedCount,
        };
    };

    const immediate = createMock(true);
    dispatchTerminalCommand(immediate.adapter, 'bench console', 50);
    assert.deepEqual(immediate.executed, ['bench console']);
    assert.deepEqual(immediate.sent, []);

    const viaEvent = createMock(false);
    dispatchTerminalCommand(viaEvent.adapter, 'bench migrate', 80);
    viaEvent.fireReady();
    await new Promise((r) => setTimeout(r, 100));
    assert.deepEqual(viaEvent.executed, ['bench migrate']);
    assert.deepEqual(viaEvent.sent, []);
    assert.equal(viaEvent.getDisposed(), 2);

    const viaFallback = createMock(false);
    dispatchTerminalCommand(viaFallback.adapter, 'bench build', 15);
    await new Promise((r) => setTimeout(r, 40));
    viaFallback.fireReady();
    assert.deepEqual(viaFallback.executed, []);
    assert.deepEqual(viaFallback.sent, ['bench build']);

    const closedEarly = createMock(false);
    dispatchTerminalCommand(closedEarly.adapter, 'bench clear-cache', 20);
    closedEarly.fireClose();
    await new Promise((r) => setTimeout(r, 40));
    assert.deepEqual(closedEarly.executed, []);
    assert.deepEqual(closedEarly.sent, []);
});

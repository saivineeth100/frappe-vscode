import assert from 'node:assert/strict';
import test from 'node:test';
import { buildDebugpyConfig, mergeLaunchConfigAdditively } from '../../src/commands/debug_commands.ts';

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

    // Additive merge preserves existing user launch configs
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

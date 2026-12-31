import * as assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import * as fs from 'node:fs';
import * as path from 'node:path';
import * as vscode from 'vscode';
import { activateAndWaitForReady, getE2eEnv, waitFor } from '../_helpers';

function collectTestLabels(collection: vscode.TestItemCollection): string[] {
    const labels: string[] = [];
    const visit = (item: vscode.TestItem) => {
        labels.push(item.label);
        item.children.forEach((child) => visit(child));
    };
    collection.forEach((item) => visit(item));
    return labels;
}

suite('Testing & Logs - Real Frappe Test Explorer & Bench Logs', () => {
    const env = getE2eEnv();

    suiteSetup(async () => {
        await activateAndWaitForReady();
    });

    suiteTeardown(async () => {
        await vscode.commands.executeCommand('frappe-vscode.groupTestsByModule');
        await vscode.commands.executeCommand('workbench.action.closeAllEditors');
    });

    test('discovers real FrappeTestCase tests in e2e_demo and toggles ByModule vs FlatFiles layout', async () => {
        const api = await activateAndWaitForReady();
        const ctrl = api.getTestController()!;
        assert.ok(ctrl, 'Expected active FrappeTestController');

        await ctrl.discoverAllTests();
        const labels = await waitFor(
            'TestE2EDemoItem discovered in FrappeTestController',
            () => {
                const found = collectTestLabels(ctrl.testItems);
                return found.includes('TestE2EDemoItem') && found.includes('test_item_code_exists_in_meta')
                    ? found
                    : undefined;
            },
            30_000,
            400,
        );
        assert.ok(labels.includes('TestE2EDemoItem'));
        assert.ok(labels.includes('test_item_code_exists_in_meta'));

        await vscode.commands.executeCommand('frappe-vscode.ungroupTestsByModule');
        assert.equal(ctrl.treeLayout, 'flatFiles');

        await vscode.commands.executeCommand('frappe-vscode.groupTestsByModule');
        assert.equal(ctrl.treeLayout, 'byModule');
    });

    test('executes real bench run-tests for e2e_demo on live MariaDB + Redis and verifies bench logs', async () => {
        const proc = spawnSync(
            'bench',
            [
                '--site',
                env.siteName,
                'run-tests',
                '--module',
                'e2e_demo.e2e_demo.doctype.e2e_demo_item.test_e2e_demo_item',
            ],
            {
                cwd: env.benchDir,
                encoding: 'utf-8',
                timeout: 90_000,
            },
        );
        const combined = `${proc.stdout ?? ''}\n${proc.stderr ?? ''}`;
        assert.equal(proc.status, 0, `Expected bench run-tests exit code 0, got ${proc.status}:\n${combined}`);
        assert.match(combined, /OK|Ran 1 test/i, `Expected passing real Frappe test output, got:\n${combined}`);

        const webLog = path.join(env.benchDir, 'logs', 'web.log');
        assert.ok(fs.existsSync(webLog), `Expected bench log file at ${webLog}`);
        assert.ok(fs.readFileSync(webLog, 'utf-8').includes('e2e_demo_item.py'));
    });
});

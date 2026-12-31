import * as assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as path from 'node:path';
import * as vscode from 'vscode';
import { activateAndWaitForReady, getE2eEnv, waitFor, withTempBenchFile } from '../_helpers';

suite('Storage - Cache Management, Index Statistics & Incremental File Watcher', () => {
    const env = getE2eEnv();

    suiteSetup(async () => {
        await activateAndWaitForReady();
    });

    suiteTeardown(async () => {
        await vscode.commands.executeCommand('workbench.action.closeAllEditors');
    });

    test('reports real SQLite index statistics, clears diagnostic cache, and rebuilds index cleanly', async () => {
        const api = await activateAndWaitForReady();
        const client = api.getClient()!;

        const stats = await client.sendRequest<{
            fileCount: number;
            docTypeCount: number;
            symbolCount: number;
            parsers: { python: string; treeSitterJsAvailable: boolean };
        }>('frappe/indexStatistics', {});
        assert.ok(stats.fileCount >= 100, `Expected real bench fileCount >= 100, got ${stats.fileCount}`);
        assert.ok(stats.docTypeCount >= 50, `Expected real bench docTypeCount >= 50, got ${stats.docTypeCount}`);
        assert.ok(stats.symbolCount >= 500, `Expected real bench symbolCount >= 500, got ${stats.symbolCount}`);
        assert.equal(stats.parsers.treeSitterJsAvailable, true, 'Native bundled Tree-sitter JS must be available');

        await vscode.commands.executeCommand('frappe-vscode.clearDiagnosticCache');
        await vscode.commands.executeCommand('frappe-vscode.reindexBench');

        const afterStats = await client.sendRequest<{ docTypeCount: number }>('frappe/indexStatistics', {});
        assert.ok(afterStats.docTypeCount >= 50);
    });

    test('incrementally indexes a newly created DocType JSON on disk via file watcher without restarting LSP', async () => {
        const tempDtDir = path.join(env.e2eAppPkg, 'e2e_demo', 'doctype', 'e2e_watcher_doc');
        const tempDtJson = path.join(tempDtDir, 'e2e_watcher_doc.json');
        const probePy = path.join(env.e2eAppPkg, '_e2e_tmp_watcher_probe.py');

        try {
            fs.mkdirSync(tempDtDir, { recursive: true });
            fs.writeFileSync(
                tempDtJson,
                JSON.stringify(
                    {
                        doctype: 'DocType',
                        name: 'E2E Watcher Doc',
                        module: 'E2E Demo',
                        fields: [{ fieldname: 'watcher_token', fieldtype: 'Data', label: 'Watcher Token' }],
                    },
                    null,
                    2,
                ),
                'utf-8',
            );

            await withTempBenchFile(probePy, 'import frappe\nfrappe.get_all("E2E Watcher")\n', async (_fp, doc) => {
                const pos = new vscode.Position(1, doc.lineAt(1).text.indexOf('"E2E Watcher"') + '"E2E Watcher'.length);
                await waitFor(
                    'E2E Watcher Doc to appear in live LSP completions via file watcher',
                    async () => {
                        const res = await vscode.commands.executeCommand<vscode.CompletionList>(
                            'vscode.executeCompletionItemProvider',
                            doc.uri,
                            pos,
                        );
                        const labels = (res?.items ?? []).map((i) =>
                            typeof i.label === 'string' ? i.label : i.label.label,
                        );
                        return labels.includes('E2E Watcher Doc') ? true : undefined;
                    },
                    30_000,
                    400,
                );
            });
        } finally {
            fs.rmSync(tempDtDir, { recursive: true, force: true });
        }
    });
});

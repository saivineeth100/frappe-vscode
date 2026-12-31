import * as assert from 'node:assert/strict';
import * as path from 'node:path';
import * as vscode from 'vscode';
import { activateAndWaitForReady, getE2eEnv } from '../_helpers';

suite('Explorer - TreeView, FTS5 Search, DocType Inspector, Graph & Reports', () => {
    const env = getE2eEnv();

    suiteSetup(async () => {
        await activateAndWaitForReady();
    });

    suiteTeardown(async () => {
        await vscode.commands.executeCommand('frappe-vscode.clearExplorerFilter');
        await vscode.commands.executeCommand('workbench.action.closeAllEditors');
    });

    test('paginates Explorer apps/children and executes FTS5 category search across real Frappe + e2e_demo', async () => {
        const api = await activateAndWaitForReady();
        const helper = api.getTreeViewHelper()!;

        const summary = await helper.getPaginatedData({ dataType: 'app-summary' });
        assert.ok(summary && Array.isArray(summary.items));
        const appNames = (summary.items as Array<{ name?: string }>).map((i) => i.name);
        assert.ok(appNames.includes('frappe'), `Expected frappe in app-summary, got: ${JSON.stringify(appNames)}`);
        assert.ok(appNames.includes('e2e_demo'), `Expected e2e_demo in app-summary, got: ${JSON.stringify(appNames)}`);

        const searchDt = await helper.getPaginatedData({
            dataType: 'search',
            filter: 'E2E Demo Item',
            category: 'doctype',
        });
        assert.ok(searchDt && Array.isArray(searchDt.items));
        assert.equal(searchDt.searchEngine, 'fts5');
        assert.ok((searchDt.items as Array<{ name?: string }>).some((i) => i.name === 'E2E Demo Item'));

        const searchCmd = await helper.getPaginatedData({
            dataType: 'search',
            filter: 'e2e-sync',
            category: 'command',
        });
        assert.ok(searchCmd && Array.isArray(searchCmd.items));
        assert.ok(
            (searchCmd.items as Array<{ name?: string }>).some((i) => i.name === 'e2e-sync'),
            `Expected Click command e2e-sync in search results: ${JSON.stringify(searchCmd.items)}`,
        );

        await vscode.commands.executeCommand('frappe-vscode.setExplorerCategory', 'doctype');
        await vscode.commands.executeCommand('frappe-vscode.clearExplorerFilter');
    });

    test('executes file navigation & clipboard commands (controller, client script, schema, copyName, openFileAtLine)', async () => {
        const dtDir = path.join(env.e2eAppPkg, 'e2e_demo', 'doctype', 'e2e_demo_item');

        await vscode.commands.executeCommand('frappe-vscode.openDocTypeController', { dirPath: dtDir });
        assert.ok(vscode.window.activeTextEditor?.document.fileName.endsWith('e2e_demo_item.py'));

        await vscode.commands.executeCommand('frappe-vscode.openDocTypeClientScript', { dirPath: dtDir });
        assert.ok(vscode.window.activeTextEditor?.document.fileName.endsWith('e2e_demo_item.js'));

        await vscode.commands.executeCommand('frappe-vscode.openDocTypeSchema', { dirPath: dtDir });
        assert.ok(vscode.window.activeTextEditor?.document.fileName.endsWith('e2e_demo_item.json'));

        const apiPath = path.join(env.e2eAppPkg, 'api.py');
        await vscode.commands.executeCommand('frappe-vscode.openFileAtLine', apiPath, 5);
        assert.ok(vscode.window.activeTextEditor?.document.fileName.endsWith('api.py'));
        assert.equal(vscode.window.activeTextEditor?.selection.active.line, 4);

        await vscode.commands.executeCommand('frappe-vscode.copyName', 'E2E Demo Item');
        assert.equal(await vscode.env.clipboard.readText(), 'E2E Demo Item');
    });

    test('loads real LSP payloads and opens DocType Inspector, DocType Graph, and Report Detail panels', async () => {
        const api = await activateAndWaitForReady();
        const client = api.getClient()!;

        const inspPayload = await client.sendRequest<{
            doctype: string;
            tabs: {
                fields: Array<{ fieldname: string; is_custom?: boolean }>;
                hooks: { extend_doctype_class?: unknown[]; doc_events?: unknown[] };
                graph: { edges: unknown[] };
            };
        }>('frappe/doctypeInspector', { doctype: 'E2E Demo Item' });
        assert.equal(inspPayload.doctype, 'E2E Demo Item');
        assert.ok(inspPayload.tabs.fields.some((f) => f.fieldname === 'item_code'));
        assert.ok(
            inspPayload.tabs.fields.some((f) => f.fieldname === 'custom_priority' && f.is_custom === true),
            'DocType Inspector must include Custom Field custom_priority',
        );
        assert.ok((inspPayload.tabs.hooks.extend_doctype_class ?? []).length >= 1);
        assert.ok(inspPayload.tabs.graph.edges.length >= 1);

        const graphPayload = await client.sendRequest<{
            center?: { doctype?: string };
            outgoing?: unknown[];
            incoming?: unknown[];
        }>('frappe/doctypeGraph', { doctype: 'E2E Demo Item' });
        assert.equal(graphPayload.center?.doctype, 'E2E Demo Item');
        assert.ok(Array.isArray(graphPayload.outgoing) && graphPayload.outgoing.length >= 2);

        const reportJsonPath = path.join(
            env.e2eAppPkg,
            'e2e_demo',
            'report',
            'e2e_sales_report',
            'e2e_sales_report.json',
        );
        const reportPayload = await client.sendRequest<{ report_name?: string; name?: string; ref_doctype?: string }>(
            'frappe/reportDetail',
            { jsonPath: reportJsonPath },
        );
        assert.equal(reportPayload.ref_doctype, 'E2E Demo Item');

        await vscode.commands.executeCommand('frappe-vscode.openDocTypeInspector', 'E2E Demo Item');
        await vscode.commands.executeCommand('frappe-vscode.showDocTypeGraph', 'E2E Demo Item');
        await vscode.commands.executeCommand('frappe-vscode.openReportDetail', 'E2E Sales Report');
        assert.ok(vscode.window.tabGroups.all.length > 0);
    });
});

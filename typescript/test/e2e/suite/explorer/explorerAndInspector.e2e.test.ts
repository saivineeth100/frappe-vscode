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
            istable?: boolean;
            issingle?: boolean;
            is_submittable?: boolean;
            read_only_static?: boolean;
            tabs: {
                fields: Array<{ fieldname: string; is_custom?: boolean }>;
                hooks: { extend_doctype_class?: unknown[]; doc_events?: unknown[] };
                files: Array<{ label: string; path: string }>;
                tests: unknown[];
                graph: { edges: unknown[]; incoming?: unknown[] };
            };
        }>('frappe/doctypeInspector', { doctype: 'E2E Demo Item' });
        assert.equal(inspPayload.doctype, 'E2E Demo Item');
        assert.equal(inspPayload.read_only_static, true);
        assert.equal(typeof inspPayload.istable, 'boolean');
        assert.equal(typeof inspPayload.issingle, 'boolean');
        assert.equal(typeof inspPayload.is_submittable, 'boolean');
        assert.ok(inspPayload.tabs.fields.some((f) => f.fieldname === 'item_code'));
        assert.ok(
            inspPayload.tabs.fields.some((f) => f.fieldname === 'custom_priority' && f.is_custom === true),
            'DocType Inspector must include Custom Field custom_priority',
        );
        assert.ok((inspPayload.tabs.hooks.extend_doctype_class ?? []).length >= 1);
        assert.ok(inspPayload.tabs.files.length >= 2, 'DocType Inspector must list schema & controller files');
        assert.ok(Array.isArray(inspPayload.tabs.tests));
        assert.ok(inspPayload.tabs.graph.edges.length >= 1);
        assert.ok(Array.isArray(inspPayload.tabs.graph.incoming));

        const graphPayload = await client.sendRequest<{
            center?: {
                doctype?: string;
                field_count?: number;
                istable?: boolean;
                issingle?: boolean;
                is_submittable?: boolean;
                is_tree?: boolean;
            };
            outgoing?: unknown[];
            incoming?: unknown[];
            customizations?: Record<string, unknown>;
        }>('frappe/doctypeGraph', { doctype: 'E2E Demo Item' });
        assert.equal(graphPayload.center?.doctype, 'E2E Demo Item');
        assert.ok((graphPayload.center?.field_count ?? 0) >= 2);
        assert.equal(typeof graphPayload.center?.is_submittable, 'boolean');
        assert.ok(Array.isArray(graphPayload.outgoing) && graphPayload.outgoing.length >= 2);
        assert.ok(Array.isArray(graphPayload.incoming));
        assert.ok(graphPayload.customizations && typeof graphPayload.customizations === 'object');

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

        // Opening the same DocType Inspector twice must reuse a single panel without duplicates
        await vscode.commands.executeCommand('frappe-vscode.openDocTypeInspector', 'E2E Demo Item');
        await vscode.commands.executeCommand('frappe-vscode.openDocTypeInspector', 'E2E Demo Item');
        await vscode.commands.executeCommand('frappe-vscode.showDocTypeGraph', 'E2E Demo Item');
        await vscode.commands.executeCommand('frappe-vscode.openReportDetail', 'E2E Sales Report');

        const allTabs = vscode.window.tabGroups.all.flatMap((g) => g.tabs);
        const inspectorTabs = allTabs.filter((t) => t.label === 'DocType: E2E Demo Item');
        const graphTabs = allTabs.filter((t) => t.label === 'DocType Graph: E2E Demo Item');
        assert.equal(
            inspectorTabs.length,
            1,
            `Expected single reused DocType Inspector tab, found ${inspectorTabs.length}`,
        );
        assert.equal(graphTabs.length, 1, `Expected single DocType Graph tab, found ${graphTabs.length}`);
    });
});

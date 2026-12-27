import * as vscode from 'vscode';
import { EffectGateway } from '../commands/effects';
import { registerCommand } from '../common';
import { FRAPPE_NOTEBOOK_TYPE, FrappeNotebookController, FrappeNotebookSerializer } from '../notebook/frappeNotebook';
import { FrappeLanguageClient } from '../tree_view_helper';
import { SiteWorkbenchPanel } from '../views/site_workbench';
import { WebviewRegistry } from '../views/webview_session';

export interface WorkbenchFeatureDeps {
    serverId: string;
    webviewRegistry: WebviewRegistry;
    gateway?: EffectGateway;
    getClient: () => FrappeLanguageClient | undefined;
    getActiveBenchRoot: () => string | undefined;
    getActiveSite: () => string | undefined;
    getActiveInterpreterPath: () => string | undefined;
}

/**
 * Domain registrar for Live-Site Workbench features (Plan 09-C: F066, F067, F069, F080).
 * Enforces explicit user intent and Tier-2 modal confirmation before any live read or effect.
 */
export function registerWorkbenchFeature(deps: WorkbenchFeatureDeps): vscode.Disposable[] {
    const serverId = deps.serverId || 'frappe-vscode';

    const notebookController = new FrappeNotebookController({
        getActiveBenchRoot: deps.getActiveBenchRoot,
        getActiveSite: deps.getActiveSite,
        getActiveInterpreterPath: deps.getActiveInterpreterPath,
        gateway: deps.gateway,
    });

    const workbenchPanel = new SiteWorkbenchPanel({
        webviewRegistry: deps.webviewRegistry,
        getClient: deps.getClient,
        getActiveBenchRoot: deps.getActiveBenchRoot,
        getActiveSite: deps.getActiveSite,
    });

    return [
        notebookController,
        workbenchPanel,
        vscode.workspace.registerNotebookSerializer(FRAPPE_NOTEBOOK_TYPE, new FrappeNotebookSerializer(), {
            transientOutputs: true,
        }),
        registerCommand(`${serverId}.newSiteNotebook`, async () => {
            const cell = new vscode.NotebookCellData(
                vscode.NotebookCellKind.Code,
                '# Site-connected scratchpad cell (runs only on explicit Tier-2 confirmation)\nprint(frappe.get_list("ToDo", limit_page_length=5))\n',
                'python',
            );
            cell.metadata = { id: 'cell-1' };
            const doc = await vscode.workspace.openNotebookDocument(
                FRAPPE_NOTEBOOK_TYPE,
                new vscode.NotebookData([cell]),
            );
            await vscode.window.showNotebookDocument(doc);
        }),
        registerCommand(
            `${serverId}.peekRecords`,
            async (
                doctypeArg?: string | { doctypeName?: string; entityName?: string; label?: string; doctype?: string },
            ) => {
                const raw =
                    typeof doctypeArg === 'string'
                        ? doctypeArg
                        : doctypeArg?.doctypeName ||
                          doctypeArg?.doctype ||
                          doctypeArg?.entityName ||
                          doctypeArg?.label ||
                          '';
                const doctype =
                    raw.trim() ||
                    (await vscode.window.showInputBox({
                        title: 'Frappe: Quick Record Peeker (Read-Only, Permission-Enforced)',
                        prompt: 'DocType name (max 100 rows via frappe.client.get_list)',
                    }));
                if (!doctype) {
                    return;
                }
                await workbenchPanel.open('peek', { doctype });
            },
        ),
        registerCommand(
            `${serverId}.compareSiteMetadata`,
            async (
                doctypeArg?: string | { doctypeName?: string; entityName?: string; label?: string; doctype?: string },
            ) => {
                const raw =
                    typeof doctypeArg === 'string'
                        ? doctypeArg
                        : doctypeArg?.doctypeName ||
                          doctypeArg?.doctype ||
                          doctypeArg?.entityName ||
                          doctypeArg?.label ||
                          '';
                const doctype =
                    raw.trim() ||
                    (await vscode.window.showInputBox({
                        title: 'Frappe: Compare Site Metadata with Workspace (Read-Only)',
                        prompt: 'DocType name to diff against active site',
                    }));
                if (!doctype) {
                    return;
                }
                await workbenchPanel.open('compare', { doctype });
            },
        ),
        registerCommand(
            `${serverId}.openEndpointWorkbench`,
            async (
                endpointArg?:
                    string | { endpoint?: string; method?: string; entityName?: string; kind?: string; label?: string },
            ) => {
                const raw =
                    typeof endpointArg === 'string'
                        ? endpointArg
                        : endpointArg?.endpoint ||
                          endpointArg?.method ||
                          endpointArg?.entityName ||
                          (endpointArg?.kind === 'endpoint' ? endpointArg.label : '') ||
                          '';
                const endpoint =
                    raw.trim() ||
                    (await vscode.window.showInputBox({
                        title: 'Frappe: Open Endpoint HTTP Workbench',
                        prompt: 'Dotted whitelisted Python endpoint (e.g. my_app.api.get_summary)',
                    }));
                if (!endpoint) {
                    return;
                }
                await workbenchPanel.open('endpoint', { endpoint });
            },
        ),
    ];
}

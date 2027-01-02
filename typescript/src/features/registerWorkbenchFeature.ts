import * as vscode from 'vscode';
import { EffectGateway } from '../commands/effects';
import { registerCommand } from '../common';
import {
    exportActiveFrappeNotebook,
    FRAPPE_NOTEBOOK_TYPE,
    FrappeNotebookCellStatusBarProvider,
    FrappeNotebookController,
    FrappeNotebookSerializer,
} from '../notebook/frappeNotebook';
import { buildNotebookStarterCells } from '../notebook/frappeNotebookCore';
import { FrappeLanguageClient } from '../tree_view_helper';
import { SiteWorkbenchPanel } from '../views/site_workbench';
import { WebviewRegistry } from '../views/webview_session';

export interface WorkbenchFeatureDeps {
    serverId: string;
    extensionUri: vscode.Uri;
    webviewRegistry: WebviewRegistry;
    gateway?: EffectGateway;
    getClient: () => FrappeLanguageClient | undefined;
    getActiveBenchRoot: () => string | undefined;
    getActiveSite: () => string | undefined;
    getActiveInterpreterPath: () => string | undefined;
}

export interface WorkbenchFeatureHandle {
    readonly disposables: vscode.Disposable[];
    readonly refreshNotebookContext: () => void;
}

/**
 * Domain registrar for Live-Site Workbench features (Plan 09-C: F066, F067, F069, F080).
 * Enforces explicit user intent and Tier-2 confirmation before any live read or effect.
 */
export function registerWorkbenchFeature(deps: WorkbenchFeatureDeps): WorkbenchFeatureHandle {
    const serverId = deps.serverId || 'frappe-vscode';

    let cellStatusBarProvider: FrappeNotebookCellStatusBarProvider | undefined;
    const notebookController = new FrappeNotebookController({
        getActiveBenchRoot: deps.getActiveBenchRoot,
        getActiveSite: deps.getActiveSite,
        getActiveInterpreterPath: deps.getActiveInterpreterPath,
        gateway: deps.gateway,
        onContextChanged: () => cellStatusBarProvider?.refresh(),
    });

    cellStatusBarProvider = new FrappeNotebookCellStatusBarProvider(
        serverId,
        deps.getActiveSite,
        (notebook) => notebookController.getSessionRemainingMs(notebook),
        (cell) => notebookController.getCellDurationMs(cell),
    );

    const workbenchPanel = new SiteWorkbenchPanel({
        extensionUri: deps.extensionUri,
        webviewRegistry: deps.webviewRegistry,
        getClient: deps.getClient,
        getActiveBenchRoot: deps.getActiveBenchRoot,
        getActiveSite: deps.getActiveSite,
    });

    const disposables: vscode.Disposable[] = [
        notebookController,
        cellStatusBarProvider,
        vscode.notebooks.registerNotebookCellStatusBarItemProvider(FRAPPE_NOTEBOOK_TYPE, cellStatusBarProvider),
        workbenchPanel,
        vscode.workspace.registerNotebookSerializer(FRAPPE_NOTEBOOK_TYPE, new FrappeNotebookSerializer(), {
            transientOutputs: true,
        }),
        registerCommand(`${serverId}.newSiteNotebook`, async () => {
            const starterCells = buildNotebookStarterCells(deps.getActiveSite()).map((spec) => {
                const kind =
                    spec.language === 'markdown' ? vscode.NotebookCellKind.Markup : vscode.NotebookCellKind.Code;
                const cell = new vscode.NotebookCellData(kind, spec.source, spec.language);
                cell.metadata = { id: spec.id };
                return cell;
            });
            const doc = await vscode.workspace.openNotebookDocument(
                FRAPPE_NOTEBOOK_TYPE,
                new vscode.NotebookData(starterCells),
            );
            await vscode.window.showNotebookDocument(doc);
        }),
        registerCommand(`${serverId}.exportSiteNotebook`, async () => {
            await exportActiveFrappeNotebook();
        }),
        registerCommand(`${serverId}.revokeNotebookSession`, () => {
            const active = vscode.window.activeNotebookEditor?.notebook;
            notebookController.revokeSession(active);
            void vscode.window.showInformationMessage(
                'Notebook session approval revoked. Next cell run will prompt for confirmation.',
            );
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

    return {
        disposables,
        refreshNotebookContext: () => {
            notebookController.updateContext();
            cellStatusBarProvider?.refresh();
        },
    };
}

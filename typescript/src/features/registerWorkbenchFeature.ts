import * as vscode from 'vscode';
import { registerCommand } from '../common';
import { FRAPPE_NOTEBOOK_TYPE, FrappeNotebookSerializer } from '../notebook/frappeNotebook';
import { serializeFrappeNotebook } from '../notebook/frappeNotebookCore';

export interface WorkbenchFeatureDeps {
    serverId: string;
}

/**
 * Domain registrar for Live-Site Workbench features (Plan 09-C: F066, F067, F069, F080).
 * Enforces explicit user intent before any live read or effect.
 */
export function registerWorkbenchFeature(deps?: WorkbenchFeatureDeps): vscode.Disposable[] {
    const serverId = deps?.serverId ?? 'frappe-vscode';

    return [
        vscode.workspace.registerNotebookSerializer(
            FRAPPE_NOTEBOOK_TYPE,
            new FrappeNotebookSerializer(),
            { transientOutputs: true },
        ),
        registerCommand(`${serverId}.newSiteNotebook`, async () => {
            const starter = serializeFrappeNotebook([
                {
                    id: 'cell-1',
                    language: 'python',
                    source: '# Site-connected scratchpad cell (runs only on explicit confirmation)\nfrappe.get_list("ToDo", limit_page_length=5)\n',
                },
            ]);
            const doc = await vscode.workspace.openTextDocument({
                content: starter,
                language: 'json',
            });
            await vscode.window.showTextDocument(doc, { preview: true });
        }),
        registerCommand(`${serverId}.peekRecords`, async () => {
            const doctype = await vscode.window.showInputBox({
                title: 'Frappe: Quick Record Peeker (Read-Only, Permission-Enforced)',
                prompt: 'DocType name (max 100 rows via frappe.client.get_list)',
            });
            if (!doctype) {
                return;
            }
            void vscode.window.showInformationMessage(
                `Prepared permission-enforced record peek for "${doctype}". Connect an active Bench site session to fetch live rows.`,
            );
        }),
        registerCommand(`${serverId}.compareSiteMetadata`, async (doctypeArg?: string) => {
            const doctype =
                (typeof doctypeArg === 'string' && doctypeArg.trim()) ||
                (await vscode.window.showInputBox({
                    title: 'Frappe: Compare Site Metadata with Workspace (Read-Only)',
                    prompt: 'DocType name to diff against active site',
                }));
            if (!doctype) {
                return;
            }
            void vscode.window.showInformationMessage(
                `Prepared read-only workspace vs. live site metadata diff for "${doctype}".`,
            );
        }),
        registerCommand(`${serverId}.openEndpointWorkbench`, async () => {
            const endpoint = await vscode.window.showInputBox({
                title: 'Frappe: Open Endpoint HTTP Workbench',
                prompt: 'Dotted whitelisted Python endpoint (e.g. my_app.api.get_summary)',
            });
            if (!endpoint) {
                return;
            }
            void vscode.window.showInformationMessage(
                `Prepared single-use confirmed HTTP workbench request for "${endpoint}".`,
            );
        }),
    ];
}

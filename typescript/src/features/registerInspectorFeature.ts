import * as path from 'path';
import * as vscode from 'vscode';
import { registerCommand } from '../common';
import { FrappeExplorerProvider } from '../explorer/frappeExplorer';
import { buildDeskUrl, DeskRouteKind } from '../explorer/frappeExplorerCore';
import { FrappeLanguageClient, TreeViewHelper } from '../tree_view_helper';
import { DocTypeGraphPanel } from '../views/doctype_graph_webview';
import {
    DocTypeInspectorPayload,
    renderDocTypeInspectorHtml,
} from '../views/doctype_inspector_html';
import { createWebviewPanelOptions } from '../views/webview_session';

export interface InspectorFeatureDeps {
    serverId: string;
    treeViewHelper: TreeViewHelper;
    graphPanel: DocTypeGraphPanel;
    getClient?: () => FrappeLanguageClient | undefined;
}

export function registerInspectorFeature(deps: InspectorFeatureDeps): vscode.Disposable[] {
    const { serverId, treeViewHelper, graphPanel, getClient } = deps;
    const explorerProvider = new FrappeExplorerProvider(treeViewHelper);
    const explorerView = vscode.window.createTreeView('frappe_explorer', {
        treeDataProvider: explorerProvider,
        showCollapseAll: true,
    });

    return [
        explorerView,
        registerCommand(`${serverId}.openDocTypeInspector`, async (doctypeArg?: string) => {
            const client = getClient?.();
            if (!client) {
                void vscode.window.showInformationMessage('Frappe language server is not ready yet.');
                return;
            }
            const doctype =
                (typeof doctypeArg === 'string' && doctypeArg.trim()) ||
                (await vscode.window.showInputBox({
                    title: 'Frappe: Open DocType Inspector',
                    prompt: 'Enter DocType name (e.g. Sales Invoice)',
                }));
            if (!doctype) {
                return;
            }
            const payload = (await client.sendRequest('frappe/doctypeInspector', {
                doctype,
            })) as DocTypeInspectorPayload | null;
            if (!payload) {
                void vscode.window.showWarningMessage(`DocType "${doctype}" not found in workspace index.`);
                return;
            }
            const panel = vscode.window.createWebviewPanel(
                'frappe.doctypeInspector',
                `DocType: ${payload.doctype}`,
                vscode.ViewColumn.Beside,
                createWebviewPanelOptions(),
            );
            panel.webview.html = renderDocTypeInspectorHtml(payload, panel.webview.cspSource);
            panel.webview.onDidReceiveMessage(async (msg: { type?: string; doctype?: string }) => {
                if (msg?.type === 'compareSiteMetadata') {
                    await vscode.commands.executeCommand(`${serverId}.compareSiteMetadata`, msg.doctype ?? payload.doctype);
                }
            });
        }),
        registerCommand(`${serverId}.openInDesk`, async (doctypeArg?: string) => {
            const doctype =
                (typeof doctypeArg === 'string' && doctypeArg.trim()) ||
                (await vscode.window.showInputBox({
                    title: 'Frappe: Open in Desk',
                    prompt: 'DocType name (e.g. Sales Invoice)',
                }));
            if (!doctype) {
                return;
            }
            const routeKind = (await vscode.window.showQuickPick(
                ['list', 'form', 'customize', 'permissions'],
                { title: 'Select Desk Route' },
            )) as DeskRouteKind | undefined;
            if (!routeKind) {
                return;
            }
            const origin =
                (await vscode.window.showInputBox({
                    title: 'Active Site Origin',
                    value: 'http://localhost:8000',
                })) ?? '';
            const built = buildDeskUrl({ origin, doctype, routeKind });
            if (!built.ok || !built.url) {
                void vscode.window.showWarningMessage(built.reason ?? 'Unable to build Desk URL.');
                return;
            }
            await vscode.env.openExternal(vscode.Uri.parse(built.url));
        }),
        registerCommand(`${serverId}.showDocTypeGraph`, async (doctypeArg?: string) => {
            if (typeof doctypeArg === 'string' && doctypeArg.trim()) {
                await graphPanel.show(doctypeArg.trim());
                return;
            }
            const apps = await treeViewHelper.getDataFromServer();
            if (!apps || apps.length === 0) {
                void vscode.window.showInformationMessage('Frappe apps are not loaded yet.');
                return;
            }
            const activeFile = vscode.window.activeTextEditor?.document.fileName;
            if (activeFile) {
                const activeDir = path.dirname(activeFile);
                for (const app of apps) {
                    for (const modName in app.Modules) {
                        const mod = app.Modules[modName];
                        for (const dtName in mod.DocTypes) {
                            if (path.resolve(mod.DocTypes[dtName].Path) === path.resolve(activeDir)) {
                                await graphPanel.show(dtName);
                                return;
                            }
                        }
                    }
                }
            }
            const dtNames: Array<{ label: string; description: string }> = [];
            for (const app of apps) {
                for (const modName in app.Modules) {
                    const mod = app.Modules[modName];
                    for (const dtName in mod.DocTypes) {
                        dtNames.push({ label: dtName, description: `${app.Name} · ${mod.Name}` });
                    }
                }
            }
            dtNames.sort((a, b) => a.label.localeCompare(b.label));
            const picked = await vscode.window.showQuickPick(dtNames, {
                placeHolder: 'Select DocType to inspect relationship graph',
            });
            if (picked) {
                await graphPanel.show(picked.label);
            }
        }),
    ];
}

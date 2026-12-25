import * as path from 'path';
import * as vscode from 'vscode';
import { registerCommand } from '../common';
import { TreeViewHelper } from '../tree_view_helper';
import { DocTypeGraphPanel } from '../views/doctype_graph_webview';

export interface InspectorFeatureDeps {
    serverId: string;
    treeViewHelper: TreeViewHelper;
    graphPanel: DocTypeGraphPanel;
}

export function registerInspectorFeature(deps: InspectorFeatureDeps): vscode.Disposable[] {
    const { serverId, treeViewHelper, graphPanel } = deps;

    return [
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

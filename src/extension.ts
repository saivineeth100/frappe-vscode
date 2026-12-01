// Copyright (c) Microsoft Corporation. All rights reserved.
// Licensed under the MIT License.

import * as fs from 'fs-extra';
import * as path from 'path';
import * as vscode from 'vscode';
import { LanguageClient } from 'vscode-languageclient/node';
import { registerLogger, traceError, traceLog, traceVerbose } from './common/log/logging';
import {
    checkVersion,
    getInterpreterDetails,
    initializePython,
    onDidChangePythonInterpreter,
    resolveInterpreter,
} from './common/python';
import { restartServer } from './common/server';
import { checkIfConfigurationChanged, getInterpreterFromSetting } from './common/settings';
import { loadServerDefaults } from './common/setup';
import { getLSClientTraceLevel } from './common/utilities';
import { createOutputChannel, onDidChangeConfiguration, registerCommand } from './common/vscodeapi';
import { runBenchFindCommand } from './commands/bench_commands';
import { TreeViewHelper } from './tree_view_helper';
import {
    CustomTreeItem,
    FrappeDocTypeTree,
    FrappeReportTree,
    FrappeTreeViewProvider,
} from './views/apps_provider';

async function openFrappeDirFile(dirPath: string | undefined, extensions: string[]): Promise<void> {
    if (!dirPath) {
        return;
    }
    const baseName = path.basename(dirPath);
    for (const ext of extensions) {
        const candidate = path.join(dirPath, `${baseName}${ext}`);
        if (await fs.pathExists(candidate)) {
            const doc = await vscode.workspace.openTextDocument(candidate);
            await vscode.window.showTextDocument(doc, { preview: true });
            return;
        }
    }
    vscode.window.showInformationMessage(`No matching file found in ${dirPath}.`);
}

function getItemDirectory(item?: CustomTreeItem): string | undefined {
    if (item instanceof FrappeDocTypeTree) {
        return item.docType.Path;
    }
    if (item instanceof FrappeReportTree) {
        return item.frappeReport.Path;
    }
    return undefined;
}

let lsClient: LanguageClient | undefined;
let treeViewHelper: TreeViewHelper | undefined;
export async function activate(context: vscode.ExtensionContext): Promise<void> {
    // This is required to get server name and module. This should be
    // the first thing that we do in this extension.
    const serverInfo = loadServerDefaults();
    const serverName = serverInfo.name;
    const serverId = serverInfo.module;

    // Setup logging
    const outputChannel = createOutputChannel(serverName);
    context.subscriptions.push(outputChannel, registerLogger(outputChannel));

    const changeLogLevel = async (c: vscode.LogLevel, g: vscode.LogLevel) => {
        const level = getLSClientTraceLevel(c, g);
        await lsClient?.setTrace(level);
    };

    context.subscriptions.push(
        outputChannel.onDidChangeLogLevel(async (e) => {
            await changeLogLevel(e, vscode.env.logLevel);
        }),
        vscode.env.onDidChangeLogLevel(async (e) => {
            await changeLogLevel(outputChannel.logLevel, e);
        }),
    );

    // Log Server information
    traceLog(`Name: ${serverInfo.name}`);
    traceLog(`Module: ${serverInfo.module}`);
    traceVerbose(`Full Server Info: ${JSON.stringify(serverInfo)}`);

    treeViewHelper = new TreeViewHelper();
    const appTreeViewProvider = new FrappeTreeViewProvider(treeViewHelper);
    const appTreeView = vscode.window.createTreeView('frappe_apps', {
        treeDataProvider: appTreeViewProvider,
        showCollapseAll: true,
    });
    const statusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 50);
    treeViewHelper.setTreeView(appTreeView);
    treeViewHelper.setStatusBarItem(statusBarItem);
    context.subscriptions.push(appTreeView, statusBarItem);

    let benchLocation: string | undefined = undefined;
    const runServer = async () => {
        const interpreter = getInterpreterFromSetting(serverId);
        try {
            const configuredBenchPath = vscode.workspace
                .getConfiguration(serverId)
                .get<string>('benchPath')
                ?.trim();
            benchLocation = configuredBenchPath || runBenchFindCommand();
        } catch (error) {
            traceError(`Failed to locate Frappe bench: ${error}`);
        }
        if (!benchLocation) {
            traceError(
                'Frappe bench not found. Set "frappe-vscode.benchPath" or open a workspace inside a Frappe bench.',
            );
            treeViewHelper?.setError(
                'Frappe bench not found. Set "frappe-vscode.benchPath" or open a workspace inside a bench.',
            );
            return;
        }
        traceLog(`Using Frappe bench: ${benchLocation}`);

        let canStart = false;
        if (interpreter && interpreter.length > 0) {
            if (checkVersion(await resolveInterpreter(interpreter))) {
                traceVerbose(`Using interpreter from ${serverInfo.module}.interpreter: ${interpreter.join(' ')}`);
                canStart = true;
            }
        } else {
            const interpreterDetails = await getInterpreterDetails();
            if (interpreterDetails.path && interpreterDetails.path[0].includes(benchLocation)) {
                traceVerbose(`Using interpreter from Python extension: ${interpreterDetails.path.join(' ')}`);
                canStart = true;
            } else {
                traceError(
                    'Python interpreter missing or outside Frappe bench:\r\n' +
                        '[Option 1] Select the bench python interpreter using ms-python.python.\r\n' +
                        `[Option 2] Set an interpreter using "${serverId}.interpreter" setting.\r\n` +
                        'Please use Python 3.11 or greater (Frappe v15+).',
                );
            }
        }

        if (!canStart) {
            treeViewHelper?.setError(
                'Python interpreter missing or outside Frappe bench. Select the bench interpreter or set "frappe-vscode.interpreter".',
            );
            return;
        }

        treeViewHelper?.setLoading('Starting Frappe language server...');
        lsClient = await restartServer(
            serverId,
            serverName,
            outputChannel,
            benchLocation,
            lsClient,
            (client) => treeViewHelper?.attachClient(client),
        );
        if (lsClient) {
            traceLog('Language server started; waiting for Frappe app indexing...');
            treeViewHelper?.setIndexingPending();
        } else {
            traceError('Language server did not start; Frappe Apps tree view will remain empty.');
            treeViewHelper?.setError('Language server failed to start. Check Output for details.');
        }
    };
    context.subscriptions.push(
        onDidChangePythonInterpreter(async () => {
            await runServer();
        }),
        onDidChangeConfiguration(async (e: vscode.ConfigurationChangeEvent) => {
            if (checkIfConfigurationChanged(e, serverId)) {
                await runServer();
            }
        }),
        registerCommand(`${serverId}.restart`, async () => {
            await runServer();
        }),
        registerCommand(`${serverId}.refreshApps`, async () => {
            const refreshed = await treeViewHelper?.refreshFromServer();
            if (!refreshed) {
                await runServer();
            }
        }),
        registerCommand(`${serverId}.openDocTypeController`, async (item?: CustomTreeItem) => {
            const dirPath = getItemDirectory(item);
            await openFrappeDirFile(dirPath, ['.py', '.js', '.json']);
        }),
        registerCommand(`${serverId}.openDocTypeSchema`, async (item?: CustomTreeItem) => {
            const dirPath = getItemDirectory(item);
            await openFrappeDirFile(dirPath, ['.json']);
        }),
        registerCommand(`${serverId}.copyName`, async (item?: CustomTreeItem) => {
            const name = item?.getCopyName();
            if (name) {
                await vscode.env.clipboard.writeText(name);
                vscode.window.setStatusBarMessage(`Copied "${name}"`, 2500);
            }
        }),
        registerCommand(`${serverId}.findDocType`, async () => {
            const apps = await treeViewHelper?.getDataFromServer();
            if (!apps || apps.length === 0) {
                vscode.window.showInformationMessage('Frappe apps are not loaded yet.');
                return;
            }
            const items: (vscode.QuickPickItem & { dirPath: string })[] = [];
            for (const app of apps) {
                for (const modName in app.Modules) {
                    const mod = app.Modules[modName];
                    for (const dtName in mod.DocTypes) {
                        const dt = mod.DocTypes[dtName];
                        const fieldCount = Object.keys(dt.Fields ?? {}).length;
                        items.push({
                            label: `$(symbol-struct) ${dt.Name}`,
                            description: `${app.Name} › ${mod.Name}`,
                            detail: dt.description || `${fieldCount} field${fieldCount === 1 ? '' : 's'}`,
                            dirPath: dt.Path,
                        });
                    }
                }
            }
            const picked = await vscode.window.showQuickPick(items, {
                placeHolder: 'Select a Frappe DocType to open its controller',
                matchOnDescription: true,
                matchOnDetail: true,
            });
            if (picked) {
                await openFrappeDirFile(picked.dirPath, ['.py', '.js', '.json']);
            }
        }),
    );

    setImmediate(async () => {
        const interpreter = getInterpreterFromSetting(serverId);
        if (interpreter === undefined || interpreter.length === 0) {
            traceLog(`Python extension loading`);
            await initializePython(context.subscriptions);
            traceLog(`Python extension loaded`);
        } else {
            await runServer();
        }
    });
}

export async function deactivate(): Promise<void> {
    if (lsClient) {
        await lsClient.stop();
    }
}

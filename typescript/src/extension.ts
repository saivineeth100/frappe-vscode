// Copyright (c) Microsoft Corporation. All rights reserved.
// Licensed under the MIT License.

import * as fs from 'fs-extra';
import * as path from 'path';
import * as vscode from 'vscode';
import {
    checkIfConfigurationChanged,
    createOutputChannel,
    getInterpreterFromSetting,
    getLSClientTraceLevel,
    getProjectRoot,
    getWorkspaceFolders,
    getWorkspaceSettings,
    loadServerDefaults,
    onDidChangeConfiguration,
    PythonEnvironmentsProvider,
    registerCommand,
    registerLanguageStatusItem,
    registerLogger,
    restartServer,
    traceError,
    traceLog,
    traceVerbose,
    traceWarn,
    updateStatus,
} from './common';
import { discoverBenchLocation } from './commands/bench_commands';
import { EXTENSION_ROOT_DIR, TOOL_CONFIG } from './common/constants';
import { exportMcpConfigCommand, FrappeMcpProvider, McpReadyPayload } from './mcp/mcpProvider';
import { SkillAppVersion, syncSkillsToWorkspace } from './skills/skillSync';
import { FrappeLanguageClient, TreeViewHelper } from './tree_view_helper';
import { CustomTreeItem, FrappeDocTypeTree, FrappeReportTree, FrappeTreeViewProvider } from './views/apps_provider';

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

function isInterpreterInBench(interpreterPath: string, benchLocation: string): boolean {
    const normalizedInterpreter = path.normalize(interpreterPath);
    const normalizedBench = path.normalize(benchLocation);
    if (process.platform === 'win32') {
        return normalizedInterpreter.toLowerCase().includes(normalizedBench.toLowerCase());
    }
    return normalizedInterpreter.includes(normalizedBench);
}

function isIgnoredWatchPath(fsPath: string): boolean {
    const normalized = fsPath.replace(/\\/g, '/').toLowerCase();
    return (
        normalized.includes('/.git/') ||
        normalized.includes('/node_modules/') ||
        normalized.includes('/__pycache__/') ||
        normalized.includes('/env/') ||
        normalized.includes('/.venv/') ||
        normalized.includes('/venv/') ||
        /\/sites\/[^/]+\/(private|public|logs|locks)\//.test(normalized)
    );
}

function registerBenchFileWatcher(
    watchRoot: string,
    mode: 'bench' | 'single_app',
    client: FrappeLanguageClient,
    registerDisposable: (d: vscode.Disposable) => void,
): void {
    const patterns =
        mode === 'bench'
            ? [
                  new vscode.RelativePattern(watchRoot, 'apps/**'),
                  new vscode.RelativePattern(watchRoot, 'sites/apps.txt'),
                  new vscode.RelativePattern(watchRoot, 'sites/apps.json'),
              ]
            : [new vscode.RelativePattern(watchRoot, '**')];

    const pendingChanged = new Set<string>();
    const pendingDeleted = new Set<string>();
    let debounceTimer: NodeJS.Timeout | undefined;

    const flush = () => {
        debounceTimer = undefined;
        if (pendingChanged.size === 0 && pendingDeleted.size === 0) {
            return;
        }
        const changed = Array.from(pendingChanged);
        const deleted = Array.from(pendingDeleted);
        pendingChanged.clear();
        pendingDeleted.clear();
        if (client.isRunning()) {
            void client.sendNotification('frappe/filesChanged', { changed, deleted });
        }
    };

    const scheduleFlush = () => {
        if (debounceTimer) {
            clearTimeout(debounceTimer);
        }
        debounceTimer = setTimeout(flush, 750);
    };

    const onChangeOrCreate = (uri: vscode.Uri) => {
        if (uri.scheme !== 'file' || isIgnoredWatchPath(uri.fsPath)) {
            return;
        }
        pendingDeleted.delete(uri.fsPath);
        pendingChanged.add(uri.fsPath);
        scheduleFlush();
    };

    const onDelete = (uri: vscode.Uri) => {
        if (uri.scheme !== 'file' || isIgnoredWatchPath(uri.fsPath)) {
            return;
        }
        pendingChanged.delete(uri.fsPath);
        pendingDeleted.add(uri.fsPath);
        scheduleFlush();
    };

    for (const pattern of patterns) {
        const watcher = vscode.workspace.createFileSystemWatcher(pattern);
        registerDisposable(watcher);
        registerDisposable(watcher.onDidCreate(onChangeOrCreate));
        registerDisposable(watcher.onDidChange(onChangeOrCreate));
        registerDisposable(watcher.onDidDelete(onDelete));
    }

    registerDisposable({
        dispose: () => {
            if (debounceTimer) {
                clearTimeout(debounceTimer);
                debounceTimer = undefined;
            }
            pendingChanged.clear();
            pendingDeleted.clear();
        },
    });
}

let lsClient: FrappeLanguageClient | undefined;
let serverDisposables: vscode.Disposable[] = [];
let treeViewHelper: TreeViewHelper | undefined;
let mcpProvider: FrappeMcpProvider | undefined;
let activeBenchRoot: string | undefined;
let activeInterpreterPath: string | undefined;
let activeBenchApps: SkillAppVersion[] = [];
let isRestarting = false;
let restartTimer: NodeJS.Timeout | undefined;
let disposed = false;

async function setBenchContextKey(value: boolean): Promise<void> {
    try {
        await vscode.commands.executeCommand('setContext', 'frappe-vscode.isBenchWorkspace', value);
    } catch {
        // Ignore during host teardown
    }
}

async function stopCurrentClient(): Promise<void> {
    await setBenchContextKey(false);
    mcpProvider?.clearAll();
    activeBenchRoot = undefined;
    activeBenchApps = [];
    for (const disposable of serverDisposables) {
        try {
            disposable.dispose();
        } catch (ex) {
            traceVerbose(`Dispose ignored (${ex})`);
        }
    }
    serverDisposables = [];
    if (lsClient) {
        try {
            await lsClient.stop();
        } catch (ex) {
            traceVerbose(`Server: Stop ignored (${ex})`);
        }
        lsClient = undefined;
    }
}

export async function activate(context: vscode.ExtensionContext): Promise<void> {
    disposed = false;

    // This is required to get server name and module. This should be
    // the first thing that we do in this extension.
    const serverInfo = loadServerDefaults(EXTENSION_ROOT_DIR);
    const serverName = serverInfo.name;
    const serverId = serverInfo.module;

    // Setup logging
    const outputChannel = createOutputChannel(serverName);
    const mcpOutputChannel = createOutputChannel('Frappe AI / MCP');
    context.subscriptions.push(outputChannel, mcpOutputChannel, registerLogger(outputChannel));

    const pythonProvider = new PythonEnvironmentsProvider(TOOL_CONFIG);
    context.subscriptions.push(pythonProvider);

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
    mcpProvider = new FrappeMcpProvider();
    if (typeof vscode.lm?.registerMcpServerDefinitionProvider === 'function') {
        context.subscriptions.push(
            mcpProvider,
            vscode.lm.registerMcpServerDefinitionProvider('frappe-vscode.mcp', mcpProvider),
        );
    } else {
        context.subscriptions.push(mcpProvider);
    }
    const appTreeViewProvider = new FrappeTreeViewProvider(treeViewHelper);
    const appTreeView = vscode.window.createTreeView('frappe_apps', {
        treeDataProvider: appTreeViewProvider,
        showCollapseAll: true,
    });
    const statusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 50);
    treeViewHelper.setTreeView(appTreeView);
    treeViewHelper.setStatusBarItem(statusBarItem);
    context.subscriptions.push(appTreeView, statusBarItem);

    let serverRunStarted = false;
    const runServer = async (): Promise<void> => {
        if (disposed) {
            return;
        }
        serverRunStarted = true;
        if (isRestarting) {
            if (restartTimer) {
                clearTimeout(restartTimer);
            }
            restartTimer = setTimeout(() => {
                restartTimer = undefined;
                void runServer();
            }, 1000);
            return;
        }
        isRestarting = true;
        try {
            const workspaceRoots = getWorkspaceFolders().map((folder) => folder.uri.fsPath);
            let benchLocation: string | undefined;
            let discoveryMode: 'bench' | 'single_app' | 'none' = 'none';
            try {
                const configuredBenchPath = vscode.workspace
                    .getConfiguration(serverId)
                    .get<string>('benchPath')
                    ?.trim();
                const discovery = await discoverBenchLocation(workspaceRoots, configuredBenchPath);
                benchLocation = discovery.benchLocation;
                discoveryMode = discovery.mode;
            } catch (error) {
                traceError(`Failed to locate Frappe bench: ${error}`);
            }
            if (discoveryMode === 'none') {
                await stopCurrentClient();
                treeViewHelper?.attachClient(undefined);
                traceError(
                    'Frappe bench not found. Set "frappe-vscode.benchPath" or open a workspace inside a Frappe bench.',
                );
                updateStatus(
                    'Frappe bench not found. Set "frappe-vscode.benchPath" or open a workspace inside a bench.',
                    vscode.LanguageStatusSeverity.Error,
                );
                treeViewHelper?.setError(
                    'Frappe bench not found. Set "frappe-vscode.benchPath" or open a workspace inside a bench.',
                );
                return;
            }
            traceLog(
                benchLocation
                    ? `Using Frappe bench: ${benchLocation}`
                    : 'Running Frappe extension in single-app workspace mode.',
            );

            const projectRoot = await getProjectRoot();
            if (disposed) {
                return;
            }
            const workspaceSetting = await getWorkspaceSettings(serverId, projectRoot, TOOL_CONFIG, (resource) =>
                pythonProvider.getInterpreterDetails(resource),
            );
            if (disposed) {
                return;
            }

            const configuredInterpreter = getInterpreterFromSetting(serverId);
            let canStart = false;
            if (configuredInterpreter && configuredInterpreter.length > 0) {
                if (
                    pythonProvider.checkVersion(await pythonProvider.resolveInterpreter(workspaceSetting.interpreter))
                ) {
                    traceVerbose(
                        `Using interpreter from ${serverId}.interpreter: ${workspaceSetting.interpreter.join(' ')}`,
                    );
                    canStart = true;
                }
            } else if (workspaceSetting.interpreter.length > 0) {
                if (benchLocation && !isInterpreterInBench(workspaceSetting.interpreter[0], benchLocation)) {
                    traceWarn(
                        `Selected Python interpreter (${workspaceSetting.interpreter[0]}) is outside bench (${benchLocation}); continuing in static analysis mode.`,
                    );
                } else {
                    traceVerbose(`Using interpreter from Python extension: ${workspaceSetting.interpreter.join(' ')}`);
                }
                canStart = true;
            } else {
                traceError(
                    'Python interpreter missing:\r\n' +
                        '[Option 1] Select a Python 3.11+ interpreter using ms-python.python.\r\n' +
                        `[Option 2] Set an interpreter using "${serverId}.interpreter" setting.\r\n` +
                        'Please use Python 3.11 or greater (Frappe v15+).',
                );
            }

            if (!canStart) {
                await stopCurrentClient();
                treeViewHelper?.attachClient(undefined);
                updateStatus(
                    'Python interpreter missing or unsupported.',
                    vscode.LanguageStatusSeverity.Error,
                );
                treeViewHelper?.setError(
                    'Python interpreter missing or unsupported. Select a Python 3.11+ interpreter or set "frappe-vscode.interpreter".',
                );
                return;
            }

            const storageDir = context.globalStorageUri.fsPath;
            await fs.ensureDir(storageDir);

            treeViewHelper?.setLoading('Starting Frappe language server...');
            for (const disposable of serverDisposables) {
                try {
                    disposable.dispose();
                } catch (ex) {
                    traceVerbose(`Dispose ignored (${ex})`);
                }
            }
            serverDisposables = [];

            const resolvedBenchLocation = benchLocation;
            activeBenchRoot = resolvedBenchLocation;
            activeInterpreterPath = workspaceSetting.interpreter[0];
            const activeMode: 'bench' | 'single_app' = discoveryMode === 'bench' ? 'bench' : 'single_app';
            const watchRoot = resolvedBenchLocation || projectRoot.uri.fsPath;
            const mcpKey = resolvedBenchLocation || projectRoot.uri.fsPath;
            const result = await restartServer(
                {
                    settings: workspaceSetting,
                    serverId,
                    serverName,
                    outputChannel,
                    toolConfig: TOOL_CONFIG,
                    pythonProvider,
                    hooks: {
                        getLaunchEnvironment: () => ({
                            // eslint-disable-next-line @typescript-eslint/naming-convention
                            FRAPPE_BENCH_PATH: resolvedBenchLocation ?? '',
                            // eslint-disable-next-line @typescript-eslint/naming-convention
                            FRAPPE_VSCODE_STORAGE_DIR: storageDir,
                        }),
                        configureClient: ({ client, registerDisposable }) => {
                            treeViewHelper?.attachClient(client, registerDisposable);
                            registerDisposable(
                                client.onNotification(
                                    'frappe/benchDetected',
                                    (payload: { isBenchWorkspace?: boolean; apps?: SkillAppVersion[] }) => {
                                        activeBenchApps = Array.isArray(payload?.apps) ? payload.apps : [];
                                        void setBenchContextKey(Boolean(payload?.isBenchWorkspace));
                                    },
                                ),
                            );
                            registerDisposable(
                                client.onNotification('frappe/mcpReady', (payload: McpReadyPayload) => {
                                    if (payload?.url && payload?.token) {
                                        mcpProvider?.updateEndpoint(mcpKey, payload);
                                        mcpOutputChannel.info(
                                            `MCP Streamable HTTP listening at ${payload.url} (mode=${payload.mode ?? 'bench'})`,
                                        );
                                    }
                                }),
                            );
                            registerDisposable(
                                client.onNotification(
                                    'frappe/mcpLog',
                                    (event: {
                                        tool?: string;
                                        durationMs?: number;
                                        payloadBytes?: number;
                                        truncated?: boolean;
                                        error?: boolean;
                                    }) => {
                                        const tag = event?.error ? 'ERROR' : 'OK';
                                        const trunc = event?.truncated ? ' [truncated]' : '';
                                        mcpOutputChannel.info(
                                            `[${tag}] ${event?.tool ?? 'unknown'} · ${event?.durationMs ?? 0}ms · ${event?.payloadBytes ?? 0}B${trunc}`,
                                        );
                                    },
                                ),
                            );
                            registerBenchFileWatcher(watchRoot, activeMode, client, registerDisposable);
                        },
                    },
                },
                lsClient,
            );

            if (disposed) {
                if (result.client) {
                    try {
                        await result.client.stop();
                    } catch (ex) {
                        traceVerbose(`Stop after deactivation: ${ex}`);
                    }
                }
                for (const disposable of result.disposables) {
                    try {
                        disposable.dispose();
                    } catch (ex) {
                        traceVerbose(`Dispose after deactivation: ${ex}`);
                    }
                }
                return;
            }

            lsClient = result.client;
            serverDisposables = result.disposables;
            if (lsClient) {
                traceLog('Language server started; waiting for Frappe app indexing...');
                treeViewHelper?.setIndexingPending();
            } else {
                treeViewHelper?.attachClient(undefined);
                traceError('Language server did not start; Frappe Apps tree view will remain empty.');
                treeViewHelper?.setError('Language server failed to start. Check Output for details.');
            }
        } finally {
            isRestarting = false;
        }
    };

    context.subscriptions.push(
        pythonProvider.onDidChangeInterpreter(async () => {
            await runServer();
        }),
        onDidChangeConfiguration(async (e: vscode.ConfigurationChangeEvent) => {
            if (checkIfConfigurationChanged(e, serverId, TOOL_CONFIG.trackedSettings)) {
                await runServer();
            }
        }),
        registerLanguageStatusItem(serverId, serverName, `${serverId}.showLogs`),
        registerCommand(`${serverId}.showLogs`, () => {
            outputChannel.show();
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
        registerCommand(`${serverId}.copyMcpConfig`, async () => {
            await fs.ensureDir(context.globalStorageUri.fsPath);
            await exportMcpConfigCommand({
                extensionPath: EXTENSION_ROOT_DIR,
                storageDir: context.globalStorageUri.fsPath,
                benchRoot: activeBenchRoot,
                interpreterPath: activeInterpreterPath,
            });
        }),
        registerCommand(`${serverId}.reindexBench`, async () => {
            if (lsClient && lsClient.isRunning()) {
                await lsClient.sendNotification('frappe/reindex');
            } else {
                await runServer();
            }
        }),
        registerCommand(`${serverId}.syncSkills`, async () => {
            await syncSkillsToWorkspace({
                extensionRootDir: EXTENSION_ROOT_DIR,
                apps: activeBenchApps,
            });
        }),
        registerCommand(`${serverId}.openFileAtLine`, async (filePath?: string, line?: number) => {
            if (!filePath || !(await fs.pathExists(filePath))) {
                return;
            }
            const doc = await vscode.workspace.openTextDocument(filePath);
            const editor = await vscode.window.showTextDocument(doc, { preview: true });
            const lineIdx = Math.max(0, (line ?? 1) - 1);
            const pos = new vscode.Position(lineIdx, 0);
            editor.selection = new vscode.Selection(pos, pos);
            editor.revealRange(new vscode.Range(pos, pos), vscode.TextEditorRevealType.InCenter);
        }),
        registerCommand(`${serverId}.showQuickMenu`, async () => {
            const picked = await vscode.window.showQuickPick(
                [
                    { label: '$(search) Find DocType', command: `${serverId}.findDocType` },
                    { label: '$(plug) View MCP Server Status & Port', command: '__mcpStatus' },
                    { label: '$(export) Copy / Export .mcp.json for External Agents', command: `${serverId}.copyMcpConfig` },
                    { label: '$(sparkle) Sync AI Agent Skills to Workspace', command: `${serverId}.syncSkills` },
                    { label: '$(sync) Reindex Bench Cache', command: `${serverId}.reindexBench` },
                    { label: '$(output) Open Frappe AI / MCP Output Logs', command: '__openMcpLogs' },
                ],
                { placeHolder: 'Frappe Framework & AI Actions' },
            );
            if (!picked) {
                return;
            }
            if (picked.command === '__openMcpLogs') {
                mcpOutputChannel.show();
                return;
            }
            if (picked.command === '__mcpStatus') {
                const status = await treeViewHelper?.getMcpStatus();
                if (status?.running) {
                    vscode.window.showInformationMessage(
                        `Frappe MCP Server running on 127.0.0.1:${status.port} (${status.toolCount ?? 0} tools, ${status.resourceCount ?? 0} resources).`,
                    );
                } else {
                    vscode.window.showInformationMessage('Frappe MCP Server is currently stopped or disabled.');
                }
                return;
            }
            await vscode.commands.executeCommand(picked.command);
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
        if (disposed) {
            return;
        }
        const interpreter = getInterpreterFromSetting(serverId);
        if (interpreter === undefined || interpreter.length === 0) {
            traceLog('Python extension loading');
            await pythonProvider.initializePython(context.subscriptions);
            traceLog('Python extension loaded');
            if (!disposed && !serverRunStarted) {
                await runServer();
            }
        } else {
            await runServer();
        }
    });
}

export async function deactivate(): Promise<void> {
    disposed = true;
    if (restartTimer) {
        clearTimeout(restartTimer);
        restartTimer = undefined;
    }
    await stopCurrentClient();
}

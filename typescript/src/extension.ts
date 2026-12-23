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
import { dispatchTerminalCommand, formatBenchCommand } from './commands/bench_terminal_core';
import {
    generateFixturesSnippetCommand,
    newPatchCommand,
    newWhitelistedApiCommand,
} from './commands/scaffold_commands';
import { EXTENSION_ROOT_DIR, TOOL_CONFIG } from './common/constants';
import { exportMcpConfigCommand, FrappeMcpProvider, McpReadyPayload, ensureMcpStdioLauncher } from './mcp/mcpProvider';
import { FrappeSemanticTokensManager } from './semantic/semanticTokensProvider';
import { SkillAppVersion, syncSkillsToWorkspace } from './skills/skillSync';
import { FrappeTestController, resolveBenchExecutable } from './testing/frappeTestController';
import { FrappeLanguageClient, TreeViewHelper } from './tree_view_helper';
import { FrappeAiWebviewProvider } from './views/ai_mcp_webview';
import { FrappeAppsWebviewProvider } from './views/apps_webview';
import { DocTypeGraphPanel } from './views/doctype_graph_webview';
import { FrappeLogStreamer } from './views/log_streamer';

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

type DirectoryTarget = string | { dirPath?: string };

function runBenchTerminalCommand(
    name: string,
    cwd: string,
    executable: string,
    args: readonly string[],
): vscode.Terminal {
    const command = formatBenchCommand(executable, args, vscode.env.shell, process.platform);
    // hideFromUser prevents ms-python terminal auto-activation from injecting
    // `source .../activate` into stdin and colliding with interactive commands
    // such as `bench console`; show() surfaces the terminal right away.
    const term = vscode.window.createTerminal({
        name,
        cwd,
        hideFromUser: true,
        isTransient: true,
    });
    term.show();

    let shellIntegration = term.shellIntegration;
    dispatchTerminalCommand(
        {
            hasShellIntegration: () => Boolean(shellIntegration ?? term.shellIntegration),
            executeCommand: (cmd) => {
                const integration = shellIntegration ?? term.shellIntegration;
                if (integration) {
                    integration.executeCommand(cmd);
                } else {
                    term.sendText(cmd, true);
                }
            },
            sendText: (cmd) => term.sendText(cmd, true),
            onShellIntegrationReady: (listener) =>
                vscode.window.onDidChangeTerminalShellIntegration((event) => {
                    if (event.terminal === term) {
                        shellIntegration = event.shellIntegration;
                        listener();
                    }
                }),
            onClosed: (listener) =>
                vscode.window.onDidCloseTerminal((closed) => {
                    if (closed === term) {
                        listener();
                    }
                }),
        },
        command,
    );
    return term;
}

function getTargetDirectory(target?: DirectoryTarget): string | undefined {
    if (typeof target === 'string') {
        return target;
    }
    return target?.dirPath;
}

function isInterpreterInBench(interpreterPath: string, benchLocation: string): boolean {
    let resolvedInterpreter = path.resolve(interpreterPath);
    let resolvedBench = path.resolve(benchLocation);
    if (process.platform === 'win32') {
        resolvedInterpreter = resolvedInterpreter.toLowerCase();
        resolvedBench = resolvedBench.toLowerCase();
    }
    const rel = path.relative(resolvedBench, resolvedInterpreter);
    return rel === '' || (!rel.startsWith('..') && !path.isAbsolute(rel));
}

function isIgnoredWatchPath(fsPath: string, watchRoot?: string): boolean {
    const normalized = fsPath.replace(/\\/g, '/').toLowerCase();
    if (watchRoot) {
        const rootNorm = path.resolve(watchRoot).replace(/\\/g, '/').toLowerCase().replace(/\/+$/, '');
        if (normalized.startsWith(`${rootNorm}/env/`)) {
            return true;
        }
    }
    return (
        normalized.includes('/.git/') ||
        normalized.includes('/node_modules/') ||
        normalized.includes('/__pycache__/') ||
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
                  new vscode.RelativePattern(watchRoot, 'sites/currentsite.txt'),
                  new vscode.RelativePattern(watchRoot, 'sites/*/apps.txt'),
                  new vscode.RelativePattern(watchRoot, 'sites/*/site_config.json'),
              ]
            : [new vscode.RelativePattern(watchRoot, '**')];

    const pendingChanged = new Set<string>();
    const pendingDeleted = new Set<string>();
    let debounceTimer: NodeJS.Timeout | undefined;
    let maxWaitTimer: NodeJS.Timeout | undefined;

    const flush = () => {
        if (debounceTimer) {
            clearTimeout(debounceTimer);
        }
        if (maxWaitTimer) {
            clearTimeout(maxWaitTimer);
        }
        debounceTimer = undefined;
        maxWaitTimer = undefined;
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
        debounceTimer = setTimeout(flush, 250);
        maxWaitTimer ??= setTimeout(flush, 1000);
    };

    const onChangeOrCreate = (uri: vscode.Uri) => {
        if (uri.scheme !== 'file' || isIgnoredWatchPath(uri.fsPath, watchRoot)) {
            return;
        }
        pendingDeleted.delete(uri.fsPath);
        pendingChanged.add(uri.fsPath);
        scheduleFlush();
    };

    const onDelete = (uri: vscode.Uri) => {
        if (uri.scheme !== 'file' || isIgnoredWatchPath(uri.fsPath, watchRoot)) {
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
            if (maxWaitTimer) {
                clearTimeout(maxWaitTimer);
                maxWaitTimer = undefined;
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
let semanticTokensManager: FrappeSemanticTokensManager | undefined;
let activeBenchRoot: string | undefined;
let activeInterpreterPath: string | undefined;
let activeBenchApps: SkillAppVersion[] = [];
let defaultBenchSite: string | undefined;
let availableBenchSites: string[] = [];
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
    semanticTokensManager?.attachClient(undefined);
    activeBenchRoot = undefined;
    activeBenchApps = [];
    defaultBenchSite = undefined;
    availableBenchSites = [];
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
    semanticTokensManager = new FrappeSemanticTokensManager();
    if (typeof vscode.lm?.registerMcpServerDefinitionProvider === 'function') {
        context.subscriptions.push(
            mcpProvider,
            vscode.lm.registerMcpServerDefinitionProvider('frappe-vscode.mcp', mcpProvider),
        );
    } else {
        context.subscriptions.push(mcpProvider);
    }
    const appsWebviewProvider = new FrappeAppsWebviewProvider(treeViewHelper, openFrappeDirFile);
    const appsWebviewRegistration = vscode.window.registerWebviewViewProvider('frappe_apps', appsWebviewProvider, {
        webviewOptions: { retainContextWhenHidden: true },
    });
    const aiWebviewProvider = new FrappeAiWebviewProvider(treeViewHelper, () => mcpOutputChannel.show());
    const aiWebviewRegistration = vscode.window.registerWebviewViewProvider('frappe_ai_mcp', aiWebviewProvider, {
        webviewOptions: { retainContextWhenHidden: true },
    });
    const statusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 50);
    treeViewHelper.setStatusBarItem(statusBarItem);

    const activeSiteStateKey = 'frappe-vscode.activeSite';
    const siteStatusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 49);
    siteStatusBarItem.command = `${serverId}.switchSite`;
    const getActiveSite = (): string | undefined =>
        context.workspaceState.get<string>(activeSiteStateKey) ?? defaultBenchSite;

    let siteApps = new Set<string>();
    let siteAppsSource = 'bench';
    const readEditorContext = (site = getActiveSite()) => {
        const config = vscode.workspace.getConfiguration(serverId);
        const disabledBySite = config.get<Record<string, string[]>>('lsp.disabledAppsBySite', {});
        return {
            site: site ?? null,
            disabledApps: config.get<string[]>('lsp.disabledApps', []),
            disabledBySite: Object.entries(disabledBySite).map(([siteName, apps]) => ({ site: siteName, apps })),
        };
    };

    const configureEditor = (client = lsClient, site = getActiveSite()) => {
        if (client?.isRunning()) {
            void client.sendNotification('frappe/configureEditor', readEditorContext(site));
        }
    };

    const configureLspApps = async (forSite: boolean) => {
        const site = getActiveSite();
        if (forSite && !site) {
            vscode.window.showInformationMessage('Select a Frappe site first.');
            return;
        }
        const config = vscode.workspace.getConfiguration(serverId);
        const workspace = config.get<string[]>('lsp.disabledApps', []);
        const bySite = config.get<Record<string, string[]>>('lsp.disabledAppsBySite', {});
        const disabled = new Set(forSite && site ? bySite[site] ?? [] : workspace);
        const inherited = new Set(forSite ? workspace : []);
        const names = new Set([...activeBenchApps.map((app) => app.name), ...disabled, ...inherited]);
        const items = [...names].sort().map((name) => ({
            label: name,
            description: [
                siteApps.has(name) ? 'In selected app list' : 'Outside selected app list',
                inherited.has(name) ? 'Disabled by workspace' : undefined,
            ].filter(Boolean).join(' · '),
            picked: disabled.has(name) || inherited.has(name),
        }));
        const selected = await vscode.window.showQuickPick(items, {
            canPickMany: true,
            placeHolder: forSite ? 'Disable Frappe editor features for apps on ' + site : 'Disable Frappe editor features for apps in this workspace',
        });
        if (!selected) {
            return;
        }
        const excluded = selected.map((item) => item.label).filter((name) => !inherited.has(name));
        if (forSite && site) {
            await config.update('lsp.disabledAppsBySite', { ...bySite, [site]: excluded }, vscode.ConfigurationTarget.Workspace);
        } else {
            await config.update('lsp.disabledApps', excluded, vscode.ConfigurationTarget.Workspace);
        }
    };

    const testController = new FrappeTestController(treeViewHelper, getActiveSite);
    const graphPanel = new DocTypeGraphPanel(treeViewHelper, openFrappeDirFile);
    const logStreamer = new FrappeLogStreamer(treeViewHelper);

    const updateActiveSiteUI = () => {
        const site = getActiveSite();
        testController.setBenchContext(activeBenchRoot, site);
        logStreamer.setBenchRoot(activeBenchRoot);
        if (!activeBenchRoot || availableBenchSites.length === 0) {
            siteStatusBarItem.hide();
            return;
        }
        siteStatusBarItem.text = `$(server-environment) Site: ${site ?? 'Select'}`;
        siteStatusBarItem.tooltip = siteAppsSource === 'bench'
            ? 'Active Frappe Site · Using bench-wide app list'
            : 'Active Frappe Site · Click to switch';
        siteStatusBarItem.show();
    };

    context.subscriptions.push(
        appsWebviewProvider,
        appsWebviewRegistration,
        aiWebviewProvider,
        aiWebviewRegistration,
        treeViewHelper,
        semanticTokensManager,
        statusBarItem,
        siteStatusBarItem,
        testController,
        graphPanel,
        logStreamer,
    );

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
            await ensureMcpStdioLauncher(EXTENSION_ROOT_DIR, storageDir);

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
                    editorContext: readEditorContext(),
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
                            // VS Code does not forward launch.json `env` across Remote SSH / DevContainer
                            // extension hosts. Default USE_DEBUGPY=True in Development mode so `_debug_server.py`
                            // attaches to port 5678 when listening (and safely skips on ConnectionRefused).
                            ...(context.extensionMode === vscode.ExtensionMode.Development &&
                            process.env.USE_DEBUGPY === undefined
                                ? {
                                      // eslint-disable-next-line @typescript-eslint/naming-convention
                                      USE_DEBUGPY: 'True',
                                  }
                                : {}),
                        }),
                        configureClient: ({ client, registerDisposable }) => {
                            treeViewHelper?.attachClient(client, registerDisposable, () => {
                                semanticTokensManager?.refresh();
                            });
                            semanticTokensManager?.attachClient(client);
                            registerDisposable(client.onNotification(
                                'frappe/editorContextChanged',
                                (payload: { apps?: string[]; source?: string }) => {
                                    siteApps = new Set(payload.apps ?? []);
                                    siteAppsSource = payload.source ?? 'bench';
                                    semanticTokensManager?.refresh();
                                    updateActiveSiteUI();
                                },
                            ));
                            registerDisposable(
                                client.onNotification(
                                    'frappe/benchDetected',
                                    (payload: {
                                        isBenchWorkspace?: boolean;
                                        mode?: string;
                                        benchRoot?: string;
                                        defaultSite?: string | null;
                                        availableSites?: string[];
                                        pythonVersion?: string;
                                        apps?: SkillAppVersion[];
                                    }) => {
                                        activeBenchApps = Array.isArray(payload?.apps) ? payload.apps : [];
                                        defaultBenchSite = payload?.defaultSite ?? undefined;
                                        availableBenchSites = Array.isArray(payload?.availableSites)
                                            ? payload.availableSites
                                            : [];
                                        const storedSite = context.workspaceState.get<string>(activeSiteStateKey);
                                        if (
                                            (!storedSite ||
                                                (availableBenchSites.length > 0 &&
                                                    !availableBenchSites.includes(storedSite))) &&
                                            defaultBenchSite
                                        ) {
                                            void context.workspaceState.update(activeSiteStateKey, defaultBenchSite);
                                        }
                                        treeViewHelper?.handleBenchDetected(payload);
                                        updateActiveSiteUI();
                                        void setBenchContextKey(Boolean(payload?.isBenchWorkspace));
                                    },
                                ),
                            );
                            registerDisposable(
                                client.onNotification('frappe/mcpReady', (payload: McpReadyPayload) => {
                                    treeViewHelper?.handleMcpReady(payload);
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
                semanticTokensManager?.attachClient(undefined);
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
            if (e.affectsConfiguration(serverId + '.lsp')) {
                configureEditor();
            }
            if (e.affectsConfiguration(`${serverId}.semanticHighlighting`)) {
                semanticTokensManager?.handleConfigurationChanged();
            }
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
        registerCommand(`${serverId}.openDocTypeController`, async (target?: DirectoryTarget) => {
            const dirPath = getTargetDirectory(target);
            await openFrappeDirFile(dirPath, ['.py', '.js', '.json']);
        }),
        registerCommand(`${serverId}.openDocTypeSchema`, async (target?: DirectoryTarget) => {
            const dirPath = getTargetDirectory(target);
            await openFrappeDirFile(dirPath, ['.json']);
        }),
        registerCommand(`${serverId}.copyName`, async (target?: string | { label?: string; name?: string }) => {
            const name = typeof target === 'string' ? target : target?.label ?? target?.name;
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
            if (!lsClient?.isRunning()) {
                await runServer();
            }
            const client = lsClient;
            if (!client?.isRunning()) {
                vscode.window.showErrorMessage('Frappe language server is unavailable.');
                return;
            }
            await vscode.window.withProgress(
                { location: vscode.ProgressLocation.Notification, title: 'Rebuilding Frappe bench cache' },
                async () => {
                    try {
                        const result = await client.sendRequest<{ ok: boolean }>('frappe/reindex', {});
                        if (!result.ok) {
                            vscode.window.showErrorMessage('Frappe could not rebuild the cache. Check the Frappe output log.');
                            return;
                        }
                        vscode.window.setStatusBarMessage('Frappe bench cache rebuilt', 5000);
                    } catch (error) {
                        vscode.window.showErrorMessage('Frappe cache rebuild failed. Check the Frappe output log.');
                        traceError(String(error));
                    }
                },
            );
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
                    { label: '$(type-hierarchy) Show DocType Relationship Graph', command: `${serverId}.showDocTypeGraph` },
                    { label: '$(server-environment) Switch Active Frappe Site', command: `${serverId}.switchSite` },
                    { label: '$(add) Scaffold: New Patch', command: `${serverId}.newPatch` },
                    { label: '$(symbol-method) Scaffold: New Whitelisted API / Job', command: `${serverId}.newWhitelistedApi` },
                    { label: '$(filter) Scaffold: Generate Fixture Filter Snippet', command: `${serverId}.generateFixturesSnippet` },
                    { label: '$(terminal) Stream Bench Logs', command: `${serverId}.streamBenchLogs` },
                    { label: '$(play) Bench: Migrate Active Site', command: `${serverId}.benchMigrate` },
                    { label: '$(plug) View MCP Server Status & Port', command: '__mcpStatus' },
                    { label: '$(export) Copy / Export .mcp.json for External Agents', command: `${serverId}.copyMcpConfig` },
                    { label: '$(sparkle) Sync AI Agent Skills to Workspace', command: `${serverId}.syncSkills` },
                    { label: '$(sync) Reindex Bench Cache', command: `${serverId}.reindexBench` },
                    { label: '$(debug-restart) Restart Language Server', command: `${serverId}.restart` },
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
        registerCommand(
            `${serverId}.peekHookLocations`,
            async (uriStr?: string, line?: number, rawLocations?: Array<{ uri: string; line: number }>) => {
                if (!uriStr || !Array.isArray(rawLocations) || rawLocations.length === 0) {
                    return;
                }
                const docUri = vscode.Uri.parse(uriStr);
                const pos = new vscode.Position(Math.max(0, line ?? 0), 0);
                const locs = rawLocations.map((loc) => {
                    const targetPos = new vscode.Position(Math.max(0, loc.line ?? 0), 0);
                    return new vscode.Location(vscode.Uri.parse(loc.uri), targetPos);
                });
                await vscode.commands.executeCommand('editor.action.peekLocations', docUri, pos, locs, 'peek');
            },
        ),
        registerCommand(`${serverId}.showDocTypeGraph`, async (doctypeArg?: string) => {
            if (typeof doctypeArg === 'string' && doctypeArg.trim()) {
                await graphPanel.show(doctypeArg.trim());
                return;
            }
            const apps = await treeViewHelper?.getDataFromServer();
            if (!apps || apps.length === 0) {
                vscode.window.showInformationMessage('Frappe apps are not loaded yet.');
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
        registerCommand(serverId + '.configureWorkspaceLspApps', () => configureLspApps(false)),
        registerCommand(serverId + '.configureSiteLspApps', () => configureLspApps(true)),
        registerCommand(`${serverId}.switchSite`, async () => {
            const siteInfo = await treeViewHelper?.getAvailableSites();
            if (siteInfo?.sites) {
                availableBenchSites = siteInfo.sites;
                if (siteInfo.defaultSite !== undefined) {
                    defaultBenchSite = siteInfo.defaultSite ?? undefined;
                }
            }
            if (!activeBenchRoot || availableBenchSites.length === 0) {
                vscode.window.showInformationMessage('No Frappe sites found under sites/.');
                return;
            }
            const current = getActiveSite();
            const items: Array<vscode.QuickPickItem & { site?: string; setDefault?: boolean }> =
                availableBenchSites.map((site) => ({
                    label: site === current ? `$(check) ${site}` : site,
                    description: site === defaultBenchSite ? 'currentsite.txt' : undefined,
                    site,
                }));
            if (current) {
                items.push({ label: '', kind: vscode.QuickPickItemKind.Separator });
                items.push({
                    label: `$(save) Set "${current}" as Bench Default (bench use)`,
                    description: 'Updates sites/currentsite.txt via bench CLI',
                    setDefault: true,
                    site: current,
                });
            }
            const picked = await vscode.window.showQuickPick(items, {
                placeHolder: 'Select active Frappe site for this workspace',
            });
            if (!picked?.site) {
                return;
            }
            if (picked.setDefault) {
                const benchExe = (await resolveBenchExecutable(activeBenchRoot)) ?? 'bench';
                runBenchTerminalCommand('Frappe Bench', activeBenchRoot, benchExe, ['use', picked.site]);
                defaultBenchSite = picked.site;
                configureEditor();
                updateActiveSiteUI();
                return;
            }
            await context.workspaceState.update(activeSiteStateKey, picked.site);
            configureEditor();
            updateActiveSiteUI();
            vscode.window.setStatusBarMessage(`Active Frappe site switched to "${picked.site}"`, 3000);
        }),
        registerCommand(`${serverId}.benchMigrate`, async () => {
            const site = getActiveSite();
            if (!activeBenchRoot || !site) {
                vscode.window.showWarningMessage('Select an active Frappe site first.');
                return;
            }
            const benchExe = (await resolveBenchExecutable(activeBenchRoot)) ?? 'bench';
            runBenchTerminalCommand(`Frappe: ${site}`, activeBenchRoot, benchExe, ['--site', site, 'migrate']);
        }),
        registerCommand(`${serverId}.benchBuild`, async () => {
            if (!activeBenchRoot) {
                vscode.window.showWarningMessage('Open a Frappe bench workspace first.');
                return;
            }
            const appNames = activeBenchApps.map((a) => a.name);
            const pickedApp =
                appNames.length > 0
                    ? await vscode.window.showQuickPick(['All Apps', ...appNames], {
                          placeHolder: 'Select app to build assets for',
                      })
                    : 'All Apps';
            if (!pickedApp) {
                return;
            }
            const benchExe = (await resolveBenchExecutable(activeBenchRoot)) ?? 'bench';
            const args = pickedApp === 'All Apps' ? ['build'] : ['build', '--app', pickedApp];
            runBenchTerminalCommand('Frappe Build', activeBenchRoot, benchExe, args);
        }),
        registerCommand(`${serverId}.benchClearCache`, async () => {
            const site = getActiveSite();
            if (!activeBenchRoot || !site) {
                vscode.window.showWarningMessage('Select an active Frappe site first.');
                return;
            }
            const benchExe = (await resolveBenchExecutable(activeBenchRoot)) ?? 'bench';
            runBenchTerminalCommand(`Frappe: ${site}`, activeBenchRoot, benchExe, [
                '--site',
                site,
                'clear-cache',
            ]);
        }),
        registerCommand(`${serverId}.benchConsole`, async () => {
            const site = getActiveSite();
            if (!activeBenchRoot || !site) {
                vscode.window.showWarningMessage('Select an active Frappe site first.');
                return;
            }
            const benchExe = (await resolveBenchExecutable(activeBenchRoot)) ?? 'bench';
            runBenchTerminalCommand(`Frappe Console: ${site}`, activeBenchRoot, benchExe, [
                '--site',
                site,
                'console',
            ]);
        }),
        registerCommand(`${serverId}.newPatch`, () => newPatchCommand(treeViewHelper!)),
        registerCommand(`${serverId}.newWhitelistedApi`, () => newWhitelistedApiCommand(treeViewHelper!)),
        registerCommand(`${serverId}.generateFixturesSnippet`, () => generateFixturesSnippetCommand(treeViewHelper!)),
        registerCommand(`${serverId}.streamBenchLogs`, () => logStreamer.streamLogCommand()),
        registerCommand(`${serverId}.findDocType`, async () => {
            const apps = await treeViewHelper?.getDataFromServer();
            if (!apps || apps.length === 0) {
                vscode.window.showInformationMessage('Frappe apps are not loaded yet.');
                return;
            }

            interface FrappeQuickPickItem extends vscode.QuickPickItem {
                itemName?: string;
                dirPath?: string;
                kindType?: 'doctype' | 'report';
            }

            const btnJs: vscode.QuickInputButton = {
                iconPath: new vscode.ThemeIcon('code'),
                tooltip: 'Open Client Script (.js)',
            };
            const btnJson: vscode.QuickInputButton = {
                iconPath: new vscode.ThemeIcon('json'),
                tooltip: 'Open JSON Schema (.json)',
            };
            const btnCopy: vscode.QuickInputButton = {
                iconPath: new vscode.ThemeIcon('copy'),
                tooltip: 'Copy Name',
            };

            const buildItems = (mode: 'all' | 'doctype' | 'report'): FrappeQuickPickItem[] => {
                const list: FrappeQuickPickItem[] = [];
                for (const app of apps) {
                    const appItems: FrappeQuickPickItem[] = [];
                    for (const modName in app.Modules) {
                        const mod = app.Modules[modName];
                        if (mode !== 'report') {
                            for (const dtName in mod.DocTypes) {
                                const dt = mod.DocTypes[dtName];
                                const fieldCount = Object.keys(dt.Fields ?? {}).length;
                                const summary = dt.description ? ` — ${dt.description}` : '';
                                appItems.push({
                                    label: `$(symbol-struct) ${dt.Name}`,
                                    description: `${mod.Name} · ${fieldCount}f${summary}`,
                                    itemName: dt.Name,
                                    dirPath: dt.Path,
                                    kindType: 'doctype',
                                    buttons: [btnJs, btnJson, btnCopy],
                                });
                            }
                        }
                        if (mode !== 'doctype') {
                            for (const repName in mod.Reports) {
                                const rep = mod.Reports[repName];
                                appItems.push({
                                    label: `$(graph-line) ${rep.Name}`,
                                    description: `${mod.Name} · ${rep.ReportType ?? 'Report'}`,
                                    itemName: rep.Name,
                                    dirPath: rep.Path,
                                    kindType: 'report',
                                    buttons: [btnJson, btnCopy],
                                });
                            }
                        }
                    }
                    if (appItems.length > 0) {
                        appItems.sort((a, b) => (a.itemName ?? '').localeCompare(b.itemName ?? ''));
                        list.push({
                            label: app.Version ? `${app.Name}  v${app.Version}` : app.Name,
                            kind: vscode.QuickPickItemKind.Separator,
                        });
                        list.push(...appItems);
                    }
                }
                return list;
            };

            let filterMode: 'all' | 'doctype' | 'report' = 'all';
            const qp = vscode.window.createQuickPick<FrappeQuickPickItem>();
            const syncQuickPick = () => {
                const modeLabel = filterMode === 'all' ? 'All' : filterMode === 'doctype' ? 'DocTypes' : 'Reports';
                const nextLabel = filterMode === 'all' ? 'DocTypes' : filterMode === 'doctype' ? 'Reports' : 'All';
                qp.title = `Frappe: Go to DocType or Report (${modeLabel})`;
                qp.placeholder = 'Search by DocType, Report, or Module  ·  Enter opens .py  ·  Buttons: .js / .json / Copy';
                qp.matchOnDescription = true;
                qp.buttons = [
                    {
                        iconPath: new vscode.ThemeIcon('filter'),
                        tooltip: `Filter: ${modeLabel} (click for ${nextLabel})`,
                    },
                ];
                qp.items = buildItems(filterMode);
            };
            syncQuickPick();

            qp.onDidTriggerButton(() => {
                filterMode = filterMode === 'all' ? 'doctype' : filterMode === 'doctype' ? 'report' : 'all';
                syncQuickPick();
            });

            qp.onDidTriggerItemButton(async (ev) => {
                const target = ev.item;
                if (!target.dirPath) {
                    return;
                }
                if (ev.button === btnCopy && target.itemName) {
                    await vscode.env.clipboard.writeText(target.itemName);
                    vscode.window.setStatusBarMessage(`Copied "${target.itemName}"`, 2500);
                    return;
                }
                qp.hide();
                if (ev.button === btnJson) {
                    await openFrappeDirFile(target.dirPath, ['.json']);
                } else if (ev.button === btnJs) {
                    await openFrappeDirFile(target.dirPath, ['.js', '.py', '.json']);
                }
            });

            qp.onDidAccept(async () => {
                const picked = qp.selectedItems[0];
                if (!picked?.dirPath) {
                    return;
                }
                qp.hide();
                await openFrappeDirFile(picked.dirPath, ['.py', '.js', '.json']);
            });

            qp.onDidHide(() => qp.dispose());
            qp.show();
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

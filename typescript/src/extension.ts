// Copyright (c) Microsoft Corporation. All rights reserved.
// Licensed under the MIT License.

import * as fs from 'fs-extra';
import * as path from 'path';
import * as vscode from 'vscode';
import { discoverBenchLocation } from './commands/bench_commands';
import { registerCacheCommands } from './commands/cache_commands';
import { EffectGateway, createNodeEffectExecutor } from './commands/effects';
import {
    SessionManager,
    WatcherBatcher,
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
    requestThemedApproval,
    restartServer,
    traceError,
    traceLog,
    traceVerbose,
    traceWarn,
    updateStatus,
    validateBenchDetectedPayload,
    validateEditorContextChangedPayload,
    validateMcpReadyPayload,
} from './common';
import { EXTENSION_ROOT_DIR, TOOL_CONFIG } from './common/constants';
import { registerDiagnosticsFeature } from './diagnostics/actions';
import { readDiagnosticSettings } from './diagnostics/settings';
import { registerAiFeature } from './features/registerAiFeature';
import { registerBenchFeature } from './features/registerBenchFeature';
import { getAuthorizedRoots, openFrappeDirFile, registerEditorFeature } from './features/registerEditorFeature';
import { registerInspectorFeature } from './features/registerInspectorFeature';
import { registerWorkbenchFeature } from './features/registerWorkbenchFeature';
import { FrappeMcpProvider, McpReadyPayload, ensureMcpStdioLauncher } from './mcp/mcpProvider';
import { FrappeSemanticTokensManager } from './semantic/semanticTokensProvider';
import { SkillAppVersion } from './skills/skillSync';
import { FrappeTestController } from './testing/frappeTestController';
import { FrappeMajorVersion, normalizeFrappeMajorVersion, TestTreeLayout } from './testing/frappeTestCore';
import { FrappeLanguageClient, TreeViewHelper } from './tree_view_helper';
import { FrappeAiWebviewProvider } from './views/ai_mcp_webview';
import { DocTypeGraphPanel } from './views/doctype_graph_webview';
import { FrappeLogStreamer } from './views/log_streamer';
import { WebviewRegistry } from './views/webview_session';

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
                  new vscode.RelativePattern(watchRoot, 'sites/common_site_config.json'),
                  new vscode.RelativePattern(watchRoot, 'sites/*/apps.txt'),
                  new vscode.RelativePattern(watchRoot, 'sites/*/site_config.json'),
              ]
            : [new vscode.RelativePattern(watchRoot, '**')];

    const batcher = new WatcherBatcher(watchRoot, (changed, deleted) => {
        if (client.isRunning()) {
            void client.sendNotification('frappe/filesChanged', { changed, deleted });
        }
    });

    const onChangeOrCreate = (uri: vscode.Uri) => {
        if (uri.scheme === 'file') {
            batcher.recordChange(uri.fsPath);
        }
    };

    const onDelete = (uri: vscode.Uri) => {
        if (uri.scheme === 'file') {
            batcher.recordDelete(uri.fsPath);
        }
    };

    for (const pattern of patterns) {
        const watcher = vscode.workspace.createFileSystemWatcher(pattern);
        registerDisposable(watcher);
        registerDisposable(watcher.onDidCreate(onChangeOrCreate));
        registerDisposable(watcher.onDidChange(onChangeOrCreate));
        registerDisposable(watcher.onDidDelete(onDelete));
    }

    registerDisposable({ dispose: () => batcher.dispose() });
}

let lsClient: FrappeLanguageClient | undefined;
let serverDisposables: vscode.Disposable[] = [];
let sessionManager: SessionManager | undefined;
let activeSessionId: string | undefined;
let effectGateway: EffectGateway | undefined;
let webviewRegistry: WebviewRegistry | undefined;
let treeViewHelper: TreeViewHelper | undefined;
let mcpProvider: FrappeMcpProvider | undefined;
let semanticTokensManager: FrappeSemanticTokensManager | undefined;
let activeTestController: FrappeTestController | undefined;
let activeLogStreamer: FrappeLogStreamer | undefined;
let activeBenchRoot: string | undefined;
let activeInterpreterPath: string | undefined;
let activeBenchApps: SkillAppVersion[] = [];
let activeFrappeMajorVersion: FrappeMajorVersion = FrappeMajorVersion.Unknown;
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
    activeFrappeMajorVersion = FrappeMajorVersion.Unknown;
    activeTestController?.setBenchContext(undefined, undefined, FrappeMajorVersion.Unknown);
    activeLogStreamer?.setBenchRoot(undefined, undefined);
    activeBenchRoot = undefined;
    activeBenchApps = [];
    defaultBenchSite = undefined;
    availableBenchSites = [];
    if (activeSessionId && sessionManager) {
        await sessionManager.releaseSession(activeSessionId);
        activeSessionId = undefined;
    }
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

export interface FrappeExtensionTestApi {
    readonly getClient: () => FrappeLanguageClient | undefined;
    readonly getMcpEndpoint: () => McpReadyPayload | undefined;
    readonly getTreeViewHelper: () => TreeViewHelper | undefined;
    readonly getTestController: () => FrappeTestController | undefined;
    readonly getActiveBenchRoot: () => string | undefined;
    readonly getActiveSite: () => string | undefined;
    readonly getStorageDir: () => string;
}

export async function activate(context: vscode.ExtensionContext): Promise<FrappeExtensionTestApi | undefined> {
    disposed = false;

    const serverInfo = loadServerDefaults(EXTENSION_ROOT_DIR);
    const serverName = serverInfo.name;
    const serverId = serverInfo.module;

    const outputChannel = createOutputChannel(serverName);
    const mcpOutputChannel = createOutputChannel('Frappe AI / MCP');
    context.subscriptions.push(outputChannel, mcpOutputChannel, registerLogger(outputChannel));

    sessionManager = new SessionManager();
    webviewRegistry = new WebviewRegistry();
    effectGateway = new EffectGateway(createNodeEffectExecutor(), {
        isWorkspaceTrusted: () => vscode.workspace.isTrusted,
        confirmTier2: async (confirmCtx) =>
            requestThemedApproval({
                title: `Confirm Frappe Bench Operation: ${confirmCtx.operation}`,
                confirmLabel: 'Proceed',
                confirmIcon: 'shield',
                cancelLabel: 'Cancel',
                summary: confirmCtx.summary,
                contextFacts: [
                    { label: 'Host', value: confirmCtx.hostId },
                    ...(confirmCtx.site ? [{ label: 'Site', value: confirmCtx.site }] : []),
                    { label: 'Bench', value: confirmCtx.benchRoot },
                ],
                commandPreview: confirmCtx.redactedCommandPreview,
            }),
    });

    const pythonProvider = new PythonEnvironmentsProvider(TOOL_CONFIG);
    context.subscriptions.push(pythonProvider);

    const changeLogLevel = async (c: vscode.LogLevel, g: vscode.LogLevel) => {
        const level = getLSClientTraceLevel(c, g);
        await lsClient?.setTrace(level);
    };

    context.subscriptions.push(
        outputChannel.onDidChangeLogLevel(async (e) => changeLogLevel(e, vscode.env.logLevel)),
        vscode.env.onDidChangeLogLevel(async (e) => changeLogLevel(outputChannel.logLevel, e)),
    );

    traceLog(`Name: ${serverInfo.name}`);
    traceLog(`Module: ${serverInfo.module}`);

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

    // SLA-4: Mandatory retainContextWhenHidden: false on all webviews.
    const aiWebviewProvider = new FrappeAiWebviewProvider(
        treeViewHelper,
        () => mcpOutputChannel.show(),
        webviewRegistry,
    );
    const aiWebviewRegistration = vscode.window.registerWebviewViewProvider('frappe_ai_mcp', aiWebviewProvider, {
        webviewOptions: { retainContextWhenHidden: false },
    });

    const statusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 50);
    treeViewHelper.setStatusBarItem(statusBarItem);

    const activeSiteStateKey = 'frappe-vscode.activeSite';
    const getActiveSite = (): string | undefined => {
        const snap = activeSessionId ? sessionManager?.getSession(activeSessionId) : undefined;
        if (snap) {
            return snap.activeSite;
        }
        return context.workspaceState.get<string>(activeSiteStateKey) ?? defaultBenchSite;
    };

    let siteApps = new Set<string>();
    let siteAppsSource = 'bench';

    const readEditorContext = (site = getActiveSite()) => {
        const config = vscode.workspace.getConfiguration(serverId);
        const disabledBySite = config.get<Record<string, string[]>>('lsp.disabledAppsBySite', {});
        const { snapshot, issues } = readDiagnosticSettings(config);
        if (issues.length > 0) {
            void vscode.window.showWarningMessage(
                `Frappe diagnostics configuration has ${issues.length} invalid setting(s): ${issues.map((i) => i.key).join(', ')}.`,
            );
        }
        return {
            site: site ?? null,
            disabledApps: config.get<string[]>('lsp.disabledApps', []),
            disabledBySite: Object.entries(disabledBySite).map(([siteName, apps]) => ({ site: siteName, apps })),
            diagnostics: snapshot,
            diagnosticsIssues: issues,
            inlayHintsEnabled: config.get<boolean>('inlayHints.enabled', true),
        };
    };

    let editorConfigRevision = 0;

    const configureEditor = (client = lsClient, site = getActiveSite()) => {
        if (client?.isRunning()) {
            const revision = ++editorConfigRevision;
            void client
                .sendRequest<Record<string, unknown>>('frappe/configureEditor', {
                    ...readEditorContext(site),
                    revision,
                })
                .then((ack) => {
                    if (ack && typeof ack === 'object' && ack.status && ack.status !== 'accepted') {
                        traceLog(`frappe/configureEditor revision ${revision} status: ${String(ack.status)}`);
                    }
                })
                .catch((err) => {
                    traceError(`frappe/configureEditor request failed: ${err}`);
                });
        }
    };

    const testController = new FrappeTestController(
        treeViewHelper,
        getActiveSite,
        effectGateway,
        () => activeInterpreterPath,
        context.workspaceState,
    );
    activeTestController = testController;
    const graphPanel = new DocTypeGraphPanel(
        treeViewHelper,
        (dirPath, exts) => openFrappeDirFile(dirPath, exts, getAuthorizedRoots(activeBenchRoot)),
        webviewRegistry,
        context.extensionUri,
        async (dt) => {
            await vscode.commands.executeCommand(`${serverId}.openDocTypeInspector`, dt);
        },
    );
    const logStreamer = new FrappeLogStreamer(treeViewHelper);
    activeLogStreamer = logStreamer;

    let refreshNotebookContext: (() => void) | undefined;

    const benchFeature = registerBenchFeature({
        serverId,
        context,
        gateway: effectGateway,
        webviewRegistry,
        treeViewHelper,
        outputChannel,
        mcpOutputChannel,
        getSessionSnapshot: () => (activeSessionId ? sessionManager?.getSession(activeSessionId) : undefined),
        getActiveBenchRoot: () => activeBenchRoot,
        getActiveInterpreterPath: () => activeInterpreterPath,
        getActiveBenchApps: () => activeBenchApps,
        getActiveSite,
        getCliDefaultSite: () => defaultBenchSite,
        getAvailableSites: () => availableBenchSites,
        getSiteApps: () => siteApps,
        getSiteAppsSource: () => siteAppsSource,
        selectEditorSite: async (site: string) => {
            if (activeSessionId && sessionManager) {
                sessionManager.selectSite(activeSessionId, site);
            }
            await context.workspaceState.update(activeSiteStateKey, site);
            configureEditor(lsClient, site);
            testController.setBenchContext(activeBenchRoot, site, activeFrappeMajorVersion);
            logStreamer.setBenchRoot(activeBenchRoot, site);
            refreshNotebookContext?.();
        },
        updateDiscoveredSites: (sites: string[], defaultSite?: string) => {
            availableBenchSites = sites;
            if (defaultSite !== undefined) {
                defaultBenchSite = defaultSite;
            }
            if (activeSessionId && sessionManager) {
                sessionManager.updateDiscoveredSites(activeSessionId, sites, defaultBenchSite);
            }
        },
        configureEditor: () => configureEditor(),
        onSitesUpdated: () => {
            const site = getActiveSite();
            testController.setBenchContext(activeBenchRoot, site, activeFrappeMajorVersion);
            logStreamer.setBenchRoot(activeBenchRoot, site);
            benchFeature.updateSiteStatusBar();
            refreshNotebookContext?.();
        },
    });

    const syncBenchContextUI = () => {
        const site = getActiveSite();
        testController.setBenchContext(activeBenchRoot, site, activeFrappeMajorVersion);
        logStreamer.setBenchRoot(activeBenchRoot, site);
        benchFeature.updateSiteStatusBar();
        refreshNotebookContext?.();
    };

    context.subscriptions.push(
        aiWebviewProvider,
        aiWebviewRegistration,
        treeViewHelper,
        semanticTokensManager,
        statusBarItem,
        testController,
        graphPanel,
        logStreamer,
        registerCommand(`${serverId}.runAppTests`, (appName?: string) => testController.runAppTests(appName)),
        registerCommand(`${serverId}.groupTestsByModule`, () => testController.setTreeLayout(TestTreeLayout.ByModule)),
        registerCommand(`${serverId}.ungroupTestsByModule`, () =>
            testController.setTreeLayout(TestTreeLayout.FlatFiles),
        ),
        ...benchFeature.disposables,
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
                const discovery = await discoverBenchLocation(workspaceRoots, configuredBenchPath, {
                    isTrusted: vscode.workspace.isTrusted,
                });
                benchLocation = discovery.benchLocation;
                discoveryMode = discovery.mode;
            } catch (error) {
                traceError(`Failed to locate Frappe bench: ${error}`);
            }

            if (discoveryMode === 'none') {
                await stopCurrentClient();
                treeViewHelper?.attachClient(undefined);
                updateStatus(
                    'Frappe bench not found. Set "frappe-vscode.benchPath" or open a workspace inside a bench.',
                    vscode.LanguageStatusSeverity.Error,
                );
                treeViewHelper?.setError(
                    'Frappe bench not found. Set "frappe-vscode.benchPath" or open a workspace inside a bench.',
                );
                return;
            }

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
                    canStart = true;
                }
            } else if (workspaceSetting.interpreter.length > 0) {
                if (benchLocation && !isInterpreterInBench(workspaceSetting.interpreter[0], benchLocation)) {
                    traceWarn(
                        `Selected Python interpreter (${workspaceSetting.interpreter[0]}) is outside bench (${benchLocation}); continuing in static analysis mode.`,
                    );
                }
                canStart = true;
            }

            if (!canStart) {
                await stopCurrentClient();
                treeViewHelper?.attachClient(undefined);
                updateStatus('Python interpreter missing or unsupported.', vscode.LanguageStatusSeverity.Error);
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

            if (activeSessionId && sessionManager) {
                await sessionManager.releaseSession(activeSessionId);
                activeSessionId = undefined;
            }
            if (sessionManager) {
                const acquired = sessionManager.acquireSession({
                    hostId: vscode.env.remoteName || 'local',
                    canonicalRoot: watchRoot,
                    mode: activeMode,
                    interpreterPath: activeInterpreterPath,
                });
                activeSessionId = acquired.session.id;
            }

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
                            ...(context.extensionMode === vscode.ExtensionMode.Development &&
                            process.env.USE_DEBUGPY === undefined
                                ? {
                                      // eslint-disable-next-line @typescript-eslint/naming-convention
                                      USE_DEBUGPY: 'True',
                                  }
                                : {}),
                        }),
                        configureClient: ({ client, registerDisposable }) => {
                            const boundSessionId = activeSessionId;
                            const isBoundSessionActive = (): boolean =>
                                !boundSessionId ||
                                (boundSessionId === activeSessionId &&
                                    Boolean(sessionManager?.getSession(boundSessionId)));
                            treeViewHelper?.attachClient(client, registerDisposable, () => {
                                if (!isBoundSessionActive()) {
                                    return;
                                }
                                semanticTokensManager?.refresh();
                            });
                            semanticTokensManager?.attachClient(client);
                            registerDisposable(
                                client.onNotification('frappe/editorContextChanged', (raw: unknown) => {
                                    if (!isBoundSessionActive()) {
                                        return;
                                    }
                                    const payload = validateEditorContextChangedPayload(raw);
                                    siteApps = new Set(payload.apps);
                                    siteAppsSource = payload.source;
                                    semanticTokensManager?.refresh();
                                    syncBenchContextUI();
                                }),
                            );
                            registerDisposable(
                                client.onNotification('frappe/benchDetected', (raw: unknown) => {
                                    if (!isBoundSessionActive()) {
                                        return;
                                    }
                                    const payload = validateBenchDetectedPayload(raw);
                                    activeBenchApps = payload.apps;
                                    activeFrappeMajorVersion = normalizeFrappeMajorVersion(
                                        payload.frappeMajorVersion,
                                        payload.resolvedRegistryVersion,
                                    );
                                    defaultBenchSite = payload.defaultSite;
                                    availableBenchSites = payload.availableSites;
                                    if (activeSessionId && sessionManager) {
                                        sessionManager.updateDiscoveredSites(
                                            activeSessionId,
                                            availableBenchSites,
                                            defaultBenchSite,
                                        );
                                        const storedSite = context.workspaceState.get<string>(activeSiteStateKey);
                                        if (storedSite && availableBenchSites.includes(storedSite)) {
                                            sessionManager.selectSite(activeSessionId, storedSite);
                                            configureEditor(client, storedSite);
                                        }
                                    }
                                    treeViewHelper?.handleBenchDetected(payload);
                                    syncBenchContextUI();
                                    void setBenchContextKey(payload.isBenchWorkspace);
                                }),
                            );
                            registerDisposable(
                                client.onNotification('frappe/mcpReady', (raw: unknown) => {
                                    if (!isBoundSessionActive()) {
                                        return;
                                    }
                                    const payload = validateMcpReadyPayload(raw);
                                    if (payload) {
                                        treeViewHelper?.handleMcpReady(payload);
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
                                        if (!isBoundSessionActive()) {
                                            return;
                                        }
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
                if (activeSessionId && sessionManager) {
                    await sessionManager.releaseSession(activeSessionId);
                    activeSessionId = undefined;
                }
                activeBenchRoot = undefined;
                activeTestController?.setBenchContext(undefined, undefined);
                activeLogStreamer?.setBenchRoot(undefined, undefined);
                treeViewHelper?.attachClient(undefined);
                semanticTokensManager?.attachClient(undefined);
                treeViewHelper?.setError('Language server failed to start. Check Output for details.');
            }
        } finally {
            isRestarting = false;
        }
    };

    const ensureClientRunning = async () => {
        if (!lsClient?.isRunning()) {
            await runServer();
        }
        return lsClient;
    };

    context.subscriptions.push(
        pythonProvider.onDidChangeInterpreter(async () => {
            try {
                await runServer();
            } catch (err) {
                traceError(`Failed to restart Frappe server after interpreter change: ${err}`);
            }
        }),
        onDidChangeConfiguration(async (e: vscode.ConfigurationChangeEvent) => {
            try {
                if (
                    e.affectsConfiguration(`${serverId}.lsp`) ||
                    e.affectsConfiguration(`${serverId}.diagnostics`) ||
                    e.affectsConfiguration(`${serverId}.inlayHints`)
                ) {
                    configureEditor();
                }
                if (e.affectsConfiguration(`${serverId}.semanticHighlighting`)) {
                    semanticTokensManager?.handleConfigurationChanged();
                }
                if (checkIfConfigurationChanged(e, serverId, TOOL_CONFIG.trackedSettings)) {
                    await runServer();
                }
            } catch (err) {
                traceError(`Failed to apply Frappe configuration change: ${err}`);
            }
        }),
        registerLanguageStatusItem(serverId, serverName, `${serverId}.showLogs`),
        ...registerDiagnosticsFeature({
            serverId,
            getClient: () => lsClient,
            ensureClientRunning,
            gateway: effectGateway,
            getActiveBenchRoot: () => activeBenchRoot,
        }),
        ...registerCacheCommands({ serverId, getClient: () => lsClient, ensureClientRunning }),
        ...registerEditorFeature({
            serverId,
            treeViewHelper,
            logStreamer,
            outputChannel,
            runServer,
            getClient: () => lsClient,
            getActiveBenchRoot: () => activeBenchRoot,
        }),
        ...registerInspectorFeature({
            serverId,
            extensionUri: context.extensionUri,
            treeViewHelper,
            graphPanel,
            webviewRegistry,
            gateway: effectGateway,
            outputChannel,
            getClient: () => lsClient,
            getActiveBenchRoot: () => activeBenchRoot,
            getActiveSite,
            getActiveInterpreterPath: () => activeInterpreterPath,
        }),
        ...registerAiFeature({
            serverId,
            context,
            getActiveBenchRoot: () => activeBenchRoot,
            getActiveInterpreterPath: () => activeInterpreterPath,
            getActiveBenchApps: () => activeBenchApps,
        }),
    );

    const workbenchFeature = registerWorkbenchFeature({
        serverId,
        extensionUri: context.extensionUri,
        webviewRegistry,
        gateway: effectGateway,
        getClient: () => lsClient,
        getActiveBenchRoot: () => activeBenchRoot,
        getActiveSite,
        getActiveInterpreterPath: () => activeInterpreterPath,
    });
    refreshNotebookContext = workbenchFeature.refreshNotebookContext;
    context.subscriptions.push(...workbenchFeature.disposables);

    setImmediate(async () => {
        if (disposed) {
            return;
        }
        try {
            const interpreter = getInterpreterFromSetting(serverId);
            if (interpreter === undefined || interpreter.length === 0) {
                await pythonProvider.initializePython(context.subscriptions);
                if (!disposed && !serverRunStarted) {
                    await runServer();
                }
            } else {
                await runServer();
            }
        } catch (err) {
            traceError(`Frappe extension startup failed: ${err}`);
        }
    });

    if (context.extensionMode === vscode.ExtensionMode.Test) {
        return {
            getClient: () => lsClient,
            getMcpEndpoint: () => mcpProvider?.getLatestEndpoint(),
            getTreeViewHelper: () => treeViewHelper,
            getTestController: () => activeTestController,
            getActiveBenchRoot: () => activeBenchRoot,
            getActiveSite,
            getStorageDir: () => context.globalStorageUri.fsPath,
        };
    }
    return undefined;
}

export async function deactivate(): Promise<void> {
    disposed = true;
    if (restartTimer) {
        clearTimeout(restartTimer);
        restartTimer = undefined;
    }
    webviewRegistry?.disposeAll();
    await effectGateway?.drainAllProcessGroups();
    await stopCurrentClient();
    await sessionManager?.drainAll();
}

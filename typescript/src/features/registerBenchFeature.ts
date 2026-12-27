import * as fs from 'node:fs';
import * as net from 'node:net';
import * as path from 'node:path';
import * as vscode from 'vscode';
import {
    buildInstallAppArgv,
    buildNewAppArgv,
    buildUninstallAppArgv,
    formatNewAppSummary,
    inspectBenchAppInventory,
    inspectRepoGitStatus,
    sanitizeRemoteUrlForDisplay,
    validateGetAppArgs,
    validateGitBranch,
    validateNewAppName,
    type NewAppWizardMetadata,
} from '../commands/app_commands';
import {
    buildBackupArgv,
    buildRestoreArgv,
    checkBackupDiskSpace,
    listSiteBackupArtifacts,
    validateClonePlan,
    verifyBackupArtifactAsync,
} from '../commands/backup_commands';
import {
    buildQuickMenuEntries,
    buildSiteStatusBarPresentation,
    computeDisabledAppsUpdate,
    suggestCrossAppExtraPaths,
} from '../commands/bench_ui';
import { dispatchTerminalCommand, formatBenchCommand } from '../commands/bench_terminal_core';
import { EffectGateway, type BenchEffectOperation, type EffectOutcome } from '../commands/effects';
import {
    SaveNudgeCoalescer,
    buildConsoleArgv,
    buildMaintenanceRecipeArgv,
    classifySavedFileNudge,
} from '../commands/maintenance_commands';
import {
    buildCreateSiteArgv,
    buildDropSiteArgv,
    buildHostMappingPreview,
    buildModeToggleArgv,
    inspectSiteEffectiveModes,
    probeEnvironmentHealth,
    readBenchWebserverPort,
    validateSiteName,
} from '../commands/site_commands';
import { registerCommand, type HostSessionSnapshot } from '../common';
import { SkillAppVersion } from '../skills/skillSync';
import { resolveBenchExecutable } from '../testing/frappeTestController';
import { TreeViewHelper } from '../tree_view_helper';
import { BenchDashboardPanel } from '../views/bench_dashboard';
import { WebviewRegistry } from '../views/webview_session';

export interface BenchFeatureDeps {
    serverId: string;
    context: vscode.ExtensionContext;
    gateway: EffectGateway;
    webviewRegistry: WebviewRegistry;
    treeViewHelper: TreeViewHelper;
    outputChannel: vscode.LogOutputChannel;
    mcpOutputChannel: vscode.LogOutputChannel;
    getSessionSnapshot: () => HostSessionSnapshot | undefined;
    getActiveBenchRoot: () => string | undefined;
    getActiveInterpreterPath: () => string | undefined;
    getActiveBenchApps: () => readonly SkillAppVersion[];
    getActiveSite: () => string | undefined;
    getCliDefaultSite: () => string | undefined;
    getAvailableSites: () => readonly string[];
    getSiteApps: () => ReadonlySet<string>;
    getSiteAppsSource: () => string;
    selectEditorSite: (site: string) => Promise<void>;
    updateDiscoveredSites: (sites: string[], defaultSite?: string) => void;
    configureEditor: () => void;
    onSitesUpdated: () => void;
}

function launchBenchTerminal(name: string, cwd: string, executable: string, args: readonly string[]): vscode.Terminal {
    const command = formatBenchCommand(executable, args, vscode.env.shell, process.platform);
    const term = vscode.window.createTerminal({
        name,
        cwd,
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

function showEffectOutcome(label: string, outcome: EffectOutcome, outputChannel: vscode.LogOutputChannel): void {
    if (outcome.output) {
        outputChannel.info(`[${label}]\n${outcome.output}`);
    }
    if (outcome.status === 'succeeded') {
        void vscode.window.showInformationMessage(`${label} succeeded.`);
    } else if (outcome.status === 'rejected') {
        if (outcome.reason && !/cancelled by user/i.test(outcome.reason)) {
            void vscode.window.showWarningMessage(`${label}: ${outcome.reason}`);
        }
    } else if (outcome.status === 'busy') {
        void vscode.window.showWarningMessage(`${label}: ${outcome.reason ?? 'Bench is busy.'}`);
    } else if (outcome.status === 'indeterminate') {
        void vscode.window.showWarningMessage(
            `${label}: ${outcome.reason ?? 'Outcome indeterminate; verify bench state.'}`,
        );
    } else {
        void vscode.window.showErrorMessage(`${label} failed: ${outcome.reason ?? 'See Frappe logs for details.'}`);
    }
}

export function registerBenchFeature(deps: BenchFeatureDeps): {
    disposables: vscode.Disposable[];
    updateSiteStatusBar: () => void;
    dashboardPanel: BenchDashboardPanel;
} {
    const { serverId, gateway, outputChannel, mcpOutputChannel, treeViewHelper } = deps;
    const hostId = vscode.env.remoteName || 'local';

    const siteStatusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 49);
    siteStatusBarItem.command = `${serverId}.switchSite`;

    const updateSiteStatusBar = () => {
        const snap = deps.getSessionSnapshot();
        const presentation = buildSiteStatusBarPresentation({
            benchRoot: deps.getActiveBenchRoot(),
            mode: snap?.mode ?? (deps.getActiveBenchRoot() ? 'bench' : 'single_app'),
            activeSite: deps.getActiveSite(),
            cliDefaultSite: deps.getCliDefaultSite(),
            siteState: snap?.siteState ?? (deps.getActiveSite() ? 'selected' : 'unselected'),
            siteAppsSource: deps.getSiteAppsSource(),
        });
        if (!presentation.visible) {
            siteStatusBarItem.hide();
            return;
        }
        siteStatusBarItem.text = presentation.text;
        siteStatusBarItem.tooltip = presentation.tooltip;
        siteStatusBarItem.show();
    };

    const runBenchFinite = async (
        label: string,
        operation: BenchEffectOperation,
        argv: readonly string[],
        site?: string,
        summary?: string,
    ): Promise<EffectOutcome | undefined> => {
        const benchRoot = deps.getActiveBenchRoot();
        if (!benchRoot) {
            void vscode.window.showWarningMessage('Open a Frappe bench workspace first.');
            return undefined;
        }
        const benchExe = (await resolveBenchExecutable(benchRoot)) ?? 'bench';
        const outcome = await vscode.window.withProgress(
            {
                location: vscode.ProgressLocation.Notification,
                title: `Frappe: ${label}`,
                cancellable: true,
            },
            async (_progress, token) => {
                const ac = new AbortController();
                const sub = token.onCancellationRequested(() => ac.abort());
                try {
                    return await gateway.executeFinite(
                        {
                            hostId,
                            benchRoot,
                            site,
                            operation,
                            executable: benchExe,
                            argv,
                            summary,
                        },
                        ac.signal,
                    );
                } finally {
                    sub.dispose();
                }
            },
        );
        showEffectOutcome(label, outcome, outputChannel);
        return outcome;
    };

    const configureLspApps = async (forSite: boolean) => {
        const site = deps.getActiveSite();
        if (forSite && !site) {
            void vscode.window.showInformationMessage('Select a Frappe site first.');
            return;
        }
        const config = vscode.workspace.getConfiguration(serverId);
        const workspace = config.get<string[]>('lsp.disabledApps', []);
        const bySite = config.get<Record<string, string[]>>('lsp.disabledAppsBySite', {});
        const disabled = new Set(forSite && site ? (bySite[site] ?? []) : workspace);
        const inherited = new Set(forSite ? workspace : []);
        const siteApps = deps.getSiteApps();
        const names = new Set([...deps.getActiveBenchApps().map((app) => app.name), ...disabled, ...inherited]);
        const items = [...names].sort().map((name) => ({
            label: name,
            description: [
                siteApps.has(name) ? 'In selected app list' : 'Outside selected app list',
                inherited.has(name) ? 'Disabled by workspace' : undefined,
            ]
                .filter(Boolean)
                .join(' · '),
            picked: disabled.has(name) || inherited.has(name),
        }));
        const selected = await vscode.window.showQuickPick(items, {
            canPickMany: true,
            placeHolder: forSite
                ? `Disable Frappe editor features for apps on ${site}`
                : 'Disable Frappe editor features for apps in this workspace',
        });
        if (!selected) {
            return;
        }
        const update = computeDisabledAppsUpdate({
            forSite,
            site,
            workspaceDisabled: workspace,
            disabledBySite: bySite,
            selectedLabels: selected.map((item) => item.label),
        });
        await config.update(update.settingKey, update.value, vscode.ConfigurationTarget.Workspace);
        deps.configureEditor();
    };

    const probeLocalPort = (port: number, timeoutMs = 300): Promise<boolean> =>
        new Promise((resolve) => {
            const sock = net.createConnection({ host: '127.0.0.1', port });
            sock.setTimeout(timeoutMs);
            sock.once('connect', () => {
                sock.destroy();
                resolve(true);
            });
            const fail = () => {
                sock.destroy();
                resolve(false);
            };
            sock.once('error', fail);
            sock.once('timeout', fail);
        });

    const dashboardPanel = new BenchDashboardPanel(deps.webviewRegistry, {
        async loadState(signal) {
            const benchRoot = deps.getActiveBenchRoot();
            const activeSite = deps.getActiveSite();
            const availableSites = deps.getAvailableSites();
            if (!benchRoot) {
                return {
                    viewState: 'unavailable',
                    availableSites: [],
                    processes: [],
                    apps: [],
                    healthChecks: [],
                    statusMessage: 'No Frappe Bench detected in this workspace.',
                };
            }
            const benchExe = (await resolveBenchExecutable(benchRoot)) ?? 'bench';
            const modes = activeSite ? inspectSiteEffectiveModes(benchRoot, activeSite) : undefined;
            const health = await probeEnvironmentHealth({
                benchRoot,
                activeSite,
                dbType: modes?.dbType,
                isTrusted: vscode.workspace.isTrusted,
                pythonExecutable: deps.getActiveInterpreterPath(),
                benchExecutable: benchExe,
                signal,
            });
            const inventory = inspectBenchAppInventory(benchRoot, activeSite);
            const versionByName = new Map(deps.getActiveBenchApps().map((a) => [a.name, a.version]));
            const appsWithGit = await Promise.all(
                inventory.repoApps.map(async (repo) => {
                    let gitBranch = repo.gitBranch;
                    let gitDirty: boolean | 'unknown' = 'unknown';
                    if (repo.hasGitDir && vscode.workspace.isTrusted && !signal.aborted) {
                        const gs = await inspectRepoGitStatus(repo.path);
                        gitBranch = gs.branch ?? gitBranch;
                        gitDirty = gs.known ? gs.isDirty : 'unknown';
                    }
                    return {
                        name: repo.name,
                        version: versionByName.get(repo.name) ?? undefined,
                        installedOnSite: inventory.siteInstalledKnown
                            ? inventory.siteInstalledApps.includes(repo.name)
                            : ('unknown' as const),
                        gitBranch,
                        gitDirty,
                    };
                }),
            );
            const managed = gateway.listManagedProcessGroups();
            const hasOwnedServer = managed.some((g) => g.operation === 'start' && g.status !== 'stopped');
            const webserverPort = readBenchWebserverPort(benchRoot, 8000);
            const externalServerDetected =
                !hasOwnedServer && !signal.aborted ? await probeLocalPort(webserverPort, 250) : false;
            return {
                viewState: 'ready',
                benchRoot,
                activeSite,
                cliDefaultSite: deps.getCliDefaultSite(),
                availableSites,
                developerMode: modes?.developerMode.value,
                maintenanceMode: modes?.maintenanceMode.value,
                externalServerDetected,
                webserverPort,
                processes: managed.map((g) => ({
                    id: g.id,
                    operation: g.operation,
                    status: g.status,
                    pid: g.pid,
                    owned: true,
                })),
                apps: appsWithGit,
                healthChecks: health.checks,
            };
        },
        async handleAction(action, arg) {
            if (action === 'switchSite' && arg) {
                await deps.selectEditorSite(arg);
                return;
            }
            if (action === 'viewProcessOutput' && arg) {
                const buf = gateway.getProcessGroupOutput(arg);
                outputChannel.show(true);
                if (buf && buf.output) {
                    outputChannel.info(
                        `[Process ${arg} output${buf.omittedBytes > 0 ? ` (${buf.omittedBytes} bytes trimmed)` : ''}]\n${buf.output}`,
                    );
                } else {
                    outputChannel.info(`[Process ${arg}] No buffered output yet.`);
                }
                return;
            }
            if (action === 'stopProcess' && arg) {
                const res = await gateway.stopProcessGroup(arg);
                if (res.status !== 'stopped') {
                    void vscode.window.showWarningMessage(res.reason ?? 'Unable to stop process group.');
                }
                return;
            }
            if (action === 'startServer') {
                await vscode.commands.executeCommand(`${serverId}.serverControl`);
                return;
            }
            if (action === 'clearCache') {
                await vscode.commands.executeCommand(`${serverId}.benchClearCache`);
                return;
            }
            if (action === 'buildWatch') {
                await vscode.commands.executeCommand(`${serverId}.benchMaintenance`);
                return;
            }
            if (action === 'migrate') {
                await vscode.commands.executeCommand(`${serverId}.benchMigrate`);
                return;
            }
            if (
                action === 'backup' ||
                action === 'restoreClone' ||
                action === 'reviewModes' ||
                action === 'manageSite'
            ) {
                await vscode.commands.executeCommand(`${serverId}.manageSite`);
                return;
            }
            if (action === 'openDesk') {
                await vscode.commands.executeCommand(`${serverId}.openInDesk`);
                return;
            }
            if (action === 'logs') {
                await vscode.commands.executeCommand(`${serverId}.streamBenchLogs`);
                return;
            }
            if (action === 'console') {
                await vscode.commands.executeCommand(`${serverId}.benchConsole`);
                return;
            }
            if (action === 'manageApps') {
                await vscode.commands.executeCommand(`${serverId}.manageApps`);
            }
        },
    });

    // F013: Smart Cache & Build Nudges (advisory-only, debounced, dismissible; never auto-executes)
    const nudgeCoalescer = new SaveNudgeCoalescer((advisory) => {
        const actionLabel =
            advisory.recipe === 'clear-cache'
                ? 'Clear Cache'
                : advisory.recipe === 'clear-website-cache'
                  ? 'Clear Website Cache'
                  : advisory.recipe === 'build'
                    ? 'Build Assets'
                    : 'Migrate Site';
        void vscode.window
            .showInformationMessage(advisory.message, actionLabel, 'Dismiss for Session')
            .then(async (choice) => {
                if (choice === 'Dismiss for Session') {
                    nudgeCoalescer.dismiss(advisory.recipe, advisory.app);
                    return;
                }
                if (choice === 'Clear Cache') {
                    await vscode.commands.executeCommand(`${serverId}.benchClearCache`);
                } else if (choice === 'Clear Website Cache') {
                    const site = deps.getActiveSite();
                    if (site) {
                        await runBenchFinite(
                            `Clear Website Cache (${site})`,
                            'clear-website-cache',
                            buildMaintenanceRecipeArgv({ kind: 'clear-website-cache', site }),
                            site,
                        );
                    }
                } else if (choice === 'Build Assets') {
                    await vscode.commands.executeCommand(`${serverId}.benchBuild`);
                } else if (choice === 'Migrate Site') {
                    await vscode.commands.executeCommand(`${serverId}.benchMigrate`);
                }
            });
    });

    const saveSub = vscode.workspace.onDidSaveTextDocument((doc) => {
        const benchRoot = deps.getActiveBenchRoot();
        if (!benchRoot || doc.uri.scheme !== 'file') {
            return;
        }
        const ownedWatchActive = gateway
            .listManagedProcessGroups()
            .some((g) => g.operation === 'watch' && g.status === 'running');
        const advisory = classifySavedFileNudge(doc.uri.fsPath, benchRoot, { ownedWatchActive });
        if (advisory) {
            nudgeCoalescer.enqueue(advisory);
        }
    });

    const disposables: vscode.Disposable[] = [
        siteStatusBarItem,
        dashboardPanel,
        saveSub,
        { dispose: () => nudgeCoalescer.dispose() },
        registerCommand(`${serverId}.showBenchDashboard`, () => dashboardPanel.show()),
        registerCommand(`${serverId}.configureWorkspaceLspApps`, () => configureLspApps(false)),
        registerCommand(`${serverId}.configureSiteLspApps`, () => configureLspApps(true)),
        registerCommand(`${serverId}.switchSite`, async () => {
            const siteInfo = await treeViewHelper.getAvailableSites();
            if (siteInfo?.sites) {
                deps.updateDiscoveredSites(siteInfo.sites, siteInfo.defaultSite ?? undefined);
            }
            const benchRoot = deps.getActiveBenchRoot();
            const sites = deps.getAvailableSites();
            if (!benchRoot || sites.length === 0) {
                void vscode.window.showInformationMessage('No Frappe sites found under sites/.');
                return;
            }
            const current = deps.getActiveSite();
            const cliDefault = deps.getCliDefaultSite();
            const items: Array<vscode.QuickPickItem & { site?: string; setDefault?: boolean }> = sites.map((site) => ({
                label: site === current ? `$(check) ${site}` : site,
                description: site === cliDefault ? 'CLI default (currentsite.txt)' : undefined,
                site,
            }));
            if (current) {
                items.push({ label: '', kind: vscode.QuickPickItemKind.Separator });
                items.push({
                    label: `$(save) Set "${current}" as Bench CLI Default (bench use)`,
                    description: 'Tier 2 confirmed · updates sites/currentsite.txt',
                    setDefault: true,
                    site: current,
                });
            }
            const picked = await vscode.window.showQuickPick(items, {
                placeHolder: 'Select active editor Frappe site (does not run bench use)',
            });
            if (!picked?.site) {
                return;
            }
            if (picked.setDefault) {
                const outcome = await runBenchFinite(
                    `Set Bench Default (${picked.site})`,
                    'use',
                    ['use', picked.site],
                    picked.site,
                    `Update sites/currentsite.txt to ${picked.site}`,
                );
                if (outcome?.status === 'succeeded') {
                    deps.updateDiscoveredSites([...sites], picked.site);
                    deps.configureEditor();
                    updateSiteStatusBar();
                }
                return;
            }
            await deps.selectEditorSite(picked.site);
            updateSiteStatusBar();
            vscode.window.setStatusBarMessage(`Active Frappe editor site switched to "${picked.site}"`, 3000);
        }),
        registerCommand(`${serverId}.checkEnvironmentHealth`, async () => {
            const benchRoot = deps.getActiveBenchRoot();
            const benchExe = benchRoot ? ((await resolveBenchExecutable(benchRoot)) ?? 'bench') : 'bench';
            const report = await probeEnvironmentHealth({
                benchRoot,
                activeSite: deps.getActiveSite(),
                isTrusted: vscode.workspace.isTrusted,
                pythonExecutable: deps.getActiveInterpreterPath(),
                benchExecutable: benchExe,
            });
            const items: Array<vscode.QuickPickItem & { extraPathsJson?: string }> = report.checks.map((c) => ({
                label: `${c.status === 'healthy' ? '$(pass)' : c.status === 'unhealthy' ? '$(error)' : '$(question)'} ${c.label}`,
                description: c.status.toUpperCase(),
                detail: c.repairHint ? `${c.detail} · Hint: ${c.repairHint}` : c.detail,
            }));
            if (benchRoot) {
                const suggestion = suggestCrossAppExtraPaths(
                    benchRoot,
                    deps.getActiveBenchApps().map((a) => a.name),
                );
                if (suggestion.extraPaths.length > 0) {
                    items.push({
                        label: '$(copy) Suggest python.analysis.extraPaths (Read-Only)',
                        description: `${suggestion.extraPaths.length} app path(s)`,
                        detail: 'Copy read-only Pylance extraPaths snippet to clipboard (never mutates settings automatically)',
                        extraPathsJson: JSON.stringify(
                            { 'python.analysis.extraPaths': suggestion.extraPaths },
                            null,
                            2,
                        ),
                    });
                }
            }
            const healthPick = await vscode.window.showQuickPick(items, {
                title: 'Frappe Environment Health Check',
                placeHolder: report.trusted
                    ? `Observed at ${report.observedAt}`
                    : 'Workspace is untrusted — probes disabled',
            });
            if (healthPick?.extraPathsJson) {
                await vscode.env.clipboard.writeText(healthPick.extraPathsJson);
                void vscode.window.showInformationMessage(
                    'Copied read-only python.analysis.extraPaths suggestion to clipboard.',
                );
            }
        }),
        registerCommand(`${serverId}.serverControl`, async () => {
            const benchRoot = deps.getActiveBenchRoot();
            if (!benchRoot) {
                void vscode.window.showWarningMessage('Open a Frappe bench workspace first.');
                return;
            }
            const resolvedBenchRoot = path.resolve(benchRoot);
            const running = gateway
                .listManagedProcessGroups()
                .filter((g) => path.resolve(g.benchRoot) === resolvedBenchRoot);
            const serverRunning = running.filter((g) => g.operation !== 'watch');
            const picked = await vscode.window.showQuickPick(
                [
                    { label: '$(play) Start Bench Dev Server', action: 'start' as const },
                    {
                        label: '$(debug-stop) Stop Extension-Owned Dev Server',
                        description: serverRunning.length > 0 ? `${serverRunning.length} running` : 'None running',
                        action: 'stop' as const,
                    },
                    { label: '$(debug-restart) Restart Extension-Owned Dev Server', action: 'restart' as const },
                    ...(running.length > 0
                        ? [
                              {
                                  label: '$(output) Show Managed Process Output',
                                  description: `${running.length} active process group(s)`,
                                  action: 'output' as const,
                              },
                          ]
                        : []),
                ],
                { placeHolder: 'Manage extension-owned Bench dev server process group' },
            );
            if (!picked) {
                return;
            }
            if (picked.action === 'output') {
                outputChannel.show(true);
                for (const group of running) {
                    const buf = gateway.getProcessGroupOutput(group.id);
                    if (buf?.output) {
                        outputChannel.info(`[${group.operation} · ${group.id}]\n${buf.output}`);
                    }
                }
                return;
            }
            const benchExe = (await resolveBenchExecutable(benchRoot)) ?? 'bench';
            if (picked.action === 'stop' || picked.action === 'restart') {
                for (const group of serverRunning) {
                    const stopRes = await gateway.stopProcessGroup(group.id);
                    if (stopRes.status !== 'stopped') {
                        void vscode.window.showWarningMessage(stopRes.reason ?? 'Could not confirm process exit.');
                        return;
                    }
                }
                void dashboardPanel.refresh();
                if (picked.action === 'stop') {
                    void vscode.window.showInformationMessage('Extension-owned Bench process group stopped.');
                    return;
                }
            }
            const webserverPort = readBenchWebserverPort(benchRoot, 8000);
            const startRes = await gateway.startProcessGroup(
                {
                    hostId,
                    benchRoot,
                    operation: 'start',
                    executable: benchExe,
                    argv: ['start'],
                },
                {
                    onOutput: (chunk) => outputChannel.info(`[bench start] ${chunk.trimEnd()}`),
                    onExit: () => void dashboardPanel.refresh(),
                },
            );
            if (startRes.status === 'running' && startRes.groupId) {
                const groupId = startRes.groupId;
                const probeOutcome = await new Promise<'ready' | 'exited' | 'pending'>((resolve) => {
                    const deadline = Date.now() + 3000;
                    const probe = () => {
                        if (!gateway.isProcessGroupAlive(groupId)) {
                            resolve('exited');
                            return;
                        }
                        const sock = net.createConnection({ host: '127.0.0.1', port: webserverPort });
                        sock.setTimeout(500);
                        sock.once('connect', () => {
                            sock.destroy();
                            resolve(gateway.isProcessGroupAlive(groupId) ? 'ready' : 'exited');
                        });
                        const retry = () => {
                            sock.destroy();
                            if (!gateway.isProcessGroupAlive(groupId)) {
                                resolve('exited');
                                return;
                            }
                            if (Date.now() < deadline) {
                                setTimeout(probe, 400);
                            } else {
                                resolve('pending');
                            }
                        };
                        sock.once('error', retry);
                        sock.once('timeout', retry);
                    };
                    probe();
                });
                void dashboardPanel.refresh();
                if (probeOutcome === 'exited') {
                    void vscode.window.showErrorMessage(
                        'Bench dev server exited immediately after launch. Check the Frappe Output channel for details.',
                    );
                } else if (probeOutcome === 'ready') {
                    void vscode.window.showInformationMessage(
                        `Bench dev server started and listening on port ${webserverPort} (PID ${startRes.pid ?? 'unknown'}).`,
                    );
                } else {
                    void vscode.window.showInformationMessage(
                        `Bench dev server process launched (PID ${startRes.pid ?? 'unknown'}); port ${webserverPort} is still initializing.`,
                    );
                }
            } else {
                void vscode.window.showWarningMessage(startRes.reason ?? 'Could not start Bench dev server.');
            }
        }),
        registerCommand(`${serverId}.manageSite`, async () => {
            const benchRoot = deps.getActiveBenchRoot();
            if (!benchRoot) {
                void vscode.window.showWarningMessage('Open a Frappe bench workspace first.');
                return;
            }
            const activeSite = deps.getActiveSite();
            const picked = await vscode.window.showQuickPick(
                [
                    { label: '$(add) Create New Site', action: 'create' as const },
                    { label: '$(trash) Drop Existing Site', action: 'drop' as const },
                    {
                        label: '$(settings-gear) Inspect / Toggle Developer & Maintenance Mode',
                        action: 'modes' as const,
                    },
                    { label: '$(globe) Preview Host Mapping (add-to-hosts / /etc/hosts)', action: 'hosts' as const },
                    { label: '$(archive) Backup Site', action: 'backup' as const },
                    { label: '$(history) Restore Site from Backup', action: 'restore' as const },
                    { label: '$(copy) Clone Site via Verified Backup', action: 'clone' as const },
                ],
                { placeHolder: `Manage Frappe Site (Active: ${activeSite ?? 'None'})` },
            );
            if (!picked) {
                return;
            }

            if (picked.action === 'create') {
                const siteName = await vscode.window.showInputBox({
                    prompt: 'Enter new site name (e.g., dev.localhost)',
                    validateInput: (val) => {
                        const check = validateSiteName(benchRoot, val, { mustNotExist: true });
                        return check.ok ? undefined : check.reason;
                    },
                });
                if (!siteName) {
                    return;
                }
                const dbType = (await vscode.window.showQuickPick(['mariadb', 'postgres', 'sqlite'], {
                    placeHolder: 'Select database backend',
                })) as 'mariadb' | 'postgres' | 'sqlite' | undefined;
                if (!dbType) {
                    return;
                }
                const outcome = await runBenchFinite(
                    `Create Site (${siteName})`,
                    'new-site',
                    buildCreateSiteArgv({ siteName, dbType }),
                    siteName,
                );
                if (outcome?.status === 'succeeded') {
                    const refreshed = await treeViewHelper.getAvailableSites();
                    if (refreshed?.sites) {
                        deps.updateDiscoveredSites(refreshed.sites, refreshed.defaultSite ?? undefined);
                        deps.onSitesUpdated();
                    }
                    void dashboardPanel.refresh();
                }
                return;
            }

            if (picked.action === 'drop') {
                const target = await vscode.window.showQuickPick([...deps.getAvailableSites()], {
                    placeHolder: 'Select site to DROP (destructive)',
                });
                if (!target) {
                    return;
                }
                const typed = await vscode.window.showInputBox({
                    prompt: `Type exact site name "${target}" to confirm DROP`,
                });
                if (typed !== target) {
                    void vscode.window.showInformationMessage('Drop site cancelled (site name did not match).');
                    return;
                }
                const outcome = await runBenchFinite(
                    `Drop Site (${target})`,
                    'drop-site',
                    buildDropSiteArgv(target),
                    target,
                    `Permanently drop Frappe site "${target}"`,
                );
                if (outcome?.status === 'succeeded') {
                    const refreshed = await treeViewHelper.getAvailableSites();
                    if (refreshed?.sites) {
                        deps.updateDiscoveredSites(refreshed.sites, refreshed.defaultSite ?? undefined);
                        deps.onSitesUpdated();
                    }
                    void dashboardPanel.refresh();
                }
                return;
            }

            if (picked.action === 'modes') {
                if (!activeSite) {
                    void vscode.window.showWarningMessage('Select an active Frappe site first.');
                    return;
                }
                const modes = inspectSiteEffectiveModes(benchRoot, activeSite);
                const modePick = await vscode.window.showQuickPick(
                    [
                        {
                            label: `Developer Mode: ${modes.developerMode.value === undefined ? 'Unknown' : modes.developerMode.value ? 'ON' : 'OFF'}`,
                            description: `Provenance: ${modes.developerMode.provenance}`,
                            key: 'developer_mode' as const,
                            nextValue: !(modes.developerMode.value ?? false),
                        },
                        {
                            label: `Maintenance Mode: ${modes.maintenanceMode.value === undefined ? 'Unknown' : modes.maintenanceMode.value ? 'ON' : 'OFF'}`,
                            description: `Provenance: ${modes.maintenanceMode.provenance}`,
                            key: 'maintenance_mode' as const,
                            nextValue: !(modes.maintenanceMode.value ?? false),
                        },
                    ],
                    { placeHolder: `Toggle mode for ${activeSite}` },
                );
                if (!modePick) {
                    return;
                }
                const modeOutcome = await runBenchFinite(
                    `Set ${modePick.key}=${modePick.nextValue ? '1' : '0'} (${activeSite})`,
                    'set-config',
                    buildModeToggleArgv(activeSite, modePick.key, modePick.nextValue),
                    activeSite,
                );
                if (modeOutcome?.status === 'succeeded') {
                    const updated = inspectSiteEffectiveModes(benchRoot, activeSite);
                    const observed =
                        modePick.key === 'developer_mode' ? updated.developerMode : updated.maintenanceMode;
                    deps.onSitesUpdated();
                    void dashboardPanel.refresh();
                    void vscode.window.showInformationMessage(
                        `Refreshed ${activeSite}: ${modePick.key} is now ${observed.value === true ? 'ON' : observed.value === false ? 'OFF' : 'UNKNOWN'} (${observed.provenance}).`,
                    );
                }
                return;
            }

            if (picked.action === 'hosts') {
                const target = activeSite ?? (await vscode.window.showQuickPick([...deps.getAvailableSites()]));
                if (!target) {
                    return;
                }
                const preview = buildHostMappingPreview(target);
                const cmdHint = `bench --site ${preview.siteName} add-to-hosts`;
                const action = await vscode.window.showInformationMessage(
                    `${preview.previewLine} — ${preview.note} Run "${cmdHint}" manually if desired.`,
                    'Copy /etc/hosts Line',
                    'Copy bench add-to-hosts Command',
                );
                if (action === 'Copy /etc/hosts Line') {
                    await vscode.env.clipboard.writeText(preview.previewLine);
                    vscode.window.setStatusBarMessage(`Copied "${preview.previewLine}"`, 2500);
                } else if (action === 'Copy bench add-to-hosts Command') {
                    await vscode.env.clipboard.writeText(cmdHint);
                    vscode.window.setStatusBarMessage(`Copied "${cmdHint}"`, 2500);
                }
                return;
            }

            if (picked.action === 'backup') {
                if (!activeSite) {
                    void vscode.window.showWarningMessage('Select an active Frappe site first.');
                    return;
                }
                const spaceCheck = checkBackupDiskSpace(benchRoot, activeSite);
                if (!spaceCheck.ok) {
                    void vscode.window.showErrorMessage(
                        spaceCheck.reason ?? 'Insufficient free disk space for backup.',
                    );
                    return;
                }
                const mode = await vscode.window.showQuickPick(
                    [
                        { label: 'Database & Config Only', withFiles: false },
                        { label: 'Full Backup (Database + Public & Private Files)', withFiles: true },
                    ],
                    { placeHolder: `Backup components for ${activeSite}` },
                );
                if (!mode) {
                    return;
                }
                const priorTimestamps = new Set(listSiteBackupArtifacts(benchRoot, activeSite).map((a) => a.timestamp));
                const outcome = await runBenchFinite(
                    `Backup Site (${activeSite})`,
                    'backup',
                    buildBackupArgv({ site: activeSite, withFiles: mode.withFiles }),
                    activeSite,
                );
                if (outcome?.status === 'succeeded') {
                    const afterArtifacts = listSiteBackupArtifacts(benchRoot, activeSite);
                    const latest = afterArtifacts.find((a) => !priorTimestamps.has(a.timestamp)) ?? afterArtifacts[0];
                    if (!latest) {
                        void vscode.window.showWarningMessage(
                            `Backup command exited 0 for "${activeSite}", but no backup artifact was found in sites/${activeSite}/private/backups.`,
                        );
                        return;
                    }
                    const verified = await verifyBackupArtifactAsync(benchRoot, activeSite, latest.dbPath);
                    if (verified.ok) {
                        void vscode.window.showInformationMessage(
                            `Verified ${latest.hasFiles ? 'full' : 'DB-only'} backup artifact (${verified.sizeBytes} bytes, sha256:${verified.sha256?.slice(0, 12)}…).`,
                        );
                    } else {
                        void vscode.window.showWarningMessage(
                            `Backup command exited 0, but artifact verification failed: ${verified.reason}`,
                        );
                    }
                }
                return;
            }

            if (picked.action === 'restore' || picked.action === 'clone') {
                const sourceSite =
                    picked.action === 'clone'
                        ? await vscode.window.showQuickPick([...deps.getAvailableSites()], {
                              placeHolder: 'Select source site containing backup',
                          })
                        : activeSite;
                if (!sourceSite) {
                    void vscode.window.showWarningMessage('Select a source Frappe site first.');
                    return;
                }
                const artifacts = listSiteBackupArtifacts(benchRoot, sourceSite);
                if (artifacts.length === 0) {
                    void vscode.window.showInformationMessage(`No backup artifacts found for ${sourceSite}.`);
                    return;
                }
                const pickedArt = await vscode.window.showQuickPick(
                    artifacts.map((a) => ({
                        label: `${a.timestamp} (${a.hasFiles ? 'Full' : 'DB-only'})`,
                        description: `${a.dbSizeBytes} bytes`,
                        artifact: a,
                    })),
                    { placeHolder: `Select verified backup artifact from ${sourceSite}` },
                );
                if (!pickedArt) {
                    return;
                }
                const verified = await verifyBackupArtifactAsync(benchRoot, sourceSite, pickedArt.artifact.dbPath);
                if (!verified.ok || !verified.canonicalPath) {
                    void vscode.window.showErrorMessage(`Backup verification failed: ${verified.reason}`);
                    return;
                }
                let verifiedPublicPath: string | undefined;
                if (pickedArt.artifact.publicFilesPath) {
                    const pubCheck = await verifyBackupArtifactAsync(
                        benchRoot,
                        sourceSite,
                        pickedArt.artifact.publicFilesPath,
                    );
                    if (!pubCheck.ok || !pubCheck.canonicalPath) {
                        void vscode.window.showErrorMessage(
                            `Public files archive verification failed: ${pubCheck.reason}`,
                        );
                        return;
                    }
                    verifiedPublicPath = pubCheck.canonicalPath;
                }
                let verifiedPrivatePath: string | undefined;
                if (pickedArt.artifact.privateFilesPath) {
                    const privCheck = await verifyBackupArtifactAsync(
                        benchRoot,
                        sourceSite,
                        pickedArt.artifact.privateFilesPath,
                    );
                    if (!privCheck.ok || !privCheck.canonicalPath) {
                        void vscode.window.showErrorMessage(
                            `Private files archive verification failed: ${privCheck.reason}`,
                        );
                        return;
                    }
                    verifiedPrivatePath = privCheck.canonicalPath;
                }
                const targetSite =
                    picked.action === 'clone'
                        ? await vscode.window.showQuickPick(
                              deps.getAvailableSites().filter((s) => s !== sourceSite),
                              { placeHolder: 'Select distinct disposable target site for clone' },
                          )
                        : activeSite;
                if (!targetSite) {
                    return;
                }
                if (picked.action === 'clone') {
                    const planCheck = validateClonePlan({
                        sourceSite,
                        targetSite,
                        dbBackupPath: verified.canonicalPath,
                    });
                    if (!planCheck.ok) {
                        void vscode.window.showErrorMessage(planCheck.reason ?? 'Invalid clone plan.');
                        return;
                    }
                }
                const typedTarget = await vscode.window.showInputBox({
                    title: `Confirm ${picked.action === 'clone' ? 'Clone' : 'Restore'} Overwrite`,
                    prompt: `Type exact target site name "${targetSite}" to overwrite its database${pickedArt.artifact.hasFiles ? ' and files' : ''}`,
                });
                if (typedTarget !== targetSite) {
                    void vscode.window.showInformationMessage(
                        `${picked.action === 'clone' ? 'Clone' : 'Restore'} cancelled (target site name did not match).`,
                    );
                    return;
                }
                await runBenchFinite(
                    `${picked.action === 'clone' ? 'Clone' : 'Restore'} → ${targetSite}`,
                    picked.action === 'clone' ? 'clone' : 'restore',
                    buildRestoreArgv({
                        targetSite,
                        dbBackupPath: verified.canonicalPath,
                        publicFilesPath: verifiedPublicPath,
                        privateFilesPath: verifiedPrivatePath,
                    }),
                    targetSite,
                    `Restore verified backup (${verified.sha256?.slice(0, 12)}…) into "${targetSite}"`,
                );
                void dashboardPanel.refresh();
            }
        }),
        registerCommand(`${serverId}.manageApps`, async () => {
            const benchRoot = deps.getActiveBenchRoot();
            if (!benchRoot) {
                void vscode.window.showWarningMessage('Open a Frappe bench workspace first.');
                return;
            }
            const site = deps.getActiveSite();
            const inv = inspectBenchAppInventory(benchRoot, site);
            const gitByRepo = new Map<string, { branch?: string; dirtyLabel: string }>();
            if (vscode.workspace.isTrusted) {
                await Promise.all(
                    inv.repoApps.map(async (repo) => {
                        if (!repo.hasGitDir) {
                            return;
                        }
                        const gs = await inspectRepoGitStatus(repo.path);
                        gitByRepo.set(repo.name, {
                            branch: gs.branch ?? repo.gitBranch,
                            dirtyLabel: gs.known ? (gs.isDirty ? 'dirty' : 'clean') : 'unknown',
                        });
                    }),
                );
            }
            const picked = await vscode.window.showQuickPick(
                [
                    { label: '$(add) New App Wizard (bench new-app)', action: 'new' as const },
                    { label: '$(cloud-download) Fetch App (bench get-app)', action: 'get' as const },
                    { label: '$(extensions) Install App on Active Site', action: 'install' as const },
                    { label: '$(trash) Uninstall App from Active Site', action: 'uninstall' as const },
                    {
                        label: '$(repo) Inspect Local App Repositories (Git Branch & Status)',
                        action: 'inspect' as const,
                    },
                ],
                { placeHolder: `Bench Apps (${inv.repoApps.length} local repos · Site: ${site ?? 'None'})` },
            );
            if (!picked) {
                return;
            }
            if (picked.action === 'inspect') {
                const items = inv.repoApps.map((repo) => {
                    const g = gitByRepo.get(repo.name);
                    const installed = inv.siteInstalledKnown
                        ? inv.siteInstalledApps.includes(repo.name)
                            ? 'Installed on active site'
                            : 'Not installed on active site'
                        : 'Site install status unknown';
                    return {
                        label: `$(repo) ${repo.name}`,
                        description: g?.branch ? `${g.branch} (${g.dirtyLabel})` : (repo.gitBranch ?? 'no git'),
                        detail: `${installed} · ${repo.path}`,
                        repoPath: repo.path,
                    };
                });
                const chosen = await vscode.window.showQuickPick(items, {
                    title: 'Frappe Bench Local App Repositories',
                    placeHolder: 'Select an app to reveal its folder',
                });
                if (chosen) {
                    await vscode.commands.executeCommand('revealFileInOS', vscode.Uri.file(chosen.repoPath));
                }
                return;
            }
            if (picked.action === 'new') {
                let meta: NewAppWizardMetadata = {
                    appName: '',
                    appTitle: '',
                    appDescription: '',
                    publisher: '',
                    email: '',
                    license: 'MIT',
                };
                let targetPath = '';
                while (true) {
                    const appName = await vscode.window.showInputBox({
                        title: 'New App Wizard (1/6) — App Identifier',
                        prompt: 'Enter new app identifier (lowercase snake_case)',
                        value: meta.appName,
                        validateInput: (val) => {
                            const res = validateNewAppName(benchRoot, val);
                            return res.ok ? undefined : res.reason;
                        },
                    });
                    if (!appName) {
                        return;
                    }
                    const nameCheck = validateNewAppName(benchRoot, appName);
                    if (!nameCheck.ok || !nameCheck.canonicalAppPath) {
                        void vscode.window.showWarningMessage(nameCheck.reason ?? 'Invalid app name.');
                        return;
                    }
                    targetPath = nameCheck.canonicalAppPath;
                    const defaultTitle = appName
                        .split('_')
                        .map((s) => (s ? s[0].toUpperCase() + s.slice(1) : ''))
                        .join(' ');
                    const appTitle = await vscode.window.showInputBox({
                        title: 'New App Wizard (2/6) — App Title',
                        prompt: 'Human-readable app title',
                        value: meta.appTitle || defaultTitle,
                    });
                    if (appTitle === undefined) {
                        return;
                    }
                    const appDescription = await vscode.window.showInputBox({
                        title: 'New App Wizard (3/6) — Description',
                        prompt: 'Short description of the app',
                        value: meta.appDescription || `${appTitle || defaultTitle} Frappe application`,
                    });
                    if (appDescription === undefined) {
                        return;
                    }
                    const publisher = await vscode.window.showInputBox({
                        title: 'New App Wizard (4/6) — Publisher',
                        prompt: 'Publisher or organization name',
                        value: meta.publisher || 'Frappe Developer',
                    });
                    if (publisher === undefined) {
                        return;
                    }
                    const email = await vscode.window.showInputBox({
                        title: 'New App Wizard (5/6) — Publisher Email',
                        prompt: 'Contact email address',
                        value: meta.email || 'developer@example.com',
                    });
                    if (email === undefined) {
                        return;
                    }
                    const license = await vscode.window.showQuickPick(
                        ['MIT', 'GPL-3.0', 'AGPL-3.0', 'Apache-2.0', 'Proprietary'],
                        { title: 'New App Wizard (6/6) — License', placeHolder: meta.license },
                    );
                    if (!license) {
                        return;
                    }
                    meta = {
                        appName: appName.trim(),
                        appTitle: appTitle.trim() || defaultTitle,
                        appDescription: appDescription.trim() || `${defaultTitle} Frappe application`,
                        publisher: publisher.trim() || 'Frappe Developer',
                        email: email.trim() || 'developer@example.com',
                        license,
                    };
                    const summary = formatNewAppSummary(meta, targetPath);
                    const previewPick = await vscode.window.showQuickPick(
                        [
                            {
                                label: '$(check) Proceed & Create App',
                                description: `bench new-app ${meta.appName}`,
                                detail: summary.replace(/\n/g, ' · '),
                                choice: 'proceed' as const,
                            },
                            {
                                label: '$(edit) Back / Edit Metadata',
                                description: 'Revise app details before creating',
                                choice: 'edit' as const,
                            },
                            {
                                label: '$(close) Cancel',
                                description: 'Abort without creating files',
                                choice: 'cancel' as const,
                            },
                        ],
                        { title: `New App Wizard — Preview "${meta.appName}"` },
                    );
                    if (!previewPick || previewPick.choice === 'cancel') {
                        return;
                    }
                    if (previewPick.choice === 'proceed') {
                        break;
                    }
                }
                const outcome = await runBenchFinite(
                    `New App (${meta.appName})`,
                    'new-app',
                    buildNewAppArgv(meta.appName),
                    undefined,
                    formatNewAppSummary(meta, targetPath),
                );
                if (outcome?.status === 'succeeded') {
                    const createdExists = fs.existsSync(targetPath);
                    const gitInfo = createdExists ? await inspectRepoGitStatus(targetPath) : undefined;
                    await treeViewHelper.refreshFromServer();
                    deps.onSitesUpdated();
                    void dashboardPanel.refresh();
                    if (!createdExists) {
                        void vscode.window.showWarningMessage(
                            `bench new-app exited 0, but "${targetPath}" was not found on disk.`,
                        );
                        return;
                    }
                    const actions = [...(site ? [`Install on ${site}`] : []), 'Reveal App Folder', 'Done'];
                    const next = await vscode.window.showInformationMessage(
                        `Created app "${meta.appName}" (${gitInfo?.branch ? `git:${gitInfo.branch}` : 'verified on disk'}).`,
                        ...actions,
                    );
                    if (next === `Install on ${site}` && site) {
                        const inst = await runBenchFinite(
                            `Install ${meta.appName} on ${site}`,
                            'install-app',
                            buildInstallAppArgv(site, meta.appName),
                            site,
                        );
                        if (inst?.status === 'succeeded') {
                            await treeViewHelper.refreshFromServer();
                            deps.onSitesUpdated();
                            void dashboardPanel.refresh();
                        }
                    } else if (next === 'Reveal App Folder') {
                        await vscode.commands.executeCommand('revealFileInOS', vscode.Uri.file(targetPath));
                    }
                }
                return;
            }
            if (picked.action === 'get') {
                const repoUrl = await vscode.window.showInputBox({
                    prompt: 'Enter Git repository URL or app slug for bench get-app',
                });
                if (!repoUrl?.trim()) {
                    return;
                }
                const branch = await vscode.window.showInputBox({
                    prompt: 'Optional branch name (leave empty for default)',
                    validateInput: (val) => {
                        const res = validateGitBranch(val);
                        return res.ok ? undefined : res.reason;
                    },
                });
                if (branch === undefined) {
                    return;
                }
                const validated = validateGetAppArgs(repoUrl, branch);
                if (!validated.ok) {
                    void vscode.window.showErrorMessage(validated.reason);
                    return;
                }
                const safeUrl = sanitizeRemoteUrlForDisplay(repoUrl);
                const outcome = await runBenchFinite(
                    `Fetch App (${safeUrl})`,
                    'get-app',
                    validated.argv,
                    undefined,
                    `Fetch remote app from ${safeUrl}${branch.trim() ? ` (branch ${branch.trim()})` : ''}`,
                );
                if (outcome?.status === 'succeeded') {
                    await treeViewHelper.refreshFromServer();
                    deps.onSitesUpdated();
                    void dashboardPanel.refresh();
                }
                return;
            }
            if (!site) {
                void vscode.window.showWarningMessage('Select an active Frappe site first.');
                return;
            }
            if (picked.action === 'install') {
                const appPick = await vscode.window.showQuickPick(
                    inv.repoApps.map((a) => {
                        const g = gitByRepo.get(a.name);
                        return {
                            label: a.name,
                            description: g?.branch ? `${g.branch} (${g.dirtyLabel})` : a.gitBranch,
                        };
                    }),
                    { placeHolder: `Select app to install on ${site}` },
                );
                if (!appPick) {
                    return;
                }
                const outcome = await runBenchFinite(
                    `Install ${appPick.label} on ${site}`,
                    'install-app',
                    buildInstallAppArgv(site, appPick.label),
                    site,
                );
                if (outcome?.status === 'succeeded') {
                    await treeViewHelper.refreshFromServer();
                    deps.onSitesUpdated();
                    void dashboardPanel.refresh();
                }
                return;
            }
            const uninstallCandidates = inv.siteInstalledKnown
                ? inv.siteInstalledApps.filter((a) => a !== 'frappe')
                : inv.repoApps.map((a) => a.name).filter((a) => a !== 'frappe');
            const app = await vscode.window.showQuickPick(uninstallCandidates, {
                placeHolder: `Select app to UNINSTALL from ${site}`,
            });
            if (!app) {
                return;
            }
            const uninstallOutcome = await runBenchFinite(
                `Uninstall ${app} from ${site}`,
                'uninstall-app',
                buildUninstallAppArgv(site, app),
                site,
                `Uninstall "${app}" from "${site}" (source repository is preserved)`,
            );
            if (uninstallOutcome?.status === 'succeeded') {
                await treeViewHelper.refreshFromServer();
                deps.onSitesUpdated();
                void dashboardPanel.refresh();
            }
        }),
        registerCommand(`${serverId}.benchMaintenance`, async () => {
            const benchRoot = deps.getActiveBenchRoot();
            if (!benchRoot) {
                void vscode.window.showWarningMessage('Open a Frappe bench workspace first.');
                return;
            }
            const site = deps.getActiveSite();
            const picked = await vscode.window.showQuickPick(
                [
                    { label: '$(clear-all) Clear Cache (Tier 1)', recipeKind: 'clear-cache' as const },
                    { label: '$(globe) Clear Website Cache (Tier 1)', recipeKind: 'clear-website-cache' as const },
                    { label: '$(tools) Build Assets (Tier 1)', recipeKind: 'build' as const },
                    { label: '$(eye) Watch Assets (Tier 1)', recipeKind: 'watch' as const },
                    { label: '$(database) Migrate Active Site (Tier 2)', recipeKind: 'migrate' as const },
                    { label: '$(sync) Reload Doc (reload-doc · Tier 2)', recipeKind: 'reload-doc' as const },
                    { label: '$(export) Export Fixtures (Tier 2)', recipeKind: 'export-fixtures' as const },
                ],
                { placeHolder: `Bench Maintenance Recipes (Active Site: ${site ?? 'None'})` },
            );
            if (!picked) {
                return;
            }
            if (picked.recipeKind === 'build') {
                await vscode.commands.executeCommand(`${serverId}.benchBuild`);
                return;
            }
            if (picked.recipeKind === 'watch') {
                const benchExe = (await resolveBenchExecutable(benchRoot)) ?? 'bench';
                const startRes = await gateway.startProcessGroup(
                    {
                        hostId,
                        benchRoot,
                        operation: 'watch',
                        executable: benchExe,
                        argv: buildMaintenanceRecipeArgv({ kind: 'watch' }),
                    },
                    {
                        onOutput: (chunk) => outputChannel.info(`[bench watch] ${chunk.trimEnd()}`),
                        onExit: () => void dashboardPanel.refresh(),
                    },
                );
                void dashboardPanel.refresh();
                if (startRes.status === 'running') {
                    void vscode.window.showInformationMessage('Bench asset watcher started.');
                } else {
                    void vscode.window.showWarningMessage(startRes.reason ?? 'Could not start asset watcher.');
                }
                return;
            }
            if (!site) {
                void vscode.window.showWarningMessage('Select an active Frappe site first.');
                return;
            }
            if (picked.recipeKind === 'reload-doc') {
                const appNames = deps.getActiveBenchApps().map((a) => a.name);
                const app =
                    appNames.length > 0
                        ? await vscode.window.showQuickPick(appNames, { placeHolder: 'Select app for reload-doc' })
                        : await vscode.window.showInputBox({ prompt: 'App name (e.g. erpnext)' });
                if (!app) {
                    return;
                }
                const moduleName = await vscode.window.showInputBox({
                    prompt: 'Module slug (e.g. accounts)',
                    value: 'core',
                });
                if (!moduleName?.trim()) {
                    return;
                }
                const doctypeName = await vscode.window.showInputBox({
                    prompt: 'DocType slug (e.g. sales_invoice)',
                });
                if (!doctypeName?.trim()) {
                    return;
                }
                await runBenchFinite(
                    `Reload Doc (${app}/${moduleName}/${doctypeName})`,
                    'reload-doc',
                    buildMaintenanceRecipeArgv({
                        kind: 'reload-doc',
                        site,
                        app,
                        module: moduleName.trim(),
                        doctype: doctypeName.trim(),
                    }),
                    site,
                );
                return;
            }
            if (picked.recipeKind === 'export-fixtures') {
                const appNames = deps.getActiveBenchApps().map((a) => a.name);
                const app =
                    appNames.length > 0
                        ? await vscode.window.showQuickPick(['All Apps', ...appNames], {
                              placeHolder: 'Select app owner for export-fixtures',
                          })
                        : 'All Apps';
                if (!app) {
                    return;
                }
                const targetApp = app === 'All Apps' ? undefined : app;
                let fixturePreview = 'Exports configured fixtures from hooks.py into app fixtures/*.json';
                if (targetApp) {
                    const hooksPath = path.join(benchRoot, 'apps', targetApp, targetApp, 'hooks.py');
                    const fixturesDir = path.join(benchRoot, 'apps', targetApp, targetApp, 'fixtures');
                    try {
                        const hooksText = fs.existsSync(hooksPath) ? fs.readFileSync(hooksPath, 'utf8') : '';
                        const hasFixtures = /^\s*fixtures\s*=/m.test(hooksText);
                        const existingFiles = fs.existsSync(fixturesDir)
                            ? fs
                                  .readdirSync(fixturesDir)
                                  .filter((f) => f.endsWith('.json'))
                                  .slice(0, 8)
                            : [];
                        fixturePreview = hasFixtures
                            ? `Target: ${fixturesDir} (existing: ${existingFiles.length > 0 ? existingFiles.join(', ') : 'none yet'})`
                            : `Warning: no top-level fixtures = [...] declaration detected in ${hooksPath}. Target: ${fixturesDir}`;
                    } catch {
                        fixturePreview = `Target fixtures directory: ${fixturesDir}`;
                    }
                }
                await runBenchFinite(
                    `Export Fixtures (${site})`,
                    'export-fixtures',
                    buildMaintenanceRecipeArgv({
                        kind: 'export-fixtures',
                        site,
                        app: targetApp,
                    }),
                    site,
                    fixturePreview,
                );
                return;
            }
            await runBenchFinite(
                `${picked.recipeKind} (${site})`,
                picked.recipeKind,
                buildMaintenanceRecipeArgv({ kind: picked.recipeKind, site }),
                site,
            );
        }),
        registerCommand(`${serverId}.benchMigrate`, async () => {
            const site = deps.getActiveSite();
            if (!site) {
                void vscode.window.showWarningMessage('Select an active Frappe site first.');
                return;
            }
            await runBenchFinite(
                `Migrate (${site})`,
                'migrate',
                buildMaintenanceRecipeArgv({ kind: 'migrate', site }),
                site,
            );
        }),
        registerCommand(`${serverId}.benchBuild`, async () => {
            const benchRoot = deps.getActiveBenchRoot();
            if (!benchRoot) {
                void vscode.window.showWarningMessage('Open a Frappe bench workspace first.');
                return;
            }
            const appNames = deps.getActiveBenchApps().map((a) => a.name);
            const pickedApp =
                appNames.length > 0
                    ? await vscode.window.showQuickPick(['All Apps', ...appNames], {
                          placeHolder: 'Select app to build assets for',
                      })
                    : 'All Apps';
            if (!pickedApp) {
                return;
            }
            await runBenchFinite(
                `Build (${pickedApp})`,
                'build',
                buildMaintenanceRecipeArgv({
                    kind: 'build',
                    app: pickedApp === 'All Apps' ? undefined : pickedApp,
                }),
            );
        }),
        registerCommand(`${serverId}.benchClearCache`, async () => {
            const site = deps.getActiveSite();
            if (!site) {
                void vscode.window.showWarningMessage('Select an active Frappe site first.');
                return;
            }
            await runBenchFinite(
                `Clear Cache (${site})`,
                'clear-cache',
                buildMaintenanceRecipeArgv({ kind: 'clear-cache', site }),
                site,
            );
        }),
        registerCommand(`${serverId}.benchConsole`, async () => {
            const benchRoot = deps.getActiveBenchRoot();
            const site = deps.getActiveSite();
            if (!benchRoot || !site) {
                void vscode.window.showWarningMessage('Select an active Frappe site first.');
                return;
            }
            if (!vscode.workspace.isTrusted) {
                void vscode.window.showWarningMessage('Interactive console is disabled in untrusted workspaces.');
                return;
            }
            const modes = inspectSiteEffectiveModes(benchRoot, site);
            const consoleChoice = await vscode.window.showQuickPick(
                [
                    { label: '$(terminal) Python Console (bench console)', consoleKind: 'python' as const },
                    {
                        label: `$(database) Database Console (${modes.dbType ?? 'mariadb'})`,
                        consoleKind: 'db' as const,
                    },
                ],
                { placeHolder: `Open site-bound interactive console for ${site}` },
            );
            if (!consoleChoice) {
                return;
            }
            const benchExe = (await resolveBenchExecutable(benchRoot)) ?? 'bench';
            const argv =
                consoleChoice.consoleKind === 'python'
                    ? buildConsoleArgv({ kind: 'python', site })
                    : buildConsoleArgv({ kind: 'db', site, dbType: modes.dbType });
            launchBenchTerminal(`Frappe Console: ${site}`, benchRoot, benchExe, argv);
        }),
        registerCommand(`${serverId}.showQuickMenu`, async () => {
            const entries = buildQuickMenuEntries(serverId, {
                isBenchWorkspace: Boolean(deps.getActiveBenchRoot()),
            });
            const picked = await vscode.window.showQuickPick(entries, {
                placeHolder: 'Frappe Framework & AI Actions',
            });
            if (!picked) {
                return;
            }
            if (picked.command === '__openMcpLogs') {
                mcpOutputChannel.show();
                return;
            }
            if (picked.command === '__mcpStatus') {
                const status = await treeViewHelper.getMcpStatus();
                if (status?.running) {
                    void vscode.window.showInformationMessage(
                        `Frappe MCP Server running on 127.0.0.1:${status.port} (${status.toolCount ?? 0} tools, ${status.resourceCount ?? 0} resources).`,
                    );
                } else {
                    void vscode.window.showInformationMessage('Frappe MCP Server is currently stopped or disabled.');
                }
                return;
            }
            await vscode.commands.executeCommand(picked.command);
        }),
    ];

    return { disposables, updateSiteStatusBar, dashboardPanel };
}

import * as vscode from 'vscode';
import {
    buildGetAppArgv,
    buildInstallAppArgv,
    buildNewAppArgv,
    buildUninstallAppArgv,
    inspectBenchAppInventory,
    sanitizeRemoteUrlForDisplay,
    validateNewAppName,
} from '../commands/app_commands';
import {
    buildBackupArgv,
    buildRestoreArgv,
    listSiteBackupArtifacts,
    validateClonePlan,
    verifyBackupArtifact,
} from '../commands/backup_commands';
import {
    buildQuickMenuEntries,
    buildSiteStatusBarPresentation,
    computeDisabledAppsUpdate,
} from '../commands/bench_ui';
import { dispatchTerminalCommand, formatBenchCommand } from '../commands/bench_terminal_core';
import {
    EffectGateway,
    type BenchEffectOperation,
    type EffectOutcome,
} from '../commands/effects';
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

function launchBenchTerminal(
    name: string,
    cwd: string,
    executable: string,
    args: readonly string[],
): vscode.Terminal {
    const command = formatBenchCommand(executable, args, vscode.env.shell, process.platform);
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
        void vscode.window.showWarningMessage(`${label}: ${outcome.reason ?? 'Outcome indeterminate; verify bench state.'}`);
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
        const disabled = new Set(forSite && site ? bySite[site] ?? [] : workspace);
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

    const dashboardPanel = new BenchDashboardPanel(deps.webviewRegistry, {
        async loadState(_signal) {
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
            const health = await probeEnvironmentHealth({
                benchRoot,
                isTrusted: vscode.workspace.isTrusted,
                pythonExecutable: deps.getActiveInterpreterPath(),
                benchExecutable: benchExe,
            });
            const inventory = inspectBenchAppInventory(benchRoot, activeSite);
            const modes = activeSite ? inspectSiteEffectiveModes(benchRoot, activeSite) : undefined;
            const versionByName = new Map(deps.getActiveBenchApps().map((a) => [a.name, a.version]));
            return {
                viewState: 'ready',
                benchRoot,
                activeSite,
                cliDefaultSite: deps.getCliDefaultSite(),
                availableSites,
                developerMode: modes?.developerMode.value,
                maintenanceMode: modes?.maintenanceMode.value,
                processes: gateway.listManagedProcessGroups().map((g) => ({
                    id: g.id,
                    operation: g.operation,
                    status: g.status,
                    pid: g.pid,
                })),
                apps: inventory.repoApps.map((repo) => ({
                    name: repo.name,
                    version: versionByName.get(repo.name) ?? undefined,
                    installedOnSite: inventory.siteInstalledKnown
                        ? inventory.siteInstalledApps.includes(repo.name)
                        : 'unknown',
                })),
                healthChecks: health.checks,
            };
        },
        async handleAction(action, arg) {
            if (action === 'switchSite' && arg) {
                await deps.selectEditorSite(arg);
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
            if (action === 'migrate') {
                await vscode.commands.executeCommand(`${serverId}.benchMigrate`);
                return;
            }
            if (action === 'manageSite') {
                await vscode.commands.executeCommand(`${serverId}.manageSite`);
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
            const benchExe = benchRoot ? (await resolveBenchExecutable(benchRoot)) ?? 'bench' : 'bench';
            const report = await probeEnvironmentHealth({
                benchRoot,
                isTrusted: vscode.workspace.isTrusted,
                pythonExecutable: deps.getActiveInterpreterPath(),
                benchExecutable: benchExe,
            });
            const items = report.checks.map((c) => ({
                label: `${c.status === 'healthy' ? '$(pass)' : c.status === 'unhealthy' ? '$(error)' : '$(question)'} ${c.label}`,
                description: c.status.toUpperCase(),
                detail: c.repairHint ? `${c.detail} · Hint: ${c.repairHint}` : c.detail,
            }));
            await vscode.window.showQuickPick(items, {
                title: 'Frappe Environment Health Check',
                placeHolder: report.trusted
                    ? `Observed at ${report.observedAt}`
                    : 'Workspace is untrusted — probes disabled',
            });
        }),
        registerCommand(`${serverId}.serverControl`, async () => {
            const benchRoot = deps.getActiveBenchRoot();
            if (!benchRoot) {
                void vscode.window.showWarningMessage('Open a Frappe bench workspace first.');
                return;
            }
            const running = gateway.listManagedProcessGroups().filter((g) => g.benchRoot === benchRoot);
            const picked = await vscode.window.showQuickPick(
                [
                    { label: '$(play) Start Bench Dev Server', action: 'start' as const },
                    {
                        label: '$(debug-stop) Stop Extension-Owned Dev Server',
                        description: running.length > 0 ? `${running.length} running` : 'None running',
                        action: 'stop' as const,
                    },
                    { label: '$(debug-restart) Restart Extension-Owned Dev Server', action: 'restart' as const },
                ],
                { placeHolder: 'Manage extension-owned Bench dev server process group' },
            );
            if (!picked) {
                return;
            }
            const benchExe = (await resolveBenchExecutable(benchRoot)) ?? 'bench';
            if (picked.action === 'stop' || picked.action === 'restart') {
                for (const group of running) {
                    const stopRes = await gateway.stopProcessGroup(group.id);
                    if (stopRes.status !== 'stopped') {
                        void vscode.window.showWarningMessage(stopRes.reason ?? 'Could not confirm process exit.');
                        return;
                    }
                }
                if (picked.action === 'stop') {
                    void vscode.window.showInformationMessage('Extension-owned Bench process group stopped.');
                    return;
                }
            }
            const startRes = await gateway.startProcessGroup({
                hostId,
                benchRoot,
                operation: 'start',
                executable: benchExe,
                argv: ['start'],
            });
            if (startRes.status === 'running') {
                void vscode.window.showInformationMessage(
                    `Bench dev server started (PID ${startRes.pid ?? 'unknown'}).`,
                );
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
                    { label: '$(settings-gear) Inspect / Toggle Developer & Maintenance Mode', action: 'modes' as const },
                    { label: '$(globe) Preview Host Mapping (/etc/hosts)', action: 'hosts' as const },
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
                await runBenchFinite(
                    `Set ${modePick.key}=${modePick.nextValue ? '1' : '0'} (${activeSite})`,
                    'set-config',
                    buildModeToggleArgv(activeSite, modePick.key, modePick.nextValue),
                    activeSite,
                );
                return;
            }

            if (picked.action === 'hosts') {
                const target = activeSite ?? (await vscode.window.showQuickPick([...deps.getAvailableSites()]));
                if (!target) {
                    return;
                }
                const preview = buildHostMappingPreview(target);
                void vscode.window.showInformationMessage(`${preview.previewLine} — ${preview.note}`);
                return;
            }

            if (picked.action === 'backup') {
                if (!activeSite) {
                    void vscode.window.showWarningMessage('Select an active Frappe site first.');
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
                const outcome = await runBenchFinite(
                    `Backup Site (${activeSite})`,
                    'backup',
                    buildBackupArgv({ site: activeSite, withFiles: mode.withFiles }),
                    activeSite,
                );
                if (outcome?.status === 'succeeded') {
                    const latest = listSiteBackupArtifacts(benchRoot, activeSite)[0];
                    if (latest) {
                        const verified = verifyBackupArtifact(benchRoot, activeSite, latest.dbPath);
                        if (verified.ok) {
                            void vscode.window.showInformationMessage(
                                `Verified backup artifact (${verified.sizeBytes} bytes, sha256:${verified.sha256?.slice(0, 12)}…).`,
                            );
                        }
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
                const verified = verifyBackupArtifact(benchRoot, sourceSite, pickedArt.artifact.dbPath);
                if (!verified.ok || !verified.canonicalPath) {
                    void vscode.window.showErrorMessage(`Backup verification failed: ${verified.reason}`);
                    return;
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
                await runBenchFinite(
                    `${picked.action === 'clone' ? 'Clone' : 'Restore'} → ${targetSite}`,
                    picked.action === 'clone' ? 'clone' : 'restore',
                    buildRestoreArgv({
                        targetSite,
                        dbBackupPath: verified.canonicalPath,
                        publicFilesPath: pickedArt.artifact.publicFilesPath,
                        privateFilesPath: pickedArt.artifact.privateFilesPath,
                    }),
                    targetSite,
                    `Restore verified backup (${verified.sha256?.slice(0, 12)}…) into "${targetSite}"`,
                );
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
            const picked = await vscode.window.showQuickPick(
                [
                    { label: '$(add) New App Wizard (bench new-app)', action: 'new' as const },
                    { label: '$(cloud-download) Fetch App (bench get-app)', action: 'get' as const },
                    { label: '$(extensions) Install App on Active Site', action: 'install' as const },
                    { label: '$(trash) Uninstall App from Active Site', action: 'uninstall' as const },
                ],
                { placeHolder: `Bench Apps (${inv.repoApps.length} local repos · Site: ${site ?? 'None'})` },
            );
            if (!picked) {
                return;
            }
            if (picked.action === 'new') {
                const appName = await vscode.window.showInputBox({
                    prompt: 'Enter new app identifier (lowercase snake_case)',
                    validateInput: (val) => {
                        const res = validateNewAppName(benchRoot, val);
                        return res.ok ? undefined : res.reason;
                    },
                });
                if (!appName) {
                    return;
                }
                await runBenchFinite(`New App (${appName})`, 'new-app', buildNewAppArgv(appName));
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
                });
                const safeUrl = sanitizeRemoteUrlForDisplay(repoUrl);
                await runBenchFinite(
                    `Fetch App (${safeUrl})`,
                    'get-app',
                    buildGetAppArgv(repoUrl, branch),
                    undefined,
                    `Fetch remote app from ${safeUrl}`,
                );
                return;
            }
            if (!site) {
                void vscode.window.showWarningMessage('Select an active Frappe site first.');
                return;
            }
            if (picked.action === 'install') {
                const app = await vscode.window.showQuickPick(
                    inv.repoApps.map((a) => a.name),
                    { placeHolder: `Select app to install on ${site}` },
                );
                if (!app) {
                    return;
                }
                await runBenchFinite(`Install ${app} on ${site}`, 'install-app', buildInstallAppArgv(site, app), site);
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
            await runBenchFinite(
                `Uninstall ${app} from ${site}`,
                'uninstall-app',
                buildUninstallAppArgv(site, app),
                site,
                `Uninstall "${app}" from "${site}" (source repository is preserved)`,
            );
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
                const startRes = await gateway.startProcessGroup({
                    hostId,
                    benchRoot,
                    operation: 'watch',
                    executable: benchExe,
                    argv: buildMaintenanceRecipeArgv({ kind: 'watch' }),
                });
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
                await runBenchFinite(
                    `Export Fixtures (${site})`,
                    'export-fixtures',
                    buildMaintenanceRecipeArgv({
                        kind: 'export-fixtures',
                        site,
                        app: app === 'All Apps' ? undefined : app,
                    }),
                    site,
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

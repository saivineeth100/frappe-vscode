import * as net from 'node:net';
import * as vscode from 'vscode';
import { inspectBenchAppInventory, inspectRepoGitStatus } from '../commands/app_commands';
import { checkBackupDiskSpace, listSiteBackupArtifacts } from '../commands/backup_commands';
import { launchBenchTerminal } from '../commands/benchTerminal';
import {
    buildQuickMenuEntries,
    buildSiteStatusBarPresentation,
    computeDisabledAppsUpdate,
    suggestCrossAppExtraPaths,
} from '../commands/bench_ui';
import { EffectGateway } from '../commands/effects';
import { SaveNudgeCoalescer, classifySavedFileNudge } from '../commands/maintenance_commands';
import {
    buildHostMappingPreview,
    inspectSiteEffectiveModes,
    probeEnvironmentHealth,
    readBenchWebserverPort,
} from '../commands/site_commands';
import { registerCommand, type HostSessionSnapshot } from '../common';
import { SkillAppVersion } from '../skills/skillSync';
import { resolveBenchExecutable } from '../testing/frappeTestController';
import { TreeViewHelper } from '../tree_view_helper';
import { BenchDashboardPanel } from '../views/bench_dashboard';
import { ActivityRing } from '../views/bench_dashboard/activity';
import {
    DashboardActionKind,
    DashboardDb,
    DashboardTab,
    type DashboardAction,
    type DashboardDbType,
    type FormResultPayload,
} from '../views/bench_dashboard/protocol';
import type {
    DashboardCommandOrigin,
    DashboardCommandParamDetail,
    DashboardCommandParamPreview,
    DashboardCommandRow,
    DashboardFixturesPreview,
    DashboardSiteRow,
} from '../views/bench_dashboard/state';
import { WebviewRegistry } from '../views/webview_session';
import {
    runBenchBuildQuickPick,
    runBenchConsoleQuickPick,
    runBenchMaintenanceQuickPick,
    runManageAppsQuickPick,
    runManageSiteQuickPick,
    runServerControlQuickPick,
} from './bench/benchQuickPicks';
import { BenchWorkflows, type WorkflowResult } from './bench/benchWorkflows';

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

function probeLocalPort(port: number, timeoutMs = 300): Promise<boolean> {
    return new Promise((resolve) => {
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
}

function toFormResult(actionKind: DashboardAction['kind'], res: WorkflowResult): FormResultPayload {
    return {
        actionKind,
        status: res.status,
        message: res.message,
        ...(res.fieldErrors ? { fieldErrors: res.fieldErrors } : {}),
        ...(res.data ? { data: res.data } : {}),
    };
}

function normalizeDbType(raw?: string): DashboardDbType {
    const clean = (raw ?? '').trim().toLowerCase();
    if (clean === DashboardDb.Postgres || clean === DashboardDb.Sqlite) {
        return clean;
    }
    return DashboardDb.Mariadb;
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

    const activityRing = new ActivityRing();
    let dashboardPanelRef: BenchDashboardPanel | undefined;

    const workflows = new BenchWorkflows(
        gateway,
        {
            hostId,
            getBenchRoot: () => deps.getActiveBenchRoot(),
            getActiveSite: () => deps.getActiveSite(),
            getAvailableSites: () => deps.getAvailableSites(),
            getCliDefaultSite: () => deps.getCliDefaultSite(),
            getBenchApps: () => deps.getActiveBenchApps().map((a) => a.name),
            isWorkspaceTrusted: () => vscode.workspace.isTrusted,
            resolveBenchExecutable,
            selectEditorSite: async (site) => {
                await deps.selectEditorSite(site);
                updateSiteStatusBar();
            },
            refreshDiscoveredSites: () => treeViewHelper.getAvailableSites(),
            updateDiscoveredSites: (sites, defaultSite) => deps.updateDiscoveredSites(sites, defaultSite),
            refreshTreeView: async () => {
                await treeViewHelper.refreshFromServer();
            },
            notifySitesUpdated: () => {
                deps.onSitesUpdated();
                updateSiteStatusBar();
            },
            notifyDashboardRefresh: () => {
                void dashboardPanelRef?.refresh();
            },
            configureEditor: () => deps.configureEditor(),
            logOutput: (line) => outputChannel.info(line),
            showOutputChannel: () => outputChannel.show(true),
            showInfo: (msg) => void vscode.window.showInformationMessage(msg),
            showWarning: (msg) => void vscode.window.showWarningMessage(msg),
            showError: (msg) => void vscode.window.showErrorMessage(msg),
            launchTerminal: (name, cwd, exe, argv) => {
                launchBenchTerminal(name, cwd, exe, argv);
            },
            probePort: probeLocalPort,
            runWithProgress: <T>(label: string, task: (signal: AbortSignal) => Promise<T>): Promise<T> =>
                Promise.resolve(
                    vscode.window.withProgress(
                        {
                            location: vscode.ProgressLocation.Notification,
                            title: `Frappe: ${label}`,
                            cancellable: true,
                        },
                        async (_progress, token) => {
                            const ac = new AbortController();
                            const sub = token.onCancellationRequested(() => ac.abort());
                            try {
                                return await task(ac.signal);
                            } finally {
                                sub.dispose();
                            }
                        },
                    ),
                ),
        },
        activityRing,
        () => dashboardPanelRef?.postActivity(activityRing.list()),
    );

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

    const toggleSingleAppLsp = async (params: {
        app: string;
        scope: 'workspace' | 'site';
        site?: string;
        enabled: boolean;
    }): Promise<FormResultPayload> => {
        const forSite = params.scope === 'site';
        const site = params.site ?? deps.getActiveSite();
        if (forSite && !site) {
            return {
                actionKind: DashboardActionKind.ToggleAppLsp,
                status: 'invalid',
                message: 'Select an active site first.',
            };
        }
        const config = vscode.workspace.getConfiguration(serverId);
        const workspace = config.get<string[]>('lsp.disabledApps', []);
        const bySite = config.get<Record<string, string[]>>('lsp.disabledAppsBySite', {});
        const currentDisabled = new Set(forSite && site ? (bySite[site] ?? []) : workspace);
        if (params.enabled) {
            currentDisabled.delete(params.app);
        } else {
            currentDisabled.add(params.app);
        }
        const update = computeDisabledAppsUpdate({
            forSite,
            site,
            workspaceDisabled: workspace,
            disabledBySite: bySite,
            selectedLabels: [...currentDisabled],
        });
        await config.update(update.settingKey, update.value, vscode.ConfigurationTarget.Workspace);
        deps.configureEditor();
        return {
            actionKind: DashboardActionKind.ToggleAppLsp,
            status: 'succeeded',
            message: `${params.enabled ? 'Enabled' : 'Muted'} Frappe editor features for ${params.app} (${forSite ? site : 'workspace'}).`,
        };
    };

    const commandLookup = new Map<
        string,
        { spec: Record<string, unknown>; filePath?: string; line?: number; hasLocalFile: boolean }
    >();

    async function loadDashboardCommands(appNames: readonly string[]): Promise<DashboardCommandRow[]> {
        const parents = ['commands:bench', ...appNames.filter((n) => n !== 'bench').map((n) => `commands:${n}`)];
        const rows: DashboardCommandRow[] = [];
        commandLookup.clear();

        for (const parent of parents) {
            let cursor: string | undefined;
            for (let pageIdx = 0; pageIdx < 10; pageIdx += 1) {
                const page = await deps.treeViewHelper.getPaginatedData({
                    dataType: 'children',
                    parent,
                    ...(cursor ? { cursor } : {}),
                });
                if (!page || !Array.isArray(page.items)) {
                    break;
                }
                for (const raw of page.items) {
                    if (raw.kind !== 'command') {
                        continue;
                    }
                    const name =
                        typeof raw.commandName === 'string' && raw.commandName
                            ? raw.commandName
                            : String(raw.name ?? '');
                    const commandPath = typeof raw.name === 'string' && raw.name ? raw.name : name;
                    if (!commandPath) {
                        continue;
                    }
                    const originRaw = typeof raw.origin === 'string' ? raw.origin : 'custom';
                    const origin: DashboardCommandOrigin =
                        originRaw === 'bench_cli' || originRaw === 'installed' ? originRaw : 'custom';
                    const app = typeof raw.app === 'string' ? raw.app : '';
                    const filePath = typeof raw.filePath === 'string' && raw.filePath ? raw.filePath : undefined;
                    const line = typeof raw.line === 'number' && raw.line > 0 ? raw.line : 1;
                    const hasLocalFile = Boolean(
                        filePath && (filePath.startsWith('/') || /^[A-Za-z]:[\\/]/.test(filePath)),
                    );
                    const rawParams = Array.isArray(raw.params) ? (raw.params as Array<Record<string, unknown>>) : [];
                    const sortedRawParams = [...rawParams].sort(
                        (a, b) => Number(Boolean(b.required)) - Number(Boolean(a.required)),
                    );
                    const previews: DashboardCommandParamPreview[] = sortedRawParams.map((p) => {
                        const kind = typeof p.kind === 'string' ? p.kind : 'option';
                        const primary =
                            typeof p.primary_flag === 'string' && p.primary_flag ? p.primary_flag : undefined;
                        const pname = typeof p.name === 'string' ? p.name : 'param';
                        const label = kind === 'argument' ? `<${pname}>` : (primary ?? `--${pname}`);
                        return { label, required: Boolean(p.required), kind };
                    });
                    const paramsDetail: DashboardCommandParamDetail[] = sortedRawParams.map((p) => {
                        const kind = typeof p.kind === 'string' ? p.kind : 'option';
                        const pname = typeof p.name === 'string' ? p.name : 'param';
                        const decls = Array.isArray(p.param_decls)
                            ? p.param_decls.filter((d): d is string => typeof d === 'string')
                            : [];
                        const flags =
                            kind === 'argument' ? `<${pname}>` : decls.length > 0 ? decls.join(' / ') : `--${pname}`;
                        const ts =
                            p.type_spec && typeof p.type_spec === 'object'
                                ? (p.type_spec as Record<string, unknown>)
                                : undefined;
                        const choices = Array.isArray(ts?.choices)
                            ? ts.choices.filter((c): c is string => typeof c === 'string')
                            : [];
                        let typeLabel = typeof ts?.kind === 'string' ? ts.kind : 'string';
                        if (choices.length > 0) {
                            typeLabel = `choice(${choices.join(' | ')})`;
                        } else if (Boolean(p.is_flag)) {
                            typeLabel = 'flag';
                        } else if (Boolean(p.count)) {
                            typeLabel = 'count';
                        }
                        if (Boolean(p.multiple)) {
                            typeLabel += ' (multi)';
                        }
                        const envList = Array.isArray(p.envvar)
                            ? p.envvar.filter((e): e is string => typeof e === 'string')
                            : [];
                        return {
                            name: pname,
                            kind,
                            flags,
                            typeLabel,
                            required: Boolean(p.required),
                            defaultValue:
                                typeof p.default === 'string' || typeof p.default === 'number'
                                    ? String(p.default)
                                    : undefined,
                            help: typeof p.help === 'string' && p.help ? p.help : undefined,
                            envvar: envList.length > 0 ? envList.join(', ') : undefined,
                            isFlag: Boolean(p.is_flag),
                            multiple: Boolean(p.multiple),
                            count: Boolean(p.count),
                        };
                    });
                    const usesSiteContext = Boolean(raw.usesSiteContext);
                    const argUsage = paramsDetail
                        .filter((p) => p.kind === 'argument')
                        .map((p) => (p.required ? `<${p.name}>` : `[${p.name}]`));
                    if (paramsDetail.some((p) => p.kind !== 'argument')) {
                        argUsage.push('[options]');
                    }
                    const usage = `bench ${usesSiteContext ? '[--site <site>] ' : ''}${commandPath}${argUsage.length > 0 ? ` ${argUsage.join(' ')}` : ''}`;
                    const requiredCount = previews.filter((p) => p.required).length;
                    const id = `${origin}:${app}:${commandPath}:${filePath ?? ''}:${line}`;
                    const cmdPathArr = Array.isArray(raw.commandPath)
                        ? raw.commandPath.filter((p): p is string => typeof p === 'string')
                        : commandPath.split(/\s+/).filter(Boolean);
                    commandLookup.set(id, {
                        spec: {
                            name,
                            func_name: typeof raw.funcName === 'string' ? raw.funcName : name,
                            kind: typeof raw.commandKind === 'string' ? raw.commandKind : 'command',
                            command_path: cmdPathArr,
                            params: rawParams,
                            help: typeof raw.help === 'string' ? raw.help : null,
                            lineno: line,
                            is_exported: raw.isExported !== false,
                            uses_site_context: usesSiteContext,
                        },
                        filePath,
                        line,
                        hasLocalFile,
                    });
                    rows.push({
                        id,
                        name,
                        commandPath,
                        app,
                        origin,
                        kind: raw.commandKind === 'group' ? 'group' : 'command',
                        isExported: raw.isExported !== false,
                        usesSiteContext,
                        help: typeof raw.help === 'string' && raw.help ? raw.help : undefined,
                        filePath,
                        line,
                        hasLocalFile,
                        requiredCount,
                        paramCount: previews.length,
                        paramsPreview: previews,
                        paramsDetail,
                        usage,
                    });
                }
                if (!page.nextCursor) {
                    break;
                }
                cursor = page.nextCursor;
            }
        }
        rows.sort((a, b) => a.commandPath.localeCompare(b.commandPath) || a.origin.localeCompare(b.origin));
        return rows;
    }

    const dashboardPanel = new BenchDashboardPanel(
        deps.webviewRegistry,
        {
            async loadState(signal) {
                const benchRoot = deps.getActiveBenchRoot();
                const activeSite = deps.getActiveSite();
                const cliDefaultSite = deps.getCliDefaultSite();
                const availableSites = deps.getAvailableSites();
                if (!benchRoot) {
                    return {
                        viewState: 'unavailable',
                        availableSites: [],
                        processes: [],
                        apps: [],
                        healthChecks: [],
                        activity: activityRing.list(),
                        statusMessage: 'No Frappe Bench detected in this workspace.',
                    };
                }
                const benchExe = (await resolveBenchExecutable(benchRoot)) ?? 'bench';
                const activeModes = activeSite ? inspectSiteEffectiveModes(benchRoot, activeSite) : undefined;
                const health = await probeEnvironmentHealth({
                    benchRoot,
                    activeSite,
                    dbType: activeModes?.dbType,
                    isTrusted: vscode.workspace.isTrusted,
                    pythonExecutable: deps.getActiveInterpreterPath(),
                    benchExecutable: benchExe,
                    signal,
                });
                const inventory = inspectBenchAppInventory(benchRoot, activeSite);
                const versionByName = new Map(deps.getActiveBenchApps().map((a) => [a.name, a.version]));

                const config = vscode.workspace.getConfiguration(serverId);
                const wsDisabled = new Set(config.get<string[]>('lsp.disabledApps', []));
                const bySiteDisabled = config.get<Record<string, string[]>>('lsp.disabledAppsBySite', {});
                const siteDisabled = new Set(activeSite ? (bySiteDisabled[activeSite] ?? []) : []);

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
                            editorDisabledWorkspace: wsDisabled.has(repo.name),
                            editorDisabledSite: siteDisabled.has(repo.name),
                        };
                    }),
                );

                const siteRows: DashboardSiteRow[] = availableSites.map((siteName) => {
                    const modes = inspectSiteEffectiveModes(benchRoot, siteName);
                    const hostPreview = buildHostMappingPreview(siteName);
                    const disk = checkBackupDiskSpace(benchRoot, siteName);
                    const backups = listSiteBackupArtifacts(benchRoot, siteName)
                        .slice(0, 10)
                        .map((b) => ({
                            timestamp: b.timestamp,
                            dbPath: b.dbPath,
                            dbSizeBytes: b.dbSizeBytes,
                            hasFiles: b.hasFiles,
                        }));
                    return {
                        name: siteName,
                        isActive: siteName === activeSite,
                        isCliDefault: siteName === cliDefaultSite,
                        dbType: modes.dbType,
                        hostName: modes.hostName,
                        developerMode: modes.developerMode,
                        maintenanceMode: modes.maintenanceMode,
                        pauseScheduler: modes.pauseScheduler,
                        hostMappingLine: hostPreview.previewLine,
                        hostMappingCommand: `bench --site ${hostPreview.siteName} add-to-hosts`,
                        backups,
                        backupDiskSpaceOk: disk.ok,
                        ...(disk.ok ? {} : { backupDiskSpaceWarning: disk.reason }),
                    };
                });

                const fixturesPreviews: Record<string, DashboardFixturesPreview> = {};
                for (const app of appsWithGit) {
                    fixturesPreviews[app.name] = workflows.previewExportFixtures(app.name);
                }

                const managed = gateway.listManagedProcessGroups();
                const hasOwnedServer = managed.some((g) => g.operation === 'start' && g.status !== 'stopped');
                const watcherRunning = managed.some((g) => g.operation === 'watch' && g.status !== 'stopped');
                const webserverPort = readBenchWebserverPort(benchRoot, 8000);
                const externalServerDetected =
                    !hasOwnedServer && !signal.aborted ? await probeLocalPort(webserverPort, 250) : false;

                const extraPaths = suggestCrossAppExtraPaths(
                    benchRoot,
                    appsWithGit.map((a) => a.name),
                );
                const commands = deps.treeViewHelper.serverInitialized
                    ? await loadDashboardCommands(appsWithGit.map((a) => a.name))
                    : [];

                return {
                    viewState: availableSites.length === 0 && appsWithGit.length === 0 ? 'empty' : 'ready',
                    benchRoot,
                    activeSite,
                    cliDefaultSite,
                    availableSites,
                    defaultDbType: normalizeDbType(activeModes?.dbType ?? siteRows[0]?.dbType),
                    developerMode: activeModes?.developerMode.value,
                    maintenanceMode: activeModes?.maintenanceMode.value,
                    externalServerDetected,
                    webserverPort,
                    watcherRunning,
                    sites: siteRows,
                    processes: managed.map((g) => ({
                        id: g.id,
                        operation: g.operation,
                        status: g.status,
                        pid: g.pid,
                        owned: true,
                    })),
                    apps: appsWithGit,
                    commands,
                    healthChecks: health.checks,
                    extraPathsAvailable: extraPaths.extraPaths.length > 0,
                    fixturesPreviews,
                    activity: activityRing.list(),
                };
            },
            validateField(field, value) {
                return workflows.validateField(field, value);
            },
            async handleAction(action: DashboardAction): Promise<FormResultPayload | void> {
                switch (action.kind) {
                    case DashboardActionKind.CopyText:
                        await vscode.env.clipboard.writeText(action.text);
                        vscode.window.setStatusBarMessage(`Copied ${action.label ?? 'text'} to clipboard`, 2500);
                        return;
                    case DashboardActionKind.SwitchSite:
                        await deps.selectEditorSite(action.site);
                        updateSiteStatusBar();
                        return;
                    case DashboardActionKind.SetCliDefault:
                        return toFormResult(action.kind, await workflows.setCliDefault(action.site));
                    case DashboardActionKind.CreateSite:
                        return toFormResult(action.kind, await workflows.createSite(action));
                    case DashboardActionKind.DropSite:
                        return toFormResult(action.kind, await workflows.dropSite(action));
                    case DashboardActionKind.SetSiteMode:
                        return toFormResult(action.kind, await workflows.setSiteMode(action));
                    case DashboardActionKind.SetSchedulerPaused:
                        return toFormResult(action.kind, await workflows.setSchedulerPaused(action));
                    case DashboardActionKind.BackupSite:
                        return toFormResult(action.kind, await workflows.backupSite(action));
                    case DashboardActionKind.VerifyBackup: {
                        const verified = await workflows.verifyBackup(action);
                        return {
                            actionKind: action.kind,
                            status: verified.ok ? 'succeeded' : 'failed',
                            message: verified.ok
                                ? `Verified backup (${verified.sizeBytes ?? 0} bytes, sha256:${verified.sha256?.slice(0, 16)}…)`
                                : (verified.reason ?? 'Backup verification failed.'),
                            data: {
                                dbPath: action.dbPath,
                                ...(verified.sha256 ? { sha256: verified.sha256 } : {}),
                            },
                        };
                    }
                    case DashboardActionKind.RestoreBackup:
                        return toFormResult(action.kind, await workflows.restoreBackup(action));
                    case DashboardActionKind.RevealBackup: {
                        const verified = await workflows.verifyBackup(action);
                        if (verified.ok && verified.canonicalPath) {
                            await vscode.commands.executeCommand(
                                'revealFileInOS',
                                vscode.Uri.file(verified.canonicalPath),
                            );
                        } else {
                            void vscode.window.showWarningMessage(
                                verified.reason ?? 'Backup file could not be verified.',
                            );
                        }
                        return;
                    }
                    case DashboardActionKind.InstallApp:
                        return toFormResult(action.kind, await workflows.installApp(action));
                    case DashboardActionKind.UninstallApp:
                        return toFormResult(action.kind, await workflows.uninstallApp(action));
                    case DashboardActionKind.GetApp:
                        return toFormResult(action.kind, await workflows.getApp(action));
                    case DashboardActionKind.NewApp:
                        return toFormResult(action.kind, await workflows.newApp(action));
                    case DashboardActionKind.RevealApp: {
                        const benchRoot = deps.getActiveBenchRoot();
                        if (!benchRoot) {
                            return;
                        }
                        const inv = inspectBenchAppInventory(benchRoot, deps.getActiveSite());
                        const matched = inv.repoApps.find((r) => r.name === action.app);
                        if (matched) {
                            await vscode.commands.executeCommand('revealFileInOS', vscode.Uri.file(matched.path));
                        }
                        return;
                    }
                    case DashboardActionKind.ToggleAppLsp:
                        return toggleSingleAppLsp(action);
                    case DashboardActionKind.StartServer:
                        return toFormResult(action.kind, await workflows.startServer());
                    case DashboardActionKind.StopServer:
                        return toFormResult(action.kind, await workflows.stopServer());
                    case DashboardActionKind.RestartServer:
                        return toFormResult(action.kind, await workflows.restartServer());
                    case DashboardActionKind.StartWatch:
                        return toFormResult(action.kind, await workflows.startWatch());
                    case DashboardActionKind.StopProcess:
                        return toFormResult(action.kind, await workflows.stopProcess(action.groupId));
                    case DashboardActionKind.ViewProcessOutput:
                        workflows.viewProcessOutput(action.groupId);
                        return;
                    case DashboardActionKind.RunRecipe:
                        return toFormResult(action.kind, await workflows.runRecipe(action));
                    case DashboardActionKind.ReloadDoc:
                        return toFormResult(action.kind, await workflows.reloadDoc(action));
                    case DashboardActionKind.ExportFixtures:
                        return toFormResult(action.kind, await workflows.exportFixtures(action));
                    case DashboardActionKind.OpenConsole:
                        return toFormResult(action.kind, await workflows.openConsole(action));
                    case DashboardActionKind.OpenDesk:
                        if (action.site && action.site !== deps.getActiveSite()) {
                            await deps.selectEditorSite(action.site);
                            updateSiteStatusBar();
                        }
                        await vscode.commands.executeCommand(`${serverId}.openInDesk`);
                        return;
                    case DashboardActionKind.OpenLogs:
                        await vscode.commands.executeCommand(`${serverId}.streamBenchLogs`);
                        return;
                    case DashboardActionKind.ShowOutput:
                        outputChannel.show(true);
                        return;
                    case DashboardActionKind.RunBenchCommand: {
                        const target = commandLookup.get(action.commandId);
                        if (!target) {
                            void vscode.window.showWarningMessage(
                                'Command metadata is stale - refresh the Bench Dashboard and try again.',
                            );
                            return;
                        }
                        await vscode.commands.executeCommand(`${serverId}.runBenchCommand`, {
                            commandSpec: target.spec,
                            commandId: action.commandId,
                        });
                        return;
                    }
                    case DashboardActionKind.OpenCommandSource: {
                        const target = commandLookup.get(action.commandId);
                        if (target?.hasLocalFile && target.filePath) {
                            await vscode.commands.executeCommand(
                                `${serverId}.openFileAtLine`,
                                target.filePath,
                                target.line ?? 1,
                            );
                        }
                        return;
                    }
                    case DashboardActionKind.CopyExtraPaths: {
                        const benchRoot = deps.getActiveBenchRoot();
                        if (!benchRoot) {
                            return;
                        }
                        const suggestion = suggestCrossAppExtraPaths(
                            benchRoot,
                            deps.getActiveBenchApps().map((a) => a.name),
                        );
                        if (suggestion.extraPaths.length > 0) {
                            const json = JSON.stringify(
                                { 'python.analysis.extraPaths': suggestion.extraPaths },
                                null,
                                2,
                            );
                            await vscode.env.clipboard.writeText(json);
                            void vscode.window.showInformationMessage(
                                'Copied read-only python.analysis.extraPaths suggestion to clipboard.',
                            );
                        }
                        return;
                    }
                    case DashboardActionKind.Refresh:
                        return;
                }
            },
        },
        deps.context.extensionUri,
    );
    dashboardPanelRef = dashboardPanel;

    const quickPickCtx = {
        gateway,
        workflows,
        outputChannel,
        getBenchRoot: () => deps.getActiveBenchRoot(),
        getActiveSite: () => deps.getActiveSite(),
        getAvailableSites: () => deps.getAvailableSites(),
        getBenchAppNames: () => deps.getActiveBenchApps().map((a) => a.name),
    };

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
                        await workflows.runRecipe({ recipe: 'clear-website-cache', site });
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
        registerCommand(`${serverId}.showCommandDetail`, async (arg?: unknown) => {
            let commandId =
                typeof arg === 'string'
                    ? arg
                    : arg &&
                        typeof arg === 'object' &&
                        'commandId' in arg &&
                        typeof (arg as { commandId?: unknown }).commandId === 'string'
                        ? (arg as { commandId: string }).commandId
                        : undefined;
            if (
                !commandId &&
                arg &&
                typeof arg === 'object' &&
                'commandPath' in arg &&
                typeof (arg as { commandPath?: unknown }).commandPath === 'string'
            ) {
                const targetPath = (arg as { commandPath: string }).commandPath.trim();
                const appNames = deps.getActiveBenchApps().map((a) => a.name);
                const loaded = await loadDashboardCommands(appNames);
                const matched = loaded.find((c) => c.commandPath === targetPath);
                commandId = matched?.id;
            }
            return dashboardPanel.show({ tab: DashboardTab.Commands, ...(commandId ? { commandId } : {}) });
        }),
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
                await workflows.setCliDefault(picked.site);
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
                    : 'Workspace is untrusted - probes disabled',
            });
            if (healthPick?.extraPathsJson) {
                await vscode.env.clipboard.writeText(healthPick.extraPathsJson);
                void vscode.window.showInformationMessage(
                    'Copied read-only python.analysis.extraPaths suggestion to clipboard.',
                );
            }
        }),
        registerCommand(`${serverId}.serverControl`, () => runServerControlQuickPick(quickPickCtx)),
        registerCommand(`${serverId}.manageSite`, () => runManageSiteQuickPick(quickPickCtx)),
        registerCommand(`${serverId}.manageApps`, () => runManageAppsQuickPick(quickPickCtx)),
        registerCommand(`${serverId}.benchMaintenance`, () => runBenchMaintenanceQuickPick(quickPickCtx)),
        registerCommand(`${serverId}.benchMigrate`, () => workflows.runRecipe({ recipe: 'migrate' })),
        registerCommand(`${serverId}.benchBuild`, () => runBenchBuildQuickPick(quickPickCtx)),
        registerCommand(`${serverId}.benchClearCache`, () => workflows.runRecipe({ recipe: 'clear-cache' })),
        registerCommand(`${serverId}.benchConsole`, () => runBenchConsoleQuickPick(quickPickCtx)),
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

import * as fs from 'node:fs';
import * as path from 'node:path';
import {
    buildInstallAppArgv,
    buildNewAppArgv,
    buildUninstallAppArgv,
    formatNewAppSummary,
    inspectRepoGitStatus,
    sanitizeRemoteUrlForDisplay,
    validateGetAppArgs,
    validateGitBranch,
    validateNewAppName,
    type NewAppWizardMetadata,
} from '../../commands/app_commands';
import {
    buildBackupArgv,
    buildRestoreArgv,
    checkBackupDiskSpace,
    listSiteBackupArtifacts,
    validateClonePlan,
    verifyBackupArtifactAsync,
    type BackupVerificationResult,
} from '../../commands/backup_commands';
import { EffectGateway, type BenchEffectOperation, type EffectOutcome } from '../../commands/effects';
import { buildConsoleArgv, buildMaintenanceRecipeArgv } from '../../commands/maintenance_commands';
import {
    buildCreateSiteArgv,
    buildDropSiteArgv,
    buildModeToggleArgv,
    buildSchedulerArgv,
    buildUseSiteArgv,
    inspectSiteEffectiveModes,
    readBenchWebserverPort,
    validateSiteName,
} from '../../commands/site_commands';
import { ActivityRing } from '../../views/bench_dashboard/activity';
import {
    DashboardActionKind,
    ValidateField,
    type DashboardDbType,
    type DashboardRecipeKind,
    type ValidateFieldName,
} from '../../views/bench_dashboard/protocol';
import type { DashboardActivityFollowUp, DashboardFixturesPreview } from '../../views/bench_dashboard/state';

export type WorkflowStatus = 'succeeded' | 'failed' | 'cancelled' | 'busy' | 'invalid';

export interface WorkflowResult {
    readonly status: WorkflowStatus;
    readonly message: string;
    readonly fieldErrors?: Readonly<Record<string, string>>;
    readonly data?: Readonly<Record<string, string>>;
}

export interface BenchWorkflowHost {
    readonly hostId: string;
    getBenchRoot(): string | undefined;
    getActiveSite(): string | undefined;
    getAvailableSites(): readonly string[];
    getCliDefaultSite(): string | undefined;
    getBenchApps(): readonly string[];
    isWorkspaceTrusted(): boolean;
    resolveBenchExecutable(benchRoot: string): Promise<string | undefined>;
    selectEditorSite(site: string): Promise<void>;
    refreshDiscoveredSites(): Promise<{ sites?: string[]; defaultSite?: string | null } | undefined>;
    updateDiscoveredSites(sites: string[], defaultSite?: string): void;
    refreshTreeView(): Promise<void>;
    notifySitesUpdated(): void;
    notifyDashboardRefresh(): void;
    configureEditor(): void;
    logOutput(line: string): void;
    showOutputChannel(): void;
    showInfo(message: string): void;
    showWarning(message: string): void;
    showError(message: string): void;
    launchTerminal(name: string, cwd: string, executable: string, argv: readonly string[]): void;
    probePort(port: number, timeoutMs?: number): Promise<boolean>;
    runWithProgress<T>(label: string, task: (signal: AbortSignal) => Promise<T>): Promise<T>;
}

function mapOutcomeStatus(outcome: EffectOutcome): Exclude<WorkflowStatus, 'invalid'> {
    if (outcome.status === 'succeeded') {
        return 'succeeded';
    }
    if (outcome.status === 'busy') {
        return 'busy';
    }
    if (outcome.status === 'rejected' && outcome.reason && /cancelled by user/i.test(outcome.reason)) {
        return 'cancelled';
    }
    return 'failed';
}

function defaultOutcomeMessage(label: string, outcome: EffectOutcome): string {
    if (outcome.status === 'succeeded') {
        return `${label} succeeded.`;
    }
    if (outcome.status === 'busy') {
        return `${label}: ${outcome.reason ?? 'Bench is busy.'}`;
    }
    if (outcome.status === 'rejected') {
        return `${label}: ${outcome.reason ?? 'Cancelled.'}`;
    }
    if (outcome.status === 'indeterminate') {
        return `${label}: ${outcome.reason ?? 'Outcome indeterminate; verify bench state.'}`;
    }
    return `${label} failed: ${outcome.reason ?? 'See Frappe logs for details.'}`;
}

/**
 * Single authoritative owner of Bench operational workflows shared by both the
 * React Bench Dashboard and Command Palette QuickPick fast paths.
 *
 * Every external command routes through `EffectGateway` (enforcing Tier-2 modal
 * confirmation, workspace trust, argv allowlists, concurrency locks, and secret
 * redaction). Never auto-retries mutating operations.
 */
export class BenchWorkflows {
    private readonly gateway: EffectGateway;
    private readonly host: BenchWorkflowHost;
    private readonly activity: ActivityRing;
    private readonly onActivityChanged?: () => void;

    constructor(
        gateway: EffectGateway,
        host: BenchWorkflowHost,
        activity: ActivityRing,
        onActivityChanged?: () => void,
    ) {
        this.gateway = gateway;
        this.host = host;
        this.activity = activity;
        this.onActivityChanged = onActivityChanged;
    }

    public getActivity(): readonly import('../../views/bench_dashboard/state').DashboardActivityEntry[] {
        return this.activity.list();
    }

    private emitActivity(): void {
        this.onActivityChanged?.();
    }

    private requireBenchRoot(): string | undefined {
        const benchRoot = this.host.getBenchRoot();
        if (!benchRoot) {
            this.host.showWarning('Open a Frappe bench workspace first.');
        }
        return benchRoot;
    }

    private async runFinite(
        label: string,
        operation: BenchEffectOperation,
        argv: readonly string[],
        options?: {
            site?: string;
            summary?: string;
            silentNotifications?: boolean;
            followUpOnSuccess?: () => DashboardActivityFollowUp | undefined;
        },
    ): Promise<{ outcome?: EffectOutcome; activityId?: string }> {
        const benchRoot = this.requireBenchRoot();
        if (!benchRoot) {
            return {};
        }
        const benchExe = (await this.host.resolveBenchExecutable(benchRoot)) ?? 'bench';
        const activityId = this.activity.start(label, { site: options?.site });
        this.emitActivity();

        const outcome = await this.host.runWithProgress(label, (signal) =>
            this.gateway.executeFinite(
                {
                    hostId: this.host.hostId,
                    benchRoot,
                    site: options?.site,
                    operation,
                    executable: benchExe,
                    argv,
                    summary: options?.summary,
                },
                signal,
            ),
        );

        if (outcome.output) {
            this.host.logOutput(`[${label}]\n${outcome.output}`);
        }

        const mapped = mapOutcomeStatus(outcome);
        const msg = defaultOutcomeMessage(label, outcome);
        this.activity.finish(activityId, mapped, msg, {
            followUp: mapped === 'succeeded' ? options?.followUpOnSuccess?.() : undefined,
        });
        this.emitActivity();

        if (!options?.silentNotifications) {
            if (outcome.status === 'succeeded') {
                this.host.showInfo(msg);
            } else if (outcome.status === 'busy' || outcome.status === 'indeterminate') {
                this.host.showWarning(msg);
            } else if (outcome.status === 'rejected') {
                if (outcome.reason && !/cancelled by user/i.test(outcome.reason)) {
                    this.host.showWarning(msg);
                }
            } else {
                this.host.showError(msg);
            }
        }

        return { outcome, activityId };
    }

    public validateField(field: ValidateFieldName, value: string): { ok: boolean; message?: string } {
        const benchRoot = this.host.getBenchRoot();
        if (!benchRoot) {
            return { ok: false, message: 'No Frappe bench workspace is open.' };
        }
        switch (field) {
            case ValidateField.NewSiteName: {
                const res = validateSiteName(benchRoot, value, { mustNotExist: true });
                return res.ok ? { ok: true } : { ok: false, message: res.reason ?? 'Invalid site name.' };
            }
            case ValidateField.NewAppName: {
                const res = validateNewAppName(benchRoot, value);
                return res.ok ? { ok: true } : { ok: false, message: res.reason ?? 'Invalid app name.' };
            }
            case ValidateField.GetAppUrl: {
                const res = validateGetAppArgs(value, '');
                return res.ok ? { ok: true } : { ok: false, message: res.reason };
            }
            case ValidateField.GetAppBranch: {
                const res = validateGitBranch(value);
                return res.ok ? { ok: true } : { ok: false, message: res.reason };
            }
        }
    }

    public async createSite(params: {
        siteName: string;
        dbType: DashboardDbType;
        installApps: readonly string[];
        makeActive: boolean;
    }): Promise<WorkflowResult> {
        const benchRoot = this.requireBenchRoot();
        if (!benchRoot) {
            return { status: 'invalid', message: 'Open a Frappe bench workspace first.' };
        }
        const cleanName = params.siteName.trim();
        const check = validateSiteName(benchRoot, cleanName, { mustNotExist: true });
        if (!check.ok) {
            const reason = check.reason ?? 'Invalid site name.';
            return { status: 'invalid', message: reason, fieldErrors: { siteName: reason } };
        }

        const { outcome } = await this.runFinite(
            `Create Site (${cleanName})`,
            'new-site',
            buildCreateSiteArgv({
                siteName: cleanName,
                dbType: params.dbType,
                installApps: params.installApps,
            }),
            { site: cleanName },
        );
        if (!outcome) {
            return { status: 'failed', message: 'Unable to execute create site.' };
        }
        const status = mapOutcomeStatus(outcome);
        if (status === 'succeeded') {
            const refreshed = await this.host.refreshDiscoveredSites();
            if (refreshed?.sites) {
                this.host.updateDiscoveredSites(refreshed.sites, refreshed.defaultSite ?? undefined);
                this.host.notifySitesUpdated();
            }
            if (params.makeActive) {
                await this.host.selectEditorSite(cleanName);
            }
            this.host.notifyDashboardRefresh();
            return { status: 'succeeded', message: `Created site "${cleanName}".`, data: { site: cleanName } };
        }
        return { status, message: defaultOutcomeMessage(`Create Site (${cleanName})`, outcome) };
    }

    public async dropSite(params: { site: string; typedConfirmation: string }): Promise<WorkflowResult> {
        const benchRoot = this.requireBenchRoot();
        if (!benchRoot) {
            return { status: 'invalid', message: 'Open a Frappe bench workspace first.' };
        }
        const target = params.site.trim();
        const check = validateSiteName(benchRoot, target);
        if (!check.ok) {
            return { status: 'invalid', message: check.reason ?? 'Invalid site name.' };
        }
        if (params.typedConfirmation !== target) {
            const reason = `Type exact site name "${target}" to confirm DROP.`;
            return { status: 'invalid', message: reason, fieldErrors: { typedConfirmation: reason } };
        }

        const { outcome } = await this.runFinite(`Drop Site (${target})`, 'drop-site', buildDropSiteArgv(target), {
            site: target,
            summary: `Permanently drop Frappe site "${target}"`,
        });
        if (!outcome) {
            return { status: 'failed', message: 'Unable to execute drop site.' };
        }
        const status = mapOutcomeStatus(outcome);
        if (status === 'succeeded') {
            const refreshed = await this.host.refreshDiscoveredSites();
            if (refreshed?.sites) {
                this.host.updateDiscoveredSites(refreshed.sites, refreshed.defaultSite ?? undefined);
                this.host.notifySitesUpdated();
            }
            this.host.notifyDashboardRefresh();
            return { status: 'succeeded', message: `Dropped site "${target}".` };
        }
        return { status, message: defaultOutcomeMessage(`Drop Site (${target})`, outcome) };
    }

    public async setSiteMode(params: {
        site: string;
        key: 'developer_mode' | 'maintenance_mode';
        enabled: boolean;
    }): Promise<WorkflowResult> {
        const benchRoot = this.requireBenchRoot();
        if (!benchRoot) {
            return { status: 'invalid', message: 'Open a Frappe bench workspace first.' };
        }
        const site = params.site.trim();
        const check = validateSiteName(benchRoot, site);
        if (!check.ok) {
            return { status: 'invalid', message: check.reason ?? 'Invalid site name.' };
        }
        const label = `Set ${params.key}=${params.enabled ? '1' : '0'} (${site})`;
        const { outcome } = await this.runFinite(
            label,
            'set-config',
            buildModeToggleArgv(site, params.key, params.enabled),
            { site },
        );
        if (!outcome) {
            return { status: 'failed', message: `Unable to update ${params.key}.` };
        }
        const status = mapOutcomeStatus(outcome);
        if (status === 'succeeded') {
            const updated = inspectSiteEffectiveModes(benchRoot, site);
            const observed = params.key === 'developer_mode' ? updated.developerMode : updated.maintenanceMode;
            this.host.notifySitesUpdated();
            this.host.notifyDashboardRefresh();
            const message = `Refreshed ${site}: ${params.key} is now ${observed.value === true ? 'ON' : observed.value === false ? 'OFF' : 'UNKNOWN'} (${observed.provenance}).`;
            return { status: 'succeeded', message };
        }
        return { status, message: defaultOutcomeMessage(label, outcome) };
    }

    public async setSchedulerPaused(params: { site: string; paused: boolean }): Promise<WorkflowResult> {
        const benchRoot = this.requireBenchRoot();
        if (!benchRoot) {
            return { status: 'invalid', message: 'Open a Frappe bench workspace first.' };
        }
        const site = params.site.trim();
        const check = validateSiteName(benchRoot, site);
        if (!check.ok) {
            return { status: 'invalid', message: check.reason ?? 'Invalid site name.' };
        }
        const operation: BenchEffectOperation = params.paused ? 'disable-scheduler' : 'enable-scheduler';
        const label = `${params.paused ? 'Pause' : 'Enable'} Scheduler (${site})`;
        const { outcome } = await this.runFinite(label, operation, buildSchedulerArgv(site, params.paused), {
            site,
            summary: `${params.paused ? 'Disable' : 'Enable'} background scheduler on "${site}"`,
        });
        if (!outcome) {
            return { status: 'failed', message: `Unable to run ${operation}.` };
        }
        const status = mapOutcomeStatus(outcome);
        if (status === 'succeeded') {
            this.host.notifySitesUpdated();
            this.host.notifyDashboardRefresh();
        }
        return { status, message: defaultOutcomeMessage(label, outcome) };
    }

    public async setCliDefault(siteName: string): Promise<WorkflowResult> {
        const benchRoot = this.requireBenchRoot();
        if (!benchRoot) {
            return { status: 'invalid', message: 'Open a Frappe bench workspace first.' };
        }
        const site = siteName.trim();
        const check = validateSiteName(benchRoot, site);
        if (!check.ok) {
            return { status: 'invalid', message: check.reason ?? 'Invalid site name.' };
        }
        const label = `Set Bench Default (${site})`;
        const { outcome } = await this.runFinite(label, 'use', buildUseSiteArgv(site), {
            site,
            summary: `Update sites/currentsite.txt to ${site}`,
        });
        if (!outcome) {
            return { status: 'failed', message: 'Unable to run bench use.' };
        }
        const status = mapOutcomeStatus(outcome);
        if (status === 'succeeded') {
            this.host.updateDiscoveredSites([...this.host.getAvailableSites()], site);
            this.host.configureEditor();
            this.host.notifySitesUpdated();
            this.host.notifyDashboardRefresh();
        }
        return { status, message: defaultOutcomeMessage(label, outcome) };
    }

    public async backupSite(params: { site: string; withFiles: boolean }): Promise<WorkflowResult> {
        const benchRoot = this.requireBenchRoot();
        if (!benchRoot) {
            return { status: 'invalid', message: 'Open a Frappe bench workspace first.' };
        }
        const site = params.site.trim();
        const check = validateSiteName(benchRoot, site);
        if (!check.ok) {
            return { status: 'invalid', message: check.reason ?? 'Invalid site name.' };
        }
        const spaceCheck = checkBackupDiskSpace(benchRoot, site);
        if (!spaceCheck.ok) {
            const msg = spaceCheck.reason ?? 'Insufficient free disk space for backup.';
            this.host.showError(msg);
            return { status: 'invalid', message: msg };
        }
        const priorTimestamps = new Set(listSiteBackupArtifacts(benchRoot, site).map((a) => a.timestamp));
        const label = `Backup Site (${site})`;
        const { outcome } = await this.runFinite(
            label,
            'backup',
            buildBackupArgv({ site, withFiles: params.withFiles }),
            { site },
        );
        if (!outcome) {
            return { status: 'failed', message: 'Unable to run backup.' };
        }
        const status = mapOutcomeStatus(outcome);
        if (status !== 'succeeded') {
            return { status, message: defaultOutcomeMessage(label, outcome) };
        }
        const afterArtifacts = listSiteBackupArtifacts(benchRoot, site);
        const latest = afterArtifacts.find((a) => !priorTimestamps.has(a.timestamp)) ?? afterArtifacts[0];
        this.host.notifyDashboardRefresh();
        if (!latest) {
            const warn = `Backup command exited 0 for "${site}", but no backup artifact was found in sites/${site}/private/backups.`;
            this.host.showWarning(warn);
            return { status: 'failed', message: warn };
        }
        const verified = await verifyBackupArtifactAsync(benchRoot, site, latest.dbPath);
        if (verified.ok) {
            const msg = `Verified ${latest.hasFiles ? 'full' : 'DB-only'} backup artifact (${verified.sizeBytes} bytes, sha256:${verified.sha256?.slice(0, 12)}…).`;
            this.host.showInfo(msg);
            return {
                status: 'succeeded',
                message: msg,
                data: {
                    dbPath: latest.dbPath,
                    sha256: verified.sha256 ?? '',
                    timestamp: latest.timestamp,
                },
            };
        }
        const warn = `Backup command exited 0, but artifact verification failed: ${verified.reason}`;
        this.host.showWarning(warn);
        return { status: 'failed', message: warn };
    }

    public async verifyBackup(params: { site: string; dbPath: string }): Promise<BackupVerificationResult> {
        const benchRoot = this.host.getBenchRoot();
        if (!benchRoot) {
            return { ok: false, reason: 'Open a Frappe bench workspace first.' };
        }
        return verifyBackupArtifactAsync(benchRoot, params.site, params.dbPath);
    }

    public async restoreBackup(params: {
        sourceSite: string;
        dbPath: string;
        targetSite: string;
        typedConfirmation: string;
        mode: 'restore' | 'clone';
    }): Promise<WorkflowResult> {
        const benchRoot = this.requireBenchRoot();
        if (!benchRoot) {
            return { status: 'invalid', message: 'Open a Frappe bench workspace first.' };
        }
        const sourceSite = params.sourceSite.trim();
        const targetSite = params.targetSite.trim();
        const verified = await verifyBackupArtifactAsync(benchRoot, sourceSite, params.dbPath);
        if (!verified.ok || !verified.canonicalPath) {
            const msg = `Backup verification failed: ${verified.reason ?? 'unknown error'}`;
            return { status: 'invalid', message: msg };
        }
        if (params.mode === 'clone') {
            const planCheck = validateClonePlan({
                sourceSite,
                targetSite,
                dbBackupPath: verified.canonicalPath,
            });
            if (!planCheck.ok) {
                return { status: 'invalid', message: planCheck.reason ?? 'Invalid clone plan.' };
            }
        } else {
            const targetCheck = validateSiteName(benchRoot, targetSite);
            if (!targetCheck.ok) {
                return { status: 'invalid', message: targetCheck.reason ?? 'Invalid target site.' };
            }
        }
        if (params.typedConfirmation !== targetSite) {
            const msg = `Type exact target site name "${targetSite}" to confirm ${params.mode}.`;
            return { status: 'invalid', message: msg, fieldErrors: { typedConfirmation: msg } };
        }

        const artifacts = listSiteBackupArtifacts(benchRoot, sourceSite);
        const matched = artifacts.find((a) => a.dbPath === verified.canonicalPath || a.dbPath === params.dbPath);
        const opTitle = params.mode === 'clone' ? 'Clone' : 'Restore';
        const label = `${opTitle} → ${targetSite}`;
        const { outcome } = await this.runFinite(
            label,
            params.mode,
            buildRestoreArgv({
                targetSite,
                dbBackupPath: verified.canonicalPath,
                publicFilesPath: matched?.publicFilesPath,
                privateFilesPath: matched?.privateFilesPath,
            }),
            {
                site: targetSite,
                summary: `Restore verified backup (${verified.sha256?.slice(0, 12)}…) into "${targetSite}"`,
            },
        );
        if (!outcome) {
            return { status: 'failed', message: `Unable to execute ${params.mode}.` };
        }
        this.host.notifyDashboardRefresh();
        return { status: mapOutcomeStatus(outcome), message: defaultOutcomeMessage(label, outcome) };
    }

    public async installApp(params: { site: string; app: string }): Promise<WorkflowResult> {
        const benchRoot = this.requireBenchRoot();
        if (!benchRoot) {
            return { status: 'invalid', message: 'Open a Frappe bench workspace first.' };
        }
        const site = params.site.trim();
        const app = params.app.trim();
        if (!site || !app) {
            return { status: 'invalid', message: 'Site and app are required.' };
        }
        const label = `Install ${app} on ${site}`;
        const { outcome } = await this.runFinite(label, 'install-app', buildInstallAppArgv(site, app), { site });
        if (!outcome) {
            return { status: 'failed', message: 'Unable to run install-app.' };
        }
        const status = mapOutcomeStatus(outcome);
        if (status === 'succeeded') {
            await this.host.refreshTreeView();
            this.host.notifySitesUpdated();
            this.host.notifyDashboardRefresh();
        }
        return { status, message: defaultOutcomeMessage(label, outcome) };
    }

    public async uninstallApp(params: { site: string; app: string }): Promise<WorkflowResult> {
        const benchRoot = this.requireBenchRoot();
        if (!benchRoot) {
            return { status: 'invalid', message: 'Open a Frappe bench workspace first.' };
        }
        const site = params.site.trim();
        const app = params.app.trim();
        if (!site || !app) {
            return { status: 'invalid', message: 'Site and app are required.' };
        }
        if (app === 'frappe') {
            return { status: 'invalid', message: 'The core "frappe" app cannot be uninstalled.' };
        }
        const label = `Uninstall ${app} from ${site}`;
        const { outcome } = await this.runFinite(label, 'uninstall-app', buildUninstallAppArgv(site, app), {
            site,
            summary: `Uninstall "${app}" from "${site}" (source repository is preserved)`,
        });
        if (!outcome) {
            return { status: 'failed', message: 'Unable to run uninstall-app.' };
        }
        const status = mapOutcomeStatus(outcome);
        if (status === 'succeeded') {
            await this.host.refreshTreeView();
            this.host.notifySitesUpdated();
            this.host.notifyDashboardRefresh();
        }
        return { status, message: defaultOutcomeMessage(label, outcome) };
    }

    public async getApp(params: { repoUrl: string; branch?: string }): Promise<WorkflowResult> {
        const benchRoot = this.requireBenchRoot();
        if (!benchRoot) {
            return { status: 'invalid', message: 'Open a Frappe bench workspace first.' };
        }
        const branch = params.branch?.trim() ?? '';
        const branchCheck = validateGitBranch(branch);
        if (!branchCheck.ok) {
            const msg = branchCheck.reason ?? 'Invalid branch name.';
            return { status: 'invalid', message: msg, fieldErrors: { branch: msg } };
        }
        const validated = validateGetAppArgs(params.repoUrl, branch);
        if (!validated.ok) {
            return { status: 'invalid', message: validated.reason, fieldErrors: { repoUrl: validated.reason } };
        }
        const safeUrl = sanitizeRemoteUrlForDisplay(params.repoUrl);
        const label = `Fetch App (${safeUrl})`;
        const { outcome } = await this.runFinite(label, 'get-app', validated.argv, {
            summary: `Fetch remote app from ${safeUrl}${branch ? ` (branch ${branch})` : ''}`,
        });
        if (!outcome) {
            return { status: 'failed', message: 'Unable to run get-app.' };
        }
        const status = mapOutcomeStatus(outcome);
        if (status === 'succeeded') {
            await this.host.refreshTreeView();
            this.host.notifySitesUpdated();
            this.host.notifyDashboardRefresh();
        }
        return { status, message: defaultOutcomeMessage(label, outcome) };
    }

    public async newApp(meta: NewAppWizardMetadata): Promise<WorkflowResult> {
        const benchRoot = this.requireBenchRoot();
        if (!benchRoot) {
            return { status: 'invalid', message: 'Open a Frappe bench workspace first.' };
        }
        const cleanName = meta.appName.trim();
        const nameCheck = validateNewAppName(benchRoot, cleanName);
        if (!nameCheck.ok || !nameCheck.canonicalAppPath) {
            const msg = nameCheck.reason ?? 'Invalid app name.';
            return { status: 'invalid', message: msg, fieldErrors: { appName: msg } };
        }
        const targetPath = nameCheck.canonicalAppPath;
        const defaultTitle = cleanName
            .split('_')
            .map((s) => (s ? s[0].toUpperCase() + s.slice(1) : ''))
            .join(' ');
        const normalized: NewAppWizardMetadata = {
            appName: cleanName,
            appTitle: meta.appTitle.trim() || defaultTitle,
            appDescription: meta.appDescription.trim() || `${meta.appTitle.trim() || defaultTitle} Frappe application`,
            publisher: meta.publisher.trim() || 'Frappe Developer',
            email: meta.email.trim() || 'developer@example.com',
            license: meta.license.trim() || 'MIT',
        };
        const activeSite = this.host.getActiveSite();
        const label = `New App (${normalized.appName})`;
        const { outcome } = await this.runFinite(label, 'new-app', buildNewAppArgv(normalized.appName), {
            summary: formatNewAppSummary(normalized, targetPath),
            followUpOnSuccess: () =>
                activeSite
                    ? {
                          label: `Install on ${activeSite}`,
                          action: { kind: DashboardActionKind.InstallApp, site: activeSite, app: normalized.appName },
                      }
                    : {
                          label: 'Reveal App Folder',
                          action: { kind: DashboardActionKind.RevealApp, app: normalized.appName },
                      },
        });
        if (!outcome) {
            return { status: 'failed', message: 'Unable to run new-app.' };
        }
        const status = mapOutcomeStatus(outcome);
        if (status !== 'succeeded') {
            return { status, message: defaultOutcomeMessage(label, outcome) };
        }
        const createdExists = fs.existsSync(targetPath);
        const gitInfo = createdExists ? await inspectRepoGitStatus(targetPath) : undefined;
        await this.host.refreshTreeView();
        this.host.notifySitesUpdated();
        this.host.notifyDashboardRefresh();
        if (!createdExists) {
            return {
                status: 'failed',
                message: `bench new-app exited 0, but "${targetPath}" was not found on disk.`,
            };
        }
        return {
            status: 'succeeded',
            message: `Created app "${normalized.appName}" (${gitInfo?.branch ? `git:${gitInfo.branch}` : 'verified on disk'}).`,
            data: { appName: normalized.appName, targetPath },
        };
    }

    public async runRecipe(params: {
        recipe: DashboardRecipeKind;
        site?: string;
        app?: string;
    }): Promise<WorkflowResult> {
        const benchRoot = this.requireBenchRoot();
        if (!benchRoot) {
            return { status: 'invalid', message: 'Open a Frappe bench workspace first.' };
        }
        if (params.recipe === 'build') {
            const targetApp = params.app && params.app !== 'All Apps' ? params.app.trim() : undefined;
            const label = `Build (${targetApp ?? 'All Apps'})`;
            const { outcome } = await this.runFinite(
                label,
                'build',
                buildMaintenanceRecipeArgv({ kind: 'build', app: targetApp }),
            );
            if (!outcome) {
                return { status: 'failed', message: 'Unable to run build.' };
            }
            return { status: mapOutcomeStatus(outcome), message: defaultOutcomeMessage(label, outcome) };
        }

        const site = (params.site ?? this.host.getActiveSite())?.trim();
        if (!site) {
            const msg = 'Select an active Frappe site first.';
            this.host.showWarning(msg);
            return { status: 'invalid', message: msg };
        }
        const labelMap: Record<Exclude<DashboardRecipeKind, 'build'>, string> = {
            'clear-cache': `Clear Cache (${site})`,
            'clear-website-cache': `Clear Website Cache (${site})`,
            migrate: `Migrate (${site})`,
        };
        const label = labelMap[params.recipe];
        const { outcome } = await this.runFinite(
            label,
            params.recipe,
            buildMaintenanceRecipeArgv({ kind: params.recipe, site }),
            { site },
        );
        if (!outcome) {
            return { status: 'failed', message: `Unable to run ${params.recipe}.` };
        }
        return { status: mapOutcomeStatus(outcome), message: defaultOutcomeMessage(label, outcome) };
    }

    public async reloadDoc(params: {
        site: string;
        app: string;
        module: string;
        doctype: string;
    }): Promise<WorkflowResult> {
        const benchRoot = this.requireBenchRoot();
        if (!benchRoot) {
            return { status: 'invalid', message: 'Open a Frappe bench workspace first.' };
        }
        const site = params.site.trim();
        const app = params.app.trim();
        const mod = params.module.trim();
        const doctype = params.doctype.trim();
        const fieldErrors: Record<string, string> = {};
        if (!app) {
            fieldErrors.app = 'App name is required.';
        }
        if (!mod) {
            fieldErrors.module = 'Module slug is required.';
        }
        if (!doctype) {
            fieldErrors.doctype = 'DocType slug is required.';
        }
        if (Object.keys(fieldErrors).length > 0) {
            return { status: 'invalid', message: 'Fill in app, module, and DocType slug.', fieldErrors };
        }
        if (!site) {
            return { status: 'invalid', message: 'Select an active Frappe site first.' };
        }
        const label = `Reload Doc (${app}/${mod}/${doctype})`;
        const { outcome } = await this.runFinite(
            label,
            'reload-doc',
            buildMaintenanceRecipeArgv({
                kind: 'reload-doc',
                site,
                app,
                module: mod,
                doctype,
            }),
            { site },
        );
        if (!outcome) {
            return { status: 'failed', message: 'Unable to run reload-doc.' };
        }
        return { status: mapOutcomeStatus(outcome), message: defaultOutcomeMessage(label, outcome) };
    }

    public previewExportFixtures(app?: string): DashboardFixturesPreview {
        const benchRoot = this.host.getBenchRoot();
        if (!benchRoot || !app || app === 'All Apps') {
            return {
                hasFixturesDeclaration: true,
                summary: 'Exports configured fixtures from hooks.py into app fixtures/*.json',
            };
        }
        const hooksPath = path.join(benchRoot, 'apps', app, app, 'hooks.py');
        const fixturesDir = path.join(benchRoot, 'apps', app, app, 'fixtures');
        try {
            const hooksText = fs.existsSync(hooksPath) ? fs.readFileSync(hooksPath, 'utf8') : '';
            const hasFixtures = /^\s*fixtures\s*=/m.test(hooksText);
            const existingFiles = fs.existsSync(fixturesDir)
                ? fs
                      .readdirSync(fixturesDir)
                      .filter((f) => f.endsWith('.json'))
                      .slice(0, 8)
                : [];
            return {
                hasFixturesDeclaration: hasFixtures,
                summary: hasFixtures
                    ? `Target: ${fixturesDir} (existing: ${existingFiles.length > 0 ? existingFiles.join(', ') : 'none yet'})`
                    : `Warning: no top-level fixtures = [...] declaration detected in ${hooksPath}. Target: ${fixturesDir}`,
            };
        } catch {
            return {
                hasFixturesDeclaration: false,
                summary: `Target fixtures directory: ${fixturesDir}`,
            };
        }
    }

    public async exportFixtures(params: { site: string; app?: string }): Promise<WorkflowResult> {
        const benchRoot = this.requireBenchRoot();
        if (!benchRoot) {
            return { status: 'invalid', message: 'Open a Frappe bench workspace first.' };
        }
        const site = params.site.trim();
        if (!site) {
            return { status: 'invalid', message: 'Select an active Frappe site first.' };
        }
        const targetApp = params.app && params.app !== 'All Apps' ? params.app.trim() : undefined;
        const preview = this.previewExportFixtures(targetApp);
        const label = `Export Fixtures (${site}${targetApp ? ` · ${targetApp}` : ''})`;
        const { outcome } = await this.runFinite(
            label,
            'export-fixtures',
            buildMaintenanceRecipeArgv({ kind: 'export-fixtures', site, app: targetApp }),
            { site, summary: preview.summary },
        );
        if (!outcome) {
            return { status: 'failed', message: 'Unable to run export-fixtures.' };
        }
        return { status: mapOutcomeStatus(outcome), message: defaultOutcomeMessage(label, outcome) };
    }

    public async startServer(): Promise<WorkflowResult> {
        const benchRoot = this.requireBenchRoot();
        if (!benchRoot) {
            return { status: 'invalid', message: 'Open a Frappe bench workspace first.' };
        }
        const benchExe = (await this.host.resolveBenchExecutable(benchRoot)) ?? 'bench';
        const activityId = this.activity.start('Start Bench Dev Server');
        this.emitActivity();

        const startRes = await this.gateway.startProcessGroup(
            {
                hostId: this.host.hostId,
                benchRoot,
                operation: 'start',
                executable: benchExe,
                argv: ['start'],
            },
            {
                onOutput: (chunk) => this.host.logOutput(`[bench start] ${chunk.trimEnd()}`),
                onExit: () => this.host.notifyDashboardRefresh(),
            },
        );
        if (startRes.status !== 'running' || !startRes.groupId) {
            const msg = startRes.reason ?? 'Could not start Bench dev server.';
            this.activity.finish(activityId, startRes.status === 'busy' ? 'busy' : 'failed', msg);
            this.emitActivity();
            this.host.showWarning(msg);
            return { status: startRes.status === 'busy' ? 'busy' : 'failed', message: msg };
        }

        const groupId = startRes.groupId;
        const webserverPort = readBenchWebserverPort(benchRoot, 8000);
        const deadline = Date.now() + 3000;
        let probeOutcome: 'ready' | 'exited' | 'pending' = 'pending';
        while (Date.now() < deadline) {
            if (!this.gateway.isProcessGroupAlive(groupId)) {
                probeOutcome = 'exited';
                break;
            }
            const listening = await this.host.probePort(webserverPort, 400);
            if (!this.gateway.isProcessGroupAlive(groupId)) {
                probeOutcome = 'exited';
                break;
            }
            if (listening) {
                probeOutcome = 'ready';
                break;
            }
            await new Promise((r) => setTimeout(r, 300));
        }

        this.host.notifyDashboardRefresh();
        if (probeOutcome === 'exited') {
            const msg =
                'Bench dev server exited immediately after launch. Check the Frappe Output channel for details.';
            this.activity.finish(activityId, 'failed', msg);
            this.emitActivity();
            this.host.showError(msg);
            return { status: 'failed', message: msg };
        }
        const msg =
            probeOutcome === 'ready'
                ? `Bench dev server started and listening on port ${webserverPort} (PID ${startRes.pid ?? 'unknown'}).`
                : `Bench dev server process launched (PID ${startRes.pid ?? 'unknown'}); port ${webserverPort} is still initializing.`;
        this.activity.finish(activityId, 'succeeded', msg);
        this.emitActivity();
        this.host.showInfo(msg);
        return { status: 'succeeded', message: msg };
    }

    public async stopServer(): Promise<WorkflowResult> {
        const benchRoot = this.requireBenchRoot();
        if (!benchRoot) {
            return { status: 'invalid', message: 'Open a Frappe bench workspace first.' };
        }
        const serverRunning = this.gateway
            .listManagedProcessGroups()
            .filter((g) => g.benchRoot === benchRoot && g.operation !== 'watch');
        if (serverRunning.length === 0) {
            return { status: 'succeeded', message: 'No extension-owned Bench dev server is running.' };
        }
        const activityId = this.activity.start('Stop Bench Dev Server');
        this.emitActivity();
        for (const group of serverRunning) {
            const stopRes = await this.gateway.stopProcessGroup(group.id);
            if (stopRes.status !== 'stopped') {
                const msg = stopRes.reason ?? 'Could not confirm process exit.';
                this.activity.finish(activityId, 'failed', msg);
                this.emitActivity();
                this.host.showWarning(msg);
                return { status: 'failed', message: msg };
            }
        }
        this.host.notifyDashboardRefresh();
        const msg = 'Extension-owned Bench process group stopped.';
        this.activity.finish(activityId, 'succeeded', msg);
        this.emitActivity();
        this.host.showInfo(msg);
        return { status: 'succeeded', message: msg };
    }

    public async restartServer(): Promise<WorkflowResult> {
        const stopped = await this.stopServer();
        if (stopped.status !== 'succeeded') {
            return stopped;
        }
        return this.startServer();
    }

    public async startWatch(): Promise<WorkflowResult> {
        const benchRoot = this.requireBenchRoot();
        if (!benchRoot) {
            return { status: 'invalid', message: 'Open a Frappe bench workspace first.' };
        }
        const benchExe = (await this.host.resolveBenchExecutable(benchRoot)) ?? 'bench';
        const activityId = this.activity.start('Start Asset Watcher');
        this.emitActivity();
        const startRes = await this.gateway.startProcessGroup(
            {
                hostId: this.host.hostId,
                benchRoot,
                operation: 'watch',
                executable: benchExe,
                argv: buildMaintenanceRecipeArgv({ kind: 'watch' }),
            },
            {
                onOutput: (chunk) => this.host.logOutput(`[bench watch] ${chunk.trimEnd()}`),
                onExit: () => this.host.notifyDashboardRefresh(),
            },
        );
        this.host.notifyDashboardRefresh();
        if (startRes.status === 'running') {
            const msg = 'Bench asset watcher started.';
            this.activity.finish(activityId, 'succeeded', msg);
            this.emitActivity();
            this.host.showInfo(msg);
            return { status: 'succeeded', message: msg };
        }
        const msg = startRes.reason ?? 'Could not start asset watcher.';
        this.activity.finish(activityId, startRes.status === 'busy' ? 'busy' : 'failed', msg);
        this.emitActivity();
        this.host.showWarning(msg);
        return { status: startRes.status === 'busy' ? 'busy' : 'failed', message: msg };
    }

    public async stopProcess(groupId: string): Promise<WorkflowResult> {
        const activityId = this.activity.start(`Stop process (${groupId})`);
        this.emitActivity();
        const res = await this.gateway.stopProcessGroup(groupId);
        this.host.notifyDashboardRefresh();
        if (res.status !== 'stopped') {
            const msg = res.reason ?? 'Unable to stop process group.';
            this.activity.finish(activityId, 'failed', msg);
            this.emitActivity();
            this.host.showWarning(msg);
            return { status: 'failed', message: msg };
        }
        const msg = `Stopped process group ${groupId}.`;
        this.activity.finish(activityId, 'succeeded', msg);
        this.emitActivity();
        return { status: 'succeeded', message: msg };
    }

    public viewProcessOutput(groupId: string): void {
        const buf = this.gateway.getProcessGroupOutput(groupId);
        this.host.showOutputChannel();
        if (buf && buf.output) {
            this.host.logOutput(
                `[Process ${groupId} output${buf.omittedBytes > 0 ? ` (${buf.omittedBytes} bytes trimmed)` : ''}]\n${buf.output}`,
            );
        } else {
            this.host.logOutput(`[Process ${groupId}] No buffered output yet.`);
        }
    }

    public async openConsole(params: { site: string; consoleKind: 'python' | 'db' }): Promise<WorkflowResult> {
        const benchRoot = this.requireBenchRoot();
        const site = params.site.trim();
        if (!benchRoot || !site) {
            const msg = 'Select an active Frappe site first.';
            this.host.showWarning(msg);
            return { status: 'invalid', message: msg };
        }
        if (!this.host.isWorkspaceTrusted()) {
            const msg = 'Interactive console is disabled in untrusted workspaces.';
            this.host.showWarning(msg);
            return { status: 'invalid', message: msg };
        }
        const modes = inspectSiteEffectiveModes(benchRoot, site);
        const benchExe = (await this.host.resolveBenchExecutable(benchRoot)) ?? 'bench';
        const argv =
            params.consoleKind === 'python'
                ? buildConsoleArgv({ kind: 'python', site })
                : buildConsoleArgv({ kind: 'db', site, dbType: modes.dbType });
        this.host.launchTerminal(`Frappe Console: ${site}`, benchRoot, benchExe, argv);
        const activityId = this.activity.start(`Open ${params.consoleKind === 'python' ? 'Python' : 'DB'} Console`, {
            site,
        });
        this.activity.finish(activityId, 'succeeded', `Opened console terminal for ${site}`);
        this.emitActivity();
        return { status: 'succeeded', message: `Opened console terminal for ${site}.` };
    }
}

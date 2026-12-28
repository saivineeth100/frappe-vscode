import type { DashboardAction, DashboardDbType, DashboardTabId } from './protocol';

/**
 * Shared projection DTO for the Frappe Bench Dashboard webview.
 *
 * Contains ONLY allowlisted, non-secret operational observations.
 * Never carries `site_config.json` secrets, tokens, or full workspace catalogs.
 */

export interface DashboardObservedMode {
    readonly value: boolean | undefined;
    readonly provenance: string;
}

export interface DashboardBackupRow {
    readonly timestamp: string;
    readonly dbPath: string;
    readonly dbSizeBytes: number;
    readonly hasFiles: boolean;
}

export interface DashboardSiteRow {
    readonly name: string;
    readonly isActive: boolean;
    readonly isCliDefault: boolean;
    readonly dbType?: string;
    readonly hostName?: string;
    readonly developerMode: DashboardObservedMode;
    readonly maintenanceMode: DashboardObservedMode;
    readonly pauseScheduler: DashboardObservedMode;
    readonly hostMappingLine: string;
    readonly hostMappingCommand: string;
    readonly backups: readonly DashboardBackupRow[];
    readonly backupDiskSpaceOk: boolean;
    readonly backupDiskSpaceWarning?: string;
}

export interface DashboardProcessRow {
    readonly id: string;
    readonly operation: string;
    readonly status: string;
    readonly pid?: number;
    readonly owned?: boolean;
}

export interface DashboardAppRow {
    readonly name: string;
    readonly version?: string;
    readonly installedOnSite?: boolean | 'unknown';
    readonly gitBranch?: string;
    readonly gitDirty?: boolean | 'unknown';
    readonly editorDisabledWorkspace?: boolean;
    readonly editorDisabledSite?: boolean;
}

export interface DashboardHealthRow {
    readonly id: string;
    readonly label: string;
    readonly status: string;
    readonly detail: string;
    readonly repairHint?: string;
}

export interface DashboardFixturesPreview {
    readonly hasFixturesDeclaration: boolean;
    readonly summary: string;
}

export type DashboardActivityStatus = 'running' | 'succeeded' | 'failed' | 'cancelled' | 'busy';

export interface DashboardActivityFollowUp {
    readonly label: string;
    readonly action: DashboardAction;
}

export interface DashboardActivityEntry {
    readonly id: string;
    readonly label: string;
    readonly site?: string;
    readonly status: DashboardActivityStatus;
    readonly startedAt: number;
    readonly durationMs?: number;
    readonly detail?: string;
    readonly followUp?: DashboardActivityFollowUp;
}

export type DashboardCommandOrigin = 'bench_cli' | 'installed' | 'custom';

export interface DashboardCommandParamPreview {
    readonly label: string;
    readonly required: boolean;
    readonly kind: string;
}

export interface DashboardCommandParamDetail {
    readonly name: string;
    readonly kind: string;
    readonly flags: string;
    readonly typeLabel: string;
    readonly required: boolean;
    readonly defaultValue?: string;
    readonly help?: string;
    readonly envvar?: string;
    readonly isFlag?: boolean;
    readonly multiple?: boolean;
    readonly count?: boolean;
}

export interface DashboardCommandRow {
    readonly id: string;
    readonly name: string;
    readonly commandPath: string;
    readonly app: string;
    readonly origin: DashboardCommandOrigin;
    readonly kind: 'command' | 'group';
    readonly isExported: boolean;
    readonly usesSiteContext: boolean;
    readonly help?: string;
    readonly filePath?: string;
    readonly line?: number;
    readonly hasLocalFile: boolean;
    readonly requiredCount: number;
    readonly paramCount: number;
    readonly paramsPreview: readonly DashboardCommandParamPreview[];
    readonly paramsDetail?: readonly DashboardCommandParamDetail[];
    readonly usage?: string;
}

export interface BenchDashboardState {
    readonly viewState: 'loading' | 'ready' | 'partial' | 'empty' | 'unavailable';
    readonly generation: number;
    readonly refreshing?: boolean;
    readonly lastUpdatedAt?: string;
    readonly benchRoot?: string;
    readonly activeSite?: string;
    readonly cliDefaultSite?: string;
    readonly availableSites: readonly string[];
    readonly defaultDbType?: DashboardDbType;
    readonly developerMode?: boolean;
    readonly maintenanceMode?: boolean;
    readonly externalServerDetected?: boolean;
    readonly webserverPort?: number;
    readonly watcherRunning?: boolean;
    readonly sites?: readonly DashboardSiteRow[];
    readonly processes: readonly DashboardProcessRow[];
    readonly apps: readonly DashboardAppRow[];
    readonly commands?: readonly DashboardCommandRow[];
    readonly healthChecks: readonly DashboardHealthRow[];
    readonly extraPathsAvailable?: boolean;
    readonly fixturesPreviews?: Readonly<Record<string, DashboardFixturesPreview>>;
    readonly activity?: readonly DashboardActivityEntry[];
    readonly initialTab?: DashboardTabId;
    readonly initialSite?: string;
    readonly statusMessage?: string;
}

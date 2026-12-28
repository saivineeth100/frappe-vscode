import {
    DashboardDb,
    DashboardTab,
    type DashboardAction,
    type DashboardDbType,
    type DashboardTabId,
    type FormResultPayload,
    type ValidateFieldName,
    type ValidateResultPayload,
} from '../../src/views/bench_dashboard/protocol';
import type { BenchDashboardState, DashboardActivityEntry } from '../../src/views/bench_dashboard/state';

export interface NewSiteDraft {
    siteName: string;
    dbType: DashboardDbType;
    installApps: string[];
    makeActive: boolean;
}

export interface NewAppDraft {
    appName: string;
    appTitle: string;
    appTitleTouched: boolean;
    appDescription: string;
    publisher: string;
    email: string;
    license: string;
}

export interface GetAppDraft {
    repoUrl: string;
    branch: string;
}

export interface ReloadDocDraft {
    app: string;
    module: string;
    doctype: string;
}

export interface PersistedDashboardUiState {
    activeTab: DashboardTabId;
    selectedSite?: string;
    appFilter: string;
    commandFilter: string;
    commandOriginFilter: 'all' | 'bench_cli' | 'installed' | 'custom';
    commandAppFilter: string;
    commandExportedOnly: boolean;
    selectedCommandId?: string;
    showNewSiteForm: boolean;
    showNewAppForm: boolean;
    showGetAppForm: boolean;
    backupWithFiles: boolean;
    buildApp: string;
    exportFixturesApp: string;
    activityExpanded: boolean;
    newSiteDraft: NewSiteDraft;
    newAppDraft: NewAppDraft;
    getAppDraft: GetAppDraft;
    reloadDocDraft: ReloadDocDraft;
}

export function createDefaultUiState(
    initialTab: DashboardTabId = DashboardTab.Overview,
    initialSite?: string,
    defaultDbType: DashboardDbType = DashboardDb.Mariadb,
): PersistedDashboardUiState {
    return {
        activeTab: initialTab,
        selectedSite: initialSite,
        appFilter: '',
        commandFilter: '',
        commandOriginFilter: 'all',
        commandAppFilter: 'all',
        commandExportedOnly: false,
        showNewSiteForm: false,
        showNewAppForm: false,
        showGetAppForm: false,
        backupWithFiles: false,
        buildApp: 'All Apps',
        exportFixturesApp: 'All Apps',
        activityExpanded: false,
        newSiteDraft: {
            siteName: '',
            dbType: defaultDbType,
            installApps: [],
            makeActive: true,
        },
        newAppDraft: {
            appName: '',
            appTitle: '',
            appTitleTouched: false,
            appDescription: '',
            publisher: 'Frappe Developer',
            email: 'developer@example.com',
            license: 'MIT',
        },
        getAppDraft: {
            repoUrl: '',
            branch: '',
        },
        reloadDocDraft: {
            app: '',
            module: 'core',
            doctype: '',
        },
    };
}

export interface VsCodeWebviewApi {
    postMessage(message: unknown): void;
    getState(): PersistedDashboardUiState | undefined;
    setState(state: PersistedDashboardUiState): void;
}

export type HostToWebviewMessage =
    | { readonly type: 'projection'; readonly generation: number; readonly payload: BenchDashboardState }
    | { readonly type: 'formResult'; readonly generation: number; readonly payload: FormResultPayload }
    | { readonly type: 'validateResult'; readonly generation: number; readonly payload: ValidateResultPayload }
    | { readonly type: 'activity'; readonly generation: number; readonly payload: readonly DashboardActivityEntry[] }
    | {
          readonly type: 'navigate';
          readonly generation: number;
          readonly payload: {
              readonly tab: DashboardTabId;
              readonly site?: string;
              readonly commandId?: string;
          };
      };

export type ActionDispatcher = (action: DashboardAction, requestId?: string) => void;
export type FieldValidator = (field: ValidateFieldName, value: string) => void;

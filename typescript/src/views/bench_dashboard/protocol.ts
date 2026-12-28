/**
 * Closed, typed message protocol shared by the Bench Dashboard extension host
 * and the React webview bundle.
 *
 * All action kinds, tab IDs, recipes, DB backends, and validation fields are
 * defined once here via `as const` enum objects so adding or updating an action
 * is checked exhaustively across host, webview, and tests from a single source
 * of truth (compatible with Node 22 native type-stripping and Webpack).
 *
 * Host boundary MUST parse every untrusted incoming payload through
 * `parseDashboardAction` or `parseValidateRequest` before touching workflows.
 * Domain-level validation (site names, paths, app identifiers, confirmation)
 * is still enforced independently inside `BenchWorkflows`.
 */

export const MAX_SHORT_TEXT_LENGTH = 256;
export const MAX_URL_LENGTH = 2048;
export const MAX_PATH_LENGTH = 1024;
export const MAX_INSTALL_APPS = 32;

export const DashboardTab = {
    Overview: 'overview',
    Sites: 'sites',
    Apps: 'apps',
    Processes: 'processes',
    Maintenance: 'maintenance',
    Commands: 'commands',
    Health: 'health',
} as const;
export type DashboardTabId = (typeof DashboardTab)[keyof typeof DashboardTab];

export const DashboardDb = {
    Mariadb: 'mariadb',
    Postgres: 'postgres',
    Sqlite: 'sqlite',
} as const;
export type DashboardDbType = (typeof DashboardDb)[keyof typeof DashboardDb];

export const DashboardRecipe = {
    ClearCache: 'clear-cache',
    ClearWebsiteCache: 'clear-website-cache',
    Build: 'build',
    Migrate: 'migrate',
} as const;
export type DashboardRecipeKind = (typeof DashboardRecipe)[keyof typeof DashboardRecipe];

export const DashboardActionKind = {
    Refresh: 'refresh',
    CopyText: 'copyText',
    SwitchSite: 'switchSite',
    SetCliDefault: 'setCliDefault',
    CreateSite: 'createSite',
    DropSite: 'dropSite',
    SetSiteMode: 'setSiteMode',
    SetSchedulerPaused: 'setSchedulerPaused',
    BackupSite: 'backupSite',
    VerifyBackup: 'verifyBackup',
    RestoreBackup: 'restoreBackup',
    RevealBackup: 'revealBackup',
    InstallApp: 'installApp',
    UninstallApp: 'uninstallApp',
    GetApp: 'getApp',
    NewApp: 'newApp',
    RevealApp: 'revealApp',
    ToggleAppLsp: 'toggleAppLsp',
    StartServer: 'startServer',
    StopServer: 'stopServer',
    RestartServer: 'restartServer',
    StartWatch: 'startWatch',
    StopProcess: 'stopProcess',
    ViewProcessOutput: 'viewProcessOutput',
    RunRecipe: 'runRecipe',
    ReloadDoc: 'reloadDoc',
    ExportFixtures: 'exportFixtures',
    OpenConsole: 'openConsole',
    OpenDesk: 'openDesk',
    OpenLogs: 'openLogs',
    ShowOutput: 'showOutput',
    CopyExtraPaths: 'copyExtraPaths',
    RunBenchCommand: 'runBenchCommand',
    OpenCommandSource: 'openCommandSource',
} as const;
export type DashboardActionKind = (typeof DashboardActionKind)[keyof typeof DashboardActionKind];

export const ValidateField = {
    NewSiteName: 'newSiteName',
    NewAppName: 'newAppName',
    GetAppUrl: 'getAppUrl',
    GetAppBranch: 'getAppBranch',
} as const;
export type ValidateFieldName = (typeof ValidateField)[keyof typeof ValidateField];

export type DashboardAction =
    | { readonly kind: typeof DashboardActionKind.Refresh }
    | { readonly kind: typeof DashboardActionKind.CopyText; readonly text: string; readonly label?: string }
    | { readonly kind: typeof DashboardActionKind.SwitchSite; readonly site: string }
    | { readonly kind: typeof DashboardActionKind.SetCliDefault; readonly site: string }
    | {
          readonly kind: typeof DashboardActionKind.CreateSite;
          readonly siteName: string;
          readonly dbType: DashboardDbType;
          readonly installApps: readonly string[];
          readonly makeActive: boolean;
      }
    | {
          readonly kind: typeof DashboardActionKind.DropSite;
          readonly site: string;
          readonly typedConfirmation: string;
      }
    | {
          readonly kind: typeof DashboardActionKind.SetSiteMode;
          readonly site: string;
          readonly key: 'developer_mode' | 'maintenance_mode';
          readonly enabled: boolean;
      }
    | { readonly kind: typeof DashboardActionKind.SetSchedulerPaused; readonly site: string; readonly paused: boolean }
    | { readonly kind: typeof DashboardActionKind.BackupSite; readonly site: string; readonly withFiles: boolean }
    | { readonly kind: typeof DashboardActionKind.VerifyBackup; readonly site: string; readonly dbPath: string }
    | {
          readonly kind: typeof DashboardActionKind.RestoreBackup;
          readonly sourceSite: string;
          readonly dbPath: string;
          readonly targetSite: string;
          readonly typedConfirmation: string;
          readonly mode: 'restore' | 'clone';
      }
    | { readonly kind: typeof DashboardActionKind.RevealBackup; readonly site: string; readonly dbPath: string }
    | { readonly kind: typeof DashboardActionKind.InstallApp; readonly site: string; readonly app: string }
    | { readonly kind: typeof DashboardActionKind.UninstallApp; readonly site: string; readonly app: string }
    | { readonly kind: typeof DashboardActionKind.GetApp; readonly repoUrl: string; readonly branch?: string }
    | {
          readonly kind: typeof DashboardActionKind.NewApp;
          readonly appName: string;
          readonly appTitle: string;
          readonly appDescription: string;
          readonly publisher: string;
          readonly email: string;
          readonly license: string;
      }
    | { readonly kind: typeof DashboardActionKind.RevealApp; readonly app: string }
    | {
          readonly kind: typeof DashboardActionKind.ToggleAppLsp;
          readonly app: string;
          readonly scope: 'workspace' | 'site';
          readonly site?: string;
          readonly enabled: boolean;
      }
    | { readonly kind: typeof DashboardActionKind.StartServer }
    | { readonly kind: typeof DashboardActionKind.StopServer }
    | { readonly kind: typeof DashboardActionKind.RestartServer }
    | { readonly kind: typeof DashboardActionKind.StartWatch }
    | { readonly kind: typeof DashboardActionKind.StopProcess; readonly groupId: string }
    | { readonly kind: typeof DashboardActionKind.ViewProcessOutput; readonly groupId: string }
    | {
          readonly kind: typeof DashboardActionKind.RunRecipe;
          readonly recipe: DashboardRecipeKind;
          readonly site?: string;
          readonly app?: string;
      }
    | {
          readonly kind: typeof DashboardActionKind.ReloadDoc;
          readonly site: string;
          readonly app: string;
          readonly module: string;
          readonly doctype: string;
      }
    | { readonly kind: typeof DashboardActionKind.ExportFixtures; readonly site: string; readonly app?: string }
    | {
          readonly kind: typeof DashboardActionKind.OpenConsole;
          readonly site: string;
          readonly consoleKind: 'python' | 'db';
      }
    | { readonly kind: typeof DashboardActionKind.OpenDesk; readonly site?: string }
    | { readonly kind: typeof DashboardActionKind.OpenLogs }
    | { readonly kind: typeof DashboardActionKind.ShowOutput }
    | { readonly kind: typeof DashboardActionKind.CopyExtraPaths }
    | { readonly kind: typeof DashboardActionKind.RunBenchCommand; readonly commandId: string }
    | { readonly kind: typeof DashboardActionKind.OpenCommandSource; readonly commandId: string };

/**
 * Exhaustive mapping from each action kind to its owning dashboard tab scope
 * for routing inline `formResult` feedback. Adding a new `DashboardActionKind`
 * triggers a compile-time error here until its tab ownership is classified.
 */
export function getActionTabScope(kind: DashboardActionKind): DashboardTabId | undefined {
    switch (kind) {
        case DashboardActionKind.CreateSite:
        case DashboardActionKind.DropSite:
        case DashboardActionKind.SetSiteMode:
        case DashboardActionKind.SetSchedulerPaused:
        case DashboardActionKind.SetCliDefault:
        case DashboardActionKind.BackupSite:
        case DashboardActionKind.VerifyBackup:
        case DashboardActionKind.RestoreBackup:
        case DashboardActionKind.RevealBackup:
        case DashboardActionKind.SwitchSite:
            return DashboardTab.Sites;

        case DashboardActionKind.InstallApp:
        case DashboardActionKind.UninstallApp:
        case DashboardActionKind.GetApp:
        case DashboardActionKind.NewApp:
        case DashboardActionKind.RevealApp:
        case DashboardActionKind.ToggleAppLsp:
            return DashboardTab.Apps;

        case DashboardActionKind.StartServer:
        case DashboardActionKind.StopServer:
        case DashboardActionKind.RestartServer:
        case DashboardActionKind.StartWatch:
        case DashboardActionKind.StopProcess:
        case DashboardActionKind.ViewProcessOutput:
            return DashboardTab.Processes;

        case DashboardActionKind.RunRecipe:
        case DashboardActionKind.ReloadDoc:
        case DashboardActionKind.ExportFixtures:
            return DashboardTab.Maintenance;

        case DashboardActionKind.CopyExtraPaths:
            return DashboardTab.Health;

        case DashboardActionKind.RunBenchCommand:
        case DashboardActionKind.OpenCommandSource:
            return DashboardTab.Commands;

        case DashboardActionKind.Refresh:
        case DashboardActionKind.CopyText:
        case DashboardActionKind.OpenConsole:
        case DashboardActionKind.OpenDesk:
        case DashboardActionKind.OpenLogs:
        case DashboardActionKind.ShowOutput:
            return undefined;
    }
}

/**
 * Read-only / UI-only actions that do not mutate bench state and therefore do
 * not need an automatic full state refresh after handling.
 */
export const NO_REFRESH_ACTION_KINDS: ReadonlySet<DashboardActionKind> = new Set<DashboardActionKind>([
    DashboardActionKind.CopyText,
    DashboardActionKind.VerifyBackup,
    DashboardActionKind.RevealBackup,
    DashboardActionKind.RevealApp,
    DashboardActionKind.ViewProcessOutput,
    DashboardActionKind.OpenLogs,
    DashboardActionKind.ShowOutput,
    DashboardActionKind.CopyExtraPaths,
    DashboardActionKind.RunBenchCommand,
    DashboardActionKind.OpenCommandSource,
]);

export interface ValidateRequestPayload {
    readonly requestId: string;
    readonly field: ValidateFieldName;
    readonly value: string;
}

export interface ValidateResultPayload {
    readonly requestId: string;
    readonly field: ValidateFieldName;
    readonly ok: boolean;
    readonly message?: string;
}

export interface FormResultPayload {
    readonly actionKind: DashboardActionKind;
    readonly requestId?: string;
    readonly status: 'succeeded' | 'failed' | 'cancelled' | 'busy' | 'invalid';
    readonly message: string;
    readonly fieldErrors?: Readonly<Record<string, string>>;
    readonly data?: Readonly<Record<string, string>>;
}

export interface ParseResult<T> {
    readonly ok: boolean;
    readonly value?: T;
    readonly reason?: string;
}

function isPlainRecord(raw: unknown): raw is Record<string, unknown> {
    return typeof raw === 'object' && raw !== null && !Array.isArray(raw);
}

function hasOnlyKeys(obj: Record<string, unknown>, allowed: readonly string[]): boolean {
    const allowedSet = new Set(allowed);
    for (const k of Object.keys(obj)) {
        if (!allowedSet.has(k)) {
            return false;
        }
    }
    return true;
}

function readString(
    obj: Record<string, unknown>,
    key: string,
    maxLen: number,
    options?: { allowEmpty?: boolean },
): string | undefined {
    const val = obj[key];
    if (typeof val !== 'string' || val.length > maxLen) {
        return undefined;
    }
    if (!options?.allowEmpty && val.trim().length === 0) {
        return undefined;
    }
    return val;
}

function readOptionalString(obj: Record<string, unknown>, key: string, maxLen: number): string | undefined | null {
    const val = obj[key];
    if (val === undefined) {
        return undefined;
    }
    if (typeof val !== 'string' || val.length > maxLen) {
        return null;
    }
    return val;
}

function readBoolean(obj: Record<string, unknown>, key: string): boolean | undefined {
    const val = obj[key];
    return typeof val === 'boolean' ? val : undefined;
}

function ok<T>(value: T): ParseResult<T> {
    return { ok: true, value };
}

function fail<T>(reason: string): ParseResult<T> {
    return { ok: false, reason };
}

const DB_TYPES = new Set<DashboardDbType>(Object.values(DashboardDb));
const RECIPES = new Set<DashboardRecipeKind>(Object.values(DashboardRecipe));
const VALIDATE_FIELDS = new Set<ValidateFieldName>(Object.values(ValidateField));

export function parseDashboardAction(raw: unknown): ParseResult<DashboardAction> {
    if (!isPlainRecord(raw) || typeof raw.kind !== 'string') {
        return fail('Dashboard action must be an object with a string kind.');
    }

    switch (raw.kind) {
        case DashboardActionKind.Refresh:
        case DashboardActionKind.StartServer:
        case DashboardActionKind.StopServer:
        case DashboardActionKind.RestartServer:
        case DashboardActionKind.StartWatch:
        case DashboardActionKind.OpenLogs:
        case DashboardActionKind.ShowOutput:
        case DashboardActionKind.CopyExtraPaths: {
            if (!hasOnlyKeys(raw, ['kind'])) {
                return fail(`Unexpected keys for action "${raw.kind}".`);
            }
            return ok({ kind: raw.kind });
        }

        case DashboardActionKind.CopyText: {
            if (!hasOnlyKeys(raw, ['kind', 'text', 'label'])) {
                return fail('Unexpected keys for copyText.');
            }
            const text = readString(raw, 'text', MAX_URL_LENGTH);
            const label = readOptionalString(raw, 'label', MAX_SHORT_TEXT_LENGTH);
            if (!text || label === null) {
                return fail('Invalid copyText payload.');
            }
            return ok({ kind: DashboardActionKind.CopyText, text, ...(label !== undefined ? { label } : {}) });
        }

        case DashboardActionKind.SwitchSite:
        case DashboardActionKind.SetCliDefault: {
            if (!hasOnlyKeys(raw, ['kind', 'site'])) {
                return fail(`Unexpected keys for ${raw.kind}.`);
            }
            const site = readString(raw, 'site', MAX_SHORT_TEXT_LENGTH);
            if (!site) {
                return fail(`Invalid site for ${raw.kind}.`);
            }
            return ok({ kind: raw.kind, site });
        }

        case DashboardActionKind.CreateSite: {
            if (!hasOnlyKeys(raw, ['kind', 'siteName', 'dbType', 'installApps', 'makeActive'])) {
                return fail('Unexpected keys for createSite.');
            }
            const siteName = readString(raw, 'siteName', MAX_SHORT_TEXT_LENGTH, { allowEmpty: true });
            const dbType = raw.dbType;
            const makeActive = readBoolean(raw, 'makeActive');
            if (
                siteName === undefined ||
                typeof dbType !== 'string' ||
                !DB_TYPES.has(dbType as DashboardDbType) ||
                makeActive === undefined ||
                !Array.isArray(raw.installApps) ||
                raw.installApps.length > MAX_INSTALL_APPS
            ) {
                return fail('Invalid createSite payload.');
            }
            const installApps: string[] = [];
            for (const item of raw.installApps) {
                if (typeof item !== 'string' || item.length === 0 || item.length > MAX_SHORT_TEXT_LENGTH) {
                    return fail('Invalid installApps entry.');
                }
                installApps.push(item);
            }
            return ok({
                kind: DashboardActionKind.CreateSite,
                siteName,
                dbType: dbType as DashboardDbType,
                installApps,
                makeActive,
            });
        }

        case DashboardActionKind.DropSite: {
            if (!hasOnlyKeys(raw, ['kind', 'site', 'typedConfirmation'])) {
                return fail('Unexpected keys for dropSite.');
            }
            const site = readString(raw, 'site', MAX_SHORT_TEXT_LENGTH);
            const typedConfirmation = readString(raw, 'typedConfirmation', MAX_SHORT_TEXT_LENGTH, { allowEmpty: true });
            if (!site || typedConfirmation === undefined) {
                return fail('Invalid dropSite payload.');
            }
            return ok({ kind: DashboardActionKind.DropSite, site, typedConfirmation });
        }

        case DashboardActionKind.SetSiteMode: {
            if (!hasOnlyKeys(raw, ['kind', 'site', 'key', 'enabled'])) {
                return fail('Unexpected keys for setSiteMode.');
            }
            const site = readString(raw, 'site', MAX_SHORT_TEXT_LENGTH);
            const enabled = readBoolean(raw, 'enabled');
            const key = raw.key;
            if (!site || enabled === undefined || (key !== 'developer_mode' && key !== 'maintenance_mode')) {
                return fail('Invalid setSiteMode payload.');
            }
            return ok({ kind: DashboardActionKind.SetSiteMode, site, key, enabled });
        }

        case DashboardActionKind.SetSchedulerPaused: {
            if (!hasOnlyKeys(raw, ['kind', 'site', 'paused'])) {
                return fail('Unexpected keys for setSchedulerPaused.');
            }
            const site = readString(raw, 'site', MAX_SHORT_TEXT_LENGTH);
            const paused = readBoolean(raw, 'paused');
            if (!site || paused === undefined) {
                return fail('Invalid setSchedulerPaused payload.');
            }
            return ok({ kind: DashboardActionKind.SetSchedulerPaused, site, paused });
        }

        case DashboardActionKind.BackupSite: {
            if (!hasOnlyKeys(raw, ['kind', 'site', 'withFiles'])) {
                return fail('Unexpected keys for backupSite.');
            }
            const site = readString(raw, 'site', MAX_SHORT_TEXT_LENGTH);
            const withFiles = readBoolean(raw, 'withFiles');
            if (!site || withFiles === undefined) {
                return fail('Invalid backupSite payload.');
            }
            return ok({ kind: DashboardActionKind.BackupSite, site, withFiles });
        }

        case DashboardActionKind.VerifyBackup:
        case DashboardActionKind.RevealBackup: {
            if (!hasOnlyKeys(raw, ['kind', 'site', 'dbPath'])) {
                return fail(`Unexpected keys for ${raw.kind}.`);
            }
            const site = readString(raw, 'site', MAX_SHORT_TEXT_LENGTH);
            const dbPath = readString(raw, 'dbPath', MAX_PATH_LENGTH);
            if (!site || !dbPath) {
                return fail(`Invalid ${raw.kind} payload.`);
            }
            return ok({ kind: raw.kind, site, dbPath });
        }

        case DashboardActionKind.RestoreBackup: {
            if (!hasOnlyKeys(raw, ['kind', 'sourceSite', 'dbPath', 'targetSite', 'typedConfirmation', 'mode'])) {
                return fail('Unexpected keys for restoreBackup.');
            }
            const sourceSite = readString(raw, 'sourceSite', MAX_SHORT_TEXT_LENGTH);
            const dbPath = readString(raw, 'dbPath', MAX_PATH_LENGTH);
            const targetSite = readString(raw, 'targetSite', MAX_SHORT_TEXT_LENGTH);
            const typedConfirmation = readString(raw, 'typedConfirmation', MAX_SHORT_TEXT_LENGTH, { allowEmpty: true });
            const mode = raw.mode;
            if (
                !sourceSite ||
                !dbPath ||
                !targetSite ||
                typedConfirmation === undefined ||
                (mode !== 'restore' && mode !== 'clone')
            ) {
                return fail('Invalid restoreBackup payload.');
            }
            return ok({
                kind: DashboardActionKind.RestoreBackup,
                sourceSite,
                dbPath,
                targetSite,
                typedConfirmation,
                mode,
            });
        }

        case DashboardActionKind.InstallApp:
        case DashboardActionKind.UninstallApp: {
            if (!hasOnlyKeys(raw, ['kind', 'site', 'app'])) {
                return fail(`Unexpected keys for ${raw.kind}.`);
            }
            const site = readString(raw, 'site', MAX_SHORT_TEXT_LENGTH);
            const app = readString(raw, 'app', MAX_SHORT_TEXT_LENGTH);
            if (!site || !app) {
                return fail(`Invalid ${raw.kind} payload.`);
            }
            return ok({ kind: raw.kind, site, app });
        }

        case DashboardActionKind.GetApp: {
            if (!hasOnlyKeys(raw, ['kind', 'repoUrl', 'branch'])) {
                return fail('Unexpected keys for getApp.');
            }
            const repoUrl = readString(raw, 'repoUrl', MAX_URL_LENGTH, { allowEmpty: true });
            const branch = readOptionalString(raw, 'branch', MAX_SHORT_TEXT_LENGTH);
            if (repoUrl === undefined || branch === null) {
                return fail('Invalid getApp payload.');
            }
            return ok({ kind: DashboardActionKind.GetApp, repoUrl, ...(branch !== undefined ? { branch } : {}) });
        }

        case DashboardActionKind.NewApp: {
            if (!hasOnlyKeys(raw, ['kind', 'appName', 'appTitle', 'appDescription', 'publisher', 'email', 'license'])) {
                return fail('Unexpected keys for newApp.');
            }
            const appName = readString(raw, 'appName', MAX_SHORT_TEXT_LENGTH, { allowEmpty: true });
            const appTitle = readString(raw, 'appTitle', MAX_SHORT_TEXT_LENGTH, { allowEmpty: true });
            const appDescription = readString(raw, 'appDescription', MAX_URL_LENGTH, { allowEmpty: true });
            const publisher = readString(raw, 'publisher', MAX_SHORT_TEXT_LENGTH, { allowEmpty: true });
            const email = readString(raw, 'email', MAX_SHORT_TEXT_LENGTH, { allowEmpty: true });
            const license = readString(raw, 'license', MAX_SHORT_TEXT_LENGTH);
            if (
                appName === undefined ||
                appTitle === undefined ||
                appDescription === undefined ||
                publisher === undefined ||
                email === undefined ||
                !license
            ) {
                return fail('Invalid newApp payload.');
            }
            return ok({
                kind: DashboardActionKind.NewApp,
                appName,
                appTitle,
                appDescription,
                publisher,
                email,
                license,
            });
        }

        case DashboardActionKind.RevealApp: {
            if (!hasOnlyKeys(raw, ['kind', 'app'])) {
                return fail('Unexpected keys for revealApp.');
            }
            const app = readString(raw, 'app', MAX_SHORT_TEXT_LENGTH);
            if (!app) {
                return fail('Invalid revealApp payload.');
            }
            return ok({ kind: DashboardActionKind.RevealApp, app });
        }

        case DashboardActionKind.ToggleAppLsp: {
            if (!hasOnlyKeys(raw, ['kind', 'app', 'scope', 'site', 'enabled'])) {
                return fail('Unexpected keys for toggleAppLsp.');
            }
            const app = readString(raw, 'app', MAX_SHORT_TEXT_LENGTH);
            const scope = raw.scope;
            const site = readOptionalString(raw, 'site', MAX_SHORT_TEXT_LENGTH);
            const enabled = readBoolean(raw, 'enabled');
            if (!app || (scope !== 'workspace' && scope !== 'site') || site === null || enabled === undefined) {
                return fail('Invalid toggleAppLsp payload.');
            }
            return ok({
                kind: DashboardActionKind.ToggleAppLsp,
                app,
                scope,
                ...(site !== undefined ? { site } : {}),
                enabled,
            });
        }

        case DashboardActionKind.StopProcess:
        case DashboardActionKind.ViewProcessOutput: {
            if (!hasOnlyKeys(raw, ['kind', 'groupId'])) {
                return fail(`Unexpected keys for ${raw.kind}.`);
            }
            const groupId = readString(raw, 'groupId', MAX_SHORT_TEXT_LENGTH);
            if (!groupId) {
                return fail(`Invalid groupId for ${raw.kind}.`);
            }
            return ok({ kind: raw.kind, groupId });
        }

        case DashboardActionKind.RunRecipe: {
            if (!hasOnlyKeys(raw, ['kind', 'recipe', 'site', 'app'])) {
                return fail('Unexpected keys for runRecipe.');
            }
            const recipe = raw.recipe;
            const site = readOptionalString(raw, 'site', MAX_SHORT_TEXT_LENGTH);
            const app = readOptionalString(raw, 'app', MAX_SHORT_TEXT_LENGTH);
            if (
                typeof recipe !== 'string' ||
                !RECIPES.has(recipe as DashboardRecipeKind) ||
                site === null ||
                app === null
            ) {
                return fail('Invalid runRecipe payload.');
            }
            return ok({
                kind: DashboardActionKind.RunRecipe,
                recipe: recipe as DashboardRecipeKind,
                ...(site !== undefined ? { site } : {}),
                ...(app !== undefined ? { app } : {}),
            });
        }

        case DashboardActionKind.ReloadDoc: {
            if (!hasOnlyKeys(raw, ['kind', 'site', 'app', 'module', 'doctype'])) {
                return fail('Unexpected keys for reloadDoc.');
            }
            const site = readString(raw, 'site', MAX_SHORT_TEXT_LENGTH);
            const app = readString(raw, 'app', MAX_SHORT_TEXT_LENGTH);
            const moduleName = readString(raw, 'module', MAX_SHORT_TEXT_LENGTH, { allowEmpty: true });
            const doctype = readString(raw, 'doctype', MAX_SHORT_TEXT_LENGTH, { allowEmpty: true });
            if (!site || !app || moduleName === undefined || doctype === undefined) {
                return fail('Invalid reloadDoc payload.');
            }
            return ok({ kind: DashboardActionKind.ReloadDoc, site, app, module: moduleName, doctype });
        }

        case DashboardActionKind.ExportFixtures: {
            if (!hasOnlyKeys(raw, ['kind', 'site', 'app'])) {
                return fail('Unexpected keys for exportFixtures.');
            }
            const site = readString(raw, 'site', MAX_SHORT_TEXT_LENGTH);
            const app = readOptionalString(raw, 'app', MAX_SHORT_TEXT_LENGTH);
            if (!site || app === null) {
                return fail('Invalid exportFixtures payload.');
            }
            return ok({
                kind: DashboardActionKind.ExportFixtures,
                site,
                ...(app !== undefined ? { app } : {}),
            });
        }

        case DashboardActionKind.OpenConsole: {
            if (!hasOnlyKeys(raw, ['kind', 'site', 'consoleKind'])) {
                return fail('Unexpected keys for openConsole.');
            }
            const site = readString(raw, 'site', MAX_SHORT_TEXT_LENGTH);
            const consoleKind = raw.consoleKind;
            if (!site || (consoleKind !== 'python' && consoleKind !== 'db')) {
                return fail('Invalid openConsole payload.');
            }
            return ok({ kind: DashboardActionKind.OpenConsole, site, consoleKind });
        }

        case DashboardActionKind.OpenDesk: {
            if (!hasOnlyKeys(raw, ['kind', 'site'])) {
                return fail('Unexpected keys for openDesk.');
            }
            const site = readOptionalString(raw, 'site', MAX_SHORT_TEXT_LENGTH);
            if (site === null) {
                return fail('Invalid openDesk payload.');
            }
            return ok({ kind: DashboardActionKind.OpenDesk, ...(site !== undefined ? { site } : {}) });
        }

        case DashboardActionKind.RunBenchCommand:
        case DashboardActionKind.OpenCommandSource: {
            if (!hasOnlyKeys(raw, ['kind', 'commandId'])) {
                return fail(`Unexpected keys for ${raw.kind}.`);
            }
            const commandId = readString(raw, 'commandId', MAX_PATH_LENGTH);
            if (!commandId) {
                return fail(`Invalid ${raw.kind} payload.`);
            }
            return ok({ kind: raw.kind, commandId });
        }

        default:
            return fail(`Unknown dashboard action kind: "${raw.kind}".`);
    }
}

export function parseValidateRequest(raw: unknown): ParseResult<ValidateRequestPayload> {
    if (!isPlainRecord(raw)) {
        return fail('Validate request must be an object.');
    }
    if (!hasOnlyKeys(raw, ['requestId', 'field', 'value'])) {
        return fail('Unexpected keys in validate request.');
    }
    const requestId = readString(raw, 'requestId', MAX_SHORT_TEXT_LENGTH);
    const field = raw.field;
    if (!requestId || typeof field !== 'string' || !VALIDATE_FIELDS.has(field as ValidateFieldName)) {
        return fail('Invalid validate request field.');
    }
    const maxLen = field === ValidateField.GetAppUrl ? MAX_URL_LENGTH : MAX_SHORT_TEXT_LENGTH;
    const value = readString(raw, 'value', maxLen, { allowEmpty: true });
    if (value === undefined) {
        return fail('Validate value exceeds maximum length.');
    }
    return ok({
        requestId,
        field: field as ValidateFieldName,
        value,
    });
}

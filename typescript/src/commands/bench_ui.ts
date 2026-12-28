import * as fs from 'node:fs';
import * as path from 'node:path';

/**
 * Pure UI projection & calculation helpers for Bench Discovery (F012),
 * Site Switcher (F011), LSP App Toggles (F084), and Quick Menu (F087).
 *
 * Strictly read-only: never mutates Python/Pylance settings or runs `bench use`.
 */

export interface ExtraPathsSuggestion {
    readonly readOnly: true;
    readonly benchRoot: string;
    readonly extraPaths: string[];
    readonly rejected: Array<{ app: string; reason: string }>;
}

function isContainedWithin(rootReal: string, candidateReal: string): boolean {
    const a = process.platform === 'win32' ? rootReal.toLowerCase() : rootReal;
    const b = process.platform === 'win32' ? candidateReal.toLowerCase() : candidateReal;
    const rel = path.relative(a, b);
    return rel === '' || (!rel.startsWith('..') && !path.isAbsolute(rel));
}

/**
 * F012: Compute read-only cross-app `extraPaths` suggestions from canonical app directories
 * contained strictly inside `benchRoot`. Rejects symlink escapes and missing apps.
 */
export function suggestCrossAppExtraPaths(benchRoot: string, appNames: readonly string[]): ExtraPathsSuggestion {
    const extraPaths: string[] = [];
    const rejected: Array<{ app: string; reason: string }> = [];

    let realBenchRoot: string;
    try {
        realBenchRoot = fs.realpathSync(benchRoot);
    } catch {
        return {
            readOnly: true,
            benchRoot,
            extraPaths: [],
            rejected: appNames.map((app) => ({ app, reason: 'Bench root is inaccessible.' })),
        };
    }

    const appsDir = path.join(realBenchRoot, 'apps');
    for (const rawApp of appNames) {
        const app = rawApp.trim();
        if (!app || app.includes('/') || app.includes('\\') || app === '.' || app === '..') {
            rejected.push({ app: rawApp, reason: 'Invalid app identifier.' });
            continue;
        }
        const candidate = path.join(appsDir, app);
        if (!fs.existsSync(candidate)) {
            rejected.push({ app, reason: 'App directory does not exist under apps/.' });
            continue;
        }
        try {
            const realCandidate = fs.realpathSync(candidate);
            if (!isContainedWithin(realBenchRoot, realCandidate)) {
                rejected.push({ app, reason: 'App symlink escapes authorized bench root.' });
                continue;
            }
            extraPaths.push(realCandidate);
        } catch {
            rejected.push({ app, reason: 'Unable to resolve canonical app path.' });
        }
    }

    extraPaths.sort((a, b) => a.localeCompare(b));
    return {
        readOnly: true,
        benchRoot: realBenchRoot,
        extraPaths,
        rejected,
    };
}

export interface SiteStatusBarInput {
    benchRoot?: string;
    mode: 'bench' | 'single_app' | 'none';
    activeSite?: string;
    cliDefaultSite?: string;
    siteState: 'selected' | 'unselected' | 'unavailable' | 'source_only';
    siteAppsSource: string;
}

export interface SiteStatusBarPresentation {
    visible: boolean;
    text: string;
    tooltip: string;
}

/**
 * F011: Build status bar presentation for active Bench + editor-scoped Site.
 * Shows CLI default separately and displays Unavailable instead of silently switching.
 */
export function buildSiteStatusBarPresentation(input: SiteStatusBarInput): SiteStatusBarPresentation {
    if (input.mode !== 'bench' || !input.benchRoot) {
        return {
            visible: false,
            text: '',
            tooltip: 'Frappe extension running in single-app / source-only mode',
        };
    }

    const benchLabel = path.basename(input.benchRoot) || input.benchRoot;
    const cliDefaultNote = input.cliDefaultSite ? `CLI default: ${input.cliDefaultSite}` : 'CLI default: unknown';

    if (input.siteState === 'unavailable') {
        return {
            visible: true,
            text: `$(warning) ${benchLabel}: Unavailable`,
            tooltip: `Previously selected site is unavailable · ${cliDefaultNote} · Click to select a site`,
        };
    }

    if (!input.activeSite) {
        return {
            visible: true,
            text: `$(server-environment) ${benchLabel}: Select site`,
            tooltip: `No active editor site selected · ${cliDefaultNote} · Click to switch`,
        };
    }

    const sourceNote =
        input.siteAppsSource === 'bench' ? 'Using bench-wide app list' : `Site-scoped app list (${input.activeSite})`;
    return {
        visible: true,
        text: `$(server-environment) ${benchLabel}: ${input.activeSite}`,
        tooltip: `Active editor site: ${input.activeSite} · ${cliDefaultNote} · ${sourceNote} · Click to switch`,
    };
}

export interface DisabledAppsUpdateInput {
    forSite: boolean;
    site?: string;
    workspaceDisabled: readonly string[];
    disabledBySite: Readonly<Record<string, readonly string[]>>;
    selectedLabels: readonly string[];
}

export type DisabledAppsUpdateResult =
    | { settingKey: 'lsp.disabledApps'; value: string[] }
    | { settingKey: 'lsp.disabledAppsBySite'; value: Record<string, string[]> };

/**
 * F084: Computes workspace or per-site LSP app exclusion updates while keeping
 * workspace-inherited exclusions cleanly separated from per-site overrides.
 */
export function computeDisabledAppsUpdate(input: DisabledAppsUpdateInput): DisabledAppsUpdateResult {
    const inherited = new Set(input.forSite ? input.workspaceDisabled : []);
    const excluded = Array.from(
        new Set(input.selectedLabels.filter((name) => name.trim().length > 0 && !inherited.has(name))),
    ).sort();

    if (input.forSite && input.site) {
        const next: Record<string, string[]> = {};
        for (const [siteName, apps] of Object.entries(input.disabledBySite)) {
            next[siteName] = [...apps];
        }
        next[input.site] = excluded;
        return { settingKey: 'lsp.disabledAppsBySite', value: next };
    }

    return { settingKey: 'lsp.disabledApps', value: excluded };
}

export interface QuickMenuEntry {
    label: string;
    description?: string;
    command: string;
}

/**
 * F087: Concise PoLA Quick Menu anchoring Bench, Site, Diagnostics, Scaffolds, and AI workflows.
 */
export function buildQuickMenuEntries(serverId: string, capabilities: { isBenchWorkspace: boolean }): QuickMenuEntry[] {
    const entries: QuickMenuEntry[] = [
        { label: '$(search) Extension: Find DocType or Report', command: `${serverId}.findDocType` },
        { label: '$(inspect) Extension: Open DocType Inspector', command: `${serverId}.openDocTypeInspector` },
        {
            label: '$(type-hierarchy) Extension: Show DocType Relationship Graph',
            command: `${serverId}.showDocTypeGraph`,
        },
        { label: '$(globe) Bench: Open DocType in Desk', command: `${serverId}.openInDesk` },
        { label: '$(file-code) Extension: Preview Static SQL (Read-Only)', command: `${serverId}.previewStaticSql` },
        {
            label: '$(references) Extension: Preview Rename Impact (Read-Only)',
            command: `${serverId}.previewRenameImpact`,
        },
        { label: '$(book) Extension: Lookup Translation Catalogue', command: `${serverId}.lookupTranslations` },
    ];

    if (capabilities.isBenchWorkspace) {
        entries.push(
            {
                label: '$(dashboard) Bench: Dashboard',
                description: 'Health, Processes, Sites & Apps',
                command: `${serverId}.showBenchDashboard`,
            },
            { label: '$(server-environment) Bench: Switch Active Site', command: `${serverId}.switchSite` },
            {
                label: '$(layers) Bench: Manage Site',
                description: 'Create, Drop, Modes, Backup & Restore',
                command: `${serverId}.manageSite`,
            },
            { label: '$(package) Bench: Manage Apps & New App Wizard', command: `${serverId}.manageApps` },
            { label: '$(pulse) Bench: Environment Health Check', command: `${serverId}.checkEnvironmentHealth` },
            { label: '$(play) Bench: Start / Stop / Restart Dev Server', command: `${serverId}.serverControl` },
            { label: '$(tools) Bench: Maintenance, Build & Fixtures', command: `${serverId}.benchMaintenance` },
            { label: '$(database) Bench: Migrate Active Site', command: `${serverId}.benchMigrate` },
            { label: '$(tools) Bench: Build Assets', command: `${serverId}.benchBuild` },
            {
                label: '$(clear-all) Bench: Clear Cache',
                description: 'Runs bench clear-cache on active site',
                command: `${serverId}.benchClearCache`,
            },
            { label: '$(terminal) Bench: Open Interactive Console', command: `${serverId}.benchConsole` },
            { label: '$(debug-alt) Bench: Debug Frappe (debugpy)', command: `${serverId}.debugFrappe` },
            { label: '$(output) Bench: Stream Logs', command: `${serverId}.streamBenchLogs` },
            { label: '$(notebook) Bench: New Site Notebook (.frappenb)', command: `${serverId}.newSiteNotebook` },
            { label: '$(table) Bench: Quick Record Peeker (Active Site)', command: `${serverId}.peekRecords` },
            {
                label: '$(diff) Bench: Compare Site Metadata with Workspace',
                command: `${serverId}.compareSiteMetadata`,
            },
            {
                label: '$(radio-tower) Bench: Open Endpoint HTTP Workbench',
                command: `${serverId}.openEndpointWorkbench`,
            },
            {
                label: '$(beaker) Tests: Run Test at Cursor',
                description: 'Runs Frappe test at current cursor position',
                command: 'testing.runAtCursor',
            },
            {
                label: '$(file-code) Tests: Run Tests in Current File',
                description: 'Runs all Frappe tests in active test file',
                command: 'testing.runCurrentFile',
            },
            {
                label: '$(package) Tests: Run App Tests…',
                description: 'Pick an app to run its Frappe test suite',
                command: `${serverId}.runAppTests`,
            },
            {
                label: '$(debug-rerun) Tests: Rerun Failed Tests',
                description: 'Reruns previously failed tests in Testing view',
                command: 'testing.reRunFailTests',
            },
            {
                label: '$(testing-show-as-list-icon) Tests: Open Testing View',
                command: 'workbench.view.testing.focus',
            },
        );
    }

    entries.push(
        { label: '$(add) Scaffold: New Patch', command: `${serverId}.newPatch` },
        { label: '$(symbol-method) Scaffold: New Whitelisted API / Job', command: `${serverId}.newWhitelistedApi` },
        { label: '$(clock) Scaffold: New Scheduled Job', command: `${serverId}.newScheduledJob` },
        {
            label: '$(filter) Scaffold: Generate Fixture Filter Snippet',
            command: `${serverId}.generateFixturesSnippet`,
        },
        {
            label: '$(symbol-interface) Scaffold: Generate TypeScript Interface (.d.ts)',
            command: `${serverId}.generateTypeScriptInterface`,
        },
        {
            label: '$(checklist) Extension: Validate Workspace Diagnostics',
            description: 'Static checks across workspace',
            command: `${serverId}.validateWorkspace`,
        },
        {
            label: '$(wand) Extension: Fix All Safe Local Diagnostics',
            description: 'Applies safe local quick fixes',
            command: `${serverId}.fixAllDiagnostics`,
        },
        {
            label: '$(stop-circle) Extension: Cancel Workspace Validation',
            command: `${serverId}.cancelWorkspaceValidation`,
        },
        {
            label: '$(clear-all) Extension: Clear Diagnostic Cache',
            description: 'Clears local VS Code diagnostic cache only',
            command: `${serverId}.clearDiagnosticCache`,
        },
        {
            label: '$(graph) Extension: Show Index Statistics',
            description: 'Local SQLite index stats',
            command: `${serverId}.showIndexStatistics`,
        },
        {
            label: '$(settings) Extension: Configure Workspace LSP Apps',
            description: 'Choose apps indexed by LSP',
            command: `${serverId}.configureWorkspaceLspApps`,
        },
        {
            label: '$(settings) Extension: Configure Active Site LSP Apps',
            description: 'Choose apps for active site LSP',
            command: `${serverId}.configureSiteLspApps`,
        },
        {
            label: '$(refresh) Extension: Refresh Apps Explorer',
            description: 'Reloads sidebar tree view',
            command: `${serverId}.refreshApps`,
        },
        {
            label: '$(sync) Extension: Rebuild Local Index Cache',
            description: 'Reindexes workspace into local SQLite (no bench changes)',
            command: `${serverId}.reindexBench`,
        },
        {
            label: '$(plug) Extension: View MCP Server Status & Port',
            command: '__mcpStatus',
        },
        {
            label: '$(export) Extension: Copy / Export .mcp.json for External Agents',
            command: `${serverId}.copyMcpConfig`,
        },
        {
            label: '$(sparkle) Extension: Sync AI Agent Skills to Workspace',
            command: `${serverId}.syncSkills`,
        },
        {
            label: '$(debug-restart) Extension: Restart Language Server',
            command: `${serverId}.restart`,
        },
        {
            label: '$(output) Extension: Show Language Server Logs',
            command: `${serverId}.showLogs`,
        },
        {
            label: '$(output) Extension: Open AI / MCP Output Logs',
            command: '__openMcpLogs',
        },
    );

    return entries;
}

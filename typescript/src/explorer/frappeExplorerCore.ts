/**
 * Pure core for F015 Native Frappe App Explorer & F016 Desk Quick-Open.
 * Zero VS Code runtime dependency so it can be unit-tested directly under Node.
 */

import { parseSafeHttpOrigin } from '../views/site_workbench_core';

export interface ExplorerFieldMeta {
    fieldname: string;
    fieldtype?: string;
    label?: string;
    options?: string;
}

export interface ExplorerDocTypeMeta {
    Name: string;
    Path: string;
    description?: string;
    issingle?: boolean;
    istable?: boolean;
    Fields?: Record<string, ExplorerFieldMeta>;
}

export interface ExplorerReportMeta {
    Name: string;
    Path: string;
    ReportType?: string;
}

export interface ExplorerModuleNode {
    Name: string;
    DocTypes?: Record<string, ExplorerDocTypeMeta>;
    Reports?: Record<string, ExplorerReportMeta>;
}

export interface ExplorerAppNode {
    Name: string;
    Version?: string;
    Path?: string;
    Modules?: Record<string, ExplorerModuleNode>;
}

export type ExplorerItemKind =
    | 'app'
    | 'module'
    | 'hooks_group'
    | 'scheduler_group'
    | 'commands_group'
    | 'command'
    | 'doctype'
    | 'report'
    | 'field'
    | 'symbol'
    | 'endpoint'
    | 'hook'
    | 'hook_entry'
    | 'file'
    | 'more';

export type ExplorerBrowseCategory = 'all' | 'doctype' | 'report' | 'hook';

export type ExplorerSearchCategory =
    'all' | 'doctype' | 'field' | 'symbol' | 'endpoint' | 'hook' | 'report' | 'command';

export interface ExplorerTreeNode {
    id: string;
    kind: ExplorerItemKind;
    label: string;
    description?: string;
    tooltip?: string;
    appName: string;
    appKind?: 'installed' | 'custom';
    moduleName?: string;
    doctypeName?: string;
    hookName?: string;
    targetCallable?: string;
    fieldtype?: string;
    reqd?: boolean;
    isCustom?: boolean;
    sourceApp?: string;
    detailKind?: string;
    dirPath?: string;
    jsonPath?: string;
    filePath?: string;
    line?: number;
    commandId?: string;
    commandSpec?: Record<string, unknown>;
    issingle?: boolean;
    istable?: boolean;
    isRuntime?: boolean;
    hasChildren: boolean;
    nextCursor?: string;
    parentKey?: string;
}

export interface ExplorerViewState {
    serverInitialized: boolean;
    sourceIndexPending: boolean;
    loadingMessage?: string;
    errorMessage?: string;
    browseCategory: ExplorerBrowseCategory;
    searchQuery: string;
    searchCategory: ExplorerSearchCategory;
    searchResultCount?: number;
    searchHasMore?: boolean;
    appCount: number;
    visibleAppCount: number;
    totalDocTypes: number;
    totalReports: number;
    totalHooks: number;
}

export interface ExplorerViewChrome {
    description?: string;
    message?: string;
}

const SEARCH_CATEGORY_LABELS: Record<ExplorerSearchCategory, string> = {
    all: 'All',
    doctype: 'DocTypes',
    field: 'Fields',
    report: 'Reports',
    endpoint: 'Endpoints',
    hook: 'Hooks',
    symbol: 'Symbols',
    command: 'Commands',
};

const BROWSE_CATEGORY_LABELS: Record<ExplorerBrowseCategory, string> = {
    all: 'All',
    doctype: 'DocTypes',
    report: 'Reports',
    hook: 'Hooks',
};

function pluralize(count: number, singular: string, plural: string): string {
    return `${count} ${count === 1 ? singular : plural}`;
}

export function computeExplorerViewChrome(state: ExplorerViewState): ExplorerViewChrome {
    if (state.errorMessage) {
        return {
            description: 'Error',
            message: state.errorMessage,
        };
    }

    if (!state.serverInitialized) {
        return {
            description: 'Indexing...',
            message: state.loadingMessage || 'Loading Frappe apps...',
        };
    }

    const query = state.searchQuery.trim();
    if (query) {
        const count = state.searchResultCount ?? 0;
        const catSuffix = state.searchCategory !== 'all' ? SEARCH_CATEGORY_LABELS[state.searchCategory] : '';
        if (count === 0) {
            return {
                description: catSuffix ? `Search (${catSuffix}) · 0 matches` : 'Search · 0 matches',
                message: catSuffix ? `No matches for "${query}" in ${catSuffix}.` : `No matches for "${query}"`,
            };
        }
        const countText = `${count}${state.searchHasMore ? '+' : ''} ${count === 1 ? 'match' : 'matches'}`;
        return {
            description: catSuffix ? `${catSuffix} · ${countText}` : countText,
            message: catSuffix ? `Filter: "${query}" (${catSuffix})` : `Filter: "${query}"`,
        };
    }

    if (state.sourceIndexPending) {
        const prefix = state.appCount > 0 ? `${pluralize(state.appCount, 'app', 'apps')} · ` : '';
        return {
            description: `${prefix}Indexing source...`,
            message: state.loadingMessage || 'Indexing Python and JavaScript files...',
        };
    }

    if (state.appCount === 0) {
        return {
            description: '0 apps',
            message: 'No Frappe apps found in bench.',
        };
    }

    const cat = state.browseCategory;
    if (cat !== 'all' && state.visibleAppCount === 0) {
        const catLabel = BROWSE_CATEGORY_LABELS[cat];
        const emptyNoun = cat === 'doctype' ? 'DocTypes' : cat === 'report' ? 'reports' : 'hooks';
        return {
            description: `${catLabel} · 0 matches`,
            message: `No ${emptyNoun} found in bench.`,
        };
    }

    if (cat === 'report') {
        return {
            description: `Reports · ${pluralize(state.visibleAppCount, 'app', 'apps')} · ${state.totalReports} rpt`,
            message: 'Showing: Reports',
        };
    }

    if (cat === 'hook') {
        return {
            description: `Hooks · ${pluralize(state.visibleAppCount, 'app', 'apps')} · ${pluralize(state.totalHooks, 'hook', 'hooks')}`,
            message: 'Showing: Hooks',
        };
    }

    if (cat === 'doctype') {
        return {
            description: `DocTypes · ${pluralize(state.visibleAppCount, 'app', 'apps')} · ${state.totalDocTypes} DT`,
            message: 'Showing: DocTypes',
        };
    }

    return {
        description: `${pluralize(state.appCount, 'app', 'apps')} · ${state.totalDocTypes} DT`,
        message: undefined,
    };
}

export function buildExplorerChildren(
    apps: readonly ExplorerAppNode[],
    parent: ExplorerTreeNode | undefined,
): ExplorerTreeNode[] {
    if (!parent) {
        return [...apps]
            .sort((a, b) => a.Name.localeCompare(b.Name))
            .map((app) => ({
                id: `app:${app.Name}`,
                kind: 'app',
                label: app.Name,
                description: app.Version ? `v${app.Version}` : undefined,
                appName: app.Name,
                dirPath: app.Path,
                hasChildren: Object.keys(app.Modules ?? {}).length > 0,
            }));
    }

    const app = apps.find((a) => a.Name === parent.appName);
    if (!app) {
        return [];
    }

    if (parent.kind === 'app') {
        return Object.values(app.Modules ?? {})
            .sort((a, b) => a.Name.localeCompare(b.Name))
            .map((mod) => ({
                id: `module:${app.Name}/${mod.Name}`,
                kind: 'module',
                label: mod.Name,
                description: `${Object.keys(mod.DocTypes ?? {}).length} DT · ${Object.keys(mod.Reports ?? {}).length} Rep`,
                appName: app.Name,
                moduleName: mod.Name,
                hasChildren: Object.keys(mod.DocTypes ?? {}).length > 0 || Object.keys(mod.Reports ?? {}).length > 0,
            }));
    }

    const mod = parent.moduleName ? app.Modules?.[parent.moduleName] : undefined;
    if (!mod) {
        return [];
    }

    if (parent.kind === 'module') {
        const doctypes: ExplorerTreeNode[] = Object.values(mod.DocTypes ?? {})
            .sort((a, b) => a.Name.localeCompare(b.Name))
            .map((dt) => ({
                id: `doctype:${app.Name}/${mod.Name}/${dt.Name}`,
                kind: 'doctype',
                label: dt.Name,
                description: dt.issingle ? 'Single' : dt.istable ? 'Child Table' : undefined,
                appName: app.Name,
                moduleName: mod.Name,
                doctypeName: dt.Name,
                dirPath: dt.Path,
                issingle: Boolean(dt.issingle),
                istable: Boolean(dt.istable),
                hasChildren: Object.keys(dt.Fields ?? {}).length > 0,
            }));
        const reports: ExplorerTreeNode[] = Object.values(mod.Reports ?? {})
            .sort((a, b) => a.Name.localeCompare(b.Name))
            .map((rep) => ({
                id: `report:${app.Name}/${mod.Name}/${rep.Name}`,
                kind: 'report',
                label: rep.Name,
                description: rep.ReportType ?? 'Report',
                appName: app.Name,
                moduleName: mod.Name,
                dirPath: rep.Path,
                hasChildren: false,
            }));
        return [...doctypes, ...reports];
    }

    if (parent.kind === 'doctype' && parent.doctypeName) {
        const dt = mod.DocTypes?.[parent.doctypeName];
        if (!dt?.Fields) {
            return [];
        }
        return Object.values(dt.Fields)
            .sort((a, b) => a.fieldname.localeCompare(b.fieldname))
            .map((f) => ({
                id: `field:${app.Name}/${mod.Name}/${dt.Name}/${f.fieldname}`,
                kind: 'field',
                label: f.fieldname,
                description: f.options ? `${f.fieldtype ?? ''} → ${f.options}` : f.fieldtype,
                appName: app.Name,
                moduleName: mod.Name,
                doctypeName: dt.Name,
                dirPath: dt.Path,
                hasChildren: false,
            }));
    }

    return [];
}

export function filterExplorerApps(apps: readonly ExplorerAppNode[], query: string, limit = 100): ExplorerTreeNode[] {
    const q = query.trim().toLowerCase();
    if (!q) {
        return [];
    }
    const hits: ExplorerTreeNode[] = [];
    for (const app of apps) {
        for (const mod of Object.values(app.Modules ?? {})) {
            for (const dt of Object.values(mod.DocTypes ?? {})) {
                if (dt.Name.toLowerCase().includes(q) || mod.Name.toLowerCase().includes(q)) {
                    hits.push({
                        id: `doctype:${app.Name}/${mod.Name}/${dt.Name}`,
                        kind: 'doctype',
                        label: dt.Name,
                        description: `${app.Name} · ${mod.Name}`,
                        appName: app.Name,
                        moduleName: mod.Name,
                        doctypeName: dt.Name,
                        dirPath: dt.Path,
                        issingle: Boolean(dt.issingle),
                        istable: Boolean(dt.istable),
                        hasChildren: Object.keys(dt.Fields ?? {}).length > 0,
                    });
                    if (hits.length >= limit) {
                        return hits;
                    }
                }
            }
            for (const rep of Object.values(mod.Reports ?? {})) {
                if (rep.Name.toLowerCase().includes(q)) {
                    hits.push({
                        id: `report:${app.Name}/${mod.Name}/${rep.Name}`,
                        kind: 'report',
                        label: rep.Name,
                        description: `${app.Name} · ${mod.Name} · ${rep.ReportType ?? 'Report'}`,
                        appName: app.Name,
                        moduleName: mod.Name,
                        dirPath: rep.Path,
                        hasChildren: false,
                    });
                    if (hits.length >= limit) {
                        return hits;
                    }
                }
            }
        }
    }
    return hits;
}

export type DeskRouteKind = 'list' | 'form' | 'customize' | 'permissions';

export interface DeskUrlRequest {
    origin: string;
    doctype: string;
    routeKind: DeskRouteKind;
    recordId?: string;
    issingle?: boolean;
    istable?: boolean;
}

export interface DeskUrlResult {
    ok: boolean;
    url?: string;
    reason?: string;
}

export function slugifyDocType(doctype: string): string {
    return doctype
        .trim()
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, '-')
        .replace(/^-+|-+$/g, '');
}

export function buildDeskUrl(req: DeskUrlRequest): DeskUrlResult {
    const cleanOrigin = parseSafeHttpOrigin(req.origin);
    if (!cleanOrigin) {
        return { ok: false, reason: 'Invalid Desk site origin URL.' };
    }
    const doctype = req.doctype.trim();
    if (!doctype) {
        return { ok: false, reason: 'DocType name is required.' };
    }
    if (req.routeKind === 'customize') {
        return {
            ok: true,
            url: `${cleanOrigin}/app/customize-form?doc_type=${encodeURIComponent(doctype)}`,
        };
    }
    if (req.routeKind === 'permissions') {
        return {
            ok: true,
            url: `${cleanOrigin}/app/permission-manager?doctype=${encodeURIComponent(doctype)}`,
        };
    }
    if (req.istable) {
        return {
            ok: false,
            reason: `"${doctype}" is a child table and does not have a standalone Desk list or form page.`,
        };
    }
    const slug = slugifyDocType(doctype);
    if (req.routeKind === 'form' && !req.issingle && req.recordId?.trim()) {
        return {
            ok: true,
            url: `${cleanOrigin}/app/${slug}/${encodeURIComponent(req.recordId.trim())}`,
        };
    }
    return {
        ok: true,
        url: `${cleanOrigin}/app/${slug}`,
    };
}

export interface ExplorerTotals {
    apps?: number;
    doctypes?: number;
    reports?: number;
    hooks?: number;
}

export interface PaginatedDataRequest {
    dataType: 'app-summary' | 'children' | 'search';
    parent?: string;
    filter?: string;
    category?: ExplorerSearchCategory;
    cursor?: string;
}

export interface PaginatedDataResponse<T = Record<string, unknown>> {
    generation?: number;
    items: T[];
    nextCursor?: string | null;
    coverage?: string;
    searchEngine?: string;
    totals?: ExplorerTotals;
}

export interface MapTreeNodesOptions {
    browseCategory?: ExplorerBrowseCategory;
    isSearch?: boolean;
}

export async function loadAllPaginatedItems<T = Record<string, unknown>>(
    fetchPage: (req: PaginatedDataRequest) => Promise<PaginatedDataResponse<T> | undefined>,
    request: Omit<PaginatedDataRequest, 'cursor'>,
    maxPages = 32,
): Promise<T[]> {
    const out: T[] = [];
    const seenCursors = new Set<string>();
    let cursor: string | undefined;
    for (let pageIdx = 0; pageIdx < maxPages; pageIdx += 1) {
        const res = await fetchPage(cursor ? { ...request, cursor } : { ...request });
        if (!res || !Array.isArray(res.items)) {
            break;
        }
        out.push(...res.items);
        if (!res.nextCursor || seenCursors.has(res.nextCursor)) {
            break;
        }
        seenCursors.add(res.nextCursor);
        cursor = res.nextCursor;
    }
    return out;
}

export function mapPaginatedItemsToTreeNodes(
    items: ReadonlyArray<Record<string, unknown>>,
    options: MapTreeNodesOptions = {},
): ExplorerTreeNode[] {
    const browseCategory = options.browseCategory ?? 'all';
    const isSearch = Boolean(options.isSearch);
    const nodes: ExplorerTreeNode[] = [];
    for (const raw of items) {
        const kind = String(raw.kind ?? 'doctype') as ExplorerItemKind;
        const name = String(raw.name ?? '');
        if (!name) {
            continue;
        }
        const app = String(raw.app ?? name);
        const mod = typeof raw.module === 'string' ? raw.module : undefined;
        const dirPath =
            typeof raw.dirPath === 'string' ? raw.dirPath : typeof raw.path === 'string' ? raw.path : undefined;
        const jsonPath = typeof raw.jsonPath === 'string' ? raw.jsonPath : undefined;
        const filePath = typeof raw.filePath === 'string' ? raw.filePath : jsonPath;
        const line = typeof raw.line === 'number' && Number.isFinite(raw.line) ? raw.line : undefined;

        if (kind === 'app') {
            const version = typeof raw.version === 'string' && raw.version ? `v${raw.version}` : undefined;
            const appKind: 'installed' | 'custom' | undefined =
                raw.appKind === 'installed' ? 'installed' : raw.appKind === 'custom' ? 'custom' : undefined;
            const kindLabel = appKind === 'installed' ? 'Installed' : appKind === 'custom' ? 'Custom' : undefined;
            const hasCounts =
                typeof raw.moduleCount === 'number' ||
                typeof raw.doctypeCount === 'number' ||
                typeof raw.reportCount === 'number' ||
                typeof raw.hookCount === 'number';
            const modCount = Number(raw.moduleCount ?? 0);
            const dtCount = Number(raw.doctypeCount ?? 0);
            const repCount = Number(raw.reportCount ?? 0);
            const hookCount = Number(raw.hookCount ?? 0);
            const descParts: string[] = [];
            if (version) {
                descParts.push(version);
            }
            if (kindLabel) {
                descParts.push(kindLabel);
            }
            if (hasCounts) {
                if (browseCategory === 'hook') {
                    descParts.push(pluralize(hookCount, 'hook', 'hooks'));
                } else if (browseCategory === 'report') {
                    descParts.push(`${repCount} rpt`);
                } else if (browseCategory === 'doctype') {
                    descParts.push(`${modCount} mod`, `${dtCount} DT`);
                } else {
                    descParts.push(`${modCount} mod`, `${dtCount} DT`);
                    if (repCount > 0) {
                        descParts.push(`${repCount} rpt`);
                    }
                    if (hookCount > 0) {
                        descParts.push(`${hookCount} hk`);
                    }
                }
            }
            const tipLines = [`${name}${version ? ` ${version}` : ''}${kindLabel ? ` (${kindLabel})` : ''}`];
            if (hasCounts) {
                tipLines.push(
                    `${modCount} modules · ${dtCount} DocTypes · ${repCount} reports · ${pluralize(hookCount, 'hook', 'hooks')}`,
                );
            }
            if (dirPath) {
                tipLines.push(dirPath);
            }
            nodes.push({
                id: `app:${name}`,
                kind: 'app',
                label: name,
                description: descParts.length > 0 ? descParts.join(' · ') : undefined,
                tooltip: tipLines.join('\n'),
                appName: name,
                appKind,
                dirPath,
                hasChildren: true,
            });
        } else if (kind === 'hooks_group') {
            const hookCount = Number(raw.hookCount ?? 0);
            nodes.push({
                id: `hooks:${app}`,
                kind: 'hooks_group',
                label: name,
                description: pluralize(hookCount, 'hook', 'hooks'),
                tooltip: `${app} · ${pluralize(hookCount, 'hook', 'hooks')}`,
                appName: app,
                hasChildren: hookCount > 0,
            });
        } else if (kind === 'scheduler_group') {
            const jobCount = Number(raw.jobCount ?? 0);
            const cronExpr = typeof raw.cronExpr === 'string' ? raw.cronExpr : '';
            const cronValid = typeof raw.cronValid === 'boolean' ? raw.cronValid : undefined;
            const cronError = typeof raw.cronError === 'string' ? raw.cronError : '';
            const parentKey = typeof raw.parentKey === 'string' ? raw.parentKey : '';
            const nextRuns = Array.isArray(raw.nextRunsUtc)
                ? raw.nextRunsUtc.filter((s): s is string => typeof s === 'string')
                : [];
            const descParts: string[] = [];
            if (cronValid === false) {
                descParts.push('Invalid cron');
            }
            if (cronExpr) {
                descParts.push(cronExpr);
            }
            descParts.push(pluralize(jobCount, 'job', 'jobs'));
            const tipLines = [
                name,
                cronExpr ? `Cron: ${cronExpr}` : undefined,
                cronError ? `Error: ${cronError}` : undefined,
                nextRuns.length > 0 ? `Next runs (UTC):\n${nextRuns.map((r) => `  • ${r}`).join('\n')}` : undefined,
            ].filter(Boolean);
            nodes.push({
                id: `scheduler_group:${parentKey}`,
                kind: 'scheduler_group',
                label: name,
                description: descParts.join(' · '),
                tooltip: tipLines.join('\n'),
                appName: app,
                detailKind: cronValid === false ? 'invalid_cron' : cronExpr ? 'cron' : 'frequency',
                parentKey,
                filePath,
                line: line ?? 1,
                hasChildren: jobCount > 0,
            });
        } else if (kind === 'commands_group') {
            const cmdCount = Number(raw.commandCount ?? 0);
            nodes.push({
                id: `commands:${app}`,
                kind: 'commands_group',
                label: name,
                description: pluralize(cmdCount, 'command', 'commands'),
                tooltip: `${app} · ${pluralize(cmdCount, 'command', 'commands')}`,
                appName: app,
                hasChildren: cmdCount > 0,
            });
        } else if (kind === 'command') {
            const origin = typeof raw.origin === 'string' ? raw.origin : '';
            const helpText = typeof raw.help === 'string' ? raw.help.trim() : '';
            const isExported = raw.isExported !== false;
            const cmdKind = typeof raw.commandKind === 'string' ? raw.commandKind : 'command';
            const cmdPath = Array.isArray(raw.commandPath)
                ? raw.commandPath.filter((p): p is string => typeof p === 'string')
                : name.split(' ').filter(Boolean);
            const rawParams = Array.isArray(raw.params) ? raw.params : [];
            const cmdName = typeof raw.commandName === 'string' && raw.commandName ? raw.commandName : name;
            const descParts: string[] = [];
            if (isSearch) {
                const originBadge =
                    origin === 'bench_cli' ? 'Bench CLI' : origin === 'installed' ? 'Installed' : 'Custom';
                descParts.push(originBadge);
                if (app && origin !== 'bench_cli') {
                    descParts.push(app);
                }
            }
            if (!isExported) {
                descParts.push('Unexported');
            }
            if (!isSearch && helpText) {
                descParts.push(helpText.length > 72 ? `${helpText.slice(0, 71)}…` : helpText);
            }
            const loc = filePath ? `${filePath}:${line ?? 1}` : '';
            const commandSpec: Record<string, unknown> = {
                name: cmdName,
                func_name: typeof raw.funcName === 'string' ? raw.funcName : cmdName,
                kind: cmdKind,
                command_path: cmdPath,
                params: rawParams,
                help: helpText || null,
                lineno: line ?? 1,
                is_exported: isExported,
                uses_site_context: Boolean(raw.usesSiteContext),
            };
            const commandId = `${origin}:${app}:${name}:${filePath ?? ''}:${line ?? 1}`;
            nodes.push({
                id: `command:${app}/${origin}/${name}/${filePath ?? ''}:${line ?? 1}`,
                kind: 'command',
                label: name,
                description: descParts.length > 0 ? descParts.join(' · ') : undefined,
                tooltip: [`bench ${name}`, helpText || undefined, loc || undefined].filter(Boolean).join('\n'),
                appName: app,
                appKind: origin === 'installed' ? 'installed' : 'custom',
                filePath,
                line: line ?? 1,
                commandId,
                commandSpec,
                hasChildren: false,
            });
        } else if (kind === 'module') {
            const dtCount = Number(raw.doctypeCount ?? 0);
            const repCount = Number(raw.reportCount ?? 0);
            const parts: string[] = [];
            if (browseCategory !== 'report' && dtCount > 0) {
                parts.push(`${dtCount} DT`);
            }
            if (browseCategory !== 'doctype' && repCount > 0) {
                parts.push(`${repCount} rpt`);
            }
            const desc = parts.length > 0 ? parts.join(' · ') : `${dtCount} DT · ${repCount} rpt`;
            nodes.push({
                id: `module:${app}/${name}`,
                kind: 'module',
                label: name,
                description: desc,
                tooltip: `${app} / ${name}\n${dtCount} DocTypes · ${repCount} Reports`,
                appName: app,
                moduleName: name,
                hasChildren:
                    browseCategory === 'doctype'
                        ? dtCount > 0
                        : browseCategory === 'report'
                          ? repCount > 0
                          : dtCount > 0 || repCount > 0,
            });
        } else if (kind === 'report') {
            const repType = typeof raw.reportType === 'string' && raw.reportType ? raw.reportType : 'Report';
            const shortType = repType === 'Query Report' ? 'SQL' : repType === 'Script Report' ? 'Script' : repType;
            const desc = isSearch
                ? [app, mod, shortType].filter(Boolean).join(' · ')
                : mod && !dirPath
                  ? `${mod} · ${repType}`
                  : shortType;
            nodes.push({
                id: `report:${app}/${mod ?? ''}/${name}`,
                kind: 'report',
                label: name,
                description: desc,
                tooltip: `${name} (${repType})\n${[app, mod].filter(Boolean).join(' · ')}`,
                appName: app,
                moduleName: mod,
                dirPath,
                jsonPath,
                filePath,
                hasChildren: false,
            });
        } else if (kind === 'file') {
            const labelDesc = typeof raw.label === 'string' ? raw.label : undefined;
            nodes.push({
                id: `file:${filePath ?? `${app}/${name}`}`,
                kind: 'file',
                label: name,
                description: labelDesc,
                tooltip: filePath ? `${labelDesc ?? name}\n${filePath}` : labelDesc,
                appName: app,
                moduleName: mod,
                dirPath,
                filePath,
                line: line ?? 1,
                hasChildren: false,
            });
        } else if (kind === 'hook_entry') {
            const hookName = typeof raw.hookName === 'string' ? raw.hookName : '';
            const target = typeof raw.target === 'string' ? raw.target : '';
            const detailKind = typeof raw.detailKind === 'string' ? raw.detailKind : 'registration';
            const entryKind: 'installed' | 'custom' | undefined =
                raw.appKind === 'installed' ? 'installed' : raw.appKind === 'custom' ? 'custom' : undefined;
            const badge =
                detailKind === 'installed_usage'
                    ? 'Installed'
                    : detailKind === 'custom_usage'
                      ? 'Custom'
                      : detailKind === 'opaque'
                        ? 'Dynamic'
                        : undefined;
            const cronExpr = typeof raw.cronExpr === 'string' ? raw.cronExpr : '';
            const cronDesc = typeof raw.cronDescription === 'string' ? raw.cronDescription : '';
            const cronValid = typeof raw.cronValid === 'boolean' ? raw.cronValid : undefined;
            const cronError = typeof raw.cronError === 'string' ? raw.cronError : '';
            const nextRuns = Array.isArray(raw.nextRunsUtc)
                ? raw.nextRunsUtc.filter((s): s is string => typeof s === 'string')
                : [];
            const isScheduler = hookName === 'scheduler_events';
            const descParts = isScheduler
                ? [cronValid === false ? 'Invalid cron' : undefined, target].filter(Boolean)
                : [badge, cronValid === false ? 'Invalid cron' : cronDesc || undefined, target].filter(Boolean);
            const loc = filePath ? `${filePath}:${line ?? 1}` : '';
            const tipLines = isScheduler
                ? [
                      target || name,
                      cronDesc ? `Schedule: ${cronDesc}${cronExpr ? ` (${cronExpr})` : ''}` : undefined,
                      cronError ? `Error: ${cronError}` : undefined,
                      nextRuns.length > 0
                          ? `Next runs (UTC):\n${nextRuns.map((r) => `  • ${r}`).join('\n')}`
                          : undefined,
                      loc || undefined,
                  ]
                : [name, cronDesc || undefined, cronError ? `Error: ${cronError}` : undefined, target, loc];
            nodes.push({
                id: `hook_entry:${app}/${hookName}/${filePath ?? ''}:${line ?? 1}/${name}/${target}`,
                kind: 'hook_entry',
                label: name,
                description: descParts.length > 0 ? descParts.join(' · ') : undefined,
                tooltip: tipLines.filter(Boolean).join('\n'),
                appName: app,
                appKind: entryKind,
                hookName,
                targetCallable: isScheduler && target ? target : undefined,
                detailKind: cronValid === false ? 'invalid_cron' : detailKind,
                filePath,
                line: line ?? 1,
                hasChildren: false,
            });
        } else if (kind === 'hook') {
            const expandable = Boolean(raw.hasChildren);
            const entryCount = typeof raw.entryCount === 'number' ? raw.entryCount : 0;
            const customUsageCount = typeof raw.customUsageCount === 'number' ? raw.customUsageCount : 0;
            const installedUsageCount = typeof raw.installedUsageCount === 'number' ? raw.installedUsageCount : 0;
            const inferredType =
                typeof raw.inferredType === 'string' && raw.inferredType ? raw.inferredType : undefined;
            const appKind: 'installed' | 'custom' | undefined =
                raw.appKind === 'installed' ? 'installed' : raw.appKind === 'custom' ? 'custom' : undefined;

            let desc: string;
            if (expandable || entryCount > 0) {
                const parts: string[] = [];
                if (isSearch && app) {
                    parts.push(app);
                }
                if (inferredType) {
                    parts.push(inferredType);
                }
                if (customUsageCount > 0) {
                    parts.push(`Custom ${customUsageCount}`);
                }
                if (installedUsageCount > 0) {
                    parts.push(`Installed ${installedUsageCount}`);
                }
                parts.push(pluralize(entryCount, 'entry', 'entries'));
                desc = parts.join(' · ');
            } else {
                desc = ['Hook', app, mod].filter(Boolean).join(' · ');
            }

            const loc = filePath ? `${filePath}:${line ?? 1}` : '';
            nodes.push({
                id: expandable ? `hook:${app}/${name}` : `hook:${app}/${name}/${filePath ?? ''}:${line ?? 1}`,
                kind: 'hook',
                label: name,
                description: desc,
                tooltip: [
                    `${name}${appKind ? ` (${appKind === 'installed' ? 'Installed' : 'Custom'})` : ''}`,
                    entryCount > 0 ? pluralize(entryCount, 'location', 'locations') : undefined,
                    loc || undefined,
                ]
                    .filter(Boolean)
                    .join('\n'),
                appName: app,
                appKind,
                hookName: name,
                moduleName: mod,
                dirPath,
                filePath,
                line: line ?? 1,
                hasChildren: expandable,
            });
        } else if (kind === 'symbol' || kind === 'endpoint') {
            const badge = kind === 'endpoint' ? 'Endpoint' : 'Symbol';
            nodes.push({
                id: `${kind}:${app}/${name}/${filePath ?? ''}:${line ?? 1}`,
                kind,
                label: name,
                description: [badge, app, mod].filter(Boolean).join(' · '),
                tooltip: [name, `${badge} · ${app}`, filePath ? `${filePath}:${line ?? 1}` : undefined]
                    .filter(Boolean)
                    .join('\n'),
                appName: app,
                moduleName: mod,
                dirPath,
                filePath,
                line: line ?? 1,
                hasChildren: false,
            });
        } else if (kind === 'field') {
            const isRuntime = raw.isRuntime === true;
            const fieldtype = typeof raw.fieldtype === 'string' ? raw.fieldtype : '';
            const options = typeof raw.options === 'string' ? raw.options : '';
            const labelText = typeof raw.label === 'string' ? raw.label : '';
            const dtName = typeof raw.doctype === 'string' ? raw.doctype : '';
            const reqd = Boolean(raw.reqd);
            const source = typeof raw.source === 'string' ? raw.source : 'base';
            const isCustom = Boolean(raw.isCustom) || source.startsWith('custom_field:');
            const rawSourceApp = typeof raw.sourceApp === 'string' ? raw.sourceApp : '';
            const sourceApp =
                rawSourceApp ||
                (source.includes(':') ? source.split('+', 1)[0].split(':', 2)[1] : undefined) ||
                undefined;

            const baseDesc = isRuntime
                ? 'Runtime · controller __init__'
                : options
                  ? `${fieldtype} → ${options}`
                  : dtName && !fieldtype
                    ? `Field · ${dtName}`
                    : fieldtype;
            const descParts: string[] = [];
            if (isSearch && dtName && (fieldtype || isRuntime)) {
                descParts.push(dtName);
            }
            if (baseDesc) {
                descParts.push(baseDesc);
            }
            if (reqd) {
                descParts.push('*');
            }
            if (isCustom) {
                descParts.push(sourceApp ? `Custom · ${sourceApp}` : 'Custom');
            }

            const tipParts = isRuntime
                ? [
                      `${name} (Runtime-only controller attribute, not a database column)`,
                      dtName ? `DocType: ${dtName}` : undefined,
                  ].filter(Boolean)
                : [
                      `${labelText || name} (${fieldtype || 'Field'}${options ? ` → ${options}` : ''})`,
                      reqd ? 'Required' : undefined,
                      isCustom ? `Custom Field (${sourceApp ?? 'app'})` : undefined,
                      dtName ? `DocType: ${dtName}` : undefined,
                  ].filter(Boolean);

            nodes.push({
                id: `${isRuntime ? 'runtime-field' : 'field'}:${app}/${mod ?? ''}/${dtName}/${name}`,
                kind: 'field',
                label: name,
                description: descParts.join(' · ') || undefined,
                tooltip: tipParts.join('\n'),
                appName: app,
                moduleName: mod,
                doctypeName: dtName,
                fieldtype: fieldtype || undefined,
                reqd,
                isCustom,
                sourceApp,
                dirPath,
                filePath,
                line,
                isRuntime,
                hasChildren: false,
            });
        } else {
            const isSingle = Boolean(raw.isSingle);
            const isChildTable = Boolean(raw.isChildTable);
            const hasFieldCount = typeof raw.fieldCount === 'number';
            const fieldCount = Number(raw.fieldCount ?? 1);
            const dtDesc = typeof raw.description === 'string' ? raw.description : '';
            const descParts: string[] = [];
            if (isSingle) {
                descParts.push('Single');
            } else if (isChildTable) {
                descParts.push('Child Table');
            }
            if (isSearch && mod) {
                descParts.push(`${app} · ${mod}`);
            } else if (hasFieldCount) {
                descParts.push(pluralize(fieldCount, 'field', 'fields'));
            } else if (!isSingle && !isChildTable && mod) {
                descParts.push(`${app} · ${mod}`);
            }
            const tipLines = [
                `${name}${isSingle ? ' (Single)' : isChildTable ? ' (Child Table)' : ''}`,
                [app, mod, hasFieldCount ? pluralize(fieldCount, 'field', 'fields') : undefined]
                    .filter(Boolean)
                    .join(' · '),
                dtDesc || undefined,
            ].filter(Boolean);
            nodes.push({
                id: `doctype:${app}/${mod ?? ''}/${name}`,
                kind: 'doctype',
                label: name,
                description: descParts.length > 0 ? descParts.join(' · ') : undefined,
                tooltip: tipLines.join('\n'),
                appName: app,
                moduleName: mod,
                doctypeName: name,
                dirPath,
                jsonPath,
                filePath,
                issingle: isSingle,
                istable: isChildTable,
                hasChildren: fieldCount > 0 || Boolean(dirPath),
            });
        }
    }
    return nodes;
}

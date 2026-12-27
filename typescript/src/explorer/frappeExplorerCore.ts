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
    'app' | 'module' | 'doctype' | 'report' | 'field' | 'symbol' | 'endpoint' | 'hook' | 'file' | 'more';

export type ExplorerSearchCategory = 'all' | 'doctype' | 'field' | 'symbol' | 'endpoint' | 'hook' | 'report';

export interface ExplorerTreeNode {
    id: string;
    kind: ExplorerItemKind;
    label: string;
    description?: string;
    appName: string;
    moduleName?: string;
    doctypeName?: string;
    dirPath?: string;
    jsonPath?: string;
    filePath?: string;
    line?: number;
    issingle?: boolean;
    istable?: boolean;
    hasChildren: boolean;
    nextCursor?: string;
    parentKey?: string;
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

export function mapPaginatedItemsToTreeNodes(items: ReadonlyArray<Record<string, unknown>>): ExplorerTreeNode[] {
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
            nodes.push({
                id: `app:${name}`,
                kind: 'app',
                label: name,
                description: version,
                appName: name,
                dirPath,
                hasChildren: true,
            });
        } else if (kind === 'module') {
            const dtCount = Number(raw.doctypeCount ?? 0);
            const repCount = Number(raw.reportCount ?? 0);
            nodes.push({
                id: `module:${app}/${name}`,
                kind: 'module',
                label: name,
                description: `${dtCount} DT · ${repCount} Rep`,
                appName: app,
                moduleName: name,
                hasChildren: dtCount > 0 || repCount > 0,
            });
        } else if (kind === 'report') {
            const repType = typeof raw.reportType === 'string' && raw.reportType ? raw.reportType : 'Report';
            nodes.push({
                id: `report:${app}/${mod ?? ''}/${name}`,
                kind: 'report',
                label: name,
                description: mod ? `${mod} · ${repType}` : repType,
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
                appName: app,
                moduleName: mod,
                dirPath,
                filePath,
                line: line ?? 1,
                hasChildren: false,
            });
        } else if (kind === 'symbol' || kind === 'endpoint' || kind === 'hook') {
            const badge = kind === 'endpoint' ? 'Endpoint' : kind === 'hook' ? 'Hook' : 'Symbol';
            nodes.push({
                id: `${kind}:${app}/${name}/${filePath ?? ''}:${line ?? 1}`,
                kind,
                label: name,
                description: [badge, app, mod].filter(Boolean).join(' · '),
                appName: app,
                moduleName: mod,
                dirPath,
                filePath,
                line: line ?? 1,
                hasChildren: false,
            });
        } else if (kind === 'field') {
            const fieldtype = typeof raw.fieldtype === 'string' ? raw.fieldtype : '';
            const options = typeof raw.options === 'string' ? raw.options : '';
            const dtName = typeof raw.doctype === 'string' ? raw.doctype : '';
            const desc = options ? `${fieldtype} → ${options}` : dtName && !fieldtype ? `Field · ${dtName}` : fieldtype;
            nodes.push({
                id: `field:${app}/${mod ?? ''}/${dtName}/${name}`,
                kind: 'field',
                label: name,
                description: desc,
                appName: app,
                moduleName: mod,
                doctypeName: dtName,
                dirPath,
                filePath,
                line,
                hasChildren: false,
            });
        } else {
            const isSingle = Boolean(raw.isSingle);
            const isChildTable = Boolean(raw.isChildTable);
            const fieldCount = Number(raw.fieldCount ?? 1);
            nodes.push({
                id: `doctype:${app}/${mod ?? ''}/${name}`,
                kind: 'doctype',
                label: name,
                description: isSingle ? 'Single' : isChildTable ? 'Child Table' : mod ? `${app} · ${mod}` : undefined,
                appName: app,
                moduleName: mod,
                doctypeName: name,
                dirPath,
                jsonPath,
                filePath,
                issingle: isSingle,
                istable: isChildTable,
                hasChildren: fieldCount > 0,
            });
        }
    }
    return nodes;
}

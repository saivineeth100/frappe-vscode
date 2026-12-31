/**
 * Browser-safe protocol, types, enums, and pure filtering helpers for the
 * 5-Tab DocType Inspector React webview (F063).
 * Zero `vscode` or Node built-in imports.
 */

export const InspectorTab = {
    Fields: 'fields',
    Hooks: 'hooks',
    Files: 'files',
    Tests: 'tests',
    Graph: 'graph',
} as const;
export type InspectorTabId = (typeof InspectorTab)[keyof typeof InspectorTab];

export const FieldFilterMode = {
    Effective: 'effective',
    Base: 'base',
    Custom: 'custom',
} as const;
export type FieldFilterMode = (typeof FieldFilterMode)[keyof typeof FieldFilterMode];

export const FIELD_PAGE_SIZE = 80;

export const INSPECTOR_ALLOWED_MESSAGES: ReadonlySet<string> = new Set<string>([
    'ready',
    'compareSiteMetadata',
    'openFile',
    'openInDesk',
    'revealTests',
    'showDocTypeGraph',
    'openDocTypeInspector',
]);

export interface DocTypeInspectorField {
    readonly fieldname: string;
    readonly fieldtype: string;
    readonly label: string;
    readonly options: string;
    readonly reqd: boolean;
    readonly is_custom: boolean;
    readonly is_runtime?: boolean;
    readonly runtime_source?: string;
    readonly file_path?: string;
    readonly line?: number;
    readonly source_app: string;
}

export interface DocTypeInspectorPayload {
    readonly doctype: string;
    readonly app_name: string;
    readonly module: string;
    readonly istable?: boolean;
    readonly issingle?: boolean;
    readonly is_submittable?: boolean;
    readonly read_only_static: boolean;
    readonly tabs: {
        readonly fields: DocTypeInspectorField[];
        readonly property_overrides: number;
        readonly hooks: {
            readonly doc_events: Array<Record<string, unknown>>;
            readonly override_doctype_class: Array<Record<string, unknown>>;
            readonly extend_doctype_class?: Array<Record<string, unknown>>;
            readonly workflow?: Array<Record<string, unknown>>;
            readonly client_scripts: Array<Record<string, unknown>>;
            readonly permission_hooks: Array<Record<string, unknown>>;
            readonly has_ambiguous_chain: boolean;
        };
        readonly files: Array<{ readonly label: string; readonly path: string }>;
        readonly tests: Array<{ readonly label: string; readonly path: string; readonly status?: string }>;
        readonly graph: {
            readonly root: string;
            readonly nodes: Array<{ readonly id: string; readonly app: string; readonly module: string }>;
            readonly edges: Array<{
                readonly from: string;
                readonly to: string;
                readonly fieldname: string;
                readonly fieldtype: string;
                readonly direction?: 'incoming' | 'outgoing';
            }>;
            readonly incoming?: Array<{
                readonly from: string;
                readonly fieldname: string;
                readonly fieldtype: string;
            }>;
            readonly truncated: boolean;
        };
    };
}

export interface TokenizedInspectorField {
    readonly fieldname: string;
    readonly fieldtype: string;
    readonly label: string;
    readonly options: string;
    readonly reqd: boolean;
    readonly isCustom: boolean;
    readonly isRuntime: boolean;
    readonly runtimeSource?: string;
    readonly openToken?: string;
    readonly line?: number;
    readonly sourceApp: string;
}

export interface TokenizedHookEntry {
    readonly app: string;
    readonly event: string;
    readonly target: string;
    readonly openToken?: string;
    readonly line?: number;
}

export interface TokenizedFileEntry {
    readonly label: string;
    readonly displayPath: string;
    readonly extension: string;
    readonly openToken?: string;
}

export interface TokenizedTestEntry {
    readonly label: string;
    readonly displayPath: string;
    readonly status: string;
    readonly openToken?: string;
}

export interface TokenizedDocTypeInspectorPayload {
    readonly doctype: string;
    readonly appName: string;
    readonly module: string;
    readonly isTable: boolean;
    readonly isSingle: boolean;
    readonly isSubmittable: boolean;
    readonly readOnlyStatic: boolean;
    readonly tabs: {
        readonly fields: readonly TokenizedInspectorField[];
        readonly propertyOverrides: number;
        readonly hooks: {
            readonly docEvents: readonly TokenizedHookEntry[];
            readonly overrideDocTypeClass: readonly TokenizedHookEntry[];
            readonly extendDocTypeClass: readonly TokenizedHookEntry[];
            readonly workflow: readonly TokenizedHookEntry[];
            readonly clientScripts: readonly TokenizedHookEntry[];
            readonly permissionHooks: readonly TokenizedHookEntry[];
            readonly hasAmbiguousChain: boolean;
        };
        readonly files: readonly TokenizedFileEntry[];
        readonly tests: readonly TokenizedTestEntry[];
        readonly graph: {
            readonly root: string;
            readonly nodes: ReadonlyArray<{ readonly id: string; readonly app: string; readonly module: string }>;
            readonly edges: ReadonlyArray<{
                readonly from: string;
                readonly to: string;
                readonly fieldname: string;
                readonly fieldtype: string;
                readonly direction?: 'incoming' | 'outgoing';
            }>;
            readonly incoming: ReadonlyArray<{
                readonly from: string;
                readonly fieldname: string;
                readonly fieldtype: string;
            }>;
            readonly truncated: boolean;
        };
    };
}

export interface InspectorFieldFilters {
    readonly mode: FieldFilterMode;
    readonly query: string;
    readonly requiredOnly: boolean;
    readonly fieldtype: string;
}

export function filterInspectorFields(
    fields: readonly TokenizedInspectorField[],
    filters: InspectorFieldFilters,
): TokenizedInspectorField[] {
    const q = filters.query.trim().toLowerCase();
    return fields.filter((f) => {
        if (filters.mode === FieldFilterMode.Base && f.isCustom) {
            return false;
        }
        if (filters.mode === FieldFilterMode.Custom && !f.isCustom) {
            return false;
        }
        if (filters.requiredOnly && !f.reqd) {
            return false;
        }
        if (filters.fieldtype && f.fieldtype !== filters.fieldtype) {
            return false;
        }
        if (!q) {
            return true;
        }
        const hay = `${f.fieldname} ${f.label} ${f.fieldtype} ${f.options} ${f.sourceApp}`.toLowerCase();
        return hay.includes(q);
    });
}

export type InspectorWebviewAction =
    | { readonly type: 'compareSiteMetadata'; readonly doctype: string }
    | { readonly type: 'showDocTypeGraph'; readonly doctype: string }
    | { readonly type: 'openInDesk'; readonly doctype: string }
    | { readonly type: 'revealTests'; readonly doctype: string }
    | { readonly type: 'openDocTypeInspector'; readonly doctype: string }
    | { readonly type: 'openFile'; readonly token: string };

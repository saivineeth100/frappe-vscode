import {
    INSPECTOR_ALLOWED_MESSAGES,
    InspectorTab,
    type DocTypeInspectorPayload,
    type InspectorTabId,
    type TokenizedDocTypeInspectorPayload,
    type TokenizedHookEntry,
} from './doctype_inspector/protocol';
import { buildStrictCsp } from './webview_session';
import { renderReactWebviewHtml, WebviewKind, type ReactWebviewAssets } from './webview_shell_html';

export { INSPECTOR_ALLOWED_MESSAGES, InspectorTab, type DocTypeInspectorPayload, type InspectorTabId };
export type { TokenizedDocTypeInspectorPayload };

export type InspectorPathTokenizer = (filePath: string, line?: number) => string;

function extractExtension(filePath: string): string {
    const match = /\.([A-Za-z0-9]+)$/.exec(filePath);
    return match ? match[1].toUpperCase() : 'FILE';
}

function tokenizeHookEntries(
    entries: ReadonlyArray<Record<string, unknown>> | undefined,
    tokenForPath?: InspectorPathTokenizer,
): TokenizedHookEntry[] {
    if (!entries || entries.length === 0) {
        return [];
    }
    return entries.map((e) => {
        const file = typeof e.file === 'string' ? e.file : '';
        const line = typeof e.line === 'number' && Number.isFinite(e.line) ? e.line : undefined;
        const target = String(e.target ?? e.handler ?? e.value ?? file ?? '');
        const app = String(e.app ?? e.app_name ?? '');
        const event = String(e.event ?? e.hook ?? '');
        return {
            app,
            event,
            target: target || JSON.stringify(e),
            ...(file && tokenForPath ? { openToken: tokenForPath(file, line) } : {}),
            ...(line !== undefined ? { line } : {}),
        };
    });
}

/**
 * Convert raw LSP `DocTypeInspectorPayload` into a webview-safe tokenized DTO
 * where every clickable file path is replaced with an opaque host navigation token.
 */
export function tokenizeInspectorPayload(
    payload: DocTypeInspectorPayload,
    tokenForPath?: InspectorPathTokenizer,
): TokenizedDocTypeInspectorPayload {
    const fields = payload.tabs.fields.map((f) => ({
        fieldname: f.fieldname,
        fieldtype: f.fieldtype,
        label: f.label,
        options: f.options,
        reqd: Boolean(f.reqd),
        isCustom: Boolean(f.is_custom),
        isRuntime: Boolean(f.is_runtime),
        ...(f.runtime_source ? { runtimeSource: f.runtime_source } : {}),
        ...(f.file_path && tokenForPath ? { openToken: tokenForPath(f.file_path, f.line) } : {}),
        ...(typeof f.line === 'number' ? { line: f.line } : {}),
        sourceApp: f.source_app,
    }));

    const files = payload.tabs.files.map((f) => ({
        label: f.label,
        displayPath: f.path,
        extension: extractExtension(f.path),
        ...(tokenForPath ? { openToken: tokenForPath(f.path) } : {}),
    }));

    const tests = payload.tabs.tests.map((t) => ({
        label: t.label,
        displayPath: t.path,
        status: t.status ?? 'discovered',
        ...(tokenForPath ? { openToken: tokenForPath(t.path) } : {}),
    }));

    return {
        doctype: payload.doctype,
        appName: payload.app_name,
        module: payload.module,
        isTable: Boolean(payload.istable),
        isSingle: Boolean(payload.issingle),
        isSubmittable: Boolean(payload.is_submittable),
        readOnlyStatic: Boolean(payload.read_only_static),
        tabs: {
            fields,
            propertyOverrides: payload.tabs.property_overrides,
            hooks: {
                docEvents: tokenizeHookEntries(payload.tabs.hooks.doc_events, tokenForPath),
                overrideDocTypeClass: tokenizeHookEntries(payload.tabs.hooks.override_doctype_class, tokenForPath),
                extendDocTypeClass: tokenizeHookEntries(payload.tabs.hooks.extend_doctype_class, tokenForPath),
                workflow: tokenizeHookEntries(payload.tabs.hooks.workflow, tokenForPath),
                clientScripts: tokenizeHookEntries(payload.tabs.hooks.client_scripts, tokenForPath),
                permissionHooks: tokenizeHookEntries(payload.tabs.hooks.permission_hooks, tokenForPath),
                hasAmbiguousChain: Boolean(payload.tabs.hooks.has_ambiguous_chain),
            },
            files,
            tests,
            graph: {
                root: payload.tabs.graph.root,
                nodes: payload.tabs.graph.nodes,
                edges: payload.tabs.graph.edges,
                incoming: payload.tabs.graph.incoming ?? [],
                truncated: Boolean(payload.tabs.graph.truncated),
            },
        },
    };
}

/**
 * Pure HTML shell renderer for the React-powered 5-Tab DocType Inspector (F063).
 * Uses strict nonce CSP, active-chunk preload, and `retainContextWhenHidden: false`.
 */
export function renderDocTypeInspectorHtml(
    payload: Pick<DocTypeInspectorPayload, 'doctype'>,
    cspSource = 'vscode-webview:',
    activeTab: InspectorTabId = InspectorTab.Fields,
    options?: {
        readonly security?: { readonly csp: string; readonly nonce: string };
        readonly assets?: ReactWebviewAssets;
    },
): string {
    const security = options?.security ?? buildStrictCsp(cspSource);
    return renderReactWebviewHtml({
        viewKind: WebviewKind.DocTypeInspector,
        title: `DocType Inspector - ${payload.doctype}`,
        loadingMessage: `Loading DocType Inspector for ${payload.doctype}…`,
        security,
        assets: options?.assets,
        rootDataAttrs: {
            'initial-tab': activeTab,
        },
    });
}

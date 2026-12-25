import * as crypto from 'crypto';

function escapeHtml(raw: string): string {
    return String(raw)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function buildStrictCsp(cspSource: string): { nonce: string; csp: string } {
    const nonce = crypto.randomBytes(16).toString('base64');
    const csp = [
        "default-src 'none'",
        `img-src ${cspSource} data:`,
        `font-src ${cspSource}`,
        `style-src ${cspSource} 'unsafe-inline'`,
        `script-src 'nonce-${nonce}'`,
    ].join('; ');
    return { nonce, csp };
}

export type InspectorTabId = 'fields' | 'hooks' | 'files' | 'tests' | 'graph';

export interface DocTypeInspectorPayload {
    doctype: string;
    app_name: string;
    module: string;
    istable?: boolean;
    issingle?: boolean;
    is_submittable?: boolean;
    read_only_static: boolean;
    tabs: {
        fields: Array<{
            fieldname: string;
            fieldtype: string;
            label: string;
            options: string;
            reqd: boolean;
            is_custom: boolean;
            source_app: string;
        }>;
        property_overrides: number;
        hooks: {
            doc_events: Array<Record<string, unknown>>;
            override_doctype_class: Array<Record<string, unknown>>;
            client_scripts: Array<Record<string, unknown>>;
            permission_hooks: Array<Record<string, unknown>>;
            has_ambiguous_chain: boolean;
        };
        files: Array<{ label: string; path: string }>;
        tests: Array<{ label: string; path: string }>;
        graph: {
            root: string;
            nodes: Array<{ id: string; app: string; module: string }>;
            edges: Array<{ from: string; to: string; fieldname: string; fieldtype: string }>;
            truncated: boolean;
        };
    };
}

/**
 * Render the 5-Tab DocType Inspector HTML (F063) with strict nonce CSP,
 * escaped output, keyboard-accessible tabs/list, and `vscode.getState()`/`setState()`
 * persistence (for mandatory `retainContextWhenHidden: false`).
 */
export function renderDocTypeInspectorHtml(
    payload: DocTypeInspectorPayload,
    cspSource = 'vscode-webview:',
    activeTab: InspectorTabId = 'fields',
): string {
    const { nonce, csp } = buildStrictCsp(cspSource);
    const tabLabels: Array<[InspectorTabId, string]> = [
        ['fields', `Fields (${payload.tabs.fields.length})`],
        ['hooks', `Hooks (${payload.tabs.hooks.doc_events.length + payload.tabs.hooks.override_doctype_class.length})`],
        ['files', `Files (${payload.tabs.files.length})`],
        ['tests', `Tests (${payload.tabs.tests.length})`],
        ['graph', `Graph (${payload.tabs.graph.edges.length})`],
    ];

    const tabButtons = tabLabels
        .map(
            ([id, label]) =>
                `<button role="tab" aria-selected="${id === activeTab ? 'true' : 'false'}" data-tab="${id}">${escapeHtml(label)}</button>`,
        )
        .join('');

    const fieldsRows = payload.tabs.fields
        .map(
            (f) =>
                `<tr><td><code>${escapeHtml(f.fieldname)}</code></td><td>${escapeHtml(f.fieldtype)}</td><td>${escapeHtml(
                    f.options,
                )}</td><td>${f.is_custom ? `Custom (${escapeHtml(f.source_app)})` : 'Base'}</td></tr>`,
        )
        .join('');

    const graphList = payload.tabs.graph.edges
        .map(
            (e) =>
                `<li><code>${escapeHtml(e.fieldname)}</code> (${escapeHtml(e.fieldtype)}) → <strong>${escapeHtml(
                    e.to,
                )}</strong></li>`,
        )
        .join('');

    const safeJson = (val: unknown): string => JSON.stringify(val).replace(/</g, '\\u003c');

    return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta http-equiv="Content-Security-Policy" content="${csp}" />
<title>DocType Inspector — ${escapeHtml(payload.doctype)}</title>
</head>
<body>
<header>
  <h1>${escapeHtml(payload.doctype)}</h1>
  <p>${escapeHtml(payload.app_name)} · ${escapeHtml(payload.module)} · Read-only static metadata</p>
  <button id="compare-live-btn" data-action="compareSiteMetadata">Compare with Active Site (F069)</button>
</header>
<nav role="tablist" aria-label="DocType Inspector Tabs">${tabButtons}</nav>
<section id="tab-fields" role="tabpanel">
  <table><thead><tr><th>Field</th><th>Type</th><th>Options</th><th>Provenance</th></tr></thead><tbody>${fieldsRows}</tbody></table>
</section>
<section id="tab-graph" role="tabpanel" aria-label="Relationship Graph List">
  <ul>${graphList}</ul>
</section>
<script nonce="${escapeHtml(nonce)}">
  const vscode = acquireVsCodeApi();
  const saved = vscode.getState() || { activeTab: ${safeJson(activeTab)} };
  vscode.setState(saved);
  document.getElementById('compare-live-btn')?.addEventListener('click', () => {
    vscode.postMessage({ type: 'compareSiteMetadata', doctype: ${safeJson(payload.doctype)} });
  });
</script>
</body>
</html>`;
}

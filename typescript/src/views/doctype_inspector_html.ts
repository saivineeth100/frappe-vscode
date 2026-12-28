import { buildStrictCsp, escapeHtml } from './webview_session';

export type InspectorTabId = 'fields' | 'hooks' | 'files' | 'tests' | 'graph';

export const INSPECTOR_ALLOWED_MESSAGES: ReadonlySet<string> = new Set<string>([
    'compareSiteMetadata',
    'openFile',
    'openInDesk',
    'revealTests',
    'showDocTypeGraph',
]);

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
            is_runtime?: boolean;
            runtime_source?: string;
            file_path?: string;
            line?: number;
            source_app: string;
        }>;
        property_overrides: number;
        hooks: {
            doc_events: Array<Record<string, unknown>>;
            override_doctype_class: Array<Record<string, unknown>>;
            extend_doctype_class?: Array<Record<string, unknown>>;
            workflow?: Array<Record<string, unknown>>;
            client_scripts: Array<Record<string, unknown>>;
            permission_hooks: Array<Record<string, unknown>>;
            has_ambiguous_chain: boolean;
        };
        files: Array<{ label: string; path: string }>;
        tests: Array<{ label: string; path: string; status?: string }>;
        graph: {
            root: string;
            nodes: Array<{ id: string; app: string; module: string }>;
            edges: Array<{
                from: string;
                to: string;
                fieldname: string;
                fieldtype: string;
                direction?: 'incoming' | 'outgoing';
            }>;
            incoming?: Array<{ from: string; fieldname: string; fieldtype: string }>;
            truncated: boolean;
        };
    };
}

function renderOpenButton(
    label: string,
    filePath: string,
    tokenForPath?: (p: string) => string,
    extraHtml = '',
): string {
    if (tokenForPath) {
        const tok = tokenForPath(filePath);
        return `<button type="button" class="link-btn" data-open-token="${escapeHtml(tok)}">${label}${extraHtml}</button>`;
    }
    return `<button type="button" class="link-btn" data-open-file="${escapeHtml(filePath)}">${label}${extraHtml}</button>`;
}

function renderHookList(
    entries: ReadonlyArray<Record<string, unknown>>,
    emptyText: string,
    tokenForPath?: (p: string) => string,
): string {
    if (!entries.length) {
        return `<p class="muted">${escapeHtml(emptyText)}</p>`;
    }
    const items = entries
        .map((e) => {
            const target = String(e.target ?? e.handler ?? e.value ?? e.file ?? '');
            const app = String(e.app ?? e.app_name ?? '');
            const event = String(e.event ?? e.hook ?? '');
            const file = String(e.file ?? '');
            const label = [app, event, target].filter(Boolean).join(' · ');
            if (file) {
                return `<li>${renderOpenButton(escapeHtml(label || file), file, tokenForPath)}</li>`;
            }
            return `<li><code>${escapeHtml(label || JSON.stringify(e))}</code></li>`;
        })
        .join('');
    return `<ul>${items}</ul>`;
}

/**
 * Render the 5-Tab DocType Inspector HTML (F063) with strict nonce CSP,
 * escaped output, all 5 accessible tab panels (Fields with Search + Base/Effective/Compare,
 * Hooks including extend_doctype_class/workflow, Files, Tests with Reveal, Graph with
 * incoming/outgoing/Dynamic Link), click + keyboard tab switching, opaque navigation tokens,
 * and `vscode.getState()`/`setState()` persistence (`retainContextWhenHidden: false`).
 */
export function renderDocTypeInspectorHtml(
    payload: DocTypeInspectorPayload,
    cspSource = 'vscode-webview:',
    activeTab: InspectorTabId = 'fields',
    options?: { tokenForPath?: (filePath: string) => string },
): string {
    const { nonce, csp } = buildStrictCsp(cspSource);
    const tokenForPath = options?.tokenForPath;
    const extendClass = payload.tabs.hooks.extend_doctype_class ?? [];
    const workflows = payload.tabs.hooks.workflow ?? [];
    const totalHooks =
        payload.tabs.hooks.doc_events.length +
        payload.tabs.hooks.override_doctype_class.length +
        extendClass.length +
        workflows.length +
        payload.tabs.hooks.client_scripts.length +
        payload.tabs.hooks.permission_hooks.length;

    const incomingEdges = payload.tabs.graph.incoming ?? [];
    const totalGraphEdges = payload.tabs.graph.edges.length + incomingEdges.length;

    const tabLabels: Array<[InspectorTabId, string]> = [
        ['fields', `Fields (${payload.tabs.fields.length})`],
        ['hooks', `Hooks (${totalHooks})`],
        ['files', `Files (${payload.tabs.files.length})`],
        ['tests', `Tests (${payload.tabs.tests.length})`],
        ['graph', `Graph (${totalGraphEdges})`],
    ];

    const tabButtons = tabLabels
        .map(
            ([id, label]) =>
                `<button id="btn-tab-${id}" role="tab" aria-selected="${id === activeTab ? 'true' : 'false'}" aria-controls="tab-${id}" tabindex="${id === activeTab ? '0' : '-1'}" data-tab="${id}">${escapeHtml(label)}</button>`,
        )
        .join('');

    const fieldsRows = payload.tabs.fields
        .map(
            (f) =>
                `<tr data-field-row="1" data-custom="${f.is_custom ? '1' : '0'}" data-search="${escapeHtml(
                    `${f.fieldname} ${f.label} ${f.fieldtype} ${f.options} ${f.source_app}`.toLowerCase(),
                )}"><td><code>${escapeHtml(f.fieldname)}</code></td><td>${escapeHtml(f.label)}</td><td>${escapeHtml(
                    f.fieldtype,
                )}</td><td>${escapeHtml(f.options)}</td><td>${f.reqd ? 'Yes' : 'No'}</td><td>${
                    f.is_runtime
                        ? `Runtime (${escapeHtml(f.runtime_source ?? 'controller')})`
                        : f.is_custom
                          ? `Custom (${escapeHtml(f.source_app)})`
                          : 'Base'
                }</td></tr>`,
        )
        .join('');

    const quickFiles = payload.tabs.files
        .filter((f) => /\.(py|js|json)$/i.test(f.path))
        .slice(0, 3)
        .map((f) => renderOpenButton(`Open ${escapeHtml(f.label)}`, f.path, tokenForPath))
        .join(' ');

    const filesList = payload.tabs.files.length
        ? `<ul>${payload.tabs.files
              .map(
                  (f) =>
                      `<li>${renderOpenButton(
                          `<strong>${escapeHtml(f.label)}</strong>`,
                          f.path,
                          tokenForPath,
                          ` - <code>${escapeHtml(f.path)}</code>`,
                      )}</li>`,
              )
              .join('')}</ul>`
        : '<p class="muted">No DocType source files found.</p>';

    const testsList = payload.tabs.tests.length
        ? `<div class="toolbar"><button type="button" id="reveal-tests-btn">Reveal in Test Explorer</button></div><ul>${payload.tabs.tests
              .map(
                  (t) =>
                      `<li>${renderOpenButton(
                          `<strong>${escapeHtml(t.label)}</strong>`,
                          t.path,
                          tokenForPath,
                          ` - <code>${escapeHtml(t.path)}</code>`,
                      )} <span class="badge">${escapeHtml(t.status ?? 'discovered')}</span></li>`,
              )
              .join('')}</ul>`
        : '<div class="toolbar"><button type="button" id="reveal-tests-btn">Reveal in Test Explorer</button></div><p class="muted">No test modules found for this DocType.</p>';

    const outgoingItems = payload.tabs.graph.edges.map(
        (e) =>
            `<li><code>${escapeHtml(e.fieldname)}</code> (${escapeHtml(e.fieldtype)}) → <strong>${escapeHtml(
                e.to,
            )}</strong>${e.fieldtype === 'Dynamic Link' ? ' <span class="badge">Dynamic</span>' : ''}</li>`,
    );
    const incomingItems = incomingEdges.map(
        (e) =>
            `<li><strong>${escapeHtml(e.from)}</strong> → <code>${escapeHtml(e.fieldname)}</code> (${escapeHtml(
                e.fieldtype,
            )})</li>`,
    );
    const graphList = [
        '<h3>Outgoing Links &amp; Child Tables</h3>',
        outgoingItems.length
            ? `<ul>${outgoingItems.join('')}</ul>`
            : '<p class="muted">No outgoing Link or Child Table edges indexed.</p>',
        '<h3>Incoming Links</h3>',
        incomingItems.length ? `<ul>${incomingItems.join('')}</ul>` : '<p class="muted">No incoming links indexed.</p>',
    ].join('');

    const safeJson = (val: unknown): string => JSON.stringify(val).replace(/</g, '\\u003c');
    const panelHidden = (id: InspectorTabId): string => (id === activeTab ? '' : ' hidden');

    return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta http-equiv="Content-Security-Policy" content="${csp}" />
<title>DocType Inspector - ${escapeHtml(payload.doctype)}</title>
<style>
  body { font-family: var(--vscode-font-family); color: var(--vscode-foreground); padding: 12px 16px; }
  .header-actions, .toolbar { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin: 8px 0; }
  .toolbar input { background: var(--vscode-input-background); color: var(--vscode-input-foreground); border: 1px solid var(--vscode-input-border, var(--vscode-panel-border)); padding: 4px 8px; border-radius: 3px; }
  nav[role="tablist"] { display: flex; gap: 6px; border-bottom: 1px solid var(--vscode-panel-border); padding-bottom: 8px; margin: 12px 0; }
  button[role="tab"], .mode-btn { background: transparent; color: var(--vscode-foreground); border: 1px solid var(--vscode-panel-border); padding: 5px 10px; border-radius: 4px; cursor: pointer; }
  button[role="tab"][aria-selected="true"], .mode-btn.active { background: var(--vscode-button-background); color: var(--vscode-button-foreground); }
  table { width: 100%; border-collapse: collapse; font-size: 12px; }
  th, td { text-align: left; padding: 5px 8px; border-bottom: 1px solid var(--vscode-panel-border); }
  .link-btn { background: none; border: none; color: var(--vscode-textLink-foreground); cursor: pointer; padding: 2px 4px; text-align: left; }
  .link-btn:hover { text-decoration: underline; }
  .badge { font-size: 10px; padding: 1px 5px; border-radius: 3px; background: var(--vscode-badge-background); color: var(--vscode-badge-foreground); }
  .muted { opacity: 0.75; font-size: 12px; }
  .warn { color: var(--vscode-editorWarning-foreground); font-size: 12px; }
</style>
</head>
<body>
<header>
  <h1>${escapeHtml(payload.doctype)}</h1>
  <p>${escapeHtml(payload.app_name)} · ${escapeHtml(payload.module)} · Read-only static metadata (${payload.tabs.property_overrides} property overrides)</p>
  <div class="header-actions">
    <button id="compare-live-btn" data-action="compareSiteMetadata">Compare with Active Site (F069)</button>
    <button id="open-graph-btn" data-action="showDocTypeGraph">Open Interactive Graph (F070)</button>
    <button id="open-desk-btn" data-action="openInDesk">Open in Desk (F016)</button>
    ${quickFiles}
  </div>
</header>
<nav role="tablist" aria-label="DocType Inspector Tabs">${tabButtons}</nav>
<section id="tab-fields" role="tabpanel" aria-labelledby="btn-tab-fields"${panelHidden('fields')}>
  <div class="toolbar">
    <input id="field-search" type="search" placeholder="Search fields by name, label, type, or app..." aria-label="Search fields" />
    <button type="button" class="mode-btn active" data-field-mode="effective">Effective</button>
    <button type="button" class="mode-btn" data-field-mode="base">Base Only</button>
    <button type="button" class="mode-btn" data-field-mode="custom">Custom / Compare</button>
  </div>
  <table><thead><tr><th>Field</th><th>Label</th><th>Type</th><th>Options</th><th>Required</th><th>Provenance</th></tr></thead><tbody>${fieldsRows}</tbody></table>
</section>
<section id="tab-hooks" role="tabpanel" aria-labelledby="btn-tab-hooks"${panelHidden('hooks')}>
  ${payload.tabs.hooks.has_ambiguous_chain ? '<p class="warn">Warning: Multiple overrides or opaque dynamic hooks detected; execution chain may be ambiguous.</p>' : ''}
  <h3>doc_events</h3>${renderHookList(payload.tabs.hooks.doc_events, 'No doc_events registered.', tokenForPath)}
  <h3>override_doctype_class</h3>${renderHookList(payload.tabs.hooks.override_doctype_class, 'No class overrides registered.', tokenForPath)}
  <h3>extend_doctype_class / Inheritance</h3>${renderHookList(extendClass, 'No extend_doctype_class extensions registered.', tokenForPath)}
  <h3>Workflows</h3>${renderHookList(workflows, 'No static workflows indexed.', tokenForPath)}
  <h3>Client Scripts</h3>${renderHookList(payload.tabs.hooks.client_scripts, 'No client script hooks registered.', tokenForPath)}
  <h3>Permission Hooks</h3>${renderHookList(payload.tabs.hooks.permission_hooks, 'No permission hooks registered.', tokenForPath)}
</section>
<section id="tab-files" role="tabpanel" aria-labelledby="btn-tab-files"${panelHidden('files')}>
  ${filesList}
</section>
<section id="tab-tests" role="tabpanel" aria-labelledby="btn-tab-tests"${panelHidden('tests')}>
  ${testsList}
</section>
<section id="tab-graph" role="tabpanel" aria-labelledby="btn-tab-graph" aria-label="Relationship Graph List"${panelHidden('graph')}>
  ${graphList}
</section>
<script nonce="${escapeHtml(nonce)}">
  const vscode = acquireVsCodeApi();
  const tabs = Array.from(document.querySelectorAll('button[role="tab"]'));
  const panels = Array.from(document.querySelectorAll('section[role="tabpanel"]'));
  const searchInput = document.getElementById('field-search');
  const modeBtns = Array.from(document.querySelectorAll('[data-field-mode]'));
  const fieldRows = Array.from(document.querySelectorAll('tr[data-field-row]'));
  let fieldMode = 'effective';

  function applyFieldFilters() {
    const q = (searchInput?.value || '').trim().toLowerCase();
    fieldRows.forEach((tr) => {
      const isCustom = tr.getAttribute('data-custom') === '1';
      const hay = tr.getAttribute('data-search') || '';
      const modeOk = fieldMode === 'effective' || (fieldMode === 'base' ? !isCustom : isCustom);
      const searchOk = !q || hay.includes(q);
      tr.hidden = !(modeOk && searchOk);
    });
  }

  function activateTab(tabId, focusTab) {
    tabs.forEach((btn) => {
      const selected = btn.dataset.tab === tabId;
      btn.setAttribute('aria-selected', selected ? 'true' : 'false');
      btn.setAttribute('tabindex', selected ? '0' : '-1');
      if (selected && focusTab) {
        btn.focus();
      }
    });
    panels.forEach((panel) => {
      panel.hidden = panel.id !== 'tab-' + tabId;
    });
    vscode.setState({ ...(vscode.getState() || {}), activeTab: tabId, fieldMode });
  }

  const saved = vscode.getState() || { activeTab: ${safeJson(activeTab)}, fieldMode: 'effective' };
  fieldMode = saved.fieldMode || 'effective';
  modeBtns.forEach((b) => b.classList.toggle('active', b.getAttribute('data-field-mode') === fieldMode));
  applyFieldFilters();
  activateTab(saved.activeTab || ${safeJson(activeTab)}, false);

  searchInput?.addEventListener('input', applyFieldFilters);
  modeBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      fieldMode = btn.getAttribute('data-field-mode') || 'effective';
      modeBtns.forEach((b) => b.classList.toggle('active', b === btn));
      applyFieldFilters();
      vscode.setState({ ...(vscode.getState() || {}), fieldMode });
    });
  });

  tabs.forEach((btn, idx) => {
    btn.addEventListener('click', () => {
      if (btn.dataset.tab) activateTab(btn.dataset.tab, false);
    });
    btn.addEventListener('keydown', (ev) => {
      let nextIdx = -1;
      if (ev.key === 'ArrowRight') nextIdx = (idx + 1) % tabs.length;
      else if (ev.key === 'ArrowLeft') nextIdx = (idx - 1 + tabs.length) % tabs.length;
      else if (ev.key === 'Home') nextIdx = 0;
      else if (ev.key === 'End') nextIdx = tabs.length - 1;
      if (nextIdx >= 0) {
        ev.preventDefault();
        const target = tabs[nextIdx];
        if (target?.dataset.tab) activateTab(target.dataset.tab, true);
      }
    });
  });

  document.getElementById('compare-live-btn')?.addEventListener('click', () => {
    vscode.postMessage({ type: 'compareSiteMetadata', payload: { doctype: ${safeJson(payload.doctype)} } });
  });
  document.getElementById('open-graph-btn')?.addEventListener('click', () => {
    vscode.postMessage({ type: 'showDocTypeGraph', payload: { doctype: ${safeJson(payload.doctype)} } });
  });
  document.getElementById('open-desk-btn')?.addEventListener('click', () => {
    vscode.postMessage({ type: 'openInDesk', payload: { doctype: ${safeJson(payload.doctype)} } });
  });
  document.getElementById('reveal-tests-btn')?.addEventListener('click', () => {
    vscode.postMessage({ type: 'revealTests', payload: { doctype: ${safeJson(payload.doctype)} } });
  });
  document.querySelectorAll('[data-open-token]').forEach((el) => {
    el.addEventListener('click', () => {
      const token = el.getAttribute('data-open-token');
      if (token) {
        vscode.postMessage({ type: 'openFile', payload: { token } });
      }
    });
  });
  document.querySelectorAll('[data-open-file]').forEach((el) => {
    el.addEventListener('click', () => {
      const filePath = el.getAttribute('data-open-file');
      if (filePath) {
        vscode.postMessage({ type: 'openFile', payload: { path: filePath } });
      }
    });
  });
</script>
</body>
</html>`;
}

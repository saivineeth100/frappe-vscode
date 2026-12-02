import * as vscode from 'vscode';
import { FrappeApp } from '../models/FrappeApp';
import { TreeViewHelper } from '../tree_view_helper';
import { createWebviewCsp } from './webview_utils';

interface SerializedField {
    name: string;
    type: string;
    label: string;
    required: boolean;
    source?: string;
    isCustom?: boolean;
    sourceApp?: string;
}

interface SerializedDocType {
    name: string;
    path: string;
    description?: string | null;
    fields: SerializedField[];
}

interface SerializedReport {
    name: string;
    path: string;
    reportType?: string;
}

interface SerializedModule {
    name: string;
    docTypes: SerializedDocType[];
    reports: SerializedReport[];
}

interface SerializedApp {
    name: string;
    version: string;
    path: string;
    modules: SerializedModule[];
    docTypeCount: number;
    reportCount: number;
}

interface AppsWebviewPayload {
    status: 'loading' | 'ready' | 'error';
    message?: string;
    apps: SerializedApp[];
}

export class FrappeAppsWebviewProvider implements vscode.WebviewViewProvider, vscode.Disposable {
    private view?: vscode.WebviewView;
    private readonly stateSubscription: vscode.Disposable;

    constructor(
        private readonly treeViewHelper: TreeViewHelper,
        private readonly onOpenPath: (dirPath: string, extensions: string[]) => Promise<void>,
    ) {
        this.stateSubscription = this.treeViewHelper.onDidChangeAppsState(() => {
            void this.postState();
        });
    }

    resolveWebviewView(webviewView: vscode.WebviewView): void {
        this.view = webviewView;
        webviewView.webview.options = {
            enableScripts: true,
        };
        webviewView.webview.html = this.buildHtml(webviewView.webview);

        const messageDisposable = webviewView.webview.onDidReceiveMessage(
            async (message: {
                type?: string;
                dirPath?: string;
                extensions?: string[];
                text?: string;
                doctype?: string;
            }) => {
                if (!message || typeof message.type !== 'string') {
                    return;
                }
                if (message.type === 'ready') {
                    await this.postState();
                    return;
                }
                if (message.type === 'refresh') {
                    await vscode.commands.executeCommand('frappe-vscode.refreshApps');
                    return;
                }
                if (message.type === 'openGraph' && typeof message.doctype === 'string' && message.doctype) {
                    await vscode.commands.executeCommand('frappe-vscode.showDocTypeGraph', message.doctype);
                    return;
                }
                if (message.type === 'openPath' && typeof message.dirPath === 'string') {
                    const exts = Array.isArray(message.extensions)
                        ? message.extensions.filter((e) => typeof e === 'string')
                        : ['.py', '.js', '.json'];
                    await this.onOpenPath(message.dirPath, exts);
                    return;
                }
                if (message.type === 'copy' && typeof message.text === 'string' && message.text) {
                    await vscode.env.clipboard.writeText(message.text);
                    vscode.window.setStatusBarMessage(`Copied "${message.text}"`, 2500);
                }
            },
        );

        const visibilityDisposable = webviewView.onDidChangeVisibility(() => {
            if (webviewView.visible) {
                void this.postState();
            }
        });

        webviewView.onDidDispose(() => {
            messageDisposable.dispose();
            visibilityDisposable.dispose();
            if (this.view === webviewView) {
                this.view = undefined;
            }
        });
    }

    async postState(): Promise<void> {
        if (!this.view || !this.view.visible) {
            return;
        }
        if (this.treeViewHelper.lastErrorMessage) {
            await this.view.webview.postMessage({
                type: 'state',
                payload: {
                    status: 'error',
                    message: this.treeViewHelper.lastErrorMessage,
                    apps: [],
                } satisfies AppsWebviewPayload,
            });
            return;
        }
        if (!this.treeViewHelper.serverInitialized) {
            await this.view.webview.postMessage({
                type: 'state',
                payload: {
                    status: 'loading',
                    message: this.treeViewHelper.loadingMessage ?? 'Loading Frappe apps...',
                    apps: [],
                } satisfies AppsWebviewPayload,
            });
            return;
        }

        const rawApps = await this.treeViewHelper.getDataFromServer();
        if (!this.view) {
            return;
        }

        const apps = rawApps.map((app) => this.serializeApp(app));
        await this.view.webview.postMessage({
            type: 'state',
            payload: {
                status: 'ready',
                message: apps.length === 0 ? 'No Frappe apps found in bench.' : undefined,
                apps,
            } satisfies AppsWebviewPayload,
        });
    }

    dispose(): void {
        this.stateSubscription.dispose();
    }

    private serializeApp(app: FrappeApp): SerializedApp {
        const modules: SerializedModule[] = [];
        let docTypeCount = 0;
        let reportCount = 0;

        for (const modName in app.Modules) {
            const mod = app.Modules[modName];
            const docTypes: SerializedDocType[] = [];
            const reports: SerializedReport[] = [];

            for (const dtName in mod.DocTypes) {
                const dt = mod.DocTypes[dtName];
                const fields: SerializedField[] = [];
                for (const fname in dt.Fields) {
                    const f = dt.Fields[fname];
                    const src = f.Source ?? 'base';
                    const isCustom = src.startsWith('custom_field:');
                    const sourceApp = src.includes(':') ? src.split(':', 2)[1].split('+', 1)[0] : undefined;
                    fields.push({
                        name: f.Name,
                        type: f.Type,
                        label: f.Label,
                        required: Boolean(f.Required),
                        source: src,
                        isCustom,
                        sourceApp,
                    });
                }
                docTypes.push({
                    name: dt.Name,
                    path: dt.Path,
                    description: dt.description,
                    fields,
                });
            }

            for (const repName in mod.Reports) {
                const rep = mod.Reports[repName];
                reports.push({
                    name: rep.Name,
                    path: rep.Path,
                    reportType: rep.ReportType,
                });
            }

            docTypeCount += docTypes.length;
            reportCount += reports.length;
            modules.push({
                name: modName,
                docTypes,
                reports,
            });
        }

        return {
            name: app.Name,
            version: app.Version,
            path: app.Path,
            modules,
            docTypeCount,
            reportCount,
        };
    }

    private buildHtml(webview: vscode.Webview): string {
        const { nonce, csp } = createWebviewCsp(webview);

        return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta http-equiv="Content-Security-Policy" content="${csp}">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<style>
  * {
    box-sizing: border-box;
  }
  body {
    margin: 0;
    padding: 0;
    color: var(--vscode-foreground);
    font-family: var(--vscode-font-family);
    font-size: var(--vscode-font-size);
    line-height: 22px;
    overflow-x: hidden;
  }
  .header-bar {
    position: sticky;
    top: 0;
    z-index: 5;
    background: var(--vscode-sideBar-background);
    padding: 6px 10px 4px;
    border-bottom: 1px solid var(--vscode-panel-border, rgba(128, 128, 128, 0.16));
  }
  .search-box {
    position: relative;
    display: flex;
    align-items: center;
  }
  .search-icon {
    position: absolute;
    left: 7px;
    width: 14px;
    height: 14px;
    color: var(--vscode-input-placeholderForeground, var(--vscode-descriptionForeground));
    pointer-events: none;
  }
  .search-input {
    width: 100%;
    height: 24px;
    padding: 2px 24px 2px 26px;
    border-radius: 3px;
    border: 1px solid var(--vscode-input-border, rgba(128, 128, 128, 0.28));
    background: var(--vscode-input-background);
    color: var(--vscode-input-foreground);
    font-family: inherit;
    font-size: 12px;
    outline: none;
  }
  .search-input:focus {
    border-color: var(--vscode-focusBorder);
  }
  .clear-btn {
    position: absolute;
    right: 3px;
    width: 18px;
    height: 18px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    background: transparent;
    border: none;
    border-radius: 3px;
    color: var(--vscode-descriptionForeground);
    cursor: pointer;
    padding: 0;
  }
  .clear-btn:hover {
    color: var(--vscode-foreground);
    background: var(--vscode-toolbar-hoverBackground, rgba(128, 128, 128, 0.15));
  }
  .filter-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-top: 5px;
    gap: 6px;
  }
  .tabs {
    display: inline-flex;
    align-items: center;
    gap: 2px;
    background: var(--vscode-editorWidget-background, rgba(128, 128, 128, 0.08));
    border-radius: 4px;
    padding: 2px;
  }
  .tab-btn {
    appearance: none;
    border: none;
    border-radius: 3px;
    background: transparent;
    color: var(--vscode-descriptionForeground);
    padding: 1px 7px;
    font-family: inherit;
    font-size: 11px;
    line-height: 16px;
    cursor: pointer;
  }
  .tab-btn:hover {
    color: var(--vscode-foreground);
  }
  .tab-btn.active {
    background: var(--vscode-button-secondaryBackground);
    color: var(--vscode-button-secondaryForeground);
    font-weight: 500;
  }
  .bar-right {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    color: var(--vscode-descriptionForeground);
    font-size: 11px;
    white-space: nowrap;
  }
  .icon-btn {
    appearance: none;
    border: none;
    border-radius: 3px;
    background: transparent;
    color: var(--vscode-icon-foreground, var(--vscode-descriptionForeground));
    width: 20px;
    height: 20px;
    padding: 0;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    flex-shrink: 0;
  }
  .icon-btn:hover {
    color: var(--vscode-foreground);
    background: var(--vscode-toolbar-hoverBackground, rgba(128, 128, 128, 0.18));
  }
  .icon-btn svg {
    width: 14px;
    height: 14px;
  }
  .tree-root {
    padding: 4px 0 8px;
  }
  .tree-children {
    position: relative;
    margin-left: 15px;
    border-left: 1px solid var(--vscode-tree-indentGuidesStroke, rgba(128, 128, 128, 0.22));
  }
  .row {
    position: relative;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
    height: 24px;
    padding: 0 10px 0 8px;
    cursor: pointer;
    user-select: none;
    outline: none;
  }
  .tree-children .row {
    padding-left: 8px;
  }
  .row:hover {
    background: var(--vscode-list-hoverBackground);
  }
  .row.selected,
  .row:focus-visible {
    background: var(--vscode-list-inactiveSelectionBackground, var(--vscode-list-hoverBackground));
    outline: 1px solid var(--vscode-list-focusOutline, transparent);
    outline-offset: -1px;
  }
  .app-row {
    height: 26px;
    font-weight: 600;
  }
  .mod-row {
    font-weight: 500;
  }
  .field-row {
    height: 22px;
    font-size: 12px;
  }
  .row-left {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    min-width: 0;
    flex: 1;
  }
  .chevron {
    width: 14px;
    height: 14px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    color: var(--vscode-icon-foreground, var(--vscode-descriptionForeground));
    flex-shrink: 0;
    transition: transform 0.1s ease;
  }
  .chevron.open {
    transform: rotate(90deg);
  }
  .chevron svg {
    width: 12px;
    height: 12px;
  }
  .node-icon {
    width: 15px;
    height: 15px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }
  .node-icon svg {
    width: 14px;
    height: 14px;
  }
  .icon-app { color: var(--vscode-charts-blue, #3794ff); }
  .icon-mod { color: var(--vscode-symbolIcon-namespaceForeground, var(--vscode-charts-yellow, #cca700)); }
  .icon-dt { color: var(--vscode-symbolIcon-structForeground, var(--vscode-charts-blue, #4fc1ff)); }
  .icon-rpt { color: var(--vscode-charts-purple, #b180d7); }
  .icon-field { color: var(--vscode-symbolIcon-fieldForeground, var(--vscode-descriptionForeground)); }
  .icon-link { color: var(--vscode-charts-green, #3fb950); }
  .icon-table { color: var(--vscode-charts-orange, #d18616); }
  .title {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .match-mark {
    background: var(--vscode-editor-findMatchHighlightBackground, rgba(234, 92, 0, 0.25));
    color: inherit;
    border-radius: 2px;
    padding: 0 1px;
  }
  .app-ver {
    font-size: 11px;
    font-weight: 400;
    color: var(--vscode-descriptionForeground);
    flex-shrink: 0;
  }
  .sub-ctx {
    font-size: 11px;
    color: var(--vscode-descriptionForeground);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .req-dot {
    color: var(--vscode-errorForeground, #f14c4c);
    font-weight: 600;
    font-size: 12px;
    line-height: 1;
    flex-shrink: 0;
  }
  .custom-badge {
    font-size: 10px;
    line-height: 14px;
    padding: 0 4px;
    border-radius: 3px;
    background: var(--vscode-badge-background, rgba(128, 128, 128, 0.2));
    color: var(--vscode-badge-foreground, var(--vscode-foreground));
    flex-shrink: 0;
    white-space: nowrap;
  }
  .row-right {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    flex-shrink: 0;
  }
  .meta-text {
    font-size: 11px;
    color: var(--vscode-descriptionForeground);
    white-space: nowrap;
  }
  .hover-actions {
    display: none;
    align-items: center;
    gap: 2px;
  }
  .row:hover .hover-actions,
  .row:focus-within .hover-actions {
    display: inline-flex;
  }
  .empty-state {
    padding: 18px 12px;
    text-align: center;
    color: var(--vscode-descriptionForeground);
    font-size: 12px;
  }
  .error-banner {
    margin: 8px 10px;
    padding: 8px 10px;
    border-radius: 4px;
    border: 1px solid var(--vscode-errorForeground, #f14c4c);
    color: var(--vscode-errorForeground, #f14c4c);
    font-size: 12px;
  }
</style>
</head>
<body>
  <div class="header-bar">
    <div class="search-box">
      <svg class="search-icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4">
        <circle cx="7" cy="7" r="4.5"></circle>
        <path d="M10.5 10.5L14 14" stroke-linecap="round"></path>
      </svg>
      <input
        id="search-input"
        class="search-input"
        type="text"
        placeholder="Filter DocTypes, reports, modules..."
        aria-label="Filter Frappe apps"
      />
      <button id="clear-search" class="clear-btn" title="Clear filter (Esc)" hidden>
        <svg viewBox="0 0 16 16" width="12" height="12" fill="none" stroke="currentColor" stroke-width="1.5">
          <path d="M4 4l8 8M12 4l-8 8" stroke-linecap="round"></path>
        </svg>
      </button>
    </div>
    <div class="filter-bar">
      <div class="tabs" role="tablist">
        <button class="tab-btn active" data-filter="all">All</button>
        <button class="tab-btn" data-filter="doctype">DocTypes</button>
        <button class="tab-btn" data-filter="report">Reports</button>
      </div>
      <span class="bar-right">
        <span id="summary-text">-</span>
        <button id="collapse-all" class="icon-btn" title="Collapse All">
          <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3">
            <path d="M4 6l4-3 4 3M4 10l4 3 4-3" stroke-linecap="round" stroke-linejoin="round"></path>
          </svg>
        </button>
      </span>
    </div>
  </div>

  <div id="content" class="tree-root">
    <div class="empty-state">Loading Frappe apps...</div>
  </div>

<script nonce="${nonce}">
  const vscode = acquireVsCodeApi();
  const contentEl = document.getElementById('content');
  const searchInput = document.getElementById('search-input');
  const clearBtn = document.getElementById('clear-search');
  const summaryEl = document.getElementById('summary-text');

  const savedUiState = vscode.getState() || {};
  let state = { status: 'loading', message: 'Loading Frappe apps...', apps: [] };
  let activeFilter = typeof savedUiState.activeFilter === 'string' ? savedUiState.activeFilter : 'all';
  let selectedKey = typeof savedUiState.selectedKey === 'string' ? savedUiState.selectedKey : '';
  const expandedApps = new Set(Array.isArray(savedUiState.expandedApps) ? savedUiState.expandedApps : []);
  const expandedModules = new Set(Array.isArray(savedUiState.expandedModules) ? savedUiState.expandedModules : []);
  const expandedDocTypes = new Set(Array.isArray(savedUiState.expandedDocTypes) ? savedUiState.expandedDocTypes : []);
  if (typeof savedUiState.searchQuery === 'string') {
    searchInput.value = savedUiState.searchQuery;
  }
  document.querySelectorAll('.tab-btn[data-filter]').forEach((b) => {
    b.classList.toggle('active', (b.dataset.filter || 'all') === activeFilter);
  });

  function persistUiState() {
    vscode.setState({
      activeFilter,
      selectedKey,
      searchQuery: searchInput.value || '',
      expandedApps: Array.from(expandedApps),
      expandedModules: Array.from(expandedModules),
      expandedDocTypes: Array.from(expandedDocTypes),
    });
  }

  const SVGS = {
    chevron: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M6 4l4 4-4 4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    app: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"><path d="M8 1.5l5.5 3v7L8 14.5l-5.5-3v-7z" stroke-linejoin="round"/><path d="M2.5 4.5L8 7.5l5.5-3M8 7.5v7"/></svg>',
    mod: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"><path d="M1.8 4.2h4.2l1.3 1.4h6.9v6.6H1.8z" stroke-linejoin="round"/></svg>',
    dt: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"><rect x="2.2" y="2.2" width="11.6" height="11.6" rx="1.6"/><path d="M2.2 6h11.6M6.5 6v7.8"/></svg>',
    rpt: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"><path d="M2.5 13.5h11M4.5 11V7.5M8 11V4.5M11.5 11V6" stroke-linecap="round"/></svg>',
    field: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"><rect x="2.5" y="4.5" width="11" height="7" rx="1.4"/><path d="M5 8h6" stroke-linecap="round"/></svg>',
    link: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"><path d="M6.5 9.5l3-3M5.3 7.2L4 8.5a2.3 2.3 0 003.3 3.3l1.3-1.3M10.7 8.8L12 7.5a2.3 2.3 0 00-3.3-3.3L7.4 5.5" stroke-linecap="round"/></svg>',
    table: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"><rect x="2" y="3" width="12" height="10" rx="1.4"/><path d="M2 6.5h12M6 6.5V13M10 6.5V13"/></svg>',
    json: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.35"><path d="M5.5 3C4.2 3 4 3.8 4 4.8v1.6c0 .8-.5 1.3-1.2 1.6.7.3 1.2.8 1.2 1.6v1.6c0 1 .2 1.8 1.5 1.8M10.5 3c1.3 0 1.5.8 1.5 1.8v1.6c0 .8.5 1.3 1.2 1.6-.7.3-1.2.8-1.2 1.6v1.6c0 1-.2 1.8-1.5 1.8" stroke-linecap="round"/></svg>',
    js: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"><path d="M5 4.5L2 8l3 3.5M11 4.5L14 8l-3 3.5M9 3.5l-2 9" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    copy: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"><rect x="5" y="5" width="8" height="8" rx="1.2"/><path d="M3 10.5V3.5A1.2 1.2 0 014.2 2.3H11" stroke-linecap="round"/></svg>',
    graph: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"><circle cx="3.2" cy="8" r="1.7"/><circle cx="12.8" cy="3.8" r="1.7"/><circle cx="12.8" cy="12.2" r="1.7"/><path d="M4.8 7.3l6.4-2.8M4.8 8.7l6.4 2.8" stroke-linecap="round"/></svg>',
    check: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M3.5 8.5l3 3 6-6.5" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  };

  function postGraph(doctype) {
    vscode.postMessage({ type: 'openGraph', doctype });
  }

  function postOpen(dirPath, extensions) {
    vscode.postMessage({ type: 'openPath', dirPath, extensions });
  }

  function postCopy(text, btn) {
    vscode.postMessage({ type: 'copy', text });
    if (btn) {
      btn.innerHTML = SVGS.check;
      setTimeout(() => {
        if (btn.isConnected) {
          btn.innerHTML = SVGS.copy;
        }
      }, 900);
    }
  }

  function iconBtn(svg, title, onClick) {
    const btn = document.createElement('button');
    btn.className = 'icon-btn';
    btn.type = 'button';
    btn.title = title;
    btn.innerHTML = svg;
    btn.addEventListener('click', (ev) => {
      ev.stopPropagation();
      onClick(btn);
    });
    return btn;
  }

  function makeSvgSpan(cls, svg) {
    const span = document.createElement('span');
    span.className = cls;
    span.innerHTML = svg;
    return span;
  }

  function makeHighlightedText(text, query) {
    const span = document.createElement('span');
    span.className = 'title';
    if (!query) {
      span.textContent = text;
      return span;
    }
    const idx = text.toLowerCase().indexOf(query.toLowerCase());
    if (idx === -1) {
      span.textContent = text;
      return span;
    }
    span.appendChild(document.createTextNode(text.slice(0, idx)));
    const mark = document.createElement('span');
    mark.className = 'match-mark';
    mark.textContent = text.slice(idx, idx + query.length);
    span.appendChild(mark);
    span.appendChild(document.createTextNode(text.slice(idx + query.length)));
    return span;
  }

  function getFieldVisual(type) {
    if (type === 'Link' || type === 'Dynamic Link') {
      return { svg: SVGS.link, cls: 'node-icon icon-link' };
    }
    if (type === 'Table' || type === 'Table MultiSelect') {
      return { svg: SVGS.table, cls: 'node-icon icon-table' };
    }
    return { svg: SVGS.field, cls: 'node-icon icon-field' };
  }

  function attachNavRow(row, key, onEnter, onLeft, onRight) {
    row.tabIndex = 0;
    row.dataset.key = key;
    if (selectedKey === key) {
      row.classList.add('selected');
    }
    row.addEventListener('focus', () => {
      selectedKey = key;
    });
    row.addEventListener('keydown', (ev) => {
      const rows = Array.from(contentEl.querySelectorAll('.row'));
      const i = rows.indexOf(row);
      if (ev.key === 'ArrowDown' && i + 1 < rows.length) {
        ev.preventDefault();
        rows[i + 1].focus();
      } else if (ev.key === 'ArrowUp' && i > 0) {
        ev.preventDefault();
        rows[i - 1].focus();
      } else if (ev.key === 'Enter' || ev.key === ' ') {
        ev.preventDefault();
        onEnter?.();
      } else if (ev.key === 'ArrowRight') {
        ev.preventDefault();
        onRight?.();
      } else if (ev.key === 'ArrowLeft') {
        ev.preventDefault();
        onLeft?.();
      }
    });
  }

  function renderFieldRow(parentKey, field) {
    const key = parentKey + '::f::' + field.name;
    const row = document.createElement('div');
    row.className = 'row field-row';
    const customInfo = field.isCustom ? ' [Custom · ' + (field.sourceApp || 'app') + ']' : '';
    row.title = (field.label || field.name) + ' · ' + field.type + customInfo + (field.required ? ' (Required)' : '') + ' — Click to copy';

    const left = document.createElement('span');
    left.className = 'row-left';
    const spacer = document.createElement('span');
    spacer.className = 'chevron';
    const vis = getFieldVisual(field.type);
    const titleEl = document.createElement('span');
    titleEl.className = 'title';
    titleEl.textContent = field.name;
    left.append(spacer, makeSvgSpan(vis.cls, vis.svg), titleEl);
    if (field.required) {
      const req = document.createElement('span');
      req.className = 'req-dot';
      req.textContent = '*';
      req.title = 'Required field';
      left.appendChild(req);
    }
    if (field.isCustom) {
      const badge = document.createElement('span');
      badge.className = 'custom-badge';
      badge.textContent = field.sourceApp ? 'Custom · ' + field.sourceApp : 'Custom';
      badge.title = field.source || 'Custom Field';
      left.appendChild(badge);
    }

    const right = document.createElement('span');
    right.className = 'row-right';
    const actions = document.createElement('span');
    actions.className = 'hover-actions';
    const copyBtn = iconBtn(SVGS.copy, 'Copy fieldname', (b) => postCopy(field.name, b));
    actions.appendChild(copyBtn);

    const typeEl = document.createElement('span');
    typeEl.className = 'meta-text';
    typeEl.textContent = field.type;
    right.append(actions, typeEl);

    row.append(left, right);
    row.addEventListener('click', () => {
      selectedKey = key;
      postCopy(field.name, copyBtn);
    });
    attachNavRow(row, key, () => postCopy(field.name, copyBtn), null, null);
    return row;
  }

  function renderDocTypeNode(appName, modName, dt, query, showSubContext) {
    const key = appName + '::' + modName + '::' + dt.name;
    const isOpen = expandedDocTypes.has(key);

    const wrapper = document.createElement('div');
    const row = document.createElement('div');
    row.className = 'row';
    row.title = (dt.description || dt.name) + '\\nClick to open controller';

    const toggleExpand = (forceOpen) => {
      if (dt.fields.length === 0) {
        return;
      }
      const next = forceOpen !== undefined ? forceOpen : !isOpen;
      if (next) {
        expandedDocTypes.add(key);
      } else {
        expandedDocTypes.delete(key);
      }
      render();
      contentEl.querySelector('[data-key="' + CSS.escape(key) + '"]')?.focus();
    };

    const left = document.createElement('span');
    left.className = 'row-left';

    const chev = makeSvgSpan('chevron' + (isOpen ? ' open' : ''), dt.fields.length > 0 ? SVGS.chevron : '');
    if (dt.fields.length > 0) {
      chev.title = 'Expand fields';
      chev.addEventListener('click', (ev) => {
        ev.stopPropagation();
        toggleExpand();
      });
    }

    left.append(chev, makeSvgSpan('node-icon icon-dt', SVGS.dt), makeHighlightedText(dt.name, query));
    if (showSubContext) {
      const ctx = document.createElement('span');
      ctx.className = 'sub-ctx';
      ctx.textContent = modName;
      left.appendChild(ctx);
    }

    const right = document.createElement('span');
    right.className = 'row-right';
    const actions = document.createElement('span');
    actions.className = 'hover-actions';
    actions.append(
      iconBtn(SVGS.graph, 'Show Relationship Graph', () => postGraph(dt.name)),
      iconBtn(SVGS.js, 'Open Client Script (.js)', () => postOpen(dt.path, ['.js', '.py'])),
      iconBtn(SVGS.json, 'Open JSON Schema (.json)', () => postOpen(dt.path, ['.json'])),
      iconBtn(SVGS.copy, 'Copy DocType name', (b) => postCopy(dt.name, b)),
    );
    const count = document.createElement('span');
    count.className = 'meta-text';
    count.textContent = String(dt.fields.length);
    right.append(actions, count);

    row.append(left, right);
    row.addEventListener('click', () => {
      selectedKey = key;
      postOpen(dt.path, ['.py', '.js', '.json']);
    });
    attachNavRow(
      row,
      key,
      () => postOpen(dt.path, ['.py', '.js', '.json']),
      () => { if (isOpen) { toggleExpand(false); } },
      () => { if (!isOpen) { toggleExpand(true); } },
    );
    wrapper.appendChild(row);

    if (isOpen && dt.fields.length > 0) {
      const kids = document.createElement('div');
      kids.className = 'tree-children';
      for (const f of dt.fields) {
        kids.appendChild(renderFieldRow(key, f));
      }
      wrapper.appendChild(kids);
    }
    return wrapper;
  }

  function renderReportRow(appName, modName, rep, query, showSubContext) {
    const key = appName + '::' + modName + '::rpt::' + rep.name;
    const row = document.createElement('div');
    row.className = 'row';
    row.title = (rep.reportType || 'Report') + '\\nClick to open script';

    const left = document.createElement('span');
    left.className = 'row-left';
    const spacer = document.createElement('span');
    spacer.className = 'chevron';
    left.append(spacer, makeSvgSpan('node-icon icon-rpt', SVGS.rpt), makeHighlightedText(rep.name, query));
    if (showSubContext) {
      const ctx = document.createElement('span');
      ctx.className = 'sub-ctx';
      ctx.textContent = modName;
      left.appendChild(ctx);
    }

    const right = document.createElement('span');
    right.className = 'row-right';
    const actions = document.createElement('span');
    actions.className = 'hover-actions';
    actions.append(
      iconBtn(SVGS.json, 'Open Report JSON', () => postOpen(rep.path, ['.json'])),
      iconBtn(SVGS.copy, 'Copy Report name', (b) => postCopy(rep.name, b)),
    );
    const meta = document.createElement('span');
    meta.className = 'meta-text';
    meta.textContent = rep.reportType === 'Query Report' ? 'SQL' : rep.reportType === 'Script Report' ? 'Script' : 'Rpt';
    right.append(actions, meta);

    row.append(left, right);
    row.addEventListener('click', () => {
      selectedKey = key;
      postOpen(rep.path, ['.py', '.js', '.json']);
    });
    attachNavRow(row, key, () => postOpen(rep.path, ['.py', '.js', '.json']), null, null);
    return row;
  }

  function renderSearchMatches(query) {
    const q = query.trim().toLowerCase();
    const matches = [];
    const MAX_RESULTS = 80;

    for (const app of state.apps) {
      for (const mod of app.modules) {
        const modMatch = mod.name.toLowerCase().includes(q);
        if (activeFilter !== 'report') {
          for (const dt of mod.docTypes) {
            if (modMatch || dt.name.toLowerCase().includes(q)) {
              matches.push({ kind: 'dt', appName: app.name, modName: mod.name, item: dt });
              if (matches.length >= MAX_RESULTS) { break; }
            }
          }
        }
        if (matches.length >= MAX_RESULTS) { break; }
        if (activeFilter !== 'doctype') {
          for (const rep of mod.reports) {
            if (modMatch || rep.name.toLowerCase().includes(q)) {
              matches.push({ kind: 'rep', appName: app.name, modName: mod.name, item: rep });
              if (matches.length >= MAX_RESULTS) { break; }
            }
          }
        }
        if (matches.length >= MAX_RESULTS) { break; }
      }
      if (matches.length >= MAX_RESULTS) { break; }
    }

    if (matches.length === 0) {
      const empty = document.createElement('div');
      empty.className = 'empty-state';
      empty.textContent = 'No matches for "' + query.trim() + '"';
      contentEl.replaceChildren(empty);
      return;
    }

    const frag = document.createDocumentFragment();
    for (const m of matches) {
      if (m.kind === 'dt') {
        frag.appendChild(renderDocTypeNode(m.appName, m.modName, m.item, query.trim(), true));
      } else {
        frag.appendChild(renderReportRow(m.appName, m.modName, m.item, query.trim(), true));
      }
    }
    contentEl.replaceChildren(frag);
  }

  function render() {
    persistUiState();
    const query = searchInput.value || '';
    clearBtn.hidden = query.length === 0;

    if (state.status === 'error') {
      summaryEl.textContent = 'Error';
      const err = document.createElement('div');
      err.className = 'error-banner';
      err.textContent = state.message || 'Failed to load Frappe apps.';
      contentEl.replaceChildren(err);
      return;
    }

    if (state.status === 'loading') {
      summaryEl.textContent = 'Indexing...';
      const msg = document.createElement('div');
      msg.className = 'empty-state';
      msg.textContent = state.message || 'Loading Frappe apps...';
      contentEl.replaceChildren(msg);
      return;
    }

    const totalDocTypes = state.apps.reduce((acc, a) => acc + a.docTypeCount, 0);
    const totalReports = state.apps.reduce((acc, a) => acc + a.reportCount, 0);
    summaryEl.textContent =
      activeFilter === 'report'
        ? state.apps.length + ' app · ' + totalReports + ' rpt'
        : state.apps.length + ' app · ' + totalDocTypes + ' DT';

    if (state.apps.length === 0) {
      const empty = document.createElement('div');
      empty.className = 'empty-state';
      empty.textContent = state.message || 'No Frappe apps found in bench.';
      contentEl.replaceChildren(empty);
      return;
    }

    if (query.trim().length > 0) {
      renderSearchMatches(query);
      return;
    }

    const frag = document.createDocumentFragment();
    for (const app of state.apps) {
      const appKey = 'app::' + app.name;
      const isAppOpen = expandedApps.has(app.name);
      const appWrap = document.createElement('div');

      const toggleApp = (forceOpen) => {
        const next = forceOpen !== undefined ? forceOpen : !isAppOpen;
        if (next) {
          expandedApps.add(app.name);
        } else {
          expandedApps.delete(app.name);
        }
        render();
        contentEl.querySelector('[data-key="' + CSS.escape(appKey) + '"]')?.focus();
      };

      const appRow = document.createElement('div');
      appRow.className = 'row app-row';
      appRow.title = app.path;

      const left = document.createElement('span');
      left.className = 'row-left';
      const chev = makeSvgSpan('chevron' + (isAppOpen ? ' open' : ''), SVGS.chevron);
      const title = document.createElement('span');
      title.className = 'title';
      title.textContent = app.name;
      left.append(chev, makeSvgSpan('node-icon icon-app', SVGS.app), title);
      if (app.version) {
        const ver = document.createElement('span');
        ver.className = 'app-ver';
        ver.textContent = 'v' + app.version;
        left.appendChild(ver);
      }

      const right = document.createElement('span');
      right.className = 'row-right';
      const actions = document.createElement('span');
      actions.className = 'hover-actions';
      actions.appendChild(iconBtn(SVGS.copy, 'Copy app name', (b) => postCopy(app.name, b)));
      const rightCount = document.createElement('span');
      rightCount.className = 'meta-text';
      rightCount.textContent = app.modules.length + ' mod · ' + app.docTypeCount;
      right.append(actions, rightCount);

      appRow.append(left, right);
      appRow.addEventListener('click', () => {
        selectedKey = appKey;
        toggleApp();
      });
      attachNavRow(
        appRow,
        appKey,
        () => toggleApp(),
        () => { if (isAppOpen) { toggleApp(false); } },
        () => { if (!isAppOpen) { toggleApp(true); } },
      );
      appWrap.appendChild(appRow);

      if (isAppOpen) {
        const children = document.createElement('div');
        children.className = 'tree-children';
        for (const mod of app.modules) {
          if (activeFilter === 'doctype' && mod.docTypes.length === 0) { continue; }
          if (activeFilter === 'report' && mod.reports.length === 0) { continue; }

          const modKey = app.name + '::' + mod.name;
          const isModOpen = expandedModules.has(modKey);

          const toggleMod = (forceOpen) => {
            const next = forceOpen !== undefined ? forceOpen : !isModOpen;
            if (next) {
              expandedModules.add(modKey);
            } else {
              expandedModules.delete(modKey);
            }
            render();
            contentEl.querySelector('[data-key="' + CSS.escape(modKey) + '"]')?.focus();
          };

          const modRow = document.createElement('div');
          modRow.className = 'row mod-row';

          const mLeft = document.createElement('span');
          mLeft.className = 'row-left';
          const mChev = makeSvgSpan('chevron' + (isModOpen ? ' open' : ''), SVGS.chevron);
          const mTitle = document.createElement('span');
          mTitle.className = 'title';
          mTitle.textContent = mod.name;
          mLeft.append(mChev, makeSvgSpan('node-icon icon-mod', SVGS.mod), mTitle);

          const mRight = document.createElement('span');
          mRight.className = 'row-right';
          const mActions = document.createElement('span');
          mActions.className = 'hover-actions';
          mActions.appendChild(iconBtn(SVGS.copy, 'Copy module name', (b) => postCopy(mod.name, b)));
          const mCount = document.createElement('span');
          mCount.className = 'meta-text';
          const parts = [];
          if (mod.docTypes.length > 0 && activeFilter !== 'report') { parts.push(mod.docTypes.length + ' DT'); }
          if (mod.reports.length > 0 && activeFilter !== 'doctype') { parts.push(mod.reports.length + ' rpt'); }
          mCount.textContent = parts.join(' · ');
          mRight.append(mActions, mCount);

          modRow.append(mLeft, mRight);
          modRow.addEventListener('click', () => {
            selectedKey = modKey;
            toggleMod();
          });
          attachNavRow(
            modRow,
            modKey,
            () => toggleMod(),
            () => { if (isModOpen) { toggleMod(false); } },
            () => { if (!isModOpen) { toggleMod(true); } },
          );
          children.appendChild(modRow);

          if (isModOpen) {
            const modKids = document.createElement('div');
            modKids.className = 'tree-children';
            if (activeFilter !== 'report') {
              for (const dt of mod.docTypes) {
                modKids.appendChild(renderDocTypeNode(app.name, mod.name, dt, '', false));
              }
            }
            if (activeFilter !== 'doctype') {
              for (const rep of mod.reports) {
                modKids.appendChild(renderReportRow(app.name, mod.name, rep, '', false));
              }
            }
            children.appendChild(modKids);
          }
        }
        appWrap.appendChild(children);
      }

      frag.appendChild(appWrap);
    }

    contentEl.replaceChildren(frag);
  }

  searchInput.addEventListener('input', render);
  searchInput.addEventListener('keydown', (ev) => {
    if (ev.key === 'Escape' && searchInput.value) {
      searchInput.value = '';
      render();
    } else if (ev.key === 'ArrowDown' || ev.key === 'Enter') {
      const firstRow = contentEl.querySelector('.row');
      if (firstRow) {
        ev.preventDefault();
        if (ev.key === 'Enter' && searchInput.value.trim()) {
          firstRow.click();
        } else {
          firstRow.focus();
        }
      }
    }
  });

  clearBtn.addEventListener('click', () => {
    searchInput.value = '';
    searchInput.focus();
    render();
  });

  document.getElementById('collapse-all').addEventListener('click', () => {
    expandedApps.clear();
    expandedModules.clear();
    expandedDocTypes.clear();
    render();
  });

  document.querySelectorAll('.tab-btn[data-filter]').forEach((btn) => {
    btn.addEventListener('click', () => {
      activeFilter = btn.dataset.filter || 'all';
      document.querySelectorAll('.tab-btn[data-filter]').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      render();
    });
  });

  window.addEventListener('message', (event) => {
    const msg = event.data;
    if (!msg || msg.type !== 'state') {
      return;
    }
    state = msg.payload || state;
    render();
  });

  vscode.postMessage({ type: 'ready' });
</script>
</body>
</html>`;
    }
}

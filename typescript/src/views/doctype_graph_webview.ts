import * as vscode from 'vscode';
import { TreeViewHelper } from '../tree_view_helper';
import {
    buildStrictCsp,
    createWebviewPanelOptions,
    escapeHtml,
    WebviewRegistry,
    WebviewSession,
} from './webview_session';

const GRAPH_ALLOWED_MESSAGES: ReadonlySet<string> = new Set<string>(['ready', 'center', 'openPath']);
export const MAX_GRAPH_NODES = 200;
export const MAX_GRAPH_EDGES = 1000;

export class DocTypeGraphPanel implements vscode.Disposable {
    private static readonly viewId = 'frappe.doctypeGraph';
    private panel?: vscode.WebviewPanel;
    private session?: WebviewSession;
    private currentDocType?: string;
    private showSeq = 0;

    constructor(
        private readonly treeViewHelper: TreeViewHelper,
        private readonly onOpenPath: (dirPath: string, extensions: string[]) => Promise<void>,
        private readonly webviewRegistry?: WebviewRegistry,
    ) {}

    private buildTokenizedGraphPayload(
        session: WebviewSession,
        graph: Awaited<ReturnType<TreeViewHelper['getDocTypeGraph']>>,
    ): Record<string, unknown> | undefined {
        if (!graph) {
            return undefined;
        }
        const rawIncoming = graph.incoming ?? [];
        const rawOutgoing = graph.outgoing ?? [];
        const cappedIncoming = rawIncoming.slice(0, Math.floor(MAX_GRAPH_EDGES / 2));
        const cappedOutgoing = rawOutgoing.slice(0, Math.floor(MAX_GRAPH_EDGES / 2));
        const truncated = rawIncoming.length > cappedIncoming.length || rawOutgoing.length > cappedOutgoing.length;
        const openToken = graph.center.dir_path
            ? session.registerNavigationToken({ filePath: graph.center.dir_path })
            : undefined;
        return {
            ...graph,
            center: {
                ...graph.center,
                dir_path: undefined,
                openToken,
            },
            incoming: cappedIncoming,
            outgoing: cappedOutgoing,
            counts: {
                totalIncoming: rawIncoming.length,
                shownIncoming: cappedIncoming.length,
                totalOutgoing: rawOutgoing.length,
                shownOutgoing: cappedOutgoing.length,
                truncated,
                maxNodes: MAX_GRAPH_NODES,
                maxEdges: MAX_GRAPH_EDGES,
            },
        };
    }

    public async show(doctype: string): Promise<void> {
        const reqSeq = ++this.showSeq;
        let graph: Awaited<ReturnType<TreeViewHelper['getDocTypeGraph']>>;
        try {
            graph = await this.treeViewHelper.getDocTypeGraph(doctype);
        } catch (err) {
            if (reqSeq !== this.showSeq) {
                return;
            }
            void vscode.window.showWarningMessage(
                `Could not load relationship graph for DocType "${doctype}": ${err instanceof Error ? err.message : String(err)}`,
            );
            return;
        }
        if (reqSeq !== this.showSeq) {
            return;
        }
        if (!graph) {
            void vscode.window.showWarningMessage(`Could not load relationship graph for DocType "${doctype}".`);
            return;
        }
        this.currentDocType = graph.center.doctype;

        if (!this.panel || !this.session || this.session.isDisposed) {
            const panel = vscode.window.createWebviewPanel(
                DocTypeGraphPanel.viewId,
                `DocType Graph: ${graph.center.doctype}`,
                vscode.ViewColumn.Active,
                createWebviewPanelOptions(),
            );
            const session = new WebviewSession({
                viewId: DocTypeGraphPanel.viewId,
                allowedMessageTypes: GRAPH_ALLOWED_MESSAGES,
                postMessage: (msg) => panel.webview.postMessage(msg),
            });
            try {
                this.webviewRegistry?.register(session);
            } catch (err) {
                panel.dispose();
                session.dispose();
                void vscode.window.showWarningMessage(err instanceof Error ? err.message : String(err));
                return;
            }

            panel.webview.html = this.buildHtml(panel.webview);

            session.registerDisposable(
                panel.onDidChangeViewState((ev) => {
                    session.handleVisibilityChange(ev.webviewPanel.visible);
                    if (ev.webviewPanel.visible && this.currentDocType) {
                        void this.postCurrentGraph(session, this.currentDocType);
                    }
                }),
            );
            session.registerDisposable(
                panel.webview.onDidReceiveMessage(async (raw: unknown) => {
                    try {
                        await session.handleBoundedMessage(raw, async (validated) => {
                            if (
                                validated.generation !== undefined &&
                                validated.generation !== session.currentGeneration &&
                                validated.type !== 'ready'
                            ) {
                                return;
                            }
                            const payload =
                                typeof validated.payload === 'object' && validated.payload !== null
                                    ? (validated.payload as Record<string, unknown>)
                                    : {};
                            if (validated.type === 'ready' && this.currentDocType) {
                                await this.postCurrentGraph(session, this.currentDocType);
                                return;
                            }
                            if (validated.type === 'center' && typeof payload.doctype === 'string' && payload.doctype) {
                                await this.show(payload.doctype);
                                return;
                            }
                            if (validated.type === 'openPath' && typeof payload.token === 'string') {
                                const target = session.resolveNavigationToken(payload.token);
                                if (target) {
                                    const exts = Array.isArray(payload.extensions)
                                        ? payload.extensions.filter((e): e is string => typeof e === 'string')
                                        : ['.py', '.js', '.json'];
                                    await this.onOpenPath(target.filePath, exts);
                                }
                            }
                        });
                    } catch (err) {
                        void vscode.window.showWarningMessage(
                            `DocType Graph action failed: ${err instanceof Error ? err.message : String(err)}`,
                        );
                    }
                }),
            );

            panel.onDidDispose(() => {
                this.webviewRegistry?.unregister(DocTypeGraphPanel.viewId);
                session.dispose();
                this.panel = undefined;
                this.session = undefined;
            });

            this.panel = panel;
            this.session = session;
        } else {
            this.panel.title = `DocType Graph: ${graph.center.doctype}`;
            this.panel.reveal(vscode.ViewColumn.Active);
        }

        const gen = this.session.nextGeneration();
        const payload = this.buildTokenizedGraphPayload(this.session, graph);
        if (payload) {
            this.session.postProjection(gen, { type: 'graph', generation: gen, payload });
        }
    }

    private async postCurrentGraph(session: WebviewSession, doctype: string): Promise<void> {
        const gen = session.nextGeneration();
        const signal = session.createReadSignal();
        const fresh = await this.treeViewHelper.getDocTypeGraph(doctype);
        if (signal.aborted || session.isDisposed || session.currentGeneration !== gen || !fresh) {
            return;
        }
        const payload = this.buildTokenizedGraphPayload(session, fresh);
        if (payload) {
            session.postProjection(gen, { type: 'graph', generation: gen, payload });
        }
    }

    public dispose(): void {
        this.panel?.dispose();
        this.session?.dispose();
        this.panel = undefined;
        this.session = undefined;
    }

    private buildHtml(webview: vscode.Webview): string {
        const { nonce, csp } = buildStrictCsp(webview.cspSource);

        return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta http-equiv="Content-Security-Policy" content="${escapeHtml(csp)}">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<style>
  * { box-sizing: border-box; }
  html, body {
    margin: 0;
    padding: 0;
    width: 100%;
    height: 100%;
    overflow: hidden;
    background: var(--vscode-editor-background);
    color: var(--vscode-foreground);
    font-family: var(--vscode-font-family);
    font-size: var(--vscode-font-size);
    display: flex;
    flex-direction: column;
  }
  .toolbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 8px 14px;
    border-bottom: 1px solid var(--vscode-panel-border, rgba(128,128,128,0.2));
    background: var(--vscode-editorWidget-background, var(--vscode-sideBar-background));
    flex-shrink: 0;
    flex-wrap: wrap;
  }
  .toolbar-left {
    display: flex;
    align-items: center;
    gap: 10px;
    min-width: 0;
  }
  .title { font-weight: 600; font-size: 13px; white-space: nowrap; }
  .subtitle { color: var(--vscode-descriptionForeground); font-size: 11px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .toolbar-right { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
  input, select {
    background: var(--vscode-input-background);
    color: var(--vscode-input-foreground);
    border: 1px solid var(--vscode-input-border, rgba(128,128,128,0.3));
    border-radius: 3px;
    padding: 3px 6px;
    font-size: 11px;
  }
  button {
    appearance: none;
    border: 1px solid var(--vscode-button-border, rgba(128,128,128,0.28));
    border-radius: 3px;
    background: var(--vscode-button-secondaryBackground);
    color: var(--vscode-button-secondaryForeground);
    padding: 3px 8px;
    font-family: inherit;
    font-size: 11px;
    cursor: pointer;
  }
  button:hover { background: var(--vscode-button-secondaryHoverBackground); }
  button.active { background: var(--vscode-button-background); color: var(--vscode-button-foreground); }
  .partial-banner {
    padding: 4px 14px;
    font-size: 11px;
    background: var(--vscode-editorWidget-background);
    border-bottom: 1px solid var(--vscode-panel-border);
    color: var(--vscode-editorWarning-foreground);
  }
  .canvas-wrap { position: relative; flex: 1; overflow: hidden; cursor: grab; }
  .canvas-wrap:active { cursor: grabbing; }
  .list-wrap { flex: 1; overflow: auto; padding: 12px 16px; }
  .list-wrap table { width: 100%; border-collapse: collapse; font-size: 12px; }
  .list-wrap th, .list-wrap td { text-align: left; padding: 6px 8px; border-bottom: 1px solid var(--vscode-panel-border); }
  svg { width: 100%; height: 100%; display: block; user-select: none; }
  .edge { fill: none; stroke-width: 1.5; opacity: 0.72; }
  .edge-in { stroke: var(--vscode-charts-green, #3fb950); }
  .edge-out { stroke: var(--vscode-charts-blue, #3794ff); }
  .edge-table { stroke: var(--vscode-charts-orange, #d18616); stroke-dasharray: 4 3; }
  .edge-custom { stroke-width: 2; }
  .edge-label { font-size: 10px; fill: var(--vscode-descriptionForeground); pointer-events: none; }
  .node-card { cursor: pointer; transition: opacity 0.12s ease; }
  .node-card rect { rx: 6; ry: 6; fill: var(--vscode-editorWidget-background, #252526); stroke: var(--vscode-widget-border, rgba(128,128,128,0.35)); stroke-width: 1.2; }
  .node-card:hover rect { stroke: var(--vscode-focusBorder, #007fd4); stroke-width: 1.8; }
  .node-center rect { fill: var(--vscode-sideBar-background, #1e1e1e); stroke: var(--vscode-charts-blue, #3794ff); stroke-width: 2; }
  .node-title { font-size: 12px; font-weight: 600; fill: var(--vscode-foreground); }
  .node-meta { font-size: 10px; fill: var(--vscode-descriptionForeground); }
  .legend {
    position: absolute; bottom: 10px; left: 12px; display: flex; gap: 12px; font-size: 11px;
    color: var(--vscode-descriptionForeground); background: var(--vscode-editorWidget-background, rgba(30,30,30,0.85));
    padding: 4px 10px; border-radius: 4px; border: 1px solid var(--vscode-widget-border, rgba(128,128,128,0.22));
    pointer-events: none;
  }
  .dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 4px; }
</style>
</head>
<body>
  <div class="toolbar">
    <div class="toolbar-left">
      <span class="title" id="hdr-title">DocType Graph</span>
      <span class="subtitle" id="hdr-sub">Loading...</span>
    </div>
    <div class="toolbar-right">
      <button id="btn-mode-graph" class="active" aria-pressed="true">Graph</button>
      <button id="btn-mode-list" aria-pressed="false">List</button>
      <select id="sel-kind" aria-label="Filter edge kind">
        <option value="all">All Kinds</option>
        <option value="Link">Link</option>
        <option value="Table">Table</option>
        <option value="Dynamic Link">Dynamic Link</option>
      </select>
      <input id="inp-search" type="search" placeholder="Filter nodes/fields..." aria-label="Search graph" />
      <button id="btn-in" class="active">Incoming</button>
      <button id="btn-out" class="active">Outgoing</button>
      <button id="btn-custom">Custom Only</button>
      <button id="btn-open-py">Open .py</button>
      <button id="btn-open-js">Open .js</button>
      <button id="btn-open-json">Open .json</button>
      <button id="btn-reset">Reset View</button>
    </div>
  </div>
  <div id="partial-banner" class="partial-banner" role="status" hidden></div>
  <div class="canvas-wrap" id="wrap">
    <svg id="svg" viewBox="0 0 1100 700" role="img" aria-label="DocType relationship graph">
      <g id="viewport"></g>
    </svg>
    <div class="legend">
      <span><span class="dot" style="background: var(--vscode-charts-green, #3fb950);"></span>Incoming Link</span>
      <span><span class="dot" style="background: var(--vscode-charts-blue, #3794ff);"></span>Outgoing Link</span>
      <span><span class="dot" style="background: var(--vscode-charts-orange, #d18616);"></span>Child Table</span>
      <span>Click any linked node to re-center</span>
    </div>
  </div>
  <div class="list-wrap" id="list-wrap" role="region" aria-label="Accessible Relationship List" hidden>
    <table>
      <thead><tr><th>Direction</th><th>DocType</th><th>Field</th><th>Kind</th><th>Custom</th></tr></thead>
      <tbody id="list-body"></tbody>
    </table>
  </div>

<script nonce="${escapeHtml(nonce)}">
  const vscode = acquireVsCodeApi();
  const SVG_NS = 'http://www.w3.org/2000/svg';
  const viewport = document.getElementById('viewport');
  const wrap = document.getElementById('wrap');
  const listWrap = document.getElementById('list-wrap');
  const listBody = document.getElementById('list-body');
  const partialBanner = document.getElementById('partial-banner');
  const hdrTitle = document.getElementById('hdr-title');
  const hdrSub = document.getElementById('hdr-sub');
  const kindSel = document.getElementById('sel-kind');
  const searchInp = document.getElementById('inp-search');

  const saved = vscode.getState() || {};
  let graphData = null;
  let latestGeneration = 0;
  let viewMode = saved.viewMode === 'list' ? 'list' : 'graph';
  let showIncoming = saved.showIncoming !== false;
  let showOutgoing = saved.showOutgoing !== false;
  let customOnly = Boolean(saved.customOnly);
  let kindFilter = typeof saved.kindFilter === 'string' ? saved.kindFilter : 'all';
  let searchQuery = typeof saved.searchQuery === 'string' ? saved.searchQuery : '';
  let tx = 0, ty = 0, scale = 1;
  let dragging = false, startX = 0, startY = 0;

  kindSel.value = kindFilter;
  searchInp.value = searchQuery;

  function persistState() {
    vscode.setState({ viewMode, showIncoming, showOutgoing, customOnly, kindFilter, searchQuery });
  }

  function applyTransform() {
    viewport.setAttribute('transform', 'translate(' + tx + ',' + ty + ') scale(' + scale + ')');
  }

  wrap.addEventListener('mousedown', (ev) => {
    if (ev.target.closest('.node-card')) { return; }
    dragging = true;
    startX = ev.clientX - tx;
    startY = ev.clientY - ty;
  });
  window.addEventListener('mousemove', (ev) => {
    if (!dragging) { return; }
    tx = ev.clientX - startX;
    ty = ev.clientY - startY;
    applyTransform();
  });
  window.addEventListener('mouseup', () => { dragging = false; });
  wrap.addEventListener('wheel', (ev) => {
    ev.preventDefault();
    const factor = ev.deltaY < 0 ? 1.1 : 0.9;
    scale = Math.min(2.5, Math.max(0.4, scale * factor));
    applyTransform();
  }, { passive: false });

  function el(tag, attrs, text) {
    const node = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      node.setAttribute(k, String(v));
    }
    if (text !== undefined) { node.textContent = String(text); }
    return node;
  }

  function matchesFilters(item, dtName) {
    if (customOnly && !item.is_custom) { return false; }
    if (kindFilter !== 'all') {
      const ft = String(item.fieldtype || '');
      if (kindFilter === 'Table' ? (ft !== 'Table' && ft !== 'Table MultiSelect') : ft !== kindFilter) {
        return false;
      }
    }
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      const hay = (String(dtName || '') + ' ' + String(item.fieldname || '') + ' ' + String(item.fieldtype || '')).toLowerCase();
      if (!hay.includes(q)) { return false; }
    }
    return true;
  }

  function syncToolbarButtons() {
    document.getElementById('btn-mode-graph').classList.toggle('active', viewMode === 'graph');
    document.getElementById('btn-mode-graph').setAttribute('aria-pressed', viewMode === 'graph' ? 'true' : 'false');
    document.getElementById('btn-mode-list').classList.toggle('active', viewMode === 'list');
    document.getElementById('btn-mode-list').setAttribute('aria-pressed', viewMode === 'list' ? 'true' : 'false');
    document.getElementById('btn-in').classList.toggle('active', showIncoming);
    document.getElementById('btn-out').classList.toggle('active', showOutgoing);
    document.getElementById('btn-custom').classList.toggle('active', customOnly);
    wrap.hidden = viewMode !== 'graph';
    listWrap.hidden = viewMode !== 'list';
  }

  function render() {
    syncToolbarButtons();
    if (!graphData) { return; }
    const c = graphData.center;
    const cust = graphData.customizations || {};
    const customTotal = Object.values(cust.custom_fields_by_app || {}).reduce((a, b) => a + b, 0);
    hdrTitle.textContent = c.doctype;
    hdrSub.textContent = c.app + ' · ' + c.module + ' · ' + c.field_count + ' fields · ' +
      customTotal + ' custom · ' + (cust.doc_events_count || 0) + ' doc_events · ' +
      (cust.override_count || 0) + ' overrides';

    const counts = graphData.counts || {};
    const filteredIn = showIncoming ? (graphData.incoming || []).filter((x) => matchesFilters(x, x.source_doctype)) : [];
    const filteredOut = showOutgoing ? (graphData.outgoing || []).filter((x) => matchesFilters(x, x.target_doctype)) : [];

    const svgCap = 18;
    const listCap = 100;
    const svgTruncated = filteredIn.length > svgCap || filteredOut.length > svgCap;
    const listTruncated = filteredIn.length > listCap || filteredOut.length > listCap;
    if (counts.truncated || svgTruncated || listTruncated) {
      partialBanner.hidden = false;
      partialBanner.textContent = 'Partial graph view (bounded to ' + (counts.maxNodes || ${MAX_GRAPH_NODES}) +
        ' nodes / ' + (counts.maxEdges || ${MAX_GRAPH_EDGES}) + ' edges): SVG shows ' +
        Math.min(filteredIn.length, svgCap) + '/' + (counts.totalIncoming ?? filteredIn.length) + ' incoming, ' +
        Math.min(filteredOut.length, svgCap) + '/' + (counts.totalOutgoing ?? filteredOut.length) + ' outgoing' +
        (listTruncated ? ' (List view capped at ' + listCap + ' per direction).' : ' (switch to List view for up to ' + listCap + ' per direction).');
    } else {
      partialBanner.hidden = true;
    }

    // Accessible list view
    listBody.replaceChildren();
    const listRows = [
      ...filteredIn.slice(0, 100).map((x) => ({ dir: 'Incoming', dt: x.source_doctype, field: x.fieldname, kind: x.fieldtype, custom: x.is_custom })),
      ...filteredOut.slice(0, 100).map((x) => ({ dir: 'Outgoing', dt: x.target_doctype, field: x.fieldname, kind: x.fieldtype, custom: x.is_custom })),
    ];
    for (const r of listRows) {
      const tr = document.createElement('tr');
      const tdDir = document.createElement('td'); tdDir.textContent = r.dir; tr.appendChild(tdDir);
      const tdDt = document.createElement('td');
      if (!String(r.dt).startsWith('Dynamic (')) {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.textContent = r.dt;
        btn.addEventListener('click', () => vscode.postMessage({ type: 'center', generation: latestGeneration, payload: { doctype: r.dt } }));
        tdDt.appendChild(btn);
      } else {
        tdDt.textContent = r.dt;
      }
      tr.appendChild(tdDt);
      const tdField = document.createElement('td'); tdField.textContent = r.field; tr.appendChild(tdField);
      const tdKind = document.createElement('td'); tdKind.textContent = r.kind; tr.appendChild(tdKind);
      const tdCust = document.createElement('td'); tdCust.textContent = r.custom ? 'Custom' : 'Base'; tr.appendChild(tdCust);
      listBody.appendChild(tr);
    }

    viewport.replaceChildren();
    const incoming = filteredIn.slice(0, 18);
    const outgoing = filteredOut.slice(0, 18);

    const maxRows = Math.max(1, incoming.length, outgoing.length);
    const canvasH = Math.max(560, maxRows * 56 + 100);
    const centerX = 435;
    const centerY = Math.round(canvasH / 2) - 46;
    const nodeW = 220;
    const nodeH = 42;

    incoming.forEach((item, idx) => {
      const y = 40 + idx * 54;
      const x = 40;
      const path = el('path', {
        class: 'edge edge-in' + (item.is_custom ? ' edge-custom' : ''),
        d: 'M ' + (x + nodeW) + ' ' + (y + nodeH / 2) + ' C ' + (x + nodeW + 90) + ' ' + (y + nodeH / 2) + ', ' + (centerX - 90) + ' ' + (centerY + 46) + ', ' + centerX + ' ' + (centerY + 46),
      });
      viewport.appendChild(path);
      viewport.appendChild(el('text', { class: 'edge-label', x: x + nodeW + 12, y: y + nodeH / 2 - 4 }, item.fieldname));

      const g = el('g', { class: 'node-card', transform: 'translate(' + x + ',' + y + ')' });
      g.appendChild(el('rect', { width: nodeW, height: nodeH }));
      g.appendChild(el('text', { class: 'node-title', x: 10, y: 18 }, item.source_doctype.slice(0, 26)));
      g.appendChild(el('text', { class: 'node-meta', x: 10, y: 33 }, item.app + ' · ' + item.fieldtype + (item.is_custom ? ' [Custom]' : '')));
      g.addEventListener('click', () => vscode.postMessage({ type: 'center', generation: latestGeneration, payload: { doctype: item.source_doctype } }));
      viewport.appendChild(g);
    });

    outgoing.forEach((item, idx) => {
      const y = 40 + idx * 54;
      const x = 830;
      const isTable = item.fieldtype === 'Table' || item.fieldtype === 'Table MultiSelect';
      const path = el('path', {
        class: 'edge ' + (isTable ? 'edge-table' : 'edge-out') + (item.is_custom ? ' edge-custom' : ''),
        d: 'M ' + (centerX + 230) + ' ' + (centerY + 46) + ' C ' + (centerX + 310) + ' ' + (centerY + 46) + ', ' + (x - 90) + ' ' + (y + nodeH / 2) + ', ' + x + ' ' + (y + nodeH / 2),
      });
      viewport.appendChild(path);
      viewport.appendChild(el('text', { class: 'edge-label', x: x - 110, y: y + nodeH / 2 - 4 }, item.fieldname));

      const g = el('g', { class: 'node-card', transform: 'translate(' + x + ',' + y + ')' });
      g.appendChild(el('rect', { width: nodeW, height: nodeH }));
      g.appendChild(el('text', { class: 'node-title', x: 10, y: 18 }, item.target_doctype.slice(0, 26)));
      g.appendChild(el('text', { class: 'node-meta', x: 10, y: 33 }, item.fieldtype + (item.is_custom ? ' [Custom]' : '')));
      if (!item.target_doctype.startsWith('Dynamic (')) {
        g.addEventListener('click', () => vscode.postMessage({ type: 'center', generation: latestGeneration, payload: { doctype: item.target_doctype } }));
      }
      viewport.appendChild(g);
    });

    const cg = el('g', { class: 'node-card node-center', transform: 'translate(' + centerX + ',' + centerY + ')' });
    cg.appendChild(el('rect', { width: 230, height: 92 }));
    cg.appendChild(el('text', { class: 'node-title', x: 14, y: 24 }, c.doctype.slice(0, 26)));
    cg.appendChild(el('text', { class: 'node-meta', x: 14, y: 42 }, c.app + ' · ' + c.module));
    cg.appendChild(el('text', { class: 'node-meta', x: 14, y: 59 }, 'Fields: ' + c.field_count + ' · Custom: ' + customTotal + ' · PS: ' + (cust.property_setter_count || 0)));
    cg.appendChild(el('text', { class: 'node-meta', x: 14, y: 76 }, 'Hooks: ' + (cust.doc_events_count || 0) + ' ev · ' + (cust.override_count || 0) + ' ov · ' + (cust.client_script_count || 0) + ' js'));
    cg.addEventListener('click', () => {
      if (c.openToken) {
        vscode.postMessage({ type: 'openPath', generation: latestGeneration, payload: { token: c.openToken, extensions: ['.py', '.js', '.json'] } });
      }
    });
    viewport.appendChild(cg);
  }

  document.getElementById('btn-mode-graph').addEventListener('click', () => { viewMode = 'graph'; persistState(); render(); });
  document.getElementById('btn-mode-list').addEventListener('click', () => { viewMode = 'list'; persistState(); render(); });
  kindSel.addEventListener('change', () => { kindFilter = kindSel.value; persistState(); render(); });
  searchInp.addEventListener('input', () => { searchQuery = searchInp.value; persistState(); render(); });
  document.getElementById('btn-in').addEventListener('click', () => { showIncoming = !showIncoming; persistState(); render(); });
  document.getElementById('btn-out').addEventListener('click', () => { showOutgoing = !showOutgoing; persistState(); render(); });
  document.getElementById('btn-custom').addEventListener('click', () => { customOnly = !customOnly; persistState(); render(); });
  document.getElementById('btn-open-py').addEventListener('click', () => {
    if (graphData?.center?.openToken) { vscode.postMessage({ type: 'openPath', generation: latestGeneration, payload: { token: graphData.center.openToken, extensions: ['.py'] } }); }
  });
  document.getElementById('btn-open-js').addEventListener('click', () => {
    if (graphData?.center?.openToken) { vscode.postMessage({ type: 'openPath', generation: latestGeneration, payload: { token: graphData.center.openToken, extensions: ['.js'] } }); }
  });
  document.getElementById('btn-open-json').addEventListener('click', () => {
    if (graphData?.center?.openToken) { vscode.postMessage({ type: 'openPath', generation: latestGeneration, payload: { token: graphData.center.openToken, extensions: ['.json'] } }); }
  });
  document.getElementById('btn-reset').addEventListener('click', () => {
    tx = 0; ty = 0; scale = 1; applyTransform();
  });

  window.addEventListener('message', (event) => {
    const msg = event.data;
    if (msg && msg.type === 'graph' && msg.payload) {
      if (typeof msg.generation === 'number') {
        if (msg.generation < latestGeneration) { return; }
        latestGeneration = msg.generation;
      }
      graphData = msg.payload;
      tx = 0; ty = 0; scale = 1; applyTransform();
      render();
    }
  });

  syncToolbarButtons();
  vscode.postMessage({ type: 'ready' });
</script>
</body>
</html>`;
    }
}

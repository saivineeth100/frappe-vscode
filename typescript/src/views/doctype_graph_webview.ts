import * as vscode from 'vscode';
import { IDocTypeGraphData, TreeViewHelper } from '../tree_view_helper';
import { createWebviewCsp } from './webview_utils';

export class DocTypeGraphPanel implements vscode.Disposable {
    private panel?: vscode.WebviewPanel;
    private currentDocType?: string;

    constructor(
        private readonly treeViewHelper: TreeViewHelper,
        private readonly onOpenPath: (dirPath: string, extensions: string[]) => Promise<void>,
    ) {}

    public async show(doctype: string): Promise<void> {
        const graph = await this.treeViewHelper.getDocTypeGraph(doctype);
        if (!graph) {
            vscode.window.showWarningMessage(`Could not load relationship graph for DocType "${doctype}".`);
            return;
        }
        this.currentDocType = graph.center.doctype;

        if (!this.panel) {
            this.panel = vscode.window.createWebviewPanel(
                'frappe.doctypeGraph',
                `DocType Graph: ${graph.center.doctype}`,
                vscode.ViewColumn.Active,
                { enableScripts: true, retainContextWhenHidden: true },
            );
            this.panel.webview.html = this.buildHtml(this.panel.webview);

            this.panel.webview.onDidReceiveMessage(
                async (msg: { type?: string; doctype?: string; dirPath?: string; extensions?: string[] }) => {
                    if (!msg || typeof msg.type !== 'string') {
                        return;
                    }
                    if (msg.type === 'ready' && this.currentDocType) {
                        const fresh = await this.treeViewHelper.getDocTypeGraph(this.currentDocType);
                        if (fresh && this.panel) {
                            void this.panel.webview.postMessage({ type: 'graph', payload: fresh });
                        }
                        return;
                    }
                    if (msg.type === 'center' && typeof msg.doctype === 'string' && msg.doctype) {
                        await this.show(msg.doctype);
                        return;
                    }
                    if (msg.type === 'openPath' && typeof msg.dirPath === 'string') {
                        const exts = Array.isArray(msg.extensions)
                            ? msg.extensions.filter((e) => typeof e === 'string')
                            : ['.py', '.js', '.json'];
                        await this.onOpenPath(msg.dirPath, exts);
                    }
                },
            );

            this.panel.onDidDispose(() => {
                this.panel = undefined;
            });
        } else {
            this.panel.title = `DocType Graph: ${graph.center.doctype}`;
            this.panel.reveal(vscode.ViewColumn.Active);
        }

        void this.panel.webview.postMessage({ type: 'graph', payload: graph });
    }

    public dispose(): void {
        this.panel?.dispose();
        this.panel = undefined;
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
  }
  .toolbar-left {
    display: flex;
    align-items: center;
    gap: 10px;
    min-width: 0;
  }
  .title {
    font-weight: 600;
    font-size: 13px;
    white-space: nowrap;
  }
  .subtitle {
    color: var(--vscode-descriptionForeground);
    font-size: 11px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .toolbar-right {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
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
  button:hover {
    background: var(--vscode-button-secondaryHoverBackground);
  }
  button.active {
    background: var(--vscode-button-background);
    color: var(--vscode-button-foreground);
  }
  .canvas-wrap {
    position: relative;
    flex: 1;
    overflow: hidden;
    cursor: grab;
  }
  .canvas-wrap:active { cursor: grabbing; }
  svg {
    width: 100%;
    height: 100%;
    display: block;
    user-select: none;
  }
  .edge {
    fill: none;
    stroke-width: 1.5;
    opacity: 0.72;
  }
  .edge-in { stroke: var(--vscode-charts-green, #3fb950); }
  .edge-out { stroke: var(--vscode-charts-blue, #3794ff); }
  .edge-table { stroke: var(--vscode-charts-orange, #d18616); stroke-dasharray: 4 3; }
  .edge-custom { stroke-width: 2; }
  .edge-label {
    font-size: 10px;
    fill: var(--vscode-descriptionForeground);
    pointer-events: none;
  }
  .node-card {
    cursor: pointer;
    transition: opacity 0.12s ease;
  }
  .node-card rect {
    rx: 6;
    ry: 6;
    fill: var(--vscode-editorWidget-background, #252526);
    stroke: var(--vscode-widget-border, rgba(128,128,128,0.35));
    stroke-width: 1.2;
  }
  .node-card:hover rect {
    stroke: var(--vscode-focusBorder, #007fd4);
    stroke-width: 1.8;
  }
  .node-center rect {
    fill: var(--vscode-sideBar-background, #1e1e1e);
    stroke: var(--vscode-charts-blue, #3794ff);
    stroke-width: 2;
  }
  .node-title {
    font-size: 12px;
    font-weight: 600;
    fill: var(--vscode-foreground);
  }
  .node-meta {
    font-size: 10px;
    fill: var(--vscode-descriptionForeground);
  }
  .legend {
    position: absolute;
    bottom: 10px;
    left: 12px;
    display: flex;
    gap: 12px;
    font-size: 11px;
    color: var(--vscode-descriptionForeground);
    background: var(--vscode-editorWidget-background, rgba(30,30,30,0.85));
    padding: 4px 10px;
    border-radius: 4px;
    border: 1px solid var(--vscode-widget-border, rgba(128,128,128,0.22));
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
      <button id="btn-in" class="active">Incoming</button>
      <button id="btn-out" class="active">Outgoing</button>
      <button id="btn-custom">Custom Only</button>
      <button id="btn-open-py">Open .py</button>
      <button id="btn-open-js">Open .js</button>
      <button id="btn-open-json">Open .json</button>
      <button id="btn-reset">Reset View</button>
    </div>
  </div>
  <div class="canvas-wrap" id="wrap">
    <svg id="svg" viewBox="0 0 1100 700">
      <g id="viewport"></g>
    </svg>
    <div class="legend">
      <span><span class="dot" style="background: var(--vscode-charts-green, #3fb950);"></span>Incoming Link</span>
      <span><span class="dot" style="background: var(--vscode-charts-blue, #3794ff);"></span>Outgoing Link</span>
      <span><span class="dot" style="background: var(--vscode-charts-orange, #d18616);"></span>Child Table</span>
      <span>Click any linked node to re-center</span>
    </div>
  </div>

<script nonce="${nonce}">
  const vscode = acquireVsCodeApi();
  const SVG_NS = 'http://www.w3.org/2000/svg';
  const viewport = document.getElementById('viewport');
  const wrap = document.getElementById('wrap');
  const hdrTitle = document.getElementById('hdr-title');
  const hdrSub = document.getElementById('hdr-sub');

  let graphData = null;
  let showIncoming = true;
  let showOutgoing = true;
  let customOnly = false;
  let tx = 0, ty = 0, scale = 1;
  let dragging = false, startX = 0, startY = 0;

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

  function render() {
    if (!graphData) { return; }
    const c = graphData.center;
    const cust = graphData.customizations || {};
    const customTotal = Object.values(cust.custom_fields_by_app || {}).reduce((a, b) => a + b, 0);
    hdrTitle.textContent = c.doctype;
    hdrSub.textContent = c.app + ' · ' + c.module + ' · ' + c.field_count + ' fields · ' +
      customTotal + ' custom · ' + (cust.doc_events_count || 0) + ' doc_events · ' +
      (cust.override_count || 0) + ' overrides';

    viewport.replaceChildren();

    const incoming = showIncoming
      ? (graphData.incoming || []).filter((x) => !customOnly || x.is_custom).slice(0, 18)
      : [];
    const outgoing = showOutgoing
      ? (graphData.outgoing || []).filter((x) => !customOnly || x.is_custom).slice(0, 18)
      : [];

    const maxRows = Math.max(1, incoming.length, outgoing.length);
    const canvasH = Math.max(560, maxRows * 56 + 100);
    const centerX = 435;
    const centerY = Math.round(canvasH / 2) - 46;
    const nodeW = 220;
    const nodeH = 42;

    // Draw incoming nodes & edges (left)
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
      g.addEventListener('click', () => vscode.postMessage({ type: 'center', doctype: item.source_doctype }));
      viewport.appendChild(g);
    });

    // Draw outgoing nodes & edges (right)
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
        g.addEventListener('click', () => vscode.postMessage({ type: 'center', doctype: item.target_doctype }));
      }
      viewport.appendChild(g);
    });

    // Center node
    const cg = el('g', { class: 'node-card node-center', transform: 'translate(' + centerX + ',' + centerY + ')' });
    cg.appendChild(el('rect', { width: 230, height: 92 }));
    cg.appendChild(el('text', { class: 'node-title', x: 14, y: 24 }, c.doctype.slice(0, 26)));
    cg.appendChild(el('text', { class: 'node-meta', x: 14, y: 42 }, c.app + ' · ' + c.module));
    cg.appendChild(el('text', { class: 'node-meta', x: 14, y: 59 }, 'Fields: ' + c.field_count + ' · Custom: ' + customTotal + ' · PS: ' + (cust.property_setter_count || 0)));
    cg.appendChild(el('text', { class: 'node-meta', x: 14, y: 76 }, 'Hooks: ' + (cust.doc_events_count || 0) + ' ev · ' + (cust.override_count || 0) + ' ov · ' + (cust.client_script_count || 0) + ' js'));
    cg.addEventListener('click', () => {
      if (c.dir_path) {
        vscode.postMessage({ type: 'openPath', dirPath: c.dir_path, extensions: ['.py', '.js', '.json'] });
      }
    });
    viewport.appendChild(cg);
  }

  document.getElementById('btn-in').addEventListener('click', (ev) => {
    showIncoming = !showIncoming;
    ev.target.classList.toggle('active', showIncoming);
    render();
  });
  document.getElementById('btn-out').addEventListener('click', (ev) => {
    showOutgoing = !showOutgoing;
    ev.target.classList.toggle('active', showOutgoing);
    render();
  });
  document.getElementById('btn-custom').addEventListener('click', (ev) => {
    customOnly = !customOnly;
    ev.target.classList.toggle('active', customOnly);
    render();
  });
  document.getElementById('btn-open-py').addEventListener('click', () => {
    if (graphData?.center?.dir_path) { vscode.postMessage({ type: 'openPath', dirPath: graphData.center.dir_path, extensions: ['.py'] }); }
  });
  document.getElementById('btn-open-js').addEventListener('click', () => {
    if (graphData?.center?.dir_path) { vscode.postMessage({ type: 'openPath', dirPath: graphData.center.dir_path, extensions: ['.js'] }); }
  });
  document.getElementById('btn-open-json').addEventListener('click', () => {
    if (graphData?.center?.dir_path) { vscode.postMessage({ type: 'openPath', dirPath: graphData.center.dir_path, extensions: ['.json'] }); }
  });
  document.getElementById('btn-reset').addEventListener('click', () => {
    tx = 0; ty = 0; scale = 1; applyTransform();
  });

  window.addEventListener('message', (event) => {
    const msg = event.data;
    if (msg && msg.type === 'graph' && msg.payload) {
      graphData = msg.payload;
      tx = 0; ty = 0; scale = 1; applyTransform();
      render();
    }
  });

  vscode.postMessage({ type: 'ready' });
</script>
</body>
</html>`;
    }
}

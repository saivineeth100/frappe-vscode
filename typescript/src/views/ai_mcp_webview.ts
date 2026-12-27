import * as vscode from 'vscode';
import { IHooksSummary, IMcpStatusSummary, TreeViewHelper } from '../tree_view_helper';
import { WebviewRegistry, WebviewSession } from './webview_session';
import { createWebviewCsp } from './webview_utils';

interface OpaqueHookViewItem {
    app: string;
    hook: string;
    line: number;
    raw: string;
    token: string;
}

interface WebviewStatePayload {
    ready: boolean;
    error?: string;
    mode: string;
    coverage: string;
    pythonVersion: string;
    mcpRunning: boolean;
    mcpPort?: number | null;
    mcpToolCount: number;
    mcpResourceCount: number;
    mcpPromptCount: number;
    mcpEnabled: boolean;
    hooks?: {
        docEventCount: number;
        overrideCount: number;
        opaqueCount: number;
        opaqueHooks: OpaqueHookViewItem[];
    };
}

const AI_ALLOWED_MESSAGES: ReadonlySet<string> = new Set(['ready', 'openLogs', 'openFile', 'command']);

const ALLOWED_ACTION_COMMANDS: Record<string, string> = {
    exportMcp: 'frappe-vscode.copyMcpConfig',
    syncSkills: 'frappe-vscode.syncSkills',
    reindexBench: 'frappe-vscode.reindexBench',
};

export class FrappeAiWebviewProvider implements vscode.WebviewViewProvider, vscode.Disposable {
    private static readonly viewId = 'frappe_ai_mcp';
    private view?: vscode.WebviewView;
    private session?: WebviewSession;
    private readonly stateSubscription: vscode.Disposable;

    constructor(
        private readonly treeViewHelper: TreeViewHelper,
        private readonly onShowMcpLogs: () => void,
        private readonly webviewRegistry?: WebviewRegistry,
    ) {
        this.stateSubscription = this.treeViewHelper.onDidChangeAiState(() => {
            void this.postState();
        });
    }

    resolveWebviewView(webviewView: vscode.WebviewView): void {
        this.view = webviewView;
        webviewView.webview.options = {
            enableScripts: true,
        };
        const session = new WebviewSession({
            viewId: FrappeAiWebviewProvider.viewId,
            allowedMessageTypes: AI_ALLOWED_MESSAGES,
            postMessage: (msg) => webviewView.webview.postMessage(msg),
        });
        this.session = session;
        try {
            this.webviewRegistry?.register(session);
        } catch {
            // Keep sidebar functional even if panel registry is saturated.
        }
        webviewView.webview.html = this.buildHtml(webviewView.webview);

        session.registerDisposable(
            webviewView.webview.onDidReceiveMessage(async (raw: unknown) => {
                await session.handleBoundedMessage(raw, async (validated) => {
                    const payload =
                        typeof validated.payload === 'object' && validated.payload !== null
                            ? (validated.payload as Record<string, unknown>)
                            : {};
                    if (validated.type === 'ready') {
                        await this.postState();
                        return;
                    }
                    if (validated.type === 'openLogs') {
                        this.onShowMcpLogs();
                        return;
                    }
                    if (validated.type === 'openFile' && typeof payload.token === 'string') {
                        const target = session.resolveNavigationToken(payload.token);
                        if (target) {
                            await vscode.commands.executeCommand(
                                'frappe-vscode.openFileAtLine',
                                target.filePath,
                                target.line ?? 1,
                            );
                        }
                        return;
                    }
                    if (validated.type === 'command' && typeof payload.action === 'string') {
                        const targetCommand = ALLOWED_ACTION_COMMANDS[payload.action];
                        if (targetCommand) {
                            await vscode.commands.executeCommand(targetCommand);
                        }
                    }
                });
            }),
        );

        session.registerDisposable(
            webviewView.onDidChangeVisibility(() => {
                session.handleVisibilityChange(webviewView.visible);
                if (webviewView.visible) {
                    void this.postState();
                }
            }),
        );

        webviewView.onDidDispose(() => {
            this.webviewRegistry?.unregister(FrappeAiWebviewProvider.viewId);
            session.dispose();
            if (this.session === session) {
                this.session = undefined;
            }
            if (this.view === webviewView) {
                this.view = undefined;
            }
        });
    }

    async postState(): Promise<void> {
        if (!this.view || !this.view.visible || !this.session || this.session.isDisposed) {
            return;
        }
        const session = this.session;
        const gen = session.nextGeneration();
        const signal = session.createReadSignal();
        const mcpEnabled = vscode.workspace.getConfiguration('frappe-vscode').get<boolean>('mcp.enabled', true);

        if (!this.treeViewHelper.serverInitialized) {
            session.postProjection(gen, {
                type: 'state',
                generation: gen,
                payload: {
                    ready: false,
                    error: this.treeViewHelper.lastErrorMessage,
                    mode: this.treeViewHelper.benchInfo?.mode ?? 'bench',
                    coverage: 'initializing',
                    pythonVersion: this.treeViewHelper.benchInfo?.pythonVersion ?? '?',
                    mcpRunning: false,
                    mcpPort: null,
                    mcpToolCount: 0,
                    mcpResourceCount: 0,
                    mcpPromptCount: 0,
                    mcpEnabled,
                } satisfies WebviewStatePayload,
            });
            return;
        }

        const [mcpStatus, hooksSummary]: [IMcpStatusSummary | undefined, IHooksSummary | undefined] = await Promise.all(
            [this.treeViewHelper.getMcpStatus(), this.treeViewHelper.getHooksSummary()],
        );

        if (signal.aborted || !this.view || session.isDisposed || session.currentGeneration !== gen) {
            return;
        }

        const tokenizedHooks = hooksSummary
            ? {
                  docEventCount: hooksSummary.docEventCount,
                  overrideCount: hooksSummary.overrideCount,
                  opaqueCount: hooksSummary.opaqueCount,
                  opaqueHooks: (hooksSummary.opaqueHooks ?? []).map((item) => ({
                      app: item.app,
                      hook: item.hook,
                      line: item.line,
                      raw: item.raw,
                      token: session.registerNavigationToken({ filePath: item.file, line: item.line }),
                  })),
              }
            : undefined;

        session.postProjection(gen, {
            type: 'state',
            generation: gen,
            payload: {
                ready: true,
                mode: this.treeViewHelper.benchInfo?.mode ?? mcpStatus?.mode ?? 'bench',
                coverage: hooksSummary && hooksSummary.opaqueCount > 0 ? 'partial (opaque hooks)' : 'complete',
                pythonVersion: this.treeViewHelper.benchInfo?.pythonVersion ?? '?',
                mcpRunning: Boolean(mcpStatus?.running),
                mcpPort: mcpStatus?.port ?? null,
                mcpToolCount: mcpStatus?.toolCount ?? 0,
                mcpResourceCount: mcpStatus?.resourceCount ?? 0,
                mcpPromptCount: mcpStatus?.promptCount ?? 0,
                mcpEnabled,
                hooks: tokenizedHooks,
            } satisfies WebviewStatePayload,
        });
    }

    dispose(): void {
        this.stateSubscription.dispose();
        this.session?.dispose();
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
  :root {
    --gap: 8px;
  }
  * {
    box-sizing: border-box;
  }
  body {
    margin: 0;
    padding: 10px 12px 12px;
    color: var(--vscode-foreground);
    font-family: var(--vscode-font-family);
    font-size: var(--vscode-font-size);
    line-height: 1.4;
  }
  .card {
    border: 1px solid var(--vscode-widget-border, var(--vscode-panel-border, rgba(128, 128, 128, 0.25)));
    border-radius: 5px;
    padding: 8px 10px;
    margin-bottom: 10px;
    background: var(--vscode-editorWidget-background, transparent);
  }
  .row {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 8px;
    padding: 3px 0;
  }
  .row + .row {
    border-top: 1px solid var(--vscode-widget-border, rgba(128, 128, 128, 0.14));
  }
  .label {
    color: var(--vscode-descriptionForeground);
    font-size: 0.92em;
    white-space: nowrap;
  }
  .value {
    font-weight: 500;
    text-align: right;
    overflow-wrap: anywhere;
    display: inline-flex;
    align-items: center;
    justify-content: flex-end;
    gap: 5px;
  }
  .dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    flex-shrink: 0;
    background: var(--vscode-descriptionForeground);
  }
  .dot.ok {
    background: var(--vscode-charts-green, #388a34);
  }
  .dot.warn {
    background: var(--vscode-editorWarning-foreground, #cca700);
  }
  .dot.err {
    background: var(--vscode-errorForeground, #f14c4c);
  }
  .opaque-list {
    margin: 6px 0 0;
    padding: 6px 0 0;
    border-top: 1px solid var(--vscode-widget-border, rgba(128, 128, 128, 0.18));
    list-style: none;
  }
  .opaque-item {
    display: block;
    color: var(--vscode-textLink-foreground);
    cursor: pointer;
    font-size: 0.9em;
    padding: 2px 0;
    text-decoration: none;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .opaque-item:hover {
    text-decoration: underline;
  }
  .actions {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .actions-row {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 6px;
  }
  button {
    appearance: none;
    border: none;
    border-radius: 3px;
    padding: 5px 10px;
    font-family: inherit;
    font-size: inherit;
    cursor: pointer;
    text-align: center;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  button.primary {
    width: 100%;
    background: var(--vscode-button-background);
    color: var(--vscode-button-foreground);
  }
  button.primary:hover {
    background: var(--vscode-button-hoverBackground);
  }
  button.secondary {
    background: var(--vscode-button-secondaryBackground);
    color: var(--vscode-button-secondaryForeground);
  }
  button.secondary:hover {
    background: var(--vscode-button-secondaryHoverBackground);
  }
  .footer-link {
    margin-top: 8px;
    text-align: right;
  }
  .footer-link button {
    background: transparent;
    color: var(--vscode-textLink-foreground);
    padding: 0;
    font-size: 0.9em;
  }
  .footer-link button:hover {
    text-decoration: underline;
  }
</style>
</head>
<body>
  <div class="card" id="status-card">
    <div class="row">
      <span class="label">Bench</span>
      <span class="value" id="bench-val">Loading...</span>
    </div>
    <div class="row">
      <span class="label">MCP</span>
      <span class="value" id="mcp-val"><span class="dot"></span><span>Starting...</span></span>
    </div>
    <div class="row">
      <span class="label">Coverage</span>
      <span class="value" id="coverage-val">-</span>
    </div>
    <div class="row">
      <span class="label">Hooks</span>
      <span class="value" id="hooks-val">-</span>
    </div>
    <ul class="opaque-list" id="opaque-list" hidden></ul>
  </div>

  <div class="actions">
    <button class="primary" data-command="exportMcp" title="Export ready-to-use .mcp.json for external AI clients">
      Export .mcp.json
    </button>
    <div class="actions-row">
      <button class="secondary" data-command="syncSkills" title="Sync Frappe/ERPNext skills into .agents, .github, and .cursor">
        Sync AI Skills
      </button>
      <button class="secondary" data-command="reindexBench" title="Clear and rebuild SQLite bench index">
        Reindex Cache
      </button>
    </div>
  </div>

  <div class="footer-link">
    <button id="open-logs">Open AI / MCP Logs</button>
  </div>

<script nonce="${nonce}">
  const vscode = acquireVsCodeApi();
  const benchEl = document.getElementById('bench-val');
  const mcpEl = document.getElementById('mcp-val');
  const coverageEl = document.getElementById('coverage-val');
  const hooksEl = document.getElementById('hooks-val');
  const opaqueListEl = document.getElementById('opaque-list');
  let latestGeneration = 0;

  document.querySelectorAll('button[data-command]').forEach((btn) => {
    btn.addEventListener('click', () => {
      vscode.postMessage({ type: 'command', generation: latestGeneration, payload: { action: btn.dataset.command } });
    });
  });

  document.getElementById('open-logs').addEventListener('click', () => {
    vscode.postMessage({ type: 'openLogs', generation: latestGeneration });
  });

  function setStatusContent(el, dotClass, text) {
    el.replaceChildren();
    if (dotClass) {
      const dot = document.createElement('span');
      dot.className = 'dot ' + dotClass;
      el.appendChild(dot);
    }
    const span = document.createElement('span');
    span.textContent = text;
    el.appendChild(span);
  }

  window.addEventListener('message', (event) => {
    const msg = event.data;
    if (!msg || msg.type !== 'state') {
      return;
    }
    if (typeof msg.generation === 'number') {
      if (msg.generation < latestGeneration) {
        return;
      }
      latestGeneration = msg.generation;
    }
    const s = msg.payload || {};

    if (!s.ready) {
      benchEl.textContent = s.error ? 'Setup needed' : 'Indexing...';
      setStatusContent(mcpEl, s.error ? 'err' : '', s.mcpEnabled ? (s.error ? 'Stopped' : 'Starting...') : 'Disabled');
      coverageEl.textContent = s.coverage || 'initializing';
      hooksEl.textContent = '-';
      opaqueListEl.hidden = true;
      opaqueListEl.replaceChildren();
      return;
    }

    benchEl.textContent = (s.mode || 'bench') + ' · Python ' + (s.pythonVersion || '?');
    coverageEl.textContent = s.coverage || 'complete';

    if (s.mcpRunning && s.mcpPort) {
      const counts =
        (s.mcpToolCount || 0) + ' tools · ' +
        (s.mcpResourceCount || 0) + ' res · ' +
        (s.mcpPromptCount || 0) + ' prompts';
      setStatusContent(mcpEl, 'ok', '127.0.0.1:' + s.mcpPort + ' · ' + counts);
    } else if (!s.mcpEnabled) {
      setStatusContent(mcpEl, '', 'Disabled');
    } else {
      setStatusContent(mcpEl, 'warn', 'Stopped');
    }

    const hooks = s.hooks;
    if (!hooks) {
      hooksEl.textContent = '-';
      opaqueListEl.hidden = true;
      opaqueListEl.replaceChildren();
      return;
    }

    const baseText = hooks.docEventCount + ' events · ' + hooks.overrideCount + ' overrides';
    if (hooks.opaqueCount > 0) {
      setStatusContent(hooksEl, 'warn', baseText + ' · ' + hooks.opaqueCount + ' opaque');
      opaqueListEl.replaceChildren();
      for (const item of hooks.opaqueHooks || []) {
        const a = document.createElement('a');
        a.className = 'opaque-item';
        a.textContent = item.app + ': ' + item.hook + ' (L' + item.line + ')';
        a.title = item.app + ' · ' + item.hook + ' (L' + item.line + ') — ' + item.raw;
        a.addEventListener('click', (ev) => {
          ev.preventDefault();
          vscode.postMessage({ type: 'openFile', generation: latestGeneration, payload: { token: item.token } });
        });
        opaqueListEl.appendChild(a);
      }
      opaqueListEl.hidden = (hooks.opaqueHooks || []).length === 0;
    } else {
      hooksEl.textContent = baseText;
      opaqueListEl.hidden = true;
      opaqueListEl.replaceChildren();
    }
  });

  vscode.postMessage({ type: 'ready' });
</script>
</body>
</html>`;
    }
}

import { buildStrictCsp, escapeHtml, validateClosedMessage } from '../views/webview_session';

/**
 * Pure core for the reusable centered VS Code-themed Webview approval & progress dialog.
 *
 * Supports multi-step workflows inside a single viewport-bounded card:
 * - Approval step (`renderApprovalDialogHtml`) with pinned header & footer buttons
 * - Live progress step (`renderApprovalProgressHtml`) with indeterminate bar & streaming log
 * - Error summary step (`renderApprovalErrorHtml`) with log tail & Close button
 *
 * Zero VS Code imports so rendering, escaping, CSP, and closed-message
 * validation stay deterministic and unit-testable in the fast Node TDD loop.
 */

export const ApprovalDialogAction = {
    Approve: 'approve',
    Cancel: 'cancel',
} as const;
export type ApprovalDialogAction = (typeof ApprovalDialogAction)[keyof typeof ApprovalDialogAction];

export interface ApprovalContextFact {
    readonly label: string;
    readonly value: string;
}

export interface ApprovalPreviewItem {
    readonly label: string;
    readonly description?: string;
    readonly detail?: string;
}

export interface ThemedApprovalOptions {
    readonly title: string;
    readonly confirmLabel: string;
    readonly confirmIcon?: string;
    readonly cancelLabel?: string;
    readonly summary?: string;
    readonly contextFacts?: readonly ApprovalContextFact[];
    readonly commandPreview?: string;
    readonly previewItems?: readonly ApprovalPreviewItem[];
    readonly previewSectionTitle?: string;
    readonly maxPreviewItems?: number;
}

export interface ApprovalProgressOptions {
    readonly title: string;
    readonly statusText: string;
    readonly commandPreview?: string;
    readonly initialLog?: string;
    readonly cancellable?: boolean;
}

export interface ApprovalErrorOptions {
    readonly title: string;
    readonly message: string;
    readonly logTail?: string;
    readonly closeLabel?: string;
}

const ALLOWED_ACTIONS: ReadonlySet<string> = new Set([ApprovalDialogAction.Approve, ApprovalDialogAction.Cancel]);
const DEFAULT_MAX_PREVIEW_ITEMS = 10;

const SHARED_STYLES = `
  * { box-sizing: border-box; }
  html, body {
    margin: 0;
    padding: 0;
    height: 100vh;
    width: 100%;
    overflow: hidden;
    font-family: var(--vscode-font-family, system-ui, -apple-system, sans-serif);
    font-size: var(--vscode-font-size, 13px);
    color: var(--vscode-foreground);
    background: var(--vscode-editor-background);
  }
  .backdrop {
    height: 100vh;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 12px 16px;
  }
  .dialog {
    width: 100%;
    max-width: 600px;
    max-height: calc(100vh - 24px);
    display: flex;
    flex-direction: column;
    background: var(--vscode-editorWidget-background, var(--vscode-sideBar-background));
    border: 1px solid var(--vscode-editorWidget-border, var(--vscode-widget-border, rgba(128,128,128,0.35)));
    border-radius: 10px;
    box-shadow: 0 14px 36px var(--vscode-widget-shadow, rgba(0, 0, 0, 0.35));
    overflow: hidden;
  }
  .header {
    flex-shrink: 0;
    display: flex;
    align-items: flex-start;
    gap: 12px;
    padding: 14px 18px 12px;
    border-bottom: 1px solid var(--vscode-panel-border, rgba(128,128,128,0.2));
  }
  .icon-badge {
    width: 32px;
    height: 32px;
    border-radius: 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    color: var(--vscode-button-foreground);
    background: var(--vscode-button-background);
  }
  .icon-badge.error {
    color: var(--vscode-errorForeground, #fff);
    background: var(--vscode-inputValidation-errorBackground, rgba(220, 38, 38, 0.25));
    border: 1px solid var(--vscode-inputValidation-errorBorder, rgba(220, 38, 38, 0.6));
  }
  .title-wrap { min-width: 0; flex: 1; }
  h1 {
    margin: 0;
    font-size: 14.5px;
    font-weight: 600;
    line-height: 1.35;
    color: var(--vscode-foreground);
    word-break: break-word;
  }
  .summary {
    margin: 3px 0 0;
    font-size: 12px;
    color: var(--vscode-descriptionForeground);
    word-break: break-word;
  }
  .progress-track {
    flex-shrink: 0;
    height: 3px;
    width: 100%;
    background: var(--vscode-panel-border, rgba(128,128,128,0.2));
    overflow: hidden;
    position: relative;
  }
  .progress-bar {
    position: absolute;
    top: 0;
    left: 0;
    height: 100%;
    width: 38%;
    background: var(--vscode-progressBar-background, var(--vscode-button-background));
    animation: slide-indeterminate 1.25s ease-in-out infinite;
  }
  @keyframes slide-indeterminate {
    0% { transform: translateX(-100%); }
    100% { transform: translateX(360%); }
  }
  .spinner {
    width: 16px;
    height: 16px;
    border: 2px solid currentColor;
    border-right-color: transparent;
    border-radius: 50%;
    animation: spin 0.8s linear infinite;
  }
  @keyframes spin {
    to { transform: rotate(360deg); }
  }
  .body {
    flex: 1 1 auto;
    min-height: 0;
    overflow-y: auto;
    padding: 12px 18px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .facts-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
    gap: 8px;
  }
  .fact {
    padding: 6px 10px;
    border-radius: 6px;
    background: var(--vscode-editor-background);
    border: 1px solid var(--vscode-panel-border, rgba(128,128,128,0.2));
    display: flex;
    flex-direction: column;
    gap: 1px;
    min-width: 0;
  }
  .fact-label {
    font-size: 10.5px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--vscode-descriptionForeground);
  }
  .fact-value {
    font-size: 12px;
    font-weight: 500;
    color: var(--vscode-foreground);
    word-break: break-all;
  }
  .section-title {
    font-size: 10.5px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--vscode-descriptionForeground);
    margin-bottom: 4px;
  }
  .cmd, .log-box {
    margin: 0;
    padding: 8px 10px;
    border-radius: 6px;
    background: var(--vscode-textCodeBlock-background, var(--vscode-editor-background));
    border: 1px solid var(--vscode-panel-border, rgba(128,128,128,0.2));
    font-family: var(--vscode-editor-font-family, monospace);
    font-size: 11.5px;
    line-height: 1.45;
    white-space: pre-wrap;
    word-break: break-word;
    overflow-y: auto;
  }
  .cmd { max-height: 96px; }
  .log-box {
    min-height: 90px;
    max-height: 220px;
    color: var(--vscode-terminal-foreground, var(--vscode-foreground));
  }
  .error-banner {
    padding: 10px 12px;
    border-radius: 6px;
    background: var(--vscode-inputValidation-errorBackground, rgba(220, 38, 38, 0.15));
    border: 1px solid var(--vscode-inputValidation-errorBorder, rgba(220, 38, 38, 0.5));
    color: var(--vscode-foreground);
    font-size: 12.5px;
    word-break: break-word;
  }
  .target-list {
    list-style: none;
    margin: 0;
    padding: 0;
    border-radius: 6px;
    border: 1px solid var(--vscode-panel-border, rgba(128,128,128,0.2));
    background: var(--vscode-editor-background);
    max-height: 135px;
    overflow-y: auto;
  }
  .target-row, .target-more {
    padding: 5px 10px;
    font-size: 12px;
    border-bottom: 1px solid var(--vscode-panel-border, rgba(128,128,128,0.14));
    display: flex;
    flex-direction: column;
    gap: 1px;
  }
  .target-row:last-child, .target-more:last-child { border-bottom: none; }
  .target-label { font-weight: 500; word-break: break-word; }
  .target-desc {
    font-family: var(--vscode-editor-font-family, monospace);
    font-size: 11px;
    color: var(--vscode-descriptionForeground);
    word-break: break-all;
  }
  .target-more { color: var(--vscode-descriptionForeground); font-style: italic; }
  .footer {
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 12px 18px;
    border-top: 1px solid var(--vscode-panel-border, rgba(128,128,128,0.2));
    background: var(--vscode-editor-background);
  }
  .hint {
    font-size: 11.5px;
    color: var(--vscode-descriptionForeground);
  }
  .actions { display: flex; gap: 8px; }
  button {
    font-family: inherit;
    font-size: 12.5px;
    font-weight: 500;
    padding: 6px 14px;
    border-radius: 4px;
    border: 1px solid transparent;
    cursor: pointer;
  }
  button:focus-visible {
    outline: 1px solid var(--vscode-focusBorder);
    outline-offset: 2px;
  }
  .btn-secondary {
    color: var(--vscode-button-secondaryForeground, var(--vscode-foreground));
    background: var(--vscode-button-secondaryBackground, transparent);
    border-color: var(--vscode-panel-border, rgba(128,128,128,0.35));
  }
  .btn-secondary:hover {
    background: var(--vscode-button-secondaryHoverBackground, rgba(128,128,128,0.18));
  }
  .btn-primary {
    color: var(--vscode-button-foreground);
    background: var(--vscode-button-background);
  }
  .btn-primary:hover {
    background: var(--vscode-button-hoverBackground);
  }
`;

function renderAccentIconSvg(icon?: string): string {
    switch (icon) {
        case 'play':
            return '<svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M4 2.5v11l9-5.5-9-5.5z"/></svg>';
        case 'debug-alt':
            return '<svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M8 1a3 3 0 0 0-3 3v1H3v1.5h1.5v2H3V10h1.5v1a3.5 3.5 0 0 0 7 0v-1H13V8.5h-1.5v-2H13V5h-2V4a3 3 0 0 0-3-3zm-1.5 3a1.5 1.5 0 1 1 3 0v1h-3V4z"/></svg>';
        case 'unlock':
            return '<svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M11 1a3 3 0 0 0-3 3v3H4a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h8a1 1 0 0 0 1-1V8a1 1 0 0 0-1-1H9.5V4a1.5 1.5 0 1 1 3 0v1H14V4a3 3 0 0 0-3-3z"/></svg>';
        case 'error':
            return '<svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M8 1.5a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13zm-.75 3.5h1.5v4.25h-1.5V5zm0 5.5h1.5V12h-1.5v-1.5z"/></svg>';
        default:
            return '<svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M8 1.2 2.5 3.5v4.3c0 3.4 2.3 6.2 5.5 7 3.2-.8 5.5-3.6 5.5-7V3.5L8 1.2zm0 1.6 4 1.7v3.3c0 2.6-1.7 4.7-4 5.4-2.3-.7-4-2.8-4-5.4V4.5l4-1.7z"/></svg>';
    }
}

function renderFactsHtml(facts: readonly ApprovalContextFact[]): string {
    const clean = facts.filter((f) => f.value.trim().length > 0);
    if (clean.length === 0) {
        return '';
    }
    const cards = clean
        .map(
            (fact) =>
                `<div class="fact"><span class="fact-label">${escapeHtml(fact.label)}</span><span class="fact-value">${escapeHtml(fact.value)}</span></div>`,
        )
        .join('');
    return `<div class="facts-grid">${cards}</div>`;
}

function renderCommandHtml(commandPreview?: string): string {
    if (!commandPreview?.trim()) {
        return '';
    }
    return `<div class="section"><div class="section-title">Command</div><pre class="cmd"><code>$ ${escapeHtml(commandPreview.trim())}</code></pre></div>`;
}

function renderPreviewListHtml(options: ThemedApprovalOptions): string {
    const items = options.previewItems ?? [];
    if (items.length === 0) {
        return '';
    }
    const limit = Math.max(1, options.maxPreviewItems ?? DEFAULT_MAX_PREVIEW_ITEMS);
    const title = options.previewSectionTitle ?? `Targets (${items.length})`;
    const rows = items
        .slice(0, limit)
        .map((entry) => {
            const desc = entry.description ? `<span class="target-desc">${escapeHtml(entry.description)}</span>` : '';
            return `<li class="target-row"><span class="target-label">${escapeHtml(entry.label)}</span>${desc}</li>`;
        })
        .join('');
    const remaining = items.length - limit;
    const more = remaining > 0 ? `<li class="target-more">… and ${remaining} more target(s)</li>` : '';
    return `<div class="section"><div class="section-title">${escapeHtml(title)}</div><ul class="target-list">${rows}${more}</ul></div>`;
}

function wrapDocument(title: string, csp: string, content: string, script: string, nonce: string): string {
    const safeCsp = csp.replace(/"/g, '');
    return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta http-equiv="Content-Security-Policy" content="${safeCsp}" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>${escapeHtml(title)}</title>
<style>${SHARED_STYLES}</style>
</head>
<body>
  <div class="backdrop">
    ${content}
  </div>
  <script nonce="${nonce}">${script}</script>
</body>
</html>`;
}

export function renderApprovalDialogHtml(options: ThemedApprovalOptions, cspSource: string): string {
    const { nonce, csp } = buildStrictCsp(cspSource);
    const title = escapeHtml(options.title);
    const summaryHtml = options.summary?.trim() ? `<p class="summary">${escapeHtml(options.summary.trim())}</p>` : '';
    const confirmLabel = escapeHtml(options.confirmLabel);
    const cancelLabel = escapeHtml(options.cancelLabel ?? 'Cancel');
    const factsHtml = renderFactsHtml(options.contextFacts ?? []);
    const commandHtml = renderCommandHtml(options.commandPreview);
    const previewHtml = renderPreviewListHtml(options);
    const iconSvg = renderAccentIconSvg(options.confirmIcon);

    const card = `<div class="dialog" role="dialog" aria-modal="true" aria-labelledby="dlg-title">
      <div class="header">
        <div class="icon-badge">${iconSvg}</div>
        <div class="title-wrap">
          <h1 id="dlg-title">${title}</h1>
          ${summaryHtml}
        </div>
      </div>
      <div class="body">
        ${factsHtml}
        ${commandHtml}
        ${previewHtml}
      </div>
      <div class="footer">
        <span class="hint">Enter to confirm · Esc to cancel</span>
        <div class="actions">
          <button id="btn-cancel" type="button" class="btn-secondary">${cancelLabel}</button>
          <button id="btn-approve" type="button" class="btn-primary">${confirmLabel}</button>
        </div>
      </div>
    </div>`;

    const script = `
    (function () {
      const vscode = acquireVsCodeApi();
      const approveBtn = document.getElementById('btn-approve');
      const cancelBtn = document.getElementById('btn-cancel');
      let sent = false;
      function decide(type) {
        if (sent) return;
        sent = true;
        vscode.postMessage({ type });
      }
      approveBtn.addEventListener('click', () => decide('approve'));
      cancelBtn.addEventListener('click', () => decide('cancel'));
      window.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
          e.preventDefault();
          decide('cancel');
        } else if (e.key === 'Enter' && document.activeElement !== cancelBtn) {
          e.preventDefault();
          decide('approve');
        }
      });
      approveBtn.focus();
    })();`;

    return wrapDocument(options.title, csp, card, script, nonce);
}

export function renderApprovalProgressHtml(options: ApprovalProgressOptions, cspSource: string): string {
    const { nonce, csp } = buildStrictCsp(cspSource);
    const title = escapeHtml(options.title);
    const statusText = escapeHtml(options.statusText);
    const commandHtml = renderCommandHtml(options.commandPreview);
    const initialLog = escapeHtml(options.initialLog ?? '');
    const cancellable = options.cancellable !== false;
    const cancelBtn = cancellable
        ? '<button id="btn-cancel" type="button" class="btn-secondary">Cancel</button>'
        : '';

    const card = `<div class="dialog" role="dialog" aria-modal="true" aria-labelledby="dlg-title">
      <div class="header">
        <div class="icon-badge"><div class="spinner" aria-hidden="true"></div></div>
        <div class="title-wrap">
          <h1 id="dlg-title">${title}</h1>
          <p class="summary">${statusText}</p>
        </div>
      </div>
      <div class="progress-track"><div class="progress-bar"></div></div>
      <div class="body">
        ${commandHtml}
        <div class="section">
          <div class="section-title">Output</div>
          <pre id="progress-log" class="log-box">${initialLog}</pre>
        </div>
      </div>
      <div class="footer">
        <span class="hint">Operation in progress…</span>
        <div class="actions">${cancelBtn}</div>
      </div>
    </div>`;

    const script = `
    (function () {
      const vscode = acquireVsCodeApi();
      const logEl = document.getElementById('progress-log');
      const cancelBtn = document.getElementById('btn-cancel');
      const MAX_CHARS = 32768;
      if (logEl) {
        logEl.scrollTop = logEl.scrollHeight;
      }
      window.addEventListener('message', (event) => {
        const msg = event.data;
        if (msg && msg.type === 'appendLog' && typeof msg.text === 'string' && logEl) {
          let next = (logEl.textContent || '') + msg.text;
          if (next.length > MAX_CHARS) {
            next = next.slice(next.length - MAX_CHARS);
          }
          logEl.textContent = next;
          logEl.scrollTop = logEl.scrollHeight;
        }
      });
      if (cancelBtn) {
        let sent = false;
        const doCancel = () => {
          if (sent) return;
          sent = true;
          cancelBtn.disabled = true;
          cancelBtn.textContent = 'Cancelling…';
          vscode.postMessage({ type: 'cancel' });
        };
        cancelBtn.addEventListener('click', doCancel);
        window.addEventListener('keydown', (e) => {
          if (e.key === 'Escape') {
            e.preventDefault();
            doCancel();
          }
        });
      }
    })();`;

    return wrapDocument(options.title, csp, card, script, nonce);
}

export function renderApprovalErrorHtml(options: ApprovalErrorOptions, cspSource: string): string {
    const { nonce, csp } = buildStrictCsp(cspSource);
    const title = escapeHtml(options.title);
    const message = escapeHtml(options.message);
    const closeLabel = escapeHtml(options.closeLabel ?? 'Close');
    const logHtml = options.logTail?.trim()
        ? `<div class="section"><div class="section-title">Output</div><pre class="log-box">${escapeHtml(options.logTail.trim())}</pre></div>`
        : '';

    const card = `<div class="dialog" role="dialog" aria-modal="true" aria-labelledby="dlg-title">
      <div class="header">
        <div class="icon-badge error">${renderAccentIconSvg('error')}</div>
        <div class="title-wrap">
          <h1 id="dlg-title">${title}</h1>
        </div>
      </div>
      <div class="body">
        <div class="error-banner">${message}</div>
        ${logHtml}
      </div>
      <div class="footer">
        <span class="hint">Press Esc or Enter to close</span>
        <div class="actions">
          <button id="btn-close" type="button" class="btn-primary">${closeLabel}</button>
        </div>
      </div>
    </div>`;

    const script = `
    (function () {
      const vscode = acquireVsCodeApi();
      const closeBtn = document.getElementById('btn-close');
      let sent = false;
      function close() {
        if (sent) return;
        sent = true;
        vscode.postMessage({ type: 'cancel' });
      }
      closeBtn.addEventListener('click', close);
      window.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' || e.key === 'Enter') {
          e.preventDefault();
          close();
        }
      });
      closeBtn.focus();
    })();`;

    return wrapDocument(options.title, csp, card, script, nonce);
}

export function parseApprovalDialogMessage(raw: unknown): ApprovalDialogAction | undefined {
    const validated = validateClosedMessage(raw, ALLOWED_ACTIONS);
    if (!validated.ok || !validated.message) {
        return undefined;
    }
    switch (validated.message.type) {
        case ApprovalDialogAction.Approve:
            return ApprovalDialogAction.Approve;
        case ApprovalDialogAction.Cancel:
            return ApprovalDialogAction.Cancel;
        default:
            return undefined;
    }
}

import { buildStrictCsp, escapeHtml, validateClosedMessage } from '../views/webview_session';

/**
 * Pure core for the reusable centered VS Code-themed Webview approval dialog.
 *
 * Zero VS Code imports so HTML rendering, escaping, CSP, and closed-message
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

const ALLOWED_ACTIONS: ReadonlySet<string> = new Set([ApprovalDialogAction.Approve, ApprovalDialogAction.Cancel]);
const DEFAULT_MAX_PREVIEW_ITEMS = 10;

function renderAccentIconSvg(icon?: string): string {
    switch (icon) {
        case 'play':
            return '<svg width="18" height="18" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M4 2.5v11l9-5.5-9-5.5z"/></svg>';
        case 'debug-alt':
            return '<svg width="18" height="18" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M8 1a3 3 0 0 0-3 3v1H3v1.5h1.5v2H3V10h1.5v1a3.5 3.5 0 0 0 7 0v-1H13V8.5h-1.5v-2H13V5h-2V4a3 3 0 0 0-3-3zm-1.5 3a1.5 1.5 0 1 1 3 0v1h-3V4z"/></svg>';
        case 'unlock':
            return '<svg width="18" height="18" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M11 1a3 3 0 0 0-3 3v3H4a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h8a1 1 0 0 0 1-1V8a1 1 0 0 0-1-1H9.5V4a1.5 1.5 0 1 1 3 0v1H14V4a3 3 0 0 0-3-3z"/></svg>';
        default:
            return '<svg width="18" height="18" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M8 1.2 2.5 3.5v4.3c0 3.4 2.3 6.2 5.5 7 3.2-.8 5.5-3.6 5.5-7V3.5L8 1.2zm0 1.6 4 1.7v3.3c0 2.6-1.7 4.7-4 5.4-2.3-.7-4-2.8-4-5.4V4.5l4-1.7z"/></svg>';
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

export function renderApprovalDialogHtml(options: ThemedApprovalOptions, cspSource: string): string {
    const { nonce, csp } = buildStrictCsp(cspSource);
    const title = escapeHtml(options.title);
    const summaryHtml = options.summary?.trim()
        ? `<p class="summary">${escapeHtml(options.summary.trim())}</p>`
        : '';
    const confirmLabel = escapeHtml(options.confirmLabel);
    const cancelLabel = escapeHtml(options.cancelLabel ?? 'Cancel');
    const factsHtml = renderFactsHtml(options.contextFacts ?? []);
    const commandHtml = renderCommandHtml(options.commandPreview);
    const previewHtml = renderPreviewListHtml(options);
    const iconSvg = renderAccentIconSvg(options.confirmIcon);

    const safeCsp = csp.replace(/"/g, '');
    return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta http-equiv="Content-Security-Policy" content="${safeCsp}" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>${title}</title>
<style>
  * { box-sizing: border-box; }
  html, body {
    margin: 0;
    padding: 0;
    min-height: 100vh;
    width: 100%;
    font-family: var(--vscode-font-family, system-ui, -apple-system, sans-serif);
    font-size: var(--vscode-font-size, 13px);
    color: var(--vscode-foreground);
    background: var(--vscode-editor-background);
  }
  .backdrop {
    min-height: 100vh;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 24px;
  }
  .dialog {
    width: 100%;
    max-width: 600px;
    background: var(--vscode-editorWidget-background, var(--vscode-sideBar-background));
    border: 1px solid var(--vscode-editorWidget-border, var(--vscode-widget-border, rgba(128,128,128,0.35)));
    border-radius: 10px;
    box-shadow: 0 14px 36px var(--vscode-widget-shadow, rgba(0, 0, 0, 0.35));
    overflow: hidden;
  }
  .header {
    display: flex;
    align-items: flex-start;
    gap: 12px;
    padding: 20px 22px 14px;
    border-bottom: 1px solid var(--vscode-panel-border, rgba(128,128,128,0.2));
  }
  .icon-badge {
    width: 34px;
    height: 34px;
    border-radius: 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    color: var(--vscode-button-foreground);
    background: var(--vscode-button-background);
  }
  .title-wrap { min-width: 0; flex: 1; }
  h1 {
    margin: 0;
    font-size: 15px;
    font-weight: 600;
    line-height: 1.35;
    color: var(--vscode-foreground);
    word-break: break-word;
  }
  .summary {
    margin: 4px 0 0;
    font-size: 12.5px;
    color: var(--vscode-descriptionForeground);
    word-break: break-word;
  }
  .body {
    padding: 16px 22px;
    display: flex;
    flex-direction: column;
    gap: 14px;
  }
  .facts-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 10px;
  }
  .fact {
    padding: 8px 10px;
    border-radius: 6px;
    background: var(--vscode-editor-background);
    border: 1px solid var(--vscode-panel-border, rgba(128,128,128,0.2));
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-width: 0;
  }
  .fact-label {
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--vscode-descriptionForeground);
  }
  .fact-value {
    font-size: 12.5px;
    font-weight: 500;
    color: var(--vscode-foreground);
    word-break: break-all;
  }
  .section-title {
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--vscode-descriptionForeground);
    margin-bottom: 6px;
  }
  .cmd {
    margin: 0;
    padding: 10px 12px;
    border-radius: 6px;
    background: var(--vscode-textCodeBlock-background, var(--vscode-editor-background));
    border: 1px solid var(--vscode-panel-border, rgba(128,128,128,0.2));
    font-family: var(--vscode-editor-font-family, monospace);
    font-size: 12px;
    line-height: 1.45;
    white-space: pre-wrap;
    word-break: break-all;
    max-height: 140px;
    overflow-y: auto;
  }
  .target-list {
    list-style: none;
    margin: 0;
    padding: 0;
    border-radius: 6px;
    border: 1px solid var(--vscode-panel-border, rgba(128,128,128,0.2));
    background: var(--vscode-editor-background);
    max-height: 190px;
    overflow-y: auto;
  }
  .target-row, .target-more {
    padding: 7px 10px;
    font-size: 12px;
    border-bottom: 1px solid var(--vscode-panel-border, rgba(128,128,128,0.14));
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  .target-row:last-child, .target-more:last-child { border-bottom: none; }
  .target-label { font-weight: 500; word-break: break-word; }
  .target-desc {
    font-family: var(--vscode-editor-font-family, monospace);
    font-size: 11.5px;
    color: var(--vscode-descriptionForeground);
    word-break: break-all;
  }
  .target-more { color: var(--vscode-descriptionForeground); font-style: italic; }
  .footer {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 14px 22px;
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
    font-size: 13px;
    font-weight: 500;
    padding: 7px 16px;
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
</style>
</head>
<body>
  <div class="backdrop">
    <div class="dialog" role="dialog" aria-modal="true" aria-labelledby="dlg-title">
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
    </div>
  </div>
  <script nonce="${nonce}">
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
    })();
  </script>
</body>
</html>`;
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

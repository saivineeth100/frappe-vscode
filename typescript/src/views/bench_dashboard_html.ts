import { escapeHtml } from './webview_session';
import type {
    BenchDashboardState,
    DashboardAppRow,
    DashboardHealthRow,
    DashboardProcessRow,
} from './bench_dashboard/state';

export type { BenchDashboardState, DashboardAppRow, DashboardHealthRow, DashboardProcessRow };

export interface BenchDashboardAssets {
    readonly scriptUri: string;
    readonly styleUri: string;
}

/**
 * Pure HTML shell renderer for the React-powered F010 Bench Control Panel Dashboard.
 *
 * Enforces strict nonce-based CSP, mandatory HTML escaping on all interpolated
 * attributes, `retainContextWhenHidden: false` (paired with `vscode.getState()/setState()`),
 * and zero inline un-nonced scripts. The React app mounts into `#root` and receives
 * generation-bound state updates over `WebviewSession.postProjection()`.
 */
export function renderBenchDashboardHtml(
    state: BenchDashboardState,
    security: { csp: string; nonce: string },
    assets?: BenchDashboardAssets,
): string {
    const benchLabel = escapeHtml(state.benchRoot ?? 'Frappe Bench Dashboard');
    const styleLink = assets?.styleUri ? `<link rel="stylesheet" href="${escapeHtml(assets.styleUri)}" />` : '';
    const scriptTag = assets?.scriptUri
        ? `<script nonce="${escapeHtml(security.nonce)}" src="${escapeHtml(assets.scriptUri)}"></script>`
        : '';

    return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta http-equiv="Content-Security-Policy" content="${escapeHtml(security.csp)}" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Frappe Bench Dashboard - ${benchLabel}</title>
${styleLink}
</head>
<body>
  <div id="root" data-view-state="${escapeHtml(state.viewState)}" data-generation="${escapeHtml(String(state.generation))}">
    <div class="fb-empty-state" role="status">${escapeHtml(state.statusMessage ?? 'Loading Frappe Bench Dashboard…')}</div>
  </div>
  ${scriptTag}
</body>
</html>`;
}

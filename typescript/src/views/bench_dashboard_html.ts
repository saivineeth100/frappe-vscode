import type {
    BenchDashboardState,
    DashboardAppRow,
    DashboardHealthRow,
    DashboardProcessRow,
} from './bench_dashboard/state';
import { renderReactWebviewHtml, WebviewKind, type ReactWebviewAssets } from './webview_shell_html';

export type { BenchDashboardState, DashboardAppRow, DashboardHealthRow, DashboardProcessRow };

export type BenchDashboardAssets = ReactWebviewAssets;

/**
 * Pure HTML shell renderer for the React-powered F010 Bench Control Panel Dashboard.
 *
 * Delegates to the shared React webview shell (`renderReactWebviewHtml`) with strict
 * nonce-based CSP, mandatory HTML escaping, active-chunk preload, and `retainContextWhenHidden: false`.
 */
export function renderBenchDashboardHtml(
    state: BenchDashboardState,
    security: { csp: string; nonce: string },
    assets?: BenchDashboardAssets,
): string {
    const benchLabel = state.benchRoot ?? 'Frappe Bench Dashboard';
    return renderReactWebviewHtml({
        viewKind: WebviewKind.BenchDashboard,
        title: `Frappe Bench Dashboard - ${benchLabel}`,
        loadingMessage: state.statusMessage ?? 'Loading Frappe Bench Dashboard…',
        security,
        assets,
        rootDataAttrs: {
            'view-state': state.viewState,
            generation: String(state.generation),
        },
    });
}

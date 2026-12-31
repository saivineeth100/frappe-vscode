/**
 * Browser-safe enum identifying each lazy-loaded React webview workspace.
 * Zero `vscode` or Node built-in imports.
 */
export const WebviewKind = {
    BenchDashboard: 'bench-dashboard',
    DocTypeInspector: 'doctype-inspector',
    DocTypeGraph: 'doctype-graph',
    SiteWorkbench: 'site-workbench',
} as const;
export type WebviewKind = (typeof WebviewKind)[keyof typeof WebviewKind];

import { WebviewKind } from './webview_kind';
import { escapeHtml } from './webview_session';

export { WebviewKind };

export const WEBVIEW_ENTRY_JS = 'frappe-webview.js';
export const WEBVIEW_STYLE_CSS = 'frappe-webview.css';

export const VIEW_CHUNK_FILE: Readonly<Record<WebviewKind, string>> = {
    [WebviewKind.BenchDashboard]: 'view-bench-dashboard.js',
    [WebviewKind.DocTypeInspector]: 'view-doctype-inspector.js',
    [WebviewKind.DocTypeGraph]: 'view-doctype-graph.js',
    [WebviewKind.SiteWorkbench]: 'view-site-workbench.js',
};

export interface ReactWebviewAssets {
    readonly scriptUri: string;
    readonly styleUri: string;
    readonly assetBaseUri?: string;
    readonly chunkUri?: string;
}

export interface ReactWebviewShellOptions {
    readonly viewKind: WebviewKind;
    readonly title: string;
    readonly loadingMessage: string;
    readonly security: { readonly csp: string; readonly nonce: string };
    readonly assets?: ReactWebviewAssets;
    readonly rootDataAttrs?: Readonly<Record<string, string>>;
}

function escapeDoubleQuotedAttr(raw: string): string {
    return raw.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

export function renderReactWebviewHtml(options: ReactWebviewShellOptions): string {
    const { viewKind, title, loadingMessage, security, assets, rootDataAttrs } = options;
    const escapedNonce = escapeHtml(security.nonce);
    const styleLink = assets?.styleUri ? `<link rel="stylesheet" href="${escapeHtml(assets.styleUri)}" />` : '';
    const preloadLink = assets?.chunkUri
        ? `<link rel="preload" as="script" nonce="${escapedNonce}" href="${escapeHtml(assets.chunkUri)}" />`
        : '';
    const scriptTag = assets?.scriptUri
        ? `<script nonce="${escapedNonce}" src="${escapeHtml(assets.scriptUri)}"></script>`
        : '';

    const dataAttrs: string[] = [`data-view="${escapeHtml(viewKind)}"`];
    if (assets?.assetBaseUri) {
        dataAttrs.push(`data-asset-base="${escapeHtml(assets.assetBaseUri)}"`);
    }
    if (rootDataAttrs) {
        for (const [key, value] of Object.entries(rootDataAttrs)) {
            if (/^[a-z0-9-]+$/i.test(key)) {
                dataAttrs.push(`data-${key}="${escapeHtml(value)}"`);
            }
        }
    }

    return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta http-equiv="Content-Security-Policy" content="${escapeDoubleQuotedAttr(security.csp)}" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>${escapeHtml(title)}</title>
${styleLink}
${preloadLink}
</head>
<body>
  <div id="root" ${dataAttrs.join(' ')}>
    <div class="fb-shell-loading" role="status">
      <span class="fb-spinner" aria-hidden="true"></span>
      <span>${escapeHtml(loadingMessage)}</span>
    </div>
  </div>
  ${scriptTag}
</body>
</html>`;
}

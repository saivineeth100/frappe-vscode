import * as vscode from 'vscode';
import { buildStrictCsp, createWebviewPanelOptions, escapeHtml, type WebviewCspBundle } from './webview_session';
import {
    VIEW_CHUNK_FILE,
    WEBVIEW_ENTRY_JS,
    WEBVIEW_STYLE_CSS,
    type ReactWebviewAssets,
    type WebviewKind,
} from './webview_shell_html';

export { createWebviewPanelOptions, escapeHtml };

export function createWebviewCsp(webview: vscode.Webview): WebviewCspBundle {
    return buildStrictCsp(webview.cspSource);
}

export interface ResolvedReactWebviewAssets {
    readonly webviewDistDir: vscode.Uri;
    readonly security: WebviewCspBundle;
    readonly assets: ReactWebviewAssets;
}

export function resolveReactWebviewAssets(
    webview: vscode.Webview,
    extensionUri: vscode.Uri,
    viewKind: WebviewKind,
): ResolvedReactWebviewAssets {
    const webviewDistDir = vscode.Uri.joinPath(extensionUri, 'dist', 'webview');
    const baseRaw = webview.asWebviewUri(webviewDistDir).toString();
    const assetBaseUri = baseRaw.endsWith('/') ? baseRaw : `${baseRaw}/`;
    const scriptUri = webview.asWebviewUri(vscode.Uri.joinPath(webviewDistDir, WEBVIEW_ENTRY_JS)).toString();
    const styleUri = webview.asWebviewUri(vscode.Uri.joinPath(webviewDistDir, WEBVIEW_STYLE_CSS)).toString();
    const chunkUri = webview.asWebviewUri(vscode.Uri.joinPath(webviewDistDir, VIEW_CHUNK_FILE[viewKind])).toString();

    return {
        webviewDistDir,
        security: createWebviewCsp(webview),
        assets: {
            scriptUri,
            styleUri,
            assetBaseUri,
            chunkUri,
        },
    };
}

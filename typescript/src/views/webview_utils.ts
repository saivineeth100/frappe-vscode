import * as vscode from 'vscode';
import { buildStrictCsp, createWebviewPanelOptions, escapeHtml } from './webview_session';

export { createWebviewPanelOptions, escapeHtml };

export function createWebviewCsp(webview: vscode.Webview): { nonce: string; csp: string } {
    return buildStrictCsp(webview.cspSource);
}

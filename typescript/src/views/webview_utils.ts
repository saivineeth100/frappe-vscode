import * as crypto from 'crypto';
import * as vscode from 'vscode';

export function createWebviewCsp(webview: vscode.Webview): { nonce: string; csp: string } {
    const nonce = crypto.randomBytes(16).toString('base64');
    const csp = [
        "default-src 'none'",
        `style-src ${webview.cspSource} 'unsafe-inline'`,
        `script-src 'nonce-${nonce}'`,
    ].join('; ');
    return { nonce, csp };
}

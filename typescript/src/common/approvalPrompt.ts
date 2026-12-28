import * as vscode from 'vscode';
import { createWebviewPanelOptions } from '../views/webview_session';
import {
    ApprovalDialogAction,
    parseApprovalDialogMessage,
    renderApprovalDialogHtml,
    ThemedApprovalOptions,
} from './approvalPromptCore';

export type { ApprovalContextFact, ApprovalPreviewItem, ThemedApprovalOptions } from './approvalPromptCore';

/**
 * Show a reusable centered VS Code-themed approval dialog rendered inside a
 * transient Webview panel (strict nonce CSP, `retainContextWhenHidden: false`,
 * full command/context card, Enter to confirm, Esc to cancel, auto-closes on choice).
 */
export function requestThemedApproval(
    options: ThemedApprovalOptions,
    cancellation?: vscode.CancellationToken,
): Promise<boolean> {
    if (cancellation?.isCancellationRequested) {
        return Promise.resolve(false);
    }

    const panel = vscode.window.createWebviewPanel(
        'frappe-vscode.approvalDialog',
        options.title,
        { viewColumn: vscode.ViewColumn.Active, preserveFocus: false },
        createWebviewPanelOptions(),
    );
    panel.webview.html = renderApprovalDialogHtml(options, panel.webview.cspSource);

    return new Promise<boolean>((resolve) => {
        let settled = false;
        const disposables: vscode.Disposable[] = [];

        const finish = (approved: boolean) => {
            if (settled) {
                return;
            }
            settled = true;
            for (const d of disposables) {
                d.dispose();
            }
            panel.dispose();
            resolve(approved);
        };

        disposables.push(
            panel.webview.onDidReceiveMessage((raw) => {
                const action = parseApprovalDialogMessage(raw);
                if (!action) {
                    return;
                }
                finish(action === ApprovalDialogAction.Approve);
            }),
            panel.onDidDispose(() => finish(false)),
        );

        if (cancellation) {
            disposables.push(cancellation.onCancellationRequested(() => finish(false)));
        }
    });
}

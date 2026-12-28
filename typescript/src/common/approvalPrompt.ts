import * as vscode from 'vscode';
import { createWebviewPanelOptions } from '../views/webview_session';
import {
    ApprovalDialogAction,
    ApprovalErrorOptions,
    ApprovalProgressOptions,
    parseApprovalDialogMessage,
    renderApprovalDialogHtml,
    renderApprovalErrorHtml,
    renderApprovalProgressHtml,
    ThemedApprovalOptions,
} from './approvalPromptCore';

export type {
    ApprovalContextFact,
    ApprovalErrorOptions,
    ApprovalPreviewItem,
    ApprovalProgressOptions,
    ThemedApprovalOptions,
} from './approvalPromptCore';

const MAX_HOST_LOG_CHARS = 32 * 1024;

type DialogViewState =
    | { kind: 'prompt'; options: ThemedApprovalOptions }
    | { kind: 'progress'; options: ApprovalProgressOptions }
    | { kind: 'error'; options: ApprovalErrorOptions };

/**
 * Reusable multi-step & progress-capable centered VS Code-themed dialog handle.
 *
 * Allows workflows (e.g. allow_tests -> install dev requirements with live
 * progress -> confirm test run, or future long-running operations like get-app)
 * to transition smoothly inside ONE dialog card without closing and reopening tabs.
 */
export interface ApprovalDialogHandle {
    readonly isDisposed: boolean;
    prompt(options: ThemedApprovalOptions, cancellation?: vscode.CancellationToken): Promise<boolean>;
    setProgress(options: ApprovalProgressOptions): void;
    appendLog(redactedText: string): void;
    showError(options: ApprovalErrorOptions): Promise<void>;
    onCancel(listener: () => void): vscode.Disposable;
    close(): void;
}

export function openApprovalDialog(initialTitle = 'Frappe'): ApprovalDialogHandle {
    const panel = vscode.window.createWebviewPanel(
        'frappe-vscode.approvalDialog',
        initialTitle,
        { viewColumn: vscode.ViewColumn.Active, preserveFocus: false },
        createWebviewPanelOptions(),
    );

    let disposed = false;
    let currentState: DialogViewState | undefined;
    let logBuffer = '';
    let activeMessageHandler: ((action: ApprovalDialogAction) => void) | undefined;
    const cancelEmitter = new vscode.EventEmitter<void>();
    const panelDisposables: vscode.Disposable[] = [];
    let pendingLogChunks: string[] = [];
    let logFlushTimer: NodeJS.Timeout | undefined;

    const clearLogFlushTimer = () => {
        if (logFlushTimer) {
            clearTimeout(logFlushTimer);
            logFlushTimer = undefined;
        }
        pendingLogChunks = [];
    };

    const flushLogToWebview = () => {
        if (logFlushTimer) {
            clearTimeout(logFlushTimer);
            logFlushTimer = undefined;
        }
        if (disposed || pendingLogChunks.length === 0) {
            pendingLogChunks = [];
            return;
        }
        const combined = pendingLogChunks.join('');
        pendingLogChunks = [];
        if (panel.visible) {
            void panel.webview.postMessage({ type: 'appendLog', text: combined });
        }
    };

    const renderCurrentState = () => {
        clearLogFlushTimer();
        if (disposed || !currentState) {
            return;
        }
        switch (currentState.kind) {
            case 'prompt':
                panel.title = currentState.options.title;
                panel.webview.html = renderApprovalDialogHtml(currentState.options, panel.webview.cspSource);
                break;
            case 'progress':
                panel.title = currentState.options.title;
                panel.webview.html = renderApprovalProgressHtml(
                    { ...currentState.options, initialLog: logBuffer },
                    panel.webview.cspSource,
                );
                break;
            case 'error':
                panel.title = currentState.options.title;
                panel.webview.html = renderApprovalErrorHtml(
                    { ...currentState.options, logTail: currentState.options.logTail ?? logBuffer },
                    panel.webview.cspSource,
                );
                break;
        }
    };

    panelDisposables.push(
        panel.webview.onDidReceiveMessage((raw) => {
            const action = parseApprovalDialogMessage(raw);
            if (!action) {
                return;
            }
            if (activeMessageHandler) {
                activeMessageHandler(action);
                return;
            }
            if (action === ApprovalDialogAction.Cancel) {
                cancelEmitter.fire();
            }
        }),
        panel.onDidChangeViewState((e) => {
            if (e.webviewPanel.visible) {
                renderCurrentState();
            }
        }),
        panel.onDidDispose(() => {
            disposed = true;
            clearLogFlushTimer();
            const pending = activeMessageHandler;
            activeMessageHandler = undefined;
            pending?.(ApprovalDialogAction.Cancel);
            cancelEmitter.fire();
            for (const d of panelDisposables) {
                d.dispose();
            }
            cancelEmitter.dispose();
        }),
    );

    return {
        get isDisposed(): boolean {
            return disposed;
        },

        prompt(options: ThemedApprovalOptions, cancellation?: vscode.CancellationToken): Promise<boolean> {
            if (disposed || cancellation?.isCancellationRequested) {
                return Promise.resolve(false);
            }
            currentState = { kind: 'prompt', options };
            logBuffer = '';
            renderCurrentState();
            panel.reveal(vscode.ViewColumn.Active, false);

            return new Promise<boolean>((resolve) => {
                let settled = false;
                let cancelSub: vscode.Disposable | undefined;
                const finish = (approved: boolean) => {
                    if (settled) {
                        return;
                    }
                    settled = true;
                    activeMessageHandler = undefined;
                    cancelSub?.dispose();
                    resolve(approved);
                };
                activeMessageHandler = (action) => finish(action === ApprovalDialogAction.Approve);
                if (cancellation) {
                    cancelSub = cancellation.onCancellationRequested(() => finish(false));
                }
            });
        },

        setProgress(options: ApprovalProgressOptions): void {
            if (disposed) {
                return;
            }
            activeMessageHandler = undefined;
            logBuffer = options.initialLog ?? '';
            currentState = { kind: 'progress', options };
            renderCurrentState();
        },

        appendLog(redactedText: string): void {
            if (disposed || !redactedText) {
                return;
            }
            logBuffer += redactedText;
            if (logBuffer.length > MAX_HOST_LOG_CHARS) {
                logBuffer = logBuffer.slice(logBuffer.length - MAX_HOST_LOG_CHARS);
            }
            if (!panel.visible) {
                return;
            }
            pendingLogChunks.push(redactedText);
            if (!logFlushTimer) {
                logFlushTimer = setTimeout(flushLogToWebview, 60);
            }
        },

        showError(options: ApprovalErrorOptions): Promise<void> {
            if (disposed) {
                return Promise.resolve();
            }
            currentState = { kind: 'error', options };
            renderCurrentState();
            panel.reveal(vscode.ViewColumn.Active, false);

            return new Promise<void>((resolve) => {
                let settled = false;
                const finish = () => {
                    if (settled) {
                        return;
                    }
                    settled = true;
                    activeMessageHandler = undefined;
                    resolve();
                };
                activeMessageHandler = () => finish();
            });
        },

        onCancel(listener: () => void): vscode.Disposable {
            return cancelEmitter.event(listener);
        },

        close(): void {
            if (!disposed) {
                panel.dispose();
            }
        },
    };
}

/**
 * Convenience wrapper for single-step centered VS Code-themed approval prompts.
 */
export async function requestThemedApproval(
    options: ThemedApprovalOptions,
    cancellation?: vscode.CancellationToken,
): Promise<boolean> {
    if (cancellation?.isCancellationRequested) {
        return false;
    }
    const dialog = openApprovalDialog(options.title);
    try {
        return await dialog.prompt(options, cancellation);
    } finally {
        dialog.close();
    }
}

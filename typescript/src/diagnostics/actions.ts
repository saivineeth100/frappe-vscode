import * as vscode from 'vscode';
import { LanguageClient } from 'vscode-languageclient/node';
import { traceError } from '../common';

export interface DiagnosticActionPayload {
    action_id?: string;
    rule_id?: string;
    risk?: string;
    needs_confirmation?: boolean;
    app?: string;
    site?: string;
    message?: string;
    command?: string;
}

export interface DiagnosticsFeatureDeps {
    serverId: string;
    getClient: () => LanguageClient | undefined;
    ensureClientRunning: () => Promise<LanguageClient | undefined>;
}

/**
 * Register diagnostic quick-action, Manual Fix All, and workspace validation commands.
 */
export function registerDiagnosticsFeature(deps: DiagnosticsFeatureDeps): vscode.Disposable[] {
    const { serverId, getClient, ensureClientRunning } = deps;

    const applyDiagnosticAction = vscode.commands.registerCommand(
        `${serverId}.applyDiagnosticAction`,
        async (payload?: DiagnosticActionPayload) => {
            if (!payload || typeof payload !== 'object') {
                return;
            }
            const actionId = payload.action_id ?? 'frappe.fix.action';
            const risk = payload.risk ?? 'GUIDANCE';
            const needsConfirmation = payload.needs_confirmation !== false;

            if (risk === 'GUIDANCE') {
                const text = payload.message || `Review finding ${payload.rule_id ?? ''} (${actionId}).`;
                await vscode.window.showInformationMessage(text);
                return;
            }

            if (needsConfirmation) {
                const detail = payload.command
                    ? `Run "${payload.command}" for ${payload.rule_id ?? actionId}?`
                    : `Apply action "${actionId}" for ${payload.rule_id ?? 'diagnostic'}?`;
                const choice = await vscode.window.showWarningMessage(detail, { modal: true }, 'Proceed');
                if (choice !== 'Proceed') {
                    return;
                }
            }

            if (payload.command && actionId.includes('install-app')) {
                const terminal = vscode.window.createTerminal({ name: 'Frappe Quick Action' });
                terminal.show(true);
                terminal.sendText(payload.command, true);
                return;
            }

            if (actionId.includes('open-app-config')) {
                await vscode.commands.executeCommand('workbench.action.openSettings', 'frappe-vscode.diagnostics');
                return;
            }

            await vscode.window.showInformationMessage(
                payload.message || `Diagnostic action ${actionId} completed.`,
            );
        },
    );

    const fixAllDiagnostics = vscode.commands.registerCommand(`${serverId}.fixAllDiagnostics`, async () => {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showInformationMessage('Open a Frappe source file to run Fix All Safe Local Diagnostics.');
            return;
        }
        const client = (getClient()?.isRunning() ? getClient() : await ensureClientRunning()) ?? undefined;
        if (!client?.isRunning()) {
            vscode.window.showErrorMessage('Frappe language server is unavailable.');
            return;
        }
        try {
            const rawEdit = await client.sendRequest<unknown>('frappe/diagnostics/planFixAll', {
                uri: editor.document.uri.toString(),
                document_version: editor.document.version,
            });
            if (!rawEdit) {
                vscode.window.setStatusBarMessage('No certified safe-local Frappe fixes available in this file.', 4000);
                return;
            }
            const wsEdit = await client.protocol2CodeConverter.asWorkspaceEdit(
                rawEdit as Parameters<typeof client.protocol2CodeConverter.asWorkspaceEdit>[0],
            );
            if (!wsEdit) {
                return;
            }
            const applied = await vscode.workspace.applyEdit(wsEdit);
            if (applied) {
                vscode.window.setStatusBarMessage('Applied Frappe safe-local fixes.', 4000);
            }
        } catch (error) {
            vscode.window.showErrorMessage('Frappe Fix All failed. Check the Frappe output log.');
            traceError(String(error));
        }
    });

    const validateWorkspace = vscode.commands.registerCommand(`${serverId}.validateWorkspace`, async () => {
        const client = (getClient()?.isRunning() ? getClient() : await ensureClientRunning()) ?? undefined;
        if (!client?.isRunning()) {
            vscode.window.showErrorMessage('Frappe language server is unavailable.');
            return;
        }
        try {
            await client.sendRequest('frappe/diagnostics/validateWorkspace', {});
            vscode.window.setStatusBarMessage('Frappe workspace validation started.', 4000);
        } catch (error) {
            vscode.window.showErrorMessage('Failed to start Frappe workspace validation.');
            traceError(String(error));
        }
    });

    const cancelWorkspaceValidation = vscode.commands.registerCommand(
        `${serverId}.cancelWorkspaceValidation`,
        async () => {
            const client = getClient();
            if (!client?.isRunning()) {
                return;
            }
            try {
                await client.sendRequest('frappe/diagnostics/cancelWorkspaceValidation', {});
                vscode.window.setStatusBarMessage('Frappe workspace validation cancelled.', 4000);
            } catch (error) {
                traceError(String(error));
            }
        },
    );

    return [applyDiagnosticAction, fixAllDiagnostics, validateWorkspace, cancelWorkspaceValidation];
}

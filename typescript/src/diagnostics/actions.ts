import * as fs from 'fs';
import * as path from 'path';
import * as vscode from 'vscode';
import { LanguageClient } from 'vscode-languageclient/node';
import { traceError } from '../common';
import type { EffectGateway } from '../commands/effects';

export interface DiagnosticActionPayload {
    action_id?: string;
    actionId?: string;
    rule_id?: string;
    ruleId?: string;
    risk?: string;
    needs_confirmation?: boolean;
    requiresConfirmation?: boolean;
    app?: string;
    relPath?: string;
    pattern?: string;
    severity?: string;
    site?: string;
    message?: string;
    command?: string;
}

export interface DiagnosticsFeatureDeps {
    serverId: string;
    getClient: () => LanguageClient | undefined;
    ensureClientRunning: () => Promise<LanguageClient | undefined>;
    gateway?: EffectGateway;
    getActiveBenchRoot?: () => string | undefined;
}

async function applyPolicyChangeAction(
    serverId: string,
    actionId: string,
    payload: DiagnosticActionPayload,
): Promise<boolean> {
    const ruleId = payload.rule_id ?? payload.ruleId;
    if (!ruleId) {
        return false;
    }
    const config = vscode.workspace.getConfiguration(serverId);
    const target = vscode.workspace.workspaceFolders?.length
        ? vscode.ConfigurationTarget.Workspace
        : vscode.ConfigurationTarget.Global;

    if (actionId === 'frappe.fix.disable-global-rule') {
        const current = { ...(config.get<Record<string, unknown>>('diagnostics.rules') ?? {}) };
        current[ruleId] = { enabled: false };
        await config.update('diagnostics.rules', current, target);
        return true;
    }

    const appName = payload.app;
    if (
        appName &&
        (actionId === 'frappe.fix.suppress-file' ||
            actionId === 'frappe.fix.suppress-app' ||
            actionId === 'frappe.fix.set-app-rule-severity' ||
            actionId === 'frappe.fix.reset-app-override')
    ) {
        const overrides = {
            ...(config.get<Record<string, Record<string, unknown>>>('diagnostics.appOverrides') ?? {}),
        };
        const appEntry: Record<string, unknown> = { ...(overrides[appName] ?? {}) };
        const appRules: Record<string, unknown> = {
            ...((appEntry.rules as Record<string, unknown> | undefined) ?? {}),
        };

        if (actionId === 'frappe.fix.suppress-app') {
            appRules[ruleId] = { enabled: false };
            appEntry.rules = appRules;
            overrides[appName] = appEntry;
        } else if (actionId === 'frappe.fix.suppress-file') {
            const pattern = payload.pattern ?? payload.relPath;
            if (!pattern) {
                return false;
            }
            const existing = (appRules[ruleId] as Record<string, unknown> | undefined) ?? {};
            const exclude = Array.isArray(existing.exclude) ? [...(existing.exclude as string[])] : [];
            if (!exclude.includes(pattern)) {
                exclude.push(pattern);
            }
            appRules[ruleId] = { ...existing, exclude };
            appEntry.rules = appRules;
            overrides[appName] = appEntry;
        } else if (actionId === 'frappe.fix.set-app-rule-severity') {
            const severity = payload.severity ?? 'info';
            const existing = (appRules[ruleId] as Record<string, unknown> | undefined) ?? {};
            appRules[ruleId] = { ...existing, severity };
            appEntry.rules = appRules;
            overrides[appName] = appEntry;
        } else if (actionId === 'frappe.fix.reset-app-override') {
            delete appRules[ruleId];
            if (Object.keys(appRules).length > 0) {
                appEntry.rules = appRules;
                overrides[appName] = appEntry;
            } else {
                delete appEntry.rules;
                if (Object.keys(appEntry).length > 0) {
                    overrides[appName] = appEntry;
                } else {
                    delete overrides[appName];
                }
            }
        }
        await config.update('diagnostics.appOverrides', overrides, target);
        return true;
    }

    return false;
}

/**
 * Register diagnostic quick-action, Manual Fix All, and workspace validation commands.
 */
export function registerDiagnosticsFeature(deps: DiagnosticsFeatureDeps): vscode.Disposable[] {
    const { serverId, getClient, ensureClientRunning, gateway, getActiveBenchRoot } = deps;

    const applyDiagnosticAction = vscode.commands.registerCommand(
        `${serverId}.applyDiagnosticAction`,
        async (payload?: DiagnosticActionPayload) => {
            if (!payload || typeof payload !== 'object') {
                return;
            }
            const actionId = payload.action_id ?? payload.actionId ?? 'frappe.fix.action';
            const ruleId = payload.rule_id ?? payload.ruleId;
            const risk = (payload.risk ?? 'guidance').toLowerCase();
            const needsConfirmation = payload.needs_confirmation !== false && payload.requiresConfirmation !== false;

            if (actionId.includes('open-app-config')) {
                const benchRoot = getActiveBenchRoot?.();
                const appName = payload.app;
                if (benchRoot && appName) {
                    const cfgPath = path.join(benchRoot, 'apps', appName, 'frappe-diagnostics.json');
                    if (fs.existsSync(cfgPath)) {
                        const doc = await vscode.workspace.openTextDocument(vscode.Uri.file(cfgPath));
                        await vscode.window.showTextDocument(doc);
                        return;
                    }
                }
                await vscode.commands.executeCommand('workbench.action.openSettings', `${serverId}.diagnostics`);
                return;
            }

            if (risk === 'guidance') {
                const text = payload.message || `Review finding ${ruleId ?? ''} (${actionId}).`;
                await vscode.window.showInformationMessage(text);
                return;
            }

            if (actionId.includes('install-app') && payload.app && payload.site) {
                const benchRoot = getActiveBenchRoot?.();
                if (gateway && benchRoot) {
                    const res = await gateway.executeFinite({
                        hostId: 'local',
                        benchRoot,
                        site: payload.site,
                        operation: 'install-app',
                        executable: 'bench',
                        argv: ['--site', payload.site, 'install-app', payload.app],
                        summary: `Install app '${payload.app}' on site '${payload.site}'`,
                    });
                    if (res.status === 'succeeded') {
                        vscode.window.showInformationMessage(
                            `Installed app '${payload.app}' on site '${payload.site}'.`,
                        );
                    } else if (res.status !== 'rejected') {
                        vscode.window.showErrorMessage(
                            `Failed to install '${payload.app}' on '${payload.site}': ${res.reason || res.output || res.status}`,
                        );
                    }
                    return;
                }
                vscode.window.showErrorMessage('No active Frappe bench is configured to run install-app.');
                return;
            }

            if (needsConfirmation) {
                const detail = payload.command
                    ? `Run "${payload.command}" for ${ruleId ?? actionId}?`
                    : `Apply action "${actionId}" for ${ruleId ?? 'diagnostic'}?`;
                const choice = await vscode.window.showWarningMessage(detail, { modal: true }, 'Proceed');
                if (choice !== 'Proceed') {
                    return;
                }
            }

            if (risk === 'policy_change') {
                const updated = await applyPolicyChangeAction(serverId, actionId, payload);
                if (updated) {
                    vscode.window.setStatusBarMessage(`Updated diagnostic policy (${actionId}).`, 4000);
                    return;
                }
            }

            await vscode.window.showInformationMessage(payload.message || `Diagnostic action ${actionId} completed.`);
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

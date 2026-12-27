import * as fs from 'fs';
import * as path from 'path';
import * as vscode from 'vscode';
import { LanguageClient } from 'vscode-languageclient/node';
import { traceError } from '../common';
import type { EffectGateway } from '../commands/effects';
import { validateSiteName } from '../commands/site_commands';
import { getAuthorizedRoots } from '../features/registerEditorFeature';
import { resolveBenchExecutable } from '../testing/frappeTestController';
import { isAuthorizedWorkspacePath } from '../views/webview_session';

const UNSAFE_OBJECT_KEYS = new Set(['__proto__', 'constructor', 'prototype']);
const SAFE_APP_NAME_RE = /^[a-z][a-z0-9_]{0,63}$/;

export function isSafePolicyKey(key: string): boolean {
    return Boolean(key) && !UNSAFE_OBJECT_KEYS.has(key);
}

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
    if (!ruleId || !isSafePolicyKey(ruleId)) {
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
        isSafePolicyKey(appName) &&
        (actionId === 'frappe.fix.suppress-file' ||
            actionId === 'frappe.fix.suppress-app' ||
            actionId === 'frappe.fix.set-app-rule-severity' ||
            actionId === 'frappe.fix.reset-app-override')
    ) {
        const overrides = {
            ...(config.get<Record<string, Record<string, unknown>>>('diagnostics.appOverrides') ?? {}),
        };
        const existingAppEntry = Object.prototype.hasOwnProperty.call(overrides, appName)
            ? overrides[appName]
            : undefined;
        const appEntry: Record<string, unknown> = { ...(existingAppEntry ?? {}) };
        const existingAppRules = Object.prototype.hasOwnProperty.call(appEntry, 'rules')
            ? (appEntry.rules as Record<string, unknown> | undefined)
            : undefined;
        const appRules: Record<string, unknown> = { ...(existingAppRules ?? {}) };

        if (actionId === 'frappe.fix.suppress-app') {
            appRules[ruleId] = { enabled: false };
            appEntry.rules = appRules;
            overrides[appName] = appEntry;
        } else if (actionId === 'frappe.fix.suppress-file') {
            const pattern = payload.pattern ?? payload.relPath;
            if (!pattern) {
                return false;
            }
            const existing = Object.prototype.hasOwnProperty.call(appRules, ruleId)
                ? ((appRules[ruleId] as Record<string, unknown> | undefined) ?? {})
                : {};
            const exclude = Array.isArray(existing.exclude) ? [...(existing.exclude as string[])] : [];
            if (!exclude.includes(pattern)) {
                exclude.push(pattern);
            }
            appRules[ruleId] = { ...existing, exclude };
            appEntry.rules = appRules;
            overrides[appName] = appEntry;
        } else if (actionId === 'frappe.fix.set-app-rule-severity') {
            const severity = payload.severity ?? 'info';
            const existing = Object.prototype.hasOwnProperty.call(appRules, ruleId)
                ? ((appRules[ruleId] as Record<string, unknown> | undefined) ?? {})
                : {};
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
                const appName = payload.app?.trim();
                if (benchRoot && appName && SAFE_APP_NAME_RE.test(appName)) {
                    const cfgPath = path.resolve(benchRoot, 'apps', appName, 'frappe-diagnostics.json');
                    const check = isAuthorizedWorkspacePath(cfgPath, getAuthorizedRoots(benchRoot));
                    if (check.ok && check.canonicalPath && fs.existsSync(check.canonicalPath)) {
                        const doc = await vscode.workspace.openTextDocument(vscode.Uri.file(check.canonicalPath));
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
                const appName = payload.app.trim();
                const siteName = payload.site.trim();
                if (!SAFE_APP_NAME_RE.test(appName)) {
                    vscode.window.showWarningMessage(`Refusing install-app for invalid app name "${payload.app}".`);
                    return;
                }
                if (gateway && benchRoot) {
                    const siteCheck = validateSiteName(benchRoot, siteName);
                    if (!siteCheck.ok) {
                        vscode.window.showWarningMessage(siteCheck.reason ?? `Invalid Frappe site "${siteName}".`);
                        return;
                    }
                    const benchExe = (await resolveBenchExecutable(benchRoot)) ?? 'bench';
                    const res = await gateway.executeFinite({
                        hostId: vscode.env.remoteName || 'local',
                        benchRoot,
                        site: siteName,
                        operation: 'install-app',
                        executable: benchExe,
                        argv: ['--site', siteName, 'install-app', appName],
                        summary: `Install app '${appName}' on site '${siteName}'`,
                    });
                    if (res.status === 'succeeded') {
                        vscode.window.showInformationMessage(`Installed app '${appName}' on site '${siteName}'.`);
                    } else if (res.status !== 'rejected') {
                        vscode.window.showErrorMessage(
                            `Failed to install '${appName}' on '${siteName}': ${res.reason || res.output || res.status}`,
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

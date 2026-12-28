import * as vscode from 'vscode';
import { loadAllPaginatedItems } from '../explorer/frappeExplorerCore';
import { FrappeLanguageClient, TreeViewHelper } from '../tree_view_helper';
import { buildEnqueueStub, buildFixturesSnippet, sanitizePatchName, ScaffoldPlanDto } from './scaffold_core';

interface AppSummaryItem {
    name: string;
    version?: string;
}

async function fetchAppSummaries(treeViewHelper: TreeViewHelper): Promise<AppSummaryItem[]> {
    const raw = await loadAllPaginatedItems((req) => treeViewHelper.getPaginatedData(req), {
        dataType: 'app-summary',
    });
    return raw
        .filter((r) => typeof r.name === 'string' && r.name.length > 0)
        .map((r) => ({
            name: String(r.name),
            version: typeof r.version === 'string' ? r.version : undefined,
        }));
}

async function pickApp(apps: AppSummaryItem[], placeHolder: string): Promise<AppSummaryItem | undefined> {
    if (apps.length === 1) {
        return apps[0];
    }
    const sorted = [...apps].sort((a, b) => {
        const coreA = ['frappe', 'erpnext', 'hrms'].includes(a.name) ? 1 : 0;
        const coreB = ['frappe', 'erpnext', 'hrms'].includes(b.name) ? 1 : 0;
        if (coreA !== coreB) {
            return coreA - coreB;
        }
        return a.name.localeCompare(b.name);
    });
    const picked = await vscode.window.showQuickPick(
        sorted.map((a) => ({
            label: a.name,
            description: a.version ? `v${a.version}` : '',
            app: a,
        })),
        { placeHolder },
    );
    return picked?.app;
}

/**
 * F005 New Patch Scaffold: routes through read-only `frappe/scaffolds/prepare`
 * and applies previewed atomic `WorkspaceEdit` with `needsConfirmation: true`.
 */
export async function newPatchCommand(
    treeViewHelper: TreeViewHelper,
    getClient: () => FrappeLanguageClient | undefined,
    applyPlan: (plan: ScaffoldPlanDto) => Promise<void>,
): Promise<void> {
    const client = getClient();
    if (!client) {
        void vscode.window.showWarningMessage('Frappe language server is not ready yet.');
        return;
    }
    const apps = await fetchAppSummaries(treeViewHelper);
    if (apps.length === 0) {
        void vscode.window.showWarningMessage('Frappe apps are not indexed yet.');
        return;
    }
    const app = await pickApp(apps, 'Select target Frappe app for the new patch');
    if (!app) {
        return;
    }

    const versionDir = await vscode.window.showInputBox({
        prompt: 'Patch version folder (under patches/)',
        value: 'v1_0',
        validateInput: (val) => (sanitizePatchName(val) ? null : 'Use snake_case Python identifier (e.g. v1_0)'),
    });
    if (!versionDir) {
        return;
    }

    const patchName = await vscode.window.showInputBox({
        prompt: 'Patch module name (without .py)',
        placeHolder: 'e.g. migrate_custom_statuses',
        validateInput: (val) => (sanitizePatchName(val) ? null : 'Use snake_case Python identifier'),
    });
    if (!patchName) {
        return;
    }

    const phasePick = await vscode.window.showQuickPick(
        [
            {
                label: 'post_model_sync (Recommended - runs after DocType schema sync)',
                phase: 'post_model_sync' as const,
            },
            { label: 'pre_model_sync (runs before DocType schema sync)', phase: 'pre_model_sync' as const },
        ],
        { placeHolder: 'Select patches.txt execution phase' },
    );
    if (!phasePick) {
        return;
    }

    if (!client.isRunning()) {
        void vscode.window.showWarningMessage('Frappe language server is not running.');
        return;
    }
    try {
        const plan = (await client.sendRequest('frappe/scaffolds/prepare', {
            kind: 'new_patch',
            params: {
                app: app.name,
                version: versionDir.trim(),
                name: patchName.trim(),
                phase: phasePick.phase,
            },
        })) as ScaffoldPlanDto;
        await applyPlan(plan);
    } catch (err) {
        void vscode.window.showErrorMessage(
            `Failed to prepare patch scaffold: ${err instanceof Error ? err.message : String(err)}`,
        );
    }
}

/**
 * F071 Whitelisted API Pair Scaffold: routes through `frappe/scaffolds/prepare`
 * to preview atomic `WorkspaceEdit` (`needsConfirmation: true`) + copies matching
 * JSDoc-typed `frappe.xcall` JS pair to clipboard.
 */
export async function newWhitelistedApiCommand(
    treeViewHelper: TreeViewHelper,
    getClient: () => FrappeLanguageClient | undefined,
    applyPlan: (plan: ScaffoldPlanDto) => Promise<void>,
): Promise<void> {
    const kindPick = await vscode.window.showQuickPick(
        [
            { label: '@frappe.whitelist() Endpoint + Typed JS frappe.xcall Pair', scaffoldType: 'api' as const },
            { label: 'frappe.enqueue() Background Job Call', scaffoldType: 'enqueue' as const },
        ],
        { placeHolder: 'Select snippet to scaffold' },
    );
    if (!kindPick) {
        return;
    }

    if (kindPick.scaffoldType === 'enqueue') {
        const methodPath = await vscode.window.showInputBox({
            prompt: 'Target dotted Python worker path',
            placeHolder: 'my_app.tasks.process_records',
        });
        if (!methodPath) {
            return;
        }
        const snippet = buildEnqueueStub(methodPath.trim());
        const editor = vscode.window.activeTextEditor;
        if (editor && editor.document.languageId === 'python') {
            await editor.insertSnippet(new vscode.SnippetString(snippet));
            return;
        }
        await vscode.env.clipboard.writeText(snippet);
        void vscode.window.showInformationMessage('Copied frappe.enqueue() snippet to clipboard.');
        return;
    }

    const client = getClient();
    if (!client?.isRunning()) {
        void vscode.window.showWarningMessage('Frappe language server is not ready yet.');
        return;
    }
    const apps = await fetchAppSummaries(treeViewHelper);
    if (apps.length === 0) {
        void vscode.window.showWarningMessage('Frappe apps are not indexed yet.');
        return;
    }
    const app = await pickApp(apps, 'Select target app for whitelisted API');
    if (!app) {
        return;
    }

    const fnName = await vscode.window.showInputBox({
        prompt: 'Whitelisted function name (snake_case)',
        value: 'get_summary',
        validateInput: (val) =>
            /^[a-zA-Z_][a-zA-Z0-9_]*$/.test(val.trim()) ? null : 'Valid Python identifier required',
    });
    if (!fnName) {
        return;
    }
    const accessPick = await vscode.window.showQuickPick(
        [
            { label: 'Authenticated users only (Recommended)', allowGuest: false },
            { label: 'Guest accessible (allow_guest=True)', allowGuest: true },
        ],
        { placeHolder: 'Select endpoint access policy' },
    );
    if (!accessPick) {
        return;
    }

    if (!client.isRunning()) {
        void vscode.window.showWarningMessage('Frappe language server is not running.');
        return;
    }
    try {
        const plan = (await client.sendRequest('frappe/scaffolds/prepare', {
            kind: 'whitelisted_api',
            params: {
                app: app.name,
                module: 'api',
                // eslint-disable-next-line @typescript-eslint/naming-convention
                function_name: fnName.trim(),
                // eslint-disable-next-line @typescript-eslint/naming-convention
                allow_guest: accessPick.allowGuest,
            },
        })) as ScaffoldPlanDto;
        await applyPlan(plan);
    } catch (err) {
        void vscode.window.showErrorMessage(
            `Failed to prepare whitelisted API scaffold: ${err instanceof Error ? err.message : String(err)}`,
        );
    }
}

export async function generateFixturesSnippetCommand(
    treeViewHelper: TreeViewHelper,
    getClient?: () => FrappeLanguageClient | undefined,
    applyPlan?: (plan: ScaffoldPlanDto) => Promise<void>,
): Promise<void> {
    const doctypes = await loadAllPaginatedItems((req) => treeViewHelper.getPaginatedData(req), {
        dataType: 'children',
    });
    if (doctypes.length === 0) {
        void vscode.window.showWarningMessage('Frappe apps are not indexed yet.');
        return;
    }

    const items: Array<vscode.QuickPickItem & { doctype: string }> = [
        {
            label: 'Custom Field',
            description: 'Export Custom Fields filtered by module',
            doctype: 'Custom Field',
            picked: true,
        },
        {
            label: 'Property Setter',
            description: 'Export Property Setters filtered by module',
            doctype: 'Property Setter',
            picked: true,
        },
    ];
    for (const dt of doctypes) {
        const dtName = typeof dt.name === 'string' ? dt.name : '';
        if (!dtName || dtName === 'Custom Field' || dtName === 'Property Setter') {
            continue;
        }
        items.push({
            label: dtName,
            description: `${String(dt.app ?? '')} · ${String(dt.module ?? '')}`,
            doctype: dtName,
        });
    }

    const selected = await vscode.window.showQuickPick(items, {
        canPickMany: true,
        placeHolder: 'Select DocTypes / Customizations to include in hooks.py fixtures',
    });
    if (!selected || selected.length === 0) {
        return;
    }

    const moduleFilter = await vscode.window.showInputBox({
        prompt: 'Module filter for Custom Field / Property Setter (optional)',
        placeHolder: 'e.g. Customizations',
    });
    if (moduleFilter === undefined) {
        return;
    }

    const client = getClient?.();
    if (client?.isRunning() && applyPlan) {
        try {
            const plan = (await client.sendRequest('frappe/scaffolds/prepare', {
                kind: 'fixtures_snippet',
                params: {
                    doctypes: selected.map((s) => s.doctype),
                    module: moduleFilter.trim() || undefined,
                },
            })) as ScaffoldPlanDto;
            await applyPlan(plan);
            return;
        } catch (err) {
            void vscode.window.showErrorMessage(
                `Failed to prepare fixtures snippet: ${err instanceof Error ? err.message : String(err)}`,
            );
            return;
        }
    }

    const snippet = buildFixturesSnippet(
        selected.map((s) => s.doctype),
        moduleFilter?.trim() || undefined,
    );
    await vscode.env.clipboard.writeText(snippet);
    const doc = await vscode.workspace.openTextDocument({ content: snippet, language: 'python' });
    await vscode.window.showTextDocument(doc, { preview: true });
    void vscode.window.showInformationMessage('Generated hooks.py fixtures snippet (also copied to clipboard).');
}

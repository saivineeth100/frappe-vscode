import * as fs from 'fs-extra';
import * as path from 'path';
import * as vscode from 'vscode';
import { FrappeApp } from '../models/FrappeApp';
import { TreeViewHelper } from '../tree_view_helper';
import {
    PatchSyncPhase,
    buildEnqueueStub,
    buildFixturesSnippet,
    buildPatchStub,
    buildWhitelistedApiStub,
    insertPatchIntoPatchesTxt,
    sanitizePatchName,
} from './scaffold_core';

async function pickApp(apps: FrappeApp[], placeHolder: string): Promise<FrappeApp | undefined> {
    const sorted = [...apps].sort((a, b) => {
        const aCore = ['frappe', 'erpnext', 'hrms'].includes(a.Name) ? 1 : 0;
        const bCore = ['frappe', 'erpnext', 'hrms'].includes(b.Name) ? 1 : 0;
        return aCore - bCore || a.Name.localeCompare(b.Name);
    });
    const picked = await vscode.window.showQuickPick(
        sorted.map((app) => ({
            label: app.Name,
            description: app.Version ? `v${app.Version}` : '',
            detail: app.Path,
            app,
        })),
        { placeHolder },
    );
    return picked?.app;
}

export async function newPatchCommand(treeViewHelper: TreeViewHelper): Promise<void> {
    const apps = await treeViewHelper.getDataFromServer();
    if (!apps || apps.length === 0) {
        vscode.window.showWarningMessage('Frappe apps are not indexed yet.');
        return;
    }

    const app = await pickApp(apps, 'Select target Frappe app for the new patch');
    if (!app) {
        return;
    }

    const versionDirRaw = await vscode.window.showInputBox({
        prompt: 'Patch version folder (e.g. v1_0, v15_0)',
        value: 'v1_0',
        validateInput: (val) => (/^[a-zA-Z0-9_]+$/.test(val.trim()) ? null : 'Use letters, numbers, and underscores'),
    });
    if (!versionDirRaw) {
        return;
    }
    const versionDir = versionDirRaw.trim();

    const patchNameRaw = await vscode.window.showInputBox({
        prompt: 'Patch filename (snake_case, without .py)',
        placeHolder: 'e.g. backfill_customer_tier',
        validateInput: (val) => (sanitizePatchName(val) ? null : 'Enter a valid patch identifier'),
    });
    if (!patchNameRaw) {
        return;
    }
    const patchName = sanitizePatchName(patchNameRaw);

    const phasePick = await vscode.window.showQuickPick(
        [
            {
                label: '[post_model_sync] (Recommended)',
                description: 'Runs after DocType schema migration (default for data backfills)',
                phase: 'post_model_sync' as PatchSyncPhase,
            },
            {
                label: '[pre_model_sync]',
                description: 'Runs before DocType schema migration (for reading/renaming old columns)',
                phase: 'pre_model_sync' as PatchSyncPhase,
            },
        ],
        { placeHolder: 'Select patches.txt execution phase' },
    );
    if (!phasePick) {
        return;
    }

    const appPkgDir = path.join(app.Path, app.Name);
    const patchesRoot = path.join(appPkgDir, 'patches');
    const versionFolder = path.join(patchesRoot, versionDir);
    const patchFile = path.join(versionFolder, `${patchName}.py`);
    const patchesTxt = path.join(appPkgDir, 'patches.txt');
    const dottedPatch = `${app.Name}.patches.${versionDir}.${patchName}`;

    if (await fs.pathExists(patchFile)) {
        vscode.window.showWarningMessage(`Patch file already exists: ${patchFile}`);
        const existingDoc = await vscode.workspace.openTextDocument(patchFile);
        await vscode.window.showTextDocument(existingDoc);
        return;
    }

    await fs.ensureDir(versionFolder);
    for (const initFile of [path.join(patchesRoot, '__init__.py'), path.join(versionFolder, '__init__.py')]) {
        if (!(await fs.pathExists(initFile))) {
            await fs.writeFile(initFile, '', 'utf8');
        }
    }
    await fs.writeFile(patchFile, buildPatchStub(dottedPatch, ''), 'utf8');

    const existingPatchesTxt = (await fs.pathExists(patchesTxt)) ? await fs.readFile(patchesTxt, 'utf8') : '';
    const { updated, alreadyPresent } = insertPatchIntoPatchesTxt(
        existingPatchesTxt,
        dottedPatch,
        phasePick.phase,
    );
    if (!alreadyPresent) {
        await fs.writeFile(patchesTxt, updated, 'utf8');
    }

    const doc = await vscode.workspace.openTextDocument(patchFile);
    await vscode.window.showTextDocument(doc);
    vscode.window.showInformationMessage(`Created patch ${dottedPatch} and updated patches.txt.`);
}

export async function newWhitelistedApiCommand(treeViewHelper: TreeViewHelper): Promise<void> {
    const kindPick = await vscode.window.showQuickPick(
        [
            { label: '@frappe.whitelist() Endpoint', scaffoldType: 'api' as const },
            { label: 'frappe.enqueue() Background Job Call', scaffoldType: 'enqueue' as const },
        ],
        { placeHolder: 'Select snippet to scaffold' },
    );
    if (!kindPick) {
        return;
    }

    let snippet: string;
    if (kindPick.scaffoldType === 'api') {
        const fnName = await vscode.window.showInputBox({
            prompt: 'Whitelisted function name (snake_case)',
            value: 'get_summary',
            validateInput: (val) => (/^[a-zA-Z_][a-zA-Z0-9_]*$/.test(val.trim()) ? null : 'Valid Python identifier required'),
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
        snippet = buildWhitelistedApiStub(fnName.trim(), accessPick.allowGuest);
    } else {
        const methodPath = await vscode.window.showInputBox({
            prompt: 'Target dotted Python worker path',
            placeHolder: 'my_app.tasks.process_records',
        });
        if (!methodPath) {
            return;
        }
        snippet = buildEnqueueStub(methodPath.trim());
    }

    const editor = vscode.window.activeTextEditor;
    if (editor && editor.document.languageId === 'python') {
        await editor.insertSnippet(new vscode.SnippetString(snippet));
        return;
    }

    const apps = await treeViewHelper.getDataFromServer();
    if (!apps || apps.length === 0) {
        await vscode.env.clipboard.writeText(snippet);
        vscode.window.showInformationMessage('Copied snippet to clipboard.');
        return;
    }
    const app = await pickApp(apps, 'Select app to create/append api.py');
    if (!app) {
        return;
    }
    const apiFile = path.join(app.Path, app.Name, 'api.py');
    const existing = (await fs.pathExists(apiFile)) ? await fs.readFile(apiFile, 'utf8') : 'import frappe\n\n';
    const sep = existing.endsWith('\n\n') ? '' : existing.endsWith('\n') ? '\n' : '\n\n';
    await fs.writeFile(apiFile, `${existing}${sep}${snippet}`, 'utf8');
    const doc = await vscode.workspace.openTextDocument(apiFile);
    await vscode.window.showTextDocument(doc);
}

export async function generateFixturesSnippetCommand(treeViewHelper: TreeViewHelper): Promise<void> {
    const apps = await treeViewHelper.getDataFromServer();
    if (!apps || apps.length === 0) {
        vscode.window.showWarningMessage('Frappe apps are not indexed yet.');
        return;
    }

    const items: Array<vscode.QuickPickItem & { doctype: string }> = [
        { label: 'Custom Field', description: 'Export Custom Fields filtered by module', doctype: 'Custom Field', picked: true },
        { label: 'Property Setter', description: 'Export Property Setters filtered by module', doctype: 'Property Setter', picked: true },
    ];
    for (const app of apps) {
        for (const modName in app.Modules) {
            const mod = app.Modules[modName];
            for (const dtName in mod.DocTypes) {
                items.push({
                    label: dtName,
                    description: `${app.Name} · ${mod.Name}`,
                    doctype: dtName,
                });
            }
        }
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

    const snippet = buildFixturesSnippet(
        selected.map((s) => s.doctype),
        moduleFilter?.trim() || undefined,
    );

    const editor = vscode.window.activeTextEditor;
    if (editor && path.basename(editor.document.fileName).toLowerCase() === 'hooks.py') {
        await editor.insertSnippet(new vscode.SnippetString(snippet));
        return;
    }

    await vscode.env.clipboard.writeText(snippet);
    vscode.window.showInformationMessage('Copied filtered hooks.py fixtures snippet to clipboard.');
}

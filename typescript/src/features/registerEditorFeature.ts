import * as fs from 'fs-extra';
import * as path from 'path';
import * as vscode from 'vscode';
import {
    formatRenameImpactMarkdown,
    formatStaticSqlPreviewMarkdown,
    RenameImpactDto,
    ScaffoldPlanDto,
    SqlPreviewDto,
} from '../commands/scaffold_core';
import {
    generateFixturesSnippetCommand,
    newPatchCommand,
    newWhitelistedApiCommand,
} from '../commands/scaffold_commands';
import { registerCommand } from '../common';
import { FrappeLanguageClient, TreeViewHelper } from '../tree_view_helper';
import { FrappeLogStreamer } from '../views/log_streamer';

export type DirectoryTarget = string | { dirPath?: string };

export async function openFrappeDirFile(dirPath: string | undefined, extensions: string[]): Promise<void> {
    if (!dirPath) {
        return;
    }
    const baseName = path.basename(dirPath);
    for (const ext of extensions) {
        const candidate = path.join(dirPath, `${baseName}${ext}`);
        if (await fs.pathExists(candidate)) {
            const doc = await vscode.workspace.openTextDocument(candidate);
            await vscode.window.showTextDocument(doc, { preview: true });
            return;
        }
    }
    void vscode.window.showInformationMessage(`No matching file found in ${dirPath}.`);
}

function getTargetDirectory(target?: DirectoryTarget): string | undefined {
    if (typeof target === 'string') {
        return target;
    }
    return target?.dirPath;
}

export interface EditorFeatureDeps {
    serverId: string;
    treeViewHelper: TreeViewHelper;
    logStreamer: FrappeLogStreamer;
    outputChannel: vscode.LogOutputChannel;
    runServer: () => Promise<void>;
    getClient?: () => FrappeLanguageClient | undefined;
}

async function applyScaffoldPlanWithPreview(plan: ScaffoldPlanDto): Promise<void> {
    if (!plan.ok) {
        void vscode.window.showWarningMessage(plan.error ?? 'Unable to prepare scaffold plan.');
        return;
    }
    if (plan.operations.length > 0) {
        const edit = new vscode.WorkspaceEdit();
        const metadata: vscode.WorkspaceEditEntryMetadata = {
            label: plan.change_annotation?.label ?? plan.summary,
            needsConfirmation: plan.needs_confirmation !== false,
        };
        for (const op of plan.operations) {
            const targetUri = vscode.Uri.file(op.file_path);
            if (op.op_kind === 'create') {
                edit.createFile(targetUri, { ignoreIfExists: true }, metadata);
                edit.insert(targetUri, new vscode.Position(0, 0), op.new_text, metadata);
            } else {
                const doc = await vscode.workspace.openTextDocument(targetUri);
                const fullRange = new vscode.Range(
                    new vscode.Position(0, 0),
                    doc.lineAt(Math.max(0, doc.lineCount - 1)).range.end,
                );
                edit.replace(targetUri, fullRange, op.new_text, metadata);
            }
        }
        await vscode.workspace.applyEdit(edit);
    } else if (plan.preview_text) {
        const doc = await vscode.workspace.openTextDocument({ content: plan.preview_text, language: 'typescript' });
        await vscode.window.showTextDocument(doc, { preview: true });
    }
    if (plan.clipboard_text) {
        await vscode.env.clipboard.writeText(plan.clipboard_text);
        vscode.window.setStatusBarMessage('Copied generated snippet to clipboard.', 3000);
    }
}

export function registerEditorFeature(deps: EditorFeatureDeps): vscode.Disposable[] {
    const { serverId, treeViewHelper, logStreamer, outputChannel, runServer, getClient } = deps;

    return [
        registerCommand(`${serverId}.showLogs`, () => {
            outputChannel.show();
        }),
        registerCommand(`${serverId}.restart`, async () => {
            await runServer();
        }),
        registerCommand(`${serverId}.refreshApps`, async () => {
            const refreshed = await treeViewHelper.refreshFromServer();
            if (!refreshed) {
                await runServer();
            }
        }),
        registerCommand(`${serverId}.openDocTypeController`, async (target?: DirectoryTarget) => {
            await openFrappeDirFile(getTargetDirectory(target), ['.py', '.js', '.json']);
        }),
        registerCommand(`${serverId}.openDocTypeSchema`, async (target?: DirectoryTarget) => {
            await openFrappeDirFile(getTargetDirectory(target), ['.json']);
        }),
        registerCommand(`${serverId}.copyName`, async (target?: string | { label?: string; name?: string }) => {
            const name = typeof target === 'string' ? target : target?.label ?? target?.name;
            if (name) {
                await vscode.env.clipboard.writeText(name);
                vscode.window.setStatusBarMessage(`Copied "${name}"`, 2500);
            }
        }),
        registerCommand(`${serverId}.openFileAtLine`, async (filePath?: string, line?: number) => {
            if (!filePath || !(await fs.pathExists(filePath))) {
                return;
            }
            const doc = await vscode.workspace.openTextDocument(filePath);
            const editor = await vscode.window.showTextDocument(doc, { preview: true });
            const lineIdx = Math.max(0, (line ?? 1) - 1);
            const pos = new vscode.Position(lineIdx, 0);
            editor.selection = new vscode.Selection(pos, pos);
            editor.revealRange(new vscode.Range(pos, pos), vscode.TextEditorRevealType.InCenter);
        }),
        registerCommand(
            `${serverId}.peekHookLocations`,
            async (uriStr?: string, line?: number, rawLocations?: Array<{ uri: string; line: number }>) => {
                if (!uriStr || !Array.isArray(rawLocations) || rawLocations.length === 0) {
                    return;
                }
                const docUri = vscode.Uri.parse(uriStr);
                const pos = new vscode.Position(Math.max(0, line ?? 0), 0);
                const locs = rawLocations.map((loc) => {
                    const targetPos = new vscode.Position(Math.max(0, loc.line ?? 0), 0);
                    return new vscode.Location(vscode.Uri.parse(loc.uri), targetPos);
                });
                await vscode.commands.executeCommand('editor.action.peekLocations', docUri, pos, locs, 'peek');
            },
        ),
        registerCommand(`${serverId}.newPatch`, () => newPatchCommand(treeViewHelper)),
        registerCommand(`${serverId}.newWhitelistedApi`, () => newWhitelistedApiCommand(treeViewHelper)),
        registerCommand(`${serverId}.generateFixturesSnippet`, () => generateFixturesSnippetCommand(treeViewHelper)),
        registerCommand(`${serverId}.previewStaticSql`, async () => {
            const editor = vscode.window.activeTextEditor;
            const client = getClient?.();
            if (!editor || !client) {
                void vscode.window.showInformationMessage('Open a Python file with a Frappe language server active.');
                return;
            }
            const dialect = await vscode.window.showQuickPick(['mariadb', 'postgres'], {
                title: 'Static SQL Preview — Select Dialect',
            });
            if (!dialect) {
                return;
            }
            const res = (await client.sendRequest('frappe/sqlPreview', {
                source: editor.document.getText(),
                line: editor.selection.active.line + 1,
                dialect,
            })) as SqlPreviewDto;
            const doc = await vscode.workspace.openTextDocument({
                content: formatStaticSqlPreviewMarkdown(res),
                language: 'markdown',
            });
            await vscode.window.showTextDocument(doc, { preview: true, viewColumn: vscode.ViewColumn.Beside });
        }),
        registerCommand(`${serverId}.previewRenameImpact`, async () => {
            const client = getClient?.();
            if (!client) {
                void vscode.window.showInformationMessage('Frappe language server is not ready yet.');
                return;
            }
            const ownerDoctype = await vscode.window.showInputBox({
                title: 'Frappe: Preview Rename Impact (Read-Only)',
                prompt: 'DocType name (e.g. Sales Invoice)',
            });
            if (!ownerDoctype) {
                return;
            }
            const fieldname = await vscode.window.showInputBox({
                title: 'Frappe: Preview Rename Impact (Read-Only)',
                prompt: 'Fieldname (leave blank to preview DocType rename)',
            });
            const proposedName = await vscode.window.showInputBox({
                title: 'Frappe: Preview Rename Impact (Read-Only)',
                prompt: fieldname ? `Proposed new fieldname for ${ownerDoctype}.${fieldname}` : `Proposed new DocType name`,
            });
            if (!proposedName) {
                return;
            }
            const res = (await client.sendRequest('frappe/renameImpact', {
                targetKind: fieldname ? 'field' : 'doctype',
                ownerDoctype,
                fieldname: fieldname || null,
                proposedName,
            })) as RenameImpactDto;
            const doc = await vscode.workspace.openTextDocument({
                content: formatRenameImpactMarkdown(res),
                language: 'markdown',
            });
            await vscode.window.showTextDocument(doc, { preview: true, viewColumn: vscode.ViewColumn.Beside });
        }),
        registerCommand(`${serverId}.newScheduledJob`, async () => {
            const client = getClient?.();
            if (!client) {
                void vscode.window.showInformationMessage('Frappe language server is not ready yet.');
                return;
            }
            const apps = (await treeViewHelper.getDataFromServer()) ?? [];
            const app = await vscode.window.showQuickPick(
                apps.map((a) => a.Name),
                { title: 'New Scheduled Job — Select App' },
            );
            if (!app) {
                return;
            }
            const functionName = await vscode.window.showInputBox({
                title: 'New Scheduled Job — Function Name',
                prompt: 'Python function name (snake_case)',
            });
            if (!functionName) {
                return;
            }
            const frequency = await vscode.window.showQuickPick(
                ['daily', 'hourly', 'weekly', 'monthly', 'all', 'daily_long', 'cron'],
                { title: 'New Scheduled Job — Frequency' },
            );
            if (!frequency) {
                return;
            }
            const plan = (await client.sendRequest('frappe/scaffolds/prepare', {
                kind: 'scheduled_job',
                params: { app, module: 'tasks', function_name: functionName, frequency },
            })) as ScaffoldPlanDto;
            await applyScaffoldPlanWithPreview(plan);
        }),
        registerCommand(`${serverId}.generateTypeScriptInterface`, async () => {
            const client = getClient?.();
            if (!client) {
                void vscode.window.showInformationMessage('Frappe language server is not ready yet.');
                return;
            }
            const doctype = await vscode.window.showInputBox({
                title: 'Generate TypeScript Interface (.d.ts)',
                prompt: 'DocType name (e.g. Sales Invoice)',
            });
            if (!doctype) {
                return;
            }
            const plan = (await client.sendRequest('frappe/scaffolds/prepare', {
                kind: 'typescript_interface',
                params: { doctype },
            })) as ScaffoldPlanDto;
            await applyScaffoldPlanWithPreview(plan);
        }),
        registerCommand(`${serverId}.streamBenchLogs`, () => logStreamer.streamLogCommand()),
        registerCommand(`${serverId}.findDocType`, async () => {
            const apps = await treeViewHelper.getDataFromServer();
            if (!apps || apps.length === 0) {
                void vscode.window.showInformationMessage('Frappe apps are not loaded yet.');
                return;
            }

            interface FrappeQuickPickItem extends vscode.QuickPickItem {
                itemName?: string;
                dirPath?: string;
                kindType?: 'doctype' | 'report';
            }

            const btnJs: vscode.QuickInputButton = {
                iconPath: new vscode.ThemeIcon('code'),
                tooltip: 'Open Client Script (.js)',
            };
            const btnJson: vscode.QuickInputButton = {
                iconPath: new vscode.ThemeIcon('json'),
                tooltip: 'Open JSON Schema (.json)',
            };
            const btnCopy: vscode.QuickInputButton = {
                iconPath: new vscode.ThemeIcon('copy'),
                tooltip: 'Copy Name',
            };

            const buildItems = (mode: 'all' | 'doctype' | 'report'): FrappeQuickPickItem[] => {
                const list: FrappeQuickPickItem[] = [];
                for (const app of apps) {
                    const appItems: FrappeQuickPickItem[] = [];
                    for (const modName in app.Modules) {
                        const mod = app.Modules[modName];
                        if (mode !== 'report') {
                            for (const dtName in mod.DocTypes) {
                                const dt = mod.DocTypes[dtName];
                                const fieldCount = Object.keys(dt.Fields ?? {}).length;
                                const summary = dt.description ? ` — ${dt.description}` : '';
                                appItems.push({
                                    label: `$(symbol-struct) ${dt.Name}`,
                                    description: `${mod.Name} · ${fieldCount}f${summary}`,
                                    itemName: dt.Name,
                                    dirPath: dt.Path,
                                    kindType: 'doctype',
                                    buttons: [btnJs, btnJson, btnCopy],
                                });
                            }
                        }
                        if (mode !== 'doctype') {
                            for (const repName in mod.Reports) {
                                const rep = mod.Reports[repName];
                                appItems.push({
                                    label: `$(graph-line) ${rep.Name}`,
                                    description: `${mod.Name} · ${rep.ReportType ?? 'Report'}`,
                                    itemName: rep.Name,
                                    dirPath: rep.Path,
                                    kindType: 'report',
                                    buttons: [btnJson, btnCopy],
                                });
                            }
                        }
                    }
                    if (appItems.length > 0) {
                        appItems.sort((a, b) => (a.itemName ?? '').localeCompare(b.itemName ?? ''));
                        list.push({
                            label: app.Version ? `${app.Name}  v${app.Version}` : app.Name,
                            kind: vscode.QuickPickItemKind.Separator,
                        });
                        list.push(...appItems);
                    }
                }
                return list;
            };

            let filterMode: 'all' | 'doctype' | 'report' = 'all';
            const qp = vscode.window.createQuickPick<FrappeQuickPickItem>();
            const syncQuickPick = () => {
                const modeLabel = filterMode === 'all' ? 'All' : filterMode === 'doctype' ? 'DocTypes' : 'Reports';
                const nextLabel = filterMode === 'all' ? 'DocTypes' : filterMode === 'doctype' ? 'Reports' : 'All';
                qp.title = `Frappe: Go to DocType or Report (${modeLabel})`;
                qp.placeholder = 'Search by DocType, Report, or Module  ·  Enter opens .py  ·  Buttons: .js / .json / Copy';
                qp.matchOnDescription = true;
                qp.buttons = [
                    {
                        iconPath: new vscode.ThemeIcon('filter'),
                        tooltip: `Filter: ${modeLabel} (click for ${nextLabel})`,
                    },
                ];
                qp.items = buildItems(filterMode);
            };
            syncQuickPick();

            qp.onDidTriggerButton(() => {
                filterMode = filterMode === 'all' ? 'doctype' : filterMode === 'doctype' ? 'report' : 'all';
                syncQuickPick();
            });

            qp.onDidTriggerItemButton(async (ev) => {
                const target = ev.item;
                if (!target.dirPath) {
                    return;
                }
                if (ev.button === btnCopy && target.itemName) {
                    await vscode.env.clipboard.writeText(target.itemName);
                    vscode.window.setStatusBarMessage(`Copied "${target.itemName}"`, 2500);
                    return;
                }
                qp.hide();
                if (ev.button === btnJson) {
                    await openFrappeDirFile(target.dirPath, ['.json']);
                } else if (ev.button === btnJs) {
                    await openFrappeDirFile(target.dirPath, ['.js', '.py', '.json']);
                }
            });

            qp.onDidAccept(async () => {
                const picked = qp.selectedItems[0];
                if (!picked?.dirPath) {
                    return;
                }
                qp.hide();
                await openFrappeDirFile(picked.dirPath, ['.py', '.js', '.json']);
            });

            qp.onDidHide(() => qp.dispose());
            qp.show();
        }),
    ];
}

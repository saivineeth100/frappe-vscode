import * as fs from 'fs-extra';
import * as path from 'path';
import * as vscode from 'vscode';
import {
    formatFileMarkdownLink,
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
import { loadAllPaginatedItems } from '../explorer/frappeExplorerCore';
import { FrappeLanguageClient, TreeViewHelper } from '../tree_view_helper';
import { FrappeLogStreamer } from '../views/log_streamer';
import { isAuthorizedWorkspacePath } from '../views/webview_session';

export type DirectoryTarget = string | { dirPath?: string };

export function getAuthorizedRoots(activeBenchRoot?: string): string[] {
    const roots: string[] = [];
    if (activeBenchRoot) {
        roots.push(activeBenchRoot);
    }
    for (const folder of vscode.workspace.workspaceFolders ?? []) {
        if (folder.uri.scheme === 'file') {
            roots.push(folder.uri.fsPath);
        }
    }
    return Array.from(new Set(roots));
}

export async function openFrappeDirFile(
    dirPath: string | undefined,
    extensions: string[],
    authorizedRoots?: readonly string[],
): Promise<void> {
    if (!dirPath) {
        return;
    }
    const roots = authorizedRoots && authorizedRoots.length > 0 ? authorizedRoots : getAuthorizedRoots();
    const baseName = path.basename(dirPath);
    for (const ext of extensions) {
        const candidate = path.join(dirPath, `${baseName}${ext}`);
        if (await fs.pathExists(candidate)) {
            const check = isAuthorizedWorkspacePath(candidate, roots);
            if (!check.ok || !check.canonicalPath) {
                void vscode.window.showWarningMessage(
                    check.reason ?? 'Refusing to open file outside authorized workspace.',
                );
                return;
            }
            const doc = await vscode.workspace.openTextDocument(check.canonicalPath);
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
    getActiveBenchRoot?: () => string | undefined;
}

function isAuthorizedScaffoldTarget(targetPath: string, authRoots: readonly string[]): boolean {
    const resolved = path.resolve(targetPath);
    if (fs.existsSync(resolved)) {
        return isAuthorizedWorkspacePath(resolved, authRoots).ok;
    }
    let ancestor = path.dirname(resolved);
    while (ancestor && !fs.existsSync(ancestor)) {
        const next = path.dirname(ancestor);
        if (next === ancestor) {
            break;
        }
        ancestor = next;
    }
    if (!ancestor || !fs.existsSync(ancestor)) {
        return false;
    }
    return isAuthorizedWorkspacePath(ancestor, authRoots).ok;
}

async function applyScaffoldPlanWithPreview(plan: ScaffoldPlanDto, authRoots: readonly string[]): Promise<void> {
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
            if (!isAuthorizedScaffoldTarget(op.file_path, authRoots)) {
                void vscode.window.showWarningMessage(
                    `Refusing scaffold operation targeting "${op.file_path}" outside authorized workspace roots.`,
                );
                return;
            }
            const targetUri = vscode.Uri.file(op.file_path);
            if (op.op_kind === 'create') {
                if (await fs.pathExists(op.file_path)) {
                    void vscode.window.showWarningMessage(
                        `Skipped creating "${op.file_path}" because the file already exists.`,
                    );
                    return;
                }
                edit.createFile(targetUri, { ignoreIfExists: false }, metadata);
                if (op.new_text.length > 0) {
                    edit.insert(targetUri, new vscode.Position(0, 0), op.new_text, metadata);
                }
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
        const previewLanguage = plan.kind === 'fixtures_snippet' ? 'python' : 'typescript';
        const doc = await vscode.workspace.openTextDocument({
            content: plan.preview_text,
            language: previewLanguage,
        });
        await vscode.window.showTextDocument(doc, { preview: true });
    }
    if (plan.clipboard_text) {
        await vscode.env.clipboard.writeText(plan.clipboard_text);
        vscode.window.setStatusBarMessage('Copied generated snippet to clipboard.', 3000);
    }
}

export function registerEditorFeature(deps: EditorFeatureDeps): vscode.Disposable[] {
    const { serverId, treeViewHelper, logStreamer, outputChannel, runServer, getClient, getActiveBenchRoot } = deps;
    const roots = () => getAuthorizedRoots(getActiveBenchRoot?.());
    const applyAuthorizedScaffoldPlan = (plan: ScaffoldPlanDto) => applyScaffoldPlanWithPreview(plan, roots());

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
            await openFrappeDirFile(getTargetDirectory(target), ['.py', '.js', '.json'], roots());
        }),
        registerCommand(`${serverId}.openDocTypeClientScript`, async (target?: DirectoryTarget) => {
            await openFrappeDirFile(getTargetDirectory(target), ['.js', '.py'], roots());
        }),
        registerCommand(`${serverId}.openDocTypeSchema`, async (target?: DirectoryTarget) => {
            await openFrappeDirFile(getTargetDirectory(target), ['.json'], roots());
        }),
        registerCommand(`${serverId}.copyName`, async (target?: string | { label?: string; name?: string }) => {
            const name = typeof target === 'string' ? target : (target?.label ?? target?.name);
            if (name) {
                await vscode.env.clipboard.writeText(name);
                vscode.window.setStatusBarMessage(`Copied "${name}"`, 2500);
            }
        }),
        registerCommand(`${serverId}.openFileAtLine`, async (filePath?: string, line?: number) => {
            if (!filePath || !(await fs.pathExists(filePath))) {
                return;
            }
            const check = isAuthorizedWorkspacePath(filePath, roots());
            if (!check.ok || !check.canonicalPath) {
                void vscode.window.showWarningMessage(
                    check.reason ?? 'Refusing to open file outside authorized workspace.',
                );
                return;
            }
            const doc = await vscode.workspace.openTextDocument(check.canonicalPath);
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
                const authRoots = roots();
                const docUri = vscode.Uri.parse(uriStr);
                if (docUri.scheme === 'file' && !isAuthorizedWorkspacePath(docUri.fsPath, authRoots).ok) {
                    return;
                }
                const pos = new vscode.Position(Math.max(0, line ?? 0), 0);
                const locs: vscode.Location[] = [];
                for (const loc of rawLocations) {
                    const targetUri = vscode.Uri.parse(loc.uri);
                    if (targetUri.scheme !== 'file') {
                        continue;
                    }
                    const check = isAuthorizedWorkspacePath(targetUri.fsPath, authRoots);
                    if (!check.ok || !check.canonicalPath) {
                        continue;
                    }
                    const targetPos = new vscode.Position(Math.max(0, loc.line ?? 0), 0);
                    locs.push(new vscode.Location(vscode.Uri.file(check.canonicalPath), targetPos));
                }
                if (locs.length > 0) {
                    await vscode.commands.executeCommand('editor.action.peekLocations', docUri, pos, locs, 'peek');
                }
            },
        ),
        registerCommand(`${serverId}.newPatch`, () =>
            newPatchCommand(treeViewHelper, () => getClient?.(), applyAuthorizedScaffoldPlan),
        ),
        registerCommand(`${serverId}.newWhitelistedApi`, () =>
            newWhitelistedApiCommand(treeViewHelper, () => getClient?.(), applyAuthorizedScaffoldPlan),
        ),
        registerCommand(`${serverId}.generateFixturesSnippet`, () =>
            generateFixturesSnippetCommand(treeViewHelper, () => getClient?.(), applyAuthorizedScaffoldPlan),
        ),
        registerCommand(`${serverId}.lookupTranslations`, async () => {
            const client = getClient?.();
            if (!client?.isRunning()) {
                void vscode.window.showInformationMessage('Frappe language server is not ready yet.');
                return;
            }
            const editor = vscode.window.activeTextEditor;
            const selectedText =
                editor && !editor.selection.isEmpty ? editor.document.getText(editor.selection).trim() : '';
            const query = await vscode.window.showInputBox({
                title: 'Frappe: Lookup Translation Catalogue (F079)',
                prompt: 'Source text to search in app translations/*.csv (leave blank to inspect placeholder mismatches)',
                value: selectedText,
            });
            if (query === undefined) {
                return;
            }
            if (!client.isRunning()) {
                void vscode.window.showWarningMessage('Frappe language server is not running.');
                return;
            }
            let res: {
                totalCatalogEntries?: number;
                matches?: Array<{
                    locale: string;
                    source_text: string;
                    translated_text: string;
                    file_path: string;
                    line: number;
                }>;
                placeholderMismatches?: Array<{
                    locale: string;
                    source_text: string;
                    reason: string;
                    file_path: string;
                    line: number;
                }>;
            };
            try {
                res = (await client.sendRequest('frappe/translations/lookup', {
                    sourceText: query,
                })) as typeof res;
            } catch (err) {
                void vscode.window.showErrorMessage(
                    `Translation lookup failed: ${err instanceof Error ? err.message : String(err)}`,
                );
                return;
            }
            const matches = res?.matches ?? [];
            const mismatches = res?.placeholderMismatches ?? [];
            const lines = [
                `# Frappe Translation Catalogue Lookup`,
                '',
                `- **Query:** \`${query || '(all)'}\``,
                `- **Coverage:** Indexed app \`translations/*.csv\` catalogs (read-only)`,
                `- **Catalog entries scanned:** ${res?.totalCatalogEntries ?? 0}`,
                `- **Matches:** ${matches.length}`,
                `- **Placeholder mismatches:** ${mismatches.length}`,
                '',
                ...(mismatches.length > 0
                    ? [
                          '## Placeholder Mismatches',
                          ...mismatches.map(
                              (m) =>
                                  `- [${m.locale}] \`${m.source_text}\` — ${m.reason} (${formatFileMarkdownLink(m.file_path, m.line)})`,
                          ),
                          '',
                      ]
                    : []),
                '## Matches',
                ...(matches.length > 0
                    ? matches
                          .slice(0, 100)
                          .map(
                              (m) =>
                                  `- [${m.locale}] \`${m.source_text}\` → \`${m.translated_text}\` (${formatFileMarkdownLink(m.file_path, m.line)})`,
                          )
                    : ['- No matching translation entries found.']),
            ];
            const doc = await vscode.workspace.openTextDocument({
                content: lines.join('\n') + '\n',
                language: 'markdown',
            });
            await vscode.window.showTextDocument(doc, { preview: true, viewColumn: vscode.ViewColumn.Beside });
        }),
        registerCommand(`${serverId}.previewStaticSql`, async (dialectArg?: 'mariadb' | 'postgres') => {
            const editor = vscode.window.activeTextEditor;
            const client = getClient?.();
            if (!editor || !client?.isRunning()) {
                void vscode.window.showInformationMessage('Open a Python file with a Frappe language server active.');
                return;
            }
            const dialect =
                dialectArg === 'mariadb' || dialectArg === 'postgres'
                    ? dialectArg
                    : await vscode.window.showQuickPick(['mariadb', 'postgres'], {
                          title: 'Static SQL Preview — Select Dialect',
                      });
            if (!dialect) {
                return;
            }
            if (!client.isRunning()) {
                void vscode.window.showWarningMessage('Frappe language server is not running.');
                return;
            }
            let res: SqlPreviewDto;
            try {
                res = (await client.sendRequest('frappe/sqlPreview', {
                    source: editor.document.getText(),
                    line: editor.selection.active.line + 1,
                    dialect,
                })) as SqlPreviewDto;
            } catch (err) {
                void vscode.window.showErrorMessage(
                    `Static SQL preview failed: ${err instanceof Error ? err.message : String(err)}`,
                );
                return;
            }
            const doc = await vscode.workspace.openTextDocument({
                content: formatStaticSqlPreviewMarkdown(res),
                language: 'markdown',
            });
            await vscode.window.showTextDocument(doc, { preview: true, viewColumn: vscode.ViewColumn.Beside });
        }),
        registerCommand(`${serverId}.previewRenameImpact`, async () => {
            const client = getClient?.();
            if (!client?.isRunning()) {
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
            if (fieldname === undefined) {
                return;
            }
            const proposedName = await vscode.window.showInputBox({
                title: 'Frappe: Preview Rename Impact (Read-Only)',
                prompt: fieldname
                    ? `Proposed new fieldname for ${ownerDoctype}.${fieldname}`
                    : `Proposed new DocType name`,
            });
            if (!proposedName) {
                return;
            }
            if (!client.isRunning()) {
                void vscode.window.showWarningMessage('Frappe language server is not running.');
                return;
            }
            let res: RenameImpactDto;
            try {
                res = (await client.sendRequest('frappe/renameImpact', {
                    targetKind: fieldname ? 'field' : 'doctype',
                    ownerDoctype,
                    fieldname: fieldname || null,
                    proposedName,
                })) as RenameImpactDto;
            } catch (err) {
                void vscode.window.showErrorMessage(
                    `Rename impact preview failed: ${err instanceof Error ? err.message : String(err)}`,
                );
                return;
            }
            const doc = await vscode.workspace.openTextDocument({
                content: formatRenameImpactMarkdown(res),
                language: 'markdown',
            });
            await vscode.window.showTextDocument(doc, { preview: true, viewColumn: vscode.ViewColumn.Beside });
        }),
        registerCommand(`${serverId}.newScheduledJob`, async () => {
            const client = getClient?.();
            if (!client?.isRunning()) {
                void vscode.window.showInformationMessage('Frappe language server is not ready yet.');
                return;
            }
            const appItems = await loadAllPaginatedItems((req) => treeViewHelper.getPaginatedData(req), {
                dataType: 'app-summary',
            });
            const appNames = appItems.map((a) => String(a.name ?? '')).filter(Boolean);
            const app = await vscode.window.showQuickPick(appNames, { title: 'New Scheduled Job — Select App' });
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
            let cronExpression: string | undefined;
            if (frequency === 'cron') {
                cronExpression = await vscode.window.showInputBox({
                    title: 'New Scheduled Job — Cron Expression',
                    prompt: '5-field cron expression (e.g. 0 0 * * * for midnight daily)',
                    value: '0 0 * * *',
                });
                if (!cronExpression) {
                    return;
                }
            }
            if (!client.isRunning()) {
                void vscode.window.showWarningMessage('Frappe language server is not running.');
                return;
            }
            try {
                const plan = (await client.sendRequest('frappe/scaffolds/prepare', {
                    kind: 'scheduled_job',
                    params: {
                        app,
                        module: 'tasks',
                        function_name: functionName,
                        frequency,
                        ...(cronExpression ? { cron_expression: cronExpression } : {}),
                    },
                })) as ScaffoldPlanDto;
                await applyAuthorizedScaffoldPlan(plan);
            } catch (err) {
                void vscode.window.showErrorMessage(
                    `Failed to prepare scheduled job scaffold: ${err instanceof Error ? err.message : String(err)}`,
                );
            }
        }),
        registerCommand(`${serverId}.generateTypeScriptInterface`, async () => {
            const client = getClient?.();
            if (!client?.isRunning()) {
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
            const outputPath = await vscode.window.showInputBox({
                title: 'Generate TypeScript Interface (.d.ts) — Optional Output File',
                prompt: 'Optional .d.ts file path to write via WorkspaceEdit preview (leave blank to open read-only preview)',
            });
            if (outputPath === undefined) {
                return;
            }
            const trimmedPath = outputPath.trim();
            if (!client.isRunning()) {
                void vscode.window.showWarningMessage('Frappe language server is not running.');
                return;
            }
            try {
                const plan = (await client.sendRequest('frappe/scaffolds/prepare', {
                    kind: 'typescript_interface',
                    params: {
                        doctype,
                        ...(trimmedPath ? { output_path: trimmedPath } : {}),
                    },
                })) as ScaffoldPlanDto;
                await applyAuthorizedScaffoldPlan(plan);
            } catch (err) {
                void vscode.window.showErrorMessage(
                    `Failed to generate TypeScript interface: ${err instanceof Error ? err.message : String(err)}`,
                );
            }
        }),
        registerCommand(`${serverId}.streamBenchLogs`, () => logStreamer.streamLogCommand()),
        registerCommand(`${serverId}.findDocType`, async () => {
            const [appRows, dtRows, repRows] = await Promise.all([
                loadAllPaginatedItems((req) => treeViewHelper.getPaginatedData(req), { dataType: 'app-summary' }),
                loadAllPaginatedItems((req) => treeViewHelper.getPaginatedData(req), { dataType: 'children' }),
                loadAllPaginatedItems((req) => treeViewHelper.getPaginatedData(req), {
                    dataType: 'search',
                    category: 'report',
                }),
            ]);
            if (appRows.length === 0 && dtRows.length === 0) {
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

            const appVersions = new Map<string, string>();
            for (const row of appRows) {
                if (typeof row.name === 'string') {
                    appVersions.set(row.name, typeof row.version === 'string' ? row.version : '');
                }
            }

            const buildItems = (mode: 'all' | 'doctype' | 'report'): FrappeQuickPickItem[] => {
                const byApp = new Map<string, FrappeQuickPickItem[]>();
                if (mode !== 'report') {
                    for (const row of dtRows) {
                        const name = String(row.name ?? '');
                        const app = String(row.app ?? '');
                        if (!name) {
                            continue;
                        }
                        const mod = String(row.module ?? '');
                        const fieldCount = Number(row.fieldCount ?? 0);
                        const list = byApp.get(app) ?? [];
                        list.push({
                            label: `$(symbol-struct) ${name}`,
                            description: `${mod} · ${fieldCount}f`,
                            itemName: name,
                            dirPath: typeof row.dirPath === 'string' ? row.dirPath : undefined,
                            kindType: 'doctype',
                            buttons: [btnJs, btnJson, btnCopy],
                        });
                        byApp.set(app, list);
                    }
                }
                if (mode !== 'doctype') {
                    for (const row of repRows) {
                        if (String(row.kind ?? '') !== 'report') {
                            continue;
                        }
                        const name = String(row.name ?? '');
                        const app = String(row.app ?? '');
                        if (!name) {
                            continue;
                        }
                        const mod = String(row.module ?? '');
                        const repType = String(row.reportType ?? 'Report');
                        const list = byApp.get(app) ?? [];
                        list.push({
                            label: `$(graph-line) ${name}`,
                            description: `${mod} · ${repType}`,
                            itemName: name,
                            dirPath: typeof row.dirPath === 'string' ? row.dirPath : undefined,
                            kindType: 'report',
                            buttons: [btnJson, btnCopy],
                        });
                        byApp.set(app, list);
                    }
                }
                const out: FrappeQuickPickItem[] = [];
                for (const [appName, appItems] of Array.from(byApp.entries()).sort((a, b) =>
                    a[0].localeCompare(b[0]),
                )) {
                    if (appItems.length === 0) {
                        continue;
                    }
                    appItems.sort((a, b) => (a.itemName ?? '').localeCompare(b.itemName ?? ''));
                    const ver = appVersions.get(appName);
                    out.push({
                        label: ver ? `${appName}  v${ver}` : appName,
                        kind: vscode.QuickPickItemKind.Separator,
                    });
                    out.push(...appItems);
                }
                return out;
            };

            let filterMode: 'all' | 'doctype' | 'report' = 'all';
            const qp = vscode.window.createQuickPick<FrappeQuickPickItem>();
            const syncQuickPick = () => {
                const modeLabel = filterMode === 'all' ? 'All' : filterMode === 'doctype' ? 'DocTypes' : 'Reports';
                const nextLabel = filterMode === 'all' ? 'DocTypes' : filterMode === 'doctype' ? 'Reports' : 'All';
                qp.title = `Frappe: Go to DocType or Report (${modeLabel})`;
                qp.placeholder =
                    'Search by DocType, Report, or Module  ·  Enter opens .py  ·  Buttons: .js / .json / Copy';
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
                    await openFrappeDirFile(target.dirPath, ['.json'], roots());
                } else if (ev.button === btnJs) {
                    await openFrappeDirFile(target.dirPath, ['.js', '.py', '.json'], roots());
                }
            });

            qp.onDidAccept(async () => {
                const picked = qp.selectedItems[0];
                if (!picked?.dirPath) {
                    return;
                }
                qp.hide();
                await openFrappeDirFile(picked.dirPath, ['.py', '.js', '.json'], roots());
            });

            qp.onDidHide(() => qp.dispose());
            qp.show();
        }),
    ];
}

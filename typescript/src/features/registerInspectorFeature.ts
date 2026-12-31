import * as fs from 'node:fs';
import * as path from 'node:path';
import * as vscode from 'vscode';
import {
    buildDebugpyConfig,
    checkDebugpyLaunchReady,
    checkTcpPortAvailable,
    DebugTargetKind,
    hasInstalledDebugpyAdapter,
    mergeLaunchConfigAdditively,
} from '../commands/debug_commands';
import {
    MANUAL_ARGS_FIELD_NAME,
    buildApprovalInputFields,
    buildBenchExecuteArgv,
    extractExecutionErrorSummary,
    formatExecutionResponse,
    parseCallableParams,
    parseManualArgsInput,
} from '../commands/benchExecuteCore';
import {
    buildBenchCustomCommandArgv,
    buildClickApprovalInputFields,
    parseClickCommandSpec,
    redactCustomCommandOutput,
} from '../commands/benchCustomCommandCore';
import { launchBenchTerminal } from '../commands/benchTerminal';
import { EffectGateway, redactSecrets, validateBenchArgv } from '../commands/effects';
import { ApprovalDialogAction, openApprovalDialog, registerCommand } from '../common';
import { FrappeExplorerProvider } from '../explorer/frappeExplorer';
import {
    buildDeskUrl,
    DeskRouteKind,
    ExplorerBrowseCategory,
    ExplorerSearchCategory,
    ExplorerTreeNode,
    loadAllPaginatedItems,
} from '../explorer/frappeExplorerCore';
import { resolveBenchExecutable } from '../testing/frappeTestController';
import { FrappeLanguageClient, TreeViewHelper } from '../tree_view_helper';
import { DocTypeGraphPanel } from '../views/doctype_graph_webview';
import {
    DocTypeInspectorPayload,
    INSPECTOR_ALLOWED_MESSAGES,
    InspectorTab,
    renderDocTypeInspectorHtml,
    tokenizeInspectorPayload,
} from '../views/doctype_inspector_html';
import { resolveSiteOrigin } from '../views/site_workbench';
import { parseSafeHttpOrigin } from '../views/site_workbench_core';
import {
    createWebviewPanelOptions,
    isAuthorizedWorkspacePath,
    WebviewRegistry,
    WebviewSession,
} from '../views/webview_session';
import { WebviewKind } from '../views/webview_shell_html';
import { resolveReactWebviewAssets } from '../views/webview_utils';
import { getAuthorizedRoots } from './registerEditorFeature';

export interface InspectorFeatureDeps {
    serverId: string;
    extensionUri: vscode.Uri;
    treeViewHelper: TreeViewHelper;
    graphPanel: DocTypeGraphPanel;
    webviewRegistry: WebviewRegistry;
    gateway: EffectGateway;
    outputChannel: vscode.LogOutputChannel;
    getClient?: () => FrappeLanguageClient | undefined;
    getActiveBenchRoot?: () => string | undefined;
    getActiveSite?: () => string | undefined;
    getActiveInterpreterPath?: () => string | undefined;
}

const SAFE_CALLABLE_RE = /^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+$/;

function extractDocTypeArg(arg?: string | Partial<ExplorerTreeNode>): string | undefined {
    if (typeof arg === 'string') {
        return arg.trim() || undefined;
    }
    if (arg && typeof arg === 'object') {
        const cand = arg.doctypeName ?? arg.label;
        return typeof cand === 'string' && cand.trim() ? cand.trim() : undefined;
    }
    return undefined;
}

function isApprovedDeskOrigin(candidateOrigin: string, resolvedSiteOrigin: string): boolean {
    const safeCandidate = parseSafeHttpOrigin(candidateOrigin);
    if (!safeCandidate) {
        return false;
    }
    const safeExpected = parseSafeHttpOrigin(resolvedSiteOrigin);
    if (safeExpected && safeCandidate === safeExpected) {
        return true;
    }
    try {
        const parsed = new URL(safeCandidate);
        const h = parsed.hostname.toLowerCase();
        return (
            h === 'localhost' || h === '127.0.0.1' || h === '[::1]' || h.endsWith('.localhost') || h.endsWith('.local')
        );
    } catch {
        return false;
    }
}

function showExecuteFallbackToast(
    callable: string,
    site: string,
    status: string,
    preview: string,
    outputChannel: vscode.LogOutputChannel,
): void {
    const singleLine = preview.replace(/\s+/g, ' ').trim();
    const snippet = singleLine.length > 140 ? `${singleLine.slice(0, 137)}…` : singleLine;
    const message =
        status === 'succeeded'
            ? snippet
                ? `bench execute ${callable} succeeded on ${site}: ${snippet}`
                : `bench execute ${callable} succeeded on ${site} (no output returned).`
            : `bench execute ${callable} ended with status "${status}": ${snippet || 'see Frappe output channel.'}`;
    const showAction =
        status === 'succeeded'
            ? vscode.window.showInformationMessage(message, 'Show Output')
            : vscode.window.showWarningMessage(message, 'Show Output');
    void showAction.then((choice) => {
        if (choice === 'Show Output') {
            outputChannel.show(true);
        }
    });
}

async function runBenchExecuteWithDialog(opts: {
    callable: string;
    benchRoot: string;
    site: string;
    paramsArg: unknown;
    gateway: EffectGateway;
    outputChannel: vscode.LogOutputChannel;
}): Promise<void> {
    const { callable, benchRoot, site, paramsArg, gateway, outputChannel } = opts;
    const hostId = vscode.env.remoteName || 'local';
    const benchExe = (await resolveBenchExecutable(benchRoot)) ?? 'bench';
    const parsedParams = Array.isArray(paramsArg) ? parseCallableParams(paramsArg) : undefined;
    const basePreview = redactSecrets([benchExe, '--site', site, 'execute', callable].join(' '));
    const dialog = openApprovalDialog(`Execute ${callable}`);
    const abortController = new AbortController();
    const cancelSub = dialog.onCancel(() => abortController.abort());

    try {
        let values: Record<string, string> = {};
        let validationError: string | undefined;
        let resolvedArgv: string[] | undefined;
        let runInTerminal = false;

        while (!resolvedArgv) {
            const inputs = buildApprovalInputFields(parsedParams, values);
            const promptRes = await dialog.promptWithInputs({
                title: `Execute ${callable}`,
                confirmLabel: 'Proceed',
                confirmIcon: 'play',
                cancelLabel: 'Cancel',
                extraAction: { id: ApprovalDialogAction.Terminal, label: 'Run in Terminal' },
                summary: `Run callable on active site "${site}"`,
                contextFacts: [
                    { label: 'Host', value: hostId },
                    { label: 'Site', value: site },
                    { label: 'Bench', value: benchRoot },
                ],
                commandPreview: basePreview,
                inputs: inputs.length > 0 ? inputs : undefined,
                validationError,
            });
            if (promptRes.action === ApprovalDialogAction.Cancel) {
                return;
            }
            values = promptRes.values;
            runInTerminal = promptRes.action === ApprovalDialogAction.Terminal;
            if (parsedParams === undefined) {
                const manual = parseManualArgsInput(values[MANUAL_ARGS_FIELD_NAME] ?? '');
                if (!manual.ok) {
                    validationError = manual.error;
                    continue;
                }
                const candidate = ['--site', site, 'execute', callable, ...manual.extraArgv];
                const argvCheck = validateBenchArgv('execute', candidate);
                if (!argvCheck.ok) {
                    validationError = argvCheck.reason ?? 'Arguments contain disallowed characters.';
                    continue;
                }
                resolvedArgv = candidate;
                continue;
            }
            const built = buildBenchExecuteArgv({
                site,
                callable,
                params: parsedParams,
                values,
            });
            if (!built.ok) {
                validationError = built.error;
                continue;
            }
            resolvedArgv = built.argv;
        }

        const commandPreview = redactSecrets([benchExe, ...resolvedArgv].join(' '));
        if (runInTerminal) {
            if (!vscode.workspace.isTrusted) {
                void vscode.window.showWarningMessage('Workspace is untrusted; bench commands are disabled.');
                return;
            }
            dialog.close();
            outputChannel.info(`[bench execute ${callable}] launched in terminal: $ ${commandPreview}`);
            launchBenchTerminal('Frappe Bench', benchRoot, benchExe, resolvedArgv, { reuse: true });
            return;
        }
        dialog.setProgress({
            title: `Executing ${callable}`,
            statusText: `Running on "${site}"…`,
            commandPreview,
            cancellable: true,
        });

        const outcome = await gateway.executeFinite(
            {
                hostId,
                benchRoot,
                site,
                operation: 'execute',
                executable: benchExe,
                argv: resolvedArgv,
                summary: `Execute callable "${callable}" on active site "${site}"`,
                alreadyConfirmed: true,
            },
            abortController.signal,
            (chunk) => dialog.appendLog(chunk),
        );

        const omittedSuffix = outcome.omittedBytes > 0 ? ` omittedBytes=${outcome.omittedBytes}` : '';
        outputChannel.info(
            `[bench execute ${callable}] status=${outcome.status} exit=${outcome.exitCode ?? 'n/a'}${omittedSuffix}`,
        );
        outputChannel.info(`$ ${commandPreview}`);
        if (outcome.output) {
            outputChannel.info(outcome.output);
        }

        if (outcome.status === 'rejected') {
            return;
        }

        if (outcome.status === 'succeeded') {
            const formatted = formatExecutionResponse(outcome.output);
            if (dialog.isDisposed) {
                showExecuteFallbackToast(callable, site, outcome.status, formatted.text, outputChannel);
                return;
            }
            await dialog.showResult({
                title: `bench execute succeeded`,
                summary: `${callable} on ${site}`,
                contextFacts: [
                    { label: 'Site', value: site },
                    { label: 'Exit Code', value: String(outcome.exitCode ?? 0) },
                ],
                commandPreview,
                output: formatted.text,
                omittedBytes: outcome.omittedBytes,
            });
            return;
        }

        const errorSummary = extractExecutionErrorSummary(outcome.output, outcome.reason);
        if (dialog.isDisposed) {
            showExecuteFallbackToast(callable, site, outcome.status, errorSummary, outputChannel);
            return;
        }
        await dialog.showError({
            title: `bench execute ${outcome.status}`,
            message: errorSummary,
            logTail: outcome.output || outcome.reason,
        });
    } finally {
        cancelSub.dispose();
        dialog.close();
    }
}

async function runBenchCustomCommandWithDialog(opts: {
    rawSpec: unknown;
    commandId?: string;
    benchRoot: string;
    site?: string;
    gateway: EffectGateway;
    outputChannel: vscode.LogOutputChannel;
}): Promise<void> {
    const { rawSpec, commandId, benchRoot, site, gateway, outputChannel } = opts;
    const spec = parseClickCommandSpec(rawSpec);
    if (!spec) {
        void vscode.window.showWarningMessage('Unable to parse custom bench command metadata.');
        return;
    }
    const hostId = vscode.env.remoteName || 'local';
    const benchExe = (await resolveBenchExecutable(benchRoot)) ?? 'bench';
    const cmdLabel = spec.commandPath.join(' ');
    const basePreview = redactSecrets([benchExe, ...spec.commandPath].join(' '));
    const dialog = openApprovalDialog(`bench ${cmdLabel}`);
    const abortController = new AbortController();
    const cancelSub = dialog.onCancel(() => abortController.abort());

    try {
        let values: Record<string, string> = {};
        let validationError: string | undefined;
        let resolved:
            | {
                  argv: string[];
                  redactedPreview: string;
                  secretValues: string[];
                  omittedSecretFlags: string[];
              }
            | undefined;
        let runInTerminal = false;

        const exportNotice =
            !spec.isExported && !spec.isSubcommand ? ' · Not listed in commands = [...] (per Frappe bench docs)' : '';
        const summaryText = `${spec.help ?? `Run custom bench command "${cmdLabel}"`}${exportNotice}`;

        while (!resolved) {
            const inputs = buildClickApprovalInputFields(spec, site, values);
            const promptRes = await dialog.promptWithInputs({
                title: `bench ${cmdLabel}`,
                confirmLabel: 'Proceed',
                confirmIcon: 'play',
                cancelLabel: 'Cancel',
                extraAction: { id: ApprovalDialogAction.Terminal, label: 'Run in Terminal' },
                infoActionLabel: 'View Command Info →',
                summary: summaryText,
                contextFacts: [
                    { label: 'Host', value: hostId },
                    ...(site ? [{ label: 'Active Site', value: site }] : []),
                    { label: 'Bench', value: benchRoot },
                ],
                commandPreview: basePreview,
                inputs,
                validationError,
            });
            if (promptRes.action === ApprovalDialogAction.Cancel) {
                return;
            }
            if (promptRes.action === ApprovalDialogAction.Info) {
                dialog.close();
                await vscode.commands.executeCommand(
                    'frappe-vscode.showCommandDetail',
                    commandId ?? { commandPath: cmdLabel },
                );
                return;
            }
            values = promptRes.values;
            runInTerminal = promptRes.action === ApprovalDialogAction.Terminal;
            const built = buildBenchCustomCommandArgv({
                spec,
                activeSite: site,
                values,
                mode: runInTerminal ? 'terminal' : 'dialog',
            });
            if (!built.ok) {
                validationError = built.error;
                continue;
            }
            resolved = built;
        }

        const commandPreview = redactSecrets(`${benchExe} ${resolved.redactedPreview}`);
        if (runInTerminal) {
            if (!vscode.workspace.isTrusted) {
                void vscode.window.showWarningMessage('Workspace is untrusted; bench commands are disabled.');
                return;
            }
            dialog.close();
            outputChannel.info(`[bench ${cmdLabel}] launched in terminal: $ ${commandPreview}`);
            if (resolved.omittedSecretFlags.length > 0) {
                void vscode.window.showInformationMessage(
                    `Secret option(s) ${resolved.omittedSecretFlags.join(', ')} were omitted from the terminal command so Click prompts you interactively.`,
                );
            }
            launchBenchTerminal('Frappe Bench', benchRoot, benchExe, resolved.argv, { reuse: true });
            return;
        }

        const secretValues = resolved.secretValues;
        dialog.setProgress({
            title: `Running bench ${cmdLabel}`,
            statusText: `Executing on "${benchRoot}"…`,
            commandPreview,
            cancellable: true,
        });

        const outcome = await gateway.executeFinite(
            {
                hostId,
                benchRoot,
                site,
                operation: 'custom-command',
                executable: benchExe,
                argv: resolved.argv,
                summary: `Run custom bench command "${cmdLabel}"`,
                alreadyConfirmed: true,
            },
            abortController.signal,
            (chunk) => dialog.appendLog(redactCustomCommandOutput(chunk, secretValues)),
        );

        const safeOutput = redactCustomCommandOutput(outcome.output, secretValues);
        const omittedSuffix = outcome.omittedBytes > 0 ? ` omittedBytes=${outcome.omittedBytes}` : '';
        outputChannel.info(
            `[bench ${cmdLabel}] status=${outcome.status} exit=${outcome.exitCode ?? 'n/a'}${omittedSuffix}`,
        );
        outputChannel.info(`$ ${commandPreview}`);
        if (safeOutput) {
            outputChannel.info(safeOutput);
        }

        if (outcome.status === 'rejected') {
            return;
        }

        if (outcome.status === 'succeeded') {
            const formatted = formatExecutionResponse(safeOutput);
            if (dialog.isDisposed) {
                showExecuteFallbackToast(cmdLabel, site ?? 'bench', outcome.status, formatted.text, outputChannel);
                return;
            }
            await dialog.showResult({
                title: `bench ${cmdLabel} succeeded`,
                summary: site ? `Active site: ${site}` : benchRoot,
                contextFacts: [{ label: 'Exit Code', value: String(outcome.exitCode ?? 0) }],
                commandPreview,
                output: formatted.text,
                omittedBytes: outcome.omittedBytes,
            });
            return;
        }

        const errorSummary = extractExecutionErrorSummary(safeOutput, outcome.reason);
        if (dialog.isDisposed) {
            showExecuteFallbackToast(cmdLabel, site ?? 'bench', outcome.status, errorSummary, outputChannel);
            return;
        }
        await dialog.showError({
            title: `bench ${cmdLabel} ${outcome.status}`,
            message: errorSummary,
            logTail: safeOutput || outcome.reason,
        });
    } finally {
        cancelSub.dispose();
        dialog.close();
    }
}

export function registerInspectorFeature(deps: InspectorFeatureDeps): vscode.Disposable[] {
    const {
        serverId,
        extensionUri,
        treeViewHelper,
        graphPanel,
        webviewRegistry,
        gateway,
        outputChannel,
        getClient,
        getActiveBenchRoot,
        getActiveSite,
        getActiveInterpreterPath,
    } = deps;
    const explorerProvider = new FrappeExplorerProvider(treeViewHelper);
    const explorerView = vscode.window.createTreeView('frappe_explorer', {
        treeDataProvider: explorerProvider,
        showCollapseAll: true,
    });
    explorerProvider.attachTreeView(explorerView);
    const openInspectors = new Map<
        string,
        {
            panel: vscode.WebviewPanel;
            session: WebviewSession;
            latestPayload: DocTypeInspectorPayload;
            ready: boolean;
        }
    >();
    const authRoots = () => getAuthorizedRoots(getActiveBenchRoot?.());

    return [
        explorerProvider,
        explorerView,
        {
            dispose: () => {
                for (const entry of openInspectors.values()) {
                    entry.panel.dispose();
                    entry.session.dispose();
                }
                openInspectors.clear();
            },
        },
        registerCommand(`${serverId}.explorerLoadMore`, () => {
            explorerProvider.loadMoreSearchResults();
        }),
        registerCommand(`${serverId}.setExplorerCategory`, async (categoryArg?: ExplorerBrowseCategory) => {
            if (categoryArg && ['all', 'doctype', 'report', 'hook'].includes(categoryArg)) {
                explorerProvider.setBrowseCategory(categoryArg);
                return;
            }
            const current = explorerProvider.browseCategory;
            const pick = await vscode.window.showQuickPick<vscode.QuickPickItem & { value: ExplorerBrowseCategory }>(
                [
                    {
                        label: '$(list-tree) All',
                        description: current === 'all' ? 'Current' : 'Apps, modules, DocTypes, reports & hooks',
                        value: 'all',
                    },
                    {
                        label: '$(symbol-struct) DocTypes',
                        description: current === 'doctype' ? 'Current' : 'Filter tree to DocTypes only',
                        value: 'doctype',
                    },
                    {
                        label: '$(graph-line) Reports',
                        description: current === 'report' ? 'Current' : 'Filter tree to Reports only',
                        value: 'report',
                    },
                    {
                        label: '$(plug) Hooks',
                        description: current === 'hook' ? 'Current' : 'Browse hooks.py registrations & traced hooks',
                        value: 'hook',
                    },
                ],
                {
                    title: 'Frappe Explorer: Switch Category',
                    placeHolder: 'Select what to display in Frappe Explorer',
                },
            );
            if (!pick) {
                return;
            }
            explorerProvider.setBrowseCategory(pick.value);
        }),
        registerCommand(`${serverId}.clearExplorerFilter`, () => {
            explorerProvider.clearFilters();
        }),
        registerCommand(`${serverId}.debugFrappe`, async () => {
            if (!vscode.workspace.isTrusted) {
                void vscode.window.showWarningMessage(
                    'Workspace is untrusted; probing interpreters or launching debugpy is disabled.',
                );
                return;
            }
            const benchRoot = getActiveBenchRoot?.() ?? '';
            const site = getActiveSite?.() ?? '';
            const pythonPath = getActiveInterpreterPath?.() ?? '';
            if (!benchRoot || !site || !pythonPath) {
                void vscode.window.showWarningMessage(
                    'Active Frappe Bench, selected site, and Python interpreter are required for debugpy.',
                );
                return;
            }
            const targetPick = await vscode.window.showQuickPick(
                [
                    { label: 'Web Server (Launch · Stop)', targetKind: 'web' as DebugTargetKind, attach: false },
                    {
                        label: 'Background Worker (Launch · Stop)',
                        targetKind: 'worker' as DebugTargetKind,
                        attach: false,
                    },
                    {
                        label: 'Bench Test Module (Launch · Stop)',
                        targetKind: 'test' as DebugTargetKind,
                        attach: false,
                    },
                    { label: 'Bench Patch (Launch · Stop)', targetKind: 'patch' as DebugTargetKind, attach: false },
                    {
                        label: 'Attach External debugpy (Detach only)',
                        targetKind: 'web' as DebugTargetKind,
                        attach: true,
                    },
                ],
                { title: 'Frappe: One-Click debugpy Target (F064)' },
            );
            if (!targetPick) {
                return;
            }

            let patchModule: string | undefined;
            let moduleDotted: string | undefined;
            if (targetPick.targetKind === 'patch' && !targetPick.attach) {
                patchModule = await vscode.window.showInputBox({
                    title: 'Frappe Patch Dotted Module Path',
                    prompt: 'e.g. my_app.patches.v1_0.fix_totals',
                });
                if (!patchModule?.trim()) {
                    return;
                }
            } else if (targetPick.targetKind === 'test' && !targetPick.attach) {
                moduleDotted = await vscode.window.showInputBox({
                    title: 'Frappe Test Module Dotted Path (optional)',
                    prompt: 'e.g. my_app.selling.doctype.sales_invoice.test_sales_invoice',
                });
                if (moduleDotted === undefined) {
                    return;
                }
            }

            const built = buildDebugpyConfig({
                targetKind: targetPick.targetKind,
                benchRoot,
                site,
                pythonPath,
                patchModule: patchModule?.trim(),
                moduleDotted: moduleDotted?.trim() || undefined,
                attachExternal: targetPick.attach,
            });
            if (!built.ok || !built.config) {
                void vscode.window.showWarningMessage(built.error ?? 'Failed to build debugpy configuration.');
                return;
            }

            const modePick = await vscode.window.showQuickPick(
                [
                    {
                        label: `Start Temporary Debug Session (${built.config.stopMode === 'detach' ? 'Detach on end' : 'Stop owned process'})`,
                        action: 'start',
                    },
                    {
                        label: 'Save Additively to .vscode/launch.json (Preview & Confirm)',
                        action: 'save',
                    },
                ],
                { title: `Frappe debugpy: ${built.config.name}` },
            );
            if (!modePick) {
                return;
            }

            if (modePick.action === 'start') {
                if (!vscode.workspace.isTrusted) {
                    void vscode.window.showWarningMessage(
                        'Workspace is untrusted; probing interpreters or launching debugpy is disabled.',
                    );
                    return;
                }
                if (built.config.request === 'launch') {
                    const debugReady = await checkDebugpyLaunchReady(
                        built.config.python ?? '',
                        hasInstalledDebugpyAdapter(vscode.extensions.all),
                    );
                    if (!debugReady.ready) {
                        const action = debugReady.missingExtensionId ? 'Install Python Debugger' : undefined;
                        const choice = await vscode.window.showWarningMessage(
                            debugReady.error ?? 'Python Debugger (ms-python.debugpy) is required to debug Frappe.',
                            ...(action ? [action] : []),
                        );
                        if (choice === action && debugReady.missingExtensionId) {
                            await vscode.commands.executeCommand(
                                'workbench.extensions.search',
                                debugReady.missingExtensionId,
                            );
                        }
                        return;
                    }
                } else if (built.config.connect?.port) {
                    const portState = await checkTcpPortAvailable(built.config.connect.port, built.config.connect.host);
                    if (portState.available) {
                        void vscode.window.showWarningMessage(
                            `No debugpy listener detected on ${built.config.connect.host}:${built.config.connect.port}. Start the remote debugpy server first.`,
                        );
                        return;
                    }
                }
                const { stopMode: _stopMode, ...launchCfg } = built.config;
                void _stopMode;
                await vscode.debug.startDebugging(vscode.workspace.workspaceFolders?.[0], launchCfg);
                return;
            }

            const wsFolder = vscode.workspace.workspaceFolders?.[0];
            if (!wsFolder) {
                void vscode.window.showWarningMessage('Open a workspace folder before saving .vscode/launch.json.');
                return;
            }
            const launchPath = path.resolve(wsFolder.uri.fsPath, '.vscode', 'launch.json');
            const launchParentCheck = isAuthorizedWorkspacePath(wsFolder.uri.fsPath, authRoots());
            if (!launchParentCheck.ok) {
                void vscode.window.showWarningMessage(
                    launchParentCheck.reason ?? 'Refusing to write .vscode/launch.json outside authorized workspace.',
                );
                return;
            }
            const fileExists = fs.existsSync(launchPath);
            if (fileExists) {
                const launchFileCheck = isAuthorizedWorkspacePath(launchPath, authRoots());
                if (!launchFileCheck.ok) {
                    void vscode.window.showWarningMessage(
                        launchFileCheck.reason ??
                            'Refusing to overwrite symlinked .vscode/launch.json outside workspace.',
                    );
                    return;
                }
            }
            const existing = fileExists ? fs.readFileSync(launchPath, 'utf8') : undefined;
            const merged = mergeLaunchConfigAdditively(existing, built.config);
            if (!merged.ok || !merged.updatedText) {
                void vscode.window.showWarningMessage(merged.error ?? 'Could not merge .vscode/launch.json.');
                return;
            }
            const edit = new vscode.WorkspaceEdit();
            const uri = vscode.Uri.file(launchPath);
            const meta = {
                label: `Add "${built.config.name}" to .vscode/launch.json`,
                needsConfirmation: true,
            };
            if (!fileExists) {
                edit.createFile(uri, { ignoreIfExists: true }, meta);
                edit.insert(uri, new vscode.Position(0, 0), merged.updatedText, meta);
            } else {
                const doc = await vscode.workspace.openTextDocument(uri);
                const fullRange = new vscode.Range(
                    new vscode.Position(0, 0),
                    doc.lineAt(Math.max(0, doc.lineCount - 1)).range.end,
                );
                edit.replace(uri, fullRange, merged.updatedText, meta);
            }
            await vscode.workspace.applyEdit(edit);
        }),
        registerCommand(`${serverId}.searchExplorer`, async () => {
            const query = await vscode.window.showInputBox({
                title: 'Frappe Explorer: Filter / Search (SQLite FTS5)',
                prompt: 'Enter search query (leave empty to clear filter)',
                value: explorerProvider.searchQuery,
            });
            if (query === undefined) {
                return;
            }
            if (!query.trim()) {
                explorerProvider.setSearchFilter('', 'all');
                return;
            }
            const catPick = await vscode.window.showQuickPick(
                [
                    { label: 'All Categories', value: 'all' as ExplorerSearchCategory },
                    { label: 'DocTypes', value: 'doctype' as ExplorerSearchCategory },
                    { label: 'Fields', value: 'field' as ExplorerSearchCategory },
                    { label: 'Reports', value: 'report' as ExplorerSearchCategory },
                    { label: 'Whitelisted Endpoints', value: 'endpoint' as ExplorerSearchCategory },
                    { label: 'Hooks', value: 'hook' as ExplorerSearchCategory },
                    { label: 'Python Symbols', value: 'symbol' as ExplorerSearchCategory },
                    { label: 'Bench Commands', value: 'command' as ExplorerSearchCategory },
                ],
                { title: 'Frappe Explorer: Search Category', placeHolder: 'Select category filter' },
            );
            if (!catPick) {
                return;
            }
            explorerProvider.setSearchFilter(query, catPick.value);
        }),
        registerCommand(`${serverId}.openDocTypeInspector`, async (doctypeArg?: string | Partial<ExplorerTreeNode>) => {
            const client = getClient?.();
            if (!client?.isRunning()) {
                void vscode.window.showInformationMessage('Frappe language server is not ready yet.');
                return;
            }
            const doctype =
                extractDocTypeArg(doctypeArg) ||
                (await vscode.window.showInputBox({
                    title: 'Frappe: Open DocType Inspector',
                    prompt: 'Enter DocType name (e.g. Sales Invoice)',
                }));
            if (!doctype) {
                return;
            }
            if (!client.isRunning()) {
                void vscode.window.showWarningMessage(
                    'Frappe language server stopped before loading DocType Inspector.',
                );
                return;
            }
            let payload: DocTypeInspectorPayload | null;
            try {
                payload = (await client.sendRequest('frappe/doctypeInspector', {
                    doctype,
                })) as DocTypeInspectorPayload | null;
            } catch (err) {
                void vscode.window.showErrorMessage(
                    `Failed to load DocType Inspector: ${err instanceof Error ? err.message : String(err)}`,
                );
                return;
            }
            if (!payload) {
                void vscode.window.showWarningMessage(`DocType "${doctype}" not found in workspace index.`);
                return;
            }
            const viewId = `frappe.doctypeInspector:${payload.doctype}`;
            const postInspectorProjection = (entry: {
                session: WebviewSession;
                latestPayload: DocTypeInspectorPayload;
            }) => {
                const gen = entry.session.nextGeneration();
                const tokenized = tokenizeInspectorPayload(entry.latestPayload, (filePath, line) =>
                    entry.session.registerNavigationToken({ filePath, line }),
                );
                entry.session.postProjection(gen, { type: 'projection', generation: gen, payload: tokenized });
            };

            // Single-instance reuse per DocType (dispose stale or reveal existing without HTML flash)
            const existing = openInspectors.get(viewId);
            if (existing && !existing.session.isDisposed) {
                existing.latestPayload = payload;
                if (existing.ready) {
                    postInspectorProjection(existing);
                }
                existing.panel.reveal(vscode.ViewColumn.Beside);
                return;
            }
            if (existing) {
                existing.panel.dispose();
                openInspectors.delete(viewId);
            }

            const webviewDistDir = vscode.Uri.joinPath(extensionUri, 'dist', 'webview');
            const panel = vscode.window.createWebviewPanel(
                'frappe.doctypeInspector',
                `DocType: ${payload.doctype}`,
                vscode.ViewColumn.Beside,
                createWebviewPanelOptions<vscode.Uri>([webviewDistDir]),
            );
            const session = new WebviewSession({
                viewId,
                allowedMessageTypes: INSPECTOR_ALLOWED_MESSAGES,
                postMessage: (msg) => panel.webview.postMessage(msg),
            });
            try {
                webviewRegistry.register(session);
            } catch (err) {
                panel.dispose();
                session.dispose();
                void vscode.window.showWarningMessage(err instanceof Error ? err.message : String(err));
                return;
            }

            const entry = { panel, session, latestPayload: payload, ready: false };
            openInspectors.set(viewId, entry);
            const { security, assets } = resolveReactWebviewAssets(
                panel.webview,
                extensionUri,
                WebviewKind.DocTypeInspector,
            );
            panel.webview.html = renderDocTypeInspectorHtml(payload, panel.webview.cspSource, InspectorTab.Fields, {
                security,
                assets,
            });

            session.registerDisposable(
                panel.onDidChangeViewState((ev) => {
                    session.handleVisibilityChange(ev.webviewPanel.visible);
                    if (ev.webviewPanel.visible && entry.ready) {
                        postInspectorProjection(entry);
                    }
                }),
            );
            session.registerDisposable(
                panel.webview.onDidReceiveMessage(async (raw: unknown) => {
                    try {
                        await session.handleBoundedMessage(raw, async (validated) => {
                            if (validated.type === 'ready') {
                                entry.ready = true;
                                postInspectorProjection(entry);
                                return;
                            }
                            const data = (
                                typeof validated.payload === 'object' && validated.payload !== null
                                    ? validated.payload
                                    : {}
                            ) as Record<string, unknown>;
                            const currentDocType = entry.latestPayload.doctype;
                            switch (validated.type) {
                                case 'compareSiteMetadata': {
                                    const dt = typeof data.doctype === 'string' ? data.doctype : currentDocType;
                                    await vscode.commands.executeCommand(`${serverId}.compareSiteMetadata`, dt);
                                    break;
                                }
                                case 'showDocTypeGraph': {
                                    const dt = typeof data.doctype === 'string' ? data.doctype : currentDocType;
                                    await graphPanel.show(dt);
                                    break;
                                }
                                case 'openDocTypeInspector': {
                                    const dt = typeof data.doctype === 'string' ? data.doctype.trim() : '';
                                    if (dt) {
                                        await vscode.commands.executeCommand(`${serverId}.openDocTypeInspector`, dt);
                                    }
                                    break;
                                }
                                case 'openInDesk': {
                                    const dt = typeof data.doctype === 'string' ? data.doctype : currentDocType;
                                    await vscode.commands.executeCommand(`${serverId}.openInDesk`, dt);
                                    break;
                                }
                                case 'revealTests':
                                    await vscode.commands.executeCommand('workbench.view.testing.focus');
                                    break;
                                case 'openFile': {
                                    const resolvedTarget =
                                        typeof data.token === 'string'
                                            ? session.resolveNavigationToken(data.token)
                                            : undefined;
                                    if (!resolvedTarget?.filePath) {
                                        return;
                                    }
                                    const check = isAuthorizedWorkspacePath(resolvedTarget.filePath, authRoots());
                                    if (!check.ok || !check.canonicalPath) {
                                        void vscode.window.showWarningMessage(
                                            check.reason ?? 'Refusing to open file outside authorized workspace.',
                                        );
                                        return;
                                    }
                                    const doc = await vscode.workspace.openTextDocument(
                                        vscode.Uri.file(check.canonicalPath),
                                    );
                                    const lineIdx = Math.max(0, (resolvedTarget.line ?? 1) - 1);
                                    const selection = new vscode.Range(lineIdx, 0, lineIdx, 0);
                                    await vscode.window.showTextDocument(doc, { preview: true, selection });
                                    break;
                                }
                            }
                        });
                    } catch (err) {
                        void vscode.window.showWarningMessage(
                            `DocType Inspector action failed: ${err instanceof Error ? err.message : String(err)}`,
                        );
                    }
                }),
            );
            panel.onDidDispose(() => {
                openInspectors.delete(viewId);
                webviewRegistry.unregister(viewId);
                session.dispose();
            });
        }),
        registerCommand(`${serverId}.openReportDetail`, async (pathArg?: string | Partial<ExplorerTreeNode>) => {
            const client = getClient?.();
            if (!client?.isRunning()) {
                void vscode.window.showInformationMessage('Frappe language server is not ready yet.');
                return;
            }
            const rawPath =
                typeof pathArg === 'string' ? pathArg.trim() : (pathArg?.jsonPath ?? pathArg?.dirPath ?? '').trim();
            if (!rawPath) {
                void vscode.window.showInformationMessage('Select a Frappe Report in Explorer to inspect its source.');
                return;
            }
            let jsonPath = rawPath;
            if (!jsonPath.endsWith('.json') && fs.existsSync(jsonPath) && fs.statSync(jsonPath).isDirectory()) {
                const slug = path.basename(jsonPath);
                jsonPath = path.join(jsonPath, `${slug}.json`);
            }
            const reportPathCheck = isAuthorizedWorkspacePath(jsonPath, authRoots());
            if (!reportPathCheck.ok || !reportPathCheck.canonicalPath) {
                void vscode.window.showWarningMessage(
                    reportPathCheck.reason ?? 'Refusing to inspect report outside authorized workspace.',
                );
                return;
            }
            let detail: {
                name?: string;
                report_type?: string;
                ref_doctype?: string;
                module?: string;
                json_path?: string;
                py_path?: string | null;
                js_path?: string | null;
                sql_path?: string | null;
                filters?: Array<{ fieldname?: string; label?: string; fieldtype?: string; options?: string }>;
            } | null;
            try {
                detail = (await client.sendRequest('frappe/reportDetail', {
                    jsonPath: reportPathCheck.canonicalPath,
                })) as typeof detail;
            } catch (err) {
                void vscode.window.showErrorMessage(
                    `Failed to inspect report source: ${err instanceof Error ? err.message : String(err)}`,
                );
                return;
            }
            if (!detail) {
                void vscode.window.showWarningMessage(
                    'Unable to inspect report source (outside authorized workspace or invalid JSON).',
                );
                return;
            }
            const roots = authRoots();
            const hasPy = Boolean(detail.py_path && fs.existsSync(detail.py_path));
            const hasSql = Boolean(detail.sql_path && fs.existsSync(detail.sql_path));
            const hasJs = Boolean(detail.js_path && fs.existsSync(detail.js_path));
            const hasJson = Boolean(detail.json_path && fs.existsSync(detail.json_path));
            const reportType = detail.report_type ?? 'Report';
            const missingBackend =
                (reportType === 'Script Report' && !hasPy) || (reportType === 'Query Report' && !hasSql);
            const resolvedOrigin = resolveSiteOrigin(getActiveBenchRoot?.(), getActiveSite?.());
            const deskUrl = detail.name
                ? `${resolvedOrigin.replace(/\/+$/, '')}/app/query-report/${encodeURIComponent(detail.name)}`
                : undefined;

            const candidates: Array<{ label: string; description: string; filePath?: string; action?: string }> = [];
            if (hasPy && detail.py_path) {
                candidates.push({
                    label: '$(file-code) Python Script (.py)',
                    description: path.basename(detail.py_path),
                    filePath: detail.py_path,
                });
            }
            if (hasSql && detail.sql_path) {
                candidates.push({
                    label: '$(database) SQL Query (.sql - read-only source)',
                    description: path.basename(detail.sql_path),
                    filePath: detail.sql_path,
                });
            }
            if (hasJs && detail.js_path) {
                candidates.push({
                    label: '$(code) Client Filters (.js)',
                    description: path.basename(detail.js_path),
                    filePath: detail.js_path,
                });
            }
            if (hasJson && detail.json_path) {
                candidates.push({
                    label: '$(json) Report Metadata (.json)',
                    description: path.basename(detail.json_path),
                    filePath: detail.json_path,
                });
            }
            candidates.push({
                label: '$(markdown) View Report Summary & Filter Table',
                description: `${(detail.filters ?? []).length} filter(s)${missingBackend ? ' · partial (missing backend)' : ''}`,
                action: 'summary',
            });
            if (deskUrl) {
                candidates.push({
                    label: '$(globe) Open Report in Desk',
                    description: deskUrl,
                    action: 'desk',
                });
            }

            const filterCount = Array.isArray(detail.filters) ? detail.filters.length : 0;
            const partialNote = missingBackend ? ' · PARTIAL: missing backend source' : '';
            const picked = await vscode.window.showQuickPick(candidates, {
                title: `${detail.name ?? 'Report'} (${reportType} · ${detail.ref_doctype ?? ''} · ${filterCount} filters${partialNote})`,
                placeHolder: 'Open report source file, summary table, or Desk link (SQL is never executed)',
            });
            if (!picked) {
                return;
            }
            if (picked.action === 'desk' && deskUrl) {
                await vscode.env.openExternal(vscode.Uri.parse(deskUrl));
                return;
            }
            if (picked.action === 'summary') {
                const filters = detail.filters ?? [];
                const filterTable =
                    filters.length > 0
                        ? [
                              '| Fieldname | Label | Type | Options |',
                              '| --- | --- | --- | --- |',
                              ...filters.map(
                                  (f) =>
                                      `| \`${f.fieldname ?? ''}\` | ${f.label ?? ''} | \`${f.fieldtype ?? ''}\` | ${f.options ?? ''} |`,
                              ),
                          ]
                        : ['_No static client filters parsed._'];
                const md = [
                    `# Report: ${detail.name ?? 'Report'}`,
                    '',
                    `- **Type:** ${reportType}`,
                    `- **Module:** ${detail.module ?? 'Unknown'}`,
                    `- **Ref DocType:** ${detail.ref_doctype ?? '-'}`,
                    `- **Coverage:** ${missingBackend ? 'Partial (expected backend source file missing)' : 'Complete (read-only static inspection)'}`,
                    ...(deskUrl ? [`- **Desk:** ${deskUrl}`] : []),
                    '',
                    '## Filters',
                    ...filterTable,
                    '',
                ].join('\n');
                const doc = await vscode.workspace.openTextDocument({ content: md, language: 'markdown' });
                await vscode.window.showTextDocument(doc, { preview: true, viewColumn: vscode.ViewColumn.Beside });
                return;
            }
            if (picked.filePath) {
                const check = isAuthorizedWorkspacePath(picked.filePath, roots);
                if (!check.ok || !check.canonicalPath) {
                    void vscode.window.showWarningMessage(
                        check.reason ?? 'Refusing to open report file outside authorized workspace.',
                    );
                    return;
                }
                const doc = await vscode.workspace.openTextDocument(vscode.Uri.file(check.canonicalPath));
                await vscode.window.showTextDocument(doc, { preview: true });
            }
        }),
        registerCommand(
            `${serverId}.benchExecuteCallable`,
            async (callableArg?: unknown, _filePath?: string, _lineNo?: number, paramsArg?: unknown) => {
                const extracted =
                    typeof callableArg === 'string'
                        ? callableArg.trim()
                        : callableArg &&
                            typeof callableArg === 'object' &&
                            'targetCallable' in callableArg &&
                            typeof (callableArg as { targetCallable?: unknown }).targetCallable === 'string'
                          ? (callableArg as { targetCallable: string }).targetCallable.trim()
                          : '';
                const callable =
                    extracted ||
                    (await vscode.window.showInputBox({
                        title: 'Frappe: bench execute callable',
                        prompt: 'Dotted Python callable (e.g. my_app.api.ping)',
                    }));
                if (!callable) {
                    return;
                }
                if (!SAFE_CALLABLE_RE.test(callable)) {
                    void vscode.window.showWarningMessage(`Invalid dotted Python callable: "${callable}".`);
                    return;
                }
                const benchRoot = getActiveBenchRoot?.();
                const site = getActiveSite?.();
                if (!benchRoot || !site) {
                    void vscode.window.showWarningMessage(
                        'An active Frappe Bench and selected site are required for bench execute.',
                    );
                    return;
                }
                await runBenchExecuteWithDialog({
                    callable,
                    benchRoot,
                    site,
                    paramsArg,
                    gateway,
                    outputChannel,
                });
            },
        ),
        registerCommand(`${serverId}.runBenchCommand`, async (specArg?: unknown) => {
            const benchRoot = getActiveBenchRoot?.();
            if (!benchRoot) {
                void vscode.window.showWarningMessage(
                    'An active Frappe Bench is required to run custom bench commands.',
                );
                return;
            }
            const resolvedSpec =
                specArg &&
                typeof specArg === 'object' &&
                'commandSpec' in specArg &&
                (specArg as { commandSpec?: unknown }).commandSpec
                    ? (specArg as { commandSpec?: unknown }).commandSpec
                    : specArg;
            const resolvedCommandId =
                specArg &&
                typeof specArg === 'object' &&
                'commandId' in specArg &&
                typeof (specArg as { commandId?: unknown }).commandId === 'string'
                    ? (specArg as { commandId: string }).commandId
                    : undefined;
            await runBenchCustomCommandWithDialog({
                rawSpec: resolvedSpec,
                commandId: resolvedCommandId,
                benchRoot,
                site: getActiveSite?.(),
                gateway,
                outputChannel,
            });
        }),
        registerCommand(`${serverId}.openInDesk`, async (doctypeArg?: string | Partial<ExplorerTreeNode>) => {
            const doctype =
                extractDocTypeArg(doctypeArg) ||
                (await vscode.window.showInputBox({
                    title: 'Frappe: Open in Desk',
                    prompt: 'DocType name (e.g. Sales Invoice)',
                }));
            if (!doctype) {
                return;
            }
            let issingle = typeof doctypeArg === 'object' ? doctypeArg?.issingle : undefined;
            let istable = typeof doctypeArg === 'object' ? doctypeArg?.istable : undefined;
            const client = getClient?.();
            if ((issingle === undefined || istable === undefined) && client) {
                try {
                    const info = (await client.sendRequest('frappe/doctypeInspector', {
                        doctype,
                    })) as DocTypeInspectorPayload | null;
                    if (info) {
                        issingle = Boolean(info.issingle);
                        istable = Boolean(info.istable);
                    }
                } catch {
                    // Continue with best-effort metadata if inspector call fails.
                }
            }
            const routeKind = (await vscode.window.showQuickPick(['list', 'form', 'customize', 'permissions'], {
                title: 'Select Desk Route',
            })) as DeskRouteKind | undefined;
            if (!routeKind) {
                return;
            }
            let recordId: string | undefined;
            if (routeKind === 'form' && !issingle && !istable) {
                recordId = await vscode.window.showInputBox({
                    title: `Open ${doctype} Form in Desk`,
                    prompt: 'Optional record name/ID (leave blank to open the DocType route)',
                });
                if (recordId === undefined) {
                    return;
                }
            }
            const resolvedOrigin = resolveSiteOrigin(getActiveBenchRoot?.(), getActiveSite?.());
            const origin =
                (await vscode.window.showInputBox({
                    title: 'Active Site Origin',
                    value: resolvedOrigin,
                    prompt: 'Must match the active site origin or localhost / *.local',
                })) ?? '';
            if (!origin.trim()) {
                return;
            }
            if (!isApprovedDeskOrigin(origin.trim(), resolvedOrigin)) {
                void vscode.window.showWarningMessage(
                    `Refusing to open untrusted external Desk origin "${origin.trim()}". Configure host_name in site_config.json or use the active site origin.`,
                );
                return;
            }
            const built = buildDeskUrl({
                origin: origin.trim(),
                doctype,
                routeKind,
                recordId: recordId?.trim() || undefined,
                issingle,
                istable,
            });
            if (!built.ok || !built.url) {
                void vscode.window.showWarningMessage(built.reason ?? 'Unable to build Desk URL.');
                return;
            }
            await vscode.env.openExternal(vscode.Uri.parse(built.url));
        }),
        registerCommand(`${serverId}.showDocTypeGraph`, async (doctypeArg?: string | Partial<ExplorerTreeNode>) => {
            const explicit = extractDocTypeArg(doctypeArg);
            if (explicit) {
                await graphPanel.show(explicit);
                return;
            }
            const dtRows = await loadAllPaginatedItems((req) => treeViewHelper.getPaginatedData(req), {
                dataType: 'children',
            });
            if (dtRows.length === 0) {
                void vscode.window.showInformationMessage('Frappe apps are not loaded yet.');
                return;
            }
            const activeFile = vscode.window.activeTextEditor?.document.fileName;
            if (activeFile) {
                const activeDir = path.resolve(path.dirname(activeFile));
                for (const row of dtRows) {
                    const dirPath = typeof row.dirPath === 'string' ? row.dirPath : '';
                    const dtName = typeof row.name === 'string' ? row.name : '';
                    if (dirPath && dtName && path.resolve(dirPath) === activeDir) {
                        await graphPanel.show(dtName);
                        return;
                    }
                }
            }
            const dtNames: Array<{ label: string; description: string }> = dtRows
                .filter((row) => typeof row.name === 'string' && row.name.length > 0)
                .map((row) => ({
                    label: String(row.name),
                    description: `${String(row.app ?? '')} · ${String(row.module ?? '')}`,
                }));
            dtNames.sort((a, b) => a.label.localeCompare(b.label));
            const picked = await vscode.window.showQuickPick(dtNames, {
                placeHolder: 'Select DocType to inspect relationship graph',
            });
            if (picked) {
                await graphPanel.show(picked.label);
            }
        }),
    ];
}

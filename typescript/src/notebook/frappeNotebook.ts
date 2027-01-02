import * as cp from 'node:child_process';
import * as fs from 'node:fs';
import * as path from 'node:path';
import * as vscode from 'vscode';
import { EffectGateway, MAX_OUTPUT_RING_BYTES, RedactedOutputRing, redactSecrets } from '../commands/effects';
import { ApprovalInputKind, openApprovalDialog } from '../common/approvalPrompt';
import {
    buildNotebookCellStatusBarModel,
    buildStructuredNotebookOutputs,
    deserializeFrappeNotebook,
    executeNotebookCellWithConfirmation,
    formatNotebookAsIpynb,
    formatNotebookAsPython,
    NOTEBOOK_TABLE_MIME,
    FrappeNotebookCell,
    ISOLATED_CELL_HARNESS,
    MAX_NOTEBOOK_MARKDOWN_ROWS,
    NotebookCellConfirmationContext,
    NotebookOutputKind,
    NotebookSessionApprovalKey,
    NotebookSessionApprovalStore,
    parseIsolatedCellOutput,
    serializeFrappeNotebook,
    StructuredNotebookOutput,
} from './frappeNotebookCore';
import { tableToJsonRecords, tableToMarkdown } from './tablePayload';

export const FRAPPE_NOTEBOOK_TYPE = 'frappe-vscode.notebook';
export const FRAPPE_NOTEBOOK_CONTROLLER_ID = 'frappe-vscode.notebook.controller';
const STREAM_FLUSH_INTERVAL_MS = 100;
const MAX_PENDING_STDOUT_LINE_CHARS = 2 * 1024 * 1024;

/**
 * Native VS Code NotebookSerializer for `.frappenb` files (F066).
 * Persists only cell id, language, and source - never outputs or credentials.
 */
export class FrappeNotebookSerializer implements vscode.NotebookSerializer {
    public deserializeNotebook(content: Uint8Array): vscode.NotebookData {
        const text = new TextDecoder().decode(content);
        const doc = deserializeFrappeNotebook(text);
        const cells = doc.cells.map((c) => {
            const kind = c.language === 'markdown' ? vscode.NotebookCellKind.Markup : vscode.NotebookCellKind.Code;
            const cell = new vscode.NotebookCellData(kind, c.source, c.language);
            cell.metadata = { id: c.id };
            return cell;
        });
        return new vscode.NotebookData(cells);
    }

    public serializeNotebook(data: vscode.NotebookData): Uint8Array {
        const cells: FrappeNotebookCell[] = data.cells.map((c, idx) => ({
            id: typeof c.metadata?.id === 'string' ? c.metadata.id : `cell-${idx + 1}`,
            language: c.kind === vscode.NotebookCellKind.Markup ? 'markdown' : 'python',
            source: c.value,
        }));
        return new TextEncoder().encode(serializeFrappeNotebook(cells));
    }
}

export interface FrappeNotebookControllerDeps {
    getActiveBenchRoot: () => string | undefined;
    getActiveSite: () => string | undefined;
    getActiveInterpreterPath: () => string | undefined;
    gateway?: EffectGateway;
    onContextChanged?: () => void;
}

export function resolveBenchPython(benchRoot: string, configuredInterpreter?: string): string | undefined {
    if (!benchRoot) {
        return undefined;
    }
    const envDir = path.resolve(benchRoot, 'env');
    let realEnvDir: string;
    try {
        realEnvDir = fs.realpathSync(envDir);
    } catch {
        return undefined;
    }
    const isInsideBenchEnv = (candidate: string): string | undefined => {
        if (!candidate || !fs.existsSync(candidate)) {
            return undefined;
        }
        try {
            const realCandidate = fs.realpathSync(candidate);
            const rel = path.relative(realEnvDir, realCandidate);
            if (rel && !rel.startsWith('..') && !path.isAbsolute(rel)) {
                return realCandidate;
            }
            // Symlinked venv interpreter (e.g. bench/env/bin/python -> /usr/bin/python3):
            // verify the symlink path itself lives directly inside <bench>/env/.
            const resolvedCand = path.resolve(candidate);
            const relLink = path.relative(envDir, resolvedCand);
            if (relLink && !relLink.startsWith('..') && !path.isAbsolute(relLink)) {
                return resolvedCand;
            }
        } catch {
            return undefined;
        }
        return undefined;
    };

    const candidates = [
        path.join(envDir, 'bin', 'python'),
        path.join(envDir, 'Scripts', 'python.exe'),
        ...(configuredInterpreter ? [configuredInterpreter] : []),
    ];
    for (const candidate of candidates) {
        const verified = isInsideBenchEnv(candidate);
        if (verified) {
            return verified;
        }
    }
    return undefined;
}

function runIsolatedBenchCell(
    pythonExe: string,
    benchRoot: string,
    site: string,
    source: string,
    signal: AbortSignal,
    onStdoutStream: (chunk: string) => void,
    onStderrStream: (chunk: string) => void,
): Promise<{ exitCode: number | null; output: string }> {
    const sitesDir = path.join(benchRoot, 'sites');
    const cwd = fs.existsSync(sitesDir) ? sitesDir : benchRoot;

    return new Promise((resolve) => {
        const child = cp.spawn(pythonExe, ['-c', ISOLATED_CELL_HARNESS, site], {
            cwd,
            shell: false,
            stdio: ['pipe', 'pipe', 'pipe'],
        });

        let spawned = true;
        let lineBytes = 0;

        child.stdout?.on('data', (chunk: Buffer | string) => {
            const text = typeof chunk === 'string' ? chunk : chunk.toString('utf8');
            // Guard against unbounded single-line stdout without breaking normal JSON envelopes.
            const lastNl = text.lastIndexOf('\n');
            if (lastNl >= 0) {
                lineBytes = text.length - lastNl - 1;
                onStdoutStream(text);
                return;
            }
            lineBytes += text.length;
            if (lineBytes <= MAX_PENDING_STDOUT_LINE_CHARS) {
                onStdoutStream(text);
            }
        });

        child.stderr?.on('data', (chunk: Buffer | string) => {
            const text = typeof chunk === 'string' ? chunk : chunk.toString('utf8');
            onStderrStream(text);
        });

        let killTimer: NodeJS.Timeout | undefined;
        const clearKillTimer = () => {
            if (killTimer) {
                clearTimeout(killTimer);
                killTimer = undefined;
            }
        };
        const onAbort = () => {
            try {
                child.kill('SIGTERM');
            } catch {
                // Ignore already exited child.
            }
            killTimer = setTimeout(() => {
                try {
                    if (child.exitCode === null && child.signalCode === null) {
                        child.kill('SIGKILL');
                    }
                } catch {
                    // Ignore already exited child.
                }
            }, 3000);
        };
        if (signal.aborted) {
            onAbort();
        } else {
            signal.addEventListener('abort', onAbort, { once: true });
        }

        child.on('error', (err) => {
            spawned = false;
            clearKillTimer();
            signal.removeEventListener('abort', onAbort);
            onStderrStream(err.message);
            resolve({ exitCode: null, output: '' });
        });

        child.on('close', (code) => {
            if (!spawned) {
                return;
            }
            clearKillTimer();
            signal.removeEventListener('abort', onAbort);
            resolve({ exitCode: code, output: '' });
        });

        child.stdin?.on('error', () => {
            // Ignore EPIPE when child exits or is killed before consuming full stdin.
        });
        child.stdin?.end(source, 'utf8');
    });
}

function toNotebookOutputs(descriptors: readonly StructuredNotebookOutput[]): vscode.NotebookCellOutput[] {
    return descriptors.map((desc) => {
        switch (desc.kind) {
            case NotebookOutputKind.Stdout:
                return new vscode.NotebookCellOutput([vscode.NotebookCellOutputItem.stdout(desc.text)]);
            case NotebookOutputKind.Stderr:
                return new vscode.NotebookCellOutput([vscode.NotebookCellOutputItem.stderr(desc.text)]);
            case NotebookOutputKind.Table:
                // Interactive table/chart renderer first, Markdown & JSON tree kept as Change Presentation options.
                return new vscode.NotebookCellOutput([
                    vscode.NotebookCellOutputItem.json(desc.table, NOTEBOOK_TABLE_MIME),
                    vscode.NotebookCellOutputItem.text(desc.markdown, 'text/markdown'),
                    vscode.NotebookCellOutputItem.json(desc.json),
                ]);
            case NotebookOutputKind.Error: {
                const errObj = new Error(desc.message);
                errObj.name = desc.name;
                errObj.stack = desc.stack || `${desc.name}: ${desc.message}`;
                return new vscode.NotebookCellOutput([vscode.NotebookCellOutputItem.error(errObj)]);
            }
        }
    });
}

function makeApprovalKey(
    notebook: vscode.NotebookDocument,
    benchRoot: string,
    site: string,
): NotebookSessionApprovalKey {
    return {
        notebookUri: notebook.uri.toString(),
        hostId: vscode.env.remoteName || 'local',
        benchRoot,
        site,
    };
}

/**
 * Cell status bar provider displaying active site (clickable to switch),
 * isolation/session-approval badge (clickable to revoke), and last-run duration.
 */
export class FrappeNotebookCellStatusBarProvider
    implements vscode.NotebookCellStatusBarItemProvider, vscode.Disposable
{
    private readonly emitter = new vscode.EventEmitter<void>();
    public readonly onDidChangeCellStatusBarItems: vscode.Event<void> = this.emitter.event;

    constructor(
        private readonly serverId: string,
        private readonly getActiveSite: () => string | undefined,
        private readonly getSessionRemainingMs: (notebook: vscode.NotebookDocument) => number,
        private readonly getCellDurationMs: (cell: vscode.NotebookCell) => number | undefined,
    ) {}

    public refresh(): void {
        this.emitter.fire();
    }

    public provideCellStatusBarItems(cell: vscode.NotebookCell): vscode.NotebookCellStatusBarItem[] {
        if (cell.kind !== vscode.NotebookCellKind.Code || cell.document.languageId !== 'python') {
            return [];
        }
        const descriptors = buildNotebookCellStatusBarModel(this.serverId, this.getActiveSite(), {
            sessionRemainingMs: this.getSessionRemainingMs(cell.notebook),
            lastDurationMs: this.getCellDurationMs(cell),
        });
        return descriptors.map((desc) => {
            const alignment =
                desc.alignment === 'left'
                    ? vscode.NotebookCellStatusBarAlignment.Left
                    : vscode.NotebookCellStatusBarAlignment.Right;
            const item = new vscode.NotebookCellStatusBarItem(desc.text, alignment);
            item.tooltip = desc.tooltip;
            if (desc.command) {
                item.command = desc.command;
            }
            return item;
        });
    }

    public dispose(): void {
        this.emitter.dispose();
    }
}

/**
 * Export the active `.frappenb` notebook as source-only `.ipynb` or `# %%` `.py`.
 * Never writes outputs, site bindings, or credentials.
 */
export async function exportActiveFrappeNotebook(targetNotebook?: vscode.NotebookDocument): Promise<void> {
    const notebook = targetNotebook ?? vscode.window.activeNotebookEditor?.notebook;
    if (!notebook || notebook.notebookType !== FRAPPE_NOTEBOOK_TYPE) {
        void vscode.window.showInformationMessage('Open a Frappe Site Notebook (.frappenb) to export.');
        return;
    }

    const choice = await vscode.window.showQuickPick(
        [
            {
                label: '$(notebook) Jupyter Notebook (.ipynb)',
                description: 'nbformat 4.5, source only (empty outputs, no site/secrets)',
                format: 'ipynb' as const,
            },
            {
                label: '$(file-code) Python Script (.py)',
                description: 'Jupytext # %% cells, source only (no site/secrets)',
                format: 'py' as const,
            },
        ],
        { placeHolder: 'Select source-only export format for this .frappenb notebook' },
    );
    if (!choice) {
        return;
    }

    const baseName = notebook.isUntitled
        ? 'frappe_notebook'
        : path.basename(notebook.uri.fsPath, path.extname(notebook.uri.fsPath));
    const defaultDir = notebook.isUntitled
        ? vscode.workspace.workspaceFolders?.[0]?.uri
        : vscode.Uri.file(path.dirname(notebook.uri.fsPath));
    const defaultName = `${baseName}.${choice.format}`;
    const defaultUri = defaultDir ? vscode.Uri.joinPath(defaultDir, defaultName) : undefined;

    const saveUri = await vscode.window.showSaveDialog({
        defaultUri,
        saveLabel: 'Export Source Only',
        filters: choice.format === 'ipynb' ? { 'Jupyter Notebook': ['ipynb'] } : { 'Python Script': ['py'] },
    });
    if (!saveUri) {
        return;
    }

    const cells: FrappeNotebookCell[] = notebook.getCells().map((cell, idx) => ({
        id: typeof cell.metadata?.id === 'string' ? cell.metadata.id : `cell-${idx + 1}`,
        language: cell.kind === vscode.NotebookCellKind.Markup ? 'markdown' : 'python',
        source: cell.document.getText(),
    }));
    const serialized = choice.format === 'ipynb' ? formatNotebookAsIpynb(cells) : formatNotebookAsPython(cells);
    await vscode.workspace.fs.writeFile(saveUri, new TextEncoder().encode(serialized));
    void vscode.window.showInformationMessage(
        `Exported source-only ${choice.format.toUpperCase()} to ${path.basename(saveUri.fsPath)}.`,
    );
}

/**
 * Native VS Code NotebookController for `.frappenb` files (F066).
 * Enforces Workspace Trust, Tier-2 themed confirmation (with optional 15-minute
 * notebook+site session approval), single-cell execution lock + EffectGateway bench
 * lease, verified bench venv Python, isolated fresh subprocess execution, live
 * stdout/stderr streaming, stream-safe secret redaction, inert table/chart/JSON
 * outputs, and zero automatic retry.
 */
export class FrappeNotebookController implements vscode.Disposable {
    private readonly controller: vscode.NotebookController;
    private readonly deps: FrappeNotebookControllerDeps;
    private readonly sessionApprovals = new NotebookSessionApprovalStore();
    private readonly cellDurationsMs = new Map<string, number>();
    private readonly closeSub: vscode.Disposable;
    private executionOrder = 0;
    private isExecutingCell = false;
    private lastBenchRoot: string | undefined;
    private lastSite: string | undefined;

    constructor(deps: FrappeNotebookControllerDeps) {
        this.deps = deps;
        this.lastBenchRoot = deps.getActiveBenchRoot();
        this.lastSite = deps.getActiveSite();
        this.controller = vscode.notebooks.createNotebookController(
            FRAPPE_NOTEBOOK_CONTROLLER_ID,
            FRAPPE_NOTEBOOK_TYPE,
            'Frappe Site Notebook (Isolated)',
        );
        this.controller.supportedLanguages = ['python'];
        this.controller.supportsExecutionOrder = true;
        this.updateContext();
        this.controller.executeHandler = (cells) => this.executeCells(cells);
        this.closeSub = vscode.workspace.onDidCloseNotebookDocument((doc) => {
            if (doc.notebookType !== FRAPPE_NOTEBOOK_TYPE) {
                return;
            }
            const uri = doc.uri.toString();
            this.sessionApprovals.revokeNotebook(uri);
            for (const key of Array.from(this.cellDurationsMs.keys())) {
                if (key.startsWith(`${uri}::`)) {
                    this.cellDurationsMs.delete(key);
                }
            }
        });
    }

    public getSessionRemainingMs(notebook: vscode.NotebookDocument): number {
        const benchRoot = this.deps.getActiveBenchRoot() ?? '';
        const site = this.deps.getActiveSite() ?? '';
        if (!benchRoot || !site || !vscode.workspace.isTrusted) {
            return 0;
        }
        return this.sessionApprovals.getRemainingMs(makeApprovalKey(notebook, benchRoot, site));
    }

    public getCellDurationMs(cell: vscode.NotebookCell): number | undefined {
        return this.cellDurationsMs.get(this.durationKey(cell));
    }

    public revokeSession(notebook?: vscode.NotebookDocument): void {
        if (notebook) {
            this.sessionApprovals.revokeNotebook(notebook.uri.toString());
        } else {
            this.sessionApprovals.revokeAll();
        }
        this.deps.onContextChanged?.();
    }

    public updateContext(): void {
        const benchRoot = this.deps.getActiveBenchRoot();
        const site = this.deps.getActiveSite();
        if (benchRoot !== this.lastBenchRoot || site !== this.lastSite) {
            this.sessionApprovals.revokeAll();
            this.lastBenchRoot = benchRoot;
            this.lastSite = site;
        }
        this.controller.description = site
            ? `Site: ${site} · Isolated · Table/Chart`
            : 'No active site · Isolated · Table/Chart';
    }

    private durationKey(cell: vscode.NotebookCell): string {
        const cellId = typeof cell.metadata?.id === 'string' ? cell.metadata.id : String(cell.index);
        return `${cell.notebook.uri.toString()}::${cellId}`;
    }

    private async confirmCell(
        notebook: vscode.NotebookDocument,
        ctx: NotebookCellConfirmationContext,
        cancellation?: vscode.CancellationToken,
    ): Promise<boolean> {
        const dialog = openApprovalDialog(`Run Frappe Notebook Cell on "${ctx.site}"`);
        try {
            const response = await dialog.promptWithInputs(
                {
                    title: `Run Frappe Notebook Cell on "${ctx.site}"`,
                    confirmLabel: 'Run Cell',
                    confirmIcon: 'play',
                    cancelLabel: 'Cancel',
                    summary:
                        'Arbitrary Python can modify database, filesystem, or external systems. Each cell runs once in an isolated bench process with no automatic retry.',
                    contextFacts: [
                        { label: 'Host', value: ctx.hostId },
                        { label: 'Site', value: ctx.site },
                        { label: 'Bench', value: ctx.benchRoot },
                        { label: 'Cell', value: ctx.cellId },
                        { label: 'Mode', value: 'Isolated · No Auto-Retry' },
                    ],
                    commandPreview: ctx.redactedSourcePreview || '(empty cell)',
                    inputs: [
                        {
                            name: 'trustSession',
                            label: 'Approve this notebook on this site for 15 minutes (skip repeated prompts)',
                            hint: 'Automatically revoked on site/bench change, Workspace Trust loss, notebook close, or clicking the status pill.',
                            kind: ApprovalInputKind.Checkbox,
                            checked: false,
                        },
                    ],
                },
                cancellation,
            );
            if (!response.approved) {
                return false;
            }
            if (response.values.trustSession === 'true') {
                this.sessionApprovals.grant(makeApprovalKey(notebook, ctx.benchRoot, ctx.site));
                this.deps.onContextChanged?.();
            }
            return true;
        } finally {
            dialog.close();
        }
    }

    private async executeCells(cells: vscode.NotebookCell[]): Promise<void> {
        let queueAborted = false;
        for (const cell of cells) {
            if (queueAborted) {
                break;
            }
            const startedAt = Date.now();
            const execution = this.controller.createNotebookCellExecution(cell);
            execution.executionOrder = ++this.executionOrder;
            execution.start(startedAt);

            if (this.isExecutingCell) {
                const busyItem = vscode.NotebookCellOutputItem.stderr(
                    'Another Frappe Notebook cell is already executing. Wait for it to finish before running another cell.',
                );
                await execution.replaceOutput([new vscode.NotebookCellOutput([busyItem])]);
                execution.end(false, Date.now());
                continue;
            }

            if (!vscode.workspace.isTrusted) {
                this.sessionApprovals.revokeAll();
                const untrustedItem = vscode.NotebookCellOutputItem.stderr(
                    'Workspace is untrusted; live Frappe notebook execution is disabled.',
                );
                await execution.replaceOutput([new vscode.NotebookCellOutput([untrustedItem])]);
                execution.end(false, Date.now());
                break;
            }

            const hostId = vscode.env.remoteName || 'local';
            const benchRoot = this.deps.getActiveBenchRoot() ?? '';
            const site = this.deps.getActiveSite() ?? '';
            const pythonExe = resolveBenchPython(benchRoot, this.deps.getActiveInterpreterPath());
            if (!pythonExe) {
                const errItem = vscode.NotebookCellOutputItem.stderr(
                    'No verified Frappe bench virtual environment Python found under <bench>/env/ (refusing ambient or external interpreter fallback).',
                );
                await execution.replaceOutput([new vscode.NotebookCellOutput([errItem])]);
                execution.end(false, Date.now());
                continue;
            }

            let releaseBenchLock: (() => void) | undefined;
            if (this.deps.gateway && benchRoot) {
                releaseBenchLock = this.deps.gateway.tryAcquireBenchLock(hostId, benchRoot);
                if (!releaseBenchLock) {
                    const lockItem = vscode.NotebookCellOutputItem.stderr(
                        `Another mutating bench operation is already active for ${benchRoot}. Wait for it to complete before running this cell.`,
                    );
                    await execution.replaceOutput([new vscode.NotebookCellOutput([lockItem])]);
                    execution.end(false, Date.now());
                    continue;
                }
            }

            this.isExecutingCell = true;
            const abortController = new AbortController();
            const cancelSub = execution.token.onCancellationRequested(() => {
                abortController.abort();
            });

            const liveStdout = new RedactedOutputRing(MAX_OUTPUT_RING_BYTES);
            const liveStderr = new RedactedOutputRing(MAX_OUTPUT_RING_BYTES);
            const liveOutputs: vscode.NotebookCellOutput[] = [];
            let stdoutOutputIdx = -1;
            let stderrOutputIdx = -1;
            let flushTimer: NodeJS.Timeout | undefined;
            let flushInFlight = false;
            let flushDirty = false;

            const renderLiveSnapshot = async () => {
                if (flushInFlight) {
                    flushDirty = true;
                    return;
                }
                flushInFlight = true;
                try {
                    const snapshot: vscode.NotebookCellOutput[] = [...liveOutputs];
                    const outText = liveStdout.toString();
                    if (outText) {
                        const outCell = new vscode.NotebookCellOutput([vscode.NotebookCellOutputItem.stdout(outText)]);
                        if (stdoutOutputIdx >= 0 && stdoutOutputIdx < snapshot.length) {
                            snapshot[stdoutOutputIdx] = outCell;
                        } else {
                            snapshot.unshift(outCell);
                        }
                    }
                    const errText = liveStderr.toString();
                    if (errText) {
                        const errCell = new vscode.NotebookCellOutput([vscode.NotebookCellOutputItem.stderr(errText)]);
                        if (stderrOutputIdx >= 0 && stderrOutputIdx < snapshot.length) {
                            snapshot[stderrOutputIdx] = errCell;
                        } else {
                            snapshot.push(errCell);
                        }
                    }
                    await execution.replaceOutput(snapshot);
                } finally {
                    flushInFlight = false;
                    if (flushDirty) {
                        flushDirty = false;
                        void renderLiveSnapshot();
                    }
                }
            };

            const scheduleFlush = () => {
                if (flushTimer) {
                    return;
                }
                flushTimer = setTimeout(() => {
                    flushTimer = undefined;
                    void renderLiveSnapshot();
                }, STREAM_FLUSH_INTERVAL_MS);
            };

            try {
                const cellId = typeof cell.metadata?.id === 'string' ? cell.metadata.id : `cell-${cell.index + 1}`;
                const approvalKey = makeApprovalKey(cell.notebook, benchRoot, site);
                const result = await executeNotebookCellWithConfirmation(
                    {
                        hostId,
                        benchRoot,
                        site,
                        cellId,
                        source: cell.document.getText(),
                    },
                    {
                        isWorkspaceTrusted: () => vscode.workspace.isTrusted,
                        hasSessionApproval: () => this.sessionApprovals.getRemainingMs(approvalKey) > 0,
                        confirmTier2: (ctx) => this.confirmCell(cell.notebook, ctx, execution.token),
                        isContextUnchanged: (req) =>
                            (this.deps.getActiveBenchRoot() ?? '') === req.benchRoot &&
                            (this.deps.getActiveSite() ?? '') === req.site,
                        onStdoutChunk: (chunk) => {
                            liveStdout.append(chunk);
                            if (stdoutOutputIdx < 0 && liveOutputs.length === 0) {
                                stdoutOutputIdx = 0;
                            }
                            scheduleFlush();
                        },
                        onResultEnvelope: (entry) => {
                            if (entry.kind === 'table') {
                                liveOutputs.push(
                                    new vscode.NotebookCellOutput([
                                        vscode.NotebookCellOutputItem.json(entry.table, NOTEBOOK_TABLE_MIME),
                                        vscode.NotebookCellOutputItem.text(
                                            tableToMarkdown(entry.table, MAX_NOTEBOOK_MARKDOWN_ROWS),
                                            'text/markdown',
                                        ),
                                        vscode.NotebookCellOutputItem.json(
                                            entry.table.shape === 'key-value'
                                                ? Object.fromEntries(entry.table.rows.map((r) => [String(r[0]), r[1]]))
                                                : tableToJsonRecords(entry.table),
                                        ),
                                    ]),
                                );
                            } else {
                                liveOutputs.push(
                                    new vscode.NotebookCellOutput([
                                        vscode.NotebookCellOutputItem.stdout(String(entry.value)),
                                    ]),
                                );
                            }
                            scheduleFlush();
                        },
                        runCell: (req, sig, onStream) =>
                            runIsolatedBenchCell(
                                pythonExe,
                                req.benchRoot,
                                req.site,
                                req.source,
                                sig,
                                (stdoutChunk) => onStream?.(stdoutChunk),
                                (stderrChunk) => {
                                    liveStderr.append(redactSecrets(stderrChunk));
                                    scheduleFlush();
                                },
                            ),
                    },
                    abortController.signal,
                );

                if (flushTimer) {
                    clearTimeout(flushTimer);
                    flushTimer = undefined;
                }

                const parsed = result.parsed ?? parseIsolatedCellOutput(result.output);
                const descriptors = buildStructuredNotebookOutputs(
                    parsed,
                    result.status,
                    result.omittedBytes,
                    result.reason,
                );
                const finalOutputs = toNotebookOutputs(descriptors);
                const stderrText = liveStderr.toString().trim();
                if (stderrText) {
                    finalOutputs.push(
                        new vscode.NotebookCellOutput([vscode.NotebookCellOutputItem.stderr(stderrText)]),
                    );
                }
                await execution.replaceOutput(finalOutputs);

                const endedAt = Date.now();
                this.cellDurationsMs.set(this.durationKey(cell), endedAt - startedAt);
                this.deps.onContextChanged?.();
                execution.end(result.status === 'succeeded', endedAt);
                if (result.status === 'cancelled' || execution.token.isCancellationRequested) {
                    queueAborted = true;
                }
            } finally {
                if (flushTimer) {
                    clearTimeout(flushTimer);
                }
                cancelSub.dispose();
                this.isExecutingCell = false;
                releaseBenchLock?.();
            }
        }
    }

    public dispose(): void {
        this.closeSub.dispose();
        this.sessionApprovals.revokeAll();
        this.cellDurationsMs.clear();
        this.controller.dispose();
    }
}

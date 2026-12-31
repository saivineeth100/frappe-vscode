import * as cp from 'node:child_process';
import * as fs from 'node:fs';
import * as path from 'node:path';
import * as vscode from 'vscode';
import { EffectGateway } from '../commands/effects';
import { requestThemedApproval } from '../common/approvalPrompt';
import {
    buildStructuredNotebookOutputs,
    deserializeFrappeNotebook,
    executeNotebookCellWithConfirmation,
    FRAPPE_NB_ERROR_MARKER,
    FRAPPE_NB_RESULT_MARKER,
    FrappeNotebookCell,
    NotebookCellConfirmationContext,
    NotebookOutputKind,
    parseIsolatedCellOutput,
    serializeFrappeNotebook,
    StructuredNotebookOutput,
} from './frappeNotebookCore';

export const FRAPPE_NOTEBOOK_TYPE = 'frappe-vscode.notebook';
export const FRAPPE_NOTEBOOK_CONTROLLER_ID = 'frappe-vscode.notebook.controller';

const ISOLATED_CELL_HARNESS = `
import ast, json, sys, traceback
site_name = sys.argv[1]
code = sys.stdin.read()
import frappe
frappe.init(site=site_name)
frappe.connect()
def _default_json(obj):
    if hasattr(obj, "as_dict") and callable(obj.as_dict):
        try:
            return obj.as_dict()
        except Exception:
            pass
    return str(obj)
try:
    ns = {"frappe": frappe, "__name__": "__main__"}
    tree = ast.parse(code, "<frappe-notebook-cell>", "exec")
    last_expr = None
    if tree.body and isinstance(tree.body[-1], ast.Expr):
        last_expr = ast.Expression(tree.body.pop().value)
    if tree.body:
        exec(compile(tree, "<frappe-notebook-cell>", "exec"), ns, ns)
    if last_expr is not None:
        val = eval(compile(last_expr, "<frappe-notebook-cell>", "eval"), ns, ns)
        if val is not None:
            sys.stdout.flush()
            print(${JSON.stringify(FRAPPE_NB_RESULT_MARKER)} + json.dumps(val, default=_default_json), flush=True)
except Exception as exc:
    sys.stdout.flush()
    err_payload = {
        "name": type(exc).__name__,
        "message": str(exc),
        "stack": traceback.format_exc(),
    }
    print(${JSON.stringify(FRAPPE_NB_ERROR_MARKER)} + json.dumps(err_payload), flush=True)
    sys.exit(1)
finally:
    frappe.destroy()
`.trim();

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
): Promise<{ exitCode: number | null; output: string }> {
    const sitesDir = path.join(benchRoot, 'sites');
    const cwd = fs.existsSync(sitesDir) ? sitesDir : benchRoot;

    return new Promise((resolve) => {
        const child = cp.spawn(pythonExe, ['-c', ISOLATED_CELL_HARNESS, site], {
            cwd,
            shell: false,
            stdio: ['pipe', 'pipe', 'pipe'],
        });

        let combined = '';
        const append = (chunk: Buffer | string) => {
            const text = typeof chunk === 'string' ? chunk : chunk.toString('utf8');
            // Bound in-flight buffer to 2 MiB before final 1 MiB redacted ring trim.
            if (combined.length < 2 * 1024 * 1024) {
                combined += text;
            }
        };

        child.stdout?.on('data', append);
        child.stderr?.on('data', append);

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
            clearKillTimer();
            signal.removeEventListener('abort', onAbort);
            resolve({ exitCode: null, output: err.message });
        });

        child.on('close', (code) => {
            clearKillTimer();
            signal.removeEventListener('abort', onAbort);
            resolve({ exitCode: code, output: combined });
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
            case NotebookOutputKind.TableAndJson:
                return new vscode.NotebookCellOutput([
                    vscode.NotebookCellOutputItem.text(desc.markdown, 'text/markdown'),
                    vscode.NotebookCellOutputItem.json(desc.json),
                ]);
            case NotebookOutputKind.Json:
                return new vscode.NotebookCellOutput([
                    vscode.NotebookCellOutputItem.json(desc.json),
                    vscode.NotebookCellOutputItem.text(desc.plainText, 'text/plain'),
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

/**
 * Cell status bar provider displaying active site (clickable to switch) and isolated
 * execution safety indicator directly on `.frappenb` Python cells.
 */
export class FrappeNotebookCellStatusBarProvider
    implements vscode.NotebookCellStatusBarItemProvider, vscode.Disposable
{
    private readonly emitter = new vscode.EventEmitter<void>();
    public readonly onDidChangeCellStatusBarItems: vscode.Event<void> = this.emitter.event;

    constructor(
        private readonly serverId: string,
        private readonly getActiveSite: () => string | undefined,
    ) {}

    public refresh(): void {
        this.emitter.fire();
    }

    public provideCellStatusBarItems(cell: vscode.NotebookCell): vscode.NotebookCellStatusBarItem[] {
        if (cell.kind !== vscode.NotebookCellKind.Code || cell.document.languageId !== 'python') {
            return [];
        }
        const site = this.getActiveSite();
        const siteItem = new vscode.NotebookCellStatusBarItem(
            site ? `$(globe) Site: ${site}` : '$(warning) Select Frappe Site',
            vscode.NotebookCellStatusBarAlignment.Left,
        );
        siteItem.tooltip = site
            ? `Active Frappe site for isolated cell execution (${site}). Click to switch site.`
            : 'No active Frappe site selected. Click to choose a site.';
        siteItem.command = `${this.serverId}.selectSite`;

        const safetyItem = new vscode.NotebookCellStatusBarItem(
            '$(shield) Isolated · Confirms',
            vscode.NotebookCellStatusBarAlignment.Right,
        );
        safetyItem.tooltip = 'Each cell runs in a fresh isolated bench Python process after explicit confirmation.';

        return [siteItem, safetyItem];
    }

    public dispose(): void {
        this.emitter.dispose();
    }
}

/**
 * Native VS Code NotebookController for `.frappenb` files (F066).
 * Enforces Workspace Trust + Tier-2 themed confirmation per cell execution,
 * single-cell execution lock + EffectGateway bench lease, verified bench venv Python
 * (never ambient python3), isolated fresh subprocess execution, secret redaction,
 * inert Markdown/JSON/Error outputs, 1 MiB output cap, and zero automatic retry.
 */
export class FrappeNotebookController implements vscode.Disposable {
    private readonly controller: vscode.NotebookController;
    private readonly deps: FrappeNotebookControllerDeps;
    private executionOrder = 0;
    private isExecutingCell = false;

    constructor(deps: FrappeNotebookControllerDeps) {
        this.deps = deps;
        this.controller = vscode.notebooks.createNotebookController(
            FRAPPE_NOTEBOOK_CONTROLLER_ID,
            FRAPPE_NOTEBOOK_TYPE,
            'Frappe Site Notebook (Isolated)',
        );
        this.controller.supportedLanguages = ['python'];
        this.controller.supportsExecutionOrder = true;
        this.updateContext();
        this.controller.executeHandler = (cells) => this.executeCells(cells);
    }

    public updateContext(): void {
        const site = this.deps.getActiveSite();
        this.controller.description = site
            ? `Site: ${site} · Isolated · Tier-2 confirmed`
            : 'No active site · Isolated · Tier-2 confirmed';
    }

    private async confirmCell(
        ctx: NotebookCellConfirmationContext,
        cancellation?: vscode.CancellationToken,
    ): Promise<boolean> {
        return requestThemedApproval(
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
            },
            cancellation,
        );
    }

    private async executeCells(cells: vscode.NotebookCell[]): Promise<void> {
        let queueAborted = false;
        for (const cell of cells) {
            if (queueAborted) {
                break;
            }
            const execution = this.controller.createNotebookCellExecution(cell);
            execution.executionOrder = ++this.executionOrder;
            execution.start(Date.now());

            if (this.isExecutingCell) {
                const busyItem = vscode.NotebookCellOutputItem.stderr(
                    'Another Frappe Notebook cell is already executing. Wait for it to finish before running another cell.',
                );
                await execution.replaceOutput([new vscode.NotebookCellOutput([busyItem])]);
                execution.end(false, Date.now());
                continue;
            }

            if (!vscode.workspace.isTrusted) {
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

            try {
                const cellId = typeof cell.metadata?.id === 'string' ? cell.metadata.id : `cell-${cell.index + 1}`;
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
                        confirmTier2: (ctx) => this.confirmCell(ctx, execution.token),
                        isContextUnchanged: (req) =>
                            (this.deps.getActiveBenchRoot() ?? '') === req.benchRoot &&
                            (this.deps.getActiveSite() ?? '') === req.site,
                        runCell: (req, sig) =>
                            runIsolatedBenchCell(pythonExe, req.benchRoot, req.site, req.source, sig),
                    },
                    abortController.signal,
                );

                const parsed = parseIsolatedCellOutput(result.output);
                const descriptors = buildStructuredNotebookOutputs(
                    parsed,
                    result.status,
                    result.omittedBytes,
                    result.reason,
                );
                await execution.replaceOutput(toNotebookOutputs(descriptors));
                execution.end(result.status === 'succeeded', Date.now());
                if (result.status === 'cancelled' || execution.token.isCancellationRequested) {
                    queueAborted = true;
                }
            } finally {
                cancelSub.dispose();
                this.isExecutingCell = false;
                releaseBenchLock?.();
            }
        }
    }

    public dispose(): void {
        this.controller.dispose();
    }
}

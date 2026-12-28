import * as cp from 'node:child_process';
import * as fs from 'node:fs';
import * as path from 'node:path';
import * as vscode from 'vscode';
import { EffectGateway } from '../commands/effects';
import {
    deserializeFrappeNotebook,
    executeNotebookCellWithConfirmation,
    FrappeNotebookCell,
    NotebookCellConfirmationContext,
    serializeFrappeNotebook,
} from './frappeNotebookCore';

export const FRAPPE_NOTEBOOK_TYPE = 'frappe-vscode.notebook';
export const FRAPPE_NOTEBOOK_CONTROLLER_ID = 'frappe-vscode.notebook.controller';

const ISOLATED_CELL_HARNESS = `
import sys, traceback
site_name = sys.argv[1]
code = sys.stdin.read()
import frappe
frappe.init(site=site_name)
frappe.connect()
try:
    ns = {"frappe": frappe, "__name__": "__main__"}
    exec(compile(code, "<frappe-notebook-cell>", "exec"), ns, ns)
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

/**
 * Native VS Code NotebookController for `.frappenb` files (F066).
 * Enforces Workspace Trust + Tier-2 modal confirmation per cell execution,
 * single-cell execution lock + EffectGateway bench lease, verified bench venv Python
 * (never ambient python3), isolated fresh subprocess execution, secret redaction,
 * 1 MiB output cap, and zero automatic retry.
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
        this.controller.description = 'Tier-2 confirmed, isolated Frappe site execution';
        this.controller.executeHandler = (cells) => this.executeCells(cells);
    }

    private async confirmCell(ctx: NotebookCellConfirmationContext): Promise<boolean> {
        const detail = [
            `Host: ${ctx.hostId}`,
            `Bench: ${ctx.benchRoot}`,
            `Site: ${ctx.site}`,
            `Cell: ${ctx.cellId}`,
            'Mode: Isolated single-cell execution (never auto-retried)',
            '',
            ctx.redactedSourcePreview,
        ].join('\n');
        const choice = await vscode.window.showWarningMessage(
            `Run Frappe Notebook cell on site "${ctx.site}"?`,
            { modal: true, detail },
            'Run Cell',
        );
        return choice === 'Run Cell';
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
                        confirmTier2: (ctx) => this.confirmCell(ctx),
                        isContextUnchanged: (req) =>
                            (this.deps.getActiveBenchRoot() ?? '') === req.benchRoot &&
                            (this.deps.getActiveSite() ?? '') === req.site,
                        runCell: (req, sig) =>
                            runIsolatedBenchCell(pythonExe, req.benchRoot, req.site, req.source, sig),
                    },
                    abortController.signal,
                );

                const outputText =
                    result.output ||
                    result.reason ||
                    (result.status === 'succeeded' ? '(no output)' : 'Execution did not succeed.');
                const footer =
                    result.omittedBytes > 0
                        ? `\n[output capped at 1 MiB; ${result.omittedBytes} earlier byte(s) omitted]`
                        : '';
                const item =
                    result.status === 'succeeded'
                        ? vscode.NotebookCellOutputItem.text(`${outputText}${footer}`, 'text/plain')
                        : vscode.NotebookCellOutputItem.stderr(`${outputText}${footer}`);
                await execution.replaceOutput([new vscode.NotebookCellOutput([item])]);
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

import { MAX_OUTPUT_RING_BYTES, RedactedOutputRing, redactSecrets } from '../commands/effects';

/**
 * Pure serializer and execution guard for `.frappenb` Site-Connected Notebooks (F066).
 * Security invariant:
 * - Persists ONLY cell id, language, and source — NEVER outputs, credentials, tokens, or site bindings.
 * - Cell execution requires Workspace Trust and explicit Tier-2 confirmation per cell.
 * - Output is redacted before buffering and bounded to 1 MiB (SLA-6); never auto-retried.
 */

export interface FrappeNotebookCell {
    id: string;
    language: 'python' | 'markdown';
    source: string;
}

export interface FrappeNotebookDocument {
    version: 1;
    cells: FrappeNotebookCell[];
}

export function serializeFrappeNotebook(cells: readonly FrappeNotebookCell[]): string {
    const clean: FrappeNotebookDocument = {
        version: 1,
        cells: cells.map((c, idx) => ({
            id: c.id || `cell-${idx + 1}`,
            language: c.language === 'markdown' ? 'markdown' : 'python',
            source: typeof c.source === 'string' ? c.source : '',
        })),
    };
    return JSON.stringify(clean, null, 2) + '\n';
}

export function deserializeFrappeNotebook(raw: string): FrappeNotebookDocument {
    if (!raw.trim()) {
        return { version: 1, cells: [] };
    }
    const parsed = JSON.parse(raw) as Partial<FrappeNotebookDocument>;
    const rawCells = Array.isArray(parsed.cells) ? parsed.cells : [];
    return {
        version: 1,
        cells: rawCells.map((c, idx) => ({
            id: typeof c?.id === 'string' && c.id ? c.id : `cell-${idx + 1}`,
            language: c?.language === 'markdown' ? 'markdown' : 'python',
            source: typeof c?.source === 'string' ? c.source : '',
        })),
    };
}

export interface NotebookCellExecutionRequest {
    readonly hostId: string;
    readonly benchRoot: string;
    readonly site: string;
    readonly cellId: string;
    readonly source: string;
}

export interface NotebookCellConfirmationContext {
    readonly hostId: string;
    readonly benchRoot: string;
    readonly site: string;
    readonly cellId: string;
    readonly redactedSourcePreview: string;
}

export interface NotebookCellExecutionDeps {
    isWorkspaceTrusted(): boolean;
    confirmTier2(context: NotebookCellConfirmationContext): Promise<boolean>;
    isContextUnchanged?(request: NotebookCellExecutionRequest): boolean;
    runCell(
        request: NotebookCellExecutionRequest,
        signal: AbortSignal,
    ): Promise<{ exitCode: number | null; output: string }>;
}

export interface NotebookCellExecutionResult {
    readonly status: 'succeeded' | 'failed' | 'cancelled' | 'rejected';
    readonly exitCode?: number | null;
    readonly output: string;
    readonly omittedBytes: number;
    readonly reason?: string;
}

const MAX_CONFIRM_PREVIEW_CHARS = 500;

export function buildCellSourcePreview(source: string): string {
    const redacted = redactSecrets(source.trim());
    if (redacted.length <= MAX_CONFIRM_PREVIEW_CHARS) {
        return redacted;
    }
    return `${redacted.slice(0, MAX_CONFIRM_PREVIEW_CHARS)}\n... [truncated ${redacted.length - MAX_CONFIRM_PREVIEW_CHARS} chars]`;
}

/**
 * Execute a single `.frappenb` code cell behind mandatory Workspace Trust + Tier-2
 * modal confirmation, isolated execution, secret redaction, 1 MiB output ring cap,
 * and zero automatic retry.
 */
export async function executeNotebookCellWithConfirmation(
    request: NotebookCellExecutionRequest,
    deps: NotebookCellExecutionDeps,
    externalSignal?: AbortSignal,
): Promise<NotebookCellExecutionResult> {
    if (!deps.isWorkspaceTrusted()) {
        return {
            status: 'rejected',
            output: '',
            omittedBytes: 0,
            reason: 'Workspace is untrusted; live Frappe notebook execution is disabled.',
        };
    }
    if (!request.benchRoot.trim() || !request.site.trim()) {
        return {
            status: 'rejected',
            output: '',
            omittedBytes: 0,
            reason: 'An active Frappe Bench root and selected site are required before running notebook cells.',
        };
    }

    const approved = await deps.confirmTier2({
        hostId: request.hostId,
        benchRoot: request.benchRoot,
        site: request.site,
        cellId: request.cellId,
        redactedSourcePreview: buildCellSourcePreview(request.source),
    });

    if (!approved) {
        return {
            status: 'cancelled',
            output: 'Execution cancelled by user.',
            omittedBytes: 0,
            reason: 'User cancelled Tier-2 notebook cell confirmation.',
        };
    }

    // Post-confirmation re-verification of Workspace Trust and active bench/site binding.
    if (!deps.isWorkspaceTrusted()) {
        return {
            status: 'rejected',
            output: '',
            omittedBytes: 0,
            reason: 'Workspace became untrusted before cell launch; execution aborted.',
        };
    }
    if (deps.isContextUnchanged && !deps.isContextUnchanged(request)) {
        return {
            status: 'rejected',
            output: '',
            omittedBytes: 0,
            reason: 'Active Frappe bench or site changed during confirmation; execution aborted.',
        };
    }

    const controller = new AbortController();
    const onAbort = () => controller.abort();
    if (externalSignal) {
        if (externalSignal.aborted) {
            return {
                status: 'cancelled',
                output: 'Execution cancelled.',
                omittedBytes: 0,
                reason: 'Cancelled before launch.',
            };
        }
        externalSignal.addEventListener('abort', onAbort, { once: true });
    }

    const ring = new RedactedOutputRing(MAX_OUTPUT_RING_BYTES);
    try {
        const res = await deps.runCell(request, controller.signal);
        ring.append(res.output ?? '');
        if (controller.signal.aborted) {
            return {
                status: 'cancelled',
                exitCode: res.exitCode,
                output: ring.toString(),
                omittedBytes: ring.omittedBytes,
                reason: 'Cell execution cancelled.',
            };
        }
        return {
            status: res.exitCode === 0 ? 'succeeded' : 'failed',
            exitCode: res.exitCode,
            output: ring.toString(),
            omittedBytes: ring.omittedBytes,
        };
    } catch (error) {
        ring.append(error instanceof Error ? error.message : String(error));
        return {
            status: 'failed',
            exitCode: null,
            output: ring.toString(),
            omittedBytes: ring.omittedBytes,
            reason: 'Cell execution failed.',
        };
    } finally {
        externalSignal?.removeEventListener('abort', onAbort);
    }
}

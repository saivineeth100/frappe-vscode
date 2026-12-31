import { MAX_OUTPUT_RING_BYTES, RedactedOutputRing, redactSecrets } from '../commands/effects';

/**
 * Pure serializer, structured inert output formatter, and execution guard for
 * `.frappenb` Site-Connected Notebooks (F066).
 * Security invariant:
 * - Persists ONLY cell id, language, and source - NEVER outputs, credentials, tokens, or site bindings.
 * - Cell execution requires Workspace Trust and explicit Tier-2 confirmation per cell.
 * - Output is redacted before buffering and bounded to 1 MiB (SLA-6); never auto-retried.
 * - Outputs are strictly inert (`text/markdown`, `application/json`, `text/plain`, stdout/stderr/error);
 *   `text/html`, JS, and remote MIME types are never emitted.
 */

export const FRAPPE_NB_RESULT_MARKER = '__FRAPPE_NB_RESULT__:';
export const FRAPPE_NB_ERROR_MARKER = '__FRAPPE_NB_ERROR__:';
export const MAX_NOTEBOOK_TABLE_ROWS = 100;
const MAX_TABLE_CELL_CHARS = 120;

export const ISOLATED_CELL_HARNESS = `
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

export interface NotebookCellStatusBarDescriptor {
    readonly text: string;
    readonly tooltip: string;
    readonly alignment: 'left' | 'right';
    readonly command?: string;
}

/**
 * Pure status bar model for `.frappenb` Python cells so the active-site badge
 * links directly to the registered `${serverId}.switchSite` command.
 */
export function buildNotebookCellStatusBarModel(
    serverId: string,
    activeSite?: string,
): [NotebookCellStatusBarDescriptor, NotebookCellStatusBarDescriptor] {
    const site = activeSite?.trim() || undefined;
    return [
        {
            text: site ? `$(globe) Site: ${site}` : '$(warning) Select Frappe Site',
            tooltip: site
                ? `Active Frappe site for isolated cell execution (${site}). Click to switch site.`
                : 'No active Frappe site selected. Click to choose a site.',
            alignment: 'left',
            command: `${serverId}.switchSite`,
        },
        {
            text: '$(shield) Isolated · Confirms',
            tooltip: 'Each cell runs in a fresh isolated bench Python process after explicit confirmation.',
            alignment: 'right',
        },
    ];
}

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

/**
 * Clean 2-cell starter template for `frappe-vscode.newSiteNotebook`.
 * Never embeds site names, credentials, or outputs in authored cell source.
 */
export function buildNotebookStarterCells(_activeSite?: string): FrappeNotebookCell[] {
    return [
        {
            id: 'cell-1',
            language: 'markdown',
            source: [
                '# Frappe Site Notebook',
                '',
                '- Each code cell runs in an **isolated** fresh bench Python process against the active Frappe site after explicit confirmation.',
                '- `frappe` is pre-initialized and connected for the cell; the **last expression** renders automatically as a table or collapsible JSON tree.',
                '- Outputs, credentials, and site selections are **never** saved into `.frappenb` files.',
            ].join('\n'),
        },
        {
            id: 'cell-2',
            language: 'python',
            source: [
                '# Last expression auto-renders as a Markdown table & JSON tree',
                'frappe.get_list(',
                '    "ToDo",',
                '    fields=["name", "status", "description", "modified"],',
                '    limit_page_length=10,',
                ')',
            ].join('\n'),
        },
    ];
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

export interface ParsedNotebookError {
    readonly name: string;
    readonly message: string;
    readonly stack: string;
}

export interface ParsedNotebookExecutionOutput {
    readonly stdoutText: string;
    readonly hasResult: boolean;
    readonly resultValue?: unknown;
    readonly error?: ParsedNotebookError;
}

function redactUnknownJson(value: unknown, depth = 0): unknown {
    if (depth > 8) {
        return '[max depth]';
    }
    if (typeof value === 'string') {
        return redactSecrets(value);
    }
    if (Array.isArray(value)) {
        return value.map((item) => redactUnknownJson(item, depth + 1));
    }
    if (value && typeof value === 'object') {
        const out: Record<string, unknown> = {};
        for (const [key, val] of Object.entries(value as Record<string, unknown>)) {
            if (/secret|password|passwd|token|api_key|private_key|cookie/i.test(key)) {
                out[key] = '<redacted>';
            } else {
                out[key] = redactUnknownJson(val, depth + 1);
            }
        }
        return out;
    }
    return value;
}

/**
 * Parse raw isolated cell output, extracting structured last-expression JSON and/or
 * structured Python error envelopes while redacting all secrets.
 */
export function parseIsolatedCellOutput(rawOutput: string): ParsedNotebookExecutionOutput {
    const stdoutLines: string[] = [];
    let hasResult = false;
    let resultValue: unknown;
    let parsedError: ParsedNotebookError | undefined;

    for (const line of (rawOutput || '').split(/\r?\n/)) {
        if (line.startsWith(FRAPPE_NB_RESULT_MARKER)) {
            const payload = line.slice(FRAPPE_NB_RESULT_MARKER.length);
            try {
                resultValue = redactUnknownJson(JSON.parse(payload));
                hasResult = true;
            } catch {
                stdoutLines.push(redactSecrets(payload));
            }
            continue;
        }
        if (line.startsWith(FRAPPE_NB_ERROR_MARKER)) {
            const payload = line.slice(FRAPPE_NB_ERROR_MARKER.length);
            try {
                const rawErr = JSON.parse(payload) as Partial<ParsedNotebookError>;
                parsedError = {
                    name: redactSecrets(String(rawErr.name || 'Error')),
                    message: redactSecrets(String(rawErr.message || 'Cell execution failed.')),
                    stack: redactSecrets(String(rawErr.stack || '')),
                };
            } catch {
                stdoutLines.push(redactSecrets(payload));
            }
            continue;
        }
        stdoutLines.push(redactSecrets(line));
    }

    return {
        stdoutText: stdoutLines.join('\n').trim(),
        hasResult,
        ...(hasResult ? { resultValue } : {}),
        ...(parsedError ? { error: parsedError } : {}),
    };
}

function escapeMarkdownCell(val: unknown): string {
    const raw = val === null || val === undefined ? '' : typeof val === 'object' ? JSON.stringify(val) : String(val);
    const cleaned = redactSecrets(raw)
        .replace(/\r?\n/g, ' ')
        .replace(/\|/g, '\\|')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;');
    if (cleaned.length <= MAX_TABLE_CELL_CHARS) {
        return cleaned;
    }
    return `${cleaned.slice(0, MAX_TABLE_CELL_CHARS - 1)}…`;
}

function isRecordArray(val: unknown): val is Record<string, unknown>[] {
    if (!Array.isArray(val) || val.length === 0) {
        return false;
    }
    return val.every((item) => item !== null && typeof item === 'object' && !Array.isArray(item));
}

export function formatRecordsAsMarkdownTable(
    rows: readonly Record<string, unknown>[],
    maxRows = MAX_NOTEBOOK_TABLE_ROWS,
): string {
    if (rows.length === 0) {
        return '_Empty result set (0 rows)_';
    }
    const capped = rows.slice(0, maxRows);
    const columns = Array.from(new Set(capped.flatMap((r) => Object.keys(r))));
    if (columns.length === 0) {
        return '_Empty objects_';
    }
    const header = `| ${columns.map((c) => escapeMarkdownCell(c)).join(' | ')} |`;
    const divider = `| ${columns.map(() => '---').join(' | ')} |`;
    const body = capped.map((row) => `| ${columns.map((col) => escapeMarkdownCell(row[col])).join(' | ')} |`);
    const caption =
        rows.length > capped.length
            ? `\n\n_Showing ${capped.length} of ${rows.length} rows_`
            : `\n\n_${rows.length} row${rows.length === 1 ? '' : 's'}_`;
    return [header, divider, ...body].join('\n') + caption;
}

export const NotebookOutputKind = {
    Stdout: 'stdout',
    Stderr: 'stderr',
    TableAndJson: 'table-and-json',
    Json: 'json',
    Error: 'error',
} as const;
export type NotebookOutputKind = (typeof NotebookOutputKind)[keyof typeof NotebookOutputKind];

export type StructuredNotebookOutput =
    | { readonly kind: typeof NotebookOutputKind.Stdout; readonly text: string }
    | { readonly kind: typeof NotebookOutputKind.Stderr; readonly text: string }
    | { readonly kind: typeof NotebookOutputKind.TableAndJson; readonly markdown: string; readonly json: unknown }
    | { readonly kind: typeof NotebookOutputKind.Json; readonly json: unknown; readonly plainText: string }
    | {
          readonly kind: typeof NotebookOutputKind.Error;
          readonly name: string;
          readonly message: string;
          readonly stack: string;
      };

/**
 * Convert parsed isolated cell output into inert, bounded VS Code output descriptors.
 * Never emits `text/html` or executable/remote MIME types.
 */
export function buildStructuredNotebookOutputs(
    parsed: ParsedNotebookExecutionOutput,
    status: NotebookCellExecutionResult['status'],
    omittedBytes: number,
    reason?: string,
): StructuredNotebookOutput[] {
    const outputs: StructuredNotebookOutput[] = [];
    const footer = omittedBytes > 0 ? `\n[output capped at 1 MiB; ${omittedBytes} earlier byte(s) omitted]` : '';

    if (parsed.stdoutText) {
        outputs.push({
            kind: NotebookOutputKind.Stdout,
            text: `${parsed.stdoutText}${!parsed.hasResult && !parsed.error ? footer : ''}`,
        });
    }

    if (parsed.hasResult) {
        if (isRecordArray(parsed.resultValue)) {
            const md = formatRecordsAsMarkdownTable(parsed.resultValue);
            outputs.push({
                kind: NotebookOutputKind.TableAndJson,
                markdown: footer ? `${md}\n\n${footer.trim()}` : md,
                json: parsed.resultValue,
            });
        } else if (parsed.resultValue !== null && typeof parsed.resultValue === 'object') {
            const pretty = JSON.stringify(parsed.resultValue, null, 2);
            outputs.push({
                kind: NotebookOutputKind.Json,
                json: parsed.resultValue,
                plainText: `${pretty}${footer}`,
            });
        } else {
            outputs.push({
                kind: NotebookOutputKind.Stdout,
                text: `${String(parsed.resultValue)}${footer}`,
            });
        }
    }

    if (parsed.error) {
        outputs.push({
            kind: NotebookOutputKind.Error,
            name: parsed.error.name,
            message: parsed.error.message,
            stack: footer ? `${parsed.error.stack}${footer}` : parsed.error.stack,
        });
    }

    if (outputs.length === 0) {
        if (status === 'succeeded') {
            outputs.push({ kind: NotebookOutputKind.Stdout, text: `(no output)${footer}` });
        } else {
            outputs.push({
                kind: NotebookOutputKind.Stderr,
                text: `${redactSecrets(reason || 'Execution did not succeed.')}${footer}`,
            });
        }
    } else if (status !== 'succeeded' && !parsed.error && reason) {
        outputs.push({ kind: NotebookOutputKind.Stderr, text: redactSecrets(reason) });
    }

    return outputs;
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

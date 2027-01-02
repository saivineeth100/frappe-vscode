import { MAX_OUTPUT_RING_BYTES, RedactedOutputRing, redactSecrets } from '../commands/effects';
import {
    buildTableFromRecords,
    NOTEBOOK_TABLE_MIME,
    isNotebookTablePayload,
    isPlainRecord,
    MAX_NOTEBOOK_MARKDOWN_ROWS,
    MAX_NOTEBOOK_TABLE_ROWS,
    normalizeUnknownToTable,
    tableToJsonRecords,
    tableToMarkdown,
    type NotebookTablePayload,
} from './tablePayload';

export { NOTEBOOK_TABLE_MIME, MAX_NOTEBOOK_MARKDOWN_ROWS, MAX_NOTEBOOK_TABLE_ROWS };

/**
 * Pure serializer, streaming envelope parser, structured inert output formatter,
 * session approval store, exporter, and execution guard for `.frappenb`
 * Site-Connected Notebooks (F066).
 *
 * Security invariants:
 * - Persists ONLY cell id, language, and source - NEVER outputs, credentials, tokens, or site bindings.
 * - Cell execution requires Workspace Trust and Tier-2 confirmation (per cell by default, or
 *   explicit opt-in 15-minute session approval scoped to notebook + host + bench + site).
 * - Plain stdout/stderr is redacted before buffering and bounded to 1 MiB (SLA-6).
 * - Structured JSON result/error envelopes are parsed BEFORE recursive secret masking so
 *   keys like `api_key`/`password` never break JSON syntax and hide tables.
 * - Outputs are strictly inert (`application/vnd.frappe-vscode.table+json`, `text/markdown`,
 *   `application/json`, `text/plain`, stdout/stderr/error); `text/html` is never emitted.
 */

export const FRAPPE_NB_RESULT_MARKER = '__FRAPPE_NB_RESULT__:';
export const FRAPPE_NB_ERROR_MARKER = '__FRAPPE_NB_ERROR__:';
export const NOTEBOOK_SESSION_APPROVAL_TTL_MS = 15 * 60 * 1000;

const SENSITIVE_KEY_RE = /secret|password|passwd|token|api_key|private_key|cookie/i;
const MAX_CONFIRM_PREVIEW_CHARS = 500;
const MAX_JSON_REDACT_DEPTH = 8;

export const ISOLATED_CELL_HARNESS = `
import ast, json, sys, traceback

_MAX_ROWS = 500
_MAX_BYTES = 786432
_RESULT_MARKER = ${JSON.stringify(FRAPPE_NB_RESULT_MARKER)}
_ERROR_MARKER = ${JSON.stringify(FRAPPE_NB_ERROR_MARKER)}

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
    if isinstance(obj, bytes):
        return obj.decode("utf-8", errors="replace")
    return str(obj)

def _to_json_safe(value, depth=0):
    if depth > 6:
        return str(value)
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    if hasattr(value, "as_dict") and callable(value.as_dict) and not isinstance(value, dict):
        try:
            return _to_json_safe(value.as_dict(), depth + 1)
        except Exception:
            return str(value)
    if isinstance(value, dict):
        return {str(k): _to_json_safe(v, depth + 1) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_json_safe(v, depth + 1) for v in value]
    return _default_json(value)

def _infer_col_type(rows, col_idx):
    seen = None
    for row in rows:
        if col_idx >= len(row):
            continue
        v = row[col_idx]
        if v is None:
            continue
        if isinstance(v, bool):
            t = "boolean"
        elif isinstance(v, (int, float)):
            t = "number"
        elif isinstance(v, str):
            t = "string"
        else:
            t = "json"
        if seen is None:
            seen = t
        elif seen != t:
            return "mixed"
    return seen or "null"

def _truncate_cell_strings(row, max_chars):
    out = []
    for cell in row:
        if isinstance(cell, str) and len(cell) > max_chars:
            out.append(cell[: max(0, max_chars - 1)] + "…")
        elif isinstance(cell, (dict, list)):
            text = json.dumps(cell, default=_default_json)
            if len(text) > max_chars:
                out.append(text[: max(0, max_chars - 1)] + "…")
            else:
                out.append(cell)
        else:
            out.append(cell)
    return out

def _dumps_envelope(payload):
    return json.dumps(payload, default=_default_json, separators=(",", ":"))

def _byte_cap_table(shape, col_names, rows, total_rows, title=None, truncated=False, reason=None):
    columns = [{"name": name, "inferredType": _infer_col_type(rows, i)} for i, name in enumerate(col_names)]
    table = {
        "version": 1,
        "shape": shape,
        "columns": columns,
        "rows": rows,
        "totalRows": total_rows,
        "truncated": truncated,
    }
    if title:
        table["title"] = str(title)
    if reason:
        table["truncationReason"] = reason
    envelope = {"kind": "table", "table": table}
    raw = _dumps_envelope(envelope)
    budget = _MAX_BYTES - len(_RESULT_MARKER) - 64
    if len(raw.encode("utf-8")) <= budget:
        return envelope, raw

    lo, hi = 1, len(rows)
    best = 0
    while lo <= hi:
        mid = (lo + hi) // 2
        table["rows"] = rows[:mid]
        table["truncated"] = True
        table["truncationReason"] = "byte_limit"
        cand = _dumps_envelope(envelope)
        if len(cand.encode("utf-8")) <= budget:
            best = mid
            lo = mid + 1
        else:
            hi = mid - 1
    if best > 0:
        table["rows"] = rows[:best]
        table["truncated"] = True
        table["truncationReason"] = "byte_limit"
        return envelope, _dumps_envelope(envelope)

    for limit in (4096, 1024, 256, 64):
        table["rows"] = [_truncate_cell_strings(rows[0], limit)] if rows else []
        table["truncated"] = True
        table["truncationReason"] = "byte_limit"
        cand = _dumps_envelope(envelope)
        if len(cand.encode("utf-8")) <= budget:
            return envelope, cand

    table["columns"] = [{"name": "notice", "inferredType": "string"}]
    table["rows"] = [["Row exceeded 768 KiB payload budget; select fewer fields."]]
    table["truncated"] = True
    table["truncationReason"] = "byte_limit"
    return envelope, _dumps_envelope(envelope)

def _is_dataframe_like(obj):
    return hasattr(obj, "to_dict") and hasattr(obj, "columns") and hasattr(obj, "iloc")

def _is_record_like(item):
    if isinstance(item, dict):
        return True
    return hasattr(item, "as_dict") and callable(item.as_dict) and not isinstance(item, (str, bytes))

def _record_to_dict(item):
    if isinstance(item, dict):
        return item
    return item.as_dict()

def _normalize_records(records, shape, title=None, total_rows=None, columns_override=None):
    total = len(records) if total_rows is None else total_rows
    capped = records[:_MAX_ROWS]
    truncated = total > len(capped)
    reason = "row_limit" if truncated else None
    dicts = [_to_json_safe(_record_to_dict(r)) for r in capped]
    if columns_override:
        col_names = [str(c) for c in columns_override]
    else:
        col_names = []
        seen = set()
        for d in dicts:
            for k in d.keys():
                ks = str(k)
                if ks not in seen:
                    seen.add(ks)
                    col_names.append(ks)
    rows = [[d.get(name, None) for name in col_names] for d in dicts]
    return _byte_cap_table(shape, col_names, rows, total, title=title, truncated=truncated, reason=reason)

def _normalize_value(value, title=None, columns=None):
    if _is_dataframe_like(value):
        try:
            total = len(value)
            sliced = value.iloc[:_MAX_ROWS]
            records = sliced.to_dict(orient="records")
            cols = [str(c) for c in list(value.columns)] if columns is None else [str(c) for c in columns]
            return _normalize_records(records, "dataframe", title=title, total_rows=total, columns_override=cols)
        except Exception:
            pass

    if isinstance(value, (list, tuple)):
        total = len(value)
        if total == 0:
            col_names = [str(c) for c in columns] if columns else []
            return _byte_cap_table("records", col_names, [], 0, title=title)
        if all(_is_record_like(item) for item in value):
            return _normalize_records(value, "records", title=title, total_rows=total, columns_override=columns)
        if all(isinstance(item, (list, tuple)) for item in value):
            capped = value[:_MAX_ROWS]
            truncated = total > len(capped)
            width = max((len(r) for r in capped), default=0)
            if columns:
                col_names = [str(c) for c in columns]
                width = max(width, len(col_names))
                if len(col_names) < width:
                    col_names.extend([f"col_{i + 1}" for i in range(len(col_names), width)])
            else:
                col_names = [f"col_{i + 1}" for i in range(width)]
            rows = [
                [_to_json_safe(r[i]) if i < len(r) else None for i in range(width)]
                for r in capped
            ]
            return _byte_cap_table(
                "tuples", col_names, rows, total, title=title, truncated=truncated,
                reason="row_limit" if truncated else None,
            )
        capped = value[:_MAX_ROWS]
        truncated = total > len(capped)
        col_names = [str(columns[0])] if columns else ["value"]
        rows = [[_to_json_safe(item)] for item in capped]
        return _byte_cap_table(
            "scalars", col_names, rows, total, title=title, truncated=truncated,
            reason="row_limit" if truncated else None,
        )

    if _is_record_like(value):
        data = _to_json_safe(_record_to_dict(value))
        items = list(data.items())
        total = len(items)
        capped = items[:_MAX_ROWS]
        truncated = total > len(capped)
        col_names = [str(columns[0]), str(columns[1])] if columns and len(columns) >= 2 else ["key", "value"]
        rows = [[str(k), v] for k, v in capped]
        return _byte_cap_table(
            "key-value", col_names, rows, total, title=title, truncated=truncated,
            reason="row_limit" if truncated else None,
        )

    return None, _dumps_envelope(_to_json_safe(value))

def _emit_value(value, title=None, columns=None):
    if value is None:
        return
    _, raw = _normalize_value(value, title=title, columns=columns)
    sys.stdout.flush()
    print(_RESULT_MARKER + raw, flush=True)

def display(value, *, title=None, columns=None):
    _emit_value(value, title=title, columns=columns)

try:
    ns = {"frappe": frappe, "display": display, "__name__": "__main__"}
    tree = ast.parse(code, "<frappe-notebook-cell>", "exec")
    last_expr = None
    if tree.body and isinstance(tree.body[-1], ast.Expr):
        last_expr = ast.Expression(tree.body.pop().value)
    if tree.body:
        exec(compile(tree, "<frappe-notebook-cell>", "exec"), ns, ns)
    if last_expr is not None:
        val = eval(compile(last_expr, "<frappe-notebook-cell>", "eval"), ns, ns)
        _emit_value(val)
except Exception as exc:
    sys.stdout.flush()
    err_payload = {
        "name": type(exc).__name__,
        "message": str(exc),
        "stack": traceback.format_exc(),
    }
    print(_ERROR_MARKER + json.dumps(err_payload), flush=True)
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

export interface NotebookStatusBarOptions {
    readonly sessionRemainingMs?: number;
    readonly lastDurationMs?: number;
}

function formatDurationMs(durationMs: number): string {
    if (durationMs < 1000) {
        return `${Math.max(0, Math.round(durationMs))} ms`;
    }
    return `${(durationMs / 1000).toFixed(durationMs < 10_000 ? 2 : 1)} s`;
}

/**
 * Pure status bar model for `.frappenb` Python cells linking active site switching,
 * session approval revocation, and optional last-run duration.
 */
export function buildNotebookCellStatusBarModel(
    serverId: string,
    activeSite?: string,
    options?: NotebookStatusBarOptions,
): NotebookCellStatusBarDescriptor[] {
    const site = activeSite?.trim() || undefined;
    const remainingMs = options?.sessionRemainingMs ?? 0;
    const items: NotebookCellStatusBarDescriptor[] = [
        {
            text: site ? `$(globe) Site: ${site}` : '$(warning) Select Frappe Site',
            tooltip: site
                ? `Active Frappe site for isolated cell execution (${site}). Click to switch site.`
                : 'No active Frappe site selected. Click to choose a site.',
            alignment: 'left',
            command: `${serverId}.switchSite`,
        },
        remainingMs > 0
            ? {
                  text: `$(unlock) Session Approved (${Math.max(1, Math.ceil(remainingMs / 60_000))}m)`,
                  tooltip:
                      'Cell runs for this notebook and site skip confirmation until expiry. Click to revoke session approval immediately.',
                  alignment: 'right',
                  command: `${serverId}.revokeNotebookSession`,
              }
            : {
                  text: '$(shield) Isolated · Confirms',
                  tooltip: 'Each cell runs in a fresh isolated bench Python process after explicit confirmation.',
                  alignment: 'right',
              },
    ];

    if (typeof options?.lastDurationMs === 'number' && Number.isFinite(options.lastDurationMs)) {
        items.push({
            text: `$(clock) ${formatDurationMs(options.lastDurationMs)}`,
            tooltip: `Last cell execution completed in ${formatDurationMs(options.lastDurationMs)}.`,
            alignment: 'right',
        });
    }
    return items;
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
 * Includes `import frappe` so Pylance resolves types cleanly; never embeds
 * site names, credentials, or outputs in authored cell source.
 */
export function buildNotebookStarterCells(_activeSite?: string): FrappeNotebookCell[] {
    return [
        {
            id: 'cell-1',
            language: 'markdown',
            source: [
                '# Frappe Site Notebook',
                '',
                '- Each code cell runs in an **isolated** fresh bench Python process against the active Frappe site after explicit confirmation (or optional 15-minute session approval).',
                '- Trailing expressions and `display(value, title=..., columns=...)` calls render automatically as interactive **Table / Chart / JSON** outputs.',
                '- Supports `frappe.get_list`, `frappe.db.sql` tuples, `frappe.get_doc`, `pluck` lists, and DataFrames.',
                '- Outputs, credentials, and site selections are **never** saved into `.frappenb` files.',
            ].join('\n'),
        },
        {
            id: 'cell-2',
            language: 'python',
            source: [
                'import frappe',
                '',
                '# Last expression auto-renders as an interactive Table, Chart, or JSON tree',
                'frappe.get_list(',
                '    "ToDo",',
                '    fields=["name", "status", "description", "modified"],',
                '    limit_page_length=25,',
                ')',
            ].join('\n'),
        },
    ];
}

function splitSourceLines(source: string): string[] {
    if (!source) {
        return [];
    }
    const parts = source.split('\n');
    return parts.map((line, idx) => (idx < parts.length - 1 ? `${line}\n` : line));
}

/**
 * Source-only export to Jupyter nbformat 4.5 (`.ipynb`).
 * Never includes outputs, execution counts, site bindings, or credentials.
 */
export function formatNotebookAsIpynb(cells: readonly FrappeNotebookCell[]): string {
    const nbCells = cells.map((cell, idx) => {
        const id = cell.id || `cell-${idx + 1}`;
        if (cell.language === 'markdown') {
            return {
                id,
                cell_type: 'markdown',
                metadata: {},
                source: splitSourceLines(cell.source),
            };
        }
        return {
            id,
            cell_type: 'code',
            execution_count: null,
            metadata: {},
            outputs: [],
            source: splitSourceLines(cell.source),
        };
    });

    const doc = {
        cells: nbCells,
        metadata: {
            kernelspec: {
                display_name: 'Python 3',
                language: 'python',
                name: 'python3',
            },
            language_info: {
                name: 'python',
            },
        },
        nbformat: 4,
        nbformat_minor: 5,
    };
    return JSON.stringify(doc, null, 2) + '\n';
}

/**
 * Source-only export to Jupytext-compatible `# %%` Python script (`.py`).
 * Never embeds outputs, active site bindings, or credentials.
 */
export function formatNotebookAsPython(cells: readonly FrappeNotebookCell[]): string {
    const header = [
        '# Exported from Frappe Site Notebook (.frappenb) — source only',
        '# To run standalone against a site: frappe.init(site="<your-site>"); frappe.connect()',
    ];
    const blocks = cells.map((cell) => {
        if (cell.language === 'markdown') {
            const commented = cell.source
                .split('\n')
                .map((line) => (line.length > 0 ? `# ${line}` : '#'))
                .join('\n');
            return `# %% [markdown]\n${commented}`;
        }
        return `# %%\n${cell.source}`;
    });
    return [header.join('\n'), ...blocks].join('\n\n') + '\n';
}

export interface NotebookSessionApprovalKey {
    readonly notebookUri: string;
    readonly hostId: string;
    readonly benchRoot: string;
    readonly site: string;
}

/**
 * Explicit opt-in approval registry scoped to (notebookUri, hostId, benchRoot, site).
 * Per-cell confirmation remains the default; approvals expire after `ttlMs` and can
 * be revoked immediately on close, site/bench switch, trust loss, or pill click.
 */
export class NotebookSessionApprovalStore {
    private readonly expiries = new Map<string, number>();
    private readonly ttlMs: number;
    private readonly now: () => number;

    constructor(ttlMs: number = NOTEBOOK_SESSION_APPROVAL_TTL_MS, now: () => number = () => Date.now()) {
        this.ttlMs = ttlMs;
        this.now = now;
    }

    private toStorageKey(key: NotebookSessionApprovalKey): string {
        return JSON.stringify([key.notebookUri, key.hostId, key.benchRoot, key.site]);
    }

    public grant(key: NotebookSessionApprovalKey): void {
        if (!key.notebookUri || !key.benchRoot || !key.site) {
            return;
        }
        this.expiries.set(this.toStorageKey(key), this.now() + this.ttlMs);
    }

    public getRemainingMs(key: NotebookSessionApprovalKey): number {
        const storageKey = this.toStorageKey(key);
        const expiresAt = this.expiries.get(storageKey);
        if (expiresAt === undefined) {
            return 0;
        }
        const remaining = expiresAt - this.now();
        if (remaining <= 0) {
            this.expiries.delete(storageKey);
            return 0;
        }
        return remaining;
    }

    public revokeNotebook(notebookUri: string): void {
        for (const storageKey of Array.from(this.expiries.keys())) {
            const parsed = JSON.parse(storageKey) as [string, string, string, string];
            if (parsed[0] === notebookUri) {
                this.expiries.delete(storageKey);
            }
        }
    }

    public revokeAll(): void {
        this.expiries.clear();
    }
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
    hasSessionApproval?(request: NotebookCellExecutionRequest): boolean;
    confirmTier2(context: NotebookCellConfirmationContext): Promise<boolean>;
    isContextUnchanged?(request: NotebookCellExecutionRequest): boolean;
    runCell(
        request: NotebookCellExecutionRequest,
        signal: AbortSignal,
        onStream?: (chunk: string) => void,
    ): Promise<{ exitCode: number | null; output: string }>;
    onStdoutChunk?: (chunk: string) => void;
    onResultEnvelope?: (entry: ParsedNotebookResultEntry) => void;
}

export interface NotebookCellExecutionResult {
    readonly status: 'succeeded' | 'failed' | 'cancelled' | 'rejected';
    readonly exitCode?: number | null;
    readonly output: string;
    readonly parsed?: ParsedNotebookExecutionOutput;
    readonly omittedBytes: number;
    readonly reason?: string;
}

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

export type ParsedNotebookResultEntry =
    | { readonly kind: 'table'; readonly table: NotebookTablePayload }
    | { readonly kind: 'value'; readonly value: unknown };

export interface ParsedNotebookExecutionOutput {
    readonly stdoutText: string;
    readonly results: readonly ParsedNotebookResultEntry[];
    readonly error?: ParsedNotebookError;
}

function redactUnknownJson(value: unknown, depth = 0): unknown {
    if (depth > MAX_JSON_REDACT_DEPTH) {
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
            out[key] = SENSITIVE_KEY_RE.test(key) ? '<redacted>' : redactUnknownJson(val, depth + 1);
        }
        return out;
    }
    return value;
}

function redactTablePayload(table: NotebookTablePayload): NotebookTablePayload {
    const sensitiveCols = new Set<number>();
    table.columns.forEach((col, idx) => {
        if (SENSITIVE_KEY_RE.test(col.name)) {
            sensitiveCols.add(idx);
        }
    });
    const isKeyValue = table.shape === 'key-value';
    const rows = table.rows.map((row) => {
        const rowKey = isKeyValue && typeof row[0] === 'string' ? row[0] : undefined;
        return row.map((cell, colIdx) => {
            if (sensitiveCols.has(colIdx)) {
                return '<redacted>';
            }
            if (rowKey && colIdx === 1 && SENSITIVE_KEY_RE.test(rowKey)) {
                return '<redacted>';
            }
            return redactUnknownJson(cell);
        });
    });
    return {
        ...table,
        ...(table.title ? { title: redactSecrets(table.title) } : {}),
        rows,
    };
}

function parseResultPayload(payload: string): ParsedNotebookResultEntry | undefined {
    let parsed: unknown;
    try {
        parsed = JSON.parse(payload);
    } catch {
        return undefined;
    }
    if (isPlainRecord(parsed) && parsed.kind === 'table' && isNotebookTablePayload(parsed.table)) {
        return { kind: 'table', table: redactTablePayload(parsed.table) };
    }
    const redacted = redactUnknownJson(parsed);
    const normalized = normalizeUnknownToTable(redacted);
    if (normalized) {
        return { kind: 'table', table: normalized };
    }
    return { kind: 'value', value: redacted };
}

function parseErrorPayload(payload: string): ParsedNotebookError | undefined {
    try {
        const rawErr = JSON.parse(payload) as Partial<ParsedNotebookError>;
        return {
            name: redactSecrets(String(rawErr.name || 'Error')),
            message: redactSecrets(String(rawErr.message || 'Cell execution failed.')),
            stack: redactSecrets(String(rawErr.stack || '')),
        };
    } catch {
        return undefined;
    }
}

export interface NotebookOutputStreamOptions {
    readonly maxStdoutBytes?: number;
    readonly onStdoutChunk?: (redactedChunk: string) => void;
    readonly onResultEnvelope?: (entry: ParsedNotebookResultEntry) => void;
}

/**
 * Line-aware stream processor that routes plain stdout/stderr through
 * `RedactedOutputRing` (1 MiB, redacted before buffering) while parsing and
 * recursively redacting JSON result/error envelopes BEFORE any regex replacement
 * can corrupt JSON syntax.
 */
export class NotebookOutputStreamProcessor {
    private readonly options: NotebookOutputStreamOptions;
    private readonly stdoutRing: RedactedOutputRing;
    private readonly results: ParsedNotebookResultEntry[] = [];
    private pendingLine = '';
    private parsedError: ParsedNotebookError | undefined;

    constructor(options: NotebookOutputStreamOptions = {}) {
        this.options = options;
        this.stdoutRing = new RedactedOutputRing(options.maxStdoutBytes ?? MAX_OUTPUT_RING_BYTES);
    }

    public get omittedBytes(): number {
        return this.stdoutRing.omittedBytes;
    }

    private emitPlainLine(rawLine: string, addNewline: boolean): void {
        const safe = redactSecrets(rawLine);
        const piece = addNewline ? `${safe}\n` : safe;
        this.stdoutRing.append(piece);
        this.options.onStdoutChunk?.(piece);
    }

    private handleCompleteLine(rawLine: string, addNewline: boolean): void {
        if (rawLine.startsWith(FRAPPE_NB_RESULT_MARKER)) {
            const payload = rawLine.slice(FRAPPE_NB_RESULT_MARKER.length);
            const entry = parseResultPayload(payload);
            if (entry) {
                this.results.push(entry);
                this.options.onResultEnvelope?.(entry);
                return;
            }
            this.emitPlainLine(payload, addNewline);
            return;
        }
        if (rawLine.startsWith(FRAPPE_NB_ERROR_MARKER)) {
            const payload = rawLine.slice(FRAPPE_NB_ERROR_MARKER.length);
            const err = parseErrorPayload(payload);
            if (err) {
                this.parsedError = err;
                return;
            }
            this.emitPlainLine(payload, addNewline);
            return;
        }
        this.emitPlainLine(rawLine, addNewline);
    }

    public push(chunk: string): void {
        if (!chunk) {
            return;
        }
        this.pendingLine += chunk;
        while (true) {
            const nlIdx = this.pendingLine.indexOf('\n');
            if (nlIdx < 0) {
                break;
            }
            let line = this.pendingLine.slice(0, nlIdx);
            if (line.endsWith('\r')) {
                line = line.slice(0, -1);
            }
            this.pendingLine = this.pendingLine.slice(nlIdx + 1);
            this.handleCompleteLine(line, true);
        }
    }

    public flush(): void {
        if (!this.pendingLine) {
            return;
        }
        let line = this.pendingLine;
        if (line.endsWith('\r')) {
            line = line.slice(0, -1);
        }
        this.pendingLine = '';
        this.handleCompleteLine(line, false);
    }

    public getParsed(): ParsedNotebookExecutionOutput {
        return {
            stdoutText: this.stdoutRing.toString().trim(),
            results: [...this.results],
            ...(this.parsedError ? { error: this.parsedError } : {}),
        };
    }

    /**
     * Re-serialize already-redacted output into marker form for compatibility
     * with callers that pass `result.output` into `parseIsolatedCellOutput`.
     */
    public toSerializedOutput(): string {
        const lines: string[] = [];
        const stdout = this.stdoutRing.toString().trim();
        if (stdout) {
            lines.push(stdout);
        }
        for (const entry of this.results) {
            const wire = entry.kind === 'table' ? { kind: 'table', table: entry.table } : entry.value;
            lines.push(`${FRAPPE_NB_RESULT_MARKER}${JSON.stringify(wire)}`);
        }
        if (this.parsedError) {
            lines.push(`${FRAPPE_NB_ERROR_MARKER}${JSON.stringify(this.parsedError)}`);
        }
        return lines.join('\n');
    }
}

/**
 * Parse raw isolated cell output, extracting structured table/JSON results and
 * error envelopes while redacting secrets without corrupting JSON syntax.
 */
export function parseIsolatedCellOutput(rawOutput: string): ParsedNotebookExecutionOutput {
    const processor = new NotebookOutputStreamProcessor();
    processor.push(rawOutput || '');
    processor.flush();
    return processor.getParsed();
}

/**
 * Legacy helper retained for callers/tests formatting plain JS record arrays as Markdown.
 */
export function formatRecordsAsMarkdownTable(
    rows: readonly Record<string, unknown>[],
    maxRows = MAX_NOTEBOOK_MARKDOWN_ROWS,
): string {
    if (rows.length === 0) {
        return '_Empty result set (0 rows)_';
    }
    const payload = buildTableFromRecords(rows.map((r) => redactUnknownJson(r) as Record<string, unknown>));
    return tableToMarkdown(payload, maxRows);
}

export const NotebookOutputKind = {
    Stdout: 'stdout',
    Stderr: 'stderr',
    Table: 'table',
    Error: 'error',
} as const;
export type NotebookOutputKind = (typeof NotebookOutputKind)[keyof typeof NotebookOutputKind];

export type StructuredNotebookOutput =
    | { readonly kind: typeof NotebookOutputKind.Stdout; readonly text: string }
    | { readonly kind: typeof NotebookOutputKind.Stderr; readonly text: string }
    | {
          readonly kind: typeof NotebookOutputKind.Table;
          readonly table: NotebookTablePayload;
          readonly markdown: string;
          readonly json: unknown;
      }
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
    const hasTailItems = parsed.results.length > 0 || Boolean(parsed.error);
    const footer = omittedBytes > 0 ? `\n[output capped at 1 MiB; ${omittedBytes} earlier byte(s) omitted]` : '';

    if (parsed.stdoutText) {
        outputs.push({
            kind: NotebookOutputKind.Stdout,
            text: `${parsed.stdoutText}${!hasTailItems ? footer : ''}`,
        });
    }

    parsed.results.forEach((entry, idx) => {
        const isLastItem = idx === parsed.results.length - 1 && !parsed.error;
        if (entry.kind === 'table') {
            const md = tableToMarkdown(entry.table, MAX_NOTEBOOK_MARKDOWN_ROWS);
            outputs.push({
                kind: NotebookOutputKind.Table,
                table: entry.table,
                markdown: isLastItem && footer ? `${md}\n\n${footer.trim()}` : md,
                json:
                    entry.table.shape === 'key-value'
                        ? Object.fromEntries(entry.table.rows.map((r) => [String(r[0]), r[1]]))
                        : tableToJsonRecords(entry.table),
            });
            return;
        }
        outputs.push({
            kind: NotebookOutputKind.Stdout,
            text: `${String(entry.value)}${isLastItem ? footer : ''}`,
        });
    });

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
 * confirmation (or active opt-in session approval), stream-safe JSON redaction,
 * 1 MiB stdout/stderr ring cap, and zero automatic retry.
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

    const sessionApproved = deps.hasSessionApproval?.(request) ?? false;
    if (!sessionApproved) {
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

    const processor = new NotebookOutputStreamProcessor({
        maxStdoutBytes: MAX_OUTPUT_RING_BYTES,
        onStdoutChunk: deps.onStdoutChunk,
        onResultEnvelope: deps.onResultEnvelope,
    });
    let receivedStream = false;

    try {
        const res = await deps.runCell(request, controller.signal, (chunk) => {
            receivedStream = true;
            processor.push(chunk);
        });
        if (!receivedStream && res.output) {
            processor.push(res.output);
        }
        processor.flush();
        const parsed = processor.getParsed();
        const serialized = processor.toSerializedOutput();
        if (controller.signal.aborted) {
            return {
                status: 'cancelled',
                exitCode: res.exitCode,
                output: serialized,
                parsed,
                omittedBytes: processor.omittedBytes,
                reason: 'Cell execution cancelled.',
            };
        }
        return {
            status: res.exitCode === 0 ? 'succeeded' : 'failed',
            exitCode: res.exitCode,
            output: serialized,
            parsed,
            omittedBytes: processor.omittedBytes,
        };
    } catch (error) {
        processor.push(error instanceof Error ? error.message : String(error));
        processor.flush();
        return {
            status: 'failed',
            exitCode: null,
            output: processor.toSerializedOutput(),
            parsed: processor.getParsed(),
            omittedBytes: processor.omittedBytes,
            reason: 'Cell execution failed.',
        };
    } finally {
        externalSignal?.removeEventListener('abort', onAbort);
    }
}

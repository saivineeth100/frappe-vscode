/**
 * Pure, zero-dependency table schema and formatting helpers shared between the
 * `.frappenb` extension host and the isolated VS Code notebook renderer webview.
 *
 * Must never import Node or VS Code modules so it compiles cleanly under both
 * `tsconfig.json` (extension host) and `typescript/tsconfig.webview.json` (browser).
 */

export const NOTEBOOK_TABLE_MIME = 'application/vnd.frappe-vscode.table+json';
export const MAX_NOTEBOOK_TABLE_ROWS = 500;
export const MAX_NOTEBOOK_MARKDOWN_ROWS = 100;
export const MAX_NOTEBOOK_PAYLOAD_BYTES = 768 * 1024;
export const MAX_CHART_POINTS = 50;
const DEFAULT_MAX_MD_CELL_CHARS = 120;

export const NotebookTableShape = {
    Records: 'records',
    Tuples: 'tuples',
    KeyValue: 'key-value',
    Scalars: 'scalars',
    DataFrame: 'dataframe',
} as const;
export type NotebookTableShape = (typeof NotebookTableShape)[keyof typeof NotebookTableShape];

const VALID_SHAPES: ReadonlySet<string> = new Set<string>(Object.values(NotebookTableShape));

export const NotebookColumnType = {
    String: 'string',
    Number: 'number',
    Boolean: 'boolean',
    Null: 'null',
    Json: 'json',
    Mixed: 'mixed',
} as const;
export type NotebookColumnType = (typeof NotebookColumnType)[keyof typeof NotebookColumnType];

export interface NotebookTableColumn {
    readonly name: string;
    readonly inferredType: NotebookColumnType;
}

export interface NotebookTablePayload {
    readonly version: 1;
    readonly shape: NotebookTableShape;
    readonly title?: string;
    readonly columns: readonly NotebookTableColumn[];
    readonly rows: readonly ReadonlyArray<unknown>[];
    readonly totalRows: number;
    readonly truncated: boolean;
    readonly truncationReason?: string;
}

export interface ChartPoint {
    readonly label: string;
    readonly value: number;
}

export interface ChartSeries {
    readonly xColumnName: string;
    readonly yColumnName: string;
    readonly points: readonly ChartPoint[];
    readonly totalNumericRows: number;
    readonly capped: boolean;
    readonly minValue: number;
    readonly maxValue: number;
}

function classifySingleValue(value: unknown): NotebookColumnType {
    if (value === null || value === undefined) {
        return NotebookColumnType.Null;
    }
    if (typeof value === 'number') {
        return NotebookColumnType.Number;
    }
    if (typeof value === 'boolean') {
        return NotebookColumnType.Boolean;
    }
    if (typeof value === 'string') {
        return NotebookColumnType.String;
    }
    return NotebookColumnType.Json;
}

export function inferColumnType(values: readonly unknown[]): NotebookColumnType {
    let seen: NotebookColumnType | undefined;
    for (const val of values) {
        const current = classifySingleValue(val);
        if (current === NotebookColumnType.Null) {
            continue;
        }
        if (seen === undefined) {
            seen = current;
            continue;
        }
        if (seen !== current) {
            return NotebookColumnType.Mixed;
        }
    }
    return seen ?? NotebookColumnType.Null;
}

function isValidColumn(raw: unknown): raw is NotebookTableColumn {
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) {
        return false;
    }
    const col = raw as Record<string, unknown>;
    return typeof col.name === 'string' && typeof col.inferredType === 'string';
}

export function isNotebookTablePayload(value: unknown): value is NotebookTablePayload {
    if (!value || typeof value !== 'object' || Array.isArray(value)) {
        return false;
    }
    const obj = value as Record<string, unknown>;
    if (obj.version !== 1) {
        return false;
    }
    if (typeof obj.shape !== 'string' || !VALID_SHAPES.has(obj.shape)) {
        return false;
    }
    if (!Array.isArray(obj.columns) || !obj.columns.every(isValidColumn)) {
        return false;
    }
    if (!Array.isArray(obj.rows) || !obj.rows.every((row) => Array.isArray(row))) {
        return false;
    }
    if (typeof obj.totalRows !== 'number' || typeof obj.truncated !== 'boolean') {
        return false;
    }
    return true;
}

export function isPlainRecord(value: unknown): value is Record<string, unknown> {
    return value !== null && typeof value === 'object' && !Array.isArray(value);
}

export function buildTableFromRecords(
    records: readonly Record<string, unknown>[],
    options?: {
        shape?: NotebookTableShape;
        title?: string;
        totalRows?: number;
        truncated?: boolean;
        truncationReason?: string;
    },
): NotebookTablePayload {
    const colNames = Array.from(new Set(records.flatMap((r) => Object.keys(r))));
    const rows = records.map((r) => colNames.map((name) => (name in r ? r[name] : null)));
    const columns: NotebookTableColumn[] = colNames.map((name, colIdx) => ({
        name,
        inferredType: inferColumnType(rows.map((row) => row[colIdx])),
    }));
    return {
        version: 1,
        shape: options?.shape ?? NotebookTableShape.Records,
        ...(options?.title ? { title: options.title } : {}),
        columns,
        rows,
        totalRows: options?.totalRows ?? records.length,
        truncated: options?.truncated ?? false,
        ...(options?.truncationReason ? { truncationReason: options.truncationReason } : {}),
    };
}

/**
 * Normalize a JSON-compatible value into a `NotebookTablePayload` if it has a
 * tabular shape (record array, tuple matrix, single dict, or scalar array).
 */
export function normalizeUnknownToTable(value: unknown, title?: string): NotebookTablePayload | undefined {
    if (Array.isArray(value)) {
        if (value.length === 0) {
            return {
                version: 1,
                shape: NotebookTableShape.Records,
                ...(title ? { title } : {}),
                columns: [],
                rows: [],
                totalRows: 0,
                truncated: false,
            };
        }
        if (value.every(isPlainRecord)) {
            const capped = value.slice(0, MAX_NOTEBOOK_TABLE_ROWS);
            return buildTableFromRecords(capped, {
                shape: NotebookTableShape.Records,
                title,
                totalRows: value.length,
                truncated: value.length > capped.length,
                truncationReason: value.length > capped.length ? 'row_limit' : undefined,
            });
        }
        if (value.every((item) => Array.isArray(item))) {
            const capped = (value as unknown[][]).slice(0, MAX_NOTEBOOK_TABLE_ROWS);
            const width = capped.reduce((max, row) => Math.max(max, row.length), 0);
            const rows = capped.map((row) => Array.from({ length: width }, (_, i) => (i < row.length ? row[i] : null)));
            const columns: NotebookTableColumn[] = Array.from({ length: width }, (_, i) => ({
                name: `col_${i + 1}`,
                inferredType: inferColumnType(rows.map((r) => r[i])),
            }));
            return {
                version: 1,
                shape: NotebookTableShape.Tuples,
                ...(title ? { title } : {}),
                columns,
                rows,
                totalRows: value.length,
                truncated: value.length > capped.length,
                ...(value.length > capped.length ? { truncationReason: 'row_limit' } : {}),
            };
        }
        const capped = value.slice(0, MAX_NOTEBOOK_TABLE_ROWS);
        const rows = capped.map((item) => [item]);
        return {
            version: 1,
            shape: NotebookTableShape.Scalars,
            ...(title ? { title } : {}),
            columns: [{ name: 'value', inferredType: inferColumnType(capped) }],
            rows,
            totalRows: value.length,
            truncated: value.length > capped.length,
            ...(value.length > capped.length ? { truncationReason: 'row_limit' } : {}),
        };
    }

    if (isPlainRecord(value)) {
        const entries = Object.entries(value);
        const capped = entries.slice(0, MAX_NOTEBOOK_TABLE_ROWS);
        const rows = capped.map(([k, v]) => [k, v]);
        return {
            version: 1,
            shape: NotebookTableShape.KeyValue,
            ...(title ? { title } : {}),
            columns: [
                { name: 'key', inferredType: NotebookColumnType.String },
                { name: 'value', inferredType: inferColumnType(rows.map((r) => r[1])) },
            ],
            rows,
            totalRows: entries.length,
            truncated: entries.length > capped.length,
            ...(entries.length > capped.length ? { truncationReason: 'row_limit' } : {}),
        };
    }

    return undefined;
}

function cellValueToString(val: unknown): string {
    if (val === null || val === undefined) {
        return '';
    }
    if (typeof val === 'object') {
        return JSON.stringify(val);
    }
    return String(val);
}

function escapeCsvField(raw: string): string {
    if (raw.includes('"') || raw.includes(',') || raw.includes('\n') || raw.includes('\r')) {
        return `"${raw.replace(/"/g, '""')}"`;
    }
    return raw;
}

/**
 * Serialize a `NotebookTablePayload` as RFC-4180 CSV for clipboard export.
 */
export function tableToCsv(payload: NotebookTablePayload): string {
    const header = payload.columns.map((c) => escapeCsvField(c.name)).join(',');
    const lines = payload.rows.map((row) =>
        payload.columns.map((_, idx) => escapeCsvField(cellValueToString(row[idx]))).join(','),
    );
    return [header, ...lines].join('\r\n');
}

/**
 * Reconstruct an array of plain JSON records from a compact columnar payload.
 */
export function tableToJsonRecords(payload: NotebookTablePayload): Record<string, unknown>[] {
    return payload.rows.map((row) => {
        const obj: Record<string, unknown> = {};
        payload.columns.forEach((col, idx) => {
            obj[col.name] = idx < row.length ? row[idx] : null;
        });
        return obj;
    });
}

function escapeMarkdownCell(val: unknown, maxCellChars: number): string {
    const cleaned = cellValueToString(val)
        .replace(/\r?\n/g, ' ')
        .replace(/\|/g, '\\|')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;');
    if (cleaned.length <= maxCellChars) {
        return cleaned;
    }
    return `${cleaned.slice(0, maxCellChars - 1)}…`;
}

export function tableToMarkdown(
    payload: NotebookTablePayload,
    maxRows = MAX_NOTEBOOK_MARKDOWN_ROWS,
    maxCellChars = DEFAULT_MAX_MD_CELL_CHARS,
): string {
    if (payload.rows.length === 0) {
        return payload.title
            ? `**${escapeMarkdownCell(payload.title, maxCellChars)}**\n\n_Empty result set (0 rows)_`
            : '_Empty result set (0 rows)_';
    }
    if (payload.columns.length === 0) {
        return '_Empty objects_';
    }
    const capped = payload.rows.slice(0, maxRows);
    const header = `| ${payload.columns.map((c) => escapeMarkdownCell(c.name, maxCellChars)).join(' | ')} |`;
    const divider = `| ${payload.columns.map(() => '---').join(' | ')} |`;
    const body = capped.map(
        (row) => `| ${payload.columns.map((_, idx) => escapeMarkdownCell(row[idx], maxCellChars)).join(' | ')} |`,
    );
    const total = Math.max(payload.totalRows, payload.rows.length);
    const suffix = payload.truncated && payload.truncationReason ? ` (truncated: ${payload.truncationReason})` : '';
    const caption =
        total > capped.length
            ? `\n\n_Showing ${capped.length} of ${total} rows${suffix}_`
            : `\n\n_${total} row${total === 1 ? '' : 's'}${suffix}_`;
    const heading = payload.title ? `**${escapeMarkdownCell(payload.title, maxCellChars)}**\n\n` : '';
    return `${heading}${[header, divider, ...body].join('\n')}${caption}`;
}

export function getNumericColumnIndices(payload: NotebookTablePayload): number[] {
    const indices: number[] = [];
    payload.columns.forEach((col, idx) => {
        if (col.inferredType === NotebookColumnType.Number) {
            indices.push(idx);
            return;
        }
        if (col.inferredType === NotebookColumnType.Mixed) {
            const hasFinite = payload.rows.some((row) => typeof row[idx] === 'number' && Number.isFinite(row[idx]));
            if (hasFinite) {
                indices.push(idx);
            }
        }
    });
    return indices;
}

export function computeChartSeries(
    payload: NotebookTablePayload,
    xColIndex: number,
    yColIndex: number,
    maxPoints = MAX_CHART_POINTS,
): ChartSeries {
    const xColumnName = payload.columns[xColIndex]?.name ?? 'index';
    const yColumnName = payload.columns[yColIndex]?.name ?? 'value';
    const numericPoints: ChartPoint[] = [];

    payload.rows.forEach((row, rowIdx) => {
        const yVal = row[yColIndex];
        if (typeof yVal !== 'number' || !Number.isFinite(yVal)) {
            return;
        }
        const xVal = row[xColIndex];
        const rawLabel = xVal === null || xVal === undefined ? `#${rowIdx + 1}` : cellValueToString(xVal);
        const label = rawLabel.length > 32 ? `${rawLabel.slice(0, 31)}…` : rawLabel;
        numericPoints.push({ label, value: yVal });
    });

    const capped = numericPoints.length > maxPoints;
    const points = capped ? numericPoints.slice(0, maxPoints) : numericPoints;
    const minValue = points.length > 0 ? Math.min(...points.map((p) => p.value)) : 0;
    const maxValue = points.length > 0 ? Math.max(...points.map((p) => p.value)) : 0;

    return {
        xColumnName,
        yColumnName,
        points,
        totalNumericRows: numericPoints.length,
        capped,
        minValue,
        maxValue,
    };
}

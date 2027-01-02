import type { NotebookTablePayload } from '../../src/notebook/tablePayload';

export const SortDirection = {
    Asc: 'asc',
    Desc: 'desc',
} as const;
export type SortDirection = (typeof SortDirection)[keyof typeof SortDirection];

export const RendererViewMode = {
    Table: 'table',
    Chart: 'chart',
    Json: 'json',
} as const;
export type RendererViewMode = (typeof RendererViewMode)[keyof typeof RendererViewMode];

export const ChartKind = {
    Bar: 'bar',
    Line: 'line',
} as const;
export type ChartKind = (typeof ChartKind)[keyof typeof ChartKind];

export interface SortState {
    readonly columnIndex: number;
    readonly direction: SortDirection;
}

export interface TableViewState {
    readonly mode: RendererViewMode;
    readonly chartKind: ChartKind;
    readonly query: string;
    readonly sort?: SortState;
    readonly page: number;
    readonly pageSize: number;
    readonly hiddenColumns: ReadonlySet<number>;
    readonly selectedRowIndex?: number;
    readonly xColIndex: number;
    readonly yColIndex: number;
}

export interface PaginationSlice {
    readonly items: readonly number[];
    readonly page: number;
    readonly pageCount: number;
    readonly start: number;
    readonly end: number;
    readonly total: number;
}

export interface CellPreview {
    readonly text: string;
    readonly kind: 'null' | 'boolean' | 'number' | 'string' | 'json';
}

export const PAGE_SIZE_OPTIONS = [25, 50, 100] as const;

export function createInitialViewState(payload: NotebookTablePayload, defaultYCol = 0): TableViewState {
    const firstNonNumeric = payload.columns.findIndex((c) => c.inferredType !== 'number');
    return {
        mode: RendererViewMode.Table,
        chartKind: ChartKind.Bar,
        query: '',
        sort: undefined,
        page: 0,
        pageSize: PAGE_SIZE_OPTIONS[0],
        hiddenColumns: new Set<number>(),
        selectedRowIndex: undefined,
        xColIndex: firstNonNumeric >= 0 ? firstNonNumeric : 0,
        yColIndex: defaultYCol,
    };
}

export function cycleSortState(current: SortState | undefined, columnIndex: number): SortState | undefined {
    if (!current || current.columnIndex !== columnIndex) {
        return { columnIndex, direction: SortDirection.Asc };
    }
    if (current.direction === SortDirection.Asc) {
        return { columnIndex, direction: SortDirection.Desc };
    }
    return undefined;
}

function toSearchText(val: unknown): string {
    if (val === null || val === undefined) {
        return '';
    }
    if (typeof val === 'object') {
        try {
            return JSON.stringify(val).toLowerCase();
        } catch {
            return String(val).toLowerCase();
        }
    }
    return String(val).toLowerCase();
}

function compareNonNull(a: unknown, b: unknown): number {
    if (typeof a === 'number' && typeof b === 'number' && Number.isFinite(a) && Number.isFinite(b)) {
        return a - b;
    }
    if (typeof a === 'boolean' && typeof b === 'boolean') {
        return Number(a) - Number(b);
    }
    const sa = typeof a === 'object' ? JSON.stringify(a) : String(a);
    const sb = typeof b === 'object' ? JSON.stringify(b) : String(b);
    return sa.localeCompare(sb, undefined, { numeric: true, sensitivity: 'base' });
}

export function filterAndSortRowIndices(payload: NotebookTablePayload, query: string, sort?: SortState): number[] {
    const trimmed = query.trim().toLowerCase();
    const indices: number[] = [];

    for (let i = 0; i < payload.rows.length; i += 1) {
        if (!trimmed) {
            indices.push(i);
            continue;
        }
        const row = payload.rows[i];
        if (row.some((cell) => toSearchText(cell).includes(trimmed))) {
            indices.push(i);
        }
    }

    if (!sort) {
        return indices;
    }
    const factor = sort.direction === SortDirection.Asc ? 1 : -1;
    const colIdx = sort.columnIndex;

    return indices.sort((ia, ib) => {
        const va = payload.rows[ia]?.[colIdx];
        const vb = payload.rows[ib]?.[colIdx];
        const aNull = va === null || va === undefined;
        const bNull = vb === null || vb === undefined;
        // Always keep nulls last regardless of sort direction.
        if (aNull && bNull) {
            return ia - ib;
        }
        if (aNull) {
            return 1;
        }
        if (bNull) {
            return -1;
        }
        const diff = compareNonNull(va, vb);
        return diff !== 0 ? diff * factor : ia - ib;
    });
}

export function paginateIndices(indices: readonly number[], page: number, pageSize: number): PaginationSlice {
    const safeSize = Math.max(1, pageSize);
    const total = indices.length;
    const pageCount = Math.max(1, Math.ceil(total / safeSize));
    const safePage = Math.max(0, Math.min(page, pageCount - 1));
    const start = safePage * safeSize;
    const end = Math.min(total, start + safeSize);
    return {
        items: indices.slice(start, end),
        page: safePage,
        pageCount,
        start,
        end,
        total,
    };
}

export function toggleColumnVisibility(
    hidden: ReadonlySet<number>,
    columnIndex: number,
    totalColumns: number,
): Set<number> {
    const next = new Set(hidden);
    if (next.has(columnIndex)) {
        next.delete(columnIndex);
        return next;
    }
    // Always leave at least one visible column.
    if (next.size + 1 >= totalColumns) {
        return next;
    }
    next.add(columnIndex);
    return next;
}

export function formatCellPreview(val: unknown, maxChars = 160): CellPreview {
    if (val === null || val === undefined) {
        return { text: 'null', kind: 'null' };
    }
    if (typeof val === 'boolean') {
        return { text: String(val), kind: 'boolean' };
    }
    if (typeof val === 'number') {
        return { text: String(val), kind: 'number' };
    }
    if (typeof val === 'object') {
        let json = '';
        try {
            json = JSON.stringify(val);
        } catch {
            json = String(val);
        }
        return {
            text: json.length > maxChars ? `${json.slice(0, maxChars - 1)}…` : json,
            kind: 'json',
        };
    }
    const text = String(val);
    return {
        text: text.length > maxChars ? `${text.slice(0, maxChars - 1)}…` : text,
        kind: 'string',
    };
}

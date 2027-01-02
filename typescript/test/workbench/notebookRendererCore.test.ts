import assert from 'node:assert/strict';
import test from 'node:test';
import { NotebookTableShape, type NotebookTablePayload } from '../../src/notebook/tablePayload.ts';
import {
    createInitialViewState,
    cycleSortState,
    filterAndSortRowIndices,
    formatCellPreview,
    paginateIndices,
    toggleColumnVisibility,
} from '../../webview/notebook-renderer/renderCore.ts';

const SAMPLE: NotebookTablePayload = {
    version: 1,
    shape: NotebookTableShape.Records,
    columns: [
        { name: 'name', inferredType: 'string' },
        { name: 'amount', inferredType: 'number' },
        { name: 'modified', inferredType: 'string' },
        { name: 'meta', inferredType: 'json' },
    ],
    rows: [
        ['INV-3', 100, '2026-01-03 10:00:00', { tag: 'vip' }],
        ['INV-1', null, '2026-01-01 09:00:00', null],
        ['INV-2', 25, '2026-01-02 12:00:00', { tag: 'std' }],
        ['INV-4', 250, '2026-01-04 08:00:00', { tag: 'vip' }],
    ],
    totalRows: 4,
    truncated: false,
};

test('cycleSortState transitions none -> asc -> desc -> none and resets on new column', () => {
    const s0 = createInitialViewState(SAMPLE);
    assert.equal(s0.sort, undefined);
    const s1 = cycleSortState(s0.sort, 1);
    assert.deepEqual(s1, { columnIndex: 1, direction: 'asc' });
    const s2 = cycleSortState(s1, 1);
    assert.deepEqual(s2, { columnIndex: 1, direction: 'desc' });
    const s3 = cycleSortState(s2, 1);
    assert.equal(s3, undefined);
    const s4 = cycleSortState(s1, 0);
    assert.deepEqual(s4, { columnIndex: 0, direction: 'asc' });
});

test('filterAndSortRowIndices sorts numbers, ISO dates, keeps nulls last, and filters across columns', () => {
    // Numeric asc, nulls last
    assert.deepEqual(filterAndSortRowIndices(SAMPLE, '', { columnIndex: 1, direction: 'asc' }), [2, 0, 3, 1]);
    // Numeric desc, nulls last
    assert.deepEqual(filterAndSortRowIndices(SAMPLE, '', { columnIndex: 1, direction: 'desc' }), [3, 0, 2, 1]);
    // ISO date desc
    assert.deepEqual(filterAndSortRowIndices(SAMPLE, '', { columnIndex: 2, direction: 'desc' }), [3, 0, 2, 1]);
    // Case-insensitive search including JSON cell values
    assert.deepEqual(filterAndSortRowIndices(SAMPLE, 'VIP', { columnIndex: 1, direction: 'asc' }), [0, 3]);
    assert.deepEqual(filterAndSortRowIndices(SAMPLE, 'no-such-row'), []);
});

test('paginateIndices bounds page index and returns exact slice metadata', () => {
    const page1 = paginateIndices([0, 1, 2, 3, 4], 0, 2);
    assert.deepEqual(page1, { items: [0, 1], page: 0, pageCount: 3, start: 0, end: 2, total: 5 });
    const clamped = paginateIndices([0, 1, 2, 3, 4], 99, 2);
    assert.deepEqual(clamped, { items: [4], page: 2, pageCount: 3, start: 4, end: 5, total: 5 });
    const empty = paginateIndices([], 2, 25);
    assert.deepEqual(empty, { items: [], page: 0, pageCount: 1, start: 0, end: 0, total: 0 });
});

test('toggleColumnVisibility prevents hiding the last remaining column', () => {
    const hidden1 = toggleColumnVisibility(new Set(), 1, 3);
    assert.deepEqual(Array.from(hidden1), [1]);
    const hidden2 = toggleColumnVisibility(hidden1, 2, 3);
    assert.deepEqual(Array.from(hidden2).sort(), [1, 2]);
    // Trying to hide column 0 (the last visible column) is a no-op
    const blocked = toggleColumnVisibility(hidden2, 0, 3);
    assert.deepEqual(Array.from(blocked).sort(), [1, 2]);
    // Re-showing works
    const restored = toggleColumnVisibility(hidden2, 1, 3);
    assert.deepEqual(Array.from(restored), [2]);
});

test('formatCellPreview distinguishes null, bool, number, object, and truncates long preview strings', () => {
    assert.deepEqual(formatCellPreview(null), { text: 'null', kind: 'null' });
    assert.deepEqual(formatCellPreview(undefined), { text: 'null', kind: 'null' });
    assert.deepEqual(formatCellPreview(true), { text: 'true', kind: 'boolean' });
    assert.deepEqual(formatCellPreview(42), { text: '42', kind: 'number' });
    assert.equal(formatCellPreview({ a: 1 }).kind, 'json');
    const long = formatCellPreview('x'.repeat(200), 50);
    assert.equal(long.kind, 'string');
    assert.equal(long.text.length, 50);
    assert.ok(long.text.endsWith('…'));
});

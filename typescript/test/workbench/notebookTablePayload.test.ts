import assert from 'node:assert/strict';
import test from 'node:test';
import {
    computeChartSeries,
    NOTEBOOK_TABLE_MIME,
    getNumericColumnIndices,
    inferColumnType,
    isNotebookTablePayload,
    MAX_CHART_POINTS,
    NotebookTableShape,
    tableToCsv,
    tableToJsonRecords,
    tableToMarkdown,
    type NotebookTablePayload,
} from '../../src/notebook/tablePayload.ts';

test('NOTEBOOK_TABLE_MIME and isNotebookTablePayload validate schema strictly', () => {
    assert.equal(NOTEBOOK_TABLE_MIME, 'application/vnd.frappe-vscode.table+json');

    const valid: NotebookTablePayload = {
        version: 1,
        shape: NotebookTableShape.Records,
        title: 'ToDos',
        columns: [
            { name: 'name', inferredType: 'string' },
            { name: 'priority', inferredType: 'number' },
        ],
        rows: [['TD-1', 2]],
        totalRows: 1,
        truncated: false,
    };
    assert.equal(isNotebookTablePayload(valid), true);
    assert.equal(isNotebookTablePayload(null), false);
    assert.equal(isNotebookTablePayload({ version: 2, shape: 'records', columns: [], rows: [] }), false);
    assert.equal(isNotebookTablePayload({ version: 1, shape: 'bogus', columns: [], rows: [] }), false);
    assert.equal(
        isNotebookTablePayload({ version: 1, shape: 'records', columns: [{ name: 123 }], rows: [], totalRows: 0 }),
        false,
    );
    assert.equal(
        isNotebookTablePayload({
            version: 1,
            shape: 'records',
            columns: [],
            rows: ['not-a-row'],
            totalRows: 1,
            truncated: false,
        }),
        false,
    );
});

test('inferColumnType handles null, number, boolean, string, json, and mixed values', () => {
    assert.equal(inferColumnType([null, undefined, null]), 'null');
    assert.equal(inferColumnType([1, 2.5, null]), 'number');
    assert.equal(inferColumnType([true, false, null]), 'boolean');
    assert.equal(inferColumnType(['a', 'b']), 'string');
    assert.equal(inferColumnType([{ x: 1 }, [2]]), 'json');
    assert.equal(inferColumnType([1, 'two']), 'mixed');
});

test('tableToCsv, tableToJsonRecords, and tableToMarkdown format and escape safely', () => {
    const payload: NotebookTablePayload = {
        version: 1,
        shape: NotebookTableShape.Records,
        columns: [
            { name: 'name', inferredType: 'string' },
            { name: 'note', inferredType: 'string' },
            { name: 'meta', inferredType: 'json' },
            { name: 'amount', inferredType: 'number' },
        ],
        rows: [
            ['ROW-1', 'hello, "world"\nline2 | <script>', { a: 1 }, 42.5],
            ['ROW-2', null, null, 0],
        ],
        totalRows: 2,
        truncated: false,
    };

    const csv = tableToCsv(payload);
    const lines = csv.split('\r\n');
    assert.equal(lines[0], 'name,note,meta,amount');
    assert.ok(csv.includes('"hello, ""world""\nline2 | <script>"'));
    assert.ok(csv.includes('"{""a"":1}"'));
    assert.ok(csv.endsWith('ROW-2,,,0'));

    const records = tableToJsonRecords(payload);
    assert.deepEqual(records[0], {
        name: 'ROW-1',
        note: 'hello, "world"\nline2 | <script>',
        meta: { a: 1 },
        amount: 42.5,
    });
    assert.deepEqual(records[1], { name: 'ROW-2', note: null, meta: null, amount: 0 });

    const md = tableToMarkdown(payload, 1, 80);
    assert.ok(md.includes('| name | note | meta | amount |'));
    assert.ok(!md.includes('<script>'));
    assert.ok(md.includes('&lt;'));
    assert.ok(md.includes('Showing 1 of 2 rows'));
});

test('tableToMarkdown handles empty results and truncation notice', () => {
    const empty: NotebookTablePayload = {
        version: 1,
        shape: NotebookTableShape.Records,
        columns: [],
        rows: [],
        totalRows: 0,
        truncated: false,
    };
    assert.equal(tableToMarkdown(empty), '_Empty result set (0 rows)_');

    const truncated: NotebookTablePayload = {
        version: 1,
        shape: NotebookTableShape.Tuples,
        columns: [{ name: 'col_1', inferredType: 'string' }],
        rows: [['a'], ['b']],
        totalRows: 1200,
        truncated: true,
        truncationReason: 'row_limit',
    };
    const md = tableToMarkdown(truncated, 100);
    assert.ok(md.includes('Showing 2 of 1200 rows'));
    assert.ok(md.includes('truncated: row_limit'));
});

test('getNumericColumnIndices and computeChartSeries detect numbers and cap chart points', () => {
    const rows = Array.from({ length: MAX_CHART_POINTS + 10 }, (_, i) => [`Item ${i}`, i * 2, i === 0 ? null : `${i}`]);
    const payload: NotebookTablePayload = {
        version: 1,
        shape: NotebookTableShape.Records,
        columns: [
            { name: 'label', inferredType: 'string' },
            { name: 'total', inferredType: 'number' },
            { name: 'str_num', inferredType: 'string' },
        ],
        rows,
        totalRows: rows.length,
        truncated: false,
    };

    assert.deepEqual(getNumericColumnIndices(payload), [1]);

    const series = computeChartSeries(payload, 0, 1);
    assert.equal(series.points.length, MAX_CHART_POINTS);
    assert.equal(series.capped, true);
    assert.equal(series.totalNumericRows, rows.length);
    assert.equal(series.minValue, 0);
    assert.equal(series.maxValue, (MAX_CHART_POINTS - 1) * 2);
    assert.equal(series.points[0].label, 'Item 0');
    assert.equal(series.points[0].value, 0);
});

test('computeChartSeries skips non-finite values and supports empty/negative ranges', () => {
    const payload: NotebookTablePayload = {
        version: 1,
        shape: NotebookTableShape.Records,
        columns: [
            { name: 'k', inferredType: 'string' },
            { name: 'v', inferredType: 'mixed' },
        ],
        rows: [
            ['a', -5],
            ['b', null],
            ['c', 'oops'],
            ['d', 15],
        ],
        totalRows: 4,
        truncated: false,
    };

    const series = computeChartSeries(payload, 0, 1);
    assert.equal(series.points.length, 2);
    assert.equal(series.capped, false);
    assert.equal(series.minValue, -5);
    assert.equal(series.maxValue, 15);
    assert.deepEqual(
        series.points.map((p) => p.label),
        ['a', 'd'],
    );
});

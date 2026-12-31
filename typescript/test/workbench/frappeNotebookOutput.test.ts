import assert from 'node:assert/strict';
import test from 'node:test';
import {
    buildNotebookStarterCells,
    buildStructuredNotebookOutputs,
    formatRecordsAsMarkdownTable,
    FRAPPE_NB_ERROR_MARKER,
    FRAPPE_NB_RESULT_MARKER,
    NotebookOutputKind,
    parseIsolatedCellOutput,
} from '../../src/notebook/frappeNotebookCore.ts';

test('parseIsolatedCellOutput extracts stdout, last-expression JSON result, and redacts secrets', () => {
    const raw = [
        'debug line api_secret=leak_me_123',
        `${FRAPPE_NB_RESULT_MARKER}${JSON.stringify([{ name: 'TODO-1', api_secret: 'secret_val', status: 'Open' }])}`,
    ].join('\n');

    const parsed = parseIsolatedCellOutput(raw);
    assert.ok(parsed.stdoutText.includes('debug line'));
    assert.ok(!parsed.stdoutText.includes('leak_me_123'));
    assert.ok(parsed.hasResult);
    assert.ok(Array.isArray(parsed.resultValue));
    const serialized = JSON.stringify(parsed.resultValue);
    assert.ok(!serialized.includes('secret_val'), 'Secrets inside structured JSON result must be redacted');
});

test('formatRecordsAsMarkdownTable escapes pipes/newlines/HTML and caps at maxRows', () => {
    const rows = Array.from({ length: 105 }, (_, i) => ({
        name: `ROW-${i}`,
        note: i === 0 ? 'a | b\n<script>x</script>' : `item ${i}`,
    }));
    const md = formatRecordsAsMarkdownTable(rows, 100);
    assert.ok(md.includes('| name | note |'));
    assert.ok(md.includes('a \\| b'));
    assert.ok(!md.includes('<script>x</script>'));
    assert.ok(md.includes('Showing 100 of 105 rows'));
});

test('buildStructuredNotebookOutputs maps record lists to Markdown+JSON, dicts to JSON, errors to Error, and never emits HTML', () => {
    // 1. Uniform list of dicts -> Markdown table + JSON alternative + stdout
    const listParsed = parseIsolatedCellOutput(
        `fetched ok\n${FRAPPE_NB_RESULT_MARKER}${JSON.stringify([{ name: 'T1', status: 'Open' }])}`,
    );
    const listOut = buildStructuredNotebookOutputs(listParsed, 'succeeded', 0);
    assert.equal(listOut.length, 2);
    assert.equal(listOut[0].kind, NotebookOutputKind.Stdout);
    assert.equal(listOut[1].kind, NotebookOutputKind.TableAndJson);
    assert.ok(listOut[1].kind === NotebookOutputKind.TableAndJson && listOut[1].markdown.includes('| name | status |'));

    // 2. Single dict -> JSON + plain text
    const dictParsed = parseIsolatedCellOutput(`${FRAPPE_NB_RESULT_MARKER}${JSON.stringify({ ok: true, count: 4 })}`);
    const dictOut = buildStructuredNotebookOutputs(dictParsed, 'succeeded', 0);
    assert.equal(dictOut.length, 1);
    assert.equal(dictOut[0].kind, NotebookOutputKind.Json);

    // 3. Structured Python exception -> Error item (redacted)
    const errParsed = parseIsolatedCellOutput(
        `${FRAPPE_NB_ERROR_MARKER}${JSON.stringify({ name: 'ValidationError', message: 'Bad token=topsecret', stack: 'Traceback...\nValidationError' })}`,
    );
    const errOut = buildStructuredNotebookOutputs(errParsed, 'failed', 0);
    assert.equal(errOut.length, 1);
    assert.equal(errOut[0].kind, NotebookOutputKind.Error);
    if (errOut[0].kind === NotebookOutputKind.Error) {
        assert.equal(errOut[0].name, 'ValidationError');
        assert.ok(!errOut[0].message.includes('topsecret'));
    }

    // 4. Omitted bytes footer appended cleanly and zero HTML anywhere
    const capped = buildStructuredNotebookOutputs(parseIsolatedCellOutput('hello'), 'succeeded', 512);
    assert.ok(
        capped.some((o) => o.kind === NotebookOutputKind.Stdout && o.text.includes('512 earlier byte(s) omitted')),
    );
    assert.ok(
        [...listOut, ...dictOut, ...errOut, ...capped].every((o) => !('mime' in o && o.mime === 'text/html')),
        'Notebook outputs must never emit text/html',
    );
});

test('buildNotebookStarterCells creates Markdown intro + runnable Python expression cell', () => {
    const cells = buildNotebookStarterCells('dev.local');
    assert.equal(cells.length, 2);
    assert.equal(cells[0].language, 'markdown');
    assert.ok(cells[0].source.includes('Frappe Site Notebook'));
    assert.equal(cells[1].language, 'python');
    assert.ok(cells[1].source.includes('frappe.get_list'));
    assert.ok(!cells[1].source.includes('dev.local'), 'Starter cell source must never hardcode site bindings');
});

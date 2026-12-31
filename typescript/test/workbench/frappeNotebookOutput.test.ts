import assert from 'node:assert/strict';
import * as cp from 'node:child_process';
import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';
import test from 'node:test';
import {
    buildNotebookCellStatusBarModel,
    buildNotebookStarterCells,
    buildStructuredNotebookOutputs,
    formatRecordsAsMarkdownTable,
    FRAPPE_NB_ERROR_MARKER,
    FRAPPE_NB_RESULT_MARKER,
    ISOLATED_CELL_HARNESS,
    NotebookOutputKind,
    parseIsolatedCellOutput,
} from '../../src/notebook/frappeNotebookCore.ts';
import { REPO_ROOT } from '../_helpers/paths.ts';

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

test('parseIsolatedCellOutput handles malformed sentinel JSON, nested secrets, primitives, and empty outputs', () => {
    const malformed = parseIsolatedCellOutput(`${FRAPPE_NB_RESULT_MARKER}{bad-json api_secret=leak_abc`);
    assert.equal(malformed.hasResult, false);
    assert.ok(!malformed.stdoutText.includes('leak_abc'));

    const nested = parseIsolatedCellOutput(
        `${FRAPPE_NB_RESULT_MARKER}${JSON.stringify({ user: { password: 'p1', token: 't1', api_key: 'k1', ok: true } })}`,
    );
    assert.equal(nested.hasResult, true);
    const nestedStr = JSON.stringify(nested.resultValue);
    assert.ok(!nestedStr.includes('p1'));
    assert.ok(!nestedStr.includes('t1'));
    assert.ok(!nestedStr.includes('k1'));
    assert.ok(nestedStr.includes('<redacted>'));

    const primitiveOut = buildStructuredNotebookOutputs(
        parseIsolatedCellOutput(`${FRAPPE_NB_RESULT_MARKER}42`),
        'succeeded',
        0,
    );
    assert.equal(primitiveOut.length, 1);
    assert.equal(primitiveOut[0].kind, NotebookOutputKind.Stdout);
    assert.equal(primitiveOut[0].kind === NotebookOutputKind.Stdout && primitiveOut[0].text, '42');

    const emptyOut = buildStructuredNotebookOutputs(parseIsolatedCellOutput(''), 'succeeded', 0);
    assert.equal(emptyOut[0].kind, NotebookOutputKind.Stdout);
    assert.ok(emptyOut[0].kind === NotebookOutputKind.Stdout && emptyOut[0].text.includes('(no output)'));

    const failedOut = buildStructuredNotebookOutputs(parseIsolatedCellOutput(''), 'failed', 0, 'Bench locked');
    assert.equal(failedOut[0].kind, NotebookOutputKind.Stderr);
    assert.ok(failedOut[0].kind === NotebookOutputKind.Stderr && failedOut[0].text.includes('Bench locked'));

    assert.equal(formatRecordsAsMarkdownTable([]), '_Empty result set (0 rows)_');
    assert.equal(formatRecordsAsMarkdownTable([{}]), '_Empty objects_');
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

test('buildNotebookCellStatusBarModel links to registered switchSite command and reflects site state', () => {
    const pkg = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'package.json'), 'utf8')) as {
        contributes: { commands: Array<{ command: string }> };
    };
    const contributed = new Set(pkg.contributes.commands.map((c) => c.command));

    const [activeSiteItem, safetyItem] = buildNotebookCellStatusBarModel('frappe-vscode', 'dev.local');
    assert.ok(activeSiteItem.text.includes('dev.local'));
    assert.equal(activeSiteItem.command, 'frappe-vscode.switchSite');
    assert.ok(
        contributed.has(activeSiteItem.command!),
        `Cell status bar command ${activeSiteItem.command} must be declared in package.json`,
    );
    assert.equal(safetyItem.alignment, 'right');
    assert.ok(safetyItem.text.includes('Isolated'));

    const [unsetSiteItem] = buildNotebookCellStatusBarModel('frappe-vscode', undefined);
    assert.ok(unsetSiteItem.text.includes('Select Frappe Site'));
    assert.equal(unsetSiteItem.command, 'frappe-vscode.switchSite');
});

test('ISOLATED_CELL_HARNESS round-trips through python3 into parseIsolatedCellOutput and buildStructuredNotebookOutputs', () => {
    const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-nb-harness-'));
    try {
        fs.writeFileSync(
            path.join(tmpDir, 'frappe.py'),
            [
                'def init(site=None): pass',
                'def connect(): pass',
                'def destroy(): pass',
                'def get_list(doctype, **kwargs):',
                '    return [{"name": "TD-1", "status": "Open", "api_secret": "shh_secret"}]',
                '',
            ].join('\n'),
            'utf8',
        );
        const pyExe = process.platform === 'win32' ? 'python' : 'python3';
        const res = cp.spawnSync(pyExe, ['-c', ISOLATED_CELL_HARNESS, 'dev.local'], {
            input: 'print("running query")\nfrappe.get_list("ToDo")\n',
            encoding: 'utf8',
            env: { ...process.env, PYTHONPATH: tmpDir },
            timeout: 10_000,
        });
        assert.equal(res.status, 0, res.stderr);
        const parsed = parseIsolatedCellOutput(res.stdout);
        const outputs = buildStructuredNotebookOutputs(parsed, 'succeeded', 0);
        assert.equal(outputs.length, 2);
        assert.equal(outputs[0].kind, NotebookOutputKind.Stdout);
        assert.equal(outputs[1].kind, NotebookOutputKind.TableAndJson);
        if (outputs[1].kind === NotebookOutputKind.TableAndJson) {
            assert.ok(outputs[1].markdown.includes('| name | status | api_secret |'));
            assert.ok(outputs[1].markdown.includes('TD-1'));
            assert.ok(!outputs[1].markdown.includes('shh_secret'));
            assert.ok(!JSON.stringify(outputs[1].json).includes('shh_secret'));
        }
    } finally {
        fs.rmSync(tmpDir, { recursive: true, force: true });
    }
});

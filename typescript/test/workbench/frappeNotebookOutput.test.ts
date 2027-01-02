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
    executeNotebookCellWithConfirmation,
    formatNotebookAsIpynb,
    formatNotebookAsPython,
    formatRecordsAsMarkdownTable,
    FRAPPE_NB_ERROR_MARKER,
    FRAPPE_NB_RESULT_MARKER,
    ISOLATED_CELL_HARNESS,
    NOTEBOOK_SESSION_APPROVAL_TTL_MS,
    NotebookOutputKind,
    NotebookOutputStreamProcessor,
    NotebookSessionApprovalStore,
    parseIsolatedCellOutput,
} from '../../src/notebook/frappeNotebookCore.ts';
import { NotebookTableShape } from '../../src/notebook/tablePayload.ts';
import { REPO_ROOT } from '../_helpers/paths.ts';

test('parseIsolatedCellOutput extracts stdout, last-expression JSON result, and redacts secrets', () => {
    const raw = [
        'debug line api_secret=leak_me_123',
        `${FRAPPE_NB_RESULT_MARKER}${JSON.stringify([{ name: 'TODO-1', api_secret: 'secret_val', status: 'Open' }])}`,
    ].join('\n');

    const parsed = parseIsolatedCellOutput(raw);
    assert.ok(parsed.stdoutText.includes('debug line'));
    assert.ok(!parsed.stdoutText.includes('leak_me_123'));
    assert.equal(parsed.results.length, 1);
    const serialized = JSON.stringify(
        parsed.results[0].kind === 'table' ? parsed.results[0].table : parsed.results[0].value,
    );
    assert.ok(!serialized.includes('secret_val'), 'Secrets inside structured JSON result must be redacted');
});

test('REGRESSION: executeNotebookCellWithConfirmation preserves table JSON when rows contain api_key/api_secret/password/token', async () => {
    const rawStdout = [
        'querying users token=raw_stdout_tok',
        `${FRAPPE_NB_RESULT_MARKER}${JSON.stringify({
            kind: 'table',
            table: {
                version: 1,
                shape: 'records',
                columns: [
                    { name: 'name', inferredType: 'string' },
                    { name: 'api_key', inferredType: 'string' },
                    { name: 'api_secret', inferredType: 'string' },
                    { name: 'password', inferredType: 'string' },
                    { name: 'status', inferredType: 'string' },
                ],
                rows: [['Administrator', 'key_super_secret', 'sec_super_secret', 'pw_super_secret', 'Active']],
                totalRows: 1,
                truncated: false,
            },
        })}`,
        '',
    ].join('\n');

    const result = await executeNotebookCellWithConfirmation(
        { hostId: 'local', benchRoot: '/bench', site: 'demo.local', cellId: 'c1', source: 'frappe.get_list("User")' },
        {
            isWorkspaceTrusted: () => true,
            confirmTier2: async () => true,
            runCell: async (_req, _sig, onStream) => {
                // Split right through the middle of JSON marker to verify line buffering.
                onStream?.(rawStdout.slice(0, 60));
                onStream?.(rawStdout.slice(60));
                return { exitCode: 0, output: rawStdout };
            },
        },
    );

    assert.equal(result.status, 'succeeded');
    const parsed = parseIsolatedCellOutput(result.output);
    assert.ok(!parsed.stdoutText.includes('raw_stdout_tok'));
    assert.equal(parsed.results.length, 1, 'Structured JSON envelope must NOT be corrupted by regex secret redaction');
    const outputs = buildStructuredNotebookOutputs(parsed, result.status, result.omittedBytes);
    const tableOut = outputs.find((o) => o.kind === NotebookOutputKind.Table);
    assert.ok(tableOut && tableOut.kind === NotebookOutputKind.Table, 'Expected Table output descriptor');
    const serialized = JSON.stringify(tableOut.table);
    assert.ok(!serialized.includes('key_super_secret'));
    assert.ok(!serialized.includes('sec_super_secret'));
    assert.ok(!serialized.includes('pw_super_secret'));
    assert.ok(serialized.includes('<redacted>'));
    assert.ok(tableOut.markdown.includes('Administrator'));
});

test('REGRESSION: error envelope JSON stays valid when exception message contains password=', () => {
    const errRaw = `${FRAPPE_NB_ERROR_MARKER}${JSON.stringify({
        name: 'OperationalError',
        message: 'Access denied password=hunter2 token=abc123',
        stack: 'Traceback...\nOperationalError: password=hunter2',
    })}`;
    const processor = new NotebookOutputStreamProcessor();
    processor.push(errRaw);
    processor.flush();
    const parsed = processor.getParsed();
    assert.ok(parsed.error, 'Error envelope must parse cleanly without regex corruption');
    assert.equal(parsed.error?.name, 'OperationalError');
    assert.ok(!parsed.error?.message.includes('hunter2'));
    assert.ok(!parsed.error?.message.includes('abc123'));
});

test('NotebookOutputStreamProcessor streams plain lines across chunk boundaries and collects multiple display() envelopes', () => {
    const streamed: string[] = [];
    const processor = new NotebookOutputStreamProcessor({
        onStdoutChunk: (chunk) => streamed.push(chunk),
    });

    const env1 = JSON.stringify({
        kind: 'table',
        table: {
            version: 1,
            shape: 'records',
            title: 'First',
            columns: [{ name: 'name', inferredType: 'string' }],
            rows: [['A1']],
            totalRows: 1,
            truncated: false,
        },
    });
    const env2 = JSON.stringify({
        kind: 'table',
        table: {
            version: 1,
            shape: 'scalars',
            title: 'Second',
            columns: [{ name: 'value', inferredType: 'string' }],
            rows: [['X'], ['Y']],
            totalRows: 2,
            truncated: false,
        },
    });

    processor.push('step 1 api_secret=hide');
    processor.push('1\n__FRAPPE_NB_');
    processor.push(`RESULT__:${env1}\nstep 2\n${FRAPPE_NB_RESULT_MARKER}${env2}\nlast`);
    processor.flush();

    const fullStreamed = streamed.join('');
    assert.ok(fullStreamed.includes('step 1'));
    assert.ok(fullStreamed.includes('step 2'));
    assert.ok(fullStreamed.includes('last'));
    assert.ok(!fullStreamed.includes('hide1'));
    assert.ok(!fullStreamed.includes(FRAPPE_NB_RESULT_MARKER), 'Raw protocol markers must never stream as stdout');

    const parsed = processor.getParsed();
    assert.equal(parsed.results.length, 2);
    const outputs = buildStructuredNotebookOutputs(parsed, 'succeeded', processor.omittedBytes);
    const tables = outputs.filter((o) => o.kind === NotebookOutputKind.Table);
    assert.equal(tables.length, 2);
    assert.equal(tables[0].kind === NotebookOutputKind.Table && tables[0].table.title, 'First');
    assert.equal(tables[1].kind === NotebookOutputKind.Table && tables[1].table.shape, NotebookTableShape.Scalars);
});

test('parseIsolatedCellOutput handles malformed sentinel JSON, nested secrets, primitives, and empty outputs', () => {
    const malformed = parseIsolatedCellOutput(`${FRAPPE_NB_RESULT_MARKER}{bad-json api_secret=leak_abc`);
    assert.equal(malformed.results.length, 0);
    assert.ok(!malformed.stdoutText.includes('leak_abc'));

    const nested = parseIsolatedCellOutput(
        `${FRAPPE_NB_RESULT_MARKER}${JSON.stringify({ user: { password: 'p1', token: 't1', api_key: 'k1', ok: true } })}`,
    );
    assert.equal(nested.results.length, 1);
    const nestedStr = JSON.stringify(
        nested.results[0].kind === 'table' ? nested.results[0].table : nested.results[0].value,
    );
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

test('buildStructuredNotebookOutputs maps record lists and single dicts to Table+Markdown+JSON and never emits HTML', () => {
    const listParsed = parseIsolatedCellOutput(
        `fetched ok\n${FRAPPE_NB_RESULT_MARKER}${JSON.stringify([{ name: 'T1', status: 'Open' }])}`,
    );
    const listOut = buildStructuredNotebookOutputs(listParsed, 'succeeded', 0);
    assert.equal(listOut.length, 2);
    assert.equal(listOut[0].kind, NotebookOutputKind.Stdout);
    assert.equal(listOut[1].kind, NotebookOutputKind.Table);
    if (listOut[1].kind === NotebookOutputKind.Table) {
        assert.equal(listOut[1].table.shape, NotebookTableShape.Records);
        assert.ok(listOut[1].markdown.includes('| name | status |'));
    }

    const dictParsed = parseIsolatedCellOutput(`${FRAPPE_NB_RESULT_MARKER}${JSON.stringify({ ok: true, count: 4 })}`);
    const dictOut = buildStructuredNotebookOutputs(dictParsed, 'succeeded', 0);
    assert.equal(dictOut.length, 1);
    assert.equal(dictOut[0].kind, NotebookOutputKind.Table);
    if (dictOut[0].kind === NotebookOutputKind.Table) {
        assert.equal(dictOut[0].table.shape, NotebookTableShape.KeyValue);
        assert.deepEqual(
            dictOut[0].table.columns.map((c) => c.name),
            ['key', 'value'],
        );
    }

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

    const capped = buildStructuredNotebookOutputs(parseIsolatedCellOutput('hello'), 'succeeded', 512);
    assert.ok(
        capped.some((o) => o.kind === NotebookOutputKind.Stdout && o.text.includes('512 earlier byte(s) omitted')),
    );
    assert.ok(
        [...listOut, ...dictOut, ...errOut, ...capped].every((o) => !('mime' in o && o.mime === 'text/html')),
        'Notebook outputs must never emit text/html',
    );
});

test('NotebookSessionApprovalStore enforces TTL, site/bench isolation, revoke, and Workspace Trust precedence', async () => {
    let now = 1_000;
    const store = new NotebookSessionApprovalStore(NOTEBOOK_SESSION_APPROVAL_TTL_MS, () => now);
    const key = { notebookUri: 'file:///a.frappenb', hostId: 'local', benchRoot: '/bench', site: 'dev.local' };

    assert.equal(store.getRemainingMs(key), 0);
    store.grant(key);
    assert.equal(store.getRemainingMs(key), NOTEBOOK_SESSION_APPROVAL_TTL_MS);
    assert.equal(store.getRemainingMs({ ...key, site: 'prod.local' }), 0);
    assert.equal(store.getRemainingMs({ ...key, notebookUri: 'file:///b.frappenb' }), 0);

    // Works without modal while valid, still rejects if untrusted.
    let prompts = 0;
    const okRes = await executeNotebookCellWithConfirmation(
        { hostId: 'local', benchRoot: '/bench', site: 'dev.local', cellId: 'c1', source: '1' },
        {
            isWorkspaceTrusted: () => true,
            hasSessionApproval: () => store.getRemainingMs(key) > 0,
            confirmTier2: async () => {
                prompts += 1;
                return true;
            },
            runCell: async () => ({ exitCode: 0, output: '' }),
        },
    );
    assert.equal(okRes.status, 'succeeded');
    assert.equal(prompts, 0);

    const untrustedRes = await executeNotebookCellWithConfirmation(
        { hostId: 'local', benchRoot: '/bench', site: 'dev.local', cellId: 'c1', source: '1' },
        {
            isWorkspaceTrusted: () => false,
            hasSessionApproval: () => store.getRemainingMs(key) > 0,
            confirmTier2: async () => true,
            runCell: async () => ({ exitCode: 0, output: '' }),
        },
    );
    assert.equal(untrustedRes.status, 'rejected');

    // TTL expiry revokes automatically
    now += NOTEBOOK_SESSION_APPROVAL_TTL_MS + 1;
    assert.equal(store.getRemainingMs(key), 0);

    // Explicit revokeNotebook clears only that notebook
    store.grant(key);
    store.grant({ ...key, notebookUri: 'file:///other.frappenb' });
    store.revokeNotebook('file:///a.frappenb');
    assert.equal(store.getRemainingMs(key), 0);
    assert.ok(store.getRemainingMs({ ...key, notebookUri: 'file:///other.frappenb' }) > 0);
});

test('buildNotebookStarterCells includes import frappe without hardcoding site bindings', () => {
    const cells = buildNotebookStarterCells('dev.local');
    assert.equal(cells.length, 2);
    assert.equal(cells[0].language, 'markdown');
    assert.ok(cells[0].source.includes('Frappe Site Notebook'));
    assert.equal(cells[1].language, 'python');
    assert.ok(cells[1].source.includes('import frappe'), 'Starter cell must import frappe to satisfy Pylance');
    assert.ok(cells[1].source.includes('frappe.get_list'));
    assert.ok(!cells[1].source.includes('dev.local'), 'Starter cell source must never hardcode site bindings');
});

test('buildNotebookCellStatusBarModel links to registered commands and shows session/duration pills', () => {
    const pkg = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'package.json'), 'utf8')) as {
        contributes: { commands: Array<{ command: string }> };
    };
    const contributed = new Set(pkg.contributes.commands.map((c) => c.command));

    const [activeSiteItem, safetyItem] = buildNotebookCellStatusBarModel('frappe-vscode', 'dev.local');
    assert.ok(activeSiteItem.text.includes('dev.local'));
    assert.equal(activeSiteItem.command, 'frappe-vscode.switchSite');
    assert.ok(contributed.has(activeSiteItem.command!));
    assert.equal(safetyItem.alignment, 'right');
    assert.ok(safetyItem.text.includes('Isolated'));

    const [, sessionItem, durationItem] = buildNotebookCellStatusBarModel('frappe-vscode', 'dev.local', {
        sessionRemainingMs: 14 * 60_000,
        lastDurationMs: 245,
    });
    assert.ok(sessionItem.text.includes('Session Approved'));
    assert.equal(sessionItem.command, 'frappe-vscode.revokeNotebookSession');
    assert.ok(contributed.has(sessionItem.command!));
    assert.ok(durationItem?.text.includes('245 ms'));

    const [unsetSiteItem] = buildNotebookCellStatusBarModel('frappe-vscode', undefined);
    assert.ok(unsetSiteItem.text.includes('Select Frappe Site'));
});

test('formatNotebookAsIpynb and formatNotebookAsPython emit clean source-only exports without outputs or secrets', () => {
    const cells = [
        { id: 'c1', language: 'markdown' as const, source: '# Heading\nLine 2' },
        { id: 'c2', language: 'python' as const, source: 'import frappe\nfrappe.get_list("ToDo")' },
    ];

    const ipynbText = formatNotebookAsIpynb(cells);
    const ipynb = JSON.parse(ipynbText) as {
        nbformat: number;
        nbformat_minor: number;
        cells: Array<{
            id: string;
            cell_type: string;
            outputs?: unknown[];
            execution_count?: unknown;
            source: string[];
        }>;
    };
    assert.equal(ipynb.nbformat, 4);
    assert.equal(ipynb.nbformat_minor, 5);
    assert.equal(ipynb.cells.length, 2);
    assert.equal(ipynb.cells[0].cell_type, 'markdown');
    assert.equal(ipynb.cells[1].cell_type, 'code');
    assert.deepEqual(ipynb.cells[1].outputs, []);
    assert.equal(ipynb.cells[1].execution_count, null);
    assert.equal(ipynb.cells[1].source.join(''), 'import frappe\nfrappe.get_list("ToDo")');

    const py = formatNotebookAsPython(cells);
    assert.ok(py.includes('# %% [markdown]'));
    assert.ok(py.includes('# # Heading'));
    assert.ok(py.includes('# Line 2'));
    assert.ok(py.includes('# %%'));
    assert.ok(py.includes('frappe.get_list("ToDo")'));
    assert.ok(!py.includes('dev.local'));
});

test('ISOLATED_CELL_HARNESS round-trips through python3 into Table output with redacted secrets', () => {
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
        const processor = new NotebookOutputStreamProcessor();
        processor.push(res.stdout);
        processor.flush();
        const outputs = buildStructuredNotebookOutputs(processor.getParsed(), 'succeeded', processor.omittedBytes);
        assert.equal(outputs.length, 2);
        assert.equal(outputs[0].kind, NotebookOutputKind.Stdout);
        assert.equal(outputs[1].kind, NotebookOutputKind.Table);
        if (outputs[1].kind === NotebookOutputKind.Table) {
            assert.ok(outputs[1].markdown.includes('| name | status | api_secret |'));
            assert.ok(outputs[1].markdown.includes('TD-1'));
            assert.ok(!outputs[1].markdown.includes('shh_secret'));
            assert.ok(!JSON.stringify(outputs[1].table).includes('shh_secret'));
            assert.ok(JSON.stringify(outputs[1].table).includes('<redacted>'));
        }
    } finally {
        fs.rmSync(tmpDir, { recursive: true, force: true });
    }
});

test('Python harness row/byte limits stay in exact parity with tablePayload.ts constants', async () => {
    const { MAX_NOTEBOOK_PAYLOAD_BYTES, MAX_NOTEBOOK_TABLE_ROWS } = await import('../../src/notebook/tablePayload.ts');
    assert.ok(
        ISOLATED_CELL_HARNESS.includes(`_MAX_ROWS = ${MAX_NOTEBOOK_TABLE_ROWS}`),
        'Python _MAX_ROWS must match MAX_NOTEBOOK_TABLE_ROWS',
    );
    assert.ok(
        ISOLATED_CELL_HARNESS.includes(`_MAX_BYTES = ${MAX_NOTEBOOK_PAYLOAD_BYTES}`),
        'Python _MAX_BYTES must match MAX_NOTEBOOK_PAYLOAD_BYTES',
    );
});

test('NotebookOutputStreamProcessor handles CRLF, missing trailing newline, and stdout overflow without losing table envelopes', () => {
    const processor = new NotebookOutputStreamProcessor({ maxStdoutBytes: 128 });
    const hugeStdout = `${'noisy line '.repeat(40)}\r\n`;
    const tableEnv = JSON.stringify({
        kind: 'table',
        table: {
            version: 1,
            shape: 'records',
            columns: [{ name: 'ok', inferredType: 'boolean' }],
            rows: [[true]],
            totalRows: 1,
            truncated: false,
        },
    });
    processor.push(`${hugeStdout}${FRAPPE_NB_RESULT_MARKER}${tableEnv}`);
    processor.flush();

    assert.ok(processor.omittedBytes > 0, 'Overflowing stdout must track omitted bytes');
    const parsed = processor.getParsed();
    assert.equal(parsed.results.length, 1, 'Structured table envelope must survive stdout ring eviction');
    const outputs = buildStructuredNotebookOutputs(parsed, 'succeeded', processor.omittedBytes);
    assert.ok(outputs.some((o) => o.kind === NotebookOutputKind.Table));
    assert.ok(
        outputs.some((o) => o.kind === NotebookOutputKind.Table && o.markdown.includes('earlier byte(s) omitted')),
    );
});

test('executeNotebookCellWithConfirmation covers empty context, context race abort, cancel before/during run, thrown runCell, and preview cap', async () => {
    const emptyRes = await executeNotebookCellWithConfirmation(
        { hostId: 'local', benchRoot: '', site: 'dev.local', cellId: 'c1', source: '1' },
        {
            isWorkspaceTrusted: () => true,
            confirmTier2: async () => true,
            runCell: async () => ({ exitCode: 0, output: '' }),
        },
    );
    assert.equal(emptyRes.status, 'rejected');

    let capturedPreview = '';
    const longSource = `token=secret_preview_val ${'x'.repeat(700)}`;
    const raceRes = await executeNotebookCellWithConfirmation(
        { hostId: 'local', benchRoot: '/bench', site: 'dev.local', cellId: 'c1', source: longSource },
        {
            isWorkspaceTrusted: () => true,
            confirmTier2: async (ctx) => {
                capturedPreview = ctx.redactedSourcePreview;
                return true;
            },
            isContextUnchanged: () => false,
            runCell: async () => ({ exitCode: 0, output: '' }),
        },
    );
    assert.equal(raceRes.status, 'rejected');
    assert.ok(!capturedPreview.includes('secret_preview_val'), 'Preview must redact secrets');
    assert.ok(capturedPreview.includes('truncated'), 'Long preview must truncate at 500 chars');

    const preCancelled = new AbortController();
    preCancelled.abort();
    let ranPre = false;
    const preRes = await executeNotebookCellWithConfirmation(
        { hostId: 'local', benchRoot: '/bench', site: 'dev.local', cellId: 'c1', source: '1' },
        {
            isWorkspaceTrusted: () => true,
            hasSessionApproval: () => true,
            confirmTier2: async () => true,
            runCell: async () => {
                ranPre = true;
                return { exitCode: 0, output: '' };
            },
        },
        preCancelled.signal,
    );
    assert.equal(preRes.status, 'cancelled');
    assert.equal(ranPre, false);

    const midController = new AbortController();
    const midRes = await executeNotebookCellWithConfirmation(
        { hostId: 'local', benchRoot: '/bench', site: 'dev.local', cellId: 'c1', source: '1' },
        {
            isWorkspaceTrusted: () => true,
            hasSessionApproval: () => true,
            confirmTier2: async () => true,
            runCell: async (_req, sig) => {
                midController.abort();
                assert.equal(sig.aborted, true);
                return { exitCode: null, output: 'partial output' };
            },
        },
        midController.signal,
    );
    assert.equal(midRes.status, 'cancelled');

    const throwRes = await executeNotebookCellWithConfirmation(
        { hostId: 'local', benchRoot: '/bench', site: 'dev.local', cellId: 'c1', source: '1' },
        {
            isWorkspaceTrusted: () => true,
            hasSessionApproval: () => true,
            confirmTier2: async () => true,
            runCell: async () => {
                throw new Error('spawn failed token=leak999');
            },
        },
    );
    assert.equal(throwRes.status, 'failed');
    assert.ok(!throwRes.output.includes('leak999'));
});

test('NotebookSessionApprovalStore scopes by hostId and benchRoot, ignores blank keys, refreshes TTL, and supports revokeAll', () => {
    let now = 5_000;
    const store = new NotebookSessionApprovalStore(10_000, () => now);
    store.grant({ notebookUri: '', hostId: 'local', benchRoot: '/b', site: 's' });
    store.grant({ notebookUri: 'file:///a', hostId: 'local', benchRoot: '/b', site: '' });
    const base = { notebookUri: 'file:///a', hostId: 'local', benchRoot: '/bench-1', site: 's1.local' };
    store.grant(base);
    assert.equal(store.getRemainingMs({ ...base, hostId: 'ssh-remote+box' }), 0);
    assert.equal(store.getRemainingMs({ ...base, benchRoot: '/bench-2' }), 0);
    now += 6_000;
    assert.equal(store.getRemainingMs(base), 4_000);
    store.grant(base);
    assert.equal(store.getRemainingMs(base), 10_000);
    store.revokeAll();
    assert.equal(store.getRemainingMs(base), 0);
});

test('status bar formats sub-second, short-second, and long-second durations and exports handle empty notebooks cleanly', () => {
    const [, , d1] = buildNotebookCellStatusBarModel('frappe-vscode', 'dev.local', { lastDurationMs: 0 });
    assert.ok(d1?.text.includes('0 ms'));
    const [, , d2] = buildNotebookCellStatusBarModel('frappe-vscode', 'dev.local', { lastDurationMs: 2_345 });
    assert.ok(d2?.text.includes('2.35 s'));
    const [, , d3] = buildNotebookCellStatusBarModel('frappe-vscode', 'dev.local', { lastDurationMs: 12_400 });
    assert.ok(d3?.text.includes('12.4 s'));

    const emptyIpynb = JSON.parse(formatNotebookAsIpynb([])) as { cells: unknown[]; nbformat: number };
    assert.equal(emptyIpynb.nbformat, 4);
    assert.deepEqual(emptyIpynb.cells, []);

    const pyBlankLine = formatNotebookAsPython([
        { id: 'c1', language: 'markdown', source: 'Line 1\n\nLine 3' },
        { id: 'c2', language: 'python', source: '' },
    ]);
    assert.ok(pyBlankLine.includes('# Line 1\n#\n# Line 3'));
    assert.ok(pyBlankLine.includes('# %%\n'));

    const cancelWithStdout = buildStructuredNotebookOutputs(
        parseIsolatedCellOutput('before cancel'),
        'cancelled',
        256,
        'Cancelled by user.',
    );
    assert.equal(cancelWithStdout.length, 2);
    assert.equal(cancelWithStdout[1].kind, NotebookOutputKind.Stderr);

    const errWithOmitted = buildStructuredNotebookOutputs(
        parseIsolatedCellOutput(
            `${FRAPPE_NB_ERROR_MARKER}${JSON.stringify({ name: 'RuntimeError', message: 'boom', stack: 'tb' })}`,
        ),
        'failed',
        128,
    );
    assert.ok(
        errWithOmitted[0].kind === NotebookOutputKind.Error &&
            errWithOmitted[0].stack.includes('128 earlier byte(s) omitted'),
    );
});

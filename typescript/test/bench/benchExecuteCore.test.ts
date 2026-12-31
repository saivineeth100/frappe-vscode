import assert from 'node:assert/strict';
import test from 'node:test';
import {
    CallableParamKind,
    MANUAL_ARGS_FIELD_NAME,
    buildApprovalInputFields,
    buildBenchExecuteArgv,
    extractExecutionErrorSummary,
    formatExecutionResponse,
    parseCallableParams,
    parseManualArgsInput,
    parseParamValueInput,
    toPythonLiteral,
} from '../../src/commands/benchExecuteCore.ts';

test('parseCallableParams validates CodeLens metadata and ignores malformed entries', () => {
    assert.deepEqual(parseCallableParams(undefined), []);
    assert.deepEqual(parseCallableParams('bad'), []);
    const parsed = parseCallableParams([
        {
            name: 'app_name',
            kind: 'positional_or_keyword',
            required: true,
            default: null,
            annotation: 'str',
        },
        { name: '', kind: 'positional_or_keyword', required: true },
        { name: 'bad_kind', kind: 'unknown_kind', required: false },
        {
            name: 'limit',
            kind: 'keyword_only',
            required: false,
            default: '10',
            annotation: 'int',
        },
    ]);
    assert.deepEqual(parsed, [
        {
            name: 'app_name',
            kind: CallableParamKind.PositionalOrKeyword,
            required: true,
            default: undefined,
            annotation: 'str',
        },
        {
            name: 'limit',
            kind: CallableParamKind.KeywordOnly,
            required: false,
            default: '10',
            annotation: 'int',
        },
    ]);
});

test('buildApprovalInputFields builds fields for parameterized, zero-arg, and manual modes', () => {
    assert.deepEqual(buildApprovalInputFields([]), []);

    const parameterized = buildApprovalInputFields([
        {
            name: 'app_name',
            kind: CallableParamKind.PositionalOrKeyword,
            required: true,
            annotation: 'str',
        },
        {
            name: 'limit',
            kind: CallableParamKind.KeywordOnly,
            required: false,
            default: '10',
            annotation: 'int',
        },
        {
            name: 'args',
            kind: CallableParamKind.VarPositional,
            required: false,
        },
        {
            name: 'kwargs',
            kind: CallableParamKind.VarKeyword,
            required: false,
        },
    ]);
    assert.equal(parameterized.length, 4);
    assert.equal(parameterized[0].name, 'app_name');
    assert.equal(parameterized[0].required, true);
    assert.match(parameterized[0].hint ?? '', /str/);
    assert.match(parameterized[0].hint ?? '', /required/i);
    assert.match(parameterized[1].placeholder ?? '', /10/);
    assert.match(parameterized[2].label, /\*args/);
    assert.match(parameterized[3].label, /\*\*kwargs/);

    const manual = buildApprovalInputFields(undefined);
    assert.equal(manual.length, 1);
    assert.equal(manual[0].name, MANUAL_ARGS_FIELD_NAME);
    assert.equal(manual[0].required, false);
});

test('parseParamValueInput handles str annotations, literals, JSON collections, and variadic validation', () => {
    const strParam = {
        name: 'app_name',
        kind: CallableParamKind.PositionalOrKeyword,
        required: true,
        annotation: 'str',
    };
    assert.deepEqual(parseParamValueInput('erpnext', strParam), { ok: true, value: 'erpnext' });
    assert.deepEqual(parseParamValueInput('123', strParam), { ok: true, value: '123' });
    assert.deepEqual(parseParamValueInput('"erpnext"', strParam), { ok: true, value: 'erpnext' });

    const anyParam = { name: 'val', kind: CallableParamKind.PositionalOrKeyword, required: false };
    assert.deepEqual(parseParamValueInput('42', anyParam), { ok: true, value: 42 });
    assert.deepEqual(parseParamValueInput('true', anyParam), { ok: true, value: true });
    assert.deepEqual(parseParamValueInput('True', anyParam), { ok: true, value: true });
    assert.deepEqual(parseParamValueInput('false', anyParam), { ok: true, value: false });
    assert.deepEqual(parseParamValueInput('False', anyParam), { ok: true, value: false });
    assert.deepEqual(parseParamValueInput('null', anyParam), { ok: true, value: null });
    assert.deepEqual(parseParamValueInput('None', anyParam), { ok: true, value: null });
    assert.deepEqual(parseParamValueInput('["a", 1]', anyParam), { ok: true, value: ['a', 1] });
    assert.deepEqual(parseParamValueInput('{"k": true}', anyParam), { ok: true, value: { k: true } });
    assert.deepEqual(parseParamValueInput('Sales Invoice', anyParam), { ok: true, value: 'Sales Invoice' });

    const varPos = { name: 'args', kind: CallableParamKind.VarPositional, required: false };
    assert.equal(parseParamValueInput('{"not": "array"}', varPos).ok, false);
    assert.deepEqual(parseParamValueInput('["a", 2]', varPos), { ok: true, value: ['a', 2] });

    const varKw = { name: 'kwargs', kind: CallableParamKind.VarKeyword, required: false };
    assert.equal(parseParamValueInput('["not", "dict"]', varKw).ok, false);
    assert.deepEqual(parseParamValueInput('{"k": 1}', varKw), { ok: true, value: { k: 1 } });
});

test('toPythonLiteral emits Python-compatible booleans, None, escaped strings, lists, and dicts', () => {
    assert.equal(toPythonLiteral(true), 'True');
    assert.equal(toPythonLiteral(false), 'False');
    assert.equal(toPythonLiteral(null), 'None');
    assert.equal(toPythonLiteral(42), '42');
    assert.equal(toPythonLiteral('erpnext'), '"erpnext"');
    assert.equal(toPythonLiteral(['a', true, null]), '["a", True, None]');
    assert.equal(
        toPythonLiteral({ app_name: 'erpnext', dry_run: false, nested: { ok: true } }),
        '{"app_name": "erpnext", "dry_run": False, "nested": {"ok": True}}',
    );
});

test('buildBenchExecuteArgv routes posonly/--args, kwargs/--kwargs, validation errors, and shell meta guards', () => {
    // Zero-arg callable
    assert.deepEqual(
        buildBenchExecuteArgv({
            site: 'site1.local',
            callable: 'demo_app.api.ping',
            params: [],
            values: {},
        }),
        { ok: true, argv: ['--site', 'site1.local', 'execute', 'demo_app.api.ping'] },
    );

    // Required kwarg
    assert.deepEqual(
        buildBenchExecuteArgv({
            site: 'site1.local',
            callable: 'frappe.apps.set_app_as_default',
            params: [
                { name: 'app_name', kind: CallableParamKind.PositionalOrKeyword, required: true, annotation: 'str' },
            ],
            values: { app_name: 'erpnext' },
        }),
        {
            ok: true,
            argv: [
                '--site',
                'site1.local',
                'execute',
                'frappe.apps.set_app_as_default',
                '--kwargs',
                '{"app_name": "erpnext"}',
            ],
        },
    );

    // Missing required parameter
    const missing = buildBenchExecuteArgv({
        site: 'site1.local',
        callable: 'frappe.apps.set_app_as_default',
        params: [{ name: 'app_name', kind: CallableParamKind.PositionalOrKeyword, required: true, annotation: 'str' }],
        values: { app_name: '   ' },
    });
    assert.equal(missing.ok, false);
    assert.match(missing.error ?? '', /app_name/);

    // Skipped earlier optional kwarg omits it cleanly
    assert.deepEqual(
        buildBenchExecuteArgv({
            site: 'site1.local',
            callable: 'demo_app.api.run',
            params: [
                { name: 'a', kind: CallableParamKind.PositionalOrKeyword, required: false, default: '1' },
                { name: 'b', kind: CallableParamKind.KeywordOnly, required: false, default: 'False' },
            ],
            values: { a: '', b: 'true' },
        }),
        {
            ok: true,
            argv: ['--site', 'site1.local', 'execute', 'demo_app.api.run', '--kwargs', '{"b": True}'],
        },
    );

    // Positional-only + keyword-only combination
    assert.deepEqual(
        buildBenchExecuteArgv({
            site: 'site1.local',
            callable: 'demo_app.api.pos_and_kw',
            params: [
                { name: 'x', kind: CallableParamKind.PositionalOnly, required: true },
                { name: 'flag', kind: CallableParamKind.KeywordOnly, required: false },
            ],
            values: { x: '10', flag: 'false' },
        }),
        {
            ok: true,
            argv: [
                '--site',
                'site1.local',
                'execute',
                'demo_app.api.pos_and_kw',
                '--args',
                '[10]',
                '--kwargs',
                '{"flag": False}',
            ],
        },
    );

    // Skipped optional posonly before provided posonly is rejected
    const skippedPosOnly = buildBenchExecuteArgv({
        site: 'site1.local',
        callable: 'demo_app.api.pos_gap',
        params: [
            { name: 'a', kind: CallableParamKind.PositionalOnly, required: false, default: '1' },
            { name: 'b', kind: CallableParamKind.PositionalOnly, required: false, default: '2' },
        ],
        values: { a: '', b: '99' },
    });
    assert.equal(skippedPosOnly.ok, false);
    assert.match(skippedPosOnly.error ?? '', /a/);

    // Disallowed shell metacharacter rejected via validateBenchArgv
    const badMeta = buildBenchExecuteArgv({
        site: 'site1.local',
        callable: 'frappe.apps.set_app_as_default',
        params: [{ name: 'app_name', kind: CallableParamKind.PositionalOrKeyword, required: true, annotation: 'str' }],
        values: { app_name: 'erpnext; rm -rf /' },
    });
    assert.equal(badMeta.ok, false);
    assert.match(badMeta.error ?? '', /metacharacters/i);
});

test('parseManualArgsInput handles blank, array, object, and invalid JSON', () => {
    assert.deepEqual(parseManualArgsInput('   '), { ok: true, extraArgv: [] });
    assert.deepEqual(parseManualArgsInput('["erpnext"]'), { ok: true, extraArgv: ['--args', '["erpnext"]'] });
    assert.deepEqual(parseManualArgsInput('{"enabled": true}'), {
        ok: true,
        extraArgv: ['--kwargs', '{"enabled": True}'],
    });
    assert.equal(parseManualArgsInput('not json').ok, false);
    assert.equal(parseManualArgsInput('"just-a-string"').ok, false);
});

test('extractExecutionErrorSummary extracts final exception line from Python tracebacks', () => {
    const traceback = [
        'Traceback (most recent call last):',
        '  File "/home/frappe/bench/apps/frappe/frappe/commands/utils.py", line 310, in execute',
        '    ret = frappe.get_attr(method)(*fn_args, **fn_kwargs)',
        "TypeError: set_app_as_default() missing 1 required positional argument: 'app_name'",
        '',
    ].join('\n');
    assert.equal(
        extractExecutionErrorSummary(traceback, 'Bench exited with code 1.'),
        "TypeError: set_app_as_default() missing 1 required positional argument: 'app_name'",
    );
    assert.equal(extractExecutionErrorSummary('', 'Bench exited with code 1.'), 'Bench exited with code 1.');
});

test('formatExecutionResponse formats empty output, JSON collections, and plain text', () => {
    assert.deepEqual(formatExecutionResponse('   \n  '), {
        text: '',
        isEmpty: true,
        wasPrettyPrinted: false,
    });
    const pretty = formatExecutionResponse('{"ok":true,"count":2}');
    assert.equal(pretty.isEmpty, false);
    assert.equal(pretty.wasPrettyPrinted, true);
    assert.ok(pretty.text.includes('\n  "ok": true'));

    const plain = formatExecutionResponse('pong\n');
    assert.deepEqual(plain, {
        text: 'pong',
        isEmpty: false,
        wasPrettyPrinted: false,
    });
});

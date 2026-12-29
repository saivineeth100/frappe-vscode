import assert from 'node:assert/strict';
import test from 'node:test';
import { ApprovalInputKind } from '../../src/common/approvalPromptCore.ts';
import {
    CLICK_HELP_FIELD_NAME,
    CLICK_PREFIX_FIELD_NAME,
    CLICK_SITE_FIELD_NAME,
    CLICK_USE_SITE_FIELD_NAME,
    CLICK_VERSION_FIELD_NAME,
    buildBenchCustomCommandArgv,
    buildClickApprovalInputFields,
    parseClickCommandSpec,
    redactCustomCommandOutput,
} from '../../src/commands/benchCustomCommandCore.ts';

function makeRawSpec(overrides: Record<string, unknown> = {}) {
    return {
        func_name: 'deploy',
        name: 'deploy',
        kind: 'command',
        command_path: ['deploy'],
        lineno: 1,
        end_lineno: 10,
        params: [],
        help: 'Deploy app',
        is_exported: true,
        has_commands_list: true,
        is_subcommand: false,
        parent_group_external: false,
        uses_site_context: false,
        has_help_option: true,
        help_flags: ['--help'],
        has_version_option: false,
        version_flags: ['--version'],
        ...overrides,
    };
}

test('parseClickCommandSpec validates defensively and rejects malformed specs', () => {
    assert.equal(parseClickCommandSpec(null), undefined);
    assert.equal(parseClickCommandSpec({ name: '' }), undefined);
    const parsed = parseClickCommandSpec(
        makeRawSpec({
            command_path: ['tools', 'set-flags'],
            params: [
                {
                    name: 'state',
                    kind: 'argument',
                    param_decls: ['state'],
                    type_spec: { kind: 'choice', choices: ['on', 'off'], case_sensitive: true },
                    required: true,
                },
                { name: 'bad', kind: 'unknown_kind' },
            ],
        }),
    );
    assert.ok(parsed);
    assert.deepEqual(parsed.commandPath, ['tools', 'set-flags']);
    assert.equal(parsed.params.length, 1);
    assert.deepEqual(parsed.params[0].typeSpec.choices, ['on', 'off']);
});

test('buildClickApprovalInputFields maps all Click parameter kinds and types to native controls', () => {
    const spec = parseClickCommandSpec(
        makeRawSpec({
            uses_site_context: true,
            parent_group_external: true,
            parent_group_name: 'site_commands',
            has_version_option: true,
            params: [
                {
                    name: 'state',
                    kind: 'argument',
                    param_decls: ['state'],
                    type_spec: { kind: 'choice', choices: ['on', 'off'] },
                    required: true,
                },
                {
                    name: 'dry_run',
                    kind: 'option',
                    param_decls: ['--dry-run/--no-dry-run'],
                    primary_flag: '--dry-run',
                    secondary_flag: '--no-dry-run',
                    is_flag: true,
                    default: 'True',
                },
                {
                    name: 'transform',
                    kind: 'option',
                    param_decls: ['--upper'],
                    primary_flag: '--upper',
                    is_flag: true,
                    flag_value: 'upper',
                },
                {
                    name: 'transform',
                    kind: 'option',
                    param_decls: ['--lower'],
                    primary_flag: '--lower',
                    is_flag: true,
                    flag_value: 'lower',
                },
                {
                    name: 'verbose',
                    kind: 'option',
                    param_decls: ['-v', '--verbose'],
                    primary_flag: '--verbose',
                    short_flags: ['-v'],
                    count: true,
                },
                {
                    name: 'tag',
                    kind: 'option',
                    param_decls: ['--tag'],
                    primary_flag: '--tag',
                    multiple: true,
                },
                {
                    name: 'workers',
                    kind: 'option',
                    param_decls: ['--workers'],
                    primary_flag: '--workers',
                    type_spec: { kind: 'int_range', min_value: 1, max_value: 8 },
                },
                {
                    name: 'db_pass',
                    kind: 'password_option',
                    param_decls: ['--db-pass'],
                    primary_flag: '--db-pass',
                    hide_input: true,
                    prompt: true,
                    confirmation_prompt: true,
                },
                {
                    name: 'yes',
                    kind: 'confirmation_option',
                    param_decls: ['--yes'],
                    primary_flag: '--yes',
                    is_flag: true,
                },
            ],
        }),
    )!;

    const fields = buildClickApprovalInputFields(spec, 'site1.local');
    const byName = new Map(fields.map((f) => [f.name, f]));

    assert.equal(byName.get(CLICK_USE_SITE_FIELD_NAME)?.checked, true);
    assert.equal(byName.get(CLICK_SITE_FIELD_NAME)?.value, 'site1.local');
    assert.equal(byName.get(CLICK_PREFIX_FIELD_NAME)?.value, 'site_commands');
    assert.equal(byName.get(CLICK_HELP_FIELD_NAME)?.kind, ApprovalInputKind.Checkbox);
    assert.equal(byName.get(CLICK_VERSION_FIELD_NAME)?.kind, ApprovalInputKind.Checkbox);
    assert.equal(byName.get('state')?.kind, ApprovalInputKind.Select);
    assert.equal(byName.get('dry_run')?.kind, ApprovalInputKind.Checkbox);
    assert.equal(byName.get('dry_run')?.checked, true);
    // Mutually-exclusive flag_value options collapse into one select dropdown
    assert.equal(byName.get('transform')?.kind, ApprovalInputKind.Select);
    assert.deepEqual(
        byName.get('transform')?.options?.map((o) => o.value),
        ['--upper', '--lower'],
    );
    assert.equal(byName.get('verbose')?.kind, ApprovalInputKind.Number);
    assert.equal(byName.get('tag')?.kind, ApprovalInputKind.Textarea);
    assert.equal(byName.get('workers')?.min, 1);
    assert.equal(byName.get('workers')?.max, 8);
    assert.equal(byName.get('db_pass')?.kind, ApprovalInputKind.Password);
    assert.equal(byName.get('db_pass__confirm')?.kind, ApprovalInputKind.Password);
    assert.equal(byName.get('yes')?.kind, ApprovalInputKind.Checkbox);
    assert.equal(byName.get('yes')?.checked, false);
});

test('buildBenchCustomCommandArgv handles --help, --version, site, flags, count, multiple, nargs, tuple, and -- separator', () => {
    const spec = parseClickCommandSpec(
        makeRawSpec({
            command_path: ['tools', 'sync'],
            has_version_option: true,
            params: [
                { name: 'target', kind: 'argument', param_decls: ['target'], required: true },
                {
                    name: 'dry_run',
                    kind: 'option',
                    param_decls: ['--dry-run/--no-dry-run'],
                    primary_flag: '--dry-run',
                    secondary_flag: '--no-dry-run',
                    is_flag: true,
                },
                {
                    name: 'upper',
                    kind: 'option',
                    param_decls: ['--upper'],
                    primary_flag: '--upper',
                    is_flag: true,
                    flag_value: 'upper',
                },
                {
                    name: 'verbose',
                    kind: 'option',
                    param_decls: ['-v', '--verbose'],
                    primary_flag: '--verbose',
                    count: true,
                },
                { name: 'tag', kind: 'option', param_decls: ['--tag'], primary_flag: '--tag', multiple: true },
                {
                    name: 'pair',
                    kind: 'option',
                    param_decls: ['--pair'],
                    primary_flag: '--pair',
                    nargs: 2,
                    type_spec: { kind: 'tuple', tuple_types: [{ kind: 'string' }, { kind: 'int' }] },
                },
                {
                    name: 'workers',
                    kind: 'option',
                    param_decls: ['--workers'],
                    primary_flag: '--workers',
                    type_spec: { kind: 'int_range', min_value: 1, max_value: 4, max_open: true, clamp: false },
                },
            ],
        }),
    )!;

    // --help ignores required arguments
    const helpRes = buildBenchCustomCommandArgv({
        spec,
        activeSite: 'site1.local',
        values: { [CLICK_HELP_FIELD_NAME]: 'true' },
        mode: 'dialog',
    });
    assert.equal(helpRes.ok, true);
    assert.deepEqual(helpRes.ok && helpRes.argv, ['tools', 'sync', '--help']);

    // --version ignores required arguments
    const verRes = buildBenchCustomCommandArgv({
        spec,
        activeSite: 'site1.local',
        values: { [CLICK_VERSION_FIELD_NAME]: 'true' },
        mode: 'dialog',
    });
    assert.equal(verRes.ok, true);
    assert.deepEqual(verRes.ok && verRes.argv, ['tools', 'sync', '--version']);

    // Open upper bound rejects workers=4
    const badRange = buildBenchCustomCommandArgv({
        spec,
        activeSite: 'site1.local',
        values: { target: 'all', workers: '4' },
        mode: 'dialog',
    });
    assert.equal(badRange.ok, false);
    assert.match(!badRange.ok ? badRange.error : '', /< 4/);

    // Full valid invocation with dash-prefixed positional arg using `--`
    const okRes = buildBenchCustomCommandArgv({
        spec,
        activeSite: 'site1.local',
        values: {
            [CLICK_USE_SITE_FIELD_NAME]: 'true',
            [CLICK_SITE_FIELD_NAME]: 'site1.local',
            target: '-dash-arg',
            dry_run: 'false',
            verbose: '3',
            tag: 'alpha\nbeta',
            pair: 'host 8000',
            workers: '3',
        },
        mode: 'dialog',
    });
    assert.equal(okRes.ok, true);
    assert.deepEqual(okRes.ok && okRes.argv, [
        '--site',
        'site1.local',
        'tools',
        'sync',
        '--no-dry-run',
        '--verbose',
        '--verbose',
        '--verbose',
        '--tag',
        'alpha',
        '--tag',
        'beta',
        '--pair',
        'host',
        '8000',
        '--workers',
        '3',
        '--',
        '-dash-arg',
    ]);
});

test('buildBenchCustomCommandArgv validates passwords, redacts dialog preview/output, and omits secrets in terminal mode', () => {
    const spec = parseClickCommandSpec(
        makeRawSpec({
            params: [
                {
                    name: 'db_pass',
                    kind: 'password_option',
                    param_decls: ['--db-pass'],
                    primary_flag: '--db-pass',
                    hide_input: true,
                    prompt: true,
                    confirmation_prompt: true,
                },
            ],
        }),
    )!;

    // Confirmation mismatch rejected in dialog mode
    const mismatch = buildBenchCustomCommandArgv({
        spec,
        activeSite: 'site1.local',
        values: { db_pass: 'secret123', db_pass__confirm: 'other' },
        mode: 'dialog',
    });
    assert.equal(mismatch.ok, false);
    assert.match(!mismatch.ok ? mismatch.error : '', /do not match/i);

    // Dialog mode includes secret in argv but redacts preview and secretValues
    const dialogRes = buildBenchCustomCommandArgv({
        spec,
        activeSite: 'site1.local',
        values: { db_pass: 's3cr3tValue', db_pass__confirm: 's3cr3tValue' },
        mode: 'dialog',
    });
    assert.equal(dialogRes.ok, true);
    if (dialogRes.ok) {
        assert.deepEqual(dialogRes.argv, ['deploy', '--db-pass', 's3cr3tValue']);
        assert.ok(!dialogRes.redactedPreview.includes('s3cr3tValue'));
        assert.ok(dialogRes.redactedPreview.includes('[REDACTED]'));
        assert.equal(
            redactCustomCommandOutput('Using s3cr3tValue now', dialogRes.secretValues),
            'Using [REDACTED] now',
        );
    }

    // Terminal mode omits password flags entirely so Click prompts interactively in TTY
    const termRes = buildBenchCustomCommandArgv({
        spec,
        activeSite: 'site1.local',
        values: { db_pass: 's3cr3tValue', db_pass__confirm: 's3cr3tValue' },
        mode: 'terminal',
    });
    assert.equal(termRes.ok, true);
    if (termRes.ok) {
        assert.deepEqual(termRes.argv, ['deploy']);
        assert.deepEqual(termRes.omittedSecretFlags, ['--db-pass']);
    }
});

test('buildBenchCustomCommandArgv rejects shell metacharacters and validates UUID / Tuple arity', () => {
    const spec = parseClickCommandSpec(
        makeRawSpec({
            params: [
                { name: 'id', kind: 'argument', param_decls: ['id'], type_spec: { kind: 'uuid' }, required: true },
                { name: 'pair', kind: 'option', param_decls: ['--pair'], primary_flag: '--pair', nargs: 2 },
            ],
        }),
    )!;

    const badUuid = buildBenchCustomCommandArgv({
        spec,
        activeSite: 'site1.local',
        values: { id: 'not-a-uuid' },
        mode: 'dialog',
    });
    assert.equal(badUuid.ok, false);

    const badNargs = buildBenchCustomCommandArgv({
        spec,
        activeSite: 'site1.local',
        values: { id: '550e8400-e29b-41d4-a716-446655440000', pair: 'onlyone' },
        mode: 'dialog',
    });
    assert.equal(badNargs.ok, false);

    const badMeta = buildBenchCustomCommandArgv({
        spec,
        activeSite: 'site1.local',
        values: { id: '550e8400-e29b-41d4-a716-446655440000', pair: 'a;b c' },
        mode: 'dialog',
    });
    assert.equal(badMeta.ok, false);
});

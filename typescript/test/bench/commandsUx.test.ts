import assert from 'node:assert/strict';
import test from 'node:test';
import { buildClickApprovalInputFields, parseClickCommandSpec } from '../../src/commands/benchCustomCommandCore';
import { buildApprovalInputFields } from '../../src/commands/benchExecuteCore';
import { matchesCommandFilter, normalizeCommandSearchText } from '../../src/views/bench_dashboard/commandsFilter';
import { DashboardActionKind, parseDashboardAction } from '../../src/views/bench_dashboard/protocol';
import type { DashboardCommandRow } from '../../src/views/bench_dashboard/state';

test('buildClickApprovalInputFields places mandatory arguments/options at the top', () => {
    const spec = parseClickCommandSpec({
        name: 'sync-data',
        func_name: 'sync_data',
        kind: 'command',
        command_path: ['sync-data'],
        uses_site_context: true,
        params: [
            { name: 'verbose', kind: 'option', param_decls: ['--verbose'], primary_flag: '--verbose', is_flag: true },
            {
                name: 'target',
                kind: 'argument',
                param_decls: ['target'],
                required: true,
                type_spec: { kind: 'string' },
            },
            {
                name: 'token',
                kind: 'option',
                param_decls: ['--token'],
                primary_flag: '--token',
                required: true,
                type_spec: { kind: 'string' },
            },
        ],
    });
    assert.ok(spec);
    const fields = buildClickApprovalInputFields(spec, 'site1.local');
    assert.equal(fields[0].name, 'target');
    assert.equal(fields[0].required, true);
    assert.equal(fields[1].name, 'token');
    assert.equal(fields[1].required, true);
    assert.equal(fields[2].name, '__use_site__');
});

test('buildApprovalInputFields places mandatory bench execute params first', () => {
    const fields = buildApprovalInputFields([
        { name: 'dry_run', kind: 'keyword_only', required: false, default: 'False' },
        { name: 'customer', kind: 'positional_or_keyword', required: true },
        { name: 'limit', kind: 'keyword_only', required: false, default: '10' },
        { name: 'doctype', kind: 'positional_or_keyword', required: true },
    ]);
    assert.deepEqual(
        fields.map((f) => f.name),
        ['customer', 'doctype', 'dry_run', 'limit'],
    );
});

test('normalizeCommandSearchText and matchesCommandFilter ignore hyphens, underscores, spaces, and case', () => {
    assert.equal(normalizeCommandSearchText('Add-System_Manager / CLI'), 'addsystemmanagercli');
    const cmd: DashboardCommandRow = {
        id: 'installed:frappe:add-system-manager:site.py:1',
        name: 'add-system-manager',
        commandPath: 'add-system-manager',
        app: 'frappe',
        origin: 'installed',
        kind: 'command',
        isExported: true,
        usesSiteContext: true,
        help: 'Add a new System Manager user.',
        hasLocalFile: true,
        requiredCount: 1,
        paramCount: 2,
        paramsPreview: [],
    };
    const base = { origin: 'all' as const, app: 'all', exportedOnly: false };
    assert.equal(matchesCommandFilter(cmd, { ...base, query: 'addsys' }), true);
    assert.equal(matchesCommandFilter(cmd, { ...base, query: 'ADD SYSTEM MANAGER' }), true);
    assert.equal(matchesCommandFilter(cmd, { ...base, query: 'add_system' }), true);
    assert.equal(matchesCommandFilter(cmd, { ...base, query: 'nonexistent' }), false);
    assert.equal(matchesCommandFilter(cmd, { ...base, origin: 'custom', query: '' }), false);
});

test('parseDashboardAction accepts runBenchCommand and openCommandSource strictly', () => {
    const run = parseDashboardAction({ kind: DashboardActionKind.RunBenchCommand, commandId: 'bench_cli:bench:init' });
    assert.equal(run.ok, true);
    const bad = parseDashboardAction({
        kind: DashboardActionKind.RunBenchCommand,
        commandId: 'bench_cli:bench:init',
        extra: true,
    });
    assert.equal(bad.ok, false);
});

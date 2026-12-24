import test from 'node:test';
import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as path from 'node:path';
import { readDiagnosticSettings } from '../../src/diagnostics/settings.ts';

test('readDiagnosticSettings extracts exact 5 diagnostic keys with safe defaults', () => {
    const store: Record<string, unknown> = {
        'diagnostics.enabled': false,
        'diagnostics.rules': { 'FR-UX-001': 'off' },
        'diagnostics.suppressions': [{ rule: 'FR-PF-001', path: 'tests/**' }],
        'diagnostics.apps': { my_app: { enabled: true } },
        'diagnostics.sites': { 'site1.local': { enabled: true } },
        'unrelated.secret': 'must-not-appear',
    };

    const { snapshot: snap, issues } = readDiagnosticSettings({
        get<T>(section: string, defaultValue: T): T {
            return (section in store ? store[section] : defaultValue) as T;
        },
    });

    assert.equal(issues.length, 0);
    assert.equal(snap.enabled, false);
    assert.deepEqual(snap.rules, { 'FR-UX-001': 'off' });
    assert.equal(snap.suppressions.length, 1);
    assert.deepEqual(snap.apps, { my_app: { enabled: true } });
    assert.deepEqual(snap.sites, { 'site1.local': { enabled: true } });
    assert.deepEqual(Object.keys(snap).sort(), ['apps', 'enabled', 'rules', 'sites', 'suppressions']);
});

test('readDiagnosticSettings reports typed issues for malformed settings instead of silent coercion', () => {
    const store: Record<string, unknown> = {
        'diagnostics.enabled': 'yes',
        'diagnostics.rules': ['not-an-object'],
        'diagnostics.suppressions': { not: 'an-array' },
        'diagnostics.apps': null,
        'diagnostics.sites': 42,
    };

    const { snapshot: snap, issues } = readDiagnosticSettings({
        get<T>(section: string, defaultValue: T): T {
            return (section in store ? store[section] : defaultValue) as T;
        },
    });

    assert.equal(snap.enabled, true);
    assert.deepEqual(snap.rules, {});
    assert.deepEqual(snap.suppressions, []);
    assert.deepEqual(snap.apps, {});
    assert.deepEqual(snap.sites, {});
    assert.equal(issues.length, 5);
    assert.deepEqual(
        issues.map((i) => i.key).sort(),
        [
            'diagnostics.apps',
            'diagnostics.enabled',
            'diagnostics.rules',
            'diagnostics.sites',
            'diagnostics.suppressions',
        ]
    );
});

test('package.json contributes all 5 diagnostic settings and diagnostic + cache commands', () => {
    const pkgPath = path.resolve(process.cwd(), 'package.json');
    const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf-8')) as {
        contributes: {
            configuration: { properties: Record<string, unknown> };
            commands: { command: string }[];
        };
    };

    const props = pkg.contributes.configuration.properties;
    for (const key of [
        'frappe-vscode.diagnostics.enabled',
        'frappe-vscode.diagnostics.rules',
        'frappe-vscode.diagnostics.suppressions',
        'frappe-vscode.diagnostics.apps',
        'frappe-vscode.diagnostics.sites',
    ]) {
        assert.ok(key in props, `Missing setting ${key} in package.json`);
    }

    const commandIds = new Set(pkg.contributes.commands.map((c) => c.command));
    for (const cmd of [
        'frappe-vscode.applyDiagnosticAction',
        'frappe-vscode.fixAllDiagnostics',
        'frappe-vscode.validateWorkspace',
        'frappe-vscode.cancelWorkspaceValidation',
        'frappe-vscode.reindexBench',
        'frappe-vscode.clearDiagnosticCache',
        'frappe-vscode.showIndexStatistics',
    ]) {
        assert.ok(commandIds.has(cmd), `Missing command ${cmd} in package.json`);
    }
});

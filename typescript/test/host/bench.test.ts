import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';
import test from 'node:test';
import {
    buildBackupArgv,
    buildRestoreArgv,
    listSiteBackupArtifacts,
    validateClonePlan,
    verifyBackupArtifact,
} from '../../src/commands/backup_commands.ts';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { renderBenchDashboardHtml, type BenchDashboardState } from '../../src/views/bench_dashboard_html.ts';
import { BenchDashboardApp } from '../../webview/bench-dashboard/App.tsx';

test('backup_commands builds safe argv, lists/verifies artifacts with SHA-256, and rejects traversal/self-clone (F075)', () => {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-backup-'));
    try {
        const backupsDir = path.join(tmp, 'sites', 'site1.local', 'private', 'backups');
        fs.mkdirSync(backupsDir, { recursive: true });
        const dbFile = path.join(backupsDir, '20261224_120000-site1_local-database.sql.gz');
        const cfgFile = path.join(backupsDir, '20261224_120000-site1_local-site_config_backup.json');
        fs.writeFileSync(dbFile, 'fake-gzip-db-bytes');
        fs.writeFileSync(cfgFile, '{"db_name":"site1"}');

        assert.deepEqual(buildBackupArgv({ site: 'site1.local', withFiles: false }), [
            '--site',
            'site1.local',
            'backup',
        ]);
        assert.deepEqual(buildBackupArgv({ site: 'site1.local', withFiles: true }), [
            '--site',
            'site1.local',
            'backup',
            '--with-files',
        ]);

        const artifacts = listSiteBackupArtifacts(tmp, 'site1.local');
        assert.equal(artifacts.length, 1);
        assert.equal(artifacts[0].hasFiles, false);

        const verified = verifyBackupArtifact(tmp, 'site1.local', dbFile);
        assert.equal(verified.ok, true);
        assert.equal(verified.sha256?.length, 64);

        // Reject path traversal outside authorized backups dir
        const escaped = verifyBackupArtifact(tmp, 'site1.local', path.join(tmp, 'sites', 'common_site_config.json'));
        assert.equal(escaped.ok, false);

        assert.deepEqual(buildRestoreArgv({ targetSite: 'staging.local', dbBackupPath: dbFile }), [
            '--site',
            'staging.local',
            'restore',
            dbFile,
        ]);

        // Clone plan refuses cloning source onto itself
        const selfClone = validateClonePlan({
            sourceSite: 'site1.local',
            targetSite: 'site1.local',
            dbBackupPath: dbFile,
        });
        assert.equal(selfClone.ok, false);

        const validClone = validateClonePlan({
            sourceSite: 'site1.local',
            targetSite: 'clone.local',
            dbBackupPath: dbFile,
        });
        assert.equal(validClone.ok, true);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('renderBenchDashboardHtml renders strict CSP, escaped untrusted text, accessible tabs, and distinct states (F010)', () => {
    const state: BenchDashboardState = {
        viewState: 'ready',
        generation: 3,
        benchRoot: '/benches/<script>evil()</script>',
        activeSite: 'site1.local',
        cliDefaultSite: 'site1.local',
        availableSites: ['site1.local'],
        processes: [],
        apps: [{ name: 'frappe', installedOnSite: true }],
        healthChecks: [{ id: 'python', label: 'Python Interpreter', status: 'healthy', detail: 'Python 3.12.4' }],
    };

    const html = renderBenchDashboardHtml(
        state,
        {
            csp: "default-src 'none'; script-src 'nonce-abc123'",
            nonce: 'abc123',
        },
        {
            scriptUri: 'vscode-webview://1/bench-dashboard.js',
            styleUri: 'vscode-webview://1/bench-dashboard.css',
        },
    );
    assert.ok(html.includes('Content-Security-Policy'));
    assert.ok(html.includes('nonce="abc123"'));
    assert.ok(!html.includes('<script>evil()</script>'));
    assert.ok(html.includes('&lt;script&gt;evil()&lt;/script&gt;'));

    const appMarkup = renderToStaticMarkup(React.createElement(BenchDashboardApp, { state, onAction: () => {} }));
    assert.ok(appMarkup.includes('role="tablist"'));
    assert.ok(!appMarkup.includes('<script>evil()</script>'));
    assert.ok(appMarkup.includes('&lt;script&gt;evil()&lt;/script&gt;'));
});

test('package.json contributes cohesive Plan 07 Bench/Site/App/Dashboard commands and settings', () => {
    const pkgPath = path.resolve(process.cwd(), 'package.json');
    const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf-8')) as {
        contributes: {
            commands: Array<{ command: string }>;
            configuration: { properties: Record<string, unknown> };
        };
    };

    const commandIds = new Set(pkg.contributes.commands.map((c) => c.command));
    for (const cmd of [
        'frappe-vscode.showBenchDashboard',
        'frappe-vscode.manageSite',
        'frappe-vscode.manageApps',
        'frappe-vscode.checkEnvironmentHealth',
        'frappe-vscode.serverControl',
        'frappe-vscode.benchMaintenance',
        'frappe-vscode.switchSite',
        'frappe-vscode.configureWorkspaceLspApps',
        'frappe-vscode.configureSiteLspApps',
        'frappe-vscode.showQuickMenu',
    ]) {
        assert.ok(commandIds.has(cmd), `Missing Plan 07 command ${cmd} in package.json`);
    }
});

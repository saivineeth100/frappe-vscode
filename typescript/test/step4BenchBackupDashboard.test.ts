import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';
import test from 'node:test';
import { validateGetAppArgs, validateGitBranch } from '../src/commands/app_commands.ts';
import {
    checkBackupDiskSpace,
    listSiteBackupArtifacts,
    verifyBackupArtifact,
    verifyBackupArtifactAsync,
} from '../src/commands/backup_commands.ts';
import { discoverBenchLocation } from '../src/commands/bench_commands.ts';
import { EffectGateway, type EffectExecutor, type ProcessGroupHandle } from '../src/commands/effects.ts';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { probeEnvironmentHealth } from '../src/commands/site_commands.ts';
import { DashboardTab } from '../src/views/bench_dashboard/protocol.ts';
import type { BenchDashboardState } from '../src/views/bench_dashboard/state.ts';
import { BenchDashboardApp } from '../webview/bench-dashboard/App.tsx';

test('Step 4: backup listing separates public vs private tarballs, streams SHA-256, and checks disk space', async () => {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-step4-bk-'));
    try {
        const bkDir = path.join(tmp, 'sites', 'site1.local', 'private', 'backups');
        fs.mkdirSync(bkDir, { recursive: true });
        const dbFile = path.join(bkDir, '20261225_120000-site1_local-database.sql.gz');
        const privFile = path.join(bkDir, '20261225_120000-site1_local-private-files.tar');
        fs.writeFileSync(dbFile, 'SELECT 1;\n'.repeat(500));
        fs.writeFileSync(privFile, 'private-archive');

        const listed = listSiteBackupArtifacts(tmp, 'site1.local');
        assert.equal(listed.length, 1);
        assert.equal(listed[0].publicFilesPath, undefined, 'private-files.tar must not be matched as publicFilesPath');
        assert.equal(listed[0].privateFilesPath, fs.realpathSync(privFile));
        assert.equal(listed[0].hasFiles, true);

        const pubFile = path.join(bkDir, '20261225_120000-site1_local-files.tar');
        fs.writeFileSync(pubFile, 'public-archive');
        const listed2 = listSiteBackupArtifacts(tmp, 'site1.local');
        assert.equal(listed2[0].publicFilesPath, fs.realpathSync(pubFile));
        assert.equal(listed2[0].privateFilesPath, fs.realpathSync(privFile));

        const syncVer = verifyBackupArtifact(tmp, 'site1.local', dbFile);
        const asyncVer = await verifyBackupArtifactAsync(tmp, 'site1.local', dbFile);
        assert.equal(syncVer.ok, true);
        assert.equal(asyncVer.ok, true);
        assert.equal(asyncVer.sha256, syncVer.sha256);

        const okDisk = checkBackupDiskSpace(tmp, 'site1.local', 1024);
        assert.equal(okDisk.ok, true);
        const hugeDisk = checkBackupDiskSpace(tmp, 'site1.local', Number.MAX_SAFE_INTEGER);
        assert.equal(hugeDisk.ok, false);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('Step 4: EffectGateway separates start vs watch slots, cleans up self-exited children, and streams redacted output', async () => {
    const exitHooks = new Map<string, () => void>();
    const aliveMap = new Map<string, boolean>();
    let seq = 1;
    const executor: EffectExecutor = {
        async runFinite() {
            return { exitCode: 0 };
        },
        spawnProcessGroup(_req, onChunk): ProcessGroupHandle {
            const id = `pg-${seq++}`;
            aliveMap.set(id, true);
            onChunk('booting with api_secret=topsecret123\n');
            return {
                id,
                pid: 4000 + seq,
                isOwned: true,
                isAlive: () => aliveMap.get(id) === true,
                onExit: (fn) => {
                    exitHooks.set(id, fn);
                },
                async stop() {
                    aliveMap.set(id, false);
                    return { exited: true };
                },
            };
        },
    };
    const gw = new EffectGateway(executor, {
        confirmTier2: async () => true,
        isWorkspaceTrusted: () => true,
    });

    const outputs: string[] = [];
    let exitedCount = 0;
    const srv = await gw.startProcessGroup(
        { hostId: 'local', benchRoot: '/bench', operation: 'start', executable: 'bench', argv: ['start'] },
        { onOutput: (c) => outputs.push(c), onExit: () => (exitedCount += 1) },
    );
    assert.equal(srv.status, 'running');
    assert.ok(outputs.some((o) => o.includes('[REDACTED]') && !o.includes('topsecret123')));
    assert.equal(gw.isProcessGroupAlive(srv.groupId!), true);

    // Watch can run concurrently with dev-server on the same bench
    const watch = await gw.startProcessGroup({
        hostId: 'local',
        benchRoot: '/bench',
        operation: 'watch',
        executable: 'bench',
        argv: ['watch'],
    });
    assert.equal(watch.status, 'running');
    assert.equal(gw.listManagedProcessGroups().length, 2);

    // Child self-exit clears slot and allows re-launch immediately
    aliveMap.set(srv.groupId!, false);
    exitHooks.get(srv.groupId!)?.();
    assert.equal(exitedCount, 1);
    assert.equal(gw.isProcessGroupAlive(srv.groupId!), false);
    assert.equal(gw.listManagedProcessGroups().length, 1);

    const srv2 = await gw.startProcessGroup({
        hostId: 'local',
        benchRoot: '/bench',
        operation: 'start',
        executable: 'bench',
        argv: ['start'],
    });
    assert.equal(srv2.status, 'running');
});

test('Step 4: Postgres probe runs pg_isready, untrusted discovery skips bench find, and get-app rejects invalid branch', async () => {
    const probedCommands: string[] = [];
    const pgReport = await probeEnvironmentHealth({
        benchRoot: '/tmp/no-such-bench',
        dbType: 'postgres',
        isTrusted: true,
        runner: {
            async runProbe(cmd) {
                probedCommands.push(cmd);
                return { ok: true, output: 'accepting connections' };
            },
        },
    });
    assert.ok(probedCommands.includes('pg_isready'));
    assert.ok(!probedCommands.includes('mysqladmin'));
    assert.equal(pgReport.checks.find((c) => c.id === 'database')?.status, 'healthy');

    assert.equal(validateGitBranch('--evil').ok, false);
    assert.equal(validateGitBranch('a..b').ok, false);
    assert.equal(validateGetAppArgs('https://github.com/org/repo.git', '--bad').ok, false);
    assert.equal(validateGetAppArgs('https://github.com/org/repo.git', 'version-15').ok, true);

    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-untrusted-'));
    try {
        const res = await discoverBenchLocation([tmp], undefined, { isTrusted: false });
        assert.equal(res.mode, 'none');
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('Step 4: Bench Dashboard React UI renders modes, external process badge, git status, full actions, and WAI-ARIA keyboard tabs', () => {
    const state: BenchDashboardState = {
        viewState: 'ready',
        generation: 7,
        benchRoot: '/benches/dev',
        activeSite: 'dev.local',
        cliDefaultSite: 'dev.local',
        availableSites: ['dev.local'],
        developerMode: true,
        maintenanceMode: false,
        externalServerDetected: true,
        processes: [],
        apps: [{ name: 'my_app', version: '1.0.0', installedOnSite: true, gitBranch: 'main', gitDirty: true }],
        healthChecks: [],
    };
    const overviewHtml = renderToStaticMarkup(
        React.createElement(BenchDashboardApp, { state, initialTab: DashboardTab.Overview, onAction: () => {} }),
    );
    const sitesHtml = renderToStaticMarkup(
        React.createElement(BenchDashboardApp, { state, initialTab: DashboardTab.Sites, onAction: () => {} }),
    );
    const appsHtml = renderToStaticMarkup(
        React.createElement(BenchDashboardApp, { state, initialTab: DashboardTab.Apps, onAction: () => {} }),
    );
    const procHtml = renderToStaticMarkup(
        React.createElement(BenchDashboardApp, { state, initialTab: DashboardTab.Processes, onAction: () => {} }),
    );

    assert.match(overviewHtml, /Developer Mode/);
    assert.match(overviewHtml, /Maintenance Mode/);
    assert.match(overviewHtml, /Open Desk/);
    assert.match(overviewHtml, /Python Console/);
    assert.match(overviewHtml, /role="tablist"/);
    assert.match(sitesHtml, /Backup dev\.local/);
    assert.match(sitesHtml, /Danger zone/);
    assert.match(appsHtml, /main \(dirty\)/);
    assert.match(procHtml, /External \(unowned\)/);
});

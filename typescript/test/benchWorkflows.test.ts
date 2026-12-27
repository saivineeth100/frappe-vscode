import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';
import test from 'node:test';
import {
    EffectGateway,
    type EffectExecutor,
    type EffectRequest,
    type ProcessGroupHandle,
} from '../src/commands/effects.ts';
import { BenchWorkflows, type BenchWorkflowHost } from '../src/features/bench/benchWorkflows.ts';
import { ActivityRing } from '../src/views/bench_dashboard/activity.ts';

function createBenchFixture(): string {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-wf-'));
    fs.mkdirSync(path.join(tmp, 'sites', 'dev.local', 'private', 'backups'), { recursive: true });
    fs.mkdirSync(path.join(tmp, 'sites', 'test.local', 'private', 'backups'), { recursive: true });
    fs.mkdirSync(path.join(tmp, 'apps', 'frappe', 'frappe'), { recursive: true });
    fs.mkdirSync(path.join(tmp, 'apps', 'erpnext', 'erpnext'), { recursive: true });
    fs.writeFileSync(path.join(tmp, 'sites', 'apps.txt'), 'frappe\nerpnext\n');
    fs.writeFileSync(
        path.join(tmp, 'sites', 'dev.local', 'site_config.json'),
        JSON.stringify({ db_type: 'mariadb', developer_mode: 1 }),
    );
    fs.writeFileSync(
        path.join(tmp, 'sites', 'test.local', 'site_config.json'),
        JSON.stringify({ db_type: 'mariadb', developer_mode: 0 }),
    );
    fs.writeFileSync(
        path.join(tmp, 'apps', 'erpnext', 'erpnext', 'hooks.py'),
        'app_name = "erpnext"\nfixtures = ["Custom Field"]\n',
    );
    return tmp;
}

function createHarness(
    benchRoot: string,
    options?: {
        confirmResult?: boolean;
        finiteResult?: { exitCode: number | null; onRun?: (req: EffectRequest) => void };
    },
) {
    const executedRequests: EffectRequest[] = [];
    const selectedSites: string[] = [];
    const terminals: Array<{ name: string; argv: readonly string[] }> = [];
    const activity = new ActivityRing();
    let activeSite: string | undefined = 'dev.local';
    let sites = ['dev.local', 'test.local'];
    let cliDefault: string | undefined = 'dev.local';
    let seq = 1;
    const alive = new Map<string, boolean>();

    const executor: EffectExecutor = {
        async runFinite(req) {
            executedRequests.push(req);
            options?.finiteResult?.onRun?.(req);
            return { exitCode: options?.finiteResult?.exitCode ?? 0 };
        },
        spawnProcessGroup(req): ProcessGroupHandle {
            executedRequests.push(req);
            const id = `pg-${seq++}`;
            alive.set(id, true);
            return {
                id,
                pid: 5000 + seq,
                isOwned: true,
                isAlive: () => alive.get(id) === true,
                async stop() {
                    alive.set(id, false);
                    return { exited: true };
                },
            };
        },
    };

    const gateway = new EffectGateway(executor, {
        confirmTier2: async () => options?.confirmResult ?? true,
        isWorkspaceTrusted: () => true,
    });

    const host: BenchWorkflowHost = {
        hostId: 'local',
        getBenchRoot: () => benchRoot,
        getActiveSite: () => activeSite,
        getAvailableSites: () => sites,
        getCliDefaultSite: () => cliDefault,
        getBenchApps: () => ['frappe', 'erpnext'],
        isWorkspaceTrusted: () => true,
        resolveBenchExecutable: async () => 'bench',
        selectEditorSite: async (site) => {
            activeSite = site;
            selectedSites.push(site);
        },
        refreshDiscoveredSites: async () => ({ sites, defaultSite: cliDefault }),
        updateDiscoveredSites: (nextSites, nextDefault) => {
            sites = nextSites;
            cliDefault = nextDefault;
        },
        refreshTreeView: async () => {},
        notifySitesUpdated: () => {},
        notifyDashboardRefresh: () => {},
        configureEditor: () => {},
        logOutput: () => {},
        showOutputChannel: () => {},
        showInfo: () => {},
        showWarning: () => {},
        showError: () => {},
        launchTerminal: (name, _cwd, _exe, argv) => {
            terminals.push({ name, argv });
        },
        probePort: async () => true,
        runWithProgress: async (_label, task) => task(new AbortController().signal),
    };

    const workflows = new BenchWorkflows(gateway, host, activity);
    return { workflows, gateway, executedRequests, selectedSites, terminals, activity };
}

test('BenchWorkflows.createSite validates name, passes --install-app, and optionally switches site', async () => {
    const tmp = createBenchFixture();
    try {
        const { workflows, executedRequests, selectedSites, activity } = createHarness(tmp);

        const bad = await workflows.createSite({
            siteName: 'dev.local',
            dbType: 'mariadb',
            installApps: [],
            makeActive: false,
        });
        assert.equal(bad.status, 'invalid');
        assert.ok(bad.fieldErrors?.siteName);
        assert.equal(executedRequests.length, 0);

        const ok = await workflows.createSite({
            siteName: 'stage.local',
            dbType: 'postgres',
            installApps: ['erpnext'],
            makeActive: true,
        });
        assert.equal(ok.status, 'succeeded');
        assert.deepEqual(executedRequests[0].argv, [
            'new-site',
            'stage.local',
            '--db-type',
            'postgres',
            '--install-app',
            'erpnext',
        ]);
        assert.deepEqual(selectedSites, ['stage.local']);
        assert.equal(activity.list()[0].status, 'succeeded');
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('BenchWorkflows.dropSite blocks mismatched confirmation before hitting EffectGateway', async () => {
    const tmp = createBenchFixture();
    try {
        const { workflows, executedRequests } = createHarness(tmp);

        const denied = await workflows.dropSite({ site: 'test.local', typedConfirmation: 'wrong.local' });
        assert.equal(denied.status, 'invalid');
        assert.ok(denied.fieldErrors?.typedConfirmation);
        assert.equal(executedRequests.length, 0);

        const ok = await workflows.dropSite({ site: 'test.local', typedConfirmation: 'test.local' });
        assert.equal(ok.status, 'succeeded');
        assert.deepEqual(executedRequests[0].argv, ['drop-site', 'test.local']);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('BenchWorkflows handles mode toggles, scheduler enable/disable, and bench use', async () => {
    const tmp = createBenchFixture();
    try {
        const { workflows, executedRequests } = createHarness(tmp);

        const modeRes = await workflows.setSiteMode({ site: 'test.local', key: 'developer_mode', enabled: true });
        assert.equal(modeRes.status, 'succeeded');
        assert.deepEqual(executedRequests[0].argv, ['--site', 'test.local', 'set-config', 'developer_mode', '1']);

        const pauseRes = await workflows.setSchedulerPaused({ site: 'test.local', paused: true });
        assert.equal(pauseRes.status, 'succeeded');
        assert.deepEqual(executedRequests[1].argv, ['--site', 'test.local', 'disable-scheduler']);

        const resumeRes = await workflows.setSchedulerPaused({ site: 'test.local', paused: false });
        assert.equal(resumeRes.status, 'succeeded');
        assert.deepEqual(executedRequests[2].argv, ['--site', 'test.local', 'enable-scheduler']);

        const useRes = await workflows.setCliDefault('test.local');
        assert.equal(useRes.status, 'succeeded');
        assert.deepEqual(executedRequests[3].argv, ['use', 'test.local']);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('BenchWorkflows.restoreBackup rejects self-clone and mismatched typed confirmation', async () => {
    const tmp = createBenchFixture();
    try {
        const dbPath = path.join(
            tmp,
            'sites',
            'dev.local',
            'private',
            'backups',
            '20261226_100000-dev_local-database.sql.gz',
        );
        fs.writeFileSync(dbPath, 'SELECT 1;');

        const { workflows, executedRequests } = createHarness(tmp);

        const selfClone = await workflows.restoreBackup({
            sourceSite: 'dev.local',
            dbPath,
            targetSite: 'dev.local',
            typedConfirmation: 'dev.local',
            mode: 'clone',
        });
        assert.equal(selfClone.status, 'invalid');
        assert.equal(executedRequests.length, 0);

        const mismatch = await workflows.restoreBackup({
            sourceSite: 'dev.local',
            dbPath,
            targetSite: 'test.local',
            typedConfirmation: 'dev.local',
            mode: 'clone',
        });
        assert.equal(mismatch.status, 'invalid');
        assert.equal(executedRequests.length, 0);

        const ok = await workflows.restoreBackup({
            sourceSite: 'dev.local',
            dbPath,
            targetSite: 'test.local',
            typedConfirmation: 'test.local',
            mode: 'clone',
        });
        assert.equal(ok.status, 'succeeded');
        assert.equal(executedRequests[0].operation, 'clone');
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('BenchWorkflows enforces app validation, refuses uninstalling frappe, and passes cancelled without retry', async () => {
    const tmp = createBenchFixture();
    try {
        const { workflows, executedRequests } = createHarness(tmp, { confirmResult: false });

        const uninstallFrappe = await workflows.uninstallApp({ site: 'dev.local', app: 'frappe' });
        assert.equal(uninstallFrappe.status, 'invalid');
        assert.equal(executedRequests.length, 0);

        const badApp = await workflows.newApp({
            appName: 'Invalid-Name!',
            appTitle: 'Bad',
            appDescription: 'Bad',
            publisher: 'Dev',
            email: 'a@b.c',
            license: 'MIT',
        });
        assert.equal(badApp.status, 'invalid');
        assert.ok(badApp.fieldErrors?.appName);

        const cancelled = await workflows.installApp({ site: 'dev.local', app: 'erpnext' });
        assert.equal(cancelled.status, 'cancelled');
        assert.equal(executedRequests.length, 0);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('BenchWorkflows previews hooks.py fixtures and launches site-bound consoles', async () => {
    const tmp = createBenchFixture();
    try {
        const { workflows, executedRequests, terminals } = createHarness(tmp);
        const preview = workflows.previewExportFixtures('erpnext');
        assert.match(preview.summary, /fixtures/i);
        assert.equal(preview.hasFixturesDeclaration, true);

        const res = await workflows.exportFixtures({ site: 'dev.local', app: 'erpnext' });
        assert.equal(res.status, 'succeeded');
        assert.deepEqual(executedRequests[0].argv, ['--site', 'dev.local', 'export-fixtures', '--app', 'erpnext']);

        const consoleRes = await workflows.openConsole({ site: 'test.local', consoleKind: 'python' });
        assert.equal(consoleRes.status, 'succeeded');
        assert.equal(terminals.length, 1);
        assert.deepEqual(terminals[0].argv, ['--site', 'test.local', 'console']);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

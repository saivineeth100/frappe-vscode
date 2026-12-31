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
} from '../../src/commands/effects.ts';
import { BenchWorkflows, type BenchWorkflowHost } from '../../src/features/bench/benchWorkflows.ts';
import {
    dispatchTerminalCommand,
    formatBenchCommand,
    type TerminalDispatchAdapter,
} from '../../src/commands/bench_terminal_core.ts';
import { ActivityRing } from '../../src/views/bench_dashboard/activity.ts';
import { REPO_ROOT } from '../_helpers/paths.ts';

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

test('package.json contributes cohesive Bench/Site/App/Dashboard commands', () => {
    const pkgPath = path.join(REPO_ROOT, 'package.json');
    const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf-8')) as {
        contributes: { commands: Array<{ command: string }> };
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
        assert.ok(commandIds.has(cmd), `Missing Bench command ${cmd} in package.json`);
    }
});

test('formatBenchCommand quotes safely across shells without mutating simple commands', () => {
    assert.equal(
        formatBenchCommand('bench', ['--site', 'frappe-vscode.localhost', 'console'], '/bin/bash', 'linux'),
        'bench --site frappe-vscode.localhost console',
    );
    assert.equal(
        formatBenchCommand('/opt/my bench/bin/bench', ['--site', "o'hare.localhost", 'migrate'], '/bin/bash', 'linux'),
        "'/opt/my bench/bin/bench' --site 'o'\\''hare.localhost' migrate",
    );
    assert.equal(
        formatBenchCommand('C:\\Program Files\\bench.exe', ['build'], 'C:\\Windows\\System32\\pwsh.exe', 'win32'),
        "& 'C:\\Program Files\\bench.exe' build",
    );
});

test('dispatchTerminalCommand prefers shellIntegration, falls back once, and cancels on close', async () => {
    const createMock = (initiallyReady: boolean) => {
        const executed: string[] = [];
        const sent: string[] = [];
        let readyCb: (() => void) | undefined;
        let closeCb: (() => void) | undefined;
        let disposedCount = 0;

        const adapter: TerminalDispatchAdapter = {
            hasShellIntegration: () => initiallyReady,
            executeCommand: (cmd) => executed.push(cmd),
            sendText: (cmd) => sent.push(cmd),
            onShellIntegrationReady: (listener) => {
                readyCb = listener;
                return {
                    dispose: () => {
                        disposedCount += 1;
                    },
                };
            },
            onClosed: (listener) => {
                closeCb = listener;
                return {
                    dispose: () => {
                        disposedCount += 1;
                    },
                };
            },
        };
        return {
            adapter,
            executed,
            sent,
            fireReady: () => readyCb?.(),
            fireClose: () => closeCb?.(),
            getDisposed: () => disposedCount,
        };
    };

    const immediate = createMock(true);
    dispatchTerminalCommand(immediate.adapter, 'bench console', 50);
    assert.deepEqual(immediate.executed, ['bench console']);
    assert.deepEqual(immediate.sent, []);

    const viaEvent = createMock(false);
    dispatchTerminalCommand(viaEvent.adapter, 'bench migrate', 80);
    viaEvent.fireReady();
    await new Promise((r) => setTimeout(r, 100));
    assert.deepEqual(viaEvent.executed, ['bench migrate']);
    assert.deepEqual(viaEvent.sent, []);
    assert.equal(viaEvent.getDisposed(), 2);

    const viaFallback = createMock(false);
    dispatchTerminalCommand(viaFallback.adapter, 'bench build', 15);
    await new Promise((r) => setTimeout(r, 40));
    viaFallback.fireReady();
    assert.deepEqual(viaFallback.executed, []);
    assert.deepEqual(viaFallback.sent, ['bench build']);

    const closedEarly = createMock(false);
    dispatchTerminalCommand(closedEarly.adapter, 'bench clear-cache', 20);
    closedEarly.fireClose();
    await new Promise((r) => setTimeout(r, 40));
    assert.deepEqual(closedEarly.executed, []);
    assert.deepEqual(closedEarly.sent, []);
});

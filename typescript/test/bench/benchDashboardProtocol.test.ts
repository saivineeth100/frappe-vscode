import assert from 'node:assert/strict';
import test from 'node:test';
import { buildSchedulerArgv, buildUseSiteArgv } from '../../src/commands/site_commands.ts';
import {
    DashboardActionKind,
    DashboardTab,
    getActionTabScope,
    MAX_SHORT_TEXT_LENGTH,
    MAX_URL_LENGTH,
    parseDashboardAction,
    parseValidateRequest,
} from '../../src/views/bench_dashboard/protocol.ts';

test('site_commands builds safe scheduler and bench use argv', () => {
    assert.deepEqual(buildSchedulerArgv('dev.local', true), ['--site', 'dev.local', 'disable-scheduler']);
    assert.deepEqual(buildSchedulerArgv('dev.local', false), ['--site', 'dev.local', 'enable-scheduler']);
    assert.deepEqual(buildUseSiteArgv('dev.local'), ['use', 'dev.local']);
});

test('parseDashboardAction accepts every valid closed action kind with exact params', () => {
    const samples: unknown[] = [
        { kind: 'refresh' },
        { kind: 'copyText', text: '/benches/dev', label: 'Bench path' },
        { kind: 'switchSite', site: 'dev.local' },
        { kind: 'setCliDefault', site: 'dev.local' },
        {
            kind: 'createSite',
            siteName: 'demo.local',
            dbType: 'mariadb',
            installApps: ['erpnext'],
            makeActive: true,
        },
        { kind: 'dropSite', site: 'demo.local', typedConfirmation: 'demo.local' },
        { kind: 'setSiteMode', site: 'dev.local', key: 'developer_mode', enabled: true },
        { kind: 'setSchedulerPaused', site: 'dev.local', paused: false },
        { kind: 'backupSite', site: 'dev.local', withFiles: true },
        { kind: 'verifyBackup', site: 'dev.local', dbPath: '/benches/dev/sites/dev.local/private/backups/a.sql.gz' },
        {
            kind: 'restoreBackup',
            sourceSite: 'dev.local',
            dbPath: '/benches/dev/sites/dev.local/private/backups/a.sql.gz',
            targetSite: 'test.local',
            typedConfirmation: 'test.local',
            mode: 'clone',
        },
        { kind: 'revealBackup', site: 'dev.local', dbPath: '/benches/dev/sites/dev.local/private/backups/a.sql.gz' },
        { kind: 'installApp', site: 'dev.local', app: 'erpnext' },
        { kind: 'uninstallApp', site: 'dev.local', app: 'erpnext' },
        { kind: 'getApp', repoUrl: 'https://github.com/frappe/erpnext', branch: 'version-15' },
        {
            kind: 'newApp',
            appName: 'my_app',
            appTitle: 'My App',
            appDescription: 'Custom Frappe app',
            publisher: 'Acme',
            email: 'dev@acme.test',
            license: 'MIT',
        },
        { kind: 'revealApp', app: 'my_app' },
        { kind: 'toggleAppLsp', app: 'erpnext', scope: 'site', site: 'dev.local', enabled: false },
        { kind: 'startServer' },
        { kind: 'stopServer' },
        { kind: 'restartServer' },
        { kind: 'startWatch' },
        { kind: 'stopProcess', groupId: 'pg-1' },
        { kind: 'viewProcessOutput', groupId: 'pg-1' },
        { kind: 'runRecipe', recipe: 'clear-cache', site: 'dev.local' },
        { kind: 'runRecipe', recipe: 'build', app: 'erpnext' },
        { kind: 'reloadDoc', site: 'dev.local', app: 'erpnext', module: 'accounts', doctype: 'sales_invoice' },
        { kind: 'exportFixtures', site: 'dev.local', app: 'my_app' },
        { kind: 'openConsole', site: 'dev.local', consoleKind: 'python' },
        { kind: 'openDesk', site: 'dev.local' },
        { kind: 'openLogs' },
        { kind: 'showOutput' },
        { kind: 'copyExtraPaths' },
    ];

    for (const sample of samples) {
        const parsed = parseDashboardAction(sample);
        assert.equal(parsed.ok, true, `Expected valid action for ${JSON.stringify(sample)}, got: ${parsed.reason}`);
    }
});

test('parseDashboardAction rejects unknown kinds, extra keys, wrong types, and oversized strings', () => {
    assert.equal(parseDashboardAction(null).ok, false);
    assert.equal(parseDashboardAction({ kind: 'execArbitrary', cmd: 'rm -rf /' }).ok, false);
    assert.equal(parseDashboardAction({ kind: 'switchSite', site: 'dev.local', extra: 'nope' }).ok, false);
    assert.equal(parseDashboardAction({ kind: 'switchSite', site: 123 }).ok, false);
    assert.equal(
        parseDashboardAction({
            kind: 'createSite',
            siteName: 'a'.repeat(MAX_SHORT_TEXT_LENGTH + 1),
            dbType: 'mariadb',
            installApps: [],
            makeActive: false,
        }).ok,
        false,
    );
    assert.equal(
        parseDashboardAction({
            kind: 'createSite',
            siteName: 'ok.local',
            dbType: 'oracle',
            installApps: [],
            makeActive: false,
        }).ok,
        false,
    );
    assert.equal(
        parseDashboardAction({ kind: 'getApp', repoUrl: 'https://example.com/' + 'a'.repeat(MAX_URL_LENGTH) }).ok,
        false,
    );
    assert.equal(
        parseDashboardAction({ kind: 'setSiteMode', site: 'dev.local', key: 'db_password', enabled: true }).ok,
        false,
    );
    assert.equal(parseDashboardAction({ kind: 'runRecipe', recipe: 'drop-database', site: 'dev.local' }).ok, false);
});

test('parseValidateRequest validates closed field names and length caps', () => {
    const ok = parseValidateRequest({ requestId: 'v-1', field: 'newSiteName', value: 'demo.local' });
    assert.equal(ok.ok, true);
    assert.equal(ok.value?.field, 'newSiteName');

    assert.equal(parseValidateRequest({ requestId: 'v-2', field: 'unknownField', value: 'x' }).ok, false);
    assert.equal(parseValidateRequest({ requestId: 'v-3', field: 'newAppName', value: 'a', extra: true }).ok, false);
    assert.equal(
        parseValidateRequest({ requestId: 'v-4', field: 'getAppUrl', value: 'x'.repeat(MAX_URL_LENGTH + 1) }).ok,
        false,
    );
});

test('getActionTabScope classifies every DashboardActionKind enum member cleanly', () => {
    const validTabs = new Set<string>(Object.values(DashboardTab));
    for (const kind of Object.values(DashboardActionKind)) {
        const scope = getActionTabScope(kind);
        assert.ok(scope === undefined || validTabs.has(scope), `Unexpected scope for ${kind}: ${String(scope)}`);
    }
    assert.equal(getActionTabScope(DashboardActionKind.CreateSite), DashboardTab.Sites);
    assert.equal(getActionTabScope(DashboardActionKind.NewApp), DashboardTab.Apps);
    assert.equal(getActionTabScope(DashboardActionKind.ReloadDoc), DashboardTab.Maintenance);
    assert.equal(getActionTabScope(DashboardActionKind.StartServer), DashboardTab.Processes);
    assert.equal(getActionTabScope(DashboardActionKind.CopyExtraPaths), DashboardTab.Health);
});

import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';
import test from 'node:test';
import {
    buildCreateSiteArgv,
    buildDropSiteArgv,
    buildHostMappingPreview,
    buildModeToggleArgv,
    inspectSiteEffectiveModes,
    probeEnvironmentHealth,
    validateSiteName,
    type HealthProbeRunner,
} from '../src/commands/site_commands.ts';

test('validateSiteName enforces native site grammar, containment, and rejects traversal/shell metacharacters (F001)', () => {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-sites-'));
    try {
        fs.mkdirSync(path.join(tmp, 'sites', 'existing.local'), { recursive: true });

        assert.equal(validateSiteName(tmp, 'dev.localhost').ok, true);
        assert.equal(validateSiteName(tmp, 'existing.local', { mustNotExist: true }).ok, false);
        assert.equal(validateSiteName(tmp, '../escape.local').ok, false);
        assert.equal(validateSiteName(tmp, 'bad;rm -rf /').ok, false);
        assert.equal(validateSiteName(tmp, 'has space.local').ok, false);
        assert.equal(validateSiteName(tmp, 'nested/site').ok, false);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('buildCreateSiteArgv, buildDropSiteArgv, and buildHostMappingPreview produce safe argv without shell interpolation (F001)', () => {
    const createArgv = buildCreateSiteArgv({
        siteName: 'demo.localhost',
        dbType: 'postgres',
        installApps: ['erpnext'],
    });
    assert.deepEqual(createArgv, ['new-site', 'demo.localhost', '--db-type', 'postgres', '--install-app', 'erpnext']);

    const dropArgv = buildDropSiteArgv('demo.localhost', { noBackup: false });
    assert.deepEqual(dropArgv, ['drop-site', 'demo.localhost']);

    const hostPreview = buildHostMappingPreview('demo.localhost');
    assert.equal(hostPreview.mutatesSystemHosts, false);
    assert.ok(hostPreview.previewLine.includes('127.0.0.1'));
    assert.ok(hostPreview.previewLine.includes('demo.localhost'));
});

test('inspectSiteEffectiveModes distinguishes site overrides vs inherited common_site_config and redacts secrets (F002)', () => {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-modes-'));
    try {
        const sitesDir = path.join(tmp, 'sites');
        const siteDir = path.join(sitesDir, 'site1.local');
        fs.mkdirSync(siteDir, { recursive: true });
        fs.writeFileSync(
            path.join(sitesDir, 'common_site_config.json'),
            JSON.stringify({
                developer_mode: 1,
                maintenance_mode: 0,
                encryption_key: 'TOP_SECRET_ENC_KEY',
            }),
        );
        fs.writeFileSync(
            path.join(siteDir, 'site_config.json'),
            JSON.stringify({
                maintenance_mode: 1,
                db_type: 'mariadb',
                db_password: 'SUPER_SECRET_DB_PASSWORD',
            }),
        );

        const modes = inspectSiteEffectiveModes(tmp, 'site1.local');
        assert.equal(modes.developerMode.value, true);
        assert.equal(modes.developerMode.provenance, 'inherited');
        assert.equal(modes.maintenanceMode.value, true);
        assert.equal(modes.maintenanceMode.provenance, 'site');
        assert.equal(modes.dbType, 'mariadb');

        const serialized = JSON.stringify(modes);
        assert.ok(!serialized.includes('TOP_SECRET_ENC_KEY'));
        assert.ok(!serialized.includes('SUPER_SECRET_DB_PASSWORD'));

        const toggleArgv = buildModeToggleArgv('site1.local', 'developer_mode', false);
        assert.deepEqual(toggleArgv, ['--site', 'site1.local', 'set-config', 'developer_mode', '0']);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('probeEnvironmentHealth keeps unknown/unavailable/untrusted distinct from healthy and never auto-installs (F009)', async () => {
    const runner: HealthProbeRunner = {
        async runProbe(cmd) {
            if (cmd === 'python3') {
                return { ok: true, output: 'Python 3.12.4' };
            }
            if (cmd === 'bench') {
                return { ok: true, output: '5.22.9' };
            }
            if (cmd === 'node') {
                return { ok: true, output: 'v22.14.0' };
            }
            if (cmd === 'redis-cli') {
                return { ok: false, error: 'Connection refused' };
            }
            return { ok: false, notFound: true };
        },
    };

    const report = await probeEnvironmentHealth({
        benchRoot: '/benches/dev',
        isTrusted: true,
        pythonExecutable: 'python3',
        benchExecutable: 'bench',
        runner,
    });
    assert.equal(report.trusted, true);
    const byId = new Map(report.checks.map((c) => [c.id, c]));
    assert.equal(byId.get('python')?.status, 'healthy');
    assert.equal(byId.get('bench')?.status, 'healthy');
    assert.equal(byId.get('redis')?.status, 'unhealthy');
    assert.equal(byId.get('yarn')?.status, 'absent');
    assert.equal(byId.get('workers')?.status, 'unknown');

    // Untrusted workspace must not execute any subprocess probes
    let probeCalls = 0;
    const untrustedReport = await probeEnvironmentHealth({
        benchRoot: '/benches/dev',
        isTrusted: false,
        pythonExecutable: 'python3',
        benchExecutable: 'bench',
        runner: {
            async runProbe() {
                probeCalls += 1;
                return { ok: true, output: 'should-not-run' };
            },
        },
    });
    assert.equal(probeCalls, 0);
    assert.ok(untrustedReport.checks.every((c) => c.status === 'denied'));
});

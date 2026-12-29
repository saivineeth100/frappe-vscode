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
    inspectBenchServiceEndpoints,
    inspectSiteEffectiveModes,
    probeEnvironmentHealth,
    sanitizeDisplayText,
    validateSiteName,
    type HealthProbeRunner,
} from '../../src/commands/site_commands.ts';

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

test('sanitizeDisplayText strips ASCII BEL (\\x07), ANSI escapes, and C0/C1 control characters', () => {
    assert.equal(
        sanitizeDisplayText("\u0007mysqladmin: connect to server at 'localhost' failed\r\nsecond line"),
        "mysqladmin: connect to server at 'localhost' failed second line",
    );
    assert.equal(sanitizeDisplayText('\u001b[31mERROR\u001b[0m: \u0000bad\u001fbyte'), 'ERROR: badbyte');
});

test('inspectBenchServiceEndpoints parses Docker container hosts, local bench Redis ports, and strips credentials', () => {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-endpoints-'));
    try {
        const sitesDir = path.join(tmp, 'sites');
        fs.mkdirSync(path.join(sitesDir, 'site1.local'), { recursive: true });
        fs.writeFileSync(
            path.join(sitesDir, 'common_site_config.json'),
            JSON.stringify({
                db_host: 'mariadb',
                db_port: 3306,
                redis_cache: 'redis://:supersecret@redis-cache:6379',
                redis_queue: 'redis://redis-queue:6379',
                redis_socketio: 'redis://redis-queue:6379',
            }),
        );

        const dockerEp = inspectBenchServiceEndpoints(tmp, 'site1.local');
        assert.equal(dockerEp.dbHost, 'mariadb');
        assert.equal(dockerEp.dbPort, 3306);
        assert.equal(dockerEp.dbHostConfigured, true);
        assert.equal(dockerEp.redisEndpoints.length, 2);
        assert.deepEqual(dockerEp.redisEndpoints[0], { host: 'redis-cache', port: 6379, roles: ['cache'] });
        assert.deepEqual(dockerEp.redisEndpoints[1], {
            host: 'redis-queue',
            port: 6379,
            roles: ['queue', 'socketio'],
        });
        assert.ok(!JSON.stringify(dockerEp).includes('supersecret'));

        // Local single-system bench with standard 13000/11000 Redis ports & site-level DB override
        fs.writeFileSync(
            path.join(sitesDir, 'common_site_config.json'),
            JSON.stringify({
                redis_cache: 'redis://127.0.0.1:13000',
                redis_queue: 'redis://127.0.0.1:11000',
            }),
        );
        fs.writeFileSync(
            path.join(sitesDir, 'site1.local', 'site_config.json'),
            JSON.stringify({ db_type: 'postgres', db_host: '127.0.0.1', db_port: 5433 }),
        );
        const localEp = inspectBenchServiceEndpoints(tmp, 'site1.local');
        assert.equal(localEp.dbType, 'postgres');
        assert.equal(localEp.dbHost, '127.0.0.1');
        assert.equal(localEp.dbPort, 5433);
        assert.deepEqual(localEp.redisEndpoints, [
            { host: '127.0.0.1', port: 13000, roles: ['cache'] },
            { host: '127.0.0.1', port: 11000, roles: ['queue'] },
        ]);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('probeEnvironmentHealth detects Docker services via configured hosts/ports, TCP fallback, and strips BEL control chars', async () => {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-health-docker-'));
    try {
        const sitesDir = path.join(tmp, 'sites');
        fs.mkdirSync(sitesDir, { recursive: true });
        fs.writeFileSync(
            path.join(sitesDir, 'common_site_config.json'),
            JSON.stringify({
                db_host: 'mariadb',
                db_port: 3306,
                redis_cache: 'redis://redis-cache:6379',
                redis_queue: 'redis://redis-queue:6379',
            }),
        );

        const seenCalls: Array<{ cmd: string; args: readonly string[] }> = [];
        const tcpCalls: Array<{ host: string; port: number }> = [];

        const report = await probeEnvironmentHealth({
            benchRoot: tmp,
            isTrusted: true,
            runner: {
                async runProbe(cmd, args) {
                    seenCalls.push({ cmd, args });
                    if (cmd === 'mysqladmin') {
                        // Simulate auth-protected Docker MariaDB where anonymous ping fails with BEL prefix
                        return {
                            ok: false,
                            error: "\u0007mysqladmin: connect to server at 'mariadb' failed\nerror: 'Access denied for user'",
                        };
                    }
                    if (cmd === 'redis-cli') {
                        return { ok: true, output: 'PONG' };
                    }
                    return { ok: true, output: 'ok' };
                },
                async probeTcp(host, port) {
                    tcpCalls.push({ host, port });
                    return { ok: true, detail: `Reachable at ${host}:${port}` };
                },
            },
        });

        const byId = new Map(report.checks.map((c) => [c.id, c]));
        assert.ok(
            seenCalls.some((c) => c.cmd === 'mysqladmin' && c.args.includes('mariadb') && c.args.includes('3306')),
            'mysqladmin should probe configured db_host and db_port',
        );
        assert.ok(
            seenCalls.some((c) => c.cmd === 'redis-cli' && c.args.includes('redis-cache') && c.args.includes('6379')),
            'redis-cli should probe configured redis_cache host',
        );
        assert.ok(
            seenCalls.some((c) => c.cmd === 'redis-cli' && c.args.includes('redis-queue') && c.args.includes('6379')),
            'redis-cli should probe configured redis_queue host',
        );
        assert.ok(tcpCalls.some((t) => t.host === 'mariadb' && t.port === 3306));
        assert.equal(byId.get('database')?.status, 'healthy');
        assert.match(byId.get('database')?.detail ?? '', /mariadb:3306/);
        assert.equal(byId.get('redis')?.status, 'healthy');
        assert.match(byId.get('redis')?.detail ?? '', /redis-cache:6379/);
        assert.match(byId.get('redis')?.detail ?? '', /redis-queue:6379/);

        // When DB is truly down, BEL control byte must be stripped from error detail
        const downReport = await probeEnvironmentHealth({
            benchRoot: tmp,
            isTrusted: true,
            runner: {
                async runProbe(cmd) {
                    if (cmd === 'mysqladmin') {
                        return { ok: false, error: "\u0007mysqladmin: connect to server at 'mariadb' failed" };
                    }
                    if (cmd === 'redis-cli') {
                        return { ok: false, notFound: true };
                    }
                    return { ok: true, output: 'ok' };
                },
                async probeTcp(host, port) {
                    if (host === 'mariadb') {
                        return { ok: false, detail: `ECONNREFUSED ${host}:${port}` };
                    }
                    return { ok: true, detail: `Reachable at ${host}:${port}` };
                },
            },
        });
        const downById = new Map(downReport.checks.map((c) => [c.id, c]));
        assert.equal(downById.get('database')?.status, 'unhealthy');
        assert.ok(!(downById.get('database')?.detail ?? '').includes('\u0007'));
        assert.match(downById.get('database')?.detail ?? '', /^mysqladmin:/);
        // Redis works via TCP fallback even when redis-cli binary is not installed in container
        assert.equal(downById.get('redis')?.status, 'healthy');
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('inspectSiteEffectiveModes rejects traversal site names', () => {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-site-trav-'));
    try {
        const bench = path.join(tmp, 'bench');
        fs.mkdirSync(path.join(bench, 'sites'), { recursive: true });
        fs.writeFileSync(path.join(tmp, 'site_config.json'), JSON.stringify({ developer_mode: 1 }), 'utf8');
        const modes = inspectSiteEffectiveModes(bench, '../..');
        assert.equal(modes.developerMode.value, undefined);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

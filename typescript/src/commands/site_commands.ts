import * as fs from 'node:fs';
import * as net from 'node:net';
import * as path from 'node:path';
import { runTier0Probe } from './effects';

/**
 * Pure core logic for Site Lifecycle (F001), Site Modes (F002), Server Control (F003),
 * and Environment Health Check (F009).
 *
 * Security invariants:
 * - Zero raw shell interpolation; strictly argv-based commands.
 * - Site config inspection reads ONLY allowlisted non-secret keys (`developer_mode`,
 *   `maintenance_mode`, `pause_scheduler`, `db_type`, `host_name`) and never forwards
 *   raw config or credentials.
 * - Health probes never run executables in untrusted workspaces and never auto-install software.
 */

const SITE_NAME_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,126}[A-Za-z0-9]$|^[A-Za-z0-9]$/;
const APP_NAME_RE = /^[a-z][a-z0-9_]{0,63}$/;

export interface SiteNameValidationResult {
    ok: boolean;
    reason?: string;
    canonicalSitePath?: string;
}

export function validateSiteName(
    benchRoot: string,
    siteName: string,
    options: { mustNotExist?: boolean; mustExist?: boolean } = {},
): SiteNameValidationResult {
    const trimmed = siteName.trim();
    if (!trimmed || !SITE_NAME_RE.test(trimmed)) {
        return {
            ok: false,
            reason: 'Site name must contain only letters, digits, dots, hyphens, or underscores.',
        };
    }
    if (trimmed.includes('..') || trimmed.includes('/') || trimmed.includes('\\')) {
        return { ok: false, reason: 'Site name must not contain path separators or traversal segments.' };
    }

    const sitesDir = path.resolve(benchRoot, 'sites');
    const candidate = path.resolve(sitesDir, trimmed);
    const rel = path.relative(sitesDir, candidate);
    if (rel.startsWith('..') || path.isAbsolute(rel) || rel !== trimmed) {
        return { ok: false, reason: 'Site path escapes the authorized bench sites/ directory.' };
    }

    const exists = fs.existsSync(candidate);
    if (options.mustNotExist && exists) {
        return { ok: false, reason: `Site "${trimmed}" already exists under sites/.` };
    }
    if (options.mustExist && !exists) {
        return { ok: false, reason: `Site "${trimmed}" does not exist under sites/.` };
    }

    return { ok: true, canonicalSitePath: candidate };
}

export interface CreateSiteParams {
    siteName: string;
    dbType?: 'mariadb' | 'postgres' | 'sqlite';
    installApps?: readonly string[];
}

export function buildCreateSiteArgv(params: CreateSiteParams): string[] {
    const argv = ['new-site', params.siteName.trim()];
    if (params.dbType) {
        argv.push('--db-type', params.dbType);
    }
    if (params.installApps) {
        for (const app of params.installApps) {
            const clean = app.trim();
            if (APP_NAME_RE.test(clean)) {
                argv.push('--install-app', clean);
            }
        }
    }
    return argv;
}

export function buildDropSiteArgv(siteName: string, options: { noBackup?: boolean } = {}): string[] {
    const argv = ['drop-site', siteName.trim()];
    if (options.noBackup) {
        argv.push('--no-backup');
    }
    return argv;
}

export interface HostMappingPreview {
    readonly siteName: string;
    readonly previewLine: string;
    readonly mutatesSystemHosts: false;
    readonly note: string;
}

export function buildHostMappingPreview(siteName: string): HostMappingPreview {
    const clean = siteName.trim();
    return {
        siteName: clean,
        previewLine: `127.0.0.1 ${clean}`,
        mutatesSystemHosts: false,
        note: 'Preview only - the extension never runs sudo or edits /etc/hosts automatically.',
    };
}

export type ModeProvenance = 'site' | 'inherited' | 'unknown';

export interface ObservedModeValue {
    readonly value: boolean | undefined;
    readonly provenance: ModeProvenance;
}

export interface SiteEffectiveModes {
    readonly site: string;
    readonly developerMode: ObservedModeValue;
    readonly maintenanceMode: ObservedModeValue;
    readonly pauseScheduler: ObservedModeValue;
    readonly dbType?: string;
    readonly hostName?: string;
    readonly configReadable: boolean;
}

function readJsonRecordSafe(filePath: string): Record<string, unknown> | undefined {
    try {
        if (!fs.existsSync(filePath)) {
            return undefined;
        }
        const parsed = JSON.parse(fs.readFileSync(filePath, 'utf8')) as unknown;
        if (typeof parsed === 'object' && parsed !== null && !Array.isArray(parsed)) {
            return parsed as Record<string, unknown>;
        }
        return undefined;
    } catch {
        return undefined;
    }
}

function parseBoolFlag(raw: unknown): boolean | undefined {
    if (typeof raw === 'boolean') {
        return raw;
    }
    if (typeof raw === 'number') {
        return raw !== 0;
    }
    if (typeof raw === 'string') {
        const lower = raw.trim().toLowerCase();
        if (lower === '1' || lower === 'true') {
            return true;
        }
        if (lower === '0' || lower === 'false') {
            return false;
        }
    }
    return undefined;
}

function resolveMode(
    siteCfg: Record<string, unknown> | undefined,
    commonCfg: Record<string, unknown> | undefined,
    key: string,
): ObservedModeValue {
    if (siteCfg && key in siteCfg) {
        const val = parseBoolFlag(siteCfg[key]);
        return val !== undefined ? { value: val, provenance: 'site' } : { value: undefined, provenance: 'unknown' };
    }
    if (commonCfg && key in commonCfg) {
        const val = parseBoolFlag(commonCfg[key]);
        return val !== undefined
            ? { value: val, provenance: 'inherited' }
            : { value: undefined, provenance: 'unknown' };
    }
    return { value: undefined, provenance: 'unknown' };
}

/**
 * Read `webserver_port` from `sites/common_site_config.json` (defaulting to 8000).
 */
export function readBenchWebserverPort(benchRoot?: string, fallbackPort = 8000): number {
    if (!benchRoot) {
        return fallbackPort;
    }
    const commonCfg = readJsonRecordSafe(path.resolve(benchRoot, 'sites', 'common_site_config.json'));
    const raw = commonCfg?.webserver_port;
    const parsed = typeof raw === 'number' ? raw : typeof raw === 'string' ? Number.parseInt(raw, 10) : NaN;
    if (Number.isInteger(parsed) && parsed >= 1 && parsed <= 65535) {
        return parsed;
    }
    return fallbackPort;
}

/**
 * F002: Reads only allowlisted non-secret keys from `site_config.json` and `common_site_config.json`.
 * Never reads or forwards `db_password`, `encryption_key`, or arbitrary nested secrets.
 */
export function inspectSiteEffectiveModes(benchRoot: string, siteName: string): SiteEffectiveModes {
    const sitesDir = path.resolve(benchRoot, 'sites');
    const commonCfg = readJsonRecordSafe(path.join(sitesDir, 'common_site_config.json'));
    const siteCheck = validateSiteName(benchRoot, siteName);
    const siteCfg =
        siteCheck.ok && siteCheck.canonicalSitePath
            ? readJsonRecordSafe(path.join(siteCheck.canonicalSitePath, 'site_config.json'))
            : undefined;

    const rawDbType = siteCfg?.db_type ?? commonCfg?.db_type;
    const rawHostName = siteCfg?.host_name ?? commonCfg?.host_name;

    return {
        site: siteName,
        developerMode: resolveMode(siteCfg, commonCfg, 'developer_mode'),
        maintenanceMode: resolveMode(siteCfg, commonCfg, 'maintenance_mode'),
        pauseScheduler: resolveMode(siteCfg, commonCfg, 'pause_scheduler'),
        ...(typeof rawDbType === 'string' ? { dbType: rawDbType } : {}),
        ...(typeof rawHostName === 'string' ? { hostName: rawHostName } : {}),
        configReadable: siteCfg !== undefined || commonCfg !== undefined,
    };
}

export function buildModeToggleArgv(
    siteName: string,
    modeKey: 'developer_mode' | 'maintenance_mode',
    enabled: boolean,
): string[] {
    return ['--site', siteName.trim(), 'set-config', modeKey, enabled ? '1' : '0'];
}

export function buildSchedulerArgv(siteName: string, paused: boolean): string[] {
    return ['--site', siteName.trim(), paused ? 'disable-scheduler' : 'enable-scheduler'];
}

export function buildUseSiteArgv(siteName: string): string[] {
    return ['use', siteName.trim()];
}

const ANSI_OSC_RE = /\u001b\][^\u0007\u001b]*(?:\u0007|\u001b\\)/g;
const ANSI_CSI_RE = /\u001b\[[0-9;?]*[ -/]*[@-~]/g;
const CONTROL_CHARS_RE = /[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f-\u009f]/g;
const SAFE_HOST_RE = /^[A-Za-z0-9._:-]{1,253}$/;

/**
 * Strips ANSI escape sequences and C0/C1 control bytes (such as `mysqladmin`'s
 * leading ASCII BEL `\x07`) so CLI probe output never renders missing-glyph
 * boxes (`□`) in VS Code QuickPicks or webviews.
 */
export function sanitizeDisplayText(raw: string): string {
    return raw
        .replace(ANSI_OSC_RE, '')
        .replace(ANSI_CSI_RE, '')
        .replace(CONTROL_CHARS_RE, '')
        .replace(/[\r\n]+/g, ' ')
        .replace(/\s+/g, ' ')
        .trim();
}

export interface RedisEndpointConfig {
    readonly host: string;
    readonly port: number;
    readonly roles: readonly string[];
}

export interface BenchServiceEndpoints {
    readonly dbType: string;
    readonly dbHost: string;
    readonly dbPort: number;
    readonly dbHostConfigured: boolean;
    readonly redisEndpoints: readonly RedisEndpointConfig[];
    readonly redisConfigured: boolean;
}

function parsePortValue(raw: unknown): number | undefined {
    const num = typeof raw === 'number' ? raw : typeof raw === 'string' ? Number.parseInt(raw.trim(), 10) : NaN;
    if (Number.isInteger(num) && num >= 1 && num <= 65535) {
        return num;
    }
    return undefined;
}

function parseRedisHostPort(raw: unknown): { host: string; port: number } | undefined {
    if (typeof raw !== 'string') {
        return undefined;
    }
    const trimmed = raw.trim();
    if (!trimmed) {
        return undefined;
    }
    try {
        const normalized = /^[a-z][a-z0-9+.-]*:\/\//i.test(trimmed) ? trimmed : `redis://${trimmed}`;
        const parsed = new URL(normalized);
        const host = parsed.hostname.trim();
        if (!host || !SAFE_HOST_RE.test(host)) {
            return undefined;
        }
        const port = parsed.port ? parsePortValue(parsed.port) : 6379;
        if (!port) {
            return undefined;
        }
        // Intentionally drops username/password/pathname so credentials never leak into probes or UI.
        return { host, port };
    } catch {
        return undefined;
    }
}

/**
 * Reads ONLY allowlisted non-secret endpoint keys (`db_type`, `db_host`, `db_port`,
 * `redis_cache`, `redis_queue`, `redis_socketio`) from `site_config.json` (override)
 * and `common_site_config.json` (bench default) so health probes work seamlessly on
 * both single-system local benches and Docker/containerized topologies.
 */
export function inspectBenchServiceEndpoints(benchRoot?: string, activeSite?: string): BenchServiceEndpoints {
    let commonCfg: Record<string, unknown> | undefined;
    let siteCfg: Record<string, unknown> | undefined;
    if (benchRoot) {
        const sitesDir = path.resolve(benchRoot, 'sites');
        commonCfg = readJsonRecordSafe(path.join(sitesDir, 'common_site_config.json'));
        const site = activeSite?.trim();
        if (site) {
            const siteCheck = validateSiteName(benchRoot, site);
            if (siteCheck.ok && siteCheck.canonicalSitePath) {
                siteCfg = readJsonRecordSafe(path.join(siteCheck.canonicalSitePath, 'site_config.json'));
            }
        }
    }

    const rawDbType = siteCfg?.db_type ?? commonCfg?.db_type;
    const dbType = typeof rawDbType === 'string' && rawDbType.trim() ? rawDbType.trim().toLowerCase() : 'mariadb';

    const rawDbHost = siteCfg?.db_host ?? commonCfg?.db_host;
    const configuredHost =
        typeof rawDbHost === 'string' && SAFE_HOST_RE.test(rawDbHost.trim()) ? rawDbHost.trim() : undefined;
    const defaultDbPort = dbType === 'postgres' ? 5432 : 3306;
    const configuredPort = parsePortValue(siteCfg?.db_port ?? commonCfg?.db_port);

    const roleEntries: Array<{ role: string; raw: unknown }> = [
        { role: 'cache', raw: siteCfg?.redis_cache ?? commonCfg?.redis_cache },
        { role: 'queue', raw: siteCfg?.redis_queue ?? commonCfg?.redis_queue },
        { role: 'socketio', raw: siteCfg?.redis_socketio ?? commonCfg?.redis_socketio },
    ];
    const deduped = new Map<string, { host: string; port: number; roles: string[] }>();
    for (const item of roleEntries) {
        const hp = parseRedisHostPort(item.raw);
        if (!hp) {
            continue;
        }
        const key = `${hp.host}:${hp.port}`;
        const existing = deduped.get(key);
        if (existing) {
            if (!existing.roles.includes(item.role)) {
                existing.roles.push(item.role);
            }
        } else {
            deduped.set(key, { host: hp.host, port: hp.port, roles: [item.role] });
        }
    }

    const redisEndpoints: RedisEndpointConfig[] =
        deduped.size > 0 ? Array.from(deduped.values()) : [{ host: '127.0.0.1', port: 6379, roles: ['default'] }];

    return {
        dbType,
        dbHost: configuredHost ?? '127.0.0.1',
        dbPort: configuredPort ?? defaultDbPort,
        dbHostConfigured: configuredHost !== undefined || configuredPort !== undefined,
        redisEndpoints,
        redisConfigured: deduped.size > 0,
    };
}

export type HealthCheckStatus = 'healthy' | 'unhealthy' | 'absent' | 'unknown' | 'denied' | 'timeout';

export interface HealthCheckItem {
    readonly id: 'python' | 'bench' | 'node' | 'yarn' | 'database' | 'redis' | 'workers' | 'scheduler';
    readonly label: string;
    readonly status: HealthCheckStatus;
    readonly detail: string;
    readonly repairHint?: string;
}

export interface EnvironmentHealthReport {
    readonly benchRoot?: string;
    readonly trusted: boolean;
    readonly observedAt: string;
    readonly checks: HealthCheckItem[];
}

export interface HealthProbeOutput {
    ok: boolean;
    output?: string;
    error?: string;
    notFound?: boolean;
    timedOut?: boolean;
}

export interface TcpProbeOutput {
    ok: boolean;
    detail?: string;
    timedOut?: boolean;
}

export interface HealthProbeRunner {
    runProbe(command: string, args: readonly string[], cwd?: string): Promise<HealthProbeOutput>;
    probeTcp?(host: string, port: number): Promise<TcpProbeOutput>;
}

function probeTcpSocket(host: string, port: number, timeoutMs = 1500): Promise<TcpProbeOutput> {
    return new Promise((resolve) => {
        let settled = false;
        const finish = (res: TcpProbeOutput) => {
            if (!settled) {
                settled = true;
                sock.destroy();
                resolve(res);
            }
        };
        const sock = net.createConnection({ host, port });
        sock.setTimeout(timeoutMs);
        sock.once('connect', () => finish({ ok: true, detail: `Reachable at ${host}:${port}` }));
        sock.once('timeout', () =>
            finish({ ok: false, timedOut: true, detail: `Timed out connecting to ${host}:${port}` }),
        );
        sock.once('error', (err: NodeJS.ErrnoException) =>
            finish({
                ok: false,
                detail: sanitizeDisplayText(err.code ? `${err.code} (${host}:${port})` : err.message),
            }),
        );
    });
}

export function createNodeHealthProbeRunner(timeoutMs = 3000): HealthProbeRunner {
    return {
        async runProbe(command, args, cwd) {
            const res = await runTier0Probe(command, args, { cwd, timeoutMs });
            if (res.ok) {
                return { ok: true, output: res.stdout || res.stderr };
            }
            return {
                ok: false,
                notFound: res.notFound,
                timedOut: res.timedOut,
                error: res.error,
            };
        },
        probeTcp(host, port) {
            return probeTcpSocket(host, port, Math.min(timeoutMs, 1500));
        },
    };
}

function firstSanitizedLine(raw?: string): string {
    if (!raw) {
        return '';
    }
    const lines = raw
        .split(/\r?\n/)
        .map((line) => sanitizeDisplayText(line))
        .filter((line) => line.length > 0);
    return lines[0] ?? '';
}

function classifyProbeResult(
    id: HealthCheckItem['id'],
    label: string,
    result: HealthProbeOutput,
    repairHint: string,
): HealthCheckItem {
    if (result.ok) {
        return {
            id,
            label,
            status: 'healthy',
            detail: firstSanitizedLine(result.output) || 'Available',
        };
    }
    if (result.notFound) {
        return { id, label, status: 'absent', detail: 'Executable not found on PATH', repairHint };
    }
    if (result.timedOut) {
        return { id, label, status: 'timeout', detail: 'Probe timed out', repairHint };
    }
    return {
        id,
        label,
        status: 'unhealthy',
        detail: firstSanitizedLine(result.error) || 'Probe failed',
        repairHint,
    };
}

async function probeDatabaseHealth(
    endpoints: BenchServiceEndpoints,
    detectedDbType: string,
    dbLabel: string,
    runner: HealthProbeRunner,
    benchRoot?: string,
): Promise<HealthCheckItem> {
    if (detectedDbType === 'sqlite') {
        return {
            id: 'database',
            label: dbLabel,
            status: 'healthy',
            detail: 'SQLite file-backed database configured',
        };
    }

    const host = endpoints.dbHost;
    const port = endpoints.dbPort;
    const endpointTag = `${host}:${port}`;
    const repairHint =
        detectedDbType === 'postgres'
            ? `Ensure PostgreSQL is running and reachable at ${endpointTag}.`
            : `Ensure MariaDB is running and reachable at ${endpointTag} (check db_host/db_port in common_site_config.json or site_config.json).`;

    if (detectedDbType === 'postgres') {
        const args = endpoints.dbHostConfigured ? ['-h', host, '-p', String(port)] : [];
        const res = await runner.runProbe('pg_isready', args, benchRoot);
        if (res.ok) {
            return classifyProbeResult('database', dbLabel, res, repairHint);
        }
        if (res.notFound && runner.probeTcp) {
            const tcp = await runner.probeTcp(host, port);
            if (tcp.ok) {
                return {
                    id: 'database',
                    label: dbLabel,
                    status: 'healthy',
                    detail: tcp.detail || `Reachable at ${endpointTag}`,
                };
            }
            return {
                id: 'database',
                label: dbLabel,
                status: tcp.timedOut ? 'timeout' : 'unhealthy',
                detail: sanitizeDisplayText(tcp.detail || `Could not reach PostgreSQL at ${endpointTag}`),
                repairHint,
            };
        }
        return classifyProbeResult('database', dbLabel, res, repairHint);
    }

    // MariaDB / MySQL: honour db_host/db_port for both local TCP and Docker containers.
    const mysqlArgs = endpoints.dbHostConfigured
        ? ['--protocol=tcp', '-h', host, '-P', String(port), 'ping']
        : ['ping'];
    const res = await runner.runProbe('mysqladmin', mysqlArgs, benchRoot);
    if (res.ok) {
        const line = firstSanitizedLine(res.output) || 'mysqld is alive';
        return {
            id: 'database',
            label: dbLabel,
            status: 'healthy',
            detail: endpoints.dbHostConfigured ? `${line} (${endpointTag})` : line,
        };
    }

    const cleanError = sanitizeDisplayText(res.error ?? '');
    const isAuthDenied = /access denied/i.test(cleanError);

    // When mysqladmin is missing or anonymous TCP ping is rejected by password auth
    // (common in Docker MariaDB containers), fall back to a read-only TCP reachability probe.
    if (runner.probeTcp && (res.notFound || isAuthDenied || endpoints.dbHostConfigured)) {
        const tcp = await runner.probeTcp(host, port);
        if (tcp.ok) {
            return {
                id: 'database',
                label: dbLabel,
                status: 'healthy',
                detail: isAuthDenied
                    ? `Reachable at ${endpointTag} (auth required for mysqladmin ping)`
                    : tcp.detail || `Reachable at ${endpointTag}`,
            };
        }
    }

    return classifyProbeResult('database', dbLabel, res, repairHint);
}

async function probeRedisHealth(
    endpoints: BenchServiceEndpoints,
    runner: HealthProbeRunner,
    benchRoot?: string,
): Promise<HealthCheckItem> {
    const repairHint =
        'Ensure Redis cache/queue services are running (check redis_cache/redis_queue in common_site_config.json).';

    const results = await Promise.all(
        endpoints.redisEndpoints.map(async (ep) => {
            const label = ep.roles.join('/');
            const addr = `${ep.host}:${ep.port}`;
            const args = endpoints.redisConfigured ? ['-h', ep.host, '-p', String(ep.port), 'ping'] : ['ping'];
            const cli = await runner.runProbe('redis-cli', args, benchRoot);
            if (cli.ok) {
                return {
                    ok: true,
                    label,
                    addr,
                    detail: firstSanitizedLine(cli.output) || 'PONG',
                    notFound: false,
                    timedOut: false,
                };
            }
            const cleanErr = sanitizeDisplayText(cli.error ?? '');
            if (/noauth/i.test(cleanErr)) {
                return { ok: true, label, addr, detail: 'Reachable (auth required)', notFound: false, timedOut: false };
            }
            if (cli.notFound && runner.probeTcp) {
                const tcp = await runner.probeTcp(ep.host, ep.port);
                if (tcp.ok) {
                    return { ok: true, label, addr, detail: 'Reachable', notFound: false, timedOut: false };
                }
                return {
                    ok: false,
                    label,
                    addr,
                    detail: sanitizeDisplayText(tcp.detail || `Unreachable (${addr})`),
                    notFound: false,
                    timedOut: Boolean(tcp.timedOut),
                };
            }
            return {
                ok: false,
                label,
                addr,
                detail: firstSanitizedLine(cli.error) || (cli.notFound ? 'redis-cli not found' : 'Probe failed'),
                notFound: Boolean(cli.notFound),
                timedOut: Boolean(cli.timedOut),
            };
        }),
    );

    if (results.length === 1 && !endpoints.redisConfigured) {
        const only = results[0];
        if (only.ok) {
            return { id: 'redis', label: 'Redis', status: 'healthy', detail: only.detail };
        }
        return {
            id: 'redis',
            label: 'Redis',
            status: only.notFound ? 'absent' : only.timedOut ? 'timeout' : 'unhealthy',
            detail: only.detail,
            repairHint,
        };
    }

    const allOk = results.every((r) => r.ok);
    const summary = results
        .map((r) => (r.ok ? `${r.label} (${r.addr}): ${r.detail}` : `${r.label} (${r.addr}): ${r.detail}`))
        .join(' · ');

    if (allOk) {
        return {
            id: 'redis',
            label: 'Redis',
            status: 'healthy',
            detail: summary,
        };
    }
    const allAbsent = results.every((r) => r.notFound);
    const anyTimeout = results.some((r) => !r.ok && r.timedOut);
    return {
        id: 'redis',
        label: 'Redis',
        status: allAbsent ? 'absent' : anyTimeout ? 'timeout' : 'unhealthy',
        detail: summary,
        repairHint,
    };
}

/**
 * F009: Read-only environment health probes.
 * Never executes subprocesses in an untrusted workspace and never installs software silently.
 * Automatically resolves configured DB/Redis endpoints from `site_config.json` and
 * `common_site_config.json` to support both single-system local benches and Docker containers.
 */
export async function probeEnvironmentHealth(options: {
    benchRoot?: string;
    activeSite?: string;
    dbType?: string;
    isTrusted: boolean;
    pythonExecutable?: string;
    benchExecutable?: string;
    runner?: HealthProbeRunner;
    signal?: AbortSignal;
}): Promise<EnvironmentHealthReport> {
    const observedAt = new Date().toISOString();
    const endpoints = inspectBenchServiceEndpoints(options.benchRoot, options.activeSite);
    const detectedDbType = options.dbType ? options.dbType.trim().toLowerCase() : endpoints.dbType;
    const dbLabel =
        detectedDbType === 'postgres'
            ? 'Database (PostgreSQL)'
            : detectedDbType === 'sqlite'
                ? 'Database (SQLite)'
                : 'Database (MariaDB / Postgres)';

    const allIds: Array<{ id: HealthCheckItem['id']; label: string }> = [
        { id: 'python', label: 'Python Interpreter' },
        { id: 'bench', label: 'Bench CLI' },
        { id: 'node', label: 'Node.js' },
        { id: 'yarn', label: 'Yarn' },
        { id: 'database', label: dbLabel },
        { id: 'redis', label: 'Redis' },
        { id: 'workers', label: 'Background Workers' },
        { id: 'scheduler', label: 'Scheduler' },
    ];

    if (!options.isTrusted) {
        return {
            benchRoot: options.benchRoot,
            trusted: false,
            observedAt,
            checks: allIds.map((item) => ({
                id: item.id,
                label: item.label,
                status: 'denied',
                detail: 'Executable probes are disabled in untrusted workspaces.',
            })),
        };
    }

    if (options.signal?.aborted) {
        return {
            benchRoot: options.benchRoot,
            trusted: true,
            observedAt,
            checks: allIds.map((item) => ({
                id: item.id,
                label: item.label,
                status: 'unknown',
                detail: 'Probe cancelled.',
            })),
        };
    }

    const runner = options.runner ?? createNodeHealthProbeRunner();
    const pyCmd = options.pythonExecutable || 'python3';
    const benchCmd = options.benchExecutable || 'bench';

    const [pyRes, benchRes, nodeRes, yarnRes, dbCheck, redisCheck] = await Promise.all([
        runner.runProbe(pyCmd, ['--version'], options.benchRoot),
        runner.runProbe(benchCmd, ['--version'], options.benchRoot),
        runner.runProbe('node', ['--version'], options.benchRoot),
        runner.runProbe('yarn', ['--version'], options.benchRoot),
        probeDatabaseHealth(endpoints, detectedDbType, dbLabel, runner, options.benchRoot),
        probeRedisHealth(endpoints, runner, options.benchRoot),
    ]);

    const checks: HealthCheckItem[] = [
        classifyProbeResult(
            'python',
            'Python Interpreter',
            pyRes,
            'Select a Python 3.11+ interpreter or set frappe-vscode.interpreter.',
        ),
        classifyProbeResult(
            'bench',
            'Bench CLI',
            benchRes,
            'Install frappe-bench or set frappe-vscode.benchExecutable.',
        ),
        classifyProbeResult('node', 'Node.js', nodeRes, 'Install Node.js LTS required by Frappe asset builds.'),
        classifyProbeResult('yarn', 'Yarn', yarnRes, 'Install Yarn for Frappe frontend asset builds.'),
        dbCheck,
        redisCheck,
        {
            id: 'workers',
            label: 'Background Workers',
            status: 'unknown',
            detail: 'Not probed passively; start Bench dev server or inspect live site status.',
        },
        {
            id: 'scheduler',
            label: 'Scheduler',
            status: 'unknown',
            detail: 'Scheduler state is site-scoped and not inferred from worker status.',
        },
    ];

    return {
        benchRoot: options.benchRoot,
        trusted: true,
        observedAt,
        checks,
    };
}

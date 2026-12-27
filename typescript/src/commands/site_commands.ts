import * as fs from 'node:fs';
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
        note: 'Preview only — the extension never runs sudo or edits /etc/hosts automatically.',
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

export interface HealthProbeRunner {
    runProbe(command: string, args: readonly string[], cwd?: string): Promise<HealthProbeOutput>;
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
    };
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
            detail: result.output?.split(/\r?\n/)[0]?.trim() || 'Available',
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
        detail: result.error?.split(/\r?\n/)[0]?.trim() || 'Probe failed',
        repairHint,
    };
}

/**
 * F009: Read-only environment health probes.
 * Never executes subprocesses in an untrusted workspace and never installs software silently.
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
    const detectedDbType = (() => {
        if (options.dbType) {
            return options.dbType.trim().toLowerCase();
        }
        if (options.benchRoot) {
            const site = options.activeSite?.trim();
            if (site) {
                const modes = inspectSiteEffectiveModes(options.benchRoot, site);
                if (modes.dbType) {
                    return modes.dbType.trim().toLowerCase();
                }
            }
            const commonCfg = readJsonRecordSafe(path.resolve(options.benchRoot, 'sites', 'common_site_config.json'));
            if (typeof commonCfg?.db_type === 'string') {
                return commonCfg.db_type.trim().toLowerCase();
            }
        }
        return 'mariadb';
    })();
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

    const dbProbePromise: Promise<HealthProbeOutput> =
        detectedDbType === 'postgres'
            ? runner.runProbe('pg_isready', [], options.benchRoot)
            : detectedDbType === 'sqlite'
              ? Promise.resolve({ ok: true, output: 'SQLite file-backed database configured' })
              : runner.runProbe('mysqladmin', ['ping'], options.benchRoot);

    const [pyRes, benchRes, nodeRes, yarnRes, dbRes, redisRes] = await Promise.all([
        runner.runProbe(pyCmd, ['--version'], options.benchRoot),
        runner.runProbe(benchCmd, ['--version'], options.benchRoot),
        runner.runProbe('node', ['--version'], options.benchRoot),
        runner.runProbe('yarn', ['--version'], options.benchRoot),
        dbProbePromise,
        runner.runProbe('redis-cli', ['ping'], options.benchRoot),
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
        classifyProbeResult(
            'database',
            dbLabel,
            dbRes,
            detectedDbType === 'postgres'
                ? 'Ensure PostgreSQL is running and pg_isready is installed.'
                : 'Ensure your configured MariaDB or PostgreSQL service is running.',
        ),
        classifyProbeResult('redis', 'Redis', redisRes, 'Ensure Redis cache/queue services are running.'),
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

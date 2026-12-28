import * as cp from 'node:child_process';
import * as fs from 'fs/promises';
import * as path from 'path';

/**
 * Pure helpers for pre-run Frappe test gates:
 * 1. Checking `allow_tests` in `site_config.json` / `common_site_config.json`
 *    (discards parsed JSON immediately so no site secrets are ever retained).
 * 2. Collecting `[tool.bench.dev-dependencies]` / `dev-requirements.txt` and
 *    verifying installed Python distributions via a single async `importlib.metadata` probe.
 */

export const SiteAllowTestsState = {
    Enabled: 'enabled',
    Disabled: 'disabled',
    Unknown: 'unknown',
} as const;
export type SiteAllowTestsState = (typeof SiteAllowTestsState)[keyof typeof SiteAllowTestsState];

const SITE_NAME_SAFE_RE = /^[A-Za-z0-9][A-Za-z0-9._-]*$/;
const SAFE_PKG_NAME_RE = /^[A-Za-z0-9][A-Za-z0-9._-]*$/;
const TOML_SECTION_RE = /^\s*\[([^\]]+)\]\s*(?:#.*)?$/;
const TOML_KEY_RE = /^\s*(?:"([^"]+)"|'([^']+)'|([A-Za-z0-9._-]+))\s*=/;
const REQ_PKG_RE = /^\s*([A-Za-z0-9][A-Za-z0-9._-]*)/;

export function isValidSiteName(site: string): boolean {
    if (!site || site.includes('..') || site.includes('/') || site.includes('\\')) {
        return false;
    }
    return SITE_NAME_SAFE_RE.test(site);
}

function parseAllowTestsValue(rawJson: string | undefined): boolean | undefined {
    if (!rawJson) {
        return undefined;
    }
    try {
        const parsed: unknown = JSON.parse(rawJson);
        if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
            return undefined;
        }
        const record = parsed as Record<string, unknown>;
        if (!('allow_tests' in record)) {
            return undefined;
        }
        const val = record.allow_tests;
        if (typeof val === 'boolean') {
            return val;
        }
        if (typeof val === 'number') {
            return val !== 0;
        }
        return false;
    } catch {
        return undefined;
    }
}

export function readAllowTestsConfig(siteConfigJson?: string, commonSiteConfigJson?: string): SiteAllowTestsState {
    const siteVal = parseAllowTestsValue(siteConfigJson);
    if (siteVal !== undefined) {
        return siteVal ? SiteAllowTestsState.Enabled : SiteAllowTestsState.Disabled;
    }
    const commonVal = parseAllowTestsValue(commonSiteConfigJson);
    if (commonVal !== undefined) {
        return commonVal ? SiteAllowTestsState.Enabled : SiteAllowTestsState.Disabled;
    }

    const hadValidJson = isValidJsonObject(siteConfigJson) || isValidJsonObject(commonSiteConfigJson);
    return hadValidJson ? SiteAllowTestsState.Disabled : SiteAllowTestsState.Unknown;
}

function isValidJsonObject(rawJson: string | undefined): boolean {
    if (!rawJson) {
        return false;
    }
    try {
        const parsed: unknown = JSON.parse(rawJson);
        return Boolean(parsed && typeof parsed === 'object' && !Array.isArray(parsed));
    } catch {
        return false;
    }
}

async function safeReadText(filePath: string): Promise<string | undefined> {
    try {
        return await fs.readFile(filePath, 'utf8');
    } catch {
        return undefined;
    }
}

export async function checkSiteAllowTests(benchRoot: string, site: string): Promise<SiteAllowTestsState> {
    if (!benchRoot || !isValidSiteName(site)) {
        return SiteAllowTestsState.Unknown;
    }
    const sitesDir = path.resolve(benchRoot, 'sites');
    const siteConfigPath = path.resolve(sitesDir, site, 'site_config.json');
    if (!siteConfigPath.startsWith(`${sitesDir}${path.sep}`)) {
        return SiteAllowTestsState.Unknown;
    }
    const commonConfigPath = path.resolve(sitesDir, 'common_site_config.json');

    const [siteRaw, commonRaw] = await Promise.all([safeReadText(siteConfigPath), safeReadText(commonConfigPath)]);
    return readAllowTestsConfig(siteRaw, commonRaw);
}

/**
 * Extract package names from `[tool.bench.dev-dependencies]` in `pyproject.toml`,
 * matching what `bench setup requirements --dev` installs.
 */
export function parseBenchDevDependenciesFromPyproject(tomlText: string): string[] {
    const pkgs: string[] = [];
    let inDevDeps = false;

    for (const rawLine of tomlText.split(/\r?\n/)) {
        const trimmed = rawLine.trim();
        if (!trimmed || trimmed.startsWith('#')) {
            continue;
        }
        const sectionMatch = trimmed.match(TOML_SECTION_RE);
        if (sectionMatch) {
            inDevDeps = sectionMatch[1].trim() === 'tool.bench.dev-dependencies';
            continue;
        }
        if (!inDevDeps) {
            continue;
        }
        const keyMatch = trimmed.match(TOML_KEY_RE);
        const pkg = (keyMatch?.[1] ?? keyMatch?.[2] ?? keyMatch?.[3] ?? '').trim();
        if (pkg && SAFE_PKG_NAME_RE.test(pkg)) {
            pkgs.push(pkg);
        }
    }
    return pkgs;
}

/**
 * Extract package names from `dev-requirements.txt`.
 */
export function parseDevRequirementsTxt(text: string): string[] {
    const pkgs: string[] = [];
    for (const rawLine of text.split(/\r?\n/)) {
        const noComment = rawLine.split('#')[0].trim();
        if (!noComment || noComment.startsWith('-')) {
            continue;
        }
        const match = noComment.match(REQ_PKG_RE);
        if (match && SAFE_PKG_NAME_RE.test(match[1])) {
            pkgs.push(match[1]);
        }
    }
    return pkgs;
}

function normalizeDistName(name: string): string {
    return name
        .trim()
        .toLowerCase()
        .replace(/[_.-]+/g, '-');
}

export async function collectAppDevDependencies(appPaths: readonly string[]): Promise<string[]> {
    const unique = new Map<string, string>();
    for (const appPath of appPaths) {
        if (!appPath) {
            continue;
        }
        const [tomlRaw, reqRaw] = await Promise.all([
            safeReadText(path.join(appPath, 'pyproject.toml')),
            safeReadText(path.join(appPath, 'dev-requirements.txt')),
        ]);
        const found = [
            ...(tomlRaw ? parseBenchDevDependenciesFromPyproject(tomlRaw) : []),
            ...(reqRaw ? parseDevRequirementsTxt(reqRaw) : []),
        ];
        for (const pkg of found) {
            const key = normalizeDistName(pkg);
            if (!unique.has(key)) {
                unique.set(key, key);
            }
        }
    }
    return Array.from(unique.values()).sort((a, b) => a.localeCompare(b));
}

export type PythonProbeExecResult = { status: number | null; stdout?: string; error?: Error };
export type PythonProbeExecFn = (
    file: string,
    args: readonly string[],
) => PythonProbeExecResult | Promise<PythonProbeExecResult>;

const CHECK_DISTS_PY = [
    'import importlib.metadata as m, json, sys',
    'missing = []',
    'for pkg in sys.argv[1:]:',
    '    try: m.version(pkg)',
    '    except m.PackageNotFoundError: missing.append(pkg)',
    'print(json.dumps(missing))',
].join('\n');

function defaultPythonProbeExec(file: string, args: readonly string[]): Promise<PythonProbeExecResult> {
    return new Promise((resolve) => {
        cp.execFile(file, args, { encoding: 'utf8', timeout: 8000 }, (error, stdout) => {
            if (error) {
                const code = typeof error.code === 'number' ? error.code : null;
                resolve(code !== null ? { status: code, stdout } : { status: null, stdout, error });
                return;
            }
            resolve({ status: 0, stdout });
        });
    });
}

/**
 * Return the subset of `packages` not installed in `pythonPath` using a single
 * async `importlib.metadata` probe (no shell, no network).
 */
export async function findMissingPythonPackages(
    pythonPath: string,
    packages: readonly string[],
    execFn: PythonProbeExecFn = defaultPythonProbeExec,
): Promise<string[]> {
    const valid = packages.filter((pkg) => SAFE_PKG_NAME_RE.test(pkg));
    if (!pythonPath.trim() || valid.length === 0) {
        return [];
    }
    try {
        const res = await execFn(pythonPath, ['-c', CHECK_DISTS_PY, ...valid]);
        if (res.error || res.status !== 0 || !res.stdout) {
            return [];
        }
        const parsed: unknown = JSON.parse(res.stdout.trim());
        if (!Array.isArray(parsed)) {
            return [];
        }
        return parsed.filter((item): item is string => typeof item === 'string' && item.length > 0);
    } catch {
        return [];
    }
}

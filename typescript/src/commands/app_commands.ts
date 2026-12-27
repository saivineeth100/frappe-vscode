import * as fs from 'node:fs';
import * as path from 'node:path';

/**
 * Cohesive App Management (F004) & New App Wizard (F014) core logic.
 *
 * Keeps local repository presence/metadata strictly separate from per-site
 * installed app lists. Never exposes URL credentials in previews or history,
 * and never performs implicit checkouts, overwrites, or installs.
 */

const NEW_APP_NAME_RE = /^[a-z][a-z0-9_]{0,63}$/;
const GIT_BRANCH_RE = /^[A-Za-z0-9._/-]{1,128}$/;

export interface NewAppValidationResult {
    ok: boolean;
    reason?: string;
    canonicalAppPath?: string;
}

export function validateNewAppName(benchRoot: string, appName: string): NewAppValidationResult {
    const trimmed = appName.trim();
    if (!NEW_APP_NAME_RE.test(trimmed)) {
        return {
            ok: false,
            reason: 'App name must be lowercase snake_case starting with a letter (e.g., my_custom_app).',
        };
    }
    const appsDir = path.resolve(benchRoot, 'apps');
    const candidate = path.resolve(appsDir, trimmed);
    const rel = path.relative(appsDir, candidate);
    if (rel.startsWith('..') || path.isAbsolute(rel) || rel !== trimmed) {
        return { ok: false, reason: 'App path escapes the authorized bench apps/ directory.' };
    }
    if (fs.existsSync(candidate)) {
        return { ok: false, reason: `App "${trimmed}" already exists under apps/.` };
    }
    return { ok: true, canonicalAppPath: candidate };
}

/**
 * Strips embedded username/password/token userinfo from Git remote URLs
 * before displaying them in confirmation dialogs, previews, or logs.
 */
export function sanitizeRemoteUrlForDisplay(rawUrl: string): string {
    const trimmed = rawUrl.trim();
    try {
        const parsed = new URL(trimmed);
        parsed.username = '';
        parsed.password = '';
        return parsed.toString();
    } catch {
        return trimmed.replace(/([a-z]+:\/\/)([^/@]+)@/gi, '$1');
    }
}

export function validateGitBranch(branch: string): { ok: boolean; reason?: string } {
    const clean = branch.trim();
    if (!clean) {
        return { ok: true };
    }
    if (!GIT_BRANCH_RE.test(clean) || clean.startsWith('-') || clean.includes('..')) {
        return {
            ok: false,
            reason: `Invalid Git branch name "${clean}". Only letters, digits, ".", "_", "/", and "-" are allowed (no leading "-" or "..").`,
        };
    }
    return { ok: true };
}

const SAFE_APP_SLUG_RE = /^[A-Za-z0-9][A-Za-z0-9._-]*(?:\/[A-Za-z0-9][A-Za-z0-9._-]*)?$/;
const SAFE_SCP_GIT_RE = /^[A-Za-z0-9._-]+@[A-Za-z0-9._-]+:[A-Za-z0-9._/-]+(?:\.git)?$/;
const UNSAFE_REPO_META_RE = /[\s;|&`$<>\\'"\0\r\n]/;

function isSafeRepoUrlOrSlug(raw: string): boolean {
    if (!raw || raw.startsWith('-') || UNSAFE_REPO_META_RE.test(raw)) {
        return false;
    }
    const lower = raw.toLowerCase();
    if (lower.includes('ext::') || lower.startsWith('file:')) {
        return false;
    }
    if (SAFE_APP_SLUG_RE.test(raw) && !raw.includes('..')) {
        return true;
    }
    if (SAFE_SCP_GIT_RE.test(raw) && !raw.includes('..')) {
        return true;
    }
    try {
        const parsed = new URL(raw);
        if (
            parsed.protocol !== 'https:' &&
            parsed.protocol !== 'http:' &&
            parsed.protocol !== 'ssh:' &&
            parsed.protocol !== 'git:'
        ) {
            return false;
        }
        return Boolean(parsed.hostname);
    } catch {
        return false;
    }
}

export function validateGetAppArgs(
    repoUrl: string,
    branch?: string,
): { ok: true; argv: string[] } | { ok: false; reason: string } {
    const cleanUrl = repoUrl.trim();
    if (!cleanUrl) {
        return { ok: false, reason: 'Repository URL or app slug must not be empty.' };
    }
    if (!isSafeRepoUrlOrSlug(cleanUrl)) {
        return {
            ok: false,
            reason: `Unsafe or unsupported repository URL/slug "${cleanUrl}". Use an app slug, https://, ssh://, git://, or git@host:org/repo.git (no leading "-", ext::, or file://).`,
        };
    }
    const cleanBranch = branch?.trim();
    if (cleanBranch) {
        const branchCheck = validateGitBranch(cleanBranch);
        if (!branchCheck.ok) {
            return { ok: false, reason: branchCheck.reason ?? 'Invalid Git branch name.' };
        }
    }
    const argv = ['get-app'];
    if (cleanBranch) {
        argv.push('--branch', cleanBranch);
    }
    argv.push(cleanUrl);
    return { ok: true, argv };
}

export function buildGetAppArgv(repoUrl: string, branch?: string): string[] {
    const validated = validateGetAppArgs(repoUrl, branch);
    if (!validated.ok) {
        throw new Error(validated.reason);
    }
    return validated.argv;
}

export function buildInstallAppArgv(siteName: string, appName: string): string[] {
    return ['--site', siteName.trim(), 'install-app', appName.trim()];
}

export function buildUninstallAppArgv(siteName: string, appName: string): string[] {
    return ['--site', siteName.trim(), 'uninstall-app', appName.trim(), '--yes'];
}

export interface NewAppWizardMetadata {
    readonly appName: string;
    readonly appTitle: string;
    readonly appDescription: string;
    readonly publisher: string;
    readonly email: string;
    readonly license: string;
}

export function buildNewAppArgv(appName: string): string[] {
    return ['new-app', appName.trim()];
}

export function formatNewAppSummary(meta: NewAppWizardMetadata, targetPath: string): string {
    return [
        `App: ${meta.appName} (${meta.appTitle})`,
        `Target: ${targetPath}`,
        `Description: ${meta.appDescription}`,
        `Publisher: ${meta.publisher} <${meta.email}>`,
        `License: ${meta.license}`,
    ].join('\n');
}

import { runTier0Probe } from './effects';
import { validateSiteName } from './site_commands';

export interface RepoAppEntry {
    readonly name: string;
    readonly path: string;
    readonly hasGitDir: boolean;
    readonly gitBranch?: string;
}

export interface RepoGitStatus {
    readonly branch?: string;
    readonly isDirty: boolean;
    readonly known: boolean;
}

function readGitHeadBranch(repoPath: string): string | undefined {
    try {
        const dotGit = path.join(repoPath, '.git');
        let headPath = path.join(dotGit, 'HEAD');
        if (fs.existsSync(dotGit) && fs.statSync(dotGit).isFile()) {
            const pointer = fs.readFileSync(dotGit, 'utf8').trim();
            const m = pointer.match(/^gitdir:\s*(.+)$/i);
            if (m) {
                headPath = path.resolve(repoPath, m[1].trim(), 'HEAD');
            }
        }
        if (!fs.existsSync(headPath)) {
            return undefined;
        }
        const head = fs.readFileSync(headPath, 'utf8').trim();
        const refMatch = head.match(/^ref:\s*refs\/heads\/(.+)$/);
        return refMatch ? refMatch[1] : head.slice(0, 12);
    } catch {
        return undefined;
    }
}

export async function inspectRepoGitStatus(repoPath: string): Promise<RepoGitStatus> {
    const branch = readGitHeadBranch(repoPath);
    const res = await runTier0Probe('git', ['status', '--porcelain'], { cwd: repoPath, timeoutMs: 2500 });
    if (!res.ok) {
        return { branch, isDirty: false, known: false };
    }
    return { branch, isDirty: res.stdout.trim().length > 0, known: true };
}

export interface BenchAppInventory {
    readonly benchRoot: string;
    readonly site?: string;
    readonly repoApps: RepoAppEntry[];
    readonly siteInstalledApps: string[];
    readonly siteInstalledKnown: boolean;
}

export function inspectBenchAppInventory(benchRoot: string, site?: string): BenchAppInventory {
    const resolvedBench = path.resolve(benchRoot);
    const appsDir = path.join(resolvedBench, 'apps');
    const repoApps: RepoAppEntry[] = [];

    try {
        if (fs.existsSync(appsDir)) {
            const entries = fs.readdirSync(appsDir, { withFileTypes: true });
            for (const entry of entries) {
                if (!entry.isDirectory() || entry.name.startsWith('.')) {
                    continue;
                }
                const fullPath = path.join(appsDir, entry.name);
                const hasGitDir = fs.existsSync(path.join(fullPath, '.git'));
                const gitBranch = hasGitDir ? readGitHeadBranch(fullPath) : undefined;
                repoApps.push({
                    name: entry.name,
                    path: fullPath,
                    hasGitDir,
                    ...(gitBranch ? { gitBranch } : {}),
                });
            }
        }
    } catch {
        // Keep repoApps partial/empty on inaccessible apps/ directory.
    }

    repoApps.sort((a, b) => a.name.localeCompare(b.name));

    let siteInstalledApps: string[] = [];
    let siteInstalledKnown = false;

    if (site && site.trim()) {
        const siteCheck = validateSiteName(resolvedBench, site);
        const siteAppsFile =
            siteCheck.ok && siteCheck.canonicalSitePath
                ? path.join(siteCheck.canonicalSitePath, 'apps.txt')
                : undefined;
        try {
            if (siteAppsFile && fs.existsSync(siteAppsFile)) {
                const lines = fs
                    .readFileSync(siteAppsFile, 'utf8')
                    .split(/\r?\n/)
                    .map((line) => line.trim())
                    .filter((line) => line.length > 0 && !line.startsWith('#'));
                siteInstalledApps = Array.from(new Set(lines));
                siteInstalledKnown = true;
            }
        } catch {
            siteInstalledKnown = false;
        }
    }

    return {
        benchRoot: resolvedBench,
        ...(site ? { site } : {}),
        repoApps,
        siteInstalledApps,
        siteInstalledKnown,
    };
}

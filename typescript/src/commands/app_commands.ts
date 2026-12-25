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

export function buildGetAppArgv(repoUrl: string, branch?: string): string[] {
    const argv = ['get-app'];
    const cleanBranch = branch?.trim();
    if (cleanBranch && GIT_BRANCH_RE.test(cleanBranch)) {
        argv.push('--branch', cleanBranch);
    }
    argv.push(repoUrl.trim());
    return argv;
}

export function buildInstallAppArgv(siteName: string, appName: string): string[] {
    return ['--site', siteName.trim(), 'install-app', appName.trim()];
}

export function buildUninstallAppArgv(siteName: string, appName: string): string[] {
    return ['--site', siteName.trim(), 'uninstall-app', appName.trim(), '--yes'];
}

export function buildNewAppArgv(appName: string): string[] {
    return ['new-app', appName.trim()];
}

export interface RepoAppEntry {
    readonly name: string;
    readonly path: string;
    readonly hasGitDir: boolean;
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
                repoApps.push({
                    name: entry.name,
                    path: fullPath,
                    hasGitDir: fs.existsSync(path.join(fullPath, '.git')),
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
        const siteAppsFile = path.join(resolvedBench, 'sites', site.trim(), 'apps.txt');
        try {
            if (fs.existsSync(siteAppsFile)) {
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

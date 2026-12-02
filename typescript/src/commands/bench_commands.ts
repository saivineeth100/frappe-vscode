import * as cp from 'child_process';
import * as fs from 'fs-extra';
import * as path from 'path';

export interface BenchDiscoveryResult {
    benchLocation?: string;
    mode: 'bench' | 'single_app' | 'none';
}

const ANSI_ESCAPE_RE = /\x1B\[[0-9;]*[A-Za-z]/g;

function parseBenchFindOutput(stdout: string): string | undefined {
    const cleanLines = stdout
        .replace(ANSI_ESCAPE_RE, '')
        .split(/\r?\n/)
        .map((line) => line.trim())
        .filter(Boolean);
    for (let i = cleanLines.length - 1; i >= 0; i -= 1) {
        const line = cleanLines[i];
        const foundAtMatch = line.match(/^Bench found at\s+(.+)$/i);
        if (foundAtMatch) {
            return foundAtMatch[1].trim();
        }
        const suffixMatch = line.match(/^(.+?)\s+found!$/i);
        if (suffixMatch) {
            return suffixMatch[1].trim();
        }
    }
    return undefined;
}

function runBenchFindAsync(cwd?: string): Promise<string | undefined> {
    return new Promise((resolve) => {
        cp.execFile('bench', ['find'], { cwd, timeout: 3000, encoding: 'utf8' }, (err, stdout) => {
            if (err || !stdout) {
                resolve(undefined);
                return;
            }
            resolve(parseBenchFindOutput(stdout));
        });
    });
}

async function isBenchDirectory(candidate: string): Promise<boolean> {
    const appsDir = path.join(candidate, 'apps');
    if (!(await fs.pathExists(appsDir))) {
        return false;
    }
    return (
        (await fs.pathExists(path.join(candidate, 'sites'))) ||
        (await fs.pathExists(path.join(candidate, 'Procfile')))
    );
}

async function isSingleAppDirectory(candidate: string): Promise<boolean> {
    if (
        (await fs.pathExists(path.join(candidate, 'hooks.py'))) ||
        (await fs.pathExists(path.join(candidate, 'modules.txt')))
    ) {
        return true;
    }
    const baseApp = path.join(candidate, path.basename(candidate));
    if (
        (await fs.pathExists(path.join(baseApp, 'hooks.py'))) ||
        (await fs.pathExists(path.join(baseApp, 'modules.txt')))
    ) {
        return true;
    }
    try {
        const entries = await fs.readdir(candidate, { withFileTypes: true });
        for (const entry of entries) {
            if (!entry.isDirectory() || entry.name.startsWith('.') || entry.name === 'node_modules') {
                continue;
            }
            const sub = path.join(candidate, entry.name);
            if (
                (await fs.pathExists(path.join(sub, 'hooks.py'))) ||
                (await fs.pathExists(path.join(sub, 'modules.txt')))
            ) {
                return true;
            }
        }
    } catch {
        return false;
    }
    return false;
}

export async function discoverBenchLocation(
    workspaceRoots: readonly string[],
    configuredBenchPath?: string,
): Promise<BenchDiscoveryResult> {
    const trimmed = configuredBenchPath?.trim();
    if (trimmed && (await fs.pathExists(trimmed))) {
        return { benchLocation: trimmed, mode: 'bench' };
    }

    for (const root of workspaceRoots) {
        let current = path.resolve(root);
        for (let depth = 0; depth < 5; depth += 1) {
            if (await isBenchDirectory(current)) {
                return { benchLocation: current, mode: 'bench' };
            }
            const parent = path.dirname(current);
            if (parent === current) {
                break;
            }
            current = parent;
        }
    }

    const fromCli = await runBenchFindAsync(workspaceRoots[0]);
    if (fromCli && (await fs.pathExists(fromCli))) {
        return { benchLocation: fromCli, mode: 'bench' };
    }

    for (const root of workspaceRoots) {
        if (await isSingleAppDirectory(root)) {
            return { benchLocation: undefined, mode: 'single_app' };
        }
    }

    return { benchLocation: undefined, mode: 'none' };
}

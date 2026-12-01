import * as cp from 'child_process';
import * as fs from 'fs-extra';
import * as path from 'path';
import * as vscode from 'vscode';

export interface BenchDiscoveryResult {
    benchLocation?: string;
    mode: 'bench' | 'single_app' | 'none';
}

export function benchcommandsRunner(command: string, args: string | null = null): string | undefined {
    try {
        const operation = command + ' ' + args;
        const cmd = 'bench ' + (args === null ? command : operation);
        const cwd = vscode.workspace.workspaceFolders?.[0]?.uri.fsPath;
        const proc = cp.spawnSync(cmd, {
            cwd,
            shell: true,
            encoding: 'utf8',
            timeout: 3000,
        });
        if (proc.status !== 0) {
            return undefined;
        }
        const procData = proc.stdout ? proc.stdout.toString().trim() : '';
        return procData || undefined;
    } catch {
        return undefined;
    }
}

export function runBenchFindCommand(): string | undefined {
    const resp = benchcommandsRunner('find');
    const cleaned = resp?.replace(' found!', '').trim();
    return cleaned || undefined;
}

function runBenchFindAsync(cwd?: string): Promise<string | undefined> {
    return new Promise((resolve) => {
        cp.execFile('bench', ['find'], { cwd, timeout: 3000, encoding: 'utf8' }, (err, stdout) => {
            if (err || !stdout) {
                resolve(undefined);
                return;
            }
            const cleaned = stdout.replace(' found!', '').trim();
            resolve(cleaned || undefined);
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

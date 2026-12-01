import * as cp from 'child_process';
import * as vscode from 'vscode';

export function benchcommandsRunner(command: string, args: string | null = null): string | undefined {
    try {
        const operation = command + ' ' + args;
        const cmd = 'bench ' + (args === null ? command : operation);
        const cwd = vscode.workspace.workspaceFolders?.[0]?.uri.fsPath;
        const proc = cp.spawnSync(cmd, {
            cwd,
            shell: true,
            encoding: 'utf8',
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
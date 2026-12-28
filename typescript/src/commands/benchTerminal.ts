import * as path from 'node:path';
import * as vscode from 'vscode';
import { dispatchTerminalCommand, formatBenchCommand } from './bench_terminal_core';

export interface LaunchBenchTerminalOptions {
    /** Reuse a single open terminal per bench root instead of creating a new tab each run. */
    readonly reuse?: boolean;
}

const reusableTerminals = new Map<string, vscode.Terminal>();
let closeListenerRegistered = false;

function normalizeBenchKey(cwd: string): string {
    const resolved = path.resolve(cwd);
    return process.platform === 'win32' ? resolved.toLowerCase() : resolved;
}

function ensureCloseListener(): void {
    if (closeListenerRegistered) {
        return;
    }
    closeListenerRegistered = true;
    vscode.window.onDidCloseTerminal((closed) => {
        for (const [key, term] of reusableTerminals.entries()) {
            if (term === closed) {
                reusableTerminals.delete(key);
            }
        }
    });
}

function getOrCreateTerminal(name: string, cwd: string, reuse: boolean): vscode.Terminal {
    if (!reuse) {
        return vscode.window.createTerminal({
            name,
            cwd,
            hideFromUser: true,
            isTransient: true,
        });
    }
    ensureCloseListener();
    const key = normalizeBenchKey(cwd);
    const existing = reusableTerminals.get(key);
    if (existing && vscode.window.terminals.includes(existing)) {
        return existing;
    }
    const created = vscode.window.createTerminal({ name, cwd });
    reusableTerminals.set(key, created);
    return created;
}

/**
 * Shared VS Code terminal launcher for bench CLI commands.
 * Reuses shell-integration-aware command dispatch with a safe sendText fallback.
 */
export function launchBenchTerminal(
    name: string,
    cwd: string,
    executable: string,
    args: readonly string[],
    options?: LaunchBenchTerminalOptions,
): vscode.Terminal {
    const command = formatBenchCommand(executable, args, vscode.env.shell, process.platform);
    const term = getOrCreateTerminal(name, cwd, Boolean(options?.reuse));
    term.show();

    let shellIntegration = term.shellIntegration;
    dispatchTerminalCommand(
        {
            hasShellIntegration: () => Boolean(shellIntegration ?? term.shellIntegration),
            executeCommand: (cmd) => {
                const integration = shellIntegration ?? term.shellIntegration;
                if (integration) {
                    integration.executeCommand(cmd);
                } else {
                    term.sendText(cmd, true);
                }
            },
            sendText: (cmd) => term.sendText(cmd, true),
            onShellIntegrationReady: (listener) =>
                vscode.window.onDidChangeTerminalShellIntegration((event) => {
                    if (event.terminal === term) {
                        shellIntegration = event.shellIntegration;
                        listener();
                    }
                }),
            onClosed: (listener) =>
                vscode.window.onDidCloseTerminal((closed) => {
                    if (closed === term) {
                        listener();
                    }
                }),
        },
        command,
    );
    return term;
}

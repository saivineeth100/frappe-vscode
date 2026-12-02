export interface TerminalDispatchAdapter {
    hasShellIntegration(): boolean;
    executeCommand(command: string): void;
    sendText(command: string): void;
    onShellIntegrationReady(listener: () => void): { dispose(): void };
    onClosed(listener: () => void): { dispose(): void };
}

const SAFE_POSIX_TOKEN_RE = /^[A-Za-z0-9_./:@=-]+$/;
const SAFE_WINDOWS_TOKEN_RE = /^[A-Za-z0-9_./:\\@=-]+$/;

function isPowerShell(shellPath: string | undefined, platform: string): boolean {
    if (!shellPath) {
        return platform === 'win32';
    }
    const base = shellPath.replace(/\\/g, '/').split('/').pop()?.toLowerCase() ?? '';
    return base === 'pwsh' || base === 'pwsh.exe' || base === 'powershell' || base === 'powershell.exe';
}

function isCmdShell(shellPath: string | undefined): boolean {
    if (!shellPath) {
        return false;
    }
    const base = shellPath.replace(/\\/g, '/').split('/').pop()?.toLowerCase() ?? '';
    return base === 'cmd' || base === 'cmd.exe';
}

function quoteShellToken(token: string, shellPath: string | undefined, platform: string): string {
    const isWin = platform === 'win32' && (!shellPath || isPowerShell(shellPath, platform) || isCmdShell(shellPath));
    const safeRe = isWin ? SAFE_WINDOWS_TOKEN_RE : SAFE_POSIX_TOKEN_RE;
    if (safeRe.test(token)) {
        return token;
    }
    if (isCmdShell(shellPath)) {
        return `"${token.replace(/"/g, '""')}"`;
    }
    return `'${token.replace(/'/g, isWin ? "''" : "'\\''")}'`;
}

/**
 * Formats an executable and argument list for interactive terminal execution
 * while leaving simple tokens unquoted so commands look clean in any shell.
 */
export function formatBenchCommand(
    executable: string,
    args: readonly string[],
    shellPath?: string,
    platform: string = process.platform,
): string {
    const quotedExe = quoteShellToken(executable, shellPath, platform);
    const exeNeedsCallOp =
        isPowerShell(shellPath, platform) && (quotedExe.startsWith("'") || quotedExe.startsWith('"'));
    const head = exeNeedsCallOp ? `& ${quotedExe}` : quotedExe;
    const tail = args.map((arg) => quoteShellToken(arg, shellPath, platform));
    return [head, ...tail].join(' ');
}

/**
 * Dispatches a terminal command once shell integration is ready, falling back
 * to `sendText` after `fallbackDelayMs` when shell integration is unavailable.
 */
export function dispatchTerminalCommand(
    adapter: TerminalDispatchAdapter,
    command: string,
    fallbackDelayMs = 450,
): () => void {
    let settled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let readySub: { dispose(): void } | undefined;
    let closeSub: { dispose(): void } | undefined;

    const cleanup = () => {
        if (timer !== undefined) {
            clearTimeout(timer);
            timer = undefined;
        }
        readySub?.dispose();
        readySub = undefined;
        closeSub?.dispose();
        closeSub = undefined;
    };

    if (adapter.hasShellIntegration()) {
        settled = true;
        adapter.executeCommand(command);
        return cleanup;
    }

    readySub = adapter.onShellIntegrationReady(() => {
        if (settled) {
            return;
        }
        settled = true;
        cleanup();
        adapter.executeCommand(command);
    });

    closeSub = adapter.onClosed(() => {
        if (settled) {
            return;
        }
        settled = true;
        cleanup();
    });

    timer = setTimeout(() => {
        if (settled) {
            return;
        }
        settled = true;
        cleanup();
        adapter.sendText(command);
    }, fallbackDelayMs);

    return cleanup;
}

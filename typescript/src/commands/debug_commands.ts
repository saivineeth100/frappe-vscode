import * as cp from 'node:child_process';
import * as net from 'node:net';
import { readBenchWebserverPort } from './site_commands';

/**
 * Pure One-Click debugpy configuration builder, additive launch.json merger,
 * and non-installing debugpy/port probes (F064).
 * Never installs debugpy implicitly; distinguishes extension-owned Stop vs external Detach.
 */

export type DebugTargetKind = 'web' | 'worker' | 'test' | 'patch';
export type DebugStopMode = 'stop' | 'detach';

export interface DebugpyConfigRequest {
    targetKind: DebugTargetKind;
    benchRoot: string;
    site: string;
    pythonPath: string;
    port?: number;
    moduleDotted?: string;
    testClass?: string;
    testMethod?: string;
    testSelectors?: readonly string[];
    patchModule?: string;
    attachExternal?: boolean;
}

export interface DebugpyLaunchConfig {
    name: string;
    type: 'debugpy';
    request: 'launch' | 'attach';
    cwd?: string;
    python?: string;
    module?: string;
    args?: string[];
    connect?: { host: string; port: number };
    pathMappings?: Array<{ localRoot: string; remoteRoot: string }>;
    justMyCode: boolean;
    stopMode: DebugStopMode;
}

export interface DebugpyProbeResult {
    readonly importable: boolean;
    readonly error?: string;
}

export type DebugpyExecResult = { status: number | null; stderr?: string; error?: Error };
export type DebugpyExecFn = (file: string, args: readonly string[]) => DebugpyExecResult | Promise<DebugpyExecResult>;

function defaultAsyncExec(file: string, args: readonly string[]): Promise<DebugpyExecResult> {
    return new Promise((resolve) => {
        cp.execFile(file, args, { encoding: 'utf8', timeout: 5000 }, (error, _stdout, stderr) => {
            if (error) {
                const exitCode = typeof error.code === 'number' ? error.code : null;
                if (exitCode !== null) {
                    resolve({ status: exitCode, stderr });
                } else {
                    resolve({ status: null, stderr, error });
                }
                return;
            }
            resolve({ status: 0, stderr });
        });
    });
}

export async function probeDebugpyImportable(
    pythonPath: string,
    execFn: DebugpyExecFn = defaultAsyncExec,
): Promise<DebugpyProbeResult> {
    if (!pythonPath.trim()) {
        return { importable: false, error: 'Python interpreter path is empty.' };
    }
    try {
        const res = await execFn(pythonPath, ['-c', 'import debugpy']);
        if (res.error) {
            return { importable: false, error: res.error.message };
        }
        if (res.status === 0) {
            return { importable: true };
        }
        return {
            importable: false,
            error:
                (res.stderr || '').trim() ||
                `debugpy is not installed in "${pythonPath}". Install manually with: "${pythonPath}" -m pip install debugpy`,
        };
    } catch (err) {
        return { importable: false, error: err instanceof Error ? err.message : String(err) };
    }
}

export function checkTcpPortAvailable(
    port: number,
    host = '127.0.0.1',
): Promise<{ available: boolean; error?: string }> {
    return new Promise((resolve) => {
        const srv = net.createServer();
        srv.unref();
        srv.once('error', (err: NodeJS.ErrnoException) => {
            resolve({
                available: false,
                error: err.code === 'EADDRINUSE' ? `Port ${port} is already in use.` : err.message,
            });
        });
        srv.once('listening', () => {
            srv.close(() => resolve({ available: true }));
        });
        try {
            srv.listen(port, host);
        } catch (err) {
            resolve({ available: false, error: err instanceof Error ? err.message : String(err) });
        }
    });
}

export function buildDebugpyConfig(req: DebugpyConfigRequest): {
    ok: boolean;
    config?: DebugpyLaunchConfig;
    error?: string;
} {
    if (!req.benchRoot.trim() || !req.site.trim() || !req.pythonPath.trim()) {
        return { ok: false, error: 'Bench root, active site, and verified Python interpreter are required.' };
    }
    const port = req.port ?? 5678;
    if (!Number.isInteger(port) || port < 1024 || port > 65535) {
        return { ok: false, error: `Invalid debugpy port: ${port}` };
    }

    if (req.attachExternal) {
        return {
            ok: true,
            config: {
                name: `Frappe: Attach ${req.targetKind} (${req.site})`,
                type: 'debugpy',
                request: 'attach',
                connect: { host: '127.0.0.1', port },
                pathMappings: [{ localRoot: req.benchRoot, remoteRoot: req.benchRoot }],
                justMyCode: false,
                stopMode: 'detach',
            },
        };
    }

    const args: string[] = ['--site', req.site];
    if (req.targetKind === 'web') {
        const webPort = readBenchWebserverPort(req.benchRoot, 8000);
        args.push('serve', '--port', String(webPort), '--noreload');
    } else if (req.targetKind === 'worker') {
        args.push('worker');
    } else if (req.targetKind === 'test') {
        args.push('run-tests');
        if (req.moduleDotted) {
            args.push('--module', req.moduleDotted);
        }
        const selectors =
            req.testSelectors && req.testSelectors.length > 0
                ? req.testSelectors
                : req.testClass
                  ? [req.testMethod ? `${req.testClass}.${req.testMethod}` : req.testClass]
                  : [];
        for (const selector of selectors) {
            if (selector.trim()) {
                args.push('--test', selector.trim());
            }
        }
    } else if (req.targetKind === 'patch') {
        if (!req.patchModule?.trim()) {
            return { ok: false, error: 'Patch dotted module path is required for patch debugging.' };
        }
        args.push('run-patch', req.patchModule.trim());
    }

    return {
        ok: true,
        config: {
            name: `Frappe: Debug ${req.targetKind} (${req.site})`,
            type: 'debugpy',
            request: 'launch',
            cwd: `${req.benchRoot}/sites`,
            python: req.pythonPath,
            module: 'frappe.utils.bench_helper',
            args: ['frappe', ...args],
            justMyCode: false,
            stopMode: 'stop',
        },
    };
}

export function mergeLaunchConfigAdditively(
    existingJsonText: string | undefined,
    newConfig: DebugpyLaunchConfig,
): { ok: boolean; updatedText?: string; error?: string } {
    let parsed: { version: string; configurations: Array<Record<string, unknown>> };
    if (!existingJsonText || !existingJsonText.trim()) {
        parsed = { version: '0.2.0', configurations: [] };
    } else {
        try {
            const raw = JSON.parse(existingJsonText) as Record<string, unknown>;
            if (!raw || typeof raw !== 'object' || !Array.isArray(raw.configurations)) {
                return { ok: false, error: 'Existing launch.json must contain a configurations array.' };
            }
            parsed = {
                version: typeof raw.version === 'string' ? raw.version : '0.2.0',
                configurations: [...(raw.configurations as Array<Record<string, unknown>>)],
            };
        } catch {
            return { ok: false, error: 'Existing launch.json is not valid JSON.' };
        }
    }

    // Strip internal stopMode metadata before writing standard VS Code launch.json
    const { stopMode: _stopMode, ...launchEntry } = newConfig;
    void _stopMode;
    const idx = parsed.configurations.findIndex((c) => c.name === launchEntry.name);
    if (idx >= 0) {
        parsed.configurations[idx] = launchEntry;
    } else {
        parsed.configurations.push(launchEntry);
    }
    return { ok: true, updatedText: JSON.stringify(parsed, null, 4) + '\n' };
}

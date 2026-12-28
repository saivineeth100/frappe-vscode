import * as cp from 'node:child_process';
import * as net from 'node:net';
import { buildRunTestsArgv, type RunTestsSelector } from '../testing/testSelectionPlanner';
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
    testMethods?: readonly string[];
    testSelector?: RunTestsSelector;
    moduleListFilePath?: string;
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

const SAFE_PYTHON_MODULE_RE = /^[A-Za-z_][A-Za-z0-9_.]*$/;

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

export async function probePythonModuleImportable(
    pythonPath: string,
    moduleName: string,
    execFn: DebugpyExecFn = defaultAsyncExec,
): Promise<DebugpyProbeResult> {
    if (!pythonPath.trim()) {
        return { importable: false, error: 'Python interpreter path is empty.' };
    }
    if (!SAFE_PYTHON_MODULE_RE.test(moduleName)) {
        return { importable: false, error: `Invalid Python module name: "${moduleName}".` };
    }
    try {
        const res = await execFn(pythonPath, ['-c', `import ${moduleName}`]);
        if (res.error) {
            return { importable: false, error: res.error.message };
        }
        if (res.status === 0) {
            return { importable: true };
        }
        const stderrLines = (res.stderr || '')
            .split(/\r?\n/)
            .map((line) => line.trim())
            .filter(Boolean);
        const lastLine = stderrLines[stderrLines.length - 1] ?? '';
        const cleanDetail = lastLine ? ` (${lastLine})` : '';
        return {
            importable: false,
            error: `${moduleName} is not installed in "${pythonPath}"${cleanDetail}. Install manually with: "${pythonPath}" -m pip install ${moduleName}`,
        };
    } catch (err) {
        return { importable: false, error: err instanceof Error ? err.message : String(err) };
    }
}

export function probeDebugpyImportable(
    pythonPath: string,
    execFn: DebugpyExecFn = defaultAsyncExec,
): Promise<DebugpyProbeResult> {
    return probePythonModuleImportable(pythonPath, 'debugpy', execFn);
}

export interface DebugAdapterCheck {
    readonly ready: boolean;
    readonly missingExtensionId?: string;
    readonly error?: string;
}

/**
 * Check whether any installed VS Code extension contributes the `debugpy` debug
 * adapter (for example `ms-python.debugpy`, which bundles its own `debugpy`
 * wheel for launch sessions without requiring `debugpy` in the bench venv).
 */
export function hasInstalledDebugpyAdapter(extensions: ReadonlyArray<{ readonly packageJSON?: unknown }>): boolean {
    for (const ext of extensions) {
        const pkg = ext.packageJSON as { contributes?: { debuggers?: unknown } } | undefined;
        const debuggers = pkg?.contributes?.debuggers;
        if (!Array.isArray(debuggers)) {
            continue;
        }
        if (
            debuggers.some(
                (entry) => entry && typeof entry === 'object' && (entry as { type?: unknown }).type === 'debugpy',
            )
        ) {
            return true;
        }
    }
    return false;
}

export async function checkDebugpyLaunchReady(
    pythonPath: string,
    hasDebugpyAdapterExtension: boolean,
    probeFn: (py: string) => Promise<DebugpyProbeResult> = probeDebugpyImportable,
): Promise<DebugAdapterCheck> {
    if (!pythonPath.trim()) {
        return { ready: false, error: 'Python interpreter path is empty.' };
    }
    if (hasDebugpyAdapterExtension) {
        return { ready: true };
    }
    const probe = await probeFn(pythonPath);
    if (probe.importable) {
        return { ready: true };
    }
    return {
        ready: false,
        missingExtensionId: 'ms-python.debugpy',
        error: 'The VS Code Python Debugger extension (ms-python.debugpy) is required to debug Frappe. Install it from Extensions and try again.',
    };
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

    let args: string[] = ['--site', req.site];
    if (req.targetKind === 'web') {
        const webPort = readBenchWebserverPort(req.benchRoot, 8000);
        args.push('serve', '--port', String(webPort), '--noreload');
    } else if (req.targetKind === 'worker') {
        args.push('worker');
    } else if (req.targetKind === 'test') {
        if (req.testSelector) {
            args = buildRunTestsArgv({
                site: req.site,
                selector: req.testSelector,
                verbose: true,
                moduleListFilePath: req.moduleListFilePath,
            });
        } else {
            args.push('--verbose', 'run-tests');
            if (req.moduleDotted) {
                args.push('--module', req.moduleDotted);
            }
            if (req.testClass?.trim()) {
                args.push('--case', req.testClass.trim());
            }
            const methods =
                req.testMethods && req.testMethods.length > 0
                    ? req.testMethods
                    : req.testMethod?.trim()
                      ? [req.testMethod.trim()]
                      : [];
            for (const method of methods) {
                if (method.trim()) {
                    args.push('--test', method.trim());
                }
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

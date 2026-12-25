/**
 * Pure One-Click debugpy configuration builder & additive launch.json merger (F064).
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
        args.push('serve', '--port', '8000', '--noreload');
    } else if (req.targetKind === 'worker') {
        args.push('worker');
    } else if (req.targetKind === 'test') {
        args.push('run-tests');
        if (req.moduleDotted) {
            args.push('--module', req.moduleDotted);
        }
        if (req.testClass) {
            const selector = req.testMethod ? `${req.testClass}.${req.testMethod}` : req.testClass;
            args.push('--test', selector);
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

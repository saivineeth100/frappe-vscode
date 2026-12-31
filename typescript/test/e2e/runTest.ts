import { execFileSync, spawn, type ChildProcess } from 'node:child_process';
import * as fs from 'node:fs';
import * as http from 'node:http';
import * as os from 'node:os';
import * as path from 'node:path';
import { downloadAndUnzipVSCode, resolveCliArgsFromVSCodeExecutablePath, runTests } from '@vscode/test-electron';

const DEFAULT_CONTAINER_BENCH = '/home/frappe/bench-data/frappe-bench';
const DEFAULT_SITE = 'frappe-vscode.localhost';
const DEFAULT_WEB_PORT = 8000;
const EXTENSION_ID = 'saivineeth.frappe-vscode';

enum E2eMode {
    Dev = 'dev',
    Packaged = 'packaged',
}

interface PythonInfo {
    executable: string;
    major: number;
    minor: number;
    micro: number;
}

function writeFile(targetPath: string, content: string): void {
    fs.mkdirSync(path.dirname(targetPath), { recursive: true });
    fs.writeFileSync(targetPath, content, 'utf-8');
}

function isRealFrappeBench(dirPath: string): boolean {
    return (
        fs.existsSync(path.join(dirPath, 'sites', 'apps.txt')) &&
        fs.existsSync(path.join(dirPath, 'apps', 'frappe')) &&
        fs.existsSync(path.join(dirPath, 'Procfile'))
    );
}

function resolveRealBenchRoot(): string {
    const candidates: string[] = [];
    if (process.env.FRAPPE_E2E_BENCH?.trim()) {
        candidates.push(path.resolve(process.env.FRAPPE_E2E_BENCH.trim()));
    }
    candidates.push(DEFAULT_CONTAINER_BENCH);

    for (const candidate of candidates) {
        if (isRealFrappeBench(candidate)) {
            return candidate;
        }
    }

    // Fallback: ask real `bench find` if available on PATH
    try {
        const found = execFileSync('bench', ['find'], { encoding: 'utf-8', stdio: ['ignore', 'pipe', 'ignore'] })
            .split(/\r?\n/)
            .map((line) => line.trim())
            .filter(Boolean);
        for (const line of found) {
            const match = line.match(/^(.*?)\s+is a frappe bench/i);
            const dir = match ? match[1].trim() : line;
            if (isRealFrappeBench(dir)) {
                return path.resolve(dir);
            }
        }
    } catch {
        // bench CLI not on PATH
    }

    throw new Error(
        [
            'Real Frappe Bench not found for E2E tests (dummy bench fixtures are disabled).',
            `Checked FRAPPE_E2E_BENCH=${process.env.FRAPPE_E2E_BENCH ?? '(unset)'} and ${DEFAULT_CONTAINER_BENCH}.`,
            'Run E2E tests inside the .devcontainer (`Dev Containers: Reopen in Container` -> `python -m nox -s e2e`),',
            'or from the host run `python -m nox -s e2e_docker`, or set FRAPPE_E2E_BENCH to your real Frappe bench path.',
        ].join('\n'),
    );
}

function resolveSiteName(benchDir: string): string {
    if (process.env.FRAPPE_E2E_SITE?.trim()) {
        return process.env.FRAPPE_E2E_SITE.trim();
    }
    const currentSitePath = path.join(benchDir, 'sites', 'currentsite.txt');
    if (fs.existsSync(currentSitePath)) {
        const site = fs.readFileSync(currentSitePath, 'utf-8').trim();
        if (site) {
            return site;
        }
    }
    return DEFAULT_SITE;
}

function resolvePythonInfo(benchDir: string): PythonInfo {
    const benchVenvPy =
        process.platform === 'win32'
            ? path.join(benchDir, 'env', 'Scripts', 'python.exe')
            : path.join(benchDir, 'env', 'bin', 'python');
    const candidate =
        process.env.FRAPPE_E2E_PYTHON?.trim() ||
        (fs.existsSync(benchVenvPy) ? benchVenvPy : process.platform === 'win32' ? 'python' : 'python3');

    const out = execFileSync(
        candidate,
        [
            '-c',
            'import sys; print(sys.executable); print(sys.version_info[0], sys.version_info[1], sys.version_info[2])',
        ],
        { encoding: 'utf-8' },
    )
        .trim()
        .split(/\r?\n/);
    const executable = out[0].trim();
    const [major, minor, micro] = out[1]
        .trim()
        .split(/\s+/)
        .map((n) => Number.parseInt(n, 10));
    return { executable, major, minor, micro };
}

function resolveWebserverPort(benchDir: string): number {
    try {
        const cfgPath = path.join(benchDir, 'sites', 'common_site_config.json');
        if (fs.existsSync(cfgPath)) {
            const parsed = JSON.parse(fs.readFileSync(cfgPath, 'utf-8')) as { webserver_port?: unknown };
            if (typeof parsed.webserver_port === 'number' && parsed.webserver_port > 0) {
                return parsed.webserver_port;
            }
        }
    } catch {
        // Use default
    }
    return DEFAULT_WEB_PORT;
}

function probeHttpPing(origin: string): Promise<boolean> {
    return new Promise((resolve) => {
        const req = http.get(`${origin}/api/method/ping`, { timeout: 1500 }, (res) => {
            res.resume();
            resolve(res.statusCode !== undefined && res.statusCode >= 200 && res.statusCode < 500);
        });
        req.on('error', () => resolve(false));
        req.on('timeout', () => {
            req.destroy();
            resolve(false);
        });
    });
}

async function ensureLiveFrappeWebServer(
    benchDir: string,
    port: number,
): Promise<{ origin: string; child?: ChildProcess }> {
    const origin = `http://127.0.0.1:${port}`;
    if (await probeHttpPing(origin)) {
        return { origin };
    }

    const child = spawn('bench', ['serve', '--port', String(port)], {
        cwd: benchDir,
        stdio: 'ignore',
        detached: process.platform !== 'win32',
    });

    const deadline = Date.now() + 45_000;
    while (Date.now() < deadline) {
        if (child.exitCode !== null) {
            break;
        }
        if (await probeHttpPing(origin)) {
            return { origin, child };
        }
        await new Promise((r) => setTimeout(r, 400));
    }

    return { origin, child };
}

function stopChildProcess(child: ChildProcess | undefined): void {
    if (!child || child.exitCode !== null) {
        return;
    }
    try {
        if (process.platform !== 'win32' && child.pid) {
            process.kill(-child.pid, 'SIGTERM');
        } else {
            child.kill('SIGTERM');
        }
    } catch {
        // Already exited
    }
}

/**
 * Create an isolated test-only ms-python.python dependency shim inside the temp --extensions-dir
 * so VS Code satisfies package.json's extensionDependencies without downloading the marketplace
 * Python extension, while pointing directly at the real bench virtualenv Python binary.
 */
function createPythonExtensionShim(baseDir: string, pythonInfo: PythonInfo): string {
    const extRoot = path.join(baseDir, 'extensions');
    const shimDir = path.join(extRoot, 'ms-python.python-0.0.1-e2e');
    writeFile(
        path.join(shimDir, 'package.json'),
        JSON.stringify(
            {
                name: 'python',
                publisher: 'ms-python',
                version: '2026.0.0',
                engines: { vscode: '^1.80.0' },
                main: './extension.js',
                activationEvents: ['*'],
            },
            null,
            2,
        ),
    );
    const exeJson = JSON.stringify(pythonInfo.executable);
    writeFile(
        path.join(shimDir, 'extension.js'),
        [
            'const vscode = require("vscode");',
            `const PYTHON_EXE = ${exeJson};`,
            `const PYTHON_VERSION = { major: ${pythonInfo.major}, minor: ${pythonInfo.minor}, micro: ${pythonInfo.micro} };`,
            'function makeEnv(p) {',
            '  const resolvedPath = typeof p === "string" ? p : (p && p.path) || PYTHON_EXE;',
            '  return {',
            '    id: resolvedPath,',
            '    path: resolvedPath,',
            '    executable: { uri: vscode.Uri.file(resolvedPath), bitness: "64-bit", sysPrefix: "" },',
            '    version: PYTHON_VERSION,',
            '  };',
            '}',
            'exports.activate = function activate() {',
            '  const emitter = new vscode.EventEmitter();',
            '  return {',
            '    environments: {',
            '      getActiveEnvironmentPath: () => ({ id: PYTHON_EXE, path: PYTHON_EXE }),',
            '      resolveEnvironment: async (envPath) => makeEnv(envPath),',
            '      onDidChangeActiveEnvironmentPath: emitter.event,',
            '    },',
            '    debug: {',
            '      getDebuggerPackagePath: async () => undefined,',
            '    },',
            '  };',
            '};',
            'exports.deactivate = function deactivate() {};',
            '',
        ].join('\n'),
    );
    return extRoot;
}

function moveDirectory(src: string, dest: string): void {
    try {
        fs.renameSync(src, dest);
    } catch {
        fs.cpSync(src, dest, { recursive: true });
        fs.rmSync(src, { recursive: true, force: true });
    }
}

function stripProfileArgs(args: string[]): string[] {
    const filtered: string[] = [];
    for (let i = 0; i < args.length; i += 1) {
        const arg = args[i];
        if (arg === '--extensions-dir' || arg === '--user-data-dir') {
            i += 1;
            continue;
        }
        if (arg.startsWith('--extensions-dir=') || arg.startsWith('--user-data-dir=')) {
            continue;
        }
        filtered.push(arg);
    }
    return filtered;
}

/**
 * Install a real built `.vsix` using VS Code's own CLI into the isolated test
 * extensions directory, verify its unpacked payload contains required runtime
 * artifacts (and excludes dev-only sources), and relocate it so Extension Host
 * loads ONLY the exact VSIX payload in ExtensionMode.Test without duplicate IDs.
 */
function installPackagedVsix(
    vscodeExecutablePath: string,
    vsixPath: string,
    extensionsDir: string,
    userDataDir: string,
    tempRoot: string,
): string {
    const resolvedVsix = path.resolve(vsixPath);
    if (!fs.existsSync(resolvedVsix)) {
        throw new Error(`FRAPPE_E2E_VSIX file not found: ${resolvedVsix}`);
    }

    const [cli, ...rawArgs] = resolveCliArgsFromVSCodeExecutablePath(vscodeExecutablePath);
    const cliArgs = [
        ...stripProfileArgs(rawArgs),
        '--extensions-dir',
        extensionsDir,
        '--user-data-dir',
        userDataDir,
        '--install-extension',
        resolvedVsix,
        '--force',
    ];
    execFileSync(cli, cliArgs, {
        encoding: 'utf-8',
        stdio: 'inherit',
        shell: process.platform === 'win32',
    });

    const installedName = fs
        .readdirSync(extensionsDir)
        .find((entry) => entry.toLowerCase().startsWith(`${EXTENSION_ID.toLowerCase()}-`));
    if (!installedName) {
        throw new Error(`VSIX installation did not unpack ${EXTENSION_ID}-* into ${extensionsDir}`);
    }

    const unpackedDir = path.join(extensionsDir, installedName);
    const requiredPaths = [
        path.join('dist', 'extension.js'),
        path.join('dist', 'webview', 'frappe-webview.js'),
        path.join('dist', 'webview', 'frappe-webview.css'),
        path.join('dist', 'webview', 'view-bench-dashboard.js'),
        path.join('dist', 'webview', 'view-doctype-inspector.js'),
        path.join('dist', 'webview', 'view-doctype-graph.js'),
        path.join('dist', 'webview', 'view-site-workbench.js'),
        path.join('python', 'lsp_server.py'),
        path.join('bundled', 'libs'),
        path.join('bundled', 'native', 'manifest.json'),
    ];
    for (const rel of requiredPaths) {
        if (!fs.existsSync(path.join(unpackedDir, rel))) {
            throw new Error(`Unpacked VSIX is missing required runtime artifact: ${rel}`);
        }
    }
    for (const forbidden of ['typescript', 'node_modules']) {
        if (fs.existsSync(path.join(unpackedDir, forbidden))) {
            throw new Error(`Unpacked VSIX unexpectedly contains dev-only path: ${forbidden}`);
        }
    }

    const packagedExtDir = path.join(tempRoot, 'packaged-extension');
    moveDirectory(unpackedDir, packagedExtDir);
    return packagedExtDir;
}

async function main(): Promise<void> {
    const repoRoot = path.resolve(__dirname, '..', '..', '..');
    const extensionTestsPath = path.resolve(__dirname, './suite/index');
    const rawVsixPath = process.env.FRAPPE_E2E_VSIX?.trim();
    const mode = rawVsixPath ? E2eMode.Packaged : E2eMode.Dev;

    const benchDir = resolveRealBenchRoot();
    const siteName = resolveSiteName(benchDir);
    const pythonInfo = resolvePythonInfo(benchDir);
    const webPort = resolveWebserverPort(benchDir);

    const tempRoot = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-vscode-e2e-'));
    const extensionsDir = createPythonExtensionShim(tempRoot, pythonInfo);
    const userDataDir = path.join(tempRoot, 'user-data');
    writeFile(
        path.join(userDataDir, 'User', 'settings.json'),
        JSON.stringify(
            {
                'frappe-vscode.benchPath': benchDir,
                'frappe-vscode.interpreter': [pythonInfo.executable],
                'frappe-vscode.diagnostics.enabled': true,
                'frappe-vscode.inlayHints.enabled': true,
                'frappe-vscode.mcp.enabled': true,
                'frappe-vscode.semanticHighlighting.enabled': true,
                'frappe-vscode.semanticHighlighting.mode': 'auto',
            },
            null,
            2,
        ),
    );

    const vscodeExecutablePath = await downloadAndUnzipVSCode();
    const resolvedVsixPath = rawVsixPath ? path.resolve(rawVsixPath) : undefined;
    const extensionDevelopmentPath =
        mode === E2eMode.Packaged && resolvedVsixPath
            ? installPackagedVsix(vscodeExecutablePath, resolvedVsixPath, extensionsDir, userDataDir, tempRoot)
            : repoRoot;

    const liveWeb = await ensureLiveFrappeWebServer(benchDir, webPort);

    try {
        await runTests({
            vscodeExecutablePath,
            extensionDevelopmentPath,
            extensionTestsPath,
            launchArgs: [
                benchDir,
                '--extensions-dir',
                extensionsDir,
                '--user-data-dir',
                userDataDir,
                '--disable-workspace-trust',
                '--skip-welcome',
                '--skip-release-notes',
                '--disable-updates',
                '--no-sandbox',
                '--disable-gpu',
                '--disable-dev-shm-usage',
            ],
            extensionTestsEnv: {
                FRAPPE_E2E_BENCH: benchDir,
                FRAPPE_E2E_SITE: siteName,
                FRAPPE_E2E_PYTHON: pythonInfo.executable,
                FRAPPE_E2E_WEB_URL: liveWeb.origin,
                FRAPPE_E2E_REPO_ROOT: repoRoot,
                FRAPPE_E2E_MODE: mode,
                ...(resolvedVsixPath ? { FRAPPE_E2E_VSIX: resolvedVsixPath } : {}),
                ...(process.env.FRAPPE_E2E_GREP ? { FRAPPE_E2E_GREP: process.env.FRAPPE_E2E_GREP } : {}),
            },
        });
    } finally {
        stopChildProcess(liveWeb.child);
        fs.rmSync(tempRoot, { recursive: true, force: true });
    }
}

main().catch((err) => {
    console.error('Failed to run VS Code Extension Host E2E tests:', err);
    process.exit(1);
});

import { defineConfig } from '@vscode/test-cli';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const repoRoot = path.dirname(fileURLToPath(import.meta.url));
const benchDir = process.env.FRAPPE_E2E_BENCH?.trim() || '/home/frappe/bench-data/frappe-bench';
const siteName = process.env.FRAPPE_E2E_SITE?.trim() || 'frappe-vscode.localhost';
const pythonExe =
    process.env.FRAPPE_E2E_PYTHON?.trim() ||
    path.join(benchDir, 'env', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');
const webOrigin = process.env.FRAPPE_E2E_WEB_URL?.trim() || 'http://127.0.0.1:8000';

function resolvePythonVersion(exe) {
    try {
        const out = execFileSync(
            exe,
            ['-c', 'import sys; print(sys.version_info[0], sys.version_info[1], sys.version_info[2])'],
            { encoding: 'utf-8', stdio: ['ignore', 'pipe', 'ignore'] },
        )
            .trim()
            .split(/\s+/)
            .map((n) => Number.parseInt(n, 10));
        if (out.length === 3 && out.every((n) => Number.isFinite(n))) {
            return { major: out[0], minor: out[1], micro: out[2] };
        }
    } catch {
        // Fallback when bench python is not yet provisioned during test discovery
    }
    return { major: 3, minor: 14, micro: 0 };
}

function ensureLocalE2eProfile() {
    const profileRoot = path.join(os.tmpdir(), 'frappe-vscode-e2e-runner-profile');
    const extensionsDir = path.join(profileRoot, 'extensions');
    const userDataDir = path.join(profileRoot, 'user-data');
    const shimDir = path.join(extensionsDir, 'ms-python.python-0.0.1-e2e');
    const pyVer = resolvePythonVersion(pythonExe);

    fs.mkdirSync(shimDir, { recursive: true });
    fs.writeFileSync(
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
        'utf-8',
    );
    fs.writeFileSync(
        path.join(shimDir, 'extension.js'),
        [
            'const vscode = require("vscode");',
            `const PYTHON_EXE = ${JSON.stringify(pythonExe)};`,
            `const PYTHON_VERSION = { major: ${pyVer.major}, minor: ${pyVer.minor}, micro: ${pyVer.micro} };`,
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
        'utf-8',
    );

    const userSettingsDir = path.join(userDataDir, 'User');
    fs.mkdirSync(userSettingsDir, { recursive: true });
    fs.writeFileSync(
        path.join(userSettingsDir, 'settings.json'),
        JSON.stringify(
            {
                'frappe-vscode.benchPath': benchDir,
                'frappe-vscode.interpreter': [pythonExe],
                'frappe-vscode.diagnostics.enabled': true,
                'frappe-vscode.inlayHints.enabled': true,
                'frappe-vscode.mcp.enabled': true,
                'frappe-vscode.semanticHighlighting.enabled': true,
                'frappe-vscode.semanticHighlighting.mode': 'auto',
                'window.confirmBeforeClose': 'never',
                'files.hotExit': 'off',
            },
            null,
            2,
        ),
        'utf-8',
    );

    return { extensionsDir, userDataDir };
}

const { extensionsDir, userDataDir } = ensureLocalE2eProfile();

// `ms-vscode.extension-test-runner` invokes `--timeout=0 --list-configuration` exclusively
// when launching Debug mode (`vscode.debug.startDebugging({ type: 'extensionHost' })`).
// Debug mode opens an Extension Development Host window on the user's *host* VS Code connected
// to the Dev Container: passing container-local `--extensions-dir` / `--user-data-dir` breaks
// Remote-Containers authority resolution (the host profile lacks those container paths and
// VS Code does not support independent `--user-data-dir` in extensionHost debug — microsoft/vscode#130504).
// Headless Run / Coverage runs inside the container under Xvfb and still need the isolated shim profile.
const timeoutFlagIdx = process.argv.indexOf('--timeout');
const isDebugConfigDiscovery =
    process.argv.includes('--list-configuration') &&
    (process.argv.includes('--timeout=0') || (timeoutFlagIdx !== -1 && process.argv[timeoutFlagIdx + 1] === '0'));

const baseLaunchArgs = [
    '--disable-workspace-trust',
    '--skip-welcome',
    '--skip-release-notes',
    '--disable-updates',
];

const launchArgs = isDebugConfigDiscovery
    ? baseLaunchArgs
    : [
          `--extensions-dir=${extensionsDir}`,
          `--user-data-dir=${userDataDir}`,
          ...baseLaunchArgs,
          '--no-sandbox',
          '--disable-gpu',
          '--disable-dev-shm-usage',
      ];

export default defineConfig({
    label: 'Frappe VS Code E2E',
    files: 'out/test/e2e/suite/**/*.e2e.test.js',
    workspaceFolder: benchDir,
    // Our local ms-python.python shim in --extensions-dir satisfies package.json's
    // extensionDependencies without silently downloading 150+ MB from the Marketplace.
    skipExtensionDependencies: true,
    mocha: {
        ui: 'tdd',
        timeout: 120_000,
    },
    launchArgs,
    env: {
        FRAPPE_E2E_BENCH: benchDir,
        FRAPPE_E2E_SITE: siteName,
        FRAPPE_E2E_PYTHON: pythonExe,
        FRAPPE_E2E_WEB_URL: webOrigin,
        FRAPPE_E2E_REPO_ROOT: repoRoot,
        FRAPPE_E2E_MODE: 'dev',
    },
});

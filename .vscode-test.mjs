import { defineConfig } from '@vscode/test-cli';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const repoRoot = path.dirname(fileURLToPath(import.meta.url));
const benchDir = process.env.FRAPPE_E2E_BENCH?.trim() || '/home/frappe/bench-data/frappe-bench';
const siteName = process.env.FRAPPE_E2E_SITE?.trim() || 'frappe-vscode.localhost';
const pythonExe =
    process.env.FRAPPE_E2E_PYTHON?.trim() ||
    path.join(benchDir, 'env', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');
const webOrigin = process.env.FRAPPE_E2E_WEB_URL?.trim() || 'http://127.0.0.1:8000';

export default defineConfig({
    label: 'Frappe VS Code E2E',
    files: 'out/test/e2e/suite/**/*.e2e.test.js',
    workspaceFolder: benchDir,
    installExtensions: ['ms-python.python'],
    mocha: {
        ui: 'tdd',
        timeout: 120_000,
    },
    launchArgs: [
        '--disable-workspace-trust',
        '--skip-welcome',
        '--skip-release-notes',
        '--disable-updates',
        '--no-sandbox',
        '--disable-gpu',
    ],
    env: {
        FRAPPE_E2E_BENCH: benchDir,
        FRAPPE_E2E_SITE: siteName,
        FRAPPE_E2E_PYTHON: pythonExe,
        FRAPPE_E2E_WEB_URL: webOrigin,
        FRAPPE_E2E_REPO_ROOT: repoRoot,
        FRAPPE_E2E_MODE: 'dev',
    },
});

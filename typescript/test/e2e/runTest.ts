import { execFileSync } from 'node:child_process';
import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';
import { runTests } from '@vscode/test-electron';

function resolvePythonInfo(): { executable: string; major: number; minor: number; micro: number } {
    const candidate = process.env.FRAPPE_E2E_PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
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

function writeFile(targetPath: string, content: string): void {
    fs.mkdirSync(path.dirname(targetPath), { recursive: true });
    fs.writeFileSync(targetPath, content, 'utf-8');
}

function createFixtureBench(baseDir: string, pythonExecutable: string): string {
    const benchDir = path.join(baseDir, 'bench');
    fs.mkdirSync(benchDir, { recursive: true });

    writeFile(path.join(benchDir, 'sites', 'apps.txt'), 'frappe\ndemo_app\n');
    writeFile(path.join(benchDir, 'sites', 'currentsite.txt'), 'demo.local\n');
    writeFile(
        path.join(benchDir, 'sites', 'demo.local', 'site_config.json'),
        JSON.stringify({ db_name: 'demo_db' }, null, 2),
    );

    writeFile(
        path.join(benchDir, 'apps', 'frappe', 'frappe', 'hooks.py'),
        'app_name = "frappe"\napp_version = "16.0.0"\n',
    );
    writeFile(path.join(benchDir, 'apps', 'frappe', 'frappe', 'modules.txt'), 'Core\n');
    writeFile(
        path.join(benchDir, 'apps', 'frappe', 'frappe', 'core', 'doctype', 'user', 'user.json'),
        JSON.stringify(
            {
                doctype: 'DocType',
                name: 'User',
                module: 'Core',
                fields: [
                    { fieldname: 'email', fieldtype: 'Data', label: 'Email', reqd: 1 },
                    { fieldname: 'full_name', fieldtype: 'Data', label: 'Full Name' },
                ],
            },
            null,
            2,
        ),
    );

    writeFile(
        path.join(benchDir, 'apps', 'demo_app', 'demo_app', 'hooks.py'),
        [
            'app_name = "demo_app"',
            'app_title = "Demo App"',
            'app_version = "0.1.0"',
            'doc_events = {',
            '    "Demo Item": {',
            '        "validate": "demo_app.demo_app.doctype.demo_item.demo_item.validate_item",',
            '    }',
            '}',
            '',
        ].join('\n'),
    );
    writeFile(path.join(benchDir, 'apps', 'demo_app', 'demo_app', 'modules.txt'), 'Demo App\n');
    writeFile(
        path.join(benchDir, 'apps', 'demo_app', 'demo_app', 'demo_app', 'doctype', 'demo_item', 'demo_item.json'),
        JSON.stringify(
            {
                doctype: 'DocType',
                name: 'Demo Item',
                module: 'Demo App',
                fields: [
                    { fieldname: 'item_code', fieldtype: 'Data', label: 'Item Code', reqd: 1 },
                    { fieldname: 'owner_user', fieldtype: 'Link', label: 'Owner User', options: 'User' },
                    { fieldname: 'amount', fieldtype: 'Currency', label: 'Amount' },
                ],
            },
            null,
            2,
        ),
    );
    writeFile(
        path.join(benchDir, 'apps', 'demo_app', 'demo_app', 'demo_app', 'doctype', 'demo_item', 'demo_item.py'),
        [
            'import frappe',
            'from frappe.model.document import Document',
            '',
            '',
            'class DemoItem(Document):',
            '    def validate(self):',
            '        rows = frappe.get_all("Demo Item", fields=["name", "item_code"], filters={"item_code": "A"}, limit=5)',
            '        bad_sql = frappe.db.sql(f"SELECT name FROM `tabDemo Item` WHERE item_code = \'{self.item_code}\'")',
            '        missing = frappe.get_value("NonExistentDocType", "x", "name")',
            '        return rows, bad_sql, missing',
            '',
            '',
            'def validate_item(doc, method=None):',
            '    return frappe.get_value("Demo Item", doc.name, "item_code")',
            '',
        ].join('\n'),
    );
    writeFile(
        path.join(benchDir, 'apps', 'demo_app', 'demo_app', 'demo_app', 'doctype', 'demo_item', 'demo_item.js'),
        [
            'frappe.ui.form.on("Demo Item", {',
            '    refresh(frm) {',
            '        frm.set_value("item_code", "DEMO-01");',
            '    },',
            '});',
            '',
        ].join('\n'),
    );
    writeFile(
        path.join(benchDir, 'apps', 'demo_app', 'demo_app', 'demo_app', 'doctype', 'demo_item', 'test_demo_item.py'),
        [
            'from frappe.tests.utils import FrappeTestCase',
            '',
            '',
            'class TestDemoItem(FrappeTestCase):',
            '    def test_item_code(self):',
            '        self.assertEqual(1, 1)',
            '',
        ].join('\n'),
    );
    writeFile(
        path.join(benchDir, 'apps', 'demo_app', 'demo_app', 'api.py'),
        [
            'import frappe',
            '',
            '',
            '@frappe.whitelist()',
            'def get_demo_summary(item_code: str) -> dict:',
            '    return {"item_code": item_code}',
            '',
        ].join('\n'),
    );
    writeFile(
        path.join(benchDir, 'apps', 'demo_app', 'demo_app', 'patches.txt'),
        [
            '[pre_model_sync]',
            'demo_app.patches.v1_0.init_demo',
            '[post_model_sync]',
            'demo_app.patches.v1_0.init_demo',
            '',
        ].join('\n'),
    );
    writeFile(
        path.join(benchDir, 'sample.frappenb'),
        JSON.stringify(
            {
                version: 1,
                cells: [
                    { id: 'cell-1', language: 'python', source: 'frappe.get_list("Demo Item", limit_page_length=2)' },
                    { id: 'cell-2', language: 'markdown', source: '# Demo Scratchpad' },
                ],
            },
            null,
            2,
        ),
    );
    writeFile(
        path.join(benchDir, '.vscode', 'settings.json'),
        JSON.stringify(
            {
                'frappe-vscode.interpreter': [pythonExecutable],
                'frappe-vscode.diagnostics.enabled': true,
                'frappe-vscode.inlayHints.enabled': true,
            },
            null,
            2,
        ),
    );

    return benchDir;
}

/**
 * Create an isolated test-only ms-python.python dependency shim inside the temp --extensions-dir
 * so VS Code satisfies package.json's extensionDependencies without downloading the full Python
 * extension from the marketplace, while pointing directly at the real local Python 3.11+ binary.
 */
function createPythonExtensionShim(
    baseDir: string,
    pythonInfo: { executable: string; major: number; minor: number; micro: number },
): string {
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

async function main(): Promise<void> {
    const repoRoot = path.resolve(__dirname, '..', '..', '..');
    const extensionDevelopmentPath = repoRoot;
    const extensionTestsPath = path.resolve(__dirname, './suite/index');
    const pythonInfo = resolvePythonInfo();

    const tempRoot = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-vscode-e2e-'));
    const benchDir = createFixtureBench(tempRoot, pythonInfo.executable);
    const extensionsDir = createPythonExtensionShim(tempRoot, pythonInfo);
    const userDataDir = path.join(tempRoot, 'user-data');
    fs.mkdirSync(userDataDir, { recursive: true });

    try {
        await runTests({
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
            ],
            extensionTestsEnv: {
                FRAPPE_E2E_BENCH: benchDir,
                FRAPPE_E2E_PYTHON: pythonInfo.executable,
                FRAPPE_E2E_REPO_ROOT: repoRoot,
            },
        });
    } finally {
        fs.rmSync(tempRoot, { recursive: true, force: true });
    }
}

main().catch((err) => {
    console.error('Failed to run VS Code Extension Host E2E tests:', err);
    process.exit(1);
});

import * as cp from 'child_process';
import * as fs from 'fs-extra';
import * as path from 'path';
import * as vscode from 'vscode';
import { TreeViewHelper } from '../tree_view_helper';
import { inferAppAndModule, parseBenchTestOutput, parseFrappeTestFile } from './frappeTestCore';

interface TestNodeMeta {
    kind: 'file' | 'class' | 'method';
    appName: string;
    moduleDotted: string;
    methodName?: string;
}

export async function resolveBenchExecutable(benchRoot?: string): Promise<string | undefined> {
    const configured = vscode.workspace
        .getConfiguration('frappe-vscode')
        .get<string>('benchExecutable', '')
        .trim();
    if (configured) {
        return configured;
    }
    if (benchRoot) {
        const candidates = [
            path.join(benchRoot, 'env', 'bin', 'bench'),
            path.join(benchRoot, 'env', 'Scripts', 'bench.exe'),
        ];
        for (const cand of candidates) {
            if (await fs.pathExists(cand)) {
                return cand;
            }
        }
    }
    return 'bench';
}

export class FrappeTestController implements vscode.Disposable {
    private readonly controller: vscode.TestController;
    private readonly metaByItem = new WeakMap<vscode.TestItem, TestNodeMeta>();
    private readonly disposables: vscode.Disposable[] = [];
    private activeSite?: string;
    private benchRoot?: string;

    constructor(
        private readonly treeViewHelper: TreeViewHelper,
        private readonly getActiveSite: () => string | undefined,
    ) {
        this.controller = vscode.tests.createTestController('frappe-vscode.tests', 'Frappe Tests');
        this.controller.resolveHandler = async (item) => {
            if (!item) {
                await this.discoverAllTests();
            }
        };
        this.controller.createRunProfile(
            'Run Frappe Tests',
            vscode.TestRunProfileKind.Run,
            (request, token) => this.runTests(request, token),
            true,
        );

        const watcher = vscode.workspace.createFileSystemWatcher('**/test_*.py');
        watcher.onDidCreate((uri) => void this.refreshFile(uri));
        watcher.onDidChange((uri) => void this.refreshFile(uri));
        watcher.onDidDelete((uri) => this.removeFile(uri));

        this.disposables.push(
            this.controller,
            watcher,
            vscode.workspace.onDidSaveTextDocument((doc) => {
                if (doc.fileName.endsWith('.py') && path.basename(doc.fileName).startsWith('test_')) {
                    void this.refreshFile(doc.uri);
                }
            }),
            this.treeViewHelper.onDidChangeAppsState(() => {
                if (this.treeViewHelper.serverInitialized) {
                    void this.discoverAllTests();
                }
            }),
        );
    }

    public setBenchContext(benchRoot: string | undefined, activeSite: string | undefined): void {
        this.benchRoot = benchRoot;
        this.activeSite = activeSite;
    }

    public async discoverAllTests(): Promise<void> {
        const apps = await this.treeViewHelper.getDataFromServer();
        if (!apps || apps.length === 0) {
            return;
        }
        const customApps = apps.filter((a) => !['frappe', 'erpnext', 'hrms'].includes(a.Name));
        const scanApps = customApps.length > 0 ? customApps : apps;

        for (const app of scanApps) {
            const pkgDir = path.join(app.Path, app.Name);
            if (!(await fs.pathExists(pkgDir))) {
                continue;
            }
            const pattern = new vscode.RelativePattern(pkgDir, '**/test_*.py');
            const files = await vscode.workspace.findFiles(pattern, '**/{node_modules,.git,__pycache__,env}/**', 250);
            for (const uri of files) {
                await this.refreshFile(uri, apps.map((a) => ({ name: a.Name, path: a.Path })));
            }
        }
    }

    private removeFile(uri: vscode.Uri): void {
        this.controller.items.delete(uri.toString());
    }

    private async refreshFile(
        uri: vscode.Uri,
        knownApps?: Array<{ name: string; path: string }>,
    ): Promise<void> {
        if (uri.scheme !== 'file') {
            return;
        }
        const apps =
            knownApps ??
            (await this.treeViewHelper.getDataFromServer()).map((a) => ({ name: a.Name, path: a.Path }));
        const info = inferAppAndModule(uri.fsPath, apps);
        if (!info) {
            return;
        }
        let text: string;
        try {
            text = await fs.readFile(uri.fsPath, 'utf8');
        } catch {
            return;
        }
        const parsedClasses = parseFrappeTestFile(text);
        if (parsedClasses.length === 0) {
            this.controller.items.delete(uri.toString());
            return;
        }

        const fileId = uri.toString();
        const fileItem = this.controller.createTestItem(
            fileId,
            `${info.appName}: ${path.basename(uri.fsPath)}`,
            uri,
        );
        this.metaByItem.set(fileItem, {
            kind: 'file',
            appName: info.appName,
            moduleDotted: info.moduleDotted,
        });

        for (const cls of parsedClasses) {
            const clsItem = this.controller.createTestItem(`${fileId}::${cls.name}`, cls.name, uri);
            clsItem.range = new vscode.Range(cls.line, 0, cls.line, 0);
            this.metaByItem.set(clsItem, {
                kind: 'class',
                appName: info.appName,
                moduleDotted: info.moduleDotted,
            });
            for (const method of cls.methods) {
                const methodItem = this.controller.createTestItem(
                    `${fileId}::${cls.name}::${method.name}`,
                    method.name,
                    uri,
                );
                methodItem.range = new vscode.Range(method.line, 0, method.line, 0);
                this.metaByItem.set(methodItem, {
                    kind: 'method',
                    appName: info.appName,
                    moduleDotted: info.moduleDotted,
                    methodName: method.name,
                });
                clsItem.children.add(methodItem);
            }
            fileItem.children.add(clsItem);
        }
        this.controller.items.add(fileItem);
    }

    private collectLeafItems(item: vscode.TestItem, out: vscode.TestItem[]): void {
        if (item.children.size === 0) {
            out.push(item);
            return;
        }
        item.children.forEach((child) => this.collectLeafItems(child, out));
    }

    private async runTests(request: vscode.TestRunRequest, token: vscode.CancellationToken): Promise<void> {
        const run = this.controller.createTestRun(request);
        const site = this.getActiveSite() || this.activeSite;
        if (!this.benchRoot || !site) {
            run.appendOutput('Frappe bench root or active site is not configured.\r\n');
            vscode.window.showWarningMessage(
                'Select an active Frappe site from the Status Bar before running tests.',
            );
            run.end();
            return;
        }

        const benchExe = await resolveBenchExecutable(this.benchRoot);
        if (!benchExe) {
            run.appendOutput('Could not resolve bench executable.\r\n');
            run.end();
            return;
        }

        const targets: vscode.TestItem[] = [];
        if (request.include && request.include.length > 0) {
            for (const item of request.include) {
                if (this.metaByItem.get(item)?.kind === 'method') {
                    targets.push(item);
                } else {
                    this.collectLeafItems(item, targets);
                }
            }
        } else {
            this.controller.items.forEach((item) => this.collectLeafItems(item, targets));
        }

        // Group by (appName, moduleDotted)
        const grouped = new Map<string, { appName: string; moduleDotted: string; items: vscode.TestItem[] }>();
        for (const item of targets) {
            if (request.exclude?.includes(item)) {
                continue;
            }
            const meta = this.metaByItem.get(item);
            if (!meta) {
                continue;
            }
            const key = `${meta.appName}::${meta.moduleDotted}`;
            const bucket = grouped.get(key) ?? {
                appName: meta.appName,
                moduleDotted: meta.moduleDotted,
                items: [],
            };
            bucket.items.push(item);
            grouped.set(key, bucket);
        }

        for (const group of grouped.values()) {
            if (token.isCancellationRequested) {
                break;
            }
            const runSingleMethod = group.items.length === 1 ? this.metaByItem.get(group.items[0])?.methodName : undefined;
            const args = [
                '--site',
                site,
                'run-tests',
                '--app',
                group.appName,
                '--module',
                group.moduleDotted,
            ];
            if (runSingleMethod) {
                args.push('--test', runSingleMethod);
            }
            for (const item of group.items) {
                run.started(item);
            }
            run.appendOutput(`$ ${benchExe} ${args.join(' ')}\r\n`);

            const result = await this.spawnBench(benchExe, args, this.benchRoot, run, token);
            if (result.spawnError) {
                for (const item of group.items) {
                    run.errored(item, new vscode.TestMessage(result.spawnError));
                }
                continue;
            }

            const parsed = parseBenchTestOutput(result.output, result.exitCode);
            for (const item of group.items) {
                const methodName = this.metaByItem.get(item)?.methodName ?? item.label;
                const failText = parsed.failedTests.get(methodName);
                if (failText) {
                    run.failed(item, new vscode.TestMessage(failText));
                } else if (parsed.passed || (result.exitCode === 0 && !failText)) {
                    run.passed(item);
                } else {
                    run.failed(item, new vscode.TestMessage(result.output.slice(-2000) || 'Test run failed.'));
                }
            }
        }

        run.end();
    }

    private spawnBench(
        benchExe: string,
        args: string[],
        cwd: string,
        run: vscode.TestRun,
        token: vscode.CancellationToken,
    ): Promise<{ exitCode: number; output: string; spawnError?: string }> {
        return new Promise((resolve) => {
            let output = '';
            const child = cp.spawn(benchExe, args, { cwd, shell: false });
            const cancelSub = token.onCancellationRequested(() => {
                child.kill();
            });
            child.stdout.on('data', (chunk: Buffer) => {
                const str = chunk.toString('utf8');
                output += str;
                run.appendOutput(str.replace(/\r?\n/g, '\r\n'));
            });
            child.stderr.on('data', (chunk: Buffer) => {
                const str = chunk.toString('utf8');
                output += str;
                run.appendOutput(str.replace(/\r?\n/g, '\r\n'));
            });
            child.on('error', (err) => {
                cancelSub.dispose();
                const hint =
                    process.platform === 'win32'
                        ? `Failed to launch "${benchExe}" (${err.message}). On Windows, open the bench inside DevContainer/WSL or set "frappe-vscode.benchExecutable".`
                        : `Failed to launch "${benchExe}": ${err.message}`;
                run.appendOutput(`${hint}\r\n`);
                resolve({ exitCode: 1, output, spawnError: hint });
            });
            child.on('close', (code) => {
                cancelSub.dispose();
                resolve({ exitCode: code ?? 1, output });
            });
        });
    }

    public dispose(): void {
        for (const d of this.disposables) {
            d.dispose();
        }
    }
}

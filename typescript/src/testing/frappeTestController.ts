import * as fs from 'fs-extra';
import * as path from 'path';
import * as vscode from 'vscode';
import { buildDebugpyConfig, probeDebugpyImportable } from '../commands/debug_commands';
import { EffectGateway } from '../commands/effects';
import { loadAllPaginatedItems } from '../explorer/frappeExplorerCore';
import { TreeViewHelper } from '../tree_view_helper';
import {
    attributeTestOutcomes,
    inferAppAndModule,
    parseBenchTestOutput,
    parseFrappeTestFile,
    PlannedTestItem,
    planTestInvocations,
    pruneStaleTestIds,
} from './frappeTestCore';

interface TestNodeMeta {
    kind: 'file' | 'class' | 'method' | 'case';
    appName: string;
    moduleDotted: string;
    className?: string;
    methodName?: string;
    caseName?: string;
    totalModuleMethods?: number;
}

export async function resolveBenchExecutable(benchRoot?: string): Promise<string | undefined> {
    const configured = vscode.workspace.getConfiguration('frappe-vscode').get<string>('benchExecutable', '').trim();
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
    private lastFailedItems: vscode.TestItem[] = [];
    private activeSite?: string;
    private benchRoot?: string;
    private discoverInFlight = false;
    private discoverPending = false;

    constructor(
        private readonly treeViewHelper: TreeViewHelper,
        private readonly getActiveSite: () => string | undefined,
        private readonly gateway: EffectGateway,
        private readonly getActiveInterpreterPath: () => string | undefined,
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
        this.controller.createRunProfile(
            'Rerun Failed Frappe Tests',
            vscode.TestRunProfileKind.Run,
            (request, token) => this.rerunFailed(request, token),
            false,
        );
        this.controller.createRunProfile(
            'Debug Frappe Tests (debugpy)',
            vscode.TestRunProfileKind.Debug,
            (request, token) => this.debugTests(request, token),
            false,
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
            // F046: Non-stealing active-editor test discovery for test files AND DocType controller siblings.
            vscode.window.onDidChangeActiveTextEditor((editor) => {
                if (!editor || editor.document.uri.scheme !== 'file' || !editor.document.fileName.endsWith('.py')) {
                    return;
                }
                const base = path.basename(editor.document.fileName);
                if (base.startsWith('test_')) {
                    void this.refreshFile(editor.document.uri);
                } else {
                    const siblingTest = path.join(path.dirname(editor.document.fileName), `test_${base}`);
                    void fs.pathExists(siblingTest).then((exists) => {
                        if (exists) {
                            void this.refreshFile(vscode.Uri.file(siblingTest));
                        }
                    });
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

    private async getIndexedApps(): Promise<Array<{ name: string; path: string }>> {
        const summaries = await loadAllPaginatedItems<{ name?: string; path?: string }>(
            (req) => this.treeViewHelper.getPaginatedData(req),
            { dataType: 'app-summary' },
        );
        return summaries
            .filter(
                (s): s is { name: string; path: string } => typeof s.name === 'string' && typeof s.path === 'string',
            )
            .map((s) => ({ name: s.name, path: s.path }));
    }

    public async discoverAllTests(): Promise<void> {
        if (this.discoverInFlight) {
            this.discoverPending = true;
            return;
        }
        this.discoverInFlight = true;
        try {
            do {
                this.discoverPending = false;
                await this.runDiscoverPass();
            } while (this.discoverPending);
        } finally {
            this.discoverInFlight = false;
        }
    }

    private async runDiscoverPass(): Promise<void> {
        const apps = await this.getIndexedApps();
        if (apps.length === 0) {
            return;
        }

        const existingIds: string[] = [];
        this.controller.items.forEach((item) => existingIds.push(item.id));
        const discoveredIds = new Set<string>();

        for (const app of apps) {
            const pkgDir = path.join(app.path, app.name);
            if (!(await fs.pathExists(pkgDir))) {
                continue;
            }
            const pattern = new vscode.RelativePattern(pkgDir, '**/test_*.py');
            const files = await vscode.workspace.findFiles(pattern, '**/{node_modules,.git,__pycache__,env}/**');
            for (const uri of files) {
                const kept = await this.refreshFile(uri, apps);
                if (kept) {
                    discoveredIds.add(uri.toString());
                }
            }
        }

        // Prune stale file leaves that no longer exist or no longer define tests.
        for (const staleId of pruneStaleTestIds(existingIds, discoveredIds)) {
            this.controller.items.delete(staleId);
        }
    }

    private removeFile(uri: vscode.Uri): void {
        this.controller.items.delete(uri.toString());
    }

    private async refreshFile(uri: vscode.Uri, knownApps?: Array<{ name: string; path: string }>): Promise<boolean> {
        if (uri.scheme !== 'file') {
            return false;
        }
        const apps = knownApps ?? (await this.getIndexedApps());
        const info = inferAppAndModule(uri.fsPath, apps);
        if (!info) {
            return false;
        }
        let text: string;
        try {
            text = await fs.readFile(uri.fsPath, 'utf8');
        } catch {
            this.controller.items.delete(uri.toString());
            return false;
        }
        const parsedClasses = parseFrappeTestFile(text);
        if (parsedClasses.length === 0) {
            this.controller.items.delete(uri.toString());
            return false;
        }

        const totalModuleMethods = parsedClasses.reduce((sum, cls) => sum + cls.methods.length, 0);
        const fileId = uri.toString();
        const fileItem = this.controller.createTestItem(fileId, `${info.appName}: ${path.basename(uri.fsPath)}`, uri);
        this.metaByItem.set(fileItem, {
            kind: 'file',
            appName: info.appName,
            moduleDotted: info.moduleDotted,
            totalModuleMethods,
        });

        for (const cls of parsedClasses) {
            const clsItem = this.controller.createTestItem(`${fileId}::${cls.name}`, cls.name, uri);
            clsItem.range = new vscode.Range(cls.line, 0, cls.line, 0);
            this.metaByItem.set(clsItem, {
                kind: 'class',
                appName: info.appName,
                moduleDotted: info.moduleDotted,
                className: cls.name,
                totalModuleMethods,
            });
            for (const method of cls.methods) {
                const methodItem = this.controller.createTestItem(
                    `${fileId}::${cls.name}::${method.name}`,
                    method.isParameterized ? `${method.name} [parameterized]` : method.name,
                    uri,
                );
                methodItem.range = new vscode.Range(method.line, 0, method.line, 0);
                this.metaByItem.set(methodItem, {
                    kind: 'method',
                    appName: info.appName,
                    moduleDotted: info.moduleDotted,
                    className: cls.name,
                    methodName: method.name,
                    totalModuleMethods,
                });
                if (method.isParameterized && method.parameterCases && method.parameterCases.length > 0) {
                    for (const paramCase of method.parameterCases) {
                        const caseItem = this.controller.createTestItem(
                            `${fileId}::${cls.name}::${method.name}[${paramCase}]`,
                            `${method.name}[${paramCase}]`,
                            uri,
                        );
                        caseItem.range = new vscode.Range(method.line, 0, method.line, 0);
                        this.metaByItem.set(caseItem, {
                            kind: 'case',
                            appName: info.appName,
                            moduleDotted: info.moduleDotted,
                            className: cls.name,
                            methodName: method.name,
                            caseName: paramCase,
                            totalModuleMethods,
                        });
                        methodItem.children.add(caseItem);
                    }
                }
                clsItem.children.add(methodItem);
            }
            fileItem.children.add(clsItem);
        }
        this.controller.items.add(fileItem);
        return true;
    }

    private collectLeafItems(item: vscode.TestItem, out: vscode.TestItem[]): void {
        const meta = this.metaByItem.get(item);
        if (meta?.kind === 'method' || item.children.size === 0) {
            out.push(item);
            return;
        }
        item.children.forEach((child) => this.collectLeafItems(child, out));
    }

    private async rerunFailed(request: vscode.TestRunRequest, token: vscode.CancellationToken): Promise<void> {
        if (this.lastFailedItems.length === 0) {
            void vscode.window.showInformationMessage('No failed Frappe tests recorded in this session.');
            return;
        }
        const rerunReq = new vscode.TestRunRequest(this.lastFailedItems, request.exclude, request.profile);
        await this.runTests(rerunReq, token);
    }

    private async debugTests(request: vscode.TestRunRequest, token: vscode.CancellationToken): Promise<void> {
        if (token.isCancellationRequested) {
            return;
        }
        if (!vscode.workspace.isTrusted) {
            void vscode.window.showWarningMessage(
                'Workspace is untrusted; probing interpreters or launching debugpy is disabled.',
            );
            return;
        }
        const site = this.getActiveSite() || this.activeSite;
        const pythonPath = this.getActiveInterpreterPath() ?? '';
        if (!this.benchRoot || !site || !pythonPath) {
            void vscode.window.showWarningMessage(
                'Bench root, active site, and verified Python interpreter are required to debug Frappe tests.',
            );
            return;
        }
        const probe = await probeDebugpyImportable(pythonPath);
        if (!probe.importable) {
            void vscode.window.showWarningMessage(
                probe.error ??
                    `debugpy is not available in "${pythonPath}". Install it manually before debugging tests.`,
            );
            return;
        }
        if (token.isCancellationRequested || !vscode.workspace.isTrusted) {
            return;
        }
        const targets: vscode.TestItem[] = [];
        if (request.include && request.include.length > 0) {
            for (const item of request.include) {
                this.collectLeafItems(item, targets);
            }
        }
        const filtered = targets.filter((t) => !request.exclude?.includes(t));
        const byModule = new Map<string, Set<string>>();
        for (const item of filtered) {
            const meta = this.metaByItem.get(item);
            if (!meta) {
                continue;
            }
            const set = byModule.get(meta.moduleDotted) ?? new Set<string>();
            if (meta.className) {
                set.add(meta.methodName ? `${meta.className}.${meta.methodName}` : meta.className);
            }
            byModule.set(meta.moduleDotted, set);
        }
        if (byModule.size === 0) {
            const built = buildDebugpyConfig({
                targetKind: 'test',
                benchRoot: this.benchRoot,
                site,
                pythonPath,
            });
            if (!built.ok || !built.config) {
                void vscode.window.showWarningMessage(built.error ?? 'Could not build debugpy configuration.');
                return;
            }
            const { stopMode: _stopMode, ...launchCfg } = built.config;
            void _stopMode;
            await vscode.debug.startDebugging(vscode.workspace.workspaceFolders?.[0], launchCfg);
            return;
        }
        for (const [moduleDotted, selectorSet] of byModule.entries()) {
            if (token.isCancellationRequested) {
                break;
            }
            const built = buildDebugpyConfig({
                targetKind: 'test',
                benchRoot: this.benchRoot,
                site,
                pythonPath,
                moduleDotted,
                testSelectors: Array.from(selectorSet),
            });
            if (!built.ok || !built.config) {
                void vscode.window.showWarningMessage(built.error ?? 'Could not build debugpy configuration.');
                continue;
            }
            const { stopMode: _stopMode, ...launchCfg } = built.config;
            void _stopMode;
            await vscode.debug.startDebugging(vscode.workspace.workspaceFolders?.[0], launchCfg);
        }
    }

    private async runTests(request: vscode.TestRunRequest, token: vscode.CancellationToken): Promise<void> {
        const run = this.controller.createTestRun(request);
        const initialBenchRoot = this.benchRoot;
        const site = this.getActiveSite() || this.activeSite;
        if (!initialBenchRoot || !site) {
            run.appendOutput('Frappe bench root or active site is not configured.\r\n');
            void vscode.window.showWarningMessage(
                'Select an active Frappe site from the Status Bar before running tests.',
            );
            run.end();
            return;
        }

        const benchExe = await resolveBenchExecutable(initialBenchRoot);
        if (!benchExe) {
            run.appendOutput('Could not resolve bench executable.\r\n');
            run.end();
            return;
        }

        const targets: vscode.TestItem[] = [];
        if (request.include && request.include.length > 0) {
            for (const item of request.include) {
                const meta = this.metaByItem.get(item);
                if (meta?.kind === 'method' || meta?.kind === 'case') {
                    targets.push(item);
                } else {
                    this.collectLeafItems(item, targets);
                }
            }
        } else {
            this.controller.items.forEach((item) => this.collectLeafItems(item, targets));
        }

        const itemById = new Map<string, vscode.TestItem>();
        const plannedItems: PlannedTestItem[] = [];
        const totalMethodsByModule = new Map<string, number>();

        for (const item of targets) {
            if (request.exclude?.includes(item)) {
                continue;
            }
            const meta = this.metaByItem.get(item);
            if (!meta) {
                continue;
            }
            itemById.set(item.id, item);
            const key = `${meta.appName}::${meta.moduleDotted}`;
            if (meta.totalModuleMethods !== undefined) {
                totalMethodsByModule.set(key, meta.totalModuleMethods);
            }
            plannedItems.push({
                id: item.id,
                appName: meta.appName,
                moduleDotted: meta.moduleDotted,
                methodName: meta.methodName,
                caseName: meta.caseName,
            });
        }

        const invocations = planTestInvocations(plannedItems, totalMethodsByModule);
        const failedInThisRun: vscode.TestItem[] = [];

        // Single consolidated Tier-2 confirmation per test run (never prompt repeatedly per method).
        let batchPreConfirmed = false;
        if (invocations.length > 1) {
            const previewLines = invocations
                .slice(0, 12)
                .map((inv) => `• ${inv.moduleDotted}${inv.methodName ? `::${inv.methodName}` : ''}`);
            if (invocations.length > 12) {
                previewLines.push(`… and ${invocations.length - 12} more target(s)`);
            }
            const confirmChoice = await vscode.window.showWarningMessage(
                `Run ${invocations.length} Frappe test invocation(s) on site "${site}"?`,
                {
                    modal: true,
                    detail: [
                        `Host: ${vscode.env.remoteName || 'local'}`,
                        `Bench: ${initialBenchRoot}`,
                        `Site: ${site}`,
                        '',
                        ...previewLines,
                    ].join('\n'),
                },
                'Run Tests',
            );
            if (confirmChoice !== 'Run Tests') {
                run.appendOutput('Frappe test run cancelled by user.\r\n');
                run.end();
                return;
            }
            const currentSiteAfterConfirm = this.getActiveSite() || this.activeSite;
            if (this.benchRoot !== initialBenchRoot || currentSiteAfterConfirm !== site) {
                run.appendOutput('Active Frappe bench or site changed during confirmation; aborting test run.\r\n');
                void vscode.window.showWarningMessage(
                    'Active Frappe bench or site changed during confirmation; test run aborted.',
                );
                run.end();
                return;
            }
            batchPreConfirmed = true;
        }

        for (const inv of invocations) {
            if (token.isCancellationRequested) {
                break;
            }
            const currentSiteLoop = this.getActiveSite() || this.activeSite;
            if (this.benchRoot !== initialBenchRoot || currentSiteLoop !== site) {
                run.appendOutput(
                    'Active Frappe bench or site changed mid-run; stopping remaining test invocations.\r\n',
                );
                break;
            }
            const args = ['--site', site, 'run-tests', '--app', inv.appName, '--module', inv.moduleDotted];
            if (inv.methodName) {
                args.push('--test', inv.methodName);
            }

            const vsItems = inv.items
                .map((p) => itemById.get(p.id))
                .filter((x): x is vscode.TestItem => x !== undefined);
            for (const item of vsItems) {
                run.started(item);
            }
            run.appendOutput(`$ ${benchExe} ${args.join(' ')}\r\n`);

            const abortController = new AbortController();
            const cancelSub = token.onCancellationRequested(() => abortController.abort());

            let outcome;
            try {
                // Route through EffectGateway for Tier-2 confirmation (consolidated above for multi-target runs),
                // per-bench conflict lock, and 1 MiB redacted ring.
                outcome = await this.gateway.executeFinite(
                    {
                        hostId: vscode.env.remoteName || 'local',
                        benchRoot: this.benchRoot,
                        site,
                        operation: 'run-tests',
                        executable: benchExe,
                        argv: args,
                        alreadyConfirmed: batchPreConfirmed,
                        summary: inv.methodName
                            ? `Run test "${inv.methodName}" in ${inv.moduleDotted}`
                            : `Run tests in module ${inv.moduleDotted}`,
                    },
                    abortController.signal,
                );
            } finally {
                cancelSub.dispose();
            }

            if (outcome.output) {
                run.appendOutput(outcome.output.replace(/\r?\n/g, '\r\n'));
                if (outcome.omittedBytes > 0) {
                    run.appendOutput(
                        `\r\n[output bounded at 1 MiB; ${outcome.omittedBytes} earlier byte(s) omitted]\r\n`,
                    );
                }
            }

            if (outcome.status === 'rejected' || outcome.status === 'busy' || outcome.status === 'indeterminate') {
                const msg = outcome.reason ?? `Test execution ${outcome.status}.`;
                for (const item of vsItems) {
                    run.errored(item, new vscode.TestMessage(msg));
                }
                continue;
            }

            const parsed = parseBenchTestOutput(outcome.output, outcome.exitCode ?? 1);
            const attributed = attributeTestOutcomes(inv.items, parsed, outcome.exitCode ?? null);

            for (const pItem of inv.items) {
                const vsItem = itemById.get(pItem.id);
                if (!vsItem) {
                    continue;
                }
                const res = attributed.get(pItem.id);
                if (!res || res.status === 'errored') {
                    run.errored(vsItem, new vscode.TestMessage(res?.message ?? 'Unattributed test outcome.'));
                    failedInThisRun.push(vsItem);
                } else if (res.status === 'passed') {
                    run.passed(vsItem);
                } else if (res.status === 'skipped') {
                    run.skipped(vsItem);
                } else {
                    run.failed(vsItem, new vscode.TestMessage(res.message));
                    failedInThisRun.push(vsItem);
                }
            }
        }

        this.lastFailedItems = failedInThisRun;
        run.end();
    }

    public dispose(): void {
        for (const d of this.disposables) {
            d.dispose();
        }
    }
}

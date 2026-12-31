import * as crypto from 'node:crypto';
import * as fs from 'fs-extra';
import * as os from 'node:os';
import * as path from 'path';
import * as vscode from 'vscode';
import { ApprovalDialogHandle, openApprovalDialog } from '../common/approvalPrompt';
import {
    buildDebugpyConfig,
    checkDebugpyLaunchReady,
    hasInstalledDebugpyAdapter,
    probePythonModuleImportable,
} from '../commands/debug_commands';
import { EffectGateway } from '../commands/effects';
import { loadAllPaginatedItems } from '../explorer/frappeExplorerCore';
import { TreeViewHelper } from '../tree_view_helper';
import {
    classifyTestFile,
    DocTypeMetaHint,
    FrappeMajorVersion,
    isDiscoverableTestPath,
    parseFrappeTestFile,
    parseModulesTxt,
    TestNodeKind,
    TestTreeLayout,
} from './frappeTestCore';
import {
    checkSiteAllowTests,
    collectAppDevDependencies,
    findMissingPythonPackages,
    SiteAllowTestsState,
} from './siteTestGate';
import {
    AttributedLeafOutcome,
    attributeTestOutcomes,
    createLiveTestResultStream,
    detectRunnerNotice,
    ExpectedTestLeaf,
    extractFailureLine,
    parseBenchTestOutput,
    parseJUnitXml,
    ParsedTestRun,
    RunnerNoticeKind,
    shouldUseJUnitXml,
    TestOutcomeStatus,
} from './testResultParser';
import { createTimedBatcher, mapWithConcurrency } from './testPerfUtils';
import {
    buildRunTestsArgv,
    describeSelectorArgs,
    PlannedInvocation,
    PlanNode,
    planTestRun,
    RunSelectorKind,
} from './testSelectionPlanner';

interface TestNodeMeta {
    readonly kind: TestNodeKind;
    readonly appName: string;
    readonly moduleFolder?: string;
    readonly moduleDefName?: string;
    readonly moduleDotted?: string;
    readonly doctypeName?: string;
    readonly isChildTableDocType?: boolean;
    readonly className?: string;
    readonly methodName?: string;
    readonly runtimeNames?: readonly string[];
    readonly casesUnknown?: boolean;
    readonly filePath?: string;
}

interface DiscoveredFileRecord {
    readonly uri: vscode.Uri;
    readonly appName: string;
    readonly moduleFolder: string;
    readonly moduleDefName?: string;
    readonly moduleDotted: string;
    readonly relativeFileLabel: string;
    readonly doctypeName?: string;
    readonly isChildTableDocType?: boolean;
    readonly classes: ReturnType<typeof parseFrappeTestFile>;
}

type LiveUiUpdate =
    | { readonly kind: 'started'; readonly ids: readonly string[] }
    | { readonly kind: 'outcome'; readonly id: string; readonly outcome: AttributedLeafOutcome };

const TEST_LAYOUT_STATE_KEY = 'frappe-vscode.testTreeLayout';
const GROUPED_CONTEXT_KEY = 'frappe-vscode.testsGroupedByModule';
const TEMP_DIR_NAME = 'frappe-vscode-tests';
const MAX_TEST_FILE_BYTES = 2 * 1024 * 1024;
const DISCOVERY_CONCURRENCY = 16;
const WATCHER_DEBOUNCE_MS = 250;
const LIVE_UI_FLUSH_MS = 50;
const OUTPUT_FLUSH_MS = 60;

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

function formatFrappeVersionLabel(major: FrappeMajorVersion): string {
    switch (major) {
        case FrappeMajorVersion.V14:
            return 'v14';
        case FrappeMajorVersion.V15:
            return 'v15';
        case FrappeMajorVersion.V16:
            return 'v16+';
        default:
            return 'auto';
    }
}

export class FrappeTestController implements vscode.Disposable {
    private readonly controller: vscode.TestController;
    private readonly runProfile: vscode.TestRunProfile;
    private readonly metaByItem = new WeakMap<vscode.TestItem, TestNodeMeta>();
    private readonly discoveredFiles = new Map<string, DiscoveredFileRecord>();
    private readonly fileStatCache = new Map<string, { mtimeMs: number; size: number }>();
    private readonly modulesByApp = new Map<string, Map<string, string>>();
    private readonly appPathByName = new Map<string, string>();
    private readonly xmlrunnerCache = new Map<string, boolean>();
    private readonly devDepsSatisfiedCache = new Set<string>();
    private readonly pendingRefreshUris = new Map<string, vscode.Uri>();
    private readonly pendingDeleteKeys = new Set<string>();
    private readonly disposables: vscode.Disposable[] = [];
    private watcherFlushTimer?: NodeJS.Timeout;
    private activeSite?: string;
    private benchRoot?: string;
    private frappeMajorVersion: FrappeMajorVersion = FrappeMajorVersion.Unknown;
    private layout: TestTreeLayout;
    private discoverInFlight = false;
    private discoverPending = false;

    constructor(
        private readonly treeViewHelper: TreeViewHelper,
        private readonly getActiveSite: () => string | undefined,
        private readonly gateway: EffectGateway,
        private readonly getActiveInterpreterPath: () => string | undefined,
        private readonly workspaceState?: vscode.Memento,
    ) {
        const savedLayout = this.workspaceState?.get<string>(TEST_LAYOUT_STATE_KEY);
        this.layout = savedLayout === TestTreeLayout.FlatFiles ? TestTreeLayout.FlatFiles : TestTreeLayout.ByModule;
        void vscode.commands.executeCommand('setContext', GROUPED_CONTEXT_KEY, this.layout === TestTreeLayout.ByModule);

        this.controller = vscode.tests.createTestController('frappe-vscode.tests', 'Frappe Tests');
        this.controller.resolveHandler = async (item) => {
            if (!item) {
                await this.discoverAllTests();
            }
        };
        this.controller.refreshHandler = async () => {
            this.fileStatCache.clear();
            await this.discoverAllTests();
        };

        this.runProfile = this.controller.createRunProfile(
            'Run Frappe Tests',
            vscode.TestRunProfileKind.Run,
            (request, token) => this.runTests(request, token),
            true,
        );
        this.controller.createRunProfile(
            'Debug Frappe Tests (debugpy)',
            vscode.TestRunProfileKind.Debug,
            (request, token) => this.debugTests(request, token),
            false,
        );

        const watcher = vscode.workspace.createFileSystemWatcher('**/test_*.py');
        watcher.onDidCreate((uri) => this.queueRefreshFile(uri));
        watcher.onDidChange((uri) => this.queueRefreshFile(uri));
        watcher.onDidDelete((uri) => this.queueRemoveFile(uri));

        this.disposables.push(
            this.controller,
            watcher,
            vscode.workspace.onDidSaveTextDocument((doc) => {
                if (doc.fileName.endsWith('.py') && path.basename(doc.fileName).startsWith('test_')) {
                    this.queueRefreshFile(doc.uri);
                }
            }),
            // Non-stealing active-editor test discovery for test files AND DocType controller siblings.
            vscode.window.onDidChangeActiveTextEditor((editor) => {
                if (!editor || editor.document.uri.scheme !== 'file' || !editor.document.fileName.endsWith('.py')) {
                    return;
                }
                const base = path.basename(editor.document.fileName);
                if (base.startsWith('test_')) {
                    this.queueRefreshFile(editor.document.uri);
                } else {
                    const siblingTest = path.join(path.dirname(editor.document.fileName), `test_${base}`);
                    void fs.pathExists(siblingTest).then((exists) => {
                        if (exists) {
                            this.queueRefreshFile(vscode.Uri.file(siblingTest));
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

    public get testItems(): vscode.TestItemCollection {
        return this.controller.items;
    }

    public get treeLayout(): TestTreeLayout {
        return this.layout;
    }

    public setBenchContext(
        benchRoot: string | undefined,
        activeSite: string | undefined,
        frappeMajorVersion?: FrappeMajorVersion,
    ): void {
        this.benchRoot = benchRoot;
        this.activeSite = activeSite;
        if (frappeMajorVersion !== undefined) {
            this.frappeMajorVersion = frappeMajorVersion;
        }
    }

    public async setTreeLayout(layout: TestTreeLayout): Promise<void> {
        if (this.layout === layout) {
            return;
        }
        this.layout = layout;
        await this.workspaceState?.update(TEST_LAYOUT_STATE_KEY, layout);
        await vscode.commands.executeCommand(
            'setContext',
            GROUPED_CONTEXT_KEY,
            this.layout === TestTreeLayout.ByModule,
        );
        this.rebuildTree();
    }

    public async runAppTests(appName?: string): Promise<void> {
        if (this.controller.items.size === 0) {
            await this.discoverAllTests();
        }
        const appItems: vscode.TestItem[] = [];
        this.controller.items.forEach((item) => appItems.push(item));
        if (appItems.length === 0) {
            void vscode.window.showInformationMessage('No Frappe tests were discovered in the current workspace.');
            return;
        }

        let chosen: vscode.TestItem | undefined;
        if (appName) {
            chosen = appItems.find((item) => this.metaByItem.get(item)?.appName === appName);
        } else {
            const picked = await vscode.window.showQuickPick(
                appItems.map((item) => {
                    const meta = this.metaByItem.get(item);
                    const fileCount = this.countFilesForApp(meta?.appName ?? item.label);
                    return {
                        label: `$(package) ${meta?.appName ?? item.label}`,
                        description: `${fileCount} test file(s)`,
                        item,
                    };
                }),
                {
                    title: 'Frappe: Run App Tests',
                    placeHolder: 'Select a Frappe app to run its test suite',
                },
            );
            chosen = picked?.item;
        }

        if (!chosen) {
            return;
        }
        const cts = new vscode.CancellationTokenSource();
        try {
            const req = new vscode.TestRunRequest([chosen], undefined, this.runProfile);
            await this.runTests(req, cts.token);
        } finally {
            cts.dispose();
        }
    }

    private countFilesForApp(appName: string): number {
        let count = 0;
        for (const rec of this.discoveredFiles.values()) {
            if (rec.appName === appName) {
                count += 1;
            }
        }
        return count;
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

    private async loadAppModules(apps: ReadonlyArray<{ name: string; path: string }>): Promise<void> {
        for (const app of apps) {
            this.appPathByName.set(app.name, app.path);
            const modulesPath = path.join(app.path, app.name, 'modules.txt');
            try {
                const raw = await fs.readFile(modulesPath, 'utf8');
                this.modulesByApp.set(app.name, parseModulesTxt(raw));
            } catch {
                this.modulesByApp.delete(app.name);
            }
        }
    }

    private async readDocTypeHint(filePath: string): Promise<DocTypeMetaHint | undefined> {
        const dir = path.dirname(filePath);
        const parentDir = path.basename(path.dirname(dir));
        if (parentDir !== 'doctype') {
            return undefined;
        }
        const slug = path.basename(dir);
        const base = path.basename(filePath);
        if (base !== `test_${slug}.py`) {
            return undefined;
        }
        const jsonPath = path.join(dir, `${slug}.json`);
        try {
            const raw = await fs.readFile(jsonPath, 'utf8');
            const parsed = JSON.parse(raw) as Record<string, unknown>;
            if (!parsed || typeof parsed !== 'object') {
                return undefined;
            }
            return {
                doctypeName: typeof parsed.name === 'string' ? parsed.name : undefined,
                moduleDef: typeof parsed.module === 'string' ? parsed.module : undefined,
                isChildTable: parsed.istable === 1 || parsed.istable === true,
            };
        } catch {
            return undefined;
        }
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
        await this.loadAppModules(apps);

        const urisToParse: vscode.Uri[] = [];
        for (const app of apps) {
            const pkgDir = path.join(app.path, app.name);
            if (!(await fs.pathExists(pkgDir))) {
                continue;
            }
            const pattern = new vscode.RelativePattern(pkgDir, '**/test_*.py');
            const files = await vscode.workspace.findFiles(
                pattern,
                '**/{node_modules,.git,__pycache__,env,venv,public,locals}/**',
            );
            for (const uri of files) {
                const rel = path.relative(pkgDir, uri.fsPath);
                if (isDiscoverableTestPath(rel)) {
                    urisToParse.push(uri);
                }
            }
        }

        const parsed = await mapWithConcurrency(urisToParse, DISCOVERY_CONCURRENCY, (uri) =>
            this.parseFileRecord(uri, apps),
        );

        const seenKeys = new Set<string>(urisToParse.map((u) => u.toString()));
        for (const cachedKey of this.fileStatCache.keys()) {
            if (!seenKeys.has(cachedKey)) {
                this.fileStatCache.delete(cachedKey);
            }
        }

        this.discoveredFiles.clear();
        for (const rec of parsed) {
            if (rec) {
                this.discoveredFiles.set(rec.uri.toString(), rec);
            }
        }
        this.rebuildTree();
    }

    private async statFileIfEligible(fsPath: string): Promise<{ mtimeMs: number; size: number } | undefined> {
        try {
            const stat = await fs.stat(fsPath);
            if (!stat.isFile() || stat.size > MAX_TEST_FILE_BYTES) {
                return undefined;
            }
            return { mtimeMs: stat.mtimeMs, size: stat.size };
        } catch {
            return undefined;
        }
    }

    private async parseFileRecord(
        uri: vscode.Uri,
        apps: ReadonlyArray<{ name: string; path: string }>,
    ): Promise<DiscoveredFileRecord | undefined> {
        if (uri.scheme !== 'file') {
            return undefined;
        }
        const key = uri.toString();
        const stat = await this.statFileIfEligible(uri.fsPath);
        if (!stat) {
            this.fileStatCache.delete(key);
            return undefined;
        }

        const cachedStat = this.fileStatCache.get(key);
        if (cachedStat && cachedStat.mtimeMs === stat.mtimeMs && cachedStat.size === stat.size) {
            return this.discoveredFiles.get(key);
        }

        const doctypeHint = await this.readDocTypeHint(uri.fsPath);
        const info = classifyTestFile(uri.fsPath, apps, this.modulesByApp, doctypeHint);
        if (!info || !isDiscoverableTestPath(info.relativeFileLabel)) {
            this.fileStatCache.delete(key);
            return undefined;
        }

        let text: string;
        try {
            text = await fs.readFile(uri.fsPath, 'utf8');
        } catch {
            this.fileStatCache.delete(key);
            return undefined;
        }

        this.fileStatCache.set(key, stat);
        const classes = parseFrappeTestFile(text);
        if (classes.length === 0) {
            return undefined;
        }
        return {
            uri,
            appName: info.appName,
            moduleFolder: info.moduleFolder,
            moduleDefName: info.moduleDefName,
            moduleDotted: info.moduleDotted,
            relativeFileLabel: info.relativeFileLabel,
            doctypeName: info.doctypeName,
            isChildTableDocType: info.isChildTableDocType,
            classes,
        };
    }

    private queueRefreshFile(uri: vscode.Uri): void {
        if (uri.scheme !== 'file') {
            return;
        }
        const key = uri.toString();
        this.pendingDeleteKeys.delete(key);
        this.pendingRefreshUris.set(key, uri);
        this.scheduleWatcherFlush();
    }

    private queueRemoveFile(uri: vscode.Uri): void {
        const key = uri.toString();
        this.pendingRefreshUris.delete(key);
        this.pendingDeleteKeys.add(key);
        this.scheduleWatcherFlush();
    }

    private scheduleWatcherFlush(): void {
        if (this.watcherFlushTimer) {
            clearTimeout(this.watcherFlushTimer);
        }
        this.watcherFlushTimer = setTimeout(() => {
            void this.flushWatcherQueue();
        }, WATCHER_DEBOUNCE_MS);
    }

    private async flushWatcherQueue(): Promise<void> {
        this.watcherFlushTimer = undefined;
        const deleteKeys = [...this.pendingDeleteKeys];
        const refreshEntries = [...this.pendingRefreshUris.entries()];
        this.pendingDeleteKeys.clear();
        this.pendingRefreshUris.clear();

        let dirty = false;
        for (const key of deleteKeys) {
            this.fileStatCache.delete(key);
            if (this.discoveredFiles.delete(key)) {
                dirty = true;
            }
        }

        if (refreshEntries.length > 0) {
            const apps = await this.getIndexedApps();
            if (apps.length > 0) {
                if (this.modulesByApp.size === 0) {
                    await this.loadAppModules(apps);
                }
                const changedFlags = await mapWithConcurrency(refreshEntries, DISCOVERY_CONCURRENCY, ([key, uri]) =>
                    this.refreshSingleEntry(key, uri, apps),
                );
                if (changedFlags.some(Boolean)) {
                    dirty = true;
                }
            }
        }

        if (dirty) {
            this.rebuildTree();
        }
    }

    private async refreshSingleEntry(
        key: string,
        uri: vscode.Uri,
        apps: ReadonlyArray<{ name: string; path: string }>,
    ): Promise<boolean> {
        const stat = await this.statFileIfEligible(uri.fsPath);
        if (!stat) {
            this.fileStatCache.delete(key);
            return this.discoveredFiles.delete(key);
        }
        const cachedStat = this.fileStatCache.get(key);
        if (cachedStat && cachedStat.mtimeMs === stat.mtimeMs && cachedStat.size === stat.size) {
            // Unchanged file (e.g. switching editor tabs): skip parsing and tree rebuild.
            return false;
        }
        const rec = await this.parseFileRecord(uri, apps);
        if (!rec) {
            return this.discoveredFiles.delete(key);
        }
        this.discoveredFiles.set(key, rec);
        return true;
    }

    private buildFileItem(rec: DiscoveredFileRecord): vscode.TestItem {
        const fileId = rec.uri.toString();
        const label = this.layout === TestTreeLayout.FlatFiles ? rec.relativeFileLabel : path.basename(rec.uri.fsPath);
        const fileItem = this.controller.createTestItem(fileId, label, rec.uri);
        fileItem.sortText = rec.relativeFileLabel;
        if (this.layout === TestTreeLayout.ByModule && rec.doctypeName) {
            fileItem.description = rec.doctypeName;
        }
        this.metaByItem.set(fileItem, {
            kind: TestNodeKind.File,
            appName: rec.appName,
            moduleFolder: rec.moduleFolder,
            moduleDefName: rec.moduleDefName,
            moduleDotted: rec.moduleDotted,
            doctypeName: rec.doctypeName,
            isChildTableDocType: rec.isChildTableDocType,
            filePath: rec.uri.fsPath,
        });

        for (const cls of rec.classes) {
            const clsItem = this.controller.createTestItem(`${fileId}::${cls.name}`, cls.name, rec.uri);
            clsItem.range = new vscode.Range(cls.line, 0, cls.line, 0);
            clsItem.sortText = String(cls.line).padStart(6, '0');
            this.metaByItem.set(clsItem, {
                kind: TestNodeKind.Class,
                appName: rec.appName,
                moduleDotted: rec.moduleDotted,
                className: cls.name,
                filePath: rec.uri.fsPath,
            });

            for (const method of cls.methods) {
                this.addMethodItem(clsItem, fileId, rec, cls.name, method);
            }
            fileItem.children.add(clsItem);
        }
        return fileItem;
    }

    private addMethodItem(
        clsItem: vscode.TestItem,
        fileId: string,
        rec: DiscoveredFileRecord,
        className: string,
        method: DiscoveredFileRecord['classes'][number]['methods'][number],
    ): void {
        const isParam = Boolean(method.parameterCases?.length || method.casesUnknown);
        const methodItem = this.controller.createTestItem(
            `${fileId}::${className}::${method.name}`,
            method.name,
            rec.uri,
        );
        methodItem.range = new vscode.Range(method.line, 0, method.line, 0);
        methodItem.sortText = String(method.line).padStart(6, '0');
        if (method.casesUnknown) {
            methodItem.description = 'parameterized (dynamic)';
        } else if (isParam && method.parameterCases) {
            methodItem.description = `${method.parameterCases.length} cases`;
        }

        const runtimeNames = method.parameterCases ? method.parameterCases.map((c) => c.runtimeName) : [method.name];
        this.metaByItem.set(methodItem, {
            kind: TestNodeKind.Method,
            appName: rec.appName,
            moduleDotted: rec.moduleDotted,
            className,
            methodName: method.name,
            runtimeNames,
            casesUnknown: method.casesUnknown,
            filePath: rec.uri.fsPath,
        });

        if (method.parameterCases) {
            for (const paramCase of method.parameterCases) {
                const caseItem = this.controller.createTestItem(
                    `${fileId}::${className}::${paramCase.runtimeName}`,
                    `${method.name}[${paramCase.label}]`,
                    rec.uri,
                );
                caseItem.range = new vscode.Range(method.line, 0, method.line, 0);
                this.metaByItem.set(caseItem, {
                    kind: TestNodeKind.Case,
                    appName: rec.appName,
                    moduleDotted: rec.moduleDotted,
                    className,
                    methodName: method.name,
                    runtimeNames: [paramCase.runtimeName],
                    filePath: rec.uri.fsPath,
                });
                methodItem.children.add(caseItem);
            }
        }
        clsItem.children.add(methodItem);
    }

    private rebuildTree(): void {
        const recordsByApp = new Map<string, DiscoveredFileRecord[]>();
        for (const rec of this.discoveredFiles.values()) {
            const list = recordsByApp.get(rec.appName) ?? [];
            list.push(rec);
            recordsByApp.set(rec.appName, list);
        }

        const appItems: vscode.TestItem[] = [];
        const sortedApps = Array.from(recordsByApp.keys()).sort((a, b) => a.localeCompare(b));
        for (const appName of sortedApps) {
            const files = recordsByApp.get(appName) ?? [];
            files.sort((a, b) => a.relativeFileLabel.localeCompare(b.relativeFileLabel));
            const appItem = this.controller.createTestItem(`app:${appName}`, appName);
            appItem.sortText = appName;
            this.metaByItem.set(appItem, { kind: TestNodeKind.App, appName });

            if (this.layout === TestTreeLayout.FlatFiles) {
                for (const rec of files) {
                    appItem.children.add(this.buildFileItem(rec));
                }
            } else {
                this.populateModuleGroups(appItem, appName, files);
            }
            appItems.push(appItem);
        }
        this.controller.items.replace(appItems);
    }

    private populateModuleGroups(
        appItem: vscode.TestItem,
        appName: string,
        files: readonly DiscoveredFileRecord[],
    ): void {
        const byModule = new Map<string, { label: string; moduleDefName?: string; files: DiscoveredFileRecord[] }>();
        for (const rec of files) {
            const key = rec.moduleDefName || rec.moduleFolder;
            let group = byModule.get(key);
            if (!group) {
                group = { label: key, moduleDefName: rec.moduleDefName, files: [] };
                byModule.set(key, group);
            }
            group.files.push(rec);
        }

        const sortedGroups = Array.from(byModule.entries()).sort((a, b) => a[1].label.localeCompare(b[1].label));
        for (const [key, group] of sortedGroups) {
            const modItem = this.controller.createTestItem(`app:${appName}/mod:${key}`, group.label);
            modItem.sortText = group.label;
            this.metaByItem.set(modItem, {
                kind: TestNodeKind.Module,
                appName,
                moduleFolder: key,
                moduleDefName: group.moduleDefName,
            });
            for (const rec of group.files) {
                modItem.children.add(this.buildFileItem(rec));
            }
            appItem.children.add(modItem);
        }
    }

    private snapshotTree(): { roots: PlanNode[]; itemById: Map<string, vscode.TestItem> } {
        const itemById = new Map<string, vscode.TestItem>();
        const toPlanNode = (item: vscode.TestItem): PlanNode | undefined => {
            const meta = this.metaByItem.get(item);
            if (!meta) {
                return undefined;
            }
            itemById.set(item.id, item);
            const children: PlanNode[] = [];
            item.children.forEach((child) => {
                const mapped = toPlanNode(child);
                if (mapped) {
                    children.push(mapped);
                }
            });
            return {
                id: item.id,
                kind: meta.kind,
                appName: meta.appName,
                moduleDotted: meta.moduleDotted,
                moduleDefName: meta.moduleDefName,
                doctypeName: meta.doctypeName,
                isChildTableDocType: meta.isChildTableDocType,
                className: meta.className,
                runtimeNames: meta.runtimeNames,
                casesUnknown: meta.casesUnknown,
                children,
            };
        };

        const roots: PlanNode[] = [];
        this.controller.items.forEach((root) => {
            const mapped = toPlanNode(root);
            if (mapped) {
                roots.push(mapped);
            }
        });
        return { roots, itemById };
    }

    private async isXmlRunnerAvailable(): Promise<boolean> {
        const pythonPath = this.getActiveInterpreterPath() ?? '';
        if (!pythonPath) {
            return false;
        }
        const cached = this.xmlrunnerCache.get(pythonPath);
        if (cached !== undefined) {
            return cached;
        }
        const probe = await probePythonModuleImportable(pythonPath, 'xmlrunner');
        this.xmlrunnerCache.set(pythonPath, probe.importable);
        return probe.importable;
    }

    private async ensureAllowTestsApproved(
        benchRoot: string,
        site: string,
        benchExe: string,
        token: vscode.CancellationToken,
        getDialog: () => ApprovalDialogHandle,
    ): Promise<boolean> {
        const state = await checkSiteAllowTests(benchRoot, site);
        if (state !== SiteAllowTestsState.Disabled) {
            return true;
        }

        const dialog = getDialog();
        const commandPreview = `${benchExe} --site ${site} set-config allow_tests true`;
        const approved = await dialog.prompt(
            {
                title: `Enable Tests on "${site}"?`,
                confirmLabel: 'Enable allow_tests & Continue',
                confirmIcon: 'unlock',
                cancelLabel: 'Cancel',
                summary: `Frappe requires allow_tests=true in site_config.json before running tests on "${site}".`,
                contextFacts: [
                    { label: 'Host', value: vscode.env.remoteName || 'local' },
                    { label: 'Site', value: site },
                    { label: 'Bench', value: benchRoot },
                ],
                commandPreview,
            },
            token,
        );
        if (!approved || token.isCancellationRequested || dialog.isDisposed) {
            return false;
        }

        dialog.setProgress({
            title: `Enabling Tests on "${site}"`,
            statusText: `Updating site_config.json (allow_tests = true)…`,
            commandPreview,
            cancellable: true,
        });
        const abortController = new AbortController();
        const tokenSub = token.onCancellationRequested(() => abortController.abort());
        const dialogSub = dialog.onCancel(() => abortController.abort());
        try {
            const outcome = await this.gateway.executeFinite(
                {
                    hostId: vscode.env.remoteName || 'local',
                    benchRoot,
                    site,
                    operation: 'set-config',
                    executable: benchExe,
                    argv: ['--site', site, 'set-config', 'allow_tests', 'true'],
                    alreadyConfirmed: true,
                    summary: `Enable allow_tests on site "${site}"`,
                },
                abortController.signal,
                (chunk) => dialog.appendLog(chunk),
            );
            if (outcome.status !== 'succeeded') {
                await dialog.showError({
                    title: `Failed to Enable Tests on "${site}"`,
                    message: outcome.reason ?? `Failed to enable allow_tests on site "${site}".`,
                    logTail: outcome.output,
                });
                return false;
            }
            return true;
        } finally {
            tokenSub.dispose();
            dialogSub.dispose();
        }
    }

    private collectInvocationAppNames(invocations: readonly PlannedInvocation[]): string[] {
        const names = new Set<string>();
        for (const inv of invocations) {
            if (inv.selector.kind !== RunSelectorKind.All) {
                names.add(inv.selector.app);
            }
        }
        if (this.appPathByName.has('frappe')) {
            names.add('frappe');
        }
        return Array.from(names);
    }

    private async ensureTestDevRequirementsApproved(
        benchRoot: string,
        site: string,
        benchExe: string,
        invocations: readonly PlannedInvocation[],
        token: vscode.CancellationToken,
        getDialog: () => ApprovalDialogHandle,
        run?: vscode.TestRun,
    ): Promise<boolean> {
        const pythonPath = this.getActiveInterpreterPath() ?? '';
        if (!pythonPath) {
            return true;
        }
        const appNames = this.collectInvocationAppNames(invocations);
        const uncheckedApps = appNames.filter((app) => !this.devDepsSatisfiedCache.has(`${pythonPath}::${app}`));
        if (uncheckedApps.length === 0) {
            return true;
        }

        const appPaths = uncheckedApps
            .map((app) => this.appPathByName.get(app))
            .filter((p): p is string => typeof p === 'string' && p.length > 0);
        const requiredPkgs = await collectAppDevDependencies(appPaths);
        const missing = await findMissingPythonPackages(pythonPath, requiredPkgs);

        if (missing.length === 0) {
            for (const app of uncheckedApps) {
                this.devDepsSatisfiedCache.add(`${pythonPath}::${app}`);
            }
            return true;
        }

        const dialog = getDialog();
        const commandPreview = `${benchExe} setup requirements --dev`;
        const approved = await dialog.prompt(
            {
                title: `Install Missing Dev Test Requirements (${missing.length})?`,
                confirmLabel: 'Install Dev Requirements & Continue',
                confirmIcon: 'shield',
                cancelLabel: 'Cancel',
                summary:
                    'Required Frappe dev/test packages declared in pyproject.toml / dev-requirements.txt are missing from this bench Python environment.',
                contextFacts: [
                    { label: 'Host', value: vscode.env.remoteName || 'local' },
                    { label: 'Site', value: site },
                    { label: 'Bench', value: benchRoot },
                    { label: 'Missing', value: `${missing.length} package(s)` },
                ],
                commandPreview,
                previewSectionTitle: `Missing Dev Packages (${missing.length})`,
                previewItems: missing.map((pkg) => ({ label: pkg })),
            },
            token,
        );
        if (!approved || token.isCancellationRequested || dialog.isDisposed) {
            return false;
        }

        dialog.setProgress({
            title: `Installing Dev Test Requirements (${missing.length})`,
            statusText: `Installing ${missing.length} package(s) into bench environment…`,
            commandPreview,
            cancellable: true,
        });
        const abortController = new AbortController();
        const tokenSub = token.onCancellationRequested(() => abortController.abort());
        const dialogSub = dialog.onCancel(() => abortController.abort());
        run?.appendOutput(`$ ${commandPreview}\r\n`);
        try {
            const outcome = await this.gateway.executeFinite(
                {
                    hostId: vscode.env.remoteName || 'local',
                    benchRoot,
                    site,
                    operation: 'setup-requirements',
                    executable: benchExe,
                    argv: ['setup', 'requirements', '--dev'],
                    alreadyConfirmed: true,
                    summary: `Install Frappe dev test requirements (${missing.join(', ')})`,
                },
                abortController.signal,
                (chunk) => {
                    dialog.appendLog(chunk);
                    run?.appendOutput(chunk.replace(/\r?\n/g, '\r\n'));
                },
            );
            if (outcome.status !== 'succeeded') {
                if (!abortController.signal.aborted && !dialog.isDisposed) {
                    await dialog.showError({
                        title: 'Failed to Install Dev Test Requirements',
                        message:
                            outcome.reason ??
                            'Failed to install Frappe dev requirements (`bench setup requirements --dev`).',
                        logTail: outcome.output,
                    });
                }
                return false;
            }
        } finally {
            tokenSub.dispose();
            dialogSub.dispose();
        }

        // Refresh interpreter caches so newly installed xmlrunner & dev packages are picked up immediately.
        this.xmlrunnerCache.delete(pythonPath);
        for (const app of uncheckedApps) {
            this.devDepsSatisfiedCache.add(`${pythonPath}::${app}`);
        }
        return true;
    }

    private async requestTestRunApproval(
        benchRoot: string,
        site: string,
        benchExe: string,
        invocations: readonly PlannedInvocation[],
        token: vscode.CancellationToken,
        getDialog: () => ApprovalDialogHandle,
    ): Promise<boolean> {
        const versionLabel = formatFrappeVersionLabel(this.frappeMajorVersion);
        const firstPreview =
            invocations.length === 1
                ? `${benchExe} --site ${site} --verbose run-tests ${describeSelectorArgs(invocations[0].selector)}`
                : undefined;

        return getDialog().prompt(
            {
                title:
                    invocations.length === 1
                        ? `Run Frappe Tests on "${site}"`
                        : `Run ${invocations.length} Frappe Test Invocation(s) on "${site}"`,
                confirmLabel: 'Run Tests',
                confirmIcon: 'play',
                cancelLabel: 'Cancel',
                summary:
                    invocations.length === 1 ? invocations[0].label : `${invocations.length} invocation(s) planned`,
                contextFacts: [
                    { label: 'Host', value: vscode.env.remoteName || 'local' },
                    { label: 'Site', value: site },
                    { label: 'Frappe', value: versionLabel },
                    { label: 'Bench', value: benchRoot },
                ],
                commandPreview: firstPreview,
                previewSectionTitle: `Planned Test Invocations (${invocations.length})`,
                previewItems:
                    invocations.length > 1
                        ? invocations.map((inv) => ({
                              label: inv.label,
                              description: describeSelectorArgs(inv.selector),
                          }))
                        : undefined,
            },
            token,
        );
    }

    private buildExpectedLeaves(
        inv: PlannedInvocation,
        itemById: ReadonlyMap<string, vscode.TestItem>,
    ): ExpectedTestLeaf[] {
        const leaves: ExpectedTestLeaf[] = [];
        for (const id of inv.leafIds) {
            const item = itemById.get(id);
            const meta = item ? this.metaByItem.get(item) : undefined;
            if (!item || !meta || !meta.moduleDotted || !meta.className) {
                continue;
            }
            const runtimeName = meta.runtimeNames?.[0] ?? meta.methodName;
            if (!runtimeName) {
                continue;
            }
            leaves.push({
                id,
                moduleDotted: meta.moduleDotted,
                className: meta.className,
                runtimeName,
            });
        }
        return leaves;
    }

    private buildTestMessage(messageText: string, filePath?: string): vscode.TestMessage {
        const msg = new vscode.TestMessage(messageText);
        if (filePath) {
            const line = extractFailureLine(messageText, filePath);
            if (line !== undefined) {
                msg.location = new vscode.Location(vscode.Uri.file(filePath), new vscode.Position(line - 1, 0));
            }
        }
        return msg;
    }

    private async prepareTempFiles(
        inv: PlannedInvocation,
        useJunit: boolean,
    ): Promise<{ junitXmlPath?: string; moduleListPath?: string; cleanup: () => Promise<void> }> {
        const needsTempDir = useJunit || inv.selector.kind === RunSelectorKind.ModuleList;
        if (!needsTempDir) {
            return { cleanup: async () => undefined };
        }
        const tmpDir = path.join(os.tmpdir(), TEMP_DIR_NAME);
        await fs.ensureDir(tmpDir);
        const tokenId = crypto.randomUUID();
        const createdPaths: string[] = [];

        let junitXmlPath: string | undefined;
        if (useJunit) {
            junitXmlPath = path.join(tmpDir, `junit-${tokenId}.xml`);
            createdPaths.push(junitXmlPath);
        }

        let moduleListPath: string | undefined;
        if (inv.selector.kind === RunSelectorKind.ModuleList) {
            moduleListPath = path.join(tmpDir, `modules-${tokenId}.txt`);
            await fs.writeFile(moduleListPath, `${inv.selector.modules.join('\n')}\n`, 'utf8');
            createdPaths.push(moduleListPath);
        }

        return {
            junitXmlPath,
            moduleListPath,
            cleanup: async () => {
                for (const file of createdPaths) {
                    await fs.remove(file).catch(() => undefined);
                }
            },
        };
    }

    private async parseInvocationOutcome(output: string, junitXmlPath: string | undefined): Promise<ParsedTestRun> {
        if (junitXmlPath && (await fs.pathExists(junitXmlPath))) {
            try {
                const xml = await fs.readFile(junitXmlPath, 'utf8');
                if (xml.includes('<testcase')) {
                    return parseJUnitXml(xml);
                }
            } catch {
                // Fall back to text parser below.
            }
        }
        return parseBenchTestOutput(output, this.frappeMajorVersion);
    }

    private applyAttributedResults(
        run: vscode.TestRun,
        inv: PlannedInvocation,
        expectedLeaves: readonly ExpectedTestLeaf[],
        itemById: ReadonlyMap<string, vscode.TestItem>,
        parsed: ParsedTestRun,
        exitCode: number | null,
        alreadySettledIds: ReadonlySet<string>,
    ): void {
        const attributed = attributeTestOutcomes(expectedLeaves, parsed, exitCode);
        for (const leaf of expectedLeaves) {
            if (alreadySettledIds.has(leaf.id)) {
                continue;
            }
            const vsItem = itemById.get(leaf.id);
            if (!vsItem) {
                continue;
            }
            const meta = this.metaByItem.get(vsItem);
            const outcome = attributed.byId.get(leaf.id);
            if (!outcome || outcome.status === TestOutcomeStatus.Errored) {
                const text = outcome?.message ?? 'Unattributed test outcome.';
                run.errored(vsItem, this.buildTestMessage(text, meta?.filePath), outcome?.durationMs);
                continue;
            }
            switch (outcome.status) {
                case TestOutcomeStatus.Passed:
                    run.passed(vsItem, outcome.durationMs);
                    break;
                case TestOutcomeStatus.Skipped:
                    run.skipped(vsItem);
                    break;
                case TestOutcomeStatus.Failed:
                    run.failed(
                        vsItem,
                        this.buildTestMessage(outcome.message ?? 'Test failed.', meta?.filePath),
                        outcome.durationMs,
                    );
                    break;
            }
        }

        if (attributed.unmatchedFailures.length > 0) {
            const rootItem = itemById.get(inv.rootId);
            if (rootItem) {
                const combined = attributed.unmatchedFailures
                    .map((f) => `${f.qualifiedKey}: ${f.message ?? 'Failed'}`)
                    .join('\n\n');
                run.failed(rootItem, new vscode.TestMessage(combined));
            }
        }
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
        const debugReady = await checkDebugpyLaunchReady(pythonPath, hasInstalledDebugpyAdapter(vscode.extensions.all));
        if (!debugReady.ready) {
            const action = debugReady.missingExtensionId ? 'Install Python Debugger' : undefined;
            const choice = await vscode.window.showWarningMessage(
                debugReady.error ?? 'Python Debugger (ms-python.debugpy) is required to debug Frappe tests.',
                ...(action ? [action] : []),
            );
            if (choice === action && debugReady.missingExtensionId) {
                await vscode.commands.executeCommand('workbench.extensions.search', debugReady.missingExtensionId);
            }
            return;
        }
        if (token.isCancellationRequested || !vscode.workspace.isTrusted) {
            return;
        }

        const { roots } = this.snapshotTree();
        const includeIds = request.include?.map((i) => i.id);
        const excludeIds = new Set(request.exclude?.map((i) => i.id) ?? []);
        const plan = planTestRun(roots, includeIds, excludeIds, this.frappeMajorVersion);

        if (plan.rejected.length > 0 && plan.invocations.length === 0) {
            void vscode.window.showWarningMessage(plan.rejected[0].reason);
            return;
        }

        const benchExe = await resolveBenchExecutable(this.benchRoot);
        const invocations = plan.invocations;
        let dialog: ApprovalDialogHandle | undefined;
        const getDialog = (): ApprovalDialogHandle => {
            if (!dialog || dialog.isDisposed) {
                dialog = openApprovalDialog(`Debug Frappe Tests on "${site}"`);
            }
            return dialog;
        };

        let approved = false;
        try {
            if (benchExe) {
                const allowReady = await this.ensureAllowTestsApproved(
                    this.benchRoot,
                    site,
                    benchExe,
                    token,
                    getDialog,
                );
                if (!allowReady || token.isCancellationRequested) {
                    return;
                }
                const depsReady = await this.ensureTestDevRequirementsApproved(
                    this.benchRoot,
                    site,
                    benchExe,
                    invocations,
                    token,
                    getDialog,
                );
                if (!depsReady || token.isCancellationRequested) {
                    return;
                }
            }
            approved = await getDialog().prompt(
                {
                    title: `Debug Frappe Tests on "${site}"`,
                    confirmLabel: 'Start Debugging',
                    confirmIcon: 'debug-alt',
                    cancelLabel: 'Cancel',
                    summary:
                        invocations.length > 0
                            ? invocations
                                  .map((i) => i.label)
                                  .slice(0, 3)
                                  .join('; ')
                            : 'Debug Frappe test runner',
                    contextFacts: [
                        { label: 'Host', value: vscode.env.remoteName || 'local' },
                        { label: 'Site', value: site },
                        { label: 'Frappe', value: formatFrappeVersionLabel(this.frappeMajorVersion) },
                        { label: 'Bench', value: this.benchRoot },
                    ],
                },
                token,
            );
        } finally {
            dialog?.close();
        }
        if (!approved || token.isCancellationRequested) {
            return;
        }

        if (invocations.length === 0) {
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

        for (const inv of invocations) {
            if (token.isCancellationRequested) {
                break;
            }
            let moduleListFilePath: string | undefined;
            if (inv.selector.kind === RunSelectorKind.ModuleList) {
                const tmpDir = path.join(os.tmpdir(), TEMP_DIR_NAME);
                await fs.ensureDir(tmpDir);
                moduleListFilePath = path.join(tmpDir, `debug-modules-${crypto.randomUUID()}.txt`);
                await fs.writeFile(moduleListFilePath, `${inv.selector.modules.join('\n')}\n`, 'utf8');
            }
            const built = buildDebugpyConfig({
                targetKind: 'test',
                benchRoot: this.benchRoot,
                site,
                pythonPath,
                testSelector: inv.selector,
                moduleListFilePath,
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
        const combinedCts = new vscode.CancellationTokenSource();
        const onCancel = () => combinedCts.cancel();
        if (token.isCancellationRequested || run.token.isCancellationRequested) {
            combinedCts.cancel();
        }
        const tokenSub = token.onCancellationRequested(onCancel);
        const runTokenSub = run.token.onCancellationRequested(onCancel);
        const effectiveToken = combinedCts.token;

        try {
            const initialBenchRoot = this.benchRoot;
            const site = this.getActiveSite() || this.activeSite;
            if (!initialBenchRoot || !site) {
                run.appendOutput('Frappe bench root or active site is not configured.\r\n');
                void vscode.window.showWarningMessage(
                    'Select an active Frappe site from the Status Bar before running tests.',
                );
                return;
            }

            const benchExe = await resolveBenchExecutable(initialBenchRoot);
            if (!benchExe) {
                run.appendOutput('Could not resolve bench executable.\r\n');
                return;
            }

            const { roots, itemById } = this.snapshotTree();
            const includeIds = request.include?.map((i) => i.id);
            const excludeIds = new Set(request.exclude?.map((i) => i.id) ?? []);
            const plan = planTestRun(roots, includeIds, excludeIds, this.frappeMajorVersion);

            for (const rej of plan.rejected) {
                const item = itemById.get(rej.nodeId);
                if (item) {
                    run.errored(item, new vscode.TestMessage(rej.reason));
                }
            }
            if (plan.invocations.length === 0) {
                return;
            }

            let dialog: ApprovalDialogHandle | undefined;
            const getDialog = (): ApprovalDialogHandle => {
                if (!dialog || dialog.isDisposed) {
                    dialog = openApprovalDialog(`Run Frappe Tests on "${site}"`);
                }
                return dialog;
            };

            let approved = false;
            try {
                const allowReady = await this.ensureAllowTestsApproved(
                    initialBenchRoot,
                    site,
                    benchExe,
                    effectiveToken,
                    getDialog,
                );
                if (!allowReady || effectiveToken.isCancellationRequested) {
                    run.appendOutput('Frappe test run cancelled before dispatch.\r\n');
                    return;
                }

                const depsReady = await this.ensureTestDevRequirementsApproved(
                    initialBenchRoot,
                    site,
                    benchExe,
                    plan.invocations,
                    effectiveToken,
                    getDialog,
                    run,
                );
                if (!depsReady || effectiveToken.isCancellationRequested) {
                    run.appendOutput('Frappe test run cancelled before dispatch.\r\n');
                    return;
                }

                approved = await this.requestTestRunApproval(
                    initialBenchRoot,
                    site,
                    benchExe,
                    plan.invocations,
                    effectiveToken,
                    getDialog,
                );
            } finally {
                dialog?.close();
            }
            if (!approved || effectiveToken.isCancellationRequested) {
                run.appendOutput('Frappe test run cancelled by user.\r\n');
                return;
            }

            const currentSiteAfterConfirm = this.getActiveSite() || this.activeSite;
            if (this.benchRoot !== initialBenchRoot || currentSiteAfterConfirm !== site) {
                run.appendOutput('Active Frappe bench or site changed during approval; aborting test run.\r\n');
                void vscode.window.showWarningMessage(
                    'Active Frappe bench or site changed during approval; test run aborted.',
                );
                return;
            }

            const useJunit = shouldUseJUnitXml(this.frappeMajorVersion) && (await this.isXmlRunnerAvailable());
            for (const inv of plan.invocations) {
                if (effectiveToken.isCancellationRequested) {
                    break;
                }
                const currentSiteLoop = this.getActiveSite() || this.activeSite;
                if (this.benchRoot !== initialBenchRoot || currentSiteLoop !== site) {
                    run.appendOutput(
                        'Active Frappe bench or site changed mid-run; stopping remaining test invocations.\r\n',
                    );
                    break;
                }
                await this.executeSingleInvocation(
                    run,
                    inv,
                    itemById,
                    initialBenchRoot,
                    site,
                    benchExe,
                    useJunit,
                    effectiveToken,
                );
            }
        } finally {
            tokenSub.dispose();
            runTokenSub.dispose();
            combinedCts.dispose();
            run.end();
        }
    }

    private flushLiveUiUpdates(
        run: vscode.TestRun,
        itemById: ReadonlyMap<string, vscode.TestItem>,
        updates: readonly LiveUiUpdate[],
    ): void {
        // Coalesce: if a test already has a terminal outcome in this same 50ms window,
        // skip emitting a redundant `run.started(item)` IPC right before it.
        const terminalInBatch = new Set<string>();
        for (const u of updates) {
            if (u.kind === 'outcome') {
                terminalInBatch.add(u.id);
            }
        }
        for (const u of updates) {
            if (u.kind === 'started') {
                for (const id of u.ids) {
                    if (terminalInBatch.has(id)) {
                        continue;
                    }
                    const item = itemById.get(id);
                    if (item) {
                        run.started(item);
                    }
                }
                continue;
            }
            const item = itemById.get(u.id);
            if (item) {
                this.applyLiveOutcome(run, item, u.outcome);
            }
        }
    }

    private applyLiveOutcome(run: vscode.TestRun, item: vscode.TestItem, outcome: AttributedLeafOutcome): void {
        switch (outcome.status) {
            case TestOutcomeStatus.Passed:
                run.passed(item, outcome.durationMs);
                break;
            case TestOutcomeStatus.Skipped:
                run.skipped(item);
                break;
            case TestOutcomeStatus.Failed:
                run.failed(
                    item,
                    new vscode.TestMessage(outcome.message ?? 'Test failed (collecting traceback…)'),
                    outcome.durationMs,
                );
                break;
            case TestOutcomeStatus.Errored:
                run.errored(
                    item,
                    new vscode.TestMessage(outcome.message ?? 'Test errored (collecting traceback…)'),
                    outcome.durationMs,
                );
                break;
        }
    }

    private async executeSingleInvocation(
        run: vscode.TestRun,
        inv: PlannedInvocation,
        itemById: ReadonlyMap<string, vscode.TestItem>,
        benchRoot: string,
        site: string,
        benchExe: string,
        useJunit: boolean,
        token: vscode.CancellationToken,
    ): Promise<void> {
        const expectedLeaves = this.buildExpectedLeaves(inv, itemById);
        const vsItems = expectedLeaves
            .map((leaf) => itemById.get(leaf.id))
            .filter((x): x is vscode.TestItem => x !== undefined);
        // VS Code automatically marks included items queued on `createTestRun(request)`,
        // so avoid a synchronous 5,000+ item `run.enqueued(...)` burst on full-app runs.
        if (vsItems.length === 1) {
            run.started(vsItems[0]);
        }

        const outputBatcher = createTimedBatcher<string>(OUTPUT_FLUSH_MS, (chunks) => {
            run.appendOutput(chunks.join(''));
        });
        const liveUiBatcher = createTimedBatcher<LiveUiUpdate>(LIVE_UI_FLUSH_MS, (updates) => {
            this.flushLiveUiUpdates(run, itemById, updates);
        });

        const liveStream = createLiveTestResultStream(expectedLeaves, this.frappeMajorVersion, {
            onLeavesStarted: (ids) => {
                liveUiBatcher.push({ kind: 'started', ids });
            },
            onLeafOutcome: (id, outcome) => {
                liveUiBatcher.push({ kind: 'outcome', id, outcome });
            },
        });

        const tmp = await this.prepareTempFiles(inv, useJunit);
        const args = buildRunTestsArgv({
            site,
            selector: inv.selector,
            verbose: true,
            junitXmlPath: tmp.junitXmlPath,
            moduleListFilePath: tmp.moduleListPath,
        });
        run.appendOutput(`$ ${benchExe} ${args.join(' ')}\r\n`);

        const abortController = new AbortController();
        if (token.isCancellationRequested) {
            abortController.abort();
        }
        const cancelSub = token.onCancellationRequested(() => abortController.abort());
        let streamedAny = false;

        try {
            const outcome = await this.gateway.executeFinite(
                {
                    hostId: vscode.env.remoteName || 'local',
                    benchRoot,
                    site,
                    operation: 'run-tests',
                    executable: benchExe,
                    argv: args,
                    env: { PYTHONUNBUFFERED: '1' },
                    alreadyConfirmed: true,
                    summary: inv.label,
                },
                abortController.signal,
                (chunk) => {
                    streamedAny = true;
                    liveStream.push(chunk);
                    outputBatcher.push(chunk.replace(/\r?\n/g, '\r\n'));
                },
            );
            liveStream.flush();
            liveUiBatcher.flushNow();
            outputBatcher.flushNow();

            if (!streamedAny && outcome.output) {
                run.appendOutput(outcome.output.replace(/\r?\n/g, '\r\n'));
            }
            if (outcome.omittedBytes > 0) {
                run.appendOutput(`\r\n[output bounded at 1 MiB; ${outcome.omittedBytes} earlier byte(s) omitted]\r\n`);
            }

            if (token.isCancellationRequested) {
                run.appendOutput('\r\nFrappe test run stopped by user.\r\n');
                return;
            }

            if (outcome.status === 'rejected' || outcome.status === 'busy' || outcome.status === 'indeterminate') {
                const msg = outcome.reason ?? `Test execution ${outcome.status}.`;
                for (const item of vsItems) {
                    if (liveStream.settledIds.has(item.id) || liveStream.liveFailedIds.has(item.id)) {
                        continue;
                    }
                    run.errored(item, new vscode.TestMessage(msg));
                }
                return;
            }

            const notice = detectRunnerNotice(outcome.output);
            if (notice?.kind === RunnerNoticeKind.TestingDisabled) {
                for (const item of vsItems) {
                    run.errored(item, new vscode.TestMessage(notice.message));
                }
                return;
            }
            if (notice?.kind === RunnerNoticeKind.MissingDependency) {
                run.appendOutput(`\r\n[error] ${notice.message}\r\n`);
                for (const item of vsItems) {
                    run.errored(item, new vscode.TestMessage(notice.message));
                }
                return;
            }
            if (notice?.kind === RunnerNoticeKind.XmlRunnerMissing) {
                const py = this.getActiveInterpreterPath();
                if (py) {
                    this.xmlrunnerCache.set(py, false);
                }
                run.appendOutput(`\r\n[info] ${notice.message}\r\n`);
            }

            const parsed = await this.parseInvocationOutcome(outcome.output, tmp.junitXmlPath);
            this.applyAttributedResults(
                run,
                inv,
                expectedLeaves,
                itemById,
                parsed,
                outcome.exitCode ?? null,
                liveStream.settledIds,
            );
        } finally {
            liveUiBatcher.dispose();
            outputBatcher.dispose();
            cancelSub.dispose();
            await tmp.cleanup();
        }
    }

    public dispose(): void {
        if (this.watcherFlushTimer) {
            clearTimeout(this.watcherFlushTimer);
            this.watcherFlushTimer = undefined;
        }
        this.pendingRefreshUris.clear();
        this.pendingDeleteKeys.clear();
        this.fileStatCache.clear();
        for (const d of this.disposables) {
            d.dispose();
        }
    }
}

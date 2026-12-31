import * as assert from 'node:assert/strict';
import { spawn, type ChildProcess } from 'node:child_process';
import * as fs from 'node:fs';
import * as http from 'node:http';
import * as path from 'node:path';
import * as vscode from 'vscode';

/** Narrow read-only surface returned by extension.activate() strictly in ExtensionMode.Test. */
export interface E2eTestApi {
    readonly getClient: () =>
        | {
              isRunning: () => boolean;
              sendRequest: <R = unknown>(method: string, params?: unknown) => Promise<R>;
          }
        | undefined;
    readonly getMcpEndpoint: () =>
        | {
              url: string;
              token: string;
              benchRoot?: string;
              mode?: string;
          }
        | undefined;
    readonly getTreeViewHelper: () =>
        | {
              readonly serverInitialized: boolean;
              readonly isSourceIndexing: boolean;
              readonly lastAppCount: number;
              readonly lastDocTypeCount: number;
              getPaginatedData: (req: Record<string, unknown>) => Promise<Record<string, unknown> | undefined>;
              getChildren: (element?: unknown) => Promise<unknown[]>;
          }
        | undefined;
    readonly getTestController: () =>
        | {
              readonly testItems: vscode.TestItemCollection;
              readonly treeLayout: string;
              discoverAllTests: () => Promise<void>;
              runAppTests: (appName?: string) => Promise<void>;
          }
        | undefined;
    readonly getActiveBenchRoot: () => string | undefined;
    readonly getActiveSite: () => string | undefined;
    readonly getStorageDir: () => string;
}

export interface E2eEnvironment {
    readonly benchDir: string;
    readonly siteName: string;
    readonly pythonExe: string;
    readonly webOrigin: string;
    readonly repoRoot: string;
    readonly e2eAppPkg: string;
    readonly mode: 'dev' | 'packaged';
    readonly vsixPath?: string;
}

export function getE2eEnv(): E2eEnvironment {
    const benchDir = process.env.FRAPPE_E2E_BENCH!;
    const siteName = process.env.FRAPPE_E2E_SITE || 'frappe-vscode.localhost';
    const pythonExe = process.env.FRAPPE_E2E_PYTHON!;
    const webOrigin = process.env.FRAPPE_E2E_WEB_URL || 'http://127.0.0.1:8000';
    const repoRoot = process.env.FRAPPE_E2E_REPO_ROOT!;
    const mode: 'dev' | 'packaged' = process.env.FRAPPE_E2E_MODE === 'packaged' ? 'packaged' : 'dev';
    const vsixPath = process.env.FRAPPE_E2E_VSIX?.trim() || undefined;
    assert.ok(benchDir && fs.existsSync(benchDir), `Expected FRAPPE_E2E_BENCH directory: ${benchDir}`);
    assert.ok(repoRoot && fs.existsSync(repoRoot), `Expected FRAPPE_E2E_REPO_ROOT directory: ${repoRoot}`);
    const e2eAppPkg = path.join(benchDir, 'apps', 'e2e_demo', 'e2e_demo');
    assert.ok(fs.existsSync(e2eAppPkg), `Expected real e2e_demo app package at ${e2eAppPkg}`);
    return { benchDir, siteName, pythonExe, webOrigin, repoRoot, e2eAppPkg, mode, vsixPath };
}

export async function waitFor<T>(
    label: string,
    predicate: () => Promise<T | undefined> | T | undefined,
    timeoutMs: number = 60_000,
    intervalMs: number = 250,
): Promise<T> {
    const deadline = Date.now() + timeoutMs;
    let lastError: unknown;
    while (Date.now() < deadline) {
        try {
            const value = await predicate();
            if (value !== undefined) {
                return value;
            }
        } catch (err) {
            lastError = err;
        }
        await new Promise((resolve) => setTimeout(resolve, intervalMs));
    }
    throw new Error(
        `Timed out after ${timeoutMs}ms waiting for ${label}${lastError ? ` (last error: ${lastError})` : ''}`,
    );
}

let cachedTestApi: E2eTestApi | undefined;

export async function activateAndWaitForReady(): Promise<E2eTestApi> {
    if (cachedTestApi?.getClient()?.isRunning() && cachedTestApi.getTreeViewHelper()?.serverInitialized) {
        return cachedTestApi;
    }
    const ext = vscode.extensions.getExtension<E2eTestApi | undefined>('saivineeth.frappe-vscode');
    assert.ok(ext, 'Expected saivineeth.frappe-vscode extension to be discovered by Extension Host');
    const api = await ext.activate();
    assert.equal(ext.isActive, true, 'Extension must activate cleanly');
    assert.ok(api, 'Extension must return read-only E2eTestApi when running in ExtensionMode.Test');

    await waitFor(
        'Frappe LSP server to initialize and finish indexing real bench',
        () => {
            const client = api.getClient();
            const helper = api.getTreeViewHelper();
            if (client?.isRunning() && helper?.serverInitialized && !helper.isSourceIndexing) {
                return true;
            }
            return undefined;
        },
        90_000,
        400,
    );

    cachedTestApi = api;
    return api;
}

export async function openAndShow(filePath: string): Promise<{ doc: vscode.TextDocument; editor: vscode.TextEditor }> {
    const doc = await vscode.workspace.openTextDocument(vscode.Uri.file(filePath));
    const editor = await vscode.window.showTextDocument(doc);
    return { doc, editor };
}

export function getDiagnosticCodes(uri: vscode.Uri): string[] {
    return vscode.languages
        .getDiagnostics(uri)
        .filter((d) => d.source === 'frappe')
        .map((d) => (typeof d.code === 'object' && d.code !== null ? String(d.code.value) : String(d.code ?? '')));
}

async function closeAllEditorsCleanly(): Promise<void> {
    // Revert & close any dirty editors/notebooks first so Debug mode's graceful closeWindow()
    // never blocks on a "Save changes?" modal.
    for (let i = 0; i < 30; i += 1) {
        const hasOpen =
            vscode.window.activeTextEditor !== undefined ||
            vscode.window.activeNotebookEditor !== undefined ||
            vscode.window.tabGroups.all.some((g) => g.tabs.length > 0);
        if (!hasOpen) {
            break;
        }
        const activeTab = vscode.window.tabGroups.activeTabGroup.activeTab;
        const isDirty = Boolean(
            activeTab?.isDirty ||
            vscode.window.activeTextEditor?.document.isDirty ||
            vscode.window.activeNotebookEditor?.notebook.isDirty,
        );
        try {
            if (isDirty) {
                await vscode.commands.executeCommand('workbench.action.revertAndCloseActiveEditor');
            } else {
                await vscode.commands.executeCommand('workbench.action.closeActiveEditor');
            }
        } catch {
            break;
        }
    }
    try {
        await vscode.commands.executeCommand('workbench.action.closeAllEditors');
    } catch {
        // ignore
    }
}

export async function withTempBenchFile<T>(
    filePath: string,
    content: string,
    fn: (filePath: string, doc: vscode.TextDocument, editor: vscode.TextEditor) => Promise<T>,
): Promise<T> {
    fs.mkdirSync(path.dirname(filePath), { recursive: true });
    fs.writeFileSync(filePath, content, 'utf-8');
    try {
        const { doc, editor } = await openAndShow(filePath);
        return await fn(filePath, doc, editor);
    } finally {
        try {
            await vscode.commands.executeCommand('workbench.action.revertAndCloseActiveEditor');
        } catch {
            // ignore
        }
        try {
            fs.rmSync(filePath, { force: true });
        } catch {
            // ignore
        }
    }
}

/**
 * Wait for VS Code's Extension Host tab model (`tabGroups.all`) to sync a newly
 * created webview tab from the renderer process and assert no duplicates exist.
 */
export async function waitForSingleWebviewTab(label: string, timeoutMs: number = 15_000): Promise<vscode.Tab> {
    let lastLabels: string[] = [];
    let matching: vscode.Tab[];
    try {
        matching = await waitFor(
            `webview tab "${label}"`,
            () => {
                const allTabs = vscode.window.tabGroups.all.flatMap((g) => g.tabs);
                lastLabels = allTabs.map((t) => t.label);
                const found = allTabs.filter((t) => t.label === label);
                return found.length > 0 ? found : undefined;
            },
            timeoutMs,
            150,
        );
    } catch (err) {
        throw new Error(
            `${err instanceof Error ? err.message : String(err)} (observed tabs: ${JSON.stringify(lastLabels)})`,
        );
    }
    assert.equal(
        matching.length,
        1,
        `Expected single reused "${label}" tab, found ${matching.length} (observed tabs: ${JSON.stringify(lastLabels)})`,
    );
    return matching[0];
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

/**
 * Ensure a real `bench serve` HTTP server is listening at `webOrigin` (needed when E2E tests
 * are launched directly via VS Code Extension Test Runner / `.vscode-test.mjs` without `bench start`).
 */
async function ensureLiveBenchWebServer(
    benchDir: string,
    webOrigin: string,
): Promise<{ origin: string; child?: ChildProcess }> {
    if (await probeHttpPing(webOrigin)) {
        return { origin: webOrigin };
    }
    const parsedPort = Number.parseInt(new URL(webOrigin).port || '8000', 10);
    const port = Number.isFinite(parsedPort) && parsedPort > 0 ? parsedPort : 8000;
    const spawnEnv = { ...process.env };
    delete spawnEnv.VIRTUAL_ENV;
    const child = spawn('bench', ['serve', '--port', String(port)], {
        cwd: benchDir,
        env: spawnEnv,
        stdio: 'ignore',
        detached: process.platform !== 'win32',
    });

    const deadline = Date.now() + 45_000;
    while (Date.now() < deadline) {
        if (child.exitCode !== null) {
            break;
        }
        if (await probeHttpPing(webOrigin)) {
            return { origin: webOrigin, child };
        }
        await new Promise((r) => setTimeout(r, 400));
    }
    return { origin: webOrigin, child };
}

function stopBenchWebServer(child: ChildProcess | undefined): void {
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

export interface E2eLifecycleOptions {
    /** Start a real `bench serve` HTTP server if none is listening at `webOrigin` (default: false). */
    readonly withWebServer?: boolean;
    /** Optional suite-specific teardown run before editors & web server are cleaned up. */
    readonly afterAll?: (ctx: E2eTestContext) => Promise<void> | void;
}

/**
 * Shared E2E fixture/context registered via `useE2eLifecycle()` inside a top-level Mocha `suite(...)`.
 *
 * Centralizes bench environment lookup, extension + LSP activation, optional `bench serve` lifecycle,
 * and guaranteed editor/resource cleanup even when tests fail (so VS Code Debug mode closes cleanly).
 */
export class E2eTestContext {
    public readonly env: E2eEnvironment;
    private _api: E2eTestApi | undefined;
    private _webServerChild: ChildProcess | undefined;

    constructor(env: E2eEnvironment = getE2eEnv()) {
        this.env = env;
    }

    /** Active ExtensionMode.Test API (populated during suiteSetup). */
    get api(): E2eTestApi {
        assert.ok(this._api, 'E2eTestContext.api accessed before suiteSetup completed');
        return this._api;
    }

    /** Active LSP LanguageClient (throws if client is not running). */
    get client(): NonNullable<ReturnType<E2eTestApi['getClient']>> {
        const client = this.api.getClient();
        assert.ok(client, 'Expected running Frappe LSP client');
        return client;
    }

    /** Ensure extension & LSP are active and ready (also safe to call after LSP restart). */
    async ready(): Promise<E2eTestApi> {
        this._api = await activateAndWaitForReady();
        return this._api;
    }

    /** Create a temporary file inside the bench, show it, run `fn`, then revert/close and delete it. */
    async withTempFile<T>(
        filePath: string,
        content: string,
        fn: (filePath: string, doc: vscode.TextDocument, editor: vscode.TextEditor) => Promise<T>,
    ): Promise<T> {
        return withTempBenchFile(filePath, content, fn);
    }

    /** @internal Called by `useE2eLifecycle`'s `suiteSetup` hook. */
    async _setup(options: E2eLifecycleOptions): Promise<void> {
        await this.ready();
        if (options.withWebServer) {
            const live = await ensureLiveBenchWebServer(this.env.benchDir, this.env.webOrigin);
            this._webServerChild = live.child;
        }
    }

    /** @internal Called by `useE2eLifecycle`'s `suiteTeardown` hook (always runs even on test failures). */
    async _teardown(options: E2eLifecycleOptions): Promise<void> {
        let afterAllError: unknown;
        try {
            if (options.afterAll) {
                await options.afterAll(this);
            }
        } catch (err) {
            afterAllError = err;
        } finally {
            stopBenchWebServer(this._webServerChild);
            this._webServerChild = undefined;
            await closeAllEditorsCleanly();
        }
        if (afterAllError !== undefined) {
            throw afterAllError;
        }
    }
}

/**
 * Register shared E2E setup & cleanup hooks on the enclosing Mocha `suite(...)`.
 *
 * Always call this inside a top-level Mocha `suite(...)` (never wrap `suite`/`test` in a
 * custom base class) so `ms-vscode.extension-test-runner` static discovery keeps working.
 */
export function useE2eLifecycle(options: E2eLifecycleOptions = {}): E2eTestContext {
    const ctx = new E2eTestContext();
    suiteSetup(async () => {
        await ctx._setup(options);
    });
    suiteTeardown(async () => {
        await ctx._teardown(options);
    });
    return ctx;
}

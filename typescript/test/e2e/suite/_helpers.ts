import * as assert from 'node:assert/strict';
import * as fs from 'node:fs';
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
            await vscode.commands.executeCommand('workbench.action.closeActiveEditor');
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

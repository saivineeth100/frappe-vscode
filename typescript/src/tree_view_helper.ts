import * as vscode from 'vscode';
import { ClientSetupContext, traceLog } from './common';
import { FrappeApp } from './models/FrappeApp';
import type { CustomTreeItem } from './views/apps_provider';

export type FrappeLanguageClient = ClientSetupContext['client'];

interface IParserStatusPayload {
    message?: string;
    appCount?: number;
    docTypeCount?: number;
    mode?: string;
    error?: boolean;
}

export interface IMcpStatusSummary {
    running: boolean;
    port?: number | null;
    url?: string | null;
    benchRoot?: string | null;
    mode?: string;
    toolCount?: number;
    resourceCount?: number;
    promptCount?: number;
}

export interface IHooksSummary {
    docEventCount: number;
    overrideCount: number;
    opaqueCount: number;
    opaqueHooks: Array<{
        app: string;
        hook: string;
        file: string;
        line: number;
        raw: string;
    }>;
}

export interface IBenchInfoPayload {
    isBenchWorkspace?: boolean;
    mode?: string;
    benchRoot?: string;
    pythonVersion?: string;
    apps?: Array<{ name: string; version?: string | null }>;
}

export class TreeViewHelper {
    serverIntialized: boolean = false;
    client?: FrappeLanguageClient;
    treeView?: vscode.TreeView<CustomTreeItem>;
    statusBarItem?: vscode.StatusBarItem;
    onDidChangeAppTreeData?: vscode.EventEmitter<void | CustomTreeItem | CustomTreeItem[] | null | undefined>;
    benchInfo?: IBenchInfoPayload;
    mcpReadyUrl?: string;
    private _resolveProgress?: () => void;
    private _cachedApps?: FrappeApp[];
    private _lastAppCount = 0;
    private _lastDocTypeCount = 0;

    constructor(client?: FrappeLanguageClient) {
        if (client) {
            this.attachClient(client);
        }
    }

    setTreeView(treeView: vscode.TreeView<CustomTreeItem>) {
        this.treeView = treeView;
    }

    setStatusBarItem(statusBarItem: vscode.StatusBarItem) {
        this.statusBarItem = statusBarItem;
        this.statusBarItem.show();
    }

    setLoading(message: string) {
        this.serverIntialized = false;
        this._cachedApps = undefined;
        this.mcpReadyUrl = undefined;
        if (this.treeView) {
            this.treeView.message = message;
        }
        if (this.statusBarItem) {
            this.statusBarItem.text = '$(sync~spin) Frappe: Loading...';
            this.statusBarItem.tooltip = message;
            this.statusBarItem.command = 'frappe_apps.focus';
        }
        this._ensureProgress();
        this.onDidChangeAppTreeData?.fire(undefined);
    }

    setIndexingPending() {
        if (this.serverIntialized) {
            return;
        }
        if (
            this.treeView &&
            (!this.treeView.message || this.treeView.message === 'Starting Frappe language server...')
        ) {
            this.treeView.message = 'Loading Frappe apps...';
        }
        if (this.statusBarItem) {
            this.statusBarItem.text = '$(sync~spin) Frappe: Indexing apps...';
            this.statusBarItem.tooltip = 'Indexing Frappe DocTypes and Reports';
        }
        this._ensureProgress();
    }

    setError(message: string) {
        this.serverIntialized = false;
        this._cachedApps = undefined;
        this.mcpReadyUrl = undefined;
        this._endProgress();
        if (this.treeView) {
            this.treeView.message = message;
        }
        if (this.statusBarItem) {
            this.statusBarItem.text = '$(warning) Frappe: Setup needed';
            this.statusBarItem.tooltip = message;
            this.statusBarItem.command = 'frappe_apps.focus';
        }
        this.onDidChangeAppTreeData?.fire(undefined);
    }

    attachClient(
        client: FrappeLanguageClient | undefined,
        registerDisposable?: (disposable: vscode.Disposable) => void,
    ) {
        this.client = client;
        this._cachedApps = undefined;
        if (!client) {
            this.serverIntialized = false;
            this.benchInfo = undefined;
            this.mcpReadyUrl = undefined;
            this._endProgress();
            this.onDidChangeAppTreeData?.fire(undefined);
            return;
        }
        const progressDisposable = client.onNotification('frappe/parser_progress', (params: IParserStatusPayload) =>
            this.handleProgress(params),
        );
        const initDisposable = client.onNotification('frappe/parser_intiliazed', (params: IParserStatusPayload) =>
            this.handleIntializer(params),
        );
        const benchDisposable = client.onNotification('frappe/benchDetected', (params: IBenchInfoPayload) => {
            this.benchInfo = params;
            this._updateReadyStatusBar();
            this.onDidChangeAppTreeData?.fire(undefined);
        });
        const mcpDisposable = client.onNotification('frappe/mcpReady', (params: { url?: string }) => {
            this.mcpReadyUrl = params?.url;
            this._updateReadyStatusBar();
            this.onDidChangeAppTreeData?.fire(undefined);
        });
        registerDisposable?.(progressDisposable);
        registerDisposable?.(initDisposable);
        registerDisposable?.(benchDisposable);
        registerDisposable?.(mcpDisposable);
    }

    handleProgress(params?: IParserStatusPayload) {
        const message = params?.message || 'Loading Frappe apps...';
        if (this.treeView) {
            this.treeView.message = message;
        }
        if (this.statusBarItem) {
            this.statusBarItem.text = '$(sync~spin) Frappe: Indexing...';
            this.statusBarItem.tooltip = message;
        }
        this._ensureProgress();
    }

    handleIntializer(params?: IParserStatusPayload) {
        traceLog(`Received frappe/parser_intiliazed notification: ${JSON.stringify(params ?? {})}`);
        this._cachedApps = undefined;
        this._endProgress();
        if (params?.error) {
            this.serverIntialized = false;
            if (this.treeView) {
                this.treeView.message = 'Failed to load Frappe apps. Check Output for details.';
            }
            if (this.statusBarItem) {
                this.statusBarItem.text = '$(error) Frappe: Error';
                this.statusBarItem.tooltip = 'Failed to load Frappe apps. Open Output panel for details.';
                this.statusBarItem.command = 'frappe_apps.focus';
            }
        } else {
            this.serverIntialized = true;
            this._lastAppCount = params?.appCount ?? 0;
            this._lastDocTypeCount = params?.docTypeCount ?? 0;
            if (this.treeView) {
                this.treeView.message = this._lastAppCount === 0 ? 'No Frappe apps found in bench.' : undefined;
            }
            this._updateReadyStatusBar();
        }
        this.onDidChangeAppTreeData?.fire(undefined);
    }

    private _updateReadyStatusBar() {
        if (!this.statusBarItem || !this.serverIntialized) {
            return;
        }
        const frappeApp = this.benchInfo?.apps?.find((a) => a.name === 'frappe');
        const versionTag = frappeApp?.version ? `v${frappeApp.version}` : `${this._lastAppCount} apps`;
        const mcpEnabled = vscode.workspace.getConfiguration('frappe-vscode').get<boolean>('mcp.enabled', true);
        const mcpLabel = !mcpEnabled ? 'MCP Off' : this.mcpReadyUrl ? 'MCP Ready' : 'MCP Starting';
        this.statusBarItem.text = `$(database) Frappe: ${versionTag} | ${mcpLabel}`;
        this.statusBarItem.tooltip = `${this._lastAppCount} app(s) · ${this._lastDocTypeCount} DocTypes — Click for Frappe AI & Bench actions`;
        this.statusBarItem.command = 'frappe-vscode.showQuickMenu';
    }

    async refreshFromServer(): Promise<boolean> {
        if (!this.client || !this.client.isRunning()) {
            return false;
        }
        this.setLoading('Refreshing Frappe apps...');
        await this.client.sendNotification('frappe/refresh');
        return true;
    }

    async getDataFromServer(): Promise<FrappeApp[]> {
        if (!this.client || !this.serverIntialized) {
            return [];
        }
        if (this._cachedApps) {
            return this._cachedApps;
        }
        traceLog('Requesting Frappe apps from language server (frappe/get_data)...');
        const data = await this.client.sendRequest<FrappeApp[]>('frappe/get_data', { dataType: 'app' });
        const apps = data ?? [];
        this._cachedApps = apps;
        traceLog(`Loaded ${apps.length} Frappe app(s) for tree view.`);
        if (this.treeView && apps.length === 0) {
            this.treeView.message = 'No Frappe apps found in bench.';
        }
        return apps;
    }

    async getMcpStatus(): Promise<IMcpStatusSummary | undefined> {
        if (!this.client || !this.client.isRunning()) {
            return undefined;
        }
        try {
            return await this.client.sendRequest<IMcpStatusSummary>('frappe/get_mcp_status');
        } catch {
            return undefined;
        }
    }

    async getHooksSummary(): Promise<IHooksSummary | undefined> {
        if (!this.client || !this.client.isRunning()) {
            return undefined;
        }
        try {
            return await this.client.sendRequest<IHooksSummary>('frappe/get_hooks_summary');
        } catch {
            return undefined;
        }
    }

    private _ensureProgress() {
        if (this._resolveProgress) {
            return;
        }
        void vscode.window.withProgress(
            {
                location: { viewId: 'frappe_apps' },
            },
            () =>
                new Promise<void>((resolve) => {
                    this._resolveProgress = resolve;
                }),
        );
    }

    private _endProgress() {
        if (this._resolveProgress) {
            const resolve = this._resolveProgress;
            this._resolveProgress = undefined;
            resolve();
        }
    }
}

import * as vscode from 'vscode';
import { ClientSetupContext, traceLog } from './common';
import { FrappeApp } from './models/FrappeApp';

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
    defaultSite?: string | null;
    availableSites?: string[];
    pythonVersion?: string;
    apps?: Array<{ name: string; version?: string | null }>;
}

/* eslint-disable @typescript-eslint/naming-convention */
export interface IDocTypeGraphData {
    center: {
        doctype: string;
        app: string;
        module: string;
        dir_path: string;
        json_path: string;
        istable: boolean;
        issingle: boolean;
        is_submittable: boolean;
        is_tree: boolean;
        field_count: number;
    };
    outgoing: Array<{
        fieldname: string;
        label: string;
        fieldtype: string;
        target_doctype: string;
        source: string;
        is_custom: boolean;
    }>;
    incoming: Array<{
        source_doctype: string;
        app: string;
        fieldname: string;
        fieldtype: string;
        source: string;
        is_custom: boolean;
    }>;
    customizations: {
        custom_fields_by_app: Record<string, number>;
        property_setter_count: number;
        doc_events_count: number;
        override_count: number;
        client_script_count: number;
    };
}
/* eslint-enable @typescript-eslint/naming-convention */

export class TreeViewHelper {
    serverInitialized: boolean = false;
    client?: FrappeLanguageClient;
    statusBarItem?: vscode.StatusBarItem;
    private readonly _onDidChangeAppsState = new vscode.EventEmitter<void>();
    readonly onDidChangeAppsState: vscode.Event<void> = this._onDidChangeAppsState.event;
    private readonly _onDidChangeAiState = new vscode.EventEmitter<void>();
    readonly onDidChangeAiState: vscode.Event<void> = this._onDidChangeAiState.event;
    benchInfo?: IBenchInfoPayload;
    mcpReadyUrl?: string;
    lastErrorMessage?: string;
    loadingMessage?: string;
    private _resolveProgress?: () => void;
    private _cachedApps?: FrappeApp[];
    private _pendingAppsPromise?: Promise<FrappeApp[]>;
    private _lastAppCount = 0;
    private _lastDocTypeCount = 0;
    private _sourceIndexPending = false;

    constructor(client?: FrappeLanguageClient) {
        if (client) {
            this.attachClient(client);
        }
    }

    setStatusBarItem(statusBarItem: vscode.StatusBarItem) {
        this.statusBarItem = statusBarItem;
        this.statusBarItem.show();
    }

    setLoading(message: string) {
        this.serverInitialized = false;
        this._sourceIndexPending = false;
        this._cachedApps = undefined;
        this._pendingAppsPromise = undefined;
        this.mcpReadyUrl = undefined;
        this.lastErrorMessage = undefined;
        this.loadingMessage = message;
        if (this.statusBarItem) {
            this.statusBarItem.text = '$(sync~spin) Frappe: Loading...';
            this.statusBarItem.tooltip = message;
            this.statusBarItem.command = 'frappe_apps.focus';
        }
        this._ensureProgress();
        this._fireTreeDataChanged();
    }

    private _fireTreeDataChanged(aiOnly = false): void {
        if (!aiOnly) {
            this._onDidChangeAppsState.fire();
        }
        this._onDidChangeAiState.fire();
    }

    setIndexingPending() {
        if (this.serverInitialized) {
            return;
        }
        if (!this.loadingMessage || this.loadingMessage === 'Starting Frappe language server...') {
            this.loadingMessage = 'Loading Frappe apps...';
        }
        if (this.statusBarItem) {
            this.statusBarItem.text = '$(sync~spin) Frappe: Indexing apps...';
            this.statusBarItem.tooltip = 'Indexing Frappe DocTypes and Reports';
        }
        this._ensureProgress();
        this._fireTreeDataChanged();
    }

    setError(message: string) {
        this.serverInitialized = false;
        this._sourceIndexPending = false;
        this._cachedApps = undefined;
        this._pendingAppsPromise = undefined;
        this.mcpReadyUrl = undefined;
        this.lastErrorMessage = message;
        this._endProgress();
        if (this.statusBarItem) {
            this.statusBarItem.text = '$(warning) Frappe: Setup needed';
            this.statusBarItem.tooltip = message;
            this.statusBarItem.command = 'frappe_apps.focus';
        }
        this._fireTreeDataChanged();
    }

    attachClient(
        client: FrappeLanguageClient | undefined,
        registerDisposable?: (disposable: vscode.Disposable) => void,
        onParserInitialized?: () => void,
    ) {
        this.client = client;
        this._sourceIndexPending = false;
        this._cachedApps = undefined;
        this._pendingAppsPromise = undefined;
        if (!client) {
            this.serverInitialized = false;
            this.benchInfo = undefined;
            this.mcpReadyUrl = undefined;
            this.lastErrorMessage = undefined;
            this._endProgress();
            this._fireTreeDataChanged();
            return;
        }
        const progressDisposable = client.onNotification('frappe/parser_progress', (params: IParserStatusPayload) =>
            this.handleProgress(params),
        );
        const metadataDisposable = client.onNotification('frappe/metadata_ready', (params: IParserStatusPayload) => {
            this.handleMetadataReady(params);
        });
        const initDisposable = client.onNotification('frappe/parser_initialized', (params: IParserStatusPayload) => {
            this.handleInitializer(params);
            onParserInitialized?.();
        });
        registerDisposable?.(progressDisposable);
        registerDisposable?.(metadataDisposable);
        registerDisposable?.(initDisposable);
    }

    handleBenchDetected(params?: IBenchInfoPayload) {
        this.benchInfo = params;
        this._updateReadyStatusBar();
        this._fireTreeDataChanged(true);
    }

    handleMcpReady(params?: { url?: string }) {
        this.mcpReadyUrl = params?.url;
        this._updateReadyStatusBar();
        this._fireTreeDataChanged(true);
    }

    handleProgress(params?: IParserStatusPayload) {
        if (this.serverInitialized && !this._sourceIndexPending) {
            return;
        }
        const message = params?.message || 'Loading Frappe apps...';
        this.loadingMessage = message;
        if (this.statusBarItem) {
            this.statusBarItem.text = '$(sync~spin) Frappe: Indexing...';
            this.statusBarItem.tooltip = message;
        }
        this._ensureProgress();
        this._fireTreeDataChanged(this._sourceIndexPending);
    }

    handleMetadataReady(params: IParserStatusPayload): void {
        this.serverInitialized = true;
        this._sourceIndexPending = true;
        this.lastErrorMessage = undefined;
        this._lastAppCount = params.appCount ?? 0;
        this._lastDocTypeCount = params.docTypeCount ?? 0;
        this.loadingMessage ??= 'Indexing Python and JavaScript files...';
        this._updateReadyStatusBar();
        this._fireTreeDataChanged();
    }

    handleInitializer(params?: IParserStatusPayload) {
        traceLog(`Received frappe/parser_initialized notification: ${JSON.stringify(params ?? {})}`);
        this._cachedApps = undefined;
        this._pendingAppsPromise = undefined;
        this._sourceIndexPending = false;
        this._endProgress();
        if (params?.error) {
            this.serverInitialized = false;
            this.lastErrorMessage = 'Failed to load Frappe apps. Check Output for details.';
            if (this.statusBarItem) {
                this.statusBarItem.text = '$(error) Frappe: Error';
                this.statusBarItem.tooltip = 'Failed to load Frappe apps. Open Output panel for details.';
                this.statusBarItem.command = 'frappe_apps.focus';
            }
        } else {
            this.serverInitialized = true;
            this.lastErrorMessage = undefined;
            this.loadingMessage = undefined;
            this._lastAppCount = params?.appCount ?? 0;
            this._lastDocTypeCount = params?.docTypeCount ?? 0;
            this._updateReadyStatusBar();
        }
        this._fireTreeDataChanged();
    }

    private _updateReadyStatusBar() {
        if (!this.statusBarItem || !this.serverInitialized) {
            return;
        }
        if (this._sourceIndexPending) {
            this.statusBarItem.text = '$(sync~spin) Frappe: Indexing source...';
            this.statusBarItem.tooltip = this.loadingMessage;
            this.statusBarItem.command = 'frappe_explorer.focus';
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
        await this.client.sendNotification('frappe/refresh', {});
        return true;
    }

    async getPaginatedData<T = Record<string, unknown>>(params: {
        dataType: 'app-summary' | 'children' | 'search';
        parent?: string;
        filter?: string;
        cursor?: string;
    }): Promise<{ items: T[]; nextCursor?: string | null; generation?: number; coverage?: string } | undefined> {
        if (!this.client || !this.client.isRunning() || !this.serverInitialized) {
            return undefined;
        }
        try {
            return await this.client.sendRequest('frappe/get_data', params);
        } catch (ex) {
            traceLog(`Failed paginated frappe/get_data(${params.dataType}): ${ex}`);
            return undefined;
        }
    }

    async getDataFromServer(): Promise<FrappeApp[]> {
        if (!this.client || !this.serverInitialized) {
            return [];
        }
        if (this._cachedApps) {
            return this._cachedApps;
        }
        if (this._pendingAppsPromise) {
            return this._pendingAppsPromise;
        }
        traceLog('Requesting Frappe apps from language server (frappe/get_data)...');
        const activeClient = this.client;
        let reqPromise: Promise<FrappeApp[]> | undefined;
        reqPromise = (async () => {
            try {
                const data = await activeClient.sendRequest<FrappeApp[]>('frappe/get_data', { dataType: 'app' });
                const apps = data ?? [];
                if (this.client === activeClient && this._pendingAppsPromise === reqPromise) {
                    this._cachedApps = apps;
                }
                traceLog(`Loaded ${apps.length} Frappe app(s) for view.`);
                return apps;
            } catch (ex) {
                traceLog(`Failed to load Frappe apps: ${ex}`);
                return [];
            } finally {
                if (this._pendingAppsPromise === reqPromise) {
                    this._pendingAppsPromise = undefined;
                }
            }
        })();
        this._pendingAppsPromise = reqPromise;
        return reqPromise;
    }

    async getMcpStatus(): Promise<IMcpStatusSummary | undefined> {
        if (!this.client || !this.client.isRunning()) {
            return undefined;
        }
        try {
            const status = await this.client.sendRequest<IMcpStatusSummary>('frappe/get_mcp_status', {});
            if (status?.running && status.url && !this.mcpReadyUrl) {
                this.mcpReadyUrl = status.url;
                this._updateReadyStatusBar();
            }
            return status;
        } catch {
            return undefined;
        }
    }

    dispose(): void {
        this._endProgress();
        this._onDidChangeAppsState.dispose();
        this._onDidChangeAiState.dispose();
    }

    async getHooksSummary(): Promise<IHooksSummary | undefined> {
        if (!this.client || !this.client.isRunning()) {
            return undefined;
        }
        try {
            return await this.client.sendRequest<IHooksSummary>('frappe/get_hooks_summary', {});
        } catch {
            return undefined;
        }
    }

    async getDocTypeGraph(doctype: string): Promise<IDocTypeGraphData | undefined> {
        if (!this.client || !this.client.isRunning()) {
            return undefined;
        }
        try {
            return await this.client.sendRequest<IDocTypeGraphData>('frappe/doctypeGraph', { doctype });
        } catch {
            return undefined;
        }
    }

    async getAvailableSites(): Promise<{ defaultSite?: string | null; sites: string[] } | undefined> {
        if (!this.client || !this.client.isRunning()) {
            return undefined;
        }
        try {
            return await this.client.sendRequest<{ defaultSite?: string | null; sites: string[] }>(
                'frappe/availableSites',
                {},
            );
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

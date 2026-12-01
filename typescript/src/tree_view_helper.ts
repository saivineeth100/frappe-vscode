import * as vscode from 'vscode';
import { ClientSetupContext, traceLog } from './common';
import { FrappeApp } from './models/FrappeApp';
import type { CustomTreeItem } from './views/apps_provider';

export type FrappeLanguageClient = ClientSetupContext['client'];

interface IParserStatusPayload {
    message?: string;
    appCount?: number;
    docTypeCount?: number;
    error?: boolean;
}

export class TreeViewHelper {
    serverIntialized: boolean = false;
    client?: FrappeLanguageClient;
    treeView?: vscode.TreeView<CustomTreeItem>;
    statusBarItem?: vscode.StatusBarItem;
    onDidChangeAppTreeData?: vscode.EventEmitter<void | CustomTreeItem | CustomTreeItem[] | null | undefined>;
    private _resolveProgress?: () => void;
    private _cachedApps?: FrappeApp[];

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
        registerDisposable?.(progressDisposable);
        registerDisposable?.(initDisposable);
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
            const appCount = params?.appCount ?? 0;
            const docTypeCount = params?.docTypeCount ?? 0;
            if (this.treeView) {
                this.treeView.message = appCount === 0 ? 'No Frappe apps found in bench.' : undefined;
            }
            if (this.statusBarItem) {
                this.statusBarItem.text = `$(database) Frappe: ${appCount} app${appCount === 1 ? '' : 's'} · ${docTypeCount} DocTypes`;
                this.statusBarItem.tooltip = 'Click to find a Frappe DocType';
                this.statusBarItem.command = 'frappe-vscode.findDocType';
            }
        }
        this.onDidChangeAppTreeData?.fire(undefined);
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

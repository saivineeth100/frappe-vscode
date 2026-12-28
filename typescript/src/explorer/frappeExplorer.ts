import * as vscode from 'vscode';
import { TreeViewHelper } from '../tree_view_helper';
import {
    computeExplorerViewChrome,
    ExplorerBrowseCategory,
    ExplorerSearchCategory,
    ExplorerTotals,
    ExplorerTreeNode,
    loadAllPaginatedItems,
    mapPaginatedItemsToTreeNodes,
} from './frappeExplorerCore';

/**
 * Native VS Code TreeView provider for Frappe App Explorer (F015, `frappe_explorer`).
 * Lazily loads apps -> modules/hooks -> DocTypes/reports/hook entries -> fields & related files
 * via paginated `frappe/get_data` (`app-summary`, `children`, `search` backed by SQLite FTS5).
 */
export class FrappeExplorerProvider implements vscode.TreeDataProvider<ExplorerTreeNode>, vscode.Disposable {
    private readonly _onDidChangeTreeData = new vscode.EventEmitter<ExplorerTreeNode | undefined | void>();
    readonly onDidChangeTreeData = this._onDidChangeTreeData.event;

    private _browseCategory: ExplorerBrowseCategory = 'all';
    private _searchQuery = '';
    private _searchCategory: ExplorerSearchCategory = 'all';
    private _extraSearchPages = 0;
    private _lastSearchCount = 0;
    private _lastSearchHasMore = false;
    private _totals: Required<ExplorerTotals> = { apps: 0, doctypes: 0, reports: 0, hooks: 0 };
    private _visibleAppCount = 0;
    private _treeView?: vscode.TreeView<ExplorerTreeNode>;
    private readonly _appsStateSub: vscode.Disposable;
    private readonly _statusSub: vscode.Disposable;

    constructor(private readonly treeViewHelper: TreeViewHelper) {
        this._appsStateSub = this.treeViewHelper.onDidChangeAppsState(() => {
            this._syncChrome();
            this._onDidChangeTreeData.fire();
        });
        this._statusSub = this.treeViewHelper.onDidChangeExplorerStatus(() => {
            this._syncChrome();
        });
    }

    public attachTreeView(view: vscode.TreeView<ExplorerTreeNode>): void {
        this._treeView = view;
        this._syncFilterContext();
        this._syncChrome();
    }

    public get browseCategory(): ExplorerBrowseCategory {
        return this._browseCategory;
    }

    public get searchQuery(): string {
        return this._searchQuery;
    }

    public get searchCategory(): ExplorerSearchCategory {
        return this._searchCategory;
    }

    public setBrowseCategory(category: ExplorerBrowseCategory): void {
        this._browseCategory = category;
        this._searchQuery = '';
        this._searchCategory = 'all';
        this._extraSearchPages = 0;
        this._lastSearchCount = 0;
        this._lastSearchHasMore = false;
        this._syncFilterContext();
        this._syncChrome();
        this._onDidChangeTreeData.fire();
    }

    public setSearchFilter(query: string, category: ExplorerSearchCategory = this._searchCategory): void {
        this._searchQuery = query.trim();
        this._searchCategory = category;
        this._extraSearchPages = 0;
        this._lastSearchCount = 0;
        this._lastSearchHasMore = false;
        this._syncFilterContext();
        this._syncChrome();
        this._onDidChangeTreeData.fire();
    }

    public clearFilters(): void {
        this._browseCategory = 'all';
        this._searchQuery = '';
        this._searchCategory = 'all';
        this._extraSearchPages = 0;
        this._lastSearchCount = 0;
        this._lastSearchHasMore = false;
        this._syncFilterContext();
        this._syncChrome();
        this._onDidChangeTreeData.fire();
    }

    public loadMoreSearchResults(): void {
        this._extraSearchPages += 4;
        this._onDidChangeTreeData.fire();
    }

    public async refresh(): Promise<void> {
        this._syncChrome();
        this._onDidChangeTreeData.fire();
    }

    private _syncFilterContext(): void {
        const isFiltered = this._searchQuery.length > 0 || this._browseCategory !== 'all';
        void vscode.commands.executeCommand('setContext', 'frappe-vscode.explorerFiltered', isFiltered);
    }

    private _syncChrome(): void {
        if (!this._treeView) {
            return;
        }
        const chrome = computeExplorerViewChrome({
            serverInitialized: this.treeViewHelper.serverInitialized,
            sourceIndexPending: this.treeViewHelper.isSourceIndexing,
            loadingMessage: this.treeViewHelper.loadingMessage,
            errorMessage: this.treeViewHelper.lastErrorMessage,
            browseCategory: this._browseCategory,
            searchQuery: this._searchQuery,
            searchCategory: this._searchCategory,
            searchResultCount: this._lastSearchCount,
            searchHasMore: this._lastSearchHasMore,
            appCount: this._totals.apps || this.treeViewHelper.lastAppCount,
            visibleAppCount: this._visibleAppCount,
            totalDocTypes: this._totals.doctypes || this.treeViewHelper.lastDocTypeCount,
            totalReports: this._totals.reports,
            totalHooks: this._totals.hooks,
        });
        this._treeView.description = chrome.description;
        this._treeView.message = chrome.message;
    }

    public getTreeItem(element: ExplorerTreeNode): vscode.TreeItem {
        const collapsible = element.hasChildren
            ? vscode.TreeItemCollapsibleState.Collapsed
            : vscode.TreeItemCollapsibleState.None;
        const item = new vscode.TreeItem(element.label, collapsible);
        item.id = element.id;
        item.description = element.description;
        if (element.tooltip) {
            item.tooltip = element.tooltip;
        }
        item.contextValue =
            element.kind === 'hook_entry' && element.hookName === 'scheduler_events' && element.targetCallable
                ? 'scheduler_job'
                : element.kind;

        if (element.kind === 'app') {
            item.iconPath = new vscode.ThemeIcon('package');
        } else if (element.kind === 'module') {
            item.iconPath = new vscode.ThemeIcon('folder');
        } else if (element.kind === 'hooks_group') {
            item.iconPath = new vscode.ThemeIcon('plug');
        } else if (element.kind === 'doctype') {
            item.iconPath = new vscode.ThemeIcon(
                element.istable ? 'table' : element.issingle ? 'settings-gear' : 'symbol-struct',
            );
            item.command = {
                command: 'frappe-vscode.openDocTypeInspector',
                title: 'Open DocType Inspector',
                arguments: [element.doctypeName],
            };
        } else if (element.kind === 'report') {
            item.iconPath = new vscode.ThemeIcon('graph-line');
            item.command = {
                command: 'frappe-vscode.openReportDetail',
                title: 'Inspect Report Source',
                arguments: [element.jsonPath ?? element.dirPath],
            };
        } else if (element.kind === 'file') {
            item.iconPath = new vscode.ThemeIcon('file-code');
            if (element.filePath) {
                item.command = {
                    command: 'frappe-vscode.openFileAtLine',
                    title: 'Open File',
                    arguments: [element.filePath, element.line ?? 1],
                };
            }
        } else if (element.kind === 'hook_entry') {
            item.iconPath = new vscode.ThemeIcon(
                element.detailKind === 'opaque' || element.detailKind === 'invalid_cron'
                    ? 'warning'
                    : element.detailKind === 'call_site'
                      ? 'references'
                      : 'symbol-event',
            );
            if (element.filePath) {
                item.command = {
                    command: 'frappe-vscode.openFileAtLine',
                    title: 'Open Hook Location',
                    arguments: [element.filePath, element.line ?? 1],
                };
            }
        } else if (element.kind === 'scheduler_group') {
            item.iconPath = new vscode.ThemeIcon(
                element.parentKey?.startsWith('scheduler_all:')
                    ? 'calendar'
                    : element.detailKind === 'invalid_cron'
                      ? 'warning'
                      : 'watch',
            );
        } else if (element.kind === 'commands_group') {
            item.iconPath = new vscode.ThemeIcon('terminal');
        } else if (element.kind === 'command') {
            item.iconPath = new vscode.ThemeIcon('terminal-cmd');
            const isLocalFile =
                Boolean(element.filePath) &&
                (element.filePath!.startsWith('/') || /^[A-Za-z]:[\\/]/.test(element.filePath!));
            if (isLocalFile && element.filePath) {
                item.command = {
                    command: 'frappe-vscode.openFileAtLine',
                    title: 'Open Command Definition',
                    arguments: [element.filePath, element.line ?? 1],
                };
            } else if (element.commandId) {
                item.command = {
                    command: 'frappe-vscode.showCommandDetail',
                    title: 'View Command Details',
                    arguments: [element.commandId],
                };
            }
        } else if (element.kind === 'symbol' || element.kind === 'endpoint' || element.kind === 'hook') {
            item.iconPath = new vscode.ThemeIcon(
                element.kind === 'endpoint' ? 'globe' : element.kind === 'hook' ? 'plug' : 'symbol-method',
            );
            if (element.filePath) {
                item.command = {
                    command: 'frappe-vscode.openFileAtLine',
                    title: 'Open Symbol',
                    arguments: [element.filePath, element.line ?? 1],
                };
            }
        } else if (element.kind === 'more') {
            item.iconPath = new vscode.ThemeIcon('ellipsis');
            item.command = {
                command: 'frappe-vscode.explorerLoadMore',
                title: 'Load More Results',
            };
        } else {
            const ft = element.fieldtype ?? '';
            const iconId = element.isRuntime
                ? 'symbol-property'
                : ft === 'Link' || ft === 'Dynamic Link'
                  ? 'link'
                  : ft === 'Table' || ft === 'Table MultiSelect'
                    ? 'table'
                    : element.isCustom
                      ? 'symbol-property'
                      : 'symbol-field';
            item.iconPath = new vscode.ThemeIcon(iconId);
            if (element.isRuntime) {
                item.tooltip = 'Runtime-only controller attribute (not a database column)';
            }
            if (element.filePath) {
                item.command = {
                    command: 'frappe-vscode.openFileAtLine',
                    title: element.isRuntime ? 'Open Runtime Field Definition' : 'Open Field Definition',
                    arguments: [element.filePath, element.line ?? 1],
                };
            }
        }
        return item;
    }

    public async getChildren(element?: ExplorerTreeNode): Promise<ExplorerTreeNode[]> {
        if (!element && (!this.treeViewHelper.serverInitialized || this.treeViewHelper.lastErrorMessage)) {
            this._syncChrome();
            return [];
        }

        if (!element && this._searchQuery) {
            const pageLimit = 4 + this._extraSearchPages;
            const out: Record<string, unknown>[] = [];
            let cursor: string | undefined;
            let hasMore = false;
            for (let p = 0; p < pageLimit; p += 1) {
                const res = await this.treeViewHelper.getPaginatedData({
                    dataType: 'search',
                    filter: this._searchQuery,
                    ...(this._searchCategory !== 'all' ? { category: this._searchCategory } : {}),
                    ...(cursor ? { cursor } : {}),
                });
                if (!res || !Array.isArray(res.items)) {
                    break;
                }
                out.push(...res.items);
                if (!res.nextCursor) {
                    hasMore = false;
                    break;
                }
                cursor = res.nextCursor;
                hasMore = true;
            }
            const nodes = mapPaginatedItemsToTreeNodes(out, {
                browseCategory: this._browseCategory,
                isSearch: true,
            });
            this._lastSearchCount = nodes.length;
            this._lastSearchHasMore = hasMore;
            this._syncChrome();
            if (hasMore && cursor) {
                nodes.push({
                    id: `more:search:${cursor}`,
                    kind: 'more',
                    label: 'Load more results…',
                    description: `${nodes.length} shown`,
                    appName: '',
                    hasChildren: false,
                    nextCursor: cursor,
                });
            }
            return nodes;
        }

        if (!element) {
            let capturedTotals: ExplorerTotals | undefined;
            const apps = await loadAllPaginatedItems(
                async (req) => {
                    const res = await this.treeViewHelper.getPaginatedData(req);
                    if (res?.totals && !capturedTotals) {
                        capturedTotals = res.totals;
                    }
                    return res;
                },
                {
                    dataType: 'app-summary',
                    ...(this._browseCategory !== 'all' ? { category: this._browseCategory } : {}),
                },
            );
            this._visibleAppCount = apps.length;
            if (capturedTotals) {
                this._totals = {
                    apps: Number(capturedTotals.apps ?? apps.length),
                    doctypes: Number(capturedTotals.doctypes ?? 0),
                    reports: Number(capturedTotals.reports ?? 0),
                    hooks: Number(capturedTotals.hooks ?? 0),
                };
            } else {
                this._totals = {
                    apps: apps.length,
                    doctypes: apps.reduce((acc, a) => acc + Number(a.doctypeCount ?? 0), 0),
                    reports: apps.reduce((acc, a) => acc + Number(a.reportCount ?? 0), 0),
                    hooks: apps.reduce((acc, a) => acc + Number(a.hookCount ?? 0), 0),
                };
            }
            this._syncChrome();
            return mapPaginatedItemsToTreeNodes(apps, { browseCategory: this._browseCategory });
        }

        if (element.kind === 'app') {
            const children = await loadAllPaginatedItems((req) => this.treeViewHelper.getPaginatedData(req), {
                dataType: 'children',
                parent: `app:${element.appName}`,
                ...(this._browseCategory !== 'all' ? { category: this._browseCategory } : {}),
            });
            return mapPaginatedItemsToTreeNodes(children, { browseCategory: this._browseCategory });
        }

        if (element.kind === 'hooks_group') {
            const hooks = await loadAllPaginatedItems((req) => this.treeViewHelper.getPaginatedData(req), {
                dataType: 'children',
                parent: `hooks:${element.appName}`,
            });
            return mapPaginatedItemsToTreeNodes(hooks, { browseCategory: this._browseCategory });
        }

        if (element.kind === 'commands_group') {
            const cmds = await loadAllPaginatedItems((req) => this.treeViewHelper.getPaginatedData(req), {
                dataType: 'children',
                parent: `commands:${element.appName}`,
            });
            return mapPaginatedItemsToTreeNodes(cmds, { browseCategory: this._browseCategory });
        }

        if (element.kind === 'scheduler_group' && element.parentKey) {
            const jobs = await loadAllPaginatedItems((req) => this.treeViewHelper.getPaginatedData(req), {
                dataType: 'children',
                parent: element.parentKey,
            });
            return mapPaginatedItemsToTreeNodes(jobs, { browseCategory: this._browseCategory });
        }

        if (element.kind === 'hook' && element.hasChildren) {
            const hookEntries = await loadAllPaginatedItems((req) => this.treeViewHelper.getPaginatedData(req), {
                dataType: 'children',
                parent: `hook:${element.appName}/${element.hookName ?? element.label}`,
            });
            return mapPaginatedItemsToTreeNodes(hookEntries, { browseCategory: this._browseCategory });
        }

        if (element.kind === 'module' && element.moduleName) {
            const entries = await loadAllPaginatedItems((req) => this.treeViewHelper.getPaginatedData(req), {
                dataType: 'children',
                parent: `module:${element.appName}/${element.moduleName}`,
                ...(this._browseCategory !== 'all' ? { category: this._browseCategory } : {}),
            });
            return mapPaginatedItemsToTreeNodes(entries, { browseCategory: this._browseCategory });
        }

        if (element.kind === 'doctype' && element.doctypeName) {
            const fields = await loadAllPaginatedItems((req) => this.treeViewHelper.getPaginatedData(req), {
                dataType: 'children',
                parent: `doctype:${element.doctypeName}`,
            });
            return mapPaginatedItemsToTreeNodes(fields, { browseCategory: this._browseCategory });
        }

        return [];
    }

    public dispose(): void {
        this._appsStateSub.dispose();
        this._statusSub.dispose();
        this._onDidChangeTreeData.dispose();
    }
}

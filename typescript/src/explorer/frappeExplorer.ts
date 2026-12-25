import * as vscode from 'vscode';
import { TreeViewHelper } from '../tree_view_helper';
import {
    ExplorerSearchCategory,
    ExplorerTreeNode,
    loadAllPaginatedItems,
    mapPaginatedItemsToTreeNodes,
} from './frappeExplorerCore';

/**
 * Native VS Code TreeView provider for Frappe App Explorer (F015, `frappe_explorer`).
 * Lazily loads apps -> modules -> DocTypes/reports -> fields & related files via paginated
 * `frappe/get_data` (`app-summary`, `children`, `search` backed by SQLite FTS5).
 */
export class FrappeExplorerProvider implements vscode.TreeDataProvider<ExplorerTreeNode>, vscode.Disposable {
    private readonly _onDidChangeTreeData = new vscode.EventEmitter<ExplorerTreeNode | undefined | void>();
    readonly onDidChangeTreeData = this._onDidChangeTreeData.event;

    private _searchQuery = '';
    private _searchCategory: ExplorerSearchCategory = 'all';
    private _extraSearchPages = 0;
    private readonly _appsStateSub: vscode.Disposable;

    constructor(private readonly treeViewHelper: TreeViewHelper) {
        this._appsStateSub = this.treeViewHelper.onDidChangeAppsState(() => {
            this._onDidChangeTreeData.fire();
        });
    }

    public get searchQuery(): string {
        return this._searchQuery;
    }

    public get searchCategory(): ExplorerSearchCategory {
        return this._searchCategory;
    }

    public setSearchFilter(query: string, category: ExplorerSearchCategory = this._searchCategory): void {
        this._searchQuery = query.trim();
        this._searchCategory = category;
        this._extraSearchPages = 0;
        this._onDidChangeTreeData.fire();
    }

    public loadMoreSearchResults(): void {
        this._extraSearchPages += 4;
        this._onDidChangeTreeData.fire();
    }

    public async refresh(): Promise<void> {
        this._onDidChangeTreeData.fire();
    }

    public getTreeItem(element: ExplorerTreeNode): vscode.TreeItem {
        const collapsible = element.hasChildren
            ? vscode.TreeItemCollapsibleState.Collapsed
            : vscode.TreeItemCollapsibleState.None;
        const item = new vscode.TreeItem(element.label, collapsible);
        item.id = element.id;
        item.description = element.description;
        item.contextValue = element.kind;

        if (element.kind === 'app') {
            item.iconPath = new vscode.ThemeIcon('package');
        } else if (element.kind === 'module') {
            item.iconPath = new vscode.ThemeIcon('folder');
        } else if (element.kind === 'doctype') {
            item.iconPath = new vscode.ThemeIcon('symbol-struct');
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
            item.iconPath = new vscode.ThemeIcon('symbol-field');
            if (element.filePath) {
                item.command = {
                    command: 'frappe-vscode.openFileAtLine',
                    title: 'Open Field Definition',
                    arguments: [element.filePath, element.line ?? 1],
                };
            }
        }
        return item;
    }

    public async getChildren(element?: ExplorerTreeNode): Promise<ExplorerTreeNode[]> {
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
            const nodes = mapPaginatedItemsToTreeNodes(out);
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
            const apps = await loadAllPaginatedItems((req) => this.treeViewHelper.getPaginatedData(req), {
                dataType: 'app-summary',
            });
            return mapPaginatedItemsToTreeNodes(apps);
        }

        if (element.kind === 'app') {
            const mods = await loadAllPaginatedItems((req) => this.treeViewHelper.getPaginatedData(req), {
                dataType: 'children',
                parent: `app:${element.appName}`,
            });
            return mapPaginatedItemsToTreeNodes(mods);
        }

        if (element.kind === 'module' && element.moduleName) {
            const entries = await loadAllPaginatedItems((req) => this.treeViewHelper.getPaginatedData(req), {
                dataType: 'children',
                parent: `module:${element.appName}/${element.moduleName}`,
            });
            return mapPaginatedItemsToTreeNodes(entries);
        }

        if (element.kind === 'doctype' && element.doctypeName) {
            const fields = await loadAllPaginatedItems((req) => this.treeViewHelper.getPaginatedData(req), {
                dataType: 'children',
                parent: `doctype:${element.doctypeName}`,
            });
            return mapPaginatedItemsToTreeNodes(fields);
        }

        return [];
    }

    public dispose(): void {
        this._appsStateSub.dispose();
        this._onDidChangeTreeData.dispose();
    }
}

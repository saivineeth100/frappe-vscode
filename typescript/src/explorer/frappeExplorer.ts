import * as vscode from 'vscode';
import { TreeViewHelper } from '../tree_view_helper';
import {
    buildExplorerChildren,
    ExplorerAppNode,
    ExplorerTreeNode,
    filterExplorerApps,
} from './frappeExplorerCore';

/**
 * Native VS Code TreeView provider for Frappe App Explorer (F015, `frappe_explorer`).
 * Lazily loads apps -> modules -> DocTypes/reports -> fields without retaining a webview tree.
 */
export class FrappeExplorerProvider implements vscode.TreeDataProvider<ExplorerTreeNode> {
    private readonly _onDidChangeTreeData = new vscode.EventEmitter<ExplorerTreeNode | undefined | void>();
    readonly onDidChangeTreeData = this._onDidChangeTreeData.event;

    private _cachedApps: ExplorerAppNode[] = [];
    private _searchQuery = '';

    constructor(private readonly treeViewHelper: TreeViewHelper) {}

    public setSearchFilter(query: string): void {
        this._searchQuery = query.trim();
        this._onDidChangeTreeData.fire();
    }

    public async refresh(): Promise<void> {
        const data = await this.treeViewHelper.getDataFromServer();
        this._cachedApps = (data as unknown as ExplorerAppNode[]) ?? [];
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
                command: 'frappe-vscode.openDocTypeController',
                title: 'Open Report Source',
                arguments: [element.dirPath],
            };
        } else {
            item.iconPath = new vscode.ThemeIcon('symbol-field');
        }
        return item;
    }

    public async getChildren(element?: ExplorerTreeNode): Promise<ExplorerTreeNode[]> {
        if (this._cachedApps.length === 0) {
            const data = await this.treeViewHelper.getDataFromServer();
            this._cachedApps = (data as unknown as ExplorerAppNode[]) ?? [];
        }
        if (!element && this._searchQuery) {
            return filterExplorerApps(this._cachedApps, this._searchQuery);
        }
        return buildExplorerChildren(this._cachedApps, element);
    }
}

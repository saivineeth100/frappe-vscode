import * as vscode from 'vscode';
import { IHooksSummary, TreeViewHelper } from '../tree_view_helper';
import { FrappeApp, FrappeModule, FrappeDocType, FrappeDocTypeField, FrappeReport } from '../models/FrappeApp';

function getFieldIcon(fieldType: string): vscode.ThemeIcon {
    switch (fieldType) {
        case 'Link':
        case 'Dynamic Link':
            return new vscode.ThemeIcon('link');
        case 'Table':
        case 'Table MultiSelect':
            return new vscode.ThemeIcon('list-tree');
        case 'Int':
        case 'Float':
        case 'Currency':
        case 'Percent':
            return new vscode.ThemeIcon('symbol-numeric');
        case 'Check':
            return new vscode.ThemeIcon('symbol-boolean');
        case 'Date':
        case 'Datetime':
        case 'Time':
        case 'Duration':
            return new vscode.ThemeIcon('calendar');
        case 'Select':
            return new vscode.ThemeIcon('symbol-enum');
        case 'Attach':
        case 'Attach Image':
            return new vscode.ThemeIcon('file-media');
        case 'Code':
        case 'JSON':
        case 'HTML':
        case 'Markdown Editor':
            return new vscode.ThemeIcon('code');
        default:
            return new vscode.ThemeIcon('symbol-field');
    }
}

export class CustomTreeItem extends vscode.TreeItem {
    constructor(
        public readonly label: string,
        public readonly collapsibleState: vscode.TreeItemCollapsibleState,
    ) {
        super(label, collapsibleState);
        this.tooltip = `${this.label}`;
    }

    getCopyName(): string {
        return this.label;
    }
}

export class FrappeAppTree extends CustomTreeItem {
    constructor(
        public readonly label: string,
        public readonly app: FrappeApp,
        private version?: string,
        public readonly collapsibleState: vscode.TreeItemCollapsibleState = vscode.TreeItemCollapsibleState.Collapsed,
    ) {
        super(label, collapsibleState);
        this.contextValue = 'app';
        this.iconPath = new vscode.ThemeIcon('package');
        this.description = this.version;
        const moduleCount = Object.keys(app.Modules ?? {}).length;
        const md = new vscode.MarkdownString();
        md.appendMarkdown(`**${this.label}**${this.version ? ` \`v${this.version}\`` : ''}\n\n`);
        md.appendMarkdown(`- Modules: **${moduleCount}**\n`);
        md.appendMarkdown(`- Path: \`${app.Path}\``);
        this.tooltip = md;
    }
}

export class FrappeAppModuleTree extends CustomTreeItem {
    constructor(
        public readonly label: string,
        public readonly module: FrappeModule,
        public readonly collapsibleState: vscode.TreeItemCollapsibleState = vscode.TreeItemCollapsibleState.Collapsed,
    ) {
        super(label, collapsibleState);
        this.contextValue = 'module';
        this.iconPath = new vscode.ThemeIcon('symbol-namespace');
        const docCount = Object.keys(module.DocTypes ?? {}).length;
        const repCount = Object.keys(module.Reports ?? {}).length;
        const parts: string[] = [];
        if (docCount > 0) {
            parts.push(`${docCount} DocType${docCount === 1 ? '' : 's'}`);
        }
        if (repCount > 0) {
            parts.push(`${repCount} Report${repCount === 1 ? '' : 's'}`);
        }
        this.description = parts.join(' · ');
        const md = new vscode.MarkdownString();
        md.appendMarkdown(`**${this.label}** *(${module.AppName})*\n\n`);
        md.appendMarkdown(`- DocTypes: **${docCount}**\n`);
        md.appendMarkdown(`- Reports: **${repCount}**`);
        this.tooltip = md;
    }
}

class FolderTreeItem extends CustomTreeItem {
    constructor(
        public readonly label: string,
        public readonly module: FrappeModule,
        count: number,
        iconId: string,
        public readonly collapsibleState: vscode.TreeItemCollapsibleState = vscode.TreeItemCollapsibleState.Collapsed,
    ) {
        super(label, collapsibleState);
        this.contextValue = 'folder';
        this.iconPath = new vscode.ThemeIcon(iconId);
        this.description = `${count}`;
    }
}

export class FrappeReportTree extends CustomTreeItem {
    constructor(
        public readonly label: string,
        public readonly frappeReport: FrappeReport,
        public readonly collapsibleState: vscode.TreeItemCollapsibleState = vscode.TreeItemCollapsibleState.None,
    ) {
        super(label, collapsibleState);
        this.contextValue = 'report';
        this.iconPath = new vscode.ThemeIcon('graph-line');
        this.description = frappeReport.ReportType;
        const md = new vscode.MarkdownString();
        md.appendMarkdown(`**${this.label}**\n\n`);
        if (frappeReport.ReportType) {
            md.appendMarkdown(`- Type: ${frappeReport.ReportType}\n`);
        }
        md.appendMarkdown(`- Module: ${frappeReport.ModuleName}\n`);
        if (frappeReport.Path) {
            md.appendMarkdown(`- Path: \`${frappeReport.Path}\``);
        }
        this.tooltip = md;
        this.command = {
            command: 'frappe-vscode.openDocTypeController',
            title: 'Open Report',
            arguments: [this],
        };
    }
}

export class FrappeDocTypeTree extends CustomTreeItem {
    constructor(
        public readonly label: string,
        public readonly docType: FrappeDocType,
        public readonly collapsibleState: vscode.TreeItemCollapsibleState = vscode.TreeItemCollapsibleState.Collapsed,
    ) {
        super(label, collapsibleState);
        this.contextValue = 'doctype';
        this.iconPath = new vscode.ThemeIcon('symbol-struct');
        const fieldCount = Object.keys(docType.Fields ?? {}).length;
        this.description = `${fieldCount} field${fieldCount === 1 ? '' : 's'}`;
        const md = new vscode.MarkdownString();
        md.appendMarkdown(`**${this.label}**\n\n`);
        if (docType.description) {
            md.appendMarkdown(`${docType.description}\n\n`);
        }
        md.appendMarkdown(`- Module: ${docType.ModuleName}\n`);
        md.appendMarkdown(`- Fields: **${fieldCount}**\n`);
        md.appendMarkdown(`- Path: \`${docType.Path}\``);
        this.tooltip = md;
        this.command = {
            command: 'frappe-vscode.openDocTypeController',
            title: 'Open DocType Controller',
            arguments: [this],
        };
    }
}

export class FrappeAppDocTypeFieldTree extends CustomTreeItem {
    constructor(
        public readonly docTypeField: FrappeDocTypeField,
        public readonly collapsibleState: vscode.TreeItemCollapsibleState = vscode.TreeItemCollapsibleState.None,
    ) {
        super(docTypeField.Name, collapsibleState);
        this.contextValue = 'field';
        this.iconPath = getFieldIcon(docTypeField.Type);
        const labelPrefix = docTypeField.Label ? `${docTypeField.Label} · ` : '';
        const reqSuffix = docTypeField.Required ? ' *' : '';
        this.description = `${labelPrefix}${docTypeField.Type}${reqSuffix}`;
        const md = new vscode.MarkdownString();
        md.appendMarkdown(`**\`${docTypeField.Name}\`**\n\n`);
        if (docTypeField.Label) {
            md.appendMarkdown(`- Label: ${docTypeField.Label}\n`);
        }
        md.appendMarkdown(`- Fieldtype: \`${docTypeField.Type}\`\n`);
        md.appendMarkdown(`- Required: **${docTypeField.Required ? 'Yes' : 'No'}**`);
        this.tooltip = md;
    }

    override getCopyName(): string {
        return this.docTypeField.Name;
    }
}

export class FrappeAiSectionTree extends CustomTreeItem {
    constructor(public readonly hooksSummary?: IHooksSummary) {
        super('AI & MCP', vscode.TreeItemCollapsibleState.Collapsed);
        this.contextValue = 'ai_section';
        this.iconPath = new vscode.ThemeIcon('sparkle');
        if (hooksSummary) {
            this.description = `${hooksSummary.docEventCount} hooks · ${hooksSummary.overrideCount} overrides`;
        }
    }
}

class AiInfoTreeItem extends CustomTreeItem {
    constructor(
        label: string,
        description: string,
        iconId: string,
        collapsibleState: vscode.TreeItemCollapsibleState = vscode.TreeItemCollapsibleState.None,
        command?: vscode.Command,
        public readonly hooksSummary?: IHooksSummary,
    ) {
        super(label, collapsibleState);
        this.contextValue = 'ai_info';
        this.description = description;
        this.iconPath = new vscode.ThemeIcon(iconId);
        this.command = command;
    }
}

export class FrappeTreeViewProvider implements vscode.TreeDataProvider<CustomTreeItem> {
    treeViewHelper: TreeViewHelper;

    constructor(treeViewHelper: TreeViewHelper) {
        this.treeViewHelper = treeViewHelper;
        this.treeViewHelper.onDidChangeAppTreeData = new vscode.EventEmitter<
            void | CustomTreeItem | CustomTreeItem[] | null | undefined
        >();
        this.onDidChangeTreeData = this.treeViewHelper.onDidChangeAppTreeData.event;
    }

    onDidChangeTreeData?: vscode.Event<void | CustomTreeItem | CustomTreeItem[] | null | undefined> | undefined;

    getTreeItem(element: CustomTreeItem): vscode.TreeItem | Thenable<vscode.TreeItem> {
        return element;
    }

    async getChildren(element?: CustomTreeItem | undefined): Promise<CustomTreeItem[] | undefined> {
        if (!this.treeViewHelper.serverIntialized) {
            return [];
        }
        if (element instanceof FrappeAppTree) {
            const modules: FrappeAppModuleTree[] = [];
            for (const moduleKey in element.app.Modules) {
                const module = element.app.Modules[moduleKey];
                modules.push(new FrappeAppModuleTree(moduleKey, module));
            }
            return modules;
        }
        if (element instanceof FrappeAppModuleTree) {
            const folders: FolderTreeItem[] = [];
            const docCount = Object.keys(element.module.DocTypes ?? {}).length;
            const repCount = Object.keys(element.module.Reports ?? {}).length;
            if (docCount > 0) {
                folders.push(new FolderTreeItem('DocTypes', element.module, docCount, 'database'));
            }
            if (repCount > 0) {
                folders.push(new FolderTreeItem('Reports', element.module, repCount, 'graph'));
            }
            return folders;
        }
        if (element instanceof FolderTreeItem) {
            if (element.label === 'DocTypes') {
                const docTypes: FrappeDocTypeTree[] = [];
                for (const docKey in element.module.DocTypes) {
                    const docType = element.module.DocTypes[docKey];
                    docTypes.push(new FrappeDocTypeTree(docKey, docType));
                }
                return docTypes;
            }
            if (element.label === 'Reports') {
                const reports: FrappeReportTree[] = [];
                for (const reportName in element.module.Reports) {
                    const report = element.module.Reports[reportName];
                    reports.push(new FrappeReportTree(reportName, report));
                }
                return reports;
            }
        }
        if (element instanceof FrappeAiSectionTree) {
            const items: CustomTreeItem[] = [];
            const benchInfo = this.treeViewHelper.benchInfo;
            const mcpStatus = await this.treeViewHelper.getMcpStatus();
            const hooksSummary = element.hooksSummary ?? (await this.treeViewHelper.getHooksSummary());

            items.push(
                new AiInfoTreeItem(
                    'Bench Mode',
                    `${benchInfo?.mode ?? 'bench'} · Python ${benchInfo?.pythonVersion ?? '?'}`,
                    'server-environment',
                ),
            );
            items.push(
                new AiInfoTreeItem(
                    'MCP Endpoint',
                    mcpStatus?.running
                        ? `127.0.0.1:${mcpStatus.port} (${mcpStatus.toolCount ?? 0} tools)`
                        : 'Disabled',
                    mcpStatus?.running ? 'plug' : 'circle-slash',
                ),
            );
            if (hooksSummary) {
                const opaqueLabel =
                    hooksSummary.opaqueCount > 0 ? ` · ${hooksSummary.opaqueCount} opaque` : '';
                items.push(
                    new AiInfoTreeItem(
                        'Hooks Summary',
                        `${hooksSummary.docEventCount} doc_events · ${hooksSummary.overrideCount} overrides${opaqueLabel}`,
                        hooksSummary.opaqueCount > 0 ? 'warning' : 'git-merge',
                        hooksSummary.opaqueCount > 0
                            ? vscode.TreeItemCollapsibleState.Collapsed
                            : vscode.TreeItemCollapsibleState.None,
                        undefined,
                        hooksSummary,
                    ),
                );
            }
            items.push(
                new AiInfoTreeItem('Export .mcp.json', 'Cursor / Claude Code / CLI', 'export', vscode.TreeItemCollapsibleState.None, {
                    command: 'frappe-vscode.copyMcpConfig',
                    title: 'Copy / Generate MCP Config',
                }),
                new AiInfoTreeItem('Sync AI Skills', '.agents / .github / .cursor', 'sync', vscode.TreeItemCollapsibleState.None, {
                    command: 'frappe-vscode.syncSkills',
                    title: 'Sync AI Agent Skills to Workspace',
                }),
                new AiInfoTreeItem('Reindex Bench Cache', 'Clear & rebuild SQLite cache', 'refresh', vscode.TreeItemCollapsibleState.None, {
                    command: 'frappe-vscode.reindexBench',
                    title: 'Reindex Bench Cache',
                }),
            );
            return items;
        }
        if (element instanceof AiInfoTreeItem && element.hooksSummary) {
            return element.hooksSummary.opaqueHooks.map(
                (o) =>
                    new AiInfoTreeItem(
                        `${o.app}: ${o.hook}`,
                        `line ${o.line} · ${o.raw}`,
                        'warning',
                        vscode.TreeItemCollapsibleState.None,
                        {
                            command: 'frappe-vscode.openFileAtLine',
                            title: 'Open Hook Location',
                            arguments: [o.file, o.line],
                        },
                    ),
            );
        }
        if (element instanceof FrappeDocTypeTree) {
            const docTypeFields: FrappeAppDocTypeFieldTree[] = [];
            for (const fieldKey in element.docType.Fields) {
                const docTypeField = element.docType.Fields[fieldKey];
                docTypeFields.push(new FrappeAppDocTypeFieldTree(docTypeField));
            }
            return docTypeFields;
        }
        if (element === undefined || element === null) {
            const rootItems: CustomTreeItem[] = [];
            const hooksSummary = await this.treeViewHelper.getHooksSummary();
            rootItems.push(new FrappeAiSectionTree(hooksSummary));
            const apps = await this.treeViewHelper.getDataFromServer();
            if (!Array.isArray(apps)) {
                return rootItems;
            }
            for (const app of apps) {
                rootItems.push(new FrappeAppTree(app.Name, app, app.Version, vscode.TreeItemCollapsibleState.Collapsed));
            }
            return rootItems;
        }
        return undefined;
    }
}

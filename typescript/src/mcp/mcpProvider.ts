import * as fs from 'fs-extra';
import * as path from 'path';
import * as vscode from 'vscode';

export interface McpReadyPayload {
    url: string;
    token: string;
    benchRoot?: string;
    mode?: string;
    apps?: Array<{ name: string; version?: string | null }>;
    version?: string;
}

export class FrappeMcpProvider
    implements vscode.McpServerDefinitionProvider<vscode.McpHttpServerDefinition>, vscode.Disposable
{
    private readonly _onDidChange = new vscode.EventEmitter<void>();
    public readonly onDidChangeMcpServerDefinitions = this._onDidChange.event;
    private readonly _endpoints = new Map<string, McpReadyPayload>();

    public updateEndpoint(key: string, payload: McpReadyPayload): void {
        this._endpoints.set(key, payload);
        this._onDidChange.fire();
    }

    public clearAll(): void {
        if (this._endpoints.size === 0) {
            return;
        }
        this._endpoints.clear();
        this._onDidChange.fire();
    }

    public getLatestEndpoint(): McpReadyPayload | undefined {
        let latest: McpReadyPayload | undefined;
        for (const ep of this._endpoints.values()) {
            latest = ep;
        }
        return latest;
    }

    public provideMcpServerDefinitions(): vscode.ProviderResult<vscode.McpHttpServerDefinition[]> {
        const enabled = vscode.workspace.getConfiguration('frappe-vscode').get<boolean>('mcp.enabled', true);
        if (!enabled) {
            return [];
        }
        const defs: vscode.McpHttpServerDefinition[] = [];
        for (const [key, ep] of this._endpoints.entries()) {
            const label =
                this._endpoints.size > 1 && ep.benchRoot
                    ? `Frappe Bench MCP (${path.basename(ep.benchRoot)})`
                    : 'Frappe Bench MCP';
            defs.push(
                new vscode.McpHttpServerDefinition(
                    label,
                    vscode.Uri.parse(ep.url),
                    {
                        // eslint-disable-next-line @typescript-eslint/naming-convention
                        Authorization: `Bearer ${ep.token}`,
                    },
                    ep.version ?? `${key}-1`,
                ),
            );
        }
        return defs;
    }

    public dispose(): void {
        this._endpoints.clear();
        this._onDidChange.dispose();
    }
}

export async function exportMcpConfigCommand(options: {
    extensionPath: string;
    storageDir: string;
    benchRoot?: string;
    interpreterPath?: string;
}): Promise<void> {
    const workspaceRoot = vscode.workspace.workspaceFolders?.[0]?.uri.fsPath;
    const pythonCmd = options.interpreterPath || 'python';
    const stdioScript = path.join(options.extensionPath, 'python', 'mcp_stdio.py');
    const args = [stdioScript];
    if (options.benchRoot) {
        args.push('--bench', options.benchRoot);
    } else if (workspaceRoot) {
        args.push('--workspace', workspaceRoot);
    }
    args.push('--storage-dir', options.storageDir);

    const serverEntry = {
        command: pythonCmd,
        args,
    };
    const fullConfig = {
        mcpServers: {
            // eslint-disable-next-line @typescript-eslint/naming-convention
            'frappe-vscode': serverEntry,
        },
    };
    const jsonText = JSON.stringify(fullConfig, null, 2) + '\n';

    const choice = await vscode.window.showQuickPick(
        [
            { label: '$(clippy) Copy .mcp.json to Clipboard', action: 'copy' },
            ...(workspaceRoot ? [{ label: '$(new-file) Write .mcp.json to Workspace Root', action: 'write' }] : []),
        ],
        { placeHolder: 'Export Frappe MCP stdio configuration for Cursor, Claude Code, or CLI agents' },
    );
    if (!choice) {
        return;
    }
    if (choice.action === 'copy') {
        await vscode.env.clipboard.writeText(jsonText);
        vscode.window.showInformationMessage('Frappe MCP configuration copied to clipboard.');
        return;
    }
    if (choice.action === 'write' && workspaceRoot) {
        const targetFile = path.join(workspaceRoot, '.mcp.json');
        let merged = fullConfig as Record<string, unknown>;
        if (await fs.pathExists(targetFile)) {
            try {
                const existing = await fs.readJson(targetFile);
                if (existing && typeof existing === 'object') {
                    const existingServers =
                        (existing as Record<string, unknown>).mcpServers &&
                        typeof (existing as Record<string, unknown>).mcpServers === 'object'
                            ? ((existing as Record<string, unknown>).mcpServers as Record<string, unknown>)
                            : {};
                    merged = {
                        ...(existing as Record<string, unknown>),
                        mcpServers: {
                            ...existingServers,
                            // eslint-disable-next-line @typescript-eslint/naming-convention
                            'frappe-vscode': serverEntry,
                        },
                    };
                }
            } catch {
                const confirm = await vscode.window.showWarningMessage(
                    '.mcp.json exists and could not be parsed as JSON. Overwrite it?',
                    'Overwrite',
                    'Cancel',
                );
                if (confirm !== 'Overwrite') {
                    return;
                }
            }
        }
        await fs.writeJson(targetFile, merged, { spaces: 2 });
        const doc = await vscode.workspace.openTextDocument(targetFile);
        await vscode.window.showTextDocument(doc);
    }
}

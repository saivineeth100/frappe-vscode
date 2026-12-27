import * as fs from 'fs-extra';
import * as vscode from 'vscode';
import { registerCommand } from '../common';
import { EXTENSION_ROOT_DIR } from '../common/constants';
import { exportMcpConfigCommand } from '../mcp/mcpProvider';
import { SkillAppVersion, syncSkillsToWorkspace } from '../skills/skillSync';

export interface AiFeatureDeps {
    serverId: string;
    context: vscode.ExtensionContext;
    getActiveBenchRoot: () => string | undefined;
    getActiveInterpreterPath: () => string | undefined;
    getActiveBenchApps: () => readonly SkillAppVersion[];
}

export function registerAiFeature(deps: AiFeatureDeps): vscode.Disposable[] {
    const { serverId, context } = deps;

    return [
        registerCommand(`${serverId}.copyMcpConfig`, async () => {
            await fs.ensureDir(context.globalStorageUri.fsPath);
            await exportMcpConfigCommand({
                extensionPath: EXTENSION_ROOT_DIR,
                storageDir: context.globalStorageUri.fsPath,
                benchRoot: deps.getActiveBenchRoot(),
                interpreterPath: deps.getActiveInterpreterPath(),
            });
        }),
        registerCommand(`${serverId}.syncSkills`, async () => {
            await syncSkillsToWorkspace({
                extensionRootDir: EXTENSION_ROOT_DIR,
                apps: [...deps.getActiveBenchApps()],
            });
        }),
    ];
}

// Copyright (c) Microsoft Corporation. All rights reserved.
// Licensed under the MIT License.

/**
 * Shared settings utilities adapted from microsoft/vscode-common-python-lsp.
 */

import * as os from 'os';
import * as path from 'path';
import { ConfigurationChangeEvent, Uri, WorkspaceConfiguration, WorkspaceFolder } from 'vscode';
import { traceLog } from './logging';
import { IBaseSettings, ToolConfig, ToolSettings } from './types';
import { getConfiguration, getWorkspaceFolder, getWorkspaceFolders } from './vscodeapi';

export { IBaseSettings };

/**
 * Expands a leading `~` to the user's home directory.
 */
export function expandTilde(value: string): string {
    if (value === '~') {
        return os.homedir();
    }
    if (value.startsWith('~/') || value.startsWith('~\\')) {
        return path.join(os.homedir(), value.slice(2));
    }
    return value;
}

/**
 * Resolves VS Code variable placeholders in an array of strings.
 */
export function resolveVariables(
    value: string[],
    workspace?: WorkspaceFolder,
    interpreter?: string[],
    env?: NodeJS.ProcessEnv,
): string[] {
    const substitutions = new Map<string, string>();
    const home = os.homedir();

    substitutions.set('${userHome}', home);

    if (workspace) {
        substitutions.set('${workspaceFolder}', workspace.uri.fsPath);
    }

    substitutions.set('${cwd}', process.cwd());
    getWorkspaceFolders().forEach((w) => {
        substitutions.set('${workspaceFolder:' + w.name + '}', w.uri.fsPath);
    });

    env = env || process.env;
    if (env) {
        for (const [key, val] of Object.entries(env)) {
            if (val) {
                substitutions.set('${env:' + key + '}', val);
            }
        }
    }

    const expanded: string[] = [];
    for (const v of value) {
        if (interpreter && v === '${interpreter}') {
            expanded.push(...interpreter);
        } else {
            expanded.push(v);
        }
    }

    return expanded.map((s) => {
        for (const [key, val] of substitutions) {
            s = s.split(key).join(val);
        }
        return expandTilde(s);
    });
}

/**
 * Resolves a path setting value by substituting variables and making
 * relative paths absolute against the workspace root.
 */
export function resolvePathSetting(value: string, workspace: WorkspaceFolder): string {
    const resolved = resolveVariables([value], workspace)[0];
    if (!path.isAbsolute(resolved)) {
        return path.join(workspace.uri.fsPath, resolved);
    }
    return resolved;
}

function getCwd(config: WorkspaceConfiguration, workspace: WorkspaceFolder): string {
    const cwd = config.get<string>('cwd', workspace.uri.fsPath);
    return resolveVariables([cwd], workspace)[0];
}

function getGlobalValue<T>(config: WorkspaceConfiguration, key: string, defaultValue: T): T {
    const inspect = config.inspect<T>(key);
    return inspect?.globalValue ?? inspect?.defaultValue ?? defaultValue;
}

function getInterpreterSettingValue(namespace: string, workspace?: WorkspaceFolder): string[] | undefined {
    const config = getConfiguration(namespace, workspace);
    return config.get<string[]>('interpreter');
}

export function getWorkspaceSettings<TConfig extends ToolConfig>(
    namespace: string,
    workspace: WorkspaceFolder,
    toolConfig: TConfig,
    resolveInterpreter?: (resource?: Uri) => Promise<{ path?: string[] }>,
): Promise<ToolSettings<TConfig['settingsDefaults']>>;
export async function getWorkspaceSettings(
    namespace: string,
    workspace: WorkspaceFolder,
    toolConfig: ToolConfig,
    resolveInterpreter?: (resource?: Uri) => Promise<{ path?: string[] }>,
): Promise<IBaseSettings> {
    const config = getConfiguration(namespace, workspace);
    const variableWorkspace = getWorkspaceFolder(workspace.uri) ?? workspace;

    let interpreter: string[] = getInterpreterSettingValue(namespace, workspace) ?? [];
    if (interpreter.length > 0) {
        traceLog(`Interpreter from setting ${namespace}.interpreter: ${interpreter.join(' ')}`);
    } else if (resolveInterpreter) {
        traceLog(`No interpreter found from setting ${namespace}.interpreter`);
        traceLog(`Getting interpreter from ms-python.python extension for workspace ${workspace.uri.fsPath}`);
        interpreter = (await resolveInterpreter(workspace.uri)).path ?? [];
        if (interpreter.length > 0) {
            traceLog(
                `Interpreter from ms-python.python extension for ${workspace.uri.fsPath}:`,
                `${interpreter.join(' ')}`,
            );
        }
    }

    if (interpreter.length === 0) {
        traceLog(`No interpreter found for ${workspace.uri.fsPath} in settings or from ms-python.python extension`);
    }

    const settings: IBaseSettings = {
        cwd: getCwd(config, variableWorkspace),
        workspace: workspace.uri.toString(),
        args: resolveVariables(config.get<string[]>('args', []), variableWorkspace),
        path: resolveVariables(config.get<string[]>('path', []), variableWorkspace, interpreter),
        interpreter: resolveVariables(interpreter, variableWorkspace),
        importStrategy: config.get<string>('importStrategy', 'useBundled'),
        showNotifications: config.get<string>('showNotifications', 'off'),
    };

    for (const [key, defaultValue] of Object.entries(toolConfig.settingsDefaults)) {
        const value = config.get(key, defaultValue);
        if (Array.isArray(value) && value.length > 0 && value.every((v: unknown) => typeof v === 'string')) {
            settings[key] = resolveVariables(value as string[], variableWorkspace);
        } else {
            settings[key] = value;
        }
    }

    if (typeof settings.cwd === 'string' && settings.cwd.startsWith('~')) {
        settings.cwd = expandTilde(settings.cwd);
    }

    if (toolConfig.workspaceEnablementSetting) {
        settings._toolEnabled = config.get<boolean>(toolConfig.workspaceEnablementSetting, true) !== false;
    }

    return settings;
}

export function getGlobalSettings<TConfig extends ToolConfig>(
    namespace: string,
    toolConfig: TConfig,
    resolveInterpreter?: () => Promise<{ path?: string[] }>,
): Promise<ToolSettings<TConfig['settingsDefaults']>>;
export async function getGlobalSettings(
    namespace: string,
    toolConfig: ToolConfig,
    resolveInterpreter?: () => Promise<{ path?: string[] }>,
): Promise<IBaseSettings> {
    const config = getConfiguration(namespace);

    let interpreter: string[] = getGlobalValue<string[]>(config, 'interpreter', []);
    if ((interpreter === undefined || interpreter.length === 0) && resolveInterpreter) {
        interpreter = (await resolveInterpreter()).path ?? [];
    }

    const resolvedInterpreter = resolveVariables(interpreter ?? [], undefined);
    const rawCwd = getGlobalValue<string>(config, 'cwd', process.cwd());
    const rawArgs = getGlobalValue<string[]>(config, 'args', []);
    const rawPath = getGlobalValue<string[]>(config, 'path', []);

    const settings: IBaseSettings = {
        cwd: resolveVariables([rawCwd], undefined, resolvedInterpreter)[0],
        workspace: process.cwd(),
        args: resolveVariables(rawArgs, undefined, resolvedInterpreter),
        path: resolveVariables(rawPath, undefined, resolvedInterpreter),
        interpreter: resolvedInterpreter,
        importStrategy: getGlobalValue<string>(config, 'importStrategy', 'useBundled'),
        showNotifications: getGlobalValue<string>(config, 'showNotifications', 'off'),
    };

    for (const [key, defaultValue] of Object.entries(toolConfig.settingsDefaults)) {
        settings[key] = getGlobalValue(config, key, defaultValue);
    }

    if (toolConfig.workspaceEnablementSetting) {
        settings._toolEnabled = getGlobalValue<boolean>(config, toolConfig.workspaceEnablementSetting, true) !== false;
    }

    return settings;
}

export function getExtensionSettings<TConfig extends ToolConfig>(
    namespace: string,
    toolConfig: TConfig,
    resolveInterpreter?: (resource?: Uri) => Promise<{ path?: string[] }>,
    workspaces?: readonly WorkspaceFolder[],
): Promise<ToolSettings<TConfig['settingsDefaults']>[]>;
export function getExtensionSettings(
    namespace: string,
    toolConfig: ToolConfig,
    resolveInterpreter?: (resource?: Uri) => Promise<{ path?: string[] }>,
    workspaces: readonly WorkspaceFolder[] = getWorkspaceFolders(),
): Promise<IBaseSettings[]> {
    return Promise.all(workspaces.map((w) => getWorkspaceSettings(namespace, w, toolConfig, resolveInterpreter)));
}

export function checkIfConfigurationChanged(
    e: ConfigurationChangeEvent,
    namespace: string,
    trackedSettings: string[],
): boolean {
    const qualifiedSettings = trackedSettings.map((s) => `${namespace}.${s}`);
    return qualifiedSettings.some((s) => e.affectsConfiguration(s));
}

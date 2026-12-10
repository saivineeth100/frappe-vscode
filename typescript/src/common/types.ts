// Copyright (c) Microsoft Corporation. All rights reserved.
// Licensed under the MIT License.

/**
 * Shared type definitions for VS Code Python tool extensions.
 */

/** Server identity metadata loaded from `package.json`. */
export interface IServerInfo {
    name: string;
    module: string;
}

interface ICommonSettings {
    cwd: string;
    workspace: string;
    args: string[];
    path: string[];
    interpreter: string[];
    importStrategy: string;
    showNotifications: string;
    extraPaths?: string[];
    _toolEnabled?: boolean;
}

/** Base settings resolved per workspace by the settings module. */
export interface IBaseSettings extends ICommonSettings {
    [key: string]: unknown;
}

/** Initialization options sent to the Python LSP server. */
export interface IInitOptions {
    settings: IBaseSettings[];
    globalSettings: IBaseSettings;
    editorContext?: {
        site: string | null;
        disabledApps: string[];
        disabledBySite: Array<{ site: string; apps: string[] }>;
    };
}

/** Tool-specific configuration supplied by the extension. */
export interface ToolConfig {
    toolId: string;
    toolDisplayName: string;
    toolModule: string;
    minimumPythonVersion: { major: number; minor: number };
    configFiles: string[];
    serverScript: string;
    debugServerScript?: string;
    restartDelay?: number;
    pythonUtf8?: boolean;
    settingsDefaults: Record<string, unknown>;
    trackedSettings: string[];
    workspaceEnablementSetting?: string;
    extraEnvVars?: Record<string, string>;
}

type CompatibleSettings<TSettings> = {
    [K in keyof TSettings]: K extends keyof ICommonSettings ? ICommonSettings[K] : unknown;
};

/**
 * Opt-in tool configuration with declared custom settings.
 */
export type ToolDefinition<TSettings extends object & CompatibleSettings<TSettings>> = Omit<
    ToolConfig,
    'settingsDefaults'
> & {
    settingsDefaults: { [K in keyof TSettings]: TSettings[K] };
};

/**
 * Resolved custom settings with the common fields and an open wire boundary.
 */
export type ToolSettings<TSettings extends object> = IBaseSettings & Omit<TSettings, keyof ICommonSettings>;

/**
 * Canonical resolved Python environment — API-agnostic.
 */
export interface IResolvedPythonEnvironment {
    executablePath: string;
    version?: { major: number; minor: number; micro: number };
    args?: string[];
}

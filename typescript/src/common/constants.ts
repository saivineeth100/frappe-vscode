// Copyright (c) Microsoft Corporation. All rights reserved.
// Licensed under the MIT License.

import * as path from 'path';
import { resolveExtensionRoot } from './setup';
import { ToolDefinition } from './types';

export interface FrappeSettings {
    benchPath: string;
    benchExecutable: string;
    frappeVersion: string;
    // eslint-disable-next-line @typescript-eslint/naming-convention
    'mcp.enabled': boolean;
    // eslint-disable-next-line @typescript-eslint/naming-convention
    'mcp.allowBenchExecution': boolean;
    // eslint-disable-next-line @typescript-eslint/naming-convention
    'semanticHighlighting.enabled': boolean;
    // eslint-disable-next-line @typescript-eslint/naming-convention
    'semanticHighlighting.mode': string;
    // eslint-disable-next-line @typescript-eslint/naming-convention
    'inlayHints.enabled': boolean;
}

export const EXTENSION_ROOT_DIR = resolveExtensionRoot(__dirname);
export const PYTHON_SCRIPTS_DIR = path.join(EXTENSION_ROOT_DIR, 'python');
export const SERVER_SCRIPT_PATH = path.join(PYTHON_SCRIPTS_DIR, 'lsp_server.py');
export const DEBUG_SERVER_SCRIPT_PATH = path.join(PYTHON_SCRIPTS_DIR, '_debug_server.py');

export const TOOL_CONFIG: ToolDefinition<FrappeSettings> = {
    toolId: 'frappe-vscode',
    toolDisplayName: 'Frappe Framework Support for VS Code',
    toolModule: 'frappe-vscode',
    minimumPythonVersion: { major: 3, minor: 11 },
    configFiles: [],
    serverScript: SERVER_SCRIPT_PATH,
    debugServerScript: DEBUG_SERVER_SCRIPT_PATH,
    settingsDefaults: {
        benchPath: '',
        benchExecutable: '',
        frappeVersion: 'auto',
        // eslint-disable-next-line @typescript-eslint/naming-convention
        'mcp.enabled': true,
        // eslint-disable-next-line @typescript-eslint/naming-convention
        'mcp.allowBenchExecution': false,
        // eslint-disable-next-line @typescript-eslint/naming-convention
        'semanticHighlighting.enabled': true,
        // eslint-disable-next-line @typescript-eslint/naming-convention
        'semanticHighlighting.mode': 'auto',
        // eslint-disable-next-line @typescript-eslint/naming-convention
        'inlayHints.enabled': true,
    },
    trackedSettings: [
        'args',
        'path',
        'interpreter',
        'benchPath',
        'frappeVersion',
        'importStrategy',
        'showNotifications',
        'mcp.enabled',
        'mcp.allowBenchExecution',
    ],
};

// Copyright (c) Microsoft Corporation. All rights reserved.
// Licensed under the MIT License.

import * as fs from 'fs-extra';
import * as path from 'path';
import { ConfigurationScope, LogLevel, Uri, WorkspaceFolder } from 'vscode';
import { Trace } from 'vscode-languageclient/node';
import { getConfiguration, getWorkspaceFolders, isVirtualWorkspace } from './vscodeapi';

function logLevelToTrace(logLevel: LogLevel): Trace {
    switch (logLevel) {
        case LogLevel.Error:
        case LogLevel.Warning:
        case LogLevel.Info:
            return Trace.Messages;

        case LogLevel.Debug:
        case LogLevel.Trace:
            return Trace.Verbose;

        case LogLevel.Off:
        default:
            return Trace.Off;
    }
}

export function getLSClientTraceLevel(channelLogLevel: LogLevel, globalLogLevel: LogLevel): Trace {
    if (channelLogLevel === LogLevel.Off) {
        return logLevelToTrace(globalLogLevel);
    }
    if (globalLogLevel === LogLevel.Off) {
        return logLevelToTrace(channelLogLevel);
    }
    return logLevelToTrace(channelLogLevel <= globalLogLevel ? channelLogLevel : globalLogLevel);
}

export function getInterpreterFromSetting(namespace: string, scope?: ConfigurationScope): string[] | undefined {
    const config = getConfiguration(namespace, scope);
    return config.get<string[]>('interpreter');
}

export async function getProjectRoot(): Promise<WorkspaceFolder> {
    const workspaces: readonly WorkspaceFolder[] = getWorkspaceFolders();
    if (workspaces.length === 0) {
        return {
            uri: Uri.file(process.cwd()),
            name: path.basename(process.cwd()),
            index: 0,
        };
    } else if (workspaces.length === 1) {
        return workspaces[0];
    } else {
        let rootWorkspace = workspaces[0];
        let root: string | undefined = undefined;
        for (const w of workspaces) {
            if (await fs.pathExists(w.uri.fsPath)) {
                root = w.uri.fsPath;
                rootWorkspace = w;
                break;
            }
        }

        for (const w of workspaces) {
            if (root && root.length > w.uri.fsPath.length && (await fs.pathExists(w.uri.fsPath))) {
                root = w.uri.fsPath;
                rootWorkspace = w;
            }
        }
        return rootWorkspace;
    }
}

export type FrappeDocumentFilter =
    { scheme?: string; language: string } | { scheme?: string; pattern: string; language?: string };

export function getDocumentSelector(): FrappeDocumentFilter[] {
    // In virtual workspaces, omit scheme to match any scheme (e.g. vscode-vfs)
    return isVirtualWorkspace()
        ? [
              { language: 'python' },
              { language: 'javascript' },
              { language: 'javascriptreact' },
              { language: 'json' },
              { language: 'html' },
              { language: 'jinja' },
              { language: 'jinja-html' },
              { pattern: '**/patches.txt' },
          ]
        : [
              { scheme: 'file', language: 'python' },
              { scheme: 'untitled', language: 'python' },
              { scheme: 'vscode-notebook', language: 'python' },
              { scheme: 'vscode-notebook-cell', language: 'python' },
              { scheme: 'file', language: 'javascript' },
              { scheme: 'untitled', language: 'javascript' },
              { scheme: 'file', language: 'javascriptreact' },
              { scheme: 'untitled', language: 'javascriptreact' },
              { scheme: 'file', language: 'json' },
              { scheme: 'untitled', language: 'json' },
              { scheme: 'file', language: 'html' },
              { scheme: 'untitled', language: 'html' },
              { scheme: 'file', language: 'jinja' },
              { scheme: 'untitled', language: 'jinja' },
              { scheme: 'file', language: 'jinja-html' },
              { scheme: 'untitled', language: 'jinja-html' },
              { scheme: 'file', pattern: '**/patches.txt' },
          ];
}

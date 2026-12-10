// Copyright (c) Microsoft Corporation. All rights reserved.
// Licensed under the MIT License.

/**
 * Shared LSP client lifecycle management adapted from microsoft/vscode-common-python-lsp.
 */

import * as fsapi from 'fs-extra';
import * as path from 'path';
import { Disposable, env, l10n, LanguageStatusSeverity, LogOutputChannel, Uri } from 'vscode';
import { State } from 'vscode-languageclient';
import {
    LanguageClient,
    LanguageClientOptions,
    RevealOutputChannelOn,
    ServerOptions,
} from 'vscode-languageclient/node';
import { getEnvFileVars } from './envFile';
import { traceError, traceInfo, traceVerbose } from './logging';
import { PythonEnvironmentsProvider } from './python';
import { getExtensionSettings, getGlobalSettings } from './settings';
import { updateStatus } from './status';
import { IBaseSettings, IInitOptions, ToolConfig } from './types';
import { getDocumentSelector, getLSClientTraceLevel } from './utilities';
import { getWorkspaceFolder } from './vscodeapi';

const BUILT_IN_ENV_KEYS = new Set([
    'USE_DEBUGPY',
    'DEBUGPY_PATH',
    'LS_IMPORT_STRATEGY',
    'LS_SHOW_NOTIFICATION',
    'PYTHONUTF8',
    'PYTHONPATH',
]);

function parseWorkspaceUri(workspace: string): Uri {
    try {
        new URL(workspace);
        return Uri.parse(workspace);
    } catch {
        return Uri.file(workspace);
    }
}

export function getServerCwd(settings: IBaseSettings): string {
    const hasUnresolvedVariable = /\$\{/.test(settings.cwd);
    return hasUnresolvedVariable ? parseWorkspaceUri(settings.workspace).fsPath : settings.cwd;
}

export interface ServerLaunchContext {
    readonly settings: Readonly<IBaseSettings>;
    readonly serverId: string;
    readonly serverName: string;
}

export interface ClientSetupContext extends ServerLaunchContext {
    readonly client: LanguageClient;
    registerDisposable(disposable: Disposable): void;
}

export interface ToolLifecycleHooks {
    getLaunchEnvironment?(context: ServerLaunchContext): Readonly<Record<string, string | undefined>>;
    configureClient?(context: ClientSetupContext): undefined;
}

export interface CreateServerOptions {
    settings: IBaseSettings;
    serverId: string;
    serverName: string;
    outputChannel: LogOutputChannel;
    initializationOptions: IInitOptions;
    toolConfig: ToolConfig;
    debuggerPath?: string;
    hooks?: Pick<ToolLifecycleHooks, 'getLaunchEnvironment'>;
}

export async function createServer(options: CreateServerOptions): Promise<LanguageClient> {
    const { settings, serverId, serverName, outputChannel, initializationOptions, toolConfig, debuggerPath } = options;

    if (!settings.interpreter.length) {
        const message = l10n.t('Unable to start {0}: no Python interpreter executable is configured.', serverName);
        updateStatus(message, LanguageStatusSeverity.Error);
        throw new Error(message);
    }

    const command = settings.interpreter[0];
    const cwd = getServerCwd(settings);

    const newEnv: Record<string, string | undefined> = { ...process.env };
    const launchEnvironment = options.hooks?.getLaunchEnvironment?.({ settings, serverId, serverName });
    if (launchEnvironment) {
        for (const [key, value] of Object.entries(launchEnvironment)) {
            const matchingKeys =
                process.platform === 'win32'
                    ? Object.keys(newEnv).filter((existingKey) => existingKey.toLowerCase() === key.toLowerCase())
                    : [];
            for (const matchingKey of matchingKeys.length ? matchingKeys : [key]) {
                newEnv[matchingKey] = value;
            }
        }
    }

    const workspaceUri = parseWorkspaceUri(settings.workspace);
    const workspaceFolder = getWorkspaceFolder(workspaceUri);
    const envFileVars = workspaceFolder ? await getEnvFileVars(workspaceFolder) : {};
    for (const [key, val] of Object.entries(envFileVars)) {
        if ((key === 'PYTHONPATH' || key === 'PATH') && newEnv[key]) {
            newEnv[key] = newEnv[key] + path.delimiter + val;
        } else {
            newEnv[key] = val;
        }
    }

    const useDebugpy = (newEnv.USE_DEBUGPY ?? '').toLowerCase();
    if (useDebugpy === 'true' || useDebugpy === '1') {
        if (debuggerPath) {
            newEnv.DEBUGPY_PATH = debuggerPath;
            traceInfo(`Python debugpy enabled (DEBUGPY_PATH=${debuggerPath})`);
        } else {
            traceInfo(
                'USE_DEBUGPY is set but debuggerPath is unavailable from ms-python.python/ms-python.debugpy — falling back to environment/extension scan.',
            );
        }
    } else {
        newEnv.USE_DEBUGPY = 'False';
    }

    newEnv.LS_IMPORT_STRATEGY = settings.importStrategy;
    newEnv.LS_SHOW_NOTIFICATION = settings.showNotifications;

    if (toolConfig.pythonUtf8 !== false) {
        newEnv.PYTHONUTF8 = '1';
    }

    if (Array.isArray(settings.extraPaths) && settings.extraPaths.length > 0) {
        const existing = newEnv.PYTHONPATH ? newEnv.PYTHONPATH.split(path.delimiter) : [];
        const combined = [...existing, ...settings.extraPaths].filter((dir) => dir.length > 0);
        newEnv.PYTHONPATH = combined.join(path.delimiter);
        traceInfo(`PYTHONPATH: ${newEnv.PYTHONPATH}`);
    }

    if (toolConfig.extraEnvVars) {
        for (const [key, val] of Object.entries(toolConfig.extraEnvVars)) {
            if (BUILT_IN_ENV_KEYS.has(key)) {
                traceInfo(`extraEnvVars: "${key}" overrides built-in value — this may cause unexpected behavior.`);
            }
            newEnv[key] = val;
        }
    }

    if (launchEnvironment && process.platform === 'win32') {
        const environmentKeys = Object.keys(newEnv).sort();
        for (const key of environmentKeys) {
            if (newEnv[key] === undefined) {
                const overrideKey = environmentKeys.find(
                    (candidate) => candidate.toLowerCase() === key.toLowerCase() && newEnv[candidate] !== undefined,
                );
                if (overrideKey) {
                    newEnv[key] = newEnv[overrideKey];
                }
            }
        }
    }

    const isDebugScript = toolConfig.debugServerScript ? await fsapi.pathExists(toolConfig.debugServerScript) : false;
    const debugServerScript =
        newEnv.USE_DEBUGPY !== 'False' && isDebugScript ? toolConfig.debugServerScript : undefined;
    const args = debugServerScript
        ? settings.interpreter.slice(1).concat(['-Xfrozen_modules=off', debugServerScript])
        : settings.interpreter.slice(1).concat([toolConfig.serverScript]);
    traceInfo(`Server run command: ${[command, ...args].join(' ')}`);
    traceInfo(`Server CWD: ${cwd}`);
    traceVerbose(
        `Server environment: LS_IMPORT_STRATEGY=${newEnv.LS_IMPORT_STRATEGY}, ` +
            `LS_SHOW_NOTIFICATION=${newEnv.LS_SHOW_NOTIFICATION}` +
            (newEnv.PYTHONUTF8 ? `, PYTHONUTF8=${newEnv.PYTHONUTF8}` : ''),
    );

    const serverOptions: ServerOptions = {
        command,
        args,
        options: { cwd, env: newEnv },
    };

    const clientOptions: LanguageClientOptions = {
        documentSelector: getDocumentSelector(),
        outputChannel: outputChannel,
        traceOutputChannel: outputChannel,
        revealOutputChannelOn: RevealOutputChannelOn.Never,
        initializationOptions,
    };

    return new LanguageClient(serverId, serverName, serverOptions, clientOptions);
}

export interface RestartServerOptions {
    settings: IBaseSettings;
    extensionSettings?: IBaseSettings[];
    editorContext?: IInitOptions['editorContext'];
    serverId: string;
    serverName: string;
    outputChannel: LogOutputChannel;
    toolConfig: ToolConfig;
    pythonProvider: PythonEnvironmentsProvider;
    hooks?: ToolLifecycleHooks;
    signal?: AbortSignal;
    onOldClientStopped?: () => void;
}

export interface RestartServerResult {
    client: LanguageClient | undefined;
    disposables: Disposable[];
    clientSetup?: Disposable;
}

function createClientSetup(signal?: AbortSignal): Pick<ClientSetupContext, 'registerDisposable'> & Disposable {
    let closed = false;
    const resources: Disposable[] = [];

    function disposeResource(resource: Disposable): void {
        try {
            void Promise.resolve(resource.dispose()).catch((error) =>
                traceError(`Server: Client setup disposal failed: ${error}`),
            );
        } catch (error) {
            traceError(`Server: Client setup disposal failed: ${error}`);
        }
    }

    const scope = {
        registerDisposable(resource: Disposable): void {
            if (closed) {
                disposeResource(resource);
            } else {
                resources.push(resource);
            }
        },
        dispose(): void {
            if (closed) {
                return;
            }
            closed = true;
            signal?.removeEventListener('abort', scope.dispose);
            for (const resource of resources.splice(0).reverse()) {
                disposeResource(resource);
            }
        },
    };
    if (signal?.aborted) {
        scope.dispose();
    } else {
        signal?.addEventListener('abort', scope.dispose, { once: true });
    }
    return scope;
}

async function disposeClient(client: LanguageClient, stop = false): Promise<void> {
    if (stop) {
        try {
            await client.stop();
        } catch (error) {
            traceVerbose(`Server: Stop after cancelled startup: ${error}`);
        }
    }
    try {
        await client.dispose();
    } catch (error) {
        traceVerbose(`Server: Dispose after failed or cancelled startup: ${error}`);
    }
}

export async function restartServer(
    options: RestartServerOptions,
    oldLsClient?: LanguageClient,
): Promise<RestartServerResult> {
    const { settings, extensionSettings, serverId, serverName, outputChannel, toolConfig, pythonProvider } = options;

    if (options.signal?.aborted) {
        return { client: undefined, disposables: [] };
    }
    if (oldLsClient) {
        traceInfo('Server: Stop requested');
        try {
            await oldLsClient.stop();
        } catch (ex) {
            traceError(`Server: Stop failed: ${ex}`);
        }
        if (oldLsClient.state === State.Stopped) {
            options.onOldClientStopped?.();
        }
    }

    if (options.signal?.aborted) {
        return { client: undefined, disposables: [] };
    }
    updateStatus(undefined, LanguageStatusSeverity.Information, true);

    const resolveInterpreter = pythonProvider.getInterpreterDetails.bind(pythonProvider);
    const debuggerPath = await pythonProvider.getDebuggerPath();

    let newLSClient: LanguageClient;
    try {
        const initializationOptions = {
            settings: extensionSettings ?? (await getExtensionSettings(serverId, toolConfig, resolveInterpreter)),
            globalSettings: await getGlobalSettings(serverId, toolConfig),
            editorContext: options.editorContext,
        };
        if (options.signal?.aborted) {
            return { client: undefined, disposables: [] };
        }
        newLSClient = await createServer({
            settings,
            serverId,
            serverName,
            outputChannel,
            toolConfig,
            debuggerPath,
            hooks: options.hooks,
            initializationOptions,
        });
    } catch (ex) {
        if (!options.signal?.aborted) {
            updateStatus(l10n.t('Server failed to start.'), LanguageStatusSeverity.Error);
            traceError(`Server: Creation failed: ${ex}`);
        }
        return { client: undefined, disposables: [] };
    }

    if (options.signal?.aborted) {
        await disposeClient(newLSClient);
        return { client: undefined, disposables: [] };
    }
    const clientSetup = options.hooks?.configureClient ? createClientSetup(options.signal) : undefined;
    const serverCwd = getServerCwd(settings);
    try {
        if (clientSetup) {
            options.hooks?.configureClient?.({
                settings,
                serverId,
                serverName,
                client: newLSClient,
                registerDisposable: clientSetup.registerDisposable,
            });
        }
        if (options.signal?.aborted) {
            clientSetup?.dispose();
            await disposeClient(newLSClient);
            return { client: undefined, disposables: [] };
        }
        traceInfo('Server: Start requested.');
        await newLSClient.start();
        if (options.signal?.aborted) {
            await disposeClient(newLSClient, true);
            return { client: undefined, disposables: [] };
        }
        await newLSClient.setTrace(getLSClientTraceLevel(outputChannel.logLevel, env.logLevel));
        if (options.signal?.aborted) {
            await disposeClient(newLSClient, true);
            return { client: undefined, disposables: [] };
        }
    } catch (ex) {
        clientSetup?.dispose();
        if (!options.signal?.aborted) {
            updateStatus(l10n.t('Server failed to start.'), LanguageStatusSeverity.Error);
            traceError(`Server: Start failed (CWD: ${serverCwd}): ${ex}`);
        }
        await disposeClient(newLSClient);
        return { client: undefined, disposables: [] };
    }

    updateStatus(undefined, LanguageStatusSeverity.Information, false);

    const disposables: Disposable[] = clientSetup ? [clientSetup] : [];
    disposables.push(
        newLSClient.onDidChangeState((e) => {
            switch (e.newState) {
                case State.Stopped:
                    traceVerbose('Server State: Stopped');
                    break;
                case State.Starting:
                    traceVerbose('Server State: Starting');
                    break;
                case State.Running:
                    traceVerbose('Server State: Running');
                    updateStatus(undefined, LanguageStatusSeverity.Information, false);
                    break;
            }
        }),
    );

    return { client: newLSClient, disposables, ...(clientSetup ? { clientSetup } : {}) };
}

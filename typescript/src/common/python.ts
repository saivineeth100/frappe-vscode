// Copyright (c) Microsoft Corporation. All rights reserved.
// Licensed under the MIT License.

/**
 * Python interpreter resolution abstraction adapted from microsoft/vscode-common-python-lsp.
 * Uses the existing ms-python.python (@vscode/python-extension) API behind IPythonApi.
 */

import { PythonExtension } from '@vscode/python-extension';
import { Disposable, Event, EventEmitter, Uri } from 'vscode';
import { traceError, traceLog } from './logging';
import { IResolvedPythonEnvironment, ToolConfig } from './types';
import { getProjectRoot } from './utilities';

export interface IInterpreterDetails {
    path?: string[];
    resource?: Uri;
}

export interface IPythonApi {
    readonly extension: 'ms-python.python';
    getEnvironment(resource?: Uri): Promise<IResolvedPythonEnvironment | undefined>;
    resolveEnvironment(interpreterPath: string): Promise<IResolvedPythonEnvironment | undefined>;
    onDidChangeEnvironment(handler: () => void): Disposable;
    getDebuggerPath(): Promise<string | undefined>;
}

function wrapLegacyApi(api: PythonExtension): IPythonApi {
    return {
        extension: 'ms-python.python',

        async getEnvironment(resource?: Uri) {
            const environment = await api.environments.resolveEnvironment(
                api.environments.getActiveEnvironmentPath(resource),
            );
            if (!environment) {
                return undefined;
            }
            const fsPath = environment.executable?.uri?.fsPath;
            if (!fsPath) {
                return undefined;
            }
            const version = environment.version;
            return {
                executablePath: fsPath,
                version: version ? { major: version.major, minor: version.minor, micro: version.micro } : undefined,
            };
        },

        async resolveEnvironment(interpreterPath: string) {
            const environment = await api.environments.resolveEnvironment(interpreterPath);
            if (!environment) {
                return undefined;
            }
            const fsPath = environment.executable?.uri?.fsPath;
            if (!fsPath) {
                return undefined;
            }
            const version = environment.version;
            return {
                executablePath: fsPath,
                version: version ? { major: version.major, minor: version.minor, micro: version.micro } : undefined,
            };
        },

        onDidChangeEnvironment(handler: () => void) {
            return api.environments.onDidChangeActiveEnvironmentPath(handler);
        },

        async getDebuggerPath() {
            return api.debug.getDebuggerPackagePath();
        },
    };
}

export class PythonEnvironmentsProvider implements Disposable {
    private readonly _onDidChangeInterpreter = new EventEmitter<void>();
    public readonly onDidChangeInterpreter: Event<void> = this._onDidChangeInterpreter.event;

    private _api: IPythonApi | undefined;
    private _apiResolved = false;
    private _serverPythons: Map<string, string[] | undefined> | undefined;

    private readonly _minMajor: number;
    private readonly _minMinor: number;
    private readonly _versionLabel: string;

    constructor(config: ToolConfig) {
        this._minMajor = config.minimumPythonVersion.major;
        this._minMinor = config.minimumPythonVersion.minor;
        this._versionLabel = `${this._minMajor}.${this._minMinor}`;
    }

    private async getApi(useCache: boolean = true): Promise<IPythonApi | undefined> {
        if (useCache && this._apiResolved) {
            return this._api;
        }
        try {
            const legacyApi = await PythonExtension.api();
            this._api = wrapLegacyApi(legacyApi);
            this._apiResolved = true;
            return this._api;
        } catch {
            traceLog('Python extension (ms-python.python) not available.');
        }
        this._apiResolved = true;
        return undefined;
    }

    private checkAndFireEvent(interpreters: Map<string, string[] | undefined>, fireInitial: boolean): void {
        const changed = !this._serverPythons
            ? fireInitial && Array.from(interpreters.values()).some((interpreter) => interpreter !== undefined)
            : !sameInterpreters(this._serverPythons, interpreters);
        this._serverPythons = interpreters;
        if (changed) {
            this._onDidChangeInterpreter.fire();
        }
    }

    private async refreshServerPython(
        getResources?: () => Promise<readonly Uri[]>,
        fireInitial: boolean = true,
    ): Promise<void> {
        const resources = getResources ? await getResources() : [(await getProjectRoot()).uri];
        const details = await Promise.all(resources.map((resource) => this.getInterpreterDetails(resource)));
        const interpreters = new Map<string, string[] | undefined>();
        for (const detail of details) {
            if (detail.resource) {
                interpreters.set(detail.resource.toString(), detail.path);
            }
        }
        this.checkAndFireEvent(interpreters, fireInitial);
    }

    async initializePython(
        disposables: Disposable[],
        getResources?: () => Promise<readonly Uri[]>,
        fireInitial: boolean = true,
    ): Promise<void> {
        try {
            const api = await this.getApi();
            if (!api) {
                return;
            }

            disposables.push(
                api.onDidChangeEnvironment(async () => {
                    try {
                        await this.refreshServerPython(getResources);
                    } catch (error) {
                        traceError('Error refreshing Python interpreter: ', error);
                    }
                }),
            );

            traceLog(`Waiting for interpreter from ${api.extension} extension.`);
            await this.refreshServerPython(getResources, fireInitial);
        } catch (error) {
            traceError('Error initializing Python: ', error);
        }
    }

    async getInterpreterDetails(resource?: Uri): Promise<IInterpreterDetails> {
        const api = await this.getApi();
        if (!api) {
            return { path: undefined, resource };
        }
        try {
            const resolved = await api.getEnvironment(resource);
            if (resolved && this.checkVersion(resolved)) {
                return {
                    path: [resolved.executablePath, ...(resolved.args ?? [])],
                    resource,
                };
            }
        } catch (error) {
            traceError('Error getting interpreter details: ', error);
        }
        return { path: undefined, resource };
    }

    async resolveInterpreter(interpreter: string[]): Promise<IResolvedPythonEnvironment | undefined> {
        if (!interpreter.length) {
            return undefined;
        }
        const api = await this.getApi();
        if (!api) {
            return undefined;
        }
        try {
            return await api.resolveEnvironment(interpreter[0]);
        } catch (error) {
            traceError('Error resolving interpreter: ', error);
            return undefined;
        }
    }

    checkVersion(resolved: IResolvedPythonEnvironment | undefined): boolean {
        const version = resolved?.version;
        if (
            version &&
            (version.major > this._minMajor || (version.major === this._minMajor && version.minor >= this._minMinor))
        ) {
            return true;
        }
        if (!version) {
            traceError(`Python version could not be determined for interpreter: ${resolved?.executablePath}`);
            traceError(`Supported versions are ${this._versionLabel} and above (Frappe v15+).`);
        } else {
            traceError(`Python version ${version.major}.${version.minor} is not supported.`);
            traceError(`Selected python path: ${resolved?.executablePath}`);
            traceError(`Supported versions are ${this._versionLabel} and above (Frappe v15+).`);
        }
        return false;
    }

    async getDebuggerPath(): Promise<string | undefined> {
        const api = await this.getApi();
        return api?.getDebuggerPath();
    }

    dispose(): void {
        this._onDidChangeInterpreter.dispose();
    }
}

function sameInterpreter(a: string[] | undefined, b: string[] | undefined): boolean {
    if (a === undefined || b === undefined) {
        return a === b;
    }
    if (a.length !== b.length) {
        return false;
    }
    for (let i = 0; i < a.length; i++) {
        if (a[i] !== b[i]) {
            return false;
        }
    }
    return true;
}

function sameInterpreters(a: Map<string, string[] | undefined>, b: Map<string, string[] | undefined>): boolean {
    if (a.size !== b.size) {
        return false;
    }
    for (const [resource, interpreter] of a) {
        if (!b.has(resource) || !sameInterpreter(interpreter, b.get(resource))) {
            return false;
        }
    }
    return true;
}

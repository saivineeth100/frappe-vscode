// Copyright (c) Microsoft Corporation. All rights reserved.
// Licensed under the MIT License.

/**
 * Python interpreter resolution abstraction adapted from microsoft/vscode-common-python-lsp.
 * Uses the existing ms-python.python (@vscode/python-extension) API behind IPythonApi.
 */

import * as fs from 'fs-extra';
import * as os from 'os';
import * as path from 'path';
import { PythonExtension } from '@vscode/python-extension';
import { Disposable, Event, EventEmitter, extensions, Uri } from 'vscode';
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
        const isValidDebugpyPath = async (candidate: string | undefined): Promise<boolean> => {
            if (!candidate) {
                return false;
            }
            const resolved = path.resolve(candidate);
            const initFile =
                path.basename(resolved) === 'debugpy'
                    ? path.join(resolved, '__init__.py')
                    : path.join(resolved, 'debugpy', '__init__.py');
            return fs.pathExists(initFile);
        };

        const checkExtensionDir = async (extDir: string): Promise<string | undefined> => {
            const candidates = [
                path.join(extDir, 'bundled', 'libs', 'debugpy'),
                path.join(extDir, 'bundled', 'libs', 'no_wheels', 'debugpy'),
                path.join(extDir, 'python_files', 'lib', 'python', 'debugpy'),
            ];
            for (const candidate of candidates) {
                if (await isValidDebugpyPath(candidate)) {
                    return candidate;
                }
            }
            return undefined;
        };

        // 1. Prefer the standalone ms-python.debugpy extension (modern VS Code)
        const debugpyExt = extensions.getExtension('ms-python.debugpy');
        if (debugpyExt) {
            const found = await checkExtensionDir(debugpyExt.extensionPath);
            if (found) {
                return found;
            }
        }

        // 2. Ask ms-python.python API, verifying the returned path actually contains debugpy
        try {
            const api = await this.getApi();
            const fromPythonExt = await api?.getDebuggerPath();
            if (await isValidDebugpyPath(fromPythonExt)) {
                return fromPythonExt;
            }
        } catch (error) {
            traceLog(`ms-python.python getDebuggerPath() failed: ${error}`);
        }

        // 3. Scan VS Code extension directories (including Remote/Dev Container ~/.vscode-server/extensions)
        const pythonExt = extensions.getExtension('ms-python.python');
        const extRoots = new Set<string>();
        if (pythonExt) {
            extRoots.add(path.dirname(pythonExt.extensionPath));
        }
        const homeDir = os.homedir();
        for (const rel of [
            '.vscode-server/extensions',
            '.vscode-server-insiders/extensions',
            '.vscode/extensions',
            '.vscode-insiders/extensions',
            '.vscode-oss/extensions',
            '.cursor-server/extensions',
            '.cursor/extensions',
            '.antigravity-server/extensions',
            '.antigravity/extensions',
        ]) {
            extRoots.add(path.join(homeDir, rel));
        }

        for (const root of extRoots) {
            try {
                if (!(await fs.pathExists(root))) {
                    continue;
                }
                const entries = (await fs.readdir(root))
                    .filter((name) => name.startsWith('ms-python.debugpy-'))
                    .sort()
                    .reverse();
                for (const entry of entries) {
                    const found = await checkExtensionDir(path.join(root, entry));
                    if (found) {
                        return found;
                    }
                }
            } catch {
                // Ignore unreadable extension directories
            }
        }

        return undefined;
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

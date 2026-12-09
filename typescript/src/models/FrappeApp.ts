/* eslint-disable @typescript-eslint/naming-convention */
export class FrappeModule {
    Name: string;
    AppName: string;
    Path: string;
    DocTypes: { [key: string]: FrappeDocType };
    Reports: { [key: string]: FrappeReport };

    constructor(name: string, appName: string, path: string) {
        this.Name = name;
        this.AppName = appName;
        this.Path = path;
        this.DocTypes = {};
        this.Reports = {};
    }
}
export class FrappeReport {
    Name: string;
    ModuleName: string;
    AppName?: string;
    Path: string;
    ReportType?: string;
    IsStandard?: boolean;

    constructor(name: string, moduleName: string, path: string) {
        this.Name = name;
        this.ModuleName = moduleName;
        this.Path = path;
    }
}
export interface FrappeHookCallSite {
    HookName: string;
    AppName: string;
    AppKind: 'installed' | 'custom';
    Module: string;
    Symbol?: string | null;
    FilePath: string;
    Line: number;
    AccessKind: string;
    DocTypes: string[];
    DefaultRaw?: string | null;
    InferredType?: string | null;
}

export interface FrappeHookUsage {
    HookName: string;
    AppName: string;
    AppKind: 'installed' | 'custom';
    FilePath: string;
    Line: number;
    DocTypes: string[];
    Targets: string[];
}

export interface FrappeHook {
    Name: string;
    AppName: string;
    AppKind: 'installed' | 'custom';
    InferredType?: string | null;
    DocTypes: string[];
    CallSites: FrappeHookCallSite[];
    InstalledUsages: FrappeHookUsage[];
    CustomUsages: FrappeHookUsage[];
}

export class FrappeApp {
    Name: string;
    Version: string;
    Path: string;
    AppKind?: 'installed' | 'custom';
    Modules: { [key: string]: FrappeModule };
    Hooks?: { [key: string]: FrappeHook };

    constructor(name: string, version: string, path: string) {
        this.Name = name;
        this.Version = version;
        this.Path = path;
        this.Modules = {};
        this.Hooks = {};
    }
}

export class FrappeDocType {
    Name: string;
    ModuleName: string;
    AppName?: string;
    Path: string;
    description?: string | null;
    Fields: { [key: string]: FrappeDocTypeField };

    constructor(name: string, moduleName: string, path: string) {
        this.Name = name;
        this.ModuleName = moduleName;
        this.Path = path;
        this.Fields = {};
    }
}

export class FrappeDocTypeField {
    Name: string;
    Type: string;
    Label: string;
    Required: boolean;
    Source?: string;
    Options?: string | null;

    constructor(
        name: string,
        type: string,
        label: string,
        required: boolean,
        source?: string,
        options?: string | null,
    ) {
        this.Name = name;
        this.Type = type;
        this.Label = label;
        this.Required = required;
        this.Source = source;
        this.Options = options;
    }
}


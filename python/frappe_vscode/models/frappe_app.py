from collections import OrderedDict


class FrappeHookCallSite:
    HookName: str
    AppName: str
    AppKind: str
    Module: str
    Symbol: str | None
    FilePath: str
    Line: int
    AccessKind: str
    DocTypes: list[str]
    DefaultRaw: str | None
    InferredType: str | None

    def __init__(
        self,
        hook_name: str,
        app_name: str,
        app_kind: str,
        module: str,
        symbol: str | None,
        file_path: str,
        line: int,
        access_kind: str = "direct",
        doctypes: list[str] | None = None,
        default_raw: str | None = None,
        inferred_type: str | None = None,
    ) -> None:
        self.HookName = hook_name
        self.AppName = app_name
        self.AppKind = app_kind
        self.Module = module
        self.Symbol = symbol
        self.FilePath = file_path
        self.Line = line
        self.AccessKind = access_kind
        self.DocTypes = list(doctypes or [])
        self.DefaultRaw = default_raw
        self.InferredType = inferred_type


class FrappeHookUsage:
    HookName: str
    AppName: str
    AppKind: str
    FilePath: str
    Line: int
    DocTypes: list[str]
    Targets: list[str]

    def __init__(
        self,
        hook_name: str,
        app_name: str,
        app_kind: str,
        file_path: str,
        line: int,
        doctypes: list[str] | None = None,
        targets: list[str] | None = None,
    ) -> None:
        self.HookName = hook_name
        self.AppName = app_name
        self.AppKind = app_kind
        self.FilePath = file_path
        self.Line = line
        self.DocTypes = list(doctypes or [])
        self.Targets = list(targets or [])


class FrappeHook:
    Name: str
    AppName: str
    AppKind: str
    InferredType: str | None
    DocTypes: list[str]
    CallSites: list[FrappeHookCallSite]
    InstalledUsages: list[FrappeHookUsage]
    CustomUsages: list[FrappeHookUsage]

    def __init__(
        self,
        name: str,
        app_name: str,
        app_kind: str,
        inferred_type: str | None = None,
        doctypes: list[str] | None = None,
    ) -> None:
        self.Name = name
        self.AppName = app_name
        self.AppKind = app_kind
        self.InferredType = inferred_type
        self.DocTypes = list(doctypes or [])
        self.CallSites = []
        self.InstalledUsages = []
        self.CustomUsages = []


class FrappeApp:
    Name: str
    Version: str
    Path: str
    AppKind: str
    Modules: OrderedDict[str, "FrappeModule"]
    Hooks: OrderedDict[str, "FrappeHook"]

    def __init__(self, name, version, path, app_kind: str = "custom"):
        self.Name = name
        self.Version = version
        self.Modules = OrderedDict()
        self.Hooks = OrderedDict()
        self.Path = path
        self.AppKind = app_kind


class FrappeModule:
    Name: str
    AppName: str
    Path: str
    DocTypes: OrderedDict[str, "FrappeDocType"]
    Reports: OrderedDict[str, "FrappeReport"]

    def __init__(self, name, app_name, path):
        self.Name = name
        self.AppName = app_name
        self.Path = path
        self.DocTypes = OrderedDict()
        self.Reports = OrderedDict()


class FrappeReport:
    Name: str
    ModuleName: str
    Path: str
    IsStandard: bool = False
    ReportType: str
    AppName: str

    def __init__(self, name, report_tpe, module_name, app_name, path):
        self.Name = name
        self.ReportType = report_tpe
        self.ModuleName = module_name
        self.AppName = app_name
        self.Path = path


class FrappeDocType:
    Name: str
    ModuleName: str
    Path: str
    Fields: OrderedDict[str, "FrappeDocTypeField"]
    description: str | None

    def __init__(self, name, module_name, app_name, path):
        self.Name = name
        self.ModuleName = module_name
        self.AppName = app_name
        self.Path = path
        self.Fields = OrderedDict()
        self.description = None


class FrappeDocTypeField:
    Name: str
    Type: str
    Label: str
    Required: bool
    Source: str
    Options: str | None

    def __init__(self, name, type, label, required, source="base", options=None):
        self.Name = name
        self.Type = type
        self.Label = label
        self.Required = required
        self.Source = source
        self.Options = options

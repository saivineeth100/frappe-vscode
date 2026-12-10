"""Pure-Python data models for the headless Frappe engine."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
from functools import cached_property
from typing import TYPE_CHECKING, Any, Literal

from .index import NameIndex, TextIndex

if TYPE_CHECKING:
    from .hook_index import HookTraceIndex
    from .schema_index import EditorSchemas

CACHE_SCHEMA_VERSION = 6


def scrub(txt: str) -> str:
    """Return a Frappe-compatible snake_case identifier without importing frappe."""
    return str(txt).replace(" ", "_").replace("-", "_").lower()


@dataclass(frozen=True)
class BenchDiscovery:
    """Detected Frappe bench or single-app workspace layout."""

    mode: Literal["bench", "single_app", "none"]
    bench_root: str | None
    workspace_roots: tuple[str, ...]
    apps_dir: str | None
    sites_dir: str | None
    default_site: str | None
    python_version: tuple[int, int]
    app_order: tuple[str, ...]
    app_paths: dict[str, str] = field(default_factory=dict)
    app_versions: dict[str, str | None] = field(default_factory=dict)
    configured_frappe_version: str | None = None


@dataclass
class DocTypeField:
    """Normalized metadata for a single DocType field."""

    fieldname: str
    fieldtype: str
    label: str = ""
    options: str | None = None
    reqd: bool = False
    unique: bool = False
    read_only: bool = False
    hidden: bool = False
    default: str | None = None
    fetch_from: str | None = None
    depends_on: str | None = None
    mandatory_depends_on: str | None = None
    read_only_depends_on: str | None = None
    in_list_view: bool = False
    in_standard_filter: bool = False
    length: int | None = None
    precision: str | None = None
    permlevel: int = 0
    source: str = "base"

    @property
    def is_custom(self) -> bool:
        return self.source.startswith("custom_field:")

    @property
    def source_app(self) -> str | None:
        head = self.source.split("+", 1)[0]
        if ":" in head:
            return head.split(":", 1)[1] or None
        return None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DocTypeField":
        allowed = {f.name for f in fields(cls)}
        filtered = {k: v for k, v in data.items() if k in allowed}
        return cls(**filtered)


@dataclass
class DocTypeSchema:
    """Indexed DocType definition."""

    name: str
    module: str
    app_name: str
    dir_path: str
    json_path: str
    description: str | None = None
    issingle: bool = False
    istable: bool = False
    is_submittable: bool = False
    is_tree: bool = False
    autoname: str | None = None
    track_changes: bool = False
    fields: dict[str, DocTypeField] = field(default_factory=dict)
    links: list[dict[str, Any]] = field(default_factory=list)
    actions: list[dict[str, Any]] = field(default_factory=list)
    states: list[dict[str, Any]] = field(default_factory=list)
    permissions: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["fields"] = {k: asdict(v) for k, v in self.fields.items()}
        return payload

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DocTypeSchema":
        raw_fields = data.get("fields") or {}
        fields = {
            fname: DocTypeField.from_dict(fdata) for fname, fdata in raw_fields.items()
        }
        return cls(
            name=data["name"],
            module=data["module"],
            app_name=data["app_name"],
            dir_path=data["dir_path"],
            json_path=data["json_path"],
            description=data.get("description"),
            issingle=bool(data.get("issingle", False)),
            istable=bool(data.get("istable", False)),
            is_submittable=bool(data.get("is_submittable", False)),
            is_tree=bool(data.get("is_tree", False)),
            autoname=data.get("autoname"),
            track_changes=bool(data.get("track_changes", False)),
            fields=fields,
            links=list(data.get("links") or []),
            actions=list(data.get("actions") or []),
            states=list(data.get("states") or []),
            permissions=list(data.get("permissions") or []),
        )


@dataclass
class ReportInfo:
    """Indexed Frappe Report definition."""

    name: str
    report_type: str | None
    module: str
    app_name: str
    dir_path: str
    json_path: str = ""
    is_standard: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ReportInfo":
        allowed = {f.name for f in fields(cls)}
        filtered = {k: v for k, v in data.items() if k in allowed}
        return cls(**filtered)


@dataclass
class ModuleInfo:
    """Indexed Frappe Module container."""

    name: str
    app_name: str
    path: str
    doctypes: dict[str, DocTypeSchema] = field(default_factory=dict)
    reports: dict[str, ReportInfo] = field(default_factory=dict)


@dataclass
class AppInfo:
    """Indexed Frappe App container."""

    name: str
    version: str | None
    path: str
    modules: dict[str, ModuleInfo] = field(default_factory=dict)


@dataclass(frozen=True)
class LiveBuffer:
    """Unsaved in-memory editor document overlay."""

    path: str
    uri: str
    language_id: str
    text: str
    version: int | None = None


@dataclass(frozen=True)
class PythonSymbolNode:
    """Indexed Python function, class, or method inside the bench Python tree."""

    name: str
    qualname: str
    dotted_path: str
    kind: Literal["function", "class", "method"]
    app_name: str
    file_path: str
    line: int
    params: tuple[dict[str, Any], ...] = ()
    bases: tuple[str, ...] = ()
    is_whitelisted: bool = False
    allow_guest: bool = False
    docstring: str | None = None


@dataclass
class PythonTreeNode:
    """Hierarchical node in the bench Python package/module/symbol tree."""

    name: str
    dotted_path: str
    kind: Literal["package", "module"]
    app_name: str
    file_path: str | None = None
    children: dict[str, "PythonTreeNode"] = field(default_factory=dict)
    symbols: dict[str, PythonSymbolNode] = field(default_factory=dict)


@dataclass
class BenchSnapshot:
    """Immutable-by-convention bench snapshot swapped atomically on updates."""

    discovery: BenchDiscovery
    apps: dict[str, AppInfo]
    doctypes: dict[str, DocTypeSchema]
    doctype_lookup: dict[str, str]
    file_index: dict[str, tuple[str, str]] = field(default_factory=dict)
    file_payloads: dict[str, dict[str, Any]] = field(default_factory=dict)
    python_tree: dict[str, PythonTreeNode] = field(default_factory=dict)
    python_modules: dict[str, PythonTreeNode] = field(default_factory=dict)
    discovered_hooks: frozenset[str] = field(default_factory=frozenset)
    traced_hooks: dict[str, "TracedHookInfo"] = field(default_factory=dict)
    app_assets: dict[str, tuple[str, ...]] = field(default_factory=dict)
    dto_revision: int = 0
    customization_revision: int = 0
    hooks_revision: int = 0
    buffer_revision: int = 0
    known_hook_names: frozenset[str] = field(default_factory=frozenset)
    endpoints: tuple["WhitelistedApiInfo", ...] = ()
    endpoints_by_file: dict[str, tuple["WhitelistedApiInfo", ...]] = field(default_factory=dict)
    hook_traces: "HookTraceIndex | None" = None
    app_ranks: dict[str, int] = field(default_factory=dict)
    app_kinds: dict[str, str] = field(default_factory=dict)
    merged_hooks: "MergedHooks | None" = None
    hooks_summary: dict[str, Any] = field(default_factory=dict)
    hooks_signature: str = ""
    hook_names_signature: str = ""
    editor_schemas: "EditorSchemas | None" = None
    override_doctypes_by_module: dict[str, frozenset[str]] = field(default_factory=dict)
    customization_files: dict[str, tuple[str, str]] = field(default_factory=dict)
    bindings_by_module: dict[str, tuple[dict[str, str], dict[str, str]]] = field(default_factory=dict)
    symbol_revision: int = 0
    source_index_ready: bool = True
    symbols: dict[str, PythonSymbolNode] = field(default_factory=dict)
    reports: dict[str, ReportInfo] = field(default_factory=dict)
    doctype_search: TextIndex | None = None
    single_doctype_search: TextIndex | None = None
    report_search: TextIndex | None = None
    endpoint_search: TextIndex | None = None
    hook_search: TextIndex | None = None
    symbol_search: NameIndex | None = None

    def get_doctype(self, name: str) -> DocTypeSchema | None:
        return self.doctypes.get(name) or self.doctypes.get(self.doctype_lookup.get(name.strip().lower(), ""))

    def get_hook(self, name: str) -> "TracedHookInfo | None":
        return self.traced_hooks.get(name)

    def is_known_hook(self, name: str) -> bool:
        return name in self.known_hook_names

    def get_python_module(self, dotted_path: str) -> PythonTreeNode | None:
        return self.python_modules.get(dotted_path)

    def get_symbol(self, dotted_path: str) -> PythonSymbolNode | None:
        return self.symbols.get(dotted_path)

    def get_file_info(self, path: str) -> tuple[str, str] | None:
        return self.file_index.get(path)

    def get_report(self, name: str) -> ReportInfo | None:
        return self.reports.get(name)


# ---------------------------------------------------------------------------
# Phase 2: Static Python, JS, and hooks.py analysis models
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SyntaxErrorInfo:
    """Syntax or delimiter error captured without aborting analysis."""

    line: int
    col: int
    end_line: int
    end_col: int
    message: str


@dataclass(frozen=True)
class ParamInfo:
    """Extracted Python function parameter signature element."""

    name: str
    annotation: str | None = None
    default: str | None = None
    kind: Literal["positional", "vararg", "kwarg"] = "positional"


@dataclass
class FunctionSymbol:
    """Extracted Python function or method symbol."""

    name: str
    qualname: str
    file_path: str
    line: int
    col: int
    end_line: int
    end_col: int
    params: list[ParamInfo] = field(default_factory=list)
    return_annotation: str | None = None
    docstring: str | None = None
    decorators: list[str] = field(default_factory=list)
    is_whitelisted: bool = False
    allow_guest: bool = False
    has_syntax_error: bool = False
    calls_db_commit: list[int] = field(default_factory=list)


@dataclass
class ClassSymbol:
    """Extracted Python class symbol."""

    name: str
    file_path: str
    line: int
    col: int
    end_line: int
    end_col: int
    bases: list[str] = field(default_factory=list)
    decorators: list[str] = field(default_factory=list)
    methods: list[FunctionSymbol] = field(default_factory=list)
    has_syntax_error: bool = False


@dataclass(frozen=True)
class FrappeCallSite:
    """Captured Frappe framework API call site in Python or JS."""

    callee: str
    file_path: str
    line: int
    col: int
    end_line: int
    end_col: int
    doctype_arg: str | None = None
    doctype_is_dynamic: bool = False
    field_args: tuple[str, ...] = ()
    raw_kwargs: dict[str, str] = field(default_factory=dict)
    sql_arg_is_unsafe: bool = False
    sql_arg_raw: str | None = None
    is_incomplete: bool = False
    callable_arg: str | None = None
    filter_field_targets: tuple[tuple[str | None, str], ...] = ()
    in_loop: bool = False
    is_dict_doc: bool = False
    passed_kwarg_names: tuple[str, ...] = ()
    positional_count: int = 0
    hook_arg: str | None = None
    secondary_doctypes: tuple[str, ...] = ()
    is_doc_method: bool = False
    doc_method_name: str | None = None
    table_field_args: tuple[str, ...] = ()
    child_field_targets: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class HookCallSite:
    """Direct or indirect frappe.get_hooks() call site extracted from Python CST."""

    hook_name: str
    file_path: str
    line: int
    col: int
    end_line: int
    end_col: int
    access_kind: Literal[
        "direct",
        "chained_get",
        "subscript",
        "membership",
        "var_alias",
        "loop",
        "wrapper",
        "app_hooks",
        "getattr",
    ] = "direct"
    symbol: str | None = None
    doctypes: tuple[str, ...] = ()
    default_raw: str | None = None
    inferred_type: str | None = None
    app_name_arg: str | None = None
    call_expr: str = ""


@dataclass(frozen=True)
class HookWrapperSpec:
    """Function forwarding one parameter into frappe.get_hooks()."""

    qualname: str
    param_index: int
    param_name: str
    line: int


@dataclass(frozen=True)
class TracedHookCallSite:
    """Bench-indexed frappe.get_hooks() call site with app classification."""

    hook_name: str
    app_name: str
    app_kind: Literal["installed", "custom"]
    module: str
    symbol: str | None
    file_path: str
    line: int
    col: int
    access_kind: str = "direct"
    doctypes: tuple[str, ...] = ()
    default_raw: str | None = None
    inferred_type: str | None = None
    app_name_arg: str | None = None
    call_expr: str = ""


@dataclass(frozen=True)
class HookRegistrationUsage:
    """Single hooks.py registration/usage of a hook in an installed or custom app."""

    hook_name: str
    app_name: str
    app_kind: Literal["installed", "custom"]
    file_path: str
    line: int
    doctypes: tuple[str, ...] = ()
    targets: tuple[str, ...] = ()


@dataclass(frozen=True)
class TracedHookInfo:
    """Aggregated hook trace across get_hooks() call sites and hooks.py registrations."""

    name: str
    inferred_type: str | None = None
    doctypes: tuple[str, ...] = ()
    installed_call_sites: tuple[TracedHookCallSite, ...] = ()
    custom_call_sites: tuple[TracedHookCallSite, ...] = ()
    installed_usages: tuple[HookRegistrationUsage, ...] = ()
    custom_usages: tuple[HookRegistrationUsage, ...] = ()

    @cached_property
    def call_sites(self) -> tuple[TracedHookCallSite, ...]:
        return self.installed_call_sites + self.custom_call_sites

    @cached_property
    def usages(self) -> tuple[HookRegistrationUsage, ...]:
        return self.installed_usages + self.custom_usages

    @cached_property
    def installed_apps(self) -> tuple[str, ...]:
        seen = dict.fromkeys(
            [s.app_name for s in self.installed_call_sites]
            + [u.app_name for u in self.installed_usages]
        )
        return tuple(seen.keys())

    @cached_property
    def custom_apps(self) -> tuple[str, ...]:
        seen = dict.fromkeys(
            [s.app_name for s in self.custom_call_sites]
            + [u.app_name for u in self.custom_usages]
        )
        return tuple(seen.keys())

    @cached_property
    def apps(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys([*self.installed_apps, *self.custom_apps]))


@dataclass
class PythonFileAnalysis:
    """Result of single-pass error-tolerant parso analysis."""

    file_path: str
    wrapper_candidates: list[dict[str, Any]] = field(default_factory=list)
    syntax_errors: list[SyntaxErrorInfo] = field(default_factory=list)
    imports: dict[str, str] = field(default_factory=dict)
    classes: list[ClassSymbol] = field(default_factory=list)
    functions: list[FunctionSymbol] = field(default_factory=list)
    module_vars: dict[str, tuple[int, str, Any]] = field(default_factory=dict)
    frappe_calls: list[FrappeCallSite] = field(default_factory=list)
    hook_calls: list[HookCallSite] = field(default_factory=list)
    hook_wrappers: list[HookWrapperSpec] = field(default_factory=list)


@dataclass(frozen=True)
class JSFormRegistration:
    """Extracted frappe.ui.form.on('DocType', ...) registration."""

    doctype: str
    line: int
    col: int
    end_line: int
    end_col: int
    body_start_line: int = 0
    body_start_col: int = 0
    body_end_line: int = 0
    body_end_col: int = 0


@dataclass(frozen=True)
class WhitelistedApiInfo:
    """Indexed @frappe.whitelist() endpoint metadata."""

    dotted_path: str
    app_name: str
    file_path: str
    line: int
    params: tuple[dict[str, Any], ...] = ()
    allow_guest: bool = False
    docstring: str | None = None


@dataclass
class JSFileAnalysis:
    """Result of error-tolerant pure-Python JS client script scan."""

    file_path: str
    syntax_errors: list[SyntaxErrorInfo] = field(default_factory=list)
    form_handlers: list[JSFormRegistration] = field(default_factory=list)
    calls: list[FrappeCallSite] = field(default_factory=list)
    cur_frm_usages: list[tuple[int, int]] = field(default_factory=list)


@dataclass(frozen=True)
class OpaqueHookValue:
    """Sentinel emitted when hooks.py uses dynamic expressions beyond static budgets."""

    app_name: str
    hook_name: str
    file_path: str
    line: int
    raw_expr: str


@dataclass(frozen=True)
class HookEntry:
    """Single resolved hook declaration with app provenance."""

    app_name: str
    target: str
    file_path: str
    line: int


@dataclass
class OverrideChain:
    """Ordered override history across installed apps plus effective winner."""

    key: str
    entries: list[HookEntry] = field(default_factory=list)

    @property
    def effective_winner(self) -> HookEntry | None:
        return self.entries[-1] if self.entries else None


@dataclass
class MergedHooks:
    """Unified cross-app hooks registry ordered by sites/apps.txt."""

    doc_events: dict[str, dict[str, list[HookEntry]]] = field(default_factory=dict)
    override_doctype_class: dict[str, OverrideChain] = field(default_factory=dict)
    override_whitelisted_methods: dict[str, OverrideChain] = field(default_factory=dict)
    doctype_js: dict[str, list[HookEntry]] = field(default_factory=dict)
    doctype_list_js: dict[str, list[HookEntry]] = field(default_factory=dict)
    doctype_tree_js: dict[str, list[HookEntry]] = field(default_factory=dict)
    doctype_calendar_js: dict[str, list[HookEntry]] = field(default_factory=dict)
    fixtures: list[dict[str, Any]] = field(default_factory=list)
    scheduler_events: dict[str, list[HookEntry]] = field(default_factory=dict)
    permission_query_conditions: dict[str, list[HookEntry]] = field(default_factory=dict)
    has_permission: dict[str, list[HookEntry]] = field(default_factory=dict)
    opaque_hooks: list[OpaqueHookValue] = field(default_factory=list)
    evaluated_files: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Phase 3: Effective schema & deterministic validation models
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class PropertyOverride:
    """Provenance record for a Property Setter mutation."""

    app_name: str
    field_name: str | None
    property_name: str
    old_value: Any
    new_value: Any


@dataclass
class EffectiveDocType:
    """Merged base DocType + fixture Custom Fields + Property Setters + behavioral surface."""

    name: str
    app_name: str
    module: str
    schema_scope: str = "static_workspace_and_fixtures"
    description: str | None = None
    issingle: bool = False
    istable: bool = False
    is_submittable: bool = False
    is_tree: bool = False
    autoname: str | None = None
    track_changes: bool = False
    fields: dict[str, DocTypeField] = field(default_factory=dict)
    property_overrides: list[PropertyOverride] = field(default_factory=list)
    child_tables: dict[str, "EffectiveDocType"] = field(default_factory=dict)
    controller_methods: list[dict[str, Any]] = field(default_factory=list)
    override_methods: list[dict[str, Any]] = field(default_factory=list)
    doc_events: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    client_scripts: list[dict[str, Any]] = field(default_factory=list)
    links: list[dict[str, Any]] = field(default_factory=list)
    permissions: list[dict[str, Any]] = field(default_factory=list)


@dataclass(frozen=True)
class DiagnosticItem:
    """Standardized deterministic validation diagnostic."""

    rule_id: str
    severity: Literal["error", "warning", "info"]
    file: str
    line: int
    col: int
    end_line: int
    end_col: int
    message: str
    suggested_fix: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)



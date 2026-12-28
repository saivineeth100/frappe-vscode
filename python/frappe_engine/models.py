"""Pure-Python data models for the headless Frappe engine."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
from enum import Enum, StrEnum
from functools import cached_property
import hashlib
import json
import struct
from typing import TYPE_CHECKING, Any, Literal

if TYPE_CHECKING:
    from .hook_index import HookTraceIndex
    from .schema_index import EditorSchemas


def scrub(txt: str) -> str:
    """Return a Frappe-compatible snake_case identifier without importing frappe."""
    return str(txt).replace(" ", "_").replace("-", "_").lower()


class DocTypeUsageRole(StrEnum):
    """Normalized non-hook DocType reference role stored in `references_and_relations`."""

    PY_CALL = "py_call"
    JS_CALL = "js_call"
    SCHEMA_REF = "schema_ref"
    CUSTOM_REF = "custom_ref"
    REPORT_REF = "report_ref"


class RefTargetKind(StrEnum):
    """Normalized target kinds stored in `references_and_relations`."""

    DOCTYPE = "doctype"
    FIELD = "field"
    API = "api"
    ENDPOINT = "endpoint"
    CALLABLE = "callable"
    ROUTE = "route"
    ASSET = "asset"
    ROLE = "role"
    PRINT_FORMAT = "print_format"
    CONTROLLER_PY = "controller_py"
    CONTROLLER_JS = "controller_js"
    TEST_PY = "test_py"
    MODULE = "module"


class RefCertainty(StrEnum):
    """Resolution confidence for stored `references_and_relations` edges."""

    EXACT = "exact"
    INFERRED = "inferred"
    UNCERTAIN = "uncertain"


class RefRole(StrEnum):
    """Normalized relationship roles stored in `references_and_relations`."""

    PY_CALL = "py_call"
    JS_CALL = "js_call"
    SCHEMA_REF = "schema_ref"
    CUSTOM_REF = "custom_ref"
    REPORT_REF = "report_ref"
    API_CALL = "api_call"
    FIELD_REF = "field_ref"
    RPC_CALL = "rpc_call"
    ROUTE_REF = "route_ref"
    ASSET_REF = "asset_ref"
    ROLE_REF = "role_ref"
    PRINT_FORMAT_REF = "print_format_ref"
    CONTROLLER_LINK = "controller_link"
    CONTROLLER_OVERRIDE = "controller_override"
    CONTROLLER_EXTEND = "controller_extend"
    DOC_EVENT_LINK = "doc_event_link"
    DOCTYPE_JS_LINK = "doctype_js_link"
    TEST_LINK = "test_link"
    DESKTOP_ENTRY = "desktop_entry"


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
    ref_doctype: str | None = None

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
class WorkspaceState:
    """Immutable-by-convention workspace state swapped atomically on updates."""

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


@dataclass(frozen=True, slots=True)
class RuntimeField:
    """Transient attribute accepted by a DocType controller's ``__init__``."""

    fieldname: str
    source: Literal["init_self_get", "init_kwargs"] = "init_self_get"
    file_path: str | None = None
    line: int | None = None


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
    runtime_fields: list[RuntimeField] = field(default_factory=list)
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
    role_arg: str | None = None
    print_format_arg: str | None = None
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
    field_spans: tuple[tuple[str, int, int, int, int], ...] = ()
    filter_field_spans: tuple[tuple[str | None, str, int, int, int, int], ...] = ()
    child_field_spans: tuple[tuple[str, str, int, int, int, int], ...] = ()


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
    extend_doctype_class: dict[str, list[HookEntry]] = field(default_factory=dict)
    override_whitelisted_methods: dict[str, OverrideChain] = field(default_factory=dict)
    workflow: dict[str, list[HookEntry]] = field(default_factory=dict)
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
    runtime_fields: dict[str, RuntimeField] = field(default_factory=dict)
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


# ---------------------------------------------------------------------------
# C04: Domain-separated digests & immutable source revision/identity contracts
# ---------------------------------------------------------------------------

Digest = str

DOMAIN_SOURCE_BYTES = "frappe.source.bytes.v1"
DOMAIN_SOURCE_TEXT = "frappe.source.text.v1"
DOMAIN_CONTEXT = "frappe.context.v1"
DOMAIN_DEPENDENCY = "frappe.dependency.v1"
DOMAIN_POLICY = "frappe.policy.v1"
DOMAIN_CACHE = "frappe.cache.v1"

NewlineKind = Literal["lf", "crlf", "cr", "mixed", "none"]
SourceOrigin = Literal["disk", "live_editor", "snippet", "candidate"]

_VALID_NEWLINE_KINDS = frozenset({"lf", "crlf", "cr", "mixed", "none"})
_VALID_ORIGINS = frozenset({"disk", "live_editor", "snippet", "candidate"})


class SourceLanguage(str, Enum):
    """Canonical static-analysis source classification (never raw extension alone)."""

    PYTHON = "python"
    JAVASCRIPT = "javascript"
    JSON = "json"
    PATCHES = "patches"


def _normalize_canonical_value(value: Any) -> Any:
    """Validate and convert *value* into a strict canonical JSON structure.

    Rejects floats (including NaN/Infinity) and arbitrary objects to prevent
    nondeterministic digest serialization.
    """
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, float):
        raise TypeError("Floats are forbidden in canonical structured digests")
    if isinstance(value, (list, tuple)):
        return [_normalize_canonical_value(item) for item in value]
    if isinstance(value, dict):
        normalized: dict[str, Any] = {}
        for k, v in value.items():
            if not isinstance(k, str):
                raise TypeError(f"Canonical JSON keys must be str, got {type(k).__name__}")
            normalized[k] = _normalize_canonical_value(v)
        return normalized
    if isinstance(value, (set, frozenset)):
        encoded_items = [
            (canonical_json_bytes(item), _normalize_canonical_value(item)) for item in value
        ]
        encoded_items.sort(key=lambda pair: pair[0])
        return [item for _, item in encoded_items]
    raise TypeError(f"Unsupported type for canonical structured digest: {type(value).__name__}")


def canonical_json_bytes(value: Any) -> bytes:
    """Serialize *value* to canonical compact UTF-8 JSON bytes with sorted keys."""
    normalized = _normalize_canonical_value(value)
    return json.dumps(
        normalized,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def domain_digest_bytes(domain: str, payload: bytes) -> Digest:
    """Return lowercase 64-hex SHA-256 over length-delimited ``(domain, payload)``."""
    domain_bytes = domain.encode("utf-8")
    hasher = hashlib.sha256()
    hasher.update(struct.pack(">Q", len(domain_bytes)))
    hasher.update(domain_bytes)
    hasher.update(struct.pack(">Q", len(payload)))
    hasher.update(payload)
    return hasher.hexdigest()


def digest_source_bytes(raw_bytes: bytes) -> Digest:
    """Return the domain-separated SHA-256 digest of exact raw source bytes."""
    return domain_digest_bytes(DOMAIN_SOURCE_BYTES, raw_bytes)


def digest_source_text(text: str) -> Digest:
    """Return the domain-separated SHA-256 digest of exact UTF-8 source text."""
    return domain_digest_bytes(DOMAIN_SOURCE_TEXT, text.encode("utf-8", errors="strict"))


def domain_digest_structured(domain: str, value: Any) -> Digest:
    """Return the domain-separated SHA-256 digest of a canonical structured value."""
    return domain_digest_bytes(domain, canonical_json_bytes(value))


@dataclass(frozen=True, slots=True)
class DiskRevision:
    """Immutable identity for an authorized regular file read from disk."""

    canonical_path: str
    dev: int | None
    ino: int | None
    mtime_ns: int
    size_bytes: int
    byte_digest: Digest
    text_digest: Digest
    encoding: str = "utf-8"
    newline_kind: NewlineKind = "none"

    def __post_init__(self) -> None:
        if (self.dev is None) != (self.ino is None):
            raise ValueError("DiskRevision dev and ino must either both be set or both be None")
        if self.size_bytes < 0:
            raise ValueError(f"size_bytes must be >= 0, got {self.size_bytes}")
        if self.newline_kind not in _VALID_NEWLINE_KINDS:
            raise ValueError(f"Invalid newline_kind: {self.newline_kind!r}")

    @property
    def kind(self) -> Literal["disk"]:
        return "disk"

    @property
    def file_identity(self) -> tuple[int, int] | None:
        """Return ``(dev, ino)`` when available, otherwise ``None``."""
        if self.dev is None or self.ino is None:
            return None
        return (self.dev, self.ino)


@dataclass(frozen=True, slots=True)
class BufferRevision:
    """Immutable identity for an authoritative live editor buffer.

    ``document_instance`` advances on every close/reopen within an engine epoch
    so equal text or matching editor versions never alias across lifecycles.
    """

    document_instance: int
    editor_version: int | None
    change_generation: int
    text_digest: Digest

    @property
    def kind(self) -> Literal["buffer"]:
        return "buffer"


@dataclass(frozen=True, slots=True)
class SnippetRevision:
    """Immutable identity for an explicit inline analysis snippet."""

    request_nonce: str
    text_digest: Digest

    @property
    def kind(self) -> Literal["snippet"]:
        return "snippet"


@dataclass(frozen=True, slots=True)
class AbsenceProof:
    """Immutable proof that a target path was absent under an authorized parent."""

    canonical_path: str
    parent_identity: tuple[int, int] | None
    observed_generation: int

    @property
    def kind(self) -> Literal["absent"]:
        return "absent"


@dataclass(frozen=True, slots=True)
class HostConfigRevision:
    """Immutable edit-precondition identity for trusted host configuration."""

    scope: str
    raw_digest: Digest
    ack_generation: int

    @property
    def kind(self) -> Literal["host_config"]:
        return "host_config"


@dataclass(frozen=True, slots=True)
class CandidateRevision:
    """Immutable request-local prospective overlay identity (never persisted)."""

    overlay_nonce: str
    base_revision: DiskRevision | BufferRevision | AbsenceProof
    text_digest: Digest

    @property
    def kind(self) -> Literal["candidate"]:
        return "candidate"


SourceRevision = DiskRevision | BufferRevision | SnippetRevision | CandidateRevision
RawRevision = DiskRevision | BufferRevision | HostConfigRevision | AbsenceProof


@dataclass(frozen=True, slots=True)
class AnalysisSource:
    """Request-local captured source pairing exact text with its typed revision."""

    canonical_path: str | None
    origin: SourceOrigin
    language: SourceLanguage
    text: str
    revision: SourceRevision
    source_generation: int

    def __post_init__(self) -> None:
        if self.origin not in _VALID_ORIGINS:
            raise ValueError(f"Invalid source origin: {self.origin!r}")
        if not isinstance(self.language, SourceLanguage):
            raise ValueError(f"language must be SourceLanguage, got {type(self.language).__name__}")
        expected_types: dict[str, type[Any]] = {
            "disk": DiskRevision,
            "live_editor": BufferRevision,
            "snippet": SnippetRevision,
            "candidate": CandidateRevision,
        }
        expected = expected_types[self.origin]
        if not isinstance(self.revision, expected):
            raise ValueError(
                f"origin {self.origin!r} requires {expected.__name__}, got {type(self.revision).__name__}"
            )


@dataclass(frozen=True, slots=True)
class IndexIdentity:
    """Immutable identity token pinned at the start of a coherent index read."""

    bench_identity: Digest
    authorized_roots: tuple[str, ...]
    engine_epoch: int
    store_epoch: int
    index_seq: int
    coverage_generation: int
    overlay_generation: int
    scope_kind: Literal["bench", "site"]
    site_name: str | None
    registry_identity: str
    parser_identity: str
    policy_identity: str



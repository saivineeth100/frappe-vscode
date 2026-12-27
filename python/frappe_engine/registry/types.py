"""Core immutable models, StrEnums, version parser, and delta/patch types for the Frappe registry."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
import re
from typing import Any


# ---------------------------------------------------------------------------
# String Enums (str-compatible for JSON, LSP, and legacy string comparisons)
# ---------------------------------------------------------------------------


class ArgRole(StrEnum):
    """Semantic role of an argument in a Frappe Python, Document, or JS API call."""

    REPORT = "report"
    DOCTYPE = "doctype"
    SINGLE_DOCTYPE = "single_doctype"
    FIELD = "field"
    FIELDS = "fields"
    FILTERS = "filters"
    TABLE_FIELD = "table_field"
    FIELD_VALUE_MAP = "field_value_map"
    CHILD_ROW_DICT = "child_row_dict"
    DOCNAME = "docname"
    CALLABLE = "callable"
    CALLABLE_ARGS = "callable_args"
    DOC_METHOD = "doc_method"
    SQL_QUERY = "sql_query"
    ORDER = "order"
    HOOK_NAME = "hook_name"
    PERMISSION_TYPE = "permission_type"
    QUEUE = "queue"
    PRINT_FORMAT = "print_format"
    DOCFIELD_PROPERTY = "docfield_property"
    ROUTE = "route"


class HookShape(StrEnum):
    """Structural shape of a hooks.py assignment."""

    DOC_EVENTS = "doc_events"
    DOCTYPE_CLASS_MAP = "doctype_class_map"
    DOCTYPE_CALLABLE_MAP = "doctype_callable_map"
    DOCTYPE_ASSET_MAP = "doctype_asset_map"
    WHITELISTED_OVERRIDE_MAP = "whitelisted_override_map"
    SCHEDULER_EVENTS = "scheduler_events"
    FIXTURES = "fixtures"
    CALLABLE = "callable"
    ASSET = "asset"
    DOCTYPE_LIST = "doctype_list"
    METADATA = "metadata"


class CompletionGroup(StrEnum):
    """Routing group used by Python completion handlers."""

    ORM = "orm"
    DOCTYPE = "doctype"
    CALLABLE = "callable"
    NONE = "none"


class JSScope(StrEnum):
    """Logical API namespace for client-side JavaScript calls."""

    FRAPPE = "frappe"
    FRM = "frm"
    MODEL = "model"
    META = "meta"
    ROUTER = "router"
    UI = "ui"


class PermissionType(StrEnum):
    """Standard Frappe document permission types."""

    READ = "read"
    WRITE = "write"
    CREATE = "create"
    DELETE = "delete"
    SUBMIT = "submit"
    CANCEL = "cancel"
    AMEND = "amend"
    PRINT = "print"
    EMAIL = "email"
    REPORT = "report"
    IMPORT = "import"
    EXPORT = "export"
    SHARE = "share"
    SELECT = "select"


class QueueName(StrEnum):
    """Standard Frappe RQ background job queue names."""

    DEFAULT = "default"
    SHORT = "short"
    LONG = "long"


class DocFieldProperty(StrEnum):
    """DocField properties commonly mutated via frm.set_df_property."""

    REQD = "reqd"
    READ_ONLY = "read_only"
    HIDDEN = "hidden"
    OPTIONS = "options"
    LABEL = "label"
    DESCRIPTION = "description"
    DEFAULT = "default"
    DEPENDS_ON = "depends_on"
    MANDATORY_DEPENDS_ON = "mandatory_depends_on"
    READ_ONLY_DEPENDS_ON = "read_only_depends_on"
    IN_LIST_VIEW = "in_list_view"
    BOLD = "bold"
    PRECISION = "precision"
    PERMLEVEL = "permlevel"


# ---------------------------------------------------------------------------
# Version Representation & Parsing
# ---------------------------------------------------------------------------

_VERSION_RE = re.compile(
    r"^\s*(?:version-|v)?(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:[-._]?(.*))?\s*$",
    re.IGNORECASE,
)


@dataclass(frozen=True, order=True)
class FrappeVersion:
    """Parsed semantic version for a Frappe Framework installation."""

    major: int
    minor: int = 0
    patch: int = 0
    prerelease: str | None = field(default=None, compare=False)
    raw: str = field(default="", compare=False)
    is_develop: bool = field(default=False, compare=False)

    def __str__(self) -> str:
        if self.raw:
            return self.raw
        base = f"{self.major}.{self.minor}.{self.patch}"
        return f"{base}-{self.prerelease}" if self.prerelease else base


def parse_frappe_version(
    raw: str | int | tuple[int, ...] | FrappeVersion | None,
) -> FrappeVersion | None:
    """Parse a Frappe version string/int/tuple into a :class:`FrappeVersion`.

    Returns ``None`` for ``None``, empty strings, ``"auto"``, or unparseable values.
    ``"develop"`` returns a ``FrappeVersion`` with ``is_develop=True``.
    """
    if raw is None:
        return None
    if isinstance(raw, FrappeVersion):
        return raw
    if isinstance(raw, int):
        if raw <= 0:
            return None
        return FrappeVersion(major=raw, raw=str(raw))
    if isinstance(raw, tuple):
        if not raw or not all(isinstance(x, int) for x in raw):
            return None
        major = raw[0]
        if major <= 0:
            return None
        minor = raw[1] if len(raw) > 1 else 0
        patch = raw[2] if len(raw) > 2 else 0
        return FrappeVersion(major=major, minor=minor, patch=patch, raw=".".join(str(x) for x in raw))
    if not isinstance(raw, str):
        return None
    cleaned = raw.strip()
    if not cleaned or cleaned.lower() == "auto":
        return None
    if cleaned.lower() in ("develop", "dev", "latest", "main"):
        return FrappeVersion(major=0, raw=cleaned, is_develop=True)
    m = _VERSION_RE.match(cleaned)
    if not m:
        return None
    major = int(m.group(1))
    minor = int(m.group(2)) if m.group(2) is not None else 0
    patch = int(m.group(3)) if m.group(3) is not None else 0
    pre = (m.group(4) or "").strip() or None
    return FrappeVersion(major=major, minor=minor, patch=patch, prerelease=pre, raw=cleaned)


# ---------------------------------------------------------------------------
# Lifecycle Metadata (Deprecations & Removals)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class DeprecationInfo:
    """Deprecation notice attached to a method, kwarg, hook, or event."""

    since: str
    reason: str = ""
    replaced_by: str | None = None

    def applies_to_version(self, target_major: int | None) -> bool:
        """Return True if this deprecation applies to *target_major* (or when version is unknown)."""
        if target_major is None:
            return True
        since_ver = parse_frappe_version(self.since)
        if since_ver is None or since_ver.is_develop:
            return True
        return target_major >= since_ver.major

    def format_message(self, subject: str) -> str:
        parts = [f"{subject} is deprecated since Frappe v{self.since}."]
        if self.reason:
            parts.append(self.reason.rstrip(".") + ".")
        if self.replaced_by:
            parts.append(f"Use `{self.replaced_by}` instead.")
        return " ".join(parts)


@dataclass(frozen=True)
class RemovalInfo:
    """Tombstone metadata for an API/hook/event absent in the resolved version."""

    removed_in: str | None = None
    introduced_in: str | None = None
    reason: str = ""
    replaced_by: str | None = None

    def format_message(self, subject: str, target_major: int) -> str:
        if self.introduced_in:
            msg = (
                f"{subject} is not available in Frappe v{target_major} "
                f"(introduced in v{self.introduced_in})."
            )
        elif self.removed_in:
            msg = f"{subject} was removed in Frappe v{self.removed_in}."
        else:
            msg = f"{subject} is not available in Frappe v{target_major}."
        if self.reason:
            msg += " " + self.reason.rstrip(".") + "."
        if self.replaced_by:
            msg += f" Use `{self.replaced_by}` instead."
        return msg


# ---------------------------------------------------------------------------
# Argument & Method Specifications (Python, Document Instance, JS)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ArgSpec:
    """Declarative mapping of a single semantic argument on a Frappe Python API."""

    role: ArgRole
    pos: int | None = None
    kwargs: tuple[str, ...] = ()
    atom_only_positional: bool = False
    semantic_kind: str = ""
    primary_doctype: bool = True

    def resolve_node(
        self, pos_args: list[Any], kwargs_map: dict[str, Any]
    ) -> Any | None:
        """Resolve the parso CST node for this argument from positional/keyword args."""
        for kw in self.kwargs:
            if kw in kwargs_map:
                return kwargs_map[kw]
        if self.pos is not None and len(pos_args) > self.pos:
            node = pos_args[self.pos]
            if self.atom_only_positional and getattr(node, "type", None) not in ("atom", "name"):
                return None
            return node
        return None

    def matches_cursor(self, arg_index_1based: int, active_kwarg: str | None) -> bool:
        """Return True if a cursor at *(arg_index_1based, active_kwarg)* targets this arg."""
        if active_kwarg is not None:
            return active_kwarg in self.kwargs
        return self.pos is not None and arg_index_1based == self.pos + 1


class _PythonArguments:
    args: tuple[ArgSpec, ...]
    deprecated_kwargs: tuple[tuple[str, DeprecationInfo], ...]

    def has_role(self, role: ArgRole) -> bool:
        return any(a.role == role for a in self.args)

    def resolve_role_node(
        self, role: ArgRole, pos_args: list[Any], kwargs_map: dict[str, Any]
    ) -> Any | None:
        for arg in self.args:
            if arg.role == role and (role != ArgRole.DOCTYPE or arg.primary_doctype):
                node = arg.resolve_node(pos_args, kwargs_map)
                if node is not None:
                    return node
        if role == ArgRole.DOCTYPE:
            for arg in self.args:
                if arg.role == ArgRole.SINGLE_DOCTYPE:
                    node = arg.resolve_node(pos_args, kwargs_map)
                    if node is not None:
                        return node
        return None

    def deprecated_kwargs_map(self) -> dict[str, DeprecationInfo]:
        return dict(self.deprecated_kwargs)

    def role_at_cursor(
        self,
        arg_index_1based: int,
        active_kwarg: str | None,
        *,
        in_fields_list: bool = False,
    ) -> ArgRole | None:
        if in_fields_list and (self.has_role(ArgRole.FIELDS) or self.has_role(ArgRole.FIELD)):
            return ArgRole.FIELDS
        for arg in self.args:
            if arg.matches_cursor(arg_index_1based, active_kwarg):
                return arg.role
        return None


@dataclass(frozen=True)
class MethodSpec(_PythonArguments):
    """Declarative metadata and argument map for a tracked Frappe Python API call."""

    name: str
    args: tuple[ArgSpec, ...] = ()
    kwargs: tuple[str, ...] = ()
    returns_doc: bool = False
    allows_dict_doc: bool = False
    n_plus_one_in_loop: bool = False
    require_whitelist: bool = False
    framework_kwargs: frozenset[str] = frozenset()
    is_commit: bool = False
    completion_group: CompletionGroup = CompletionGroup.NONE
    summary: str = ""
    signature: str = ""
    return_type: str = ""
    source_ref: str = ""
    deprecated_kwargs: tuple[tuple[str, DeprecationInfo], ...] = ()
    deprecation: DeprecationInfo | None = None
    since: str | None = None
    track_call_sites: bool = True
    aliases: tuple[str, ...] = ()
    alias_of: str | None = None
    overloads: tuple[str, ...] = ()

    def has_doctype_role(self) -> bool:
        return self.has_role(ArgRole.DOCTYPE) or self.has_role(ArgRole.SINGLE_DOCTYPE)

    def is_single_doctype_only(self) -> bool:
        return self.has_role(ArgRole.SINGLE_DOCTYPE) and not self.has_role(ArgRole.DOCTYPE)

    def args_for_role(self, role: ArgRole) -> tuple[ArgSpec, ...]:
        return tuple(a for a in self.args if a.role == role)


@dataclass(frozen=True)
class DocMethodSpec(_PythonArguments):
    """Declarative specification for a Document instance method (``doc.<method>(...)``)."""

    name: str
    args: tuple[ArgSpec, ...] = ()
    kwargs: tuple[str, ...] = ()
    returns_doc: bool = False
    returns_child_doc: bool = False
    summary: str = ""
    signature: str = ""
    return_type: str = ""
    source_ref: str = ""
    deprecated_kwargs: tuple[tuple[str, DeprecationInfo], ...] = ()
    deprecation: DeprecationInfo | None = None
    since: str | None = None
    aliases: tuple[str, ...] = ()
    alias_of: str | None = None

    def args_for_role(self, role: ArgRole) -> tuple[ArgSpec, ...]:
        return tuple(a for a in self.args if a.role == role)


@dataclass(frozen=True)
class JSArgSpec:
    """Declarative mapping of a positional or options-object argument on a Frappe JS API."""

    role: ArgRole
    pos: int | None = None
    object_prop: str | None = None
    table_arg_pos: int | None = None
    semantic_kind: str = ""


@dataclass(frozen=True)
class JSMethodSpec:
    """Declarative specification for a Frappe client-side JavaScript API call."""

    name: str
    scope: JSScope
    args: tuple[JSArgSpec, ...] = ()
    doctype_from_enclosing_form: bool = False
    doctype_from_dict_prop: str | None = None
    supports_cdt_arg: bool = False
    require_whitelist: bool = False
    is_form_registration: bool = False
    summary: str = ""
    signature: str = ""
    source_ref: str = ""
    deprecation: DeprecationInfo | None = None
    since: str | None = None
    track_call_sites: bool = True
    aliases: tuple[str, ...] = ()
    alias_of: str | None = None
    overloads: tuple[str, ...] = ()

    def has_role(self, role: ArgRole) -> bool:
        return any(a.role == role for a in self.args)

    def has_doctype_role(self) -> bool:
        return self.has_role(ArgRole.DOCTYPE) or self.has_role(ArgRole.SINGLE_DOCTYPE)

    def is_single_doctype_only(self) -> bool:
        return self.has_role(ArgRole.SINGLE_DOCTYPE) and not self.has_role(ArgRole.DOCTYPE)


# ---------------------------------------------------------------------------
# Hooks & Lifecycle Event Specifications
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class HookSpec:
    """Declarative specification for a Frappe hooks.py entry."""

    name: str
    shape: HookShape
    description: str = ""
    tracked_by_evaluator: bool = False
    snippet: str | None = None
    since: str | None = None
    deprecation: DeprecationInfo | None = None


@dataclass(frozen=True)
class EventSpec:
    """Declarative specification for a doc_events, scheduler_events, or JS lifecycle event."""

    name: str
    description: str = ""
    is_controller_lifecycle: bool = False
    since: str | None = None
    deprecation: DeprecationInfo | None = None


# ---------------------------------------------------------------------------
# Declarative Version Patch & Delta Models (Bidirectional: prev & next)
# ---------------------------------------------------------------------------


class _UnsetType:
    """Sentinel indicating a patch field should retain its existing value."""

    def __repr__(self) -> str:
        return "UNSET"


UNSET: Any = _UnsetType()


@dataclass(frozen=True)
class MethodPatch:
    """Incremental field-level modification applied to an existing :class:`MethodSpec`."""

    args_replace: tuple[ArgSpec, ...] | None = None
    args_add: tuple[ArgSpec, ...] = ()
    args_remove_roles: frozenset[ArgRole] = frozenset()
    args_remove_kwargs: frozenset[str] = frozenset()
    kwargs_add: tuple[str, ...] = ()
    kwargs_remove: frozenset[str] = frozenset()
    framework_kwargs_add: frozenset[str] = frozenset()
    framework_kwargs_remove: frozenset[str] = frozenset()
    deprecated_kwargs_add: tuple[tuple[str, DeprecationInfo], ...] = ()
    deprecated_kwargs_remove: frozenset[str] = frozenset()
    returns_doc: bool | _UnsetType = UNSET
    allows_dict_doc: bool | _UnsetType = UNSET
    n_plus_one_in_loop: bool | _UnsetType = UNSET
    require_whitelist: bool | _UnsetType = UNSET
    is_commit: bool | _UnsetType = UNSET
    completion_group: CompletionGroup | _UnsetType = UNSET
    summary: str | _UnsetType = UNSET
    signature: str | _UnsetType = UNSET
    return_type: str | _UnsetType = UNSET
    source_ref: str | _UnsetType = UNSET
    deprecation: DeprecationInfo | None | _UnsetType = UNSET
    since: str | None | _UnsetType = UNSET
    track_call_sites: bool | _UnsetType = UNSET
    aliases_add: tuple[str, ...] = ()
    aliases_remove: frozenset[str] = frozenset()
    propagate_to_aliases: bool = True
    overloads: tuple[str, ...] | _UnsetType = UNSET


@dataclass(frozen=True)
class DocMethodPatch:
    """Incremental modification applied to an existing :class:`DocMethodSpec`."""

    args_replace: tuple[ArgSpec, ...] | None = None
    args_add: tuple[ArgSpec, ...] = ()
    args_remove_roles: frozenset[ArgRole] = frozenset()
    kwargs_add: tuple[str, ...] = ()
    kwargs_remove: frozenset[str] = frozenset()
    deprecated_kwargs_add: tuple[tuple[str, DeprecationInfo], ...] = ()
    deprecated_kwargs_remove: frozenset[str] = frozenset()
    returns_doc: bool | _UnsetType = UNSET
    returns_child_doc: bool | _UnsetType = UNSET
    summary: str | _UnsetType = UNSET
    signature: str | _UnsetType = UNSET
    return_type: str | _UnsetType = UNSET
    deprecation: DeprecationInfo | None | _UnsetType = UNSET
    since: str | None | _UnsetType = UNSET
    aliases_add: tuple[str, ...] = ()
    aliases_remove: frozenset[str] = frozenset()
    propagate_to_aliases: bool = True


@dataclass(frozen=True)
class JSMethodPatch:
    """Incremental modification applied to an existing :class:`JSMethodSpec`."""

    args_replace: tuple[JSArgSpec, ...] | None = None
    args_add: tuple[JSArgSpec, ...] = ()
    args_remove_roles: frozenset[ArgRole] = frozenset()
    scope: JSScope | _UnsetType = UNSET
    doctype_from_enclosing_form: bool | _UnsetType = UNSET
    doctype_from_dict_prop: str | None | _UnsetType = UNSET
    supports_cdt_arg: bool | _UnsetType = UNSET
    require_whitelist: bool | _UnsetType = UNSET
    summary: str | _UnsetType = UNSET
    signature: str | _UnsetType = UNSET
    deprecation: DeprecationInfo | None | _UnsetType = UNSET
    since: str | None | _UnsetType = UNSET
    track_call_sites: bool | _UnsetType = UNSET
    aliases_add: tuple[str, ...] = ()
    aliases_remove: frozenset[str] = frozenset()
    propagate_to_aliases: bool = True
    overloads: tuple[str, ...] | _UnsetType = UNSET


@dataclass(frozen=True)
class HookPatch:
    """Incremental modification applied to an existing :class:`HookSpec`."""

    shape: HookShape | _UnsetType = UNSET
    description: str | _UnsetType = UNSET
    tracked_by_evaluator: bool | _UnsetType = UNSET
    snippet: str | None | _UnsetType = UNSET
    since: str | None | _UnsetType = UNSET
    deprecation: DeprecationInfo | None | _UnsetType = UNSET


@dataclass(frozen=True)
class EventPatch:
    """Incremental modification applied to an existing :class:`EventSpec`."""

    description: str | _UnsetType = UNSET
    is_controller_lifecycle: bool | _UnsetType = UNSET
    since: str | None | _UnsetType = UNSET
    deprecation: DeprecationInfo | None | _UnsetType = UNSET


@dataclass(frozen=True)
class VersionDelta:
    """Directional transition between two adjacent Frappe major versions.

    Supports both forward hops (e.g. ``from_version=16, to_version=17``) and
    backward hops (e.g. ``from_version=16, to_version=15``).
    """

    from_version: int
    to_version: int
    description: str = ""

    # Python API methods
    py_methods_add: tuple[MethodSpec, ...] = ()
    py_methods_remove: dict[str, RemovalInfo] = field(default_factory=dict)
    py_methods_modify: dict[str, MethodPatch] = field(default_factory=dict)

    # Document instance (doc.*) methods
    doc_methods_add: tuple[DocMethodSpec, ...] = ()
    doc_methods_remove: dict[str, RemovalInfo] = field(default_factory=dict)
    doc_methods_modify: dict[str, DocMethodPatch] = field(default_factory=dict)

    # JavaScript client API methods
    js_methods_add: tuple[JSMethodSpec, ...] = ()
    js_methods_remove: dict[str, RemovalInfo] = field(default_factory=dict)
    js_methods_modify: dict[str, JSMethodPatch] = field(default_factory=dict)

    # hooks.py specifications
    hooks_add: tuple[HookSpec, ...] = ()
    hooks_remove: dict[str, RemovalInfo] = field(default_factory=dict)
    hooks_modify: dict[str, HookPatch] = field(default_factory=dict)

    # Lifecycle & scheduler events
    doc_events_add: tuple[EventSpec, ...] = ()
    doc_events_remove: dict[str, RemovalInfo] = field(default_factory=dict)
    doc_events_modify: dict[str, EventPatch] = field(default_factory=dict)

    scheduler_events_add: tuple[EventSpec, ...] = ()
    scheduler_events_remove: dict[str, RemovalInfo] = field(default_factory=dict)
    scheduler_events_modify: dict[str, EventPatch] = field(default_factory=dict)

    js_hooks_add: tuple[EventSpec, ...] = ()
    js_hooks_remove: dict[str, RemovalInfo] = field(default_factory=dict)
    js_hooks_modify: dict[str, EventPatch] = field(default_factory=dict)

    # Kwarg completion metadata & behavioral flags
    kwargs_meta_add: dict[str, dict[str, Any]] = field(default_factory=dict)
    kwargs_meta_remove: frozenset[str] = frozenset()
    flags: dict[str, Any] = field(default_factory=dict)

    # Core internal non-DocType tables (e.g. Series, Sessions, Singles)
    builtin_tables_add: frozenset[str] = frozenset()
    builtin_tables_remove: frozenset[str] = frozenset()

"""Single source of truth for Frappe API method specs, hooks, lifecycle events, and constants."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

# ---------------------------------------------------------------------------
# Standard / Layout DocType Fields
# ---------------------------------------------------------------------------

LAYOUT_FIELD_TYPES: frozenset[str] = frozenset(
    {"Section Break", "Tab Break", "Column Break", "Fold"}
)

BASE_DOC_FIELDS: tuple[str, ...] = (
    "name",
    "owner",
    "creation",
    "modified",
    "modified_by",
    "docstatus",
    "idx",
)

STANDARD_DOC_FIELDS: frozenset[str] = frozenset(
    {
        *BASE_DOC_FIELDS,
        "_user_tags",
        "_comments",
        "_assign",
        "_liked_by",
    }
)

CHILD_DOC_FIELDS: frozenset[str] = frozenset({"parent", "parentfield", "parenttype"})
TREE_DOC_FIELDS: frozenset[str] = frozenset({"lft", "rgt", "old_parent"})

# ---------------------------------------------------------------------------
# Document Lifecycle Methods & Events (Python + JS)
# ---------------------------------------------------------------------------

DOC_EVENT_SPECS: tuple[tuple[str, str], ...] = (
    ("*", "Wildcard event matching all document lifecycle events"),
    ("before_insert", "Runs before a new document is inserted into the database"),
    ("after_insert", "Runs after a new document is inserted into the database"),
    ("before_naming", "Runs before document naming / autoname"),
    ("autoname", "Custom naming handler for the document"),
    ("before_validate", "Runs immediately before validate()"),
    ("validate", "Runs before insert/save to validate document state"),
    ("before_save", "Runs before saving a document (after validate)"),
    ("after_save", "Runs after a document is saved"),
    ("on_update", "Runs after document changes are saved to the database"),
    ("on_change", "Runs whenever a document changes (insert, update, submit, cancel)"),
    ("before_submit", "Runs before submitting a submittable document"),
    ("on_submit", "Runs after a submittable document is submitted"),
    ("before_cancel", "Runs before cancelling a submitted document"),
    ("on_cancel", "Runs after a submitted document is cancelled"),
    ("before_update_after_submit", "Runs before updating an already-submitted document"),
    ("on_update_after_submit", "Runs after updating an already-submitted document"),
    ("before_discard", "Runs before discarding a draft document"),
    ("on_discard", "Runs after discarding a draft document"),
    ("on_trash", "Runs before a document is deleted"),
    ("after_delete", "Runs after a document has been deleted"),
    ("before_rename", "Runs before a document is renamed"),
    ("after_rename", "Runs after a document is renamed"),
    ("before_print", "Runs before rendering a print format for the document"),
    ("on_payment_authorized", "Runs when a payment gateway authorizes payment"),
    ("on_doctype_update", "Runs after DocType schema migration / sync"),
)

DOC_EVENT_NAMES: frozenset[str] = frozenset(name for name, _ in DOC_EVENT_SPECS)

# Controller lifecycle methods (excludes wildcard "*")
LIFECYCLE_METHOD_NAMES: frozenset[str] = frozenset(
    {
        "before_insert",
        "after_insert",
        "before_naming",
        "autoname",
        "before_validate",
        "validate",
        "before_save",
        "on_update",
        "on_change",
        "before_submit",
        "on_submit",
        "before_cancel",
        "on_cancel",
        "before_update_after_submit",
        "on_update_after_submit",
        "before_discard",
        "on_discard",
        "on_trash",
        "after_delete",
        "before_rename",
        "after_rename",
    }
)

SCHEDULER_EVENT_SPECS: tuple[tuple[str, str], ...] = (
    ("all", "Runs on every scheduler tick (default every few minutes)"),
    ("hourly", "Runs once every hour on the short queue"),
    ("hourly_long", "Runs once every hour on the long queue"),
    ("daily", "Runs once every day on the short queue"),
    ("daily_long", "Runs once every day on the long queue"),
    ("weekly", "Runs once every week on the short queue"),
    ("weekly_long", "Runs once every week on the long queue"),
    ("monthly", "Runs once every month on the short queue"),
    ("monthly_long", "Runs once every month on the long queue"),
    ("yearly", "Runs once every year"),
    ("cron", "Cron-expression keyed dictionary of scheduled callables"),
)

SCHEDULER_EVENT_NAMES: frozenset[str] = frozenset(name for name, _ in SCHEDULER_EVENT_SPECS)

# ---------------------------------------------------------------------------
# JavaScript Client Script Constants
# ---------------------------------------------------------------------------

JS_LIFECYCLE_HOOKS: tuple[tuple[str, str], ...] = (
    ("setup", "Runs once when the form is first initialized"),
    ("onload", "Runs when the form loads a document"),
    ("onload_post_render", "Runs after the form fields finish rendering"),
    ("refresh", "Runs whenever the form refreshes or changes state"),
    ("validate", "Runs before saving; throw/frappe.validated=false cancels save"),
    ("before_save", "Runs right before the save request is sent"),
    ("after_save", "Runs immediately after document is saved"),
    ("before_submit", "Runs before submitting a submittable document"),
    ("on_submit", "Runs after document is submitted"),
    ("before_cancel", "Runs before cancelling a submitted document"),
    ("after_cancel", "Runs after document is cancelled"),
)

JS_LIFECYCLE_HOOK_NAMES: frozenset[str] = frozenset(name for name, _ in JS_LIFECYCLE_HOOKS)

JS_FRM_FIELD_CALLEES: frozenset[str] = frozenset(
    {
        "frm.set_value",
        "frm.set_df_property",
        "frm.toggle_display",
        "frm.toggle_reqd",
        "frm.set_query",
    }
)

JS_DOCTYPE_CALLEES: frozenset[str] = frozenset(
    {
        "frappe.ui.form.on",
        "frappe.db.get_value",
        "frappe.db.set_value",
    }
)

JS_CALLABLE_CALLEES: frozenset[str] = frozenset({"frappe.call", "frm.call"})

JS_TRACKED_CALLS: frozenset[str] = (
    JS_FRM_FIELD_CALLEES | JS_DOCTYPE_CALLEES | JS_CALLABLE_CALLEES
)

# ---------------------------------------------------------------------------
# Declarative Python Frappe API Method Specifications
# ---------------------------------------------------------------------------

ArgRole = Literal[
    "doctype",
    "field",
    "fields",
    "filters",
    "callable",
    "callable_args",
    "sql_query",
    "hook_name",
]


@dataclass(frozen=True)
class ArgSpec:
    """Declarative mapping of a single semantic argument on a Frappe Python API."""

    role: ArgRole
    pos: int | None = None
    kwargs: tuple[str, ...] = ()
    atom_only_positional: bool = False

    def resolve_node(
        self, pos_args: list[Any], kwargs_map: dict[str, Any]
    ) -> Any | None:
        """Resolve the parso CST node for this argument from positional/keyword args."""
        for kw in self.kwargs:
            if kw in kwargs_map:
                return kwargs_map[kw]
        if self.pos is not None and len(pos_args) > self.pos:
            node = pos_args[self.pos]
            if self.atom_only_positional and getattr(node, "type", None) != "atom":
                return None
            return node
        return None

    def matches_cursor(self, arg_index_1based: int, active_kwarg: str | None) -> bool:
        """Return True if a cursor at *(arg_index_1based, active_kwarg)* targets this arg."""
        if active_kwarg is not None:
            return active_kwarg in self.kwargs
        return self.pos is not None and arg_index_1based == self.pos + 1


@dataclass(frozen=True)
class MethodSpec:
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
    completion_group: Literal["orm", "doctype", "callable", "none"] = "none"

    def has_role(self, role: ArgRole) -> bool:
        return any(a.role == role for a in self.args)

    def args_for_role(self, role: ArgRole) -> tuple[ArgSpec, ...]:
        return tuple(a for a in self.args if a.role == role)

    def resolve_role_node(
        self, role: ArgRole, pos_args: list[Any], kwargs_map: dict[str, Any]
    ) -> Any | None:
        for arg in self.args:
            if arg.role == role:
                node = arg.resolve_node(pos_args, kwargs_map)
                if node is not None:
                    return node
        return None

    def role_at_cursor(
        self,
        arg_index_1based: int,
        active_kwarg: str | None,
        *,
        in_fields_list: bool = False,
    ) -> ArgRole | None:
        if in_fields_list and (self.has_role("fields") or self.has_role("field")):
            return "fields"
        for arg in self.args:
            if arg.matches_cursor(arg_index_1based, active_kwarg):
                return arg.role
        return None


_LIST_KWARGS: tuple[str, ...] = (
    "fields",
    "filters",
    "or_filters",
    "docstatus",
    "group_by",
    "order_by",
    "limit_start",
    "limit_page_length",
    "as_list",
    "debug",
    "ignore_permissions",
    "user",
    "with_comment_count",
    "join",
    "distinct",
    "start",
    "page_length",
    "limit",
    "ignore_ifnull",
    "pluck",
    "parent_doctype",
)

ENQUEUE_FRAMEWORK_KWARGS: frozenset[str] = frozenset(
    {
        "method",
        "queue",
        "timeout",
        "is_async",
        "now",
        "job_name",
        "job_id",
        "at_front",
        "enqueue_after_commit",
        "deduplicate",
        "on_success",
        "on_failure",
    }
)

_LIST_ARGS: tuple[ArgSpec, ...] = (
    ArgSpec("doctype", pos=0, kwargs=("doctype",)),
    ArgSpec("fields", pos=None, kwargs=("fields",)),
    ArgSpec("filters", pos=None, kwargs=("filters",)),
    ArgSpec("filters", pos=None, kwargs=("or_filters",)),
)

_GET_VALUE_ARGS: tuple[ArgSpec, ...] = (
    ArgSpec("doctype", pos=0, kwargs=("doctype",)),
    ArgSpec("filters", pos=1, kwargs=("filters",), atom_only_positional=True),
    ArgSpec("field", pos=2, kwargs=("fieldname", "fields")),
)

_METHOD_SPEC_LIST: tuple[MethodSpec, ...] = (
    # Document retrieval / mutation APIs
    MethodSpec(
        name="frappe.get_doc",
        args=(ArgSpec("doctype", pos=0, kwargs=("doctype",)),),
        returns_doc=True,
        allows_dict_doc=True,
        n_plus_one_in_loop=True,
        completion_group="doctype",
    ),
    MethodSpec(
        name="frappe.new_doc",
        args=(ArgSpec("doctype", pos=0, kwargs=("doctype",)),),
        returns_doc=True,
        completion_group="doctype",
    ),
    MethodSpec(
        name="frappe.get_cached_doc",
        args=(ArgSpec("doctype", pos=0, kwargs=("doctype",)),),
        returns_doc=True,
        completion_group="doctype",
    ),
    MethodSpec(
        name="frappe.get_last_doc",
        args=(
            ArgSpec("doctype", pos=0, kwargs=("doctype",)),
            ArgSpec("filters", pos=1, kwargs=("filters",), atom_only_positional=True),
        ),
        returns_doc=True,
        completion_group="doctype",
    ),
    MethodSpec(
        name="frappe.delete_doc",
        args=(ArgSpec("doctype", pos=0, kwargs=("doctype",)),),
        completion_group="doctype",
    ),
    MethodSpec(
        name="frappe.rename_doc",
        args=(ArgSpec("doctype", pos=0, kwargs=("doctype",)),),
        completion_group="doctype",
    ),
    MethodSpec(
        name="frappe.qb.DocType",
        args=(ArgSpec("doctype", pos=0, kwargs=("doctype", "table_name")),),
        completion_group="doctype",
    ),
    # ORM / DB query APIs
    MethodSpec(
        name="frappe.get_all",
        args=_LIST_ARGS,
        kwargs=_LIST_KWARGS,
        completion_group="orm",
    ),
    MethodSpec(
        name="frappe.get_list",
        args=_LIST_ARGS,
        kwargs=_LIST_KWARGS,
        completion_group="orm",
    ),
    MethodSpec(
        name="frappe.db.get_all",
        args=_LIST_ARGS,
        kwargs=_LIST_KWARGS,
        completion_group="orm",
    ),
    MethodSpec(
        name="frappe.db.get_list",
        args=_LIST_ARGS,
        kwargs=_LIST_KWARGS,
        completion_group="orm",
    ),
    MethodSpec(
        name="frappe.db.get_value",
        args=_GET_VALUE_ARGS,
        kwargs=(
            "doctype",
            "filters",
            "fieldname",
            "as_dict",
            "debug",
            "order_by",
            "cache",
            "for_update",
            "pluck",
            "parent",
        ),
        completion_group="orm",
    ),
    MethodSpec(
        name="frappe.get_cached_value",
        args=_GET_VALUE_ARGS,
        kwargs=("doctype", "filters", "fieldname", "as_dict"),
        completion_group="orm",
    ),
    MethodSpec(
        name="frappe.db.get_single_value",
        args=(
            ArgSpec("doctype", pos=0, kwargs=("doctype",)),
            ArgSpec("field", pos=1, kwargs=("fieldname", "field")),
        ),
        kwargs=("doctype", "fieldname", "cached"),
        completion_group="orm",
    ),
    MethodSpec(
        name="frappe.db.set_value",
        args=(
            ArgSpec("doctype", pos=0, kwargs=("doctype", "dt")),
            ArgSpec("filters", pos=1, kwargs=("filters",), atom_only_positional=True),
            ArgSpec("field", pos=2, kwargs=("field", "fieldname")),
        ),
        kwargs=("doctype", "dn", "field", "val", "update_modified", "debug"),
        completion_group="orm",
    ),
    MethodSpec(
        name="frappe.db.exists",
        args=(
            ArgSpec("doctype", pos=0, kwargs=("doctype", "dt")),
            ArgSpec("filters", pos=1, kwargs=("filters",), atom_only_positional=True),
        ),
        kwargs=("dt", "dn", "cache"),
        completion_group="orm",
    ),
    MethodSpec(
        name="frappe.db.count",
        args=(
            ArgSpec("doctype", pos=0, kwargs=("doctype", "dt")),
            ArgSpec("filters", pos=1, kwargs=("filters",), atom_only_positional=True),
        ),
        kwargs=("dt", "filters", "debug", "cache", "distinct"),
        completion_group="orm",
    ),
    MethodSpec(
        name="frappe.db.delete",
        args=(
            ArgSpec("doctype", pos=0, kwargs=("doctype",)),
            ArgSpec("filters", pos=1, kwargs=("filters",), atom_only_positional=True),
        ),
        kwargs=("doctype", "filters"),
        completion_group="orm",
    ),
    # Callable dispatch APIs
    MethodSpec(
        name="frappe.call",
        args=(
            ArgSpec("callable", pos=0, kwargs=("method",)),
            ArgSpec("callable_args", pos=None, kwargs=("args",)),
        ),
        kwargs=("method", "args"),
        require_whitelist=True,
        completion_group="callable",
    ),
    MethodSpec(
        name="frappe.enqueue",
        args=(
            ArgSpec("callable", pos=0, kwargs=("method",)),
            ArgSpec("callable_args", pos=None, kwargs=("args",)),
        ),
        kwargs=tuple(sorted(ENQUEUE_FRAMEWORK_KWARGS)),
        require_whitelist=False,
        framework_kwargs=ENQUEUE_FRAMEWORK_KWARGS,
        completion_group="callable",
    ),
    # Database SQL & Transaction APIs
    MethodSpec(
        name="frappe.db.sql",
        args=(ArgSpec("sql_query", pos=0, kwargs=("query",)),),
        kwargs=("query", "values", "as_dict", "as_list", "debug", "auto_commit"),
    ),
    MethodSpec(
        name="frappe.db.commit",
        args=(),
        is_commit=True,
    ),
    # Hooks discovery API
    MethodSpec(
        name="frappe.get_hooks",
        args=(ArgSpec("hook_name", pos=0, kwargs=("hook",)),),
        kwargs=("hook", "default", "app_name"),
    ),
)

FRAPPE_METHOD_SPECS: dict[str, MethodSpec] = {spec.name: spec for spec in _METHOD_SPEC_LIST}

# Derived convenience sets (single source of truth; never hand-maintained)
TRACKED_FRAPPE_CALLS: frozenset[str] = frozenset(FRAPPE_METHOD_SPECS.keys())
DOCTYPE_TAKING_CALLS: frozenset[str] = frozenset(
    name for name, spec in FRAPPE_METHOD_SPECS.items() if spec.has_role("doctype")
)
DOC_RETURNING_CALLS: frozenset[str] = frozenset(
    name for name, spec in FRAPPE_METHOD_SPECS.items() if spec.returns_doc
)
CALLABLE_TAKING_CALLS: frozenset[str] = frozenset(
    name for name, spec in FRAPPE_METHOD_SPECS.items() if spec.has_role("callable")
)
FIELD_TAKING_CALLS: frozenset[str] = frozenset(
    name
    for name, spec in FRAPPE_METHOD_SPECS.items()
    if spec.has_role("field") or spec.has_role("fields")
)
ORM_COMPLETION_CALLS: frozenset[str] = frozenset(
    name for name, spec in FRAPPE_METHOD_SPECS.items() if spec.completion_group == "orm"
)
DOCTYPE_COMPLETION_CALLS: frozenset[str] = frozenset(
    name for name, spec in FRAPPE_METHOD_SPECS.items() if spec.completion_group == "doctype"
)

KWARG_COMPLETION_META: dict[str, dict[str, Any]] = {
    "fields": {"completion_suffix": "[$0]", "is_suffix_template": True},
    "filters": {"completion_suffix": "[$0]", "is_suffix_template": True},
    "or_filters": {"completion_suffix": "[$0]", "is_suffix_template": True},
    "docstatus": {},
    "group_by": {},
    "order_by": {},
    "limit_start": {},
    "limit_page_length": {},
    "as_list": {},
    "as_dict": {},
    "with_childnames": {},
    "debug": {},
    "ignore_permissions": {},
    "user": {},
    "with_comment_count": {},
    "join": {},
    "distinct": {},
    "start": {},
    "page_length": {},
    "limit": {},
    "ignore_ifnull": {},
    "pluck": {},
    "parent_doctype": {},
    "doctype": {},
    "dt": {},
    "dn": {},
    "field": {},
    "val": {},
    "fieldname": {},
    "cached": {},
    "cache": {},
    "for_update": {},
    "update_modified": {},
    "parent": {},
}

# ---------------------------------------------------------------------------
# Declarative hooks.py Specifications
# ---------------------------------------------------------------------------

HookShape = Literal[
    "doc_events",
    "doctype_class_map",
    "doctype_callable_map",
    "doctype_asset_map",
    "whitelisted_override_map",
    "scheduler_events",
    "fixtures",
    "callable",
    "asset",
    "doctype_list",
    "metadata",
]


@dataclass(frozen=True)
class HookSpec:
    """Declarative specification for a Frappe hooks.py entry."""

    name: str
    shape: HookShape
    description: str = ""
    tracked_by_evaluator: bool = False
    snippet: str | None = None


_HOOK_SPEC_LIST: tuple[HookSpec, ...] = (
    # Core evaluated hooks (doc_events, overrides, client scripts, fixtures, scheduler, permissions)
    HookSpec(
        "doc_events",
        "doc_events",
        "Map DocType (or '*') -> lifecycle event -> dotted Python handler(s)",
        tracked_by_evaluator=True,
        snippet='doc_events = {\n\t"$1": {\n\t\t"$2": "$0"\n\t}\n}',
    ),
    HookSpec(
        "override_doctype_class",
        "doctype_class_map",
        "Map DocType -> dotted Python subclass overriding its controller class",
        tracked_by_evaluator=True,
        snippet='override_doctype_class = {\n\t"$1": "$0"\n}',
    ),
    HookSpec(
        "extend_doctype_class",
        "doctype_class_map",
        "Map DocType -> dotted Python mixin class(es) extending its controller class (Frappe v16+)",
        snippet='extend_doctype_class = {\n\t"$1": ["$0"]\n}',
    ),
    HookSpec(
        "override_whitelisted_methods",
        "whitelisted_override_map",
        "Map original whitelisted method dotted path -> replacement dotted path",
        tracked_by_evaluator=True,
        snippet='override_whitelisted_methods = {\n\t"$1": "$0"\n}',
    ),
    HookSpec(
        "doctype_js",
        "doctype_asset_map",
        "Map DocType -> app-relative JS file path(s) extending the Form view",
        tracked_by_evaluator=True,
        snippet='doctype_js = {\n\t"$1": "$0"\n}',
    ),
    HookSpec(
        "doctype_list_js",
        "doctype_asset_map",
        "Map DocType -> app-relative JS file path(s) extending the List view",
        tracked_by_evaluator=True,
        snippet='doctype_list_js = {\n\t"$1": "$0"\n}',
    ),
    HookSpec(
        "doctype_tree_js",
        "doctype_asset_map",
        "Map DocType -> app-relative JS file path(s) extending the Tree view",
        tracked_by_evaluator=True,
        snippet='doctype_tree_js = {\n\t"$1": "$0"\n}',
    ),
    HookSpec(
        "doctype_calendar_js",
        "doctype_asset_map",
        "Map DocType -> app-relative JS file path(s) extending the Calendar view",
        tracked_by_evaluator=True,
        snippet='doctype_calendar_js = {\n\t"$1": "$0"\n}',
    ),
    HookSpec(
        "doctype_timeline_js",
        "doctype_asset_map",
        "Map DocType -> app-relative JS file path(s) extending the Timeline",
        snippet='doctype_timeline_js = {\n\t"$1": "$0"\n}',
    ),
    HookSpec(
        "fixtures",
        "fixtures",
        "List of DocTypes or filter dicts exported/imported as app fixtures",
        tracked_by_evaluator=True,
        snippet='fixtures = [\n\t"$0"\n]',
    ),
    HookSpec(
        "scheduler_events",
        "scheduler_events",
        "Map schedule frequency (hourly/daily/weekly/monthly/all/cron) -> Python callables",
        tracked_by_evaluator=True,
        snippet='scheduler_events = {\n\t"$1": [\n\t\t"$0"\n\t]\n}',
    ),
    HookSpec(
        "permission_query_conditions",
        "doctype_callable_map",
        "Map DocType -> dotted Python function returning SQL WHERE conditions",
        tracked_by_evaluator=True,
        snippet='permission_query_conditions = {\n\t"$1": "$0"\n}',
    ),
    HookSpec(
        "has_permission",
        "doctype_callable_map",
        "Map DocType -> dotted Python function evaluating custom document permission",
        tracked_by_evaluator=True,
        snippet='has_permission = {\n\t"$1": "$0"\n}',
    ),
    HookSpec(
        "has_website_permission",
        "doctype_callable_map",
        "Map DocType -> dotted Python function evaluating portal/website permission",
        snippet='has_website_permission = {\n\t"$1": "$0"\n}',
    ),
    HookSpec(
        "override_doctype_dashboards",
        "doctype_callable_map",
        "Map DocType -> dotted Python function customizing dashboard connections",
        snippet='override_doctype_dashboards = {\n\t"$1": "$0"\n}',
    ),
    HookSpec(
        "standard_queries",
        "doctype_callable_map",
        "Map DocType -> dotted Python link-field search query function",
        snippet='standard_queries = {\n\t"$1": "$0"\n}',
    ),
    # Lifecycle / Install / Migrate / Session / Request callable hooks
    HookSpec("before_install", "callable", "Python function run before installing the app", snippet='before_install = "$0"'),
    HookSpec("after_install", "callable", "Python function run after installing the app", snippet='after_install = "$0"'),
    HookSpec("before_uninstall", "callable", "Python function run before uninstalling the app", snippet='before_uninstall = "$0"'),
    HookSpec("after_uninstall", "callable", "Python function run after uninstalling the app", snippet='after_uninstall = "$0"'),
    HookSpec("before_app_install", "callable", "Python function run before any app is installed", snippet='before_app_install = "$0"'),
    HookSpec("after_app_install", "callable", "Python function run after any app is installed", snippet='after_app_install = "$0"'),
    HookSpec("before_app_uninstall", "callable", "Python function run before any app is uninstalled", snippet='before_app_uninstall = "$0"'),
    HookSpec("after_app_uninstall", "callable", "Python function run after any app is uninstalled", snippet='after_app_uninstall = "$0"'),
    HookSpec("before_migrate", "callable", "Python function(s) run before bench migrate", snippet='before_migrate = ["$0"]'),
    HookSpec("after_migrate", "callable", "Python function(s) run after bench migrate", snippet='after_migrate = ["$0"]'),
    HookSpec("before_sync", "callable", "Python function(s) run before fixtures/schema sync", snippet='before_sync = ["$0"]'),
    HookSpec("after_sync", "callable", "Python function(s) run after fixtures/schema sync", snippet='after_sync = ["$0"]'),
    HookSpec("before_tests", "callable", "Python function run before test suite starts", snippet='before_tests = "$0"'),
    HookSpec("after_tests", "callable", "Python function run after test suite completes", snippet='after_tests = "$0"'),
    HookSpec("before_request", "callable", "Python function(s) run before every HTTP request", snippet='before_request = ["$0"]'),
    HookSpec("after_request", "callable", "Python function(s) run after every HTTP request", snippet='after_request = ["$0"]'),
    HookSpec("before_job", "callable", "Python function(s) run before each background job", snippet='before_job = ["$0"]'),
    HookSpec("after_job", "callable", "Python function(s) run after each background job", snippet='after_job = ["$0"]'),
    HookSpec("boot_session", "callable", "Python function enriching Desk bootinfo", snippet='boot_session = "$0"'),
    HookSpec("extend_bootinfo", "callable", "Python function(s) extending Desk bootinfo", snippet='extend_bootinfo = "$0"'),
    HookSpec("on_session_creation", "callable", "Python function run when a user session is created", snippet='on_session_creation = "$0"'),
    HookSpec("on_login", "callable", "Python function run on successful login", snippet='on_login = "$0"'),
    HookSpec("on_logout", "callable", "Python function run on logout", snippet='on_logout = "$0"'),
    HookSpec("auth_hooks", "callable", "Custom request authentication hook(s)", snippet='auth_hooks = ["$0"]'),
    HookSpec("clear_cache", "callable", "Python function run when site cache is cleared", snippet='clear_cache = "$0"'),
    HookSpec("website_clear_cache", "callable", "Python function run when website cache is cleared", snippet='website_clear_cache = "$0"'),
    HookSpec("notification_config", "callable", "Python function returning notification counters config", snippet='notification_config = "$0"'),
    HookSpec("get_notification_config", "callable", "Python function returning notification config", snippet='get_notification_config = "$0"'),
    HookSpec("update_website_context", "callable", "Python function(s) mutating website template context", snippet='update_website_context = ["$0"]'),
    HookSpec("get_website_user_home_page", "callable", "Python function resolving website user home page", snippet='get_website_user_home_page = "$0"'),
    HookSpec("extend_website_page_controller_context", "callable", "Extend context for website page controllers"),
    HookSpec("before_write_file", "callable", "Custom hook run before writing a file"),
    HookSpec("write_file", "callable", "Custom file storage write hook"),
    HookSpec("before_delete_file", "callable", "Custom hook run before deleting a file"),
    HookSpec("delete_file_data_content", "callable", "Custom file storage delete hook"),
    HookSpec("override_email_send", "callable", "Custom email send override callable"),
    HookSpec("search_link", "callable", "Custom search_link override callable"),
    HookSpec("get_matching_queries", "callable", "Custom link search query hook"),
    HookSpec("additional_timeline_content", "doctype_callable_map", "Map DocType -> extra timeline content callables"),
    HookSpec("timeline_items", "doctype_callable_map", "Map DocType -> custom timeline item callables"),
    HookSpec("on_doctype_update", "callable", "Hook run on DocType update"),
    HookSpec("get_help_messages", "callable", "Callable returning Desk help messages"),
    HookSpec("get_site_info", "callable", "Callable enriching site info payload"),
    HookSpec("get_payment_gateway_controller", "callable", "Callable returning payment gateway controller"),
    HookSpec("get_sender_details", "callable", "Callable returning default email sender details"),
    HookSpec("get_feedback_request_url", "callable", "Callable returning feedback request URL"),
    HookSpec("setup_wizard_stages", "callable", "Callable returning Setup Wizard stages"),
    HookSpec("setup_wizard_test", "callable", "Setup Wizard test hook"),
    HookSpec("setup_wizard_complete", "callable", "Callable executed after Setup Wizard completes"),
    HookSpec("setup_wizard_success", "callable", "Callable executed on Setup Wizard success"),
    HookSpec("setup_wizard_exception", "callable", "Callable(s) executed when Setup Wizard raises an exception"),
    HookSpec("get_changelog_feed", "callable", "Callable returning changelog feed entries"),
    HookSpec("make_email_body_message", "callable", "Callable customizing outgoing email body message"),
    HookSpec("migrate_to_new_site", "callable", "Callable run when migrating to a new site"),
    HookSpec("get_mapped_doc", "callable", "Custom document mapping hook"),
    HookSpec("website_path_resolver", "callable", "Custom website path resolver hook"),
    HookSpec("write_file_keys", "metadata", "File keys passed to write_file hook"),
    HookSpec("ignore_translatable_strings_from", "metadata", "Apps/paths excluded from translation extraction"),
    HookSpec("test_string", "metadata", "Core Frappe hooks test fixture string"),
    HookSpec("test_list", "metadata", "Core Frappe hooks test fixture list"),
    HookSpec("test_dict", "metadata", "Core Frappe hooks test fixture dict"),
    HookSpec("test_int", "metadata", "Core Frappe hooks test fixture int"),
    HookSpec("pdf_header_html", "callable", "Custom PDF header HTML callable"),
    HookSpec("pdf_body_html", "callable", "Custom PDF body HTML callable"),
    HookSpec("pdf_footer_html", "callable", "Custom PDF footer HTML callable"),
    # DocType list hooks
    HookSpec("auto_cancel_exempted_doctypes", "doctype_list", "DocTypes exempted from auto-cancellation on linked cancel"),
    HookSpec("ignore_links_on_delete", "doctype_list", "DocTypes ignored when checking linked records on delete"),
    HookSpec("treeviews", "doctype_list", "DocTypes supporting Tree View"),
    HookSpec("calendars", "doctype_list", "DocTypes supporting Calendar View"),
    HookSpec("website_generators", "doctype_list", "DocTypes generating website pages"),
    HookSpec("email_append_to", "doctype_list", "DocTypes allowed as targets for incoming Email Accounts"),
    HookSpec("accounting_dimension_doctypes", "doctype_list", "DocTypes supporting ERPNext Accounting Dimensions"),
    HookSpec("bank_reconciliation_doctypes", "doctype_list", "DocTypes included in Bank Reconciliation"),
    HookSpec("period_closing_doctypes", "doctype_list", "DocTypes included in Period Closing"),
    HookSpec("communication_doctypes", "doctype_list", "DocTypes linked to Communications"),
    # Asset hooks
    HookSpec("app_include_js", "asset", "JS bundle(s) loaded in Desk"),
    HookSpec("app_include_css", "asset", "CSS bundle(s) loaded in Desk"),
    HookSpec("app_include_icons", "asset", "SVG icon bundle(s) loaded in Desk"),
    HookSpec("web_include_js", "asset", "JS bundle(s) loaded on Website pages"),
    HookSpec("web_include_css", "asset", "CSS bundle(s) loaded on Website pages"),
    HookSpec("web_include_icons", "asset", "SVG icon bundle(s) loaded on Website pages"),
    HookSpec("webform_include_js", "asset", "Map Web Form -> JS asset path"),
    HookSpec("webform_include_css", "asset", "Map Web Form -> CSS asset path"),
    HookSpec("page_js", "asset", "Map Desk Page -> JS asset path"),
    HookSpec("email_css", "asset", "CSS asset(s) included in emails"),
    HookSpec("setup_wizard_requires", "asset", "JS assets required by Setup Wizard"),
    # Standard app metadata & configuration hooks
    HookSpec("app_name", "metadata", "Python package name of the Frappe app"),
    HookSpec("app_title", "metadata", "Human-readable title of the Frappe app"),
    HookSpec("app_publisher", "metadata", "Publisher/author of the Frappe app"),
    HookSpec("app_description", "metadata", "Short description of the Frappe app"),
    HookSpec("app_email", "metadata", "Maintainer email address"),
    HookSpec("app_license", "metadata", "Software license identifier"),
    HookSpec("app_version", "metadata", "Version string of the Frappe app"),
    HookSpec("app_icon", "metadata", "Icon class or path for the app"),
    HookSpec("app_color", "metadata", "Accent color for the app"),
    HookSpec("app_logo_url", "metadata", "Logo image URL for the app"),
    HookSpec("app_home", "metadata", "Default Desk home route for the app"),
    HookSpec("source_link", "metadata", "Repository URL for the Frappe app"),
    HookSpec("required_apps", "metadata", "List of prerequisite Frappe apps"),
    HookSpec("add_to_apps_screen", "metadata", "Entries shown on the Frappe v15+ Apps launcher screen"),
    HookSpec("is_frappe_above_v13", "metadata", "Legacy compatibility flag"),
    HookSpec("hide_in_installer", "metadata", "Hide app from setup wizard"),
    HookSpec("website_route_rules", "metadata", "URL routing rules for website pages"),
    HookSpec("website_redirects", "metadata", "HTTP redirect rules for website routes"),
    HookSpec("website_context", "metadata", "Default context dict for website templates"),
    HookSpec("website_catch_all", "metadata", "Fallback catch-all route for website"),
    HookSpec("website_user_home_page", "metadata", "Default home page for logged-in website users"),
    HookSpec("home_page", "metadata", "Default website home page route"),
    HookSpec("role_home_page", "metadata", "Map Role -> default home page route"),
    HookSpec("portal_menu_items", "metadata", "Custom menu items in the website portal"),
    HookSpec("standard_portal_menu_items", "metadata", "Standard portal sidebar menu items"),
    HookSpec("look_for_sidebar_json", "metadata", "Enable sidebar JSON discovery"),
    HookSpec("jinja", "metadata", "Custom Jinja methods and filters"),
    HookSpec("jenv", "metadata", "Legacy Jinja environment extensions"),
    HookSpec("base_template_map", "metadata", "Map route regex -> base HTML template"),
    HookSpec("template_apps", "metadata", "App lookup order for overriding Jinja templates"),
    HookSpec("brand_html", "metadata", "Navbar brand HTML snippet"),
    HookSpec("signup_form_template", "metadata", "Custom signup form template path"),
    HookSpec("guest_title", "metadata", "Default page title for guest users"),
    HookSpec("page_renderer", "metadata", "Custom website PageRenderer classes"),
    HookSpec("sounds", "metadata", "Notification sound definitions"),
    HookSpec("domains", "metadata", "ERPNext domain module definitions"),
    HookSpec("global_search_doctypes", "metadata", "DocTypes indexed in Awesomebar global search"),
    HookSpec("leaderboards", "metadata", "Leaderboard configurations"),
    HookSpec("default_roles", "metadata", "Default roles assigned during setup"),
    HookSpec("email_brand_image", "metadata", "Default brand image path for outgoing emails"),
    HookSpec("default_mail_footer", "metadata", "Default HTML footer for outgoing emails"),
    HookSpec("regional_overrides", "metadata", "Country-keyed regional method override map"),
    HookSpec("user_data_fields", "metadata", "GDPR / Personal Data Download field definitions"),
    HookSpec("export_python_type_annotations", "metadata", "Enable automatic Python type stub generation"),
    HookSpec("commands", "metadata", "Custom Click CLI commands exposed to bench"),
    HookSpec("default_log_clearing_doctypes", "metadata", "Map log DocType -> default retention days"),
    HookSpec("sqlite_search", "metadata", "SQLite full-text search index configurations"),
    HookSpec("doctype_link_sources", "metadata", "Extra DocType link sources"),
    HookSpec("additional_print_formats", "metadata", "Extra print formats"),
    HookSpec("additional_print_settings", "metadata", "Additional Print Settings fields"),
    HookSpec("print_format_templates", "metadata", "Custom Print Format template registrations"),
    HookSpec("timeline_doctype_filters", "metadata", "Timeline filter hooks per DocType"),
    HookSpec("standard_navbar_items", "metadata", "Desk navbar menu items"),
    HookSpec("standard_help_items", "metadata", "Desk help menu items"),
    HookSpec("filters_config", "metadata", "Custom filter operator configuration"),
    HookSpec("desk_page_context", "metadata", "Custom Desk page context"),
    HookSpec("desk_page_config", "metadata", "Custom Desk page configuration"),
    HookSpec("get_translated_dict", "metadata", "Custom translation dictionary hook"),
    HookSpec("translation_files", "metadata", "Additional translation CSV files"),
    HookSpec("migration_hash", "metadata", "Custom migration cache hash components"),
    HookSpec("migrating_apps", "metadata", "Migration hooks metadata"),
    HookSpec("dump_report_map", "metadata", "Custom report map dump configuration"),
    HookSpec("frappe_webhooks", "metadata", "Webhook extension configuration"),
    HookSpec("rate_limiter", "metadata", "Custom rate limiter configuration"),
    HookSpec("cors_headers", "metadata", "Additional CORS response headers"),
)

FRAPPE_HOOK_SPECS: dict[str, HookSpec] = {spec.name: spec for spec in _HOOK_SPEC_LIST}

KNOWN_HOOK_NAMES: frozenset[str] = frozenset(FRAPPE_HOOK_SPECS.keys())
TRACKED_HOOK_NAMES: frozenset[str] = frozenset(
    name for name, spec in FRAPPE_HOOK_SPECS.items() if spec.tracked_by_evaluator
)
HOOK_DOCTYPE_MAP_KEYS: frozenset[str] = frozenset(
    name
    for name, spec in FRAPPE_HOOK_SPECS.items()
    if spec.shape
    in ("doc_events", "doctype_class_map", "doctype_callable_map", "doctype_asset_map")
)
HOOK_ASSET_MAP_KEYS: frozenset[str] = frozenset(
    name for name, spec in FRAPPE_HOOK_SPECS.items() if spec.shape == "doctype_asset_map"
)
HOOK_CALLABLE_TARGET_KEYS: frozenset[str] = frozenset(
    name for name, spec in FRAPPE_HOOK_SPECS.items() if spec.shape == "callable"
)

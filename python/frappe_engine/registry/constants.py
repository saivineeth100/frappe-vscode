"""Shared Frappe constants, standard fields, enum tuples, and kwarg completion metadata."""

from __future__ import annotations

from typing import Any

from .types import DocFieldProperty, PermissionType, QueueName

# ---------------------------------------------------------------------------
# Standard / Layout DocType Fields
# ---------------------------------------------------------------------------

LAYOUT_FIELD_TYPES: frozenset[str] = frozenset(
    {"Section Break", "Tab Break", "Column Break", "Fold"}
)

NON_DB_FIELD_TYPES: frozenset[str] = LAYOUT_FIELD_TYPES | frozenset(
    {"HTML", "Button", "Heading", "Table", "Table MultiSelect"}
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
# Canonical Enum Value Tuples (for completion ordering & validation)
# ---------------------------------------------------------------------------

PERMISSION_TYPES: tuple[PermissionType, ...] = tuple(PermissionType)
QUEUE_NAMES: tuple[QueueName, ...] = tuple(QueueName)
DOCFIELD_MUTABLE_PROPERTIES: tuple[DocFieldProperty, ...] = tuple(DocFieldProperty)

# ---------------------------------------------------------------------------
# Framework Kwargs & Completion Metadata
# ---------------------------------------------------------------------------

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
        "event",
    }
)

KWARG_COMPLETION_META: dict[str, dict[str, Any]] = {
    # Query / ORM kwargs
    "fields": {"completion_suffix": "[$0]", "is_suffix_template": True},
    "filters": {"completion_suffix": "[$0]", "is_suffix_template": True},
    "or_filters": {"completion_suffix": "[$0]", "is_suffix_template": True},
    "docstatus": {},
    "group_by": {},
    "order_by": {},
    "limit": {},
    "offset": {},
    "limit_start": {},
    "limit_page_length": {},
    "as_list": {},
    "as_dict": {},
    "as_iterator": {},
    "with_childnames": {},
    "debug": {},
    "ignore_permissions": {},
    "ignore_user_permissions": {},
    "ignore_ddl": {},
    "user": {},
    "with_comment_count": {},
    "join": {},
    "distinct": {},
    "start": {},
    "page_length": {},
    "ignore_ifnull": {},
    "pluck": {},
    "parent_doctype": {},
    "reference_doctype": {},
    "save_user_settings": {},
    "save_user_settings_fields": {},
    "user_settings": {},
    "update": {},
    "run": {},
    "strict": {},
    "chunk_size": {},
    # DB value / single / update kwargs
    "doctype": {},
    "dt": {},
    "dn": {},
    "name": {},
    "field": {},
    "val": {},
    "value": {},
    "fieldname": {},
    "setting": {},
    "cached": {},
    "cache": {},
    "cast": {},
    "for_update": {},
    "skip_locked": {},
    "wait": {},
    "ignore": {},
    "update_modified": {},
    "modified": {},
    "modified_by": {},
    "parent": {},
    "ignore_duplicates": {},
    # Document / permission / enqueue / SQL kwargs
    "check_permission": {},
    "ptype": {},
    "doc": {},
    "throw": {},
    "query": {},
    "values": {},
    "auto_commit": {},
    "hook": {},
    "default": {},
    "app_name": {},
    "method": {},
    "args": {},
    "queue": {},
    "timeout": {},
    "is_async": {},
    "now": {},
    "job_name": {},
    "job_id": {},
    "at_front": {},
    "enqueue_after_commit": {},
    "deduplicate": {},
    "on_success": {},
    "on_failure": {},
}

DEFAULT_REGISTRY_FLAGS: dict[str, Any] = {
    "deprecate_cur_frm": True,
}

# Core internal SQL tables in frappe/database/mariadb/framework_mariadb.sql
# that have no DocType JSON definition. Version deltas may add/remove entries.
BASELINE_BUILTIN_TABLES: frozenset[str] = frozenset({"Series", "Sessions", "Singles"})

RUNTIME_DOC_ATTRS = frozenset({"doctype", "flags", "meta"})
FILTER_OPERATORS = (
    "=", "!=", "<", ">", "<=", ">=", "like", "not like", "in", "not in",
    "between", "is", "timespan", "descendants of", "not descendants of",
    "ancestors of", "not ancestors of",
)

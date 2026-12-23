"""Backward VersionDelta from Frappe v16 baseline to Frappe v15."""

from __future__ import annotations

from ..types import MethodPatch, RemovalInfo, VersionDelta

DELTA = VersionDelta(
    from_version=16,
    to_version=15,
    description="Frappe v16 baseline down to Frappe v15",
    py_methods_remove={
        "frappe.get_lazy_doc": RemovalInfo(
            introduced_in="16",
            reason="Lazy document loading (frappe.get_lazy_doc) was introduced in Frappe v16.",
            replaced_by="frappe.get_doc",
        ),
    },
    py_methods_modify={
        "frappe.get_all": MethodPatch(
            kwargs_remove=frozenset({"offset", "strict"}),
            deprecated_kwargs_remove=frozenset({"limit_start"}),
        ),
        "frappe.get_list": MethodPatch(
            kwargs_remove=frozenset({"offset", "strict"}),
            deprecated_kwargs_remove=frozenset({"limit_start"}),
        ),
        "frappe.db.get_all": MethodPatch(
            kwargs_remove=frozenset({"offset", "strict"}),
            deprecated_kwargs_remove=frozenset({"limit_start"}),
        ),
        "frappe.db.get_list": MethodPatch(
            kwargs_remove=frozenset({"offset", "strict"}),
            deprecated_kwargs_remove=frozenset({"limit_start"}),
        ),
    },
    hooks_remove={
        "extend_doctype_class": RemovalInfo(
            introduced_in="16",
            reason="Controller mixin extensions (extend_doctype_class) were introduced in Frappe v16.",
            replaced_by="override_doctype_class",
        ),
    },
    doc_events_remove={
        "before_discard": RemovalInfo(
            introduced_in="16",
            reason="Draft discard lifecycle hooks were introduced in Frappe v16.",
        ),
        "on_discard": RemovalInfo(
            introduced_in="16",
            reason="Draft discard lifecycle hooks were introduced in Frappe v16.",
        ),
    },
)

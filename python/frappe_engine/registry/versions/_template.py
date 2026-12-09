"""Reference template for authoring a prev (v15) or next (v17) Frappe VersionDelta.

Copy this file to e.g. ``v15.py`` (backward delta from 16 -> 15) or ``v17.py``
(forward delta from 16 -> 17), customize the additions / removals / modifications,
and append the exported ``DELTA`` to ``VERSION_DELTAS`` in ``versions/__init__.py``.
"""

from __future__ import annotations

from ..types import (
    ArgRole,
    ArgSpec,
    CompletionGroup,
    DeprecationInfo,
    EventPatch,
    EventSpec,
    HookPatch,
    HookShape,
    HookSpec,
    JSMethodPatch,
    MethodPatch,
    MethodSpec,
    RemovalInfo,
    VersionDelta,
)

# Example backward delta (16 -> 15) — NOT registered by default.
EXAMPLE_PREV_V15_DELTA = VersionDelta(
    from_version=16,
    to_version=15,
    description="Example transition from Frappe v16 baseline down to v15",
    py_methods_remove={
        "frappe.get_lazy_doc": RemovalInfo(
            introduced_in="16",
            reason="Lazy document loading was introduced in Frappe v16.",
            replaced_by="frappe.get_doc",
        ),
    },
    py_methods_modify={
        "frappe.get_all": MethodPatch(
            kwargs_remove=frozenset({"offset", "strict"}),
            deprecated_kwargs_remove=frozenset({"limit_start"}),
        ),
    },
    hooks_remove={
        "extend_doctype_class": RemovalInfo(
            introduced_in="16",
            reason="Controller mixin extensions were added in Frappe v16.",
            replaced_by="override_doctype_class",
        ),
    },
    doc_events_remove={
        "before_discard": RemovalInfo(introduced_in="16"),
        "on_discard": RemovalInfo(introduced_in="16"),
    },
)

# Example forward delta (16 -> 17) — NOT registered by default.
EXAMPLE_NEXT_V17_DELTA = VersionDelta(
    from_version=16,
    to_version=17,
    description="Example transition from Frappe v16 baseline up to v17",
    py_methods_add=(
        MethodSpec(
            name="frappe.example_v17_api",
            args=(ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=("doctype",)),),
            completion_group=CompletionGroup.DOCTYPE,
            summary="Example new v17 API.",
            since="17",
        ),
    ),
    py_methods_modify={
        "frappe.db.get_value": MethodPatch(
            kwargs_add=("new_v17_flag",),
            deprecation=None,
        ),
    },
    hooks_add=(
        HookSpec(
            "example_v17_hook",
            HookShape.CALLABLE,
            "Example new v17 hook.",
            since="17",
        ),
    ),
    hooks_modify={
        "jenv": HookPatch(
            deprecation=DeprecationInfo(
                since="14",
                reason="Removed legacy Jinja hook.",
                replaced_by="jinja",
            )
        ),
    },
    doc_events_add=(
        EventSpec("after_archive", "Example v17 lifecycle event", since="17"),
    ),
    doc_events_modify={
        "before_discard": EventPatch(description="Runs before discarding a draft document (v17)"),
    },
    js_methods_modify={
        "frm.set_value": JSMethodPatch(summary="Updated v17 frm.set_value behavior"),
    },
)

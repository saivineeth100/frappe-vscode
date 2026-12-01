"""Token-compressed DocType schema projections tailored for LLM context windows."""

from __future__ import annotations

from typing import Any, Literal

from .models import DocTypeField, EffectiveDocType

_LAYOUT_TYPES = frozenset({"Section Break", "Column Break", "Tab Break", "Fold"})


def _compress_field(field: DocTypeField) -> dict[str, Any]:
    out: dict[str, Any] = {
        "name": field.fieldname,
        "type": field.fieldtype,
    }
    if field.label:
        out["label"] = field.label
    if field.options:
        if field.fieldtype == "Dynamic Link":
            out["dynamic_link_field"] = field.options
        else:
            out["options"] = field.options
    if field.reqd:
        out["reqd"] = True
    if field.unique:
        out["unique"] = True
    if field.read_only:
        out["read_only"] = True
    if field.hidden:
        out["hidden"] = True
    if field.default not in (None, ""):
        out["default"] = field.default
    if field.fetch_from:
        out["fetch_from"] = field.fetch_from
    if field.depends_on:
        out["depends_on"] = field.depends_on
    if field.mandatory_depends_on:
        out["mandatory_depends_on"] = field.mandatory_depends_on
    if field.read_only_depends_on:
        out["read_only_depends_on"] = field.read_only_depends_on
    out["source"] = field.source
    return out


def _matches_filter(field: DocTypeField, needle: str) -> bool:
    return (
        needle in field.fieldname.lower()
        or needle in field.label.lower()
        or needle in field.fieldtype.lower()
        or (field.options is not None and needle in field.options.lower())
    )


def compress_doctype_schema(
    effective: EffectiveDocType,
    *,
    field_filter: str | None = None,
    include_child_tables: Literal["none", "summary", "full"] = "summary",
    include_methods: bool = True,
    include_permissions: bool = False,
    include_layout: bool = False,
) -> dict[str, Any]:
    """Project *effective* into a compact dictionary stripping UI noise and defaults."""
    needle = field_filter.lower().strip() if field_filter else None

    fields_out: list[dict[str, Any]] = []
    non_layout_count = 0
    for fobj in effective.fields.values():
        is_layout = fobj.fieldtype in _LAYOUT_TYPES or (
            fobj.fieldtype == "HTML" and not fobj.options and not fobj.depends_on
        )
        if not is_layout:
            non_layout_count += 1
        if is_layout and not include_layout:
            continue
        if needle and not _matches_filter(fobj, needle):
            continue
        fields_out.append(_compress_field(fobj))

    flags: dict[str, bool] = {}
    for key, val in (
        ("single", effective.issingle),
        ("child_table", effective.istable),
        ("submittable", effective.is_submittable),
        ("tree", effective.is_tree),
        ("track_changes", effective.track_changes),
    ):
        if val:
            flags[key] = True

    result: dict[str, Any] = {
        "doctype": effective.name,
        "app": effective.app_name,
        "module": effective.module,
        "schema_scope": effective.schema_scope,
        "field_count_total": non_layout_count,
        "fields": fields_out,
    }
    if flags:
        result["flags"] = flags
    if effective.autoname:
        result["autoname"] = effective.autoname
    if effective.description:
        result["description"] = effective.description
    if effective.property_overrides:
        result["property_overrides"] = [
            {
                "app": po.app_name,
                "field": po.field_name,
                "property": po.property_name,
                "value": po.new_value,
            }
            for po in effective.property_overrides
        ]

    if include_child_tables != "none" and effective.child_tables:
        child_out: dict[str, Any] = {}
        for tbl_field, child_eff in effective.child_tables.items():
            child_fields = [
                f for f in child_eff.fields.values() if f.fieldtype not in _LAYOUT_TYPES
            ]
            if include_child_tables == "full":
                child_out[tbl_field] = {
                    "doctype": child_eff.name,
                    "fields": [_compress_field(f) for f in child_fields],
                }
            else:
                child_out[tbl_field] = {
                    "doctype": child_eff.name,
                    "key_fields": [f.fieldname for f in child_fields[:12]],
                    "field_count": len(child_fields),
                }
        result["child_tables"] = child_out

    if include_methods and (
        effective.controller_methods
        or effective.override_methods
        or effective.doc_events
        or effective.client_scripts
    ):
        methods_out: dict[str, Any] = {}
        if effective.controller_methods:
            methods_out["controller"] = effective.controller_methods
        if effective.override_methods:
            methods_out["overrides"] = effective.override_methods
        if effective.doc_events:
            methods_out["doc_events"] = effective.doc_events
        if effective.client_scripts:
            methods_out["client_scripts"] = effective.client_scripts
        result["behavior"] = methods_out

    if include_permissions and effective.permissions:
        result["permissions"] = effective.permissions

    return result

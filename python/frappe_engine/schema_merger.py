"""Deterministic DocType schema merger (base + fixtures + module custom + hooks)."""

from __future__ import annotations

import copy
import json
import os
from collections import OrderedDict
from typing import TYPE_CHECKING, Any

from .dep_inspector import DepInspector
from .dependency_tracking import depend_on
from .hooks_evaluator import evaluate_bench_hooks
from .models import (
    DocTypeField,
    EffectiveDocType,
    MergedHooks,
    PropertyOverride,
    RuntimeField,
    scrub,
)
from .parso_analyzer import analyze_python
from .security import FileTooLargeError, SensitivePathError, normalize_path

if TYPE_CHECKING:
    from .bench_graph import FrappeEngine

_BOOL_FIELD_PROPS = frozenset(
    {"reqd", "unique", "read_only", "hidden", "in_list_view", "in_standard_filter"}
)
_BOOL_DOCTYPE_PROPS = frozenset(
    {"issingle", "istable", "is_submittable", "is_tree", "track_changes"}
)
_INT_FIELD_PROPS = frozenset({"length", "permlevel"})

ALLOWED_DOCTYPE_PROPERTIES = frozenset(
    {
        "description",
        "issingle",
        "istable",
        "is_submittable",
        "is_tree",
        "autoname",
        "track_changes",
    }
)
ALLOWED_FIELD_PROPERTIES = frozenset(
    {
        "fieldtype",
        "label",
        "options",
        "reqd",
        "unique",
        "read_only",
        "hidden",
        "default",
        "fetch_from",
        "depends_on",
        "mandatory_depends_on",
        "read_only_depends_on",
        "in_list_view",
        "in_standard_filter",
        "length",
        "precision",
        "permlevel",
    }
)


def _coerce_bool(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return bool(val)
    if isinstance(val, str):
        return val.strip().lower() in ("1", "true", "yes")
    return False


def _coerce_prop_value(prop: str, raw_val: Any) -> Any:
    if prop in _BOOL_FIELD_PROPS or prop in _BOOL_DOCTYPE_PROPS:
        return _coerce_bool(raw_val)
    if prop in _INT_FIELD_PROPS:
        try:
            return int(raw_val)
        except (TypeError, ValueError):
            return raw_val
    return raw_val


def _insert_field_ordered(
    fields: OrderedDict[str, DocTypeField],
    new_field: DocTypeField,
    insert_after: str | None,
) -> OrderedDict[str, DocTypeField]:
    if new_field.fieldname in fields:
        fields[new_field.fieldname] = new_field
        return fields
    if not insert_after or insert_after not in fields:
        fields[new_field.fieldname] = new_field
        return fields

    reordered: OrderedDict[str, DocTypeField] = OrderedDict()
    for key, val in fields.items():
        reordered[key] = val
        if key == insert_after:
            reordered[new_field.fieldname] = new_field
    return reordered


class SchemaMerger:
    """Builds effective DocType schemas across base JSON, fixtures, custom JSONs, and hooks."""

    def __init__(
        self,
        engine: "FrappeEngine",
        hooks: MergedHooks | None = None,
        dep_inspector: DepInspector | None = None,
        *,
        indexed_only: bool = False,
    ) -> None:
        self.engine = engine
        self._hooks = hooks
        self._hooks_provided = hooks is not None
        self._hooks_rev: int | None = None
        self._custom_cache_rev: int | None = None
        self._custom_fields_by_dt: dict[str, list[tuple[str, dict[str, Any]]]] = {}
        self._prop_setters_by_dt: dict[str, list[tuple[str, dict[str, Any]]]] = {}
        self._eff_cache_revs: tuple[int, int, int, int] | None = None
        self._eff_cache: dict[tuple[str, bool, bool], EffectiveDocType | None] = {}
        self.dep_inspector = dep_inspector or DepInspector(engine)
        self._indexed_only = indexed_only

    def _get_hooks(self) -> MergedHooks:
        if self._hooks_provided and self._hooks is not None:
            return self._hooks
        snap = self.engine.get_snapshot()
        if self._hooks is None or self._hooks_rev != snap.hooks_revision:
            self._hooks = evaluate_bench_hooks(self.engine)
            self._hooks_rev = snap.hooks_revision
        return self._hooks

    def _ensure_customization_cache(self) -> None:
        snap = self.engine.get_snapshot()
        if self._custom_cache_rev == snap.customization_revision:
            return

        cf_by_dt: dict[str, list[tuple[str, dict[str, Any]]]] = {}
        ps_by_dt: dict[str, list[tuple[str, dict[str, Any]]]] = {}
        app_rank = {name: idx for idx, name in enumerate(snap.discovery.app_order)}

        candidate_files = [
            (app_rank.get(app_name, 9999), fpath, app_name, fkind)
            for fpath, (app_name, fkind) in snap.customization_files.items()
        ]
        candidate_files.sort(key=lambda item: (item[0], item[1]))

        for _, fpath, app_name, fkind in candidate_files:
            raw = snap.file_payloads.get(fpath, {}).get("records")

            if fkind == "fixture_json":
                records = raw if isinstance(raw, list) else ([raw] if isinstance(raw, dict) else [])
                for rec in records:
                    if not isinstance(rec, dict):
                        continue
                    rec_dt = rec.get("doctype")
                    if rec_dt == "Custom Field" and isinstance(rec.get("dt"), str):
                        cf_by_dt.setdefault(rec["dt"], []).append((app_name, rec))
                    elif rec_dt == "Property Setter" and isinstance(rec.get("doc_type"), str):
                        ps_by_dt.setdefault(rec["doc_type"], []).append((app_name, rec))

            elif fkind == "custom_json" and isinstance(raw, dict):
                file_dt = raw.get("doctype") if isinstance(raw.get("doctype"), str) else None
                fields = raw.get("custom_fields")
                setters = raw.get("property_setters")
                for cf in fields if isinstance(fields, list) else ():
                    if not isinstance(cf, dict):
                        continue
                    target_dt = cf.get("dt") if isinstance(cf.get("dt"), str) else file_dt
                    if target_dt:
                        cf_by_dt.setdefault(target_dt, []).append((app_name, cf))
                for ps in setters if isinstance(setters, list) else ():
                    if not isinstance(ps, dict):
                        continue
                    target_dt = ps.get("doc_type") if isinstance(ps.get("doc_type"), str) else file_dt
                    if target_dt:
                        ps_by_dt.setdefault(target_dt, []).append((app_name, ps))

        self._custom_fields_by_dt = cf_by_dt
        self._prop_setters_by_dt = ps_by_dt
        self._custom_cache_rev = snap.customization_revision

    def _collect_app_customizations(
        self, doctype_name: str
    ) -> tuple[list[tuple[str, dict[str, Any]]], list[tuple[str, dict[str, Any]]]]:
        """Collect (app_name, record) lists for Custom Fields and Property Setters in apps.txt order."""
        self._ensure_customization_cache()
        return (
            list(self._custom_fields_by_dt.get(doctype_name, ())),
            list(self._prop_setters_by_dt.get(doctype_name, ())),
        )

    def _extract_controller_methods(self, py_path: str) -> list[dict[str, Any]]:
        reg = self.engine.get_registry()
        payload = self.engine.get_snapshot().file_payloads.get(os.path.normcase(py_path), {})
        methods: list[dict[str, Any]] = []
        for cls in payload.get("cls", ()):
            for fn in cls.get("m", ()):
                methods.append({
                    "name": fn["n"], "file_path": py_path, "class": cls["n"], "line": fn["l"],
                    "lifecycle": fn["n"] in reg.lifecycle_method_names,
                    "whitelisted": fn["wl"], "allow_guest": fn["g"],
                    "params": [param["n"] for param in fn["p"]],
                })
        return methods

    def _extract_controller_runtime_fields(self, py_path: str, class_name: str) -> dict[str, RuntimeField]:
        payload = self.engine.get_snapshot().file_payloads.get(os.path.normcase(py_path), {})
        out: dict[str, RuntimeField] = {}
        for cls in payload.get("cls", ()):
            if cls.get("n") != class_name:
                continue
            for rf in cls.get("rf", ()):
                fname = rf.get("n")
                if not isinstance(fname, str) or not fname:
                    continue
                src = rf.get("s")
                out.setdefault(
                    fname,
                    RuntimeField(
                        fieldname=fname,
                        source=src if src in ("init_self_get", "init_kwargs") else "init_self_get",
                        file_path=py_path,
                        line=rf.get("l") if isinstance(rf.get("l"), int) else None,
                    ),
                )
        return out

    def get_effective_doctype(
        self,
        doctype_name: str,
        *,
        include_child_tables: bool = True,
        include_behavior: bool = True,
        _visited: set[str] | None = None,
    ) -> EffectiveDocType | None:
        base = self.engine.get_doctype(doctype_name)
        if base is None:
            return None

        snap = self.engine.get_snapshot()
        if snap.editor_schemas is not None:
            return snap.editor_schemas.get(base.name, include_child_tables=include_child_tables)
        rev_key = (
            snap.dto_revision,
            snap.customization_revision,
            snap.hooks_revision,
            snap.symbol_revision,
        )
        if self._eff_cache_revs != rev_key:
            self._eff_cache.clear()
            self._eff_cache_revs = rev_key

        cache_key = (base.name, include_child_tables, include_behavior)
        if _visited is None and cache_key in self._eff_cache:
            return self._eff_cache[cache_key]

        visited = set(_visited or ())
        visited.add(base.name)

        fields: OrderedDict[str, DocTypeField] = OrderedDict(
            (fname, copy.deepcopy(fobj)) for fname, fobj in base.fields.items()
        )
        effective = EffectiveDocType(
            name=base.name,
            app_name=base.app_name,
            module=base.module,
            schema_scope="static_workspace_and_fixtures",
            description=base.description,
            issingle=base.issingle,
            istable=base.istable,
            is_submittable=base.is_submittable,
            is_tree=base.is_tree,
            autoname=base.autoname,
            track_changes=base.track_changes,
            fields=fields,
            links=copy.deepcopy(base.links),
            permissions=copy.deepcopy(base.permissions),
        )

        # Layer Custom Fields and Property Setters in apps.txt order
        custom_fields, property_setters = self._collect_app_customizations(base.name)
        for app_name, rec in custom_fields:
            fname = rec.get("fieldname")
            if not isinstance(fname, str) or not fname:
                continue
            try:
                permlevel = int(rec.get("permlevel") or 0)
            except (TypeError, ValueError, OverflowError):
                permlevel = 0
            cf_obj = DocTypeField(
                fieldname=fname,
                fieldtype=str(rec.get("fieldtype") or "Data"),
                label=str(rec.get("label") or ""),
                options=rec.get("options"),
                reqd=_coerce_bool(rec.get("reqd")),
                unique=_coerce_bool(rec.get("unique")),
                read_only=_coerce_bool(rec.get("read_only")),
                hidden=_coerce_bool(rec.get("hidden")),
                default=rec.get("default"),
                fetch_from=rec.get("fetch_from"),
                depends_on=rec.get("depends_on"),
                mandatory_depends_on=rec.get("mandatory_depends_on"),
                read_only_depends_on=rec.get("read_only_depends_on"),
                in_list_view=_coerce_bool(rec.get("in_list_view")),
                in_standard_filter=_coerce_bool(rec.get("in_standard_filter")),
                length=rec.get("length") if isinstance(rec.get("length"), int) else None,
                precision=str(rec["precision"]) if rec.get("precision") is not None else None,
                permlevel=permlevel,
                source=f"custom_field:{app_name}",
            )
            effective.fields = _insert_field_ordered(
                effective.fields, cf_obj, rec.get("insert_after")
            )

        for app_name, ps in property_setters:
            prop = ps.get("property")
            if not isinstance(prop, str) or not prop:
                continue
            new_val = _coerce_prop_value(prop, ps.get("value"))
            target_field = ps.get("field_name")
            if ps.get("doctype_or_field") == "DocType" or not target_field:
                if prop in ALLOWED_DOCTYPE_PROPERTIES and hasattr(effective, prop):
                    old_val = getattr(effective, prop)
                    setattr(effective, prop, new_val)
                    effective.property_overrides.append(
                        PropertyOverride(app_name, None, prop, old_val, new_val)
                    )
            elif isinstance(target_field, str) and target_field in effective.fields:
                fobj = effective.fields[target_field]
                if prop in ALLOWED_FIELD_PROPERTIES and hasattr(fobj, prop):
                    old_val = getattr(fobj, prop)
                    setattr(fobj, prop, new_val)
                    if not fobj.source.startswith("property_setter:"):
                        fobj.source = (
                            f"{fobj.source}+property_setter:{app_name}"
                            if fobj.source != "base"
                            else f"property_setter:{app_name}"
                        )
                    effective.property_overrides.append(
                        PropertyOverride(app_name, target_field, prop, old_val, new_val)
                    )

        # Child table linkage
        if include_child_tables:
            for fname, fobj in effective.fields.items():
                if fobj.fieldtype in ("Table", "Table MultiSelect") and fobj.options:
                    child_dt = fobj.options.strip()
                    if child_dt and child_dt not in visited:
                        child_eff = self.get_effective_doctype(
                            child_dt, include_child_tables=False, include_behavior=include_behavior, _visited=visited
                        )
                        if child_eff is not None:
                            effective.child_tables[fname] = child_eff

        controller_py = os.path.join(base.dir_path, f"{scrub(base.name)}.py")
        ctrl_cls = _controller_class(base.name)
        effective.runtime_fields.update(
            self._extract_controller_runtime_fields(controller_py, ctrl_cls)
        )

        if not include_behavior:
            if _visited is None:
                self._eff_cache[cache_key] = effective
            return effective

        # Behavioral surface: DocType controller + hooks overrides
        effective.controller_methods = [
            method
            for method in self._extract_controller_methods(controller_py)
            if method["class"] == ctrl_cls
        ]

        hooks = self._get_hooks()
        override_chain = hooks.override_doctype_class.get(base.name)
        if override_chain is not None:
            for entry in override_chain.entries:
                resolved = (self.dep_inspector.resolve_indexed(entry.target) if self._indexed_only
                            else self.dep_inspector.resolve_symbol(entry.target))
                if resolved.get("found") and resolved.get("file_path"):
                    ov_cls = entry.target.split(".")[-1]
                    for m in self._extract_controller_methods(resolved["file_path"]):
                        if m["class"] == ov_cls:
                            m["app"] = entry.app_name
                            effective.override_methods.append(m)
                    for fname, rf in self._extract_controller_runtime_fields(resolved["file_path"], ov_cls).items():
                        effective.runtime_fields.setdefault(fname, rf)

        for dt_key in (base.name, "*"):
            for event_name, entries in (hooks.doc_events.get(dt_key) or {}).items():
                bucket = effective.doc_events.setdefault(event_name, [])
                for entry in entries:
                    bucket.append(
                        {
                            "app": entry.app_name,
                            "target": entry.target,
                            "wildcard": dt_key == "*",
                            "line": entry.line,
                        }
                    )

        for entry in hooks.doctype_js.get(base.name, []):
            effective.client_scripts.append(
                {"app": entry.app_name, "path": entry.target, "kind": "form"}
            )
        for entry in hooks.doctype_list_js.get(base.name, []):
            effective.client_scripts.append(
                {"app": entry.app_name, "path": entry.target, "kind": "list"}
            )

        if _visited is None:
            self._eff_cache[cache_key] = effective
        return effective

    @staticmethod
    def get_field_provenance(field: DocTypeField) -> tuple[bool, str | None]:
        """Return (is_custom, source_app) for a merged DocTypeField."""
        return field.is_custom, field.source_app

    def document_bindings(self, file_path: str) -> tuple[dict[str, str], dict[str, str]]:
        """Resolve controller classes and event handlers for this module only."""
        if not file_path or file_path.startswith("<"):
            return {}, {}
        path = normalize_path(file_path)
        snap = self.engine.get_snapshot()
        classes: dict[str, set[str]] = {}
        # The adjacent DocType JSON is already indexed. Avoid walking every
        # controller on the bench or reading the source of unrelated overrides.
        json_path = os.path.splitext(path)[0] + ".json"
        depend_on("file", json_path)
        dt = snap.doctypes.get(snap.file_payloads.get(json_path, {}).get("name"))
        if (
            dt
            and normalize_path(dt.json_path) == json_path
            and os.path.basename(path) == scrub(dt.name) + ".py"
        ):
            classes[_controller_class(dt.name)] = {dt.name}
        module = snap.file_payloads.get(path, {}).get("mod") or self.engine.infer_dotted_module(
            path, snap.discovery.app_paths
        )
        if module:
            depend_on("bindings", module)
        override_bindings, event_bindings = snap.bindings_by_module.get(module, ({}, {}))
        controller_bindings = dict(override_bindings)
        for name, doctypes in classes.items():
            doctype = next(iter(doctypes))
            if name in controller_bindings and controller_bindings[name] != doctype:
                controller_bindings.pop(name)
            else:
                controller_bindings[name] = doctype
        return controller_bindings, event_bindings


def _controller_class(doctype: str) -> str:
    return doctype.replace(" ", "").replace("-", "")

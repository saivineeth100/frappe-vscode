"""CodeLens Service & 5-Tab DocType Inspector Payload Builder (F008, F062, F063, F070)."""

from __future__ import annotations

import ast
from dataclasses import dataclass
from enum import StrEnum
import os
from typing import Any

from lsprotocol import types as lsp
from pygls import uris

from frappe_engine.bench_graph import FrappeEngine
from frappe_engine.hooks_evaluator import evaluate_bench_hooks, get_doctype_hooks
from frappe_engine.models import DocTypeUsageRole
from frappe_engine.schema_merger import SchemaMerger

MAX_GRAPH_NODES = 200
MAX_GRAPH_EDGES = 1000
_REL_FIELDTYPES = frozenset({"Link", "Table", "Table MultiSelect", "Dynamic Link"})
_NON_HOOK_ROLE_ORDER: tuple[DocTypeUsageRole, ...] = (
    DocTypeUsageRole.PY_CALL,
    DocTypeUsageRole.JS_CALL,
    DocTypeUsageRole.SCHEMA_REF,
    DocTypeUsageRole.CUSTOM_REF,
    DocTypeUsageRole.REPORT_REF,
)


def _format_role_lens_title(
    role: DocTypeUsageRole | str, count: int, truncated: bool = False
) -> str:
    n = f"{count}+" if truncated else str(count)
    match role:
        case DocTypeUsageRole.PY_CALL:
            return f"{n} py usage" if count == 1 else f"{n} py usages"
        case DocTypeUsageRole.JS_CALL:
            return f"{n} js usage" if count == 1 else f"{n} js usages"
        case DocTypeUsageRole.SCHEMA_REF:
            return f"{n} schema ref" if count == 1 else f"{n} schema refs"
        case DocTypeUsageRole.CUSTOM_REF:
            return f"{n} custom"
        case DocTypeUsageRole.REPORT_REF:
            return f"{n} report" if count == 1 else f"{n} reports"
        case _:
            return f"{n} {role}"


def _resolve_role_locations_for_doctype(
    engine: FrappeEngine,
    canon_dt: str,
    *,
    max_per_role: int = 200,
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, int], dict[str, bool]]:
    """Collect exact non-hook usage locations per role (strictly excluding hooks)."""
    snap = engine.get_snapshot()
    locations: dict[str, list[dict[str, Any]]] = {r: [] for r in _NON_HOOK_ROLE_ORDER}
    counts: dict[str, int] = {r: 0 for r in _NON_HOOK_ROLE_ORDER}
    truncated: dict[str, bool] = {r: False for r in _NON_HOOK_ROLE_ORDER}
    seen: dict[str, set[tuple[str, int]]] = {r: set() for r in _NON_HOOK_ROLE_ORDER}

    def _add(role: str, fpath: str, line_1based: int) -> None:
        if not fpath or role not in locations:
            return
        line_num = max(1, int(line_1based))
        key = (fpath, line_num)
        if key in seen[role]:
            return
        seen[role].add(key)
        counts[role] += 1
        if len(locations[role]) < max_per_role:
            locations[role].append({"file": fpath, "line": line_num})
        else:
            truncated[role] = True

    # 1. Python call sites & JS references from indexed file_payloads
    for fpath, (_app_name, fkind) in sorted(snap.file_index.items()):
        payload = snap.file_payloads.get(fpath) or {}
        if fkind == "python":
            for call in payload.get("calls") or ():
                if not isinstance(call, dict):
                    continue
                ln = int(call.get("l") or 1)
                if call.get("dt") == canon_dt:
                    _add(DocTypeUsageRole.PY_CALL, fpath, ln)
                for ff_pair in call.get("ff") or ():
                    if isinstance(ff_pair, (list, tuple)) and ff_pair and ff_pair[0] == canon_dt:
                        _add(DocTypeUsageRole.PY_CALL, fpath, ln)
        elif fkind == "js":
            for jref in payload.get("js_refs") or ():
                if isinstance(jref, dict) and jref.get("dt") == canon_dt:
                    _add(DocTypeUsageRole.JS_CALL, fpath, int(jref.get("l") or 1))

    # 2. Schema Link / Table / Table MultiSelect fields pointing to canon_dt
    for other_name in sorted(snap.doctypes.keys()):
        other_dt = snap.doctypes[other_name]
        for fobj in other_dt.fields.values():
            if fobj.fieldtype in ("Link", "Table", "Table MultiSelect") and (fobj.options or "").strip() == canon_dt:
                _add(DocTypeUsageRole.SCHEMA_REF, other_dt.json_path, getattr(fobj, "line", 1) or 1)

    # 3. Customizations (Custom Field / Property Setter)
    for fpath, (_app_name, fkind) in sorted(snap.customization_files.items()):
        if fkind not in ("fixture_json", "custom_json"):
            continue
        raw = (snap.file_payloads.get(fpath) or {}).get("records")
        recs = raw if isinstance(raw, list) else ([raw] if isinstance(raw, dict) else [])
        for rec in recs:
            if not isinstance(rec, dict):
                continue
            rdt = rec.get("doctype")
            if rdt == "Custom Field" and rec.get("dt") == canon_dt:
                _add(DocTypeUsageRole.CUSTOM_REF, fpath, 1)
            elif rdt == "Property Setter" and rec.get("doc_type") == canon_dt:
                _add(DocTypeUsageRole.CUSTOM_REF, fpath, 1)

    # 4. Reports referencing canon_dt
    for rep in sorted(snap.reports.values(), key=lambda r: (r.json_path, r.name)):
        if rep.ref_doctype == canon_dt:
            _add(DocTypeUsageRole.REPORT_REF, rep.json_path, 1)

    # Overlay counts from SQLite references_and_relations when available (respects live buffers)
    qsvc = getattr(engine, "query_service", None)
    if qsvc is not None and hasattr(qsvc, "count_references_by_role"):
        db_counts = qsvc.count_references_by_role("doctype", canon_dt)
        for role in _NON_HOOK_ROLE_ORDER:
            if role in db_counts and counts[role] == 0:
                counts[role] = db_counts[role]

    return locations, counts, truncated


def collect_doctype_non_hook_usages(
    engine: FrappeEngine,
    doctype: str,
    *,
    max_per_role: int = 200,
) -> dict[str, Any]:
    """Return non-hook DocType usage counts and locations grouped by role."""
    base_dt = engine.get_doctype(doctype)
    canon_dt = base_dt.name if base_dt is not None else doctype
    locations, counts, truncated = _resolve_role_locations_for_doctype(
        engine, canon_dt, max_per_role=max_per_role
    )
    return {
        "doctype": canon_dt,
        "total_count": sum(counts.values()),
        "counts": counts,
        "truncated": any(truncated.values()),
        "truncated_by_role": truncated,
        "locations": locations,
    }


def _to_peek_locations(raw_entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for entry in raw_entries:
        fpath = entry.get("file")
        if not fpath:
            continue
        target_uri = uris.from_fs_path(fpath)
        if target_uri:
            out.append({"uri": target_uri, "line": max(0, int(entry.get("line", 1)) - 1)})
    return out


def compute_hooks_py_lenses(
    engine: FrappeEngine,
    *,
    uri: str,
    file_path: str,
    source: str,
) -> list[lsp.CodeLens]:
    """Emit clickable CodeLenses for ``hooks.py`` definitions (excluding the current file)."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []

    current_norm = os.path.normcase(os.path.abspath(file_path)) if file_path else ""
    lenses: list[lsp.CodeLens] = []
    seen_lines: set[tuple[str, int]] = set()
    for node in tree.body:
        target_name: str | None = None
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            target_name = node.targets[0].id
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            target_name = node.target.id
        if not target_name:
            continue
        line_0 = max(0, getattr(node, "lineno", 1) - 1)
        if (target_name, line_0) in seen_lines:
            continue
        seen_lines.add((target_name, line_0))

        info = engine.get_hook_info(target_name)
        if info is None:
            continue
        lens_range = lsp.Range(
            start=lsp.Position(line=line_0, character=0),
            end=lsp.Position(line=line_0, character=0),
        )
        call_sites = (*info.installed_call_sites, *info.custom_call_sites)
        if call_sites:
            site_locs = _to_peek_locations([{"file": s.file_path, "line": s.line} for s in call_sites])
            count = len(site_locs)
            label = f"{count} get_hooks usage" if count == 1 else f"{count} get_hooks usages"
            lenses.append(
                lsp.CodeLens(
                    range=lens_range,
                    command=lsp.Command(
                        title=label,
                        command="frappe-vscode.peekHookLocations",
                        arguments=[uri, line_0, site_locs],
                    ),
                )
            )
        other_defs = [
            u
            for u in (*info.installed_usages, *info.custom_usages)
            if not current_norm or os.path.normcase(os.path.abspath(u.file_path)) != current_norm
        ]
        if other_defs:
            def_locs = _to_peek_locations([{"file": u.file_path, "line": u.line} for u in other_defs])
            count = len(def_locs)
            label = f"{count} other hooks.py"
            lenses.append(
                lsp.CodeLens(
                    range=lens_range,
                    command=lsp.Command(
                        title=label,
                        command="frappe-vscode.peekHookLocations",
                        arguments=[uri, line_0, def_locs],
                    ),
                )
            )
    return lenses


def build_doctype_lenses(
    engine: FrappeEngine,
    *,
    uri: str,
    dt_name: str,
    target_line: int,
    hooks: Any | None = None,
) -> list[lsp.CodeLens]:
    """Emit Frappe Hooks lens (if any) and separate inline non-hook usage lenses for *dt_name*."""
    lenses: list[lsp.CodeLens] = []
    lens_range = lsp.Range(
        start=lsp.Position(line=max(0, target_line), character=0),
        end=lsp.Position(line=max(0, target_line), character=0),
    )

    hooks_obj = hooks if hooks is not None else evaluate_bench_hooks(engine)
    dt_hooks = get_doctype_hooks(hooks_obj, dt_name)
    if dt_hooks["total_count"] > 0:
        parts: list[str] = []
        if dt_hooks["doc_events"]:
            parts.append(f"{len(dt_hooks['doc_events'])} doc_events")
        if dt_hooks["override_doctype_class"]:
            parts.append(f"{len(dt_hooks['override_doctype_class'])} override")
        js_count = (
            len(dt_hooks["doctype_js"])
            + len(dt_hooks["doctype_list_js"])
            + len(dt_hooks["doctype_tree_js"])
            + len(dt_hooks["doctype_calendar_js"])
        )
        if js_count:
            parts.append(f"{js_count} doctype_js")
        perm_count = len(dt_hooks["permission_query_conditions"]) + len(dt_hooks["has_permission"])
        if perm_count:
            parts.append(f"{perm_count} perm_hooks")

        hook_locations: list[dict[str, Any]] = []
        for bucket_key in (
            "doc_events",
            "override_doctype_class",
            "doctype_js",
            "doctype_list_js",
            "doctype_tree_js",
            "doctype_calendar_js",
            "permission_query_conditions",
            "has_permission",
        ):
            hook_locations.extend(_to_peek_locations(dt_hooks[bucket_key]))

        lenses.append(
            lsp.CodeLens(
                range=lens_range,
                command=lsp.Command(
                    title=f"Frappe Hooks ({dt_name}): " + " · ".join(parts),
                    command="frappe-vscode.peekHookLocations",
                    arguments=[uri, max(0, target_line), hook_locations],
                ),
            )
        )

    usages = collect_doctype_non_hook_usages(engine, dt_name)
    if usages["total_count"] == 0:
        lenses.append(
            lsp.CodeLens(
                range=lens_range,
                command=lsp.Command(
                    title=f"Usages ({usages['doctype']}): 0",
                    command="",
                ),
            )
        )
        return lenses

    for role in _NON_HOOK_ROLE_ORDER:
        cnt = usages["counts"].get(role, 0)
        if cnt <= 0:
            continue
        peek_locs = _to_peek_locations(usages["locations"].get(role, []))
        lenses.append(
            lsp.CodeLens(
                range=lens_range,
                command=lsp.Command(
                    title=_format_role_lens_title(
                        role, cnt, truncated=bool(usages["truncated_by_role"].get(role))
                    ),
                    command="frappe-vscode.peekHookLocations",
                    arguments=[uri, max(0, target_line), peek_locs],
                ),
            )
        )
    return lenses


def compute_doctype_json_lenses(
    engine: FrappeEngine,
    *,
    uri: str,
    file_path: str,
    source: str,
) -> list[lsp.CodeLens]:
    """Emit DocType Hooks + separate non-hook usage lenses on a DocType JSON schema file."""
    del file_path
    from frappe_engine.diagnostics.facts.json import JsonObject, JsonString, parse_json_document
    from frappe_engine.spans import SourceMap

    smap = SourceMap(source)
    doc = parse_json_document(source, source_map=smap)
    if doc.errors or not isinstance(doc.root, JsonObject):
        return []
    dt_kind = doc.root.get("doctype")
    dt_name_node = doc.root.get("name")
    if not (
        isinstance(dt_kind, JsonString)
        and dt_kind.value == "DocType"
        and isinstance(dt_name_node, JsonString)
        and dt_name_node.value.strip()
    ):
        return []
    name_line, _ = smap.to_position(dt_name_node.span.start)
    return build_doctype_lenses(
        engine, uri=uri, dt_name=dt_name_node.value.strip(), target_line=name_line
    )


def compute_js_form_lenses(
    engine: FrappeEngine,
    *,
    uri: str,
    file_path: str,
    source: str,
) -> list[lsp.CodeLens]:
    """Emit DocType Hooks + separate non-hook usage lenses on each `frappe.ui.form.on` registration."""
    from frappe_engine.js_analyzer import JSScanStatus, scan_js

    scan = scan_js(source, file_path=file_path, registry=engine.get_registry())
    if scan.status is JSScanStatus.UNAVAILABLE or not scan.analysis.form_handlers:
        return []
    hooks = evaluate_bench_hooks(engine)
    lenses: list[lsp.CodeLens] = []
    seen: set[tuple[str, int]] = set()
    for fh in scan.analysis.form_handlers:
        if not fh.doctype:
            continue
        line_idx = max(0, fh.line - 1)
        if (fh.doctype, line_idx) in seen:
            continue
        seen.add((fh.doctype, line_idx))
        lenses.extend(
            build_doctype_lenses(
                engine, uri=uri, dt_name=fh.doctype, target_line=line_idx, hooks=hooks
            )
        )
    return lenses


@dataclass(frozen=True, slots=True)
class ExecutionChainNode:
    stage: str
    app_name: str
    target: str
    registration_file: str
    registration_line: int
    ambiguous: bool = False


def _dotted_module_for_path(engine: FrappeEngine, file_path: str) -> str | None:
    snap = engine.get_snapshot()
    norm_target = os.path.normcase(os.path.abspath(file_path))
    for app_name, app_root in snap.discovery.app_paths.items():
        pkg_root = os.path.normcase(os.path.abspath(os.path.join(app_root, app_name)))
        if norm_target.startswith(pkg_root + os.sep) and norm_target.endswith(".py"):
            rel = os.path.relpath(os.path.abspath(file_path), os.path.abspath(app_root))
            no_ext = rel[:-3]
            parts = [p for p in no_ext.replace("\\", "/").split("/") if p]
            if parts and parts[-1] == "__init__":
                parts = parts[:-1]
            return ".".join(parts) if parts else None
    return None


class CallableParamKind(StrEnum):
    """Kind of parameter in a top-level Python function signature."""

    POSITIONAL_ONLY = "positional_only"
    POSITIONAL_OR_KEYWORD = "positional_or_keyword"
    KEYWORD_ONLY = "keyword_only"
    VAR_POSITIONAL = "var_positional"
    VAR_KEYWORD = "var_keyword"


def _safe_unparse(node: ast.AST | None) -> str | None:
    if node is None:
        return None
    try:
        return ast.unparse(node)
    except Exception:
        return None


def _format_param_meta(
    arg: ast.arg,
    *,
    kind: CallableParamKind,
    default_node: ast.expr | None = None,
) -> dict[str, Any]:
    variadic = kind in (CallableParamKind.VAR_POSITIONAL, CallableParamKind.VAR_KEYWORD)
    return {
        "name": arg.arg,
        "kind": kind.value,
        "required": (not variadic) and default_node is None,
        "default": _safe_unparse(default_node),
        "annotation": _safe_unparse(arg.annotation),
    }


def _extract_callable_params(func: ast.FunctionDef) -> list[dict[str, Any]]:
    """Extract static AST parameter metadata without importing or executing code."""
    params: list[dict[str, Any]] = []
    positional = [*func.args.posonlyargs, *func.args.args]
    default_offset = len(positional) - len(func.args.defaults)
    posonly_count = len(func.args.posonlyargs)

    for idx, arg in enumerate(positional):
        default_node = func.args.defaults[idx - default_offset] if idx >= default_offset else None
        kind = (
            CallableParamKind.POSITIONAL_ONLY
            if idx < posonly_count
            else CallableParamKind.POSITIONAL_OR_KEYWORD
        )
        params.append(_format_param_meta(arg, kind=kind, default_node=default_node))

    if func.args.vararg is not None:
        params.append(_format_param_meta(func.args.vararg, kind=CallableParamKind.VAR_POSITIONAL))

    for arg, default_node in zip(func.args.kwonlyargs, func.args.kw_defaults, strict=False):
        params.append(
            _format_param_meta(arg, kind=CallableParamKind.KEYWORD_ONLY, default_node=default_node)
        )

    if func.args.kwarg is not None:
        params.append(_format_param_meta(func.args.kwarg, kind=CallableParamKind.VAR_KEYWORD))

    return params


def compute_bench_execute_lenses(
    engine: FrappeEngine,
    *,
    uri: str,
    file_path: str,
    source: str,
) -> list[lsp.CodeLens]:
    """Emit lazy CodeLens items for eligible top-level callables (F008). Never executes.

    Excludes Click CLI / custom bench command definitions (handled separately from `bench execute`).
    """
    from frappe_engine.click_commands import (
        collect_click_imports,
        collect_exported_command_names,
        is_click_or_bench_command_node,
    )

    del uri
    dotted_mod = _dotted_module_for_path(engine, file_path)
    if not dotted_mod:
        return []
    try:
        tree = ast.parse(source, filename=file_path)
    except SyntaxError:
        return []

    imports = collect_click_imports(tree)
    _, exported_commands = collect_exported_command_names(tree, file_path)

    lenses: list[lsp.CodeLens] = []
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef):
            continue
        if node.name.startswith("_"):
            continue
        if is_click_or_bench_command_node(
            node,
            file_path=file_path,
            tree=tree,
            imports=imports,
            exported_commands=exported_commands,
        ):
            continue
        dotted_callable = f"{dotted_mod}.{node.name}"
        line_idx = max(0, node.lineno - 1)
        rng = lsp.Range(
            start=lsp.Position(line=line_idx, character=0),
            end=lsp.Position(line=line_idx, character=0),
        )
        params_meta = _extract_callable_params(node)
        lenses.append(
            lsp.CodeLens(
                range=rng,
                command=lsp.Command(
                    title="▶ bench execute",
                    command="frappe-vscode.benchExecuteCallable",
                    arguments=[dotted_callable, file_path, node.lineno, params_meta],
                ),
            )
        )
    return lenses


def compute_click_command_lenses(
    engine: FrappeEngine,
    *,
    uri: str,
    file_path: str,
    source: str,
) -> list[lsp.CodeLens]:
    """Emit lazy CodeLens items for Click commands under `commands.py` / `commands/`.

    `frappe.utils.bench_helper.get_app_commands` only discovers commands from `<app>.commands`,
    so Click commands defined elsewhere (e.g. `frappe/utils/bench_helper.py` itself) are not
    top-level `bench <cmd>` commands and must not get misleading run lenses.
    """
    from frappe_engine.click_commands import collect_click_command_specs, is_commands_module_path

    del uri
    if not is_commands_module_path(file_path):
        return []
    if not _dotted_module_for_path(engine, file_path):
        return []

    specs = collect_click_command_specs(file_path, source)
    lenses: list[lsp.CodeLens] = []
    for spec in specs:
        line_idx = max(0, spec.lineno - 1)
        rng = lsp.Range(
            start=lsp.Position(line=line_idx, character=0),
            end=lsp.Position(line=line_idx, character=0),
        )
        cmd_label = " ".join(spec.command_path) or spec.name
        lenses.append(
            lsp.CodeLens(
                range=rng,
                command=lsp.Command(
                    title=f"▶ bench {cmd_label}",
                    command="frappe-vscode.runBenchCommand",
                    arguments=[spec.to_dict(), file_path, spec.lineno],
                ),
            )
        )
    return lenses


def compute_execution_chain(engine: FrappeEngine, doctype: str) -> dict[str, Any]:
    """Compute Effective Execution Chain for *doctype* (F062) without executing code."""
    hooks = evaluate_bench_hooks(engine)
    dt_hooks = get_doctype_hooks(hooks, doctype)
    opaque = [
        {
            "hook_name": getattr(o, "hook_name", ""),
            "file_path": getattr(o, "file_path", ""),
            "line": getattr(o, "line", 1),
            "reason": getattr(o, "reason", "dynamic expression"),
        }
        for o in hooks.opaque_hooks
    ]

    dt = engine.get_doctype(doctype)
    controller_path: str | None = None
    if dt is not None and dt.dir_path:
        slug = os.path.basename(dt.dir_path)
        cand = os.path.join(dt.dir_path, f"{slug}.py")
        if os.path.isfile(cand):
            controller_path = cand

    workflows = list(dt_hooks.get("workflow", ()))
    snap = engine.get_snapshot()
    for fpath, (app_name, fkind) in snap.customization_files.items():
        if fkind != "fixture_json":
            continue
        raw = snap.file_payloads.get(fpath, {}).get("records")
        recs = raw if isinstance(raw, list) else ([raw] if isinstance(raw, dict) else [])
        for rec in recs:
            if (
                isinstance(rec, dict)
                and rec.get("doctype") == "Workflow"
                and rec.get("document_type") == doctype
            ):
                wf_name = str(rec.get("workflow_name") or rec.get("name") or "").strip()
                if wf_name:
                    workflows.append(
                        {
                            "app": app_name,
                            "target": wf_name,
                            "file": fpath,
                            "line": 1,
                        }
                    )

    return {
        "doctype": doctype,
        "base_controller": controller_path,
        "override_doctype_class": list(dt_hooks.get("override_doctype_class", ())),
        "extend_doctype_class": list(dt_hooks.get("extend_doctype_class", ())),
        "workflow": workflows,
        "doc_events": list(dt_hooks.get("doc_events", ())),
        "client_scripts": [
            *dt_hooks.get("doctype_js", ()),
            *dt_hooks.get("doctype_list_js", ()),
            *dt_hooks.get("doctype_tree_js", ()),
            *dt_hooks.get("doctype_calendar_js", ()),
        ],
        "permission_hooks": [
            *dt_hooks.get("permission_query_conditions", ()),
            *dt_hooks.get("has_permission", ()),
        ],
        "opaque_hooks": opaque,
        "has_ambiguous_chain": len(dt_hooks.get("override_doctype_class", ())) > 1 or bool(opaque),
    }


def build_bounded_relationship_graph(
    engine: FrappeEngine,
    root_doctype: str,
    *,
    max_nodes: int = MAX_GRAPH_NODES,
    max_edges: int = MAX_GRAPH_EDGES,
) -> dict[str, Any]:
    """Build a bounded, cycle-safe DocType relationship graph (F070)."""
    merger = SchemaMerger(engine)
    eff = merger.get_effective_doctype(root_doctype, include_behavior=False)
    if eff is None:
        return {"root": root_doctype, "nodes": [], "edges": [], "incoming": [], "truncated": False}

    nodes: dict[str, dict[str, Any]] = {
        eff.name: {
            "id": eff.name,
            "app": eff.app_name,
            "module": eff.module,
            "istable": eff.istable,
            "issingle": eff.issingle,
        }
    }
    edges: list[dict[str, Any]] = []
    incoming: list[dict[str, Any]] = []
    truncated = False

    # Outgoing Link / Table / Table MultiSelect / Dynamic Link edges
    for fname, fobj in eff.fields.items():
        if fobj.fieldtype not in _REL_FIELDTYPES:
            continue
        target = fobj.options or ""
        if not target:
            continue
        if len(edges) >= max_edges:
            truncated = True
            break
        if fobj.fieldtype != "Dynamic Link" and target not in nodes:
            if len(nodes) >= max_nodes:
                truncated = True
                continue
            target_dt = engine.get_doctype(target)
            nodes[target] = {
                "id": target,
                "app": target_dt.app_name if target_dt else "unknown",
                "module": target_dt.module if target_dt else "",
                "istable": bool(target_dt.istable) if target_dt else False,
                "issingle": bool(target_dt.issingle) if target_dt else False,
            }
        edges.append(
            {
                "from": eff.name,
                "to": target,
                "fieldname": fname,
                "fieldtype": fobj.fieldtype,
                "direction": "outgoing",
            }
        )

    # Incoming Link / Table / Table MultiSelect edges from other indexed DocTypes
    snap = engine.get_snapshot()
    for other_name in sorted(snap.doctypes.keys()):
        if other_name == eff.name:
            continue
        other_dt = snap.doctypes[other_name]
        for fname, fobj in other_dt.fields.items():
            if fobj.fieldtype not in ("Link", "Table", "Table MultiSelect"):
                continue
            if (fobj.options or "") != eff.name:
                continue
            if len(edges) + len(incoming) >= max_edges:
                truncated = True
                break
            if other_name not in nodes:
                if len(nodes) >= max_nodes:
                    truncated = True
                else:
                    nodes[other_name] = {
                        "id": other_name,
                        "app": other_dt.app_name,
                        "module": other_dt.module,
                        "istable": bool(other_dt.istable),
                        "issingle": bool(other_dt.issingle),
                    }
            incoming.append(
                {
                    "from": other_name,
                    "to": eff.name,
                    "fieldname": fname,
                    "fieldtype": fobj.fieldtype,
                    "direction": "incoming",
                }
            )
        if len(edges) + len(incoming) >= max_edges:
            break

    return {
        "root": eff.name,
        "nodes": list(nodes.values()),
        "edges": edges,
        "incoming": incoming,
        "truncated": truncated,
    }


def build_doctype_inspector_payload(engine: FrappeEngine, doctype: str) -> dict[str, Any] | None:
    """Build unified 5-tab DocType Inspector DTO (F063: Fields, Hooks, Files, Tests, Graph)."""
    merger = SchemaMerger(engine)
    eff = merger.get_effective_doctype(doctype)
    if eff is None:
        return None
    dt = engine.get_doctype(eff.name)
    files: list[dict[str, str]] = []
    tests: list[dict[str, str]] = []
    if dt is not None and dt.dir_path and os.path.isdir(dt.dir_path):
        slug = os.path.basename(dt.dir_path)
        for ext, label in ((".json", "Schema JSON"), (".py", "Controller"), (".js", "Client Script")):
            cand = os.path.join(dt.dir_path, f"{slug}{ext}")
            if os.path.isfile(cand):
                files.append({"label": label, "path": cand})
        test_cand = os.path.join(dt.dir_path, f"test_{slug}.py")
        if os.path.isfile(test_cand):
            tests.append({"label": f"test_{slug}.py", "path": test_cand})

    fields = [
        {
            "fieldname": fname,
            "fieldtype": fobj.fieldtype,
            "label": fobj.label or "",
            "options": fobj.options or "",
            "reqd": bool(fobj.reqd),
            "is_custom": bool(fobj.is_custom),
            "is_runtime": False,
            "source_app": fobj.source_app or eff.app_name,
        }
        for fname, fobj in eff.fields.items()
    ]
    for rf in getattr(eff, "runtime_fields", {}).values():
        fields.append(
            {
                "fieldname": rf.fieldname,
                "fieldtype": "Runtime",
                "label": f"Runtime ({rf.source})",
                "options": "",
                "reqd": False,
                "is_custom": False,
                "is_runtime": True,
                "runtime_source": rf.source,
                "file_path": rf.file_path or "",
                "line": rf.line or 1,
                "source_app": eff.app_name,
            }
        )

    return {
        "doctype": eff.name,
        "app_name": eff.app_name,
        "module": eff.module,
        "istable": eff.istable,
        "issingle": eff.issingle,
        "is_submittable": eff.is_submittable,
        "read_only_static": True,
        "tabs": {
            "fields": fields,
            "property_overrides": len(eff.property_overrides),
            "hooks": compute_execution_chain(engine, eff.name),
            "files": files,
            "tests": tests,
            "graph": build_bounded_relationship_graph(engine, eff.name),
        },
    }

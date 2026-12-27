"""CodeLens Service & 5-Tab DocType Inspector Payload Builder (F008, F062, F063, F070)."""

from __future__ import annotations

import ast
from dataclasses import dataclass
import os
from typing import Any

from lsprotocol import types as lsp

from frappe_engine.bench_graph import FrappeEngine
from frappe_engine.hooks_evaluator import evaluate_bench_hooks, get_doctype_hooks
from frappe_engine.schema_merger import SchemaMerger

MAX_GRAPH_NODES = 200
MAX_GRAPH_EDGES = 1000
_REL_FIELDTYPES = frozenset({"Link", "Table", "Table MultiSelect", "Dynamic Link"})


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


def compute_bench_execute_lenses(
    engine: FrappeEngine,
    *,
    uri: str,
    file_path: str,
    source: str,
) -> list[lsp.CodeLens]:
    """Emit lazy CodeLens items for eligible top-level callables (F008). Never executes."""
    del uri
    dotted_mod = _dotted_module_for_path(engine, file_path)
    if not dotted_mod:
        return []
    try:
        tree = ast.parse(source, filename=file_path)
    except SyntaxError:
        return []

    lenses: list[lsp.CodeLens] = []
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef):
            continue
        if node.name.startswith("_"):
            continue
        dotted_callable = f"{dotted_mod}.{node.name}"
        line_idx = max(0, node.lineno - 1)
        rng = lsp.Range(
            start=lsp.Position(line=line_idx, character=0),
            end=lsp.Position(line=line_idx, character=0),
        )
        lenses.append(
            lsp.CodeLens(
                range=rng,
                command=lsp.Command(
                    title=f"▶ bench execute {dotted_callable}",
                    command="frappe-vscode.benchExecuteCallable",
                    arguments=[dotted_callable, file_path, node.lineno],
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

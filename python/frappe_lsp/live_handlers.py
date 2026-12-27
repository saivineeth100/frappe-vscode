"""LSP route handlers for Live-Site Bridge & Workbench (F067, F069, F080).

Strict security & SoC invariants:
- Static SQLite index is NEVER written by live handlers.
- F067 Record Peeker strictly enforces `frappe.client.get_list` (<= 100 rows, <= 1 MiB)
  and rejects `ignore_permissions=True` or unauthorized sites.
- F069 Compare Metadata preserves missing vs `None` vs `""` and field ordering.
- F080 Prepare Endpoint validates dotted Frappe endpoints, redacts sensitive headers,
  and issues single-use confirmation IDs.
"""

from __future__ import annotations

import asyncio
from dataclasses import asdict
import subprocess
from typing import Any, Callable

from ._params import as_payload_dict
from frappe_engine.bench_bridge import (
    BenchBridge,
    BenchBridgeDisabledError,
    BenchBridgeValidationError,
)
from frappe_engine.live_site import (
    build_record_peek_plan,
    diff_workspace_vs_live_metadata,
    prepare_endpoint_http_request,
)


def _extract_workspace_fields(engine: Any, doctype: str) -> list[dict[str, Any]]:
    """Read merged effective workspace DocType fields (base + workspace Custom Fields / Property Setters)."""
    effective_getter = getattr(engine, "get_effective_doctype", None)
    schema = effective_getter(doctype) if callable(effective_getter) else engine.get_doctype(doctype)
    if schema is None:
        schema = engine.get_doctype(doctype)
    if schema is None:
        return []
    fields: list[dict[str, Any]] = []
    for fld in schema.fields.values():
        entry: dict[str, Any] = {
            "fieldname": fld.fieldname,
            "fieldtype": fld.fieldtype,
            "label": fld.label,
        }
        if fld.options is not None:
            entry["options"] = fld.options
        if fld.reqd:
            entry["reqd"] = fld.reqd
        if fld.fetch_from is not None:
            entry["fetch_from"] = fld.fetch_from
        if fld.default is not None:
            entry["default"] = fld.default
        if fld.hidden:
            entry["hidden"] = fld.hidden
        if fld.read_only:
            entry["read_only"] = fld.read_only
        fields.append(entry)
    return fields


def _extract_workspace_artifacts(engine: Any, doctype: str) -> dict[str, list[str]]:
    """Collect workspace-side Client Scripts, Server Scripts, and Reports linked to `doctype` (read-only)."""
    snap = engine.get_snapshot()
    reports = sorted(
        rep.name
        for rep in getattr(snap, "reports", {}).values()
        if getattr(rep, "ref_doctype", None) == doctype
    )
    hooks = getattr(snap, "merged_hooks", None)
    if hooks is None:
        hooks = getattr(snap, "hooks", None)
    client_scripts: list[str] = []
    if hooks is not None:
        raw_js = getattr(hooks, "doctype_js", {}) or {}
        if isinstance(raw_js, dict) and doctype in raw_js:
            vals = raw_js[doctype]
            items = vals if isinstance(vals, (list, tuple)) else [vals]
            for item in items:
                target = getattr(item, "target", None)
                if isinstance(target, str) and target:
                    client_scripts.append(target)
                elif isinstance(item, str) and item:
                    client_scripts.append(item)
    return {
        "client_scripts": sorted(set(client_scripts)),
        "server_scripts": [],
        "reports": reports,
    }


def handle_peek_records(
    engine: Any,
    params: Any,
    *,
    bridge: BenchBridge | None = None,
    allow_bench_execution: bool = False,
) -> dict[str, Any]:
    """Handle `frappe/live/peekRecords` and `frappe/siteWorkbench/peekRecords` (F067)."""
    payload = as_payload_dict(params)
    site = str(payload.get("site") or "").strip()
    doctype = str(payload.get("doctype") or "").strip()
    raw_fields = payload.get("fields")
    fields = [str(f) for f in raw_fields] if isinstance(raw_fields, list) else ["name", "modified"]
    try:
        limit = int(payload.get("limit", 20))
    except (TypeError, ValueError):
        return {"ok": False, "error": "Invalid row limit; must be an integer between 1 and 100."}
    try:
        start = max(0, int(payload.get("start", 0)))
    except (TypeError, ValueError):
        start = 0
    ignore_permissions = bool(payload.get("ignorePermissions") or payload.get("ignore_permissions"))
    execute = bool(payload.get("execute", False))
    user_confirmed = bool(payload.get("userConfirmed") or payload.get("user_confirmed"))

    plan = build_record_peek_plan(
        site=site,
        doctype=doctype,
        fields=fields,
        limit=limit,
        ignore_permissions=ignore_permissions,
    )
    if not plan.ok:
        return {"ok": False, "plan": asdict(plan), "rows": [], "executed": False, "error": plan.error}

    # Explicit user-confirmed Workbench actions are decoupled from the AI MCP setting `mcp.allowBenchExecution`.
    effective_allow = bool(allow_bench_execution or user_confirmed)
    active_bridge = bridge or BenchBridge(engine, allow_bench_execution=effective_allow)
    try:
        active_bridge._validate_site(plan.site)
        active_bridge._validate_doctype(plan.doctype)
    except BenchBridgeValidationError as exc:
        return {"ok": False, "plan": asdict(plan), "rows": [], "executed": False, "error": str(exc)}

    if not execute:
        return {"ok": True, "plan": asdict(plan), "rows": [], "executed": False, "truncated": False, "start": start}

    try:
        result = active_bridge.peek_live_records(
            site=plan.site,
            doctype=plan.doctype,
            fields=list(plan.fields),
            limit=plan.limit,
            start=start,
        )
    except subprocess.TimeoutExpired:
        return {"ok": False, "plan": asdict(plan), "rows": [], "executed": False, "error": "Live record peek timed out."}
    except (BenchBridgeDisabledError, BenchBridgeValidationError, RuntimeError, ValueError, FileNotFoundError) as exc:
        return {"ok": False, "plan": asdict(plan), "rows": [], "executed": False, "error": str(exc)}

    return {
        "ok": True,
        "plan": asdict(plan),
        "rows": result["rows"],
        "executed": True,
        "truncated": result["truncated"],
        "byte_length": result["byte_length"],
        "start": result.get("start", start),
    }


def _normalize_property_setter_value(prop: str, raw_val: Any) -> Any:
    """Normalize Frappe Property Setter string values for boolean/int DocField properties."""
    if prop in ("reqd", "hidden", "read_only", "unique", "in_list_view", "in_standard_filter"):
        if isinstance(raw_val, bool):
            return raw_val
        if isinstance(raw_val, (int, float)):
            return bool(raw_val)
        if isinstance(raw_val, str):
            low = raw_val.strip().lower()
            if low in ("1", "true", "yes"):
                return True
            if low in ("0", "false", "no", ""):
                return False
        return bool(raw_val)
    if prop in ("permlevel", "length"):
        if raw_val is None or raw_val == "":
            return None if prop == "length" else 0
        try:
            return int(raw_val)
        except (TypeError, ValueError):
            return raw_val
    return raw_val


def _apply_live_customizations_to_fields(
    workspace_fields: list[dict[str, Any]],
    custom_fields: list[dict[str, Any]],
    property_setters: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Derive effective live fields from workspace base + live Custom Fields & Property Setters."""
    live_fields = [dict(f) for f in workspace_fields]
    by_name = {str(f["fieldname"]): f for f in live_fields if "fieldname" in f}

    for cf in custom_fields:
        fname = str(cf.get("fieldname") or "").strip()
        if not fname:
            continue
        if fname in by_name:
            by_name[fname].update({k: v for k, v in cf.items() if k != "insert_after"})
        else:
            entry = {k: v for k, v in cf.items() if k != "insert_after"}
            insert_after = str(cf.get("insert_after") or "").strip()
            inserted = False
            if insert_after:
                for idx, existing in enumerate(live_fields):
                    if existing.get("fieldname") == insert_after:
                        live_fields.insert(idx + 1, entry)
                        inserted = True
                        break
            if not inserted:
                live_fields.append(entry)
            by_name[fname] = entry

    for ps in property_setters:
        fname = str(ps.get("field_name") or "").strip()
        prop = str(ps.get("property") or "").strip()
        if fname and prop and fname in by_name:
            by_name[fname][prop] = _normalize_property_setter_value(prop, ps.get("value"))

    return live_fields


def handle_compare_metadata(
    engine: Any,
    params: Any,
    *,
    bridge: BenchBridge | None = None,
    allow_bench_execution: bool = False,
) -> dict[str, Any]:
    """Handle `frappe/live/compareMetadata` and `frappe/siteWorkbench/compareMetadata` (F069)."""
    payload = as_payload_dict(params)
    site = str(payload.get("site") or "").strip()
    doctype = str(payload.get("doctype") or "").strip()
    if not doctype:
        return {"ok": False, "error": "DocType is required."}

    workspace_fields = _extract_workspace_fields(engine, doctype)
    workspace_artifacts = _extract_workspace_artifacts(engine, doctype)
    raw_live_fields = payload.get("liveFields") if "liveFields" in payload else payload.get("live_fields")
    live_fields: list[dict[str, Any]] | None = None
    live_artifacts: dict[str, Any] = {"client_scripts": [], "server_scripts": [], "reports": []}
    user_confirmed = bool(payload.get("userConfirmed") or payload.get("user_confirmed"))

    if isinstance(raw_live_fields, list):
        live_fields = [f for f in raw_live_fields if isinstance(f, dict)]
    elif bool(payload.get("execute", False)):
        if not site:
            return {"ok": False, "error": "Active site is required to query live metadata."}
        effective_allow = bool(allow_bench_execution or user_confirmed)
        active_bridge = bridge or BenchBridge(engine, allow_bench_execution=effective_allow)
        try:
            customs = active_bridge.inspect_live_customizations(site, doctype)
        except subprocess.TimeoutExpired:
            return {"ok": False, "doctype": doctype, "site": site, "error": "Live metadata comparison timed out."}
        except (BenchBridgeDisabledError, BenchBridgeValidationError, RuntimeError, ValueError, FileNotFoundError) as exc:
            return {"ok": False, "doctype": doctype, "site": site, "error": str(exc)}
        live_fields = _apply_live_customizations_to_fields(
            workspace_fields,
            customs.get("custom_fields") or [],
            customs.get("property_setters") or [],
        )
        live_artifacts = {
            "client_scripts": customs.get("client_scripts") or [],
            "server_scripts": customs.get("server_scripts") or [],
            "reports": customs.get("reports") or [],
        }
    else:
        return {
            "ok": True,
            "doctype": doctype,
            "site": site,
            "executed": False,
            "workspace_field_count": len(workspace_fields),
            "live_field_count": 0,
            "diffs": [],
            "summary": {"added": 0, "missing": 0, "modified": 0, "reordered": 0},
            "artifacts": {"workspace": workspace_artifacts, "live": live_artifacts},
        }

    diffs = diff_workspace_vs_live_metadata(workspace_fields, live_fields)
    summary = {"added": 0, "missing": 0, "modified": 0, "reordered": 0}
    serialized_diffs: list[dict[str, Any]] = []
    for entry in diffs:
        d = asdict(entry)
        d["kind"] = entry.kind.value
        serialized_diffs.append(d)
        if entry.kind.value == "added_in_live":
            summary["added"] += 1
        elif entry.kind.value == "missing_in_live":
            summary["missing"] += 1
        elif entry.kind.value == "modified":
            summary["modified"] += 1
        elif entry.kind.value == "reordered":
            summary["reordered"] += 1

    return {
        "ok": True,
        "doctype": doctype,
        "site": site,
        "executed": True,
        "workspace_field_count": len(workspace_fields),
        "live_field_count": len(live_fields),
        "diffs": serialized_diffs,
        "summary": summary,
        "artifacts": {"workspace": workspace_artifacts, "live": live_artifacts},
    }


def _resolve_whitelisted_override(engine: Any, dotted_endpoint: str) -> list[str]:
    """Return any `override_whitelisted_methods` targets configured in workspace hooks for `dotted_endpoint`."""
    if engine is None or not dotted_endpoint:
        return []
    snap = engine.get_snapshot() if hasattr(engine, "get_snapshot") else None
    hooks = getattr(snap, "merged_hooks", None) if snap is not None else None
    if hooks is None:
        if not hasattr(engine, "get_registry"):
            return []
        from frappe_engine.hooks_evaluator import evaluate_bench_hooks

        hooks = evaluate_bench_hooks(engine)
    chain = hooks.override_whitelisted_methods.get(dotted_endpoint)
    if chain is None:
        return []
    return [str(entry.target) for entry in getattr(chain, "entries", ()) if getattr(entry, "target", None)]


def handle_prepare_endpoint(engine: Any, params: Any) -> dict[str, Any]:
    """Handle `frappe/live/prepareEndpoint` and `frappe/siteWorkbench/prepareEndpoint` (F080)."""
    payload = as_payload_dict(params)
    site = str(payload.get("site") or "").strip()
    dotted = str(payload.get("dottedEndpoint") or payload.get("dotted_endpoint") or "").strip()
    # Enforce target site authorization when running in bench mode
    if engine is not None and site:
        snap = engine.get_snapshot()
        if snap.discovery.mode == "bench" and snap.discovery.sites_dir:
            bridge = BenchBridge(engine, allow_bench_execution=False)
            try:
                bridge._validate_site(site)
            except BenchBridgeValidationError as exc:
                return {"ok": False, "error": str(exc)}

    res = prepare_endpoint_http_request(
        origin=str(payload.get("origin") or ""),
        site=site,
        principal=str(payload.get("principal") or ""),
        dotted_endpoint=dotted,
        verb=str(payload.get("verb") or "POST"),
        headers=payload.get("headers") if isinstance(payload.get("headers"), dict) else None,
    )
    out = asdict(res)
    if out.get("ok"):
        override_targets = _resolve_whitelisted_override(engine, dotted)
        if override_targets:
            out["override_targets"] = override_targets
            out["resolved_endpoint"] = override_targets[-1]
    return out


def register_live_handlers(
    lsp_server: Any,
    get_engine: Callable[[], Any],
    is_bench_execution_allowed: Callable[[], bool],
) -> None:
    """Register Live-Site Bridge & Workbench LSP routes (`F067`, `F069`, `F080`) + `frappe/siteWorkbench/*` aliases."""

    @lsp_server.feature("frappe/live/peekRecords")
    @lsp_server.feature("frappe/siteWorkbench/peekRecords")
    async def live_peek_records_route(params: Any) -> dict[str, Any]:
        return await asyncio.to_thread(
            handle_peek_records,
            get_engine(),
            params,
            allow_bench_execution=is_bench_execution_allowed(),
        )

    @lsp_server.feature("frappe/live/compareMetadata")
    @lsp_server.feature("frappe/siteWorkbench/compareMetadata")
    async def live_compare_metadata_route(params: Any) -> dict[str, Any]:
        return await asyncio.to_thread(
            handle_compare_metadata,
            get_engine(),
            params,
            allow_bench_execution=is_bench_execution_allowed(),
        )

    @lsp_server.feature("frappe/live/prepareEndpoint")
    @lsp_server.feature("frappe/siteWorkbench/prepareEndpoint")
    async def live_prepare_endpoint_route(params: Any) -> dict[str, Any]:
        return await asyncio.to_thread(handle_prepare_endpoint, get_engine(), params)

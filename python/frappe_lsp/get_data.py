"""Bounded paginated internal wire for ``frappe/get_data`` (C03 / SLA-6).

Supports ``app-summary``, ``children``, and ``search`` data types bounded by:
- Max 200 items or 1 MiB per page
- Max 32 active cursors per session (LRU eviction)
- 60-second cursor TTL
- Generation check rejecting stale cursors cleanly
"""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
import json
import secrets
import threading
import time
from typing import Any

DEFAULT_MAX_ITEMS_PER_PAGE = 200
DEFAULT_MAX_PAGE_BYTES = 1024 * 1024  # 1 MiB
DEFAULT_MAX_CURSORS = 32
DEFAULT_CURSOR_TTL_S = 60.0


@dataclass(slots=True)
class _CursorEntry:
    cursor_id: str
    generation: int
    data_type: str
    offset: int
    created_at: float
    last_used: float


class PaginatedDataCursorStore:
    """In-memory bounded cursor store for ``frappe/get_data`` pagination."""

    def __init__(
        self,
        *,
        max_items_per_page: int = DEFAULT_MAX_ITEMS_PER_PAGE,
        max_page_bytes: int = DEFAULT_MAX_PAGE_BYTES,
        max_cursors: int = DEFAULT_MAX_CURSORS,
        ttl_seconds: float = DEFAULT_CURSOR_TTL_S,
    ) -> None:
        self._max_items = max(1, max_items_per_page)
        self._max_bytes = max(256, max_page_bytes)
        self._max_cursors = max(1, max_cursors)
        self._ttl_s = max(1.0, ttl_seconds)
        self._lock = threading.Lock()
        self._cursors: OrderedDict[str, _CursorEntry] = OrderedDict()

    def _prune_locked(self, now: float) -> None:
        expired = [
            cid
            for cid, entry in self._cursors.items()
            if (now - entry.last_used) > self._ttl_s
        ]
        for cid in expired:
            self._cursors.pop(cid, None)
        while len(self._cursors) > self._max_cursors:
            self._cursors.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._cursors.clear()

    def paginate(
        self,
        *,
        generation: int,
        data_type: str,
        items: list[dict[str, Any]],
        cursor: str | None = None,
        coverage: str = "complete",
    ) -> dict[str, Any]:
        """Slice *items* into one bounded page and issue/advance an opaque cursor."""
        now = time.monotonic()
        offset = 0

        with self._lock:
            self._prune_locked(now)
            if cursor is not None:
                entry = self._cursors.pop(cursor, None)
                if entry is None:
                    raise ValueError("Unknown or expired cursor")
                if entry.generation != generation or entry.data_type != data_type:
                    raise ValueError("Stale cursor generation or mismatched dataType")
                offset = entry.offset

        page: list[dict[str, Any]] = []
        used_bytes = 0
        total = len(items)
        idx = offset
        while idx < total and len(page) < self._max_items:
            encoded = json.dumps(items[idx], separators=(",", ":"), ensure_ascii=False).encode("utf-8")
            if page and (used_bytes + len(encoded) + 2) > self._max_bytes:
                break
            page.append(items[idx])
            used_bytes += len(encoded) + 2
            idx += 1

        next_cursor: str | None = None
        if idx < total:
            next_cursor = secrets.token_urlsafe(16)
            with self._lock:
                self._prune_locked(now)
                self._cursors[next_cursor] = _CursorEntry(
                    cursor_id=next_cursor,
                    generation=generation,
                    data_type=data_type,
                    offset=idx,
                    created_at=now,
                    last_used=now,
                )
                self._cursors.move_to_end(next_cursor)
                self._prune_locked(now)

        return {
            "generation": generation,
            "items": page,
            "nextCursor": next_cursor,
            "coverage": coverage,
            "counts": {
                "total": total,
                "returned": len(page),
                "remaining": max(0, total - idx),
            },
        }


def _collect_reports_for_app(snap: Any, app_name: str, module_name: str | None = None) -> list[dict[str, Any]]:
    import os

    reports: list[dict[str, Any]] = []
    indexed_reports = getattr(snap, "reports", None)
    if isinstance(indexed_reports, dict) and indexed_reports:
        for rep in indexed_reports.values():
            if getattr(rep, "app_name", None) != app_name:
                continue
            rep_mod = getattr(rep, "module", "") or "Core"
            if module_name and rep_mod.lower() != module_name.lower():
                continue
            json_path = getattr(rep, "json_path", "") or ""
            dir_path = getattr(rep, "dir_path", "") or (os.path.dirname(json_path) if json_path else "")
            reports.append(
                {
                    "kind": "report",
                    "name": getattr(rep, "name", ""),
                    "app": app_name,
                    "module": rep_mod,
                    "reportType": getattr(rep, "report_type", None) or "Report",
                    "dirPath": dir_path,
                    "jsonPath": json_path,
                }
            )
        reports.sort(key=lambda r: r["name"].lower())
        return reports
    return reports


def _get_effective_fields(engine: Any, snap: Any, dt_obj: Any) -> dict[str, Any]:
    """Return effective DocType fields (base + fixture Custom Fields/Property Setters) without a new index."""
    editor_schemas = getattr(snap, "editor_schemas", None)
    base_map = getattr(editor_schemas, "base", None) if editor_schemas is not None else None
    if isinstance(base_map, dict):
        eff = base_map.get(dt_obj.name)
        if eff is not None and isinstance(getattr(eff, "fields", None), dict):
            return eff.fields
    if getattr(snap, "customization_files", None):
        try:
            from frappe_engine.schema_merger import SchemaMerger

            eff = SchemaMerger(engine).get_effective_doctype(dt_obj.name, include_child_tables=False)
            if eff is not None and isinstance(getattr(eff, "fields", None), dict):
                return eff.fields
        except Exception:
            pass
    return getattr(dt_obj, "fields", {}) or {}


def _effective_field_count(snap: Any, dt_obj: Any) -> int:
    editor_schemas = getattr(snap, "editor_schemas", None)
    base_map = getattr(editor_schemas, "base", None) if editor_schemas is not None else None
    if isinstance(base_map, dict) and dt_obj.name in base_map:
        return len(getattr(base_map[dt_obj.name], "fields", {}) or {})
    return len(getattr(dt_obj, "fields", {}) or {})


def _collect_hooks_for_app(snap: Any, app_name: str) -> dict[str, dict[str, Any]]:
    """Collect expandable hooks and exact file:line entries for *app_name* from WorkspaceState."""
    app_kinds = getattr(snap, "app_kinds", None) or {}
    default_kind = "installed" if app_kinds.get(app_name) == "installed" else "custom"
    hooks: dict[str, dict[str, Any]] = {}
    seen_entries: dict[str, set[tuple[str, str, int, str, str]]] = {}

    def _ensure_hook(hook_name: str) -> dict[str, Any]:
        bucket = hooks.get(hook_name)
        if bucket is None:
            bucket = {
                "name": hook_name,
                "app": app_name,
                "appKind": default_kind,
                "inferredType": None,
                "installedUsageCount": 0,
                "customUsageCount": 0,
                "entries": [],
            }
            hooks[hook_name] = bucket
            seen_entries[hook_name] = set()
        return bucket

    def _add_entry(
        hook_name: str,
        *,
        name: str,
        target: str,
        file_path: str,
        line: int,
        detail_kind: str,
        entry_app: str | None = None,
        entry_app_kind: str | None = None,
    ) -> None:
        if not name:
            return
        line_no = int(line) if line and int(line) > 0 else 1
        dedup = (detail_kind, file_path, line_no, name, target)
        bucket = _ensure_hook(hook_name)
        if dedup in seen_entries[hook_name]:
            return
        seen_entries[hook_name].add(dedup)
        resolved_app = entry_app or app_name
        resolved_kind = (
            entry_app_kind
            if entry_app_kind in ("installed", "custom")
            else ("installed" if app_kinds.get(resolved_app) == "installed" else "custom")
        )
        bucket["entries"].append(
            {
                "kind": "hook_entry",
                "name": name,
                "hookName": hook_name,
                "app": resolved_app,
                "appKind": resolved_kind,
                "target": target,
                "filePath": file_path,
                "line": line_no,
                "detailKind": detail_kind,
            }
        )

    merged = getattr(snap, "merged_hooks", None)
    if merged is not None:
        for dt_name, events in (getattr(merged, "doc_events", None) or {}).items():
            if not isinstance(events, dict):
                continue
            for ev_name, entries in events.items():
                for entry in entries or ():
                    if getattr(entry, "app_name", None) != app_name:
                        continue
                    _add_entry(
                        "doc_events",
                        name=f"{dt_name} · {ev_name}",
                        target=str(getattr(entry, "target", "") or ""),
                        file_path=str(getattr(entry, "file_path", "") or ""),
                        line=int(getattr(entry, "line", 1) or 1),
                        detail_kind="registration",
                    )

        for chain_hook in ("override_doctype_class", "override_whitelisted_methods"):
            mapping = getattr(merged, chain_hook, None) or {}
            for key, chain in mapping.items():
                for entry in getattr(chain, "entries", ()) or ():
                    if getattr(entry, "app_name", None) != app_name:
                        continue
                    _add_entry(
                        chain_hook,
                        name=str(key),
                        target=str(getattr(entry, "target", "") or ""),
                        file_path=str(getattr(entry, "file_path", "") or ""),
                        line=int(getattr(entry, "line", 1) or 1),
                        detail_kind="registration",
                    )

        for list_hook in (
            "extend_doctype_class",
            "workflow",
            "doctype_js",
            "doctype_list_js",
            "doctype_tree_js",
            "doctype_calendar_js",
            "scheduler_events",
            "permission_query_conditions",
            "has_permission",
        ):
            mapping = getattr(merged, list_hook, None) or {}
            for key, entries in mapping.items():
                for entry in entries or ():
                    if getattr(entry, "app_name", None) != app_name:
                        continue
                    _add_entry(
                        list_hook,
                        name=str(key),
                        target=str(getattr(entry, "target", "") or ""),
                        file_path=str(getattr(entry, "file_path", "") or ""),
                        line=int(getattr(entry, "line", 1) or 1),
                        detail_kind="registration",
                    )

        for opaque in getattr(merged, "opaque_hooks", ()) or ():
            if getattr(opaque, "app_name", None) != app_name:
                continue
            hname = str(getattr(opaque, "hook_name", "") or "").strip()
            if not hname:
                continue
            _add_entry(
                hname,
                name=f"{hname} (dynamic)",
                target=str(getattr(opaque, "raw_expr", "") or ""),
                file_path=str(getattr(opaque, "file_path", "") or ""),
                line=int(getattr(opaque, "line", 1) or 1),
                detail_kind="opaque",
            )

    traced_hooks = getattr(snap, "traced_hooks", None)
    if isinstance(traced_hooks, dict):
        for hname, info in traced_hooks.items():
            call_sites = [s for s in getattr(info, "call_sites", ()) if getattr(s, "app_name", None) == app_name]
            app_usages = [u for u in getattr(info, "usages", ()) if getattr(u, "app_name", None) == app_name]
            if call_sites:
                bucket = _ensure_hook(hname)
                if not bucket["inferredType"] and getattr(info, "inferred_type", None):
                    bucket["inferredType"] = info.inferred_type
                installed_usages = tuple(getattr(info, "installed_usages", ()) or ())
                custom_usages = tuple(getattr(info, "custom_usages", ()) or ())
                bucket["installedUsageCount"] = len(installed_usages)
                bucket["customUsageCount"] = len(custom_usages)
                for site in call_sites:
                    dts = tuple(getattr(site, "doctypes", ()) or ())
                    access_kind = str(getattr(site, "access_kind", "direct") or "direct")
                    target = f"{access_kind} · {', '.join(dts[:2])}" if dts else access_kind
                    _add_entry(
                        hname,
                        name=str(getattr(site, "symbol", None) or getattr(site, "module", None) or hname),
                        target=target,
                        file_path=str(getattr(site, "file_path", "") or ""),
                        line=int(getattr(site, "line", 1) or 1),
                        detail_kind="call_site",
                        entry_app=getattr(site, "app_name", app_name),
                        entry_app_kind=getattr(site, "app_kind", default_kind),
                    )
                for usage in installed_usages:
                    u_dts = tuple(getattr(usage, "doctypes", ()) or ())
                    u_targets = tuple(getattr(usage, "targets", ()) or ())
                    u_line = int(getattr(usage, "line", 1) or 1)
                    u_app = str(getattr(usage, "app_name", "") or app_name)
                    _add_entry(
                        hname,
                        name=f"{u_app}/hooks.py:{u_line}",
                        target=", ".join(u_dts[:2] or u_targets[:2]) or "hooks.py",
                        file_path=str(getattr(usage, "file_path", "") or ""),
                        line=u_line,
                        detail_kind="installed_usage",
                        entry_app=u_app,
                        entry_app_kind="installed",
                    )
                for usage in custom_usages:
                    u_dts = tuple(getattr(usage, "doctypes", ()) or ())
                    u_targets = tuple(getattr(usage, "targets", ()) or ())
                    u_line = int(getattr(usage, "line", 1) or 1)
                    u_app = str(getattr(usage, "app_name", "") or app_name)
                    _add_entry(
                        hname,
                        name=f"{u_app}/hooks.py:{u_line}",
                        target=", ".join(u_dts[:2] or u_targets[:2]) or "hooks.py",
                        file_path=str(getattr(usage, "file_path", "") or ""),
                        line=u_line,
                        detail_kind="custom_usage",
                        entry_app=u_app,
                        entry_app_kind="custom",
                    )
            elif app_usages and hname not in hooks:
                for usage in app_usages:
                    u_dts = tuple(getattr(usage, "doctypes", ()) or ())
                    u_targets = tuple(getattr(usage, "targets", ()) or ())
                    u_line = int(getattr(usage, "line", 1) or 1)
                    _add_entry(
                        hname,
                        name=f"{app_name}/hooks.py:{u_line}",
                        target=", ".join(u_dts[:2] or u_targets[:2]) or "hooks.py",
                        file_path=str(getattr(usage, "file_path", "") or ""),
                        line=u_line,
                        detail_kind="registration",
                        entry_app=app_name,
                        entry_app_kind=getattr(usage, "app_kind", default_kind),
                    )

    return hooks


def _format_hook_summary_items(snap: Any, app_name: str, filt_lower: str = "") -> list[dict[str, Any]]:
    hooks = _collect_hooks_for_app(snap, app_name)
    items: list[dict[str, Any]] = []
    for hname in sorted(hooks.keys(), key=lambda s: s.lower()):
        if filt_lower and filt_lower not in hname.lower():
            continue
        bucket = hooks[hname]
        entries = bucket["entries"]
        primary = entries[0] if entries else None
        items.append(
            {
                "kind": "hook",
                "name": hname,
                "app": app_name,
                "appKind": bucket["appKind"],
                "filePath": primary["filePath"] if primary else "",
                "line": primary["line"] if primary else 1,
                "entryCount": len(entries),
                "installedUsageCount": bucket["installedUsageCount"],
                "customUsageCount": bucket["customUsageCount"],
                "inferredType": bucket["inferredType"],
                "hasChildren": len(entries) > 0,
            }
        )
    return items


def execute_get_data(
    engine: Any,
    cursor_store: PaginatedDataCursorStore,
    params: Any,
) -> Any:
    """Execute paginated ``frappe/get_data`` request using SQLite FTS5 for search."""
    import os

    def _get(key: str, default: Any = None) -> Any:
        return params.get(key, default) if isinstance(params, dict) else getattr(params, key, default)

    data_type = _get("dataType")
    snap = engine.get_snapshot()
    generation = int(snap.dto_revision + snap.hooks_revision + snap.customization_revision)
    coverage = "complete" if snap.source_index_ready else "metadata"

    cursor = _get("cursor")
    parent = _get("parent")
    filt = str(_get("filter") or "").strip()
    filt_lower = filt.lower()
    category = str(_get("category") or "").strip().lower()
    browse_category = category if category in ("all", "doctype", "report", "hook") else "all"

    if data_type == "app-summary":
        app_kinds = getattr(snap, "app_kinds", None) or {}
        dt_by_app: dict[str, int] = {}
        mods_by_app: dict[str, set[str]] = {}
        for dt in snap.doctypes.values():
            dt_by_app[dt.app_name] = dt_by_app.get(dt.app_name, 0) + 1
            mods_by_app.setdefault(dt.app_name, set()).add(dt.module or "Core")

        rep_by_app: dict[str, int] = {}
        for rep in (getattr(snap, "reports", None) or {}).values():
            app_n = getattr(rep, "app_name", None)
            if not app_n:
                continue
            rep_by_app[app_n] = rep_by_app.get(app_n, 0) + 1
            mods_by_app.setdefault(app_n, set()).add(getattr(rep, "module", "") or "Core")

        all_app_items: list[dict[str, Any]] = []
        total_doctypes = 0
        total_reports = 0
        total_hooks = 0
        for name in snap.discovery.app_order:
            app_obj = (getattr(snap, "apps", None) or {}).get(name)
            mod_names = set(mods_by_app.get(name, set()))
            if app_obj is not None and isinstance(getattr(app_obj, "modules", None), dict):
                for m_name, m_obj in app_obj.modules.items():
                    if getattr(m_obj, "doctypes", None) or getattr(m_obj, "reports", None):
                        mod_names.add(m_name)
            dt_count = dt_by_app.get(name, 0)
            rep_count = rep_by_app.get(name, 0)
            hook_count = len(_collect_hooks_for_app(snap, name))
            total_doctypes += dt_count
            total_reports += rep_count
            total_hooks += hook_count
            all_app_items.append(
                {
                    "kind": "app",
                    "name": name,
                    "version": snap.discovery.app_versions.get(name),
                    "path": snap.discovery.app_paths.get(name),
                    "appKind": "installed" if app_kinds.get(name) == "installed" else "custom",
                    "moduleCount": len(mod_names),
                    "doctypeCount": dt_count,
                    "reportCount": rep_count,
                    "hookCount": hook_count,
                }
            )

        items = [
            item
            for item in all_app_items
            if (not filt_lower or filt_lower in item["name"].lower())
            and (
                browse_category == "all"
                or (browse_category == "doctype" and item["doctypeCount"] > 0)
                or (browse_category == "report" and item["reportCount"] > 0)
                or (browse_category == "hook" and item["hookCount"] > 0)
            )
        ]
        if browse_category == "all" and (not filt_lower or filt_lower in "bench cli commands"):
            qsvc = getattr(engine, "query_service", None)
            if qsvc is not None and hasattr(qsvc, "get_commands"):
                bench_cli_page = qsvc.get_commands(origin="bench_cli", limit=200)
                if bench_cli_page.items:
                    items.append(
                        {
                            "kind": "commands_group",
                            "name": "Bench CLI",
                            "app": "bench",
                            "commandCount": len(bench_cli_page.items),
                        }
                    )
        page = cursor_store.paginate(
            generation=generation,
            data_type="app-summary",
            items=items,
            cursor=cursor if isinstance(cursor, str) else None,
            coverage=coverage,
        )
        page["totals"] = {
            "apps": len(all_app_items),
            "doctypes": total_doctypes,
            "reports": total_reports,
            "hooks": total_hooks,
        }
        return page

    if data_type == "children":
        parent_str = str(parent or "").strip()
        if parent_str.startswith("hooks:"):
            app_part = parent_str[len("hooks:") :]
            items = [
                h for h in _format_hook_summary_items(snap, app_part, filt_lower)
                if h.get("name") != "scheduler_events"
            ]
        elif parent_str.startswith("commands:"):
            app_part = parent_str[len("commands:") :]
            qsvc = getattr(engine, "query_service", None)
            cmd_items: list[dict[str, Any]] = []
            if qsvc is not None and hasattr(qsvc, "get_commands"):
                cmd_page = (
                    qsvc.get_commands(origin="bench_cli", query=filt or None, limit=200)
                    if app_part == "bench"
                    else qsvc.get_commands(app_id=app_part, query=filt or None, limit=200)
                )
                for cmd in cmd_page.items:
                    try:
                        params_list = json.loads(cmd.params_json) if cmd.params_json else []
                    except ValueError:
                        params_list = []
                    cmd_items.append(
                        {
                            "kind": "command",
                            "name": cmd.command_path or cmd.command_name,
                            "commandName": cmd.command_name,
                            "funcName": cmd.func_name,
                            "commandPath": cmd.command_path.split() if cmd.command_path else [cmd.command_name],
                            "app": cmd.app_id,
                            "origin": cmd.origin,
                            "commandKind": cmd.kind,
                            "isExported": bool(cmd.is_exported),
                            "usesSiteContext": bool(cmd.uses_site_context),
                            "help": cmd.help_text or "",
                            "params": params_list,
                            "filePath": cmd.file_path,
                            "line": cmd.line,
                        }
                    )
            items = cmd_items
        elif parent_str.startswith("scheduler_all:"):
            app_part = parent_str[len("scheduler_all:") :]
            qsvc = getattr(engine, "query_service", None)
            if qsvc is not None and hasattr(qsvc, "get_scheduler_jobs"):
                jobs_res = qsvc.get_scheduler_jobs(app_id=app_part)
                grouped: dict[str, list[Any]] = {}
                for job in jobs_res.value or ():
                    raw_key = f"cron:{job.cron_expr}" if job.cron_expr is not None else job.frequency
                    if (
                        filt_lower
                        and filt_lower not in raw_key.lower()
                        and filt_lower not in job.target_path.lower()
                        and filt_lower not in (job.cron_description or "").lower()
                    ):
                        continue
                    grouped.setdefault(raw_key, []).append(job)

                def _sched_sort_key(item: tuple[str, list[Any]]) -> tuple[int, str]:
                    rk, _ = item
                    return (1, rk.lower()) if rk.startswith("cron:") else (0, rk.lower())

                items = [
                    {
                        "kind": "scheduler_group",
                        "name": (
                            (grp_jobs[0].cron_description or grp_jobs[0].cron_expr or raw_key[5:])
                            if raw_key.startswith("cron:")
                            else raw_key
                        ),
                        "app": app_part,
                        "parentKey": f"scheduler:{app_part}/{raw_key}",
                        "cronExpr": grp_jobs[0].cron_expr or "",
                        "cronValid": grp_jobs[0].cron_valid,
                        "cronError": grp_jobs[0].cron_error or "",
                        "nextRunsUtc": list(grp_jobs[0].next_runs_utc),
                        "jobCount": len(grp_jobs),
                        "filePath": grp_jobs[0].file_path,
                        "line": grp_jobs[0].line,
                    }
                    for raw_key, grp_jobs in sorted(grouped.items(), key=_sched_sort_key)
                ]
            else:
                items = []
        elif parent_str.startswith("scheduler:"):
            rest = parent_str[len("scheduler:") :]
            app_part, _, sched_key = rest.partition("/")
            qsvc = getattr(engine, "query_service", None)
            jobs: list[Any] = []
            if qsvc is not None and hasattr(qsvc, "get_scheduler_jobs"):
                jobs_res = qsvc.get_scheduler_jobs(app_id=app_part)
                jobs = list(jobs_res.value or ())
            leaf_items: list[dict[str, Any]] = []
            for job in jobs:
                raw_key = f"cron:{job.cron_expr}" if job.cron_expr is not None else job.frequency
                if raw_key != sched_key:
                    continue
                target_val = job.target_path
                short_name = target_val.rsplit(".", 1)[-1] if target_val else raw_key
                if filt_lower and filt_lower not in short_name.lower() and filt_lower not in target_val.lower():
                    continue
                leaf_items.append(
                    {
                        "kind": "hook_entry",
                        "hookName": "scheduler_events",
                        "name": short_name,
                        "target": target_val,
                        "app": job.app_id,
                        "detailKind": "invalid_cron" if job.cron_valid is False else "registration",
                        "filePath": job.file_path,
                        "line": job.line,
                        "cronExpr": job.cron_expr or "",
                        "cronDescription": job.cron_description or "",
                        "cronValid": job.cron_valid,
                        "cronError": job.cron_error or "",
                        "nextRunsUtc": list(job.next_runs_utc),
                    }
                )
            items = leaf_items
        elif parent_str.startswith("hook:"):
            rest = parent_str[len("hook:") :]
            app_part, _, hook_name = rest.partition("/")
            if hook_name == "scheduler_events":
                qsvc = getattr(engine, "query_service", None)
                if qsvc is not None and hasattr(qsvc, "get_scheduler_jobs"):
                    jobs_res = qsvc.get_scheduler_jobs(app_id=app_part)
                    grouped: dict[str, list[Any]] = {}
                    for job in jobs_res.value or ():
                        raw_key = f"cron:{job.cron_expr}" if job.cron_expr is not None else job.frequency
                        if filt_lower and filt_lower not in raw_key.lower() and filt_lower not in job.target_path.lower() and filt_lower not in (job.cron_description or "").lower():
                            continue
                        grouped.setdefault(raw_key, []).append(job)
                    if grouped:
                        def _sched_sort_key(item: tuple[str, list[Any]]) -> tuple[int, str]:
                            rk, _ = item
                            return (1, rk.lower()) if rk.startswith("cron:") else (0, rk.lower())

                        items = [
                            {
                                "kind": "scheduler_group",
                                "name": (
                                    (grp_jobs[0].cron_description or grp_jobs[0].cron_expr or raw_key[5:])
                                    if raw_key.startswith("cron:")
                                    else raw_key
                                ),
                                "app": app_part,
                                "parentKey": f"scheduler:{app_part}/{raw_key}",
                                "cronExpr": grp_jobs[0].cron_expr or "",
                                "cronValid": grp_jobs[0].cron_valid,
                                "cronError": grp_jobs[0].cron_error or "",
                                "nextRunsUtc": list(grp_jobs[0].next_runs_utc),
                                "jobCount": len(grp_jobs),
                                "filePath": grp_jobs[0].file_path,
                                "line": grp_jobs[0].line,
                            }
                            for raw_key, grp_jobs in sorted(grouped.items(), key=_sched_sort_key)
                        ]
                    else:
                        items = []
                else:
                    bucket = _collect_hooks_for_app(snap, app_part).get(hook_name)
                    raw_entries = bucket["entries"] if bucket else []
                    items = [
                        entry
                        for entry in raw_entries
                        if not filt_lower
                        or filt_lower in entry["name"].lower()
                        or filt_lower in entry.get("target", "").lower()
                    ]
            else:
                bucket = _collect_hooks_for_app(snap, app_part).get(hook_name)
                raw_entries = bucket["entries"] if bucket else []
                items = [
                    entry
                    for entry in raw_entries
                    if not filt_lower
                    or filt_lower in entry["name"].lower()
                    or filt_lower in entry.get("target", "").lower()
                ]
        elif parent_str.startswith("module:"):
            # parent = "module:<app>/<module>"
            rest = parent_str[len("module:") :]
            app_part, _, mod_part = rest.partition("/")
            dt_items = (
                [
                    {
                        "kind": "doctype",
                        "name": dt.name,
                        "module": dt.module or "Core",
                        "app": dt.app_name,
                        "isChildTable": bool(dt.istable),
                        "isSingle": bool(dt.issingle),
                        "description": dt.description or "",
                        "dirPath": dt.dir_path,
                        "jsonPath": dt.json_path,
                        "fieldCount": _effective_field_count(snap, dt),
                    }
                    for dt in sorted(snap.doctypes.values(), key=lambda d: d.name.lower())
                    if dt.app_name == app_part
                    and (dt.module or "Core") == mod_part
                    and (not filt_lower or filt_lower in dt.name.lower())
                ]
                if browse_category != "report"
                else []
            )
            rep_items = (
                [
                    r
                    for r in _collect_reports_for_app(snap, app_part, mod_part)
                    if not filt_lower or filt_lower in r["name"].lower()
                ]
                if browse_category != "doctype"
                else []
            )
            items = [*dt_items, *rep_items]
        elif parent_str.startswith("doctype:"):
            dt_name = parent_str[len("doctype:") :]
            dt_obj = engine.get_doctype(dt_name)
            items = []
            if dt_obj is not None:
                if dt_obj.dir_path:
                    slug = os.path.basename(dt_obj.dir_path)
                    for fname, label in (
                        (f"{slug}.py", "Controller (.py)"),
                        (f"{slug}.js", "Client Script (.js)"),
                        (f"{slug}.json", "Schema (.json)"),
                        (f"test_{slug}.py", "Tests (test_*.py)"),
                    ):
                        cand = os.path.join(dt_obj.dir_path, fname)
                        if os.path.isfile(cand) and (not filt_lower or filt_lower in fname.lower()):
                            items.append(
                                {
                                    "kind": "file",
                                    "name": fname,
                                    "label": label,
                                    "app": dt_obj.app_name,
                                    "module": dt_obj.module or "Core",
                                    "doctype": dt_obj.name,
                                    "filePath": cand,
                                    "dirPath": dt_obj.dir_path,
                                }
                            )
                eff_fields = _get_effective_fields(engine, snap, dt_obj)
                items.extend(
                    {
                        "kind": "field",
                        "name": fld.fieldname,
                        "fieldtype": fld.fieldtype,
                        "options": fld.options or "",
                        "label": fld.label or "",
                        "reqd": bool(getattr(fld, "reqd", False)),
                        "isCustom": bool(getattr(fld, "is_custom", False)),
                        "source": str(getattr(fld, "source", "base") or "base"),
                        "sourceApp": str(getattr(fld, "source_app", None) or ""),
                        "doctype": dt_obj.name,
                        "app": dt_obj.app_name,
                        "module": dt_obj.module or "Core",
                        "dirPath": dt_obj.dir_path,
                    }
                    for fld in eff_fields.values()
                    if not filt_lower or filt_lower in fld.fieldname.lower()
                )
                try:
                    from frappe_engine.schema_merger import SchemaMerger

                    eff = SchemaMerger(engine).get_effective_doctype(dt_obj.name, include_child_tables=False)
                except Exception:  # pylint: disable=broad-except
                    eff = None
                if eff is not None and getattr(eff, "runtime_fields", None):
                    for rf in eff.runtime_fields.values():
                        if filt_lower and filt_lower not in rf.fieldname.lower():
                            continue
                        items.append(
                            {
                                "kind": "field",
                                "name": rf.fieldname,
                                "fieldtype": "Runtime",
                                "options": "",
                                "label": f"Runtime ({rf.source})",
                                "isRuntime": True,
                                "doctype": dt_obj.name,
                                "app": dt_obj.app_name,
                                "module": dt_obj.module or "Core",
                                "dirPath": dt_obj.dir_path,
                                "filePath": rf.file_path or "",
                                "line": rf.line or 1,
                            }
                        )
        elif parent_str.startswith("app:"):
            app_part = parent_str[len("app:") :]
            if browse_category == "hook":
                items = _format_hook_summary_items(snap, app_part, filt_lower)
            else:
                app_files: list[dict[str, Any]] = []
                if browse_category == "all":
                    app_root = snap.discovery.app_paths.get(app_part)
                    if app_root:
                        pkg_dir = os.path.join(app_root, app_part)
                        for fname, label in (("hooks.py", "App Hooks"), ("patches.txt", "Migration Patches")):
                            cand = os.path.join(pkg_dir, fname)
                            if os.path.isfile(cand) and (not filt_lower or filt_lower in fname.lower()):
                                app_files.append(
                                    {
                                        "kind": "file",
                                        "name": fname,
                                        "label": label,
                                        "app": app_part,
                                        "filePath": cand,
                                        "dirPath": pkg_dir,
                                    }
                                )
                mod_counts: dict[str, list[int]] = {}
                for dt in snap.doctypes.values():
                    if dt.app_name == app_part:
                        m = dt.module or "Core"
                        mod_counts.setdefault(m, [0, 0])[0] += 1
                for rep in _collect_reports_for_app(snap, app_part):
                    m = rep["module"] or "Core"
                    mod_counts.setdefault(m, [0, 0])[1] += 1
                module_items = [
                    {
                        "kind": "module",
                        "name": mod_name,
                        "app": app_part,
                        "doctypeCount": counts[0],
                        "reportCount": counts[1],
                    }
                    for mod_name, counts in sorted(mod_counts.items(), key=lambda kv: kv[0].lower())
                    if (not filt_lower or filt_lower in mod_name.lower())
                    and (
                        browse_category == "all"
                        or (browse_category == "doctype" and counts[0] > 0)
                        or (browse_category == "report" and counts[1] > 0)
                    )
                ]
                hooks_group_items: list[dict[str, Any]] = []
                if browse_category == "all":
                    app_hooks_map = _collect_hooks_for_app(snap, app_part)
                    hook_count = sum(1 for k in app_hooks_map if k != "scheduler_events")
                    if hook_count > 0 and (not filt_lower or filt_lower in "hooks"):
                        hooks_group_items.append(
                            {
                                "kind": "hooks_group",
                                "name": "Hooks",
                                "app": app_part,
                                "hookCount": hook_count,
                            }
                        )
                    qsvc = getattr(engine, "query_service", None)
                    if qsvc is not None and hasattr(qsvc, "get_scheduler_jobs"):
                        jobs_res = qsvc.get_scheduler_jobs(app_id=app_part)
                        job_count = len(jobs_res.value or ())
                        if job_count > 0 and (not filt_lower or filt_lower in "scheduler jobs"):
                            hooks_group_items.append(
                                {
                                    "kind": "scheduler_group",
                                    "name": "Scheduler Jobs",
                                    "app": app_part,
                                    "parentKey": f"scheduler_all:{app_part}",
                                    "jobCount": job_count,
                                }
                            )
                    if qsvc is not None and hasattr(qsvc, "get_commands"):
                        cmd_page = qsvc.get_commands(app_id=app_part, limit=200)
                        if cmd_page.items and (not filt_lower or filt_lower in "commands"):
                            hooks_group_items.append(
                                {
                                    "kind": "commands_group",
                                    "name": "Commands",
                                    "app": app_part,
                                    "commandCount": len(cmd_page.items),
                                }
                            )
                items = [*app_files, *module_items, *hooks_group_items]
        else:
            parent_app = parent_str
            items = [
                {
                    "kind": "doctype",
                    "name": dt.name,
                    "module": dt.module or "Core",
                    "app": dt.app_name,
                    "isChildTable": bool(dt.istable),
                    "isSingle": bool(dt.issingle),
                    "description": dt.description or "",
                    "dirPath": dt.dir_path,
                    "jsonPath": dt.json_path,
                    "fieldCount": _effective_field_count(snap, dt),
                }
                for dt in sorted(snap.doctypes.values(), key=lambda d: d.name.lower())
                if (not parent_app or dt.app_name == parent_app)
                and (not filt_lower or filt_lower in dt.name.lower() or filt_lower in (dt.module or "").lower())
            ]
        return cursor_store.paginate(
            generation=generation,
            data_type="children",
            items=items,
            cursor=cursor if isinstance(cursor, str) else None,
            coverage=coverage,
        )

    if data_type == "search":
        sqlite_store = getattr(engine, "sqlite_store", None)
        search_engine = "metadata"
        items: list[dict[str, Any]] = []
        valid_kinds = {"doctype", "field", "symbol", "endpoint", "hook", "report", "command"}
        filter_kind = category if category in valid_kinds else None
        if sqlite_store is not None and filt:
            try:
                from frappe_engine.storage.sqlite_store import EntitySearchKind

                entity_kind_enum = EntitySearchKind(filter_kind) if filter_kind else None
                fts_hits = sqlite_store.search_fts(filt, entity_kind=entity_kind_enum, limit=200)
                search_engine = "fts5"
                seen_keys: set[tuple[str, str, str]] = set()
                for hit in fts_hits:
                    kind = str(hit.get("entity_kind") or "doctype").lower()
                    if kind not in valid_kinds:
                        kind = "doctype"
                    if filter_kind and kind != filter_kind:
                        continue
                    ek = str(hit.get("entity_key") or "")
                    name = str(hit.get("display_name") or ek or "")
                    owner_dt = ""
                    if kind == "field" and "." in ek:
                        owner_dt, _, fn = ek.partition(".")
                        name = fn or name
                    dedup_key = (kind, owner_dt, name)
                    if not name or dedup_key in seen_keys:
                        continue
                    seen_keys.add(dedup_key)
                    dt_meta = snap.doctypes.get(name) if kind == "doctype" else None
                    rep_meta = snap.reports.get(name) if kind == "report" and isinstance(getattr(snap, "reports", None), dict) else None
                    file_path = str(hit.get("file_path") or "")
                    line_no = int(hit.get("line") or 0) if hit.get("line") else 0
                    if line_no <= 0 and kind in ("symbol", "endpoint") and ek:
                        mod_path, _, sym_name = ek.rpartition(".")
                        mod_node = snap.python_modules.get(mod_path)
                        if mod_node is not None and sym_name in mod_node.symbols:
                            line_no = int(mod_node.symbols[sym_name].line or 1)
                    if line_no <= 0:
                        line_no = 1
                    entry: dict[str, Any] = {
                        "kind": kind,
                        "name": name,
                        "app": (
                            dt_meta.app_name
                            if dt_meta
                            else rep_meta.app_name
                            if rep_meta
                            else str(hit.get("app_id") or "")
                        ),
                        "module": (
                            dt_meta.module
                            if dt_meta
                            else rep_meta.module
                            if rep_meta
                            else str(hit.get("secondary_text") or "")
                        ),
                        "dirPath": (
                            dt_meta.dir_path
                            if dt_meta
                            else getattr(rep_meta, "dir_path", "")
                            if rep_meta
                            else (os.path.dirname(file_path) if file_path else "")
                        ),
                        "jsonPath": (
                            dt_meta.json_path
                            if dt_meta
                            else getattr(rep_meta, "json_path", "")
                            if rep_meta
                            else file_path
                        ),
                        "filePath": file_path or (dt_meta.json_path if dt_meta else ""),
                        "line": line_no,
                    }
                    if kind == "doctype" and dt_meta is not None:
                        entry["isSingle"] = bool(dt_meta.issingle)
                        entry["isChildTable"] = bool(dt_meta.istable)
                        entry["fieldCount"] = _effective_field_count(snap, dt_meta)
                    if kind == "field" and owner_dt:
                        entry["doctype"] = owner_dt
                        owner_meta = snap.doctypes.get(owner_dt)
                        if owner_meta is not None:
                            eff_fld = _get_effective_fields(engine, snap, owner_meta).get(name)
                            if eff_fld is not None:
                                entry["fieldtype"] = eff_fld.fieldtype
                                entry["options"] = eff_fld.options or ""
                                entry["reqd"] = bool(getattr(eff_fld, "reqd", False))
                                entry["isCustom"] = bool(getattr(eff_fld, "is_custom", False))
                                entry["source"] = str(getattr(eff_fld, "source", "base") or "base")
                                entry["sourceApp"] = str(getattr(eff_fld, "source_app", None) or "")
                    items.append(entry)
            except Exception:
                items = []
                search_engine = "metadata"

        if not items:
            search_engine = "metadata"
            if not filter_kind or filter_kind == "doctype":
                items.extend(
                    {
                        "kind": "doctype",
                        "name": dt.name,
                        "app": dt.app_name,
                        "module": dt.module or "Core",
                        "dirPath": dt.dir_path,
                        "jsonPath": dt.json_path,
                        "filePath": dt.json_path,
                        "isSingle": bool(dt.issingle),
                        "isChildTable": bool(dt.istable),
                        "fieldCount": _effective_field_count(snap, dt),
                    }
                    for dt in sorted(snap.doctypes.values(), key=lambda d: d.name.lower())
                    if not filt_lower or filt_lower in dt.name.lower() or filt_lower in (dt.module or "").lower()
                )
            if not filter_kind or filter_kind == "report":
                for rep in sorted(getattr(snap, "reports", {}).values(), key=lambda r: r.name.lower()):
                    if not filt_lower or filt_lower in rep.name.lower() or filt_lower in (rep.module or "").lower():
                        items.append(
                            {
                                "kind": "report",
                                "name": rep.name,
                                "app": rep.app_name,
                                "module": rep.module or "Core",
                                "reportType": getattr(rep, "report_type", None) or "Report",
                                "dirPath": getattr(rep, "dir_path", "") or os.path.dirname(rep.json_path),
                                "jsonPath": rep.json_path,
                                "filePath": rep.json_path,
                            }
                        )
            if not filter_kind or filter_kind == "hook":
                for app_name in snap.discovery.app_order:
                    hooks_map = _collect_hooks_for_app(snap, app_name)
                    for hname in sorted(hooks_map.keys(), key=lambda s: s.lower()):
                        bucket = hooks_map[hname]
                        entries = bucket["entries"]
                        matched = (
                            not filt_lower
                            or filt_lower in hname.lower()
                            or any(
                                filt_lower in e["name"].lower() or filt_lower in e.get("target", "").lower()
                                for e in entries
                            )
                        )
                        if matched:
                            primary = entries[0] if entries else None
                            items.append(
                                {
                                    "kind": "hook",
                                    "name": hname,
                                    "app": app_name,
                                    "appKind": bucket["appKind"],
                                    "filePath": primary["filePath"] if primary else "",
                                    "line": primary["line"] if primary else 1,
                                    "entryCount": len(entries),
                                    "installedUsageCount": bucket["installedUsageCount"],
                                    "customUsageCount": bucket["customUsageCount"],
                                    "inferredType": bucket["inferredType"],
                                    "hasChildren": len(entries) > 0,
                                }
                            )

        page = cursor_store.paginate(
            generation=generation,
            data_type="search",
            items=items,
            cursor=cursor if isinstance(cursor, str) else None,
            coverage=coverage,
        )
        page["searchEngine"] = search_engine
        return page

    return []




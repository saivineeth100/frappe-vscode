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

    if data_type == "app-summary":
        items = [
            {
                "kind": "app",
                "name": name,
                "version": snap.discovery.app_versions.get(name),
                "path": snap.discovery.app_paths.get(name),
            }
            for name in snap.discovery.app_order
            if not filt_lower or filt_lower in name.lower()
        ]
        return cursor_store.paginate(
            generation=generation,
            data_type="app-summary",
            items=items,
            cursor=cursor if isinstance(cursor, str) else None,
            coverage=coverage,
        )

    if data_type == "children":
        parent_str = str(parent or "").strip()
        if parent_str.startswith("module:"):
            # parent = "module:<app>/<module>"
            rest = parent_str[len("module:") :]
            app_part, _, mod_part = rest.partition("/")
            dt_items = [
                {
                    "kind": "doctype",
                    "name": dt.name,
                    "module": dt.module or "Core",
                    "app": dt.app_name,
                    "isChildTable": bool(dt.istable),
                    "isSingle": bool(dt.issingle),
                    "dirPath": dt.dir_path,
                    "jsonPath": dt.json_path,
                    "fieldCount": len(dt.fields),
                }
                for dt in sorted(snap.doctypes.values(), key=lambda d: d.name.lower())
                if dt.app_name == app_part
                and (dt.module or "Core") == mod_part
                and (not filt_lower or filt_lower in dt.name.lower())
            ]
            rep_items = [
                r
                for r in _collect_reports_for_app(snap, app_part, mod_part)
                if not filt_lower or filt_lower in r["name"].lower()
            ]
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
                items.extend(
                    {
                        "kind": "field",
                        "name": fld.fieldname,
                        "fieldtype": fld.fieldtype,
                        "options": fld.options or "",
                        "label": fld.label or "",
                        "doctype": dt_obj.name,
                        "app": dt_obj.app_name,
                        "module": dt_obj.module or "Core",
                        "dirPath": dt_obj.dir_path,
                    }
                    for fld in dt_obj.fields.values()
                    if not filt_lower or filt_lower in fld.fieldname.lower()
                )
        elif parent_str.startswith("app:"):
            app_part = parent_str[len("app:") :]
            app_files: list[dict[str, Any]] = []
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
            items = [
                *app_files,
                *[
                    {
                        "kind": "module",
                        "name": mod_name,
                        "app": app_part,
                        "doctypeCount": counts[0],
                        "reportCount": counts[1],
                    }
                    for mod_name, counts in sorted(mod_counts.items(), key=lambda kv: kv[0].lower())
                    if not filt_lower or filt_lower in mod_name.lower()
                ],
            ]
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
                    "dirPath": dt.dir_path,
                    "jsonPath": dt.json_path,
                    "fieldCount": len(dt.fields),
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
        valid_kinds = {"doctype", "field", "symbol", "endpoint", "hook", "report"}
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
                    if kind == "field" and owner_dt:
                        entry["doctype"] = owner_dt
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
                        "fieldCount": len(dt.fields),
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



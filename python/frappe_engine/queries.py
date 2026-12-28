"""Typed, overlay-aware semantic query ports backed by SQLite v7 + FTS5 (component C07).

Zero full-workspace resident mirrors: queries execute short-lived SQLite read
transactions and overlay active unsaved editor buffers (:class:`OverlayRegistry`)
on the fly. Every lookup records typed :class:`DependencyObservation`s via
``C04`` when called inside a ``collect_observations()`` scope.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
import json
import threading
from typing import Any, Generic, TypeVar

from .dependency_tracking import (
    DependencyKind,
    DependencyObservation,
    record_observation,
)
from .models import RefRole, RefTargetKind, RuntimeField
from .storage.sqlite_store import (
    CommandRow,
    CustomizationRow,
    DocTypeRow,
    EntitySearchKind,
    FieldRow,
    FileContribution,
    HookRow,
    ModuleRow,
    PatchRow,
    ReferenceRow,
    SqliteStore,
    SymbolRow,
)

T = TypeVar("T")


class QueryCoverage(StrEnum):
    """Distinguishes proven presence, proven absence, and incomplete uncertainty."""

    PRESENT = "present"
    ABSENT = "absent"
    UNKNOWN = "unknown"


class ChildParentKind(StrEnum):
    """Supported parent categories for keyset-paginated ``list_children``."""

    APPS = "apps"
    APP_DOCTYPES = "app_doctypes"
    DOCTYPE_FIELDS = "doctype_fields"
    APP_SYMBOLS = "app_symbols"


@dataclass(frozen=True, slots=True)
class QueryResult(Generic[T]):
    """Typed single-entity or collection query outcome with explicit coverage."""

    coverage: QueryCoverage
    value: T | None
    from_overlay: bool = False


@dataclass(frozen=True, slots=True)
class PagedResult(Generic[T]):
    """Keyset-paginated query outcome (never uses SQL ``OFFSET``)."""

    items: tuple[T, ...]
    next_cursor: str | None = None


@dataclass(frozen=True, slots=True)
class EntitySearchHit:
    entity_kind: EntitySearchKind
    entity_key: str
    display_name: str
    secondary_text: str
    file_path: str
    app_id: str


@dataclass(frozen=True, slots=True)
class ChildItem:
    key: str
    label: str
    kind: str
    file_path: str | None = None


@dataclass(frozen=True, slots=True)
class EffectiveSchemaRecord:
    """Merged DocType schema combining base fields + ordered Custom Fields & Property Setters."""

    doctype: DocTypeRow
    fields: tuple[FieldRow, ...]
    customizations_applied: tuple[CustomizationRow, ...] = ()
    runtime_fields: tuple[RuntimeField, ...] = ()


@dataclass(frozen=True, slots=True)
class SchedulerJobRecord:
    """Enriched scheduler_events registration with live cron validation & next-run preview."""

    app_id: str
    file_path: str
    line: int
    frequency: str
    cron_expr: str | None
    target_path: str
    cron_valid: bool | None = None
    cron_error: str | None = None
    cron_description: str | None = None
    next_runs_utc: tuple[str, ...] = ()
    is_opaque: bool = False


@dataclass(frozen=True, slots=True)
class DocTypeLinksRecord:
    """Static source & hook links anchored to a DocType."""

    doctype_name: str
    controller_py: str | None = None
    controller_js: str | None = None
    test_py: str | None = None
    overrides: tuple[str, ...] = ()
    extensions: tuple[str, ...] = ()
    doc_events: tuple[str, ...] = ()
    doctype_js: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ReverseImpactSummary:
    """Bounded reverse-impact lookup summary backed by ``references_and_relations``."""

    target_kind: str
    target_key: str
    total_count: int
    counts_by_role: dict[str, int]
    items: tuple[ReferenceRow, ...]
    next_cursor: str | None = None


class OverlayRegistry:
    """Thread-safe in-memory store for active unsaved editor buffer contributions.

    Overlays are NEVER written to SQLite; they mask committed disk rows for the
    same canonical ``file_path`` during live queries and reconcile on save/close.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._overlays: dict[str, FileContribution] = {}

    def set_overlay(self, file_path: str, contribution: FileContribution) -> None:
        with self._lock:
            self._overlays[file_path] = contribution

    def clear_overlay(self, file_path: str) -> None:
        with self._lock:
            self._overlays.pop(file_path, None)

    def clear_all(self) -> None:
        with self._lock:
            self._overlays.clear()

    def snapshot(self) -> dict[str, FileContribution]:
        with self._lock:
            return dict(self._overlays)

    def masked_paths(self) -> frozenset[str]:
        with self._lock:
            return frozenset(self._overlays.keys())


class SemanticQueryService:
    """Authoritative ``C07`` overlay-aware semantic read ports over :class:`SqliteStore`."""

    def __init__(
        self,
        store: SqliteStore,
        *,
        overlays: OverlayRegistry | None = None,
        index_complete: bool = True,
    ) -> None:
        self._store = store
        self._overlays = overlays if overlays is not None else OverlayRegistry()
        self._index_complete = index_complete

    @property
    def overlays(self) -> OverlayRegistry:
        return self._overlays

    def _app_rank_map(
        self, conn: Any, app_order: Sequence[str] | None
    ) -> dict[str, int]:
        if app_order is not None:
            return {name: idx for idx, name in enumerate(app_order)}
        rows = conn.execute(
            "SELECT app_id, discovered_order FROM apps ORDER BY discovered_order ASC, app_id ASC"
        ).fetchall()
        return {str(r["app_id"]): int(r["discovered_order"]) for r in rows}

    def _miss_coverage(self) -> QueryCoverage:
        return QueryCoverage.ABSENT if self._index_complete else QueryCoverage.UNKNOWN

    def _record(
        self,
        kind: DependencyKind,
        key: str,
        coverage: QueryCoverage,
        *,
        signature: str | None = None,
        from_overlay: bool = False,
        partition: str = "",
    ) -> None:
        state_map = {
            QueryCoverage.PRESENT: "present",
            QueryCoverage.ABSENT: "absent",
            QueryCoverage.UNKNOWN: "unknown",
        }
        record_observation(
            DependencyObservation(
                kind=kind,
                key=key,
                state=state_map[coverage],  # type: ignore[arg-type]
                signature=signature,
                stability="volatile" if from_overlay else "stable",
                partition=partition,
            )
        )

    # -----------------------------------------------------------------------
    # 1. get_doctype
    # -----------------------------------------------------------------------

    def get_doctype(
        self,
        name: str,
        *,
        app_order: Sequence[str] | None = None,
    ) -> QueryResult[DocTypeRow]:
        norm = name.strip()
        overlays = self._overlays.snapshot()
        masked = frozenset(overlays.keys())
        partition = ",".join(app_order) if app_order is not None else ""

        candidates: list[tuple[DocTypeRow, bool]] = []
        for contrib in overlays.values():
            for dt in contrib.doctypes:
                if dt.doctype_name.lower() == norm.lower():
                    candidates.append((dt, True))

        with self._store.read_transaction() as conn:
            ranks = self._app_rank_map(conn, app_order)
            rows = conn.execute(
                """
                SELECT file_path, doctype_name, app_id, module,
                       issingle, istable, is_submittable, is_virtual, payload_json
                FROM doctypes
                WHERE doctype_name = ? COLLATE NOCASE
                """,
                (norm,),
            ).fetchall()
            for r in rows:
                if r["file_path"] in masked:
                    continue
                candidates.append(
                    (
                        DocTypeRow(
                            file_path=r["file_path"],
                            doctype_name=r["doctype_name"],
                            app_id=r["app_id"],
                            module=r["module"],
                            issingle=bool(r["issingle"]),
                            istable=bool(r["istable"]),
                            is_submittable=bool(r["is_submittable"]),
                            is_virtual=bool(r["is_virtual"]),
                            payload_json=r["payload_json"],
                        ),
                        False,
                    )
                )

        if app_order is not None:
            allowed_apps = set(app_order)
            candidates = [c for c in candidates if c[0].app_id in allowed_apps]

        if not candidates:
            cov = self._miss_coverage()
            self._record(DependencyKind.DOCTYPE, norm.lower(), cov, partition=partition)
            return QueryResult(coverage=cov, value=None)

        # Deterministic selection by app_order rank (highest rank wins or first discovered)
        candidates.sort(key=lambda item: (ranks.get(item[0].app_id, 10**9), item[0].file_path))
        chosen, from_overlay = candidates[0]
        self._record(
            DependencyKind.DOCTYPE,
            chosen.doctype_name.lower(),
            QueryCoverage.PRESENT,
            signature=chosen.file_path,
            from_overlay=from_overlay,
            partition=partition,
        )
        return QueryResult(coverage=QueryCoverage.PRESENT, value=chosen, from_overlay=from_overlay)

    # -----------------------------------------------------------------------
    # 2. get_effective_schema
    # -----------------------------------------------------------------------

    def get_effective_schema(
        self,
        doctype_name: str,
        *,
        app_order: Sequence[str] | None = None,
    ) -> QueryResult[EffectiveSchemaRecord]:
        dt_res = self.get_doctype(doctype_name, app_order=app_order)
        if dt_res.value is None:
            return QueryResult(coverage=dt_res.coverage, value=None, from_overlay=dt_res.from_overlay)

        dt = dt_res.value
        overlays = self._overlays.snapshot()
        masked = frozenset(overlays.keys())
        from_overlay = dt_res.from_overlay

        base_fields: list[FieldRow] = []
        if dt.file_path in overlays:
            from_overlay = True
            base_fields.extend(
                fl for fl in overlays[dt.file_path].fields if fl.doctype_name == dt.doctype_name
            )
        else:
            with self._store.read_transaction() as conn:
                f_rows = conn.execute(
                    """
                    SELECT file_path, doctype_name, field_ordinal, fieldname, fieldtype,
                           label, options, reqd, fetch_from, meta_json
                    FROM fields
                    WHERE file_path = ? AND doctype_name = ?
                    ORDER BY field_ordinal ASC
                    """,
                    (dt.file_path, dt.doctype_name),
                ).fetchall()
                for r in f_rows:
                    base_fields.append(
                        FieldRow(
                            file_path=r["file_path"],
                            doctype_name=r["doctype_name"],
                            field_ordinal=int(r["field_ordinal"]),
                            fieldname=r["fieldname"],
                            fieldtype=r["fieldtype"],
                            label=r["label"],
                            options=r["options"],
                            reqd=bool(r["reqd"]),
                            fetch_from=r["fetch_from"],
                            meta_json=r["meta_json"],
                        )
                    )

        # Gather customizations from disk + overlays, ordered by app_order.
        cust_entries: list[tuple[str, CustomizationRow]] = []
        with self._store.read_transaction() as conn:
            ranks = self._app_rank_map(conn, app_order)
            c_rows = conn.execute(
                """
                SELECT c.file_path, f.app_id, c.ordinal, c.target_doctype,
                       c.record_role, c.fieldname, c.property, c.value_json
                FROM customizations c
                JOIN files f ON f.file_path = c.file_path
                WHERE c.target_doctype = ? COLLATE NOCASE
                """,
                (dt.doctype_name,),
            ).fetchall()
            for r in c_rows:
                if r["file_path"] in masked:
                    continue
                cust_entries.append(
                    (
                        str(r["app_id"]),
                        CustomizationRow(
                            file_path=r["file_path"],
                            ordinal=int(r["ordinal"]),
                            target_doctype=r["target_doctype"],
                            record_role=r["record_role"],
                            fieldname=r["fieldname"],
                            property=r["property"],
                            value_json=r["value_json"],
                        ),
                    )
                )

        for contrib in overlays.values():
            for c in contrib.customizations:
                if c.target_doctype.lower() == dt.doctype_name.lower():
                    from_overlay = True
                    cust_entries.append((contrib.file.app_id, c))

        if app_order is not None:
            allowed_apps = set(app_order)
            cust_entries = [e for e in cust_entries if e[0] in allowed_apps]

        # Sort customizations in deterministic app_order -> file_path -> ordinal
        cust_entries.sort(key=lambda item: (ranks.get(item[0], 10**9), item[1].file_path, item[1].ordinal))

        # Apply Custom Fields and Property Setters in order
        field_map: dict[str, FieldRow] = {f.fieldname: f for f in base_fields}
        field_order: list[str] = [f.fieldname for f in base_fields]
        applied: list[CustomizationRow] = []

        for _, cust in cust_entries:
            applied.append(cust)
            if cust.record_role == "custom_field" and cust.fieldname:
                meta = {}
                if cust.value_json:
                    try:
                        parsed = json.loads(cust.value_json)
                        if isinstance(parsed, dict):
                            meta = parsed
                    except json.JSONDecodeError:
                        pass
                cf = FieldRow(
                    file_path=cust.file_path,
                    doctype_name=dt.doctype_name,
                    field_ordinal=len(field_order),
                    fieldname=cust.fieldname,
                    fieldtype=str(meta.get("fieldtype", "Data")),
                    label=str(meta.get("label", cust.fieldname)),
                    options=meta.get("options"),
                    reqd=bool(meta.get("reqd", False)),
                    fetch_from=meta.get("fetch_from"),
                    meta_json=cust.value_json or "{}",
                )
                if cust.fieldname not in field_map:
                    field_order.append(cust.fieldname)
                field_map[cust.fieldname] = cf
            elif cust.record_role == "property_setter" and cust.fieldname and cust.property:
                existing = field_map.get(cust.fieldname)
                if existing is not None and cust.value_json is not None:
                    try:
                        val = json.loads(cust.value_json)
                    except json.JSONDecodeError:
                        val = cust.value_json
                    kwargs: dict[str, Any] = {
                        "file_path": existing.file_path,
                        "doctype_name": existing.doctype_name,
                        "field_ordinal": existing.field_ordinal,
                        "fieldname": existing.fieldname,
                        "fieldtype": existing.fieldtype,
                        "label": existing.label,
                        "options": existing.options,
                        "reqd": existing.reqd,
                        "fetch_from": existing.fetch_from,
                        "meta_json": existing.meta_json,
                    }
                    if cust.property in ("label", "fieldtype", "options", "fetch_from"):
                        kwargs[cust.property] = val
                    elif cust.property == "reqd":
                        kwargs["reqd"] = bool(val)
                    field_map[cust.fieldname] = FieldRow(**kwargs)

        merged_fields = tuple(field_map[fname] for fname in field_order)
        runtime_fields = self._load_controller_runtime_fields(dt, overlays)
        return QueryResult(
            coverage=QueryCoverage.PRESENT,
            value=EffectiveSchemaRecord(
                doctype=dt,
                fields=merged_fields,
                customizations_applied=tuple(applied),
                runtime_fields=runtime_fields,
            ),
            from_overlay=from_overlay,
        )

    def _load_controller_runtime_fields(
        self,
        dt: DocTypeRow,
        overlays: Mapping[str, FileContribution],
    ) -> tuple[RuntimeField, ...]:
        """Load runtime fields persisted on the adjacent DocType controller class symbol."""
        if not dt.file_path:
            return ()
        base_no_ext = dt.file_path[:-5] if dt.file_path.endswith(".json") else dt.file_path
        ctrl_py = base_no_ext + ".py"
        expected_cls = "".join(part.capitalize() for part in dt.doctype_name.replace("-", " ").split())
        syms: Sequence[SymbolRow] = ()
        if ctrl_py in overlays:
            syms = overlays[ctrl_py].symbols
        else:
            with self._store.read_transaction() as conn:
                rows = conn.execute(
                    """
                    SELECT file_path, ordinal, module_name, dotted_path, qualname,
                           owner_class, kind, line, end_line, signature,
                           is_whitelisted, allow_guest, meta_json
                    FROM symbols
                    WHERE file_path = ? AND kind = 'class'
                    """,
                    (ctrl_py,),
                ).fetchall()
                syms = tuple(
                    SymbolRow(
                        file_path=r["file_path"],
                        ordinal=int(r["ordinal"]),
                        module_name=r["module_name"],
                        dotted_path=r["dotted_path"],
                        qualname=r["qualname"],
                        owner_class=r["owner_class"],
                        kind=r["kind"],
                        line=int(r["line"]),
                        end_line=int(r["end_line"]),
                        signature=r["signature"],
                        is_whitelisted=bool(r["is_whitelisted"]),
                        allow_guest=bool(r["allow_guest"]),
                        meta_json=r["meta_json"] or "{}",
                    )
                    for r in rows
                )
        out: dict[str, RuntimeField] = {}
        for sym in syms:
            if sym.kind != "class":
                continue
            if expected_cls and sym.qualname != expected_cls:
                continue
            try:
                meta = json.loads(sym.meta_json) if sym.meta_json else {}
            except (TypeError, ValueError):
                continue
            if not isinstance(meta, dict):
                continue
            for item in meta.get("runtime_fields") or ():
                if not isinstance(item, dict):
                    continue
                fname = item.get("n") or item.get("fieldname")
                if not isinstance(fname, str) or not fname:
                    continue
                src = item.get("s") or item.get("source")
                ln = item.get("l") if "l" in item else item.get("line")
                out.setdefault(
                    fname,
                    RuntimeField(
                        fieldname=fname,
                        source=src if src in ("init_self_get", "init_kwargs") else "init_self_get",
                        file_path=ctrl_py,
                        line=ln if isinstance(ln, int) else None,
                    ),
                )
        return tuple(out.values())

    # -----------------------------------------------------------------------
    # 3. search_entities (FTS5 + keyset pagination)
    # -----------------------------------------------------------------------

    def search_entities(
        self,
        query: str,
        *,
        entity_kind: EntitySearchKind | None = None,
        app_order: Sequence[str] | None = None,
        limit: int = 50,
        after_cursor: str | None = None,
    ) -> PagedResult[EntitySearchHit]:
        page_limit = max(1, min(limit, 200))
        raw_hits = self._store.search_fts(
            query,
            entity_kind=entity_kind,
            app_ids=list(app_order) if app_order is not None else None,
            limit=page_limit + 1 if after_cursor is None else 500,
        )
        masked = self._overlays.masked_paths()
        hits: list[EntitySearchHit] = []
        for r in raw_hits:
            if r["file_path"] in masked:
                continue
            key = str(r["entity_key"])
            if after_cursor is not None and key <= after_cursor:
                continue
            hits.append(
                EntitySearchHit(
                    entity_kind=EntitySearchKind(r["entity_kind"]),
                    entity_key=key,
                    display_name=str(r["display_name"]),
                    secondary_text=str(r["secondary_text"]),
                    file_path=str(r["file_path"]),
                    app_id=str(r["app_id"]),
                )
            )
        has_more = len(hits) > page_limit
        page = tuple(hits[:page_limit])
        next_cursor = page[-1].entity_key if (has_more and page) else None
        return PagedResult(items=page, next_cursor=next_cursor)

    # -----------------------------------------------------------------------
    # 4. list_children (strict keyset pagination without OFFSET)
    # -----------------------------------------------------------------------

    def list_children(
        self,
        parent_kind: ChildParentKind,
        parent_key: str,
        *,
        limit: int = 50,
        after_cursor: str | None = None,
    ) -> PagedResult[ChildItem]:
        page_limit = max(1, min(limit, 200))
        items: list[ChildItem] = []

        with self._store.read_transaction() as conn:
            if parent_kind is ChildParentKind.APPS:
                if after_cursor is not None:
                    rows = conn.execute(
                        "SELECT app_id, name, root_path FROM apps WHERE app_id > ? ORDER BY app_id ASC LIMIT ?",
                        (after_cursor, page_limit + 1),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT app_id, name, root_path FROM apps ORDER BY app_id ASC LIMIT ?",
                        (page_limit + 1,),
                    ).fetchall()
                items = [ChildItem(r["app_id"], r["name"], "app", r["root_path"]) for r in rows]

            elif parent_kind is ChildParentKind.APP_DOCTYPES:
                if after_cursor is not None:
                    rows = conn.execute(
                        """
                        SELECT doctype_name, module, file_path
                        FROM doctypes
                        WHERE app_id = ? AND doctype_name > ?
                        ORDER BY doctype_name ASC
                        LIMIT ?
                        """,
                        (parent_key, after_cursor, page_limit + 1),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        """
                        SELECT doctype_name, module, file_path
                        FROM doctypes
                        WHERE app_id = ?
                        ORDER BY doctype_name ASC
                        LIMIT ?
                        """,
                        (parent_key, page_limit + 1),
                    ).fetchall()
                items = [
                    ChildItem(r["doctype_name"], r["doctype_name"], "doctype", r["file_path"])
                    for r in rows
                ]

            elif parent_kind is ChildParentKind.DOCTYPE_FIELDS:
                if after_cursor is not None:
                    rows = conn.execute(
                        """
                        SELECT fieldname, label, fieldtype, file_path
                        FROM fields
                        WHERE doctype_name = ? AND fieldname > ?
                        ORDER BY fieldname ASC
                        LIMIT ?
                        """,
                        (parent_key, after_cursor, page_limit + 1),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        """
                        SELECT fieldname, label, fieldtype, file_path
                        FROM fields
                        WHERE doctype_name = ?
                        ORDER BY fieldname ASC
                        LIMIT ?
                        """,
                        (parent_key, page_limit + 1),
                    ).fetchall()
                items = [
                    ChildItem(r["fieldname"], r["label"] or r["fieldname"], r["fieldtype"], r["file_path"])
                    for r in rows
                ]

            elif parent_kind is ChildParentKind.APP_SYMBOLS:
                if after_cursor is not None:
                    rows = conn.execute(
                        """
                        SELECT s.dotted_path, s.qualname, s.kind, s.file_path
                        FROM symbols s
                        JOIN files f ON f.file_path = s.file_path
                        WHERE f.app_id = ? AND s.dotted_path > ?
                        ORDER BY s.dotted_path ASC
                        LIMIT ?
                        """,
                        (parent_key, after_cursor, page_limit + 1),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        """
                        SELECT s.dotted_path, s.qualname, s.kind, s.file_path
                        FROM symbols s
                        JOIN files f ON f.file_path = s.file_path
                        WHERE f.app_id = ?
                        ORDER BY s.dotted_path ASC
                        LIMIT ?
                        """,
                        (parent_key, page_limit + 1),
                    ).fetchall()
                items = [
                    ChildItem(r["dotted_path"], r["qualname"], r["kind"], r["file_path"])
                    for r in rows
                ]

        has_more = len(items) > page_limit
        page = tuple(items[:page_limit])
        next_cursor = page[-1].key if (has_more and page) else None
        return PagedResult(items=page, next_cursor=next_cursor)

    # -----------------------------------------------------------------------
    # 5. get_symbol
    # -----------------------------------------------------------------------

    def get_symbol(
        self,
        dotted_path: str,
        *,
        app_order: Sequence[str] | None = None,
    ) -> QueryResult[SymbolRow]:
        overlays = self._overlays.snapshot()
        masked = frozenset(overlays.keys())
        partition = ",".join(app_order) if app_order is not None else ""

        for contrib in overlays.values():
            for sym in contrib.symbols:
                if sym.dotted_path == dotted_path:
                    self._record(
                        DependencyKind.SYMBOL,
                        dotted_path,
                        QueryCoverage.PRESENT,
                        signature=f"{sym.file_path}:{sym.line}",
                        from_overlay=True,
                        partition=partition,
                    )
                    return QueryResult(coverage=QueryCoverage.PRESENT, value=sym, from_overlay=True)

        with self._store.read_transaction() as conn:
            rows = conn.execute(
                """
                SELECT file_path, ordinal, module_name, dotted_path, qualname,
                       owner_class, kind, line, end_line, signature,
                       is_whitelisted, allow_guest, meta_json
                FROM symbols
                WHERE dotted_path = ?
                ORDER BY file_path ASC, ordinal ASC
                """,
                (dotted_path,),
            ).fetchall()
            for r in rows:
                if r["file_path"] in masked:
                    continue
                sym = SymbolRow(
                    file_path=r["file_path"],
                    ordinal=int(r["ordinal"]),
                    module_name=r["module_name"],
                    dotted_path=r["dotted_path"],
                    qualname=r["qualname"],
                    owner_class=r["owner_class"],
                    kind=r["kind"],
                    line=int(r["line"]),
                    end_line=int(r["end_line"]),
                    signature=r["signature"],
                    is_whitelisted=bool(r["is_whitelisted"]),
                    allow_guest=bool(r["allow_guest"]),
                    meta_json=r["meta_json"],
                )
                self._record(
                    DependencyKind.SYMBOL,
                    dotted_path,
                    QueryCoverage.PRESENT,
                    signature=f"{sym.file_path}:{sym.line}",
                    from_overlay=False,
                    partition=partition,
                )
                return QueryResult(coverage=QueryCoverage.PRESENT, value=sym, from_overlay=False)

        cov = self._miss_coverage()
        self._record(DependencyKind.SYMBOL, dotted_path, cov, partition=partition)
        return QueryResult(coverage=cov, value=None)

    # -----------------------------------------------------------------------
    # 6. get_hooks
    # -----------------------------------------------------------------------

    def get_hooks(
        self,
        hook_name: str,
        *,
        doctype_key: str | None = None,
        app_order: Sequence[str] | None = None,
    ) -> QueryResult[tuple[HookRow, ...]]:
        overlays = self._overlays.snapshot()
        masked = frozenset(overlays.keys())
        from_overlay = False
        entries: list[tuple[str, HookRow]] = []

        with self._store.read_transaction() as conn:
            ranks = self._app_rank_map(conn, app_order)
            if doctype_key is not None:
                rows = conn.execute(
                    """
                    SELECT h.file_path, f.app_id, h.ordinal, h.hook_name, h.doctype_key,
                           h.event_name, h.target_path, h.target_kind, h.line, h.is_opaque
                    FROM hooks h
                    JOIN files f ON f.file_path = h.file_path
                    WHERE h.hook_name = ? AND h.doctype_key = ?
                    """,
                    (hook_name, doctype_key),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT h.file_path, f.app_id, h.ordinal, h.hook_name, h.doctype_key,
                           h.event_name, h.target_path, h.target_kind, h.line, h.is_opaque
                    FROM hooks h
                    JOIN files f ON f.file_path = h.file_path
                    WHERE h.hook_name = ?
                    """,
                    (hook_name,),
                ).fetchall()

            for r in rows:
                if r["file_path"] in masked:
                    continue
                entries.append(
                    (
                        str(r["app_id"]),
                        HookRow(
                            file_path=r["file_path"],
                            ordinal=int(r["ordinal"]),
                            hook_name=r["hook_name"],
                            doctype_key=r["doctype_key"],
                            event_name=r["event_name"],
                            target_path=r["target_path"],
                            target_kind=r["target_kind"],
                            line=int(r["line"]),
                            is_opaque=bool(r["is_opaque"]),
                        ),
                    )
                )

        for contrib in overlays.values():
            for h in contrib.hooks:
                if h.hook_name == hook_name and (doctype_key is None or h.doctype_key == doctype_key):
                    from_overlay = True
                    entries.append((contrib.file.app_id, h))

        if app_order is not None:
            allowed = set(app_order)
            entries = [e for e in entries if e[0] in allowed]

        entries.sort(key=lambda item: (ranks.get(item[0], 10**9), item[1].file_path, item[1].ordinal))
        result = tuple(h for _, h in entries)
        cov = QueryCoverage.PRESENT if result else self._miss_coverage()
        dep_key = f"{hook_name}:{doctype_key}" if doctype_key else hook_name
        self._record(DependencyKind.HOOK, dep_key, cov, from_overlay=from_overlay)
        return QueryResult(coverage=cov, value=result, from_overlay=from_overlay)

    # -----------------------------------------------------------------------
    # 7. get_patches
    # -----------------------------------------------------------------------

    def get_patches(self, app_id: str) -> QueryResult[tuple[PatchRow, ...]]:
        overlays = self._overlays.snapshot()
        masked = frozenset(overlays.keys())
        from_overlay = False
        patches: list[PatchRow] = []

        with self._store.read_transaction() as conn:
            rows = conn.execute(
                """
                SELECT file_path, ordinal, app_id, phase, execution_key,
                       module_identity, line, is_inline
                FROM patches
                WHERE app_id = ?
                ORDER BY file_path ASC, ordinal ASC
                """,
                (app_id,),
            ).fetchall()
            for r in rows:
                if r["file_path"] in masked:
                    continue
                patches.append(
                    PatchRow(
                        file_path=r["file_path"],
                        ordinal=int(r["ordinal"]),
                        app_id=r["app_id"],
                        phase=r["phase"],
                        execution_key=r["execution_key"],
                        module_identity=r["module_identity"],
                        line=int(r["line"]),
                        is_inline=bool(r["is_inline"]),
                    )
                )

        for contrib in overlays.values():
            for p in contrib.patches:
                if p.app_id == app_id:
                    from_overlay = True
                    patches.append(p)

        patches.sort(key=lambda p: (p.file_path, p.ordinal))
        res = tuple(patches)
        cov = QueryCoverage.PRESENT if res else self._miss_coverage()
        self._record(DependencyKind.PATCH, app_id, cov, from_overlay=from_overlay)
        return QueryResult(coverage=cov, value=res, from_overlay=from_overlay)

    # -----------------------------------------------------------------------
    # 8. get_references (keyset pagination)
    # -----------------------------------------------------------------------

    def get_references(
        self,
        target_kind: str,
        target_key: str,
        *,
        limit: int = 50,
        after_cursor: str | None = None,
    ) -> PagedResult[ReferenceRow]:
        page_limit = max(1, min(limit, 200))
        masked = self._overlays.masked_paths()
        refs: list[ReferenceRow] = []

        with self._store.read_transaction() as conn:
            rows = conn.execute(
                """
                SELECT file_path, ordinal, source_entity, target_kind, target_key,
                       role, certainty, span_start, span_end, line, col
                FROM references_and_relations
                WHERE target_kind = ? AND target_key = ?
                ORDER BY file_path ASC, ordinal ASC
                """,
                (target_kind, target_key),
            ).fetchall()
            for r in rows:
                if r["file_path"] in masked:
                    continue
                cur_key = f"{r['file_path']}:{r['ordinal']}"
                if after_cursor is not None and cur_key <= after_cursor:
                    continue
                refs.append(
                    ReferenceRow(
                        file_path=r["file_path"],
                        ordinal=int(r["ordinal"]),
                        source_entity=r["source_entity"],
                        target_kind=r["target_kind"],
                        target_key=r["target_key"],
                        role=r["role"],
                        certainty=r["certainty"],
                        span_start=int(r["span_start"]),
                        span_end=int(r["span_end"]),
                        line=int(r["line"] or 1),
                        col=int(r["col"] or 0),
                    )
                )

        for contrib in self._overlays.snapshot().values():
            for ref in contrib.references:
                if ref.target_kind == target_kind and ref.target_key == target_key:
                    cur_key = f"{ref.file_path}:{ref.ordinal}"
                    if after_cursor is None or cur_key > after_cursor:
                        refs.append(ref)

        refs.sort(key=lambda r: (r.file_path, r.ordinal))
        has_more = len(refs) > page_limit
        page = tuple(refs[:page_limit])
        next_cursor = f"{page[-1].file_path}:{page[-1].ordinal}" if (has_more and page) else None
        return PagedResult(items=page, next_cursor=next_cursor)

    def count_references_by_role(
        self,
        target_kind: str,
        target_key: str,
    ) -> dict[str, int]:
        """Return reference counts grouped by role via idx_refs_target, respecting overlays."""
        masked = self._overlays.masked_paths()
        counts: dict[str, int] = {}
        with self._store.read_transaction() as conn:
            rows = conn.execute(
                """
                SELECT file_path, role
                FROM references_and_relations
                WHERE target_kind = ? AND target_key = ?
                """,
                (target_kind, target_key),
            ).fetchall()
            for r in rows:
                if r["file_path"] in masked:
                    continue
                role = str(r["role"])
                counts[role] = counts.get(role, 0) + 1
        for contrib in self._overlays.snapshot().values():
            for ref in contrib.references:
                if ref.target_kind == target_kind and ref.target_key == target_key:
                    counts[ref.role] = counts.get(ref.role, 0) + 1
        return counts

    # -----------------------------------------------------------------------
    # 9. get_relationships
    # -----------------------------------------------------------------------

    def get_relationships(
        self,
        doctype_name: str,
        *,
        limit: int = 100,
    ) -> QueryResult[tuple[ReferenceRow, ...]]:
        masked = self._overlays.masked_paths()
        rels: list[ReferenceRow] = []
        with self._store.read_transaction() as conn:
            rows = conn.execute(
                """
                SELECT file_path, ordinal, source_entity, target_kind, target_key,
                       role, certainty, span_start, span_end, line, col
                FROM references_and_relations
                WHERE source_entity = ? OR (target_kind = 'doctype' AND target_key = ?)
                ORDER BY file_path ASC, ordinal ASC
                LIMIT ?
                """,
                (doctype_name, doctype_name, max(1, min(limit, 1000))),
            ).fetchall()
            for r in rows:
                if r["file_path"] in masked:
                    continue
                rels.append(
                    ReferenceRow(
                        file_path=r["file_path"],
                        ordinal=int(r["ordinal"]),
                        source_entity=r["source_entity"],
                        target_kind=r["target_kind"],
                        target_key=r["target_key"],
                        role=r["role"],
                        certainty=r["certainty"],
                        span_start=int(r["span_start"]),
                        span_end=int(r["span_end"]),
                        line=int(r["line"] or 1),
                        col=int(r["col"] or 0),
                    )
                )

        from_overlay = False
        for contrib in self._overlays.snapshot().values():
            for ref in contrib.references:
                if ref.source_entity == doctype_name or (
                    ref.target_kind == "doctype" and ref.target_key == doctype_name
                ):
                    from_overlay = True
                    rels.append(ref)

        res = tuple(rels[:limit])
        cov = QueryCoverage.PRESENT if res else self._miss_coverage()
        return QueryResult(coverage=cov, value=res, from_overlay=from_overlay)

    # -----------------------------------------------------------------------
    # 10. get_commands (workspace-priority override over static bench_cli)
    # -----------------------------------------------------------------------

    def get_commands(
        self,
        *,
        app_id: str | None = None,
        origin: str | None = None,
        exported_only: bool = False,
        query: str | None = None,
        limit: int = 100,
        after_cursor: str | None = None,
    ) -> PagedResult[CommandRow]:
        """Return indexed Click/bench commands, falling back to static ``bench_cli`` only without a live bench repo."""
        from .click_commands import CommandOrigin

        page_limit = max(1, min(limit, 500))
        overlays = self._overlays.snapshot()
        masked = frozenset(overlays.keys())
        rows_out: list[CommandRow] = []

        with self._store.read_transaction() as conn:
            db_rows = conn.execute(
                """
                SELECT file_path, ordinal, app_id, origin, command_name, command_path,
                       kind, func_name, parent_group, is_exported, uses_site_context,
                       help_text, line, end_line, params_json
                FROM commands
                ORDER BY app_id ASC, command_path ASC, file_path ASC, ordinal ASC
                """
            ).fetchall()
            for r in db_rows:
                if r["file_path"] in masked:
                    continue
                rows_out.append(
                    CommandRow(
                        file_path=r["file_path"],
                        ordinal=int(r["ordinal"]),
                        app_id=r["app_id"],
                        origin=r["origin"],
                        command_name=r["command_name"],
                        command_path=r["command_path"],
                        kind=r["kind"],
                        func_name=r["func_name"],
                        parent_group=r["parent_group"],
                        is_exported=bool(r["is_exported"]),
                        uses_site_context=bool(r["uses_site_context"]),
                        help_text=r["help_text"],
                        line=int(r["line"]),
                        end_line=int(r["end_line"]),
                        params_json=r["params_json"] or "[]",
                    )
                )

        for contrib in overlays.values():
            rows_out.extend(contrib.commands)

        has_live_bench_repo = any(c.origin == CommandOrigin.BENCH_CLI.value for c in rows_out)
        want_bundled_bench = (
            not has_live_bench_repo
            and origin in (None, CommandOrigin.BENCH_CLI.value)
            and app_id in (None, "bench")
        )
        if want_bundled_bench:
            from .registry.bench_cli import BENCH_CLI_COMMANDS, BENCH_CLI_SOURCE_FILES

            for idx, spec in enumerate(BENCH_CLI_COMMANDS):
                src_file = BENCH_CLI_SOURCE_FILES.get(spec.command_path, "bench/commands/__init__.py")
                rows_out.append(
                    CommandRow(
                        file_path=src_file,
                        ordinal=idx,
                        app_id="bench",
                        origin=CommandOrigin.BENCH_CLI.value,
                        command_name=spec.name,
                        command_path=" ".join(spec.command_path) or spec.name,
                        kind=spec.kind.value,
                        func_name=spec.func_name,
                        parent_group=spec.parent_group_name,
                        is_exported=spec.is_exported,
                        uses_site_context=spec.uses_site_context,
                        help_text=spec.help,
                        line=spec.lineno,
                        end_line=spec.end_lineno,
                        params_json=json.dumps([p.to_dict() for p in spec.params], separators=(",", ":")),
                    )
                )

        q_lower = query.strip().lower() if query else ""
        filtered: list[CommandRow] = []
        for cmd in rows_out:
            if app_id is not None and cmd.app_id != app_id:
                continue
            if origin is not None and cmd.origin != origin:
                continue
            if exported_only and not cmd.is_exported:
                continue
            if q_lower and q_lower not in cmd.command_path.lower() and q_lower not in (cmd.help_text or "").lower():
                continue
            cur_key = f"{cmd.origin}:{cmd.app_id}:{cmd.command_path}:{cmd.file_path}:{cmd.ordinal}"
            if after_cursor is not None and cur_key <= after_cursor:
                continue
            filtered.append(cmd)

        filtered.sort(key=lambda c: (c.origin, c.app_id, c.command_path, c.file_path, c.ordinal))
        has_more = len(filtered) > page_limit
        page = tuple(filtered[:page_limit])
        next_cursor = (
            f"{page[-1].origin}:{page[-1].app_id}:{page[-1].command_path}:{page[-1].file_path}:{page[-1].ordinal}"
            if (has_more and page)
            else None
        )
        return PagedResult(items=page, next_cursor=next_cursor)

    # -----------------------------------------------------------------------
    # 11. get_scheduler_jobs (reads existing hooks rows + enriches via cron.py)
    # -----------------------------------------------------------------------

    def get_scheduler_jobs(
        self,
        *,
        app_id: str | None = None,
        app_order: Sequence[str] | None = None,
        frequency: str | None = None,
        invalid_cron_only: bool = False,
    ) -> QueryResult[tuple[SchedulerJobRecord, ...]]:
        from .cron import describe_cron, next_cron_runs, validate_cron

        overlays = self._overlays.snapshot()
        masked = frozenset(overlays.keys())
        from_overlay = False
        raw_entries: list[tuple[str, HookRow]] = []

        with self._store.read_transaction() as conn:
            ranks = self._app_rank_map(conn, app_order)
            rows = conn.execute(
                """
                SELECT h.file_path, f.app_id, h.ordinal, h.hook_name, h.doctype_key,
                       h.event_name, h.target_path, h.target_kind, h.line, h.is_opaque
                FROM hooks h
                JOIN files f ON f.file_path = h.file_path
                WHERE h.hook_name = 'scheduler_events'
                """
            ).fetchall()
            for r in rows:
                if r["file_path"] in masked:
                    continue
                raw_entries.append(
                    (
                        str(r["app_id"]),
                        HookRow(
                            file_path=r["file_path"],
                            ordinal=int(r["ordinal"]),
                            hook_name=r["hook_name"],
                            doctype_key=r["doctype_key"],
                            event_name=r["event_name"],
                            target_path=r["target_path"],
                            target_kind=r["target_kind"],
                            line=int(r["line"]),
                            is_opaque=bool(r["is_opaque"]),
                        ),
                    )
                )

        for contrib in overlays.values():
            for h in contrib.hooks:
                if h.hook_name == "scheduler_events":
                    from_overlay = True
                    raw_entries.append((contrib.file.app_id, h))

        raw_entries.sort(key=lambda item: (ranks.get(item[0], 10**9), item[1].file_path, item[1].ordinal))
        jobs: list[SchedulerJobRecord] = []
        freq_filter = frequency.strip().lower() if frequency else None
        for entry_app, h in raw_entries:
            if app_id is not None and entry_app != app_id:
                continue
            if app_order is not None and entry_app not in app_order:
                continue
            ev = h.event_name or ""
            is_cron = ev.startswith("cron:")
            job_freq = "cron" if is_cron else ev
            if freq_filter and job_freq.lower() != freq_filter:
                continue
            cron_expr = ev[5:] if is_cron else None
            cron_valid: bool | None = None
            cron_error: str | None = None
            cron_desc: str | None = None
            next_runs: tuple[str, ...] = ()
            if cron_expr is not None:
                vres = validate_cron(cron_expr)
                cron_valid = vres.valid
                cron_error = vres.error
                if vres.valid:
                    cron_desc = describe_cron(cron_expr)
                    next_runs = tuple(dt.isoformat() for dt in next_cron_runs(cron_expr, count=3))
            if invalid_cron_only and cron_valid is not False:
                continue
            jobs.append(
                SchedulerJobRecord(
                    app_id=entry_app,
                    file_path=h.file_path,
                    line=h.line,
                    frequency=job_freq,
                    cron_expr=cron_expr,
                    target_path=h.target_path,
                    cron_valid=cron_valid,
                    cron_error=cron_error,
                    cron_description=cron_desc,
                    next_runs_utc=next_runs,
                    is_opaque=h.is_opaque,
                )
            )
        result = tuple(jobs)
        cov = QueryCoverage.PRESENT if result else self._miss_coverage()
        return QueryResult(coverage=cov, value=result, from_overlay=from_overlay)

    # -----------------------------------------------------------------------
    # 12. get_app_modules (modules.txt + legacy desktop.py)
    # -----------------------------------------------------------------------

    def get_app_modules(
        self,
        app_id: str | None = None,
        *,
        source_kind: str | None = None,
    ) -> QueryResult[tuple[ModuleRow, ...]]:
        overlays = self._overlays.snapshot()
        masked = frozenset(overlays.keys())
        from_overlay = False
        out: list[ModuleRow] = []

        with self._store.read_transaction() as conn:
            sql = [
                "SELECT file_path, ordinal, app_id, module_name, module_slug, source_kind,",
                "       label, icon, color, link, description, line",
                "FROM modules",
            ]
            clauses: list[str] = []
            params: list[Any] = []
            if app_id is not None:
                clauses.append("app_id = ?")
                params.append(app_id)
            if source_kind is not None:
                clauses.append("source_kind = ?")
                params.append(source_kind)
            if clauses:
                sql.append("WHERE " + " AND ".join(clauses))
            sql.append("ORDER BY app_id ASC, source_kind ASC, ordinal ASC")
            for r in conn.execute(" ".join(sql), params).fetchall():
                if r["file_path"] in masked:
                    continue
                out.append(
                    ModuleRow(
                        file_path=r["file_path"],
                        ordinal=int(r["ordinal"]),
                        app_id=r["app_id"],
                        module_name=r["module_name"],
                        module_slug=r["module_slug"],
                        source_kind=r["source_kind"],
                        label=r["label"],
                        icon=r["icon"],
                        color=r["color"],
                        link=r["link"],
                        description=r["description"],
                        line=int(r["line"]),
                    )
                )

        for contrib in overlays.values():
            for m in contrib.modules:
                if app_id is not None and m.app_id != app_id:
                    continue
                if source_kind is not None and m.source_kind != source_kind:
                    continue
                from_overlay = True
                out.append(m)

        out.sort(key=lambda m: (m.app_id, m.source_kind, m.ordinal, m.file_path))
        result = tuple(out)
        cov = QueryCoverage.PRESENT if result else self._miss_coverage()
        return QueryResult(coverage=cov, value=result, from_overlay=from_overlay)

    # -----------------------------------------------------------------------
    # 13. get_doctype_links
    # -----------------------------------------------------------------------

    def get_doctype_links(self, doctype_name: str) -> QueryResult[DocTypeLinksRecord]:
        rels_res = self.get_relationships(doctype_name, limit=500)
        rels = rels_res.value or ()
        controller_py: str | None = None
        controller_js: str | None = None
        test_py: str | None = None
        overrides: list[str] = []
        extensions: list[str] = []
        doc_events: list[str] = []
        doctype_js: list[str] = []

        for r in rels:
            if r.target_kind == RefTargetKind.CONTROLLER_PY.value and r.source_entity == doctype_name:
                controller_py = r.target_key
            elif r.target_kind == RefTargetKind.CONTROLLER_JS.value and r.source_entity == doctype_name:
                controller_js = r.target_key
            elif r.target_kind == RefTargetKind.TEST_PY.value and r.source_entity == doctype_name:
                test_py = r.target_key
            elif r.role == RefRole.CONTROLLER_OVERRIDE.value:
                overrides.append(r.source_entity)
            elif r.role == RefRole.CONTROLLER_EXTEND.value:
                extensions.append(r.source_entity)
            elif r.role == RefRole.DOC_EVENT_LINK.value:
                doc_events.append(r.source_entity)
            elif r.role == RefRole.DOCTYPE_JS_LINK.value:
                doctype_js.append(r.source_entity)

        has_any = any((controller_py, controller_js, test_py, overrides, extensions, doc_events, doctype_js))
        if not has_any:
            return QueryResult(coverage=self._miss_coverage(), value=None, from_overlay=rels_res.from_overlay)
        return QueryResult(
            coverage=QueryCoverage.PRESENT,
            value=DocTypeLinksRecord(
                doctype_name=doctype_name,
                controller_py=controller_py,
                controller_js=controller_js,
                test_py=test_py,
                overrides=tuple(overrides),
                extensions=tuple(extensions),
                doc_events=tuple(doc_events),
                doctype_js=tuple(doctype_js),
            ),
            from_overlay=rels_res.from_overlay,
        )

    # -----------------------------------------------------------------------
    # 14. get_reverse_impact
    # -----------------------------------------------------------------------

    def get_reverse_impact(
        self,
        target_kind: str,
        target_key: str,
        *,
        role: str | None = None,
        limit: int = 50,
        after_cursor: str | None = None,
    ) -> ReverseImpactSummary:
        counts = self.count_references_by_role(target_kind, target_key)
        page = self.get_references(target_kind, target_key, limit=limit, after_cursor=after_cursor)
        items = tuple(r for r in page.items if role is None or r.role == role)
        total = counts.get(role, 0) if role is not None else sum(counts.values())
        return ReverseImpactSummary(
            target_kind=target_kind,
            target_key=target_key,
            total_count=total,
            counts_by_role=counts,
            items=items,
            next_cursor=page.next_cursor,
        )

"""Read-only lookup adapter bridging legacy :class:`FrappeEngine` snapshots to C07 query ports.

Allows ``ValidationService`` (C08) rules to resolve DocTypes, merged effective
schemas, Python symbols, hooks, and patches against an initialized
:class:`FrappeEngine` without introducing any circular dependency.
"""

from __future__ import annotations

import json
import os
import sqlite3
from typing import Any

from ..dependency_tracking import (
    DependencyKind,
    DependencyObservation,
    ObservationState,
    record_observation,
)
from ..models import OverrideChain
from ..queries import EffectiveSchemaRecord, QueryCoverage, QueryResult
from ..schema_merger import SchemaMerger
from ..security import (
    FileTooLargeError,
    SensitivePathError,
    SourceDecodeError,
    assert_path_allowed,
)
from ..storage.sqlite_store import DocTypeRow, FieldRow, HookRow, PatchRow, SymbolRow


def _cov_to_lookup_state(cov: QueryCoverage) -> ObservationState:
    if cov is QueryCoverage.PRESENT:
        return "present"
    if cov is QueryCoverage.ABSENT:
        return "absent"
    return "unknown"


class EngineLookupAdapter:
    """Adapts a :class:`FrappeEngine` + :class:`SchemaMerger` to the C07 query interface."""

    def __init__(
        self,
        engine: Any,
        *,
        merger: SchemaMerger | None = None,
        dep_inspector: Any | None = None,
    ) -> None:
        self._engine = engine
        self._merger = merger or SchemaMerger(engine, dep_inspector=dep_inspector)
        self._dep_inspector = dep_inspector

    def _observe(
        self,
        kind: DependencyKind,
        key: str,
        cov: QueryCoverage,
        signature: str = "",
        partition: str = "",
    ) -> None:
        record_observation(
            DependencyObservation(
                kind=kind,
                key=key,
                state=_cov_to_lookup_state(cov),
                signature=signature,
                stability="stable" if cov is not QueryCoverage.UNKNOWN else "volatile",
                partition=partition,
            )
        )

    def file_exists(self, file_path: str) -> bool:
        """Check whether *file_path* exists within authorized workspace roots."""
        if not file_path:
            return False
        snap = self._engine.get_snapshot()
        norm = os.path.normcase(os.path.realpath(file_path))
        if norm in snap.file_payloads or norm in snap.file_index:
            return True
        allowed = self._engine.allowed_roots()
        try:
            resolved = assert_path_allowed(file_path, allowed)
            return os.path.isfile(resolved)
        except (OSError, ValueError, SensitivePathError):
            return False

    def get_file_text(self, file_path: str) -> str | None:
        """Read *file_path* safely via the engine's authorized buffer/disk reader."""
        if not file_path:
            return None
        try:
            text, _origin = self._engine.get_text(file_path)
            return text
        except (OSError, ValueError, SensitivePathError, FileTooLargeError, SourceDecodeError):
            return None

    def get_doctype(
        self,
        name: str,
        *,
        app_scope: tuple[str, ...] | None = None,
    ) -> QueryResult[DocTypeRow]:
        snap = self._engine.get_snapshot()
        dt = self._engine.get_doctype(name)
        partition = ",".join(app_scope) if app_scope else ""
        if dt is None:
            cov = QueryCoverage.UNKNOWN if (not snap.doctypes and not snap.source_index_ready) else QueryCoverage.ABSENT
            self._observe(DependencyKind.DOCTYPE, name, cov, partition=partition)
            return QueryResult(cov, None)
        if app_scope is not None and dt.app_name and dt.app_name not in app_scope:
            self._observe(DependencyKind.DOCTYPE, name, QueryCoverage.ABSENT, partition=partition)
            return QueryResult(QueryCoverage.ABSENT, None)
        row = DocTypeRow(
            file_path=dt.json_path or "",
            doctype_name=dt.name,
            app_id=dt.app_name or "",
            module=dt.module or "",
            issingle=bool(dt.issingle),
            istable=bool(dt.istable),
            is_submittable=bool(dt.is_submittable),
            is_virtual=bool(getattr(dt, "is_virtual", False)),
            payload_json="{}",
        )
        self._observe(DependencyKind.DOCTYPE, name, QueryCoverage.PRESENT, signature=row.file_path, partition=partition)
        return QueryResult(QueryCoverage.PRESENT, row)

    def get_effective_schema(
        self,
        name: str,
        *,
        app_scope: tuple[str, ...] | None = None,
    ) -> QueryResult[EffectiveSchemaRecord]:
        dt_res = self.get_doctype(name, app_scope=app_scope)
        if dt_res.coverage is not QueryCoverage.PRESENT or dt_res.value is None:
            return QueryResult(dt_res.coverage, None)
        eff = self._merger.get_effective_doctype(name)
        if eff is None:
            self._observe(DependencyKind.DOCTYPE, name, QueryCoverage.UNKNOWN)
            return QueryResult(QueryCoverage.UNKNOWN, None)
        raw_fields = eff.fields.values() if isinstance(eff.fields, dict) else eff.fields
        fields: list[FieldRow] = []
        for idx, f in enumerate(raw_fields):
            fields.append(
                FieldRow(
                    file_path=getattr(f, "source_path", None) or dt_res.value.file_path,
                    doctype_name=dt_res.value.doctype_name,
                    field_ordinal=idx,
                    fieldname=f.fieldname,
                    fieldtype=f.fieldtype or "Data",
                    label=f.label or "",
                    options=f.options,
                    reqd=bool(f.reqd),
                    fetch_from=getattr(f, "fetch_from", None),
                )
            )
        return QueryResult(
            QueryCoverage.PRESENT,
            EffectiveSchemaRecord(
                doctype=dt_res.value,
                fields=tuple(fields),
                runtime_fields=tuple(getattr(eff, "runtime_fields", {}).values()),
            ),
        )

    def get_symbol(self, dotted_path: str) -> QueryResult[SymbolRow]:
        snap = self._engine.get_snapshot()
        if not dotted_path or "." not in dotted_path:
            self._observe(DependencyKind.SYMBOL, dotted_path, QueryCoverage.ABSENT)
            return QueryResult(QueryCoverage.ABSENT, None)
        mod_path, _, sym_name = dotted_path.rpartition(".")
        mod_node = snap.python_modules.get(mod_path)
        if mod_node is not None:
            sym = mod_node.symbols.get(sym_name)
            if sym is not None:
                params: list[dict[str, Any]] = []
                sig_parts: list[str] = []
                for p in getattr(sym, "params", ()) or ():
                    if isinstance(p, dict):
                        p_name = str(p.get("name") or p.get("n") or "")
                        p_default = p["default"] if "default" in p else p.get("df")
                        p_kind = str(p.get("k") or p.get("kind") or "")
                        if p_kind == "var_positional" and not p_name.startswith("*"):
                            p_name = f"*{p_name}"
                        elif p_kind == "var_keyword" and not p_name.startswith("**"):
                            p_name = f"**{p_name}"
                        p_req = bool(
                            p.get("required", p_default is None and not p_name.startswith("*"))
                        )
                    else:
                        p_name = str(getattr(p, "name", p))
                        p_default = getattr(p, "default", None)
                        p_req = p_default is None and not p_name.startswith("*")
                    params.append({"name": p_name, "required": p_req, "default": p_default})
                    if p_name:
                        sig_parts.append(p_name if p_default is None else f"{p_name}={p_default}")
                signature = getattr(sym, "signature", None)
                if signature is None and sym.kind in ("function", "method"):
                    signature = f"({', '.join(sig_parts)})"
                row = SymbolRow(
                    file_path=sym.file_path or mod_node.file_path or "",
                    ordinal=0,
                    module_name=mod_path,
                    dotted_path=dotted_path,
                    qualname=sym.qualname or sym.name,
                    owner_class=None,
                    kind=sym.kind,
                    line=sym.line or 1,
                    end_line=sym.line or 1,
                    signature=signature,
                    is_whitelisted=bool(getattr(sym, "is_whitelisted", False)),
                    allow_guest=bool(getattr(sym, "allow_guest", False)),
                    meta_json=json.dumps({"params": params}, separators=(",", ":")),
                )
                self._observe(DependencyKind.SYMBOL, dotted_path, QueryCoverage.PRESENT, signature=f"{row.file_path}:{row.line}")
                return QueryResult(QueryCoverage.PRESENT, row)
        # Fall back to DepInspector for both external packages and in-bench
        # re-exports (e.g. symbols imported into package __init__.py).
        if self._dep_inspector is not None:
            resolved = self._dep_inspector.resolve_symbol(dotted_path)
            if resolved and resolved.get("found"):
                row = SymbolRow(
                    file_path=str(resolved.get("file_path") or ""),
                    ordinal=0,
                    module_name=mod_path,
                    dotted_path=dotted_path,
                    qualname=sym_name,
                    owner_class=None,
                    kind=str(resolved.get("kind") or "symbol"),
                    line=int(resolved.get("line") or 1),
                    end_line=int(resolved.get("line") or 1),
                    signature=None,
                    is_whitelisted=bool(resolved.get("is_whitelisted", False)),
                    allow_guest=bool(resolved.get("allow_guest", False)),
                    meta_json="{}",
                )
                self._observe(DependencyKind.SYMBOL, dotted_path, QueryCoverage.PRESENT, signature=f"{row.file_path}:{row.line}")
                return QueryResult(QueryCoverage.PRESENT, row)
        top_pkg = dotted_path.split(".", 1)[0]
        if top_pkg not in set(snap.discovery.app_order or ()):
            self._observe(DependencyKind.SYMBOL, dotted_path, QueryCoverage.UNKNOWN)
            return QueryResult(QueryCoverage.UNKNOWN, None)
        cov = QueryCoverage.UNKNOWN if not snap.source_index_ready else QueryCoverage.ABSENT
        self._observe(DependencyKind.SYMBOL, dotted_path, cov)
        return QueryResult(cov, None)

    def get_hooks(
        self,
        hook_name: str,
        *,
        doctype_key: str | None = None,
        app_scope: tuple[str, ...] | None = None,
    ) -> QueryResult[tuple[HookRow, ...]]:
        snap = self._engine.get_snapshot()
        partition = f"{doctype_key or ''}|{','.join(app_scope) if app_scope else ''}"
        rows: list[HookRow] = []

        # Prefer normalized SQLite hooks table via query_service when populated.
        qs = getattr(self._engine, "query_service", None)
        if qs is not None:
            try:
                qres = qs.get_hooks(hook_name, doctype_key=doctype_key, app_order=app_scope)
                if qres.coverage is QueryCoverage.PRESENT and qres.value:
                    self._observe(DependencyKind.HOOK, hook_name, QueryCoverage.PRESENT, partition=partition)
                    return qres
            except sqlite3.Error:
                pass

        # Fallback: extract HookRows from evaluated MergedHooks on snapshot.
        merged = getattr(snap, "merged_hooks", None)
        ordinal = 0
        if merged is not None and hook_name == "doc_events":
            doc_events = getattr(merged, "doc_events", {}) or {}
            keys = [doctype_key] if doctype_key is not None else list(doc_events.keys())
            for dt_key in keys:
                events_map = doc_events.get(dt_key, {}) or {}
                for ev_name, entries in events_map.items():
                    for entry in entries:
                        if app_scope is not None and getattr(entry, "app_name", None) not in app_scope:
                            continue
                        rows.append(
                            HookRow(
                                file_path=getattr(entry, "file_path", "") or "",
                                ordinal=ordinal,
                                hook_name="doc_events",
                                doctype_key=dt_key,
                                event_name=ev_name,
                                target_path=str(getattr(entry, "target", "") or ""),
                                target_kind="callable",
                                line=int(getattr(entry, "line", 1) or 1),
                                is_opaque=False,
                            )
                        )
                        ordinal += 1
        elif merged is not None:
            source_map = getattr(merged, hook_name, None)
            if isinstance(source_map, dict):
                keys = [doctype_key] if doctype_key is not None else list(source_map.keys())
                for dt_key in keys:
                    raw_entries = source_map.get(dt_key)
                    if raw_entries is None:
                        continue
                    if isinstance(raw_entries, OverrideChain):
                        entries = raw_entries.entries
                    elif isinstance(raw_entries, (list, tuple)):
                        entries = raw_entries
                    else:
                        entries = (raw_entries,)
                    for entry in entries:
                        if app_scope is not None and getattr(entry, "app_name", None) not in app_scope:
                            continue
                        rows.append(
                            HookRow(
                                file_path=getattr(entry, "file_path", "") or "",
                                ordinal=ordinal,
                                hook_name=hook_name,
                                doctype_key=dt_key,
                                event_name=None,
                                target_path=str(getattr(entry, "target", "") or ""),
                                target_kind="hook",
                                line=int(getattr(entry, "line", 1) or 1),
                                is_opaque=False,
                            )
                        )
                        ordinal += 1

        if rows:
            self._observe(DependencyKind.HOOK, hook_name, QueryCoverage.PRESENT, partition=partition)
            return QueryResult(QueryCoverage.PRESENT, tuple(rows))
        cov = QueryCoverage.UNKNOWN if not snap.source_index_ready else QueryCoverage.ABSENT
        self._observe(DependencyKind.HOOK, hook_name, cov, partition=partition)
        return QueryResult(cov, ())

    def get_patches(self, app_id: str) -> QueryResult[tuple[PatchRow, ...]]:
        snap = self._engine.get_snapshot()
        rows: list[PatchRow] = []
        app_path = snap.discovery.app_paths.get(app_id)
        if not app_path:
            self._observe(DependencyKind.PATCH, app_id, QueryCoverage.UNKNOWN)
            return QueryResult(QueryCoverage.UNKNOWN, ())
        patches_txt = os.path.normcase(os.path.join(app_path, app_id, "patches.txt"))
        text: str | None = None
        payload = snap.file_payloads.get(patches_txt)
        if payload and isinstance(payload.get("text"), str):
            text = payload["text"]
        elif os.path.isfile(patches_txt):
            try:
                text, _ = self._engine.get_text(patches_txt)
            except (OSError, ValueError, SensitivePathError, FileTooLargeError, SourceDecodeError):
                text = None
        if text is not None:
            from ..patches import parse_patches_document

            parsed = parse_patches_document(text)
            for idx, entry in enumerate(parsed.entries):
                rows.append(
                    PatchRow(
                        file_path=patches_txt,
                        ordinal=idx,
                        app_id=app_id,
                        phase=entry.phase.value,
                        execution_key=entry.execution_key,
                        module_identity=entry.module_identity,
                        line=entry.line,
                        is_inline=entry.is_inline,
                    )
                )
            self._observe(DependencyKind.PATCH, app_id, QueryCoverage.PRESENT, signature=str(len(rows)))
            return QueryResult(QueryCoverage.PRESENT, tuple(rows))
        self._observe(DependencyKind.PATCH, app_id, QueryCoverage.ABSENT)
        return QueryResult(QueryCoverage.ABSENT, ())

    def get_app_modules(
        self,
        app_id: str | None = None,
        *,
        source_kind: str | None = None,
    ) -> QueryResult[tuple[Any, ...]]:
        """Delegate canonical ``modules.txt`` / ``desktop.py`` lookups to the engine's SQLite query service."""
        qsvc = getattr(self._engine, "query_service", None)
        if qsvc is not None and hasattr(qsvc, "get_app_modules"):
            return qsvc.get_app_modules(app_id, source_kind=source_kind)
        return QueryResult(QueryCoverage.UNKNOWN, None)

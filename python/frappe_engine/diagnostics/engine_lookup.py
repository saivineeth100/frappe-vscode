"""Read-only lookup adapter bridging legacy :class:`FrappeEngine` snapshots to C07 query ports.

Allows ``ValidationService`` (C08) rules to resolve DocTypes, merged effective
schemas, Python symbols, hooks, and patches against an initialized
:class:`FrappeEngine` without introducing any circular dependency.
"""

from __future__ import annotations

import json
import os
from typing import Any

from ..queries import EffectiveSchemaRecord, QueryCoverage, QueryResult
from ..schema_merger import SchemaMerger
from ..storage.sqlite_store import DocTypeRow, FieldRow, HookRow, PatchRow, SymbolRow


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

    def get_doctype(
        self,
        name: str,
        *,
        app_scope: tuple[str, ...] | None = None,
    ) -> QueryResult[DocTypeRow]:
        snap = self._engine.get_snapshot()
        dt = self._engine.get_doctype(name)
        if dt is None:
            if not snap.doctypes and not snap.source_index_ready:
                return QueryResult(QueryCoverage.UNKNOWN, None)
            return QueryResult(QueryCoverage.ABSENT, None)
        if app_scope is not None and dt.app_name and dt.app_name not in app_scope:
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
            EffectiveSchemaRecord(doctype=dt_res.value, fields=tuple(fields)),
        )

    def get_symbol(self, dotted_path: str) -> QueryResult[SymbolRow]:
        snap = self._engine.get_snapshot()
        if not dotted_path or "." not in dotted_path:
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
                return QueryResult(
                    QueryCoverage.PRESENT,
                    SymbolRow(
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
                    ),
                )
        # Check if top-level package is an external (non-bench) package
        top_pkg = dotted_path.split(".", 1)[0]
        if top_pkg not in set(snap.discovery.app_order or ()):
            if self._dep_inspector is not None:
                resolved = self._dep_inspector.resolve_symbol(dotted_path)
                if resolved and resolved.get("found"):
                    return QueryResult(
                        QueryCoverage.PRESENT,
                        SymbolRow(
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
                        ),
                    )
            return QueryResult(QueryCoverage.UNKNOWN, None)
        if not snap.source_index_ready:
            return QueryResult(QueryCoverage.UNKNOWN, None)
        return QueryResult(QueryCoverage.ABSENT, None)

    def get_hooks(
        self,
        hook_name: str,
        *,
        doctype_key: str | None = None,
        app_scope: tuple[str, ...] | None = None,
    ) -> QueryResult[tuple[HookRow, ...]]:
        snap = self._engine.get_snapshot()
        rows: list[HookRow] = []
        for entry in snap.hooks:
            if entry.hook_name != hook_name:
                continue
            if app_scope is not None and entry.app not in app_scope:
                continue
            if doctype_key is not None and entry.doctype != doctype_key:
                continue
            rows.append(
                HookRow(
                    app_id=entry.app or "",
                    hook_name=entry.hook_name,
                    doctype_key=entry.doctype,
                    event_key=entry.event,
                    target=entry.target or "",
                    file_path=entry.file_path or "",
                    line=entry.line or 1,
                    is_opaque=bool(getattr(entry, "is_opaque", False)),
                )
            )
        if rows:
            return QueryResult(QueryCoverage.PRESENT, tuple(rows))
        if not snap.source_index_ready:
            return QueryResult(QueryCoverage.UNKNOWN, ())
        return QueryResult(QueryCoverage.ABSENT, ())

    def get_patches(self, app_id: str) -> QueryResult[tuple[PatchRow, ...]]:
        snap = self._engine.get_snapshot()
        rows: list[PatchRow] = []
        app_path = snap.discovery.app_paths.get(app_id)
        if not app_path:
            return QueryResult(QueryCoverage.UNKNOWN, ())
        patches_txt = os.path.normcase(os.path.join(app_path, app_id, "patches.txt"))
        text: str | None = None
        payload = snap.file_payloads.get(patches_txt)
        if payload and isinstance(payload.get("text"), str):
            text = payload["text"]
        elif os.path.isfile(patches_txt):
            try:
                text, _ = self._engine.get_text(patches_txt)
            except Exception:  # pylint: disable=broad-except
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
            return QueryResult(QueryCoverage.PRESENT, tuple(rows))
        return QueryResult(QueryCoverage.ABSENT, ())

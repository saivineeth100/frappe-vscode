"""LSP handler registration for editor intelligence, navigation, scaffolds & translations (Plan 10b.5 / 10b.6)."""

from __future__ import annotations

import asyncio
from dataclasses import asdict
import os
from typing import Any, Callable

from lsprotocol import types as lsp

from ._params import as_payload_dict


def handle_translations_lookup(engine: Any, params: Any) -> dict[str, Any]:
    """Handle ``frappe/translations/lookup`` (F079): query app translation CSVs and validate placeholders."""
    from frappe_engine.source_catalogs import (
        lookup_translation_entries,
        parse_translation_csv,
        validate_translation_placeholders,
    )

    payload = as_payload_dict(params)
    query = str(payload.get("sourceText") or payload.get("source_text") or payload.get("query") or "").strip()
    app_filter = str(payload.get("app") or "").strip() or None
    locale_filter = str(payload.get("locale") or "").strip() or None

    snap = engine.get_snapshot()
    roots = tuple(
        dict.fromkeys([r for r in (snap.discovery.bench_root, *snap.discovery.app_paths.values()) if r])
    )
    entries = []
    for app_name, app_root in snap.discovery.app_paths.items():
        if app_filter and app_name != app_filter:
            continue
        trans_dir = os.path.join(app_root, app_name, "translations")
        if not os.path.isdir(trans_dir):
            continue
        try:
            csv_names = sorted(f for f in os.listdir(trans_dir) if f.lower().endswith(".csv"))
        except OSError:
            continue
        for fname in csv_names:
            loc = os.path.splitext(fname)[0]
            if locale_filter and loc.lower() != locale_filter.lower():
                continue
            csv_path = os.path.join(trans_dir, fname)
            entries.extend(
                parse_translation_csv(
                    csv_path,
                    authorized_roots=roots,
                    language=loc,
                    app_name=app_name,
                )
            )

    matched = list(lookup_translation_entries(entries, query))[:200] if query else list(entries[:200])
    mismatches = []
    for entry in matched:
        check = validate_translation_placeholders(entry.source_text, entry.translated_text)
        if not check.valid:
            parts = []
            if check.missing_placeholders:
                parts.append(f"missing {', '.join(check.missing_placeholders)}")
            if check.extra_placeholders:
                parts.append(f"extra {', '.join(check.extra_placeholders)}")
            mismatches.append(
                {
                    "locale": entry.language,
                    "language": entry.language,
                    "source_text": entry.source_text,
                    "translated_text": entry.translated_text,
                    "file_path": entry.file_path,
                    "line": entry.line,
                    "reason": "; ".join(parts) or "placeholder mismatch",
                }
            )
    return {
        "ok": True,
        "query": query,
        "totalCatalogEntries": len(entries),
        "matches": [
            {**asdict(e), "locale": e.language}
            for e in matched
        ],
        "placeholderMismatches": mismatches,
    }


def register_editor_handlers(
    lsp_server: Any,
    *,
    get_engine: Callable[[], Any],
    dep_inspector: Any,
    document_feature: Callable[..., Any],
    source_position: Callable[..., Any],
    extract_quoted_token_at: Callable[..., Any],
    uri_to_path_or_uri: Callable[[str], str],
    is_inlay_hints_enabled: Callable[[], bool],
) -> None:
    """Register editor intelligence, navigation, scaffolds & translation LSP handlers."""

    @lsp_server.feature(lsp.TEXT_DOCUMENT_REFERENCES)
    async def provide_references(params: lsp.ReferenceParams) -> list[lsp.Location] | None:
        def _compute(p: lsp.ReferenceParams, text_doc: Any) -> list[lsp.Location] | None:
            import re
            from frappe_vscode.navigation_service import NavigationService

            lines = text_doc.lines
            if not (0 <= p.position.line < len(lines)):
                return None
            pos = source_position(text_doc, p.position)
            line_text = lines[p.position.line]
            token = extract_quoted_token_at(line_text, pos.character)
            engine = get_engine()
            nav = NavigationService(engine, dep_inspector=dep_inspector)
            fs_path = uri_to_path_or_uri(p.text_document.uri)

            if token:
                if engine.get_doctype(token) is not None:
                    report = nav.find_doctype_references(token)
                    return list(report.proven) or None
                if "." in token:
                    hook_locs = nav.find_hook_registrations_for_target(token)
                    if hook_locs:
                        return hook_locs
                # Field reference inside DocType JSON (`"fieldname": "my_field"`)
                if fs_path.lower().endswith(".json"):
                    m_dt = re.search(r'"name"\s*:\s*"([^"]+)"', text_doc.source)
                    if m_dt and engine.get_doctype(m_dt.group(1)) is not None:
                        report = nav.find_field_references(m_dt.group(1), token)
                        if report.proven:
                            return list(report.proven)
                # Field reference inside Python/JS calls
                lang = (getattr(text_doc, "language_id", "") or "").lower()
                if lang in ("javascript", "javascriptreact"):
                    from frappe_engine.js_analyzer import extract_js_cursor_context

                    js_ctx = extract_js_cursor_context(
                        text_doc.source,
                        pos.line + 1,
                        pos.character,
                        file_path=fs_path,
                        registry=engine.get_registry(),
                    )
                    if js_ctx and js_ctx.doctype:
                        report = nav.find_field_references(js_ctx.doctype, token)
                        if report.proven:
                            return list(report.proven)

            # Unquoted identifier: check Python `def <name>` / `class <name>` for hook registrations
            m_def = re.match(r"^\s*(?:async\s+)?(?:def|class)\s+([A-Za-z_][A-Za-z0-9_]*)", line_text)
            if m_def and m_def.start(1) <= pos.character <= m_def.end(1):
                sym_name = m_def.group(1)
                snap = engine.get_snapshot()
                mod_info = snap.file_payloads.get(os.path.normcase(os.path.abspath(fs_path)))
                mod_path = mod_info.get("mod") if isinstance(mod_info, dict) else None
                if mod_path:
                    hook_locs = nav.find_hook_registrations_for_target(f"{mod_path}.{sym_name}")
                    if hook_locs:
                        return hook_locs

            # Unquoted Python attribute access (`doc.<field>`)
            lang = (getattr(text_doc, "language_id", "") or "").lower()
            if lang in ("python", ""):
                from frappe_engine.parso_analyzer import extract_python_attribute_context
                from frappe_engine.schema_merger import SchemaMerger

                merger = SchemaMerger(engine, dep_inspector=dep_inspector)
                controllers, events = merger.document_bindings(fs_path)
                attr_ctx = extract_python_attribute_context(
                    text_doc.source,
                    pos.line + 1,
                    pos.character,
                    registry=engine.get_registry(),
                    py_version=engine.get_snapshot().discovery.python_version,
                    schema_merger=merger,
                    controller_doctype=controllers,
                    doc_event_doctypes=events,
                )
                if attr_ctx and attr_ctx.doctype and attr_ctx.prefix:
                    report = nav.find_field_references(attr_ctx.doctype, attr_ctx.prefix)
                    if report.proven:
                        return list(report.proven)
            return None

        return await document_feature(_compute, params)

    @lsp_server.feature(lsp.TEXT_DOCUMENT_INLAY_HINT)
    async def provide_inlay_hints(params: lsp.InlayHintParams) -> list[lsp.InlayHint]:
        def _compute(p: lsp.InlayHintParams, text_doc: Any) -> list[lsp.InlayHint]:
            from frappe_vscode.editor_service import EditorIntelligenceService

            return EditorIntelligenceService(get_engine()).compute_inlay_hints(
                text_doc.source,
                language_id=text_doc.language_id,
                file_path=uri_to_path_or_uri(p.text_document.uri),
                range_filter=p.range,
                enabled=is_inlay_hints_enabled(),
            )

        res = await document_feature(_compute, params)
        return res or []

    @lsp_server.feature(lsp.TEXT_DOCUMENT_DOCUMENT_SYMBOL)
    async def provide_document_symbols(params: lsp.DocumentSymbolParams) -> list[lsp.DocumentSymbol]:
        def _compute(p: lsp.DocumentSymbolParams, text_doc: Any) -> list[lsp.DocumentSymbol]:
            from frappe_vscode.editor_service import EditorIntelligenceService

            return EditorIntelligenceService(get_engine()).compute_document_symbols(
                text_doc.source,
                language_id=text_doc.language_id,
                file_path=uri_to_path_or_uri(p.text_document.uri),
            )

        res = await document_feature(_compute, params)
        return res or []

    @lsp_server.feature("frappe/sqlPreview")
    async def sql_preview_route(params: Any) -> dict[str, Any]:
        from frappe_engine.sql_preview import SqlDialect, preview_static_sql

        payload = as_payload_dict(params)
        source = str(payload.get("source") or "")
        raw_line = payload.get("line", 1)
        try:
            line = max(1, int(raw_line)) if not isinstance(raw_line, bool) else 1
        except (TypeError, ValueError):
            line = 1
        dialect = str(payload.get("dialect") or SqlDialect.MARIADB.value)
        result = await asyncio.to_thread(preview_static_sql, source, line=line, dialect=dialect)
        return result.to_dict()

    @lsp_server.feature("frappe/renameImpact")
    async def rename_impact_route(params: Any) -> dict[str, Any]:
        from frappe_vscode.rename_impact import preview_rename_impact

        payload = as_payload_dict(params)
        target_kind = str(payload.get("targetKind") or payload.get("target_kind") or "field")
        owner_doctype = str(payload.get("ownerDoctype") or payload.get("owner_doctype") or "")
        fieldname = payload.get("fieldname")
        proposed_name = str(payload.get("proposedName") or payload.get("proposed_name") or "")
        report = await asyncio.to_thread(
            preview_rename_impact,
            get_engine(),
            target_kind=target_kind,
            owner_doctype=owner_doctype,
            fieldname=str(fieldname) if fieldname else None,
            proposed_name=proposed_name,
        )
        return report.to_dict()

    @lsp_server.feature("frappe/scaffolds/prepare")
    async def prepare_scaffold_route(params: Any) -> dict[str, Any]:
        from frappe_engine.scaffold_plans import prepare_scaffold_plan

        payload = as_payload_dict(params)
        kind = str(payload.get("kind") or "")
        args = payload.get("params") if isinstance(payload.get("params"), dict) else {}
        plan = await asyncio.to_thread(
            prepare_scaffold_plan,
            get_engine(),
            kind=kind,
            params=args,
        )
        return plan.to_dict()

    @lsp_server.feature("frappe/translations/lookup")
    async def translations_lookup_route(params: Any) -> dict[str, Any]:
        return await asyncio.to_thread(handle_translations_lookup, get_engine(), params)

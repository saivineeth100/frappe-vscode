# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License.
"""Implementation of tool support over LSP."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, replace
import os
import pathlib
import re
import sys
import threading
import traceback
from urllib.parse import unquote
from typing import Any, Optional


def _bootstrap_libs() -> None:
    """Ensure bundled libraries are importable before loading shared helpers."""
    libs_dir = os.fspath(pathlib.Path(__file__).parent.parent / "bundled" / "libs")
    if libs_dir not in sys.path and os.path.isdir(libs_dir):
        if os.getenv("LS_IMPORT_STRATEGY", "useBundled") == "useBundled":
            sys.path.insert(0, libs_dir)
        else:
            sys.path.append(libs_dir)


_bootstrap_libs()

# **********************************************************
# Imports needed for the language server go below this.
# **********************************************************
# pylint: disable=wrong-import-position,import-error

import lsprotocol.types as lsp
from lsp_common import ToolServer, ToolServerConfig, resolve_bundle_path
from pygls import uris
from pygls.protocol import _params_field_structure_hook
from pygls.protocol.json_rpc import JsonRPCNotification, JsonRPCRequestMessage

resolve_bundle_path(__file__)

from frappe_engine import (
    FrappeSemanticTokenizer,
    FrappeValidator,
    SchemaMerger,
    analyze_python,
    evaluate_bench_hooks,
    extract_call_at_position,
    extract_hooks_cursor_context,
    extract_js_cursor_context,
    extract_python_attribute_context,
    get_doctype_hooks,
)
from frappe_engine.js_analyzer import extract_js_call_at_position, extract_js_hover_target, scan_js
from frappe_engine.parso_analyzer import extract_python_call_hover_target
from frappe_engine.signature_help import build_signature_payload, format_api_hover_markdown, format_field_hover_markdown
from frappe_engine.registry import (
    ArgRole,
    DOCFIELD_MUTABLE_PROPERTIES,
    LAYOUT_FIELD_TYPES as _LAYOUT_FIELD_TYPES,
)
from frappe_engine.security import (
    FileTooLargeError,
    SensitivePathError,
    assert_path_allowed,
    normalize_path,
)
from frappe_vscode import DEP_INSPECTOR, FRAPPE_PARSER
from frappe_vscode.utils import get_default_doc_fields, get_doc_type_suggestions
from mcp_protocol import McpProtocolRouter
from mcp_server import EmbeddedMcpHttpServer

TOOL_MODULE = "frappe-vscode"
TOOL_DISPLAY = "Frappe Support for VSCode"

TOOL_SERVER = ToolServer(
    ToolServerConfig(
        tool_module=TOOL_MODULE,
        tool_display=TOOL_DISPLAY,
        default_settings={
            "benchPath": "",
            "frappeVersion": "auto",
            "mcp.enabled": True,
            "mcp.allowBenchExecution": False,
            "semanticHighlighting.enabled": True,
            "semanticHighlighting.mode": "auto",
        },
    )
)
LSP_SERVER = TOOL_SERVER.server


def _structure_optional_params(obj: Any, cls: type[Any]) -> Any:
    """Default omitted JSON-RPC `params` to `None` before pygls structuring."""
    if isinstance(obj, dict) and "params" not in obj:
        obj = {**obj, "params": None}
    return _params_field_structure_hook(obj, cls)


LSP_SERVER.protocol._converter.register_structure_hook(  # pylint: disable=protected-access
    JsonRPCRequestMessage, _structure_optional_params
)
LSP_SERVER.protocol._converter.register_structure_hook(  # pylint: disable=protected-access
    JsonRPCNotification, _structure_optional_params
)
WORKSPACE_ROOTS: list[str] = []
_DIAG_LOCK = threading.Lock()
_DIAG_TIMERS: dict[str, asyncio.TimerHandle] = {}
_DIAG_TASKS: dict[str, asyncio.Task[Any]] = {}
SERVER_LOOP: asyncio.AbstractEventLoop | None = None
_SERVER_LOOP_THREAD_ID: int | None = None
MCP_HTTP_SERVER: EmbeddedMcpHttpServer | None = None
_MCP_READY_SEQ = 0


@dataclass(frozen=True)
class _DocSnapshot:
    uri: str
    source: str
    language_id: str


def _snapshot_doc(uri: str) -> _DocSnapshot:
    text_doc = LSP_SERVER.workspace.get_text_document(uri)
    return _DocSnapshot(
        uri=uri,
        source=text_doc.source,
        language_id=text_doc.language_id or "",
    )


def _run_on_loop(fn: Any, *args: Any) -> None:
    loop = SERVER_LOOP
    if loop is None or loop.is_closed():
        return
    if _SERVER_LOOP_THREAD_ID == threading.get_ident():
        fn(*args)
        return
    try:
        loop.call_soon_threadsafe(fn, *args)
    except RuntimeError:
        pass


def _uri_to_path_or_uri(uri: str) -> str:
    try:
        fs_path = uris.to_fs_path(uri)
        if fs_path:
            return fs_path
    except Exception:  # pylint: disable=broad-except
        pass
    return uri


def _should_validate_uri(uri: str, fs_path: str) -> bool:
    if not uri.startswith("file://"):
        return False
    snap = FRAPPE_PARSER.engine.get_snapshot()
    if snap.discovery.mode == "none":
        return False
    lower = fs_path.lower()
    if lower.endswith((".py", ".js")):
        return True
    if lower.endswith(".json"):
        norm = os.path.normcase(os.path.realpath(os.path.abspath(fs_path)))
        meta = snap.file_index.get(norm)
        return meta is not None and meta[1] == "doctype_json"
    return False


def _compute_diagnostics(fs_path: str) -> list[lsp.Diagnostic]:
    merger = SchemaMerger(FRAPPE_PARSER.engine, dep_inspector=DEP_INSPECTOR)
    validator = FrappeValidator(
        FRAPPE_PARSER.engine, schema_merger=merger, dep_inspector=DEP_INSPECTOR
    )
    items = validator.validate_file(fs_path)
    sev_map = {
        "error": lsp.DiagnosticSeverity.Error,
        "warning": lsp.DiagnosticSeverity.Warning,
        "info": lsp.DiagnosticSeverity.Information,
    }
    return [
        lsp.Diagnostic(
            range=lsp.Range(
                start=lsp.Position(line=max(0, d.line - 1), character=max(0, d.col)),
                end=lsp.Position(line=max(0, d.end_line - 1), character=max(0, d.end_col)),
            ),
            severity=sev_map.get(d.severity, lsp.DiagnosticSeverity.Warning),
            code=d.rule_id,
            source="frappe-vscode",
            message=d.message,
        )
        for d in items
    ]


def _publish_diagnostics_now(uri: str) -> None:
    fs_path = _uri_to_path_or_uri(uri)
    if not _should_validate_uri(uri, fs_path):
        return
    try:
        lsp_diags = _compute_diagnostics(fs_path)
        LSP_SERVER.text_document_publish_diagnostics(
            lsp.PublishDiagnosticsParams(uri=uri, diagnostics=lsp_diags)
        )
    except Exception:  # pylint: disable=broad-except
        TOOL_SERVER.log_error(
            f"Diagnostics failed for {uri}:\n{traceback.format_exc()}"
        )


async def _publish_diagnostics_async(uri: str) -> None:
    fs_path = _uri_to_path_or_uri(uri)
    if not _should_validate_uri(uri, fs_path):
        return
    try:
        lsp_diags = await asyncio.to_thread(_compute_diagnostics, fs_path)
        LSP_SERVER.text_document_publish_diagnostics(
            lsp.PublishDiagnosticsParams(uri=uri, diagnostics=lsp_diags)
        )
    except asyncio.CancelledError:
        raise
    except Exception:  # pylint: disable=broad-except
        TOOL_SERVER.log_error(
            f"Diagnostics failed for {uri}:\n{traceback.format_exc()}"
        )
    finally:
        with _DIAG_LOCK:
            current = _DIAG_TASKS.get(uri)
            if current is asyncio.current_task():
                _DIAG_TASKS.pop(uri, None)


def _schedule_diagnostics(uri: str, delay_s: float = 0.25) -> None:
    fs_path = _uri_to_path_or_uri(uri)
    if not _should_validate_uri(uri, fs_path):
        return

    def _start_task() -> None:
        with _DIAG_LOCK:
            prev_task = _DIAG_TASKS.pop(uri, None)
            if prev_task is not None and not prev_task.done():
                prev_task.cancel()
            _DIAG_TASKS[uri] = asyncio.create_task(_publish_diagnostics_async(uri))

    def _arm() -> None:
        with _DIAG_LOCK:
            prev = _DIAG_TIMERS.pop(uri, None)
            if prev is not None:
                prev.cancel()
            prev_task = _DIAG_TASKS.pop(uri, None)
            if prev_task is not None and not prev_task.done():
                prev_task.cancel()
            if SERVER_LOOP is None or SERVER_LOOP.is_closed():
                _publish_diagnostics_now(uri)
                return
            if delay_s <= 0:
                _DIAG_TASKS[uri] = asyncio.create_task(_publish_diagnostics_async(uri))
                return

            def _fire() -> None:
                with _DIAG_LOCK:
                    _DIAG_TIMERS.pop(uri, None)
                _start_task()

            _DIAG_TIMERS[uri] = SERVER_LOOP.call_later(delay_s, _fire)

    if SERVER_LOOP is not None and not SERVER_LOOP.is_closed():
        _run_on_loop(_arm)
    else:
        _arm()


def _sync_doc_buffer(uri: str) -> None:
    text_doc = LSP_SERVER.workspace.get_text_document(uri)
    target = _uri_to_path_or_uri(uri)
    if uri.startswith("file://"):
        FRAPPE_PARSER.engine.set_buffer(
            target,
            text_doc.source,
            text_doc.language_id or "",
            text_doc.version,
        )
        FRAPPE_PARSER.sync_from_snapshot()


@LSP_SERVER.feature(lsp.TEXT_DOCUMENT_DID_OPEN)
def did_open(params: lsp.DidOpenTextDocumentParams) -> None:
    """LSP handler for textDocument/didOpen request."""
    _sync_doc_buffer(params.text_document.uri)
    _schedule_diagnostics(params.text_document.uri, delay_s=0.05)


@LSP_SERVER.feature(lsp.TEXT_DOCUMENT_DID_SAVE)
def did_save(params: lsp.DidSaveTextDocumentParams) -> None:
    """LSP handler for textDocument/didSave request."""
    _sync_doc_buffer(params.text_document.uri)
    if params.text_document.uri.startswith("file://"):
        fs_path = _uri_to_path_or_uri(params.text_document.uri)
        FRAPPE_PARSER.engine.reconcile_paths([fs_path], [])
        FRAPPE_PARSER.sync_from_snapshot()
        _schedule_diagnostics(params.text_document.uri, delay_s=0.0)


@LSP_SERVER.feature(lsp.TEXT_DOCUMENT_DID_CLOSE)
def did_close(params: lsp.DidCloseTextDocumentParams) -> None:
    """LSP handler for textDocument/didClose request."""
    uri = params.text_document.uri
    with _DIAG_LOCK:
        prev = _DIAG_TIMERS.pop(uri, None)
        if prev is not None:
            prev.cancel()
        prev_task = _DIAG_TASKS.pop(uri, None)
        if prev_task is not None and not prev_task.done():
            prev_task.cancel()
    if uri.startswith("file://"):
        FRAPPE_PARSER.engine.remove_buffer(_uri_to_path_or_uri(uri))
        FRAPPE_PARSER.sync_from_snapshot()
        LSP_SERVER.text_document_publish_diagnostics(
            lsp.PublishDiagnosticsParams(uri=uri, diagnostics=[])
        )


@LSP_SERVER.feature(lsp.TEXT_DOCUMENT_DID_CHANGE)
def did_change(params: lsp.DidChangeTextDocumentParams) -> None:
    _sync_doc_buffer(params.text_document.uri)
    _schedule_diagnostics(params.text_document.uri, delay_s=0.25)


def _field_completion_items(
    eff: Any, prefix: str, *, within_string: bool
) -> lsp.CompletionList:
    q = (prefix or "").lower()
    items: list[lsp.CompletionItem] = []
    schema_fields = {
        fname: fobj
        for fname, fobj in eff.fields.items()
        if fobj.fieldtype not in _LAYOUT_FIELD_TYPES
    }
    all_names = list(schema_fields.keys()) + get_default_doc_fields(istable=eff.istable)
    for fname in all_names:
        fobj = schema_fields.get(fname)
        label = fobj.label if fobj and fobj.label else ""
        if q and not (
            fname.lower().startswith(q) or q in fname.lower() or q in label.lower()
        ):
            continue
        if fobj is None:
            items.append(
                lsp.CompletionItem(
                    label=fname,
                    kind=lsp.CompletionItemKind.Field,
                    detail=f"Standard field · {eff.name}",
                    insert_text=fname if within_string else fname,
                    sort_text="1",
                )
            )
        else:
            detail = f"{fobj.fieldtype}" + (f" · {fobj.label}" if fobj.label else "")
            if fobj.is_custom and fobj.source_app:
                detail += f" [Custom · {fobj.source_app}]"
            items.append(
                lsp.CompletionItem(
                    label=fobj.fieldname,
                    kind=lsp.CompletionItemKind.Field,
                    detail=detail,
                    insert_text=fobj.fieldname,
                    sort_text="0" if fobj.is_custom else "0",
                )
            )
        if len(items) >= 30:
            return lsp.CompletionList(is_incomplete=True, items=items)
    return lsp.CompletionList(is_incomplete=False, items=items)


def _whitelisted_api_completion_items(query: str) -> lsp.CompletionList:
    endpoints = FRAPPE_PARSER.engine.get_whitelisted_apis(query=query)
    items: list[lsp.CompletionItem] = []
    for ep in endpoints[:30]:
        access = "allow_guest=True" if ep.allow_guest else "Authenticated"
        sig_args = ", ".join(p.get("n", "") for p in ep.params if p.get("n") not in ("self", "cls"))
        items.append(
            lsp.CompletionItem(
                label=ep.dotted_path,
                kind=lsp.CompletionItemKind.Function,
                detail=f"@frappe.whitelist ({access}) · {ep.app_name}",
                documentation=lsp.MarkupContent(
                    kind=lsp.MarkupKind.Markdown,
                    value=f"`/api/method/{ep.dotted_path}({sig_args})`\n\n{ep.docstring or ''}".strip(),
                ),
                insert_text=ep.dotted_path,
                sort_text="0",
            )
        )
    return lsp.CompletionList(is_incomplete=len(endpoints) > 30, items=items)


def _python_tree_completion_items(
    prefix: str,
    position: lsp.Position,
    *,
    within_string: bool,
    target_kind: str = "any",
) -> lsp.CompletionList:
    entries = FRAPPE_PARSER.engine.complete_python_path(
        prefix, target_kind=target_kind, max_count=40
    )
    kind_map = {
        "package": lsp.CompletionItemKind.Module,
        "module": lsp.CompletionItemKind.Module,
        "class": lsp.CompletionItemKind.Class,
        "function": lsp.CompletionItemKind.Function,
        "method": lsp.CompletionItemKind.Method,
    }
    replace_start = max(0, position.character - len(prefix))
    replace_range = lsp.Range(
        start=lsp.Position(line=position.line, character=replace_start),
        end=position,
    )
    items: list[lsp.CompletionItem] = []
    for entry in entries:
        ekind = entry["kind"]
        dotted = entry["dotted_path"]
        detail_parts = [ekind, entry["app_name"]]
        if entry.get("is_whitelisted"):
            detail_parts.append(
                "@frappe.whitelist(allow_guest=True)"
                if entry.get("allow_guest")
                else "@frappe.whitelist()"
            )
        elif ekind == "class" and entry.get("bases"):
            detail_parts.append(f"({', '.join(entry['bases'])})")
        detail = " · ".join(p for p in detail_parts if p)

        doc_md: lsp.MarkupContent | None = None
        if ekind in ("function", "method"):
            sig_args = ", ".join(
                p.get("n", "")
                for p in (entry.get("params") or ())
                if p.get("n") not in ("self", "cls")
            )
            doc_val = f"```python\ndef {entry['name']}({sig_args})\n```"
            if entry.get("docstring"):
                doc_val += f"\n\n{entry['docstring']}"
            doc_md = lsp.MarkupContent(kind=lsp.MarkupKind.Markdown, value=doc_val)
        elif entry.get("docstring"):
            doc_md = lsp.MarkupContent(kind=lsp.MarkupKind.Markdown, value=entry["docstring"])

        new_text = dotted if within_string else f'"{dotted}"'
        items.append(
            lsp.CompletionItem(
                label=dotted,
                kind=kind_map.get(ekind, lsp.CompletionItemKind.Reference),
                detail=detail,
                documentation=doc_md,
                filter_text=dotted,
                insert_text=new_text,
                text_edit=(
                    lsp.TextEdit(range=replace_range, new_text=new_text)
                    if within_string
                    else None
                ),
                sort_text="0" if ekind in ("function", "class", "method") else "1",
            )
        )
    return lsp.CompletionList(is_incomplete=len(entries) >= 40, items=items)


def _format_traced_hook_markdown(
    name: str, spec: Any, info: Any, *, frappe_major: int | None = None
) -> str | None:
    lines: list[str] = [f"### Hook: `{name}`"]
    shape_parts: list[str] = []
    if spec is not None:
        shape_parts.append(f"shape: `{spec.shape}`")
        if getattr(spec, "since", None):
            shape_parts.append(f"since: `v{spec.since}`")
    if info is not None and info.inferred_type:
        shape_parts.append(f"type: `{info.inferred_type}`")
    if shape_parts:
        lines.append(f"- **Signature:** {' · '.join(shape_parts)}")
    if spec is not None and spec.description:
        lines.append(f"- {spec.description}")
    if (
        spec is not None
        and getattr(spec, "deprecation", None) is not None
        and spec.deprecation.applies_to_version(frappe_major)
    ):
        lines.append(f"- **Deprecated:** {spec.deprecation.format_message(f'Hook `{name}`')}")

    if info is not None:
        if info.doctypes:
            preview = ", ".join(f"`{d}`" for d in info.doctypes[:10])
            if len(info.doctypes) > 10:
                preview += f" (+{len(info.doctypes) - 10} more)"
            lines.append(f"- **DocTypes:** {preview}")

        def _append_sites(heading: str, sites: tuple[Any, ...]) -> None:
            if not sites:
                return
            lines.append(f"\n**{heading} (`get_hooks` call sites):**")
            for s in sites[:8]:
                sym = f"`{s.symbol}` · " if s.symbol else ""
                kind = f" [{s.access_kind}]" if s.access_kind != "direct" else ""
                lines.append(f"- `{s.app_name}` · {sym}`{s.file_path}:{s.line}`{kind}")
            if len(sites) > 8:
                lines.append(f"- *...and {len(sites) - 8} more*")

        def _append_usages(heading: str, usages: tuple[Any, ...]) -> None:
            if not usages:
                return
            lines.append(f"\n**{heading} (`hooks.py` usages):**")
            for u in usages[:8]:
                dt_txt = (
                    f" · DocTypes: {', '.join(f'`{d}`' for d in u.doctypes[:4])}"
                    if u.doctypes
                    else ""
                )
                lines.append(f"- `{u.app_name}` · `{u.file_path}:{u.line}`{dt_txt}")
            if len(usages) > 8:
                lines.append(f"- *...and {len(usages) - 8} more*")

        _append_sites("Installed Apps", info.installed_call_sites)
        _append_sites("Custom Apps", info.custom_call_sites)
        _append_usages("Installed Apps", info.installed_usages)
        _append_usages("Custom Apps", info.custom_usages)

    if len(lines) == 1:
        return None
    return "\n".join(lines)


def _hooks_py_completion_items(
    params: lsp.CompletionParams, text_doc: _DocSnapshot, fs_path: str
) -> lsp.CompletionList | None:
    reg = FRAPPE_PARSER.engine.get_registry()
    hooks_ctx = extract_hooks_cursor_context(
        text_doc.source,
        params.position.line + 1,
        params.position.character,
        registry=reg,
    )
    if hooks_ctx is None:
        return None

    if hooks_ctx.kind == "hook_name":
        q = hooks_ctx.prefix.lower()
        frappe_major = FRAPPE_PARSER.engine.get_frappe_major_version()
        traced_map = FRAPPE_PARSER.engine.get_traced_hooks()
        known = FRAPPE_PARSER.engine.get_known_hook_names()
        items: list[lsp.CompletionItem] = []
        for name in sorted(known):
            if q and not (name.startswith(q) or q in name):
                continue
            spec = reg.hooks.get(name)
            info = traced_map.get(name)
            is_deprecated = (
                spec is not None
                and spec.deprecation is not None
                and spec.deprecation.applies_to_version(frappe_major)
            )
            detail_parts: list[str] = []
            if spec:
                detail_parts.append(f"Frappe hook ({spec.shape})")
                if is_deprecated and spec.deprecation is not None:
                    detail_parts.append(f"deprecated since v{spec.deprecation.since}")
            else:
                detail_parts.append("Traced hook (frappe.get_hooks)")
            if info is not None:
                if info.installed_apps:
                    detail_parts.append(f"Installed: {', '.join(info.installed_apps[:3])}")
                if info.custom_apps:
                    detail_parts.append(f"Custom: {', '.join(info.custom_apps[:3])}")
                if info.inferred_type and not spec:
                    detail_parts.append(info.inferred_type)
            detail = " · ".join(detail_parts)
            md_doc = _format_traced_hook_markdown(name, spec, info, frappe_major=frappe_major)
            documentation = (
                lsp.MarkupContent(kind=lsp.MarkupKind.Markdown, value=md_doc)
                if md_doc
                else None
            )
            snippet = spec.snippet if spec and spec.snippet else None
            tags = [lsp.CompletionItemTag.Deprecated] if is_deprecated else None
            items.append(
                lsp.CompletionItem(
                    label=name,
                    kind=lsp.CompletionItemKind.Property,
                    detail=detail,
                    documentation=documentation,
                    tags=tags,
                    insert_text=snippet or f"{name} = ",
                    insert_text_format=(
                        lsp.InsertTextFormat.Snippet
                        if snippet
                        else lsp.InsertTextFormat.PlainText
                    ),
                    sort_text="2" if tags else ("0" if name.startswith(q) else "1"),
                )
            )
        return lsp.CompletionList(is_incomplete=False, items=items)

    if hooks_ctx.kind == "doctype":
        dt_list = get_doc_type_suggestions(
            FRAPPE_PARSER, hooks_ctx.prefix, hooks_ctx.within_string
        )
        if hooks_ctx.allow_wildcard and (
            not hooks_ctx.prefix or "*".startswith(hooks_ctx.prefix)
        ):
            wildcard_item = lsp.CompletionItem(
                label="*",
                kind=lsp.CompletionItemKind.Keyword,
                detail="Wildcard · matches all DocTypes",
                insert_text="*" if hooks_ctx.within_string else '"*"',
                sort_text="0",
            )
            dt_list = lsp.CompletionList(
                is_incomplete=dt_list.is_incomplete,
                items=[wildcard_item, *dt_list.items],
            )
        return dt_list

    if hooks_ctx.kind == "doc_event":
        q = hooks_ctx.prefix.lower()
        items = []
        for ev_name, ev_spec in reg.doc_events.items():
            if q and not (ev_name.startswith(q) or q in ev_name):
                continue
            tags = (
                [lsp.CompletionItemTag.Deprecated]
                if ev_spec.deprecation is not None
                else None
            )
            items.append(
                lsp.CompletionItem(
                    label=ev_name,
                    kind=lsp.CompletionItemKind.Event,
                    detail="Frappe doc_events lifecycle hook",
                    documentation=ev_spec.description,
                    tags=tags,
                    insert_text=ev_name if hooks_ctx.within_string else f'"{ev_name}"',
                    sort_text="0" if ev_name.startswith(q) else "1",
                )
            )
        return lsp.CompletionList(is_incomplete=False, items=items)

    if hooks_ctx.kind == "scheduler_event":
        q = hooks_ctx.prefix.lower()
        items = []
        for freq_name, ev_spec in reg.scheduler_events.items():
            if q and not (freq_name.startswith(q) or q in freq_name):
                continue
            tags = (
                [lsp.CompletionItemTag.Deprecated]
                if ev_spec.deprecation is not None
                else None
            )
            items.append(
                lsp.CompletionItem(
                    label=freq_name,
                    kind=lsp.CompletionItemKind.Event,
                    detail="Frappe scheduler_events frequency",
                    documentation=ev_spec.description,
                    tags=tags,
                    insert_text=freq_name if hooks_ctx.within_string else f'"{freq_name}"',
                    sort_text="0" if freq_name.startswith(q) else "1",
                )
            )
        return lsp.CompletionList(is_incomplete=False, items=items)

    if hooks_ctx.kind == "python_target":
        return _python_tree_completion_items(
            hooks_ctx.prefix,
            params.position,
            within_string=hooks_ctx.within_string,
            target_kind=hooks_ctx.target_kind,
        )

    if hooks_ctx.kind == "asset_path":
        snap = FRAPPE_PARSER.engine.get_snapshot()
        owner_app: str | None = None
        norm_fs = normalize_path(fs_path) if params.text_document.uri.startswith("file://") else ""
        if norm_fs:
            for cand_name, cand_path in snap.discovery.app_paths.items():
                try:
                    if os.path.commonpath([norm_fs, cand_path]) == cand_path:
                        owner_app = cand_name
                        break
                except ValueError:
                    continue
        assets = FRAPPE_PARSER.engine.search_app_assets(owner_app, hooks_ctx.prefix)
        replace_start = max(0, params.position.character - len(hooks_ctx.prefix))
        replace_range = lsp.Range(
            start=lsp.Position(line=params.position.line, character=replace_start),
            end=params.position,
        )
        items = []
        for rel_path in assets:
            new_text = rel_path if hooks_ctx.within_string else f'"{rel_path}"'
            items.append(
                lsp.CompletionItem(
                    label=rel_path,
                    kind=lsp.CompletionItemKind.File,
                    detail=f"JS asset · {owner_app or 'bench'}",
                    filter_text=rel_path,
                    insert_text=new_text,
                    text_edit=(
                        lsp.TextEdit(range=replace_range, new_text=new_text)
                        if hooks_ctx.within_string
                        else None
                    ),
                    sort_text="0",
                )
            )
        return lsp.CompletionList(is_incomplete=False, items=items)

    return None


def _compute_completion(params: lsp.CompletionParams, text_doc: _DocSnapshot) -> Any:
    from frappe_vscode import ROUTER
    from frappe_vscode.doc_type_helpers import getFunctionDetails

    lang = (text_doc.language_id or "").lower()
    if lang in ("python", ""):
        fs_path = _uri_to_path_or_uri(params.text_document.uri)
        if os.path.basename(fs_path).lower() == "hooks.py":
            hooks_res = _hooks_py_completion_items(params, text_doc, fs_path)
            if hooks_res is not None:
                return hooks_res

        context = _python_context(fs_path)
        reg = context["registry"]
        position = _source_position(text_doc.source, params.position)
        details = getFunctionDetails(position, text_doc, **context)
        res = ROUTER.handle(details, params.position)
        if res is not None:
            return res
        ctx = getattr(details, "cursor_context", None)
        if ctx is not None:
            callee_spec = reg.py_methods.get(ctx.callee)
            if (
                callee_spec is not None
                and callee_spec.role_at_cursor(
                    ctx.arg_index, ctx.active_kwarg, in_fields_list=ctx.in_fields_list
                )
                == ArgRole.CALLABLE
            ):
                if callee_spec.require_whitelist:
                    return _whitelisted_api_completion_items(ctx.prefix)
                return _python_tree_completion_items(
                    ctx.prefix,
                    params.position,
                    within_string=ctx.within_string,
                    target_kind="callable",
                )

        attr_ctx = extract_python_attribute_context(text_doc.source, position.line + 1,
                                                    position.character, **context)
        if attr_ctx is not None:
            eff = context["schema_merger"].get_effective_doctype(attr_ctx.doctype)
            if eff is not None:
                items = _field_completion_items(eff, attr_ctx.prefix, within_string=False)
                if not attr_ctx.query_table:
                    for name, spec in reg.doc_methods.items():
                        if name.startswith(attr_ctx.prefix):
                            items.items.append(lsp.CompletionItem(name, kind=lsp.CompletionItemKind.Method,
                                                                 detail=spec.signature, sort_text="2"))
                return items
        return None

    if lang in ("javascript", "javascriptreact"):
        reg = FRAPPE_PARSER.engine.get_registry()
        position = _source_position(text_doc.source, params.position)
        js_ctx = extract_js_cursor_context(
            text_doc.source,
            position.line + 1,
            position.character,
            file_path=_uri_to_path_or_uri(text_doc.uri),
            registry=reg,
        )
        if js_ctx is None:
            return None

        if js_ctx.kind == "db_single_doctype":
            return get_doc_type_suggestions(
                FRAPPE_PARSER, js_ctx.prefix, js_ctx.within_string, single_only=True
            )
        if js_ctx.kind in ("form_doctype", "db_doctype"):
            return get_doc_type_suggestions(FRAPPE_PARSER, js_ctx.prefix, js_ctx.within_string)
        if js_ctx.kind == "call_method":
            return _whitelisted_api_completion_items(js_ctx.prefix)
        if js_ctx.kind == "docfield_property":
            q = js_ctx.prefix.lower()
            items = [
                lsp.CompletionItem(
                    label=str(prop),
                    kind=lsp.CompletionItemKind.Property,
                    detail="Frappe DocField property",
                    insert_text=str(prop) if js_ctx.within_string else f'"{prop}"',
                    sort_text="0",
                )
                for prop in DOCFIELD_MUTABLE_PROPERTIES
                if not q or str(prop).startswith(q)
            ]
            return lsp.CompletionList(is_incomplete=False, items=items)

        if js_ctx.doctype:
            merger = SchemaMerger(FRAPPE_PARSER.engine, dep_inspector=DEP_INSPECTOR)
            eff = merger.get_effective_doctype(js_ctx.doctype)
            if eff is not None:
                if js_ctx.kind == "frm_table_field":
                    q = js_ctx.prefix.lower()
                    items = [
                        lsp.CompletionItem(
                            label=fname,
                            kind=lsp.CompletionItemKind.Field,
                            detail=f"{fobj.fieldtype} -> {fobj.options or ''}",
                            insert_text=fname if js_ctx.within_string else f'"{fname}"',
                            sort_text="0",
                        )
                        for fname, fobj in eff.fields.items()
                        if fobj.fieldtype in ("Table", "Table MultiSelect")
                        and (not q or q in fname.lower())
                    ]
                    return lsp.CompletionList(is_incomplete=False, items=items)
                if js_ctx.kind in ("frm_field", "frm_doc_attr", "db_field"):
                    return _field_completion_items(
                        eff, js_ctx.prefix, within_string=js_ctx.within_string
                    )
                if js_ctx.kind == "handler_key":
                    q = js_ctx.prefix.lower()
                    items: list[lsp.CompletionItem] = []
                    # A trigger argument takes a name. A registration key takes a handler snippet.
                    suffix = "" if js_ctx.within_string else "(frm) {\n\t$0\n}"
                    insert_format = (
                        lsp.InsertTextFormat.PlainText if js_ctx.within_string else lsp.InsertTextFormat.Snippet
                    )
                    for hook_name, ev_spec in reg.js_lifecycle_hooks.items():
                        if q and not hook_name.startswith(q):
                            continue
                        items.append(
                            lsp.CompletionItem(
                                label=hook_name,
                                kind=lsp.CompletionItemKind.Method,
                                detail=f"Form lifecycle hook · {eff.name}",
                                documentation=ev_spec.description,
                                insert_text=hook_name + suffix,
                                insert_text_format=insert_format,
                                sort_text="0",
                            )
                        )
                    for fname, fobj in eff.fields.items():
                        if fobj.fieldtype in _LAYOUT_FIELD_TYPES:
                            continue
                        if q and not fname.lower().startswith(q) and q not in fname.lower():
                            continue
                        items.append(
                            lsp.CompletionItem(
                                label=fname,
                                kind=lsp.CompletionItemKind.Event,
                                detail=f"Field change handler ({fobj.fieldtype})",
                                insert_text=fname + suffix,
                                insert_text_format=insert_format,
                                sort_text="1",
                            )
                        )
                        if len(items) >= 40:
                            break
                    return lsp.CompletionList(is_incomplete=False, items=items)
    return None


@LSP_SERVER.feature(
    lsp.TEXT_DOCUMENT_COMPLETION,
    lsp.CompletionOptions(trigger_characters=['"', "'", "."]),
)
async def suggest_completion(params: lsp.CompletionParams) -> Any:
    doc = _snapshot_doc(params.text_document.uri)
    return await asyncio.to_thread(_compute_completion, params, doc)


def _extract_quoted_token_at(line_text: str, character: int) -> str | None:
    for m in re.finditer(r'(["\'])([^"\']+)\1', line_text):
        if m.start(2) <= character <= m.end(2):
            return m.group(2)
    return None


_HOOKS_LHS_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\s*(?:\[|\+?=)")


def _extract_hooks_lhs_ident_at(line_text: str, character: int) -> str | None:
    m = _HOOKS_LHS_RE.match(line_text)
    if not m:
        return None
    if m.start(1) <= character <= m.end(1):
        return m.group(1)
    return None


def _resolve_hooks_asset_path(hooks_fs_path: str, asset_rel: str) -> str | None:
    snap = FRAPPE_PARSER.engine.get_snapshot()
    norm_hooks = normalize_path(hooks_fs_path)
    allowed = tuple(
        dict.fromkeys(
            [
                *snap.discovery.workspace_roots,
                *( [snap.discovery.bench_root] if snap.discovery.bench_root else [] ),
                *snap.discovery.app_paths.values(),
            ]
        )
    )
    for app_name, app_path in snap.discovery.app_paths.items():
        app_pkg = os.path.join(app_path, app_name)
        if normalize_path(os.path.join(app_pkg, "hooks.py")) == norm_hooks:
            cand = os.path.join(app_pkg, asset_rel.lstrip("/\\"))
            try:
                resolved = assert_path_allowed(cand, allowed)
                if os.path.isfile(resolved):
                    return resolved
            except SensitivePathError:
                return None
    return None


def _resolve_controller_method_for_js(
    text_doc: Any, position: lsp.Position, token: str
) -> dict[str, Any] | None:
    if (text_doc.language_id or "").lower() not in ("javascript", "javascriptreact"):
        return None
    scan = scan_js(
        text_doc.source, _uri_to_path_or_uri(text_doc.uri), registry=FRAPPE_PARSER.engine.get_registry()
    )
    matches = {
        ref.doctype
        for ref in scan.references
        if ref.role == "method"
        and ref.token.value == token
        and ref.token.line == position.line + 1
        and ref.token.col <= position.character < ref.token.end_col
        and ref.doctype
    }
    if len(matches) != 1:
        return None
    doctype = matches.pop()
    merger = SchemaMerger(FRAPPE_PARSER.engine, dep_inspector=DEP_INSPECTOR)
    eff = merger.get_effective_doctype(doctype, include_child_tables=False)
    if eff is None:
        return None
    base_dt = FRAPPE_PARSER.engine.get_doctype(eff.name)
    ctrl_file = (
        os.path.join(base_dt.dir_path, f"{base_dt.name.replace(' ', '_').replace('-', '_').lower()}.py")
        if base_dt
        else None
    )
    for m in [*reversed(eff.override_methods), *eff.controller_methods]:
        if m.get("name") == token and m.get("whitelisted"):
            return {
                "found": True,
                "dotted_path": f"{eff.name}.{token}",
                "kind": "method",
                "file_path": m.get("file_path", ctrl_file),
                "line": m.get("line", 1),
                "is_whitelisted": m.get("whitelisted", False),
                "allow_guest": m.get("allow_guest", False),
                "signature": f"def {token}({', '.join(m.get('params') or [])})",
            }
    return None


def _source_position(source, position):
    """Convert the client's UTF-16 column into a Python character offset."""
    lines = source.splitlines()
    line = lines[position.line] if 0 <= position.line < len(lines) else ""
    prefix = line.encode("utf-16-le")[:2 * position.character].decode("utf-16-le", errors="ignore")
    return lsp.Position(line=position.line, character=len(prefix))


def _python_context(fs_path):
    engine = FRAPPE_PARSER.engine
    merger = SchemaMerger(engine, dep_inspector=DEP_INSPECTOR)
    controllers, events = merger.document_bindings(fs_path)
    return dict(registry=engine.get_registry(), py_version=engine.get_snapshot().discovery.python_version,
                schema_merger=merger, controller_doctype=controllers, doc_event_doctypes=events)


def _compute_signature_help(params, text_doc):
    engine = FRAPPE_PARSER.engine
    reg = engine.get_registry()
    position = _source_position(text_doc.source, params.position)
    args = (text_doc.source, position.line + 1, position.character)
    path = _uri_to_path_or_uri(text_doc.uri)
    kwargs = {}
    if text_doc.language_id in ("javascript", "javascriptreact"):
        call = extract_js_call_at_position(*args, registry=reg, file_path=path)
        if not call:
            return None
        name, index, dt = call
        spec = reg.js_methods.get(name)
        kwargs.update(arg_index_1based=index+1, doctype=dt)
    elif text_doc.language_id in ("python", ""):
        ctx = extract_call_at_position(*args, **_python_context(path))
        if not ctx:
            return None
        spec = reg.doc_methods.get(ctx.doc_method_name) if ctx.is_doc_method else reg.py_methods.get(ctx.callee)
        kwargs.update(arg_index_1based=ctx.arg_index, active_kwarg=ctx.active_kwarg,
                      doctype=ctx.doctype_arg, child_doctype=ctx.child_doctype_arg, table_field=ctx.table_field_arg)
    else:
        return None
    if not spec:
        return None
    signatures = []
    active = 0
    for label in (spec.signature, *getattr(spec, "overloads", ())):
        payload = build_signature_payload(replace(spec, signature=label), **kwargs,
                                          frappe_major=engine.get_frappe_major_version())
        if payload:
            if (text_doc.language_id in ("javascript", "javascriptreact") and index > 0
                    and len(payload["parameters"]) >= index + 1 and not active):
                active = len(signatures)
            if kwargs.get("active_kwarg") and "**kwargs" in label and kwargs["active_kwarg"] not in ("for_update", "check_permission"):
                active = len(signatures)
            params_info = [lsp.ParameterInformation(**p) for p in payload.pop("parameters")]
            signatures.append(lsp.SignatureInformation(parameters=params_info, **payload))
    if signatures:
        return lsp.SignatureHelp(signatures=signatures, active_signature=active,
                                 active_parameter=signatures[active].active_parameter)
    return None


@LSP_SERVER.feature(lsp.TEXT_DOCUMENT_SIGNATURE_HELP,
                    lsp.SignatureHelpOptions(trigger_characters=["(", ","], retrigger_characters=[","]))
async def provide_signature_help(params: lsp.SignatureHelpParams) -> lsp.SignatureHelp | None:
    return await asyncio.to_thread(_compute_signature_help, params, _snapshot_doc(params.text_document.uri))


def _api_hover(text_doc, position, path):
    engine = FRAPPE_PARSER.engine
    reg = engine.get_registry()
    args = (text_doc.source, position.line + 1, position.character)
    if text_doc.language_id in ("javascript", "javascriptreact"):
        target = extract_js_hover_target(*args, registry=reg, file_path=path)
        specs, removed, language = reg.js_methods, reg.removed_js_methods, "javascript"
    elif text_doc.language_id in ("python", ""):
        target = extract_python_call_hover_target(*args, **_python_context(path))
        specs, removed, language = reg.py_methods, reg.removed_py_methods, "python"
        if target and target.kind == "doc_method":
            specs, removed = reg.doc_methods, reg.removed_doc_methods
    else:
        return None
    if not target:
        return None
    if target.kind in ("doc_field", "frm_field"):
        merger = SchemaMerger(engine, dep_inspector=DEP_INSPECTOR)
        content = format_field_hover_markdown(merger.get_effective_doctype(target.doctype), target.name)
    else:
        spec = specs.get(target.name)
        root = specs.get(spec.alias_of) if spec and spec.alias_of else spec
        aliases = tuple(n for n in (root.name, *root.aliases) if n != target.name) if root else ()
        content = format_api_hover_markdown(target.name, spec, removed=removed.get(target.name),
                                            resolved_major=reg.resolved_major, doctype=target.doctype,
                                            frappe_major=engine.get_frappe_major_version(),
                                            language=language, aliases=aliases)
    return lsp.Hover(lsp.MarkupContent(lsp.MarkupKind.Markdown, content)) if content else None


def _compute_hover(params: lsp.HoverParams, text_doc: _DocSnapshot) -> lsp.Hover | None:
    lines = text_doc.source.splitlines()
    if not (0 <= params.position.line < len(lines)):
        return None
    position = _source_position(text_doc.source, params.position)
    line_text = lines[params.position.line]
    fs_path = _uri_to_path_or_uri(params.text_document.uri)
    if os.path.basename(fs_path).lower() == "hooks.py":
        hook_ident = _extract_hooks_lhs_ident_at(line_text, position.character)
        if hook_ident:
            reg = FRAPPE_PARSER.engine.get_registry()
            spec = reg.hooks.get(hook_ident)
            info = FRAPPE_PARSER.engine.get_hook_info(hook_ident)
            if spec is not None or info is not None:
                md_doc = _format_traced_hook_markdown(
                    hook_ident,
                    spec,
                    info,
                    frappe_major=FRAPPE_PARSER.engine.get_frappe_major_version(),
                )
                if md_doc:
                    return lsp.Hover(
                        contents=lsp.MarkupContent(
                            kind=lsp.MarkupKind.Markdown, value=md_doc
                        )
                    )

    token = _extract_quoted_token_at(line_text, position.character)
    if not token:
        return _api_hover(text_doc, position, fs_path)

    merger = SchemaMerger(FRAPPE_PARSER.engine, dep_inspector=DEP_INSPECTOR)
    eff = merger.get_effective_doctype(token)
    if eff is not None:
        non_layout = [f for f in eff.fields.values() if f.fieldtype not in _LAYOUT_FIELD_TYPES]
        custom_fields = [f for f in non_layout if f.is_custom]
        flags = [
            flag
            for flag, enabled in (
                ("Submittable", eff.is_submittable),
                ("Child Table", eff.istable),
                ("Single", eff.issingle),
                ("Tree", eff.is_tree),
            )
            if enabled
        ]
        md = [
            f"### DocType: `{eff.name}`",
            f"- **App:** `{eff.app_name}` · **Module:** `{eff.module}`",
            f"- **Fields:** {len(non_layout)}"
            + (f" ({len(custom_fields)} custom)" if custom_fields else ""),
        ]
        if flags:
            md.append(f"- **Flags:** {', '.join(flags)}")
        if custom_fields:
            preview = ", ".join(
                f"`{f.fieldname}` [Custom · {f.source_app}]"
                for f in custom_fields[:6]
            )
            if len(custom_fields) > 6:
                preview += f" (+{len(custom_fields) - 6} more)"
            md.append(f"- **Custom Fields:** {preview}")
        if eff.property_overrides:
            md.append(f"- **Property Overrides:** {len(eff.property_overrides)}")
        if eff.child_tables:
            md.append(
                "- **Child Tables:** "
                + ", ".join(f"`{k}` → `{v.name}`" for k, v in eff.child_tables.items())
            )
        if eff.description:
            md.append(f"\n{eff.description}")
        return lsp.Hover(
            contents=lsp.MarkupContent(kind=lsp.MarkupKind.Markdown, value="\n".join(md))
        )

    resolved: dict[str, Any] | None = None
    if "." in token:
        resolved = DEP_INSPECTOR.resolve_symbol(token)
    else:
        resolved = _resolve_controller_method_for_js(text_doc, params.position, token)

    if resolved and resolved.get("found"):
        parts = [f"### `{resolved['dotted_path']}` ({resolved.get('kind', 'symbol')})"]
        if resolved.get("is_whitelisted"):
            guest_badge = "`allow_guest=True`" if resolved.get("allow_guest") else "`Authenticated`"
            parts.append(
                f"- **Endpoint:** `/api/method/{resolved['dotted_path']}` · **Access:** {guest_badge}"
            )
        if resolved.get("signature"):
            parts.append(f"```python\n{resolved['signature']}\n```")
        if resolved.get("file_path"):
            parts.append(f"Defined at `{resolved['file_path']}:{resolved.get('line', 1)}`")
        if resolved.get("docstring"):
            parts.append(f"\n{resolved['docstring']}")
        return lsp.Hover(
            contents=lsp.MarkupContent(kind=lsp.MarkupKind.Markdown, value="\n".join(parts))
        )
    return None


@LSP_SERVER.feature(lsp.TEXT_DOCUMENT_HOVER)
async def provide_hover(params: lsp.HoverParams) -> lsp.Hover | None:
    doc = _snapshot_doc(params.text_document.uri)
    return await asyncio.to_thread(_compute_hover, params, doc)


def _compute_definition(
    params: lsp.DefinitionParams, text_doc: _DocSnapshot
) -> lsp.Location | list[lsp.Location] | None:
    lines = text_doc.source.splitlines()
    if not (0 <= params.position.line < len(lines)):
        return None
    line_text = lines[params.position.line]
    fs_path = _uri_to_path_or_uri(params.text_document.uri)
    if os.path.basename(fs_path).lower() == "hooks.py":
        hook_ident = _extract_hooks_lhs_ident_at(line_text, params.position.character)
        if hook_ident:
            info = FRAPPE_PARSER.engine.get_hook_info(hook_ident)
            if info is not None and info.call_sites:
                locs: list[lsp.Location] = []
                for site in info.call_sites:
                    target_uri = uris.from_fs_path(site.file_path)
                    if not target_uri:
                        continue
                    line_idx = max(0, site.line - 1)
                    col_idx = max(0, site.col)
                    locs.append(
                        lsp.Location(
                            uri=target_uri,
                            range=lsp.Range(
                                start=lsp.Position(line=line_idx, character=col_idx),
                                end=lsp.Position(line=line_idx, character=col_idx),
                            ),
                        )
                    )
                if len(locs) == 1:
                    return locs[0]
                if locs:
                    return locs

    token = _extract_quoted_token_at(line_text, params.position.character)
    if not token:
        return None

    dt = FRAPPE_PARSER.engine.get_doctype(token)
    if dt is not None:
        py_candidate = pathlib.Path(dt.dir_path) / f"{pathlib.Path(dt.dir_path).name}.py"
        target_path = os.fspath(py_candidate) if py_candidate.is_file() else dt.json_path
        target_uri = uris.from_fs_path(target_path)
        if target_uri:
            return lsp.Location(
                uri=target_uri,
                range=lsp.Range(
                    start=lsp.Position(line=0, character=0),
                    end=lsp.Position(line=0, character=0),
                ),
            )

    fs_path = _uri_to_path_or_uri(params.text_document.uri)
    if os.path.basename(fs_path).lower() == "hooks.py" and (
        "/" in token or token.lower().endswith(".js")
    ):
        asset_path = _resolve_hooks_asset_path(fs_path, token)
        if asset_path:
            target_uri = uris.from_fs_path(asset_path)
            if target_uri:
                return lsp.Location(
                    uri=target_uri,
                    range=lsp.Range(
                        start=lsp.Position(line=0, character=0),
                        end=lsp.Position(line=0, character=0),
                    ),
                )

    if "." in token:
        resolved = DEP_INSPECTOR.resolve_symbol(token)
        if resolved.get("found") and resolved.get("file_path"):
            target_uri = uris.from_fs_path(resolved["file_path"])
            if target_uri:
                line_idx = max(0, int(resolved.get("line", 1)) - 1)
                return lsp.Location(
                    uri=target_uri,
                    range=lsp.Range(
                        start=lsp.Position(line=line_idx, character=0),
                        end=lsp.Position(line=line_idx, character=0),
                    ),
                )
    else:
        ctrl_res = _resolve_controller_method_for_js(text_doc, params.position, token)
        if ctrl_res and ctrl_res.get("file_path") and os.path.isfile(ctrl_res["file_path"]):
            target_uri = uris.from_fs_path(ctrl_res["file_path"])
            if target_uri:
                line_idx = max(0, int(ctrl_res.get("line", 1)) - 1)
                return lsp.Location(
                    uri=target_uri,
                    range=lsp.Range(
                        start=lsp.Position(line=line_idx, character=0),
                        end=lsp.Position(line=line_idx, character=0),
                    ),
                )
    return None


@LSP_SERVER.feature(lsp.TEXT_DOCUMENT_DEFINITION)
async def provide_definition(params: lsp.DefinitionParams) -> lsp.Location | None:
    doc = _snapshot_doc(params.text_document.uri)
    return await asyncio.to_thread(_compute_definition, params, doc)


def _compute_code_lens(uri: str, fs_path: str, source: str) -> list[lsp.CodeLens]:
    merger = SchemaMerger(FRAPPE_PARSER.engine, dep_inspector=DEP_INSPECTOR)
    controllers, _ = merger.document_bindings(fs_path)
    if not controllers:
        return []

    py_ver = FRAPPE_PARSER.engine.get_snapshot().discovery.python_version
    analysis = analyze_python(
        source, file_path=fs_path, py_version=py_ver, registry=FRAPPE_PARSER.engine.get_registry()
    )
    class_lines = {cls.name: max(0, cls.line - 1) for cls in analysis.classes}

    hooks = evaluate_bench_hooks(FRAPPE_PARSER.engine)
    lenses: list[lsp.CodeLens] = []
    for class_name, dt_name in controllers.items():
        if class_name not in class_lines:
            continue
        class_line = class_lines[class_name]
        dt_hooks = get_doctype_hooks(hooks, dt_name)
        if dt_hooks["total_count"] == 0:
            continue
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

        locations: list[dict[str, Any]] = []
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
            for entry in dt_hooks[bucket_key]:
                target_uri = uris.from_fs_path(entry["file"])
                if target_uri:
                    locations.append(
                        {"uri": target_uri, "line": max(0, int(entry.get("line", 1)) - 1)}
                    )

        title = f"Frappe Hooks ({dt_name}): " + " · ".join(parts)
        lens_range = lsp.Range(
            start=lsp.Position(line=class_line, character=0),
            end=lsp.Position(line=class_line, character=0),
        )
        lenses.append(
            lsp.CodeLens(
                range=lens_range,
                command=lsp.Command(
                    title=title,
                    command="frappe-vscode.peekHookLocations",
                    arguments=[uri, class_line, locations],
                ),
            )
        )
    return lenses


@LSP_SERVER.feature(lsp.TEXT_DOCUMENT_CODE_LENS)
async def provide_code_lens(params: lsp.CodeLensParams) -> list[lsp.CodeLens]:
    uri = params.text_document.uri
    if not uri.startswith("file://"):
        return []
    fs_path = _uri_to_path_or_uri(uri)
    if not fs_path.lower().endswith(".py"):
        return []
    doc = _snapshot_doc(uri)
    return await asyncio.to_thread(_compute_code_lens, uri, fs_path, doc.source)


_QF_KWARG_RE = re.compile(
    r"Keyword argument `([^`]+)` on `[^`]+`.*Use `([^`]+)` instead\."
)
_QF_HOOK_RE = re.compile(r"Hook `([^`]+)`.*Use `([^`]+)` instead\.")
_QF_API_RE = re.compile(r"^`([^`]+)`.*Use `([^`]+)` instead\.")


def _compute_code_actions(
    params: lsp.CodeActionParams, text_doc: _DocSnapshot
) -> list[lsp.CodeAction]:
    uri = params.text_document.uri
    lines = text_doc.source.splitlines()
    lang = (text_doc.language_id or "").lower()
    comment_prefix = "//" if lang in ("javascript", "javascriptreact") else "#"
    fs_path = _uri_to_path_or_uri(uri)

    actions: list[lsp.CodeAction] = []
    for diag in params.context.diagnostics:
        if diag.source != "frappe-vscode" or not diag.code:
            continue
        code_str = str(diag.code)

        if code_str == "FRAPPE_DEPRECATED_KWARG":
            m_kw = _QF_KWARG_RE.search(diag.message or "")
            if m_kw:
                old_kw, new_kw = m_kw.group(1), m_kw.group(2)
                start_l = max(0, diag.range.start.line)
                end_l = min(len(lines) - 1, max(start_l, diag.range.end.line))
                kw_pat = re.compile(rf"\b({re.escape(old_kw)})\s*=")
                for lno in range(start_l, end_l + 1):
                    km = kw_pat.search(lines[lno])
                    if km:
                        actions.append(
                            lsp.CodeAction(
                                title=f"Replace `{old_kw}=` with `{new_kw}=`",
                                kind=lsp.CodeActionKind.QuickFix,
                                diagnostics=[diag],
                                is_preferred=True,
                                edit=lsp.WorkspaceEdit(
                                    changes={
                                        uri: [
                                            lsp.TextEdit(
                                                range=lsp.Range(
                                                    start=lsp.Position(line=lno, character=km.start(1)),
                                                    end=lsp.Position(line=lno, character=km.end(1)),
                                                ),
                                                new_text=new_kw,
                                            )
                                        ]
                                    }
                                ),
                            )
                        )
                        break

        elif code_str == "FRAPPE_DEPRECATED_CUR_FRM":
            line_idx = diag.range.start.line
            if 0 <= line_idx < len(lines):
                s_ch = diag.range.start.character
                e_ch = diag.range.end.character
                if lines[line_idx][s_ch:e_ch] == "cur_frm":
                    actions.append(
                        lsp.CodeAction(
                            title="Replace `cur_frm` with `frm`",
                            kind=lsp.CodeActionKind.QuickFix,
                            diagnostics=[diag],
                            is_preferred=True,
                            edit=lsp.WorkspaceEdit(
                                changes={
                                    uri: [
                                        lsp.TextEdit(
                                            range=diag.range,
                                            new_text="frm",
                                        )
                                    ]
                                }
                            ),
                        )
                    )

        elif code_str in (
            "FRAPPE_DEPRECATED_HOOK",
            "FRAPPE_DEPRECATED_API",
            "FRAPPE_UNAVAILABLE_IN_VERSION",
        ):
            msg = diag.message or ""
            m_hook = _QF_HOOK_RE.search(msg)
            m_api = _QF_API_RE.search(msg) if not m_hook else None
            if m_hook:
                old_sym, new_sym = m_hook.group(1), m_hook.group(2)
                line_idx = diag.range.start.line
                if 0 <= line_idx < len(lines):
                    s_ch = diag.range.start.character
                    e_ch = diag.range.end.character
                    target_range: lsp.Range | None = None
                    if lines[line_idx][s_ch:e_ch] == old_sym:
                        target_range = diag.range
                    else:
                        hm = re.search(rf"\b{re.escape(old_sym)}\b", lines[line_idx])
                        if hm:
                            target_range = lsp.Range(
                                start=lsp.Position(line=line_idx, character=hm.start()),
                                end=lsp.Position(line=line_idx, character=hm.end()),
                            )
                    if target_range is not None:
                        actions.append(
                            lsp.CodeAction(
                                title=f"Replace `{old_sym}` with `{new_sym}`",
                                kind=lsp.CodeActionKind.QuickFix,
                                diagnostics=[diag],
                                is_preferred=True,
                                edit=lsp.WorkspaceEdit(
                                    changes={
                                        uri: [
                                            lsp.TextEdit(
                                                range=target_range,
                                                new_text=new_sym,
                                            )
                                        ]
                                    }
                                ),
                            )
                        )
            elif m_api:
                old_sym, new_sym = m_api.group(1), m_api.group(2)
                line_idx = diag.range.start.line
                if 0 <= line_idx < len(lines):
                    idx = lines[line_idx].find(old_sym, max(0, diag.range.start.character))
                    if idx < 0:
                        idx = lines[line_idx].find(old_sym)
                    if idx >= 0:
                        actions.append(
                            lsp.CodeAction(
                                title=f"Replace `{old_sym}` with `{new_sym}`",
                                kind=lsp.CodeActionKind.QuickFix,
                                diagnostics=[diag],
                                is_preferred=True,
                                edit=lsp.WorkspaceEdit(
                                    changes={
                                        uri: [
                                            lsp.TextEdit(
                                                range=lsp.Range(
                                                    start=lsp.Position(line=line_idx, character=idx),
                                                    end=lsp.Position(
                                                        line=line_idx,
                                                        character=idx + len(old_sym),
                                                    ),
                                                ),
                                                new_text=new_sym,
                                            )
                                        ]
                                    }
                                ),
                            )
                        )

        if code_str == "FRAPPE_UNREGISTERED_PATCH" and uri.startswith("file://"):
            snap = FRAPPE_PARSER.engine.get_snapshot()
            norm = pathlib.Path(normalize_path(fs_path))
            for app_name, app_path in snap.discovery.app_paths.items():
                app_pkg = pathlib.Path(normalize_path(app_path)) / app_name
                try:
                    rel = norm.relative_to(app_pkg)
                except ValueError:
                    continue
                if rel.parts and rel.parts[0] == "patches":
                    dotted = ".".join([app_name, *rel.parts[:-1], pathlib.Path(rel.parts[-1]).stem])
                    patches_txt = os.path.join(app_path, app_name, "patches.txt")
                    patches_uri = uris.from_fs_path(patches_txt)
                    if patches_uri:
                        exists = os.path.isfile(patches_txt)
                        existing_text = ""
                        if exists:
                            try:
                                existing_text, _ = FRAPPE_PARSER.engine.get_text(patches_txt)
                            except (OSError, SensitivePathError, FileTooLargeError):
                                existing_text = ""
                        pt_lines = existing_text.splitlines()
                        insert_line = len(pt_lines)
                        if "[post_model_sync]" in existing_text:
                            prefix = "" if (not existing_text or existing_text.endswith("\n")) else "\n"
                            new_text = f"{prefix}{dotted}\n"
                        else:
                            prefix = "" if (not existing_text or existing_text.endswith("\n")) else "\n"
                            sep = "\n" if existing_text.strip() else ""
                            new_text = f"{prefix}{sep}[post_model_sync]\n{dotted}\n"

                        doc_changes: list[Any] = []
                        if not exists:
                            doc_changes.append(
                                lsp.CreateFile(
                                    uri=patches_uri,
                                    options=lsp.CreateFileOptions(ignore_if_exists=True),
                                )
                            )
                        doc_changes.append(
                            lsp.TextDocumentEdit(
                                text_document=lsp.OptionalVersionedTextDocumentIdentifier(
                                    uri=patches_uri, version=None
                                ),
                                edits=[
                                    lsp.TextEdit(
                                        range=lsp.Range(
                                            start=lsp.Position(line=insert_line, character=0),
                                            end=lsp.Position(line=insert_line, character=0),
                                        ),
                                        new_text=new_text,
                                    )
                                ],
                            )
                        )
                        actions.append(
                            lsp.CodeAction(
                                title=f"Register `{dotted}` in patches.txt",
                                kind=lsp.CodeActionKind.QuickFix,
                                diagnostics=[diag],
                                is_preferred=True,
                                edit=lsp.WorkspaceEdit(document_changes=doc_changes),
                            )
                        )
                    break

        if code_str not in ("FRAPPE_SECURITY_DENIED", "FRAPPE_SYNTAX"):
            line_idx = diag.range.start.line
            if 0 <= line_idx < len(lines):
                line_len = len(lines[line_idx])
                actions.append(
                    lsp.CodeAction(
                        title=f"Suppress with {comment_prefix} frappe-ignore: {code_str}",
                        kind=lsp.CodeActionKind.QuickFix,
                        diagnostics=[diag],
                        edit=lsp.WorkspaceEdit(
                            changes={
                                uri: [
                                    lsp.TextEdit(
                                        range=lsp.Range(
                                            start=lsp.Position(line=line_idx, character=line_len),
                                            end=lsp.Position(line=line_idx, character=line_len),
                                        ),
                                        new_text=f"  {comment_prefix} frappe-ignore: {code_str}",
                                    )
                                ]
                            }
                        ),
                    )
                )

    return actions


@LSP_SERVER.feature(lsp.TEXT_DOCUMENT_CODE_ACTION)
async def provide_code_actions(params: lsp.CodeActionParams) -> list[lsp.CodeAction]:
    doc = _snapshot_doc(params.text_document.uri)
    return await asyncio.to_thread(_compute_code_actions, params, doc)


@LSP_SERVER.feature("frappe/get_data")
async def send_frappe_data(params: Any) -> Any:
    data_type = (
        params.get("dataType")
        if isinstance(params, dict)
        else getattr(params, "dataType", None)
    )
    match data_type:
        case "app":
            apps = list(FRAPPE_PARSER.FrappeApps.values())
            TOOL_SERVER.log_to_output(
                f"frappe/get_data(app) -> returning {len(apps)} app(s)"
            )
            return apps
    return []


@LSP_SERVER.feature("frappe/filesChanged")
async def on_files_changed(params: Any) -> None:
    """Incrementally reconcile filesystem changes reported by the VS Code watcher."""
    if not isinstance(params, dict):
        return
    changed = [str(p) for p in (params.get("changed") or []) if p]
    deleted = [str(p) for p in (params.get("deleted") or []) if p]
    if not changed and not deleted:
        return
    before_snap = FRAPPE_PARSER.engine.get_snapshot()
    before_dto_rev = before_snap.dto_revision
    before_hooks_rev = before_snap.hooks_revision
    snapshot = await asyncio.to_thread(
        FRAPPE_PARSER.engine.reconcile_paths, changed, deleted
    )
    FRAPPE_PARSER.sync_from_snapshot(snapshot)
    if snapshot.dto_revision != before_dto_rev or snapshot.hooks_revision != before_hooks_rev:
        LSP_SERVER.protocol.notify(
            "frappe/parser_initialized",
            {
                "appCount": len(FRAPPE_PARSER.FrappeApps),
                "docTypeCount": len(FRAPPE_PARSER.FrappeDocTypes),
                "mode": snapshot.discovery.mode,
            },
        )


@LSP_SERVER.feature("frappe/refresh")
async def refresh_frappe_data(_params: Any = None) -> None:
    """Re-index Frappe apps without restarting the language server process."""
    global PARSER_TASK
    bench_location = TOOL_SERVER.global_settings.get("benchLocation")
    if not bench_location and not WORKSPACE_ROOTS:
        TOOL_SERVER.log_warning("No benchLocation or workspace root; cannot refresh.")
        LSP_SERVER.protocol.notify(
            "frappe/parser_initialized", {"appCount": 0, "docTypeCount": 0}
        )
        return
    if PARSER_TASK and not PARSER_TASK.done():
        PARSER_TASK.cancel()
    PARSER_TASK = asyncio.create_task(_run_parser_init(bench_location))


@LSP_SERVER.feature("frappe/get_mcp_status")
async def get_mcp_status(_params: Any = None) -> dict[str, Any]:
    """Return redacted MCP server status (never exposes Bearer token)."""
    snap = FRAPPE_PARSER.engine.get_snapshot()
    if MCP_HTTP_SERVER is None or MCP_HTTP_SERVER.port is None:
        return {
            "running": False,
            "port": None,
            "url": None,
            "benchRoot": snap.discovery.bench_root,
            "mode": snap.discovery.mode,
            "toolCount": 0,
            "resourceCount": 0,
            "promptCount": 0,
        }
    router = MCP_HTTP_SERVER.router
    return {
        "running": True,
        "port": MCP_HTTP_SERVER.port,
        "url": MCP_HTTP_SERVER.url,
        "benchRoot": snap.discovery.bench_root,
        "mode": snap.discovery.mode,
        "toolCount": len(router.list_tools()),
        "resourceCount": len(router.list_resources()),
        "promptCount": len(router.list_prompts()),
    }


def _compute_hooks_summary() -> dict[str, Any]:
    hooks = evaluate_bench_hooks(FRAPPE_PARSER.engine)
    doc_event_count = sum(
        len(entries) for ev_map in hooks.doc_events.values() for entries in ev_map.values()
    )
    override_count = len(hooks.override_doctype_class) + len(hooks.override_whitelisted_methods)
    return {
        "docEventCount": doc_event_count,
        "overrideCount": override_count,
        "opaqueCount": len(hooks.opaque_hooks),
        "opaqueHooks": [
            {
                "app": o.app_name,
                "hook": o.hook_name,
                "file": o.file_path,
                "line": o.line,
                "raw": o.raw_expr,
            }
            for o in hooks.opaque_hooks
        ],
    }


@LSP_SERVER.feature("frappe/get_hooks_summary")
async def get_hooks_summary(_params: Any = None) -> dict[str, Any]:
    return await asyncio.to_thread(_compute_hooks_summary)


@LSP_SERVER.feature("frappe/reindex")
async def reindex_bench(_params: Any = None) -> None:
    """Clear SQLite cache and perform a fresh bench re-index."""
    cache = getattr(FRAPPE_PARSER.engine, "_cache", None)
    if cache is not None:
        cache.clear_all()
    await refresh_frappe_data()


@LSP_SERVER.feature("frappe/doctypeGraph")
async def get_doctype_graph_handler(params: Any) -> dict[str, Any] | None:
    doctype = (
        params.get("doctype")
        if isinstance(params, dict)
        else getattr(params, "doctype", None)
    )
    if not doctype:
        return None
    return await asyncio.to_thread(FRAPPE_PARSER.engine.get_doctype_graph, str(doctype))


@LSP_SERVER.feature("frappe/availableSites")
async def get_available_sites_handler(_params: Any = None) -> dict[str, Any]:
    disc = FRAPPE_PARSER.engine.get_snapshot().discovery
    sites = await asyncio.to_thread(FRAPPE_PARSER.engine.get_available_sites)
    return {
        "defaultSite": disc.default_site,
        "sites": sites,
    }


def _compute_frappe_semantic_tokens(
    fs_path: str, source: str | None, language_id: str
) -> dict[str, Any]:
    merger = SchemaMerger(FRAPPE_PARSER.engine, dep_inspector=DEP_INSPECTOR)
    tokenizer = FrappeSemanticTokenizer(
        FRAPPE_PARSER.engine, schema_merger=merger, dep_inspector=DEP_INSPECTOR
    )
    spans = tokenizer.tokenize_file(fs_path, source=source, language_id=language_id)
    return {"tokens": [sp.to_lsp_dict() for sp in spans]}


_SEMANTIC_TASKS: dict[tuple[Any, ...], asyncio.Task] = {}


@LSP_SERVER.feature("frappe/semanticTokens")
async def provide_frappe_semantic_tokens(params: Any) -> dict[str, Any]:
    """Return Frappe semantic token spans for safe client-side merging over Pylance/TSServer."""
    def param(name: str):
        return params.get(name) if isinstance(params, dict) else getattr(params, name, None)

    uri = param("uri")
    if not isinstance(uri, str) or not uri:
        return {"tokens": []}
    fs_path = _uri_to_path_or_uri(uri)
    version = param("version")
    try:
        # get_text_document can synchronously open arbitrary, unmanaged files.
        # Only take managed buffers here. The worker uses the engine's guarded disk reader.
        doc = LSP_SERVER.workspace.text_documents.get(unquote(uri))
        if version is not None and (doc is None or doc.version != version):
            return {"tokens": []}
        if doc is None and not uri.startswith("file://"):
            return {"tokens": []}
        source = doc.source if doc is not None else None
        language = (doc.language_id if doc else None) or str(param("languageId") or "")
        snapshot = FRAPPE_PARSER.engine.get_snapshot()
        key = (uri, doc.version if doc else None, language, id(snapshot))
        task = _SEMANTIC_TASKS.get(key)
        if task is None:
            task = asyncio.create_task(
                asyncio.to_thread(_compute_frappe_semantic_tokens, fs_path, source, language)
            )
            _SEMANTIC_TASKS[key] = task
            task.add_done_callback(lambda _: _SEMANTIC_TASKS.pop(key, None))
        result = await asyncio.shield(task)
        if version is not None:
            current = LSP_SERVER.workspace.text_documents.get(unquote(uri))
            if current is not doc or current.version != version:
                return {"tokens": []}
        return result
    except asyncio.CancelledError:
        raise
    except Exception:  # pylint: disable=broad-except
        TOOL_SERVER.log_error(
            f"Semantic tokens failed for {uri}:\n{traceback.format_exc()}"
        )
        return {"tokens": []}


# **********************************************************
# Required Language Server Initialization and Exit handlers.
# **********************************************************
PARSER_TASK: asyncio.Task | None = None
PY_INDEX_TASK: asyncio.Task | None = None


def _is_mcp_enabled() -> bool:
    if TOOL_SERVER.workspace_settings:
        return all(
            ws_settings.get("mcp.enabled", True) is not False
            for ws_settings in TOOL_SERVER.workspace_settings.values()
        )
    return TOOL_SERVER.global_settings.get("mcp.enabled") is not False


def _is_bench_execution_allowed() -> bool:
    if TOOL_SERVER.workspace_settings:
        return any(
            ws_settings.get("mcp.allowBenchExecution") is True
            for ws_settings in TOOL_SERVER.workspace_settings.values()
        )
    return TOOL_SERVER.global_settings.get("mcp.allowBenchExecution") is True


def _emit_mcp_telemetry(event: dict[str, Any]) -> None:
    try:
        if SERVER_LOOP is not None and not SERVER_LOOP.is_closed():
            _run_on_loop(LSP_SERVER.protocol.notify, "frappe/mcpLog", event)
        else:
            LSP_SERVER.protocol.notify("frappe/mcpLog", event)
    except Exception:  # pylint: disable=broad-except
        pass


def _ensure_mcp_server_started(snapshot: Any) -> None:
    global MCP_HTTP_SERVER, _MCP_READY_SEQ
    if not _is_mcp_enabled() or snapshot.discovery.mode == "none":
        if MCP_HTTP_SERVER is not None:
            MCP_HTTP_SERVER.stop()
            MCP_HTTP_SERVER = None
        return
    allow_exec = _is_bench_execution_allowed()
    if MCP_HTTP_SERVER is None:
        router = McpProtocolRouter(
            FRAPPE_PARSER.engine,
            refresh_before_call=False,
            telemetry_cb=_emit_mcp_telemetry,
            allow_bench_execution=allow_exec,
        )
        MCP_HTTP_SERVER = EmbeddedMcpHttpServer(router)
    else:
        MCP_HTTP_SERVER.router.bench_bridge.allow_bench_execution = allow_exec
    url, token = MCP_HTTP_SERVER.start()
    _MCP_READY_SEQ += 1
    disc = snapshot.discovery
    TOOL_SERVER.log_always(f"Frappe MCP HTTP server listening on {url}")
    LSP_SERVER.protocol.notify(
        "frappe/mcpReady",
        {
            "url": url,
            "token": token,
            "benchRoot": disc.bench_root,
            "mode": disc.mode,
            "apps": [
                {"name": name, "version": disc.app_versions.get(name)}
                for name in disc.app_order
            ],
            "version": f"{MCP_HTTP_SERVER.router.server_version}-{_MCP_READY_SEQ}",
        },
    )


async def _run_py_index_bg() -> None:
    try:
        count = await asyncio.to_thread(FRAPPE_PARSER.engine.build_python_index)
        TOOL_SERVER.log_to_output(f"Background Python index ready ({count} file(s)).")
    except asyncio.CancelledError:
        raise
    except Exception:  # pylint: disable=broad-except
        TOOL_SERVER.log_error(
            f"Background Python index failed:\n{traceback.format_exc()}"
        )


async def _run_parser_init(
    bench_location: str | None,
    configured_frappe_version: str | None = None,
) -> None:
    global PY_INDEX_TASK
    TOOL_SERVER.log_always(
        f"Starting Frappe engine for bench={bench_location or 'auto'}, "
        f"frappeVersion={configured_frappe_version or 'auto'}, roots={WORKSPACE_ROOTS}"
    )
    try:
        snapshot = await FRAPPE_PARSER.initialize(
            bench_location,
            LSP_SERVER,
            WORKSPACE_ROOTS,
            configured_frappe_version=configured_frappe_version,
        )
        reg = FRAPPE_PARSER.engine.get_registry()
        if reg.clamped:
            supported = ", ".join(f"v{m}" for m in reg.supported_majors)
            TOOL_SERVER.log_always(
                f"Detected Frappe {reg.requested_version}; using closest supported registry "
                f"v{reg.resolved_major} (supported: {supported})."
            )
        _ensure_mcp_server_started(snapshot)
        if snapshot.discovery.mode != "none":
            if PY_INDEX_TASK and not PY_INDEX_TASK.done():
                PY_INDEX_TASK.cancel()
            PY_INDEX_TASK = asyncio.create_task(_run_py_index_bg())
    except Exception:  # pylint: disable=broad-except
        TOOL_SERVER.log_error(
            f"Failed to initialize Frappe parser:\n{traceback.format_exc()}"
        )
        LSP_SERVER.protocol.notify(
            "frappe/parser_initialized",
            {"appCount": 0, "docTypeCount": 0, "error": True},
        )


def _resolve_frappe_version(init_options: dict[str, Any]) -> str | None:
    ver = (
        init_options.get("frappeVersion")
        or os.getenv("FRAPPE_VERSION")
        or TOOL_SERVER.global_settings.get("frappeVersion")
    )
    if (not ver or str(ver).strip().lower() == "auto") and TOOL_SERVER.workspace_settings:
        first_ws = next(iter(TOOL_SERVER.workspace_settings.values()))
        ws_ver = first_ws.get("frappeVersion")
        if ws_ver and str(ws_ver).strip().lower() != "auto":
            ver = ws_ver
    clean = str(ver).strip() if ver is not None else ""
    return None if not clean or clean.lower() == "auto" else clean


def _resolve_bench_location(init_options: dict[str, Any]) -> str | None:
    bench_location = (
        init_options.get("benchLocation")
        or os.getenv("FRAPPE_BENCH_PATH")
        or TOOL_SERVER.global_settings.get("benchPath")
    )
    if not bench_location and TOOL_SERVER.workspace_settings:
        first_ws = next(iter(TOOL_SERVER.workspace_settings.values()))
        bench_location = first_ws.get("benchPath")
    return bench_location or None


def _collect_workspace_roots(params: lsp.InitializeParams) -> list[str]:
    roots: list[str] = []
    for wf in params.workspace_folders or []:
        fs_path = uris.to_fs_path(wf.uri)
        if fs_path:
            roots.append(fs_path)
    if not roots and params.root_uri:
        fs_path = uris.to_fs_path(params.root_uri)
        if fs_path:
            roots.append(fs_path)
    if not roots and params.root_path:
        roots.append(params.root_path)
    return roots


@LSP_SERVER.feature(lsp.INITIALIZE)
async def initialize(params: lsp.InitializeParams) -> None:
    """LSP handler for initialize request."""
    global WORKSPACE_ROOTS, SERVER_LOOP, _SERVER_LOOP_THREAD_ID
    SERVER_LOOP = asyncio.get_running_loop()
    _SERVER_LOOP_THREAD_ID = threading.get_ident()
    TOOL_SERVER.apply_settings(params)
    init_options = params.initialization_options or {}
    WORKSPACE_ROOTS = _collect_workspace_roots(params)
    bench_location = _resolve_bench_location(init_options)
    frappe_version = _resolve_frappe_version(init_options)
    TOOL_SERVER.global_settings["benchLocation"] = bench_location
    TOOL_SERVER.global_settings["resolvedFrappeVersionOverride"] = frappe_version
    TOOL_SERVER.log_startup_info(init_options.get("settings"))
    TOOL_SERVER.log_always("Language server initialize handler finished.")


@LSP_SERVER.feature(lsp.INITIALIZED)
async def on_initialized(_params: lsp.InitializedParams) -> None:
    """Kick off Frappe app indexing after LSP handshake completes."""
    global PARSER_TASK
    bench_location = TOOL_SERVER.global_settings.get("benchLocation")
    frappe_version = TOOL_SERVER.global_settings.get("resolvedFrappeVersionOverride")
    if bench_location or WORKSPACE_ROOTS:
        if PARSER_TASK and not PARSER_TASK.done():
            PARSER_TASK.cancel()
        PARSER_TASK = asyncio.create_task(_run_parser_init(bench_location, frappe_version))
    else:
        TOOL_SERVER.log_warning(
            "benchLocation and workspace roots are empty; skipping Frappe indexing."
        )
        LSP_SERVER.protocol.notify(
            "frappe/parser_initialized", {"appCount": 0, "docTypeCount": 0}
        )


def _cancel_pending_tasks() -> None:
    with _DIAG_LOCK:
        for handle in _DIAG_TIMERS.values():
            handle.cancel()
        _DIAG_TIMERS.clear()
        for task in _DIAG_TASKS.values():
            if not task.done():
                task.cancel()
        _DIAG_TASKS.clear()
    if PARSER_TASK and not PARSER_TASK.done():
        PARSER_TASK.cancel()
    if PY_INDEX_TASK and not PY_INDEX_TASK.done():
        PY_INDEX_TASK.cancel()


@LSP_SERVER.feature(lsp.EXIT)
def on_exit(_params: Optional[Any] = None) -> None:
    """Handle clean up on exit."""
    _cancel_pending_tasks()
    if MCP_HTTP_SERVER is not None:
        MCP_HTTP_SERVER.stop()
    FRAPPE_PARSER.engine.close()
    TOOL_SERVER.handle_exit()


@LSP_SERVER.feature(lsp.SHUTDOWN)
def on_shutdown(_params: Optional[Any] = None) -> None:
    """Handle clean up on shutdown."""
    _cancel_pending_tasks()
    if MCP_HTTP_SERVER is not None:
        MCP_HTTP_SERVER.stop()
    FRAPPE_PARSER.engine.close()
    TOOL_SERVER.handle_shutdown()


# *****************************************************
# Start the server.
# *****************************************************
if __name__ == "__main__":
    LSP_SERVER.start_io()

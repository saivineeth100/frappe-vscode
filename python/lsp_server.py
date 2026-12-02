# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License.
"""Implementation of tool support over LSP."""
from __future__ import annotations

import asyncio
import os
import pathlib
import re
import sys
import threading
import traceback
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

from frappe_engine import FrappeValidator, SchemaMerger, evaluate_bench_hooks
from frappe_vscode import DEP_INSPECTOR, FRAPPE_PARSER
from frappe_vscode.utils import get_doc_type_suggestions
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
            "mcp.enabled": True,
            "mcp.allowBenchExecution": False,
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
SERVER_LOOP: asyncio.AbstractEventLoop | None = None
_SERVER_LOOP_THREAD_ID: int | None = None
MCP_HTTP_SERVER: EmbeddedMcpHttpServer | None = None
_MCP_READY_SEQ = 0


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


def _publish_diagnostics_now(uri: str) -> None:
    fs_path = _uri_to_path_or_uri(uri)
    if not _should_validate_uri(uri, fs_path):
        return
    try:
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
        lsp_diags = [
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
        LSP_SERVER.text_document_publish_diagnostics(
            lsp.PublishDiagnosticsParams(uri=uri, diagnostics=lsp_diags)
        )
    except Exception:  # pylint: disable=broad-except
        TOOL_SERVER.log_error(
            f"Diagnostics failed for {uri}:\n{traceback.format_exc()}"
        )


def _schedule_diagnostics(uri: str, delay_s: float = 0.25) -> None:
    fs_path = _uri_to_path_or_uri(uri)
    if not _should_validate_uri(uri, fs_path):
        return

    def _arm() -> None:
        with _DIAG_LOCK:
            prev = _DIAG_TIMERS.pop(uri, None)
            if prev is not None:
                prev.cancel()
            if delay_s <= 0 or SERVER_LOOP is None or SERVER_LOOP.is_closed():
                _publish_diagnostics_now(uri)
                return

            def _fire() -> None:
                with _DIAG_LOCK:
                    _DIAG_TIMERS.pop(uri, None)
                _publish_diagnostics_now(uri)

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


_JS_FORM_ON_RE = re.compile(r'frappe\.ui\.form\.on\(\s*(["\'])([^"\']*)$')


@LSP_SERVER.feature(
    lsp.TEXT_DOCUMENT_COMPLETION,
    lsp.CompletionOptions(trigger_characters=['"', "'", "."]),
)
def suggest_completion(params: lsp.CompletionParams) -> Any:
    from frappe_vscode.doc_type_helpers import FrappeSuggestionHelper

    text_doc = LSP_SERVER.workspace.get_text_document(params.text_document.uri)
    lang = (text_doc.language_id or "").lower()
    if lang in ("python", ""):
        return FrappeSuggestionHelper(params.position, text_doc, FRAPPE_PARSER)
    if lang == "javascript":
        lines = text_doc.source.splitlines()
        if 0 <= params.position.line < len(lines):
            before = lines[params.position.line][: params.position.character]
            m = _JS_FORM_ON_RE.search(before)
            if m:
                return get_doc_type_suggestions(FRAPPE_PARSER, m.group(2), True)
    return None


def _extract_quoted_token_at(line_text: str, character: int) -> str | None:
    for m in re.finditer(r'(["\'])([^"\']+)\1', line_text):
        if m.start(2) <= character <= m.end(2):
            return m.group(2)
    return None


@LSP_SERVER.feature(lsp.TEXT_DOCUMENT_HOVER)
def provide_hover(params: lsp.HoverParams) -> lsp.Hover | None:
    text_doc = LSP_SERVER.workspace.get_text_document(params.text_document.uri)
    lines = text_doc.source.splitlines()
    if not (0 <= params.position.line < len(lines)):
        return None
    token = _extract_quoted_token_at(lines[params.position.line], params.position.character)
    if not token:
        return None

    dt = FRAPPE_PARSER.engine.get_doctype(token)
    if dt is not None:
        field_count = len([f for f in dt.fields.values() if f.fieldtype not in ("Section Break", "Column Break", "Tab Break")])
        flags = [flag for flag, enabled in (("Submittable", dt.is_submittable), ("Child Table", dt.istable), ("Single", dt.issingle), ("Tree", dt.is_tree)) if enabled]
        md = [
            f"### DocType: `{dt.name}`",
            f"- **App:** `{dt.app_name}` · **Module:** `{dt.module}`",
            f"- **Fields:** {field_count}",
        ]
        if flags:
            md.append(f"- **Flags:** {', '.join(flags)}")
        if dt.description:
            md.append(f"\n{dt.description}")
        return lsp.Hover(
            contents=lsp.MarkupContent(kind=lsp.MarkupKind.Markdown, value="\n".join(md))
        )

    if "." in token:
        resolved = DEP_INSPECTOR.resolve_symbol(token)
        if resolved.get("found"):
            parts = [f"### `{resolved['dotted_path']}` ({resolved.get('kind', 'symbol')})"]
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


@LSP_SERVER.feature(lsp.TEXT_DOCUMENT_DEFINITION)
def provide_definition(params: lsp.DefinitionParams) -> lsp.Location | None:
    text_doc = LSP_SERVER.workspace.get_text_document(params.text_document.uri)
    lines = text_doc.source.splitlines()
    if not (0 <= params.position.line < len(lines)):
        return None
    token = _extract_quoted_token_at(lines[params.position.line], params.position.character)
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
    return None


@LSP_SERVER.feature("frappe/get_data")
def send_frappe_data(params: Any) -> Any:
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
    before_dto_rev = FRAPPE_PARSER.engine.get_snapshot().dto_revision
    snapshot = await asyncio.to_thread(
        FRAPPE_PARSER.engine.reconcile_paths, changed, deleted
    )
    FRAPPE_PARSER.sync_from_snapshot(snapshot)
    if snapshot.dto_revision != before_dto_rev:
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
def get_mcp_status(_params: Any = None) -> dict[str, Any]:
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


@LSP_SERVER.feature("frappe/get_hooks_summary")
def get_hooks_summary(_params: Any = None) -> dict[str, Any]:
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


@LSP_SERVER.feature("frappe/reindex")
async def reindex_bench(_params: Any = None) -> None:
    """Clear SQLite cache and perform a fresh bench re-index."""
    cache = getattr(FRAPPE_PARSER.engine, "_cache", None)
    if cache is not None:
        cache.clear_all()
    await refresh_frappe_data()


# **********************************************************
# Required Language Server Initialization and Exit handlers.
# **********************************************************
PARSER_TASK: asyncio.Task | None = None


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


async def _run_parser_init(bench_location: str | None) -> None:
    TOOL_SERVER.log_always(
        f"Starting Frappe engine for bench={bench_location or 'auto'}, roots={WORKSPACE_ROOTS}"
    )
    try:
        snapshot = await FRAPPE_PARSER.initialize(bench_location, LSP_SERVER, WORKSPACE_ROOTS)
        _ensure_mcp_server_started(snapshot)
    except Exception:  # pylint: disable=broad-except
        TOOL_SERVER.log_error(
            f"Failed to initialize Frappe parser:\n{traceback.format_exc()}"
        )
        LSP_SERVER.protocol.notify(
            "frappe/parser_initialized",
            {"appCount": 0, "docTypeCount": 0, "error": True},
        )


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
    TOOL_SERVER.global_settings["benchLocation"] = bench_location
    TOOL_SERVER.log_startup_info(init_options.get("settings"))
    TOOL_SERVER.log_always("Language server initialize handler finished.")


@LSP_SERVER.feature(lsp.INITIALIZED)
async def on_initialized(_params: lsp.InitializedParams) -> None:
    """Kick off Frappe app indexing after LSP handshake completes."""
    global PARSER_TASK
    bench_location = TOOL_SERVER.global_settings.get("benchLocation")
    if bench_location or WORKSPACE_ROOTS:
        if PARSER_TASK and not PARSER_TASK.done():
            PARSER_TASK.cancel()
        PARSER_TASK = asyncio.create_task(_run_parser_init(bench_location))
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
    if PARSER_TASK and not PARSER_TASK.done():
        PARSER_TASK.cancel()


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

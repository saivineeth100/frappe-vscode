# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License.
"""Implementation of tool support over LSP."""
from __future__ import annotations

import asyncio
import copy
import os
import pathlib
import sys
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

resolve_bundle_path(__file__)

from frappe_vscode import FRAPPE_PARSER
from frappe_vscode.doc_manager import DocChanges

TOOL_MODULE = "frappe-vscode"
TOOL_DISPLAY = "Frappe Support for VSCode"

TOOL_SERVER = ToolServer(
    ToolServerConfig(
        tool_module=TOOL_MODULE,
        tool_display=TOOL_DISPLAY,
        default_settings={"benchPath": ""},
    )
)
LSP_SERVER = TOOL_SERVER.server
WORKSPACE_ROOTS: list[str] = []


def _uri_to_path_or_uri(uri: str) -> str:
    try:
        fs_path = uris.to_fs_path(uri)
        if fs_path:
            return fs_path
    except Exception:  # pylint: disable=broad-except
        pass
    return uri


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


@LSP_SERVER.feature(lsp.TEXT_DOCUMENT_DID_SAVE)
def did_save(params: lsp.DidSaveTextDocumentParams) -> None:
    """LSP handler for textDocument/didSave request."""
    _sync_doc_buffer(params.text_document.uri)
    if params.text_document.uri.startswith("file://"):
        fs_path = _uri_to_path_or_uri(params.text_document.uri)
        FRAPPE_PARSER.engine.reconcile_paths([fs_path], [])
        FRAPPE_PARSER.sync_from_snapshot()


@LSP_SERVER.feature(lsp.TEXT_DOCUMENT_DID_CLOSE)
def did_close(params: lsp.DidCloseTextDocumentParams) -> None:
    """LSP handler for textDocument/didClose request."""
    LSP_SERVER.workspace.get_text_document(params.text_document.uri)
    if params.text_document.uri.startswith("file://"):
        FRAPPE_PARSER.engine.remove_buffer(_uri_to_path_or_uri(params.text_document.uri))
        FRAPPE_PARSER.sync_from_snapshot()


@LSP_SERVER.feature(lsp.TEXT_DOCUMENT_DID_CHANGE)
def did_change(params: lsp.DidChangeTextDocumentParams) -> None:
    from frappe_vscode import DOC_MANAGER
    from frappe_vscode.doc_type_helpers import getFunctionDetails

    _sync_doc_buffer(params.text_document.uri)
    text_doc = LSP_SERVER.workspace.get_text_document(params.text_document.uri)
    if (text_doc.language_id or "").lower() not in ("python", ""):
        return
    try:
        if len(params.content_changes) != 1:
            return
        first_change = params.content_changes[0]
        if first_change.range is None:
            return
        start_range = copy.deepcopy(first_change.range.start)
        function_details = getFunctionDetails(first_change.range.start, text_doc)
        if function_details is None:
            doc = DOC_MANAGER.get_doc(params.text_document.uri)
            if doc is None:
                return
            current_pos = doc.StartPosition.character + len(doc.ChangedText)
            if current_pos == start_range.character + len(first_change.text):
                doc.ChangedText += first_change.text
            else:
                doc.ChangedText = doc.ChangedText[: -(first_change.range_length or 0)]
            return
        t_range = copy.deepcopy(start_range)
        t_range.line += 1
        t_range.character += 1 + len(first_change.text)
        DOC_MANAGER.add_to_docs(
            params.text_document.uri,
            DocChanges("", t_range, full_text=text_doc.source),
        )
    except Exception:  # pylint: disable=broad-except
        pass


@LSP_SERVER.feature(lsp.TEXT_DOCUMENT_COMPLETION)
def suggest_completion(params: lsp.CompletionParams) -> Any:
    from frappe_vscode.doc_type_helpers import FrappeSuggestionHelper

    text_doc = LSP_SERVER.workspace.get_text_document(params.text_document.uri)
    if (text_doc.language_id or "").lower() not in ("python", ""):
        return None
    return FrappeSuggestionHelper(params.position, text_doc, FRAPPE_PARSER)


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
    snapshot = await asyncio.to_thread(
        FRAPPE_PARSER.engine.reconcile_paths, changed, deleted
    )
    FRAPPE_PARSER.sync_from_snapshot(snapshot)
    LSP_SERVER.protocol.notify(
        "frappe/parser_intiliazed",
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
            "frappe/parser_intiliazed", {"appCount": 0, "docTypeCount": 0}
        )
        return
    if PARSER_TASK and not PARSER_TASK.done():
        PARSER_TASK.cancel()
    PARSER_TASK = asyncio.create_task(_run_parser_init(bench_location))


# **********************************************************
# Required Language Server Initialization and Exit handlers.
# **********************************************************
PARSER_TASK: asyncio.Task | None = None


async def _run_parser_init(bench_location: str | None) -> None:
    TOOL_SERVER.log_always(
        f"Starting Frappe engine for bench={bench_location or 'auto'}, roots={WORKSPACE_ROOTS}"
    )
    try:
        await FRAPPE_PARSER.Intialize(bench_location, LSP_SERVER, WORKSPACE_ROOTS)
    except Exception:  # pylint: disable=broad-except
        TOOL_SERVER.log_error(
            f"Failed to initialize Frappe parser:\n{traceback.format_exc()}"
        )
        LSP_SERVER.protocol.notify(
            "frappe/parser_intiliazed",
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
    global WORKSPACE_ROOTS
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
            "frappe/parser_intiliazed", {"appCount": 0, "docTypeCount": 0}
        )


@LSP_SERVER.feature(lsp.EXIT)
def on_exit(_params: Optional[Any] = None) -> None:
    """Handle clean up on exit."""
    FRAPPE_PARSER.engine.close()
    TOOL_SERVER.handle_exit()


@LSP_SERVER.feature(lsp.SHUTDOWN)
def on_shutdown(_params: Optional[Any] = None) -> None:
    """Handle clean up on shutdown."""
    FRAPPE_PARSER.engine.close()
    TOOL_SERVER.handle_shutdown()


# *****************************************************
# Start the server.
# *****************************************************
if __name__ == "__main__":
    LSP_SERVER.start_io()

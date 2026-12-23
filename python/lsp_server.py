# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License.
"""Implementation of tool support over LSP."""
from __future__ import annotations

import asyncio
from contextlib import nullcontext
from dataclasses import asdict, dataclass, field, replace
import json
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
from frappe_engine.dependency_tracking import collect_inputs, input_signature
from frappe_engine.models import BenchSnapshot, DiagnosticItem
from frappe_engine.site_context import SiteContext
from frappe_engine.schema_index import changed_doctypes
from frappe_engine.js_analyzer import JSScan, extract_js_call_at_position, extract_js_hover_target, scan_js, use_js_scan
from frappe_engine.parso_analyzer import extract_python_call_hover_target
from frappe_engine.signature_help import build_signature_payload, format_api_hover_markdown, format_field_hover_markdown
from frappe_engine.registry import (
    ArgRole,
    DOCFIELD_MUTABLE_PROPERTIES,
    LAYOUT_FIELD_TYPES as _LAYOUT_FIELD_TYPES,
)
from frappe_engine.python_source import python_source
from frappe_engine.security import (
    is_sensitive_path,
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
_DOCUMENTS: dict[str, "_DocSnapshot"] = {}
_DOC_TASKS: dict[str, asyncio.Task] = {}
_WORKSPACE_DIAGNOSTICS: asyncio.Task | None = None
_DIAGNOSTIC_GENERATION = 0
_PUBLISHED_DIAGNOSTICS: set[str] = set()
_DISK_DIAGNOSTICS: dict[str, dict[str, Any]] = {}
_DIAGNOSTIC_DEPENDENTS: dict[tuple[str, str], set[str]] = {}
_EDITOR_DEPENDENTS: dict[tuple[str, str], set[str]] = {}
_SEMANTIC_RESULTS: dict[str, tuple[int | None, dict[str, Any]]] = {}
_METADATA_READY: asyncio.Event | None = None
_EDITOR_METADATA: tuple[BenchSnapshot, SiteContext] | None = None


def _editor_merger(engine=None):
    engine = engine or FRAPPE_PARSER.engine
    return SchemaMerger(engine, dep_inspector=DEP_INSPECTOR)


@dataclass(frozen=True)
class _DocSnapshot:
    uri: str
    source: str
    language_id: str
    version: int | None = None
    lines: tuple[str, ...] = field(init=False)
    prepared_source: Any = field(default=None, repr=False, compare=False)
    bindings: tuple[dict[str, str], dict[str, str]] | None = None
    external_symbols: dict[str, dict[str, Any]] = field(default_factory=dict)
    code_lenses: tuple[lsp.CodeLens, ...] | None = None
    inputs: frozenset[tuple[str, str]] = field(default_factory=frozenset)
    metadata_only: bool = False

    def __post_init__(self):
        object.__setattr__(self, "lines", tuple(self.source.splitlines()))


def _snapshot_doc(uri: str) -> _DocSnapshot | None:
    text_doc = LSP_SERVER.workspace.text_documents.get(unquote(uri))
    if text_doc is None:
        return None
    return _DocSnapshot(uri, text_doc.source, text_doc.language_id or "", text_doc.version)


def _editor_enabled(uri: str) -> bool:
    metadata = _EDITOR_METADATA
    return FRAPPE_PARSER.engine.is_lsp_enabled(
        _uri_to_path_or_uri(uri), context=metadata[1] if metadata else None,
    )


async def _ready_doc(uri: str, *, require_source: bool = False) -> _DocSnapshot | None:
    if require_source and PARSER_TASK and not PARSER_TASK.done():
        await asyncio.shield(PARSER_TASK)
    if not _editor_enabled(uri):
        return None
    while True:
        while task := _DOC_TASKS.get(uri):
            await asyncio.shield(task)
        if not _editor_enabled(uri):
            return None
        doc = _DOCUMENTS.get(uri)
        if not doc or not doc.metadata_only or _EDITOR_METADATA is not None:
            break
        if PARSER_TASK is None or PARSER_TASK.done():
            return None
        await asyncio.shield(PARSER_TASK)
    if doc and doc.language_id in ("python", "", "javascript", "javascriptreact") and doc.prepared_source is None:
        return None
    return doc


class _SourceIndexPending(Exception):
    """An editor feature needs the source index to finish publishing."""


def _require_source_index() -> None:
    if not FRAPPE_PARSER.engine.get_snapshot().source_index_ready:
        raise _SourceIndexPending


def _editor_request(fn, *args, snapshot: BenchSnapshot | None = None):
    engine = FRAPPE_PARSER.engine
    doc = args[-1] if args and isinstance(args[-1], _DocSnapshot) else None
    scan = use_js_scan(doc.source, _uri_to_path_or_uri(doc.uri), doc.prepared_source) if (
        doc and isinstance(doc.prepared_source, JSScan)
    ) else nullcontext()
    with engine.editor_view(snapshot), scan:
        return fn(*args)


async def _document_feature(fn, params):
    uri = params.text_document.uri
    doc = await _ready_doc(uri)
    if doc is None:
        return None
    metadata = _EDITOR_METADATA if doc.metadata_only else None
    try:
        return await asyncio.to_thread(_editor_request, fn, params, doc, snapshot=metadata[0] if metadata else None)
    except _SourceIndexPending:
        doc = await _ready_doc(uri, require_source=True)
        return await asyncio.to_thread(_editor_request, fn, params, doc) if doc else None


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
    engine = FRAPPE_PARSER.engine
    if engine.get_snapshot().discovery.mode == "none" or not engine.is_lsp_enabled(fs_path):
        return False
    key = os.path.normcase(os.path.abspath(fs_path))
    if not fs_path.lower().endswith((".py", ".js", ".jsx", ".json")):
        return False
    if engine.get_file_info(key) is not None:
        return True
    return uri in _DOCUMENTS and not is_sensitive_path(fs_path, engine.allowed_roots())


def _validate_diagnostics(fs_path: str, doc: _DocSnapshot | None = None) -> list[DiagnosticItem]:
    merger = _editor_merger()
    validator = FrappeValidator(
        FRAPPE_PARSER.engine, schema_merger=merger, dep_inspector=DEP_INSPECTOR
    )
    if doc is None or is_sensitive_path(fs_path, FRAPPE_PARSER.engine.allowed_roots()):
        return validator.validate_file(fs_path)
    else:
        language = "json" if fs_path.lower().endswith(".json") else (
            "javascript" if doc.language_id in ("javascript", "javascriptreact") else "python"
        )
        scan = use_js_scan(doc.source, fs_path, doc.prepared_source) if isinstance(
            doc.prepared_source, JSScan
        ) else nullcontext()
        with scan:
            return validator.validate_snippet(doc.source, language, file_path=fs_path)


def _format_diagnostics(items: list[DiagnosticItem]) -> list[lsp.Diagnostic]:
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


# Reject saved results produced by older diagnostic rules without rebuilding the file index.
_DIAGNOSTICS_CACHE_VERSION = 2


def _diagnostic_scope(engine, snapshot):
    registry = engine.get_registry()
    return [_DIAGNOSTICS_CACHE_VERSION, registry.requested_version, registry.resolved_major, list(snapshot.discovery.python_version),
            list(snapshot.discovery.app_order), list(snapshot.discovery.workspace_roots), bool(snapshot.doctypes)]


def _forget_disk_diagnostics(path):
    old = _DISK_DIAGNOSTICS.pop(path, None)
    if old is not None:
        for kind, name, _ in old["inputs"]:
            key = (kind, name)
            paths = _DIAGNOSTIC_DEPENDENTS.get(key)
            if paths is not None:
                paths.discard(path)
                if not paths:
                    _DIAGNOSTIC_DEPENDENTS.pop(key, None)


def _remember_disk_diagnostics(path, entry):
    _forget_disk_diagnostics(path)
    _DISK_DIAGNOSTICS[path] = entry
    for kind, name, _ in entry["inputs"]:
        _DIAGNOSTIC_DEPENDENTS.setdefault((kind, name), set()).add(path)


def _compute_diagnostics(fs_path, doc=None, cached=None):
    engine = FRAPPE_PARSER.engine
    snapshot = engine.get_snapshot()
    key = os.path.normcase(os.path.abspath(fs_path))
    version = engine.file_diagnostic_version(key)
    scope = _diagnostic_scope(engine, snapshot)
    digest = snapshot.file_payloads.get(key, {}).get("digest")
    if (doc is None and cached and version and cached["scope"] == scope
            and (cached["version"] == list(version) or digest and cached.get("digest") == digest)):
        if all(kind != "external" and input_signature(snapshot, kind, name) == value
               for kind, name, value in cached["inputs"]):
            return _format_diagnostics([DiagnosticItem(**item) for item in cached["items"]]), None

    with collect_inputs() as dependencies:
        items = _validate_diagnostics(fs_path, doc)
    if doc is not None or version is None or any(
        item.rule_id in ("FRAPPE_IO_ERROR", "FRAPPE_SECURITY_DENIED") for item in items
    ):
        return _format_diagnostics(items), None
    record = {
        "version": list(version), "digest": digest, "scope": scope, "items": [asdict(item) for item in items],
        "inputs": [[kind, name, input_signature(snapshot, kind, name)]
                   for kind, name in sorted(dependencies)],
    }
    return _format_diagnostics(items), record


def _publish_diagnostics_now(uri: str) -> None:
    fs_path = _uri_to_path_or_uri(uri)
    if not _should_validate_uri(uri, fs_path):
        return
    try:
        lsp_diags, _ = _editor_request(_compute_diagnostics, fs_path)
        if _should_validate_uri(uri, fs_path):
            _publish_problems(uri, lsp_diags)
    except Exception:  # pylint: disable=broad-except
        TOOL_SERVER.log_error(
            f"Diagnostics failed for {uri}:\n{traceback.format_exc()}"
        )


async def _publish_diagnostics_async(uri: str, writes: list | None = None) -> None:
    fs_path = _uri_to_path_or_uri(uri)
    if not _should_validate_uri(uri, fs_path):
        return
    try:
        engine = FRAPPE_PARSER.engine
        doc = _DOCUMENTS.get(uri)
        generation = _DIAGNOSTIC_GENERATION
        key = os.path.normcase(fs_path)
        payload = engine.get_snapshot().file_payloads.get(key)
        lsp_diags, record = await asyncio.to_thread(
            _editor_request, _compute_diagnostics, fs_path, doc, _DISK_DIAGNOSTICS.get(key),
        )
        if (generation == _DIAGNOSTIC_GENERATION and _DOCUMENTS.get(uri) is doc
                and engine.get_snapshot().file_payloads.get(key) is payload
                and _should_validate_uri(uri, fs_path)):
            _publish_problems(uri, lsp_diags)
            if record is not None:
                _remember_disk_diagnostics(key, record)
                if writes is not None and not any(kind == "external" for kind, _, _ in record["inputs"]):
                    writes.append((json.dumps(record, separators=(",", ":")), key, *record["version"]))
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


def _publish_problems(uri: str, problems: list[lsp.Diagnostic]) -> None:
    if problems:
        _PUBLISHED_DIAGNOSTICS.add(uri)
    elif uri in _PUBLISHED_DIAGNOSTICS:
        _PUBLISHED_DIAGNOSTICS.discard(uri)
    else:
        return
    LSP_SERVER.text_document_publish_diagnostics(lsp.PublishDiagnosticsParams(uri=uri, diagnostics=problems))


def _clear_problems(uri: str) -> None:
    timer = _DIAG_TIMERS.pop(uri, None)
    if timer is not None:
        timer.cancel()
    task = _DIAG_TASKS.pop(uri, None)
    if task is not None:
        task.cancel()
    if uri in _PUBLISHED_DIAGNOSTICS:
        _publish_problems(uri, [])


def _workspace_diagnostics(paths=None) -> None:
    global _WORKSPACE_DIAGNOSTICS
    if paths is None and _WORKSPACE_DIAGNOSTICS:
        _WORKSPACE_DIAGNOSTICS.cancel()

    async def run():
        engine = FRAPPE_PARSER.engine
        snap = engine.get_snapshot()
        candidates = paths if paths is not None else snap.file_index
        writes = []
        for path in candidates:
            uri = uris.from_fs_path(path)
            if not uri or uri in _DOCUMENTS or not engine.is_lsp_enabled(path):
                continue
            await _publish_diagnostics_async(uri, writes)
            if len(writes) >= 64:
                await asyncio.to_thread(engine.save_file_diagnostics, writes)
                writes = []
        if writes:
            await asyncio.to_thread(engine.save_file_diagnostics, writes)

    task = asyncio.create_task(run())
    if paths is None:
        _WORKSPACE_DIAGNOSTICS = task


_DOTTED_LITERAL = re.compile(r"""(["'])([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+)\1""")


def _prepare_document(doc: _DocSnapshot, saving: bool, metadata=None):
    engine = FRAPPE_PARSER.engine
    path = _uri_to_path_or_uri(doc.uri)
    if metadata is None and doc.uri.startswith("file://"):
        engine.set_buffer(path, doc.source, doc.language_id, doc.version)
        if saving:
            engine.reconcile_paths([path], [])
    site_context = metadata[1] if metadata else None
    partial_snapshot = metadata[0] if metadata else None
    if not engine.is_lsp_enabled(path, context=site_context) or is_sensitive_path(path) or len(doc.source) > 2_000_000:
        return doc, {"tokens": []}
    prepared = None
    if doc.language_id in ("python", ""):
        active_snapshot = partial_snapshot or engine.get_snapshot()
        prepared = python_source(doc.source, active_snapshot.discovery.python_version)
        _ = prepared.bindings
    elif doc.language_id in ("javascript", "javascriptreact"):
        prepared = scan_js(doc.source, path, registry=engine.get_registry())
    scan = use_js_scan(doc.source, path, prepared) if isinstance(prepared, JSScan) else nullcontext()
    with engine.editor_view(partial_snapshot), scan, collect_inputs() as inputs:
        bindings = _editor_merger().document_bindings(path) if doc.language_id in ("python", "") else None
        if metadata is not None:
            return replace(doc, prepared_source=prepared, bindings=bindings, metadata_only=True), {"tokens": []}
        external = {}
        # Only literal dotted references can be hovered or navigated by these handlers.
        for match in _DOTTED_LITERAL.finditer(doc.source):
            target = match[2]
            top = target.split(".", 1)[0]
            if target not in external and not engine.is_bench_app(top):
                resolved = DEP_INSPECTOR.resolve_symbol(target)
                if resolved.get("found"):
                    external[target] = resolved
        tokens = _compute_frappe_semantic_tokens(path, doc.source, doc.language_id)
        lenses = _compute_code_lens(doc.uri, path, doc.source) if bindings and bindings[0] else ()
        if bindings and bindings[0]:
            inputs.add(("hooks", ""))
    return replace(doc, prepared_source=prepared, bindings=bindings, external_symbols=external,
                   code_lenses=tuple(lenses), inputs=frozenset(inputs)), tokens


def _swap_document(uri: str, doc: _DocSnapshot | None) -> None:
    old = _DOCUMENTS.pop(uri, None)
    for key in old.inputs if old else ():
        paths = _EDITOR_DEPENDENTS[key]
        paths.discard(uri)
        if not paths:
            _EDITOR_DEPENDENTS.pop(key)
    if doc is not None:
        _DOCUMENTS[uri] = doc
        for key in doc.inputs:
            _EDITOR_DEPENDENTS.setdefault(key, set()).add(uri)


def _refresh_changed_inputs(before, after, paths, *, skip_uri=None):
    names = changed_doctypes(before, after, paths)
    inputs = {("doctype", name.strip().lower()) for name in names}
    for name in names:
        for view in (before, after):
            if view.editor_schemas:
                inputs.update(("doctype", parent.lower()) for parent in
                              view.editor_schemas.table_parents.get(name.casefold(), ()))
    if before.hooks_signature != after.hooks_signature:
        inputs.add(("hooks", ""))
        inputs.update(("bindings", module) for module in
                      before.bindings_by_module.keys() | after.bindings_by_module.keys()
                      if before.bindings_by_module.get(module) != after.bindings_by_module.get(module))
    if before.hook_names_signature != after.hook_names_signature:
        inputs.add(("hook_names", ""))
    for path in paths:
        inputs.add(("file", path))
        for view in (before, after):
            meta = view.file_index.get(path)
            if not meta:
                continue
            if meta[1] == "patches_txt":
                inputs.add(("patches", meta[0]))
            elif meta[1] == "python":
                module = view.file_payloads.get(path, {}).get("mod")
                if module:
                    inputs.add(("symbols", module))
    disk = set(paths)
    open_uris = set()
    for key in inputs:
        if input_signature(before, *key) == input_signature(after, *key):
            continue
        disk.update(_DIAGNOSTIC_DEPENDENTS.get(key, ()))
        open_uris.update(_EDITOR_DEPENDENTS.get(key, ()))
    for path in paths:
        uri = uris.from_fs_path(path)
        if uri in _DOCUMENTS:
            open_uris.add(uri)
        elif path not in after.file_index:
            _forget_disk_diagnostics(path)
            if uri:
                _clear_problems(uri)
    for uri in open_uris:
        if uri != skip_uri:
            _queue_document(uri)
    if disk:
        _workspace_diagnostics(disk)


def _queue_document(uri: str, *, saving: bool = False, closing: bool = False) -> None:
    doc = None if closing else _snapshot_doc(uri)
    previous = _DOC_TASKS.get(uri)
    if closing:
        _swap_document(uri, None)
        _SEMANTIC_RESULTS.pop(uri, None)
        _clear_problems(uri)

    async def update():
        if previous is not None:
            await previous
        if _DOC_TASKS.get(uri) is not asyncio.current_task():
            return
        metadata = None
        if PARSER_TASK and not PARSER_TASK.done():
            if not saving and not closing and _METADATA_READY is not None:
                await _METADATA_READY.wait()
                metadata = _EDITOR_METADATA
            if metadata is None:
                await asyncio.shield(PARSER_TASK)
        if _DOC_TASKS.get(uri) is not asyncio.current_task():
            return
        path = _uri_to_path_or_uri(uri)
        engine = FRAPPE_PARSER.engine
        with engine.editor_view() as before:
            pass
        if closing:
            if uri.startswith("file://"):
                await asyncio.to_thread(engine.remove_buffer, path)
                _workspace_diagnostics((os.path.normcase(path),))
        elif doc is not None:
            result, tokens = await asyncio.to_thread(_prepare_document, doc, saving, metadata)
            if _DOC_TASKS.get(uri) is asyncio.current_task():
                _swap_document(uri, result)
                _SEMANTIC_RESULTS[uri] = (doc.version, tokens)
                if metadata is None:
                    _schedule_diagnostics(uri, delay_s=0.05 if saving else 0.15)
        if metadata is None and uri.startswith("file://"):
            with engine.editor_view() as after:
                pass
            key = os.path.normcase(os.path.abspath(path))
            if before.file_payloads.get(key) is not after.file_payloads.get(key):
                _refresh_changed_inputs(before, after, {key}, skip_uri=uri)

    async def run():
        try:
            await update()
        finally:
            if _DOC_TASKS.get(uri) is asyncio.current_task():
                _DOC_TASKS.pop(uri, None)

    _DOC_TASKS[uri] = asyncio.create_task(run())


@LSP_SERVER.feature(lsp.TEXT_DOCUMENT_DID_OPEN)
def did_open(params: lsp.DidOpenTextDocumentParams) -> None:
    _queue_document(params.text_document.uri)


@LSP_SERVER.feature(lsp.TEXT_DOCUMENT_DID_SAVE)
def did_save(params: lsp.DidSaveTextDocumentParams) -> None:
    _queue_document(params.text_document.uri, saving=True)


@LSP_SERVER.feature(lsp.TEXT_DOCUMENT_DID_CLOSE)
def did_close(params: lsp.DidCloseTextDocumentParams) -> None:
    _queue_document(params.text_document.uri, closing=True)


@LSP_SERVER.feature(lsp.TEXT_DOCUMENT_DID_CHANGE)
def did_change(params: lsp.DidChangeTextDocumentParams) -> None:
    _queue_document(params.text_document.uri)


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
    _require_source_index()
    endpoints = FRAPPE_PARSER.engine.get_whitelisted_apis(query=query, limit=31)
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
    _require_source_index()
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
        _require_source_index()
        q = hooks_ctx.prefix.lower()
        frappe_major = FRAPPE_PARSER.engine.get_frappe_major_version()
        traced_map = FRAPPE_PARSER.engine.get_traced_hooks()
        items: list[lsp.CompletionItem] = []
        for name in FRAPPE_PARSER.engine.search_hook_names(q):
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
        _require_source_index()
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

        context = _python_context(fs_path, text_doc)
        reg = context["registry"]
        position = _source_position(text_doc, params.position)
        details = getFunctionDetails(position, text_doc, **context)
        call = getattr(details, "cursor_context", None)
        spec = reg.get_py_method(call.callee) if call else None
        doc_spec = reg.get_doc_method(call.doc_method_name) if call and call.is_doc_method else None
        method_spec = doc_spec or spec
        if method_spec and method_spec.role_at_cursor(call.arg_index, call.active_kwarg) == ArgRole.DOC_METHOD:
            _require_source_index()
        if spec and spec.role_at_cursor(call.arg_index, call.active_kwarg) == ArgRole.REPORT:
            return lsp.CompletionList(False, [
                lsp.CompletionItem(name, kind=lsp.CompletionItemKind.Reference,
                                   insert_text=name if call.within_string else f'"{name}"')
                for name in FRAPPE_PARSER.engine.search_reports(call.prefix)
            ])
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
        position = _source_position(text_doc, params.position)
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
            merger = _editor_merger()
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
    return await _document_feature(_compute_completion, params)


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
    engine = FRAPPE_PARSER.engine
    app_name = engine.get_app_for_path(hooks_fs_path)
    snap = engine.get_snapshot()
    app = snap.apps.get(app_name)
    if app is None:
        return None
    rel = asset_rel.lstrip("/\\").replace("\\", "/")
    candidate = os.path.normcase(os.path.normpath(os.path.join(app.path, app.name, rel)))
    entry = snap.get_file_info(candidate)
    return candidate if entry == (app_name, "js") else None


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
    _require_source_index()
    doctype = matches.pop()
    merger = _editor_merger()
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
    lines = source.lines if isinstance(source, _DocSnapshot) else source.splitlines()
    line = lines[position.line] if 0 <= position.line < len(lines) else ""
    prefix = line.encode("utf-16-le")[:2 * position.character].decode("utf-16-le", errors="ignore")
    return lsp.Position(line=position.line, character=len(prefix))


def _python_context(fs_path, doc=None):
    engine = FRAPPE_PARSER.engine
    merger = _editor_merger(engine)
    controllers, events = doc.bindings if doc and doc.bindings is not None else merger.document_bindings(fs_path)
    return dict(registry=engine.get_registry(), py_version=engine.get_snapshot().discovery.python_version,
                schema_merger=merger, controller_doctype=controllers, doc_event_doctypes=events)


def _compute_signature_help(params, text_doc):
    engine = FRAPPE_PARSER.engine
    reg = engine.get_registry()
    position = _source_position(text_doc, params.position)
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
        ctx = extract_call_at_position(*args, **_python_context(path, text_doc))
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
    return await _document_feature(_compute_signature_help, params)


def _api_hover(text_doc, position, path):
    engine = FRAPPE_PARSER.engine
    reg = engine.get_registry()
    args = (text_doc.source, position.line + 1, position.character)
    if text_doc.language_id in ("javascript", "javascriptreact"):
        target = extract_js_hover_target(*args, registry=reg, file_path=path)
        specs, removed, language = reg.js_methods, reg.removed_js_methods, "javascript"
    elif text_doc.language_id in ("python", ""):
        target = extract_python_call_hover_target(*args, **_python_context(path, text_doc))
        specs, removed, language = reg.py_methods, reg.removed_py_methods, "python"
        if target and target.kind == "doc_method":
            specs, removed = reg.doc_methods, reg.removed_doc_methods
    else:
        return None
    if not target:
        return None
    if target.kind in ("doc_field", "frm_field"):
        merger = _editor_merger(engine)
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
    lines = text_doc.lines
    if not (0 <= params.position.line < len(lines)):
        return None
    position = _source_position(text_doc, params.position)
    line_text = lines[params.position.line]
    fs_path = _uri_to_path_or_uri(params.text_document.uri)
    if os.path.basename(fs_path).lower() == "hooks.py":
        hook_ident = _extract_hooks_lhs_ident_at(line_text, position.character)
        if hook_ident:
            _require_source_index()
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

    merger = _editor_merger()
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
        _require_source_index()
        resolved = text_doc.external_symbols.get(token) or DEP_INSPECTOR.resolve_indexed(token)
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
    return await _document_feature(_compute_hover, params)


def _compute_definition(
    params: lsp.DefinitionParams, text_doc: _DocSnapshot
) -> lsp.Location | list[lsp.Location] | None:
    lines = text_doc.lines
    if not (0 <= params.position.line < len(lines)):
        return None
    line_text = lines[params.position.line]
    fs_path = _uri_to_path_or_uri(params.text_document.uri)
    if os.path.basename(fs_path).lower() == "hooks.py":
        hook_ident = _extract_hooks_lhs_ident_at(line_text, params.position.character)
        if hook_ident:
            _require_source_index()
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
    if dt is None and (report := FRAPPE_PARSER.engine.get_snapshot().get_report(token)):
        if report_uri := uris.from_fs_path(report.json_path):
            position = lsp.Position(0, 0)
            return lsp.Location(report_uri, lsp.Range(position, position))

    if dt is not None:
        py_candidate = pathlib.Path(dt.dir_path) / f"{pathlib.Path(dt.dir_path).name}.py"
        target_path = (os.fspath(py_candidate)
                       if FRAPPE_PARSER.engine.get_file_info(os.path.normcase(os.fspath(py_candidate))) else dt.json_path)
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
        _require_source_index()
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
        _require_source_index()
        resolved = text_doc.external_symbols.get(token) or DEP_INSPECTOR.resolve_indexed(token)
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
        if ctrl_res and ctrl_res.get("file_path"):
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
    return await _document_feature(_compute_definition, params)


def _compute_code_lens(uri: str, fs_path: str, source: str) -> list[lsp.CodeLens]:
    merger = _editor_merger()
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
    doc = await _ready_doc(uri, require_source=True)
    return list(doc.code_lenses or ()) if doc else []


_QF_KWARG_RE = re.compile(
    r"Keyword argument `([^`]+)` on `[^`]+`.*Use `([^`]+)` instead\."
)
_QF_HOOK_RE = re.compile(r"Hook `([^`]+)`.*Use `([^`]+)` instead\.")
_QF_API_RE = re.compile(r"^`([^`]+)`.*Use `([^`]+)` instead\.")


def _compute_code_actions(
    params: lsp.CodeActionParams, text_doc: _DocSnapshot
) -> list[lsp.CodeAction]:
    uri = params.text_document.uri
    lines = text_doc.lines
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
            norm = pathlib.Path(os.path.normcase(os.path.abspath(fs_path)))
            app_name = FRAPPE_PARSER.engine.get_app_for_path(fs_path)
            app_path = snap.discovery.app_paths.get(app_name)
            if app_path:
                app_pkg = pathlib.Path(app_path) / app_name
                try:
                    rel = norm.relative_to(app_pkg)
                except ValueError:
                    continue
                if rel.parts and rel.parts[0] == "patches":
                    dotted = ".".join([app_name, *rel.parts[:-1], pathlib.Path(rel.parts[-1]).stem])
                    patches_txt = os.path.join(app_path, app_name, "patches.txt")
                    patches_uri = uris.from_fs_path(patches_txt)
                    if patches_uri:
                        key = os.path.normcase(patches_txt)
                        exists = snap.get_file_info(key) is not None
                        existing_text = snap.file_payloads.get(key, {}).get("text", "")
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
    doc = await _ready_doc(params.text_document.uri, require_source=True)
    return await asyncio.to_thread(_editor_request, _compute_code_actions, params, doc) if doc is not None else []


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
    def field(name):
        return params.get(name) if isinstance(params, dict) else getattr(params, name, None)

    changed = [p for p in field("changed") or () if isinstance(p, str)]
    deleted = [p for p in field("deleted") or () if isinstance(p, str)]
    if not changed and not deleted:
        return
    engine = FRAPPE_PARSER.engine
    old_site = engine.site_context
    with engine.editor_view() as before_view:
        pass
    before_snap = engine.get_snapshot()
    before_dto_rev = before_snap.dto_revision
    before_hooks_rev = before_snap.hooks_revision
    touched: set[str] = set()
    snapshot = await asyncio.to_thread(engine.reconcile_paths, changed, deleted, reconciled=touched)
    await asyncio.to_thread(FRAPPE_PARSER.sync_from_snapshot, snapshot)
    with engine.editor_view() as after_view:
        pass
    if old_site != engine.site_context or bool(before_view.doctypes) != bool(after_view.doctypes):
        _refresh_editor_results()
    else:
        for path in touched:
            if path not in snapshot.file_index:
                _forget_disk_diagnostics(path)
                if uri := uris.from_fs_path(path):
                    _clear_problems(uri)
        _refresh_changed_inputs(before_view, after_view, touched)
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
        return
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


@LSP_SERVER.feature("frappe/get_hooks_summary")
async def get_hooks_summary(_params: Any = None) -> dict[str, Any]:
    with FRAPPE_PARSER.engine.editor_view() as snapshot:
        return snapshot.hooks_summary or {"docEventCount": 0, "overrideCount": 0, "opaqueCount": 0, "opaqueHooks": []}


@LSP_SERVER.feature("frappe/reindex")
async def reindex_bench(_params: Any = None) -> dict[str, bool]:
    """Replace the SQLite cache from disk and acknowledge when it is ready."""
    global PARSER_TASK
    while PARSER_TASK and not PARSER_TASK.done():
        await asyncio.shield(PARSER_TASK)
    location = TOOL_SERVER.global_settings.get("benchLocation")
    if not location and not WORKSPACE_ROOTS:
        return {"ok": False}
    PARSER_TASK = asyncio.create_task(_run_parser_init(location, force_reindex=True))
    return {"ok": await asyncio.shield(PARSER_TASK)}


@LSP_SERVER.feature("frappe/doctypeGraph")
async def get_doctype_graph_handler(params: Any) -> dict[str, Any] | None:
    doctype = (
        params.get("doctype")
        if isinstance(params, dict)
        else getattr(params, "doctype", None)
    )
    if not doctype:
        return None
    metadata = _EDITOR_METADATA
    return await asyncio.to_thread(
        _editor_request, FRAPPE_PARSER.engine.get_doctype_graph, str(doctype), snapshot=metadata[0] if metadata else None,
    )


@LSP_SERVER.feature("frappe/availableSites")
async def get_available_sites_handler(_params: Any = None) -> dict[str, Any]:
    disc = FRAPPE_PARSER.engine.get_snapshot().discovery
    sites = FRAPPE_PARSER.engine.get_available_sites()
    return {
        "defaultSite": disc.default_site,
        "sites": sites,
    }


def _compute_frappe_semantic_tokens(
    fs_path: str, source: str | None, language_id: str
) -> dict[str, Any]:
    merger = _editor_merger()
    tokenizer = FrappeSemanticTokenizer(
        FRAPPE_PARSER.engine, schema_merger=merger, dep_inspector=DEP_INSPECTOR
    )
    spans = tokenizer.tokenize_file(fs_path, source=source, language_id=language_id)
    return {"tokens": [sp.to_lsp_dict() for sp in spans]}


@LSP_SERVER.feature("frappe/semanticTokens")
async def provide_frappe_semantic_tokens(params: Any) -> dict[str, Any]:
    def param(name: str):
        return params.get(name) if isinstance(params, dict) else getattr(params, name, None)

    uri = param("uri")
    if not isinstance(uri, str) or not uri:
        return {"tokens": []}
    doc = await _ready_doc(uri, require_source=True)
    version, result = _SEMANTIC_RESULTS.get(uri, (None, {"tokens": []}))
    return result if doc and param("version") in (None, version) else {"tokens": []}


def _refresh_editor_results(*, workspace: bool = True) -> None:
    global _DIAGNOSTIC_GENERATION
    _DIAGNOSTIC_GENERATION += 1
    engine = FRAPPE_PARSER.engine
    for uri in tuple(_PUBLISHED_DIAGNOSTICS):
        if not engine.is_lsp_enabled(_uri_to_path_or_uri(uri)):
            _clear_problems(uri)
    for uri in _DOCUMENTS.keys() | _DOC_TASKS.keys():
        if LSP_SERVER.workspace.text_documents.get(unquote(uri)) is not None:
            _queue_document(uri)
    if workspace:
        _workspace_diagnostics()
    context = engine.site_context
    LSP_SERVER.protocol.notify("frappe/editorContextChanged", {
        "site": context.site, "apps": context.apps, "source": context.source,
    })


def _editor_preferences(params: Any):
    def get(value, key, default=None):
        return value.get(key, default) if isinstance(value, dict) else getattr(value, key, default)

    def names(value):
        return [name for name in value if isinstance(name, str)] if isinstance(value, (list, tuple)) else []

    site = get(params, "site")
    disabled = names(get(params, "disabledApps"))
    raw = get(params, "disabledBySite", ())
    by_site = {get(entry, "site"): names(get(entry, "apps")) for entry in raw or ()
               if isinstance(get(entry, "site"), str)}
    return site, disabled, by_site


@LSP_SERVER.feature("frappe/configureEditor")
async def configure_editor(params: Any) -> None:
    await asyncio.to_thread(FRAPPE_PARSER.engine.configure_editor, *_editor_preferences(params))
    _refresh_editor_results()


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


async def _run_parser_init(
    bench_location: str | None,
    configured_frappe_version: str | None = None,
    *,
    force_reindex: bool = False,
) -> bool:
    TOOL_SERVER.log_always(
        f"Starting Frappe engine for bench={bench_location or 'auto'}, "
        f"frappeVersion={configured_frappe_version or 'auto'}, roots={WORKSPACE_ROOTS}"
    )
    global _METADATA_READY, _EDITOR_METADATA
    ready = asyncio.Event()
    _METADATA_READY = ready

    def metadata_ready(snapshot, site_context):
        global _EDITOR_METADATA
        if _METADATA_READY is ready:
            _EDITOR_METADATA = (snapshot, site_context)
            ready.set()

    try:
        snapshot = await FRAPPE_PARSER.initialize(
            bench_location,
            LSP_SERVER,
            WORKSPACE_ROOTS,
            configured_frappe_version=configured_frappe_version,
            force_reindex=force_reindex,
            on_metadata_ready=metadata_ready,
        )
        _EDITOR_METADATA = None
        reg = FRAPPE_PARSER.engine.get_registry()
        if reg.clamped:
            supported = ", ".join(f"v{m}" for m in reg.supported_majors)
            TOOL_SERVER.log_always(
                f"Detected Frappe {reg.requested_version}; using closest supported registry "
                f"v{reg.resolved_major} (supported: {supported})."
            )
        _ensure_mcp_server_started(snapshot)
        _DISK_DIAGNOSTICS.clear()
        _DIAGNOSTIC_DEPENDENTS.clear()
        for path, record in (await asyncio.to_thread(FRAPPE_PARSER.engine.load_file_diagnostics)).items():
            try:
                entry = json.loads(record)
                if isinstance(entry, dict) and {"inputs", "items", "version", "scope"} <= entry.keys():
                    _remember_disk_diagnostics(path, entry)
            except (ValueError, TypeError, KeyError):
                continue
        _refresh_editor_results()
        return snapshot.discovery.mode != "none"
    except Exception:  # pylint: disable=broad-except
        TOOL_SERVER.log_error(
            f"Failed to initialize Frappe parser:\n{traceback.format_exc()}"
        )
        LSP_SERVER.protocol.notify(
            "frappe/parser_initialized",
            {"appCount": 0, "docTypeCount": 0, "error": True},
        )
        return False
    finally:
        if _METADATA_READY is ready:
            _EDITOR_METADATA = None
        ready.set()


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
    if editor_context := init_options.get("editorContext"):
        await asyncio.to_thread(FRAPPE_PARSER.engine.configure_editor, *_editor_preferences(editor_context))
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
    if _WORKSPACE_DIAGNOSTICS is not None:
        _WORKSPACE_DIAGNOSTICS.cancel()
    for task in _DOC_TASKS.values():
        task.cancel()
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

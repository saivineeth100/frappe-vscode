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

resolve_bundle_path(__file__)

from frappe_engine import (
    FrappeSemanticTokenizer,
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
from frappe_engine.models import WorkspaceState
from frappe_engine.site_context import SiteContext
from frappe_lsp import LspCodeActionProvider, LspDiagnosticsController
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
            "inlayHints.enabled": True,
        },
    )
)
LSP_SERVER = TOOL_SERVER.server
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
_EDITOR_DEPENDENTS: dict[tuple[str, str], set[str]] = {}
_SEMANTIC_RESULTS: dict[str, tuple[int | None, dict[str, Any]]] = {}
_METADATA_READY: asyncio.Event | None = None
_EDITOR_METADATA: tuple[WorkspaceState, SiteContext] | None = None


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


def _editor_request(fn, *args, snapshot: WorkspaceState | None = None):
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
    if not fs_path.lower().endswith((".py", ".js", ".jsx", ".json")) and os.path.basename(fs_path).lower() != "patches.txt":
        return False
    if engine.get_file_info(key) is not None:
        return True
    return uri in _DOCUMENTS and not is_sensitive_path(fs_path, engine.allowed_roots())


def _publish_problems_with_version(
    uri: str, version: int | None, problems: list[lsp.Diagnostic]
) -> None:
    if problems:
        _PUBLISHED_DIAGNOSTICS.add(uri)
    elif uri in _PUBLISHED_DIAGNOSTICS:
        _PUBLISHED_DIAGNOSTICS.discard(uri)
    else:
        return
    LSP_SERVER.text_document_publish_diagnostics(
        lsp.PublishDiagnosticsParams(uri=uri, version=version, diagnostics=problems)
    )


def _build_code_action_lookup() -> Any:
    from frappe_engine.diagnostics.engine_lookup import EngineLookupAdapter

    engine = FRAPPE_PARSER.engine
    return EngineLookupAdapter(engine, merger=_editor_merger(engine), dep_inspector=DEP_INSPECTOR)


def _build_code_action_prospective() -> Any:
    from frappe_engine.diagnostics.prospective import ProspectiveValidator

    engine = FRAPPE_PARSER.engine
    return ProspectiveValidator(
        DIAGNOSTICS_CONTROLLER.validation_service,
        query_service=getattr(engine, "query_service", None),
        dependency_store=getattr(engine, "dependency_store", None),
    )


def _resolve_code_action_candidate(finding: Any, _state: Any, lookup: Any) -> str | None:
    import difflib

    fields: dict[str, Any] = {}
    for ev in getattr(finding, "evidence", ()) or ():
        for f in getattr(ev, "fields", ()) or ():
            fields.setdefault(f.name, f.value)
    engine = FRAPPE_PARSER.engine
    snap = engine.get_snapshot()
    rule_id = getattr(finding, "rule_id", "")
    if rule_id == "FR-DT-001":
        dt_name = fields.get("doctype")
        if isinstance(dt_name, str) and dt_name:
            matches = difflib.get_close_matches(dt_name, list(snap.doctypes.keys()), n=1, cutoff=0.75)
            if matches:
                return matches[0]
    elif rule_id == "FR-DT-002":
        dt_name = fields.get("doctype")
        field_name = fields.get("field")
        if isinstance(dt_name, str) and isinstance(field_name, str) and lookup is not None:
            schema = lookup.get_effective_schema(dt_name)
            if schema is not None and schema.value is not None:
                valid = [f.fieldname for f in schema.value.fields]
                matches = difflib.get_close_matches(field_name, valid, n=1, cutoff=0.75)
                if matches:
                    return matches[0]
    return None


DIAGNOSTICS_CONTROLLER = LspDiagnosticsController(
    publish_fn=_publish_problems_with_version,
)
CODE_ACTION_PROVIDER = LspCodeActionProvider(
    controller=DIAGNOSTICS_CONTROLLER,
    lookup_factory=_build_code_action_lookup,
    site_name_provider=lambda: getattr(FRAPPE_PARSER.engine.site_context, "site", None) or None,
    candidate_resolver=_resolve_code_action_candidate,
    prospective_factory=_build_code_action_prospective,
)


def _build_engine_validation_kwargs(fs_path: str) -> dict[str, Any]:
    from frappe_engine.diagnostics.engine_lookup import EngineLookupAdapter

    engine = FRAPPE_PARSER.engine
    snap = engine.get_snapshot()
    app_name = engine.get_app_for_path(fs_path)
    app_root = snap.discovery.app_paths.get(app_name) if app_name else None
    rel_path: str | None = None
    if app_root:
        try:
            rel_path = os.path.relpath(fs_path, app_root).replace(os.sep, "/")
        except ValueError:
            rel_path = None
    return {
        "app_name": app_name,
        "app_root": app_root,
        "rel_path": rel_path,
        "installed_apps": tuple(engine.site_context.apps or ()),
        "all_bench_apps": tuple(snap.discovery.app_order or ()),
        "registry": engine.get_registry(),
        "py_version": snap.discovery.python_version,
        "bench_identity": snap.discovery.bench_root or "",
        "lookup": EngineLookupAdapter(engine, merger=_editor_merger(engine), dep_inspector=DEP_INSPECTOR),
    }


def _publish_diagnostics_now(uri: str) -> None:
    fs_path = _uri_to_path_or_uri(uri)
    if not _should_validate_uri(uri, fs_path):
        return
    try:
        doc = _DOCUMENTS.get(uri)
        kwargs = _build_engine_validation_kwargs(fs_path)
        if doc is not None and not is_sensitive_path(fs_path, FRAPPE_PARSER.engine.allowed_roots()):
            DIAGNOSTICS_CONTROLLER.validate_open_document_sync(
                uri=uri,
                fs_path=fs_path,
                text=doc.source,
                language_id=doc.language_id,
                version=doc.version,
                **kwargs,
            )
        else:
            text, _ = FRAPPE_PARSER.engine.get_text(fs_path)
            DIAGNOSTICS_CONTROLLER.validate_disk_file_sync(
                uri=uri,
                fs_path=fs_path,
                text=text,
                **kwargs,
            )
    except Exception:  # pylint: disable=broad-except
        TOOL_SERVER.log_error(
            f"Diagnostics failed for {uri}:\n{traceback.format_exc()}"
        )


async def _publish_diagnostics_async(uri: str, writes: list | None = None) -> None:
    del writes  # Durable disk cache writes are admitted exclusively by DIAGNOSTICS_CONTROLLER (C11).
    fs_path = _uri_to_path_or_uri(uri)
    if not _should_validate_uri(uri, fs_path):
        return
    try:
        doc = _DOCUMENTS.get(uri)
        kwargs = _build_engine_validation_kwargs(fs_path)
        if doc is not None and not is_sensitive_path(fs_path, FRAPPE_PARSER.engine.allowed_roots()):
            await DIAGNOSTICS_CONTROLLER.run_interactive(
                DIAGNOSTICS_CONTROLLER.validate_open_document_sync,
                uri=uri,
                fs_path=fs_path,
                text=doc.source,
                language_id=doc.language_id,
                version=doc.version,
                **kwargs,
            )
        else:
            text, _ = await asyncio.to_thread(FRAPPE_PARSER.engine.get_text, fs_path)
            await DIAGNOSTICS_CONTROLLER.run_background(
                DIAGNOSTICS_CONTROLLER.validate_disk_file_sync,
                uri=uri,
                fs_path=fs_path,
                text=text,
                **kwargs,
            )
    except asyncio.CancelledError:
        raise
    except (OSError, SensitivePathError, FileTooLargeError):
        DIAGNOSTICS_CONTROLLER.clear_uri(uri)
    except Exception:  # pylint: disable=broad-except
        TOOL_SERVER.log_error(
            f"Diagnostics failed for {uri}:\n{traceback.format_exc()}"
        )
    finally:
        with _DIAG_LOCK:
            current = _DIAG_TASKS.get(uri)
            if current is asyncio.current_task():
                _DIAG_TASKS.pop(uri, None)


def _schedule_diagnostics(uri: str, delay_s: float = 0.15) -> None:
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
    _publish_problems_with_version(uri, None, problems)


def _clear_problems(uri: str) -> None:
    with _DIAG_LOCK:
        timer = _DIAG_TIMERS.pop(uri, None)
        task = _DIAG_TASKS.pop(uri, None)
    if timer is not None:
        timer.cancel()
    if task is not None:
        task.cancel()
    DIAGNOSTICS_CONTROLLER.clear_uri(uri)


def _workspace_diagnostics(paths=None) -> None:
    global _WORKSPACE_DIAGNOSTICS
    if paths is None and _WORKSPACE_DIAGNOSTICS:
        _WORKSPACE_DIAGNOSTICS.cancel()
    _run_id, cancel_tok = DIAGNOSTICS_CONTROLLER.start_workspace_validation()

    async def run():
        engine = FRAPPE_PARSER.engine
        snap = engine.get_snapshot()
        candidates = paths if paths is not None else snap.file_index
        for path in candidates:
            if cancel_tok.is_cancelled:
                break
            uri = uris.from_fs_path(path)
            if not uri or uri in _DOCUMENTS or not engine.is_lsp_enabled(path):
                continue
            await _publish_diagnostics_async(uri)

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
        lenses = (
            _compute_code_lens(doc.uri, path, doc.source)
            if path.lower().endswith((".py", ".js", ".jsx", ".json"))
            else ()
        )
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
        open_uris.update(_EDITOR_DEPENDENTS.get(key, ()))
    for path in paths:
        uri = uris.from_fs_path(path)
        if uri in _DOCUMENTS:
            open_uris.add(uri)
        elif path not in after.file_index:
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
        DIAGNOSTICS_CONTROLLER.did_close(uri)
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


def _field_completion_items(
    eff: Any,
    prefix: str,
    *,
    within_string: bool,
    include_runtime: bool = False,
    position: lsp.Position | None = None,
) -> lsp.CompletionList:
    q = (prefix or "").lower()
    items: list[lsp.CompletionItem] = []
    replace_range: lsp.Range | None = None
    if within_string and position is not None:
        replace_range = lsp.Range(
            start=lsp.Position(
                line=position.line,
                character=max(0, position.character - len(prefix or "")),
            ),
            end=position,
        )
    schema_fields = {
        fname: fobj
        for fname, fobj in eff.fields.items()
        if fobj.fieldtype not in _LAYOUT_FIELD_TYPES
    }
    runtime_fields = getattr(eff, "runtime_fields", {}) or {} if include_runtime else {}
    all_names = (
        list(schema_fields.keys())
        + [n for n in runtime_fields if n not in schema_fields]
        + get_default_doc_fields(istable=eff.istable)
    )
    for fname in all_names:
        fobj = schema_fields.get(fname)
        rfobj = runtime_fields.get(fname)
        label = fobj.label if fobj and fobj.label else ""
        if q and not (
            fname.lower().startswith(q) or q in fname.lower() or q in label.lower()
        ):
            continue
        insert_text = fname if within_string else fname
        text_edit = (
            lsp.TextEdit(range=replace_range, new_text=insert_text)
            if replace_range is not None
            else None
        )
        if fobj is None and rfobj is not None:
            items.append(
                lsp.CompletionItem(
                    label=fname,
                    kind=lsp.CompletionItemKind.Field,
                    detail=f"Runtime field ({rfobj.source}) · {eff.name}",
                    insert_text=insert_text,
                    text_edit=text_edit,
                    sort_text="0",
                )
            )
        elif fobj is None:
            items.append(
                lsp.CompletionItem(
                    label=fname,
                    kind=lsp.CompletionItemKind.Field,
                    detail=f"Standard field · {eff.name}",
                    insert_text=insert_text,
                    text_edit=text_edit,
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
                    insert_text=insert_text,
                    text_edit=text_edit,
                    sort_text="0",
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
        shape_parts.append(f"`{spec.shape}`")
        if getattr(spec, "since", None):
            shape_parts.append(f"since `v{spec.since}`")
    if info is not None and info.inferred_type:
        shape_parts.append(f"type `{info.inferred_type}`")
    if shape_parts:
        lines.append(" · ".join(shape_parts))
    if spec is not None and spec.description:
        lines.append(f"\n{spec.description}")
    if (
        spec is not None
        and getattr(spec, "deprecation", None) is not None
        and spec.deprecation.applies_to_version(frappe_major)
    ):
        lines.append(f"\n**Deprecated:** {spec.deprecation.format_message(f'Hook `{name}`')}")

    if info is not None:
        usage_parts: list[str] = []
        site_count = len(info.installed_call_sites) + len(info.custom_call_sites)
        if site_count:
            apps = _format_app_groups(info.installed_call_sites, info.custom_call_sites)
            noun = "usage" if site_count == 1 else "usages"
            usage_parts.append(f"{site_count} `get_hooks` {noun}" + (f" ({apps})" if apps else ""))
        def_count = len(info.installed_usages) + len(info.custom_usages)
        if def_count:
            apps = _format_app_groups(info.installed_usages, info.custom_usages)
            noun = "definition" if def_count == 1 else "definitions"
            usage_parts.append(f"{def_count} `hooks.py` {noun}" + (f" ({apps})" if apps else ""))
        if usage_parts:
            lines.append(f"\n**References:** {' · '.join(usage_parts)}")
        if info.doctypes:
            preview = ", ".join(f"`{d}`" for d in info.doctypes[:6])
            if len(info.doctypes) > 6:
                preview += f" (+{len(info.doctypes) - 6} more)"
            lines.append(f"\n**DocTypes:** {preview}")

    if len(lines) == 1:
        return None
    return "\n".join(lines)


def _format_app_groups(installed: tuple[Any, ...], custom: tuple[Any, ...]) -> str:
    """Format concise Installed/Custom app name summary without dumping file paths."""
    groups: list[str] = []
    for label, items in (("Installed", installed), ("Custom", custom)):
        names = list(dict.fromkeys(item.app_name for item in items if getattr(item, "app_name", None)))
        if not names:
            continue
        preview = ", ".join(f"`{n}`" for n in names[:4])
        if len(names) > 4:
            preview += f" +{len(names) - 4}"
        groups.append(f"{label}: {preview}")
    return "; ".join(groups)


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
            hook_inline = f" · {spec.shape}" if spec else " · Traced"
            hook_desc = (
                "deprecated"
                if is_deprecated
                else (", ".join(info.custom_apps[:2]) if info and info.custom_apps else "frappe")
            )
            from frappe_engine.bench_graph import normalize_completion_query as _norm_q

            items.append(
                lsp.CompletionItem(
                    label=name,
                    kind=lsp.CompletionItemKind.Property,
                    detail=detail,
                    label_details=lsp.CompletionItemLabelDetails(
                        detail=hook_inline,
                        description=hook_desc,
                    ),
                    documentation=documentation,
                    tags=tags,
                    insert_text=snippet or f"{name} = ",
                    insert_text_format=(
                        lsp.InsertTextFormat.Snippet
                        if snippet
                        else lsp.InsertTextFormat.PlainText
                    ),
                    sort_text="2" if tags else ("0" if _norm_q(name).startswith(_norm_q(q)) else "1"),
                )
            )
        return lsp.CompletionList(is_incomplete=False, items=items)

    if hooks_ctx.kind == "doctype":
        dt_list = get_doc_type_suggestions(
            FRAPPE_PARSER,
            hooks_ctx.prefix,
            hooks_ctx.within_string,
            position=params.position,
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

    if hooks_ctx.kind == "cron_expr":
        from frappe_engine.cron import CRON_PRESETS, format_cron_hover_markdown

        q = hooks_ctx.prefix.strip()
        items = []
        for idx, preset in enumerate(CRON_PRESETS):
            if q and q not in preset.expression and q.lower() not in preset.description.lower():
                continue
            items.append(
                lsp.CompletionItem(
                    label=preset.expression,
                    kind=lsp.CompletionItemKind.Value,
                    detail=preset.description,
                    documentation=lsp.MarkupContent(
                        kind=lsp.MarkupKind.Markdown,
                        value=format_cron_hover_markdown(preset.expression),
                    ),
                    insert_text=preset.expression if hooks_ctx.within_string else f'"{preset.expression}"',
                    sort_text=f"{idx:02d}",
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
    from frappe_vscode.editor_service import EditorIntelligenceService
    from frappe_vscode.navigation_service import NavigationService
    from frappe_engine.template_context import JinjaTemplateContextService

    lang = (text_doc.language_id or "").lower()
    fs_path = _uri_to_path_or_uri(params.text_document.uri)
    base_name = os.path.basename(fs_path).lower()

    if base_name == "patches.txt":
        return NavigationService(FRAPPE_PARSER.engine, dep_inspector=DEP_INSPECTOR).complete_patches_txt(
            text_doc.source, params.position
        )
    if lang == "json" or base_name.endswith(".json"):
        return EditorIntelligenceService(FRAPPE_PARSER.engine).complete_json_document(
            text_doc.source, fs_path, params.position
        )
    if lang in ("html", "jinja", "jinja-html") or base_name.endswith((".html", ".jinja", ".j2")):
        return JinjaTemplateContextService(FRAPPE_PARSER.engine).complete(
            text_doc.source, file_path=fs_path, position=params.position
        )

    if lang in ("python", ""):
        if base_name == "hooks.py":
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
            from frappe_vscode.utils import build_report_completion_item

            snap = FRAPPE_PARSER.engine.get_snapshot()
            return lsp.CompletionList(False, [
                build_report_completion_item(
                    name,
                    snap.reports.get(name),
                    within_string=call.within_string,
                    query=call.prefix,
                )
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
        return EditorIntelligenceService(FRAPPE_PARSER.engine).complete_registry_methods(
            text_doc.source, lang, params.position
        )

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
            return EditorIntelligenceService(FRAPPE_PARSER.engine).complete_registry_methods(
                text_doc.source, lang, params.position
            )

        if js_ctx.kind == "db_single_doctype":
            return get_doc_type_suggestions(
                FRAPPE_PARSER,
                js_ctx.prefix,
                js_ctx.within_string,
                single_only=True,
                position=params.position,
            )
        if js_ctx.kind in ("form_doctype", "db_doctype"):
            return get_doc_type_suggestions(
                FRAPPE_PARSER,
                js_ctx.prefix,
                js_ctx.within_string,
                position=params.position,
            )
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

        if js_ctx.kind == "filter_operator":
            from frappe_engine.registry import FILTER_OPERATORS

            q = js_ctx.prefix.lower()
            replace_range = (
                lsp.Range(
                    start=lsp.Position(
                        line=params.position.line,
                        character=max(0, params.position.character - len(js_ctx.prefix)),
                    ),
                    end=params.position,
                )
                if js_ctx.within_string
                else None
            )
            return lsp.CompletionList(
                is_incomplete=False,
                items=[
                    lsp.CompletionItem(
                        label=op,
                        kind=lsp.CompletionItemKind.Operator,
                        detail="Frappe filter operator",
                        insert_text=op,
                        text_edit=(
                            lsp.TextEdit(range=replace_range, new_text=op)
                            if replace_range is not None
                            else None
                        ),
                    )
                    for op in FILTER_OPERATORS
                    if not q or op.lower().startswith(q)
                ],
            )
        if js_ctx.kind == "filter_doctype":
            merger = _editor_merger()
            items: list[lsp.CompletionItem] = []
            seen_labels: set[str] = set()
            is_inc = False
            if js_ctx.doctype:
                eff = merger.get_effective_doctype(js_ctx.doctype)
                if eff is not None:
                    f_res = _field_completion_items(
                        eff, js_ctx.prefix, within_string=js_ctx.within_string, position=params.position
                    )
                    is_inc = is_inc or f_res.is_incomplete
                    for fi in f_res.items:
                        seen_labels.add(fi.label)
                        items.append(fi)
            dt_res = get_doc_type_suggestions(
                FRAPPE_PARSER, js_ctx.prefix, js_ctx.within_string, position=params.position
            )
            is_inc = is_inc or dt_res.is_incomplete
            for di in dt_res.items:
                if di.label not in seen_labels:
                    di.sort_text = "2"
                    items.append(di)
            return lsp.CompletionList(is_incomplete=is_inc, items=items)

        if js_ctx.doctype:
            merger = _editor_merger()
            target_dt = (
                js_ctx.filter_first
                if getattr(js_ctx, "filter_first", None)
                and FRAPPE_PARSER.engine.get_doctype(js_ctx.filter_first) is not None
                else js_ctx.doctype
            )
            eff = merger.get_effective_doctype(target_dt)
            if eff is not None:
                if js_ctx.kind == "child_field" and getattr(js_ctx, "table_field", None):
                    child_eff = eff.child_tables.get(js_ctx.table_field)
                    if child_eff is not None:
                        return _field_completion_items(
                            child_eff,
                            js_ctx.prefix,
                            within_string=js_ctx.within_string,
                            position=params.position,
                        )
                    return None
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
                        eff,
                        js_ctx.prefix,
                        within_string=js_ctx.within_string,
                        position=params.position,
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
    lang = (text_doc.language_id or "").lower()
    base_name = os.path.basename(fs_path).lower()
    if lang in ("html", "jinja", "jinja-html") or base_name.endswith((".html", ".jinja", ".j2")):
        from frappe_engine.template_context import JinjaTemplateContextService

        return JinjaTemplateContextService(FRAPPE_PARSER.engine).hover(
            text_doc.source, file_path=fs_path, position=params.position
        )
    if base_name == "hooks.py":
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

    if (text_doc.language_id or "").lower() in ("python", "") and fs_path:
        from frappe_engine.click_commands import (
            collect_click_command_specs,
            format_click_command_hover_markdown,
            is_commands_module_path,
        )

        if is_commands_module_path(fs_path):
            hover_line = position.line + 1
            for cmd_spec in collect_click_command_specs(fs_path, text_doc.source):
                if cmd_spec.lineno <= hover_line <= cmd_spec.lineno + 1 and (
                    cmd_spec.func_name in line_text
                    or f"def {cmd_spec.func_name}" in line_text
                    or "@click." in line_text
                ):
                    norm_fp = fs_path.replace("\\", "/").lower()
                    origin = (
                        "bench_cli"
                        if "/bench/commands/" in norm_fp
                        else ("installed" if "/apps/frappe/" in norm_fp or "/apps/erpnext/" in norm_fp else "custom")
                    )
                    return lsp.Hover(
                        contents=lsp.MarkupContent(
                            kind=lsp.MarkupKind.Markdown,
                            value=format_click_command_hover_markdown(cmd_spec, origin=origin),
                        )
                    )

    token = _extract_quoted_token_at(line_text, position.character)
    if not token:
        return _api_hover(text_doc, position, fs_path)

    if base_name == "hooks.py":
        from frappe_engine.cron import format_cron_hover_markdown, looks_like_cron

        hooks_ctx = extract_hooks_cursor_context(
            text_doc.source,
            position.line + 1,
            position.character,
            registry=FRAPPE_PARSER.engine.get_registry(),
        )
        if (hooks_ctx is not None and hooks_ctx.kind == "cron_expr") or looks_like_cron(token):
            return lsp.Hover(
                contents=lsp.MarkupContent(
                    kind=lsp.MarkupKind.Markdown,
                    value=format_cron_hover_markdown(token),
                )
            )

    merger = _editor_merger()
    eff = merger.get_effective_doctype(token)
    if eff is not None:
        non_layout = [f for f in eff.fields.values() if f.fieldtype not in _LAYOUT_FIELD_TYPES]
        custom_fields = [f for f in non_layout if f.is_custom]
        runtime_fields = list((getattr(eff, "runtime_fields", {}) or {}).values())
        is_virtual = bool(getattr(eff, "is_virtual", False))
        badge = "Single DocType" if eff.issingle else ("Child Table" if eff.istable else "DocType")
        flags = [
            flag
            for flag, enabled in (
                ("Submittable", eff.is_submittable),
                ("Child Table", eff.istable),
                ("Single", eff.issingle),
                ("Tree", eff.is_tree),
                ("Virtual", is_virtual),
            )
            if enabled
        ]
        md = [
            f"### {badge}: `{eff.name}`",
            f"- **App:** `{eff.app_name}` · **Module:** `{eff.module}`",
            f"- **Fields:** {len(non_layout)}"
            + (f" ({len(custom_fields)} custom)" if custom_fields else "")
            + (f" · {len(runtime_fields)} runtime" if runtime_fields else ""),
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
        if runtime_fields:
            rt_preview = ", ".join(f"`{rf.fieldname}`" for rf in runtime_fields[:6])
            if len(runtime_fields) > 6:
                rt_preview += f" (+{len(runtime_fields) - 6} more)"
            md.append(f"- **Runtime Fields:** {rt_preview}")
        if eff.property_overrides:
            md.append(f"- **Property Overrides:** {len(eff.property_overrides)}")
        if eff.child_tables:
            ct_items = [f"`{k}` → `{v.name}`" for k, v in eff.child_tables.items()]
            if len(ct_items) == 1:
                md.append(f"- **Child Table:** {ct_items[0]}")
            else:
                md.append("- **Child Tables:**\n" + "\n".join(f"  - {item}" for item in ct_items))
        if eff.description:
            md.append(f"\n{eff.description}")
        src_path = getattr(eff, "file_path", None)
        if src_path:
            src_uri = uris.from_fs_path(src_path)
            if src_uri:
                md.append(f"\n[Open `{os.path.basename(src_path)}`]({src_uri})")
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


def _compute_definition(
    params: lsp.DefinitionParams, text_doc: _DocSnapshot
) -> lsp.Location | list[lsp.Location] | None:
    lines = text_doc.lines
    if not (0 <= params.position.line < len(lines)):
        return None
    line_text = lines[params.position.line]
    fs_path = _uri_to_path_or_uri(params.text_document.uri)
    if os.path.basename(fs_path).lower() == "patches.txt":
        from frappe_vscode.navigation_service import NavigationService

        locs = NavigationService(FRAPPE_PARSER.engine, dep_inspector=DEP_INSPECTOR).definition_in_patches_txt(
            text_doc.source, fs_path, params.position
        )
        if len(locs) == 1:
            return locs[0]
        return locs or None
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
        # Unquoted Python attribute access (`doc.<field>`) -> DocType field definition in JSON
        lang = (text_doc.language_id or "").lower()
        if lang in ("python", ""):
            from frappe_vscode.navigation_service import NavigationService

            position = _source_position(text_doc, params.position)
            context = _python_context(fs_path, text_doc)
            attr_ctx = extract_python_attribute_context(
                text_doc.source, position.line + 1, position.character, **context
            )
            if attr_ctx and attr_ctx.doctype and attr_ctx.prefix:
                loc = NavigationService(
                    FRAPPE_PARSER.engine, dep_inspector=DEP_INSPECTOR
                ).find_field_definition(attr_ctx.doctype, attr_ctx.prefix)
                if loc is not None:
                    return loc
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
        from frappe_vscode.navigation_service import NavigationService

        nav = NavigationService(FRAPPE_PARSER.engine, dep_inspector=DEP_INSPECTOR)
        endpoint_targets = nav.resolve_endpoint_targets(token)
        endpoint_locs = [loc for t in endpoint_targets if (loc := t.to_location()) is not None]
        if len(endpoint_locs) == 1:
            return endpoint_locs[0]
        if len(endpoint_locs) > 1:
            return endpoint_locs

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
        # Quoted field in JS form/db calls -> jump to DocType JSON field definition
        lang = (text_doc.language_id or "").lower()
        if lang in ("javascript", "javascriptreact"):
            from frappe_vscode.navigation_service import NavigationService

            position = _source_position(text_doc, params.position)
            js_ctx = extract_js_cursor_context(
                text_doc.source,
                position.line + 1,
                position.character,
                file_path=fs_path,
                registry=FRAPPE_PARSER.engine.get_registry(),
            )
            if js_ctx and js_ctx.doctype and js_ctx.kind in ("frm_field", "frm_table_field", "db_field"):
                loc = NavigationService(
                    FRAPPE_PARSER.engine, dep_inspector=DEP_INSPECTOR
                ).find_field_definition(js_ctx.doctype, token)
                if loc is not None:
                    return loc
    return None


def _compute_folding_ranges(
    params: lsp.FoldingRangeParams, text_doc: _DocSnapshot
) -> list[lsp.FoldingRange]:
    fs_path = _uri_to_path_or_uri(params.text_document.uri)
    if os.path.basename(fs_path).lower() != "patches.txt":
        return []
    from frappe_vscode.navigation_service import NavigationService

    return NavigationService(FRAPPE_PARSER.engine, dep_inspector=DEP_INSPECTOR).folding_ranges_in_patches_txt(
        text_doc.source
    )


def _compute_code_lens(uri: str, fs_path: str, source: str) -> list[lsp.CodeLens]:
    from frappe_vscode.codelens_service import (
        build_doctype_lenses,
        compute_bench_execute_lenses,
        compute_click_command_lenses,
        compute_doctype_json_lenses,
        compute_hooks_py_lenses,
        compute_js_form_lenses,
    )

    low_path = fs_path.lower()
    if low_path.endswith(".json"):
        return compute_doctype_json_lenses(
            FRAPPE_PARSER.engine, uri=uri, file_path=fs_path, source=source
        )
    if low_path.endswith((".js", ".jsx")):
        return compute_js_form_lenses(
            FRAPPE_PARSER.engine, uri=uri, file_path=fs_path, source=source
        )
    if os.path.basename(low_path) == "hooks.py":
        if not FRAPPE_PARSER.engine.get_snapshot().source_index_ready:
            return []
        return compute_hooks_py_lenses(
            FRAPPE_PARSER.engine, uri=uri, file_path=fs_path, source=source
        )

    lenses: list[lsp.CodeLens] = []
    lenses.extend(
        compute_bench_execute_lenses(
            FRAPPE_PARSER.engine, uri=uri, file_path=fs_path, source=source
        )
    )
    lenses.extend(
        compute_click_command_lenses(
            FRAPPE_PARSER.engine, uri=uri, file_path=fs_path, source=source
        )
    )

    merger = _editor_merger()
    controllers, _ = merger.document_bindings(fs_path)
    if not controllers:
        return lenses

    py_ver = FRAPPE_PARSER.engine.get_snapshot().discovery.python_version
    analysis = analyze_python(
        source, file_path=fs_path, py_version=py_ver, registry=FRAPPE_PARSER.engine.get_registry()
    )
    class_lines = {cls.name: max(0, cls.line - 1) for cls in analysis.classes}

    hooks = evaluate_bench_hooks(FRAPPE_PARSER.engine)
    for class_name, dt_name in controllers.items():
        if class_name not in class_lines:
            continue
        lenses.extend(
            build_doctype_lenses(
                FRAPPE_PARSER.engine,
                uri=uri,
                dt_name=dt_name,
                target_line=class_lines[class_name],
                hooks=hooks,
            )
        )
    return lenses


from frappe_lsp.language_handlers import register_language_handlers as _register_language_handlers

_LANGUAGE_HANDLERS = _register_language_handlers(
    LSP_SERVER,
    queue_document=_queue_document,
    document_feature=_document_feature,
    compute_completion=_compute_completion,
    compute_signature_help=_compute_signature_help,
    compute_hover=_compute_hover,
    compute_definition=_compute_definition,
    compute_folding_ranges=_compute_folding_ranges,
    ready_doc=_ready_doc,
    uri_to_path=_uri_to_path_or_uri,
)
did_open = _LANGUAGE_HANDLERS["did_open"]
did_save = _LANGUAGE_HANDLERS["did_save"]
did_close = _LANGUAGE_HANDLERS["did_close"]
did_change = _LANGUAGE_HANDLERS["did_change"]
suggest_completion = _LANGUAGE_HANDLERS["suggest_completion"]
provide_signature_help = _LANGUAGE_HANDLERS["provide_signature_help"]
provide_hover = _LANGUAGE_HANDLERS["provide_hover"]
provide_definition = _LANGUAGE_HANDLERS["provide_definition"]
provide_code_lens = _LANGUAGE_HANDLERS["provide_code_lens"]


def _compute_frappe_semantic_tokens(
    fs_path: str, source: str | None, language_id: str
) -> dict[str, Any]:
    merger = _editor_merger()
    tokenizer = FrappeSemanticTokenizer(
        FRAPPE_PARSER.engine, schema_merger=merger, dep_inspector=DEP_INSPECTOR
    )
    spans = tokenizer.tokenize_file(fs_path, source=source, language_id=language_id)
    return {"tokens": [sp.to_lsp_dict() for sp in spans]}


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


def _is_inlay_hints_enabled() -> bool:
    if TOOL_SERVER.workspace_settings:
        return all(
            ws_settings.get("inlayHints.enabled", True) is not False
            for ws_settings in TOOL_SERVER.workspace_settings.values()
        )
    return TOOL_SERVER.global_settings.get("inlayHints.enabled") is not False


def _cancel_workspace_task() -> bool:
    if _WORKSPACE_DIAGNOSTICS is not None and not _WORKSPACE_DIAGNOSTICS.done():
        _WORKSPACE_DIAGNOSTICS.cancel()
        return True
    return False


def _set_parser_task(task: asyncio.Task) -> None:
    global PARSER_TASK
    PARSER_TASK = task


from frappe_lsp.bench_handlers import (  # pylint: disable=wrong-import-position
    _editor_preferences,
    register_bench_handlers as _register_bench_handlers,
)
from frappe_lsp.cache_handlers import register_cache_handlers as _register_cache_handlers  # pylint: disable=wrong-import-position
from frappe_lsp.diagnostics_handlers import register_diagnostics_handlers as _register_diagnostics_handlers  # pylint: disable=wrong-import-position
from frappe_lsp.editor_handlers import register_editor_handlers as _register_editor_handlers  # pylint: disable=wrong-import-position
from frappe_lsp.inspector_handlers import register_inspector_handlers as _register_inspector_handlers  # pylint: disable=wrong-import-position
from frappe_lsp.live_handlers import register_live_handlers as _register_live_handlers  # pylint: disable=wrong-import-position

_DIAG_HANDLERS = _register_diagnostics_handlers(
    LSP_SERVER,
    ready_doc=_ready_doc,
    editor_request=_editor_request,
    code_action_provider=CODE_ACTION_PROVIDER,
    diagnostics_controller=DIAGNOSTICS_CONTROLLER,
    trigger_workspace_diagnostics=_workspace_diagnostics,
    cancel_workspace_task=_cancel_workspace_task,
)
provide_code_actions = _DIAG_HANDLERS["provide_code_actions"]
def _sync_mcp_host_config() -> None:
    if MCP_HTTP_SERVER is not None:
        MCP_HTTP_SERVER.router.update_host_config(
            DIAGNOSTICS_CONTROLLER.host_config,
            DIAGNOSTICS_CONTROLLER.policy_status,
        )


_GET_DATA_CURSORS, _BENCH_HANDLERS = _register_bench_handlers(
    LSP_SERVER,
    frappe_parser=FRAPPE_PARSER,
    tool_server=TOOL_SERVER,
    diagnostics_controller=DIAGNOSTICS_CONTROLLER,
    get_workspace_roots=lambda: WORKSPACE_ROOTS,
    get_parser_task=lambda: PARSER_TASK,
    set_parser_task=_set_parser_task,
    run_parser_init=lambda loc, force_reindex=False: _run_parser_init(loc, force_reindex=force_reindex),
    refresh_editor_results=_refresh_editor_results,
    refresh_changed_inputs=_refresh_changed_inputs,
    clear_problems=_clear_problems,
    ready_doc=_ready_doc,
    semantic_results=_SEMANTIC_RESULTS,
    on_host_config_updated=_sync_mcp_host_config,
)
provide_frappe_semantic_tokens = _BENCH_HANDLERS["provide_frappe_semantic_tokens"]
_register_cache_handlers(
    LSP_SERVER,
    diagnostics_controller=DIAGNOSTICS_CONTROLLER,
    get_engine=lambda: FRAPPE_PARSER.engine,
    on_cache_cleared=_refresh_editor_results,
)
_register_inspector_handlers(
    LSP_SERVER,
    get_engine=lambda: FRAPPE_PARSER.engine,
    get_editor_metadata=lambda: _EDITOR_METADATA,
    editor_request=_editor_request,
    get_mcp_http_server=lambda: MCP_HTTP_SERVER,
)
_register_editor_handlers(
    LSP_SERVER,
    get_engine=lambda: FRAPPE_PARSER.engine,
    dep_inspector=DEP_INSPECTOR,
    document_feature=_document_feature,
    source_position=_source_position,
    extract_quoted_token_at=_extract_quoted_token_at,
    uri_to_path_or_uri=_uri_to_path_or_uri,
    is_inlay_hints_enabled=_is_inlay_hints_enabled,
)
_register_live_handlers(
    LSP_SERVER,
    get_engine=lambda: FRAPPE_PARSER.engine,
    is_bench_execution_allowed=lambda: _is_bench_execution_allowed(),
)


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
            host_config=DIAGNOSTICS_CONTROLLER.host_config,
            policy_status=DIAGNOSTICS_CONTROLLER.policy_status,
        )
        MCP_HTTP_SERVER = EmbeddedMcpHttpServer(router)
    else:
        MCP_HTTP_SERVER.router.bench_bridge.allow_bench_execution = allow_exec
        _sync_mcp_host_config()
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
        DIAGNOSTICS_CONTROLLER.set_stores(
            sqlite_store=FRAPPE_PARSER.engine.sqlite_store,
            cache_store=FRAPPE_PARSER.engine.cache_store,
            dependency_store=FRAPPE_PARSER.engine.dependency_store,
        )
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
        for ws_cfg in TOOL_SERVER.workspace_settings.values():
            ws_ver = ws_cfg.get("frappeVersion") if isinstance(ws_cfg, dict) else None
            if ws_ver and str(ws_ver).strip().lower() != "auto":
                ver = ws_ver
                break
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
        site, disabled, by_site = _editor_preferences(editor_context)
        await asyncio.to_thread(FRAPPE_PARSER.engine.configure_editor, site, disabled, by_site)
        diag_cfg = editor_context.get("diagnostics") if isinstance(editor_context, dict) else None
        diag_issues = editor_context.get("diagnosticsIssues") if isinstance(editor_context, dict) else None
        inlay_enabled = editor_context.get("inlayHintsEnabled") if isinstance(editor_context, dict) else None
        if isinstance(inlay_enabled, bool):
            TOOL_SERVER.global_settings["inlayHints.enabled"] = inlay_enabled
        if isinstance(diag_cfg, dict) or isinstance(diag_issues, list):
            DIAGNOSTICS_CONTROLLER.update_host_config(
                diag_cfg if isinstance(diag_cfg, dict) else None,
                site_name=site,
                host_issues=diag_issues if isinstance(diag_issues, list) else None,
            )
            _sync_mcp_host_config()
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
    DIAGNOSTICS_CONTROLLER.cancel_workspace_validation()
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
    DIAGNOSTICS_CONTROLLER.shutdown()
    if MCP_HTTP_SERVER is not None:
        MCP_HTTP_SERVER.stop()
    FRAPPE_PARSER.engine.close()
    TOOL_SERVER.handle_exit()


@LSP_SERVER.feature(lsp.SHUTDOWN)
def on_shutdown(_params: Optional[Any] = None) -> None:
    """Handle clean up on shutdown."""
    _cancel_pending_tasks()
    DIAGNOSTICS_CONTROLLER.shutdown()
    if MCP_HTTP_SERVER is not None:
        MCP_HTTP_SERVER.stop()
    FRAPPE_PARSER.engine.close()
    TOOL_SERVER.handle_shutdown()


# *****************************************************
# Start the server.
# *****************************************************
if __name__ == "__main__":
    LSP_SERVER.start_io()

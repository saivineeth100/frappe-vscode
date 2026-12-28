"""Shared zero-dependency MCP JSON-RPC 2.0 router (tools, resources, prompts)."""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import threading
import time
from collections.abc import Callable
from typing import Any

from frappe_engine import (
    BenchBridge,
    DepInspector,
    FrappeEngine,
    SchemaMerger,
    analyze_js,
    analyze_python,
    compress_doctype_schema,
    evaluate_bench_hooks,
    get_doctype_hooks,
)
from frappe_engine.diagnostics.context import CancellationToken, ValidationRequest
from frappe_engine.diagnostics.envelope import (
    MAX_VALIDATION_ENVELOPE_BYTES,
    make_terminal_envelope,
    serialize_validation_envelope,
)
from frappe_engine.diagnostics.policy import HostDiagnosticConfig, PolicyStatus
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.models import (
    AnalysisSource,
    BufferRevision,
    DiskRevision,
    SnippetRevision,
    SourceLanguage,
    digest_source_text,
)
from frappe_engine.security import FileTooLargeError, SensitivePathError, is_sensitive_path
from frappe_lsp.diagnostic_mapping import classify_language, classify_source_role

SUPPORTED_PROTOCOL_VERSIONS = ("2025-06-18", "2025-03-26")
MAX_TEXT_PAYLOAD_BYTES = MAX_VALIDATION_ENVELOPE_BYTES
MAX_CONCURRENT_VALIDATIONS = 4


def _load_ext_version() -> str:
    pkg = pathlib.Path(__file__).resolve().parent.parent / "package.json"
    if pkg.is_file():
        try:
            return str(json.loads(pkg.read_text(encoding="utf-8")).get("version", "0.0.0-dev"))
        except (OSError, ValueError):
            pass
    return "0.0.0-dev"


def _cap_json_text(payload: Any, *, max_bytes: int = MAX_TEXT_PAYLOAD_BYTES) -> tuple[str, bool]:
    text = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    raw_bytes = len(text.encode("utf-8"))
    if raw_bytes <= max_bytes:
        return text, False
    if isinstance(payload, dict):
        trimmed = dict(payload)
        trimmed["truncated"] = True
        trimmed["truncation_hint"] = (
            f"Payload ({raw_bytes} bytes) exceeded {max_bytes} byte ceiling; refine filters or pagination."
        )
        for list_key in ("items", "references", "usages", "results", "fields", "diagnostics", "opaque_hooks"):
            if isinstance(trimmed.get(list_key), list) and len(trimmed[list_key]) > 5:
                items = trimmed[list_key]
                while len(items) > 1:
                    items = items[: max(1, len(items) // 2)]
                    trimmed[list_key] = items
                    candidate = json.dumps(trimmed, separators=(",", ":"), ensure_ascii=False)
                    if len(candidate.encode("utf-8")) <= max_bytes:
                        return candidate, True
        return json.dumps(
            {
                "truncated": True,
                "truncation_hint": trimmed["truncation_hint"],
                "keys": list(payload.keys()),
            },
            separators=(",", ":"),
        ), True
    preview_budget = max(32, max_bytes - 160)
    preview_bytes = text.encode("utf-8")[:preview_budget]
    preview_str = preview_bytes.decode("utf-8", errors="ignore")
    envelope = json.dumps(
        {
            "truncated": True,
            "truncation_hint": f"Payload ({raw_bytes} bytes) exceeded {max_bytes} byte ceiling.",
            "preview": preview_str,
        },
        separators=(",", ":"),
        ensure_ascii=False,
    )
    while len(envelope.encode("utf-8")) > max_bytes and preview_str:
        preview_str = preview_str[: max(0, len(preview_str) // 2)]
        envelope = json.dumps(
            {
                "truncated": True,
                "truncation_hint": f"Payload ({raw_bytes} bytes) exceeded {max_bytes} byte ceiling.",
                "preview": preview_str,
            },
            separators=(",", ":"),
            ensure_ascii=False,
        )
    return envelope, True


class McpProtocolRouter:
    """Stateless JSON-RPC 2.0 dispatcher for Frappe MCP tools, resources, and prompts."""

    def __init__(
        self,
        engine: FrappeEngine,
        *,
        refresh_before_call: bool = False,
        telemetry_cb: Callable[[dict[str, Any]], None] | None = None,
        allow_bench_execution: bool = False,
        bench_bridge: BenchBridge | None = None,
        validation_service: ValidationService | None = None,
        host_config: HostDiagnosticConfig | None = None,
        policy_status: PolicyStatus = PolicyStatus.VALID,
        standalone_mode: bool = False,
    ) -> None:
        self.engine = engine
        self.refresh_before_call = refresh_before_call
        self.telemetry_cb = telemetry_cb
        self.server_version = _load_ext_version()
        self.bench_bridge = bench_bridge or BenchBridge(
            engine, allow_bench_execution=allow_bench_execution
        )
        self._validation_service = validation_service or ValidationService()
        self._host_config = host_config or HostDiagnosticConfig()
        self._policy_status = policy_status
        self._standalone_mode = standalone_mode
        self._validation_sem = threading.BoundedSemaphore(MAX_CONCURRENT_VALIDATIONS)
        self._active_validations_lock = threading.Lock()
        self._active_validations: dict[tuple[str, int | str], CancellationToken] = {}
        self._svc_lock = threading.RLock()
        self._cached_revs: tuple[int, int, int, int] | None = None
        self._cached_services: tuple[Any, DepInspector, SchemaMerger, ValidationService] | None = None
        self._py_index_cache: dict[str, tuple[tuple[Any, ...], Any, str | None]] = {}
        self._js_index_cache: dict[str, tuple[tuple[Any, ...], Any]] = {}

    def cancel_validation(self, scope: str, request_id: int | str) -> bool:
        """Cooperatively cancel an active validation matching *(scope, request_id)*."""
        if isinstance(request_id, bool) or not isinstance(request_id, (int, str)):
            return False
        with self._active_validations_lock:
            tok = self._active_validations.get((scope, request_id))
            if tok is not None:
                tok.cancel()
                return True
        return False

    def update_host_config(
        self,
        host_config: HostDiagnosticConfig,
        policy_status: PolicyStatus = PolicyStatus.VALID,
    ) -> None:
        """Synchronize live host diagnostic policy from the owning LSP server."""
        with self._svc_lock:
            self._host_config = host_config
            self._policy_status = policy_status

    def cancel_scope(self, scope: str) -> int:
        """Cancel all active validations owned by *scope* (e.g. expired/deleted HTTP session)."""
        count = 0
        with self._active_validations_lock:
            for (sc, _rid), tok in list(self._active_validations.items()):
                if sc == scope:
                    tok.cancel()
                    count += 1
        return count

    def _maybe_refresh(self) -> None:
        if self.refresh_before_call:
            ttl = float(os.getenv("FRAPPE_MCP_STAT_TTL", "2.0"))
            self.engine.refresh_if_stale(ttl_seconds=ttl)

    def _make_services(self):
        snap = self.engine.get_snapshot()
        rev_key = (
            snap.dto_revision,
            snap.customization_revision,
            snap.hooks_revision,
            snap.buffer_revision,
        )
        with self._svc_lock:
            if self._cached_services is not None and self._cached_revs == rev_key:
                return self._cached_services
            hooks = evaluate_bench_hooks(self.engine)
            dep = DepInspector(self.engine)
            merger = SchemaMerger(self.engine, hooks=hooks, dep_inspector=dep)
            self._cached_services = (hooks, dep, merger, self._validation_service)
            self._cached_revs = rev_key
            return self._cached_services

    def _file_signature(self, fpath: str) -> tuple[tuple[Any, ...], str] | None:
        buf = self.engine.get_buffer_info(fpath)
        if buf is not None:
            digest = hashlib.blake2b(buf.text.encode("utf-8"), digest_size=12).digest()
            return ("live", buf.version, len(buf.text), digest), buf.text
        try:
            st = os.stat(fpath)
            text, _ = self.engine.get_text(fpath)
        except (OSError, SensitivePathError, FileTooLargeError):
            return None
        return ("disk", st.st_mtime_ns, st.st_size), text

    def _get_cached_python(
        self, fpath: str, app_paths: dict[str, str], py_ver: tuple[int, int]
    ) -> tuple[Any, str | None] | None:
        sig_and_text = self._file_signature(fpath)
        if sig_and_text is None:
            return None
        sig, text = sig_and_text
        registry = self.engine.get_registry()
        full_sig = (sig, py_ver, registry)
        with self._svc_lock:
            cached = self._py_index_cache.get(fpath)
            if cached is not None and cached[0] == full_sig:
                return cached[1], cached[2]
        analysis = analyze_python(text, file_path=fpath, py_version=py_ver, registry=registry)
        mod_dotted = self.engine.infer_dotted_module(fpath, app_paths)
        with self._svc_lock:
            self._py_index_cache[fpath] = (full_sig, analysis, mod_dotted)
        return analysis, mod_dotted

    def _get_cached_js(self, fpath: str) -> Any | None:
        sig_and_text = self._file_signature(fpath)
        if sig_and_text is None:
            return None
        sig, text = sig_and_text
        registry = self.engine.get_registry()
        sig = (sig, registry)
        with self._svc_lock:
            cached = self._js_index_cache.get(fpath)
            if cached is not None and cached[0] == sig:
                return cached[1]
        analysis = analyze_js(text, file_path=fpath, registry=registry)
        with self._svc_lock:
            self._js_index_cache[fpath] = (sig, analysis)
        return analysis

    def handle_request(
        self,
        message: dict[str, Any],
        *,
        request_scope: str | None = None,
        require_session_for_validation: bool = False,
    ) -> dict[str, Any] | None:
        """Process a single JSON-RPC 2.0 message; returns None for notifications."""
        msg_id = message.get("id")
        method = message.get("method")
        params = message.get("params") or {}

        if not isinstance(method, str):
            if msg_id is None:
                return None
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32600, "message": "Invalid Request: missing method"},
            }

        # Notifications have no id
        if msg_id is None:
            if method == "notifications/cancelled" and isinstance(params, dict):
                req_id = params.get("requestId")
                if request_scope is not None and not isinstance(req_id, bool) and isinstance(req_id, (int, str)):
                    self.cancel_validation(request_scope, req_id)
            return None

        if isinstance(msg_id, bool) or not isinstance(msg_id, (int, str)):
            return {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32600, "message": "Invalid Request: id must be int or string"},
            }

        try:
            result = self._dispatch(
                method,
                params,
                request_scope=request_scope,
                request_id=msg_id,
                require_session_for_validation=require_session_for_validation,
            )
            return {"jsonrpc": "2.0", "id": msg_id, "result": result}
        except KeyError as exc:
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32601, "message": f"Method not found: {exc.args[0]}"},
            }
        except ValueError as exc:
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32602, "message": str(exc)},
            }
        except Exception as exc:  # pylint: disable=broad-except
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32603, "message": f"Internal error: {exc}"},
            }

    def _dispatch(
        self,
        method: str,
        params: dict[str, Any],
        *,
        request_scope: str | None = None,
        request_id: int | str | None = None,
        require_session_for_validation: bool = False,
    ) -> Any:
        if method == "initialize":
            req_ver = params.get("protocolVersion")
            proto = (
                req_ver if req_ver in SUPPORTED_PROTOCOL_VERSIONS else SUPPORTED_PROTOCOL_VERSIONS[0]
            )
            return {
                "protocolVersion": proto,
                "capabilities": {
                    "tools": {"listChanged": True},
                    "resources": {"subscribe": False, "listChanged": True},
                    "prompts": {"listChanged": False},
                },
                "serverInfo": {"name": "frappe-vscode", "version": self.server_version},
            }
        if method == "ping":
            return {}
        if method == "tools/list":
            return {"tools": self.list_tools()}
        if method == "tools/call":
            return self.call_tool(
                str(params.get("name") or ""),
                params.get("arguments") or {},
                request_scope=request_scope,
                request_id=request_id,
                require_session_for_validation=require_session_for_validation,
            )
        if method == "resources/list":
            return {"resources": self.list_resources()}
        if method == "resources/read":
            return self.read_resource(str(params.get("uri") or ""))
        if method == "prompts/list":
            return {"prompts": self.list_prompts()}
        if method == "prompts/get":
            return self.get_prompt(str(params.get("name") or ""), params.get("arguments") or {})
        raise KeyError(method)

    def list_tools(self) -> list[dict[str, Any]]:
        tools = [
            {
                "name": "get_effective_doctype",
                "description": (
                    "Return the token-compressed effective DocType schema merging base JSON, "
                    "exported Custom Fields, Property Setters, child tables, and controller/override methods."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "doctype": {"type": "string", "description": "Canonical DocType name"},
                        "field_filter": {"type": "string", "description": "Optional substring filter"},
                        "include_child_tables": {
                            "type": "string",
                            "enum": ["none", "summary", "full"],
                            "default": "summary",
                        },
                        "include_methods": {"type": "boolean", "default": True},
                        "include_permissions": {"type": "boolean", "default": False},
                    },
                    "required": ["doctype"],
                },
            },
            {
                "name": "trace_doctype_hooks",
                "description": (
                    "Trace cross-app execution hooks for a DocType in sites/apps.txt order "
                    "(doc_events, wildcard '*' events, override_doctype_class, doctype_js, and opaque hooks)."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "doctype": {"type": "string"},
                        "event": {"type": "string", "description": "Optional lifecycle event filter"},
                    },
                    "required": ["doctype"],
                },
            },
            {
                "name": "resolve_frappe_symbol",
                "description": (
                    "Safely resolve a dotted Python symbol across frappe, erpnext, custom apps, "
                    "or installed site-packages without executing code."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "dotted_path": {"type": "string"},
                    },
                    "required": ["dotted_path"],
                },
            },
            {
                "name": "search_whitelisted_apis",
                "description": "Search @frappe.whitelist() endpoints across the indexed bench.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "app": {"type": "string"},
                        "allow_guest_only": {"type": "boolean", "default": False},
                        "limit": {"type": "integer", "default": 20, "minimum": 1, "maximum": 50},
                        "offset": {"type": "integer", "default": 0, "minimum": 0},
                    },
                    "required": ["query"],
                },
            },
            {
                "name": "find_doctype_references",
                "description": (
                    "Find Link/Dynamic Link fields, hooks.py entries, and Python/JS call sites "
                    "referencing a DocType."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "doctype": {"type": "string"},
                        "fieldname": {"type": "string"},
                        "limit": {"type": "integer", "default": 30, "minimum": 1, "maximum": 100},
                        "offset": {"type": "integer", "default": 0, "minimum": 0},
                    },
                    "required": ["doctype"],
                },
            },
            {
                "name": "find_field_usages",
                "description": (
                    "Find all usages of a specific DocType field across base/Custom Field definitions, "
                    "fetch_from/depends_on expressions, Property Setters, Python, JS, and Reports."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "doctype": {"type": "string"},
                        "fieldname": {"type": "string"},
                        "limit": {"type": "integer", "default": 50, "minimum": 1, "maximum": 100},
                        "offset": {"type": "integer", "default": 0, "minimum": 0},
                    },
                    "required": ["doctype", "fieldname"],
                },
            },
            {
                "name": "explain_permission_chain",
                "description": (
                    "Aggregate DocType permissions, permlevel field mappings, Custom DocPerms, "
                    "permission_query_conditions, has_permission hooks, and User Permission Link fields."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "doctype": {"type": "string"},
                    },
                    "required": ["doctype"],
                },
            },
            {
                "name": "validate_frappe_file",
                "description": (
                    "Run the deterministic Frappe validator on an authorized workspace file "
                    "or an explicit inline code snippet (strictly read-only)."
                ),
                "inputSchema": {
                    "type": "object",
                    "oneOf": [
                        {
                            "properties": {
                                "file_path": {"type": "string", "minLength": 1},
                            },
                            "required": ["file_path"],
                            "additionalProperties": False,
                        },
                        {
                            "properties": {
                                "code": {"type": "string"},
                                "language": {
                                    "type": "string",
                                    "enum": ["python", "javascript", "json", "patches"],
                                },
                                "context_path": {"type": "string", "minLength": 1},
                                "doctype_context": {"type": "string", "minLength": 1},
                            },
                            "required": ["code", "language"],
                            "additionalProperties": False,
                        },
                    ],
                },
            },
            {
                "name": "list_bench_commands",
                "description": (
                    "List indexed Click / bench CLI commands across custom apps, installed apps "
                    "(e.g. frappe/erpnext), and frappe/bench CLI (prioritizing live workspace repo "
                    "source over the bundled registry). Read-only; never executes commands."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "app": {"type": "string", "description": "Optional app name filter"},
                        "origin": {
                            "type": "string",
                            "enum": ["bench_cli", "installed", "custom"],
                        },
                        "query": {"type": "string", "description": "Optional substring filter"},
                        "exported_only": {"type": "boolean", "default": False},
                        "limit": {"type": "integer", "default": 50, "minimum": 1, "maximum": 200},
                    },
                },
            },
            {
                "name": "list_scheduler_jobs",
                "description": (
                    "List scheduler_events jobs across indexed hooks.py files enriched with "
                    "5-field cron validation, human-readable descriptions, and next UTC run times."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "app": {"type": "string"},
                        "frequency": {"type": "string"},
                        "invalid_cron_only": {"type": "boolean", "default": False},
                        "limit": {"type": "integer", "default": 50, "minimum": 1, "maximum": 200},
                    },
                },
            },
            {
                "name": "find_api_usages",
                "description": (
                    "Reverse-impact lookup over references_and_relations for frappe.db.*/API calls, "
                    "whitelisted endpoints, routes, assets, roles, print formats, fields, or DocTypes."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "target_kind": {
                            "type": "string",
                            "enum": [
                                "api",
                                "endpoint",
                                "callable",
                                "route",
                                "asset",
                                "role",
                                "print_format",
                                "field",
                                "doctype",
                            ],
                        },
                        "target_key": {"type": "string"},
                        "role": {"type": "string"},
                        "limit": {"type": "integer", "default": 50, "minimum": 1, "maximum": 200},
                    },
                    "required": ["target_kind", "target_key"],
                },
            },
        ]
        if self.bench_bridge.allow_bench_execution:
            tools.extend(
                [
                    {
                        "name": "run_frappe_tests",
                        "description": (
                            "Run allowlisted Frappe unit tests (`bench --site <site> run-tests --app <app> --module <module>`) "
                            "and return a concise pass/fail summary."
                        ),
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "site": {"type": "string"},
                                "app": {"type": "string"},
                                "module": {"type": "string"},
                            },
                            "required": ["site", "app", "module"],
                        },
                    },
                    {
                        "name": "inspect_live_customizations",
                        "description": (
                            "Read-only query of live Custom Field and Property Setter records for a DocType "
                            "in the active dev site."
                        ),
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "site": {"type": "string"},
                                "doctype": {"type": "string"},
                            },
                            "required": ["site", "doctype"],
                        },
                    },
                ]
            )
        return tools

    def call_tool(
        self,
        name: str,
        args: dict[str, Any],
        *,
        request_scope: str | None = None,
        request_id: int | str | None = None,
        require_session_for_validation: bool = False,
    ) -> dict[str, Any]:
        self._maybe_refresh()
        start = time.perf_counter()

        # Validation bypasses generic _cap_json_text trimming to preserve exact ValidationEnvelope.
        if name == "validate_frappe_file":
            env, text, is_error = self._tool_validate_file(
                args,
                request_scope=request_scope,
                request_id=request_id,
                require_session=require_session_for_validation,
            )
            truncated = bool(env.get("transport", {}).get("truncated", False))
            duration_ms = round((time.perf_counter() - start) * 1000.0, 2)
            if self.telemetry_cb is not None:
                self.telemetry_cb(
                    {
                        "tool": name,
                        "durationMs": duration_ms,
                        "payloadBytes": len(text.encode("utf-8")),
                        "truncated": truncated,
                        "error": is_error,
                    }
                )
            return {
                "content": [{"type": "text", "text": text}],
                "isError": is_error,
            }

        is_error = False
        payload: Any
        try:
            if name == "get_effective_doctype":
                payload, is_error = self._tool_get_effective_doctype(args)
            elif name == "trace_doctype_hooks":
                payload = self._tool_trace_doctype_hooks(args)
            elif name == "resolve_frappe_symbol":
                payload, is_error = self._tool_resolve_symbol(args)
            elif name == "search_whitelisted_apis":
                payload = self._tool_search_whitelisted_apis(args)
            elif name == "find_doctype_references":
                payload = self._tool_find_doctype_references(args)
            elif name == "find_field_usages":
                payload, is_error = self._tool_find_field_usages(args)
            elif name == "explain_permission_chain":
                payload, is_error = self._tool_explain_permission_chain(args)
            elif name == "list_bench_commands":
                payload = self._tool_list_bench_commands(args)
            elif name == "list_scheduler_jobs":
                payload = self._tool_list_scheduler_jobs(args)
            elif name == "find_api_usages":
                payload = self._tool_find_api_usages(args)
            elif name == "run_frappe_tests":
                payload = self.bench_bridge.run_frappe_tests(
                    str(args.get("site") or ""),
                    str(args.get("app") or ""),
                    str(args.get("module") or ""),
                )
                is_error = not bool(payload.get("passed"))
            elif name == "inspect_live_customizations":
                payload = self.bench_bridge.inspect_live_customizations(
                    str(args.get("site") or ""),
                    str(args.get("doctype") or ""),
                )
            else:
                raise KeyError(name)
        except KeyError:
            raise
        except Exception as exc:  # pylint: disable=broad-except
            payload = {"error": str(exc)}
            is_error = True

        text, truncated = _cap_json_text(payload)
        duration_ms = round((time.perf_counter() - start) * 1000.0, 2)
        if self.telemetry_cb is not None:
            self.telemetry_cb(
                {
                    "tool": name,
                    "durationMs": duration_ms,
                    "payloadBytes": len(text.encode("utf-8")),
                    "truncated": truncated,
                    "error": is_error,
                }
            )
        return {
            "content": [{"type": "text", "text": text}],
            "isError": is_error,
        }

    def _tool_get_effective_doctype(self, args: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        doctype = str(args.get("doctype") or "").strip()
        if not doctype:
            return {"error": "Missing required argument: doctype"}, True
        _, _, merger, _ = self._make_services()
        eff = merger.get_effective_doctype(doctype)
        if eff is None:
            suggestions = self.engine.search_doctypes(doctype, max_count=5)
            return {
                "error": f"DocType '{doctype}' not found in indexed bench.",
                "suggestions": suggestions,
            }, True
        child_mode = str(args.get("include_child_tables") or "summary")
        if child_mode not in ("none", "summary", "full"):
            child_mode = "summary"
        compressed = compress_doctype_schema(
            eff,
            field_filter=args.get("field_filter"),
            include_child_tables=child_mode,  # type: ignore[arg-type]
            include_methods=bool(args.get("include_methods", True)),
            include_permissions=bool(args.get("include_permissions", False)),
        )
        return compressed, False

    def _tool_trace_doctype_hooks(self, args: dict[str, Any]) -> dict[str, Any]:
        doctype = str(args.get("doctype") or "").strip()
        event_filter = str(args.get("event") or "").strip() or None
        hooks, _, _, _ = self._make_services()

        doc_events_out: dict[str, list[dict[str, Any]]] = {}
        for dt_key in (doctype, "*"):
            ev_map = hooks.doc_events.get(dt_key) or {}
            for ev_name, entries in ev_map.items():
                if event_filter and ev_name != event_filter:
                    continue
                bucket = doc_events_out.setdefault(ev_name, [])
                for entry in entries:
                    bucket.append(
                        {
                            "app": entry.app_name,
                            "target": entry.target,
                            "wildcard": dt_key == "*",
                            "file": entry.file_path,
                            "line": entry.line,
                        }
                    )

        override_chain = hooks.override_doctype_class.get(doctype)
        overrides = (
            {
                "history": [
                    {"app": e.app_name, "target": e.target, "file": e.file_path, "line": e.line}
                    for e in override_chain.entries
                ],
                "effective_winner": (
                    {
                        "app": override_chain.effective_winner.app_name,
                        "target": override_chain.effective_winner.target,
                    }
                    if override_chain.effective_winner
                    else None
                ),
            }
            if override_chain
            else None
        )

        dt_hooks = get_doctype_hooks(hooks, doctype)
        return {
            "doctype": doctype,
            "doc_events": doc_events_out,
            "override_doctype_class": overrides,
            "doctype_js": [
                {"app": e.app_name, "path": e.target, "line": e.line}
                for e in hooks.doctype_js.get(doctype, [])
            ],
            "doctype_list_js": [
                {"app": e.app_name, "path": e.target, "line": e.line}
                for e in hooks.doctype_list_js.get(doctype, [])
            ],
            "doctype_tree_js": dt_hooks["doctype_tree_js"],
            "doctype_calendar_js": dt_hooks["doctype_calendar_js"],
            "permission_query_conditions": dt_hooks["permission_query_conditions"],
            "has_permission": dt_hooks["has_permission"],
            "opaque_hooks": [
                {"app": o.app_name, "hook": o.hook_name, "line": o.line, "raw": o.raw_expr}
                for o in hooks.opaque_hooks
                if o.hook_name
                in (
                    "doc_events",
                    "override_doctype_class",
                    "doctype_js",
                    "doctype_list_js",
                    "doctype_tree_js",
                    "doctype_calendar_js",
                    "permission_query_conditions",
                    "has_permission",
                )
            ],
        }

    def _tool_resolve_symbol(self, args: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        dotted = str(args.get("dotted_path") or "").strip()
        if not dotted:
            return {"error": "Missing required argument: dotted_path"}, True
        _, dep, _, _ = self._make_services()
        res = dep.resolve_symbol(dotted)
        return res, not bool(res.get("found"))

    def _tool_search_whitelisted_apis(self, args: dict[str, Any]) -> dict[str, Any]:
        query = str(args.get("query") or "").lower().strip()
        app_filter = str(args.get("app") or "").strip() or None
        allow_guest_only = bool(args.get("allow_guest_only", False))
        limit = min(50, max(1, int(args.get("limit") or 20)))
        offset = max(0, int(args.get("offset") or 0))

        endpoints = self.engine.get_whitelisted_apis(
            query=query, app=app_filter, allow_guest_only=allow_guest_only
        )
        matches = [
            {
                "dotted_path": ep.dotted_path,
                "app": ep.app_name,
                "allow_guest": ep.allow_guest,
                "params": [p.get("n") for p in ep.params],
                "docstring": ep.docstring,
                "file": ep.file_path,
                "line": ep.line,
            }
            for ep in endpoints
        ]
        total = len(matches)
        page = matches[offset : offset + limit]
        return {
            "query": query,
            "total_count": total,
            "offset": offset,
            "limit": limit,
            "truncated": offset + len(page) < total,
            "results": page,
        }

    def _tool_find_field_usages(self, args: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        doctype = str(args.get("doctype") or "").strip()
        fieldname = str(args.get("fieldname") or "").strip()
        if not doctype or not fieldname:
            return {"error": "Both 'doctype' and 'fieldname' are required."}, True
        limit = min(100, max(1, int(args.get("limit") or 50)))
        offset = max(0, int(args.get("offset") or 0))
        hooks, _, merger, _ = self._make_services()
        res = self.engine.find_field_usages(
            doctype,
            fieldname,
            schema_merger=merger,
            hooks=hooks,
            limit=limit,
            offset=offset,
        )
        return res, False

    def _tool_explain_permission_chain(self, args: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        doctype = str(args.get("doctype") or "").strip()
        if not doctype:
            return {"error": "Missing required argument: doctype"}, True
        hooks, _, merger, _ = self._make_services()
        res = self.engine.explain_permission_chain(
            doctype, schema_merger=merger, hooks=hooks
        )
        if res is None:
            return {
                "error": f"DocType '{doctype}' not found in indexed bench.",
                "suggestions": self.engine.search_doctypes(doctype, max_count=5),
            }, True
        return res, False

    def _tool_find_doctype_references(self, args: dict[str, Any]) -> dict[str, Any]:
        doctype = str(args.get("doctype") or "").strip()
        fieldname = str(args.get("fieldname") or "").strip() or None
        limit = min(100, max(1, int(args.get("limit") or 30)))
        offset = max(0, int(args.get("offset") or 0))

        snap = self.engine.get_snapshot()
        refs: list[dict[str, Any]] = []
        hooks, _, merger, _ = self._make_services()

        # 1. Link / Table / Custom Field / Dynamic Link references across effective DocTypes
        for dt_name, dt_schema in sorted(snap.doctypes.items()):
            eff = merger.get_effective_doctype(dt_name)
            fields_iter = eff.fields.values() if eff is not None else dt_schema.fields.values()
            eff_fields = eff.fields if eff is not None else dt_schema.fields
            for fobj in fields_iter:
                if fobj.fieldtype in ("Link", "Table", "Table MultiSelect") and fobj.options == doctype:
                    if fieldname and fobj.fieldname != fieldname:
                        continue
                    refs.append(
                        {
                            "kind": "doctype_field",
                            "source_doctype": dt_name,
                            "app": dt_schema.app_name,
                            "fieldname": fobj.fieldname,
                            "fieldtype": fobj.fieldtype,
                            "source": fobj.source,
                            "file": dt_schema.json_path,
                        }
                    )
                elif fobj.fieldtype == "Dynamic Link" and fobj.options:
                    ctrl_field = eff_fields.get(fobj.options.strip())
                    if ctrl_field is not None and ctrl_field.default == doctype:
                        if fieldname and fobj.fieldname != fieldname:
                            continue
                        refs.append(
                            {
                                "kind": "dynamic_link_field",
                                "source_doctype": dt_name,
                                "app": dt_schema.app_name,
                                "fieldname": fobj.fieldname,
                                "options_field": fobj.options,
                                "file": dt_schema.json_path,
                            }
                        )
            for link_meta in dt_schema.links:
                if isinstance(link_meta, dict) and link_meta.get("link_doctype") == doctype:
                    link_fn = link_meta.get("link_fieldname")
                    if fieldname and link_fn != fieldname:
                        continue
                    refs.append(
                        {
                            "kind": "doctype_link",
                            "source_doctype": dt_name,
                            "app": dt_schema.app_name,
                            "fieldname": link_fn,
                            "file": dt_schema.json_path,
                        }
                    )

        # 2. hooks.py references
        for ev_name, entries in (hooks.doc_events.get(doctype) or {}).items():
            for e in entries:
                refs.append(
                    {
                        "kind": "hook_doc_event",
                        "event": ev_name,
                        "app": e.app_name,
                        "target": e.target,
                        "file": e.file_path,
                        "line": e.line,
                    }
                )
        if doctype in hooks.override_doctype_class:
            for e in hooks.override_doctype_class[doctype].entries:
                refs.append(
                    {
                        "kind": "hook_override_class",
                        "app": e.app_name,
                        "target": e.target,
                        "file": e.file_path,
                        "line": e.line,
                    }
                )

        # 3. Python and JS call sites (via incremental index cache)
        py_ver = snap.discovery.python_version
        with self._svc_lock:
            for stale_path in [p for p in self._py_index_cache if p not in snap.file_index]:
                self._py_index_cache.pop(stale_path, None)
            for stale_path in [p for p in self._js_index_cache if p not in snap.file_index]:
                self._js_index_cache.pop(stale_path, None)

        for fpath, (app_name, fkind) in sorted(snap.file_index.items()):
            if fkind not in ("python", "js"):
                continue
            if fkind == "python":
                cached_py = self._get_cached_python(fpath, snap.discovery.app_paths, py_ver)
                if cached_py is None:
                    continue
                analysis, _ = cached_py
                for call in analysis.frappe_calls:
                    if call.doctype_arg == doctype:
                        if fieldname and fieldname not in call.field_args:
                            continue
                        refs.append(
                            {
                                "kind": "python_call",
                                "app": app_name,
                                "callee": call.callee,
                                "file": fpath,
                                "line": call.line,
                            }
                        )
            else:
                js_res = self._get_cached_js(fpath)
                if js_res is None:
                    continue
                for call in js_res.calls:
                    if call.doctype_arg == doctype:
                        refs.append(
                            {
                                "kind": "js_call",
                                "app": app_name,
                                "callee": call.callee,
                                "file": fpath,
                                "line": call.line,
                            }
                        )

        total = len(refs)
        page = refs[offset : offset + limit]
        return {
            "doctype": doctype,
            "total_count": total,
            "offset": offset,
            "limit": limit,
            "truncated": offset + len(page) < total,
            "references": page,
        }

    def _tool_validate_file(
        self,
        args: dict[str, Any],
        *,
        request_scope: str | None = None,
        request_id: int | str | None = None,
        require_session: bool = False,
    ) -> tuple[dict[str, Any], str, bool]:
        if require_session and not request_scope:
            return make_terminal_envelope(
                "rejected",
                reason="session_required",
                message="Validation over HTTP requires an initialized Mcp-Session-Id.",
            )

        if not isinstance(args, dict):
            return make_terminal_envelope(
                "rejected",
                reason="invalid_arguments",
                message="Arguments must be a JSON object.",
            )

        has_file = "file_path" in args
        has_code = "code" in args
        if has_file == has_code:
            return make_terminal_envelope(
                "rejected",
                reason="invalid_arguments",
                message="Provide exactly one of 'file_path' or ('code' + 'language').",
            )

        if has_file:
            allowed_keys = {"file_path"}
            unknown = set(args.keys()) - allowed_keys
            if unknown:
                return make_terminal_envelope(
                    "rejected",
                    reason="invalid_arguments",
                    message=f"Unknown argument(s) for file mode: {sorted(unknown)}",
                )
            file_path_raw = args.get("file_path")
            if not isinstance(file_path_raw, str) or not file_path_raw.strip():
                return make_terminal_envelope(
                    "rejected",
                    reason="invalid_arguments",
                    message="'file_path' must be a non-empty string.",
                )
            if "://" in file_path_raw:
                return make_terminal_envelope(
                    "rejected",
                    reason="invalid_arguments",
                    message="URI schemes are not permitted in 'file_path'.",
                )
        else:
            allowed_keys = {"code", "language", "context_path", "doctype_context"}
            unknown = set(args.keys()) - allowed_keys
            if unknown:
                return make_terminal_envelope(
                    "rejected",
                    reason="invalid_arguments",
                    message=f"Unknown argument(s) for snippet mode: {sorted(unknown)}",
                )
            code_raw = args.get("code")
            lang_raw = args.get("language")
            if not isinstance(code_raw, str):
                return make_terminal_envelope(
                    "rejected",
                    reason="invalid_arguments",
                    message="'code' must be a string.",
                )
            if not isinstance(lang_raw, str) or lang_raw not in ("python", "javascript", "json", "patches"):
                return make_terminal_envelope(
                    "rejected",
                    reason="invalid_arguments",
                    message="'language' must be one of: python, javascript, json, patches.",
                )
            if len(code_raw.encode("utf-8")) > 2_000_000:
                return make_terminal_envelope(
                    "rejected",
                    reason="file_too_large",
                    message="Snippet exceeds 2,000,000 UTF-8 byte limit.",
                )

        # Bounded validation concurrency admission (no unbounded thread waiting)
        if not self._validation_sem.acquire(blocking=False):
            return make_terminal_envelope(
                "failed",
                reason="resource_limit",
                message="Validation worker pool is busy; retry later.",
            )

        token = CancellationToken()
        reg_key: tuple[str, int | str] | None = None
        if request_scope is not None and request_id is not None:
            reg_key = (request_scope, request_id)
            with self._active_validations_lock:
                if reg_key in self._active_validations:
                    self._validation_sem.release()
                    return make_terminal_envelope(
                        "rejected",
                        reason="duplicate_request_id",
                        message="Duplicate active validation request ID in session.",
                    )
                self._active_validations[reg_key] = token

        try:
            from frappe_engine.diagnostics.engine_lookup import EngineLookupAdapter

            _, dep, merger, _ = self._make_services()
            lookup = EngineLookupAdapter(self.engine, merger=merger, dep_inspector=dep)
            snap = self.engine.get_snapshot()
            registry = self.engine.get_registry()
            site_name = self.engine.site_context.site if not self._standalone_mode else None
            installed_apps = tuple(self.engine.site_context.apps or ())
            all_bench_apps = tuple(snap.discovery.app_order or ())

            if has_file:
                file_path_str = str(args["file_path"])
                allowed_roots = self.engine.allowed_roots()
                if not allowed_roots:
                    return make_terminal_envelope(
                        "rejected",
                        reason="access_denied",
                        message="No authorized workspace roots are configured.",
                    )
                if is_sensitive_path(file_path_str, allowed_roots):
                    return make_terminal_envelope(
                        "rejected",
                        reason="access_denied",
                        message="Access to sensitive or unauthorized path denied.",
                    )
                try:
                    text, origin_raw = self.engine.get_text(file_path_str)
                except (SensitivePathError, PermissionError):
                    return make_terminal_envelope(
                        "rejected",
                        reason="access_denied",
                        message="Access to requested file path denied.",
                    )
                except FileTooLargeError:
                    return make_terminal_envelope(
                        "rejected",
                        reason="file_too_large",
                        message="File exceeds 2,000,000 UTF-8 byte limit.",
                    )
                except OSError:
                    return make_terminal_envelope(
                        "failed",
                        reason="io_error",
                        message="Requested file could not be read.",
                    )

                lang = classify_language(file_path_str)
                if lang is None:
                    return make_terminal_envelope(
                        "not_applicable",
                        reason="unsupported_language",
                        message="File extension is outside supported Frappe diagnostic languages.",
                    )

                origin: str = "live_editor" if (origin_raw in ("live", "live_editor") and not self._standalone_mode) else "disk"
                canonical = os.path.abspath(file_path_str)
                digest = digest_source_text(text)
                if origin == "live_editor":
                    buf = self.engine.get_buffer_info(file_path_str)
                    rev = BufferRevision(1, buf.version if buf else None, snap.buffer_revision, digest)
                else:
                    try:
                        st = os.stat(canonical)
                        st_dev, st_ino, st_mtime_ns, st_size = st.st_dev, st.st_ino, st.st_mtime_ns, st.st_size
                    except OSError:
                        st_dev, st_ino, st_mtime_ns, st_size = 0, 0, 0, len(text.encode("utf-8"))
                    rev = DiskRevision(
                        canonical_path=canonical,
                        dev=st_dev,
                        ino=st_ino,
                        mtime_ns=st_mtime_ns,
                        size_bytes=st_size,
                        byte_digest=digest,
                        text_digest=digest,
                    )

                app_name = self.engine.get_app_for_path(canonical)
                app_root = snap.discovery.app_paths.get(app_name) if app_name else None
                rel_path: str | None = None
                if app_root:
                    try:
                        rel_path = os.path.relpath(canonical, app_root).replace(os.sep, "/")
                    except ValueError:
                        rel_path = None

                source = AnalysisSource(
                    canonical_path=canonical,
                    origin=origin,  # type: ignore[arg-type]
                    language=lang,
                    text=text,
                    revision=rev,
                    source_generation=snap.buffer_revision,
                )
                req = ValidationRequest(
                    source=source,
                    app_name=app_name,
                    app_root=app_root,
                    rel_path=rel_path,
                    site_name=site_name,
                    bench_identity=snap.discovery.bench_root or "",
                    scope_kind="site" if site_name else "bench",
                    source_role=classify_source_role(rel_path, lang),
                    host_config=self._host_config,
                    policy_status=self._policy_status,
                    installed_apps=installed_apps,
                    all_bench_apps=all_bench_apps,
                    registry=registry,
                    py_version=snap.discovery.python_version,
                    lookup=lookup,
                )
                result = self._validation_service.validate(req, cancellation=token)
                return serialize_validation_envelope(
                    result,
                    text,
                    policy_state=self._policy_status,
                    expose_path=True,
                )

            # Snippet mode
            code_str = str(args["code"])
            lang_enum = SourceLanguage(str(args["language"]))
            context_path = args.get("context_path")
            doctype_context = args.get("doctype_context")
            app_name = None
            app_root = None
            rel_path = None
            if isinstance(context_path, str) and context_path:
                allowed_roots = self.engine.allowed_roots()
                if is_sensitive_path(context_path, allowed_roots):
                    return make_terminal_envelope(
                        "rejected",
                        reason="access_denied",
                        message="Access to context_path denied.",
                    )
                app_name = self.engine.get_app_for_path(context_path)
                app_root = snap.discovery.app_paths.get(app_name) if app_name else None
                if app_root:
                    try:
                        rel_path = os.path.relpath(os.path.abspath(context_path), app_root).replace(os.sep, "/")
                    except ValueError:
                        rel_path = None

            if rel_path is None and isinstance(doctype_context, str) and doctype_context.strip():
                dt_name = doctype_context.strip()
                slug = dt_name.lower().replace(" ", "_").replace("-", "_")
                ext_map = {
                    SourceLanguage.PYTHON: "py",
                    SourceLanguage.JAVASCRIPT: "js",
                    SourceLanguage.JSON: "json",
                    SourceLanguage.PATCHES: "txt",
                }
                ext = ext_map.get(lang_enum, "py")
                dt_meta = self.engine.get_doctype(dt_name)
                if dt_meta is not None and dt_meta.app_name:
                    app_name = app_name or dt_meta.app_name
                    app_root = app_root or snap.discovery.app_paths.get(app_name)
                rel_path = f"{app_name or 'app'}/doctype/{slug}/{slug}.{ext}"

            digest = digest_source_text(code_str)
            source = AnalysisSource(
                canonical_path=None,
                origin="snippet",
                language=lang_enum,
                text=code_str,
                revision=SnippetRevision(request_nonce="mcp", text_digest=digest),
                source_generation=0,
            )
            req = ValidationRequest(
                source=source,
                app_name=app_name,
                app_root=app_root,
                rel_path=rel_path,
                site_name=site_name,
                bench_identity=snap.discovery.bench_root or "",
                scope_kind="site" if site_name else "bench",
                source_role=classify_source_role(rel_path, lang_enum),
                host_config=self._host_config,
                policy_status=self._policy_status,
                installed_apps=installed_apps,
                all_bench_apps=all_bench_apps,
                registry=registry,
                py_version=snap.discovery.python_version,
                lookup=lookup,
            )
            result = self._validation_service.validate(req, cancellation=token)
            return serialize_validation_envelope(
                result,
                code_str,
                policy_state=self._policy_status,
                expose_path=False,
            )
        finally:
            if reg_key is not None:
                with self._active_validations_lock:
                    self._active_validations.pop(reg_key, None)
            self._validation_sem.release()

    def list_resources(self) -> list[dict[str, Any]]:
        return [
            {
                "uri": "frappe://bench/overview",
                "name": "Frappe Bench Overview",
                "description": "Bench mode, installed apps in sites/apps.txt order, versions, and Python version.",
                "mimeType": "application/json",
            },
            {
                "uri": "frappe://hooks/merged",
                "name": "Merged Bench Hooks",
                "description": "Ordered cross-app doc_events, overrides, fixtures, scheduler_events, and opaque hook pointers.",
                "mimeType": "application/json",
            },
            {
                "uri": "frappe://hooks/traced",
                "name": "Traced frappe.get_hooks Calls",
                "description": "AST-traced frappe.get_hooks() call sites, associated DocTypes, and installed vs custom app usages.",
                "mimeType": "application/json",
            },
        ]

    def read_resource(self, uri: str) -> dict[str, Any]:
        self._maybe_refresh()
        if uri == "frappe://bench/overview":
            snap = self.engine.get_snapshot()
            disc = snap.discovery
            payload = {
                "mode": disc.mode,
                "bench_root": disc.bench_root,
                "default_site": disc.default_site,
                "python_version": f"{disc.python_version[0]}.{disc.python_version[1]}",
                "doctype_count": len(snap.doctypes),
                "apps": [
                    {
                        "name": app_name,
                        "version": disc.app_versions.get(app_name),
                        "path": disc.app_paths.get(app_name),
                        "doctype_count": sum(
                            len(m.doctypes) for m in snap.apps[app_name].modules.values()
                        )
                        if app_name in snap.apps
                        else 0,
                    }
                    for app_name in disc.app_order
                ],
            }
            text, _ = _cap_json_text(payload)
            return {
                "contents": [
                    {"uri": uri, "mimeType": "application/json", "text": text}
                ]
            }

        if uri == "frappe://hooks/merged":
            hooks, _, _, _ = self._make_services()
            payload = {
                "evaluated_files": hooks.evaluated_files,
                "doc_events": {
                    dt: {
                        ev: [{"app": e.app_name, "target": e.target, "line": e.line} for e in entries]
                        for ev, entries in ev_map.items()
                    }
                    for dt, ev_map in hooks.doc_events.items()
                },
                "override_doctype_class": {
                    dt: {
                        "effective_winner": chain.effective_winner.target
                        if chain.effective_winner
                        else None,
                        "history": [
                            {"app": e.app_name, "target": e.target, "line": e.line}
                            for e in chain.entries
                        ],
                    }
                    for dt, chain in hooks.override_doctype_class.items()
                },
                "override_whitelisted_methods": {
                    k: {
                        "effective_winner": chain.effective_winner.target
                        if chain.effective_winner
                        else None,
                        "history": [
                            {"app": e.app_name, "target": e.target, "line": e.line}
                            for e in chain.entries
                        ],
                    }
                    for k, chain in hooks.override_whitelisted_methods.items()
                },
                "fixtures": hooks.fixtures,
                "scheduler_events": {
                    freq: [{"app": e.app_name, "target": e.target, "line": e.line} for e in entries]
                    for freq, entries in hooks.scheduler_events.items()
                },
                "opaque_hooks": [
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
            text, _ = _cap_json_text(payload)
            return {
                "contents": [
                    {"uri": uri, "mimeType": "application/json", "text": text}
                ]
            }

        if uri == "frappe://hooks/traced":
            traced = self.engine.get_traced_hooks()
            payload = {
                "hook_count": len(traced),
                "hooks": {
                    hname: {
                        "inferred_type": info.inferred_type,
                        "doctypes": list(info.doctypes),
                        "installed_call_sites": [
                            {
                                "app": s.app_name,
                                "module": s.module,
                                "symbol": s.symbol,
                                "file": s.file_path,
                                "line": s.line,
                                "access_kind": s.access_kind,
                                "doctypes": list(s.doctypes),
                                "default": s.default_raw,
                            }
                            for s in info.installed_call_sites
                        ],
                        "custom_call_sites": [
                            {
                                "app": s.app_name,
                                "module": s.module,
                                "symbol": s.symbol,
                                "file": s.file_path,
                                "line": s.line,
                                "access_kind": s.access_kind,
                                "doctypes": list(s.doctypes),
                                "default": s.default_raw,
                            }
                            for s in info.custom_call_sites
                        ],
                        "installed_usages": [
                            {
                                "app": u.app_name,
                                "file": u.file_path,
                                "line": u.line,
                                "doctypes": list(u.doctypes),
                                "targets": list(u.targets),
                            }
                            for u in info.installed_usages
                        ],
                        "custom_usages": [
                            {
                                "app": u.app_name,
                                "file": u.file_path,
                                "line": u.line,
                                "doctypes": list(u.doctypes),
                                "targets": list(u.targets),
                            }
                            for u in info.custom_usages
                        ],
                    }
                    for hname, info in traced.items()
                },
            }
            text, _ = _cap_json_text(payload)
            return {
                "contents": [
                    {"uri": uri, "mimeType": "application/json", "text": text}
                ]
            }

        raise ValueError(f"Unknown resource URI: {uri}")

    def list_prompts(self) -> list[dict[str, Any]]:
        return [
            {
                "name": "scaffold-safe-override",
                "description": "Inspect effective DocType schema and existing hooks before writing an upgrade-safe extension.",
                "arguments": [
                    {"name": "doctype", "description": "Target DocType name", "required": True},
                    {"name": "goal", "description": "Desired customization behavior", "required": False},
                ],
            },
            {
                "name": "create-whitelisted-api",
                "description": "Create a permission-checked @frappe.whitelist() endpoint and matching client call.",
                "arguments": [
                    {"name": "app", "description": "Custom app name", "required": True},
                    {"name": "feature_description", "description": "Endpoint purpose", "required": True},
                ],
            },
            {
                "name": "write-idempotent-patch",
                "description": "Write an idempotent patches.txt migration script for Frappe v14+/v15+.",
                "arguments": [
                    {"name": "app", "description": "Custom app name", "required": True},
                    {"name": "patch_purpose", "description": "Migration goal", "required": True},
                ],
            },
        ]

    def _tool_list_bench_commands(self, args: dict[str, Any]) -> dict[str, Any]:
        qsvc = getattr(self.engine, "query_service", None)
        if qsvc is None or not hasattr(qsvc, "get_commands"):
            return {"commands": [], "coverage": "unknown"}
        limit = max(1, min(int(args.get("limit") or 50), 200))
        page = qsvc.get_commands(
            app_id=str(args["app"]) if args.get("app") else None,
            origin=str(args["origin"]) if args.get("origin") else None,
            exported_only=bool(args.get("exported_only")),
            query=str(args["query"]) if args.get("query") else None,
            limit=limit,
        )
        return {
            "count": len(page.items),
            "next_cursor": page.next_cursor,
            "commands": [
                {
                    "app": c.app_id,
                    "origin": c.origin,
                    "name": c.command_name,
                    "command_path": c.command_path,
                    "kind": c.kind,
                    "is_exported": c.is_exported,
                    "help": c.help_text,
                    "file_path": c.file_path,
                    "line": c.line,
                }
                for c in page.items
            ],
        }

    def _tool_list_scheduler_jobs(self, args: dict[str, Any]) -> dict[str, Any]:
        qsvc = getattr(self.engine, "query_service", None)
        if qsvc is None or not hasattr(qsvc, "get_scheduler_jobs"):
            return {"jobs": [], "coverage": "unknown"}
        limit = max(1, min(int(args.get("limit") or 50), 200))
        res = qsvc.get_scheduler_jobs(
            app_id=str(args["app"]) if args.get("app") else None,
            frequency=str(args["frequency"]) if args.get("frequency") else None,
            invalid_cron_only=bool(args.get("invalid_cron_only")),
        )
        jobs = (res.value or ())[:limit]
        return {
            "coverage": res.coverage.value,
            "count": len(jobs),
            "jobs": [
                {
                    "app": j.app_id,
                    "frequency": j.frequency,
                    "cron_expr": j.cron_expr,
                    "cron_valid": j.cron_valid,
                    "cron_error": j.cron_error,
                    "cron_description": j.cron_description,
                    "next_runs_utc": list(j.next_runs_utc),
                    "target": j.target_path,
                    "file_path": j.file_path,
                    "line": j.line,
                }
                for j in jobs
            ],
        }

    def _tool_find_api_usages(self, args: dict[str, Any]) -> dict[str, Any]:
        qsvc = getattr(self.engine, "query_service", None)
        target_kind = str(args.get("target_kind") or "").strip()
        target_key = str(args.get("target_key") or "").strip()
        if qsvc is None or not hasattr(qsvc, "get_reverse_impact"):
            return {"target_kind": target_kind, "target_key": target_key, "total_count": 0, "items": []}
        limit = max(1, min(int(args.get("limit") or 50), 200))
        summary = qsvc.get_reverse_impact(
            target_kind,
            target_key,
            role=str(args["role"]) if args.get("role") else None,
            limit=limit,
        )
        return {
            "target_kind": summary.target_kind,
            "target_key": summary.target_key,
            "total_count": summary.total_count,
            "counts_by_role": summary.counts_by_role,
            "next_cursor": summary.next_cursor,
            "items": [
                {
                    "file_path": r.file_path,
                    "line": r.line,
                    "col": r.col,
                    "source_entity": r.source_entity,
                    "role": r.role,
                    "certainty": r.certainty,
                }
                for r in summary.items
            ],
        }

    def get_prompt(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name == "scaffold-safe-override":
            doctype = str(args.get("doctype") or "<DocType>")
            goal = str(args.get("goal") or "extend business logic safely")
            text = (
                f"Safely customize DocType `{doctype}` to {goal}:\n"
                f"1. Read `frappe://bench/overview` to verify Frappe/ERPNext versions.\n"
                f"2. Call `get_effective_doctype(doctype='{doctype}')` to inspect real fields, custom fields, and child tables.\n"
                f"3. Call `trace_doctype_hooks(doctype='{doctype}')` to check existing `doc_events` and `override_doctype_class` chains.\n"
                "4. Prefer Custom Field / Property Setter fixtures or `doc_events` in the custom app; use `override_doctype_class` with `super()` only when necessary. Never edit `apps/frappe` or `apps/erpnext`.\n"
                "5. Finish by running `validate_frappe_file` on every modified file."
            )
            return {
                "description": f"Safe override workflow for {doctype}",
                "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
            }

        if name == "create-whitelisted-api":
            app = str(args.get("app") or "<custom_app>")
            desc = str(args.get("feature_description") or "custom API")
            text = (
                f"Create a secure `@frappe.whitelist()` endpoint in `{app}` for: {desc}.\n"
                "1. Call `search_whitelisted_apis` to confirm no duplicate endpoint exists.\n"
                "2. Add explicit permission checks (`frappe.has_permission(..., throw=True)` / `frappe.only_for(...)`) unless intentionally guest-accessible.\n"
                "3. Use `frappe.qb` or parameterized `frappe.db.sql`, and type-annotated parameters.\n"
                "4. Validate both the Python endpoint and any JS `frappe.call` / `frm.call` caller with `validate_frappe_file`."
            )
            return {
                "description": f"Whitelisted API workflow for {app}",
                "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
            }

        if name == "write-idempotent-patch":
            app = str(args.get("app") or "<custom_app>")
            purpose = str(args.get("patch_purpose") or "migrate records")
            text = (
                f"Write an idempotent Frappe patch in `{app}` to {purpose}:\n"
                "1. Inspect affected DocType schemas via `get_effective_doctype`.\n"
                "2. Register the patch under `[post_model_sync]` (or `[pre_model_sync]` if schema-dependent) in `patches.txt`.\n"
                "3. Call `frappe.reload_doc(...)` if relying on updated DocType metadata, guard against re-runs idempotently, and batch-commit large updates.\n"
                "4. Validate the patch module with `validate_frappe_file`."
            )
            return {
                "description": f"Idempotent patch workflow for {app}",
                "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
            }

        raise ValueError(f"Unknown prompt: {name}")

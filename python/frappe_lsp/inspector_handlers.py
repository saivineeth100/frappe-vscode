"""LSP handler registration for Inspector, Graph, Report Detail, Hooks Summary & MCP Status (Plan 10b.5)."""

from __future__ import annotations

import asyncio
from dataclasses import asdict
from typing import Any, Callable


def register_inspector_handlers(
    lsp_server: Any,
    *,
    get_engine: Callable[[], Any],
    get_editor_metadata: Callable[[], Any],
    editor_request: Callable[..., Any],
    get_mcp_http_server: Callable[[], Any],
) -> None:
    """Register inspector, graph, report detail, hooks summary, and MCP status handlers."""

    @lsp_server.feature("frappe/doctypeInspector")
    async def doctype_inspector_route(params: Any) -> dict[str, Any] | None:
        from frappe_vscode.codelens_service import build_doctype_inspector_payload

        payload = params if isinstance(params, dict) else {}
        doctype = str(payload.get("doctype") or "").strip()
        if not doctype:
            return None
        return await asyncio.to_thread(build_doctype_inspector_payload, get_engine(), doctype)

    @lsp_server.feature("frappe/reportDetail")
    async def report_detail_route(params: Any) -> dict[str, Any] | None:
        from frappe_engine.source_catalogs import inspect_report_source

        payload = params if isinstance(params, dict) else {}
        json_path = str(payload.get("jsonPath") or payload.get("json_path") or "").strip()
        if not json_path:
            return None
        snap = get_engine().get_snapshot()
        roots = tuple(
            dict.fromkeys(
                [r for r in (snap.discovery.bench_root, *snap.discovery.app_paths.values()) if r]
            )
        )
        detail = await asyncio.to_thread(inspect_report_source, json_path, authorized_roots=roots)
        return asdict(detail) if detail is not None else None

    @lsp_server.feature("frappe/doctypeGraph")
    async def get_doctype_graph_handler(params: Any) -> dict[str, Any] | None:
        doctype = (
            params.get("doctype")
            if isinstance(params, dict)
            else getattr(params, "doctype", None)
        )
        if not doctype:
            return None
        metadata = get_editor_metadata()
        return await asyncio.to_thread(
            editor_request,
            get_engine().get_doctype_graph,
            str(doctype),
            snapshot=metadata[0] if metadata else None,
        )

    @lsp_server.feature("frappe/get_hooks_summary")
    async def get_hooks_summary(_params: Any = None) -> dict[str, Any]:
        with get_engine().editor_view() as snapshot:
            return snapshot.hooks_summary or {
                "docEventCount": 0,
                "overrideCount": 0,
                "opaqueCount": 0,
                "opaqueHooks": [],
            }

    @lsp_server.feature("frappe/get_mcp_status")
    async def get_mcp_status(_params: Any = None) -> dict[str, Any]:
        """Return redacted MCP server status (never exposes Bearer token)."""
        snap = get_engine().get_snapshot()
        mcp_srv = get_mcp_http_server()
        if mcp_srv is None or mcp_srv.port is None:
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
        router = mcp_srv.router
        return {
            "running": True,
            "port": mcp_srv.port,
            "url": mcp_srv.url,
            "benchRoot": snap.discovery.bench_root,
            "mode": snap.discovery.mode,
            "toolCount": len(router.list_tools()),
            "resourceCount": len(router.list_resources()),
            "promptCount": len(router.list_prompts()),
        }

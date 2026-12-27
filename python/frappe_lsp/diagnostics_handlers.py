"""LSP handler registration for diagnostics & code actions (Plan 10b.5 SRP modularization)."""

from __future__ import annotations

import asyncio
from typing import Any, Callable

from lsprotocol import types as lsp


def register_diagnostics_handlers(
    lsp_server: Any,
    *,
    ready_doc: Callable[..., Any],
    editor_request: Callable[..., Any],
    code_action_provider: Any,
    diagnostics_controller: Any,
    trigger_workspace_diagnostics: Callable[[], None],
    cancel_workspace_task: Callable[[], bool],
) -> dict[str, Any]:
    """Register diagnostic action & workspace validation handlers on *lsp_server*."""

    @lsp_server.feature(lsp.TEXT_DOCUMENT_CODE_ACTION)
    async def provide_code_actions(params: lsp.CodeActionParams) -> list[lsp.CodeAction]:
        doc = await ready_doc(params.text_document.uri, require_source=True)
        if doc is None:
            return []
        return await asyncio.to_thread(
            editor_request, code_action_provider.provide_code_actions, params
        )

    @lsp_server.feature(lsp.CODE_ACTION_RESOLVE)
    async def resolve_code_action(action: lsp.CodeAction) -> lsp.CodeAction:
        return await asyncio.to_thread(
            editor_request, code_action_provider.resolve_code_action, action
        )

    @lsp_server.feature("frappe/diagnostics/planFixAll")
    async def plan_fix_all_diagnostics(params: Any) -> Any:
        def _get(key: str, default: Any = None) -> Any:
            return params.get(key, default) if isinstance(params, dict) else getattr(params, key, default)

        uri = _get("uri")
        if not isinstance(uri, str) or not uri:
            return None
        doc_version = _get("document_version")
        return await asyncio.to_thread(
            code_action_provider.plan_fix_all,
            uri=uri,
            document_version=doc_version if isinstance(doc_version, int) else None,
        )

    @lsp_server.feature("frappe/diagnostics/validateWorkspace")
    async def validate_workspace_diagnostics(_params: Any = None) -> dict[str, Any]:
        trigger_workspace_diagnostics()
        return {"ok": True, "session": diagnostics_controller.session_id}

    @lsp_server.feature("frappe/diagnostics/cancelWorkspaceValidation")
    async def cancel_workspace_diagnostics(_params: Any = None) -> dict[str, Any]:
        cancelled = diagnostics_controller.cancel_workspace_validation()
        if cancel_workspace_task():
            cancelled = True
        return {"ok": True, "cancelled": cancelled}

    return {
        "provide_code_actions": provide_code_actions,
        "resolve_code_action": resolve_code_action,
        "plan_fix_all_diagnostics": plan_fix_all_diagnostics,
        "validate_workspace_diagnostics": validate_workspace_diagnostics,
        "cancel_workspace_diagnostics": cancel_workspace_diagnostics,
    }

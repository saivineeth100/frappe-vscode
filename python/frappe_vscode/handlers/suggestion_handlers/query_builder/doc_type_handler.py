"""Completion handler for frappe.qb.DocType and single-DocType-arg Frappe APIs."""

from __future__ import annotations

from lsprotocol import types as lsptypes

from frappe_engine import CursorCallContext
from frappe_engine.registry import ArgRole
from frappe_vscode.handlers.base_function_suggestion_handler import (
    FunctionSuggestionsHandler,
)
from frappe_vscode.models.function_details import FunctionDetails
from frappe_vscode.utils import get_doc_type_suggestions


class QueryBuilderDocTypeSuggestionHandler(FunctionSuggestionsHandler):
    def handle(self, function_details: FunctionDetails, position: lsptypes.Position):
        ctx: CursorCallContext | None = getattr(function_details, "cursor_context", None)
        if ctx is None:
            return None
        reg = self.frappe_parser.engine.get_registry()
        spec = reg.py_methods.get(ctx.callee)
        role = (
            spec.role_at_cursor(ctx.arg_index, ctx.active_kwarg)
            if spec is not None
            else None
        )
        if role == ArgRole.SINGLE_DOCTYPE:
            return get_doc_type_suggestions(
                self.frappe_parser,
                ctx.prefix,
                ctx.within_string,
                single_only=True,
                position=position,
            )
        if role == ArgRole.DOCTYPE or (spec is None and ctx.arg_index == 1):
            return get_doc_type_suggestions(
                self.frappe_parser,
                ctx.prefix,
                ctx.within_string,
                position=position,
            )
        return None

"""Completion handler for frappe.qb.DocType and single-DocType-arg Frappe APIs."""

from __future__ import annotations

import ast

from lsprotocol import types as lsptypes

from frappe_engine import CursorCallContext
from frappe_vscode.handlers.base_function_suggestion_handler import (
    FunctionSuggestionsHandler,
)
from frappe_vscode.models.function_details import FunctionDetails
from frappe_vscode.utils import get_doc_type_suggestions


class QueryBuilderDocTypeSuggestionHandler(FunctionSuggestionsHandler):
    def handle(self, function_details: FunctionDetails, position: lsptypes.Position):
        _ = position
        ctx: CursorCallContext | None = getattr(function_details, "cursor_context", None)
        if ctx is not None:
            if ctx.arg_index == 1:
                return get_doc_type_suggestions(
                    self.frappe_parser, ctx.prefix, ctx.within_string
                )
            return None

        selected_index = function_details.current_argument_index
        args = function_details.args
        if selected_index == 1 and 1 in args:
            current_arg = args[1]
            within_string = isinstance(current_arg.arg_value, ast.Constant)
            return get_doc_type_suggestions(
                self.frappe_parser, current_arg.string_value or "", within_string
            )
        return None

"""Error-tolerant LSP call-site extraction backed by frappe_engine.parso_analyzer."""

from __future__ import annotations

import re
from typing import List, Tuple, Union

from lsprotocol import types as lsptypes
from lsprotocol.types import Position
from pygls.workspace.text_document import TextDocument

from frappe_engine import CursorCallContext, extract_call_at_position
from frappe_vscode.frapee_parser import FrappeParser
from frappe_vscode.handlers.base_function_suggestion_handler import (
    FunctionSuggestionsHandler,
)
from frappe_vscode.models.function_details import FunctionArgument, FunctionDetails


class FunctionCallRouter:
    def __init__(self) -> None:
        self._handlers: List[
            Tuple[Union[str, re.Pattern], FunctionSuggestionsHandler]
        ] = []

    def register_handler(
        self, pattern: Union[str, re.Pattern], handler: FunctionSuggestionsHandler
    ) -> None:
        self._handlers.append((pattern, handler))

    def get_handler(self, function_name: str):
        for pattern, handler in self._handlers:
            if isinstance(pattern, str):
                if pattern == function_name:
                    return handler
            elif isinstance(pattern, re.Pattern):
                if pattern.match(function_name):
                    return handler
        return None

    def handle(
        self, function_details: FunctionDetails | None, position: Position
    ) -> lsptypes.CompletionList | None:
        if function_details is None:
            return None
        handler = self.get_handler(function_details.name)
        if handler is None:
            return None
        try:
            return handler.handle(function_details, position)
        except Exception:  # pylint: disable=broad-except
            return None


def FrappeSuggestionHelper(
    position: Position, text_document: TextDocument, frappe_parser: FrappeParser
):
    try:
        from frappe_vscode import ROUTER

        py_ver = frappe_parser.engine.get_snapshot().discovery.python_version
        function_details = getFunctionDetails(position, text_document, py_version=py_ver)
        return ROUTER.handle(function_details, position)
    except Exception:  # pylint: disable=broad-except
        return []


def getFunctionDetails(
    position: Position,
    text_document: TextDocument,
    recover: bool = True,  # kept for signature compatibility; parso is natively error-tolerant
    *,
    py_version: tuple[int, int] = (3, 12),
) -> FunctionDetails | None:
    _ = recover
    ctx: CursorCallContext | None = extract_call_at_position(
        text_document.source,
        position.line + 1,
        position.character,
        py_version=py_version,
    )
    if ctx is None:
        return None

    args: dict[int, FunctionArgument] = {}
    if ctx.arg_index == 1:
        args[1] = FunctionArgument(ctx, ctx.prefix)
    elif ctx.doctype_arg is not None:
        args[1] = FunctionArgument(ctx, ctx.doctype_arg)
    if ctx.arg_index > 1 and ctx.active_kwarg is None:
        args[ctx.arg_index] = FunctionArgument(ctx, ctx.prefix)

    kwargs: dict[str, FunctionArgument] = {}
    if ctx.active_kwarg:
        kwargs[ctx.active_kwarg] = FunctionArgument(ctx, ctx.prefix)

    details = FunctionDetails(
        ctx.callee,
        ctx,
        ctx.arg_index,
        args,
        kwargs,
        ctx.prefix or None,
    )
    details.cursor_context = ctx  # type: ignore[attr-defined]
    return details

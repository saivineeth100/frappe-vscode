"""Error-tolerant LSP call-site extraction backed by frappe_engine.parso_analyzer."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, List, Tuple, Union

from lsprotocol import types as lsptypes
from lsprotocol.types import Position
from pygls.workspace.text_document import TextDocument

from frappe_engine import CompletionGroup, CursorCallContext, extract_call_at_position
from frappe_vscode.frappe_parser import FrappeParser
from frappe_vscode.handlers.base_function_suggestion_handler import (
    FunctionSuggestionsHandler,
)
from frappe_vscode.models.function_details import FunctionArgument, FunctionDetails

if TYPE_CHECKING:
    from frappe_engine import FrappeEngine, VersionedRegistry


class FunctionCallRouter:
    def __init__(
        self,
        *,
        engine: "FrappeEngine | None" = None,
        group_handlers: dict[CompletionGroup, FunctionSuggestionsHandler] | None = None,
    ) -> None:
        self._engine = engine
        self._group_handlers: dict[CompletionGroup, FunctionSuggestionsHandler] = dict(
            group_handlers or {}
        )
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
        if self._engine is not None and self._group_handlers:
            spec = self._engine.get_registry().py_methods.get(function_name)
            if spec is not None:
                return self._group_handlers.get(spec.completion_group)
        return None

    def handle(
        self, function_details: FunctionDetails | None, position: Position
    ) -> lsptypes.CompletionList | None:
        if function_details is None:
            return None
        ctx = getattr(function_details, "cursor_context", None)
        handler = (
            self._group_handlers.get(CompletionGroup.ORM)
            if ctx and (ctx.is_doc_method or ctx.dict_doc_slot in ("field_key", "child_field_key"))
            else self.get_handler(function_details.name)
        )
        if handler is None:
            return None
        try:
            return handler.handle(function_details, position)
        except Exception:  # pylint: disable=broad-except
            return None


def FrappeSuggestionHelper(
    position: Position, text_document: TextDocument, frappe_parser: FrappeParser, **context
):
    try:
        from frappe_vscode import ROUTER

        reg = frappe_parser.engine.get_registry()
        py_ver = frappe_parser.engine.get_snapshot().discovery.python_version
        function_details = getFunctionDetails(
            position, text_document, py_version=py_ver, registry=reg, **context
        )
        return ROUTER.handle(function_details, position)
    except Exception:  # pylint: disable=broad-except
        return []


def getFunctionDetails(
    position: Position,
    text_document: TextDocument,
    *,
    py_version: tuple[int, int] = (3, 12),
    registry: "VersionedRegistry | None" = None,
    controller_doctype=None, doc_event_doctypes=None, schema_merger=None,
) -> FunctionDetails | None:
    ctx: CursorCallContext | None = extract_call_at_position(
        text_document.source,
        position.line + 1,
        position.character,
        py_version=py_version,
        registry=registry, controller_doctype=controller_doctype,
        doc_event_doctypes=doc_event_doctypes, schema_merger=schema_merger,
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

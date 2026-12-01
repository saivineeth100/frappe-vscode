"""Completion handler for Frappe ORM / DB calls backed by parso CursorCallContext."""

from __future__ import annotations

import ast

from lsprotocol import types as lsptypes

from frappe_engine import CursorCallContext
from frappe_vscode.frapee_parser import FrappeParser
from frappe_vscode.handlers.base_function_suggestion_handler import (
    FunctionSuggestionsHandler,
)
from frappe_vscode.models.function_details import FunctionDetails
from frappe_vscode.utils import get_default_doc_fields, get_doc_type_suggestions


class GetListSuggestionHandler(FunctionSuggestionsHandler):
    def __init__(self, frappe_parser: FrappeParser) -> None:
        super().__init__(frappe_parser)

    def handle(self, function_details: FunctionDetails, position: lsptypes.Position):
        frappe_parser = self.frappe_parser
        ctx: CursorCallContext | None = getattr(function_details, "cursor_context", None)

        if ctx is not None:
            if ctx.arg_index == 1 and ctx.active_kwarg in (None, "doctype"):
                return get_doc_type_suggestions(
                    frappe_parser, ctx.prefix, ctx.within_string
                )
            if ctx.in_fields_list or ctx.active_kwarg == "fieldname" or (
                ctx.callee in ("frappe.db.get_value", "frappe.db.set_value", "frappe.get_cached_value")
                and ctx.arg_index == 3
                and ctx.active_kwarg is None
            ):
                return self._suggest_fields(
                    ctx.doctype_arg,
                    ctx.prefix,
                    ctx.within_string,
                    ctx.existing_fields,
                )
            if ctx.arg_index >= 2 and ctx.active_kwarg is None and not ctx.within_string:
                k_suggestions = [
                    k for k in KeywordArgs if k.startswith(ctx.prefix)
                ]
                return lsptypes.CompletionList(
                    True,
                    [self.get_kwarg_completion_item(k) for k in k_suggestions],
                )
            return None

        # Fallback for legacy AST callers
        selected_index = function_details.current_argument_index
        args = function_details.args
        if selected_index == 1 and 1 in args:
            current_arg = args[1]
            within_string = isinstance(current_arg.arg_value, ast.Constant)
            return get_doc_type_suggestions(
                frappe_parser, current_arg.string_value or "", within_string
            )
        return None

    def _suggest_fields(
        self,
        doc_type_name: str | None,
        search_query: str,
        within_string: bool,
        existing_fields: tuple[str, ...],
    ) -> lsptypes.CompletionList | None:
        if not doc_type_name:
            return None
        doc_type = self.frappe_parser.FrappeDocTypes.get(doc_type_name)
        if doc_type is None:
            return None

        all_field_names = list(doc_type.Fields.keys()) + get_default_doc_fields()
        existing_set = set(existing_fields)
        completion_items: list[lsptypes.CompletionItem] = []
        q = (search_query or "").lower()

        for field_name in all_field_names:
            if field_name in existing_set:
                continue
            field = doc_type.Fields.get(field_name)
            label = field.Label if field and field.Label else ""
            if q and not (
                field_name.lower().startswith(q)
                or q in field_name.lower()
                or q in label.lower()
            ):
                continue

            if field is None:
                completion_items.append(
                    lsptypes.CompletionItem(
                        field_name,
                        kind=lsptypes.CompletionItemKind.Field,
                        insert_text=field_name if within_string else f'"{field_name}"',
                        sort_text="0",
                    )
                )
            else:
                completion_items.append(
                    lsptypes.CompletionItem(
                        field.Name,
                        kind=lsptypes.CompletionItemKind.Field,
                        detail=f"{field.Type}" + (f" · {field.Label}" if field.Label else ""),
                        insert_text=field.Name if within_string else f'"{field.Name}"',
                        sort_text="0",
                    )
                )
            if len(completion_items) >= 20:
                return lsptypes.CompletionList(True, completion_items)

        return lsptypes.CompletionList(False, completion_items)

    def get_kwarg_completion_item(self, key: str) -> lsptypes.CompletionItem:
        kw_arg: dict = KeywordArgs[key]
        completion_suffix = kw_arg.get("completion_suffix", None)
        insert_text = (
            f"{key}" if completion_suffix is None else f"{key}={completion_suffix}"
        )
        is_suffix_template = kw_arg.get("is_suffix_template", False)

        return lsptypes.CompletionItem(
            key,
            detail="[frappe-vscode] keyword Arg",
            insert_text=insert_text,
            insert_text_format=(
                lsptypes.InsertTextFormat.Snippet
                if is_suffix_template
                else lsptypes.InsertTextFormat.PlainText
            ),
            sort_text="0",
        )


KeywordArgs = {
    "fields": {"completion_suffix": "[$0]", "is_suffix_template": True},
    "filters": {"completion_suffix": "[$0]", "is_suffix_template": True},
    "or_filters": {"completion_suffix": "[$0]", "is_suffix_template": True},
    "docstatus": {},
    "group_by": {},
    "order_by": {},
    "limit_start": {},
    "limit_page_length": {},
    "as_list": {},
    "as_dict": {},
    "with_childnames": {},
    "debug": {},
    "ignore_permissions": {},
    "user": {},
    "with_comment_count": {},
    "join": {},
    "distinct": {},
    "start": {},
    "page_length": {},
    "limit": {},
    "ignore_ifnull": {},
    "pluck": {},
    "parent_doctype": {},
}

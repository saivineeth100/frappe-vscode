"""Completion handler for Frappe ORM / DB calls backed by parso CursorCallContext."""

from __future__ import annotations

import ast

from lsprotocol import types as lsptypes

from frappe_engine import CursorCallContext, SchemaMerger
from frappe_vscode.frappe_parser import FrappeParser
from frappe_vscode.handlers.base_function_suggestion_handler import (
    FunctionSuggestionsHandler,
)
from frappe_vscode.models.function_details import FunctionDetails
from frappe_vscode.utils import get_default_doc_fields, get_doc_type_suggestions

_LAYOUT_FIELD_TYPES = frozenset({"Section Break", "Tab Break", "Column Break", "Fold"})

_LIST_KWARGS = (
    "fields",
    "filters",
    "or_filters",
    "docstatus",
    "group_by",
    "order_by",
    "limit_start",
    "limit_page_length",
    "as_list",
    "debug",
    "ignore_permissions",
    "user",
    "with_comment_count",
    "join",
    "distinct",
    "start",
    "page_length",
    "limit",
    "ignore_ifnull",
    "pluck",
    "parent_doctype",
)

METHOD_KWARGS: dict[str, tuple[str, ...]] = {
    "frappe.get_list": _LIST_KWARGS,
    "frappe.get_all": _LIST_KWARGS,
    "frappe.db.get_list": _LIST_KWARGS,
    "frappe.db.get_all": _LIST_KWARGS,
    "frappe.db.get_value": ("doctype", "filters", "fieldname", "as_dict", "debug", "order_by", "cache", "for_update", "pluck", "parent"),
    "frappe.get_cached_value": ("doctype", "filters", "fieldname", "as_dict"),
    "frappe.db.get_single_value": ("doctype", "fieldname", "cached"),
    "frappe.db.set_value": ("doctype", "dn", "field", "val", "update_modified", "debug"),
    "frappe.db.exists": ("dt", "dn", "cache"),
    "frappe.db.count": ("dt", "filters", "debug", "cache", "distinct"),
}


class GetListSuggestionHandler(FunctionSuggestionsHandler):
    def __init__(self, frappe_parser: FrappeParser) -> None:
        super().__init__(frappe_parser)
        self._merger = SchemaMerger(frappe_parser.engine)

    def handle(self, function_details: FunctionDetails, position: lsptypes.Position):
        frappe_parser = self.frappe_parser
        ctx: CursorCallContext | None = getattr(function_details, "cursor_context", None)

        if ctx is not None:
            if ctx.active_kwarg in ("doctype", "dt") or (
                ctx.arg_index == 1 and ctx.active_kwarg is None
            ):
                return get_doc_type_suggestions(
                    frappe_parser, ctx.prefix, ctx.within_string
                )
            if (
                ctx.in_fields_list
                or ctx.active_kwarg == "fieldname"
                or (
                    ctx.callee in ("frappe.db.get_value", "frappe.db.set_value", "frappe.get_cached_value")
                    and ctx.arg_index == 3
                    and ctx.active_kwarg is None
                )
                or (
                    ctx.callee == "frappe.db.get_single_value"
                    and ctx.arg_index == 2
                    and ctx.active_kwarg is None
                )
            ):
                return self._suggest_fields(
                    ctx.doctype_arg,
                    ctx.prefix,
                    ctx.within_string,
                    ctx.existing_fields,
                )
            if ctx.arg_index >= 2 and ctx.active_kwarg is None and not ctx.within_string:
                allowed = METHOD_KWARGS.get(ctx.callee, _LIST_KWARGS)
                k_suggestions = [
                    k for k in allowed if k in KeywordArgs and k.startswith(ctx.prefix)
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
        if self._merger.engine is not self.frappe_parser.engine:
            self._merger = SchemaMerger(self.frappe_parser.engine)
        eff = self._merger.get_effective_doctype(doc_type_name)
        if eff is None:
            return None

        schema_fields = {
            fname: fobj
            for fname, fobj in eff.fields.items()
            if fobj.fieldtype not in _LAYOUT_FIELD_TYPES
        }
        existing_set = set(existing_fields)
        completion_items: list[lsptypes.CompletionItem] = []

        if "." in (search_query or ""):
            table_field, child_q_raw = search_query.split(".", 1)
            child_eff = eff.child_tables.get(table_field.strip())
            if child_eff is not None:
                child_q = child_q_raw.lower()
                child_schema_fields = {
                    fname: fobj
                    for fname, fobj in child_eff.fields.items()
                    if fobj.fieldtype not in _LAYOUT_FIELD_TYPES
                }
                child_names = list(child_schema_fields.keys()) + get_default_doc_fields(
                    istable=True
                )
                for cname in child_names:
                    dotted_val = f"{table_field.strip()}.{cname}"
                    if dotted_val in existing_set:
                        continue
                    cf = child_schema_fields.get(cname)
                    clabel = cf.label if cf and cf.label else ""
                    if child_q and not (
                        cname.lower().startswith(child_q)
                        or child_q in cname.lower()
                        or child_q in clabel.lower()
                    ):
                        continue
                    detail = (
                        f"{child_eff.name}.{cname}"
                        if cf is None
                        else f"{cf.fieldtype}"
                        + (f" · {cf.label}" if cf.label else "")
                        + (f" [Custom · {cf.source_app}]" if cf.is_custom and cf.source_app else "")
                    )
                    completion_items.append(
                        lsptypes.CompletionItem(
                            dotted_val,
                            kind=lsptypes.CompletionItemKind.Field,
                            detail=detail,
                            insert_text=dotted_val if within_string else f'"{dotted_val}"',
                            sort_text="0",
                        )
                    )
                    if len(completion_items) >= 20:
                        return lsptypes.CompletionList(True, completion_items)
                return lsptypes.CompletionList(False, completion_items)

        all_field_names = list(schema_fields.keys()) + get_default_doc_fields(
            istable=eff.istable
        )
        q = (search_query or "").lower()

        for field_name in all_field_names:
            if field_name in existing_set:
                continue
            field = schema_fields.get(field_name)
            label = field.label if field and field.label else ""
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
                detail = f"{field.fieldtype}" + (f" · {field.label}" if field.label else "")
                if field.is_custom and field.source_app:
                    detail += f" [Custom · {field.source_app}]"
                elif field.source != "base":
                    detail += f" ({field.source})"
                completion_items.append(
                    lsptypes.CompletionItem(
                        field.fieldname,
                        kind=lsptypes.CompletionItemKind.Field,
                        detail=detail,
                        insert_text=field.fieldname if within_string else f'"{field.fieldname}"',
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
    "doctype": {},
    "dt": {},
    "dn": {},
    "field": {},
    "val": {},
    "fieldname": {},
    "cached": {},
    "cache": {},
    "for_update": {},
    "update_modified": {},
    "parent": {},
}

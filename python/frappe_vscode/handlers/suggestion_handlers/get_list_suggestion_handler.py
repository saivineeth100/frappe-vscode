"""Completion handler for Frappe ORM / DB calls backed by parso CursorCallContext."""

from __future__ import annotations

import re

from frappe_engine.signature_help import parse_method_signature
from lsprotocol import types as lsptypes

from frappe_engine import CursorCallContext, SchemaMerger
from frappe_engine.registry import (
    ArgRole,
    FILTER_OPERATORS,
    LAYOUT_FIELD_TYPES as _LAYOUT_FIELD_TYPES,
    PERMISSION_TYPES,
    QUEUE_NAMES,
)
from frappe_vscode.frappe_parser import FrappeParser
from frappe_vscode.handlers.base_function_suggestion_handler import (
    FunctionSuggestionsHandler,
)
from frappe_vscode.models.function_details import FunctionDetails
from frappe_vscode.utils import get_default_doc_fields, get_doc_type_suggestions


class GetListSuggestionHandler(FunctionSuggestionsHandler):
    def __init__(self, frappe_parser: FrappeParser) -> None:
        super().__init__(frappe_parser)
        self._merger = SchemaMerger(frappe_parser.engine)

    def handle(self, function_details: FunctionDetails, position: lsptypes.Position):
        frappe_parser = self.frappe_parser
        ctx: CursorCallContext | None = getattr(function_details, "cursor_context", None)
        if ctx is None:
            return None

        reg = frappe_parser.engine.get_registry()
        if self._merger.engine is not frappe_parser.engine:
            self._merger = SchemaMerger(frappe_parser.engine)
        spec = reg.doc_methods.get(ctx.doc_method_name) if ctx.is_doc_method else reg.py_methods.get(ctx.callee)
        role = (
            spec.role_at_cursor(
                ctx.arg_index,
                ctx.active_kwarg,
                in_fields_list=ctx.in_fields_list,
            )
            if spec is not None
            else None
        )
        kw_items: list[lsptypes.CompletionItem] = []
        if (
            (ctx.arg_index >= 2 or ctx.is_doc_method or bool(ctx.prefix))
            and ctx.active_kwarg is None
            and not ctx.within_string
            and ctx.container_kind is None
            and spec is not None
        ):
            kw_meta = reg.kwarg_completion_meta
            frappe_ver = frappe_parser.engine.get_frappe_major_version()
            dep_map = {
                k: d
                for k, d in spec.deprecated_kwargs_map().items()
                if d.applies_to_version(frappe_ver)
            }
            parsed = parse_method_signature(spec.signature)
            excluded = set(ctx.passed_kwargs)
            labels = {}
            for i, param in enumerate(parsed.params if parsed else ()):
                labels[param.name] = param.label
                if param.positional_only or (i < ctx.positional_count and not param.keyword_only):
                    excluded.add(param.name)
            kw_items = [
                self.get_kwarg_completion_item(k, kw_meta=kw_meta, deprecation=dep_map.get(k),
                                              detail=labels.get(k))
                for k in spec.kwargs if k not in excluded and k.startswith(ctx.prefix)
            ]

        def _with_kwargs(result: lsptypes.CompletionList | None) -> lsptypes.CompletionList | None:
            if not kw_items:
                return result
            if result is None:
                return lsptypes.CompletionList(True, kw_items)
            return lsptypes.CompletionList(result.is_incomplete, [*result.items, *kw_items])

        def _make_edit(new_text: str, prefix_len: int) -> lsptypes.TextEdit | None:
            if not ctx.within_string or position is None:
                return None
            return lsptypes.TextEdit(
                range=lsptypes.Range(
                    start=lsptypes.Position(
                        line=position.line,
                        character=max(0, position.character - prefix_len),
                    ),
                    end=position,
                ),
                new_text=new_text,
            )

        def choices(values, prefix=None, *, sort="0"):
            raw_prefix = ctx.prefix if prefix is None else prefix
            q = raw_prefix.lower()
            items_out = []
            for value in values:
                if not value.lower().startswith(q):
                    continue
                insert_text = value if ctx.within_string else f'"{value}"'
                items_out.append(
                    lsptypes.CompletionItem(
                        value,
                        sort_text=sort,
                        insert_text=insert_text,
                        text_edit=_make_edit(insert_text, len(raw_prefix)),
                    )
                )
            return lsptypes.CompletionList(False, items_out)

        if ctx.is_dict_doc and ctx.dict_doc_slot:
            if ctx.dict_doc_slot == "doctype_value":
                return get_doc_type_suggestions(
                    frappe_parser, ctx.prefix, ctx.within_string, position=position
                )
            if ctx.dict_doc_slot == "child_field_key":
                return _with_kwargs(
                    self._suggest_fields(
                        ctx.child_doctype_arg,
                        ctx.prefix,
                        ctx.within_string,
                        ctx.existing_fields,
                        include_runtime=True,
                        position=position,
                    )
                )
            if ctx.dict_doc_slot == "field_key":
                res_dict = self._suggest_fields(
                    ctx.doctype_arg,
                    ctx.prefix,
                    ctx.within_string,
                    ctx.existing_fields,
                    include_runtime=True,
                    position=position,
                )
                if "doctype" not in ctx.existing_fields and (
                    not ctx.prefix or "doctype".startswith(ctx.prefix.lower())
                ):
                    dt_ins = "doctype" if ctx.within_string else '"doctype"'
                    dt_key_item = lsptypes.CompletionItem(
                        "doctype",
                        kind=lsptypes.CompletionItemKind.Field,
                        detail="DocType name key",
                        insert_text=dt_ins,
                        text_edit=_make_edit(dt_ins, len(ctx.prefix)),
                        sort_text="0",
                    )
                    if res_dict is None:
                        return lsptypes.CompletionList(False, [dt_key_item])
                    res_dict.items.insert(0, dt_key_item)
                return _with_kwargs(res_dict)

        include_rt = bool(ctx.is_dict_doc or ctx.is_doc_method)

        if role == ArgRole.FILTERS:
            target = ctx.child_doctype_arg if ctx.is_doc_method else ctx.doctype_arg
            if not target or ctx.in_filter_value:
                return _with_kwargs(None)
            if ctx.container_kind == "dict_key":
                return self._suggest_fields(
                    target,
                    ctx.prefix,
                    ctx.within_string,
                    ctx.existing_fields,
                    include_runtime=include_rt,
                    position=position,
                )
            if ctx.container_kind == "dict_value":
                return choices(FILTER_OPERATORS) if ctx.list_item_index == 0 else None
            if ctx.container_kind in ("list", "nested_list") and not ctx.is_doc_method:
                eff = self._merger.get_effective_doctype(target, include_behavior=False)
                if not eff:
                    return None
                index = ctx.list_item_index
                if index == 0:
                    result = self._suggest_fields(
                        target, ctx.prefix, ctx.within_string, (), position=position
                    )
                    items = list(result.items) if result else []
                    seen_labels = {it.label for it in items}
                    child_names = sorted({c.name for c in eff.child_tables.values()})
                    for ch_item in choices(child_names, sort="1").items:
                        if ch_item.label not in seen_labels:
                            seen_labels.add(ch_item.label)
                            items.append(ch_item)
                    dt_res = get_doc_type_suggestions(
                        frappe_parser, ctx.prefix, ctx.within_string, position=position
                    )
                    for dt_item in dt_res.items:
                        if dt_item.label not in seen_labels:
                            seen_labels.add(dt_item.label)
                            dt_item.sort_text = "2"
                            items.append(dt_item)
                    return lsptypes.CompletionList(
                        is_incomplete=bool(
                            (result and result.is_incomplete) or dt_res.is_incomplete
                        ),
                        items=items,
                    )
                first = ctx.list_first_string
                explicit = first and first not in eff.fields and frappe_parser.engine.get_doctype(first)
                if explicit and index == 1:
                    return self._suggest_fields(
                        first, ctx.prefix, ctx.within_string, (), position=position
                    )
                if not explicit and index == 1 and ctx.container_length == 2:
                    return None
                if index == (2 if explicit else 1):
                    return choices(FILTER_OPERATORS)
            return _with_kwargs(None)
        if role == ArgRole.ORDER:
            clause = ctx.prefix.rsplit(",", 1)[-1].lstrip()
            arg = next(a for a in spec.args if a.matches_cursor(ctx.arg_index, ctx.active_kwarg))
            direction = re.fullmatch(r"[\w.]+\s+(\w*)", clause)
            if direction:
                return choices(("asc", "desc"), direction[1]) if "order_by" in arg.kwargs else None
            return _with_kwargs(
                self._suggest_fields(
                    ctx.doctype_arg, clause, ctx.within_string, (), position=position
                )
            )
        if role in (ArgRole.CHILD_ROW_DICT, ArgRole.FIELD_VALUE_MAP):
            if ctx.container_kind == "dict_value" or ctx.in_filter_value:
                return None
            if role == ArgRole.CHILD_ROW_DICT and ctx.container_kind != "dict_key":
                return _with_kwargs(None)
            target = ctx.child_doctype_arg if role == ArgRole.CHILD_ROW_DICT else ctx.doctype_arg
            return _with_kwargs(
                self._suggest_fields(
                    target,
                    ctx.prefix,
                    ctx.within_string,
                    ctx.existing_fields,
                    include_runtime=include_rt,
                    position=position,
                )
            )
        if role == ArgRole.DOC_METHOD and ctx.doctype_arg:
            eff = self._merger.get_effective_doctype(ctx.doctype_arg)
            names = set(reg.lifecycle_method_names)
            if eff:
                names.update(m["name"] for m in eff.controller_methods + eff.override_methods if m.get("name"))
            return _with_kwargs(choices(sorted(names)))
        if role == ArgRole.SINGLE_DOCTYPE:
            return get_doc_type_suggestions(
                frappe_parser,
                ctx.prefix,
                ctx.within_string,
                single_only=True,
                position=position,
            )
        if role == ArgRole.DOCTYPE:
            return get_doc_type_suggestions(
                frappe_parser, ctx.prefix, ctx.within_string, position=position
            )
        if role in (ArgRole.FIELD, ArgRole.FIELDS):
            return _with_kwargs(
                self._suggest_fields(
                    ctx.child_doctype_arg if ctx.doc_method_name == "precision" and ctx.table_field_arg else ctx.doctype_arg,
                    ctx.prefix,
                    ctx.within_string,
                    ctx.existing_fields,
                    include_runtime=include_rt,
                    position=position,
                )
            )
        if role == ArgRole.TABLE_FIELD:
            return _with_kwargs(
                self._suggest_fields(
                    ctx.doctype_arg,
                    ctx.prefix,
                    ctx.within_string,
                    ctx.existing_fields,
                    table_only=True,
                    position=position,
                )
            )
        if role == ArgRole.PERMISSION_TYPE:
            q = (ctx.prefix or "").lower()
            items = [
                lsptypes.CompletionItem(
                    str(pt),
                    kind=lsptypes.CompletionItemKind.EnumMember,
                    detail="Frappe permission type",
                    insert_text=str(pt) if ctx.within_string else f'"{pt}"',
                    sort_text="0",
                )
                for pt in PERMISSION_TYPES
                if not q or str(pt).startswith(q)
            ]
            return _with_kwargs(lsptypes.CompletionList(False, items))
        if role == ArgRole.QUEUE:
            q = (ctx.prefix or "").lower()
            items = [
                lsptypes.CompletionItem(
                    str(qn),
                    kind=lsptypes.CompletionItemKind.EnumMember,
                    detail="Frappe background job queue",
                    insert_text=str(qn) if ctx.within_string else f'"{qn}"',
                    sort_text="0",
                )
                for qn in QUEUE_NAMES
                if not q or str(qn).startswith(q)
            ]
            return _with_kwargs(lsptypes.CompletionList(False, items))
        if kw_items:
            return lsptypes.CompletionList(True, kw_items)
        return None

    def _suggest_fields(
        self,
        doc_type_name: str | None,
        search_query: str,
        within_string: bool,
        existing_fields: tuple[str, ...],
        *,
        table_only: bool = False,
        include_runtime: bool = False,
        position: lsptypes.Position | None = None,
    ) -> lsptypes.CompletionList | None:
        if not doc_type_name:
            return None
        if self._merger.engine is not self.frappe_parser.engine:
            self._merger = SchemaMerger(self.frappe_parser.engine)
        eff = self._merger.get_effective_doctype(doc_type_name)
        if eff is None:
            return None

        field_cap = 30
        replace_range: lsptypes.Range | None = None
        if within_string and position is not None:
            prefix_len = len(search_query or "")
            replace_range = lsptypes.Range(
                start=lsptypes.Position(
                    line=position.line,
                    character=max(0, position.character - prefix_len),
                ),
                end=position,
            )

        schema_fields = {
            fname: fobj
            for fname, fobj in eff.fields.items()
            if fobj.fieldtype not in _LAYOUT_FIELD_TYPES
            and (not table_only or fobj.fieldtype in ("Table", "Table MultiSelect"))
        }
        runtime_fields = (
            getattr(eff, "runtime_fields", {}) or {}
            if include_runtime and not table_only
            else {}
        )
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
                child_runtime_fields = (
                    getattr(child_eff, "runtime_fields", {}) or {} if include_runtime else {}
                )
                child_names = (
                    list(child_schema_fields.keys())
                    + [n for n in child_runtime_fields if n not in child_schema_fields]
                    + get_default_doc_fields(istable=True)
                )
                for cname in child_names:
                    dotted_val = f"{table_field.strip()}.{cname}"
                    if dotted_val in existing_set:
                        continue
                    cf = child_schema_fields.get(cname)
                    crf = child_runtime_fields.get(cname)
                    clabel = cf.label if cf and cf.label else ""
                    if child_q and not (
                        cname.lower().startswith(child_q)
                        or child_q in cname.lower()
                        or child_q in clabel.lower()
                    ):
                        continue
                    if cf is not None:
                        detail = (
                            f"{cf.fieldtype}"
                            + (f" · {cf.label}" if cf.label else "")
                            + (f" [Custom · {cf.source_app}]" if cf.is_custom and cf.source_app else "")
                        )
                    elif crf is not None:
                        detail = f"Runtime field ({crf.source}) · {child_eff.name}"
                    else:
                        detail = f"{child_eff.name}.{cname}"
                    insert_text = dotted_val if within_string else f'"{dotted_val}"'
                    completion_items.append(
                        lsptypes.CompletionItem(
                            dotted_val,
                            kind=lsptypes.CompletionItemKind.Field,
                            detail=detail,
                            insert_text=insert_text,
                            text_edit=(
                                lsptypes.TextEdit(range=replace_range, new_text=insert_text)
                                if replace_range is not None
                                else None
                            ),
                            sort_text="0",
                        )
                    )
                    if len(completion_items) >= field_cap:
                        return lsptypes.CompletionList(True, completion_items)
                return lsptypes.CompletionList(False, completion_items)

        all_field_names = (
            list(schema_fields.keys())
            + [n for n in runtime_fields if n not in schema_fields]
            + ([] if table_only else get_default_doc_fields(istable=eff.istable))
        )
        q = (search_query or "").lower()

        for field_name in all_field_names:
            if field_name in existing_set:
                continue
            field = schema_fields.get(field_name)
            rfield = runtime_fields.get(field_name)
            label = field.label if field and field.label else ""
            if q and not (
                field_name.lower().startswith(q)
                or q in field_name.lower()
                or q in label.lower()
            ):
                continue

            insert_text = field_name if within_string else f'"{field_name}"'
            text_edit = (
                lsptypes.TextEdit(range=replace_range, new_text=insert_text)
                if replace_range is not None
                else None
            )
            if field is None and rfield is not None:
                completion_items.append(
                    lsptypes.CompletionItem(
                        field_name,
                        kind=lsptypes.CompletionItemKind.Field,
                        detail=f"Runtime field ({rfield.source}) · {eff.name}",
                        insert_text=insert_text,
                        text_edit=text_edit,
                        sort_text="0",
                    )
                )
            elif field is None:
                completion_items.append(
                    lsptypes.CompletionItem(
                        field_name,
                        kind=lsptypes.CompletionItemKind.Field,
                        insert_text=insert_text,
                        text_edit=text_edit,
                        sort_text="1",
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
                        insert_text=insert_text,
                        text_edit=text_edit,
                        sort_text="0",
                    )
                )
            if len(completion_items) >= field_cap:
                return lsptypes.CompletionList(True, completion_items)

        return lsptypes.CompletionList(False, completion_items)

    def get_kwarg_completion_item(
        self,
        key: str,
        *,
        kw_meta=None,
        deprecation=None,
        detail=None,
    ) -> lsptypes.CompletionItem:
        meta_map = kw_meta if kw_meta is not None else self.frappe_parser.engine.get_registry().kwarg_completion_meta
        kw_arg: dict = meta_map.get(key, {})
        completion_suffix = kw_arg.get("completion_suffix", None)
        insert_text = (
            f"{key}=" if completion_suffix is None else f"{key}={completion_suffix}"
        )
        is_suffix_template = kw_arg.get("is_suffix_template", False)
        detail = detail or f"{key}="
        tags = None
        documentation = None
        if deprecation is not None:
            detail += f" (deprecated since v{deprecation.since})"
            tags = [lsptypes.CompletionItemTag.Deprecated]
            documentation = deprecation.format_message(f"Keyword argument `{key}`")

        return lsptypes.CompletionItem(
            key,
            detail=detail,
            documentation=documentation,
            tags=tags,
            insert_text=insert_text,
            insert_text_format=(
                lsptypes.InsertTextFormat.Snippet
                if is_suffix_template
                else lsptypes.InsertTextFormat.PlainText
            ),
            sort_text="1" if deprecation is not None else "0",
        )

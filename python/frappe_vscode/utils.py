import copy
from frappe_vscode.frappe_parser import FrappeParser


from lsprotocol import types as lsptypes
from lsprotocol.types import CompletionItem, CompletionItemLabelDetails, Position





def get_doc_type_suggestions(
    frappe_parser: FrappeParser,
    query_string,
    within_string,
    *,
    single_only: bool = False,
    position: Position | None = None,
):
    cap = 20 if single_only else 10
    matched_doctypes = frappe_parser.engine.search_doctypes(
        query_string, max_count=cap + 1, single_only=single_only,
    )
    is_incomplete = len(matched_doctypes) > cap
    trimmed = matched_doctypes[:cap]

    replace_range: lsptypes.Range | None = None
    if within_string and position is not None:
        prefix_len = len(query_string or "")
        replace_range = lsptypes.Range(
            start=Position(line=position.line, character=max(0, position.character - prefix_len)),
            end=position,
        )

    CompletionItems = [
        item
        for i in trimmed
        if (
            item := GetDocTypeCompletion(
                i,
                frappe_parser,
                within_string,
                replace_range=replace_range,
                query=query_string or "",
            )
        )
        is not None
    ]
    completion_list = lsptypes.CompletionList(is_incomplete, CompletionItems)
    return completion_list


def build_doctype_completion_item(
    name: str,
    doc_type: object | None,
    *,
    within_string: bool = True,
    replace_range: lsptypes.Range | None = None,
    query: str = "",
) -> CompletionItem:
    """Build a rich VS Code CompletionItem shared by all DocType completion paths."""
    from frappe_engine.bench_graph import normalize_completion_query

    insert_text = name if within_string else f'"{name}"'
    text_edit = (
        lsptypes.TextEdit(range=replace_range, new_text=insert_text)
        if replace_range is not None
        else None
    )
    q = normalize_completion_query(query)
    sort_text = "0" if (not q or normalize_completion_query(name).startswith(q)) else "1"

    if doc_type is None:
        return CompletionItem(
            label=name,
            kind=lsptypes.CompletionItemKind.Class,
            detail="DocType",
            insert_text=insert_text,
            text_edit=text_edit,
            sort_text=sort_text,
        )

    is_single = bool(getattr(doc_type, "issingle", False))
    is_table = bool(getattr(doc_type, "istable", False))
    is_submittable = bool(getattr(doc_type, "is_submittable", False))
    is_virtual = bool(getattr(doc_type, "is_virtual", False))
    app_name = getattr(doc_type, "app_name", "") or ""
    module = getattr(doc_type, "module", "") or ""
    description = getattr(doc_type, "description", None)

    if is_single:
        kind = lsptypes.CompletionItemKind.Struct
        badge = "Single DocType"
        inline_tag = " · Single"
    elif is_table:
        kind = lsptypes.CompletionItemKind.Interface
        badge = "Child Table"
        inline_tag = " · Child Table"
    else:
        kind = lsptypes.CompletionItemKind.Class
        badge = "DocType"
        inline_tag = " · Virtual" if is_virtual else None

    label_desc_parts = [p for p in (app_name, module) if p]
    label_description = " · ".join(label_desc_parts) if label_desc_parts else None
    detail_parts = [badge]
    if app_name and module:
        detail_parts.append(f"{app_name} / {module}")
    elif app_name or module:
        detail_parts.append(app_name or module)

    md_lines = [f"**{badge}:** `{name}`"]
    if app_name:
        md_lines.append(f"**App:** `{app_name}`")
    if module:
        md_lines.append(f"**Module:** {module}")
    flags = [
        label
        for label, enabled in (
            ("Single", is_single),
            ("Child Table", is_table),
            ("Submittable", is_submittable),
            ("Virtual", is_virtual),
        )
        if enabled
    ]
    if flags:
        md_lines.append(f"**Flags:** {', '.join(flags)}")
    if description:
        md_lines.append("")
        md_lines.append(str(description))

    return CompletionItem(
        label=name,
        kind=kind,
        detail=" · ".join(detail_parts),
        label_details=CompletionItemLabelDetails(
            detail=inline_tag,
            description=label_description,
        ),
        insert_text=insert_text,
        text_edit=text_edit,
        sort_text=sort_text,
        documentation=lsptypes.MarkupContent(
            kind=lsptypes.MarkupKind.Markdown,
            value="  \n".join(md_lines),
        ),
    )


def build_report_completion_item(
    name: str,
    report_info: object | None,
    *,
    within_string: bool = True,
    query: str = "",
) -> CompletionItem:
    """Build a rich VS Code CompletionItem for Frappe Report suggestions."""
    from frappe_engine.bench_graph import normalize_completion_query

    insert_text = name if within_string else f'"{name}"'
    q = normalize_completion_query(query)
    sort_text = "0" if (not q or normalize_completion_query(name).startswith(q)) else "1"
    report_type = getattr(report_info, "report_type", "") or ""
    ref_doctype = getattr(report_info, "ref_doctype", "") or ""
    app_name = getattr(report_info, "app_name", "") or ""
    module = getattr(report_info, "module", "") or ""

    inline_tag = f" · {report_type}" if report_type else None
    desc_parts = [p for p in (app_name, ref_doctype or module) if p]
    md_lines = [f"**Report:** `{name}`"]
    if report_type:
        md_lines.append(f"**Type:** {report_type}")
    if ref_doctype:
        md_lines.append(f"**Ref DocType:** `{ref_doctype}`")
    if app_name:
        md_lines.append(f"**App:** `{app_name}`")
    if module:
        md_lines.append(f"**Module:** {module}")

    return CompletionItem(
        label=name,
        kind=lsptypes.CompletionItemKind.Reference,
        detail=" · ".join(p for p in (report_type or "Report", f"{app_name} / {module}" if app_name and module else (app_name or module)) if p),
        label_details=CompletionItemLabelDetails(
            detail=inline_tag,
            description=" · ".join(desc_parts) if desc_parts else None,
        ),
        documentation=lsptypes.MarkupContent(
            kind=lsptypes.MarkupKind.Markdown,
            value="  \n".join(md_lines),
        ),
        insert_text=insert_text,
        sort_text=sort_text,
    )


def GetDocTypeCompletion(
    name: str,
    frappe_parser: FrappeParser,
    within_string: bool = False,
    *,
    replace_range: lsptypes.Range | None = None,
    query: str = "",
) -> CompletionItem | None:
    doc_type = frappe_parser.engine.get_doctype(name)
    if doc_type is None:
        return None
    return build_doctype_completion_item(
        name,
        doc_type,
        within_string=within_string,
        replace_range=replace_range,
        query=query,
    )


from frappe_engine.registry import (
    BASE_DOC_FIELDS as _REG_BASE_DOC_FIELDS,
    CHILD_DOC_FIELDS as _REG_CHILD_DOC_FIELDS,
)


def get_default_doc_fields(istable: bool = False) -> list[str]:
    fields = list(BASE_DOC_FIELDS)
    if istable:
        fields.extend(CHILD_DOC_FIELDS)
    return fields


BASE_DOC_FIELDS = list(_REG_BASE_DOC_FIELDS)
CHILD_DOC_FIELDS = list(sorted(_REG_CHILD_DOC_FIELDS))

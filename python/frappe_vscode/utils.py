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
                i, frappe_parser, within_string, replace_range=replace_range
            )
        )
        is not None
    ]
    completion_list = lsptypes.CompletionList(is_incomplete, CompletionItems)
    return completion_list


def GetDocTypeCompletion(
    name: str,
    frappe_parser: FrappeParser,
    within_string: bool = False,
    *,
    replace_range: lsptypes.Range | None = None,
) -> CompletionItem | None:
    doc_type = frappe_parser.engine.get_doctype(name)
    if doc_type is None:
        return None
    markdown_values = [
        f"**App - {doc_type.app_name}**  ",
        f"**Module -  {doc_type.module}**  ",
    ]
    if doc_type.description is not None:
        markdown_values.append(f"Description - {doc_type.description}")

    mark_down = "  \n".join(markdown_values)
    insert_text = name if within_string else f'"{name}"'
    item = CompletionItem(
        name,
        kind=lsptypes.CompletionItemKind.Text,
        insert_text=insert_text,
        text_edit=(
            lsptypes.TextEdit(range=replace_range, new_text=insert_text)
            if replace_range is not None
            else None
        ),
        label_details=lsptypes.CompletionItemLabelDetails(
            f" Module - {doc_type.module}"
        ),
        sort_text="0",
        documentation=lsptypes.MarkupContent(
            kind=lsptypes.MarkupKind.Markdown,
            value=mark_down,
        ),
        # detail="detail",
    )
    return item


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

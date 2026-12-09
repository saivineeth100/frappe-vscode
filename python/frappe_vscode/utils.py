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
):
    if single_only:
        snap = frappe_parser.engine.get_snapshot()
        q = (query_string or "").lower().strip()
        matched_doctypes = [
            name
            for name, schema in snap.doctypes.items()
            if schema.issingle and (not q or q in name.lower())
        ][:20]
    else:
        matched_doctypes = frappe_parser.searchDocTypes(query_string)

    CompletionItems = [
        item
        for i in matched_doctypes
        if (item := GetDocTypeCompletion(i, frappe_parser, within_string)) is not None
    ]
    is_complete = len(matched_doctypes) < (20 if single_only else 10)
    completion_list = lsptypes.CompletionList(not is_complete, CompletionItems)
    return completion_list


def GetDocTypeCompletion(
    name: str, frappe_parser: FrappeParser, within_string: bool = False
) -> CompletionItem | None:
    doc_type = frappe_parser.FrappeDocTypes.get(name)
    if doc_type is None:
        return None
    markdown_values = [
        f"**App - {doc_type.AppName}**  ",
        f"**Module -  {doc_type.ModuleName}**  ",
    ]
    if doc_type.description is not None:
        markdown_values.append(f"Description - {doc_type.description}")

    mark_down = "  \n".join(markdown_values)
    item = CompletionItem(
        name,
        kind=lsptypes.CompletionItemKind.Text,
        insert_text=name if within_string else f'"{name}"',
        label_details=lsptypes.CompletionItemLabelDetails(
            f" Module - {doc_type.ModuleName}"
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

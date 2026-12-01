# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License.
import re

from frappe_engine import DepInspector
from frappe_vscode.doc_manager import DocManager
from frappe_vscode.doc_type_helpers import FunctionCallRouter
from frappe_vscode.frapee_parser import FrappeParser
from frappe_vscode.handlers.suggestion_handlers.get_list_suggestion_handler import (
    GetListSuggestionHandler,
)
from frappe_vscode.handlers.suggestion_handlers.query_builder.doc_type_handler import (
    QueryBuilderDocTypeSuggestionHandler,
)

FRAPPE_PARSER = FrappeParser()
DEP_INSPECTOR = DepInspector(FRAPPE_PARSER.engine)
ROUTER = FunctionCallRouter()
DOC_MANAGER = DocManager()

ROUTER.register_handler(
    re.compile(
        r"frappe(?:\.db)?\.(get_list|get_all|get_value|get_single_value|set_value|exists|count)"
        r"|frappe\.get_cached_value"
    ),
    GetListSuggestionHandler(FRAPPE_PARSER),
)
ROUTER.register_handler(
    re.compile(
        r"frappe\.(qb\.DocType|get_doc|new_doc|get_cached_doc|get_last_doc|delete_doc|rename_doc)"
    ),
    QueryBuilderDocTypeSuggestionHandler(FRAPPE_PARSER),
)

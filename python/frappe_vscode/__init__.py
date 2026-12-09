# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License.
from frappe_engine import DepInspector
from frappe_engine.registry import DOCTYPE_COMPLETION_CALLS, ORM_COMPLETION_CALLS
from frappe_vscode.doc_type_helpers import FunctionCallRouter
from frappe_vscode.frappe_parser import FrappeParser
from frappe_vscode.handlers.suggestion_handlers.get_list_suggestion_handler import (
    GetListSuggestionHandler,
)
from frappe_vscode.handlers.suggestion_handlers.query_builder.doc_type_handler import (
    QueryBuilderDocTypeSuggestionHandler,
)

FRAPPE_PARSER = FrappeParser()
DEP_INSPECTOR = DepInspector(FRAPPE_PARSER.engine)
ROUTER = FunctionCallRouter()

_orm_handler = GetListSuggestionHandler(FRAPPE_PARSER)
for _callee in sorted(ORM_COMPLETION_CALLS):
    ROUTER.register_handler(_callee, _orm_handler)

_doctype_handler = QueryBuilderDocTypeSuggestionHandler(FRAPPE_PARSER)
for _callee in sorted(DOCTYPE_COMPLETION_CALLS):
    ROUTER.register_handler(_callee, _doctype_handler)

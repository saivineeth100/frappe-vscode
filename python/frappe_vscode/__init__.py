# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License.
from frappe_engine import CompletionGroup, DepInspector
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
ROUTER = FunctionCallRouter(
    engine=FRAPPE_PARSER.engine,
    group_handlers={
        CompletionGroup.ORM: GetListSuggestionHandler(FRAPPE_PARSER),
        CompletionGroup.DOCTYPE: QueryBuilderDocTypeSuggestionHandler(FRAPPE_PARSER),
    },
)

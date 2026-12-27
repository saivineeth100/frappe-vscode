"""LSP diagnostic controller, coordinate mapping, and native CodeAction adapters (C11 / C17)."""

from .code_actions import LspCodeActionProvider
from .diagnostic_mapping import (
    classify_language,
    classify_source_role,
    finding_to_lsp_diagnostic,
    workspace_edit_plan_to_lsp,
)
from .diagnostics import LspDiagnosticsController

__all__ = [
    "LspCodeActionProvider",
    "LspDiagnosticsController",
    "classify_language",
    "classify_source_role",
    "finding_to_lsp_diagnostic",
    "workspace_edit_plan_to_lsp",
]

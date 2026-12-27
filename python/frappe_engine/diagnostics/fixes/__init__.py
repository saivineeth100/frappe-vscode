"""Quick-Action Planners (55 ``frappe.fix.*`` actions) and Manual Fix All (component C10)."""

from .edits import (
    HOST_APPLY_ACTION_COMMAND,
    ActionKind,
    ActionPlan,
    ActionRisk,
    CommandDescriptor,
    CreateFileOp,
    Utf16Position,
    Utf16Range,
    VersionedTextEdit,
    WorkspaceEditPlan,
    compose_non_overlapping_edits,
    make_single_file_edit_plan,
    span_to_utf16_range,
)
from .planner import FixPlanner
from .registry import (
    FIX_ALL_CERTIFIED_IDS,
    CertifiedFixAllActionId,
    DuplicateActionError,
    FixContext,
    FixProviderSpec,
    FixRegistry,
)

__all__ = [
    "FIX_ALL_CERTIFIED_IDS",
    "HOST_APPLY_ACTION_COMMAND",
    "ActionKind",
    "ActionPlan",
    "ActionRisk",
    "CertifiedFixAllActionId",
    "CommandDescriptor",
    "CreateFileOp",
    "DuplicateActionError",
    "FixContext",
    "FixPlanner",
    "FixProviderSpec",
    "FixRegistry",
    "Utf16Position",
    "Utf16Range",
    "VersionedTextEdit",
    "WorkspaceEditPlan",
    "compose_non_overlapping_edits",
    "make_single_file_edit_plan",
    "span_to_utf16_range",
]

"""DocType, Schema & Hook quick-action providers (9 actions, C10)."""

from __future__ import annotations

import re

from ...spans import SourceSpan
from .edits import ActionPlan, ActionRisk, make_single_file_edit_plan
from .registry import FixContext, FixProviderSpec


def _replace_literal_in_span(
    ctx: FixContext,
    *,
    action_id: str,
    title: str,
    old_val: str | None,
    new_val: str | None,
    risk: ActionRisk = ActionRisk.REVIEWED_EDIT,
    needs_confirmation: bool = True,
    fix_all_eligible: bool = False,
) -> ActionPlan | None:
    if not old_val or not new_val or old_val == new_val:
        return None
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    idx = snippet.find(old_val)
    if idx == -1:
        return None
    target_span = SourceSpan(span.start + idx, span.start + idx + len(old_val))
    return make_single_file_edit_plan(
        action_id=action_id,
        title=title,
        risk=risk,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=target_span,
        new_text=new_val,
        needs_confirmation=needs_confirmation,
        fix_all_eligible=fix_all_eligible,
    )


def _plan_replace_doctype(ctx: FixContext) -> ActionPlan | None:
    """frappe.fix.replace-doctype (FR-DT-001, F049): requires explicit verified candidate."""
    old = ctx.evidence_fields.get("doctype")
    return _replace_literal_in_span(
        ctx,
        action_id="frappe.fix.replace-doctype",
        title=f"Replace DocType '{old}' with '{ctx.candidate_choice}'",
        old_val=old,
        new_val=ctx.candidate_choice,
    )


def _plan_replace_field(ctx: FixContext) -> ActionPlan | None:
    """frappe.fix.replace-field (FR-DT-002, FR-DT-007, F050): requires explicit verified candidate."""
    old = ctx.evidence_fields.get("field")
    return _replace_literal_in_span(
        ctx,
        action_id="frappe.fix.replace-field",
        title=f"Replace field '{old}' with '{ctx.candidate_choice}'",
        old_val=old,
        new_val=ctx.candidate_choice,
    )


def _plan_replace_schema_reference(ctx: FixContext) -> ActionPlan | None:
    """frappe.fix.replace-schema-reference (FR-DT-003): requires explicit verified candidate."""
    old = ctx.evidence_fields.get("doctype") or ctx.evidence_fields.get("target")
    return _replace_literal_in_span(
        ctx,
        action_id="frappe.fix.replace-schema-reference",
        title=f"Replace schema reference '{old}' with '{ctx.candidate_choice}'",
        old_val=old,
        new_val=ctx.candidate_choice,
    )


def _plan_single_read(ctx: FixContext) -> ActionPlan | None:
    """frappe.fix.single-read (FR-DT-004, F052): convert compatible scalar Single read."""
    callee = ctx.evidence_fields.get("callee")
    if callee not in ("frappe.db.get_value", "frappe.get_value"):
        return None
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    if callee not in snippet:
        return None
    new_text = snippet.replace(callee, "frappe.db.get_single_value", 1)
    return make_single_file_edit_plan(
        action_id="frappe.fix.single-read",
        title="Convert to frappe.db.get_single_value()",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=span,
        new_text=new_text,
        needs_confirmation=True,
    )


def _plan_single_write(ctx: FixContext) -> ActionPlan | None:
    """frappe.fix.single-write (FR-DT-006, F052): convert scalar Single write."""
    callee = ctx.evidence_fields.get("callee")
    reason = ctx.evidence_fields.get("reason")
    span = ctx.finding.primary_span
    snippet = ctx.source.text[span.start : span.end]
    if reason == "regular_write_on_single_doctype" and callee == "frappe.db.set_value":
        new_text = snippet.replace("frappe.db.set_value", "frappe.db.set_single_value", 1)
        return make_single_file_edit_plan(
            action_id="frappe.fix.single-write",
            title="Convert to frappe.db.set_single_value()",
            risk=ActionRisk.REVIEWED_EDIT,
            rule_id=ctx.finding.rule_id,
            file_path=ctx.file_path,
            version=ctx.editor_version,
            smap=ctx.source_map,
            span=span,
            new_text=new_text,
            needs_confirmation=True,
        )
    return None


def _plan_replace_hook_target(ctx: FixContext) -> ActionPlan | None:
    old = ctx.evidence_fields.get("target")
    return _replace_literal_in_span(
        ctx,
        action_id="frappe.fix.replace-hook-target",
        title=f"Replace hook target with '{ctx.candidate_choice}'",
        old_val=old,
        new_val=ctx.candidate_choice,
    )


def _plan_replace_hook_key(ctx: FixContext) -> ActionPlan | None:
    old = ctx.evidence_fields.get("target") or ctx.evidence_fields.get("hook")
    return _replace_literal_in_span(
        ctx,
        action_id="frappe.fix.replace-hook-key",
        title=f"Replace hook key '{old}' with '{ctx.candidate_choice}'",
        old_val=old,
        new_val=ctx.candidate_choice,
    )


def _plan_replace_asset(ctx: FixContext) -> ActionPlan | None:
    old = ctx.evidence_fields.get("target")
    return _replace_literal_in_span(
        ctx,
        action_id="frappe.fix.replace-asset",
        title=f"Replace hook asset path with '{ctx.candidate_choice}'",
        old_val=old,
        new_val=ctx.candidate_choice,
    )


def _plan_replace_compatible_hook(ctx: FixContext) -> ActionPlan | None:
    """frappe.fix.replace-compatible-hook (FR-API-001, FR-HK-012) — certified Fix All."""
    reason = str(ctx.evidence_fields.get("reason") or "")
    old = ctx.evidence_fields.get("hook") or (
        ctx.evidence_fields.get("callee")
        if reason
        in (
            "hook_unavailable_in_version",
            "doc_event_unavailable_in_version",
            "scheduler_event_unavailable_in_version",
        )
        else None
    )
    replacement = ctx.evidence_fields.get("replacement") or ctx.candidate_choice
    if not old or not replacement or old == replacement:
        return None
    line_start = ctx.source.text.rfind("\n", 0, ctx.finding.primary_span.start) + 1
    line_end = ctx.source.text.find("\n", ctx.finding.primary_span.end)
    if line_end == -1:
        line_end = len(ctx.source.text)
    line_text = ctx.source.text[line_start:line_end]
    m = re.search(rf"\b{re.escape(old)}\b", line_text)
    if not m:
        return None
    target_span = SourceSpan(line_start + m.start(), line_start + m.end())
    return make_single_file_edit_plan(
        action_id="frappe.fix.replace-compatible-hook",
        title=f"Replace hook '{old}' with '{replacement}'",
        risk=ActionRisk.SAFE_LOCAL,
        rule_id=ctx.finding.rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=target_span,
        new_text=replacement,
        needs_confirmation=False,
        fix_all_eligible=True,
        is_preferred=True,
    )


PROVIDERS: tuple[FixProviderSpec, ...] = (
    FixProviderSpec("frappe.fix.replace-doctype", "Replace unknown DocType", ActionRisk.REVIEWED_EDIT, ("FR-DT-001",), planner=_plan_replace_doctype),
    FixProviderSpec("frappe.fix.replace-field", "Replace unknown field", ActionRisk.REVIEWED_EDIT, ("FR-DT-002", "FR-DT-007"), planner=_plan_replace_field),
    FixProviderSpec("frappe.fix.replace-schema-reference", "Replace invalid schema reference", ActionRisk.REVIEWED_EDIT, ("FR-DT-003",), planner=_plan_replace_schema_reference),
    FixProviderSpec("frappe.fix.single-read", "Convert to Single DocType read API", ActionRisk.REVIEWED_EDIT, ("FR-DT-004",), planner=_plan_single_read),
    FixProviderSpec("frappe.fix.single-write", "Convert to Single DocType write API", ActionRisk.REVIEWED_EDIT, ("FR-DT-006",), planner=_plan_single_write),
    FixProviderSpec("frappe.fix.replace-hook-target", "Replace hook target", ActionRisk.REVIEWED_EDIT, ("FR-HK-001", "FR-HK-007"), planner=_plan_replace_hook_target),
    FixProviderSpec("frappe.fix.replace-hook-key", "Replace hook key", ActionRisk.REVIEWED_EDIT, ("FR-HK-005", "FR-HK-010", "FR-HK-011"), planner=_plan_replace_hook_key),
    FixProviderSpec("frappe.fix.replace-asset", "Replace hook asset path", ActionRisk.REVIEWED_EDIT, ("FR-HK-013",), planner=_plan_replace_asset),
    FixProviderSpec("frappe.fix.replace-compatible-hook", "Replace with compatible hook", ActionRisk.SAFE_LOCAL, ("FR-API-001", "FR-HK-012"), fix_all_eligible=True, planner=_plan_replace_compatible_hook),
)

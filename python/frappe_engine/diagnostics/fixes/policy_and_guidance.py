"""Shared Policy, Suppression & Guidance quick-action providers (8 actions, C10)."""

from __future__ import annotations

from ...models import SourceLanguage
from ..policy import MANDATORY_RULE_ID
from ...spans import SourceSpan
from .edits import (
    HOST_APPLY_ACTION_COMMAND,
    ActionKind,
    ActionPlan,
    ActionRisk,
    CommandDescriptor,
    make_single_file_edit_plan,
)
from .registry import FixContext, FixProviderSpec


def _plan_suppress_occurrence(ctx: FixContext) -> ActionPlan | None:
    """frappe.fix.suppress-occurrence: append inline `# frappe-ignore: <rule>` or `// frappe-ignore: <rule>`."""
    rule_id = ctx.finding.rule_id
    if rule_id == MANDATORY_RULE_ID or ctx.source.language is SourceLanguage.JSON:
        return None
    span = ctx.finding.primary_span
    text = ctx.source.text
    line_end = text.find("\n", span.start)
    if line_end == -1:
        line_end = len(text)
    if line_end > 0 and text[line_end - 1] == "\r":
        line_end -= 1
    comment_prefix = "//" if ctx.source.language is SourceLanguage.JAVASCRIPT else "#"
    return make_single_file_edit_plan(
        action_id="frappe.fix.suppress-occurrence",
        title=f"Suppress {rule_id} on this line",
        risk=ActionRisk.REVIEWED_EDIT,
        rule_id=rule_id,
        file_path=ctx.file_path,
        version=ctx.editor_version,
        smap=ctx.source_map,
        span=SourceSpan(line_end, line_end),
        new_text=f"  {comment_prefix} frappe-ignore: {rule_id}",
        needs_confirmation=False,
    )


def _policy_command(
    ctx: FixContext,
    *,
    action_id: str,
    title: str,
    risk: ActionRisk,
    extra_args: dict[str, object] | None = None,
    needs_confirmation: bool = True,
) -> ActionPlan | None:
    rule_id = ctx.finding.rule_id
    if rule_id == MANDATORY_RULE_ID and risk is ActionRisk.POLICY_CHANGE:
        return None
    args: dict[str, object] = {
        "actionId": action_id,
        "ruleId": rule_id,
        "app": ctx.app_name,
        "relPath": ctx.rel_path,
        "site": ctx.site_name,
    }
    if extra_args:
        args.update(extra_args)
    return ActionPlan(
        action_id=action_id,
        title=title,
        kind=ActionKind.COMMAND,
        risk=risk,
        rule_id=rule_id,
        command=CommandDescriptor(command=HOST_APPLY_ACTION_COMMAND, title=title, arguments=args),
        needs_confirmation=needs_confirmation,
    )


def _plan_suppress_file(ctx: FixContext) -> ActionPlan | None:
    if not ctx.rel_path:
        return None
    return _policy_command(
        ctx,
        action_id="frappe.fix.suppress-file",
        title=f"Suppress {ctx.finding.rule_id} in file '{ctx.rel_path}'",
        risk=ActionRisk.POLICY_CHANGE,
        extra_args={"pattern": ctx.rel_path},
    )


def _plan_suppress_app(ctx: FixContext) -> ActionPlan | None:
    if not ctx.app_name:
        return None
    return _policy_command(
        ctx,
        action_id="frappe.fix.suppress-app",
        title=f"Suppress {ctx.finding.rule_id} across app '{ctx.app_name}'",
        risk=ActionRisk.POLICY_CHANGE,
        extra_args={"pattern": "**"},
    )


def _plan_disable_global_rule(ctx: FixContext) -> ActionPlan | None:
    return _policy_command(
        ctx,
        action_id="frappe.fix.disable-global-rule",
        title=f"Disable {ctx.finding.rule_id} in workspace settings",
        risk=ActionRisk.POLICY_CHANGE,
    )


def _plan_set_app_rule_severity(ctx: FixContext) -> ActionPlan | None:
    if not ctx.app_name:
        return None
    return _policy_command(
        ctx,
        action_id="frappe.fix.set-app-rule-severity",
        title=f"Set {ctx.finding.rule_id} severity for app '{ctx.app_name}'",
        risk=ActionRisk.POLICY_CHANGE,
        extra_args={"severity": ctx.candidate_choice or "info"},
    )


def _plan_reset_app_override(ctx: FixContext) -> ActionPlan | None:
    if not ctx.app_name:
        return None
    return _policy_command(
        ctx,
        action_id="frappe.fix.reset-app-override",
        title=f"Reset {ctx.finding.rule_id} override for app '{ctx.app_name}'",
        risk=ActionRisk.POLICY_CHANGE,
    )


def _plan_open_app_config(ctx: FixContext) -> ActionPlan | None:
    if not ctx.app_name:
        return None
    return _policy_command(
        ctx,
        action_id="frappe.fix.open-app-config",
        title=f"Open frappe-diagnostics.json for '{ctx.app_name}'",
        risk=ActionRisk.GUIDANCE,
        needs_confirmation=False,
    )


def _plan_review_finding(ctx: FixContext) -> ActionPlan | None:
    return _policy_command(
        ctx,
        action_id="frappe.fix.review-finding",
        title=f"Review {ctx.finding.rule_id} documentation & guidance",
        risk=ActionRisk.GUIDANCE,
        needs_confirmation=False,
    )


PROVIDERS: tuple[FixProviderSpec, ...] = (
    FixProviderSpec("frappe.fix.suppress-occurrence", "Suppress finding on this line", ActionRisk.REVIEWED_EDIT, ("*",), planner=_plan_suppress_occurrence),
    FixProviderSpec("frappe.fix.suppress-file", "Suppress rule in this file", ActionRisk.POLICY_CHANGE, ("*",), planner=_plan_suppress_file),
    FixProviderSpec("frappe.fix.suppress-app", "Suppress rule in owning app", ActionRisk.POLICY_CHANGE, ("*",), planner=_plan_suppress_app),
    FixProviderSpec("frappe.fix.disable-global-rule", "Disable rule in workspace settings", ActionRisk.POLICY_CHANGE, ("*",), planner=_plan_disable_global_rule),
    FixProviderSpec("frappe.fix.set-app-rule-severity", "Set app rule severity", ActionRisk.POLICY_CHANGE, ("*",), planner=_plan_set_app_rule_severity),
    FixProviderSpec("frappe.fix.reset-app-override", "Reset app rule override", ActionRisk.POLICY_CHANGE, ("*",), planner=_plan_reset_app_override),
    FixProviderSpec("frappe.fix.open-app-config", "Open app diagnostic config", ActionRisk.GUIDANCE, ("*",), planner=_plan_open_app_config),
    FixProviderSpec("frappe.fix.review-finding", "Review finding guidance", ActionRisk.GUIDANCE, ("*",), planner=_plan_review_finding),
)

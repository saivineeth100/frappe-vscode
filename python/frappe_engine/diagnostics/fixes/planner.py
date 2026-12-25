"""Quick-Action Planner and Manual Fix All composer (Plan 05.2, C10)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from ...models import AnalysisSource
from ..models import DiagnosticFinding
from ..prospective import (
    FileEdit,
    ProspectiveStatus,
    ProspectiveValidator,
    TextReplacement,
)
from ...spans import SourceMap
from .edits import (
    ActionKind,
    ActionPlan,
    ActionRisk,
    WorkspaceEditPlan,
    compose_non_overlapping_edits,
)
from .registry import FIX_ALL_CERTIFIED_IDS, FixContext, FixRegistry


class FixPlanner:
    """Maps surviving :class:`DiagnosticFinding` records to standard VS Code action plans.

    Works out of the box with zero ``false``-by-default capability flags and
    never mutates disk or executes subprocesses directly.
    """

    def __init__(self, registry: FixRegistry | None = None) -> None:
        self._registry = (
            registry if registry is not None else FixRegistry.discover_builtin_providers()
        )

    @property
    def registry(self) -> FixRegistry:
        return self._registry

    def plan_for_finding(
        self,
        ctx: FixContext,
        *,
        expected_version: int | None = None,
        prospective: ProspectiveValidator | None = None,
    ) -> tuple[ActionPlan, ...]:
        """Produce all eligible :class:`ActionPlan`s for one current finding."""
        if expected_version is not None and ctx.editor_version != expected_version:
            return ()

        plans: list[ActionPlan] = []
        for spec in self._registry.providers_for_rule(ctx.finding.rule_id):
            if spec.planner is None:
                continue
            plan = spec.planner(ctx)
            if plan is None:
                continue

            if (
                prospective is not None
                and plan.kind is ActionKind.EDIT
                and plan.edit is not None
                and plan.edit.text_edits
                and not plan.edit.create_files
                and all(te.file_path == ctx.file_path for te in plan.edit.text_edits)
            ):
                fe = FileEdit(
                    file_path=ctx.file_path,
                    language=ctx.source.language,
                    original_text=ctx.source.text,
                    replacements=tuple(
                        TextReplacement(te.span, te.new_text) for te in plan.edit.text_edits
                    ),
                    app_name=ctx.app_name,
                    rel_path=ctx.rel_path,
                )
                proof = prospective.verify_edit(ctx.finding.rule_id, (fe,))
                if proof.status is ProspectiveStatus.REGRESSION:
                    continue
                if proof.status is not ProspectiveStatus.PROVEN and proof.needs_confirmation:
                    from dataclasses import replace as dc_replace

                    plan = dc_replace(
                        plan,
                        needs_confirmation=True,
                        edit=dc_replace(plan.edit, needs_confirmation=True),
                    )
            plans.append(plan)

        return tuple(plans)

    def plan_fix_all(
        self,
        findings: Sequence[DiagnosticFinding],
        source: AnalysisSource,
        *,
        editor_version: int | None = None,
        app_name: str | None = None,
        rel_path: str | None = None,
        prospective: ProspectiveValidator | None = None,
        lookup: Any | None = None,
    ) -> ActionPlan | None:
        """Build one atomic undoable Fix All WorkspaceEdit for the active document.

        Strictly limited to the 3 certified behavior-preserving local actions:
        ``replace-compatible-api``, ``replace-compatible-hook``, ``rename-keyword``.
        """
        smap = SourceMap(source.text)
        eligible_plans: list[ActionPlan] = []

        for finding in findings:
            ctx = FixContext(
                finding=finding,
                source=source,
                source_map=smap,
                editor_version=editor_version,
                app_name=app_name,
                rel_path=rel_path,
                lookup=lookup,
            )
            for spec in self._registry.providers_for_rule(finding.rule_id):
                if not spec.fix_all_eligible or spec.action_id not in FIX_ALL_CERTIFIED_IDS:
                    continue
                if spec.planner is None:
                    continue
                plan = spec.planner(ctx)
                if plan is not None and plan.kind is ActionKind.EDIT and plan.edit is not None:
                    eligible_plans.append(plan)

        composed = compose_non_overlapping_edits(eligible_plans)
        if not composed:
            return None

        needs_confirmation = False
        if prospective is not None:
            fe = FileEdit(
                file_path=source.canonical_path or "<memory>",
                language=source.language,
                original_text=source.text,
                replacements=tuple(TextReplacement(te.span, te.new_text) for te in composed),
                app_name=app_name,
                rel_path=rel_path,
            )
            first_rule = eligible_plans[0].rule_id
            proof = prospective.verify_edit(first_rule, (fe,))
            if proof.status is ProspectiveStatus.REGRESSION:
                return None
            if proof.status in (
                ProspectiveStatus.INCONCLUSIVE,
                ProspectiveStatus.EXCEEDS_BOUNDS,
                ProspectiveStatus.TIMED_OUT,
            ):
                needs_confirmation = True

        return ActionPlan(
            action_id="frappe.fix.fix-all",
            title=f"Frappe: Fix All Safe Local Diagnostics ({len(composed)} edits)",
            kind=ActionKind.EDIT,
            risk=ActionRisk.SAFE_LOCAL,
            rule_id="*",
            edit=WorkspaceEditPlan(
                text_edits=composed,
                annotation_label="Frappe: Fix All Safe Local Diagnostics",
                needs_confirmation=needs_confirmation,
            ),
            is_preferred=True,
            fix_all_eligible=False,
            needs_confirmation=needs_confirmation,
        )

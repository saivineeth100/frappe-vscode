"""Standard LSP textDocument/codeAction, codeAction/resolve, and Manual Fix All (C17)."""

from __future__ import annotations

from typing import Any

import lsprotocol.types as lsp

from frappe_engine.diagnostics.fixes.edits import ActionKind, ActionPlan
from frappe_engine.diagnostics.fixes.planner import FixPlanner
from frappe_engine.diagnostics.fixes.registry import FixContext
from frappe_engine.diagnostics.models import DiagnosticFinding
from frappe_engine.diagnostics.prospective import ProspectiveValidator
from frappe_engine.spans import SourceMap
from .diagnostic_mapping import DIAGNOSTIC_SOURCE, workspace_edit_plan_to_lsp
from .diagnostics import LspDiagnosticsController, PublishedDocumentState

MAX_FIX_ALL_FINDINGS = 100


class LspCodeActionProvider:
    """Bridges C10 :class:`FixPlanner` to native LSP CodeAction & WorkspaceEdit."""

    def __init__(
        self,
        *,
        controller: LspDiagnosticsController,
        planner: FixPlanner | None = None,
        prospective: ProspectiveValidator | None = None,
        lookup_factory: Any | None = None,
        site_name_provider: Any | None = None,
        candidate_resolver: Any | None = None,
        prospective_factory: Any | None = None,
    ) -> None:
        self._controller = controller
        self._planner = planner or FixPlanner()
        self._prospective = prospective or ProspectiveValidator(
            controller.validation_service
        )
        self._lookup_factory = lookup_factory
        self._site_name_provider = site_name_provider
        self._candidate_resolver = candidate_resolver
        self._prospective_factory = prospective_factory

    def _resolve_lookup(self, lookup: Any | None) -> Any | None:
        if lookup is not None:
            return lookup
        return self._lookup_factory() if callable(self._lookup_factory) else None

    def _resolve_prospective(self) -> ProspectiveValidator:
        if callable(self._prospective_factory):
            pv = self._prospective_factory()
            if pv is not None:
                return pv
        return self._prospective

    def _resolve_site_name(self) -> str | None:
        return self._site_name_provider() if callable(self._site_name_provider) else None

    def _resolve_candidate(
        self, finding: DiagnosticFinding, state: PublishedDocumentState, lookup: Any | None
    ) -> str | None:
        if callable(self._candidate_resolver):
            return self._candidate_resolver(finding, state, lookup)
        return None

    def provide_code_actions(
        self,
        params: lsp.CodeActionParams,
        *,
        lookup: Any | None = None,
        defer_resolve: bool = False,
        site_name: str | None = None,
        candidate_choice: str | None = None,
    ) -> list[lsp.CodeAction]:
        """Return standard LSP CodeActions for matching current diagnostics in *params*."""
        uri = params.text_document.uri
        state = self._controller.get_published_state(uri)
        if state is None or not state.result.findings:
            return []

        eff_lookup = self._resolve_lookup(lookup)
        eff_site = site_name if site_name is not None else self._resolve_site_name()
        eff_prospective = None if defer_resolve else self._resolve_prospective()
        smap = SourceMap(state.source.text)
        actions: list[lsp.CodeAction] = []
        seen_keys: set[tuple[str, str, int, int]] = set()

        for lsp_diag in params.context.diagnostics:
            if lsp_diag.source != DIAGNOSTIC_SOURCE or not lsp_diag.code:
                continue
            finding = self._match_finding(state, lsp_diag)
            if finding is None:
                continue
            eff_candidate = (
                candidate_choice
                if candidate_choice is not None
                else self._resolve_candidate(finding, state, eff_lookup)
            )
            ctx = FixContext(
                finding=finding,
                source=state.source,
                source_map=smap,
                editor_version=state.document_version,
                app_name=state.app_name,
                rel_path=state.rel_path,
                lookup=eff_lookup,
                site_name=eff_site,
                candidate_choice=eff_candidate,
            )
            plans = self._planner.plan_for_finding(
                ctx,
                expected_version=state.document_version,
                prospective=eff_prospective,
            )
            for plan in plans:
                dedupe = (
                    plan.action_id,
                    finding.key.discriminator,
                    finding.primary_span.start,
                    finding.primary_span.end,
                )
                if dedupe in seen_keys:
                    continue
                seen_keys.add(dedupe)
                actions.append(
                    self._plan_to_code_action(
                        plan,
                        lsp_diag=lsp_diag,
                        uri=uri,
                        state=state,
                        finding=finding,
                        defer_resolve=defer_resolve,
                    )
                )

        return actions

    def resolve_code_action(
        self,
        action: lsp.CodeAction,
        *,
        lookup: Any | None = None,
        site_name: str | None = None,
        candidate_choice: str | None = None,
    ) -> lsp.CodeAction:
        """Resolve a deferred CodeAction via FixPlanner + ProspectiveValidator."""
        if action.edit is not None or action.command is not None:
            return action
        data = action.data
        if not isinstance(data, dict):
            return action
        uri = data.get("uri")
        action_id = data.get("action_id")
        rule_id = data.get("rule_id")
        discriminator = data.get("discriminator")
        subject_span_raw = data.get("subject_span")
        expected_version = data.get("document_version")
        if not isinstance(uri, str) or not isinstance(action_id, str):
            return action

        state = self._controller.get_published_state(uri)
        if state is None:
            return action
        if expected_version is not None and state.document_version != expected_version:
            return action

        finding = next(
            (
                f
                for f in state.result.findings
                if f.rule_id == rule_id
                and f.key.discriminator == discriminator
                and (
                    not (isinstance(subject_span_raw, list) and len(subject_span_raw) == 2)
                    or (f.subject_span.start == subject_span_raw[0] and f.subject_span.end == subject_span_raw[1])
                )
            ),
            None,
        )
        if finding is None:
            return action

        eff_lookup = self._resolve_lookup(lookup)
        eff_site = site_name if site_name is not None else self._resolve_site_name()
        eff_candidate = (
            candidate_choice
            if candidate_choice is not None
            else self._resolve_candidate(finding, state, eff_lookup)
        )
        smap = SourceMap(state.source.text)
        ctx = FixContext(
            finding=finding,
            source=state.source,
            source_map=smap,
            editor_version=state.document_version,
            app_name=state.app_name,
            rel_path=state.rel_path,
            lookup=eff_lookup,
            site_name=eff_site,
            candidate_choice=eff_candidate,
        )
        plans = self._planner.plan_for_finding(
            ctx,
            expected_version=state.document_version,
            prospective=self._resolve_prospective(),
        )
        chosen = next((p for p in plans if p.action_id == action_id), None)
        if chosen is None:
            return action
        return self._attach_plan_payload(action, chosen)

    def plan_fix_all(
        self,
        *,
        uri: str,
        document_version: int | None = None,
        lookup: Any | None = None,
    ) -> lsp.WorkspaceEdit | None:
        """Build one atomic undoable WorkspaceEdit for the 3 certified safe-local actions."""
        state = self._controller.get_published_state(uri)
        if state is None or not state.result.findings:
            return None
        if document_version is not None and state.document_version != document_version:
            return None
        eff_lookup = self._resolve_lookup(lookup)
        bounded_findings = state.result.findings[:MAX_FIX_ALL_FINDINGS]
        plan = self._planner.plan_fix_all(
            bounded_findings,
            state.source,
            editor_version=state.document_version,
            app_name=state.app_name,
            rel_path=state.rel_path,
            prospective=self._resolve_prospective(),
            lookup=eff_lookup,
        )
        if plan is None or plan.edit is None:
            return None
        return workspace_edit_plan_to_lsp(plan.edit)

    def _match_finding(
        self,
        state: PublishedDocumentState,
        lsp_diag: lsp.Diagnostic,
    ) -> DiagnosticFinding | None:
        from frappe_engine.spans import SourceMapError  # pylint: disable=import-outside-toplevel

        code_str = str(lsp_diag.code)
        data = lsp_diag.data if isinstance(lsp_diag.data, dict) else {}
        disc = data.get("discriminator")
        smap = SourceMap(state.source.text)

        def _range_matches(f: DiagnosticFinding) -> bool:
            try:
                sl, sc = smap.to_position(f.primary_span.start)
                el, ec = smap.to_position(f.primary_span.end)
            except SourceMapError:
                return False
            return (
                lsp_diag.range.start.line == sl
                and lsp_diag.range.start.character == sc
                and lsp_diag.range.end.line == el
                and lsp_diag.range.end.character == ec
            )

        if isinstance(disc, str):
            exact = [f for f in state.result.findings if f.rule_id == code_str and f.key.discriminator == disc]
            if len(exact) == 1:
                return exact[0]
            for f in exact:
                if _range_matches(f):
                    return f
            if exact:
                return exact[0]
        # Match directly against each finding's computed primary_span range (immune to skipped findings)
        for f in state.result.findings:
            if f.rule_id == code_str and _range_matches(f):
                return f
        return None

    def _plan_to_code_action(
        self,
        plan: ActionPlan,
        *,
        lsp_diag: lsp.Diagnostic,
        uri: str,
        state: PublishedDocumentState,
        finding: DiagnosticFinding,
        defer_resolve: bool,
    ) -> lsp.CodeAction:
        action = lsp.CodeAction(
            title=plan.title,
            kind=lsp.CodeActionKind.QuickFix,
            diagnostics=[lsp_diag],
            is_preferred=plan.is_preferred,
            data={
                "uri": uri,
                "action_id": plan.action_id,
                "rule_id": finding.rule_id,
                "discriminator": finding.key.discriminator,
                "subject_span": [finding.subject_span.start, finding.subject_span.end],
                "document_version": state.document_version,
                "risk": plan.risk.value,
                "needs_confirmation": plan.needs_confirmation,
            },
        )
        if defer_resolve:
            return action
        return self._attach_plan_payload(action, plan)

    @staticmethod
    def _attach_plan_payload(action: lsp.CodeAction, plan: ActionPlan) -> lsp.CodeAction:
        if plan.kind is ActionKind.EDIT and plan.edit is not None:
            action.edit = workspace_edit_plan_to_lsp(plan.edit)
        elif plan.kind is ActionKind.COMMAND and plan.command is not None:
            action.command = lsp.Command(
                title=plan.command.title,
                command=plan.command.command,
                arguments=[
                    {
                        "action_id": plan.action_id,
                        "rule_id": plan.rule_id,
                        "risk": plan.risk.value,
                        "needs_confirmation": plan.needs_confirmation,
                        **plan.command.arguments,
                    }
                ],
            )
        return action

"""Unit tests for headless read-only ValidationService (Plan 03-A.2)."""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from frappe_engine.diagnostics.context import CancellationToken, ValidationRequest
from frappe_engine.diagnostics.models import (
    BranchRef,
    BranchState,
    DiagnosticSeverity,
    Evidence,
    EvidenceField,
    EvidenceSchema,
    FieldKind,
    FieldSpec,
    IssueReason,
    ProofOrigin,
    RuleBranch,
    RuleDefaultPolicy,
    RuleSpec,
    SourceDomain,
    SubjectKind,
    ValidationIssue,
    ValidationStatus,
)
from frappe_engine.diagnostics.policy import HostDiagnosticConfig, RuleOverride
from frappe_engine.diagnostics.registry import RuleRegistry
from frappe_engine.diagnostics.runner import BranchOutcome
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.diagnostics.spans import SourceSpan
from frappe_engine.models import (
    AnalysisSource,
    BufferRevision,
    SnippetRevision,
    SourceLanguage,
    digest_source_text,
)


def _make_source(text: str, language: SourceLanguage = SourceLanguage.PYTHON, path: str | None = "/bench/apps/my_app/my_app/a.py") -> AnalysisSource:
    digest = digest_source_text(text)
    if path is None:
        return AnalysisSource(
            canonical_path=None,
            origin="snippet",
            language=language,
            text=text,
            revision=SnippetRevision(request_nonce="n1", text_digest=digest),
            source_generation=1,
        )
    return AnalysisSource(
        canonical_path=path,
        origin="live_editor",
        language=language,
        text=text,
        revision=BufferRevision(document_instance=1, editor_version=1, change_generation=1, text_digest=digest),
        source_generation=1,
    )


class TestValidationService(unittest.TestCase):
    def test_deterministic_sorting_deduplication_and_inline_suppression(self) -> None:
        schema = EvidenceSchema(required=(FieldSpec("tag", FieldKind.TEXT),))

        def detect(ctx, branch):
            # Emit two findings out of order + one duplicate for the same span
            return BranchOutcome(
                evidence=(
                    Evidence(
                        branch=BranchRef("FR-TST-001", branch.key),
                        kind=SubjectKind.CALL,
                        subject_span=SourceSpan(10, 15),
                        primary_span=SourceSpan(10, 15),
                        suppression_span=SourceSpan(10, 15),
                        discriminator="b",
                        proof_origin=ProofOrigin.EXACT,
                        fields=(EvidenceField("tag", "second"),),
                    ),
                    Evidence(
                        branch=BranchRef("FR-TST-001", branch.key),
                        kind=SubjectKind.CALL,
                        subject_span=SourceSpan(0, 5),
                        primary_span=SourceSpan(0, 5),
                        suppression_span=SourceSpan(0, 5),
                        discriminator="a",
                        proof_origin=ProofOrigin.EXACT,
                        fields=(EvidenceField("tag", "first"),),
                    ),
                    # Duplicate of first finding key
                    Evidence(
                        branch=BranchRef("FR-TST-001", branch.key),
                        kind=SubjectKind.CALL,
                        subject_span=SourceSpan(0, 5),
                        primary_span=SourceSpan(0, 5),
                        suppression_span=SourceSpan(0, 5),
                        discriminator="a",
                        proof_origin=ProofOrigin.EXACT,
                        fields=(EvidenceField("tag", "first"),),
                    ),
                ),
                state=BranchState.EVALUATED,
                evaluated_candidates=2,
            )

        spec = RuleSpec(
            id="FR-TST-001",
            title="Test rule",
            subject_kind=SubjectKind.CALL,
            branches=(
                RuleBranch(
                    key="main",
                    domain=SourceDomain.PYTHON,
                    capabilities=("PYTHON",),
                    upstream_selectors=("test-upstream",),
                    evidence_schema=schema,
                ),
            ),
            default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
            detector=detect,
            format_message=lambda evs: f"Found {evs[0].fields[0].value}",
        )
        reg = RuleRegistry()
        reg.register(spec)
        svc = ValidationService(registry=reg)

        code = "x = 1\ny = 2  # frappe-ignore: FR-TST-001\n"
        res = svc.validate(ValidationRequest(source=_make_source(code), app_name="my_app", rel_path="my_app/a.py"))
        self.assertEqual(res.status, ValidationStatus.COMPLETE)
        # Second finding on line 2 is suppressed; first finding is deduplicated to 1!
        self.assertEqual(len(res.findings), 1)
        self.assertEqual(res.findings[0].primary_span, SourceSpan(0, 5))
        self.assertEqual(res.findings[0].message, "Found first")

    def test_cancellation_returns_cancelled_with_no_findings(self) -> None:
        svc = ValidationService()
        token = CancellationToken()
        token.cancel()
        res = svc.validate(ValidationRequest(source=_make_source("if x\n  pass\n")), cancellation=token)
        self.assertEqual(res.status, ValidationStatus.CANCELLED)
        self.assertEqual(res.findings, ())

    def test_partial_coverage_propagates_while_preserving_proven_findings(self) -> None:
        def detect_partial(ctx, branch):
            return BranchOutcome(
                evidence=(),
                state=BranchState.PARTIAL,
                indeterminate_candidates=1,
                issues=(ValidationIssue(IssueReason.INCOMPLETE_ANALYSIS, "missing metadata", BranchRef("FR-TST-002", branch.key)),),
            )

        reg = RuleRegistry.discover_builtin_rules()
        reg.register(
            RuleSpec(
                id="FR-TST-002",
                title="Partial rule",
                subject_kind=SubjectKind.CALL,
                branches=(RuleBranch(key="main", domain=SourceDomain.PYTHON, capabilities=("PYTHON",)),),
                default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
                detector=detect_partial,
            )
        )
        svc = ValidationService(registry=reg)
        # Broken Python syntax triggers FR-SYS-001 AND partial rule triggers PARTIAL status
        res = svc.validate(ValidationRequest(source=_make_source("if x\n    pass\n")))
        self.assertEqual(res.status, ValidationStatus.PARTIAL)
        self.assertTrue(any(f.rule_id == "FR-SYS-001" for f in res.findings))
        self.assertTrue(any(i.reason is IssueReason.INCOMPLETE_ANALYSIS for i in res.issues))

    def test_master_disabled_honestly_disables_all_rules_including_sys_001(self) -> None:
        svc = ValidationService()
        res = svc.validate(
            ValidationRequest(
                source=_make_source("if x\n    pass\n"),
                host_config=HostDiagnosticConfig(enabled=False),
            )
        )
        self.assertEqual(res.status, ValidationStatus.COMPLETE)
        self.assertEqual(res.findings, ())


if __name__ == "__main__":
    unittest.main()

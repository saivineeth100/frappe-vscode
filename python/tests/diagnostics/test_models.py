"""Unit tests for C04 source revision models and C29 neutral diagnostic contracts."""

from __future__ import annotations

import ast
import dataclasses
import pathlib
import sys
import unittest

PYTHON_DIR = pathlib.Path(__file__).resolve().parents[2]
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))

from frappe_engine.dependency_tracking import DependencyKind, DependencyObservation
from frappe_engine.diagnostics.models import (
    ApiEvidence,
    BranchApplicability,
    BranchCoverage,
    BranchRef,
    BranchState,
    CapturedContextIdentity,
    CapturedSourceIdentity,
    CoverageInfo,
    DiagnosticFinding,
    DiagnosticResult,
    DiagnosticSeverity,
    DocTypeEvidence,
    Evidence,
    EvidenceField,
    EvidenceSchema,
    FactIssue,
    FactResult,
    FactStatus,
    FieldEvidence,
    FieldKind,
    FieldSpec,
    FindingKey,
    HookEvidence,
    IssueReason,
    LocatedSpan,
    PatchEvidence,
    PathProfile,
    ProofOrigin,
    RuleBranch,
    RuleDefaultPolicy,
    RuleSpec,
    SecurityEvidence,
    SourceAdvisoryEvidence,
    SourceDomain,
    SourceRole,
    SubjectKind,
    SyntaxEvidence,
    TransactionEvidence,
    TranslationEvidence,
    ValidationIssue,
    ValidationStatus,
    VersionProfile,
)
from frappe_engine.diagnostics.spans import SourceSpan
from frappe_engine.models import (
    DOMAIN_CACHE,
    DOMAIN_CONTEXT,
    DOMAIN_DEPENDENCY,
    DOMAIN_POLICY,
    DOMAIN_SOURCE_BYTES,
    DOMAIN_SOURCE_TEXT,
    AbsenceProof,
    AnalysisSource,
    BufferRevision,
    CandidateRevision,
    DiagnosticItem,
    DiskRevision,
    HostConfigRevision,
    IndexIdentity,
    SnippetRevision,
    SourceLanguage,
    canonical_json_bytes,
    digest_source_bytes,
    digest_source_text,
    domain_digest_bytes,
    domain_digest_structured,
)


class TestSourceRevisionModels(unittest.TestCase):
    """Verify C04 source revision immutability, identity equality, and digests."""

    def test_domain_separated_digests_and_canonical_json(self) -> None:
        raw = b"a\r\nb"
        d_bytes = digest_source_bytes(raw)
        d_text = digest_source_text("a\r\nb")
        d_lf = digest_source_text("a\nb")

        self.assertEqual(len(d_bytes), 64)
        self.assertEqual(d_bytes, d_bytes.lower())
        # Domain separation ensures identical byte payloads in different domains never collide.
        self.assertNotEqual(d_bytes, d_text)
        # No silent newline normalization.
        self.assertNotEqual(d_text, d_lf)
        self.assertEqual(d_bytes, domain_digest_bytes(DOMAIN_SOURCE_BYTES, raw))
        self.assertEqual(d_text, domain_digest_bytes(DOMAIN_SOURCE_TEXT, raw))

        # Structured digest is deterministic regardless of dict insertion order.
        s1 = domain_digest_structured(DOMAIN_CONTEXT, {"b": 1, "a": ["x", True, None]})
        s2 = domain_digest_structured(DOMAIN_CONTEXT, {"a": ["x", True, None], "b": 1})
        self.assertEqual(s1, s2)
        self.assertNotEqual(s1, domain_digest_structured(DOMAIN_POLICY, {"a": ["x", True, None], "b": 1}))
        self.assertEqual(canonical_json_bytes({"b": 1, "a": 2}), b'{"a":2,"b":1}')

        # Floats / NaN are forbidden in canonical structured digests.
        with self.assertRaises(TypeError):
            canonical_json_bytes({"bad": 1.5})
        with self.assertRaises(TypeError):
            canonical_json_bytes({"bad": float("nan")})

        # Verify all approved domain constants are distinct.
        domains = {
            DOMAIN_SOURCE_BYTES,
            DOMAIN_SOURCE_TEXT,
            DOMAIN_CONTEXT,
            DOMAIN_DEPENDENCY,
            DOMAIN_POLICY,
            DOMAIN_CACHE,
        }
        self.assertEqual(len(domains), 6)

    def test_equal_text_does_not_equate_distinct_revisions(self) -> None:
        text = "frappe.get_doc('Note', '1')\n"
        text_dig = digest_source_text(text)
        byte_dig = digest_source_bytes(text.encode("utf-8"))

        disk = DiskRevision(
            canonical_path="/bench/apps/a/a/api.py",
            dev=10,
            ino=200,
            mtime_ns=123456789,
            size_bytes=len(text.encode("utf-8")),
            byte_digest=byte_dig,
            text_digest=text_dig,
            encoding="utf-8",
            newline_kind="lf",
        )
        buf_v1 = BufferRevision(
            document_instance=1,
            editor_version=1,
            change_generation=1,
            text_digest=text_dig,
        )
        buf_reopened = BufferRevision(
            document_instance=2,
            editor_version=1,
            change_generation=1,
            text_digest=text_dig,
        )
        buf_version_bump = BufferRevision(
            document_instance=1,
            editor_version=2,
            change_generation=2,
            text_digest=text_dig,
        )
        snip = SnippetRevision(request_nonce="req-1", text_digest=text_dig)
        cand = CandidateRevision(
            overlay_nonce="ov-1",
            base_revision=disk,
            text_digest=text_dig,
        )

        self.assertEqual(disk.file_identity, (10, 200))
        self.assertEqual(disk.kind, "disk")
        self.assertEqual(buf_v1.kind, "buffer")
        self.assertEqual(snip.kind, "snippet")
        self.assertEqual(cand.kind, "candidate")

        revisions = [disk, buf_v1, buf_reopened, buf_version_bump, snip, cand]
        self.assertEqual(len(set(revisions)), len(revisions))

        # Frozen immutability.
        with self.assertRaises(dataclasses.FrozenInstanceError):
            disk.mtime_ns = 0  # type: ignore[misc]
        with self.assertRaises(dataclasses.FrozenInstanceError):
            buf_v1.change_generation = 99  # type: ignore[misc]

        # Partial dev/ino is rejected.
        with self.assertRaises(ValueError):
            DiskRevision(
                canonical_path="/a.py",
                dev=1,
                ino=None,
                mtime_ns=1,
                size_bytes=0,
                byte_digest=byte_dig,
                text_digest=text_dig,
            )

        # RawRevision edit precondition models are distinct and frozen.
        absence = AbsenceProof(
            canonical_path="/bench/apps/a/a/patches/p1.py",
            parent_identity=(10, 199),
            observed_generation=4,
        )
        host_cfg = HostConfigRevision(
            scope="workspace",
            raw_digest=domain_digest_structured(DOMAIN_POLICY, {"enabled": True}),
            ack_generation=3,
        )
        self.assertEqual(absence.kind, "absent")
        self.assertEqual(host_cfg.kind, "host_config")
        self.assertNotEqual(absence, host_cfg)

    def test_analysis_source_and_index_identity_invariants(self) -> None:
        text = "x = 1\n"
        td = digest_source_text(text)
        buf = BufferRevision(document_instance=1, editor_version=1, change_generation=1, text_digest=td)

        src = AnalysisSource(
            canonical_path="/bench/apps/a/a/api.py",
            origin="live_editor",
            language=SourceLanguage.PYTHON,
            text=text,
            revision=buf,
            source_generation=5,
        )
        self.assertEqual(src.origin, "live_editor")

        # Mismatched origin vs revision type must fail.
        with self.assertRaises(ValueError):
            AnalysisSource(
                canonical_path="/bench/apps/a/a/api.py",
                origin="disk",
                language=SourceLanguage.PYTHON,
                text=text,
                revision=buf,
                source_generation=5,
            )

        idx_id = IndexIdentity(
            bench_identity=domain_digest_structured(DOMAIN_CONTEXT, {"root": "/bench"}),
            authorized_roots=("/bench",),
            engine_epoch=1,
            store_epoch=1,
            index_seq=42,
            coverage_generation=3,
            overlay_generation=2,
            scope_kind="site",
            site_name="dev.localhost",
            registry_identity="reg-v16",
            parser_identity="parso-0.8.7",
            policy_identity="pol-1",
        )
        with self.assertRaises(dataclasses.FrozenInstanceError):
            idx_id.index_seq = 99  # type: ignore[misc]

        # Legacy DiagnosticItem remains intact until Plan 06 cutover.
        legacy = DiagnosticItem(
            rule_id="FRAPPE_TEST",
            severity="warning",
            file="/a.py",
            line=1,
            col=0,
            end_line=1,
            end_col=1,
            message="legacy",
        )
        self.assertEqual(legacy.rule_id, "FRAPPE_TEST")


class TestDiagnosticModels(unittest.TestCase):
    """Verify C29 neutral diagnostic models, evidence schemas, and import purity."""

    def _make_source_identity(self) -> CapturedSourceIdentity:
        td = digest_source_text("frappe.get_doc('Bad')\n")
        rev = BufferRevision(document_instance=1, editor_version=1, change_generation=1, text_digest=td)
        return CapturedSourceIdentity(
            canonical_path="/bench/apps/my_app/my_app/api.py",
            origin="live_editor",
            language=SourceLanguage.PYTHON,
            role=SourceRole.ANY,
            text_digest=td,
            revision=rev,
            engine_epoch=1,
            source_generation=1,
        )

    def test_validation_status_and_result_invariants(self) -> None:
        self.assertTrue(ValidationStatus.COMPLETE.is_publishable)
        self.assertTrue(ValidationStatus.COMPLETE.is_persistable)
        self.assertTrue(ValidationStatus.PARTIAL.is_publishable)
        self.assertFalse(ValidationStatus.PARTIAL.is_persistable)
        self.assertFalse(ValidationStatus.FAILED.is_publishable)
        self.assertTrue(ValidationStatus.FAILED.clears_prior_diagnostics)
        self.assertTrue(ValidationStatus.REJECTED.clears_prior_diagnostics)
        self.assertTrue(ValidationStatus.NOT_APPLICABLE.clears_prior_diagnostics)
        self.assertFalse(ValidationStatus.CANCELLED.clears_prior_diagnostics)
        self.assertFalse(ValidationStatus.STALE.clears_prior_diagnostics)

        src = self._make_source_identity()
        span = SourceSpan(0, 6)
        ev = Evidence(
            branch=BranchRef("FR-DT-001", "python-call"),
            kind=SubjectKind.DOCTYPE_REFERENCE,
            subject_span=span,
            primary_span=span,
            suppression_span=span,
            discriminator="",
            proof_origin=ProofOrigin.EXACT,
            fields=DocTypeEvidence(
                doctype="Bad",
                reference_role="api-arg",
                reason="not-indexed",
            ).to_fields(),
            related=(),
        )
        finding = DiagnosticFinding(
            key=FindingKey(rule_id="FR-DT-001", source=src, subject_span=span),
            primary_span=span,
            severity=DiagnosticSeverity.ERROR,
            message="Unknown DocType 'Bad'",
            evidence=(ev,),
            related=(),
        )
        self.assertEqual(finding.rule_id, "FR-DT-001")

        cov = CoverageInfo(
            branches=(
                BranchCoverage(
                    ref=BranchRef("FR-DT-001", "python-call"),
                    state=BranchState.EVALUATED,
                    evaluated_candidates=1,
                    indeterminate_candidates=0,
                    raw_matches=1,
                    surviving_matches=1,
                    issues=(),
                ),
            )
        )
        self.assertEqual(cov.counts_by_state[BranchState.EVALUATED], 1)

        ok_res = DiagnosticResult(
            status=ValidationStatus.COMPLETE,
            source=src,
            context=CapturedContextIdentity(
                engine_epoch=1,
                capture_seq=1,
                bench_identity="b1",
                scope_kind="bench",
                site_name=None,
                registry_digest="r1",
                parser_digest="p1",
                policy_digest="pol1",
                authorization_digest="auth1",
            ),
            findings=(finding,),
            issues=(),
            dependencies=(
                DependencyObservation(
                    kind=DependencyKind.DOCTYPE,
                    key="Bad",
                    state="absent",
                    signature="sig",
                ),
            ),
            coverage=cov,
        )
        self.assertEqual(len(ok_res.findings), 1)

        # Cancelled, stale, and rejected results MUST carry zero findings.
        for non_finding_status in (
            ValidationStatus.CANCELLED,
            ValidationStatus.STALE,
            ValidationStatus.REJECTED,
        ):
            with self.assertRaises(ValueError):
                DiagnosticResult(
                    status=non_finding_status,
                    source=src,
                    context=None,
                    findings=(finding,),
                    issues=(ValidationIssue(reason=IssueReason.CANCELLED, message="cancelled"),),
                    dependencies=(),
                    coverage=CoverageInfo(branches=()),
                )

    def test_evidence_schema_strict_validation_and_category_evidence(self) -> None:
        schema = EvidenceSchema(
            required=(
                FieldSpec("doctype", FieldKind.TEXT),
                FieldSpec("count", FieldKind.INTEGER),
            ),
            optional=(
                FieldSpec("candidates", FieldKind.TEXTS),
                FieldSpec("span", FieldKind.SPAN),
                FieldSpec("loc", FieldKind.LOCATION),
            ),
        )

        src = self._make_source_identity()
        valid_fields = (
            EvidenceField("candidates", ("Note", "ToDo")),
            EvidenceField("count", 2),
            EvidenceField("doctype", "Nte"),
            EvidenceField("loc", LocatedSpan(src, SourceSpan(0, 3))),
            EvidenceField("span", SourceSpan(0, 3)),
        )
        schema.validate_fields(valid_fields)

        # Reject bool as integer.
        with self.assertRaises(ValueError):
            schema.validate_fields(
                (EvidenceField("count", True), EvidenceField("doctype", "Note"))
            )
        # Reject missing required field.
        with self.assertRaises(ValueError):
            schema.validate_fields((EvidenceField("doctype", "Note"),))
        # Reject undeclared field.
        with self.assertRaises(ValueError):
            schema.validate_fields(
                (
                    EvidenceField("count", 1),
                    EvidenceField("doctype", "Note"),
                    EvidenceField("extra", "nope"),
                )
            )
        # Reject duplicate field names.
        with self.assertRaises(ValueError):
            schema.validate_fields(
                (
                    EvidenceField("count", 1),
                    EvidenceField("count", 2),
                    EvidenceField("doctype", "Note"),
                )
            )
        # Reject mixed tuple types.
        with self.assertRaises(ValueError):
            schema.validate_fields(
                (
                    EvidenceField("candidates", ("Note", 123)),  # type: ignore[arg-type]
                    EvidenceField("count", 1),
                    EvidenceField("doctype", "Note"),
                )
            )

        # Unsorted or duplicate Evidence.fields must fail at construction.
        with self.assertRaises(ValueError):
            Evidence(
                branch=BranchRef("FR-DT-001", "python-call"),
                kind=SubjectKind.DOCTYPE_REFERENCE,
                subject_span=SourceSpan(0, 1),
                primary_span=SourceSpan(0, 1),
                suppression_span=SourceSpan(0, 1),
                discriminator="",
                proof_origin=ProofOrigin.EXACT,
                fields=(EvidenceField("z", "1"), EvidenceField("a", "2")),
                related=(),
            )

        # Category evidence payloads emit sorted, deduplicated EvidenceField tuples.
        payloads = [
            SyntaxEvidence(parser="parso", error_kind="confirmed-syntax", expected_token=":"),
            SourceAdvisoryEvidence(source_role="core-edit", reason="core-app", app="frappe"),
            DocTypeEvidence(doctype="Sales Invoic", reference_role="api-arg", reason="not-indexed"),
            FieldEvidence(doctype="Note", field="bad_f", reference_role="filter", reason="missing-field"),
            HookEvidence(hook="doc_events", target="a.b.c", reason="unresolved"),
            ApiEvidence(callee="frappe.get_attr", reason="deprecated", replacement="frappe.get_attr_v2"),
            SecurityEvidence(callee="frappe.db.sql", reason="sql-injection"),
            TransactionEvidence(callee="frappe.db.commit", reason="manual-commit"),
            PatchEvidence(entry="my_app.p1", reason="duplicate"),
            TranslationEvidence(role="python", reason="empty-string"),
        ]
        for payload in payloads:
            fields_tuple = payload.to_fields()
            names = [f.name for f in fields_tuple]
            self.assertEqual(names, sorted(names))
            self.assertEqual(len(names), len(set(names)))

        # FactResult enforces value invariants.
        fact_ok = FactResult(status=FactStatus.COMPLETE, value={"k": 1}, issues=(), uncertain_spans=())
        self.assertEqual(fact_ok.status, FactStatus.COMPLETE)
        with self.assertRaises(ValueError):
            FactResult(
                status=FactStatus.UNAVAILABLE,
                value="should_be_none",
                issues=(FactIssue(reason="missing_parser", span=None),),
                uncertain_spans=(),
            )

    def test_rule_spec_invariants_and_20_subject_kinds(self) -> None:
        self.assertEqual(len(SubjectKind), 20)

        branch = RuleBranch(
            key="python",
            domain=SourceDomain.PYTHON,
            capabilities=("SOURCE_MAP", "PYTHON"),
            upstream_selectors=(),
            applicability=BranchApplicability(
                path=PathProfile.ALL,
                role=SourceRole.ANY,
                version=VersionProfile.ANY,
            ),
            evidence_schema=EvidenceSchema(
                required=(FieldSpec("parser", FieldKind.TEXT), FieldSpec("error_kind", FieldKind.TEXT))
            ),
        )
        syntax_rule = RuleSpec(
            id="FR-SYS-001",
            title="Invalid source syntax",
            subject_kind=SubjectKind.SYNTAX_REGION,
            branches=(branch,),
            default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.ERROR),
            mandatory=True,
        )
        self.assertTrue(syntax_rule.mandatory)

        # Only FR-SYS-001 may set mandatory=True.
        with self.assertRaises(ValueError):
            RuleSpec(
                id="FR-DT-001",
                title="Unknown DocType",
                subject_kind=SubjectKind.DOCTYPE_REFERENCE,
                branches=(branch,),
                default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.ERROR),
                mandatory=True,
            )
        # Empty branches are forbidden.
        with self.assertRaises(ValueError):
            RuleSpec(
                id="FR-DT-001",
                title="Unknown DocType",
                subject_kind=SubjectKind.DOCTYPE_REFERENCE,
                branches=(),
                default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.ERROR),
            )

    def test_diagnostics_models_has_zero_disallowed_imports(self) -> None:
        models_path = PYTHON_DIR / "frappe_engine" / "diagnostics" / "models.py"
        tree = ast.parse(models_path.read_text(encoding="utf-8"))
        imported: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])

        forbidden = {
            "sqlite3",
            "parso",
            "tree_sitter",
            "pygls",
            "lsprotocol",
            "lsp_server",
            "bench_graph",
        }
        self.assertTrue(
            imported.isdisjoint(forbidden),
            f"C29 diagnostics/models.py must not import {imported & forbidden}",
        )


if __name__ == "__main__":
    unittest.main()

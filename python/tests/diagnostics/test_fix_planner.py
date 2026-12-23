"""Unit tests for FixPlanner, 55-action OCP catalog, Fix All whitelist, and boundaries (Plan 05.2)."""

from __future__ import annotations

import ast
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from frappe_engine.diagnostics.fixes import (
    FIX_ALL_CERTIFIED_IDS,
    ActionKind,
    ActionPlan,
    ActionRisk,
    FixContext,
    FixPlanner,
    FixProviderSpec,
    FixRegistry,
    compose_non_overlapping_edits,
)
from frappe_engine.diagnostics.models import (
    BranchRef,
    CapturedSourceIdentity,
    DiagnosticFinding,
    DiagnosticSeverity,
    Evidence,
    EvidenceField,
    FindingKey,
    ProofOrigin,
    SourceRole,
    SubjectKind,
)
from frappe_engine.diagnostics.spans import SourceMap, SourceSpan
from frappe_engine.models import AnalysisSource, BufferRevision, SourceLanguage, digest_source_text

FIXES_DIR = pathlib.Path(__file__).resolve().parents[2] / "frappe_engine" / "diagnostics" / "fixes"

EXPECTED_55_ACTIONS = frozenset(
    {
        # schema_and_hooks (9)
        "frappe.fix.replace-doctype",
        "frappe.fix.replace-field",
        "frappe.fix.replace-schema-reference",
        "frappe.fix.single-read",
        "frappe.fix.single-write",
        "frappe.fix.replace-hook-target",
        "frappe.fix.replace-hook-key",
        "frappe.fix.replace-asset",
        "frappe.fix.replace-compatible-hook",
        # local_code (14)
        "frappe.fix.replace-compatible-api",
        "frappe.fix.rename-keyword",
        "frappe.fix.replace-call-target",
        "frappe.fix.supply-required-arguments",
        "frappe.fix.add-fixture-filter",
        "frappe.fix.use-includes",
        "frappe.fix.unwrap-get-doc-dict",
        "frappe.fix.remove-debug-argument",
        "frappe.fix.replace-cache-method",
        "frappe.fix.remove-duplicate-key",
        "frappe.fix.use-local-proxy",
        "frappe.fix.keyword-orderby",
        "frappe.fix.replace-cur-frm",
        "frappe.fix.use-fresh-document",
        # security_and_tx (10)
        "frappe.fix.remove-manual-commit",
        "frappe.fix.enqueue-after-commit",
        "frappe.fix.parameterize-sql",
        "frappe.fix.add-rate-limiter",
        "frappe.fix.enforce-permission-throw",
        "frappe.fix.scope-realtime-event",
        "frappe.fix.use-test-whitelist",
        "frappe.fix.stringify-exception",
        "frappe.fix.annotate-endpoint-parameter",
        "frappe.fix.restrict-http-methods",
        # translations_and_ux (10)
        "frappe.fix.remove-empty-translation",
        "frappe.fix.remove-placeholder-wrapper",
        "frappe.fix.extract-translation-whitespace",
        "frappe.fix.format-python-after-translation",
        "frappe.fix.format-js-after-translation",
        "frappe.fix.merge-translation-literal",
        "frappe.fix.wrap-label-translation",
        "frappe.fix.wrap-report-label",
        "frappe.fix.separate-report-option",
        "frappe.fix.wrap-user-message",
        # cross_file (4)
        "frappe.fix.scaffold-patch",
        "frappe.fix.register-patch",
        "frappe.fix.correct-patch-section",
        "frappe.fix.install-app",
        # policy_and_guidance (8)
        "frappe.fix.suppress-occurrence",
        "frappe.fix.suppress-file",
        "frappe.fix.suppress-app",
        "frappe.fix.disable-global-rule",
        "frappe.fix.set-app-rule-severity",
        "frappe.fix.reset-app-override",
        "frappe.fix.open-app-config",
        "frappe.fix.review-finding",
    }
)


def _make_finding(rule_id: str, text: str, span: SourceSpan, fields: dict[str, str], lang: SourceLanguage = SourceLanguage.PYTHON):
    rev = BufferRevision(1, 3, 1, digest_source_text(text))
    src = AnalysisSource("/b/apps/my_app/my_app/a.py", "live_editor", lang, text, rev, 1)
    sid = CapturedSourceIdentity(src.canonical_path, "live_editor", lang, SourceRole.ANY, rev.text_digest, rev, 1, 1)
    ev = Evidence(
        branch=BranchRef(rule_id, "main"),
        kind=SubjectKind.CALL,
        subject_span=span,
        primary_span=span,
        suppression_span=span,
        discriminator="d",
        proof_origin=ProofOrigin.EXACT,
        fields=tuple(sorted((EvidenceField(k, v) for k, v in fields.items()), key=lambda e: e.name)),
    )
    finding = DiagnosticFinding(
        key=FindingKey(rule_id, sid, span, "d"),
        primary_span=span,
        severity=DiagnosticSeverity.WARNING,
        message="msg",
        evidence=(ev,),
    )
    return src, finding


class TestFixPlannerCore(unittest.TestCase):
    def test_exact_55_actions_registered_and_3_certified_fix_all(self) -> None:
        reg = FixRegistry.discover_builtin_providers()
        registered = {p.action_id for p in reg.all_providers()}
        self.assertEqual(len(registered), 55)
        self.assertEqual(registered, EXPECTED_55_ACTIONS)

        fix_all_ids = {p.action_id for p in reg.all_providers() if p.fix_all_eligible}
        self.assertEqual(fix_all_ids, FIX_ALL_CERTIFIED_IDS)
        self.assertEqual(len(fix_all_ids), 3)

        # Attempting to certify a non-whitelisted action raises ValueError
        with self.assertRaises(ValueError):
            FixProviderSpec("frappe.fix.remove-manual-commit", "x", ActionRisk.REVIEWED_EDIT, ("FR-TX-001",), fix_all_eligible=True)

    def test_zero_disk_or_subprocess_imports_in_fixes_package(self) -> None:
        forbidden = {"subprocess", "shutil", "sqlite3", "os", "socket", "http"}
        for p in sorted(FIXES_DIR.glob("*.py")):
            tree = ast.parse(p.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for a in node.names:
                        self.assertNotIn(a.name.split(".")[0], forbidden, f"{p.name} imports {a.name}")
                elif isinstance(node, ast.ImportFrom):
                    self.assertNotIn((node.module or "").split(".")[0], forbidden, f"{p.name} imports {node.module}")

    def test_manual_fix_all_composes_only_certified_actions_and_skips_overlaps(self) -> None:
        code = "frappe.old_api(old_kw=1)\nfrappe.db.commit()\n"
        src, f_api = _make_finding(
            "FR-API-002",
            code,
            SourceSpan(0, 24),
            {"callee": "frappe.old_api", "replacement": "frappe.new_api"},
        )
        _, f_kw = _make_finding(
            "FR-API-003",
            code,
            SourceSpan(0, 24),
            {"callee": "frappe.old_api", "target": "old_kw", "replacement": "new_kw"},
        )
        # Non-certified finding (FR-TX-001) must NOT be included in Fix All!
        _, f_tx = _make_finding(
            "FR-TX-001",
            code,
            SourceSpan(25, 43),
            {"callee": "frappe.db.commit", "reason": "manual_db_commit"},
        )

        planner = FixPlanner()
        fix_all = planner.plan_fix_all((f_api, f_kw, f_tx), src, editor_version=3)
        self.assertIsNotNone(fix_all)
        assert fix_all is not None and fix_all.edit is not None
        # Both non-overlapping safe edits (frappe.old_api -> frappe.new_api, old_kw -> new_kw) included; commit NOT touched!
        self.assertEqual(len(fix_all.edit.text_edits), 2)
        self.assertFalse(fix_all.needs_confirmation)
        lsp_dict = fix_all.edit.to_lsp_dict()
        self.assertEqual(lsp_dict["documentChanges"][0]["textDocument"]["version"], 3)

    def test_stale_editor_version_returns_empty_plans(self) -> None:
        code = 'frappe.throw("Hi")\n'
        src, f = _make_finding("FR-UX-001", code, SourceSpan(0, 18), {"callee": "frappe.throw"})
        ctx = FixContext(finding=f, source=src, source_map=SourceMap(code), editor_version=3)
        planner = FixPlanner()
        self.assertEqual(planner.plan_for_finding(ctx, expected_version=99), ())


if __name__ == "__main__":
    unittest.main()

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
from frappe_engine.spans import SourceMap, SourceSpan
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
        # commands (1)
        "frappe.fix.export-bench-command",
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
    def test_exact_56_actions_registered_and_3_certified_fix_all(self) -> None:
        reg = FixRegistry.discover_builtin_providers()
        registered = {p.action_id for p in reg.all_providers()}
        self.assertEqual(len(registered), 56)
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

    def test_non_proven_prospective_status_escalates_needs_confirmation(self) -> None:
        from frappe_engine.diagnostics.prospective import ProspectiveProofResult, ProspectiveStatus

        class _TimedOutProspective:
            def verify_edit(self, *_args, **_kwargs) -> ProspectiveProofResult:
                return ProspectiveProofResult(
                    status=ProspectiveStatus.TIMED_OUT,
                    target_eliminated=False,
                    needs_confirmation=True,
                    reason="timed out",
                )

        code = "frappe.old_api(1)\n"
        src, f = _make_finding(
            "FR-API-002",
            code,
            SourceSpan(0, 17),
            {"callee": "frappe.old_api", "replacement": "frappe.new_api"},
        )
        ctx = FixContext(finding=f, source=src, source_map=SourceMap(code), editor_version=1)
        planner = FixPlanner()
        plans = {p.action_id: p for p in planner.plan_for_finding(ctx, prospective=_TimedOutProspective())}  # type: ignore[arg-type]
        plan = plans["frappe.fix.replace-compatible-api"]
        self.assertTrue(plan.needs_confirmation)
        assert plan.edit is not None
        self.assertTrue(plan.edit.needs_confirmation)

    def test_restrict_http_methods_handles_bare_whitelist_without_touching_earlier_function(self) -> None:
        code = (
            "@frappe.whitelist(allow_guest=True)\n"
            "def earlier_endpoint():\n"
            "    return 1\n\n"
            "@frappe.whitelist\n"
            "def mutating_endpoint():\n"
            "    frappe.db.set_value('Note', '1', 'title', 'x')\n"
        )
        fn_start = code.index("def mutating_endpoint")
        src, f = _make_finding(
            "FR-SEC-015",
            code,
            SourceSpan(fn_start, fn_start + len("def mutating_endpoint")),
            {"callee": "mutating_endpoint"},
        )
        ctx = FixContext(finding=f, source=src, source_map=SourceMap(code), editor_version=1)
        plans = {p.action_id: p for p in FixPlanner().plan_for_finding(ctx)}
        plan = plans["frappe.fix.restrict-http-methods"]
        assert plan.edit is not None
        edit = plan.edit.text_edits[0]
        # Must edit the bare @frappe.whitelist right above mutating_endpoint, NOT earlier_endpoint!
        self.assertGreater(edit.span.start, code.index("return 1"))
        patched = code[: edit.span.start] + edit.new_text + code[edit.span.end :]
        self.assertIn("@frappe.whitelist(methods=['POST'])\ndef mutating_endpoint():", patched)
        self.assertIn("@frappe.whitelist(allow_guest=True)\ndef earlier_endpoint():", patched)

    def test_workspace_edit_plan_encodes_spaces_and_windows_drive_uris(self) -> None:
        from frappe_engine.diagnostics.fixes.edits import (
            CreateFileOp,
            Utf16Position,
            Utf16Range,
            VersionedTextEdit,
            WorkspaceEditPlan,
        )

        plan_posix = WorkspaceEditPlan(
            create_files=(CreateFileOp(file_path="/tmp/my app/foo bar.py", content=""),),
            text_edits=(
                VersionedTextEdit(
                    file_path="/tmp/my app/foo bar.py",
                    version=1,
                    range_utf16=Utf16Range(Utf16Position(0, 0), Utf16Position(0, 0)),
                    span=SourceSpan(0, 0),
                    new_text="x = 1\n",
                ),
            ),
        )
        lsp_posix = plan_posix.to_lsp_dict()
        self.assertEqual(lsp_posix["documentChanges"][0]["uri"], "file:///tmp/my%20app/foo%20bar.py")
        self.assertEqual(lsp_posix["documentChanges"][1]["textDocument"]["uri"], "file:///tmp/my%20app/foo%20bar.py")

        plan_win = WorkspaceEditPlan(
            text_edits=(
                VersionedTextEdit(
                    file_path="C:\\Users\\My User\\app.py",
                    version=1,
                    range_utf16=Utf16Range(Utf16Position(0, 0), Utf16Position(0, 0)),
                    span=SourceSpan(0, 0),
                    new_text="x = 1\n",
                ),
            ),
        )
        lsp_win = plan_win.to_lsp_dict()
        self.assertEqual(lsp_win["documentChanges"][0]["textDocument"]["uri"], "file:///C:/Users/My%20User/app.py")


from dataclasses import replace as _fp_replace
from types import SimpleNamespace as _FpNS
import lsprotocol.types as _fp_lsp
from frappe_engine.diagnostics.context import ValidationRequest as _FpValReq
from frappe_engine.diagnostics.models import BranchState as _FpBranchState
from frappe_engine.diagnostics.prospective import ProspectiveProofResult as _FpProofRes, ProspectiveStatus as _FpProspStatus
from frappe_engine.diagnostics.service import ValidationService as _FpValSvc
from frappe_engine.registry import get_registry as _fp_get_registry
from frappe_lsp.code_actions import LspCodeActionProvider as _FpActionProv
from frappe_lsp.diagnostics import LspDiagnosticsController as _FpDiagCtrl
from tests._helpers import make_analysis_source as _fp_src, make_test_finding as _fp_finding


def _fp_apply_lsp_edits(text: str, edit: _fp_lsp.WorkspaceEdit) -> str:
    smap = SourceMap(text)
    edits: list[tuple[int, int, str]] = []
    if edit.document_changes:
        for ch in edit.document_changes:
            if isinstance(ch, _fp_lsp.TextDocumentEdit):
                for te in ch.edits:
                    s = smap.from_position(te.range.start.line, te.range.start.character)
                    e = smap.from_position(te.range.end.line, te.range.end.character)
                    edits.append((s, e, te.new_text))
    for s, e, new_txt in sorted(edits, key=lambda x: (x[0], x[1]), reverse=True):
        text = text[:s] + new_txt + text[e:]
    return text


class TestFixPlannerGuardsAndIntegration(unittest.TestCase):
    def test_planner_plan_fix_all_guards_non_clean_prospective_statuses(self) -> None:
        text = 'app_name = "my_app"\njenv = {"methods": []}\n'
        start = text.index("jenv")
        src = _fp_src("/hooks.py", text)
        finding = _fp_finding(
            src,
            "FR-HK-012",
            SourceSpan(start, start + 4),
            "Deprecated hook jenv",
            fields={"hook": "jenv", "replacement": "jinja"},
        )
        planner = FixPlanner()

        for bad_status in (
            _FpProspStatus.INCONCLUSIVE,
            _FpProspStatus.EXCEEDS_BOUNDS,
            _FpProspStatus.TIMED_OUT,
        ):
            fake_prospective = _FpNS(
                verify_edit=lambda *_a, _s=bad_status, **_kw: _FpProofRes(
                    status=_s,
                    target_eliminated=False,
                    needs_confirmation=True,
                    reason="unverified",
                )
            )
            plan = planner.plan_fix_all((finding,), src, prospective=fake_prospective)
            self.assertIsNotNone(plan)
            self.assertTrue(
                plan.needs_confirmation and plan.edit.needs_confirmation,
                f"plan_fix_all must require confirmation on {bad_status}",
            )

    def test_version_profile_withholds_api_and_hook_rules_when_clamped(self) -> None:
        svc = _FpValSvc()
        reg15 = _fp_get_registry(15)
        clamped_reg = _fp_replace(reg15, clamped=True)
        # Pick a removed Python method from v15 registry
        removed_api = next(iter(reg15.removed_py_methods.keys()))
        code = f"import frappe\n\ndef run():\n    {removed_api}()\n"
        src = _fp_src("/bench/apps/demo/demo/a.py", code, SourceLanguage.PYTHON)

        res_unclamped = svc.validate(_FpValReq(source=src, app_name="demo", rel_path="demo/a.py", registry=reg15))
        self.assertTrue(any(f.rule_id == "FR-API-001" for f in res_unclamped.findings))

        res_clamped = svc.validate(_FpValReq(source=src, app_name="demo", rel_path="demo/a.py", registry=clamped_reg))
        self.assertFalse(any(f.rule_id == "FR-API-001" for f in res_clamped.findings))
        self.assertTrue(
            any(
                b.ref.rule_id == "FR-API-001" and b.state is _FpBranchState.UNAVAILABLE
                for b in res_clamped.coverage.branches
            )
        )

    def test_real_validation_to_lsp_fix_all_replaces_deprecated_api(self) -> None:
        published: list[tuple[str, list[_fp_lsp.Diagnostic]]] = []
        controller = _FpDiagCtrl(publish_fn=lambda uri, _v, diags: published.append((uri, diags)))
        provider = _FpActionProv(controller=controller)
        reg = _fp_get_registry(15)
        # Use a removed Python API with concrete replaced_by in v15
        dep_api = None
        dep_repl = None
        for name, info in reg.removed_py_methods.items():
            repl = getattr(info, "replaced_by", None)
            if repl and name != repl:
                dep_api = name
                dep_repl = repl
                break
        assert dep_api and dep_repl

        code = f"import frappe\n\ndef run():\n    return {dep_api}('ToDo', 'T1')\n"
        uri = "file:///bench/apps/demo/demo/api_use.py"
        controller.validate_open_document_sync(
            uri=uri,
            fs_path="/bench/apps/demo/demo/api_use.py",
            text=code,
            version=1,
            app_name="demo",
            rel_path="demo/api_use.py",
            registry=reg,
        )
        ws_edit = provider.plan_fix_all(uri=uri, document_version=1)
        self.assertIsNotNone(ws_edit)
        updated = _fp_apply_lsp_edits(code, ws_edit)
        self.assertIn(dep_repl, updated)
        self.assertNotIn(dep_api, updated)

if __name__ == "__main__":
    unittest.main()

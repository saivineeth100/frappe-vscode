"""Unit tests for cross-file patch & install-app quick actions (Plan 05.3)."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from frappe_engine.diagnostics.context import ValidationRequest
from frappe_engine.diagnostics.fixes import ActionKind, FixContext, FixPlanner
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.spans import SourceMap
from frappe_engine.models import AnalysisSource, BufferRevision, SourceLanguage, digest_source_text
from frappe_engine.queries import SemanticQueryService
from frappe_engine.storage.sqlite_store import AppRow, SqliteStore


class TestCrossFileQuickActions(unittest.TestCase):
    def test_scaffold_patch_and_install_app_require_confirmation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = SqliteStore(pathlib.Path(tmp) / "cf.sqlite")
            try:
                store.upsert_app(AppRow("my_app", "my_app", "/b/apps/my_app", "custom", None, 0))
                qsvc = SemanticQueryService(store, index_complete=True)
                svc = ValidationService()
                planner = FixPlanner()

                # FR-PT-001 -> frappe.fix.scaffold-patch
                ptxt = "[post_model_sync]\nmy_app.patches.v1.fix_data\n"
                src_p = AnalysisSource(
                    "/b/apps/my_app/my_app/patches.txt",
                    "live_editor",
                    SourceLanguage.PATCHES,
                    ptxt,
                    BufferRevision(1, 1, 1, digest_source_text(ptxt)),
                    1,
                )
                res_p = svc.validate(ValidationRequest(source=src_p, app_name="my_app", rel_path="my_app/patches.txt", lookup=qsvc))
                pt1 = [f for f in res_p.findings if f.rule_id == "FR-PT-001"][0]
                ctx_p = FixContext(finding=pt1, source=src_p, source_map=SourceMap(ptxt), app_name="my_app", rel_path="my_app/patches.txt")
                plans_p = {p.action_id: p for p in planner.plan_for_finding(ctx_p)}
                scaffold = plans_p["frappe.fix.scaffold-patch"]
                self.assertTrue(scaffold.needs_confirmation)
                assert scaffold.edit is not None
                self.assertEqual(len(scaffold.edit.create_files), 1)
                self.assertTrue(scaffold.edit.create_files[0].file_path.endswith("my_app/patches/v1/fix_data.py"))
                self.assertIn("def execute():", scaffold.edit.create_files[0].content)

                # FR-DT-001 -> frappe.fix.install-app (command descriptor, needsConfirmation=True)
                py_code = "frappe.get_doc('Sales Invoice', 'SI-1')\n"
                src_py = AnalysisSource(
                    "/b/apps/my_app/my_app/a.py",
                    "live_editor",
                    SourceLanguage.PYTHON,
                    py_code,
                    BufferRevision(1, 1, 1, digest_source_text(py_code)),
                    1,
                )
                res_py = svc.validate(ValidationRequest(source=src_py, app_name="my_app", rel_path="my_app/a.py", lookup=qsvc))
                dt1 = [f for f in res_py.findings if f.rule_id == "FR-DT-001"][0]
                # Without site/candidate -> withheld (never guesses!)
                ctx_no_choice = FixContext(finding=dt1, source=src_py, source_map=SourceMap(py_code), app_name="my_app")
                self.assertNotIn("frappe.fix.install-app", {p.action_id for p in planner.plan_for_finding(ctx_no_choice)})
                self.assertNotIn("frappe.fix.replace-doctype", {p.action_id for p in planner.plan_for_finding(ctx_no_choice)})

                # With explicit site & target app -> confirmed command descriptor
                ctx_cmd = FixContext(
                    finding=dt1,
                    source=src_py,
                    source_map=SourceMap(py_code),
                    app_name="my_app",
                    site_name="dev.localhost",
                    candidate_choice="erpnext",
                )
                inst = {p.action_id: p for p in planner.plan_for_finding(ctx_cmd)}["frappe.fix.install-app"]
                self.assertEqual(inst.kind, ActionKind.COMMAND)
                self.assertTrue(inst.needs_confirmation)
                assert inst.command is not None
                self.assertEqual(inst.command.arguments["app"], "erpnext")
                self.assertEqual(inst.command.arguments["site"], "dev.localhost")
            finally:
                store.close()

    def test_scaffold_patch_rejects_traversal_and_existing_file_and_register_preserves_sections(self) -> None:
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
        from frappe_engine.spans import SourceSpan

        def _mk_finding(rule_id: str, branch_key: str, module: str, src: AnalysisSource) -> DiagnosticFinding:
            span = SourceSpan(0, 10)
            sid = CapturedSourceIdentity(
                src.canonical_path, "live_editor", src.language, SourceRole.ANY, src.revision.text_digest, src.revision, 1, 1
            )
            ev = Evidence(
                branch=BranchRef(rule_id, branch_key),
                kind=SubjectKind.PATCH_ENTRY,
                primary_span=span,
                subject_span=span,
                suppression_span=span,
                discriminator=module,
                proof_origin=ProofOrigin.EXACT,
                fields=(EvidenceField("module", module),),
            )
            return DiagnosticFinding(
                key=FindingKey(rule_id, sid, span, module),
                primary_span=span,
                severity=DiagnosticSeverity.ERROR,
                message="Patch finding",
                evidence=(ev,),
            )

        patches_txt_path = "/b/apps/my_app/my_app/patches.txt"
        existing_patch_path = "/b/apps/my_app/my_app/patches/v1/existing.py"
        existing_patches_txt = "[pre_model_sync]\nmy_app.patches.v1.a\n\n[post_model_sync]\nmy_app.patches.v1.b\n"

        class _StubLookup:
            def file_exists(self, path: str) -> bool:
                return path == existing_patch_path

            def get_file_text(self, path: str) -> str | None:
                if path == patches_txt_path:
                    return existing_patches_txt
                return None

        planner = FixPlanner()
        src_patches = AnalysisSource(
            patches_txt_path,
            "live_editor",
            SourceLanguage.PATCHES,
            existing_patches_txt,
            BufferRevision(1, 1, 1, digest_source_text(existing_patches_txt)),
            1,
        )

        # 1. Path traversal / slash in module_id -> rejected
        bad_finding = _mk_finding("FR-PT-001", "missing_module", "my_app.patches/../../evil", src_patches)
        ctx_bad = FixContext(finding=bad_finding, source=src_patches, source_map=SourceMap(existing_patches_txt), app_name="my_app", lookup=_StubLookup())
        self.assertNotIn("frappe.fix.scaffold-patch", {p.action_id for p in planner.plan_for_finding(ctx_bad)})

        # 2. Existing target file -> scaffold-patch must return None (never prepend into existing file)
        exist_finding = _mk_finding("FR-PT-001", "missing_module", "my_app.patches.v1.existing", src_patches)
        ctx_exist = FixContext(finding=exist_finding, source=src_patches, source_map=SourceMap(existing_patches_txt), app_name="my_app", lookup=_StubLookup())
        self.assertNotIn("frappe.fix.scaffold-patch", {p.action_id for p in planner.plan_for_finding(ctx_exist)})

        # 3. register-patch appends after [post_model_sync], NOT at line 0 before [pre_model_sync]
        py_code = "def execute():\n    pass\n"
        src_py = AnalysisSource(
            "/b/apps/my_app/my_app/patches/v1/new_patch.py",
            "live_editor",
            SourceLanguage.PYTHON,
            py_code,
            BufferRevision(1, 1, 1, digest_source_text(py_code)),
            1,
        )
        reg_finding = _mk_finding("FR-PT-003", "unregistered", "my_app.patches.v1.new_patch", src_py)
        ctx_reg = FixContext(finding=reg_finding, source=src_py, source_map=SourceMap(py_code), app_name="my_app", lookup=_StubLookup())
        reg_plan = {p.action_id: p for p in planner.plan_for_finding(ctx_reg)}["frappe.fix.register-patch"]
        assert reg_plan.edit is not None
        edit = reg_plan.edit.text_edits[0]
        self.assertGreater(edit.range_utf16.start.line, 0, "register-patch must not insert at line 0 before [pre_model_sync]")


if __name__ == "__main__":
    unittest.main()

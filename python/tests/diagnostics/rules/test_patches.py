"""Unit tests for FR-PT-001..004 patches rules (WP-R06)."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))

from frappe_engine.diagnostics.context import ValidationRequest
from frappe_engine.diagnostics.policy import HostDiagnosticConfig, RuleOverride
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.models import AnalysisSource, BufferRevision, SourceLanguage, digest_source_text
from frappe_engine.queries import SemanticQueryService
from frappe_engine.storage.sqlite_store import (
    AppRow,
    FileContribution,
    FileRow,
    PatchRow,
    SqliteStore,
    SymbolRow,
)


def _src(text: str, lang: SourceLanguage, path: str) -> AnalysisSource:
    return AnalysisSource(
        canonical_path=path,
        origin="live_editor",
        language=lang,
        text=text,
        revision=BufferRevision(1, 1, 1, digest_source_text(text)),
        source_generation=1,
    )


class TestPatchesRules(unittest.TestCase):
    def test_pt_001_002_004_on_patches_txt_and_pt_003_opt_in(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = SqliteStore(pathlib.Path(tmp) / "p.sqlite")
            try:
                store.upsert_app(AppRow("my_app", "my_app", "/b/apps/my_app", "custom", None, 0))
                fp = "/b/apps/my_app/my_app/patches/v1/ok.py"
                store.upsert_file_contribution(
                    FileContribution(
                        file=FileRow(fp, "my_app", "python", "my_app/patches/v1/ok.py", 1, 1, 1, 20, "d1"),
                        symbols=(
                            SymbolRow(fp, 0, "my_app.patches.v1.ok", "my_app.patches.v1.ok.execute", "execute", None, "function", 1, 2, "()", False, False),
                        ),
                    )
                )
                ptxt = "/b/apps/my_app/my_app/patches.txt"
                store.upsert_file_contribution(
                    FileContribution(
                        file=FileRow(ptxt, "my_app", "patches_txt", "my_app/patches.txt", 1, 2, 1, 30, "d2"),
                        patches=(PatchRow(ptxt, 0, "my_app", "post_model_sync", "my_app.patches.v1.ok", "my_app.patches.v1.ok", 2, False),),
                    )
                )
                qsvc = SemanticQueryService(store, index_complete=True)
                svc = ValidationService()

                text = (
                    "[bad_section]\n"
                    "[post_model_sync]\n"
                    "my_app.patches.v1.ok\n"
                    "my_app.patches.v1.ok\n"
                    "my_app.patches.v1.missing\n"
                )
                res = svc.validate(
                    ValidationRequest(
                        source=_src(text, SourceLanguage.PATCHES, ptxt),
                        app_name="my_app",
                        rel_path="my_app/patches.txt",
                        lookup=qsvc,
                    )
                )
                ids = {f.rule_id for f in res.findings}
                self.assertIn("FR-PT-001", ids)  # missing
                self.assertIn("FR-PT-002", ids)  # duplicate ok
                self.assertIn("FR-PT-004", ids)  # [bad_section]

                # FR-PT-003 (opt-in): unregistered patch module under patches/
                unreg = "def execute():\n    pass\n"
                opt_cfg = HostDiagnosticConfig(enabled=True, rules={"FR-PT-003": RuleOverride(enabled=True)})
                res3 = svc.validate(
                    ValidationRequest(
                        source=_src(unreg, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/patches/v1/unreg.py"),
                        app_name="my_app",
                        rel_path="my_app/patches/v1/unreg.py",
                        host_config=opt_cfg,
                        lookup=qsvc,
                    )
                )
                self.assertTrue(any(f.rule_id == "FR-PT-003" for f in res3.findings))
            finally:
                store.close()


    def test_category_fixture_file(self) -> None:
        from tests.diagnostics.rules._fixture_loader import load_category_fixture, run_fixture_case

        fixture = load_category_fixture("patches")
        for case in fixture["cases"]:
            with self.subTest(case=case["id"]):
                res = run_fixture_case(case)
                found = {f.rule_id for f in res.findings}
                for rule_id in case.get("expect_present", ()):
                    self.assertIn(rule_id, found, f"Expected {rule_id} in case {case['id']}; got {found}")
                for rule_id in case.get("expect_absent", ()):
                    self.assertNotIn(rule_id, found, f"Unexpected {rule_id} in case {case['id']}; got {found}")

if __name__ == "__main__":
    unittest.main()

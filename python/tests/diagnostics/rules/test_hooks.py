"""Unit tests for FR-HK-001..016 hooks & controller rules (WP-R02, F035)."""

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
    HookRow,
    SqliteStore,
    SymbolRow,
)


def _src(text: str, path: str) -> AnalysisSource:
    return AnalysisSource(
        canonical_path=path,
        origin="live_editor",
        language=SourceLanguage.PYTHON,
        text=text,
        revision=BufferRevision(1, 1, 1, digest_source_text(text)),
        source_generation=1,
    )


class TestHooksRules(unittest.TestCase):
    def test_hooks_rules_and_lifecycle_typo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = SqliteStore(pathlib.Path(tmp) / "hk.sqlite")
            try:
                store.upsert_app(AppRow("my_app", "my_app", "/b/apps/my_app", "custom", None, 0))
                store.upsert_app(AppRow("other_app", "other_app", "/b/apps/other_app", "custom", None, 1))
                fp = "/b/apps/my_app/my_app/handlers.py"
                store.upsert_file_contribution(
                    FileContribution(
                        file=FileRow(fp, "my_app", "python", "my_app/handlers.py", 1, 1, 1, 100, "h1"),
                        symbols=(
                            SymbolRow(fp, 0, "my_app.handlers", "my_app.handlers.bad_doc_ev", "bad_doc_ev", None, "function", 1, 2, "(doc)", False, False),
                            SymbolRow(fp, 1, "my_app.handlers", "my_app.handlers.bad_perm", "bad_perm", None, "function", 4, 5, "()", False, False),
                            SymbolRow(fp, 2, "my_app.handlers", "my_app.handlers.not_a_class", "not_a_class", None, "function", 7, 8, "()", False, False),
                            SymbolRow(fp, 3, "my_app.handlers", "my_app.handlers.not_wl", "not_wl", None, "function", 10, 11, "()", False, False),
                        ),
                    )
                )
                # Two apps overriding Sales Invoice -> FR-HK-008
                for idx, (app, hpath) in enumerate([
                    ("my_app", "/b/apps/my_app/my_app/hooks.py"),
                    ("other_app", "/b/apps/other_app/other_app/hooks.py"),
                ]):
                    store.upsert_file_contribution(
                        FileContribution(
                            file=FileRow(hpath, app, "hooks_py", f"{app}/hooks.py", 1, 10 + idx, 1, 50, f"hk{idx}"),
                            hooks=(HookRow(hpath, 0, "override_doctype_class", "Sales Invoice", None, f"{app}.SI", "class", 1, False),),
                        )
                    )

                qsvc = SemanticQueryService(store, index_complete=True)
                svc = ValidationService()
                opt_cfg = HostDiagnosticConfig(
                    enabled=True,
                    rules={
                        "FR-HK-010": RuleOverride(enabled=True),
                        "FR-HK-015": RuleOverride(enabled=True),
                        "FR-HK-016": RuleOverride(enabled=True),
                    },
                )
                hooks_code = (
                    'doc_events = {"ToDo": {"validate": "my_app.handlers.bad_doc_ev", "on_magic": "my_app.handlers.missing"}}\n'
                    'permission_query_conditions = {"ToDo": "my_app.handlers.bad_perm"}\n'
                    'has_permission = {"ToDo": "my_app.handlers.bad_perm"}\n'
                    'update_website_context = "my_app.handlers.bad_perm"\n'
                    'override_doctype_class = {"Sales Invoice": "my_app.handlers.not_a_class"}\n'
                    'override_whitelisted_methods = {"frappe.ping": "my_app.handlers.not_wl"}\n'
                    'scheduler_events = {"every_decade": ["my_app.handlers.bad_perm"]}\n'
                    'app_include_js = ["../escape.js"]\n'
                    'unknown_custom_hook_xyz = True\n'
                    'fixtures = compute_dynamic_fixtures()\n'
                )
                res = svc.validate(
                    ValidationRequest(
                        source=_src(hooks_code, "/b/apps/my_app/my_app/hooks.py"),
                        app_name="my_app",
                        rel_path="my_app/hooks.py",
                        host_config=opt_cfg,
                        lookup=qsvc,
                    )
                )
                ids = {f.rule_id for f in res.findings}
                expected = {
                    "FR-HK-001", "FR-HK-002", "FR-HK-003", "FR-HK-004", "FR-HK-005",
                    "FR-HK-006", "FR-HK-007", "FR-HK-008", "FR-HK-009", "FR-HK-010",
                    "FR-HK-011", "FR-HK-013", "FR-HK-014", "FR-HK-015",
                }
                self.assertTrue(expected.issubset(ids), msg=f"Missing: {expected - ids}")

                # FR-HK-016: controller lifecycle method typo
                ctrl_code = "class Order(Document):\n    def on_save(self):\n        pass\n"
                res_ctrl = svc.validate(
                    ValidationRequest(
                        source=_src(ctrl_code, "/b/apps/my_app/my_app/doctype/order/order.py"),
                        app_name="my_app",
                        rel_path="my_app/doctype/order/order.py",
                        host_config=opt_cfg,
                    )
                )
                self.assertTrue(any(f.rule_id == "FR-HK-016" for f in res_ctrl.findings))
            finally:
                store.close()


    def test_category_fixture_file(self) -> None:
        from tests.diagnostics.rules._fixture_loader import load_category_fixture, run_fixture_case

        fixture = load_category_fixture("hooks")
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

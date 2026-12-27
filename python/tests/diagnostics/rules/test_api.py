"""Unit tests for FR-API-001..007 API & callable target rules (WP-R03)."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))

from frappe_engine.diagnostics.context import ValidationRequest
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.models import AnalysisSource, BufferRevision, SourceLanguage, digest_source_text
from frappe_engine.queries import SemanticQueryService
from frappe_engine.storage.sqlite_store import (
    AppRow,
    FileContribution,
    FileRow,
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


class TestApiRules(unittest.TestCase):
    def test_api_004_005_006_007_callable_targets_and_required_args(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = SqliteStore(pathlib.Path(tmp) / "api.sqlite")
            try:
                store.upsert_app(AppRow("my_app", "my_app", "/b/apps/my_app", "custom", None, 0))
                fp = "/b/apps/my_app/my_app/api.py"
                store.upsert_file_contribution(
                    FileContribution(
                        file=FileRow(fp, "my_app", "python", "my_app/api.py", 1, 1, 1, 50, "a1"),
                        symbols=(
                            SymbolRow(fp, 0, "my_app.api", "my_app.api.internal_fn", "internal_fn", None, "function", 1, 2, "()", False, False),
                            SymbolRow(fp, 1, "my_app.api", "my_app.api.public_fn", "public_fn", None, "function", 4, 5, "()", True, False),
                        ),
                    )
                )
                qsvc = SemanticQueryService(store, index_complete=True)
                svc = ValidationService()

                py_code = (
                    "frappe.enqueue('my_app.api.missing_job')\n"
                    "frappe.get_attr('my_app.api.missing_attr')\n"
                    "frappe.db.get_single_value()\n"
                )
                res_py = svc.validate(
                    ValidationRequest(
                        source=_src(py_code, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/use.py"),
                        app_name="my_app",
                        rel_path="my_app/use.py",
                        lookup=qsvc,
                    )
                )
                ids_py = {f.rule_id for f in res_py.findings}
                self.assertTrue({"FR-API-004", "FR-API-006", "FR-API-007"}.issubset(ids_py))

                js_bad = "frappe.call({method: 'my_app.api.internal_fn'});\n"
                res_js = svc.validate(
                    ValidationRequest(
                        source=_src(js_bad, SourceLanguage.JAVASCRIPT, "/b/apps/my_app/my_app/c.js"),
                        app_name="my_app",
                        rel_path="my_app/c.js",
                        lookup=qsvc,
                    )
                )
                self.assertTrue(any(f.rule_id == "FR-API-005" for f in res_js.findings))

                js_ok = "frappe.call({method: 'my_app.api.public_fn'});\n"
                res_js_ok = svc.validate(
                    ValidationRequest(
                        source=_src(js_ok, SourceLanguage.JAVASCRIPT, "/b/apps/my_app/my_app/c.js"),
                        app_name="my_app",
                        rel_path="my_app/c.js",
                        lookup=qsvc,
                    )
                )
                self.assertFalse(any(f.rule_id == "FR-API-005" for f in res_js_ok.findings))
            finally:
                store.close()

    def test_api_007_respects_method_overloads(self) -> None:
        svc = ValidationService()
        cases = (
            ("get_doc_two_args", 'frappe.get_doc("ToDo", "TODO-0001")\n'),
            ("get_doc_single_doctype", 'frappe.get_doc("System Settings")\n'),
            ("get_doc_dict", 'frappe.get_doc({"doctype": "ToDo", "description": "hi"})\n'),
            ("get_doc_kwargs", 'frappe.get_doc(doctype="ToDo", description="hi")\n'),
            ("get_cached_doc_single_doctype", 'frappe.get_cached_doc("System Settings")\n'),
            ("get_cached_doc_kwargs", 'frappe.get_cached_doc(doctype="ToDo", name="TODO-0001")\n'),
        )
        for name, code in cases:
            with self.subTest(case=name):
                res = svc.validate(
                    ValidationRequest(
                        source=_src(code, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/use.py"),
                        app_name="my_app",
                        rel_path="my_app/use.py",
                    )
                )
                api007 = [f for f in res.findings if f.rule_id == "FR-API-007"]
                self.assertEqual(api007, [], f"Unexpected FR-API-007 for {name}: {api007}")

    def test_category_fixture_file(self) -> None:
        from tests.diagnostics.rules._fixture_loader import load_category_fixture, run_fixture_case

        fixture = load_category_fixture("api")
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

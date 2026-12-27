"""Unit tests for FR-CR-001..012 correctness rules (WP-R09)."""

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
    DocTypeRow,
    FileContribution,
    FileRow,
    SqliteStore,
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


class TestCorrectnessRules(unittest.TestCase):
    def test_cr_001_through_011_python_json_and_js(self) -> None:
        svc = ValidationService()
        py_code = (
            "GLOBAL_DOC = frappe.get_doc('ToDo', '1')\n"
            "def f(self):\n"
            "    frappe.cache().get('k')\n"
            "    for row in self.items:\n"
            "        self.items.remove(row)\n"
            "    d = {'a': 1, 'a': 2}\n"
            "    frappe.cache().flushall()\n"
            "    frappe.db = None\n"
            "    q.orderby(t.name, 'desc')\n"
            "    frappe.utils.data.getdate = my_fn\n"
            "    cd = frappe.get_cached_doc('Company', 'Acme')\n"
            "    cd.country = 'US'\n"
        )
        res = svc.validate(
            ValidationRequest(
                source=_src(py_code, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/cr.py"),
                app_name="my_app",
                rel_path="my_app/cr.py",
            )
        )
        ids = {f.rule_id for f in res.findings}
        self.assertTrue(
            {"FR-CR-001", "FR-CR-002", "FR-CR-003", "FR-CR-004", "FR-CR-005", "FR-CR-006", "FR-CR-007", "FR-CR-010", "FR-CR-011"}.issubset(ids),
            msg=f"Missing from {ids}",
        )

        # JSON duplicate key (FR-CR-004)
        res_j = svc.validate(
            ValidationRequest(source=_src('{"a": 1, "a": 2}', SourceLanguage.JSON, "/b/apps/my_app/my_app/x.json"))
        )
        self.assertTrue(any(f.rule_id == "FR-CR-004" for f in res_j.findings))

        # JS cur_frm (FR-CR-008) & debounce (FR-CR-009) & standalone child table JS (FR-CR-012)
        with tempfile.TemporaryDirectory() as tmp:
            store = SqliteStore(pathlib.Path(tmp) / "cr.sqlite")
            try:
                store.upsert_app(AppRow("my_app", "my_app", "/b/apps/my_app", "custom", None, 0))
                cp = "/b/apps/my_app/my_app/doctype/order_item/order_item.json"
                store.upsert_file_contribution(
                    FileContribution(
                        file=FileRow(cp, "my_app", "doctype_json", "my_app/doctype/order_item/order_item.json", 1, 1, 1, 50, "c1"),
                        doctypes=(DocTypeRow(cp, "Order Item", "my_app", "Core", False, True, False, False, "{}"),),
                    )
                )
                qsvc = SemanticQueryService(store, index_complete=True)
                js_code = (
                    "frappe.ui.form.on('Order Item', {\n"
                    "    refresh(frm) {\n"
                    "        cur_frm.reload_doc();\n"
                    "        const fn = frappe.utils.debounce(() => {}, 200);\n"
                    "    }\n"
                    "});\n"
                )
                res_js = svc.validate(
                    ValidationRequest(
                        source=_src(js_code, SourceLanguage.JAVASCRIPT, "/b/apps/my_app/my_app/doctype/order_item/order_item.js"),
                        app_name="my_app",
                        rel_path="my_app/doctype/order_item/order_item.js",
                        lookup=qsvc,
                    )
                )
                ids_js = {f.rule_id for f in res_js.findings}
                self.assertTrue({"FR-CR-008", "FR-CR-009", "FR-CR-012"}.issubset(ids_js))
            finally:
                store.close()


    def test_category_fixture_file(self) -> None:
        from tests.diagnostics.rules._fixture_loader import load_category_fixture, run_fixture_case

        fixture = load_category_fixture("correctness")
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

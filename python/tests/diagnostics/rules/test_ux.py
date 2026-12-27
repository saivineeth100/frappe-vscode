"""Unit tests for FR-UX-001..002 UX message rules (WP-R13)."""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))

from frappe_engine.diagnostics.context import ValidationRequest
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.models import AnalysisSource, BufferRevision, SourceLanguage, digest_source_text


def _val(code: str, lang: SourceLanguage):
    ext = "py" if lang is SourceLanguage.PYTHON else "js"
    src = AnalysisSource(
        canonical_path=f"/b/apps/my_app/my_app/u.{ext}",
        origin="live_editor",
        language=lang,
        text=code,
        revision=BufferRevision(1, 1, 1, digest_source_text(code)),
        source_generation=1,
    )
    return ValidationService().validate(ValidationRequest(source=src, app_name="my_app", rel_path=f"my_app/u.{ext}"))


class TestUxRules(unittest.TestCase):
    def test_ux_001_and_ux_002(self) -> None:
        py_bad = _val('frappe.throw("Invalid invoice")\n', SourceLanguage.PYTHON)
        self.assertTrue(any(f.rule_id == "FR-UX-001" for f in py_bad.findings))

        py_ok = _val('frappe.throw(_("Invalid invoice"))\n', SourceLanguage.PYTHON)
        self.assertFalse(any(f.rule_id == "FR-UX-001" for f in py_ok.findings))

        js_bad = _val('frappe.msgprint("Saved"); frm.add_custom_button("Create", () => {});\n', SourceLanguage.JAVASCRIPT)
        ids = {f.rule_id for f in js_bad.findings}
        self.assertTrue({"FR-UX-001", "FR-UX-002"}.issubset(ids))

        js_ok = _val('frappe.msgprint(__("Saved")); frm.add_custom_button(__("Create"), () => {});\n', SourceLanguage.JAVASCRIPT)
        self.assertEqual({f.rule_id for f in js_ok.findings} & {"FR-UX-001", "FR-UX-002"}, set())


    def test_category_fixture_file(self) -> None:
        from tests.diagnostics.rules._fixture_loader import load_category_fixture, run_fixture_case

        fixture = load_category_fixture("ux")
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

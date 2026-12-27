"""Unit tests for FR-PF-001 performance rule (WP-R05)."""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))

from frappe_engine.diagnostics.context import ValidationRequest
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.models import AnalysisSource, BufferRevision, SourceLanguage, digest_source_text


def _validate(code: str, path: str = "/b/apps/my_app/my_app/a.py"):
    src = AnalysisSource(
        canonical_path=path,
        origin="live_editor",
        language=SourceLanguage.PYTHON,
        text=code,
        revision=BufferRevision(1, 1, 1, digest_source_text(code)),
        source_generation=1,
    )
    return ValidationService().validate(ValidationRequest(source=src, app_name="my_app", rel_path="my_app/a.py"))


class TestPerformanceRules(unittest.TestCase):
    def test_fr_pf_001_flags_query_in_loop_and_allows_outside_loop(self) -> None:
        bad = "for name in names:\n    doc = frappe.get_doc('Sales Invoice', name)\n"
        res_bad = _validate(bad)
        self.assertTrue(any(f.rule_id == "FR-PF-001" for f in res_bad.findings))

        good = "docs = frappe.get_all('Sales Invoice', filters={'name': ['in', names]})\n"
        res_good = _validate(good)
        self.assertFalse(any(f.rule_id == "FR-PF-001" for f in res_good.findings))

    def test_fr_pf_001_excludes_get_all_and_tests(self) -> None:
        in_loop_get_all = "for name in names:\n    docs = frappe.get_all('Sales Invoice', filters={'name': name})\n"
        res_get_all = _validate(in_loop_get_all)
        self.assertFalse(any(f.rule_id == "FR-PF-001" for f in res_get_all.findings))

        in_test_code = "for name in names:\n    doc = frappe.get_doc('Sales Invoice', name)\n"
        src_test = AnalysisSource(
            canonical_path="/b/apps/my_app/my_app/test_a.py",
            origin="live_editor",
            language=SourceLanguage.PYTHON,
            text=in_test_code,
            revision=BufferRevision(1, 1, 1, digest_source_text(in_test_code)),
            source_generation=1,
        )
        res_test = ValidationService().validate(
            ValidationRequest(source=src_test, app_name="my_app", rel_path="my_app/test_a.py")
        )
        self.assertFalse(any(f.rule_id == "FR-PF-001" for f in res_test.findings))

    def test_fr_pf_001_skips_dict_get_doc_and_uses_callee_aware_message(self) -> None:
        dict_create = (
            "for item in items:\n"
            "    doc = frappe.get_doc({'doctype': 'ToDo', 'description': item})\n"
        )
        res_dict = _validate(dict_create)
        self.assertFalse(any(f.rule_id == "FR-PF-001" for f in res_dict.findings))

        set_val = "for name in names:\n    frappe.db.set_value('ToDo', name, 'status', 'Closed')\n"
        res_sv = _validate(set_val)
        sv_findings = [f for f in res_sv.findings if f.rule_id == "FR-PF-001"]
        self.assertEqual(len(sv_findings), 1)
        self.assertNotIn("frappe.get_all", sv_findings[0].message)

        get_list = "for owner in owners:\n    frappe.get_list('ToDo', filters={'owner': owner})\n"
        res_gl = _validate(get_list)
        gl_findings = [f for f in res_gl.findings if f.rule_id == "FR-PF-001"]
        self.assertEqual(len(gl_findings), 1)
        self.assertNotIn("frappe.get_all", gl_findings[0].message)


    def test_category_fixture_file(self) -> None:
        from tests.diagnostics.rules._fixture_loader import load_category_fixture, run_fixture_case

        fixture = load_category_fixture("performance")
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

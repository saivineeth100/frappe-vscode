"""Unit tests for FR-QL-001..006 quality rules (WP-R08)."""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))

from frappe_engine.diagnostics.context import ValidationRequest
from frappe_engine.diagnostics.policy import HostDiagnosticConfig, RuleOverride
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.models import AnalysisSource, BufferRevision, SourceLanguage, digest_source_text


def _val(code: str, lang: SourceLanguage = SourceLanguage.PYTHON, cfg: HostDiagnosticConfig | None = None):
    ext = "py" if lang is SourceLanguage.PYTHON else "js"
    src = AnalysisSource(
        canonical_path=f"/b/apps/my_app/my_app/x.{ext}",
        origin="live_editor",
        language=lang,
        text=code,
        revision=BufferRevision(1, 1, 1, digest_source_text(code)),
        source_generation=1,
    )
    return ValidationService().validate(ValidationRequest(source=src, app_name="my_app", rel_path=f"my_app/x.{ext}", host_config=cfg))


class TestQualityRules(unittest.TestCase):
    def test_ql_001_through_006(self) -> None:
        all_on = HostDiagnosticConfig(
            enabled=True,
            rules={f"FR-QL-00{i}": RuleOverride(enabled=True) for i in (1, 3, 4, 5, 6)},
        )
        py_code = (
            "def f(args):\n"
            "    doc = frappe.get_doc({'doctype': 'ToDo', 'name': '1'})\n"
            "    print(doc)\n"
            "    x = list(map(str, [1, 2]))\n"
            "    frappe.get_all('ToDo', debug=True)\n"
        )
        res = _val(py_code, SourceLanguage.PYTHON, all_on)
        ids = {f.rule_id for f in res.findings}
        self.assertTrue({"FR-QL-001", "FR-QL-003", "FR-QL-004", "FR-QL-005", "FR-QL-006"}.issubset(ids))

        js_res = _val("if (in_list(['a', 'b'], x)) {}\n", SourceLanguage.JAVASCRIPT)
        self.assertTrue(any(f.rule_id == "FR-QL-002" for f in js_res.findings))

        # Clean JS
        js_ok = _val("if (['a', 'b'].includes(x)) {}\n", SourceLanguage.JAVASCRIPT)
        self.assertFalse(any(f.rule_id == "FR-QL-002" for f in js_ok.findings))


    def test_category_fixture_file(self) -> None:
        from tests.diagnostics.rules._fixture_loader import load_category_fixture, run_fixture_case

        fixture = load_category_fixture("quality")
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

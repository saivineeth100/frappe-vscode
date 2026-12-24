"""Unit tests for FR-FX-001 fixtures rule (WP-R07)."""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))

from frappe_engine.diagnostics.context import ValidationRequest
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.models import AnalysisSource, BufferRevision, SourceLanguage, digest_source_text


def _validate_hooks(code: str):
    src = AnalysisSource(
        canonical_path="/b/apps/my_app/my_app/hooks.py",
        origin="live_editor",
        language=SourceLanguage.PYTHON,
        text=code,
        revision=BufferRevision(1, 1, 1, digest_source_text(code)),
        source_generation=1,
    )
    return ValidationService().validate(
        ValidationRequest(source=src, app_name="my_app", rel_path="my_app/hooks.py")
    )


class TestFixturesRules(unittest.TestCase):
    def test_fr_fx_001_flags_unfiltered_and_allows_filtered_fixtures(self) -> None:
        bad = 'fixtures = ["Custom Field", {"dt": "Property Setter"}]\n'
        res_bad = _validate_hooks(bad)
        fx = [f for f in res_bad.findings if f.rule_id == "FR-FX-001"]
        self.assertEqual(len(fx), 2)

        good = 'fixtures = [{"dt": "Custom Field", "filters": [["module", "=", "My App"]]}]\n'
        res_good = _validate_hooks(good)
        self.assertFalse(any(f.rule_id == "FR-FX-001" for f in res_good.findings))


    def test_category_fixture_file(self) -> None:
        from tests.diagnostics.rules._fixture_loader import load_category_fixture, run_fixture_case

        fixture = load_category_fixture("fixtures")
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

"""Unit tests for FR-TR-001..007 translation rules (WP-R11)."""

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
        canonical_path=f"/b/apps/my_app/my_app/t.{ext}",
        origin="live_editor",
        language=lang,
        text=code,
        revision=BufferRevision(1, 1, 1, digest_source_text(code)),
        source_generation=1,
    )
    return ValidationService().validate(ValidationRequest(source=src, app_name="my_app", rel_path=f"my_app/t.{ext}", host_config=cfg))


class TestTranslationRules(unittest.TestCase):
    def test_tr_001_through_007(self) -> None:
        cfg = HostDiagnosticConfig(enabled=True, rules={"FR-TR-002": RuleOverride(enabled=True)})
        py_code = (
            "a = _('')\n"
            "b = _('{0}')\n"
            "c = _(' Hello ')\n"
            "d = _(f'Hello {name}')\n"
            "e = _('Hello ' + name)\n"
            "f = _('Field {0} is required').format(df.label)\n"
        )
        res = _val(py_code, SourceLanguage.PYTHON, cfg)
        ids = {f.rule_id for f in res.findings}
        self.assertTrue({"FR-TR-001", "FR-TR-002", "FR-TR-003", "FR-TR-004", "FR-TR-006", "FR-TR-007"}.issubset(ids))

        js_res = _val("const msg = __(`Hello ${name}`);\n", SourceLanguage.JAVASCRIPT)
        self.assertTrue(any(f.rule_id == "FR-TR-005" for f in js_res.findings))

        # Clean translations
        clean = _val("msg = _('Hello {0}').format(name)\n")
        self.assertEqual({f.rule_id for f in clean.findings} & {f"FR-TR-00{i}" for i in range(1, 8)}, set())


    def test_category_fixture_file(self) -> None:
        from tests.diagnostics.rules._fixture_loader import load_category_fixture, run_fixture_case

        fixture = load_category_fixture("translations")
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

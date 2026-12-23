"""Unit tests for FR-RP-001..002 report rules (WP-R12)."""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))

from frappe_engine.diagnostics.context import ValidationRequest
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.models import AnalysisSource, BufferRevision, SourceLanguage, digest_source_text


def _val(code: str, lang: SourceLanguage, rel_path: str):
    src = AnalysisSource(
        canonical_path=f"/b/apps/my_app/{rel_path}",
        origin="live_editor",
        language=lang,
        text=code,
        revision=BufferRevision(1, 1, 1, digest_source_text(code)),
        source_generation=1,
    )
    return ValidationService().validate(ValidationRequest(source=src, app_name="my_app", rel_path=rel_path))


class TestReportRules(unittest.TestCase):
    def test_rp_001_and_rp_002_python_and_js(self) -> None:
        py = 'columns = [{"label": "Customer", "options": _("Customer")}]\n'
        res = _val(py, SourceLanguage.PYTHON, "my_app/accounts/report/sales/sales.py")
        ids = {f.rule_id for f in res.findings}
        self.assertTrue({"FR-RP-001", "FR-RP-002"}.issubset(ids))

        js = 'filters: [{label: "Company", options: __("Company")}]\n'
        res_js = _val(js, SourceLanguage.JAVASCRIPT, "my_app/accounts/report/sales/sales.js")
        ids_js = {f.rule_id for f in res_js.findings}
        self.assertTrue({"FR-RP-001", "FR-RP-002"}.issubset(ids_js))

        # Non-report file is NOT applicable
        non_rep = _val(py, SourceLanguage.PYTHON, "my_app/utils.py")
        self.assertEqual({f.rule_id for f in non_rep.findings} & {"FR-RP-001", "FR-RP-002"}, set())


if __name__ == "__main__":
    unittest.main()

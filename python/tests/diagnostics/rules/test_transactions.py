"""Unit tests for FR-TX-001..004 transaction rules (WP-R04)."""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))

from frappe_engine.diagnostics.context import ValidationRequest
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.models import AnalysisSource, BufferRevision, SourceLanguage, digest_source_text


def _validate(code: str, rel_path: str = "my_app/doctype/order/order.py"):
    src = AnalysisSource(
        canonical_path=f"/b/apps/my_app/{rel_path}",
        origin="live_editor",
        language=SourceLanguage.PYTHON,
        text=code,
        revision=BufferRevision(1, 1, 1, digest_source_text(code)),
        source_generation=1,
    )
    return ValidationService().validate(
        ValidationRequest(source=src, app_name="my_app", rel_path=rel_path)
    )


class TestTransactionRules(unittest.TestCase):
    def test_tx_001_002_003_004_positive_and_negative_guards(self) -> None:
        bad = (
            "class Order(Document):\n"
            "    def on_update(self):\n"
            "        self.status = 'Done'\n"
            "        frappe.db.commit()\n"
            "        frappe.enqueue('my_app.jobs.run')\n"
            "        requests.post('https://example.com')\n"
        )
        res = _validate(bad)
        ids = {f.rule_id for f in res.findings}
        self.assertTrue({"FR-TX-001", "FR-TX-002", "FR-TX-003", "FR-TX-004"}.issubset(ids))

        # Patch file is excluded from FR-TX-001 (NOT_PATCH_DEMO)
        res_patch = _validate("def execute():\n    frappe.db.commit()\n", rel_path="my_app/patches/p1.py")
        self.assertFalse(any(f.rule_id == "FR-TX-001" for f in res_patch.findings))

        # Safe patterns pass cleanly
        good = (
            "class Order(Document):\n"
            "    def validate(self):\n"
            "        self.status = 'Ready'\n"
            "    def on_update(self):\n"
            "        frappe.enqueue('my_app.jobs.run', enqueue_after_commit=True)\n"
            "        frappe.publish_realtime('ev', after_commit=True)\n"
        )
        res_good = _validate(good)
        self.assertEqual({f.rule_id for f in res_good.findings} & {"FR-TX-001", "FR-TX-002", "FR-TX-003", "FR-TX-004"}, set())


    def test_category_fixture_file(self) -> None:
        from tests.diagnostics.rules._fixture_loader import load_category_fixture, run_fixture_case

        fixture = load_category_fixture("transactions")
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

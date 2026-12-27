"""Unit tests for FR-DT-001..007 DocType & field rules (WP-R01)."""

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
    FieldRow,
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


class TestDocTypeRules(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.store = SqliteStore(pathlib.Path(self._tmp.name) / "dt.sqlite")
        self.store.upsert_app(AppRow("my_app", "my_app", "/b/apps/my_app", "custom", None, 0))
        # Regular non-submittable DocType: Customer
        p_cust = "/b/apps/my_app/my_app/doctype/customer/customer.json"
        self.store.upsert_file_contribution(
            FileContribution(
                file=FileRow(p_cust, "my_app", "doctype_json", "my_app/doctype/customer/customer.json", 1, 1, 1, 100, "c1"),
                doctypes=(DocTypeRow(p_cust, "Customer", "my_app", "Selling", False, False, False, False, "{}"),),
                fields=(FieldRow(p_cust, "Customer", 0, "customer_name", "Data", "Name", None, True, None),),
            )
        )
        # Single DocType: System Settings
        p_sys = "/b/apps/my_app/my_app/doctype/system_settings/system_settings.json"
        self.store.upsert_file_contribution(
            FileContribution(
                file=FileRow(p_sys, "my_app", "doctype_json", "my_app/doctype/system_settings/system_settings.json", 1, 2, 1, 100, "s1"),
                doctypes=(DocTypeRow(p_sys, "System Settings", "my_app", "Core", True, False, False, False, "{}"),),
                fields=(FieldRow(p_sys, "System Settings", 0, "country", "Data", "Country", None, False, None),),
            )
        )
        self.qsvc = SemanticQueryService(self.store, index_complete=True)
        self.svc = ValidationService()

    def tearDown(self) -> None:
        self.store.close()
        self._tmp.cleanup()

    def test_dt_001_002_004_006_python_and_pola_single_write_routing(self) -> None:
        code = (
            "frappe.get_doc('Ghost DocType', '1')\n"
            "frappe.db.get_value('Customer', 'C1', 'no_such_field')\n"
            "frappe.get_all('System Settings')\n"
            "frappe.db.get_single_value('Customer', 'customer_name')\n"
            "frappe.db.set_value('System Settings', 'System Settings', 'country', 'IN')\n"
            "frappe.db.set_single_value('Customer', 'customer_name', 'Acme')\n"
        )
        res = self.svc.validate(
            ValidationRequest(
                source=_src(code, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/a.py"),
                app_name="my_app",
                rel_path="my_app/a.py",
                lookup=self.qsvc,
            )
        )
        ids = {f.rule_id for f in res.findings}
        self.assertTrue({"FR-DT-001", "FR-DT-002", "FR-DT-004", "FR-DT-006"}.issubset(ids))
        # PoLA check: BOTH set_value on Single AND set_single_value on Regular route under FR-DT-006!
        dt006 = [f for f in res.findings if f.rule_id == "FR-DT-006"]
        self.assertEqual(len(dt006), 2)

    def test_dt_003_json_relations_and_dt_005_submit_hook(self) -> None:
        bad_json = (
            '{"doctype": "DocType", "name": "Order", "fields": ['
            '{"fieldname": "bad_link", "fieldtype": "Link", "options": "MissingDT"},'
            '{"fieldname": "bad_table", "fieldtype": "Table", "options": "Customer"},'
            '{"fieldname": "bad_fetch", "fieldtype": "Data", "fetch_from": "missing_link.foo"}'
            "]}"
        )
        res_j = self.svc.validate(
            ValidationRequest(
                source=_src(bad_json, SourceLanguage.JSON, "/b/apps/my_app/my_app/doctype/order/order.json"),
                app_name="my_app",
                lookup=self.qsvc,
            )
        )
        dt003 = [f for f in res_j.findings if f.rule_id == "FR-DT-003"]
        self.assertEqual(len(dt003), 3)

        hooks_code = 'doc_events = {"Customer": {"on_submit": "my_app.ev.sub"}}\n'
        res_h = self.svc.validate(
            ValidationRequest(
                source=_src(hooks_code, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/hooks.py"),
                app_name="my_app",
                rel_path="my_app/hooks.py",
                lookup=self.qsvc,
            )
        )
        self.assertTrue(any(f.rule_id == "FR-DT-005" for f in res_h.findings))

    def test_dt_002_excludes_test_files(self) -> None:
        py_code = "frappe.db.get_value('Customer', 'C1', 'missing_field')\n"
        res_test = self.svc.validate(
            ValidationRequest(
                source=_src(py_code, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/test_customer.py"),
                app_name="my_app",
                rel_path="my_app/test_customer.py",
                lookup=self.qsvc,
            )
        )
        self.assertFalse(any(f.rule_id == "FR-DT-002" for f in res_test.findings))

        res_prod = self.svc.validate(
            ValidationRequest(
                source=_src(py_code, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/customer.py"),
                app_name="my_app",
                rel_path="my_app/customer.py",
                lookup=self.qsvc,
            )
        )
        self.assertTrue(any(f.rule_id == "FR-DT-002" for f in res_prod.findings))

    def test_dt_001_excludes_tests_and_versioned_builtin_tables(self) -> None:
        from frappe_engine.registry.resolver import build_registry
        from frappe_engine.registry.types import VersionDelta

        # Test files are excluded for FR-DT-001.
        test_code = "frappe.db.get_value('NonExistentDT', 'X1', 'name')\n"
        res_test = self.svc.validate(
            ValidationRequest(
                source=_src(test_code, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/test_customer.py"),
                app_name="my_app",
                rel_path="my_app/test_customer.py",
                lookup=self.qsvc,
            )
        )
        self.assertFalse(any(f.rule_id == "FR-DT-001" for f in res_test.findings))

        # Baseline built-in SQL tables (Series, Sessions, Singles) are allowed in prod.
        builtin_code = (
            "frappe.db.get_value('Singles', 'System Settings', 'value')\n"
            "frappe.db.delete('Sessions', {'user': 'Guest'})\n"
            "frappe.db.get_value('Series', 'INV-', 'current')\n"
        )
        res_builtin = self.svc.validate(
            ValidationRequest(
                source=_src(builtin_code, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/sessions.py"),
                app_name="my_app",
                rel_path="my_app/sessions.py",
                lookup=self.qsvc,
            )
        )
        self.assertFalse(any(f.rule_id == "FR-DT-001" for f in res_builtin.findings))

        # Historical patches are NOT skipped.
        patch_code = "frappe.db.get_value('OldRemovedDT', 'X1', 'name')\n"
        res_patch = self.svc.validate(
            ValidationRequest(
                source=_src(patch_code, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/patches/v10_0/fix.py"),
                app_name="my_app",
                rel_path="my_app/patches/v10_0/fix.py",
                lookup=self.qsvc,
            )
        )
        self.assertTrue(any(f.rule_id == "FR-DT-001" for f in res_patch.findings))

        # Version delta can add/remove built-in tables per Frappe version.
        delta = VersionDelta(
            from_version=16,
            to_version=17,
            builtin_tables_add=frozenset({"CustomInternal"}),
            builtin_tables_remove=frozenset({"Singles"}),
        )
        reg_v17 = build_registry("17.0.0", deltas=(delta,), baseline_version=16)
        self.assertIn("CustomInternal", reg_v17.builtin_tables)
        self.assertNotIn("Singles", reg_v17.builtin_tables)


    def test_category_fixture_file(self) -> None:
        from tests.diagnostics.rules._fixture_loader import load_category_fixture, run_fixture_case

        fixture = load_category_fixture("doctype")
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

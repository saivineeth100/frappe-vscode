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


    def test_dt_002_runtime_fields_per_field_spans_child_tables_and_dt_008(self) -> None:
        import json

        # Seed File DocType with controller runtime_fields (content, decode)
        p_file_json = "/b/apps/my_app/my_app/doctype/file/file.json"
        p_file_py = "/b/apps/my_app/my_app/doctype/file/file.py"
        self.store.upsert_file_contribution(
            FileContribution(
                file=FileRow(p_file_json, "my_app", "doctype_json", "my_app/doctype/file/file.json", 1, 3, 1, 100, "f1"),
                doctypes=(DocTypeRow(p_file_json, "File", "my_app", "Core", False, False, False, False, "{}"),),
                fields=(FieldRow(p_file_json, "File", 0, "file_name", "Data", "File Name", None, False, None),),
            )
        )
        self.store.upsert_file_contribution(
            FileContribution(
                file=FileRow(p_file_py, "my_app", "python", "my_app/doctype/file/file.py", 1, 4, 1, 100, "fp1"),
                symbols=(
                    SymbolRow(
                        p_file_py,
                        0,
                        "my_app.doctype.file.file",
                        "my_app.doctype.file.file.File",
                        "File",
                        None,
                        "class",
                        1,
                        20,
                        None,
                        False,
                        False,
                        json.dumps({"runtime_fields": [{"n": "content", "s": "init_self_get", "l": 5}, {"n": "decode", "s": "init_self_get", "l": 6}]}),
                    ),
                ),
            )
        )
        # Seed Sales Invoice + Sales Invoice Item
        p_si = "/b/apps/my_app/my_app/doctype/sales_invoice/sales_invoice.json"
        p_sii = "/b/apps/my_app/my_app/doctype/sales_invoice_item/sales_invoice_item.json"
        self.store.upsert_file_contribution(
            FileContribution(
                file=FileRow(p_si, "my_app", "doctype_json", "my_app/doctype/sales_invoice/sales_invoice.json", 1, 5, 1, 100, "si1"),
                doctypes=(DocTypeRow(p_si, "Sales Invoice", "my_app", "Accounts", False, False, True, False, "{}"),),
                fields=(
                    FieldRow(p_si, "Sales Invoice", 0, "section_break_1", "Section Break", "Sec", None, False, None),
                    FieldRow(p_si, "Sales Invoice", 1, "items", "Table", "Items", "Sales Invoice Item", False, None),
                ),
            )
        )
        self.store.upsert_file_contribution(
            FileContribution(
                file=FileRow(p_sii, "my_app", "doctype_json", "my_app/doctype/sales_invoice_item/sales_invoice_item.json", 1, 6, 1, 100, "sii1"),
                doctypes=(DocTypeRow(p_sii, "Sales Invoice Item", "my_app", "Accounts", False, True, False, False, "{}"),),
                fields=(FieldRow(p_sii, "Sales Invoice Item", 0, "item_code", "Data", "Item", None, True, None),),
            )
        )

        # 1. Dict-doc with runtime fields (content, decode) -> zero FR-DT-002 / FR-DT-008
        ok_code = (
            "file = frappe.get_doc(\n"
            "    {\n"
            '        "doctype": "File",\n'
            '        "file_name": "a.txt",\n'
            '        "content": data,\n'
            '        "decode": True,\n'
            "    }\n"
            ")\n"
        )
        res_ok = self.svc.validate(
            ValidationRequest(
                source=_src(ok_code, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/client.py"),
                app_name="my_app",
                rel_path="my_app/client.py",
                lookup=self.qsvc,
            )
        )
        self.assertFalse(any(f.rule_id in ("FR-DT-002", "FR-DT-008") for f in res_ok.findings), f"Unexpected: {res_ok.findings}")

        # 2. Dict-doc with typo_key -> FR-DT-002 underlined ONLY on "typo_key" (line 4, 0-based line 3)
        typo_code = (
            "frappe.get_doc(\n"
            "    {\n"
            '        "doctype": "File",\n'
            '        "typo_key": 1,\n'
            "    }\n"
            ")\n"
        )
        res_typo = self.svc.validate(
            ValidationRequest(
                source=_src(typo_code, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/client.py"),
                app_name="my_app",
                rel_path="my_app/client.py",
                lookup=self.qsvc,
            )
        )
        dt002 = [f for f in res_typo.findings if f.rule_id == "FR-DT-002"]
        self.assertEqual(len(dt002), 1)
        # Verify span covers only `"typo_key"`, NOT the multi-line call!
        slice_txt = typo_code[dt002[0].primary_span.start : dt002[0].primary_span.end]
        self.assertEqual(slice_txt, '"typo_key"')

        # 3. Runtime field used in SQL/ORM query -> FR-DT-008 only (NOT FR-DT-002)
        q_code = 'frappe.db.get_value("File", "F1", "content")\n'
        res_q = self.svc.validate(
            ValidationRequest(
                source=_src(q_code, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/client.py"),
                app_name="my_app",
                rel_path="my_app/client.py",
                lookup=self.qsvc,
            )
        )
        q_dt008 = [f for f in res_q.findings if f.rule_id in ("FR-DT-002", "FR-DT-008")]
        self.assertEqual([f.rule_id for f in q_dt008], ["FR-DT-008"])
        self.assertEqual(q_code[q_dt008[0].primary_span.start : q_dt008[0].primary_span.end], '"content"')

        # 4. Non-DB fieldtypes (Section Break, Table) in ORM query -> FR-DT-008 only
        ndb_code = 'frappe.get_all("Sales Invoice", fields=["section_break_1", "items"])\n'
        res_ndb = self.svc.validate(
            ValidationRequest(
                source=_src(ndb_code, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/client.py"),
                app_name="my_app",
                rel_path="my_app/client.py",
                lookup=self.qsvc,
            )
        )
        dt008 = [f for f in res_ndb.findings if f.rule_id == "FR-DT-008"]
        self.assertEqual(len(dt008), 2)
        self.assertFalse(any(f.rule_id == "FR-DT-002" for f in res_ndb.findings))

        # 5. Nested child row dict in frappe.get_doc({...}) validates against child DocType schema
        child_code = (
            'frappe.get_doc({\n'
            '    "doctype": "Sales Invoice",\n'
            '    "items": [{"item_code": "A", "typo_child": 1}],\n'
            '})\n'
        )
        res_child = self.svc.validate(
            ValidationRequest(
                source=_src(child_code, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/client.py"),
                app_name="my_app",
                rel_path="my_app/client.py",
                lookup=self.qsvc,
            )
        )
        child_dt002 = [f for f in res_child.findings if f.rule_id == "FR-DT-002"]
        self.assertEqual(len(child_dt002), 1)
        self.assertEqual(
            child_code[child_dt002[0].primary_span.start : child_dt002[0].primary_span.end],
            '"typo_child"',
        )

    def test_share_get_shared_filters_do_not_validate_against_target_doctype(self) -> None:
        code = 'frappe.share.get_shared("Customer", filters=[["share_name", "=", "C-1"]], rights=["read"], user="a@b.com")\n'
        res = self.svc.validate(
            ValidationRequest(
                source=_src(code, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/file.py"),
                app_name="my_app",
                rel_path="my_app/file.py",
                lookup=self.qsvc,
            )
        )
        self.assertFalse(any(f.rule_id == "FR-DT-002" for f in res.findings))

    def test_dt003_allows_fetch_from_dynamic_link_and_still_flags_data_field(self) -> None:
        schema = (
            '{"doctype": "DocType", "name": "Activity Log", "fields": ['
            '{"fieldname": "reference_doctype", "fieldtype": "Link", "options": "Customer"},'
            '{"fieldname": "reference_name", "fieldtype": "Dynamic Link", "options": "reference_doctype"},'
            '{"fieldname": "reference_owner", "fieldtype": "Read Only", "fetch_from": "reference_name.owner"},'
            '{"fieldname": "plain", "fieldtype": "Data"},'
            '{"fieldname": "bad_fetch", "fieldtype": "Read Only", "fetch_from": "plain.owner"}'
            ']}'
        )
        res = self.svc.validate(
            ValidationRequest(
                source=_src(schema, SourceLanguage.JSON, "/b/apps/my_app/my_app/doctype/activity_log/activity_log.json"),
                app_name="my_app",
                rel_path="my_app/doctype/activity_log/activity_log.json",
                lookup=self.qsvc,
            )
        )
        dt003 = [f for f in res.findings if f.rule_id == "FR-DT-003"]
        self.assertEqual(len(dt003), 1)
        self.assertIn("bad_fetch", dt003[0].message)

    def test_dt003_allows_dynamic_link_to_select_field_and_flags_data_field(self) -> None:
        schema = (
            '{"doctype": "DocType", "name": "Desktop Icon", "fields": ['
            '{"fieldname": "link_type", "fieldtype": "Select", "options": "Workspace Sidebar\\nExternal"},'
            '{"fieldname": "link_to", "fieldtype": "Dynamic Link", "options": "link_type"},'
            '{"fieldname": "bad_ref", "fieldtype": "Data"},'
            '{"fieldname": "bad_dyn", "fieldtype": "Dynamic Link", "options": "bad_ref"}'
            ']}'
        )
        res = self.svc.validate(
            ValidationRequest(
                source=_src(schema, SourceLanguage.JSON, "/b/apps/my_app/my_app/doctype/desktop_icon/desktop_icon.json"),
                app_name="my_app",
                rel_path="my_app/doctype/desktop_icon/desktop_icon.json",
                lookup=self.qsvc,
            )
        )
        dt003 = [f for f in res.findings if f.rule_id == "FR-DT-003"]
        self.assertEqual(len(dt003), 1)
        self.assertIn("bad_dyn", dt003[0].message)

    def test_dt003_ignores_empty_dot_fetch_from_placeholder_and_flags_partial(self) -> None:
        schema = (
            '{"doctype": "DocType", "name": "Form Tour", "fields": ['
            '{"fieldname": "list_name", "fieldtype": "Select", "options": "List\\nReport", "fetch_from": "."},'
            '{"fieldname": "dashboard_name", "fieldtype": "Link", "options": "Customer", "fetch_from": " . "},'
            '{"fieldname": "bad_leading", "fieldtype": "Data", "fetch_from": ".customer_name"},'
            '{"fieldname": "bad_trailing", "fieldtype": "Data", "fetch_from": "dashboard_name."}'
            ']}'
        )
        res = self.svc.validate(
            ValidationRequest(
                source=_src(schema, SourceLanguage.JSON, "/b/apps/my_app/my_app/doctype/form_tour/form_tour.json"),
                app_name="my_app",
                rel_path="my_app/doctype/form_tour/form_tour.json",
                lookup=self.qsvc,
            )
        )
        dt003 = [f for f in res.findings if f.rule_id == "FR-DT-003"]
        self.assertEqual(len(dt003), 2)
        msgs = "\n".join(f.message for f in dt003)
        self.assertIn("bad_leading", msgs)
        self.assertIn("bad_trailing", msgs)
        self.assertNotIn("list_name", msgs)
        self.assertNotIn("dashboard_name", msgs)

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

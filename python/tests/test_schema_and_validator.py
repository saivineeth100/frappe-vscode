"""Tests for effective schema merging, token compression, and deterministic validation rules."""

from __future__ import annotations

import json
import os
import pathlib
import sys
import tempfile
import unittest

PYTHON_DIR = pathlib.Path(__file__).resolve().parent.parent
BUNDLED_LIBS_DIR = PYTHON_DIR.parent / "bundled" / "libs"

if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))
if BUNDLED_LIBS_DIR.is_dir() and str(BUNDLED_LIBS_DIR) not in sys.path:
    sys.path.append(str(BUNDLED_LIBS_DIR))

from frappe_engine import (  # pylint: disable=import-error,wrong-import-position
    FrappeEngine,
    SchemaMerger,
    compress_doctype_schema,
)
from frappe_engine.diagnostics.context import ValidationRequest  # pylint: disable=import-error,wrong-import-position
from frappe_engine.diagnostics.engine_lookup import EngineLookupAdapter  # pylint: disable=import-error,wrong-import-position
from frappe_engine.diagnostics.policy import HostDiagnosticConfig  # pylint: disable=import-error,wrong-import-position
from frappe_engine.diagnostics.service import ValidationService  # pylint: disable=import-error,wrong-import-position
from frappe_engine.models import (  # pylint: disable=import-error,wrong-import-position
    AnalysisSource,
    DiskRevision,
    SnippetRevision,
    SourceLanguage,
    digest_source_text,
)
from frappe_engine.security import is_sensitive_path  # pylint: disable=import-error,wrong-import-position
from frappe_lsp.diagnostic_mapping import classify_language, classify_source_role  # pylint: disable=import-error,wrong-import-position


class _ServiceValidator:
    """Test helper delegating to canonical C08 ValidationService + C07 EngineLookupAdapter."""

    def __init__(self, engine: FrappeEngine, host_config: HostDiagnosticConfig | None = None) -> None:
        self._engine = engine
        self._service = ValidationService()
        self._host_config = host_config

    def validate_snippet(self, code: str, language: str, file_path: str | None = None):
        snap = self._engine.get_snapshot()
        lang = SourceLanguage(language)
        app_name = self._engine.get_app_for_path(file_path) if file_path else None
        app_root = snap.discovery.app_paths.get(app_name) if app_name else None
        rel_path = None
        if file_path and app_root:
            try:
                rel_path = os.path.relpath(file_path, app_root).replace(os.sep, "/")
            except ValueError:
                rel_path = None
        if rel_path is None:
            rel_path = "snippet.js" if lang is SourceLanguage.JAVASCRIPT else "snippet.py"
        src = AnalysisSource(
            canonical_path=file_path,
            origin="snippet",
            language=lang,
            text=code,
            revision=SnippetRevision("test", digest_source_text(code)),
            source_generation=0,
        )
        return self._service.validate(
            ValidationRequest(
                source=src,
                app_name=app_name,
                app_root=app_root,
                rel_path=rel_path,
                source_role=classify_source_role(rel_path, lang, app_name=app_name),
                host_config=self._host_config,
                installed_apps=tuple(snap.discovery.app_order or ()),
                all_bench_apps=tuple(snap.discovery.app_order or ()),
                registry=self._engine.get_registry(),
                py_version=snap.discovery.python_version,
                lookup=EngineLookupAdapter(self._engine),
            )
        ).findings

    def validate_file(self, file_path: str):
        snap = self._engine.get_snapshot()
        text, _ = self._engine.get_text(file_path)
        lang = classify_language(file_path) or SourceLanguage.PYTHON
        app_name = self._engine.get_app_for_path(file_path)
        app_root = snap.discovery.app_paths.get(app_name) if app_name else None
        rel_path = None
        if app_root:
            try:
                rel_path = os.path.relpath(file_path, app_root).replace(os.sep, "/")
            except ValueError:
                rel_path = os.path.basename(file_path)
        else:
            rel_path = os.path.basename(file_path)
        digest = digest_source_text(text)
        src = AnalysisSource(
            canonical_path=file_path,
            origin="disk",
            language=lang,
            text=text,
            revision=DiskRevision(file_path, 0, 0, 0, len(text.encode("utf-8")), digest, digest),
            source_generation=0,
        )
        return self._service.validate(
            ValidationRequest(
                source=src,
                app_name=app_name,
                app_root=app_root,
                rel_path=rel_path,
                source_role=classify_source_role(rel_path, lang, app_name=app_name),
                host_config=self._host_config,
                installed_apps=tuple(snap.discovery.app_order or ()),
                all_bench_apps=tuple(snap.discovery.app_order or ()),
                registry=self._engine.get_registry(),
                py_version=snap.discovery.python_version,
                lookup=EngineLookupAdapter(self._engine),
            )
        ).findings


def _write(path: pathlib.Path, content: str) -> pathlib.Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


class TestSchemaAndValidator(unittest.TestCase):
    """Verify schema merging, >=75% token compression, validation rules, and false-positive guards."""

    def test_sales_invoice_compression_exceeds_75_percent(self) -> None:
        raw_fields = []
        for idx in range(130):
            if idx % 10 == 0:
                raw_fields.append(
                    {
                        "fieldname": f"section_break_{idx}",
                        "fieldtype": "Section Break",
                        "label": f"Section {idx}",
                        "idx": idx,
                        "print_hide": 0,
                        "in_list_view": 0,
                        "in_standard_filter": 0,
                        "read_only": 0,
                        "hidden": 0,
                        "reqd": 0,
                        "permlevel": 0,
                        "owner": "Administrator",
                        "creation": "2024-01-01 00:00:00.000000",
                        "modified": "2024-01-01 00:00:00.000000",
                        "modified_by": "Administrator",
                    }
                )
            else:
                raw_fields.append(
                    {
                        "fieldname": f"field_{idx}",
                        "fieldtype": "Link" if idx == 1 else "Data",
                        "label": f"Field {idx}",
                        "options": "Customer" if idx == 1 else None,
                        "reqd": 1 if idx == 1 else 0,
                        "idx": idx,
                        "print_hide": 0,
                        "in_list_view": 0,
                        "in_standard_filter": 0,
                        "in_global_search": 0,
                        "allow_in_quick_entry": 0,
                        "translatable": 1,
                        "read_only": 0,
                        "hidden": 0,
                        "permlevel": 0,
                        "owner": "Administrator",
                        "creation": "2024-01-01 00:00:00.000000",
                        "modified": "2024-01-01 00:00:00.000000",
                        "modified_by": "Administrator",
                    }
                )
        raw_fields.append(
            {
                "fieldname": "items",
                "fieldtype": "Table",
                "label": "Items",
                "options": "Sales Invoice Item",
                "reqd": 1,
            }
        )
        raw_si = {
            "name": "Sales Invoice",
            "module": "Accounts",
            "is_submittable": 1,
            "track_changes": 1,
            "autoname": "naming_series:",
            "creation": "2024-01-01 00:00:00",
            "modified": "2024-01-01 00:00:00",
            "modified_by": "Administrator",
            "owner": "Administrator",
            "fields": raw_fields,
            "permissions": [{"role": f"Role {r}", "read": 1, "write": 1, "submit": 1} for r in range(12)],
        }
        raw_json_str = json.dumps(raw_si)

        with tempfile.TemporaryDirectory() as tmp:
            bench = pathlib.Path(tmp) / "bench"
            _write(bench / "Procfile", "web: bench serve\n")
            _write(bench / "sites" / "apps.txt", "erpnext\ncustom_app\n")
            _write(bench / "apps" / "erpnext" / "erpnext" / "modules.txt", "Accounts\n")
            _write(
                bench / "apps" / "erpnext" / "erpnext" / "accounts" / "doctype" / "sales_invoice" / "sales_invoice.json",
                raw_json_str,
            )
            _write(
                bench / "apps" / "erpnext" / "erpnext" / "accounts" / "doctype" / "sales_invoice_item" / "sales_invoice_item.json",
                json.dumps(
                    {
                        "name": "Sales Invoice Item",
                        "module": "Accounts",
                        "istable": 1,
                        "fields": [
                            {"fieldname": "item_code", "fieldtype": "Link", "options": "Item", "reqd": 1},
                            {"fieldname": "qty", "fieldtype": "Float", "reqd": 1},
                        ],
                    }
                ),
            )
            _write(
                bench / "apps" / "custom_app" / "custom_app" / "fixtures" / "custom_field.json",
                json.dumps(
                    [
                        {
                            "doctype": "Custom Field",
                            "dt": "Sales Invoice",
                            "fieldname": "custom_gst_type",
                            "fieldtype": "Select",
                            "label": "GST Type",
                            "options": "B2B\nB2C",
                            "insert_after": "field_1",
                        }
                    ]
                ),
            )

            engine = FrappeEngine(storage_dir=str(pathlib.Path(tmp) / "storage"))
            try:
                engine.initialize([str(bench)])
                merger = SchemaMerger(engine)
                eff = merger.get_effective_doctype("Sales Invoice")
                self.assertIsNotNone(eff)
                self.assertEqual(eff.schema_scope, "static_workspace_and_fixtures")
                compressed = compress_doctype_schema(eff)
                comp_str = json.dumps(compressed, separators=(",", ":"))
                reduction = 1.0 - (len(comp_str) / len(raw_json_str))
                self.assertGreaterEqual(reduction, 0.75)

                field_names = [f["name"] for f in compressed["fields"]]
                self.assertEqual(field_names[0], "field_1")
                self.assertEqual(field_names[1], "custom_gst_type")
                self.assertIn("items", compressed["child_tables"])
                self.assertEqual(compressed["child_tables"]["items"]["doctype"], "Sales Invoice Item")
            finally:
                engine.close()

    def test_fixtures_and_module_custom_json_precedence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bench = pathlib.Path(tmp) / "bench"
            _write(bench / "Procfile", "web: bench serve\n")
            _write(bench / "sites" / "apps.txt", "erpnext\napp_a\napp_b\n")
            _write(bench / "apps" / "erpnext" / "erpnext" / "modules.txt", "Selling\n")
            _write(
                bench / "apps" / "erpnext" / "erpnext" / "selling" / "doctype" / "customer" / "customer.json",
                json.dumps(
                    {
                        "name": "Customer",
                        "module": "Selling",
                        "fields": [{"fieldname": "customer_name", "fieldtype": "Data", "reqd": 1}],
                    }
                ),
            )
            _write(
                bench / "apps" / "app_a" / "app_a" / "fixtures" / "property_setter.json",
                json.dumps(
                    [
                        {
                            "doctype": "Property Setter",
                            "doc_type": "Customer",
                            "field_name": "customer_name",
                            "property": "read_only",
                            "value": "1",
                        }
                    ]
                ),
            )
            _write(
                bench / "apps" / "app_b" / "app_b" / "selling" / "custom" / "customer.json",
                json.dumps(
                    {
                        "doctype": "Customer",
                        "custom_fields": [
                            {
                                "fieldname": "custom_tier",
                                "fieldtype": "Select",
                                "options": "Gold\nSilver",
                                "insert_after": "customer_name",
                            }
                        ],
                        "property_setters": [
                            {
                                "doc_type": "Customer",
                                "field_name": "customer_name",
                                "property": "read_only",
                                "value": "0",
                            }
                        ],
                    }
                ),
            )

            engine = FrappeEngine(storage_dir=str(pathlib.Path(tmp) / "storage"))
            try:
                engine.initialize([str(bench)])
                eff = SchemaMerger(engine).get_effective_doctype("Customer")
                self.assertIn("custom_tier", eff.fields)
                self.assertEqual(eff.fields["custom_tier"].source, "custom_field:app_b")
                # app_b ran after app_a so read_only reverts to False
                self.assertFalse(eff.fields["customer_name"].read_only)
                self.assertEqual(len(eff.property_overrides), 2)
            finally:
                engine.close()

    def test_validator_rules_and_false_positive_guards(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bench = pathlib.Path(tmp) / "bench"
            _write(bench / "Procfile", "web: bench serve\n")
            _write(bench / "sites" / "apps.txt", "frappe\nmy_app\n")
            _write(bench / "apps" / "frappe" / "frappe" / "__init__.py", '__version__ = "15.2.0"\n')
            _write(bench / "apps" / "frappe" / "frappe" / "modules.txt", "Core\n")
            _write(
                bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "sales_order" / "sales_order.json",
                json.dumps(
                    {
                        "name": "Sales Order",
                        "module": "Core",
                        "fields": [
                            {"fieldname": "customer", "fieldtype": "Link", "options": "Customer"},
                            {"fieldname": "items", "fieldtype": "Table", "options": "Sales Order Item"},
                        ],
                    }
                ),
            )
            _write(
                bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "sales_order_item" / "sales_order_item.json",
                json.dumps(
                    {
                        "name": "Sales Order Item",
                        "module": "Core",
                        "istable": 1,
                        "fields": [{"fieldname": "item_code", "fieldtype": "Data"}],
                    }
                ),
            )
            _write(
                bench / "apps" / "my_app" / "my_app" / "hooks.py",
                'doc_events = {"Sales Order": {"validate": "my_app.events.missing_fn"}}\n',
            )
            core_py = _write(
                bench / "apps" / "frappe" / "frappe" / "core" / "edit_core.py",
                "x = 1\n",
            )
            site_cfg = _write(bench / "sites" / "site1" / "site_config.json", '{"db_password": "123"}')

            engine = FrappeEngine(storage_dir=str(pathlib.Path(tmp) / "storage"))
            try:
                engine.initialize([str(bench)])
                validator = _ServiceValidator(engine)

                bad_py = """
class SalesOrder(Document):
    def validate(self):
        frappe.db.commit()
        frappe.get_doc("NonExistent DocType", "X")
        frappe.db.get_value("Sales Order", "SO-1", "bogus_field")
        frappe.db.sql(f"SELECT name FROM `tabSales Order` WHERE name='{self.name}'")
"""
                diags = validator.validate_snippet(bad_py, "python", file_path=str(bench / "apps" / "my_app" / "my_app" / "bad.py"))
                rules = {d.rule_id for d in diags}
                self.assertIn("FR-TX-001", rules)
                self.assertIn("FR-DT-001", rules)
                self.assertIn("FR-DT-002", rules)
                self.assertIn("FR-SEC-001", rules)

                # Valid patterns must NOT false-positive
                good_py = """
def safe_fn(dt_var):
    frappe.get_doc(dt_var, "X")
    frappe.get_all("Sales Order", fields=["name", "docstatus", "customer", "items.item_code", "SUM(idx) as total"])
    frappe.db.sql("SELECT name FROM `tabSales Order` WHERE customer=%s", ("C-1",))
"""
                good_diags = validator.validate_snippet(good_py, "python", file_path=str(bench / "apps" / "my_app" / "my_app" / "good.py"))
                self.assertEqual(list(good_diags), [])

                # hooks.py broken path check
                hook_diags = validator.validate_file(str(bench / "apps" / "my_app" / "my_app" / "hooks.py"))
                self.assertIn("FR-HK-001", {d.rule_id for d in hook_diags})

                # Core file advisory (opt-in FR-SYS-002)
                from frappe_engine.diagnostics.policy import parse_host_settings
                core_validator = _ServiceValidator(
                    engine,
                    host_config=parse_host_settings({"rules": {"FR-SYS-002": {"enabled": True, "severity": "info"}}}).policy,
                )
                core_diags = core_validator.validate_file(str(core_py))
                self.assertIn("FR-SYS-002", {d.rule_id for d in core_diags})

                # JS cur_frm deprecation
                js_diags = validator.validate_snippet(
                    'frappe.ui.form.on("Sales Order", { refresh(frm) { cur_frm.refresh(); } });',
                    "javascript",
                )
                self.assertIn("FR-CR-008", {d.rule_id for d in js_diags})

                # Security denial for sensitive site_config.json
                self.assertTrue(is_sensitive_path(str(site_cfg), engine.allowed_roots()))
            finally:
                engine.close()

    def test_property_setter_allowlist_and_call_enqueue_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bench = pathlib.Path(tmp) / "bench"
            _write(bench / "Procfile", "web: bench serve\n")
            _write(bench / "sites" / "apps.txt", "frappe\nmy_app\n")
            _write(bench / "apps" / "frappe" / "frappe" / "modules.txt", "Core\n")
            _write(
                bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "user" / "user.json",
                json.dumps({"name": "User", "module": "Core", "fields": [{"fieldname": "email", "fieldtype": "Data"}]}),
            )
            _write(
                bench / "apps" / "my_app" / "my_app" / "api.py",
                "def ok_fn():\n    return 1\n",
            )
            _write(
                bench / "apps" / "my_app" / "my_app" / "fixtures" / "property_setter.json",
                json.dumps(
                    [
                        {"doctype": "Property Setter", "doc_type": "User", "doctype_or_field": "DocType", "property": "fields", "value": "{}"},
                        {"doctype": "Property Setter", "doc_type": "User", "doctype_or_field": "DocType", "property": "name", "value": "Evil"},
                        {"doctype": "Property Setter", "doc_type": "User", "field_name": "email", "property": "source", "value": "hijacked"},
                        {"doctype": "Property Setter", "doc_type": "User", "field_name": "email", "property": "read_only", "value": "1"},
                    ]
                ),
            )
            engine = FrappeEngine(storage_dir=str(pathlib.Path(tmp) / "storage"))
            try:
                engine.initialize([str(bench)])
                eff = SchemaMerger(engine).get_effective_doctype("User")
                self.assertIsNotNone(eff)
                self.assertEqual(eff.name, "User")
                self.assertIn("email", eff.fields)
                self.assertTrue(eff.fields["email"].read_only)
                self.assertNotEqual(eff.fields["email"].source, "hijacked")
                self.assertEqual(len(eff.property_overrides), 1)

                validator = _ServiceValidator(engine)
                code = (
                    'def run():\n'
                    '    frappe.call("my_app.api.ok_fn")\n'
                    '    frappe.enqueue("my_app.api.ok_fn", doctype="NotADocType")\n'
                    '    frappe.call("external_app.api.unknown")\n'
                    '    frappe.enqueue("my_app.api.missing_fn")\n'
                )
                diags = validator.validate_snippet(
                    code, "python", file_path=str(bench / "apps" / "my_app" / "my_app" / "caller.py")
                )
                self.assertNotIn("FR-DT-001", {d.rule_id for d in diags})
                callable_diags = [d for d in diags if d.rule_id == "FR-API-004"]
                self.assertTrue(any("my_app.api.missing_fn" in d.message for d in callable_diags))
            finally:
                engine.close()

    def test_schema_merger_cache_invalidates_on_live_fixture_and_hooks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bench = pathlib.Path(tmp) / "bench"
            _write(bench / "Procfile", "web: bench serve\n")
            _write(bench / "sites" / "apps.txt", "frappe\nmy_app\n")
            _write(bench / "apps" / "frappe" / "frappe" / "modules.txt", "Core\n")
            _write(
                bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "user" / "user.json",
                json.dumps({"name": "User", "module": "Core", "fields": [{"fieldname": "email", "fieldtype": "Data"}]}),
            )
            fix_path = _write(bench / "apps" / "my_app" / "my_app" / "fixtures" / "custom_field.json", "[]")
            hooks_path = _write(bench / "apps" / "my_app" / "my_app" / "hooks.py", "doc_events = {}\n")

            engine = FrappeEngine(storage_dir=str(pathlib.Path(tmp) / "storage"))
            try:
                engine.initialize([str(bench)])
                merger = SchemaMerger(engine)
                eff1 = merger.get_effective_doctype("User")
                self.assertNotIn("custom_badge", eff1.fields)
                self.assertEqual(eff1.doc_events, {})

                # Live fixture edit must invalidate customization cache immediately
                engine.set_buffer(
                    str(fix_path),
                    json.dumps([{"doctype": "Custom Field", "dt": "User", "fieldname": "custom_badge", "fieldtype": "Data"}]),
                    "json",
                    version=2,
                )
                eff2 = merger.get_effective_doctype("User")
                self.assertIn("custom_badge", eff2.fields)

                # Live hooks.py edit must invalidate hooks cache immediately
                engine.set_buffer(
                    str(hooks_path),
                    'doc_events = {"User": {"validate": "my_app.user.val"}}\n',
                    "python",
                    version=2,
                )
                eff3 = merger.get_effective_doctype("User")
                self.assertIn("validate", eff3.doc_events)
            finally:
                engine.close()

    def test_validator_nested_filters_doctype_column_and_hooks_keys(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bench = pathlib.Path(tmp) / "bench"
            _write(bench / "Procfile", "web: bench serve\n")
            _write(bench / "sites" / "apps.txt", "frappe\nmy_app\n")
            _write(bench / "apps" / "frappe" / "frappe" / "modules.txt", "Core\n")
            _write(
                bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "sales_order" / "sales_order.json",
                json.dumps(
                    {
                        "name": "Sales Order",
                        "module": "Core",
                        "fields": [
                            {"fieldname": "status", "fieldtype": "Data"},
                            {"fieldname": "items", "fieldtype": "Table", "options": "Sales Order Item"},
                        ],
                    }
                ),
            )
            _write(
                bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "sales_order_item" / "sales_order_item.json",
                json.dumps({"name": "Sales Order Item", "module": "Core", "istable": 1, "fields": [{"fieldname": "item_code", "fieldtype": "Data"}]}),
            )
            hooks_file = _write(
                bench / "apps" / "my_app" / "my_app" / "hooks.py",
                'doc_events = {"*": {"on_update": "my_app.ev.ok"}, "Sales Order": {"validate": "my_app.missing_mod.missing_perm"}}\n'
                'doctype_js = {"UnknownJsDT": "public/js/x.js"}\n',
            )
            _write(bench / "apps" / "my_app" / "my_app" / "ev.py", "def ok(*a, **kw): pass\n")

            engine = FrappeEngine(storage_dir=str(pathlib.Path(tmp) / "storage"))
            try:
                engine.initialize([str(bench)])
                validator = _ServiceValidator(engine)

                ok_py = (
                    "def run():\n"
                    '    frappe.get_all("Sales Order", filters=[["status", "=", "Draft"], ["Sales Order Item", "item_code", "=", "X"]])\n'
                    '    frappe.db.sql("SELECT name FROM `tabSales Order`")\n'
                )
                self.assertEqual(list(validator.validate_snippet(ok_py, "python")), [])

                bad_py = 'frappe.get_all("Sales Order", fields=["doctype"])\n'
                self.assertIn("FR-DT-002", {d.rule_id for d in validator.validate_snippet(bad_py, "python")})

                hook_diags = validator.validate_file(str(hooks_file))
                self.assertIn("FR-HK-001", {d.rule_id for d in hook_diags})
            finally:
                engine.close()

    def test_n_plus_one_unregistered_patch_suppression_and_js_call_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bench = pathlib.Path(tmp) / "bench"
            _write(bench / "Procfile", "web: bench serve\n")
            _write(bench / "sites" / "apps.txt", "frappe\nmy_app\n")
            _write(bench / "apps" / "frappe" / "frappe" / "modules.txt", "Core\n")
            _write(
                bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "user" / "user.json",
                json.dumps({"name": "User", "module": "Core", "fields": [{"fieldname": "email", "fieldtype": "Data"}]}),
            )
            _write(
                bench / "apps" / "my_app" / "my_app" / "api.py",
                "import frappe\n"
                "def private_helper(user_id: str):\n"
                "    return user_id\n"
                "@frappe.whitelist()\n"
                "def public_api(user_id: str):\n"
                "    return user_id\n",
            )
            _write(
                bench / "apps" / "my_app" / "my_app" / "patches.txt",
                "[post_model_sync]\nmy_app.patches.v1_0.registered_patch\n",
            )
            unreg_patch = _write(
                bench / "apps" / "my_app" / "my_app" / "patches" / "v1_0" / "missing_patch.py",
                "def execute():\n    pass\n",
            )
            helper_patch = _write(
                bench / "apps" / "my_app" / "my_app" / "patches" / "v1_0" / "helpers.py",
                "def util():\n    return 1\n",
            )

            engine = FrappeEngine(storage_dir=str(pathlib.Path(tmp) / "storage"))
            try:
                engine.initialize([str(bench)])
                from frappe_engine.diagnostics.policy import parse_host_settings  # pylint: disable=import-outside-toplevel

                pt_cfg = parse_host_settings({"rules": {"FR-PT-003": {"enabled": True}}}).policy
                validator = _ServiceValidator(engine, host_config=pt_cfg)

                loop_py = (
                    "def process(names):\n"
                    "    for n in names:\n"
                    '        doc = frappe.get_doc("User", n)\n'
                    '        sup = frappe.get_doc("User", n)  # frappe-ignore: FR-PF-001\n'
                )
                loop_diags = validator.validate_snippet(
                    loop_py, "python", file_path=str(bench / "apps" / "my_app" / "my_app" / "svc.py")
                )
                n_plus_one = [d for d in loop_diags if d.rule_id == "FR-PF-001"]
                self.assertEqual(len(n_plus_one), 1)

                # Unregistered patch flagged; helper without execute() ignored
                patch_diags = validator.validate_file(str(unreg_patch))
                self.assertIn("FR-PT-003", {d.rule_id for d in patch_diags})
                self.assertEqual(list(validator.validate_file(str(helper_patch))), [])

                # JS frappe.call checks: non-whitelisted, missing required arg, unknown callable
                js_code = (
                    'frappe.ui.form.on("User", {\n'
                    '  refresh(frm) {\n'
                    '    frappe.call({ method: "my_app.api.private_helper", args: { user_id: "a" } });\n'
                    '    frappe.call({ method: "my_app.api.public_api", args: {} });\n'
                    '    frappe.call({ method: "my_app.api.public_api", args: { user_id: "a" } });\n'
                    '    frappe.call({ method: "my_app.api.missing_fn" });\n'
                    '  }\n'
                    '});\n'
                )
                js_diags = validator.validate_snippet(js_code, "javascript")
                api005 = [d for d in js_diags if d.rule_id == "FR-API-005"]
                self.assertEqual(len(api005), 2)

                py_call_diags = validator.validate_snippet(
                    'frappe.get_attr("my_app.api.missing_fn")\n',
                    "python",
                )
                self.assertIn("FR-API-006", {d.rule_id for d in py_call_diags})
            finally:
                engine.close()


if __name__ == "__main__":
    unittest.main()

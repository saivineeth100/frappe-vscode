"""Unit tests for Task 08.7: Pure Multi-File Scaffold Planner (F005, F071, F072, F073, Fixtures)."""

from __future__ import annotations

import json
import os
import tempfile
import unittest

from frappe_engine.bench_graph import FrappeEngine
from frappe_engine.scaffold_plans import (
    ScaffoldKind,
    prepare_scaffold_plan,
)


def _write(path: str, content: str) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)
    return path


class TestScaffoldPlans(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.bench = self._tmp.name
        self.app_root = os.path.join(self.bench, "apps", "demo_app")
        self.pkg = os.path.join(self.app_root, "demo_app")
        _write(os.path.join(self.bench, "sites", "apps.txt"), "demo_app\n")
        _write(os.path.join(self.app_root, "pyproject.toml"), '[project]\nname = "demo_app"\n')
        _write(os.path.join(self.pkg, "__init__.py"), '__version__ = "0.0.1"\n')
        _write(
            os.path.join(self.pkg, "hooks.py"),
            (
                'app_name = "demo_app"\n'
                "# Existing scheduler comment\n"
                "scheduler_events = {\n"
                '    "daily": [\n'
                '        "demo_app.tasks.existing_job",\n'
                "    ],\n"
                "}\n"
            ),
        )
        _write(
            os.path.join(self.pkg, "patches.txt"),
            (
                "# App patches\n"
                "[pre_model_sync]\n"
                "demo_app.patches.v1.existing_patch\n"
                "[post_model_sync]\n"
            ),
        )
        _write(
            os.path.join(self.pkg, "selling", "doctype", "sales_invoice_item", "sales_invoice_item.json"),
            json.dumps(
                {
                    "doctype": "DocType",
                    "name": "Sales Invoice Item",
                    "module": "Selling",
                    "istable": 1,
                    "fields": [
                        {"fieldname": "item_code", "fieldtype": "Data"},
                        {"fieldname": "qty", "fieldtype": "Float"},
                    ],
                },
                indent=2,
            ),
        )
        _write(
            os.path.join(self.pkg, "selling", "doctype", "sales_invoice", "sales_invoice.json"),
            json.dumps(
                {
                    "doctype": "DocType",
                    "name": "Sales Invoice",
                    "module": "Selling",
                    "fields": [
                        {"fieldname": "sec_1", "fieldtype": "Section Break"},
                        {"fieldname": "customer", "fieldtype": "Link", "options": "Customer", "reqd": 1},
                        {"fieldname": "grand_total", "fieldtype": "Currency"},
                        {"fieldname": "is_return", "fieldtype": "Check"},
                        {"fieldname": "status", "fieldtype": "Select", "options": "Draft\nSubmitted\nPaid"},
                        {"fieldname": "items", "fieldtype": "Table", "options": "Sales Invoice Item"},
                        {"fieldname": "exotic_blob", "fieldtype": "Attach Image"},
                    ],
                },
                indent=2,
            ),
        )

        self.engine = FrappeEngine(storage_dir=os.path.join(self.bench, ".cache"))
        self.engine.initialize([self.bench])

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_f005_new_patch_plan_creates_stub_appends_section_and_rejects_duplicate(self) -> None:
        plan = prepare_scaffold_plan(
            self.engine,
            kind=ScaffoldKind.NEW_PATCH,
            params={
                "app": "demo_app",
                "version": "v1",
                "name": "backfill_totals",
                "phase": "post_model_sync",
            },
        )
        self.assertTrue(plan.ok, plan.error)
        self.assertTrue(plan.needs_confirmation)
        self.assertGreaterEqual(len(plan.operations), 2)
        # Stub contains def execute()
        stub_ops = [op for op in plan.operations if op.file_path.endswith("backfill_totals.py")]
        self.assertEqual(len(stub_ops), 1)
        self.assertIn("def execute():", stub_ops[0].new_text)
        # patches.txt append preserves comments & registers under [post_model_sync]
        reg_ops = [op for op in plan.operations if op.file_path.endswith("patches.txt")]
        self.assertEqual(len(reg_ops), 1)
        self.assertIn("demo_app.patches.v1.backfill_totals", reg_ops[0].new_text)
        self.assertIn("# App patches", reg_ops[0].new_text)

        # Duplicate registration rejected
        dup = prepare_scaffold_plan(
            self.engine,
            kind=ScaffoldKind.NEW_PATCH,
            params={
                "app": "demo_app",
                "version": "v1",
                "name": "existing_patch",
                "phase": "pre_model_sync",
            },
        )
        self.assertFalse(dup.ok)

    def test_f071_whitelisted_api_pair_returns_authenticated_stub_and_typed_js_clipboard(self) -> None:
        plan = prepare_scaffold_plan(
            self.engine,
            kind=ScaffoldKind.WHITELISTED_API,
            params={
                "app": "demo_app",
                "module": "api",
                "function_name": "get_invoice_totals",
                "allow_guest": False,
            },
        )
        self.assertTrue(plan.ok, plan.error)
        self.assertTrue(plan.needs_confirmation)
        self.assertEqual(len(plan.operations), 1)
        self.assertIn("@frappe.whitelist()", plan.operations[0].new_text)
        self.assertNotIn("allow_guest=True", plan.operations[0].new_text)
        self.assertIn("def get_invoice_totals(", plan.operations[0].new_text)
        # Clipboard JS artifact matches dotted path & uses JSDoc typing
        self.assertIsNotNone(plan.clipboard_text)
        self.assertIn("demo_app.api.get_invoice_totals", plan.clipboard_text)
        self.assertIn("frappe.xcall", plan.clipboard_text)

        # Python keyword rejected
        bad = prepare_scaffold_plan(
            self.engine,
            kind=ScaffoldKind.WHITELISTED_API,
            params={"app": "demo_app", "module": "api", "function_name": "class"},
        )
        self.assertFalse(bad.ok)

    def test_f072_scheduled_job_plan_creates_handler_and_updates_hooks_additively(self) -> None:
        plan = prepare_scaffold_plan(
            self.engine,
            kind=ScaffoldKind.SCHEDULED_JOB,
            params={
                "app": "demo_app",
                "module": "tasks",
                "function_name": "sync_nightly_ledger",
                "frequency": "daily",
            },
        )
        self.assertTrue(plan.ok, plan.error)
        self.assertTrue(plan.needs_confirmation)
        hooks_ops = [op for op in plan.operations if op.file_path.endswith("hooks.py")]
        self.assertEqual(len(hooks_ops), 1)
        # Preserves existing comment and existing job
        self.assertIn("# Existing scheduler comment", hooks_ops[0].new_text)
        self.assertIn("demo_app.tasks.existing_job", hooks_ops[0].new_text)
        self.assertIn("demo_app.tasks.sync_nightly_ledger", hooks_ops[0].new_text)

    def test_f073_typescript_interface_generator_emits_deterministic_partial_types_and_child_rows(self) -> None:
        plan = prepare_scaffold_plan(
            self.engine,
            kind=ScaffoldKind.TYPESCRIPT_INTERFACE,
            params={"doctype": "Sales Invoice"},
        )
        self.assertTrue(plan.ok, plan.error)
        self.assertIsNotNone(plan.preview_text)
        dts = plan.preview_text
        self.assertIn("export interface SalesInvoiceItem", dts)
        self.assertIn("export interface SalesInvoice", dts)
        # All properties optional; Select produces literal union; Check produces 0 | 1; layout excluded
        self.assertIn('"customer"?: string | null;', dts)
        self.assertIn('"grand_total"?: number | null;', dts)
        self.assertIn('"is_return"?: 0 | 1 | null;', dts)
        self.assertIn('"status"?: "Draft" | "Submitted" | "Paid" | null;', dts)
        self.assertIn('"items"?: SalesInvoiceItem[] | null;', dts)
        self.assertNotIn("sec_1", dts)
        self.assertNotIn(": any", dts)

    def test_fixtures_snippet_generator_produces_valid_hooks_entry(self) -> None:
        plan = prepare_scaffold_plan(
            self.engine,
            kind=ScaffoldKind.FIXTURES_SNIPPET,
            params={"doctype": "Sales Invoice", "module_filter": "Selling"},
        )
        self.assertTrue(plan.ok, plan.error)
        self.assertIsNotNone(plan.preview_text)
        self.assertIn('"dt": "Sales Invoice"', plan.preview_text)
        self.assertIn('"Selling"', plan.preview_text)


import pathlib as _sc_pathlib
import tempfile as _sc_tmp


class TestScaffoldWorkspaceContainment(unittest.TestCase):
    def test_scaffold_plans_rejects_output_path_outside_workspace_roots(self) -> None:
        from frappe_engine.bench_graph import FrappeEngine
        from frappe_engine.scaffold_plans import ScaffoldKind, prepare_scaffold_plan

        with _sc_tmp.TemporaryDirectory() as tmpdir:
            bench = _sc_pathlib.Path(tmpdir) / "bench"
            outside = _sc_pathlib.Path(tmpdir) / "outside.d.ts"
            app = bench / "apps" / "demo_app" / "demo_app"
            dt_dir = app / "demo_module" / "doctype" / "demo_doc"
            dt_dir.mkdir(parents=True)
            (bench / "sites").mkdir(parents=True)
            (bench / "sites" / "apps.txt").write_text("demo_app\n", encoding="utf-8")
            (app / "hooks.py").write_text('app_name = "demo_app"\n', encoding="utf-8")
            (app / "modules.txt").write_text("Demo Module\n", encoding="utf-8")
            (dt_dir / "demo_doc.json").write_text(
                json.dumps({"name": "Demo Doc", "module": "Demo Module", "fields": []}),
                encoding="utf-8",
            )
            eng = FrappeEngine(storage_dir=str(_sc_pathlib.Path(tmpdir) / "store"))
            try:
                eng.initialize([str(bench)], force_reindex=True)
                plan = prepare_scaffold_plan(
                    eng,
                    kind=ScaffoldKind.TYPESCRIPT_INTERFACE,
                    params={"doctype": "Demo Doc", "output_path": str(outside)},
                )
                self.assertFalse(plan.ok)
                self.assertIn("outside authorized workspace", (plan.error or "").lower())
            finally:
                eng.close()

if __name__ == "__main__":
    unittest.main()

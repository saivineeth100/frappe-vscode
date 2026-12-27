"""Step 5 tests for paginated Explorer data, FTS5 category search, Core modules, and file children."""

from __future__ import annotations

import os
import tempfile
import unittest

from frappe_engine.bench_graph import FrappeEngine
from frappe_lsp.get_data import PaginatedDataCursorStore, execute_get_data


class TestStep5ExplorerSearch(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.bench = self._tmp.name
        os.makedirs(os.path.join(self.bench, "sites"), exist_ok=True)
        with open(os.path.join(self.bench, "sites", "apps.txt"), "w", encoding="utf-8") as fh:
            fh.write("demo_app\n")

        pkg_dir = os.path.join(self.bench, "apps", "demo_app", "demo_app")
        dt_dir = os.path.join(pkg_dir, "core", "doctype", "alpha_item")
        rep_dir = os.path.join(pkg_dir, "core", "report", "alpha_summary")
        os.makedirs(dt_dir, exist_ok=True)
        os.makedirs(rep_dir, exist_ok=True)

        with open(os.path.join(pkg_dir, "hooks.py"), "w", encoding="utf-8") as fh:
            fh.write('doc_events = {"Alpha Item": {"validate": "demo_app.api.validate_alpha"}}\n')
        with open(os.path.join(pkg_dir, "patches.txt"), "w", encoding="utf-8") as fh:
            fh.write("demo_app.patches.v1_init\n")
        with open(os.path.join(pkg_dir, "api.py"), "w", encoding="utf-8") as fh:
            fh.write("import frappe\n\n@frappe.whitelist()\ndef alpha_endpoint():\n    return 1\n")

        # Empty module string to test "Core" fallback filter
        with open(os.path.join(dt_dir, "alpha_item.json"), "w", encoding="utf-8") as fh:
            fh.write(
                '{"doctype":"DocType","name":"Alpha Item","module":"","fields":[{"fieldname":"alpha_code","fieldtype":"Data"}]}'
            )
        with open(os.path.join(dt_dir, "alpha_item.py"), "w", encoding="utf-8") as fh:
            fh.write("class AlphaItem:\n    pass\n")
        with open(os.path.join(dt_dir, "alpha_item.js"), "w", encoding="utf-8") as fh:
            fh.write("frappe.ui.form.on('Alpha Item', {});\n")
        with open(os.path.join(dt_dir, "test_alpha_item.py"), "w", encoding="utf-8") as fh:
            fh.write("def test_alpha():\n    assert True\n")
        with open(os.path.join(rep_dir, "alpha_summary.json"), "w", encoding="utf-8") as fh:
            fh.write(
                '{"doctype":"Report","name":"Alpha Summary","report_name":"Alpha Summary","module":"Core","report_type":"Script Report","ref_doctype":"Alpha Item"}'
            )

        self.engine = FrappeEngine(storage_dir=os.path.join(self.bench, ".cache"))
        self.engine.initialize([self.bench])
        self.store = PaginatedDataCursorStore()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_app_children_include_hooks_patches_and_core_module_includes_empty_module_doctype_and_report(self) -> None:
        app_children = execute_get_data(
            self.engine,
            self.store,
            {"dataType": "children", "parent": "app:demo_app"},
        )
        file_names = {i["name"] for i in app_children["items"] if i["kind"] == "file"}
        self.assertIn("hooks.py", file_names)
        self.assertIn("patches.txt", file_names)

        mod_children = execute_get_data(
            self.engine,
            self.store,
            {"dataType": "children", "parent": "module:demo_app/Core"},
        )
        kinds_names = {(i["kind"], i["name"]) for i in mod_children["items"]}
        self.assertIn(("doctype", "Alpha Item"), kinds_names)
        self.assertIn(("report", "Alpha Summary"), kinds_names)

        dt_children = execute_get_data(
            self.engine,
            self.store,
            {"dataType": "children", "parent": "doctype:Alpha Item"},
        )
        dt_files = {i["name"] for i in dt_children["items"] if i["kind"] == "file"}
        self.assertEqual(
            dt_files,
            {"alpha_item.py", "alpha_item.js", "alpha_item.json", "test_alpha_item.py"},
        )

    def test_fts5_search_supports_category_filter_and_reports_fts5_engine(self) -> None:
        res_all = execute_get_data(
            self.engine,
            self.store,
            {"dataType": "search", "filter": "Alpha"},
        )
        self.assertEqual(res_all.get("searchEngine"), "fts5")
        kinds = {i["kind"] for i in res_all["items"]}
        self.assertIn("doctype", kinds)

        res_dt = execute_get_data(
            self.engine,
            self.store,
            {"dataType": "search", "filter": "Alpha", "category": "doctype"},
        )
        self.assertEqual(res_dt.get("searchEngine"), "fts5")
        self.assertTrue(all(i["kind"] == "doctype" for i in res_dt["items"]))
        self.assertIn("Alpha Item", {i["name"] for i in res_dt["items"]})

        res_field = execute_get_data(
            self.engine,
            self.store,
            {"dataType": "search", "filter": "alpha_code", "category": "field"},
        )
        self.assertEqual(res_field.get("searchEngine"), "fts5")
        self.assertTrue(any(i["kind"] == "field" and i["name"] == "alpha_code" for i in res_field["items"]))


if __name__ == "__main__":
    unittest.main()

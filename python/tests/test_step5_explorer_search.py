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

    def test_app_summary_exposes_app_kind_counts_and_category_filtering(self) -> None:
        summary = execute_get_data(self.engine, self.store, {"dataType": "app-summary"})
        app_items = [i for i in summary["items"] if i["kind"] == "app"]
        self.assertEqual(len(app_items), 1)
        app_item = app_items[0]
        self.assertEqual(app_item["name"], "demo_app")
        self.assertIn(app_item["appKind"], ("installed", "custom"))
        self.assertEqual(app_item["moduleCount"], 1)
        self.assertEqual(app_item["doctypeCount"], 1)
        self.assertEqual(app_item["reportCount"], 1)
        self.assertGreaterEqual(app_item["hookCount"], 1)

        hook_only = execute_get_data(
            self.engine,
            self.store,
            {"dataType": "app-summary", "category": "hook"},
        )
        self.assertEqual([i["name"] for i in hook_only["items"]], ["demo_app"])

    def test_category_children_and_expandable_hook_entries_point_to_exact_line(self) -> None:
        app_all = execute_get_data(
            self.engine,
            self.store,
            {"dataType": "children", "parent": "app:demo_app", "category": "all"},
        )
        hooks_groups = [i for i in app_all["items"] if i["kind"] == "hooks_group"]
        self.assertEqual(len(hooks_groups), 1)
        self.assertGreaterEqual(hooks_groups[0]["hookCount"], 1)

        # In hook category, app expands directly into hook items without hooks_group wrapper
        app_hooks_direct = execute_get_data(
            self.engine,
            self.store,
            {"dataType": "children", "parent": "app:demo_app", "category": "hook"},
        )
        self.assertTrue(all(i["kind"] == "hook" for i in app_hooks_direct["items"]))
        doc_events_item = next(i for i in app_hooks_direct["items"] if i["name"] == "doc_events")
        self.assertTrue(doc_events_item["hasChildren"])
        self.assertEqual(doc_events_item["entryCount"], 1)
        self.assertTrue(str(doc_events_item["filePath"]).endswith("hooks.py"))
        self.assertEqual(doc_events_item["line"], 1)

        # Expanding hooks:<app> matches direct hook items
        hooks_group_children = execute_get_data(
            self.engine,
            self.store,
            {"dataType": "children", "parent": "hooks:demo_app"},
        )
        self.assertIn("doc_events", {i["name"] for i in hooks_group_children["items"]})

        # Expanding hook:<app>/<hook_name> returns exact file:line hook_entry rows
        hook_details = execute_get_data(
            self.engine,
            self.store,
            {"dataType": "children", "parent": "hook:demo_app/doc_events"},
        )
        self.assertEqual(len(hook_details["items"]), 1)
        entry = hook_details["items"][0]
        self.assertEqual(entry["kind"], "hook_entry")
        self.assertIn("Alpha Item", entry["name"])
        self.assertIn("validate", entry["name"])
        self.assertEqual(entry["target"], "demo_app.api.validate_alpha")
        self.assertTrue(str(entry["filePath"]).endswith("hooks.py"))
        self.assertEqual(entry["line"], 1)

        # Module children respect doctype and report category filters
        mod_dt = execute_get_data(
            self.engine,
            self.store,
            {"dataType": "children", "parent": "module:demo_app/Core", "category": "doctype"},
        )
        self.assertEqual({i["kind"] for i in mod_dt["items"]}, {"doctype"})

        mod_rep = execute_get_data(
            self.engine,
            self.store,
            {"dataType": "children", "parent": "module:demo_app/Core", "category": "report"},
        )
        self.assertEqual({i["kind"] for i in mod_rep["items"]}, {"report"})

    def test_doctype_children_include_custom_field_provenance_and_traced_hooks(self) -> None:
        # Add a second custom app with a fixture Custom Field and a frappe.get_hooks() call site
        with open(os.path.join(self.bench, "sites", "apps.txt"), "w", encoding="utf-8") as fh:
            fh.write("demo_app\ncustom_ext\n")

        ext_pkg = os.path.join(self.bench, "apps", "custom_ext", "custom_ext")
        os.makedirs(os.path.join(ext_pkg, "fixtures"), exist_ok=True)
        with open(os.path.join(ext_pkg, "hooks.py"), "w", encoding="utf-8") as fh:
            fh.write('fixtures = ["Custom Field"]\ncustom_signal = ["custom_ext.logic.on_signal"]\n')
        with open(os.path.join(ext_pkg, "logic.py"), "w", encoding="utf-8") as fh:
            fh.write('import frappe\n\ndef emit():\n    return frappe.get_hooks("custom_signal")\n')
        with open(os.path.join(ext_pkg, "fixtures", "custom_field.json"), "w", encoding="utf-8") as fh:
            fh.write(
                '[{"doctype":"Custom Field","dt":"Alpha Item","fieldname":"custom_ext_tag","fieldtype":"Data","label":"Ext Tag","reqd":1}]'
            )

        engine2 = FrappeEngine(storage_dir=os.path.join(self.bench, ".cache2"))
        engine2.initialize([self.bench])
        store2 = PaginatedDataCursorStore()

        dt_children = execute_get_data(
            engine2,
            store2,
            {"dataType": "children", "parent": "doctype:Alpha Item"},
        )
        fields_by_name = {i["name"]: i for i in dt_children["items"] if i["kind"] == "field"}
        self.assertIn("alpha_code", fields_by_name)
        self.assertFalse(fields_by_name["alpha_code"]["isCustom"])
        self.assertIn("custom_ext_tag", fields_by_name)
        self.assertTrue(fields_by_name["custom_ext_tag"]["isCustom"])
        self.assertEqual(fields_by_name["custom_ext_tag"]["sourceApp"], "custom_ext")
        self.assertTrue(fields_by_name["custom_ext_tag"]["reqd"])

        # Traced get_hooks("custom_signal") appears under custom_ext hooks and expands to logic.py:4 + hooks.py:2
        ext_hooks = execute_get_data(
            engine2,
            store2,
            {"dataType": "children", "parent": "hooks:custom_ext"},
        )
        self.assertIn("custom_signal", {i["name"] for i in ext_hooks["items"]})
        signal_details = execute_get_data(
            engine2,
            store2,
            {"dataType": "children", "parent": "hook:custom_ext/custom_signal"},
        )
        detail_files = {(os.path.basename(i["filePath"]), i["line"]) for i in signal_details["items"]}
        self.assertIn(("logic.py", 4), detail_files)
        self.assertIn(("hooks.py", 2), detail_files)


if __name__ == "__main__":
    unittest.main()


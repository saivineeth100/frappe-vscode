"""Unit tests for Task 09-A.2: CodeLens bench execute (F008), Execution Chain (F062), 5-Tab Inspector (F063), Graph (F070)."""

from __future__ import annotations

import json
import os
import tempfile
import unittest

from frappe_engine.bench_graph import FrappeEngine
from frappe_vscode.codelens_service import (
    build_bounded_relationship_graph,
    build_doctype_inspector_payload,
    compute_bench_execute_lenses,
    compute_execution_chain,
)


def _write(path: str, content: str) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)
    return path


class TestCodeLensAndInspector(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.bench = self._tmp.name
        app_root = os.path.join(self.bench, "apps", "demo_app")
        self.pkg = os.path.join(app_root, "demo_app")
        _write(os.path.join(self.bench, "sites", "apps.txt"), "demo_app\n")
        _write(os.path.join(app_root, "pyproject.toml"), '[project]\nname = "demo_app"\n')
        _write(os.path.join(self.pkg, "__init__.py"), '__version__ = "0.0.1"\n')
        _write(
            os.path.join(self.pkg, "hooks.py"),
            (
                'app_name = "demo_app"\n'
                'doc_events = {"Sales Invoice": {"validate": "demo_app.api.on_validate"}}\n'
            ),
        )
        self.api_py = _write(
            os.path.join(self.pkg, "api.py"),
            (
                "import frappe\n\n"
                "@frappe.whitelist()\n"
                "def ping():\n"
                "    return 'pong'\n\n"
                "def _private_helper():\n"
                "    return 1\n"
            ),
        )
        _write(
            os.path.join(self.pkg, "selling", "doctype", "customer", "customer.json"),
            json.dumps({"doctype": "DocType", "name": "Customer", "module": "Selling", "fields": []}),
        )
        si_dir = os.path.join(self.pkg, "selling", "doctype", "sales_invoice")
        self.si_json = _write(
            os.path.join(si_dir, "sales_invoice.json"),
            json.dumps(
                {
                    "doctype": "DocType",
                    "name": "Sales Invoice",
                    "module": "Selling",
                    "fields": [
                        {"fieldname": "customer", "fieldtype": "Link", "options": "Customer", "reqd": 1},
                    ],
                },
                indent=2,
            ),
        )
        self.si_py = _write(
            os.path.join(si_dir, "sales_invoice.py"),
            (
                "import frappe\n"
                "class SalesInvoice:\n"
                "    def validate(self):\n"
                '        frappe.db.exists("Sales Invoice", "SI-1")\n'
            ),
        )
        self.si_js = _write(
            os.path.join(si_dir, "sales_invoice.js"),
            (
                'frappe.ui.form.on("Sales Invoice", {\n'
                "    refresh(frm) {}\n"
                "});\n"
            ),
        )
        _write(os.path.join(si_dir, "test_sales_invoice.py"), "class TestSalesInvoice:\n    pass\n")
        _write(
            os.path.join(self.pkg, "selling", "doctype", "unused_doc", "unused_doc.json"),
            json.dumps({"doctype": "DocType", "name": "Unused Doc", "module": "Selling", "fields": []}),
        )
        self.unused_py = _write(
            os.path.join(self.pkg, "selling", "doctype", "unused_doc", "unused_doc.py"),
            "class UnusedDoc:\n    pass\n",
        )
        _write(
            os.path.join(self.pkg, "selling", "report", "si_report", "si_report.json"),
            json.dumps(
                {
                    "doctype": "Report",
                    "name": "SI Report",
                    "report_name": "SI Report",
                    "ref_doctype": "Sales Invoice",
                    "module": "Selling",
                    "report_type": "Script Report",
                }
            ),
        )
        _write(
            os.path.join(self.pkg, "fixtures", "custom_field.json"),
            json.dumps(
                [
                    {
                        "doctype": "Custom Field",
                        "dt": "Sales Invoice",
                        "fieldname": "custom_note",
                        "fieldtype": "Data",
                    }
                ]
            ),
        )

        self.engine = FrappeEngine(storage_dir=os.path.join(self.bench, ".cache"))
        self.engine.initialize([self.bench])

    def tearDown(self) -> None:
        self.engine.close()
        self._tmp.cleanup()

    def test_f008_codelens_emits_bench_execute_for_public_callables_only(self) -> None:
        with open(self.api_py, encoding="utf-8") as fh:
            src = fh.read()
        lenses = compute_bench_execute_lenses(
            self.engine, uri=f"file://{self.api_py}", file_path=self.api_py, source=src
        )
        self.assertEqual(len(lenses), 1)
        self.assertEqual(lenses[0].command.command, "frappe-vscode.benchExecuteCallable")
        self.assertEqual(lenses[0].command.arguments[0], "demo_app.api.ping")

    def test_f062_f063_f070_execution_chain_inspector_payload_and_bounded_graph(self) -> None:
        chain = compute_execution_chain(self.engine, "Sales Invoice")
        self.assertEqual(chain["doctype"], "Sales Invoice")
        self.assertGreaterEqual(len(chain["doc_events"]), 1)

        payload = build_doctype_inspector_payload(self.engine, "Sales Invoice")
        self.assertIsNotNone(payload)
        self.assertTrue(payload["read_only_static"])
        tabs = payload["tabs"]
        self.assertEqual(len(tabs["fields"]), 2)  # customer + custom_note (from custom_field.json)
        self.assertEqual(len(tabs["files"]), 3)  # .json + .py + .js
        self.assertEqual(len(tabs["tests"]), 1)  # test_sales_invoice.py

        graph = build_bounded_relationship_graph(self.engine, "Sales Invoice", max_nodes=200, max_edges=1000)
        self.assertFalse(graph["truncated"])
        self.assertEqual(len(graph["edges"]), 1)
        self.assertEqual(graph["edges"][0]["to"], "Customer")

    def test_f015_get_data_search_queries_sqlite_fts5(self) -> None:
        from frappe_lsp.get_data import PaginatedDataCursorStore, execute_get_data

        store = PaginatedDataCursorStore()
        res = execute_get_data(
            self.engine,
            store,
            {"dataType": "search", "filter": "Sales"},
        )
        self.assertGreaterEqual(len(res["items"]), 1)
        names = {item["name"] for item in res["items"]}
        self.assertIn("Sales Invoice", names)
        self.assertEqual(res.get("searchEngine"), "fts5")

    def test_doctype_non_hook_usages_and_separate_codelenses(self) -> None:
        from frappe_engine.models import DocTypeUsageRole
        from frappe_vscode.codelens_service import (
            build_doctype_lenses,
            collect_doctype_non_hook_usages,
            compute_doctype_json_lenses,
            compute_js_form_lenses,
        )
        from lsp_common.native_bundle import load_js_parser

        # 1. Sales Invoice non-hook usages exclude hooks and count py (incl. self-ref), custom, report
        usages = collect_doctype_non_hook_usages(self.engine, "Sales Invoice")
        self.assertEqual(usages["doctype"], "Sales Invoice")
        self.assertGreaterEqual(usages["counts"][DocTypeUsageRole.PY_CALL], 1)
        self.assertEqual(usages["counts"][DocTypeUsageRole.CUSTOM_REF], 1)
        self.assertEqual(usages["counts"][DocTypeUsageRole.REPORT_REF], 1)
        # Hook entries in hooks.py must NOT be counted as non-hook usages
        for locs in usages["locations"].values():
            for loc in locs:
                self.assertFalse(loc["file"].endswith("hooks.py"))

        # Customer has schema Link from Sales Invoice
        cust_usages = collect_doctype_non_hook_usages(self.engine, "Customer")
        self.assertEqual(cust_usages["counts"][DocTypeUsageRole.SCHEMA_REF], 1)

        # 2. Inline lenses on .py controller include BOTH Frappe Hooks and separate non-hook categories
        py_lenses = build_doctype_lenses(
            self.engine, uri=f"file://{self.si_py}", dt_name="Sales Invoice", target_line=1
        )
        titles = [l.command.title for l in py_lenses if l.command]
        self.assertTrue(any(t.startswith("Frappe Hooks (Sales Invoice):") for t in titles), titles)
        self.assertTrue(any("py usage" in t for t in titles), titles)
        self.assertTrue(any("custom" in t for t in titles), titles)
        self.assertTrue(any("report" in t for t in titles), titles)

        # 3. Unused DocType (0 hooks, 0 usages) explicitly shows "Usages (Unused Doc): 0"
        unused_lenses = build_doctype_lenses(
            self.engine, uri=f"file://{self.unused_py}", dt_name="Unused Doc", target_line=0
        )
        self.assertEqual(len(unused_lenses), 1)
        self.assertEqual(unused_lenses[0].command.title, "Usages (Unused Doc): 0")

        # 4. DocType JSON schema lenses placed on the `"name": "Sales Invoice"` line
        with open(self.si_json, encoding="utf-8") as fh:
            si_json_src = fh.read()
        json_lenses = compute_doctype_json_lenses(
            self.engine, uri=f"file://{self.si_json}", file_path=self.si_json, source=si_json_src
        )
        self.assertTrue(any(l.command.title.startswith("Frappe Hooks (Sales Invoice):") for l in json_lenses))
        self.assertTrue(any("py usage" in l.command.title for l in json_lenses))
        expected_name_line = next(
            idx for idx, ln in enumerate(si_json_src.splitlines()) if '"name"' in ln
        )
        self.assertEqual(json_lenses[0].range.start.line, expected_name_line)

        # 5. JS form script lenses placed on `frappe.ui.form.on("Sales Invoice", ...)`
        if load_js_parser().available:
            with open(self.si_js, encoding="utf-8") as fh:
                si_js_src = fh.read()
            js_lenses = compute_js_form_lenses(
                self.engine, uri=f"file://{self.si_js}", file_path=self.si_js, source=si_js_src
            )
            self.assertTrue(any("js usage" in l.command.title for l in js_lenses), [l.command.title for l in js_lenses])
            self.assertTrue(any(l.command.title.startswith("Frappe Hooks (Sales Invoice):") for l in js_lenses))

    def test_hooks_py_usage_codelenses(self) -> None:
        from frappe_vscode.codelens_service import compute_hooks_py_lenses

        hooks_py = os.path.join(self.pkg, "hooks.py")
        reader_py = os.path.join(self.pkg, "hook_reader.py")
        self.engine.set_buffer(
            reader_py,
            'import frappe\ndef read_events():\n    return frappe.get_hooks("doc_events")\n',
            "python",
            version=1,
        )
        try:
            with open(hooks_py, encoding="utf-8") as fh:
                hooks_src = fh.read()
            lenses = compute_hooks_py_lenses(
                self.engine,
                uri=f"file://{hooks_py}",
                file_path=hooks_py,
                source=hooks_src,
            )
            titles = [l.command.title for l in lenses if l.command]
            self.assertTrue(lenses, "Expected get_hooks usage CodeLens")
            self.assertTrue(all(l.command and l.command.command == "frappe-vscode.peekHookLocations" for l in lenses))
            self.assertEqual(titles, ["1 get_hooks usage"])
            # Current hooks.py definition must never be counted as another definition or usage
            self.assertFalse(any("hooks.py" in t for t in titles), titles)
        finally:
            self.engine.remove_buffer(reader_py)


if __name__ == "__main__":
    unittest.main()

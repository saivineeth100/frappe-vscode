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
        _write(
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
        _write(os.path.join(si_dir, "sales_invoice.py"), "class SalesInvoice:\n    pass\n")
        _write(os.path.join(si_dir, "test_sales_invoice.py"), "class TestSalesInvoice:\n    pass\n")

        self.engine = FrappeEngine(storage_dir=os.path.join(self.bench, ".cache"))
        self.engine.initialize([self.bench])

    def tearDown(self) -> None:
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
        self.assertEqual(len(tabs["fields"]), 1)
        self.assertEqual(len(tabs["files"]), 2)  # .json + .py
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


if __name__ == "__main__":
    unittest.main()

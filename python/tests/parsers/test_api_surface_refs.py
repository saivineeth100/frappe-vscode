"""Unit tests for Python and JS API-surface call extraction (reverse impact)."""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from frappe_engine.ast_indexer import try_fast_python_analysis
from frappe_engine.js_analyzer import JSScanStatus, scan_js


class TestApiSurfaceExtraction(unittest.TestCase):
    def test_python_captures_db_callable_role_and_print_format(self) -> None:
        code = (
            "import frappe\n\n"
            "def run():\n"
            "    frappe.db.get_value('Customer', 'C-1', ['customer_name'])\n"
            "    frappe.db.sql('SELECT 1')\n"
            "    frappe.enqueue('my_app.tasks.sync')\n"
            "    frappe.call('my_app.api.ping')\n"
            "    frappe.only_for('System Manager')\n"
            "    frappe.attach_print('Sales Invoice', 'SI-1', print_format='Standard Print')\n"
        )
        analysis = try_fast_python_analysis(code, file_path="my_app/service.py")
        self.assertIsNotNone(analysis)
        assert analysis is not None
        by_callee = {c.callee: c for c in analysis.frappe_calls}
        self.assertIn("frappe.db.get_value", by_callee)
        self.assertEqual(by_callee["frappe.db.get_value"].doctype_arg, "Customer")
        self.assertIn("customer_name", by_callee["frappe.db.get_value"].field_args)
        self.assertIn("frappe.db.sql", by_callee)
        self.assertEqual(by_callee["frappe.enqueue"].callable_arg, "my_app.tasks.sync")
        self.assertEqual(by_callee["frappe.call"].callable_arg, "my_app.api.ping")
        self.assertEqual(by_callee["frappe.only_for"].role_arg, "System Manager")
        self.assertEqual(by_callee["frappe.attach_print"].print_format_arg, "Standard Print")

    def test_js_captures_rpc_route_and_require(self) -> None:
        code = (
            "frappe.call({ method: 'my_app.api.ping' });\n"
            "frappe.set_route('List', 'Customer');\n"
            "frappe.require('/assets/my_app/js/helper.js');\n"
        )
        scan = scan_js(code, file_path="my_app/public/js/app.js")
        if scan.status is JSScanStatus.UNAVAILABLE:
            self.skipTest("tree-sitter JS parser unavailable")
        refs = {(r.role, r.token.value) for r in scan.references}
        self.assertIn(("rpc", "my_app.api.ping"), refs)
        self.assertIn(("route", "List/Customer"), refs)
        self.assertIn(("asset", "/assets/my_app/js/helper.js"), refs)


if __name__ == "__main__":
    unittest.main()

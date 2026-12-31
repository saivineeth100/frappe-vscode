"""Unit tests for Task 09-A.1 (F077): Report Source Explorer & Coding Assistance."""

from __future__ import annotations

import json
import os
import tempfile
import unittest

from frappe_engine.source_catalogs import inspect_report_source


def _write(path: str, content: str) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)
    return path


class TestReportCatalog(unittest.TestCase):
    def test_f077_inspects_script_report_metadata_files_and_js_filters_statically(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rep_dir = os.path.join(tmp, "demo_app", "selling", "report", "sales_summary")
            rep_json = _write(
                os.path.join(rep_dir, "sales_summary.json"),
                json.dumps(
                    {
                        "doctype": "Report",
                        "name": "Sales Summary",
                        "ref_doctype": "Sales Invoice",
                        "report_type": "Script Report",
                        "module": "Selling",
                        "is_standard": "Yes",
                    },
                    indent=2,
                ),
            )
            rep_py = _write(
                os.path.join(rep_dir, "sales_summary.py"),
                "def execute(filters=None):\n    return [], []\n",
            )
            rep_js = _write(
                os.path.join(rep_dir, "sales_summary.js"),
                (
                    'frappe.query_reports["Sales Summary"] = {\n'
                    "  filters: [\n"
                    "    {\n"
                    '      fieldname: "company",\n'
                    '      label: __("Company"),\n'
                    '      fieldtype: "Link",\n'
                    '      options: "Company",\n'
                    "      reqd: 1,\n"
                    "    },\n"
                    "    {\n"
                    '      fieldname: "from_date",\n'
                    '      label: __("From Date"),\n'
                    '      fieldtype: "Date",\n'
                    "    },\n"
                    "  ],\n"
                    "};\n"
                ),
            )

            detail = inspect_report_source(rep_json, authorized_roots=(tmp,))
            self.assertIsNotNone(detail)
            self.assertEqual(detail.name, "Sales Summary")
            self.assertEqual(detail.ref_doctype, "Sales Invoice")
            self.assertEqual(detail.report_type, "Script Report")
            self.assertEqual(detail.py_path, rep_py)
            self.assertEqual(detail.js_path, rep_js)
            self.assertIsNone(detail.sql_path)
            self.assertEqual([f.fieldname for f in detail.js_filters], ["company", "from_date"])
            self.assertEqual(detail.js_filters[0].fieldtype, "Link")
            self.assertEqual(detail.js_filters[0].options, "Company")
            self.assertTrue(detail.js_filters[0].reqd)

    def test_f077_rejects_unauthorized_or_non_report_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = _write(os.path.join(tmp, "other.json"), json.dumps({"doctype": "DocType", "name": "Foo"}))
            self.assertIsNone(inspect_report_source(bad, authorized_roots=(tmp,)))


if __name__ == "__main__":
    unittest.main()

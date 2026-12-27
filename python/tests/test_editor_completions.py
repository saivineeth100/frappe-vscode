"""Unit tests for Task 08.1: Editor Completions (F018, F019, F020, F021)."""

from __future__ import annotations

import json
import os
import tempfile
import unittest

from lsprotocol import types as lsp

from frappe_engine.bench_graph import FrappeEngine
from frappe_engine.registry import build_registry
from frappe_vscode.editor_service import EditorIntelligenceService


def _make_doctype_json(
    name: str,
    *,
    module: str = "Selling",
    issingle: int = 0,
    istable: int = 0,
    fields: list[dict] | None = None,
) -> str:
    return json.dumps(
        {
            "doctype": "DocType",
            "name": name,
            "module": module,
            "issingle": issingle,
            "istable": istable,
            "fields": fields or [],
        },
        indent=2,
    )


def _write(path: str, content: str) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)
    return path


class TestEditorCompletions(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.bench = self._tmp.name
        app_root = os.path.join(self.bench, "apps", "demo_app")
        pkg = os.path.join(app_root, "demo_app")
        _write(os.path.join(self.bench, "sites", "apps.txt"), "demo_app\n")
        _write(os.path.join(app_root, "pyproject.toml"), '[project]\nname = "demo_app"\n')
        _write(os.path.join(pkg, "__init__.py"), '__version__ = "0.0.1"\n')
        _write(os.path.join(pkg, "hooks.py"), 'app_name = "demo_app"\n')

        # Create 12 ordinary DocTypes + 22 Single DocTypes to verify 10 / 20 caps
        for i in range(12):
            dt_name = f"Alpha Doc {i:02d}"
            slug = dt_name.lower().replace(" ", "_")
            _write(
                os.path.join(pkg, "selling", "doctype", slug, f"{slug}.json"),
                _make_doctype_json(
                    dt_name,
                    fields=[
                        {"fieldname": "title", "fieldtype": "Data", "label": "Title"},
                    ],
                ),
            )
        for i in range(22):
            dt_name = f"Single Setting {i:02d}"
            slug = dt_name.lower().replace(" ", "_")
            _write(
                os.path.join(pkg, "selling", "doctype", slug, f"{slug}.json"),
                _make_doctype_json(
                    dt_name,
                    issingle=1,
                    fields=[
                        {"fieldname": "enabled", "fieldtype": "Check", "label": "Enabled"},
                    ],
                ),
            )

        # Customer with 35 value fields + layout fields to verify 30-field cap & layout filtering
        customer_fields = [
            {"fieldname": "section_main", "fieldtype": "Section Break", "label": "Main"},
            {"fieldname": "col_1", "fieldtype": "Column Break"},
            {"fieldname": "html_note", "fieldtype": "HTML", "label": "Note"},
            {"fieldname": "customer_name", "fieldtype": "Data", "label": "Customer Name", "reqd": 1},
            {"fieldname": "disabled", "fieldtype": "Check", "label": "Disabled"},
        ] + [
            {"fieldname": f"extra_field_{i:02d}", "fieldtype": "Data", "label": f"Extra {i:02d}"}
            for i in range(34)
        ]
        self.customer_json_path = _write(
            os.path.join(pkg, "selling", "doctype", "customer", "customer.json"),
            _make_doctype_json("Customer", fields=customer_fields),
        )

        # Sales Invoice Item (child table)
        _write(
            os.path.join(pkg, "selling", "doctype", "sales_invoice_item", "sales_invoice_item.json"),
            _make_doctype_json(
                "Sales Invoice Item",
                istable=1,
                fields=[
                    {"fieldname": "item_code", "fieldtype": "Data", "label": "Item Code"},
                    {"fieldname": "qty", "fieldtype": "Float", "label": "Qty"},
                ],
            ),
        )

        # Sales Invoice (parent with Link to Customer, Table to Sales Invoice Item, Dynamic Link)
        self.si_json_path = _write(
            os.path.join(pkg, "selling", "doctype", "sales_invoice", "sales_invoice.json"),
            _make_doctype_json(
                "Sales Invoice",
                fields=[
                    {"fieldname": "sec_1", "fieldtype": "Section Break"},
                    {"fieldname": "customer", "fieldtype": "Link", "options": "Customer", "label": "Customer"},
                    {"fieldname": "customer_name", "fieldtype": "Data", "fetch_from": "customer.customer_name"},
                    {"fieldname": "party_type", "fieldtype": "Link", "options": "DocType"},
                    {"fieldname": "party", "fieldtype": "Dynamic Link", "options": "party_type"},
                    {"fieldname": "items", "fieldtype": "Table", "options": "Sales Invoice Item"},
                    {"fieldname": "grand_total", "fieldtype": "Currency", "label": "Grand Total"},
                    {"fieldname": "status", "fieldtype": "Select", "options": "Draft\nSubmitted\nPaid"},
                ],
            ),
        )

        self.engine = FrappeEngine(storage_dir=os.path.join(self.bench, ".cache"))
        self.engine.initialize([self.bench])
        self.service = EditorIntelligenceService(self.engine)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    # --- F018: DocType Autocomplete ---

    def test_f018_ordinary_and_single_doctype_caps_and_incomplete_flag(self) -> None:
        ordinary = self.service.complete_doctypes("Alpha Doc ", within_string=True, single_only=False)
        self.assertEqual(len(ordinary.items), 10)
        self.assertTrue(ordinary.is_incomplete)

        singles = self.service.complete_doctypes("Single Setting ", within_string=True, single_only=True)
        self.assertEqual(len(singles.items), 20)
        self.assertTrue(singles.is_incomplete)
        for item in singles.items:
            self.assertTrue(item.label.startswith("Single Setting "))

    def test_f018_ignores_unrelated_quoted_strings_and_uses_quote_safe_edit(self) -> None:
        py_unrelated = 'msg = "Alpha Doc "\n'
        res = self.service.complete_document(
            py_unrelated,
            language_id="python",
            file_path=os.path.join(self.bench, "apps", "demo_app", "demo_app", "api.py"),
            position=lsp.Position(line=0, character=17),
        )
        self.assertIsNone(res)

        py_qualified = 'import frappe\nfrappe.get_doc("Cust")\n'
        res_q = self.service.complete_document(
            py_qualified,
            language_id="python",
            file_path=os.path.join(self.bench, "apps", "demo_app", "demo_app", "api.py"),
            position=lsp.Position(line=1, character=20),
        )
        self.assertIsNotNone(res_q)
        labels = [i.label for i in res_q.items]
        self.assertIn("Customer", labels)
        cust_item = next(i for i in res_q.items if i.label == "Customer")
        # Must not wrap in extra quotes when cursor is already inside string quotes
        self.assertEqual(cust_item.insert_text, "Customer")
        if cust_item.text_edit is not None:
            self.assertEqual(cust_item.text_edit.range.start.character, 16)
            self.assertEqual(cust_item.text_edit.range.end.character, 20)

    # --- F019: Field Autocomplete ---

    def test_f019_field_cap_excludes_layout_and_sets_incomplete(self) -> None:
        res = self.service.complete_fields("Customer", "", within_string=True)
        self.assertIsNotNone(res)
        self.assertEqual(len(res.items), 30)
        self.assertTrue(res.is_incomplete)
        labels = {i.label for i in res.items}
        self.assertNotIn("section_main", labels)
        self.assertNotIn("col_1", labels)
        self.assertNotIn("html_note", labels)

    def test_f019_owner_aware_child_table_vs_parent_fields(self) -> None:
        parent_res = self.service.complete_fields("Sales Invoice", "item", within_string=True)
        child_res = self.service.complete_fields("Sales Invoice Item", "item", within_string=True)
        self.assertIsNotNone(parent_res)
        self.assertIsNotNone(child_res)
        self.assertIn("items", [i.label for i in parent_res.items])
        self.assertNotIn("item_code", [i.label for i in parent_res.items])
        self.assertIn("item_code", [i.label for i in child_res.items])

    # --- F020: DocType JSON fetch_from, eval:, link_filters ---

    def test_f020_json_fetch_from_resolves_link_field_and_target_fields(self) -> None:
        src = json.dumps(
            {
                "doctype": "DocType",
                "name": "Sales Invoice",
                "fields": [
                    {"fieldname": "customer", "fieldtype": "Link", "options": "Customer"},
                    {"fieldname": "cust_label", "fieldtype": "Data", "fetch_from": "customer.cust"},
                ],
            },
            indent=2,
        )
        # Find cursor right after "customer.cust"
        target_line = next(idx for idx, ln in enumerate(src.splitlines()) if "fetch_from" in ln)
        line_str = src.splitlines()[target_line]
        col = line_str.index("customer.cust") + len("customer.cust")

        res = self.service.complete_document(
            src,
            language_id="json",
            file_path=self.si_json_path,
            position=lsp.Position(line=target_line, character=col),
        )
        self.assertIsNotNone(res)
        labels = [i.label for i in res.items]
        self.assertIn("customer_name", labels)
        item = next(i for i in res.items if i.label == "customer_name")
        self.assertIsNotNone(item.text_edit)
        # Replacement range covers only "cust" after the dot
        start_col = line_str.index("customer.cust") + len("customer.")
        self.assertEqual(item.text_edit.range.start.character, start_col)
        self.assertEqual(item.text_edit.range.end.character, col)

    def test_f020_json_eval_expression_completes_doc_fields_with_raw_span(self) -> None:
        src = json.dumps(
            {
                "doctype": "DocType",
                "name": "Sales Invoice",
                "fields": [
                    {"fieldname": "customer", "fieldtype": "Link", "options": "Customer"},
                    {"fieldname": "grand_total", "fieldtype": "Currency"},
                    {
                        "fieldname": "discount",
                        "fieldtype": "Float",
                        "depends_on": "eval:doc.grand_",
                    },
                ],
            },
            indent=2,
        )
        target_line = next(idx for idx, ln in enumerate(src.splitlines()) if "depends_on" in ln)
        line_str = src.splitlines()[target_line]
        col = line_str.index("eval:doc.grand_") + len("eval:doc.grand_")

        res = self.service.complete_document(
            src,
            language_id="json",
            file_path=self.si_json_path,
            position=lsp.Position(line=target_line, character=col),
        )
        self.assertIsNotNone(res)
        labels = [i.label for i in res.items]
        self.assertIn("grand_total", labels)
        item = next(i for i in res.items if i.label == "grand_total")
        self.assertIsNotNone(item.text_edit)
        self.assertEqual(item.text_edit.range.start.character, line_str.index("grand_"))
        self.assertEqual(item.text_edit.range.end.character, col)

    def test_f020_json_encoded_link_filters_uses_reversible_sourcemap_and_rejects_malformed(self) -> None:
        src = json.dumps(
            {
                "doctype": "DocType",
                "name": "Sales Invoice",
                "fields": [
                    {
                        "fieldname": "customer",
                        "fieldtype": "Link",
                        "options": "Customer",
                        "link_filters": '[["Customer","dis","=",0]]',
                    }
                ],
            },
            indent=2,
        )
        target_line = next(idx for idx, ln in enumerate(src.splitlines()) if "link_filters" in ln)
        line_str = src.splitlines()[target_line]
        # Cursor right after `dis` inside the escaped inner JSON string `\"dis\"`
        col = line_str.index('\\"dis\\"') + len('\\"dis')

        res = self.service.complete_document(
            src,
            language_id="json",
            file_path=self.si_json_path,
            position=lsp.Position(line=target_line, character=col),
        )
        self.assertIsNotNone(res)
        labels = [i.label for i in res.items]
        self.assertIn("disabled", labels)
        item = next(i for i in res.items if i.label == "disabled")
        self.assertIsNotNone(item.text_edit)
        self.assertEqual(item.text_edit.range.start.character, line_str.index('\\"dis\\"') + 2)
        self.assertEqual(item.text_edit.range.end.character, col)

        # Malformed escape in host JSON must return None rather than guessing
        bad_src = '{"doctype": "DocType", "name": "Sales Invoice", "fields": [{"depends_on": "eval:doc.cus\\x"}]}'
        bad_res = self.service.complete_document(
            bad_src,
            language_id="json",
            file_path=self.si_json_path,
            position=lsp.Position(line=0, character=len(bad_src) - 6),
        )
        self.assertIsNone(bad_res)

    # --- F021: Registry-driven Method Completion ---

    def test_f021_python_and_js_method_completions_respect_version_registry(self) -> None:
        py_src = "import frappe\nfrappe.db.get_\n"
        res_py = self.service.complete_document(
            py_src,
            language_id="python",
            file_path=os.path.join(self.bench, "apps", "demo_app", "demo_app", "api.py"),
            position=lsp.Position(line=1, character=14),
        )
        self.assertIsNotNone(res_py)
        py_labels = {i.label for i in res_py.items}
        self.assertIn("get_value", py_labels)
        self.assertIn("get_single_value", py_labels)

        js_src = 'frappe.ui.form.on("Sales Invoice", {\n  refresh(frm) {\n    frm.set_df_\n  }\n});\n'
        res_js = self.service.complete_document(
            js_src,
            language_id="javascript",
            file_path=os.path.join(self.bench, "apps", "demo_app", "demo_app", "si.js"),
            position=lsp.Position(line=2, character=15),
        )
        self.assertIsNotNone(res_js)
        js_labels = {i.label for i in res_js.items}
        self.assertIn("set_df_property", js_labels)

        # Version delta check: v15 registry must NOT suggest v16-only frappe.get_lazy_doc
        self.engine.set_registry_override(build_registry(15))
        try:
            py_v15 = "import frappe\nfrappe.get_lazy\n"
            res_v15 = self.service.complete_document(
                py_v15,
                language_id="python",
                file_path=os.path.join(self.bench, "apps", "demo_app", "demo_app", "api.py"),
                position=lsp.Position(line=1, character=15),
            )
            labels_v15 = {i.label for i in res_v15.items} if res_v15 else set()
            self.assertNotIn("get_lazy_doc", labels_v15)
        finally:
            self.engine.set_registry_override(None)


if __name__ == "__main__":
    unittest.main()

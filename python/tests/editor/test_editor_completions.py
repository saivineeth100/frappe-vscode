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
        self.engine.close()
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

    def test_completions_ignore_spaces_separators_and_case(self) -> None:
        # DocTypes: no spaces, underscores, hyphens, mixed case all match "Sales Invoice"
        for query in ("salesinv", "sales_inv", "sales-inv", "SALES  INVOICE"):
            with self.subTest(doctype_query=query):
                res = self.service.complete_doctypes(query, within_string=True)
                self.assertIn("Sales Invoice", [i.label for i in res.items])

        # Fields: spaces/hyphens/case match snake_case fields on Sales Invoice
        for query in ("customer name", "customername", "CUSTOMER-NAME"):
            with self.subTest(field_query=query):
                res = self.service.complete_fields("Sales Invoice", query, within_string=True)
                self.assertIsNotNone(res)
                assert res is not None
                labels = [i.label for i in res.items]
                self.assertTrue(any("customer" in lbl for lbl in labels), f"No match for {query}: {labels}")

        # Hook names: spaces/hyphens/case match snake_case hook names
        hooks = list(self.engine.search_hook_names("DOC EVENTS"))
        self.assertIn("doc_events", hooks)

    def test_doctype_completions_use_rich_vscode_metadata(self) -> None:
        from frappe_vscode.utils import GetDocTypeCompletion

        res = self.service.complete_doctypes("Sales Invoice", within_string=True)
        si = next(i for i in res.items if i.label == "Sales Invoice")
        self.assertEqual(si.kind, lsp.CompletionItemKind.Class)
        self.assertIsNotNone(si.label_details)
        assert si.label_details is not None
        self.assertNotIn("Module -", si.label_details.description or "")
        self.assertIn("·", si.label_details.description or "")
        self.assertIsInstance(si.documentation, lsp.MarkupContent)
        assert isinstance(si.documentation, lsp.MarkupContent)
        self.assertEqual(si.documentation.kind, lsp.MarkupKind.Markdown)
        self.assertIn("**App:**", si.documentation.value)
        self.assertIn("**Module:**", si.documentation.value)

        # Child table uses Interface icon and "Child Table" badge
        child_res = self.service.complete_doctypes("Sales Invoice Item", within_string=True)
        child = next(i for i in child_res.items if i.label == "Sales Invoice Item")
        self.assertEqual(child.kind, lsp.CompletionItemKind.Interface)
        assert child.label_details is not None
        self.assertIn("Child Table", child.label_details.detail or "")

        # Single DocType uses Struct icon and "Single" badge
        single_res = self.service.complete_doctypes("Single Setting ", within_string=True, single_only=True)
        self.assertGreater(len(single_res.items), 0)
        single = single_res.items[0]
        self.assertEqual(single.kind, lsp.CompletionItemKind.Struct)
        assert single.label_details is not None
        self.assertIn("Single", single.label_details.detail or "")

        # Prefix match sorts ahead of substring match
        sub_res = self.service.complete_doctypes("Invoice", within_string=True)
        sub = next(i for i in sub_res.items if i.label == "Sales Invoice")
        self.assertEqual(si.sort_text, "0")
        self.assertEqual(sub.sort_text, "1")

        # Legacy GetDocTypeCompletion reuses the same rich item format
        class _FakeParser:
            engine = self.engine

        legacy = GetDocTypeCompletion("Sales Invoice", _FakeParser(), within_string=True)
        self.assertIsNotNone(legacy)
        assert legacy is not None
        self.assertEqual(legacy.kind, lsp.CompletionItemKind.Class)
        assert legacy.label_details is not None
        self.assertNotIn("Module -", legacy.label_details.description or "")

    def test_field_completions_use_rich_vscode_metadata(self) -> None:
        res = self.service.complete_fields("Sales Invoice", "customer", within_string=True)
        self.assertIsNotNone(res)
        assert res is not None
        item = next(i for i in res.items if "customer" in i.label)
        self.assertEqual(item.kind, lsp.CompletionItemKind.Field)
        self.assertIsNotNone(item.label_details)
        assert item.label_details is not None
        self.assertTrue(item.label_details.detail)
        self.assertIsInstance(item.documentation, lsp.MarkupContent)
        assert isinstance(item.documentation, lsp.MarkupContent)
        self.assertEqual(item.documentation.kind, lsp.MarkupKind.Markdown)
        self.assertIn("**Field:**", item.documentation.value)
        self.assertIn("**Type:**", item.documentation.value)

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

    # --- FR-DT-001 / FR-DT-002 Parity: Python dict-doc, child rows, runtime fields, 4-tuple filters ---

    def test_python_dict_doc_child_row_unclosed_and_runtime_field_completions(self) -> None:
        from frappe_engine import CompletionGroup
        from frappe_engine.schema_merger import SchemaMerger
        from frappe_vscode.doc_type_helpers import FunctionCallRouter, getFunctionDetails
        from frappe_vscode.frappe_parser import FrappeParser
        from frappe_vscode.handlers.suggestion_handlers.get_list_suggestion_handler import (
            GetListSuggestionHandler,
        )
        from frappe_vscode.handlers.suggestion_handlers.query_builder.doc_type_handler import (
            QueryBuilderDocTypeSuggestionHandler,
        )

        # Add a DocType with a controller runtime field (`content`)
        pkg = os.path.join(self.bench, "apps", "demo_app", "demo_app")
        _write(
            os.path.join(pkg, "core", "doctype", "file", "file.json"),
            _make_doctype_json(
                "File",
                module="Core",
                fields=[{"fieldname": "file_name", "fieldtype": "Data", "label": "File Name"}],
            ),
        )
        _write(
            os.path.join(pkg, "core", "doctype", "file", "file.py"),
            "class File:\n    def __init__(self):\n        self.content = self.get('content')\n",
        )
        self.engine.reconcile_paths([], [])
        self.engine.close()
        self.engine = FrappeEngine(storage_dir=os.path.join(self.bench, ".cache"))
        self.engine.initialize([self.bench])
        self.service = EditorIntelligenceService(self.engine)

        parser = FrappeParser()
        parser.engine = self.engine
        router = FunctionCallRouter(
            engine=self.engine,
            group_handlers={
                CompletionGroup.ORM: GetListSuggestionHandler(parser),
                CompletionGroup.DOCTYPE: QueryBuilderDocTypeSuggestionHandler(parser),
            },
        )
        merger = SchemaMerger(self.engine)
        reg = self.engine.get_registry()

        class _Doc:
            def __init__(self, src: str) -> None:
                self.source = src

        def _complete_router(src: str, line: int, col: int):
            details = getFunctionDetails(
                lsp.Position(line, col), _Doc(src), registry=reg, schema_merger=merger
            )
            return router.handle(details, lsp.Position(line, col))

        # 1. frappe.get_doc({"doctype": "Customer", "cus": 1}) -> field, NOT DocType
        res_dict = _complete_router('frappe.get_doc({"doctype": "Customer", "cus": 1})', 0, 42)
        self.assertIsNotNone(res_dict)
        labels_dict = {i.label for i in res_dict.items}
        self.assertIn("customer_name", labels_dict)
        self.assertNotIn("Customer", labels_dict)

        # 2. frappe.get_cached_doc & frappe.db.exists dict-docs
        res_cached = _complete_router('frappe.get_cached_doc({"doctype": "Customer", "cus": 1})', 0, 49)
        self.assertIsNotNone(res_cached)
        self.assertIn("customer_name", {i.label for i in res_cached.items})
        res_exists = _complete_router('frappe.db.exists({"doctype": "Customer", "cus": 1})', 0, 44)
        self.assertIsNotNone(res_exists)
        self.assertIn("customer_name", {i.label for i in res_exists.items})

        # 3. Nested child-table row dict inside frappe.get_doc
        src_child = 'frappe.get_doc({"doctype": "Sales Invoice", "items": [{"it": 1}]})'
        res_child = _complete_router(src_child, 0, src_child.index('"it"') + 3)
        self.assertIsNotNone(res_child)
        child_labels = {i.label for i in res_child.items}
        self.assertIn("item_code", child_labels)
        self.assertNotIn("customer", child_labels)
        self.assertNotIn("Sales Invoice Item", child_labels)

        # 4. Unclosed / empty dict key still resolves doctype from earlier key
        src_unclosed = 'frappe.get_doc({\n    "doctype": "Customer",\n    "cus"\n})'
        res_unclosed = _complete_router(src_unclosed, 2, 8)
        self.assertIsNotNone(res_unclosed)
        self.assertIn("customer_name", {i.label for i in res_unclosed.items})

        src_empty = 'frappe.get_doc({\n    "doctype": "Customer",\n    ""\n})'
        res_empty = _complete_router(src_empty, 2, 5)
        self.assertIsNotNone(res_empty)
        self.assertIn("customer_name", {i.label for i in res_empty.items})

        # 5. Runtime fields appear in dict-doc and doc.*, NOT in DB queries
        res_rt_dict = _complete_router('frappe.get_doc({"doctype": "File", "con": data})', 0, 38)
        self.assertIsNotNone(res_rt_dict)
        self.assertIn("content", {i.label for i in res_rt_dict.items})

        res_rt_doc = _complete_router('doc = frappe.get_doc("File", "F1")\ndoc.get("con")', 1, 12)
        self.assertIsNotNone(res_rt_doc)
        self.assertIn("content", {i.label for i in res_rt_doc.items})

        res_rt_db = _complete_router('frappe.db.get_value("File", "F1", "con")', 0, 38)
        self.assertNotIn("content", {i.label for i in (res_rt_db.items if res_rt_db else ())})

        # 6. 4-tuple filter index 0 suggests matching DocTypes (not just child tables)
        src_flt4 = 'frappe.get_all("Customer", filters=[["Sal", "grand_total", ">", 0]])'
        res_flt4 = _complete_router(src_flt4, 0, src_flt4.index('"Sal"') + 4)
        self.assertIsNotNone(res_flt4)
        flt4_labels = {i.label for i in res_flt4.items}
        self.assertIn("Sales Invoice", flt4_labels)

        # 7. Field cap parity (30) and quote-safe text_edit inside inverted commas
        res_cap = _complete_router('frappe.get_all("Customer", fields=[""])', 0, 36)
        self.assertIsNotNone(res_cap)
        self.assertEqual(len(res_cap.items), 30)
        self.assertTrue(res_cap.is_incomplete)
        first_item = res_cap.items[0]
        self.assertIsNotNone(first_item.text_edit)
        self.assertEqual(first_item.text_edit.range.start.character, 36)
        self.assertEqual(first_item.text_edit.range.end.character, 36)
        self.assertFalse(first_item.text_edit.new_text.startswith(('"', "'")))

    # --- FR-DT-001 / FR-DT-002 Parity: JavaScript call contexts ---

    def test_js_object_prop_filters_dict_doc_child_row_and_unquoted_keys(self) -> None:
        from frappe_engine.js_analyzer import extract_js_cursor_context
        from lsp_common.native_bundle import load_js_parser

        if not load_js_parser().available:
            self.skipTest("native tree-sitter JS parser unavailable in this Python env")

        reg = self.engine.get_registry()

        # frappe.db.get_list options object fields & filters
        s1 = 'frappe.db.get_list("Customer", { fields: ["cus"] })'
        c1 = extract_js_cursor_context(s1, 1, s1.index('"cus"') + 4, registry=reg)
        self.assertIsNotNone(c1)
        self.assertEqual(c1.kind, "db_field")
        self.assertEqual(c1.doctype, "Customer")
        self.assertEqual(c1.prefix, "cus")

        s2 = 'frappe.db.get_list("Customer", { filters: { "cus": 1 } })'
        c2 = extract_js_cursor_context(s2, 1, s2.index('"cus"') + 4, registry=reg)
        self.assertIsNotNone(c2)
        self.assertEqual(c2.kind, "db_field")
        self.assertEqual(c2.doctype, "Customer")

        # Unquoted filter key in frappe.db.count
        s3 = 'frappe.db.count("Customer", { filters: { cu: 1 } })'
        c3 = extract_js_cursor_context(s3, 1, s3.index("cu:") + 2, registry=reg)
        self.assertIsNotNone(c3)
        self.assertEqual(c3.kind, "db_field")
        self.assertEqual(c3.doctype, "Customer")
        self.assertEqual(c3.prefix, "cu")

        # frappe.db.insert({ doctype: "Cus" }) and field key
        s4 = 'frappe.db.insert({ doctype: "Cus" })'
        c4 = extract_js_cursor_context(s4, 1, s4.index('"Cus"') + 4, registry=reg)
        self.assertIsNotNone(c4)
        self.assertEqual(c4.kind, "db_doctype")
        self.assertEqual(c4.prefix, "Cus")

        s5 = 'frappe.db.insert({ doctype: "Customer", cu: 1 })'
        c5 = extract_js_cursor_context(s5, 1, s5.index("cu:") + 2, registry=reg)
        self.assertIsNotNone(c5)
        self.assertEqual(c5.kind, "db_field")
        self.assertEqual(c5.doctype, "Customer")

        # 4-tuple filter in JS: index 0 -> filter_doctype, index 1 -> db_field on explicit DT
        s6 = 'frappe.db.get_list("Customer", { filters: [["Sal", "status", "=", 1]] })'
        c6 = extract_js_cursor_context(s6, 1, s6.index('"Sal"') + 4, registry=reg)
        self.assertIsNotNone(c6)
        self.assertEqual(c6.kind, "filter_doctype")
        self.assertEqual(c6.prefix, "Sal")

        s7 = 'frappe.db.get_list("Customer", { filters: [["Sales Invoice", "gra", "=", 1]] })'
        c7 = extract_js_cursor_context(s7, 1, s7.index('"gra"') + 4, registry=reg)
        self.assertIsNotNone(c7)
        self.assertEqual(c7.kind, "db_field")
        self.assertEqual(c7.filter_first, "Sales Invoice")
        self.assertEqual(c7.prefix, "gra")

        # frm.add_child("items", { it: 1 }) -> child_field with table_field="items"
        s8 = 'frappe.ui.form.on("Sales Invoice", { refresh(frm) { frm.add_child("items", { it: 1 }); } })'
        c8 = extract_js_cursor_context(s8, 1, s8.index("it:") + 2, registry=reg)
        self.assertIsNotNone(c8)
        self.assertEqual(c8.kind, "child_field")
        self.assertEqual(c8.doctype, "Sales Invoice")
        self.assertEqual(c8.table_field, "items")

        # frm.set_value({ cu: 1 }) unquoted object key
        s9 = 'frappe.ui.form.on("Sales Invoice", { refresh(frm) { frm.set_value({ cu: 1 }); } })'
        c9 = extract_js_cursor_context(s9, 1, s9.index("cu:") + 2, registry=reg)
        self.assertIsNotNone(c9)
        self.assertEqual(c9.kind, "frm_field")
        self.assertEqual(c9.doctype, "Sales Invoice")
        self.assertEqual(c9.prefix, "cu")


import pathlib
from frappe_engine.diagnostics.facts.json import extract_encoded_link_filters, parse_json_document
from frappe_engine.scaffold_plans import prepare_scaffold_plan as _ec_prepare_scaffold_plan
from frappe_vscode.frappe_parser import FrappeParser as _EcFrappeParser
from frappe_vscode.utils import get_doc_type_suggestions as _ec_get_doc_type_suggestions


def _make_sales_order_bench(root: pathlib.Path, frappe_ver: str = "15.10.0") -> pathlib.Path:
    apps = root / "apps"
    frappe_pkg = apps / "frappe" / "frappe"
    frappe_pkg.mkdir(parents=True)
    (frappe_pkg / "__init__.py").write_text(f'__version__ = "{frappe_ver}"\n', encoding="utf-8")
    (frappe_pkg / "hooks.py").write_text(
        'app_name = "frappe"\napp_title = "Frappe"\njinja = {"methods": ["my_app.utils.fmt_money"]}\n',
        encoding="utf-8",
    )

    my_app = apps / "my_app" / "my_app"
    dt_dir = my_app / "my_module" / "doctype" / "sales_order"
    dt_dir.mkdir(parents=True)
    (my_app / "__init__.py").write_text('__version__ = "1.0.0"\n', encoding="utf-8")
    (my_app / "hooks.py").write_text(
        'app_name = "my_app"\napp_title = "My App"\n'
        'override_whitelisted_methods = {"my_app.api.orig_fn": "my_app.api.override_fn"}\n'
        'jinja = {"methods": ["my_app.utils.fmt_money"]}\n',
        encoding="utf-8",
    )
    (my_app / "api.py").write_text(
        "import frappe\n\n"
        "@frappe.whitelist()\n"
        "def orig_fn():\n"
        "    return 1\n\n"
        "@frappe.whitelist()\n"
        "def override_fn():\n"
        "    return 2\n",
        encoding="utf-8",
    )
    (my_app / "utils.py").write_text(
        "def fmt_money(val):\n    return str(val)\n", encoding="utf-8"
    )
    (dt_dir / "sales_order.json").write_text(
        json.dumps(
            {
                "doctype": "DocType",
                "name": "Sales Order",
                "module": "My Module",
                "fields": [
                    {
                        "fieldname": "customer",
                        "fieldtype": "Link",
                        "label": "Customer",
                        "options": "Customer",
                        "link_filters": '[["Customer","disabled","=",0]]',
                    },
                    {"fieldname": "grand_total", "fieldtype": "Currency", "label": "Grand Total"},
                ],
            }
        ),
        encoding="utf-8",
    )
    (dt_dir / "sales_order.html").write_text(
        "{% macro render_row(item) %}{{ item }}{% endmacro %}\n"
        "<div>{{ doc.grand_total }} {{ fmt_money(doc.grand_total) }}</div>\n",
        encoding="utf-8",
    )

    cust_dir = my_app / "my_module" / "doctype" / "customer"
    cust_dir.mkdir(parents=True)
    (cust_dir / "customer.json").write_text(
        json.dumps(
            {
                "doctype": "DocType",
                "name": "Customer",
                "module": "My Module",
                "fields": [{"fieldname": "disabled", "fieldtype": "Check", "label": "Disabled"}],
            }
        ),
        encoding="utf-8",
    )

    sites = root / "sites"
    sites.mkdir(parents=True)
    (sites / "apps.txt").write_text("frappe\nmy_app\n", encoding="utf-8")
    return root



class TestCompletionsLinkFiltersAndQuoteSafety(unittest.TestCase):
    def test_extract_encoded_link_filters_shared_helper(self) -> None:
        raw = json.dumps(
            {
                "doctype": "DocType",
                "name": "Sales Order",
                "fields": [
                    {
                        "fieldname": "customer",
                        "fieldtype": "Link",
                        "options": "Customer",
                        "link_filters": '[["Customer","disabled","=",0]]',
                    }
                ],
            }
        )
        doc = parse_json_document(raw)
        units = extract_encoded_link_filters(doc)
        self.assertEqual(len(units), 1)
        self.assertEqual(units[0].default_target_doctype, "Customer")
        self.assertFalse(units[0].inner_doc.errors)
        host_span = units[0].to_host_span(0, len(units[0].host_string.value))
        self.assertGreater(host_span.end, host_span.start)

    def test_quote_safe_doctype_suggestions_and_fixtures_snippet_plural_singular(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bench = _make_sales_order_bench(pathlib.Path(td))
            parser = _EcFrappeParser()
            parser.engine.initialize([str(bench)], configured_bench_path=str(bench))

            pos = lsp.Position(line=0, character=15)
            cl = _ec_get_doc_type_suggestions(parser, "Sales", True, position=pos)
            self.assertTrue(any(i.label == "Sales Order" for i in cl.items))
            so_item = next(i for i in cl.items if i.label == "Sales Order")
            self.assertIsNotNone(so_item.text_edit)
            self.assertEqual(so_item.text_edit.range.start.character, 10)
            self.assertEqual(so_item.text_edit.range.end.character, 15)

            plan_plural = _ec_prepare_scaffold_plan(
                parser.engine,
                kind="fixtures_snippet",
                params={"doctypes": ["Sales Order", "Customer"], "module_filter": "My Module"},
            )
            self.assertTrue(plan_plural.ok)
            self.assertIn("Sales Order", plan_plural.preview_text or "")
            self.assertIn("Customer", plan_plural.preview_text or "")
            self.assertIn("My Module", plan_plural.preview_text or "")

            plan_singular = _ec_prepare_scaffold_plan(
                parser.engine,
                kind="fixtures_snippet",
                params={"doctype": "Sales Order", "module": "My Module"},
            )
            self.assertTrue(plan_singular.ok)
            self.assertIn("Sales Order", plan_singular.preview_text or "")

if __name__ == "__main__":
    unittest.main()

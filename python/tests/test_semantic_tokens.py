"""Tests for FrappeSemanticTokenizer and the frappe/semanticTokens LSP handler."""

from __future__ import annotations

import json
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

from frappe_engine import DepInspector, FrappeEngine, FrappeSemanticTokenizer, SchemaMerger  # pylint: disable=import-error,wrong-import-position


def _write(path: pathlib.Path, content: str) -> pathlib.Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def _build_sample_bench(root: pathlib.Path) -> tuple[FrappeEngine, pathlib.Path]:
    _write(root / "Procfile", "web: bench serve\n")
    _write(root / "sites" / "apps.txt", "frappe\nerpnext\nmy_app\n")
    _write(root / "sites" / "site_config.json", '{"db_password": "secret"}\n')

    # ERPNext Sales Invoice DocType + controller
    si_dir = root / "apps" / "erpnext" / "erpnext" / "accounts" / "doctype" / "sales_invoice"
    _write(
        si_dir / "sales_invoice.json",
        json.dumps(
            {
                "name": "Sales Invoice",
                "module": "Accounts",
                "is_submittable": 1,
                "fields": [
                    {"fieldname": "customer", "fieldtype": "Link", "options": "Customer", "label": "Customer"},
                    {"fieldname": "grand_total", "fieldtype": "Currency", "label": "Grand Total"},
                    {"fieldname": "status", "fieldtype": "Select", "label": "Status"},
                ],
            }
        ),
    )
    _write(
        si_dir / "sales_invoice.py",
        "import frappe\n\nclass SalesInvoice:\n    @frappe.whitelist()\n    def recalc(self):\n        return True\n",
    )

    # Custom app with Custom Field fixture, whitelisted API, and hooks.py
    _write(root / "apps" / "my_app" / "my_app" / "__init__.py", "")
    _write(
        root / "apps" / "my_app" / "my_app" / "fixtures" / "custom_field.json",
        json.dumps(
            [
                {
                    "doctype": "Custom Field",
                    "dt": "Sales Invoice",
                    "fieldname": "custom_tax_code",
                    "fieldtype": "Data",
                    "label": "Tax Code",
                }
            ]
        ),
    )
    _write(
        root / "apps" / "my_app" / "my_app" / "api.py",
        "\n".join(
            [
                "import frappe",
                "",
                "@frappe.whitelist(allow_guest=True)",
                "def get_summary(name: str):",
                '    return frappe.db.get_value("Sales Invoice", name, "custom_tax_code")',
                "",
            ]
        ),
    )
    _write(
        root / "apps" / "my_app" / "my_app" / "overrides.py",
        "class CustomSalesInvoice:\n    pass\n",
    )
    _write(
        root / "apps" / "my_app" / "my_app" / "hooks.py",
        "\n".join(
            [
                'doc_events = {"Sales Invoice": {"validate": "my_app.api.get_summary"}}',
                'override_doctype_class = {"Sales Invoice": "my_app.overrides.CustomSalesInvoice"}',
                "",
            ]
        ),
    )

    engine = FrappeEngine(storage_dir=str(root / ".cache"))
    engine.initialize(workspace_roots=[str(root)], configured_bench_path=str(root))
    engine.build_python_index()
    return engine, root


class TestFrappeSemanticTokens(unittest.TestCase):
    """Verify Python, hooks.py, JS, UTF-16, and security behavior of FrappeSemanticTokenizer."""

    def test_python_doctype_field_custom_endpoint_and_whitelist_augment(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            engine, root = _build_sample_bench(pathlib.Path(tmp))
            try:
                dep = DepInspector(engine)
                merger = SchemaMerger(engine, dep_inspector=dep)
                tokenizer = FrappeSemanticTokenizer(engine, schema_merger=merger, dep_inspector=dep)

                code = "\n".join(
                    [
                        "import frappe",
                        "",
                        "@frappe.whitelist(allow_guest=True)",
                        "def run_check(inv_name):",
                        '    doc = frappe.get_doc("Sales Invoice", inv_name)',
                        '    rows = frappe.get_all("Sales Invoice", fields=["customer", "custom_tax_code", "bogus_field"], filters={"status": "Paid"})',
                        '    missing = frappe.get_doc("Nonexistent DocType", inv_name)',
                        '    frappe.call("my_app.api.get_summary")',
                        '    # 🚀 emoji prefix -> doc2 = frappe.get_doc("Sales Invoice", inv_name)',
                        '    x = "🚀"; y = frappe.get_doc("Sales Invoice", inv_name)',
                    ]
                )
                spans = tokenizer.tokenize_python(code, file_path=str(root / "apps" / "my_app" / "my_app" / "check.py"))

                # 1. @frappe.whitelist(allow_guest=True) function uses augment mode to preserve Pylance tokens
                wl = [s for s in spans if s.line == 3 and s.merge_mode == "augment"]
                self.assertEqual(len(wl), 1)
                self.assertEqual(wl[0].token_type, "function")
                self.assertEqual(wl[0].modifiers, ("declaration", "frappeWhitelisted", "frappeGuest"))
                self.assertEqual(code.splitlines()[3][wl[0].start_char : wl[0].start_char + wl[0].length], "run_check")

                # 2. Verified DocType inside quotes excludes surrounding quote characters
                dt_line4 = [s for s in spans if s.line == 4]
                self.assertEqual(len(dt_line4), 1)
                self.assertEqual(dt_line4[0].token_type, "frappeDocType")
                self.assertEqual(
                    code.splitlines()[4][dt_line4[0].start_char : dt_line4[0].start_char + dt_line4[0].length],
                    "Sales Invoice",
                )

                # 3. Standard field, custom field (+ frappeCustom), and filter key; invalid field skipped
                line5 = [s for s in spans if s.line == 5]
                line5_texts = [
                    (
                        code.splitlines()[5][s.start_char : s.start_char + s.length],
                        s.token_type,
                        s.modifiers,
                    )
                    for s in line5
                ]
                self.assertIn(("Sales Invoice", "frappeDocType", ()), line5_texts)
                self.assertIn(("customer", "frappeField", ()), line5_texts)
                self.assertIn(("custom_tax_code", "frappeField", ("frappeCustom",)), line5_texts)
                self.assertIn(("status", "frappeField", ()), line5_texts)
                self.assertFalse(any(t[0] == "bogus_field" for t in line5_texts))

                # 4. Nonexistent DocType emits no semantic token
                self.assertEqual([s for s in spans if s.line == 6], [])

                # 5. Verified whitelisted endpoint path in frappe.call
                line7 = [s for s in spans if s.line == 7]
                self.assertEqual(len(line7), 1)
                self.assertEqual(line7[0].token_type, "frappeEndpoint")
                self.assertEqual(line7[0].modifiers, ("frappeWhitelisted", "frappeGuest"))

                # 6. UTF-16 alignment with non-BMP emoji earlier on the same line (🚀 = 2 UTF-16 code units)
                line9 = [s for s in spans if s.line == 9]
                self.assertEqual(len(line9), 1)
                line9_str = code.splitlines()[9]
                py_idx = line9_str.index("Sales Invoice")
                expected_u16_start = len(line9_str[:py_idx].encode("utf-16-le")) // 2
                self.assertEqual(line9[0].start_char, expected_u16_start)
                self.assertEqual(line9[0].length, len("Sales Invoice"))
            finally:
                engine.close()

    def test_hooks_py_and_js_client_script_tokens(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            engine, root = _build_sample_bench(pathlib.Path(tmp))
            try:
                dep = DepInspector(engine)
                merger = SchemaMerger(engine, dep_inspector=dep)
                tokenizer = FrappeSemanticTokenizer(engine, schema_merger=merger, dep_inspector=dep)

                hooks_path = root / "apps" / "my_app" / "my_app" / "hooks.py"
                hooks_spans = tokenizer.tokenize_file(str(hooks_path), language_id="python")
                hooks_types = {s.token_type for s in hooks_spans}
                self.assertIn("frappeDocType", hooks_types)
                self.assertIn("frappeHook", hooks_types)
                self.assertIn("frappeEndpoint", hooks_types)
                self.assertIn("class", hooks_types)

                js_code = "\n".join(
                    [
                        'frappe.ui.form.on("Sales Invoice", {',
                        "    refresh(frm) {",
                        '        frm.set_value("custom_tax_code", "GST");',
                        '        frappe.call({ method: "my_app.api.get_summary" });',
                        '        frm.call("recalc");',
                        "    },",
                        "    custom_tax_code(frm) {},",
                        "});",
                    ]
                )
                js_spans = tokenizer.tokenize_js(
                    js_code, file_path=str(root / "apps" / "my_app" / "my_app" / "si.js")
                )
                js_lines = js_code.splitlines()
                extracted = [
                    (js_lines[s.line][s.start_char : s.start_char + s.length], s.token_type, s.modifiers)
                    for s in js_spans
                ]
                self.assertIn(("Sales Invoice", "frappeDocType", ()), extracted)
                self.assertIn(("refresh", "frappeHook", ()), extracted)
                self.assertIn(("custom_tax_code", "frappeField", ("frappeCustom",)), extracted)
                self.assertIn(("my_app.api.get_summary", "frappeEndpoint", ("frappeWhitelisted", "frappeGuest")), extracted)
                self.assertIn(("recalc", "frappeEndpoint", ("frappeWhitelisted",)), extracted)

                # Sensitive path must return empty tokens
                secret_spans = tokenizer.tokenize_file(str(root / "sites" / "site_config.json"))
                self.assertEqual(secret_spans, [])
            finally:
                engine.close()

    def test_lsp_semantic_tokens_endpoint_contract(self) -> None:
        import asyncio  # pylint: disable=import-outside-toplevel
        import inspect  # pylint: disable=import-outside-toplevel
        import lsp_server  # pylint: disable=import-error,import-outside-toplevel

        # Request handlers must be async so pygls tracks them in _request_futures
        for handler in (
            lsp_server.suggest_completion,
            lsp_server.provide_hover,
            lsp_server.provide_definition,
            lsp_server.provide_code_lens,
            lsp_server.provide_code_actions,
            lsp_server.provide_frappe_semantic_tokens,
        ):
            self.assertTrue(
                inspect.iscoroutinefunction(handler),
                f"{handler.__name__} must be async to support non-blocking execution & cancellation",
            )

        # Missing or invalid params should never raise
        self.assertEqual(asyncio.run(lsp_server.provide_frappe_semantic_tokens(None)), {"tokens": []})
        self.assertEqual(asyncio.run(lsp_server.provide_frappe_semantic_tokens({})), {"tokens": []})


if __name__ == "__main__":
    unittest.main()

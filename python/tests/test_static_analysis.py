"""Tests for static analyzers (parso, JS, hooks.py, dependencies), fuzzing, and LSP helpers."""

from __future__ import annotations

import json
import pathlib
import random
import sys
import tempfile
import unittest

import lsprotocol.types as lsp
from pygls.workspace import TextDocument

PYTHON_DIR = pathlib.Path(__file__).resolve().parent.parent
BUNDLED_LIBS_DIR = PYTHON_DIR.parent / "bundled" / "libs"

if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))
if BUNDLED_LIBS_DIR.is_dir() and str(BUNDLED_LIBS_DIR) not in sys.path:
    sys.path.append(str(BUNDLED_LIBS_DIR))

from frappe_engine import (  # pylint: disable=import-error,wrong-import-position
    DepInspector,
    FrappeEngine,
    analyze_js,
    analyze_python,
    evaluate_bench_hooks,
    evaluate_hooks_text,
    extract_call_at_position,
)
from frappe_engine.diagnostics.context import ValidationRequest  # pylint: disable=import-error,wrong-import-position
from frappe_engine.diagnostics.service import ValidationService  # pylint: disable=import-error,wrong-import-position
from frappe_engine.models import AnalysisSource, SnippetRevision, SourceLanguage, digest_source_text  # pylint: disable=import-error,wrong-import-position
from frappe_vscode import FRAPPE_PARSER  # pylint: disable=import-error,wrong-import-position
from frappe_vscode.doc_type_helpers import (  # pylint: disable=import-error,wrong-import-position
    FrappeSuggestionHelper,
)


def _write(path: pathlib.Path, content: str) -> pathlib.Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


class TestStaticAnalysis(unittest.TestCase):
    """Verify parso, JS scanner, hooks evaluator, dep_inspector, fuzz resilience, and completions."""

    def test_parso_broken_class_and_half_typed_call_recovery(self) -> None:
        broken_code = '''
import frappe
from frappe import get_doc as gd

class SalesInvoice(Document)  # missing colon intentionally
    @frappe.whitelist(allow_guest=True)
    def submit_invoice(self, customer: str, amount: float = 0.0) -> dict:
        """Submit invoice helper."""
        doc = gd("Sales Invoice", "SINV-001")
        val = frappe.db.get_value("Sales Invoice", "SINV-001", "grand_total")
        half = frappe.db.get_value("Sales Invoice", 
'''
        res = analyze_python(broken_code, file_path="sales_invoice.py")
        self.assertGreaterEqual(len(res.syntax_errors), 1)

        # Method inside broken class is still recovered
        all_fn_names = [f.name for f in res.functions] + [
            m.name for c in res.classes for m in c.methods
        ]
        self.assertIn("submit_invoice", all_fn_names)

        wl_funcs = [
            f
            for f in (res.functions + [m for c in res.classes for m in c.methods])
            if f.name == "submit_invoice"
        ]
        self.assertTrue(wl_funcs[0].is_whitelisted)
        self.assertTrue(wl_funcs[0].allow_guest)
        self.assertEqual(wl_funcs[0].docstring, "Submit invoice helper.")

        callees = [c.callee for c in res.frappe_calls]
        self.assertIn("frappe.get_doc", callees)
        self.assertIn("frappe.db.get_value", callees)
        incomplete_calls = [c for c in res.frappe_calls if c.is_incomplete]
        self.assertGreaterEqual(len(incomplete_calls), 1)
        self.assertEqual(incomplete_calls[0].doctype_arg, "Sales Invoice")

    @unittest.skipUnless(sys.version_info >= (3, 12), "Native type aliases require Python 3.12 or later")
    def test_python_syntax_diagnostics_accept_type_aliases_in_init(self) -> None:
        source = (
            'raise AssertionError("static analysis must never execute this module")\n'
            'type ConfType = dict[str, object]\n'
            'type Sessions[T] = list[T]\n'
        )
        svc = ValidationService()
        ok_src = AnalysisSource(
            canonical_path="app/__init__.py",
            origin="snippet",
            language=SourceLanguage.PYTHON,
            text=source,
            revision=SnippetRevision("ok", digest_source_text(source)),
            source_generation=0,
        )
        self.assertFalse(any(
            d.rule_id == "FR-SYS-001"
            for d in svc.validate(ValidationRequest(source=ok_src, py_version=(3, 12))).findings
        ))

        bad_text = source + "answer =\n"
        bad_src = AnalysisSource(
            canonical_path="app/__init__.py",
            origin="snippet",
            language=SourceLanguage.PYTHON,
            text=bad_text,
            revision=SnippetRevision("bad", digest_source_text(bad_text)),
            source_generation=0,
        )
        diagnostics = svc.validate(ValidationRequest(source=bad_src, py_version=(3, 12))).findings
        syntax = [item for item in diagnostics if item.rule_id == "FR-SYS-001"]
        self.assertTrue(syntax)
        self.assertGreaterEqual(syntax[0].primary_span.end, syntax[0].primary_span.start)

        older = analyze_python(source, file_path="app/__init__.py", py_version=(3, 11))
        self.assertEqual([error.line for error in older.syntax_errors], [2])

    def test_js_analyzer_handles_broken_syntax_and_cur_frm(self) -> None:
        broken_js = """
// comment with cur_frm ignored
const s = "cur_frm inside string ignored";
frappe.ui.form.on("Sales Invoice", {
    refresh(frm) {
        cur_frm.set_df_property("customer", "read_only", 1);
        frappe.call({ method: "my_app.api.ping" });
        const unclosed = "oops
"""
        res = analyze_js(broken_js, file_path="sales_invoice.js")
        self.assertEqual([h.doctype for h in res.form_handlers], ["Sales Invoice"])
        self.assertEqual(len(res.cur_frm_usages), 1)
        self.assertGreaterEqual(len(res.syntax_errors), 1)
        self.assertIn("frappe.call", [c.callee for c in res.calls])

    def test_hooks_evaluator_static_and_opaque_fallback(self) -> None:
        code = '''
from . import __version__ as app_version
app_name = "my_app"
doc_events = {
    "Sales Invoice": {
        "validate": f"{app_name}.events.validate_si",
    }
}
doc_events["Customer"] = {"on_update": [app_name + ".events.update_cust"]}
doc_events.update({"*": {"on_trash": "my_app.events.audit"}})
fixtures = ["Custom Field"]
fixtures += [{"dt": "Property Setter", "filters": [["module", "=", "Custom"]]}]
override_doctype_class = {"Sales Invoice": get_dynamic_override()}
'''
        hooks_dict, opaques = evaluate_hooks_text(
            code, app_name="my_app", file_path="hooks.py", app_version="1.2.3"
        )
        self.assertEqual(hooks_dict["doc_events"]["Sales Invoice"]["validate"], "my_app.events.validate_si")
        self.assertEqual(hooks_dict["doc_events"]["Customer"]["on_update"], ["my_app.events.update_cust"])
        self.assertEqual(hooks_dict["doc_events"]["*"]["on_trash"], "my_app.events.audit")
        self.assertEqual(len(hooks_dict["fixtures"]), 2)
        self.assertEqual(len(opaques), 1)
        self.assertEqual(opaques[0].hook_name, "override_doctype_class")

    def test_hooks_multi_app_precedence_with_live_bench(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bench = pathlib.Path(tmp) / "bench"
            _write(bench / "Procfile", "web: bench serve\n")
            _write(bench / "sites" / "apps.txt", "frappe\napp_one\napp_two\n")
            _write(bench / "apps" / "frappe" / "frappe" / "hooks.py", "doc_events = {}\n")
            _write(
                bench / "apps" / "app_one" / "app_one" / "hooks.py",
                'doc_events = {"Sales Invoice": {"validate": "app_one.si.val"}}\n'
                'override_doctype_class = {"Sales Invoice": "app_one.si.CustomSI1"}\n',
            )
            _write(
                bench / "apps" / "app_two" / "app_two" / "hooks.py",
                'doc_events = {"Sales Invoice": {"validate": ["app_two.si.val2"]}}\n'
                'override_doctype_class = {"Sales Invoice": "app_two.si.CustomSI2"}\n',
            )

            engine = FrappeEngine(storage_dir=str(pathlib.Path(tmp) / "storage"))
            try:
                engine.initialize([str(bench)])
                merged = evaluate_bench_hooks(engine)
                si_validate = merged.doc_events["Sales Invoice"]["validate"]
                self.assertEqual(
                    [e.target for e in si_validate],
                    ["app_one.si.val", "app_two.si.val2"],
                )
                chain = merged.override_doctype_class["Sales Invoice"]
                self.assertEqual(len(chain.entries), 2)
                self.assertEqual(chain.effective_winner.target, "app_two.si.CustomSI2")
            finally:
                engine.close()

    def test_dep_inspector_resolves_reexports_without_executing_init(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench = root / "bench"
            _write(bench / "Procfile", "web: bench serve\n")
            _write(bench / "sites" / "apps.txt", "trap_pkg\n")
            _write(
                bench / "apps" / "trap_pkg" / "trap_pkg" / "__init__.py",
                '__version__ = "2.5.0"\n'
                "from .sub.api import get_balance\n"
                'raise RuntimeError("MUST NEVER EXECUTE __init__.py")\n',
            )
            _write(
                bench / "apps" / "trap_pkg" / "trap_pkg" / "sub" / "__init__.py",
                'raise RuntimeError("MUST NEVER EXECUTE sub/__init__.py")\n',
            )
            _write(
                bench / "apps" / "trap_pkg" / "trap_pkg" / "sub" / "api.py",
                'def get_balance(account: str, date: str | None = None) -> float:\n'
                '    """Return account balance."""\n'
                "    return 0.0\n",
            )

            engine = FrappeEngine(storage_dir=str(root / "storage"))
            try:
                engine.initialize([str(bench)])
                inspector = DepInspector(engine)
                resolved = inspector.resolve_symbol("trap_pkg.get_balance")
                self.assertTrue(resolved["found"])
                self.assertEqual(resolved["kind"], "function")
                self.assertIn("account: str", resolved["signature"])
                self.assertEqual(resolved["docstring"], "Return account balance.")
                self.assertEqual(resolved["app_version"], "2.5.0")
                self.assertEqual(resolved["reexported_as"], "trap_pkg.get_balance")

                # Unsaved buffer must take precedence over SQLite cache and never poison cache
                api_py = bench / "apps" / "trap_pkg" / "trap_pkg" / "sub" / "api.py"
                engine.set_buffer(
                    str(api_py),
                    'def get_balance(account: str) -> float:\n    return 0.0\n\ndef unsaved_helper():\n    return 42\n',
                    "python",
                    version=2,
                )
                live_res = inspector.resolve_symbol("trap_pkg.sub.api.unsaved_helper")
                self.assertTrue(live_res["found"])
                engine.remove_buffer(str(api_py))
                reverted_res = inspector.resolve_symbol("trap_pkg.sub.api.unsaved_helper")
                self.assertFalse(reverted_res["found"])
            finally:
                engine.close()

    def test_parso_lsp_completion_on_incomplete_line(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bench = pathlib.Path(tmp) / "bench"
            _write(bench / "Procfile", "web: bench serve\n")
            _write(bench / "sites" / "apps.txt", "frappe\n")
            _write(bench / "apps" / "frappe" / "frappe" / "modules.txt", "Core\n")
            _write(
                bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "sales_invoice" / "sales_invoice.json",
                json.dumps(
                    {
                        "name": "Sales Invoice",
                        "module": "Core",
                        "fields": [{"fieldname": "customer", "fieldtype": "Link", "label": "Customer"}],
                    }
                ),
            )
            FRAPPE_PARSER.engine = FrappeEngine(storage_dir=str(pathlib.Path(tmp) / "storage"))
            try:
                FRAPPE_PARSER.engine.initialize([str(bench)])
                FRAPPE_PARSER.sync_from_snapshot()

                code = 'def f():\n    x = frappe.get_doc("Sal'
                ctx = extract_call_at_position(code, 2, len('    x = frappe.get_doc("Sal'))
                self.assertIsNotNone(ctx)
                self.assertEqual(ctx.callee, "frappe.get_doc")
                self.assertEqual(ctx.prefix, "Sal")
                self.assertTrue(ctx.within_string)

                doc = TextDocument(uri="file:///test.py", source=code, language_id="python")
                completions = FrappeSuggestionHelper(
                    lsp.Position(line=1, character=len('    x = frappe.get_doc("Sal')),
                    doc,
                    FRAPPE_PARSER,
                )
                labels = [item.label for item in completions.items]
                self.assertIn("Sales Invoice", labels)
            finally:
                FRAPPE_PARSER.engine.close()

    def test_broken_syntax_fuzz_never_raises(self) -> None:
        rng = random.Random(42)
        py_sample = (
            'import frappe\nclass Invoice(Document):\n    @frappe.whitelist(allow_guest=True)\n'
            '    def validate(self):\n        x = frappe.db.get_value("Sales Invoice", self.name, ["customer"])\n'
        )
        js_sample = (
            'frappe.ui.form.on("Sales Invoice", {\n'
            '  refresh(frm) { cur_frm.set_value("a", "b"); frappe.call({method: "x.y"}); }\n});\n'
        )
        hooks_sample = (
            'app_name = "my_app"\ndoc_events = {"Sales Invoice": {"validate": f"{app_name}.x.y"}}\n'
            'doc_events["Customer"] = {"on_update": foo()}\n'
        )
        for _ in range(40):
            cut_py = rng.randint(0, len(py_sample))
            analyze_python(py_sample[:cut_py], file_path="fuzz.py")
            cut_js = rng.randint(0, len(js_sample))
            analyze_js(js_sample[:cut_js], file_path="fuzz.js")
            cut_hk = rng.randint(0, len(hooks_sample))
            evaluate_hooks_text(hooks_sample[:cut_hk], app_name="my_app", file_path="hooks.py")

    def test_parso_filters_decorators_js_lexing_and_autocomplete(self) -> None:
        from frappe_vscode import ROUTER
        from frappe_vscode.utils import GetDocTypeCompletion

        # M4: regex anchoring and missing-DocType guard
        self.assertIsNone(ROUTER.get_handler("frappe.get_doc_extra"))
        self.assertIsNone(ROUTER.get_handler("frappe.db.count_rows"))
        self.assertIsNone(GetDocTypeCompletion("DoesNotExist", FRAPPE_PARSER))

        # M10: nested filters, @ip_whitelist false positive, import aliases, SQL literal + vs query=
        py_code = (
            'import frappe as f\n'
            'def ip_whitelist(fn): return fn\n'
            '@ip_whitelist\n'
            'def not_api(): pass\n'
            '@f.whitelist(allow_guest=True)\n'
            'def real_api():\n'
            '    f.get_all("Sales Invoice", filters=[["status", "=", "Draft"], ["Sales Invoice Item", "item_code", "=", "X"]])\n'
            '    f.db.sql("SELECT name " + "FROM `tabUser`")\n'
            '    f.db.sql(query=f"SELECT {1}")\n'
        )
        res = analyze_python(py_code, file_path="m10.py")
        fn_map = {fn.name: fn for fn in res.functions}
        self.assertFalse(fn_map["not_api"].is_whitelisted)
        self.assertTrue(fn_map["real_api"].is_whitelisted)
        self.assertTrue(fn_map["real_api"].allow_guest)
        all_call = next(c for c in res.frappe_calls if c.callee == "frappe.get_all")
        self.assertEqual(all_call.field_args, ("status",))
        self.assertIn(("Sales Invoice Item", "item_code"), all_call.filter_field_targets)
        sql_calls = [c for c in res.frappe_calls if c.callee == "frappe.db.sql"]
        self.assertFalse(sql_calls[0].sql_arg_is_unsafe)
        self.assertTrue(sql_calls[1].sql_arg_is_unsafe)

        # M10: extract_call_at_position with import alias, dict filters, escaped quote, spaces around =
        cursor_src = (
            'import frappe as f\n'
            'f.get_list("Sales \\"Invoice\\"", filters={"a": 1, "b": 2}, fields = ["cus'
        )
        ctx = extract_call_at_position(cursor_src, 2, len('f.get_list("Sales \\"Invoice\\"", filters={"a": 1, "b": 2}, fields = ["cus'))
        self.assertIsNotNone(ctx)
        self.assertEqual(ctx.callee, "frappe.get_list")
        self.assertTrue(ctx.in_fields_list)
        self.assertEqual(ctx.prefix, "cus")

        # M11: hooks evaluator comment filtering and literal_eval guard
        hooks_src = (
            '# doc_events = {"Ignored": {}}\n'
            'def helper():\n'
            '    # doc_events mentioned in comment only\n'
            '    x = 1\n'
            'doc_events = {"Sales Invoice": {"validate": "app.fn"}}\n'
        )
        hdict, hopaques = evaluate_hooks_text(hooks_src, app_name="app", file_path="hooks.py")
        self.assertEqual(hopaques, [])
        self.assertIn("Sales Invoice", hdict["doc_events"])
        # Unclosed string literal inside hooks.py never raises uncaught SyntaxError
        evaluate_hooks_text('doc_events = {"a": "unterminated\\x', app_name="app", file_path="hooks.py")

        # L6: JS template literal expression & control-flow regex vs division
        js_src = (
            'const msg = `hello ${cur_frm.doc.name}`;\n'
            'if (ok) /abc/.test(msg);\n'
            'const ratio = (a + b) / 2;\n'
        )
        js_res = analyze_js(js_src, file_path="test.js")
        self.assertEqual(len(js_res.cur_frm_usages), 1)
        self.assertEqual(js_res.syntax_errors, [])

        # M3: merged custom fields + per-callee kwargs in completion
        with tempfile.TemporaryDirectory() as tmp:
            bench = pathlib.Path(tmp) / "bench"
            _write(bench / "Procfile", "web: bench serve\n")
            _write(bench / "sites" / "apps.txt", "frappe\n")
            _write(bench / "apps" / "frappe" / "frappe" / "modules.txt", "Core\n")
            _write(
                bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "note" / "note.json",
                json.dumps({"name": "Note", "module": "Core", "fields": [{"fieldname": "title", "fieldtype": "Data"}]}),
            )
            _write(
                bench / "apps" / "frappe" / "frappe" / "fixtures" / "cf.json",
                json.dumps([{"doctype": "Custom Field", "dt": "Note", "fieldname": "custom_priority", "fieldtype": "Data"}]),
            )
            FRAPPE_PARSER.engine = FrappeEngine(storage_dir=str(pathlib.Path(tmp) / "storage"))
            try:
                FRAPPE_PARSER.engine.initialize([str(bench)])
                FRAPPE_PARSER.sync_from_snapshot()
                code_f = 'frappe.get_list("Note", fields=["cust'
                doc_f = TextDocument(uri="file:///c.py", source=code_f, language_id="python")
                comp_f = FrappeSuggestionHelper(lsp.Position(line=0, character=len(code_f)), doc_f, FRAPPE_PARSER)
                self.assertIn("custom_priority", [i.label for i in comp_f.items])

                code_kw = 'frappe.db.set_value("Note", "N-1", "title", "hi", '
                doc_kw = TextDocument(uri="file:///k.py", source=code_kw, language_id="python")
                comp_kw = FrappeSuggestionHelper(lsp.Position(line=0, character=len(code_kw)), doc_kw, FRAPPE_PARSER)
                kw_labels = {i.label for i in comp_kw.items}
                self.assertIn("update_modified", kw_labels)
                self.assertNotIn("or_filters", kw_labels)
            finally:
                FRAPPE_PARSER.engine.close()

    def test_python_attribute_inference_child_tables_js_context_and_hooks_reverse(self) -> None:
        from frappe_engine import (
            SchemaMerger,
            extract_js_cursor_context,
            extract_python_attribute_context,
            get_doctype_hooks,
        )

        with tempfile.TemporaryDirectory() as tmp:
            bench = pathlib.Path(tmp) / "bench"
            _write(bench / "Procfile", "web: bench serve\n")
            _write(bench / "sites" / "apps.txt", "erpnext\nmy_app\n")
            _write(bench / "apps" / "erpnext" / "erpnext" / "modules.txt", "Accounts\n")
            _write(
                bench / "apps" / "erpnext" / "erpnext" / "accounts" / "doctype" / "sales_invoice" / "sales_invoice.json",
                json.dumps(
                    {
                        "name": "Sales Invoice",
                        "module": "Accounts",
                        "fields": [
                            {"fieldname": "customer", "fieldtype": "Link", "options": "Customer"},
                            {"fieldname": "items", "fieldtype": "Table", "options": "Sales Invoice Item"},
                        ],
                    }
                ),
            )
            _write(
                bench / "apps" / "erpnext" / "erpnext" / "accounts" / "doctype" / "sales_invoice_item" / "sales_invoice_item.json",
                json.dumps(
                    {
                        "name": "Sales Invoice Item",
                        "module": "Accounts",
                        "istable": 1,
                        "fields": [
                            {"fieldname": "item_code", "fieldtype": "Link", "options": "Item"},
                            {"fieldname": "qty", "fieldtype": "Float"},
                        ],
                    }
                ),
            )
            _write(
                bench / "apps" / "my_app" / "my_app" / "hooks.py",
                'doc_events = {"Sales Invoice": {"validate": "my_app.ev.val"}}\n'
                'doctype_js = {"Sales Invoice": "public/js/si.js"}\n',
            )
            _write(
                bench / "apps" / "my_app" / "my_app" / "fixtures" / "cf.json",
                json.dumps(
                    [
                        {
                            "doctype": "Custom Field",
                            "dt": "Sales Invoice Item",
                            "fieldname": "custom_batch",
                            "fieldtype": "Data",
                        }
                    ]
                ),
            )

            FRAPPE_PARSER.engine = FrappeEngine(storage_dir=str(pathlib.Path(tmp) / "storage"))
            try:
                FRAPPE_PARSER.engine.initialize([str(bench)])
                FRAPPE_PARSER.sync_from_snapshot()
                merger = SchemaMerger(FRAPPE_PARSER.engine)

                # Controller self + local get_doc + child table loop variable
                py_src = (
                    'import frappe\n'
                    'class SalesInvoice:\n'
                    '    def validate(self):\n'
                    '        inv = frappe.get_doc("Sales Invoice", "SINV-1")\n'
                    '        for row in inv.items:\n'
                    '            x = row.it\n'
                )
                attr_ctx = extract_python_attribute_context(
                    py_src,
                    6,
                    len('            x = row.it'),
                    controller_doctype="Sales Invoice",
                    schema_merger=merger,
                )
                self.assertIsNotNone(attr_ctx)
                self.assertEqual(attr_ctx.doctype, "Sales Invoice Item")
                self.assertTrue(attr_ctx.is_child_row)
                self.assertEqual(attr_ctx.prefix, "it")

                # Dotted child table field completion in frappe.get_all
                code_child = 'frappe.get_all("Sales Invoice", fields=["items.cu'
                doc_child = TextDocument(uri="file:///c.py", source=code_child, language_id="python")
                comp_child = FrappeSuggestionHelper(
                    lsp.Position(line=0, character=len(code_child)), doc_child, FRAPPE_PARSER
                )
                labels = [i.label for i in comp_child.items]
                self.assertIn("items.custom_batch", labels)

                # JS client script context extraction
                js_src_incomplete = (
                    'frappe.ui.form.on("Sales Invoice", {\n'
                    '    refresh(frm) {\n'
                    '        frm.set_value("cu\n'
                    '        frm.doc.cust\n'
                    '        frappe.call({ method: "my_app.a\n'
                )
                c_field = extract_js_cursor_context(js_src_incomplete, 3, len('        frm.set_value("cu'))
                self.assertEqual((c_field.kind, c_field.doctype, c_field.prefix), ("frm_field", "Sales Invoice", "cu"))
                c_doc = extract_js_cursor_context(js_src_incomplete, 4, len('        frm.doc.cust'))
                self.assertEqual((c_doc.kind, c_doc.doctype, c_doc.prefix), ("frm_doc_attr", "Sales Invoice", "cust"))
                c_call = extract_js_cursor_context(js_src_incomplete, 5, len('        frappe.call({ method: "my_app.a'))
                self.assertEqual((c_call.kind, c_call.prefix), ("call_method", "my_app.a"))

                js_src_key = (
                    'frappe.ui.form.on("Sales Invoice", {\n'
                    '    refresh(frm) {\n'
                    '        frappe.call({ method: "my_app.api.ping" });\n'
                    '    },\n'
                    '    val\n'
                    '});\n'
                )
                c_key = extract_js_cursor_context(js_src_key, 5, len('    val'))
                self.assertIsNotNone(c_key)
                self.assertEqual((c_key.kind, c_key.doctype, c_key.prefix), ("handler_key", "Sales Invoice", "val"))

                # Reverse hooks index
                dt_hooks = get_doctype_hooks(FRAPPE_PARSER.engine, "Sales Invoice")
                self.assertEqual(len(dt_hooks["doc_events"]), 1)
                self.assertEqual(len(dt_hooks["doctype_js"]), 1)
                self.assertEqual(dt_hooks["total_count"], 2)
            finally:
                FRAPPE_PARSER.engine.close()


if __name__ == "__main__":
    unittest.main()

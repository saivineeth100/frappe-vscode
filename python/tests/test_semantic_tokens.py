"""Tests for FrappeSemanticTokenizer and the frappe/semanticTokens LSP handler."""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

PYTHON_DIR = pathlib.Path(__file__).resolve().parent.parent
BUNDLED_LIBS_DIR = PYTHON_DIR.parent / "bundled" / "libs"

if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))
if BUNDLED_LIBS_DIR.is_dir() and str(BUNDLED_LIBS_DIR) not in sys.path:
    sys.path.append(str(BUNDLED_LIBS_DIR))

from frappe_engine import DepInspector, FrappeEngine, FrappeSemanticTokenizer, SchemaMerger  # pylint: disable=import-error,wrong-import-position


from frappe_engine import js_analyzer
from frappe_engine.hooks_evaluator import evaluate_hooks_text
from frappe_engine.parso_analyzer import (
    analyze_python,
    extract_call_at_position,
    extract_python_attribute_context,
)
from frappe_engine.python_source import get_parso_grammar, python_source
from frappe_engine.registry import RemovalInfo, VersionDelta, build_registry
from frappe_engine.diagnostics.context import ValidationRequest
from frappe_engine.diagnostics.engine_lookup import EngineLookupAdapter
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.models import AnalysisSource, BufferRevision, SnippetRevision, SourceLanguage, digest_source_text
from frappe_lsp.diagnostic_mapping import classify_language, classify_source_role


def _validate_file(engine: FrappeEngine, path: str):
    text, _ = engine.get_text(path)
    lang = classify_language(path) or SourceLanguage.PYTHON
    snap = engine.get_snapshot()
    src = AnalysisSource(
        canonical_path=path,
        origin="live_editor",
        language=lang,
        text=text,
        revision=BufferRevision(1, 1, snap.buffer_revision, digest_source_text(text)),
        source_generation=snap.buffer_revision,
    )
    return ValidationService().validate(
        ValidationRequest(
            source=src,
            registry=engine.get_registry(),
            py_version=snap.discovery.python_version,
            lookup=EngineLookupAdapter(engine),
        )
    ).findings


def _validate_snippet(engine: FrappeEngine, code: str, language: str):
    lang = SourceLanguage(language)
    snap = engine.get_snapshot()
    rel_path = "snippet.js" if lang is SourceLanguage.JAVASCRIPT else "snippet.py"
    src = AnalysisSource(
        canonical_path=None,
        origin="snippet",
        language=lang,
        text=code,
        revision=SnippetRevision("test", digest_source_text(code)),
        source_generation=0,
    )
    return ValidationService().validate(
        ValidationRequest(
            source=src,
            rel_path=rel_path,
            registry=engine.get_registry(),
            py_version=snap.discovery.python_version,
            lookup=EngineLookupAdapter(engine),
        )
    ).findings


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


class TestSharedAnalysis(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.engine, self.root = _build_sample_bench(pathlib.Path(tmp.name))
        self.addCleanup(self.engine.close)
        self.tokenizer = FrappeSemanticTokenizer(self.engine)
        self.path = self.root / "apps" / "my_app" / "my_app" / "check.py"

    def test_aliases_and_literals_across_features(self):
        code = """import frappe as f
db = f.db
get = db.get_value
read = get
DT = "Sales Invoice"
FIELD = "customer"
COLS = [FIELD, "bogus"]
filters = [["status", "in", ["customer", "grand_total"]]]
read(DT, filters, COLS)"""
        (call,) = analyze_python(code).frappe_calls
        self.assertEqual(call.callee, "frappe.db.get_value")
        self.assertEqual(call.doctype_arg, "Sales Invoice")
        self.assertEqual(set(call.field_args), {"status", "customer", "bogus"})
        spans = self.tokenizer.tokenize_python(code)
        self.assertEqual(
            [(s.line, s.token_type) for s in spans],
            [
                (4, "frappeDocType"),
                (5, "frappeField"),
                (7, "frappeField"),
            ],
        )
        self.engine.set_buffer(str(self.path), code, "python", 1)
        errors = _validate_file(self.engine, str(self.path))
        self.assertEqual([d.rule_id for d in errors], ["FR-DT-002"])
        self.assertIn("bogus", errors[0].message)
        incomplete = code.rsplit(",", 1)[0] + ', "cu'
        cursor = extract_call_at_position(incomplete, 9, len(incomplete.splitlines()[-1]))
        self.assertEqual(
            (cursor.callee, cursor.doctype_arg, cursor.prefix), (call.callee, "Sales Invoice", "cu")
        )

    def test_shadowed_dynamic_and_unrelated_methods(self):
        code = """from frappe import get_doc as load
from other import frappe
from other import whitelist
@whitelist()
def f(load):
    return load("Sales Invoice")
frappe.get_doc("Sales Invoice")
other.frappe.get_doc("Sales Invoice")
get_doc("Sales Invoice")
load = something_else
load("Sales Invoice")
"""
        self.assertFalse(analyze_python(code).frappe_calls)
        self.assertFalse(self.tokenizer.tokenize_python(code))
        self.assertIsNone(extract_call_at_position(code, 7, 19))
        code = """from frappe import get_all as fetch
dt = "Sales Invoice"
cols = ["customer"]
alias = cols
alias.clear()
fetch(dt, fields=cols)
if condition:
    dt = "Other"
fetch(dt, fields=["status"])
"""
        a, b = analyze_python(code).frappe_calls
        self.assertFalse(a.field_args)
        self.assertTrue(b.doctype_is_dynamic)
        self.assertEqual([s.token_type for s in self.tokenizer.tokenize_python(code)], ["frappeDocType"])

    def test_decorators_and_bound_document(self):
        code = """from frappe import whitelist as public, get_doc as load
expose = public
@other
@expose(allow_guest=True)
async def endpoint():
    invoice = load("Sales Invoice", "INV")
    copy = invoice
    return copy.customer
"""
        spans = self.tokenizer.tokenize_python(code)
        self.assertEqual([s.token_type for s in spans], ["function", "frappeDocType", "frappeField"])
        self.assertIn("frappeGuest", spans[0].modifiers)
        self.assertEqual(extract_python_attribute_context(code, 8, 20).doctype, "Sales Invoice")

    def test_bound_document_method_keeps_original_receiver(self):
        code = """from frappe.model.document import get_doc as load
from frappe.query_builder import DocType as Table
invoice = load("Sales Invoice", "INV")
save = invoice.db_set
invoice = other()
field = "customer"
save(field, "New customer")
query = Table("Sales Invoice")
query.grand_total
other.db_set("status", "Open")
"""
        spans = self.tokenizer.tokenize_python(code)
        self.assertEqual(
            [(s.line, s.token_type) for s in spans],
            [
                (2, "frappeDocType"),
                (5, "frappeField"),
                (7, "frappeDocType"),
                (8, "frappeField"),
            ],
        )

    def test_one_parse_per_live_revision(self):
        import lsp_server

        version = self.engine.get_snapshot().discovery.python_version
        grammar = get_parso_grammar(version)
        controller = self.root / "apps/erpnext/erpnext/accounts/doctype/sales_invoice/sales_invoice.py"
        path = str(controller)
        code = f'# {self.root.name}\nimport frappe as f\ndoc = f.get_doc("Sales Invoice")\ndoc.customer\nclass SalesInvoice: pass\n'
        changed = code.replace("customer", "status")
        with patch.object(grammar, "parse", wraps=grammar.parse) as parse:
            self.engine.set_buffer(path, code, "python", 1)
            with ThreadPoolExecutor(max_workers=4) as pool:
                trees = list(pool.map(lambda _: python_source(code, version).tree, range(8)))
            self.assertTrue(all(t is trees[0] for t in trees))
            for i in range(80):
                python_source(f"# unrelated file {i}", version)
            self.tokenizer.tokenize_python(code, path)
            _validate_file(self.engine, path)
            extract_call_at_position(code, 3, 20, version)
            extract_python_attribute_context(code, 4, 8, py_version=version)
            evaluate_hooks_text(code, "my_app", path, py_version=version)
            with (
                patch.object(lsp_server.FRAPPE_PARSER, "engine", self.engine),
                patch.object(lsp_server, "DEP_INSPECTOR", DepInspector(self.engine)),
            ):
                self.assertTrue(lsp_server._compute_code_lens(controller.as_uri(), path, code))
            self.engine.set_buffer(path, changed, "python", 2)
            self.tokenizer.tokenize_python(changed, path)
            _validate_file(self.engine, path)
        sources = [c.args[0] for c in parse.call_args_list]
        self.assertEqual((sources.count(code), sources.count(changed)), (1, 1))

    def test_registry_change_reuses_syntax_but_rechecks_alias(self):
        source = 'from frappe import get_lazy_doc as load\nload("Sales Invoice", "S-1")'
        version = self.engine.get_snapshot().discovery.python_version
        before = analyze_python(source, py_version=version, registry=self.engine.get_registry())
        self.assertEqual(before.frappe_calls[0].doctype_arg, "Sales Invoice")
        self.assertEqual(len(self.tokenizer.tokenize_python(source)), 1)
        delta = VersionDelta(
            from_version=16,
            to_version=15,
            py_methods_remove={"frappe.get_lazy_doc": RemovalInfo(introduced_in="16")},
        )
        self.engine.set_registry_override(build_registry(15, deltas=(delta,)))
        grammar = get_parso_grammar(version)
        with patch.object(grammar, "parse", side_effect=AssertionError("unexpected reparse")):
            after = analyze_python(source, py_version=version, registry=self.engine.get_registry())
            self.assertIsNot(after, before)
            self.assertEqual(after.frappe_calls[0].callee, "frappe.get_lazy_doc")
            self.assertFalse(self.tokenizer.tokenize_python(source))
            self.assertIsNone(
                extract_call_at_position(source, 2, 8, version, registry=self.engine.get_registry())
            )

    def test_js_shared_scan_and_scoped_values(self):
        js = """const {get_list: list} = frappe.db;
const read = list;
const dt = "Sales Invoice";
const fields = ["customer", "bad"];
read(dt, {fields});
function test(frappe) { frappe.db.get_list("Sales Invoice"); }
other.frappe.db.get_list("Sales Invoice");
frappe.call({args: {method: "my_app.api.get_summary"}, method: "no.such"});
"""
        path = str(self.path.with_suffix(".js"))
        with patch.object(
            js_analyzer, "_extract_tree_sitter_facts", wraps=js_analyzer._extract_tree_sitter_facts
        ) as scan:
            spans = self.tokenizer.tokenize_js(js, path)
            analysis = js_analyzer.analyze_js(js, path, registry=self.engine.get_registry())
            js_analyzer.extract_js_cursor_context(
                js, 5, 12, file_path=path, registry=self.engine.get_registry()
            )
            self.engine.set_buffer(path, js, "javascript", 1)
            _validate_file(self.engine, path)
            self.assertEqual(scan.call_count, 1)
        self.assertEqual([(s.line, s.token_type) for s in spans], [(2, "frappeDocType"), (3, "frappeField")])
        self.assertEqual([c.callee for c in analysis.calls], ["frappe.db.get_list", "frappe.call"])
        self.assertEqual(analysis.calls[0].field_args, ("customer", "bad"))
        self.assertEqual(analysis.calls[1].callable_arg, "no.such")

    def test_js_arrow_shadowing_and_filter_values(self):
        js = """import {db as database} from "frappe";
const read = database.get_list;
const fn = read => read("Unknown");
const fn2 = (frappe) => { frappe.db.get_list("Unknown"); };
const filters = [["status", "in", ["grand_total", "customer"]]];
read("Sales Invoice", {filters});
frappe.ui.form.on("Sales Invoice", {refresh: form => form.doc.customer});
"""
        spans = self.tokenizer.tokenize_js(js)
        self.assertEqual(
            [s.token_type for s in spans],
            ["frappeField", "frappeDocType", "frappeDocType", "frappeHook", "frappeField"],
        )
        self.assertFalse(_validate_snippet(self.engine, js, "javascript"))
        foreign = 'import {frappe} from "unrelated"; frappe.db.get_list("Sales Invoice");'
        self.assertFalse(js_analyzer.analyze_js(foreign).calls)

    def test_form_fields_and_trigger_events(self):
        js = """frappe.ui.form.on("Sales Invoice", {
    async "refresh"(form) {
        const fields = ["customer", "custom_tax_code"];
        const toggle = form.toggle_enable;
        toggle(fields, true);
        form.refresh_field("grand_total");
        form.trigger("validate");
        form.trigger("status");
        form.trigger("unknown_event");
        form.trigger("customer", dynamicType);
        other.refresh_field("customer");
    }
});
frappe.ui.form.on("Missing", {refresh(form) { form.trigger("status"); }});
"""
        spans = self.tokenizer.tokenize_js(js)
        self.assertEqual(
            [(s.line, s.token_type) for s in spans],
            [
                (0, "frappeDocType"),
                (1, "frappeHook"),
                (2, "frappeField"),
                (2, "frappeField"),
                (5, "frappeField"),
                (6, "frappeHook"),
                (7, "frappeField"),
            ],
        )
        self.assertIn("frappeCustom", spans[3].modifiers)
        ctx = js_analyzer.extract_js_cursor_context(js, 7, len('        form.trigger("val'))
        self.assertEqual(
            (ctx.kind, ctx.doctype, ctx.prefix, ctx.within_string),
            ("handler_key", "Sales Invoice", "val", True),
        )
        errors = _validate_snippet(self.engine, js, "javascript")
        self.assertEqual([error.rule_id for error in errors], ["FR-DT-001"])

    def test_unsaved_schema_fixture_controller_and_hook_updates(self):
        schema = self.root / "apps/erpnext/erpnext/accounts/doctype/sales_invoice/sales_invoice.json"
        app = self.root / "apps/my_app/my_app"
        query = 'frappe.get_all("Sales Invoice", fields=["live_field", "live_custom"])'
        form = 'frappe.ui.form.on("Sales Invoice", {refresh(frm) {frm.call("run_now")}});'
        handler = "def on_save(doc): return doc.customer"
        api = str(app / "api.py")
        self.assertEqual(len(self.tokenizer.tokenize_python(query)), 1)
        self.assertEqual(len(self.tokenizer.tokenize_js(form)), 2)
        self.assertFalse(self.tokenizer.tokenize_python(handler, api))

        data = json.loads(schema.read_text(encoding="utf-8"))
        data["fields"].append({"fieldname": "live_field", "fieldtype": "Data"})
        self.engine.set_buffer(str(schema), json.dumps(data), "json", 1)
        self.assertEqual(len(self.tokenizer.tokenize_python(query)), 2)
        fixture = [
            {
                "doctype": "Custom Field",
                "dt": "Sales Invoice",
                "fieldname": "live_custom",
                "fieldtype": "Data",
            }
        ]
        self.engine.set_buffer(str(app / "fixtures/custom_field.json"), json.dumps(fixture), "json", 1)
        self.assertEqual(self.tokenizer.tokenize_python(query)[-1].modifiers, ("frappeCustom",))

        controller = (
            "import frappe\nclass SalesInvoice:\n    @frappe.whitelist()\n    def run_now(self): pass\n"
        )
        self.engine.set_buffer(str(schema.with_suffix(".py")), controller, "python", 1)
        self.assertEqual(self.tokenizer.tokenize_js(form)[-1].token_type, "frappeEndpoint")
        hooks = 'doc_events = {"Sales Invoice": {"validate": "my_app.api.on_save"}}'
        self.engine.set_buffer(str(app / "hooks.py"), hooks, "python", 1)
        self.assertEqual(self.tokenizer.tokenize_python(handler, api)[0].token_type, "frappeField")

    def test_controller_and_hook_receivers_are_verified(self):
        code = """class Helper:
    def validate(self):
        return self.customer
class SalesInvoice:
    def validate(self):
        return self.customer
"""
        path = self.root / "apps/erpnext/erpnext/accounts/doctype/sales_invoice/sales_invoice.py"
        spans = self.tokenizer.tokenize_python(code, str(path))
        self.assertEqual([(s.line, s.token_type) for s in spans], [(4, "frappeHook"), (5, "frappeField")])
        api = self.root / "apps/my_app/my_app/api.py"
        code = "def get_summary(doc): return doc.customer\ndef unrelated(doc): return doc.customer"
        (field,) = self.tokenizer.tokenize_python(code, str(api))
        self.assertEqual((field.line, field.token_type), (0, "frappeField"))

    def test_await_and_positional_orm_arguments(self):
        src = """from frappe import get_list as query
dt = "Sales Invoice"
cols = ["customer"]
async def run():
    await query(dt, cols, {"status": "Open"})
"""
        (call,) = analyze_python(src).frappe_calls
        self.assertEqual(call.field_args, ("customer", "status"))
        spans = self.tokenizer.tokenize_python(src)
        self.assertEqual([s.line for s in spans], [1, 2, 4])

    def test_endpoint_lookup_and_size_guards(self):
        js = 'frappe.call({method: "my_app.api.get_summary"});'
        with patch.object(self.engine, "get_whitelisted_apis", side_effect=AssertionError):
            self.assertEqual(len(self.tokenizer.tokenize_js(js * 2)), 2)
        with patch.object(self.tokenizer, "tokenize_js", side_effect=AssertionError):
            self.assertFalse(
                self.tokenizer.tokenize_file(
                    "<memory>", source=js + "\U0001f600" * 50000, language_id="javascriptreact"
                )
            )
        with patch.object(self.tokenizer, "tokenize_python", side_effect=AssertionError):
            self.assertFalse(
                self.tokenizer.tokenize_file("<memory>", source="\u20ac" * 700000, language_id="python")
            )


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

    def test_runtime_fields_highlighted_in_dict_doc_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            engine, root = _build_sample_bench(pathlib.Path(tmp))
            try:
                file_dir = root / "apps" / "my_app" / "my_app" / "my_mod" / "doctype" / "file_demo"
                _write(
                    file_dir / "file_demo.json",
                    json.dumps(
                        {
                            "doctype": "DocType",
                            "name": "File Demo",
                            "module": "My Mod",
                            "fields": [{"fieldname": "file_name", "fieldtype": "Data", "label": "File Name"}],
                        }
                    ),
                )
                _write(
                    file_dir / "file_demo.py",
                    "\n".join(
                        [
                            "class FileDemo:",
                            "    def __init__(self, *args, **kwargs):",
                            '        self.content = self.get("content") or b""',
                            '        self.decode = self.get("decode", False)',
                            "",
                        ]
                    ),
                )
                engine.reconcile_paths([str(file_dir / "file_demo.json"), str(file_dir / "file_demo.py")], [])
                code = "\n".join(
                    [
                        "file = frappe.get_doc({",
                        '    "doctype": "File Demo",',
                        '    "file_name": "a.txt",',
                        '    "content": data,',
                        '    "decode": True,',
                        "})",
                        'frappe.db.get_value("File Demo", "F1", "content")',
                        "",
                    ]
                )
                tokenizer = FrappeSemanticTokenizer(engine)
                spans = tokenizer.tokenize_python(code)
                field_lines = sorted(s.line for s in spans if s.token_type == "frappeField")
                # 0-based lines: 2=file_name, 3=content, 4=decode; line 6 (get_value "content") MUST NOT highlight as valid DB field
                self.assertEqual(field_lines, [2, 3, 4])
                keyword_lines = sorted(s.line for s in spans if s.token_type == "keyword")
                self.assertEqual(keyword_lines, [1])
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

    def test_patches_txt_semantic_tokens(self) -> None:
        from pathlib import Path  # pylint: disable=import-outside-toplevel

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            app_dir = root / "apps" / "my_app" / "my_app"
            patch_dir = app_dir / "patches"
            patch_dir.mkdir(parents=True)
            (root / "sites").mkdir()
            (app_dir / "__init__.py").write_text("", encoding="utf-8")
            (app_dir / "hooks.py").write_text('app_name = "my_app"\n', encoding="utf-8")
            (patch_dir / "__init__.py").write_text("", encoding="utf-8")
            (patch_dir / "v1_fix.py").write_text("def execute():\n    pass\n", encoding="utf-8")
            patches_path = app_dir / "patches.txt"
            patches_text = "\n".join(
                [
                    "# Header comment",
                    "[pre_model_sync]",
                    "my_app.patches.v1_fix #2025-01-01",
                    "my_app.patches.missing_mod # trailing note",
                    "[post_model_sync]",
                    "execute:frappe.reload_doc('core', 'doctype', 'user', force=True) #2025-02-01",
                    "",
                ]
            )
            patches_path.write_text(patches_text, encoding="utf-8")

            engine = FrappeEngine(storage_dir=str(root / ".cache"))
            try:
                engine.initialize([str(root / "apps" / "my_app")], configured_bench_path=str(root))
                tokenizer = FrappeSemanticTokenizer(engine)
                spans = tokenizer.tokenize_file(str(patches_path), source=patches_text, language_id="plaintext")
                by_key = {(s.line, s.start_char, s.length): s.token_type for s in spans}

                self.assertEqual(by_key.get((0, 0, len("# Header comment"))), "comment")
                self.assertEqual(by_key.get((1, 0, len("[pre_model_sync]"))), "keyword")
                self.assertEqual(by_key.get((2, 0, len("my_app.patches.v1_fix"))), "frappeEndpoint")
                suffix_start = patches_text.splitlines()[2].index("#2025-01-01")
                self.assertEqual(by_key.get((2, suffix_start, len("#2025-01-01"))), "number")
                # Unresolved module path must NOT be highlighted as verified endpoint
                self.assertNotIn((3, 0, len("my_app.patches.missing_mod")), by_key)
                note_start = patches_text.splitlines()[3].index("# trailing note")
                self.assertEqual(by_key.get((3, note_start, len("# trailing note"))), "comment")
                self.assertEqual(by_key.get((4, 0, len("[post_model_sync]"))), "keyword")
                exec_line = patches_text.splitlines()[5]
                self.assertEqual(by_key.get((5, 0, len("execute:"))), "keyword")
                self.assertEqual(by_key.get((5, exec_line.index("reload_doc"), len("reload_doc"))), "function")
                self.assertEqual(by_key.get((5, exec_line.index("'core'"), len("'core'"))), "string")
                self.assertEqual(by_key.get((5, exec_line.index("force"), len("force"))), "parameter")
                self.assertEqual(by_key.get((5, exec_line.index("True"), len("True"))), "keyword")
                self.assertEqual(by_key.get((5, exec_line.index("#2025-02-01"), len("#2025-02-01"))), "number")
            finally:
                engine.close()


if __name__ == "__main__":
    unittest.main()

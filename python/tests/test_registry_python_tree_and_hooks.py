"""Tests for central Frappe registry, full Python tree in BenchSnapshot, and hooks.py completions/validation."""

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

import lsprotocol.types as lsp  # pylint: disable=import-error,wrong-import-position

from frappe_engine import (  # pylint: disable=import-error,wrong-import-position
    CALLABLE_TAKING_CALLS,
    DOC_RETURNING_CALLS,
    DOCTYPE_TAKING_CALLS,
    FRAPPE_HOOK_SPECS,
    FRAPPE_METHOD_SPECS,
    FrappeEngine,
    FrappeSemanticTokenizer,
    FrappeValidator,
    TRACKED_FRAPPE_CALLS,
    analyze_python,
    extract_hooks_cursor_context,
)
from frappe_vscode import ROUTER  # pylint: disable=import-error,wrong-import-position


def _write(path: pathlib.Path, content: str) -> pathlib.Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def _build_bench(root: pathlib.Path) -> tuple[FrappeEngine, pathlib.Path]:
    _write(root / "Procfile", "web: bench serve\n")
    _write(root / "sites" / "apps.txt", "frappe\nmy_app\n")
    _write(root / "apps" / "frappe" / "frappe" / "modules.txt", "Core\n")
    _write(
        root / "apps" / "frappe" / "frappe" / "core" / "doctype" / "system_settings" / "system_settings.json",
        json.dumps(
            {
                "name": "System Settings",
                "module": "Core",
                "issingle": 1,
                "fields": [
                    {"fieldname": "country", "fieldtype": "Link", "options": "Country"},
                    {"fieldname": "time_zone", "fieldtype": "Data"},
                ],
            }
        ),
    )
    _write(
        root / "apps" / "frappe" / "frappe" / "core" / "doctype" / "sales_invoice" / "sales_invoice.json",
        json.dumps(
            {
                "name": "Sales Invoice",
                "module": "Core",
                "fields": [
                    {"fieldname": "customer", "fieldtype": "Data"},
                    {"fieldname": "grand_total", "fieldtype": "Currency"},
                    {"fieldname": "status", "fieldtype": "Select"},
                ],
            }
        ),
    )
    _write(
        root / "apps" / "frappe" / "frappe" / "core" / "utils.py",
        "import frappe\n\ndef read_custom_hook():\n    return frappe.get_hooks('my_custom_bench_hook')\n",
    )

    _write(root / "apps" / "my_app" / "my_app" / "__init__.py", '__version__ = "1.0.0"\n')
    _write(
        root / "apps" / "my_app" / "my_app" / "events" / "__init__.py",
        "",
    )
    _write(
        root / "apps" / "my_app" / "my_app" / "events" / "sales_invoice.py",
        (
            "import frappe\n\n"
            "def validate_si(doc, method=None):\n"
            '    """Validate Sales Invoice totals."""\n'
            "    return doc\n\n"
            "@frappe.whitelist()\n"
            "def get_invoice_summary(name: str):\n"
            '    """Return summary."""\n'
            "    return name\n"
        ),
    )
    _write(
        root / "apps" / "my_app" / "my_app" / "overrides" / "sales_invoice.py",
        (
            "class CustomSalesInvoice:\n"
            "    def validate(self):\n"
            "        pass\n\n"
            "    @staticmethod\n"
            "    def helper_method():\n"
            "        pass\n\n"
            "def not_a_class():\n"
            "    return True\n"
        ),
    )
    _write(
        root / "apps" / "my_app" / "my_app" / "setup.py",
        "def after_install():\n    pass\n",
    )
    _write(
        root / "apps" / "my_app" / "my_app" / "public" / "js" / "sales_invoice.js",
        'frappe.ui.form.on("Sales Invoice", {});\n',
    )
    _write(
        root / "apps" / "my_app" / "my_app" / "hooks.py",
        'app_name = "my_app"\n',
    )

    engine = FrappeEngine(storage_dir=str(root / ".cache"))
    engine.initialize([str(root)], configured_bench_path=str(root))
    return engine, root


class TestRegistryPythonTreeAndHooks(unittest.TestCase):
    """Verify single-source registry, snapshot Python tree, and hooks completions/validation."""

    def test_registry_method_specs_drive_analyzer_validator_router_and_tokens(self) -> None:
        # Derived sets stay strictly consistent with FRAPPE_METHOD_SPECS
        self.assertEqual(TRACKED_FRAPPE_CALLS, frozenset(FRAPPE_METHOD_SPECS.keys()))
        self.assertIn("frappe.db.get_single_value", DOCTYPE_TAKING_CALLS)
        self.assertIn("frappe.get_doc", DOC_RETURNING_CALLS)
        self.assertNotIn("frappe.db.get_value", DOC_RETURNING_CALLS)
        self.assertEqual(CALLABLE_TAKING_CALLS, frozenset({"frappe.call", "frappe.enqueue"}))
        self.assertIn("doc_events", FRAPPE_HOOK_SPECS)

        # Router derived from registry routes exact methods and rejects unknown ones
        self.assertIsNotNone(ROUTER.get_handler("frappe.db.get_single_value"))
        self.assertIsNotNone(ROUTER.get_handler("frappe.get_doc"))
        self.assertIsNone(ROUTER.get_handler("frappe.get_doc_extra"))

        # Spec-driven parso_analyzer extracts get_single_value field, or_filters, and get_hooks
        sample = (
            "import frappe\n"
            'val = frappe.db.get_single_value("System Settings", "country")\n'
            'rows = frappe.get_all("Sales Invoice", or_filters={"status": "Paid"})\n'
            'h = frappe.get_hooks("custom_hook_xyz")\n'
        )
        res = analyze_python(sample, file_path="demo.py")
        by_callee = {c.callee: c for c in res.frappe_calls}
        self.assertEqual(by_callee["frappe.db.get_single_value"].doctype_arg, "System Settings")
        self.assertEqual(by_callee["frappe.db.get_single_value"].field_args, ("country",))
        self.assertIn("status", by_callee["frappe.get_all"].field_args)
        self.assertEqual(by_callee["frappe.get_hooks"].hook_arg, "custom_hook_xyz")

        # Validator catches bad field in frappe.db.get_single_value via the same MethodSpec
        with tempfile.TemporaryDirectory() as tmp:
            engine, _ = _build_bench(pathlib.Path(tmp))
            try:
                validator = FrappeValidator(engine)
                bad_diags = validator.validate_snippet(
                    'import frappe\nfrappe.db.get_single_value("System Settings", "nonexistent_setting")\n',
                    "python",
                )
                self.assertIn("FRAPPE_UNKNOWN_FIELD", {d.rule_id for d in bad_diags})

                ok_diags = validator.validate_snippet(
                    'import frappe\nfrappe.db.get_single_value("System Settings", "country")\n',
                    "python",
                )
                self.assertEqual(ok_diags, [])

                # Semantic tokenizer highlights get_single_value field and or_filters using registry
                tokenizer = FrappeSemanticTokenizer(engine)
                spans = tokenizer.tokenize_python(sample, file_path="demo.py")
                token_types = {sp.token_type for sp in spans}
                self.assertIn("frappeDocType", token_types)
                self.assertIn("frappeField", token_types)
            finally:
                engine.close()

    def test_snapshot_builds_full_python_tree_assets_and_live_buffer_overlay(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            engine, root = _build_bench(pathlib.Path(tmp))
            try:
                snap = engine.get_snapshot()
                # Full Python tree built immediately in _build_snapshot
                self.assertIn("my_app", snap.python_tree)
                self.assertIn("events", snap.python_tree["my_app"].children)
                si_mod = snap.python_modules.get("my_app.events.sales_invoice")
                self.assertIsNotNone(si_mod)
                assert si_mod is not None
                self.assertIn("validate_si", si_mod.symbols)
                self.assertIn("get_invoice_summary", si_mod.symbols)
                self.assertTrue(si_mod.symbols["get_invoice_summary"].is_whitelisted)

                ov_mod = snap.python_modules.get("my_app.overrides.sales_invoice")
                self.assertIsNotNone(ov_mod)
                assert ov_mod is not None
                self.assertIn("CustomSalesInvoice", ov_mod.symbols)
                self.assertEqual(ov_mod.symbols["CustomSalesInvoice"].kind, "class")
                self.assertIn("CustomSalesInvoice.validate", ov_mod.symbols)

                # Discovered hooks via frappe.get_hooks(...)
                self.assertIn("my_custom_bench_hook", snap.discovered_hooks)
                self.assertIn("my_custom_bench_hook", engine.get_known_hook_names())

                # JS assets indexed per app
                self.assertIn("public/js/sales_invoice.js", snap.app_assets.get("my_app", ()))

                # Hierarchical path completions with target_kind filtering
                pkg_items = [e["dotted_path"] for e in engine.complete_python_path("my_app.")]
                self.assertIn("my_app.events", pkg_items)
                self.assertIn("my_app.overrides", pkg_items)
                self.assertIn("my_app.setup", pkg_items)

                class_items = [
                    e["dotted_path"]
                    for e in engine.complete_python_path("my_app.overrides.sales_invoice.", target_kind="class")
                ]
                self.assertEqual(class_items, ["my_app.overrides.sales_invoice.CustomSalesInvoice"])

                wl_items = [
                    e["dotted_path"]
                    for e in engine.complete_python_path("my_app.events.sales_invoice.", target_kind="whitelisted")
                ]
                self.assertEqual(wl_items, ["my_app.events.sales_invoice.get_invoice_summary"])

                method_items = [
                    e["dotted_path"]
                    for e in engine.complete_python_path(
                        "my_app.overrides.sales_invoice.CustomSalesInvoice.", target_kind="callable"
                    )
                ]
                self.assertIn("my_app.overrides.sales_invoice.CustomSalesInvoice.validate", method_items)

                # Live unsaved buffer overlay surfaces new function immediately
                ev_path = root / "apps" / "my_app" / "my_app" / "events" / "sales_invoice.py"
                engine.set_buffer(
                    str(ev_path),
                    "def unsaved_live_handler(doc, method=None):\n    pass\n",
                    "python",
                    version=2,
                )
                live_items = [
                    e["dotted_path"]
                    for e in engine.complete_python_path("my_app.events.sales_invoice.", target_kind="callable")
                ]
                self.assertIn("my_app.events.sales_invoice.unsaved_live_handler", live_items)
                engine.remove_buffer(str(ev_path))

                # Incremental reconcile_paths updates python_tree without bumping dto_revision
                before_dto_rev = engine.get_snapshot().dto_revision
                new_py = _write(
                    root / "apps" / "my_app" / "my_app" / "jobs.py",
                    "def nightly_sync():\n    pass\n",
                )
                snap_after = engine.reconcile_paths([str(new_py)], [])
                self.assertEqual(snap_after.dto_revision, before_dto_rev)
                self.assertIn("my_app.jobs", snap_after.python_modules)
                self.assertIn("nightly_sync", snap_after.python_modules["my_app.jobs"].symbols)
            finally:
                engine.close()

    def test_hooks_validation_unknown_hook_events_scheduler_class_callable_and_assets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            engine, root = _build_bench(pathlib.Path(tmp))
            try:
                validator = FrappeValidator(engine)
                hooks_path = root / "apps" / "my_app" / "my_app" / "hooks.py"
                hooks_code = "\n".join(
                    [
                        'app_name = "my_app"',
                        '_private_helper = "ignored"',
                        'local_mod = "my_app.events.sales_invoice"',
                        'my_custom_bench_hook = ["ok"]',
                        'doc_event = {"Sales Invoice": {"validate": "my_app.events.sales_invoice.validate_si"}}',
                        'totally_fake_hook = "oops"',
                        "doc_events = {",
                        '    "Sales Invoice": {',
                        '        "validate": f"{local_mod}.validate_si",',
                        '        "on_validate": "my_app.events.sales_invoice.validate_si",',
                        "    }",
                        "}",
                        "override_doctype_class = {",
                        '    "Sales Invoice": "my_app.overrides.sales_invoice.not_a_class",',
                        "}",
                        "scheduler_events = {",
                        '    "evry_day": ["my_app.events.sales_invoice.validate_si"],',
                        '    "daily": ["my_app.events.sales_invoice.missing_job"],',
                        "}",
                        'after_install = "my_app.setup.missing_install"',
                        'doctype_js = {"Sales Invoice": "public/js/missing_script.js"}',
                    ]
                )
                _write(hooks_path, hooks_code)
                diags = validator.validate_file(str(hooks_path))
                by_rule: dict[str, list] = {}
                for d in diags:
                    by_rule.setdefault(d.rule_id, []).append(d)

                # Unknown hooks flagged (with fuzzy suggestion for doc_event -> doc_events)
                unknown_hooks = by_rule.get("FRAPPE_UNKNOWN_HOOK", [])
                unknown_msgs = " | ".join(d.message for d in unknown_hooks)
                self.assertIn("doc_event", unknown_msgs)
                self.assertIn("doc_events", unknown_msgs)
                self.assertIn("totally_fake_hook", unknown_msgs)
                # Local referenced var, private var, and bench-discovered hook must NOT be flagged
                self.assertNotIn("local_mod", unknown_msgs)
                self.assertNotIn("_private_helper", unknown_msgs)
                self.assertNotIn("my_custom_bench_hook", unknown_msgs)

                # Invalid doc_events lifecycle event
                self.assertIn("FRAPPE_UNKNOWN_DOC_EVENT", by_rule)
                self.assertIn("on_validate", by_rule["FRAPPE_UNKNOWN_DOC_EVENT"][0].message)

                # Invalid scheduler frequency
                self.assertIn("FRAPPE_UNKNOWN_SCHEDULER_EVENT", by_rule)
                self.assertIn("evry_day", by_rule["FRAPPE_UNKNOWN_SCHEDULER_EVENT"][0].message)

                # Broken targets: function given for override_doctype_class, missing scheduler job, missing after_install, missing JS asset
                broken_msgs = " | ".join(d.message for d in by_rule.get("FRAPPE_BROKEN_HOOK", []))
                self.assertIn("expected a Python class", broken_msgs)
                self.assertIn("missing_job", broken_msgs)
                self.assertIn("missing_install", broken_msgs)
                self.assertIn("missing_script.js", broken_msgs)

                # Valid hooks.py produces zero diagnostics
                valid_hooks = "\n".join(
                    [
                        'app_name = "my_app"',
                        'my_custom_bench_hook = ["ok"]',
                        'doc_events = {"Sales Invoice": {"validate": "my_app.events.sales_invoice.validate_si"}}',
                        'override_doctype_class = {"Sales Invoice": "my_app.overrides.sales_invoice.CustomSalesInvoice"}',
                        'scheduler_events = {"daily": ["my_app.events.sales_invoice.validate_si"]}',
                        'after_install = "my_app.setup.after_install"',
                        'doctype_js = {"Sales Invoice": "public/js/sales_invoice.js"}',
                    ]
                )
                _write(hooks_path, valid_hooks)
                self.assertEqual(validator.validate_file(str(hooks_path)), [])
            finally:
                engine.close()

    def test_hooks_cursor_context_and_lsp_completions(self) -> None:
        # 1. Top-level hook name context
        ctx = extract_hooks_cursor_context("doc_ev", 1, 6)
        self.assertIsNotNone(ctx)
        assert ctx is not None
        self.assertEqual(ctx.kind, "hook_name")
        self.assertEqual(ctx.prefix, "doc_ev")

        # 2. doc_events DocType, event, and python_target contexts
        src_dt = 'doc_events = {\n    "Sal'
        ctx_dt = extract_hooks_cursor_context(src_dt, 2, len('    "Sal'))
        self.assertIsNotNone(ctx_dt)
        assert ctx_dt is not None
        self.assertEqual(ctx_dt.kind, "doctype")
        self.assertTrue(ctx_dt.allow_wildcard)
        self.assertEqual(ctx_dt.prefix, "Sal")

        src_ev = 'doc_events = {\n    "Sales Invoice": {\n        "val'
        ctx_ev = extract_hooks_cursor_context(src_ev, 3, len('        "val'))
        self.assertIsNotNone(ctx_ev)
        assert ctx_ev is not None
        self.assertEqual(ctx_ev.kind, "doc_event")
        self.assertEqual(ctx_ev.prefix, "val")

        src_fn = 'doc_events = {\n    "Sales Invoice": {\n        "validate": "my_app.events.'
        ctx_fn = extract_hooks_cursor_context(src_fn, 3, len('        "validate": "my_app.events.'))
        self.assertIsNotNone(ctx_fn)
        assert ctx_fn is not None
        self.assertEqual(ctx_fn.kind, "python_target")
        self.assertEqual(ctx_fn.target_kind, "callable")
        self.assertEqual(ctx_fn.prefix, "my_app.events.")

        # 3. override_doctype_class class target context
        src_cls = 'override_doctype_class = {"Sales Invoice": "my_app.overrides.sales_invoice.'
        ctx_cls = extract_hooks_cursor_context(src_cls, 1, len(src_cls))
        self.assertIsNotNone(ctx_cls)
        assert ctx_cls is not None
        self.assertEqual(ctx_cls.kind, "python_target")
        self.assertEqual(ctx_cls.target_kind, "class")

        # 4. scheduler_events frequency and target contexts
        src_sched_k = 'scheduler_events = {"dai'
        ctx_sk = extract_hooks_cursor_context(src_sched_k, 1, len(src_sched_k))
        self.assertIsNotNone(ctx_sk)
        assert ctx_sk is not None
        self.assertEqual(ctx_sk.kind, "scheduler_event")

        src_sched_v = 'scheduler_events = {"daily": ["my_app.'
        ctx_sv = extract_hooks_cursor_context(src_sched_v, 1, len(src_sched_v))
        self.assertIsNotNone(ctx_sv)
        assert ctx_sv is not None
        self.assertEqual(ctx_sv.kind, "python_target")
        self.assertEqual(ctx_sv.target_kind, "callable")

        # 5. doctype_js asset_path context
        src_js = 'doctype_js = {"Sales Invoice": "public/js/'
        ctx_js = extract_hooks_cursor_context(src_js, 1, len(src_js))
        self.assertIsNotNone(ctx_js)
        assert ctx_js is not None
        self.assertEqual(ctx_js.kind, "asset_path")
        self.assertEqual(ctx_js.prefix, "public/js/")

        # 6. End-to-end LSP completion helper against real bench
        import lsp_server  # pylint: disable=import-error

        with tempfile.TemporaryDirectory() as tmp:
            engine, root = _build_bench(pathlib.Path(tmp))
            orig_engine = lsp_server.FRAPPE_PARSER.engine
            try:
                lsp_server.FRAPPE_PARSER.engine = engine
                lsp_server.FRAPPE_PARSER.sync_from_snapshot()
                hooks_uri = (root / "apps" / "my_app" / "my_app" / "hooks.py").as_uri()

                def _complete(source: str, line: int, ch: int) -> list[str]:
                    params = lsp.CompletionParams(
                        text_document=lsp.TextDocumentIdentifier(uri=hooks_uri),
                        position=lsp.Position(line=line, character=ch),
                    )
                    doc = lsp_server._DocSnapshot(uri=hooks_uri, source=source, language_id="python")
                    res = lsp_server._compute_completion(params, doc)
                    return [item.label for item in res.items] if res else []

                # Hook name suggestions include built-in & bench-discovered hooks
                self.assertIn("doc_events", _complete("doc_ev", 0, 6))
                self.assertIn("my_custom_bench_hook", _complete("my_custom", 0, 9))

                # DocType suggestions include wildcard "*" in doc_events
                dt_labels = _complete('doc_events = {"', 0, 15)
                self.assertIn("*", dt_labels)
                self.assertIn("Sales Invoice", dt_labels)

                # Lifecycle event suggestions
                self.assertIn("validate", _complete('doc_events = {"Sales Invoice": {"val', 0, 36))

                # Python tree suggestions for doc_events target
                fn_src = 'doc_events = {"Sales Invoice": {"validate": "my_app.events.sales_invoice.'
                fn_labels = _complete(fn_src, 0, len(fn_src))
                self.assertIn("my_app.events.sales_invoice.validate_si", fn_labels)

                # Class-filtered suggestions for override_doctype_class
                cls_src = 'override_doctype_class = {"Sales Invoice": "my_app.overrides.sales_invoice.'
                cls_labels = _complete(cls_src, 0, len(cls_src))
                self.assertEqual(cls_labels, ["my_app.overrides.sales_invoice.CustomSalesInvoice"])

                # Asset suggestions for doctype_js
                js_src = 'doctype_js = {"Sales Invoice": "public/'
                js_labels = _complete(js_src, 0, len(js_src))
                self.assertIn("public/js/sales_invoice.js", js_labels)
            finally:
                lsp_server.FRAPPE_PARSER.engine = orig_engine
                lsp_server.FRAPPE_PARSER.sync_from_snapshot()
                engine.close()


if __name__ == "__main__":
    unittest.main()

"""TDD unit tests for native Tree-sitter JS bootstrap and AST-based js_analyzer."""

from __future__ import annotations

import pathlib
import sys
import unittest
from unittest import mock

PYTHON_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))

from frappe_engine import js_analyzer
from frappe_engine.diagnostics.spans import SourceMap
from lsp_common.native_bundle import (
    DEFAULT_PARSE_TIMEOUT_MS,
    NativeJSParser,
    load_js_parser,
    reset_native_cache,
)


class TestNativeBundleAndJSAnalyzer(unittest.TestCase):
    """Verify native Tree-sitter loading, AST extraction, astral spans, and graceful degradation."""

    def setUp(self) -> None:
        reset_native_cache()
        js_analyzer._cached_scan.cache_clear()

    def tearDown(self) -> None:
        reset_native_cache()
        js_analyzer._cached_scan.cache_clear()

    def test_native_bundle_loads_tree_sitter_with_timeout_guard(self) -> None:
        bundle = load_js_parser()
        self.assertIsInstance(bundle, NativeJSParser)
        self.assertTrue(bundle.available, f"Expected tree-sitter available, got: {bundle.reason}")
        self.assertIsNone(bundle.reason)
        tree = bundle.parse_bytes(b'frappe.call("a.b");', timeout_ms=DEFAULT_PARSE_TIMEOUT_MS)
        self.assertIsNotNone(tree)
        self.assertEqual(tree.root_node.type, "program")

    def test_tree_sitter_extracts_forms_calls_templates_comments_and_translations(self) -> None:
        code = (
            "// frappe-ignore: FR-CR-008\n"
            'frappe.ui.form.on("Sales Invoice", {\n'
            "    refresh(frm) {\n"
            '        const msg = `Hello ${__("Customer")} 😀`;\n'
            '        frm.set_value("customer", "Acme");\n'
            '        frappe.call({ method: "erpnext.api.sync", args: { name: frm.doc.name } });\n'
            '        frappe.xcall("erpnext.api.ping", { id: 1 });\n'
            '        frm.call("recalculate_taxes", { force: true });\n'
            "        cur_frm.refresh();\n"
            "    }\n"
            "});\n"
        )
        scan = js_analyzer.scan_js(code, "sales_invoice.js")
        self.assertEqual(scan.status, "complete")
        self.assertIsNone(scan.unavailable_reason)
        self.assertIsInstance(scan.source_map, SourceMap)

        # Form registration
        self.assertEqual(len(scan.analysis.form_handlers), 1)
        self.assertEqual(scan.analysis.form_handlers[0].doctype, "Sales Invoice")

        # Extracted Frappe calls
        callees = {c.callee: c for c in scan.analysis.calls}
        self.assertIn("frappe.ui.form.on", callees)
        self.assertIn("frm.set_value", callees)
        self.assertIn("frappe.call", callees)
        self.assertIn("frappe.xcall", callees)
        self.assertIn("frm.call", callees)
        self.assertEqual(callees["frm.set_value"].doctype_arg, "Sales Invoice")
        self.assertIn("customer", callees["frm.set_value"].field_args)
        self.assertEqual(callees["frappe.call"].callable_arg, "erpnext.api.sync")
        self.assertEqual(callees["frappe.xcall"].callable_arg, "erpnext.api.ping")
        self.assertEqual(callees["frm.call"].callable_arg, "recalculate_taxes")

        # cur_frm usage
        self.assertEqual(len(scan.analysis.cur_frm_usages), 1)

        # Comments and translations with exact SourceMap code-point spans
        self.assertEqual(len(scan.comments), 1)
        self.assertIn("frappe-ignore: FR-CR-008", scan.source_map.slice(scan.comments[0].span))
        self.assertEqual(len(scan.translations), 1)
        self.assertEqual(scan.translations[0].first_arg_value, "Customer")
        self.assertEqual(scan.source_map.slice(scan.translations[0].span), '__("Customer")')

    def test_astral_emoji_and_crlf_spans_map_losslessly(self) -> None:
        code = 'const tag = "😀";\r\nfrappe.db.get_value("Note", "1", "title");\r\n'
        scan = js_analyzer.scan_js(code, "astral.js")
        self.assertEqual(scan.status, "complete")
        self.assertEqual(len(scan.analysis.calls), 1)
        call = scan.analysis.calls[0]
        self.assertEqual(call.callee, "frappe.db.get_value")
        self.assertEqual(call.doctype_arg, "Note")
        self.assertEqual(call.line, 2)
        self.assertEqual(call.col, 0)
        # Verify SourceMap UTF-16 conversion on line 0 with emoji.
        assert scan.source_map is not None
        emoji_idx = code.index("\U0001f600")
        self.assertEqual(scan.source_map.to_position(emoji_idx, "utf-16"), (0, 13))
        self.assertEqual(scan.source_map.to_position(emoji_idx + 1, "utf-16"), (0, 15))

    def test_unavailable_native_wheel_degrades_cleanly_without_regex_fallback(self) -> None:
        unavailable = NativeJSParser(
            available=False,
            language=None,
            parser_cls=None,
            version=None,
            reason="native_tree_sitter_unavailable: unsupported Python ABI",
        )
        with mock.patch.object(js_analyzer, "load_js_parser", return_value=unavailable):
            scan = js_analyzer.scan_js('frappe.call("a.b.c");', "degraded.js")
            self.assertEqual(scan.status, "unavailable")
            self.assertIn("native_tree_sitter_unavailable", scan.unavailable_reason or "")
            self.assertEqual(scan.analysis.calls, [])
            self.assertEqual(scan.analysis.form_handlers, [])

    def test_legacy_manual_tokenizer_removed(self) -> None:
        self.assertFalse(hasattr(js_analyzer, "_tokenize_js"))

    def test_candidate_native_dirs_match_manifest_layout_for_all_six_targets(self) -> None:
        from lsp_common import native_bundle

        cases = [
            ("linux", "x86_64", (3, 12), "linux-x64", "cp312"),
            ("linux", "aarch64", (3, 11), "linux-arm64", "cp311"),
            ("win32", "AMD64", (3, 13), "win32-x64", "cp313"),
            ("win32", "ARM64", (3, 14), "win32-arm64", "cp314"),
            ("darwin", "x86_64", (3, 12), "darwin-x64", "cp312"),
            ("darwin", "arm64", (3, 12), "darwin-arm64", "cp312"),
        ]
        for plat, machine, py_ver, expected_target, expected_cp in cases:
            with self.subTest(target=expected_target, cp=expected_cp):
                dirs = native_bundle._candidate_native_dirs(
                    platform_name=plat,
                    machine=machine,
                    version_info=py_ver,
                )
                rel_strs = [d.as_posix() for d in dirs]
                self.assertTrue(
                    any(s.endswith(f"bundled/native/{expected_target}/{expected_cp}") for s in rel_strs),
                    f"Missing binding dir for {expected_target}/{expected_cp} in {rel_strs}",
                )
                self.assertTrue(
                    any(s.endswith(f"bundled/native/{expected_target}/grammar") for s in rel_strs),
                    f"Missing grammar dir for {expected_target} in {rel_strs}",
                )

    def test_parse_bytes_aborts_and_returns_none_on_timeout(self) -> None:
        bundle = load_js_parser()
        self.assertTrue(bundle.available)
        # Pathological deeply nested / long expression with 1us / tiny timeout
        huge = b"a + " * 50000 + b"1;"
        tree = bundle.parse_bytes(huge, timeout_ms=0.001)
        self.assertIsNone(tree)


if __name__ == "__main__":
    unittest.main()

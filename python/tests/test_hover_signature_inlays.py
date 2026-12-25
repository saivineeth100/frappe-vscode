"""Unit tests for Task 08.2: Hover, Signature Help, Inlay Hints & Document Outline (F082)."""

from __future__ import annotations

import json
import os
import tempfile
import unittest

from lsprotocol import types as lsp

from frappe_engine.bench_graph import FrappeEngine
from frappe_engine.parso_analyzer import extract_call_at_position
from frappe_engine.signature_help import (
    build_signature_payload,
    format_api_hover_markdown,
    format_field_hover_markdown,
)
from frappe_engine.schema_merger import SchemaMerger
from frappe_vscode.editor_service import EditorIntelligenceService


def _write(path: str, content: str) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)
    return path


class TestHoverSignatureInlaysAndOutline(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.bench = self._tmp.name
        app_root = os.path.join(self.bench, "apps", "demo_app")
        pkg = os.path.join(app_root, "demo_app")
        _write(os.path.join(self.bench, "sites", "apps.txt"), "demo_app\n")
        _write(os.path.join(app_root, "pyproject.toml"), '[project]\nname = "demo_app"\n')
        _write(os.path.join(pkg, "__init__.py"), '__version__ = "0.0.1"\n')
        _write(os.path.join(pkg, "hooks.py"), 'app_name = "demo_app"\n')
        self.si_json = json.dumps(
            {
                "doctype": "DocType",
                "name": "Sales Invoice",
                "module": "Selling",
                "fields": [
                    {"fieldname": "tab_details", "fieldtype": "Tab Break", "label": "Details"},
                    {"fieldname": "customer", "fieldtype": "Link", "options": "Customer", "label": "Customer", "reqd": 1},
                    {"fieldname": "sec_totals", "fieldtype": "Section Break", "label": "Totals"},
                    {"fieldname": "grand_total", "fieldtype": "Currency", "label": "Grand Total"},
                ],
            },
            indent=2,
        )
        self.si_json_path = _write(
            os.path.join(pkg, "selling", "doctype", "sales_invoice", "sales_invoice.json"),
            self.si_json,
        )
        self.engine = FrappeEngine(storage_dir=os.path.join(self.bench, ".cache"))
        self.engine.initialize([self.bench])
        self.service = EditorIntelligenceService(self.engine)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_f082_hover_shows_field_and_api_provenance(self) -> None:
        merger = SchemaMerger(self.engine)
        eff = merger.get_effective_doctype("Sales Invoice")
        self.assertIsNotNone(eff)
        field_md = format_field_hover_markdown(eff, "customer")
        self.assertIn("customer", field_md)
        self.assertIn("Link", field_md)
        self.assertIn("Customer", field_md)

        reg = self.engine.get_registry()
        spec = reg.py_methods.get("frappe.get_all")
        self.assertIsNotNone(spec)
        api_md = format_api_hover_markdown(
            "frappe.get_all",
            spec,
            resolved_major=reg.resolved_major,
            frappe_major=self.engine.get_frappe_major_version(),
        )
        self.assertIn("def get_all(", api_md)
        self.assertIn("Will **not** check for permissions", api_md)

    def test_f082_signature_help_tracks_active_kwarg_and_nested_calls(self) -> None:
        reg = self.engine.get_registry()
        py_src = 'import frappe\nfrappe.get_all("Sales Invoice", filters={"name": frappe.scrub("x")}, fields=)\n'
        # Cursor inside `fields=` of outer `frappe.get_all`, NOT inner `frappe.scrub`
        col = py_src.splitlines()[1].index("fields=") + len("fields=")
        ctx = extract_call_at_position(py_src, 2, col, registry=reg)
        self.assertIsNotNone(ctx)
        self.assertEqual(ctx.callee, "frappe.get_all")
        self.assertEqual(ctx.active_kwarg, "fields")

        spec = reg.py_methods["frappe.get_all"]
        payload = build_signature_payload(
            spec,
            arg_index_1based=ctx.arg_index,
            active_kwarg=ctx.active_kwarg,
            doctype=ctx.doctype_arg,
            frappe_major=self.engine.get_frappe_major_version(),
        )
        self.assertIsNotNone(payload)
        active_idx = payload["active_parameter"]
        start_u16, end_u16 = payload["parameters"][active_idx]["label"]
        active_slice = payload["label"][start_u16:end_u16]
        self.assertTrue(active_slice.startswith("fields"))

    def test_f082_inlay_hints_for_bound_documents_and_disabled_toggle(self) -> None:
        py_src = (
            "import frappe\n"
            'inv = frappe.get_doc("Sales Invoice", "SINV-001")\n'
            'draft = frappe.new_doc("Sales Invoice")\n'
            'unknown = frappe.get_doc("No Such DocType", "1")\n'
        )
        hints = self.service.compute_inlay_hints(
            py_src,
            language_id="python",
            file_path=os.path.join(self.bench, "apps", "demo_app", "demo_app", "api.py"),
            enabled=True,
        )
        self.assertEqual(len(hints), 2)
        self.assertEqual(hints[0].label, ": Sales Invoice")
        self.assertEqual(hints[0].position.line, 1)
        self.assertEqual(hints[1].position.line, 2)

        # Disabled toggle returns no hints
        disabled = self.service.compute_inlay_hints(
            py_src,
            language_id="python",
            file_path=os.path.join(self.bench, "apps", "demo_app", "demo_app", "api.py"),
            enabled=False,
        )
        self.assertEqual(disabled, [])

    def test_f082_document_outline_for_doctype_json_and_patches_txt(self) -> None:
        json_symbols = self.service.compute_document_symbols(
            self.si_json,
            language_id="json",
            file_path=self.si_json_path,
        )
        self.assertEqual([s.name for s in json_symbols], ["Details", "Totals"])
        self.assertEqual([c.name for c in json_symbols[0].children], ["customer"])
        self.assertEqual([c.name for c in json_symbols[1].children], ["grand_total"])

        patches_src = (
            "[pre_model_sync]\n"
            "demo_app.patches.v1.fix_a\n"
            "[post_model_sync]\n"
            "demo_app.patches.v1.fix_b #2026-01\n"
        )
        patch_symbols = self.service.compute_document_symbols(
            patches_src,
            language_id="plaintext",
            file_path=os.path.join(self.bench, "apps", "demo_app", "demo_app", "patches.txt"),
        )
        self.assertEqual([s.name for s in patch_symbols], ["[pre_model_sync]", "[post_model_sync]"])
        self.assertEqual([c.name for c in patch_symbols[0].children], ["demo_app.patches.v1.fix_a"])
        self.assertEqual(
            [c.name for c in patch_symbols[1].children], ["demo_app.patches.v1.fix_b #2026-01"]
        )

        # Legacy patches.txt without headers labels implicit phase rather than fabricating header
        legacy_symbols = self.service.compute_document_symbols(
            "demo_app.patches.v1.legacy_fix\n",
            language_id="plaintext",
            file_path=os.path.join(self.bench, "apps", "demo_app", "demo_app", "patches.txt"),
        )
        self.assertEqual(len(legacy_symbols), 1)
        self.assertIn("implicit legacy", legacy_symbols[0].name)


if __name__ == "__main__":
    unittest.main()

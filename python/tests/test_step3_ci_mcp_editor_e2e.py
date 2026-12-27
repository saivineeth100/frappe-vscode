"""Step 3 E2E integration tests: CI exit codes, MCP hardening, Jinja hover, editor & patches wiring."""

from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from lsprotocol import types as lsp

from frappe_engine.bench_graph import FrappeEngine
from frappe_engine.diagnostics.facts.json import (
    extract_encoded_link_filters,
    parse_json_document,
)
from frappe_engine.scaffold_plans import prepare_scaffold_plan
from frappe_engine.template_context import JinjaTemplateContextService
from frappe_vscode.frappe_parser import FrappeParser
from frappe_vscode.navigation_service import NavigationService
from frappe_vscode.utils import get_doc_type_suggestions
import mcp_stdio
import validate_ci


def _make_mini_bench(root: Path, frappe_ver: str = "15.10.0") -> Path:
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


class Step3CiMcpEditorE2ETests(unittest.TestCase):
    def test_frappe_version_env_precedence_in_engine_initialize(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bench = _make_mini_bench(Path(td), frappe_ver="15.10.0")
            engine = FrappeEngine()
            with mock.patch.dict(os.environ, {"FRAPPE_VERSION": "16"}):
                engine.initialize([str(bench)], configured_bench_path=str(bench))
                self.assertEqual(engine.get_frappe_major_version(), 16)

            # Explicit override beats env var
            engine2 = FrappeEngine()
            with mock.patch.dict(os.environ, {"FRAPPE_VERSION": "16"}):
                engine2.initialize(
                    [str(bench)],
                    configured_bench_path=str(bench),
                    configured_frappe_version="15",
                )
                self.assertEqual(engine2.get_frappe_major_version(), 15)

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

    def test_jinja_hover_and_jinja_methods_and_macros(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bench = _make_mini_bench(Path(td))
            engine = FrappeEngine()
            engine.initialize([str(bench)], configured_bench_path=str(bench))
            svc = JinjaTemplateContextService(engine)
            tpl_path = str(
                bench / "apps" / "my_app" / "my_app" / "my_module" / "doctype" / "sales_order" / "sales_order.html"
            )
            src = Path(tpl_path).read_text(encoding="utf-8")

            # Hover over doc.grand_total on line 1
            col = src.splitlines()[1].index("grand_total") + 2
            hover = svc.hover(src, file_path=tpl_path, position=lsp.Position(line=1, character=col))
            self.assertIsNotNone(hover)
            self.assertIn("grand_total", hover.contents.value)
            self.assertIn("Currency", hover.contents.value)

            # Completion includes hook jinja.methods and local macro
            comp_src = "{% macro render_row(item) %}{% endmacro %}\n{{ "
            comp = svc.complete(comp_src, file_path=tpl_path, position=lsp.Position(line=1, character=3))
            self.assertIsNotNone(comp)
            labels = {item.label for item in comp.items}
            self.assertIn("fmt_money", labels)
            self.assertIn("render_row", labels)

    def test_navigation_endpoint_overrides_and_field_definition(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bench = _make_mini_bench(Path(td))
            engine = FrappeEngine()
            engine.initialize([str(bench)], configured_bench_path=str(bench))
            nav = NavigationService(engine)

            targets = nav.resolve_endpoint_targets("my_app.api.orig_fn")
            roles = [t.role for t in targets]
            self.assertIn("original", roles)
            self.assertIn("override", roles)

            loc = nav.find_field_definition("Sales Order", "grand_total")
            self.assertIsNotNone(loc)
            self.assertTrue(loc.uri.endswith("sales_order.json"))

    def test_quote_safe_doctype_suggestions_and_fixtures_snippet_plural_singular(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bench = _make_mini_bench(Path(td))
            parser = FrappeParser()
            parser.engine.initialize([str(bench)], configured_bench_path=str(bench))

            pos = lsp.Position(line=0, character=15)
            cl = get_doc_type_suggestions(parser, "Sales", True, position=pos)
            self.assertTrue(any(i.label == "Sales Order" for i in cl.items))
            so_item = next(i for i in cl.items if i.label == "Sales Order")
            self.assertIsNotNone(so_item.text_edit)
            self.assertEqual(so_item.text_edit.range.start.character, 10)
            self.assertEqual(so_item.text_edit.range.end.character, 15)

            plan_plural = prepare_scaffold_plan(
                parser.engine,
                kind="fixtures_snippet",
                params={"doctypes": ["Sales Order", "Customer"], "module_filter": "My Module"},
            )
            self.assertTrue(plan_plural.ok)
            self.assertIn("Sales Order", plan_plural.preview_text or "")
            self.assertIn("Customer", plan_plural.preview_text or "")
            self.assertIn("My Module", plan_plural.preview_text or "")

            plan_singular = prepare_scaffold_plan(
                parser.engine,
                kind="fixtures_snippet",
                params={"doctype": "Sales Order", "module": "My Module"},
            )
            self.assertTrue(plan_singular.ok)
            self.assertIn("Sales Order", plan_singular.preview_text or "")

    def test_mcp_stdio_read_bounded_line_rejects_oversized_frame(self) -> None:
        small_stream = io.BytesIO(b'{"jsonrpc":"2.0","id":1}\n')
        line, too_large = mcp_stdio.read_bounded_line(small_stream, 1024)
        self.assertFalse(too_large)
        self.assertEqual(line, '{"jsonrpc":"2.0","id":1}\n')

        big_stream = io.BytesIO(b"x" * 200 + b"\n" + b"next\n")
        line2, too_large2 = mcp_stdio.read_bounded_line(big_stream, 64)
        self.assertTrue(too_large2)
        self.assertEqual(line2, "")
        # Next line is cleanly aligned
        line3, too_large3 = mcp_stdio.read_bounded_line(big_stream, 64)
        self.assertFalse(too_large3)
        self.assertEqual(line3, "next\n")

    def test_ci_exits_2_on_clamped_frappe_version(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bench = _make_mini_bench(Path(td), frappe_ver="99.0.0")
            exit_code = validate_ci.main(["--bench", str(bench), "--format", "json"])
            self.assertEqual(exit_code, 2)


if __name__ == "__main__":
    unittest.main()

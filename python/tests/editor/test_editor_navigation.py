"""Unit tests for Task 08.3: Hooks, Patches, Endpoints & References Navigation (F034, F036, F038-F041)."""

from __future__ import annotations

import json
import os
import tempfile
import unittest

from lsprotocol import types as lsp

from frappe_engine.bench_graph import FrappeEngine
from frappe_vscode.navigation_service import NavigationService


def _write(path: str, content: str) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)
    return path


class TestEditorNavigation(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.bench = self._tmp.name
        app_root = os.path.join(self.bench, "apps", "demo_app")
        self.pkg = os.path.join(app_root, "demo_app")
        _write(os.path.join(self.bench, "sites", "apps.txt"), "demo_app\n")
        _write(os.path.join(app_root, "pyproject.toml"), '[project]\nname = "demo_app"\n')
        _write(os.path.join(self.pkg, "__init__.py"), '__version__ = "0.0.1"\n')

        # DocType Sales Invoice
        self.si_json = _write(
            os.path.join(self.pkg, "selling", "doctype", "sales_invoice", "sales_invoice.json"),
            json.dumps(
                {
                    "doctype": "DocType",
                    "name": "Sales Invoice",
                    "module": "Selling",
                    "fields": [
                        {"fieldname": "customer", "fieldtype": "Link", "options": "Customer"},
                        {"fieldname": "status", "fieldtype": "Select", "options": "Draft\nSubmitted"},
                    ],
                },
                indent=2,
            ),
        )
        self.si_py = _write(
            os.path.join(self.pkg, "selling", "doctype", "sales_invoice", "sales_invoice.py"),
            (
                "import frappe\n"
                "from frappe.model.document import Document\n\n"
                "class SalesInvoice(Document):\n"
                "    def validate(self):\n"
                "        self.status = 'Draft'\n"
            ),
        )

        # API + override
        self.api_py = _write(
            os.path.join(self.pkg, "api.py"),
            (
                "import frappe\n\n"
                "@frappe.whitelist()\n"
                "def get_summary(invoice):\n"
                '    doc = frappe.get_doc("Sales Invoice", invoice)\n'
                "    return doc.customer\n\n"
                "@frappe.whitelist(allow_guest=True)\n"
                "def override_summary(invoice):\n"
                "    return {}\n\n"
                "def on_invoice_validate(doc, method):\n"
                "    pass\n"
            ),
        )

        # Patch module with nested execute() inside class + top-level def execute()
        self.patch_py = _write(
            os.path.join(self.pkg, "patches", "v1", "fix_status.py"),
            (
                "class Helper:\n"
                "    def execute(self):\n"
                "        return 0\n\n"
                "def execute():\n"
                "    pass\n"
            ),
        )
        _write(os.path.join(self.pkg, "patches", "__init__.py"), "")
        _write(os.path.join(self.pkg, "patches", "v1", "__init__.py"), "")

        self.patches_txt = _write(
            os.path.join(self.pkg, "patches.txt"),
            (
                "[pre_model_sync]\n"
                "demo_app.patches.v1.fix_status #2026-01\n"
                "[post_model_sync]\n"
                "execute:frappe.reload_doc('selling', 'doctype', 'sales_invoice')\n"
            ),
        )

        self.hooks_py = _write(
            os.path.join(self.pkg, "hooks.py"),
            (
                'app_name = "demo_app"\n'
                'doc_events = {\n'
                '    "Sales Invoice": {\n'
                '        "validate": "demo_app.api.on_invoice_validate",\n'
                '    }\n'
                '}\n'
                'override_whitelisted_methods = {\n'
                '    "demo_app.api.get_summary": "demo_app.api.override_summary",\n'
                '}\n'
            ),
        )

        self.engine = FrappeEngine(storage_dir=os.path.join(self.bench, ".cache"))
        self.engine.initialize([self.bench])
        self.nav = NavigationService(self.engine)

    def tearDown(self) -> None:
        self.engine.close()
        self._tmp.cleanup()

    # --- F036 & F038: patches.txt completion & navigation ---

    def test_f036_patches_txt_header_and_module_completion(self) -> None:
        src = "[pre_\n"
        res = self.nav.complete_patches_txt(src, lsp.Position(line=0, character=5))
        self.assertIsNotNone(res)
        labels = [i.label for i in res.items]
        self.assertIn("[pre_model_sync]", labels)

        # No completion inside comment
        self.assertIsNone(self.nav.complete_patches_txt("# [pre_", lsp.Position(line=0, character=7)))

        # Inline execute: offers dotted callable completions
        exec_res = self.nav.complete_patches_txt("execute:demo_app.api.", lsp.Position(line=0, character=21))
        self.assertIsNotNone(exec_res)
        self.assertIn("demo_app.api.on_invoice_validate", [i.label for i in exec_res.items])

        # Module completion offers indexed patch modules
        mod_src = "[pre_model_sync]\ndemo_app.patches.v1.\n"
        mod_res = self.nav.complete_patches_txt(mod_src, lsp.Position(line=1, character=20))
        self.assertIsNotNone(mod_res)
        self.assertIn("demo_app.patches.v1.fix_status", [i.label for i in mod_res.items])

    def test_f038_patches_txt_navigates_to_top_level_execute_preserving_suffix(self) -> None:
        with open(self.patches_txt, encoding="utf-8") as fh:
            src = fh.read()
        # Cursor on line 1 ("demo_app.patches.v1.fix_status #2026-01")
        locs = self.nav.definition_in_patches_txt(
            src, self.patches_txt, lsp.Position(line=1, character=15)
        )
        self.assertEqual(len(locs), 1)
        self.assertTrue(locs[0].uri.endswith("fix_status.py"))
        # Line 4 (0-indexed) is top-level `def execute():`, NOT line 1 nested `Helper.execute`
        self.assertEqual(locs[0].range.start.line, 4)

        # Inline execute: unresolved symbol returns empty (use bench app symbol so host-installed frappe never shadows it)
        unresolved_src = "execute:demo_app.api.nonexistent_fn()\n"
        inline_locs = self.nav.definition_in_patches_txt(
            unresolved_src, self.patches_txt, lsp.Position(line=0, character=25)
        )
        self.assertEqual(inline_locs, [])

        # Inline execute: resolved dotted callable navigates directly to its definition
        exec_src = "execute:demo_app.api.on_invoice_validate()\n"
        exec_locs = self.nav.definition_in_patches_txt(
            exec_src, self.patches_txt, lsp.Position(line=0, character=25)
        )
        self.assertEqual(len(exec_locs), 1)
        self.assertTrue(exec_locs[0].uri.endswith("api.py"))

    def test_patches_txt_folding_ranges(self) -> None:
        src = (
            "[pre_model_sync]\n"
            "demo_app.patches.v1.fix_status\n"
            "execute:frappe.reload_doc('core', 'doctype', 'user')\n"
            "\n"
            "[post_model_sync]\n"
            "demo_app.patches.v1.after_sync\n"
            "\n"
        )
        ranges = self.nav.folding_ranges_in_patches_txt(src)
        self.assertEqual(
            [(r.start_line, r.end_line, r.kind) for r in ranges],
            [
                (0, 2, lsp.FoldingRangeKind.Region),
                (4, 5, lsp.FoldingRangeKind.Region),
            ],
        )

    # --- F034 & F039: hooks.py dotted-path completion & bidirectional navigation ---

    def test_f034_and_f039_hooks_dotted_path_and_bidirectional_navigation(self) -> None:
        res = self.nav.complete_dotted_path(
            "demo_app.api.",
            lsp.Position(line=0, character=13),
            within_string=True,
            target_kind="callable",
        )
        self.assertIsNotNone(res)
        labels = [i.label for i in res.items]
        self.assertIn("demo_app.api.on_invoice_validate", labels)
        self.assertLessEqual(len(res.items), 40)

        # Reverse navigation: from on_invoice_validate -> hooks.py registration
        reverse = self.nav.find_hook_registrations_for_target("demo_app.api.on_invoice_validate")
        self.assertGreaterEqual(len(reverse), 1)
        self.assertTrue(any(loc.uri.endswith("hooks.py") for loc in reverse))

    # --- F040: JS Whitelisted Method Navigation (original + override) ---

    def test_f040_js_endpoint_navigation_returns_original_and_override_with_eligibility(self) -> None:
        resolved = self.nav.resolve_endpoint_targets("demo_app.api.get_summary")
        self.assertEqual(len(resolved), 2)
        roles = {t.role for t in resolved}
        self.assertIn("original", roles)
        self.assertIn("override", roles)
        orig = next(t for t in resolved if t.role == "original")
        ovr = next(t for t in resolved if t.role == "override")
        self.assertTrue(orig.is_whitelisted)
        self.assertFalse(orig.allow_guest)
        self.assertTrue(ovr.is_whitelisted)
        self.assertTrue(ovr.allow_guest)

    # --- F041: DocType & Field References ---

    def test_f041_find_doctype_and_field_references_partitions_proven_and_uncertain(self) -> None:
        report = self.nav.find_doctype_references("Sales Invoice")
        self.assertTrue(report.coverage_complete)
        self.assertGreaterEqual(len(report.proven), 1)
        uris = [loc.uri for loc in report.proven]
        self.assertTrue(any(u.endswith("api.py") for u in uris), f"Expected api.py call site in {uris}")
        self.assertTrue(any(u.endswith("hooks.py") for u in uris), f"Expected hooks.py in {uris}")

        field_report = self.nav.find_field_references("Sales Invoice", "customer")
        self.assertEqual(field_report.owner_doctype, "Sales Invoice")
        self.assertEqual(field_report.fieldname, "customer")
        # Definition of field in sales_invoice.json is always included
        field_uris = [loc.uri for loc in field_report.proven]
        self.assertTrue(any(u.endswith("sales_invoice.json") for u in field_uris))


import json as _nav_json
import pathlib as _nav_pathlib
import tempfile as _nav_tmp
from frappe_engine.bench_graph import FrappeEngine as _NavEngine
from frappe_vscode.navigation_service import NavigationService as _NavSvc


def _make_nav_sales_bench(root: _nav_pathlib.Path, frappe_ver: str = "15.10.0") -> _nav_pathlib.Path:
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
        _nav_json.dumps(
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
        _nav_json.dumps(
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



class TestNavigationOverridesAndFieldDef(unittest.TestCase):
    def test_navigation_endpoint_overrides_and_field_definition(self) -> None:
        with _nav_tmp.TemporaryDirectory() as td:
            bench = _make_nav_sales_bench(_nav_pathlib.Path(td))
            engine = _NavEngine()
            engine.initialize([str(bench)], configured_bench_path=str(bench))
            nav = _NavSvc(engine)

            targets = nav.resolve_endpoint_targets("my_app.api.orig_fn")
            roles = [t.role for t in targets]
            self.assertIn("original", roles)
            self.assertIn("override", roles)

            loc = nav.find_field_definition("Sales Order", "grand_total")
            self.assertIsNotNone(loc)
            self.assertTrue(loc.uri.endswith("sales_order.json"))

if __name__ == "__main__":
    unittest.main()

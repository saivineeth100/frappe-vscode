"""Unit tests for Task 08.5: Static Jinja & Embedded Templates (F042, F043, F044)."""

from __future__ import annotations

import json
import os
import tempfile
import unittest

from lsprotocol import types as lsp

from frappe_engine.bench_graph import FrappeEngine
from frappe_engine.template_context import JinjaTemplateContextService


def _write(path: str, content: str) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)
    return path


class TestTemplateContext(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.bench = self._tmp.name
        app_root = os.path.join(self.bench, "apps", "demo_app")
        pkg = os.path.join(app_root, "demo_app")
        _write(os.path.join(self.bench, "sites", "apps.txt"), "demo_app\n")
        _write(os.path.join(app_root, "pyproject.toml"), '[project]\nname = "demo_app"\n')
        _write(os.path.join(pkg, "__init__.py"), '__version__ = "0.0.1"\n')
        _write(
            os.path.join(pkg, "hooks.py"),
            (
                'app_name = "demo_app"\n'
                'jinja = {\n'
                '    "methods": ["demo_app.jinja_helpers.format_badge"],\n'
                '    "filters": ["demo_app.jinja_helpers.money_tag"],\n'
                '}\n'
            ),
        )

        # Nested child tables: Sales Invoice -> items (Sales Invoice Item) -> taxes (Item Tax Detail)
        _write(
            os.path.join(pkg, "selling", "doctype", "item_tax_detail", "item_tax_detail.json"),
            json.dumps(
                {
                    "doctype": "DocType",
                    "name": "Item Tax Detail",
                    "module": "Selling",
                    "istable": 1,
                    "fields": [
                        {"fieldname": "tax_rate", "fieldtype": "Float", "label": "Tax Rate"},
                        {"fieldname": "tax_amount", "fieldtype": "Currency", "label": "Tax Amount"},
                    ],
                },
                indent=2,
            ),
        )
        _write(
            os.path.join(pkg, "selling", "doctype", "sales_invoice_item", "sales_invoice_item.json"),
            json.dumps(
                {
                    "doctype": "DocType",
                    "name": "Sales Invoice Item",
                    "module": "Selling",
                    "istable": 1,
                    "fields": [
                        {"fieldname": "item_code", "fieldtype": "Data", "label": "Item Code"},
                        {"fieldname": "qty", "fieldtype": "Float", "label": "Qty"},
                        {"fieldname": "taxes", "fieldtype": "Table", "options": "Item Tax Detail"},
                    ],
                },
                indent=2,
            ),
        )
        _write(
            os.path.join(pkg, "selling", "doctype", "sales_invoice", "sales_invoice.json"),
            json.dumps(
                {
                    "doctype": "DocType",
                    "name": "Sales Invoice",
                    "module": "Selling",
                    "fields": [
                        {"fieldname": "sec_1", "fieldtype": "Section Break"},
                        {"fieldname": "customer", "fieldtype": "Link", "options": "Customer"},
                        {"fieldname": "grand_total", "fieldtype": "Currency"},
                        {"fieldname": "items", "fieldtype": "Table", "options": "Sales Invoice Item"},
                    ],
                },
                indent=2,
            ),
        )

        # Print Format metadata binding Sales Invoice
        pf_dir = os.path.join(pkg, "selling", "print_format", "custom_invoice")
        _write(
            os.path.join(pf_dir, "custom_invoice.json"),
            json.dumps(
                {
                    "doctype": "Print Format",
                    "name": "Custom Invoice",
                    "doc_type": "Sales Invoice",
                },
                indent=2,
            ),
        )
        self.pf_html = os.path.join(pf_dir, "custom_invoice.html")
        _write(self.pf_html, "<div>{{ doc.customer }}</div>\n")

        self.engine = FrappeEngine(storage_dir=os.path.join(self.bench, ".cache"))
        self.engine.initialize([self.bench])
        self.svc = JinjaTemplateContextService(self.engine)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_f042_frappe_jinja_globals_filters_and_ignores_plain_html_and_comments(self) -> None:
        # Inside {{ frappe. }} -> safe Jinja namespace exports (NOT arbitrary Python internals)
        src = "{{ frappe.for }}"
        res = self.svc.complete(src, file_path=self.pf_html, position=lsp.Position(line=0, character=13))
        self.assertIsNotNone(res)
        labels = {i.label for i in res.items}
        self.assertIn("format", labels)
        self.assertIn("format_value", labels)

        # Pipe filter context -> includes custom hooks.py jinja filter
        filt_src = "{{ doc.grand_total | money_ }}"
        res_filt = self.svc.complete(
            filt_src, file_path=self.pf_html, position=lsp.Position(line=0, character=27)
        )
        self.assertIsNotNone(res_filt)
        self.assertIn("money_tag", {i.label for i in res_filt.items})

        # Plain HTML text, Jinja comment {# ... #}, and {% raw %} yield None
        self.assertIsNone(
            self.svc.complete("<p>doc.cust</p>", file_path=self.pf_html, position=lsp.Position(line=0, character=11))
        )
        self.assertIsNone(
            self.svc.complete("{# doc.cust #}", file_path=self.pf_html, position=lsp.Position(line=0, character=11))
        )
        self.assertIsNone(
            self.svc.complete(
                "{% raw %}{{ doc.cust }}{% endraw %}",
                file_path=self.pf_html,
                position=lsp.Position(line=0, character=20),
            )
        )

    def test_f043_doc_fields_get_formatted_aliasing_and_shadowing(self) -> None:
        # doc.<field> excludes layout fields
        src = "{{ doc. }}"
        res = self.svc.complete(src, file_path=self.pf_html, position=lsp.Position(line=0, character=7))
        self.assertIsNotNone(res)
        labels = {i.label for i in res.items}
        self.assertIn("customer", labels)
        self.assertIn("grand_total", labels)
        self.assertNotIn("sec_1", labels)

        # doc.get_formatted("...")
        fmt_src = '{{ doc.get_formatted("grand_") }}'
        res_fmt = self.svc.complete(
            fmt_src, file_path=self.pf_html, position=lsp.Position(line=0, character=28)
        )
        self.assertIsNotNone(res_fmt)
        self.assertIn("grand_total", {i.label for i in res_fmt.items})

        # {% set inv = doc %} propagates owner; {% set doc = "text" %} drops owner
        alias_src = "{% set inv = doc %}\n{{ inv.cust }}\n{% set doc = 'x' %}\n{{ doc.cust }}\n"
        res_alias = self.svc.complete(
            alias_src, file_path=self.pf_html, position=lsp.Position(line=1, character=11)
        )
        self.assertIsNotNone(res_alias)
        self.assertIn("customer", {i.label for i in res_alias.items})

        res_shadowed = self.svc.complete(
            alias_src, file_path=self.pf_html, position=lsp.Position(line=3, character=11)
        )
        self.assertIsNone(res_shadowed)

    def test_f044_nested_child_table_loops_shadowing_restoration_and_else_isolation(self) -> None:
        tpl = (
            "{% for row in doc.items %}\n"
            "  {{ row.item_ }}\n"
            "  {% for tax in row.taxes %}\n"
            "    {{ tax.tax_ }}\n"
            "  {% endfor %}\n"
            "  {{ row.qt }}\n"
            "{% else %}\n"
            "  {{ row.item_ }}\n"
            "{% endfor %}\n"
            "{{ row.item_ }}\n"
        )
        # Line 1: outer loop row -> Sales Invoice Item
        r1 = self.svc.complete(tpl, file_path=self.pf_html, position=lsp.Position(line=1, character=14))
        self.assertIsNotNone(r1)
        self.assertIn("item_code", {i.label for i in r1.items})

        # Line 3: inner loop tax -> Item Tax Detail
        r3 = self.svc.complete(tpl, file_path=self.pf_html, position=lsp.Position(line=3, character=15))
        self.assertIsNotNone(r3)
        self.assertIn("tax_rate", {i.label for i in r3.items})
        self.assertIn("tax_amount", {i.label for i in r3.items})

        # Line 5: after inner endfor, outer row is restored -> Sales Invoice Item
        r5 = self.svc.complete(tpl, file_path=self.pf_html, position=lsp.Position(line=5, character=11))
        self.assertIsNotNone(r5)
        self.assertIn("qty", {i.label for i in r5.items})

        # Line 7: inside {% else %}, row must NOT be bound
        r7 = self.svc.complete(tpl, file_path=self.pf_html, position=lsp.Position(line=7, character=14))
        self.assertIsNone(r7)

        # Line 9: after outer {% endfor %}, row must NOT leak
        r9 = self.svc.complete(tpl, file_path=self.pf_html, position=lsp.Position(line=9, character=12))
        self.assertIsNone(r9)


import json as _tpl_json
import pathlib as _tpl_pathlib
import tempfile as _tpl_tmp
from lsprotocol import types as _tpl_lsp
from frappe_engine.bench_graph import FrappeEngine as _TplEngine
from frappe_engine.template_context import JinjaTemplateContextService as _TplSvc


def _make_tpl_sales_bench(root: _tpl_pathlib.Path, frappe_ver: str = "15.10.0") -> _tpl_pathlib.Path:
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
        _tpl_json.dumps(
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
        _tpl_json.dumps(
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



class TestJinjaHoverAndMacros(unittest.TestCase):
    def test_jinja_hover_and_jinja_methods_and_macros(self) -> None:
        with _tpl_tmp.TemporaryDirectory() as td:
            bench = _make_tpl_sales_bench(_tpl_pathlib.Path(td))
            engine = _TplEngine()
            engine.initialize([str(bench)], configured_bench_path=str(bench))
            svc = _TplSvc(engine)
            tpl_path = str(
                bench / "apps" / "my_app" / "my_app" / "my_module" / "doctype" / "sales_order" / "sales_order.html"
            )
            src = _tpl_pathlib.Path(tpl_path).read_text(encoding="utf-8")

            # Hover over doc.grand_total on line 1
            col = src.splitlines()[1].index("grand_total") + 2
            hover = svc.hover(src, file_path=tpl_path, position=_tpl_lsp.Position(line=1, character=col))
            self.assertIsNotNone(hover)
            self.assertIn("grand_total", hover.contents.value)
            self.assertIn("Currency", hover.contents.value)

            # Completion includes hook jinja.methods and local macro
            comp_src = "{% macro render_row(item) %}{% endmacro %}\n{{ "
            comp = svc.complete(comp_src, file_path=tpl_path, position=_tpl_lsp.Position(line=1, character=3))
            self.assertIsNotNone(comp)
            labels = {item.label for item in comp.items}
            self.assertIn("fmt_money", labels)
            self.assertIn("render_row", labels)

if __name__ == "__main__":
    unittest.main()

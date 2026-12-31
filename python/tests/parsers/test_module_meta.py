"""Unit tests for pure-stdlib modules.txt and config/desktop.py parsers (C06)."""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from frappe_engine.module_meta import parse_desktop_py, parse_modules_txt


class TestModuleMeta(unittest.TestCase):
    def test_parse_modules_txt_preserves_lines_slugs_and_ignores_comments(self) -> None:
        text = (
            "# Header comment\n"
            "\n"
            "Accounts\n"
            "Stock Management\n"
            "  Sub-Contracting  \n"
            "# Trailing\n"
        )
        entries = parse_modules_txt(text)
        self.assertEqual(len(entries), 3)
        self.assertEqual(entries[0].module_name, "Accounts")
        self.assertEqual(entries[0].module_slug, "accounts")
        self.assertEqual(entries[0].line, 3)
        self.assertEqual(entries[1].module_name, "Stock Management")
        self.assertEqual(entries[1].module_slug, "stock_management")
        self.assertEqual(entries[1].line, 4)
        self.assertEqual(entries[2].module_name, "Sub-Contracting")
        self.assertEqual(entries[2].module_slug, "sub_contracting")
        self.assertEqual(entries[2].line, 5)

    def test_parse_desktop_py_extracts_literal_entries_safely(self) -> None:
        source = (
            "from frappe import _\n\n"
            "def get_data():\n"
            "    return [\n"
            "        {\n"
            '            "module_name": "Demo Module",\n'
            '            "color": "grey",\n'
            '            "icon": "octicon octicon-file-directory",\n'
            '            "type": "module",\n'
            '            "label": _("Demo Module"),\n'
            '            "link": "modules/Demo Module",\n'
            '            "description": "Demo desk module",\n'
            "        },\n"
            "        dynamic_entry(),\n"
            "    ]\n"
        )
        entries = parse_desktop_py(source)
        self.assertEqual(len(entries), 1)
        item = entries[0]
        self.assertEqual(item.module_name, "Demo Module")
        self.assertEqual(item.module_slug, "demo_module")
        self.assertEqual(item.label, "Demo Module")
        self.assertEqual(item.color, "grey")
        self.assertEqual(item.icon, "octicon octicon-file-directory")
        self.assertEqual(item.link, "modules/Demo Module")
        self.assertEqual(item.description, "Demo desk module")
        self.assertEqual(item.line, 5)

    def test_parse_desktop_py_handles_syntax_error_and_single_dict(self) -> None:
        self.assertEqual(parse_desktop_py("def get_data(:\n"), ())
        source = (
            "def get_data():\n"
            '    return {"module_name": "Solo", "label": "Solo Label"}\n'
        )
        entries = parse_desktop_py(source)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].module_name, "Solo")
        self.assertEqual(entries[0].label, "Solo Label")


if __name__ == "__main__":
    unittest.main()

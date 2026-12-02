# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License.
"""Unit tests for the reorganized python/ LSP server and shared utilities."""

from __future__ import annotations

import pathlib
import sys
import types
import unittest

PYTHON_DIR = pathlib.Path(__file__).resolve().parent.parent
BUNDLED_LIBS_DIR = PYTHON_DIR.parent / "bundled" / "libs"

if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))
if BUNDLED_LIBS_DIR.is_dir() and str(BUNDLED_LIBS_DIR) not in sys.path:
    sys.path.append(str(BUNDLED_LIBS_DIR))

from lsp_common import ToolServer, ToolServerConfig, resolve_bundle_path


class TestPythonCommonLayout(unittest.TestCase):
    """Verify ToolServer and resolve_bundle_path work with the python/ layout."""

    def test_resolve_bundle_path_adds_python_and_libs(self) -> None:
        original = sys.path[:]
        try:
            root = resolve_bundle_path(str(PYTHON_DIR / "lsp_server.py"))
            self.assertEqual(pathlib.Path(root), PYTHON_DIR.parent)
            self.assertEqual(sys.path[0], str(PYTHON_DIR))
        finally:
            sys.path[:] = original

    def test_tool_server_defaults_and_workspace_routing(self) -> None:
        ts = ToolServer(
            ToolServerConfig(
                tool_module="frappe-vscode",
                tool_display="Frappe Support for VSCode",
                default_settings={"benchPath": ""},
            )
        )
        defaults = ts.get_global_defaults()
        self.assertEqual(defaults["benchPath"], "")
        self.assertEqual(defaults["importStrategy"], "useBundled")
        self.assertEqual(defaults["showNotifications"], "off")

    def test_lsp_server_initialize_resolves_bench_location(self) -> None:
        had_frappe = "frappe" in sys.modules
        orig_frappe = sys.modules.get("frappe")
        mock_frappe = types.ModuleType("frappe")
        mock_frappe.read_file = lambda *_args, **_kwargs: None
        mock_frappe.scrub = lambda value: value.lower().replace(" ", "_")
        sys.modules["frappe"] = mock_frappe
        try:
            import lsp_server

            self.assertEqual(lsp_server.TOOL_MODULE, "frappe-vscode")
            resolved = lsp_server._resolve_bench_location({"benchLocation": "/bench"})
            self.assertEqual(resolved, "/bench")
        finally:
            if had_frappe and orig_frappe is not None:
                sys.modules["frappe"] = orig_frappe
            else:
                sys.modules.pop("frappe", None)

    def test_base_doc_fields_and_mcp_setting_precedence(self) -> None:
        from frappe_vscode.utils import get_default_doc_fields
        import lsp_server

        std_fields = get_default_doc_fields(istable=False)
        self.assertNotIn("flags", std_fields)
        self.assertNotIn("doctype", std_fields)
        self.assertIn("docstatus", std_fields)
        self.assertNotIn("parent", std_fields)

        child_fields = get_default_doc_fields(istable=True)
        for col in ("parent", "parentfield", "parenttype"):
            self.assertIn(col, child_fields)

        orig_global = dict(lsp_server.TOOL_SERVER.global_settings)
        orig_ws = dict(lsp_server.TOOL_SERVER.workspace_settings)
        try:
            lsp_server.TOOL_SERVER.global_settings.update(
                {"mcp.enabled": False, "mcp.allowBenchExecution": True}
            )
            lsp_server.TOOL_SERVER.workspace_settings.clear()
            lsp_server.TOOL_SERVER.workspace_settings["/ws"] = {
                "mcp.enabled": True,
                "mcp.allowBenchExecution": False,
            }
            self.assertTrue(lsp_server._is_mcp_enabled())
            self.assertFalse(lsp_server._is_bench_execution_allowed())
        finally:
            lsp_server.TOOL_SERVER.global_settings.clear()
            lsp_server.TOOL_SERVER.global_settings.update(orig_global)
            lsp_server.TOOL_SERVER.workspace_settings.clear()
            lsp_server.TOOL_SERVER.workspace_settings.update(orig_ws)


if __name__ == "__main__":
    unittest.main()

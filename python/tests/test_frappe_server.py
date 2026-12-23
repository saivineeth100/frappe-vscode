# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License.
"""Unit tests for the reorganized python/ LSP server and shared utilities."""

from __future__ import annotations

import pathlib
import sys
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
            sys.path[:] = [p for p in sys.path if p != str(PYTHON_DIR)]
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
        import lsp_server

        self.assertEqual(lsp_server.TOOL_MODULE, "frappe-vscode")
        resolved = lsp_server._resolve_bench_location({"benchLocation": "/bench"})
        self.assertEqual(resolved, "/bench")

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

    def test_debugpy_path_normalization_validates_package(self) -> None:
        import tempfile
        from lsp_common.debug import _normalize_debugpy_parent

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            # Missing debugpy/__init__.py must be rejected
            stale = root / "stale" / "debugpy"
            stale.mkdir(parents=True)
            self.assertIsNone(_normalize_debugpy_parent(stale))
            self.assertIsNone(_normalize_debugpy_parent(root / "stale"))

            # Valid debugpy package accepts either the package dir or its parent libs dir
            valid_pkg = root / "libs" / "debugpy"
            valid_pkg.mkdir(parents=True)
            (valid_pkg / "__init__.py").write_text("", encoding="utf-8")
            self.assertEqual(_normalize_debugpy_parent(valid_pkg), str(root / "libs"))
            self.assertEqual(_normalize_debugpy_parent(root / "libs"), str(root / "libs"))

    def test_setup_debugpy_prepends_debugger_path(self) -> None:
        import os
        import sys
        import tempfile
        import types
        from unittest import mock
        from lsp_common.debug import setup_debugpy

        with tempfile.TemporaryDirectory() as tmp:
            libs_dir = pathlib.Path(tmp) / "libs"
            pkg_dir = libs_dir / "debugpy"
            pkg_dir.mkdir(parents=True)
            (pkg_dir / "__init__.py").write_text("", encoding="utf-8")

            fake_debugpy = types.ModuleType("debugpy")
            connected: list[tuple[str, int]] = []
            fake_debugpy.connect = lambda addr: connected.append(addr)  # type: ignore[attr-defined]

            orig_path = list(sys.path)
            try:
                with (
                    mock.patch.dict(
                        os.environ,
                        {"USE_DEBUGPY": "True", "DEBUGPY_PATH": str(pkg_dir)},
                        clear=False,
                    ),
                    mock.patch.dict(sys.modules, {"debugpy": fake_debugpy}),
                ):
                    setup_debugpy(port=5678, require_opt_in=True)
                    self.assertEqual(sys.path[0], str(libs_dir))
                    self.assertEqual(connected, [("127.0.0.1", 5678)])
            finally:
                sys.path[:] = orig_path


if __name__ == "__main__":
    unittest.main()

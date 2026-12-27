"""AST import-boundary enforcement tests for C04, C06, C09, C10, and C29 (Task 06b.5)."""

from __future__ import annotations

import ast
import pathlib
import unittest

PYTHON_DIR = pathlib.Path(__file__).resolve().parents[1]
ENGINE_DIR = PYTHON_DIR / "frappe_engine"
LSP_DIR = PYTHON_DIR / "frappe_lsp"


def _imported_modules(py_file: pathlib.Path) -> set[str]:
    """Return every top-level or relative module name imported by *py_file*."""
    tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    mods: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                mods.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            prefix = "." * node.level
            mod = node.module or ""
            mods.add(f"{prefix}{mod}")
            for alias in node.names:
                if mod:
                    mods.add(f"{prefix}{mod}.{alias.name}")
                else:
                    mods.add(f"{prefix}{alias.name}")
    return mods


def _runtime_imported_modules(py_file: pathlib.Path) -> set[str]:
    """Return module names imported at runtime (excluding `if TYPE_CHECKING:` blocks)."""
    tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    mods: set[str] = set()

    def _visit(node: ast.AST) -> None:
        if isinstance(node, ast.If):
            test = node.test
            if (isinstance(test, ast.Name) and test.id == "TYPE_CHECKING") or (
                isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING"
            ):
                for stmt in node.orelse:
                    _visit(stmt)
                return
        if isinstance(node, ast.Import):
            for alias in node.names:
                mods.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            prefix = "." * node.level
            mod = node.module or ""
            mods.add(f"{prefix}{mod}")
            for alias in node.names:
                mods.add(f"{prefix}{mod}.{alias.name}" if mod else f"{prefix}{alias.name}")
        for child in ast.iter_child_nodes(node):
            _visit(child)

    _visit(tree)
    return mods


class TestLayerBoundaries(unittest.TestCase):
    """Enforce unidirectional architecture boundaries from shared-engineering.md §2."""

    def test_zero_import_frappe_in_static_analysis_packages(self) -> None:
        for base in (ENGINE_DIR, LSP_DIR):
            for py_file in sorted(base.rglob("*.py")):
                mods = _imported_modules(py_file)
                self.assertFalse(
                    any(m == "frappe" or m.startswith("frappe.") for m in mods),
                    f"Forbidden 'import frappe' in {py_file.relative_to(PYTHON_DIR)}",
                )

    def test_c04_leaves_never_import_storage_diagnostics_or_lsp(self) -> None:
        c04_files = [
            ENGINE_DIR / "models.py",
            ENGINE_DIR / "security.py",
            ENGINE_DIR / "dependency_tracking.py",
            ENGINE_DIR / "spans.py",
        ]
        for py_file in c04_files:
            self.assertTrue(py_file.is_file(), f"Expected C04 leaf {py_file.name} to exist")
            mods = _imported_modules(py_file)
            for forbidden in ("storage", "diagnostics", "frappe_lsp", "mcp_protocol", "mcp_server"):
                self.assertFalse(
                    any(forbidden in m.split(".") for m in mods),
                    f"C04 leaf {py_file.name} must not import {forbidden}: found {sorted(mods)}",
                )
            runtime_mods = _runtime_imported_modules(py_file)
            for forbidden_rt in ("hook_index", "schema_index", "bench_graph", "queries"):
                self.assertFalse(
                    any(forbidden_rt in m.split(".") for m in runtime_mods),
                    f"C04 leaf {py_file.name} must not runtime-import {forbidden_rt}: found {sorted(runtime_mods)}",
                )

    def test_c05_storage_never_imports_higher_layers(self) -> None:
        storage_files = sorted((ENGINE_DIR / "storage").rglob("*.py"))
        self.assertGreater(len(storage_files), 0)
        for py_file in storage_files:
            mods = _imported_modules(py_file)
            for forbidden in (
                "queries",
                "bench_graph",
                "hooks_evaluator",
                "schema_merger",
                "diagnostics",
                "frappe_lsp",
                "mcp_protocol",
                "mcp_server",
            ):
                self.assertFalse(
                    any(forbidden in m.split(".") for m in mods),
                    f"C05 storage module {py_file.relative_to(PYTHON_DIR)} must not import {forbidden}: found {sorted(mods)}",
                )

    def test_c06_parsers_and_registry_never_import_diagnostics_or_lsp(self) -> None:
        c06_files = [
            ENGINE_DIR / "js_analyzer.py",
            ENGINE_DIR / "patches.py",
            ENGINE_DIR / "parso_analyzer.py",
            ENGINE_DIR / "hooks_evaluator.py",
            *sorted((ENGINE_DIR / "registry").rglob("*.py")),
        ]
        for py_file in c06_files:
            mods = _imported_modules(py_file)
            for forbidden in ("diagnostics", "frappe_lsp", "mcp_protocol", "mcp_server"):
                self.assertFalse(
                    any(forbidden in m.split(".") for m in mods),
                    f"C06 module {py_file.relative_to(PYTHON_DIR)} must not import {forbidden}: found {sorted(mods)}",
                )

    def test_c09_rules_and_runner_are_pure_no_pathlib_or_sqlite(self) -> None:
        c09_files = [
            ENGINE_DIR / "diagnostics" / "runner.py",
            *sorted((ENGINE_DIR / "diagnostics" / "rules").glob("*.py")),
        ]
        for py_file in c09_files:
            mods = _imported_modules(py_file)
            for forbidden in ("pathlib", "sqlite3", "subprocess"):
                self.assertFalse(
                    any(m == forbidden or m.startswith(f"{forbidden}.") for m in mods),
                    f"C09 pure module {py_file.relative_to(PYTHON_DIR)} must not import {forbidden}",
                )

    def test_c09_rules_never_import_runner_service_prospective_or_storage(self) -> None:
        for py_file in sorted((ENGINE_DIR / "diagnostics" / "rules").glob("*.py")):
            mods = _imported_modules(py_file)
            for forbidden in ("runner", "service", "prospective", "storage", "frappe_lsp"):
                self.assertFalse(
                    any(forbidden in m.split(".") for m in mods),
                    f"C09 rule {py_file.name} must not import {forbidden}: found {sorted(mods)}",
                )


if __name__ == "__main__":
    unittest.main()

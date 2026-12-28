"""Pure-stdlib static parsers for Frappe ``modules.txt`` and ``config/desktop.py`` (C06).

Zero I/O, zero ``frappe`` import, zero ``exec``/``eval`` execution.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass

from .models import scrub


@dataclass(frozen=True, slots=True)
class ParsedModuleEntry:
    """Canonical module declaration from an app's ``modules.txt``."""

    module_name: str
    module_slug: str
    line: int


@dataclass(frozen=True, slots=True)
class ParsedDesktopEntry:
    """Static literal entry extracted from legacy ``config/desktop.py`` ``get_data()``."""

    module_name: str
    module_slug: str
    label: str | None = None
    icon: str | None = None
    color: str | None = None
    link: str | None = None
    description: str | None = None
    line: int = 1


def parse_modules_txt(text: str) -> tuple[ParsedModuleEntry, ...]:
    """Parse canonical module names from ``modules.txt`` preserving 1-based line numbers."""
    entries: list[ParsedModuleEntry] = []
    for idx, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        entries.append(
            ParsedModuleEntry(
                module_name=stripped,
                module_slug=scrub(stripped),
                line=idx,
            )
        )
    return tuple(entries)


def _literal_str_or_translated(node: ast.expr | None) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "_"
        and node.args
        and isinstance(node.args[0], ast.Constant)
        and isinstance(node.args[0].value, str)
    ):
        return node.args[0].value
    return None


def _dict_to_desktop_entry(node: ast.Dict) -> ParsedDesktopEntry | None:
    values: dict[str, str] = {}
    for key_node, val_node in zip(node.keys, node.values):
        if not (isinstance(key_node, ast.Constant) and isinstance(key_node.value, str)):
            continue
        extracted = _literal_str_or_translated(val_node)
        if extracted is not None:
            values[key_node.value] = extracted
    mod_name = values.get("module_name", "").strip()
    if not mod_name:
        return None
    return ParsedDesktopEntry(
        module_name=mod_name,
        module_slug=scrub(mod_name),
        label=values.get("label"),
        icon=values.get("icon"),
        color=values.get("color"),
        link=values.get("link"),
        description=values.get("description"),
        line=getattr(node, "lineno", 1) or 1,
    )


def _extract_returned_dicts(func_node: ast.FunctionDef) -> list[ast.Dict]:
    dicts: list[ast.Dict] = []
    for stmt in func_node.body:
        if not isinstance(stmt, ast.Return) or stmt.value is None:
            continue
        val = stmt.value
        if isinstance(val, ast.Dict):
            dicts.append(val)
            continue
        if isinstance(val, (ast.List, ast.Tuple)):
            dicts.extend(elt for elt in val.elts if isinstance(elt, ast.Dict))
    return dicts


def parse_desktop_py(text: str) -> tuple[ParsedDesktopEntry, ...]:
    """Safely extract literal module entries from ``config/desktop.py`` ``get_data()``."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return ()
    entries: list[ParsedDesktopEntry] = []
    for node in tree.body:
        if not (isinstance(node, ast.FunctionDef) and node.name == "get_data"):
            continue
        for dict_node in _extract_returned_dicts(node):
            entry = _dict_to_desktop_entry(dict_node)
            if entry is not None:
                entries.append(entry)
    return tuple(entries)

"""Bounded static parso CST evaluator for Frappe hooks.py files (zero exec/eval)."""

from __future__ import annotations

import ast
from dataclasses import dataclass
import os
import re
from typing import TYPE_CHECKING, Any, Literal

import parso.tree

from .models import (
    HookEntry,
    MergedHooks,
    OpaqueHookValue,
    OverrideChain,
)
from .python_source import python_source
from .registry import DEFAULT_REGISTRY, VersionedRegistry

if TYPE_CHECKING:
    from .bench_graph import FrappeEngine

MAX_EVAL_DEPTH = 16
MAX_EVAL_STEPS = 5000

_OPAQUE_SENTINEL = object()


class _BudgetExceeded(Exception):
    """Raised internally when static CST evaluation exceeds step/depth budget."""


class _OpaqueExpr(Exception):
    """Raised internally when an expression depends on runtime/dynamic state."""


class _HooksEvaluator:
    def __init__(
        self,
        app_name: str,
        file_path: str,
        app_version: str | None,
        registry: VersionedRegistry | None = None,
    ) -> None:
        self.app_name = app_name
        self.file_path = file_path
        self.registry = registry or DEFAULT_REGISTRY
        self.env: dict[str, Any] = {}
        if app_version is not None:
            self.env["__version__"] = app_version
        self.opaque_hooks: list[OpaqueHookValue] = []
        self.steps = 0

    def _tick(self) -> None:
        self.steps += 1
        if self.steps > MAX_EVAL_STEPS:
            raise _BudgetExceeded()

    def _record_opaque(self, hook_name: str, node: parso.tree.NodeOrLeaf) -> None:
        self.opaque_hooks.append(
            OpaqueHookValue(
                app_name=self.app_name,
                hook_name=hook_name,
                file_path=self.file_path,
                line=node.start_pos[0],
                raw_expr=node.get_code().strip(),
            )
        )

    def evaluate_module(
        self,
        tree: Any,
        *,
        include_all_known: bool = False,
        include_all: bool = False,
    ) -> dict[str, Any]:
        for stmt in getattr(tree, "children", []):
            try:
                self._eval_stmt(stmt, depth=0)
            except (_BudgetExceeded, _OpaqueExpr):
                continue
        if include_all:
            return {k: v for k, v in self.env.items() if not k.startswith("_")}
        allowed = (
            self.registry.known_hook_names
            if include_all_known
            else self.registry.tracked_hook_names
        )
        return {k: v for k, v in self.env.items() if k in allowed}

    def _find_assigned_hooks(self, node: parso.tree.NodeOrLeaf) -> set[str]:
        found: set[str] = set()
        tracked = self.registry.tracked_hook_names
        ntype = getattr(node, "type", None)
        if ntype == "expr_stmt":
            ch = getattr(node, "children", [])
            if len(ch) >= 3:
                lhs = ch[0]
                if lhs.type == "name" and lhs.value in tracked:
                    found.add(lhs.value)
                elif lhs.type == "atom_expr":
                    lhs_ch = getattr(lhs, "children", [])
                    if lhs_ch and lhs_ch[0].type == "name" and lhs_ch[0].value in tracked:
                        found.add(lhs_ch[0].value)
        elif ntype == "atom_expr":
            ch = getattr(node, "children", [])
            if (
                len(ch) >= 3
                and ch[0].type == "name"
                and ch[0].value in tracked
                and getattr(ch[1], "type", None) == "trailer"
                and len(getattr(ch[1], "children", [])) >= 2
                and ch[1].children[1].value in ("update", "append", "extend", "setdefault")
            ):
                found.add(ch[0].value)
        for ch in getattr(node, "children", []):
            found.update(self._find_assigned_hooks(ch))
        return found

    def _eval_stmt(self, node: parso.tree.NodeOrLeaf, depth: int) -> None:
        self._tick()
        if depth > MAX_EVAL_DEPTH:
            raise _BudgetExceeded()

        ntype = node.type
        if ntype in ("file_input", "simple_stmt"):
            for ch in getattr(node, "children", []):
                self._eval_stmt(ch, depth + 1)
            return

        if ntype == "import_from":
            mod_names = [n.value for n in node.get_from_names()]
            if not mod_names and "__version__" in self.env:
                # Handle: from . import __version__ as app_version
                for path_parts in node.get_paths():
                    if not path_parts:
                        continue
                    leaf = path_parts[-1]
                    if leaf.value == "__version__":
                        parent = leaf.parent
                        alias = (
                            parent.children[-1].value
                            if parent is not None
                            and parent.type == "import_as_name"
                            and len(parent.children) >= 3
                            else "__version__"
                        )
                        self.env[alias] = self.env["__version__"]
            return

        if ntype == "expr_stmt":
            self._eval_expr_stmt(node, depth + 1)
            return

        if ntype == "atom_expr":
            self._eval_mutating_call(node, depth + 1)
            return

        if ntype in ("if_stmt", "for_stmt", "while_stmt", "try_stmt", "funcdef", "classdef"):
            # Flag tracked hook names only when actually modified/assigned inside control flow
            for hook_name in sorted(self._find_assigned_hooks(node)):
                self._record_opaque(hook_name, node)
            return

    def _eval_expr_stmt(self, node: Any, depth: int) -> None:
        children = getattr(node, "children", [])
        if len(children) < 3:
            return
        lhs = children[0]
        op = getattr(children[1], "value", None)
        rhs = children[2]

        if op == "=" and lhs.type == "name":
            target_name = lhs.value
            try:
                self.env[target_name] = self._eval_expr(rhs, depth + 1)
            except (_OpaqueExpr, _BudgetExceeded):
                self._record_opaque(target_name, rhs)
            return

        if op == "+=" and lhs.type == "name":
            target_name = lhs.value
            try:
                add_val = self._eval_expr(rhs, depth + 1)
                cur = self.env.get(target_name)
                if isinstance(cur, list) and isinstance(add_val, list):
                    cur.extend(add_val)
                elif isinstance(cur, str) and isinstance(add_val, str):
                    self.env[target_name] = cur + add_val
                else:
                    raise _OpaqueExpr()
            except (_OpaqueExpr, _BudgetExceeded):
                self._record_opaque(target_name, node)
            return

        if op == "=" and lhs.type == "atom_expr":
            # Subscript assignment: doc_events["Sales Invoice"] = {...}
            lhs_ch = getattr(lhs, "children", [])
            if lhs_ch and lhs_ch[0].type == "name":
                root_name = lhs_ch[0].value
                try:
                    container = self.env.get(root_name)
                    if not isinstance(container, dict):
                        raise _OpaqueExpr()
                    keys: list[Any] = []
                    for tr in lhs_ch[1:]:
                        if tr.type == "trailer" and len(tr.children) >= 3 and tr.children[0].value == "[":
                            keys.append(self._eval_expr(tr.children[1], depth + 1))
                        else:
                            raise _OpaqueExpr()
                    val = self._eval_expr(rhs, depth + 1)
                    target = container
                    for k in keys[:-1]:
                        if not isinstance(target.get(k), dict):
                            target[k] = {}
                        target = target[k]
                    target[keys[-1]] = val
                except (_OpaqueExpr, _BudgetExceeded, TypeError):
                    self._record_opaque(root_name, node)

    def _eval_mutating_call(self, node: Any, depth: int) -> None:
        children = getattr(node, "children", [])
        if len(children) != 3 or children[0].type != "name":
            return
        target_name = children[0].value
        attr_tr, call_tr = children[1], children[2]
        if (
            attr_tr.type != "trailer"
            or len(attr_tr.children) < 2
            or getattr(attr_tr.children[0], "value", None) != "."
            or call_tr.type != "trailer"
            or getattr(call_tr.children[0], "value", None) != "("
        ):
            return
        method = attr_tr.children[1].value
        if method not in ("update", "append", "extend", "setdefault"):
            return
        container = self.env.get(target_name)
        args = self._extract_call_positional_args(call_tr, depth + 1)
        if args is None:
            self._record_opaque(target_name, node)
            return
        try:
            if method == "update" and isinstance(container, dict) and len(args) == 1 and isinstance(args[0], dict):
                container.update(args[0])
            elif method == "append" and isinstance(container, list) and len(args) == 1:
                container.append(args[0])
            elif method == "extend" and isinstance(container, list) and len(args) == 1 and isinstance(args[0], list):
                container.extend(args[0])
            elif method == "setdefault" and isinstance(container, dict) and len(args) == 2:
                container.setdefault(args[0], args[1])
            else:
                self._record_opaque(target_name, node)
        except Exception:  # pylint: disable=broad-except
            self._record_opaque(target_name, node)

    def _extract_call_positional_args(self, trailer: Any, depth: int) -> list[Any] | None:
        children = getattr(trailer, "children", [])
        if len(children) < 2 or getattr(children[-1], "value", None) != ")":
            return None
        if len(children) == 2:
            return []
        inner = children[1]
        items = inner.children if inner.type == "arglist" else [inner]
        out: list[Any] = []
        for item in items:
            if item.type == "operator" and item.value == ",":
                continue
            try:
                out.append(self._eval_expr(item, depth + 1))
            except (_OpaqueExpr, _BudgetExceeded):
                return None
        return out

    def _eval_expr(self, node: parso.tree.NodeOrLeaf, depth: int) -> Any:
        self._tick()
        if depth > MAX_EVAL_DEPTH:
            raise _BudgetExceeded()

        ntype = node.type
        if ntype == "string":
            try:
                return ast.literal_eval(node.value)
            except (SyntaxError, ValueError) as exc:
                raise _OpaqueExpr() from exc
        if ntype == "strings":
            try:
                return "".join(ast.literal_eval(c.value) for c in node.children if c.type == "string")
            except (SyntaxError, ValueError) as exc:
                raise _OpaqueExpr() from exc
        if ntype == "number":
            try:
                return ast.literal_eval(node.value)
            except (SyntaxError, ValueError) as exc:
                raise _OpaqueExpr() from exc
        if ntype == "keyword":
            if node.value == "True":
                return True
            if node.value == "False":
                return False
            if node.value == "None":
                return None
            raise _OpaqueExpr()
        if ntype == "name":
            if node.value in self.env:
                return self.env[node.value]
            raise _OpaqueExpr()
        if ntype == "fstring":
            return self._eval_fstring(node, depth + 1)
        if ntype == "arith_expr":
            return self._eval_add_chain(node, depth + 1)
        if ntype == "atom":
            return self._eval_atom(node, depth + 1)
        if ntype == "testlist_star_expr":
            items = [
                self._eval_expr(c, depth + 1)
                for c in node.children
                if not (c.type == "operator" and c.value == ",")
            ]
            return tuple(items)
        raise _OpaqueExpr()

    def _eval_fstring(self, node: Any, depth: int) -> str:
        parts: list[str] = []
        for ch in node.children:
            if ch.type == "fstring_start":
                continue
            if ch.type == "fstring_end":
                continue
            if ch.type == "fstring_string":
                parts.append(ch.value)
            elif ch.type == "fstring_expr":
                expr_ch = [c for c in ch.children if c.type not in ("operator",) and getattr(c, "value", "") not in ("{", "}")]
                if len(expr_ch) != 1:
                    raise _OpaqueExpr()
                val = self._eval_expr(expr_ch[0], depth + 1)
                if not isinstance(val, (str, int, float)):
                    raise _OpaqueExpr()
                parts.append(str(val))
            else:
                raise _OpaqueExpr()
        return "".join(parts)

    def _eval_add_chain(self, node: Any, depth: int) -> Any:
        children = node.children
        acc = self._eval_expr(children[0], depth + 1)
        i = 1
        while i + 1 < len(children):
            op = getattr(children[i], "value", None)
            if op != "+":
                raise _OpaqueExpr()
            rhs = self._eval_expr(children[i + 1], depth + 1)
            if isinstance(acc, str) and isinstance(rhs, str):
                acc = acc + rhs
            elif isinstance(acc, list) and isinstance(rhs, list):
                acc = acc + rhs
            else:
                raise _OpaqueExpr()
            i += 2
        return acc

    def _eval_atom(self, node: Any, depth: int) -> Any:
        ch = node.children
        if len(ch) < 2:
            raise _OpaqueExpr()
        opener = getattr(ch[0], "value", None)
        closer = getattr(ch[-1], "value", None)
        if opener == "(" and closer == ")":
            if len(ch) == 2:
                return ()
            inner = ch[1]
            if inner.type == "testlist_comp":
                return tuple(
                    self._eval_expr(c, depth + 1)
                    for c in inner.children
                    if not (c.type == "operator" and c.value == ",")
                )
            return self._eval_expr(inner, depth + 1)
        if opener == "[" and closer == "]":
            if len(ch) == 2:
                return []
            inner = ch[1]
            if inner.type == "testlist_comp":
                if any(c.type in ("sync_comp_for", "comp_for") for c in inner.children):
                    raise _OpaqueExpr()
                return [
                    self._eval_expr(c, depth + 1)
                    for c in inner.children
                    if not (c.type == "operator" and c.value == ",")
                ]
            return [self._eval_expr(inner, depth + 1)]
        if opener == "{" and closer == "}":
            if len(ch) == 2:
                return {}
            inner = ch[1]
            if inner.type != "dictorsetmaker":
                raise _OpaqueExpr()
            if any(c.type in ("sync_comp_for", "comp_for") for c in inner.children):
                raise _OpaqueExpr()
            is_dict = any(c.type == "operator" and c.value == ":" for c in inner.children)
            if not is_dict:
                return {
                    self._eval_expr(c, depth + 1)
                    for c in inner.children
                    if not (c.type == "operator" and c.value == ",")
                }
            result: dict[Any, Any] = {}
            items = inner.children
            idx = 0
            while idx < len(items):
                cur = items[idx]
                if cur.type == "operator" and cur.value == ",":
                    idx += 1
                    continue
                if idx + 2 < len(items) and items[idx + 1].type == "operator" and items[idx + 1].value == ":":
                    k = self._eval_expr(cur, depth + 1)
                    v = self._eval_expr(items[idx + 2], depth + 1)
                    result[k] = v
                    idx += 3
                else:
                    raise _OpaqueExpr()
            return result
        raise _OpaqueExpr()


def evaluate_hooks_text(
    code: str,
    app_name: str,
    file_path: str = "<memory>",
    *,
    app_version: str | None = None,
    py_version: tuple[int, int] = (3, 12),
    include_all_known: bool = False,
    include_all: bool = False,
    registry: VersionedRegistry | None = None,
) -> tuple[dict[str, Any], list[OpaqueHookValue]]:
    """Statically evaluate a single hooks.py source string with parso."""
    tree = python_source(code, py_version).tree
    evaluator = _HooksEvaluator(
        app_name=app_name,
        file_path=file_path,
        app_version=app_version,
        registry=registry,
    )
    hooks_dict = evaluator.evaluate_module(
        tree, include_all_known=include_all_known, include_all=include_all
    )
    return hooks_dict, evaluator.opaque_hooks


@dataclass(frozen=True)
class HooksCursorContext:
    """Cursor context inside a Frappe hooks.py file for error-tolerant LSP completions."""

    kind: Literal[
        "hook_name",
        "doctype",
        "doc_event",
        "scheduler_event",
        "python_target",
        "asset_path",
    ]
    hook_name: str | None
    prefix: str
    within_string: bool
    target_kind: Literal["any", "callable", "class", "whitelisted"] = "any"
    allow_wildcard: bool = False


_TOP_IDENT_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)?$")


def extract_hooks_cursor_context(
    source: str,
    line_1based: int,
    col_0based: int,
    *,
    registry: VersionedRegistry | None = None,
) -> HooksCursorContext | None:
    """Determine Frappe hooks.py completion context at *(line_1based, col_0based)*."""
    reg = registry or DEFAULT_REGISTRY
    lines = source.splitlines(keepends=True)
    if not (1 <= line_1based <= max(1, len(lines))):
        return None
    cur_line = lines[line_1based - 1] if line_1based - 1 < len(lines) else ""
    upto = "".join(lines[: line_1based - 1]) + cur_line[:col_0based]

    # Linear Python-aware structural scan up to the cursor (handles unclosed quotes/containers)
    in_quote: str | None = None
    in_comment = False
    escaped = False
    n = len(upto)
    i = 0

    # Stack entries: [kind ("dict"|"list"|"paren"), in_value (bool), current_key (str|None)]
    stack: list[list[Any]] = []
    # Current top-level statement state
    stmt_lhs: str | None = None
    stmt_has_eq = False
    stmt_bracket_keys: list[str] = []
    stmt_in_lhs_bracket = False
    last_string_val: str | None = None
    cur_string_buf: list[str] = []
    cur_ident_buf: list[str] = []

    def _flush_ident() -> None:
        nonlocal stmt_lhs
        if not cur_ident_buf:
            return
        ident = "".join(cur_ident_buf)
        cur_ident_buf.clear()
        if not stack and not stmt_has_eq and stmt_lhs is None:
            stmt_lhs = ident

    while i < n:
        ch = upto[i]
        if in_comment:
            if ch == "\n":
                in_comment = False
                if not stack:
                    stmt_lhs = None
                    stmt_has_eq = False
                    stmt_bracket_keys.clear()
                    stmt_in_lhs_bracket = False
                    last_string_val = None
            i += 1
            continue

        if in_quote is not None:
            if escaped:
                cur_string_buf.append(ch)
                escaped = False
                i += 1
                continue
            if ch == "\\":
                escaped = True
                cur_string_buf.append(ch)
                i += 1
                continue
            if len(in_quote) == 3 and upto[i : i + 3] == in_quote:
                last_string_val = "".join(cur_string_buf)
                cur_string_buf.clear()
                in_quote = None
                i += 3
                continue
            if len(in_quote) == 1 and ch == in_quote:
                last_string_val = "".join(cur_string_buf)
                cur_string_buf.clear()
                in_quote = None
                i += 1
                continue
            cur_string_buf.append(ch)
            i += 1
            continue

        if ch == "#":
            _flush_ident()
            in_comment = True
            i += 1
            continue

        if ch in ('"', "'"):
            _flush_ident()
            if upto[i : i + 3] in ('"""', "'''"):
                in_quote = upto[i : i + 3]
                cur_string_buf.clear()
                i += 3
                continue
            in_quote = ch
            cur_string_buf.clear()
            i += 1
            continue

        if ch.isalnum() or ch == "_":
            cur_ident_buf.append(ch)
            i += 1
            continue

        _flush_ident()

        if ch == "\n":
            if not stack:
                stmt_lhs = None
                stmt_has_eq = False
                stmt_bracket_keys.clear()
                stmt_in_lhs_bracket = False
                last_string_val = None
            i += 1
            continue

        if ch == ";" and not stack:
            stmt_lhs = None
            stmt_has_eq = False
            stmt_bracket_keys.clear()
            stmt_in_lhs_bracket = False
            last_string_val = None
            i += 1
            continue

        if ch == "=" and not stack and not stmt_has_eq:
            # Avoid matching ==
            if i + 1 < n and upto[i + 1] == "=":
                i += 2
                continue
            stmt_has_eq = True
            last_string_val = None
            i += 1
            continue

        if ch == "{":
            stack.append(["dict", False, None])
            last_string_val = None
            i += 1
            continue

        if ch == "[":
            if not stack and not stmt_has_eq and stmt_lhs is not None:
                stmt_in_lhs_bracket = True
                stack.append(["lhs_subscript", False, None])
            else:
                stack.append(["list", False, None])
            last_string_val = None
            i += 1
            continue

        if ch == "(":
            stack.append(["paren", False, None])
            last_string_val = None
            i += 1
            continue

        if ch in ("}", "]", ")"):
            if stack:
                popped = stack.pop()
                if popped[0] == "lhs_subscript":
                    stmt_in_lhs_bracket = False
                    if last_string_val is not None:
                        stmt_bracket_keys.append(last_string_val)
            last_string_val = None
            i += 1
            continue

        if ch == ":" and stack and stack[-1][0] == "dict":
            stack[-1][1] = True
            stack[-1][2] = last_string_val
            last_string_val = None
            i += 1
            continue

        if ch == "," and stack and stack[-1][0] == "dict":
            stack[-1][1] = False
            stack[-1][2] = None
            last_string_val = None
            i += 1
            continue

        i += 1

    if in_comment:
        return None

    within_string = in_quote is not None
    prefix = "".join(cur_string_buf) if within_string else "".join(cur_ident_buf)

    # Case 1: Top-level hook name at start of statement (outside containers & before '=')
    if not stack and not stmt_has_eq and not within_string:
        before_on_line = cur_line[:col_0based]
        m = _TOP_IDENT_RE.match(before_on_line)
        if m:
            return HooksCursorContext(
                kind="hook_name",
                hook_name=None,
                prefix=m.group(1) or "",
                within_string=False,
            )
        return None

    if not stmt_lhs:
        return None

    hook_spec = reg.hooks.get(stmt_lhs)
    if hook_spec is None:
        return None

    # Handle subscript assignment LHS: doc_events["Sal|"] = ... or doc_events["Sales Invoice"]["val|"] = ...
    if stmt_in_lhs_bracket:
        depth = len(stmt_bracket_keys)
        if hook_spec.shape == "doc_events":
            if depth == 0:
                return HooksCursorContext("doctype", stmt_lhs, prefix, within_string, allow_wildcard=True)
            if depth == 1:
                return HooksCursorContext("doc_event", stmt_lhs, prefix, within_string)
        elif hook_spec.shape in ("doctype_class_map", "doctype_callable_map", "doctype_asset_map"):
            if depth == 0:
                return HooksCursorContext("doctype", stmt_lhs, prefix, within_string)
        elif hook_spec.shape == "whitelisted_override_map" and depth == 0:
            return HooksCursorContext("python_target", stmt_lhs, prefix, within_string, target_kind="whitelisted")
        elif hook_spec.shape == "scheduler_events" and depth == 0:
            return HooksCursorContext("scheduler_event", stmt_lhs, prefix, within_string)
        return None

    if not stmt_has_eq:
        return None

    # Construct effective container stack including any subscript keys from LHS (e.g. doc_events["Sales Invoice"] = {...})
    effective_stack: list[list[Any]] = [
        ["dict", True, k] for k in stmt_bracket_keys
    ] + stack
    shape = hook_spec.shape

    if shape == "doc_events":
        if len(effective_stack) == 1 and effective_stack[0][0] == "dict" and not effective_stack[0][1]:
            return HooksCursorContext("doctype", stmt_lhs, prefix, within_string, allow_wildcard=True)
        if (
            len(effective_stack) == 2
            and effective_stack[0][0] == "dict"
            and effective_stack[0][1]
            and effective_stack[1][0] == "dict"
            and not effective_stack[1][1]
        ):
            return HooksCursorContext("doc_event", stmt_lhs, prefix, within_string)
        if (
            len(effective_stack) >= 2
            and effective_stack[0][0] == "dict"
            and effective_stack[0][1]
            and effective_stack[1][0] == "dict"
            and effective_stack[1][1]
        ):
            if len(effective_stack) == 2 or (len(effective_stack) == 3 and effective_stack[2][0] == "list"):
                return HooksCursorContext(
                    "python_target", stmt_lhs, prefix, within_string, target_kind="callable"
                )
        return None

    if shape == "doctype_class_map":
        if len(effective_stack) == 1 and effective_stack[0][0] == "dict":
            if not effective_stack[0][1]:
                return HooksCursorContext("doctype", stmt_lhs, prefix, within_string)
            return HooksCursorContext(
                "python_target", stmt_lhs, prefix, within_string, target_kind="class"
            )
        if (
            len(effective_stack) == 2
            and effective_stack[0][0] == "dict"
            and effective_stack[0][1]
            and effective_stack[1][0] == "list"
        ):
            return HooksCursorContext(
                "python_target", stmt_lhs, prefix, within_string, target_kind="class"
            )
        return None

    if shape == "whitelisted_override_map":
        if len(effective_stack) == 1 and effective_stack[0][0] == "dict":
            if not effective_stack[0][1]:
                return HooksCursorContext(
                    "python_target", stmt_lhs, prefix, within_string, target_kind="whitelisted"
                )
            return HooksCursorContext(
                "python_target", stmt_lhs, prefix, within_string, target_kind="callable"
            )
        return None

    if shape == "doctype_callable_map":
        if len(effective_stack) == 1 and effective_stack[0][0] == "dict":
            if not effective_stack[0][1]:
                return HooksCursorContext("doctype", stmt_lhs, prefix, within_string)
            return HooksCursorContext(
                "python_target", stmt_lhs, prefix, within_string, target_kind="callable"
            )
        if (
            len(effective_stack) == 2
            and effective_stack[0][0] == "dict"
            and effective_stack[0][1]
            and effective_stack[1][0] == "list"
        ):
            return HooksCursorContext(
                "python_target", stmt_lhs, prefix, within_string, target_kind="callable"
            )
        return None

    if shape == "doctype_asset_map":
        if len(effective_stack) == 1 and effective_stack[0][0] == "dict":
            if not effective_stack[0][1]:
                return HooksCursorContext("doctype", stmt_lhs, prefix, within_string)
            return HooksCursorContext("asset_path", stmt_lhs, prefix, within_string)
        if (
            len(effective_stack) == 2
            and effective_stack[0][0] == "dict"
            and effective_stack[0][1]
            and effective_stack[1][0] == "list"
        ):
            return HooksCursorContext("asset_path", stmt_lhs, prefix, within_string)
        return None

    if shape == "scheduler_events":
        if len(effective_stack) == 1 and effective_stack[0][0] == "dict":
            if not effective_stack[0][1]:
                return HooksCursorContext("scheduler_event", stmt_lhs, prefix, within_string)
            if effective_stack[0][2] != "cron":
                return HooksCursorContext(
                    "python_target", stmt_lhs, prefix, within_string, target_kind="callable"
                )
            return None
        if (
            len(effective_stack) == 2
            and effective_stack[0][0] == "dict"
            and effective_stack[0][1]
            and effective_stack[0][2] != "cron"
            and effective_stack[1][0] == "list"
        ):
            return HooksCursorContext(
                "python_target", stmt_lhs, prefix, within_string, target_kind="callable"
            )
        if (
            len(effective_stack) >= 2
            and effective_stack[0][0] == "dict"
            and effective_stack[0][1]
            and effective_stack[0][2] == "cron"
            and effective_stack[1][0] == "dict"
        ):
            if not effective_stack[1][1]:
                return HooksCursorContext("cron_expr", stmt_lhs, prefix, within_string)
            if len(effective_stack) == 2 or (len(effective_stack) == 3 and effective_stack[2][0] == "list"):
                return HooksCursorContext(
                    "python_target", stmt_lhs, prefix, within_string, target_kind="callable"
                )
        return None

    if shape == "fixtures":
        if len(effective_stack) == 1 and effective_stack[0][0] == "list" and within_string:
            return HooksCursorContext("doctype", stmt_lhs, prefix, within_string)
        if (
            len(effective_stack) == 2
            and effective_stack[0][0] == "list"
            and effective_stack[1][0] == "dict"
            and effective_stack[1][1]
            and effective_stack[1][2] in ("dt", "doctype")
        ):
            return HooksCursorContext("doctype", stmt_lhs, prefix, within_string)
        return None

    if shape == "callable":
        if not effective_stack or (len(effective_stack) == 1 and effective_stack[0][0] == "list"):
            if within_string:
                return HooksCursorContext(
                    "python_target", stmt_lhs, prefix, within_string, target_kind="callable"
                )
        return None

    if shape == "doctype_list":
        if len(effective_stack) == 1 and effective_stack[0][0] == "list" and within_string:
            return HooksCursorContext("doctype", stmt_lhs, prefix, within_string)
        return None

    return None


def _normalize_targets(val: Any) -> list[str]:
    if isinstance(val, str):
        return [val]
    if isinstance(val, (list, tuple)):
        return [str(v) for v in val if isinstance(v, str)]
    return []


def _find_hook_line(code: str, needle: str, context_key: str | None = None) -> int:
    lines = code.splitlines()
    start_idx = 0
    if context_key:
        for idx, line in enumerate(lines):
            stripped = line.lstrip()
            if stripped.startswith("#"):
                continue
            if f'"{context_key}"' in line or f"'{context_key}'" in line:
                start_idx = idx
                break
    for idx in range(start_idx, len(lines)):
        line = lines[idx]
        stripped = line.lstrip()
        if stripped.startswith("#"):
            continue
        code_part = line.split("#", 1)[0] if "#" in line else line
        if needle in line and (needle in code_part or f'"{needle}"' in line or f"'{needle}'" in line):
            return idx + 1
    if start_idx > 0:
        for idx, line in enumerate(lines, start=1):
            stripped = line.lstrip()
            if stripped.startswith("#"):
                continue
            code_part = line.split("#", 1)[0] if "#" in line else line
            if needle in line and (needle in code_part or f'"{needle}"' in line or f"'{needle}'" in line):
                return idx
    return 1


def evaluate_bench_hooks(engine: "FrappeEngine") -> MergedHooks:
    """Evaluate all installed apps' hooks.py files in sites/apps.txt precedence order."""
    snapshot = engine.get_snapshot()
    if snapshot.merged_hooks is not None:
        return snapshot.merged_hooks
    return merge_indexed_hooks(snapshot, engine.get_registry())


def merge_indexed_hooks(snapshot, reg: VersionedRegistry) -> MergedHooks:
    disc = snapshot.discovery
    merged = MergedHooks()

    for app_name in disc.app_order:
        app_info = snapshot.apps.get(app_name)
        if app_info is None:
            continue
        hooks_path = f"{app_info.path}/{app_name}/hooks.py"
        payload = snapshot.file_payloads.get(os.path.normcase(hooks_path), {})
        if "hook_values" not in payload:
            continue
        code = payload["text"]
        hooks_dict = {name: value for name, value in payload["hook_values"].items()
                      if name in reg.tracked_hook_names}
        merged.evaluated_files.append(hooks_path)
        merged.opaque_hooks.extend(OpaqueHookValue(**entry) for entry in payload["opaque_hooks"])

        # 1. doc_events (accumulated list in apps.txt order)
        doc_events = hooks_dict.get("doc_events")
        if isinstance(doc_events, dict):
            for dt_key, event_map in doc_events.items():
                if not isinstance(dt_key, str) or not isinstance(event_map, dict):
                    continue
                dt_bucket = merged.doc_events.setdefault(dt_key, {})
                for event_name, targets in event_map.items():
                    if not isinstance(event_name, str):
                        continue
                    ev_bucket = dt_bucket.setdefault(event_name, [])
                    for target in _normalize_targets(targets):
                        ev_bucket.append(
                            HookEntry(
                                app_name=app_name,
                                target=target,
                                file_path=hooks_path,
                                line=_find_hook_line(code, target, context_key=dt_key),
                            )
                        )

        # 2. override_doctype_class & override_whitelisted_methods (last-app-wins + history)
        for hook_key, dest in (
            ("override_doctype_class", merged.override_doctype_class),
            ("override_whitelisted_methods", merged.override_whitelisted_methods),
        ):
            mapping = hooks_dict.get(hook_key)
            if isinstance(mapping, dict):
                for key, target in mapping.items():
                    if not isinstance(key, str) or not isinstance(target, str):
                        continue
                    chain = dest.setdefault(key, OverrideChain(key=key))
                    chain.entries.append(
                        HookEntry(
                            app_name=app_name,
                            target=target,
                            file_path=hooks_path,
                            line=_find_hook_line(code, target, context_key=key),
                        )
                    )

        # 3. Client script mappings
        for hook_key, dest in (
            ("doctype_js", merged.doctype_js),
            ("doctype_list_js", merged.doctype_list_js),
            ("doctype_tree_js", merged.doctype_tree_js),
            ("doctype_calendar_js", merged.doctype_calendar_js),
        ):
            mapping = hooks_dict.get(hook_key)
            if isinstance(mapping, dict):
                for dt_name, targets in mapping.items():
                    if not isinstance(dt_name, str):
                        continue
                    bucket = dest.setdefault(dt_name, [])
                    for target in _normalize_targets(targets):
                        bucket.append(
                            HookEntry(
                                app_name=app_name,
                                target=target,
                                file_path=hooks_path,
                                line=_find_hook_line(code, target, context_key=dt_name),
                            )
                        )

        # 4. fixtures (strings or dicts with "dt"/"doctype")
        fixtures = hooks_dict.get("fixtures")
        if isinstance(fixtures, list):
            for item in fixtures:
                if isinstance(item, str):
                    merged.fixtures.append({"app": app_name, "dt": item, "filters": None})
                elif isinstance(item, dict):
                    dt_val = item.get("dt") or item.get("doctype")
                    if isinstance(dt_val, str):
                        merged.fixtures.append(
                            {"app": app_name, "dt": dt_val, "filters": item.get("filters")}
                        )

        # 5. scheduler_events, permission_query_conditions, has_permission
        sched = hooks_dict.get("scheduler_events")
        if isinstance(sched, dict):
            for freq, targets in sched.items():
                if not isinstance(freq, str):
                    continue
                if isinstance(targets, dict):
                    for cron_expr, cron_targets in targets.items():
                        bucket = merged.scheduler_events.setdefault(f"cron:{cron_expr}", [])
                        for target in _normalize_targets(cron_targets):
                            bucket.append(
                                HookEntry(app_name, target, hooks_path, _find_hook_line(code, target))
                            )
                else:
                    bucket = merged.scheduler_events.setdefault(freq, [])
                    for target in _normalize_targets(targets):
                        bucket.append(
                            HookEntry(app_name, target, hooks_path, _find_hook_line(code, target))
                        )

        for hook_key, dest in (
            ("permission_query_conditions", merged.permission_query_conditions),
            ("has_permission", merged.has_permission),
        ):
            mapping = hooks_dict.get(hook_key)
            if isinstance(mapping, dict):
                for dt_name, target in mapping.items():
                    if isinstance(dt_name, str) and isinstance(target, str):
                        dest.setdefault(dt_name, []).append(
                            HookEntry(
                                app_name,
                                target,
                                hooks_path,
                                _find_hook_line(code, target, context_key=dt_name),
                            )
                        )

        # 6. extend_doctype_class (Frappe v16+) & workflow mappings (read from raw hook_values so v15/v16 both work)
        raw_values = payload.get("hook_values") or {}
        for hook_key, dest in (
            ("extend_doctype_class", merged.extend_doctype_class),
            ("workflow", merged.workflow),
        ):
            mapping = raw_values.get(hook_key)
            if isinstance(mapping, dict):
                for dt_name, targets in mapping.items():
                    if not isinstance(dt_name, str):
                        continue
                    bucket = dest.setdefault(dt_name, [])
                    for target in _normalize_targets(targets):
                        bucket.append(
                            HookEntry(
                                app_name,
                                target,
                                hooks_path,
                                _find_hook_line(code, target, context_key=dt_name),
                            )
                        )

    return merged


def get_doctype_hooks(
    hooks_or_engine: "MergedHooks | FrappeEngine",
    doctype: str,
) -> dict[str, Any]:
    """Return reverse-indexed cross-app hook subscribers for *doctype* with exact locations."""
    merged = (
        hooks_or_engine
        if isinstance(hooks_or_engine, MergedHooks)
        else evaluate_bench_hooks(hooks_or_engine)
    )

    doc_events: list[dict[str, Any]] = []
    for dt_key in (doctype, "*"):
        for event_name, entries in (merged.doc_events.get(dt_key) or {}).items():
            for entry in entries:
                doc_events.append(
                    {
                        "event": event_name,
                        "app": entry.app_name,
                        "target": entry.target,
                        "file": entry.file_path,
                        "line": entry.line,
                        "wildcard": dt_key == "*",
                    }
                )

    override_chain = merged.override_doctype_class.get(doctype)
    overrides = (
        [
            {
                "app": entry.app_name,
                "target": entry.target,
                "file": entry.file_path,
                "line": entry.line,
                "is_winner": (
                    override_chain.effective_winner is not None
                    and entry == override_chain.effective_winner
                ),
            }
            for entry in override_chain.entries
        ]
        if override_chain is not None
        else []
    )

    def _entry_list(entries: list[HookEntry]) -> list[dict[str, Any]]:
        return [
            {
                "app": e.app_name,
                "target": e.target,
                "file": e.file_path,
                "line": e.line,
            }
            for e in entries
        ]

    extend_class = _entry_list(merged.extend_doctype_class.get(doctype, []))
    workflow = _entry_list(merged.workflow.get(doctype, []))
    doctype_js = _entry_list(merged.doctype_js.get(doctype, []))
    doctype_list_js = _entry_list(merged.doctype_list_js.get(doctype, []))
    doctype_tree_js = _entry_list(merged.doctype_tree_js.get(doctype, []))
    doctype_calendar_js = _entry_list(merged.doctype_calendar_js.get(doctype, []))
    perm_query = _entry_list(merged.permission_query_conditions.get(doctype, []))
    has_perm = _entry_list(merged.has_permission.get(doctype, []))

    total_count = (
        len(doc_events)
        + len(overrides)
        + len(extend_class)
        + len(workflow)
        + len(doctype_js)
        + len(doctype_list_js)
        + len(doctype_tree_js)
        + len(doctype_calendar_js)
        + len(perm_query)
        + len(has_perm)
    )

    return {
        "doctype": doctype,
        "doc_events": doc_events,
        "override_doctype_class": overrides,
        "extend_doctype_class": extend_class,
        "workflow": workflow,
        "doctype_js": doctype_js,
        "doctype_list_js": doctype_list_js,
        "doctype_tree_js": doctype_tree_js,
        "doctype_calendar_js": doctype_calendar_js,
        "permission_query_conditions": perm_query,
        "has_permission": has_perm,
        "total_count": total_count,
    }

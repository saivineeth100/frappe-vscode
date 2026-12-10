"""Read-only syntax and lexical bindings shared by Python editor features."""

from __future__ import annotations

import ast
import sys
from collections import OrderedDict
from dataclasses import dataclass, field
from functools import cached_property, lru_cache
from threading import Lock, RLock
from typing import Any
from weakref import WeakValueDictionary

import parso

from .models import PythonFileAnalysis, SyntaxErrorInfo

# Fully qualified implementations also exposed under the public registry paths.
_REEXPORTS = {
    "frappe.model.document.get_doc": "frappe.get_doc",
    "frappe.query_builder.DocType": "frappe.qb.DocType",
    "frappe.query_builder.utils.get_query": "frappe.qb.get_query",
}


@lru_cache(maxsize=12)
def get_parso_grammar(py_version: tuple[int, int] = (3, 12)):
    try:
        return parso.load_grammar(version=f"{py_version[0]}.{py_version[1]}")
    except NotImplementedError:
        return parso.load_grammar()


def _check_syntax(code: str, version: tuple[int, int], tree: Any) -> tuple[SyntaxErrorInfo, ...]:
    errors = tuple(
        SyntaxErrorInfo(*issue.start_pos, *issue.end_pos, issue.message)
        for issue in get_parso_grammar(version).iter_errors(tree)
    )
    running_version = sys.version_info[:2]
    if not errors or version > running_version:
        return errors

    # Keep Parso's recovered tree for editor features. Its grammar can reject
    # valid constructs (e.g. PEP 695 type aliases) even for a supported version.
    try:
        if version < running_version:
            tree_for_version = ast.parse(code, feature_version=version)
            compile(tree_for_version, "<python source>", "exec", dont_inherit=True)
        else:
            compile(code, "<python source>", "exec", dont_inherit=True)
    except SyntaxError as exc:
        line = max(1, exc.lineno or 1)
        col = max(0, (exc.offset or 1) - 1)
        end_line = max(line, exc.end_lineno or line)
        end_col = max(0, (exc.end_offset or 1) - 1)
        if end_line == line:
            end_col = max(col + 1, end_col)
        return (SyntaxErrorInfo(line, col, end_line, end_col, f"{type(exc).__name__}: {exc.msg}"),)
    except (OverflowError, RecursionError):
        return errors
    return ()


def import_paths(node: Any) -> dict[str, str]:
    """Use Parso's import targets, including dotted imports and relative prefixes."""
    result = {}
    for target, path in zip(node.get_defined_names(), node.get_paths()):
        if node.type == "import_name" and target is path[0]:
            result[target.value] = target.value
        else:
            prefix = "." * (getattr(node, "level", 0) or 0)
            result[target.value] = prefix + ".".join(part.value for part in path)
    return result


def dotted_head(expr: Any) -> tuple[list[str], list[Any]] | None:
    children = getattr(expr, "children", ())
    start = 1 if children and children[0] == "await" else 0
    if len(children) <= start or children[start].type != "name":
        return None
    parts = [children[start].value]
    i = start + 1
    while i < len(children):
        trailer = children[i]
        if (
            trailer.type != "trailer"
            or len(trailer.children) != 2
            or trailer.children[0] != "."
            or trailer.children[1].type != "name"
        ):
            break
        parts.append(trailer.children[1].value)
        i += 1
    return parts, children[i:]


def _local_names(node: Any):
    """Collect lexical definitions without entering nested functions or classes."""
    if node.type in ("funcdef", "classdef"):
        yield node.name.value
    elif node.type in ("import_name", "import_from", "expr_stmt", "for_stmt", "with_stmt"):
        yield from (name.value for name in node.get_defined_names())
        if node.type in ("for_stmt", "with_stmt"):
            for child in node.children:
                if child.type in ("suite", "simple_stmt"):
                    yield from _local_names(child)
    elif node.type not in ("atom_expr", "atom", "lambdef"):
        for child in getattr(node, "children", ()):
            yield from _local_names(child)


class Bindings:
    """Resolve names at the point of use, never from later assignments or sibling scopes.

    Strings are canonical import paths. CST nodes retain the original literal or
    constructor location. None means a known shadow or an ambiguous binding.
    """

    def __init__(self, tree: Any):
        self._uses: dict[Any, Any] = {}
        self._scopes: list[dict[str, Any]] = [{}]
        self._class_scopes: set[int] = set()
        self._visit(tree)
        self._scopes.clear()

    def canonical(self, head: Any, parts: list[str]) -> str:
        path = self._uses.get(head, parts[0])
        if not isinstance(path, str):
            return ""
        qualified = ".".join((path, *parts[1:]))
        return _REEXPORTS.get(qualified, qualified)

    def value(self, node: Any) -> Any:
        if getattr(node, "type", None) != "name":
            return node
        value = self._uses.get(node)
        return None if isinstance(value, str) else value

    def _rhs(self, node: Any) -> Any:
        if node.type == "name":
            return self._uses.get(node, "frappe" if node.value == "frappe" else None)
        if node.type == "atom_expr":
            parsed = dotted_head(node)
            if parsed and not parsed[1]:
                # Retain a bound document method with its original receiver.
                return self.canonical(node.children[0], parsed[0]) or node
        if node.type == "atom" and len(node.children) == 3 and node.children[0] == "(":
            if node.children[1].type != "testlist_comp":
                return self._rhs(node.children[1])
        return node

    def _invalidate(self, value: Any) -> None:
        if getattr(value, "type", None) != "atom":
            return
        for scope in self._scopes:
            for key, other in scope.items():
                if other is value:
                    self._scopes[-1][key] = None

    def _visit(self, node: Any) -> None:
        kind = node.type
        scope = self._scopes[-1]
        if kind == "name":
            for env in reversed(self._scopes):
                if env is not scope and id(env) in self._class_scopes:
                    continue
                if node.value in env:
                    self._uses[node] = env[node.value]
                    break
            return
        children = getattr(node, "children", ())
        if kind in ("import_name", "import_from"):
            scope.update(import_paths(node))
            return
        if kind in ("funcdef", "classdef", "lambdef"):
            body = children[-1]
            for part in children[:-1]:
                self._visit(part)
            if kind != "lambdef":
                scope[node.name.value] = None
            local = {}
            if kind != "classdef":
                local = dict.fromkeys(_local_names(body))
                for param in node.get_params():
                    local[param.name.value] = param
            if kind == "classdef":
                self._class_scopes.add(id(local))
            self._scopes.append(local)
            self._visit(body)
            self._class_scopes.discard(id(local))
            self._scopes.pop()
            return
        if kind in ("testlist_comp", "dictorsetmaker", "argument"):
            comp = next((c for c in children if c.type in ("sync_comp_for", "comp_for")), None)
            if comp:
                # Comprehension targets shadow the outer binding in the element expression.
                head = comp.children[-1] if comp.type == "comp_for" else comp
                targets = {name.value: None for name in head.get_defined_names()}
                self._scopes.append(targets)
                for child in children:
                    self._visit(child)
                self._scopes.pop()
                return
        if kind == "expr_stmt":
            rhs = children[-1]
            if rhs.type == "annassign":
                rhs = rhs.children[-1] if len(rhs.children) >= 4 else None
            if rhs is not None:
                self._visit(rhs)
            if children[0].type == "atom_expr":
                self._visit(children[0])
                self._invalidate(self.value(children[0].children[0]))
            simple = children[1] == "=" or children[1].type == "annassign"
            for target in node.get_defined_names():
                if target.parent.type == "trailer":
                    continue
                scope[target.value] = (
                    self._rhs(rhs) if simple and rhs is not None and target in children else None
                )
            return
        if kind in ("if_stmt", "try_stmt", "while_stmt", "for_stmt", "with_stmt"):
            # A write on only one path is no longer a proven value after the join.
            assigned = set(_local_names(node))
            before = scope.copy()
            for child in children:
                if child.type in ("suite", "simple_stmt"):
                    scope.clear()
                    scope.update(before)
                    if kind in ("for_stmt", "with_stmt"):
                        for target in node.get_defined_names():
                            scope[target.value] = node if kind == "for_stmt" else None
                self._visit(child)
            scope.update(dict.fromkeys(assigned))
            return
        if kind in ("del_stmt", "namedexpr_test"):
            for child in children:
                if child.type == "name":
                    scope[child.value] = None
            return
        for child in children:
            self._visit(child)
        if kind == "atom_expr" and children[0].type == "name":
            value = self.value(children[0])
            if getattr(value, "type", None) == "atom":
                parsed = dotted_head(node)
                if (
                    parsed
                    and len(parsed[0]) > 1
                    and parsed[1]
                    and parsed[0][1]
                    in {
                        "append",
                        "extend",
                        "insert",
                        "pop",
                        "remove",
                        "clear",
                        "update",
                        "setdefault",
                        "add",
                        "discard",
                        "popitem",
                    }
                ):
                    self._invalidate(value)


@dataclass
class PythonSource:
    """One immutable source revision. Consumers must treat cached results as read-only."""

    code: str
    version: tuple[int, int]
    lock: Any = field(default_factory=RLock)
    analysis: PythonFileAnalysis | None = None
    analysis_registry: Any = None
    _tree: Any = None
    _syntax_errors: tuple[SyntaxErrorInfo, ...] | None = None
    _bindings: Bindings | None = None

    @cached_property
    def lines(self) -> tuple[str, ...]:
        return tuple(self.code.splitlines(keepends=True))

    @property
    def tree(self):
        with self.lock:
            if self._tree is None:
                self._tree = get_parso_grammar(self.version).parse(self.code, error_recovery=True)
            return self._tree

    @property
    def syntax_errors(self) -> tuple[SyntaxErrorInfo, ...]:
        with self.lock:
            if self._syntax_errors is None:
                self._syntax_errors = _check_syntax(self.code, self.version, self.tree)
            return self._syntax_errors

    @property
    def bindings(self) -> Bindings:
        tree = self.tree
        with self.lock:
            if self._bindings is None:
                self._bindings = Bindings(tree)
            return self._bindings


# Bound background indexing by source volume as well as entry count. Live
# documents keep their own strong reference, so indexing cannot evict them.
_cache: OrderedDict[tuple[str, tuple[int, int]], PythonSource] = OrderedDict()
_live: WeakValueDictionary[tuple[str, tuple[int, int]], PythonSource] = WeakValueDictionary()
_cache_lock = Lock()
_cache_chars = 0


def python_source(code: str, version: tuple[int, int] = (3, 12)) -> PythonSource:
    global _cache_chars
    key = (code, version)
    with _cache_lock:
        obj = _cache.get(key)
        if obj is not None:
            _cache.move_to_end(key)
            return obj
        obj = _live.get(key)
        if obj is None:
            obj = PythonSource(code, version)
            _live[key] = obj
        _cache[key] = obj
        _cache_chars += len(code)
        while len(_cache) > 64 or (_cache_chars > 1_000_000 and len(_cache) > 1):
            _, old = _cache.popitem(last=False)
            _cache_chars -= len(old.code)
        return obj

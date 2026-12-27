"""Shared pure CST/AST/span helpers reused across diagnostic rule categories (C09).

Strict boundary: zero SQLite, filesystem, or transport imports. Consumes only
already-captured Parso CSTs, Tree-sitter scans, JSON documents, and SourceMaps.
"""

from __future__ import annotations

import ast
from collections.abc import Iterator
from dataclasses import dataclass
from enum import StrEnum
import re
from typing import Any

from ..models import (
    BranchRef,
    Evidence,
    EvidenceField,
    EvidenceSchema,
    FieldKind,
    FieldSpec,
    ProofOrigin,
    SubjectKind,
)
from ...spans import SourceMap, SourceMapError, SourceSpan


class ParsoNodeType(StrEnum):
    """Parso CST node types inspected by diagnostic rule helpers."""

    ATOM_EXPR = "atom_expr"
    TRAILER = "trailer"
    ARGLIST = "arglist"
    ARGUMENT = "argument"
    NAME = "name"
    STRING = "string"
    FSTRING = "fstring"
    FUNCDEF = "funcdef"
    CLASSDEF = "classdef"
    DECORATED = "decorated"
    DECORATOR = "decorator"
    FOR_STMT = "for_stmt"
    WHILE_STMT = "while_stmt"
    EXPR_STMT = "expr_stmt"
    DICTORSETMAKER = "dictorsetmaker"
    ATOM = "atom"
    PARAMETERS = "parameters"
    PARAM = "param"
    RETURN_STMT = "return_stmt"
    IF_STMT = "if_stmt"


GENERIC_CALL_SCHEMA = EvidenceSchema(
    required=(
        FieldSpec("callee", FieldKind.TEXT),
        FieldSpec("reason", FieldKind.TEXT),
    ),
    optional=(
        FieldSpec("doctype", FieldKind.TEXT),
        FieldSpec("function", FieldKind.TEXT),
        FieldSpec("replacement", FieldKind.TEXT),
        FieldSpec("resolved_callee", FieldKind.TEXT),
        FieldSpec("target", FieldKind.TEXT),
        FieldSpec("version", FieldKind.TEXT),
    ),
)

GENERIC_REASON_SCHEMA = EvidenceSchema(
    required=(FieldSpec("reason", FieldKind.TEXT),),
    optional=(
        FieldSpec("app", FieldKind.TEXT),
        FieldSpec("callee", FieldKind.TEXT),
        FieldSpec("doctype", FieldKind.TEXT),
        FieldSpec("entry", FieldKind.TEXT),
        FieldSpec("field", FieldKind.TEXT),
        FieldSpec("function", FieldKind.TEXT),
        FieldSpec("hook", FieldKind.TEXT),
        FieldSpec("key", FieldKind.TEXT),
        FieldSpec("module", FieldKind.TEXT),
        FieldSpec("replacement", FieldKind.TEXT),
        FieldSpec("role", FieldKind.TEXT),
        FieldSpec("section", FieldKind.TEXT),
        FieldSpec("target", FieldKind.TEXT),
    ),
)


def line_col_span(
    smap: SourceMap, line: int, col: int, end_line: int, end_col: int
) -> SourceSpan:
    """Convert 1-based line/col coordinates to a verified SourceSpan (clamping out-of-range parser coordinates to SourceSpan(0, 0) on error)."""
    try:
        start_cp = smap.from_python_pos(max(1, line), max(0, col))
        end_cp = smap.from_python_pos(max(1, end_line), max(0, end_col))
        if end_cp < start_cp:
            end_cp = start_cp
        return smap.span(start_cp, end_cp)
    except SourceMapError:
        return SourceSpan(0, 0)


def line_span(smap: SourceMap, line_1: int) -> SourceSpan:
    """Return a span covering the start of 1-based *line_1*."""
    try:
        start_cp = smap.from_python_pos(max(1, line_1), 0)
        end_cp = min(len(smap.text), start_cp + 1)
        if end_cp > start_cp and smap.text[start_cp:end_cp] in ("\r", "\n"):
            end_cp = start_cp
        return smap.span(start_cp, end_cp)
    except SourceMapError:
        return SourceSpan(0, 0)


def parso_node_span(smap: SourceMap, node: Any) -> SourceSpan | None:
    """Convert a Parso CST node's start_pos/end_pos to a verified SourceSpan."""
    try:
        start_cp = smap.from_python_pos(node.start_pos[0], node.start_pos[1])
        end_cp = smap.from_python_pos(node.end_pos[0], node.end_pos[1])
        if end_cp < start_cp:
            end_cp = start_cp
        return smap.span(start_cp, end_cp)
    except (AttributeError, SourceMapError):
        return None


def sorted_fields(**kwargs: Any) -> tuple[EvidenceField, ...]:
    """Build sorted ``tuple[EvidenceField, ...]`` omitting ``None`` values."""
    items = [EvidenceField(k, v) for k, v in kwargs.items() if v is not None]
    items.sort(key=lambda ef: ef.name)
    return tuple(items)


def make_evidence(
    rule_id: str,
    branch_key: str,
    kind: SubjectKind,
    span: SourceSpan,
    discriminator: str,
    fields: tuple[EvidenceField, ...],
    *,
    proof_origin: ProofOrigin = ProofOrigin.EXACT,
) -> Evidence:
    return Evidence(
        branch=BranchRef(rule_id, branch_key),
        kind=kind,
        subject_span=span,
        primary_span=span,
        suppression_span=span,
        discriminator=discriminator,
        proof_origin=proof_origin,
        fields=fields,
    )


def eval_string_literal(node: Any) -> str | None:
    """Safely decode a Parso string literal node (returns None if dynamic/non-string)."""
    if getattr(node, "type", None) != ParsoNodeType.STRING:
        return None
    try:
        val = ast.literal_eval(node.value)
        return val if isinstance(val, str) else None
    except (SyntaxError, ValueError):
        return None


@dataclass(frozen=True, slots=True)
class ParsoCallInfo:
    """Structured call site extracted from an already-parsed Parso CST."""

    callee: str
    node: Any
    pos_args: tuple[Any, ...]
    kw_args: dict[str, Any]
    span: SourceSpan
    func_name: str | None
    class_name: str | None
    in_loop: bool
    is_module_level: bool
    is_expression_stmt: bool


def _extract_call_args(trailer: Any) -> tuple[tuple[Any, ...], dict[str, Any]]:
    inner = trailer.children[1:-1]
    raw_items: list[Any] = []
    if len(inner) == 1 and getattr(inner[0], "type", None) == ParsoNodeType.ARGLIST:
        raw_items = [c for c in inner[0].children if getattr(c, "value", None) != ","]
    elif inner:
        raw_items = list(inner)

    pos: list[Any] = []
    kw: dict[str, Any] = {}
    for item in raw_items:
        if getattr(item, "type", None) == ParsoNodeType.ARGUMENT:
            children = getattr(item, "children", ())
            if len(children) >= 3 and getattr(children[1], "value", None) == "=":
                kname = getattr(children[0], "value", None)
                if isinstance(kname, str):
                    kw[kname] = children[2]
                    continue
        pos.append(item)
    return tuple(pos), kw


@dataclass(frozen=True, slots=True)
class JSCallInfo:
    """Structured JS call expression extracted from a Tree-sitter CST."""

    callee: str
    node: Any
    args: tuple[Any, ...]
    span: SourceSpan
    in_function: bool


def js_node_span(smap: SourceMap, node: Any) -> SourceSpan | None:
    """Convert a Tree-sitter JS node's UTF-8 byte offsets to a verified SourceSpan."""
    try:
        start_cp = smap.from_utf8_offset(node.start_byte)
        end_cp = smap.from_utf8_offset(node.end_byte)
        if end_cp < start_cp:
            end_cp = start_cp
        return smap.span(start_cp, end_cp)
    except (AttributeError, SourceMapError):
        return None


def js_string_literal_value(node: Any) -> str | None:
    """Decode a Tree-sitter JS string literal node (returns None if not a plain string)."""
    if getattr(node, "type", None) != "string":
        return None
    raw = node.text.decode("utf-8", errors="replace")
    if len(raw) >= 2 and raw[0] in ("'", '"') and raw[-1] == raw[0]:
        try:
            val = ast.literal_eval(raw)
            if isinstance(val, str):
                return val
        except (SyntaxError, ValueError):
            pass
        return raw[1:-1]
    return None


class JsFunctionNodeType(StrEnum):
    FUNCTION_DECLARATION = "function_declaration"
    FUNCTION_EXPRESSION = "function_expression"
    FUNCTION = "function"
    ARROW_FUNCTION = "arrow_function"
    METHOD_DEFINITION = "method_definition"


_JS_FUNCTION_NODE_TYPES = frozenset(JsFunctionNodeType)


def iter_js_calls(tree: Any, smap: SourceMap) -> Iterator[JSCallInfo]:
    """Walk a Tree-sitter JS CST yielding every call_expression with enclosing function state."""
    if tree is None or getattr(tree, "root_node", None) is None:
        return
    fn_types = _JS_FUNCTION_NODE_TYPES
    stack: list[tuple[Any, bool]] = [(tree.root_node, False)]
    while stack:
        node, in_fn = stack.pop()
        ntype = getattr(node, "type", "")
        next_in_fn = in_fn or (ntype in fn_types)
        if ntype == "call_expression":
            fn_node = node.child_by_field_name("function")
            args_node = node.child_by_field_name("arguments")
            if fn_node is not None:
                callee = fn_node.text.decode("utf-8", errors="replace").strip()
                span = js_node_span(smap, node)
                if callee and span is not None:
                    args: list[Any] = []
                    if args_node is not None:
                        for child in getattr(args_node, "named_children", ()):
                            if getattr(child, "type", "") != "comment":
                                args.append(child)
                    yield JSCallInfo(
                        callee=callee,
                        node=node,
                        args=tuple(args),
                        span=span,
                        in_function=in_fn,
                    )
        for child in reversed(getattr(node, "children", ())):
            stack.append((child, next_in_fn))


def iter_parso_calls(tree: Any, smap: SourceMap) -> Iterator[ParsoCallInfo]:
    """Walk a Parso CST yielding every call expression (including chained calls) with enclosing scope metadata."""
    stack: list[tuple[Any, str | None, str | None, bool, bool]] = [
        (tree, None, None, False, False)
    ]
    while stack:
        node, fn_name, cls_name, in_loop, parent_is_stmt = stack.pop()
        ntype = getattr(node, "type", None)

        if ntype == ParsoNodeType.FUNCDEF:
            name_node = getattr(node, "name", None)
            fn_name = getattr(name_node, "value", fn_name)
        elif ntype == ParsoNodeType.CLASSDEF:
            name_node = getattr(node, "name", None)
            cls_name = getattr(name_node, "value", cls_name)
        elif ntype in (ParsoNodeType.FOR_STMT, ParsoNodeType.WHILE_STMT):
            in_loop = True

        if ntype == ParsoNodeType.ATOM_EXPR:
            children = getattr(node, "children", ())
            if len(children) >= 2:
                parts: list[str] = []
                first = children[0]
                if getattr(first, "type", None) == ParsoNodeType.NAME:
                    parts.append(first.value)
                else:
                    parts.append("<expr>")
                idx = 1
                while idx < len(children):
                    ch = children[idx]
                    if getattr(ch, "type", None) != ParsoNodeType.TRAILER:
                        break
                    t_ch = getattr(ch, "children", ())
                    if len(t_ch) == 2 and getattr(t_ch[0], "value", None) == ".":
                        parts.append(getattr(t_ch[1], "value", ""))
                        idx += 1
                    elif t_ch and getattr(t_ch[0], "value", None) == "(":
                        callee = ".".join(p for p in parts if p)
                        try:
                            start_cp = smap.from_python_pos(node.start_pos[0], node.start_pos[1])
                            end_cp = smap.from_python_pos(ch.end_pos[0], ch.end_pos[1])
                            span = smap.span(start_cp, max(start_cp, end_cp))
                        except (AttributeError, SourceMapError):
                            span = parso_node_span(smap, node)
                        if callee and callee != "<expr>" and span is not None:
                            pos, kw = _extract_call_args(ch)
                            yield ParsoCallInfo(
                                callee=callee,
                                node=node,
                                pos_args=pos,
                                kw_args=kw,
                                span=span,
                                func_name=fn_name,
                                class_name=cls_name,
                                in_loop=in_loop,
                                is_module_level=(fn_name is None and cls_name is None),
                                is_expression_stmt=parent_is_stmt and idx == len(children) - 1,
                            )
                        if parts:
                            parts[-1] = f"{parts[-1]}()"
                        idx += 1
                    elif t_ch and getattr(t_ch[0], "value", None) == "[":
                        if parts:
                            parts[-1] = f"{parts[-1]}[]"
                        idx += 1
                    else:
                        break

        children = getattr(node, "children", ())
        is_simple_stmt = ntype == "simple_stmt"
        for child in reversed(children):
            stack.append((child, fn_name, cls_name, in_loop, is_simple_stmt))


def iter_parso_functions(tree: Any) -> Iterator[tuple[Any, tuple[Any, ...], str | None]]:
    """Yield ``(funcdef_node, decorators, enclosing_class_name)`` across a Parso CST."""
    stack: list[tuple[Any, str | None]] = [(tree, None)]
    while stack:
        node, cls_name = stack.pop()
        ntype = getattr(node, "type", None)
        if ntype == ParsoNodeType.DECORATED:
            children = getattr(node, "children", ())
            decs = tuple(c for c in children[:-1] if getattr(c, "type", None) == ParsoNodeType.DECORATOR)
            target = children[-1] if children else None
            if getattr(target, "type", None) == ParsoNodeType.FUNCDEF:
                yield target, decs, cls_name
                # Also recurse into nested defs inside the function
                for ch in reversed(getattr(target, "children", ())):
                    stack.append((ch, cls_name))
                continue
            if getattr(target, "type", None) == ParsoNodeType.CLASSDEF:
                c_name = getattr(getattr(target, "name", None), "value", cls_name)
                for ch in reversed(getattr(target, "children", ())):
                    stack.append((ch, c_name))
                continue
        elif ntype == ParsoNodeType.FUNCDEF:
            yield node, (), cls_name
        elif ntype == ParsoNodeType.CLASSDEF:
            cls_name = getattr(getattr(node, "name", None), "value", cls_name)

        for ch in reversed(getattr(node, "children", ())):
            stack.append((ch, cls_name))


_WHITELIST_DECORATOR_RE = re.compile(r"^\s*@\s*(?:[A-Za-z_]\w*\.)*whitelist\b")


def parse_whitelist_decorator(decorators: tuple[Any, ...]) -> tuple[bool, bool, tuple[str, ...] | None]:
    """Return ``(is_whitelisted, allow_guest, http_methods_or_None)`` for a function's decorators.

    Matches only ``@whitelist`` / ``@<pkg>.whitelist`` so test-only helpers like
    ``@whitelist_for_tests`` are not misclassified as production whitelisted endpoints.
    """
    for dec in decorators:
        code = dec.get_code()
        if not _WHITELIST_DECORATOR_RE.match(code):
            continue
        allow_guest = "allow_guest=True" in code.replace(" ", "")
        methods: tuple[str, ...] | None = None
        if "methods=" in code.replace(" ", ""):
            # Extract literal string methods if present
            found: list[str] = []
            for m in ("GET", "POST", "PUT", "DELETE", "PATCH"):
                if f'"{m}"' in code or f"'{m}'" in code:
                    found.append(m)
            if found:
                methods = tuple(found)
        return True, allow_guest, methods
    return False, False, None

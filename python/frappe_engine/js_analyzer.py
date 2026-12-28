"""Tree-sitter AST-backed JavaScript client script analyzer for Frappe.

Replaces legacy manual/regex tokenization with a single shared Tree-sitter
JavaScript parse per captured source revision, mapping byte offsets losslessly
through :class:`~frappe_engine.spans.SourceMap`. When native
``tree-sitter`` wheels are unavailable for the active Python ABI, returns a
typed ``unavailable`` scan without falling back to regex heuristics.
"""

from __future__ import annotations

import ast
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from enum import StrEnum
from functools import lru_cache
import re
from typing import Any

from lsp_common.native_bundle import DEFAULT_PARSE_TIMEOUT_MS, load_js_parser

from .spans import SourceMap, SourceMapError, SourceSpan
from .models import (
    FrappeCallSite,
    JSFileAnalysis,
    JSFormRegistration,
    SyntaxErrorInfo,
)
from .registry import ArgRole, DEFAULT_REGISTRY, JSMethodSpec, VersionedRegistry, get_registry


class JSScanStatus(StrEnum):
    """Parse coverage status of a :class:`JSScan`."""

    COMPLETE = "complete"
    PARTIAL = "partial"
    UNAVAILABLE = "unavailable"


class JSTokenKind(StrEnum):
    """Normalized leaf token kinds extracted from Tree-sitter JS CST."""

    IDENT = "ident"
    STRING = "string"
    PUNCT = "punct"
    NUMBER = "number"


class JSReferenceRole(StrEnum):
    """Semantic role of a Frappe reference inside a JS client script."""

    DOCTYPE = "doctype"
    FIELD = "field"
    HANDLER = "handler"
    METHOD = "method"
    RPC = "rpc"


class JSCursorKind(StrEnum):
    """Completion cursor context kinds inside a Frappe JS client script."""

    FORM_DOCTYPE = "form_doctype"
    HANDLER_KEY = "handler_key"
    FRM_FIELD = "frm_field"
    FRM_TABLE_FIELD = "frm_table_field"
    CHILD_FIELD = "child_field"
    DOCFIELD_PROPERTY = "docfield_property"
    FRM_DOC_ATTR = "frm_doc_attr"
    CALL_METHOD = "call_method"
    DB_DOCTYPE = "db_doctype"
    DB_SINGLE_DOCTYPE = "db_single_doctype"
    DB_FIELD = "db_field"
    FILTER_DOCTYPE = "filter_doctype"
    FILTER_OPERATOR = "filter_operator"


class TSIdentNodeType(StrEnum):
    """Tree-sitter JavaScript CST node types that represent identifier leaves."""

    IDENTIFIER = "identifier"
    PROPERTY_IDENTIFIER = "property_identifier"
    SHORTHAND_PROPERTY_IDENTIFIER = "shorthand_property_identifier"
    SHORTHAND_PROPERTY_IDENTIFIER_PATTERN = "shorthand_property_identifier_pattern"
    PRIVATE_PROPERTY_IDENTIFIER = "private_property_identifier"
    STATEMENT_IDENTIFIER = "statement_identifier"
    THIS = "this"
    SUPER = "super"


class JSKeyword(StrEnum):
    """JavaScript keywords tracked during scope and form-handler analysis."""

    IMPORT = "import"
    FROM = "from"
    AS = "as"
    CONST = "const"
    LET = "let"
    VAR = "var"
    FUNCTION = "function"
    ASYNC = "async"
    CLASS = "class"
    IF = "if"
    FOR = "for"
    WHILE = "while"
    SWITCH = "switch"
    RETURN = "return"
    NEW = "new"
    AWAIT = "await"
    EXPORT = "export"
    DEFAULT = "default"


class JSPunct(StrEnum):
    """JavaScript structural punctuation tracked for delimiter/call analysis."""

    LPAREN = "("
    RPAREN = ")"
    LBRACKET = "["
    RBRACKET = "]"
    LBRACE = "{"
    RBRACE = "}"
    COMMA = ","
    DOT = "."
    COLON = ":"
    SEMICOLON = ";"
    EQUALS = "="
    GT = ">"
    STAR = "*"


_IDENT_NODE_TYPES: frozenset[str] = frozenset(TSIdentNodeType)
_KEYWORD_TOKENS: frozenset[str] = frozenset(JSKeyword)
_PUNCT_TOKENS: frozenset[str] = frozenset(JSPunct)


@dataclass(frozen=True)
class JSCursorContext:
    """Cursor context inside a Frappe JS client script."""

    kind: JSCursorKind | str
    doctype: str | None
    prefix: str
    within_string: bool
    is_child_row: bool = False
    table_field: str | None = None
    filter_first: str | None = None


@dataclass(frozen=True, slots=True)
class JSCommentFact:
    """Single JavaScript line or block comment with exact root code-point span."""

    span: SourceSpan
    text: str
    is_block: bool


@dataclass(frozen=True, slots=True)
class JSTranslationFact:
    """Single JavaScript ``__(...)`` translation call with exact root spans."""

    span: SourceSpan
    callee: str
    arg_count: int
    first_arg_span: SourceSpan | None = None
    first_arg_value: str | None = None


@dataclass(frozen=True)
class _Tok:
    kind: JSTokenKind
    value: str
    line: int
    col: int
    end_line: int
    end_col: int


def _decode_js_string_literal(raw: str) -> str:
    """Decode a quoted JavaScript string literal without executing code."""
    if len(raw) >= 2 and raw[0] in ("'", '"') and raw[-1] == raw[0]:
        try:
            val = ast.literal_eval(raw)
            if isinstance(val, str):
                return val
        except (SyntaxError, ValueError):
            pass
        return raw[1:-1]
    return raw


def _node_span_and_coords(
    smap: SourceMap, start_byte: int, end_byte: int
) -> tuple[SourceSpan, int, int, int, int] | None:
    """Map Tree-sitter UTF-8 byte offsets to exact code-point span and 1-based positions."""
    try:
        start_cp = smap.from_utf8_offset(start_byte)
        end_cp = smap.from_utf8_offset(end_byte)
        span = smap.span(start_cp, end_cp)
        s_line0, s_col = smap.to_position(start_cp, "utf-32")
        e_line0, e_col = smap.to_position(end_cp, "utf-32")
        return span, s_line0 + 1, s_col, e_line0 + 1, e_col
    except SourceMapError:
        return None


def _extract_tree_sitter_facts(
    code: str,
    smap: SourceMap,
    tree: Any,
) -> tuple[
    list[_Tok],
    list[SyntaxErrorInfo],
    dict[int, int],
    list[JSCommentFact],
    list[JSTranslationFact],
]:
    """Walk the Tree-sitter CST once to build tokens, delimiter pairs, errors, comments, and __() calls."""
    tokens: list[_Tok] = []
    errors: list[SyntaxErrorInfo] = []
    pairs: dict[int, int] = {}
    comments: list[JSCommentFact] = []
    translations: list[JSTranslationFact] = []

    raw_bytes = code.encode("utf-8")
    delim_stack: list[tuple[str, int]] = []
    matching = {"(": ")", "[": "]", "{": "}"}
    closing = {")": "(", "]": "[", "}": "{"}

    def _emit_punct(val: str, s_line: int, s_col: int, e_line: int, e_col: int) -> None:
        idx = len(tokens)
        tokens.append(_Tok(JSTokenKind.PUNCT, val, s_line, s_col, e_line, e_col))
        if val in matching:
            delim_stack.append((val, idx))
        elif val in closing:
            expected = closing[val]
            for pos in range(len(delim_stack) - 1, -1, -1):
                if delim_stack[pos][0] == expected:
                    open_idx = delim_stack[pos][1]
                    pairs[open_idx] = idx
                    pairs[idx] = open_idx
                    del delim_stack[pos:]
                    break

    def _record_translation(call_node: Any) -> None:
        func_node = call_node.child_by_field_name("function")
        if func_node is None or func_node.type != TSIdentNodeType.IDENTIFIER:
            return
        callee = raw_bytes[func_node.start_byte : func_node.end_byte].decode("utf-8", errors="strict")
        if callee != "__":
            return
        mapped = _node_span_and_coords(smap, call_node.start_byte, call_node.end_byte)
        if mapped is None:
            return
        call_span = mapped[0]
        args_node = call_node.child_by_field_name("arguments")
        arg_nodes = [
            c
            for c in (args_node.children if args_node is not None else ())
            if c.is_named and c.type != "comment"
        ]
        first_span: SourceSpan | None = None
        first_val: str | None = None
        if arg_nodes:
            first_arg = arg_nodes[0]
            arg_mapped = _node_span_and_coords(smap, first_arg.start_byte, first_arg.end_byte)
            if arg_mapped is not None:
                first_span = arg_mapped[0]
                if first_arg.type == "string":
                    first_val = _decode_js_string_literal(smap.slice(first_span))
        translations.append(
            JSTranslationFact(
                span=call_span,
                callee=callee,
                arg_count=len(arg_nodes),
                first_arg_span=first_span,
                first_arg_value=first_val,
            )
        )

    def _visit(node: Any) -> None:
        ntype = node.type

        if ntype == "comment":
            mapped = _node_span_and_coords(smap, node.start_byte, node.end_byte)
            if mapped is not None:
                c_span = mapped[0]
                c_text = smap.slice(c_span)
                comments.append(JSCommentFact(span=c_span, text=c_text, is_block=c_text.startswith("/*")))
            return

        if getattr(node, "is_missing", False):
            mapped = _node_span_and_coords(smap, node.start_byte, node.end_byte)
            if mapped is not None:
                _, sl, sc, el, ec = mapped
                errors.append(SyntaxErrorInfo(sl, sc, el, ec, f"Missing syntax token: {ntype}"))
            return

        if ntype == "ERROR":
            mapped = _node_span_and_coords(smap, node.start_byte, node.end_byte)
            if mapped is not None:
                _, sl, sc, el, ec = mapped
                errors.append(SyntaxErrorInfo(sl, sc, el, ec, "JavaScript syntax error"))

        if ntype == "call_expression":
            _record_translation(node)

        if ntype == "string":
            mapped = _node_span_and_coords(smap, node.start_byte, node.end_byte)
            if mapped is not None:
                span, sl, sc, el, ec = mapped
                tokens.append(_Tok(JSTokenKind.STRING, _decode_js_string_literal(smap.slice(span)), sl, sc, el, ec))
            return

        if ntype == "template_string":
            for child in node.children:
                if child.type == "template_substitution":
                    for sub in child.children:
                        if sub.type not in ("${", "}"):
                            _visit(sub)
                elif child.type == "string_fragment":
                    mapped = _node_span_and_coords(smap, child.start_byte, child.end_byte)
                    if mapped is not None:
                        span, sl, sc, el, ec = mapped
                        tokens.append(_Tok(JSTokenKind.STRING, smap.slice(span), sl, sc, el, ec))
            return

        if not node.children:
            mapped = _node_span_and_coords(smap, node.start_byte, node.end_byte)
            if mapped is None:
                return
            span, sl, sc, el, ec = mapped
            text = smap.slice(span)
            if ntype in _IDENT_NODE_TYPES or text in _KEYWORD_TOKENS:
                tokens.append(_Tok(JSTokenKind.IDENT, text, sl, sc, el, ec))
            elif ntype == "number":
                tokens.append(_Tok(JSTokenKind.NUMBER, text, sl, sc, el, ec))
            elif text in ('"', "'"):
                # Unterminated string literal during typing inside an ERROR node.
                tokens.append(_Tok(JSTokenKind.STRING, "", sl, sc, el, ec))
            elif text == "=>":
                _emit_punct(JSPunct.EQUALS, sl, sc, sl, sc + 1)
                _emit_punct(JSPunct.GT, sl, sc + 1, el, ec)
            elif text in _PUNCT_TOKENS:
                _emit_punct(text, sl, sc, el, ec)
            return

        for child in node.children:
            _visit(child)

    _visit(tree.root_node)
    return tokens, errors, pairs, comments, translations


@dataclass(frozen=True)
class JSReference:
    token: _Tok
    role: JSReferenceRole | str
    doctype: str | None = None
    table: str | None = None


class JSScan:
    """Shared Tree-sitter AST scan for diagnostics, completion, hover, and semantic tokens."""

    def __init__(
        self,
        code: str,
        file_path: str,
        registry: VersionedRegistry | None = None,
    ):
        self.registry = registry or DEFAULT_REGISTRY
        self.analysis = JSFileAnalysis(file_path=file_path, syntax_errors=[])
        self.tokens: list[_Tok] = []
        self.pairs: dict[int, int] = {}
        self.references: list[JSReference] = []
        self.form_receivers: dict[tuple[int, int], str] = {}
        self.callees: dict[int, tuple[str, str | None]] = {}
        self.field_members: dict[int, str] = {}
        self.call_contexts: list[tuple[int, int, str, str | None]] = []
        self.comments: tuple[JSCommentFact, ...] = ()
        self.translations: tuple[JSTranslationFact, ...] = ()
        self.source_map: SourceMap | None = None
        self.tree: Any | None = None
        self.status: JSScanStatus = JSScanStatus.COMPLETE
        self.unavailable_reason: str | None = None

        bundle = load_js_parser()
        if not bundle.available:
            self.status = JSScanStatus.UNAVAILABLE
            self.unavailable_reason = bundle.reason or "native_tree_sitter_unavailable"
            return

        try:
            smap = SourceMap(code)
        except SourceMapError as exc:
            self.status = JSScanStatus.UNAVAILABLE
            self.unavailable_reason = f"invalid_source_text: {exc}"
            return
        self.source_map = smap

        tree = bundle.parse_bytes(code.encode("utf-8"), timeout_ms=DEFAULT_PARSE_TIMEOUT_MS)
        if tree is None:
            self.status = JSScanStatus.UNAVAILABLE
            self.unavailable_reason = "parse_timeout"
            return
        self.tree = tree

        tokens, errors, pairs, comments, translations = _extract_tree_sitter_facts(code, smap, tree)
        self.tokens = tokens
        self.pairs = pairs
        self.comments = tuple(comments)
        self.translations = tuple(translations)
        self.analysis = JSFileAnalysis(file_path=file_path, syntax_errors=errors)
        if errors:
            self.status = JSScanStatus.PARTIAL
        self._scan()

    def punct(self, i: int, value: str) -> bool:
        return 0 <= i < len(self.tokens) and self.tokens[i].kind == "punct" and self.tokens[i].value == value

    def items(self, start: int) -> Iterator[int]:
        """Top-level argument/property starts. Skip entire nested expressions."""
        end = self.pairs.get(start, len(self.tokens))
        i = start + 1
        first = True
        while i < end:
            if self.punct(i, ","):
                first = True
            else:
                if first:
                    yield i
                    first = False
                if self.tokens[i].kind == "punct" and self.tokens[i].value in ("(", "[", "{"):
                    i = self.pairs.get(i, end)
            i += 1

    def _chain(self, i: int) -> tuple[list[str], int]:
        parts = [self.tokens[i].value]
        while i + 2 < len(self.tokens) and self.punct(i + 1, ".") and self.tokens[i + 2].kind == "ident":
            parts.append(self.tokens[i + 2].value)
            i += 2
        return parts, i + 1

    def _bind_import(self, i: int, scope: dict[str, str | int | None]) -> None:
        # Only an exact module import can establish a new Frappe root.
        j = i + 1
        if self.punct(j, "{") and j in self.pairs:
            end = self.pairs[j]
            module = self.tokens[end + 2] if end + 2 < len(self.tokens) else None
            for k in self.items(j):
                target = k + 2 if k + 2 < end and self.tokens[k + 1].value == "as" else k
                scope[self.tokens[target].value] = (
                    "frappe." + self.tokens[k].value
                    if module and module.kind == "string" and module.value == "frappe"
                    else None
                )
        else:
            if self.punct(j, "*"):
                j += 2
            if j < len(self.tokens) and self.tokens[j].kind == "ident":
                scope[self.tokens[j].value] = (
                    "frappe"
                    if j + 2 < len(self.tokens)
                    and self.tokens[j + 1].value == "from"
                    and self.tokens[j + 2].value == "frappe"
                    else None
                )

    def _scan(self) -> None:
        envs: list[dict[str, str | int | None]] = [{}]
        forms: list[str | None] = [None]
        values: dict[int, int] = {}
        form_blocks: dict[int, str] = {}
        parameters: dict[int, dict[str, str | None]] = {}
        arrow_depths: list[int] = []
        depth = 0

        def lookup(name):
            for scope in reversed(envs):
                if name in scope:
                    return scope[name]
            return name if name == "frappe" else None

        def path(parts, root):
            return ".".join([root, *parts[1:]]) if isinstance(root, str) else None

        def value(i):
            if i >= len(self.tokens):
                return None
            token = self.tokens[i]
            if token.kind == "string" or self.punct(i, "[") or self.punct(i, "{"):
                end = self.pairs.get(i, i) + 1
                result = i
            elif token.kind == "ident":
                parts, end = self._chain(i)
                root = lookup(parts[0])
                result = root if len(parts) == 1 else path(parts, root)
            else:
                return None
            if end < len(self.tokens) and self.tokens[end].line == self.tokens[end - 1].end_line:
                if not any(self.punct(end, sep) for sep in (";", ",", ")", "]", "}")):
                    return None
            return result

        def resolve(index: int | None) -> int | None:
            if index is None:
                return None
            # A prefix of a computed expression is not a literal value.
            if self.tokens[index].kind in ("ident", "string") and index + 1 < len(self.tokens):
                following = self.tokens[index + 1]
                if following.line == self.tokens[index].end_line and not any(
                    self.punct(index + 1, p) for p in (",", ")", "]", "}")
                ):
                    return None
            if index in values:
                return values[index]
            if self.tokens[index].kind == "ident":
                ref = lookup(self.tokens[index].value)
                if isinstance(ref, int):
                    return ref
            return index

        for i, tok in enumerate(self.tokens):
            if tok.kind == "punct":
                if tok.value in (",", ";", ")", "]", "}"):
                    while arrow_depths and arrow_depths[-1] == depth:
                        arrow_depths.pop()
                        envs.pop()
                if tok.value in ("(", "[", "{"):
                    depth += 1
                elif tok.value in (")", "]", "}"):
                    depth = max(0, depth - 1)
                if tok.value == ">" and self.punct(i - 1, "=") and i >= 2:
                    # Arrow functions can have a block or a single expression body.
                    opening = self.pairs.get(i - 2) if self.punct(i - 2, ")") else None
                    args = self.items(opening) if opening is not None else (i - 2,)
                    params = parameters.setdefault(i + 1, {})
                    for k in args:
                        params.setdefault(self.tokens[k].value, None)
                    if not self.punct(i + 1, "{"):
                        envs.append(params)
                        arrow_depths.append(depth)
                if tok.value == "(" and i and self.tokens[i - 1].value == "function":
                    block = self.pairs.get(i, len(self.tokens)) + 1
                    if self.punct(block, "{"):
                        params = parameters.setdefault(block, {})
                        for k in self.items(i):
                            params.setdefault(self.tokens[k].value, None)
            if tok.kind == "ident" and tok.value == "import" and not self.punct(i + 1, "("):
                self._bind_import(i, envs[-1])
                continue
            if self.punct(i, "{"):
                end = self.pairs.get(i)
                if (
                    end is not None
                    and i
                    and self.tokens[i - 1].value in ("var", "let", "const")
                    and self.punct(end + 1, "=")
                ):
                    owner = value(end + 2)
                    for k in self.items(i):
                        target = k + 2 if self.punct(k + 1, ":") else k
                        if target < end and self.tokens[target].kind == "ident":
                            envs[-1][self.tokens[target].value] = (
                                owner + "." + self.tokens[k].value if isinstance(owner, str) else None
                            )
                envs.append(parameters.get(i, {}))
                forms.append(form_blocks.get(i, forms[-1]))
                continue
            if self.punct(i, "}") and len(forms) > 1:
                envs.pop()
                forms.pop()
                continue
            if tok.kind != "ident" or self.punct(i - 1, "."):
                continue
            if i and self.tokens[i - 1].value in ("let", "var", "const", "function", "class"):
                envs[-1][tok.value] = None
            if tok.value == "cur_frm" and not any(tok.value in env for env in envs):
                self.analysis.cur_frm_usages.append((tok.line, tok.col))
            if self.punct(i + 1, "=") and not (self.punct(i + 2, "=") or self.punct(i + 2, ">")):
                dest = envs[-1]
                if i and self.tokens[i - 1].value not in ("var", "let", "const"):
                    dest = next((e for e in reversed(envs) if tok.value in e), dest)
                dest[tok.value] = value(i + 2) if dest is envs[-1] else None
                continue
            bound = lookup(tok.value)
            # Keep the value seen in an earlier object/array literal. A later
            # reassignment must not retroactively change that literal.
            values[i] = bound if isinstance(bound, int) else i
            parts, after = self._chain(i)
            name = path(parts, bound)
            if forms[-1] and isinstance(bound, str) and bound in ("frm", "frm.doc", "frm.fields_dict"):
                self.form_receivers[(tok.line, tok.col)] = forms[-1]
                if name and name.startswith(("frm.doc.", "frm.fields_dict.")):
                    k = i + (4 if bound == "frm" else 2)
                    self.references.append(JSReference(self.tokens[k], "field", forms[-1]))
                    self.field_members[k] = forms[-1]
            if isinstance(bound, int) and (self.punct(bound, "[") or self.punct(bound, "{")):
                if (len(parts) > 1 and (self.punct(after, "=") or self.punct(after, "("))) or self.punct(
                    after, "["
                ):
                    for scope in envs:
                        for alias, obj in scope.items():
                            if obj == bound:
                                scope[alias] = None
            if not self.punct(after, "("):
                continue
            end = self.pairs.get(after, len(self.tokens))
            if self.punct(end + 1, "{") and tok.value not in ("if", "for", "while", "switch"):
                params = parameters.setdefault(end + 1, {})
                for arg in self.items(after):
                    params.setdefault(self.tokens[arg].value, None)
                continue
            reg = self.registry
            spec = reg.js_methods.get(name) if name else None
            if spec is None:
                if name == "frappe.require":
                    self._record_require_call(after, resolve)
                    continue
                if name == "frappe.set_route":
                    self._record_set_route_call(after, resolve, forms[-1])
                    continue
                if name and name in reg.removed_js_methods:
                    self.callees[after - 1] = (name, forms[-1])
                    last = self.tokens[min(end, len(self.tokens) - 1)]
                    self.analysis.calls.append(
                        FrappeCallSite(
                            callee=name,
                            file_path=self.analysis.file_path,
                            line=tok.line,
                            col=tok.col,
                            end_line=last.end_line,
                            end_col=last.end_col,
                            is_incomplete=end == len(self.tokens),
                        )
                    )
                continue
            if not spec.track_call_sites:
                continue
            if spec.doctype_from_enclosing_form and not forms[-1]:
                continue
            registration = self._record_call(tok, after, spec, forms[-1], resolve)
            if registration:
                body, dt = registration
                form_blocks[body] = dt
                self._form_handlers(body, dt, parameters)

    def _form_handlers(self, body: int, dt: str, parameters: dict[int, dict[str, str | None]]) -> None:
        """Bind the first argument of each form handler to its form, including aliases."""
        for k in self.items(body):
            if self.tokens[k].value == "async" and k + 1 < len(self.tokens) and not self.punct(k + 1, "("):
                k += 1
            if not (self.punct(k + 1, "(") or self.punct(k + 1, ":")):
                continue
            self.references.append(JSReference(self.tokens[k], "handler", dt))
            opening = k + 1 if self.punct(k + 1, "(") else k + 2
            while opening < len(self.tokens) and self.tokens[opening].value in ("async", "function"):
                opening += 1
            if (
                opening < len(self.tokens)
                and self.tokens[opening].kind == "ident"
                and self.punct(opening + 1, "=")
                and self.punct(opening + 2, ">")
            ):
                parameters[opening + 3] = {self.tokens[opening].value: "frm"}
            if self.punct(opening, "(") and opening in self.pairs:
                block = self.pairs[opening] + 1
                if self.punct(block, "=") and self.punct(block + 1, ">"):
                    block += 2
                params = list(self.items(opening))
                if params and (self.punct(block, "{") or self.punct(block - 1, ">")):
                    parameters[block] = {self.tokens[params[0]].value: "frm"}

    def _record_set_route_call(
        self,
        after: int,
        resolve: Callable[[int | None], int | None],
        form: str | None,
    ) -> None:
        """Capture literal route segments passed to ``frappe.set_route(...)``."""
        args = list(self.items(after))
        if not args:
            return
        route_parts: list[str] = []
        route_tok: _Tok | None = None
        first = resolve(args[0])
        if first is not None and self.punct(first, "["):
            for item_idx in self.items(first):
                res = resolve(item_idx)
                if res is not None and res < len(self.tokens) and self.tokens[res].kind == "string":
                    if self.tokens[res].value:
                        route_parts.append(self.tokens[res].value)
                        route_tok = route_tok or self.tokens[res]
        else:
            for item_idx in args:
                res = resolve(item_idx)
                if res is None or res >= len(self.tokens) or self.tokens[res].kind != "string":
                    break
                if self.tokens[res].value:
                    route_parts.append(self.tokens[res].value)
                    route_tok = route_tok or self.tokens[res]
        if route_tok is not None and route_parts:
            synthetic = _Tok(
                JSTokenKind.STRING,
                "/".join(route_parts),
                route_tok.line,
                route_tok.col,
                route_tok.end_line,
                route_tok.end_col,
            )
            self.references.append(JSReference(synthetic, "route", form))

    def _record_require_call(
        self,
        after: int,
        resolve: Callable[[int | None], int | None],
    ) -> None:
        """Capture literal asset paths passed to ``frappe.require(...)``."""
        args = list(self.items(after))
        if not args:
            return
        first = resolve(args[0])
        if first is None or first >= len(self.tokens):
            return
        if self.tokens[first].kind == "string":
            self.references.append(JSReference(self.tokens[first], "asset"))
            return
        if self.punct(first, "["):
            for item_idx in self.items(first):
                res = resolve(item_idx)
                if res is not None and res < len(self.tokens) and self.tokens[res].kind == "string":
                    self.references.append(JSReference(self.tokens[res], "asset"))

    def _record_call(
        self,
        tok: _Tok,
        after: int,
        spec: JSMethodSpec,
        form: str | None,
        resolve: Callable[[int | None], int | None],
    ) -> tuple[int, str] | None:
        """Capture argument references before entering a nested callback scope."""
        name = spec.name
        end = self.pairs.get(after, len(self.tokens))
        args = list(self.items(after))

        def arg(n):
            return resolve(args[n]) if n is not None and n < len(args) else None

        def string(index):
            if index is not None and index < len(self.tokens) and self.tokens[index].kind == "string":
                return self.tokens[index]
            return None

        properties = {}

        def props(index):
            if index is None or not self.punct(index, "{"):
                return {}
            if index in properties:
                return properties[index]
            result = {}
            for k in self.items(index):
                if self.punct(k + 1, ":") and k + 2 < len(self.tokens):
                    result[self.tokens[k].value] = (k, resolve(k + 2))
                elif self.tokens[k].kind == "ident" and (self.punct(k + 1, ",") or self.punct(k + 1, "}")):
                    result[self.tokens[k].value] = (k, resolve(k))
            properties[index] = result
            return result

        def prop(index, key):
            return props(index).get(key, (None, None))[1]

        def argument(js_arg):
            index = arg(js_arg.pos)
            return prop(index, js_arg.object_prop) if js_arg.object_prop else index

        dt_token = None
        explicit_doctype = False
        if spec.doctype_from_dict_prop:
            dt_token = string(prop(arg(0), spec.doctype_from_dict_prop))
        else:
            for js_arg in spec.args:
                if js_arg.role in (ArgRole.DOCTYPE, ArgRole.SINGLE_DOCTYPE):
                    explicit_doctype = js_arg.pos is not None and js_arg.pos < len(args)
                    dt_token = string(argument(js_arg))
                    break
        dt = dt_token.value if dt_token else None
        if dt_token:
            self.references.append(JSReference(dt_token, "doctype"))
        if spec.doctype_from_enclosing_form and not explicit_doctype:
            dt = form
        if spec.supports_cdt_arg and (first := arg(0)) is not None and self.tokens[first].value == "cdt":
            dt = form
        last = self.tokens[min(end, len(self.tokens) - 1)]
        method = None
        kwargs = ()
        fields = []
        filter_targets = []

        def field(index, table=None):
            if index is not None and dt:
                item = self.tokens[index]
                if item.kind in ("ident", "string"):
                    self.references.append(JSReference(item, "field", dt, table))
                    fields.append(f"{table}.{item.value}" if table else item.value)

        def field_list(index, table=None):
            if index is None:
                return
            if self.punct(index, "{"):
                for key, (k, _) in props(index).items():
                    if key != "doctype":
                        field(k, table)
            elif self.punct(index, "["):
                for k in self.items(index):
                    item = resolve(k)
                    if string(item):
                        field(item, table)
            elif string(index):
                field(index, table)

        registration = None
        if spec.is_form_registration and dt:
            body = arg(1)
            if body is not None and self.punct(body, "{"):
                b_start = self.tokens[body]
                b_end = self.tokens[self.pairs[body]] if body in self.pairs else last
                registration = (body, dt)
                self.analysis.form_handlers.append(
                    JSFormRegistration(
                        dt,
                        tok.line,
                        tok.col,
                        last.end_line,
                        last.end_col,
                        b_start.line,
                        b_start.col,
                        b_end.end_line,
                        b_end.end_col,
                    )
                )
        else:
            for js_arg in spec.args:
                if js_arg.role == ArgRole.CALLABLE:
                    cand = string(arg(js_arg.pos))
                    if cand is None and js_arg.object_prop:
                        cand = string(prop(arg(js_arg.pos), js_arg.object_prop))
                    if cand is not None:
                        method = cand
                        self.references.append(
                            JSReference(method, "method" if name == "frm.call" else "rpc", dt)
                        )
                elif js_arg.role == ArgRole.HOOK_NAME:
                    event = string(argument(js_arg))
                    if event and dt:
                        self.references.append(JSReference(event, "handler", dt))
                elif js_arg.role == ArgRole.ROUTE:
                    route_parts: list[str] = []
                    route_tok = None
                    first_idx = arg(js_arg.pos)
                    if first_idx is not None and self.punct(first_idx, "["):
                        for item_idx in self.items(first_idx):
                            st = string(resolve(item_idx))
                            if st and st.value:
                                route_parts.append(st.value)
                                route_tok = route_tok or st
                    else:
                        for arg_idx in range(len(args)):
                            st = string(arg(arg_idx))
                            if st is None:
                                break
                            if st.value:
                                route_parts.append(st.value)
                                route_tok = route_tok or st
                    if route_tok is not None and route_parts:
                        joined = "/".join(route_parts)
                        synthetic = _Tok(
                            JSTokenKind.STRING,
                            joined,
                            route_tok.line,
                            route_tok.col,
                            route_tok.end_line,
                            route_tok.end_col,
                        )
                        self.references.append(JSReference(synthetic, "route", dt))
                elif js_arg.role == ArgRole.CALLABLE_ARGS:
                    target = argument(js_arg)
                    if target is not None:
                        kwargs = tuple(props(target))
                elif js_arg.role in (
                    ArgRole.FIELD,
                    ArgRole.FIELDS,
                    ArgRole.TABLE_FIELD,
                    ArgRole.FIELD_VALUE_MAP,
                ):
                    field_list(argument(js_arg))
                elif js_arg.role == ArgRole.CHILD_ROW_DICT:
                    table_tok = (
                        string(arg(js_arg.table_arg_pos)) if js_arg.table_arg_pos is not None else None
                    )
                    if table_tok is not None:
                        field_list(arg(js_arg.pos), table_tok.value)
                elif js_arg.role == ArgRole.FILTERS:
                    target = argument(js_arg)
                    if target is not None and self.punct(target, "{"):
                        field_list(target)
                    elif target is not None and self.punct(target, "["):
                        # In [doctype?, field, operator, value], the value may
                        # itself be a list. Never treat it as a field list.
                        rows = [resolve(k) for k in self.items(target)]
                        if rows and string(rows[0]):
                            rows = [target]
                        for row in rows:
                            if row is None or not self.punct(row, "["):
                                continue
                            parts = [string(resolve(k)) for k in self.items(row)]
                            if len(parts) == 4 and parts[0] and parts[1]:
                                self.references.append(JSReference(parts[0], "doctype"))
                                self.references.append(JSReference(parts[1], "field", parts[0].value))
                                filter_targets.append((parts[0].value, parts[1].value))
                            elif len(parts) in (2, 3) and parts[0] and dt:
                                self.references.append(JSReference(parts[0], "field", dt))
                                fields.append(parts[0].value)

        self.callees[after - 1] = (name, dt)
        self.call_contexts.append((after, end, name, dt))
        self.analysis.calls.append(
            FrappeCallSite(
                callee=name,
                file_path=self.analysis.file_path,
                line=tok.line,
                col=tok.col,
                end_line=last.end_line,
                end_col=last.end_col,
                doctype_arg=dt,
                doctype_is_dynamic=spec.has_doctype_role() and not dt,
                field_args=tuple(dict.fromkeys(fields)),
                filter_field_targets=tuple(filter_targets),
                is_incomplete=end == len(self.tokens),
                callable_arg=method.value if method else None,
                passed_kwarg_names=kwargs,
            )
        )
        return registration


_OPEN_SCAN: ContextVar[tuple[str, str, JSScan] | None] = ContextVar("frappe_js_scan", default=None)


@contextmanager
def use_js_scan(code: str, path: str, scan: JSScan):
    token = _OPEN_SCAN.set((code, path, scan))
    try:
        yield
    finally:
        _OPEN_SCAN.reset(token)


@lru_cache(maxsize=8)
def _cached_scan(code: str, file_path: str, version: str | None) -> JSScan:
    return JSScan(code, file_path, registry=get_registry(version))


def scan_js(
    code: str,
    file_path: str = "<memory>",
    *,
    registry: VersionedRegistry | None = None,
) -> JSScan:
    reg = registry or DEFAULT_REGISTRY
    pinned = _OPEN_SCAN.get()
    if pinned and code is pinned[0] and file_path == pinned[1] and reg is pinned[2].registry:
        return pinned[2]
    if len(code) <= 100_000 and get_registry(reg.requested_version) is reg:
        return _cached_scan(code, file_path, reg.requested_version)
    return JSScan(code, file_path, registry=reg)


def analyze_js(
    code: str,
    file_path: str = "<memory>",
    *,
    registry: VersionedRegistry | None = None,
) -> JSFileAnalysis:
    return scan_js(code, file_path, registry=registry).analysis


_JS_FRM_DOC_ATTR_RE = re.compile(r"(?<![\w$.])([A-Za-z_$][\w$]*)\.(?:doc|fields_dict)\.([\w$]*)$")


@dataclass
class _JSFrame:
    kind: str  # "(" | "[" | "{"
    index: int = 0
    after_colon: bool = False
    current_key: str | None = None
    first_string: str | None = None
    dict_prop_values: dict[str, str] | None = None

    def __post_init__(self) -> None:
        if self.kind == "{" and self.dict_prop_values is None:
            self.dict_prop_values = {}


def _js_call_frames(
    scan: JSScan, opening: int, cursor: tuple[int, int]
) -> tuple[list[_JSFrame], int]:
    """Walk scan tokens from *opening* (`(`) up to *cursor* building nested delimiter frames."""
    stack: list[_JSFrame] = [_JSFrame("(")]
    i = opening + 1
    while i < len(scan.tokens):
        tok = scan.tokens[i]
        if (tok.line, tok.col) >= cursor:
            break
        frame = stack[-1]
        if tok.kind == "punct":
            if tok.value in ("(", "[", "{"):
                stack.append(_JSFrame(tok.value))
            elif tok.value in (")", "]", "}"):
                if len(stack) > 1:
                    stack.pop()
            elif tok.value == ":" and frame.kind == "{":
                frame.after_colon = True
            elif tok.value == ",":
                frame.index += 1
                frame.after_colon = False
                if frame.kind == "{":
                    frame.current_key = None
        elif tok.kind in ("ident", "string"):
            if frame.kind == "{":
                if not frame.after_colon:
                    frame.current_key = tok.value
                elif tok.kind == "string" and frame.current_key and frame.dict_prop_values is not None:
                    frame.dict_prop_values.setdefault(frame.current_key, tok.value)
            elif frame.kind == "[" and frame.index == 0 and tok.kind == "string" and frame.first_string is None:
                frame.first_string = tok.value
        i += 1
    return stack[1:], stack[0].index


def _active_js_string_prefix(cur_before: str) -> str | None:
    """Return prefix inside an unclosed JS string literal ending at cursor, or None."""
    quote: str | None = None
    start = 0
    i = 0
    while i < len(cur_before):
        ch = cur_before[i]
        if quote is not None:
            if ch == "\\" and i + 1 < len(cur_before):
                i += 2
                continue
            if ch == quote:
                quote = None
        elif ch in ("'", '"'):
            quote = ch
            start = i + 1
        i += 1
    if quote is None:
        return None
    return cur_before[start:]


def _extract_js_string_or_key_prefix(
    cur_before: str, inner_frames: list[_JSFrame]
) -> tuple[str, bool] | None:
    """Return `(prefix, within_string)` for a quoted literal or unquoted object key."""
    str_prefix = _active_js_string_prefix(cur_before)
    if str_prefix is not None:
        return str_prefix, True
    if inner_frames and inner_frames[-1].kind == "{" and not inner_frames[-1].after_colon:
        km = re.search(r"(?:^|[{,]\s*)([A-Za-z_$][\w$]*|)$", cur_before)
        if km:
            return km.group(1), False
    return None


def extract_js_cursor_context(
    code: str,
    line_1based: int,
    col_0based: int,
    *,
    file_path: str = "<memory>",
    registry: VersionedRegistry | None = None,
) -> JSCursorContext | None:
    """Determine Frappe client-script completion context at *(line_1based, col_0based)*."""
    reg = registry or DEFAULT_REGISTRY
    lines = code.splitlines(keepends=True)
    if not (1 <= line_1based <= max(1, len(lines))):
        return None
    cur_line = lines[line_1based - 1] if line_1based - 1 < len(lines) else ""
    cur_before = cur_line[:col_0based]

    scan = scan_js(code, file_path, registry=reg)
    analysis = scan.analysis
    cursor = (line_1based, col_0based)
    for opening, end, name, dt in reversed(scan.call_contexts):
        left = scan.tokens[opening]
        if (left.line, left.col) >= cursor:
            continue
        if end < len(scan.tokens) and (scan.tokens[end].line, scan.tokens[end].col) < cursor:
            continue
        spec = reg.js_methods.get(name)
        if spec is None:
            break
        frames, arg_pos = _js_call_frames(scan, opening, cursor)
        tok_prefix = _extract_js_string_or_key_prefix(cur_before, frames)
        if tok_prefix is None:
            break
        prefix, within_string = tok_prefix

        if spec.is_form_registration and arg_pos == 0 and not frames and within_string:
            return JSCursorContext(JSCursorKind.FORM_DOCTYPE, None, prefix, True)

        # Dict-doc calls (e.g. frappe.db.insert({ doctype: "Customer", field: val }))
        if spec.doctype_from_dict_prop and arg_pos == 0 and frames and frames[0].kind == "{":
            obj_frame = frames[0]
            resolved_dt = dt or (obj_frame.dict_prop_values or {}).get(spec.doctype_from_dict_prop)
            if obj_frame.after_colon and obj_frame.current_key == spec.doctype_from_dict_prop and within_string:
                return JSCursorContext(JSCursorKind.DB_DOCTYPE, None, prefix, True)
            if not obj_frame.after_colon and resolved_dt:
                return JSCursorContext(JSCursorKind.DB_FIELD, resolved_dt, prefix, within_string)
            break

        # Match direct positional arg OR object_prop inside options object
        matched: tuple[Any, list[_JSFrame]] | None = None
        for js_arg in spec.args:
            if js_arg.pos != arg_pos:
                continue
            if js_arg.object_prop:
                if (
                    frames
                    and frames[0].kind == "{"
                    and frames[0].after_colon
                    and frames[0].current_key == js_arg.object_prop
                ):
                    matched = (js_arg, frames[1:])
                    break
            elif not frames or js_arg.role in (
                ArgRole.FIELDS,
                ArgRole.FILTERS,
                ArgRole.FIELD_VALUE_MAP,
                ArgRole.CHILD_ROW_DICT,
            ):
                matched = (js_arg, frames)
                break

        if matched is None:
            break
        js_arg, inner_frames = matched
        role = js_arg.role
        field_kind = JSCursorKind.FRM_FIELD if spec.doctype_from_enclosing_form else JSCursorKind.DB_FIELD

        if role == ArgRole.SINGLE_DOCTYPE and within_string:
            return JSCursorContext(JSCursorKind.DB_SINGLE_DOCTYPE, None, prefix, True)
        if role == ArgRole.DOCTYPE and within_string:
            return JSCursorContext(JSCursorKind.DB_DOCTYPE, None, prefix, True)
        if role == ArgRole.CALLABLE and within_string:
            return JSCursorContext(JSCursorKind.CALL_METHOD, dt, prefix, True)
        if role == ArgRole.HOOK_NAME and dt and within_string:
            return JSCursorContext(JSCursorKind.HANDLER_KEY, dt, prefix, True)
        if role == ArgRole.DOCFIELD_PROPERTY and dt and within_string:
            return JSCursorContext(JSCursorKind.DOCFIELD_PROPERTY, dt, prefix, True)
        if role == ArgRole.TABLE_FIELD and dt and within_string:
            return JSCursorContext(JSCursorKind.FRM_TABLE_FIELD, dt, prefix, True)
        if role == ArgRole.CHILD_ROW_DICT and dt and inner_frames and inner_frames[-1].kind == "{" and not inner_frames[-1].after_colon:
            call_args = list(scan.items(opening))
            table_name: str | None = None
            if js_arg.table_arg_pos is not None and js_arg.table_arg_pos < len(call_args):
                t_tok = scan.tokens[call_args[js_arg.table_arg_pos]]
                if t_tok.kind == "string":
                    table_name = t_tok.value
            if table_name:
                return JSCursorContext(
                    JSCursorKind.CHILD_FIELD,
                    dt,
                    prefix,
                    within_string,
                    is_child_row=True,
                    table_field=table_name,
                )
        if role == ArgRole.FILTERS and dt:
            if inner_frames and inner_frames[-1].kind == "{" and not inner_frames[-1].after_colon:
                return JSCursorContext(field_kind, dt, prefix, within_string)
            if inner_frames and inner_frames[-1].kind == "[" and within_string:
                tup_frame = inner_frames[-1]
                if tup_frame.index == 0:
                    return JSCursorContext(JSCursorKind.FILTER_DOCTYPE, dt, prefix, True)
                if tup_frame.index == 1 and tup_frame.first_string:
                    return JSCursorContext(
                        field_kind,
                        dt,
                        prefix,
                        True,
                        filter_first=tup_frame.first_string,
                    )
                if tup_frame.index == 2:
                    return JSCursorContext(JSCursorKind.FILTER_OPERATOR, dt, prefix, True)
        if role == ArgRole.FIELD_VALUE_MAP and dt:
            if not inner_frames and within_string:
                return JSCursorContext(field_kind, dt, prefix, True)
            if inner_frames and inner_frames[-1].kind == "{" and not inner_frames[-1].after_colon:
                return JSCursorContext(field_kind, dt, prefix, within_string)
        if role in (ArgRole.FIELD, ArgRole.FIELDS) and dt and within_string:
            return JSCursorContext(field_kind, dt, prefix, True)
        break

    m = _JS_FRM_DOC_ATTR_RE.search(cur_before)
    if m and (dt := scan.form_receivers.get((line_1based, m.start(1)))):
        return JSCursorContext("frm_doc_attr", dt, m.group(2), False)

    for reg in reversed(analysis.form_handlers):
        enclosing_dt = reg.doctype
        b_start = (reg.body_start_line, reg.body_start_col)
        b_end = (reg.body_end_line, reg.body_end_col)
        if b_start <= (line_1based, col_0based) <= b_end:
            tokens = scan.tokens
            depth = 0
            in_body = False
            for t in tokens:
                if (t.line, t.col) >= cursor:
                    break
                if (t.line, t.col) == b_start:
                    in_body = True
                    depth = 1
                    continue
                if not in_body:
                    continue
                if t.kind == "punct":
                    if t.value == "{":
                        depth += 1
                    elif t.value == "}":
                        depth = max(0, depth - 1)
            if in_body and depth == 1:
                key_m = re.search(r'(?:^|[,{]\s*)([A-Za-z_][A-Za-z0-9_]*|)$', cur_before.strip())
                prefix = key_m.group(1) if key_m else ""
                if not cur_before.strip().endswith(("(", ";", ")")):
                    return JSCursorContext("handler_key", enclosing_dt, prefix, False)

    return None

@dataclass(frozen=True)
class JSHoverTarget:
    kind: str
    name: str
    doctype: str | None = None


def extract_js_hover_target(code, line_1based, col_0based, *, file_path="<memory>", registry=None):
    scan = scan_js(code, file_path, registry=registry)
    cursor = (line_1based, col_0based)

    def hit(tok):
        return (tok.line, tok.col) <= cursor < (tok.end_line, tok.end_col)

    for index, (name, dt) in scan.callees.items():
        if hit(scan.tokens[index]):
            return JSHoverTarget("js_method", name, dt)
    for index, dt in scan.field_members.items():
        token = scan.tokens[index]
        if hit(token):
            return JSHoverTarget("frm_field", token.value, dt)
    return None


def extract_js_call_at_position(code, line_1based, col_0based, *, file_path="<memory>", registry=None):
    scan = scan_js(code, file_path, registry=registry)
    cursor = (line_1based, col_0based)
    tokens = scan.tokens
    for opening, end, name, dt in reversed(scan.call_contexts):
        if cursor <= (tokens[opening].line, tokens[opening].col):
            continue
        if end < len(tokens) and cursor > (tokens[end].line, tokens[end].col):
            continue
        index = depth = 0
        for i in range(opening + 1, end):
            tok = tokens[i]
            if (tok.line, tok.col) >= cursor:
                break
            if tok.kind != "punct":
                continue
            if tok.value in "([{":
                close = scan.pairs.get(i)
                inside = close is None or cursor <= (tokens[close].line, tokens[close].col)
                prev = tokens[i - 1]
                nested_call = tok.value == "(" and (prev.kind == "ident" or prev.value in (")", "]"))
                callback = tok.value == "{" and prev.value in (")", ">", "=>")
                if inside and (nested_call or callback):
                    return None
                depth += 1
            elif tok.value in ")]}":
                depth -= 1
            elif tok.value == "," and depth == 0:
                index += 1
        return name, index, dt
    return None

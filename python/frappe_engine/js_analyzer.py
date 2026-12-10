"""Pure-Python, error-tolerant JavaScript client script scanner for Frappe."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache

from .models import (
    FrappeCallSite,
    JSFileAnalysis,
    JSFormRegistration,
    SyntaxErrorInfo,
)
from .registry import ArgRole, DEFAULT_REGISTRY, JSMethodSpec, VersionedRegistry, get_registry


@dataclass(frozen=True)
class JSCursorContext:
    """Cursor context inside a Frappe JS client script."""

    kind: str  # "form_doctype" | "handler_key" | "frm_field" | "frm_table_field" | "docfield_property" | "frm_doc_attr" | "call_method" | "db_doctype" | "db_single_doctype" | "db_field"
    doctype: str | None
    prefix: str
    within_string: bool
    is_child_row: bool = False


_KEYWORDS_ALLOWING_REGEX = frozenset(
    {"return", "typeof", "throw", "case", "delete", "void", "yield", "await", "in", "of", "else", "do"}
)
_CTRL_PAREN_KEYWORDS = frozenset({"if", "while", "for", "with"})


@dataclass(frozen=True)
class _Tok:
    kind: str  # "ident" | "string" | "punct" | "number"
    value: str
    line: int
    col: int
    end_line: int
    end_col: int


def _tokenize_js(code: str) -> tuple[list[_Tok], list[SyntaxErrorInfo], dict[int, int]]:
    tokens: list[_Tok] = []
    errors: list[SyntaxErrorInfo] = []

    n = len(code)
    i = 0
    line = 1
    col = 0
    delim_stack: list[tuple[str, int, int, int]] = []
    pairs: dict[int, int] = {}
    paren_is_ctrl: list[bool] = []
    ctrl_close_indices: set[int] = set()
    template_brace_depths: list[int] = []
    matching = {"(": ")", "[": "]", "{": "}"}
    closing = {")": "(", "]": "[", "}": "{"}

    def _advance(ch: str) -> None:
        nonlocal i, line, col
        i += 1
        if ch == "\n":
            line += 1
            col = 0
        else:
            col += 1

    def _scan_template_body(s_line: int, s_col: int) -> None:
        buf: list[str] = []
        closed = False
        while i < n:
            cur = code[i]
            if cur == "\\":
                _advance(cur)
                if i < n:
                    buf.append(code[i])
                    _advance(code[i])
                continue
            if cur == "`":
                _advance(cur)
                closed = True
                break
            if cur == "$" and i + 1 < n and code[i + 1] == "{":
                tokens.append(_Tok("string", "".join(buf), s_line, s_col, line, col))
                buf.clear()
                _advance("$")
                o_line, o_col = line, col
                _advance("{")
                delim_stack.append(("{", o_line, o_col, -1))
                template_brace_depths.append(len(delim_stack))
                return
            buf.append(cur)
            _advance(cur)
        if not closed:
            errors.append(SyntaxErrorInfo(s_line, s_col, line, col, "Unterminated string literal (`)"))
        tokens.append(_Tok("string", "".join(buf), s_line, s_col, line, col))

    while i < n:
        ch = code[i]
        if ch in " \t\r\n":
            _advance(ch)
            continue

        # Line comment
        if ch == "/" and i + 1 < n and code[i + 1] == "/":
            while i < n and code[i] != "\n":
                _advance(code[i])
            continue

        # Block comment
        if ch == "/" and i + 1 < n and code[i + 1] == "*":
            s_line, s_col = line, col
            _advance(ch)
            _advance(code[i])
            closed = False
            while i < n:
                if code[i] == "*" and i + 1 < n and code[i + 1] == "/":
                    _advance("*")
                    _advance("/")
                    closed = True
                    break
                _advance(code[i])
            if not closed:
                errors.append(SyntaxErrorInfo(s_line, s_col, line, col, "Unterminated block comment"))
            continue

        # Quoted strings
        if ch in ("'", '"'):
            quote = ch
            s_line, s_col = line, col
            _advance(ch)
            buf = []
            closed = False
            while i < n:
                cur = code[i]
                if cur == "\\":
                    _advance(cur)
                    if i < n:
                        buf.append(code[i])
                        _advance(code[i])
                    continue
                if cur == quote:
                    _advance(cur)
                    closed = True
                    break
                if cur == "\n":
                    break
                buf.append(cur)
                _advance(cur)
            if not closed:
                errors.append(
                    SyntaxErrorInfo(s_line, s_col, line, col, f"Unterminated string literal ({quote})")
                )
            tokens.append(_Tok("string", "".join(buf), s_line, s_col, line, col))
            continue

        # Template literals (with ${...} expression tokenization)
        if ch == "`":
            s_line, s_col = line, col
            _advance(ch)
            _scan_template_body(s_line, s_col)
            continue

        # Regex literal heuristic
        if ch == "/":
            prev = tokens[-1] if tokens else None
            can_be_regex = (
                prev is None
                or (
                    prev.kind == "punct"
                    and prev.value
                    in ("(", "[", "{", ",", ";", ":", "=", "!", "&", "|", "?", "+", "-", "*", "%")
                )
                or (prev.kind == "punct" and prev.value == ")" and (len(tokens) - 1) in ctrl_close_indices)
                or (prev.kind == "ident" and prev.value in _KEYWORDS_ALLOWING_REGEX)
            )
            if can_be_regex:
                _advance(ch)
                in_class = False
                while i < n:
                    cur = code[i]
                    if cur == "\\":
                        _advance(cur)
                        if i < n:
                            _advance(code[i])
                        continue
                    if cur == "[":
                        in_class = True
                    elif cur == "]":
                        in_class = False
                    elif cur == "/" and not in_class:
                        _advance(cur)
                        while i < n and code[i].isalpha():
                            _advance(code[i])
                        break
                    elif cur == "\n":
                        break
                    _advance(cur)
                continue

        # Identifiers / keywords
        if ch.isalpha() or ch in ("_", "$"):
            s_line, s_col = line, col
            start = i
            while i < n and (code[i].isalnum() or code[i] in ("_", "$")):
                _advance(code[i])
            tokens.append(_Tok("ident", code[start:i], s_line, s_col, line, col))
            continue

        # Numbers
        if ch.isdigit():
            s_line, s_col = line, col
            start = i
            while i < n and (code[i].isalnum() or code[i] in (".", "_")):
                _advance(code[i])
            tokens.append(_Tok("number", code[start:i], s_line, s_col, line, col))
            continue

        # Punctuation + delimiter balance tracking
        s_line, s_col = line, col
        if ch == "(":
            prev_tok = tokens[-1] if tokens else None
            paren_is_ctrl.append(
                prev_tok is not None and prev_tok.kind == "ident" and prev_tok.value in _CTRL_PAREN_KEYWORDS
            )
        _advance(ch)
        if ch in matching:
            delim_stack.append((ch, s_line, s_col, len(tokens)))
        elif ch in closing:
            if delim_stack and delim_stack[-1][0] == closing[ch]:
                if ch == "}":
                    if template_brace_depths and len(delim_stack) == template_brace_depths[-1]:
                        template_brace_depths.pop()
                        delim_stack.pop()
                        _scan_template_body(line, col)
                        continue
                if ch == ")":
                    if paren_is_ctrl and paren_is_ctrl.pop():
                        ctrl_close_indices.add(len(tokens))
                start = delim_stack.pop()[3]
                pairs[start] = len(tokens)
                pairs[len(tokens)] = start
            else:
                errors.append(SyntaxErrorInfo(s_line, s_col, line, col, f"Unmatched '{ch}'"))
        tokens.append(_Tok("punct", ch, s_line, s_col, line, col))

    for opener, o_line, o_col, _ in delim_stack:
        errors.append(SyntaxErrorInfo(o_line, o_col, line, col, f"Unclosed '{opener}'"))

    return tokens, errors, pairs


@dataclass(frozen=True)
class JSReference:
    token: _Tok
    role: str
    doctype: str | None = None
    table: str | None = None


class JSScan:
    """One token stream and delimiter index for diagnostics, completion and colors."""

    def __init__(
        self,
        code: str,
        file_path: str,
        registry: VersionedRegistry | None = None,
    ):
        self.registry = registry or DEFAULT_REGISTRY
        self.tokens, errors, self.pairs = _tokenize_js(code)
        self.analysis = JSFileAnalysis(file_path=file_path, syntax_errors=errors)
        self.references: list[JSReference] = []
        self.form_receivers: dict[tuple[int, int], str] = {}
        self.callees = {}
        self.field_members = {}
        self.call_contexts: list[tuple[int, int, str, str | None]] = []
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
        m = re.search(r"""["']([^"']*)$""", cur_before)
        if not m:
            break
        arg_no = sum((scan.tokens[k].line, scan.tokens[k].col) <= cursor for k in scan.items(opening))
        spec = reg.js_methods.get(name)
        if spec is None:
            break
        arg_pos = max(0, arg_no - 1)
        matching_args = [a for a in spec.args if a.pos == arg_pos]
        if spec.is_form_registration and arg_pos == 0:
            return JSCursorContext("form_doctype", None, m[1], True)
        for js_arg in matching_args:
            if js_arg.role == ArgRole.SINGLE_DOCTYPE:
                return JSCursorContext("db_single_doctype", None, m[1], True)
            if js_arg.role == ArgRole.DOCTYPE:
                return JSCursorContext("db_doctype", None, m[1], True)
            if js_arg.role == ArgRole.CALLABLE and (
                re.search(r"""(?:method\s*:|\()\s*["'][^"']*$""", cur_before)
            ):
                return JSCursorContext("call_method", dt, m[1], True)
            if js_arg.role == ArgRole.HOOK_NAME and dt:
                return JSCursorContext("handler_key", dt, m[1], True)
            if js_arg.role == ArgRole.DOCFIELD_PROPERTY and dt:
                return JSCursorContext("docfield_property", dt, m[1], True)
            if js_arg.role == ArgRole.TABLE_FIELD and dt:
                return JSCursorContext("frm_table_field", dt, m[1], True)
            if js_arg.role in (ArgRole.FIELD, ArgRole.FIELDS, ArgRole.FIELD_VALUE_MAP) and dt:
                if spec.doctype_from_enclosing_form:
                    return JSCursorContext("frm_field", dt, m[1], True)
                return JSCursorContext("db_field", dt, m[1], True)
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

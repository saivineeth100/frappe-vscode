"""Pure-Python, error-tolerant JavaScript client script scanner for Frappe."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import re

from .models import (
    FrappeCallSite,
    JSFileAnalysis,
    JSFormRegistration,
    SyntaxErrorInfo,
)
from .registry import ArgRole, DEFAULT_REGISTRY, VersionedRegistry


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


def _tokenize_js(code: str) -> tuple[list[_Tok], list[SyntaxErrorInfo]]:
    tokens: list[_Tok] = []
    errors: list[SyntaxErrorInfo] = []

    n = len(code)
    i = 0
    line = 1
    col = 0
    delim_stack: list[tuple[str, int, int]] = []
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
                delim_stack.append(("{", o_line, o_col))
                template_brace_depths.append(len(delim_stack))
                return
            buf.append(cur)
            _advance(cur)
        if not closed:
            errors.append(
                SyntaxErrorInfo(s_line, s_col, line, col, "Unterminated string literal (`)")
            )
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
                errors.append(
                    SyntaxErrorInfo(s_line, s_col, line, col, "Unterminated block comment")
                )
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
                or (prev.kind == "punct" and prev.value in ("(", "[", "{", ",", ";", ":", "=", "!", "&", "|", "?", "+", "-", "*", "%"))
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
            delim_stack.append((ch, s_line, s_col))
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
                delim_stack.pop()
            else:
                errors.append(
                    SyntaxErrorInfo(s_line, s_col, line, col, f"Unmatched '{ch}'")
                )
        tokens.append(_Tok("punct", ch, s_line, s_col, line, col))

    for opener, o_line, o_col in delim_stack:
        errors.append(
            SyntaxErrorInfo(o_line, o_col, line, col, f"Unclosed '{opener}'")
        )

    return tokens, errors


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
        self.tokens, errors = _tokenize_js(code)
        self.analysis = JSFileAnalysis(file_path=file_path, syntax_errors=errors)
        self.references: list[JSReference] = []
        self.pairs: dict[int, int] = {}
        self._values: dict[int, int] = {}
        self._forms: dict[int, str] = {}
        self._parameters: dict[int, dict[str, str | None]] = {}
        self.call_contexts: list[tuple[int, int, str, str | None]] = []
        stack = []
        for i, token in enumerate(self.tokens):
            if token.kind != "punct":
                continue
            if token.value in ("(", "[", "{"):
                stack.append(i)
            elif token.value in (")", "]", "}") and stack:
                start = stack.pop()
                self.pairs[start] = i
                self.pairs[i] = start
        self._scan()

    def punct(self, i: int, value: str) -> bool:
        return (0 <= i < len(self.tokens) and self.tokens[i].kind == "punct"
                and self.tokens[i].value == value)

    def items(self, start: int):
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

    def _chain(self, i: int):
        parts = [self.tokens[i].value]
        while (i + 2 < len(self.tokens) and self.punct(i + 1, ".")
               and self.tokens[i + 2].kind == "ident"):
            parts.append(self.tokens[i + 2].value)
            i += 2
        return parts, i + 1

    def _scan(self):
        envs: list[dict[str, str | int | None]] = [{}]
        forms: list[str | None] = [None]
        def lookup(name):
            for scope in reversed(envs):
                if name in scope:
                    return scope[name]
            return name if name == "frappe" else None

        def path(parts):
            root = lookup(parts[0])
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
                result = lookup(parts[0]) if len(parts) == 1 else path(parts)
            else:
                return None
            if end < len(self.tokens) and self.tokens[end].line == self.tokens[end-1].end_line:
                if not any(self.punct(end, sep) for sep in (";", ",", ")", "]", "}")):
                    return None
            return result

        for i, tok in enumerate(self.tokens):
            if self.punct(i, "{"):
                envs.append(self._parameters.get(i, {}))
                forms.append(self._forms.get(i, forms[-1]))
                continue
            if self.punct(i, "}") and len(envs) > 1:
                envs.pop()
                forms.pop()
                continue
            if tok.kind != "ident" or self.punct(i - 1, "."):
                continue
            if tok.value == "cur_frm":
                self.analysis.cur_frm_usages.append((tok.line, tok.col))
            if self.punct(i + 1, "=") and not (self.punct(i + 2, "=") or self.punct(i + 2, ">")):
                dest = envs[-1]
                if i and self.tokens[i-1].value not in ("var", "let", "const"):
                    dest = next((e for e in reversed(envs) if tok.value in e), dest)
                dest[tok.value] = value(i + 2) if dest is envs[-1] else None
                continue
            bound = lookup(tok.value)
            if isinstance(bound, int):
                self._values[i] = bound
            parts, after = self._chain(i)
            name = path(parts)
            if name and forms[-1] and name.startswith(("frm.doc.", "frm.fields_dict.")):
                self.references.append(JSReference(self.tokens[min(i + 4, after - 1)], "field", forms[-1]))
            if not self.punct(after, "("):
                continue
            end = self.pairs.get(after, len(self.tokens))
            if self.punct(end + 1, "{") and tok.value not in ("if", "for", "while", "switch"):
                params = self._parameters.setdefault(end + 1, {})
                for arg in self.items(after):
                    params.setdefault(self.tokens[arg].value, None)
            reg = self.registry
            spec = reg.js_methods.get(name) if name else None
            if spec is None:
                if name and name in reg.removed_js_methods:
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
            # Resolve references in arguments now, before visiting nested callbacks.
            args = list(self.items(after))
            def resolve(index):
                if index is None:
                    return None
                if index in self._values:
                    return self._values[index]
                if self.tokens[index].kind == "ident":
                    ref = lookup(self.tokens[index].value)
                    if isinstance(ref, int):
                        return ref
                return index

            def arg(n):
                return resolve(args[n]) if n is not None and n < len(args) else None

            def string(index):
                if index is not None and index < len(self.tokens) and self.tokens[index].kind == "string":
                    return self.tokens[index]
                return None

            def props(index):
                if index is None or not self.punct(index, "{"):
                    return {}
                return {self.tokens[k].value: (k, resolve(k + 2))
                        for k in self.items(index) if self.punct(k + 1, ":") and k + 2 < len(self.tokens)}

            def prop(index, key):
                return props(index).get(key, (None, None))[1]

            dt_token = None
            if spec.doctype_from_dict_prop:
                dt_token = string(prop(arg(0), spec.doctype_from_dict_prop))
            else:
                for js_arg in spec.args:
                    if js_arg.role in (ArgRole.DOCTYPE, ArgRole.SINGLE_DOCTYPE):
                        raw_dt_idx = prop(arg(js_arg.pos), js_arg.object_prop) if js_arg.object_prop else arg(js_arg.pos)
                        dt_token = string(raw_dt_idx)
                        break
            dt = dt_token.value if dt_token else None
            if dt_token:
                self.references.append(JSReference(dt_token, "doctype"))
            if spec.doctype_from_enclosing_form:
                dt = forms[-1]
            if spec.supports_cdt_arg and arg(0) is not None and self.tokens[arg(0)].value == "cdt":
                dt = forms[-1]
            last = self.tokens[min(end, len(self.tokens)-1)]
            method = None
            kwargs = ()
            fields = []
            def field(index, table=None):
                if index is not None and dt:
                    item = self.tokens[index]
                    if item.kind in ("ident", "string"):
                        self.references.append(JSReference(item, "field", dt, table))
                        fields.append(item.value)

            def field_list(index, table=None):
                if index is None:
                    return
                if self.punct(index, "{"):
                    for key, (k, _) in props(index).items():
                        if key != "doctype":
                            field(k, table)
                elif self.punct(index, "["):
                    for k in self.items(index):
                        if string(resolve(k)):
                            field(resolve(k), table)
                elif string(index):
                    field(index, table)

            if spec.is_form_registration and dt:
                body = arg(1)
                if body is not None and self.punct(body, "{"):
                    b_start = self.tokens[body]
                    b_end = self.tokens[self.pairs[body]] if body in self.pairs else last
                    self._forms[body] = dt
                    for k in self.items(body):
                        if self.tokens[k].value == "async" and k + 1 < len(self.tokens) and not self.punct(k+1, "("):
                            k += 1
                        if not (self.punct(k+1, "(") or self.punct(k+1, ":")):
                            continue
                        self.references.append(JSReference(self.tokens[k], "handler", dt))
                        opening = k+1 if self.punct(k+1, "(") else k+2
                        while opening < len(self.tokens) and self.tokens[opening].value in ("async", "function"):
                            opening += 1
                        if self.punct(opening, "(") and opening in self.pairs:
                            block = self.pairs[opening]+1
                            if self.punct(block, "=") and self.punct(block+1, ">"):
                                block += 2
                            params = list(self.items(opening))
                            if self.punct(block, "{") and params:
                                self._parameters[block] = {self.tokens[params[0]].value: "frm"}
                    self.analysis.form_handlers.append(JSFormRegistration(
                        dt, tok.line, tok.col, last.end_line, last.end_col,
                        b_start.line, b_start.col, b_end.end_line, b_end.end_col))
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
                    elif js_arg.role == ArgRole.CALLABLE_ARGS:
                        target = prop(arg(js_arg.pos), js_arg.object_prop) if js_arg.object_prop else arg(js_arg.pos)
                        if target is not None:
                            kwargs = tuple(props(target))
                    elif js_arg.role in (ArgRole.FIELD, ArgRole.FIELDS, ArgRole.TABLE_FIELD, ArgRole.FIELD_VALUE_MAP):
                        target = prop(arg(js_arg.pos), js_arg.object_prop) if js_arg.object_prop else arg(js_arg.pos)
                        field_list(target)
                    elif js_arg.role == ArgRole.CHILD_ROW_DICT:
                        table_tok = string(arg(js_arg.table_arg_pos)) if js_arg.table_arg_pos is not None else None
                        if table_tok is not None:
                            field_list(arg(js_arg.pos), table_tok.value)
                    elif js_arg.role == ArgRole.FILTERS:
                        target = prop(arg(js_arg.pos), js_arg.object_prop) if js_arg.object_prop else arg(js_arg.pos)
                        if target is not None and self.punct(target, "{"):
                            field_list(target)

            self.call_contexts.append((after, end, name, dt))
            self.analysis.calls.append(FrappeCallSite(
                callee=name, file_path=self.analysis.file_path, line=tok.line, col=tok.col,
                end_line=last.end_line, end_col=last.end_col, doctype_arg=dt,
                doctype_is_dynamic=spec.has_doctype_role() and not dt,
                field_args=tuple(dict.fromkeys(fields)), is_incomplete=end == len(self.tokens),
                callable_arg=method.value if method else None, passed_kwarg_names=kwargs))


@lru_cache(maxsize=8)
def _cached_scan(code: str, file_path: str) -> JSScan:
    return JSScan(code, file_path)


def scan_js(
    code: str,
    file_path: str = "<memory>",
    *,
    registry: VersionedRegistry | None = None,
) -> JSScan:
    reg = registry or DEFAULT_REGISTRY
    if reg is not DEFAULT_REGISTRY:
        return JSScan(code, file_path, registry=reg)
    return _cached_scan(code, file_path) if len(code) <= 100_000 else JSScan(code, file_path)


def analyze_js(
    code: str,
    file_path: str = "<memory>",
    *,
    registry: VersionedRegistry | None = None,
) -> JSFileAnalysis:
    return scan_js(code, file_path, registry=registry).analysis


_JS_FORM_ON_CTX_RE = re.compile(r'frappe\.ui\.form\.on\(\s*(["\'])([^"\'\n]*)$')
_JS_CALL_METHOD_PROP_RE = re.compile(
    r'(?:frappe|frm)\.call\(\s*\{[^})]*?method\s*:\s*(["\'])([^"\'\n]*)$'
)
_JS_FRM_CALL_STR_RE = re.compile(r'frm\.call\(\s*(["\'])([^"\'\n]*)$')
_JS_FRM_FIELD_CALL_RE = re.compile(
    r'frm\.(?:set_value|set_df_property|toggle_display|toggle_reqd|set_query)\(\s*(["\'])([^"\']*)$'
)
_JS_FRM_DOC_ATTR_RE = re.compile(r'frm\.(?:doc|fields_dict)\.([A-Za-z0-9_$]*)$')
_JS_DB_DT_RE = re.compile(r'frappe\.db\.(?:get_value|set_value)\(\s*(["\'])([^"\']*)$')
_JS_DB_FIELD_RE = re.compile(
    r'frappe\.db\.(?:get_value|set_value)\(\s*(["\'])([^"\']+)\1\s*,\s*[^,]+,\s*(["\'])([^"\']*)$'
)


def _find_enclosing_form_doctype(
    analysis: JSFileAnalysis, line_1based: int, col_0based: int
) -> str | None:
    cursor = (line_1based, col_0based)
    best: JSFormRegistration | None = None
    for reg in analysis.form_handlers:
        start = (reg.line, reg.col)
        end = (reg.end_line, reg.end_col)
        if start <= cursor <= end:
            best = reg
    if best is not None:
        return best.doctype
    # If line is inside an unclosed form handler near end of file, return the last handler containing start
    for reg in reversed(analysis.form_handlers):
        if (reg.line, reg.col) <= cursor and (reg.end_line, reg.end_col) >= (line_1based - 1, 0):
            return reg.doctype
    return analysis.form_handlers[-1].doctype if len(analysis.form_handlers) == 1 else None


def extract_js_cursor_context(
    code: str,
    line_1based: int,
    col_0based: int,
    *,
    registry: VersionedRegistry | None = None,
) -> JSCursorContext | None:
    """Determine Frappe client-script completion context at *(line_1based, col_0based)*."""
    reg = registry or DEFAULT_REGISTRY
    lines = code.splitlines(keepends=True)
    if not (1 <= line_1based <= max(1, len(lines))):
        return None
    upto_lines = lines[: line_1based - 1]
    cur_line = lines[line_1based - 1] if line_1based - 1 < len(lines) else ""
    upto_lines.append(cur_line[:col_0based])
    upto = "".join(upto_lines)
    cur_before = cur_line[:col_0based]

    scan = scan_js(code, registry=reg)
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
            if js_arg.role == ArgRole.CALLABLE and (re.search(r"""(?:method\s*:|\()\s*["'][^"']*$""", cur_before)):
                return JSCursorContext("call_method", dt, m[1], True)
            if js_arg.role == ArgRole.DOCFIELD_PROPERTY and dt:
                return JSCursorContext("docfield_property", dt, m[1], True)
            if js_arg.role == ArgRole.TABLE_FIELD and dt:
                return JSCursorContext("frm_table_field", dt, m[1], True)
            if js_arg.role in (ArgRole.FIELD, ArgRole.FIELDS, ArgRole.FIELD_VALUE_MAP) and dt:
                if spec.doctype_from_enclosing_form:
                    return JSCursorContext("frm_field", dt, m[1], True)
                return JSCursorContext("db_field", dt, m[1], True)
        break

    # 1. frappe.ui.form.on("...
    m = _JS_FORM_ON_CTX_RE.search(cur_before)
    if m:
        return JSCursorContext("form_doctype", None, m.group(2), True)

    # 2. frappe.call / frm.call method completion
    m = _JS_CALL_METHOD_PROP_RE.search(upto[-600:])
    if m:
        dt = _find_enclosing_form_doctype(analysis, line_1based, col_0based)
        return JSCursorContext("call_method", dt, m.group(2), True)
    m = _JS_FRM_CALL_STR_RE.search(cur_before)
    if m:
        dt = _find_enclosing_form_doctype(analysis, line_1based, col_0based)
        return JSCursorContext("call_method", dt, m.group(2), True)

    # 3. frappe.db.get_value / set_value
    m = _JS_DB_DT_RE.search(cur_before)
    if m:
        return JSCursorContext("db_doctype", None, m.group(2), True)
    m = _JS_DB_FIELD_RE.search(cur_before)
    if m:
        return JSCursorContext("db_field", m.group(2), m.group(4), True)

    enclosing_dt = _find_enclosing_form_doctype(analysis, line_1based, col_0based)
    if enclosing_dt is None:
        return None

    # 4. frm.set_value("...", frm.set_df_property("...", etc.
    m = _JS_FRM_FIELD_CALL_RE.search(cur_before)
    if m:
        return JSCursorContext("frm_field", enclosing_dt, m.group(2), True)

    # 5. frm.doc.<field> / frm.fields_dict.<field>
    m = _JS_FRM_DOC_ATTR_RE.search(cur_before)
    if m:
        return JSCursorContext("frm_doc_attr", enclosing_dt, m.group(1), False)

    # 6. Top-level handler object property inside frappe.ui.form.on("DT", { <here> })
    for reg in analysis.form_handlers:
        if reg.doctype != enclosing_dt or reg.body_start_line <= 0:
            continue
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

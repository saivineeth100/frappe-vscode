"""Pure-Python, error-tolerant JavaScript client script scanner for Frappe."""

from __future__ import annotations

from dataclasses import dataclass
import re

from .models import (
    FrappeCallSite,
    JSFileAnalysis,
    JSFormRegistration,
    SyntaxErrorInfo,
)

_FRM_FIELD_CALLEES = frozenset(
    {
        "frm.set_value",
        "frm.set_df_property",
        "frm.toggle_display",
        "frm.toggle_reqd",
        "frm.set_query",
    }
)


@dataclass(frozen=True)
class JSCursorContext:
    """Cursor context inside a Frappe JS client script."""

    kind: str  # "form_doctype" | "handler_key" | "frm_field" | "frm_doc_attr" | "call_method" | "db_doctype" | "db_field"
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


def analyze_js(code: str, file_path: str = "<memory>") -> JSFileAnalysis:
    """Scan a Frappe client script without executing JS or failing on syntax errors."""
    tokens, errors = _tokenize_js(code)
    analysis = JSFileAnalysis(file_path=file_path, syntax_errors=errors)

    idx = 0
    total = len(tokens)
    while idx < total:
        tok = tokens[idx]

        if tok.kind == "ident" and tok.value == "cur_frm":
            analysis.cur_frm_usages.append((tok.line, tok.col))

        # Match dotted identifier chains followed by '('
        if tok.kind == "ident":
            chain = [tok.value]
            cur = idx
            while (
                cur + 2 < total
                and tokens[cur + 1].kind == "punct"
                and tokens[cur + 1].value == "."
                and tokens[cur + 2].kind == "ident"
            ):
                chain.append(tokens[cur + 2].value)
                cur += 2

            dotted = ".".join(chain)
            if (
                cur + 1 < total
                and tokens[cur + 1].kind == "punct"
                and tokens[cur + 1].value == "("
                and dotted
                in (
                    "frappe.ui.form.on",
                    "frappe.call",
                    "frm.call",
                    "frappe.db.get_value",
                    "frappe.db.set_value",
                    "frm.set_value",
                    "frm.set_df_property",
                    "frm.toggle_display",
                    "frm.toggle_reqd",
                    "frm.set_query",
                )
            ):
                open_idx = cur + 1
                first_str: str | None = None
                if open_idx + 1 < total and tokens[open_idx + 1].kind == "string":
                    first_str = tokens[open_idx + 1].value

                # Find matching ')' or EOF
                depth = 0
                end_tok = tokens[open_idx]
                is_incomplete = True
                scan = open_idx
                while scan < total:
                    t = tokens[scan]
                    end_tok = t
                    if t.kind == "punct":
                        if t.value == "(":
                            depth += 1
                        elif t.value == ")":
                            depth -= 1
                            if depth == 0:
                                is_incomplete = False
                                break
                    scan += 1

                callable_arg: str | None = None
                passed_kwargs: list[str] = []
                field_args: list[str] = []

                if dotted in ("frappe.call", "frm.call"):
                    if first_str:
                        callable_arg = first_str
                    else:
                        # Look for { method: "...", args: { k: v } }
                        inner_s = open_idx + 1
                        while inner_s < scan:
                            tk = tokens[inner_s]
                            if (
                                tk.kind in ("ident", "string")
                                and tk.value == "method"
                                and inner_s + 2 < scan
                                and tokens[inner_s + 1].kind == "punct"
                                and tokens[inner_s + 1].value == ":"
                                and tokens[inner_s + 2].kind == "string"
                            ):
                                callable_arg = tokens[inner_s + 2].value
                            elif (
                                tk.kind in ("ident", "string")
                                and tk.value == "args"
                                and inner_s + 2 < scan
                                and tokens[inner_s + 1].kind == "punct"
                                and tokens[inner_s + 1].value == ":"
                                and tokens[inner_s + 2].kind == "punct"
                                and tokens[inner_s + 2].value == "{"
                            ):
                                b_depth = 0
                                k_scan = inner_s + 2
                                while k_scan < scan:
                                    kt = tokens[k_scan]
                                    if kt.kind == "punct" and kt.value == "{":
                                        b_depth += 1
                                    elif kt.kind == "punct" and kt.value == "}":
                                        b_depth -= 1
                                        if b_depth == 0:
                                            break
                                    elif (
                                        b_depth == 1
                                        and kt.kind in ("ident", "string")
                                        and k_scan + 1 < scan
                                        and tokens[k_scan + 1].kind == "punct"
                                        and tokens[k_scan + 1].value == ":"
                                    ):
                                        passed_kwargs.append(kt.value)
                                    k_scan += 1
                            inner_s += 1

                if dotted in _FRM_FIELD_CALLEES and first_str:
                    field_args.append(first_str)

                if dotted == "frappe.ui.form.on" and first_str:
                    body_start_line, body_start_col = 0, 0
                    body_end_line, body_end_col = end_tok.end_line, end_tok.end_col
                    b_scan = open_idx + 1
                    b_depth = 0
                    while b_scan <= scan and b_scan < total:
                        bt = tokens[b_scan]
                        if bt.kind == "punct" and bt.value == "{":
                            if b_depth == 0:
                                body_start_line, body_start_col = bt.line, bt.col
                            b_depth += 1
                        elif bt.kind == "punct" and bt.value == "}":
                            if b_depth > 0:
                                b_depth -= 1
                                if b_depth == 0:
                                    body_end_line, body_end_col = bt.end_line, bt.end_col
                                    break
                        b_scan += 1
                    analysis.form_handlers.append(
                        JSFormRegistration(
                            doctype=first_str,
                            line=tok.line,
                            col=tok.col,
                            end_line=end_tok.end_line,
                            end_col=end_tok.end_col,
                            body_start_line=body_start_line,
                            body_start_col=body_start_col,
                            body_end_line=body_end_line,
                            body_end_col=body_end_col,
                        )
                    )

                analysis.calls.append(
                    FrappeCallSite(
                        callee=dotted,
                        file_path=file_path,
                        line=tok.line,
                        col=tok.col,
                        end_line=end_tok.end_line,
                        end_col=end_tok.end_col,
                        doctype_arg=first_str
                        if dotted in ("frappe.ui.form.on", "frappe.db.get_value", "frappe.db.set_value")
                        else None,
                        doctype_is_dynamic=(
                            dotted in ("frappe.ui.form.on", "frappe.db.get_value", "frappe.db.set_value")
                            and first_str is None
                        ),
                        field_args=tuple(dict.fromkeys(field_args)),
                        is_incomplete=is_incomplete,
                        callable_arg=callable_arg,
                        passed_kwarg_names=tuple(dict.fromkeys(passed_kwargs)),
                    )
                )

        idx += 1

    return analysis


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
    code: str, line_1based: int, col_0based: int
) -> JSCursorContext | None:
    """Determine Frappe client-script completion context at *(line_1based, col_0based)*."""
    lines = code.splitlines(keepends=True)
    if not (1 <= line_1based <= max(1, len(lines))):
        return None
    upto_lines = lines[: line_1based - 1]
    cur_line = lines[line_1based - 1] if line_1based - 1 < len(lines) else ""
    upto_lines.append(cur_line[:col_0based])
    upto = "".join(upto_lines)
    cur_before = cur_line[:col_0based]

    # 1. frappe.ui.form.on("...
    m = _JS_FORM_ON_CTX_RE.search(cur_before)
    if m:
        return JSCursorContext("form_doctype", None, m.group(2), True)

    # 2. frappe.call / frm.call method completion
    m = _JS_CALL_METHOD_PROP_RE.search(upto[-600:])
    if m:
        analysis = analyze_js(code)
        dt = _find_enclosing_form_doctype(analysis, line_1based, col_0based)
        return JSCursorContext("call_method", dt, m.group(2), True)
    m = _JS_FRM_CALL_STR_RE.search(cur_before)
    if m:
        analysis = analyze_js(code)
        dt = _find_enclosing_form_doctype(analysis, line_1based, col_0based)
        return JSCursorContext("call_method", dt, m.group(2), True)

    # 3. frappe.db.get_value / set_value
    m = _JS_DB_DT_RE.search(cur_before)
    if m:
        return JSCursorContext("db_doctype", None, m.group(2), True)
    m = _JS_DB_FIELD_RE.search(cur_before)
    if m:
        return JSCursorContext("db_field", m.group(2), m.group(4), True)

    analysis = analyze_js(code)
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
            tokens, _ = _tokenize_js(upto)
            depth = 0
            in_body = False
            for t in tokens:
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

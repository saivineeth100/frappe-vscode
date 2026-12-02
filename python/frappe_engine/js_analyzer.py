"""Pure-Python, error-tolerant JavaScript client script scanner for Frappe."""

from __future__ import annotations

from dataclasses import dataclass

from .models import (
    FrappeCallSite,
    JSFileAnalysis,
    JSFormRegistration,
    SyntaxErrorInfo,
)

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

                if dotted == "frappe.ui.form.on" and first_str:
                    analysis.form_handlers.append(
                        JSFormRegistration(
                            doctype=first_str,
                            line=tok.line,
                            col=tok.col,
                            end_line=end_tok.end_line,
                            end_col=end_tok.end_col,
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
                        is_incomplete=is_incomplete,
                    )
                )

        idx += 1

    return analysis

"""Headless Frappe semantic token analyzer for Python, hooks.py, and JS client scripts.

Produces UTF-16-aligned token spans designed to be safely merged on top of
Pylance (Python) and TypeScript/JavaScript language-server semantic tokens.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Literal

import parso.tree

from .dep_inspector import DepInspector
from .js_analyzer import _tokenize_js, analyze_js
from .parso_analyzer import (
    TRACKED_FRAPPE_CALLS,
    _extract_decorators,
    _extract_list_elements,
    _extract_trailer_args,
    _record_import_node,
    _resolve_dotted_name,
    _safe_string_literal,
    get_parso_grammar,
)
from .schema_merger import LIFECYCLE_METHOD_NAMES, SchemaMerger
from .security import FileTooLargeError, SensitivePathError, is_sensitive_path
from .validator import CHILD_DOC_FIELDS, STANDARD_DOC_FIELDS, TREE_DOC_FIELDS

if TYPE_CHECKING:
    from .bench_graph import FrappeEngine

MergeMode = Literal["overlay", "augment", "fallback"]

_DOCTYPE_TAKING_CALLS = frozenset(
    {
        "frappe.get_doc",
        "frappe.new_doc",
        "frappe.get_cached_doc",
        "frappe.get_cached_value",
        "frappe.get_last_doc",
        "frappe.delete_doc",
        "frappe.rename_doc",
        "frappe.db.get_value",
        "frappe.db.get_single_value",
        "frappe.db.set_value",
        "frappe.db.exists",
        "frappe.db.count",
        "frappe.db.delete",
        "frappe.get_all",
        "frappe.get_list",
        "frappe.db.get_all",
        "frappe.db.get_list",
        "frappe.qb.DocType",
    }
)

_HOOK_DOCTYPE_MAP_KEYS = frozenset(
    {
        "doc_events",
        "override_doctype_class",
        "doctype_js",
        "doctype_list_js",
        "doctype_tree_js",
        "doctype_calendar_js",
        "permission_query_conditions",
        "has_permission",
    }
)

_JS_LIFECYCLE_HOOKS = frozenset(
    {
        "setup",
        "onload",
        "onload_post_render",
        "refresh",
        "validate",
        "before_save",
        "after_save",
        "before_submit",
        "on_submit",
        "before_cancel",
        "after_cancel",
    }
)

_JS_FRM_FIELD_CALLEES = frozenset(
    {
        "frm.set_value",
        "frm.set_df_property",
        "frm.toggle_display",
        "frm.toggle_reqd",
        "frm.set_query",
    }
)

_LAYOUT_FIELD_TYPES = frozenset({"Section Break", "Tab Break", "Column Break", "Fold"})


@dataclass(frozen=True)
class SemanticTokenSpan:
    """Single-line semantic token span using 0-based line and UTF-16 character offsets."""

    line: int
    start_char: int
    length: int
    token_type: str
    modifiers: tuple[str, ...] = ()
    merge_mode: MergeMode = "overlay"

    def to_lsp_dict(self) -> dict[str, Any]:
        return {
            "line": self.line,
            "char": self.start_char,
            "length": self.length,
            "type": self.token_type,
            "modifiers": list(self.modifiers),
            "mode": self.merge_mode,
        }


def _py_col_to_utf16(line_text: str, col: int) -> int:
    if col <= 0:
        return 0
    clamped = min(col, len(line_text))
    if line_text.isascii():
        return clamped
    return len(line_text[:clamped].encode("utf-16-le")) // 2


def _to_utf16_span(
    lines: list[str], line_1based: int, py_start_col: int, py_end_col: int
) -> tuple[int, int, int] | None:
    line_idx = line_1based - 1
    if not (0 <= line_idx < len(lines)):
        return None
    line_text = lines[line_idx]
    if py_start_col < 0 or py_end_col <= py_start_col or py_start_col >= len(line_text):
        return None
    u_start = _py_col_to_utf16(line_text, py_start_col)
    u_end = _py_col_to_utf16(line_text, min(py_end_col, len(line_text)))
    length = u_end - u_start
    if length <= 0:
        return None
    return line_idx, u_start, length


def _string_leaf_inner_span(
    node: parso.tree.NodeOrLeaf | None, lines: list[str]
) -> tuple[int, int, int, str] | None:
    """Return (line_0, utf16_start, utf16_len, decoded_value) excluding quotes for single-line strings."""
    if node is None or node.type != "string":
        return None
    if node.start_pos[0] != node.end_pos[0]:
        return None
    raw = getattr(node, "value", "")
    if not raw:
        return None
    # Strip string prefix characters (r, u, R, U); skip byte strings
    prefix_len = 0
    while prefix_len < len(raw) and raw[prefix_len] in "rRuUbBfF":
        if raw[prefix_len] in "bBfF":
            return None
        prefix_len += 1
    rest = raw[prefix_len:]
    quote: str | None = None
    for q in ('"""', "'''", '"', "'"):
        if rest.startswith(q) and rest.endswith(q) and len(rest) >= 2 * len(q):
            quote = q
            break
    if quote is None:
        return None
    decoded = _safe_string_literal(node)
    if not decoded:
        return None
    inner_start_col = node.start_pos[1] + prefix_len + len(quote)
    inner_end_col = node.end_pos[1] - len(quote)
    span = _to_utf16_span(lines, node.start_pos[0], inner_start_col, inner_end_col)
    if span is None:
        return None
    return span[0], span[1], span[2], decoded


def _iter_string_leaves(node: parso.tree.NodeOrLeaf | None) -> list[parso.tree.NodeOrLeaf]:
    """Collect single-line string literal leaves inside a string/list/tuple/set/dict-key node."""
    if node is None:
        return []
    if node.type == "string":
        return [node]
    out: list[parso.tree.NodeOrLeaf] = []
    if node.type == "atom":
        for ch in getattr(node, "children", []):
            out.extend(_iter_string_leaves(ch))
    elif node.type == "testlist_comp":
        for ch in getattr(node, "children", []):
            if ch.type == "string":
                out.append(ch)
    elif node.type == "dictorsetmaker":
        children = getattr(node, "children", [])
        i = 0
        while i < len(children):
            ch = children[i]
            if ch.type == "operator" and ch.value == ":":
                i += 2  # skip dict value expression; keep keys only
                continue
            if ch.type == "string":
                out.append(ch)
            i += 1
    return out


def _iter_filter_field_nodes(
    node: parso.tree.NodeOrLeaf | None,
) -> list[tuple[parso.tree.NodeOrLeaf | None, parso.tree.NodeOrLeaf]]:
    """Extract (doctype_node_or_None, field_string_node) pairs from Frappe filter structures."""
    if node is None or node.type != "atom":
        return []
    ch = getattr(node, "children", [])
    if len(ch) < 3:
        return []
    opener = getattr(ch[0], "value", None)
    if opener == "{":
        return [(None, key_node) for key_node in _iter_string_leaves(ch[1])]
    if opener not in ("[", "("):
        return []

    elems = _extract_list_elements(node)
    if not elems:
        return []

    if any(
        e.type == "atom" and getattr(getattr(e, "children", [None])[0], "value", None) in ("[", "(")
        for e in elems
    ):
        out: list[tuple[parso.tree.NodeOrLeaf | None, parso.tree.NodeOrLeaf]] = []
        for elem in elems:
            out.extend(_iter_filter_field_nodes(elem))
        return out

    if len(elems) == 4 and elems[0].type == "string" and elems[1].type == "string":
        return [(elems[0], elems[1])]
    if len(elems) >= 2 and elems[0].type == "string":
        return [(None, elems[0])]
    return []


def _extract_dict_entries(
    node: parso.tree.NodeOrLeaf | None,
) -> list[tuple[parso.tree.NodeOrLeaf, parso.tree.NodeOrLeaf]]:
    """Return (key_node, value_node) pairs from a Python dict literal atom."""
    if node is None or node.type != "atom":
        return []
    ch = getattr(node, "children", [])
    if len(ch) < 3 or getattr(ch[0], "value", None) != "{":
        return []
    inner = ch[1]
    children = getattr(inner, "children", []) if inner.type == "dictorsetmaker" else []
    entries: list[tuple[parso.tree.NodeOrLeaf, parso.tree.NodeOrLeaf]] = []
    i = 0
    while i + 2 < len(children):
        if children[i + 1].type == "operator" and children[i + 1].value == ":":
            entries.append((children[i], children[i + 2]))
            i += 3
            if i < len(children) and children[i].type == "operator" and children[i].value == ",":
                i += 1
            continue
        i += 1
    return entries


def _extract_list_or_single_strings(node: parso.tree.NodeOrLeaf | None) -> list[parso.tree.NodeOrLeaf]:
    if node is None:
        return []
    if node.type == "string":
        return [node]
    if node.type == "atom":
        return [el for el in _extract_list_elements(node) if el.type == "string"]
    return []


class FrappeSemanticTokenizer:
    """Produces deterministic Frappe semantic tokens for Python, hooks.py, and JS files."""

    def __init__(
        self,
        engine: "FrappeEngine",
        schema_merger: SchemaMerger | None = None,
        dep_inspector: DepInspector | None = None,
    ) -> None:
        self.engine = engine
        self.dep_inspector = dep_inspector or DepInspector(engine)
        self.schema_merger = schema_merger or SchemaMerger(
            engine, dep_inspector=self.dep_inspector
        )
        self._eff_cache: dict[str, Any] = {}
        self._whitelisted_map: dict[str, Any] | None = None

    def _allowed_roots(self) -> tuple[str, ...]:
        disc = self.engine.get_snapshot().discovery
        roots = list(disc.workspace_roots)
        if disc.bench_root:
            roots.append(disc.bench_root)
        roots.extend(disc.app_paths.values())
        return tuple(dict.fromkeys(roots))

    def _get_effective_doctype(self, doctype: str) -> Any:
        if doctype not in self._eff_cache:
            self._eff_cache[doctype] = self.schema_merger.get_effective_doctype(
                doctype, include_child_tables=False
            )
        return self._eff_cache[doctype]

    def _get_whitelisted_map(self) -> dict[str, Any]:
        if self._whitelisted_map is None:
            endpoints = self.engine.get_whitelisted_apis()
            self._whitelisted_map = {ep.dotted_path: ep for ep in endpoints}
        return self._whitelisted_map

    def _classify_field(self, doctype: str, fieldname: str) -> tuple[bool, bool]:
        """Return (is_valid_field, is_custom_field) for *fieldname* on *doctype*."""
        eff = self._get_effective_doctype(doctype)
        if eff is None:
            return False, False
        fobj = eff.fields.get(fieldname)
        if fobj is not None and fobj.fieldtype not in _LAYOUT_FIELD_TYPES:
            return True, bool(fobj.is_custom)
        if fieldname in STANDARD_DOC_FIELDS:
            return True, False
        if eff.istable and fieldname in CHILD_DOC_FIELDS:
            return True, False
        if eff.is_tree and fieldname in TREE_DOC_FIELDS:
            return True, False
        return False, False

    def _classify_endpoint(self, dotted_path: str) -> tuple[bool, tuple[str, ...]]:
        """Return (is_valid_endpoint, modifiers) for a dotted Python path."""
        if "." not in dotted_path:
            return False, ()
        wl = self._get_whitelisted_map().get(dotted_path)
        if wl is not None:
            mods: list[str] = ["frappeWhitelisted"]
            if getattr(wl, "allow_guest", False):
                mods.append("frappeGuest")
            return True, tuple(mods)
        resolved = self.dep_inspector.resolve_symbol(dotted_path)
        if resolved and resolved.get("found"):
            mods = []
            if resolved.get("is_whitelisted"):
                mods.append("frappeWhitelisted")
                if resolved.get("allow_guest"):
                    mods.append("frappeGuest")
            return True, tuple(mods)
        return False, ()

    def tokenize_file(
        self,
        file_path: str,
        *,
        source: str | None = None,
        language_id: str = "",
    ) -> list[SemanticTokenSpan]:
        """Tokenize a file (preferring *source* or live editor buffer; enforcing security boundary)."""
        snap = self.engine.get_snapshot()
        if snap.discovery.mode == "none":
            return []
        
        if file_path and not file_path.startswith("<"):
            allowed = self._allowed_roots()
            if is_sensitive_path(file_path, allowed):
                return []

        code = source
        if code is None:
            try:
                code, _ = self.engine.get_text(file_path)
            except (OSError, SensitivePathError, FileTooLargeError):
                return []

        lang = (language_id or "").lower()
        lower_path = (file_path or "").lower()
        if lang == "python" or (not lang and lower_path.endswith(".py")):
            return self.tokenize_python(code, file_path=file_path)
        if lang in ("javascript", "javascriptreact") or (not lang and lower_path.endswith(".js")):
            return self.tokenize_js(code, file_path=file_path)
        return []

    def tokenize_python(self, code: str, file_path: str = "<memory>") -> list[SemanticTokenSpan]:
        """Extract Frappe semantic token spans from Python source (including hooks.py)."""
        if not code:
            return []
        snap = self.engine.get_snapshot()
        py_ver = snap.discovery.python_version
        grammar = get_parso_grammar(py_ver)
        tree = grammar.parse(code, error_recovery=True)
        lines = code.splitlines()

        imports: dict[str, str] = {}
        spans: list[SemanticTokenSpan] = []
        is_hooks_file = os.path.basename(file_path).lower() == "hooks.py"

        def _emit_doctype_node(node: parso.tree.NodeOrLeaf | None) -> str | None:
            info = _string_leaf_inner_span(node, lines)
            if info is None:
                return None
            line_0, start_u16, length_u16, dt_name = info
            if self._get_effective_doctype(dt_name) is not None:
                spans.append(
                    SemanticTokenSpan(
                        line=line_0,
                        start_char=start_u16,
                        length=length_u16,
                        token_type="frappeDocType",
                        merge_mode="overlay",
                    )
                )
                return dt_name
            return None

        def _emit_field_node(doctype: str, node: parso.tree.NodeOrLeaf | None) -> None:
            info = _string_leaf_inner_span(node, lines)
            if info is None:
                return
            line_0, start_u16, length_u16, fname = info
            is_valid, is_custom = self._classify_field(doctype, fname)
            if is_valid:
                spans.append(
                    SemanticTokenSpan(
                        line=line_0,
                        start_char=start_u16,
                        length=length_u16,
                        token_type="frappeField",
                        modifiers=("frappeCustom",) if is_custom else (),
                        merge_mode="overlay",
                    )
                )

        def _emit_endpoint_node(
            node: parso.tree.NodeOrLeaf | None,
            *,
            token_type: str = "frappeEndpoint",
        ) -> None:
            info = _string_leaf_inner_span(node, lines)
            if info is None:
                return
            line_0, start_u16, length_u16, dotted = info
            ok, mods = self._classify_endpoint(dotted)
            if ok:
                spans.append(
                    SemanticTokenSpan(
                        line=line_0,
                        start_char=start_u16,
                        length=length_u16,
                        token_type=token_type,
                        modifiers=mods,
                        merge_mode="overlay",
                    )
                )

        def _handle_hooks_assignment(stmt: parso.tree.NodeOrLeaf) -> None:
            children = getattr(stmt, "children", [])
            if len(children) < 3 or children[0].type != "name" or getattr(children[1], "value", None) != "=":
                return
            hook_name = children[0].value
            rhs = children[2]
            if hook_name in _HOOK_DOCTYPE_MAP_KEYS:
                for k_node, v_node in _extract_dict_entries(rhs):
                    _emit_doctype_node(k_node)
                    if hook_name == "doc_events":
                        for ev_node, target_val in _extract_dict_entries(v_node):
                            ev_info = _string_leaf_inner_span(ev_node, lines)
                            if ev_info is not None and ev_info[3] in LIFECYCLE_METHOD_NAMES:
                                spans.append(
                                    SemanticTokenSpan(
                                        line=ev_info[0],
                                        start_char=ev_info[1],
                                        length=ev_info[2],
                                        token_type="frappeHook",
                                        merge_mode="overlay",
                                    )
                                )
                            for target_str in _extract_list_or_single_strings(target_val):
                                _emit_endpoint_node(target_str)
                    elif hook_name == "override_doctype_class":
                        _emit_endpoint_node(v_node, token_type="class")
                    elif hook_name in ("permission_query_conditions", "has_permission"):
                        _emit_endpoint_node(v_node)
            elif hook_name == "override_whitelisted_methods":
                for k_node, v_node in _extract_dict_entries(rhs):
                    _emit_endpoint_node(k_node)
                    _emit_endpoint_node(v_node)

        def _handle_call(atom_expr: parso.tree.NodeOrLeaf) -> None:
            children = getattr(atom_expr, "children", [])
            if len(children) < 2 or children[0].type != "name":
                return
            name_parts = [children[0].value]
            call_trailer = None
            for ch in children[1:]:
                if ch.type == "trailer" and getattr(ch, "children", None):
                    first_tok = getattr(ch.children[0], "value", None)
                    if first_tok == "." and len(ch.children) >= 2 and ch.children[1].type == "name":
                        name_parts.append(ch.children[1].value)
                        continue
                    if first_tok == "(":
                        call_trailer = ch
                        break
                break
            if call_trailer is None:
                return
            canonical = _resolve_dotted_name(name_parts, imports)
            if canonical not in TRACKED_FRAPPE_CALLS:
                return
            pos_args, kwargs, _ = _extract_trailer_args(call_trailer)

            if canonical in ("frappe.call", "frappe.enqueue"):
                target_node = kwargs.get("method") or (pos_args[0] if pos_args else None)
                _emit_endpoint_node(target_node)
                return

            if canonical not in _DOCTYPE_TAKING_CALLS:
                return

            dt_node = kwargs.get("doctype") or (pos_args[0] if pos_args else None)
            dt_name = _emit_doctype_node(dt_node)
            if not dt_name:
                return

            if "fields" in kwargs:
                for fnode in _iter_string_leaves(kwargs["fields"]):
                    _emit_field_node(dt_name, fnode)

            if "filters" in kwargs:
                for dt_ov_node, fnode in _iter_filter_field_nodes(kwargs["filters"]):
                    target_dt = _emit_doctype_node(dt_ov_node) if dt_ov_node is not None else dt_name
                    if target_dt:
                        _emit_field_node(target_dt, fnode)

            if canonical == "frappe.db.get_single_value":
                field_node = kwargs.get("field") or (pos_args[1] if len(pos_args) >= 2 else None)
                for fnode in _iter_string_leaves(field_node):
                    _emit_field_node(dt_name, fnode)
            elif canonical in ("frappe.db.get_value", "frappe.db.set_value", "frappe.get_cached_value"):
                if "fieldname" in kwargs:
                    for fnode in _iter_string_leaves(kwargs["fieldname"]):
                        _emit_field_node(dt_name, fnode)
                elif len(pos_args) >= 3:
                    for fnode in _iter_string_leaves(pos_args[2]):
                        _emit_field_node(dt_name, fnode)
                if len(pos_args) >= 2 and pos_args[1].type == "atom":
                    for dt_ov_node, fnode in _iter_filter_field_nodes(pos_args[1]):
                        target_dt = _emit_doctype_node(dt_ov_node) if dt_ov_node is not None else dt_name
                        if target_dt:
                            _emit_field_node(target_dt, fnode)

        def _visit(node: parso.tree.NodeOrLeaf, *, is_module_level: bool = True) -> None:
            ntype = node.type
            if ntype in ("import_name", "import_from"):
                _record_import_node(node, imports)
                return
            if is_hooks_file and is_module_level and ntype == "expr_stmt":
                _handle_hooks_assignment(node)
            if ntype == "atom_expr":
                _handle_call(node)
            if ntype == "funcdef":
                _, is_wl, allow_guest = _extract_decorators(node, imports)
                name_leaf = getattr(node, "name", None)
                if is_wl and name_leaf is not None and name_leaf.start_pos[0] == name_leaf.end_pos[0]:
                    span = _to_utf16_span(
                        lines,
                        name_leaf.start_pos[0],
                        name_leaf.start_pos[1],
                        name_leaf.end_pos[1],
                    )
                    if span is not None:
                        mods: list[str] = ["declaration", "frappeWhitelisted"]
                        if allow_guest:
                            mods.append("frappeGuest")
                        spans.append(
                            SemanticTokenSpan(
                                line=span[0],
                                start_char=span[1],
                                length=span[2],
                                token_type="function",
                                modifiers=tuple(mods),
                                merge_mode="augment",
                            )
                        )
            next_mod = is_module_level and ntype not in ("classdef", "funcdef")
            for ch in getattr(node, "children", []):
                _visit(ch, is_module_level=next_mod)

        _visit(tree, is_module_level=True)
        return _dedupe_and_sort(spans)

    def tokenize_js(self, code: str, file_path: str = "<memory>") -> list[SemanticTokenSpan]:
        """Extract Frappe semantic token spans from JavaScript client scripts."""
        if not code:
            return []
        lines = code.splitlines()
        tokens, _ = _tokenize_js(code)
        analysis = analyze_js(code, file_path=file_path)
        spans: list[SemanticTokenSpan] = []

        def _string_tok_span(tok: Any) -> tuple[int, int, int] | None:
            if tok.kind != "string" or tok.line != tok.end_line:
                return None
            line_idx = tok.line - 1
            if not (0 <= line_idx < len(lines)):
                return None
            line_text = lines[line_idx]
            if tok.col >= len(line_text) or line_text[tok.col] not in ("'", '"'):
                return None
            # Single-line quoted string: exclude opening and closing quotes
            inner_start = tok.col + 1
            inner_end = tok.end_col - 1 if tok.end_col <= len(line_text) and line_text[tok.end_col - 1] == line_text[tok.col] else tok.end_col
            return _to_utf16_span(lines, tok.line, inner_start, inner_end)

        def _emit_js_doctype(tok: Any) -> str | None:
            span = _string_tok_span(tok)
            if span is None:
                return None
            if self._get_effective_doctype(tok.value) is not None:
                spans.append(
                    SemanticTokenSpan(
                        line=span[0],
                        start_char=span[1],
                        length=span[2],
                        token_type="frappeDocType",
                        merge_mode="overlay",
                    )
                )
                return tok.value
            return None

        def _emit_js_field(doctype: str, tok: Any) -> None:
            span = _string_tok_span(tok)
            if span is None:
                return
            is_valid, is_custom = self._classify_field(doctype, tok.value)
            if is_valid:
                spans.append(
                    SemanticTokenSpan(
                        line=span[0],
                        start_char=span[1],
                        length=span[2],
                        token_type="frappeField",
                        modifiers=("frappeCustom",) if is_custom else (),
                        merge_mode="overlay",
                    )
                )

        def _emit_js_endpoint(tok: Any, enclosing_dt: str | None) -> None:
            span = _string_tok_span(tok)
            if span is None:
                return
            if "." in tok.value:
                ok, mods = self._classify_endpoint(tok.value)
                if ok:
                    spans.append(
                        SemanticTokenSpan(
                            line=span[0],
                            start_char=span[1],
                            length=span[2],
                            token_type="frappeEndpoint",
                            modifiers=mods,
                            merge_mode="overlay",
                        )
                    )
                return
            if enclosing_dt:
                eff = self._get_effective_doctype(enclosing_dt)
                if eff is not None:
                    for m in eff.controller_methods:
                        if m.get("name") == tok.value:
                            mods_list: list[str] = []
                            if m.get("whitelisted"):
                                mods_list.append("frappeWhitelisted")
                                if m.get("allow_guest"):
                                    mods_list.append("frappeGuest")
                            spans.append(
                                SemanticTokenSpan(
                                    line=span[0],
                                    start_char=span[1],
                                    length=span[2],
                                    token_type="frappeEndpoint",
                                    modifiers=tuple(mods_list),
                                    merge_mode="overlay",
                                )
                            )
                            return

        def _enclosing_doctype(line_1based: int, col_0based: int) -> str | None:
            pos = (line_1based, col_0based)
            best = None
            for reg in analysis.form_handlers:
                if (reg.line, reg.col) <= pos <= (reg.end_line, reg.end_col):
                    best = reg.doctype
            if best:
                return best
            if len(analysis.form_handlers) == 1:
                return analysis.form_handlers[0].doctype
            return None

        total = len(tokens)
        idx = 0
        while idx < total:
            tok = tokens[idx]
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
                if cur + 1 < total and tokens[cur + 1].kind == "punct" and tokens[cur + 1].value == "(":
                    open_idx = cur + 1
                    depth = 0
                    scan = open_idx
                    while scan < total:
                        if tokens[scan].kind == "punct":
                            if tokens[scan].value == "(":
                                depth += 1
                            elif tokens[scan].value == ")":
                                depth -= 1
                                if depth == 0:
                                    break
                        scan += 1

                    if dotted == "frappe.ui.form.on":
                        if open_idx + 1 < scan and tokens[open_idx + 1].kind == "string":
                            dt_name = _emit_js_doctype(tokens[open_idx + 1])
                            if dt_name:
                                # Highlight top-level handler keys in the { ... } body
                                b_depth = 0
                                k = open_idx + 2
                                while k < scan:
                                    tk = tokens[k]
                                    if tk.kind == "punct" and tk.value == "{":
                                        b_depth += 1
                                    elif tk.kind == "punct" and tk.value == "}":
                                        b_depth = max(0, b_depth - 1)
                                    elif b_depth == 1 and tk.kind == "ident":
                                        nxt = tokens[k + 1] if k + 1 < scan else None
                                        prev = tokens[k - 1] if k > 0 else None
                                        is_obj_key = (
                                            prev is not None
                                            and prev.kind == "punct"
                                            and prev.value in ("{", ",")
                                            and nxt is not None
                                            and nxt.kind == "punct"
                                            and nxt.value in ("(", ":")
                                        )
                                        if is_obj_key:
                                            key_span = _to_utf16_span(lines, tk.line, tk.col, tk.end_col)
                                            if key_span is not None:
                                                if tk.value in _JS_LIFECYCLE_HOOKS:
                                                    spans.append(
                                                        SemanticTokenSpan(
                                                            line=key_span[0],
                                                            start_char=key_span[1],
                                                            length=key_span[2],
                                                            token_type="frappeHook",
                                                            merge_mode="overlay",
                                                        )
                                                    )
                                                else:
                                                    is_valid, is_custom = self._classify_field(dt_name, tk.value)
                                                    if is_valid:
                                                        spans.append(
                                                            SemanticTokenSpan(
                                                                line=key_span[0],
                                                                start_char=key_span[1],
                                                                length=key_span[2],
                                                                token_type="frappeField",
                                                                modifiers=("frappeCustom",) if is_custom else (),
                                                                merge_mode="overlay",
                                                            )
                                                        )
                                    k += 1
                    elif dotted in ("frappe.db.get_value", "frappe.db.set_value"):
                        if open_idx + 1 < scan and tokens[open_idx + 1].kind == "string":
                            dt_name = _emit_js_doctype(tokens[open_idx + 1])
                            if dt_name:
                                # Find 3rd top-level argument inside (...)
                                arg_idx = 0
                                nested = 0
                                arg_start = open_idx + 1
                                for s_i in range(open_idx + 1, scan):
                                    st = tokens[s_i]
                                    if st.kind == "punct":
                                        if st.value in ("(", "[", "{"):
                                            nested += 1
                                        elif st.value in (")", "]", "}"):
                                            nested = max(0, nested - 1)
                                        elif st.value == "," and nested == 0:
                                            arg_idx += 1
                                            arg_start = s_i + 1
                                            if arg_idx == 2:
                                                break
                                if arg_idx == 2 and arg_start < scan:
                                    if tokens[arg_start].kind == "string":
                                        _emit_js_field(dt_name, tokens[arg_start])
                                    elif tokens[arg_start].kind == "punct" and tokens[arg_start].value == "[":
                                        arr_i = arg_start + 1
                                        while arr_i < scan and not (
                                            tokens[arr_i].kind == "punct" and tokens[arr_i].value == "]"
                                        ):
                                            if tokens[arr_i].kind == "string":
                                                _emit_js_field(dt_name, tokens[arr_i])
                                            arr_i += 1
                    elif dotted in _JS_FRM_FIELD_CALLEES:
                        enclosing_dt = _enclosing_doctype(tok.line, tok.col)
                        if enclosing_dt and open_idx + 1 < scan and tokens[open_idx + 1].kind == "string":
                            _emit_js_field(enclosing_dt, tokens[open_idx + 1])
                    elif dotted in ("frappe.call", "frm.call"):
                        enclosing_dt = _enclosing_doctype(tok.line, tok.col)
                        if open_idx + 1 < scan and tokens[open_idx + 1].kind == "string":
                            _emit_js_endpoint(tokens[open_idx + 1], enclosing_dt)
                        else:
                            for s_i in range(open_idx + 1, scan - 2):
                                if (
                                    tokens[s_i].kind in ("ident", "string")
                                    and tokens[s_i].value == "method"
                                    and tokens[s_i + 1].kind == "punct"
                                    and tokens[s_i + 1].value == ":"
                                    and tokens[s_i + 2].kind == "string"
                                ):
                                    _emit_js_endpoint(tokens[s_i + 2], enclosing_dt)
                                    break
            idx += 1

        return _dedupe_and_sort(spans)


def _dedupe_and_sort(spans: list[SemanticTokenSpan]) -> list[SemanticTokenSpan]:
    seen: set[tuple[int, int, int, str, tuple[str, ...], str]] = set()
    unique: list[SemanticTokenSpan] = []
    for sp in spans:
        if sp.length <= 0 or sp.line < 0 or sp.start_char < 0:
            continue
        key = (sp.line, sp.start_char, sp.length, sp.token_type, sp.modifiers, sp.merge_mode)
        if key not in seen:
            seen.add(key)
            unique.append(sp)
    unique.sort(key=lambda s: (s.line, s.start_char, s.length))
    return unique

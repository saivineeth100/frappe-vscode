"""Headless Frappe semantic token analyzer for Python, hooks.py, and JS client scripts.

Produces UTF-16-aligned token spans designed to be safely merged on top of
Pylance (Python) and TypeScript/JavaScript language-server semantic tokens.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Literal

import parso.tree

from .dep_inspector import DepInspector
from .js_analyzer import scan_js
from .parso_analyzer import (
    _extract_decorators,
    _extract_list_elements,
    _extract_trailer_args,
    call_parts,
    dict_entries,
    doctype_node,
    document_type,
    filter_nodes,
    string_nodes,
    _safe_string_literal,
)
from .python_source import dotted_head, python_source
from .registry import (
    ArgRole,
    CHILD_DOC_FIELDS,
    HookShape,
    LAYOUT_FIELD_TYPES,
    STANDARD_DOC_FIELDS,
    TREE_DOC_FIELDS,
)
from .schema_merger import SchemaMerger
from .security import FileTooLargeError, SensitivePathError, is_sensitive_path

if TYPE_CHECKING:
    from .bench_graph import FrappeEngine

MergeMode = Literal["overlay", "augment", "fallback"]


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


def _modifiers(whitelisted: bool, guest: bool) -> tuple[str, ...]:
    if not whitelisted:
        return ()
    return ("frappeWhitelisted", "frappeGuest") if guest else ("frappeWhitelisted",)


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
        self._symbols: dict[str, dict[str, Any]] = {}

    def _get_effective_doctype(self, doctype: str):
        return self.schema_merger.get_effective_doctype(
            doctype, include_child_tables=False, include_behavior=False
        )

    def _child_doctype(self, doctype: str, field: str) -> str | None:
        eff = self._get_effective_doctype(doctype)
        child = eff.fields.get(field) if eff else None
        if child and child.fieldtype in ("Table", "Table MultiSelect") and child.options:
            return child.options
        return None

    def _classify_field(self, doctype: str, fieldname: str) -> tuple[bool, bool]:
        """Return (is_valid_field, is_custom_field) for *fieldname* on *doctype*."""
        eff = self._get_effective_doctype(doctype)
        if eff is None:
            return False, False
        fobj = eff.fields.get(fieldname)
        if fobj is not None and fobj.fieldtype not in LAYOUT_FIELD_TYPES:
            return True, bool(fobj.is_custom)
        if fieldname in STANDARD_DOC_FIELDS:
            return True, False
        if eff.istable and fieldname in CHILD_DOC_FIELDS:
            return True, False
        if eff.is_tree and fieldname in TREE_DOC_FIELDS:
            return True, False
        return False, False

    def _classify_endpoint(self, dotted_path: str, *, want_class: bool = False,
                           require_whitelist: bool = False) -> tuple[bool, tuple[str, ...]]:
        if "." not in dotted_path or not all(part.isidentifier() for part in dotted_path.split(".")):
            return False, ()
        if dotted_path not in self._symbols:
            self._symbols[dotted_path] = self.dep_inspector.resolve_symbol(dotted_path)
        symbol = self._symbols[dotted_path]
        kinds = ("class",) if want_class else ("function", "method")
        if not symbol.get("found") or symbol.get("kind") not in kinds:
            return False, ()
        mods = _modifiers(symbol.get("is_whitelisted", False), symbol.get("allow_guest", False))
        return bool(mods or not require_whitelist), mods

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
            allowed = self.engine.allowed_roots(snap.discovery)
            if is_sensitive_path(file_path, allowed):
                return []

        code = source
        if code is None:
            try:
                code, _ = self.engine.get_text(file_path)
            except (OSError, SensitivePathError, FileTooLargeError):
                return []

        if len(code) > 2_000_000 or (len(code) > 500_000 and len(code.encode("utf-8")) > 2_000_000):
            return []
        lang = (language_id or "").lower()
        lower_path = (file_path or "").lower()
        if lang == "python" or (not lang and lower_path.endswith(".py")):
            return self.tokenize_python(code, file_path=file_path)
        if lang in ("javascript", "javascriptreact") or (not lang and lower_path.endswith((".js", ".jsx"))):
            if len(code) > 100_000 or (len(code) > 50_000 and _py_col_to_utf16(code, len(code)) > 100_000):
                return []
            return self.tokenize_js(code, file_path=file_path)
        return []

    def tokenize_python(self, code: str, file_path: str = "<memory>") -> list[SemanticTokenSpan]:
        """Extract Frappe semantic token spans from Python source (including hooks.py)."""
        if not code:
            return []
        snap = self.engine.get_snapshot()
        reg = self.engine.get_registry()
        py_ver = snap.discovery.python_version
        self._symbols.clear()
        source = python_source(code, py_ver)
        tree, bindings = source.tree, source.bindings
        lines = code.splitlines()
        spans: list[SemanticTokenSpan] = []
        is_hooks_file = os.path.basename(file_path).lower() == "hooks.py"

        def emit(span, kind: str, modifiers=(), mode: MergeMode = "overlay"):
            if span:
                spans.append(SemanticTokenSpan(*span[:3], kind, modifiers, mode))

        def literal(node):
            return _string_leaf_inner_span(bindings.value(node), lines)

        def _emit_doctype_node(node):
            info = literal(node)
            if info and self.engine.get_doctype(info[3]) is not None:
                emit(info, "frappeDocType")
                return info[3]
            return None

        def field_at(doctype, name, span):
            valid, custom = self._classify_field(doctype, name)
            if valid:
                emit(span, "frappeField", ("frappeCustom",) if custom else ())

        def _emit_field_node(doctype, node, *, expression=False):
            info = literal(node)
            if not info:
                return
            line, start, size, name = info
            if not expression or name.isidentifier():
                field_at(doctype, name, info)
                return
            # Only map simple source-aligned identifiers, never SQL expressions or escapes.
            if _py_col_to_utf16(name, len(name)) != size:
                return
            for match in re.finditer(r"(?:^|,)\s*(\w+)(?:\.(\w+))?(?:\s+(?:asc|desc|as\s+\w+))?\s*(?=,|$)", name, re.I):
                target = doctype
                for group in (1, 2):
                    part = match.group(group)
                    if not part or not target:
                        break
                    field_at(target, part, (line, start + _py_col_to_utf16(name, match.start(group)),
                                            _py_col_to_utf16(part, len(part))))
                    target = self._child_doctype(target, part)

        def _emit_endpoint_node(node, *, token_type="frappeEndpoint", require_whitelist=False):
            info = literal(node)
            if info:
                ok, mods = self._classify_endpoint(info[3], want_class=token_type == "class",
                                                   require_whitelist=require_whitelist)
                if ok:
                    emit(info, token_type, mods)

        def strings(node):
            return string_nodes(node, bindings)

        def entries(node):
            return dict_entries(bindings.value(node))

        def _handle_hooks_assignment(stmt: parso.tree.NodeOrLeaf) -> None:
            children = getattr(stmt, "children", [])
            if len(children) < 3 or children[0].type != "name" or getattr(children[1], "value", None) != "=":
                return
            hook_name = children[0].value
            rhs = children[2]
            hook_spec = reg.hooks.get(hook_name)
            if hook_spec is None:
                return
            shape = hook_spec.shape
            if shape == HookShape.DOC_EVENTS:
                for k_node, v_node in entries(rhs):
                    _emit_doctype_node(k_node)
                    for ev_node, target_val in entries(v_node):
                        ev_info = _string_leaf_inner_span(ev_node, lines)
                        if ev_info is not None and ev_info[3] in reg.doc_event_names:
                            spans.append(
                                SemanticTokenSpan(
                                    line=ev_info[0],
                                    start_char=ev_info[1],
                                    length=ev_info[2],
                                    token_type="frappeHook",
                                    merge_mode="overlay",
                                )
                            )
                        for target_str in strings(target_val):
                            _emit_endpoint_node(target_str)
            elif shape == HookShape.DOCTYPE_CLASS_MAP:
                for k_node, v_node in entries(rhs):
                    _emit_doctype_node(k_node)
                    for target in strings(v_node):
                        _emit_endpoint_node(target, token_type="class")
            elif shape == HookShape.DOCTYPE_CALLABLE_MAP:
                for k_node, v_node in entries(rhs):
                    _emit_doctype_node(k_node)
                    for target_str in strings(v_node):
                        _emit_endpoint_node(target_str)
            elif shape == HookShape.DOCTYPE_ASSET_MAP:
                for k_node, _v_node in entries(rhs):
                    _emit_doctype_node(k_node)
            elif shape == HookShape.WHITELISTED_OVERRIDE_MAP:
                for k_node, v_node in entries(rhs):
                    _emit_endpoint_node(k_node)
                    _emit_endpoint_node(v_node)
            elif shape == HookShape.SCHEDULER_EVENTS:
                for freq_node, targets_node in entries(rhs):
                    freq_info = _string_leaf_inner_span(freq_node, lines)
                    if freq_info is not None and freq_info[3] in reg.scheduler_event_names:
                        spans.append(
                            SemanticTokenSpan(
                                line=freq_info[0],
                                start_char=freq_info[1],
                                length=freq_info[2],
                                token_type="frappeHook",
                                merge_mode="overlay",
                            )
                        )
                    if freq_info is not None and freq_info[3] == "cron":
                        for _cron_k, cron_val in entries(targets_node):
                            for target_str in strings(cron_val):
                                _emit_endpoint_node(target_str)
                    else:
                        for target_str in strings(targets_node):
                            _emit_endpoint_node(target_str)
            elif shape == HookShape.CALLABLE:
                for target_str in strings(rhs):
                    _emit_endpoint_node(target_str)
            elif shape == HookShape.FIXTURES:
                for item in _extract_list_elements(bindings.value(rhs)):
                    item = bindings.value(item)
                    dt = _emit_doctype_node(item)
                    pairs = entries(item)
                    for key, val in pairs:
                        if _safe_string_literal(key) in ("dt", "doctype"):
                            dt = _emit_doctype_node(val)
                    if dt:
                        for key, val in pairs:
                            if _safe_string_literal(key) == "filters":
                                for _, field in filter_nodes(val, bindings):
                                    _emit_field_node(dt, field)
            elif shape == HookShape.DOCTYPE_LIST:
                for dt_node in strings(rhs):
                    _emit_doctype_node(dt_node)

        controller_dt = None
        if "class " in code and not file_path.startswith("<"):
            from .models import scrub
            from .security import normalize_path
            path = normalize_path(file_path)
            meta = snap.file_index.get(path)
            base = os.path.splitext(os.path.basename(path))[0]
            candidate = self.engine.get_doctype(base.replace("_", " "))
            if candidate and normalize_path(os.path.join(candidate.dir_path, scrub(candidate.name) + ".py")) == path:
                controller_dt = candidate.name
            elif meta and "self." in code:
                matches = self.schema_merger.get_controller_doctype_map().get(path, [])
                if len(matches) == 1:
                    controller_dt = matches[0]

        def receiver_type(head):
            value = bindings.value(head)
            if getattr(value, "type", None) == "param" and value.name.value == "self":
                return controller_dt
            if getattr(value, "type", None) == "for_stmt":
                iterable = value.children[3]
                parsed = dotted_head(iterable)
                if parsed and len(parsed[0]) == 2 and not parsed[1]:
                    parent = receiver_type(iterable.children[0])
                    return self._child_doctype(parent, parsed[0][1]) if parent else None
                return document_type(iterable, bindings, registry=reg)
            return document_type(value, bindings, registry=reg)

        def _handle_call(expr):
            call = call_parts(expr, bindings)
            spec = reg.py_methods.get(call[0]) if call else None
            if spec is None:
                parsed = dotted_head(expr)
                if not parsed or len(parsed[0]) < 2:
                    return
                dt = receiver_type(expr.children[0])
                if not dt:
                    return
                attr = expr.children[1].children[1]
                if not call or len(parsed[0]) > 2:
                    field_at(dt, attr.value, _to_utf16_span(lines, *attr.start_pos, attr.end_pos[1]))
                else:
                    doc_spec = reg.doc_methods.get(attr.value)
                    if doc_spec is not None and doc_spec.args:
                        pos_args, kw_args, _ = _extract_trailer_args(call[1])
                        table_field_name: str | None = None
                        for d_arg in doc_spec.args:
                            node = d_arg.resolve_node(pos_args, kw_args)
                            if node is None:
                                continue
                            if d_arg.role in (ArgRole.FIELD, ArgRole.FIELDS, ArgRole.TABLE_FIELD, ArgRole.FIELD_VALUE_MAP):
                                if d_arg.role == ArgRole.TABLE_FIELD:
                                    table_field_name = _safe_string_literal(bindings.value(node))
                                for field in strings(node):
                                    _emit_field_node(dt, field)
                            elif d_arg.role == ArgRole.CHILD_ROW_DICT and table_field_name:
                                child = self._child_doctype(dt, table_field_name)
                                if child:
                                    for key, _ in entries(node):
                                        _emit_field_node(child, key)
                            elif d_arg.role == ArgRole.FILTERS:
                                for override, field in filter_nodes(node, bindings):
                                    target = _emit_doctype_node(override) if override else dt
                                    if target:
                                        _emit_field_node(target, field)
                return
            pos, kwargs, _ = _extract_trailer_args(call[1])
            if spec.has_role(ArgRole.CALLABLE):
                _emit_endpoint_node(spec.resolve_role_node(ArgRole.CALLABLE, pos, kwargs),
                                    require_whitelist=spec.require_whitelist)
            if spec.has_role(ArgRole.HOOK_NAME):
                info = literal(spec.resolve_role_node(ArgRole.HOOK_NAME, pos, kwargs))
                if info and (info[3] in reg.hooks or info[3] in snap.discovered_hooks):
                    emit(info, "frappeHook")
            if not spec.has_doctype_role():
                return
            dt = _emit_doctype_node(doctype_node(spec, pos, kwargs, bindings))
            if not dt:
                return
            if spec.allows_dict_doc:
                for key, _ in entries(spec.resolve_role_node(ArgRole.DOCTYPE, pos, kwargs)):
                    if _safe_string_literal(key) != "doctype":
                        _emit_field_node(dt, key)
            for arg in spec.args:
                node = arg.resolve_node(pos, kwargs)
                if arg.role in (ArgRole.FIELD, ArgRole.FIELDS, ArgRole.ORDER, ArgRole.TABLE_FIELD, ArgRole.FIELD_VALUE_MAP):
                    for field in strings(node):
                        _emit_field_node(dt, field, expression=arg.role in (ArgRole.FIELDS, ArgRole.ORDER))
                elif arg.role == ArgRole.FILTERS:
                    for override, field in filter_nodes(node, bindings):
                        target = _emit_doctype_node(override) if override else dt
                        if target:
                            _emit_field_node(target, field)

        def _visit(node: parso.tree.NodeOrLeaf, *, is_module_level: bool = True) -> None:
            ntype = node.type
            if ntype in ("import_name", "import_from"):
                return
            if is_hooks_file and is_module_level and ntype == "expr_stmt":
                _handle_hooks_assignment(node)
            if ntype == "atom_expr":
                _handle_call(node)
            if ntype == "funcdef":
                _, is_wl, allow_guest = _extract_decorators(node, bindings)
                name_leaf = getattr(node, "name", None)
                if controller_dt and name_leaf and name_leaf.value in reg.lifecycle_method_names and node.parent.parent.type == "classdef":
                    emit(_to_utf16_span(lines, *name_leaf.start_pos, name_leaf.end_pos[1]), "frappeHook")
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
        """Classify references from the same scanner used for completion and validation."""
        self._symbols.clear()
        reg = self.engine.get_registry()
        lines = code.splitlines()
        spans = []
        scan = scan_js(code, file_path, registry=reg)
        for ref in scan.references:
            tok, dt = ref.token, ref.doctype
            if tok.line != tok.end_line or not 1 <= tok.line <= len(lines):
                continue
            start, end = tok.col, tok.end_col
            if tok.kind == "string":
                line = lines[tok.line - 1]
                if end > len(line) or end - start < 2 or line[start] not in ("'", '"') or line[start] != line[end-1]:
                    continue
                start += 1
                end -= 1
            span = _to_utf16_span(lines, tok.line, start, end)
            if not span:
                continue
            name = tok.value
            mods = ()
            if ref.role == "doctype":
                if not self.engine.get_doctype(name):
                    continue
                kind = "frappeDocType"
            elif ref.role in ("method", "rpc"):
                if ref.role == "method" and dt and "." not in name:
                    eff = self.schema_merger.get_effective_doctype(dt, include_child_tables=False)
                    if not eff:
                        continue
                    method = next((m for m in [*reversed(eff.override_methods), *eff.controller_methods]
                                   if m["name"] == name), None)
                    if not method or not method.get("whitelisted"):
                        continue
                    mods = _modifiers(True, method.get("allow_guest", False))
                else:
                    found, mods = self._classify_endpoint(name, require_whitelist=True)
                    if not found:
                        continue
                kind = "frappeEndpoint"
            elif dt and self.engine.get_doctype(dt):
                if ref.role == "handler" and name in reg.js_lifecycle_hook_names:
                    kind = "frappeHook"
                else:
                    target = self._child_doctype(dt, ref.table) if ref.table else dt
                    if not target:
                        continue
                    valid, custom = self._classify_field(target, name)
                    if not valid:
                        if ref.role != "handler":
                            continue
                        match = re.fullmatch(r"(?:before_(\w+)_remove|(\w+)_(?:add|remove|move|on_form_rendered))", name)
                        if not match:
                            continue
                        field = match[1] or match[2]
                        parents = {reg.doctype for reg in scan.analysis.form_handlers}
                        if not any(self._child_doctype(parent, field) == dt for parent in parents):
                            continue
                        kind = "frappeHook"
                    else:
                        kind = "frappeField"
                        mods = ("frappeCustom",) if custom else ()
            else:
                continue
            spans.append(SemanticTokenSpan(*span, kind, mods))
        return _dedupe_and_sort(spans)


def _dedupe_and_sort(spans: list[SemanticTokenSpan]) -> list[SemanticTokenSpan]:
    return sorted(dict.fromkeys(spans), key=lambda sp: (sp.line, sp.start_char, sp.length))

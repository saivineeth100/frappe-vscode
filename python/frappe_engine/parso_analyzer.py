"""Error-tolerant single-pass Python CST analyzer powered by parso."""

from __future__ import annotations

import ast
from dataclasses import dataclass
import re
from typing import Any

import parso
import parso.tree

from .models import (
    ClassSymbol,
    FrappeCallSite,
    FunctionSymbol,
    ParamInfo,
    PythonFileAnalysis,
    SyntaxErrorInfo,
)

TRACKED_FRAPPE_CALLS = frozenset(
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
        "frappe.call",
        "frappe.enqueue",
        "frappe.db.sql",
        "frappe.db.commit",
    }
)


@dataclass(frozen=True)
class CursorCallContext:
    """Call context at a cursor position for error-tolerant LSP completions."""

    callee: str
    arg_index: int  # 1-based positional index (or active arg slot)
    active_kwarg: str | None
    doctype_arg: str | None
    prefix: str
    within_string: bool
    in_fields_list: bool = False
    existing_fields: tuple[str, ...] = ()


@dataclass(frozen=True)
class AttributeCursorContext:
    """Attribute access context (<var>.<prefix>) with statically inferred DocType."""

    var_name: str
    doctype: str
    prefix: str
    is_child_row: bool = False


def get_parso_grammar(py_version: tuple[int, int] = (3, 12)):
    """Load matching parso grammar with graceful fallback."""
    try:
        return parso.load_grammar(version=f"{py_version[0]}.{py_version[1]}")
    except NotImplementedError:
        return parso.load_grammar()


def _node_has_error(node: parso.tree.NodeOrLeaf) -> bool:
    if node.type in ("error_node", "error_leaf"):
        return True
    children = getattr(node, "children", None)
    if not children:
        return False
    return any(_node_has_error(c) for c in children)


def _safe_string_literal(node: parso.tree.NodeOrLeaf | None) -> str | None:
    if node is None:
        return None
    if node.type == "string":
        try:
            val = ast.literal_eval(node.value)
            return val if isinstance(val, str) else None
        except Exception:  # pylint: disable=broad-except
            raw = node.value
            for q in ('"""', "'''", '"', "'"):
                if raw.startswith(q):
                    body = raw[len(q) :]
                    if body.endswith(q) and len(body) >= len(q):
                        body = body[: -len(q)]
                    return body
            return None
    if node.type == "strings":
        parts: list[str] = []
        for child in node.children:
            s = _safe_string_literal(child)
            if s is None:
                return None
            parts.append(s)
        return "".join(parts)
    return None


def _safe_primitive_literal(node: parso.tree.NodeOrLeaf | None) -> tuple[bool, Any]:
    if node is None:
        return False, None
    s = _safe_string_literal(node)
    if s is not None:
        return True, s
    if node.type == "number":
        try:
            return True, ast.literal_eval(node.value)
        except Exception:  # pylint: disable=broad-except
            return False, None
    if node.type == "keyword":
        if node.value == "True":
            return True, True
        if node.value == "False":
            return True, False
        if node.value == "None":
            return True, None
    return False, None


def _resolve_dotted_name(parts: list[str], imports: dict[str, str]) -> str:
    if not parts:
        return ""
    head = parts[0]
    if head in imports:
        mapped = imports[head]
        return ".".join([mapped, *parts[1:]]) if len(parts) > 1 else mapped
    return ".".join(parts)


def _extract_trailer_args(trailer: parso.tree.NodeOrLeaf) -> tuple[list[Any], dict[str, Any], bool]:
    """Return (positional_nodes, kwarg_map, is_incomplete) from a '(' ... ')' trailer."""
    pos_args: list[Any] = []
    kwargs: dict[str, Any] = {}
    children = getattr(trailer, "children", None) or []
    is_incomplete = not children or getattr(children[-1], "value", None) != ")"

    if len(children) < 2:
        return pos_args, kwargs, True

    inner = children[1] if children[1].type == "arglist" else None
    items = inner.children if inner is not None else children[1:-1]

    for item in items:
        if getattr(item, "type", None) in ("operator", "error_leaf"):
            if getattr(item, "value", "") == ",":
                continue
        if item.type == "argument":
            arg_children = getattr(item, "children", [])
            if len(arg_children) >= 3 and getattr(arg_children[1], "value", None) == "=":
                knode = arg_children[0]
                if knode.type == "name":
                    kwargs[knode.value] = arg_children[2]
                    continue
            pos_args.append(item)
        elif item.type not in ("operator",):
            pos_args.append(item)

    return pos_args, kwargs, is_incomplete


def _collect_string_items(node: parso.tree.NodeOrLeaf | None) -> list[str]:
    if node is None:
        return []
    s = _safe_string_literal(node)
    if s is not None:
        return [s]
    out: list[str] = []
    if node.type == "atom":
        for ch in getattr(node, "children", []):
            out.extend(_collect_string_items(ch))
    elif node.type in ("testlist_comp", "dictorsetmaker"):
        children = getattr(node, "children", [])
        i = 0
        while i < len(children):
            ch = children[i]
            if ch.type == "operator" and ch.value == ":":
                i += 2  # skip dict value expression; keep dict key only
                continue
            item_s = _safe_string_literal(ch)
            if item_s is not None:
                out.append(item_s)
            i += 1
    return out


def _extract_list_elements(node: parso.tree.NodeOrLeaf | None) -> list[parso.tree.NodeOrLeaf]:
    if node is None or node.type != "atom":
        return []
    ch = getattr(node, "children", [])
    if len(ch) < 3 or getattr(ch[0], "value", None) not in ("[", "("):
        return []
    inner = ch[1]
    if inner.type == "testlist_comp":
        return [c for c in inner.children if not (c.type == "operator" and c.value == ",")]
    return [inner]


def _collect_filter_fields(node: parso.tree.NodeOrLeaf | None) -> list[tuple[str | None, str]]:
    """Extract (doctype_override_or_None, fieldname) pairs from Frappe filters= structures."""
    if node is None or node.type != "atom":
        return []
    ch = getattr(node, "children", [])
    if len(ch) < 3:
        return []
    opener = getattr(ch[0], "value", None)
    if opener == "{":
        return [(None, key) for key in _collect_string_items(ch[1])]
    if opener not in ("[", "("):
        return []

    elems = _extract_list_elements(node)
    if not elems:
        return []

    # Nested filter lists: [["status", "=", "Draft"], ...] or [["Child DT", "field", "=", "x"]]
    if any(
        e.type == "atom" and getattr(getattr(e, "children", [None])[0], "value", None) in ("[", "(")
        for e in elems
    ):
        out: list[tuple[str | None, str]] = []
        for elem in elems:
            out.extend(_collect_filter_fields(elem))
        return out

    # Single flat filter tuple: [field, op, val] or [doctype, field, op, val]
    str_elems = [_safe_string_literal(e) for e in elems]
    if len(elems) == 4 and str_elems[0] and str_elems[1]:
        return [(str_elems[0], str_elems[1])]
    if len(elems) >= 2 and str_elems[0]:
        return [(None, str_elems[0])]
    return []


def _is_unsafe_sql_node(node: parso.tree.NodeOrLeaf | None) -> bool:
    if node is None:
        return False
    if node.type == "fstring":
        return any(getattr(c, "type", None) == "fstring_expr" for c in node.children)
    if node.type == "arith_expr":
        children = getattr(node, "children", [])
        ops = [getattr(c, "value", None) for c in children if c.type == "operator"]
        if all(op == "+" for op in ops):
            operands = [c for c in children if not (c.type == "operator" and c.value == "+")]
            if operands and all(_safe_string_literal(op_node) is not None for op_node in operands):
                return False
        return any(op in ("+", "%") for op in ops)
    if node.type == "term":
        ops = [getattr(c, "value", None) for c in getattr(node, "children", []) if c.type == "operator"]
        return any(op in ("+", "%") for op in ops)
    if node.type == "atom_expr":
        code = node.get_code()
        if ".format(" in code:
            return True
    return False


def _extract_decorators(
    node: parso.tree.NodeOrLeaf, imports: dict[str, str] | None = None
) -> tuple[list[str], bool, bool]:
    """Extract decorator texts and (@frappe.whitelist, allow_guest) flags."""
    parent = getattr(node, "parent", None)
    if parent is None or parent.type != "decorated":
        return [], False, False
    decs: list[str] = []
    is_whitelisted = False
    allow_guest = False
    imp_map = imports or {}
    for ch in parent.children:
        if ch.type == "decorator":
            code = ch.get_code().strip()
            decs.append(code)
            name_parts: list[str] = []
            for dch in getattr(ch, "children", []):
                if dch.type == "name":
                    name_parts.append(dch.value)
                    break
                if dch.type == "dotted_name":
                    name_parts.extend(
                        p.value for p in dch.children if getattr(p, "type", None) == "name"
                    )
                    break
                if dch.type == "atom_expr":
                    expr_ch = getattr(dch, "children", [])
                    if expr_ch and expr_ch[0].type == "name":
                        name_parts.append(expr_ch[0].value)
                        for tr in expr_ch[1:]:
                            if (
                                tr.type == "trailer"
                                and getattr(tr, "children", None)
                                and getattr(tr.children[0], "value", None) == "."
                                and len(tr.children) >= 2
                                and tr.children[1].type == "name"
                            ):
                                name_parts.append(tr.children[1].value)
                            else:
                                break
                    break
            if name_parts:
                resolved = _resolve_dotted_name(name_parts, imp_map)
                if resolved == "frappe.whitelist":
                    is_whitelisted = True
                    if "allow_guest=True" in code.replace(" ", ""):
                        allow_guest = True
    return decs, is_whitelisted, allow_guest


def _record_import_node(node: Any, imports: dict[str, str]) -> None:
    """Populate *imports* alias map from an import_name or import_from parso node."""
    if node.type == "import_name":
        for path_parts in node.get_paths():
            names = [p.value for p in path_parts if getattr(p, "type", None) == "name"]
            if not names:
                continue
            parent = path_parts[-1].parent
            if parent is not None and parent.type == "dotted_as_name" and len(parent.children) >= 3:
                alias = parent.children[-1]
                if alias.type == "name":
                    imports[alias.value] = ".".join(names)
                    continue
            imports[names[0]] = names[0]
    elif node.type == "import_from":
        level = getattr(node, "level", 0) or 0
        mod_parts = [p.value for p in node.get_from_names()]
        mod_prefix = f"{'.' * level}{'.'.join(mod_parts)}"
        for path_parts in node.get_paths():
            if not path_parts:
                continue
            target_leaf = path_parts[-1]
            parent = target_leaf.parent
            alias_name = target_leaf.value
            if parent is not None and parent.type == "import_as_name" and len(parent.children) >= 3:
                alias_leaf = parent.children[-1]
                if alias_leaf.type == "name":
                    alias_name = alias_leaf.value
            if mod_prefix and not mod_prefix.endswith("."):
                full = f"{mod_prefix}.{target_leaf.value}"
            else:
                full = f"{mod_prefix}{target_leaf.value}"
            imports[alias_name] = full


def _extract_params(funcdef: Any) -> list[ParamInfo]:
    params: list[ParamInfo] = []
    try:
        raw_params = funcdef.get_params()
    except Exception:  # pylint: disable=broad-except
        return params
    for p in raw_params:
        try:
            name = p.name.value if p.name else ""
            star_count = getattr(p, "star_count", 0)
            kind = "vararg" if star_count == 1 else "kwarg" if star_count == 2 else "positional"
            ann = p.annotation.get_code().strip() if p.annotation is not None else None
            default = p.default.get_code().strip() if p.default is not None else None
            params.append(ParamInfo(name=name, annotation=ann, default=default, kind=kind))
        except Exception:  # pylint: disable=broad-except
            continue
    return params


def _extract_docstring(node: Any) -> str | None:
    try:
        doc_node = node.get_doc_node()
        if doc_node is not None:
            return _safe_string_literal(doc_node)
    except Exception:  # pylint: disable=broad-except
        return None
    return None


def analyze_python(
    code: str,
    file_path: str = "<memory>",
    py_version: tuple[int, int] = (3, 12),
) -> PythonFileAnalysis:
    """Parse *code* with parso and extract symbols and Frappe API call sites safely."""
    grammar = get_parso_grammar(py_version)
    tree = grammar.parse(code, error_recovery=True)
    analysis = PythonFileAnalysis(file_path=file_path)

    for err in grammar.iter_errors(tree):
        analysis.syntax_errors.append(
            SyntaxErrorInfo(
                line=err.start_pos[0],
                col=err.start_pos[1],
                end_line=err.end_pos[0],
                end_col=err.end_pos[1],
                message=getattr(err, "message", "Syntax error"),
            )
        )

    local_const_scopes: list[dict[str, str]] = [{}]

    def _handle_import_name(node: Any) -> None:
        _record_import_node(node, analysis.imports)

    def _handle_import_from(node: Any) -> None:
        _record_import_node(node, analysis.imports)

    def _record_const_assign(stmt: Any, is_module: bool) -> None:
        children = getattr(stmt, "children", [])
        if len(children) >= 3 and children[0].type == "name" and getattr(children[1], "value", None) == "=":
            var_name = children[0].value
            rhs = children[2]
            ok, lit = _safe_primitive_literal(rhs)
            if ok and isinstance(lit, str):
                local_const_scopes[-1][var_name] = lit
            if is_module:
                analysis.module_vars[var_name] = (
                    stmt.start_pos[0],
                    rhs.get_code().strip(),
                    lit if ok else None,
                )

    def _record_frappe_call(
        canonical: str,
        start_pos: tuple[int, int],
        end_pos: tuple[int, int],
        pos_args: list[Any],
        kwargs: dict[str, Any],
        is_incomplete: bool,
        active_func: FunctionSymbol | None,
        in_loop: bool = False,
    ) -> None:
        if canonical == "frappe.db.commit" and active_func is not None:
            active_func.calls_db_commit.append(start_pos[0])
        if canonical not in TRACKED_FRAPPE_CALLS:
            return

        doctype_arg: str | None = None
        doctype_is_dynamic = False
        callable_arg: str | None = None
        field_args: list[str] = []
        filter_field_targets: list[tuple[str | None, str]] = []
        sql_unsafe = False
        sql_raw: str | None = None
        is_dict_doc = False
        passed_kwarg_names: list[str] = list(kwargs.keys())

        if canonical == "frappe.db.sql":
            sql_node = kwargs.get("query") or (pos_args[0] if pos_args else None)
            if sql_node is not None:
                sql_raw = sql_node.get_code().strip()
                sql_unsafe = _is_unsafe_sql_node(sql_node)
        elif canonical in ("frappe.call", "frappe.enqueue"):
            target_node = kwargs.get("method") or (pos_args[0] if pos_args else None)
            if target_node is not None:
                lit_callable = _safe_string_literal(target_node)
                if lit_callable is not None:
                    callable_arg = lit_callable
                elif target_node.type == "name":
                    callable_arg = next(
                        (scope[target_node.value] for scope in reversed(local_const_scopes) if target_node.value in scope),
                        None,
                    )
            args_node = kwargs.get("args")
            if args_node is not None and args_node.type == "atom":
                ch_a = getattr(args_node, "children", [])
                if ch_a and getattr(ch_a[0], "value", None) == "{" and len(ch_a) >= 3:
                    for key_item in _collect_string_items(ch_a[1]):
                        if key_item not in passed_kwarg_names:
                            passed_kwarg_names.append(key_item)
        elif canonical != "frappe.db.commit":
            dt_node = kwargs.get("doctype") or (pos_args[0] if pos_args else None)
            if dt_node is not None:
                if (
                    dt_node.type == "atom"
                    and getattr(dt_node, "children", None)
                    and getattr(dt_node.children[0], "value", None) == "{"
                ):
                    is_dict_doc = True
                lit_dt = _safe_string_literal(dt_node)
                if lit_dt is not None:
                    doctype_arg = lit_dt
                elif dt_node.type == "name":
                    resolved_var = next(
                        (scope[dt_node.value] for scope in reversed(local_const_scopes) if dt_node.value in scope),
                        None,
                    )
                    if resolved_var is not None:
                        doctype_arg = resolved_var
                    else:
                        doctype_is_dynamic = True
                else:
                    doctype_is_dynamic = True
            elif canonical == "frappe.get_doc" and not pos_args:
                is_dict_doc = True

            if "fields" in kwargs:
                field_args.extend(_collect_string_items(kwargs["fields"]))
            if "filters" in kwargs and kwargs["filters"].type == "atom":
                for dt_override, fname in _collect_filter_fields(kwargs["filters"]):
                    filter_field_targets.append((dt_override, fname))
                    if dt_override is None:
                        field_args.append(fname)
            if canonical in ("frappe.db.get_value", "frappe.db.set_value", "frappe.get_cached_value"):
                if "fieldname" in kwargs:
                    field_args.extend(_collect_string_items(kwargs["fieldname"]))
                elif len(pos_args) >= 3:
                    field_args.extend(_collect_string_items(pos_args[2]))
                if len(pos_args) >= 2 and pos_args[1].type == "atom":
                    for dt_override, fname in _collect_filter_fields(pos_args[1]):
                        filter_field_targets.append((dt_override, fname))
                        if dt_override is None:
                            field_args.append(fname)

        analysis.frappe_calls.append(
            FrappeCallSite(
                callee=canonical,
                file_path=file_path,
                line=start_pos[0],
                col=start_pos[1],
                end_line=end_pos[0],
                end_col=end_pos[1],
                doctype_arg=doctype_arg,
                doctype_is_dynamic=doctype_is_dynamic,
                field_args=tuple(dict.fromkeys(field_args)),
                raw_kwargs={k: v.get_code().strip() for k, v in kwargs.items()},
                sql_arg_is_unsafe=sql_unsafe,
                sql_arg_raw=sql_raw,
                is_incomplete=is_incomplete,
                callable_arg=callable_arg,
                filter_field_targets=tuple(dict.fromkeys(filter_field_targets)),
                in_loop=in_loop,
                is_dict_doc=is_dict_doc,
                passed_kwarg_names=tuple(dict.fromkeys(passed_kwarg_names)),
                positional_count=len(pos_args),
            )
        )

    def _try_extract_call(
        atom_expr: Any, active_func: FunctionSymbol | None, in_loop: bool
    ) -> None:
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
        canonical = _resolve_dotted_name(name_parts, analysis.imports)
        pos_args, kwargs, is_incomplete = _extract_trailer_args(call_trailer)
        is_incomplete = is_incomplete or _node_has_error(call_trailer)
        _record_frappe_call(
            canonical,
            atom_expr.start_pos,
            atom_expr.end_pos,
            pos_args,
            kwargs,
            is_incomplete,
            active_func,
            in_loop=in_loop,
        )

    def _try_extract_error_node_calls(
        error_node: Any, active_func: FunctionSymbol | None, in_loop: bool
    ) -> None:
        children = getattr(error_node, "children", [])
        idx = 0
        while idx < len(children):
            ch = children[idx]
            if ch.type == "name":
                name_parts = [ch.value]
                scan = idx + 1
                while scan < len(children):
                    tr = children[scan]
                    if (
                        tr.type == "trailer"
                        and getattr(tr, "children", None)
                        and getattr(tr.children[0], "value", None) == "."
                        and len(tr.children) >= 2
                        and tr.children[1].type == "name"
                    ):
                        name_parts.append(tr.children[1].value)
                        scan += 1
                    else:
                        break
                if scan < len(children) and getattr(children[scan], "value", None) == "(":
                    canonical = _resolve_dotted_name(name_parts, analysis.imports)
                    pos_args: list[Any] = []
                    kwargs: dict[str, Any] = {}
                    if scan + 1 < len(children):
                        nxt = children[scan + 1]
                        if nxt.type == "arglist":
                            for item in nxt.children:
                                if item.type == "argument" and len(getattr(item, "children", [])) >= 3 and getattr(item.children[1], "value", None) == "=":
                                    if item.children[0].type == "name":
                                        kwargs[item.children[0].value] = item.children[2]
                                elif item.type != "operator":
                                    pos_args.append(item)
                        elif nxt.type not in ("operator", "error_leaf"):
                            pos_args.append(nxt)
                    _record_frappe_call(
                        canonical,
                        ch.start_pos,
                        error_node.end_pos,
                        pos_args,
                        kwargs,
                        True,
                        active_func,
                        in_loop=in_loop,
                    )
                    idx = scan + 1
                    continue
            idx += 1

    def _visit(
        node: parso.tree.NodeOrLeaf,
        *,
        active_class: ClassSymbol | None = None,
        active_func: FunctionSymbol | None = None,
        loop_depth: int = 0,
        depth: int = 0,
    ) -> None:
        ntype = node.type
        in_loop = loop_depth > 0
        if ntype == "import_name":
            _handle_import_name(node)
            return
        if ntype == "import_from":
            _handle_import_from(node)
            return
        if ntype == "expr_stmt":
            _record_const_assign(node, is_module=(active_class is None and active_func is None))
        if ntype == "atom_expr":
            _try_extract_call(node, active_func, in_loop)
        elif ntype == "error_node":
            _try_extract_error_node_calls(node, active_func, in_loop)

        if ntype in ("for_stmt", "while_stmt"):
            for ch in getattr(node, "children", []):
                _visit(
                    ch,
                    active_class=active_class,
                    active_func=active_func,
                    loop_depth=loop_depth + 1,
                    depth=depth + 1,
                )
            return

        if ntype == "classdef":
            cname = node.name.value if getattr(node, "name", None) else "<anonymous>"
            decs, _, _ = _extract_decorators(node, analysis.imports)
            bases: list[str] = []
            try:
                super_arg = node.get_super_arglist()
                if super_arg is not None:
                    if super_arg.type == "arglist":
                        bases = [
                            b.get_code().strip()
                            for b in super_arg.children
                            if not (b.type == "operator" and b.value == ",")
                        ]
                    else:
                        bases = [super_arg.get_code().strip()]
            except Exception:  # pylint: disable=broad-except
                pass
            cls_sym = ClassSymbol(
                name=cname,
                file_path=file_path,
                line=node.start_pos[0],
                col=node.start_pos[1],
                end_line=node.end_pos[0],
                end_col=node.end_pos[1],
                bases=bases,
                decorators=decs,
                has_syntax_error=_node_has_error(node),
            )
            analysis.classes.append(cls_sym)
            for ch in getattr(node, "children", []):
                _visit(ch, active_class=cls_sym, active_func=None, loop_depth=0, depth=depth + 1)
            return

        if ntype == "funcdef":
            fname = node.name.value if getattr(node, "name", None) else "<anonymous>"
            qual = f"{active_class.name}.{fname}" if active_class is not None else fname
            decs, is_wl, allow_guest = _extract_decorators(node, analysis.imports)
            fn_sym = FunctionSymbol(
                name=fname,
                qualname=qual,
                file_path=file_path,
                line=node.start_pos[0],
                col=node.start_pos[1],
                end_line=node.end_pos[0],
                end_col=node.end_pos[1],
                params=_extract_params(node),
                return_annotation=node.annotation.get_code().strip()
                if getattr(node, "annotation", None) is not None
                else None,
                docstring=_extract_docstring(node),
                decorators=decs,
                is_whitelisted=is_wl,
                allow_guest=allow_guest,
                has_syntax_error=_node_has_error(node),
            )
            if active_class is not None:
                active_class.methods.append(fn_sym)
            else:
                analysis.functions.append(fn_sym)
            local_const_scopes.append({})
            try:
                for ch in getattr(node, "children", []):
                    _visit(
                        ch,
                        active_class=active_class,
                        active_func=fn_sym,
                        loop_depth=0,
                        depth=depth + 1,
                    )
            finally:
                local_const_scopes.pop()
            return

        # Always descend into children, including ErrorNode / error_node containers
        for ch in getattr(node, "children", []):
            _visit(
                ch,
                active_class=active_class,
                active_func=active_func,
                loop_depth=loop_depth,
                depth=depth + 1,
            )

    _visit(tree)
    return analysis


def extract_call_at_position(
    source: str,
    line_1based: int,
    col_0based: int,
    py_version: tuple[int, int] = (3, 12),
) -> CursorCallContext | None:
    """Locate the innermost Frappe call surrounding *(line_1based, col_0based)* via parso."""
    grammar = get_parso_grammar(py_version)
    tree = grammar.parse(source, error_recovery=True)
    imports: dict[str, str] = {}

    def _gather_imports(n: parso.tree.NodeOrLeaf) -> None:
        if n.type in ("import_name", "import_from"):
            _record_import_node(n, imports)
            return
        for ch in getattr(n, "children", []):
            _gather_imports(ch)

    _gather_imports(tree)

    cursor = (line_1based, col_0based)
    best_callee: str | None = None
    best_open_pos: tuple[int, int] | None = None
    best_pos_args: list[Any] = []
    best_kwargs: dict[str, Any] = {}

    def _pos_in_trailer(trailer: Any) -> bool:
        children = getattr(trailer, "children", [])
        if not children:
            return False
        start = trailer.start_pos
        closed = getattr(children[-1], "value", None) == ")"
        end = trailer.end_pos
        if cursor <= start:
            return False
        if closed and cursor >= end:
            return False
        return True

    def _find_calls(n: parso.tree.NodeOrLeaf) -> None:
        nonlocal best_callee, best_open_pos, best_pos_args, best_kwargs
        if n.type == "atom_expr":
            children = getattr(n, "children", [])
            if len(children) >= 2 and children[0].type == "name":
                name_parts = [children[0].value]
                for ch in children[1:]:
                    if ch.type == "trailer" and getattr(ch, "children", None):
                        first_tok = getattr(ch.children[0], "value", None)
                        if first_tok == "." and len(ch.children) >= 2 and ch.children[1].type == "name":
                            name_parts.append(ch.children[1].value)
                            continue
                        if first_tok == "(" and _pos_in_trailer(ch):
                            best_callee = _resolve_dotted_name(name_parts, imports)
                            best_open_pos = ch.start_pos
                            best_pos_args, best_kwargs, _ = _extract_trailer_args(ch)
                        break
        elif n.type == "error_node":
            children = getattr(n, "children", [])
            idx = 0
            while idx < len(children):
                ch = children[idx]
                if ch.type == "name":
                    name_parts = [ch.value]
                    scan = idx + 1
                    while scan < len(children):
                        tr = children[scan]
                        if (
                            tr.type == "trailer"
                            and getattr(tr, "children", None)
                            and getattr(tr.children[0], "value", None) == "."
                            and len(tr.children) >= 2
                            and tr.children[1].type == "name"
                        ):
                            name_parts.append(tr.children[1].value)
                            scan += 1
                        else:
                            break
                    if scan < len(children) and getattr(children[scan], "value", None) == "(":
                        open_pos = children[scan].start_pos
                        if open_pos < cursor:
                            best_callee = _resolve_dotted_name(name_parts, imports)
                            best_open_pos = open_pos
                            best_pos_args = []
                            best_kwargs = {}
                            if scan + 1 < len(children):
                                nxt = children[scan + 1]
                                if nxt.type == "arglist":
                                    for item in nxt.children:
                                        if item.type == "argument" and len(getattr(item, "children", [])) >= 3 and getattr(item.children[1], "value", None) == "=":
                                            if item.children[0].type == "name":
                                                best_kwargs[item.children[0].value] = item.children[2]
                                        elif item.type != "operator":
                                            best_pos_args.append(item)
                                elif nxt.type not in ("operator", "error_leaf"):
                                    best_pos_args.append(nxt)
                idx += 1
        for ch in getattr(n, "children", []):
            _find_calls(ch)

    _find_calls(tree)
    if best_callee is None or best_open_pos is None:
        return None

    callee = best_callee
    pos_args, kwargs = best_pos_args, best_kwargs
    doctype_arg = _safe_string_literal(kwargs.get("doctype") or (pos_args[0] if pos_args else None))

    # Scan characters from '(' up to cursor offset cleanly
    source_lines = source.splitlines(keepends=True)
    s_line, s_col = best_open_pos
    chunk_parts: list[str] = []
    for lno in range(s_line, line_1based + 1):
        line_text = source_lines[lno - 1] if 0 <= lno - 1 < len(source_lines) else ""
        if lno == s_line and lno == line_1based:
            chunk_parts.append(line_text[s_col:col_0based])
        elif lno == s_line:
            chunk_parts.append(line_text[s_col:])
        elif lno == line_1based:
            chunk_parts.append(line_text[:col_0based])
        else:
            chunk_parts.append(line_text)
    upto_cursor = "".join(chunk_parts)

    arg_index = 1
    in_quotes: str | None = None
    escaped = False
    paren_depth = 0
    bracket_depth = 0
    brace_depth = 0
    active_kwarg: str | None = None
    in_fields_list = False
    token_buf: list[str] = []
    for ch in upto_cursor[1:]:  # skip opening '('
        if in_quotes is not None:
            if escaped:
                token_buf.append(ch)
                escaped = False
            elif ch == "\\":
                escaped = True
                token_buf.append(ch)
            elif ch == in_quotes:
                in_quotes = None
            else:
                token_buf.append(ch)
            continue
        if ch in ('"', "'"):
            in_quotes = ch
            escaped = False
            token_buf.clear()
        elif ch == "(":
            paren_depth += 1
        elif ch == ")":
            paren_depth = max(0, paren_depth - 1)
        elif ch == "{":
            brace_depth += 1
            token_buf.clear()
        elif ch == "}":
            brace_depth = max(0, brace_depth - 1)
            token_buf.clear()
        elif ch == "[":
            bracket_depth += 1
            buf_str = "".join(token_buf).strip()
            if re.search(r"(?:fields|fieldname)\s*=\s*$", buf_str) or (
                callee in ("frappe.db.get_value", "frappe.db.set_value", "frappe.get_cached_value")
                and arg_index == 3
                and active_kwarg is None
                and brace_depth == 0
                and paren_depth == 0
            ):
                in_fields_list = True
            token_buf.clear()
        elif ch == "]":
            bracket_depth = max(0, bracket_depth - 1)
            if bracket_depth == 0:
                in_fields_list = False
            token_buf.clear()
        elif ch == "," and paren_depth == 0 and bracket_depth == 0 and brace_depth == 0:
            arg_index += 1
            active_kwarg = None
            token_buf.clear()
        elif ch == "=" and paren_depth == 0 and bracket_depth == 0 and brace_depth == 0:
            active_kwarg = "".join(token_buf).strip() or None
            token_buf.append(ch)
        else:
            token_buf.append(ch)

    prefix = "".join(token_buf).strip()
    existing_fields: tuple[str, ...] = ()
    if in_fields_list:
        field_node = kwargs.get("fields") or kwargs.get("fieldname") or (
            pos_args[2] if len(pos_args) >= 3 else None
        )
        if field_node is not None:
            existing_fields = tuple(_collect_string_items(field_node))
        if active_kwarg is None and "fields" in kwargs:
            active_kwarg = "fields"

    return CursorCallContext(
        callee=callee,
        arg_index=arg_index,
        active_kwarg=active_kwarg,
        doctype_arg=doctype_arg,
        prefix=prefix,
        within_string=in_quotes is not None,
        in_fields_list=in_fields_list,
        existing_fields=existing_fields,
    )


_ATTR_CURSOR_RE = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z0-9_]*)$")


def _extract_dotted_call_doctype(rhs_node: Any, imports: dict[str, str]) -> str | None:
    if rhs_node is None or rhs_node.type != "atom_expr":
        return None
    children = getattr(rhs_node, "children", [])
    if len(children) < 2 or children[0].type != "name":
        return None
    name_parts = [children[0].value]
    call_trailer = None
    for ch in children[1:]:
        if ch.type == "trailer" and getattr(ch, "children", None):
            tok0 = getattr(ch.children[0], "value", None)
            if tok0 == "." and len(ch.children) >= 2 and ch.children[1].type == "name":
                name_parts.append(ch.children[1].value)
                continue
            if tok0 == "(":
                call_trailer = ch
                break
        break
    if call_trailer is None:
        return None
    canonical = _resolve_dotted_name(name_parts, imports)
    if canonical not in (
        "frappe.get_doc",
        "frappe.new_doc",
        "frappe.get_cached_doc",
        "frappe.get_last_doc",
    ):
        return None
    pos_args, kwargs, _ = _extract_trailer_args(call_trailer)
    dt_node = kwargs.get("doctype") or (pos_args[0] if pos_args else None)
    return _safe_string_literal(dt_node)


def extract_python_attribute_context(
    source: str,
    line_1based: int,
    col_0based: int,
    *,
    controller_doctype: str | None = None,
    doc_event_doctypes: dict[str, str] | None = None,
    schema_merger: Any = None,
    py_version: tuple[int, int] = (3, 12),
) -> AttributeCursorContext | None:
    """Infer DocType for `<var>.<prefix>` at cursor via controller, doc_events, assignments, and loops."""
    lines = source.splitlines()
    if not (1 <= line_1based <= len(lines)):
        return None
    before_cursor = lines[line_1based - 1][:col_0based]
    m = _ATTR_CURSOR_RE.search(before_cursor)
    if not m:
        return None
    var_name, prefix = m.group(1), m.group(2)

    grammar = get_parso_grammar(py_version)
    tree = grammar.parse(source, error_recovery=True)
    imports: dict[str, str] = {}

    def _gather_imports(n: parso.tree.NodeOrLeaf) -> None:
        if n.type in ("import_name", "import_from"):
            _record_import_node(n, imports)
            return
        for ch in getattr(n, "children", []):
            _gather_imports(ch)

    _gather_imports(tree)

    cursor = (line_1based, col_0based)
    # Track variable -> (doctype, is_child_row)
    var_types: dict[str, tuple[str, bool]] = {}
    if controller_doctype:
        var_types["self"] = (controller_doctype, False)

    def _walk_scope(node: parso.tree.NodeOrLeaf, enclosing_class: str | None = None) -> None:
        ntype = getattr(node, "type", None)
        if node.start_pos > cursor:
            return

        if ntype == "classdef":
            cname = node.name.value if getattr(node, "name", None) else None
            if node.start_pos <= cursor <= node.end_pos or node.end_pos[0] >= line_1based - 1:
                if controller_doctype:
                    var_types["self"] = (controller_doctype, False)
                for ch in getattr(node, "children", []):
                    _walk_scope(ch, enclosing_class=cname)
            return

        if ntype == "funcdef":
            if node.start_pos <= cursor <= node.end_pos or node.end_pos[0] >= line_1based - 1:
                fname = node.name.value if getattr(node, "name", None) else ""
                qual = f"{enclosing_class}.{fname}" if enclosing_class else fname
                if doc_event_doctypes:
                    mapped_dt = doc_event_doctypes.get(qual) or doc_event_doctypes.get(fname)
                    if mapped_dt:
                        params = _extract_params(node)
                        if params:
                            var_types[params[0].name] = (mapped_dt, False)
                for ch in getattr(node, "children", []):
                    _walk_scope(ch, enclosing_class=enclosing_class)
            return

        if ntype == "expr_stmt" and node.start_pos[0] <= line_1based:
            ch = getattr(node, "children", [])
            if len(ch) >= 3 and ch[0].type == "name" and getattr(ch[1], "value", None) == "=":
                dt = _extract_dotted_call_doctype(ch[2], imports)
                if dt:
                    var_types[ch[0].value] = (dt, False)

        if ntype == "for_stmt" and node.start_pos <= cursor:
            # Handle `for row in doc.items:`
            ch = getattr(node, "children", [])
            # for <target> in <iter> : <suite>
            if len(ch) >= 4 and ch[1].type == "name":
                loop_var = ch[1].value
                iter_node = ch[3]
                if iter_node.type == "atom_expr":
                    it_ch = getattr(iter_node, "children", [])
                    if (
                        len(it_ch) == 2
                        and it_ch[0].type == "name"
                        and it_ch[1].type == "trailer"
                        and len(getattr(it_ch[1], "children", [])) >= 2
                        and getattr(it_ch[1].children[0], "value", None) == "."
                        and it_ch[1].children[1].type == "name"
                    ):
                        parent_var = it_ch[0].value
                        table_field = it_ch[1].children[1].value
                        parent_info = var_types.get(parent_var)
                        if parent_info and schema_merger is not None:
                            eff = schema_merger.get_effective_doctype(parent_info[0])
                            if eff is not None and table_field in eff.child_tables:
                                var_types[loop_var] = (eff.child_tables[table_field].name, True)

        for ch in getattr(node, "children", []):
            _walk_scope(ch, enclosing_class=enclosing_class)

    _walk_scope(tree)
    resolved = var_types.get(var_name)
    if resolved is None:
        return None
    return AttributeCursorContext(
        var_name=var_name,
        doctype=resolved[0],
        prefix=prefix,
        is_child_row=resolved[1],
    )

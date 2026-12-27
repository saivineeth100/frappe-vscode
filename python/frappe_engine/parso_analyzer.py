"""Error-tolerant single-pass Python CST analyzer powered by parso."""

from __future__ import annotations

import ast
from dataclasses import dataclass
import re
import textwrap
from typing import Any

import parso
import parso.tree

from .models import (
    ClassSymbol,
    FrappeCallSite,
    FunctionSymbol,
    HookCallSite,
    HookWrapperSpec,
    ParamInfo,
    PythonFileAnalysis,
)
from .python_source import Bindings, PythonSource, dotted_head, import_paths, python_source
from .registry import ArgRole, DEFAULT_REGISTRY, VersionedRegistry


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
    is_doc_method: bool = False
    doc_method_name: str | None = None
    table_field_arg: str | None = None
    child_doctype_arg: str | None = None
    container_kind: str | None = None
    list_item_index: int | None = None
    list_first_string: str | None = None
    passed_kwargs: tuple[str, ...] = ()
    positional_count: int = 0
    in_filter_value: bool = False
    container_length: int | None = None
    dict_doc_slot: str | None = None  # "doctype_value" | "field_key" | "child_field_key"
    is_dict_doc: bool = False


@dataclass(frozen=True)
class AttributeCursorContext:
    """Attribute access context (<var>.<prefix>) with statically inferred DocType."""

    var_name: str
    doctype: str
    prefix: str
    is_child_row: bool = False
    query_table: bool = False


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


def _arguments(inner: Any) -> tuple[list[Any], dict[str, Any]]:
    """Read the single argument or arglist shared by trailers and incomplete calls."""
    if inner is None:
        return [], {}
    return _argument_items(inner.children if inner.type == "arglist" else (inner,))


def _argument_items(items):
    pos, kwargs = [], {}
    for item in items:
        if item.type in ("operator", "error_leaf"):
            continue
        if item.type == "argument":
            parts = item.children
            if len(parts) >= 3 and parts[0].type == "name" and parts[1] == "=":
                kwargs[parts[0].value] = parts[2]
                continue
        pos.append(item)
    return pos, kwargs


def _extract_trailer_args(trailer: Any) -> tuple[list[Any], dict[str, Any], bool]:
    children = trailer.children
    pos, kwargs = _arguments(children[1] if len(children) > 1 else None)
    return pos, kwargs, children[-1] != ")"


def _incomplete_calls(node: Any, bindings: Bindings):
    """Parso leaves the opening parenthesis outside a trailer while typing."""
    children = node.children
    for index, head in enumerate(children):
        if head.type != "name":
            continue
        parts = [head.value]
        i = index + 1
        while i < len(children) and children[i].type == "trailer":
            trailer = children[i].children
            if len(trailer) != 2 or trailer[0] != "." or trailer[1].type != "name":
                break
            parts.append(trailer[1].value)
            i += 1
        if i < len(children) and children[i] == "(":
            pos, kwargs = _arguments(children[i + 1] if i + 1 < len(children) else None)
            yield bindings.canonical(head, parts), head.start_pos, children[i].start_pos, pos, kwargs


def dict_entries(node: Any) -> list[tuple[Any, Any]]:
    if getattr(node, "type", None) != "atom" or node.children[0] != "{" or len(node.children) < 3:
        return []
    items = getattr(node.children[1], "children", ())
    return [(items[i - 1], items[i + 1]) for i in range(1, len(items) - 1) if items[i] == ":"]


def string_nodes(node: Any, bindings: Bindings) -> list[Any]:
    """Resolve literal sequence members and dictionary keys, retaining source locations."""
    node = bindings.value(node)
    if node is None:
        return []
    if node.type in ("string", "strings"):
        return [node]
    if node.type != "atom":
        return []
    if node.children[0] == "{":
        items = [key for key, _ in dict_entries(node)]
        if not items and len(node.children) == 3:
            items = getattr(node.children[1], "children", [node.children[1]])
    else:
        items = _extract_list_elements(node)
    return [value for item in items if (value := bindings.value(item)) is not None
            and value.type in ("string", "strings")]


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


def filter_nodes(node: Any, bindings: Bindings) -> list[tuple[Any, Any]]:
    node = bindings.value(node)
    if getattr(node, "type", None) != "atom":
        return []
    if node.children[0] == "{":
        return [(None, bindings.value(key)) for key, _ in dict_entries(node)]
    elems = _extract_list_elements(node)
    if not elems:
        return []
    first = bindings.value(elems[0])
    if getattr(first, "type", None) == "atom":
        return [pair for item in elems for pair in filter_nodes(item, bindings)]
    # The last element may itself be a list (IN/BETWEEN), never a field list.
    if len(elems) == 4:
        return [(first, bindings.value(elems[1]))] if _safe_string_literal(first) else []
    if len(elems) in (2, 3):
        return [(None, first)]
    return []


def doctype_node(spec: Any, pos: list[Any], kwargs: dict[str, Any], bindings: Bindings):
    node = bindings.value(spec.resolve_role_node(ArgRole.DOCTYPE, pos, kwargs))
    if spec.allows_dict_doc and getattr(node, "type", None) == "atom":
        return next((bindings.value(v) for k, v in dict_entries(node)
                     if _safe_string_literal(bindings.value(k)) == "doctype"), None)
    return node


def call_parts(expr: Any, bindings: Bindings):
    parsed = dotted_head(expr)
    if parsed is None:
        return None
    parts, trailers = parsed
    if not trailers or trailers[0].children[0] != "(":
        return None
    head = expr.children[1] if expr.children[0] == "await" else expr.children[0]
    return bindings.canonical(head, parts), trailers[0]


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


def _extract_decorators(node: Any, bindings: Bindings) -> tuple[list[str], bool, bool]:
    parent = node.parent
    if parent and parent.type in ("async_funcdef", "async_stmt"):
        parent = parent.parent
    if not parent or parent.type != "decorated":
        return [], False, False
    first = parent.children[0]
    decorators = first.children if first.type == "decorators" else [first]
    texts = []
    whitelist = guest = False
    for decorator in decorators:
        texts.append(decorator.get_code().strip())
        expr = decorator.children[1]
        call = call_parts(expr, bindings)
        if call and call[0] == "frappe.whitelist":
            whitelist = True
            _, kwargs, _ = _extract_trailer_args(call[1])
            guest_node = bindings.value(kwargs.get("allow_guest"))
            guest = getattr(guest_node, "type", None) == "keyword" and guest_node.value == "True"
        elif expr.type == "name" and bindings.canonical(expr, [expr.value]) == "frappe.whitelist":
            whitelist = True
        elif expr.type == "atom_expr" and not call:
            parsed = dotted_head(expr)
            if parsed and not parsed[1] and bindings.canonical(expr.children[0], parsed[0]) == "frappe.whitelist":
                whitelist = True
    return texts, whitelist, guest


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


def _infer_hook_type_from_default(node: parso.tree.NodeOrLeaf | None) -> str | None:
    if node is None:
        return None
    ntype = getattr(node, "type", None)
    if ntype == "atom":
        ch = getattr(node, "children", [])
        if ch:
            opener = getattr(ch[0], "value", None)
            if opener == "{":
                return "dict"
            if opener in ("[", "("):
                return "list"
    if ntype == "atom_expr":
        code = node.get_code().strip()
        if code.startswith(("dict(", "frappe._dict(", "_dict(")):
            return "dict"
        if code.startswith(("list(", "set(", "tuple(")):
            return "list"
    if _safe_string_literal(node) is not None:
        return "str"
    if ntype == "keyword" and getattr(node, "value", None) in ("True", "False"):
        return "bool"
    if ntype == "number":
        return "number"
    return None


def _compact_call_expr(node: parso.tree.NodeOrLeaf, max_len: int = 140) -> str:
    collapsed = " ".join(node.get_code().split())
    if len(collapsed) > max_len:
        return collapsed[: max_len - 3] + "..."
    return collapsed


def _is_direct_get_hooks_callee(canonical: str) -> bool:
    return canonical in ("frappe.get_hooks", "frappe.get_app_hooks")


def analyze_python(
    code: str,
    file_path: str = "<memory>",
    py_version: tuple[int, int] = (3, 12),
    *,
    registry: VersionedRegistry | None = None,
    controller_doctype=None, doc_event_doctypes=None, schema_merger=None,
    check_syntax: bool = True,
) -> PythonFileAnalysis:
    """Parse *code* with parso and extract symbols and Frappe API call sites safely."""
    source = python_source(code, py_version)
    reg = registry or DEFAULT_REGISTRY
    if not check_syntax or any(x is not None for x in (controller_doctype, doc_event_doctypes, schema_merger)):
        # Schema lookups may read another source. Only lock the shared analysis cache.
        return _analyze_source(source, file_path, registry=reg, controller_doctype=controller_doctype,
                               doc_event_doctypes=doc_event_doctypes, schema_merger=schema_merger,
                               check_syntax=check_syntax)
    with source.lock:
        if (
            source.analysis is None
            or source.analysis.file_path != file_path
            or source.analysis_registry is not reg
        ):
            source.analysis = _analyze_source(source, file_path, registry=reg, check_syntax=True)
            source.analysis_registry = reg
        return source.analysis


def _analyze_source(
    source: PythonSource,
    file_path: str,
    *,
    registry: VersionedRegistry | None = None,
    controller_doctype=None, doc_event_doctypes=None, schema_merger=None,
    check_syntax: bool = True,
) -> PythonFileAnalysis:
    reg = registry or DEFAULT_REGISTRY
    tree, bindings = source.tree, source.bindings
    syntax_errs = list(source.syntax_errors) if check_syntax else []
    analysis = PythonFileAnalysis(file_path=file_path, syntax_errors=syntax_errs)

    # Maps var name (or "self.<attr>") -> "hooks_dict" | "hooks_module"
    hooks_var_scopes: list[dict[str, str]] = [{}]
    # Maps loop variable name -> tuple of hook string candidates
    loop_seq_scopes: list[dict[str, tuple[str, ...]]] = [{}]
    # Maps local function/method qualname -> (param_index, param_name)
    local_wrappers: dict[str, tuple[int, str]] = {}
    seen_hook_sites: set[tuple[str, int, int, str]] = set()
    seen_wrappers: set[tuple[str, int, str]] = set()

    def _lookup_hooks_var(key: str) -> str | None:
        for scope in reversed(hooks_var_scopes):
            if key in scope:
                return scope[key]
        return None

    def _resolve_string_or_const(node: Any) -> tuple[str | None, bool]:
        """Resolve a string literal or local string constant; return (value, is_dynamic)."""
        lit = _safe_string_literal(bindings.value(node))
        return lit, lit is None

    def _resolve_hook_candidates(node: Any) -> tuple[list[str], bool]:
        """Resolve *node* to (hook_names, is_loop_expanded)."""
        if node is None:
            return [], False
        lit, _ = _resolve_string_or_const(node)
        if lit:
            return [lit], False
        if getattr(node, "type", None) == "name":
            for scope in reversed(loop_seq_scopes):
                if node.value in scope:
                    return list(scope[node.value]), True
        return [], False

    def _resolve_string_sequence(node: Any) -> tuple[str, ...] | None:
        items = tuple(value for item in string_nodes(node, bindings)
                      if (value := _safe_string_literal(item)) is not None)
        return items or None

    def _unwrap_or_test(node: Any) -> Any:
        if getattr(node, "type", None) == "or_test":
            ch = getattr(node, "children", [])
            if ch:
                return ch[0]
        return node

    def _is_bare_get_hooks_call(node: Any) -> bool:
        target = _unwrap_or_test(node)
        if getattr(target, "type", None) != "atom_expr":
            return False
        parsed = dotted_head(target)
        if parsed is None:
            return False
        parts, trailers = parsed
        if not trailers:
            return False
        first_tr = trailers[0]
        if (
            first_tr.type != "trailer"
            or not getattr(first_tr, "children", None)
            or getattr(first_tr.children[0], "value", None) != "("
        ):
            return False
        canonical = bindings.canonical(target.children[0], parts)
        if not _is_direct_get_hooks_callee(canonical):
            return False
        pos_args, kwargs, _ = _extract_trailer_args(first_tr)
        hook_node = kwargs.get("hook") or (pos_args[0] if pos_args else None)
        if hook_node is not None and not (
            hook_node.type == "keyword" and getattr(hook_node, "value", None) == "None"
        ):
            return False
        # Must not have a trailing .get("x") or ["x"] that already narrowed to a hook value
        return len(trailers) == 1

    def _is_hooks_module_expr(node: Any) -> bool:
        if getattr(node, "type", None) != "atom_expr":
            return False
        parsed = dotted_head(node)
        if parsed is None:
            return False
        parts, trailers = parsed
        if not trailers or getattr(trailers[0].children[0], "value", None) != "(":
            return False
        canonical = bindings.canonical(node.children[0], parts)
        if canonical != "frappe.get_module":
            return False
        pos_args, kwargs, _ = _extract_trailer_args(trailers[0])
        mod_node = kwargs.get("modulename") or (pos_args[0] if pos_args else None)
        if mod_node is None:
            return False
        code_txt = mod_node.get_code()
        return ".hooks" in code_txt or code_txt.strip().strip("'\"") == "hooks"

    def _record_const_assign(stmt: Any, is_module: bool) -> None:
        children = getattr(stmt, "children", [])
        if len(children) < 3 or getattr(children[1], "value", None) != "=":
            return
        lhs = children[0]
        rhs = children[2]

        # Track `self.hooks = frappe.get_hooks()` on enclosing class scope when available
        if lhs.type == "atom_expr":
            lhs_parsed = dotted_head(lhs)
            if lhs_parsed is not None and not lhs_parsed[1] and len(lhs_parsed[0]) == 2 and lhs_parsed[0][0] == "self":
                attr_key = f"self.{lhs_parsed[0][1]}"
                target_scope = hooks_var_scopes[-2] if len(hooks_var_scopes) >= 2 else hooks_var_scopes[-1]
                if _is_bare_get_hooks_call(rhs):
                    target_scope[attr_key] = "hooks_dict"
                elif _is_hooks_module_expr(rhs):
                    target_scope[attr_key] = "hooks_module"
            return

        if lhs.type != "name":
            return
        var_name = lhs.value
        ok, lit = _safe_primitive_literal(rhs)
        if _is_bare_get_hooks_call(rhs):
            hooks_var_scopes[-1][var_name] = "hooks_dict"
        elif _is_hooks_module_expr(rhs):
            hooks_var_scopes[-1][var_name] = "hooks_module"
        elif getattr(rhs, "type", None) == "name":
            alias_kind = _lookup_hooks_var(rhs.value)
            if alias_kind is not None:
                hooks_var_scopes[-1][var_name] = alias_kind

        if is_module:
            analysis.module_vars[var_name] = (
                stmt.start_pos[0],
                rhs.get_code().strip(),
                lit if ok else None,
            )

    def _extract_trailing_doctypes_and_type(
        trailers: list[Any],
    ) -> tuple[tuple[str, ...], str | None]:
        doctypes: list[str] = []
        inferred_type: str | None = None
        i = 0
        while i < len(trailers):
            tr = trailers[i]
            if tr.type != "trailer" or not getattr(tr, "children", None):
                break
            tok = getattr(tr.children[0], "value", None)
            if tok == "[" and len(tr.children) >= 3:
                dt_val, _ = _resolve_string_or_const(tr.children[1])
                if dt_val and dt_val not in doctypes:
                    doctypes.append(dt_val)
                inferred_type = inferred_type or "dict"
                i += 1
                continue
            if (
                tok == "."
                and len(tr.children) >= 2
                and tr.children[1].type == "name"
                and tr.children[1].value in ("get", "setdefault")
                and i + 1 < len(trailers)
                and getattr(trailers[i + 1].children[0], "value", None) == "("
            ):
                p_args, k_args, _ = _extract_trailer_args(trailers[i + 1])
                key_node = k_args.get("key") or (p_args[0] if p_args else None)
                dt_val, _ = _resolve_string_or_const(key_node)
                if dt_val and dt_val not in doctypes:
                    doctypes.append(dt_val)
                inferred_type = inferred_type or "dict"
                i += 2
                continue
            break
        return tuple(doctypes), inferred_type

    def _is_inside_for_iter(node: Any) -> bool:
        cur = node
        while cur is not None:
            parent = getattr(cur, "parent", None)
            if parent is None:
                return False
            if parent.type == "for_stmt":
                ch = getattr(parent, "children", [])
                return len(ch) >= 4 and ch[3] is cur
            if parent.type in ("suite", "funcdef", "classdef", "file_input"):
                return False
            cur = parent
        return False

    def _record_hook_site(
        *,
        hook_name: str,
        node: parso.tree.NodeOrLeaf,
        access_kind: str,
        active_func: FunctionSymbol | None,
        doctypes: tuple[str, ...] = (),
        default_node: Any = None,
        inferred_type: str | None = None,
        app_name_node: Any = None,
    ) -> None:
        clean = hook_name.strip()
        if not clean:
            return
        dedup_key = (clean, node.start_pos[0], node.start_pos[1], access_kind)
        if dedup_key in seen_hook_sites:
            return
        seen_hook_sites.add(dedup_key)

        default_raw = default_node.get_code().strip() if default_node is not None else None
        app_name_raw = app_name_node.get_code().strip() if app_name_node is not None else None
        resolved_type = inferred_type or _infer_hook_type_from_default(default_node)
        if resolved_type is None and _is_inside_for_iter(node):
            resolved_type = "list"

        analysis.hook_calls.append(
            HookCallSite(
                hook_name=clean,
                file_path=file_path,
                line=node.start_pos[0],
                col=node.start_pos[1],
                end_line=node.end_pos[0],
                end_col=node.end_pos[1],
                access_kind=access_kind,  # type: ignore[arg-type]
                symbol=active_func.qualname if active_func is not None else None,
                doctypes=doctypes,
                default_raw=default_raw,
                inferred_type=resolved_type,
                app_name_arg=app_name_raw,
                call_expr=_compact_call_expr(node),
            )
        )

    def _maybe_record_wrapper(
        hook_node: Any, active_func: FunctionSymbol | None
    ) -> None:
        if active_func is None or getattr(hook_node, "type", None) != "name":
            return
        param_name = hook_node.value
        for idx, param in enumerate(active_func.params):
            if param.name == param_name and param.kind == "positional":
                w_key = (active_func.qualname, idx, param_name)
                if w_key not in seen_wrappers:
                    seen_wrappers.add(w_key)
                    analysis.hook_wrappers.append(
                        HookWrapperSpec(
                            qualname=active_func.qualname,
                            param_index=idx,
                            param_name=param_name,
                            line=active_func.line,
                        )
                    )
                    local_wrappers[active_func.qualname] = (idx, param_name)
                    if param.default:
                        stripped = param.default.strip()
                        if len(stripped) >= 2 and stripped[0] in ("'", '"') and stripped[-1] == stripped[0]:
                            try:
                                def_val = ast.literal_eval(stripped)
                                if isinstance(def_val, str) and def_val:
                                    _record_hook_site(
                                        hook_name=def_val,
                                        node=hook_node,
                                        access_kind="wrapper",
                                        active_func=active_func,
                                    )
                            except Exception:  # pylint: disable=broad-except
                                pass
                break

    def _try_extract_hook_access(
        atom_expr: Any, active_func: FunctionSymbol | None
    ) -> None:
        parsed = dotted_head(atom_expr)
        if parsed is None:
            return
        parts, trailers = parsed
        if not trailers:
            return

        first_tr = trailers[0]
        first_tok = getattr(first_tr.children[0], "value", None) if getattr(first_tr, "children", None) else None

        # 1. Direct or chained frappe.get_hooks / frappe.get_app_hooks call
        if first_tok == "(":
            canonical = bindings.canonical(atom_expr.children[0], parts)
            pos_args, kwargs, _ = _extract_trailer_args(first_tr)
            rest_trailers = trailers[1:]

            if _is_direct_get_hooks_callee(canonical):
                if canonical == "frappe.get_app_hooks":
                    hook_node = kwargs.get("hook") or (pos_args[0] if pos_args else None)
                    app_node = kwargs.get("app_name") or (pos_args[1] if len(pos_args) > 1 else None)
                    default_node = kwargs.get("default") or (pos_args[2] if len(pos_args) > 2 else None)
                    base_kind = "app_hooks"
                else:
                    hook_node = kwargs.get("hook") or (pos_args[0] if pos_args else None)
                    default_node = kwargs.get("default") or (pos_args[1] if len(pos_args) > 1 else None)
                    app_node = kwargs.get("app_name") or (pos_args[2] if len(pos_args) > 2 else None)
                    base_kind = "direct"

                hook_is_none = (
                    hook_node is None
                    or (hook_node.type == "keyword" and getattr(hook_node, "value", None) == "None")
                )

                if not hook_is_none:
                    names, is_loop = _resolve_hook_candidates(hook_node)
                    if names:
                        dts, trail_type = _extract_trailing_doctypes_and_type(rest_trailers)
                        kind = "loop" if is_loop else base_kind
                        for hname in names:
                            _record_hook_site(
                                hook_name=hname,
                                node=atom_expr,
                                access_kind=kind,
                                active_func=active_func,
                                doctypes=dts,
                                default_node=default_node,
                                inferred_type=trail_type,
                                app_name_node=app_node,
                            )
                    else:
                        _maybe_record_wrapper(hook_node, active_func)
                    return

                # Chained access on bare frappe.get_hooks(): .get("x") or ["x"]
                if rest_trailers:
                    tr0 = rest_trailers[0]
                    tok0 = getattr(tr0.children[0], "value", None) if getattr(tr0, "children", None) else None
                    if tok0 == "[" and len(tr0.children) >= 3:
                        names, is_loop = _resolve_hook_candidates(tr0.children[1])
                        if names:
                            dts, trail_type = _extract_trailing_doctypes_and_type(rest_trailers[1:])
                            for hname in names:
                                _record_hook_site(
                                    hook_name=hname,
                                    node=atom_expr,
                                    access_kind="loop" if is_loop else "subscript",
                                    active_func=active_func,
                                    doctypes=dts,
                                    inferred_type=trail_type,
                                    app_name_node=app_node,
                                )
                        return
                    if (
                        tok0 == "."
                        and len(tr0.children) >= 2
                        and tr0.children[1].type == "name"
                        and tr0.children[1].value in ("get", "setdefault")
                        and len(rest_trailers) >= 2
                        and getattr(rest_trailers[1].children[0], "value", None) == "("
                    ):
                        gp, gk, _ = _extract_trailer_args(rest_trailers[1])
                        key_node = gk.get("key") or (gp[0] if gp else None)
                        def_node = gk.get("default") or (gp[1] if len(gp) > 1 else None)
                        names, is_loop = _resolve_hook_candidates(key_node)
                        if names:
                            dts, trail_type = _extract_trailing_doctypes_and_type(rest_trailers[2:])
                            for hname in names:
                                _record_hook_site(
                                    hook_name=hname,
                                    node=atom_expr,
                                    access_kind="loop" if is_loop else "chained_get",
                                    active_func=active_func,
                                    doctypes=dts,
                                    default_node=def_node,
                                    inferred_type=trail_type,
                                    app_name_node=app_node,
                                )
                        return

            # 2. getattr(hooks_mod, "hook_name", default)
            if parts == ["getattr"] and len(pos_args) >= 2 and getattr(pos_args[0], "type", None) == "name":
                if _lookup_hooks_var(pos_args[0].value) in ("hooks_dict", "hooks_module"):
                    names, is_loop = _resolve_hook_candidates(pos_args[1])
                    def_node = pos_args[2] if len(pos_args) >= 3 else None
                    for hname in names:
                        _record_hook_site(
                            hook_name=hname,
                            node=atom_expr,
                            access_kind="loop" if is_loop else "getattr",
                            active_func=active_func,
                            default_node=def_node,
                        )
                    return

            # 3. In-file wrapper function call: helper("hook_name") or self.helper("hook_name")
            wrapper_keys = [".".join(parts)]
            if len(parts) == 2 and parts[0] == "self" and active_func is not None and "." in active_func.qualname:
                cls_prefix = active_func.qualname.split(".", 1)[0]
                wrapper_keys.insert(0, f"{cls_prefix}.{parts[1]}")
            for wkey in wrapper_keys:
                if wkey in local_wrappers:
                    p_idx, p_name = local_wrappers[wkey]
                    arg_node = kwargs.get(p_name) or (pos_args[p_idx] if len(pos_args) > p_idx else None)
                    names, _ = _resolve_hook_candidates(arg_node)
                    dts, trail_type = _extract_trailing_doctypes_and_type(rest_trailers)
                    for hname in names:
                        _record_hook_site(
                            hook_name=hname,
                            node=atom_expr,
                            access_kind="wrapper",
                            active_func=active_func,
                            doctypes=dts,
                            inferred_type=trail_type,
                        )
                    return

        # 4. Variable-aliased hooks dict: hooks.get("x"), hooks["x"], self.hooks.get("x")
        if (
            len(parts) >= 2
            and parts[-1] in ("get", "setdefault")
            and _lookup_hooks_var(".".join(parts[:-1])) == "hooks_dict"
            and first_tok == "("
        ):
            gp, gk, _ = _extract_trailer_args(first_tr)
            key_node = gk.get("key") or (gp[0] if gp else None)
            def_node = gk.get("default") or (gp[1] if len(gp) > 1 else None)
            names, is_loop = _resolve_hook_candidates(key_node)
            if names:
                dts, trail_type = _extract_trailing_doctypes_and_type(trailers[1:])
                for hname in names:
                    _record_hook_site(
                        hook_name=hname,
                        node=atom_expr,
                        access_kind="loop" if is_loop else "var_alias",
                        active_func=active_func,
                        doctypes=dts,
                        default_node=def_node,
                        inferred_type=trail_type,
                    )
            return

        var_key = ".".join(parts)
        if _lookup_hooks_var(var_key) == "hooks_dict":
            if first_tok == "[" and len(first_tr.children) >= 3:
                names, is_loop = _resolve_hook_candidates(first_tr.children[1])
                if names:
                    dts, trail_type = _extract_trailing_doctypes_and_type(trailers[1:])
                    for hname in names:
                        _record_hook_site(
                            hook_name=hname,
                            node=atom_expr,
                            access_kind="loop" if is_loop else "var_alias",
                            active_func=active_func,
                            doctypes=dts,
                            inferred_type=trail_type,
                        )
                return

    def _try_extract_membership_hook(
        comp_node: Any, active_func: FunctionSymbol | None
    ) -> None:
        ch = getattr(comp_node, "children", [])
        if len(ch) != 3:
            return
        op_node = ch[1]
        is_in_op = (
            (op_node.type == "keyword" and op_node.value == "in")
            or (
                op_node.type == "comp_op"
                and "in" in [getattr(c, "value", None) for c in getattr(op_node, "children", [])]
            )
        )
        if not is_in_op:
            return
        lhs, rhs = ch[0], ch[2]
        rhs_is_hooks = _is_bare_get_hooks_call(rhs) or (
            getattr(rhs, "type", None) == "name" and _lookup_hooks_var(rhs.value) == "hooks_dict"
        )
        if not rhs_is_hooks and getattr(rhs, "type", None) == "atom_expr":
            r_parsed = dotted_head(rhs)
            if r_parsed is not None and not r_parsed[1] and _lookup_hooks_var(".".join(r_parsed[0])) == "hooks_dict":
                rhs_is_hooks = True
        if not rhs_is_hooks:
            return
        names, is_loop = _resolve_hook_candidates(lhs)
        for hname in names:
            _record_hook_site(
                hook_name=hname,
                node=comp_node,
                access_kind="loop" if is_loop else "membership",
                active_func=active_func,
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
        spec = reg.py_methods.get(canonical)
        if spec is None:
            if canonical in reg.removed_py_methods:
                analysis.frappe_calls.append(
                    FrappeCallSite(
                        callee=canonical,
                        file_path=file_path,
                        line=start_pos[0],
                        col=start_pos[1],
                        end_line=end_pos[0],
                        end_col=end_pos[1],
                        raw_kwargs={k: v.get_code().strip() for k, v in kwargs.items()},
                        is_incomplete=is_incomplete,
                        in_loop=in_loop,
                        passed_kwarg_names=tuple(dict.fromkeys(kwargs.keys())),
                        positional_count=len(pos_args),
                    )
                )
            return
        if not spec.track_call_sites:
            return
        if spec.is_commit and active_func is not None:
            active_func.calls_db_commit.append(start_pos[0])

        doctype_arg: str | None = None
        doctype_is_dynamic = False
        callable_arg: str | None = None
        hook_arg: str | None = None
        field_args: list[str] = []
        field_spans: list[tuple[str, int, int, int, int]] = []
        filter_field_targets: list[tuple[str | None, str]] = []
        filter_field_spans: list[tuple[str | None, str, int, int, int, int]] = []
        child_field_targets: list[tuple[str, str]] = []
        child_field_spans: list[tuple[str, str, int, int, int, int]] = []
        sql_unsafe = False
        sql_raw: str | None = None
        is_dict_doc = False
        passed_kwarg_names: list[str] = list(kwargs.keys())

        secondary = []
        for arg_spec in spec.args:
            raw = arg_spec.resolve_node(pos_args, kwargs)
            node = bindings.value(raw)
            if not arg_spec.primary_doctype:
                if secondary_dt := _safe_string_literal(node):
                    secondary.append(secondary_dt)
                continue
            if node is None:
                if arg_spec.role in (ArgRole.DOCTYPE, ArgRole.SINGLE_DOCTYPE) and raw is not None:
                    doctype_is_dynamic = True
                if arg_spec.role in (ArgRole.DOCTYPE, ArgRole.SINGLE_DOCTYPE) and spec.allows_dict_doc and not pos_args:
                    is_dict_doc = True
                continue

            if arg_spec.role == ArgRole.SQL_QUERY:
                sql_raw = node.get_code().strip()
                sql_unsafe = _is_unsafe_sql_node(node)
            elif arg_spec.role == ArgRole.CALLABLE:
                resolved_callable, _ = _resolve_string_or_const(node)
                if resolved_callable is not None:
                    callable_arg = resolved_callable
            elif arg_spec.role == ArgRole.CALLABLE_ARGS:
                if node.type == "atom":
                    ch_a = getattr(node, "children", [])
                    if ch_a and getattr(ch_a[0], "value", None) == "{" and len(ch_a) >= 3:
                        for key_item in (_safe_string_literal(k) for k in string_nodes(node, bindings)):
                            if key_item not in passed_kwarg_names:
                                passed_kwarg_names.append(key_item)
            elif arg_spec.role == ArgRole.HOOK_NAME:
                resolved_hook, _ = _resolve_string_or_const(node)
                if resolved_hook is not None:
                    hook_arg = resolved_hook
            elif arg_spec.role in (ArgRole.DOCTYPE, ArgRole.SINGLE_DOCTYPE):
                if (
                    spec.allows_dict_doc
                    and node.type == "atom"
                    and getattr(node, "children", None)
                    and getattr(node.children[0], "value", None) == "{"
                ):
                    is_dict_doc = True
                    for raw_k, raw_v in dict_entries(node):
                        k_node = bindings.value(raw_k)
                        k_name = _safe_string_literal(k_node)
                        if not k_name or k_name == "doctype":
                            continue
                        field_args.append(k_name)
                        field_spans.append((
                            k_name,
                            raw_k.start_pos[0],
                            raw_k.start_pos[1],
                            raw_k.end_pos[0],
                            raw_k.end_pos[1],
                        ))
                        v_node = bindings.value(raw_v)
                        if v_node is not None and getattr(v_node, "type", None) == "atom":
                            v_rows = _extract_list_elements(v_node) if getattr(v_node.children[0], "value", None) in ("[", "(") else [v_node]
                            for row in v_rows:
                                row_val = bindings.value(row)
                                if row_val is None or getattr(row_val, "type", None) != "atom" or not getattr(row_val, "children", None) or getattr(row_val.children[0], "value", None) != "{":
                                    continue
                                for ck_raw, _ in dict_entries(row_val):
                                    ck_name = _safe_string_literal(bindings.value(ck_raw))
                                    if not ck_name:
                                        continue
                                    child_field_targets.append((k_name, ck_name))
                                    child_field_spans.append((
                                        k_name,
                                        ck_name,
                                        ck_raw.start_pos[0],
                                        ck_raw.start_pos[1],
                                        ck_raw.end_pos[0],
                                        ck_raw.end_pos[1],
                                    ))
                    node = doctype_node(spec, pos_args, kwargs, bindings)
                resolved_dt, is_dyn = _resolve_string_or_const(node)
                if resolved_dt is not None:
                    doctype_arg = resolved_dt
                elif is_dyn:
                    doctype_is_dynamic = True
            elif arg_spec.role in (ArgRole.FIELD, ArgRole.FIELDS, ArgRole.TABLE_FIELD, ArgRole.FIELD_VALUE_MAP):
                for item in string_nodes(node, bindings):
                    if name := _safe_string_literal(item):
                        field_args.append(name)
                        field_spans.append((
                            name,
                            item.start_pos[0],
                            item.start_pos[1],
                            item.end_pos[0],
                            item.end_pos[1],
                        ))
            elif arg_spec.role == ArgRole.FILTERS:
                if node.type == "atom":
                    for dt_token, field_token in filter_nodes(node, bindings):
                        dt_override = _safe_string_literal(dt_token)
                        fname = _safe_string_literal(field_token)
                        if not fname:
                            continue
                        filter_field_targets.append((dt_override, fname))
                        filter_field_spans.append((
                            dt_override,
                            fname,
                            field_token.start_pos[0],
                            field_token.start_pos[1],
                            field_token.end_pos[0],
                            field_token.end_pos[1],
                        ))
                        if dt_override is None:
                            field_args.append(fname)
                            field_spans.append((
                                fname,
                                field_token.start_pos[0],
                                field_token.start_pos[1],
                                field_token.end_pos[0],
                                field_token.end_pos[1],
                            ))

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
                secondary_doctypes=tuple(dict.fromkeys(secondary)),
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
                hook_arg=hook_arg,
                child_field_targets=tuple(dict.fromkeys(child_field_targets)),
                field_spans=tuple(field_spans),
                filter_field_spans=tuple(filter_field_spans),
                child_field_spans=tuple(child_field_spans),
            )
        )

    def _record_doc_method_call(m):
        dt = m.receiver[0]
        spec = reg.doc_methods.get(m.name)
        if not spec and m.name not in reg.removed_doc_methods:
            return
        canonical = (spec.alias_of or spec.name) if spec else m.name
        fields, tables, children = [], [], []
        field_spans: list[tuple[str, int, int, int, int]] = []
        child_spans: list[tuple[str, str, int, int, int, int]] = []
        table = table_argument(spec, m.pos, m.kwargs, bindings) if spec else None
        for arg in spec.args if spec else ():
            node = bindings.value(arg.resolve_node(m.pos, m.kwargs))
            if node is None:
                continue
            if arg.role == ArgRole.CHILD_ROW_DICT and table:
                for row in _extract_list_elements(node) or [node]:
                    for key, _ in dict_entries(bindings.value(row)):
                        if value := _safe_string_literal(bindings.value(key)):
                            children.append((table, value))
                            child_spans.append((table, value, key.start_pos[0], key.start_pos[1], key.end_pos[0], key.end_pos[1]))
            elif arg.role == ArgRole.FILTERS:
                # Document.get treats non-dict arguments as defaults.
                if table and child_doctype(schema_merger, dt, table):
                    for key, _ in dict_entries(node):
                        if value := _safe_string_literal(bindings.value(key)):
                            children.append((table, value))
                            child_spans.append((table, value, key.start_pos[0], key.start_pos[1], key.end_pos[0], key.end_pos[1]))
            elif arg.role == ArgRole.TABLE_FIELD:
                if value := _safe_string_literal(node):
                    tables.append(value)
                    field_spans.append((value, node.start_pos[0], node.start_pos[1], node.end_pos[0], node.end_pos[1]))
            elif arg.role in (ArgRole.FIELD, ArgRole.FIELDS, ArgRole.FIELD_VALUE_MAP):
                if canonical in ("get", "getone") and not _safe_string_literal(node):
                    continue
                for item in string_nodes(node, bindings):
                    if value := _safe_string_literal(item):
                        if canonical == "precision" and table:
                            children.append((table, value))
                            child_spans.append((table, value, item.start_pos[0], item.start_pos[1], item.end_pos[0], item.end_pos[1]))
                        elif canonical != "precision" or spec.resolve_role_node(ArgRole.TABLE_FIELD, m.pos, m.kwargs) is None:
                            fields.append(value)
                            field_spans.append((value, item.start_pos[0], item.start_pos[1], item.end_pos[0], item.end_pos[1]))
        analysis.frappe_calls.append(FrappeCallSite(
            callee="doc." + m.name, file_path=file_path, is_doc_method=True, doc_method_name=m.name,
            line=m.leaf.start_pos[0], col=m.leaf.start_pos[1],
            end_line=m.opening.parent.end_pos[0], end_col=m.opening.parent.end_pos[1],
            doctype_arg=dt, field_args=tuple(fields), table_field_args=tuple(tables),
            child_field_targets=tuple(children), raw_kwargs={k: v.get_code().strip() for k,v in m.kwargs.items()},
            positional_count=len(m.pos), passed_kwarg_names=tuple(m.kwargs),
            field_spans=tuple(field_spans), child_field_spans=tuple(child_spans),
        ))

    def _try_extract_call(
        atom_expr: Any, active_func: FunctionSymbol | None, in_loop: bool
    ) -> None:
        for member in expression_members(atom_expr, bindings, reg, controller=controller_doctype,
                                         events=doc_event_doctypes, merger=schema_merger):
            if member.receiver and member.opening:
                _record_doc_method_call(member)
        call = call_parts(atom_expr, bindings)
        if not call or (call[0] not in reg.py_methods and call[0] not in reg.removed_py_methods):
            return
        canonical, call_trailer = call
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
        for callee, start, _, pos, kwargs in _incomplete_calls(error_node, bindings):
            _record_frappe_call(
                callee,
                start,
                error_node.end_pos,
                pos,
                kwargs,
                True,
                active_func,
                in_loop=in_loop,
            )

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
        if ntype in ("import_name", "import_from"):
            if active_func is None and active_class is None:
                analysis.imports.update(import_paths(node))
            return
        if ntype == "expr_stmt":
            _record_const_assign(node, is_module=(active_class is None and active_func is None))
        if ntype == "atom_expr":
            candidate = call_parts(node, bindings)
            if candidate and "." in candidate[0]:
                args, kwargs, _ = _extract_trailer_args(candidate[1])
                positional = [_safe_string_literal(bindings.value(arg)) for arg in args]
                keywords = {
                    name: value for name, arg in kwargs.items()
                    if (value := _safe_string_literal(bindings.value(arg))) is not None
                }
                if any(positional) or keywords:
                    analysis.wrapper_candidates.append({
                        "callee": candidate[0], "pos": positional, "kw": keywords,
                        "line": node.start_pos[0], "col": node.start_pos[1],
                        "symbol": active_func.qualname if active_func else (active_class.name if active_class else None),
                        "expr": _compact_call_expr(node),
                    })
            _try_extract_call(node, active_func, in_loop)
            _try_extract_hook_access(node, active_func)
        elif ntype == "comparison":
            _try_extract_membership_hook(node, active_func)
        elif ntype == "error_node":
            _try_extract_error_node_calls(node, active_func, in_loop)

        if ntype == "for_stmt":
            ch = getattr(node, "children", [])
            pushed_loop = False
            if len(ch) >= 4 and getattr(ch[1], "type", None) == "name":
                seq = _resolve_string_sequence(ch[3])
                if seq:
                    loop_seq_scopes.append({ch[1].value: seq})
                    pushed_loop = True
            try:
                for sub in ch:
                    _visit(
                        sub,
                        active_class=active_class,
                        active_func=active_func,
                        loop_depth=loop_depth + 1,
                        depth=depth + 1,
                    )
            finally:
                if pushed_loop:
                    loop_seq_scopes.pop()
            return

        if ntype == "while_stmt":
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
            decs, _, _ = _extract_decorators(node, bindings)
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
            hooks_var_scopes.append({})
            try:
                for ch in getattr(node, "children", []):
                    _visit(ch, active_class=cls_sym, active_func=None, loop_depth=0, depth=depth + 1)
            finally:
                hooks_var_scopes.pop()
            return

        if ntype == "funcdef":
            fname = node.name.value if getattr(node, "name", None) else "<anonymous>"
            if active_class is not None and fname == "__init__":
                try:
                    from .ast_indexer import _extract_init_runtime_fields_from_fn

                    parsed_init = ast.parse(textwrap.dedent(node.get_code()))
                    for init_stmt in parsed_init.body:
                        if isinstance(init_stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            active_class.runtime_fields.extend(
                                _extract_init_runtime_fields_from_fn(
                                    init_stmt,
                                    file_path,
                                    line_offset=node.start_pos[0] - 1,
                                )
                            )
                except SyntaxError:
                    pass
            qual = f"{active_class.name}.{fname}" if active_class is not None else fname
            decs, is_wl, allow_guest = _extract_decorators(node, bindings)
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
            hooks_var_scopes.append({})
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
                hooks_var_scopes.pop()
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


def extract_wrapper_hook_calls(
    code: str,
    file_path: str,
    wrapper_map: dict[str, tuple[int, str]],
    py_version: tuple[int, int] = (3, 12),
) -> list[HookCallSite]:
    """Resolve calls to cross-module get_hooks wrapper functions in *code*."""
    if not wrapper_map or not code:
        return []
    source = python_source(code, py_version)
    tree, bindings = source.tree, source.bindings
    results: list[HookCallSite] = []

    def _walk(node: parso.tree.NodeOrLeaf, active_qual: str | None = None) -> None:
        ntype = node.type
        if ntype == "atom_expr":
            call = call_parts(node, bindings)
            if call and (spec := wrapper_map.get(call[0])) is not None:
                p_idx, p_name = spec
                pos_args, kwargs, _ = _extract_trailer_args(call[1])
                arg_node = kwargs.get(p_name) or (pos_args[p_idx] if len(pos_args) > p_idx else None)
                hook_val = _safe_string_literal(bindings.value(arg_node))
                if hook_val:
                    results.append(
                        HookCallSite(
                            hook_name=hook_val.strip(),
                            file_path=file_path,
                            line=node.start_pos[0],
                            col=node.start_pos[1],
                            end_line=node.end_pos[0],
                            end_col=node.end_pos[1],
                            access_kind="wrapper",
                            symbol=active_qual,
                            call_expr=_compact_call_expr(node),
                        )
                    )
        if ntype == "funcdef":
            fname = node.name.value if getattr(node, "name", None) else "<anonymous>"
            for ch in getattr(node, "children", []):
                _walk(ch, active_qual=f"{active_qual}.{fname}" if active_qual else fname)
            return
        if ntype == "classdef":
            cname = node.name.value if getattr(node, "name", None) else "<anonymous>"
            for ch in getattr(node, "children", []):
                _walk(ch, active_qual=cname)
            return
        for ch in getattr(node, "children", []):
            _walk(ch, active_qual=active_qual)

    _walk(tree)
    return results


@dataclass
class _DelimFrame:
    kind: str
    index: int = 0
    after_colon: bool = False
    first: str | None = None
    keys: tuple[str, ...] = ()
    current_key: str | None = None
    doctype_value: str | None = None


def _cursor_state(text):
    """Read only the call prefix. Unclosed strings are normal while editing."""
    stack = [_DelimFrame("(")]
    passed = set()
    kw = quote = None
    buf = ""
    positional = i = 0
    while i < len(text):
        ch = text[i]
        frame = stack[-1]
        if quote:
            if ch == "\n" and len(quote) == 1:
                return None
            if text.startswith(quote, i):
                i += len(quote)
                if frame.index == 0 and frame.first is None:
                    frame.first = buf
                if frame.kind == "{":
                    if not frame.after_colon:
                        frame.keys += (buf,)
                        frame.current_key = buf
                    elif frame.current_key == "doctype" and frame.doctype_value is None:
                        frame.doctype_value = buf
                else:
                    frame.keys += (buf,)
                quote = None
                buf = ""
                continue
            if ch == "\\" and i+1 < len(text):
                i += 1
            buf += text[i]
        elif ch in "'\"":
            quote = ch*3 if text.startswith(ch*3, i) else ch
            i += len(quote)-1
            buf = ""
        elif ch == "#":
            i = text.find("\n", i)
            if i < 0:
                return None
        elif ch in "([{":
            stack.append(_DelimFrame(ch))
            buf = ""
        elif ch in ")]}":
            if len(stack) == 1 or stack[-1].kind != {")": "(", "]": "[", "}": "{"}[ch]:
                return None
            stack.pop()
            buf = ""
        elif ch == ":" and frame.kind == "{":
            frame.after_colon = True
            buf = ""
        elif ch == ",":
            frame.index += 1
            frame.after_colon = False
            if frame.kind == "{":
                frame.current_key = None
            if len(stack) == 1:
                if kw is None:
                    positional += 1
                kw = None
            buf = ""
        elif ch == "=" and len(stack) == 1 and buf.strip().isidentifier():
            kw = buf.strip()
            passed.add(kw)
            buf = ""
        else:
            buf += ch
        i += 1
    return stack, kw, passed, positional, bool(quote), buf if quote else buf.strip()


def extract_call_at_position(
    source: str, line_1based: int, col_0based: int, py_version=(3, 12), *,
    registry=None, controller_doctype=None, doc_event_doctypes=None, schema_merger=None,
) -> CursorCallContext | None:
    reg = registry or DEFAULT_REGISTRY
    parsed = python_source(source, py_version)
    bindings = parsed.bindings
    cursor = (line_1based, col_0based)
    best = None
    innermost_open = None

    def visit(node):
        nonlocal best, innermost_open
        if node.start_pos > cursor:
            return
        if (node.type == "trailer" and node.children[0] == "("
                and node.start_pos < cursor < node.end_pos):
            if innermost_open is None or node.start_pos > innermost_open:
                innermost_open = node.start_pos
        if node.type in ("atom_expr", "error_node"):
            for member in expression_members(node, bindings, reg, controller=controller_doctype,
                                             events=doc_event_doctypes, merger=schema_merger):
                op = member.opening
                if not op or op.start_pos >= cursor:
                    continue
                if op.parent.type == "trailer" and op.parent.end_pos <= cursor:
                    continue
                if best is None or best.opening.start_pos < op.start_pos:
                    best = member
        for child in getattr(node, "children", ()):
            if child.end_pos >= cursor or child.type == "error_node":
                visit(child)

    visit(parsed.tree)
    if not best or (innermost_open and innermost_open > best.opening.start_pos):
        return None
    spec = (reg.doc_methods if best.receiver else reg.py_methods).get(best.name)
    if not spec:
        return None
    lines = parsed.lines
    line, col = best.opening.start_pos
    chunk = list(lines[line-1:line_1based])
    if chunk and line_1based <= len(lines):
        chunk[-1] = chunk[-1][:col_0based]
    state = _cursor_state("".join(chunk)[col+1:])
    if not state:
        return None
    stack, kw, passed, positional, quoted, prefix = state
    index = stack[0].index + 1
    frames = stack[1:]
    frame = stack[-1]
    kind = None
    if frames:
        if frame.kind == "{":
            kind = "dict_value" if frame.after_colon else "dict_key"
        elif len(frames) > 1 and frames[-2].kind == "{" and frames[-2].after_colon:
            kind = "dict_value"
        else:
            kind = "list" if len(frames) == 1 else "nested_list"
    role = spec.role_at_cursor(index, kw)
    fields = kind == "list" and role in (ArgRole.FIELD, ArgRole.FIELDS)
    table = child = None
    is_dict_doc = False
    dict_doc_slot: str | None = None
    if best.receiver:
        dt = best.receiver[0]
        table = table_argument(spec, best.pos, best.kwargs, bindings)
        child = child_doctype(schema_merger, dt, table)
    else:
        dt = _safe_string_literal(doctype_node(spec, best.pos, best.kwargs, bindings))
        if getattr(spec, "allows_dict_doc", False) and index == 1 and kw is None and frames and frames[0].kind == "{":
            is_dict_doc = True
            if not dt and frames[0].doctype_value:
                dt = frames[0].doctype_value
            if len(frames) == 1:
                if frames[0].after_colon and frames[0].current_key == "doctype":
                    dict_doc_slot = "doctype_value"
                elif not frames[0].after_colon:
                    dict_doc_slot = "field_key"
            elif (
                len(frames) == 2
                and frames[0].after_colon
                and frames[1].kind == "{"
                and not frames[1].after_colon
            ) or (
                len(frames) == 3
                and frames[0].after_colon
                and frames[1].kind == "["
                and frames[2].kind == "{"
                and not frames[2].after_colon
            ):
                table = frames[0].current_key
                child = child_doctype(schema_merger, dt, table)
                dict_doc_slot = "child_field_key"
    container_length = None
    if frames and frame.kind in "[(" and role == ArgRole.FILTERS and cursor <= parsed.tree.end_pos:
        leaf = parsed.tree.get_leaf_for_position(cursor)
        atom = leaf.search_ancestor("atom") if leaf else None
        if atom and atom.children[0] in ("[", "(") and atom.children[-1] in ("]", ")"):
            container_length = len(_extract_list_elements(atom))
    existing = frame.keys if fields or kind == "dict_key" else ()
    if fields:
        field_node = spec.resolve_role_node(role, best.pos, best.kwargs)
        existing += tuple(v for item in string_nodes(field_node, bindings)
                          if (v := _safe_string_literal(item)) and not item.start_pos <= cursor <= item.end_pos)
    return CursorCallContext(
        callee="doc." + best.name if best.receiver else best.name,
        arg_index=index, active_kwarg=kw, doctype_arg=dt, prefix=prefix, within_string=quoted,
        in_fields_list=fields, existing_fields=existing, is_doc_method=bool(best.receiver),
        doc_method_name=best.name if best.receiver else None, table_field_arg=table,
        child_doctype_arg=child, container_kind=kind,
        list_item_index=frame.index if frames and frame.kind in "[(" else None,
        list_first_string=frame.first, passed_kwargs=tuple(sorted(passed.union(best.kwargs))),
        positional_count=positional, container_length=container_length,
        in_filter_value=(
            False
            if is_dict_doc
            else (
                len(frames) > 2
                or (kind == "dict_key" and any(f.after_colon for f in frames[:-1]))
                or (len(frames) == 2 and frames[0].index >= 2 and frames[0].first is not None)
            )
        ),
        dict_doc_slot=dict_doc_slot,
        is_dict_doc=is_dict_doc,
    )


@dataclass(frozen=True)
class CallHoverTarget:
    kind: str
    name: str
    doctype: str | None = None


def extract_python_call_hover_target(source, line_1based, col_0based, *, controller_doctype=None,
                                     doc_event_doctypes=None, schema_merger=None,
                                     py_version=(3, 12), registry=None):
    reg = registry or DEFAULT_REGISTRY
    parsed = python_source(source, py_version)
    cursor = (line_1based, col_0based)
    if cursor > parsed.tree.end_pos:
        return None
    leaf = parsed.tree.get_leaf_for_position(cursor)
    if leaf and leaf.end_pos == cursor:
        leaf = leaf.get_next_leaf()
    if not leaf or leaf.type != "name" or not leaf.start_pos <= cursor < leaf.end_pos:
        return None
    expr = leaf.search_ancestor("atom_expr", "error_node")
    if not expr:
        return None
    for m in expression_members(expr, parsed.bindings, reg, controller=controller_doctype,
                                events=doc_event_doctypes, merger=schema_merger):
        if m.leaf is not leaf:
            continue
        if m.receiver:
            if m.opening and (m.name in reg.doc_methods or m.name in reg.removed_doc_methods):
                return CallHoverTarget("doc_method", m.name, m.receiver[0])
            if not m.opening:
                return CallHoverTarget("doc_field", m.name, m.receiver[0])
        elif m.opening and (m.name in reg.py_methods or m.name in reg.removed_py_methods):
            spec = reg.py_methods.get(m.name)
            dt = _safe_string_literal(doctype_node(spec, m.pos, m.kwargs, parsed.bindings)) if spec else None
            return CallHoverTarget("py_method", m.name, dt)
    return None


_ATTR_CURSOR_RE = re.compile(r"(?<![\w.])([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z0-9_]*)$")


def document_type(rhs_node, bindings, *, registry=None):
    resolved = receiver_type(rhs_node, bindings, registry or DEFAULT_REGISTRY)
    return resolved[0] if resolved else None


def child_doctype(merger, dt, key):
    if not (merger and dt and key):
        return None
    schema = merger.get_effective_doctype(dt, include_child_tables=False, include_behavior=False)
    field = schema.fields.get(key) if schema else None
    return field.options if field and field.fieldtype in ("Table", "Table MultiSelect") else None


def query_table_type(head, bindings, registry):
    value = bindings.value(head)
    if getattr(value, "type", None) != "atom_expr":
        return None
    parsed = dotted_head(value)
    call = call_parts(value, bindings)
    if not parsed or len(parsed[1]) != 1 or not call or call[0] != "frappe.qb.DocType":
        return None
    spec = registry.py_methods.get(call[0])
    if not spec:
        return None
    pos, kwargs, _ = _extract_trailer_args(call[1])
    return _safe_string_literal(doctype_node(spec, pos, kwargs, bindings))


def table_argument(spec, pos, kwargs, bindings):
    role = ArgRole.FIELD if (spec.alias_of or spec.name) in ("get", "getone") else ArgRole.TABLE_FIELD
    return _safe_string_literal(bindings.value(spec.resolve_role_node(role, pos, kwargs)))


@dataclass
class _Member:
    leaf: Any
    name: str
    receiver: tuple[str, bool] | None
    opening: Any
    pos: list
    kwargs: dict
    result: tuple[str, bool] | None = None


def expression_members(expr, bindings, registry, *, controller=None, events=None, merger=None,
                       depth=0, iterate=False):
    """Walk a name and its trailers once, stopping inference at unknown results."""
    if depth > 8:
        return
    nodes = expr.children
    context = dict(controller=controller, events=events, merger=merger, depth=depth + 1)
    for start, head in enumerate(nodes):
        if head.type != "name":
            continue
        i = start + 1
        parts = [head.value]
        leaf = head
        while i < len(nodes) and nodes[i].type == "trailer" and nodes[i].children[0] == ".":
            leaf = nodes[i].children[1]
            parts.append(leaf.value)
            i += 1
        name = bindings.canonical(head, parts)
        receiver = None
        if len(parts) == 2 and not name:
            receiver = receiver_type(head, bindings, registry, **context)
            name = leaf.value
        elif not name and len(parts) == 1:
            bound = bindings.value(head)
            parsed = dotted_head(bound)
            if parsed and len(parsed[0]) == 2 and not parsed[1]:
                receiver = receiver_type(bound.children[0], bindings, registry, **context)
                name = parsed[0][1]
        while True:
            trailer = nodes[i] if i < len(nodes) else None
            opening = None
            pos, kwargs = [], {}
            if trailer is not None and trailer.type == "trailer" and trailer.children[0] == "(":
                opening = trailer.children[0]
                pos, kwargs, _ = _extract_trailer_args(trailer)
            elif trailer == "(":
                opening = trailer
                # Completed arguments in an error node may be separate siblings.
                completed = []
                for idx in range(i + 1, len(nodes), 2):
                    item = nodes[idx]
                    if idx + 1 < len(nodes) and nodes[idx + 1] != ",":
                        break
                    completed.extend(item.children if item.type == "arglist" else (item,))
                pos, kwargs = _argument_items(completed)
            member = _Member(leaf, name, receiver, opening, pos, kwargs)
            if receiver:
                spec = registry.doc_methods.get(name)
                if opening and spec and spec.returns_doc:
                    member.result = receiver
                elif opening and spec and (spec.returns_child_doc or (iterate and name == "get")):
                    child = child_doctype(merger, receiver[0], table_argument(spec, pos, kwargs, bindings))
                    if child:
                        member.result = (child, True)
                elif not opening and iterate:
                    child = child_doctype(merger, receiver[0], name)
                    if child:
                        member.result = (child, True)
            elif opening and name == "frappe.copy_doc" and name in registry.doc_returning_calls:
                member.result = receiver_type(pos[0] if pos else kwargs.get("doc"), bindings, registry, **context)
            elif opening and name in registry.doc_returning_calls:
                if name != "frappe.get_docs" or iterate:
                    dt = _safe_string_literal(doctype_node(registry.py_methods[name], pos, kwargs, bindings))
                    if not dt and pos and name in ("frappe.get_doc", "frappe.get_cached_doc"):
                        member.result = receiver_type(pos[0], bindings, registry, **context)
                    as_dict = kwargs.get("as_dict") if name == "frappe.new_doc" else None
                    if dt and (as_dict is None or getattr(bindings.value(as_dict), "value", None) in ("False", "0")):
                        member.result = (dt, False)
            yield member
            i += 1
            if not opening or trailer == "(" or i >= len(nodes):
                break
            if nodes[i].type != "trailer" or nodes[i].children[0] != ".":
                yield _Member(leaf, "", None, None, [], {})
                break
            receiver = member.result
            leaf = nodes[i].children[1]
            name = leaf.value if receiver else ""
            i += 1
        if expr.type != "error_node":
            break


def method_class(fn: Any) -> Any:
    """A nested function inside a method is not itself a method."""
    parent = fn.search_ancestor("funcdef", "classdef")
    return parent if parent and parent.type == "classdef" else None


def receiver_type(
    head: Any,
    bindings: Bindings,
    registry: VersionedRegistry,
    *,
    controller: str | dict[str, str] | None = None,
    events: dict[str, str] | None = None,
    merger: Any = None,
    depth: int = 0,
) -> tuple[str, bool] | None:
    """Resolve only the binding visible at this use, including a child-table iteration."""
    if depth > 8:
        return None
    value = bindings.value(head)
    if getattr(value, "type", None) == "param":
        fn = value.parent.parent
        if fn.type != "funcdef" or fn.get_params()[0] is not value:
            return None
        cls = method_class(fn)
        if controller and cls and value.name.value == "self":
            dt = controller.get(cls.name.value) if isinstance(controller, dict) else controller
            if dt:
                return dt, False
        if events:
            qual = f"{cls.name.value}.{fn.name.value}" if cls else fn.name.value
            if dt := events.get(qual):
                return dt, False
        return None
    iterate = getattr(value, "type", None) == "for_stmt"
    if iterate:
        value = bindings.value(value.children[3])
    if getattr(value, "type", None) != "atom_expr":
        return None
    last = None
    for last in expression_members(value, bindings, registry, controller=controller, events=events,
                                   merger=merger, depth=depth, iterate=iterate):
        pass
    if not last or (iterate and last.name != "frappe.get_docs" and last.opening and last.name != "get"):
        return None
    return last.result


def extract_python_attribute_context(
    source: str,
    line_1based: int,
    col_0based: int,
    *,
    controller_doctype: str | dict[str, str] | None = None,
    doc_event_doctypes: dict[str, str] | None = None,
    schema_merger: Any = None,
    py_version: tuple[int, int] = (3, 12),
    registry: VersionedRegistry | None = None,
) -> AttributeCursorContext | None:
    """Infer DocType for `<var>.<prefix>` at cursor via controller, doc_events, assignments, and loops."""
    reg = registry or DEFAULT_REGISTRY
    lines = source.splitlines()
    if not (1 <= line_1based <= len(lines)):
        return None
    before_cursor = lines[line_1based - 1][:col_0based]
    m = _ATTR_CURSOR_RE.search(before_cursor)
    if not m:
        return None
    var_name, prefix = m.group(1), m.group(2)

    parsed = python_source(source, py_version)
    tree, bindings = parsed.tree, parsed.bindings
    head = tree.get_leaf_for_position((line_1based, m.start(1) + 1))
    if head is None or head.type != "name" or head.value != var_name:
        return None
    resolved = receiver_type(
        head, bindings, reg, controller=controller_doctype, events=doc_event_doctypes, merger=schema_merger
    )
    query_table = resolved is None
    if query_table:
        # A query table exposes columns but never Document methods.
        dt = query_table_type(head, bindings, reg)
        if not dt:
            return None
        resolved = (dt, False)
    return AttributeCursorContext(
        var_name=var_name,
        doctype=resolved[0],
        prefix=prefix,
        is_child_row=resolved[1],
        query_table=query_table,
    )

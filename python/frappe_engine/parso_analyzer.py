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
    HookCallSite,
    HookWrapperSpec,
    ParamInfo,
    PythonFileAnalysis,
    SyntaxErrorInfo,
)
from .python_source import Bindings, PythonSource, dotted_head, get_parso_grammar, import_paths, python_source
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


@dataclass(frozen=True)
class AttributeCursorContext:
    """Attribute access context (<var>.<prefix>) with statically inferred DocType."""

    var_name: str
    doctype: str
    prefix: str
    is_child_row: bool = False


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
    return bindings.canonical(expr.children[0], parts), trailers[0]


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
) -> PythonFileAnalysis:
    """Parse *code* with parso and extract symbols and Frappe API call sites safely."""
    source = python_source(code, py_version)
    reg = registry or DEFAULT_REGISTRY
    if reg is not DEFAULT_REGISTRY:
        return _analyze_source(source, file_path, registry=reg)
    with source.lock:
        if source.analysis is None or source.analysis.file_path != file_path:
            source.analysis = _analyze_source(source, file_path, registry=reg)
        return source.analysis


def _analyze_source(
    source: PythonSource,
    file_path: str,
    *,
    registry: VersionedRegistry | None = None,
) -> PythonFileAnalysis:
    reg = registry or DEFAULT_REGISTRY
    tree, bindings = source.tree, source.bindings
    grammar = get_parso_grammar(source.version)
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
        filter_field_targets: list[tuple[str | None, str]] = []
        sql_unsafe = False
        sql_raw: str | None = None
        is_dict_doc = False
        passed_kwarg_names: list[str] = list(kwargs.keys())

        for arg_spec in spec.args:
            raw = arg_spec.resolve_node(pos_args, kwargs)
            node = bindings.value(raw)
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
                    field_args.extend(k for key in string_nodes(node, bindings) if (k := _safe_string_literal(key)) and k != "doctype")
                    node = doctype_node(spec, pos_args, kwargs, bindings)
                resolved_dt, is_dyn = _resolve_string_or_const(node)
                if resolved_dt is not None:
                    doctype_arg = resolved_dt
                elif is_dyn:
                    doctype_is_dynamic = True
            elif arg_spec.role in (ArgRole.FIELD, ArgRole.FIELDS, ArgRole.TABLE_FIELD, ArgRole.FIELD_VALUE_MAP):
                field_args.extend(name for item in string_nodes(node, bindings) if (name := _safe_string_literal(item)))
            elif arg_spec.role == ArgRole.FILTERS:
                if node.type == "atom":
                    for dt_token, field_token in filter_nodes(node, bindings):
                        dt_override = _safe_string_literal(dt_token)
                        fname = _safe_string_literal(field_token)
                        if not fname:
                            continue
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
                hook_arg=hook_arg,
            )
        )

    def _try_extract_call(
        atom_expr: Any, active_func: FunctionSymbol | None, in_loop: bool
    ) -> None:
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
                    canonical = bindings.canonical(ch, name_parts)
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
        if ntype in ("import_name", "import_from"):
            if active_func is None and active_class is None:
                analysis.imports.update(import_paths(node))
            return
        if ntype == "expr_stmt":
            _record_const_assign(node, is_module=(active_class is None and active_func is None))
        if ntype == "atom_expr":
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
            parsed = dotted_head(node)
            if parsed is not None and parsed[1]:
                parts, trailers = parsed
                tr0 = trailers[0]
                if getattr(tr0, "children", None) and getattr(tr0.children[0], "value", None) == "(":
                    canonical = bindings.canonical(node.children[0], parts)
                    spec = wrapper_map.get(canonical)
                    if spec is not None:
                        p_idx, p_name = spec
                        pos_args, kwargs, _ = _extract_trailer_args(tr0)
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


def extract_call_at_position(
    source: str,
    line_1based: int,
    col_0based: int,
    py_version: tuple[int, int] = (3, 12),
    *,
    registry: VersionedRegistry | None = None,
) -> CursorCallContext | None:
    """Locate the innermost Frappe call surrounding *(line_1based, col_0based)* via parso."""
    reg = registry or DEFAULT_REGISTRY
    parsed = python_source(source, py_version)
    tree, bindings = parsed.tree, parsed.bindings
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
                            best_callee = bindings.canonical(children[0], name_parts)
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
                            best_callee = bindings.canonical(ch, name_parts)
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
    callee_spec = reg.py_methods.get(callee)
    dt_node = (
        callee_spec.resolve_role_node(ArgRole.DOCTYPE, pos_args, kwargs)
        if callee_spec is not None and callee_spec.has_doctype_role()
        else (kwargs.get("doctype") or (pos_args[0] if pos_args else None))
    )
    doctype_arg = _safe_string_literal(doctype_node(callee_spec, pos_args, kwargs, bindings) if callee_spec else bindings.value(dt_node))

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
            cursor_role = (
                callee_spec.role_at_cursor(arg_index, active_kwarg)
                if callee_spec is not None
                else None
            )
            if re.search(r"(?:fields|fieldname|field)\s*=\s*$", buf_str) or (
                cursor_role in ("field", "fields")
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
        field_node = None
        if callee_spec is not None:
            field_node = callee_spec.resolve_role_node(
                "fields", pos_args, kwargs
            ) or callee_spec.resolve_role_node("field", pos_args, kwargs)
        if field_node is None:
            field_node = (
                kwargs.get("fields")
                or kwargs.get("fieldname")
                or (pos_args[2] if len(pos_args) >= 3 else None)
            )
        if field_node is not None:
            existing_fields = tuple(value for item in string_nodes(field_node, bindings) if (value := _safe_string_literal(item)))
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


def document_type(
    rhs_node: Any,
    bindings: Bindings,
    *,
    registry: VersionedRegistry | None = None,
) -> str | None:
    reg = registry or DEFAULT_REGISTRY
    rhs_node = bindings.value(rhs_node)
    if getattr(rhs_node, "type", None) != "atom_expr":
        return None
    call = call_parts(rhs_node, bindings)
    if not call or call[0] not in reg.doc_returning_calls | {"frappe.qb.DocType", "frappe.get_docs"}:
        return None
    spec = reg.py_methods.get(call[0])
    if spec is None:
        return None
    parsed = dotted_head(rhs_node)
    if not parsed or len(parsed[1]) != 1:
        return None
    pos, kwargs, _ = _extract_trailer_args(call[1])
    return _safe_string_literal(doctype_node(spec, pos, kwargs, bindings))


def extract_python_attribute_context(
    source: str,
    line_1based: int,
    col_0based: int,
    *,
    controller_doctype: str | None = None,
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
                dt = document_type(ch[2], bindings, registry=reg)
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

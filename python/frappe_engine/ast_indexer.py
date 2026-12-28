"""Fast CPython C-AST indexer for bulk workspace Python indexing.

CPython's built-in `ast.parse()` is ~50-100x faster than pure-Python `parso.parse()`
on syntactically valid Python files on disk. During cold workspace indexing of
thousands of Frappe/ERPNext `.py` files, this module extracts the exact same
`PythonFileAnalysis` fields needed by `_summarize_python_text` (`imports`,
`module_vars`, `functions`, `classes`, `frappe_calls`).

Files containing syntax errors or hook-consumer calls (`get_hooks`/`get_app_hooks`)
return `None` so callers seamlessly fall back to `parso_analyzer.analyze_python`.
"""

from __future__ import annotations

import ast
from typing import Any

from .models import (
    ClassSymbol,
    FrappeCallSite,
    FunctionSymbol,
    ParamInfo,
    PythonFileAnalysis,
    RuntimeField,
)
from .registry import DEFAULT_REGISTRY, VersionedRegistry

_HOOK_CONSUMER_MARKERS = ("get_hooks", "get_app_hooks", "get_all_hooks")


def _expr_to_dotted(node: ast.AST | None) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = _expr_to_dotted(node.value)
        return f"{prefix}.{node.attr}" if prefix else None
    return None


def _safe_unparse(node: ast.AST | None) -> str | None:
    if node is None:
        return None
    try:
        return ast.unparse(node)
    except Exception:
        return None


def _const_str(node: ast.AST | None) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _const_primitive(node: ast.AST | None) -> tuple[bool, Any]:
    if isinstance(node, ast.Constant) and isinstance(node.value, (str, int, float, bool, type(None))):
        return True, node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        if isinstance(node.operand, ast.Constant) and isinstance(node.operand.value, (int, float)):
            return True, (-node.operand.value if isinstance(node.op, ast.USub) else node.operand.value)
    return False, None


def _extract_params(args: ast.arguments) -> list[ParamInfo]:
    params: list[ParamInfo] = []
    pos_args = list(args.posonlyargs) + list(args.args)
    defaults = list(args.defaults)
    default_offset = len(pos_args) - len(defaults)
    for idx, arg in enumerate(pos_args):
        default_node = defaults[idx - default_offset] if idx >= default_offset else None
        params.append(
            ParamInfo(
                name=arg.arg,
                annotation=_safe_unparse(arg.annotation),
                default=_safe_unparse(default_node),
                kind="positional",
            )
        )
    if args.vararg is not None:
        params.append(
            ParamInfo(
                name=args.vararg.arg,
                annotation=_safe_unparse(args.vararg.annotation),
                default=None,
                kind="vararg",
            )
        )
    for idx, arg in enumerate(args.kwonlyargs):
        default_node = args.kw_defaults[idx] if idx < len(args.kw_defaults) else None
        params.append(
            ParamInfo(
                name=arg.arg,
                annotation=_safe_unparse(arg.annotation),
                default=_safe_unparse(default_node),
                kind="positional",
            )
        )
    if args.kwarg is not None:
        params.append(
            ParamInfo(
                name=args.kwarg.arg,
                annotation=_safe_unparse(args.kwarg.annotation),
                default=None,
                kind="kwarg",
            )
        )
    return params


def _inspect_decorators(
    decorators: list[ast.expr],
    imports: dict[str, str],
) -> tuple[list[str], bool, bool]:
    dec_names: list[str] = []
    is_whitelisted = False
    allow_guest = False

    for dec in decorators:
        call_node = dec if isinstance(dec, ast.Call) else None
        target = dec.func if call_node is not None else dec
        dotted = _expr_to_dotted(target)
        if not dotted:
            continue
        dec_names.append(dotted)
        resolved = _resolve_callee(dotted, imports)
        if resolved == "frappe.whitelist" or dotted == "whitelist" or dotted.endswith(".whitelist"):
            is_whitelisted = True
            if call_node is not None:
                for kw in call_node.keywords:
                    if kw.arg == "allow_guest" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                        allow_guest = True
                if call_node.args and isinstance(call_node.args[0], ast.Constant) and call_node.args[0].value is True:
                    allow_guest = True

    return dec_names, is_whitelisted, allow_guest


def _resolve_callee(dotted: str, imports: dict[str, str]) -> str:
    head, sep, tail = dotted.partition(".")
    mapped = imports.get(head)
    if mapped:
        return f"{mapped}.{tail}" if sep else mapped
    return dotted


_WRAPPER_COERCIONS = frozenset({"bool", "str", "int", "float", "bytes", "tuple", "list", "set", "cint", "flt", "cstr"})


def _match_self_get_or_pop(expr: ast.AST | None, expected_name: str) -> bool:
    """Return True if *expr* matches ``self.get("<expected_name>", ...)`` or ``self.pop(...)`` (with simple wrappers)."""
    cur = expr
    while cur is not None:
        if isinstance(cur, ast.Call):
            if (
                isinstance(cur.func, ast.Attribute)
                and isinstance(cur.func.value, ast.Name)
                and cur.func.value.id == "self"
                and cur.func.attr in ("get", "pop")
                and cur.args
                and _const_str(cur.args[0]) == expected_name
            ):
                return True
            if (
                isinstance(cur.func, ast.Name)
                and cur.func.id in _WRAPPER_COERCIONS
                and cur.args
            ):
                cur = cur.args[0]
                continue
            return False
        if isinstance(cur, ast.BoolOp) and isinstance(cur.op, ast.Or) and cur.values:
            cur = cur.values[0]
            continue
        if isinstance(cur, ast.IfExp):
            if _match_self_get_or_pop(cur.test, expected_name) or _match_self_get_or_pop(cur.body, expected_name):
                return True
            return False
        return False
    return False


def _extract_init_runtime_fields_from_fn(
    init_fn: ast.FunctionDef | ast.AsyncFunctionDef,
    file_path: str,
    *,
    line_offset: int = 0,
) -> list[RuntimeField]:
    """Extract strict, high-signal runtime fields from a controller ``__init__`` method.

    Only two idioms qualify (preventing bare ``self.get("typo")`` in other methods
    from self-whitelisting typos):
    1. ``self.<k> = self.get("<k>", ...)`` / ``self.pop("<k>", ...)`` (matching LHS & RHS).
    2. ``kwargs.get("<k>", ...)`` / ``kwargs.pop("<k>", ...)`` when ``**kwargs`` is declared.
    """
    kwarg_name = init_fn.args.kwarg.arg if init_fn.args.kwarg is not None else None
    found: dict[str, RuntimeField] = {}

    def _walk(node: ast.AST) -> None:
        if node is not init_fn and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            return
        if isinstance(node, ast.Assign):
            for tgt in node.targets:
                if (
                    isinstance(tgt, ast.Attribute)
                    and isinstance(tgt.value, ast.Name)
                    and tgt.value.id == "self"
                    and _match_self_get_or_pop(node.value, tgt.attr)
                ):
                    found.setdefault(
                        tgt.attr,
                        RuntimeField(
                            fieldname=tgt.attr,
                            source="init_self_get",
                            file_path=file_path,
                            line=node.lineno + line_offset,
                        ),
                    )
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            tgt = node.target
            if (
                isinstance(tgt, ast.Attribute)
                and isinstance(tgt.value, ast.Name)
                and tgt.value.id == "self"
                and _match_self_get_or_pop(node.value, tgt.attr)
            ):
                found.setdefault(
                    tgt.attr,
                    RuntimeField(
                        fieldname=tgt.attr,
                        source="init_self_get",
                        file_path=file_path,
                        line=node.lineno + line_offset,
                    ),
                )
        elif (
            kwarg_name is not None
            and isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == kwarg_name
            and node.func.attr in ("get", "pop")
            and node.args
        ):
            key = _const_str(node.args[0])
            if key and key.isidentifier():
                found.setdefault(
                    key,
                    RuntimeField(
                        fieldname=key,
                        source="init_kwargs",
                        file_path=file_path,
                        line=node.lineno + line_offset,
                    ),
                )
        for child in ast.iter_child_nodes(node):
            _walk(child)

    _walk(init_fn)
    return list(found.values())


def _extract_init_runtime_fields(cls_node: ast.ClassDef, file_path: str) -> list[RuntimeField]:
    for item in cls_node.body:
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name == "__init__":
            return _extract_init_runtime_fields_from_fn(item, file_path)
    return []


def _extract_strings(node: ast.AST | None) -> list[str]:
    if node is None:
        return []
    s = _const_str(node)
    if s is not None:
        return [s]
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        out: list[str] = []
        for elt in node.elts:
            val = _const_str(elt)
            if val is not None:
                out.append(val)
        return out
    return []


def _extract_filter_keys(node: ast.AST | None, doctype: str | None) -> tuple[tuple[str, str], ...]:
    if not doctype or node is None:
        return ()
    targets: list[tuple[str, str]] = []
    if isinstance(node, ast.Dict):
        for k in node.keys:
            ks = _const_str(k)
            if ks:
                targets.append((doctype, ks))
    elif isinstance(node, (ast.List, ast.Tuple)):
        for elt in node.elts:
            if isinstance(elt, (ast.List, ast.Tuple)) and len(elt.elts) >= 3:
                if len(elt.elts) >= 4:
                    dt_s = _const_str(elt.elts[0]) or doctype
                    fn_s = _const_str(elt.elts[1])
                else:
                    dt_s = doctype
                    fn_s = _const_str(elt.elts[0])
                if fn_s:
                    targets.append((dt_s, fn_s))
    return tuple(targets)


def _build_function_symbol(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    file_path: str,
    qualname: str,
    imports: dict[str, str],
) -> FunctionSymbol:
    dec_names, is_wl, allow_guest = _inspect_decorators(node.decorator_list, imports)
    doc = ast.get_docstring(node, clean=False)
    return FunctionSymbol(
        name=node.name,
        qualname=qualname,
        file_path=file_path,
        line=node.lineno,
        col=node.col_offset,
        end_line=node.end_lineno or node.lineno,
        end_col=node.end_col_offset or node.col_offset,
        params=_extract_params(node.args),
        return_annotation=_safe_unparse(node.returns),
        docstring=doc,
        decorators=dec_names,
        is_whitelisted=is_wl,
        allow_guest=allow_guest,
        has_syntax_error=False,
    )


def _extract_tracked_call_site(
    node: ast.Call,
    canonical: str,
    spec: Any,
    *,
    file_path: str,
    arg_role_cls: Any,
) -> FrappeCallSite | None:
    """Build a :class:`FrappeCallSite` for tracked API/DB/role/callable calls (flat control flow)."""
    is_db_api = canonical.startswith("frappe.db.")
    is_only_for = canonical == "frappe.only_for"
    if not ((spec is not None and spec.track_call_sites) or is_db_api or is_only_for):
        return None

    pos_args = list(node.args)
    kw_map = {kw.arg: kw.value for kw in node.keywords if kw.arg}
    dt_arg: str | None = None
    dt_is_dynamic = False
    callable_arg: str | None = None
    role_arg: str | None = None
    print_format_arg: str | None = None
    field_args: list[str] = []
    filter_targets: list[tuple[str | None, str]] = []

    for arg_spec in spec.args if spec is not None else ():
        raw = arg_spec.resolve_node(pos_args, kw_map)
        if raw is None:
            continue
        if arg_spec.primary_doctype and arg_spec.role in (arg_role_cls.DOCTYPE, arg_role_cls.SINGLE_DOCTYPE):
            val = _const_str(raw)
            dt_arg = val if val is not None else dt_arg
            dt_is_dynamic = dt_is_dynamic or val is None
        elif arg_spec.role in (arg_role_cls.FIELD, arg_role_cls.FIELDS):
            field_args.extend(_extract_strings(raw))
        elif arg_spec.role == arg_role_cls.FILTERS:
            filter_targets.extend(_extract_filter_keys(raw, dt_arg))
        elif arg_spec.role == arg_role_cls.CALLABLE:
            callable_arg = _const_str(raw)
        elif arg_spec.role == arg_role_cls.PRINT_FORMAT:
            print_format_arg = _const_str(raw)

    if is_only_for:
        role_node = pos_args[0] if pos_args else kw_map.get("role")
        role_arg = _const_str(role_node)
    if dt_arg and not filter_targets and "filters" in kw_map:
        filter_targets.extend(_extract_filter_keys(kw_map["filters"], dt_arg))

    if not (dt_arg or filter_targets or callable_arg or role_arg or print_format_arg or is_db_api):
        return None
    return FrappeCallSite(
        callee=canonical,
        file_path=file_path,
        line=node.lineno,
        col=node.col_offset,
        end_line=node.end_lineno or node.lineno,
        end_col=node.end_col_offset or node.col_offset,
        doctype_arg=dt_arg,
        doctype_is_dynamic=dt_is_dynamic,
        field_args=tuple(field_args),
        callable_arg=callable_arg,
        role_arg=role_arg,
        print_format_arg=print_format_arg,
        filter_field_targets=tuple(filter_targets),
    )


def try_fast_python_analysis(
    code: str,
    file_path: str = "<memory>",
    *,
    registry: VersionedRegistry | None = None,
) -> PythonFileAnalysis | None:
    """Parse *code* with CPython's C `ast.parse` for bulk workspace indexing.

    Returns `None` on syntax errors or when the file references hook-consumer APIs
    so the caller falls back cleanly to `parso_analyzer.analyze_python`.
    """
    # Delegate hook-consumer files (~40 files in Frappe+ERPNext) to parso_analyzer
    # so complex hook tracing and wrapper discovery stay 100% identical.
    for marker in _HOOK_CONSUMER_MARKERS:
        if marker in code:
            return None

    try:
        tree = ast.parse(code, filename=file_path)
    except (SyntaxError, ValueError, TypeError):
        return None

    reg = registry or DEFAULT_REGISTRY
    analysis = PythonFileAnalysis(file_path=file_path)

    # 1. Top-level imports, module_vars, functions, and classes
    for stmt in tree.body:
        if isinstance(stmt, ast.Import):
            for alias in stmt.names:
                local = alias.asname or alias.name.split(".")[0]
                analysis.imports[local] = alias.name
        elif isinstance(stmt, ast.ImportFrom):
            prefix = "." * stmt.level + (stmt.module or "")
            for alias in stmt.names:
                if alias.name == "*":
                    continue
                local = alias.asname or alias.name
                target = f"{prefix}.{alias.name}" if stmt.module else f"{prefix}{alias.name}"
                analysis.imports[local] = target
        elif isinstance(stmt, ast.Assign):
            ok, prim = _const_primitive(stmt.value)
            expr_str = (ast.get_source_segment(code, stmt.value) or _safe_unparse(stmt.value) or "").strip()
            for tgt in stmt.targets:
                if isinstance(tgt, ast.Name):
                    analysis.module_vars[tgt.id] = (stmt.lineno, expr_str, prim if ok else None)
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name) and stmt.value is not None:
            ok, prim = _const_primitive(stmt.value)
            expr_str = (ast.get_source_segment(code, stmt.value) or _safe_unparse(stmt.value) or "").strip()
            analysis.module_vars[stmt.target.id] = (stmt.lineno, expr_str, prim if ok else None)
        elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            analysis.functions.append(_build_function_symbol(stmt, file_path, stmt.name, analysis.imports))
        elif isinstance(stmt, ast.ClassDef):
            bases = [b for b in (_safe_unparse(base) for base in stmt.bases) if b]
            dec_names = [d for d in (_expr_to_dotted(dec.func if isinstance(dec, ast.Call) else dec) for dec in stmt.decorator_list) if d]
            methods: list[FunctionSymbol] = []
            for item in stmt.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    methods.append(
                        _build_function_symbol(item, file_path, f"{stmt.name}.{item.name}", analysis.imports)
                    )
            analysis.classes.append(
                ClassSymbol(
                    name=stmt.name,
                    file_path=file_path,
                    line=stmt.lineno,
                    col=stmt.col_offset,
                    end_line=stmt.end_lineno or stmt.lineno,
                    end_col=stmt.end_col_offset or stmt.col_offset,
                    bases=bases,
                    decorators=dec_names,
                    methods=methods,
                    runtime_fields=_extract_init_runtime_fields(stmt, file_path),
                    has_syntax_error=False,
                )
            )

    # 2. Frappe API calls & wrapper_candidates via scoped AST traversal
    from .registry import ArgRole

    api_specs = reg.py_methods

    def _visit_calls(node: ast.AST, active_symbol: str | None) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            next_sym = f"{active_symbol}.{node.name}" if active_symbol else node.name
            for child in ast.iter_child_nodes(node):
                _visit_calls(child, next_sym)
            return
        if isinstance(node, ast.ClassDef):
            next_sym = f"{active_symbol}.{node.name}" if active_symbol else node.name
            for child in ast.iter_child_nodes(node):
                _visit_calls(child, next_sym)
            return
        if isinstance(node, ast.Call):
            dotted = _expr_to_dotted(node.func)
            if dotted:
                canonical = _resolve_callee(dotted, analysis.imports)
                pos_args = list(node.args)
                kw_map = {kw.arg: kw.value for kw in node.keywords if kw.arg}

                if "." in canonical:
                    positional = [_const_str(arg) for arg in pos_args]
                    keywords = {
                        k: v for k, arg in kw_map.items() if (v := _const_str(arg)) is not None
                    }
                    if any(positional) or keywords:
                        raw_expr = (ast.get_source_segment(code, node) or "").strip()
                        if len(raw_expr) > 120:
                            raw_expr = raw_expr[:117] + "..."
                        analysis.wrapper_candidates.append(
                            {
                                "callee": canonical,
                                "pos": positional,
                                "kw": keywords,
                                "line": node.lineno,
                                "col": node.col_offset,
                                "symbol": active_symbol,
                                "expr": raw_expr,
                            }
                        )

                site = _extract_tracked_call_site(
                    node,
                    canonical,
                    api_specs.get(canonical),
                    file_path=file_path,
                    arg_role_cls=ArgRole,
                )
                if site is not None:
                    analysis.frappe_calls.append(site)
        for child in ast.iter_child_nodes(node):
            _visit_calls(child, active_symbol)

    _visit_calls(tree, None)
    return analysis

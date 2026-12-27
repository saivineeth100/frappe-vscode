"""Static SQL Preview (F068, C12/C07) — pure AST compiler for frappe.get_all & frappe.qb.

Zero live-site dependency (never imports C15/C23) and zero code/SQL execution.
Compiles qualified literal `frappe.get_all` / `frappe.get_list` / `frappe.db.get_all`
and `frappe.qb` AST expressions into dialect-quoted SQL + redacted bound parameters.
Returns explicit `SqlPreviewStatus.UNSUPPORTED` for dynamic expressions or unknown dialects.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from enum import StrEnum
import re
from typing import Any


class SqlDialect(StrEnum):
    MARIADB = "mariadb"
    POSTGRES = "postgres"


class SqlPreviewStatus(StrEnum):
    OK = "ok"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True, slots=True)
class BoundParam:
    index: int
    field_name: str | None
    value: Any
    redacted: bool = False


@dataclass(frozen=True, slots=True)
class SqlPreviewResult:
    status: SqlPreviewStatus
    dialect: str
    sql: str | None = None
    params: tuple[BoundParam, ...] = ()
    reason: str | None = None
    source_kind: str | None = None  # "get_all" | "qb"

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status.value,
            "dialect": self.dialect,
            "sql": self.sql,
            "params": [
                {
                    "index": p.index,
                    "field_name": p.field_name,
                    "value": p.value,
                    "redacted": p.redacted,
                }
                for p in self.params
            ],
            "reason": self.reason,
            "source_kind": self.source_kind,
        }


_SENSITIVE_FIELD_RE = re.compile(
    r"(password|passwd|secret|token|api_key|apikey|private_key|auth_key|credential)",
    re.IGNORECASE,
)
_GET_ALL_CALLEES = frozenset(
    {
        "frappe.get_all",
        "frappe.get_list",
        "frappe.db.get_all",
        "frappe.db.get_list",
    }
)
_CMP_OP_SQL = {
    ast.Eq: "=",
    ast.NotEq: "!=",
    ast.Lt: "<",
    ast.LtE: "<=",
    ast.Gt: ">",
    ast.GtE: ">=",
}
_SAFE_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_ ]*$")


def _quote_ident(name: str, dialect: SqlDialect) -> str:
    if dialect == SqlDialect.POSTGRES:
        return '"' + name.replace('"', '""') + '"'
    return "`" + name.replace("`", "``") + "`"


def _dotted_name(node: ast.AST) -> str | None:
    parts: list[str] = []
    cur: ast.AST | None = node
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
        return ".".join(reversed(parts))
    return None


def _const_literal(node: ast.AST) -> tuple[bool, Any]:
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (str, int, float, bool)) or node.value is None:
            return True, node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        if isinstance(node.operand, ast.Constant) and isinstance(node.operand.value, (int, float)):
            return True, -node.operand.value
    return False, None


def _make_param(index: int, field_name: str | None, value: Any) -> BoundParam:
    if field_name and _SENSITIVE_FIELD_RE.search(field_name):
        return BoundParam(index=index, field_name=field_name, value="<redacted>", redacted=True)
    return BoundParam(index=index, field_name=field_name, value=value, redacted=False)


def _placeholder(dialect: SqlDialect, index: int) -> str:
    return f"${index}" if dialect == SqlDialect.POSTGRES else "%s"


def _collect_qb_doctype_vars(tree: ast.AST) -> dict[str, str]:
    """Map variable names assigned via `Var = frappe.qb.DocType("DocType")`."""
    mapping: dict[str, str] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if not isinstance(target, ast.Name) or not isinstance(node.value, ast.Call):
            continue
        if _dotted_name(node.value.func) == "frappe.qb.DocType" and node.value.args:
            ok, val = _const_literal(node.value.args[0])
            if ok and isinstance(val, str) and val:
                mapping[target.id] = val
    return mapping


def _compile_get_all(call: ast.Call, dialect: SqlDialect) -> SqlPreviewResult:
    # DocType arg (positional 0 or kwarg `doctype`)
    dt_node: ast.AST | None = call.args[0] if call.args else None
    kw = {k.arg: k.value for k in call.keywords if k.arg is not None}
    if dt_node is None:
        dt_node = kw.get("doctype")
    if dt_node is None:
        return SqlPreviewResult(
            status=SqlPreviewStatus.UNSUPPORTED,
            dialect=dialect.value,
            reason="Missing literal DocType argument.",
            source_kind="get_all",
        )
    ok, doctype = _const_literal(dt_node)
    if not ok or not isinstance(doctype, str) or not doctype:
        return SqlPreviewResult(
            status=SqlPreviewStatus.UNSUPPORTED,
            dialect=dialect.value,
            reason="DocType argument is dynamic; static SQL preview requires a literal DocType.",
            source_kind="get_all",
        )

    # Fields
    fields_node = kw.get("fields")
    if fields_node is None:
        select_cols = [_quote_ident("name", dialect)]
    elif isinstance(fields_node, (ast.List, ast.Tuple)):
        select_cols = []
        for elem in fields_node.elts:
            f_ok, f_val = _const_literal(elem)
            if not f_ok or not isinstance(f_val, str) or not f_val:
                return SqlPreviewResult(
                    status=SqlPreviewStatus.UNSUPPORTED,
                    dialect=dialect.value,
                    reason="Non-literal entry in `fields` list.",
                    source_kind="get_all",
                )
            select_cols.append("*" if f_val == "*" else _quote_ident(f_val, dialect))
        if not select_cols:
            select_cols = [_quote_ident("name", dialect)]
    else:
        f_ok, f_val = _const_literal(fields_node)
        if f_ok and isinstance(f_val, str):
            select_cols = ["*" if f_val == "*" else _quote_ident(f_val, dialect)]
        else:
            return SqlPreviewResult(
                status=SqlPreviewStatus.UNSUPPORTED,
                dialect=dialect.value,
                reason="Dynamic `fields` expression is unsupported.",
                source_kind="get_all",
            )

    params: list[BoundParam] = []
    where_clauses: list[str] = []

    filters_node = kw.get("filters")
    if filters_node is not None:
        if isinstance(filters_node, ast.Dict):
            for k_node, v_node in zip(filters_node.keys, filters_node.values):
                if k_node is None:
                    return SqlPreviewResult(
                        status=SqlPreviewStatus.UNSUPPORTED,
                        dialect=dialect.value,
                        reason="Dict unpacking in `filters` is dynamic.",
                        source_kind="get_all",
                    )
                k_ok, k_val = _const_literal(k_node)
                if not k_ok or not isinstance(k_val, str):
                    return SqlPreviewResult(
                        status=SqlPreviewStatus.UNSUPPORTED,
                        dialect=dialect.value,
                        reason="Dynamic key in `filters` dict.",
                        source_kind="get_all",
                    )
                v_ok, v_val = _const_literal(v_node)
                if v_ok:
                    idx = len(params) + 1
                    params.append(_make_param(idx, k_val, v_val))
                    where_clauses.append(f"{_quote_ident(k_val, dialect)} = {_placeholder(dialect, idx)}")
                elif isinstance(v_node, (ast.List, ast.Tuple)) and len(v_node.elts) == 2:
                    op_ok, op_val = _const_literal(v_node.elts[0])
                    rhs_ok, rhs_val = _const_literal(v_node.elts[1])
                    if not (op_ok and isinstance(op_val, str) and rhs_ok):
                        return SqlPreviewResult(
                            status=SqlPreviewStatus.UNSUPPORTED,
                            dialect=dialect.value,
                            reason=f"Dynamic filter value for `{k_val}`.",
                            source_kind="get_all",
                        )
                    idx = len(params) + 1
                    params.append(_make_param(idx, k_val, rhs_val))
                    where_clauses.append(
                        f"{_quote_ident(k_val, dialect)} {op_val.upper()} {_placeholder(dialect, idx)}"
                    )
                else:
                    return SqlPreviewResult(
                        status=SqlPreviewStatus.UNSUPPORTED,
                        dialect=dialect.value,
                        reason=f"Dynamic filter value for `{k_val}`.",
                        source_kind="get_all",
                    )
        else:
            return SqlPreviewResult(
                status=SqlPreviewStatus.UNSUPPORTED,
                dialect=dialect.value,
                reason="Dynamic or non-dict `filters` expression is unsupported.",
                source_kind="get_all",
            )

    sql_parts = [
        f"SELECT {', '.join(select_cols)}",
        f"FROM {_quote_ident(f'tab{doctype}', dialect)}",
    ]
    if where_clauses:
        sql_parts.append("WHERE " + " AND ".join(where_clauses))

    order_node = kw.get("order_by")
    if order_node is not None:
        o_ok, o_val = _const_literal(order_node)
        if not o_ok or not isinstance(o_val, str):
            return SqlPreviewResult(
                status=SqlPreviewStatus.UNSUPPORTED,
                dialect=dialect.value,
                reason="Dynamic `order_by` expression.",
                source_kind="get_all",
            )
        tokens = o_val.strip().split()
        if len(tokens) == 1:
            sql_parts.append(f"ORDER BY {_quote_ident(tokens[0], dialect)} ASC")
        elif len(tokens) == 2 and tokens[1].lower() in ("asc", "desc"):
            sql_parts.append(f"ORDER BY {_quote_ident(tokens[0], dialect)} {tokens[1].upper()}")

    limit_node = kw.get("limit_page_length") or kw.get("limit") or kw.get("page_length")
    if limit_node is not None:
        l_ok, l_val = _const_literal(limit_node)
        if not l_ok or not isinstance(l_val, int):
            return SqlPreviewResult(
                status=SqlPreviewStatus.UNSUPPORTED,
                dialect=dialect.value,
                reason="Dynamic `limit` expression.",
                source_kind="get_all",
            )
        sql_parts.append(f"LIMIT {l_val}")

    return SqlPreviewResult(
        status=SqlPreviewStatus.OK,
        dialect=dialect.value,
        sql="\n".join(sql_parts),
        params=tuple(params),
        source_kind="get_all",
    )


def _compile_qb_chain(
    call: ast.Call, qb_vars: dict[str, str], dialect: SqlDialect
) -> SqlPreviewResult | None:
    """Unwind a fluent `frappe.qb.from_(Table).select(...).where(...).limit(...)` chain."""
    chain: list[tuple[str, ast.Call]] = []
    cur: ast.AST = call
    root_call: ast.Call | None = None
    while isinstance(cur, ast.Call) and isinstance(cur.func, ast.Attribute):
        dotted = _dotted_name(cur.func)
        if dotted == "frappe.qb.from_":
            root_call = cur
            break
        chain.append((cur.func.attr, cur))
        cur = cur.func.value
    if root_call is None or not root_call.args:
        return None

    tbl_arg = root_call.args[0]
    doctype: str | None = None
    if isinstance(tbl_arg, ast.Name) and tbl_arg.id in qb_vars:
        doctype = qb_vars[tbl_arg.id]
    else:
        ok, val = _const_literal(tbl_arg)
        if ok and isinstance(val, str):
            doctype = val
    if not doctype:
        return SqlPreviewResult(
            status=SqlPreviewStatus.UNSUPPORTED,
            dialect=dialect.value,
            reason="Dynamic `frappe.qb.from_(...)` table target.",
            source_kind="qb",
        )

    select_cols: list[str] = []
    where_clauses: list[str] = []
    order_clauses: list[str] = []
    limit_val: int | None = None
    params: list[BoundParam] = []

    for method_name, mcall in reversed(chain):
        if method_name == "select":
            for arg in mcall.args:
                if isinstance(arg, ast.Attribute) and isinstance(arg.value, ast.Name):
                    select_cols.append(_quote_ident(arg.attr, dialect))
                else:
                    ok, val = _const_literal(arg)
                    if ok and isinstance(val, str):
                        select_cols.append("*" if val == "*" else _quote_ident(val, dialect))
                    else:
                        return SqlPreviewResult(
                            status=SqlPreviewStatus.UNSUPPORTED,
                            dialect=dialect.value,
                            reason="Dynamic column in `.select(...)`.",
                            source_kind="qb",
                        )
        elif method_name == "where":
            for arg in mcall.args:
                if (
                    isinstance(arg, ast.Compare)
                    and len(arg.ops) == 1
                    and len(arg.comparators) == 1
                    and isinstance(arg.left, ast.Attribute)
                    and type(arg.ops[0]) in _CMP_OP_SQL
                ):
                    col_name = arg.left.attr
                    sql_op = _CMP_OP_SQL[type(arg.ops[0])]
                    rhs_ok, rhs_val = _const_literal(arg.comparators[0])
                    if not rhs_ok:
                        return SqlPreviewResult(
                            status=SqlPreviewStatus.UNSUPPORTED,
                            dialect=dialect.value,
                            reason=f"Dynamic comparison value in `.where({col_name} ...)`.",
                            source_kind="qb",
                        )
                    idx = len(params) + 1
                    params.append(_make_param(idx, col_name, rhs_val))
                    where_clauses.append(
                        f"{_quote_ident(col_name, dialect)} {sql_op} {_placeholder(dialect, idx)}"
                    )
                else:
                    return SqlPreviewResult(
                        status=SqlPreviewStatus.UNSUPPORTED,
                        dialect=dialect.value,
                        reason="Unsupported or dynamic `.where(...)` predicate.",
                        source_kind="qb",
                    )
        elif method_name == "orderby" and mcall.args:
            arg0 = mcall.args[0]
            if isinstance(arg0, ast.Attribute):
                order_clauses.append(_quote_ident(arg0.attr, dialect))
        elif method_name == "limit" and mcall.args:
            ok, val = _const_literal(mcall.args[0])
            if not ok or not isinstance(val, int):
                return SqlPreviewResult(
                    status=SqlPreviewStatus.UNSUPPORTED,
                    dialect=dialect.value,
                    reason="Dynamic `.limit(...)` argument.",
                    source_kind="qb",
                )
            limit_val = val
        elif method_name == "run":
            continue

    sql_parts = [
        f"SELECT {', '.join(select_cols) if select_cols else '*'}",
        f"FROM {_quote_ident(f'tab{doctype}', dialect)}",
    ]
    if where_clauses:
        sql_parts.append("WHERE " + " AND ".join(where_clauses))
    if order_clauses:
        sql_parts.append("ORDER BY " + ", ".join(order_clauses))
    if limit_val is not None:
        sql_parts.append(f"LIMIT {limit_val}")

    return SqlPreviewResult(
        status=SqlPreviewStatus.OK,
        dialect=dialect.value,
        sql="\n".join(sql_parts),
        params=tuple(params),
        source_kind="qb",
    )


def preview_static_sql(
    source: str,
    *,
    line: int,
    dialect: SqlDialect | str = SqlDialect.MARIADB,
) -> SqlPreviewResult:
    """Compile the qualified `frappe.get_all` or `frappe.qb` call covering 1-based *line*."""
    try:
        resolved_dialect = SqlDialect(str(dialect).lower())
    except ValueError:
        return SqlPreviewResult(
            status=SqlPreviewStatus.UNSUPPORTED,
            dialect=str(dialect),
            reason=f"Unsupported SQL dialect `{dialect}`. Supported: mariadb, postgres.",
        )

    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return SqlPreviewResult(
            status=SqlPreviewStatus.UNSUPPORTED,
            dialect=resolved_dialect.value,
            reason=f"Syntax error prevents static SQL preview: {exc.msg}",
        )

    qb_vars = _collect_qb_doctype_vars(tree)
    candidates: list[ast.Call] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            start_ln = getattr(node, "lineno", 0)
            end_ln = getattr(node, "end_lineno", start_ln)
            if start_ln <= line <= end_ln:
                candidates.append(node)

    # Prefer outermost matching call on that line so fluent qb chains are compiled whole
    candidates.sort(key=lambda c: (c.lineno, -(getattr(c, "end_lineno", c.lineno) - c.lineno)))
    for call in candidates:
        dotted = _dotted_name(call.func)
        if dotted in _GET_ALL_CALLEES:
            return _compile_get_all(call, resolved_dialect)
        qb_res = _compile_qb_chain(call, qb_vars, resolved_dialect)
        if qb_res is not None:
            return qb_res

    return SqlPreviewResult(
        status=SqlPreviewStatus.UNSUPPORTED,
        dialect=resolved_dialect.value,
        reason="No qualified static `frappe.get_all` or `frappe.qb` expression found at cursor.",
    )

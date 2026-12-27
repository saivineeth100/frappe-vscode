"""Frappe correctness diagnostic rules: FR-CR-001 through FR-CR-012 (WP-R09, C09)."""

from __future__ import annotations

import ast
from enum import StrEnum
import posixpath

from ..context import ValidationContext
from ..facts import Capability
from ..models import (
    BranchApplicability,
    BranchState,
    DiagnosticSeverity,
    FactStatus,
    PathProfile,
    RuleBranch,
    RuleDefaultPolicy,
    RuleSpec,
    SourceDomain,
    SubjectKind,
)
from ..models import BranchOutcome
from ._helpers import (
    GENERIC_CALL_SCHEMA,
    GENERIC_REASON_SCHEMA,
    ParsoNodeType,
    eval_string_literal,
    iter_js_calls,
    iter_parso_calls,
    line_col_span,
    line_span,
    make_evidence,
    parso_node_span,
    sorted_fields,
)

class ImportTimeCallee(StrEnum):
    GET_DOC = "frappe.get_doc"
    GET_ALL = "frappe.get_all"
    GET_LIST = "frappe.get_list"
    GET_SINGLE = "frappe.get_single"
    GET_VALUE = "frappe.get_value"
    GET_CACHED_DOC = "frappe.get_cached_doc"
    DB_GET_VALUE = "frappe.db.get_value"
    DB_GET_SINGLE_VALUE = "frappe.db.get_single_value"
    DB_SQL = "frappe.db.sql"
    DB_EXISTS = "frappe.db.exists"


_IMPORT_TIME_CALLEES = frozenset(ImportTimeCallee)


class RawCacheMethod(StrEnum):
    GET = "get"
    SET = "set"
    DELETE = "delete"
    HGET = "hget"
    HSET = "hset"
    HDEL = "hdel"
    KEYS = "keys"
    SCAN_ITER = "scan_iter"


class LocalProxyTarget(StrEnum):
    DB = "frappe.db"
    SESSION = "frappe.session"
    LOCAL = "frappe.local"
    FORM_DICT = "frappe.form_dict"
    FLAGS = "frappe.flags"
    REQUEST = "frappe.request"
    RESPONSE = "frappe.response"


_RAW_CACHE_METHODS = frozenset(RawCacheMethod)
_LOCAL_PROXY_TARGETS = frozenset(LocalProxyTarget)


def _detect_import_time_state(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-CR-001: Site-specific Frappe DB/doc call evaluated at module import time."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    for idx, call in enumerate(iter_parso_calls(tree, smap)):
        if call.is_module_level and call.callee in _IMPORT_TIME_CALLEES:
            evidence.append(
                make_evidence(
                    "FR-CR-001",
                    branch.key,
                    SubjectKind.CALL,
                    call.span,
                    f"cr001:{idx}:{call.callee}:{call.span.start}",
                    sorted_fields(callee=call.callee, reason="import_time_site_state"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_raw_cache_access(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-CR-002: Non-site-scoped raw Redis method on frappe.cache() (Parso AST)."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    for idx, call in enumerate(iter_parso_calls(tree, smap)):
        if not call.callee.startswith(("frappe.cache().", "frappe.cache.")):
            continue
        method = call.callee.rsplit(".", 1)[-1]
        if method in _RAW_CACHE_METHODS:
            evidence.append(
                make_evidence(
                    "FR-CR-002",
                    branch.key,
                    SubjectKind.CALL,
                    call.span,
                    f"cr002:{idx}:{method}:{call.span.start}",
                    sorted_fields(callee=f"frappe.cache().{method}", reason="raw_cache_access"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_mutating_iterated_child_table(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-CR-003: Child table mutated (remove/append/pop/clear) while iterating over it."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    stack = [tree]
    idx = 0
    while stack:
        node = stack.pop()
        if getattr(node, "type", None) == ParsoNodeType.FOR_STMT:
            ch = getattr(node, "children", ())
            if len(ch) >= 5:
                iterable_code = ch[3].get_code().strip()
                if iterable_code.startswith(("self.", "doc.")):
                    suite_code = ch[-1].get_code()
                    for mut in (".remove(", ".append(", ".pop(", ".clear("):
                        if f"{iterable_code}{mut}" in suite_code:
                            span = parso_node_span(smap, node)
                            if span is not None:
                                idx += 1
                                evidence.append(
                                    make_evidence(
                                        "FR-CR-003",
                                        branch.key,
                                        SubjectKind.MUTATION,
                                        span,
                                        f"cr003:{idx}:{iterable_code}:{span.start}",
                                        sorted_fields(target=iterable_code, reason="mutating_child_table_during_iteration"),
                                    )
                                )
                            break
        for c in reversed(getattr(node, "children", ())):
            stack.append(c)
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_duplicate_dict_key(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-CR-004: Duplicate literal dictionary key in Python dicts or JSON objects."""
    evidence = []
    if branch.domain is SourceDomain.JSON:
        json_res = ctx.fact(Capability.JSON)
        if json_res.value is None:
            return BranchOutcome(state=BranchState.UNAVAILABLE)
        for idx, member in enumerate(json_res.value.duplicate_keys):
            evidence.append(
                make_evidence(
                    "FR-CR-004",
                    branch.key,
                    SubjectKind.DICTIONARY_KEY,
                    member.key.span,
                    f"cr004:json:{idx}:{member.key.value}:{member.key.span.start}",
                    sorted_fields(key=member.key.value, reason="duplicate_json_key"),
                )
            )
        return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))

    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    stack = [tree]
    idx = 0
    while stack:
        node = stack.pop()
        if getattr(node, "type", None) == ParsoNodeType.DICTORSETMAKER:
            children = getattr(node, "children", ())
            seen_keys: set[object] = set()
            i = 0
            while i + 2 < len(children):
                if getattr(children[i + 1], "value", None) == ":":
                    key_node = children[i]
                    try:
                        lit = ast.literal_eval(key_node.get_code().strip())
                    except (SyntaxError, ValueError):
                        lit = None
                    if lit is not None and isinstance(lit, (str, int, float, bool)):
                        typed_key = (type(lit), lit)
                        if typed_key in seen_keys:
                            span = parso_node_span(smap, key_node)
                            if span is not None:
                                idx += 1
                                evidence.append(
                                    make_evidence(
                                        "FR-CR-004",
                                        branch.key,
                                        SubjectKind.DICTIONARY_KEY,
                                        span,
                                        f"cr004:py:{idx}:{lit}:{span.start}",
                                        sorted_fields(key=str(lit), reason="duplicate_dict_key"),
                                    )
                                )
                        else:
                            seen_keys.add(typed_key)
                    i += 3
                    if i < len(children) and getattr(children[i], "value", None) == ",":
                        i += 1
                    continue
                i += 1
        for c in reversed(getattr(node, "children", ())):
            stack.append(c)
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_redis_flush(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-CR-005: Global Redis flushall() / flushdb() (Parso AST)."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    for idx, call in enumerate(iter_parso_calls(tree, smap)):
        tail = call.callee.rsplit(".", 1)[-1]
        if "." in call.callee and tail in ("flushall", "flushdb"):
            evidence.append(
                make_evidence(
                    "FR-CR-005",
                    branch.key,
                    SubjectKind.CALL,
                    call.span,
                    f"cr005:{idx}:{tail}:{call.span.start}",
                    sorted_fields(callee=tail, reason="global_redis_flush"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_local_proxy_overwrite(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-CR-006: Overwriting a Frappe LocalProxy (frappe.db = ..., frappe.session = ...)."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    stack = [tree]
    idx = 0
    while stack:
        node = stack.pop()
        if getattr(node, "type", None) == ParsoNodeType.EXPR_STMT:
            ch = getattr(node, "children", ())
            if len(ch) >= 3 and getattr(ch[1], "value", None) == "=":
                lhs = ch[0].get_code().strip()
                if lhs in _LOCAL_PROXY_TARGETS:
                    span = parso_node_span(smap, node)
                    if span is not None:
                        idx += 1
                        evidence.append(
                            make_evidence(
                                "FR-CR-006",
                                branch.key,
                                SubjectKind.ASSIGNMENT,
                                span,
                                f"cr006:{idx}:{lhs}:{span.start}",
                                sorted_fields(target=lhs, reason="overwrite_local_proxy"),
                            )
                        )
        for c in reversed(getattr(node, "children", ())):
            stack.append(c)
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_qb_orderby_misuse(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-CR-007: Query builder .orderby() using string 'desc'/'asc' instead of Order enum (Parso AST)."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    for idx, call in enumerate(iter_parso_calls(tree, smap)):
        if "." not in call.callee or call.callee.rsplit(".", 1)[-1] != "orderby":
            continue
        order_node = call.kw_args.get("order") or (call.pos_args[1] if len(call.pos_args) >= 2 else None)
        lit = eval_string_literal(order_node) if order_node is not None else None
        if lit is not None and lit.strip().lower() in ("asc", "desc"):
            evidence.append(
                make_evidence(
                    "FR-CR-007",
                    branch.key,
                    SubjectKind.ARGUMENT,
                    call.span,
                    f"cr007:{idx}:{call.span.start}",
                    sorted_fields(callee="orderby", reason="orderby_string_direction"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_cur_frm(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-CR-008: Deprecated global cur_frm usage in JS."""
    js_res = ctx.fact(Capability.JAVASCRIPT)
    if js_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = js_res.value.source_map
    evidence = []
    for idx, usage in enumerate(js_res.value.scan.analysis.cur_frm_usages):
        line, col = usage[0], usage[1]
        span = line_col_span(smap, line, col, line, col + 7)
        evidence.append(
            make_evidence(
                "FR-CR-008",
                branch.key,
                SubjectKind.REFERENCE,
                span,
                f"cr008:{idx}:{span.start}",
                sorted_fields(target="cur_frm", reason="deprecated_cur_frm"),
            )
        )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_debounce_in_handler(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-CR-009: frappe.utils.debounce created inside a form/event handler (Tree-sitter AST)."""
    js_res = ctx.fact(Capability.JAVASCRIPT)
    if js_res.value is None or js_res.value.scan.tree is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = js_res.value.source_map
    evidence = []
    for idx, call in enumerate(iter_js_calls(js_res.value.scan.tree, smap)):
        if call.callee != "frappe.utils.debounce":
            continue
        # Flag immediate invocation `frappe.utils.debounce(...)()` or creation inside a function/handler body
        parent = getattr(call.node, "parent", None)
        is_immediately_called = (
            parent is not None
            and getattr(parent, "type", "") == "call_expression"
            and parent.child_by_field_name("function") == call.node
        )
        if call.in_function or is_immediately_called:
            evidence.append(
                make_evidence(
                    "FR-CR-009",
                    branch.key,
                    SubjectKind.CALL,
                    call.span,
                    f"cr009:{idx}:{call.span.start}",
                    sorted_fields(callee="frappe.utils.debounce", reason="debounce_inside_handler"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_monkey_patch(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-CR-010: Runtime monkey patch assignment onto frappe.* or erpnext.*."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    stack = [tree]
    idx = 0
    while stack:
        node = stack.pop()
        if getattr(node, "type", None) == ParsoNodeType.EXPR_STMT:
            ch = getattr(node, "children", ())
            if len(ch) >= 3 and getattr(ch[1], "value", None) == "=":
                lhs = ch[0].get_code().strip()
                if (
                    lhs.startswith(("frappe.", "erpnext."))
                    and lhs not in _LOCAL_PROXY_TARGETS
                    and not lhs.startswith(("frappe.flags.", "frappe.local.", "frappe.form_dict."))
                    and lhs.count(".") >= 2
                ):
                    span = parso_node_span(smap, node)
                    if span is not None:
                        idx += 1
                        evidence.append(
                            make_evidence(
                                "FR-CR-010",
                                branch.key,
                                SubjectKind.ASSIGNMENT,
                                span,
                                f"cr010:{idx}:{lhs}:{span.start}",
                                sorted_fields(target=lhs, reason="runtime_monkey_patch"),
                            )
                        )
        for c in reversed(getattr(node, "children", ())):
            stack.append(c)
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_mutating_cached_doc(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-CR-011: Mutating a document returned by frappe.get_cached_doc() (Parso AST)."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []

    # Collect per-scope cached doc variable bindings and subsequent attribute assignments on them.
    cached_vars_by_scope: dict[int, set[str]] = {id(tree): set()}
    ordered_stmts: list[tuple[int, object]] = []

    def _collect(node: object, scope_id: int) -> None:
        ntype = getattr(node, "type", None)
        next_scope = scope_id
        if ntype in (ParsoNodeType.FUNCDEF, ParsoNodeType.CLASSDEF):
            next_scope = id(node)
            cached_vars_by_scope.setdefault(next_scope, set())
        if ntype == ParsoNodeType.EXPR_STMT:
            ordered_stmts.append((next_scope, node))
        for child in getattr(node, "children", ()):
            _collect(child, next_scope)

    _collect(tree, id(tree))
    idx = 0
    for scope_id, stmt in ordered_stmts:
        ch = getattr(stmt, "children", ())
        if len(ch) < 3 or getattr(ch[1], "value", None) != "=":
            continue
        lhs = ch[0].get_code().strip()
        rhs = ch[2].get_code().strip()
        if lhs.isidentifier():
            if rhs.startswith("frappe.get_cached_doc("):
                cached_vars_by_scope[scope_id].add(lhs)
            else:
                cached_vars_by_scope.get(scope_id, set()).discard(lhs)
            continue
        if "." in lhs:
            root_var = lhs.split(".", 1)[0]
            if root_var in cached_vars_by_scope.get(scope_id, ()):
                span = parso_node_span(smap, stmt)
                if span is not None:
                    idx += 1
                    evidence.append(
                        make_evidence(
                            "FR-CR-011",
                            branch.key,
                            SubjectKind.MUTATION,
                            span,
                            f"cr011:{idx}:{root_var}:{span.start}",
                            sorted_fields(target=root_var, reason="mutating_cached_doc"),
                        )
                    )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_standalone_child_table_js(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-CR-012: Child table form script placed in standalone child DocType JS file."""
    if ctx.lookup is None or not hasattr(ctx.lookup, "get_doctype"):
        return BranchOutcome(state=BranchState.PARTIAL, indeterminate_candidates=1)
    js_res = ctx.fact(Capability.JAVASCRIPT)
    if js_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    rel_path = (ctx.request.rel_path or ctx.source.canonical_path or "").replace("\\", "/")
    stem = posixpath.splitext(posixpath.basename(rel_path))[0]
    smap = js_res.value.source_map
    evidence = []
    for idx, form in enumerate(js_res.value.scan.analysis.form_handlers):
        dt_slug = form.doctype.lower().replace(" ", "_").replace("-", "_")
        if dt_slug != stem:
            continue
        dt_res = ctx.lookup.get_doctype(form.doctype)
        if dt_res.value is not None and dt_res.value.istable:
            span = line_span(smap, form.line)
            evidence.append(
                make_evidence(
                    "FR-CR-012",
                    branch.key,
                    SubjectKind.DOCTYPE_REFERENCE,
                    span,
                    f"cr012:{idx}:{form.doctype}:{span.start}",
                    sorted_fields(doctype=form.doctype, reason="standalone_child_table_js"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


FR_CR_001 = RuleSpec("FR-CR-001", "Site-specific state evaluated at module import time", SubjectKind.CALL, (RuleBranch("python-import-state", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("frappe-breaks-multitenancy",), evidence_schema=GENERIC_CALL_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.ERROR), _detect_import_time_state, lambda e: "Avoid executing site-specific Frappe DB/document calls at module import time.")
FR_CR_002 = RuleSpec("FR-CR-002", "Raw cache access review", SubjectKind.CALL, (RuleBranch("python-raw-cache", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("frappe-cache-breaks-multitenancy",), evidence_schema=GENERIC_CALL_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.WARNING), _detect_raw_cache_access, lambda e: "Prefer site-scoped `frappe.cache().get_value()`/`set_value()` over raw Redis methods.")
FR_CR_003 = RuleSpec("FR-CR-003", "Child table mutated while iterating over it", SubjectKind.MUTATION, (RuleBranch("python-child-table-mutation", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("frappe-modifying-child-tables-while-iterating",), evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.ERROR), _detect_mutating_iterated_child_table, lambda e: "Do not mutate a child table while iterating over it; iterate over a copy (`list(...)`).")
FR_CR_004 = RuleSpec("FR-CR-004", "Duplicate literal dictionary key", SubjectKind.DICTIONARY_KEY, (RuleBranch("python-dup-key", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("frappe-same-key-assigned-twice",), evidence_schema=GENERIC_REASON_SCHEMA), RuleBranch("json-dup-key", SourceDomain.JSON, ("JSON",), evidence_schema=GENERIC_REASON_SCHEMA)), RuleDefaultPolicy(True, DiagnosticSeverity.ERROR), _detect_duplicate_dict_key, lambda e: f"Duplicate dictionary key '{dict((f.name, f.value) for f in e[0].fields).get('key')}'.")
FR_CR_005 = RuleSpec("FR-CR-005", "Global Redis flush", SubjectKind.CALL, (RuleBranch("python-redis-flush", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("frappe-redis-flush",), evidence_schema=GENERIC_CALL_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.ERROR), _detect_redis_flush, lambda e: "Avoid global Redis `flushall()`/`flushdb()`; it wipes cache for all sites on the bench.")
FR_CR_006 = RuleSpec("FR-CR-006", "Overwriting a Frappe LocalProxy", SubjectKind.ASSIGNMENT, (RuleBranch("python-local-proxy", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("frappe-overriding-local-proxies",), evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.ERROR), _detect_local_proxy_overwrite, lambda e: f"Do not overwrite Frappe LocalProxy `{dict((f.name, f.value) for f in e[0].fields).get('target')}`.")
FR_CR_007 = RuleSpec("FR-CR-007", "Query orderby positional vs keyword compatibility", SubjectKind.ARGUMENT, (RuleBranch("python-qb-orderby", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("frappe-qb-incorrect-order-usage",), evidence_schema=GENERIC_CALL_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.ERROR), _detect_qb_orderby_misuse, lambda e: "Pass `Order.asc`/`Order.desc` (from `frappe.query_builder`) instead of raw strings to `.orderby()`.")
FR_CR_008 = RuleSpec("FR-CR-008", "Deprecated global cur_frm usage in JS", SubjectKind.REFERENCE, (RuleBranch("js-cur-frm", SourceDomain.JAVASCRIPT, ("JAVASCRIPT",), upstream_selectors=("frappe-cur-frm-usage",), evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.INFO), _detect_cur_frm, lambda e: "Avoid deprecated global `cur_frm`; use the `frm` parameter passed to form event handlers.")
FR_CR_009 = RuleSpec("FR-CR-009", "Debounce created inside handler lifetime review", SubjectKind.CALL, (RuleBranch("js-debounce", SourceDomain.JAVASCRIPT, ("JAVASCRIPT",), upstream_selectors=("frappe-incorrect-debounce",), evidence_schema=GENERIC_CALL_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.INFO), _detect_debounce_in_handler, lambda e: "Create `frappe.utils.debounce(...)` outside event handlers so each invocation shares the same timer.")
FR_CR_010 = RuleSpec("FR-CR-010", "Runtime monkey patch review", SubjectKind.ASSIGNMENT, (RuleBranch("python-monkey-patch", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("frappe-monkey-patching-not-allowed",), evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.WARNING), _detect_monkey_patch, lambda e: "Avoid runtime monkey-patching core Frappe/ERPNext objects; prefer official hooks.")
FR_CR_011 = RuleSpec("FR-CR-011", "Mutating a cached document from frappe.get_cached_doc", SubjectKind.MUTATION, (RuleBranch("python-cached-doc-mut", SourceDomain.PYTHON, ("PYTHON",), evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.WARNING), _detect_mutating_cached_doc, lambda e: "Do not mutate documents returned by `frappe.get_cached_doc()`; use `frappe.get_doc()` for mutations.")
FR_CR_012 = RuleSpec("FR-CR-012", "Child table form script placed in standalone child JS file", SubjectKind.DOCTYPE_REFERENCE, (RuleBranch("js-child-table-script", SourceDomain.JAVASCRIPT, ("JAVASCRIPT",), applicability=BranchApplicability(path=PathProfile.DOCTYPE_TREE), evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.WARNING), _detect_standalone_child_table_js, lambda e: "Child table `frappe.ui.form.on` handlers are not loaded from standalone child JS files; place them in the parent DocType's JS file.")

RULES: tuple[RuleSpec, ...] = (
    FR_CR_001, FR_CR_002, FR_CR_003, FR_CR_004, FR_CR_005, FR_CR_006,
    FR_CR_007, FR_CR_008, FR_CR_009, FR_CR_010, FR_CR_011, FR_CR_012,
)

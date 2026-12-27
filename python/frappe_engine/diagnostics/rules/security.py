"""Security review diagnostic rules: FR-SEC-001 through FR-SEC-015 (WP-R10, C09)."""

from __future__ import annotations

from enum import StrEnum
import re

from ..context import ValidationContext
from ..facts import Capability
from ..facts.json import JsonArray, JsonBool, JsonNumber, JsonObject, JsonString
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
    iter_parso_calls,
    iter_parso_functions,
    line_col_span,
    make_evidence,
    parse_whitelist_decorator,
    parso_node_span,
    sorted_fields,
)

class FilesystemCallee(StrEnum):
    OPEN = "open"
    OS_REMOVE = "os.remove"
    OS_UNLINK = "os.unlink"
    OS_RMDIR = "os.rmdir"
    SHUTIL_RMTREE = "shutil.rmtree"


class DynamicExecCallee(StrEnum):
    EVAL = "eval"
    EXEC = "exec"
    SAFE_EVAL = "frappe.safe_eval"


class TemplateCallee(StrEnum):
    RENDER_TEMPLATE = "frappe.render_template"
    MARK_SAFE = "mark_safe"
    MARKUP = "Markup"


class MutatingCallee(StrEnum):
    SET_VALUE = "frappe.db.set_value"
    DELETE = "frappe.db.delete"
    SQL = "frappe.db.sql"


class MutatingMethodName(StrEnum):
    SAVE = "save"
    INSERT = "insert"
    DELETE = "delete"
    SUBMIT = "submit"
    CANCEL = "cancel"


_FS_CALLEES = frozenset(FilesystemCallee)
_DYNAMIC_EXEC_CALLEES = frozenset(DynamicExecCallee)
_TEMPLATE_CALLEES = frozenset(TemplateCallee)
_MUTATING_CALLEES = frozenset(MutatingCallee)
_MUTATING_METHOD_NAMES = frozenset(MutatingMethodName)


def _whitelisted_func_map(tree) -> dict[str, tuple[bool, tuple[str, ...] | None]]:
    out: dict[str, tuple[bool, tuple[str, ...] | None]] = {}
    for fn_node, decs, _ in iter_parso_functions(tree):
        is_wl, allow_guest, methods = parse_whitelist_decorator(decs)
        if is_wl:
            name = getattr(getattr(fn_node, "name", None), "value", "")
            if name:
                out[name] = (allow_guest, methods)
    return out


def _detect_sql_injection(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-SEC-001: SQL string interpolation/formatting in frappe.db.sql."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = py_res.value.source_map
    evidence = []
    for idx, call in enumerate(py_res.value.analysis.frappe_calls):
        if call.callee == "frappe.db.sql" and call.sql_arg_is_unsafe:
            span = line_col_span(smap, call.line, call.col, call.end_line, call.end_col)
            evidence.append(
                make_evidence(
                    "FR-SEC-001",
                    branch.key,
                    SubjectKind.CALL,
                    span,
                    f"sec001:{idx}:{span.start}",
                    sorted_fields(callee="frappe.db.sql", reason="unsafe_sql_interpolation"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_allow_guest(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-SEC-002: Guest-accessible endpoint (@frappe.whitelist(allow_guest=True)) review."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    for idx, (fn_node, decs, _) in enumerate(iter_parso_functions(tree)):
        is_wl, allow_guest, _ = parse_whitelist_decorator(decs)
        if is_wl and allow_guest:
            span = parso_node_span(smap, fn_node.name)
            if span is not None:
                evidence.append(
                    make_evidence(
                        "FR-SEC-002",
                        branch.key,
                        SubjectKind.FUNCTION,
                        span,
                        f"sec002:{idx}:{fn_node.name.value}:{span.start}",
                        sorted_fields(function=fn_node.name.value, reason="allow_guest_endpoint"),
                    )
                )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_broad_destructive_db(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-SEC-003: Broad destructive DB operation (truncate or unfiltered delete)."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    for idx, call in enumerate(iter_parso_calls(tree, smap)):
        if call.callee == "frappe.db.truncate":
            evidence.append(
                make_evidence(
                    "FR-SEC-003",
                    branch.key,
                    SubjectKind.CALL,
                    call.span,
                    f"sec003:trunc:{idx}:{call.span.start}",
                    sorted_fields(callee=call.callee, reason="broad_db_truncate"),
                )
            )
        elif call.callee == "frappe.db.delete" and len(call.pos_args) < 2 and "filters" not in call.kw_args:
            evidence.append(
                make_evidence(
                    "FR-SEC-003",
                    branch.key,
                    SubjectKind.CALL,
                    call.span,
                    f"sec003:del:{idx}:{call.span.start}",
                    sorted_fields(callee=call.callee, reason="unfiltered_db_delete"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_ignored_has_permission(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-SEC-004: frappe.has_permission() return value ignored without throw=True."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    for idx, call in enumerate(iter_parso_calls(tree, smap)):
        if call.callee != "frappe.has_permission" or not call.is_expression_stmt:
            continue
        throw_arg = call.kw_args.get("throw")
        if throw_arg is not None and throw_arg.get_code().strip() == "True":
            continue
        evidence.append(
            make_evidence(
                "FR-SEC-004",
                branch.key,
                SubjectKind.CALL,
                call.span,
                f"sec004:{idx}:{call.span.start}",
                sorted_fields(callee=call.callee, reason="ignored_has_permission_result"),
            )
        )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_permission_bypass_in_whitelist(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-SEC-005: ignore_permissions=True or frappe.get_all inside @frappe.whitelist()."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    wl_fns = _whitelisted_func_map(tree)
    if not wl_fns:
        return BranchOutcome(state=BranchState.EVALUATED, evaluated_candidates=0)
    evidence = []
    for idx, call in enumerate(iter_parso_calls(tree, smap)):
        if call.func_name not in wl_fns:
            continue
        ign = call.kw_args.get("ignore_permissions")
        has_ign = ign is not None and ign.get_code().strip() == "True"
        if has_ign or call.callee == "frappe.get_all":
            evidence.append(
                make_evidence(
                    "FR-SEC-005",
                    branch.key,
                    SubjectKind.CALL,
                    call.span,
                    f"sec005:{idx}:{call.callee}:{call.span.start}",
                    sorted_fields(callee=call.callee, function=call.func_name, reason="permission_bypass_in_endpoint"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_unscoped_publish_realtime(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-SEC-006: Site-wide frappe.publish_realtime without user/doctype/docname/room."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    for idx, call in enumerate(iter_parso_calls(tree, smap)):
        if call.callee != "frappe.publish_realtime":
            continue
        if not ({"user", "doctype", "docname", "room"} & set(call.kw_args.keys())) and len(call.pos_args) < 3:
            evidence.append(
                make_evidence(
                    "FR-SEC-006",
                    branch.key,
                    SubjectKind.CALL,
                    call.span,
                    f"sec006:{idx}:{call.span.start}",
                    sorted_fields(callee=call.callee, reason="unscoped_publish_realtime"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_whitelisted_test_endpoint(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-SEC-007: @frappe.whitelist() inside test_*.py."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    for idx, (fn_node, decs, _) in enumerate(iter_parso_functions(tree)):
        is_wl, _, _ = parse_whitelist_decorator(decs)
        if is_wl:
            span = parso_node_span(smap, fn_node.name)
            if span is not None:
                evidence.append(
                    make_evidence(
                        "FR-SEC-007",
                        branch.key,
                        SubjectKind.FUNCTION,
                        span,
                        f"sec007:{idx}:{fn_node.name.value}:{span.start}",
                        sorted_fields(function=fn_node.name.value, reason="whitelisted_test_endpoint"),
                    )
                )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_broad_all_role_permission(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-SEC-008: Broad 'All'-role write/create/delete/submit permission in DocType JSON."""
    json_res = ctx.fact(Capability.JSON)
    if json_res.value is None or not isinstance(json_res.value.root, JsonObject):
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    root = json_res.value.root
    dt_node = root.get("doctype")
    if not isinstance(dt_node, JsonString) or dt_node.value != "DocType":
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    perms = root.get("permissions")
    if not isinstance(perms, JsonArray):
        return BranchOutcome(state=BranchState.EVALUATED, evaluated_candidates=0)
    evidence = []
    for idx, elem in enumerate(perms.elements):
        if not isinstance(elem, JsonObject):
            continue
        role = elem.get("role")
        if not isinstance(role, JsonString) or role.value != "All":
            continue
        if_owner = elem.get("if_owner")
        if (isinstance(if_owner, JsonNumber) and if_owner.value == 1) or (
            isinstance(if_owner, JsonBool) and if_owner.value
        ):
            continue
        for perm_key in ("write", "create", "delete", "submit"):
            pval = elem.get(perm_key)
            if (isinstance(pval, JsonNumber) and pval.value == 1) or (isinstance(pval, JsonBool) and pval.value):
                evidence.append(
                    make_evidence(
                        "FR-SEC-008",
                        branch.key,
                        SubjectKind.SCHEMA_MEMBER,
                        role.span,
                        f"sec008:{idx}:{perm_key}",
                        sorted_fields(role="All", target=perm_key, reason="broad_all_role_permission"),
                    )
                )
                break
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(perms.elements))


def _detect_set_user(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-SEC-009: Session identity switching via frappe.set_user()."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    evidence = [
        make_evidence("FR-SEC-009", branch.key, SubjectKind.CALL, c.span, f"sec009:{i}:{c.span.start}", sorted_fields(callee=c.callee, reason="session_identity_switch"))
        for i, c in enumerate(iter_parso_calls(py_res.value.source.tree, py_res.value.source_map))
        if c.callee == "frappe.set_user"
    ]
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_direct_fs_access(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-SEC-010: Direct filesystem access review."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    evidence = [
        make_evidence("FR-SEC-010", branch.key, SubjectKind.CALL, c.span, f"sec010:{i}:{c.callee}:{c.span.start}", sorted_fields(callee=c.callee, reason="direct_filesystem_access"))
        for i, c in enumerate(iter_parso_calls(py_res.value.source.tree, py_res.value.source_map))
        if c.callee in _FS_CALLEES
    ]
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_exception_leakage(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-SEC-011: Exception traceback returned or thrown to client."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    evidence = [
        make_evidence("FR-SEC-011", branch.key, SubjectKind.CALL, c.span, f"sec011:{i}:{c.callee}:{c.span.start}", sorted_fields(callee=c.callee, reason="exception_traceback_leakage"))
        for i, c in enumerate(iter_parso_calls(py_res.value.source.tree, py_res.value.source_map))
        if c.callee in ("traceback.format_exc", "frappe.get_traceback") and c.func_name is not None
    ]
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_dynamic_exec(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-SEC-012: Dynamic code execution (eval / exec / frappe.safe_eval) review."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    evidence = [
        make_evidence("FR-SEC-012", branch.key, SubjectKind.CALL, c.span, f"sec012:{i}:{c.callee}:{c.span.start}", sorted_fields(callee=c.callee, reason="dynamic_code_execution"))
        for i, c in enumerate(iter_parso_calls(py_res.value.source.tree, py_res.value.source_map))
        if c.callee in _DYNAMIC_EXEC_CALLEES
    ]
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_unsafe_template(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-SEC-013: Unsafe template rendering (render_template / mark_safe / Markup) review."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    evidence = [
        make_evidence("FR-SEC-013", branch.key, SubjectKind.CALL, c.span, f"sec013:{i}:{c.callee}:{c.span.start}", sorted_fields(callee=c.callee, reason="unsafe_template_rendering"))
        for i, c in enumerate(iter_parso_calls(py_res.value.source.tree, py_res.value.source_map))
        if c.callee in _TEMPLATE_CALLEES
    ]
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_missing_wl_annotations(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-SEC-014 (opt-in): Missing parameter type annotations on @frappe.whitelist() endpoint."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    for fn_node, decs, cls_name in iter_parso_functions(tree):
        is_wl, _, _ = parse_whitelist_decorator(decs)
        if not is_wl:
            continue
        for param in fn_node.get_params():
            pname = param.name.value
            if cls_name and pname in ("self", "cls"):
                continue
            if param.annotation is None:
                span = parso_node_span(smap, param)
                if span is not None:
                    evidence.append(
                        make_evidence(
                            "FR-SEC-014",
                            branch.key,
                            SubjectKind.PARAMETER,
                            span,
                            f"sec014:{fn_node.name.value}:{pname}:{span.start}",
                            sorted_fields(function=fn_node.name.value, target=pname, reason="missing_whitelist_param_annotation"),
                        )
                    )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_mutating_get_endpoint(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-SEC-015: State-mutating side effects inside GET-allowed @frappe.whitelist() endpoint."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    for idx, (fn_node, decs, _) in enumerate(iter_parso_functions(tree)):
        is_wl, _, methods = parse_whitelist_decorator(decs)
        if not is_wl:
            continue
        if methods is not None and "GET" not in methods:
            continue
        for call in iter_parso_calls(fn_node, smap):
            method_name = call.callee.rsplit(".", 1)[-1] if "." in call.callee else ""
            if call.callee in _MUTATING_CALLEES or method_name in _MUTATING_METHOD_NAMES:
                span = parso_node_span(smap, fn_node.name)
                if span is not None:
                    evidence.append(
                        make_evidence(
                            "FR-SEC-015",
                            branch.key,
                            SubjectKind.FUNCTION,
                            span,
                            f"sec015:{idx}:{fn_node.name.value}:{span.start}",
                            sorted_fields(function=fn_node.name.value, target=call.callee, reason="mutation_in_get_endpoint"),
                        )
                    )
                break
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


FR_SEC_001 = RuleSpec("FR-SEC-001", "SQL string interpolation in frappe.db.sql", SubjectKind.CALL, (RuleBranch("python-sql-injection", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("frappe-sql-format-injection",), evidence_schema=GENERIC_CALL_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.WARNING), _detect_sql_injection, lambda e: "Avoid string interpolation or formatting in `frappe.db.sql()`; use parameterized queries or `frappe.qb`.")
FR_SEC_002 = RuleSpec("FR-SEC-002", "Guest-accessible endpoint review", SubjectKind.FUNCTION, (RuleBranch("python-allow-guest", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("guest-whitelisted-method",), evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.INFO), _detect_allow_guest, lambda e: "Review `@frappe.whitelist(allow_guest=True)` endpoint for authorization and rate-limiting safety.")
FR_SEC_003 = RuleSpec("FR-SEC-003", "Broad destructive database operation", SubjectKind.CALL, (RuleBranch("python-destructive-db", SourceDomain.PYTHON, ("PYTHON",), evidence_schema=GENERIC_CALL_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.WARNING), _detect_broad_destructive_db, lambda e: "Broad destructive DB operation without explicit filters.")
FR_SEC_004 = RuleSpec("FR-SEC-004", "Ignored permission check", SubjectKind.CALL, (RuleBranch("python-ignored-perm", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("unchecked-frappe-permission-call",), evidence_schema=GENERIC_CALL_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.ERROR), _detect_ignored_has_permission, lambda e: "`frappe.has_permission()` return value is ignored; check it or pass `throw=True`.")
FR_SEC_005 = RuleSpec("FR-SEC-005", "Permission bypass inside whitelisted endpoint", SubjectKind.CALL, (RuleBranch("python-perm-bypass", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("relaxed-permissions",), evidence_schema=GENERIC_CALL_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.WARNING), _detect_permission_bypass_in_whitelist, lambda e: "Permission bypass (`ignore_permissions=True` or `frappe.get_all`) inside a `@frappe.whitelist()` endpoint.")
FR_SEC_006 = RuleSpec("FR-SEC-006", "Site-wide frappe.publish_realtime without scope", SubjectKind.CALL, (RuleBranch("python-publish-realtime", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("frappe-realtime-pick-room",), evidence_schema=GENERIC_CALL_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.WARNING), _detect_unscoped_publish_realtime, lambda e: "Scope `frappe.publish_realtime()` with `user`, `doctype`/`docname`, or `room` to prevent leaking events site-wide.")
FR_SEC_007 = RuleSpec("FR-SEC-007", "Unprotected test endpoint decorated with @frappe.whitelist()", SubjectKind.FUNCTION, (RuleBranch("python-test-whitelist", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("frappe-test-whitelist-missing-protection",), applicability=BranchApplicability(path=PathProfile.TEST_OR_HELPER), evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.ERROR), _detect_whitelisted_test_endpoint, lambda e: "Remove `@frappe.whitelist()` from test helper functions; they are exposed in production.")
FR_SEC_008 = RuleSpec("FR-SEC-008", "Broad All-role permission grant in DocType JSON", SubjectKind.SCHEMA_MEMBER, (RuleBranch("json-all-role-perm", SourceDomain.JSON, ("JSON",), evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.WARNING), _detect_broad_all_role_permission, lambda e: "Avoid granting write/create/delete/submit permissions to the `All` role in DocType JSON.")
FR_SEC_009 = RuleSpec("FR-SEC-009", "Session identity switching review", SubjectKind.CALL, (RuleBranch("python-set-user", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("frappe-setuser",), evidence_schema=GENERIC_CALL_SCHEMA),), RuleDefaultPolicy(False, DiagnosticSeverity.INFO), _detect_set_user, lambda e: "Review `frappe.set_user()` usage; always restore the original user in a `finally` block.")
FR_SEC_010 = RuleSpec("FR-SEC-010", "Direct filesystem access review", SubjectKind.CALL, (RuleBranch("python-fs-access", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("frappe-security-file-traversal",), evidence_schema=GENERIC_CALL_SCHEMA),), RuleDefaultPolicy(False, DiagnosticSeverity.INFO), _detect_direct_fs_access, lambda e: "Review direct filesystem access for path-traversal and multi-tenant isolation safety.")
FR_SEC_011 = RuleSpec("FR-SEC-011", "Exception formatting / leakage review", SubjectKind.CALL, (RuleBranch("python-exc-leak", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("frappe-format-string-injection",), evidence_schema=GENERIC_CALL_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.INFO), _detect_exception_leakage, lambda e: "Avoid exposing raw tracebacks to clients; log via `frappe.log_error()` instead.")
FR_SEC_012 = RuleSpec("FR-SEC-012", "Dynamic code execution review", SubjectKind.CALL, (RuleBranch("python-dynamic-exec", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("frappe-codeinjection-eval",), evidence_schema=GENERIC_CALL_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.INFO), _detect_dynamic_exec, lambda e: "Review dynamic code execution (`eval`/`exec`/`safe_eval`) for untrusted input.")
FR_SEC_013 = RuleSpec("FR-SEC-013", "Unsafe template rendering review", SubjectKind.CALL, (RuleBranch("python-unsafe-template", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("frappe-ssti",), evidence_schema=GENERIC_CALL_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.INFO), _detect_unsafe_template, lambda e: "Review template rendering / raw HTML marking for XSS safety.")
FR_SEC_014 = RuleSpec("FR-SEC-014", "Missing parameter type annotations on whitelisted endpoint", SubjectKind.PARAMETER, (RuleBranch("python-wl-annotations", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("missing-argument-type-hint",), evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(False, DiagnosticSeverity.INFO), _detect_missing_wl_annotations, lambda e: "Annotate `@frappe.whitelist()` parameters so Frappe enforces runtime argument type validation.")
FR_SEC_015 = RuleSpec("FR-SEC-015", "State-mutating side effects inside GET-allowed whitelisted endpoint", SubjectKind.FUNCTION, (RuleBranch("python-get-mutation", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("whitelisted-side-effect-on-get",), applicability=BranchApplicability(path=PathProfile.NOT_TEST), evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.WARNING), _detect_mutating_get_endpoint, lambda e: "Restrict mutating `@frappe.whitelist()` endpoints with `methods=['POST']` to prevent CSRF/GET mutations.")

RULES: tuple[RuleSpec, ...] = (
    FR_SEC_001, FR_SEC_002, FR_SEC_003, FR_SEC_004, FR_SEC_005,
    FR_SEC_006, FR_SEC_007, FR_SEC_008, FR_SEC_009, FR_SEC_010,
    FR_SEC_011, FR_SEC_012, FR_SEC_013, FR_SEC_014, FR_SEC_015,
)

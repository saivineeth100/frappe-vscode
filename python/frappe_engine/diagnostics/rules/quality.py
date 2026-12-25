"""Coding style & quality diagnostic rules: FR-QL-001 through FR-QL-006 (WP-R08, C09)."""

from __future__ import annotations

from ..context import ValidationContext
from ..facts import Capability
from ..models import (
    BranchState,
    DiagnosticSeverity,
    FactStatus,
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
    iter_js_calls,
    iter_parso_calls,
    iter_parso_functions,
    make_evidence,
    parso_node_span,
    sorted_fields,
)


def _detect_single_param_args(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-QL-001 (opt-in): Function whose sole parameter is literally named `args`."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    evaluated = 0
    for fn_node, _, cls_name in iter_parso_functions(tree):
        evaluated += 1
        params = [p for p in fn_node.get_params()]
        non_self = [p for p in params if p.name.value not in ("self", "cls")] if cls_name else params
        if len(non_self) == 1 and non_self[0].name.value == "args" and not non_self[0].star_count:
            span = parso_node_span(smap, non_self[0])
            if span is not None:
                evidence.append(
                    make_evidence(
                        "FR-QL-001",
                        branch.key,
                        SubjectKind.PARAMETER,
                        span,
                        f"ql001:{fn_node.name.value}:{span.start}",
                        sorted_fields(function=fn_node.name.value, reason="single_args_parameter"),
                    )
                )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=evaluated)


def _detect_js_in_list(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-QL-002: Legacy JS in_list() helper instead of Array.prototype.includes() (Tree-sitter AST)."""
    js_res = ctx.fact(Capability.JAVASCRIPT)
    if js_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if js_res.value is None or js_res.value.scan.tree is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    smap = js_res.value.source_map
    evidence = []
    for idx, call in enumerate(iter_js_calls(js_res.value.scan.tree, smap)):
        if call.callee != "in_list":
            continue
        evidence.append(
            make_evidence(
                "FR-QL-002",
                branch.key,
                SubjectKind.CALL,
                call.span,
                f"ql002:{idx}:{call.span.start}",
                sorted_fields(callee="in_list", replacement="Array.prototype.includes", reason="legacy_in_list_helper"),
            )
        )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_redundant_get_doc_dict(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-QL-003 (opt-in): frappe.get_doc({'doctype': ..., 'name': ...}) lookup wrapper."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    for idx, call in enumerate(iter_parso_calls(tree, smap)):
        if call.callee != "frappe.get_doc" or len(call.pos_args) != 1:
            continue
        arg_code = call.pos_args[0].get_code().strip()
        if arg_code.startswith("{") and ("'doctype'" in arg_code or '"doctype"' in arg_code) and ("'name'" in arg_code or '"name"' in arg_code):
            evidence.append(
                make_evidence(
                    "FR-QL-003",
                    branch.key,
                    SubjectKind.CALL,
                    call.span,
                    f"ql003:{idx}:{call.span.start}",
                    sorted_fields(callee=call.callee, reason="redundant_dict_get_doc"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_print_call(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-QL-004 (opt-in): print() statement review."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    for idx, call in enumerate(iter_parso_calls(tree, smap)):
        if call.callee != "print":
            continue
        evidence.append(
            make_evidence(
                "FR-QL-004",
                branch.key,
                SubjectKind.CALL,
                call.span,
                f"ql004:{idx}:{call.span.start}",
                sorted_fields(callee="print", reason="print_statement_review"),
            )
        )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_map_filter_call(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-QL-005 (opt-in): map() / filter() coding style review."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    for idx, call in enumerate(iter_parso_calls(tree, smap)):
        if call.callee not in ("map", "filter"):
            continue
        evidence.append(
            make_evidence(
                "FR-QL-005",
                branch.key,
                SubjectKind.CALL,
                call.span,
                f"ql005:{idx}:{call.callee}:{call.span.start}",
                sorted_fields(callee=call.callee, reason="functional_map_filter_review"),
            )
        )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_debug_true_query(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-QL-006 (opt-in): debug=True passed to Frappe DB/query API."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    for idx, call in enumerate(iter_parso_calls(tree, smap)):
        if not call.callee.startswith("frappe."):
            continue
        dbg = call.kw_args.get("debug")
        if dbg is not None and dbg.get_code().strip() in ("True", "1"):
            evidence.append(
                make_evidence(
                    "FR-QL-006",
                    branch.key,
                    SubjectKind.ARGUMENT,
                    call.span,
                    f"ql006:{idx}:{call.callee}:{call.span.start}",
                    sorted_fields(callee=call.callee, reason="debug_true_argument"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


FR_QL_001 = RuleSpec(
    id="FR-QL-001",
    title="Single parameter named args",
    subject_kind=SubjectKind.PARAMETER,
    branches=(
        RuleBranch(
            "python-single-args",
            SourceDomain.PYTHON,
            ("PYTHON",),
            upstream_selectors=("overusing-args",),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=False, severity=DiagnosticSeverity.INFO),
    detector=_detect_single_param_args,
    format_message=lambda evs: "Avoid a single untyped `args` parameter; declare explicit named parameters.",
)

FR_QL_002 = RuleSpec(
    id="FR-QL-002",
    title="Legacy JS in_list() helper",
    subject_kind=SubjectKind.CALL,
    branches=(
        RuleBranch(
            "js-in-list",
            SourceDomain.JAVASCRIPT,
            ("JAVASCRIPT",),
            upstream_selectors=("use-vanilla-js-include",),
            evidence_schema=GENERIC_CALL_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_js_in_list,
    format_message=lambda evs: "Prefer `array.includes(item)` over legacy `in_list(array, item)`.",
)

FR_QL_003 = RuleSpec(
    id="FR-QL-003",
    title="Redundant frappe.get_doc dict wrapper",
    subject_kind=SubjectKind.CALL,
    branches=(
        RuleBranch(
            "python-redundant-get-doc",
            SourceDomain.PYTHON,
            ("PYTHON",),
            upstream_selectors=("useless-get-doc-dict",),
            evidence_schema=GENERIC_CALL_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=False, severity=DiagnosticSeverity.INFO),
    detector=_detect_redundant_get_doc_dict,
    format_message=lambda evs: "Prefer `frappe.get_doc(doctype, name)` over passing a dict with `doctype` and `name`.",
)

FR_QL_004 = RuleSpec(
    id="FR-QL-004",
    title="print() statement review",
    subject_kind=SubjectKind.CALL,
    branches=(
        RuleBranch(
            "python-print",
            SourceDomain.PYTHON,
            ("PYTHON",),
            upstream_selectors=("frappe-print-function-in-doctypes",),
            evidence_schema=GENERIC_CALL_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=False, severity=DiagnosticSeverity.INFO),
    detector=_detect_print_call,
    format_message=lambda evs: "Avoid `print()` in application code; use `frappe.logger()` instead.",
)

FR_QL_005 = RuleSpec(
    id="FR-QL-005",
    title="map() / filter() coding style review",
    subject_kind=SubjectKind.CALL,
    branches=(
        RuleBranch(
            "python-map-filter",
            SourceDomain.PYTHON,
            ("PYTHON",),
            upstream_selectors=("frappe-no-functional-code",),
            evidence_schema=GENERIC_CALL_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=False, severity=DiagnosticSeverity.INFO),
    detector=_detect_map_filter_call,
    format_message=lambda evs: "Consider a list comprehension or generator expression instead of `map()`/`filter()`.",
)

FR_QL_006 = RuleSpec(
    id="FR-QL-006",
    title="debug=True query argument left in code",
    subject_kind=SubjectKind.ARGUMENT,
    branches=(
        RuleBranch(
            "python-debug-true",
            SourceDomain.PYTHON,
            ("PYTHON",),
            upstream_selectors=("frappe-query-debug-statement",),
            evidence_schema=GENERIC_CALL_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=False, severity=DiagnosticSeverity.INFO),
    detector=_detect_debug_true_query,
    format_message=lambda evs: "Remove `debug=True` before committing production query calls.",
)

RULES: tuple[RuleSpec, ...] = (FR_QL_001, FR_QL_002, FR_QL_003, FR_QL_004, FR_QL_005, FR_QL_006)

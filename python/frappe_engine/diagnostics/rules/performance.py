"""Performance diagnostic rules: FR-PF-001 (N+1 DB/doc query in loop) (WP-R05, C09)."""

from __future__ import annotations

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
    line_col_span,
    make_evidence,
    sorted_fields,
)

from enum import StrEnum


class NPlusOneCallee(StrEnum):
    GET_DOC = "frappe.get_doc"
    GET_VALUE = "frappe.get_value"
    GET_LIST = "frappe.get_list"
    DB_GET_VALUE = "frappe.db.get_value"
    DB_GET_VALUES = "frappe.db.get_values"
    DB_GET_SINGLE_VALUE = "frappe.db.get_single_value"
    DB_EXISTS = "frappe.db.exists"
    DB_COUNT = "frappe.db.count"
    DB_SQL = "frappe.db.sql"
    DB_SET_VALUE = "frappe.db.set_value"


_N_PLUS_ONE_CALLEES = frozenset(NPlusOneCallee)


def _format_n_plus_one_message(evs) -> str:
    callee = dict((f.name, f.value) for f in evs[0].fields).get("callee")
    if callee == NPlusOneCallee.DB_SET_VALUE:
        advice = "Consider batching updates with `frappe.qb.update()` or a single bulk update."
    elif callee == NPlusOneCallee.GET_LIST:
        advice = "Consider fetching all needed rows in a single `frappe.get_list` with an `['in', ...]` filter."
    elif callee == NPlusOneCallee.DB_SQL:
        advice = "Consider consolidating into a single set-based query or using `frappe.qb`."
    else:
        advice = "Consider batching with `frappe.get_all` or a single query."
    return f"Potential N+1 query: '{callee}' is called inside a loop. {advice}"


def _detect_n_plus_one(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    smap = py_res.value.source_map
    reg = ctx.registry
    evidence = []
    candidates = 0
    for idx, call in enumerate(py_res.value.analysis.frappe_calls):
        if not call.in_loop or call.is_dict_doc:
            continue
        spec = reg.py_methods.get(call.callee)
        is_n1 = (spec is not None and getattr(spec, "n_plus_one_in_loop", False)) or (
            call.callee in _N_PLUS_ONE_CALLEES
        )
        if not is_n1:
            continue
        candidates += 1
        span = line_col_span(smap, call.line, call.col, call.end_line, call.end_col)
        evidence.append(
            make_evidence(
                "FR-PF-001",
                branch.key,
                SubjectKind.CALL,
                span,
                f"n1:{idx}:{call.callee}:{span.start}",
                sorted_fields(
                    callee=call.callee,
                    reason="query_inside_loop",
                    doctype=call.doctype_arg,
                ),
            )
        )
    return BranchOutcome(
        evidence=tuple(evidence),
        state=BranchState.EVALUATED,
        evaluated_candidates=candidates,
    )


FR_PF_001 = RuleSpec(
    id="FR-PF-001",
    title="Repeated database or document query inside a loop (N+1)",
    subject_kind=SubjectKind.CALL,
    branches=(
        RuleBranch(
            key="python-loop-query",
            domain=SourceDomain.PYTHON,
            capabilities=("PYTHON",),
            applicability=BranchApplicability(path=PathProfile.NOT_TEST),
            evidence_schema=GENERIC_CALL_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.INFO),
    detector=_detect_n_plus_one,
    format_message=_format_n_plus_one_message,
)

RULES: tuple[RuleSpec, ...] = (FR_PF_001,)

"""Performance diagnostic rules: FR-PF-001 (N+1 DB/doc query in loop) (WP-R05, C09)."""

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
from ..runner import BranchOutcome
from ._helpers import (
    GENERIC_CALL_SCHEMA,
    line_col_span,
    make_evidence,
    sorted_fields,
)

_N_PLUS_ONE_CALLEES = frozenset(
    {
        "frappe.get_doc",
        "frappe.get_value",
        "frappe.get_all",
        "frappe.get_list",
        "frappe.db.get_value",
        "frappe.db.get_values",
        "frappe.db.get_single_value",
        "frappe.db.exists",
        "frappe.db.count",
        "frappe.db.sql",
        "frappe.db.set_value",
    }
)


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
        if not call.in_loop:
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
            evidence_schema=GENERIC_CALL_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.INFO),
    detector=_detect_n_plus_one,
    format_message=lambda evs: (
        f"Potential N+1 query: '{dict((f.name, f.value) for f in evs[0].fields).get('callee')}' "
        "is called inside a loop. Consider batching with `frappe.get_all` or a single query."
    ),
)

RULES: tuple[RuleSpec, ...] = (FR_PF_001,)

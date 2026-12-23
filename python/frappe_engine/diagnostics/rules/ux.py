"""User-facing message diagnostic rules: FR-UX-001 and FR-UX-002 (WP-R13, C09)."""

from __future__ import annotations

import re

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
    eval_string_literal,
    iter_parso_calls,
    make_evidence,
    sorted_fields,
)

_PY_UX_CALLEES = frozenset({"frappe.throw", "frappe.msgprint"})
_JS_UX_RE = re.compile(r"\bfrappe\.(throw|msgprint|show_alert)\s*\(\s*(['\"])([^'\"]+)\2")
_JS_CUSTOM_BTN_RE = re.compile(r"\bfrm\.add_custom_button\s*\(\s*(['\"])([^'\"]+)\1")


def _detect_untranslated_ux_message(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-UX-001: Untranslated literal string passed to frappe.throw / msgprint / show_alert."""
    if branch.domain is SourceDomain.PYTHON:
        py_res = ctx.fact(Capability.PYTHON)
        if py_res.status is FactStatus.NOT_APPLICABLE:
            return BranchOutcome(state=BranchState.NOT_APPLICABLE)
        if py_res.value is None:
            return BranchOutcome(state=BranchState.UNAVAILABLE)
        tree = py_res.value.source.tree
        smap = py_res.value.source_map
        evidence = []
        for idx, call in enumerate(iter_parso_calls(tree, smap)):
            if call.callee not in _PY_UX_CALLEES:
                continue
            msg_node = call.pos_args[0] if call.pos_args else call.kw_args.get("msg")
            lit = eval_string_literal(msg_node) if msg_node is not None else None
            if lit is not None and lit.strip():
                evidence.append(
                    make_evidence(
                        "FR-UX-001",
                        branch.key,
                        SubjectKind.CALL,
                        call.span,
                        f"ux001:py:{idx}:{call.span.start}",
                        sorted_fields(callee=call.callee, reason="untranslated_user_message"),
                    )
                )
        return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))

    js_res = ctx.fact(Capability.JAVASCRIPT)
    if js_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if js_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = js_res.value.source_map
    text = ctx.source.text
    comment_ranges = [(c.span.start, c.span.end) for c in js_res.value.scan.comments]
    evidence = []
    for idx, m in enumerate(_JS_UX_RE.finditer(text)):
        if any(cs <= m.start() < ce for cs, ce in comment_ranges):
            continue
        span = smap.span(m.start(), m.end())
        evidence.append(
            make_evidence(
                "FR-UX-001",
                branch.key,
                SubjectKind.CALL,
                span,
                f"ux001:js:{idx}:{m.start()}",
                sorted_fields(callee=f"frappe.{m.group(1)}", reason="untranslated_user_message"),
            )
        )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_untranslated_custom_button(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-UX-002: Untranslated string literal passed as label to frm.add_custom_button()."""
    js_res = ctx.fact(Capability.JAVASCRIPT)
    if js_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if js_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    smap = js_res.value.source_map
    text = ctx.source.text
    comment_ranges = [(c.span.start, c.span.end) for c in js_res.value.scan.comments]
    evidence = []
    for idx, m in enumerate(_JS_CUSTOM_BTN_RE.finditer(text)):
        if any(cs <= m.start() < ce for cs, ce in comment_ranges):
            continue
        span = smap.span(m.start(), m.end())
        evidence.append(
            make_evidence(
                "FR-UX-002",
                branch.key,
                SubjectKind.CALL,
                span,
                f"ux002:{idx}:{m.start()}",
                sorted_fields(callee="frm.add_custom_button", reason="untranslated_custom_button_label"),
            )
        )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


FR_UX_001 = RuleSpec(
    id="FR-UX-001",
    title="Untranslated user-facing message",
    subject_kind=SubjectKind.CALL,
    branches=(
        RuleBranch("python-ux-message", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("frappe-missing-translate-function-python",), evidence_schema=GENERIC_CALL_SCHEMA),
        RuleBranch("js-ux-message", SourceDomain.JAVASCRIPT, ("JAVASCRIPT",), upstream_selectors=("frappe-missing-translate-function-js",), evidence_schema=GENERIC_CALL_SCHEMA),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_untranslated_ux_message,
    format_message=lambda evs: "Wrap user-facing messages in `_()` (Python) or `__()` (JavaScript) for translation.",
)

FR_UX_002 = RuleSpec(
    id="FR-UX-002",
    title="Untranslated frm.add_custom_button label",
    subject_kind=SubjectKind.CALL,
    branches=(
        RuleBranch("js-custom-button", SourceDomain.JAVASCRIPT, ("JAVASCRIPT",), evidence_schema=GENERIC_CALL_SCHEMA),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_untranslated_custom_button,
    format_message=lambda evs: "Wrap `frm.add_custom_button` labels in `__()` for translation.",
)

RULES: tuple[RuleSpec, ...] = (FR_UX_001, FR_UX_002)

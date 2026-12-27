"""User-facing message diagnostic rules: FR-UX-001 and FR-UX-002 (WP-R13, C09)."""

from __future__ import annotations

from enum import StrEnum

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
    eval_string_literal,
    iter_js_calls,
    iter_parso_calls,
    js_node_span,
    js_string_literal_value,
    make_evidence,
    sorted_fields,
)


class PyUxCallee(StrEnum):
    THROW = "frappe.throw"
    MSGPRINT = "frappe.msgprint"


class JsUxCallee(StrEnum):
    THROW = "frappe.throw"
    MSGPRINT = "frappe.msgprint"
    SHOW_ALERT = "frappe.show_alert"


_PY_UX_CALLEES = frozenset(PyUxCallee)
_JS_UX_CALLEES = frozenset(JsUxCallee)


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
    if js_res.value is None or js_res.value.scan.tree is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = js_res.value.source_map
    evidence = []
    for idx, call in enumerate(iter_js_calls(js_res.value.scan.tree, smap)):
        if call.callee not in _JS_UX_CALLEES or not call.args:
            continue
        lit = js_string_literal_value(call.args[0])
        if lit is not None and lit.strip() and not ("{{" in lit and "_(" in lit):
            evidence.append(
                make_evidence(
                    "FR-UX-001",
                    branch.key,
                    SubjectKind.CALL,
                    call.span,
                    f"ux001:js:{idx}:{call.span.start}",
                    sorted_fields(callee=call.callee, reason="untranslated_user_message"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_untranslated_custom_button(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-UX-002: Untranslated string literal passed as label or group to frm.add_custom_button() (Tree-sitter AST)."""
    js_res = ctx.fact(Capability.JAVASCRIPT)
    if js_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if js_res.value is None or js_res.value.scan.tree is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    smap = js_res.value.source_map
    evidence = []
    for idx, call in enumerate(iter_js_calls(js_res.value.scan.tree, smap)):
        if call.callee != "frm.add_custom_button" or not call.args:
            continue
        # Check label (arg 0) and optional group (arg 2)
        for arg_pos, role in ((0, "label"), (2, "group")):
            if arg_pos >= len(call.args):
                continue
            lit = js_string_literal_value(call.args[arg_pos])
            if lit is not None and lit.strip():
                span = js_node_span(smap, call.args[arg_pos]) or call.span
                evidence.append(
                    make_evidence(
                        "FR-UX-002",
                        branch.key,
                        SubjectKind.CALL,
                        span,
                        f"ux002:{idx}:{role}:{span.start}",
                        sorted_fields(
                            callee="frm.add_custom_button",
                            target=role,
                            reason="untranslated_custom_button_label",
                        ),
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
        RuleBranch(
            "js-custom-button",
            SourceDomain.JAVASCRIPT,
            ("JAVASCRIPT",),
            upstream_selectors=("frappe-missing-translation-button-text",),
            evidence_schema=GENERIC_CALL_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_untranslated_custom_button,
    format_message=lambda evs: "Wrap `frm.add_custom_button` labels in `__()` for translation.",
)

RULES: tuple[RuleSpec, ...] = (FR_UX_001, FR_UX_002)

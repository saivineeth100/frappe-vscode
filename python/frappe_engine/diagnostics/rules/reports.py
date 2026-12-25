"""Report diagnostic rules: FR-RP-001 and FR-RP-002 (WP-R12, C09)."""

from __future__ import annotations

from ..context import ValidationContext
from ..facts import Capability
from ..models import (
    BranchApplicability,
    BranchState,
    DiagnosticSeverity,
    PathProfile,
    RuleBranch,
    RuleDefaultPolicy,
    RuleSpec,
    SourceDomain,
    SubjectKind,
)
from ..models import BranchOutcome
from ._helpers import (
    GENERIC_REASON_SCHEMA,
    eval_string_literal,
    js_node_span,
    js_string_literal_value,
    make_evidence,
    parso_node_span,
    sorted_fields,
)


def _iter_parso_dict_pairs(tree: object):
    """Yield (key_str, value_node) pairs from Parso dict literals."""
    stack = [tree]
    while stack:
        node = stack.pop()
        children = getattr(node, "children", None)
        if not children:
            continue
        if getattr(node, "type", "") == "dictorsetmaker":
            i = 0
            while i + 2 < len(children):
                if getattr(children[i + 1], "value", None) == ":":
                    k = eval_string_literal(children[i])
                    if k is not None:
                        yield k, children[i + 2]
                    i += 3
                else:
                    i += 1
        for child in reversed(children):
            stack.append(child)


def _parso_is_translate_call(node: object) -> bool:
    code = getattr(node, "get_code", lambda: "")().strip()
    return code.startswith("_(") or code.startswith("frappe._(")


def _iter_js_object_pairs(root_node: object):
    """Yield (key_name, value_node) pairs from Tree-sitter JS object literals."""
    stack = [root_node]
    while stack:
        node = stack.pop()
        if getattr(node, "type", "") == "pair":
            key_node = node.child_by_field_name("key")
            val_node = node.child_by_field_name("value")
            if key_node is not None and val_node is not None:
                raw_key = key_node.text.decode("utf-8", errors="replace").strip().strip("\"'")
                yield raw_key, val_node
        for child in reversed(getattr(node, "children", ())):
            stack.append(child)


def _detect_untranslated_report_label(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-RP-001: Untranslated report column/filter label in Python or JS report files (AST-backed)."""
    evidence = []
    candidates = 0
    if branch.domain is SourceDomain.PYTHON:
        py_res = ctx.fact(Capability.PYTHON)
        if py_res.value is None:
            return BranchOutcome(state=BranchState.UNAVAILABLE)
        smap = py_res.value.source_map
        for idx, (key, val_node) in enumerate(_iter_parso_dict_pairs(py_res.value.source.tree)):
            if key != "label":
                continue
            candidates += 1
            lit = eval_string_literal(val_node)
            if lit and any(ch.isalpha() for ch in lit):
                span = parso_node_span(smap, val_node)
                if span is not None:
                    evidence.append(
                        make_evidence(
                            "FR-RP-001",
                            branch.key,
                            SubjectKind.TRANSLATION,
                            span,
                            f"rp001:py:{idx}:{span.start}",
                            sorted_fields(key=lit, reason="untranslated_report_label"),
                        )
                    )
    elif branch.domain is SourceDomain.JAVASCRIPT:
        js_res = ctx.fact(Capability.JAVASCRIPT)
        if js_res.value is None or js_res.value.scan.tree is None:
            return BranchOutcome(state=BranchState.UNAVAILABLE)
        smap = js_res.value.source_map
        for idx, (key, val_node) in enumerate(_iter_js_object_pairs(js_res.value.scan.tree.root_node)):
            if key != "label":
                continue
            candidates += 1
            lit = js_string_literal_value(val_node)
            if lit and any(ch.isalpha() for ch in lit):
                span = js_node_span(smap, val_node)
                if span is not None:
                    evidence.append(
                        make_evidence(
                            "FR-RP-001",
                            branch.key,
                            SubjectKind.TRANSLATION,
                            span,
                            f"rp001:js:{idx}:{span.start}",
                            sorted_fields(key=lit, reason="untranslated_report_label"),
                        )
                    )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


def _detect_translated_business_options(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-RP-002: Translated string used as business `options` value in report filter/column (AST-backed)."""
    evidence = []
    candidates = 0
    if branch.domain is SourceDomain.PYTHON:
        py_res = ctx.fact(Capability.PYTHON)
        if py_res.value is None:
            return BranchOutcome(state=BranchState.UNAVAILABLE)
        smap = py_res.value.source_map
        for idx, (key, val_node) in enumerate(_iter_parso_dict_pairs(py_res.value.source.tree)):
            if key != "options":
                continue
            candidates += 1
            if _parso_is_translate_call(val_node):
                span = parso_node_span(smap, val_node)
                if span is not None:
                    evidence.append(
                        make_evidence(
                            "FR-RP-002",
                            branch.key,
                            SubjectKind.TRANSLATION,
                            span,
                            f"rp002:py:{idx}:{span.start}",
                            sorted_fields(reason="translated_business_option_value"),
                        )
                    )
    elif branch.domain is SourceDomain.JAVASCRIPT:
        js_res = ctx.fact(Capability.JAVASCRIPT)
        if js_res.value is None or js_res.value.scan.tree is None:
            return BranchOutcome(state=BranchState.UNAVAILABLE)
        smap = js_res.value.source_map
        for idx, (key, val_node) in enumerate(_iter_js_object_pairs(js_res.value.scan.tree.root_node)):
            if key != "options":
                continue
            candidates += 1
            if getattr(val_node, "type", "") == "call_expression":
                callee_node = val_node.child_by_field_name("function")
                callee_txt = callee_node.text.decode("utf-8", errors="replace").strip() if callee_node else ""
                if callee_txt == "__":
                    span = js_node_span(smap, val_node)
                    if span is not None:
                        evidence.append(
                            make_evidence(
                                "FR-RP-002",
                                branch.key,
                                SubjectKind.TRANSLATION,
                                span,
                                f"rp002:js:{idx}:{span.start}",
                                sorted_fields(reason="translated_business_option_value"),
                            )
                        )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


FR_RP_001 = RuleSpec(
    id="FR-RP-001",
    title="Untranslated report column or filter label",
    subject_kind=SubjectKind.TRANSLATION,
    branches=(
        RuleBranch(
            key="report-python-label",
            domain=SourceDomain.PYTHON,
            capabilities=("PYTHON",),
            upstream_selectors=("frappe-missing-translate-function-in-report-python",),
            applicability=BranchApplicability(path=PathProfile.REPORT_PYTHON),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
        RuleBranch(
            key="report-js-label",
            domain=SourceDomain.JAVASCRIPT,
            capabilities=("JAVASCRIPT",),
            applicability=BranchApplicability(path=PathProfile.REPORT_JS),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_untranslated_report_label,
    format_message=lambda evs: "Wrap report column/filter `label` strings in `_()` (Python) or `__()` (JS).",
)

FR_RP_002 = RuleSpec(
    id="FR-RP-002",
    title="Translated strings used as business option values",
    subject_kind=SubjectKind.TRANSLATION,
    branches=(
        RuleBranch(
            key="report-python-options",
            domain=SourceDomain.PYTHON,
            capabilities=("PYTHON",),
            upstream_selectors=("frappe-translated-values-in-business-logic",),
            applicability=BranchApplicability(path=PathProfile.REPORT_PYTHON),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
        RuleBranch(
            key="report-js-options",
            domain=SourceDomain.JAVASCRIPT,
            capabilities=("JAVASCRIPT",),
            applicability=BranchApplicability(path=PathProfile.REPORT_JS),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_translated_business_options,
    format_message=lambda evs: "Do not wrap DocType names or Select `options` values in `_()` / `__()`.",
)

RULES: tuple[RuleSpec, ...] = (FR_RP_001, FR_RP_002)

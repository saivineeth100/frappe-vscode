"""Report diagnostic rules: FR-RP-001 and FR-RP-002 (WP-R12, C09)."""

from __future__ import annotations

import re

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
from ..runner import BranchOutcome
from ._helpers import (
    GENERIC_REASON_SCHEMA,
    make_evidence,
    sorted_fields,
)

_PY_UNTRANSLATED_LABEL_RE = re.compile(r'["\']label["\']\s*:\s*["\']([A-Za-z][^"\']*)["\']')
_JS_UNTRANSLATED_LABEL_RE = re.compile(r'\blabel\s*:\s*["\']([A-Za-z][^"\']*)["\']')
_PY_TRANSLATED_OPTIONS_RE = re.compile(r'["\']options["\']\s*:\s*(?:frappe\.)?_\(')
_JS_TRANSLATED_OPTIONS_RE = re.compile(r'\boptions\s*:\s*__\(')


def _detect_untranslated_report_label(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-RP-001: Untranslated report column/filter label in Python or JS report files."""
    smap_res = ctx.fact(Capability.SOURCE_MAP)
    if smap_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = smap_res.value
    text = ctx.source.text
    pattern = _PY_UNTRANSLATED_LABEL_RE if branch.domain is SourceDomain.PYTHON else _JS_UNTRANSLATED_LABEL_RE

    evidence = []
    for idx, m in enumerate(pattern.finditer(text)):
        span = smap.span(m.start(), m.end())
        evidence.append(
            make_evidence(
                "FR-RP-001",
                branch.key,
                SubjectKind.TRANSLATION,
                span,
                f"rp001:{idx}:{m.start()}",
                sorted_fields(key=m.group(1), reason="untranslated_report_label"),
            )
        )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_translated_business_options(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-RP-002: Translated string used as business `options` value in report filter/column."""
    smap_res = ctx.fact(Capability.SOURCE_MAP)
    if smap_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = smap_res.value
    text = ctx.source.text
    pattern = _PY_TRANSLATED_OPTIONS_RE if branch.domain is SourceDomain.PYTHON else _JS_TRANSLATED_OPTIONS_RE

    evidence = []
    for idx, m in enumerate(pattern.finditer(text)):
        span = smap.span(m.start(), m.end())
        evidence.append(
            make_evidence(
                "FR-RP-002",
                branch.key,
                SubjectKind.TRANSLATION,
                span,
                f"rp002:{idx}:{m.start()}",
                sorted_fields(reason="translated_business_option_value"),
            )
        )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


FR_RP_001 = RuleSpec(
    id="FR-RP-001",
    title="Untranslated report column or filter label",
    subject_kind=SubjectKind.TRANSLATION,
    branches=(
        RuleBranch(
            key="report-python-label",
            domain=SourceDomain.PYTHON,
            capabilities=("PYTHON",),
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

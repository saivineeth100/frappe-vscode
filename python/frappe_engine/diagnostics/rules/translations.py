"""Translation diagnostic rules: FR-TR-001 through FR-TR-007 (WP-R11, C09)."""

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
from ..models import BranchOutcome
from ._helpers import (
    GENERIC_REASON_SCHEMA,
    iter_parso_calls,
    make_evidence,
    sorted_fields,
)

_PLACEHOLDER_ONLY_RE = re.compile(r"^\s*(?:\{[0-9A-Za-z_]*\}|%[sdfr]|%[0-9.]*[df]|[\s:.,\-/|()\[\]]+)+\s*$")
_RAW_LABEL_RE = re.compile(r"\.label\b|meta\.get_label\(")


def _detect_empty_translation(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-TR-001: Empty translation key _('') / __('')."""
    tr_res = ctx.fact(Capability.TRANSLATIONS)
    if tr_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if tr_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    evidence = []
    for idx, call in enumerate(tr_res.value.calls):
        if call.first_arg_value is not None and call.first_arg_value.strip() == "":
            evidence.append(
                make_evidence(
                    "FR-TR-001",
                    branch.key,
                    SubjectKind.TRANSLATION,
                    call.span,
                    f"tr001:{idx}:{call.span.start}",
                    sorted_fields(role=call.language, key=call.first_arg_value, reason="empty_translation_key"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(tr_res.value.calls))


def _detect_placeholder_only(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-TR-002 (opt-in): Placeholder-only translation key like _('{0}')."""
    tr_res = ctx.fact(Capability.TRANSLATIONS)
    if tr_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if tr_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    evidence = []
    for idx, call in enumerate(tr_res.value.calls):
        val = call.first_arg_value
        if val and val.strip() and ("{" in val or "%" in val) and _PLACEHOLDER_ONLY_RE.match(val):
            evidence.append(
                make_evidence(
                    "FR-TR-002",
                    branch.key,
                    SubjectKind.TRANSLATION,
                    call.span,
                    f"tr002:{idx}:{call.span.start}",
                    sorted_fields(role=call.language, key=val, reason="placeholder_only_translation_key"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(tr_res.value.calls))


def _detect_boundary_whitespace(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-TR-003: Leading or trailing whitespace inside translation key."""
    tr_res = ctx.fact(Capability.TRANSLATIONS)
    if tr_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if tr_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    evidence = []
    for idx, call in enumerate(tr_res.value.calls):
        val = call.first_arg_value
        if val and val.strip() and (val[0].isspace() or val[-1].isspace()):
            evidence.append(
                make_evidence(
                    "FR-TR-003",
                    branch.key,
                    SubjectKind.TRANSLATION,
                    call.span,
                    f"tr003:{idx}:{call.span.start}",
                    sorted_fields(role=call.language, key=val, reason="boundary_whitespace_in_translation"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(tr_res.value.calls))


def _detect_python_preformatted_translation(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-TR-004: Python f-string/.format/% evaluated before _()."""
    tr_res = ctx.fact(Capability.TRANSLATIONS)
    if tr_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if tr_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    evidence = []
    for idx, call in enumerate(tr_res.value.calls):
        if call.language != "python":
            continue
        if call.is_fstring or call.has_inner_format:
            evidence.append(
                make_evidence(
                    "FR-TR-004",
                    branch.key,
                    SubjectKind.TRANSLATION,
                    call.span,
                    f"tr004:{idx}:{call.span.start}",
                    sorted_fields(role="python", reason="python_format_before_translate"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(tr_res.value.calls))


def _detect_js_preformatted_translation(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-TR-005: JS template interpolation or concatenation inside __()."""
    js_res = ctx.fact(Capability.JAVASCRIPT)
    if js_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if js_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    text = ctx.source.text
    evidence = []
    for idx, tr in enumerate(js_res.value.scan.translations):
        if tr.first_arg_value is not None:
            continue
        snippet = text[tr.span.start : tr.span.end]
        if "${" in snippet or "+" in snippet:
            evidence.append(
                make_evidence(
                    "FR-TR-005",
                    branch.key,
                    SubjectKind.TRANSLATION,
                    tr.span,
                    f"tr005:{idx}:{tr.span.start}",
                    sorted_fields(role="javascript", reason="js_format_before_translate"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(js_res.value.scan.translations))


def _detect_split_translation_concat(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-TR-006: Split translation string concatenation inside _()."""
    tr_res = ctx.fact(Capability.TRANSLATIONS)
    if tr_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if tr_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    evidence = []
    for idx, call in enumerate(tr_res.value.calls):
        if call.is_concatenated:
            evidence.append(
                make_evidence(
                    "FR-TR-006",
                    branch.key,
                    SubjectKind.TRANSLATION,
                    call.span,
                    f"tr006:{idx}:{call.span.start}",
                    sorted_fields(role=call.language, reason="concatenated_translation_string"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(tr_res.value.calls))


def _detect_untranslated_field_label_in_format(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-TR-007: Untranslated raw field label (e.g. df.label) passed to _(...).format(...)."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    for idx, call in enumerate(iter_parso_calls(tree, smap)):
        if call.callee not in ("_().format", "frappe._().format"):
            continue
        code = call.node.get_code().strip()
        if ".format(" not in code:
            continue
        fmt_tail = code.split(".format(", 1)[1]
        if _RAW_LABEL_RE.search(fmt_tail) and "_(" not in fmt_tail:
            evidence.append(
                make_evidence(
                    "FR-TR-007",
                    branch.key,
                    SubjectKind.TRANSLATION,
                    call.span,
                    f"tr007:{idx}:{call.span.start}",
                    sorted_fields(role="python", reason="untranslated_field_label_interpolated"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


FR_TR_001 = RuleSpec(
    id="FR-TR-001",
    title="Empty translation key",
    subject_kind=SubjectKind.TRANSLATION,
    branches=(
        RuleBranch(
            "translations-empty",
            SourceDomain.SUPPORTED,
            ("TRANSLATIONS",),
            upstream_selectors=("frappe-translation-empty-string",),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.INFO),
    detector=_detect_empty_translation,
    format_message=lambda evs: "Translation call has an empty string key.",
)

FR_TR_002 = RuleSpec(
    id="FR-TR-002",
    title="Placeholder-only translation key",
    subject_kind=SubjectKind.TRANSLATION,
    branches=(
        RuleBranch(
            "translations-placeholder",
            SourceDomain.SUPPORTED,
            ("TRANSLATIONS",),
            upstream_selectors=("frappe-translation-variable-only",),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=False, severity=DiagnosticSeverity.INFO),
    detector=_detect_placeholder_only,
    format_message=lambda evs: "Translation key contains only placeholders/punctuation and no translatable text.",
)

FR_TR_003 = RuleSpec(
    id="FR-TR-003",
    title="Leading or trailing whitespace inside translation key",
    subject_kind=SubjectKind.TRANSLATION,
    branches=(
        RuleBranch(
            "translations-whitespace",
            SourceDomain.SUPPORTED,
            ("TRANSLATIONS",),
            upstream_selectors=("frappe-translation-trailing-spaces",),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.INFO),
    detector=_detect_boundary_whitespace,
    format_message=lambda evs: "Avoid leading or trailing whitespace inside translation strings.",
)

FR_TR_004 = RuleSpec(
    id="FR-TR-004",
    title="Python formatting evaluated before _()",
    subject_kind=SubjectKind.TRANSLATION,
    branches=(
        RuleBranch(
            "python-preformatted-translate",
            SourceDomain.PYTHON,
            ("TRANSLATIONS",),
            upstream_selectors=("frappe-translation-python-formatting",),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_python_preformatted_translation,
    format_message=lambda evs: "Format the string AFTER `_()`: use `_('Hello {0}').format(name)` instead of `_(f'Hello {name}')`.",
)

FR_TR_005 = RuleSpec(
    id="FR-TR-005",
    title="JS template/concat formatting evaluated before __()",
    subject_kind=SubjectKind.TRANSLATION,
    branches=(
        RuleBranch(
            "js-preformatted-translate",
            SourceDomain.JAVASCRIPT,
            ("JAVASCRIPT",),
            upstream_selectors=("frappe-translation-js-formatting",),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_js_preformatted_translation,
    format_message=lambda evs: "Use `__('Hello {0}', [name])` instead of template interpolation or concatenation inside `__()`.",
)

FR_TR_006 = RuleSpec(
    id="FR-TR-006",
    title="Split translation string concatenation review",
    subject_kind=SubjectKind.TRANSLATION,
    branches=(
        RuleBranch(
            "translations-concat",
            SourceDomain.SUPPORTED,
            ("TRANSLATIONS",),
            upstream_selectors=(
                "frappe-translation-python-splitting",
                "frappe-translation-js-splitting",
            ),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.INFO),
    detector=_detect_split_translation_concat,
    format_message=lambda evs: "Avoid concatenating string fragments inside `_()`; use a single complete translatable string.",
)

FR_TR_007 = RuleSpec(
    id="FR-TR-007",
    title="Untranslated raw field label interpolated in translated message",
    subject_kind=SubjectKind.TRANSLATION,
    branches=(
        RuleBranch(
            "python-untranslated-label",
            SourceDomain.PYTHON,
            ("PYTHON",),
            upstream_selectors=("frappe-untranslated-label-in-translated-message",),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_untranslated_field_label_in_format,
    format_message=lambda evs: "Wrap field labels in `_()` before interpolating them into a translated message.",
)

RULES: tuple[RuleSpec, ...] = (
    FR_TR_001,
    FR_TR_002,
    FR_TR_003,
    FR_TR_004,
    FR_TR_005,
    FR_TR_006,
    FR_TR_007,
)

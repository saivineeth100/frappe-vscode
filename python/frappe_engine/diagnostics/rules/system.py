"""System diagnostic rules: FR-SYS-001 (syntax) and FR-SYS-002 (core file advisory) (C09)."""

from __future__ import annotations

from enum import StrEnum

from ..context import ValidationContext
from ..facts import Capability
from ..models import (
    BranchApplicability,
    BranchRef,
    BranchState,
    DiagnosticSeverity,
    Evidence,
    EvidenceSchema,
    FactStatus,
    FieldKind,
    FieldSpec,
    IssueReason,
    ProofOrigin,
    RuleBranch,
    RuleDefaultPolicy,
    RuleSpec,
    SourceAdvisoryEvidence,
    SourceDomain,
    SourceRole,
    SubjectKind,
    SyntaxEvidence,
    ValidationIssue,
)
from ..runner import BranchOutcome
from ...spans import SourceMap, SourceMapError, SourceSpan


class SysBranchKey(StrEnum):
    """Canonical branch keys for ``FR-SYS-001`` and ``FR-SYS-002``."""

    PYTHON = "python"
    JAVASCRIPT = "javascript"
    JSON = "json"
    EMBEDDED_EXPRESSION = "embedded-expression"
    PATCHES = "patches"
    PROTECTED_CORE = "protected-core"


_SYNTAX_EVIDENCE_SCHEMA = EvidenceSchema(
    required=(
        FieldSpec("error_kind", FieldKind.TEXT),
        FieldSpec("parser", FieldKind.TEXT),
    ),
    optional=(
        FieldSpec("error_region", FieldKind.SPAN),
        FieldSpec("expected_token", FieldKind.TEXT),
    ),
)

_ADVISORY_EVIDENCE_SCHEMA = EvidenceSchema(
    required=(
        FieldSpec("app", FieldKind.TEXT),
        FieldSpec("reason", FieldKind.TEXT),
        FieldSpec("source_role", FieldKind.TEXT),
    ),
    optional=(FieldSpec("module", FieldKind.TEXT),),
)


def _line_col_span(smap: SourceMap, line_1: int, col: int, end_line_1: int, end_col: int) -> SourceSpan:
    """Convert 1-based line/col coordinates to a verified SourceSpan (clamping out-of-range parser coordinates to SourceSpan(0, 0) on error)."""
    try:
        start_cp = smap.from_python_pos(max(1, line_1), max(0, col))
        end_cp = smap.from_python_pos(max(1, end_line_1), max(0, end_col))
        if end_cp < start_cp:
            end_cp = start_cp
        return smap.span(start_cp, end_cp)
    except SourceMapError:
        return SourceSpan(0, 0)


def _detect_syntax(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """Detect confirmed source syntax errors via shared Plan 02 fact providers."""
    bref = BranchRef("FR-SYS-001", branch.key)
    evidence: list[Evidence] = []

    if branch.key == SysBranchKey.PYTHON:
        py_res = ctx.fact(Capability.PYTHON)
        if py_res.status is FactStatus.NOT_APPLICABLE:
            return BranchOutcome(state=BranchState.NOT_APPLICABLE)
        if py_res.status is FactStatus.UNAVAILABLE or py_res.value is None:
            return BranchOutcome(
                state=BranchState.UNAVAILABLE,
                issues=(ValidationIssue(IssueReason.CAPABILITY_UNAVAILABLE, "Python parser unavailable", bref, "PYTHON"),),
            )
        smap = py_res.value.source_map
        errors = py_res.value.analysis.syntax_errors
        for idx, err in enumerate(errors):
            span = _line_col_span(smap, err.line, err.col, err.end_line, err.end_col)
            ev_fields = SyntaxEvidence(
                parser="parso",
                error_kind=err.message or "syntax_error",
                error_region=span,
            ).to_fields()
            evidence.append(
                Evidence(
                    branch=bref,
                    kind=SubjectKind.SYNTAX_REGION,
                    subject_span=span,
                    primary_span=span,
                    suppression_span=span,
                    discriminator=f"py:{idx}:{span.start}:{span.end}",
                    proof_origin=ProofOrigin.CONFIRMED_SYNTAX,
                    fields=ev_fields,
                )
            )
        return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=1)

    if branch.key == SysBranchKey.JAVASCRIPT:
        js_res = ctx.fact(Capability.JAVASCRIPT)
        if js_res.status is FactStatus.NOT_APPLICABLE:
            return BranchOutcome(state=BranchState.NOT_APPLICABLE)
        if js_res.status is FactStatus.UNAVAILABLE or js_res.value is None:
            return BranchOutcome(
                state=BranchState.UNAVAILABLE,
                issues=(ValidationIssue(IssueReason.CAPABILITY_UNAVAILABLE, "JavaScript parser unavailable", bref, "JAVASCRIPT"),),
            )
        smap = js_res.value.source_map
        errors = js_res.value.scan.analysis.syntax_errors
        for idx, err in enumerate(errors):
            span = _line_col_span(smap, err.line, err.col, err.end_line, err.end_col)
            ev_fields = SyntaxEvidence(
                parser="tree-sitter-javascript",
                error_kind=err.message or "syntax_error",
                error_region=span,
            ).to_fields()
            evidence.append(
                Evidence(
                    branch=bref,
                    kind=SubjectKind.SYNTAX_REGION,
                    subject_span=span,
                    primary_span=span,
                    suppression_span=span,
                    discriminator=f"js:{idx}:{span.start}:{span.end}",
                    proof_origin=ProofOrigin.CONFIRMED_SYNTAX,
                    fields=ev_fields,
                )
            )
        return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=1)

    if branch.key == SysBranchKey.JSON:
        json_res = ctx.fact(Capability.JSON)
        if json_res.status is FactStatus.NOT_APPLICABLE:
            return BranchOutcome(state=BranchState.NOT_APPLICABLE)
        if json_res.status is FactStatus.UNAVAILABLE or json_res.value is None:
            return BranchOutcome(
                state=BranchState.UNAVAILABLE,
                issues=(ValidationIssue(IssueReason.CAPABILITY_UNAVAILABLE, "JSON parser unavailable", bref, "JSON"),),
            )
        for idx, err in enumerate(json_res.value.errors):
            span = err.span
            ev_fields = SyntaxEvidence(
                parser="strict-json",
                error_kind=err.message or err.kind,
                error_region=span,
            ).to_fields()
            evidence.append(
                Evidence(
                    branch=bref,
                    kind=SubjectKind.SYNTAX_REGION,
                    subject_span=span,
                    primary_span=span,
                    suppression_span=span,
                    discriminator=f"json:{idx}:{span.start}:{span.end}",
                    proof_origin=ProofOrigin.CONFIRMED_SYNTAX,
                    fields=ev_fields,
                )
            )
        return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=1)

    if branch.key == SysBranchKey.EMBEDDED_EXPRESSION:
        emb_res = ctx.fact(Capability.EMBEDDED_JS)
        if emb_res.status is FactStatus.NOT_APPLICABLE:
            return BranchOutcome(state=BranchState.NOT_APPLICABLE)
        if emb_res.status is FactStatus.UNAVAILABLE or emb_res.value is None:
            # Invalid host JSON is already reported by the JSON branch; don't double-penalize.
            json_res = ctx.fact(Capability.JSON)
            if json_res.value is not None and json_res.value.errors:
                return BranchOutcome(state=BranchState.NOT_APPLICABLE)
            return BranchOutcome(
                state=BranchState.UNAVAILABLE,
                issues=(ValidationIssue(IssueReason.CAPABILITY_UNAVAILABLE, "Embedded JS parser unavailable", bref, "EMBEDDED_JS"),),
            )
        units = emb_res.value.units
        scans = emb_res.value.scans
        if not units:
            return BranchOutcome(state=BranchState.NOT_APPLICABLE)
        for u_idx, (unit, scan) in enumerate(zip(units, scans)):
            if not scan.analysis.syntax_errors:
                continue
            # Map back to the authored host JSON string span.
            span = unit.host_string.span
            for e_idx, err in enumerate(scan.analysis.syntax_errors):
                ev_fields = SyntaxEvidence(
                    parser="tree-sitter-javascript-embedded",
                    error_kind=err.message or "embedded_syntax_error",
                    error_region=span,
                ).to_fields()
                evidence.append(
                    Evidence(
                        branch=bref,
                        kind=SubjectKind.SYNTAX_REGION,
                        subject_span=span,
                        primary_span=span,
                        suppression_span=span,
                        discriminator=f"emb:{u_idx}:{e_idx}:{span.start}:{span.end}",
                        proof_origin=ProofOrigin.CONFIRMED_SYNTAX,
                        fields=ev_fields,
                    )
                )
        return BranchOutcome(
            evidence=tuple(evidence),
            state=BranchState.EVALUATED,
            evaluated_candidates=len(units),
        )

    if branch.key == SysBranchKey.PATCHES:
        p_res = ctx.fact(Capability.PATCHES)
        if p_res.status is FactStatus.NOT_APPLICABLE:
            return BranchOutcome(state=BranchState.NOT_APPLICABLE)
        if p_res.status is FactStatus.UNAVAILABLE or p_res.value is None:
            return BranchOutcome(
                state=BranchState.UNAVAILABLE,
                issues=(ValidationIssue(IssueReason.CAPABILITY_UNAVAILABLE, "patches.txt parser unavailable", bref, "PATCHES"),),
            )
        for idx, issue in enumerate(p_res.value.issues):
            span = issue.span
            ev_fields = SyntaxEvidence(
                parser="patches-grammar",
                error_kind=issue.message or issue.reason,
                error_region=span,
            ).to_fields()
            evidence.append(
                Evidence(
                    branch=bref,
                    kind=SubjectKind.SYNTAX_REGION,
                    subject_span=span,
                    primary_span=span,
                    suppression_span=span,
                    discriminator=f"patches:{idx}:{span.start}:{span.end}",
                    proof_origin=ProofOrigin.CONFIRMED_SYNTAX,
                    fields=ev_fields,
                )
            )
        return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=1)

    return BranchOutcome(state=BranchState.NOT_APPLICABLE)


def _format_syntax_message(evidence: tuple[Evidence, ...]) -> str:
    fields = {f.name: f.value for f in evidence[0].fields}
    err_kind = fields.get("error_kind", "Invalid source syntax")
    parser = fields.get("parser", "parser")
    return f"Invalid source syntax ({parser}): {err_kind}"


def _detect_core_advisory(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """Emit opt-in informational advisory when viewing/editing a core framework file."""
    bref = BranchRef("FR-SYS-002", branch.key)
    is_core_with_custom = ctx.is_core_app_with_custom_apps()
    if is_core_with_custom is None:
        return BranchOutcome(
            state=BranchState.PARTIAL,
            indeterminate_candidates=1,
            issues=(
                ValidationIssue(
                    IssueReason.INCOMPLETE_ANALYSIS,
                    "Bench app catalogue is incomplete; cannot determine whether custom apps exist",
                    bref,
                ),
            ),
        )
    if not is_core_with_custom:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)

    app_name = ctx.request.app_name or "frappe"
    span = SourceSpan(0, 0)
    ev = Evidence(
        branch=bref,
        kind=SubjectKind.SOURCE,
        subject_span=span,
        primary_span=span,
        suppression_span=span,
        discriminator=f"core:{app_name}",
        proof_origin=ProofOrigin.EXACT,
        fields=SourceAdvisoryEvidence(
            source_role=SourceRole.CORE_EDIT.value,
            reason="framework_core_with_custom_app",
            app=app_name,
        ).to_fields(),
    )
    return BranchOutcome(evidence=(ev,), state=BranchState.EVALUATED, evaluated_candidates=1)


def _format_core_advisory_message(evidence: tuple[Evidence, ...]) -> str:
    fields = {f.name: f.value for f in evidence[0].fields}
    app = fields.get("app", "frappe")
    return (
        f"Framework core file advisory: this file belongs to core app '{app}'. "
        "Prefer customizing via hooks, Custom Fields, Property Setters, or a custom app."
    )


FR_SYS_001 = RuleSpec(
    id="FR-SYS-001",
    title="Invalid source syntax",
    subject_kind=SubjectKind.SYNTAX_REGION,
    branches=(
        RuleBranch(
            key=SysBranchKey.PYTHON.value,
            domain=SourceDomain.PYTHON,
            capabilities=("PYTHON",),
            evidence_schema=_SYNTAX_EVIDENCE_SCHEMA,
        ),
        RuleBranch(
            key=SysBranchKey.JAVASCRIPT.value,
            domain=SourceDomain.JAVASCRIPT,
            capabilities=("JAVASCRIPT",),
            evidence_schema=_SYNTAX_EVIDENCE_SCHEMA,
        ),
        RuleBranch(
            key=SysBranchKey.JSON.value,
            domain=SourceDomain.JSON,
            capabilities=("JSON",),
            evidence_schema=_SYNTAX_EVIDENCE_SCHEMA,
        ),
        RuleBranch(
            key=SysBranchKey.EMBEDDED_EXPRESSION.value,
            domain=SourceDomain.EMBEDDED_JS,
            capabilities=("JSON", "EMBEDDED_JS"),
            applicability=BranchApplicability(role=SourceRole.ELIGIBLE_EMBEDDED_UNIT),
            evidence_schema=_SYNTAX_EVIDENCE_SCHEMA,
        ),
        RuleBranch(
            key=SysBranchKey.PATCHES.value,
            domain=SourceDomain.PATCHES,
            capabilities=("PATCHES",),
            evidence_schema=_SYNTAX_EVIDENCE_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.ERROR),
    detector=_detect_syntax,
    format_message=_format_syntax_message,
    mandatory=True,
)

FR_SYS_002 = RuleSpec(
    id="FR-SYS-002",
    title="Framework core file advisory",
    subject_kind=SubjectKind.SOURCE,
    branches=(
        RuleBranch(
            key=SysBranchKey.PROTECTED_CORE.value,
            domain=SourceDomain.SUPPORTED,
            capabilities=(),
            evidence_schema=_ADVISORY_EVIDENCE_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=False, severity=DiagnosticSeverity.INFO),
    detector=_detect_core_advisory,
    format_message=_format_core_advisory_message,
    mandatory=False,
)

RULES: tuple[RuleSpec, ...] = (FR_SYS_001, FR_SYS_002)

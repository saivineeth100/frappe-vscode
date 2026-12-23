"""Fixtures diagnostic rules: FR-FX-001 (broad unfiltered fixture export) (WP-R07, C09)."""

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
from ..runner import BranchOutcome
from ._helpers import (
    GENERIC_REASON_SCHEMA,
    line_span,
    make_evidence,
    sorted_fields,
)


def _detect_broad_fixtures(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    hk_res = ctx.fact(Capability.HOOKS)
    if hk_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if hk_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    smap_res = ctx.fact(Capability.SOURCE_MAP)
    if smap_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = smap_res.value

    fixtures_val = hk_res.value.values.get("fixtures")
    if not isinstance(fixtures_val, (list, tuple)):
        return BranchOutcome(state=BranchState.EVALUATED, evaluated_candidates=0)

    # Locate the fixtures assignment line in hooks.py text if available.
    line_1 = 1
    for i, ln in enumerate(ctx.source.text.splitlines(), start=1):
        if ln.lstrip().startswith("fixtures") and "=" in ln:
            line_1 = i
            break

    evidence = []
    for idx, entry in enumerate(fixtures_val):
        broad_dt: str | None = None
        if isinstance(entry, str) and entry.strip():
            broad_dt = entry.strip()
        elif isinstance(entry, dict):
            dt = entry.get("dt") or entry.get("doctype")
            filters = entry.get("filters")
            if isinstance(dt, str) and dt.strip() and not filters:
                broad_dt = dt.strip()
        if broad_dt is not None:
            span = line_span(smap, line_1)
            evidence.append(
                make_evidence(
                    "FR-FX-001",
                    branch.key,
                    SubjectKind.HOOK_TARGET,
                    span,
                    f"fixture:{idx}:{broad_dt}",
                    sorted_fields(
                        reason="unfiltered_fixture_export",
                        doctype=broad_dt,
                        hook="fixtures",
                    ),
                )
            )
    return BranchOutcome(
        evidence=tuple(evidence),
        state=BranchState.EVALUATED,
        evaluated_candidates=len(fixtures_val),
    )


FR_FX_001 = RuleSpec(
    id="FR-FX-001",
    title="Broad unfiltered fixture export in hooks.py",
    subject_kind=SubjectKind.HOOK_TARGET,
    branches=(
        RuleBranch(
            key="hooks-fixtures",
            domain=SourceDomain.HOOKS,
            capabilities=("HOOKS",),
            applicability=BranchApplicability(path=PathProfile.HOOKS_FILE),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_broad_fixtures,
    format_message=lambda evs: (
        f"Fixture for DocType '{dict((f.name, f.value) for f in evs[0].fields).get('doctype')}' "
        "has no 'filters' clause and will export all records."
    ),
)

RULES: tuple[RuleSpec, ...] = (FR_FX_001,)

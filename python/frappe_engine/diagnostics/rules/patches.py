"""Patches diagnostic rules: FR-PT-001 through FR-PT-004 (WP-R06, F037, C09)."""

from __future__ import annotations

import pathlib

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
    GENERIC_REASON_SCHEMA,
    line_span,
    make_evidence,
    sorted_fields,
)


def _detect_invalid_registered_patch(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-PT-001: Missing patch module or missing top-level execute() function."""
    p_res = ctx.fact(Capability.PATCHES)
    if p_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if p_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    lookup = ctx.lookup
    if lookup is None or not hasattr(lookup, "get_symbol"):
        return BranchOutcome(state=BranchState.PARTIAL, indeterminate_candidates=len(p_res.value.entries))

    evidence = []
    evaluated = 0
    for entry in p_res.value.entries:
        if entry.is_inline or not entry.module_identity:
            continue
        evaluated += 1
        exec_res = lookup.get_symbol(f"{entry.module_identity}.execute")
        if exec_res.coverage.value == "absent":
            evidence.append(
                make_evidence(
                    "FR-PT-001",
                    branch.key,
                    SubjectKind.PATCH_ENTRY,
                    entry.span,
                    f"pt001:{entry.ordinal}:{entry.module_identity}",
                    sorted_fields(
                        entry=entry.execution_key,
                        module=entry.module_identity,
                        reason="missing_patch_module_or_execute",
                    ),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=evaluated)


def _detect_duplicate_patch(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-PT-002: Duplicate patch execution_key in patches.txt."""
    p_res = ctx.fact(Capability.PATCHES)
    if p_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if p_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    seen: set[str] = set()
    evidence = []
    for entry in p_res.value.entries:
        key = entry.execution_key
        if key in seen:
            evidence.append(
                make_evidence(
                    "FR-PT-002",
                    branch.key,
                    SubjectKind.PATCH_ENTRY,
                    entry.span,
                    f"pt002:{entry.ordinal}:{key}",
                    sorted_fields(
                        entry=key,
                        section=entry.phase.value,
                        reason="duplicate_patch_registration",
                    ),
                )
            )
        else:
            seen.add(key)
    return BranchOutcome(
        evidence=tuple(evidence),
        state=BranchState.EVALUATED,
        evaluated_candidates=len(p_res.value.entries),
    )


def _detect_unregistered_patch_module(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-PT-003 (opt-in): Python file under patches/ with execute() not listed in patches.txt."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    rel_path = (ctx.request.rel_path or ctx.source.canonical_path or "").replace("\\", "/")
    parts = [p for p in rel_path.split("/") if p]
    if "patches" not in parts or not rel_path.endswith(".py"):
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    basename = pathlib.PurePosixPath(rel_path).name
    if basename.startswith("__") or basename.startswith("test_"):
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)

    has_execute = any(fn.name == "execute" for fn in py_res.value.analysis.functions)
    if not has_execute:
        return BranchOutcome(state=BranchState.EVALUATED, evaluated_candidates=0)

    lookup = ctx.lookup
    app_name = ctx.request.app_name
    if lookup is None or not app_name or not hasattr(lookup, "get_patches"):
        return BranchOutcome(state=BranchState.PARTIAL, indeterminate_candidates=1)

    patches_res = lookup.get_patches(app_name)
    if patches_res.coverage.value == "unknown":
        return BranchOutcome(state=BranchState.PARTIAL, indeterminate_candidates=1)

    stem_parts = rel_path[:-3].split("/")
    # Match module suffix against registered module_identity
    registered = {p.module_identity for p in (patches_res.value or ()) if p.module_identity}
    module_dotted = ".".join(stem_parts)
    is_registered = any(
        mod == module_dotted or module_dotted.endswith(f".{mod}") or mod.endswith(f".{module_dotted}")
        for mod in registered
    )
    if is_registered:
        return BranchOutcome(state=BranchState.EVALUATED, evaluated_candidates=1)

    smap = py_res.value.source_map
    span = line_span(smap, 1)
    ev = make_evidence(
        "FR-PT-003",
        branch.key,
        SubjectKind.SOURCE,
        span,
        f"pt003:{module_dotted}",
        sorted_fields(
            module=module_dotted,
            reason="unregistered_patch_module",
        ),
    )
    return BranchOutcome(evidence=(ev,), state=BranchState.EVALUATED, evaluated_candidates=1)


def _detect_invalid_patch_syntax(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-PT-004: Invalid patch entry or section header syntax in patches.txt."""
    p_res = ctx.fact(Capability.PATCHES)
    if p_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if p_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    evidence = []
    for idx, issue in enumerate(p_res.value.issues):
        evidence.append(
            make_evidence(
                "FR-PT-004",
                branch.key,
                SubjectKind.PATCH_ENTRY,
                issue.span,
                f"pt004:{idx}:{issue.line}:{issue.reason}",
                sorted_fields(
                    entry=issue.message,
                    reason=issue.reason,
                ),
            )
        )
    return BranchOutcome(
        evidence=tuple(evidence),
        state=BranchState.EVALUATED,
        evaluated_candidates=len(p_res.value.entries) + len(p_res.value.issues),
    )


FR_PT_001 = RuleSpec(
    id="FR-PT-001",
    title="Invalid registered patch",
    subject_kind=SubjectKind.PATCH_ENTRY,
    branches=(
        RuleBranch(
            key="patches-target",
            domain=SourceDomain.PATCHES,
            capabilities=("PATCHES",),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.ERROR),
    detector=_detect_invalid_registered_patch,
    format_message=lambda evs: (
        f"Patch '{dict((f.name, f.value) for f in evs[0].fields).get('module')}' "
        "cannot be resolved or is missing a top-level `execute()` function."
    ),
)

FR_PT_002 = RuleSpec(
    id="FR-PT-002",
    title="Duplicate patch registration in patches.txt",
    subject_kind=SubjectKind.PATCH_ENTRY,
    branches=(
        RuleBranch(
            key="patches-duplicate",
            domain=SourceDomain.PATCHES,
            capabilities=("PATCHES",),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_duplicate_patch,
    format_message=lambda evs: (
        f"Duplicate patch entry '{dict((f.name, f.value) for f in evs[0].fields).get('entry')}' in patches.txt."
    ),
)

FR_PT_003 = RuleSpec(
    id="FR-PT-003",
    title="Possible unregistered patch module",
    subject_kind=SubjectKind.SOURCE,
    branches=(
        RuleBranch(
            key="python-patch-module",
            domain=SourceDomain.PYTHON,
            capabilities=("PYTHON",),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=False, severity=DiagnosticSeverity.INFO),
    detector=_detect_unregistered_patch_module,
    format_message=lambda evs: (
        f"Patch module '{dict((f.name, f.value) for f in evs[0].fields).get('module')}' "
        "defines `execute()` but is not listed in patches.txt."
    ),
)

FR_PT_004 = RuleSpec(
    id="FR-PT-004",
    title="Invalid patch entry or section header syntax",
    subject_kind=SubjectKind.PATCH_ENTRY,
    branches=(
        RuleBranch(
            key="patches-syntax",
            domain=SourceDomain.PATCHES,
            capabilities=("PATCHES",),
            evidence_schema=GENERIC_REASON_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.ERROR),
    detector=_detect_invalid_patch_syntax,
    format_message=lambda evs: (
        f"Invalid patches.txt entry: {dict((f.name, f.value) for f in evs[0].fields).get('entry')}"
    ),
)

RULES: tuple[RuleSpec, ...] = (FR_PT_001, FR_PT_002, FR_PT_003, FR_PT_004)

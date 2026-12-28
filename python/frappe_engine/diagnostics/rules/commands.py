"""Custom bench CLI commands diagnostic rules: FR-CMD-001 (C09)."""

from __future__ import annotations

from ...click_commands import (
    collect_click_command_specs,
    is_commands_entry_path,
    is_commands_module_path,
)
from ..context import ValidationContext
from ..facts import Capability
from ..models import (
    BranchOutcome,
    BranchState,
    DiagnosticSeverity,
    EvidenceSchema,
    FactStatus,
    FieldKind,
    FieldSpec,
    RuleBranch,
    RuleDefaultPolicy,
    RuleSpec,
    SourceDomain,
    SubjectKind,
)
from ._helpers import line_span, make_evidence, sorted_fields

UNEXPORTED_COMMAND_SCHEMA = EvidenceSchema(
    required=(
        FieldSpec("command", FieldKind.TEXT),
        FieldSpec("reason", FieldKind.TEXT),
        FieldSpec("target", FieldKind.TEXT),
    ),
)


def _detect_unexported_bench_command(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-CMD-001: Top-level Click command/group not listed in `commands = [...]`."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    rel_path = ctx.request.rel_path or ctx.source.canonical_path or ""
    if not is_commands_module_path(rel_path):
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)

    specs = collect_click_command_specs(rel_path, ctx.source.text)
    if not specs:
        return BranchOutcome(state=BranchState.EVALUATED, evaluated_candidates=0)

    is_entry = is_commands_entry_path(rel_path)
    has_commands_list = any(s.has_commands_list for s in specs)
    # Skip helper submodules under commands/ that do not declare a `commands = [...]` list,
    # since they may be imported and re-exported from commands/__init__.py.
    if not is_entry and not has_commands_list:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)

    smap = py_res.value.source_map
    evidence = []
    evaluated = 0
    for spec in specs:
        if spec.is_subcommand:
            continue
        evaluated += 1
        if spec.is_exported:
            continue
        span = line_span(smap, spec.lineno)
        evidence.append(
            make_evidence(
                "FR-CMD-001",
                branch.key,
                SubjectKind.SOURCE,
                span,
                f"cmd001:{spec.func_name}:{spec.name}",
                sorted_fields(
                    command=spec.name,
                    reason="unexported_bench_command",
                    target=spec.func_name,
                ),
            )
        )
    return BranchOutcome(
        evidence=tuple(evidence),
        state=BranchState.EVALUATED,
        evaluated_candidates=evaluated,
    )


def _format_cmd_001(evs: tuple) -> str:
    fields = {f.name: f.value for f in evs[0].fields}
    target = fields.get("target", "")
    command = fields.get("command", target)
    return (
        f"Bench command '{command}' (`{target}`) is not exported in `commands = [...]`. "
        "Per Frappe bench docs, add it to `commands` so `bench` can discover it."
    )


FR_CMD_001 = RuleSpec(
    id="FR-CMD-001",
    title="Unexported custom bench command",
    subject_kind=SubjectKind.SOURCE,
    branches=(
        RuleBranch(
            key="python-commands-export",
            domain=SourceDomain.PYTHON,
            capabilities=("PYTHON",),
            evidence_schema=UNEXPORTED_COMMAND_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_unexported_bench_command,
    format_message=_format_cmd_001,
)

RULES: tuple[RuleSpec, ...] = (FR_CMD_001,)

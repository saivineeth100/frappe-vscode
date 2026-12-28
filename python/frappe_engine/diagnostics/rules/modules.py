"""App module registration diagnostic rules: FR-MOD-001 (C09)."""

from __future__ import annotations

from enum import StrEnum

from ..context import ValidationContext
from ..facts import Capability
from ..facts.json import JsonObject, JsonString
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

UNKNOWN_MODULE_SCHEMA = EvidenceSchema(
    required=(
        FieldSpec("app", FieldKind.TEXT),
        FieldSpec("doctype", FieldKind.TEXT),
        FieldSpec("module", FieldKind.TEXT),
        FieldSpec("reason", FieldKind.TEXT),
    ),
)

class ModuleTargetMetaType(StrEnum):
    """Frappe JSON metadata types carrying a canonical ``module`` field."""

    DOCTYPE = "DocType"
    REPORT = "Report"


_TARGET_META_TYPES = frozenset(ModuleTargetMetaType)


def _extract_json_module_field(root: JsonObject) -> tuple[str | None, str | None, int]:
    """Return ``(doc_type_kind, module_name, line_1based)`` for DocType/Report JSON objects."""
    dt_kind_node = root.get("doctype")
    mod_node = root.get("module")
    if not isinstance(dt_kind_node, JsonString) or not isinstance(mod_node, JsonString):
        return None, None, 1
    dt_kind = dt_kind_node.value.strip()
    if dt_kind not in _TARGET_META_TYPES:
        return None, None, 1
    mod_name = mod_node.value.strip()
    line_no = getattr(mod_node.span, "start_line", 1) or 1
    return dt_kind, (mod_name or None), int(line_no)


def _detect_unknown_module(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-MOD-001: DocType/Report JSON ``module`` is not listed in the app's ``modules.txt``."""
    json_res = ctx.fact(Capability.JSON)
    if json_res.status is FactStatus.NOT_APPLICABLE:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)
    if json_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    root = getattr(json_res.value, "root", None)
    if not isinstance(root, JsonObject):
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)

    dt_kind, mod_name, line_no = _extract_json_module_field(root)
    if dt_kind is None or mod_name is None:
        return BranchOutcome(state=BranchState.NOT_APPLICABLE)

    app_name = ctx.request.app_name
    lookup = ctx.lookup
    if not app_name or lookup is None or not hasattr(lookup, "get_app_modules"):
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    mods_res = lookup.get_app_modules(app_name, source_kind="modules_txt")
    if mods_res.coverage.value != "present" or not mods_res.value:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    canonical_names = {m.module_name.strip().lower() for m in mods_res.value}
    if mod_name.lower() in canonical_names:
        return BranchOutcome(state=BranchState.EVALUATED, evaluated_candidates=1)

    smap = ctx.fact(Capability.SOURCE_MAP).value
    span = line_span(smap, line_no)
    return BranchOutcome(
        evidence=(
            make_evidence(
                "FR-MOD-001",
                branch.key,
                SubjectKind.SOURCE,
                span,
                f"mod001:{app_name}:{dt_kind}:{mod_name}",
                sorted_fields(
                    app=app_name,
                    doctype=dt_kind,
                    module=mod_name,
                    reason="module_not_in_modules_txt",
                ),
            ),
        ),
        state=BranchState.EVALUATED,
        evaluated_candidates=1,
    )


def _format_mod_001(evs: tuple) -> str:
    fields = {f.name: f.value for f in evs[0].fields}
    module = fields.get("module", "")
    app = fields.get("app", "")
    doctype = fields.get("doctype", "JSON")
    return (
        f"{doctype} module '{module}' is not listed in `{app}/modules.txt`. "
        "Add it to `modules.txt` or fix the typo so Frappe can discover this definition."
    )


FR_MOD_001 = RuleSpec(
    id="FR-MOD-001",
    title="Module not listed in modules.txt",
    subject_kind=SubjectKind.SOURCE,
    branches=(
        RuleBranch(
            key="json-module-registration",
            domain=SourceDomain.JSON,
            capabilities=("JSON", "SOURCE_MAP"),
            evidence_schema=UNKNOWN_MODULE_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_unknown_module,
    format_message=_format_mod_001,
)

RULES: tuple[RuleSpec, ...] = (FR_MOD_001,)

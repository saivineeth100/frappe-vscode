"""API & callable target diagnostic rules: FR-API-001 through FR-API-007 (WP-R03, C09)."""

from __future__ import annotations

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
    line_col_span,
    make_evidence,
    sorted_fields,
)


def _detect_unavailable_api(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-API-001: API unavailable in target Frappe version (registry tombstones)."""
    reg = ctx.registry
    evidence = []
    candidates = 0

    if branch.domain is SourceDomain.PYTHON:
        py_res = ctx.fact(Capability.PYTHON)
        if py_res.value is None:
            return BranchOutcome(state=BranchState.UNAVAILABLE)
        smap = py_res.value.source_map
        removed = getattr(reg, "removed_py_methods", {})
        for idx, call in enumerate(py_res.value.analysis.frappe_calls):
            if call.callee in removed:
                candidates += 1
                info = removed[call.callee]
                span = line_col_span(smap, call.line, call.col, call.end_line, call.end_col)
                evidence.append(
                    make_evidence(
                        "FR-API-001",
                        branch.key,
                        SubjectKind.API_USE,
                        span,
                        f"api001:py:{idx}:{call.callee}:{span.start}",
                        sorted_fields(
                            callee=call.callee,
                            version=f"v{reg.resolved_major}",
                            replacement=getattr(info, "replacement", None),
                            reason="api_unavailable_in_version",
                        ),
                    )
                )
    elif branch.domain is SourceDomain.JAVASCRIPT:
        js_res = ctx.fact(Capability.JAVASCRIPT)
        if js_res.value is None:
            return BranchOutcome(state=BranchState.UNAVAILABLE)
        smap = js_res.value.source_map
        removed_js = getattr(reg, "removed_js_methods", {})
        for idx, call in enumerate(js_res.value.scan.analysis.calls):
            if call.callee in removed_js:
                candidates += 1
                info = removed_js[call.callee]
                span = line_col_span(smap, call.line, call.col, call.end_line, call.end_col)
                evidence.append(
                    make_evidence(
                        "FR-API-001",
                        branch.key,
                        SubjectKind.API_USE,
                        span,
                        f"api001:js:{idx}:{call.callee}:{span.start}",
                        sorted_fields(
                            callee=call.callee,
                            version=f"v{reg.resolved_major}",
                            replacement=getattr(info, "replacement", None),
                            reason="api_unavailable_in_version",
                        ),
                    )
                )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


def _detect_deprecated_api(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-API-002: Deprecated Python/JS API (registry-driven)."""
    reg = ctx.registry
    evidence = []
    candidates = 0
    if branch.domain is SourceDomain.PYTHON:
        py_res = ctx.fact(Capability.PYTHON)
        if py_res.value is None:
            return BranchOutcome(state=BranchState.UNAVAILABLE)
        smap = py_res.value.source_map
        for idx, call in enumerate(py_res.value.analysis.frappe_calls):
            spec = reg.py_methods.get(call.callee)
            dep = getattr(spec, "deprecation", None) if spec is not None else None
            if dep is not None:
                candidates += 1
                span = line_col_span(smap, call.line, call.col, call.end_line, call.end_col)
                evidence.append(
                    make_evidence(
                        "FR-API-002",
                        branch.key,
                        SubjectKind.API_USE,
                        span,
                        f"api002:py:{idx}:{call.callee}:{span.start}",
                        sorted_fields(
                            callee=call.callee,
                            replacement=getattr(dep, "replacement", None),
                            version=f"v{reg.resolved_major}",
                            reason="deprecated_api",
                        ),
                    )
                )
    elif branch.domain is SourceDomain.JAVASCRIPT:
        js_res = ctx.fact(Capability.JAVASCRIPT)
        if js_res.value is None:
            return BranchOutcome(state=BranchState.UNAVAILABLE)
        smap = js_res.value.source_map
        for idx, call in enumerate(js_res.value.scan.analysis.calls):
            spec = reg.js_methods.get(call.callee)
            dep = getattr(spec, "deprecation", None) if spec is not None else None
            if dep is not None:
                candidates += 1
                span = line_col_span(smap, call.line, call.col, call.end_line, call.end_col)
                evidence.append(
                    make_evidence(
                        "FR-API-002",
                        branch.key,
                        SubjectKind.API_USE,
                        span,
                        f"api002:js:{idx}:{call.callee}:{span.start}",
                        sorted_fields(
                            callee=call.callee,
                            replacement=getattr(dep, "replacement", None),
                            version=f"v{reg.resolved_major}",
                            reason="deprecated_api",
                        ),
                    )
                )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


def _detect_deprecated_kwarg(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-API-003: Deprecated keyword argument (registry-driven)."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    reg = ctx.registry
    smap = py_res.value.source_map
    evidence = []
    candidates = 0
    for idx, call in enumerate(py_res.value.analysis.frappe_calls):
        spec = reg.py_methods.get(call.callee)
        if spec is None or not getattr(spec, "deprecated_kwargs", None):
            continue
        dep_kwargs_raw = spec.deprecated_kwargs
        dep_kwargs = dict(dep_kwargs_raw) if not isinstance(dep_kwargs_raw, dict) else dep_kwargs_raw
        for kw_name in call.passed_kwarg_names:
            if kw_name in dep_kwargs:
                candidates += 1
                dep = dep_kwargs[kw_name]
                span = line_col_span(smap, call.line, call.col, call.end_line, call.end_col)
                evidence.append(
                    make_evidence(
                        "FR-API-003",
                        branch.key,
                        SubjectKind.ARGUMENT,
                        span,
                        f"api003:{idx}:{call.callee}:{kw_name}:{span.start}",
                        sorted_fields(
                            callee=call.callee,
                            target=kw_name,
                            replacement=getattr(dep, "replaced_by", None) or getattr(dep, "replacement", None),
                            reason="deprecated_keyword_argument",
                        ),
                    )
                )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


def _detect_invalid_enqueue_target(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-API-004: Invalid background job dotted path in frappe.enqueue()."""
    if ctx.lookup is None or not hasattr(ctx.lookup, "get_symbol"):
        return BranchOutcome(state=BranchState.PARTIAL, indeterminate_candidates=1)
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    candidates = 0
    for idx, call in enumerate(iter_parso_calls(tree, smap)):
        if call.callee != "frappe.enqueue":
            continue
        target_node = call.pos_args[0] if call.pos_args else call.kw_args.get("method")
        target = eval_string_literal(target_node) if target_node is not None else None
        if not target or "." not in target:
            continue
        candidates += 1
        sym_res = ctx.lookup.get_symbol(target)
        if sym_res.coverage.value == "absent":
            evidence.append(
                make_evidence(
                    "FR-API-004",
                    branch.key,
                    SubjectKind.CALL_TARGET,
                    call.span,
                    f"api004:{idx}:{target}:{call.span.start}",
                    sorted_fields(callee="frappe.enqueue", target=target, reason="unresolved_enqueue_target"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


def _detect_invalid_client_endpoint(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-API-005: Invalid or non-whitelisted endpoint in JS frappe.call / xcall / frm.call."""
    if ctx.lookup is None or not hasattr(ctx.lookup, "get_symbol"):
        return BranchOutcome(state=BranchState.PARTIAL, indeterminate_candidates=1)
    js_res = ctx.fact(Capability.JAVASCRIPT)
    if js_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = js_res.value.source_map
    evidence = []
    candidates = 0
    for idx, call in enumerate(js_res.value.scan.analysis.calls):
        if call.callee not in ("frappe.call", "frappe.xcall", "frm.call"):
            continue
        target = call.callable_arg
        if not target or "." not in target:
            continue
        candidates += 1
        sym_res = ctx.lookup.get_symbol(target)
        if sym_res.coverage.value == "absent":
            span = line_col_span(smap, call.line, call.col, call.end_line, call.end_col)
            evidence.append(
                make_evidence(
                    "FR-API-005",
                    branch.key,
                    SubjectKind.CALL_TARGET,
                    span,
                    f"api005:missing:{idx}:{target}:{span.start}",
                    sorted_fields(callee=call.callee, target=target, reason="missing_client_endpoint"),
                )
            )
        elif sym_res.value is not None and not sym_res.value.is_whitelisted:
            span = line_col_span(smap, call.line, call.col, call.end_line, call.end_col)
            evidence.append(
                make_evidence(
                    "FR-API-005",
                    branch.key,
                    SubjectKind.CALL_TARGET,
                    span,
                    f"api005:not_wl:{idx}:{target}:{span.start}",
                    sorted_fields(callee=call.callee, target=target, reason="endpoint_not_whitelisted"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


def _detect_invalid_python_callable_target(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-API-006: Unresolved dotted callable string in frappe.get_attr / frappe.call."""
    if ctx.lookup is None or not hasattr(ctx.lookup, "get_symbol"):
        return BranchOutcome(state=BranchState.PARTIAL, indeterminate_candidates=1)
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    candidates = 0
    for idx, call in enumerate(iter_parso_calls(tree, smap)):
        if call.callee not in ("frappe.get_attr", "frappe.call"):
            continue
        target_node = call.pos_args[0] if call.pos_args else None
        target = eval_string_literal(target_node) if target_node is not None else None
        if not target or "." not in target:
            continue
        candidates += 1
        sym_res = ctx.lookup.get_symbol(target)
        if sym_res.coverage.value == "absent":
            evidence.append(
                make_evidence(
                    "FR-API-006",
                    branch.key,
                    SubjectKind.CALL_TARGET,
                    call.span,
                    f"api006:{idx}:{target}:{call.span.start}",
                    sorted_fields(callee=call.callee, target=target, reason="unresolved_python_callable"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


def _detect_missing_required_args(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-API-007: Missing required call arguments per VersionedRegistry MethodSpec signature."""
    from ...signature_help import parse_method_signature

    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    reg = ctx.registry
    smap = py_res.value.source_map
    evidence = []
    candidates = 0
    for idx, call in enumerate(py_res.value.analysis.frappe_calls):
        if call.is_incomplete:
            continue
        spec = reg.py_methods.get(call.callee)
        sig_str = getattr(spec, "signature", None) if spec is not None else None
        if not sig_str:
            continue
        parsed_sig = parse_method_signature(sig_str)
        if parsed_sig is None:
            continue
        required_params = [
            p
            for p in parsed_sig.params
            if "=" not in p.label and not p.is_vararg and not p.is_kwarg and p.name not in ("self", "cls")
        ]
        if not required_params:
            continue
        candidates += 1
        passed_kw = set(call.passed_kwarg_names)
        missing = [
            p.name
            for p_idx, p in enumerate(required_params)
            if p_idx >= call.positional_count and p.name not in passed_kw
        ]
        if missing:
            span = line_col_span(smap, call.line, call.col, call.end_line, call.end_col)
            evidence.append(
                make_evidence(
                    "FR-API-007",
                    branch.key,
                    SubjectKind.CALL,
                    span,
                    f"api007:{idx}:{call.callee}:{','.join(missing)}:{span.start}",
                    sorted_fields(callee=call.callee, target=",".join(missing), reason="missing_required_arguments"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


FR_API_001 = RuleSpec(
    id="FR-API-001",
    title="API or hook unavailable in target Frappe version",
    subject_kind=SubjectKind.API_USE,
    branches=(
        RuleBranch("python-api-unavailable", SourceDomain.PYTHON, ("PYTHON",), evidence_schema=GENERIC_CALL_SCHEMA),
        RuleBranch("js-api-unavailable", SourceDomain.JAVASCRIPT, ("JAVASCRIPT",), evidence_schema=GENERIC_CALL_SCHEMA),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_unavailable_api,
    format_message=lambda evs: (
        f"API `{dict((f.name, f.value) for f in evs[0].fields).get('callee')}` is unavailable in target Frappe "
        f"{dict((f.name, f.value) for f in evs[0].fields).get('version')}."
    ),
)

FR_API_002 = RuleSpec(
    id="FR-API-002",
    title="Deprecated Python or JS API",
    subject_kind=SubjectKind.API_USE,
    branches=(
        RuleBranch("python-api-deprecated", SourceDomain.PYTHON, ("PYTHON",), evidence_schema=GENERIC_CALL_SCHEMA),
        RuleBranch("js-api-deprecated", SourceDomain.JAVASCRIPT, ("JAVASCRIPT",), evidence_schema=GENERIC_CALL_SCHEMA),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_deprecated_api,
    format_message=lambda evs: f"API `{dict((f.name, f.value) for f in evs[0].fields).get('callee')}` is deprecated.",
)

FR_API_003 = RuleSpec(
    id="FR-API-003",
    title="Deprecated keyword argument",
    subject_kind=SubjectKind.ARGUMENT,
    branches=(RuleBranch("python-deprecated-kwarg", SourceDomain.PYTHON, ("PYTHON",), evidence_schema=GENERIC_CALL_SCHEMA),),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_deprecated_kwarg,
    format_message=lambda evs: (
        f"Keyword argument `{dict((f.name, f.value) for f in evs[0].fields).get('target')}` on "
        f"`{dict((f.name, f.value) for f in evs[0].fields).get('callee')}` is deprecated."
    ),
)

FR_API_004 = RuleSpec(
    id="FR-API-004",
    title="Invalid background job target",
    subject_kind=SubjectKind.CALL_TARGET,
    branches=(RuleBranch("python-enqueue-target", SourceDomain.PYTHON, ("PYTHON",), evidence_schema=GENERIC_CALL_SCHEMA),),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.ERROR),
    detector=_detect_invalid_enqueue_target,
    format_message=lambda evs: (
        f"Background job target `{dict((f.name, f.value) for f in evs[0].fields).get('target')}` could not be resolved."
    ),
)

FR_API_005 = RuleSpec(
    id="FR-API-005",
    title="Invalid client request endpoint",
    subject_kind=SubjectKind.CALL_TARGET,
    branches=(RuleBranch("js-client-endpoint", SourceDomain.JAVASCRIPT, ("JAVASCRIPT",), evidence_schema=GENERIC_CALL_SCHEMA),),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.ERROR),
    detector=_detect_invalid_client_endpoint,
    format_message=lambda evs: (
        f"Client endpoint `{dict((f.name, f.value) for f in evs[0].fields).get('target')}` is missing or not `@frappe.whitelist()`."
    ),
)

FR_API_006 = RuleSpec(
    id="FR-API-006",
    title="Invalid Python callable target",
    subject_kind=SubjectKind.CALL_TARGET,
    branches=(RuleBranch("python-callable-target", SourceDomain.PYTHON, ("PYTHON",), evidence_schema=GENERIC_CALL_SCHEMA),),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_invalid_python_callable_target,
    format_message=lambda evs: (
        f"Python callable target `{dict((f.name, f.value) for f in evs[0].fields).get('target')}` could not be resolved."
    ),
)

FR_API_007 = RuleSpec(
    id="FR-API-007",
    title="Missing required call arguments",
    subject_kind=SubjectKind.CALL,
    branches=(RuleBranch("python-required-args", SourceDomain.PYTHON, ("PYTHON",), evidence_schema=GENERIC_CALL_SCHEMA),),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_missing_required_args,
    format_message=lambda evs: (
        f"Call to `{dict((f.name, f.value) for f in evs[0].fields).get('callee')}` is missing required argument(s): "
        f"{dict((f.name, f.value) for f in evs[0].fields).get('target')}."
    ),
)

RULES: tuple[RuleSpec, ...] = (
    FR_API_001,
    FR_API_002,
    FR_API_003,
    FR_API_004,
    FR_API_005,
    FR_API_006,
    FR_API_007,
)

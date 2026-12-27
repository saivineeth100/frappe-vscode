"""API & callable target diagnostic rules: FR-API-001 through FR-API-007 (WP-R03, C09)."""

from __future__ import annotations

from typing import Any

from ..context import ValidationContext
from ..facts import Capability
from ..models import (
    BranchApplicability,
    BranchState,
    DiagnosticSeverity,
    FactStatus,
    RuleBranch,
    RuleDefaultPolicy,
    RuleSpec,
    SourceDomain,
    SubjectKind,
    VersionProfile,
)
from ..models import BranchOutcome
from ._helpers import (
    GENERIC_CALL_SCHEMA,
    eval_string_literal,
    iter_parso_calls,
    line_col_span,
    make_evidence,
    sorted_fields,
)


def _replacement_name(info: object) -> str | None:
    val = getattr(info, "replaced_by", None) or getattr(info, "replacement", None)
    return str(val) if isinstance(val, str) and val.strip() else None


def _detect_unavailable_api(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-API-001: API or hook unavailable in target Frappe version (registry tombstones)."""
    reg = ctx.registry
    evidence = []
    candidates = 0

    if branch.domain is SourceDomain.PYTHON:
        py_res = ctx.fact(Capability.PYTHON)
        if py_res.value is None:
            return BranchOutcome(state=BranchState.UNAVAILABLE)
        smap = py_res.value.source_map
        removed = getattr(reg, "removed_py_methods", {})
        removed_doc = getattr(reg, "removed_doc_methods", {})
        for idx, call in enumerate(py_res.value.analysis.frappe_calls):
            info = removed.get(call.callee)
            if info is None and "." in call.callee:
                method_tail = call.callee.rsplit(".", 1)[-1]
                if call.callee.startswith(("doc.", "self.")) and method_tail in removed_doc:
                    info = removed_doc[method_tail]
            if info is not None:
                candidates += 1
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
                            replacement=_replacement_name(info),
                            reason="api_unavailable_in_version",
                        ),
                    )
                )
        # Also check removed hooks / doc_events / scheduler_events when validating hooks.py
        rel_norm = (ctx.request.rel_path or "").replace("\\", "/")
        if rel_norm == "hooks.py" or rel_norm.endswith("/hooks.py"):
            hk_res = ctx.fact(Capability.HOOKS)
            if hk_res.value is not None:
                import ast as _ast

                removed_hooks = getattr(reg, "removed_hooks", {})
                removed_doc_events = getattr(reg, "removed_doc_events", {})
                removed_sched = getattr(reg, "removed_scheduler_events", {})
                text = ctx.source.text

                # Build exact AST spans for top-level hook assignments and their string keys
                assign_spans: dict[str, Any] = {}
                key_spans: dict[tuple[str, str], Any] = {}
                try:
                    mod_ast = _ast.parse(text)
                    for stmt in mod_ast.body:
                        if isinstance(stmt, _ast.Assign):
                            for tgt in stmt.targets:
                                if isinstance(tgt, _ast.Name):
                                    assign_spans.setdefault(
                                        tgt.id,
                                        line_col_span(
                                            smap,
                                            tgt.lineno,
                                            tgt.col_offset,
                                            getattr(tgt, "end_lineno", tgt.lineno) or tgt.lineno,
                                            getattr(tgt, "end_col_offset", tgt.col_offset + len(tgt.id))
                                            or (tgt.col_offset + len(tgt.id)),
                                        ),
                                    )
                                    if isinstance(stmt.value, _ast.Dict):
                                        for k_node, v_node in zip(stmt.value.keys, stmt.value.values):
                                            if isinstance(k_node, _ast.Constant) and isinstance(k_node.value, str):
                                                key_spans.setdefault(
                                                    (tgt.id, k_node.value),
                                                    line_col_span(
                                                        smap,
                                                        k_node.lineno,
                                                        k_node.col_offset,
                                                        getattr(k_node, "end_lineno", k_node.lineno) or k_node.lineno,
                                                        getattr(k_node, "end_col_offset", k_node.col_offset + len(k_node.value) + 2)
                                                        or (k_node.col_offset + len(k_node.value) + 2),
                                                    ),
                                                )
                                            if isinstance(v_node, _ast.Dict):
                                                for nested_k in v_node.keys:
                                                    if isinstance(nested_k, _ast.Constant) and isinstance(nested_k.value, str):
                                                        key_spans.setdefault(
                                                            (tgt.id, nested_k.value),
                                                            line_col_span(
                                                                smap,
                                                                nested_k.lineno,
                                                                nested_k.col_offset,
                                                                getattr(nested_k, "end_lineno", nested_k.lineno) or nested_k.lineno,
                                                                getattr(nested_k, "end_col_offset", nested_k.col_offset + len(nested_k.value) + 2)
                                                                or (nested_k.col_offset + len(nested_k.value) + 2),
                                                            ),
                                                        )
                except SyntaxError:
                    pass

                def _hook_span(hook_key: str, sub_key: str | None = None):
                    if sub_key is not None and (hook_key, sub_key) in key_spans:
                        return key_spans[(hook_key, sub_key)]
                    if sub_key is None and hook_key in assign_spans:
                        return assign_spans[hook_key]
                    needle = sub_key if sub_key is not None else hook_key
                    pos = text.find(needle)
                    return smap.span(max(0, pos), max(0, pos) + len(needle)) if pos >= 0 else line_col_span(smap, 1, 0, 1, 1)

                for hname, hval in hk_res.value.values.items():
                    if hname in removed_hooks:
                        candidates += 1
                        info = removed_hooks[hname]
                        span = _hook_span(hname)
                        evidence.append(
                            make_evidence(
                                "FR-API-001",
                                branch.key,
                                SubjectKind.HOOK_KEY,
                                span,
                                f"api001:hook:{hname}:{span.start}",
                                sorted_fields(
                                    callee=hname,
                                    version=f"v{reg.resolved_major}",
                                    replacement=_replacement_name(info),
                                    reason="hook_unavailable_in_version",
                                ),
                            )
                        )
                    if hname == "doc_events" and isinstance(hval, dict):
                        for dt_name, evs in hval.items():
                            if isinstance(evs, dict):
                                for ev_name in evs:
                                    if ev_name in removed_doc_events:
                                        candidates += 1
                                        info = removed_doc_events[ev_name]
                                        span = _hook_span("doc_events", ev_name)
                                        evidence.append(
                                            make_evidence(
                                                "FR-API-001",
                                                branch.key,
                                                SubjectKind.HOOK_KEY,
                                                span,
                                                f"api001:docevent:{dt_name}:{ev_name}:{span.start}",
                                                sorted_fields(
                                                    callee=ev_name,
                                                    version=f"v{reg.resolved_major}",
                                                    replacement=_replacement_name(info),
                                                    reason="doc_event_unavailable_in_version",
                                                ),
                                            )
                                        )
                    if hname == "scheduler_events" and isinstance(hval, dict):
                        for freq in hval:
                            if freq in removed_sched:
                                candidates += 1
                                info = removed_sched[freq]
                                span = _hook_span("scheduler_events", freq)
                                evidence.append(
                                    make_evidence(
                                        "FR-API-001",
                                        branch.key,
                                        SubjectKind.HOOK_KEY,
                                        span,
                                        f"api001:sched:{freq}:{span.start}",
                                        sorted_fields(
                                            callee=freq,
                                            version=f"v{reg.resolved_major}",
                                            replacement=_replacement_name(info),
                                            reason="scheduler_event_unavailable_in_version",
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
                            replacement=_replacement_name(info),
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
                            replacement=_replacement_name(dep),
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
                            replacement=_replacement_name(dep),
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


def _missing_required_for_signature(parsed_sig: Any, positional_count: int, passed_kw: set[str]) -> list[str]:
    required_params = [
        p
        for p in parsed_sig.params
        if "=" not in p.label and not p.is_vararg and not p.is_kwarg and p.name not in ("self", "cls")
    ]
    return [
        p.name
        for p_idx, p in enumerate(required_params)
        if not (p_idx < positional_count and not p.keyword_only)
        and not (p.name in passed_kw and not p.positional_only)
    ]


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
        if spec is None:
            continue
        sig_candidates = [
            s for s in (getattr(spec, "signature", None), *getattr(spec, "overloads", ())) if s
        ]
        parsed_sigs = [ps for s in sig_candidates if (ps := parse_method_signature(s)) is not None]
        if not parsed_sigs:
            continue
        has_required = any(
            "=" not in p.label and not p.is_vararg and not p.is_kwarg and p.name not in ("self", "cls")
            for ps in parsed_sigs
            for p in ps.params
        )
        if not has_required:
            continue
        candidates += 1
        passed_kw = set(call.passed_kwarg_names)
        missing_per_sig = [
            _missing_required_for_signature(ps, call.positional_count, passed_kw)
            for ps in parsed_sigs
        ]
        if any(not m for m in missing_per_sig):
            continue
        missing = missing_per_sig[0]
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
        RuleBranch(
            "python-api-unavailable",
            SourceDomain.PYTHON,
            ("PYTHON",),
            applicability=BranchApplicability(version=VersionProfile.AVAILABILITY),
            evidence_schema=GENERIC_CALL_SCHEMA,
        ),
        RuleBranch(
            "js-api-unavailable",
            SourceDomain.JAVASCRIPT,
            ("JAVASCRIPT",),
            applicability=BranchApplicability(version=VersionProfile.AVAILABILITY),
            evidence_schema=GENERIC_CALL_SCHEMA,
        ),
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
        RuleBranch(
            "python-api-deprecated",
            SourceDomain.PYTHON,
            ("PYTHON",),
            applicability=BranchApplicability(version=VersionProfile.DEPRECATION),
            evidence_schema=GENERIC_CALL_SCHEMA,
        ),
        RuleBranch(
            "js-api-deprecated",
            SourceDomain.JAVASCRIPT,
            ("JAVASCRIPT",),
            applicability=BranchApplicability(version=VersionProfile.DEPRECATION),
            evidence_schema=GENERIC_CALL_SCHEMA,
        ),
    ),
    default_policy=RuleDefaultPolicy(enabled=True, severity=DiagnosticSeverity.WARNING),
    detector=_detect_deprecated_api,
    format_message=lambda evs: f"API `{dict((f.name, f.value) for f in evs[0].fields).get('callee')}` is deprecated.",
)

FR_API_003 = RuleSpec(
    id="FR-API-003",
    title="Deprecated keyword argument",
    subject_kind=SubjectKind.ARGUMENT,
    branches=(
        RuleBranch(
            "python-deprecated-kwarg",
            SourceDomain.PYTHON,
            ("PYTHON",),
            applicability=BranchApplicability(version=VersionProfile.DEPRECATION),
            evidence_schema=GENERIC_CALL_SCHEMA,
        ),
    ),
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

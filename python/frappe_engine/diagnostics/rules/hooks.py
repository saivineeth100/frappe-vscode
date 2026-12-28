"""Hooks & controller diagnostic rules: FR-HK-001 through FR-HK-016 (WP-R02, F035, C09)."""

from __future__ import annotations

from collections.abc import Iterator
from enum import StrEnum
import posixpath
from typing import Any

from ..context import ValidationContext
from ...cron import validate_cron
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
    VersionProfile,
)
from ..models import BranchOutcome
from ._helpers import (
    GENERIC_REASON_SCHEMA,
    iter_parso_functions,
    line_span,
    make_evidence,
    parso_node_span,
    sorted_fields,
)


class LifecycleTypoName(StrEnum):
    """Common non-existent Frappe controller lifecycle method typos (FR-HK-016)."""

    ON_SAVE = "on_save"
    AFTER_SAVE = "after_save"
    BEFORE_DELETE = "before_delete"
    ON_DELETE = "on_delete"
    ON_VALIDATE = "on_validate"
    AFTER_VALIDATE = "after_validate"
    AFTER_SUBMIT = "after_submit"
    AFTER_CANCEL = "after_cancel"
    BEFORE_TRASH = "before_trash"
    AFTER_TRASH = "after_trash"


class StandardAppMetaVar(StrEnum):
    """Standard non-hook metadata variables defined in Frappe ``hooks.py``."""

    APP_NAME = "app_name"
    APP_TITLE = "app_title"
    APP_PUBLISHER = "app_publisher"
    APP_DESCRIPTION = "app_description"
    APP_EMAIL = "app_email"
    APP_LICENSE = "app_license"
    APP_ICON = "app_icon"
    APP_COLOR = "app_color"
    APP_VERSION = "app_version"
    APP_LOGO_URL = "app_logo_url"
    REQUIRED_APPS = "required_apps"


class CallableTargetHook(StrEnum):
    DOC_EVENTS = "doc_events"
    SCHEDULER_EVENTS = "scheduler_events"
    OVERRIDE_DOCTYPE_CLASS = "override_doctype_class"
    EXTEND_DOCTYPE_CLASS = "extend_doctype_class"
    OVERRIDE_WHITELISTED_METHODS = "override_whitelisted_methods"
    PERMISSION_QUERY_CONDITIONS = "permission_query_conditions"
    HAS_PERMISSION = "has_permission"
    UPDATE_WEBSITE_CONTEXT = "update_website_context"
    GET_WEBSITE_USER_HOME_PAGE = "get_website_user_home_page"


class AssetHook(StrEnum):
    APP_INCLUDE_JS = "app_include_js"
    APP_INCLUDE_CSS = "app_include_css"
    WEB_INCLUDE_JS = "web_include_js"
    WEB_INCLUDE_CSS = "web_include_css"
    DOCTYPE_JS = "doctype_js"


_LIFECYCLE_TYPOS = frozenset(LifecycleTypoName)
_APP_META_VARS = frozenset(StandardAppMetaVar)
_CALLABLE_TARGET_HOOKS = frozenset(CallableTargetHook)
_ASSET_HOOKS = frozenset(AssetHook)


def _iter_strings(val: Any) -> Iterator[str]:
    if isinstance(val, str):
        yield val
    elif isinstance(val, (list, tuple, set)):
        for item in val:
            yield from _iter_strings(item)
    elif isinstance(val, dict):
        for v in val.values():
            yield from _iter_strings(v)


def _find_hook_span(smap, text: str, hook_name: str, needle: str | None = None):
    """Return an exact SourceSpan covering *needle* (or *hook_name*) in *text*."""
    if needle:
        for quote in ('"', "'"):
            quoted = f"{quote}{needle}{quote}"
            pos = text.find(quoted)
            if pos >= 0:
                return smap.span(pos, pos + len(quoted))
        pos = text.find(needle)
        if pos >= 0:
            return smap.span(pos, pos + len(needle))
    lines = text.splitlines(keepends=True)
    offset = 0
    for ln in lines:
        stripped = ln.lstrip()
        if stripped.startswith(hook_name) and "=" in stripped:
            col = len(ln) - len(stripped)
            return smap.span(offset + col, offset + col + len(hook_name))
        offset += len(ln)
    return line_span(smap, 1)


def _replacement_name(info: object) -> str | None:
    val = getattr(info, "replaced_by", None) or getattr(info, "replacement", None)
    return str(val) if isinstance(val, str) and val.strip() else None


def _count_params(signature: str | None) -> tuple[int, bool]:
    """Return ``(param_count, accepts_varargs)`` from a SymbolRow signature string."""
    if not signature:
        return 0, False
    inner = signature.strip()
    if inner.startswith("(") and inner.endswith(")"):
        inner = inner[1:-1].strip()
    if not inner:
        return 0, False
    parts = [p.strip() for p in inner.split(",") if p.strip()]
    has_varargs = any(p.startswith("*") for p in parts)
    return len(parts), has_varargs


def _detect_unresolved_hook_target(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-HK-001: Dotted hook target cannot be resolved in the workspace index."""
    if ctx.lookup is None or not hasattr(ctx.lookup, "get_symbol"):
        return BranchOutcome(state=BranchState.PARTIAL, indeterminate_candidates=1)
    hk_res = ctx.fact(Capability.HOOKS)
    if hk_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = ctx.fact(Capability.SOURCE_MAP).value
    if smap is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    evidence = []
    candidates = 0
    for hook_name, val in hk_res.value.values.items():
        if hook_name not in _CALLABLE_TARGET_HOOKS:
            continue
        for idx, target in enumerate(_iter_strings(val)):
            if "." not in target:
                continue
            candidates += 1
            sym = ctx.lookup.get_symbol(target)
            if sym.coverage.value == "absent":
                span = _find_hook_span(smap, ctx.source.text, hook_name, target)
                evidence.append(
                    make_evidence(
                        "FR-HK-001",
                        branch.key,
                        SubjectKind.HOOK_TARGET,
                        span,
                        f"hk001:{hook_name}:{idx}:{target}",
                        sorted_fields(hook=hook_name, target=target, reason="unresolved_hook_target"),
                    )
                )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


def _check_hook_handler_arity(
    ctx: ValidationContext,
    branch: RuleBranch,
    rule_id: str,
    hook_name: str,
    min_params: int,
    reason: str,
) -> BranchOutcome:
    if ctx.lookup is None or not hasattr(ctx.lookup, "get_symbol"):
        return BranchOutcome(state=BranchState.PARTIAL, indeterminate_candidates=1)
    hk_res = ctx.fact(Capability.HOOKS)
    if hk_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = ctx.fact(Capability.SOURCE_MAP).value
    if smap is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    val = hk_res.value.values.get(hook_name)
    if val is None:
        return BranchOutcome(state=BranchState.EVALUATED, evaluated_candidates=0)

    evidence = []
    candidates = 0
    for idx, target in enumerate(_iter_strings(val)):
        if "." not in target:
            continue
        sym_res = ctx.lookup.get_symbol(target)
        if sym_res.value is None or sym_res.value.signature is None:
            continue
        candidates += 1
        pcount, has_varargs = _count_params(sym_res.value.signature)
        if not has_varargs and pcount < min_params:
            span = _find_hook_span(smap, ctx.source.text, hook_name, target)
            evidence.append(
                make_evidence(
                    rule_id,
                    branch.key,
                    SubjectKind.HOOK_TARGET,
                    span,
                    f"{rule_id}:{idx}:{target}",
                    sorted_fields(hook=hook_name, target=target, reason=reason),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


def _detect_perm_query_sig(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    return _check_hook_handler_arity(ctx, branch, "FR-HK-002", "permission_query_conditions", 1, "invalid_permission_query_signature")


def _detect_has_permission_sig(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    return _check_hook_handler_arity(ctx, branch, "FR-HK-003", "has_permission", 2, "invalid_has_permission_signature")


def _detect_doc_events_sig(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    return _check_hook_handler_arity(ctx, branch, "FR-HK-004", "doc_events", 2, "invalid_doc_event_signature")


def _detect_unknown_doc_event(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-HK-005: Unknown document event name in doc_events."""
    hk_res = ctx.fact(Capability.HOOKS)
    if hk_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = ctx.fact(Capability.SOURCE_MAP).value
    if smap is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    doc_events = hk_res.value.values.get("doc_events")
    if not isinstance(doc_events, dict):
        return BranchOutcome(state=BranchState.EVALUATED, evaluated_candidates=0)
    known_events = set(ctx.registry.doc_events.keys()) | {"*"}
    evidence = []
    candidates = 0
    for dt, ev_map in doc_events.items():
        if not isinstance(ev_map, dict):
            continue
        for ev_name in ev_map:
            if not isinstance(ev_name, str):
                continue
            candidates += 1
            if ev_name not in known_events:
                span = _find_hook_span(smap, ctx.source.text, "doc_events", ev_name)
                evidence.append(
                    make_evidence(
                        "FR-HK-005",
                        branch.key,
                        SubjectKind.HOOK_KEY,
                        span,
                        f"hk005:{dt}:{ev_name}",
                        sorted_fields(hook="doc_events", target=ev_name, doctype=str(dt), reason="unknown_doc_event"),
                    )
                )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


def _detect_website_hook_sig(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-HK-006: Website hook handler signature check (update_website_context / get_website_user_home_page)."""
    out1 = _check_hook_handler_arity(ctx, branch, "FR-HK-006", "update_website_context", 1, "invalid_website_hook_signature")
    out2 = _check_hook_handler_arity(ctx, branch, "FR-HK-006", "get_website_user_home_page", 1, "invalid_website_hook_signature")
    return BranchOutcome(
        evidence=out1.evidence + out2.evidence,
        state=BranchState.EVALUATED if out1.state is BranchState.EVALUATED else out1.state,
        evaluated_candidates=out1.evaluated_candidates + out2.evaluated_candidates,
    )


def _detect_wrong_override_or_mixin(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-HK-007: override_doctype_class / extend_doctype_class target is not a class."""
    if ctx.lookup is None or not hasattr(ctx.lookup, "get_symbol"):
        return BranchOutcome(state=BranchState.PARTIAL, indeterminate_candidates=1)
    hk_res = ctx.fact(Capability.HOOKS)
    if hk_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = ctx.fact(Capability.SOURCE_MAP).value
    if smap is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    evidence = []
    candidates = 0
    for hook_name in ("override_doctype_class", "extend_doctype_class"):
        val = hk_res.value.values.get(hook_name)
        if not isinstance(val, dict):
            continue
        for dt, target in val.items():
            for t in _iter_strings(target):
                sym_res = ctx.lookup.get_symbol(t)
                if sym_res.value is None:
                    continue
                candidates += 1
                if sym_res.value.kind != "class":
                    span = _find_hook_span(smap, ctx.source.text, hook_name, t)
                    evidence.append(
                        make_evidence(
                            "FR-HK-007",
                            branch.key,
                            SubjectKind.HOOK_TARGET,
                            span,
                            f"hk007:{hook_name}:{dt}:{t}",
                            sorted_fields(hook=hook_name, doctype=str(dt), target=t, reason="override_target_not_a_class"),
                        )
                    )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


def _detect_conflicting_app_overrides(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-HK-008: Multiple apps registering override_doctype_class for the same DocType."""
    if ctx.lookup is None or not hasattr(ctx.lookup, "get_hooks"):
        return BranchOutcome(state=BranchState.PARTIAL, indeterminate_candidates=1)
    hk_res = ctx.fact(Capability.HOOKS)
    if hk_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = ctx.fact(Capability.SOURCE_MAP).value
    if smap is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    overrides = hk_res.value.values.get("override_doctype_class")
    if not isinstance(overrides, dict):
        return BranchOutcome(state=BranchState.EVALUATED, evaluated_candidates=0)
    evidence = []
    for dt in overrides:
        if not isinstance(dt, str):
            continue
        h_res = ctx.lookup.get_hooks("override_doctype_class", doctype_key=dt)
        files = {h.file_path for h in (h_res.value or ())}
        if len(files) > 1:
            span = _find_hook_span(smap, ctx.source.text, "override_doctype_class", dt)
            evidence.append(
                make_evidence(
                    "FR-HK-008",
                    branch.key,
                    SubjectKind.HOOK_KEY,
                    span,
                    f"hk008:{dt}",
                    sorted_fields(hook="override_doctype_class", doctype=dt, reason="conflicting_app_override"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(overrides))


def _detect_override_wl_not_whitelisted(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-HK-009: override_whitelisted_methods target is not @frappe.whitelist()."""
    if ctx.lookup is None or not hasattr(ctx.lookup, "get_symbol"):
        return BranchOutcome(state=BranchState.PARTIAL, indeterminate_candidates=1)
    hk_res = ctx.fact(Capability.HOOKS)
    if hk_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = ctx.fact(Capability.SOURCE_MAP).value
    if smap is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    val = hk_res.value.values.get("override_whitelisted_methods")
    if not isinstance(val, dict):
        return BranchOutcome(state=BranchState.EVALUATED, evaluated_candidates=0)
    evidence = []
    for orig, target in val.items():
        for t in _iter_strings(target):
            sym_res = ctx.lookup.get_symbol(t)
            if sym_res.value is not None and not sym_res.value.is_whitelisted:
                span = _find_hook_span(smap, ctx.source.text, "override_whitelisted_methods", t)
                evidence.append(
                    make_evidence(
                        "FR-HK-009",
                        branch.key,
                        SubjectKind.HOOK_TARGET,
                        span,
                        f"hk009:{orig}:{t}",
                        sorted_fields(hook="override_whitelisted_methods", target=t, reason="override_target_not_whitelisted"),
                    )
                )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(val))


def _detect_unrecognized_hook_name(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-HK-010 (opt-in): Unrecognized top-level hook name in hooks.py."""
    hk_res = ctx.fact(Capability.HOOKS)
    if hk_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = ctx.fact(Capability.SOURCE_MAP).value
    if smap is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    known = set(ctx.registry.hooks.keys()) | _APP_META_VARS
    evidence = []
    for hook_name in hk_res.value.values:
        if hook_name.startswith("_") or hook_name in known:
            continue
        span = _find_hook_span(smap, ctx.source.text, hook_name)
        evidence.append(
            make_evidence(
                "FR-HK-010",
                branch.key,
                SubjectKind.HOOK_KEY,
                span,
                f"hk010:{hook_name}",
                sorted_fields(hook=hook_name, reason="unrecognized_hook_name"),
            )
        )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(hk_res.value.values))


def _detect_unknown_scheduler_event(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-HK-011: Unknown scheduler_events frequency/cron key."""
    hk_res = ctx.fact(Capability.HOOKS)
    if hk_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = ctx.fact(Capability.SOURCE_MAP).value
    if smap is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    sched = hk_res.value.values.get("scheduler_events")
    if not isinstance(sched, dict):
        return BranchOutcome(state=BranchState.EVALUATED, evaluated_candidates=0)
    known = set(ctx.registry.scheduler_events.keys()) | {"cron"}
    evidence = []
    candidates = 0
    for freq, freq_val in sched.items():
        if not isinstance(freq, str):
            continue
        candidates += 1
        if freq == "cron" and isinstance(freq_val, dict):
            for cron_expr in freq_val:
                if not isinstance(cron_expr, str):
                    continue
                candidates += 1
                cron_res = validate_cron(cron_expr)
                if not cron_res.valid:
                    span = _find_hook_span(smap, ctx.source.text, "cron", cron_expr)
                    evidence.append(
                        make_evidence(
                            "FR-HK-011",
                            branch.key,
                            SubjectKind.HOOK_KEY,
                            span,
                            f"hk011:cron:{cron_expr}",
                            sorted_fields(
                                hook="scheduler_events",
                                target=cron_expr,
                                reason="invalid_cron_expression",
                            ),
                        )
                    )
            continue
        if freq not in known:
            span = _find_hook_span(smap, ctx.source.text, "scheduler_events", freq)
            evidence.append(
                make_evidence(
                    "FR-HK-011",
                    branch.key,
                    SubjectKind.HOOK_KEY,
                    span,
                    f"hk011:{freq}",
                    sorted_fields(hook="scheduler_events", target=freq, reason="unknown_scheduler_frequency"),
                )
            )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


def _detect_deprecated_hook_or_event(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-HK-012: Deprecated hook or doc/scheduler event (registry-driven)."""
    hk_res = ctx.fact(Capability.HOOKS)
    if hk_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = ctx.fact(Capability.SOURCE_MAP).value
    if smap is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    reg = ctx.registry
    from ...registry.types import parse_frappe_version

    parsed_req = parse_frappe_version(getattr(reg, "requested_version", None))
    target_major = (
        parsed_req.major
        if parsed_req is not None and not parsed_req.is_develop
        else getattr(reg, "resolved_major", None)
    )
    evidence = []
    candidates = 0
    for hook_name, hval in hk_res.value.values.items():
        candidates += 1
        spec = reg.hooks.get(hook_name)
        dep = getattr(spec, "deprecation", None) if spec is not None else None
        if dep is not None and dep.applies_to_version(target_major):
            span = _find_hook_span(smap, ctx.source.text, hook_name)
            evidence.append(
                make_evidence(
                    "FR-HK-012",
                    branch.key,
                    SubjectKind.HOOK_KEY,
                    span,
                    f"hk012:hook:{hook_name}",
                    sorted_fields(hook=hook_name, replacement=_replacement_name(dep), reason="deprecated_hook"),
                )
            )
        if hook_name == "doc_events" and isinstance(hval, dict):
            for dt_name, ev_map in hval.items():
                if not isinstance(ev_map, dict):
                    continue
                for ev_name in ev_map:
                    if not isinstance(ev_name, str):
                        continue
                    candidates += 1
                    ev_spec = reg.doc_events.get(ev_name)
                    ev_dep = getattr(ev_spec, "deprecation", None) if ev_spec is not None else None
                    if ev_dep is not None and ev_dep.applies_to_version(target_major):
                        span = _find_hook_span(smap, ctx.source.text, "doc_events", ev_name)
                        evidence.append(
                            make_evidence(
                                "FR-HK-012",
                                branch.key,
                                SubjectKind.HOOK_KEY,
                                span,
                                f"hk012:docevent:{dt_name}:{ev_name}",
                                sorted_fields(
                                    hook=ev_name,
                                    doctype=str(dt_name),
                                    replacement=_replacement_name(ev_dep),
                                    reason="deprecated_doc_event",
                                ),
                            )
                        )
        if hook_name == "scheduler_events" and isinstance(hval, dict):
            for freq in hval:
                if not isinstance(freq, str):
                    continue
                candidates += 1
                sc_spec = reg.scheduler_events.get(freq)
                sc_dep = getattr(sc_spec, "deprecation", None) if sc_spec is not None else None
                if sc_dep is not None and sc_dep.applies_to_version(target_major):
                    span = _find_hook_span(smap, ctx.source.text, "scheduler_events", freq)
                    evidence.append(
                        make_evidence(
                            "FR-HK-012",
                            branch.key,
                            SubjectKind.HOOK_KEY,
                            span,
                            f"hk012:sched:{freq}",
                            sorted_fields(
                                hook=freq,
                                replacement=_replacement_name(sc_dep),
                                reason="deprecated_scheduler_event",
                            ),
                        )
                    )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


def _hook_asset_exists(
    lookup: Any,
    app_pkg_dir: str,
    app_pkg_name: str,
    hook_name: str,
    stripped: str,
) -> bool:
    """Return True if *stripped* resolves to a file or dynamic ``www/`` route in the owning app."""
    if hook_name == "doctype_js":
        return bool(lookup.file_exists(posixpath.join(app_pkg_dir, stripped.lstrip("/"))))
    if stripped.startswith("/assets/"):
        parts = stripped[len("/assets/") :].split("/", 1)
        if len(parts) == 2 and parts[0] == app_pkg_name:
            return bool(lookup.file_exists(posixpath.join(app_pkg_dir, "public", parts[1])))
        return True
    if stripped.startswith("/"):
        return True
    candidates = [
        posixpath.join(app_pkg_dir, stripped),
        posixpath.join(app_pkg_dir, "public", stripped),
        posixpath.join(app_pkg_dir, "www", stripped),
    ]
    stem, _ext = posixpath.splitext(stripped)
    if stem and stem != stripped:
        candidates.append(posixpath.join(app_pkg_dir, "www", f"{stem}.py"))
    return any(lookup.file_exists(path) for path in candidates)


def _detect_missing_hook_asset(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-HK-013: Invalid or missing hook asset path in owning app."""
    hk_res = ctx.fact(Capability.HOOKS)
    if hk_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = ctx.fact(Capability.SOURCE_MAP).value
    if smap is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    canonical_hooks = (ctx.source.canonical_path or "").replace("\\", "/")
    is_abs = posixpath.isabs(canonical_hooks) or (
        len(canonical_hooks) >= 3 and canonical_hooks[0].isalpha() and canonical_hooks[1] == ":" and canonical_hooks[2] == "/"
    )
    app_pkg_dir = posixpath.dirname(canonical_hooks) if is_abs else ""
    app_pkg_name = posixpath.basename(app_pkg_dir) if app_pkg_dir else ""
    can_check_fs = bool(app_pkg_dir and ctx.lookup is not None and hasattr(ctx.lookup, "file_exists"))

    evidence = []
    candidates = 0
    for hook_name in _ASSET_HOOKS:
        val = hk_res.value.values.get(hook_name)
        if val is None:
            continue
        for idx, asset in enumerate(_iter_strings(val)):
            candidates += 1
            stripped = asset.strip()
            if not stripped or ".." in stripped.replace("\\", "/").split("/"):
                span = _find_hook_span(smap, ctx.source.text, hook_name, asset)
                evidence.append(
                    make_evidence(
                        "FR-HK-013",
                        branch.key,
                        SubjectKind.HOOK_TARGET,
                        span,
                        f"hk013:{hook_name}:{idx}:{asset}",
                        sorted_fields(hook=hook_name, target=asset, reason="invalid_hook_asset_path"),
                    )
                )
                continue
            if not can_check_fs:
                continue
            if stripped.startswith(("http://", "https://", "//")) or ".bundle." in stripped:
                continue
            if not _hook_asset_exists(ctx.lookup, app_pkg_dir, app_pkg_name, hook_name, stripped):
                span = _find_hook_span(smap, ctx.source.text, hook_name, asset)
                evidence.append(
                    make_evidence(
                        "FR-HK-013",
                        branch.key,
                        SubjectKind.HOOK_TARGET,
                        span,
                        f"hk013:missing:{hook_name}:{idx}:{asset}",
                        sorted_fields(hook=hook_name, target=asset, reason="missing_hook_asset"),
                    )
                )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=candidates)


def _detect_opaque_hook_expr(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-HK-014: Dynamic/opaque hook expression could not be statically checked."""
    hk_res = ctx.fact(Capability.HOOKS)
    if hk_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = ctx.fact(Capability.SOURCE_MAP).value
    if smap is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    evidence = []
    for idx, opq in enumerate(hk_res.value.opaque):
        ln = getattr(opq, "line", 1) or 1
        hname = getattr(opq, "hook_name", "hooks")
        span = _find_hook_span(smap, ctx.source.text, hname) if hname and hname != "hooks" else line_span(smap, ln)
        evidence.append(
            make_evidence(
                "FR-HK-014",
                branch.key,
                SubjectKind.HOOK_KEY,
                span,
                f"hk014:{idx}:{hname}:{ln}",
                sorted_fields(hook=hname, reason="opaque_hook_expression"),
            )
        )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


def _detect_controller_replacement_policy(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-HK-015 (opt-in): Prefer extend_doctype_class mixin over override_doctype_class replacement."""
    hk_res = ctx.fact(Capability.HOOKS)
    if hk_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    smap = ctx.fact(Capability.SOURCE_MAP).value
    if smap is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)

    overrides = hk_res.value.values.get("override_doctype_class")
    if not isinstance(overrides, dict):
        return BranchOutcome(state=BranchState.EVALUATED, evaluated_candidates=0)
    evidence = []
    for dt, target in overrides.items():
        span = _find_hook_span(smap, ctx.source.text, "override_doctype_class", str(dt))
        evidence.append(
            make_evidence(
                "FR-HK-015",
                branch.key,
                SubjectKind.HOOK_KEY,
                span,
                f"hk015:{dt}",
                sorted_fields(hook="override_doctype_class", doctype=str(dt), target=str(target), reason="controller_replacement_review"),
            )
        )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(overrides))


def _detect_controller_lifecycle_typo(ctx: ValidationContext, branch: RuleBranch) -> BranchOutcome:
    """FR-HK-016 (opt-in): Suspected controller lifecycle method naming typo."""
    py_res = ctx.fact(Capability.PYTHON)
    if py_res.value is None:
        return BranchOutcome(state=BranchState.UNAVAILABLE)
    tree = py_res.value.source.tree
    smap = py_res.value.source_map
    evidence = []
    for fn_node, _, cls_name in iter_parso_functions(tree):
        if not cls_name:
            continue
        fname = getattr(getattr(fn_node, "name", None), "value", "")
        if fname in _LIFECYCLE_TYPOS:
            span = parso_node_span(smap, fn_node.name)
            if span is not None:
                evidence.append(
                    make_evidence(
                        "FR-HK-016",
                        branch.key,
                        SubjectKind.FUNCTION,
                        span,
                        f"hk016:{cls_name}.{fname}:{span.start}",
                        sorted_fields(function=fname, reason="suspected_lifecycle_method_typo"),
                    )
                )
    return BranchOutcome(evidence=tuple(evidence), state=BranchState.EVALUATED, evaluated_candidates=len(evidence))


_HOOKS_APP = BranchApplicability(path=PathProfile.HOOKS_FILE)
_HOOKS_DEP_APP = BranchApplicability(path=PathProfile.HOOKS_FILE, version=VersionProfile.DEPRECATION)

FR_HK_001 = RuleSpec("FR-HK-001", "Unresolved hook target", SubjectKind.HOOK_TARGET, (RuleBranch("hooks-unresolved-target", SourceDomain.HOOKS, ("HOOKS",), applicability=_HOOKS_APP, evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.ERROR), _detect_unresolved_hook_target, lambda e: f"Hook target `{dict((f.name, f.value) for f in e[0].fields).get('target')}` could not be resolved.")
FR_HK_002 = RuleSpec("FR-HK-002", "Permission query handler signature", SubjectKind.HOOK_TARGET, (RuleBranch("hooks-perm-query-sig", SourceDomain.HOOKS, ("HOOKS",), applicability=_HOOKS_APP, evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.ERROR), _detect_perm_query_sig, lambda e: "`permission_query_conditions` handler must accept `(user)` parameter.")
FR_HK_003 = RuleSpec("FR-HK-003", "Permission handler signature", SubjectKind.HOOK_TARGET, (RuleBranch("hooks-has-perm-sig", SourceDomain.HOOKS, ("HOOKS",), applicability=_HOOKS_APP, evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.ERROR), _detect_has_permission_sig, lambda e: "`has_permission` handler must accept `(doc, ptype, user)` parameters.")
FR_HK_004 = RuleSpec("FR-HK-004", "Document event handler signature", SubjectKind.HOOK_TARGET, (RuleBranch("hooks-doc-event-sig", SourceDomain.HOOKS, ("HOOKS",), applicability=_HOOKS_APP, evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.ERROR), _detect_doc_events_sig, lambda e: "`doc_events` handler must accept `(doc, method)` parameters.")
FR_HK_005 = RuleSpec("FR-HK-005", "Unknown document event", SubjectKind.HOOK_KEY, (RuleBranch("hooks-unknown-doc-event", SourceDomain.HOOKS, ("HOOKS",), applicability=_HOOKS_APP, evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.WARNING), _detect_unknown_doc_event, lambda e: f"Unknown document event '{dict((f.name, f.value) for f in e[0].fields).get('target')}' in `doc_events`.")
FR_HK_006 = RuleSpec("FR-HK-006", "Website or social hook signature", SubjectKind.HOOK_TARGET, (RuleBranch("hooks-website-sig", SourceDomain.HOOKS, ("HOOKS",), applicability=_HOOKS_APP, evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.ERROR), _detect_website_hook_sig, lambda e: "Website hook handler signature is missing required parameter(s).")
FR_HK_007 = RuleSpec("FR-HK-007", "Wrong override or mixin target", SubjectKind.HOOK_TARGET, (RuleBranch("hooks-override-kind", SourceDomain.HOOKS, ("HOOKS",), applicability=_HOOKS_APP, evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.ERROR), _detect_wrong_override_or_mixin, lambda e: f"Target `{dict((f.name, f.value) for f in e[0].fields).get('target')}` must be a class, not a function.")
FR_HK_008 = RuleSpec("FR-HK-008", "Conflicting app overrides across installed apps", SubjectKind.HOOK_KEY, (RuleBranch("hooks-conflicting-override", SourceDomain.HOOKS, ("HOOKS",), applicability=_HOOKS_APP, evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.WARNING), _detect_conflicting_app_overrides, lambda e: f"Multiple apps register `override_doctype_class` for '{dict((f.name, f.value) for f in e[0].fields).get('doctype')}'.")
FR_HK_009 = RuleSpec("FR-HK-009", "override_whitelisted_methods target is not whitelisted", SubjectKind.HOOK_TARGET, (RuleBranch("hooks-override-wl", SourceDomain.HOOKS, ("HOOKS",), applicability=_HOOKS_APP, evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.ERROR), _detect_override_wl_not_whitelisted, lambda e: f"Override target `{dict((f.name, f.value) for f in e[0].fields).get('target')}` must be decorated with `@frappe.whitelist()`.")
FR_HK_010 = RuleSpec("FR-HK-010", "Unrecognized hook name review", SubjectKind.HOOK_KEY, (RuleBranch("hooks-unrecognized-name", SourceDomain.HOOKS, ("HOOKS",), applicability=_HOOKS_APP, evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(False, DiagnosticSeverity.INFO), _detect_unrecognized_hook_name, lambda e: f"Unrecognized hook name '{dict((f.name, f.value) for f in e[0].fields).get('hook')}' in `hooks.py`.")
def _format_hk011_message(evidence: tuple[Any, ...]) -> str:
    fields = dict((f.name, f.value) for f in evidence[0].fields)
    target = str(fields.get("target") or "")
    if fields.get("reason") == "invalid_cron_expression":
        err = validate_cron(target).error or "Invalid cron expression."
        return f"Invalid cron expression '{target}': {err}"
    return f"Unknown `scheduler_events` frequency '{target}'."


FR_HK_011 = RuleSpec("FR-HK-011", "Unknown scheduler event frequency/cron", SubjectKind.HOOK_KEY, (RuleBranch("hooks-scheduler-freq", SourceDomain.HOOKS, ("HOOKS",), applicability=_HOOKS_APP, evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.ERROR), _detect_unknown_scheduler_event, _format_hk011_message)
FR_HK_012 = RuleSpec("FR-HK-012", "Deprecated hook or event", SubjectKind.HOOK_KEY, (RuleBranch("hooks-deprecated", SourceDomain.HOOKS, ("HOOKS",), applicability=_HOOKS_DEP_APP, evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.WARNING), _detect_deprecated_hook_or_event, lambda e: f"Hook '{dict((f.name, f.value) for f in e[0].fields).get('hook')}' is deprecated.")
FR_HK_013 = RuleSpec("FR-HK-013", "Missing hook asset path in owning app", SubjectKind.HOOK_TARGET, (RuleBranch("hooks-asset-path", SourceDomain.HOOKS, ("HOOKS",), applicability=_HOOKS_APP, evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.ERROR), _detect_missing_hook_asset, lambda e: f"Invalid or missing hook asset path '{dict((f.name, f.value) for f in e[0].fields).get('target')}'.")
FR_HK_014 = RuleSpec("FR-HK-014", "Dynamic/opaque hook expression could not be checked", SubjectKind.HOOK_KEY, (RuleBranch("hooks-opaque", SourceDomain.HOOKS, ("HOOKS",), applicability=_HOOKS_APP, evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(True, DiagnosticSeverity.INFO), _detect_opaque_hook_expr, lambda e: f"Dynamic/opaque expression in hook '{dict((f.name, f.value) for f in e[0].fields).get('hook')}' could not be statically evaluated.")
FR_HK_015 = RuleSpec("FR-HK-015", "Controller replacement policy review", SubjectKind.HOOK_KEY, (RuleBranch("hooks-replacement-policy", SourceDomain.HOOKS, ("HOOKS",), upstream_selectors=("override-doctype-class",), applicability=_HOOKS_APP, evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(False, DiagnosticSeverity.WARNING), _detect_controller_replacement_policy, lambda e: f"Consider `extend_doctype_class` mixin instead of replacing controller for '{dict((f.name, f.value) for f in e[0].fields).get('doctype')}' via `override_doctype_class`.")
FR_HK_016 = RuleSpec("FR-HK-016", "Controller lifecycle method naming review", SubjectKind.FUNCTION, (RuleBranch("python-lifecycle-typo", SourceDomain.PYTHON, ("PYTHON",), upstream_selectors=("frappe-after-save-controller-hook",), applicability=BranchApplicability(path=PathProfile.DOCTYPE_TREE), evidence_schema=GENERIC_REASON_SCHEMA),), RuleDefaultPolicy(False, DiagnosticSeverity.INFO), _detect_controller_lifecycle_typo, lambda e: f"Method `{dict((f.name, f.value) for f in e[0].fields).get('function')}()` is not a standard Frappe Document lifecycle hook.")

RULES: tuple[RuleSpec, ...] = (
    FR_HK_001, FR_HK_002, FR_HK_003, FR_HK_004, FR_HK_005, FR_HK_006, FR_HK_007, FR_HK_008,
    FR_HK_009, FR_HK_010, FR_HK_011, FR_HK_012, FR_HK_013, FR_HK_014, FR_HK_015, FR_HK_016,
)

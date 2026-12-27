"""Pure diagnostic rule runner, applicability selector, suppression filter, and deduplicator (C09)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import posixpath

from ..models import SourceLanguage
from .context import ValidationContext
from .facts import Capability
from .models import (
    BranchCoverage,
    BranchOutcome,
    BranchRef,
    BranchState,
    DiagnosticFinding,
    Evidence,
    FactStatus,
    FindingKey,
    IssueReason,
    PathProfile,
    RuleBranch,
    RuleSpec,
    SourceDomain,
    SourceRole,
    ValidationIssue,
    VersionProfile,
)
from .policy import PolicyStatus
from .registry import RuleRegistry
from ..spans import SourceMap, SourceMapError, SourceSpan
from .suppression import SuppressionIndex, build_suppression_index


class SelectionReason(StrEnum):
    """Closed branch selection disposition codes."""

    SELECTED = "selected"
    DOMAIN_MISMATCH = "domain_mismatch"
    MASTER_DISABLED = "master_disabled"
    SCOPE_DISABLED = "scope_disabled"
    RULE_DISABLED = "rule_disabled"
    PATH_EXCLUDED = "path_excluded"
    PATH_NOT_INCLUDED = "path_not_included"
    PATH_UNKNOWN = "path_unknown"
    ROLE_MISMATCH = "role_mismatch"
    ROLE_UNKNOWN = "role_unknown"
    POLICY_UNAVAILABLE = "policy_unavailable"


# ---------------------------------------------------------------------------
# Intrinsic domain, path-profile, and source-role applicability
# ---------------------------------------------------------------------------


def _source_domains_for_request(ctx: ValidationContext) -> frozenset[SourceDomain]:
    lang = ctx.source.language
    domains: set[SourceDomain] = {SourceDomain.SUPPORTED}
    if lang is SourceLanguage.PYTHON:
        domains.add(SourceDomain.PYTHON)
        path = ctx.request.rel_path or ctx.source.canonical_path
        if (
            ctx.request.source_role is SourceRole.HOOKS_FILE
            or (path is not None and posixpath.basename(path.replace("\\", "/")) == "hooks.py")
        ):
            domains.add(SourceDomain.HOOKS)
    elif lang is SourceLanguage.JAVASCRIPT:
        domains.add(SourceDomain.JAVASCRIPT)
    elif lang is SourceLanguage.JSON:
        domains.add(SourceDomain.JSON)
        domains.add(SourceDomain.EMBEDDED_JS)
    elif lang is SourceLanguage.PATCHES:
        domains.add(SourceDomain.PATCHES)
    return frozenset(domains)


def evaluate_path_profile(
    profile: PathProfile, rel_path: str | None
) -> tuple[bool | None, SelectionReason]:
    """Evaluate an intrinsic :class:`PathProfile` against a normalized relative path.

    Returns ``(True, SELECTED)``, ``(False, PATH_EXCLUDED|PATH_NOT_INCLUDED)``,
    or ``(None, PATH_UNKNOWN)``.
    """
    if profile is PathProfile.ALL:
        return True, SelectionReason.SELECTED
    if not rel_path:
        return None, SelectionReason.PATH_UNKNOWN

    norm = rel_path.replace("\\", "/").lstrip("/")
    segs = [s for s in norm.split("/") if s]
    if not segs:
        return None, SelectionReason.PATH_UNKNOWN
    basename = segs[-1]
    ancestors = segs[:-1]

    if profile is PathProfile.NOT_TEST:
        if basename.startswith("test_") and basename.endswith(".py"):
            return False, SelectionReason.PATH_EXCLUDED
        return True, SelectionReason.SELECTED

    if profile is PathProfile.DOCTYPE_TREE:
        if "doctype" in ancestors:
            return True, SelectionReason.SELECTED
        return False, SelectionReason.PATH_NOT_INCLUDED

    if profile is PathProfile.NOT_PATCH_DEMO:
        if "patches" in ancestors or "demo" in ancestors:
            return False, SelectionReason.PATH_EXCLUDED
        return True, SelectionReason.SELECTED

    if profile is PathProfile.TEST_OR_HELPER:
        if (basename.startswith("test_") and basename.endswith(".py")) or (
            len(segs) >= 3 and segs[-3:] == ["frappe", "tests", "ui_test_helpers.py"]
        ):
            return True, SelectionReason.SELECTED
        return False, SelectionReason.PATH_NOT_INCLUDED

    if profile is PathProfile.HOOKS_FILE:
        if basename == "hooks.py":
            return True, SelectionReason.SELECTED
        return False, SelectionReason.PATH_NOT_INCLUDED

    if profile is PathProfile.REPORT_PYTHON:
        if "regional" in ancestors or any(s.startswith("test_") for s in segs):
            return False, SelectionReason.PATH_EXCLUDED
        if "report" in ancestors or basename == "report.py":
            return True, SelectionReason.SELECTED
        return False, SelectionReason.PATH_NOT_INCLUDED

    if profile is PathProfile.REPORT_JS:
        if "report" in ancestors:
            return True, SelectionReason.SELECTED
        return False, SelectionReason.PATH_NOT_INCLUDED

    return True, SelectionReason.SELECTED


def _check_role(required: SourceRole, actual: SourceRole) -> tuple[bool | None, SelectionReason]:
    if required is SourceRole.ANY:
        return True, SelectionReason.SELECTED
    if required is SourceRole.ELIGIBLE_EMBEDDED_UNIT:
        # JSON sources may carry embedded units discovered by the EMBEDDED_JS fact provider.
        return True, SelectionReason.SELECTED
    if actual is required:
        return True, SelectionReason.SELECTED
    if actual is SourceRole.ANY:
        # Role not specifically classified: let the detector inspect facts where applicable.
        return True, SelectionReason.SELECTED
    return False, SelectionReason.ROLE_MISMATCH


def _validate_evidence(
    ev: Evidence,
    branch: RuleBranch,
    smap: SourceMap | None,
) -> str | None:
    """Validate detector evidence against branch schema and SourceMap bounds."""
    try:
        branch.evidence_schema.validate_fields(ev.fields)
    except ValueError as exc:
        return str(exc)
    if smap is not None:
        text_len = len(smap.text)
        for label, span in (
            ("subject_span", ev.subject_span),
            ("primary_span", ev.primary_span),
            ("suppression_span", ev.suppression_span),
        ):
            if span.end > text_len:
                return f"{label} {span} exceeds source length {text_len}"
            try:
                smap.span(span.start, span.end)
            except SourceMapError as exc:
                return f"Invalid {label}: {exc}"
    return None


def _line_1based(smap: SourceMap | None, span: SourceSpan) -> int:
    if smap is None:
        return 1
    try:
        line_0, _ = smap.to_position(span.start)
        return line_0 + 1
    except SourceMapError:
        return 1


def _build_suppression_index_lazy(
    ctx: ValidationContext, registry: RuleRegistry
) -> SuppressionIndex | None:
    smap_res = ctx.fact(Capability.SOURCE_MAP)
    if smap_res.value is None:
        return None
    comments_res = ctx.fact(Capability.COMMENTS)
    if comments_res.status is FactStatus.UNAVAILABLE or comments_res.value is None:
        return None
    return build_suppression_index(
        ctx.source.text,
        ctx.source.language,
        comments_res.value,
        smap_res.value,
        known_rule_ids=registry.configurable_rule_ids(),
        known_upstream_ids=registry.all_upstream_selectors(),
    )


def run_rules(
    ctx: ValidationContext,
    registry: RuleRegistry,
) -> tuple[
    tuple[DiagnosticFinding, ...],
    tuple[BranchCoverage, ...],
    tuple[ValidationIssue, ...],
]:
    """Execute all eligible rules in deterministic order, applying suppression and deduplication."""
    domains = _source_domains_for_request(ctx)
    rel_path = ctx.request.rel_path or ctx.source.canonical_path
    smap_res = ctx.fact(Capability.SOURCE_MAP)
    smap: SourceMap | None = smap_res.value
    sup_index: SuppressionIndex | None = None
    sup_index_loaded = False

    findings: list[DiagnosticFinding] = []
    branch_coverages: list[BranchCoverage] = []
    all_issues: list[ValidationIssue] = []

    if ctx.request.policy_status is not PolicyStatus.VALID:
        for p_issue in ctx.request.policy_issues:
            all_issues.append(
                ValidationIssue(
                    reason=IssueReason.CONTEXT_FAILED,
                    message=p_issue.message,
                    detail_code=p_issue.code.value,
                )
            )

    for rule in registry.all_rules():
        ctx.check_cancelled()
        rule_pol = ctx.policy.rules.get(rule.id)

        # Group surviving evidence by canonical FindingKey across all branches of this rule.
        grouped_evidence: dict[FindingKey, list[tuple[Evidence, RuleBranch]]] = {}

        for branch in rule.branches:
            ctx.check_cancelled()
            bref = BranchRef(rule.id, branch.key)

            # 1. Domain check
            if branch.domain not in domains:
                branch_coverages.append(BranchCoverage(ref=bref, state=BranchState.NOT_APPLICABLE))
                continue

            # 2. Master / Scope / Rule enablement gates
            if not ctx.policy.master_enabled:
                branch_coverages.append(BranchCoverage(ref=bref, state=BranchState.DISABLED))
                continue

            if not rule.mandatory:
                if ctx.request.policy_status is not PolicyStatus.VALID:
                    issue = ValidationIssue(
                        reason=IssueReason.CONTEXT_FAILED,
                        message="Diagnostic policy is invalid or unavailable",
                        branch=bref,
                    )
                    branch_coverages.append(
                        BranchCoverage(ref=bref, state=BranchState.UNAVAILABLE, issues=(issue,))
                    )
                    all_issues.append(issue)
                    continue
                if rule_pol is not None and not rule_pol.enabled:
                    branch_coverages.append(BranchCoverage(ref=bref, state=BranchState.DISABLED))
                    continue

            # 3. Intrinsic path profile check
            path_ok, _ = evaluate_path_profile(branch.applicability.path, rel_path)
            if path_ok is False:
                branch_coverages.append(BranchCoverage(ref=bref, state=BranchState.NOT_APPLICABLE))
                continue
            if path_ok is None:
                issue = ValidationIssue(
                    reason=IssueReason.APPLICABILITY_UNKNOWN,
                    message=f"Path context required for profile {branch.applicability.path.value!r}",
                    branch=bref,
                )
                branch_coverages.append(
                    BranchCoverage(ref=bref, state=BranchState.UNKNOWN_APPLICABILITY, issues=(issue,))
                )
                all_issues.append(issue)
                continue

            # 4. Source role check
            role_ok, _ = _check_role(branch.applicability.role, ctx.request.source_role)
            if role_ok is False:
                branch_coverages.append(BranchCoverage(ref=bref, state=BranchState.NOT_APPLICABLE))
                continue

            # 4b. Version qualification check (withhold version-specific rules when version is clamped/unknown;
            #     known older majors like v14 may still evaluate per-entry deprecations via applies_to_version).
            if branch.applicability.version is not VersionProfile.ANY and getattr(ctx.registry, "clamped", False):
                req_ver_str = getattr(ctx.registry, "requested_version", None)
                allow_older_dep = False
                if branch.applicability.version is VersionProfile.DEPRECATION and req_ver_str:
                    from ..registry.types import parse_frappe_version

                    parsed_req = parse_frappe_version(req_ver_str)
                    supported = getattr(ctx.registry, "supported_majors", ()) or ()
                    if parsed_req is not None and not parsed_req.is_develop and supported and parsed_req.major < min(supported):
                        allow_older_dep = True
                if not allow_older_dep:
                    issue = ValidationIssue(
                        reason=IssueReason.APPLICABILITY_UNKNOWN,
                        message=f"Target Frappe version is unqualified (clamped); withholding {branch.applicability.version.value} check",
                        branch=bref,
                    )
                    branch_coverages.append(
                        BranchCoverage(ref=bref, state=BranchState.UNAVAILABLE, issues=(issue,))
                    )
                    all_issues.append(issue)
                    continue

            # 5. Execute detector
            if rule.detector is None:
                branch_coverages.append(BranchCoverage(ref=bref, state=BranchState.NOT_APPLICABLE))
                continue

            try:
                outcome: BranchOutcome = rule.detector(ctx, branch)
            except Exception as exc:
                from .context import ValidationCancelled

                if isinstance(exc, ValidationCancelled):
                    raise
                issue = ValidationIssue(
                    reason=IssueReason.RULE_FAILED,
                    message=f"Rule {rule.id}/{branch.key} raised an internal error",
                    branch=bref,
                )
                branch_coverages.append(
                    BranchCoverage(ref=bref, state=BranchState.FAILED, issues=(issue,))
                )
                all_issues.append(issue)
                continue

            # 6. Validate evidence contract
            branch_issues = list(outcome.issues)
            valid_evidence: list[Evidence] = []
            invalid_found = False
            for ev in outcome.evidence:
                err = _validate_evidence(ev, branch, smap)
                if err is not None:
                    invalid_found = True
                    branch_issues.append(
                        ValidationIssue(
                            reason=IssueReason.INVALID_RULE_OUTPUT,
                            message=f"Invalid evidence from {rule.id}/{branch.key}: {err}",
                            branch=bref,
                        )
                    )
                else:
                    valid_evidence.append(ev)

            if invalid_found:
                all_issues.extend(branch_issues)
                branch_coverages.append(
                    BranchCoverage(
                        ref=bref,
                        state=BranchState.FAILED,
                        evaluated_candidates=outcome.evaluated_candidates,
                        indeterminate_candidates=outcome.indeterminate_candidates,
                        raw_matches=len(outcome.evidence),
                        surviving_matches=0,
                        issues=tuple(branch_issues),
                    )
                )
                continue

            # 7. Filter upstream nosemgrep inline suppressions per branch evidence
            surviving_branch_ev: list[Evidence] = []
            if valid_evidence and not rule.mandatory:
                if not sup_index_loaded:
                    sup_index = _build_suppression_index_lazy(ctx, registry)
                    sup_index_loaded = True
                for ev in valid_evidence:
                    if (
                        sup_index is not None
                        and branch.upstream_selectors
                        and sup_index.is_upstream_suppressed(
                            branch.upstream_selectors,
                            _line_1based(smap, ev.suppression_span),
                        )
                    ):
                        continue
                    surviving_branch_ev.append(ev)
            else:
                surviving_branch_ev = valid_evidence

            # Accumulate into canonical FindingKey groups for this rule
            for ev in surviving_branch_ev:
                fkey = FindingKey(
                    rule_id=rule.id,
                    source=ctx.source_identity,
                    subject_span=ev.subject_span,
                    discriminator=ev.discriminator,
                )
                grouped_evidence.setdefault(fkey, []).append((ev, branch))

            all_issues.extend(branch_issues)
            branch_coverages.append(
                BranchCoverage(
                    ref=bref,
                    state=outcome.state,
                    evaluated_candidates=outcome.evaluated_candidates,
                    indeterminate_candidates=outcome.indeterminate_candidates,
                    raw_matches=len(outcome.evidence),
                    surviving_matches=len(surviving_branch_ev),
                    issues=tuple(branch_issues),
                )
            )

        # 8. Deduplicate, apply canonical & scoped suppressions, and build DiagnosticFindings
        severity = (
            rule_pol.severity if rule_pol is not None else rule.default_policy.severity
        )
        for fkey, ev_pairs in grouped_evidence.items():
            # Deduplicate identical Evidence records preserving deterministic order
            unique_evs: list[Evidence] = []
            seen_ev: set[Evidence] = set()
            for ev, _ in ev_pairs:
                if ev not in seen_ev:
                    seen_ev.add(ev)
                    unique_evs.append(ev)

            if not rule.mandatory:
                if not sup_index_loaded:
                    sup_index = _build_suppression_index_lazy(ctx, registry)
                    sup_index_loaded = True
                anchor_lines = {_line_1based(smap, fkey.subject_span)}
                for ev in unique_evs:
                    anchor_lines.add(_line_1based(smap, ev.suppression_span))

                # Canonical inline suppression removes entire group
                if sup_index is not None and sup_index.is_canonically_suppressed(rule.id, anchor_lines):
                    continue
                # Scoped policy suppression removes entire group
                if rule_pol is not None and rule_pol.suppressed:
                    continue
                # Pathless snippet with path-dependent suppression: withhold uncertain evidence
                if rule_pol is not None and rule_pol.suppression_unknown:
                    all_issues.append(
                        ValidationIssue(
                            reason=IssueReason.SUPPRESSION_UNAVAILABLE,
                            message="Scoped suppression cannot be resolved without verified source path",
                            branch=unique_evs[0].branch,
                        )
                    )
                    continue

            ev_tuple = tuple(unique_evs)
            primary_span = ev_tuple[0].primary_span
            related = tuple(loc for ev in ev_tuple for loc in ev.related)
            message = (
                rule.format_message(ev_tuple)
                if rule.format_message is not None
                else rule.title
            )
            findings.append(
                DiagnosticFinding(
                    key=fkey,
                    primary_span=primary_span,
                    severity=severity,
                    message=message,
                    evidence=ev_tuple,
                    related=related,
                )
            )

    findings.sort(
        key=lambda f: (
            f.primary_span.start,
            f.primary_span.end,
            f.rule_id,
            f.key.discriminator,
        )
    )
    return tuple(findings), tuple(branch_coverages), tuple(all_issues)

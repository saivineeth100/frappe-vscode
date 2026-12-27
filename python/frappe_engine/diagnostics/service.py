"""Headless, strictly read-only ValidationService (component C08).

Sole validation entry point shared by LSP (C11), MCP (C14), and CI (C27).
Captures an immutable :class:`ValidationContext`, collects request-local
dependency observations via ``C04``, executes eligible rules via ``C09``,
and returns a transport-neutral :class:`DiagnosticResult`. Never writes
to SQLite or mutates workspace state.
"""

from __future__ import annotations

import hashlib
import json

from ..dependency_tracking import collect_observations
from ..registry import DEFAULT_REGISTRY
from .context import (
    CancellationToken,
    ValidationCancelled,
    ValidationContext,
    ValidationRequest,
)
from .facts import FactStore
from .models import (
    BranchState,
    CapturedContextIdentity,
    CapturedSourceIdentity,
    CoverageInfo,
    DiagnosticResult,
    IssueReason,
    ValidationIssue,
    ValidationStatus,
)
from .policy import PolicyStatus, resolve_source_policy
from .registry import RuleRegistry
from .runner import run_rules

PARSER_DIGEST = "parso-0.8.7+tree-sitter-js-0.25.0+json-v1+patches-v1"


def compute_registry_digest(api_registry: object, rule_registry: RuleRegistry) -> str:
    """Compute a cache-safe digest covering API version, semantic registry, and rule metadata.

    Ensures durable SQLite diagnostic cache slots auto-invalidate whenever
    rules, default policies, branch applicability, or versioned registry tables change.
    """
    resolved_major = getattr(api_registry, "resolved_major", "unknown")
    api_sem = getattr(api_registry, "semantic_digest", "")
    rules_meta = [
        {
            "id": r.id,
            "enabled": r.default_policy.enabled,
            "severity": r.default_policy.severity.value,
            "branches": [
                {
                    "key": b.key,
                    "domain": b.domain.value,
                    "path": b.applicability.path.value,
                    "role": b.applicability.role.value,
                    "version": b.applicability.version.value,
                }
                for b in r.branches
            ],
        }
        for r in sorted(rule_registry.all_rules(), key=lambda spec: spec.id)
    ]
    payload = json.dumps({"api": api_sem, "rules": rules_meta}, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]
    return f"frappe-v{resolved_major}:{digest}"


class ValidationService:
    """Headless read-only diagnostic validation service."""

    def __init__(self, registry: RuleRegistry | None = None) -> None:
        self._registry = registry if registry is not None else RuleRegistry.discover_builtin_rules()

    @property
    def rule_registry(self) -> RuleRegistry:
        return self._registry

    def validate(
        self,
        request: ValidationRequest,
        cancellation: CancellationToken | None = None,
    ) -> DiagnosticResult:
        """Validate one captured :class:`ValidationRequest` without side effects."""
        token = cancellation if cancellation is not None else CancellationToken()
        src = request.source
        api_registry = request.registry or DEFAULT_REGISTRY

        source_identity = CapturedSourceIdentity(
            canonical_path=src.canonical_path,
            origin=src.origin,
            language=src.language,
            role=request.source_role,
            text_digest=src.revision.text_digest,
            revision=src.revision,
            engine_epoch=request.engine_epoch,
            source_generation=src.source_generation,
        )

        effective_policy = resolve_source_policy(
            self._registry.default_policies(),
            request.host_config,
            app_name=request.app_name,
            app_repo_policy=request.app_repo_policy,
            site_name=request.site_name,
            rel_path=request.rel_path,
        )

        context_identity = CapturedContextIdentity(
            engine_epoch=request.engine_epoch,
            capture_seq=request.capture_seq,
            bench_identity=request.bench_identity,
            scope_kind=request.scope_kind,
            site_name=request.site_name,
            registry_digest=compute_registry_digest(api_registry, self._registry),
            parser_digest=PARSER_DIGEST,
            policy_digest=effective_policy.policy_digest,
            authorization_digest=request.authorization_digest,
        )

        if token.is_cancelled:
            return DiagnosticResult(
                status=ValidationStatus.CANCELLED,
                source=source_identity,
                context=context_identity,
                findings=(),
                issues=(ValidationIssue(IssueReason.CANCELLED, "Validation cancelled before start"),),
                dependencies=(),
                coverage=CoverageInfo(),
            )

        facts = FactStore(src, registry=api_registry, py_version=request.py_version)
        ctx = ValidationContext(
            request=request,
            source_identity=source_identity,
            context_identity=context_identity,
            policy=effective_policy,
            facts=facts,
            registry=api_registry,
            cancellation=token,
        )

        with collect_observations() as observed:
            try:
                findings, branch_coverages, issues = run_rules(ctx, self._registry)
            except ValidationCancelled:
                return DiagnosticResult(
                    status=ValidationStatus.CANCELLED,
                    source=source_identity,
                    context=context_identity,
                    findings=(),
                    issues=(ValidationIssue(IssueReason.CANCELLED, "Validation cancelled"),),
                    dependencies=tuple(observed.values()),
                    coverage=CoverageInfo(),
                )

        incomplete_states = (
            BranchState.PARTIAL,
            BranchState.UNAVAILABLE,
            BranchState.FAILED,
            BranchState.UNKNOWN_APPLICABILITY,
        )
        has_incomplete = (
            request.policy_status is not PolicyStatus.VALID
            or any(b.state in incomplete_states for b in branch_coverages)
            or any(
                i.reason
                in (
                    IssueReason.INCOMPLETE_ANALYSIS,
                    IssueReason.CAPABILITY_UNAVAILABLE,
                    IssueReason.APPLICABILITY_UNKNOWN,
                    IssueReason.SUPPRESSION_UNAVAILABLE,
                    IssueReason.RULE_FAILED,
                    IssueReason.INVALID_RULE_OUTPUT,
                    IssueReason.CONTEXT_FAILED,
                )
                for i in issues
            )
        )
        status = ValidationStatus.PARTIAL if has_incomplete else ValidationStatus.COMPLETE

        return DiagnosticResult(
            status=status,
            source=source_identity,
            context=context_identity,
            findings=findings,
            issues=issues,
            dependencies=tuple(observed.values()),
            coverage=CoverageInfo(branches=branch_coverages),
        )

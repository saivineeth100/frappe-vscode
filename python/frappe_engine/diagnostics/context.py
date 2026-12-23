"""Immutable per-request ValidationRequest, ValidationContext, and CancellationToken (C08)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import threading
from typing import Any, Literal

from ..models import AnalysisSource
from ..registry import DEFAULT_REGISTRY, VersionedRegistry
from .facts import Capability, FactStore
from .models import (
    CapturedContextIdentity,
    CapturedSourceIdentity,
    FactResult,
    SourceRole,
)
from .policy import (
    EffectiveSourcePolicy,
    HostDiagnosticConfig,
    PolicyIssue,
    PolicyStatus,
    ScopePolicy,
)


class CoreFrameworkApp(StrEnum):
    """Framework core apps that qualify for ``FR-SYS-002`` core-file advisories."""

    FRAPPE = "frappe"
    ERPNEXT = "erpnext"


class NonCustomBenchApp(StrEnum):
    """Apps excluded from counting as a custom app for ``FR-SYS-002``."""

    FRAPPE = "frappe"
    ERPNEXT = "erpnext"
    HRMS = "hrms"


_CORE_FRAMEWORK_APPS = frozenset(CoreFrameworkApp)
_NON_CUSTOM_BENCH_APPS = frozenset(NonCustomBenchApp)


class ValidationCancelled(Exception):
    """Raised cooperatively when a validation request's :class:`CancellationToken` is triggered."""


class CancellationToken:
    """Thread-safe cooperative cancellation token checked between rules and fact lookups."""

    __slots__ = ("_event",)

    def __init__(self) -> None:
        self._event = threading.Event()

    @property
    def is_cancelled(self) -> bool:
        return self._event.is_set()

    def cancel(self) -> None:
        self._event.set()

    def raise_if_cancelled(self) -> None:
        if self._event.is_set():
            raise ValidationCancelled("Validation request was cancelled")


@dataclass(frozen=True, slots=True)
class ValidationRequest:
    """Headless input envelope passed to :meth:`ValidationService.validate`."""

    source: AnalysisSource
    app_name: str | None = None
    app_root: str | None = None
    rel_path: str | None = None
    site_name: str | None = None
    bench_identity: str = ""
    scope_kind: Literal["bench", "site"] = "bench"
    engine_epoch: int = 0
    capture_seq: int = 0
    source_role: SourceRole = SourceRole.ANY
    host_config: HostDiagnosticConfig | None = None
    app_repo_policy: ScopePolicy | None = None
    policy_status: PolicyStatus = PolicyStatus.VALID
    policy_issues: tuple[PolicyIssue, ...] = ()
    installed_apps: tuple[str, ...] | None = None
    all_bench_apps: tuple[str, ...] | None = None
    registry: VersionedRegistry | None = None
    py_version: tuple[int, int] = (3, 12)
    lookup: Any | None = None
    authorization_digest: str = ""


class ValidationContext:
    """Immutable per-request context passed to pure diagnostic rule detectors.

    Holds memoized :class:`FactStore`, effective :class:`EffectiveSourcePolicy`,
    read-only semantic lookup port, and cooperative cancellation token.
    Never performs SQLite writes or disk mutations.
    """

    __slots__ = (
        "request",
        "source",
        "source_identity",
        "context_identity",
        "policy",
        "facts",
        "lookup",
        "registry",
        "cancellation",
    )

    def __init__(
        self,
        *,
        request: ValidationRequest,
        source_identity: CapturedSourceIdentity,
        context_identity: CapturedContextIdentity,
        policy: EffectiveSourcePolicy,
        facts: FactStore,
        registry: VersionedRegistry,
        cancellation: CancellationToken,
    ) -> None:
        self.request = request
        self.source = request.source
        self.source_identity = source_identity
        self.context_identity = context_identity
        self.policy = policy
        self.facts = facts
        self.lookup = request.lookup
        self.registry = registry
        self.cancellation = cancellation

    def fact(self, capability: Capability) -> FactResult[Any]:
        """Return memoized request-local fact for *capability*, checking cancellation first."""
        self.cancellation.raise_if_cancelled()
        return self.facts.get(capability)

    def check_cancelled(self) -> None:
        """Raise :class:`ValidationCancelled` if cancellation has been requested."""
        self.cancellation.raise_if_cancelled()

    def is_core_app_with_custom_apps(self) -> bool | None:
        """Return whether the analyzed source is in a core framework app alongside custom apps.

        Returns ``True`` if ``app_name`` is ``frappe`` or ``erpnext`` and at least one
        non-core custom app (excluding ``frappe``, ``erpnext``, ``hrms``) is present;
        ``False`` when proven otherwise; ``None`` when the bench app catalogue is unknown.
        """
        app_name = self.request.app_name
        if not app_name or app_name not in _CORE_FRAMEWORK_APPS:
            return False
        if self.request.source.origin == "snippet" and self.request.source.canonical_path is None:
            return False
        if self.request.all_bench_apps is None:
            return None
        return any(a not in _NON_CUSTOM_BENCH_APPS for a in self.request.all_bench_apps)

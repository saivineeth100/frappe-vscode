"""OCP Quick-Action Provider Registry with strict 3-action Fix All certification (C10)."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from enum import StrEnum
import importlib
import pkgutil
from types import ModuleType
from typing import Any

from ...models import AnalysisSource
from ..models import DiagnosticFinding
from ...spans import SourceMap
from .edits import ActionPlan, ActionRisk


class CertifiedFixAllActionId(StrEnum):
    """Exact 3 behavior-preserving local actions certified for Manual Fix All."""

    REPLACE_COMPATIBLE_API = "frappe.fix.replace-compatible-api"
    REPLACE_COMPATIBLE_HOOK = "frappe.fix.replace-compatible-hook"
    RENAME_KEYWORD = "frappe.fix.rename-keyword"


class _InternalFixModule(StrEnum):
    """Non-provider internal modules skipped during OCP provider discovery."""

    EDITS = "edits"
    PLANNER = "planner"
    REGISTRY = "registry"


FIX_ALL_CERTIFIED_IDS = frozenset(CertifiedFixAllActionId)
_INTERNAL_MODULES = frozenset(_InternalFixModule)


class DuplicateActionError(ValueError):
    """Raised when two quick-action providers register the same ``frappe.fix.*`` ID."""


@dataclass(frozen=True, slots=True)
class FixContext:
    """Immutable per-finding input passed to quick-action planners (zero disk I/O)."""

    finding: DiagnosticFinding
    source: AnalysisSource
    source_map: SourceMap
    editor_version: int | None = None
    app_name: str | None = None
    rel_path: str | None = None
    site_name: str | None = None
    candidate_choice: str | None = None
    lookup: Any | None = None

    @property
    def file_path(self) -> str:
        return self.source.canonical_path or "<memory>"

    @property
    def evidence_fields(self) -> dict[str, Any]:
        if not self.finding.evidence:
            return {}
        return {ef.name: ef.value for ef in self.finding.evidence[0].fields}


@dataclass(frozen=True, slots=True)
class FixProviderSpec:
    """Declarative specification for one ``frappe.fix.*`` quick-action provider."""

    action_id: str
    title: str
    risk: ActionRisk
    rule_ids: tuple[str, ...]
    fix_all_eligible: bool = False
    planner: Callable[[FixContext], ActionPlan | None] | None = None

    def __post_init__(self) -> None:
        if not self.action_id.startswith("frappe.fix."):
            raise ValueError(f"Action ID must start with 'frappe.fix.': {self.action_id!r}")
        if self.fix_all_eligible and self.action_id not in FIX_ALL_CERTIFIED_IDS:
            raise ValueError(
                f"Only the 3 certified actions may set fix_all_eligible=True, got {self.action_id!r}"
            )


class FixRegistry:
    """OCP registry discovering all ``frappe.fix.*`` provider modules."""

    def __init__(self) -> None:
        self._providers: dict[str, FixProviderSpec] = {}
        self._by_rule: dict[str, list[FixProviderSpec]] = {}
        self._shared: list[FixProviderSpec] = []

    def register(self, spec: FixProviderSpec) -> None:
        if spec.action_id in self._providers:
            raise DuplicateActionError(f"Duplicate quick-action ID: {spec.action_id!r}")
        self._providers[spec.action_id] = spec
        if not spec.rule_ids or "*" in spec.rule_ids:
            self._shared.append(spec)
        else:
            for rid in spec.rule_ids:
                self._by_rule.setdefault(rid, []).append(spec)

    def register_many(self, specs: Iterable[FixProviderSpec]) -> None:
        for spec in specs:
            self.register(spec)

    def register_module(self, module: ModuleType) -> None:
        providers = getattr(module, "PROVIDERS", None)
        if providers is not None:
            self.register_many(providers)

    @classmethod
    def discover_builtin_providers(
        cls, package_name: str = "frappe_engine.diagnostics.fixes"
    ) -> "FixRegistry":
        registry = cls()
        pkg = importlib.import_module(package_name)
        pkg_path = getattr(pkg, "__path__", None)
        if pkg_path is None:
            return registry
        for mod_info in sorted(pkgutil.iter_modules(pkg_path), key=lambda m: m.name):
            if mod_info.name.startswith("_") or mod_info.name in _INTERNAL_MODULES:
                continue
            module = importlib.import_module(f"{package_name}.{mod_info.name}")
            registry.register_module(module)
        return registry

    def get(self, action_id: str) -> FixProviderSpec | None:
        return self._providers.get(action_id)

    def all_providers(self) -> tuple[FixProviderSpec, ...]:
        return tuple(self._providers[aid] for aid in sorted(self._providers))

    def providers_for_rule(self, rule_id: str) -> tuple[FixProviderSpec, ...]:
        specific = self._by_rule.get(rule_id, [])
        return tuple(specific) + tuple(self._shared)

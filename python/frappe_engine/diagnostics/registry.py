"""OCP diagnostic rule registry with automatic category module discovery (component C09).

Each rule category lives in ``python/frappe_engine/diagnostics/rules/<category>.py``
and exports ``RULES: tuple[RuleSpec, ...]`` (or a ``register(registry)`` hook).
Adding a new category never requires editing central rule lists.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
import importlib
import pkgutil
from types import MappingProxyType, ModuleType

from .models import RuleDefaultPolicy, RuleSpec
from .policy import MANDATORY_RULE_ID


class DuplicateRuleError(ValueError):
    """Raised when two rule specifications claim the same canonical rule ID."""


class RuleRegistry:
    """Immutable-snapshot-friendly registry of canonical ``FR-*`` rule specifications."""

    def __init__(self) -> None:
        self._rules: dict[str, RuleSpec] = {}

    def register(self, spec: RuleSpec) -> None:
        """Register one :class:`RuleSpec`, rejecting duplicate rule IDs or branch keys."""
        if spec.id in self._rules:
            raise DuplicateRuleError(f"Duplicate diagnostic rule ID: {spec.id!r}")
        branch_keys = [b.key for b in spec.branches]
        if len(branch_keys) != len(set(branch_keys)):
            raise ValueError(f"Rule {spec.id!r} contains duplicate branch keys: {branch_keys}")
        self._rules[spec.id] = spec

    def register_many(self, specs: Iterable[RuleSpec]) -> None:
        """Register an iterable of rule specifications."""
        for spec in specs:
            self.register(spec)

    def register_module(self, module: ModuleType) -> None:
        """Register rules from an OCP category module exporting ``RULES`` or ``register``."""
        register_fn = getattr(module, "register", None)
        if callable(register_fn):
            register_fn(self)
            return
        rules = getattr(module, "RULES", None)
        if rules is not None:
            self.register_many(rules)

    @classmethod
    def discover_builtin_rules(
        cls, package_name: str = "frappe_engine.diagnostics.rules"
    ) -> "RuleRegistry":
        """Discover and register all category modules under *package_name*."""
        registry = cls()
        pkg = importlib.import_module(package_name)
        pkg_path = getattr(pkg, "__path__", None)
        if pkg_path is None:
            return registry
        for mod_info in sorted(pkgutil.iter_modules(pkg_path), key=lambda m: m.name):
            if mod_info.name.startswith("_"):
                continue
            module = importlib.import_module(f"{package_name}.{mod_info.name}")
            registry.register_module(module)
        return registry

    def get(self, rule_id: str) -> RuleSpec | None:
        """Look up a registered rule by canonical ID."""
        return self._rules.get(rule_id)

    def all_rules(self) -> tuple[RuleSpec, ...]:
        """Return all registered rules in deterministic sorted canonical ID order."""
        return tuple(self._rules[rid] for rid in sorted(self._rules))

    def default_policies(self) -> Mapping[str, RuleDefaultPolicy]:
        """Return an immutable mapping of canonical rule ID -> default policy."""
        return MappingProxyType({rid: spec.default_policy for rid, spec in sorted(self._rules.items())})

    def configurable_rule_ids(self) -> frozenset[str]:
        """Return all configurable canonical rule IDs (excluding mandatory FR-SYS-001)."""
        return frozenset(
            rid for rid, spec in self._rules.items() if not spec.mandatory and rid != MANDATORY_RULE_ID
        )

    def all_upstream_selectors(self) -> frozenset[str]:
        """Return the union of all upstream Semgrep selectors declared across branches."""
        selectors: set[str] = set()
        for spec in self._rules.values():
            for branch in spec.branches:
                selectors.update(branch.upstream_selectors)
        return frozenset(selectors)

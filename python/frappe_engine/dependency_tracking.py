"""Pure, zero-I/O dependency tracking and DependencyStore protocol (component C04).

This module is a strict leaf layer with zero SQLite, storage, parser, or
diagnostics imports. It owns:

1. Request-local ``ContextVar`` dependency collection for both the legacy
   editor/snapshot invalidation path (``depend_on``, ``collect_inputs``,
   ``input_signature``) and the typed observation pipeline
   (``DependencyKind``, ``DependencyObservation``, ``collect_observations``,
   ``record_observation``).
2. The pure :class:`DependencyStore` ``Protocol`` implemented by
   ``SqliteDependencyStore`` in ``C05`` (Plan 03-B), keeping dependency
   direction strictly ``C05 -> C04``.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from enum import Enum
import json
import os.path
from typing import Any, Literal, Protocol, runtime_checkable

# ---------------------------------------------------------------------------
# Lean 6-kind typed dependency contracts & DependencyStore Protocol (C04)
# ---------------------------------------------------------------------------


class DependencyKind(str, Enum):
    """Closed 6-kind dependency taxonomy shared by C04/C05 invalidation."""

    FILE = "file"
    DOCTYPE = "doctype"
    SYMBOL = "symbol"
    HOOK = "hook"
    PATCH = "patch"
    POLICY = "policy"


ObservationState = Literal["present", "absent", "unknown"]
ObservationStability = Literal["stable", "volatile"]

_VALID_STATES = frozenset({"present", "absent", "unknown"})
_VALID_STABILITIES = frozenset({"stable", "volatile"})


class ConflictingObservationError(ValueError):
    """Raised when one capture observes contradictory values for the same key."""


@dataclass(frozen=True, slots=True)
class DependencyObservation:
    """Immutable record of a single lookup observation during analysis.

    ``state`` distinguishes proven presence (``present``), proven absence in a
    complete scope (``absent``), and incomplete/dynamic uncertainty
    (``unknown``). ``partition`` isolates bench-wide vs site-scoped lookups.
    """

    kind: DependencyKind
    key: str
    state: ObservationState
    signature: str | None = None
    stability: ObservationStability = "stable"
    partition: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.kind, DependencyKind):
            raise ValueError(f"kind must be DependencyKind, got {type(self.kind).__name__}")
        if not isinstance(self.key, str):
            raise ValueError(f"key must be str, got {type(self.key).__name__}")
        if self.state not in _VALID_STATES:
            raise ValueError(f"Invalid observation state: {self.state!r}")
        if self.stability not in _VALID_STABILITIES:
            raise ValueError(f"Invalid observation stability: {self.stability!r}")
        if self.signature is not None and not isinstance(self.signature, str):
            raise ValueError(f"signature must be str | None, got {type(self.signature).__name__}")
        if not isinstance(self.partition, str):
            raise ValueError(f"partition must be str, got {type(self.partition).__name__}")

    @property
    def identity(self) -> tuple[DependencyKind, str, str]:
        """Return the canonical deduplication key ``(kind, key, partition)``."""
        return (self.kind, self.key, self.partition)


_OBSERVATIONS: ContextVar[dict[tuple[DependencyKind, str, str], DependencyObservation] | None] = (
    ContextVar("frappe_dependency_observations", default=None)
)


def record_observation(observation: DependencyObservation) -> None:
    """Record *observation* in the active capture scope, if any.

    Equal duplicate observations for the same ``(kind, key, partition)`` merge
    idempotently. Contradictory observations within the same capture raise
    :class:`ConflictingObservationError` so stale or inconsistent captures are
    never accepted.
    """
    bucket = _OBSERVATIONS.get()
    if bucket is None:
        return
    obs_id = observation.identity
    existing = bucket.get(obs_id)
    if existing is None:
        bucket[obs_id] = observation
    elif existing != observation:
        raise ConflictingObservationError(
            f"Conflicting observations for {obs_id}: existing={existing!r}, new={observation!r}"
        )


@contextmanager
def collect_observations() -> Iterator[dict[tuple[DependencyKind, str, str], DependencyObservation]]:
    """Open an isolated request-local typed dependency observation scope."""
    observations: dict[tuple[DependencyKind, str, str], DependencyObservation] = {}
    token = _OBSERVATIONS.set(observations)
    try:
        yield observations
    finally:
        _OBSERVATIONS.reset(token)


@runtime_checkable
class DependencyStore(Protocol):
    """Pure storage-agnostic reverse-dependency index protocol.

    Implemented in ``C05`` (``SqliteDependencyStore``) and injected by the
    composition root so ``C04`` never depends on SQLite or storage modules.
    """

    def replace_dependencies(
        self, observer_path: str, observations: Sequence[DependencyObservation]
    ) -> None:
        """Atomically replace all recorded dependencies for *observer_path*."""
        ...

    def remove_observer(self, observer_path: str) -> None:
        """Remove all recorded dependency edges owned by *observer_path*."""
        ...

    def get_observers(self, kind: DependencyKind, key: str) -> frozenset[str]:
        """Return all observer paths that depend on ``(kind, key)``."""
        ...

    def get_dependencies(self, observer_path: str) -> tuple[DependencyObservation, ...]:
        """Return all recorded dependency observations for *observer_path*."""
        ...

    def clear(self) -> None:
        """Remove all stored dependency edges."""
        ...


# ---------------------------------------------------------------------------
# Relocated legacy ContextVar collector & snapshot signatures (behavior-preserving)
# ---------------------------------------------------------------------------

_TOUCHED: ContextVar[set[tuple[str, str]] | None] = ContextVar(
    "frappe_diagnostic_inputs", default=None
)


def depend_on(kind: str, name: str) -> None:
    """Record a legacy ``(kind, name)`` lookup in the active ``collect_inputs`` scope."""
    names = _TOUCHED.get()
    if names is not None:
        names.add((kind, name.strip().lower() if kind == "doctype" else name))


@contextmanager
def collect_inputs() -> Iterator[set[tuple[str, str]]]:
    """Open an isolated request-local legacy dependency collection scope."""
    names: set[tuple[str, str]] = set()
    token = _TOUCHED.set(names)
    try:
        yield names
    finally:
        _TOUCHED.reset(token)


def input_signature(snapshot: Any, kind: str, name: str) -> Any:
    """Return the legacy snapshot-derived signature for ``(kind, name)``."""
    if kind == "doctype":
        schema = snapshot.get_doctype(name)
        return (
            snapshot.editor_schemas.fingerprints.get(schema.name)
            if schema and snapshot.editor_schemas
            else None
        )
    if kind == "symbols":
        node = snapshot.get_python_module(name)
        return snapshot.file_payloads.get(node.file_path, {}).get("digest") if node else None
    if kind == "bindings":
        return json.dumps(snapshot.bindings_by_module.get(name), sort_keys=True)
    if kind == "file":
        return snapshot.file_payloads.get(name, {}).get("digest")
    if kind == "patches":
        app = snapshot.apps.get(name)
        if app:
            path = os.path.normcase(os.path.join(app.path, app.name, "patches.txt"))
            return snapshot.file_payloads.get(path, {}).get("text")
        return None
    if kind == "hooks":
        return snapshot.hooks_signature
    if kind == "hook_names":
        return snapshot.hook_names_signature
    return None

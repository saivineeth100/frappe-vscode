"""SQLite-backed DependencyStore implementation over the lean 6-kind dependencies table (C05 -> C04)."""

from __future__ import annotations

from collections.abc import Sequence
import json

from ..dependency_tracking import DependencyKind, DependencyObservation
from .sqlite_store import SqliteStore


class SqliteDependencyStore:
    """Implements ``C04``'s :class:`DependencyStore` ``Protocol`` over SQLite v7.

    Strict dependency direction: ``C05 -> C04``. Never imported by ``C04``.
    """

    def __init__(self, store: SqliteStore) -> None:
        self._store = store

    def replace_dependencies(
        self, observer_path: str, observations: Sequence[DependencyObservation]
    ) -> None:
        """Atomically replace all recorded dependencies for *observer_path*."""
        rows: list[tuple[str, str, str, str, str]] = []
        seen: set[tuple[str, str, str]] = set()
        for obs in observations:
            dedup_key = (obs.kind.value, obs.key, obs.partition)
            if dedup_key in seen:
                continue
            seen.add(dedup_key)
            meta = json.dumps(
                {
                    "state": obs.state,
                    "signature": obs.signature,
                    "stability": obs.stability,
                    "partition": obs.partition,
                },
                sort_keys=True,
                separators=(",", ":"),
            )
            rows.append((observer_path, obs.kind.value, obs.key, obs.partition, meta))

        with self._store.write_transaction() as conn:
            conn.execute("DELETE FROM dependencies WHERE observer_path = ?", (observer_path,))
            if rows:
                conn.executemany(
                    """
                    INSERT INTO dependencies (observer_path, dep_kind, dep_key, dep_partition, dep_signature)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    rows,
                )

    def remove_observer(self, observer_path: str) -> None:
        """Remove all recorded dependency edges owned by *observer_path*."""
        with self._store.write_transaction() as conn:
            conn.execute("DELETE FROM dependencies WHERE observer_path = ?", (observer_path,))

    def get_observers(self, kind: DependencyKind, key: str) -> frozenset[str]:
        """Return all observer paths that depend on ``(kind, key)``."""
        with self._store.read_transaction() as conn:
            rows = conn.execute(
                "SELECT observer_path FROM dependencies WHERE dep_kind = ? AND dep_key = ?",
                (kind.value, key),
            ).fetchall()
        return frozenset(str(r["observer_path"]) for r in rows)

    def get_dependencies(self, observer_path: str) -> tuple[DependencyObservation, ...]:
        """Return all recorded dependency observations for *observer_path*."""
        with self._store.read_transaction() as conn:
            rows = conn.execute(
                """
                SELECT dep_kind, dep_key, dep_partition, dep_signature
                FROM dependencies
                WHERE observer_path = ?
                ORDER BY dep_kind ASC, dep_key ASC, dep_partition ASC
                """,
                (observer_path,),
            ).fetchall()

        out: list[DependencyObservation] = []
        for r in rows:
            kind = DependencyKind(r["dep_kind"])
            raw_sig = r["dep_signature"]
            state = "present"
            signature: str | None = None
            stability = "stable"
            partition = str(r["dep_partition"] or "")
            if raw_sig:
                try:
                    decoded = json.loads(raw_sig)
                    if isinstance(decoded, dict):
                        state = decoded.get("state", "present")
                        signature = decoded.get("signature")
                        stability = decoded.get("stability", "stable")
                        if not partition:
                            partition = decoded.get("partition", "")
                    else:
                        signature = str(raw_sig)
                except json.JSONDecodeError:
                    signature = str(raw_sig)
            out.append(
                DependencyObservation(
                    kind=kind,
                    key=str(r["dep_key"]),
                    state=state,
                    signature=signature,
                    stability=stability,
                    partition=partition,
                )
            )
        return tuple(out)

    def clear(self) -> None:
        """Remove all stored dependency edges."""
        with self._store.write_transaction() as conn:
            conn.execute("DELETE FROM dependencies")

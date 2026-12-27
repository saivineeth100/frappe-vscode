"""Unit tests for pure C04 dependency tracking and DependencyStore protocol."""

from __future__ import annotations

import ast
import dataclasses
import importlib.util
import pathlib
import sys
import threading
import types
import unittest
from collections.abc import Sequence

PYTHON_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))

from frappe_engine.dependency_tracking import (
    ConflictingObservationError,
    DependencyKind,
    DependencyObservation,
    DependencyStore,
    collect_inputs,
    collect_observations,
    depend_on,
    input_signature,
    record_observation,
)


class _InMemoryDependencyStore:
    """Minimal in-memory implementation validating DependencyStore Protocol."""

    def __init__(self) -> None:
        self._by_observer: dict[str, tuple[DependencyObservation, ...]] = {}

    def replace_dependencies(
        self, observer_path: str, observations: Sequence[DependencyObservation]
    ) -> None:
        self._by_observer[observer_path] = tuple(observations)

    def remove_observer(self, observer_path: str) -> None:
        self._by_observer.pop(observer_path, None)

    def get_observers(self, kind: DependencyKind, key: str) -> frozenset[str]:
        return frozenset(
            observer
            for observer, obs_list in self._by_observer.items()
            if any(obs.kind == kind and obs.key == key for obs in obs_list)
        )

    def get_dependencies(self, observer_path: str) -> tuple[DependencyObservation, ...]:
        return self._by_observer.get(observer_path, ())

    def clear(self) -> None:
        self._by_observer.clear()


class TestDependencyTracking(unittest.TestCase):
    """Verify ContextVar isolation, typed observations, protocol, and C04 leaf purity."""

    def test_legacy_collect_inputs_isolation_and_exception_reset(self) -> None:
        # Outside any scope, depend_on is a silent no-op.
        depend_on("doctype", "Sales Invoice")

        with collect_inputs() as outer:
            depend_on("doctype", "  Sales Invoice  ")
            depend_on("symbols", "erpnext.accounts.utils")

            with self.assertRaises(RuntimeError):
                with collect_inputs() as inner:
                    depend_on("file", "/bench/apps/a.py")
                    self.assertEqual(inner, {("file", "/bench/apps/a.py")})
                    raise RuntimeError("boom")

            # Outer scope must be restored and unaffected by inner failure.
            depend_on("hooks", "")
            self.assertEqual(
                outer,
                {
                    ("doctype", "sales invoice"),
                    ("symbols", "erpnext.accounts.utils"),
                    ("hooks", ""),
                },
            )

        # After outer exit, depend_on is again a no-op.
        depend_on("doctype", "AfterExit")
        self.assertNotIn(("doctype", "afterexit"), outer)

    def test_legacy_collect_inputs_thread_isolation(self) -> None:
        barrier = threading.Barrier(2)
        results: dict[str, set[tuple[str, str]]] = {}

        def _worker(tag: str, dt: str) -> None:
            with collect_inputs() as touched:
                depend_on("doctype", dt)
                barrier.wait(timeout=2.0)
                depend_on("file", f"/{tag}.py")
                results[tag] = set(touched)

        t1 = threading.Thread(target=_worker, args=("a", "Customer"))
        t2 = threading.Thread(target=_worker, args=("b", "Supplier"))
        t1.start()
        t2.start()
        t1.join(timeout=3.0)
        t2.join(timeout=3.0)

        self.assertEqual(results["a"], {("doctype", "customer"), ("file", "/a.py")})
        self.assertEqual(results["b"], {("doctype", "supplier"), ("file", "/b.py")})

    def test_legacy_input_signature_preserves_snapshot_behavior(self) -> None:
        app_path = "/bench/apps/my_app"
        patches_path = "/bench/apps/my_app/my_app/patches.txt"
        snapshot = types.SimpleNamespace(
            get_doctype=lambda name: types.SimpleNamespace(name="Sales Invoice")
            if name == "sales invoice"
            else None,
            editor_schemas=types.SimpleNamespace(fingerprints={"Sales Invoice": "fp-si"}),
            get_python_module=lambda mod: types.SimpleNamespace(file_path="/bench/a.py")
            if mod == "my_app.api"
            else None,
            file_payloads={
                "/bench/a.py": {"digest": "dig-a"},
                patches_path: {"text": "my_app.patches.p1\n"},
            },
            bindings_by_module={"my_app.api": {"a": "b"}},
            apps={"my_app": types.SimpleNamespace(path=app_path, name="my_app")},
            hooks_signature="hooks-sig",
            hook_names_signature="hook-names-sig",
        )

        self.assertEqual(input_signature(snapshot, "doctype", "sales invoice"), "fp-si")
        self.assertIsNone(input_signature(snapshot, "doctype", "missing"))
        self.assertEqual(input_signature(snapshot, "symbols", "my_app.api"), "dig-a")
        self.assertIsNone(input_signature(snapshot, "symbols", "missing.mod"))
        self.assertEqual(input_signature(snapshot, "bindings", "my_app.api"), '{"a": "b"}')
        self.assertEqual(input_signature(snapshot, "file", "/bench/a.py"), "dig-a")
        self.assertEqual(input_signature(snapshot, "patches", "my_app"), "my_app.patches.p1\n")
        self.assertIsNone(input_signature(snapshot, "patches", "unknown_app"))
        self.assertEqual(input_signature(snapshot, "hooks", ""), "hooks-sig")
        self.assertEqual(input_signature(snapshot, "hook_names", ""), "hook-names-sig")
        self.assertIsNone(input_signature(snapshot, "external", ""))

    def test_dependency_kind_and_observation_immutability(self) -> None:
        self.assertEqual(
            {k.value for k in DependencyKind},
            {"file", "doctype", "symbol", "hook", "patch", "policy"},
        )

        obs = DependencyObservation(
            kind=DependencyKind.DOCTYPE,
            key="Sales Invoice",
            state="present",
            signature="abc123",
            stability="stable",
            partition="site:dev.localhost",
        )
        with self.assertRaises(dataclasses.FrozenInstanceError):
            obs.key = "Other"  # type: ignore[misc]

        # Present/absent/unknown are all valid closed states.
        absent = DependencyObservation(
            kind=DependencyKind.SYMBOL, key="my_app.missing", state="absent", signature="sig-abs"
        )
        unknown = DependencyObservation(
            kind=DependencyKind.POLICY, key="my_app", state="unknown", signature=None, stability="volatile"
        )
        self.assertEqual(absent.state, "absent")
        self.assertEqual(unknown.stability, "volatile")

        with self.assertRaises(ValueError):
            DependencyObservation(kind=DependencyKind.FILE, key="/a.py", state="invalid")  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            DependencyObservation(
                kind=DependencyKind.FILE, key="/a.py", state="present", stability="invalid"  # type: ignore[arg-type]
            )

    def test_collect_observations_deduplication_conflict_and_nested_isolation(self) -> None:
        obs_a = DependencyObservation(
            kind=DependencyKind.DOCTYPE, key="Note", state="present", signature="s1"
        )
        obs_a_dup = DependencyObservation(
            kind=DependencyKind.DOCTYPE, key="Note", state="present", signature="s1"
        )
        obs_a_conflict = DependencyObservation(
            kind=DependencyKind.DOCTYPE, key="Note", state="absent", signature="s2"
        )

        # Outside active collector, record_observation is a no-op.
        record_observation(obs_a)

        with collect_observations() as outer:
            record_observation(obs_a)
            record_observation(obs_a_dup)
            self.assertEqual(len(outer), 1)

            with self.assertRaises(ConflictingObservationError):
                record_observation(obs_a_conflict)

            # Nested scope is isolated and restores outer on exception.
            with self.assertRaises(RuntimeError):
                with collect_observations() as inner:
                    record_observation(obs_a_conflict)
                    self.assertEqual(len(inner), 1)
                    raise RuntimeError("abort inner")

            self.assertEqual(outer[(DependencyKind.DOCTYPE, "Note", "")], obs_a)

    def test_dependency_store_protocol_conformance(self) -> None:
        store: DependencyStore = _InMemoryDependencyStore()
        obs = DependencyObservation(
            kind=DependencyKind.HOOK, key="doc_events", state="present", signature="h1"
        )
        store.replace_dependencies("/bench/apps/a/a/api.py", (obs,))
        self.assertEqual(
            store.get_observers(DependencyKind.HOOK, "doc_events"),
            frozenset({"/bench/apps/a/a/api.py"}),
        )
        self.assertEqual(store.get_dependencies("/bench/apps/a/a/api.py"), (obs,))
        store.remove_observer("/bench/apps/a/a/api.py")
        self.assertEqual(store.get_observers(DependencyKind.HOOK, "doc_events"), frozenset())
        store.clear()

    def test_dependency_tracking_is_pure_leaf_and_old_module_removed(self) -> None:
        self.assertIsNone(importlib.util.find_spec("frappe_engine.diagnostic_cache"))
        self.assertFalse((PYTHON_DIR / "frappe_engine" / "diagnostic_cache.py").exists())

        dep_path = PYTHON_DIR / "frappe_engine" / "dependency_tracking.py"
        tree = ast.parse(dep_path.read_text(encoding="utf-8"))
        imported: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])

        forbidden = {"sqlite3", "bench_graph", "diagnostics", "lsp_server", "pygls", "lsprotocol"}
        self.assertTrue(
            imported.isdisjoint(forbidden),
            f"C04 leaf dependency_tracking.py must not import {imported & forbidden}",
        )


if __name__ == "__main__":
    unittest.main()

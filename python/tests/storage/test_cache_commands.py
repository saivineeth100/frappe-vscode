"""Unit and contract tests for F086 Cache & Index Management Commands (Task 06.3)."""

from __future__ import annotations

import pathlib
import tempfile
import unittest

from frappe_engine.storage.cache_store import DiagnosticCacheStore
from frappe_engine.storage.sqlite_store import SqliteStore
from frappe_lsp.cache_commands import (
    clear_diagnostic_cache,
    collect_index_statistics,
)


class TestCacheManagementCommands(unittest.TestCase):
    """F086: clearDiagnosticCache preserves semantic index; indexStatistics is accurate."""

    def test_clear_diagnostic_cache_preserves_semantic_tables_and_stats_are_accurate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = pathlib.Path(tmp) / "index.sqlite"
            store = SqliteStore(db_path)
            cache_store = DiagnosticCacheStore(store)
            try:
                with store.write_transaction() as conn:
                    conn.execute(
                        """
                        INSERT INTO files (
                            file_path, app_id, kind, rel_path,
                            dev, ino, mtime_ns, size_bytes, content_digest, parse_status
                        ) VALUES (?, ?, ?, ?, 0, 0, 1, 42, 'abc123', 'ok')
                        """,
                        ("/bench/apps/my_app/my_app/a.py", "my_app", "python", "my_app/a.py"),
                    )
                    conn.execute(
                        """
                        INSERT INTO doctypes (
                            file_path, doctype_name, app_id, module,
                            issingle, istable, is_submittable, is_virtual, payload_json
                        ) VALUES ('/bench/apps/erpnext/si.json', 'Sales Invoice', 'erpnext', 'Accounts', 0, 0, 1, 0, '{}')
                        """
                    )
                    conn.execute(
                        """
                        INSERT INTO symbols (
                            file_path, ordinal, module_name, dotted_path, qualname,
                            kind, line, end_line, is_whitelisted, allow_guest
                        ) VALUES ('/bench/apps/my_app/my_app/a.py', 0, 'my_app.a', 'my_app.a.fn', 'fn', 'function', 1, 2, 1, 0)
                        """
                    )

                wrote = cache_store.write_slot(
                    "/bench/apps/my_app/my_app/a.py",
                    '{"format":1,"findings":[]}',
                    expected_content_digest="abc123",
                )
                self.assertTrue(wrote)
                self.assertIsNotNone(cache_store.read_slot("/bench/apps/my_app/my_app/a.py"))

                # Clear diagnostic cache slots
                cleared = clear_diagnostic_cache(store)
                self.assertTrue(cleared["ok"])
                self.assertGreaterEqual(cleared["clearedSlots"], 1)

                # Slot is now empty (NULL, 0, NULL), while semantic rows remain intact!
                self.assertIsNone(cache_store.read_slot("/bench/apps/my_app/my_app/a.py"))
                stats = collect_index_statistics(store, coverage="complete")
                self.assertEqual(stats["fileCount"], 1)
                self.assertEqual(stats["docTypeCount"], 1)
                self.assertEqual(stats["symbolCount"], 1)
                self.assertEqual(stats["diagnosticSlots"], 0)
                self.assertGreater(stats["dbSizeBytes"], 0)
                self.assertEqual(stats["coverage"], "complete")
                self.assertIn("treeSitterJsAvailable", stats["parsers"])
            finally:
                store.close()

    def test_clear_diagnostic_cache_handler_invokes_on_cache_cleared_callback(self) -> None:
        import asyncio
        from frappe_lsp.cache_handlers import register_cache_handlers

        handlers = {}

        class _FakeServer:
            def feature(self, name: str):
                def _dec(fn):
                    handlers[name] = fn
                    return fn
                return _dec

        refreshed: list[bool] = []
        with tempfile.TemporaryDirectory() as tmp:
            store = SqliteStore(pathlib.Path(tmp) / "index.sqlite")
            try:
                class _FakeCtrl:
                    _sqlite_store = store

                register_cache_handlers(
                    _FakeServer(),
                    diagnostics_controller=_FakeCtrl(),
                    get_engine=lambda: None,
                    on_cache_cleared=lambda: refreshed.append(True),
                )
                res = asyncio.run(handlers["frappe/clearDiagnosticCache"]())
                self.assertTrue(res["ok"])
                self.assertEqual(refreshed, [True])
            finally:
                store.close()

    def test_collect_index_statistics_before_init_returns_unavailable_without_crash(self) -> None:
        stats = collect_index_statistics(None)
        self.assertEqual(stats["coverage"], "unavailable")
        self.assertEqual(stats["fileCount"], 0)
        self.assertEqual(stats["docTypeCount"], 0)
        self.assertEqual(stats["symbolCount"], 0)

    def test_engine_initializes_sqlite_v7_and_query_service_and_retires_v6_mirrors(self) -> None:
        from frappe_engine import FrappeEngine
        from frappe_engine.queries import SemanticQueryService
        from frappe_engine.storage.sqlite_store import SCHEMA_VERSION

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "bench"
            (root / "apps" / "frappe" / "frappe").mkdir(parents=True)
            (root / "apps" / "frappe" / "frappe" / "__init__.py").write_text('__version__ = "15.10.0"\n', encoding="utf-8")
            (root / "apps" / "my_app" / "my_app" / "my_mod" / "doctype" / "widget").mkdir(parents=True)
            (root / "apps" / "my_app" / "my_app" / "__init__.py").write_text('__version__ = "0.0.1"\n', encoding="utf-8")
            (root / "apps" / "my_app" / "my_app" / "hooks.py").write_text('app_name = "my_app"\n', encoding="utf-8")
            (root / "apps" / "my_app" / "my_app" / "my_mod" / "doctype" / "widget" / "widget.json").write_text(
                '{"doctype":"DocType","name":"Widget","module":"My Mod","fields":[{"fieldname":"title","fieldtype":"Data","label":"Title"}]}\n',
                encoding="utf-8",
            )
            (root / "apps" / "my_app" / "my_app" / "api.py").write_text(
                "import frappe\n@frappe.whitelist()\ndef ping():\n    return 'pong'\n",
                encoding="utf-8",
            )
            (root / "sites").mkdir(parents=True)
            (root / "sites" / "apps.txt").write_text("frappe\nmy_app\n", encoding="utf-8")

            storage_dir = pathlib.Path(tmp) / "storage"
            engine = FrappeEngine(storage_dir=str(storage_dir))
            try:
                engine.initialize([str(root)])
                self.assertIsNotNone(engine.sqlite_store)
                self.assertIsNotNone(engine.cache_store)
                self.assertIsNotNone(engine.dependency_store)
                self.assertIsInstance(engine.query_service, SemanticQueryService)
                assert engine.sqlite_store is not None
                assert engine.cache_store is not None

                with engine.sqlite_store.read_transaction() as conn:
                    ver = conn.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()
                    self.assertIsNotNone(ver)
                    self.assertEqual(int(ver[0]), SCHEMA_VERSION)

                stats = collect_index_statistics(engine.sqlite_store)
                self.assertGreaterEqual(stats["fileCount"], 2)
                self.assertGreaterEqual(stats["docTypeCount"], 1)
                self.assertGreaterEqual(stats["symbolCount"], 1)
                self.assertGreater(stats["dbSizeBytes"], 0)
            finally:
                engine.close()

    def test_zero_references_to_retired_v6_mirrors_and_dead_globals(self) -> None:
        python_dir = pathlib.Path(__file__).resolve().parents[2]
        forbidden_tokens = (
            "CACHE_SCHEMA_VERSION",
            "TextIndex",
            "NameIndex",
            "SnapshotMap",
            "BenchSnapshot",
            "_DISK_DIAGNOSTICS",
            "_DIAGNOSTIC_DEPENDENTS",
        )
        targets = [
            *sorted((python_dir / "frappe_engine").rglob("*.py")),
            python_dir / "lsp_server.py",
        ]
        for py_file in targets:
            text = py_file.read_text(encoding="utf-8")
            for tok in forbidden_tokens:
                self.assertNotIn(
                    tok,
                    text,
                    f"Retired symbol {tok!r} still referenced in {py_file.relative_to(python_dir)}",
                )


from frappe_engine.storage.cache_store import DiagnosticCacheStore as _DiagCacheStore
from frappe_engine.storage.sqlite_store import SqliteStore as _SqliteStore


class TestDiagnosticCacheTouches(unittest.TestCase):
    def test_cache_store_preserves_deduplicated_touches_on_rejected_write_slot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = _SqliteStore(pathlib.Path(tmp) / "idx.sqlite")
            cache = _DiagCacheStore(store)
            with cache._touch_lock:
                for _ in range(5):
                    cache._record_touch("/a.py")
                cache._record_touch("/b.py")
            # Attempt a rejected write (file does not exist in `files` table -> returns False)
            ok = cache.write_slot("/missing.py", '{"findings": []}')
            self.assertFalse(ok)
            self.assertIn("/a.py", cache._touched_paths)
            self.assertIn("/b.py", cache._touched_paths)
            self.assertEqual(len(cache._touched_paths), 2)
            store.close()

if __name__ == "__main__":
    unittest.main()

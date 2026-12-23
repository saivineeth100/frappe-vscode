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


if __name__ == "__main__":
    unittest.main()

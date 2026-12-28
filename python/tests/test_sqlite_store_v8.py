"""Unit tests for SQLite v8 schema additions (commands, modules, ref line/col)."""

from __future__ import annotations

import pathlib
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from frappe_engine.models import RefCertainty, RefRole, RefTargetKind
from frappe_engine.storage.discovery import IndexedFileKind, METADATA_FILE_KINDS, _classify_file
from frappe_engine.storage.sqlite_store import (
    CommandRow,
    EntitySearchKind,
    FileContribution,
    FileRow,
    ModuleRow,
    ParseStatus,
    ReferenceRow,
    SCHEMA_VERSION,
    SqliteStore,
)


class TestSqliteStoreV8(unittest.TestCase):
    def test_schema_version_and_enums(self) -> None:
        self.assertEqual(SCHEMA_VERSION, 8)
        self.assertEqual(EntitySearchKind.COMMAND.value, "command")
        self.assertEqual(RefTargetKind.API.value, "api")
        self.assertEqual(RefTargetKind.ENDPOINT.value, "endpoint")
        self.assertEqual(RefTargetKind.CONTROLLER_PY.value, "controller_py")
        self.assertEqual(RefCertainty.EXACT.value, "exact")
        self.assertEqual(RefRole.API_CALL.value, "api_call")
        self.assertEqual(RefRole.CONTROLLER_LINK.value, "controller_link")
        self.assertIn(IndexedFileKind.MODULES_TXT, METADATA_FILE_KINDS)
        self.assertEqual(_classify_file("demo_app/modules.txt", "modules.txt"), IndexedFileKind.MODULES_TXT)

    def test_commands_modules_and_ref_line_col_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = pathlib.Path(tmp) / "index.db"
            store = SqliteStore(db_path)
            try:
                cmd_file = "/bench/apps/demo/demo/commands.py"
                mod_file = "/bench/apps/demo/demo/modules.txt"
                ref_file = "/bench/apps/demo/demo/api.py"
                store.upsert_file_contribution(
                    FileContribution(
                        file=FileRow(
                            file_path=cmd_file,
                            app_id="demo",
                            kind="python",
                            rel_path="demo/commands.py",
                            dev=1,
                            ino=10,
                            mtime_ns=100,
                            size_bytes=50,
                            content_digest="abc",
                            parse_status=ParseStatus.OK,
                        ),
                        commands=(
                            CommandRow(
                                file_path=cmd_file,
                                ordinal=0,
                                app_id="demo",
                                origin="custom",
                                command_name="sync-items",
                                command_path="tools sync-items",
                                kind="command",
                                func_name="sync_items",
                                parent_group="tools",
                                is_exported=True,
                                uses_site_context=True,
                                help_text="Sync catalog items.",
                                line=12,
                                end_line=20,
                                params_json="[]",
                            ),
                        ),
                    )
                )
                store.upsert_file_contribution(
                    FileContribution(
                        file=FileRow(
                            file_path=mod_file,
                            app_id="demo",
                            kind="modules_txt",
                            rel_path="demo/modules.txt",
                            dev=1,
                            ino=11,
                            mtime_ns=100,
                            size_bytes=20,
                            content_digest="def",
                        ),
                        modules=(
                            ModuleRow(
                                file_path=mod_file,
                                ordinal=0,
                                app_id="demo",
                                module_name="Demo Module",
                                module_slug="demo_module",
                                source_kind="modules_txt",
                                line=1,
                            ),
                        ),
                    )
                )
                store.upsert_file_contribution(
                    FileContribution(
                        file=FileRow(
                            file_path=ref_file,
                            app_id="demo",
                            kind="python",
                            rel_path="demo/api.py",
                            dev=1,
                            ino=12,
                            mtime_ns=100,
                            size_bytes=80,
                            content_digest="ghi",
                        ),
                        references=(
                            ReferenceRow(
                                file_path=ref_file,
                                ordinal=0,
                                source_entity="demo.api.run",
                                target_kind=RefTargetKind.API.value,
                                target_key="frappe.db.get_value",
                                role=RefRole.API_CALL.value,
                                certainty=RefCertainty.EXACT.value,
                                span_start=0,
                                span_end=0,
                                line=14,
                                col=4,
                            ),
                        ),
                    )
                )

                hits = store.search_fts("sync", entity_kind=EntitySearchKind.COMMAND)
                self.assertEqual(len(hits), 1)
                self.assertEqual(hits[0]["entity_key"], "tools sync-items")

                stats = store.stats()
                self.assertEqual(stats["schema_version"], 8)
                self.assertEqual(stats["counts"]["commands"], 1)
                self.assertEqual(stats["counts"]["modules"], 1)
                self.assertEqual(stats["counts"]["references_and_relations"], 1)

                with store.read_transaction() as conn:
                    ref_row = conn.execute(
                        "SELECT line, col FROM references_and_relations WHERE file_path = ?",
                        (ref_file,),
                    ).fetchone()
                    self.assertEqual((int(ref_row["line"]), int(ref_row["col"])), (14, 4))

                store.delete_file(cmd_file)
                self.assertEqual(store.search_fts("sync", entity_kind=EntitySearchKind.COMMAND), [])
                self.assertEqual(store.stats()["counts"]["commands"], 0)
            finally:
                store.close()

    def test_v7_db_rebuilds_cleanly_to_v8(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = pathlib.Path(tmp) / "legacy.db"
            conn = sqlite3.connect(str(db_path))
            conn.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            conn.execute("INSERT INTO meta (key, value) VALUES ('owner_tag', 'frappe-vscode')")
            conn.execute("INSERT INTO meta (key, value) VALUES ('schema_version', '7')")
            conn.execute("CREATE TABLE old_table (id INTEGER PRIMARY KEY)")
            conn.commit()
            conn.close()

            store = SqliteStore(db_path)
            try:
                self.assertEqual(store.schema_version, 8)
                with store.read_transaction() as rconn:
                    names = {
                        r[0]
                        for r in rconn.execute(
                            "SELECT name FROM sqlite_master WHERE type = 'table'"
                        ).fetchall()
                    }
                self.assertIn("commands", names)
                self.assertIn("modules", names)
                self.assertNotIn("old_table", names)
            finally:
                store.close()


if __name__ == "__main__":
    unittest.main()

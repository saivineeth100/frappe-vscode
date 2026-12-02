"""Tests for bench discovery, SQLite WAL caching, security boundaries, and live buffers."""

from __future__ import annotations

import contextlib
import json
import os
import pathlib
import sqlite3
import subprocess
import sys
import tempfile
import unittest

PYTHON_DIR = pathlib.Path(__file__).resolve().parent.parent
BUNDLED_LIBS_DIR = PYTHON_DIR.parent / "bundled" / "libs"

if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))
if BUNDLED_LIBS_DIR.is_dir() and str(BUNDLED_LIBS_DIR) not in sys.path:
    sys.path.append(str(BUNDLED_LIBS_DIR))

from frappe_engine import (  # pylint: disable=import-error,wrong-import-position
    CACHE_SCHEMA_VERSION,
    FrappeEngine,
    SensitivePathError,
    discover_bench,
    safe_read_text,
)
from frappe_vscode.frappe_parser import FrappeParser  # pylint: disable=import-error,wrong-import-position


def _write(path: pathlib.Path, content: str) -> pathlib.Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def _make_doctype_json(name: str, module: str, fields: list[dict]) -> str:
    return json.dumps({"name": name, "module": module, "fields": fields}, indent=2)


class TestBenchEngine(unittest.TestCase):
    """Verify headless engine discovery, WAL cache lifecycle, security gate, and buffer sync."""

    def test_parso_loads_from_bundled_libs(self) -> None:
        proc = subprocess.run(
            [
                sys.executable,
                "-c",
                (
                    "import sys, pathlib; "
                    f"sys.path.insert(0, {str(BUNDLED_LIBS_DIR)!r}); "
                    "import parso; "
                    "print(pathlib.Path(parso.__file__).resolve())"
                ),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("bundled", proc.stdout)

    def test_lsp_server_imports_without_frappe_module(self) -> None:
        orig = sys.modules.pop("frappe", None)
        try:
            import lsp_server  # pylint: disable=import-error

            self.assertEqual(lsp_server.TOOL_MODULE, "frappe-vscode")
        finally:
            if orig is not None:
                sys.modules["frappe"] = orig

    def test_bench_discovery_and_static_version_without_execution(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bench = pathlib.Path(tmp) / "frappe-bench"
            _write(bench / "Procfile", "web: bench serve\n")
            _write(bench / "sites" / "apps.txt", "frappe\ncustom_app\n")
            _write(
                bench / "sites" / "apps.json",
                json.dumps({"frappe": {"version": "15.1.0"}}),
            )
            _write(bench / "sites" / "currentsite.txt", "dev.localhost\n")
            _write(
                bench / "apps" / "frappe" / "frappe" / "__init__.py",
                '__version__ = "15.9.2"\nraise RuntimeError("MUST NOT EXECUTE")\n',
            )
            _write(
                bench / "apps" / "custom_app" / "pyproject.toml",
                '[project]\nname = "custom_app"\nversion = "0.4.1"\n',
            )
            _write(bench / "apps" / "custom_app" / "custom_app" / "hooks.py", 'app_name = "custom_app"\n')

            # Walking up from a nested app folder detects the enclosing bench
            nested_ws = bench / "apps" / "custom_app" / "custom_app"
            disc = discover_bench([str(nested_ws)])
            self.assertEqual(disc.mode, "bench")
            self.assertEqual(disc.app_order, ("frappe", "custom_app"))
            self.assertEqual(disc.app_versions["frappe"], "15.9.2")
            self.assertEqual(disc.app_versions["custom_app"], "0.4.1")
            self.assertEqual(disc.default_site, "dev.localhost")

            # Standalone single-app folder outside any bench
            solo = pathlib.Path(tmp) / "solo_app"
            _write(solo / "solo_app" / "hooks.py", 'app_name = "solo_app"\n')
            _write(solo / "solo_app" / "__init__.py", '__version__ = "1.0.0"\n')
            solo_disc = discover_bench([str(solo)])
            self.assertEqual(solo_disc.mode, "single_app")
            self.assertIn("solo_app", solo_disc.app_order)
            self.assertEqual(solo_disc.app_versions["solo_app"], "1.0.0")

    def test_sqlite_wal_cache_schema_rebuild_and_pruning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench = root / "bench"
            storage = root / "storage"
            _write(bench / "Procfile", "web: bench serve\n")
            _write(bench / "sites" / "apps.txt", "frappe\napp_a\n")
            _write(bench / "apps" / "frappe" / "frappe" / "modules.txt", "Core\n")
            _write(
                bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "user" / "user.json",
                _make_doctype_json("User", "Core", [{"fieldname": "email", "fieldtype": "Data"}]),
            )
            _write(bench / "apps" / "app_a" / "app_a" / "modules.txt", "Custom\n")
            dt_a = _write(
                bench / "apps" / "app_a" / "app_a" / "custom" / "doctype" / "ticket" / "ticket.json",
                _make_doctype_json("Ticket", "Custom", [{"fieldname": "subject", "fieldtype": "Data"}]),
            )

            engine = FrappeEngine(storage_dir=str(storage))
            try:
                snap1 = engine.initialize([str(bench)])
                self.assertIn("User", snap1.doctypes)
                self.assertIn("Ticket", snap1.doctypes)
                self.assertEqual(engine.search_doctypes("Tick", max_count=5), ["Ticket"])

                db_files = list(storage.glob("bench_*.sqlite3"))
                self.assertEqual(len(db_files), 1)
                db_path = db_files[0]

                # Delete Ticket JSON via reconcile_paths -> pruned from snapshot & SQLite
                dt_a.unlink()
                snap2 = engine.reconcile_paths([], [str(dt_a)])
                self.assertNotIn("Ticket", snap2.doctypes)

                with contextlib.closing(sqlite3.connect(db_path)) as conn:
                    rows = conn.execute(
                        "SELECT file_path FROM files WHERE file_path LIKE '%ticket.json';"
                    ).fetchall()
                    self.assertEqual(rows, [])
                    # Uninstall app_a in apps.txt -> pruned on initialize
                    _write(bench / "sites" / "apps.txt", "frappe\n")
                snap3 = engine.initialize([str(bench)])
                self.assertNotIn("app_a", snap3.apps)

                # Simulate cache_schema_version mismatch -> auto-rebuild preserves valid data
                engine.close()
                with contextlib.closing(sqlite3.connect(db_path)) as conn:
                    conn.execute(
                        "UPDATE meta SET value = '999' WHERE key = 'cache_schema_version';"
                    )
                    conn.commit()
                engine2 = FrappeEngine(storage_dir=str(storage))
                try:
                    snap4 = engine2.initialize([str(bench)])
                    self.assertIn("User", snap4.doctypes)
                    with contextlib.closing(sqlite3.connect(db_path)) as conn:
                        ver = conn.execute(
                            "SELECT value FROM meta WHERE key = 'cache_schema_version';"
                        ).fetchone()
                        self.assertEqual(ver[0], str(CACHE_SCHEMA_VERSION))
                finally:
                    engine2.close()
            finally:
                engine.close()

    def test_live_buffer_overlay_and_parser_dto_adapter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench = root / "bench"
            storage = root / "storage"
            _write(bench / "Procfile", "web: bench serve\n")
            _write(bench / "sites" / "apps.txt", "frappe\n")
            _write(bench / "apps" / "frappe" / "frappe" / "modules.txt", "Core\n")
            dt_path = _write(
                bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "note" / "note.json",
                _make_doctype_json(
                    "Note",
                    "Core",
                    [
                        {"fieldname": "sec1", "fieldtype": "Section Break"},
                        {"fieldname": "title", "fieldtype": "Data", "reqd": 1},
                    ],
                ),
            )

            engine = FrappeEngine(storage_dir=str(storage))
            try:
                engine.initialize([str(bench)])
                parser = FrappeParser(engine=engine)
                parser.sync_from_snapshot()
                # DTO omits Section Break while DocTypeSchema retains it
                self.assertIn("sec1", engine.get_doctype("Note").fields)
                self.assertNotIn("sec1", parser.FrappeDocTypes["Note"].Fields)
                self.assertIn("title", parser.FrappeDocTypes["Note"].Fields)

                # Unsaved buffer edit adds new field immediately
                updated_json = _make_doctype_json(
                    "Note",
                    "Core",
                    [
                        {"fieldname": "title", "fieldtype": "Data", "reqd": 1},
                        {"fieldname": "priority", "fieldtype": "Select"},
                    ],
                )
                engine.set_buffer(str(dt_path), updated_json, "json", version=2)
                text, source = engine.get_text(str(dt_path))
                self.assertEqual(source, "live_editor")
                self.assertIn("priority", text)
                self.assertIn("priority", engine.get_doctype("Note").fields)

                # Removing buffer reverts to disk
                engine.remove_buffer(str(dt_path))
                _, source_after = engine.get_text(str(dt_path))
                self.assertEqual(source_after, "disk")
                self.assertNotIn("priority", engine.get_doctype("Note").fields)
            finally:
                engine.close()

    def test_security_denylist_blocks_secrets_traversal_and_symlinks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bench = pathlib.Path(tmp) / "bench"
            site_cfg = _write(bench / "sites" / "site1" / "site_config.json", '{"db_password": "secret"}')
            common_cfg = _write(bench / "sites" / "common_site_config.json", '{"redis": "secret"}')
            env_file = _write(bench / ".env", "SECRET=123\n")
            priv_file = _write(bench / "sites" / "site1" / "private" / "files" / "tax.pdf", "secret")
            outside = _write(pathlib.Path(tmp) / "outside.txt", "outside")
            allowed = [str(bench)]

            for target in (site_cfg, common_cfg, env_file, priv_file, outside):
                with self.assertRaises(SensitivePathError):
                    safe_read_text(target, allowed)

            # Traversal via apps/../sites/site1/site_config.json
            traversal = bench / "apps" / ".." / "sites" / "site1" / "site_config.json"
            with self.assertRaises(SensitivePathError):
                safe_read_text(traversal, allowed)

            # Symlink escape test (if OS permits symlink creation)
            link_path = bench / "apps" / "my_app" / "leak.json"
            link_path.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.symlink(site_cfg, link_path)
            except OSError:
                pass
            else:
                with self.assertRaises(SensitivePathError):
                    safe_read_text(link_path, allowed)

    def test_copy_on_write_snapshot_concurrency_and_split_revisions(self) -> None:
        import threading

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench = root / "bench"
            _write(bench / "Procfile", "web: bench serve\n")
            _write(bench / "sites" / "apps.txt", "frappe\n")
            _write(bench / "apps" / "frappe" / "frappe" / "modules.txt", "Core\n")
            dt_path = _write(
                bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "note" / "note.json",
                _make_doctype_json("Note", "Core", [{"fieldname": "title", "fieldtype": "Data"}]),
            )
            py_path = _write(bench / "apps" / "frappe" / "frappe" / "api.py", "x = 1\n")
            hooks_path = _write(bench / "apps" / "frappe" / "frappe" / "hooks.py", "doc_events = {}\n")

            engine = FrappeEngine(storage_dir=str(root / "storage"))
            try:
                snap0 = engine.initialize([str(bench)])
                base_dto_rev = snap0.dto_revision

                # Editing a .py file must NOT bump dto_revision, only buffer_revision
                engine.set_buffer(str(py_path), "x = 2\n", "python", version=2)
                snap1 = engine.get_snapshot()
                self.assertEqual(snap1.dto_revision, base_dto_rev)
                self.assertGreater(snap1.buffer_revision, snap0.buffer_revision)

                # Editing hooks.py bumps hooks_revision without bumping dto_revision
                engine.set_buffer(str(hooks_path), 'doc_events = {"Note": {}}\n', "python", version=2)
                snap2 = engine.get_snapshot()
                self.assertEqual(snap2.dto_revision, base_dto_rev)
                self.assertGreater(snap2.hooks_revision, snap1.hooks_revision)

                # Phantom unsaved new DocType JSON is removed when buffer is closed
                phantom_dt = bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "ghost" / "ghost.json"
                engine.set_buffer(
                    str(phantom_dt),
                    _make_doctype_json("Ghost", "Core", [{"fieldname": "title", "fieldtype": "Data"}]),
                    "json",
                    version=1,
                )
                self.assertIn("Ghost", engine.get_snapshot().doctypes)
                engine.remove_buffer(str(phantom_dt))
                self.assertNotIn("Ghost", engine.get_snapshot().doctypes)

                # Concurrent reader/writer threads must never raise dictionary mutation errors
                errors: list[BaseException] = []
                stop = threading.Event()

                def _reader() -> None:
                    try:
                        while not stop.is_set():
                            snap = engine.get_snapshot()
                            for _k, _v in snap.doctypes.items():
                                pass
                            for _k, app in snap.apps.items():
                                for mod in app.modules.values():
                                    for _dt in mod.doctypes.values():
                                        pass
                            for _p in snap.file_index.items():
                                pass
                    except BaseException as exc:  # pylint: disable=broad-except
                        errors.append(exc)

                def _writer() -> None:
                    try:
                        for idx in range(30):
                            engine.set_buffer(
                                str(dt_path),
                                _make_doctype_json(
                                    "Note",
                                    "Core",
                                    [{"fieldname": f"f_{idx}", "fieldtype": "Data"}],
                                ),
                                "json",
                                version=idx + 1,
                            )
                            engine.remove_buffer(str(dt_path))
                    except BaseException as exc:  # pylint: disable=broad-except
                        errors.append(exc)
                    finally:
                        stop.set()

                rt = threading.Thread(target=_reader)
                wt = threading.Thread(target=_writer)
                rt.start()
                wt.start()
                wt.join(timeout=10)
                rt.join(timeout=10)
                self.assertEqual(errors, [])
            finally:
                engine.close()

    def test_sync_from_snapshot_noop_and_incremental_reconcile(self) -> None:
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench = root / "bench"
            _write(bench / "Procfile", "web: bench serve\n")
            _write(bench / "sites" / "apps.txt", "frappe\n")
            _write(bench / "apps" / "frappe" / "frappe" / "modules.txt", "Core\n")
            _write(
                bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "note" / "note.json",
                _make_doctype_json("Note", "Core", [{"fieldname": "title", "fieldtype": "Data"}]),
            )
            py_file = _write(bench / "apps" / "frappe" / "frappe" / "helper.py", "x = 1\n")

            engine = FrappeEngine(storage_dir=str(root / "storage"))
            try:
                engine.initialize([str(bench)])
                parser = FrappeParser(engine=engine)
                parser.sync_from_snapshot()
                first_doctypes_obj = parser.FrappeDocTypes

                # Editing .py buffer must keep sync_from_snapshot as a no-op
                engine.set_buffer(str(py_file), "x = 2\n", "python", version=2)
                parser.sync_from_snapshot()
                self.assertIs(parser.FrappeDocTypes, first_doctypes_obj)

                # Incremental reconcile_paths must NOT reload all SQLite rows
                _write(py_file, "x = 3\n")
                with mock.patch.object(
                    engine._cache, "load_all_files", side_effect=AssertionError("must not reload all files")
                ):
                    snap_after_py = engine.reconcile_paths([str(py_file)], [])
                    self.assertEqual(snap_after_py.dto_revision, engine.get_snapshot().dto_revision)
                    # Duplicate reconcile for unchanged file stat is also a no-op
                    snap_dup = engine.reconcile_paths([str(py_file)], [])
                    self.assertIs(snap_dup, snap_after_py)

                    # Adding a new DocType JSON incrementally updates snapshot & dto_revision
                    new_dt = _write(
                        bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "task" / "task.json",
                        _make_doctype_json("Task", "Core", [{"fieldname": "subject", "fieldtype": "Data"}]),
                    )
                    snap_after_dt = engine.reconcile_paths([str(new_dt)], [])
                    self.assertIn("Task", snap_after_dt.doctypes)
                    self.assertGreater(snap_after_dt.dto_revision, snap_after_py.dto_revision)
            finally:
                engine.close()

    def test_tolerant_cache_deserialization_and_regular_file_read(self) -> None:
        from frappe_engine.models import DocTypeField, ReportInfo

        field_obj = DocTypeField.from_dict(
            {"fieldname": "title", "fieldtype": "Data", "unknown_future_key": True}
        )
        self.assertEqual(field_obj.fieldname, "title")
        rep_obj = ReportInfo.from_dict(
            {
                "name": "Ledger",
                "report_type": "Script Report",
                "module": "Accounts",
                "app_name": "erpnext",
                "dir_path": "/tmp",
                "extra": 123,
            }
        )
        self.assertEqual(rep_obj.name, "Ledger")

    def test_sqlite_v2_python_index_sites_patches_and_doctype_graph(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench = root / "bench"
            storage = root / "storage"
            _write(bench / "Procfile", "web: bench serve\n")
            _write(bench / "sites" / "apps.txt", "frappe\nmy_app\n")
            _write(bench / "sites" / "currentsite.txt", "site1.local\n")
            _write(bench / "sites" / "site1.local" / "site_config.json", '{"db_name": "s1"}')
            _write(bench / "sites" / "site2.local" / "site_config.json", '{"db_name": "s2"}')
            _write(bench / "apps" / "frappe" / "frappe" / "modules.txt", "Core\n")
            _write(
                bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "customer" / "customer.json",
                _make_doctype_json("Customer", "Core", [{"fieldname": "customer_name", "fieldtype": "Data"}]),
            )
            _write(
                bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "sales_invoice" / "sales_invoice.json",
                _make_doctype_json(
                    "Sales Invoice",
                    "Core",
                    [{"fieldname": "customer", "fieldtype": "Link", "options": "Customer"}],
                ),
            )
            api_py = _write(
                bench / "apps" / "my_app" / "my_app" / "api.py",
                'import frappe\n\n@frappe.whitelist(allow_guest=True)\ndef ping(msg: str):\n    return msg\n',
            )
            _write(
                bench / "apps" / "my_app" / "my_app" / "patches.txt",
                "[pre_model_sync]\n\n[post_model_sync]\nmy_app.patches.v1_0.init_data # note\n",
            )
            _write(
                bench / "apps" / "my_app" / "my_app" / "fixtures" / "cf.json",
                json.dumps(
                    [
                        {
                            "doctype": "Custom Field",
                            "dt": "Customer",
                            "fieldname": "custom_parent_group",
                            "fieldtype": "Link",
                            "options": "Customer",
                        }
                    ]
                ),
            )

            engine = FrappeEngine(storage_dir=str(storage))
            try:
                self.assertEqual(CACHE_SCHEMA_VERSION, 2)
                engine.initialize([str(bench)])
                self.assertEqual(engine.get_available_sites(), ["site1.local", "site2.local"])
                self.assertIn("my_app.patches.v1_0.init_data", engine.parse_patches_txt("my_app"))

                # Stage-2 Python index persists in SQLite and merges live buffers
                indexed = engine.build_python_index()
                self.assertGreaterEqual(indexed, 1)
                eps = engine.get_whitelisted_apis(query="ping")
                self.assertEqual(len(eps), 1)
                self.assertTrue(eps[0].allow_guest)

                engine.set_buffer(
                    str(api_py),
                    'import frappe\n\n@frappe.whitelist()\ndef live_only():\n    return 1\n',
                    "python",
                    version=2,
                )
                self.assertEqual([e.dotted_path for e in engine.get_whitelisted_apis()], ["my_app.api.live_only"])
                engine.remove_buffer(str(api_py))

                graph = engine.get_doctype_graph("Customer")
                self.assertIsNotNone(graph)
                self.assertEqual(graph["center"]["doctype"], "Customer")
                self.assertTrue(any(i["source_doctype"] == "Sales Invoice" for i in graph["incoming"]))
                self.assertTrue(any(o["fieldname"] == "custom_parent_group" and o["is_custom"] for o in graph["outgoing"]))
            finally:
                engine.close()


if __name__ == "__main__":
    unittest.main()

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

PYTHON_DIR = pathlib.Path(__file__).resolve().parents[2]
BUNDLED_LIBS_DIR = PYTHON_DIR.parent / "bundled" / "libs"

if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))
if BUNDLED_LIBS_DIR.is_dir() and str(BUNDLED_LIBS_DIR) not in sys.path:
    sys.path.append(str(BUNDLED_LIBS_DIR))

from frappe_engine.storage.sqlite_store import SCHEMA_VERSION
from frappe_engine import (  # pylint: disable=import-error,wrong-import-position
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

    def test_discover_bench_reads_v16_default_site_from_common_site_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bench = pathlib.Path(tmp) / "frappe-bench"
            _write(bench / "Procfile", "web: bench serve\n")
            _write(bench / "sites" / "apps.txt", "frappe\n")
            _write(bench / "sites" / "v16.localhost" / "site_config.json", json.dumps({"db_name": "test"}))
            _write(
                bench / "sites" / "common_site_config.json",
                json.dumps({"default_site": "v16.localhost", "db_password": "secret"}),
            )
            _write(bench / "apps" / "frappe" / "frappe" / "__init__.py", '__version__ = "16.0.0"\n')

            disc = discover_bench([str(bench)])
            self.assertEqual(disc.default_site, "v16.localhost")

            # Invalid traversal site name in common_site_config.json is safely rejected
            _write(
                bench / "sites" / "common_site_config.json",
                json.dumps({"default_site": "../etc"}),
            )
            disc_bad = discover_bench([str(bench)])
            self.assertIsNone(disc_bad.default_site)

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
                    # Removing app_a from the bench list keeps its files indexed
                    _write(bench / "sites" / "apps.txt", "frappe\n")
                snap3 = engine.initialize([str(bench)])
                self.assertIn("app_a", snap3.apps)
                with engine.editor_view() as view:
                    self.assertNotIn("app_a", view.apps)

                # Simulate cache_schema_version mismatch -> auto-rebuild preserves valid data
                engine.close()
                with contextlib.closing(sqlite3.connect(db_path)) as conn:
                    conn.execute(
                        "UPDATE meta SET value = '6' WHERE key = 'schema_version';"
                    )
                    conn.commit()
                engine2 = FrappeEngine(storage_dir=str(storage))
                try:
                    snap4 = engine2.initialize([str(bench)])
                    self.assertIn("User", snap4.doctypes)
                    with contextlib.closing(sqlite3.connect(db_path)) as conn:
                        ver = conn.execute(
                            "SELECT value FROM meta WHERE key = 'schema_version';"
                        ).fetchone()
                        self.assertEqual(ver[0], str(SCHEMA_VERSION))
                finally:
                    engine2.close()
            finally:
                engine.close()

    def test_cached_python_payload_preserves_module_variable_types(self) -> None:
        """Warm and mixed indexes preserve tuples without reparsing cache hits."""
        from frappe_engine.security import normalize_path

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench = root / "bench"
            storage = root / "storage"
            _write(bench / "Procfile", "web: bench serve\n")
            _write(bench / "sites" / "apps.txt", "frappe\n")
            package = bench / "apps" / "frappe" / "frappe"
            _write(package / "modules.txt", "Core\n")
            constants = _write(
                package / "constants.py",
                'COUNT = 42\nLABEL = "ready"\nACTIVE = True\nUNKNOWN = None\n'
                'COMPUTED = resolve()\n',
            )
            editable = _write(package / "editable.py", "LIMIT = 3\n")
            constant_key = normalize_path(constants)
            editable_key = normalize_path(editable)
            expected = {
                "COUNT": (1, "42", 42),
                "LABEL": (2, '"ready"', "ready"),
                "ACTIVE": (3, "True", True),
                "UNKNOWN": (4, "None", None),
                "COMPUTED": (5, "resolve()", None),
            }
            cold = FrappeEngine(storage_dir=str(storage))
            try:
                initial = cold.initialize([str(bench)])
                original = initial.file_payloads[constant_key]
                self.assertEqual(original["module_vars"], expected)
                self.assertTrue(all(type(value) is tuple for value in original["module_vars"].values()))
            finally:
                cold.close()

            # The same SQLite rows must load without source analysis on a warm start.
            warm = FrappeEngine(storage_dir=str(storage))
            try:
                loaded = warm.initialize([str(bench)])
                self.assertEqual(warm.last_index_profile["source_files"], 0)
                self.assertGreater(warm.last_index_profile["cached_files"], 0)
                self.assertEqual(loaded.file_payloads[constant_key], original)
                self.assertEqual(dict(loaded.file_payloads), dict(initial.file_payloads))
                self.assertTrue(all(
                    type(value) is tuple for value in loaded.file_payloads[constant_key]["module_vars"].values()
                ))

                # Change the size as well as the contents so cache invalidation does
                # not rely on filesystem timestamp resolution. Preserve other hits.
                _write(editable, "LIMIT = 12345\n")
                mixed = warm.initialize([str(bench)])
                self.assertEqual(warm.last_index_profile["source_files"], 1)
                self.assertGreater(warm.last_index_profile["cached_files"], 0)
                self.assertEqual(mixed.file_payloads[constant_key], original)
                self.assertEqual(mixed.file_payloads[editable_key]["module_vars"], {"LIMIT": (1, "12345", 12345)})

                # Exercise reconciliation after warm startup, not just full reload.
                _write(editable, "LIMIT = 987654\n")
                incremental = warm.reconcile_paths([str(editable)], [])
                self.assertEqual(incremental.file_payloads[constant_key], original)
                self.assertEqual(incremental.file_payloads[editable_key]["module_vars"], {"LIMIT": (1, "987654", 987654)})
                oracle = FrappeEngine(storage_dir=str(root / "oracle"))
                try:
                    fresh = oracle.initialize([str(bench)])
                    self.assertEqual(dict(incremental.file_payloads), dict(fresh.file_payloads))
                finally:
                    oracle.close()
            finally:
                warm.close()

    def test_invalid_cached_module_variable_record_reparses_source(self) -> None:
        """A malformed cached triple is a targeted miss, not a published fact."""
        from frappe_engine.security import normalize_path

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench = root / "bench"
            storage = root / "storage"
            _write(bench / "Procfile", "web: bench serve\n")
            _write(bench / "sites" / "apps.txt", "frappe\n")
            package = bench / "apps" / "frappe" / "frappe"
            _write(package / "modules.txt", "Core\n")
            source = _write(package / "constants.py", "COUNT = 42\n")
            other = _write(package / "other.py", "OTHER = 1\n")
            source_key = normalize_path(source)
            other_key = normalize_path(other)
            engine = FrappeEngine(storage_dir=str(storage))
            try:
                initial = engine.initialize([str(bench)])
                expected = initial.file_payloads[source_key]
                other_expected = initial.file_payloads[other_key]
            finally:
                engine.close()
            db_path, = storage.glob("bench_*.sqlite3")
            # Leave source stats and fingerprint unchanged; exercise decoder recovery.
            with contextlib.closing(sqlite3.connect(db_path)) as conn:
                row = conn.execute("SELECT payload_json FROM files WHERE file_path = ?", (source_key,)).fetchone()
                self.assertIsNotNone(row)
                raw = json.loads(row[0])
                raw["module_vars"]["COUNT"] = [1, "42"]
                conn.execute("UPDATE files SET payload_json = ? WHERE file_path = ?", (json.dumps(raw), source_key))
                conn.commit()
            recovered = FrappeEngine(storage_dir=str(storage))
            try:
                snapshot = recovered.initialize([str(bench)])
                self.assertEqual(recovered.last_index_profile["source_files"], 1)
                self.assertGreater(recovered.last_index_profile["cached_files"], 0)
                self.assertEqual(snapshot.file_payloads[source_key], expected)
                self.assertEqual(snapshot.file_payloads[other_key], other_expected)
            finally:
                recovered.close()

    def test_cached_payload_decoder_preserves_unrelated_json_arrays(self) -> None:
        """Decode only the known triple field of Python contributions."""
        from frappe_engine.bench_graph import _decode_cached_file_payload

        raw = json.dumps({"module_vars": {"COUNT": [1, "42", 42]}, "other": [[1, 2, 3]]})
        decoded = _decode_cached_file_payload(raw, "python")
        self.assertEqual(decoded["module_vars"], {"COUNT": (1, "42", 42)})
        self.assertEqual(decoded["other"], [[1, 2, 3]])
        self.assertEqual(_decode_cached_file_payload(raw, "fixture_json"), json.loads(raw))
        self.assertEqual(_decode_cached_file_payload('{"module":"missing"}', "python"), {"module": "missing"})
        for invalid in (None, [], {"COUNT": [1, "42"]}, {"COUNT": [True, "42", 42]}, {"COUNT": [1, 42, 42]}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                _decode_cached_file_payload(json.dumps({"module_vars": invalid}), "python")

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

    def test_site_filtering_keeps_opted_out_apps_indexed(self) -> None:
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench = root / "bench"
            _write(bench / "sites" / "apps.txt", "frappe\n")
            a = bench / "apps" / "frappe" / "frappe"
            b = bench / "apps" / "optional" / "optional"
            _write(a / "modules.txt", "Core\n")
            _write(b / "modules.txt", "Core\n")
            _write(a / "api.py", "import frappe\nfrappe.get_hooks('custom_hook')\n")
            _write(b / "api.py", "def hidden_endpoint():\n    return 1\n")
            doctype = b / "core" / "doctype" / "extra" / "extra.json"
            _write(doctype, _make_doctype_json("Extra", "Core", []))
            primary = _write(bench / "sites" / "primary" / "site_config.json",
                             '{"installed_apps":["frappe","optional"],"db_password":"never-cache-me"}')
            _write(bench / "sites" / "secondary" / "site_config.json", '{"installed_apps":["frappe"]}')
            engine = FrappeEngine(storage_dir=str(root / "storage"))
            try:
                engine.initialize([str(bench)])
                with patch.object(engine, "_parse_file_payload", side_effect=AssertionError("unexpected parse")):
                    info = engine.configure_editor("primary", ["frappe"], {"primary": ["optional"]})
                    self.assertEqual(info.source, "site_config")
                    self.assertFalse(engine.is_lsp_enabled(str(a / "api.py")))
                    self.assertFalse(engine.is_lsp_enabled(str(b / "api.py")))
                    with engine.editor_view():
                        self.assertIsNotNone(engine.get_doctype("Extra"))
                        self.assertTrue(engine.is_known_hook("custom_hook"))
                    engine.configure_editor("secondary", ["frappe"], {"primary": ["optional"]})
                    self.assertTrue(engine.is_lsp_enabled(str(b / "api.py")))
                    with engine.editor_view():
                        self.assertIsNone(engine.get_doctype("Extra"))
                        self.assertIsNone(engine.get_symbol("optional.api.hidden_endpoint"))
                    self.assertIsNotNone(engine.get_doctype("Extra"))
                    _write(primary, "{")
                    _write(primary.with_name("apps.txt"), "optional\n")
                    self.assertEqual(engine.configure_editor("primary", [], {}).source, "site_apps")
                    with engine.editor_view():
                        self.assertIn("optional", engine.get_snapshot().apps)
                        self.assertNotIn("frappe", engine.get_snapshot().apps)
                with self.assertRaises(SensitivePathError):
                    engine.get_text(str(primary))
                rows = engine._cache.load_all_files().values()
                self.assertFalse(any("never-cache-me" in row[4] for row in rows))
            finally:
                engine.close()

    def test_unified_index_reuses_python_payloads_and_prepares_hooks_on_write(self) -> None:
        from unittest.mock import patch
        from frappe_engine import bench_graph

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench = root / "bench"
            _write(bench / "sites" / "apps.txt", "frappe\n")
            app = bench / "apps" / "frappe" / "frappe"
            _write(app / "modules.txt", "Core\n")
            _write(app / "wrap.py", "import frappe\ndef hook(name):\n    return frappe.get_hooks(name)\n")
            caller = _write(app / "caller.py", "from frappe.wrap import hook\nhook('old_hook')\n")
            _write(app / "unrelated.py", "def separate():\n    pass\n")
            engine = FrappeEngine(storage_dir=str(root / "storage"))
            engine.initialize([str(bench)])
            engine.close()
            try:
                guarded_read = bench_graph.safe_read_text

                def reject_python_reads(path, *args, **kwargs):
                    if pathlib.Path(path).suffix == ".py":
                        raise AssertionError(f"Unexpected Python read: {path}")
                    return guarded_read(path, *args, **kwargs)

                with patch.object(bench_graph, "safe_read_text", side_effect=reject_python_reads):
                    snap = engine.initialize([str(bench)])
                    self.assertIsNotNone(snap.get_hook("old_hook"))
                    engine.set_buffer(str(caller), "from frappe.wrap import hook\nhook('live_hook')\n", "python", 1)
                    with patch.object(engine, "_build_python_tree_and_assets", side_effect=AssertionError("read rebuilt hooks")):
                        for _ in range(5):
                            self.assertTrue(engine.is_known_hook("live_hook"))
                            self.assertIsNone(engine.get_hook_info("old_hook"))
                            self.assertIs(engine.get_python_module("frappe.unrelated"),
                                          snap.get_python_module("frappe.unrelated"))
                    engine.remove_buffer(str(caller))
                    self.assertIsNotNone(engine.get_hook_info("old_hook"))
                assert engine.sqlite_store is not None
                with engine.sqlite_store.read_transaction() as conn:
                    tables = {
                        str(r[0])
                        for r in conn.execute("SELECT name FROM sqlite_schema WHERE type='table'")
                    }
                self.assertTrue({"files", "meta", "doctypes", "symbols", "search_fts"}.issubset(tables))
            finally:
                engine.close()

    def test_directory_changes_and_wrapper_edits_patch_only_related_records(self) -> None:
        from unittest.mock import patch
        from frappe_engine.security import normalize_path

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench = root / "bench"
            _write(bench / "sites/apps.txt", "frappe\n")
            app = bench / "apps/frappe/frappe"
            _write(app / "modules.txt", "Core\n")
            wrapper = _write(app / "wrapper.py", "import frappe\ndef reader(name):\n    return frappe.get_hooks(name)\n")
            caller = _write(app / "folder/caller.py", "from frappe.wrapper import reader\nreader('wrapped')\n")
            _write(app / "unrelated.py", "import frappe\nfrappe.get_hooks('unrelated')\n")
            engine = FrappeEngine(storage_dir=str(root / "storage"))
            try:
                first = engine.initialize([str(bench)])
                unrelated = first.get_hook("unrelated")
                self.assertIsNotNone(first.get_hook("wrapped"))
                with patch.object(engine, "_build_python_tree_and_assets", side_effect=AssertionError("full index rebuild")), (
                    patch.object(engine, "_parse_file_payload", wraps=engine._parse_file_payload)
                ) as parse:
                    _write(wrapper, "def reader(name):\n    return name\n")
                    affected = set()
                    updated = engine.reconcile_paths([str(wrapper)], [], reconciled=affected)
                    self.assertEqual(affected, {normalize_path(wrapper)})
                    self.assertEqual(parse.call_count, 1)
                    self.assertIs(updated.get_hook("unrelated"), unrelated)
                    self.assertIsNone(updated.get_hook("wrapped"))
                    self.assertIs(updated.get_python_module("frappe.folder.caller"),
                                  first.get_python_module("frappe.folder.caller"))
                    parse.reset_mock()
                    caller.unlink()
                    caller.parent.rmdir()
                    affected.clear()
                    updated = engine.reconcile_paths([], [str(caller.parent)], reconciled=affected)
                    self.assertEqual(affected, {normalize_path(caller)})
                    self.assertIsNone(updated.get_python_module("frappe.folder.caller"))
                    parse.assert_not_called()
                self.assertIsNotNone(first.get_hook("wrapped"))
            finally:
                engine.close()

    def test_prepared_schema_graph_and_diagnostics_survive_unchanged_reads(self) -> None:
        from unittest.mock import patch
        import lsp_server
        from frappe_engine.security import normalize_path

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench = root / "bench"
            _write(bench / "sites/apps.txt", "frappe\n")
            app = bench / "apps/frappe/frappe"
            _write(app / "modules.txt", "Core\n")
            note = _write(app / "core/doctype/note/note.json",
                          _make_doctype_json("Note", "Core", [{"fieldname": "title", "fieldtype": "Data"}]))
            document = _write(app / "core/doctype/task/task.json",
                              _make_doctype_json("Task", "Core", [{"fieldname": "note", "fieldtype": "Link", "options": "Note"}]))
            py_path = _write(app / "use.py", "import frappe\nfrappe.get_doc('Note', 'example')\n")
            engine = FrappeEngine(storage_dir=str(root / "storage"))
            try:
                engine.initialize([str(bench)])
                path = normalize_path(py_path)
                with patch.object(lsp_server.FRAPPE_PARSER, "engine", engine), engine.editor_view() as initial:
                    kwargs = lsp_server._build_engine_validation_kwargs(path)  # pylint: disable=protected-access
                    text, _ = engine.get_text(path)
                    res = lsp_server.DIAGNOSTICS_CONTROLLER.validate_disk_file_sync(
                        uri=py_path.as_uri(),
                        fs_path=path,
                        text=text,
                        **kwargs,
                    )
                    self.assertIsNotNone(res)
                    self.assertEqual(engine.get_doctype_graph("Note")["incoming"][0]["source_doctype"], "Task")
                    old_task = initial.editor_schemas.base["Task"]
                    _write(note, _make_doctype_json("Note", "Core", [{"fieldname": "priority", "fieldtype": "Int"}]))
                    engine.reconcile_paths([str(note)], [])
                    with engine.editor_view() as updated_view:
                        self.assertIs(updated_view.editor_schemas.base["Task"], old_task)
                        self.assertIn("priority", updated_view.editor_schemas.base["Note"].fields)
                        kwargs2 = lsp_server._build_engine_validation_kwargs(path)  # pylint: disable=protected-access
                        res2 = lsp_server.DIAGNOSTICS_CONTROLLER.validate_disk_file_sync(
                            uri=py_path.as_uri(),
                            fs_path=path,
                            text=text,
                            **kwargs2,
                        )
                        self.assertIsNotNone(res2)
                    self.assertTrue(document.exists())
            finally:
                engine.close()

    def test_diagnostics_refresh_old_syntax_results_from_sqlite(self) -> None:
        from unittest.mock import patch

        import lsp_server
        from frappe_engine.security import normalize_path

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _write(root / "sites/apps.txt", "frappe\n")
            init_file = _write(root / "apps/frappe/frappe/__init__.py", '__version__ = "16.0.0"\n')
            path = normalize_path(init_file)
            engine = FrappeEngine(storage_dir=str(root / "storage"))
            try:
                engine.initialize([str(root)])
                with patch.object(lsp_server.FRAPPE_PARSER, "engine", engine):
                    kwargs = lsp_server._build_engine_validation_kwargs(path)  # pylint: disable=protected-access
                    text, _ = engine.get_text(path)
                    res = lsp_server.DIAGNOSTICS_CONTROLLER.validate_disk_file_sync(
                        uri=init_file.as_uri(),
                        fs_path=path,
                        text=text,
                        **kwargs,
                    )
                    self.assertIsNotNone(res)
                    assert res is not None
                    self.assertEqual(list(res.findings), [])
            finally:
                engine.close()

    def test_metadata_stage_uses_filtered_sqlite_reads_and_site_schemas(self) -> None:
        from unittest.mock import patch
        from frappe_engine.bench_graph import CacheStore, METADATA_FILE_KINDS

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench = root / "bench"
            _write(bench / "sites/apps.txt", "frappe\nextra\n")
            _write(bench / "sites/selected/site_config.json", '{"installed_apps":["frappe"]}')
            frappe = bench / "apps/frappe/frappe"
            _write(frappe / "core/doctype/user/user.json", _make_doctype_json("User", "Core", []))
            _write(frappe / "core/report/user_summary/user_summary.json",
                   '{"report_name":"User Summary","module":"Core","report_type":"Script Report"}')
            _write(frappe / "fixtures/fields.json", json.dumps([
                {"doctype": "Custom Field", "dt": "User", "fieldname": "team_code", "fieldtype": "Data"},
            ]))
            _write(frappe / "api.py", "def endpoint():\n    pass\n")
            other = bench / "apps/extra/extra/core/doctype/other/other.json"
            _write(other, _make_doctype_json("Other", "Core", []))

            sql = []
            original_load = CacheStore.load_files

            def load(cache, kinds=(), *, exclude=False):
                sql.append((kinds, exclude))
                return original_load(cache, kinds, exclude=exclude)

            for mode in ("cold", "warm"):
                engine = FrappeEngine(storage_dir=str(root / "cache"))
                engine.configure_editor("selected", [], {})
                progress = []
                sql.clear()
                early = []

                def metadata_ready(bench_view, site_view, site):
                    self.assertEqual(sql, [(METADATA_FILE_KINDS, False)])
                    self.assertIn("Other", bench_view.doctypes)
                    self.assertNotIn("Other", site_view.doctypes)
                    self.assertEqual(site.site, "selected")
                    self.assertIn("User Summary", site_view.reports)
                    self.assertIn("team_code", site_view.editor_schemas.base["User"].fields)
                    self.assertFalse(site_view.source_index_ready)
                    self.assertIsNone(site_view.get_symbol("frappe.api.endpoint"))
                    early.append(site_view)

                try:
                    with patch.object(CacheStore, "load_files", load), patch.object(
                        engine, "_parse_file_payload", wraps=engine._parse_file_payload
                    ) as analyze:
                        result = engine.initialize([str(bench)], progress_cb=progress.append, metadata_ready_cb=metadata_ready)
                        self.assertEqual(analyze.call_count, 5 if mode == "cold" else 0)
                    self.assertEqual(len(early), 1)
                    self.assertEqual(sql, [(METADATA_FILE_KINDS, False), (METADATA_FILE_KINDS, True)])
                    self.assertTrue(result.source_index_ready)
                    self.assertIsNotNone(result.get_symbol("frappe.api.endpoint"))
                    if mode == "cold":
                        self.assertIn("Analyzing 5 app files...", progress)
                    else:
                        self.assertFalse(any(message.startswith("Analyzing ") for message in progress))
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
                self.assertEqual(SCHEMA_VERSION, 8)
                engine.initialize([str(bench)])
                self.assertEqual(engine.get_available_sites(), ["site1.local", "site2.local"])
                self.assertIn("my_app.patches.v1_0.init_data", engine.parse_patches_txt("my_app"))

                # The unified Python index merges live buffers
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


from unittest import mock as _mock
from tests._helpers import make_mini_bench


class TestBenchEngineVersionPrecedence(unittest.TestCase):
    def test_frappe_version_env_precedence_in_engine_initialize(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bench = make_mini_bench(pathlib.Path(td), frappe_ver="15.10.0")
            engine = FrappeEngine()
            with _mock.patch.dict(os.environ, {"FRAPPE_VERSION": "16"}):
                engine.initialize([str(bench)], configured_bench_path=str(bench))
                self.assertEqual(engine.get_frappe_major_version(), 16)

            # Explicit override beats env var
            engine2 = FrappeEngine()
            with _mock.patch.dict(os.environ, {"FRAPPE_VERSION": "16"}):
                engine2.initialize(
                    [str(bench)],
                    configured_bench_path=str(bench),
                    configured_frappe_version="15",
                )
                self.assertEqual(engine2.get_frappe_major_version(), 15)

if __name__ == "__main__":
    unittest.main()

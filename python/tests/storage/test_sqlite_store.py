"""Unit & concurrency tests for lean SQLite v7 + FTS5 storage layer (Plan 03-B.1)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import os
import pathlib
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from frappe_engine.dependency_tracking import (
    DependencyKind,
    DependencyObservation,
    DependencyStore,
)
from frappe_engine.storage.cache_store import DiagnosticCacheStore
from frappe_engine.storage.discovery import (
    IndexedFileKind,
    diff_discovered_files,
    partition_discovery_phases,
    scan_app_directory,
)
from frappe_engine.storage.invalidation import SqliteDependencyStore
from frappe_engine.storage.sqlite_store import (
    SCHEMA_VERSION,
    AppRow,
    DocTypeRow,
    EntitySearchKind,
    FieldRow,
    FileContribution,
    FileRow,
    HookRow,
    IncompatibleSchemaError,
    ParseStatus,
    PatchRow,
    ReferenceRow,
    ReportRow,
    SqliteStore,
    SymbolRow,
)


def _sample_contribution(file_path: str, app_id: str = "my_app", dt_name: str = "Sales Invoice") -> FileContribution:
    return FileContribution(
        file=FileRow(
            file_path=file_path,
            app_id=app_id,
            kind="doctype_json",
            rel_path="my_app/doctype/sales_invoice/sales_invoice.json",
            dev=1,
            ino=100,
            mtime_ns=123456789,
            size_bytes=512,
            content_digest="abc123",
            parse_status=ParseStatus.OK,
        ),
        doctypes=(
            DocTypeRow(
                file_path=file_path,
                doctype_name=dt_name,
                app_id=app_id,
                module="Accounts",
                issingle=False,
                istable=False,
                is_submittable=True,
                is_virtual=False,
                payload_json='{"name": "Sales Invoice"}',
            ),
        ),
        fields=(
            FieldRow(
                file_path=file_path,
                doctype_name=dt_name,
                field_ordinal=0,
                fieldname="customer",
                fieldtype="Link",
                label="Customer",
                options="Customer",
                reqd=True,
                fetch_from=None,
                meta_json="{}",
            ),
        ),
        symbols=(
            SymbolRow(
                file_path=file_path,
                ordinal=0,
                module_name="my_app.api",
                dotted_path="my_app.api.get_invoice",
                qualname="get_invoice",
                owner_class=None,
                kind="function",
                line=10,
                end_line=20,
                signature="(name: str)",
                is_whitelisted=True,
                allow_guest=False,
                meta_json="{}",
            ),
        ),
        hooks=(
            HookRow(
                file_path=file_path,
                ordinal=0,
                hook_name="doc_events",
                doctype_key=dt_name,
                event_name="validate",
                target_path="my_app.events.validate_invoice",
                target_kind="function",
                line=5,
                is_opaque=False,
            ),
        ),
        patches=(
            PatchRow(
                file_path=file_path,
                ordinal=0,
                app_id=app_id,
                phase="post_model_sync",
                execution_key="my_app.patches.v1.fix_invoices",
                module_identity="my_app.patches.v1.fix_invoices",
                line=2,
                is_inline=False,
            ),
        ),
        references=(
            ReferenceRow(
                file_path=file_path,
                ordinal=0,
                source_entity=dt_name,
                target_kind="doctype",
                target_key="Customer",
                role="link_field",
                certainty="exact",
                span_start=0,
                span_end=10,
            ),
        ),
    )


class TestSqliteStore(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = pathlib.Path(self._tmp.name) / "index.sqlite"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_schema_v7_creation_atomic_upsert_fts5_search_and_delete(self) -> None:
        store = SqliteStore(self.db_path)
        try:
            self.assertEqual(store.schema_version, SCHEMA_VERSION)
            store.upsert_app(
                AppRow(
                    app_id="my_app",
                    name="my_app",
                    root_path="/bench/apps/my_app",
                    kind="custom",
                    version="1.0.0",
                    discovered_order=0,
                )
            )
            fpath = "/bench/apps/my_app/my_app/doctype/sales_invoice/sales_invoice.json"
            store.upsert_file_contribution(_sample_contribution(fpath))

            # FTS5 search finds DocType, field, and whitelisted symbol
            dt_hits = store.search_fts("Sales Invoice", entity_kind=EntitySearchKind.DOCTYPE)
            self.assertEqual(len(dt_hits), 1)
            self.assertEqual(dt_hits[0]["entity_key"], "Sales Invoice")

            sym_hits = store.search_fts("get_invoice", entity_kind=EntitySearchKind.SYMBOL)
            self.assertEqual(len(sym_hits), 1)
            self.assertEqual(sym_hits[0]["entity_key"], "my_app.api.get_invoice")

            # Delete file removes all child rows and FTS entries atomically
            store.delete_file(fpath)
            self.assertEqual(store.search_fts("Sales Invoice"), [])
            self.assertEqual(store.get_file_stat_map(), {})
        finally:
            store.close()

    def test_safe_migration_rebuilds_v6_and_refuses_unknown_v99(self) -> None:
        # 1. Obsolete extension v6 database is rebuilt cleanly to v7
        conn = sqlite3.connect(self.db_path)
        conn.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
        conn.execute("INSERT INTO meta (key, value) VALUES ('schema_version', '6')")
        conn.execute("CREATE TABLE files (path TEXT PRIMARY KEY)")
        conn.commit()
        conn.close()

        store = SqliteStore(self.db_path)
        try:
            self.assertEqual(store.schema_version, 8)
        finally:
            store.close()

        # 2. Future v99 schema is refused cleanly WITHOUT destructive deletion
        future_db = pathlib.Path(self._tmp.name) / "future.sqlite"
        conn = sqlite3.connect(future_db)
        conn.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
        conn.execute("INSERT INTO meta (key, value) VALUES ('schema_version', '99')")
        conn.execute("CREATE TABLE keep_me (id INTEGER PRIMARY KEY)")
        conn.execute("INSERT INTO keep_me (id) VALUES (42)")
        conn.commit()
        conn.close()

        with self.assertRaises(IncompatibleSchemaError):
            SqliteStore(future_db)

        # Verify untouched
        conn = sqlite3.connect(future_db)
        val = conn.execute("SELECT id FROM keep_me").fetchone()
        conn.close()
        self.assertEqual(val, (42,))

    def test_stat_fast_path_skips_hashing_unchanged_files_and_detects_edits(self) -> None:
        app_root = pathlib.Path(self._tmp.name) / "my_app"
        (app_root / "my_app").mkdir(parents=True)
        py_file = app_root / "my_app" / "api.py"
        py_file.write_text("def hello():\n    return 1\n", encoding="utf-8")

        discovered = scan_app_directory("my_app", str(app_root))
        self.assertEqual(len(discovered), 1)
        fstat = discovered[0]

        # Cold scan: file is added
        cold = diff_discovered_files(discovered, {})
        self.assertEqual(len(cold.added), 1)
        self.assertEqual(cold.stat_fast_path_hits, 0)

        # Warm scan with matching (dev, ino, mtime_ns, size_bytes): ZERO hashing!
        cached = {
            fstat.file_path: (fstat.dev, fstat.ino, fstat.mtime_ns, fstat.size_bytes, "digest-1")
        }
        warm = diff_discovered_files(discovered, cached)
        self.assertEqual(warm.stat_fast_path_hits, 1)
        self.assertEqual(warm.hashed_count, 0)
        self.assertEqual(len(warm.unchanged), 1)
        self.assertEqual(len(warm.modified), 0)

        # Modify content -> size/mtime changes -> hashed and marked modified
        py_file.write_text("def hello():\n    return 2222\n", encoding="utf-8")
        discovered2 = scan_app_directory("my_app", str(app_root))
        edited = diff_discovered_files(discovered2, cached)
        self.assertEqual(edited.stat_fast_path_hits, 0)
        self.assertEqual(edited.hashed_count, 1)
        self.assertEqual(len(edited.modified), 1)

    def test_discovery_skips_sensitive_json_and_diff_uses_guarded_reads(self) -> None:
        from frappe_engine.storage.discovery import DiscoveredFileStat, IndexedFileKind

        app_root = pathlib.Path(self._tmp.name) / "sec_app"
        (app_root / "sec_app").mkdir(parents=True)
        (app_root / "sec_app" / "api.py").write_text("x = 1\n", encoding="utf-8")
        (app_root / "sec_app" / "site_config.json").write_text('{"db_password": "s"}', encoding="utf-8")
        (app_root / "sec_app" / "common_site_config.json").write_text('{"secret": "s"}', encoding="utf-8")
        (app_root / "sec_app" / "api_secret.json").write_text('{"k": "v"}', encoding="utf-8")
        (app_root / "sec_app" / "my_credentials.json").write_text('{"k": "v"}', encoding="utf-8")
        outside = pathlib.Path(self._tmp.name) / "outside.py"
        outside.write_text("secret = 1\n", encoding="utf-8")
        (app_root / "sec_app" / "escape.py").symlink_to(outside)

        discovered = scan_app_directory("sec_app", str(app_root))
        rel_paths = [d.rel_path for d in discovered]
        self.assertEqual(rel_paths, ["sec_app/api.py"])

        # Even if a sensitive path is passed directly into diff_discovered_files, it must not be hashed.
        secret_path = str(app_root / "sec_app" / "site_config.json")
        forged = [
            DiscoveredFileStat(
                file_path=secret_path,
                app_id="sec_app",
                rel_path="sec_app/site_config.json",
                kind=IndexedFileKind.JSON,
                dev=1,
                ino=1,
                mtime_ns=2,
                size_bytes=20,
            )
        ]
        diff = diff_discovered_files(
            forged,
            {secret_path: (1, 1, 1, 20, "old")},
            allowed_roots=(str(app_root),),
        )
        self.assertEqual(diff.hashed_count, 0)
        self.assertEqual(diff.modified, ())

    def test_sqlite_dependency_store_implements_c04_protocol(self) -> None:
        store = SqliteStore(self.db_path)
        try:
            dep_store = SqliteDependencyStore(store)
            self.assertIsInstance(dep_store, DependencyStore)

            obs = (
                DependencyObservation(DependencyKind.DOCTYPE, "Sales Invoice", "present", "sig1"),
                DependencyObservation(DependencyKind.SYMBOL, "my_app.api.fn", "absent", None),
            )
            dep_store.replace_dependencies("/a.py", obs)
            self.assertEqual(dep_store.get_observers(DependencyKind.DOCTYPE, "Sales Invoice"), frozenset({"/a.py"}))
            self.assertEqual(len(dep_store.get_dependencies("/a.py")), 2)

            # Replacing dependencies removes stale edges atomically
            dep_store.replace_dependencies(
                "/a.py",
                (DependencyObservation(DependencyKind.HOOK, "doc_events", "present", "h1"),),
            )
            self.assertEqual(dep_store.get_observers(DependencyKind.DOCTYPE, "Sales Invoice"), frozenset())
            self.assertEqual(dep_store.get_observers(DependencyKind.HOOK, "doc_events"), frozenset({"/a.py"}))

            dep_store.remove_observer("/a.py")
            self.assertEqual(dep_store.get_dependencies("/a.py"), ())
        finally:
            store.close()

    def test_diagnostic_cache_slot_caps_and_lru_pruning(self) -> None:
        store = SqliteStore(self.db_path)
        try:
            store.upsert_app(AppRow("my_app", "my_app", "/b/apps/my_app", "custom", None, 0))
            for idx in range(3):
                fp = f"/b/apps/my_app/f{idx}.py"
                store.upsert_file_contribution(_sample_contribution(fp))

            # Configure small 200-byte total cap and 120-byte per-slot cap to test pruning
            cache = DiagnosticCacheStore(store, max_slot_bytes=120, max_total_bytes=200)

            # Oversized slot (> 120 bytes) is rejected cleanly
            self.assertFalse(cache.write_slot("/b/apps/my_app/f0.py", "x" * 150))

            p1 = '{"d":"' + "a" * 80 + '"}'  # ~88 bytes
            p2 = '{"d":"' + "b" * 80 + '"}'  # ~88 bytes
            p3 = '{"d":"' + "c" * 80 + '"}'  # ~88 bytes

            self.assertTrue(cache.write_slot("/b/apps/my_app/f0.py", p1, expected_content_digest="abc123"))
            self.assertTrue(cache.write_slot("/b/apps/my_app/f1.py", p2, expected_content_digest="abc123"))
            # Third write exceeds 200 bytes -> prunes oldest slot (f0.py) deterministically!
            self.assertTrue(cache.write_slot("/b/apps/my_app/f2.py", p3, expected_content_digest="abc123"))

            self.assertIsNone(cache.read_slot("/b/apps/my_app/f0.py", expected_content_digest="abc123"))
            self.assertEqual(cache.read_slot("/b/apps/my_app/f1.py", expected_content_digest="abc123"), p2)
            self.assertEqual(cache.read_slot("/b/apps/my_app/f2.py", expected_content_digest="abc123"), p3)
            # Wrong content digest -> cache miss
            self.assertIsNone(cache.read_slot("/b/apps/my_app/f2.py", expected_content_digest="stale"))
        finally:
            store.close()

    def test_diagnostic_cache_store_evicts_least_recently_used_slot(self) -> None:
        import json

        store = SqliteStore(self.db_path)
        try:
            store.upsert_app(AppRow("my_app", "my_app", "/b/apps/my_app", "custom", None, 0))
            for i in range(3):
                store.upsert_file_contribution(
                    _sample_contribution(f"/b/apps/my_app/lru_{i}.py", dt_name=f"LruDT{i}")
                )

            cache = DiagnosticCacheStore(store, max_slot_bytes=120, max_total_bytes=200)
            p0 = json.dumps({"f": 0, "pad": "a" * 60})
            p1 = json.dumps({"f": 1, "pad": "b" * 60})
            p2 = json.dumps({"f": 2, "pad": "c" * 60})

            self.assertTrue(cache.write_slot("/b/apps/my_app/lru_0.py", p0, expected_content_digest="abc123"))
            self.assertTrue(cache.write_slot("/b/apps/my_app/lru_1.py", p1, expected_content_digest="abc123"))
            # Read lru_0 so lru_0 is MORE recently used than lru_1
            self.assertEqual(cache.read_slot("/b/apps/my_app/lru_0.py", expected_content_digest="abc123"), p0)
            # Writing lru_2 must evict lru_1 (least recently used), NOT lru_0
            self.assertTrue(cache.write_slot("/b/apps/my_app/lru_2.py", p2, expected_content_digest="abc123"))
            self.assertEqual(cache.read_slot("/b/apps/my_app/lru_0.py", expected_content_digest="abc123"), p0)
            self.assertIsNone(cache.read_slot("/b/apps/my_app/lru_1.py", expected_content_digest="abc123"))
            self.assertEqual(cache.read_slot("/b/apps/my_app/lru_2.py", expected_content_digest="abc123"), p2)
        finally:
            store.close()

    def test_sqlite_dependency_store_preserves_distinct_partitions(self) -> None:
        store = SqliteStore(self.db_path)
        try:
            dep_store = SqliteDependencyStore(store)
            obs = (
                DependencyObservation(DependencyKind.DOCTYPE, "Sales Order", "present", "sig-a", partition="site_a"),
                DependencyObservation(DependencyKind.DOCTYPE, "Sales Order", "present", "sig-b", partition="site_b"),
            )
            dep_store.replace_dependencies("/multi.py", obs)
            loaded = dep_store.get_dependencies("/multi.py")
            self.assertEqual(len(loaded), 2)
            self.assertEqual({o.partition for o in loaded}, {"site_a", "site_b"})
        finally:
            store.close()

    def test_concurrent_wal_reads_and_writes_are_safe(self) -> None:
        store = SqliteStore(self.db_path)
        try:
            store.upsert_app(AppRow("my_app", "my_app", "/b/apps/my_app", "custom", None, 0))

            def writer(i: int) -> None:
                fp = f"/b/apps/my_app/dt_{i}.json"
                store.upsert_file_contribution(_sample_contribution(fp, dt_name=f"DocType {i}"))

            def reader(_: int) -> int:
                return len(store.search_fts("DocType"))

            with ThreadPoolExecutor(max_workers=6) as pool:
                futs = [pool.submit(writer, i) for i in range(20)] + [
                    pool.submit(reader, i) for i in range(20)
                ]
                for fut in futs:
                    fut.result()

            self.assertEqual(len(store.get_file_stat_map()), 20)
        finally:
            store.close()

    def test_reports_indexing_and_two_phase_discovery_partitioning(self) -> None:
        store = SqliteStore(self.db_path)
        try:
            store.upsert_app(AppRow("my_app", "my_app", "/b/apps/my_app", "custom", None, 0))
            rp = "/b/apps/my_app/my_app/accounts/report/sales_register/sales_register.json"
            contrib = FileContribution(
                file=FileRow(rp, "my_app", "report_json", "my_app/accounts/report/sales_register/sales_register.json", 1, 5, 10, 100, "r1"),
                reports=(
                    ReportRow(
                        file_path=rp,
                        report_name="Sales Register",
                        app_id="my_app",
                        module="Accounts",
                        report_type="Script Report",
                        ref_doctype="Sales Invoice",
                        is_standard=True,
                        payload_json="{}",
                    ),
                ),
            )
            store.upsert_file_contribution(contrib)
            hits = store.search_fts("Sales Register", entity_kind=EntitySearchKind.REPORT)
            self.assertEqual(len(hits), 1)
            self.assertEqual(hits[0]["entity_key"], "Sales Register")

            # Overwriting with a renamed report removes the stale FTS row cleanly
            contrib2 = FileContribution(
                file=FileRow(rp, "my_app", "report_json", "my_app/accounts/report/sales_register/sales_register.json", 1, 5, 20, 110, "r2"),
                reports=(
                    ReportRow(
                        file_path=rp,
                        report_name="Updated Sales Register",
                        app_id="my_app",
                        module="Accounts",
                        report_type="Script Report",
                        ref_doctype="Sales Invoice",
                        is_standard=True,
                        payload_json="{}",
                    ),
                ),
            )
            store.upsert_file_contribution(contrib2)
            self.assertEqual(store.search_fts("Updated Sales Register", entity_kind=EntitySearchKind.REPORT)[0]["entity_key"], "Updated Sales Register")
            store.delete_file(rp)
            self.assertEqual(store.search_fts("Updated Sales Register", entity_kind=EntitySearchKind.REPORT), [])
        finally:
            store.close()

        # Two-phase discovery puts metadata (DocTypes, Reports, Customizations, Hooks, Patches) first
        app_root = pathlib.Path(self._tmp.name) / "phase_app"
        (app_root / "phase_app" / "doctype" / "order").mkdir(parents=True)
        (app_root / "phase_app" / "report" / "sales_rep").mkdir(parents=True)
        (app_root / "phase_app" / "doctype" / "order" / "order.json").write_text("{}", encoding="utf-8")
        (app_root / "phase_app" / "report" / "sales_rep" / "sales_rep.json").write_text("{}", encoding="utf-8")
        (app_root / "phase_app" / "hooks.py").write_text("app_name = 'phase_app'\n", encoding="utf-8")
        (app_root / "phase_app" / "patches.txt").write_text("phase_app.p1\n", encoding="utf-8")
        (app_root / "phase_app" / "utils.py").write_text("x = 1\n", encoding="utf-8")
        (app_root / "phase_app" / "client.js").write_text("console.log(1);\n", encoding="utf-8")

        discovered = scan_app_directory("phase_app", str(app_root))
        meta_phase, source_phase = partition_discovery_phases(discovered)
        meta_kinds = {f.kind for f in meta_phase}
        source_kinds = {f.kind for f in source_phase}
        self.assertEqual(
            meta_kinds,
            {
                IndexedFileKind.DOCTYPE_JSON,
                IndexedFileKind.REPORT_JSON,
                IndexedFileKind.HOOKS_PY,
                IndexedFileKind.PATCHES_TXT,
            },
        )
        self.assertEqual(source_kinds, {IndexedFileKind.PYTHON, IndexedFileKind.JAVASCRIPT})

    def test_integrated_memory_and_parity(self) -> None:
        """SIDX-T48: Verify stat fast-path, SHA-256 touch reuse, OverlayRegistry masking, SqliteDependencyStore population, and bounded memory."""
        import json
        import os
        import tracemalloc
        from frappe_engine.bench_graph import FrappeEngine
        from frappe_engine.diagnostics.engine_lookup import EngineLookupAdapter
        from frappe_lsp.diagnostics import LspDiagnosticsController

        bench = pathlib.Path(self._tmp.name) / "sidx_bench"
        storage = pathlib.Path(self._tmp.name) / "sidx_storage"
        (bench / "sites").mkdir(parents=True)
        (bench / "sites" / "apps.txt").write_text("demo_app\n", encoding="utf-8")
        pkg = bench / "apps" / "demo_app" / "demo_app"
        dt_dir = pkg / "core" / "doctype" / "widget"
        dt_dir.mkdir(parents=True)
        (pkg / "hooks.py").write_text('app_name = "demo_app"\n', encoding="utf-8")
        dt_json = dt_dir / "widget.json"
        dt_json.write_text(
            json.dumps(
                {
                    "doctype": "DocType",
                    "name": "Widget",
                    "module": "Core",
                    "fields": [{"fieldname": "title", "fieldtype": "Data", "reqd": 1}],
                }
            ),
            encoding="utf-8",
        )
        api_py = pkg / "api.py"
        api_py.write_text(
            'import frappe\n\ndef fetch():\n    return frappe.get_all("Widget", fields=["title"])\n',
            encoding="utf-8",
        )

        # 1. Cold start populates SQLite with (dev, ino, mtime_ns, size_bytes, content_digest)
        tracemalloc.start()
        try:
            engine = FrappeEngine(storage_dir=str(storage))
            engine.initialize([str(bench)], use_process_workers=False)
            self.assertGreaterEqual(engine.last_discovery_stats["parsed"], 3)

            # 2. Warm start hits (dev, ino, mtime_ns, size_bytes) stat fast-path with ZERO hashing/parsing
            engine2 = FrappeEngine(storage_dir=str(storage))
            engine2.initialize([str(bench)], use_process_workers=False)
            self.assertGreaterEqual(engine2.last_discovery_stats["stat_fast_path_hits"], 3)
            self.assertEqual(engine2.last_discovery_stats["sha256_verified"], 0)
            self.assertEqual(engine2.last_discovery_stats["parsed"], 0)

            # 3. Touching a file without changing content verifies SHA-256 and reuses cached payload without re-parsing
            st = os.stat(api_py)
            os.utime(api_py, ns=(st.st_atime_ns, st.st_mtime_ns + 5_000_000_000))
            engine3 = FrappeEngine(storage_dir=str(storage))
            engine3.initialize([str(bench)], use_process_workers=False)
            self.assertEqual(engine3.last_discovery_stats["sha256_verified"], 1)
            self.assertEqual(engine3.last_discovery_stats["sha256_reused"], 1)
            self.assertEqual(engine3.last_discovery_stats["parsed"], 0)

            # 4. OverlayRegistry masks unsaved DocType edits in SemanticQueryService without mutating SQLite
            self.assertIsNotNone(engine3.query_service)
            updated_json = json.dumps(
                {
                    "doctype": "DocType",
                    "name": "Widget",
                    "module": "Core",
                    "fields": [
                        {"fieldname": "title", "fieldtype": "Data", "reqd": 1},
                        {"fieldname": "unsaved_code", "fieldtype": "Data"},
                    ],
                }
            )
            engine3.set_buffer(str(dt_json), updated_json, "json", version=1)
            assert engine3.query_service is not None
            eff_res = engine3.query_service.get_effective_schema("Widget")
            self.assertIsNotNone(eff_res.value)
            assert eff_res.value is not None
            self.assertIn("unsaved_code", {f.fieldname for f in eff_res.value.fields})
            # SQLite on disk still holds only the committed field
            assert engine3.sqlite_store is not None
            with engine3.sqlite_store.read_transaction() as conn:
                disk_fields = {
                    str(r["fieldname"])
                    for r in conn.execute("SELECT fieldname FROM fields WHERE doctype_name = 'Widget'")
                }
            self.assertNotIn("unsaved_code", disk_fields)
            engine3.remove_buffer(str(dt_json))
            eff_after = engine3.query_service.get_effective_schema("Widget")
            assert eff_after.value is not None
            self.assertNotIn("unsaved_code", {f.fieldname for f in eff_after.value.fields})

            # 5. LspDiagnosticsController populates SqliteDependencyStore during validation
            ctrl = LspDiagnosticsController(
                sqlite_store=engine3.sqlite_store,
                cache_store=engine3.cache_store,
                dependency_store=engine3.dependency_store,
            )
            try:
                res = ctrl.validate_disk_file_sync(
                    uri=api_py.as_uri(),
                    fs_path=str(api_py),
                    text=api_py.read_text(encoding="utf-8"),
                    language_id="python",
                    app_name="demo_app",
                    rel_path="demo_app/api.py",
                    bench_identity=str(bench),
                    engine_epoch=1,
                    lookup=EngineLookupAdapter(engine3),
                )
                self.assertGreater(len(res.dependencies), 0)
                assert engine3.dependency_store is not None
                stored_deps = engine3.dependency_store.get_dependencies(str(api_py))
                self.assertGreater(len(stored_deps), 0)
            finally:
                ctrl.shutdown()

            _, peak_bytes = tracemalloc.get_traced_memory()
            self.assertLess(peak_bytes, 64 * 1024 * 1024)
        finally:
            tracemalloc.stop()


import json
import sqlite3 as _sqlite3
from frappe_engine.models import RefCertainty, RefRole, RefTargetKind
from frappe_engine.storage.discovery import IndexedFileKind, METADATA_FILE_KINDS, _classify_file
from frappe_engine.storage.sqlite_store import CommandRow, ModuleRow, ReferenceRow, SCHEMA_VERSION
from tests._helpers import make_mini_bench

class TestSqliteStoreCommandsAndModules(unittest.TestCase):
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
            conn = _sqlite3.connect(str(db_path))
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

    def test_sqlite_hooks_customizations_patches_populated_on_disk_and_preserved_in_overlay(self) -> None:
        from frappe_engine.bench_graph import FrappeEngine
        from frappe_engine.queries import QueryCoverage

        with tempfile.TemporaryDirectory() as tmpdir:
            bench = make_mini_bench(pathlib.Path(tmpdir))
            cache_dir = pathlib.Path(tmpdir) / "cache"
            engine = FrappeEngine(storage_dir=str(cache_dir))
            try:
                engine.initialize([str(bench)], force_reindex=True)
                qs = engine.query_service
                self.assertIsNotNone(qs)

                # 1. Disk ingestion populates SQLite hooks, customizations, patches
                de_res = qs.get_hooks("doc_events", doctype_key="Demo Doc")
                self.assertEqual(de_res.coverage, QueryCoverage.PRESENT)
                self.assertTrue(
                    any(h.target_path == "demo_app.api.on_validate" and h.event_name == "validate" for h in de_res.value)
                )

                ov_res = qs.get_hooks("override_doctype_class", doctype_key="Demo Doc")
                self.assertEqual(ov_res.coverage, QueryCoverage.PRESENT)
                self.assertTrue(
                    any(h.target_path == "demo_app.overrides.CustomDemoDoc" for h in ov_res.value)
                )

                eff_res = qs.get_effective_schema("Demo Doc")
                self.assertEqual(eff_res.coverage, QueryCoverage.PRESENT)
                field_names = {f.fieldname for f in eff_res.value.fields}
                self.assertIn("custom_tag", field_names)
                title_field = next(f for f in eff_res.value.fields if f.fieldname == "title")
                self.assertEqual(title_field.label, "Document Title")

                user_eff = qs.get_effective_schema("User")
                self.assertEqual(user_eff.coverage, QueryCoverage.PRESENT)
                self.assertIn("custom_badge", {f.fieldname for f in user_eff.value.fields})

                patch_res = qs.get_patches("demo_app")
                self.assertEqual(patch_res.coverage, QueryCoverage.PRESENT)
                self.assertEqual(
                    [p.module_identity for p in patch_res.value],
                    ["demo_app.patches.v1_init", "demo_app.patches.v2_backfill"],
                )

                # 2. Live overlays via set_buffer keep hooks, customizations, and patches faithful
                hooks_path = str(bench / "apps" / "demo_app" / "demo_app" / "hooks.py")
                engine.set_buffer(
                    hooks_path,
                    "app_name = 'demo_app'\n"
                    "doc_events = {'Demo Doc': {'on_submit': 'demo_app.api.on_submit_live'}}\n"
                    "override_doctype_class = {'Demo Doc': 'demo_app.overrides.LiveDemoDoc'}\n",
                    language_id="python",
                    version=1,
                )
                ov_live = qs.get_hooks("override_doctype_class", doctype_key="Demo Doc")
                self.assertEqual(ov_live.coverage, QueryCoverage.PRESENT)
                self.assertTrue(ov_live.from_overlay)
                self.assertTrue(any(h.target_path == "demo_app.overrides.LiveDemoDoc" for h in ov_live.value))

                fixture_path = str(bench / "apps" / "demo_app" / "demo_app" / "fixtures" / "custom_field.json")
                engine.set_buffer(
                    fixture_path,
                    json.dumps(
                        [
                            {
                                "doctype": "Custom Field",
                                "dt": "Demo Doc",
                                "fieldname": "custom_live_field",
                                "fieldtype": "Data",
                                "label": "Live Field",
                            }
                        ]
                    ),
                    language_id="json",
                    version=1,
                )
                eff_live = qs.get_effective_schema("Demo Doc")
                self.assertEqual(eff_live.coverage, QueryCoverage.PRESENT)
                self.assertTrue(eff_live.from_overlay)
                self.assertIn("custom_live_field", {f.fieldname for f in eff_live.value.fields})

                patches_path = str(bench / "apps" / "demo_app" / "demo_app" / "patches.txt")
                engine.set_buffer(
                    patches_path,
                    "[pre_model_sync]\ndemo_app.patches.v3_live\n",
                    language_id="plaintext",
                    version=1,
                )
                patch_live = qs.get_patches("demo_app")
                self.assertEqual(patch_live.coverage, QueryCoverage.PRESENT)
                self.assertTrue(patch_live.from_overlay)
                self.assertEqual([p.module_identity for p in patch_live.value], ["demo_app.patches.v3_live"])
            finally:
                engine.close()

if __name__ == "__main__":
    unittest.main()

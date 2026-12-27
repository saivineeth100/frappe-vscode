"""Incremental performance & memory smoke gate for SQLite v7 + FTS5 (SLA-1, SLA-2, SLA-4)."""

from __future__ import annotations

import pathlib
import statistics
import sys
import tempfile
import time
import tracemalloc
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from frappe_engine.queries import SemanticQueryService
from frappe_engine.storage.discovery import diff_discovered_files, scan_app_directory
from frappe_engine.storage.sqlite_store import (
    AppRow,
    DocTypeRow,
    EntitySearchKind,
    FieldRow,
    FileContribution,
    FileRow,
    SqliteStore,
    SymbolRow,
)


class TestStoragePerfSmoke(unittest.TestCase):
    def test_2000_file_cold_index_warm_stat_fast_path_and_fts5_p95(self) -> None:
        file_count = 2000
        with tempfile.TemporaryDirectory() as tmp:
            app_root = pathlib.Path(tmp) / "perf_app"
            pkg = app_root / "perf_app"
            pkg.mkdir(parents=True)

            # Create 2,000 synthetic source files on disk
            for i in range(file_count):
                if i % 5 == 0:
                    dt_dir = pkg / "doctype" / f"doc_{i}"
                    dt_dir.mkdir(parents=True, exist_ok=True)
                    (dt_dir / f"doc_{i}.json").write_text(
                        f'{{"doctype":"DocType","name":"Doc {i}","module":"Core","fields":[]}}',
                        encoding="utf-8",
                    )
                else:
                    sub = pkg / f"mod_{i // 100}"
                    sub.mkdir(exist_ok=True)
                    (sub / f"file_{i}.py").write_text(
                        f"def func_{i}(x):\n    return x + {i}\n", encoding="utf-8"
                    )

            db_path = pathlib.Path(tmp) / "perf.sqlite"
            store = SqliteStore(db_path)
            try:
                store.upsert_app(AppRow("perf_app", "perf_app", str(app_root), "custom", "1.0.0", 0))

                tracemalloc.start()
                t0 = time.perf_counter()
                discovered = scan_app_directory("perf_app", str(app_root))
                self.assertEqual(len(discovered), file_count)

                # Batch index contributions in 500-file chunks
                batch: list[FileContribution] = []
                for idx, item in enumerate(discovered):
                    dts = ()
                    flds = ()
                    syms = ()
                    if item.file_path.endswith(".json"):
                        dt_name = f"Doc {idx}"
                        dts = (DocTypeRow(item.file_path, dt_name, "perf_app", "Core", False, False, False, False, "{}"),)
                        flds = (FieldRow(item.file_path, dt_name, 0, f"field_{idx}", "Data", f"Field {idx}", None, False, None),)
                    else:
                        syms = (
                            SymbolRow(
                                item.file_path,
                                0,
                                f"perf_app.mod_{idx // 100}.file_{idx}",
                                f"perf_app.mod_{idx // 100}.file_{idx}.func_{idx}",
                                f"func_{idx}",
                                None,
                                "function",
                                1,
                                2,
                                "(x)",
                                idx % 10 == 0,
                                False,
                            ),
                        )
                    batch.append(
                        FileContribution(
                            file=FileRow(
                                item.file_path,
                                item.app_id,
                                item.kind.value,
                                item.rel_path,
                                item.dev,
                                item.ino,
                                item.mtime_ns,
                                item.size_bytes,
                                f"dig-{idx}",
                            ),
                            doctypes=dts,
                            fields=flds,
                            symbols=syms,
                        )
                    )
                    if len(batch) >= 500:
                        store.upsert_file_contributions_batch(batch)
                        batch.clear()
                if batch:
                    store.upsert_file_contributions_batch(batch)
                cold_elapsed = time.perf_counter() - t0
                _, peak_heap_bytes = tracemalloc.get_traced_memory()
                tracemalloc.stop()

                # Warm start: stat fast-path MUST hit 100% with ZERO SHA-256 hashing!
                t_warm = time.perf_counter()
                cached_stats = store.get_file_stat_map()
                discovered_warm = scan_app_directory("perf_app", str(app_root))
                diff = diff_discovered_files(discovered_warm, cached_stats)
                warm_elapsed = time.perf_counter() - t_warm

                self.assertEqual(diff.stat_fast_path_hits, file_count)
                self.assertEqual(diff.hashed_count, 0)
                self.assertEqual(len(diff.added), 0)
                self.assertEqual(len(diff.modified), 0)
                self.assertLess(warm_elapsed, 2.0, f"Warm start took {warm_elapsed:.3f}s (budget < 2.0s)")

                # FTS5 query p95 latency (SLA-2: <= 150 ms)
                qsvc = SemanticQueryService(store)
                latencies_ms: list[float] = []
                for q_idx in range(50):
                    ts = time.perf_counter()
                    hits = qsvc.search_entities(f"Doc {q_idx * 5}", entity_kind=EntitySearchKind.DOCTYPE, limit=20)
                    latencies_ms.append((time.perf_counter() - ts) * 1000.0)
                    self.assertGreaterEqual(len(hits.items), 1)

                latencies_ms.sort()
                p95_ms = latencies_ms[int(len(latencies_ms) * 0.95) - 1]
                self.assertLess(p95_ms, 150.0, f"FTS5 query p95={p95_ms:.2f}ms exceeded 150ms SLA-2")
                self.assertLess(cold_elapsed, 30.0, f"Cold 2k index took {cold_elapsed:.2f}s")
                self.assertLess(
                    peak_heap_bytes,
                    256 * 1024 * 1024,
                    f"Peak traced heap {peak_heap_bytes / (1024*1024):.1f} MiB exceeded 256 MiB smoke cap",
                )
            finally:
                store.close()


if __name__ == "__main__":
    unittest.main()

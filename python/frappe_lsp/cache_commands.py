"""F086 Cache & Index Management helpers (C05 / C11)."""

from __future__ import annotations

import os
from typing import Any

from lsp_common.native_bundle import load_js_parser
from frappe_engine.storage.cache_store import DiagnosticCacheStore
from frappe_engine.storage.sqlite_store import SqliteStore


def clear_diagnostic_cache(store: SqliteStore) -> dict[str, Any]:
    """Clear all ``diagnostics_json`` slots without wiping semantic index tables."""
    cleared = DiagnosticCacheStore(store).clear_all_slots()
    return {"ok": True, "clearedSlots": cleared}


def _db_and_wal_bytes(store: SqliteStore) -> int:
    total = 0
    db_path = getattr(store, "db_path", None)
    if not db_path:
        return 0
    base = os.fspath(db_path)
    for candidate in (base, f"{base}-wal", f"{base}-shm"):
        try:
            if os.path.isfile(candidate):
                total += os.path.getsize(candidate)
        except OSError:
            continue
    return total


def collect_index_statistics(
    store: SqliteStore | None,
    *,
    engine: Any | None = None,
    coverage: str = "complete",
) -> dict[str, Any]:
    """Collect file/DocType/symbol counts, DB+WAL size, coverage, and parser availability."""
    if store is None and engine is not None:
        store = getattr(engine, "sqlite_store", None)

    file_count = 0
    doctype_count = 0
    symbol_count = 0
    diag_slots = 0
    diag_bytes = 0
    db_size_bytes = 0

    if store is not None:
        with store.read_transaction() as conn:
            file_count = int(conn.execute("SELECT COUNT(*) FROM files").fetchone()[0])
            doctype_count = int(conn.execute("SELECT COUNT(*) FROM doctypes").fetchone()[0])
            symbol_count = int(conn.execute("SELECT COUNT(*) FROM symbols").fetchone()[0])
            row = conn.execute(
                "SELECT COUNT(*), COALESCE(SUM(diagnostics_size), 0) FROM files WHERE diagnostics_json IS NOT NULL"
            ).fetchone()
            diag_slots = int(row[0])
            diag_bytes = int(row[1])
        db_size_bytes = _db_and_wal_bytes(store)
    else:
        coverage = "unavailable"

    return {
        "fileCount": file_count,
        "docTypeCount": doctype_count,
        "symbolCount": symbol_count,
        "diagnosticSlots": diag_slots,
        "diagnosticBytes": diag_bytes,
        "dbSizeBytes": db_size_bytes,
        "coverage": coverage,
        "parsers": {
            "python": "parso",
            "treeSitterJsAvailable": bool(load_js_parser().available),
        },
    }

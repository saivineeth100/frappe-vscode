"""F086 Cache & Index Management helpers (C05 / C11)."""

from __future__ import annotations

import os
from typing import Any

from lsp_common.native_bundle import load_js_parser
from frappe_engine.storage.sqlite_store import MetaKey, SqliteStore


def clear_diagnostic_cache(store: SqliteStore) -> dict[str, Any]:
    """Clear all ``diagnostics_json`` slots without wiping semantic index tables."""
    with store.write_transaction() as conn:
        cur = conn.execute(
            """
            UPDATE files
            SET diagnostics_json = NULL,
                diagnostics_size = 0,
                diagnostics_write_seq = NULL
            WHERE diagnostics_json IS NOT NULL OR diagnostics_size != 0
            """
        )
        cleared = cur.rowcount if cur.rowcount is not None and cur.rowcount >= 0 else 0
        conn.execute(
            "INSERT OR REPLACE INTO meta (key, value) VALUES (?, '0')",
            (MetaKey.DIAGNOSTICS_TOTAL_BYTES.value,),
        )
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
    elif engine is not None:
        snap = engine.get_snapshot()
        file_count = len(snap.file_index)
        doctype_count = len(snap.doctypes)
        symbol_count = sum(
            len(m.functions) + len(m.classes) for m in snap.modules.values()
        )
        coverage = "complete" if snap.source_index_ready else "metadata"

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

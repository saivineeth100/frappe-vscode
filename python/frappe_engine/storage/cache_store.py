"""Lazy diagnostic cache slot reader/writer with 1 MiB/slot & 512 MiB total LRU pruning (C05)."""

from __future__ import annotations

from collections import OrderedDict
import threading

from .sqlite_store import MetaKey, SqliteStore

DEFAULT_MAX_SLOT_BYTES = 1_048_576  # 1 MiB per file slot (SLA-5)
DEFAULT_MAX_TOTAL_BYTES = 536_870_912  # 512 MiB total diagnostic payload cap (SLA-5)
_PRUNE_BATCH_SIZE = 64
_MAX_PENDING_TOUCHES = 4096


class DiagnosticCacheStore:
    """Bounded diagnostic slot persistence on top of :class:`SqliteStore`.

    Only eligible accepted complete disk results may be written here (admitted
    by ``C11``); MCP and CI may read eligible slots but never write them.
    """

    def __init__(
        self,
        store: SqliteStore,
        *,
        max_slot_bytes: int = DEFAULT_MAX_SLOT_BYTES,
        max_total_bytes: int = DEFAULT_MAX_TOTAL_BYTES,
    ) -> None:
        self._store = store
        self._max_slot_bytes = max(1, max_slot_bytes)
        self._max_total_bytes = max(self._max_slot_bytes, max_total_bytes)
        self._touch_lock = threading.Lock()
        self._touched_paths: OrderedDict[str, None] = OrderedDict()

    def _record_touch(self, file_path: str) -> None:
        """Record a deduplicated LRU touch (caller must hold `_touch_lock`)."""
        self._touched_paths[file_path] = None
        self._touched_paths.move_to_end(file_path)
        while len(self._touched_paths) > _MAX_PENDING_TOUCHES:
            self._touched_paths.popitem(last=False)

    def read_slot(
        self,
        file_path: str,
        *,
        expected_content_digest: str | None = None,
    ) -> str | None:
        """Lazily read one diagnostic cache slot if present and matching *expected_content_digest*."""
        with self._store.read_transaction() as conn:
            row = conn.execute(
                """
                SELECT content_digest, diagnostics_json, diagnostics_size
                FROM files
                WHERE file_path = ?
                """,
                (file_path,),
            ).fetchone()
            if row is None or row["diagnostics_json"] is None:
                return None
            if expected_content_digest is not None and row["content_digest"] != expected_content_digest:
                return None
            payload = str(row["diagnostics_json"])
        # Record deduplicated access recency in memory (zero WAL writes on hot reads; flushed on prune).
        with self._touch_lock:
            self._record_touch(file_path)
        return payload

    def write_slot(
        self,
        file_path: str,
        payload_json: str,
        *,
        expected_content_digest: str | None = None,
        expected_epoch: int | None = None,
        expected_revision: int | None = None,
    ) -> bool:
        """Atomically persist one diagnostic slot with size caps and deterministic LRU pruning.

        Returns ``True`` when the slot was persisted, ``False`` if rejected by
        size caps, missing file row, or stale epoch/revision/content_digest guard.
        """
        encoded_size = len(payload_json.encode("utf-8"))
        if encoded_size > self._max_slot_bytes or encoded_size > self._max_total_bytes:
            return False

        # Snapshot deduplicated touches; pop ONLY after the write transaction commits.
        with self._touch_lock:
            pending_touches = list(self._touched_paths.keys())

        committed = False
        with self._store.write_transaction() as conn:
            meta_rows = dict(
                conn.execute(
                    "SELECT key, value FROM meta WHERE key IN (?, ?, ?, ?)",
                    (
                        MetaKey.DIAGNOSTICS_INDEX_EPOCH.value,
                        MetaKey.DIAGNOSTICS_INDEX_REVISION.value,
                        MetaKey.DIAGNOSTICS_TOTAL_BYTES.value,
                        MetaKey.DIAGNOSTICS_NEXT_WRITE_SEQ.value,
                    ),
                ).fetchall()
            )
            cur_epoch = int(meta_rows.get(MetaKey.DIAGNOSTICS_INDEX_EPOCH.value, "1"))
            cur_rev = int(meta_rows.get(MetaKey.DIAGNOSTICS_INDEX_REVISION.value, "0"))
            total_bytes = int(meta_rows.get(MetaKey.DIAGNOSTICS_TOTAL_BYTES.value, "0"))
            next_seq = int(meta_rows.get(MetaKey.DIAGNOSTICS_NEXT_WRITE_SEQ.value, "1"))

            if expected_epoch is not None and cur_epoch != expected_epoch:
                return False
            if expected_revision is not None and cur_rev != expected_revision:
                return False

            row = conn.execute(
                "SELECT content_digest, diagnostics_size FROM files WHERE file_path = ?",
                (file_path,),
            ).fetchone()
            if row is None:
                return False
            if expected_content_digest is not None and row["content_digest"] != expected_content_digest:
                return False

            # Flush recent read touches before pruning so eviction is genuine LRU.
            for touched_path in pending_touches:
                if touched_path == file_path:
                    continue
                conn.execute(
                    """
                    UPDATE files
                    SET diagnostics_write_seq = ?
                    WHERE file_path = ? AND diagnostics_json IS NOT NULL
                    """,
                    (next_seq, touched_path),
                )
                next_seq += 1

            prev_size = int(row["diagnostics_size"] or 0)
            projected_total = max(0, total_bytes - prev_size) + encoded_size

            # Deterministically prune least-recently-used slots (by diagnostics_write_seq ASC, file_path ASC)
            while projected_total > self._max_total_bytes:
                victims = conn.execute(
                    """
                    SELECT file_path, diagnostics_size
                    FROM files
                    WHERE diagnostics_json IS NOT NULL AND file_path != ?
                    ORDER BY diagnostics_write_seq ASC, file_path ASC
                    LIMIT ?
                    """,
                    (file_path, _PRUNE_BATCH_SIZE),
                ).fetchall()
                if not victims:
                    return False
                for v in victims:
                    if projected_total <= self._max_total_bytes:
                        break
                    v_size = int(v["diagnostics_size"] or 0)
                    conn.execute(
                        """
                        UPDATE files
                        SET diagnostics_json = NULL,
                            diagnostics_size = 0,
                            diagnostics_write_seq = NULL
                        WHERE file_path = ?
                        """,
                        (v["file_path"],),
                    )
                    projected_total = max(0, projected_total - v_size)

            conn.execute(
                """
                UPDATE files
                SET diagnostics_json = ?,
                    diagnostics_size = ?,
                    diagnostics_write_seq = ?
                WHERE file_path = ?
                """,
                (payload_json, encoded_size, next_seq, file_path),
            )
            conn.executemany(
                "INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
                (
                    (MetaKey.DIAGNOSTICS_TOTAL_BYTES.value, str(projected_total)),
                    (MetaKey.DIAGNOSTICS_NEXT_WRITE_SEQ.value, str(next_seq + 1)),
                ),
            )
            committed = True

        if committed and pending_touches:
            with self._touch_lock:
                for touched_path in pending_touches:
                    self._touched_paths.pop(touched_path, None)
        return committed

    def clear_slot(self, file_path: str) -> None:
        """Clear a single file's diagnostic slot and reconcile total byte accounting."""
        with self._store.write_transaction() as conn:
            row = conn.execute(
                "SELECT diagnostics_size FROM files WHERE file_path = ?", (file_path,)
            ).fetchone()
            if row is None or not row["diagnostics_size"]:
                return
            prev_size = int(row["diagnostics_size"])
            total_row = conn.execute(
                "SELECT value FROM meta WHERE key = ?",
                (MetaKey.DIAGNOSTICS_TOTAL_BYTES.value,),
            ).fetchone()
            prev_total = int(total_row[0]) if total_row else 0
            conn.execute(
                """
                UPDATE files
                SET diagnostics_json = NULL,
                    diagnostics_size = 0,
                    diagnostics_write_seq = NULL
                WHERE file_path = ?
                """,
                (file_path,),
            )
            conn.execute(
                "INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
                (MetaKey.DIAGNOSTICS_TOTAL_BYTES.value, str(max(0, prev_total - prev_size))),
            )

    def clear_all_slots(self) -> int:
        """Clear all diagnostic slots while preserving all semantic index tables."""
        with self._store.write_transaction() as conn:
            cur = conn.execute(
                """
                UPDATE files
                SET diagnostics_json = NULL,
                    diagnostics_size = 0,
                    diagnostics_write_seq = NULL
                WHERE diagnostics_json IS NOT NULL
                """
            )
            conn.execute(
                "INSERT OR REPLACE INTO meta (key, value) VALUES (?, '0')",
                (MetaKey.DIAGNOSTICS_TOTAL_BYTES.value,),
            )
            return int(cur.rowcount)

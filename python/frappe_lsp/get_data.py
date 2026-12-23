"""Bounded paginated internal wire for ``frappe/get_data`` (C03 / SLA-6).

Supports ``app-summary``, ``children``, and ``search`` data types bounded by:
- Max 200 items or 1 MiB per page
- Max 32 active cursors per session (LRU eviction)
- 60-second cursor TTL
- Generation check rejecting stale cursors cleanly
"""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
import json
import secrets
import threading
import time
from typing import Any

DEFAULT_MAX_ITEMS_PER_PAGE = 200
DEFAULT_MAX_PAGE_BYTES = 1024 * 1024  # 1 MiB
DEFAULT_MAX_CURSORS = 32
DEFAULT_CURSOR_TTL_S = 60.0


@dataclass(slots=True)
class _CursorEntry:
    cursor_id: str
    generation: int
    data_type: str
    offset: int
    created_at: float
    last_used: float


class PaginatedDataCursorStore:
    """In-memory bounded cursor store for ``frappe/get_data`` pagination."""

    def __init__(
        self,
        *,
        max_items_per_page: int = DEFAULT_MAX_ITEMS_PER_PAGE,
        max_page_bytes: int = DEFAULT_MAX_PAGE_BYTES,
        max_cursors: int = DEFAULT_MAX_CURSORS,
        ttl_seconds: float = DEFAULT_CURSOR_TTL_S,
    ) -> None:
        self._max_items = max(1, max_items_per_page)
        self._max_bytes = max(256, max_page_bytes)
        self._max_cursors = max(1, max_cursors)
        self._ttl_s = max(1.0, ttl_seconds)
        self._lock = threading.Lock()
        self._cursors: OrderedDict[str, _CursorEntry] = OrderedDict()

    def _prune_locked(self, now: float) -> None:
        expired = [
            cid
            for cid, entry in self._cursors.items()
            if (now - entry.last_used) > self._ttl_s
        ]
        for cid in expired:
            self._cursors.pop(cid, None)
        while len(self._cursors) > self._max_cursors:
            self._cursors.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._cursors.clear()

    def paginate(
        self,
        *,
        generation: int,
        data_type: str,
        items: list[dict[str, Any]],
        cursor: str | None = None,
        coverage: str = "complete",
    ) -> dict[str, Any]:
        """Slice *items* into one bounded page and issue/advance an opaque cursor."""
        now = time.monotonic()
        offset = 0

        with self._lock:
            self._prune_locked(now)
            if cursor is not None:
                entry = self._cursors.pop(cursor, None)
                if entry is None:
                    raise ValueError("Unknown or expired cursor")
                if entry.generation != generation or entry.data_type != data_type:
                    raise ValueError("Stale cursor generation or mismatched dataType")
                offset = entry.offset

        page: list[dict[str, Any]] = []
        used_bytes = 0
        total = len(items)
        idx = offset
        while idx < total and len(page) < self._max_items:
            encoded = json.dumps(items[idx], separators=(",", ":"), ensure_ascii=False).encode("utf-8")
            if page and (used_bytes + len(encoded) + 2) > self._max_bytes:
                break
            page.append(items[idx])
            used_bytes += len(encoded) + 2
            idx += 1

        next_cursor: str | None = None
        if idx < total:
            next_cursor = secrets.token_urlsafe(16)
            with self._lock:
                self._prune_locked(now)
                self._cursors[next_cursor] = _CursorEntry(
                    cursor_id=next_cursor,
                    generation=generation,
                    data_type=data_type,
                    offset=idx,
                    created_at=now,
                    last_used=now,
                )
                self._cursors.move_to_end(next_cursor)
                self._prune_locked(now)

        return {
            "generation": generation,
            "items": page,
            "nextCursor": next_cursor,
            "coverage": coverage,
            "counts": {
                "total": total,
                "returned": len(page),
                "remaining": max(0, total - idx),
            },
        }

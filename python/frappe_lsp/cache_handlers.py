"""Modular LSP feature registrar for F086 cache, index statistics, and site metadata handlers."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

from .cache_commands import clear_diagnostic_cache, collect_index_statistics


def register_cache_handlers(
    lsp_server: Any,
    *,
    diagnostics_controller: Any,
    get_engine: Callable[[], Any],
    on_cache_cleared: Callable[[], None] | None = None,
) -> None:
    """Register F086 cache & index management LSP custom requests on *lsp_server*."""

    @lsp_server.feature("frappe/clearDiagnosticCache")
    async def clear_diagnostic_cache_handler(_params: Any = None) -> dict[str, Any]:
        """Clear diagnostic cache slots without wiping indexed DocTypes/symbols (F086)."""
        engine = get_engine()
        store = getattr(diagnostics_controller, "_sqlite_store", None) or getattr(
            engine, "sqlite_store", None
        )
        result = (
            await asyncio.to_thread(clear_diagnostic_cache, store)
            if store is not None
            else {"ok": True, "clearedSlots": 0}
        )
        if on_cache_cleared is not None:
            on_cache_cleared()
        return result

    @lsp_server.feature("frappe/indexStatistics")
    async def index_statistics_handler(_params: Any = None) -> dict[str, Any]:
        """Return index counts, DB+WAL size, coverage, and parser availability (F086)."""
        engine = get_engine()
        store = getattr(diagnostics_controller, "_sqlite_store", None) or getattr(
            engine, "sqlite_store", None
        )
        return await asyncio.to_thread(collect_index_statistics, store, engine=engine)

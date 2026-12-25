"""LSP handler registration for Bench data, watcher reconciliation, refresh, reindex & editor config (Plan 10b.5)."""

from __future__ import annotations

import asyncio
from typing import Any, Callable

from pygls import uris

from frappe_lsp.get_data import PaginatedDataCursorStore, execute_get_data


def _editor_preferences(params: Any) -> tuple[Any, list[str], dict[str, list[str]]]:
    def get(value: Any, key: str, default: Any = None) -> Any:
        return value.get(key, default) if isinstance(value, dict) else getattr(value, key, default)

    def names(value: Any) -> list[str]:
        return [name for name in value if isinstance(name, str)] if isinstance(value, (list, tuple)) else []

    site = get(params, "site")
    disabled = names(get(params, "disabledApps"))
    raw = get(params, "disabledBySite", ())
    by_site = {
        get(entry, "site"): names(get(entry, "apps"))
        for entry in raw or ()
        if isinstance(get(entry, "site"), str)
    }
    return site, disabled, by_site


def register_bench_handlers(
    lsp_server: Any,
    *,
    frappe_parser: Any,
    tool_server: Any,
    diagnostics_controller: Any,
    get_workspace_roots: Callable[[], list[str]],
    get_parser_task: Callable[[], asyncio.Task | None],
    set_parser_task: Callable[[asyncio.Task], None],
    run_parser_init: Callable[..., Any],
    refresh_editor_results: Callable[..., None],
    refresh_changed_inputs: Callable[..., None],
    clear_problems: Callable[[str], None],
    ready_doc: Callable[..., Any],
    semantic_results: dict[str, Any],
    on_host_config_updated: Callable[[], None] | None = None,
) -> tuple[PaginatedDataCursorStore, dict[str, Any]]:
    """Register bench data, filesystem watcher, refresh/reindex, sites, semantic tokens & editor config handlers."""
    cursor_store = PaginatedDataCursorStore()

    @lsp_server.feature("frappe/get_data")
    async def send_frappe_data(params: Any) -> Any:
        return await asyncio.to_thread(
            execute_get_data,
            frappe_parser.engine,
            cursor_store,
            params,
            legacy_apps_getter=lambda: list(frappe_parser.FrappeApps.values()),
        )

    @lsp_server.feature("frappe/filesChanged")
    async def on_files_changed(params: Any) -> None:
        """Incrementally reconcile filesystem changes reported by the VS Code watcher."""
        def field(name: str) -> Any:
            return params.get(name) if isinstance(params, dict) else getattr(params, name, None)

        changed = [p for p in field("changed") or () if isinstance(p, str)]
        deleted = [p for p in field("deleted") or () if isinstance(p, str)]
        if not changed and not deleted:
            return
        engine = frappe_parser.engine
        old_site = engine.site_context
        with engine.editor_view() as before_view:
            pass
        before_snap = engine.get_snapshot()
        before_dto_rev = before_snap.dto_revision
        before_hooks_rev = before_snap.hooks_revision
        touched: set[str] = set()
        snapshot = await asyncio.to_thread(engine.reconcile_paths, changed, deleted, reconciled=touched)
        await asyncio.to_thread(frappe_parser.sync_from_snapshot, snapshot)
        with engine.editor_view() as after_view:
            pass
        if old_site != engine.site_context or bool(before_view.doctypes) != bool(after_view.doctypes):
            refresh_editor_results()
        else:
            for path in touched:
                if path not in snapshot.file_index:
                    if uri := uris.from_fs_path(path):
                        clear_problems(uri)
            refresh_changed_inputs(before_view, after_view, touched)
        if snapshot.dto_revision != before_dto_rev or snapshot.hooks_revision != before_hooks_rev:
            lsp_server.protocol.notify(
                "frappe/parser_initialized",
                {
                    "appCount": len(frappe_parser.FrappeApps),
                    "docTypeCount": len(frappe_parser.FrappeDocTypes),
                    "mode": snapshot.discovery.mode,
                },
            )

    @lsp_server.feature("frappe/refresh")
    async def refresh_frappe_data(_params: Any = None) -> None:
        """Re-index Frappe apps without restarting the language server process."""
        bench_location = tool_server.global_settings.get("benchLocation")
        if not bench_location and not get_workspace_roots():
            tool_server.log_warning("No benchLocation or workspace root; cannot refresh.")
            lsp_server.protocol.notify(
                "frappe/parser_initialized", {"appCount": 0, "docTypeCount": 0}
            )
            return
        active = get_parser_task()
        if active and not active.done():
            return
        set_parser_task(asyncio.create_task(run_parser_init(bench_location)))

    @lsp_server.feature("frappe/reindex")
    async def reindex_bench(_params: Any = None) -> dict[str, bool]:
        """Replace the SQLite cache from disk and acknowledge when it is ready."""
        while (active := get_parser_task()) and not active.done():
            await asyncio.shield(active)
        location = tool_server.global_settings.get("benchLocation")
        if not location and not get_workspace_roots():
            return {"ok": False}
        task = asyncio.create_task(run_parser_init(location, force_reindex=True))
        set_parser_task(task)
        return {"ok": await asyncio.shield(task)}

    @lsp_server.feature("frappe/availableSites")
    async def get_available_sites_handler(_params: Any = None) -> dict[str, Any]:
        disc = frappe_parser.engine.get_snapshot().discovery
        sites = frappe_parser.engine.get_available_sites()
        return {
            "defaultSite": disc.default_site,
            "sites": sites,
        }

    @lsp_server.feature("frappe/semanticTokens")
    async def provide_frappe_semantic_tokens(params: Any) -> dict[str, Any]:
        def param(name: str) -> Any:
            return params.get(name) if isinstance(params, dict) else getattr(params, name, None)

        uri = param("uri")
        if not isinstance(uri, str) or not uri:
            return {"tokens": []}
        doc = await ready_doc(uri, require_source=True)
        version, result = semantic_results.get(uri, (None, {"tokens": []}))
        return result if doc and param("version") in (None, version) else {"tokens": []}

    @lsp_server.feature("frappe/configureEditor")
    async def configure_editor(params: Any) -> dict[str, Any] | None:
        site, disabled, by_site = _editor_preferences(params)
        await asyncio.to_thread(frappe_parser.engine.configure_editor, site, disabled, by_site)
        diag_cfg = params.get("diagnostics") if isinstance(params, dict) else getattr(params, "diagnostics", None)
        diag_issues = (
            params.get("diagnosticsIssues")
            if isinstance(params, dict)
            else getattr(params, "diagnosticsIssues", None)
        )
        inlay_enabled = (
            params.get("inlayHintsEnabled")
            if isinstance(params, dict)
            else getattr(params, "inlayHintsEnabled", None)
        )
        if isinstance(inlay_enabled, bool):
            tool_server.global_settings["inlayHints.enabled"] = inlay_enabled
        revision = params.get("revision", 0) if isinstance(params, dict) else getattr(params, "revision", 0)
        ack = diagnostics_controller.update_host_config(
            diag_cfg if isinstance(diag_cfg, dict) else None,
            site_name=site,
            revision=revision if isinstance(revision, int) else 0,
            host_issues=diag_issues if isinstance(diag_issues, list) else None,
        )
        if on_host_config_updated is not None:
            on_host_config_updated()
        refresh_editor_results()
        return ack

    return cursor_store, {
        "provide_frappe_semantic_tokens": provide_frappe_semantic_tokens,
        "configure_editor": configure_editor,
    }

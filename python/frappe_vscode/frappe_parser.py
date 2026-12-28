"""Thin LSP/TreeView adapter over headless :class:`frappe_engine.FrappeEngine`."""

from __future__ import annotations

import asyncio
import os
import time
from collections import OrderedDict
from collections.abc import Sequence

import lsprotocol.types as lsp

from frappe_engine import WorkspaceState, FrappeEngine, SchemaMerger, classify_app_kind
from frappe_engine.registry import LAYOUT_FIELD_TYPES as _LAYOUT_FIELD_TYPES
from frappe_vscode.models.frappe_app import (
    FrappeApp,
    FrappeDocType,
    FrappeDocTypeField,
    FrappeHook,
    FrappeHookCallSite,
    FrappeHookUsage,
    FrappeModule,
    FrappeReport,
)


def _log(
    lsp_server, message: str, msg_type: lsp.MessageType = lsp.MessageType.Info
) -> None:
    if lsp_server is not None:
        lsp_server.window_log_message(
            lsp.LogMessageParams(type=msg_type, message=message)
        )


def get_directories_os_scandir(path: str) -> list[str]:
    directories: list[str] = []
    if not os.path.exists(path):
        return directories
    for entry in os.scandir(path):
        if entry.is_dir() and not entry.name.startswith("__"):
            directories.append(entry.name)
    return directories


def get_ordered_dict(mapping: OrderedDict) -> OrderedDict:
    return OrderedDict(sorted(mapping.items()))


class FrappeParser:
    """Adapter preserving existing TreeView/completion DTOs atop FrappeEngine."""

    FrappeApps: dict[str, FrappeApp]
    FrappeDocTypes: dict[str, FrappeDocType]
    FrappeDocTypeNames: OrderedDict[str, str]
    BenchLocation: str | None

    def __init__(self, engine: FrappeEngine | None = None) -> None:
        self.engine = engine or FrappeEngine()
        self.FrappeApps = OrderedDict()
        self.FrappeDocTypeNames = OrderedDict()
        self.FrappeDocTypes = {}
        self.BenchLocation = None
        self._last_dto_revision: int = -1
        self._last_cust_revision: int = -1
        self._last_hooks_revision: int = -1
        self._merger = SchemaMerger(self.engine)

    def sync_from_snapshot(self, snapshot: WorkspaceState | None = None, *, force: bool = False) -> None:
        snap = snapshot or self.engine.get_snapshot()
        if (
            not force
            and snap.dto_revision == self._last_dto_revision
            and snap.customization_revision == self._last_cust_revision
            and snap.hooks_revision == self._last_hooks_revision
            and self.BenchLocation == snap.discovery.bench_root
        ):
            return
        self.BenchLocation = snap.discovery.bench_root
        if self._merger.engine is not self.engine:
            self._merger = SchemaMerger(self.engine)

        apps: dict[str, FrappeApp] = OrderedDict()
        all_doctypes: dict[str, FrappeDocType] = {}
        doctype_names: OrderedDict[str, str] = OrderedDict()

        for app_name, app_info in snap.apps.items():
            app_kind = classify_app_kind(app_name, snap.discovery)
            dto_app = FrappeApp(app_name, app_info.version, app_info.path, app_kind=app_kind)
            for mod_name, mod_info in app_info.modules.items():
                dto_mod = FrappeModule(mod_name, app_name, mod_info.path)
                for dt_name, dt_schema in mod_info.doctypes.items():
                    dto_dt = FrappeDocType(
                        dt_name, dt_schema.module, app_name, dt_schema.dir_path
                    )
                    dto_dt.description = dt_schema.description
                    eff = self._merger.get_effective_doctype(
                        dt_name, include_child_tables=False, include_behavior=False
                    )
                    fields_source = eff.fields if eff is not None else dt_schema.fields
                    for fname, fmeta in fields_source.items():
                        if fmeta.fieldtype in _LAYOUT_FIELD_TYPES:
                            continue
                        dto_dt.Fields[fname] = FrappeDocTypeField(
                            fname,
                            fmeta.fieldtype,
                            fmeta.label,
                            fmeta.reqd,
                            fmeta.source,
                            fmeta.options,
                        )
                    dto_dt.Fields = get_ordered_dict(dto_dt.Fields)
                    dto_mod.DocTypes[dt_name] = dto_dt
                    all_doctypes[dt_name] = dto_dt
                    doctype_names[dt_name.lower().strip()] = dt_name

                for rep_name, rep_info in mod_info.reports.items():
                    dto_rep = FrappeReport(
                        rep_name,
                        rep_info.report_type,
                        rep_info.module,
                        app_name,
                        rep_info.dir_path,
                    )
                    dto_rep.IsStandard = rep_info.is_standard
                    dto_mod.Reports[rep_name] = dto_rep

                dto_mod.DocTypes = get_ordered_dict(dto_mod.DocTypes)
                dto_mod.Reports = get_ordered_dict(dto_mod.Reports)
                dto_app.Modules[mod_name] = dto_mod
            dto_app.Modules = get_ordered_dict(dto_app.Modules)
            apps[app_name] = dto_app

        traced_hooks = snap.traced_hooks
        for hname, info in sorted(traced_hooks.items()):
            installed_usages = [
                FrappeHookUsage(
                    hook_name=hname,
                    app_name=u.app_name,
                    app_kind=u.app_kind,
                    file_path=u.file_path,
                    line=u.line,
                    doctypes=list(u.doctypes),
                    targets=list(u.targets),
                )
                for u in info.installed_usages
            ]
            custom_usages = [
                FrappeHookUsage(
                    hook_name=hname,
                    app_name=u.app_name,
                    app_kind=u.app_kind,
                    file_path=u.file_path,
                    line=u.line,
                    doctypes=list(u.doctypes),
                    targets=list(u.targets),
                )
                for u in info.custom_usages
            ]
            sites_by_app: dict[str, list[FrappeHookCallSite]] = {}
            for s in info.call_sites:
                sites_by_app.setdefault(s.app_name, []).append(
                    FrappeHookCallSite(
                        hook_name=hname,
                        app_name=s.app_name,
                        app_kind=s.app_kind,
                        module=s.module,
                        symbol=s.symbol,
                        file_path=s.file_path,
                        line=s.line,
                        access_kind=s.access_kind,
                        doctypes=list(s.doctypes),
                        default_raw=s.default_raw,
                        inferred_type=s.inferred_type,
                    )
                )
            for owner_app, app_sites in sites_by_app.items():
                dto_app = apps.get(owner_app)
                if dto_app is None:
                    continue
                dto_hook = FrappeHook(
                    name=hname,
                    app_name=owner_app,
                    app_kind=dto_app.AppKind,
                    inferred_type=info.inferred_type,
                    doctypes=list(info.doctypes),
                )
                dto_hook.CallSites = app_sites
                dto_hook.InstalledUsages = list(installed_usages)
                dto_hook.CustomUsages = list(custom_usages)
                dto_app.Hooks[hname] = dto_hook

        for dto_app in apps.values():
            dto_app.Hooks = get_ordered_dict(dto_app.Hooks)

        self.FrappeApps = apps
        self.FrappeDocTypes = all_doctypes
        self.FrappeDocTypeNames = get_ordered_dict(doctype_names)
        self._last_dto_revision = snap.dto_revision
        self._last_cust_revision = snap.customization_revision
        self._last_hooks_revision = snap.hooks_revision

    async def initialize(
        self,
        benchLocation: str | None,
        LSP_SERVER,
        workspace_roots: Sequence[str] = (),
        *,
        configured_frappe_version: str | None = None,
        force_reindex: bool = False,
        on_metadata_ready=None,
    ) -> WorkspaceState:
        start_time = time.perf_counter()
        self.BenchLocation = benchLocation

        roots = list(workspace_roots)
        if not roots and benchLocation:
            roots = [benchLocation]

        loop = asyncio.get_running_loop()

        def _progress(msg: str) -> None:
            if LSP_SERVER is not None and not loop.is_closed():
                try:
                    loop.call_soon_threadsafe(
                        LSP_SERVER.protocol.notify,
                        "frappe/parser_progress",
                        {"message": msg},
                    )
                except RuntimeError:
                    pass

        published_metadata = False

        def _publish_metadata(metadata, editor_snapshot, site_context) -> None:
            nonlocal published_metadata
            # App presentation uses bench-wide metadata. Editor lookups use the site view.
            with self.engine.editor_view(metadata):
                self.sync_from_snapshot(metadata, force=True)
            published_metadata = True
            elapsed = time.perf_counter() - start_time
            payload = {
                "appCount": len(self.FrappeApps),
                "docTypeCount": len(self.FrappeDocTypes),
                "mode": metadata.discovery.mode,
            }

            def notify() -> None:
                on_metadata_ready(editor_snapshot, site_context)
                _log(LSP_SERVER, f"Frappe metadata ready in {elapsed:.2f}s.")
                LSP_SERVER.protocol.notify("frappe/metadata_ready", payload)

            loop.call_soon_threadsafe(notify)

        snapshot = await asyncio.to_thread(
            self.engine.initialize,
            roots,
            benchLocation,
            _progress,
            configured_frappe_version=configured_frappe_version,
            force_reindex=force_reindex,
            use_process_workers=LSP_SERVER is not None,
            metadata_ready_cb=_publish_metadata if LSP_SERVER is not None and on_metadata_ready is not None else None,
        )
        await asyncio.to_thread(self.sync_from_snapshot, snapshot, force=published_metadata)

        profile = self.engine.last_index_profile
        if profile:
            _log(
                LSP_SERVER,
                f"Frappe index phases - reused {profile['cached_files']} files, analyzed {profile['source_files']}; "
                f"inventory {profile['inventory_seconds']:.2f}s, analysis/cache loading {profile['analysis_seconds']:.2f}s, "
                f"SQLite writes {profile['write_seconds']:.2f}s, lookups {profile['lookup_seconds']:.2f}s.",
            )
        disc = snapshot.discovery
        _log(
            LSP_SERVER,
            f"Frappe engine ready ({disc.mode}): {len(self.FrappeApps)} app(s), "
            f"{len(self.FrappeDocTypes)} DocType(s) in {time.perf_counter() - start_time:.2f}s.",
        )

        if LSP_SERVER is not None:
            LSP_SERVER.protocol.notify(
                "frappe/benchDetected",
                {
                    "isBenchWorkspace": disc.mode in ("bench", "single_app"),
                    "mode": disc.mode,
                    "benchRoot": disc.bench_root,
                    "defaultSite": disc.default_site,
                    "availableSites": self.engine.get_available_sites(),
                    "pythonVersion": f"{disc.python_version[0]}.{disc.python_version[1]}",
                    "frappeVersion": self.engine.get_frappe_version(),
                    "frappeMajorVersion": self.engine.get_frappe_major_version(),
                    "resolvedRegistryVersion": self.engine.get_registry().resolved_major,
                    "apps": [
                        {
                            "name": name,
                            "version": disc.app_versions.get(name),
                        }
                        for name in disc.app_order
                    ],
                },
            )
            LSP_SERVER.protocol.notify(
                "frappe/parser_initialized",
                {
                    "appCount": len(self.FrappeApps),
                    "docTypeCount": len(self.FrappeDocTypes),
                    "mode": disc.mode,
                },
            )
        return snapshot

    def searchDocTypes(self, query: str, max_count: int = 10) -> list[str]:
        return self.engine.search_doctypes(query, max_count=max_count)

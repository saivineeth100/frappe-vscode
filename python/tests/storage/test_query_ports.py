"""Unit & contract tests for overlay-aware semantic query ports (Plan 03-B.2)."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from frappe_engine.dependency_tracking import DependencyKind, collect_observations
from frappe_engine.queries import (
    ChildParentKind,
    OverlayRegistry,
    QueryCoverage,
    SemanticQueryService,
)
from frappe_engine.storage.sqlite_store import (
    AppRow,
    CustomizationRow,
    DocTypeRow,
    EntitySearchKind,
    FieldRow,
    FileContribution,
    FileRow,
    HookRow,
    ParseStatus,
    PatchRow,
    ReferenceRow,
    SqliteStore,
    SymbolRow,
)


def _seed_store(store: SqliteStore) -> None:
    store.upsert_app(AppRow("frappe", "frappe", "/b/apps/frappe", "core", "15.0.0", 0))
    store.upsert_app(AppRow("app_a", "app_a", "/b/apps/app_a", "custom", "1.0.0", 1))
    store.upsert_app(AppRow("app_b", "app_b", "/b/apps/app_b", "custom", "1.0.0", 2))

    # Base DocType in frappe
    dt_path = "/b/apps/frappe/frappe/core/doctype/todo/todo.json"
    store.upsert_file_contribution(
        FileContribution(
            file=FileRow(dt_path, "frappe", "doctype_json", "frappe/core/doctype/todo/todo.json", 1, 1, 10, 100, "d1"),
            doctypes=(
                DocTypeRow(dt_path, "ToDo", "frappe", "Core", False, False, False, False, '{"name":"ToDo"}'),
            ),
            fields=(
                FieldRow(dt_path, "ToDo", 0, "description", "Text Editor", "Description", None, True, None),
                FieldRow(dt_path, "ToDo", 1, "status", "Select", "Status", "Open\nClosed", False, None),
            ),
            references=(
                ReferenceRow(dt_path, 0, "ToDo", "doctype", "User", "link_field", "exact", 0, 5),
            ),
        )
    )

    # Custom Field + Property Setter from app_a
    ca_path = "/b/apps/app_a/app_a/custom/todo.json"
    store.upsert_file_contribution(
        FileContribution(
            file=FileRow(ca_path, "app_a", "customization_json", "app_a/custom/todo.json", 1, 2, 10, 100, "d2"),
            customizations=(
                CustomizationRow(ca_path, 0, "ToDo", "custom_field", "custom_priority", None, '{"fieldtype":"Data","label":"Priority A"}'),
                CustomizationRow(ca_path, 1, "ToDo", "property_setter", "status", "label", '"Status A"'),
            ),
            hooks=(
                HookRow(ca_path, 0, "doc_events", "ToDo", "validate", "app_a.todo.validate", "function", 3, False),
            ),
            patches=(
                PatchRow(ca_path, 0, "app_a", "post_model_sync", "app_a.patches.p1", "app_a.patches.p1", 1, False),
            ),
            symbols=(
                SymbolRow(ca_path, 0, "app_a.todo", "app_a.todo.validate", "validate", None, "function", 1, 5, "(doc, method)", True, False),
            ),
        )
    )

    # Competing Property Setter from app_b
    cb_path = "/b/apps/app_b/app_b/custom/todo.json"
    store.upsert_file_contribution(
        FileContribution(
            file=FileRow(cb_path, "app_b", "customization_json", "app_b/custom/todo.json", 1, 3, 10, 100, "d3"),
            customizations=(
                CustomizationRow(cb_path, 0, "ToDo", "property_setter", "status", "label", '"Status B"'),
            ),
            hooks=(
                HookRow(cb_path, 0, "doc_events", "ToDo", "validate", "app_b.todo.validate", "function", 4, False),
            ),
        )
    )


class TestSemanticQueryPorts(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.store = SqliteStore(pathlib.Path(self._tmp.name) / "q.sqlite")
        _seed_store(self.store)
        self.overlays = OverlayRegistry()
        self.queries = SemanticQueryService(self.store, overlays=self.overlays, index_complete=True)

    def tearDown(self) -> None:
        self.store.close()
        self._tmp.cleanup()

    def test_effective_schema_respects_site_scoped_app_order(self) -> None:
        # Order: frappe -> app_a -> app_b => app_b wins on status.label
        res1 = self.queries.get_effective_schema("ToDo", app_order=("frappe", "app_a", "app_b"))
        self.assertEqual(res1.coverage, QueryCoverage.PRESENT)
        assert res1.value is not None
        fields1 = {f.fieldname: f for f in res1.value.fields}
        self.assertIn("custom_priority", fields1)
        self.assertEqual(fields1["status"].label, "Status B")

        # Reverse order: frappe -> app_b -> app_a => app_a wins on status.label
        res2 = self.queries.get_effective_schema("ToDo", app_order=("frappe", "app_b", "app_a"))
        assert res2.value is not None
        fields2 = {f.fieldname: f for f in res2.value.fields}
        self.assertEqual(fields2["status"].label, "Status A")

    def test_overlay_masks_disk_rows_without_persisting_to_sqlite(self) -> None:
        dt_path = "/b/apps/frappe/frappe/core/doctype/todo/todo.json"
        overlay_contrib = FileContribution(
            file=FileRow(dt_path, "frappe", "doctype_json", "frappe/core/doctype/todo/todo.json", None, None, 99, 120, "overlay-1"),
            doctypes=(
                DocTypeRow(dt_path, "ToDo", "frappe", "Core", False, False, True, False, '{"name":"ToDo"}'),
            ),
            fields=(
                FieldRow(dt_path, "ToDo", 0, "unsaved_field", "Data", "Unsaved Field", None, False, None),
            ),
        )
        self.overlays.set_overlay(dt_path, overlay_contrib)

        # Query sees overlay (unsaved_field replaces description/status; is_submittable=True)
        res = self.queries.get_effective_schema("ToDo", app_order=("frappe",))
        assert res.value is not None
        self.assertTrue(res.value.doctype.is_submittable)
        field_names = {f.fieldname for f in res.value.fields}
        self.assertEqual(field_names, {"unsaved_field"})

        # Clear overlay -> original disk rows immediately restored!
        self.overlays.clear_overlay(dt_path)
        res_disk = self.queries.get_effective_schema("ToDo", app_order=("frappe",))
        assert res_disk.value is not None
        self.assertFalse(res_disk.value.doctype.is_submittable)
        self.assertEqual({f.fieldname for f in res_disk.value.fields}, {"description", "status"})

    def test_keyset_pagination_without_offset(self) -> None:
        # Insert 5 more DocTypes to paginate cleanly
        for i in range(5):
            fp = f"/b/apps/app_a/app_a/doctype/item_{i}/item_{i}.json"
            self.store.upsert_file_contribution(
                FileContribution(
                    file=FileRow(fp, "app_a", "doctype_json", f"app_a/doctype/item_{i}/item_{i}.json", 1, 10 + i, 1, 50, f"di{i}"),
                    doctypes=(DocTypeRow(fp, f"Item {i}", "app_a", "Stock", False, False, False, False, "{}"),),
                )
            )
        p1 = self.queries.list_children(ChildParentKind.APP_DOCTYPES, "app_a", limit=2)
        self.assertEqual(len(p1.items), 2)
        self.assertIsNotNone(p1.next_cursor)

        p2 = self.queries.list_children(ChildParentKind.APP_DOCTYPES, "app_a", limit=2, after_cursor=p1.next_cursor)
        self.assertEqual(len(p2.items), 2)
        self.assertIsNotNone(p2.next_cursor)

        p3 = self.queries.list_children(ChildParentKind.APP_DOCTYPES, "app_a", limit=2, after_cursor=p2.next_cursor)
        self.assertEqual(len(p3.items), 1)
        self.assertIsNone(p3.next_cursor)

        all_keys = [i.key for i in (*p1.items, *p2.items, *p3.items)]
        self.assertEqual(all_keys, ["Item 0", "Item 1", "Item 2", "Item 3", "Item 4"])

    def test_absent_vs_unknown_coverage_and_observation_recording(self) -> None:
        with collect_observations() as obs:
            hit = self.queries.get_doctype("ToDo")
            miss = self.queries.get_doctype("NoSuchDocType")
            sym = self.queries.get_symbol("app_a.todo.validate")
            hooks = self.queries.get_hooks("doc_events", doctype_key="ToDo")
            patches = self.queries.get_patches("app_a")

        self.assertEqual(hit.coverage, QueryCoverage.PRESENT)
        self.assertEqual(miss.coverage, QueryCoverage.ABSENT)
        self.assertEqual(sym.coverage, QueryCoverage.PRESENT)
        self.assertEqual(len(hooks.value or ()), 2)
        self.assertEqual(len(patches.value or ()), 1)

        kinds = {k[0] for k in obs}
        self.assertIn(DependencyKind.DOCTYPE, kinds)
        self.assertIn(DependencyKind.SYMBOL, kinds)
        self.assertIn(DependencyKind.HOOK, kinds)
        self.assertIn(DependencyKind.PATCH, kinds)

        # Incomplete index reports UNKNOWN rather than ABSENT on misses
        partial_q = SemanticQueryService(self.store, index_complete=False)
        unknown_miss = partial_q.get_doctype("NoSuchDocType")
        self.assertEqual(unknown_miss.coverage, QueryCoverage.UNKNOWN)

    def test_search_entities_references_and_relationships(self) -> None:
        hits = self.queries.search_entities("ToDo", entity_kind=EntitySearchKind.DOCTYPE, limit=10)
        self.assertEqual(len(hits.items), 1)
        self.assertEqual(hits.items[0].entity_key, "ToDo")

        refs = self.queries.get_references("doctype", "User", limit=10)
        self.assertEqual(len(refs.items), 1)
        self.assertEqual(refs.items[0].source_entity, "ToDo")

        counts = self.queries.count_references_by_role("doctype", "User")
        self.assertEqual(sum(counts.values()), 1)

        rels = self.queries.get_relationships("ToDo")
        self.assertEqual(len(rels.value or ()), 1)


from frappe_engine.models import RefCertainty, RefRole, RefTargetKind
from frappe_engine.storage.sqlite_store import CommandRow, HookRow, ModuleRow, ReferenceRow


def _q_frow(path: str, app: str, kind: str) -> FileRow:
    return FileRow(
        file_path=path,
        app_id=app,
        kind=kind,
        rel_path=path.rsplit("/", 1)[-1],
        dev=1,
        ino=1,
        mtime_ns=1,
        size_bytes=10,
        content_digest=path,
    )


class TestQueryPortsCommandsAndScheduler(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.store = SqliteStore(pathlib.Path(self._tmp.name) / "idx.db")
        self.overlays = OverlayRegistry()
        self.qsvc = SemanticQueryService(self.store, overlays=self.overlays)

    def tearDown(self) -> None:
        self.store.close()
        self._tmp.cleanup()

    def test_get_commands_uses_bundled_bench_cli_only_without_live_repo(self) -> None:
        cmd_file = "/bench/apps/demo/demo/commands.py"
        self.store.upsert_file_contribution(
            FileContribution(
                file=_q_frow(cmd_file, "demo", "python"),
                commands=(
                    CommandRow(
                        file_path=cmd_file,
                        ordinal=0,
                        app_id="demo",
                        origin="custom",
                        command_name="my-sync",
                        command_path="my-sync",
                        kind="command",
                        func_name="my_sync",
                        parent_group=None,
                        is_exported=True,
                        uses_site_context=True,
                        help_text="Sync demo.",
                        line=5,
                        end_line=10,
                    ),
                ),
            )
        )
        # No live bench repo -> bundled bench_cli IS included
        page = self.qsvc.get_commands(limit=200)
        origins = {c.origin for c in page.items}
        self.assertIn("custom", origins)
        self.assertIn("bench_cli", origins)
        self.assertTrue(any(c.command_name == "init" and c.origin == "bench_cli" for c in page.items))

        # Now add a live frappe/bench repo command -> bundled catalog MUST be completely ignored
        live_bench_file = "/src/bench/bench/commands/make.py"
        self.store.upsert_file_contribution(
            FileContribution(
                file=_q_frow(live_bench_file, "bench", "python"),
                commands=(
                    CommandRow(
                        file_path=live_bench_file,
                        ordinal=0,
                        app_id="bench",
                        origin="bench_cli",
                        command_name="init-live-only",
                        command_path="init-live-only",
                        kind="command",
                        func_name="init_live_only",
                        parent_group=None,
                        is_exported=True,
                        uses_site_context=False,
                        help_text="Live repo command.",
                        line=1,
                        end_line=5,
                    ),
                ),
            )
        )
        live_page = self.qsvc.get_commands(origin="bench_cli", limit=200)
        self.assertEqual([c.command_name for c in live_page.items], ["init-live-only"])

    def test_get_scheduler_jobs_enriches_valid_and_invalid_cron(self) -> None:
        hooks_path = "/bench/apps/demo/demo/hooks.py"
        self.store.upsert_file_contribution(
            FileContribution(
                file=_q_frow(hooks_path, "demo", "hooks"),
                hooks=(
                    HookRow(hooks_path, 0, "scheduler_events", None, "daily", "demo.tasks.daily_job", "callable", 10),
                    HookRow(hooks_path, 1, "scheduler_events", None, "cron:0 9 * * 1-5", "demo.tasks.weekday", "callable", 15),
                    HookRow(hooks_path, 2, "scheduler_events", None, "cron:99 * * * *", "demo.tasks.broken", "callable", 20),
                ),
            )
        )
        res = self.qsvc.get_scheduler_jobs()
        self.assertEqual(res.coverage, QueryCoverage.PRESENT)
        assert res.value is not None
        by_target = {j.target_path: j for j in res.value}
        self.assertIsNone(by_target["demo.tasks.daily_job"].cron_expr)
        self.assertTrue(by_target["demo.tasks.weekday"].cron_valid)
        self.assertIsNotNone(by_target["demo.tasks.weekday"].cron_description)
        self.assertEqual(len(by_target["demo.tasks.weekday"].next_runs_utc), 3)
        self.assertFalse(by_target["demo.tasks.broken"].cron_valid)
        self.assertIsNotNone(by_target["demo.tasks.broken"].cron_error)

    def test_get_app_modules_links_and_reverse_impact(self) -> None:
        mod_file = "/bench/apps/demo/demo/modules.txt"
        dt_file = "/bench/apps/demo/demo/demo_mod/doctype/item/item.json"
        py_file = "/bench/apps/demo/demo/api.py"
        self.store.upsert_file_contribution(
            FileContribution(
                file=_q_frow(mod_file, "demo", "modules_txt"),
                modules=(
                    ModuleRow(mod_file, 0, "demo", "Demo Mod", "demo_mod", "modules_txt", line=1),
                ),
            )
        )
        self.store.upsert_file_contribution(
            FileContribution(
                file=_q_frow(dt_file, "demo", "doctype_json"),
                references=(
                    ReferenceRow(dt_file, 0, "Item", RefTargetKind.CONTROLLER_PY.value, "/bench/apps/demo/demo/demo_mod/doctype/item/item.py", RefRole.CONTROLLER_LINK.value, RefCertainty.EXACT.value, 0, 0, 1, 0),
                ),
            )
        )
        self.store.upsert_file_contribution(
            FileContribution(
                file=_q_frow(py_file, "demo", "python"),
                references=(
                    ReferenceRow(py_file, 0, "demo.api.run", RefTargetKind.API.value, "frappe.db.get_value", RefRole.API_CALL.value, RefCertainty.EXACT.value, 0, 0, 12, 4),
                ),
            )
        )
        mods = self.qsvc.get_app_modules("demo")
        self.assertEqual(mods.coverage, QueryCoverage.PRESENT)
        assert mods.value is not None
        self.assertEqual([m.module_name for m in mods.value], ["Demo Mod"])

        links = self.qsvc.get_doctype_links("Item")
        self.assertEqual(links.coverage, QueryCoverage.PRESENT)
        assert links.value is not None
        self.assertEqual(links.value.controller_py, "/bench/apps/demo/demo/demo_mod/doctype/item/item.py")

        impact = self.qsvc.get_reverse_impact(RefTargetKind.API.value, "frappe.db.get_value")
        self.assertEqual(impact.total_count, 1)
        self.assertEqual(impact.counts_by_role, {RefRole.API_CALL.value: 1})
        self.assertEqual((impact.items[0].line, impact.items[0].col), (12, 4))

    def test_get_data_separates_scheduler_jobs_and_groups_by_schedule(self) -> None:
        from types import SimpleNamespace
        from frappe_lsp.get_data import PaginatedDataCursorStore, execute_get_data

        hooks_path = "/bench/apps/demo/demo/hooks.py"
        self.store.upsert_file_contribution(
            FileContribution(
                file=_q_frow(hooks_path, "demo", "hooks"),
                hooks=(
                    HookRow(hooks_path, 0, "scheduler_events", None, "daily", "demo.tasks.daily_job", "callable", 10),
                    HookRow(hooks_path, 1, "scheduler_events", None, "cron:0/5 * * * *", "demo.tasks.five_a", "callable", 15),
                    HookRow(hooks_path, 2, "scheduler_events", None, "cron:0/5 * * * *", "demo.tasks.five_b", "callable", 16),
                    HookRow(hooks_path, 3, "doc_events", "Customer", "validate", "demo.events.val", "callable", 25),
                ),
            )
        )
        fake_snap = SimpleNamespace(
            dto_revision=1,
            hooks_revision=1,
            customization_revision=1,
            source_index_ready=True,
            discovery=SimpleNamespace(app_order=("demo",), app_paths={}, app_versions={}),
            doctypes={},
            reports={},
            apps={},
            app_kinds={"demo": "custom"},
            traced_hooks={},
            file_index={},
            file_payloads={
                hooks_path: {
                    "hook_values": {
                        "scheduler_events": {"daily": ["demo.tasks.daily_job"]},
                        "doc_events": {"Customer": {"validate": ["demo.events.val"]}},
                    }
                }
            },
        )
        fake_engine = SimpleNamespace(
            query_service=self.qsvc,
            sqlite_store=self.store,
            get_snapshot=lambda: fake_snap,
        )
        cstore = PaginatedDataCursorStore()

        # scheduler_events MUST NOT appear inside hooks:<app>
        hooks_page = execute_get_data(fake_engine, cstore, {"dataType": "children", "parent": "hooks:demo"})
        self.assertNotIn("scheduler_events", {i["name"] for i in hooks_page["items"]})

        # scheduler_all:<app> groups by frequency and cron
        groups_page = execute_get_data(fake_engine, cstore, {"dataType": "children", "parent": "scheduler_all:demo"})
        names = [i["name"] for i in groups_page["items"]]
        self.assertEqual(names[0], "daily")
        self.assertEqual(groups_page["items"][1]["jobCount"], 2)

        # Leaf jobs have short label + full target
        leaf_page = execute_get_data(
            fake_engine, cstore, {"dataType": "children", "parent": groups_page["items"][1]["parentKey"]}
        )
        self.assertEqual([i["name"] for i in leaf_page["items"]], ["five_a", "five_b"])
        self.assertEqual(leaf_page["items"][0]["target"], "demo.tasks.five_a")

if __name__ == "__main__":
    unittest.main()

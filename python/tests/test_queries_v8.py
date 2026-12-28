"""Unit tests for v8 typed overlay-aware SemanticQueryService ports (C07)."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from frappe_engine.models import RefCertainty, RefRole, RefTargetKind
from frappe_engine.queries import OverlayRegistry, QueryCoverage, SemanticQueryService
from frappe_engine.storage.sqlite_store import (
    CommandRow,
    FileContribution,
    FileRow,
    HookRow,
    ModuleRow,
    ReferenceRow,
    SqliteStore,
)


def _frow(path: str, app: str, kind: str) -> FileRow:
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


class TestQueriesV8(unittest.TestCase):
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
                file=_frow(cmd_file, "demo", "python"),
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
                file=_frow(live_bench_file, "bench", "python"),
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
                file=_frow(hooks_path, "demo", "hooks"),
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
                file=_frow(mod_file, "demo", "modules_txt"),
                modules=(
                    ModuleRow(mod_file, 0, "demo", "Demo Mod", "demo_mod", "modules_txt", line=1),
                ),
            )
        )
        self.store.upsert_file_contribution(
            FileContribution(
                file=_frow(dt_file, "demo", "doctype_json"),
                references=(
                    ReferenceRow(dt_file, 0, "Item", RefTargetKind.CONTROLLER_PY.value, "/bench/apps/demo/demo/demo_mod/doctype/item/item.py", RefRole.CONTROLLER_LINK.value, RefCertainty.EXACT.value, 0, 0, 1, 0),
                ),
            )
        )
        self.store.upsert_file_contribution(
            FileContribution(
                file=_frow(py_file, "demo", "python"),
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


if __name__ == "__main__":
    unittest.main()

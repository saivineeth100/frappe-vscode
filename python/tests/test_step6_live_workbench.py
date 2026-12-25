"""Step 6 tests for Live-Site Workbench decoupling, route aliases, permission-enforced queries, and hook overrides."""

from __future__ import annotations

import json
import pathlib
import tempfile
from types import SimpleNamespace
import unittest

from frappe_engine.bench_bridge import (
    BenchBridge,
    _HARDCODED_READONLY_CUSTOMIZATIONS_SCRIPT,
    _HARDCODED_READONLY_PEEK_SCRIPT,
)
from frappe_engine.bench_graph import FrappeEngine
from frappe_lsp.live_handlers import (
    handle_compare_metadata,
    handle_peek_records,
    handle_prepare_endpoint,
    register_live_handlers,
)


class TestStep6LiveWorkbench(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.bench = pathlib.Path(self._tmp.name) / "bench"
        site_dir = self.bench / "sites" / "dev.local"
        site_dir.mkdir(parents=True)
        (site_dir / "site_config.json").write_text("{}", encoding="utf-8")
        (self.bench / "sites" / "common_site_config.json").write_text("{}", encoding="utf-8")
        (self.bench / "sites" / "apps.txt").write_text("my_app\n", encoding="utf-8")
        pkg = self.bench / "apps" / "my_app" / "my_app"
        dt_dir = pkg / "core" / "doctype" / "todo"
        dt_dir.mkdir(parents=True)
        (pkg / "hooks.py").write_text(
            'app_name = "my_app"\n'
            'override_whitelisted_methods = {"frappe.desk.query_report.run": "my_app.api.custom_run"}\n',
            encoding="utf-8",
        )
        (dt_dir / "todo.json").write_text(
            json.dumps(
                {
                    "name": "ToDo",
                    "module": "Core",
                    "fields": [{"fieldname": "description", "fieldtype": "Data", "label": "Description"}],
                }
            ),
            encoding="utf-8",
        )
        self.engine = FrappeEngine(storage_dir=str(pathlib.Path(self._tmp.name) / "storage"))
        self.engine.initialize(workspace_roots=[str(self.bench)], configured_bench_path=str(self.bench))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_scripts_are_permission_enforced_and_ambient_python_fallback_refused(self) -> None:
        self.assertNotIn("frappe.get_all", _HARDCODED_READONLY_CUSTOMIZATIONS_SCRIPT)
        self.assertNotIn("ignore_permissions", _HARDCODED_READONLY_CUSTOMIZATIONS_SCRIPT)
        self.assertIn("frappe.get_list", _HARDCODED_READONLY_CUSTOMIZATIONS_SCRIPT)
        self.assertIn("frappe.client.get_list", _HARDCODED_READONLY_PEEK_SCRIPT)
        self.assertIn("limit_start=start", _HARDCODED_READONLY_PEEK_SCRIPT)

        real_bridge = BenchBridge(self.engine, allow_bench_execution=True)
        with self.assertRaises(FileNotFoundError):
            real_bridge._resolve_bench_python(str(self.bench))

    def test_user_confirmed_workbench_decoupled_from_mcp_allow_bench_execution(self) -> None:
        # Without userConfirmed and with allow_bench_execution=False, execution is denied
        blocked = handle_peek_records(
            self.engine,
            {"site": "dev.local", "doctype": "ToDo", "execute": True},
            allow_bench_execution=False,
        )
        self.assertFalse(blocked["ok"])
        self.assertIn("disabled", blocked["error"].lower())

        # With userConfirmed=True and allow_bench_execution=False, BenchBridge allows execution
        # (reaches bench python check instead of MCP disabled error)
        confirmed = handle_peek_records(
            self.engine,
            {"site": "dev.local", "doctype": "ToDo", "execute": True, "userConfirmed": True},
            allow_bench_execution=False,
        )
        self.assertFalse(confirmed["ok"])
        self.assertIn("virtual environment", confirmed["error"].lower())

        # Same decoupling for compareMetadata
        confirmed_cmp = handle_compare_metadata(
            self.engine,
            {"site": "dev.local", "doctype": "ToDo", "execute": True, "userConfirmed": True},
            allow_bench_execution=False,
        )
        self.assertFalse(confirmed_cmp["ok"])
        self.assertIn("virtual environment", confirmed_cmp["error"].lower())

    def test_route_aliases_and_whitelisted_override_resolution(self) -> None:
        registered: list[str] = []

        class FakeLsp:
            def feature(self, route: str):
                registered.append(route)
                return lambda fn: fn

        register_live_handlers(FakeLsp(), lambda: self.engine, lambda: False)
        for route in (
            "frappe/live/peekRecords",
            "frappe/siteWorkbench/peekRecords",
            "frappe/live/compareMetadata",
            "frappe/siteWorkbench/compareMetadata",
            "frappe/live/prepareEndpoint",
            "frappe/siteWorkbench/prepareEndpoint",
        ):
            self.assertIn(route, registered)

        prepared = handle_prepare_endpoint(
            self.engine,
            {
                "origin": "http://localhost:8000",
                "site": "dev.local",
                "principal": "Administrator",
                "dottedEndpoint": "frappe.desk.query_report.run",
                "verb": "POST",
            },
        )
        self.assertTrue(prepared["ok"])
        self.assertEqual(prepared.get("resolved_endpoint"), "my_app.api.custom_run")
        self.assertEqual(prepared.get("override_targets"), ["my_app.api.custom_run"])

        # Compare metadata returns workspace & live artifacts alongside field diffs
        def fake_runner(cmd, **kwargs):
            return SimpleNamespace(
                returncode=0,
                stdout='__FRAPPE_JSON__:{"custom_fields": [], "property_setters": [], "client_scripts": [{"name": "CS-1"}], "server_scripts": [], "reports": []}',
                stderr="",
            )

        bridge = BenchBridge(self.engine, allow_bench_execution=True, runner=fake_runner)
        cmp_res = handle_compare_metadata(
            self.engine,
            {"site": "dev.local", "doctype": "ToDo", "execute": True, "userConfirmed": True},
            bridge=bridge,
        )
        self.assertTrue(cmp_res["ok"])
        self.assertEqual(cmp_res["artifacts"]["live"]["client_scripts"], [{"name": "CS-1"}])


if __name__ == "__main__":
    unittest.main()

"""Unit tests for Task 09-C.1: Live-Site Bridge (C15: F067, F069, F080)."""

from __future__ import annotations

import unittest

from frappe_engine.live_site import (
    DiffKind,
    MAX_LIVE_RESPONSE_BYTES,
    MAX_PEEK_ROWS,
    build_record_peek_plan,
    classify_endpoint_response,
    diff_workspace_vs_live_metadata,
    prepare_endpoint_http_request,
)


class TestLiveSiteBridge(unittest.TestCase):
    def test_f067_record_peeker_enforces_permissions_and_row_cap(self) -> None:
        ok = build_record_peek_plan(
            site="dev.local",
            doctype="Sales Invoice",
            fields=["name", "customer"],
            limit=25,
        )
        self.assertTrue(ok.ok)
        self.assertEqual(ok.api_method, "frappe.client.get_list")
        self.assertTrue(ok.enforce_permissions)

        # Rejects ignore_permissions=True
        denied = build_record_peek_plan(
            site="dev.local",
            doctype="Sales Invoice",
            fields=["name"],
            ignore_permissions=True,
        )
        self.assertFalse(denied.ok)

        # Rejects > 100 rows (SLA-6)
        too_many = build_record_peek_plan(
            site="dev.local",
            doctype="Sales Invoice",
            fields=["name"],
            limit=MAX_PEEK_ROWS + 1,
        )
        self.assertFalse(too_many.ok)

    def test_f069_diff_preserves_missing_vs_none_vs_empty_and_order(self) -> None:
        ws = [
            {"fieldname": "a", "default": None},
            {"fieldname": "b", "label": "B"},
        ]
        live = [
            {"fieldname": "b", "label": "B"},
            {"fieldname": "a", "default": ""},
            {"fieldname": "custom_x", "fieldtype": "Data"},
        ]
        diffs = diff_workspace_vs_live_metadata(ws, live)
        kinds = {(d.fieldname, d.property_name, d.kind) for d in diffs}
        self.assertIn(("a", "default", DiffKind.MODIFIED), kinds)
        self.assertIn(("custom_x", None, DiffKind.ADDED_IN_LIVE), kinds)
        self.assertIn(("__field_order__", "order", DiffKind.REORDERED), kinds)

    def test_f080_http_workbench_prohibits_arbitrary_urls_redacts_secrets_and_caps_response(self) -> None:
        ok = prepare_endpoint_http_request(
            origin="http://dev.local:8000",
            site="dev.local",
            principal="Administrator",
            dotted_endpoint="demo_app.api.get_summary",
            verb="POST",
            headers={"Authorization": "token abc:secret", "X-Custom": "1"},
        )
        self.assertTrue(ok.ok)
        self.assertEqual(ok.url, "http://dev.local:8000/api/method/demo_app.api.get_summary")
        self.assertFalse(ok.follow_redirects)
        self.assertTrue(bool(ok.confirmation_id))
        self.assertEqual(ok.redacted_headers["Authorization"], "<redacted>")
        self.assertEqual(ok.redacted_headers["X-Custom"], "1")

        # Prohibits arbitrary raw URLs
        bad = prepare_endpoint_http_request(
            origin="http://dev.local:8000",
            site="dev.local",
            principal="Administrator",
            dotted_endpoint="https://evil.example/steal",
        )
        self.assertFalse(bad.ok)

        # Distinguishes HTTP 200 with Frappe exc vs clean response, and bounds 1 MiB
        exc_res = classify_endpoint_response(200, b'{"exc_type": "PermissionError"}')
        self.assertEqual(exc_res["http_status"], 200)
        self.assertFalse(exc_res["business_ok"])

        big_res = classify_endpoint_response(200, b"x" * (MAX_LIVE_RESPONSE_BYTES + 100))
        self.assertTrue(big_res["truncated"])
        self.assertEqual(len(big_res["body_preview"]), MAX_LIVE_RESPONSE_BYTES)


class TestLiveSiteLspRoutes(unittest.TestCase):
    def test_live_handlers_peek_compare_and_prepare_endpoint(self) -> None:
        import json
        import pathlib
        import tempfile
        from types import SimpleNamespace

        from frappe_engine.bench_bridge import BenchBridge
        from frappe_engine.bench_graph import FrappeEngine
        from frappe_lsp.live_handlers import (
            handle_compare_metadata,
            handle_peek_records,
            handle_prepare_endpoint,
        )

        with tempfile.TemporaryDirectory() as tmp:
            bench = pathlib.Path(tmp) / "bench"
            site_dir = bench / "sites" / "dev.local"
            site_dir.mkdir(parents=True)
            (site_dir / "site_config.json").write_text("{}", encoding="utf-8")
            (bench / "sites" / "apps.txt").write_text("my_app\n", encoding="utf-8")
            dt_dir = bench / "apps" / "my_app" / "my_app" / "core" / "doctype" / "todo"
            dt_dir.mkdir(parents=True)
            (bench / "apps" / "my_app" / "my_app" / "hooks.py").write_text(
                'app_name = "my_app"\n', encoding="utf-8"
            )
            (dt_dir / "todo.json").write_text(
                json.dumps(
                    {
                        "name": "ToDo",
                        "module": "Core",
                        "fields": [
                            {"fieldname": "description", "fieldtype": "Text Editor", "label": "Description"},
                            {"fieldname": "status", "fieldtype": "Select", "default": None},
                        ],
                    }
                ),
                encoding="utf-8",
            )

            (bench / "sites" / "common_site_config.json").write_text("{}", encoding="utf-8")
            engine = FrappeEngine(storage_dir=str(pathlib.Path(tmp) / "storage"))
            snap_before = engine.initialize(workspace_roots=[str(bench)], configured_bench_path=str(bench))
            before_count = len(snap_before.doctypes)

            def fake_runner(cmd, **kwargs):
                return SimpleNamespace(
                    returncode=0,
                    stdout='__FRAPPE_JSON__:{"rows": [{"name": "TD-1", "status": "Open"}]}',
                    stderr="",
                )

            bridge = BenchBridge(engine, allow_bench_execution=True, runner=fake_runner)

            # 1. F067 peekRecords: plan-only rejects ignore_permissions and > 100 rows
            denied = handle_peek_records(
                engine,
                {"site": "dev.local", "doctype": "ToDo", "ignorePermissions": True},
                bridge=bridge,
            )
            self.assertFalse(denied["ok"])

            too_many = handle_peek_records(
                engine,
                {"site": "dev.local", "doctype": "ToDo", "limit": 101},
                bridge=bridge,
            )
            self.assertFalse(too_many["ok"])

            # Authorized execute returns rows via permission-enforced frappe.client.get_list
            peeked = handle_peek_records(
                engine,
                {
                    "site": "dev.local",
                    "doctype": "ToDo",
                    "fields": ["name", "status"],
                    "limit": 10,
                    "execute": True,
                },
                bridge=bridge,
            )
            self.assertTrue(peeked["ok"])
            self.assertEqual(peeked["plan"]["api_method"], "frappe.client.get_list")
            self.assertEqual(len(peeked["rows"]), 1)
            self.assertEqual(peeked["rows"][0]["name"], "TD-1")

            # Rejects unknown site outside bench
            bad_site = handle_peek_records(
                engine,
                {"site": "evil.local", "doctype": "ToDo", "execute": True},
                bridge=bridge,
            )
            self.assertFalse(bad_site["ok"])

            # 2. F069 compareMetadata: diffs workspace vs supplied live fields without touching SQLite
            compared = handle_compare_metadata(
                engine,
                {
                    "site": "dev.local",
                    "doctype": "ToDo",
                    "liveFields": [
                        {"fieldname": "status", "fieldtype": "Select", "default": ""},
                        {"fieldname": "description", "fieldtype": "Text Editor", "label": "Description"},
                        {"fieldname": "custom_priority", "fieldtype": "Data"},
                    ],
                },
                bridge=bridge,
            )
            self.assertTrue(compared["ok"])
            self.assertEqual(compared["summary"]["added"], 1)
            self.assertGreaterEqual(compared["summary"]["modified"], 1)
            self.assertEqual(compared["summary"]["reordered"], 1)

            # 3. F080 prepareEndpoint
            prepared = handle_prepare_endpoint(
                engine,
                {
                    "origin": "http://dev.local:8000",
                    "site": "dev.local",
                    "principal": "Administrator",
                    "dottedEndpoint": "my_app.api.get_summary",
                    "verb": "POST",
                    "headers": {"Authorization": "token k:s"},
                },
            )
            self.assertTrue(prepared["ok"])
            self.assertEqual(prepared["redacted_headers"]["Authorization"], "<redacted>")
            self.assertTrue(bool(prepared["confirmation_id"]))

            # Invariant: zero writes to static SQLite index
            self.assertEqual(len(engine.get_snapshot().doctypes), before_count)
            self.assertNotIn("custom_priority", engine.get_doctype("ToDo").fields)


import json
import pathlib as _lw_pathlib
import tempfile
from types import SimpleNamespace as _LwNS
from frappe_engine.bench_bridge import (
    BenchBridge as _LwBridge,
    _HARDCODED_READONLY_CUSTOMIZATIONS_SCRIPT,
    _HARDCODED_READONLY_PEEK_SCRIPT,
)
from frappe_engine.bench_graph import FrappeEngine
from frappe_lsp.live_handlers import (
    handle_compare_metadata,
    handle_peek_records,
    handle_prepare_endpoint,
    register_live_handlers as _lw_register_live_handlers,
)


class TestLiveWorkbenchDecouplingAndRoutes(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.bench = _lw_pathlib.Path(self._tmp.name) / "bench"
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
        self.engine = FrappeEngine(storage_dir=str(_lw_pathlib.Path(self._tmp.name) / "storage"))
        self.engine.initialize(workspace_roots=[str(self.bench)], configured_bench_path=str(self.bench))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_scripts_are_permission_enforced_and_ambient_python_fallback_refused(self) -> None:
        self.assertNotIn("frappe.get_all", _HARDCODED_READONLY_CUSTOMIZATIONS_SCRIPT)
        self.assertNotIn("ignore_permissions", _HARDCODED_READONLY_CUSTOMIZATIONS_SCRIPT)
        self.assertIn("frappe.get_list", _HARDCODED_READONLY_CUSTOMIZATIONS_SCRIPT)
        self.assertIn("import frappe.client", _HARDCODED_READONLY_PEEK_SCRIPT)
        self.assertIn("frappe.client.get_list", _HARDCODED_READONLY_PEEK_SCRIPT)
        self.assertIn("limit_start=start", _HARDCODED_READONLY_PEEK_SCRIPT)

        real_bridge = _LwBridge(self.engine, allow_bench_execution=True)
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

        _lw_register_live_handlers(FakeLsp(), lambda: self.engine, lambda: False)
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
            return _LwNS(
                returncode=0,
                stdout='__FRAPPE_JSON__:{"custom_fields": [], "property_setters": [], "client_scripts": [{"name": "CS-1"}], "server_scripts": [], "reports": []}',
                stderr="",
            )

        bridge = _LwBridge(self.engine, allow_bench_execution=True, runner=fake_runner)
        cmp_res = handle_compare_metadata(
            self.engine,
            {"site": "dev.local", "doctype": "ToDo", "execute": True, "userConfirmed": True},
            bridge=bridge,
        )
        self.assertTrue(cmp_res["ok"])
        self.assertEqual(cmp_res["artifacts"]["live"]["client_scripts"], [{"name": "CS-1"}])

    def test_live_site_bench_bridge_and_live_handlers_hardening(self) -> None:
        import subprocess
        from types import SimpleNamespace
        from frappe_engine.bench_bridge import BenchBridge, BenchBridgeValidationError
        from frappe_engine.live_site import classify_endpoint_response, prepare_endpoint_http_request
        from frappe_lsp.live_handlers import (
            _apply_live_customizations_to_fields,
            handle_compare_metadata,
            handle_peek_records,
        )

        # 1. Origin validation rejects userinfo, query, hash, backslash
        for bad in (
            "http://user:pass@localhost:8000",
            "http://localhost:8000?x=1",
            "http://localhost:8000#frag",
            "http://localhost:8000\\evil",
        ):
            self.assertFalse(
                prepare_endpoint_http_request(
                    origin=bad, site="demo.local", principal="u", dotted_endpoint="frappe.ping"
                ).ok,
                f"Expected rejection for {bad}",
            )

        # 2. classify_endpoint_response parses top-level JSON keys instead of substring match
        ok_resp = classify_endpoint_response(200, b'{"message": "mentions \\"exc\\" in text"}')
        self.assertTrue(ok_resp["business_ok"])
        err_resp = classify_endpoint_response(200, b'{"exc": "Traceback...", "exc_type": "ValidationError"}')
        self.assertFalse(err_resp["business_ok"])

        # 3. Property setter scalar normalization ("0"/"1" -> bool for reqd/hidden/read_only)
        merged = _apply_live_customizations_to_fields(
            [{"fieldname": "title", "fieldtype": "Data", "label": "Title", "reqd": True}],
            [],
            [{"field_name": "title", "property": "reqd", "value": "0"}],
        )
        self.assertIs(merged[0]["reqd"], False)

        # 4. BenchBridge refuses arbitrary '{' without sentinel & rejects all-invalid peek fields
        with tempfile.TemporaryDirectory() as tmpdir:
            bench = _lw_pathlib.Path(tmpdir) / "bench"
            (bench / "sites" / "demo.local").mkdir(parents=True)
            (bench / "sites" / "demo.local" / "site_config.json").write_text("{}", encoding="utf-8")
            fake_engine = SimpleNamespace(
                get_snapshot=lambda: SimpleNamespace(
                    discovery=SimpleNamespace(bench_root=str(bench), sites_dir=str(bench / "sites"), mode="bench"),
                    doctypes={"User": SimpleNamespace(name="User", fields={})},
                    reports={},
                    merged_hooks=None,
                ),
                get_doctype=lambda name: SimpleNamespace(name=name, fields={}) if name == "User" else None,
                get_effective_doctype=lambda name: SimpleNamespace(name=name, fields={}) if name == "User" else None,
            )

            # Arbitrary '{' without sentinel must raise ValueError
            bridge_no_sentinel = BenchBridge(
                fake_engine,
                allow_bench_execution=True,
                runner=lambda *a, **kw: SimpleNamespace(returncode=0, stdout='{"rogue": true}\n', stderr=""),
            )
            with self.assertRaises(ValueError):
                bridge_no_sentinel.inspect_live_customizations("demo.local", "User")

            # All-invalid peek fields must raise BenchBridgeValidationError
            with self.assertRaises(BenchBridgeValidationError):
                bridge_no_sentinel.peek_live_records(site="demo.local", doctype="User", fields=["bad;field", "a-b"])

            # TimeoutExpired caught cleanly by live_handlers
            def _raise_timeout(*_a, **_kw):
                raise subprocess.TimeoutExpired(cmd=["python"], timeout=30)

            bridge_timeout = BenchBridge(fake_engine, allow_bench_execution=True, runner=_raise_timeout)
            r_peek = handle_peek_records(
                fake_engine,
                {"site": "demo.local", "doctype": "User", "execute": True, "userConfirmed": True},
                bridge=bridge_timeout,
            )
            self.assertFalse(r_peek["ok"])
            self.assertIn("timed out", r_peek["error"].lower())

            r_cmp = handle_compare_metadata(
                fake_engine,
                {"site": "demo.local", "doctype": "User", "execute": True, "userConfirmed": True},
                bridge=bridge_timeout,
            )
            self.assertFalse(r_cmp["ok"])
            self.assertIn("timed out", r_cmp["error"].lower())

    def test_react_workbench_protocol_response_contracts(self) -> None:
        # 1. Peek pagination contract (`start`, `rows`, `truncated`, `byte_length`)
        def fake_peek_runner(cmd, **kwargs):
            return _LwNS(
                returncode=0,
                stdout='__FRAPPE_JSON__:{"rows": [{"name": "TD-21", "description": "Page 2"}]}',
                stderr="",
            )

        bridge = _LwBridge(self.engine, allow_bench_execution=True, runner=fake_peek_runner)
        peeked = handle_peek_records(
            self.engine,
            {
                "site": "dev.local",
                "doctype": "ToDo",
                "fields": ["name", "description"],
                "limit": 20,
                "start": 20,
                "execute": True,
                "userConfirmed": True,
            },
            bridge=bridge,
        )
        self.assertTrue(peeked["ok"])
        self.assertEqual(peeked["start"], 20)
        self.assertIsInstance(peeked["byte_length"], int)
        self.assertIn("truncated", peeked)
        self.assertEqual(peeked["rows"][0]["name"], "TD-21")

        # 2. Zero-diff compareMetadata response contract
        in_sync = handle_compare_metadata(
            self.engine,
            {
                "site": "dev.local",
                "doctype": "ToDo",
                "liveFields": [
                    {"fieldname": "description", "fieldtype": "Data", "label": "Description"},
                ],
            },
            bridge=bridge,
        )
        self.assertTrue(in_sync["ok"])
        self.assertEqual(in_sync["diffs"], [])

        # 3. Diff entry fields match MetadataDiffEntry in site_workbench/protocol.ts
        drifted = handle_compare_metadata(
            self.engine,
            {
                "site": "dev.local",
                "doctype": "ToDo",
                "liveFields": [
                    {"fieldname": "description", "fieldtype": "Data", "label": "Live Description"},
                ],
            },
            bridge=bridge,
        )
        self.assertTrue(drifted["ok"])
        self.assertGreaterEqual(len(drifted["diffs"]), 1)
        diff_item = drifted["diffs"][0]
        for key in (
            "kind",
            "fieldname",
            "property_name",
            "workspace_present",
            "workspace_value",
            "live_present",
            "live_value",
        ):
            self.assertIn(key, diff_item)

        # 4. prepareEndpoint contract fields match EndpointPreparedData
        prep = handle_prepare_endpoint(
            self.engine,
            {
                "origin": "http://localhost:8000",
                "site": "dev.local",
                "principal": "Administrator",
                "dottedEndpoint": "frappe.desk.query_report.run",
                "verb": "POST",
            },
        )
        self.assertTrue(prep["ok"])
        for key in ("confirmation_id", "url", "method", "site", "dotted_endpoint", "resolved_endpoint"):
            self.assertIn(key, prep)


if __name__ == "__main__":
    unittest.main()

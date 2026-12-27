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


if __name__ == "__main__":
    unittest.main()

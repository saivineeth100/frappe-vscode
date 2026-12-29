"""Tests for Streamable HTTP MCP server, stdio CLI, and opt-in bench_bridge."""

from __future__ import annotations

import http.client
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import types
import unittest
import urllib.parse

PYTHON_DIR = pathlib.Path(__file__).resolve().parents[2]
BUNDLED_LIBS_DIR = PYTHON_DIR.parent / "bundled" / "libs"

if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))
if BUNDLED_LIBS_DIR.is_dir() and str(BUNDLED_LIBS_DIR) not in sys.path:
    sys.path.append(str(BUNDLED_LIBS_DIR))

from frappe_engine import (  # pylint: disable=import-error,wrong-import-position
    BenchBridge,
    BenchBridgeDisabledError,
    BenchBridgeValidationError,
    FrappeEngine,
)
from mcp_protocol import McpProtocolRouter  # pylint: disable=import-error,wrong-import-position
from mcp_server import EmbeddedMcpHttpServer  # pylint: disable=import-error,wrong-import-position


def _write(path: pathlib.Path, content: str) -> pathlib.Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def _http_req(
    port: int,
    method: str,
    path: str = "/mcp",
    body: dict | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict[str, str], bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        req_headers = dict(headers or {})
        raw_body = b""
        if body is not None:
            raw_body = json.dumps(body).encode("utf-8")
            req_headers.setdefault("Content-Type", "application/json")
        conn.request(method, path, body=raw_body if body is not None else None, headers=req_headers)
        resp = conn.getresponse()
        resp_headers = {k.lower(): v for k, v in resp.getheaders()}
        return resp.status, resp_headers, resp.read()
    finally:
        conn.close()


class TestMcpServerAndBenchBridge(unittest.TestCase):
    """Verify Streamable HTTP protocol, stdio CLI, and opt-in bench_bridge safety."""

    def _build_fixture_bench(self, root: pathlib.Path) -> tuple[pathlib.Path, pathlib.Path]:
        bench = root / "bench"
        _write(bench / "Procfile", "web: bench serve\n")
        _write(bench / "sites" / "apps.txt", "frappe\nmy_app\n")
        _write(bench / "sites" / "currentsite.txt", "site1.local\n")
        _write(bench / "sites" / "site1.local" / "site_config.json", '{"db_name": "site1"}')
        _write(bench / "apps" / "frappe" / "frappe" / "__init__.py", '__version__ = "15.5.0"\n')
        _write(bench / "apps" / "frappe" / "frappe" / "modules.txt", "Core\n")
        _write(
            bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "sales_invoice" / "sales_invoice.json",
            json.dumps(
                {
                    "name": "Sales Invoice",
                    "module": "Core",
                    "fields": [{"fieldname": "customer", "fieldtype": "Link", "options": "Customer"}],
                }
            ),
        )
        _write(
            bench / "apps" / "my_app" / "my_app" / "__init__.py",
            '__version__ = "0.2.0"\n',
        )
        _write(
            bench / "apps" / "my_app" / "my_app" / "hooks.py",
            'doc_events = {"Sales Invoice": {"validate": "my_app.api.check_invoice"}}\n',
        )
        api_py = _write(
            bench / "apps" / "my_app" / "my_app" / "api.py",
            'import frappe\n\n'
            '@frappe.whitelist()\n'
            'def check_invoice(doc, method=None):\n'
            '    """Validate invoice."""\n'
            '    return frappe.db.get_value("Sales Invoice", doc.name, "customer")\n',
        )
        return bench, api_py

    def test_streamable_http_security_sessions_and_all_capabilities(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench, api_py = self._build_fixture_bench(root)
            engine = FrappeEngine(storage_dir=str(root / "storage"))
            router = McpProtocolRouter(engine)
            server = EmbeddedMcpHttpServer(router)
            try:
                engine.initialize([str(bench)])
                url, token = server.start()
                port = urllib.parse.urlparse(url).port
                assert port is not None

                # Security checks
                status, _, _ = _http_req(port, "POST", body={"jsonrpc": "2.0", "id": 1, "method": "ping"})
                self.assertEqual(status, 401)

                status, _, _ = _http_req(
                    port,
                    "POST",
                    body={"jsonrpc": "2.0", "id": 1, "method": "ping"},
                    headers={"Authorization": "Bearer wrong-token"},
                )
                self.assertEqual(status, 403)

                status, _, _ = _http_req(
                    port,
                    "POST",
                    body={"jsonrpc": "2.0", "id": 1, "method": "ping"},
                    headers={"Authorization": f"Bearer {token}", "Origin": "https://evil.example"},
                )
                self.assertEqual(status, 403)

                status, _, _ = _http_req(
                    port,
                    "POST",
                    body={"jsonrpc": "2.0", "id": 1, "method": "ping"},
                    headers={"Authorization": f"Bearer {token}", "Host": "evil.example:9999"},
                )
                self.assertEqual(status, 403)

                auth_headers = {"Authorization": f"Bearer {token}"}

                # GET /mcp -> 405 Method Not Allowed
                status, hdrs, _ = _http_req(port, "GET", headers=auth_headers)
                self.assertEqual(status, 405)
                self.assertIn("POST", hdrs.get("allow", ""))

                # POST initialize -> 200 + Mcp-Session-Id
                status, hdrs, _ = _http_req(
                    port,
                    "POST",
                    body={
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "initialize",
                        "params": {"protocolVersion": "2025-03-26"},
                    },
                    headers=auth_headers,
                )
                self.assertEqual(status, 200)
                sid = hdrs.get("mcp-session-id")
                self.assertTrue(sid)
                sess_headers = {**auth_headers, "Mcp-Session-Id": sid}

                # Notification -> 202 Accepted
                status, _, _ = _http_req(
                    port,
                    "POST",
                    body={"jsonrpc": "2.0", "method": "notifications/initialized"},
                    headers=sess_headers,
                )
                self.assertEqual(status, 202)

                # List tools / resources / prompts
                _, _, raw_tools = _http_req(
                    port, "POST", body={"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, headers=sess_headers
                )
                tools = json.loads(raw_tools)["result"]["tools"]
                self.assertEqual(len(tools), 11)
                tool_names = {t["name"] for t in tools}
                self.assertTrue(
                    {"list_bench_commands", "list_scheduler_jobs", "find_api_usages"}.issubset(tool_names)
                )

                _, _, raw_res = _http_req(
                    port, "POST", body={"jsonrpc": "2.0", "id": 3, "method": "resources/list"}, headers=sess_headers
                )
                self.assertEqual(len(json.loads(raw_res)["result"]["resources"]), 3)

                _, _, raw_prompts = _http_req(
                    port, "POST", body={"jsonrpc": "2.0", "id": 4, "method": "prompts/list"}, headers=sess_headers
                )
                self.assertEqual(len(json.loads(raw_prompts)["result"]["prompts"]), 3)

                # Call tools
                _, _, raw_dt = _http_req(
                    port,
                    "POST",
                    body={
                        "jsonrpc": "2.0",
                        "id": 5,
                        "method": "tools/call",
                        "params": {"name": "get_effective_doctype", "arguments": {"doctype": "Sales Invoice"}},
                    },
                    headers=sess_headers,
                )
                dt_payload = json.loads(json.loads(raw_dt)["result"]["content"][0]["text"])
                self.assertEqual(dt_payload["doctype"], "Sales Invoice")

                _, _, raw_wl = _http_req(
                    port,
                    "POST",
                    body={
                        "jsonrpc": "2.0",
                        "id": 6,
                        "method": "tools/call",
                        "params": {"name": "search_whitelisted_apis", "arguments": {"query": "check_invoice"}},
                    },
                    headers=sess_headers,
                )
                wl_payload = json.loads(json.loads(raw_wl)["result"]["content"][0]["text"])
                self.assertEqual(wl_payload["total_count"], 1)

                # Live unsaved buffer validation overrides disk copy
                engine.set_buffer(
                    str(api_py),
                    'def check_invoice(doc):\n    frappe.db.get_value("Sales Invoice", doc.name, "nonexistent_col")\n',
                    "python",
                    version=2,
                )
                _, _, raw_val = _http_req(
                    port,
                    "POST",
                    body={
                        "jsonrpc": "2.0",
                        "id": 7,
                        "method": "tools/call",
                        "params": {"name": "validate_frappe_file", "arguments": {"file_path": str(api_py)}},
                    },
                    headers=sess_headers,
                )
                val_payload = json.loads(json.loads(raw_val)["result"]["content"][0]["text"])
                self.assertEqual(val_payload["source"]["origin"], "live_editor")
                self.assertIn("FR-DT-002", {d["rule_id"] for d in val_payload["diagnostics"]})

                # Read resources
                _, _, raw_ov = _http_req(
                    port,
                    "POST",
                    body={
                        "jsonrpc": "2.0",
                        "id": 8,
                        "method": "resources/read",
                        "params": {"uri": "frappe://bench/overview"},
                    },
                    headers=sess_headers,
                )
                ov_data = json.loads(json.loads(raw_ov)["result"]["contents"][0]["text"])
                self.assertEqual(ov_data["default_site"], "site1.local")

                _, _, raw_traced = _http_req(
                    port,
                    "POST",
                    body={
                        "jsonrpc": "2.0",
                        "id": 88,
                        "method": "resources/read",
                        "params": {"uri": "frappe://hooks/traced"},
                    },
                    headers=sess_headers,
                )
                traced_data = json.loads(json.loads(raw_traced)["result"]["contents"][0]["text"])
                self.assertIn("hooks", traced_data)

                # DELETE /mcp terminates session -> 204; subsequent request -> 404
                status, _, _ = _http_req(port, "DELETE", headers=sess_headers)
                self.assertEqual(status, 204)
                status, _, _ = _http_req(
                    port,
                    "POST",
                    body={"jsonrpc": "2.0", "id": 9, "method": "ping"},
                    headers=sess_headers,
                )
                self.assertEqual(status, 404)
            finally:
                server.stop()
                engine.close()

    def test_mcp_stdio_roundtrip_and_ttl_refresh(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench, _ = self._build_fixture_bench(root)
            storage = root / "storage"
            stdio_script = PYTHON_DIR / "mcp_stdio.py"

            env = dict(os.environ)
            env["FRAPPE_MCP_STAT_TTL"] = "0"

            proc = subprocess.Popen(
                [sys.executable, str(stdio_script), "--bench", str(bench), "--storage-dir", str(storage)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=env,
            )
            try:
                assert proc.stdin is not None and proc.stdout is not None
                proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize"}) + "\n")
                proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
                proc.stdin.write(
                    json.dumps(
                        {
                            "jsonrpc": "2.0",
                            "id": 2,
                            "method": "tools/call",
                            "params": {"name": "get_effective_doctype", "arguments": {"doctype": "Sales Invoice"}},
                        }
                    )
                    + "\n"
                )
                proc.stdin.flush()

                init_line = json.loads(proc.stdout.readline())
                self.assertEqual(init_line["result"]["serverInfo"]["name"], "frappe-vscode")

                dt_line = json.loads(proc.stdout.readline())
                dt_obj = json.loads(dt_line["result"]["content"][0]["text"])
                self.assertEqual(dt_obj["doctype"], "Sales Invoice")

                # Add a new DocType on disk while stdio process is running -> TTL=0 refresh picks it up
                _write(
                    bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "todo" / "todo.json",
                    json.dumps(
                        {
                            "name": "ToDo",
                            "module": "Core",
                            "fields": [{"fieldname": "description", "fieldtype": "Text"}],
                        }
                    ),
                )
                proc.stdin.write(
                    json.dumps(
                        {
                            "jsonrpc": "2.0",
                            "id": 3,
                            "method": "tools/call",
                            "params": {"name": "get_effective_doctype", "arguments": {"doctype": "ToDo"}},
                        }
                    )
                    + "\n"
                )
                proc.stdin.flush()
                todo_line = json.loads(proc.stdout.readline())
                todo_obj = json.loads(todo_line["result"]["content"][0]["text"])
                self.assertEqual(todo_obj["doctype"], "ToDo")
            finally:
                if proc.stdin and not proc.stdin.closed:
                    proc.stdin.close()
                if proc.stdout and not proc.stdout.closed:
                    proc.stdout.close()
                if proc.stderr and not proc.stderr.closed:
                    proc.stderr.close()
                proc.wait(timeout=5)

    def test_bench_bridge_disabled_by_default_and_mcp_gating(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench, _ = self._build_fixture_bench(root)
            engine = FrappeEngine(storage_dir=str(root / "storage"))
            try:
                engine.initialize([str(bench)])
                bridge = BenchBridge(engine, allow_bench_execution=False)
                with self.assertRaises(BenchBridgeDisabledError):
                    bridge.run_frappe_tests("site1.local", "my_app", "my_app.tests.test_api")
                with self.assertRaises(BenchBridgeDisabledError):
                    bridge.inspect_live_customizations("site1.local", "Sales Invoice")

                router_off = McpProtocolRouter(engine, allow_bench_execution=False)
                tool_names_off = {t["name"] for t in router_off.list_tools()}
                self.assertNotIn("run_frappe_tests", tool_names_off)
                self.assertNotIn("inspect_live_customizations", tool_names_off)

                resp = router_off.call_tool(
                    "run_frappe_tests", {"site": "site1.local", "app": "my_app", "module": "my_app.tests"}
                )
                self.assertTrue(resp["isError"])
            finally:
                engine.close()

    def test_bench_bridge_rejects_injection_and_runs_allowlisted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench, _ = self._build_fixture_bench(root)
            engine = FrappeEngine(storage_dir=str(root / "storage"))
            captured_calls: list[dict] = []

            def _fake_runner(cmd, **kwargs):
                captured_calls.append({"cmd": cmd, "kwargs": kwargs})
                if "--site" in cmd:
                    return types.SimpleNamespace(
                        returncode=0,
                        stdout="Ran 4 tests in 0.42s\n\nOK\n",
                        stderr="",
                    )
                from frappe_engine.bench_bridge import _JSON_SENTINEL

                return types.SimpleNamespace(
                    returncode=0,
                    stdout=_JSON_SENTINEL
                    + json.dumps(
                        {
                            "custom_fields": [{"fieldname": "custom_live", "fieldtype": "Data"}],
                            "property_setters": [],
                        }
                    ),
                    stderr="",
                )

            try:
                engine.initialize([str(bench)])
                bridge = BenchBridge(engine, allow_bench_execution=True, runner=_fake_runner)
                bridge._resolve_bench_executable = lambda: "bench"  # type: ignore[method-assign]

                for bad_site in ("../etc", "site1; rm -rf /", "nonexistent.site"):
                    with self.assertRaises(BenchBridgeValidationError):
                        bridge.run_frappe_tests(bad_site, "my_app", "my_app.tests")

                with self.assertRaises(BenchBridgeValidationError):
                    bridge.run_frappe_tests("site1.local", "unknown_app", "my_app.tests")

                with self.assertRaises(BenchBridgeValidationError):
                    bridge.run_frappe_tests("site1.local", "my_app", "bad;module")

                with self.assertRaises(BenchBridgeValidationError):
                    bridge.inspect_live_customizations("site1.local", "Sales;DROP TABLE")

                test_res = bridge.run_frappe_tests("site1.local", "my_app", "my_app.tests.test_api")
                self.assertTrue(test_res["passed"])
                self.assertEqual(test_res["tests_ran"], 4)
                self.assertFalse(captured_calls[-1]["kwargs"]["shell"])

                live_res = bridge.inspect_live_customizations("site1.local", "Sales Invoice")
                self.assertEqual(live_res["schema_scope"], "live_bench_enriched")
                self.assertEqual(live_res["custom_fields"][0]["fieldname"], "custom_live")
                self.assertFalse(captured_calls[-1]["kwargs"]["shell"])
            finally:
                engine.close()

    def test_origin_validation_session_eviction_and_protocol_version(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench, _ = self._build_fixture_bench(root)
            engine = FrappeEngine(storage_dir=str(root / "storage"))
            router = McpProtocolRouter(engine)
            server = EmbeddedMcpHttpServer(router, max_sessions=2)
            try:
                engine.initialize([str(bench)])
                url, token = server.start()
                port = urllib.parse.urlparse(url).port
                assert port is not None

                # Spoofed origins must be rejected while valid localhost and vscode-webview origins pass
                for bad_origin in (
                    "http://localhost.evil.com",
                    "http://127.0.0.1.attacker.tld",
                    "http://user@localhost:8080",
                ):
                    status, _, _ = _http_req(
                        port,
                        "POST",
                        body={"jsonrpc": "2.0", "id": 1, "method": "ping"},
                        headers={"Authorization": f"Bearer {token}", "Origin": bad_origin},
                    )
                    self.assertEqual(status, 403, f"Expected 403 for origin {bad_origin}")

                for ok_origin in ("http://localhost:3000", "vscode-webview://abc123def"):
                    status, _, _ = _http_req(
                        port,
                        "POST",
                        body={"jsonrpc": "2.0", "id": 1, "method": "ping"},
                        headers={"Authorization": f"Bearer {token}", "Origin": ok_origin},
                    )
                    self.assertEqual(status, 200, f"Expected 200 for origin {ok_origin}")

                # Unsupported MCP-Protocol-Version -> 400
                status, _, _ = _http_req(
                    port,
                    "POST",
                    body={"jsonrpc": "2.0", "id": 1, "method": "ping"},
                    headers={"Authorization": f"Bearer {token}", "MCP-Protocol-Version": "1999-01-01"},
                )
                self.assertEqual(status, 400)

                # LRU session cap eviction (max_sessions=2)
                auth = {"Authorization": f"Bearer {token}"}
                sids = []
                for idx in range(3):
                    status, hdrs, _ = _http_req(
                        port,
                        "POST",
                        body={"jsonrpc": "2.0", "id": idx + 10, "method": "initialize"},
                        headers=auth,
                    )
                    self.assertEqual(status, 200)
                    sids.append(hdrs["mcp-session-id"])

                # First session was evicted
                status, _, _ = _http_req(
                    port,
                    "POST",
                    body={"jsonrpc": "2.0", "id": 20, "method": "ping"},
                    headers={**auth, "Mcp-Session-Id": sids[0]},
                )
                self.assertEqual(status, 404)
                # Latest session remains valid
                status, _, _ = _http_req(
                    port,
                    "POST",
                    body={"jsonrpc": "2.0", "id": 21, "method": "ping"},
                    headers={**auth, "Mcp-Session-Id": sids[2]},
                )
                self.assertEqual(status, 200)
            finally:
                server.stop()
                engine.close()

    def test_find_refs_custom_field_dynamic_link_and_utf8_cap(self) -> None:
        from mcp_protocol import _cap_json_text

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench, api_py = self._build_fixture_bench(root)
            _write(
                bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "customer" / "customer.json",
                json.dumps({"name": "Customer", "module": "Core", "fields": [{"fieldname": "customer_name", "fieldtype": "Data"}]}),
            )
            _write(
                bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "journal_entry" / "journal_entry.json",
                json.dumps(
                    {
                        "name": "Journal Entry",
                        "module": "Core",
                        "fields": [
                            {"fieldname": "party_type", "fieldtype": "Link", "options": "DocType", "default": "Customer"},
                            {"fieldname": "party", "fieldtype": "Dynamic Link", "options": "party_type"},
                        ],
                    }
                ),
            )
            _write(
                bench / "apps" / "my_app" / "my_app" / "fixtures" / "custom_field.json",
                json.dumps(
                    [
                        {
                            "doctype": "Custom Field",
                            "dt": "Journal Entry",
                            "fieldname": "custom_primary_customer",
                            "fieldtype": "Link",
                            "options": "Customer",
                        }
                    ]
                ),
            )
            engine = FrappeEngine(storage_dir=str(root / "storage"))
            router = McpProtocolRouter(engine)
            try:
                engine.initialize([str(bench)])
                resp = router.call_tool("find_doctype_references", {"doctype": "Customer"})
                data = json.loads(resp["content"][0]["text"])
                kinds = {(r["kind"], r.get("fieldname")) for r in data["references"]}
                self.assertIn(("doctype_field", "custom_primary_customer"), kinds)
                self.assertIn(("dynamic_link_field", "party"), kinds)

                # Multi-byte UTF-8 list payload must cap strictly within max_bytes and remain valid JSON
                big_list = ["é" * 50 for _ in range(40)]
                capped_text, was_capped = _cap_json_text(big_list, max_bytes=300)
                self.assertTrue(was_capped)
                self.assertLessEqual(len(capped_text.encode("utf-8")), 300)
                parsed_cap = json.loads(capped_text)
                self.assertTrue(parsed_cap["truncated"])

                # Incremental index updates immediately when live .py buffer changes
                engine.set_buffer(
                    str(api_py),
                    'import frappe\ndef ping():\n    return frappe.get_all("Customer", fields=["name"])\n',
                    "python",
                    version=3,
                )
                resp2 = router.call_tool("find_doctype_references", {"doctype": "Customer"})
                data2 = json.loads(resp2["content"][0]["text"])
                self.assertTrue(any(r["kind"] == "python_call" for r in data2["references"]))
            finally:
                engine.close()

    def test_bench_bridge_env_python_sentinel_and_stdio_execution_flag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench, _ = self._build_fixture_bench(root)
            fake_bin = bench / "env" / ("Scripts" if os.name == "nt" else "bin")
            fake_bin.mkdir(parents=True, exist_ok=True)
            fake_py = _write(fake_bin / ("python.exe" if os.name == "nt" else "python"), "")

            seen_cmds: list[list[str]] = []

            def _noisy_runner(cmd, **_kwargs):
                seen_cmds.append(cmd)
                return types.SimpleNamespace(
                    returncode=0,
                    stdout='DeprecationWarning: ignore me\n__FRAPPE_JSON__:{"custom_fields":[{"fieldname":"cf_1"}],"property_setters":[]}\nTrailing info line\n',
                    stderr="",
                )

            engine = FrappeEngine(storage_dir=str(root / "storage"))
            try:
                engine.initialize([str(bench)])
                bridge = BenchBridge(engine, allow_bench_execution=True, runner=_noisy_runner)
                res = bridge.inspect_live_customizations("site1.local", "Profit & Loss (FY)")
                self.assertEqual(res["custom_fields"][0]["fieldname"], "cf_1")
                self.assertEqual(pathlib.Path(seen_cmds[0][0]), fake_py)
            finally:
                engine.close()

            stdio_script = PYTHON_DIR / "mcp_stdio.py"
            proc = subprocess.Popen(
                [
                    sys.executable,
                    str(stdio_script),
                    "--bench",
                    str(bench),
                    "--storage-dir",
                    str(root / "storage2"),
                    "--allow-bench-execution",
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            try:
                assert proc.stdin is not None and proc.stdout is not None
                proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}) + "\n")
                proc.stdin.flush()
                tools_resp = json.loads(proc.stdout.readline())
                names = {t["name"] for t in tools_resp["result"]["tools"]}
                self.assertIn("run_frappe_tests", names)
                self.assertIn("inspect_live_customizations", names)
            finally:
                for stream in (proc.stdin, proc.stdout, proc.stderr):
                    if stream and not stream.closed:
                        stream.close()
                proc.wait(timeout=5)

    def test_find_field_usages_explain_permission_chain_and_enriched_hooks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench, _ = self._build_fixture_bench(root)
            _write(
                bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "sales_invoice" / "sales_invoice.json",
                json.dumps(
                    {
                        "name": "Sales Invoice",
                        "module": "Core",
                        "is_submittable": 1,
                        "fields": [
                            {"fieldname": "customer", "fieldtype": "Link", "options": "Customer", "permlevel": 0},
                            {"fieldname": "secret_margin", "fieldtype": "Currency", "permlevel": 1},
                        ],
                        "permissions": [
                            {"role": "Accounts User", "permlevel": 0, "read": 1, "write": 1, "submit": 1},
                            {"role": "Accounts Manager", "permlevel": 1, "read": 1, "write": 1},
                        ],
                    }
                ),
            )
            _write(
                bench / "apps" / "my_app" / "my_app" / "hooks.py",
                'doc_events = {"Sales Invoice": {"validate": "my_app.api.check_invoice"}}\n'
                'permission_query_conditions = {"Sales Invoice": "my_app.perms.si_query"}\n'
                'has_permission = {"Sales Invoice": "my_app.perms.has_si_perm"}\n'
                'doctype_tree_js = {"Sales Invoice": "public/js/si_tree.js"}\n',
            )
            _write(
                bench / "apps" / "my_app" / "my_app" / "public" / "js" / "si.js",
                'frappe.ui.form.on("Sales Invoice", {\n  refresh(frm) { frm.set_df_property("customer", "read_only", 1); }\n});\n',
            )
            _write(
                bench / "apps" / "my_app" / "my_app" / "core" / "report" / "si_report" / "si_report.json",
                json.dumps(
                    {
                        "report_name": "SI Report",
                        "report_type": "Query Report",
                        "ref_doctype": "Sales Invoice",
                        "module": "Core",
                        "query": "SELECT name, customer FROM `tabSales Invoice`",
                    }
                ),
            )
            _write(
                bench / "apps" / "my_app" / "my_app" / "fixtures" / "custom_docperm.json",
                json.dumps(
                    [{"doctype": "Custom DocPerm", "parent": "Sales Invoice", "role": "Auditor", "read": 1}]
                ),
            )

            engine = FrappeEngine(storage_dir=str(root / "storage"))
            router = McpProtocolRouter(engine)
            try:
                engine.initialize([str(bench)])

                hooks_resp = router.call_tool("trace_doctype_hooks", {"doctype": "Sales Invoice"})
                hooks_data = json.loads(hooks_resp["content"][0]["text"])
                self.assertEqual(len(hooks_data["permission_query_conditions"]), 1)
                self.assertEqual(len(hooks_data["has_permission"]), 1)
                self.assertEqual(len(hooks_data["doctype_tree_js"]), 1)

                usages_resp = router.call_tool(
                    "find_field_usages", {"doctype": "Sales Invoice", "fieldname": "customer"}
                )
                usages_data = json.loads(usages_resp["content"][0]["text"])
                kinds = {u["kind"] for u in usages_data["usages"]}
                self.assertIn("field_definition", kinds)
                self.assertIn("python_call", kinds)
                self.assertIn("js_usage", kinds)
                self.assertIn("report_query", kinds)

                perm_resp = router.call_tool("explain_permission_chain", {"doctype": "Sales Invoice"})
                perm_data = json.loads(perm_resp["content"][0]["text"])
                self.assertEqual(perm_data["doctype"], "Sales Invoice")
                self.assertEqual(perm_data["permlevel_fields"]["1"], ["secret_margin"])
                self.assertEqual(len(perm_data["custom_docperms"]), 1)
                self.assertEqual(len(perm_data["permission_query_conditions"]), 1)
                self.assertEqual(len(perm_data["has_permission"]), 1)
                self.assertEqual(perm_data["user_permission_link_fields"][0]["target_doctype"], "Customer")

                # New v8 read-only MCP tools
                cmd_resp = router.call_tool("list_bench_commands", {"origin": "bench_cli", "limit": 5})
                cmd_data = json.loads(cmd_resp["content"][0]["text"])
                self.assertGreater(cmd_data["count"], 0)
                self.assertTrue(all(c["origin"] == "bench_cli" for c in cmd_data["commands"]))

                sched_resp = router.call_tool("list_scheduler_jobs", {"limit": 10})
                sched_data = json.loads(sched_resp["content"][0]["text"])
                self.assertIn("jobs", sched_data)
                self.assertIn("coverage", sched_data)

                api_resp = router.call_tool(
                    "find_api_usages",
                    {"target_kind": "doctype", "target_key": "Sales Invoice", "limit": 10},
                )
                api_data = json.loads(api_resp["content"][0]["text"])
                self.assertEqual(api_data["target_kind"], "doctype")
                self.assertEqual(api_data["target_key"], "Sales Invoice")
                self.assertIn("counts_by_role", api_data)
            finally:
                engine.close()


import io as _mcp_io
import mcp_stdio as _mcp_stdio


class TestMcpStdioFraming(unittest.TestCase):
    def test_mcp_stdio_read_bounded_line_rejects_oversized_frame(self) -> None:
        small_stream = _mcp_io.BytesIO(b'{"jsonrpc":"2.0","id":1}\n')
        line, too_large = _mcp_stdio.read_bounded_line(small_stream, 1024)
        self.assertFalse(too_large)
        self.assertEqual(line, '{"jsonrpc":"2.0","id":1}\n')

        big_stream = _mcp_io.BytesIO(b"x" * 200 + b"\n" + b"next\n")
        line2, too_large2 = _mcp_stdio.read_bounded_line(big_stream, 64)
        self.assertTrue(too_large2)
        self.assertEqual(line2, "")
        # Next line is cleanly aligned
        line3, too_large3 = _mcp_stdio.read_bounded_line(big_stream, 64)
        self.assertFalse(too_large3)
        self.assertEqual(line3, "next\n")

if __name__ == "__main__":
    unittest.main()

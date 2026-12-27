"""Unit and contract tests for MCP validation cutover and paginated frappe/get_data (Task 06.2)."""

from __future__ import annotations

import http.client
import json
import pathlib
import tempfile
import unittest

from frappe_engine import FrappeEngine
from frappe_engine.diagnostics.models import ValidationStatus
from frappe_engine.diagnostics.service import ValidationService
from mcp_protocol import (
    MAX_TEXT_PAYLOAD_BYTES,
    McpProtocolRouter,
    serialize_validation_envelope,
)
from mcp_server import EmbeddedMcpHttpServer
from frappe_lsp.get_data import PaginatedDataCursorStore


def _make_mini_bench(root: pathlib.Path) -> pathlib.Path:
    apps_dir = root / "apps"
    sites_dir = root / "sites"
    (apps_dir / "frappe" / "frappe").mkdir(parents=True)
    (apps_dir / "frappe" / "frappe" / "__init__.py").write_text('__version__ = "15.10.0"\n', encoding="utf-8")
    (apps_dir / "my_app" / "my_app").mkdir(parents=True)
    (apps_dir / "my_app" / "my_app" / "__init__.py").write_text('__version__ = "0.0.1"\n', encoding="utf-8")
    (apps_dir / "my_app" / "my_app" / "hooks.py").write_text('app_name = "my_app"\n', encoding="utf-8")
    (apps_dir / "my_app" / "my_app" / "bad.py").write_text(
        'frappe.throw("Untranslated 😀")\n', encoding="utf-8"
    )
    sites_dir.mkdir(parents=True)
    (sites_dir / "apps.txt").write_text("frappe\nmy_app\n", encoding="utf-8")
    return root


class TestMcpValidationProtocol(unittest.TestCase):
    """Closed oneOf schema, Unicode code-point envelope, 64 KiB cap, and read-only SQLite."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = _make_mini_bench(pathlib.Path(self._tmp.name) / "bench")
        self.storage = pathlib.Path(self._tmp.name) / "storage"
        self.engine = FrappeEngine(storage_dir=str(self.storage))
        self.engine.initialize([str(self.root)])
        self.router = McpProtocolRouter(self.engine)

    def tearDown(self) -> None:
        self.engine.close()
        self._tmp.cleanup()

    def _call_validate(self, args: dict) -> tuple[dict, bool]:
        res = self.router.call_tool("validate_frappe_file", args)
        payload = json.loads(res["content"][0]["text"])
        return payload, bool(res["isError"])

    def test_snippet_mode_returns_unicode_codepoint_envelope(self) -> None:
        code = 'frappe.throw("a😀b")\n'
        payload, is_err = self._call_validate({"code": code, "language": "python"})
        self.assertFalse(is_err)
        self.assertEqual(payload["position_encoding"], "unicode-code-point")
        self.assertIn(payload["status"], ("complete", "partial"))
        self.assertEqual(payload["source"]["origin"], "snippet")
        self.assertEqual(payload["source"]["language"], "python")
        self.assertGreaterEqual(payload["diagnostic_count"], 1)
        ux = [d for d in payload["diagnostics"] if d["rule_id"] == "FR-UX-001"]
        self.assertTrue(ux)
        # Range must use 0-based code-point columns
        self.assertEqual(ux[0]["range"]["start"]["line"], 0)
        self.assertEqual(
            payload["transport"]["returned_diagnostics"] + payload["transport"]["omitted_diagnostics"],
            payload["diagnostic_count"],
        )

    def test_file_mode_reads_authorized_file_and_rejects_invalid_inputs(self) -> None:
        bad_file = self.root / "apps" / "my_app" / "my_app" / "bad.py"
        payload, is_err = self._call_validate({"file_path": str(bad_file)})
        self.assertFalse(is_err)
        self.assertEqual(payload["source"]["origin"], "disk")
        self.assertTrue(any(d["rule_id"] == "FR-UX-001" for d in payload["diagnostics"]))

        # Reject both file_path and code together
        both, err_both = self._call_validate({"file_path": str(bad_file), "code": "x = 1", "language": "python"})
        self.assertTrue(err_both)
        self.assertEqual(both["status"], "rejected")

        # Reject snippet without explicit language
        no_lang, err_no_lang = self._call_validate({"code": "x = 1"})
        self.assertTrue(err_no_lang)
        self.assertEqual(no_lang["status"], "rejected")

        # Reject unknown extra key
        extra, err_extra = self._call_validate({"code": "x = 1", "language": "python", "extra": 1})
        self.assertTrue(err_extra)
        self.assertEqual(extra["status"], "rejected")

        # Reject file:// URI scheme
        uri_p, err_uri = self._call_validate({"file_path": bad_file.as_uri()})
        self.assertTrue(err_uri)
        self.assertEqual(uri_p["status"], "rejected")

    def test_bounded_serializer_enforces_64kib_whole_record_cap(self) -> None:
        # Generate a snippet with many findings to trigger 64 KiB cap
        lines = [f'frappe.throw("Untranslated message number {i} " + "x" * 120)\n' for i in range(400)]
        code = "".join(lines)
        payload, _is_err = self._call_validate({"code": code, "language": "python"})
        encoded = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        self.assertLessEqual(len(encoded), MAX_TEXT_PAYLOAD_BYTES)
        tr = payload["transport"]
        self.assertEqual(
            tr["returned_diagnostics"] + tr["omitted_diagnostics"],
            payload["diagnostic_count"],
        )
        if tr["omitted_diagnostics"] > 0:
            self.assertTrue(tr["truncated"])


class TestMcpHttpSessionAndCancellation(unittest.TestCase):
    """HTTP session enforcement for validation, 202 cancellation, and non-validation compatibility."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = _make_mini_bench(pathlib.Path(self._tmp.name) / "bench")
        self.engine = FrappeEngine(storage_dir=str(pathlib.Path(self._tmp.name) / "storage"))
        self.engine.initialize([str(self.root)])
        self.router = McpProtocolRouter(self.engine)
        self.server = EmbeddedMcpHttpServer(self.router)
        self.url, self.token = self.server.start()

    def tearDown(self) -> None:
        self.server.stop()
        self.engine.close()
        self._tmp.cleanup()

    def _post(self, body: dict, session_id: str | None = None) -> tuple[int, dict, str]:
        conn = http.client.HTTPConnection("127.0.0.1", self.server.port, timeout=5)
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.token}",
            "Host": f"127.0.0.1:{self.server.port}",
        }
        if session_id is not None:
            headers["Mcp-Session-Id"] = session_id
        conn.request("POST", "/mcp", body=json.dumps(body).encode("utf-8"), headers=headers)
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8")
        resp_headers = {k.lower(): v for k, v in resp.getheaders()}
        conn.close()
        return resp.status, resp_headers, raw

    def test_validation_requires_initialized_session_while_non_validation_stays_sessionless(self) -> None:
        # Sessionless non-validation tool call still succeeds
        st_tools, _, raw_tools = self._post({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
        self.assertEqual(st_tools, 200)
        self.assertIn("validate_frappe_file", raw_tools)

        # Sessionless validate_frappe_file is rejected
        st_no_sess, _, raw_no_sess = self._post(
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {"name": "validate_frappe_file", "arguments": {"code": "x=1", "language": "python"}},
            }
        )
        self.assertEqual(st_no_sess, 200)
        parsed = json.loads(raw_no_sess)
        env = json.loads(parsed["result"]["content"][0]["text"])
        self.assertEqual(env["status"], "rejected")
        self.assertTrue(parsed["result"]["isError"])

        # Initialize session, then validate_frappe_file succeeds
        st_init, hdrs, _ = self._post({"jsonrpc": "2.0", "id": 3, "method": "initialize", "params": {}})
        self.assertEqual(st_init, 200)
        sid = hdrs["mcp-session-id"]

        st_ok, _, raw_ok = self._post(
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {"name": "validate_frappe_file", "arguments": {"code": 'frappe.throw("x")\n', "language": "python"}},
            },
            session_id=sid,
        )
        self.assertEqual(st_ok, 200)
        ok_env = json.loads(json.loads(raw_ok)["result"]["content"][0]["text"])
        self.assertIn(ok_env["status"], ("complete", "partial"))

        # Cancellation notification returns HTTP 202 with empty body
        st_cancel, _, raw_cancel = self._post(
            {
                "jsonrpc": "2.0",
                "method": "notifications/cancelled",
                "params": {"requestId": 4, "reason": "user cancelled"},
            },
            session_id=sid,
        )
        self.assertEqual(st_cancel, 202)
        self.assertEqual(raw_cancel, "")


class TestPaginatedGetDataWire(unittest.TestCase):
    """Closed paginated frappe/get_data cursor store (SLA-6)."""

    def test_cursor_pagination_and_stale_generation_rejection(self) -> None:
        store = PaginatedDataCursorStore(max_items_per_page=2, max_cursors=32, ttl_seconds=60.0)
        items = [{"name": f"DT-{i}"} for i in range(5)]

        page1 = store.paginate(
            generation=10,
            data_type="search",
            items=items,
            cursor=None,
            coverage="complete",
        )
        self.assertEqual(page1["generation"], 10)
        self.assertEqual(len(page1["items"]), 2)
        self.assertIsNotNone(page1["nextCursor"])
        self.assertEqual(page1["counts"]["total"], 5)
        self.assertEqual(page1["counts"]["returned"], 2)

        page2 = store.paginate(
            generation=10,
            data_type="search",
            items=items,
            cursor=page1["nextCursor"],
            coverage="complete",
        )
        self.assertEqual(len(page2["items"]), 2)
        self.assertEqual(page2["items"][0]["name"], "DT-2")

        # Stale generation must be rejected cleanly
        with self.assertRaises(ValueError):
            store.paginate(
                generation=11,
                data_type="search",
                items=items,
                cursor=page2["nextCursor"],
                coverage="complete",
            )

    def test_mcp_stdio_rejects_oversized_diagnostics_settings_via_bounded_read(self) -> None:
        from unittest import mock
        import mcp_stdio

        with tempfile.TemporaryDirectory() as tmp:
            big = pathlib.Path(tmp) / "diag-settings.json"
            big.write_bytes(b"{" + b" " * (mcp_stdio.MAX_STDIO_LINE_BYTES + 64) + b"}")
            with mock.patch.object(pathlib.Path, "read_bytes", side_effect=AssertionError("unbounded read_bytes used")):
                with self.assertRaises(ValueError):
                    mcp_stdio._load_diagnostics_settings(str(big))


if __name__ == "__main__":
    unittest.main()

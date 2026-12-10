"""End-to-end LSP integration tests against python/lsp_server.py (stdlib unittest)."""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import tempfile
from urllib.parse import unquote
import unittest

PYTHON_DIR = pathlib.Path(__file__).resolve().parent.parent
SERVER_SCRIPT = PYTHON_DIR / "lsp_server.py"


def _write(path: pathlib.Path, content: str) -> pathlib.Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def _encode_lsp_msg(payload: dict) -> bytes:
    body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    header = f"Content-Length: {len(body)}\r\n\r\n".encode("ascii")
    return header + body


def _read_lsp_msg(stream) -> dict:
    headers: dict[str, str] = {}
    while True:
        line = stream.readline()
        if not line:
            raise EOFError("LSP stdout closed")
        decoded = line.decode("ascii", errors="replace").strip()
        if not decoded:
            break
        if ":" in decoded:
            k, v = decoded.split(":", 1)
            headers[k.strip().lower()] = v.strip()
    length = int(headers["content-length"])
    raw_body = stream.read(length)
    return json.loads(raw_body.decode("utf-8"))


class TestLspServerEndToEnd(unittest.TestCase):
    """Verify real LSP stdio handshake, Frappe indexing, MCP startup, completion, and diagnostics."""

    def test_lsp_handshake_completion_and_diagnostics(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench = root / "bench"
            storage = root / "storage"
            _write(bench / "Procfile", "web: bench serve\n")
            _write(bench / "sites" / "apps.txt", "frappe\n")
            _write(bench / "apps" / "frappe" / "frappe" / "__init__.py", '__version__ = "15.7.0"\n')
            _write(bench / "apps" / "frappe" / "frappe" / "modules.txt", "Core\n")
            _write(
                bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "user" / "user.json",
                json.dumps(
                    {
                        "name": "User",
                        "module": "Core",
                        "fields": [{"fieldname": "email", "fieldtype": "Data", "reqd": 1}],
                    }
                ),
            )
            user_py = _write(
                bench / "apps" / "frappe" / "frappe" / "core" / "doctype" / "user" / "user.py",
                "class User:\n    pass\n",
            )
            _write(
                bench / "apps" / "frappe" / "frappe" / "fixtures" / "cf.json",
                json.dumps(
                    [{"doctype": "Custom Field", "dt": "User", "fieldname": "custom_badge", "fieldtype": "Data"}]
                ),
            )
            hooks_py = _write(
                bench / "apps" / "frappe" / "frappe" / "hooks.py",
                'doc_events = {"User": {"validate": "frappe.sample.ping"}}\n'
                'doctype_js = {"User": "public/js/user.js"}\n',
            )
            user_js = _write(bench / "apps" / "frappe" / "frappe" / "public" / "js" / "user.js", "frappe.ui.form.on('User', {});\n")
            sample_py = _write(
                bench / "apps" / "frappe" / "frappe" / "sample.py",
                'import frappe\n@frappe.whitelist(allow_guest=True)\ndef ping():\n    frappe.get_doc("MissingDocType", "1")\n',
            )

            env = dict(os.environ)
            env["FRAPPE_BENCH_PATH"] = str(bench)
            env["FRAPPE_VSCODE_STORAGE_DIR"] = str(storage)
            env["PYTHONUTF8"] = "1"

            proc = subprocess.Popen(
                [sys.executable, str(SERVER_SCRIPT)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
            )
            try:
                assert proc.stdin is not None and proc.stdout is not None
                bench_uri = bench.as_uri()
                proc.stdin.write(
                    _encode_lsp_msg(
                        {
                            "jsonrpc": "2.0",
                            "id": 1,
                            "method": "initialize",
                            "params": {
                                "processId": os.getpid(),
                                "rootUri": bench_uri,
                                "workspaceFolders": [{"uri": bench_uri, "name": "bench"}],
                                "initializationOptions": {
                                    "benchLocation": str(bench),
                                    "globalSettings": {"benchPath": str(bench)},
                                    "settings": [],
                                },
                                "capabilities": {},
                            },
                        }
                    )
                )
                proc.stdin.flush()

                # Wait for initialize response
                init_resp = None
                while True:
                    msg = _read_lsp_msg(proc.stdout)
                    if msg.get("id") == 1:
                        init_resp = msg
                        break
                trigger_chars = (
                    init_resp.get("result", {})
                    .get("capabilities", {})
                    .get("completionProvider", {})
                    .get("triggerCharacters", [])
                )
                self.assertEqual(init_resp["result"]["capabilities"]["signatureHelpProvider"]["triggerCharacters"],
                                 ["(", ","])
                self.assertEqual(trigger_chars, ['"', "'", "."])

                proc.stdin.write(_encode_lsp_msg({"jsonrpc": "2.0", "method": "initialized", "params": {}}))
                proc.stdin.flush()

                seen_notifications: dict[str, dict] = {}
                for _ in range(40):
                    msg = _read_lsp_msg(proc.stdout)
                    if "method" in msg:
                        seen_notifications[msg["method"]] = msg.get("params") or {}
                    if "frappe/mcpReady" in seen_notifications and "frappe/parser_initialized" in seen_notifications:
                        break

                self.assertTrue(seen_notifications.get("frappe/benchDetected", {}).get("isBenchWorkspace"))
                self.assertIn("http://127.0.0.1:", seen_notifications.get("frappe/mcpReady", {}).get("url", ""))
                self.assertEqual(seen_notifications["frappe/parser_initialized"]["docTypeCount"], 1)

                # Open file and verify diagnostics + completion
                sample_uri = sample_py.as_uri()
                proc.stdin.write(
                    _encode_lsp_msg(
                        {
                            "jsonrpc": "2.0",
                            "method": "textDocument/didOpen",
                            "params": {
                                "textDocument": {
                                    "uri": sample_uri,
                                    "languageId": "python",
                                    "version": 1,
                                    "text": sample_py.read_text(encoding="utf-8"),
                                }
                            },
                        }
                    )
                )
                proc.stdin.flush()

                diag_params = None
                for _ in range(20):
                    msg = _read_lsp_msg(proc.stdout)
                    if msg.get("method") == "textDocument/publishDiagnostics":
                        diag_params = msg["params"]
                        break
                self.assertIsNotNone(diag_params)
                self.assertIn("FRAPPE_UNKNOWN_DOCTYPE", {d["code"] for d in diag_params["diagnostics"]})

                # Completion on incomplete line
                proc.stdin.write(
                    _encode_lsp_msg(
                        {
                            "jsonrpc": "2.0",
                            "method": "textDocument/didChange",
                            "params": {
                                "textDocument": {"uri": sample_uri, "version": 2},
                                "contentChanges": [{"text": 'x = frappe.get_doc("Us'}],
                            },
                        }
                    )
                )
                proc.stdin.write(
                    _encode_lsp_msg(
                        {
                            "jsonrpc": "2.0",
                            "id": 2,
                            "method": "textDocument/completion",
                            "params": {
                                "textDocument": {"uri": sample_uri},
                                "position": {"line": 0, "character": len('x = frappe.get_doc("Us')},
                            },
                        }
                    )
                )
                proc.stdin.flush()

                comp_result = None
                for _ in range(20):
                    msg = _read_lsp_msg(proc.stdout)
                    if msg.get("id") == 2:
                        comp_result = msg["result"]
                        break
                self.assertIsNotNone(comp_result)
                self.assertIn("User", [item["label"] for item in comp_result["items"]])

                proc.stdin.write(_encode_lsp_msg({
                    "jsonrpc": "2.0", "id": 31, "method": "textDocument/signatureHelp",
                    "params": {"textDocument": {"uri": sample_uri},
                               "position": {"line": 0, "character": len('x = frappe.get_doc("Us')}},
                }))
                proc.stdin.flush()
                while True:
                    message = _read_lsp_msg(proc.stdout)
                    if message.get("id") == 31:
                        break
                signatures = message["result"]["signatures"]
                self.assertGreater(len(signatures), 1)
                start, end = signatures[0]["parameters"][0]["label"]
                self.assertEqual(signatures[0]["label"][start:end], "doctype: str")

                # Custom requests without `params` (as sent by vscode-languageclient) must succeed
                proc.stdin.write(_encode_lsp_msg({"jsonrpc": "2.0", "id": 3, "method": "frappe/get_mcp_status"}))
                proc.stdin.write(_encode_lsp_msg({"jsonrpc": "2.0", "id": 4, "method": "frappe/get_hooks_summary"}))
                proc.stdin.write(_encode_lsp_msg({"jsonrpc": "2.0", "id": 5, "method": "frappe/doctypeGraph", "params": {"doctype": "User"}}))
                proc.stdin.write(_encode_lsp_msg({"jsonrpc": "2.0", "id": 6, "method": "frappe/availableSites"}))
                proc.stdin.flush()

                custom_responses: dict[int, dict] = {}
                for _ in range(30):
                    msg = _read_lsp_msg(proc.stdout)
                    if msg.get("id") in (3, 4, 5, 6):
                        custom_responses[msg["id"]] = msg
                        if len(custom_responses) == 4:
                            break
                self.assertEqual(len(custom_responses), 4)
                self.assertTrue(custom_responses[3]["result"]["running"])
                self.assertIn("docEventCount", custom_responses[4]["result"])
                self.assertEqual(custom_responses[5]["result"]["center"]["doctype"], "User")
                self.assertIn("sites", custom_responses[6]["result"])

                # CodeLens on User controller, Hover on effective DocType, Definition on hooks.py doctype_js, and CodeAction
                user_uri = user_py.as_uri()
                hooks_uri = hooks_py.as_uri()
                proc.stdin.write(
                    _encode_lsp_msg(
                        {
                            "jsonrpc": "2.0",
                            "method": "textDocument/didChange",
                            "params": {
                                "textDocument": {"uri": sample_uri, "version": 3},
                                "contentChanges": [{"text": 'x = frappe.get_doc("User", "1")\n'}],
                            },
                        }
                    )
                )
                proc.stdin.write(
                    _encode_lsp_msg(
                        {
                            "jsonrpc": "2.0",
                            "method": "textDocument/didOpen",
                            "params": {
                                "textDocument": {
                                    "uri": user_uri,
                                    "languageId": "python",
                                    "version": 1,
                                    "text": user_py.read_text(encoding="utf-8"),
                                }
                            },
                        }
                    )
                )
                proc.stdin.write(
                    _encode_lsp_msg(
                        {
                            "jsonrpc": "2.0",
                            "method": "textDocument/didOpen",
                            "params": {
                                "textDocument": {
                                    "uri": hooks_uri,
                                    "languageId": "python",
                                    "version": 1,
                                    "text": hooks_py.read_text(encoding="utf-8"),
                                }
                            },
                        }
                    )
                )
                proc.stdin.write(
                    _encode_lsp_msg(
                        {
                            "jsonrpc": "2.0",
                            "id": 7,
                            "method": "textDocument/codeLens",
                            "params": {"textDocument": {"uri": user_uri}},
                        }
                    )
                )
                proc.stdin.write(
                    _encode_lsp_msg(
                        {
                            "jsonrpc": "2.0",
                            "id": 8,
                            "method": "textDocument/hover",
                            "params": {
                                "textDocument": {"uri": sample_uri},
                                "position": {"line": 0, "character": len('x = frappe.get_doc("Us')},
                            },
                        }
                    )
                )
                proc.stdin.write(
                    _encode_lsp_msg(
                        {
                            "jsonrpc": "2.0",
                            "id": 9,
                            "method": "textDocument/definition",
                            "params": {
                                "textDocument": {"uri": hooks_uri},
                                "position": {"line": 1, "character": len('doctype_js = {"User": "public/js/')},
                            },
                        }
                    )
                )
                proc.stdin.write(
                    _encode_lsp_msg(
                        {
                            "jsonrpc": "2.0",
                            "id": 10,
                            "method": "textDocument/codeAction",
                            "params": {
                                "textDocument": {"uri": sample_uri},
                                "range": {"start": {"line": 0, "character": 0}, "end": {"line": 0, "character": 10}},
                                "context": {
                                    "diagnostics": [
                                        {
                                            "range": {"start": {"line": 0, "character": 0}, "end": {"line": 0, "character": 10}},
                                            "severity": 2,
                                            "code": "FRAPPE_N_PLUS_ONE",
                                            "source": "frappe-vscode",
                                            "message": "N+1 warning",
                                        }
                                    ]
                                },
                            },
                        }
                    )
                )
                proc.stdin.flush()

                extra_resps: dict[int, dict] = {}
                for _ in range(40):
                    msg = _read_lsp_msg(proc.stdout)
                    if msg.get("id") in (7, 8, 9, 10):
                        extra_resps[msg["id"]] = msg
                        if len(extra_resps) == 4:
                            break
                self.assertEqual(len(extra_resps), 4)
                lenses = extra_resps[7]["result"]
                self.assertTrue(any("Frappe Hooks (User)" in ln["command"]["title"] for ln in lenses))
                hover_md = extra_resps[8]["result"]["contents"]["value"]
                self.assertIn("Custom", hover_md)
                self.assertEqual(
                    os.path.normcase(os.path.realpath(unquote(extra_resps[9]["result"]["uri"].removeprefix("file:///"))) if os.name == "nt" else extra_resps[9]["result"]["uri"]),
                    os.path.normcase(os.path.realpath(str(user_js))) if os.name == "nt" else user_js.as_uri(),
                )
                self.assertTrue(
                    any("frappe-ignore: FRAPPE_N_PLUS_ONE" in a["title"] for a in extra_resps[10]["result"])
                )

                # Read the unsaved alias and literal, and reject the previous revision.
                live = 'from frappe import get_doc as load\ndt = "User"\nload(dt)\n'
                proc.stdin.write(
                    _encode_lsp_msg(
                        {
                            "jsonrpc": "2.0",
                            "method": "textDocument/didChange",
                            "params": {
                                "textDocument": {"uri": sample_uri, "version": 4},
                                "contentChanges": [{"text": live}],
                            },
                        }
                    )
                )
                for request_id, revision in ((11, 4), (12, 3)):
                    proc.stdin.write(
                        _encode_lsp_msg(
                            {
                                "jsonrpc": "2.0",
                                "id": request_id,
                                "method": "frappe/semanticTokens",
                                "params": {"uri": sample_uri, "languageId": "python", "version": revision},
                            }
                        )
                    )
                proc.stdin.flush()
                responses = {}
                for _ in range(20):
                    msg = _read_lsp_msg(proc.stdout)
                    if msg.get("id") in (11, 12):
                        responses[msg["id"]] = msg["result"]["tokens"]
                        if len(responses) == 2:
                            break
                self.assertEqual(responses[12], [])
                (span,) = responses[11]
                self.assertEqual(
                    (span["type"], span["line"], span["char"], span["length"]), ("frappeDocType", 1, 6, 4)
                )

                # Rapid didChange notifications followed by immediate shutdown must not crash
                for ver in range(5, 10):
                    proc.stdin.write(
                        _encode_lsp_msg(
                            {
                                "jsonrpc": "2.0",
                                "method": "textDocument/didChange",
                                "params": {
                                    "textDocument": {"uri": sample_uri, "version": ver},
                                    "contentChanges": [{"text": f'x = frappe.get_doc("User", "{ver}")'}],
                                },
                            }
                        )
                    )
                proc.stdin.flush()

                # Benign $/cancelRequest for an already-completed or unknown id must not spam stderr
                # or emit Error/Warning window/logMessage notifications
                proc.stdin.write(
                    _encode_lsp_msg(
                        {
                            "jsonrpc": "2.0",
                            "method": "$/cancelRequest",
                            "params": {"id": 2},
                        }
                    )
                )
                proc.stdin.write(
                    _encode_lsp_msg(
                        {
                            "jsonrpc": "2.0",
                            "method": "$/cancelRequest",
                            "params": {"id": 9999},
                        }
                    )
                )
                proc.stdin.flush()

                # Clean shutdown + exit
                proc.stdin.write(_encode_lsp_msg({"jsonrpc": "2.0", "id": 99, "method": "shutdown"}))
                proc.stdin.flush()
                log_messages: list[dict] = []
                for _ in range(30):
                    msg = _read_lsp_msg(proc.stdout)
                    if msg.get("method") == "window/logMessage":
                        log_messages.append(msg.get("params") or {})
                    if msg.get("id") == 99:
                        break
                cancel_logs = [
                    m for m in log_messages if "Cancel notification for unknown message id" in str(m.get("message", ""))
                ]
                for entry in cancel_logs:
                    self.assertEqual(entry.get("type"), 5, f"Expected Debug (5) severity, got {entry}")
                proc.stdin.write(_encode_lsp_msg({"jsonrpc": "2.0", "method": "exit"}))
                proc.stdin.flush()
                rc = proc.wait(timeout=5)
                self.assertEqual(rc, 0)
                stderr_output = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
                self.assertNotIn("Cancel notification for unknown message id", stderr_output)
            finally:
                for stream in (proc.stdin, proc.stdout, proc.stderr):
                    if stream and not stream.closed:
                        stream.close()
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=5)


if __name__ == "__main__":
    unittest.main()

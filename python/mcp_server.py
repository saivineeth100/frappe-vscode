"""Zero-dependency stdlib Streamable HTTP MCP server bound strictly to 127.0.0.1."""

from __future__ import annotations

import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from mcp_protocol import McpProtocolRouter

MAX_BODY_BYTES = 2 * 1024 * 1024
_ALLOWED_ORIGIN_PREFIXES = (
    "http://127.0.0.1",
    "http://localhost",
    "https://127.0.0.1",
    "https://localhost",
    "vscode-webview://",
)


class _QuietThreadingHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class EmbeddedMcpHttpServer:
    """Embedded localhost MCP Streamable HTTP server managed by the LSP lifecycle."""

    def __init__(self, router: McpProtocolRouter) -> None:
        self.router = router
        self.token = secrets.token_urlsafe(32)
        self._sessions: set[str] = set()
        self._sessions_lock = threading.Lock()
        self._httpd: _QuietThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self.port: int | None = None

    @property
    def url(self) -> str | None:
        if self.port is None:
            return None
        return f"http://127.0.0.1:{self.port}/mcp"

    def start(self) -> tuple[str, str]:
        if self._httpd is not None and self.port is not None:
            return f"http://127.0.0.1:{self.port}/mcp", self.token

        owner = self

        class _Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, format: str, *args: Any) -> None:  # pylint: disable=redefined-builtin
                # Never write HTTP logs (or headers/tokens) to stdout/stderr
                return

            def _send_empty(self, status: int, extra_headers: dict[str, str] | None = None) -> None:
                self.send_response(status)
                self.send_header("Content-Length", "0")
                self.send_header("Cache-Control", "no-store")
                if extra_headers:
                    for k, v in extra_headers.items():
                        self.send_header(k, v)
                self.end_headers()

            def _send_json(
                self,
                status: int,
                payload: dict[str, Any],
                extra_headers: dict[str, str] | None = None,
            ) -> None:
                body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                if extra_headers:
                    for k, v in extra_headers.items():
                        self.send_header(k, v)
                self.end_headers()
                self.wfile.write(body)

            def _check_security(self) -> bool:
                # 1. Host header validation (DNS rebinding defense)
                host = (self.headers.get("Host") or "").strip().lower()
                expected_hosts = {f"127.0.0.1:{owner.port}", f"localhost:{owner.port}"}
                if host not in expected_hosts:
                    self._send_json(403, {"error": "Forbidden Host"})
                    return False

                # 2. Origin header validation
                origin = (self.headers.get("Origin") or "").strip().lower()
                if origin and not origin.startswith(_ALLOWED_ORIGIN_PREFIXES):
                    self._send_json(403, {"error": "Forbidden Origin"})
                    return False

                # 3. Bearer token verification
                auth = self.headers.get("Authorization") or ""
                if not auth.startswith("Bearer "):
                    self._send_json(401, {"error": "Missing Bearer token"})
                    return False
                supplied = auth[len("Bearer ") :].strip()
                if not secrets.compare_digest(supplied, owner.token):
                    self._send_json(403, {"error": "Invalid Bearer token"})
                    return False

                return True

            def do_GET(self) -> None:  # pylint: disable=invalid-name
                if not self._check_security():
                    return
                if self.path.split("?", 1)[0] != "/mcp":
                    self._send_empty(404)
                    return
                self._send_empty(405, {"Allow": "POST, DELETE"})

            def do_DELETE(self) -> None:  # pylint: disable=invalid-name
                if not self._check_security():
                    return
                if self.path.split("?", 1)[0] != "/mcp":
                    self._send_empty(404)
                    return
                sid = self.headers.get("Mcp-Session-Id")
                if sid:
                    with owner._sessions_lock:
                        owner._sessions.discard(sid)
                self._send_empty(204)

            def do_POST(self) -> None:  # pylint: disable=invalid-name
                if not self._check_security():
                    return
                if self.path.split("?", 1)[0] != "/mcp":
                    self._send_empty(404)
                    return

                ctype = (self.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
                if ctype != "application/json":
                    self._send_json(415, {"error": "Content-Type must be application/json"})
                    return

                try:
                    content_length = int(self.headers.get("Content-Length") or "")
                except ValueError:
                    self._send_json(400, {"error": "Valid Content-Length required"})
                    return

                if content_length < 0 or content_length > MAX_BODY_BYTES:
                    self._send_json(413, {"error": "Payload exceeds maximum allowed size"})
                    return

                raw = self.rfile.read(content_length)
                try:
                    msg = json.loads(raw.decode("utf-8"))
                except (UnicodeDecodeError, ValueError):
                    self._send_json(
                        400,
                        {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}},
                    )
                    return

                if not isinstance(msg, dict):
                    self._send_json(
                        400,
                        {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Expected JSON object"}},
                    )
                    return

                method = msg.get("method")
                extra_headers: dict[str, str] = {}
                proto_ver = self.headers.get("MCP-Protocol-Version")
                if proto_ver:
                    extra_headers["MCP-Protocol-Version"] = proto_ver

                if method == "initialize":
                    sid = secrets.token_urlsafe(24)
                    with owner._sessions_lock:
                        owner._sessions.add(sid)
                    extra_headers["Mcp-Session-Id"] = sid
                else:
                    sid = self.headers.get("Mcp-Session-Id")
                    if sid is not None:
                        with owner._sessions_lock:
                            if sid not in owner._sessions:
                                self._send_json(404, {"error": "Unknown Mcp-Session-Id"})
                                return
                        extra_headers["Mcp-Session-Id"] = sid

                response = owner.router.handle_request(msg)
                if response is None:
                    self._send_empty(202, extra_headers)
                    return
                self._send_json(200, response, extra_headers)

        self._httpd = _QuietThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.port = int(self._httpd.server_address[1])
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()
        return f"http://127.0.0.1:{self.port}/mcp", self.token

    def stop(self) -> None:
        if self._httpd is not None:
            try:
                self._httpd.shutdown()
                self._httpd.server_close()
            except Exception:  # pylint: disable=broad-except
                pass
            self._httpd = None
        self.port = None
        with self._sessions_lock:
            self._sessions.clear()

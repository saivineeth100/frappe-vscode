"""Zero-dependency stdlib Streamable HTTP MCP server bound strictly to 127.0.0.1."""

from __future__ import annotations

from collections import OrderedDict
import json
import secrets
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from mcp_protocol import SUPPORTED_PROTOCOL_VERSIONS, McpProtocolRouter

MAX_BODY_BYTES = 2 * 1024 * 1024
DEFAULT_SESSION_TTL_S = 3600.0
MAX_ACTIVE_SESSIONS = 256
MAX_CONCURRENT_HTTP_REQUESTS = 16
HEADER_TIMEOUT_S = 10.0
BODY_DEADLINE_S = 30.0
BODY_READ_CHUNK_BYTES = 64 * 1024


def is_allowed_origin(origin: str) -> bool:
    """Validate HTTP Origin header against strict localhost and vscode-webview rules."""
    raw = origin.strip()
    if not raw:
        return True
    try:
        parsed = urllib.parse.urlparse(raw)
    except ValueError:
        return False
    if parsed.username is not None or parsed.password is not None:
        return False
    scheme = (parsed.scheme or "").lower()
    if scheme == "vscode-webview":
        return bool(parsed.netloc)
    if scheme in ("http", "https"):
        return (parsed.hostname or "").lower() in ("localhost", "127.0.0.1", "::1")
    return False


class _QuietThreadingHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class EmbeddedMcpHttpServer:
    """Embedded localhost MCP Streamable HTTP server managed by the LSP lifecycle."""

    def __init__(
        self,
        router: McpProtocolRouter,
        *,
        session_ttl_s: float = DEFAULT_SESSION_TTL_S,
        max_sessions: int = MAX_ACTIVE_SESSIONS,
        max_concurrency: int = MAX_CONCURRENT_HTTP_REQUESTS,
    ) -> None:
        self.router = router
        self.token = secrets.token_urlsafe(32)
        self._session_ttl_s = session_ttl_s
        self._max_sessions = max(1, max_sessions)
        self._sessions: OrderedDict[str, float] = OrderedDict()
        self._sessions_lock = threading.Lock()
        self._req_sem = threading.BoundedSemaphore(max(1, max_concurrency))
        self._httpd: _QuietThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self.port: int | None = None

    def _prune_sessions_locked(self, now: float) -> list[str]:
        evicted: list[str] = []
        expired = [
            sid
            for sid, last_seen in self._sessions.items()
            if (now - last_seen) > self._session_ttl_s
        ]
        for sid in expired:
            self._sessions.pop(sid, None)
            evicted.append(sid)
        while len(self._sessions) > self._max_sessions:
            old_sid, _ = self._sessions.popitem(last=False)
            evicted.append(old_sid)
        return evicted

    def _cancel_evicted(self, evicted: list[str]) -> None:
        for sid in evicted:
            self.router.cancel_scope(sid)

    def _register_session(self, sid: str) -> None:
        now = time.monotonic()
        with self._sessions_lock:
            evicted = self._prune_sessions_locked(now)
            self._sessions[sid] = now
            self._sessions.move_to_end(sid)
            evicted.extend(self._prune_sessions_locked(now))
        self._cancel_evicted(evicted)

    def _touch_session(self, sid: str) -> bool:
        now = time.monotonic()
        with self._sessions_lock:
            evicted = self._prune_sessions_locked(now)
            present = sid in self._sessions
            if present:
                self._sessions[sid] = now
                self._sessions.move_to_end(sid)
        self._cancel_evicted(evicted)
        return present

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
            timeout = HEADER_TIMEOUT_S

            def setup(self) -> None:
                # Enforce pre-header idle timeout before BaseHTTPRequestHandler parses request line/headers.
                self.request.settimeout(HEADER_TIMEOUT_S)
                super().setup()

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

            def _read_body_with_deadline(self, content_length: int) -> bytes:
                deadline = time.monotonic() + BODY_DEADLINE_S
                chunks: list[bytes] = []
                remaining = content_length
                while remaining > 0:
                    time_left = deadline - time.monotonic()
                    if time_left <= 0:
                        raise TimeoutError("Request body exceeded total deadline")
                    self.connection.settimeout(time_left)
                    chunk = self.rfile.read(min(remaining, BODY_READ_CHUNK_BYTES))
                    if not chunk:
                        break
                    chunks.append(chunk)
                    remaining -= len(chunk)
                return b"".join(chunks)

            def _check_security(self) -> bool:
                # 1. Host header validation (DNS rebinding defense)
                host = (self.headers.get("Host") or "").strip().lower()
                expected_hosts = {f"127.0.0.1:{owner.port}", f"localhost:{owner.port}"}
                if host not in expected_hosts:
                    self._send_json(403, {"error": "Forbidden Host"})
                    return False

                # 2. Origin header validation
                origin = self.headers.get("Origin") or ""
                if origin.strip() and not is_allowed_origin(origin):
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
                        owner._sessions.pop(sid, None)
                    owner.router.cancel_scope(sid)
                self._send_empty(204)

            def do_POST(self) -> None:  # pylint: disable=invalid-name
                if not owner._req_sem.acquire(blocking=False):
                    self._send_json(503, {"error": "Server busy; retry shortly"})
                    return
                try:
                    self.connection.settimeout(HEADER_TIMEOUT_S)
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

                    try:
                        raw = self._read_body_with_deadline(content_length)
                    except TimeoutError:
                        self._send_json(408, {"error": "Request body read timed out"})
                        return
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
                    if proto_ver is not None:
                        proto_ver = proto_ver.strip()
                        if proto_ver and proto_ver not in SUPPORTED_PROTOCOL_VERSIONS:
                            self._send_json(
                                400,
                                {
                                    "error": f"Unsupported MCP-Protocol-Version: {proto_ver}",
                                    "supported": list(SUPPORTED_PROTOCOL_VERSIONS),
                                },
                            )
                            return
                        if proto_ver:
                            extra_headers["MCP-Protocol-Version"] = proto_ver

                    sid: str | None = None
                    if method == "initialize":
                        sid = secrets.token_urlsafe(24)
                        owner._register_session(sid)
                        extra_headers["Mcp-Session-Id"] = sid
                    else:
                        sid = self.headers.get("Mcp-Session-Id")
                        if sid is not None:
                            if not owner._touch_session(sid):
                                self._send_json(404, {"error": "Unknown Mcp-Session-Id"})
                                return
                            extra_headers["Mcp-Session-Id"] = sid

                    response = owner.router.handle_request(
                        msg,
                        request_scope=sid,
                        require_session_for_validation=True,
                    )
                    if response is None:
                        self._send_empty(202, extra_headers)
                        return
                    self._send_json(200, response, extra_headers)
                finally:
                    owner._req_sem.release()

        self._httpd = _QuietThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.port = int(self._httpd.server_address[1])
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()
        return f"http://127.0.0.1:{self.port}/mcp", self.token

    def stop(self) -> None:
        with self._sessions_lock:
            active_sids = list(self._sessions.keys())
            self._sessions.clear()
        for sid in active_sids:
            self.router.cancel_scope(sid)
        if self._httpd is not None:
            try:
                self._httpd.shutdown()
                self._httpd.server_close()
            except Exception:  # pylint: disable=broad-except
                pass
            self._httpd = None
        self.port = None

"""Lightweight stdlib stdio MCP entrypoint for Cursor, Claude Code, and CLI agents."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import queue
import sys
import threading
from typing import Any


def _bootstrap_paths() -> None:
    py_dir = os.fspath(pathlib.Path(__file__).resolve().parent)
    libs_dir = os.fspath(pathlib.Path(__file__).resolve().parent.parent / "bundled" / "libs")
    if py_dir not in sys.path:
        sys.path.insert(0, py_dir)
    if os.path.isdir(libs_dir) and libs_dir not in sys.path:
        if os.getenv("LS_IMPORT_STRATEGY", "useBundled") == "useBundled":
            sys.path.insert(0, libs_dir)
        else:
            sys.path.append(libs_dir)


_bootstrap_paths()

from frappe_engine import FrappeEngine  # pylint: disable=wrong-import-position,import-error
from frappe_engine.diagnostics.policy import (  # pylint: disable=wrong-import-position,import-error
    HostDiagnosticConfig,
    PolicyStatus,
    parse_host_settings,
)
from frappe_engine.security import (  # pylint: disable=wrong-import-position,import-error
    FileTooLargeError,
    read_bounded_regular_bytes,
)
from mcp_protocol import McpProtocolRouter  # pylint: disable=wrong-import-position,import-error

MAX_STDIO_LINE_BYTES = 2 * 1024 * 1024
_READ_CHUNK_BYTES = 64 * 1024


def read_bounded_line(stream: Any, max_bytes: int = MAX_STDIO_LINE_BYTES) -> tuple[str | None, bool]:
    """Read one line from a text or binary stream without buffering unbounded bytes in RAM.

    Returns ``(line_or_None_on_EOF, exceeded_limit)``.
    """
    buf_stream = getattr(stream, "buffer", None)
    if buf_stream is not None:
        raw = buf_stream.readline(max_bytes + 1)
        if not raw:
            return None, False
        if len(raw) > max_bytes:
            if not raw.endswith(b"\n"):
                while True:
                    tail = buf_stream.readline(_READ_CHUNK_BYTES)
                    if not tail or tail.endswith(b"\n"):
                        break
            return "", True
        return raw.decode("utf-8", errors="replace"), False

    # Pure text-stream fallback: read in bounded char chunks so multi-byte UTF-8 cannot read 4x max_bytes at once.
    parts: list[str] = []
    acc_bytes = 0
    chunk_chars = min(_READ_CHUNK_BYTES, max(1, max_bytes // 4))
    while True:
        chunk = stream.readline(chunk_chars)
        if not chunk:
            if not parts:
                return None, False
            return "".join(parts), False
        if isinstance(chunk, (bytes, bytearray)):
            chunk_bytes = len(chunk)
            chunk_str = chunk.decode("utf-8", errors="replace")
        else:
            chunk_str = chunk
            chunk_bytes = len(chunk_str.encode("utf-8"))
        acc_bytes += chunk_bytes
        if acc_bytes > max_bytes:
            if not chunk_str.endswith("\n"):
                while True:
                    tail = stream.readline(_READ_CHUNK_BYTES)
                    if not tail or (tail.endswith(b"\n") if isinstance(tail, (bytes, bytearray)) else tail.endswith("\n")):
                        break
            return "", True
        parts.append(chunk_str)
        if chunk_str.endswith("\n"):
            return "".join(parts), False


def _load_diagnostics_settings(path_str: str | None) -> tuple[HostDiagnosticConfig, PolicyStatus]:
    if not path_str:
        return HostDiagnosticConfig(), PolicyStatus.VALID
    p = pathlib.Path(path_str)
    if not p.is_absolute() or not p.is_file():
        raise ValueError("--diagnostics-settings must be an existing absolute file path")
    try:
        raw = read_bounded_regular_bytes(p, max_bytes=MAX_STDIO_LINE_BYTES)
    except FileTooLargeError as exc:
        raise ValueError("--diagnostics-settings exceeds 2 MiB limit") from exc
    except OSError as exc:
        raise ValueError(f"Unable to read --diagnostics-settings: {exc}") from exc
    parsed = parse_host_settings(raw)
    return (parsed.policy if parsed.policy is not None else HostDiagnosticConfig()), parsed.status


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Frappe VS Code MCP stdio server")
    parser.add_argument("--bench", default=os.getenv("FRAPPE_BENCH_PATH") or None)
    parser.add_argument("--storage-dir", default=os.getenv("FRAPPE_VSCODE_STORAGE_DIR") or None)
    parser.add_argument("--workspace", action="append", default=[])
    parser.add_argument("--site", default=None)
    parser.add_argument("--diagnostics-settings", default=None)
    parser.add_argument(
        "--allow-bench-execution",
        action="store_true",
        default=os.getenv("FRAPPE_MCP_ALLOW_BENCH_EXECUTION", "").strip().lower() in ("1", "true", "yes"),
    )
    args = parser.parse_args(argv)

    try:
        host_cfg, pol_status = _load_diagnostics_settings(args.diagnostics_settings)
    except (OSError, ValueError) as exc:
        sys.stderr.write(f"Invalid --diagnostics-settings: {exc}\n")
        return 2

    roots = args.workspace or ([args.bench] if args.bench else [os.getcwd()])
    engine = FrappeEngine(storage_dir=args.storage_dir)
    engine.initialize(roots, configured_bench_path=args.bench)
    if args.site:
        engine.configure_editor(args.site, [], {})
    router = McpProtocolRouter(
        engine,
        refresh_before_call=True,
        allow_bench_execution=bool(args.allow_bench_execution),
        host_config=host_cfg,
        policy_status=pol_status,
        standalone_mode=True,
    )

    write_lock = threading.Lock()
    work_queue: queue.Queue[dict[str, Any] | None] = queue.Queue(maxsize=64)

    def _emit(payload: dict[str, Any]) -> None:
        with write_lock:
            sys.stdout.write(json.dumps(payload, separators=(",", ":"), ensure_ascii=False) + "\n")
            sys.stdout.flush()

    def _reader_loop() -> None:
        try:
            while True:
                raw_line, exceeded = read_bounded_line(sys.stdin, MAX_STDIO_LINE_BYTES)
                if raw_line is None:
                    break
                if exceeded:
                    _emit(
                        {
                            "jsonrpc": "2.0",
                            "id": None,
                            "error": {"code": -32600, "message": "Request line exceeds 2 MiB limit"},
                        }
                    )
                    continue
                line = raw_line.strip()
                if not line:
                    continue
                try:
                    msg = json.loads(line)
                except ValueError:
                    _emit(
                        {
                            "jsonrpc": "2.0",
                            "id": None,
                            "error": {"code": -32700, "message": "Parse error"},
                        }
                    )
                    continue
                if not isinstance(msg, dict):
                    continue
                # Fast-path cancellation lane so notifications/cancelled interrupts in-flight work.
                if msg.get("method") == "notifications/cancelled":
                    router.handle_request(msg, request_scope="stdio", require_session_for_validation=False)
                    continue
                work_queue.put(msg)
        finally:
            work_queue.put(None)

    reader_thread = threading.Thread(target=_reader_loop, daemon=True)
    reader_thread.start()

    try:
        while True:
            msg = work_queue.get()
            if msg is None:
                break
            resp = router.handle_request(msg, request_scope="stdio", require_session_for_validation=False)
            if resp is not None:
                _emit(resp)
    finally:
        router.cancel_scope("stdio")
        reader_thread.join(timeout=1.0)
        engine.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

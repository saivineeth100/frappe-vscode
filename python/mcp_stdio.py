"""Lightweight stdlib stdio MCP entrypoint for Cursor, Claude Code, and CLI agents."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys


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

    try:
        for raw_line in sys.stdin:
            if len(raw_line.encode("utf-8")) > MAX_STDIO_LINE_BYTES:
                err = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32600, "message": "Request line exceeds 2 MiB limit"},
                }
                sys.stdout.write(json.dumps(err) + "\n")
                sys.stdout.flush()
                continue
            line = raw_line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except ValueError:
                err = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": "Parse error"},
                }
                sys.stdout.write(json.dumps(err) + "\n")
                sys.stdout.flush()
                continue

            if not isinstance(msg, dict):
                continue
            resp = router.handle_request(msg, request_scope="stdio", require_session_for_validation=False)
            if resp is not None:
                sys.stdout.write(json.dumps(resp, separators=(",", ":"), ensure_ascii=False) + "\n")
                sys.stdout.flush()
    finally:
        router.cancel_scope("stdio")
        engine.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

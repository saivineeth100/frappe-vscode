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
from mcp_protocol import McpProtocolRouter  # pylint: disable=wrong-import-position,import-error


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Frappe VS Code MCP stdio server")
    parser.add_argument("--bench", default=os.getenv("FRAPPE_BENCH_PATH") or None)
    parser.add_argument("--storage-dir", default=os.getenv("FRAPPE_VSCODE_STORAGE_DIR") or None)
    parser.add_argument("--workspace", action="append", default=[])
    parser.add_argument(
        "--allow-bench-execution",
        action="store_true",
        default=os.getenv("FRAPPE_MCP_ALLOW_BENCH_EXECUTION", "").strip().lower() in ("1", "true", "yes"),
    )
    args = parser.parse_args(argv)

    roots = args.workspace or ([args.bench] if args.bench else [os.getcwd()])
    engine = FrappeEngine(storage_dir=args.storage_dir)
    engine.initialize(roots, configured_bench_path=args.bench)
    router = McpProtocolRouter(
        engine,
        refresh_before_call=True,
        allow_bench_execution=bool(args.allow_bench_execution),
    )

    try:
        for raw_line in sys.stdin:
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
            resp = router.handle_request(msg)
            if resp is not None:
                sys.stdout.write(json.dumps(resp, separators=(",", ":"), ensure_ascii=False) + "\n")
                sys.stdout.flush()
    finally:
        engine.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

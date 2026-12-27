"""Stage verified native tree-sitter wheels and generate bundled/native/manifest.json (WP-07).

Pinned native dependencies:
- tree-sitter==0.25.2 (cp311..cp314)
- tree-sitter-javascript==0.25.0 (cp310-abi3)

Never fabricates verification for untested OS/ABI cells: every cell without
an actual verified wheel + runtime probe is recorded explicitly as ``unverified``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys
import zipfile
from typing import Any

MANIFEST_SCHEMA_VERSION = 1
PINNED_BINDING = ("tree-sitter", "0.25.2")
PINNED_GRAMMAR = ("tree-sitter-javascript", "0.25.0")
SUPPORTED_TARGETS = (
    "linux-x64",
    "linux-arm64",
    "win32-x64",
    "win32-arm64",
    "darwin-x64",
    "darwin-arm64",
)
SUPPORTED_CP_TAGS = ("cp311", "cp312", "cp313", "cp314")


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_verified_wheel(
    wheel_path: pathlib.Path,
    dest_dir: pathlib.Path,
    *,
    expected_sha256: str | None = None,
) -> list[dict[str, Any]]:
    """Verify wheel SHA-256 and extract safely into *dest_dir* without path traversal."""
    actual_sha = sha256_file(wheel_path)
    if expected_sha256 and actual_sha.lower() != expected_sha256.lower():
        raise ValueError(
            f"SHA-256 mismatch for {wheel_path.name}: expected {expected_sha256}, got {actual_sha}"
        )

    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_resolved = dest_dir.resolve()
    files: list[dict[str, Any]] = []

    with zipfile.ZipFile(wheel_path, "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            member = pathlib.PurePosixPath(info.filename)
            if member.is_absolute() or ".." in member.parts:
                raise ValueError(f"Unsafe wheel entry path: {info.filename}")
            if any(part.endswith(".dist-info") for part in member.parts):
                continue
            target = (dest_resolved / pathlib.Path(*member.parts)).resolve()
            if not target.is_relative_to(dest_resolved):
                raise ValueError(f"Wheel entry escapes destination root: {info.filename}")
            target.parent.mkdir(parents=True, exist_ok=True)
            data = zf.read(info)
            target.write_bytes(data)
            files.append(
                {
                    "path": info.filename,
                    "sha256": hashlib.sha256(data).hexdigest(),
                    "bytes": len(data),
                }
            )
    files.sort(key=lambda item: item["path"])
    return files


def build_manifest(
    *,
    target: str,
    stage_root: pathlib.Path,
    wheelhouse: pathlib.Path | None = None,
) -> dict[str, Any]:
    """Build a target manifest, staging wheels from *wheelhouse* when provided."""
    if target not in SUPPORTED_TARGETS:
        raise ValueError(f"Unsupported VSIX target: {target}")

    python_cells: list[dict[str, Any]] = []
    for cp in SUPPORTED_CP_TAGS:
        cell_entry: dict[str, Any] = {
            "python_tag": cp,
            "abi_tag": cp,
            "package": PINNED_BINDING[0],
            "version": PINNED_BINDING[1],
            "wheel_filename": None,
            "wheel_sha256": None,
            "relative_root": f"bundled/native/{target}/{cp}",
            "status": "unverified",
            "files": [],
        }
        if wheelhouse is not None and wheelhouse.is_dir():
            matches = sorted(wheelhouse.glob(f"tree_sitter-{PINNED_BINDING[1]}-{cp}-{cp}-*.whl"))
            if matches:
                whl = matches[0]
                dest = stage_root / "bundled" / "native" / target / cp
                extracted = extract_verified_wheel(whl, dest)
                cell_entry["wheel_filename"] = whl.name
                cell_entry["wheel_sha256"] = sha256_file(whl)
                cell_entry["files"] = extracted
                cell_entry["status"] = "staged_unprobed"
        python_cells.append(cell_entry)

    grammar_entry: dict[str, Any] = {
        "python_tag": "cp310",
        "abi_tag": "abi3",
        "package": PINNED_GRAMMAR[0],
        "version": PINNED_GRAMMAR[1],
        "wheel_filename": None,
        "wheel_sha256": None,
        "relative_root": f"bundled/native/{target}/grammar",
        "status": "unverified",
        "files": [],
    }
    if wheelhouse is not None and wheelhouse.is_dir():
        g_matches = sorted(wheelhouse.glob(f"tree_sitter_javascript-{PINNED_GRAMMAR[1]}-cp310-abi3-*.whl"))
        if g_matches:
            whl = g_matches[0]
            dest = stage_root / "bundled" / "native" / target / "grammar"
            extracted = extract_verified_wheel(whl, dest)
            grammar_entry["wheel_filename"] = whl.name
            grammar_entry["wheel_sha256"] = sha256_file(whl)
            grammar_entry["files"] = extracted
            grammar_entry["status"] = "staged_unprobed"

    return {
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "target": target,
        "pins": {
            PINNED_BINDING[0]: PINNED_BINDING[1],
            PINNED_GRAMMAR[0]: PINNED_GRAMMAR[1],
        },
        "python_cells": python_cells,
        "grammar": grammar_entry,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Stage native tree-sitter wheels and manifest")
    parser.add_argument("--target", default="linux-x64", choices=SUPPORTED_TARGETS)
    parser.add_argument("--wheelhouse", default=None)
    parser.add_argument("--stage-root", default=".")
    args = parser.parse_args(argv)

    stage_root = pathlib.Path(args.stage_root).resolve()
    wheelhouse = pathlib.Path(args.wheelhouse).resolve() if args.wheelhouse else None
    manifest = build_manifest(target=args.target, stage_root=stage_root, wheelhouse=wheelhouse)

    out_path = stage_root / "bundled" / "native" / "manifest.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

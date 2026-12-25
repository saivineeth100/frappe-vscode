"""Verify bundled/native/manifest.json integrity and optional VSIX archive contents (WP-07)."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys
import zipfile
from typing import Any

FORBIDDEN_VSIX_PREFIXES = (
    "extension/plans/",
    "extension/implementation-plans/",
    "extension/docs/",
    "extension/developer-docs/",
    "extension/python/tests/",
    "extension/typescript/",
    "extension/.devcontainer/",
    "extension/.git/",
    "extension/node_modules/",
    "extension/build/",
)


def _sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_manifest(manifest_path: pathlib.Path, *, repo_root: pathlib.Path) -> list[str]:
    """Validate manifest schema, paths, duplicate entries, and SHA-256 digests."""
    errors: list[str] = []
    if not manifest_path.is_file():
        return [f"Missing manifest: {manifest_path}"]

    try:
        data: dict[str, Any] = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [f"Invalid manifest JSON: {exc}"]

    if data.get("schema_version") != 1:
        errors.append(f"Unsupported schema_version: {data.get('schema_version')!r}")

    pins = data.get("pins", {})
    if pins.get("tree-sitter") != "0.25.2" or pins.get("tree-sitter-javascript") != "0.25.0":
        errors.append(f"Unexpected native pins: {pins!r}")

    seen_paths: set[str] = set()
    entries = list(data.get("python_cells", []))
    if isinstance(data.get("grammar"), dict):
        entries.append(data["grammar"])

    for entry in entries:
        rel_root = str(entry.get("relative_root") or "")
        if rel_root.startswith("/") or ".." in pathlib.PurePosixPath(rel_root).parts:
            errors.append(f"Unsafe relative_root: {rel_root!r}")
            continue
        for fobj in entry.get("files", []):
            fpath = str(fobj.get("path") or "")
            if fpath.startswith("/") or ".." in pathlib.PurePosixPath(fpath).parts:
                errors.append(f"Unsafe file path: {fpath!r}")
                continue
            full_rel = f"{rel_root}/{fpath}"
            if full_rel in seen_paths:
                errors.append(f"Duplicate manifest entry: {full_rel}")
                continue
            seen_paths.add(full_rel)
            disk_file = repo_root / full_rel
            if disk_file.is_symlink():
                errors.append(f"Symlink forbidden in native bundle: {full_rel}")
            elif not disk_file.is_file():
                errors.append(f"Missing staged file: {full_rel}")
            else:
                expected_sha = str(fobj.get("sha256") or "").strip()
                if not expected_sha:
                    errors.append(f"Missing sha256 for {full_rel}")
                else:
                    actual_sha = _sha256(disk_file)
                    if actual_sha != expected_sha:
                        errors.append(f"SHA-256 mismatch for {full_rel}")

    return errors


def verify_vsix(vsix_path: pathlib.Path) -> list[str]:
    """Inspect a packaged .vsix ZIP archive for required and forbidden paths."""
    errors: list[str] = []
    if not vsix_path.is_file():
        return [f"Missing VSIX archive: {vsix_path}"]

    with zipfile.ZipFile(vsix_path, "r") as zf:
        names = set(zf.namelist())
        for required in (
            "extension/package.json",
            "extension/dist/extension.js",
            "extension/python/lsp_server.py",
            "extension/python/validate_ci.py",
            "extension/bundled/native/manifest.json",
        ):
            if required not in names:
                errors.append(f"VSIX missing required entry: {required}")
        for required_prefix in (
            "extension/snippets/",
            "extension/skills/",
            "extension/bundled/libs/",
        ):
            if not any(name.startswith(required_prefix) for name in names):
                errors.append(f"VSIX missing required directory entries: {required_prefix}")
        for name in sorted(names):
            if ".dist-info/" in name or name.endswith(".dist-info"):
                errors.append(f"VSIX contains forbidden .dist-info entry: {name}")
            for forbidden in FORBIDDEN_VSIX_PREFIXES:
                if name.startswith(forbidden):
                    errors.append(f"VSIX contains forbidden entry: {name}")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify native manifest and optional VSIX package")
    parser.add_argument("--manifest", default="bundled/native/manifest.json")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--vsix", default=None)
    args = parser.parse_args(argv)

    repo_root = pathlib.Path(args.repo_root).resolve()
    errors = verify_manifest(repo_root / args.manifest, repo_root=repo_root)
    if args.vsix:
        errors.extend(verify_vsix(pathlib.Path(args.vsix).resolve()))

    if errors:
        for err in errors:
            sys.stderr.write(f"ERROR: {err}\n")
        return 1
    print("OK: native manifest and package checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

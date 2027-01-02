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


def verify_manifest(
    manifest_path: pathlib.Path,
    *,
    repo_root: pathlib.Path,
    require_verified: bool = False,
) -> list[str]:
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
    if pins.get("tree-sitter") != "0.27.0" or pins.get("tree-sitter-javascript") != "0.25.0":
        errors.append(f"Unexpected native pins: {pins!r}")

    seen_paths: set[str] = set()
    entries = list(data.get("python_cells", []))
    if isinstance(data.get("grammar"), dict):
        entries.append(data["grammar"])
    if require_verified and not entries:
        errors.append("Manifest contains no python_cells or grammar entries.")

    for entry in entries:
        rel_root = str(entry.get("relative_root") or "")
        if rel_root.startswith("/") or ".." in pathlib.PurePosixPath(rel_root).parts:
            errors.append(f"Unsafe relative_root: {rel_root!r}")
            continue
        status = str(entry.get("status") or "").strip().lower()
        files = entry.get("files", [])
        if require_verified:
            if status == "unverified" or not status:
                errors.append(f"Unverified manifest cell in release mode: {rel_root}")
            if not isinstance(files, list) or len(files) == 0:
                errors.append(f"Empty files list in release mode for cell: {rel_root}")
        for fobj in files:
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


def verify_vsix(vsix_path: pathlib.Path, *, require_verified: bool = False) -> list[str]:
    """Inspect a packaged .vsix ZIP archive for required, native manifest, and forbidden paths."""
    errors: list[str] = []
    if not vsix_path.is_file():
        return [f"Missing VSIX archive: {vsix_path}"]

    with zipfile.ZipFile(vsix_path, "r") as zf:
        names = set(zf.namelist())
        for required in (
            "extension/package.json",
            "extension/dist/extension.js",
            "extension/dist/webview/frappe-webview.js",
            "extension/dist/webview/frappe-webview.css",
            "extension/dist/webview/view-bench-dashboard.js",
            "extension/dist/webview/view-doctype-inspector.js",
            "extension/dist/webview/view-doctype-graph.js",
            "extension/dist/webview/view-site-workbench.js",
            "extension/dist/notebook-renderer/renderer.js",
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

        if "extension/bundled/native/manifest.json" in names:
            try:
                manifest_data: dict[str, Any] = json.loads(
                    zf.read("extension/bundled/native/manifest.json").decode("utf-8")
                )
            except (OSError, ValueError, KeyError) as exc:
                errors.append(f"VSIX contains invalid native manifest JSON: {exc}")
                return errors

            entries = list(manifest_data.get("python_cells", []))
            if isinstance(manifest_data.get("grammar"), dict):
                entries.append(manifest_data["grammar"])
            for entry in entries:
                rel_root = str(entry.get("relative_root") or "").strip("/")
                status = str(entry.get("status") or "").strip().lower()
                files = entry.get("files", [])
                if require_verified:
                    if status == "unverified" or not status:
                        errors.append(f"VSIX manifest cell is unverified in release mode: {rel_root}")
                    if not isinstance(files, list) or len(files) == 0:
                        errors.append(f"VSIX manifest cell has empty files list in release mode: {rel_root}")
                for fobj in files:
                    fpath = str(fobj.get("path") or "").lstrip("/")
                    expected_sha = str(fobj.get("sha256") or "").strip()
                    zip_member = f"extension/{rel_root}/{fpath}"
                    if zip_member not in names:
                        errors.append(f"VSIX missing manifest-listed native file: {zip_member}")
                        continue
                    if not expected_sha:
                        errors.append(f"VSIX manifest missing sha256 for {zip_member}")
                        continue
                    actual_sha = hashlib.sha256(zf.read(zip_member)).hexdigest()
                    if actual_sha != expected_sha:
                        errors.append(f"VSIX SHA-256 mismatch for native file: {zip_member}")
    return errors


def verify_command_reachability(repo_root: pathlib.Path) -> list[str]:
    """Verify every package.json contributed command is registered and reachable from a menu, Quick Menu, or contextual surface."""
    import re

    pkg_path = repo_root / "package.json"
    ts_src = repo_root / "typescript" / "src"
    if not pkg_path.is_file() or not ts_src.is_dir():
        return []

    errors: list[str] = []
    pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
    contributes = pkg.get("contributes", {})
    contributed_cmds = [
        str(c.get("command") or "")
        for c in contributes.get("commands", [])
        if isinstance(c, dict) and c.get("command")
    ]

    # Collect all TS source text to verify command registration & Quick Menu / programmatic reachability.
    ts_corpus = "\n".join(
        p.read_text(encoding="utf-8", errors="ignore")
        for p in sorted(ts_src.rglob("*.ts"))
    )
    registered_suffixes = set(
        re.findall(
            r"(?:registerCommand|commands\.registerCommand)\s*\(\s*[`'\"](?:\$\{serverId\}|frappe-vscode)\.([A-Za-z0-9_]+)[`'\"]",
            ts_corpus,
        )
    )

    menus = contributes.get("menus", {})
    hidden_from_palette = {
        str(entry.get("command") or "")
        for entry in menus.get("commandPalette", [])
        if isinstance(entry, dict) and entry.get("when") == "false"
    }
    in_other_menus: set[str] = set()
    for menu_name, entries in menus.items():
        if menu_name == "commandPalette" or not isinstance(entries, list):
            continue
        for entry in entries:
            if isinstance(entry, dict) and entry.get("command"):
                in_other_menus.add(str(entry["command"]))

    bench_ui_path = ts_src / "commands" / "bench_ui.ts"
    bench_ui_text = bench_ui_path.read_text(encoding="utf-8", errors="ignore") if bench_ui_path.is_file() else ""
    in_quick_menu = set(
        re.findall(r"command:\s*`\$\{serverId\}\.([A-Za-z0-9_]+)`", bench_ui_text)
    )
    # Commands invoked programmatically via CodeLens / CodeActions / internal tree click
    contextual_allow = {
        "applyDiagnosticAction",
        "benchExecuteCallable",
        "runBenchCommand",
        "openReportDetail",
        "revokeNotebookSession",
    }

    for cmd_id in contributed_cmds:
        if not cmd_id.startswith("frappe-vscode."):
            continue
        suffix = cmd_id.split(".", 1)[1]
        if suffix not in registered_suffixes:
            errors.append(f"Contributed command not registered in typescript/src: {cmd_id}")
        if (
            cmd_id in hidden_from_palette
            and cmd_id not in in_other_menus
            and suffix not in in_quick_menu
            and suffix not in contextual_allow
        ):
            errors.append(
                f"Contributed command hidden from Command Palette has no menu or Quick Menu entry: {cmd_id}"
            )
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify native manifest and optional VSIX package")
    parser.add_argument("--manifest", default="bundled/native/manifest.json")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--vsix", default=None)
    parser.add_argument(
        "--require-verified",
        action="store_true",
        help="Reject unverified manifest cells or empty native file lists (release mode)",
    )
    args = parser.parse_args(argv)

    repo_root = pathlib.Path(args.repo_root).resolve()
    errors = verify_manifest(
        repo_root / args.manifest,
        repo_root=repo_root,
        require_verified=args.require_verified,
    )
    errors.extend(verify_command_reachability(repo_root))
    if args.vsix:
        errors.extend(verify_vsix(pathlib.Path(args.vsix).resolve(), require_verified=args.require_verified))

    if errors:
        for err in errors:
            sys.stderr.write(f"ERROR: {err}\n")
        return 1
    print("OK: native manifest, command reachability, and package checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""TDD unit tests for native wheel staging and manifest/VSIX verification (Task 06b.2)."""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest
import zipfile

ROOT_DIR = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from build.package_native import extract_verified_wheel
from build.verify_package import verify_manifest, verify_vsix


class TestNativePackagingGuards(unittest.TestCase):
    """Verify wheel extraction path-escape guard and manifest SHA-256 enforcement."""

    def test_extract_verified_wheel_rejects_sibling_prefix_escape(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            dest = tmp_path / "dest"
            dest.mkdir()
            sibling = tmp_path / "dest_evil"
            sibling.mkdir()
            # Create a symlink inside dest pointing to sibling_evil so resolving target
            # produces .../dest_evil/pwn.py which starts with str(dest) (".../dest")
            # unless is_relative_to() is used.
            link_path = dest / "link"
            link_path.symlink_to(sibling)

            whl_path = tmp_path / "evil.whl"
            with zipfile.ZipFile(whl_path, "w") as zf:
                zf.writestr("link/pwn.py", "print('pwned')\n")

            with self.assertRaises(ValueError):
                extract_verified_wheel(whl_path, dest)

    def test_extract_verified_wheel_skips_dist_info_entries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            dest = tmp_path / "dest"
            whl_path = tmp_path / "tree_sitter-0.25.2-cp312-cp312-manylinux.whl"
            with zipfile.ZipFile(whl_path, "w") as zf:
                zf.writestr("tree_sitter/__init__.py", "VERSION = '0.25.2'\n")
                zf.writestr("tree_sitter-0.25.2.dist-info/METADATA", "Name: tree-sitter\n")
                zf.writestr("tree_sitter-0.25.2.dist-info/RECORD", "")

            extracted = extract_verified_wheel(whl_path, dest)
            paths = [entry["path"] for entry in extracted]
            self.assertEqual(paths, ["tree_sitter/__init__.py"])
            self.assertFalse((dest / "tree_sitter-0.25.2.dist-info").exists())


    def test_verify_manifest_rejects_missing_or_empty_sha256(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = pathlib.Path(tmp)
            staged_file = repo_root / "bundled" / "native" / "linux-x64" / "cp312" / "mod.py"
            staged_file.parent.mkdir(parents=True, exist_ok=True)
            staged_file.write_text("# ok\n", encoding="utf-8")

            manifest = {
                "schema_version": 1,
                "target": "linux-x64",
                "pins": {
                    "tree-sitter": "0.25.2",
                    "tree-sitter-javascript": "0.25.0",
                },
                "python_cells": [
                    {
                        "python_tag": "cp312",
                        "abi_tag": "cp312",
                        "package": "tree-sitter",
                        "version": "0.25.2",
                        "relative_root": "bundled/native/linux-x64/cp312",
                        "status": "staged_unprobed",
                        "files": [
                            {"path": "mod.py", "sha256": "", "bytes": 5},
                        ],
                    }
                ],
                "grammar": {
                    "python_tag": "cp310",
                    "abi_tag": "abi3",
                    "package": "tree-sitter-javascript",
                    "version": "0.25.0",
                    "relative_root": "bundled/native/linux-x64/grammar",
                    "status": "unverified",
                    "files": [],
                },
            }
            manifest_path = repo_root / "bundled" / "native" / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            errors = verify_manifest(manifest_path, repo_root=repo_root)
            self.assertTrue(
                any("sha256" in err.lower() or "missing" in err.lower() for err in errors),
                f"Expected missing/empty sha256 error, got: {errors}",
            )

    def test_verify_vsix_enforces_required_assets_and_forbidden_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vsix = pathlib.Path(tmp) / "bad.vsix"
            with zipfile.ZipFile(vsix, "w") as zf:
                zf.writestr("extension/package.json", "{}")
                zf.writestr("extension/dist/extension.js", "// js")
                zf.writestr("extension/python/lsp_server.py", "# py")
                zf.writestr("extension/python/validate_ci.py", "# ci")
                zf.writestr("extension/developer-docs/architecture.md", "# forbidden")
                zf.writestr("extension/build/package_native.py", "# forbidden")
                zf.writestr("extension/bundled/libs/parso-0.8.7.dist-info/METADATA", "forbidden")

            errors = verify_vsix(vsix)
            joined = "\n".join(errors)
            self.assertIn("developer-docs/", joined)
            self.assertIn("build/", joined)
            self.assertIn(".dist-info", joined)
            self.assertIn("snippets/", joined)
            self.assertIn("skills/", joined)
            self.assertIn("bundled/native/manifest.json", joined)
            self.assertIn("dist/webview/frappe-webview.js", joined)
            self.assertIn("dist/webview/frappe-webview.css", joined)
            self.assertIn("dist/webview/view-doctype-inspector.js", joined)

    def test_verify_vsix_accepts_clean_allowlisted_archive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vsix = pathlib.Path(tmp) / "good.vsix"
            with zipfile.ZipFile(vsix, "w") as zf:
                zf.writestr("extension/package.json", "{}")
                zf.writestr("extension/dist/extension.js", "// js")
                zf.writestr("extension/dist/webview/frappe-webview.js", "// react runtime")
                zf.writestr("extension/dist/webview/frappe-webview.css", "/* css */")
                zf.writestr("extension/dist/webview/view-bench-dashboard.js", "// chunk")
                zf.writestr("extension/dist/webview/view-doctype-inspector.js", "// chunk")
                zf.writestr("extension/dist/webview/view-doctype-graph.js", "// chunk")
                zf.writestr("extension/dist/webview/view-site-workbench.js", "// chunk")
                zf.writestr("extension/python/lsp_server.py", "# py")
                zf.writestr("extension/python/validate_ci.py", "# ci")
                zf.writestr("extension/snippets/python.json", "{}")
                zf.writestr("extension/skills/frappe-controllers/SKILL.md", "# skill")
                zf.writestr("extension/bundled/libs/parso/__init__.py", "# parso")
                zf.writestr("extension/bundled/native/manifest.json", "{}")

            self.assertEqual(verify_vsix(vsix), [])


if __name__ == "__main__":
    unittest.main()

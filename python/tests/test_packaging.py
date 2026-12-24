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
from build.verify_package import verify_manifest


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


if __name__ == "__main__":
    unittest.main()

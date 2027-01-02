"""TDD unit tests for native wheel staging and manifest/VSIX verification (Task 06b.2)."""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest
import zipfile

ROOT_DIR = pathlib.Path(__file__).resolve().parents[3]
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
            whl_path = tmp_path / "tree_sitter-0.27.0-cp312-cp312-manylinux.whl"
            with zipfile.ZipFile(whl_path, "w") as zf:
                zf.writestr("tree_sitter/__init__.py", "VERSION = '0.27.0'\n")
                zf.writestr("tree_sitter-0.27.0.dist-info/METADATA", "Name: tree-sitter\n")
                zf.writestr("tree_sitter-0.27.0.dist-info/RECORD", "")

            extracted = extract_verified_wheel(whl_path, dest)
            paths = [entry["path"] for entry in extracted]
            self.assertEqual(paths, ["tree_sitter/__init__.py"])
            self.assertFalse((dest / "tree_sitter-0.27.0.dist-info").exists())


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
                    "tree-sitter": "0.27.0",
                    "tree-sitter-javascript": "0.25.0",
                },
                "python_cells": [
                    {
                        "python_tag": "cp312",
                        "abi_tag": "cp312",
                        "package": "tree-sitter",
                        "version": "0.27.0",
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
                zf.writestr("extension/dist/notebook-renderer/renderer.js", "// renderer")
                zf.writestr("extension/python/lsp_server.py", "# py")
                zf.writestr("extension/python/validate_ci.py", "# ci")
                zf.writestr("extension/snippets/python.json", "{}")
                zf.writestr("extension/skills/frappe-controllers/SKILL.md", "# skill")
                zf.writestr("extension/bundled/libs/parso/__init__.py", "# parso")
                zf.writestr("extension/bundled/native/manifest.json", "{}")

            self.assertEqual(verify_vsix(vsix), [])

    def test_verify_vsix_rejects_each_missing_react_webview_asset(self) -> None:
        required_webview_assets = (
            "extension/dist/webview/frappe-webview.js",
            "extension/dist/webview/frappe-webview.css",
            "extension/dist/webview/view-bench-dashboard.js",
            "extension/dist/webview/view-doctype-inspector.js",
            "extension/dist/webview/view-doctype-graph.js",
            "extension/dist/webview/view-site-workbench.js",
            "extension/dist/notebook-renderer/renderer.js",
        )
        with tempfile.TemporaryDirectory() as tmp:
            for omitted in required_webview_assets:
                with self.subTest(omitted=omitted):
                    vsix = pathlib.Path(tmp) / f"missing-{pathlib.Path(omitted).name}.vsix"
                    with zipfile.ZipFile(vsix, "w") as zf:
                        zf.writestr("extension/package.json", "{}")
                        zf.writestr("extension/dist/extension.js", "// js")
                        for asset in required_webview_assets:
                            if asset != omitted:
                                zf.writestr(asset, "// asset")
                        zf.writestr("extension/python/lsp_server.py", "# py")
                        zf.writestr("extension/python/validate_ci.py", "# ci")
                        zf.writestr("extension/snippets/python.json", "{}")
                        zf.writestr("extension/skills/frappe-controllers/SKILL.md", "# skill")
                        zf.writestr("extension/bundled/libs/parso/__init__.py", "# parso")
                        zf.writestr("extension/bundled/native/manifest.json", "{}")
                    errors = verify_vsix(vsix)
                    self.assertTrue(
                        any(omitted in err for err in errors),
                        f"Expected error for missing {omitted}, got: {errors}",
                    )

        nox_text = (ROOT_DIR / "noxfile.py").read_text(encoding="utf-8")
        self.assertIn(r"dist/webview/frappe-webview\.js", nox_text)
        self.assertIn(r"dist/webview/frappe-webview\.css", nox_text)
        for chunk in (
            "view-bench-dashboard",
            "view-doctype-inspector",
            "view-doctype-graph",
            "view-site-workbench",
        ):
            self.assertIn(chunk, nox_text, f"noxfile.py _REQUIRED_VSIX_PATTERNS must check {chunk}")


class TestPackagingVerificationAndWorkflows(unittest.TestCase):
    def test_verify_package_require_verified_and_vsix_native_sha256(self) -> None:
        import hashlib
        import importlib.util
        import zipfile

        repo_root = ROOT_DIR
        spec = importlib.util.spec_from_file_location("verify_package", repo_root / "build" / "verify_package.py")
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        with tempfile.TemporaryDirectory() as tmpdir:
            root = pathlib.Path(tmpdir)
            manifest_path = root / "bundled" / "native" / "manifest.json"
            manifest_path.parent.mkdir(parents=True)
            unverified_manifest = {
                "schema_version": 1,
                "target": "linux-x64",
                "pins": {"tree-sitter": "0.27.0", "tree-sitter-javascript": "0.25.0"},
                "python_cells": [
                    {
                        "python_tag": "cp312",
                        "abi_tag": "cp312",
                        "relative_root": "bundled/native/linux-x64/cp312",
                        "status": "unverified",
                        "files": [],
                    }
                ],
                "grammar": {
                    "python_tag": "cp310",
                    "abi_tag": "abi3",
                    "relative_root": "bundled/native/linux-x64/grammar",
                    "status": "unverified",
                    "files": [],
                },
            }
            manifest_path.write_text(json.dumps(unverified_manifest), encoding="utf-8")

            # Default dev mode permits unverified placeholder; --require-verified must reject it
            self.assertEqual(mod.verify_manifest(manifest_path, repo_root=root), [])
            strict_errors = mod.verify_manifest(manifest_path, repo_root=root, require_verified=True)
            self.assertTrue(any("unverified" in e.lower() or "empty" in e.lower() for e in strict_errors), strict_errors)

            # VSIX check must confirm manifest-listed .so files exist in VSIX with matching SHA-256
            good_bytes = b"\x7fELFfake-so"
            good_sha = hashlib.sha256(good_bytes).hexdigest()
            verified_manifest = {
                "schema_version": 1,
                "target": "linux-x64",
                "pins": {"tree-sitter": "0.27.0", "tree-sitter-javascript": "0.25.0"},
                "python_cells": [
                    {
                        "python_tag": "cp312",
                        "abi_tag": "cp312",
                        "relative_root": "bundled/native/linux-x64/cp312",
                        "status": "verified",
                        "files": [{"path": "tree_sitter/_binding.so", "sha256": good_sha}],
                    }
                ],
                "grammar": {
                    "python_tag": "cp310",
                    "abi_tag": "abi3",
                    "relative_root": "bundled/native/linux-x64/grammar",
                    "status": "verified",
                    "files": [{"path": "tree_sitter_javascript/_binding.so", "sha256": good_sha}],
                },
            }

            def _build_vsix(vsix_file: pathlib.Path, *, include_native: bool, tamper: bool = False) -> None:
                with zipfile.ZipFile(vsix_file, "w") as zf:
                    zf.writestr("extension/package.json", "{}")
                    zf.writestr("extension/dist/extension.js", "")
                    zf.writestr("extension/dist/webview/frappe-webview.js", "")
                    zf.writestr("extension/dist/webview/frappe-webview.css", "")
                    zf.writestr("extension/dist/webview/view-bench-dashboard.js", "")
                    zf.writestr("extension/dist/webview/view-doctype-inspector.js", "")
                    zf.writestr("extension/dist/webview/view-doctype-graph.js", "")
                    zf.writestr("extension/dist/webview/view-site-workbench.js", "")
                    zf.writestr("extension/dist/notebook-renderer/renderer.js", "")
                    zf.writestr("extension/python/lsp_server.py", "")
                    zf.writestr("extension/python/validate_ci.py", "")
                    zf.writestr("extension/snippets/frappe.json", "{}")
                    zf.writestr("extension/skills/demo.md", "#")
                    zf.writestr("extension/bundled/libs/parso/__init__.py", "")
                    zf.writestr("extension/bundled/native/manifest.json", json.dumps(verified_manifest))
                    if include_native:
                        payload = b"TAMPERED" if tamper else good_bytes
                        zf.writestr("extension/bundled/native/linux-x64/cp312/tree_sitter/_binding.so", payload)
                        zf.writestr("extension/bundled/native/linux-x64/grammar/tree_sitter_javascript/_binding.so", good_bytes)

            vsix_missing = root / "missing.vsix"
            _build_vsix(vsix_missing, include_native=False)
            missing_errs = mod.verify_vsix(vsix_missing)
            self.assertTrue(any("_binding.so" in e for e in missing_errs), missing_errs)

            vsix_tampered = root / "tampered.vsix"
            _build_vsix(vsix_tampered, include_native=True, tamper=True)
            tamper_errs = mod.verify_vsix(vsix_tampered)
            self.assertTrue(any("sha-256" in e.lower() or "mismatch" in e.lower() for e in tamper_errs), tamper_errs)

            vsix_ok = root / "ok.vsix"
            _build_vsix(vsix_ok, include_native=True, tamper=False)
            self.assertEqual(mod.verify_vsix(vsix_ok), [])

    def test_lsp_common_lazy_server_import_and_ci_bundled_libs_path(self) -> None:
        import subprocess

        repo_root = ROOT_DIR
        # Importing lsp_common.native_bundle must not require lsprotocol/pygls to be installed.
        probe = (
            "import sys; "
            f"sys.path.insert(0, {str((ROOT_DIR / 'python'))!r}); "
            "sys.modules['lsprotocol'] = None; "
            "sys.modules['lsprotocol.types'] = None; "
            "sys.modules['pygls'] = None; "
            "from lsp_common.native_bundle import load_js_parser, reset_native_cache; "
            "print('OK', callable(load_js_parser), callable(reset_native_cache))"
        )
        proc = subprocess.run(
            [sys.executable, "-c", probe],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}\nstdout: {proc.stdout}")
        self.assertIn("OK True True", proc.stdout)

        # ToolServer and ToolServerConfig must remain importable from lsp_common
        from lsp_common import ToolServer, ToolServerConfig

        self.assertIsNotNone(ToolServer)
        self.assertIsNotNone(ToolServerConfig)

        # noxfile.py must own the unified setup, lint, pytest, dev/packaged E2E, and packaging workflow
        nox_text = (repo_root / "noxfile.py").read_text(encoding="utf-8")
        for session_name in (
            "def setup(",
            "def lint(",
            "def tests(",
            "def e2e(",
            "def e2e_docker(",
            "def build_package(",
            "def update_packages(",
        ):
            self.assertIn(session_name, nox_text, f"noxfile.py missing session {session_name}")
        self.assertIn("build.package_native", nox_text)
        self.assertIn("build/verify_package.py", nox_text)
        self.assertIn("build/verify_docs.py", nox_text)
        self.assertIn("bundled/libs", nox_text)
        self.assertIn("python/tests/requirements.txt", nox_text)
        self.assertIn('"pytest"', nox_text)
        self.assertIn("--packaged", nox_text)
        self.assertNotIn(
            "_update_pip_packages",
            nox_text.split("def setup(", 1)[1].split("def update_packages(", 1)[0],
            "setup/build_package must not mutate lockfiles via _update_pip_packages",
        )

        # CI and release workflows must delegate all verification steps (including packaged E2E) to noxfile.py
        for wf_rel in (".github/workflows/ci.yml", ".github/workflows/release.yml"):
            text = (repo_root / wf_rel).read_text(encoding="utf-8")
            self.assertIn("requirements-dev.txt", text, f"{wf_rel} must install nox via requirements-dev.txt")
            for sess in ("setup", "lint", "tests", "e2e_docker -- --packaged"):
                self.assertIn(f"python -m nox -s {sess}", text, f"{wf_rel} must run nox session {sess}")
        ci_text = (repo_root / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        self.assertIn("python -m nox -s build_package", ci_text)

    def test_pytest_conftest_adds_python_and_bundled_libs_paths(self) -> None:
        import subprocess
        import tempfile

        conftest_path = ROOT_DIR / "python" / "tests" / "conftest.py"
        self.assertTrue(conftest_path.is_file(), f"Missing {conftest_path} for standalone pytest runs")

        python_dir = (ROOT_DIR / "python").resolve()
        bundled_libs = (ROOT_DIR / "bundled" / "libs").resolve()
        with tempfile.TemporaryDirectory(prefix="frappe-shadow-site-") as fake_site:
            shadow_pkg = pathlib.Path(fake_site) / "lsprotocol"
            shadow_pkg.mkdir(parents=True, exist_ok=True)
            (shadow_pkg / "__init__.py").write_text("", encoding="utf-8")
            (shadow_pkg / "types.py").write_text("SHADOW = True\n", encoding="utf-8")
            probe = (
                "import importlib.util, pathlib, sys; "
                f"conftest = pathlib.Path({str(conftest_path)!r}); "
                f"python_dir = pathlib.Path({str(python_dir)!r}).resolve(); "
                f"bundled = pathlib.Path({str(bundled_libs)!r}).resolve(); "
                f"fake_site = str(pathlib.Path({str(fake_site)!r}).resolve()); "
                "sys.path[:] = [p for p in sys.path if pathlib.Path(p or '.').resolve() not in {python_dir, bundled}]; "
                "sys.path.insert(0, fake_site); "
                "spec = importlib.util.spec_from_file_location('pytest_conftest_probe', conftest); "
                "mod = importlib.util.module_from_spec(spec); "
                "spec.loader.exec_module(mod); "
                "resolved = [pathlib.Path(p).resolve() for p in sys.path if p]; "
                "assert python_dir in resolved, resolved; "
                "assert (not bundled.is_dir()) or (bundled in resolved), resolved; "
                "import lsprotocol.types; "
                "assert (not bundled.is_dir()) or pathlib.Path(lsprotocol.types.__file__).resolve().is_relative_to(bundled), lsprotocol.types.__file__; "
                "print('OK', lsprotocol.types.__file__)"
            )
            proc = subprocess.run(
                [sys.executable, "-I", "-c", probe],
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}\nstdout: {proc.stdout}")
        self.assertIn("OK ", proc.stdout)


if __name__ == "__main__":
    unittest.main()

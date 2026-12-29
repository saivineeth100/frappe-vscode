# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License.
"""Shared local and CI task runner for Frappe VS Code."""

from __future__ import annotations

import json
import os
import pathlib
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request as url_lib
from typing import List

import nox  # pylint: disable=import-error

nox.options.sessions = ["setup", "lint", "tests"]

TREE_SITTER_PIN = "tree-sitter==0.25.2"
TREE_SITTER_JS_PIN = "tree-sitter-javascript==0.25.0"

_REQUIRED_VSIX_PATTERNS = (
    r"^dist/extension\.js$",
    r"^skills/",
    r"^python/mcp_server\.py$",
    r"^bundled/libs/parso/",
    r"^bundled/native/manifest\.json$",
)


def _resolve_native_target() -> str:
    override = os.environ.get("FRAPPE_NATIVE_TARGET", "").strip()
    if override:
        return override
    plat_map = {
        "linux": "linux",
        "linux2": "linux",
        "darwin": "darwin",
        "win32": "win32",
    }
    arch_map = {
        "x86_64": "x64",
        "amd64": "x64",
        "x64": "x64",
        "aarch64": "arm64",
        "arm64": "arm64",
    }
    plat = plat_map.get(sys.platform.lower())
    arch = arch_map.get(platform.machine().lower())
    if not plat or not arch:
        raise RuntimeError(f"Unsupported host platform for native staging: {sys.platform}/{platform.machine()}")
    return f"{plat}-{arch}"


def _bundled_env() -> dict[str, str]:
    return {"PYTHONPATH": f"python{os.pathsep}bundled/libs"}


def _install_bundle(session: nox.Session) -> None:
    session.run(
        sys.executable,
        "-m",
        "pip",
        "install",
        "--disable-pip-version-check",
        "-t",
        "./bundled/libs",
        "--no-cache-dir",
        "--implementation",
        "py",
        "--no-deps",
        "--upgrade",
        "-r",
        "./python/requirements.txt",
        external=True,
    )


def _stage_native_bundle(session: nox.Session) -> None:
    target = _resolve_native_target()
    with tempfile.TemporaryDirectory(prefix="frappe-wheelhouse-") as wheelhouse:
        session.run(
            sys.executable,
            "-m",
            "pip",
            "download",
            "--disable-pip-version-check",
            "--only-binary=:all:",
            "--no-deps",
            "--dest",
            wheelhouse,
            TREE_SITTER_PIN,
            TREE_SITTER_JS_PIN,
            external=True,
        )
        session.run(
            sys.executable,
            "-m",
            "build.package_native",
            "--target",
            target,
            "--stage-root",
            ".",
            "--wheelhouse",
            wheelhouse,
            external=True,
        )


def _smoke_test_native_bundle(session: nox.Session) -> None:
    probe = (
        "import pathlib, sys; "
        "sys.path.insert(0, 'python'); "
        "sys.path.insert(0, 'bundled/libs'); "
        "from lsp_common.native_bundle import load_js_parser, reset_native_cache; "
        "reset_native_cache(); "
        "bundle = load_js_parser(); "
        "assert bundle.available, bundle.reason; "
        "import tree_sitter, tree_sitter_javascript; "
        "native_root = (pathlib.Path.cwd() / 'bundled' / 'native').resolve(); "
        "assert pathlib.Path(tree_sitter.__file__).resolve().is_relative_to(native_root), tree_sitter.__file__; "
        "assert pathlib.Path(tree_sitter_javascript.__file__).resolve().is_relative_to(native_root), tree_sitter_javascript.__file__; "
        "tree = bundle.parse_bytes(b'frappe.ui.form.on(\"Sales Invoice\", {});'); "
        "assert tree is not None and tree.root_node.type == 'program'; "
        "print('OK bundled/native:', tree_sitter.__file__, tree_sitter_javascript.__file__)"
    )
    session.run(sys.executable, "-c", probe, external=True)


def _check_files(names: List[str]) -> None:
    root_dir = pathlib.Path(__file__).parent
    for name in names:
        file_path = root_dir / name
        lines: List[str] = file_path.read_text(encoding="utf-8").splitlines()
        if any(line for line in lines if line.startswith("# TODO:")):
            raise RuntimeError(f"Please update {os.fspath(file_path)}.")


def _update_pip_packages(session: nox.Session) -> None:
    session.run(
        "pip-compile",
        "--generate-hashes",
        "--resolver=backtracking",
        "--upgrade",
        "./python/requirements.in",
    )
    session.run(
        "pip-compile",
        "--generate-hashes",
        "--resolver=backtracking",
        "--upgrade",
        "./python/tests/requirements.in",
    )


def _get_package_data(package: str) -> dict:
    json_uri = f"https://registry.npmjs.org/{package}"
    with url_lib.urlopen(json_uri) as response:
        return json.loads(response.read())


def _update_npm_packages(session: nox.Session) -> None:
    pinned = {
        "vscode-languageclient",
        "@types/vscode",
        "@types/node",
        # TypeScript 7 (Go native compiler) drops the JS compiler API required by
        # ts-loader and typescript-eslint (<6.1.0). Keep TS capped at 6.0.x until both
        # tools support TS 7.
        "typescript",
        "typescript-eslint",
    }
    package_json_path = pathlib.Path(__file__).parent / "package.json"
    package_json = json.loads(package_json_path.read_text(encoding="utf-8"))

    for package in package_json["dependencies"]:
        if package not in pinned:
            data = _get_package_data(package)
            latest = "^" + data["dist-tags"]["latest"]
            package_json["dependencies"][package] = latest

    for package in package_json["devDependencies"]:
        if package not in pinned:
            data = _get_package_data(package)
            latest = "^" + data["dist-tags"]["latest"]
            package_json["devDependencies"][package] = latest

    if package_json["engines"]["vscode"] != package_json["devDependencies"]["@types/vscode"]:
        print("Please check VS Code engine version and @types/vscode version in package.json.")

    new_package_json = json.dumps(package_json, indent=4)
    if not new_package_json.endswith("\n"):
        new_package_json += "\n"
    package_json_path.write_text(new_package_json, encoding="utf-8")
    session.run("npm", "install", external=True)


@nox.session(venv_backend="none")
def setup(session: nox.Session) -> None:
    """Install Node dependencies (locally), populate bundled/libs, and stage + smoke-test native tree-sitter wheels."""
    if not os.environ.get("CI") or not (pathlib.Path.cwd() / "node_modules").is_dir():
        session.run("npm", "ci", external=True)
    _install_bundle(session)
    _stage_native_bundle(session)
    _smoke_test_native_bundle(session)


@nox.session(venv_backend="none")
def lint(session: nox.Session) -> None:
    """Run TypeScript lint/typecheck/format, Python bytecode compile, and package/docs parity checks."""
    session.run("npm", "run", "lint", external=True)
    session.run("npm", "run", "typecheck", external=True)
    session.run("npm", "run", "format-check", external=True)
    session.run(sys.executable, "-m", "compileall", "-q", "python", external=True)
    session.run(sys.executable, "build/verify_package.py", external=True)
    session.run(sys.executable, "build/verify_docs.py", external=True)


@nox.session(venv_backend="none")
def tests(session: nox.Session) -> None:
    """Run TypeScript helper tests, bundled Python import checks, and Python unit tests."""
    session.run("npm", "test", external=True)
    import_probe = (
        "import sys, importlib.metadata; "
        "sys.path.insert(0, 'python'); "
        "sys.path.insert(0, 'bundled/libs'); "
        "import pygls, lsprotocol, cattrs, attrs, packaging, parso, lsp_common, frappe_engine; "
        "from lsp_common import ToolServer, ToolServerConfig; "
        "from pygls.lsp.server import LanguageServer; "
        "print('OK pygls', importlib.metadata.version('pygls'), 'parso', parso.__version__)"
    )
    session.run(sys.executable, "-c", import_probe, external=True)
    session.run(
        sys.executable,
        "-m",
        "unittest",
        "discover",
        "-s",
        "python/tests",
        "-p",
        "test_*.py",
        "-v",
        env=_bundled_env(),
        external=True,
    )


@nox.session(venv_backend="none")
def e2e(session: nox.Session) -> None:
    """Build production bundle and run VS Code Extension Host E2E tests against the real Frappe Bench."""
    bench_root = os.environ.get("FRAPPE_E2E_BENCH", "/home/frappe/bench-data/frappe-bench")
    if pathlib.Path(bench_root, "Procfile").is_file() and not os.environ.get("FRAPPE_E2E_SKIP_SEED"):
        session.run("bash", ".devcontainer/setup-e2e-app.sh", external=True)
    session.run("npm", "run", "package", external=True)
    if sys.platform.startswith("linux") and not os.environ.get("DISPLAY") and shutil.which("xvfb-run"):
        session.run("xvfb-run", "-a", "npm", "run", "test:e2e", external=True)
    else:
        session.run("npm", "run", "test:e2e", external=True)


@nox.session(venv_backend="none")
def e2e_docker(session: nox.Session) -> None:
    """Start the .devcontainer Frappe Bench stack and run the full E2E suite inside the frappe container."""
    compose = ["docker", "compose", "-f", ".devcontainer/docker-compose.yml"]
    session.run(*compose, "up", "-d", "--build", external=True)
    exec_frappe = [*compose, "exec", "-T", "-u", "frappe", "frappe", "bash", "-lc"]
    session.run(
        *exec_frappe,
        "python -m pip install --disable-pip-version-check --user -r python/requirements-dev.txt "
        "&& python -m nox -s setup "
        "&& bash .devcontainer/setup-bench.sh "
        "&& bash .devcontainer/setup-e2e-app.sh "
        "&& python -m nox -s e2e",
        external=True,
    )


@nox.session(venv_backend="none")
def build_package(session: nox.Session) -> None:
    """Build and verify the VSIX package without mutating lockfiles."""
    _check_files(["README.md", "LICENSE", "SUPPORT.md"])
    session.run("npm", "run", "package", external=True)
    session.run("npm", "run", "vsce-package", external=True)
    session.run(sys.executable, "build/verify_package.py", "--vsix", "frappe-vscode.vsix", external=True)

    vsix_listing = subprocess.check_output(["npx", "vsce", "ls"], text=True).splitlines()
    for pattern in _REQUIRED_VSIX_PATTERNS:
        if not any(re.search(pattern, line) for line in vsix_listing):
            session.error(f"VSIX listing missing required entry matching {pattern}")


@nox.session()
def update_packages(session: nox.Session) -> None:
    """Regenerate pip lockfiles and update unpinned npm packages."""
    session.install("wheel", "pip-tools")
    _update_pip_packages(session)
    _update_npm_packages(session)

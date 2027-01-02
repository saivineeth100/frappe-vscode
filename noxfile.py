# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License.
"""Unified local, Dev Container, and CI task runner for Frappe VS Code.

All contributor setup, static checks, unit tests, Extension Host E2E tests,
VSIX packaging, and dependency refreshes go through this file so local hosts,
``.devcontainer/``, and GitHub Actions (``.github/workflows/ci.yml`` and
``release.yml``) run identical steps.

Bootstrap (one-time per environment)
------------------------------------
Inside ``.devcontainer``, ``.devcontainer/setup-dev-venv.sh`` creates an
isolated repo-root virtualenv (``/workspace/frappe-vscode/.venv``) and installs
``python/requirements-dev.txt`` automatically. On a local host outside Docker::

    python3 -m venv .venv
    source .venv/bin/activate      # Windows: .venv\\Scripts\\activate
    python -m pip install -r python/requirements-dev.txt

Common commands
---------------
- ``python -m nox``                              Run default sessions (``setup``, ``lint``, ``tests``)
- ``python -m nox -s setup``                     Install Node deps, ``bundled/libs/``, ``bundled/native/``, and ``pytest``
- ``python -m nox -s lint``                      ESLint, 4x ``tsc``, Prettier, ``compileall``, package & docs parity
- ``python -m nox -s tests``                     TS unit tests, bundled import probe, and full ``pytest`` suite
- ``python -m nox -s tests -- -k diagnostics``   Forward extra ``pytest`` arguments
- ``python -m nox -s e2e``                       Debuggable dev E2E against live bench (unminified + source maps)
- ``python -m nox -s e2e -- Diagnostics``        Filter E2E suites via Mocha grep
- ``python -m nox -s e2e -- --packaged``         Build, CLI-install, and test the real ``frappe-vscode.vsix``
- ``python -m nox -s e2e -- --vsix=ext.vsix``    Test a specific prebuilt ``.vsix`` archive
- ``python -m nox -s e2e_docker``                Run dev E2E inside ``.devcontainer`` from host (keeps stack warm)
- ``python -m nox -s e2e_docker -- --packaged``  Exact CI E2E command (packaged ``.vsix`` inside ``.devcontainer``)
- ``python -m nox -s e2e_docker -- --teardown``  Tear down containers & volumes after E2E finishes
- ``python -m nox -s build_package``             Build and verify ``frappe-vscode.vsix`` without mutating lockfiles
- ``python -m nox -s update_packages``           Regenerate pip lockfiles and update unpinned npm packages

Environment variables
---------------------
- ``CI``                     Skips redundant ``npm ci`` when ``node_modules/`` exists and omits ``--user`` pip installs.
- ``FRAPPE_NATIVE_TARGET``   Override native staging target (e.g. ``linux-x64``, ``darwin-arm64``, ``win32-x64``).
- ``FRAPPE_E2E_BENCH``       Path to the real Frappe bench (default: ``/home/frappe/bench-data/frappe-bench``).
- ``FRAPPE_E2E_SITE``        Target Frappe site name for E2E (default: ``frappe-vscode.localhost``).
- ``FRAPPE_E2E_GREP``        Mocha grep pattern to filter E2E suites (also set via ``e2e -- <pattern>``).
- ``FRAPPE_E2E_VSIX``        Path to a ``.vsix`` archive to test in packaged E2E mode.
- ``FRAPPE_E2E_SKIP_SEED``   Set to ``1`` to skip running ``.devcontainer/setup-e2e-app.sh`` before E2E.

Design notes
------------
- Regular sessions use ``venv_backend="none"`` so they execute inside the
  caller's active dev virtualenv (``${workspaceFolder}/.venv`` or CI Python)
  without creating duplicate ``.nox/`` environments.
- Runtime Python packages (``python/requirements.txt``) install into
  ``./bundled/libs/``, native Tree-sitter wheels stage into ``./bundled/native/``,
  and test-only packages (``python/tests/requirements.txt``) install strictly
  into the dev virtualenv so they never leak into the ``.vsix`` or Frappe Bench.
"""

from __future__ import annotations

import json
import os
import pathlib
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import urllib.request as url_lib

import nox  # pylint: disable=import-error

# Default sessions executed when running bare `python -m nox`.
nox.options.sessions = ["setup", "lint", "tests"]

# Pinned native Tree-sitter wheel versions staged into bundled/native/ (cp311-cp314 + abi3 grammar).
TREE_SITTER_PIN = "tree-sitter==0.27.0"
TREE_SITTER_JS_PIN = "tree-sitter-javascript==0.25.0"

# Critical files verified inside `vsce ls` output whenever a VSIX is built.
_REQUIRED_VSIX_PATTERNS = (
    r"^dist/extension\.js$",
    r"^dist/webview/frappe-webview\.js$",
    r"^dist/webview/frappe-webview\.css$",
    r"^dist/webview/view-bench-dashboard\.js$",
    r"^dist/webview/view-doctype-inspector\.js$",
    r"^dist/webview/view-doctype-graph\.js$",
    r"^dist/webview/view-site-workbench\.js$",
    r"^dist/notebook-renderer/renderer\.js$",
    r"^skills/",
    r"^python/mcp_server\.py$",
    r"^bundled/libs/parso/",
    r"^bundled/native/manifest\.json$",
)


def _resolve_native_target() -> str:
    """Resolve the VS Code platform target (`<os>-<arch>`) for native wheel staging.

    Honors ``FRAPPE_NATIVE_TARGET`` when set; otherwise maps ``sys.platform``
    and ``platform.machine()`` to the Marketplace target identifier (e.g.
    ``linux-x64``, ``darwin-arm64``, ``win32-x64``).
    """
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


def _install_bundle(session: nox.Session) -> None:
    """Populate ``./bundled/libs/`` with pure-Python runtime deps from ``python/requirements.txt``.

    Uses ``--implementation py --no-deps`` so only cross-version pure-Python
    wheels (compatible with Frappe v15/v16 interpreters on Python 3.11–3.14)
    are shipped inside the VSIX.
    """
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
    """Download binary-only Tree-sitter wheels and stage them into ``./bundled/native/``.

    Delegates extraction, layout normalization, and SHA-256 manifest generation
    to ``build.package_native`` using a temporary wheelhouse so no raw wheels
    remain in the workspace.
    """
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
    """Verify ``tree_sitter`` and ``tree_sitter_javascript`` load from ``./bundled/native/``.

    Asserts both modules resolve inside ``bundled/native/`` (not host
    ``site-packages``) and parse a real Frappe JavaScript form handler.
    """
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


def _check_files(names: list[str]) -> None:
    """Fail packaging if any required release document still contains ``# TODO:`` markers."""
    root_dir = pathlib.Path(__file__).parent
    for name in names:
        file_path = root_dir / name
        lines: list[str] = file_path.read_text(encoding="utf-8").splitlines()
        if any(line for line in lines if line.startswith("# TODO:")):
            raise RuntimeError(f"Please update {os.fspath(file_path)}.")


def _update_pip_packages(session: nox.Session) -> None:
    """Recompile hashed pip lockfiles for runtime and test Python requirements."""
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
    """Fetch package metadata JSON from the public npm registry."""
    json_uri = f"https://registry.npmjs.org/{package}"
    with url_lib.urlopen(json_uri) as response:
        return json.loads(response.read())


def _update_npm_packages(session: nox.Session) -> None:
    """Bump unpinned dependencies in ``package.json`` to latest npm versions and run ``npm install``."""
    pinned = {
        "vscode-languageclient",
        "@types/vscode",
        "@types/node",
        # TypeScript 7 (Go native compiler) drops the JS compiler API required by
        # ts-loader (<10) and typescript-eslint (<6.1.0). Keep TS capped at 6.0.x
        # and ts-loader at 9.x until both tools support TS 7.
        "typescript",
        "typescript-eslint",
        "ts-loader",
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


def _install_test_deps(session: nox.Session) -> None:
    """Install ``python/tests/requirements.txt`` into the active dev venv (never ``bundled/libs/``).

    Automatically adds ``--user`` only when invoked outside a virtualenv on a
    non-CI host so system site-packages stay clean.
    """
    cmd = [
        sys.executable,
        "-m",
        "pip",
        "install",
        "--disable-pip-version-check",
        "--no-cache-dir",
    ]
    in_venv = sys.prefix != sys.base_prefix
    if not in_venv and not os.environ.get("CI"):
        cmd.append("--user")
    cmd.extend(["-r", "./python/tests/requirements.txt"])
    session.run(*cmd, external=True)


def _build_and_verify_vsix(session: nox.Session) -> pathlib.Path:
    """Build ``frappe-vscode.vsix``, verify archive/manifest integrity, and return its path."""
    _check_files(["README.md", "LICENSE", "SUPPORT.md"])
    session.run("npm", "run", "package", external=True)
    session.run("npm", "run", "vsce-package", external=True)
    session.run(sys.executable, "build/verify_package.py", "--vsix", "frappe-vscode.vsix", external=True)

    vsix_listing = subprocess.check_output(["npx", "vsce", "ls"], text=True).splitlines()
    for pattern in _REQUIRED_VSIX_PATTERNS:
        if not any(re.search(pattern, line) for line in vsix_listing):
            session.error(f"VSIX listing missing required entry matching {pattern}")
    return (pathlib.Path.cwd() / "frappe-vscode.vsix").resolve()


def _parse_e2e_args(posargs: list[str]) -> tuple[bool, str | None, bool, list[str]]:
    """Parse shared E2E positional flags and remaining Mocha grep tokens.

    Supported flags:
    - ``--packaged``: Build and test the packaged ``frappe-vscode.vsix``.
    - ``--vsix=<path>``: Test a specific prebuilt ``.vsix`` archive (implies packaged mode).
    - ``--teardown``: (``e2e_docker`` only) Run ``docker compose down -v`` after completion.
    All other tokens are joined into ``FRAPPE_E2E_GREP``.
    """
    packaged = False
    vsix_path: str | None = None
    teardown = False
    grep_tokens: list[str] = []

    for arg in posargs:
        if arg == "--packaged":
            packaged = True
        elif arg.startswith("--vsix="):
            packaged = True
            vsix_path = arg.split("=", 1)[1].strip()
        elif arg == "--teardown":
            teardown = True
        else:
            grep_tokens.append(arg)

    return packaged, vsix_path, teardown, grep_tokens


@nox.session(venv_backend="none")
def setup(session: nox.Session) -> None:
    """Install Node deps, bundled/libs, native tree-sitter wheels, and Python test deps.

    Single environment setup command for local hosts, Dev Containers, and CI:
    1. Runs ``npm ci`` (skipped in CI when ``node_modules/`` is already populated).
    2. Installs pure-Python runtime deps into ``./bundled/libs/``.
    3. Downloads, stages, and smoke-tests pinned native Tree-sitter wheels in ``./bundled/native/``.
    4. Installs ``python/tests/requirements.txt`` (``pytest``) into the active dev virtualenv.
    """
    if not os.environ.get("CI") or not (pathlib.Path.cwd() / "node_modules").is_dir():
        session.run("npm", "ci", external=True)
    _install_bundle(session)
    _stage_native_bundle(session)
    _smoke_test_native_bundle(session)
    _install_test_deps(session)


@nox.session(venv_backend="none")
def lint(session: nox.Session) -> None:
    """Run TypeScript lint/typecheck/format, Python bytecode compile, and package/docs parity checks.

    Checks executed in order:
    1. ``npm run lint`` (ESLint 10 across ``typescript/src`` and ``typescript/webview``)
    2. ``npm run typecheck`` (all 4 ``tsconfig`` projects: extension, webview, unit tests, E2E)
    3. ``npm run format-check`` (Prettier across TS/TSX/CSS and ``.github/**/*.yml``)
    4. ``python -m compileall -q python`` (syntax/bytecode check)
    5. ``build/verify_package.py`` (native manifest, command reachability, package guards)
    6. ``build/verify_docs.py`` (docs parity, links, anchors, rule/command/MCP registries)
    """
    session.run("npm", "run", "lint", external=True)
    session.run("npm", "run", "typecheck", external=True)
    session.run("npm", "run", "format-check", external=True)
    session.run(sys.executable, "-m", "compileall", "-q", "python", external=True)
    session.run(sys.executable, "build/verify_package.py", external=True)
    session.run(sys.executable, "build/verify_docs.py", external=True)


@nox.session(venv_backend="none")
def tests(session: nox.Session) -> None:
    """Run TypeScript unit tests, bundled Python import probe, and pytest suite.

    Extra arguments after ``--`` are forwarded directly to ``pytest`` (for
    example: ``python -m nox -s tests -- -k diagnostics``). ``python/tests/conftest.py``
    automatically prepends ``python/`` and ``bundled/libs/`` ahead of ``site-packages``.
    """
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
        "pytest",
        "python/tests",
        "-v",
        *session.posargs,
        external=True,
    )


@nox.session(venv_backend="none")
def e2e(session: nox.Session) -> None:
    """Run VS Code Extension Host E2E tests against the real Frappe Bench.

    Modes (controlled via ``--`` flags or ``FRAPPE_E2E_VSIX``):
    - Default (dev/debuggable): builds unminified bundle with source maps
      (``npm run compile``) and loads the workspace directly.
    - ``--packaged``: builds & verifies ``frappe-vscode.vsix``, installs it via
      VS Code CLI, and runs all 10 suites strictly against the unpacked VSIX.
    - ``--vsix=<path>`` or ``FRAPPE_E2E_VSIX``: tests a specific prebuilt VSIX.
    - Any other positional args set ``FRAPPE_E2E_GREP`` (e.g. ``e2e -- Diagnostics``).

    On headless Linux without ``DISPLAY``, automatically wraps execution in ``xvfb-run -a``.
    """
    packaged, explicit_vsix, _teardown, grep_tokens = _parse_e2e_args(session.posargs)
    bench_root = os.environ.get("FRAPPE_E2E_BENCH", "/home/frappe/bench-data/frappe-bench")
    if pathlib.Path(bench_root, "Procfile").is_file() and not os.environ.get("FRAPPE_E2E_SKIP_SEED"):
        session.run("bash", ".devcontainer/setup-e2e-app.sh", external=True)

    run_env: dict[str, str] = {}
    if grep_tokens:
        run_env["FRAPPE_E2E_GREP"] = " ".join(grep_tokens)

    env_vsix = os.environ.get("FRAPPE_E2E_VSIX", "").strip() or None
    if packaged or explicit_vsix or env_vsix:
        target_vsix = explicit_vsix or env_vsix
        resolved_vsix = pathlib.Path(target_vsix).resolve() if target_vsix else _build_and_verify_vsix(session)
        run_env["FRAPPE_E2E_VSIX"] = str(resolved_vsix)
    else:
        session.run("npm", "run", "compile", external=True)

    if sys.platform.startswith("linux") and not os.environ.get("DISPLAY") and (shutil.which("xvfb-run") or shutil.which("Xvfb")):
        session.run("bash", ".devcontainer/run-with-xvfb.sh", "npm", "run", "test:e2e", env=run_env, external=True)
    else:
        session.run("npm", "run", "test:e2e", env=run_env, external=True)


@nox.session(venv_backend="none")
def e2e_docker(session: nox.Session) -> None:
    """Run E2E inside .devcontainer (keeps stack warm; pass -- --teardown to clean up).

    Single containerized E2E entrypoint shared by host developers and GitHub
    Actions CI (``python -m nox -s e2e_docker -- --packaged``):
    1. Starts/reuses ``.devcontainer/docker-compose.yml`` (MariaDB, Redis, Frappe).
    2. Bootstraps the isolated ``.venv``, runs ``nox -s setup``, idempotently
       provisions the real Frappe Bench + ``e2e_demo`` app, and runs ``nox -s e2e``.
    3. Leaves containers and volumes warm by default for fast local re-runs;
       tears down with ``docker compose down -v`` only when ``--teardown`` is passed.
    """
    packaged, explicit_vsix, teardown, grep_tokens = _parse_e2e_args(session.posargs)
    compose = ["docker", "compose", "-f", ".devcontainer/docker-compose.yml"]
    session.run(*compose, "up", "-d", "--build", external=True)

    forwarded: list[str] = []
    if packaged:
        forwarded.append("--packaged")
    if explicit_vsix:
        forwarded.append(f"--vsix={explicit_vsix}")
    forwarded.extend(grep_tokens)

    e2e_cmd = "python -m nox -s e2e"
    if forwarded:
        e2e_cmd += " -- " + " ".join(shlex.quote(arg) for arg in forwarded)

    container_cmd = (
        "bash .devcontainer/setup-dev-venv.sh "
        '&& export PATH="/workspace/frappe-vscode/.venv/bin:$PATH" '
        "&& hash -r "
        "&& python -m nox -s setup "
        "&& bash .devcontainer/setup-e2e-app.sh "
        f"&& {e2e_cmd}"
    )
    # Mirror VS Code Dev Containers' updateRemoteUserUID when host UID != container
    # `frappe` UID (e.g. GitHub Actions ubuntu-latest runner UID 1001 vs 1000) so `npm ci`
    # and build outputs write cleanly without mutating host file ownership.
    align_uid_cmd = (
        'if ! su -s /bin/bash -c "test -w /workspace/frappe-vscode" frappe; then '
        "ws_uid=$(stat -c %u /workspace/frappe-vscode); "
        "ws_gid=$(stat -c %g /workspace/frappe-vscode); "
        'if [ "$ws_uid" != "0" ]; then '
        'groupmod -o -g "$ws_gid" frappe; '
        'usermod -o -d /nonexistent -u "$ws_uid" -g "$ws_gid" frappe; '
        "usermod -d /home/frappe frappe; "
        'chown "$ws_uid:$ws_gid" /home/frappe /home/frappe/.bashrc /home/frappe/.profile; '
        'chown -R "$ws_uid:$ws_gid" /home/frappe/bench-data /home/frappe/.cache /home/frappe/.npm /workspace/frappe-vscode/.venv; '
        "fi; fi"
    )
    exec_root = [*compose, "exec", "-T", "-u", "root", "frappe", "bash", "-c"]
    exec_frappe = [*compose, "exec", "-T", "-u", "frappe", "frappe", "bash", "-lc"]
    try:
        session.run(*exec_root, align_uid_cmd, external=True)
        session.run(*exec_frappe, container_cmd, external=True)
    finally:
        if teardown:
            session.run(*compose, "down", "-v", external=True)


@nox.session(venv_backend="none")
def build_package(session: nox.Session) -> None:
    """Build and verify frappe-vscode.vsix without mutating dependency lockfiles."""
    _build_and_verify_vsix(session)


@nox.session()
def update_packages(session: nox.Session) -> None:
    """Regenerate pip lockfiles and update unpinned npm packages (isolated venv)."""
    session.install("wheel", "pip-tools")
    _update_pip_packages(session)
    _update_npm_packages(session)

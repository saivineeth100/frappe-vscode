# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License.
"""Debugging support for LSP."""

from __future__ import annotations

import os
import pathlib

from .process_runner import update_sys_path


def _normalize_debugpy_parent(candidate: str | pathlib.Path) -> str | None:
    """Return the sys.path parent directory containing ``debugpy/__init__.py``, or None."""
    p = pathlib.Path(candidate)
    if p.name == "debugpy":
        if (p / "__init__.py").is_file():
            return os.fspath(p.parent)
        return None
    if (p / "debugpy" / "__init__.py").is_file():
        return os.fspath(p)
    return None


def _discover_vscode_debugpy_parent() -> str | None:
    """Scan standard VS Code / Remote / Dev Container extension dirs for ms-python.debugpy."""
    home = pathlib.Path.home()
    ext_roots = [
        home / ".vscode-server" / "extensions",
        home / ".vscode-server-insiders" / "extensions",
        home / ".vscode" / "extensions",
        home / ".vscode-insiders" / "extensions",
        home / ".vscode-oss" / "extensions",
        home / ".cursor-server" / "extensions",
        home / ".cursor" / "extensions",
        home / ".antigravity-server" / "extensions",
        home / ".antigravity" / "extensions",
    ]
    for root in ext_roots:
        if not root.is_dir():
            continue
        try:
            entries = sorted(
                (p for p in root.iterdir() if p.is_dir() and p.name.startswith("ms-python.debugpy-")),
                key=lambda p: p.name,
                reverse=True,
            )
        except OSError:
            continue
        for ext_dir in entries:
            for sub in (
                ext_dir / "bundled" / "libs" / "debugpy",
                ext_dir / "bundled" / "libs" / "no_wheels" / "debugpy",
                ext_dir / "python_files" / "lib" / "python" / "debugpy",
            ):
                parent = _normalize_debugpy_parent(sub)
                if parent:
                    return parent
    return None


def setup_debugpy(port: int = 5678, *, require_opt_in: bool = True) -> None:
    """Conditionally attach debugpy if the environment is configured.

    Checks the ``DEBUGPY_PATH`` environment variable and, when present,
    loads debugpy from that path (falling back to the active Python environment
    or installed ``ms-python.debugpy`` VS Code extensions) and connects to the
    given *port*.

    Parameters
    ----------
    port:
        The port to connect to for debugging.
    require_opt_in:
        When ``True`` (default), the ``USE_DEBUGPY`` environment variable
        must also be set to a truthy value (``True``, ``TRUE``, ``1``, or
        ``T``).  Set to ``False`` to skip this check — useful for
        extensions that don't gate on ``USE_DEBUGPY`` (e.g. flake8, mypy).
    """
    if require_opt_in and os.getenv("USE_DEBUGPY", None) not in (
        "True",
        "TRUE",
        "1",
        "T",
    ):
        return

    debugger_path = os.getenv("DEBUGPY_PATH", None)
    if debugger_path:
        parent = _normalize_debugpy_parent(debugger_path)
        if parent:
            # Prepend so VS Code's ms-python.debugpy matches the adapter protocol
            # even if the bench venv has an older/incompatible debugpy installed.
            update_sys_path(parent, "useBundled")

    try:
        import debugpy  # noqa: E402
    except ModuleNotFoundError:
        discovered = _discover_vscode_debugpy_parent()
        if discovered:
            update_sys_path(discovered, "useBundled")
            import debugpy  # noqa: E402
        else:
            raise

    debugpy.connect(("127.0.0.1", port))
    if os.getenv("DEBUGPY_WAIT_ON_START", "").lower() in ("1", "true"):
        debugpy.breakpoint()

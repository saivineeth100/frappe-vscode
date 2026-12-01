# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License.
"""Bootstrap helpers for configuring sys.path and PATH."""

from __future__ import annotations

import os
import pathlib
import sys
import sysconfig


def update_sys_path(path_to_add: str, strategy: str) -> None:
    """Add given path to ``sys.path``.

    Parameters
    ----------
    path_to_add:
        The directory to add.
    strategy:
        ``"useBundled"`` inserts at position 0 (highest priority);
        any other value appends.
    """
    if path_to_add not in sys.path and os.path.isdir(path_to_add):
        if strategy == "useBundled":
            sys.path.insert(0, path_to_add)
        else:
            sys.path.append(path_to_add)


def resolve_bundle_path(script_file: str) -> str:
    """Resolve the extension root and configure ``sys.path`` for the LSP server.

    Adds the ``python/`` directory first and ``bundled/libs/`` according to
    ``LS_IMPORT_STRATEGY``.

    Parameters
    ----------
    script_file:
        The ``__file__`` of the calling script (expected at ``<root>/python/lsp_server.py``).

    Returns
    -------
    str
        The resolved extension root directory path.
    """
    python_dir = pathlib.Path(script_file).parent
    root_dir = python_dir.parent

    update_sys_path(os.fspath(python_dir), "useBundled")
    update_sys_path(
        os.fspath(root_dir / "bundled" / "libs"),
        os.getenv("LS_IMPORT_STRATEGY", "useBundled"),
    )

    return os.fspath(root_dir)


def update_environ_path() -> None:
    """Update PATH environment variable with the ``scripts`` directory."""
    scripts = sysconfig.get_path("scripts")
    if not scripts:
        return
    for var_name in ("Path", "PATH"):
        if var_name in os.environ:
            paths = os.environ[var_name].split(os.pathsep)
            if scripts not in paths:
                paths.insert(0, scripts)
                os.environ[var_name] = os.pathsep.join(paths)
            break

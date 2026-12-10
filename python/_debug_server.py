# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License.
"""Debugging support for LSP."""

import os
import pathlib
import runpy
import sys


def _bootstrap_libs() -> None:
    """Ensure bundled libraries are importable before loading shared helpers."""
    libs_dir = os.fspath(pathlib.Path(__file__).parent.parent / "bundled" / "libs")
    if libs_dir not in sys.path and os.path.isdir(libs_dir):
        if os.getenv("LS_IMPORT_STRATEGY", "useBundled") == "useBundled":
            sys.path.insert(0, libs_dir)
        else:
            sys.path.append(libs_dir)


_bootstrap_libs()

# pylint: disable=wrong-import-position,import-error
from lsp_common import setup_debugpy

if __name__ == "__main__":
    try:
        setup_debugpy(port=5678, require_opt_in=True)
    except Exception as ex:  # pylint: disable=broad-except
        # Allow Reload Window / Restart Server to keep running the LSP server
        # when the one-shot VS Code debugpy listener on port 5678 is closed.
        print(
            f"debugpy.connect(5678) skipped: {ex} (DEBUGPY_PATH={os.getenv('DEBUGPY_PATH', '')!r})",
            file=sys.stderr,
        )

    SERVER_PATH = os.fspath(pathlib.Path(__file__).resolve().parent / "lsp_server.py")
    runpy.run_path(SERVER_PATH, run_name="__main__")

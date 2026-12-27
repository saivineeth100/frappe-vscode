# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License.
"""Shared Python utilities adapted from microsoft/vscode-common-python-lsp."""

from .debug import setup_debugpy
from .paths import (
    CWD_LOCK,
    SERVER_CWD,
    PythonFileKind,
    as_list,
    classify_python_file,
    get_extensions_dir,
    get_relative_path,
    get_sys_config_paths,
    is_current_interpreter,
    is_match,
    is_same_path,
    normalize_path,
    reset_caches,
    sanitize_path_for_name_max,
)
from .process_runner import (
    resolve_bundle_path,
    update_environ_path,
    update_sys_path,
)
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .server import ToolServer, ToolServerConfig

__all__ = [
    # paths
    "SERVER_CWD",
    "CWD_LOCK",
    "as_list",
    "get_sys_config_paths",
    "get_extensions_dir",
    "get_relative_path",
    "normalize_path",
    "is_same_path",
    "is_current_interpreter",
    "classify_python_file",
    "PythonFileKind",
    "is_match",
    "reset_caches",
    "sanitize_path_for_name_max",
    # process_runner
    "update_sys_path",
    "update_environ_path",
    "resolve_bundle_path",
    # debug
    "setup_debugpy",
    # server
    "ToolServerConfig",
    "ToolServer",
]


def __getattr__(name: str) -> Any:
    """Lazy-load LSP server helpers so pure-stdlib submodules do not require bundled lsprotocol/pygls."""
    if name in ("ToolServer", "ToolServerConfig"):
        from . import server

        return getattr(server, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

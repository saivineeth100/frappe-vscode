# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License.
"""Shared server infrastructure for VS Code Python LSP extensions."""

from __future__ import annotations

import json
import logging
import os
import pathlib
import sys
from dataclasses import dataclass, field
from typing import Any, Literal

import lsprotocol.types as lsp
from pygls import uris
from pygls.lsp.server import LanguageServer
from pygls.workspace import TextDocument

from . import _routing, _settings
from .paths import normalize_path


class _PyglsLspLogHandler(logging.Handler):
    """Route pygls warnings/errors to LSP window/logMessage with accurate severity.

    Without a handler on the ``pygls`` logger, Python's ``logging.lastResort``
    writes WARNING records directly to ``stderr``, which vscode-languageclient
    unconditionally logs as ``[error]``. Routing through ``window/logMessage``
    preserves real ``pygls`` errors/warnings at their true severity while
    downgrading the benign LSP post-completion ``$/cancelRequest`` race to
    ``MessageType.Debug``.
    """

    def __init__(self, server: LanguageServer) -> None:
        super().__init__(level=logging.WARNING)
        self._server = server

    def emit(self, record: logging.LogRecord) -> None:
        try:
            message = self.format(record)
            if record.levelno >= logging.ERROR:
                msg_type = lsp.MessageType.Error
            elif (
                record.name == "pygls.protocol.json_rpc"
                and str(record.msg).startswith("Cancel notification for unknown message id")
            ):
                msg_type = lsp.MessageType.Debug
            else:
                msg_type = lsp.MessageType.Warning

            writer = getattr(self._server.protocol, "_writer", None)
            if writer is not None:
                self._server.window_log_message(
                    lsp.LogMessageParams(type=msg_type, message=message)
                )
            elif record.levelno >= logging.ERROR:
                sys.stderr.write(f"{message}\n")
                sys.stderr.flush()
        except Exception:  # pylint: disable=broad-except
            if record.levelno >= logging.ERROR:
                try:
                    sys.stderr.write(f"{record.getMessage()}\n")
                    sys.stderr.flush()
                except Exception:  # pylint: disable=broad-except
                    pass


def _configure_pygls_logging(server: LanguageServer) -> None:
    pygls_logger = logging.getLogger("pygls")
    for existing in list(pygls_logger.handlers):
        if isinstance(existing, _PyglsLspLogHandler):
            pygls_logger.removeHandler(existing)
    pygls_logger.addHandler(_PyglsLspLogHandler(server))
    pygls_logger.propagate = False


@dataclass
class ToolServerConfig:
    """Configuration for a Python LSP extension server."""

    tool_module: str
    tool_display: str
    tool_args: list[str] = field(default_factory=list)
    resolve_symlinks: bool = False
    default_notification_level: Literal["off", "onError", "onWarning", "always"] = "off"
    default_settings: dict[str, Any] = field(default_factory=dict)
    hardcoded_settings: dict[str, Any] = field(default_factory=dict)


class ToolServer:
    """Shared server infrastructure wrapping a pygls :class:`LanguageServer`."""

    def __init__(
        self,
        config: ToolServerConfig,
        *,
        server: LanguageServer | None = None,
    ):
        self.config = config
        self.workspace_settings: dict[str, Any] = {}
        self.global_settings: dict[str, Any] = {}
        if server is None:
            _ext_version = "0.0.0-dev"
            _pkg_json = pathlib.Path(__file__).resolve().parent.parent.parent / "package.json"
            if _pkg_json.is_file():
                try:
                    _ext_version = json.loads(_pkg_json.read_text(encoding="utf-8")).get(
                        "version", _ext_version
                    )
                except (OSError, ValueError):
                    pass
            from pygls.protocol import (
                JsonRPCNotification,
                JsonRPCRequestMessage,
                _params_field_structure_hook,
                default_converter,
            )

            def _converter_factory():
                converter = default_converter()

                def _preserve_custom_params(obj: dict[str, Any], cls: type) -> Any:
                    if isinstance(obj, dict):
                        if "params" not in obj:
                            obj = {**obj, "params": None}
                        if str(obj.get("method") or "").startswith("frappe/"):
                            return cls(**obj)
                    return _params_field_structure_hook(obj, cls)

                converter.register_structure_hook(JsonRPCRequestMessage, _preserve_custom_params)
                converter.register_structure_hook(JsonRPCNotification, _preserve_custom_params)
                return converter

            server = LanguageServer(
                name=f"{config.tool_module}-server",
                version=f"v{_ext_version}",
                max_workers=5,
                converter_factory=_converter_factory,
            )
        self.server = server
        _configure_pygls_logging(self.server)

    # -----------------------------------------------------------------
    # Settings management
    # -----------------------------------------------------------------

    def get_global_defaults(self) -> dict[str, Any]:
        """Return merged base + tool-specific default settings."""
        return _settings.get_global_defaults(self.config, self.global_settings)

    def update_workspace_settings(self, settings: list[dict[str, Any]] | None) -> None:
        """Populate :attr:`workspace_settings` from the client payload."""
        _routing.update_workspace_settings(
            self, settings, normalize_path=normalize_path, uris=uris
        )

    def get_settings_by_path(self, file_path: pathlib.Path) -> dict[str, Any]:
        """Return workspace settings for the given file path."""
        return _routing.get_settings_by_path(
            self, file_path, normalize_path=normalize_path, uris=uris
        )

    def get_document_key(self, document: TextDocument) -> str | None:
        """Return the workspace key for the given document, or ``None``."""
        return _routing.get_document_key(self, document, normalize_path=normalize_path)

    def get_settings_by_document(self, document: TextDocument | None) -> dict[str, Any]:
        """Return workspace settings for the given document."""
        return _routing.get_settings_by_document(
            self, document, normalize_path=normalize_path, uris=uris
        )

    def is_document_enabled(self, document: TextDocument | None) -> bool:
        """Return the routed document's opt-in participation decision."""
        return (
            self.get_settings_by_document(document).get("_toolEnabled", True)
            is not False
        )

    # -----------------------------------------------------------------
    # CWD resolution
    # -----------------------------------------------------------------

    def get_cwd(
        self,
        settings: dict[str, Any],
        document: TextDocument | None = None,
        *,
        document_path: str | None = None,
    ) -> str:
        """Resolve the working directory with VS Code variable substitution."""
        cwd = settings.get("cwd", settings["workspaceFS"])
        workspace_fs = settings["workspaceFS"]

        file_path = document_path or (document.path if document else None)

        if file_path:
            file_dir = os.path.dirname(file_path)
            file_basename = os.path.basename(file_path)
            file_stem, file_ext = os.path.splitext(file_basename)

            try:
                rel_file = os.path.relpath(file_path, workspace_fs)
            except ValueError:
                rel_file = file_path

            try:
                rel_dir = os.path.relpath(file_dir, workspace_fs)
            except ValueError:
                rel_dir = file_dir

            substitutions = {
                "${file}": file_path,
                "${fileBasename}": file_basename,
                "${fileBasenameNoExtension}": file_stem,
                "${fileExtname}": file_ext,
                "${fileDirname}": file_dir,
                "${fileDirnameBasename}": os.path.basename(file_dir),
                "${relativeFile}": rel_file,
                "${relativeFileDirname}": rel_dir,
                "${fileWorkspaceFolder}": workspace_fs,
            }

            for token, value in substitutions.items():
                cwd = cwd.replace(token, value)
        else:
            if "${file" in cwd or "${relativeFile" in cwd:
                cwd = workspace_fs

        return cwd

    # -----------------------------------------------------------------
    # Logging
    # -----------------------------------------------------------------

    def log_to_output(
        self,
        message: str,
        msg_type: lsp.MessageType = lsp.MessageType.Log,
    ) -> None:
        """Log a message to the Output channel."""
        self.server.window_log_message(
            lsp.LogMessageParams(type=msg_type, message=message)
        )

    def log_error(self, message: str) -> None:
        """Log an error and optionally show a notification."""
        self.server.window_log_message(
            lsp.LogMessageParams(type=lsp.MessageType.Error, message=message)
        )
        if os.getenv("LS_SHOW_NOTIFICATION", "off") in [
            "onError",
            "onWarning",
            "always",
        ]:
            self.server.window_show_message(
                lsp.ShowMessageParams(type=lsp.MessageType.Error, message=message)
            )

    def log_warning(self, message: str) -> None:
        """Log a warning and optionally show a notification."""
        self.server.window_log_message(
            lsp.LogMessageParams(type=lsp.MessageType.Warning, message=message)
        )
        if os.getenv("LS_SHOW_NOTIFICATION", "off") in [
            "onWarning",
            "always",
        ]:
            self.server.window_show_message(
                lsp.ShowMessageParams(type=lsp.MessageType.Warning, message=message)
            )

    def log_always(self, message: str) -> None:
        """Log an info message and show a notification only when ``always``."""
        self.server.window_log_message(
            lsp.LogMessageParams(type=lsp.MessageType.Info, message=message)
        )
        if os.getenv("LS_SHOW_NOTIFICATION", "off") == "always":
            self.server.window_show_message(
                lsp.ShowMessageParams(type=lsp.MessageType.Info, message=message)
            )

    # -----------------------------------------------------------------
    # Lifecycle helpers
    # -----------------------------------------------------------------

    def apply_settings(self, params: lsp.InitializeParams) -> None:
        """Apply global and workspace settings from an initialize request."""
        initialization_options = params.initialization_options or {}
        self.global_settings.update(**initialization_options.get("globalSettings", {}))
        settings = initialization_options.get("settings")
        self.update_workspace_settings(settings)

    def log_startup_info(self, settings: list[dict[str, Any]] | None = None) -> None:
        """Log CWD, settings, and sys.path at server startup."""
        self.log_to_output(f"CWD Server: {os.getcwd()}")

        if settings is not None:
            self.log_to_output(
                "Settings used to run Server:\r\n"
                f"{json.dumps(settings, indent=4, ensure_ascii=False)}\r\n"
            )
        self.log_to_output(
            "Global settings:\r\n"
            f"{json.dumps(self.global_settings, indent=4, ensure_ascii=False)}\r\n"
        )

        paths = "\r\n   ".join(sys.path)
        self.log_to_output(f"sys.path used to run Server:\r\n   {paths}")

    def handle_exit(self) -> None:
        """Hook for server exit cleanup."""

    def handle_shutdown(self) -> None:
        """Hook for server shutdown cleanup."""

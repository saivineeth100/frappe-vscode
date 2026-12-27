"""Platform-aware native parser wheel bootstrap (Tree-sitter JS).

Loads ``tree_sitter`` and ``tree_sitter_javascript`` from ``bundled/native/``
(when packaged) or the active Python environment, and degrades cleanly to a
typed unavailable descriptor when native wheels do not match the user's Python
ABI.
"""

from __future__ import annotations

from dataclasses import dataclass
import importlib
import importlib.metadata
import os
import pathlib
import platform
import sys
import time
from typing import Any

DEFAULT_PARSE_TIMEOUT_MS: int = 2000


@dataclass(frozen=True, slots=True)
class NativeJSParser:
    """Result of probing native Tree-sitter JavaScript parser availability."""

    available: bool
    language: Any | None
    parser_cls: Any | None
    version: str | None
    reason: str | None = None

    def create_parser(self) -> Any:
        """Instantiate a configured ``tree_sitter.Parser``."""
        if not self.available or self.parser_cls is None or self.language is None:
            raise RuntimeError(self.reason or "native_tree_sitter_unavailable")
        return self.parser_cls(self.language)

    def parse_bytes(self, source_bytes: bytes, *, timeout_ms: float = DEFAULT_PARSE_TIMEOUT_MS) -> Any | None:
        """Parse UTF-8 bytes safely with C-level timeout abort and wall-clock verification."""
        parser = self.create_parser()
        if timeout_ms > 0:
            # Note: tree-sitter 0.25.2 ignores progress_callback for bytestrings and can
            # segfault when cancelling via read-callback, so C-level timeout_micros is used
            # as the safe in-parse abort mechanism alongside the monotonic fallback check.
            import warnings

            with warnings.catch_warnings():
                warnings.simplefilter("ignore", DeprecationWarning)
                if hasattr(parser, "timeout_micros"):
                    parser.timeout_micros = max(1, int(timeout_ms * 1000))
        started = time.monotonic()
        try:
            tree = parser.parse(source_bytes)
        except ValueError:
            # tree-sitter raises ValueError("Parsing failed") when timeout_micros aborts parsing.
            return None
        if tree is None:
            return None
        if timeout_ms > 0 and (time.monotonic() - started) * 1000.0 > timeout_ms:
            return None
        return tree


_CACHED_JS_PARSER: NativeJSParser | None = None

_PLATFORM_MAP: dict[str, str] = {
    "linux": "linux",
    "linux2": "linux",
    "win32": "win32",
    "darwin": "darwin",
}

_ARCH_MAP: dict[str, str] = {
    "x86_64": "x64",
    "amd64": "x64",
    "x64": "x64",
    "aarch64": "arm64",
    "arm64": "arm64",
}


def _resolve_vsix_target(
    platform_name: str | None = None,
    machine: str | None = None,
) -> str | None:
    plat = _PLATFORM_MAP.get((platform_name or sys.platform).lower())
    arch = _ARCH_MAP.get((machine or platform.machine()).lower())
    if not plat or not arch:
        return None
    return f"{plat}-{arch}"


def _resolve_cp_tag(version_info: tuple[int, int] | Any | None = None) -> str:
    if version_info is None:
        major, minor = sys.version_info.major, sys.version_info.minor
    else:
        major, minor = int(version_info[0]), int(version_info[1])
    return f"cp{major}{minor}"


def _candidate_native_dirs(
    *,
    platform_name: str | None = None,
    machine: str | None = None,
    version_info: tuple[int, int] | None = None,
) -> tuple[pathlib.Path, ...]:
    """Return candidate sys.path directories matching build/package_native.py manifest layout."""
    root = pathlib.Path(__file__).resolve().parents[2]
    native_root = root / "bundled" / "native"
    target = _resolve_vsix_target(platform_name=platform_name, machine=machine)
    cp_tag = _resolve_cp_tag(version_info=version_info)
    if target:
        return (
            native_root / target / cp_tag,
            native_root / target / "grammar",
            native_root,
        )
    return (native_root,)


def _inject_native_paths() -> None:
    for candidate in _candidate_native_dirs():
        if candidate.is_dir():
            text = os.fspath(candidate)
            if text not in sys.path:
                sys.path.insert(0, text)


def _package_version(name: str) -> str | None:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def load_js_parser() -> NativeJSParser:
    """Load and cache the native Tree-sitter JavaScript parser, or return unavailable."""
    global _CACHED_JS_PARSER
    if _CACHED_JS_PARSER is not None:
        return _CACHED_JS_PARSER

    _inject_native_paths()
    try:
        ts_mod = importlib.import_module("tree_sitter")
        ts_js_mod = importlib.import_module("tree_sitter_javascript")
        language = ts_mod.Language(ts_js_mod.language())
        parser_cls = ts_mod.Parser
        ts_ver = _package_version("tree-sitter") or "unknown"
        js_ver = _package_version("tree-sitter-javascript") or "unknown"
        _CACHED_JS_PARSER = NativeJSParser(
            available=True,
            language=language,
            parser_cls=parser_cls,
            version=f"tree-sitter=={ts_ver},tree-sitter-javascript=={js_ver}",
            reason=None,
        )
    except Exception as exc:  # pragma: no cover - exercised via unit tests
        _CACHED_JS_PARSER = NativeJSParser(
            available=False,
            language=None,
            parser_cls=None,
            version=None,
            reason=f"native_tree_sitter_unavailable: {type(exc).__name__}: {exc}",
        )
    return _CACHED_JS_PARSER


def reset_native_cache() -> None:
    """Clear the cached native parser probe result (intended for tests)."""
    global _CACHED_JS_PARSER
    _CACHED_JS_PARSER = None

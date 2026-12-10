"""Central, non-overridable path containment and secret denylist boundary."""

from __future__ import annotations

import fnmatch
import os
import pathlib
import stat
from collections.abc import Sequence


class SensitivePathError(PermissionError):
    """Raised when a path matches the secret denylist or escapes allowed roots."""


class FileTooLargeError(ValueError):
    """Raised when a file exceeds the configured static read ceiling."""


_BLOCKED_BASENAMES = frozenset(
    {
        "site_config.json",
        "common_site_config.json",
        ".env",
    }
)

_BLOCKED_EXTS = (
    ".pem",
    ".key",
    ".p12",
    ".pfx",
    ".jks",
    ".sql",
    ".sql.gz",
    ".sql.zst",
    ".tar",
    ".tar.gz",
    ".tgz",
)

_BLOCKED_NAME_PATTERNS = (
    ".env.*",
    "*credentials*.json",
    "*secret*.json",
    "redis_*.conf",
)


def normalize_path(raw_path: str | os.PathLike[str]) -> str:
    """Return a canonical, symlink-resolved, case-normalized filesystem path."""
    return os.path.normcase(os.path.realpath(os.path.abspath(os.fspath(raw_path))))


def _lexical_abs(raw_path: str | os.PathLike[str]) -> str:
    return os.path.normcase(os.path.abspath(os.fspath(raw_path)))


def _is_within_root(candidate: str, root: str) -> bool:
    try:
        return os.path.commonpath([candidate, root]) == root
    except ValueError:
        return False


def _matches_denylist_single(norm_path: str) -> bool:
    parts = pathlib.PurePath(norm_path).parts
    lower_parts = [p.lower() for p in parts]
    basename = lower_parts[-1] if lower_parts else ""

    if basename in _BLOCKED_BASENAMES:
        return True
    if any(basename.endswith(ext) for ext in _BLOCKED_EXTS):
        return True
    if any(fnmatch.fnmatch(basename, pat) for pat in _BLOCKED_NAME_PATTERNS):
        return True

    if ".git" in lower_parts:
        return True

    # Block sites/*/private/backups/*, sites/*/private/files/*, sites/*/logs/*, sites/*/locks/*
    for idx, part in enumerate(lower_parts):
        if part == "sites" and idx + 2 < len(lower_parts):
            sub_dir = lower_parts[idx + 2]
            if sub_dir in ("logs", "locks"):
                return True
            if sub_dir == "private" and idx + 3 < len(lower_parts):
                priv_sub = lower_parts[idx + 3]
                if priv_sub in ("backups", "files"):
                    return True

    return False


def validated_path(path: str | os.PathLike[str], normalized_roots: Sequence[str]) -> str:
    """Validate against already canonical roots and resolve the source path once."""
    lexical = _lexical_abs(path)
    resolved = normalize_path(path)
    if (_matches_denylist_single(lexical) or _matches_denylist_single(resolved)
            or normalized_roots and not any(_is_within_root(resolved, root) for root in normalized_roots)):
        raise SensitivePathError(f"Access denied to protected or out-of-scope path: {os.fspath(path)}")
    return resolved


def is_sensitive_path(
    path: str | os.PathLike[str],
    allowed_roots: Sequence[str | os.PathLike[str]] = (),
) -> bool:
    """Return True if *path* is blocked by the denylist or escapes *allowed_roots*."""
    try:
        validated_path(path, tuple(normalize_path(root) for root in allowed_roots))
    except SensitivePathError:
        return True
    return False


def assert_path_allowed(
    path: str | os.PathLike[str],
    allowed_roots: Sequence[str | os.PathLike[str]] = (),
) -> str:
    """Validate *path* against security boundaries and return its normalized realpath."""
    return validated_path(path, tuple(normalize_path(root) for root in allowed_roots))


def safe_read_text(
    path: str | os.PathLike[str],
    allowed_roots: Sequence[str | os.PathLike[str]] = (),
    *,
    max_bytes: int = 2_000_000,
) -> str:
    """Read a UTF-8 text file after enforcing path containment, denylist, and size limits."""
    resolved = assert_path_allowed(path, allowed_roots)
    stat_result = os.stat(resolved)
    if not stat.S_ISREG(stat_result.st_mode):
        raise OSError(f"Not a regular file: {resolved}")
    if stat_result.st_size > max_bytes:
        raise FileTooLargeError(
            f"File exceeds {max_bytes} byte limit ({stat_result.st_size} bytes): {resolved}"
        )
    with open(resolved, "rb") as handle:
        raw = handle.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise FileTooLargeError(
            f"File exceeds {max_bytes} byte limit: {resolved}"
        )
    return raw.decode("utf-8", errors="replace")

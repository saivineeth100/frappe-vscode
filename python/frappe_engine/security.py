"""Central, non-overridable path containment and secret denylist boundary."""

from __future__ import annotations

from dataclasses import dataclass
import fnmatch
import hashlib
import os
import pathlib
import stat
import struct
from collections.abc import Sequence
from typing import Literal

_SOURCE_BYTES_DOMAIN = b"frappe.source.bytes.v1"
_DEFAULT_MAX_SOURCE_BYTES = 2_000_000


class SensitivePathError(PermissionError):
    """Raised when a path matches the secret denylist or escapes allowed roots."""


class FileTooLargeError(ValueError):
    """Raised when a file exceeds the configured static read ceiling."""


class SourceDecodeError(ValueError):
    """Raised when strict UTF-8 decoding rejects malformed source bytes."""


class SourceIdentityChangedError(OSError):
    """Raised when a file's identity or metadata changes during a guarded read."""


@dataclass(frozen=True, slots=True)
class AuthorizedBytes:
    """Exact bytes and verified stat/digest identity returned by a guarded read."""

    canonical_path: str
    raw_bytes: bytes
    dev: int | None
    ino: int | None
    mtime_ns: int
    size_bytes: int
    byte_digest: str

    @property
    def file_identity(self) -> tuple[int, int] | None:
        """Return ``(dev, ino)`` when available, otherwise ``None``."""
        if self.dev is None or self.ino is None:
            return None
        return (self.dev, self.ino)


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


def is_denylisted_path(path: str | os.PathLike[str]) -> bool:
    """Return True if *path* matches the secret denylist lexically (zero filesystem syscalls).

    Intended for ``os.scandir(..., follow_symlinks=False)`` walks rooted at an
    already-resolved directory where symlinks are rejected before calling this.
    """
    return _matches_denylist_single(os.path.normcase(os.fspath(path)))


def assert_path_allowed(
    path: str | os.PathLike[str],
    allowed_roots: Sequence[str | os.PathLike[str]] = (),
) -> str:
    """Validate *path* against security boundaries and return its normalized realpath."""
    return validated_path(path, tuple(normalize_path(root) for root in allowed_roots))


def _digest_source_bytes(raw: bytes) -> str:
    """Compute domain-separated SHA-256 matching ``models.digest_source_bytes``."""
    hasher = hashlib.sha256()
    hasher.update(struct.pack(">Q", len(_SOURCE_BYTES_DOMAIN)))
    hasher.update(_SOURCE_BYTES_DOMAIN)
    hasher.update(struct.pack(">Q", len(raw)))
    hasher.update(raw)
    return hasher.hexdigest()


def _validate_max_bytes(max_bytes: int) -> int:
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes < 0:
        raise ValueError(f"max_bytes must be a non-negative integer, got {max_bytes!r}")
    return max_bytes


def _open_regular_readonly(resolved: str) -> int:
    flags = os.O_RDONLY
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    return os.open(resolved, flags)


def _stat_identity_tuple(st: os.stat_result) -> tuple[int, int, int, int]:
    return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns)


def _read_regular_bytes(
    resolved: str,
    *,
    max_bytes: int,
    verify_identity: bool,
) -> tuple[bytes, os.stat_result]:
    """Perform one bounded read of a regular file with optional pre/post identity verification."""
    limit = _validate_max_bytes(max_bytes)
    fd = _open_regular_readonly(resolved)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode):
            raise OSError(f"Not a regular file: {resolved}")
        if before.st_size > limit:
            raise FileTooLargeError(
                f"File exceeds {limit} byte limit ({before.st_size} bytes): {resolved}"
            )
        with os.fdopen(fd, "rb", closefd=False) as handle:
            raw = handle.read(limit + 1)
        if len(raw) > limit:
            raise FileTooLargeError(f"File exceeds {limit} byte limit: {resolved}")
        if verify_identity:
            after = os.fstat(fd)
            if not stat.S_ISREG(after.st_mode):
                raise SourceIdentityChangedError(f"Target ceased to be a regular file: {resolved}")
            if _stat_identity_tuple(before) != _stat_identity_tuple(after) or len(raw) != after.st_size:
                raise SourceIdentityChangedError(f"File changed during guarded read: {resolved}")
            return raw, after
        return raw, before
    finally:
        os.close(fd)


def read_authorized_bytes(
    path: str | os.PathLike[str],
    roots: Sequence[str | os.PathLike[str]],
    *,
    max_bytes: int = _DEFAULT_MAX_SOURCE_BYTES,
) -> AuthorizedBytes:
    """Read an authorized regular file once under strict root, size, and identity guards.

    Requires non-empty *roots*. Rejects path traversal, symlinks escaping roots,
    denylisted secret files, non-regular files, files exceeding *max_bytes*, and
    files whose identity changes between pre-read and post-read verification.
    """
    if not roots:
        raise SensitivePathError("Authorized roots must be non-empty for guarded source reads")
    normalized_roots = tuple(normalize_path(root) for root in roots)
    resolved = validated_path(path, normalized_roots)
    raw, post_stat = _read_regular_bytes(resolved, max_bytes=max_bytes, verify_identity=True)

    # Recheck path resolution and on-disk identity to detect path swaps after open.
    rechecked = validated_path(path, normalized_roots)
    if rechecked != resolved:
        raise SourceIdentityChangedError(f"Resolved path changed during guarded read: {resolved}")
    path_stat = os.stat(resolved)
    if _stat_identity_tuple(path_stat) != _stat_identity_tuple(post_stat):
        raise SourceIdentityChangedError(f"Target identity changed during guarded read: {resolved}")

    dev = post_stat.st_dev if post_stat.st_ino != 0 else None
    ino = post_stat.st_ino if post_stat.st_ino != 0 else None
    return AuthorizedBytes(
        canonical_path=resolved,
        raw_bytes=raw,
        dev=dev,
        ino=ino,
        mtime_ns=post_stat.st_mtime_ns,
        size_bytes=len(raw),
        byte_digest=_digest_source_bytes(raw),
    )


def read_bounded_regular_bytes(
    path: str | os.PathLike[str],
    *,
    max_bytes: int = _DEFAULT_MAX_SOURCE_BYTES,
) -> bytes:
    """Read a regular file up to *max_bytes* using ``O_NOFOLLOW`` without following symlinks."""
    raw_path = os.fspath(path)
    if os.path.islink(raw_path):
        raise OSError(f"Refusing to follow symlink: {raw_path}")
    raw, _ = _read_regular_bytes(raw_path, max_bytes=max_bytes, verify_identity=False)
    return raw


def decode_strict_utf8(raw: bytes) -> str:
    """Decode *raw* bytes strictly as UTF-8, raising :class:`SourceDecodeError` on invalid bytes."""
    try:
        return raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise SourceDecodeError("Source bytes are not valid UTF-8") from exc


def detect_newline_kind(text: str) -> Literal["lf", "crlf", "cr", "mixed", "none"]:
    """Classify the exact line-ending convention of *text* without modifying it."""
    seen_lf = False
    seen_crlf = False
    seen_cr = False
    idx = 0
    n = len(text)
    while idx < n:
        ch = text[idx]
        if ch == "\r":
            if idx + 1 < n and text[idx + 1] == "\n":
                seen_crlf = True
                idx += 2
            else:
                seen_cr = True
                idx += 1
        elif ch == "\n":
            seen_lf = True
            idx += 1
        else:
            idx += 1
    kinds = int(seen_lf) + int(seen_crlf) + int(seen_cr)
    if kinds == 0:
        return "none"
    if kinds > 1:
        return "mixed"
    if seen_crlf:
        return "crlf"
    if seen_lf:
        return "lf"
    return "cr"


def safe_read_text(
    path: str | os.PathLike[str],
    allowed_roots: Sequence[str | os.PathLike[str]] = (),
    *,
    max_bytes: int = _DEFAULT_MAX_SOURCE_BYTES,
) -> str:
    """Read a UTF-8 text file after enforcing path containment, denylist, and size limits.

    Preserves tolerant ``errors="replace"`` decoding for existing non-diagnostic callers.
    """
    resolved = assert_path_allowed(path, allowed_roots)
    raw, _ = _read_regular_bytes(resolved, max_bytes=max_bytes, verify_identity=False)
    return raw.decode("utf-8", errors="replace")

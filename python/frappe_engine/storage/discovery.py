"""Bounded workspace file discovery with (dev, ino, mtime_ns, size_bytes) stat fast-path (C05)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
import os
import pathlib

from ..security import (
    FileTooLargeError,
    SensitivePathError,
    SourceIdentityChangedError,
    is_denylisted_path,
    read_authorized_bytes,
)

MAX_INDEXED_FILE_BYTES = 2_000_000


class SkipDirName(StrEnum):
    """Directories skipped during bounded app discovery."""

    GIT = ".git"
    HG = ".hg"
    SVN = ".svn"
    NODE_MODULES = "node_modules"
    PYCACHE = "__pycache__"
    VENV = ".venv"
    VENV_PLAIN = "venv"
    DIST = "dist"
    BUILD = "build"
    MYPY_CACHE = ".mypy_cache"
    PYTEST_CACHE = ".pytest_cache"
    RUFF_CACHE = ".ruff_cache"
    EGG_INFO = ".eggs"
    LOCALE = "locale"


class IndexedFileKind(StrEnum):
    """Classified file kinds produced by bounded app discovery."""

    DOCTYPE_JSON = "doctype_json"
    CUSTOMIZATION_JSON = "customization_json"
    REPORT_JSON = "report_json"
    JSON = "json"
    HOOKS_PY = "hooks_py"
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    PATCHES_TXT = "patches_txt"
    MODULES_TXT = "modules_txt"


class FileChangeKind(StrEnum):
    """Change classification produced by the warm-start stat fast-path diff."""

    ADDED = "added"
    MODIFIED = "modified"
    UNCHANGED = "unchanged"
    DELETED = "deleted"


_SKIP_DIRS = frozenset(SkipDirName)
METADATA_FILE_KINDS = frozenset(
    {
        IndexedFileKind.DOCTYPE_JSON,
        IndexedFileKind.REPORT_JSON,
        IndexedFileKind.CUSTOMIZATION_JSON,
        IndexedFileKind.HOOKS_PY,
        IndexedFileKind.PATCHES_TXT,
        IndexedFileKind.MODULES_TXT,
    }
)


@dataclass(frozen=True, slots=True)
class DiscoveredFileStat:
    """Stat-only file entry captured during directory discovery (zero content read)."""

    file_path: str
    app_id: str
    rel_path: str
    kind: IndexedFileKind
    dev: int | None
    ino: int | None
    mtime_ns: int
    size_bytes: int


@dataclass(frozen=True, slots=True)
class DiscoveryDiff:
    """Result of comparing discovered file stats against SQLite's cached stat map."""

    added: tuple[DiscoveredFileStat, ...]
    modified: tuple[DiscoveredFileStat, ...]
    unchanged: tuple[DiscoveredFileStat, ...]
    deleted: tuple[str, ...]
    hashed_count: int
    stat_fast_path_hits: int


def _classify_file(rel_posix: str, name: str) -> IndexedFileKind | None:
    if is_denylisted_path(rel_posix):
        return None
    if name == "patches.txt":
        return IndexedFileKind.PATCHES_TXT
    if name == "modules.txt":
        return IndexedFileKind.MODULES_TXT
    if name == "hooks.py":
        return IndexedFileKind.HOOKS_PY
    if name.endswith(".py"):
        return IndexedFileKind.PYTHON
    if name.endswith(".js"):
        return IndexedFileKind.JAVASCRIPT
    if name.endswith(".json"):
        parts = rel_posix.split("/")
        if "doctype" in parts:
            stem = name[:-5]
            if len(parts) >= 2 and parts[-2] == stem:
                return IndexedFileKind.DOCTYPE_JSON
        if "custom" in parts or "fixtures" in parts:
            return IndexedFileKind.CUSTOMIZATION_JSON
        if "report" in parts:
            return IndexedFileKind.REPORT_JSON
        return IndexedFileKind.JSON
    return None


def scan_app_directory(
    app_id: str,
    app_root: str | os.PathLike[str],
    *,
    max_file_bytes: int = MAX_INDEXED_FILE_BYTES,
) -> list[DiscoveredFileStat]:
    """Walk *app_root* with bounded ``os.scandir`` stat-only traversal (rejecting symlink escapes)."""
    root_path = pathlib.Path(app_root).resolve()
    if not root_path.is_dir():
        return []
    root_str = str(root_path)
    results: list[DiscoveredFileStat] = []

    def _walk(dir_path: str, rel_prefix: str) -> None:
        try:
            with os.scandir(dir_path) as it:
                entries = sorted(it, key=lambda e: e.name)
        except OSError:
            return
        subdirs: list[tuple[str, str]] = []
        for entry in entries:
            name = entry.name
            try:
                if entry.is_symlink():
                    continue
                if entry.is_dir(follow_symlinks=False):
                    if name in _SKIP_DIRS or name.endswith(".egg-info"):
                        continue
                    rel_sub = f"{rel_prefix}/{name}" if rel_prefix else name
                    subdirs.append((entry.path, rel_sub))
                    continue
                if is_denylisted_path(entry.path):
                    continue
                rel_posix = f"{rel_prefix}/{name}" if rel_prefix else name
                kind = _classify_file(rel_posix, name)
                if kind is None:
                    continue
                st = entry.stat(follow_symlinks=False)
            except OSError:
                continue
            if st.st_size > max_file_bytes:
                continue
            results.append(
                DiscoveredFileStat(
                    file_path=os.path.normpath(entry.path),
                    app_id=app_id,
                    rel_path=rel_posix,
                    kind=kind,
                    dev=int(st.st_dev) if hasattr(st, "st_dev") else None,
                    ino=int(st.st_ino) if hasattr(st, "st_ino") else None,
                    mtime_ns=int(st.st_mtime_ns),
                    size_bytes=int(st.st_size),
                )
            )
        for sub_path, sub_rel in subdirs:
            _walk(sub_path, sub_rel)

    _walk(root_str, "")
    return results


def diff_discovered_files(
    discovered: Sequence[DiscoveredFileStat],
    cached_stats: Mapping[str, tuple[int | None, int | None, int, int, str]],
    *,
    force_hash: bool = False,
    allowed_roots: Sequence[str | os.PathLike[str]] | None = None,
) -> DiscoveryDiff:
    """Diff discovered files against SQLite's ``get_file_stat_map()`` using the stat fast-path.

    Checks ``(dev, ino, mtime_ns, size_bytes)`` first and computes SHA-256 ONLY
    when the stat tuple differs or ``force_hash=True`` (SLA-1 warm start).
    """
    added: list[DiscoveredFileStat] = []
    modified: list[DiscoveredFileStat] = []
    unchanged: list[DiscoveredFileStat] = []
    seen_paths: set[str] = set()
    hashed_count = 0
    stat_fast_path_hits = 0

    for item in discovered:
        seen_paths.add(item.file_path)
        prev = cached_stats.get(item.file_path)
        if prev is None:
            added.append(item)
            continue

        prev_dev, prev_ino, prev_mtime_ns, prev_size, prev_digest = prev
        stat_matches = (
            not force_hash
            and prev_dev == item.dev
            and prev_ino == item.ino
            and prev_mtime_ns == item.mtime_ns
            and prev_size == item.size_bytes
        )
        if stat_matches:
            stat_fast_path_hits += 1
            unchanged.append(item)
            continue

        # Stat mismatch or explicit reindex: verify content digest via guarded read.
        roots = allowed_roots if allowed_roots else (os.path.dirname(item.file_path),)
        try:
            auth = read_authorized_bytes(
                item.file_path,
                roots,
                max_bytes=MAX_INDEXED_FILE_BYTES,
            )
        except (SensitivePathError, FileTooLargeError):
            continue
        except (OSError, SourceIdentityChangedError):
            modified.append(item)
            continue
        hashed_count += 1
        if auth.byte_digest == prev_digest:
            unchanged.append(item)
        else:
            modified.append(item)

    deleted = tuple(sorted(p for p in cached_stats if p not in seen_paths))
    return DiscoveryDiff(
        added=tuple(added),
        modified=tuple(modified),
        unchanged=tuple(unchanged),
        deleted=deleted,
        hashed_count=hashed_count,
        stat_fast_path_hits=stat_fast_path_hits,
    )


def partition_discovery_phases(
    discovered: Sequence[DiscoveredFileStat],
) -> tuple[tuple[DiscoveredFileStat, ...], tuple[DiscoveredFileStat, ...]]:
    """Split discovered files into ``(metadata_phase, source_phase)`` for progressive indexing.

    Phase 1 (metadata_phase) contains DocTypes, Reports, Customizations, ``hooks.py``,
    and ``patches.txt`` so user-visible Explorer, Inspector, and DocType/Report
    completions become ready in sub-second time before Phase 2 indexes general
    Python/JS/JSON sources in the background.
    """
    meta: list[DiscoveredFileStat] = []
    source: list[DiscoveredFileStat] = []
    for item in discovered:
        if item.kind in METADATA_FILE_KINDS:
            meta.append(item)
        else:
            source.append(item)
    return tuple(meta), tuple(source)

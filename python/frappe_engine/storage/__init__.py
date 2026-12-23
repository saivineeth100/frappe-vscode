"""Lean normalized SQLite v7 + FTS5 storage layer (component C05)."""

from .cache_store import (
    DEFAULT_MAX_SLOT_BYTES,
    DEFAULT_MAX_TOTAL_BYTES,
    DiagnosticCacheStore,
)
from .discovery import (
    DiscoveredFileStat,
    DiscoveryDiff,
    FileChangeKind,
    IndexedFileKind,
    diff_discovered_files,
    scan_app_directory,
)
from .invalidation import SqliteDependencyStore
from .sqlite_store import (
    SCHEMA_VERSION,
    AppRow,
    CustomizationRow,
    DocTypeRow,
    EntitySearchKind,
    FieldRow,
    FileContribution,
    FileRow,
    HookRow,
    IncompatibleSchemaError,
    MetaKey,
    ParseStatus,
    PatchRow,
    ReferenceRow,
    SqliteStore,
    SymbolRow,
)

__all__ = [
    "SCHEMA_VERSION",
    "DEFAULT_MAX_SLOT_BYTES",
    "DEFAULT_MAX_TOTAL_BYTES",
    "AppRow",
    "CustomizationRow",
    "DiagnosticCacheStore",
    "DiscoveredFileStat",
    "DiscoveryDiff",
    "DocTypeRow",
    "EntitySearchKind",
    "FieldRow",
    "FileChangeKind",
    "FileContribution",
    "FileRow",
    "HookRow",
    "IncompatibleSchemaError",
    "IndexedFileKind",
    "MetaKey",
    "ParseStatus",
    "PatchRow",
    "ReferenceRow",
    "SqliteDependencyStore",
    "SqliteStore",
    "SymbolRow",
    "diff_discovered_files",
    "scan_app_directory",
]

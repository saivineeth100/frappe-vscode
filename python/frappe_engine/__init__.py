"""Headless Frappe domain engine (zero LSP/VS Code/frappe runtime dependencies)."""

from .bench_graph import CacheStore, FrappeEngine, discover_bench
from .models import (
    CACHE_SCHEMA_VERSION,
    AppInfo,
    BenchDiscovery,
    BenchSnapshot,
    DocTypeField,
    DocTypeSchema,
    LiveBuffer,
    ModuleInfo,
    ReportInfo,
    scrub,
)
from .security import (
    FileTooLargeError,
    SensitivePathError,
    assert_path_allowed,
    is_sensitive_path,
    normalize_path,
    safe_read_text,
)

__all__ = [
    "CACHE_SCHEMA_VERSION",
    "AppInfo",
    "BenchDiscovery",
    "BenchSnapshot",
    "CacheStore",
    "DocTypeField",
    "DocTypeSchema",
    "FileTooLargeError",
    "FrappeEngine",
    "LiveBuffer",
    "ModuleInfo",
    "ReportInfo",
    "SensitivePathError",
    "assert_path_allowed",
    "discover_bench",
    "is_sensitive_path",
    "normalize_path",
    "safe_read_text",
    "scrub",
]

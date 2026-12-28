"""Lean normalized SQLite v7 + FTS5 workspace index store (component C05).

Owns the single per-bench SQLite WAL database (~11 normalized tables + FTS5
``search_fts`` virtual table), a serialized writer connection, a bounded pool
of short-lived read connections (max 4 readers, ``BEGIN DEFERRED`` + immediate
``ROLLBACK``), and safe schema migration (rebuilding only positively identified
obsolete extension schemas ``< 7`` while refusing unknown or future schemas).
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from enum import StrEnum
import os
import pathlib
import queue
import re
import sqlite3
import threading
from typing import Any

SCHEMA_VERSION = 8
OWNER_TAG_VALUE = "frappe-vscode"
DEFAULT_MAX_READERS = 4
_FTS_TOKEN_RE = re.compile(r"[A-Za-z0-9_]+")


class IncompatibleSchemaError(RuntimeError):
    """Raised when an existing SQLite DB has an unknown or future schema version."""


class MetaKey(StrEnum):
    """Closed keys stored in the ``meta`` table."""

    OWNER_TAG = "owner_tag"
    SCHEMA_VERSION = "schema_version"
    PARSER_VERSION = "parser_version"
    REGISTRY_VERSION = "registry_version"
    STORE_EPOCH = "store_epoch"
    INDEX_SEQ = "index_seq"
    COVERAGE_STATE = "coverage_state"
    DIAGNOSTICS_TOTAL_BYTES = "diagnostics_total_bytes"
    DIAGNOSTICS_NEXT_WRITE_SEQ = "diagnostics_next_write_seq"
    DIAGNOSTICS_INDEX_EPOCH = "diagnostics_index_epoch"
    DIAGNOSTICS_INDEX_REVISION = "diagnostics_index_revision"


class EntitySearchKind(StrEnum):
    """Closed entity kinds indexed in ``search_fts``."""

    DOCTYPE = "doctype"
    FIELD = "field"
    SYMBOL = "symbol"
    ENDPOINT = "endpoint"
    HOOK = "hook"
    REPORT = "report"
    COMMAND = "command"


class ParseStatus(StrEnum):
    """Parse disposition persisted on each indexed ``files`` row."""

    OK = "ok"
    PARTIAL = "partial"
    ERROR = "error"
    SKIPPED = "skipped"


# ---------------------------------------------------------------------------
# Normalized immutable row dataclasses
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class AppRow:
    app_id: str
    name: str
    root_path: str
    kind: str
    version: str | None
    discovered_order: int


@dataclass(frozen=True, slots=True)
class FileRow:
    file_path: str
    app_id: str
    kind: str
    rel_path: str
    dev: int | None
    ino: int | None
    mtime_ns: int
    size_bytes: int
    content_digest: str
    parse_status: ParseStatus = ParseStatus.OK


@dataclass(frozen=True, slots=True)
class DocTypeRow:
    file_path: str
    doctype_name: str
    app_id: str
    module: str
    issingle: bool
    istable: bool
    is_submittable: bool
    is_virtual: bool
    payload_json: str


@dataclass(frozen=True, slots=True)
class FieldRow:
    file_path: str
    doctype_name: str
    field_ordinal: int
    fieldname: str
    fieldtype: str
    label: str
    options: str | None
    reqd: bool
    fetch_from: str | None
    meta_json: str = "{}"


@dataclass(frozen=True, slots=True)
class CustomizationRow:
    file_path: str
    ordinal: int
    target_doctype: str
    record_role: str
    fieldname: str | None
    property: str | None
    value_json: str | None


@dataclass(frozen=True, slots=True)
class SymbolRow:
    file_path: str
    ordinal: int
    module_name: str
    dotted_path: str
    qualname: str
    owner_class: str | None
    kind: str
    line: int
    end_line: int
    signature: str | None
    is_whitelisted: bool
    allow_guest: bool
    meta_json: str = "{}"


@dataclass(frozen=True, slots=True)
class HookRow:
    file_path: str
    ordinal: int
    hook_name: str
    doctype_key: str | None
    event_name: str | None
    target_path: str
    target_kind: str
    line: int
    is_opaque: bool = False


@dataclass(frozen=True, slots=True)
class PatchRow:
    file_path: str
    ordinal: int
    app_id: str
    phase: str
    execution_key: str
    module_identity: str | None
    line: int
    is_inline: bool = False


@dataclass(frozen=True, slots=True)
class ReferenceRow:
    file_path: str
    ordinal: int
    source_entity: str
    target_kind: str
    target_key: str
    role: str
    certainty: str
    span_start: int = 0
    span_end: int = 0
    line: int = 1
    col: int = 0


@dataclass(frozen=True, slots=True)
class CommandRow:
    file_path: str
    ordinal: int
    app_id: str
    origin: str
    command_name: str
    command_path: str
    kind: str
    func_name: str
    parent_group: str | None
    is_exported: bool
    uses_site_context: bool
    help_text: str | None
    line: int
    end_line: int
    params_json: str = "[]"


@dataclass(frozen=True, slots=True)
class ModuleRow:
    file_path: str
    ordinal: int
    app_id: str
    module_name: str
    module_slug: str
    source_kind: str
    label: str | None = None
    icon: str | None = None
    color: str | None = None
    link: str | None = None
    description: str | None = None
    line: int = 1


@dataclass(frozen=True, slots=True)
class ReportRow:
    file_path: str
    report_name: str
    app_id: str
    module: str
    report_type: str | None
    ref_doctype: str | None
    is_standard: bool
    payload_json: str = "{}"


@dataclass(frozen=True, slots=True)
class FileContribution:
    """Atomic per-file bundle of normalized rows committed in one transaction."""

    file: FileRow
    doctypes: tuple[DocTypeRow, ...] = ()
    fields: tuple[FieldRow, ...] = ()
    customizations: tuple[CustomizationRow, ...] = ()
    symbols: tuple[SymbolRow, ...] = ()
    hooks: tuple[HookRow, ...] = ()
    patches: tuple[PatchRow, ...] = ()
    references: tuple[ReferenceRow, ...] = ()
    reports: tuple[ReportRow, ...] = ()
    commands: tuple[CommandRow, ...] = ()
    modules: tuple[ModuleRow, ...] = ()


# ---------------------------------------------------------------------------
# Schema DDL (11 normalized tables + FTS5 virtual table)
# ---------------------------------------------------------------------------

_DDL_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS meta (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS apps (
        app_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        root_path TEXT NOT NULL UNIQUE,
        kind TEXT NOT NULL,
        version TEXT,
        discovered_order INTEGER NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS files (
        file_path TEXT PRIMARY KEY,
        app_id TEXT NOT NULL,
        kind TEXT NOT NULL,
        rel_path TEXT NOT NULL,
        dev INTEGER,
        ino INTEGER,
        mtime_ns INTEGER NOT NULL,
        size_bytes INTEGER NOT NULL,
        content_digest TEXT NOT NULL,
        parse_status TEXT NOT NULL,
        payload_json TEXT,
        diagnostics_json TEXT,
        diagnostics_size INTEGER NOT NULL DEFAULT 0,
        diagnostics_write_seq INTEGER
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS doctypes (
        file_path TEXT NOT NULL,
        doctype_name TEXT NOT NULL,
        app_id TEXT NOT NULL,
        module TEXT NOT NULL,
        issingle INTEGER NOT NULL DEFAULT 0,
        istable INTEGER NOT NULL DEFAULT 0,
        is_submittable INTEGER NOT NULL DEFAULT 0,
        is_virtual INTEGER NOT NULL DEFAULT 0,
        payload_json TEXT NOT NULL,
        PRIMARY KEY (file_path, doctype_name)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS fields (
        file_path TEXT NOT NULL,
        doctype_name TEXT NOT NULL,
        field_ordinal INTEGER NOT NULL,
        fieldname TEXT NOT NULL,
        fieldtype TEXT NOT NULL,
        label TEXT NOT NULL DEFAULT '',
        options TEXT,
        reqd INTEGER NOT NULL DEFAULT 0,
        fetch_from TEXT,
        meta_json TEXT NOT NULL DEFAULT '{}',
        PRIMARY KEY (file_path, doctype_name, field_ordinal)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS customizations (
        file_path TEXT NOT NULL,
        ordinal INTEGER NOT NULL,
        target_doctype TEXT NOT NULL,
        record_role TEXT NOT NULL,
        fieldname TEXT,
        property TEXT,
        value_json TEXT,
        PRIMARY KEY (file_path, ordinal)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS symbols (
        file_path TEXT NOT NULL,
        ordinal INTEGER NOT NULL,
        module_name TEXT NOT NULL,
        dotted_path TEXT NOT NULL,
        qualname TEXT NOT NULL,
        owner_class TEXT,
        kind TEXT NOT NULL,
        line INTEGER NOT NULL,
        end_line INTEGER NOT NULL,
        signature TEXT,
        is_whitelisted INTEGER NOT NULL DEFAULT 0,
        allow_guest INTEGER NOT NULL DEFAULT 0,
        meta_json TEXT NOT NULL DEFAULT '{}',
        PRIMARY KEY (file_path, ordinal)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS hooks (
        file_path TEXT NOT NULL,
        ordinal INTEGER NOT NULL,
        hook_name TEXT NOT NULL,
        doctype_key TEXT,
        event_name TEXT,
        target_path TEXT NOT NULL,
        target_kind TEXT NOT NULL,
        line INTEGER NOT NULL,
        is_opaque INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (file_path, ordinal)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS patches (
        file_path TEXT NOT NULL,
        ordinal INTEGER NOT NULL,
        app_id TEXT NOT NULL,
        phase TEXT NOT NULL,
        execution_key TEXT NOT NULL,
        module_identity TEXT,
        line INTEGER NOT NULL,
        is_inline INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (file_path, ordinal)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS references_and_relations (
        file_path TEXT NOT NULL,
        ordinal INTEGER NOT NULL,
        source_entity TEXT NOT NULL,
        target_kind TEXT NOT NULL,
        target_key TEXT NOT NULL,
        role TEXT NOT NULL,
        certainty TEXT NOT NULL,
        span_start INTEGER NOT NULL DEFAULT 0,
        span_end INTEGER NOT NULL DEFAULT 0,
        line INTEGER NOT NULL DEFAULT 1,
        col INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (file_path, ordinal)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS commands (
        file_path TEXT NOT NULL,
        ordinal INTEGER NOT NULL,
        app_id TEXT NOT NULL,
        origin TEXT NOT NULL DEFAULT 'custom',
        command_name TEXT NOT NULL,
        command_path TEXT NOT NULL,
        kind TEXT NOT NULL,
        func_name TEXT NOT NULL,
        parent_group TEXT,
        is_exported INTEGER NOT NULL DEFAULT 0,
        uses_site_context INTEGER NOT NULL DEFAULT 0,
        help_text TEXT,
        line INTEGER NOT NULL,
        end_line INTEGER NOT NULL,
        params_json TEXT NOT NULL DEFAULT '[]',
        PRIMARY KEY (file_path, ordinal)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS modules (
        file_path TEXT NOT NULL,
        ordinal INTEGER NOT NULL,
        app_id TEXT NOT NULL,
        module_name TEXT NOT NULL,
        module_slug TEXT NOT NULL,
        source_kind TEXT NOT NULL,
        label TEXT,
        icon TEXT,
        color TEXT,
        link TEXT,
        description TEXT,
        line INTEGER NOT NULL DEFAULT 1,
        PRIMARY KEY (file_path, ordinal)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS dependencies (
        observer_path TEXT NOT NULL,
        dep_kind TEXT NOT NULL,
        dep_key TEXT NOT NULL,
        dep_partition TEXT NOT NULL DEFAULT '',
        dep_signature TEXT,
        PRIMARY KEY (observer_path, dep_kind, dep_key, dep_partition)
    )
    """,
    """
    CREATE VIRTUAL TABLE IF NOT EXISTS search_fts USING fts5(
        entity_kind UNINDEXED,
        entity_key,
        display_name,
        secondary_text,
        file_path UNINDEXED,
        app_id UNINDEXED,
        tokenize='unicode61'
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS reports (
        file_path TEXT NOT NULL,
        report_name TEXT NOT NULL,
        app_id TEXT NOT NULL,
        module TEXT NOT NULL,
        report_type TEXT,
        ref_doctype TEXT,
        is_standard INTEGER NOT NULL DEFAULT 0,
        payload_json TEXT NOT NULL DEFAULT '{}',
        PRIMARY KEY (file_path, report_name)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS search_fts_map (
        file_path TEXT NOT NULL,
        fts_rowid INTEGER NOT NULL,
        PRIMARY KEY (file_path, fts_rowid)
    ) WITHOUT ROWID
    """,
    "CREATE INDEX IF NOT EXISTS idx_files_app ON files(app_id, kind)",
    "CREATE INDEX IF NOT EXISTS idx_files_diag_seq ON files(diagnostics_write_seq, file_path)",
    "CREATE INDEX IF NOT EXISTS idx_doctypes_name ON doctypes(doctype_name COLLATE NOCASE)",
    "CREATE INDEX IF NOT EXISTS idx_reports_name ON reports(report_name COLLATE NOCASE)",
    "CREATE INDEX IF NOT EXISTS idx_fields_dt_name ON fields(doctype_name, fieldname)",
    "CREATE INDEX IF NOT EXISTS idx_custom_target ON customizations(target_doctype, record_role)",
    "CREATE INDEX IF NOT EXISTS idx_symbols_dotted ON symbols(dotted_path)",
    "CREATE INDEX IF NOT EXISTS idx_symbols_module ON symbols(module_name)",
    "CREATE INDEX IF NOT EXISTS idx_symbols_wl ON symbols(is_whitelisted, dotted_path)",
    "CREATE INDEX IF NOT EXISTS idx_hooks_name ON hooks(hook_name, doctype_key)",
    "CREATE INDEX IF NOT EXISTS idx_patches_app ON patches(app_id, phase)",
    "CREATE INDEX IF NOT EXISTS idx_refs_target ON references_and_relations(target_kind, target_key)",
    "CREATE INDEX IF NOT EXISTS idx_refs_target_role ON references_and_relations(target_kind, target_key, role)",
    "CREATE INDEX IF NOT EXISTS idx_refs_source ON references_and_relations(source_entity)",
    "CREATE INDEX IF NOT EXISTS idx_commands_name ON commands(command_name COLLATE NOCASE)",
    "CREATE INDEX IF NOT EXISTS idx_commands_app ON commands(app_id, command_name)",
    "CREATE INDEX IF NOT EXISTS idx_modules_app ON modules(app_id, module_slug)",
    "CREATE INDEX IF NOT EXISTS idx_modules_name ON modules(module_name COLLATE NOCASE)",
    "CREATE INDEX IF NOT EXISTS idx_deps_reverse ON dependencies(dep_kind, dep_key)",
)

_CHILD_TABLES: tuple[str, ...] = (
    "doctypes",
    "reports",
    "fields",
    "customizations",
    "symbols",
    "hooks",
    "patches",
    "references_and_relations",
    "commands",
    "modules",
)


def _configure_connection(conn: sqlite3.Connection, *, read_only: bool) -> None:
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA cache_size = -8192")
    conn.execute("PRAGMA temp_store = MEMORY")
    conn.execute("PRAGMA busy_timeout = 5000")
    if read_only:
        conn.execute("PRAGMA query_only = ON")
    else:
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = NORMAL")


def _format_fts_query(raw_query: str) -> str:
    tokens = _FTS_TOKEN_RE.findall(raw_query.strip())
    if not tokens:
        return ""
    return " AND ".join(f'"{tok}"*' for tok in tokens)


class SqliteStore:
    """Thread-safe normalized SQLite v7 + FTS5 index store with bounded read pool."""

    def __init__(
        self,
        db_path: str | os.PathLike[str],
        *,
        max_readers: int = DEFAULT_MAX_READERS,
        parser_version: str = "1",
        registry_version: str = "16",
    ) -> None:
        self._db_path = pathlib.Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._max_readers = max(1, max_readers)
        self._write_lock = threading.RLock()
        self._closed = False

        # Open writer connection with explicit transaction control (isolation_level=None).
        self._writer = sqlite3.connect(
            str(self._db_path),
            isolation_level=None,
            check_same_thread=False,
        )
        try:
            _configure_connection(self._writer, read_only=False)
            self._init_or_migrate_schema(parser_version=parser_version, registry_version=registry_version)
        except Exception:
            self._writer.close()
            raise

        self._reader_pool: queue.LifoQueue[sqlite3.Connection] = queue.LifoQueue(maxsize=self._max_readers)
        self._all_readers: list[sqlite3.Connection] = []
        self._pool_lock = threading.Lock()

    @property
    def db_path(self) -> pathlib.Path:
        return self._db_path

    @property
    def write_lock(self) -> threading.RLock:
        return self._write_lock

    @property
    def schema_version(self) -> int:
        val = self.get_meta(MetaKey.SCHEMA_VERSION)
        return int(val) if val is not None else 0

    def _init_or_migrate_schema(self, *, parser_version: str, registry_version: str) -> None:
        """Create v7 schema, safely rebuild positively identified < 7 schemas, or refuse unknown."""
        tables = {
            row[0]
            for row in self._writer.execute(
                "SELECT name FROM sqlite_master WHERE type IN ('table', 'view')"
            ).fetchall()
        }
        non_internal = {t for t in tables if not t.startswith("sqlite_")}

        if not non_internal:
            self._create_fresh_schema(parser_version=parser_version, registry_version=registry_version)
            return

        if "meta" not in non_internal:
            raise IncompatibleSchemaError(
                f"Refusing to overwrite unrecognized SQLite database at {self._db_path} (missing meta table)"
            )

        meta_rows = dict(self._writer.execute("SELECT key, value FROM meta").fetchall())
        raw_ver = meta_rows.get(MetaKey.SCHEMA_VERSION.value)
        if raw_ver is None:
            raise IncompatibleSchemaError(
                f"Refusing to modify SQLite database at {self._db_path} without schema_version"
            )
        try:
            existing_ver = int(raw_ver)
        except ValueError as exc:
            raise IncompatibleSchemaError(
                f"Invalid schema_version {raw_ver!r} in {self._db_path}"
            ) from exc

        if existing_ver == SCHEMA_VERSION:
            # Ensure all tables/indexes exist cleanly (idempotent).
            if meta_rows.get(MetaKey.OWNER_TAG.value) not in (None, OWNER_TAG_VALUE):
                raise IncompatibleSchemaError(
                    f"Database at {self._db_path} belongs to another owner: {meta_rows.get(MetaKey.OWNER_TAG.value)!r}"
                )
            with self.write_transaction() as conn:
                for ddl in _DDL_STATEMENTS:
                    conn.execute(ddl)
            return

        if existing_ver > SCHEMA_VERSION:
            raise IncompatibleSchemaError(
                f"Database schema_version={existing_ver} is newer than supported v{SCHEMA_VERSION}; refusing destructive migration"
            )

        # Positively identified obsolete extension schema (< 7): drop old tables and rebuild v7.
        with self.write_transaction() as conn:
            # Drop virtual tables first so shadow tables clean up cleanly.
            for tbl in sorted(non_internal):
                conn.execute(f'DROP TABLE IF EXISTS "{tbl}"')
        self._create_fresh_schema(parser_version=parser_version, registry_version=registry_version)

    def _create_fresh_schema(self, *, parser_version: str, registry_version: str) -> None:
        with self.write_transaction() as conn:
            for ddl in _DDL_STATEMENTS:
                conn.execute(ddl)
            defaults = (
                (MetaKey.OWNER_TAG.value, OWNER_TAG_VALUE),
                (MetaKey.SCHEMA_VERSION.value, str(SCHEMA_VERSION)),
                (MetaKey.PARSER_VERSION.value, parser_version),
                (MetaKey.REGISTRY_VERSION.value, registry_version),
                (MetaKey.STORE_EPOCH.value, "1"),
                (MetaKey.INDEX_SEQ.value, "0"),
                (MetaKey.COVERAGE_STATE.value, "empty"),
                (MetaKey.DIAGNOSTICS_TOTAL_BYTES.value, "0"),
                (MetaKey.DIAGNOSTICS_NEXT_WRITE_SEQ.value, "1"),
                (MetaKey.DIAGNOSTICS_INDEX_EPOCH.value, "1"),
                (MetaKey.DIAGNOSTICS_INDEX_REVISION.value, "0"),
            )
            conn.executemany(
                "INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", defaults
            )

    def _acquire_reader(self) -> sqlite3.Connection:
        try:
            return self._reader_pool.get_nowait()
        except queue.Empty:
            with self._pool_lock:
                if len(self._all_readers) < self._max_readers:
                    conn = sqlite3.connect(
                        str(self._db_path),
                        isolation_level=None,
                        check_same_thread=False,
                    )
                    _configure_connection(conn, read_only=True)
                    self._all_readers.append(conn)
                    return conn
            return self._reader_pool.get()

    @contextmanager
    def read_transaction(self) -> Iterator[sqlite3.Connection]:
        """Acquire a pooled reader for a short-lived ``BEGIN DEFERRED`` transaction."""
        if self._closed:
            raise RuntimeError("SqliteStore is closed")
        conn = self._acquire_reader()
        try:
            conn.execute("BEGIN DEFERRED")
            try:
                yield conn
            finally:
                if conn.in_transaction:
                    conn.execute("ROLLBACK")
        finally:
            if not self._closed:
                self._reader_pool.put(conn)

    @contextmanager
    def write_transaction(self) -> Iterator[sqlite3.Connection]:
        """Serialize writers and execute an atomic ``BEGIN IMMEDIATE`` transaction."""
        if self._closed:
            raise RuntimeError("SqliteStore is closed")
        with self._write_lock:
            self._writer.execute("BEGIN IMMEDIATE")
            try:
                yield self._writer
                if self._writer.in_transaction:
                    self._writer.execute("COMMIT")
            except Exception:
                if self._writer.in_transaction:
                    self._writer.execute("ROLLBACK")
                raise

    # -----------------------------------------------------------------------
    # Metadata helpers
    # -----------------------------------------------------------------------

    def get_meta(self, key: MetaKey | str) -> str | None:
        k = key.value if isinstance(key, MetaKey) else key
        with self.read_transaction() as conn:
            row = conn.execute("SELECT value FROM meta WHERE key = ?", (k,)).fetchone()
            return str(row[0]) if row is not None else None

    def set_meta(self, key: MetaKey | str, value: str) -> None:
        k = key.value if isinstance(key, MetaKey) else key
        with self.write_transaction() as conn:
            conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (k, value))

    def _bump_index_revision(self, conn: sqlite3.Connection) -> tuple[int, int]:
        row = conn.execute(
            "SELECT key, value FROM meta WHERE key IN (?, ?)",
            (MetaKey.INDEX_SEQ.value, MetaKey.DIAGNOSTICS_INDEX_REVISION.value),
        ).fetchall()
        vals = {r[0]: int(r[1]) for r in row}
        new_seq = vals.get(MetaKey.INDEX_SEQ.value, 0) + 1
        new_rev = vals.get(MetaKey.DIAGNOSTICS_INDEX_REVISION.value, 0) + 1
        conn.executemany(
            "INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
            (
                (MetaKey.INDEX_SEQ.value, str(new_seq)),
                (MetaKey.DIAGNOSTICS_INDEX_REVISION.value, str(new_rev)),
            ),
        )
        return new_seq, new_rev

    # -----------------------------------------------------------------------
    # Atomic upserts & deletes
    # -----------------------------------------------------------------------

    def upsert_app(self, app: AppRow) -> None:
        with self.write_transaction() as conn:
            conn.execute(
                """
                INSERT INTO apps (app_id, name, root_path, kind, version, discovered_order)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(app_id) DO UPDATE SET
                    name = excluded.name,
                    root_path = excluded.root_path,
                    kind = excluded.kind,
                    version = excluded.version,
                    discovered_order = excluded.discovered_order
                """,
                (app.app_id, app.name, app.root_path, app.kind, app.version, app.discovered_order),
            )

    def list_apps(self) -> tuple[AppRow, ...]:
        with self.read_transaction() as conn:
            rows = conn.execute(
                "SELECT app_id, name, root_path, kind, version, discovered_order "
                "FROM apps ORDER BY discovered_order ASC, app_id ASC"
            ).fetchall()
        return tuple(
            AppRow(
                app_id=r["app_id"],
                name=r["name"],
                root_path=r["root_path"],
                kind=r["kind"],
                version=r["version"],
                discovered_order=r["discovered_order"],
            )
            for r in rows
        )

    def _delete_file_children(self, conn: sqlite3.Connection, file_path: str) -> None:
        for tbl in _CHILD_TABLES:
            conn.execute(f"DELETE FROM {tbl} WHERE file_path = ?", (file_path,))
        conn.execute(
            "DELETE FROM search_fts WHERE rowid IN (SELECT fts_rowid FROM search_fts_map WHERE file_path = ?)",
            (file_path,),
        )
        conn.execute("DELETE FROM search_fts_map WHERE file_path = ?", (file_path,))

    def upsert_file_contribution(self, contrib: FileContribution) -> None:
        """Atomically replace one file's metadata, normalized rows, and FTS5 entries."""
        self.upsert_file_contributions_batch((contrib,))

    def upsert_file_contributions_batch(
        self,
        contribs: Sequence[FileContribution],
        *,
        conn: sqlite3.Connection | None = None,
    ) -> None:
        """Atomically upsert a batch of file contributions using bulk ``executemany`` per table."""
        if not contribs:
            return
        from contextlib import nullcontext  # pylint: disable=import-outside-toplevel

        tx_ctx = nullcontext(conn) if conn is not None else self.write_transaction()
        with tx_ctx as conn:
            # 1. Check which file paths already exist in one chunked query.
            existing_map: dict[str, tuple[str, int]] = {}
            paths = [c.file.file_path for c in contribs]
            for i in range(0, len(paths), 500):
                chunk = paths[i : i + 500]
                placeholders = ",".join("?" for _ in chunk)
                for row in conn.execute(
                    f"SELECT file_path, content_digest, diagnostics_size FROM files WHERE file_path IN ({placeholders})",
                    chunk,
                ).fetchall():
                    existing_map[str(row["file_path"])] = (
                        str(row["content_digest"]),
                        int(row["diagnostics_size"] or 0),
                    )

            diag_bytes_delta = 0
            file_rows: list[tuple[Any, ...]] = []
            dt_rows: list[tuple[Any, ...]] = []
            rep_rows: list[tuple[Any, ...]] = []
            field_rows: list[tuple[Any, ...]] = []
            cust_rows: list[tuple[Any, ...]] = []
            sym_rows: list[tuple[Any, ...]] = []
            hook_rows: list[tuple[Any, ...]] = []
            patch_rows: list[tuple[Any, ...]] = []
            ref_rows: list[tuple[Any, ...]] = []
            cmd_rows: list[tuple[Any, ...]] = []
            mod_rows: list[tuple[Any, ...]] = []
            fts_rows: list[tuple[str, str, str, str, str, str]] = []

            for contrib in contribs:
                f = contrib.file
                prev = existing_map.get(f.file_path)
                if prev is not None:
                    prev_digest, prev_diag_size = prev
                    if prev_digest != f.content_digest and prev_diag_size:
                        diag_bytes_delta += prev_diag_size
                    self._delete_file_children(conn, f.file_path)

                file_rows.append(
                    (
                        f.file_path,
                        f.app_id,
                        f.kind,
                        f.rel_path,
                        f.dev,
                        f.ino,
                        f.mtime_ns,
                        f.size_bytes,
                        f.content_digest,
                        f.parse_status.value,
                    )
                )

                for d in contrib.doctypes:
                    dt_rows.append(
                        (
                            d.file_path,
                            d.doctype_name,
                            d.app_id,
                            d.module,
                            int(d.issingle),
                            int(d.istable),
                            int(d.is_submittable),
                            int(d.is_virtual),
                            d.payload_json,
                        )
                    )
                    fts_rows.append(
                        (
                            EntitySearchKind.DOCTYPE.value,
                            d.doctype_name,
                            d.doctype_name,
                            f"{d.app_id} {d.module}",
                            f.file_path,
                            d.app_id,
                        )
                    )

                for rep in contrib.reports:
                    rep_rows.append(
                        (
                            rep.file_path,
                            rep.report_name,
                            rep.app_id,
                            rep.module,
                            rep.report_type,
                            rep.ref_doctype,
                            int(rep.is_standard),
                            rep.payload_json,
                        )
                    )
                    fts_rows.append(
                        (
                            EntitySearchKind.REPORT.value,
                            rep.report_name,
                            rep.report_name,
                            f"{rep.app_id} {rep.module} {rep.ref_doctype or ''}".strip(),
                            f.file_path,
                            rep.app_id,
                        )
                    )

                for fl in contrib.fields:
                    field_rows.append(
                        (
                            fl.file_path,
                            fl.doctype_name,
                            fl.field_ordinal,
                            fl.fieldname,
                            fl.fieldtype,
                            fl.label,
                            fl.options,
                            int(fl.reqd),
                            fl.fetch_from,
                            fl.meta_json,
                        )
                    )
                    fts_rows.append(
                        (
                            EntitySearchKind.FIELD.value,
                            f"{fl.doctype_name}.{fl.fieldname}",
                            fl.fieldname,
                            f"{fl.doctype_name} {fl.label} {fl.fieldtype}",
                            f.file_path,
                            f.app_id,
                        )
                    )

                for c in contrib.customizations:
                    cust_rows.append(
                        (
                            c.file_path,
                            c.ordinal,
                            c.target_doctype,
                            c.record_role,
                            c.fieldname,
                            c.property,
                            c.value_json,
                        )
                    )

                for s in contrib.symbols:
                    sym_rows.append(
                        (
                            s.file_path,
                            s.ordinal,
                            s.module_name,
                            s.dotted_path,
                            s.qualname,
                            s.owner_class,
                            s.kind,
                            s.line,
                            s.end_line,
                            s.signature,
                            int(s.is_whitelisted),
                            int(s.allow_guest),
                            s.meta_json,
                        )
                    )
                    fts_rows.append(
                        (
                            EntitySearchKind.SYMBOL.value,
                            s.dotted_path,
                            s.qualname,
                            f"{s.module_name} {s.kind}",
                            f.file_path,
                            f.app_id,
                        )
                    )
                    if s.is_whitelisted:
                        fts_rows.append(
                            (
                                EntitySearchKind.ENDPOINT.value,
                                s.dotted_path,
                                s.qualname,
                                s.module_name,
                                f.file_path,
                                f.app_id,
                            )
                        )

                for h in contrib.hooks:
                    hook_rows.append(
                        (
                            h.file_path,
                            h.ordinal,
                            h.hook_name,
                            h.doctype_key,
                            h.event_name,
                            h.target_path,
                            h.target_kind,
                            h.line,
                            int(h.is_opaque),
                        )
                    )
                    fts_rows.append(
                        (
                            EntitySearchKind.HOOK.value,
                            h.hook_name,
                            h.target_path,
                            f"{h.doctype_key or ''} {h.event_name or ''}".strip(),
                            f.file_path,
                            f.app_id,
                        )
                    )

                for p in contrib.patches:
                    patch_rows.append(
                        (
                            p.file_path,
                            p.ordinal,
                            p.app_id,
                            p.phase,
                            p.execution_key,
                            p.module_identity,
                            p.line,
                            int(p.is_inline),
                        )
                    )

                for r in contrib.references:
                    ref_rows.append(
                        (
                            r.file_path,
                            r.ordinal,
                            r.source_entity,
                            r.target_kind,
                            r.target_key,
                            r.role,
                            r.certainty,
                            r.span_start,
                            r.span_end,
                            int(r.line),
                            int(r.col),
                        )
                    )

                for cmd in contrib.commands:
                    cmd_rows.append(
                        (
                            cmd.file_path,
                            cmd.ordinal,
                            cmd.app_id,
                            cmd.origin,
                            cmd.command_name,
                            cmd.command_path,
                            cmd.kind,
                            cmd.func_name,
                            cmd.parent_group,
                            int(cmd.is_exported),
                            int(cmd.uses_site_context),
                            cmd.help_text,
                            int(cmd.line),
                            int(cmd.end_line),
                            cmd.params_json,
                        )
                    )
                    fts_rows.append(
                        (
                            EntitySearchKind.COMMAND.value,
                            cmd.command_path or cmd.command_name,
                            cmd.command_name,
                            f"{cmd.app_id} {cmd.origin} {cmd.help_text or ''}".strip(),
                            f.file_path,
                            cmd.app_id,
                        )
                    )

                for mod in contrib.modules:
                    mod_rows.append(
                        (
                            mod.file_path,
                            mod.ordinal,
                            mod.app_id,
                            mod.module_name,
                            mod.module_slug,
                            mod.source_kind,
                            mod.label,
                            mod.icon,
                            mod.color,
                            mod.link,
                            mod.description,
                            int(mod.line),
                        )
                    )

            if diag_bytes_delta:
                total_row = conn.execute(
                    "SELECT value FROM meta WHERE key = ?",
                    (MetaKey.DIAGNOSTICS_TOTAL_BYTES.value,),
                ).fetchone()
                prev_total = int(total_row[0]) if total_row else 0
                conn.execute(
                    "INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
                    (MetaKey.DIAGNOSTICS_TOTAL_BYTES.value, str(max(0, prev_total - diag_bytes_delta))),
                )

            conn.executemany(
                """
                INSERT INTO files (
                    file_path, app_id, kind, rel_path, dev, ino, mtime_ns,
                    size_bytes, content_digest, parse_status,
                    diagnostics_json, diagnostics_size, diagnostics_write_seq
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, 0, NULL)
                ON CONFLICT(file_path) DO UPDATE SET
                    app_id = excluded.app_id,
                    kind = excluded.kind,
                    rel_path = excluded.rel_path,
                    dev = excluded.dev,
                    ino = excluded.ino,
                    mtime_ns = excluded.mtime_ns,
                    size_bytes = excluded.size_bytes,
                    content_digest = excluded.content_digest,
                    parse_status = excluded.parse_status,
                    diagnostics_json = CASE WHEN files.content_digest != excluded.content_digest THEN NULL ELSE files.diagnostics_json END,
                    diagnostics_size = CASE WHEN files.content_digest != excluded.content_digest THEN 0 ELSE files.diagnostics_size END,
                    diagnostics_write_seq = CASE WHEN files.content_digest != excluded.content_digest THEN NULL ELSE files.diagnostics_write_seq END
                """,
                file_rows,
            )

            if dt_rows:
                conn.executemany(
                    """
                    INSERT INTO doctypes (
                        file_path, doctype_name, app_id, module,
                        issingle, istable, is_submittable, is_virtual, payload_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    dt_rows,
                )
            if rep_rows:
                conn.executemany(
                    """
                    INSERT INTO reports (
                        file_path, report_name, app_id, module,
                        report_type, ref_doctype, is_standard, payload_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    rep_rows,
                )
            if field_rows:
                conn.executemany(
                    """
                    INSERT INTO fields (
                        file_path, doctype_name, field_ordinal, fieldname,
                        fieldtype, label, options, reqd, fetch_from, meta_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    field_rows,
                )
            if cust_rows:
                conn.executemany(
                    """
                    INSERT INTO customizations (
                        file_path, ordinal, target_doctype, record_role,
                        fieldname, property, value_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    cust_rows,
                )
            if sym_rows:
                conn.executemany(
                    """
                    INSERT INTO symbols (
                        file_path, ordinal, module_name, dotted_path, qualname,
                        owner_class, kind, line, end_line, signature,
                        is_whitelisted, allow_guest, meta_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    sym_rows,
                )
            if hook_rows:
                conn.executemany(
                    """
                    INSERT INTO hooks (
                        file_path, ordinal, hook_name, doctype_key, event_name,
                        target_path, target_kind, line, is_opaque
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    hook_rows,
                )
            if patch_rows:
                conn.executemany(
                    """
                    INSERT INTO patches (
                        file_path, ordinal, app_id, phase, execution_key,
                        module_identity, line, is_inline
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    patch_rows,
                )
            if ref_rows:
                conn.executemany(
                    """
                    INSERT INTO references_and_relations (
                        file_path, ordinal, source_entity, target_kind,
                        target_key, role, certainty, span_start, span_end,
                        line, col
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    ref_rows,
                )
            if cmd_rows:
                conn.executemany(
                    """
                    INSERT INTO commands (
                        file_path, ordinal, app_id, origin, command_name,
                        command_path, kind, func_name, parent_group,
                        is_exported, uses_site_context, help_text,
                        line, end_line, params_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    cmd_rows,
                )
            if mod_rows:
                conn.executemany(
                    """
                    INSERT INTO modules (
                        file_path, ordinal, app_id, module_name, module_slug,
                        source_kind, label, icon, color, link, description, line
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    mod_rows,
                )
            if fts_rows:
                base_rowid = int(
                    conn.execute("SELECT COALESCE(MAX(rowid), 0) FROM search_fts").fetchone()[0]
                )
                fts_with_id = [
                    (base_rowid + idx + 1, *row) for idx, row in enumerate(fts_rows)
                ]
                map_rows = [
                    (row[4], base_rowid + idx + 1) for idx, row in enumerate(fts_rows)
                ]
                conn.executemany(
                    """
                    INSERT INTO search_fts (
                        rowid, entity_kind, entity_key, display_name,
                        secondary_text, file_path, app_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    fts_with_id,
                )
                conn.executemany(
                    "INSERT INTO search_fts_map (file_path, fts_rowid) VALUES (?, ?)",
                    map_rows,
                )

            self._bump_index_revision(conn)

    def delete_file(self, file_path: str, *, conn: sqlite3.Connection | None = None) -> None:
        """Atomically remove a file and all its normalized/FTS/dependency rows."""
        from contextlib import nullcontext  # pylint: disable=import-outside-toplevel

        tx_ctx = nullcontext(conn) if conn is not None else self.write_transaction()
        with tx_ctx as conn:
            existing = conn.execute(
                "SELECT diagnostics_size FROM files WHERE file_path = ?",
                (file_path,),
            ).fetchone()
            if existing is not None and existing["diagnostics_size"]:
                total_row = conn.execute(
                    "SELECT value FROM meta WHERE key = ?",
                    (MetaKey.DIAGNOSTICS_TOTAL_BYTES.value,),
                ).fetchone()
                prev_total = int(total_row[0]) if total_row else 0
                new_total = max(0, prev_total - int(existing["diagnostics_size"]))
                conn.execute(
                    "INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
                    (MetaKey.DIAGNOSTICS_TOTAL_BYTES.value, str(new_total)),
                )
            self._delete_file_children(conn, file_path)
            conn.execute("DELETE FROM dependencies WHERE observer_path = ?", (file_path,))
            conn.execute("DELETE FROM files WHERE file_path = ?", (file_path,))
            self._bump_index_revision(conn)

    def get_file_stat_map(self) -> dict[str, tuple[int | None, int | None, int, int, str]]:
        """Return ``{file_path: (dev, ino, mtime_ns, size_bytes, content_digest)}`` for warm stat fast-path."""
        with self.read_transaction() as conn:
            rows = conn.execute(
                "SELECT file_path, dev, ino, mtime_ns, size_bytes, content_digest FROM files"
            ).fetchall()
        return {
            r["file_path"]: (
                r["dev"],
                r["ino"],
                int(r["mtime_ns"]),
                int(r["size_bytes"]),
                r["content_digest"],
            )
            for r in rows
        }

    def search_fts(
        self,
        query: str,
        *,
        entity_kind: EntitySearchKind | None = None,
        app_ids: Sequence[str] | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Search ``search_fts`` using FTS5 prefix matching with optional kind/app filters."""
        fts_expr = _format_fts_query(query)
        if not fts_expr:
            return []
        sql = [
            "SELECT entity_kind, entity_key, display_name, secondary_text, file_path, app_id, bm25(search_fts) AS rank",
            "FROM search_fts",
            "WHERE search_fts MATCH ?",
        ]
        params: list[Any] = [fts_expr]
        if entity_kind is not None:
            sql.append("AND entity_kind = ?")
            params.append(entity_kind.value)
        if app_ids is not None:
            if not app_ids:
                return []
            placeholders = ",".join("?" for _ in app_ids)
            sql.append(f"AND app_id IN ({placeholders})")
            params.extend(app_ids)
        sql.append("ORDER BY rank ASC, entity_key ASC LIMIT ?")
        params.append(max(1, min(limit, 500)))

        with self.read_transaction() as conn:
            rows = conn.execute(" ".join(sql), params).fetchall()
        return [dict(r) for r in rows]

    def stats(self) -> dict[str, Any]:
        """Return table row counts and on-disk DB/WAL/SHM footprint."""
        with self.read_transaction() as conn:
            counts = {
                tbl: int(conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0])
                for tbl in (
                    "apps",
                    "files",
                    "doctypes",
                    "reports",
                    "fields",
                    "customizations",
                    "symbols",
                    "hooks",
                    "patches",
                    "references_and_relations",
                    "commands",
                    "modules",
                    "dependencies",
                )
            }
            diag_bytes_row = conn.execute(
                "SELECT value FROM meta WHERE key = ?",
                (MetaKey.DIAGNOSTICS_TOTAL_BYTES.value,),
            ).fetchone()
            diag_total = int(diag_bytes_row[0]) if diag_bytes_row else 0

        def _fsize(p: pathlib.Path) -> int:
            try:
                return p.stat().st_size
            except OSError:
                return 0

        sqlite_bytes = _fsize(self._db_path)
        wal_bytes = _fsize(pathlib.Path(f"{self._db_path}-wal"))
        shm_bytes = _fsize(pathlib.Path(f"{self._db_path}-shm"))
        return {
            "schema_version": SCHEMA_VERSION,
            "counts": counts,
            "diagnostics_total_bytes": diag_total,
            "sqlite_bytes": sqlite_bytes,
            "wal_bytes": wal_bytes,
            "shm_bytes": shm_bytes,
            "total_disk_bytes": sqlite_bytes + wal_bytes + shm_bytes,
        }

    def close(self) -> None:
        """Close all pooled readers and the writer connection cleanly (SLA-8)."""
        if self._closed:
            return
        self._closed = True
        with self._pool_lock:
            for conn in self._all_readers:
                try:
                    conn.close()
                except Exception:
                    pass
            self._all_readers.clear()
        with self._write_lock:
            try:
                self._writer.close()
            except Exception:
                pass

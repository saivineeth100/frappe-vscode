"""Headless Frappe bench discovery, SQLite WAL cache, and live buffer overlay."""

from __future__ import annotations

import hashlib
import importlib.machinery
import json
import os
import pathlib
import re
import sqlite3
import sys
import threading
import time
import tomllib
from collections import OrderedDict
from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import Any

import parso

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
    WhitelistedApiInfo,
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

IGNORED_DIRS = frozenset(
    {
        "env",
        ".venv",
        "venv",
        "node_modules",
        ".git",
        "__pycache__",
        "dist",
        "build",
        ".nox",
        ".pytest_cache",
    }
)


def _default_storage_dir() -> str:
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return os.path.join(local_app_data, "frappe-vscode", "cache")
    xdg_cache = os.environ.get("XDG_CACHE_HOME") or os.path.join(
        str(pathlib.Path.home()), ".cache"
    )
    return os.path.join(xdg_cache, "frappe-vscode", "cache")


def _is_bench_root(candidate: pathlib.Path) -> bool:
    apps_dir = candidate / "apps"
    if not apps_dir.is_dir():
        return False
    return (candidate / "sites").is_dir() or (candidate / "Procfile").is_file()


def _extract_version_from_init(init_path: pathlib.Path, roots: Sequence[str]) -> str | None:
    if not init_path.is_file():
        return None
    try:
        text = safe_read_text(init_path, roots, max_bytes=256_000)
    except (OSError, SensitivePathError, FileTooLargeError):
        return None
    tree = parso.parse(text)
    for node in tree.children:
        if node.type != "simple_stmt":
            continue
        expr = node.children[0] if node.children else None
        if expr is None or expr.type != "expr_stmt":
            continue
        if len(expr.children) >= 3 and expr.children[0].type == "name":
            if expr.children[0].value == "__version__" and expr.children[1] == "=":
                rhs = expr.children[2]
                if rhs.type == "string":
                    raw = rhs.value
                    if len(raw) >= 2 and raw[0] in ("'", '"'):
                        return raw.strip(raw[0])
    return None


def _extract_version_from_pyproject(
    pyproject_path: pathlib.Path, roots: Sequence[str]
) -> str | None:
    if not pyproject_path.is_file():
        return None
    try:
        text = safe_read_text(pyproject_path, roots, max_bytes=256_000)
        data = tomllib.loads(text)
    except (OSError, SensitivePathError, FileTooLargeError, tomllib.TOMLDecodeError):
        return None
    project = data.get("project")
    if isinstance(project, dict) and isinstance(project.get("version"), str):
        return project["version"]
    poetry = (data.get("tool") or {}).get("poetry")
    if isinstance(poetry, dict) and isinstance(poetry.get("version"), str):
        return poetry["version"]
    return None


def _extract_app_version(
    app_name: str, app_dir: pathlib.Path, apps_json_meta: dict[str, Any], roots: Sequence[str]
) -> str | None:
    version = _extract_version_from_init(app_dir / app_name / "__init__.py", roots)
    if version:
        return version
    version = _extract_version_from_pyproject(app_dir / "pyproject.toml", roots)
    if version:
        return version
    meta = apps_json_meta.get(app_name)
    if isinstance(meta, dict) and isinstance(meta.get("version"), str):
        return meta["version"]
    return None


def _read_apps_json(sites_dir: pathlib.Path, roots: Sequence[str]) -> dict[str, Any]:
    apps_json = sites_dir / "apps.json"
    if not apps_json.is_file():
        return {}
    try:
        parsed = json.loads(safe_read_text(apps_json, roots))
        return parsed if isinstance(parsed, dict) else {}
    except (OSError, ValueError, SensitivePathError, FileTooLargeError):
        return {}


def _read_apps_txt(sites_dir: pathlib.Path, roots: Sequence[str]) -> list[str]:
    apps_txt = sites_dir / "apps.txt"
    if not apps_txt.is_file():
        return []
    try:
        text = safe_read_text(apps_txt, roots)
    except (OSError, SensitivePathError, FileTooLargeError):
        return []
    result: list[str] = []
    for raw_line in text.splitlines():
        name = raw_line.strip()
        if name and not name.startswith("#") and name not in result:
            result.append(name)
    return result


def _read_current_site(sites_dir: pathlib.Path, roots: Sequence[str]) -> str | None:
    site_file = sites_dir / "currentsite.txt"
    if not site_file.is_file():
        return None
    try:
        val = safe_read_text(site_file, roots, max_bytes=4096).strip()
        return val or None
    except (OSError, SensitivePathError, FileTooLargeError):
        return None


def _locate_installed_package_root(pkg_name: str) -> pathlib.Path | None:
    """Locate an installed package root without executing its __init__.py."""
    try:
        spec = importlib.machinery.PathFinder.find_spec(pkg_name)
    except Exception:  # pylint: disable=broad-except
        return None
    if spec is None:
        return None
    if spec.submodule_search_locations:
        loc = next(iter(spec.submodule_search_locations), None)
        if loc:
            return pathlib.Path(loc).resolve().parent
    if spec.origin:
        return pathlib.Path(spec.origin).resolve().parent.parent
    return None


def _is_frappe_app_dir(candidate: pathlib.Path) -> str | None:
    """Return app package name if *candidate* looks like a Frappe app root."""
    if not candidate.is_dir():
        return None
    app_name = candidate.name
    if (candidate / app_name / "hooks.py").is_file() or (
        candidate / app_name / "modules.txt"
    ).is_file():
        return app_name
    for entry in os.scandir(candidate):
        if entry.is_dir() and entry.name not in IGNORED_DIRS:
            sub = pathlib.Path(entry.path)
            if (sub / "hooks.py").is_file() or (sub / "modules.txt").is_file():
                return entry.name
    return None


def discover_bench(
    workspace_roots: Sequence[str],
    configured_bench_path: str | None = None,
) -> BenchDiscovery:
    """Detect Frappe bench or single-app workspace layout without importing frappe."""
    norm_ws = tuple(normalize_path(w) for w in workspace_roots if w)
    py_ver = (sys.version_info.major, sys.version_info.minor)

    bench_root: pathlib.Path | None = None
    if configured_bench_path:
        cand = pathlib.Path(configured_bench_path).resolve()
        if cand.is_dir() and (_is_bench_root(cand) or (cand / "apps").is_dir()):
            bench_root = cand

    if bench_root is None:
        for ws in norm_ws:
            cur = pathlib.Path(ws)
            for _ in range(5):  # current dir + up to 4 parent levels
                if _is_bench_root(cur):
                    bench_root = cur
                    break
                if cur.parent == cur:
                    break
                cur = cur.parent
            if bench_root is not None:
                break

    if bench_root is not None:
        root_str = normalize_path(bench_root)
        allowed = (root_str, *norm_ws)
        apps_dir = bench_root / "apps"
        sites_dir = bench_root / "sites"
        apps_json_meta = _read_apps_json(sites_dir, allowed) if sites_dir.is_dir() else {}
        app_order = _read_apps_txt(sites_dir, allowed) if sites_dir.is_dir() else []

        discovered_dirs: dict[str, pathlib.Path] = {}
        if apps_dir.is_dir():
            for entry in os.scandir(apps_dir):
                if entry.is_dir() and entry.name not in IGNORED_DIRS:
                    discovered_dirs[entry.name] = pathlib.Path(entry.path)

        if not app_order:
            if apps_json_meta:
                app_order = [name for name in apps_json_meta.keys() if name in discovered_dirs]
            for name in sorted(discovered_dirs):
                if name not in app_order:
                    app_order.append(name)

        app_paths: dict[str, str] = {}
        app_versions: dict[str, str | None] = {}
        final_order: list[str] = []
        for app_name in app_order:
            app_dir = discovered_dirs.get(app_name)
            if app_dir is None:
                continue
            final_order.append(app_name)
            app_paths[app_name] = normalize_path(app_dir)
            app_versions[app_name] = _extract_app_version(
                app_name, app_dir, apps_json_meta, allowed
            )

        return BenchDiscovery(
            mode="bench",
            bench_root=root_str,
            workspace_roots=norm_ws,
            apps_dir=normalize_path(apps_dir) if apps_dir.is_dir() else None,
            sites_dir=normalize_path(sites_dir) if sites_dir.is_dir() else None,
            default_site=_read_current_site(sites_dir, allowed) if sites_dir.is_dir() else None,
            python_version=py_ver,
            app_order=tuple(final_order),
            app_paths=app_paths,
            app_versions=app_versions,
        )

    # Single-app workspace fallback
    single_apps: dict[str, pathlib.Path] = {}
    for ws in norm_ws:
        ws_path = pathlib.Path(ws)
        app_name = _is_frappe_app_dir(ws_path)
        if app_name:
            single_apps[app_name] = ws_path

    if single_apps:
        app_paths = {}
        app_versions = {}
        ordered: list[str] = []
        for std_pkg in ("frappe", "erpnext", "hrms"):
            if std_pkg not in single_apps:
                pkg_root = _locate_installed_package_root(std_pkg)
                if pkg_root is not None and (pkg_root / std_pkg).is_dir():
                    ordered.append(std_pkg)
                    app_paths[std_pkg] = normalize_path(pkg_root)
                    app_versions[std_pkg] = _extract_app_version(
                        std_pkg, pkg_root, {}, [normalize_path(pkg_root)]
                    )
        for app_name, app_dir in single_apps.items():
            ordered.append(app_name)
            app_paths[app_name] = normalize_path(app_dir)
            app_versions[app_name] = _extract_app_version(
                app_name, app_dir, {}, [normalize_path(app_dir)]
            )

        return BenchDiscovery(
            mode="single_app",
            bench_root=norm_ws[0] if norm_ws else None,
            workspace_roots=norm_ws,
            apps_dir=None,
            sites_dir=None,
            default_site=None,
            python_version=py_ver,
            app_order=tuple(ordered),
            app_paths=app_paths,
            app_versions=app_versions,
        )

    return BenchDiscovery(
        mode="none",
        bench_root=None,
        workspace_roots=norm_ws,
        apps_dir=None,
        sites_dir=None,
        default_site=None,
        python_version=py_ver,
        app_order=(),
    )


class CacheStore:
    """Thread-safe SQLite WAL cache for parsed bench file payloads."""

    def __init__(self, db_path: str | pathlib.Path) -> None:
        self.db_path = pathlib.Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(
            os.fspath(self.db_path),
            check_same_thread=False,
            timeout=5.0,
        )
        self._configure()

    def _configure(self) -> None:
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute("PRAGMA synchronous=NORMAL;")
            self._conn.execute("PRAGMA busy_timeout=5000;")
            self._ensure_schema()

    def _ensure_schema(self) -> None:
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);"
        )
        row = self._conn.execute(
            "SELECT value FROM meta WHERE key = 'cache_schema_version';"
        ).fetchone()
        if row is None or row[0] != str(CACHE_SCHEMA_VERSION):
            self._conn.execute("DROP TABLE IF EXISTS files;")
            self._conn.execute("DROP TABLE IF EXISTS dep_symbols;")
            self._conn.execute("DROP TABLE IF EXISTS py_index;")
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS files (
                file_path TEXT PRIMARY KEY,
                app_name TEXT NOT NULL,
                file_kind TEXT NOT NULL,
                mtime_ns INTEGER NOT NULL,
                file_size INTEGER NOT NULL,
                payload_json TEXT NOT NULL
            );
            """
        )
        self._conn.execute("CREATE INDEX IF NOT EXISTS idx_files_app ON files(app_name);")
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS py_index (
                file_path TEXT PRIMARY KEY,
                app_name TEXT NOT NULL,
                mtime_ns INTEGER NOT NULL,
                file_size INTEGER NOT NULL,
                payload_json TEXT NOT NULL
            );
            """
        )
        self._conn.execute("CREATE INDEX IF NOT EXISTS idx_py_index_app ON py_index(app_name);")
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS dep_symbols (
                module_path TEXT PRIMARY KEY,
                file_path TEXT NOT NULL,
                mtime_ns INTEGER NOT NULL,
                file_size INTEGER NOT NULL,
                payload_json TEXT NOT NULL
            );
            """
        )
        self._conn.execute(
            "INSERT OR REPLACE INTO meta(key, value) VALUES('cache_schema_version', ?);",
            (str(CACHE_SCHEMA_VERSION),),
        )
        self._conn.commit()

    def load_all_files(self) -> dict[str, tuple[str, str, int, int, str]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT file_path, app_name, file_kind, mtime_ns, file_size, payload_json FROM files;"
            ).fetchall()
        return {r[0]: (r[1], r[2], r[3], r[4], r[5]) for r in rows}

    def apply_delta(
        self,
        upserts: Sequence[tuple[str, str, str, int, int, str]],
        deleted_paths: Sequence[str],
        active_apps: Sequence[str] | None = None,
    ) -> None:
        with self._lock:
            cur = self._conn.cursor()
            cur.execute("BEGIN IMMEDIATE;")
            try:
                if deleted_paths:
                    cur.executemany(
                        "DELETE FROM files WHERE file_path = ?;",
                        [(p,) for p in deleted_paths],
                    )
                if active_apps is not None:
                    if active_apps:
                        placeholders = ",".join("?" for _ in active_apps)
                        cur.execute(
                            f"DELETE FROM files WHERE app_name NOT IN ({placeholders});",
                            tuple(active_apps),
                        )
                    else:
                        cur.execute("DELETE FROM files;")
                if upserts:
                    cur.executemany(
                        """
                        INSERT OR REPLACE INTO files(
                            file_path, app_name, file_kind, mtime_ns, file_size, payload_json
                        ) VALUES (?, ?, ?, ?, ?, ?);
                        """,
                        upserts,
                    )
                self._conn.commit()
            except Exception:
                self._conn.rollback()
                raise

    def clear_all(self) -> None:
        with self._lock:
            self._conn.execute("DELETE FROM files;")
            self._conn.execute("DELETE FROM dep_symbols;")
            self._conn.execute("DELETE FROM py_index;")
            self._conn.commit()

    def load_all_py_index(self) -> dict[str, tuple[str, int, int, str]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT file_path, app_name, mtime_ns, file_size, payload_json FROM py_index;"
            ).fetchall()
        return {r[0]: (r[1], r[2], r[3], r[4]) for r in rows}

    def apply_py_delta(
        self,
        upserts: Sequence[tuple[str, str, int, int, str]],
        deleted_paths: Sequence[str],
        active_apps: Sequence[str] | None = None,
    ) -> None:
        with self._lock:
            cur = self._conn.cursor()
            cur.execute("BEGIN IMMEDIATE;")
            try:
                if deleted_paths:
                    cur.executemany(
                        "DELETE FROM py_index WHERE file_path = ?;",
                        [(p,) for p in deleted_paths],
                    )
                if active_apps is not None:
                    if active_apps:
                        placeholders = ",".join("?" for _ in active_apps)
                        cur.execute(
                            f"DELETE FROM py_index WHERE app_name NOT IN ({placeholders});",
                            tuple(active_apps),
                        )
                    else:
                        cur.execute("DELETE FROM py_index;")
                if upserts:
                    cur.executemany(
                        """
                        INSERT OR REPLACE INTO py_index(
                            file_path, app_name, mtime_ns, file_size, payload_json
                        ) VALUES (?, ?, ?, ?, ?);
                        """,
                        upserts,
                    )
                self._conn.commit()
            except Exception:
                self._conn.rollback()
                raise

    def get_dep_module(self, module_path: str, file_path: str, mtime_ns: int, file_size: int) -> str | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT file_path, mtime_ns, file_size, payload_json FROM dep_symbols WHERE module_path = ?;",
                (module_path,),
            ).fetchone()
            if row and row[0] == file_path and row[1] == mtime_ns and row[2] == file_size:
                return row[3]
            return None

    def put_dep_module(
        self, module_path: str, file_path: str, mtime_ns: int, file_size: int, payload_json: str
    ) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT OR REPLACE INTO dep_symbols(module_path, file_path, mtime_ns, file_size, payload_json)
                VALUES (?, ?, ?, ?, ?);
                """,
                (module_path, file_path, mtime_ns, file_size, payload_json),
            )
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()


def _parse_doctype_json(
    json_text: str,
    app_name: str,
    module_name: str,
    dir_path: str,
    json_path: str,
) -> DocTypeSchema | None:
    try:
        raw = json.loads(json_text)
    except ValueError:
        return None
    if not isinstance(raw, dict):
        return None
    name = raw.get("name")
    if not isinstance(name, str) or not name.strip():
        return None

    fields: dict[str, DocTypeField] = OrderedDict()
    for raw_field in raw.get("fields") or []:
        if not isinstance(raw_field, dict):
            continue
        fieldtype = str(raw_field.get("fieldtype") or "")
        fieldname = raw_field.get("fieldname")
        if not isinstance(fieldname, str) or not fieldname:
            continue
        fields[fieldname] = DocTypeField(
            fieldname=fieldname,
            fieldtype=fieldtype,
            label=str(raw_field.get("label") or ""),
            options=raw_field.get("options"),
            reqd=bool(raw_field.get("reqd")),
            unique=bool(raw_field.get("unique")),
            read_only=bool(raw_field.get("read_only")),
            hidden=bool(raw_field.get("hidden")),
            default=raw_field.get("default"),
            fetch_from=raw_field.get("fetch_from"),
            depends_on=raw_field.get("depends_on"),
            mandatory_depends_on=raw_field.get("mandatory_depends_on"),
            read_only_depends_on=raw_field.get("read_only_depends_on"),
            in_list_view=bool(raw_field.get("in_list_view")),
            in_standard_filter=bool(raw_field.get("in_standard_filter")),
            length=raw_field.get("length") if isinstance(raw_field.get("length"), int) else None,
            precision=str(raw_field["precision"]) if raw_field.get("precision") is not None else None,
            permlevel=int(raw_field.get("permlevel") or 0),
            source="base",
        )

    return DocTypeSchema(
        name=name,
        module=str(raw.get("module") or module_name),
        app_name=app_name,
        dir_path=dir_path,
        json_path=json_path,
        description=raw.get("description"),
        issingle=bool(raw.get("issingle")),
        istable=bool(raw.get("istable")),
        is_submittable=bool(raw.get("is_submittable")),
        is_tree=bool(raw.get("is_tree")),
        autoname=raw.get("autoname"),
        track_changes=bool(raw.get("track_changes")),
        fields=fields,
        links=list(raw.get("links") or []),
        actions=list(raw.get("actions") or []),
        states=list(raw.get("states") or []),
        permissions=list(raw.get("permissions") or []),
    )


def _parse_report_json(
    json_text: str,
    app_name: str,
    module_name: str,
    dir_path: str,
    json_path: str,
) -> ReportInfo | None:
    try:
        raw = json.loads(json_text)
    except ValueError:
        return None
    if not isinstance(raw, dict):
        return None
    name = raw.get("report_name")
    if not isinstance(name, str) or not name.strip():
        return None
    return ReportInfo(
        name=name,
        report_type=raw.get("report_type"),
        module=str(raw.get("module") or module_name),
        app_name=app_name,
        dir_path=dir_path,
        json_path=json_path,
        is_standard=raw.get("is_standard", "No") == "Yes",
    )


def _classify_app_file(
    file_path: pathlib.Path,
    app_name: str,
    app_pkg_dir: pathlib.Path,
) -> str | None:
    try:
        rel = file_path.relative_to(app_pkg_dir)
    except ValueError:
        return None
    parts = rel.parts
    if not parts:
        return None
    name_lower = file_path.name.lower()
    if parts == ("hooks.py",):
        return "hooks"
    if parts == ("patches.txt",):
        return "patches_txt"
    if parts[0] == "fixtures" and name_lower.endswith(".json"):
        return "fixture_json"
    if len(parts) >= 4 and parts[-3] == "doctype" and name_lower == f"{parts[-2].lower()}.json":
        return "doctype_json"
    if len(parts) >= 4 and parts[-3] == "report" and name_lower == f"{parts[-2].lower()}.json":
        return "report_json"
    if len(parts) >= 4 and parts[-3] == "report" and name_lower.endswith(".sql"):
        return "report_sql"
    if len(parts) >= 3 and parts[-2] == "custom" and name_lower.endswith(".json"):
        return "custom_json"
    if name_lower.endswith(".py"):
        return "python"
    if name_lower.endswith(".js"):
        return "js"
    return None


def _module_from_path(file_path: pathlib.Path, app_pkg_dir: pathlib.Path, module_lookup: dict[str, str]) -> str:
    try:
        rel = file_path.relative_to(app_pkg_dir)
        top = rel.parts[0] if rel.parts else ""
    except ValueError:
        top = ""
    return module_lookup.get(top, top.replace("_", " ").title() if top else "Core")


def _scan_app_files(
    app_name: str,
    app_dir: pathlib.Path,
    allowed_roots: Sequence[str],
) -> tuple[dict[str, str], dict[str, tuple[str, int, int]]]:
    """Return (module_dir_slug -> ModuleName, norm_file_path -> (file_kind, mtime_ns, size))."""
    app_pkg_dir = app_dir / app_name
    module_lookup: dict[str, str] = {}
    modules_txt = app_pkg_dir / "modules.txt"
    if modules_txt.is_file():
        try:
            for line in safe_read_text(modules_txt, allowed_roots).splitlines():
                mname = line.strip()
                if mname:
                    module_lookup[scrub(mname)] = mname
        except (OSError, SensitivePathError, FileTooLargeError):
            pass

    found: dict[str, tuple[str, int, int]] = {}
    if not app_pkg_dir.is_dir():
        return module_lookup, found

    for root, dirs, files in os.walk(app_pkg_dir, topdown=True):
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]
        root_path = pathlib.Path(root)
        for fname in files:
            fpath = root_path / fname
            file_kind = _classify_app_file(fpath, app_name, app_pkg_dir)
            if file_kind is None:
                continue
            if is_sensitive_path(fpath, allowed_roots):
                continue
            try:
                norm = normalize_path(fpath)
                st = os.stat(norm)
            except OSError:
                continue
            found[norm] = (file_kind, st.st_mtime_ns, st.st_size)

    return module_lookup, found


class FrappeEngine:
    """Thread-safe shared core managing bench index, SQLite WAL cache, and live buffers."""

    def __init__(self, storage_dir: str | None = None) -> None:
        self._lock = threading.RLock()
        self._storage_dir = storage_dir or os.environ.get("FRAPPE_VSCODE_STORAGE_DIR") or _default_storage_dir()
        self._cache: CacheStore | None = None
        self._buffers: dict[str, LiveBuffer] = {}
        self._workspace_roots: tuple[str, ...] = ()
        self._configured_bench_path: str | None = None
        self._last_refresh_ts: float = 0.0
        self._dto_rev: int = 0
        self._cust_rev: int = 0
        self._hooks_rev: int = 0
        self._buf_rev: int = 0
        self._file_stats: dict[str, tuple[str, str, int, int]] = {}
        self._py_index_mem: dict[str, tuple[str, int, int, dict[str, Any]]] = {}
        self._py_index_ready: bool = False
        self._py_index_lock = threading.RLock()
        self._snapshot = BenchSnapshot(
            discovery=BenchDiscovery(
                mode="none",
                bench_root=None,
                workspace_roots=(),
                apps_dir=None,
                sites_dir=None,
                default_site=None,
                python_version=(sys.version_info.major, sys.version_info.minor),
                app_order=(),
            ),
            apps=OrderedDict(),
            doctypes={},
            doctype_lookup=OrderedDict(),
        )

    def _allowed_roots(self, discovery: BenchDiscovery | None = None) -> tuple[str, ...]:
        disc = discovery or self._snapshot.discovery
        roots: list[str] = list(disc.workspace_roots)
        if disc.bench_root:
            roots.append(disc.bench_root)
        roots.extend(disc.app_paths.values())
        return tuple(dict.fromkeys(roots))

    def _open_cache(self, discovery: BenchDiscovery) -> CacheStore:
        key_src = discovery.bench_root or "|".join(discovery.workspace_roots) or "default"
        digest = hashlib.sha256(key_src.encode("utf-8")).hexdigest()[:16]
        db_file = pathlib.Path(self._storage_dir) / f"bench_{digest}.sqlite3"
        if self._cache is not None and self._cache.db_path == db_file:
            return self._cache
        if self._cache is not None:
            self._cache.close()
        self._cache = CacheStore(db_file)
        return self._cache

    def initialize(
        self,
        workspace_roots: Sequence[str],
        configured_bench_path: str | None = None,
        progress_cb: Callable[[str], None] | None = None,
    ) -> BenchSnapshot:
        with self._lock:
            self._workspace_roots = tuple(workspace_roots)
            self._configured_bench_path = configured_bench_path
            discovery = discover_bench(workspace_roots, configured_bench_path)
            if discovery.mode == "none":
                if self._snapshot.discovery != discovery:
                    self._dto_rev += 1
                    self._cust_rev += 1
                    self._hooks_rev += 1
                self._file_stats = {}
                with self._py_index_lock:
                    self._py_index_mem = {}
                    self._py_index_ready = False
                self._snapshot = BenchSnapshot(
                    discovery=discovery,
                    apps=OrderedDict(),
                    doctypes={},
                    doctype_lookup=OrderedDict(),
                    dto_revision=self._dto_rev,
                    customization_revision=self._cust_rev,
                    hooks_revision=self._hooks_rev,
                    buffer_revision=self._buf_rev,
                )
                self._last_refresh_ts = time.monotonic()
                return self._snapshot

            cache = self._open_cache(discovery)
            cached_rows = cache.load_all_files()
            allowed_roots = self._allowed_roots(discovery)

            disk_entries: dict[str, tuple[str, str, int, int, str]] = {}
            module_lookups: dict[str, dict[str, str]] = {}
            total_apps = len(discovery.app_order)
            for idx, app_name in enumerate(discovery.app_order, start=1):
                if progress_cb:
                    progress_cb(f"Loading Frappe apps ({idx}/{total_apps}: {app_name})...")
                app_dir = pathlib.Path(discovery.app_paths[app_name])
                mod_lookup, scanned = _scan_app_files(app_name, app_dir, allowed_roots)
                module_lookups[app_name] = mod_lookup
                for fpath, (fkind, mtime_ns, fsize) in scanned.items():
                    mod_name = _module_from_path(
                        pathlib.Path(fpath), app_dir / app_name, mod_lookup
                    )
                    disk_entries[fpath] = (app_name, fkind, mtime_ns, fsize, mod_name)

            deleted_paths = [p for p in cached_rows.keys() if p not in disk_entries]
            upserts: list[tuple[str, str, str, int, int, str]] = []
            payload_by_path: dict[str, tuple[str, str, dict[str, Any]]] = {}

            for fpath, (app_name, fkind, mtime_ns, fsize, mod_name) in disk_entries.items():
                cached = cached_rows.get(fpath)
                if (
                    cached is not None
                    and cached[0] == app_name
                    and cached[1] == fkind
                    and cached[2] == mtime_ns
                    and cached[3] == fsize
                ):
                    try:
                        payload = json.loads(cached[4])
                        payload_by_path[fpath] = (app_name, fkind, payload)
                        continue
                    except ValueError:
                        pass

                payload = self._parse_file_payload(
                    fpath, app_name, fkind, mod_name, allowed_roots
                )
                payload_json = json.dumps(payload, separators=(",", ":"))
                upserts.append((fpath, app_name, fkind, mtime_ns, fsize, payload_json))
                payload_by_path[fpath] = (app_name, fkind, payload)

            if upserts or deleted_paths or cached_rows:
                cache.apply_delta(upserts, deleted_paths, active_apps=discovery.app_order)

            same_disk = (
                self._snapshot.discovery == discovery
                and not upserts
                and not deleted_paths
                and set(self._snapshot.file_index.keys()) == set(disk_entries.keys())
            )
            if same_disk and not self._buffers:
                self._last_refresh_ts = time.monotonic()
                return self._snapshot

            if not same_disk:
                changed_kinds = {item[2] for item in upserts}
                if (
                    self._snapshot.discovery != discovery
                    or deleted_paths
                    or "doctype_json" in changed_kinds
                    or "report_json" in changed_kinds
                ):
                    self._dto_rev += 1
                if (
                    self._snapshot.discovery != discovery
                    or deleted_paths
                    or "fixture_json" in changed_kinds
                    or "custom_json" in changed_kinds
                ):
                    self._cust_rev += 1
                if (
                    self._snapshot.discovery != discovery
                    or deleted_paths
                    or "hooks" in changed_kinds
                ):
                    self._hooks_rev += 1

            self._file_stats = {
                fpath: (app_name, fkind, mtime_ns, fsize)
                for fpath, (app_name, fkind, mtime_ns, fsize, _mod) in disk_entries.items()
            }
            base_snap = self._build_snapshot(discovery, module_lookups, payload_by_path)
            self._snapshot = self._apply_live_buffers_to_snapshot(base_snap, bump_dto=False)
            if not same_disk:
                with self._py_index_lock:
                    self._py_index_ready = False
            self._last_refresh_ts = time.monotonic()
            return self._snapshot

    def _parse_file_payload(
        self,
        fpath: str,
        app_name: str,
        fkind: str,
        module_name: str,
        allowed_roots: Sequence[str],
    ) -> dict[str, Any]:
        if fkind == "doctype_json":
            try:
                text = safe_read_text(fpath, allowed_roots)
                schema = _parse_doctype_json(
                    text,
                    app_name,
                    module_name,
                    os.path.dirname(fpath),
                    fpath,
                )
                return schema.to_dict() if schema else {}
            except (OSError, SensitivePathError, FileTooLargeError):
                return {}
        if fkind == "report_json":
            try:
                text = safe_read_text(fpath, allowed_roots)
                rep = _parse_report_json(
                    text,
                    app_name,
                    module_name,
                    os.path.dirname(fpath),
                    fpath,
                )
                return rep.to_dict() if rep else {}
            except (OSError, SensitivePathError, FileTooLargeError):
                return {}
        return {"module": module_name}

    def _build_snapshot(
        self,
        discovery: BenchDiscovery,
        module_lookups: dict[str, dict[str, str]],
        payload_by_path: dict[str, tuple[str, str, dict[str, Any]]],
    ) -> BenchSnapshot:
        apps: dict[str, AppInfo] = OrderedDict()
        for app_name in discovery.app_order:
            app_path = discovery.app_paths[app_name]
            app_info = AppInfo(
                name=app_name,
                version=discovery.app_versions.get(app_name),
                path=app_path,
                modules=OrderedDict(),
            )
            for mod_slug, mod_name in module_lookups.get(app_name, {}).items():
                mod_path = os.path.join(app_path, app_name, mod_slug)
                app_info.modules[mod_name] = ModuleInfo(
                    name=mod_name, app_name=app_name, path=mod_path
                )
            apps[app_name] = app_info

        doctypes: dict[str, DocTypeSchema] = {}
        file_index: dict[str, tuple[str, str]] = {}
        file_payloads: dict[str, dict[str, Any]] = {}

        for fpath, (app_name, fkind, payload) in payload_by_path.items():
            file_index[fpath] = (app_name, fkind)
            file_payloads[fpath] = payload
            app_info = apps.get(app_name)
            if app_info is None:
                continue

            if fkind == "doctype_json" and payload.get("name"):
                schema = DocTypeSchema.from_dict(payload)
                mod = app_info.modules.setdefault(
                    schema.module,
                    ModuleInfo(
                        name=schema.module,
                        app_name=app_name,
                        path=os.path.join(app_info.path, app_name, scrub(schema.module)),
                    ),
                )
                mod.doctypes[schema.name] = schema
                doctypes[schema.name] = schema
            elif fkind == "report_json" and payload.get("name"):
                rep = ReportInfo.from_dict(payload)
                mod = app_info.modules.setdefault(
                    rep.module,
                    ModuleInfo(
                        name=rep.module,
                        app_name=app_name,
                        path=os.path.join(app_info.path, app_name, scrub(rep.module)),
                    ),
                )
                mod.reports[rep.name] = rep

        for app_info in apps.values():
            for mod in app_info.modules.values():
                mod.doctypes = OrderedDict(sorted(mod.doctypes.items()))
                mod.reports = OrderedDict(sorted(mod.reports.items()))
            app_info.modules = OrderedDict(sorted(app_info.modules.items()))

        doctype_lookup = OrderedDict(
            sorted((name.lower().strip(), name) for name in doctypes.keys())
        )
        return BenchSnapshot(
            discovery=discovery,
            apps=apps,
            doctypes=doctypes,
            doctype_lookup=doctype_lookup,
            file_index=file_index,
            file_payloads=file_payloads,
            dto_revision=self._dto_rev,
            customization_revision=self._cust_rev,
            hooks_revision=self._hooks_rev,
            buffer_revision=self._buf_rev,
        )

    def _classify_buffer_path(
        self, norm_path: str, snapshot: BenchSnapshot
    ) -> tuple[str | None, str | None]:
        meta = snapshot.file_index.get(norm_path)
        if meta is not None:
            return meta
        path_obj = pathlib.Path(norm_path)
        for candidate_app, app_info in snapshot.apps.items():
            app_pkg_dir = pathlib.Path(app_info.path) / candidate_app
            classified = _classify_app_file(path_obj, candidate_app, app_pkg_dir)
            if classified is not None:
                return candidate_app, classified
        return None, None

    def _apply_live_buffers_to_snapshot(
        self, snapshot: BenchSnapshot | None = None, *, bump_dto: bool = False
    ) -> BenchSnapshot:
        cur = snapshot or self._snapshot
        for buf in self._buffers.values():
            cur, _ = self._with_doctype_overlay(cur, buf.path, buf.text, bump_dto=bump_dto)
        return cur

    def _with_doctype_overlay(
        self,
        snapshot: BenchSnapshot,
        norm_path: str,
        text: str,
        *,
        bump_dto: bool = True,
    ) -> tuple[BenchSnapshot, bool]:
        app_name, fkind = self._classify_buffer_path(norm_path, snapshot)
        if app_name is None or fkind != "doctype_json":
            return snapshot, False

        existing_payload = snapshot.file_payloads.get(norm_path) or {}
        module_name = str(existing_payload.get("module") or "Core")
        schema = _parse_doctype_json(
            text, app_name, module_name, os.path.dirname(norm_path), norm_path
        )
        if schema is None:
            return snapshot, False

        file_index = dict(snapshot.file_index)
        file_payloads = dict(snapshot.file_payloads)
        doctypes = dict(snapshot.doctypes)
        doctype_lookup = OrderedDict(snapshot.doctype_lookup)
        apps = OrderedDict(snapshot.apps)

        old_dt_name = existing_payload.get("name")
        if isinstance(old_dt_name, str) and old_dt_name and old_dt_name != schema.name:
            doctypes.pop(old_dt_name, None)
            doctype_lookup.pop(old_dt_name.lower().strip(), None)

        file_index[norm_path] = (app_name, "doctype_json")
        file_payloads[norm_path] = schema.to_dict()
        doctypes[schema.name] = schema
        doctype_lookup[schema.name.lower().strip()] = schema.name

        app_info = apps.get(app_name)
        if app_info is not None:
            new_modules = OrderedDict(app_info.modules)
            if (
                isinstance(old_dt_name, str)
                and old_dt_name
                and old_dt_name != schema.name
            ):
                old_mod_name = str(existing_payload.get("module") or schema.module)
                if old_mod_name in new_modules:
                    old_mod = new_modules[old_mod_name]
                    trimmed_dts = OrderedDict(old_mod.doctypes)
                    trimmed_dts.pop(old_dt_name, None)
                    new_modules[old_mod_name] = ModuleInfo(
                        name=old_mod.name,
                        app_name=old_mod.app_name,
                        path=old_mod.path,
                        doctypes=trimmed_dts,
                        reports=old_mod.reports,
                    )

            existing_mod = new_modules.get(schema.module)
            if existing_mod is None:
                new_mod = ModuleInfo(
                    name=schema.module,
                    app_name=app_name,
                    path=os.path.join(app_info.path, app_name, scrub(schema.module)),
                    doctypes=OrderedDict([(schema.name, schema)]),
                )
            else:
                new_mod_dts = OrderedDict(existing_mod.doctypes)
                new_mod_dts[schema.name] = schema
                new_mod = ModuleInfo(
                    name=existing_mod.name,
                    app_name=existing_mod.app_name,
                    path=existing_mod.path,
                    doctypes=new_mod_dts,
                    reports=existing_mod.reports,
                )
            new_modules[schema.module] = new_mod
            apps[app_name] = AppInfo(
                name=app_info.name,
                version=app_info.version,
                path=app_info.path,
                modules=new_modules,
            )

        if bump_dto:
            self._dto_rev += 1
        return (
            BenchSnapshot(
                discovery=snapshot.discovery,
                apps=apps,
                doctypes=doctypes,
                doctype_lookup=doctype_lookup,
                file_index=file_index,
                file_payloads=file_payloads,
                dto_revision=self._dto_rev if bump_dto else snapshot.dto_revision,
                customization_revision=snapshot.customization_revision,
                hooks_revision=snapshot.hooks_revision,
                buffer_revision=self._buf_rev,
            ),
            True,
        )

    def _without_doctype_overlay(
        self, snapshot: BenchSnapshot, norm_path: str
    ) -> BenchSnapshot:
        existing_payload = snapshot.file_payloads.get(norm_path) or {}
        old_dt_name = existing_payload.get("name")
        meta = snapshot.file_index.get(norm_path)
        if meta is None or meta[1] != "doctype_json":
            return snapshot

        app_name = meta[0]
        file_index = dict(snapshot.file_index)
        file_payloads = dict(snapshot.file_payloads)
        doctypes = dict(snapshot.doctypes)
        doctype_lookup = OrderedDict(snapshot.doctype_lookup)
        apps = OrderedDict(snapshot.apps)

        file_index.pop(norm_path, None)
        file_payloads.pop(norm_path, None)
        if isinstance(old_dt_name, str) and old_dt_name:
            doctypes.pop(old_dt_name, None)
            doctype_lookup.pop(old_dt_name.lower().strip(), None)
            app_info = apps.get(app_name)
            old_mod_name = str(existing_payload.get("module") or "Core")
            if app_info is not None and old_mod_name in app_info.modules:
                new_modules = OrderedDict(app_info.modules)
                old_mod = new_modules[old_mod_name]
                new_mod_dts = OrderedDict(old_mod.doctypes)
                new_mod_dts.pop(old_dt_name, None)
                new_modules[old_mod_name] = ModuleInfo(
                    name=old_mod.name,
                    app_name=old_mod.app_name,
                    path=old_mod.path,
                    doctypes=new_mod_dts,
                    reports=old_mod.reports,
                )
                apps[app_name] = AppInfo(
                    name=app_info.name,
                    version=app_info.version,
                    path=app_info.path,
                    modules=new_modules,
                )

        self._dto_rev += 1
        return BenchSnapshot(
            discovery=snapshot.discovery,
            apps=apps,
            doctypes=doctypes,
            doctype_lookup=doctype_lookup,
            file_index=file_index,
            file_payloads=file_payloads,
            dto_revision=self._dto_rev,
            customization_revision=snapshot.customization_revision,
            hooks_revision=snapshot.hooks_revision,
            buffer_revision=self._buf_rev,
        )

    def reconcile_paths(
        self,
        changed_paths: Sequence[str],
        deleted_paths: Sequence[str],
    ) -> BenchSnapshot:
        with self._lock:
            disc = self._snapshot.discovery
            norm_changed = {normalize_path(p) for p in changed_paths if p}
            norm_deleted = {normalize_path(p) for p in deleted_paths if p}

            # If apps.txt / apps.json / modules.txt changed, or structural changes occurred, re-initialize cleanly
            structural_names = {"apps.txt", "apps.json", "modules.txt"}
            if any(
                os.path.basename(p).lower() in structural_names
                for p in (*norm_changed, *norm_deleted)
            ):
                return self.initialize(self._workspace_roots, self._configured_bench_path)

            if self._cache is None or disc.mode == "none":
                return self._snapshot

            allowed_roots = self._allowed_roots(disc)
            snap = self._snapshot
            upserts: list[tuple[str, str, str, int, int, str]] = []
            deleted: list[str] = []
            parsed_updates: dict[str, tuple[str, str, dict[str, Any]]] = {}

            for p in norm_deleted:
                if p in self._file_stats or p in snap.file_index:
                    deleted.append(p)
                    self._file_stats.pop(p, None)

            for p in norm_changed:
                if is_sensitive_path(p, allowed_roots) or not os.path.isfile(p):
                    if p in self._file_stats or p in snap.file_index:
                        deleted.append(p)
                        self._file_stats.pop(p, None)
                    continue

                matched_app: str | None = None
                fkind: str | None = None
                mod_name = "Core"
                for app_name in disc.app_order:
                    app_dir = pathlib.Path(disc.app_paths[app_name])
                    app_pkg_dir = app_dir / app_name
                    fkind = _classify_app_file(pathlib.Path(p), app_name, app_pkg_dir)
                    if fkind is not None:
                        matched_app = app_name
                        app_info = snap.apps.get(app_name)
                        mod_lookup = (
                            {scrub(m.name): m.name for m in app_info.modules.values()}
                            if app_info is not None
                            else {}
                        )
                        mod_name = _module_from_path(
                            pathlib.Path(p), app_pkg_dir, mod_lookup
                        )
                        break
                if matched_app is None or fkind is None:
                    continue
                try:
                    st = os.stat(p)
                except OSError:
                    continue
                prev_stat = self._file_stats.get(p)
                if prev_stat == (matched_app, fkind, st.st_mtime_ns, st.st_size):
                    continue

                payload = self._parse_file_payload(
                    p, matched_app, fkind, mod_name, allowed_roots
                )
                payload_json = json.dumps(payload, separators=(",", ":"))
                upserts.append((p, matched_app, fkind, st.st_mtime_ns, st.st_size, payload_json))
                self._file_stats[p] = (matched_app, fkind, st.st_mtime_ns, st.st_size)
                parsed_updates[p] = (matched_app, fkind, payload)

            if not upserts and not deleted:
                return snap

            self._cache.apply_delta(upserts, deleted, active_apps=disc.app_order)

            file_index = dict(snap.file_index)
            file_payloads = dict(snap.file_payloads)
            doctypes = dict(snap.doctypes)
            doctype_lookup = OrderedDict(snap.doctype_lookup)
            apps = OrderedDict(snap.apps)

            dto_changed = False
            cust_changed = False
            hooks_changed = False

            def _ensure_mod_mutable(app_nm: str, mod_nm: str) -> tuple[AppInfo, ModuleInfo] | None:
                app_obj = apps.get(app_nm)
                if app_obj is None:
                    return None
                new_mods = OrderedDict(app_obj.modules)
                mod_obj = new_mods.get(mod_nm)
                if mod_obj is None:
                    mod_obj = ModuleInfo(
                        name=mod_nm,
                        app_name=app_nm,
                        path=os.path.join(app_obj.path, app_nm, scrub(mod_nm)),
                    )
                else:
                    mod_obj = ModuleInfo(
                        name=mod_obj.name,
                        app_name=mod_obj.app_name,
                        path=mod_obj.path,
                        doctypes=OrderedDict(mod_obj.doctypes),
                        reports=OrderedDict(mod_obj.reports),
                    )
                new_mods[mod_nm] = mod_obj
                new_app = AppInfo(
                    name=app_obj.name,
                    version=app_obj.version,
                    path=app_obj.path,
                    modules=new_mods,
                )
                apps[app_nm] = new_app
                return new_app, mod_obj

            def _remove_old_entry(fpath: str) -> None:
                nonlocal dto_changed, cust_changed, hooks_changed
                old_meta = file_index.pop(fpath, None)
                old_payload = file_payloads.pop(fpath, None) or {}
                if old_meta is None:
                    return
                old_app, old_kind = old_meta
                if old_kind == "doctype_json":
                    dto_changed = True
                    old_name = old_payload.get("name")
                    if isinstance(old_name, str) and old_name:
                        doctypes.pop(old_name, None)
                        doctype_lookup.pop(old_name.lower().strip(), None)
                        old_mod = str(old_payload.get("module") or "Core")
                        pair = _ensure_mod_mutable(old_app, old_mod)
                        if pair is not None:
                            pair[1].doctypes.pop(old_name, None)
                elif old_kind == "report_json":
                    dto_changed = True
                    old_name = old_payload.get("name")
                    if isinstance(old_name, str) and old_name:
                        old_mod = str(old_payload.get("module") or "Core")
                        pair = _ensure_mod_mutable(old_app, old_mod)
                        if pair is not None:
                            pair[1].reports.pop(old_name, None)
                elif old_kind in ("fixture_json", "custom_json"):
                    cust_changed = True
                elif old_kind == "hooks":
                    hooks_changed = True

            for p in deleted:
                _remove_old_entry(p)

            for p, (app_name, fkind, payload) in parsed_updates.items():
                _remove_old_entry(p)
                file_index[p] = (app_name, fkind)
                file_payloads[p] = payload
                if fkind == "doctype_json" and payload.get("name"):
                    dto_changed = True
                    schema = DocTypeSchema.from_dict(payload)
                    doctypes[schema.name] = schema
                    doctype_lookup[schema.name.lower().strip()] = schema.name
                    pair = _ensure_mod_mutable(app_name, schema.module)
                    if pair is not None:
                        pair[1].doctypes[schema.name] = schema
                elif fkind == "report_json" and payload.get("name"):
                    dto_changed = True
                    rep = ReportInfo.from_dict(payload)
                    pair = _ensure_mod_mutable(app_name, rep.module)
                    if pair is not None:
                        pair[1].reports[rep.name] = rep
                elif fkind in ("fixture_json", "custom_json"):
                    cust_changed = True
                elif fkind == "hooks":
                    hooks_changed = True

            if dto_changed:
                self._dto_rev += 1
                for app_obj in apps.values():
                    for mod_obj in app_obj.modules.values():
                        mod_obj.doctypes = OrderedDict(sorted(mod_obj.doctypes.items()))
                        mod_obj.reports = OrderedDict(sorted(mod_obj.reports.items()))
                doctype_lookup = OrderedDict(sorted(doctype_lookup.items()))
            if cust_changed:
                self._cust_rev += 1
            if hooks_changed:
                self._hooks_rev += 1

            new_snap = BenchSnapshot(
                discovery=disc,
                apps=apps,
                doctypes=doctypes,
                doctype_lookup=doctype_lookup,
                file_index=file_index,
                file_payloads=file_payloads,
                dto_revision=self._dto_rev,
                customization_revision=self._cust_rev,
                hooks_revision=self._hooks_rev,
                buffer_revision=self._buf_rev,
            )
            self._snapshot = self._apply_live_buffers_to_snapshot(new_snap, bump_dto=False)
            self._reconcile_py_index_incremental(
                disc=disc,
                allowed_roots=allowed_roots,
                deleted=deleted,
                parsed_updates=parsed_updates,
            )
            self._last_refresh_ts = time.monotonic()
            return self._snapshot

    def refresh_if_stale(self, ttl_seconds: float = 2.0) -> BenchSnapshot:
        with self._lock:
            if not self._workspace_roots:
                return self._snapshot
            if (time.monotonic() - self._last_refresh_ts) >= ttl_seconds:
                return self.initialize(self._workspace_roots, self._configured_bench_path)
            return self._snapshot

    def set_buffer(
        self,
        path_or_uri: str,
        text: str,
        language_id: str,
        version: int | None = None,
    ) -> None:
        with self._lock:
            norm = normalize_path(path_or_uri)
            self._buffers[norm] = LiveBuffer(
                path=norm,
                uri=path_or_uri,
                language_id=language_id,
                text=text,
                version=version,
            )
            self._buf_rev += 1
            _, fkind = self._classify_buffer_path(norm, self._snapshot)
            if fkind in ("fixture_json", "custom_json"):
                self._cust_rev += 1
            elif fkind == "hooks":
                self._hooks_rev += 1

            new_snap, dto_changed = self._with_doctype_overlay(
                self._snapshot, norm, text, bump_dto=True
            )
            if not dto_changed:
                new_snap = replace(
                    self._snapshot,
                    customization_revision=self._cust_rev,
                    hooks_revision=self._hooks_rev,
                    buffer_revision=self._buf_rev,
                )
            else:
                new_snap = replace(
                    new_snap,
                    customization_revision=self._cust_rev,
                    hooks_revision=self._hooks_rev,
                    buffer_revision=self._buf_rev,
                )
            self._snapshot = new_snap

    def remove_buffer(self, path_or_uri: str) -> None:
        with self._lock:
            norm = normalize_path(path_or_uri)
            removed = self._buffers.pop(norm, None)
            if removed is None:
                return
            self._buf_rev += 1
            _, fkind = self._classify_buffer_path(norm, self._snapshot)
            if fkind in ("fixture_json", "custom_json"):
                self._cust_rev += 1
            elif fkind == "hooks":
                self._hooks_rev += 1

            new_snap = self._snapshot
            if fkind == "doctype_json":
                if os.path.isfile(norm):
                    try:
                        text = safe_read_text(norm, self._allowed_roots())
                        new_snap, _ = self._with_doctype_overlay(
                            self._snapshot, norm, text, bump_dto=True
                        )
                    except (OSError, SensitivePathError, FileTooLargeError):
                        pass
                else:
                    new_snap = self._without_doctype_overlay(self._snapshot, norm)

            self._snapshot = replace(
                new_snap,
                customization_revision=self._cust_rev,
                hooks_revision=self._hooks_rev,
                buffer_revision=self._buf_rev,
            )

    def get_buffer_info(self, path: str) -> LiveBuffer | None:
        """Return active LiveBuffer metadata/text for *path* under lock, if present."""
        with self._lock:
            norm = normalize_path(path)
            if is_sensitive_path(norm, ()):
                return None
            return self._buffers.get(norm)

    def get_buffer_text(self, path: str) -> str | None:
        """Return live unsaved editor buffer text for *path*, or None if not open/modified."""
        with self._lock:
            norm = normalize_path(path)
            if is_sensitive_path(norm, ()):
                return None
            buf = self._buffers.get(norm)
            return buf.text if buf is not None else None

    def get_text(self, path: str) -> tuple[str, str]:
        with self._lock:
            allowed = self._allowed_roots()
            resolved = assert_path_allowed(path, allowed)
            buf = self._buffers.get(resolved)
            if buf is not None:
                return buf.text, "live_editor"
            return safe_read_text(resolved, allowed), "disk"

    def get_snapshot(self) -> BenchSnapshot:
        with self._lock:
            return self._snapshot

    def search_doctypes(self, query: str, max_count: int = 10) -> list[str]:
        with self._lock:
            normalized_query = query.lower().strip()
            prefix_hits: list[str] = []
            contains_hits: list[str] = []
            for norm_name, canonical in self._snapshot.doctype_lookup.items():
                if norm_name.startswith(normalized_query):
                    prefix_hits.append(canonical)
                elif normalized_query and normalized_query in norm_name:
                    contains_hits.append(canonical)
            return (prefix_hits + contains_hits)[:max_count]

    def get_doctype(self, name: str) -> DocTypeSchema | None:
        with self._lock:
            dt = self._snapshot.doctypes.get(name)
            if dt is not None:
                return dt
            canonical = self._snapshot.doctype_lookup.get(name.lower().strip())
            return self._snapshot.doctypes.get(canonical) if canonical else None

    def close(self) -> None:
        with self._lock:
            if self._cache is not None:
                self._cache.close()
                self._cache = None

    @staticmethod
    def _infer_dotted_module(file_path: str, app_paths: dict[str, str]) -> str | None:
        norm = pathlib.Path(normalize_path(file_path))
        for app_path in app_paths.values():
            app_root = pathlib.Path(normalize_path(app_path))
            try:
                rel = norm.relative_to(app_root)
            except ValueError:
                continue
            parts = list(rel.parts)
            if not parts:
                return None
            if parts[-1] == "__init__.py":
                parts = parts[:-1]
            else:
                parts[-1] = pathlib.Path(parts[-1]).stem
            return ".".join(parts)
        return None

    @classmethod
    def _summarize_python_text(
        cls,
        code: str,
        fpath: str,
        app_name: str,
        app_paths: dict[str, str],
        py_ver: tuple[int, int],
    ) -> dict[str, Any]:
        from .parso_analyzer import analyze_python

        analysis = analyze_python(code, file_path=fpath, py_version=py_ver)
        mod_dotted = cls._infer_dotted_module(fpath, app_paths)
        wl: list[dict[str, Any]] = []
        all_funcs = list(analysis.functions) + [
            m for c in analysis.classes for m in c.methods
        ]
        for fn in all_funcs:
            if not fn.is_whitelisted:
                continue
            dotted = f"{mod_dotted}.{fn.qualname}" if mod_dotted else fn.qualname
            wl.append(
                {
                    "d": dotted,
                    "q": fn.qualname,
                    "l": fn.line,
                    "g": bool(fn.allow_guest),
                    "p": [
                        {
                            "n": p.name,
                            "a": p.annotation,
                            "df": p.default,
                            "k": p.kind,
                        }
                        for p in fn.params
                    ],
                    "doc": fn.docstring,
                }
            )
        dt_calls = [
            {
                "c": call.callee,
                "dt": call.doctype_arg,
                "f": list(call.field_args),
                "ff": [[dt_o, fn_o] for dt_o, fn_o in call.filter_field_targets],
                "l": call.line,
            }
            for call in analysis.frappe_calls
            if call.doctype_arg or call.filter_field_targets
        ]
        has_exec = any(fn.name == "execute" for fn in analysis.functions)
        return {
            "app": app_name,
            "mod": mod_dotted,
            "wl": wl,
            "calls": dt_calls,
            "has_exec": has_exec,
        }

    def _reconcile_py_index_incremental(
        self,
        *,
        disc: BenchDiscovery,
        allowed_roots: tuple[str, ...],
        deleted: Sequence[str],
        parsed_updates: dict[str, tuple[str, str, dict[str, Any]]],
    ) -> None:
        with self._py_index_lock:
            if not self._py_index_ready or self._cache is None:
                return
            py_upserts: list[tuple[str, str, int, int, str]] = []
            py_deleted: list[str] = []
            for p in deleted:
                if p in self._py_index_mem:
                    self._py_index_mem.pop(p, None)
                    py_deleted.append(p)
            for p, (app_name, fkind, _payload) in parsed_updates.items():
                if fkind != "python":
                    if p in self._py_index_mem:
                        self._py_index_mem.pop(p, None)
                        py_deleted.append(p)
                    continue
                stat_tuple = self._file_stats.get(p)
                if stat_tuple is None:
                    continue
                _, _, mtime_ns, fsize = stat_tuple
                try:
                    text = safe_read_text(p, allowed_roots)
                except (OSError, SensitivePathError, FileTooLargeError):
                    continue
                summary = self._summarize_python_text(
                    text, p, app_name, disc.app_paths, disc.python_version
                )
                summary_json = json.dumps(summary, separators=(",", ":"))
                self._py_index_mem[p] = (app_name, mtime_ns, fsize, summary)
                py_upserts.append((p, app_name, mtime_ns, fsize, summary_json))
            if py_upserts or py_deleted:
                self._cache.apply_py_delta(py_upserts, py_deleted, active_apps=disc.app_order)

    def build_python_index(self) -> int:
        """Stage-2 Python AST index persisted in SQLite py_index table."""
        with self._py_index_lock:
            with self._lock:
                snap = self._snapshot
                disc = snap.discovery
                cache = self._cache
                file_stats = dict(self._file_stats)
                allowed_roots = self._allowed_roots(disc)
            if cache is None or disc.mode == "none":
                self._py_index_mem = {}
                self._py_index_ready = True
                return 0

            cached_rows = cache.load_all_py_index()
            py_files = {
                fpath: meta
                for fpath, meta in snap.file_index.items()
                if meta[1] == "python"
            }
            deleted_paths = [p for p in cached_rows.keys() if p not in py_files]
            upserts: list[tuple[str, str, int, int, str]] = []
            mem: dict[str, tuple[str, int, int, dict[str, Any]]] = {}

            for fpath, (app_name, _fkind) in sorted(py_files.items()):
                stat_entry = file_stats.get(fpath)
                if stat_entry is None:
                    try:
                        st = os.stat(fpath)
                        mtime_ns, fsize = st.st_mtime_ns, st.st_size
                    except OSError:
                        continue
                else:
                    _, _, mtime_ns, fsize = stat_entry

                cached = cached_rows.get(fpath)
                if (
                    cached is not None
                    and cached[0] == app_name
                    and cached[1] == mtime_ns
                    and cached[2] == fsize
                ):
                    try:
                        summary = json.loads(cached[3])
                        mem[fpath] = (app_name, mtime_ns, fsize, summary)
                        continue
                    except ValueError:
                        pass

                try:
                    text = safe_read_text(fpath, allowed_roots)
                except (OSError, SensitivePathError, FileTooLargeError):
                    continue
                summary = self._summarize_python_text(
                    text, fpath, app_name, disc.app_paths, disc.python_version
                )
                summary_json = json.dumps(summary, separators=(",", ":"))
                upserts.append((fpath, app_name, mtime_ns, fsize, summary_json))
                mem[fpath] = (app_name, mtime_ns, fsize, summary)

            if upserts or deleted_paths or cached_rows:
                cache.apply_py_delta(upserts, deleted_paths, active_apps=disc.app_order)
            self._py_index_mem = mem
            self._py_index_ready = True
            return len(mem)

    def get_whitelisted_apis(
        self,
        *,
        query: str = "",
        app: str | None = None,
        allow_guest_only: bool = False,
    ) -> list[WhitelistedApiInfo]:
        """Return indexed @frappe.whitelist() endpoints merged with live editor buffers."""
        if not self._py_index_ready:
            self.build_python_index()

        with self._lock:
            snap = self._snapshot
            buffers = dict(self._buffers)

        with self._py_index_lock:
            entries = dict(self._py_index_mem)

        # Overlay unsaved live .py buffers without mutating SQLite
        for norm_path, buf in buffers.items():
            app_name, fkind = self._classify_buffer_path(norm_path, snap)
            if app_name is None or fkind != "python":
                continue
            summary = self._summarize_python_text(
                buf.text,
                norm_path,
                app_name,
                snap.discovery.app_paths,
                snap.discovery.python_version,
            )
            entries[norm_path] = (app_name, 0, len(buf.text), summary)

        q = query.lower().strip()
        results: list[WhitelistedApiInfo] = []
        for fpath in sorted(entries.keys()):
            app_name, _mtime, _size, summary = entries[fpath]
            if app and app_name != app:
                continue
            for item in summary.get("wl") or []:
                allow_guest = bool(item.get("g"))
                if allow_guest_only and not allow_guest:
                    continue
                dotted = str(item.get("d") or "")
                docstring = item.get("doc")
                if q and q not in dotted.lower() and q not in (docstring or "").lower():
                    continue
                results.append(
                    WhitelistedApiInfo(
                        dotted_path=dotted,
                        app_name=app_name,
                        file_path=fpath,
                        line=int(item.get("l") or 1),
                        params=tuple(item.get("p") or ()),
                        allow_guest=allow_guest,
                        docstring=docstring,
                    )
                )
        return results

    def get_available_sites(self) -> list[str]:
        """Return site directory names containing site_config.json without reading secrets."""
        disc = self.get_snapshot().discovery
        if disc.mode != "bench" or not disc.sites_dir or not os.path.isdir(disc.sites_dir):
            return []
        sites: list[str] = []
        try:
            for entry in os.scandir(disc.sites_dir):
                if not entry.is_dir() or entry.name.startswith("."):
                    continue
                if entry.name in ("assets", "__pycache__"):
                    continue
                if os.path.isfile(os.path.join(entry.path, "site_config.json")):
                    sites.append(entry.name)
        except OSError:
            return []
        sites.sort()
        return sites

    def parse_patches_txt(self, app_name: str) -> set[str]:
        """Parse <app_pkg>/patches.txt (including live buffer) into registered patch identifiers."""
        snap = self.get_snapshot()
        app_info = snap.apps.get(app_name)
        if app_info is None:
            return set()
        patches_path = os.path.join(app_info.path, app_name, "patches.txt")
        try:
            text, _ = self.get_text(patches_path)
        except (OSError, SensitivePathError, FileTooLargeError):
            return set()
        registered: set[str] = set()
        for raw_line in text.splitlines():
            clean = raw_line.split("#", 1)[0].strip()
            if not clean:
                continue
            if clean.startswith("[") and clean.endswith("]"):
                continue
            registered.add(clean)
        return registered

    def get_doctype_graph(
        self,
        doctype: str,
        schema_merger: Any = None,
        hooks: Any = None,
    ) -> dict[str, Any] | None:
        """Return outgoing links, incoming links, and customization/hook metadata for *doctype*."""
        from .hooks_evaluator import evaluate_bench_hooks, get_doctype_hooks
        from .schema_merger import SchemaMerger

        hooks_obj = hooks or evaluate_bench_hooks(self)
        merger = schema_merger or SchemaMerger(self, hooks=hooks_obj)
        eff = merger.get_effective_doctype(doctype)
        if eff is None:
            return None

        snap = self.get_snapshot()
        base = self.get_doctype(eff.name)
        outgoing: list[dict[str, Any]] = []
        for fobj in eff.fields.values():
            if fobj.fieldtype in ("Link", "Table", "Table MultiSelect") and fobj.options:
                outgoing.append(
                    {
                        "fieldname": fobj.fieldname,
                        "label": fobj.label,
                        "fieldtype": fobj.fieldtype,
                        "target_doctype": fobj.options.strip(),
                        "source": fobj.source,
                        "is_custom": fobj.is_custom,
                    }
                )
            elif fobj.fieldtype == "Dynamic Link" and fobj.options:
                ctrl_field = eff.fields.get(fobj.options.strip())
                outgoing.append(
                    {
                        "fieldname": fobj.fieldname,
                        "label": fobj.label,
                        "fieldtype": fobj.fieldtype,
                        "target_doctype": (
                            ctrl_field.default.strip()
                            if ctrl_field and isinstance(ctrl_field.default, str) and ctrl_field.default.strip()
                            else f"Dynamic ({fobj.options})"
                        ),
                        "options_field": fobj.options,
                        "source": fobj.source,
                        "is_custom": fobj.is_custom,
                    }
                )

        incoming: list[dict[str, Any]] = []
        for dt_name, dt_schema in sorted(snap.doctypes.items()):
            dt_eff = merger.get_effective_doctype(dt_name, include_child_tables=False)
            fields_iter = dt_eff.fields.values() if dt_eff is not None else dt_schema.fields.values()
            eff_fields = dt_eff.fields if dt_eff is not None else dt_schema.fields
            for fobj in fields_iter:
                if fobj.fieldtype in ("Link", "Table", "Table MultiSelect") and fobj.options == eff.name:
                    incoming.append(
                        {
                            "source_doctype": dt_name,
                            "app": dt_schema.app_name,
                            "fieldname": fobj.fieldname,
                            "fieldtype": fobj.fieldtype,
                            "source": fobj.source,
                            "is_custom": fobj.is_custom,
                        }
                    )
                elif fobj.fieldtype == "Dynamic Link" and fobj.options:
                    ctrl_field = eff_fields.get(fobj.options.strip())
                    if ctrl_field is not None and ctrl_field.default == eff.name:
                        incoming.append(
                            {
                                "source_doctype": dt_name,
                                "app": dt_schema.app_name,
                                "fieldname": fobj.fieldname,
                                "fieldtype": fobj.fieldtype,
                                "source": fobj.source,
                                "is_custom": fobj.is_custom,
                            }
                        )
            for link_meta in dt_schema.links:
                if isinstance(link_meta, dict) and link_meta.get("link_doctype") == eff.name:
                    incoming.append(
                        {
                            "source_doctype": dt_name,
                            "app": dt_schema.app_name,
                            "fieldname": link_meta.get("link_fieldname") or "",
                            "fieldtype": "DocType Link",
                            "source": "base",
                            "is_custom": False,
                        }
                    )

        custom_by_app: dict[str, int] = {}
        for fobj in eff.fields.values():
            if fobj.is_custom and fobj.source_app:
                custom_by_app[fobj.source_app] = custom_by_app.get(fobj.source_app, 0) + 1

        hook_summary = get_doctype_hooks(hooks_obj, eff.name)
        return {
            "center": {
                "doctype": eff.name,
                "app": eff.app_name,
                "module": eff.module,
                "dir_path": base.dir_path if base else "",
                "json_path": base.json_path if base else "",
                "istable": eff.istable,
                "issingle": eff.issingle,
                "is_submittable": eff.is_submittable,
                "is_tree": eff.is_tree,
                "field_count": len(
                    [f for f in eff.fields.values() if f.fieldtype not in ("Section Break", "Column Break", "Tab Break", "Fold")]
                ),
            },
            "outgoing": outgoing,
            "incoming": incoming,
            "customizations": {
                "custom_fields_by_app": custom_by_app,
                "property_setter_count": len(eff.property_overrides),
                "doc_events_count": len(hook_summary["doc_events"]),
                "override_count": len(hook_summary["override_doctype_class"]),
                "client_script_count": len(hook_summary["doctype_js"]) + len(hook_summary["doctype_list_js"]),
            },
            "hooks": hook_summary,
        }

    def find_field_usages(
        self,
        doctype: str,
        fieldname: str,
        schema_merger: Any = None,
        hooks: Any = None,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> dict[str, Any]:
        """Search schema expressions, Custom Fields, Property Setters, Python, JS, and Reports for *doctype.fieldname*."""
        from .hooks_evaluator import evaluate_bench_hooks, get_doctype_hooks
        from .js_analyzer import analyze_js
        from .schema_merger import SchemaMerger

        hooks_obj = hooks or evaluate_bench_hooks(self)
        merger = schema_merger or SchemaMerger(self, hooks=hooks_obj)
        snap = self.get_snapshot()
        usages: list[dict[str, Any]] = []

        eff_target = merger.get_effective_doctype(doctype)
        canon_dt = eff_target.name if eff_target else doctype

        # 1. Schema definitions, Custom Fields, Property Setters, fetch_from, depends_on
        if eff_target is not None:
            fobj = eff_target.fields.get(fieldname)
            if fobj is not None:
                usages.append(
                    {
                        "kind": "field_definition",
                        "doctype": canon_dt,
                        "fieldname": fieldname,
                        "fieldtype": fobj.fieldtype,
                        "source": fobj.source,
                    }
                )
            for po in eff_target.property_overrides:
                if po.field_name == fieldname:
                    usages.append(
                        {
                            "kind": "property_setter",
                            "app": po.app_name,
                            "doctype": canon_dt,
                            "fieldname": fieldname,
                            "property": po.property_name,
                            "value": po.new_value,
                        }
                    )

        for dt_name, dt_schema in sorted(snap.doctypes.items()):
            dt_eff = merger.get_effective_doctype(dt_name, include_child_tables=False)
            fields_iter = dt_eff.fields.values() if dt_eff is not None else dt_schema.fields.values()
            for f in fields_iter:
                if dt_name == canon_dt:
                    for attr in ("depends_on", "mandatory_depends_on", "read_only_depends_on"):
                        expr = getattr(f, attr, None)
                        if isinstance(expr, str) and re.search(rf"\b{re.escape(fieldname)}\b", expr):
                            usages.append(
                                {
                                    "kind": f"schema_{attr}",
                                    "doctype": dt_name,
                                    "fieldname": f.fieldname,
                                    "expression": expr,
                                    "file": dt_schema.json_path,
                                }
                            )
                if f.fetch_from and "." in f.fetch_from:
                    link_fname, fetched_col = f.fetch_from.split(".", 1)
                    if fetched_col.strip() == fieldname:
                        link_field = (dt_eff.fields if dt_eff else dt_schema.fields).get(link_fname.strip())
                        if link_field is not None and link_field.options == canon_dt:
                            usages.append(
                                {
                                    "kind": "fetch_from",
                                    "doctype": dt_name,
                                    "fieldname": f.fieldname,
                                    "fetch_from": f.fetch_from,
                                    "file": dt_schema.json_path,
                                }
                            )

        # 2. Controller, override, and doc_event files for canon_dt
        dt_hooks = get_doctype_hooks(hooks_obj, canon_dt)
        dt_related_files: set[str] = set()
        base_dt = self.get_doctype(canon_dt)
        if base_dt is not None:
            ctrl_py = normalize_path(os.path.join(base_dt.dir_path, f"{scrub(canon_dt)}.py"))
            dt_related_files.add(ctrl_py)
            ctrl_js = normalize_path(os.path.join(base_dt.dir_path, f"{scrub(canon_dt)}.js"))
            dt_related_files.add(ctrl_js)
        for ov in dt_hooks["override_doctype_class"]:
            res = merger.dep_inspector.resolve_symbol(ov["target"])
            if res.get("found") and res.get("file_path"):
                dt_related_files.add(normalize_path(res["file_path"]))
        for de in dt_hooks["doc_events"]:
            res = merger.dep_inspector.resolve_symbol(de["target"])
            if res.get("found") and res.get("file_path"):
                dt_related_files.add(normalize_path(res["file_path"]))
        for js_hook in dt_hooks["doctype_js"]:
            app_obj = snap.apps.get(js_hook["app"])
            if app_obj is not None:
                dt_related_files.add(
                    normalize_path(os.path.join(app_obj.path, js_hook["app"], js_hook["target"]))
                )

        # Ensure python index ready
        if not self._py_index_ready:
            self.build_python_index()

        field_attr_re = re.compile(rf"(?:\.{re.escape(fieldname)}\b|[\"']{re.escape(fieldname)}[\"'])")
        tab_dt_needle = f"tab{canon_dt}"

        with self._py_index_lock:
            py_entries = dict(self._py_index_mem)

        # 3. Scan Python files (indexed calls + controller/report attribute checks)
        for fpath, (app_name, fkind) in sorted(snap.file_index.items()):
            if fkind == "python":
                entry = py_entries.get(fpath)
                matched_lines: set[int] = set()
                if entry is not None:
                    for call in entry[3].get("calls") or []:
                        if call.get("dt") == canon_dt and fieldname in (call.get("f") or ()):
                            ln = int(call.get("l") or 1)
                            matched_lines.add(ln)
                            usages.append(
                                {
                                    "kind": "python_call",
                                    "app": app_name,
                                    "callee": call.get("c"),
                                    "file": fpath,
                                    "line": ln,
                                }
                            )
                        for dt_o, fn_o in call.get("ff") or []:
                            if dt_o == canon_dt and fn_o == fieldname:
                                ln = int(call.get("l") or 1)
                                if ln not in matched_lines:
                                    matched_lines.add(ln)
                                    usages.append(
                                        {
                                            "kind": "python_filter",
                                            "app": app_name,
                                            "callee": call.get("c"),
                                            "file": fpath,
                                            "line": ln,
                                        }
                                    )
                is_report_py = "/report/" in fpath.replace("\\", "/").lower()
                if fpath in dt_related_files or is_report_py:
                    try:
                        text, _ = self.get_text(fpath)
                    except (OSError, SensitivePathError, FileTooLargeError):
                        continue
                    if is_report_py and canon_dt not in text and tab_dt_needle not in text:
                        continue
                    for idx, ln_text in enumerate(text.splitlines(), start=1):
                        if idx in matched_lines:
                            continue
                        if field_attr_re.search(ln_text):
                            usages.append(
                                {
                                    "kind": "report_python" if is_report_py else "python_attribute",
                                    "app": app_name,
                                    "file": fpath,
                                    "line": idx,
                                    "snippet": ln_text.strip()[:120],
                                }
                            )
            elif fkind == "js":
                try:
                    text, _ = self.get_text(fpath)
                except (OSError, SensitivePathError, FileTooLargeError):
                    continue
                if fieldname not in text:
                    continue
                js_res = analyze_js(text, file_path=fpath)
                has_dt = any(h.doctype == canon_dt for h in js_res.form_handlers) or any(
                    c.doctype_arg == canon_dt for c in js_res.calls
                )
                if has_dt or fpath in dt_related_files:
                    for idx, ln_text in enumerate(text.splitlines(), start=1):
                        if field_attr_re.search(ln_text):
                            usages.append(
                                {
                                    "kind": "js_usage",
                                    "app": app_name,
                                    "file": fpath,
                                    "line": idx,
                                    "snippet": ln_text.strip()[:120],
                                }
                            )
            elif fkind == "report_json":
                try:
                    text, _ = self.get_text(fpath)
                    raw_rep = json.loads(text)
                except (OSError, ValueError, SensitivePathError, FileTooLargeError):
                    continue
                if not isinstance(raw_rep, dict):
                    continue
                query_sql = str(raw_rep.get("query") or "")
                ref_dt = raw_rep.get("ref_doctype")
                if (ref_dt == canon_dt or tab_dt_needle in query_sql) and re.search(
                    rf"\b{re.escape(fieldname)}\b", query_sql
                ):
                    usages.append(
                        {
                            "kind": "report_query",
                            "app": app_name,
                            "report": raw_rep.get("report_name") or os.path.basename(fpath),
                            "file": fpath,
                            "line": 1,
                            "snippet": query_sql.strip()[:120],
                        }
                    )
            elif fkind == "report_sql":
                try:
                    text, _ = self.get_text(fpath)
                except (OSError, SensitivePathError, FileTooLargeError):
                    continue
                if tab_dt_needle in text and re.search(rf"\b{re.escape(fieldname)}\b", text):
                    for idx, ln_text in enumerate(text.splitlines(), start=1):
                        if re.search(rf"\b{re.escape(fieldname)}\b", ln_text):
                            usages.append(
                                {
                                    "kind": "report_sql",
                                    "app": app_name,
                                    "file": fpath,
                                    "line": idx,
                                    "snippet": ln_text.strip()[:120],
                                }
                            )

        total = len(usages)
        page = usages[offset : offset + limit]
        return {
            "doctype": canon_dt,
            "fieldname": fieldname,
            "total_count": total,
            "offset": offset,
            "limit": limit,
            "truncated": offset + len(page) < total,
            "usages": page,
        }

    def explain_permission_chain(
        self,
        doctype: str,
        schema_merger: Any = None,
        hooks: Any = None,
    ) -> dict[str, Any] | None:
        """Aggregate DocType permissions, permlevels, Custom DocPerms, hooks, and User Permission links."""
        from .hooks_evaluator import evaluate_bench_hooks, get_doctype_hooks
        from .schema_merger import SchemaMerger

        hooks_obj = hooks or evaluate_bench_hooks(self)
        merger = schema_merger or SchemaMerger(self, hooks=hooks_obj)
        eff = merger.get_effective_doctype(doctype, include_child_tables=False)
        if eff is None:
            return None

        snap = self.get_snapshot()
        permlevels: dict[int, list[str]] = {}
        user_perm_links: list[dict[str, Any]] = []
        for fobj in eff.fields.values():
            if fobj.fieldtype in ("Section Break", "Column Break", "Tab Break", "Fold"):
                continue
            if fobj.permlevel:
                permlevels.setdefault(fobj.permlevel, []).append(fobj.fieldname)
            if fobj.fieldtype == "Link" and fobj.options:
                user_perm_links.append(
                    {
                        "fieldname": fobj.fieldname,
                        "target_doctype": fobj.options,
                        "ignore_user_permissions": bool(
                            getattr(fobj, "ignore_user_permissions", False)
                        ),
                    }
                )

        # Check Custom DocPerm entries exported in fixtures
        custom_docperms: list[dict[str, Any]] = []
        for fpath, (app_name, fkind) in sorted(snap.file_index.items()):
            if fkind != "fixture_json":
                continue
            try:
                raw = json.loads(self.get_text(fpath)[0])
            except (OSError, ValueError, SensitivePathError, FileTooLargeError):
                continue
            records = raw if isinstance(raw, list) else ([raw] if isinstance(raw, dict) else [])
            for rec in records:
                if (
                    isinstance(rec, dict)
                    and rec.get("doctype") == "Custom DocPerm"
                    and rec.get("parent") == eff.name
                ):
                    custom_docperms.append({"app": app_name, "file": fpath, **rec})

        dt_hooks = get_doctype_hooks(hooks_obj, eff.name)
        return {
            "doctype": eff.name,
            "app": eff.app_name,
            "istable": eff.istable,
            "is_submittable": eff.is_submittable,
            "base_permissions": eff.permissions,
            "custom_docperms": custom_docperms,
            "permlevel_fields": {str(k): v for k, v in sorted(permlevels.items())},
            "permission_query_conditions": dt_hooks["permission_query_conditions"],
            "has_permission": dt_hooks["has_permission"],
            "user_permission_link_fields": user_perm_links,
        }

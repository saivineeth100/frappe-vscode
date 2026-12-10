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
from typing import Any, Literal

from .python_source import PythonSource, python_source

from .models import (
    CACHE_SCHEMA_VERSION,
    AppInfo,
    BenchDiscovery,
    BenchSnapshot,
    DocTypeField,
    DocTypeSchema,
    HookRegistrationUsage,
    LiveBuffer,
    ModuleInfo,
    PythonSymbolNode,
    PythonTreeNode,
    ReportInfo,
    TracedHookCallSite,
    TracedHookInfo,
    WhitelistedApiInfo,
    scrub,
)
from .registry import (
    DEFAULT_REGISTRY,
    HookShape,
    LAYOUT_FIELD_TYPES,
    VersionedRegistry,
    get_registry,
    parse_frappe_version,
)
from .security import (
    FileTooLargeError,
    SensitivePathError,
    assert_path_allowed,
    is_sensitive_path,
    normalize_path,
    safe_read_text,
)

CORE_APPS = frozenset({"frappe", "erpnext", "hrms"})


def classify_app_kind(
    app_name: str, discovery: BenchDiscovery
) -> Literal["installed", "custom"]:
    """Classify an app as 'installed' (core/external) vs 'custom' (workspace app)."""
    if app_name in CORE_APPS:
        return "installed"
    app_path = discovery.app_paths.get(app_name)
    if not app_path:
        return "custom"
    norm_app = normalize_path(app_path)
    norm_ws = [normalize_path(w) for w in discovery.workspace_roots if w]

    def _is_in_ws(path_str: str) -> bool:
        for ws in norm_ws:
            try:
                if os.path.commonpath([path_str, ws]) == ws:
                    return True
            except ValueError:
                continue
        return False

    if discovery.mode == "single_app":
        return "custom" if _is_in_ws(norm_app) else "installed"

    if discovery.mode == "bench" and discovery.bench_root:
        norm_bench = normalize_path(discovery.bench_root)
        bench_is_ws = any(
            ws == norm_bench or (os.path.commonpath([norm_bench, ws]) == ws if norm_ws else False)
            for ws in norm_ws
        )
        if not bench_is_ws and norm_ws:
            return "custom" if _is_in_ws(norm_app) else "installed"

    return "custom"


def _flatten_hook_targets(val: Any, limit: int = 15) -> list[str]:
    out: list[str] = []

    def _walk(item: Any) -> None:
        if len(out) >= limit:
            return
        if isinstance(item, str):
            if item not in out:
                out.append(item)
        elif isinstance(item, (list, tuple)):
            for sub in item:
                _walk(sub)
        elif isinstance(item, dict):
            for sub in item.values():
                _walk(sub)

    _walk(val)
    return out


def _summarize_hooks_py_text(
    code: str,
    fpath: str,
    app_name: str,
    app_version: str | None,
    py_ver: tuple[int, int],
    registry: VersionedRegistry | None = None,
) -> list[dict[str, Any]]:
    from .hooks_evaluator import _find_hook_line, evaluate_hooks_text

    reg = registry or DEFAULT_REGISTRY
    hooks_dict, _ = evaluate_hooks_text(
        code,
        app_name=app_name,
        file_path=fpath,
        app_version=app_version,
        py_version=py_ver,
        include_all=True,
        registry=reg,
    )
    usages: list[dict[str, Any]] = []
    for hook_name, val in hooks_dict.items():
        if hook_name.startswith("_"):
            continue
        spec = reg.hooks.get(hook_name)
        shape = spec.shape if spec is not None else None
        doctypes: list[str] = []
        targets: list[str] = []

        if shape in (HookShape.DOC_EVENTS, HookShape.DOCTYPE_CLASS_MAP, HookShape.DOCTYPE_CALLABLE_MAP, HookShape.DOCTYPE_ASSET_MAP) and isinstance(val, dict):
            doctypes = [str(k) for k in val.keys() if isinstance(k, str) and k != "*"]
            targets = _flatten_hook_targets(val)
        elif shape == HookShape.FIXTURES and isinstance(val, list):
            for item in val:
                if isinstance(item, str) and item not in doctypes:
                    doctypes.append(item)
                elif isinstance(item, dict):
                    dt_val = item.get("dt") or item.get("doctype")
                    if isinstance(dt_val, str) and dt_val not in doctypes:
                        doctypes.append(dt_val)
        elif shape == HookShape.DOCTYPE_LIST and isinstance(val, (list, tuple)):
            doctypes = [str(x) for x in val if isinstance(x, str) and x != "*"]
        elif isinstance(val, dict):
            doctypes = [str(k) for k in val.keys() if isinstance(k, str) and k != "*"]
            targets = _flatten_hook_targets(val)
        else:
            targets = _flatten_hook_targets(val)

        usages.append(
            {
                "h": hook_name,
                "l": _find_hook_line(code, hook_name),
                "dts": doctypes[:20],
                "t": targets[:15],
            }
        )
    return usages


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
    tree = python_source(text).tree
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
        self._python_sources: dict[str, PythonSource] = {}
        self._workspace_roots: tuple[str, ...] = ()
        self._configured_bench_path: str | None = None
        self._configured_frappe_version: str | None = None
        self._registry_override: VersionedRegistry | None = None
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

    def allowed_roots(self, discovery: BenchDiscovery | None = None) -> tuple[str, ...]:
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
        *,
        configured_frappe_version: str | None = None,
    ) -> BenchSnapshot:
        with self._lock:
            self._workspace_roots = tuple(workspace_roots)
            self._configured_bench_path = configured_bench_path
            if configured_frappe_version is not None:
                clean_ver = configured_frappe_version.strip()
                self._configured_frappe_version = (
                    None if not clean_ver or clean_ver.lower() == "auto" else clean_ver
                )
            discovery = discover_bench(workspace_roots, configured_bench_path)
            if self._configured_frappe_version is not None:
                discovery = replace(
                    discovery, configured_frappe_version=self._configured_frappe_version
                )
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
            allowed_roots = self.allowed_roots(discovery)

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
                    fpath,
                    app_name,
                    fkind,
                    mod_name,
                    allowed_roots,
                    app_paths=discovery.app_paths,
                    py_version=discovery.python_version,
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
        *,
        app_paths: dict[str, str] | None = None,
        py_version: tuple[int, int] | None = None,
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
        if fkind == "python":
            disc = self._snapshot.discovery
            paths_map = app_paths if app_paths is not None else disc.app_paths
            ver = py_version if py_version is not None else disc.python_version
            try:
                text = safe_read_text(fpath, allowed_roots)
                summary = self._summarize_python_text(
                    text, fpath, app_name, paths_map, ver
                )
                summary["module"] = module_name
                return summary
            except (OSError, SensitivePathError, FileTooLargeError):
                return {"module": module_name}
        if fkind == "js":
            paths_map = app_paths if app_paths is not None else self._snapshot.discovery.app_paths
            rel_path = self._infer_app_relative_path(fpath, app_name, paths_map)
            return {"module": module_name, "rel_path": rel_path}
        if fkind == "hooks":
            disc = self._snapshot.discovery
            ver = py_version if py_version is not None else disc.python_version
            app_ver = disc.app_versions.get(app_name)
            try:
                text = safe_read_text(fpath, allowed_roots)
                usages = _summarize_hooks_py_text(text, fpath, app_name, app_ver, ver)
                return {"module": module_name, "hook_usages": usages}
            except (OSError, SensitivePathError, FileTooLargeError):
                return {"module": module_name, "hook_usages": []}
        return {"module": module_name}

    @staticmethod
    def _infer_app_relative_path(
        file_path: str, app_name: str, app_paths: dict[str, str]
    ) -> str | None:
        app_root_str = app_paths.get(app_name)
        if not app_root_str:
            return None
        app_pkg = pathlib.Path(normalize_path(app_root_str)) / app_name
        try:
            rel = pathlib.Path(normalize_path(file_path)).relative_to(app_pkg)
            return rel.as_posix()
        except ValueError:
            return None

    @staticmethod
    def _symbols_from_py_summary(
        fpath: str, app_name: str, summary: dict[str, Any]
    ) -> dict[str, PythonSymbolNode]:
        mod_dotted = summary.get("mod") or ""
        symbols: dict[str, PythonSymbolNode] = OrderedDict()
        for fn in summary.get("fns") or []:
            fname = str(fn.get("n") or "")
            if not fname:
                continue
            dotted = f"{mod_dotted}.{fname}" if mod_dotted else fname
            symbols[fname] = PythonSymbolNode(
                name=fname,
                qualname=str(fn.get("q") or fname),
                dotted_path=dotted,
                kind="function",
                app_name=app_name,
                file_path=fpath,
                line=int(fn.get("l") or 1),
                params=tuple(fn.get("p") or ()),
                is_whitelisted=bool(fn.get("wl")),
                allow_guest=bool(fn.get("g")),
                docstring=fn.get("doc"),
            )
        for cls in summary.get("cls") or []:
            cname = str(cls.get("n") or "")
            if not cname:
                continue
            cdotted = f"{mod_dotted}.{cname}" if mod_dotted else cname
            symbols[cname] = PythonSymbolNode(
                name=cname,
                qualname=cname,
                dotted_path=cdotted,
                kind="class",
                app_name=app_name,
                file_path=fpath,
                line=int(cls.get("l") or 1),
                bases=tuple(cls.get("b") or ()),
            )
            for meth in cls.get("m") or []:
                mname = str(meth.get("n") or "")
                if not mname:
                    continue
                mqual = f"{cname}.{mname}"
                mdotted = f"{cdotted}.{mname}"
                symbols[mqual] = PythonSymbolNode(
                    name=mname,
                    qualname=mqual,
                    dotted_path=mdotted,
                    kind="method",
                    app_name=app_name,
                    file_path=fpath,
                    line=int(meth.get("l") or 1),
                    params=tuple(meth.get("p") or ()),
                    is_whitelisted=bool(meth.get("wl")),
                    allow_guest=bool(meth.get("g")),
                    docstring=meth.get("doc"),
                )
        return symbols

    @classmethod
    def _build_python_tree_and_assets(
        cls,
        discovery: BenchDiscovery,
        file_index: dict[str, tuple[str, str]],
        file_payloads: dict[str, dict[str, Any]],
        *,
        allowed_roots: tuple[str, ...] = (),
        doctypes: dict[str, DocTypeSchema] | None = None,
    ) -> tuple[
        dict[str, PythonTreeNode],
        dict[str, PythonTreeNode],
        frozenset[str],
        dict[str, TracedHookInfo],
        dict[str, tuple[str, ...]],
    ]:
        """Build full Python package/module/symbol tree, traced hooks, and JS assets."""
        from .parso_analyzer import extract_wrapper_hook_calls

        python_tree: dict[str, PythonTreeNode] = OrderedDict()
        python_modules: dict[str, PythonTreeNode] = {}
        assets_by_app: dict[str, list[str]] = {}
        app_rank = {name: idx for idx, name in enumerate(discovery.app_order)}
        app_kinds = {
            name: classify_app_kind(name, discovery) for name in discovery.app_order
        }

        wrapper_map: dict[str, tuple[int, str]] = {}
        raw_call_sites: list[tuple[int, TracedHookCallSite]] = []
        raw_usages_by_hook: dict[str, list[tuple[int, HookRegistrationUsage]]] = {}

        for app_name in discovery.app_order:
            root_node = PythonTreeNode(
                name=app_name,
                dotted_path=app_name,
                kind="package",
                app_name=app_name,
            )
            python_tree[app_name] = root_node
            python_modules[app_name] = root_node

        for fpath, (app_name, fkind) in sorted(file_index.items()):
            payload = file_payloads.get(fpath) or {}
            if fkind == "js":
                rel = payload.get("rel_path") or cls._infer_app_relative_path(
                    fpath, app_name, discovery.app_paths
                )
                if isinstance(rel, str) and rel:
                    assets_by_app.setdefault(app_name, []).append(rel)
                continue

            if fkind == "hooks":
                akind = app_kinds.get(app_name, classify_app_kind(app_name, discovery))
                rank = app_rank.get(app_name, 9999)
                for u in payload.get("hook_usages") or ():
                    if not isinstance(u, dict) or not u.get("h"):
                        continue
                    hname = str(u["h"])
                    raw_usages_by_hook.setdefault(hname, []).append(
                        (
                            rank,
                            HookRegistrationUsage(
                                hook_name=hname,
                                app_name=app_name,
                                app_kind=akind,
                                file_path=fpath,
                                line=int(u.get("l") or 1),
                                doctypes=tuple(str(d) for d in (u.get("dts") or ()) if d),
                                targets=tuple(str(t) for t in (u.get("t") or ()) if t),
                            ),
                        )
                    )
                continue

            if fkind != "python":
                continue

            mod_dotted = payload.get("mod") or cls.infer_dotted_module(
                fpath, discovery.app_paths
            )
            akind = app_kinds.get(app_name, classify_app_kind(app_name, discovery))
            rank = app_rank.get(app_name, 9999)

            for w in payload.get("hook_wrappers") or ():
                if isinstance(w, dict) and w.get("q") and mod_dotted:
                    w_dotted = f"{mod_dotted}.{w['q']}"
                    wrapper_map[w_dotted] = (int(w.get("i") or 0), str(w.get("p") or ""))

            for h_item in payload.get("hooks") or ():
                if isinstance(h_item, str) and h_item:
                    raw_call_sites.append(
                        (
                            rank,
                            TracedHookCallSite(
                                hook_name=h_item,
                                app_name=app_name,
                                app_kind=akind,
                                module=mod_dotted or app_name,
                                symbol=None,
                                file_path=fpath,
                                line=1,
                                col=0,
                            ),
                        )
                    )
                elif isinstance(h_item, dict) and h_item.get("h"):
                    raw_call_sites.append(
                        (
                            rank,
                            TracedHookCallSite(
                                hook_name=str(h_item["h"]),
                                app_name=app_name,
                                app_kind=akind,
                                module=mod_dotted or app_name,
                                symbol=h_item.get("sym"),
                                file_path=fpath,
                                line=int(h_item.get("l") or 1),
                                col=int(h_item.get("c") or 0),
                                access_kind=str(h_item.get("k") or "direct"),
                                doctypes=tuple(str(d) for d in (h_item.get("dts") or ()) if d),
                                default_raw=h_item.get("def"),
                                inferred_type=h_item.get("typ"),
                                app_name_arg=h_item.get("app"),
                                call_expr=str(h_item.get("expr") or ""),
                            ),
                        )
                    )

            if not mod_dotted:
                continue

            parts = mod_dotted.split(".")
            if not parts:
                continue
            is_init = os.path.basename(fpath).lower() == "__init__.py"

            top_name = parts[0]
            cur = python_tree.get(top_name)
            if cur is None:
                cur = PythonTreeNode(
                    name=top_name,
                    dotted_path=top_name,
                    kind="package",
                    app_name=app_name,
                )
                python_tree[top_name] = cur
                python_modules[top_name] = cur

            for idx, seg in enumerate(parts[1:], start=1):
                seg_dotted = ".".join(parts[: idx + 1])
                is_last = idx == len(parts) - 1
                child = cur.children.get(seg)
                if child is None:
                    child = PythonTreeNode(
                        name=seg,
                        dotted_path=seg_dotted,
                        kind="package" if (not is_last or is_init) else "module",
                        app_name=app_name,
                    )
                    cur.children[seg] = child
                    python_modules[seg_dotted] = child
                elif not is_last or is_init:
                    child.kind = "package"
                cur = child

            cur.file_path = fpath
            symbols = cls._symbols_from_py_summary(fpath, app_name, payload)
            if symbols:
                cur.symbols.update(symbols)

        # Cross-file wrapper call resolution pass (only on files referencing wrapper names)
        if wrapper_map and allowed_roots:
            wrapper_leaf_names = {w.rsplit(".", 1)[-1] for w in wrapper_map.keys()}
            existing_keys = {
                (s.hook_name, s.file_path, s.line, s.col) for _, s in raw_call_sites
            }
            for fpath, (app_name, fkind) in sorted(file_index.items()):
                if fkind != "python":
                    continue
                try:
                    text = safe_read_text(fpath, allowed_roots)
                except (OSError, SensitivePathError, FileTooLargeError):
                    continue
                if not any(leaf in text for leaf in wrapper_leaf_names):
                    continue
                mod_dotted = (file_payloads.get(fpath) or {}).get("mod") or cls.infer_dotted_module(
                    fpath, discovery.app_paths
                )
                akind = app_kinds.get(app_name, classify_app_kind(app_name, discovery))
                rank = app_rank.get(app_name, 9999)
                for hc in extract_wrapper_hook_calls(
                    text, fpath, wrapper_map, discovery.python_version
                ):
                    ek = (hc.hook_name, fpath, hc.line, hc.col)
                    if ek in existing_keys:
                        continue
                    existing_keys.add(ek)
                    raw_call_sites.append(
                        (
                            rank,
                            TracedHookCallSite(
                                hook_name=hc.hook_name,
                                app_name=app_name,
                                app_kind=akind,
                                module=mod_dotted or app_name,
                                symbol=hc.symbol,
                                file_path=fpath,
                                line=hc.line,
                                col=hc.col,
                                access_kind=hc.access_kind,
                                doctypes=hc.doctypes,
                                default_raw=hc.default_raw,
                                inferred_type=hc.inferred_type,
                                app_name_arg=hc.app_name_arg,
                                call_expr=hc.call_expr,
                            ),
                        )
                    )

        traced_hooks = cls._assemble_traced_hooks(
            raw_call_sites, raw_usages_by_hook, doctypes=doctypes
        )

        def _sort_tree(node: PythonTreeNode) -> None:
            node.children = OrderedDict(sorted(node.children.items()))
            for child in node.children.values():
                _sort_tree(child)

        for root_node in python_tree.values():
            _sort_tree(root_node)

        app_assets = {
            app_name: tuple(sorted(set(rels)))
            for app_name, rels in assets_by_app.items()
        }
        return (
            python_tree,
            python_modules,
            frozenset(traced_hooks.keys()),
            traced_hooks,
            app_assets,
        )

    @staticmethod
    def _assemble_traced_hooks(
        raw_call_sites: list[tuple[int, TracedHookCallSite]],
        raw_usages_by_hook: dict[str, list[tuple[int, HookRegistrationUsage]]],
        *,
        doctypes: dict[str, DocTypeSchema] | None = None,
    ) -> dict[str, TracedHookInfo]:
        by_hook: dict[str, list[tuple[int, TracedHookCallSite]]] = {}
        for rank, site in raw_call_sites:
            by_hook.setdefault(site.hook_name, []).append((rank, site))

        dt_lookup = {k.lower().strip(): k for k in (doctypes or {}).keys()}
        traced: dict[str, TracedHookInfo] = {}

        for hname in sorted(by_hook.keys()):
            sites_sorted = [
                s
                for _, s in sorted(
                    by_hook[hname],
                    key=lambda item: (item[0], item[1].file_path, item[1].line, item[1].col),
                )
            ]
            installed_sites = tuple(s for s in sites_sorted if s.app_kind == "installed")
            custom_sites = tuple(s for s in sites_sorted if s.app_kind == "custom")

            usages_sorted = [
                u
                for _, u in sorted(
                    raw_usages_by_hook.get(hname, ()),
                    key=lambda item: (item[0], item[1].file_path, item[1].line),
                )
            ]
            installed_usages = tuple(u for u in usages_sorted if u.app_kind == "installed")
            custom_usages = tuple(u for u in usages_sorted if u.app_kind == "custom")

            inferred_type = next(
                (s.inferred_type for s in sites_sorted if s.inferred_type), None
            )
            dt_names: list[str] = []
            for s in sites_sorted:
                for dt in s.doctypes:
                    canon = dt_lookup.get(dt.lower().strip(), dt) if dt_lookup else dt
                    if dt_lookup and dt.lower().strip() not in dt_lookup:
                        continue
                    if canon not in dt_names:
                        dt_names.append(canon)
            for u in usages_sorted:
                for dt in u.doctypes:
                    if dt_lookup:
                        if dt.lower().strip() not in dt_lookup:
                            continue
                        canon = dt_lookup[dt.lower().strip()]
                    else:
                        canon = dt
                    if canon not in dt_names:
                        dt_names.append(canon)

            traced[hname] = TracedHookInfo(
                name=hname,
                inferred_type=inferred_type,
                doctypes=tuple(dt_names),
                installed_call_sites=installed_sites,
                custom_call_sites=custom_sites,
                installed_usages=installed_usages,
                custom_usages=custom_usages,
            )
        return traced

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
        python_tree, python_modules, discovered_hooks, traced_hooks, app_assets = (
            self._build_python_tree_and_assets(
                discovery,
                file_index,
                file_payloads,
                allowed_roots=self.allowed_roots(discovery),
                doctypes=doctypes,
            )
        )
        return BenchSnapshot(
            discovery=discovery,
            apps=apps,
            doctypes=doctypes,
            doctype_lookup=doctype_lookup,
            file_index=file_index,
            file_payloads=file_payloads,
            python_tree=python_tree,
            python_modules=python_modules,
            discovered_hooks=discovered_hooks,
            traced_hooks=traced_hooks,
            app_assets=app_assets,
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
                python_tree=snapshot.python_tree,
                python_modules=snapshot.python_modules,
                discovered_hooks=snapshot.discovered_hooks,
                traced_hooks=snapshot.traced_hooks,
                app_assets=snapshot.app_assets,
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
            python_tree=snapshot.python_tree,
            python_modules=snapshot.python_modules,
            discovered_hooks=snapshot.discovered_hooks,
            traced_hooks=snapshot.traced_hooks,
            app_assets=snapshot.app_assets,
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

            allowed_roots = self.allowed_roots(disc)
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
                    p,
                    matched_app,
                    fkind,
                    mod_name,
                    allowed_roots,
                    app_paths=disc.app_paths,
                    py_version=disc.python_version,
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
            tree_or_assets_changed = False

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
                nonlocal dto_changed, cust_changed, hooks_changed, tree_or_assets_changed
                old_meta = file_index.pop(fpath, None)
                old_payload = file_payloads.pop(fpath, None) or {}
                if old_meta is None:
                    return
                old_app, old_kind = old_meta
                if old_kind in ("python", "js"):
                    tree_or_assets_changed = True
                if old_kind == "python" and (old_payload.get("hooks") or old_payload.get("hook_wrappers")):
                    hooks_changed = True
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
                elif fkind in ("python", "js"):
                    tree_or_assets_changed = True
                    if fkind == "python" and (payload.get("hooks") or payload.get("hook_wrappers")):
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

            if tree_or_assets_changed or hooks_changed:
                python_tree, python_modules, discovered_hooks, traced_hooks, app_assets = (
                    self._build_python_tree_and_assets(
                        disc,
                        file_index,
                        file_payloads,
                        allowed_roots=allowed_roots,
                        doctypes=doctypes,
                    )
                )
            else:
                python_tree = snap.python_tree
                python_modules = snap.python_modules
                discovered_hooks = snap.discovered_hooks
                traced_hooks = snap.traced_hooks
                app_assets = snap.app_assets

            new_snap = BenchSnapshot(
                discovery=disc,
                apps=apps,
                doctypes=doctypes,
                doctype_lookup=doctype_lookup,
                file_index=file_index,
                file_payloads=file_payloads,
                python_tree=python_tree,
                python_modules=python_modules,
                discovered_hooks=discovered_hooks,
                traced_hooks=traced_hooks,
                app_assets=app_assets,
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
            if language_id == "python" or norm.lower().endswith(".py"):
                self._python_sources[norm] = python_source(text, self._snapshot.discovery.python_version)
            else:
                self._python_sources.pop(norm, None)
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
            self._python_sources.pop(norm, None)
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
                        text = safe_read_text(norm, self.allowed_roots())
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
            allowed = self.allowed_roots()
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
            self._python_sources.clear()
            if self._cache is not None:
                self._cache.close()
                self._cache = None

    @staticmethod
    def infer_dotted_module(file_path: str, app_paths: dict[str, str]) -> str | None:
        if file_path.startswith("<"):
            return None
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

    def _summarize_python_text(
        self,
        code: str,
        fpath: str,
        app_name: str,
        app_paths: dict[str, str],
        py_ver: tuple[int, int],
    ) -> dict[str, Any]:
        from .parso_analyzer import analyze_python

        analysis = analyze_python(code, file_path=fpath, py_version=py_ver, registry=self.get_registry())
        mod_dotted = self.infer_dotted_module(fpath, app_paths)

        def _pack_params(params: Sequence[Any]) -> list[dict[str, Any]]:
            return [
                {
                    "n": p.name,
                    "a": p.annotation,
                    "df": p.default,
                    "k": p.kind,
                }
                for p in params
            ]

        fns: list[dict[str, Any]] = [
            {
                "n": fn.name,
                "q": fn.qualname,
                "l": fn.line,
                "wl": bool(fn.is_whitelisted),
                "g": bool(fn.allow_guest),
                "p": _pack_params(fn.params),
                "doc": fn.docstring,
            }
            for fn in analysis.functions
        ]
        cls_list: list[dict[str, Any]] = [
            {
                "n": c.name,
                "l": c.line,
                "b": list(c.bases),
                "m": [
                    {
                        "n": m.name,
                        "q": m.qualname,
                        "l": m.line,
                        "wl": bool(m.is_whitelisted),
                        "g": bool(m.allow_guest),
                        "p": _pack_params(m.params),
                        "doc": m.docstring,
                    }
                    for m in c.methods
                ],
            }
            for c in analysis.classes
        ]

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
                    "p": _pack_params(fn.params),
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
        hooks_payload = [
            {
                "h": hc.hook_name,
                "l": hc.line,
                "c": hc.col,
                "k": hc.access_kind,
                "sym": hc.symbol,
                "dts": list(hc.doctypes),
                "def": hc.default_raw,
                "typ": hc.inferred_type,
                "app": hc.app_name_arg,
                "expr": hc.call_expr,
            }
            for hc in analysis.hook_calls
        ]
        wrappers_payload = [
            {
                "q": hw.qualname,
                "i": hw.param_index,
                "p": hw.param_name,
                "l": hw.line,
            }
            for hw in analysis.hook_wrappers
        ]
        has_exec = any(fn.name == "execute" for fn in analysis.functions)
        return {
            "app": app_name,
            "mod": mod_dotted,
            "fns": fns,
            "cls": cls_list,
            "wl": wl,
            "calls": dt_calls,
            "hooks": hooks_payload,
            "hook_wrappers": wrappers_payload,
            "has_exec": has_exec,
        }

    def get_traced_hooks(self) -> dict[str, TracedHookInfo]:
        """Return traced hooks across the bench, overlaying live unsaved .py/hooks.py buffers."""
        with self._lock:
            snap = self._snapshot
            buffers = dict(self._buffers)

        if not buffers:
            return snap.traced_hooks

        relevant_overrides: dict[str, tuple[str, str, dict[str, Any]]] = {}
        for norm_path, buf in buffers.items():
            app_name, fkind = self._classify_buffer_path(norm_path, snap)
            if app_name is None or fkind not in ("python", "hooks"):
                continue
            if fkind == "python":
                summary = self._summarize_python_text(
                    buf.text,
                    norm_path,
                    app_name,
                    snap.discovery.app_paths,
                    snap.discovery.python_version,
                )
                relevant_overrides[norm_path] = (app_name, fkind, summary)
            elif fkind == "hooks":
                usages = _summarize_hooks_py_text(
                    buf.text,
                    norm_path,
                    app_name,
                    snap.discovery.app_versions.get(app_name),
                    snap.discovery.python_version,
                )
                relevant_overrides[norm_path] = (app_name, fkind, {"hook_usages": usages})

        if not relevant_overrides:
            return snap.traced_hooks

        merged_file_index = dict(snap.file_index)
        merged_payloads = dict(snap.file_payloads)
        for p, (app_name, fkind, payload) in relevant_overrides.items():
            merged_file_index[p] = (app_name, fkind)
            merged_payloads[p] = payload

        _, _, _, traced, _ = self._build_python_tree_and_assets(
            snap.discovery,
            merged_file_index,
            merged_payloads,
            allowed_roots=self.allowed_roots(snap.discovery),
            doctypes=snap.doctypes,
        )
        return traced

    def get_hook_info(self, hook_name: str) -> TracedHookInfo | None:
        """Return traced hook details for *hook_name*, if discovered."""
        return self.get_traced_hooks().get(hook_name)

    def set_frappe_version(self, version: str | None) -> None:
        """Override the target Frappe version used to resolve the API & hooks registry."""
        with self._lock:
            clean = (version or "").strip()
            self._configured_frappe_version = (
                None if not clean or clean.lower() == "auto" else clean
            )
            self._snapshot = replace(
                self._snapshot,
                discovery=replace(
                    self._snapshot.discovery,
                    configured_frappe_version=self._configured_frappe_version,
                ),
            )

    def set_registry_override(self, registry: VersionedRegistry | None) -> None:
        """Override the resolved registry directly (primarily for testing custom deltas)."""
        with self._lock:
            self._registry_override = registry

    def get_frappe_version(self) -> str | None:
        """Return configured Frappe version override or auto-detected ``frappe`` app version."""
        with self._lock:
            if self._configured_frappe_version:
                return self._configured_frappe_version
            disc = self._snapshot.discovery
            if disc.configured_frappe_version:
                return disc.configured_frappe_version
            return disc.app_versions.get("frappe")

    def get_frappe_major_version(self) -> int | None:
        """Return the parsed major Frappe version (or ``None`` if unknown/develop)."""
        parsed = parse_frappe_version(self.get_frappe_version())
        if parsed is None or parsed.is_develop:
            return None
        return parsed.major

    def get_registry(self) -> VersionedRegistry:
        """Return the resolved :class:`VersionedRegistry` for the active bench's Frappe version."""
        with self._lock:
            if self._registry_override is not None:
                return self._registry_override
        return get_registry(self.get_frappe_version())

    def get_known_hook_names(self) -> frozenset[str]:
        """Return built-in Frappe hook names unioned with hooks discovered via frappe.get_hooks()."""
        traced = self.get_traced_hooks()
        return self.get_registry().known_hook_names | frozenset(traced.keys())

    def get_python_tree(self) -> dict[str, PythonTreeNode]:
        """Return the hierarchical Python package/module/symbol tree for the bench."""
        return self.get_snapshot().python_tree

    def get_python_module(self, dotted_path: str) -> PythonTreeNode | None:
        """Look up a Python package or module node by dotted path (overlaying live buffers)."""
        clean = dotted_path.strip()
        if not clean:
            return None
        with self._lock:
            snap = self._snapshot
            buffers = dict(self._buffers)

        node = snap.python_modules.get(clean)
        # Overlay live unsaved .py buffer if it maps to *clean*
        for norm_path, buf in buffers.items():
            app_name, fkind = self._classify_buffer_path(norm_path, snap)
            if app_name is None or fkind != "python":
                continue
            mod_dotted = self.infer_dotted_module(norm_path, snap.discovery.app_paths)
            if mod_dotted != clean:
                continue
            summary = self._summarize_python_text(
                buf.text,
                norm_path,
                app_name,
                snap.discovery.app_paths,
                snap.discovery.python_version,
            )
            symbols = self._symbols_from_py_summary(norm_path, app_name, summary)
            return PythonTreeNode(
                name=clean.rsplit(".", 1)[-1],
                dotted_path=clean,
                kind=node.kind if node is not None else "module",
                app_name=app_name,
                file_path=norm_path,
                children=dict(node.children) if node is not None else {},
                symbols=symbols,
            )
        return node

    def complete_python_path(
        self,
        prefix: str = "",
        *,
        target_kind: str = "any",
        max_count: int = 50,
    ) -> list[dict[str, Any]]:
        """Return Python packages, modules, functions, classes, or methods matching *prefix*.

        *target_kind*: ``"any"`` | ``"callable"`` | ``"class"`` | ``"whitelisted"``.
        """
        with self._lock:
            snap = self._snapshot
            buffers = dict(self._buffers)

        # Overlay unsaved live .py buffers into an ephemeral module lookup copy if needed
        live_module_overrides: dict[str, PythonTreeNode] = {}
        for norm_path, buf in buffers.items():
            app_name, fkind = self._classify_buffer_path(norm_path, snap)
            if app_name is None or fkind != "python":
                continue
            mod_dotted = self.infer_dotted_module(norm_path, snap.discovery.app_paths)
            if not mod_dotted:
                continue
            summary = self._summarize_python_text(
                buf.text,
                norm_path,
                app_name,
                snap.discovery.app_paths,
                snap.discovery.python_version,
            )
            existing = snap.python_modules.get(mod_dotted)
            live_module_overrides[mod_dotted] = PythonTreeNode(
                name=mod_dotted.rsplit(".", 1)[-1],
                dotted_path=mod_dotted,
                kind=existing.kind if existing is not None else "module",
                app_name=app_name,
                file_path=norm_path,
                children=dict(existing.children) if existing is not None else {},
                symbols=self._symbols_from_py_summary(norm_path, app_name, summary),
            )

        def _get_mod(mod_path: str) -> PythonTreeNode | None:
            return live_module_overrides.get(mod_path) or snap.python_modules.get(mod_path)

        def _symbol_matches_target(sym: PythonSymbolNode, *, allow_methods: bool) -> bool:
            if sym.kind == "method" and not allow_methods:
                return False
            if target_kind == "class":
                return sym.kind == "class"
            if target_kind == "callable":
                return sym.kind in ("function", "method")
            if target_kind == "whitelisted":
                return sym.kind in ("function", "method") and sym.is_whitelisted
            return True

        def _pack_node(node: PythonTreeNode) -> dict[str, Any]:
            return {
                "name": node.name,
                "dotted_path": node.dotted_path,
                "kind": node.kind,
                "app_name": node.app_name,
                "file_path": node.file_path,
                "line": 1,
                "params": (),
                "bases": (),
                "is_whitelisted": False,
                "allow_guest": False,
                "docstring": None,
            }

        def _pack_sym(sym: PythonSymbolNode) -> dict[str, Any]:
            return {
                "name": sym.name,
                "dotted_path": sym.dotted_path,
                "kind": sym.kind,
                "app_name": sym.app_name,
                "file_path": sym.file_path,
                "line": sym.line,
                "params": sym.params,
                "bases": sym.bases,
                "is_whitelisted": sym.is_whitelisted,
                "allow_guest": sym.allow_guest,
                "docstring": sym.docstring,
            }

        clean = (prefix or "").strip()
        results: list[dict[str, Any]] = []

        if "." not in clean:
            q = clean.lower()
            # Top-level app packages (custom apps first, then core apps)
            core_apps = {"frappe", "erpnext", "hrms"}
            root_names = sorted(
                snap.python_tree.keys(),
                key=lambda n: (1 if n in core_apps else 0, n),
            )
            for app_pkg in root_names:
                if not q or app_pkg.lower().startswith(q) or q in app_pkg.lower():
                    results.append(_pack_node(snap.python_tree[app_pkg]))
            # If user typed a non-empty fragment matching symbols directly, append matching symbols
            if q and len(results) < max_count:
                seen_paths = {r["dotted_path"] for r in results}
                for mod_dotted in sorted(set(snap.python_modules.keys()) | set(live_module_overrides.keys())):
                    mod_node = _get_mod(mod_dotted)
                    if mod_node is None:
                        continue
                    for sym in mod_node.symbols.values():
                        if not _symbol_matches_target(sym, allow_methods=(target_kind == "whitelisted")):
                            continue
                        if sym.dotted_path in seen_paths:
                            continue
                        if q in sym.name.lower() or q in sym.dotted_path.lower():
                            seen_paths.add(sym.dotted_path)
                            results.append(_pack_sym(sym))
                            if len(results) >= max_count:
                                return results[:max_count]
            return results[:max_count]

        parent_path, partial = clean.rsplit(".", 1)
        partial_lower = partial.lower()

        def _match_seg(seg_name: str) -> int:
            # 0 = prefix match, 1 = substring match, -1 = no match
            low = seg_name.lower()
            if not partial_lower or low.startswith(partial_lower):
                return 0
            if partial_lower in low:
                return 1
            return -1

        mod_node = _get_mod(parent_path)
        if mod_node is not None:
            prefix_hits: list[dict[str, Any]] = []
            contains_hits: list[dict[str, Any]] = []

            # Collect symbols in this module
            for qual_key, sym in mod_node.symbols.items():
                if "." in qual_key:
                    continue  # class methods are suggested when drilling into `<module>.<Class>.`
                # For callable/whitelisted targets, still include classes that have matching methods
                include_cls_for_drilldown = (
                    sym.kind == "class"
                    and target_kind in ("callable", "whitelisted")
                    and any(
                        m_key.startswith(f"{sym.name}.")
                        and _symbol_matches_target(m_sym, allow_methods=True)
                        for m_key, m_sym in mod_node.symbols.items()
                    )
                )
                if not (_symbol_matches_target(sym, allow_methods=False) or include_cls_for_drilldown):
                    continue
                rank = _match_seg(sym.name)
                if rank == 0:
                    prefix_hits.append(_pack_sym(sym))
                elif rank == 1:
                    contains_hits.append(_pack_sym(sym))

            # Collect child subpackages/submodules (including unsaved live buffer modules under parent_path)
            child_nodes: dict[str, PythonTreeNode] = dict(mod_node.children)
            parent_prefix = f"{parent_path}."
            for live_mod_path, live_node in live_module_overrides.items():
                if live_mod_path.startswith(parent_prefix):
                    rem = live_mod_path[len(parent_prefix) :]
                    first_seg = rem.split(".", 1)[0]
                    if first_seg and first_seg not in child_nodes:
                        child_nodes[first_seg] = PythonTreeNode(
                            name=first_seg,
                            dotted_path=f"{parent_path}.{first_seg}",
                            kind="package" if "." in rem else "module",
                            app_name=live_node.app_name,
                            file_path=None if "." in rem else live_node.file_path,
                        )

            for child_name in sorted(child_nodes.keys()):
                child = child_nodes[child_name]
                rank = _match_seg(child.name)
                if rank == 0:
                    prefix_hits.append(_pack_node(child))
                elif rank == 1:
                    contains_hits.append(_pack_node(child))

            return (prefix_hits + contains_hits)[:max_count]

        # Otherwise check if parent_path refers to a class (`module.Class`) to suggest its methods
        if "." in parent_path:
            mod_part, cls_part = parent_path.rsplit(".", 1)
            owner_mod = _get_mod(mod_part)
            if owner_mod is not None and cls_part in owner_mod.symbols:
                cls_sym = owner_mod.symbols[cls_part]
                if cls_sym.kind == "class":
                    prefix_hits = []
                    contains_hits = []
                    method_prefix = f"{cls_part}."
                    for qual_key, sym in owner_mod.symbols.items():
                        if not qual_key.startswith(method_prefix):
                            continue
                        if not _symbol_matches_target(sym, allow_methods=True):
                            continue
                        rank = _match_seg(sym.name)
                        if rank == 0:
                            prefix_hits.append(_pack_sym(sym))
                        elif rank == 1:
                            contains_hits.append(_pack_sym(sym))
                    return (prefix_hits + contains_hits)[:max_count]

        return []

    def search_app_assets(
        self,
        app_name: str | None = None,
        prefix: str = "",
        *,
        max_count: int = 50,
    ) -> list[str]:
        """Return app-relative JS asset paths matching *prefix*."""
        snap = self.get_snapshot()
        q = (prefix or "").strip().lower()
        candidates: list[str] = []
        if app_name and app_name in snap.app_assets:
            candidates = list(snap.app_assets[app_name])
        else:
            for app in snap.discovery.app_order:
                candidates.extend(snap.app_assets.get(app, ()))
        prefix_hits = [p for p in candidates if not q or p.lower().startswith(q)]
        contains_hits = [p for p in candidates if q and not p.lower().startswith(q) and q in p.lower()]
        return (prefix_hits + contains_hits)[:max_count]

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
                allowed_roots = self.allowed_roots(disc)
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

                existing_payload = snap.file_payloads.get(fpath)
                if (
                    isinstance(existing_payload, dict)
                    and "wl" in existing_payload
                    and "calls" in existing_payload
                ):
                    summary = existing_payload
                else:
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
                    [f for f in eff.fields.values() if f.fieldtype not in LAYOUT_FIELD_TYPES]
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
                js_res = analyze_js(text, file_path=fpath, registry=self.get_registry())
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
            if fobj.fieldtype in LAYOUT_FIELD_TYPES:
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

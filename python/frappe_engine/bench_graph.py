"""Headless Frappe bench discovery, SQLite WAL cache, and live buffer overlay."""

from __future__ import annotations

import hashlib
import importlib.machinery
import json
import os
import pathlib
import re
import sys
import threading
import time
import tomllib
from collections import OrderedDict
from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from multiprocessing import get_context
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import asdict, replace
from typing import Any, Literal

from .dependency_tracking import depend_on
from .hook_index import FileHooks, HookTraceIndex
from .python_source import PythonSource, python_source
from .queries import OverlayRegistry, SemanticQueryService
from .site_context import SiteContext, resolve_site_context
from .storage.cache_store import DiagnosticCacheStore
from .storage.invalidation import SqliteDependencyStore
from .storage.sqlite_store import (
    CommandRow,
    CustomizationRow,
    DocTypeRow,
    FieldRow,
    FileContribution,
    FileRow,
    HookRow,
    ModuleRow,
    ParseStatus,
    PatchRow,
    ReferenceRow,
    ReportRow,
    SqliteStore,
    SymbolRow,
)

from .models import (
    AppInfo,
    BenchDiscovery,
    DocTypeField,
    DocTypeSchema,
    DocTypeUsageRole,
    HookRegistrationUsage,
    LiveBuffer,
    ModuleInfo,
    PythonSymbolNode,
    PythonTreeNode,
    RefCertainty,
    RefRole,
    RefTargetKind,
    ReportInfo,
    TracedHookCallSite,
    WorkspaceState,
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
    validated_path,
)

_EDITOR_SNAPSHOT: ContextVar[tuple[object, WorkspaceState] | None] = ContextVar("frappe_editor_snapshot", default=None)

# These file contributions are sufficient for schema and report features.
METADATA_FILE_KINDS = ("doctype_json", "report_json", "fixture_json", "custom_json", "hooks", "modules_txt")

CORE_APPS = frozenset({"frappe", "erpnext", "hrms"})


def _decode_cached_file_payload(raw: str, file_kind: str) -> dict[str, Any]:
    """Decode a persisted index contribution using its declared Python payload types.

    JSON stores module-variable triples as arrays; the analyzer publishes tuples
    (source line, expression, primitive value). Restore only that known field,
    leaving JSON arrays in other contribution fields and file kinds untouched.
    Invalid triples raise ValueError so the existing cache-miss path reparses
    the source rather than publishing a partially reconstructed contribution.
    """
    payload = json.loads(raw)
    if not isinstance(payload, dict):
        raise ValueError("Cached file payload must be an object")
    if file_kind == "python" and "module_vars" in payload:
        variables = payload["module_vars"]
        if not isinstance(variables, dict):
            raise ValueError("Cached module_vars must be an object")
        for name, record in variables.items():
            if (
                not isinstance(record, list)
                or len(record) != 3
                or type(record[0]) is not int
                or record[0] < 1
                or not isinstance(record[1], str)
            ):
                raise ValueError("Invalid cached module-variable triple")
            variables[name] = tuple(record)
    return payload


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
    *, evaluated: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    from .hooks_evaluator import _find_hook_line, evaluate_hooks_text

    reg = registry or DEFAULT_REGISTRY
    hooks_dict, _ = (evaluated, []) if evaluated is not None else evaluate_hooks_text(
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
    if site_file.is_file():
        try:
            val = safe_read_text(site_file, roots, max_bytes=4096).strip()
            if val:
                return val
        except (OSError, SensitivePathError, FileTooLargeError):
            pass
    from .site_context import read_common_default_site

    return read_common_default_site(sites_dir)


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
    try:
        entries = list(os.scandir(candidate))
    except OSError:
        return None
    for entry in entries:
        try:
            if entry.is_dir() and entry.name not in IGNORED_DIRS:
                sub = pathlib.Path(entry.path)
                if (sub / "hooks.py").is_file() or (sub / "modules.txt").is_file():
                    return entry.name
        except OSError:
            continue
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

        if not app_order and apps_json_meta:
            app_order = [name for name in apps_json_meta if name in discovered_dirs]
        listed = set(app_order)
        app_order.extend(name for name in sorted(discovered_dirs) if name not in listed and (
            (discovered_dirs[name] / name / "hooks.py").is_file()
            or (discovered_dirs[name] / name / "modules.txt").is_file()
        ))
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


def _payload_to_contribution(
    file_path: str,
    app_name: str,
    file_kind: str,
    mtime_ns: int,
    file_size: int,
    payload_json: str,
    *,
    dev: int | None = None,
    ino: int | None = None,
) -> tuple[FileContribution, str]:
    """Translate an indexed file payload into a normalized SQLite v7 FileContribution."""
    try:
        payload = json.loads(payload_json) if payload_json else {}
    except ValueError:
        payload = {}
    if not isinstance(payload, dict):
        payload = {}

    digest = str(payload.get("digest") or hashlib.sha256(payload_json.encode("utf-8")).hexdigest())
    rel_path = str(payload.get("rel_path") or os.path.basename(file_path))
    frow = FileRow(
        file_path=file_path,
        app_id=app_name,
        kind=file_kind,
        rel_path=rel_path,
        dev=dev,
        ino=ino,
        mtime_ns=int(mtime_ns),
        size_bytes=int(file_size),
        content_digest=digest,
        parse_status=ParseStatus.OK,
    )

    doctypes: list[DocTypeRow] = []
    fields_rows: list[FieldRow] = []
    customizations: list[CustomizationRow] = []
    symbols: list[SymbolRow] = []
    hooks: list[HookRow] = []
    patches: list[PatchRow] = []
    references: list[ReferenceRow] = []
    reports: list[ReportRow] = []
    commands: list[CommandRow] = []
    modules: list[ModuleRow] = []
    ref_ord = 0

    def _add_ref(
        source_entity: str,
        target_kind: str,
        target_key: str,
        role: str,
        *,
        certainty: str = RefCertainty.EXACT.value,
        line: int = 1,
        col: int = 0,
    ) -> None:
        nonlocal ref_ord
        references.append(
            ReferenceRow(
                file_path=file_path,
                ordinal=ref_ord,
                source_entity=source_entity,
                target_kind=target_kind,
                target_key=target_key,
                role=role,
                certainty=certainty,
                span_start=0,
                span_end=0,
                line=max(1, int(line)),
                col=max(0, int(col)),
            )
        )
        ref_ord += 1

    if file_kind == "doctype_json" and payload.get("name"):
        dt_name = str(payload["name"])
        doctypes.append(
            DocTypeRow(
                file_path=file_path,
                doctype_name=dt_name,
                app_id=app_name,
                module=str(payload.get("module") or ""),
                issingle=bool(payload.get("issingle")),
                istable=bool(payload.get("istable")),
                is_submittable=bool(payload.get("is_submittable")),
                is_virtual=bool(payload.get("is_virtual")),
                payload_json=payload_json,
            )
        )
        raw_fields = payload.get("fields") or []
        if isinstance(raw_fields, dict):
            raw_fields = list(raw_fields.values())
        for idx, fld in enumerate(raw_fields):
            if not isinstance(fld, dict):
                continue
            fname = str(fld.get("fieldname") or "")
            if not fname:
                continue
            ftype = str(fld.get("fieldtype") or "Data")
            fopts = str(fld["options"]).strip() if fld.get("options") is not None else None
            fields_rows.append(
                FieldRow(
                    file_path=file_path,
                    doctype_name=dt_name,
                    field_ordinal=idx,
                    fieldname=fname,
                    fieldtype=ftype,
                    label=str(fld.get("label") or ""),
                    options=fopts,
                    reqd=bool(fld.get("reqd")),
                    fetch_from=str(fld["fetch_from"]) if fld.get("fetch_from") is not None else None,
                )
            )
            if ftype in ("Link", "Table", "Table MultiSelect") and fopts:
                _add_ref(
                    f"{dt_name}.{fname}",
                    RefTargetKind.DOCTYPE.value,
                    fopts,
                    DocTypeUsageRole.SCHEMA_REF,
                )
        base_no_ext = file_path[:-5] if file_path.endswith(".json") else file_path
        dt_dir = os.path.dirname(file_path)
        dt_stem = os.path.basename(base_no_ext)
        for suffix_path, tk, role in (
            (f"{base_no_ext}.py", RefTargetKind.CONTROLLER_PY.value, RefRole.CONTROLLER_LINK.value),
            (f"{base_no_ext}.js", RefTargetKind.CONTROLLER_JS.value, RefRole.CONTROLLER_LINK.value),
            (os.path.join(dt_dir, f"test_{dt_stem}.py"), RefTargetKind.TEST_PY.value, RefRole.TEST_LINK.value),
        ):
            if os.path.isfile(suffix_path):
                _add_ref(dt_name, tk, normalize_path(suffix_path), role)
    elif file_kind == "report_json" and payload.get("name"):
        rep_name = str(payload["name"])
        ref_dt = str(payload["ref_doctype"]).strip() if payload.get("ref_doctype") else None
        reports.append(
            ReportRow(
                file_path=file_path,
                report_name=rep_name,
                app_id=app_name,
                module=str(payload.get("module") or ""),
                report_type=str(payload.get("report_type") or ""),
                ref_doctype=ref_dt,
                is_standard=bool(payload.get("is_standard")),
                payload_json=payload_json,
            )
        )
        if ref_dt:
            references.append(
                ReferenceRow(
                    file_path=file_path,
                    ordinal=ref_ord,
                    source_entity=rep_name,
                    target_kind="doctype",
                    target_key=ref_dt,
                    role=DocTypeUsageRole.REPORT_REF,
                    certainty="exact",
                    span_start=0,
                    span_end=0,
                )
            )
            ref_ord += 1
    elif file_kind == "python":
        mod_name = str(payload.get("mod") or payload.get("module") or "")
        ordinal = 0
        for fn in payload.get("symbol_functions") or payload.get("fns") or ():
            if not isinstance(fn, dict):
                continue
            name = str(fn.get("name") or fn.get("n") or "")
            if not name:
                continue
            dotted = f"{mod_name}.{name}" if mod_name else name
            line = int(fn.get("line") or fn.get("l") or 1)
            symbols.append(
                SymbolRow(
                    file_path=file_path,
                    ordinal=ordinal,
                    module_name=mod_name,
                    dotted_path=dotted,
                    qualname=name,
                    kind="function",
                    line=line,
                    end_line=int(fn.get("end_line") or line),
                    is_whitelisted=bool(fn.get("is_whitelisted") or fn.get("wl") or fn.get("whitelisted")),
                    allow_guest=bool(fn.get("allow_guest") or fn.get("ag")),
                    owner_class=None,
                    signature=None,
                )
            )
            ordinal += 1
        for cls in payload.get("symbol_classes") or payload.get("cls") or ():
            if not isinstance(cls, dict):
                continue
            cname = str(cls.get("name") or cls.get("n") or "")
            if not cname:
                continue
            dotted = f"{mod_name}.{cname}" if mod_name else cname
            line = int(cls.get("line") or cls.get("l") or 1)
            symbols.append(
                SymbolRow(
                    file_path=file_path,
                    ordinal=ordinal,
                    module_name=mod_name,
                    dotted_path=dotted,
                    qualname=cname,
                    kind="class",
                    line=line,
                    end_line=int(cls.get("end_line") or line),
                    is_whitelisted=False,
                    allow_guest=False,
                    owner_class=None,
                    signature=None,
                    meta_json=json.dumps({"runtime_fields": list(cls.get("rf") or ())}) if cls.get("rf") else "{}",
                )
            )
            ordinal += 1
        seen_py_refs: set[tuple[str, str, str, int]] = set()
        api_calls_src = payload.get("api_calls")
        iter_calls = api_calls_src if isinstance(api_calls_src, list) else (payload.get("calls") or ())
        for call in iter_calls:
            if not isinstance(call, dict):
                continue
            ln = int(call.get("l") or 1)
            col_no = int(call.get("col") or 0)
            callee = str(call.get("c") or mod_name)
            dt_val = call.get("dt")
            if callee.startswith("frappe.db.") and (RefTargetKind.API.value, callee, "", ln) not in seen_py_refs:
                seen_py_refs.add((RefTargetKind.API.value, callee, "", ln))
                _add_ref(mod_name or os.path.basename(file_path), RefTargetKind.API.value, callee, RefRole.API_CALL.value, line=ln, col=col_no)
            if isinstance(dt_val, str) and dt_val:
                if (RefTargetKind.DOCTYPE.value, dt_val, "", ln) not in seen_py_refs:
                    seen_py_refs.add((RefTargetKind.DOCTYPE.value, dt_val, "", ln))
                    _add_ref(callee, RefTargetKind.DOCTYPE.value, dt_val, DocTypeUsageRole.PY_CALL, line=ln, col=col_no)
                for fname in call.get("f") or ():
                    if isinstance(fname, str) and fname:
                        fkey = f"{dt_val}.{fname}"
                        if (RefTargetKind.FIELD.value, fkey, "", ln) not in seen_py_refs:
                            seen_py_refs.add((RefTargetKind.FIELD.value, fkey, "", ln))
                            _add_ref(callee, RefTargetKind.FIELD.value, fkey, RefRole.FIELD_REF.value, line=ln, col=col_no)
            for ff_pair in call.get("ff") or ():
                if (
                    isinstance(ff_pair, (list, tuple))
                    and ff_pair
                    and isinstance(ff_pair[0], str)
                    and ff_pair[0]
                ):
                    ff_dt = ff_pair[0]
                    if (RefTargetKind.DOCTYPE.value, ff_dt, "ff", ln) not in seen_py_refs:
                        seen_py_refs.add((RefTargetKind.DOCTYPE.value, ff_dt, "ff", ln))
                        _add_ref(callee, RefTargetKind.DOCTYPE.value, ff_dt, DocTypeUsageRole.PY_CALL, line=ln, col=col_no)
                    if len(ff_pair) > 1 and isinstance(ff_pair[1], str) and ff_pair[1]:
                        fkey = f"{ff_dt}.{ff_pair[1]}"
                        if (RefTargetKind.FIELD.value, fkey, "", ln) not in seen_py_refs:
                            seen_py_refs.add((RefTargetKind.FIELD.value, fkey, "", ln))
                            _add_ref(callee, RefTargetKind.FIELD.value, fkey, RefRole.FIELD_REF.value, line=ln, col=col_no)
            call_target = call.get("callable")
            if isinstance(call_target, str) and call_target:
                tk = RefTargetKind.ENDPOINT.value if callee == "frappe.call" else RefTargetKind.CALLABLE.value
                if (tk, call_target, "", ln) not in seen_py_refs:
                    seen_py_refs.add((tk, call_target, "", ln))
                    _add_ref(callee, tk, call_target, RefRole.RPC_CALL.value, line=ln, col=col_no)
            role_val = call.get("role")
            if isinstance(role_val, str) and role_val and (RefTargetKind.ROLE.value, role_val, "", ln) not in seen_py_refs:
                seen_py_refs.add((RefTargetKind.ROLE.value, role_val, "", ln))
                _add_ref(callee, RefTargetKind.ROLE.value, role_val, RefRole.ROLE_REF.value, line=ln, col=col_no)
            pf_val = call.get("pf")
            if isinstance(pf_val, str) and pf_val and (RefTargetKind.PRINT_FORMAT.value, pf_val, "", ln) not in seen_py_refs:
                seen_py_refs.add((RefTargetKind.PRINT_FORMAT.value, pf_val, "", ln))
                _add_ref(callee, RefTargetKind.PRINT_FORMAT.value, pf_val, RefRole.PRINT_FORMAT_REF.value, line=ln, col=col_no)
        # Indexed Click / bench commands (custom, installed, or live bench_cli repo)
        raw_cmds = payload.get("click_cmds")
        if isinstance(raw_cmds, list):
            default_origin = (
                "bench_cli"
                if payload.get("is_bench_cli_repo")
                else ("installed" if app_name in CORE_APPS else "custom")
            )
            for cmd_ord, spec_d in enumerate(raw_cmds):
                if not isinstance(spec_d, dict) or not spec_d.get("name"):
                    continue
                cmd_path_seq = spec_d.get("command_path") or [spec_d["name"]]
                commands.append(
                    CommandRow(
                        file_path=file_path,
                        ordinal=cmd_ord,
                        app_id=app_name,
                        origin=default_origin,
                        command_name=str(spec_d["name"]),
                        command_path=" ".join(str(p) for p in cmd_path_seq),
                        kind=str(spec_d.get("kind") or "command"),
                        func_name=str(spec_d.get("func_name") or spec_d["name"]),
                        parent_group=spec_d.get("parent_group_name"),
                        is_exported=bool(spec_d.get("is_exported")),
                        uses_site_context=bool(spec_d.get("uses_site_context")),
                        help_text=spec_d.get("help"),
                        line=int(spec_d.get("lineno") or 1),
                        end_line=int(spec_d.get("end_lineno") or spec_d.get("lineno") or 1),
                        params_json=json.dumps(spec_d.get("params") or [], separators=(",", ":")),
                    )
                )
        # Indexed legacy config/desktop.py module entries
        raw_desktop = payload.get("desktop_entries")
        if isinstance(raw_desktop, list):
            for desk_ord, entry in enumerate(raw_desktop):
                if not isinstance(entry, dict) or not entry.get("module_name"):
                    continue
                modules.append(
                    ModuleRow(
                        file_path=file_path,
                        ordinal=desk_ord,
                        app_id=app_name,
                        module_name=str(entry["module_name"]),
                        module_slug=str(entry.get("module_slug") or scrub(str(entry["module_name"]))),
                        source_kind="desktop_py",
                        label=entry.get("label"),
                        icon=entry.get("icon"),
                        color=entry.get("color"),
                        link=entry.get("link"),
                        description=entry.get("description"),
                        line=int(entry.get("line") or 1),
                    )
                )
                _add_ref(
                    str(entry["module_name"]),
                    RefTargetKind.MODULE.value,
                    str(entry["module_name"]),
                    RefRole.DESKTOP_ENTRY.value,
                    line=int(entry.get("line") or 1),
                )
    elif file_kind == "js":
        js_source_label = str(payload.get("rel_path") or os.path.basename(file_path))
        seen_js_refs: set[tuple[str, str, int]] = set()
        js_api_refs = payload.get("js_api_refs")
        if isinstance(js_api_refs, list):
            js_role_map = {
                "doctype": (RefTargetKind.DOCTYPE.value, DocTypeUsageRole.JS_CALL),
                "field": (RefTargetKind.FIELD.value, RefRole.FIELD_REF.value),
                "rpc": (RefTargetKind.ENDPOINT.value, RefRole.RPC_CALL.value),
                "route": (RefTargetKind.ROUTE.value, RefRole.ROUTE_REF.value),
                "asset": (RefTargetKind.ASSET.value, RefRole.ASSET_REF.value),
            }
            for jref in js_api_refs:
                if not isinstance(jref, dict):
                    continue
                rkind = str(jref.get("k") or "")
                rval = str(jref.get("v") or "")
                ln = int(jref.get("l") or 1)
                col_no = int(jref.get("c") or 0)
                mapped = js_role_map.get(rkind)
                if not mapped or not rval:
                    continue
                tk, role = mapped
                if (tk, rval, ln) in seen_js_refs:
                    continue
                seen_js_refs.add((tk, rval, ln))
                _add_ref(js_source_label, tk, rval, role, line=ln, col=col_no)
        else:
            for jref in payload.get("js_refs") or ():
                if not isinstance(jref, dict):
                    continue
                dt_val = jref.get("dt")
                ln = int(jref.get("l") or 1)
                col_no = int(jref.get("c") or 0)
                if isinstance(dt_val, str) and dt_val and (RefTargetKind.DOCTYPE.value, dt_val, ln) not in seen_js_refs:
                    seen_js_refs.add((RefTargetKind.DOCTYPE.value, dt_val, ln))
                    _add_ref(js_source_label, RefTargetKind.DOCTYPE.value, dt_val, DocTypeUsageRole.JS_CALL, line=ln, col=col_no)
    elif file_kind == "hooks":
        extracted_hooks = _extract_hook_rows(file_path, payload)
        hooks.extend(extracted_hooks)
        hook_role_map = {
            "override_doctype_class": RefRole.CONTROLLER_OVERRIDE.value,
            "extend_doctype_class": RefRole.CONTROLLER_EXTEND.value,
            "doc_events": RefRole.DOC_EVENT_LINK.value,
            "doctype_js": RefRole.DOCTYPE_JS_LINK.value,
        }
        for hrow in extracted_hooks:
            ref_role = hook_role_map.get(hrow.hook_name)
            if ref_role and hrow.doctype_key:
                _add_ref(
                    hrow.target_path,
                    RefTargetKind.DOCTYPE.value,
                    hrow.doctype_key,
                    ref_role,
                    line=hrow.line,
                )
    elif file_kind in ("fixture_json", "custom_json"):
        extracted_customs = _extract_customization_rows(file_path, file_kind, payload)
        customizations.extend(extracted_customs)
        seen_cust: set[tuple[str, str]] = set()
        for crow in extracted_customs:
            if crow.target_doctype and (crow.target_doctype, crow.record_role) not in seen_cust:
                seen_cust.add((crow.target_doctype, crow.record_role))
                references.append(
                    ReferenceRow(
                        file_path=file_path,
                        ordinal=ref_ord,
                        source_entity=crow.fieldname or crow.record_role,
                        target_kind="doctype",
                        target_key=crow.target_doctype,
                        role=DocTypeUsageRole.CUSTOM_REF,
                        certainty="exact",
                        span_start=0,
                        span_end=0,
                    )
                )
                ref_ord += 1
    elif file_kind == "patches_txt":
        patches.extend(_extract_patch_rows(file_path, app_name, payload))
    elif file_kind == "modules_txt":
        from .module_meta import parse_modules_txt

        raw_text = payload.get("text") if isinstance(payload.get("text"), str) else ""
        for mod_ord, mentry in enumerate(parse_modules_txt(raw_text)):
            modules.append(
                ModuleRow(
                    file_path=file_path,
                    ordinal=mod_ord,
                    app_id=app_name,
                    module_name=mentry.module_name,
                    module_slug=mentry.module_slug,
                    source_kind="modules_txt",
                    line=mentry.line,
                )
            )

    return (
        FileContribution(
            file=frow,
            doctypes=tuple(doctypes),
            fields=tuple(fields_rows),
            customizations=tuple(customizations),
            symbols=tuple(symbols),
            hooks=tuple(hooks),
            patches=tuple(patches),
            references=tuple(references),
            reports=tuple(reports),
            commands=tuple(commands),
            modules=tuple(modules),
        ),
        payload_json,
    )


def _find_text_line(code: str, needle: str, *, start_offset: int = 0) -> int:
    if not code or not needle:
        return 1
    idx = code.find(needle, max(0, start_offset))
    if idx < 0 and start_offset > 0:
        idx = code.find(needle)
    if idx < 0:
        return 1
    return code.count("\n", 0, idx) + 1


def _norm_hook_targets(val: Any) -> list[str]:
    if isinstance(val, str):
        return [val] if val else []
    if isinstance(val, (list, tuple)):
        return [item for item in val if isinstance(item, str) and item]
    return []


def _extract_hook_rows(file_path: str, payload: dict[str, Any]) -> list[HookRow]:
    rows: list[HookRow] = []
    ordinal = 0
    code = payload.get("text") if isinstance(payload.get("text"), str) else ""
    hook_values = payload.get("hook_values")
    if isinstance(hook_values, dict):
        for hook_name, value in hook_values.items():
            if not isinstance(hook_name, str) or not hook_name:
                continue
            if hook_name == "doc_events" and isinstance(value, dict):
                for dt_key, event_map in value.items():
                    if not isinstance(dt_key, str) or not isinstance(event_map, dict):
                        continue
                    for event_name, raw_targets in event_map.items():
                        if not isinstance(event_name, str):
                            continue
                        for target in _norm_hook_targets(raw_targets):
                            rows.append(
                                HookRow(
                                    file_path=file_path,
                                    ordinal=ordinal,
                                    hook_name="doc_events",
                                    doctype_key=dt_key,
                                    event_name=event_name,
                                    target_path=target,
                                    target_kind="callable",
                                    line=_find_text_line(code, target),
                                    is_opaque=False,
                                )
                            )
                            ordinal += 1
            elif hook_name == "scheduler_events" and isinstance(value, dict):
                sched_start = max(0, code.find("scheduler_events"))
                for freq, targets in value.items():
                    if not isinstance(freq, str):
                        continue
                    freq_start = code.find(freq, sched_start)
                    if freq_start < 0:
                        freq_start = sched_start
                    if isinstance(targets, dict):
                        for cron_expr, cron_targets in targets.items():
                            cron_start = code.find(cron_expr, freq_start)
                            if cron_start < 0:
                                cron_start = freq_start
                            for target in _norm_hook_targets(cron_targets):
                                rows.append(
                                    HookRow(
                                        file_path=file_path,
                                        ordinal=ordinal,
                                        hook_name="scheduler_events",
                                        doctype_key=None,
                                        event_name=f"cron:{cron_expr}",
                                        target_path=target,
                                        target_kind="callable",
                                        line=_find_text_line(code, target, start_offset=cron_start),
                                        is_opaque=False,
                                    )
                                )
                                ordinal += 1
                    else:
                        for target in _norm_hook_targets(targets):
                            rows.append(
                                HookRow(
                                    file_path=file_path,
                                    ordinal=ordinal,
                                    hook_name="scheduler_events",
                                    doctype_key=None,
                                    event_name=freq,
                                    target_path=target,
                                    target_kind="callable",
                                    line=_find_text_line(code, target, start_offset=freq_start),
                                    is_opaque=False,
                                )
                            )
                            ordinal += 1
            elif isinstance(value, dict):
                target_kind = "asset" if hook_name.endswith(("_js", "_css")) else "callable"
                for dt_key, raw_targets in value.items():
                    if not isinstance(dt_key, str):
                        continue
                    for target in _norm_hook_targets(raw_targets):
                        rows.append(
                            HookRow(
                                file_path=file_path,
                                ordinal=ordinal,
                                hook_name=hook_name,
                                doctype_key=dt_key,
                                event_name=None,
                                target_path=target,
                                target_kind=target_kind,
                                line=_find_text_line(code, target),
                                is_opaque=False,
                            )
                        )
                        ordinal += 1
            elif isinstance(value, (list, tuple)):
                for item in value:
                    if isinstance(item, str) and item:
                        rows.append(
                            HookRow(
                                file_path=file_path,
                                ordinal=ordinal,
                                hook_name=hook_name,
                                doctype_key=None,
                                event_name=None,
                                target_path=item,
                                target_kind="hook",
                                line=_find_text_line(code, item),
                                is_opaque=False,
                            )
                        )
                        ordinal += 1
                    elif isinstance(item, dict) and hook_name == "fixtures":
                        dt_val = item.get("dt") or item.get("doctype")
                        if isinstance(dt_val, str) and dt_val:
                            rows.append(
                                HookRow(
                                    file_path=file_path,
                                    ordinal=ordinal,
                                    hook_name="fixtures",
                                    doctype_key=dt_val,
                                    event_name=None,
                                    target_path=dt_val,
                                    target_kind="fixture",
                                    line=_find_text_line(code, dt_val),
                                    is_opaque=False,
                                )
                            )
                            ordinal += 1
            elif isinstance(value, str) and value:
                rows.append(
                    HookRow(
                        file_path=file_path,
                        ordinal=ordinal,
                        hook_name=hook_name,
                        doctype_key=None,
                        event_name=None,
                        target_path=value,
                        target_kind="hook",
                        line=_find_text_line(code, value),
                        is_opaque=False,
                    )
                )
                ordinal += 1

    opaque_hooks = payload.get("opaque_hooks")
    if isinstance(opaque_hooks, list):
        for item in opaque_hooks:
            if not isinstance(item, dict):
                continue
            hname = item.get("hook_name")
            if not isinstance(hname, str) or not hname:
                continue
            rows.append(
                HookRow(
                    file_path=file_path,
                    ordinal=ordinal,
                    hook_name=hname,
                    doctype_key=None,
                    event_name=None,
                    target_path="",
                    target_kind="opaque",
                    line=int(item.get("line") or 1),
                    is_opaque=True,
                )
            )
            ordinal += 1
    return rows


def _extract_customization_rows(
    file_path: str, file_kind: str, payload: dict[str, Any]
) -> list[CustomizationRow]:
    raw = payload.get("records")
    rows: list[CustomizationRow] = []
    ordinal = 0

    def _add_cf(target_dt: str, rec: dict[str, Any]) -> None:
        nonlocal ordinal
        fname = rec.get("fieldname")
        rows.append(
            CustomizationRow(
                file_path=file_path,
                ordinal=ordinal,
                target_doctype=target_dt,
                record_role="custom_field",
                fieldname=str(fname) if isinstance(fname, str) and fname else None,
                property=None,
                value_json=json.dumps(rec, separators=(",", ":")),
            )
        )
        ordinal += 1

    def _add_ps(target_dt: str, rec: dict[str, Any]) -> None:
        nonlocal ordinal
        fname = rec.get("field_name") or rec.get("fieldname")
        prop = rec.get("property")
        value_json = (
            json.dumps(rec.get("value"), separators=(",", ":")) if "value" in rec else None
        )
        rows.append(
            CustomizationRow(
                file_path=file_path,
                ordinal=ordinal,
                target_doctype=target_dt,
                record_role="property_setter",
                fieldname=str(fname) if isinstance(fname, str) and fname else None,
                property=str(prop) if isinstance(prop, str) and prop else None,
                value_json=value_json,
            )
        )
        ordinal += 1

    if file_kind == "fixture_json":
        records = raw if isinstance(raw, list) else ([raw] if isinstance(raw, dict) else [])
        for rec in records:
            if not isinstance(rec, dict):
                continue
            rec_dt = rec.get("doctype")
            if rec_dt == "Custom Field" and isinstance(rec.get("dt"), str) and rec["dt"]:
                _add_cf(rec["dt"], rec)
            elif rec_dt == "Property Setter" and isinstance(rec.get("doc_type"), str) and rec["doc_type"]:
                _add_ps(rec["doc_type"], rec)
    elif file_kind == "custom_json" and isinstance(raw, dict):
        file_dt = raw.get("doctype") if isinstance(raw.get("doctype"), str) else None
        for cf in raw.get("custom_fields") if isinstance(raw.get("custom_fields"), list) else ():
            if not isinstance(cf, dict):
                continue
            target_dt = cf.get("dt") if isinstance(cf.get("dt"), str) else file_dt
            if target_dt:
                _add_cf(target_dt, cf)
        for ps in raw.get("property_setters") if isinstance(raw.get("property_setters"), list) else ():
            if not isinstance(ps, dict):
                continue
            target_dt = ps.get("doc_type") if isinstance(ps.get("doc_type"), str) else file_dt
            if target_dt:
                _add_ps(target_dt, ps)
    return rows


def _extract_patch_rows(
    file_path: str, app_name: str, payload: dict[str, Any]
) -> list[PatchRow]:
    text = payload.get("text")
    if not isinstance(text, str):
        return []
    from .patches import parse_patches_document  # pylint: disable=import-outside-toplevel

    parsed = parse_patches_document(text)
    return [
        PatchRow(
            file_path=file_path,
            ordinal=idx,
            app_id=app_name,
            phase=entry.phase.value,
            execution_key=entry.execution_key,
            module_identity=entry.module_identity,
            line=entry.line,
            is_inline=entry.is_inline,
        )
        for idx, entry in enumerate(parsed.entries)
    ]


class CacheStore:
    """Thread-safe SQLite v7 + FTS5 cache adapter delegating to :class:`SqliteStore` (C05)."""

    def __init__(self, db_path: str | pathlib.Path) -> None:
        self.db_path = pathlib.Path(db_path)
        self._lock = threading.RLock()
        self.sqlite_store = SqliteStore(self.db_path, parser_version="2")
        self.cache_store = DiagnosticCacheStore(self.sqlite_store)
        self.dependency_store = SqliteDependencyStore(self.sqlite_store)

    def get_metadata(self, key: str) -> str | None:
        with self._lock:
            with self.sqlite_store.read_transaction() as conn:
                row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
            return str(row["value"]) if row else None

    def set_metadata(self, key: str, value: str) -> None:
        with self._lock:
            with self.sqlite_store.write_transaction() as conn:
                conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (key, value))

    def has_files(self) -> bool:
        with self._lock:
            with self.sqlite_store.read_transaction() as conn:
                return conn.execute("SELECT 1 FROM files LIMIT 1").fetchone() is not None

    def load_all_files(self) -> dict[str, tuple[str, str, int, int, str, int | None, int | None, str]]:
        return self.load_files()

    def load_files(
        self, kinds: Sequence[str] = (), *, exclude: bool = False
    ) -> dict[str, tuple[str, str, int, int, str, int | None, int | None, str]]:
        sql = (
            "SELECT file_path, app_id, kind, mtime_ns, size_bytes, payload_json, dev, ino, content_digest "
            "FROM files WHERE payload_json IS NOT NULL"
        )
        params: tuple[Any, ...] = ()
        if kinds:
            operator = "NOT IN" if exclude else "IN"
            placeholders = ",".join("?" for _ in kinds)
            sql += f" AND kind {operator} ({placeholders})"
            params = tuple(kinds)
        with self._lock:
            with self.sqlite_store.read_transaction() as conn:
                return {
                    str(row["file_path"]): (
                        str(row["app_id"]),
                        str(row["kind"]),
                        int(row["mtime_ns"]),
                        int(row["size_bytes"]),
                        str(row["payload_json"]),
                        int(row["dev"]) if row["dev"] is not None else None,
                        int(row["ino"]) if row["ino"] is not None else None,
                        str(row["content_digest"] or ""),
                    )
                    for row in conn.execute(sql, params)
                }

    def apply_delta(
        self,
        upserts: Sequence[tuple[Any, ...]],
        deleted_paths: Sequence[str],
        active_apps: Sequence[str] | None = None,
        *,
        keep_unchanged_diagnostics: bool = False,
    ) -> None:
        with self._lock:
            with self.sqlite_store.write_transaction() as conn:
                for p in deleted_paths:
                    self.sqlite_store.delete_file(p, conn=conn)

                if active_apps is not None:
                    if active_apps:
                        placeholders = ",".join("?" for _ in active_apps)
                        stale = [
                            str(r["file_path"])
                            for r in conn.execute(
                                f"SELECT file_path FROM files WHERE app_id NOT IN ({placeholders})",
                                tuple(active_apps),
                            )
                        ]
                    else:
                        stale = [str(r["file_path"]) for r in conn.execute("SELECT file_path FROM files")]
                    for p in stale:
                        self.sqlite_store.delete_file(p, conn=conn)

                if not upserts:
                    return

                prev_diags: dict[str, tuple[str, int, int | None]] = {}
                if keep_unchanged_diagnostics:
                    upsert_paths = [entry[0] for entry in upserts]
                    payload_by_path = {entry[0]: entry[5] for entry in upserts}
                    for i in range(0, len(upsert_paths), 500):
                        chunk = upsert_paths[i : i + 500]
                        placeholders = ",".join("?" for _ in chunk)
                        for prev in conn.execute(
                            f"SELECT file_path, payload_json, diagnostics_json, diagnostics_size, diagnostics_write_seq FROM files WHERE file_path IN ({placeholders})",
                            chunk,
                        ).fetchall():
                            fp = str(prev["file_path"])
                            if prev["payload_json"] == payload_by_path.get(fp) and prev["diagnostics_json"] is not None:
                                prev_diags[fp] = (
                                    str(prev["diagnostics_json"]),
                                    int(prev["diagnostics_size"] or 0),
                                    prev["diagnostics_write_seq"],
                                )

                contribs: list[FileContribution] = []
                payload_updates: list[tuple[str, str]] = []
                diag_restores: list[tuple[str, str, int, int | None, str]] = []
                for entry in upserts:
                    file_path, app_name, file_kind, mtime_ns, file_size, payload_json = entry[:6]
                    dev = entry[6] if len(entry) >= 8 else None
                    ino = entry[7] if len(entry) >= 8 else None
                    contrib, raw_payload = _payload_to_contribution(
                        file_path,
                        app_name,
                        file_kind,
                        mtime_ns,
                        file_size,
                        payload_json,
                        dev=dev,
                        ino=ino,
                    )
                    contribs.append(contrib)
                    prev_diag = prev_diags.get(file_path)
                    if prev_diag is not None:
                        diag_restores.append((raw_payload, prev_diag[0], prev_diag[1], prev_diag[2], file_path))
                    else:
                        payload_updates.append((raw_payload, file_path))

                self.sqlite_store.upsert_file_contributions_batch(contribs, conn=conn)
                if payload_updates:
                    conn.executemany(
                        "UPDATE files SET payload_json = ? WHERE file_path = ?",
                        payload_updates,
                    )
                if diag_restores:
                    conn.executemany(
                        "UPDATE files SET payload_json = ?, diagnostics_json = ?, diagnostics_size = ?, diagnostics_write_seq = ? WHERE file_path = ?",
                        diag_restores,
                    )

    def clear_all(self) -> None:
        with self._lock:
            with self.sqlite_store.read_transaction() as conn:
                paths = [str(r["file_path"]) for r in conn.execute("SELECT file_path FROM files")]
            for p in paths:
                self.sqlite_store.delete_file(p)

    def close(self) -> None:
        with self._lock:
            self.sqlite_store.close()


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
    ref_doctype = raw.get("ref_doctype")
    return ReportInfo(
        name=name,
        report_type=raw.get("report_type"),
        module=str(raw.get("module") or module_name),
        app_name=app_name,
        dir_path=dir_path,
        json_path=json_path,
        is_standard=raw.get("is_standard", "No") == "Yes",
        ref_doctype=ref_doctype if isinstance(ref_doctype, str) and ref_doctype.strip() else None,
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
    if parts == ("modules.txt",):
        return "modules_txt"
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
    if name_lower.endswith((".js", ".jsx")):
        return "js"
    if name_lower.endswith(".json"):
        return "json"
    return None


def _classify_workspace_file(path, app_dir, package_dir):
    """Track diagnostics outside the importable Frappe app package."""
    try:
        relative = path.relative_to(app_dir)
    except ValueError:
        return None
    if not relative.parts or relative.parts[0] == package_dir.name:
        return None
    return {".py": "workspace_python", ".js": "workspace_js",
            ".jsx": "workspace_js", ".json": "json"}.get(path.suffix.lower())


def _module_from_path(file_path: pathlib.Path, app_pkg_dir: pathlib.Path, module_lookup: dict[str, str]) -> str:
    try:
        rel = file_path.relative_to(app_pkg_dir)
        top = rel.parts[0] if rel.parts else ""
    except ValueError:
        top = ""
    return module_lookup.get(top, top.replace("_", " ").title() if top else "Core")


def _classify_rel_parts(
    parts: tuple[str, ...],
    name_lower: str,
    app_pkg_name: str,
) -> str | None:
    if not parts:
        return None
    if parts[0] == app_pkg_name:
        pkg_parts = parts[1:]
        if not pkg_parts:
            return None
        if pkg_parts == ("hooks.py",):
            return "hooks"
        if pkg_parts == ("patches.txt",):
            return "patches_txt"
        if pkg_parts == ("modules.txt",):
            return "modules_txt"
        if pkg_parts[0] == "fixtures" and name_lower.endswith(".json"):
            return "fixture_json"
        if len(pkg_parts) >= 4 and pkg_parts[-3] == "doctype" and name_lower == f"{pkg_parts[-2].lower()}.json":
            return "doctype_json"
        if len(pkg_parts) >= 4 and pkg_parts[-3] == "report" and name_lower == f"{pkg_parts[-2].lower()}.json":
            return "report_json"
        if len(pkg_parts) >= 4 and pkg_parts[-3] == "report" and name_lower.endswith(".sql"):
            return "report_sql"
        if len(pkg_parts) >= 3 and pkg_parts[-2] == "custom" and name_lower.endswith(".json"):
            return "custom_json"
        if name_lower.endswith(".py"):
            return "python"
        if name_lower.endswith((".js", ".jsx")):
            return "js"
        if name_lower.endswith(".json"):
            return "json"
        return None
    # Outside the importable app package directory
    if name_lower.endswith(".py"):
        return "workspace_python"
    if name_lower.endswith((".js", ".jsx")):
        return "workspace_js"
    if name_lower.endswith(".json"):
        return "json"
    return None


def _scan_app_files(
    app_name: str,
    app_dir: pathlib.Path,
    allowed_roots: Sequence[str],
) -> tuple[dict[str, str], dict[str, tuple[str, int, int, int | None, int | None]]]:
    """Return (module_dir_slug -> ModuleName, norm_file_path -> (file_kind, mtime_ns, size, dev, ino))."""
    try:
        canonical_app_dir = validated_path(app_dir, allowed_roots)
    except OSError:
        return {}, {}

    app_dir_path = pathlib.Path(canonical_app_dir)
    app_pkg_dir = app_dir_path / app_name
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

    found: dict[str, tuple[str, int, int, int | None, int | None]] = {}
    if not app_pkg_dir.is_dir():
        return module_lookup, found

    # Fast iterative scandir walk (no per-file realpath syscalls on regular files
    # under an already-canonicalized, authorized app_dir; symlinks are still
    # explicitly validated against allowed_roots).
    stack: list[tuple[str, tuple[str, ...]]] = [(canonical_app_dir, ())]
    ignored = IGNORED_DIRS
    while stack:
        dir_path, rel_prefix = stack.pop()
        try:
            with os.scandir(dir_path) as it:
                for entry in it:
                    name = entry.name
                    try:
                        is_sym = entry.is_symlink()
                        if is_sym:
                            # Validate symlink target before descending or recording
                            try:
                                target = validated_path(entry.path, allowed_roots)
                            except OSError:
                                continue
                            if os.path.isdir(target):
                                if name not in ignored:
                                    stack.append((target, rel_prefix + (name,)))
                                continue
                            name_lower = name.lower()
                            file_kind = _classify_rel_parts(rel_prefix + (name,), name_lower, app_name)
                            if file_kind is None:
                                continue
                            st = os.stat(target)
                            found[target] = (
                                file_kind,
                                st.st_mtime_ns,
                                st.st_size,
                                int(st.st_dev) if hasattr(st, "st_dev") else None,
                                int(st.st_ino) if hasattr(st, "st_ino") else None,
                            )
                            continue

                        if entry.is_dir(follow_symlinks=False):
                            if name not in ignored:
                                stack.append((entry.path, rel_prefix + (name,)))
                            continue

                        if not entry.is_file(follow_symlinks=False):
                            continue
                        name_lower = name.lower()
                        if not (
                            name_lower.endswith((".py", ".js", ".jsx", ".json", ".sql"))
                            or name_lower in ("patches.txt", "modules.txt")
                        ):
                            continue
                        file_kind = _classify_rel_parts(rel_prefix + (name,), name_lower, app_name)
                        if file_kind is None:
                            continue
                        st = entry.stat(follow_symlinks=False)
                        norm = normalize_path(entry.path)
                        found[norm] = (
                            file_kind,
                            st.st_mtime_ns,
                            st.st_size,
                            int(st.st_dev) if hasattr(st, "st_dev") else None,
                            int(st.st_ino) if hasattr(st, "st_ino") else None,
                        )
                    except OSError:
                        continue
        except OSError:
            continue

    return module_lookup, found


_SEPARATORS_TO_IGNORE = (" ", "_", "-")


def normalize_completion_query(text: str | None) -> str:
    """Normalize text for space-, separator-, and case-insensitive matching."""
    if not text:
        return ""
    return "".join(ch for ch in text.lower() if ch not in _SEPARATORS_TO_IGNORE)


class FrappeEngine:
    """Thread-safe shared core managing bench index, SQLite WAL cache, and live buffers."""

    def __init__(self, storage_dir: str | None = None) -> None:
        self._lock = threading.RLock()
        self._storage_dir = storage_dir or os.environ.get("FRAPPE_VSCODE_STORAGE_DIR") or _default_storage_dir()
        self._cache: CacheStore | None = None
        self.overlays: OverlayRegistry = OverlayRegistry()
        self.sqlite_store: SqliteStore | None = None
        self.cache_store: DiagnosticCacheStore | None = None
        self.dependency_store: SqliteDependencyStore | None = None
        self.query_service: SemanticQueryService | None = None
        self.last_discovery_stats: dict[str, int] = {
            "stat_fast_path_hits": 0,
            "sha256_verified": 0,
            "sha256_reused": 0,
            "parsed": 0,
        }
        self._buffers: dict[str, LiveBuffer] = {}
        self._python_sources: dict[str, PythonSource] = {}
        self._initial_app_versions: dict[str, str | None] = {}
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
        self._app_roots: dict[str, str] = {}
        self._python_count = 0
        self.last_index_profile: dict[str, int | float | None] = {}
        self._available_sites: tuple[str, ...] = ()
        self._indexed_descendants: dict[str, set[str]] = {}
        self._registry = DEFAULT_REGISTRY
        self._visible_snapshot: WorkspaceState | None = None
        self._site_snapshot: WorkspaceState | None = None
        self._site_context = SiteContext(None, (), "bench")
        self._selected_site: str | None = None
        self._disabled_apps: frozenset[str] = frozenset()
        self._disabled_by_site: dict[str, frozenset[str]] = {}
        self._live_contributions: dict[str, tuple[str, str, dict[str, Any]]] = {}
        self._snapshot = WorkspaceState(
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
        self.sqlite_store = self._cache.sqlite_store
        self.cache_store = self._cache.cache_store
        self.dependency_store = self._cache.dependency_store
        self.query_service = SemanticQueryService(self.sqlite_store, overlays=self.overlays)
        return self._cache

    def initialize(
        self,
        workspace_roots: Sequence[str],
        configured_bench_path: str | None = None,
        progress_cb: Callable[[str], None] | None = None,
        *,
        configured_frappe_version: str | None = None,
        force_reindex: bool = False,
        use_process_workers: bool = False,
        metadata_ready_cb: Callable[[WorkspaceState, WorkspaceState, SiteContext], None] | None = None,
    ) -> WorkspaceState:
        with self._lock:
            started = time.perf_counter()
            self.last_index_profile = {}
            self._workspace_roots = tuple(workspace_roots)
            self._configured_bench_path = configured_bench_path
            if configured_frappe_version is not None:
                clean_ver = configured_frappe_version.strip()
                self._configured_frappe_version = (
                    None if not clean_ver or clean_ver.lower() == "auto" else clean_ver
                )
            effective_configured_ver = self._configured_frappe_version
            if effective_configured_ver is None:
                env_ver = (os.getenv("FRAPPE_VERSION") or "").strip()
                if env_ver and env_ver.lower() != "auto":
                    effective_configured_ver = env_ver
            discovery = discover_bench(workspace_roots, configured_bench_path)
            if effective_configured_ver is not None:
                discovery = replace(
                    discovery, configured_frappe_version=effective_configured_ver
                )
            self._initial_app_versions = discovery.app_versions
            self._app_roots = {path: name for name, path in discovery.app_paths.items()}
            self._registry = self._registry_override or get_registry(
                discovery.configured_frappe_version or discovery.app_versions.get("frappe")
            )
            if discovery.mode == "none":
                if self._snapshot.discovery != discovery:
                    self._dto_rev += 1
                    self._cust_rev += 1
                    self._hooks_rev += 1
                self._file_stats = {}
                self._available_sites = ()
                self._indexed_descendants = {}
                self._python_count = 0
                self._visible_snapshot = None
                self._site_snapshot = None
                self._snapshot = WorkspaceState(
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
            fresh_index = force_reindex or not cache.has_files()
            publish_metadata = metadata_ready_cb is not None and self._snapshot.discovery.mode == "none"
            allowed_roots = self.allowed_roots(discovery)
            fingerprint = repr((discovery.python_version, self._registry.requested_version, self._registry.resolved_major))
            previous_fingerprint = cache.get_metadata("analysis_fingerprint")
            invalidate_context = previous_fingerprint != fingerprint

            inventory_started = time.perf_counter()
            disk_entries: dict[str, tuple[str, str, int, int, str]] = {}
            disk_dev_ino: dict[str, tuple[int | None, int | None]] = {}
            module_lookups: dict[str, dict[str, str]] = {}
            total_apps = len(discovery.app_order)
            for idx, app_name in enumerate(discovery.app_order, start=1):
                if progress_cb:
                    progress_cb(f"Loading Frappe apps ({idx}/{total_apps}: {app_name})...")
                app_dir = pathlib.Path(discovery.app_paths[app_name])
                mod_lookup, scanned = _scan_app_files(app_name, app_dir, allowed_roots)
                module_lookups[app_name] = mod_lookup
                pkg_prefix = normalize_path(str(app_dir / app_name)).rstrip("/\\") + os.sep
                pkg_prefix_len = len(pkg_prefix)
                for fpath, (fkind, mtime_ns, fsize, fdev, fino) in scanned.items():
                    if fpath.startswith(pkg_prefix):
                        rest = fpath[pkg_prefix_len:]
                        sep_idx = rest.find(os.sep)
                        top = rest[:sep_idx] if sep_idx != -1 else rest
                    else:
                        top = ""
                    mod_name = mod_lookup.get(top, top.replace("_", " ").title() if top else "Core")
                    disk_entries[fpath] = (app_name, fkind, mtime_ns, fsize, mod_name)
                    disk_dev_ino[fpath] = (fdev, fino)

            inventory_elapsed = time.perf_counter() - inventory_started
            analysis_started = time.perf_counter()
            upserts: list[tuple[Any, ...]] = []
            payload_by_path: dict[str, tuple[str, str, dict[str, Any]]] = {}
            metadata_elapsed = None
            discovery_stats = {
                "stat_fast_path_hits": 0,
                "sha256_verified": 0,
                "sha256_reused": 0,
                "parsed": 0,
            }
            self.last_discovery_stats = discovery_stats

            def find_misses(paths, cached_rows):
                missing = []
                for fpath in paths:
                    app_name, fkind, mtime_ns, fsize, mod_name = disk_entries[fpath]
                    fdev, fino = disk_dev_ino.get(fpath, (None, None))
                    cached = cached_rows.get(fpath)
                    if (
                        not force_reindex
                        and cached is not None
                        and not (invalidate_context and fkind in ("python", "hooks"))
                    ):
                        c_app, c_kind, c_mtime, c_size, c_payload_json, c_dev, c_ino, c_digest = cached
                        stat_match = (
                            c_app == app_name
                            and c_kind == fkind
                            and c_mtime == mtime_ns
                            and c_size == fsize
                            and (c_dev is None or c_dev == fdev)
                            and (c_ino is None or c_ino == fino)
                        )
                        if stat_match:
                            try:
                                payload = _decode_cached_file_payload(c_payload_json, fkind)
                                if (
                                    fkind != "hooks"
                                    or payload.get("app_version") == discovery.app_versions.get(app_name)
                                ):
                                    discovery_stats["stat_fast_path_hits"] += 1
                                    payload_by_path[fpath] = (app_name, fkind, payload)
                                    continue
                            except ValueError:
                                pass
                        elif c_app == app_name and c_kind == fkind and c_digest:
                            # Stat mismatch: verify SHA-256 content digest before re-parsing (SLA-1).
                            try:
                                text_on_disk = safe_read_text(fpath, allowed_roots)
                                disk_digest = self._digest(text_on_disk)
                                discovery_stats["sha256_verified"] += 1
                                if disk_digest == c_digest:
                                    payload = _decode_cached_file_payload(c_payload_json, fkind)
                                    if (
                                        fkind != "hooks"
                                        or payload.get("app_version") == discovery.app_versions.get(app_name)
                                    ):
                                        discovery_stats["sha256_reused"] += 1
                                        payload_by_path[fpath] = (app_name, fkind, payload)
                                        upserts.append(
                                            (fpath, app_name, fkind, mtime_ns, fsize, c_payload_json, fdev, fino)
                                        )
                                        continue
                            except (OSError, ValueError, SensitivePathError, FileTooLargeError):
                                pass
                    missing.append((fpath, app_name, fkind, mtime_ns, fsize, mod_name))
                return missing

            def analyze_file(entry):
                fpath, app_name, fkind, mtime_ns, fsize, mod_name = entry
                payload = self._parse_file_payload(
                    fpath,
                    app_name,
                    fkind,
                    mod_name,
                    allowed_roots,
                    app_paths=discovery.app_paths,
                    py_version=discovery.python_version,
                )
                return fpath, app_name, fkind, mtime_ns, fsize, payload

            def collect(results):
                for fpath, app_name, fkind, mtime_ns, fsize, payload in results:
                    discovery_stats["parsed"] += 1
                    payload_json = json.dumps(payload, separators=(",", ":"))
                    fdev, fino = disk_dev_ino.get(fpath, (None, None))
                    upserts.append((fpath, app_name, fkind, mtime_ns, fsize, payload_json, fdev, fino))
                    payload_by_path[fpath] = (app_name, fkind, payload)

            cpu_count = getattr(os, "process_cpu_count", os.cpu_count)() or 1
            worker_count = min(4, cpu_count)
            if fresh_index and disk_entries and progress_cb:
                progress_cb(f"Analyzing {len(disk_entries)} app files...")

            if publish_metadata:
                early_paths = [path for path, entry in disk_entries.items() if entry[1] in METADATA_FILE_KINDS]
                early_cache = {} if force_reindex else cache.load_files(METADATA_FILE_KINDS)
                early_missing = find_misses(early_paths, early_cache)
                if len(early_missing) > 32:
                    with ThreadPoolExecutor(max_workers=worker_count) as workers:
                        for start in range(0, len(early_missing), 64):
                            collect(workers.map(analyze_file, early_missing[start:start + 64]))
                else:
                    collect(map(analyze_file, early_missing))
                metadata = replace(self._populate_lookups(self._build_snapshot(
                    discovery, module_lookups, {path: payload_by_path[path] for path in early_paths},
                )), source_index_ready=False)
                site_context, _ = self._resolve_site_context(discovery)
                editor_metadata = self._make_site_snapshot(metadata, site_context)
                self._visible_snapshot = metadata
                metadata_ready_cb(metadata, editor_metadata, site_context)
                metadata_elapsed = time.perf_counter() - started

                cached_rows = cache.load_files(METADATA_FILE_KINDS, exclude=True)
                missing = find_misses(
                    (path for path, entry in disk_entries.items() if entry[1] not in METADATA_FILE_KINDS),
                    cached_rows,
                )
                deleted_paths = [path for path in early_cache.keys() | cached_rows.keys() if path not in disk_entries]
            else:
                cached_rows = cache.load_all_files()
                missing = find_misses(disk_entries, cached_rows)
                deleted_paths = [path for path in cached_rows if path not in disk_entries]

            changed_count = len(upserts) + len(missing)
            if not fresh_index and changed_count and progress_cb:
                progress_cb(f"Analyzing {changed_count} changed app files...")
            if len(missing) > 32:
                allow_processes = (use_process_workers and worker_count > 1 and self._registry_override is None
                                   and sum(entry[2] == "python" for entry in missing) >= 128)
                if allow_processes:
                    try:
                        with ProcessPoolExecutor(
                            max_workers=worker_count, mp_context=get_context("spawn"),
                            initializer=_initialize_index_worker,
                            initargs=(discovery, allowed_roots, self._registry.requested_version),
                        ) as workers:
                            for start in range(0, len(missing), 128):
                                collect(workers.map(_analyze_index_entry, missing[start:start + 128], chunksize=4))
                    except (BrokenProcessPool, OSError):
                        if progress_cb:
                            progress_cb("Parallel analysis workers unavailable. Continuing in the language server.")
                        missing_pending = [entry for entry in missing if entry[0] not in payload_by_path]
                        collect(map(analyze_file, missing_pending))
                else:
                    # Avoid ThreadPoolExecutor for CPU-bound Python parsing (GIL contention slows it ~1.7x).
                    collect(map(analyze_file, missing))
            else:
                collect(map(analyze_file, missing))
            # Preserve workspace/discovery ordering independent of parallel cache misses.
            payload_by_path = {path: payload_by_path[path] for path in disk_entries}

            analysis_elapsed = time.perf_counter() - analysis_started
            write_started = time.perf_counter()
            if upserts or deleted_paths:
                cache.apply_delta(upserts, deleted_paths, active_apps=discovery.app_order,
                                  keep_unchanged_diagnostics=not force_reindex)
            if invalidate_context:
                cache.set_metadata("analysis_fingerprint", fingerprint)

            write_elapsed = time.perf_counter() - write_started
            publish_started = time.perf_counter()
            same_disk = (
                self._snapshot.discovery == discovery
                and not upserts
                and not deleted_paths
                and set(self._snapshot.file_index.keys()) == set(disk_entries.keys())
            )
            if same_disk:
                previous_site = self._site_context
                self._refresh_site_context()
                if previous_site != self._site_context:
                    self._build_site_snapshot()
                self._last_refresh_ts = time.monotonic()
                return self.get_snapshot()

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

            self._indexed_descendants = {}
            for fpath in disk_entries:
                self._track_indexed_path(fpath, True)
            self._file_stats = {
                fpath: (app_name, fkind, mtime_ns, fsize)
                for fpath, (app_name, fkind, mtime_ns, fsize, _mod) in disk_entries.items()
            }
            base_snap = self._build_snapshot(discovery, module_lookups, payload_by_path)
            self._snapshot = self._populate_lookups(base_snap)
            self._python_count = sum(kind == "python" for _, kind in base_snap.file_index.values())
            self._live_contributions.clear()
            for path, buffer in self._buffers.items():
                self._prepare_live_contribution(path, buffer.text)
            self._publish_visible_snapshot(refresh_site=True)
            publish_elapsed = time.perf_counter() - publish_started
            self.last_index_profile = {
                "source_files": changed_count, "cached_files": len(disk_entries) - changed_count,
                "inventory_seconds": inventory_elapsed, "analysis_seconds": analysis_elapsed,
                "metadata_seconds": metadata_elapsed,
                "write_seconds": write_elapsed, "lookup_seconds": publish_elapsed,
                "total_seconds": time.perf_counter() - started,
            }
            self._last_refresh_ts = time.monotonic()
            return self.get_snapshot()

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
        previous_payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if fkind == "doctype_json":
            try:
                text = safe_read_text(fpath, allowed_roots)
                digest = self._digest(text)
                if previous_payload and previous_payload.get("digest") == digest:
                    return previous_payload
                schema = _parse_doctype_json(
                    text,
                    app_name,
                    module_name,
                    os.path.dirname(fpath),
                    fpath,
                )
                return {**schema.to_dict(), "digest": digest} if schema else {"digest": digest}
            except (OSError, SensitivePathError, FileTooLargeError):
                return {}
        if fkind == "report_json":
            try:
                text = safe_read_text(fpath, allowed_roots)
                digest = self._digest(text)
                if previous_payload and previous_payload.get("digest") == digest:
                    return previous_payload
                rep = _parse_report_json(
                    text,
                    app_name,
                    module_name,
                    os.path.dirname(fpath),
                    fpath,
                )
                return {**rep.to_dict(), "digest": digest} if rep else {"digest": digest}
            except (OSError, SensitivePathError, FileTooLargeError):
                return {}
        if fkind in ("fixture_json", "custom_json"):
            try:
                text = safe_read_text(fpath, allowed_roots)
                digest = self._digest(text)
                if previous_payload and previous_payload.get("digest") == digest:
                    return previous_payload
                return {"records": json.loads(text), "digest": digest}
            except (OSError, ValueError):
                return {}
        if fkind == "patches_txt":
            try:
                text = safe_read_text(fpath, allowed_roots)
                if previous_payload and previous_payload.get("text") == text:
                    return previous_payload
                return {"text": text}
            except (OSError, ValueError):
                return {}
        if fkind == "modules_txt":
            try:
                text = safe_read_text(fpath, allowed_roots)
                digest = self._digest(text)
                if previous_payload and previous_payload.get("digest") == digest:
                    return previous_payload
                return {"text": text, "digest": digest}
            except (OSError, ValueError):
                return {}
        if fkind == "python":
            disc = self._snapshot.discovery
            paths_map = app_paths if app_paths is not None else disc.app_paths
            ver = py_version if py_version is not None else disc.python_version
            try:
                text = safe_read_text(fpath, allowed_roots)
                digest = self._digest(text)
                if previous_payload and previous_payload.get("digest") == digest:
                    return previous_payload
                live = self._live_contributions.get(fpath)
                if live and live[:2] == (app_name, fkind) and live[2].get("digest") == digest:
                    return live[2]
                summary = self._summarize_python_text(text, fpath, app_name, paths_map, ver)
                summary["module"] = module_name
                summary["digest"] = digest
                return summary
            except (OSError, SensitivePathError, FileTooLargeError):
                return {"module": module_name}
        if fkind == "js":
            paths_map = app_paths if app_paths is not None else self._snapshot.discovery.app_paths
            rel_path = self._infer_app_relative_path(fpath, app_name, paths_map)
            js_refs: list[dict[str, Any]] = []
            js_api_refs: list[dict[str, Any]] = []
            digest: str | None = None
            try:
                text = safe_read_text(fpath, allowed_roots)
                digest = self._digest(text)
                if previous_payload and previous_payload.get("digest") == digest and "js_refs" in previous_payload:
                    return previous_payload
                from .js_analyzer import JSScanStatus, scan_js

                scan = scan_js(text, file_path=fpath, registry=self.get_registry())
                if scan.status is not JSScanStatus.UNAVAILABLE:
                    seen_dt_lines: set[tuple[str, int]] = set()
                    js_api_refs: list[dict[str, Any]] = []
                    for ref in scan.references:
                        val = ref.token.value
                        if not val:
                            continue
                        if ref.role == "doctype":
                            key = (val, int(ref.token.line))
                            if key not in seen_dt_lines:
                                seen_dt_lines.add(key)
                                js_refs.append({"dt": val, "l": int(ref.token.line), "c": int(ref.token.col)})
                        if ref.role in ("doctype", "field", "rpc", "route", "asset"):
                            stored_val = f"{ref.doctype}.{val}" if (ref.role == "field" and ref.doctype) else val
                            js_api_refs.append(
                                {
                                    "k": ref.role,
                                    "v": stored_val,
                                    "l": int(ref.token.line),
                                    "c": int(ref.token.col),
                                }
                            )
            except (OSError, SensitivePathError, FileTooLargeError):
                js_api_refs = []
            result_js: dict[str, Any] = {
                "module": module_name,
                "rel_path": rel_path,
                "js_refs": js_refs,
                "js_api_refs": js_api_refs,
            }
            if digest is not None:
                result_js["digest"] = digest
            return result_js
        if fkind == "hooks":
            disc = self._snapshot.discovery
            ver = py_version if py_version is not None else disc.python_version
            app_ver = self._initial_app_versions.get(app_name, disc.app_versions.get(app_name))
            try:
                text = safe_read_text(fpath, allowed_roots)
                digest = self._digest(text)
                if previous_payload and previous_payload.get("digest") == digest:
                    return previous_payload
                return self._hooks_payload(text, fpath, app_name, app_ver, ver, module_name)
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

    ) -> tuple[
        dict[str, PythonTreeNode],
        dict[str, PythonTreeNode],
        dict[str, tuple[str, ...]],
    ]:
        """Build full Python package/module/symbol tree, traced hooks, and JS assets."""

        python_tree: dict[str, PythonTreeNode] = OrderedDict()
        python_modules: dict[str, PythonTreeNode] = {}
        assets_by_app: dict[str, list[str]] = {}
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

            if fkind != "python":
                continue

            mod_dotted = payload.get("mod") or cls.infer_dotted_module(fpath, discovery.app_paths)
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
            app_assets,
        )

    @staticmethod
    def _assemble_traced_hooks(
        raw_call_sites: list[tuple[int, TracedHookCallSite]],
        raw_usages_by_hook: dict[str, list[tuple[int, HookRegistrationUsage]]],
        *,
        doctype_lookup: dict[str, str],
    ) -> dict[str, TracedHookInfo]:
        by_hook: dict[str, list[tuple[int, TracedHookCallSite]]] = {}
        for rank, site in raw_call_sites:
            by_hook.setdefault(site.hook_name, []).append((rank, site))

        dt_lookup = doctype_lookup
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
    ) -> WorkspaceState:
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
        reports: dict[str, ReportInfo] = {}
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
                reports[rep.name] = rep

        for app_info in apps.values():
            for mod in app_info.modules.values():
                mod.doctypes = OrderedDict(sorted(mod.doctypes.items()))
                mod.reports = OrderedDict(sorted(mod.reports.items()))
            app_info.modules = OrderedDict(sorted(app_info.modules.items()))

        doctype_lookup = OrderedDict(
            sorted((name.lower().strip(), name) for name in doctypes.keys())
        )
        python_tree, python_modules, app_assets = self._build_python_tree_and_assets(discovery, file_index, file_payloads)
        return WorkspaceState(
            discovery=discovery,
            apps=apps,
            doctypes=doctypes,
            reports=reports,
            doctype_lookup=doctype_lookup,
            file_index=file_index,
            file_payloads=file_payloads,
            python_tree=python_tree,
            python_modules=python_modules,
            app_assets=app_assets,
            dto_revision=self._dto_rev,
            customization_revision=self._cust_rev,
            hooks_revision=self._hooks_rev,
            buffer_revision=self._buf_rev,
        )

    def _classify_buffer_path(
        self, norm_path: str, snapshot: WorkspaceState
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

    def reconcile_paths(
        self,
        changed_paths: Sequence[str],
        deleted_paths: Sequence[str],
        *,
        reconciled: set[str] | None = None,
    ) -> WorkspaceState:
        with self._lock:
            disc = self._snapshot.discovery
            norm_changed = {normalize_path(p) for p in changed_paths if p}
            norm_deleted = {normalize_path(p) for p in deleted_paths if p}
            for path in tuple(norm_deleted):
                norm_deleted.update(self._indexed_descendants.get(path, ()))
            for path in tuple(norm_changed):
                if self.get_app_for_path(path) and os.path.isdir(path):
                    # Directory events can arrive without separate events for their descendants.
                    for root, dirs, files in os.walk(path, followlinks=False):
                        dirs[:] = [name for name in dirs if name not in IGNORED_DIRS]
                        norm_changed.update(os.path.join(root, name) for name in files)
                    norm_deleted.update(self._indexed_descendants.get(path, ()) - norm_changed
                                        if path in self._indexed_descendants else ())
            norm_deleted.difference_update(norm_changed)

            def rediscover():
                before = self._snapshot
                result = self.initialize(self._workspace_roots, self._configured_bench_path)
                if reconciled is not None:
                    after = self._snapshot
                    reconciled.update(path for path in before.file_index.keys() | after.file_index.keys()
                                      if before.file_payloads.get(path) != after.file_payloads.get(path))
                return result

            # If apps.txt / apps.json / modules.txt changed, or structural changes occurred, re-initialize cleanly
            site_root = disc.sites_dir
            if site_root and any(
                path.startswith(site_root + os.sep) and path not in {
                    os.path.join(site_root, "apps.txt"), os.path.join(site_root, "apps.json")
                }
                for path in norm_changed | norm_deleted
            ):
                old_site = self._site_context
                self._refresh_site_context()
                if old_site != self._site_context:
                    self._build_site_snapshot()
            if disc.apps_dir:
                for path in norm_changed:
                    try:
                        relative = pathlib.Path(path).relative_to(disc.apps_dir)
                    except ValueError:
                        continue
                    if relative.parts:
                        name = relative.parts[0]
                        if name not in disc.app_paths:
                            package = pathlib.Path(disc.apps_dir) / name / name
                            if any((package / marker).is_file() for marker in ("hooks.py", "modules.txt")):
                                return rediscover()
            structural_names = {"apps.json", "modules.txt"}
            if site_root and os.path.join(site_root, "apps.txt") in (norm_changed | norm_deleted):
                return rediscover()
            if any(
                os.path.basename(p).lower() in structural_names
                for p in (*norm_changed, *norm_deleted)
            ):
                return rediscover()

            if self._cache is None or disc.mode == "none":
                return self.get_snapshot()

            allowed_roots = self.allowed_roots(disc)
            snap = self._snapshot
            upserts: list[tuple[str, str, str, int, int, str]] = []
            deleted: list[str] = []
            parsed_updates: dict[str, tuple[str, str, dict[str, Any]]] = {}

            for p in norm_deleted:
                if p in self._file_stats or p in snap.file_index:
                    deleted.append(p)

            for p in norm_changed:
                if is_sensitive_path(p, allowed_roots) or not os.path.isfile(p):
                    if p in self._file_stats or p in snap.file_index:
                        deleted.append(p)
                    continue

                matched_app = self.get_app_for_path(p)
                if matched_app is None:
                    continue
                app_dir = pathlib.Path(disc.app_paths[matched_app])
                path = pathlib.Path(p)
                app_pkg_dir = app_dir / matched_app
                fkind = _classify_app_file(path, matched_app, app_pkg_dir)
                if fkind is None:
                    fkind = _classify_workspace_file(path, app_dir, app_pkg_dir)
                if fkind is None:
                    continue
                app_info = snap.apps.get(matched_app)
                mod_lookup = {scrub(name): name for name in app_info.modules} if app_info else {}
                mod_name = _module_from_path(path, app_pkg_dir, mod_lookup)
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
                    previous_payload=snap.file_payloads.get(p) if snap.file_index.get(p) == (matched_app, fkind) else None,
                )
                payload_json = json.dumps(payload, separators=(",", ":"))
                upserts.append((p, matched_app, fkind, st.st_mtime_ns, st.st_size, payload_json))
                parsed_updates[p] = (matched_app, fkind, payload)

            if not upserts and not deleted:
                return self.get_snapshot()

            self._cache.apply_delta(upserts, deleted, keep_unchanged_diagnostics=True)
            for path in deleted:
                self._file_stats.pop(path, None)
                self._track_indexed_path(path, False)
            for path, app, kind, mtime, size, _ in upserts:
                if path not in self._file_stats:
                    self._track_indexed_path(path, True)
                self._file_stats[path] = (app, kind, mtime, size)

            paths = set(deleted) | parsed_updates.keys()
            if reconciled is not None:
                reconciled.update(path for path in paths if path not in parsed_updates
                                  or snap.file_payloads.get(path) is not parsed_updates[path][2])
            new_snap = self._apply_content_delta(snap, parsed_updates, paths)
            if new_snap is snap:
                self._last_refresh_ts = time.monotonic()
                return self.get_snapshot()
            self._dto_rev += new_snap.dto_revision - snap.dto_revision
            self._cust_rev += new_snap.customization_revision - snap.customization_revision
            self._hooks_rev += new_snap.hooks_revision - snap.hooks_revision
            self._snapshot = replace(new_snap, dto_revision=self._dto_rev,
                                     customization_revision=self._cust_rev, hooks_revision=self._hooks_rev)
            for path, (_, _, payload) in parsed_updates.items():
                buf = self._buffers.get(path)
                if buf is not None and payload.get("digest") == self._digest(buf.text):
                    self._live_contributions.pop(path, None)
            self._python_count += sum(kind == "python" for _, kind, _ in parsed_updates.values()) - sum(
                snap.file_index.get(path, ("", ""))[1] == "python" for path in set(deleted) | parsed_updates.keys()
            )
            self._publish_visible_snapshot(changed_paths=paths)
            self._last_refresh_ts = time.monotonic()
            return self.get_snapshot()

    def _track_indexed_path(self, path: str, added: bool) -> None:
        parent = os.path.dirname(path)
        while parent:
            if added:
                self._indexed_descendants.setdefault(parent, set()).add(path)
            else:
                bucket = self._indexed_descendants.get(parent)
                if bucket:
                    bucket.discard(path)
                    if not bucket:
                        self._indexed_descendants.pop(parent, None)
            upper = os.path.dirname(parent)
            if upper == parent:
                break
            parent = upper

    def _apply_content_delta(self, snap, parsed_updates, changed_paths):
        changed_paths = {path for path in changed_paths
                         if path not in parsed_updates
                         or snap.file_payloads.get(path) is not parsed_updates[path][2]
                         or snap.file_index.get(path) != parsed_updates[path][:2]}
        if not changed_paths:
            return snap
        parsed_updates = {path: parsed_updates[path] for path in changed_paths if path in parsed_updates}
        disc = snap.discovery
        deleted = changed_paths - parsed_updates.keys()
        file_index = snap.file_index.copy()
        file_payloads = snap.file_payloads.copy()
        kinds = {snap.file_index.get(path, ("", ""))[1] for path in changed_paths}
        kinds.update(kind for _, kind, _ in parsed_updates.values())
        changes_schema = "doctype_json" in kinds
        changes_report = "report_json" in kinds
        doctypes = dict(snap.doctypes) if changes_schema else snap.doctypes
        doctype_lookup = OrderedDict(snap.doctype_lookup) if changes_schema else snap.doctype_lookup
        apps = OrderedDict(snap.apps) if changes_schema or changes_report else snap.apps

        dto_changed = False
        cust_changed = False
        hooks_changed = False
        changed_modules: dict[str, tuple[str, str, dict[str, Any]] | None] = {}
        changed_assets: set[str] = set()
        hook_updates = {}
        touched_hook_file = False
        changed_doctypes = set()
        customization_files = snap.customization_files.copy()
        touched_modules: set[tuple[str, str]] = set()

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
            touched_modules.add((app_nm, mod_nm))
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
            nonlocal dto_changed, cust_changed, touched_hook_file
            old_meta = file_index.pop(fpath, None)
            old_payload = file_payloads.pop(fpath, None) or {}
            if old_meta is None:
                return
            old_app, old_kind = old_meta
            if old_kind == "python" and old_payload.get("mod"):
                changed_modules[old_payload["mod"]] = None
            elif old_kind == "js":
                changed_assets.add(old_app)
            if customization_files.pop(fpath, None):
                cust_changed = True
            if snap.hook_traces is not None and fpath in snap.hook_traces.files:
                hook_updates[fpath] = None
            if old_kind == "doctype_json":
                dto_changed = True
                old_name = old_payload.get("name")
                if isinstance(old_name, str) and old_name:
                    changed_doctypes.add(old_name.lower().strip())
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
                touched_hook_file = True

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
                changed_doctypes.add(schema.name.lower().strip())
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
                customization_files[p] = (app_name, fkind)
                cust_changed = True
            elif fkind == "python" and payload.get("mod"):
                changed_modules[payload["mod"]] = (p, app_name, payload)
            elif fkind == "js":
                changed_assets.add(app_name)
            if fkind == "hooks":
                touched_hook_file = True
            if self._has_hook_contribution(fkind, payload):
                hook_updates[p] = FileHooks.from_payload(p, app_name, snap.app_kinds[app_name], payload)

        if dto_changed:
            for app_name, module_name in touched_modules:
                module = apps[app_name].modules[module_name]
                module.doctypes = OrderedDict(sorted(module.doctypes.items()))
                module.reports = OrderedDict(sorted(module.reports.items()))
            if changes_schema:
                doctype_lookup = OrderedDict(sorted(doctype_lookup.items()))

        python_tree, python_modules, symbols = self._patch_python_tree(snap, changed_modules)
        hook_index = snap.hook_traces or HookTraceIndex.empty()
        if hook_updates or changed_doctypes:
            hook_index = hook_index.apply(
                hook_updates, snap.app_ranks, doctype_lookup, changed_doctypes, self._assemble_traced_hooks,
                empty_doctypes_changed=bool(snap.doctypes) != bool(doctypes),
            )
        traced_hooks = hook_index.traces
        trace_changes = hook_index.changed_names if hook_index is not snap.hook_traces else frozenset()
        hooks_changed = touched_hook_file or bool(trace_changes)
        discovered_hooks = snap.discovered_hooks
        if trace_changes:
            discovered_hooks = (discovered_hooks - trace_changes) | {name for name in trace_changes if name in traced_hooks}
        app_assets = dict(snap.app_assets)
        for app in changed_assets:
            previous = set(app_assets.get(app, ()))
            for path in changed_paths:
                old_owner, old_kind = snap.file_index.get(path, ("", ""))
                if old_owner == app and old_kind == "js":
                    previous.discard(snap.file_payloads.get(path, {}).get("rel_path"))
                entry = parsed_updates.get(path)
                if entry and entry[:2] == (app, "js") and entry[2].get("rel_path"):
                    previous.add(entry[2]["rel_path"])
            app_assets[app] = tuple(sorted(previous))

        by_file = dict(snap.endpoints_by_file)
        for path in changed_paths:
            by_file.pop(path, None)
            entry = parsed_updates.get(path)
            if entry and entry[1] == "python" and entry[2].get("wl"):
                by_file[path] = self._file_endpoints(path, entry[0], entry[2])
        endpoints_changed = any(path in snap.endpoints_by_file or path in by_file for path in changed_paths)
        endpoints = snap.endpoints if not endpoints_changed else tuple(
            endpoint for path in sorted(by_file) for endpoint in by_file[path]
        )

        updated = replace(
            snap, apps=apps, doctypes=doctypes, doctype_lookup=doctype_lookup,
            file_index=file_index, file_payloads=file_payloads, python_tree=python_tree,
            python_modules=python_modules, discovered_hooks=discovered_hooks, traced_hooks=traced_hooks,
            known_hook_names=self._registry.known_hook_names | discovered_hooks,
            app_assets=app_assets, hook_traces=hook_index, symbols=symbols, endpoints=endpoints,
            endpoints_by_file=by_file, customization_files=customization_files,
            symbol_revision=snap.symbol_revision + int(bool(changed_modules)),
            reports=({name: report for app in apps.values() for module in app.modules.values()
                      for name, report in module.reports.items()} if changes_report else snap.reports),
            dto_revision=snap.dto_revision + int(dto_changed),
            customization_revision=snap.customization_revision + int(cust_changed),
            hooks_revision=snap.hooks_revision + int(hooks_changed),
        )
        names_changed = any(snap.doctype_lookup.get(key) != doctype_lookup.get(key) for key in changed_doctypes)
        if touched_hook_file or names_changed or any(
            module in snap.override_doctypes_by_module for module in changed_modules
        ):
            updated = self._set_merged_hooks(updated)
        single_flags_changed = any(
            getattr(snap.get_doctype(name), "issingle", None) != getattr(updated.get_doctype(name), "issingle", None)
            for name in changed_doctypes
        )
        return self._set_search_indexes(
            updated, doctypes=names_changed or single_flags_changed, reports=changes_report,
            endpoints=endpoints_changed, hooks=discovered_hooks != snap.discovered_hooks,
        )

    @staticmethod
    def _has_hook_contribution(kind, payload):
        return kind == "hooks" or kind == "python" and any(
            payload.get(key) for key in ("hooks", "hook_wrappers", "wrapper_candidates")
        )

    def _patch_python_tree(self, snap, changed_modules):
        if not changed_modules:
            return snap.python_tree, snap.python_modules, snap.symbols
        tree = dict(snap.python_tree)
        modules = snap.python_modules.copy()
        symbols = snap.symbols.copy()
        for dotted, entry in changed_modules.items():
            top_app = dotted.split(".", 1)[0]
            old = modules.get(dotted)
            if old:
                for symbol in old.symbols.values():
                    symbols.pop(symbol.dotted_path, None)
            if entry:
                path, app, payload = entry
                current = PythonTreeNode(
                    dotted.rsplit(".", 1)[-1], dotted,
                    "package" if os.path.basename(path) == "__init__.py" or (old and old.children) else "module",
                    app, path, old.children if old else {},
                    self._symbols_from_py_summary(path, app, payload),
                )
                symbols.update((sym.dotted_path, sym) for sym in current.symbols.values())
            elif old and (old.children or dotted == top_app):
                current = replace(old, kind="package", file_path=None, symbols={})
            else:
                current = None
            key = dotted
            while True:
                if current is None:
                    modules.pop(key, None)
                else:
                    modules[key] = current
                parent, _, name = key.rpartition(".")
                if not parent:
                    if current is not None:
                        tree[key] = current
                    break
                parent_node = modules.get(parent)
                children = dict(parent_node.children) if parent_node else {}
                if current is None:
                    children.pop(name, None)
                else:
                    children[name] = current
                if parent_node and not children and not parent_node.file_path and "." in parent:
                    current = None
                elif parent_node:
                    current = replace(parent_node, kind="package", children=children)
                else:
                    current = PythonTreeNode(parent.rsplit(".", 1)[-1], parent, "package", top_app, children=children)
                key = parent
        return tree, modules, symbols

    def file_diagnostic_version(self, path: str) -> tuple[int, int] | None:
        stat = self._file_stats.get(path)
        return stat[2:] if stat else None

    def refresh_if_stale(self, ttl_seconds: float = 2.0) -> WorkspaceState:
        with self._lock:
            if not self._workspace_roots:
                return self._snapshot
            if (time.monotonic() - self._last_refresh_ts) >= ttl_seconds:
                return self.initialize(self._workspace_roots, self._configured_bench_path)
            return self.get_snapshot()

    def set_buffer(
        self,
        path_or_uri: str,
        text: str,
        language_id: str,
        version: int | None = None,
    ) -> None:
        with self._lock:
            norm = normalize_path(path_or_uri)
            if is_sensitive_path(norm):
                return
            previous = self._buffers.get(norm)
            if previous is not None and previous.text == text and previous.language_id == language_id:
                self._buffers[norm] = replace(previous, version=version)
                return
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

            old = self._live_contributions.get(norm)
            self._prepare_live_contribution(norm, text)
            live = self._live_contributions.get(norm)
            if live is not None:
                live_app, live_kind, live_payload = live
                try:
                    contrib, _ = _payload_to_contribution(
                        norm,
                        live_app,
                        live_kind,
                        time.time_ns(),
                        len(text.encode("utf-8")),
                        json.dumps(live_payload, separators=(",", ":")),
                    )
                    self.overlays.set_overlay(norm, contrib)
                except Exception:
                    self.overlays.clear_overlay(norm)
            else:
                self.overlays.clear_overlay(norm)
            if old != live or fkind in ("fixture_json", "custom_json", "hooks"):
                self._publish_visible_snapshot(changed_paths={norm})
            else:
                current = self._visible_snapshot or self._snapshot
                self._visible_snapshot = replace(current, buffer_revision=self._buf_rev)
                if self._site_snapshot is current:
                    self._site_snapshot = self._visible_snapshot

    def remove_buffer(self, path_or_uri: str) -> None:
        with self._lock:
            norm = normalize_path(path_or_uri)
            self._python_sources.pop(norm, None)
            self.overlays.clear_overlay(norm)
            removed = self._buffers.pop(norm, None)
            if removed is None:
                return
            self._buf_rev += 1
            _, fkind = self._classify_buffer_path(norm, self._snapshot)
            if fkind in ("fixture_json", "custom_json"):
                self._cust_rev += 1
            elif fkind == "hooks":
                self._hooks_rev += 1

            old = self._live_contributions.pop(norm, None)
            if old is None:
                current = self._visible_snapshot or self._snapshot
                self._visible_snapshot = replace(current, buffer_revision=self._buf_rev)
                if self._site_snapshot is current:
                    self._site_snapshot = self._visible_snapshot
                return
            if old[1] == "doctype_json":
                self._dto_rev += 1
            if old[1] == "python" and any(old[2].get(k) for k in ("hooks", "hook_wrappers", "wrapper_candidates")):
                self._hooks_rev += 1
            self._publish_visible_snapshot(changed_paths={norm})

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

    @staticmethod
    def _digest(text: str) -> str:
        from .models import digest_source_text  # pylint: disable=import-outside-toplevel

        return digest_source_text(text)

    @classmethod
    def _json_hook_value(cls, value):
        """Keep the static hook values needed by the merged hook index."""
        if isinstance(value, dict):
            return {key: cls._json_hook_value(item) for key, item in value.items() if isinstance(key, str)}
        if isinstance(value, (list, tuple)):
            return [cls._json_hook_value(item) for item in value]
        if isinstance(value, (str, int, float, bool)) or value is None:
            return value
        return None

    def _hooks_payload(self, text, path, app, version, py_version, module):
        from .hooks_evaluator import evaluate_hooks_text

        values, opaque = evaluate_hooks_text(
            text, app, path, app_version=version, py_version=py_version,
            registry=self._registry, include_all=True,
        )
        return {
            "module": module, "digest": self._digest(text), "app_version": version,
            "hook_usages": _summarize_hooks_py_text(
                text, path, app, version, py_version, self._registry, evaluated=values
            ),
            "hook_values": self._json_hook_value(values), "opaque_hooks": [asdict(item) for item in opaque],
            "text": text,
        }

    def _prepare_live_contribution(self, path: str, text: str) -> None:
        snap = self._snapshot
        app, kind = self._classify_buffer_path(path, snap)
        old = self._live_contributions.pop(path, None)
        if app is None or kind is None or is_sensitive_path(path, self.allowed_roots(snap.discovery)):
            return
        disk = snap.file_payloads.get(path, {})
        if disk.get("digest") == self._digest(text) or ("text" in disk and disk["text"] == text):
            return
        disc = snap.discovery
        module = disk.get("module") or _module_from_path(
            pathlib.Path(path), pathlib.Path(disc.app_paths[app]) / app, {},
        )
        if kind == "python":
            payload = self._summarize_python_text(text, path, app, disc.app_paths, disc.python_version)
        elif kind == "hooks":
            payload = self._hooks_payload(text, path, app, disc.app_versions.get(app), disc.python_version, module)
        elif kind in ("fixture_json", "custom_json"):
            try:
                payload = {"records": json.loads(text)}
            except ValueError:
                payload = {}
        elif kind == "patches_txt":
            payload = {"text": text}
        elif kind == "doctype_json":
            schema = _parse_doctype_json(text, app, module, os.path.dirname(path), path)
            if schema is None:
                if old is not None:
                    self._live_contributions[path] = old
                return
            payload = schema.to_dict()
            self._dto_rev += 1
        else:
            return
        payload["digest"] = self._digest(text)
        payload["module"] = module if kind != "doctype_json" else payload["module"]
        self._live_contributions[path] = (app, kind, payload)
        if kind == "python" and (
            payload.get("hooks") or payload.get("wrapper_candidates")
            or disk.get("hooks") or disk.get("wrapper_candidates")
        ):
            self._hooks_rev += 1

    def _populate_lookups(self, snapshot: WorkspaceState) -> WorkspaceState:
        disc = snapshot.discovery
        app_ranks = {app: rank for rank, app in enumerate(disc.app_order)}
        app_kinds = {app: classify_app_kind(app, disc) for app in disc.app_order}
        contributions = {path: FileHooks.from_payload(path, app, app_kinds[app], snapshot.file_payloads[path])
                         for path, (app, kind) in snapshot.file_index.items()
                         if self._has_hook_contribution(kind, snapshot.file_payloads[path])}
        hook_index = HookTraceIndex.empty().apply(
            contributions, app_ranks, snapshot.doctype_lookup, (), self._assemble_traced_hooks,
        )
        snapshot = replace(
            snapshot, known_hook_names=self._registry.known_hook_names | frozenset(hook_index.traces),
            hook_traces=hook_index, traced_hooks=hook_index.traces, discovered_hooks=frozenset(hook_index.traces),
            app_ranks=app_ranks, app_kinds=app_kinds,
            file_index=dict(snapshot.file_index), file_payloads=dict(snapshot.file_payloads),
            python_modules=dict(snapshot.python_modules),
            endpoints=self._endpoints(snapshot),
            endpoints_by_file={path: self._file_endpoints(path, app, snapshot.file_payloads[path])
                               for path, (app, kind) in snapshot.file_index.items()
                               if kind == "python" and snapshot.file_payloads[path].get("wl")},
            symbols=dict((symbol.dotted_path, symbol)
                                for node in snapshot.python_modules.values() for symbol in node.symbols.values()),
            reports={name: report for app in snapshot.apps.values() for module in app.modules.values()
                     for name, report in module.reports.items()},
        )
        snapshot = replace(snapshot, customization_files=dict(
            (path, meta) for path, meta in snapshot.file_index.items() if meta[1] in ("fixture_json", "custom_json")
        ))
        snapshot = self._set_merged_hooks(snapshot)
        return self._set_search_indexes(snapshot, doctypes=True, reports=True, endpoints=True, hooks=True, symbols=True)

    def _set_merged_hooks(self, snapshot):
        from .hooks_evaluator import merge_indexed_hooks

        merged = merge_indexed_hooks(snapshot, self._registry)
        classes = {}
        events = {}
        overrides = {}

        def register(bucket, target, doctype):
            module, _, name = target.rpartition(".")
            if module and doctype in snapshot.doctypes:
                bucket.setdefault(module, {}).setdefault(name, set()).add(doctype)

        for doctype, chain in merged.override_doctype_class.items():
            for entry in chain.entries:
                register(classes, entry.target, doctype)
                module = entry.target.rpartition(".")[0]
                overrides.setdefault(module, set()).add(doctype)
                node = snapshot.get_python_module(module)
                payload = snapshot.file_payloads.get(node.file_path, {}) if node else {}
                alias = payload.get("imports", {}).get(entry.target.rsplit(".", 1)[-1])
                if alias:
                    from .dep_inspector import DepInspector

                    target = DepInspector._resolve_relative_import(module, node.file_path, alias)
                    if target:
                        overrides.setdefault(target.rpartition(".")[0], set()).add(doctype)
        for doctype, handlers in merged.doc_events.items():
            for entries in handlers.values():
                for entry in entries:
                    register(events, entry.target, doctype)

        def unique(names):
            return {name: next(iter(doctypes)) for name, doctypes in names.items() if len(doctypes) == 1}

        bindings = {module: (unique(classes.get(module, {})), unique(events.get(module, {})))
                    for module in classes.keys() | events.keys()}
        summary = {
            "docEventCount": sum(len(entries) for handlers in merged.doc_events.values() for entries in handlers.values()),
            "overrideCount": len(merged.override_doctype_class) + len(merged.override_whitelisted_methods),
            "opaqueCount": len(merged.opaque_hooks),
            "opaqueHooks": [
                {"app": item.app_name, "hook": item.hook_name, "file": item.file_path,
                 "line": item.line, "raw": item.raw_expr}
                for item in merged.opaque_hooks
            ],
        }
        signatures = []
        for name in snapshot.discovery.app_order:
            app = snapshot.apps[name]
            payload = snapshot.file_payloads.get(os.path.normcase(os.path.join(app.path, name, "hooks.py")), {})
            signatures.append(payload.get("digest", ""))
        return replace(snapshot, merged_hooks=merged, bindings_by_module=bindings, hooks_summary=summary,
                       hooks_signature=self._digest("|".join(signatures)),
                       override_doctypes_by_module={module: frozenset(names) for module, names in overrides.items()})

    @staticmethod
    def _set_search_indexes(snapshot, *, doctypes=False, reports=False, endpoints=False, hooks=False, symbols=False):
        if hooks:
            names = sorted(snapshot.known_hook_names)
            return replace(snapshot, hook_names_signature=FrappeEngine._digest("|".join(names)))
        return snapshot

    def _publish_visible_snapshot(self, *, refresh_site: bool = False, changed_paths=None) -> None:
        base = self._snapshot
        active = self._live_contributions
        if not active:
            visible = base
        elif changed_paths is not None and self._visible_snapshot is not None:
            records = self._visible_records(changed_paths)
            visible = self._apply_content_delta(self._visible_snapshot, records, changed_paths)
        else:
            visible = self._apply_content_delta(base, active, set(active))
        self._visible_snapshot = replace(
            visible, known_hook_names=self._registry.known_hook_names | visible.discovered_hooks,
            dto_revision=self._dto_rev, hooks_revision=self._hooks_rev,
            customization_revision=self._cust_rev, buffer_revision=self._buf_rev,
        )

        if refresh_site:
            self._refresh_site_context()
        self._build_site_snapshot(changed_paths)

    def _visible_records(self, paths):
        records = {}
        for path in paths:
            if path in self._live_contributions:
                records[path] = self._live_contributions[path]
            elif meta := self._snapshot.file_index.get(path):
                records[path] = (*meta, self._snapshot.file_payloads[path])
        return records

    def _resolve_site_context(self, disc: BenchDiscovery) -> tuple[SiteContext, tuple[str, ...]]:
        available = tuple(self._discover_sites(disc))
        site = self._selected_site or disc.default_site
        if site and available and site not in available:
            site = disc.default_site if disc.default_site in available else None
        if disc.sites_dir:
            root = pathlib.Path(disc.sites_dir)
            bench_apps = tuple(_read_apps_txt(root, self.allowed_roots(disc))) or disc.app_order
        else:
            bench_apps = disc.app_order
        return resolve_site_context(disc.sites_dir, site, bench_apps), available

    def _refresh_site_context(self) -> None:
        self._site_context, self._available_sites = self._resolve_site_context(self._snapshot.discovery)

    def _build_site_snapshot(self, changed_paths=None) -> None:
        snap = self._visible_snapshot or self._snapshot
        self._site_snapshot = self._make_site_snapshot(snap, self._site_context, changed_paths)

    def _make_site_snapshot(self, snap, site_context, changed_paths=None) -> WorkspaceState:
        from .schema_index import EditorSchemas, changed_doctypes
        from .schema_merger import SchemaMerger

        order = tuple(name for name in site_context.apps if name in snap.apps)
        allowed = frozenset(order)
        current = self._site_snapshot
        incremental = changed_paths is not None and current is not None and current.discovery.app_order == order
        if order == snap.discovery.app_order:
            view = snap
        elif incremental:
            updates = {path: record for path, record in self._visible_records(changed_paths).items()
                       if record[0] in allowed}
            paths = updates.keys() | {path for path in changed_paths if path in current.file_index}
            if not paths:
                return current
            view = self._apply_content_delta(current, updates, paths)
        else:
            disc = replace(snap.discovery, app_order=order,
                           app_paths={name: snap.discovery.app_paths[name] for name in order},
                           app_versions={name: snap.discovery.app_versions.get(name) for name in order})
            modules = {name: {scrub(m): m for m in snap.apps[name].modules} for name in order}
            records = {path: (*meta, snap.file_payloads.get(path, {}))
                       for path, meta in snap.file_index.items() if meta[0] in allowed}
            view = self._populate_lookups(self._build_snapshot(disc, modules, records))

        previous = current.editor_schemas if incremental else None
        affected = changed_doctypes(current, view, changed_paths) if previous else None
        if previous is not None and not affected:
            schemas = previous
        else:
            with self.editor_view(replace(view, editor_schemas=None)):
                merger = SchemaMerger(self, indexed_only=True)
                schemas = EditorSchemas.build(merger, view, previous, affected)
        return replace(view, editor_schemas=schemas, source_index_ready=snap.source_index_ready)

    @contextmanager
    def editor_view(self, snapshot=None):
        view = snapshot or self._site_snapshot or self._visible_snapshot or self._snapshot
        token = _EDITOR_SNAPSHOT.set((self, view))
        try:
            yield view
        finally:
            _EDITOR_SNAPSHOT.reset(token)

    def configure_editor(self, site, disabled_apps, disabled_by_site) -> SiteContext:
        with self._lock:
            self._selected_site = site if isinstance(site, str) else None
            self._disabled_apps = frozenset(disabled_apps)
            self._disabled_by_site = {name: frozenset(apps) for name, apps in disabled_by_site.items()}
            previous = self._site_context
            self._refresh_site_context()
            if previous != self._site_context or self._site_snapshot is None:
                self._build_site_snapshot()
            return self._site_context

    def is_bench_app(self, name: str) -> bool:
        return name in self._snapshot.apps

    def get_app_for_path(self, path: str) -> str | None:
        snap = self._snapshot
        key = os.path.normcase(os.path.abspath(path))
        meta = snap.file_index.get(key)
        if meta is not None:
            return meta[0]
        while key:
            owner = self._app_roots.get(key)
            if owner is not None:
                return owner
            parent = os.path.dirname(key)
            if parent == key:
                break
            key = parent
        return None

    @property
    def site_context(self) -> SiteContext:
        return self._site_context

    def is_lsp_enabled(self, path: str, *, context: SiteContext | None = None) -> bool:
        app = self.get_app_for_path(path)
        site = (context or self._site_context).site
        return app not in self._disabled_apps and app not in self._disabled_by_site.get(site, ())

    def get_snapshot(self) -> WorkspaceState:
        selected = _EDITOR_SNAPSHOT.get()
        if selected is not None and selected[0] is self:
            return selected[1]
        return self._visible_snapshot or self._snapshot

    def search_doctypes(self, query: str, max_count: int = 10, *, single_only=False) -> list[str]:
        snap = self.get_snapshot()
        q = normalize_completion_query(query)
        if single_only:
            names = [name for name, schema in snap.doctypes.items() if schema.issingle]
        else:
            names = list(snap.doctype_lookup.values())
        if not q:
            return names[:max_count]
        prefix: list[str] = []
        sub: list[str] = []
        for name in names:
            norm = normalize_completion_query(name)
            if norm.startswith(q):
                prefix.append(name)
            elif q in norm:
                sub.append(name)
        ordered = (prefix + sub) if not single_only else (prefix + sub)
        return ordered[:max_count]

    def search_reports(self, query: str, max_count: int = 30) -> list[str]:
        snap = self.get_snapshot()
        q = normalize_completion_query(query)
        names = sorted(snap.reports)
        if not q:
            return names[:max_count]
        prefix = [n for n in names if normalize_completion_query(n).startswith(q)]
        sub = [n for n in names if not normalize_completion_query(n).startswith(q) and q in normalize_completion_query(n)]
        return (prefix + sub)[:max_count]

    def search_hook_names(self, query: str):
        snap = self.get_snapshot()
        q = normalize_completion_query(query)
        names = sorted(snap.known_hook_names) if snap.file_index else sorted(self._registry.known_hook_names)
        if not q:
            return iter(names)
        return (name for name in names if q in normalize_completion_query(name))

    def get_doctype(self, name: str) -> DocTypeSchema | None:
        depend_on("doctype", name)
        return self.get_snapshot().get_doctype(name)

    def get_file_info(self, path: str) -> tuple[str, str] | None:
        return self.get_snapshot().get_file_info(path)

    def get_symbol(self, dotted_path: str) -> PythonSymbolNode | None:
        return self.get_snapshot().get_symbol(dotted_path)

    def close(self) -> None:
        with self._lock:
            self._python_sources.clear()
            self.overlays.clear_all()
            if self._cache is not None:
                self._cache.close()
                self._cache = None
            self.sqlite_store = None
            self.cache_store = None
            self.dependency_store = None
            self.query_service = None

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

    @staticmethod
    def _dotted_path_for_app(file_path: str, app_dir: str) -> str | None:
        try:
            parts = list(pathlib.Path(file_path).relative_to(app_dir).parts)
        except ValueError:
            return None
        if not parts:
            return None
        if parts[-1] == "__init__.py":
            parts.pop()
        else:
            parts[-1] = pathlib.Path(parts[-1]).stem
        return ".".join(parts)

    def _summarize_python_text(
        self,
        code: str,
        fpath: str,
        app_name: str,
        app_paths: dict[str, str],
        py_ver: tuple[int, int],
    ) -> dict[str, Any]:
        from .ast_indexer import try_fast_python_analysis
        from .parso_analyzer import analyze_python

        reg = self.get_registry()
        analysis = try_fast_python_analysis(code, file_path=fpath, registry=reg)
        if analysis is None:
            analysis = analyze_python(
                code,
                file_path=fpath,
                py_version=py_ver,
                registry=reg,
                check_syntax=False,
            )
        app_dir = app_paths.get(app_name)
        mod_dotted = self._dotted_path_for_app(fpath, app_dir) if app_dir else None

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
                "el": fn.end_line,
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
                "el": c.end_line,
                "b": list(c.bases),
                "rf": [
                    {"n": rf.fieldname, "s": rf.source, "l": rf.line}
                    for rf in c.runtime_fields
                ],
                "m": [
                    {
                        "n": m.name,
                        "q": m.qualname,
                        "l": m.line,
                        "el": m.end_line,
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
        api_calls = [
            {
                "c": call.callee,
                "dt": call.doctype_arg,
                "f": list(call.field_args),
                "ff": [[dt_o, fn_o] for dt_o, fn_o in call.filter_field_targets],
                "callable": call.callable_arg,
                "role": call.role_arg,
                "pf": call.print_format_arg,
                "l": call.line,
                "col": call.col,
            }
            for call in analysis.frappe_calls
            if (
                call.doctype_arg
                or call.filter_field_targets
                or call.callable_arg
                or call.role_arg
                or call.print_format_arg
                or call.callee.startswith("frappe.db.")
            )
        ]
        from .click_commands import collect_click_command_specs, is_commands_module_path

        click_cmds: list[dict[str, Any]] = []
        is_bench_cli_repo = False
        if is_commands_module_path(fpath):
            click_cmds = [s.to_dict() for s in collect_click_command_specs(fpath, code)]
            norm_f = fpath.replace("\\", "/").lower()
            is_bench_cli_repo = norm_f.endswith("/bench/commands/__init__.py") or "/bench/commands/" in norm_f
        desktop_entries: list[dict[str, Any]] = []
        if fpath.replace("\\", "/").lower().endswith("/config/desktop.py"):
            from .module_meta import parse_desktop_py

            desktop_entries = [
                {
                    "module_name": e.module_name,
                    "module_slug": e.module_slug,
                    "label": e.label,
                    "icon": e.icon,
                    "color": e.color,
                    "link": e.link,
                    "description": e.description,
                    "line": e.line,
                }
                for e in parse_desktop_py(code)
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
        from .dep_inspector import DepInspector

        wrapper_candidates = [
            {**candidate, "callee": DepInspector._resolve_relative_import(mod_dotted, fpath, candidate["callee"])}
            if mod_dotted and candidate["callee"].startswith(".") else candidate
            for candidate in analysis.wrapper_candidates
        ]
        has_exec = any(fn.name == "execute" for fn in analysis.functions)
        return {
            "app": app_name,
            "mod": mod_dotted,
            "fns": fns,
            "cls": cls_list,
            "wl": wl,
            "calls": dt_calls,
            "api_calls": api_calls,
            "click_cmds": click_cmds,
            "is_bench_cli_repo": is_bench_cli_repo,
            "desktop_entries": desktop_entries,
            "hooks": hooks_payload,
            "hook_wrappers": wrappers_payload,
            "has_exec": has_exec,
            "wrapper_candidates": wrapper_candidates,
            "imports": analysis.imports,
            "module_vars": analysis.module_vars,
        }

    def get_traced_hooks(self) -> dict[str, TracedHookInfo]:
        return self.get_snapshot().traced_hooks

    def get_hook_info(self, hook_name: str) -> TracedHookInfo | None:
        return self.get_snapshot().get_hook(hook_name)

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
            self._registry = self._registry_override or get_registry(self.get_frappe_version())
            self._refresh_registry_lookups()

    def _refresh_registry_lookups(self):
        self._snapshot = self._set_merged_hooks(self._set_search_indexes(replace(
            self._snapshot, known_hook_names=self._registry.known_hook_names | self._snapshot.discovered_hooks,
        ), hooks=True))
        self._publish_visible_snapshot()

    def set_registry_override(self, registry: VersionedRegistry | None) -> None:
        """Override the resolved registry directly (primarily for testing custom deltas)."""
        with self._lock:
            self._registry_override = registry
            self._registry = registry or get_registry(self.get_frappe_version())
            self._refresh_registry_lookups()

    def get_frappe_version(self) -> str | None:
        """Return configured Frappe version override or auto-detected ``frappe`` app version."""
        discovery = self._snapshot.discovery
        return (self._configured_frappe_version or discovery.configured_frappe_version
                or self._initial_app_versions.get("frappe"))

    def get_frappe_major_version(self) -> int | None:
        """Return the parsed major Frappe version (or ``None`` if unknown/develop)."""
        parsed = parse_frappe_version(self.get_frappe_version())
        if parsed is None or parsed.is_develop:
            return None
        return parsed.major

    def get_registry(self) -> VersionedRegistry:
        return self._registry

    def get_known_hook_names(self) -> frozenset[str]:
        depend_on("hook_names", "")
        snap = self.get_snapshot()
        return snap.known_hook_names or self._registry.known_hook_names

    def is_known_hook(self, name: str) -> bool:
        return name in self.get_known_hook_names()

    def get_python_tree(self) -> dict[str, PythonTreeNode]:
        return self.get_snapshot().python_tree

    def get_python_module(self, dotted_path: str) -> PythonTreeNode | None:
        return self.get_snapshot().get_python_module(dotted_path.strip())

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
        snap = self.get_snapshot()
        _get_mod = snap.get_python_module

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
                candidates = (
                    dotted
                    for dotted, sym in snap.symbols.items()
                    if q in dotted.lower() or q in sym.name.lower()
                )
                for dotted in candidates:
                    sym = snap.symbols[dotted]
                    if sym.dotted_path in seen_paths or not _symbol_matches_target(
                        sym, allow_methods=(target_kind == "whitelisted")
                    ):
                        continue
                    results.append(_pack_sym(sym))
                    if len(results) >= max_count:
                        break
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

    def build_python_index(self) -> int:
        """Return the count of Python files in the unified index."""
        return self._python_count

    @staticmethod
    def _file_endpoints(path, app_name, payload):
        return tuple(
            WhitelistedApiInfo(
                dotted_path=item["d"], app_name=app_name, file_path=path,
                line=item.get("l", 1), params=tuple(item.get("p", ())),
                allow_guest=bool(item.get("g")), docstring=item.get("doc"),
            ) for item in payload.get("wl", ())
        )

    @classmethod
    def _endpoints(cls, snapshot: WorkspaceState) -> tuple[WhitelistedApiInfo, ...]:
        return tuple(
            item for path, (app, kind) in sorted(snapshot.file_index.items()) if kind == "python"
            for item in cls._file_endpoints(path, app, snapshot.file_payloads[path])
        )

    def get_whitelisted_apis(
        self, *, query: str = "", app: str | None = None, allow_guest_only: bool = False, limit: int | None = None,
    ) -> list[WhitelistedApiInfo]:
        from itertools import islice

        snap = self.get_snapshot()
        q = (query or "").strip().lower()
        matches = (
            item
            for item in snap.endpoints
            if (not app or item.app_name == app)
            and (not allow_guest_only or item.allow_guest)
            and (not q or q in item.dotted_path.lower() or q in (item.docstring or "").lower())
        )
        return list(islice(matches, limit)) if limit is not None else list(matches)

    def get_available_sites(self) -> list[str]:
        return list(self._available_sites)

    @staticmethod
    def _discover_sites(disc: BenchDiscovery) -> list[str]:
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
        depend_on("patches", app_name)
        snap = self.get_snapshot()
        app_info = snap.apps.get(app_name)
        if app_info is None:
            return set()
        patches_path = os.path.join(app_info.path, app_name, "patches.txt")
        text = snap.file_payloads.get(os.path.normcase(patches_path), {}).get("text", "")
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

        if snap.editor_schemas is not None:
            incoming = snap.editor_schemas.incoming_links(eff.name)
        else:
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

        field_attr_re = re.compile(rf"(?:\.{re.escape(fieldname)}\b|[\"']{re.escape(fieldname)}[\"'])")
        tab_dt_needle = f"tab{canon_dt}"

        # 3. Scan Python files (indexed calls + controller/report attribute checks)
        for fpath, (app_name, fkind) in sorted(snap.file_index.items()):
            if fkind == "python":
                entry = snap.file_payloads.get(fpath)
                matched_lines: set[int] = set()
                if entry is not None:
                    for call in entry.get("calls") or []:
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


# Spawned workers return file contributions. The parent owns SQLite and publishes snapshots.
_INDEX_WORKER = None


def _initialize_index_worker(discovery, allowed_roots, registry_version):
    global _INDEX_WORKER
    engine = FrappeEngine()
    engine._initial_app_versions = discovery.app_versions
    engine._registry = get_registry(registry_version)
    _INDEX_WORKER = (engine, discovery, allowed_roots)


def _analyze_index_entry(entry):
    engine, discovery, roots = _INDEX_WORKER
    path, app, kind, mtime_ns, size, module = entry
    payload = engine._parse_file_payload(
        path, app, kind, module, roots, app_paths=discovery.app_paths, py_version=discovery.python_version,
    )
    return path, app, kind, mtime_ns, size, payload

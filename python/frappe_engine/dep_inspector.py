"""Zero-execution Python dependency & symbol inspector via segment PathFinder + parso."""

from __future__ import annotations

import importlib.machinery
import os
import pathlib
from dataclasses import asdict
from typing import TYPE_CHECKING, Any

from .parso_analyzer import analyze_python
from .security import FileTooLargeError, SensitivePathError, safe_read_text

if TYPE_CHECKING:
    from .bench_graph import FrappeEngine

_BINARY_SUFFIXES = (".so", ".pyd", ".dll", ".dylib")


def _format_param(p: dict[str, Any]) -> str:
    prefix = "*" if p["kind"] == "vararg" else "**" if p["kind"] == "kwarg" else ""
    out = f"{prefix}{p['name']}"
    if p.get("annotation"):
        out += f": {p['annotation']}"
    if p.get("default"):
        out += f" = {p['default']}"
    return out


class DepInspector:
    """Resolve Frappe, ERPNext, custom app, and site-package symbols without importing them."""

    def __init__(self, engine: "FrappeEngine") -> None:
        self.engine = engine

    def _locate_top_package_dirs(self, top_pkg: str) -> tuple[list[str], str | None, bool]:
        """Locate top-level package search directories without executing __init__.py."""
        snap = self.engine.get_snapshot()
        if top_pkg in snap.discovery.app_paths:
            app_root = pathlib.Path(snap.discovery.app_paths[top_pkg])
            pkg_dir = app_root / top_pkg
            if pkg_dir.is_dir():
                return [os.fspath(pkg_dir)], None, False

        spec = importlib.machinery.PathFinder.find_spec(top_pkg)
        if spec is None:
            return [], None, False

        origin = spec.origin
        is_bin = bool(origin and origin.lower().endswith(_BINARY_SUFFIXES))
        if spec.submodule_search_locations:
            return [os.fspath(p) for p in spec.submodule_search_locations], origin, is_bin
        return [], origin, is_bin

    def _locate_module_file(self, dotted_module: str) -> tuple[str | None, bool]:
        """Walk dotted module segments on disk without ever importing parent packages."""
        parts = [p for p in dotted_module.split(".") if p]
        if not parts:
            return None, False

        search_dirs, origin, is_bin = self._locate_top_package_dirs(parts[0])
        if len(parts) == 1:
            if is_bin:
                return origin, True
            for sdir in search_dirs:
                init_py = os.path.join(sdir, "__init__.py")
                if os.path.isfile(init_py):
                    return init_py, False
            if origin and os.path.isfile(origin):
                return origin, False
            return None, False

        cur_dirs = search_dirs
        for idx, segment in enumerate(parts[1:], start=1):
            is_last = idx == len(parts) - 1
            if not cur_dirs:
                return None, False

            next_dirs: list[str] = []
            for base_dir in cur_dirs:
                pkg_candidate = os.path.join(base_dir, segment)
                init_candidate = os.path.join(pkg_candidate, "__init__.py")
                py_candidate = os.path.join(base_dir, f"{segment}.py")

                if is_last:
                    if os.path.isfile(py_candidate):
                        return py_candidate, False
                    if os.path.isfile(init_candidate):
                        return init_candidate, False
                    spec = importlib.machinery.PathFinder.find_spec(segment, path=[base_dir])
                    if spec is not None and spec.origin:
                        if spec.origin.lower().endswith(_BINARY_SUFFIXES):
                            return spec.origin, True
                        if os.path.isfile(spec.origin):
                            return spec.origin, False
                else:
                    if os.path.isdir(pkg_candidate):
                        next_dirs.append(pkg_candidate)
            cur_dirs = next_dirs

        return None, False

    def _read_module_text(self, file_path: str) -> str | None:
        # Prefer live editor overlay if inside workspace/bench; otherwise safe-read installed lib
        try:
            text, _ = self.engine.get_text(file_path)
            return text
        except SensitivePathError:
            # Installed site-packages / stdlib outside bench root are still allowed if not sensitive
            try:
                return safe_read_text(file_path, allowed_roots=())
            except (OSError, SensitivePathError, FileTooLargeError):
                return None
        except (OSError, FileTooLargeError):
            return None

    def _analyze_module(self, mod_name: str, file_path: str):
        py_ver = self.engine.get_snapshot().discovery.python_version
        live_text = self.engine.get_buffer_text(file_path)
        if live_text is not None:
            return analyze_python(live_text, file_path=file_path, py_version=py_ver, registry=self.engine.get_registry())

        st: os.stat_result | None = None
        try:
            st = os.stat(file_path)
        except OSError:
            st = None

        cache = getattr(self.engine, "_cache", None)
        if cache is not None and st is not None:
            cached_json = cache.get_dep_module(mod_name, file_path, st.st_mtime_ns, st.st_size)
            if cached_json is not None:
                try:
                    return self._deserialize_analysis(file_path, cached_json)
                except ValueError:
                    pass

        text = self._read_module_text(file_path)
        if text is None:
            return None
        analysis = analyze_python(text, file_path=file_path, py_version=py_ver, registry=self.engine.get_registry())
        if cache is not None and st is not None:
            cache.put_dep_module(
                mod_name, file_path, st.st_mtime_ns, st.st_size, self._serialize_analysis(analysis)
            )
        return analysis

    @staticmethod
    def _serialize_analysis(analysis) -> str:
        import json

        return json.dumps(
            {
                "imports": analysis.imports,
                "module_vars": {k: list(v) for k, v in analysis.module_vars.items()},
                "functions": [asdict(f) for f in analysis.functions],
                "classes": [asdict(c) for c in analysis.classes],
            },
            separators=(",", ":"),
        )

    @staticmethod
    def _deserialize_analysis(file_path: str, payload_json: str):
        import json
        from .models import ClassSymbol, FunctionSymbol, ParamInfo, PythonFileAnalysis

        raw = json.loads(payload_json)
        out = PythonFileAnalysis(file_path=file_path, imports=raw.get("imports") or {})
        for k, v in (raw.get("module_vars") or {}).items():
            out.module_vars[k] = tuple(v)  # type: ignore[assignment]
        for fd in raw.get("functions") or []:
            fd["params"] = [ParamInfo(**p) for p in (fd.get("params") or [])]
            out.functions.append(FunctionSymbol(**fd))
        for cd in raw.get("classes") or []:
            methods = []
            for md in cd.get("methods") or []:
                md["params"] = [ParamInfo(**p) for p in (md.get("params") or [])]
                methods.append(FunctionSymbol(**md))
            cd["methods"] = methods
            out.classes.append(ClassSymbol(**cd))
        return out

    def _resolve_relative_import(
        self, current_module: str, current_file: str, import_target: str
    ) -> str:
        """Normalize leading relative import dots if present in parso imports."""
        if not import_target.startswith("."):
            return import_target
        dots = len(import_target) - len(import_target.lstrip("."))
        remainder = import_target[dots:]
        pkg_parts = current_module.split(".")
        if not current_file.endswith("__init__.py") and pkg_parts:
            pkg_parts = pkg_parts[:-1]
        up = max(0, dots - 1)
        base = pkg_parts[: len(pkg_parts) - up] if up <= len(pkg_parts) else []
        if remainder:
            base.append(remainder)
        return ".".join(base)

    def resolve_symbol(self, dotted_path: str, _depth: int = 0) -> dict[str, Any]:
        """Resolve *dotted_path* to defining file, line, signature, docstring, and version."""
        clean = dotted_path.strip()
        if not clean or _depth > 5:
            return {"found": False, "dotted_path": dotted_path, "reason": "Empty or max re-export depth"}

        parts = clean.split(".")
        snap = self.engine.get_snapshot()
        top_app = parts[0]
        app_version = snap.discovery.app_versions.get(top_app)

        # Case 1: whole dotted_path is a module itself
        mod_file, is_bin = self._locate_module_file(clean)
        if mod_file is not None:
            if is_bin:
                return {
                    "found": True,
                    "dotted_path": clean,
                    "kind": "binary_module",
                    "file_path": mod_file,
                    "line": 1,
                    "is_binary": True,
                    "app_name": top_app if top_app in snap.apps else None,
                    "app_version": app_version,
                }
            analysis = self._analyze_module(clean, mod_file)
            return {
                "found": True,
                "dotted_path": clean,
                "kind": "module",
                "file_path": mod_file,
                "line": 1,
                "is_binary": False,
                "exports": [f.name for f in analysis.functions] + [c.name for c in analysis.classes]
                if analysis
                else [],
                "app_name": top_app if top_app in snap.apps else None,
                "app_version": app_version,
            }

        # Case 2: module_prefix.symbol_name (or module_prefix.Class.method)
        for split_idx in range(len(parts) - 1, 0, -1):
            mod_name = ".".join(parts[:split_idx])
            sym_parts = parts[split_idx:]
            mod_file, is_bin = self._locate_module_file(mod_name)
            if mod_file is None:
                continue
            if is_bin:
                return {
                    "found": True,
                    "dotted_path": clean,
                    "kind": "binary_extension_symbol",
                    "file_path": mod_file,
                    "line": 1,
                    "is_binary": True,
                    "app_name": top_app if top_app in snap.apps else None,
                    "app_version": app_version,
                }

            analysis = self._analyze_module(mod_name, mod_file)
            if analysis is None:
                continue

            if len(sym_parts) == 1:
                sym_name = sym_parts[0]
                for fn in analysis.functions:
                    if fn.name == sym_name:
                        sig = f"def {fn.name}({', '.join(_format_param(asdict(p)) for p in fn.params)})"
                        if fn.return_annotation:
                            sig += f" -> {fn.return_annotation}"
                        return {
                            "found": True,
                            "dotted_path": clean,
                            "kind": "function",
                            "file_path": mod_file,
                            "line": fn.line,
                            "signature": sig,
                            "params": [asdict(p) for p in fn.params],
                            "decorators": fn.decorators,
                            "is_whitelisted": fn.is_whitelisted,
                            "allow_guest": fn.allow_guest,
                            "docstring": fn.docstring,
                            "is_binary": False,
                            "app_name": top_app if top_app in snap.apps else None,
                            "app_version": app_version,
                        }
                for cls in analysis.classes:
                    if cls.name == sym_name:
                        return {
                            "found": True,
                            "dotted_path": clean,
                            "kind": "class",
                            "file_path": mod_file,
                            "line": cls.line,
                            "bases": cls.bases,
                            "decorators": cls.decorators,
                            "methods": [m.name for m in cls.methods],
                            "is_binary": False,
                            "app_name": top_app if top_app in snap.apps else None,
                            "app_version": app_version,
                        }
                if sym_name in analysis.module_vars:
                    vline, vraw, vlit = analysis.module_vars[sym_name]
                    return {
                        "found": True,
                        "dotted_path": clean,
                        "kind": "variable",
                        "file_path": mod_file,
                        "line": vline,
                        "raw": vraw,
                        "value": vlit,
                        "is_binary": False,
                        "app_name": top_app if top_app in snap.apps else None,
                        "app_version": app_version,
                    }
                if sym_name in analysis.imports:
                    reexport = self._resolve_relative_import(
                        mod_name, mod_file, analysis.imports[sym_name]
                    )
                    if reexport and reexport != clean:
                        resolved = self.resolve_symbol(reexport, _depth=_depth + 1)
                        if resolved.get("found"):
                            resolved["reexported_as"] = clean
                        return resolved

            if len(sym_parts) == 2:
                cls_name, method_name = sym_parts
                for cls in analysis.classes:
                    if cls.name == cls_name:
                        for fn in cls.methods:
                            if fn.name == method_name:
                                sig = f"def {fn.name}({', '.join(_format_param(asdict(p)) for p in fn.params)})"
                                if fn.return_annotation:
                                    sig += f" -> {fn.return_annotation}"
                                return {
                                    "found": True,
                                    "dotted_path": clean,
                                    "kind": "method",
                                    "file_path": mod_file,
                                    "line": fn.line,
                                    "signature": sig,
                                    "params": [asdict(p) for p in fn.params],
                                    "decorators": fn.decorators,
                                    "is_whitelisted": fn.is_whitelisted,
                                    "allow_guest": fn.allow_guest,
                                    "docstring": fn.docstring,
                                    "is_binary": False,
                                    "app_name": top_app if top_app in snap.apps else None,
                                    "app_version": app_version,
                                }

        return {
            "found": False,
            "dotted_path": clean,
            "reason": f"Symbol '{clean}' not found in bench apps or installed packages.",
        }

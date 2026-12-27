"""Zero-execution Python dependency & symbol inspector via segment PathFinder + parso."""

from __future__ import annotations

import importlib.machinery
import os
import pathlib
from dataclasses import asdict
from typing import TYPE_CHECKING, Any

from .dependency_tracking import depend_on
from .parso_analyzer import analyze_python
from .security import FileTooLargeError, SensitivePathError, normalize_path, safe_read_text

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

        snap = self.engine.get_snapshot()
        if self.engine.is_bench_app(parts[0]):
            module = snap.get_python_module(dotted_module)
            if module is not None and module.file_path:
                return module.file_path, False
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
        snap = self.engine.get_snapshot()
        path = normalize_path(file_path)
        payload = snap.file_payloads.get(path, {})
        if "symbol_functions" in payload or "fns" in payload:
            return self._deserialize_analysis(path, payload)
        text = self._read_module_text(path)
        if text is None:
            return None
        return analyze_python(text, file_path=path, py_version=snap.discovery.python_version,
                              registry=self.engine.get_registry())

    @staticmethod
    def _deserialize_analysis(file_path: str, raw: dict[str, Any]):
        from copy import deepcopy
        from .models import ClassSymbol, FunctionSymbol, ParamInfo, PythonFileAnalysis

        out = PythonFileAnalysis(file_path=file_path, imports=raw.get("imports") or {})
        for k, v in (raw.get("module_vars") or {}).items():
            out.module_vars[k] = tuple(v)  # type: ignore[assignment]
        if "symbol_functions" in raw:
            for fd in deepcopy(raw.get("symbol_functions")) or []:
                fd["params"] = [ParamInfo(**p) for p in (fd.get("params") or [])]
                out.functions.append(FunctionSymbol(**fd))
            for cd in deepcopy(raw.get("symbol_classes")) or []:
                methods = []
                for md in cd.get("methods") or []:
                    md["params"] = [ParamInfo(**p) for p in (md.get("params") or [])]
                    methods.append(FunctionSymbol(**md))
                cd["methods"] = methods
                out.classes.append(ClassSymbol(**cd))
            return out

        def _unpack_fn(item: dict[str, Any]) -> FunctionSymbol:
            line = int(item.get("l") or 1)
            return FunctionSymbol(
                name=str(item.get("n") or ""),
                qualname=str(item.get("q") or item.get("n") or ""),
                file_path=file_path,
                line=line,
                col=0,
                end_line=int(item.get("el") or line),
                end_col=0,
                params=[
                    ParamInfo(
                        name=str(p.get("n") or ""),
                        annotation=p.get("a"),
                        default=p.get("df"),
                        kind=p.get("k") or "positional",
                    )
                    for p in (item.get("p") or ())
                ],
                docstring=item.get("doc"),
                is_whitelisted=bool(item.get("wl")),
                allow_guest=bool(item.get("g")),
            )

        for fd in raw.get("fns") or ():
            out.functions.append(_unpack_fn(fd))
        for cd in raw.get("cls") or ():
            line = int(cd.get("l") or 1)
            out.classes.append(
                ClassSymbol(
                    name=str(cd.get("n") or ""),
                    file_path=file_path,
                    line=line,
                    col=0,
                    end_line=int(cd.get("el") or line),
                    end_col=0,
                    bases=list(cd.get("b") or ()),
                    methods=[_unpack_fn(md) for md in (cd.get("m") or ())],
                )
            )
        return out

    @staticmethod
    def _resolve_relative_import(
        current_module: str, current_file: str, import_target: str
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

    def resolve_indexed(self, dotted_path: str, _depth: int = 0) -> dict[str, Any]:
        """Resolve a bench module, symbol, or re-export from the current snapshot."""
        snap = self.engine.get_snapshot()
        clean = dotted_path.strip()
        module = snap.get_python_module(clean)
        if module and module.file_path:
            return {"found": True, "kind": "module", "dotted_path": clean,
                    "file_path": module.file_path, "line": 1}
        symbol = snap.get_symbol(clean)
        if symbol:
            params = [{"name": param["n"], "annotation": param.get("a"),
                       "default": param.get("df"), "kind": param.get("k")} for param in symbol.params]
            signature = f"def {symbol.name}({', '.join(_format_param(param) for param in params)})"
            return {"found": True, "kind": symbol.kind, "dotted_path": clean, "file_path": symbol.file_path,
                    "line": symbol.line, "signature": signature if symbol.kind != "class" else None,
                    "is_whitelisted": symbol.is_whitelisted, "allow_guest": symbol.allow_guest,
                    "docstring": symbol.docstring}
        module_path, _, name = clean.rpartition(".")
        module = snap.get_python_module(module_path)
        if module and module.file_path and _depth < 5:
            payload = snap.file_payloads.get(module.file_path, {})
            variable = payload.get("module_vars", {}).get(name)
            if variable:
                return {"found": True, "kind": "variable", "dotted_path": clean,
                        "file_path": module.file_path, "line": variable[0]}
            imported = payload.get("imports", {}).get(name)
            if imported:
                target = self._resolve_relative_import(module_path, module.file_path, imported)
                if target and target != clean:
                    return self.resolve_indexed(target, _depth + 1)
        return {"found": False, "dotted_path": clean}

    def resolve_symbol(self, dotted_path: str, _depth: int = 0) -> dict[str, Any]:
        """Resolve *dotted_path* to defining file, line, signature, docstring, and version."""
        clean = dotted_path.strip()
        if not clean or _depth > 5:
            return {"found": False, "dotted_path": dotted_path, "reason": "Empty or max re-export depth"}

        parts = clean.split(".")
        if not self.engine.is_bench_app(parts[0]):
            depend_on("external", "")
        else:
            for end in range(1, len(parts) + 1):
                depend_on("symbols", ".".join(parts[:end]))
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

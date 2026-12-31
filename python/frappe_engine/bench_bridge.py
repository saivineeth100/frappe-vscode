"""Opt-in, strictly allowlisted local bench execution bridge (disabled by default)."""

from __future__ import annotations

import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .bench_graph import FrappeEngine

_SAFE_SITE_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}$")
_SAFE_APP_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]{0,63}$")
_SAFE_MODULE_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*(\.[a-zA-Z_][a-zA-Z0-9_]*)*$")
_SAFE_DOCTYPE_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9 _&/().+,:-]{0,139}$")

_MAX_OUTPUT_CHARS = 8192
_SUBPROCESS_TIMEOUT_S = 120
_JSON_SENTINEL = "__FRAPPE_JSON__:"

_HARDCODED_READONLY_CUSTOMIZATIONS_SCRIPT = f"""
import json, sys
site_name, doctype_name = sys.argv[1], sys.argv[2]
import frappe
frappe.init(site=site_name)
frappe.connect()
try:
    cfs = frappe.get_list(
        "Custom Field",
        filters={{"dt": doctype_name}},
        fields=["fieldname", "fieldtype", "label", "options", "reqd", "read_only", "hidden", "default", "fetch_from", "depends_on", "insert_after", "module"],
        order_by="idx asc",
        limit_page_length=500,
    )
    pss = frappe.get_list(
        "Property Setter",
        filters={{"doc_type": doctype_name}},
        fields=["doctype_or_field", "field_name", "property", "value", "property_type"],
        limit_page_length=500,
    )
    client_scripts = frappe.get_list(
        "Client Script",
        filters={{"dt": doctype_name, "enabled": 1}},
        fields=["name", "view", "module"],
        limit_page_length=200,
    )
    server_scripts = frappe.get_list(
        "Server Script",
        filters={{"reference_doctype": doctype_name, "disabled": 0}},
        fields=["name", "script_type", "doctype_event", "module"],
        limit_page_length=200,
    )
    reports = frappe.get_list(
        "Report",
        filters={{"ref_doctype": doctype_name}},
        fields=["name", "report_type", "module", "is_standard"],
        limit_page_length=200,
    )
    print({_JSON_SENTINEL!r} + json.dumps({{"custom_fields": cfs, "property_setters": pss, "client_scripts": client_scripts, "server_scripts": server_scripts, "reports": reports}}))
finally:
    frappe.destroy()
""".strip()

_HARDCODED_READONLY_PEEK_SCRIPT = f"""
import json, sys
site_name, doctype_name, fields_json, limit_str = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
start = max(0, int(sys.argv[5])) if len(sys.argv) > 5 else 0
fields = json.loads(fields_json)
limit = max(1, min(100, int(limit_str)))
import frappe
import frappe.client
frappe.init(site=site_name)
frappe.connect()
try:
    rows = frappe.client.get_list(doctype_name, fields=fields, limit_start=start, limit_page_length=limit)
    print({_JSON_SENTINEL!r} + json.dumps({{"rows": rows}}, default=str))
finally:
    frappe.destroy()
""".strip()



class BenchBridgeDisabledError(PermissionError):
    """Raised when bench execution tools are invoked while disabled."""


class BenchBridgeValidationError(ValueError):
    """Raised when bench bridge arguments fail strict allowlist checks."""


class BenchBridge:
    """Strictly allowlisted, non-destructive bench runner (disabled unless opted in)."""

    def __init__(
        self,
        engine: "FrappeEngine",
        *,
        allow_bench_execution: bool = False,
        runner: Any = None,
    ) -> None:
        self.engine = engine
        self.allow_bench_execution = allow_bench_execution
        self._runner = runner or subprocess.run

    def _require_enabled(self) -> None:
        if not self.allow_bench_execution:
            raise BenchBridgeDisabledError(
                "Bench execution is disabled. Enable setting 'frappe-vscode.mcp.allowBenchExecution' to use this tool."
            )

    def _validate_site(self, site: str) -> tuple[str, str]:
        snap = self.engine.get_snapshot()
        bench_root = snap.discovery.bench_root
        sites_dir = snap.discovery.sites_dir
        if snap.discovery.mode != "bench" or not bench_root or not sites_dir:
            raise BenchBridgeValidationError("Bench root with sites/ directory is required.")
        if not _SAFE_SITE_RE.match(site) or ".." in site:
            raise BenchBridgeValidationError(f"Invalid site name: {site!r}")
        site_dir = pathlib.Path(sites_dir) / site
        if not site_dir.is_dir() or not (site_dir / "site_config.json").is_file():
            raise BenchBridgeValidationError(f"Site '{site}' does not exist under {sites_dir}.")
        return bench_root, sites_dir

    def _validate_app(self, app: str) -> None:
        if not _SAFE_APP_RE.match(app):
            raise BenchBridgeValidationError(f"Invalid app name: {app!r}")
        snap = self.engine.get_snapshot()
        if app not in snap.apps:
            raise BenchBridgeValidationError(f"App '{app}' is not installed in this bench.")

    def _validate_module(self, module: str) -> None:
        if not _SAFE_MODULE_RE.match(module) or ".." in module:
            raise BenchBridgeValidationError(f"Invalid module dotted path: {module!r}")

    def _validate_doctype(self, doctype: str) -> None:
        if not _SAFE_DOCTYPE_RE.match(doctype) or ".." in doctype:
            raise BenchBridgeValidationError(f"Invalid DocType name: {doctype!r}")

    def _resolve_bench_executable(self) -> str:
        interp_dir = pathlib.Path(sys.executable).resolve().parent
        for cand_name in ("bench", "bench.exe"):
            sibling = interp_dir / cand_name
            if sibling.is_file():
                return os.fspath(sibling)
        found = shutil.which("bench")
        if found:
            return found
        raise FileNotFoundError("Could not locate 'bench' executable on PATH or in bench env.")

    def run_frappe_tests(self, site: str, app: str, module: str) -> dict[str, Any]:
        """Run allowlisted targeted tests via `bench --site <site> run-tests --app <app> --module <module>`."""
        self._require_enabled()
        bench_root, _ = self._validate_site(site)
        self._validate_app(app)
        self._validate_module(module)

        bench_exe = self._resolve_bench_executable()
        cmd = [bench_exe, "--site", site, "run-tests", "--app", app, "--module", module]

        proc = self._runner(
            cmd,
            cwd=bench_root,
            shell=False,
            capture_output=True,
            text=True,
            timeout=_SUBPROCESS_TIMEOUT_S,
        )
        combined = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
        tail = combined[-_MAX_OUTPUT_CHARS:] if len(combined) > _MAX_OUTPUT_CHARS else combined

        ran_match = re.search(r"Ran (\d+) tests? in ([0-9.]+s)", combined)
        return {
            "passed": proc.returncode == 0,
            "returncode": proc.returncode,
            "site": site,
            "app": app,
            "module": module,
            "tests_ran": int(ran_match.group(1)) if ran_match else None,
            "duration": ran_match.group(2) if ran_match else None,
            "output_tail": tail,
            "truncated": len(combined) > _MAX_OUTPUT_CHARS,
        }

    def _resolve_bench_python(self, bench_root: str) -> str:
        bench_dir = pathlib.Path(bench_root)
        for cand in (
            bench_dir / "env" / "Scripts" / "python.exe",
            bench_dir / "env" / "bin" / "python",
        ):
            if cand.is_file():
                return os.fspath(cand)
        if self._runner is subprocess.run:
            raise FileNotFoundError(
                f"Bench virtual environment Python not found under '{bench_dir / 'env'}'. "
                "Refusing to fall back to ambient system python."
            )
        return sys.executable

    def inspect_live_customizations(self, site: str, doctype: str) -> dict[str, Any]:
        """Read-only permission-enforced query of Custom Fields, Property Setters, Scripts & Reports."""
        self._require_enabled()
        bench_root, sites_dir = self._validate_site(site)
        self._validate_doctype(doctype)

        py_exe = self._resolve_bench_python(bench_root)
        cmd = [
            py_exe,
            "-c",
            _HARDCODED_READONLY_CUSTOMIZATIONS_SCRIPT,
            site,
            doctype,
        ]
        proc = self._runner(
            cmd,
            cwd=sites_dir,
            shell=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
        if proc.returncode != 0:
            err_tail = (proc.stderr or proc.stdout or "").strip()[-2048:]
            raise RuntimeError(f"Live customization query failed (exit {proc.returncode}): {err_tail}")

        stdout_lines = [ln.strip() for ln in (proc.stdout or "").splitlines() if ln.strip()]
        if not stdout_lines:
            return {
                "doctype": doctype,
                "site": site,
                "custom_fields": [],
                "property_setters": [],
                "client_scripts": [],
                "server_scripts": [],
                "reports": [],
            }

        parsed: dict[str, Any] | None = None
        for ln in reversed(stdout_lines):
            if ln.startswith(_JSON_SENTINEL):
                cand = json.loads(ln[len(_JSON_SENTINEL) :])
                if not isinstance(cand, dict):
                    raise ValueError("Live customization query produced non-object JSON output.")
                parsed = cand
                break
        if parsed is None:
            raise ValueError("Live customization query produced no JSON output.")

        return {
            "doctype": doctype,
            "site": site,
            "schema_scope": "live_bench_enriched",
            "custom_fields": parsed.get("custom_fields") or [],
            "property_setters": parsed.get("property_setters") or [],
            "client_scripts": parsed.get("client_scripts") or [],
            "server_scripts": parsed.get("server_scripts") or [],
            "reports": parsed.get("reports") or [],
        }

    def peek_live_records(
        self,
        *,
        site: str,
        doctype: str,
        fields: list[str] | tuple[str, ...] = ("name", "modified"),
        limit: int = 20,
        start: int = 0,
    ) -> dict[str, Any]:
        """Read-only permission-enforced record peek via `frappe.client.get_list` (F067)."""
        self._require_enabled()
        bench_root, sites_dir = self._validate_site(site)
        self._validate_doctype(doctype)
        if limit < 1 or limit > 100:
            raise BenchBridgeValidationError("Record peek limit must be between 1 and 100.")
        safe_start = max(0, int(start))
        requested_fields = [f.strip() for f in fields if isinstance(f, str) and f.strip()]
        safe_fields = [f for f in requested_fields if re.match(r"^[a-zA-Z0-9_]+$", f)]
        if requested_fields and not safe_fields:
            raise BenchBridgeValidationError("All requested peek fields are invalid; expected alphanumeric/underscore fieldnames.")
        if not safe_fields:
            safe_fields = ["name", "modified"]

        py_exe = self._resolve_bench_python(bench_root)
        cmd = [
            py_exe,
            "-c",
            _HARDCODED_READONLY_PEEK_SCRIPT,
            site,
            doctype,
            json.dumps(safe_fields),
            str(limit),
            str(safe_start),
        ]
        proc = self._runner(
            cmd,
            cwd=sites_dir,
            shell=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
        if proc.returncode != 0:
            err_tail = (proc.stderr or proc.stdout or "").strip()[-2048:]
            raise RuntimeError(f"Live record peek failed (exit {proc.returncode}): {err_tail}")

        stdout_lines = [ln.strip() for ln in (proc.stdout or "").splitlines() if ln.strip()]
        for ln in reversed(stdout_lines):
            if ln.startswith(_JSON_SENTINEL):
                raw_json = ln[len(_JSON_SENTINEL) :]
                raw_bytes = raw_json.encode("utf-8", errors="replace")
                truncated = len(raw_bytes) > 1024 * 1024
                if truncated:
                    return {"rows": [], "truncated": True, "byte_length": len(raw_bytes), "start": safe_start}
                parsed = json.loads(raw_json)
                if not isinstance(parsed, dict):
                    raise ValueError("Live record peek produced non-object JSON output.")
                return {
                    "rows": list(parsed.get("rows") or [])[:100],
                    "truncated": False,
                    "byte_length": len(raw_bytes),
                    "start": safe_start,
                }
        raise ValueError("Live record peek produced no JSON output.")


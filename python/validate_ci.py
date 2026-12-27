"""Headless CI Validation CLI for Frappe VS Code (F078 / component C27).

Invocation:
    python validate_ci.py --workspace <path> --settings <config.json>

Streams UTF-8 NDJSON (schema version 1) to stdout and sanitized operational
messages to stderr. Strictly read-only: never executes workspace code, never
writes diagnostic cache slots, and never emits SARIF.

Exit codes:
    0   Complete scan, >= 1 eligible source, 0 surviving findings, 0 omitted records
    1   Complete scan, >= 1 eligible source, >= 1 surviving finding, 0 omitted records
    2   Invalid arguments/settings, incomplete/partial/failed/stale, empty scope, or omitted evidence
    130 Cooperative operator interrupt (SIGINT / CancellationToken)
"""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import signal
import sys
import tempfile
from typing import Any, TextIO


def _bootstrap_paths() -> None:
    py_dir = os.fspath(pathlib.Path(__file__).resolve().parent)
    libs_dir = os.fspath(pathlib.Path(__file__).resolve().parent.parent / "bundled" / "libs")
    if py_dir not in sys.path:
        sys.path.insert(0, py_dir)
    if os.path.isdir(libs_dir) and libs_dir not in sys.path:
        if os.getenv("LS_IMPORT_STRATEGY", "useBundled") == "useBundled":
            sys.path.insert(0, libs_dir)
        else:
            sys.path.append(libs_dir)


_bootstrap_paths()

from frappe_engine import FrappeEngine  # pylint: disable=wrong-import-position,import-error
from frappe_engine.diagnostics.context import (  # pylint: disable=wrong-import-position,import-error
    CancellationToken,
    ValidationRequest,
)
from frappe_engine.diagnostics.engine_lookup import EngineLookupAdapter  # pylint: disable=wrong-import-position,import-error
from frappe_engine.diagnostics.envelope import (  # pylint: disable=wrong-import-position,import-error
    MAX_VALIDATION_ENVELOPE_BYTES,
    serialize_validation_envelope,
)
from frappe_engine.diagnostics.models import ValidationStatus  # pylint: disable=wrong-import-position,import-error
from frappe_engine.diagnostics.policy import (  # pylint: disable=wrong-import-position,import-error
    HostDiagnosticConfig,
    PolicyStatus,
    parse_host_settings,
)
from frappe_engine.diagnostics.service import ValidationService  # pylint: disable=wrong-import-position,import-error
from frappe_engine.models import (  # pylint: disable=wrong-import-position,import-error
    AnalysisSource,
    DiskRevision,
    digest_source_text,
)
from frappe_engine.security import (  # pylint: disable=wrong-import-position,import-error
    FileTooLargeError,
    SensitivePathError,
    SourceDecodeError,
    SourceIdentityChangedError,
    decode_strict_utf8,
    is_sensitive_path,
    read_authorized_bytes,
    read_bounded_regular_bytes,
)
from frappe_lsp.diagnostic_mapping import (  # pylint: disable=wrong-import-position,import-error
    classify_language,
    classify_source_role,
)

MAX_SETTINGS_BYTES = 2 * 1024 * 1024
USAGE_TEXT = (
    "Usage: python validate_ci.py --workspace <path> --settings <config.json>\n"
    "\n"
    "Headless read-only Frappe diagnostic validator emitting UTF-8 NDJSON (schema version 1).\n"
    "Options:\n"
    "  --workspace <path>     Required path to the Frappe bench or app workspace root.\n"
    "  --settings <path>      Required path to strict UTF-8 JSON diagnostic settings file.\n"
    "  -h, --help             Show this help message and exit 0.\n"
)


def _parse_strict_argv(argv: list[str]) -> tuple[str | None, str | None, bool, str | None]:
    """Strictly parse CLI arguments, rejecting unknown or duplicate flags."""
    if argv in (["--help"], ["-h"]):
        return None, None, True, None

    workspace: str | None = None
    settings: str | None = None
    idx = 0
    n = len(argv)
    while idx < n:
        arg = argv[idx]
        if arg in ("-h", "--help"):
            return None, None, True, None
        if arg == "--workspace":
            if workspace is not None:
                return None, None, False, "Duplicate --workspace argument"
            if idx + 1 >= n or argv[idx + 1].startswith("-"):
                return None, None, False, "Missing value for --workspace"
            workspace = argv[idx + 1]
            idx += 2
        elif arg == "--settings":
            if settings is not None:
                return None, None, False, "Duplicate --settings argument"
            if idx + 1 >= n or argv[idx + 1].startswith("-"):
                return None, None, False, "Missing value for --settings"
            settings = argv[idx + 1]
            idx += 2
        else:
            return None, None, False, f"Unknown or unsupported argument: {arg}"

    if not workspace or not settings:
        return None, None, False, "Both --workspace and --settings are required"
    return workspace, settings, False, None


def _write_ndjson(stream: TextIO, record: dict[str, Any]) -> None:
    stream.write(json.dumps(record, separators=(",", ":"), ensure_ascii=False) + "\n")
    stream.flush()


def main(
    argv: list[str] | None = None,
    *,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
    cancellation: CancellationToken | None = None,
) -> int:
    """Execute headless CI validation and return deterministic exit code 0/1/2/130."""
    args_list = list(sys.argv[1:] if argv is None else argv)
    out = stdout if stdout is not None else sys.stdout
    err = stderr if stderr is not None else sys.stderr

    workspace_raw, settings_raw, show_help, parse_err = _parse_strict_argv(args_list)
    if show_help:
        out.write(USAGE_TEXT)
        out.flush()
        return 0
    if parse_err is not None or workspace_raw is None or settings_raw is None:
        err.write(f"Error: {parse_err or 'Invalid arguments'}\n")
        err.flush()
        return 2

    ws_path = pathlib.Path(workspace_raw)
    settings_path = pathlib.Path(settings_raw)
    if not ws_path.is_dir():
        err.write("Error: --workspace must be an existing directory\n")
        err.flush()
        return 2
    if not settings_path.is_file():
        err.write("Error: --settings must be an existing file\n")
        err.flush()
        return 2

    try:
        settings_bytes = read_bounded_regular_bytes(settings_path, max_bytes=MAX_SETTINGS_BYTES)
    except FileTooLargeError:
        err.write("Error: --settings file exceeds 2 MiB limit\n")
        err.flush()
        return 2
    except OSError:
        err.write("Error: unable to read --settings file\n")
        err.flush()
        return 2

    parsed_settings = parse_host_settings(settings_bytes)
    if parsed_settings.status is not PolicyStatus.VALID or parsed_settings.policy is None:
        err.write("Error: invalid diagnostic settings JSON\n")
        err.flush()
        return 2
    host_cfg: HostDiagnosticConfig = parsed_settings.policy
    policy_digest = hashlib.sha256(settings_bytes).hexdigest()

    token = cancellation if cancellation is not None else CancellationToken()
    prev_sigint = None
    installed_sigint = False
    try:
        if cancellation is None:
            def _on_sigint(_signum: int, _frame: Any) -> None:
                token.cancel()
            prev_sigint = signal.signal(signal.SIGINT, _on_sigint)
            installed_sigint = True
    except (ValueError, OSError):
        installed_sigint = False

    ws_canonical = os.path.realpath(str(ws_path))
    service = ValidationService()

    # Use an isolated temporary storage dir so CI never touches or pollutes user cache.
    with tempfile.TemporaryDirectory(prefix="frappe-ci-") as tmp_storage:
        engine = FrappeEngine(storage_dir=tmp_storage)
        try:
            engine.initialize([ws_canonical])
            snap = engine.get_snapshot()
            registry = engine.get_registry()
            from frappe_engine.dep_inspector import DepInspector

            lookup = EngineLookupAdapter(engine, dep_inspector=DepInspector(engine))
            allowed_roots = engine.allowed_roots()
            all_bench_apps = tuple(snap.discovery.app_order or ())

            scope_digest = hashlib.sha256(
                f"{ws_canonical}:{','.join(all_bench_apps)}".encode("utf-8")
            ).hexdigest()
            registry_digest = f"frappe-v{registry.resolved_major}"

            _write_ndjson(
                out,
                {
                    "type": "start",
                    "schema_version": 1,
                    "scope_digest": scope_digest,
                    "registry_digest": registry_digest,
                    "policy_digest": policy_digest,
                },
            )

            # Collect eligible indexed files in deterministic sorted relative-path order.
            eligible_items: list[tuple[str, str]] = []
            for fpath in sorted(snap.file_index.keys()):
                real_p = os.path.realpath(fpath)
                if not (real_p == ws_canonical or real_p.startswith(ws_canonical + os.sep)):
                    continue
                if is_sensitive_path(real_p, allowed_roots):
                    continue
                if classify_language(real_p) is None:
                    continue
                rel = os.path.relpath(real_p, ws_canonical).replace(os.sep, "/")
                eligible_items.append((rel, real_p))
            eligible_items.sort(key=lambda item: item[0])

            eligible_count = len(eligible_items)
            completed_count = 0
            partial_count = 0
            failed_count = 0
            not_applicable_count = 0
            cancelled_count = 0
            stale_count = 0
            surviving_findings = 0
            omitted_records = 0

            seq = 0
            for idx, (rel_from_ws, canonical_path) in enumerate(eligible_items):
                if token.is_cancelled:
                    cancelled_count += eligible_count - idx
                    break

                lang = classify_language(canonical_path)
                if lang is None:
                    not_applicable_count += 1
                    continue

                try:
                    auth = read_authorized_bytes(
                        canonical_path,
                        allowed_roots or (ws_canonical,),
                        max_bytes=2_000_000,
                    )
                    text = decode_strict_utf8(auth.raw_bytes)
                except (
                    OSError,
                    UnicodeDecodeError,
                    SourceDecodeError,
                    SourceIdentityChangedError,
                    FileTooLargeError,
                    SensitivePathError,
                ):
                    failed_count += 1
                    continue

                text_digest = digest_source_text(text)
                app_name = engine.get_app_for_path(auth.canonical_path)
                app_root = snap.discovery.app_paths.get(app_name) if app_name else None
                rel_in_app: str | None = None
                if app_root:
                    try:
                        rel_in_app = os.path.relpath(auth.canonical_path, app_root).replace(os.sep, "/")
                    except ValueError:
                        rel_in_app = None

                source = AnalysisSource(
                    canonical_path=auth.canonical_path,
                    origin="disk",
                    language=lang,
                    text=text,
                    revision=DiskRevision(
                        canonical_path=auth.canonical_path,
                        dev=auth.dev,
                        ino=auth.ino,
                        mtime_ns=auth.mtime_ns,
                        size_bytes=auth.size_bytes,
                        byte_digest=auth.byte_digest,
                        text_digest=text_digest,
                    ),
                    source_generation=0,
                )
                req = ValidationRequest(
                    source=source,
                    app_name=app_name,
                    app_root=app_root,
                    rel_path=rel_in_app or rel_from_ws,
                    site_name=None,
                    bench_identity=snap.discovery.bench_root or ws_canonical,
                    scope_kind="bench",
                    source_role=classify_source_role(rel_in_app or rel_from_ws, lang),
                    host_config=host_cfg,
                    policy_status=PolicyStatus.VALID,
                    installed_apps=all_bench_apps,
                    all_bench_apps=all_bench_apps,
                    registry=registry,
                    py_version=snap.discovery.python_version,
                    lookup=lookup,
                )
                res = service.validate(req, cancellation=token)
                env, _json_text, _is_err = serialize_validation_envelope(
                    res,
                    text,
                    policy_state=PolicyStatus.VALID,
                    expose_path=False,
                    max_bytes=MAX_VALIDATION_ENVELOPE_BYTES,
                )

                if res.status is ValidationStatus.COMPLETE:
                    completed_count += 1
                elif res.status is ValidationStatus.PARTIAL:
                    partial_count += 1
                elif res.status is ValidationStatus.NOT_APPLICABLE:
                    not_applicable_count += 1
                elif res.status is ValidationStatus.CANCELLED:
                    cancelled_count += 1
                elif res.status is ValidationStatus.STALE:
                    stale_count += 1
                else:
                    failed_count += 1

                surviving_findings += int(env["diagnostic_count"])
                tr = env["transport"]
                omitted_records += int(tr["omitted_diagnostics"]) + int(tr["omitted_issues"])

                seq += 1
                _write_ndjson(
                    out,
                    {
                        "type": "source",
                        "sequence": seq,
                        "relative_path": rel_from_ws,
                        "result": env,
                    },
                )
                if res.status is ValidationStatus.CANCELLED or token.is_cancelled:
                    remaining = eligible_count - (idx + 1)
                    if remaining > 0:
                        cancelled_count += remaining
                    break

            # Determine terminal status & exit code
            if token.is_cancelled or cancelled_count > 0:
                term_status = "cancelled"
                exit_code = 130
            elif eligible_count == 0 or not snap.source_index_ready or getattr(registry, "clamped", False):
                term_status = "failed"
                exit_code = 2
            elif stale_count > 0:
                term_status = "stale"
                exit_code = 2
            elif failed_count > 0 or partial_count > 0 or omitted_records > 0:
                term_status = "partial" if (completed_count > 0 or partial_count > 0) else "failed"
                exit_code = 2
            elif completed_count == 0:
                term_status = "failed"
                exit_code = 2
            elif surviving_findings > 0:
                term_status = "complete"
                exit_code = 1
            else:
                term_status = "complete"
                exit_code = 0

            _write_ndjson(
                out,
                {
                    "type": "terminal",
                    "status": term_status,
                    "eligible": eligible_count,
                    "completed": completed_count,
                    "partial": partial_count,
                    "failed": failed_count,
                    "not_applicable": not_applicable_count,
                    "cancelled": cancelled_count,
                    "stale": stale_count,
                    "surviving_findings": surviving_findings,
                    "omitted_records": omitted_records,
                    "exit_code": exit_code,
                },
            )
            return exit_code
        except KeyboardInterrupt:
            return 130
        finally:
            engine.close()
            if installed_sigint and prev_sigint is not None:
                try:
                    signal.signal(signal.SIGINT, prev_sigint)
                except (ValueError, OSError):
                    pass


if __name__ == "__main__":
    raise SystemExit(main())

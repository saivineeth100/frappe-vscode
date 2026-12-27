"""Private request-local prospective overlay proof engine (Plan 05.1, WP-04-B, C08/C10).

Verifies candidate ``WorkspaceEdit`` plans in isolation before offering or
applying them:
- Builds a private request-local candidate overlay (never mutating SQLite or
  live editor buffers).
- Enforces hard bounds: <= 8 edited targets, <= 2 MiB per target, <= 256
  replacements, <= 64 closure files / <= 8 MiB closure, and a 3.0s cooperative
  timeout.
- Confirms the target finding is eliminated without introducing new syntax
  errors (``FR-SYS-001``) or unintended diagnostic regressions.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
import time
from typing import Any
import uuid

from ..dependency_tracking import DependencyKind, DependencyStore
from ..models import (
    AnalysisSource,
    BufferRevision,
    CandidateRevision,
    SourceLanguage,
    digest_source_text,
)
from .context import CancellationToken, ValidationRequest
from .models import DiagnosticFinding
from .policy import HostDiagnosticConfig
from .service import ValidationService
from ..spans import SourceSpan

MAX_EDIT_TARGETS = 8
MAX_TARGET_BYTES = 2_097_152  # 2 MiB
MAX_REPLACEMENTS = 256
MAX_CLOSURE_FILES = 64
MAX_CLOSURE_BYTES = 8_388_608  # 8 MiB
DEFAULT_PROSPECTIVE_TIMEOUT_S = 3.0


class ProspectiveStatus(StrEnum):
    """Outcome of prospective overlay validation for a candidate edit plan."""

    PROVEN = "proven"
    REGRESSION = "regression"
    TARGET_NOT_ELIMINATED = "target_not_eliminated"
    INCONCLUSIVE = "inconclusive"
    EXCEEDS_BOUNDS = "exceeds_bounds"
    TIMED_OUT = "timed_out"


@dataclass(frozen=True, slots=True)
class TextReplacement:
    """Single half-open Unicode code-point span replacement within one source."""

    span: SourceSpan
    new_text: str


@dataclass(frozen=True, slots=True)
class FileEdit:
    """Candidate edits against one authorized source file."""

    file_path: str
    language: SourceLanguage
    original_text: str
    replacements: tuple[TextReplacement, ...]
    app_name: str | None = None
    rel_path: str | None = None


@dataclass(frozen=True, slots=True)
class ProspectiveProofResult:
    """Immutable proof verdict returned by :class:`ProspectiveValidator`."""

    status: ProspectiveStatus
    target_eliminated: bool
    new_syntax_errors: tuple[DiagnosticFinding, ...] = ()
    regressions: tuple[DiagnosticFinding, ...] = ()
    checked_files: int = 0
    needs_confirmation: bool = False
    reason: str = ""


def apply_text_replacements(
    original_text: str, replacements: Sequence[TextReplacement]
) -> str:
    """Apply non-overlapping :class:`TextReplacement` entries deterministically.

    Raises :class:`ValueError` if any span is out of bounds or two replacements overlap.
    """
    n = len(original_text)
    ordered = sorted(replacements, key=lambda r: (r.span.start, r.span.end))
    prev_end = -1
    for rep in ordered:
        if rep.span.start < 0 or rep.span.end > n:
            raise ValueError(f"Replacement span {rep.span} out of bounds for length {n}")
        if rep.span.start < prev_end:
            raise ValueError(f"Overlapping replacement at {rep.span} (previous end={prev_end})")
        prev_end = rep.span.end

    out = original_text
    for rep in reversed(ordered):
        out = out[: rep.span.start] + rep.new_text + out[rep.span.end :]
    return out


def _finding_signature(finding: DiagnosticFinding) -> tuple[str, str]:
    """Stable rule + discriminator signature for regression comparison."""
    return (finding.rule_id, finding.message)


class _CandidateOverlayLookup:
    """Private request-local lookup wrapper shadowing candidate target files.

    Never writes to SQLite or mutates the live :class:`OverlayRegistry`.
    """

    def __init__(self, base_lookup: Any | None, candidate_texts: Mapping[str, str]) -> None:
        self._base = base_lookup
        self._candidate_texts = dict(candidate_texts)
        self._shadow_doctypes: dict[str, Any] = {}
        self._shadow_patches: dict[str, tuple[Any, ...]] = {}
        self._shadow_hooks: list[tuple[str, Any]] = []
        self._shadow_hook_files: set[str] = set()
        self._shadow_symbols: dict[str, Any] = {}
        self._shadow_py_modules: set[str] = set()
        self._parse_candidate_semantics()

    def _call_scoped(self, fn_name: str, arg: Any, app_scope: tuple[str, ...] | None, **extra: Any) -> Any:
        from ..queries import SemanticQueryService  # pylint: disable=import-outside-toplevel

        fn = getattr(self._base, fn_name)
        if isinstance(self._base, SemanticQueryService):
            return fn(arg, app_order=app_scope, **extra)
        if app_scope is not None:
            return fn(arg, app_scope=app_scope, **extra)
        return fn(arg, **extra)

    def _parse_candidate_semantics(self) -> None:
        import ast as _ast
        import json as _json
        import os as _os

        for path, text in self._candidate_texts.items():
            norm = path.replace("\\", "/")
            base_name = _os.path.basename(norm)
            if base_name == "patches.txt":
                parts = [p for p in norm.split("/") if p]
                app_name = parts[-2] if len(parts) >= 2 else ""
                from ..patches import parse_patches_document  # pylint: disable=import-outside-toplevel
                from ..storage.sqlite_store import PatchRow  # pylint: disable=import-outside-toplevel

                parsed = parse_patches_document(text)
                rows = tuple(
                    PatchRow(
                        file_path=path,
                        ordinal=idx,
                        app_id=app_name,
                        phase=entry.phase.value,
                        execution_key=entry.execution_key,
                        module_identity=entry.module_identity,
                        line=entry.line,
                        is_inline=entry.is_inline,
                    )
                    for idx, entry in enumerate(parsed.entries)
                )
                self._shadow_patches[app_name] = rows
            elif base_name == "hooks.py":
                parts = [p for p in norm.split("/") if p]
                app_name = parts[-2] if len(parts) >= 2 else ""
                from ..bench_graph import _extract_hook_rows  # pylint: disable=import-outside-toplevel
                from ..hooks_evaluator import evaluate_hooks_text  # pylint: disable=import-outside-toplevel

                values, opaque = evaluate_hooks_text(text, app_name, path, include_all=True)
                hook_rows = _extract_hook_rows(
                    path,
                    {
                        "hook_values": values,
                        "opaque_hooks": [{"hook_name": o.hook_name, "line": o.line} for o in opaque],
                        "text": text,
                    },
                )
                self._shadow_hook_files.add(_os.path.normcase(_os.path.realpath(path)))
                for row in hook_rows:
                    self._shadow_hooks.append((app_name, row))
            elif base_name.endswith(".py"):
                from ..storage.sqlite_store import SymbolRow  # pylint: disable=import-outside-toplevel

                parts = [p for p in norm.split("/") if p]
                mod_name = ""
                if "apps" in parts:
                    apps_idx = len(parts) - 1 - parts[::-1].index("apps")
                    if apps_idx + 2 < len(parts):
                        rel_parts = list(parts[apps_idx + 2 :])
                        if rel_parts[-1] == "__init__.py":
                            rel_parts = rel_parts[:-1]
                        else:
                            rel_parts[-1] = rel_parts[-1][:-3]
                        mod_name = ".".join(rel_parts)
                if not mod_name:
                    mod_name = base_name[:-3]
                self._shadow_py_modules.add(mod_name)
                try:
                    tree = _ast.parse(text)
                except SyntaxError:
                    continue
                ordinal = 0
                for node in tree.body:
                    if isinstance(node, (_ast.FunctionDef, _ast.AsyncFunctionDef)):
                        is_wl = False
                        allow_guest = False
                        for dec in node.decorator_list:
                            dec_src = _ast.unparse(dec) if hasattr(_ast, "unparse") else ""
                            if "whitelist" in dec_src:
                                is_wl = True
                                if "allow_guest=True" in dec_src.replace(" ", ""):
                                    allow_guest = True
                        dotted = f"{mod_name}.{node.name}" if mod_name else node.name
                        self._shadow_symbols[dotted] = SymbolRow(
                            file_path=path,
                            ordinal=ordinal,
                            module_name=mod_name,
                            dotted_path=dotted,
                            qualname=node.name,
                            owner_class=None,
                            kind="function",
                            line=int(node.lineno),
                            end_line=int(getattr(node, "end_lineno", node.lineno) or node.lineno),
                            signature=None,
                            is_whitelisted=is_wl,
                            allow_guest=allow_guest,
                        )
                        ordinal += 1
                    elif isinstance(node, _ast.ClassDef):
                        dotted = f"{mod_name}.{node.name}" if mod_name else node.name
                        self._shadow_symbols[dotted] = SymbolRow(
                            file_path=path,
                            ordinal=ordinal,
                            module_name=mod_name,
                            dotted_path=dotted,
                            qualname=node.name,
                            owner_class=None,
                            kind="class",
                            line=int(node.lineno),
                            end_line=int(getattr(node, "end_lineno", node.lineno) or node.lineno),
                            signature=None,
                            is_whitelisted=False,
                            allow_guest=False,
                        )
                        ordinal += 1
            elif base_name.endswith(".json"):
                try:
                    data = _json.loads(text)
                except ValueError:
                    continue
                if isinstance(data, dict) and isinstance(data.get("name"), str) and isinstance(data.get("fields"), list):
                    from ..queries import EffectiveSchemaRecord  # pylint: disable=import-outside-toplevel
                    from ..storage.sqlite_store import DocTypeRow, FieldRow  # pylint: disable=import-outside-toplevel

                    dt_name = data["name"]
                    app_id = ""
                    if self._base is not None and hasattr(self._base, "get_doctype"):
                        existing = self._base.get_doctype(dt_name)
                        if existing is not None and getattr(existing, "value", None) is not None:
                            app_id = str(getattr(existing.value, "app_id", "") or "")
                    dt_row = DocTypeRow(
                        file_path=path,
                        doctype_name=dt_name,
                        app_id=app_id,
                        module=str(data.get("module") or ""),
                        issingle=bool(data.get("issingle")),
                        istable=bool(data.get("istable")),
                        is_submittable=bool(data.get("is_submittable")),
                        is_virtual=bool(data.get("is_virtual")),
                        payload_json=text,
                    )
                    frows: list[FieldRow] = []
                    for idx, f in enumerate(data["fields"]):
                        if not isinstance(f, dict) or not f.get("fieldname"):
                            continue
                        frows.append(
                            FieldRow(
                                file_path=path,
                                doctype_name=dt_name,
                                field_ordinal=idx,
                                fieldname=str(f["fieldname"]),
                                fieldtype=str(f.get("fieldtype") or "Data"),
                                label=str(f.get("label") or ""),
                                options=str(f["options"]) if f.get("options") is not None else None,
                                reqd=bool(f.get("reqd")),
                                fetch_from=str(f["fetch_from"]) if f.get("fetch_from") is not None else None,
                            )
                        )
                    self._shadow_doctypes[dt_name] = (
                        dt_row,
                        EffectiveSchemaRecord(doctype=dt_row, fields=tuple(frows)),
                    )

    def get_file_text(self, file_path: str) -> str | None:
        if file_path in self._candidate_texts:
            return self._candidate_texts[file_path]
        if self._base is not None and hasattr(self._base, "get_file_text"):
            return self._base.get_file_text(file_path)
        return None

    def file_exists(self, file_path: str) -> bool:
        if file_path in self._candidate_texts:
            return True
        if self._base is not None and hasattr(self._base, "file_exists"):
            return bool(self._base.file_exists(file_path))
        return False

    def get_doctype(self, doctype: str, *, app_scope: tuple[str, ...] | None = None) -> Any:
        from ..queries import QueryCoverage, QueryResult  # pylint: disable=import-outside-toplevel

        if doctype in self._shadow_doctypes:
            dt_row, _ = self._shadow_doctypes[doctype]
            if app_scope is not None and dt_row.app_id and dt_row.app_id not in app_scope:
                return QueryResult(QueryCoverage.ABSENT, None)
            return QueryResult(QueryCoverage.PRESENT, dt_row)
        if self._base is not None and hasattr(self._base, "get_doctype"):
            return self._call_scoped("get_doctype", doctype, app_scope)
        return QueryResult(QueryCoverage.UNKNOWN, None)

    def get_effective_schema(self, doctype: str, *, app_scope: tuple[str, ...] | None = None) -> Any:
        from ..queries import QueryCoverage, QueryResult  # pylint: disable=import-outside-toplevel

        if doctype in self._shadow_doctypes:
            dt_row, eff = self._shadow_doctypes[doctype]
            if app_scope is not None and dt_row.app_id and dt_row.app_id not in app_scope:
                return QueryResult(QueryCoverage.ABSENT, None)
            return QueryResult(QueryCoverage.PRESENT, eff)
        if self._base is not None and hasattr(self._base, "get_effective_schema"):
            return self._call_scoped("get_effective_schema", doctype, app_scope)
        return QueryResult(QueryCoverage.UNKNOWN, None)

    def get_symbol(self, dotted_path: str) -> Any:
        from ..queries import QueryCoverage, QueryResult  # pylint: disable=import-outside-toplevel

        if dotted_path in self._shadow_symbols:
            return QueryResult(QueryCoverage.PRESENT, self._shadow_symbols[dotted_path])
        mod_path, _, _ = dotted_path.rpartition(".")
        if mod_path and mod_path in self._shadow_py_modules:
            return QueryResult(QueryCoverage.ABSENT, None)
        if self._base is not None and hasattr(self._base, "get_symbol"):
            return self._base.get_symbol(dotted_path)
        return QueryResult(QueryCoverage.UNKNOWN, None)

    def get_hooks(
        self,
        hook_name: str,
        *,
        doctype_key: str | None = None,
        app_scope: tuple[str, ...] | None = None,
    ) -> Any:
        import os as _os
        from ..queries import QueryCoverage, QueryResult  # pylint: disable=import-outside-toplevel

        rows: list[Any] = []
        if self._base is not None and hasattr(self._base, "get_hooks"):
            base_res = self._call_scoped("get_hooks", hook_name, app_scope, doctype_key=doctype_key)
            if getattr(base_res, "value", None):
                for r in base_res.value:
                    fp = _os.path.normcase(_os.path.realpath(getattr(r, "file_path", "") or ""))
                    if fp not in self._shadow_hook_files:
                        rows.append(r)
        for app_id, row in self._shadow_hooks:
            if row.hook_name != hook_name:
                continue
            if doctype_key is not None and row.doctype_key != doctype_key:
                continue
            if app_scope is not None and app_id and app_id not in app_scope:
                continue
            rows.append(row)
        if rows:
            return QueryResult(QueryCoverage.PRESENT, tuple(rows))
        if self._shadow_hook_files:
            return QueryResult(QueryCoverage.ABSENT, ())
        return QueryResult(QueryCoverage.UNKNOWN, ())

    def get_patches(self, app_name: str | None = None) -> Any:
        from ..queries import QueryCoverage, QueryResult  # pylint: disable=import-outside-toplevel

        if app_name is not None and app_name in self._shadow_patches:
            return QueryResult(QueryCoverage.PRESENT, self._shadow_patches[app_name])
        if self._base is not None and hasattr(self._base, "get_patches"):
            if app_name is not None:
                return self._base.get_patches(app_name)
        if app_name is None and self._shadow_patches:
            combined: list[Any] = []
            for rows in self._shadow_patches.values():
                combined.extend(rows)
            return QueryResult(QueryCoverage.PRESENT, tuple(combined))
        return QueryResult(QueryCoverage.UNKNOWN, ())

    def __getattr__(self, name: str) -> Any:
        if self._base is None:
            raise AttributeError(name)
        return getattr(self._base, name)


class ProspectiveValidator:
    """Runs isolated candidate validation using :class:`ValidationService`."""

    def __init__(
        self,
        validation_service: ValidationService,
        *,
        query_service: Any | None = None,
        dependency_store: DependencyStore | None = None,
    ) -> None:
        self._validation_service = validation_service
        self._query_service = query_service
        self._dependency_store = dependency_store

    def _build_candidate_overlay(
        self, candidate_texts: Mapping[str, str]
    ) -> _CandidateOverlayLookup | None:
        if self._query_service is None and not candidate_texts:
            return None
        return _CandidateOverlayLookup(self._query_service, candidate_texts)

    def verify_edit(
        self,
        target_finding_rule_id: str,
        edits: Sequence[FileEdit],
        *,
        host_config: HostDiagnosticConfig | None = None,
        all_bench_apps: tuple[str, ...] | None = None,
        dependent_sources: Mapping[str, tuple[str, SourceLanguage, str | None, str | None]] | None = None,
        timeout_s: float = DEFAULT_PROSPECTIVE_TIMEOUT_S,
        cancellation: CancellationToken | None = None,
    ) -> ProspectiveProofResult:
        """Verify *edits* against a private request-local candidate overlay."""
        if not edits:
            return ProspectiveProofResult(
                status=ProspectiveStatus.INCONCLUSIVE,
                target_eliminated=False,
                needs_confirmation=True,
                reason="No edits provided",
            )

        if len(edits) > MAX_EDIT_TARGETS:
            return ProspectiveProofResult(
                status=ProspectiveStatus.EXCEEDS_BOUNDS,
                target_eliminated=False,
                needs_confirmation=True,
                reason=f"Edit touches {len(edits)} files (max {MAX_EDIT_TARGETS})",
            )

        total_replacements = sum(len(e.replacements) for e in edits)
        if total_replacements > MAX_REPLACEMENTS:
            return ProspectiveProofResult(
                status=ProspectiveStatus.EXCEEDS_BOUNDS,
                target_eliminated=False,
                needs_confirmation=True,
                reason=f"Edit contains {total_replacements} replacements (max {MAX_REPLACEMENTS})",
            )

        candidate_texts: dict[str, str] = {}
        total_bytes = 0
        for edit in edits:
            orig_bytes = len(edit.original_text.encode("utf-8"))
            if orig_bytes > MAX_TARGET_BYTES:
                return ProspectiveProofResult(
                    status=ProspectiveStatus.EXCEEDS_BOUNDS,
                    target_eliminated=False,
                    needs_confirmation=True,
                    reason=f"Target file exceeds {MAX_TARGET_BYTES} byte limit",
                )
            try:
                cand_text = apply_text_replacements(edit.original_text, edit.replacements)
            except ValueError as exc:
                return ProspectiveProofResult(
                    status=ProspectiveStatus.INCONCLUSIVE,
                    target_eliminated=False,
                    needs_confirmation=True,
                    reason=str(exc),
                )
            cand_bytes = len(cand_text.encode("utf-8"))
            if cand_bytes > MAX_TARGET_BYTES:
                return ProspectiveProofResult(
                    status=ProspectiveStatus.EXCEEDS_BOUNDS,
                    target_eliminated=False,
                    needs_confirmation=True,
                    reason=f"Candidate text exceeds {MAX_TARGET_BYTES} byte limit",
                )
            total_bytes += cand_bytes
            candidate_texts[edit.file_path] = cand_text

        deadline = time.monotonic() + max(0.05, timeout_s)
        token = cancellation if cancellation is not None else CancellationToken()
        nonce = uuid.uuid4().hex
        checked_files = 0
        new_syntax: list[DiagnosticFinding] = []
        regressions: list[DiagnosticFinding] = []
        target_before_total = 0
        target_after_total = 0

        # Private request-local lookup wrapper: shadows modified candidate files
        # without mutating SQLite or the live OverlayRegistry.
        private_lookup = self._build_candidate_overlay(candidate_texts)

        try:
            for edit in edits:
                if time.monotonic() > deadline or token.is_cancelled:
                    return ProspectiveProofResult(
                        status=ProspectiveStatus.TIMED_OUT,
                        target_eliminated=False,
                        checked_files=checked_files,
                        needs_confirmation=True,
                        reason="Prospective validation timed out",
                    )

                orig_digest = digest_source_text(edit.original_text)
                orig_rev = BufferRevision(1, 1, 1, orig_digest)
                orig_src = AnalysisSource(
                    canonical_path=edit.file_path,
                    origin="live_editor",
                    language=edit.language,
                    text=edit.original_text,
                    revision=orig_rev,
                    source_generation=1,
                )
                before_res = self._validation_service.validate(
                    ValidationRequest(
                        source=orig_src,
                        app_name=edit.app_name,
                        rel_path=edit.rel_path,
                        host_config=host_config,
                        all_bench_apps=all_bench_apps,
                        lookup=self._query_service,
                    ),
                    cancellation=token,
                )

                cand_text = candidate_texts[edit.file_path]
                cand_rev = CandidateRevision(
                    overlay_nonce=nonce,
                    base_revision=orig_rev,
                    text_digest=digest_source_text(cand_text),
                )
                cand_src = AnalysisSource(
                    canonical_path=edit.file_path,
                    origin="candidate",
                    language=edit.language,
                    text=cand_text,
                    revision=cand_rev,
                    source_generation=2,
                )
                after_res = self._validation_service.validate(
                    ValidationRequest(
                        source=cand_src,
                        app_name=edit.app_name,
                        rel_path=edit.rel_path,
                        host_config=host_config,
                        all_bench_apps=all_bench_apps,
                        lookup=private_lookup,
                    ),
                    cancellation=token,
                )
                checked_files += 1

                before_target = [f for f in before_res.findings if f.rule_id == target_finding_rule_id]
                after_target = [f for f in after_res.findings if f.rule_id == target_finding_rule_id]
                target_before_total += len(before_target)
                target_after_total += len(after_target)

                before_sigs = {_finding_signature(f) for f in before_res.findings}
                for f in after_res.findings:
                    if f.rule_id == "FR-SYS-001" and _finding_signature(f) not in before_sigs:
                        new_syntax.append(f)
                    elif f.rule_id != target_finding_rule_id and _finding_signature(f) not in before_sigs:
                        regressions.append(f)

            # Check bounded dependent files if supplied or discovered via DependencyStore.
            dep_paths: set[str] = set()
            if self._dependency_store is not None:
                for edit in edits:
                    dep_paths.update(
                        self._dependency_store.get_observers(DependencyKind.FILE, edit.file_path)
                    )
            if dependent_sources:
                dep_paths.update(dependent_sources.keys())
            dep_paths.difference_update(candidate_texts.keys())

            if len(dep_paths) + len(edits) > MAX_CLOSURE_FILES:
                return ProspectiveProofResult(
                    status=ProspectiveStatus.EXCEEDS_BOUNDS,
                    target_eliminated=(target_after_total < target_before_total),
                    checked_files=checked_files,
                    needs_confirmation=True,
                    reason=f"Dependent closure exceeds {MAX_CLOSURE_FILES} files",
                )

            missing_dependents = [
                p for p in sorted(dep_paths) if not dependent_sources or p not in dependent_sources
            ]
            if missing_dependents:
                return ProspectiveProofResult(
                    status=ProspectiveStatus.INCONCLUSIVE,
                    target_eliminated=(target_after_total < target_before_total),
                    checked_files=checked_files,
                    needs_confirmation=True,
                    reason=f"Dependent closure has {len(missing_dependents)} unprovided observer source(s)",
                )

            if dependent_sources:
                for dep_path in sorted(dep_paths):
                    if dep_path not in dependent_sources:
                        continue
                    if time.monotonic() > deadline or token.is_cancelled:
                        return ProspectiveProofResult(
                            status=ProspectiveStatus.TIMED_OUT,
                            target_eliminated=(target_after_total < target_before_total),
                            checked_files=checked_files,
                            needs_confirmation=True,
                            reason="Prospective validation timed out during dependent closure",
                        )
                    dep_text, dep_lang, dep_app, dep_rel = dependent_sources[dep_path]
                    total_bytes += len(dep_text.encode("utf-8"))
                    if total_bytes > MAX_CLOSURE_BYTES:
                        return ProspectiveProofResult(
                            status=ProspectiveStatus.EXCEEDS_BOUNDS,
                            target_eliminated=(target_after_total < target_before_total),
                            checked_files=checked_files,
                            needs_confirmation=True,
                            reason=f"Closure exceeds {MAX_CLOSURE_BYTES} bytes",
                        )
                    dep_src = AnalysisSource(
                        canonical_path=dep_path,
                        origin="live_editor",
                        language=dep_lang,
                        text=dep_text,
                        revision=BufferRevision(1, 1, 1, digest_source_text(dep_text)),
                        source_generation=1,
                    )
                    dep_before = self._validation_service.validate(
                        ValidationRequest(
                            source=dep_src,
                            app_name=dep_app,
                            rel_path=dep_rel,
                            host_config=host_config,
                            all_bench_apps=all_bench_apps,
                            lookup=self._query_service,
                        ),
                        cancellation=token,
                    )
                    dep_before_sigs = {_finding_signature(f) for f in dep_before.findings}
                    dep_res = self._validation_service.validate(
                        ValidationRequest(
                            source=dep_src,
                            app_name=dep_app,
                            rel_path=dep_rel,
                            host_config=host_config,
                            all_bench_apps=all_bench_apps,
                            lookup=private_lookup,
                        ),
                        cancellation=token,
                    )
                    checked_files += 1
                    for f in dep_res.findings:
                        if _finding_signature(f) in dep_before_sigs:
                            continue
                        if f.rule_id == "FR-SYS-001":
                            new_syntax.append(f)
                        else:
                            regressions.append(f)
        finally:
            candidate_texts.clear()

        target_eliminated = target_before_total > 0 and target_after_total < target_before_total

        if new_syntax or regressions:
            return ProspectiveProofResult(
                status=ProspectiveStatus.REGRESSION,
                target_eliminated=target_eliminated,
                new_syntax_errors=tuple(new_syntax),
                regressions=tuple(regressions),
                checked_files=checked_files,
                needs_confirmation=True,
                reason="Candidate edit introduced new syntax errors or diagnostic regressions",
            )

        if not target_eliminated:
            return ProspectiveProofResult(
                status=ProspectiveStatus.TARGET_NOT_ELIMINATED,
                target_eliminated=False,
                checked_files=checked_files,
                needs_confirmation=True,
                reason=f"Candidate edit did not eliminate target finding {target_finding_rule_id}",
            )

        return ProspectiveProofResult(
            status=ProspectiveStatus.PROVEN,
            target_eliminated=True,
            checked_files=checked_files,
            needs_confirmation=len(edits) > 1,
            reason="Prospective validation succeeded with zero regressions",
        )

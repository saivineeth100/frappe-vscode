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
        self._parse_candidate_semantics()

    def _parse_candidate_semantics(self) -> None:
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
                        try:
                            existing = self._base.get_doctype(dt_name)
                            if existing is not None and getattr(existing, "value", None) is not None:
                                app_id = str(getattr(existing.value, "app_id", "") or "")
                        except Exception:  # pylint: disable=broad-except
                            app_id = ""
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
            try:
                return self._base.get_doctype(doctype, app_scope=app_scope)
            except TypeError:
                return self._base.get_doctype(doctype)
        return QueryResult(QueryCoverage.UNKNOWN, None)

    def get_effective_schema(self, doctype: str, *, app_scope: tuple[str, ...] | None = None) -> Any:
        from ..queries import QueryCoverage, QueryResult  # pylint: disable=import-outside-toplevel

        if doctype in self._shadow_doctypes:
            dt_row, eff = self._shadow_doctypes[doctype]
            if app_scope is not None and dt_row.app_id and dt_row.app_id not in app_scope:
                return QueryResult(QueryCoverage.ABSENT, None)
            return QueryResult(QueryCoverage.PRESENT, eff)
        if self._base is not None and hasattr(self._base, "get_effective_schema"):
            try:
                return self._base.get_effective_schema(doctype, app_scope=app_scope)
            except TypeError:
                return self._base.get_effective_schema(doctype)
        return QueryResult(QueryCoverage.UNKNOWN, None)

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

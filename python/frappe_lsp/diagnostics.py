"""LSP Diagnostics Controller: scheduling, currentness gate, and cache admission (C11).

Responsibilities:
- Debounced scheduling (150 ms default) coalesced by canonical path.
- Bounded 4-worker CPU pool (1 interactive worker reserved for open documents, SLA-3).
- Publication currentness gate (stale/cancelled results never overwrite newer publications).
- Sole durable admission gate for eligible complete stable-disk cache writes into C05.
- Tracks current published ``DiagnosticResult`` & ``AnalysisSource`` for native CodeActions.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import json
import os
import threading
import uuid
from typing import Any

import lsprotocol.types as lsp

from frappe_engine.diagnostics.context import CancellationToken, ValidationRequest
from frappe_engine.diagnostics.models import (
    DiagnosticFinding,
    DiagnosticResult,
    DiagnosticSeverity,
    SourceRole,
    ValidationStatus,
)
from frappe_engine.diagnostics.policy import (
    HostDiagnosticConfig,
    PolicyIssue,
    PolicyStatus,
    ScopePolicy,
    parse_host_settings,
)
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.spans import SourceMap, SourceMapError
from frappe_engine.models import (
    AnalysisSource,
    BufferRevision,
    DiskRevision,
    SourceLanguage,
    digest_source_text,
)
from frappe_engine.registry import DEFAULT_REGISTRY, VersionedRegistry
from frappe_engine.storage.cache_store import DiagnosticCacheStore
from frappe_engine.storage.sqlite_store import MetaKey, SqliteStore
from .diagnostic_mapping import (
    classify_language,
    classify_source_role,
    finding_to_lsp_diagnostic,
)

DEFAULT_DEBOUNCE_MS = 150
DEFAULT_INTERACTIVE_WORKERS = 1
DEFAULT_BACKGROUND_WORKERS = 3  # Total = 4 shared CPU workers (1 interactive reserve, SLA-3)


@dataclass(frozen=True, slots=True)
class PublishedDocumentState:
    """Latest accepted diagnostic publication state for one document URI."""

    uri: str
    fs_path: str
    source: AnalysisSource
    result: DiagnosticResult
    lsp_diagnostics: tuple[lsp.Diagnostic, ...]
    publication_id: str
    document_instance: int | None
    document_version: int | None
    app_name: str | None
    rel_path: str | None


class LspDiagnosticsController:
    """Owns LSP diagnostic scheduling, publication currentness, and C05 cache writes."""

    def __init__(
        self,
        *,
        validation_service: ValidationService | None = None,
        publish_fn: Callable[[str, int | None, list[lsp.Diagnostic]], None] | None = None,
        cache_store: DiagnosticCacheStore | None = None,
        sqlite_store: SqliteStore | None = None,
        dependency_store: Any | None = None,
        debounce_ms: int = DEFAULT_DEBOUNCE_MS,
        interactive_workers: int = DEFAULT_INTERACTIVE_WORKERS,
        background_workers: int = DEFAULT_BACKGROUND_WORKERS,
    ) -> None:
        self._service = validation_service or ValidationService()
        self._publish_fn = publish_fn
        self._cache_store = cache_store
        self._sqlite_store = sqlite_store
        self._dependency_store = dependency_store
        self._debounce_s = max(0.0, debounce_ms / 1000.0)

        self._session_id = uuid.uuid4().hex[:16]
        self._lock = threading.RLock()
        self._interactive_pool = ThreadPoolExecutor(
            max_workers=max(1, interactive_workers),
            thread_name_prefix="frappe-diag-interactive",
        )
        self._background_pool = ThreadPoolExecutor(
            max_workers=max(1, background_workers),
            thread_name_prefix="frappe-diag-bg",
        )

        # Policy & editor context state
        self._host_config: HostDiagnosticConfig = HostDiagnosticConfig()
        self._policy_status: PolicyStatus = PolicyStatus.VALID
        self._policy_issues: tuple[PolicyIssue, ...] = ()
        self._policy_generation: int = 0
        self._last_host_revision: int = -1
        self._site_name: str | None = None

        # Open document lifecycle & publication state
        self._open_docs: dict[str, tuple[int, int | None]] = {}  # uri -> (instance, max_version)
        self._next_doc_instance: int = 1
        self._publication_seq: int = 0
        self._generation: int = 0
        self._published: dict[str, PublishedDocumentState] = {}
        self._active_tokens: dict[str, CancellationToken] = {}
        self._timers: dict[str, asyncio.TimerHandle] = {}

        # Workspace validation cancellation state
        self._workspace_cancel: CancellationToken | None = None
        self._workspace_run_id: int = 0

    @property
    def session_id(self) -> str:
        return self._session_id

    @property
    def validation_service(self) -> ValidationService:
        return self._service

    @property
    def host_config(self) -> HostDiagnosticConfig:
        with self._lock:
            return self._host_config

    @property
    def policy_status(self) -> PolicyStatus:
        with self._lock:
            return self._policy_status

    @property
    def diagnostics_enabled(self) -> bool:
        with self._lock:
            return bool(self._host_config.enabled)

    def get_published_state(self, uri: str) -> PublishedDocumentState | None:
        """Return the latest accepted publication state for *uri*, if any."""
        with self._lock:
            return self._published.get(uri)

    def set_publish_fn(
        self, publish_fn: Callable[[str, int | None, list[lsp.Diagnostic]], None]
    ) -> None:
        with self._lock:
            self._publish_fn = publish_fn

    def set_stores(
        self,
        *,
        sqlite_store: SqliteStore | None,
        cache_store: DiagnosticCacheStore | None,
        dependency_store: Any | None = None,
    ) -> None:
        with self._lock:
            self._sqlite_store = sqlite_store
            self._cache_store = cache_store
            if dependency_store is not None or sqlite_store is None:
                self._dependency_store = dependency_store

    def _record_dependencies(self, fs_path: str, result: DiagnosticResult) -> None:
        dep_store = self._dependency_store
        if dep_store is None or not fs_path:
            return
        try:
            dep_store.replace_dependencies(fs_path, result.dependencies)
        except Exception:
            pass

    def update_host_config(
        self,
        raw_diagnostics_settings: dict[str, Any] | None,
        *,
        site_name: str | None = None,
        revision: int = 0,
        host_issues: list[Any] | None = None,
    ) -> dict[str, Any]:
        """Decode and apply the 5 diagnostic settings; clears problems if disabled."""
        with self._lock:
            if isinstance(revision, int) and not isinstance(revision, bool) and revision > 0:
                if revision < self._last_host_revision:
                    return {
                        "revision": revision,
                        "currentRevision": self._last_host_revision,
                        "policyGeneration": self._policy_generation,
                        "status": "stale",
                        "issues": [],
                    }
                self._last_host_revision = revision
            self._site_name = site_name
            self._policy_generation += 1
            self._generation += 1
            if raw_diagnostics_settings is None:
                self._host_config = HostDiagnosticConfig()
                self._policy_status = PolicyStatus.VALID
                self._policy_issues = ()
            else:
                decoded = parse_host_settings(raw_diagnostics_settings)
                self._host_config = (
                    decoded.policy
                    if decoded.policy is not None
                    else HostDiagnosticConfig()
                )
                self._policy_status = decoded.status
                self._policy_issues = decoded.issues

            if host_issues:
                self._policy_status = PolicyStatus.INVALID

            status_str = (
                "accepted"
                if self._policy_status is PolicyStatus.VALID
                else "invalid-policy"
            )
            issue_codes = [i.code for i in self._policy_issues]
            if host_issues:
                for hi in host_issues:
                    k = hi.get("key") if isinstance(hi, dict) else getattr(hi, "key", None)
                    if isinstance(k, str) and k:
                        issue_codes.append(f"invalid_host_setting:{k}")
            should_clear = not self._host_config.enabled
            uris_to_clear = list(self._published.keys()) if should_clear else []
            if should_clear:
                for u in uris_to_clear:
                    self._published.pop(u, None)

        if should_clear:
            for u in uris_to_clear:
                self._emit_publish(u, None, [])

        return {
            "session": self._session_id,
            "revision": revision,
            "status": status_str,
            "site": site_name,
            "scope": "site" if site_name else "bench",
            "policy_generation": self._policy_generation,
            "issue_codes": issue_codes,
        }

    def did_open(self, uri: str, version: int | None) -> int:
        """Register a newly opened document with a fresh instance ID (even at equal version)."""
        with self._lock:
            inst = self._next_doc_instance
            self._next_doc_instance += 1
            self._open_docs[uri] = (inst, version)
            return inst

    def did_close(self, uri: str) -> None:
        """Unregister an open document and cancel any in-flight validation for it."""
        with self._lock:
            self._open_docs.pop(uri, None)
            tok = self._active_tokens.pop(uri, None)
            if tok is not None:
                tok.cancel()
            timer = self._timers.pop(uri, None)
            if timer is not None:
                timer.cancel()

    def clear_uri(self, uri: str) -> None:
        """Clear published diagnostics for *uri*."""
        with self._lock:
            self._published.pop(uri, None)
            tok = self._active_tokens.pop(uri, None)
            if tok is not None:
                tok.cancel()
        self._emit_publish(uri, None, [])

    def clear_all(self) -> None:
        """Clear all published diagnostics across the workspace."""
        with self._lock:
            uris_to_clear = list(self._published.keys())
            self._published.clear()
            for tok in self._active_tokens.values():
                tok.cancel()
            self._active_tokens.clear()
        for u in uris_to_clear:
            self._emit_publish(u, None, [])

    def _emit_publish(
        self, uri: str, version: int | None, diagnostics: list[lsp.Diagnostic]
    ) -> None:
        fn = self._publish_fn
        if fn is not None:
            fn(uri, version, diagnostics)

    def _next_token_for(self, uri: str) -> CancellationToken:
        with self._lock:
            prev = self._active_tokens.get(uri)
            if prev is not None:
                prev.cancel()
            tok = CancellationToken()
            self._active_tokens[uri] = tok
            return tok

    def validate_open_document_sync(
        self,
        *,
        uri: str,
        fs_path: str,
        text: str,
        language_id: str = "",
        version: int | None = None,
        app_name: str | None = None,
        app_root: str | None = None,
        rel_path: str | None = None,
        app_repo_policy: ScopePolicy | None = None,
        installed_apps: tuple[str, ...] | None = None,
        all_bench_apps: tuple[str, ...] | None = None,
        registry: VersionedRegistry | None = None,
        py_version: tuple[int, int] = (3, 12),
        lookup: Any | None = None,
        bench_identity: str = "",
        engine_epoch: int = 0,
        capture_seq: int = 0,
    ) -> DiagnosticResult:
        """Synchronously validate an open editor document with currentness gating."""
        lang = classify_language(fs_path, language_id)
        if lang is None or not self.diagnostics_enabled:
            return self._not_applicable_result(
                fs_path, lang or SourceLanguage.PYTHON, "live_editor", text
            )

        with self._lock:
            existing = self._open_docs.get(uri)
            if existing is None:
                doc_inst = self._next_doc_instance
                self._next_doc_instance += 1
                self._open_docs[uri] = (doc_inst, version)
            else:
                doc_inst, prev_ver = existing
                # Reject stale older editor versions immediately before compute.
                if (
                    version is not None
                    and prev_ver is not None
                    and version < prev_ver
                ):
                    return self._stale_result(fs_path, lang, "live_editor", text)
                effective_ver = version if version is not None else prev_ver
                self._open_docs[uri] = (doc_inst, effective_ver)
            host_cfg = self._host_config
            pol_status = self._policy_status
            pol_issues = self._policy_issues
            site_name = self._site_name
            start_gen = self._generation

        token = self._next_token_for(uri)
        text_digest = digest_source_text(text)
        source = AnalysisSource(
            canonical_path=fs_path,
            origin="live_editor",
            language=lang,
            text=text,
            revision=BufferRevision(
                document_instance=doc_inst,
                editor_version=version,
                change_generation=start_gen,
                text_digest=text_digest,
            ),
            source_generation=start_gen,
        )
        req = ValidationRequest(
            source=source,
            app_name=app_name,
            app_root=app_root,
            rel_path=rel_path,
            site_name=site_name,
            bench_identity=bench_identity,
            scope_kind="site" if site_name else "bench",
            engine_epoch=engine_epoch,
            capture_seq=capture_seq,
            source_role=classify_source_role(rel_path, lang),
            host_config=host_cfg,
            app_repo_policy=app_repo_policy,
            policy_status=pol_status,
            policy_issues=pol_issues,
            installed_apps=installed_apps,
            all_bench_apps=all_bench_apps,
            registry=registry or DEFAULT_REGISTRY,
            py_version=py_version,
            lookup=lookup,
        )
        result = self._service.validate(req, cancellation=token)

        # Publication currentness gate
        with self._lock:
            cur_open = self._open_docs.get(uri)
            if (
                token.is_cancelled
                or result.status is ValidationStatus.CANCELLED
                or start_gen != self._generation
                or cur_open is None
                or cur_open[0] != doc_inst
                or (
                    version is not None
                    and cur_open[1] is not None
                    and version < cur_open[1]
                )
            ):
                return self._stale_result(fs_path, lang, "live_editor", text)

            self._publication_seq += 1
            pub_id = f"pub-{self._publication_seq}"

        if result.status in (ValidationStatus.COMPLETE, ValidationStatus.PARTIAL):
            lsp_diags = self._map_findings(
                result.findings,
                text,
                pub_id=pub_id,
                source_generation=start_gen,
                document_instance=doc_inst,
                document_version=version,
                text_digest=text_digest,
            )
            state = PublishedDocumentState(
                uri=uri,
                fs_path=fs_path,
                source=source,
                result=result,
                lsp_diagnostics=tuple(lsp_diags),
                publication_id=pub_id,
                document_instance=doc_inst,
                document_version=version,
                app_name=app_name,
                rel_path=rel_path,
            )
            with self._lock:
                self._published[uri] = state
            self._record_dependencies(fs_path, result)
            self._emit_publish(uri, version, lsp_diags)
        elif result.status in (
            ValidationStatus.NOT_APPLICABLE,
            ValidationStatus.FAILED,
            ValidationStatus.REJECTED,
        ):
            with self._lock:
                self._published.pop(uri, None)
            self._emit_publish(uri, version, [])

        # Open buffers are NEVER admitted to durable SQLite diagnostic cache slots.
        return result

    def validate_disk_file_sync(
        self,
        *,
        uri: str,
        fs_path: str,
        text: str,
        language_id: str = "",
        content_digest: str | None = None,
        app_name: str | None = None,
        app_root: str | None = None,
        rel_path: str | None = None,
        app_repo_policy: ScopePolicy | None = None,
        installed_apps: tuple[str, ...] | None = None,
        all_bench_apps: tuple[str, ...] | None = None,
        registry: VersionedRegistry | None = None,
        py_version: tuple[int, int] = (3, 12),
        lookup: Any | None = None,
        bench_identity: str = "",
        engine_epoch: int = 0,
        capture_seq: int = 0,
        cancellation: CancellationToken | None = None,
    ) -> DiagnosticResult:
        """Validate a closed disk file; sole admission gate for durable C05 cache writes."""
        lang = classify_language(fs_path, language_id)
        if lang is None or not self.diagnostics_enabled:
            return self._not_applicable_result(
                fs_path, lang or SourceLanguage.PYTHON, "disk", text
            )

        with self._lock:
            # Disk result must NEVER replace an open live buffer.
            if uri in self._open_docs:
                return self._stale_result(fs_path, lang, "disk", text)
            host_cfg = self._host_config
            pol_status = self._policy_status
            pol_issues = self._policy_issues
            site_name = self._site_name
            start_gen = self._generation

        token = cancellation or self._next_token_for(uri)
        text_digest = content_digest or digest_source_text(text)
        raw_bytes = text.encode("utf-8")
        try:
            st = os.stat(fs_path)
            st_dev, st_ino, st_mtime_ns = int(st.st_dev), int(st.st_ino), int(st.st_mtime_ns)
        except OSError:
            st_dev, st_ino, st_mtime_ns = 0, 0, 0
        source = AnalysisSource(
            canonical_path=fs_path,
            origin="disk",
            language=lang,
            text=text,
            revision=DiskRevision(
                canonical_path=fs_path,
                dev=st_dev,
                ino=st_ino,
                mtime_ns=st_mtime_ns,
                size_bytes=len(raw_bytes),
                byte_digest=text_digest,
                text_digest=text_digest,
            ),
            source_generation=start_gen,
        )
        req = ValidationRequest(
            source=source,
            app_name=app_name,
            app_root=app_root,
            rel_path=rel_path,
            site_name=site_name,
            bench_identity=bench_identity,
            scope_kind="site" if site_name else "bench",
            engine_epoch=engine_epoch,
            capture_seq=capture_seq,
            source_role=classify_source_role(rel_path, lang),
            host_config=host_cfg,
            app_repo_policy=app_repo_policy,
            policy_status=pol_status,
            policy_issues=pol_issues,
            installed_apps=installed_apps,
            all_bench_apps=all_bench_apps,
            registry=registry or DEFAULT_REGISTRY,
            py_version=py_version,
            lookup=lookup,
        )
        cached_result = self._try_read_disk_cache(fs_path, text_digest, req)
        cache_hit = cached_result is not None
        result = cached_result if cached_result is not None else self._service.validate(req, cancellation=token)

        with self._lock:
            if (
                token.is_cancelled
                or result.status is ValidationStatus.CANCELLED
                or start_gen != self._generation
                or uri in self._open_docs
            ):
                return self._stale_result(fs_path, lang, "disk", text)
            self._publication_seq += 1
            pub_id = f"pub-{self._publication_seq}"

        if result.status in (ValidationStatus.COMPLETE, ValidationStatus.PARTIAL):
            lsp_diags = self._map_findings(
                result.findings,
                text,
                pub_id=pub_id,
                source_generation=start_gen,
                document_instance=None,
                document_version=None,
                text_digest=text_digest,
            )
            state = PublishedDocumentState(
                uri=uri,
                fs_path=fs_path,
                source=source,
                result=result,
                lsp_diagnostics=tuple(lsp_diags),
                publication_id=pub_id,
                document_instance=None,
                document_version=None,
                app_name=app_name,
                rel_path=rel_path,
            )
            with self._lock:
                self._published[uri] = state
            self._emit_publish(uri, None, lsp_diags)

            # Sole admission gate: ONLY eligible complete stable-disk results write to C05.
            if not cache_hit:
                self._record_dependencies(fs_path, result)
            if result.status is ValidationStatus.COMPLETE and not cache_hit:
                self._admit_disk_cache_write(fs_path, text_digest, result)
        elif result.status in (
            ValidationStatus.NOT_APPLICABLE,
            ValidationStatus.FAILED,
            ValidationStatus.REJECTED,
        ):
            with self._lock:
                self._published.pop(uri, None)
            self._emit_publish(uri, None, [])

        return result

    def _try_read_disk_cache(
        self,
        canonical_path: str,
        content_digest: str,
        req: ValidationRequest,
    ) -> DiagnosticResult | None:
        """Return a verified cached DiagnosticResult from C05 on exact digest & policy match."""
        cache_store = self._cache_store
        if cache_store is None:
            return None
        raw = cache_store.read_slot(canonical_path, expected_content_digest=content_digest)
        if not raw:
            return None
        try:
            data = json.loads(raw)
        except ValueError:
            return None
        if not isinstance(data, dict) or data.get("format") != 1:
            return None
        if data.get("text_digest") != content_digest:
            return None

        # Verify policy and registry semantic digests match the current request.
        from frappe_engine.diagnostics.models import (  # pylint: disable=import-outside-toplevel
            BranchRef,
            CapturedContextIdentity,
            CapturedSourceIdentity,
            CoverageInfo,
            Evidence,
            EvidenceField,
            FindingKey,
            ProofOrigin,
            SubjectKind,
        )
        from frappe_engine.diagnostics.policy import resolve_source_policy  # pylint: disable=import-outside-toplevel
        from frappe_engine.diagnostics.service import compute_registry_digest  # pylint: disable=import-outside-toplevel
        from frappe_engine.spans import SourceSpan  # pylint: disable=import-outside-toplevel

        eff_pol = resolve_source_policy(
            self._service.rule_registry.default_policies(),
            req.host_config,
            app_name=req.app_name,
            app_repo_policy=req.app_repo_policy,
            site_name=req.site_name,
            rel_path=req.rel_path,
        )
        api_reg = req.registry or DEFAULT_REGISTRY
        reg_digest = compute_registry_digest(api_reg, self._service.rule_registry)
        if data.get("policy_digest") != eff_pol.policy_digest:
            return None
        if data.get("registry_digest") != reg_digest:
            return None

        src_identity = CapturedSourceIdentity(
            canonical_path=canonical_path,
            origin="disk",
            language=req.source.language,
            role=req.source_role,
            text_digest=req.source.revision.text_digest,
            revision=req.source.revision,
            engine_epoch=req.engine_epoch,
            source_generation=req.source.source_generation,
        )
        findings: list[DiagnosticFinding] = []
        for item in data.get("findings", ()):
            if not isinstance(item, dict):
                return None
            ss = item.get("subject_span")
            ps = item.get("primary_span")
            def _parse_span(raw_span: Any) -> SourceSpan | None:
                if not isinstance(raw_span, (list, tuple)) or len(raw_span) != 2:
                    return None
                s0, s1 = raw_span
                if (
                    isinstance(s0, bool)
                    or isinstance(s1, bool)
                    or not isinstance(s0, int)
                    or not isinstance(s1, int)
                ):
                    return None
                return SourceSpan(s0, s1)

            subj_span = _parse_span(ss)
            prim_span = _parse_span(ps)
            if subj_span is None or prim_span is None:
                return None
            sev_raw = str(item.get("severity") or "warning")
            try:
                sev = DiagnosticSeverity(sev_raw)
            except ValueError:
                sev = DiagnosticSeverity.WARNING
            rule_id = str(item.get("rule_id") or "")
            disc = str(item.get("discriminator") or "")

            ev_list: list[Evidence] = []
            raw_ev_items = item.get("evidence")
            if raw_ev_items is not None and not isinstance(raw_ev_items, list):
                return None
            for raw_ev in raw_ev_items or ():
                if not isinstance(raw_ev, dict):
                    return None
                ev_fields: list[EvidenceField] = []
                raw_fields = raw_ev.get("fields")
                if raw_fields is not None and not isinstance(raw_fields, list):
                    return None
                for rf in raw_fields or ():
                    if not isinstance(rf, dict) or not isinstance(rf.get("name"), str):
                        return None
                    val = rf.get("value")
                    if isinstance(val, dict) and val.get("__span__"):
                        vs = val.get("start")
                        ve = val.get("end")
                        if (
                            isinstance(vs, bool)
                            or isinstance(ve, bool)
                            or not isinstance(vs, int)
                            or not isinstance(ve, int)
                        ):
                            return None
                        val = SourceSpan(vs, ve)
                    elif isinstance(val, list):
                        val = tuple(str(x) for x in val)
                    ev_fields.append(EvidenceField(name=rf["name"], value=val))
                ev_fields.sort(key=lambda ef: ef.name)
                try:
                    ev_kind = SubjectKind(str(raw_ev.get("kind") or SubjectKind.SYNTAX_REGION.value))
                except ValueError:
                    ev_kind = SubjectKind.SYNTAX_REGION
                try:
                    ev_origin = ProofOrigin(str(raw_ev.get("proof_origin") or ProofOrigin.NATIVE.value))
                except ValueError:
                    ev_origin = ProofOrigin.NATIVE
                e_ss = _parse_span(raw_ev.get("subject_span") if "subject_span" in raw_ev else ss)
                e_ps = _parse_span(raw_ev.get("primary_span") if "primary_span" in raw_ev else ps)
                e_sup = _parse_span(raw_ev.get("suppression_span") if "suppression_span" in raw_ev else ps)
                if e_ss is None or e_ps is None or e_sup is None:
                    return None
                ev_list.append(
                    Evidence(
                        branch=BranchRef(rule_id=rule_id, branch=str(raw_ev.get("branch") or "cached")),
                        kind=ev_kind,
                        subject_span=e_ss,
                        primary_span=e_ps,
                        suppression_span=e_sup,
                        discriminator=str(raw_ev.get("discriminator") or disc),
                        proof_origin=ev_origin,
                        fields=tuple(ev_fields),
                    )
                )
            if not ev_list:
                ev_list.append(
                    Evidence(
                        branch=BranchRef(rule_id=rule_id, branch="cached"),
                        kind=SubjectKind.SYNTAX_REGION,
                        subject_span=subj_span,
                        primary_span=prim_span,
                        suppression_span=prim_span,
                        discriminator=disc,
                        proof_origin=ProofOrigin.NATIVE,
                        fields=(),
                    )
                )

            findings.append(
                DiagnosticFinding(
                    key=FindingKey(
                        rule_id=rule_id,
                        source=src_identity,
                        subject_span=subj_span,
                        discriminator=disc,
                    ),
                    primary_span=prim_span,
                    severity=sev,
                    message=str(item.get("message") or ""),
                    evidence=tuple(ev_list),
                    related=(),
                )
            )
        ctx_view = CapturedContextIdentity(
            engine_epoch=req.engine_epoch,
            capture_seq=req.capture_seq,
            bench_identity=req.bench_identity,
            scope_kind="site" if req.site_name else "bench",
            site_name=req.site_name,
            registry_digest=reg_digest,
            parser_digest=str(data.get("parser_digest") or ""),
            policy_digest=eff_pol.policy_digest,
            authorization_digest=req.authorization_digest,
        )
        return DiagnosticResult(
            status=ValidationStatus.COMPLETE,
            source=src_identity,
            context=ctx_view,
            findings=tuple(findings),
            coverage=CoverageInfo(),
            issues=(),
            dependencies=(),
        )

    def _admit_disk_cache_write(
        self,
        canonical_path: str,
        content_digest: str,
        result: DiagnosticResult,
    ) -> bool:
        """Persist an eligible complete disk result into C05 DiagnosticCacheStore."""
        cache_store = self._cache_store
        if cache_store is None:
            return False
        if result.status is not ValidationStatus.COMPLETE:
            return False
        if result.source.origin != "disk":
            return False
        # Never persist results that depended on volatile/overlay/unknown observations.
        if any(
            getattr(dep, "stability", "stable" if getattr(dep, "stable", True) else "volatile") != "stable"
            for dep in result.dependencies
        ):
            return False

        from frappe_engine.spans import SourceSpan  # pylint: disable=import-outside-toplevel

        def _serialize_field_val(val: Any) -> Any:
            if isinstance(val, SourceSpan):
                return {"__span__": True, "start": val.start, "end": val.end}
            if isinstance(val, tuple):
                return [str(x) for x in val if isinstance(x, (str, int, bool))]
            if isinstance(val, (str, int, bool)):
                return val
            return None

        serialized_findings: list[dict[str, Any]] = []
        for f in result.findings:
            ev_items: list[dict[str, Any]] = []
            for ev in f.evidence:
                ser_fields = []
                for ef in ev.fields:
                    sv = _serialize_field_val(ef.value)
                    if sv is not None:
                        ser_fields.append({"name": ef.name, "value": sv})
                ev_items.append(
                    {
                        "branch": ev.branch.branch,
                        "kind": ev.kind.value,
                        "subject_span": [ev.subject_span.start, ev.subject_span.end],
                        "primary_span": [ev.primary_span.start, ev.primary_span.end],
                        "suppression_span": [ev.suppression_span.start, ev.suppression_span.end],
                        "discriminator": ev.discriminator,
                        "proof_origin": ev.proof_origin.value,
                        "fields": ser_fields,
                    }
                )
            serialized_findings.append(
                {
                    "rule_id": f.rule_id,
                    "severity": f.severity.value,
                    "message": f.message,
                    "subject_span": [f.subject_span.start, f.subject_span.end],
                    "primary_span": [f.primary_span.start, f.primary_span.end],
                    "discriminator": f.key.discriminator,
                    "evidence": ev_items,
                }
            )

        payload = {
            "format": 1,
            "policy_digest": result.context.policy_digest,
            "registry_digest": result.context.registry_digest,
            "parser_digest": result.context.parser_digest,
            "text_digest": content_digest,
            "findings": serialized_findings,
        }
        payload_json = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
        expected_epoch: int | None = None
        expected_revision: int | None = None
        if self._sqlite_store is not None:
            with self._sqlite_store.read_transaction() as conn:
                rows = dict(
                    conn.execute(
                        "SELECT key, value FROM meta WHERE key IN (?, ?)",
                        (
                            MetaKey.DIAGNOSTICS_INDEX_EPOCH.value,
                            MetaKey.DIAGNOSTICS_INDEX_REVISION.value,
                        ),
                    ).fetchall()
                )
                if MetaKey.DIAGNOSTICS_INDEX_EPOCH.value in rows:
                    expected_epoch = int(rows[MetaKey.DIAGNOSTICS_INDEX_EPOCH.value])
                if MetaKey.DIAGNOSTICS_INDEX_REVISION.value in rows:
                    expected_revision = int(rows[MetaKey.DIAGNOSTICS_INDEX_REVISION.value])
        return cache_store.write_slot(
            canonical_path,
            payload_json,
            expected_content_digest=content_digest,
            expected_epoch=expected_epoch,
            expected_revision=expected_revision,
        )

    def schedule_open_document(
        self,
        loop: asyncio.AbstractEventLoop,
        *,
        uri: str,
        delay_ms: int | None = None,
        validate_coro_factory: Callable[[], Any],
    ) -> None:
        """Schedule debounced open-document validation coalesced by URI."""
        delay_s = self._debounce_s if delay_ms is None else max(0.0, delay_ms / 1000.0)
        with self._lock:
            prev_timer = self._timers.pop(uri, None)
            if prev_timer is not None:
                prev_timer.cancel()
            prev_tok = self._active_tokens.get(uri)
            if prev_tok is not None:
                prev_tok.cancel()

        def _fire() -> None:
            with self._lock:
                self._timers.pop(uri, None)
            loop.create_task(validate_coro_factory())

        if delay_s <= 0:
            loop.call_soon_threadsafe(_fire)
        else:
            def _arm() -> None:
                with self._lock:
                    self._timers[uri] = loop.call_later(delay_s, _fire)
            loop.call_soon_threadsafe(_arm)

    async def run_interactive(self, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        """Run an interactive open-document job on the reserved interactive worker."""
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(self._interactive_pool, lambda: fn(*args, **kwargs))

    async def run_background(self, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        """Run a background/workspace validation job on the shared background pool."""
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(self._background_pool, lambda: fn(*args, **kwargs))

    def start_workspace_validation(self) -> tuple[int, CancellationToken]:
        """Cancel any prior workspace scan and start a fresh cancellable run."""
        with self._lock:
            if self._workspace_cancel is not None:
                self._workspace_cancel.cancel()
            self._workspace_run_id += 1
            tok = CancellationToken()
            self._workspace_cancel = tok
            return self._workspace_run_id, tok

    def cancel_workspace_validation(self) -> bool:
        """Cooperatively cancel an active workspace validation run."""
        with self._lock:
            if self._workspace_cancel is not None and not self._workspace_cancel.is_cancelled:
                self._workspace_cancel.cancel()
                return True
            return False

    def _map_findings(
        self,
        findings: Iterable[DiagnosticFinding],
        text: str,
        *,
        pub_id: str,
        source_generation: int,
        document_instance: int | None,
        document_version: int | None,
        text_digest: str,
    ) -> list[lsp.Diagnostic]:
        smap = SourceMap(text)
        mapped: list[lsp.Diagnostic] = []
        for finding in findings:
            try:
                mapped.append(
                    finding_to_lsp_diagnostic(
                        finding,
                        smap,
                        session_id=self._session_id,
                        publication_id=pub_id,
                        source_generation=source_generation,
                        document_instance=document_instance,
                        document_version=document_version,
                        text_digest=text_digest,
                        include_data=True,
                    )
                )
            except SourceMapError:
                # Never fabricate or clamp an invalid span.
                continue
        return mapped

    def _empty_result(
        self,
        status: ValidationStatus,
        fs_path: str,
        language: SourceLanguage,
        origin: str,
        text: str,
    ) -> DiagnosticResult:
        from frappe_engine.diagnostics.models import (
            CapturedContextIdentity,
            CapturedSourceIdentity,
            CoverageInfo,
        )

        digest = digest_source_text(text)
        rev = BufferRevision(0, None, 0, digest)
        return DiagnosticResult(
            status=status,
            source=CapturedSourceIdentity(
                canonical_path=fs_path,
                origin=origin,  # type: ignore[arg-type]
                language=language,
                role=SourceRole.ANY,
                text_digest=digest,
                revision=rev,
                engine_epoch=0,
                source_generation=0,
            ),
            context=CapturedContextIdentity(
                engine_epoch=0,
                capture_seq=0,
                bench_identity="",
                scope_kind="site" if self._site_name else "bench",
                site_name=self._site_name,
                registry_digest="",
                parser_digest="",
                policy_digest="",
                authorization_digest="",
            ),
            findings=(),
            issues=(),
            dependencies=(),
            coverage=CoverageInfo(),
        )

    def _not_applicable_result(
        self,
        fs_path: str,
        language: SourceLanguage,
        origin: str,
        text: str,
    ) -> DiagnosticResult:
        return self._empty_result(
            ValidationStatus.NOT_APPLICABLE, fs_path, language, origin, text
        )

    def _stale_result(
        self,
        fs_path: str,
        language: SourceLanguage,
        origin: str,
        text: str,
    ) -> DiagnosticResult:
        return self._empty_result(
            ValidationStatus.STALE, fs_path, language, origin, text
        )

    def shutdown(self) -> None:
        """Cancel active jobs and join worker pools cleanly."""
        with self._lock:
            if self._workspace_cancel is not None:
                self._workspace_cancel.cancel()
            for tok in self._active_tokens.values():
                tok.cancel()
            self._active_tokens.clear()
            for timer in self._timers.values():
                timer.cancel()
            self._timers.clear()
        self._interactive_pool.shutdown(wait=True, cancel_futures=True)
        self._background_pool.shutdown(wait=True, cancel_futures=True)

"""Closed canonical ValidationEnvelope serializer shared by MCP (C14) and Headless CI (C27).

Enforces:
- Zero-based Unicode code-point ranges (never UTF-16, never 1-based).
- 64 KiB UTF-8 whole-record byte budget (never splits JSON or UTF-8).
- Explicit ``returned_*`` / ``omitted_*`` counts matching neutral totals.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from .models import (
    DiagnosticFinding,
    DiagnosticResult,
    Evidence,
    EvidenceField,
    LocatedSpan,
    ValidationIssue,
    ValidationStatus,
)
from .policy import PolicyStatus
from ..spans import SourceMap, SourceMapError, SourceSpan

MAX_VALIDATION_ENVELOPE_BYTES = 64 * 1024  # 65,536 bytes (SLA-6)


def _span_dict(span: SourceSpan) -> dict[str, int]:
    return {"start": span.start, "end": span.end}


def _range_codepoints(smap: SourceMap, span: SourceSpan) -> dict[str, dict[str, int]]:
    s_line, s_col = smap.to_position(span.start, "utf-32")
    e_line, e_col = smap.to_position(span.end, "utf-32")
    return {
        "start": {"line": s_line, "character": s_col},
        "end": {"line": e_line, "character": e_col},
    }


def _serialize_evidence_value(value: Any) -> Any:
    if isinstance(value, SourceSpan):
        return _span_dict(value)
    if isinstance(value, LocatedSpan):
        return {"path": value.canonical_path, "span": _span_dict(value.span)}
    if isinstance(value, tuple):
        return [_serialize_evidence_value(v) for v in value]
    return value


def _serialize_evidence(ev: Evidence) -> dict[str, Any]:
    return {
        "branch": {"rule_id": ev.branch.rule_id, "branch": ev.branch.branch},
        "kind": ev.kind,
        "subject_span": _span_dict(ev.subject_span),
        "primary_span": _span_dict(ev.primary_span),
        "suppression_span": _span_dict(ev.suppression_span),
        "discriminator": ev.discriminator,
        "proof_origin": ev.proof_origin.value,
        "fields": [
            {"name": f.name, "value": _serialize_evidence_value(f.value)}
            for f in ev.fields
        ],
        "related": [],
    }


def _serialize_finding(finding: DiagnosticFinding, smap: SourceMap) -> dict[str, Any]:
    return {
        "rule_id": finding.rule_id,
        "severity": finding.severity.value,
        "message": finding.message,
        "subject_span": _span_dict(finding.subject_span),
        "primary_span": _span_dict(finding.primary_span),
        "range": _range_codepoints(smap, finding.primary_span),
        "discriminator": finding.key.discriminator,
        "evidence": [_serialize_evidence(ev) for ev in finding.evidence],
        "related": [],
    }


def _serialize_issue(issue: ValidationIssue) -> dict[str, Any]:
    out: dict[str, Any] = {
        "reason": issue.reason.value,
        "message": issue.message,
    }
    if issue.branch is not None:
        out["branch"] = {"rule_id": issue.branch.rule_id, "branch": issue.branch.branch}
    if issue.capability is not None:
        out["capability"] = issue.capability
    if issue.span is not None:
        out["span"] = _span_dict(issue.span)
    if issue.detail_code is not None:
        out["detail_code"] = issue.detail_code
    return out


def make_terminal_envelope(
    status: str,
    *,
    reason: str,
    message: str,
    max_bytes: int = MAX_VALIDATION_ENVELOPE_BYTES,
) -> tuple[dict[str, Any], str, bool]:
    """Construct a bounded terminal (rejected/failed/cancelled/stale) ValidationEnvelope."""
    issue = {"reason": reason, "message": message}
    payload: dict[str, Any] = {
        "status": status,
        "position_encoding": "unicode-code-point",
        "source": None,
        "context": None,
        "diagnostic_count": 0,
        "diagnostics": [],
        "issues": [issue],
        "coverage": {"branches": []},
        "transport": {
            "truncated": False,
            "returned_diagnostics": 0,
            "omitted_diagnostics": 0,
            "returned_branches": 0,
            "omitted_branches": 0,
            "returned_issues": 1,
            "omitted_issues": 0,
        },
    }
    text = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    if len(text.encode("utf-8")) > max_bytes:
        payload["issues"] = [{"reason": "resource_limit", "message": "Envelope exceeded byte budget"}]
        text = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    return payload, text, True


def serialize_validation_envelope(
    result: DiagnosticResult,
    source_text: str,
    *,
    policy_state: PolicyStatus = PolicyStatus.VALID,
    expose_path: bool = True,
    max_bytes: int = MAX_VALIDATION_ENVELOPE_BYTES,
) -> tuple[dict[str, Any], str, bool]:
    """Serialize a :class:`DiagnosticResult` into the closed canonical ValidationEnvelope.

    Returns ``(payload_dict, compact_json_text, is_error)``.
    """
    is_error = result.status in (
        ValidationStatus.REJECTED,
        ValidationStatus.FAILED,
        ValidationStatus.CANCELLED,
        ValidationStatus.STALE,
    )

    try:
        smap = SourceMap(source_text)
    except SourceMapError:
        return make_terminal_envelope(
            "failed",
            reason="invalid_source",
            message="Source text is not valid Unicode scalar text.",
            max_bytes=max_bytes,
        )

    src = result.source
    source_view: dict[str, Any] = {
        "origin": src.origin,
        "language": src.language.value,
        "text_digest": src.text_digest,
        "source_generation": src.source_generation,
    }
    if expose_path and src.origin != "snippet" and src.canonical_path:
        source_view["path"] = src.canonical_path
    if hasattr(src.revision, "editor_version") and getattr(src.revision, "editor_version") is not None:
        source_view["document_version"] = getattr(src.revision, "editor_version")

    ctx = result.context
    bench_handle = hashlib.sha256(
        f"{ctx.bench_identity}:{ctx.engine_epoch}".encode("utf-8")
    ).hexdigest()[:16]
    context_digest = hashlib.sha256(
        f"{ctx.scope_kind}:{ctx.site_name or ''}:{ctx.registry_digest}:{ctx.policy_digest}".encode("utf-8")
    ).hexdigest()
    context_view: dict[str, Any] = {
        "scope": ctx.scope_kind,
        "site": ctx.site_name,
        "bench_handle": bench_handle,
        "registry_digest": ctx.registry_digest,
        "policy_digest": ctx.policy_digest,
        "policy_state": policy_state.value,
        "context_digest": context_digest,
    }

    all_findings: list[dict[str, Any]] = []
    if not is_error:
        for f in result.findings:
            try:
                all_findings.append(_serialize_finding(f, smap))
            except SourceMapError:
                continue

    all_branches: list[dict[str, Any]] = [
        {
            "ref": {"rule_id": b.ref.rule_id, "branch": b.ref.branch},
            "state": b.state.value,
            "evaluated_candidates": b.evaluated_candidates,
            "indeterminate_candidates": b.indeterminate_candidates,
            "raw_matches": b.raw_matches,
            "surviving_matches": b.surviving_matches,
            "issues": [_serialize_issue(i) for i in b.issues],
        }
        for b in result.coverage.branches
    ]
    all_issues: list[dict[str, Any]] = [_serialize_issue(i) for i in result.issues]

    total_diags = len(all_findings)
    total_branches = len(all_branches)
    total_issues = len(all_issues)

    def _build(
        diags: list[dict[str, Any]],
        branches: list[dict[str, Any]],
        issues: list[dict[str, Any]],
    ) -> tuple[dict[str, Any], str]:
        omitted_d = total_diags - len(diags)
        omitted_b = total_branches - len(branches)
        omitted_i = total_issues - len(issues)
        truncated = (omitted_d > 0) or (omitted_b > 0) or (omitted_i > 0)
        env: dict[str, Any] = {
            "status": result.status.value,
            "position_encoding": "unicode-code-point",
            "source": source_view,
            "context": context_view,
            "diagnostic_count": total_diags,
            "diagnostics": diags,
            "issues": issues,
            "coverage": {"branches": branches},
            "transport": {
                "truncated": truncated,
                "returned_diagnostics": len(diags),
                "omitted_diagnostics": omitted_d,
                "returned_branches": len(branches),
                "omitted_branches": omitted_b,
                "returned_issues": len(issues),
                "omitted_issues": omitted_i,
            },
        }
        return env, json.dumps(env, separators=(",", ":"), ensure_ascii=False)

    # Fast path: everything fits within max_bytes.
    full_env, full_text = _build(all_findings, all_branches, all_issues)
    if len(full_text.encode("utf-8")) <= max_bytes:
        return full_env, full_text, is_error

    # Whole-record bounded prefix packing within max_bytes:
    # 1. Verify empty mandatory envelope fits.
    base_env, base_text = _build([], [], [])
    if len(base_text.encode("utf-8")) > max_bytes:
        return make_terminal_envelope(
            "failed",
            reason="resource_limit",
            message="Validation envelope exceeded 64 KiB transport ceiling.",
            max_bytes=max_bytes,
        )

    # 2. Reserve at least one issue record for partial/terminal status if present.
    kept_issues: list[dict[str, Any]] = []
    if all_issues and result.status is not ValidationStatus.COMPLETE:
        cand_env, cand_text = _build([], [], [all_issues[0]])
        if len(cand_text.encode("utf-8")) <= max_bytes:
            kept_issues.append(all_issues[0])

    # 3. Greedily pack whole finding records.
    kept_diags: list[dict[str, Any]] = []
    for item in all_findings:
        kept_diags.append(item)
        _, cand_text = _build(kept_diags, [], kept_issues)
        if len(cand_text.encode("utf-8")) > max_bytes:
            kept_diags.pop()
            break

    # 4. Greedily pack whole coverage branch records.
    kept_branches: list[dict[str, Any]] = []
    for br in all_branches:
        kept_branches.append(br)
        _, cand_text = _build(kept_diags, kept_branches, kept_issues)
        if len(cand_text.encode("utf-8")) > max_bytes:
            kept_branches.pop()
            break

    # 5. Greedily pack remaining issue records.
    start_issue_idx = len(kept_issues)
    for iss in all_issues[start_issue_idx:]:
        kept_issues.append(iss)
        _, cand_text = _build(kept_diags, kept_branches, kept_issues)
        if len(cand_text.encode("utf-8")) > max_bytes:
            kept_issues.pop()
            break

    final_env, final_text = _build(kept_diags, kept_branches, kept_issues)
    return final_env, final_text, is_error

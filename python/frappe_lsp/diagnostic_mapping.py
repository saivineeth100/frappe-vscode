"""Exact Unicode code-point -> UTF-16 LSP Diagnostic & WorkspaceEdit mapping (C11 / C17).

Never clamps invalid spans: out-of-bounds or split-CRLF/surrogate spans raise
:class:`SourceMapError` so callers surface ``invalid_rule_output`` instead of
fabricating a guessed location.
"""

from __future__ import annotations

import hashlib
import os
from typing import Any

import lsprotocol.types as lsp
from pygls import uris

from frappe_engine.diagnostics.fixes.edits import WorkspaceEditPlan
from frappe_engine.diagnostics.models import (
    DiagnosticFinding,
    DiagnosticSeverity,
    SourceRole,
)
from frappe_engine.spans import SourceMap, SourceSpan
from frappe_engine.models import SourceLanguage

DIAGNOSTIC_SOURCE = "frappe"
DIAGNOSTIC_DOCS_BASE_URL = "https://saivineeth100.github.io/frappe-vscode/docs/diagnostics/rules"

_RULE_CATEGORY_SLUGS: dict[str, str] = {
    "API": "api",
    "CR": "correctness",
    "DT": "doctype",
    "FX": "fixtures",
    "HK": "hooks",
    "PF": "performance",
    "PT": "patches",
    "QL": "quality",
    "RP": "reports",
    "SEC": "security",
    "SYS": "system",
    "TR": "translations",
    "TX": "transactions",
    "UX": "ux",
}


def rule_docs_url(rule_id: str) -> str | None:
    """Return the GitHub Pages documentation URL for *rule_id*, if mapped."""
    parts = rule_id.split("-")
    if len(parts) != 3 or parts[0] != "FR":
        return None
    slug = _RULE_CATEGORY_SLUGS.get(parts[1])
    if slug is None:
        return None
    return f"{DIAGNOSTIC_DOCS_BASE_URL}/{slug}.html#{rule_id.lower()}"

_SEVERITY_MAP: dict[DiagnosticSeverity, lsp.DiagnosticSeverity] = {
    DiagnosticSeverity.ERROR: lsp.DiagnosticSeverity.Error,
    DiagnosticSeverity.WARNING: lsp.DiagnosticSeverity.Warning,
    DiagnosticSeverity.INFO: lsp.DiagnosticSeverity.Information,
}


def classify_language(fs_path: str, language_id: str = "") -> SourceLanguage | None:
    """Classify a file path and optional LSP languageId into a :class:`SourceLanguage`."""
    lower_path = fs_path.lower()
    base = os.path.basename(lower_path)
    if base == "patches.txt":
        return SourceLanguage.PATCHES
    if lower_path.endswith(".json") or language_id.lower() in ("json", "jsonc"):
        return SourceLanguage.JSON
    if lower_path.endswith((".js", ".jsx", ".mjs", ".cjs")) or language_id.lower() in (
        "javascript",
        "javascriptreact",
    ):
        return SourceLanguage.JAVASCRIPT
    if lower_path.endswith(".py") or language_id.lower() == "python":
        return SourceLanguage.PYTHON
    return None


def classify_source_role(
    rel_path: str | None,
    language: SourceLanguage,
    *,
    app_name: str | None = None,
) -> SourceRole:
    """Classify a relative path into a :class:`SourceRole` for rule applicability."""
    if language is SourceLanguage.PATCHES:
        return SourceRole.PATCHES_SOURCE
    if not rel_path:
        return SourceRole.CORE_EDIT if app_name in ("frappe", "erpnext") else SourceRole.ANY
    norm = rel_path.replace("\\", "/").lower()
    base = os.path.basename(norm)
    if base == "hooks.py":
        return SourceRole.HOOKS_FILE
    if "/patches/" in f"/{norm}" and language is SourceLanguage.PYTHON:
        return SourceRole.PATCH_MODULE
    if "/doctype/" in f"/{norm}":
        if language is SourceLanguage.JSON:
            return SourceRole.SCHEMA_JSON
        if language is SourceLanguage.JAVASCRIPT:
            return SourceRole.DOCTYPE_SCRIPT
        if language is SourceLanguage.PYTHON:
            return SourceRole.CONTROLLER_CANDIDATE
    if language is SourceLanguage.JSON:
        return SourceRole.SCHEMA_JSON
    if app_name in ("frappe", "erpnext"):
        return SourceRole.CORE_EDIT
    return SourceRole.ANY


def span_to_lsp_range(source_map: SourceMap, span: SourceSpan) -> lsp.Range:
    """Convert a half-open code-point :class:`SourceSpan` to an exact UTF-16 :class:`lsp.Range`."""
    s_line, s_col = source_map.to_position(span.start, "utf-16")
    e_line, e_col = source_map.to_position(span.end, "utf-16")
    return lsp.Range(
        start=lsp.Position(line=s_line, character=s_col),
        end=lsp.Position(line=e_line, character=e_col),
    )


def _finding_handle_id(finding: DiagnosticFinding) -> str:
    raw = f"{finding.rule_id}:{finding.key.discriminator}:{finding.primary_span.start}:{finding.primary_span.end}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def finding_to_lsp_diagnostic(
    finding: DiagnosticFinding,
    source_map: SourceMap,
    *,
    session_id: str = "",
    publication_id: str = "",
    source_generation: int = 0,
    document_instance: int | None = None,
    document_version: int | None = None,
    text_digest: str = "",
    include_data: bool = True,
    related_source_maps: dict[str, SourceMap] | None = None,
) -> lsp.Diagnostic:
    """Convert a neutral :class:`DiagnosticFinding` into a standard LSP :class:`lsp.Diagnostic`."""
    lsp_range = span_to_lsp_range(source_map, finding.primary_span)
    severity = _SEVERITY_MAP.get(finding.severity, lsp.DiagnosticSeverity.Warning)

    related_info: list[lsp.DiagnosticRelatedInformation] | None = None
    if finding.related:
        items: list[lsp.DiagnosticRelatedInformation] = []
        for loc in finding.related:
            rel_smap = (related_source_maps or {}).get(loc.canonical_path)
            if rel_smap is None:
                continue
            rel_uri = uris.from_fs_path(loc.canonical_path)
            if not rel_uri:
                continue
            rel_range = span_to_lsp_range(rel_smap, loc.span)
            items.append(
                lsp.DiagnosticRelatedInformation(
                    location=lsp.Location(uri=rel_uri, range=rel_range),
                    message=finding.rule_id,
                )
            )
        if items:
            related_info = items

    data: dict[str, Any] | None = None
    if include_data:
        evidence_refs = [
            {
                "branch": {"rule_id": ev.branch.rule_id, "branch": ev.branch.branch},
                "evidence_digest": hashlib.sha256(
                    f"{ev.branch.rule_id}:{ev.branch.branch}:{ev.discriminator}".encode("utf-8")
                ).hexdigest()[:16],
            }
            for ev in finding.evidence
        ]
        data = {
            "session": session_id,
            "publication": publication_id,
            "finding": _finding_handle_id(finding),
            "rule_id": finding.rule_id,
            "discriminator": finding.key.discriminator,
            "source_generation": source_generation,
            "document_instance": document_instance,
            "document_version": document_version,
            "text_digest": text_digest,
            "evidence_refs": evidence_refs,
        }

    docs_url = rule_docs_url(finding.rule_id)
    code_description = lsp.CodeDescription(href=docs_url) if docs_url else None

    return lsp.Diagnostic(
        range=lsp_range,
        severity=severity,
        code=finding.rule_id,
        code_description=code_description,
        source=DIAGNOSTIC_SOURCE,
        message=finding.message,
        related_information=related_info,
        data=data,
    )


def _path_to_uri(file_path: str) -> str:
    if file_path.startswith("file://"):
        return file_path
    converted = uris.from_fs_path(file_path)
    return converted or f"file://{file_path}"


def workspace_edit_plan_to_lsp(plan: WorkspaceEditPlan) -> lsp.WorkspaceEdit:
    """Convert a :class:`WorkspaceEditPlan` to a standard LSP :class:`lsp.WorkspaceEdit`."""
    ann_id = "frappe_action"
    doc_changes: list[lsp.TextDocumentEdit | lsp.CreateFile] = []

    for cf in plan.create_files:
        doc_changes.append(
            lsp.CreateFile(
                uri=_path_to_uri(cf.file_path),
                options=lsp.CreateFileOptions(ignore_if_exists=cf.ignore_if_exists),
                annotation_id=ann_id,
            )
        )

    by_file: dict[tuple[str, int | None], list[Any]] = {}
    for te in plan.text_edits:
        by_file.setdefault((te.file_path, te.version), []).append(te)

    for (fp, ver), edits in by_file.items():
        lsp_edits: list[lsp.TextEdit | lsp.AnnotatedTextEdit] = [
            lsp.AnnotatedTextEdit(
                range=lsp.Range(
                    start=lsp.Position(
                        line=e.range_utf16.start.line,
                        character=e.range_utf16.start.character,
                    ),
                    end=lsp.Position(
                        line=e.range_utf16.end.line,
                        character=e.range_utf16.end.character,
                    ),
                ),
                new_text=e.new_text,
                annotation_id=ann_id,
            )
            for e in edits
        ]
        doc_changes.append(
            lsp.TextDocumentEdit(
                text_document=lsp.OptionalVersionedTextDocumentIdentifier(
                    uri=_path_to_uri(fp),
                    version=ver,
                ),
                edits=lsp_edits,
            )
        )

    annotations = {
        ann_id: lsp.ChangeAnnotation(
            label=plan.annotation_label or "Frappe Quick Action",
            needs_confirmation=plan.needs_confirmation,
        )
    }
    return lsp.WorkspaceEdit(
        document_changes=doc_changes,
        change_annotations=annotations,
    )

"""Standard VS Code WorkspaceEdit & CommandDescriptor models for Quick Actions (C10)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from ...spans import SourceMap, SourceSpan


class ActionRisk(StrEnum):
    """Closed risk classification matching developer-docs/diagnostics/quick-actions.md."""

    SAFE_LOCAL = "SAFE_LOCAL"
    REVIEWED_EDIT = "REVIEWED_EDIT"
    RESOURCE_EDIT = "RESOURCE_EDIT"
    POLICY_CHANGE = "POLICY_CHANGE"
    CONFIRMED_COMMAND = "CONFIRMED_COMMAND"
    GUIDANCE = "GUIDANCE"


class ActionKind(StrEnum):
    """Transport output kind for an ActionPlan."""

    EDIT = "edit"
    COMMAND = "command"


HOST_APPLY_ACTION_COMMAND = "frappe-vscode.applyDiagnosticAction"


@dataclass(frozen=True, slots=True)
class Utf16Position:
    line: int
    character: int


@dataclass(frozen=True, slots=True)
class Utf16Range:
    start: Utf16Position
    end: Utf16Position

    def to_lsp_dict(self) -> dict[str, Any]:
        return {
            "start": {"line": self.start.line, "character": self.start.character},
            "end": {"line": self.end.line, "character": self.end.character},
        }


@dataclass(frozen=True, slots=True)
class VersionedTextEdit:
    """Single text edit bound to an OptionalVersionedTextDocumentIdentifier."""

    file_path: str
    version: int | None
    range_utf16: Utf16Range
    span: SourceSpan
    new_text: str


@dataclass(frozen=True, slots=True)
class CreateFileOp:
    """Exclusive file creation operation (never overwrites existing files)."""

    file_path: str
    content: str
    ignore_if_exists: bool = True


def _path_to_file_uri(file_path: str) -> str:
    """Convert a POSIX or Windows filesystem path into a properly percent-encoded ``file://`` URI."""
    from urllib.parse import quote

    if file_path.startswith("file://"):
        return file_path
    normalized = file_path.replace("\\", "/")
    # Windows drive path e.g. C:/Users/... -> file:///C:/Users/...
    if len(normalized) >= 2 and normalized[1] == ":" and normalized[0].isalpha():
        drive = normalized[:2]
        rest = quote(normalized[2:], safe="/")
        return f"file:///{drive}{rest}"
    if not normalized.startswith("/"):
        normalized = "/" + normalized
    return f"file://{quote(normalized, safe='/')}"


@dataclass(frozen=True, slots=True)
class WorkspaceEditPlan:
    """Standard LSP WorkspaceEdit plan with ChangeAnnotation.needsConfirmation."""

    text_edits: tuple[VersionedTextEdit, ...] = ()
    create_files: tuple[CreateFileOp, ...] = ()
    annotation_label: str = ""
    needs_confirmation: bool = False

    def to_lsp_dict(self) -> dict[str, Any]:
        ann_id = "frappe_action"
        doc_changes: list[dict[str, Any]] = []
        for cf in self.create_files:
            doc_changes.append(
                {
                    "kind": "create",
                    "uri": _path_to_file_uri(cf.file_path),
                    "options": {"ignoreIfExists": cf.ignore_if_exists},
                    "annotationId": ann_id,
                }
            )
        by_file: dict[tuple[str, int | None], list[VersionedTextEdit]] = {}
        for te in self.text_edits:
            by_file.setdefault((te.file_path, te.version), []).append(te)
        for (fp, ver), edits in by_file.items():
            doc_changes.append(
                {
                    "textDocument": {"uri": _path_to_file_uri(fp), "version": ver},
                    "edits": [
                        {
                            "range": e.range_utf16.to_lsp_dict(),
                            "newText": e.new_text,
                            "annotationId": ann_id,
                        }
                        for e in edits
                    ],
                }
            )
        return {
            "documentChanges": doc_changes,
            "changeAnnotations": {
                ann_id: {
                    "label": self.annotation_label or "Frappe Quick Action",
                    "needsConfirmation": self.needs_confirmation,
                }
            },
        }


@dataclass(frozen=True, slots=True)
class CommandDescriptor:
    """Structured command descriptor routed through C16 Tiered Effect Gateway."""

    command: str
    title: str
    arguments: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class ActionPlan:
    """Complete planned quick action ready for LSP CodeAction resolution."""

    action_id: str
    title: str
    kind: ActionKind
    risk: ActionRisk
    rule_id: str
    edit: WorkspaceEditPlan | None = None
    command: CommandDescriptor | None = None
    is_preferred: bool = False
    fix_all_eligible: bool = False
    needs_confirmation: bool = False


def span_to_utf16_range(smap: SourceMap, span: SourceSpan) -> Utf16Range:
    """Convert a verified half-open code-point SourceSpan to an exact UTF-16 Utf16Range."""
    s_line, s_col = smap.to_position(span.start, "utf-16")
    e_line, e_col = smap.to_position(span.end, "utf-16")
    return Utf16Range(Utf16Position(s_line, s_col), Utf16Position(e_line, e_col))


def make_single_file_edit_plan(
    *,
    action_id: str,
    title: str,
    risk: ActionRisk,
    rule_id: str,
    file_path: str,
    version: int | None,
    smap: SourceMap,
    span: SourceSpan,
    new_text: str,
    needs_confirmation: bool = False,
    fix_all_eligible: bool = False,
    is_preferred: bool = False,
) -> ActionPlan:
    """Convenience constructor for a single-file local WorkspaceEdit ActionPlan."""
    te = VersionedTextEdit(
        file_path=file_path,
        version=version,
        range_utf16=span_to_utf16_range(smap, span),
        span=span,
        new_text=new_text,
    )
    return ActionPlan(
        action_id=action_id,
        title=title,
        kind=ActionKind.EDIT,
        risk=risk,
        rule_id=rule_id,
        edit=WorkspaceEditPlan(
            text_edits=(te,),
            annotation_label=title,
            needs_confirmation=needs_confirmation,
        ),
        is_preferred=is_preferred,
        fix_all_eligible=fix_all_eligible,
        needs_confirmation=needs_confirmation,
    )


def compose_non_overlapping_edits(plans: Sequence[ActionPlan]) -> tuple[VersionedTextEdit, ...]:
    """Select non-overlapping text edits in deterministic span order (for atomic Fix All)."""
    all_edits: list[VersionedTextEdit] = []
    for plan in plans:
        if plan.kind is ActionKind.EDIT and plan.edit is not None:
            all_edits.extend(plan.edit.text_edits)

    all_edits.sort(key=lambda e: (e.file_path, e.span.start, e.span.end))
    selected: list[VersionedTextEdit] = []
    last_end_by_file: dict[str, int] = {}
    for te in all_edits:
        prev_end = last_end_by_file.get(te.file_path, -1)
        if te.span.start < prev_end:
            continue
        selected.append(te)
        last_end_by_file[te.file_path] = te.span.end
    return tuple(selected)

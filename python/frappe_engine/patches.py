"""Deterministic ordered line grammar for Frappe ``patches.txt`` files (C06).

Preserves exact registration order, ``[pre_model_sync]`` / ``[post_model_sync]``
sections, legacy sectionless files, inline ``execute:`` expressions, suffix
execution keys, duplicate entries, comments, and lossless :class:`SourceSpan`
coordinates without collapsing entries into an unordered set.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .diagnostics.spans import SourceMap, SourceSpan


class PatchPhase(str, Enum):
    """Execution phase of a ``patches.txt`` entry."""

    LEGACY = "legacy"
    PRE_MODEL_SYNC = "pre_model_sync"
    POST_MODEL_SYNC = "post_model_sync"


_SECTION_TO_PHASE: dict[str, PatchPhase] = {
    "[pre_model_sync]": PatchPhase.PRE_MODEL_SYNC,
    "[post_model_sync]": PatchPhase.POST_MODEL_SYNC,
}


@dataclass(frozen=True, slots=True)
class PatchSection:
    """Declared section header inside ``patches.txt``."""

    phase: PatchPhase
    header: str
    line: int
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class PatchComment:
    """Full-line or trailing comment inside ``patches.txt``."""

    span: SourceSpan
    text: str
    line: int


@dataclass(frozen=True, slots=True)
class PatchIssue:
    """Non-fatal structural issue observed while parsing ``patches.txt``."""

    reason: str
    message: str
    line: int
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class PatchEntry:
    """Single ordered patch registration line with exact provenance and spans."""

    ordinal: int
    phase: PatchPhase
    execution_key: str
    module_identity: str | None
    line: int
    span: SourceSpan
    line_span: SourceSpan
    is_inline: bool
    suffix: str | None = None


@dataclass(frozen=True, slots=True)
class PatchDocument:
    """Immutable parsed representation of a ``patches.txt`` file."""

    entries: tuple[PatchEntry, ...]
    sections: tuple[PatchSection, ...]
    comments: tuple[PatchComment, ...]
    issues: tuple[PatchIssue, ...]
    has_sections: bool


def _iter_line_ranges(text: str) -> list[tuple[int, int, int]]:
    """Return ``(line_1based, start_cp, content_end_cp)`` tuples preserving raw line endings."""
    ranges: list[tuple[int, int, int]] = []
    n = len(text)
    line_no = 1
    start = 0
    idx = 0
    while idx < n:
        ch = text[idx]
        if ch == "\r":
            ranges.append((line_no, start, idx))
            idx += 2 if (idx + 1 < n and text[idx + 1] == "\n") else 1
            start = idx
            line_no += 1
        elif ch == "\n":
            ranges.append((line_no, start, idx))
            idx += 1
            start = idx
            line_no += 1
        else:
            idx += 1
    ranges.append((line_no, start, n))
    return ranges


def _split_patch_line(raw_line: str) -> tuple[str, int, int, int | None]:
    """Split a non-empty patch line into ``(body, body_start, body_end, comment_start)``.

    Frappe supports two comment/suffix conventions on patch lines:
    - ``my_app.patches.p1 # trailing note`` (space before ``#`` is a comment;
      note Frappe also uses ``#2025-01-01`` as a re-run suffix when non-space
      follows ``#`` directly).
    - Full-line ``# comment`` starts at the first non-whitespace character.
    """
    n = len(raw_line)
    lead = 0
    while lead < n and raw_line[lead] in " \t":
        lead += 1
    if lead >= n:
        return "", lead, lead, None
    if raw_line[lead] == "#":
        return "", lead, lead, lead

    # Inline execute: lines keep everything up to trailing whitespace as the expression.
    if raw_line[lead:].startswith("execute:"):
        end = n
        while end > lead and raw_line[end - 1] in " \t":
            end -= 1
        return raw_line[lead:end], lead, end, None

    # Find a comment marker `#` preceded by whitespace (if any).
    comment_start: int | None = None
    for idx in range(lead, n):
        if raw_line[idx] == "#" and idx > lead and raw_line[idx - 1] in " \t":
            comment_start = idx
            break

    # Distinguish a Frappe re-run suffix (`my_app.p1 #2025-01-01`, no space after `#`)
    # from a plain comment (`my_app.p1 # trailing note`, space after `#`).
    if comment_start is not None:
        after_hash = comment_start + 1
        if after_hash < n and raw_line[after_hash] not in " \t":
            # Keep the full execution key including the `#suffix` token.
            end = n
            while end > lead and raw_line[end - 1] in " \t":
                end -= 1
            return raw_line[lead:end], lead, end, None

        end = comment_start
        while end > lead and raw_line[end - 1] in " \t":
            end -= 1
        return raw_line[lead:end], lead, end, comment_start

    end = n
    while end > lead and raw_line[end - 1] in " \t":
        end -= 1
    return raw_line[lead:end], lead, end, None


def parse_patches_document(text: str, source_map: SourceMap | None = None) -> PatchDocument:
    """Parse *text* into an ordered, immutable :class:`PatchDocument` with exact spans."""
    smap = source_map if source_map is not None else SourceMap(text)
    entries: list[PatchEntry] = []
    sections: list[PatchSection] = []
    comments: list[PatchComment] = []
    issues: list[PatchIssue] = []

    current_phase = PatchPhase.LEGACY
    has_sections = False
    ordinal = 0

    for line_no, line_start, line_end in _iter_line_ranges(text):
        effective_start = line_start
        if line_no == 1 and effective_start < line_end and text[effective_start] == "\ufeff":
            effective_start += 1

        raw_line = text[effective_start:line_end]
        if not raw_line.strip():
            continue

        body, rel_start, rel_end, rel_comment = _split_patch_line(raw_line)
        if rel_comment is not None:
            c_start = effective_start + rel_comment
            comments.append(
                PatchComment(
                    span=smap.span(c_start, line_end),
                    text=text[c_start:line_end],
                    line=line_no,
                )
            )

        if not body:
            continue

        body_start = effective_start + rel_start
        body_end = effective_start + rel_end
        body_span = smap.span(body_start, body_end)
        line_span = smap.span(effective_start, line_end)

        if body.startswith("[") and body.endswith("]"):
            phase = _SECTION_TO_PHASE.get(body)
            if phase is None:
                issues.append(
                    PatchIssue(
                        reason="invalid_section_header",
                        message=f"Unknown patches.txt section header: {body}",
                        line=line_no,
                        span=body_span,
                    )
                )
                continue
            has_sections = True
            current_phase = phase
            sections.append(PatchSection(phase=phase, header=body, line=line_no, span=body_span))
            continue

        if body.startswith("execute:"):
            entries.append(
                PatchEntry(
                    ordinal=ordinal,
                    phase=current_phase,
                    execution_key=body,
                    module_identity=None,
                    line=line_no,
                    span=body_span,
                    line_span=line_span,
                    is_inline=True,
                )
            )
            ordinal += 1
            continue

        # Standard dotted module patch with optional whitespace-separated suffix (e.g. `#2025-01-01`).
        parts = body.split(None, 1)
        module_id = parts[0]
        suffix = parts[1].strip() if len(parts) > 1 else None
        exec_key = f"{module_id} {suffix}" if suffix else module_id
        entries.append(
            PatchEntry(
                ordinal=ordinal,
                phase=current_phase,
                execution_key=exec_key,
                module_identity=module_id,
                line=line_no,
                span=body_span,
                line_span=line_span,
                is_inline=False,
                suffix=suffix,
            )
        )
        ordinal += 1

    return PatchDocument(
        entries=tuple(entries),
        sections=tuple(sections),
        comments=tuple(comments),
        issues=tuple(issues),
        has_sections=has_sections,
    )

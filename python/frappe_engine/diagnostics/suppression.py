"""Pure inline comment suppression parser and anchor matcher (component C09).

Supports canonical ``frappe-ignore: FR-...`` and upstream ``nosemgrep`` /
``nosemgrep: <selector>`` directives over parser-extracted :class:`CommentFact`
tokens, with exact line association via :class:`SourceMap`.
"""

from __future__ import annotations

from collections.abc import Iterable, Set as AbstractSet
from dataclasses import dataclass
from enum import StrEnum
import re

from ..models import SourceLanguage
from .facts.comments import CommentFact
from .spans import SourceMap, SourceSpan

_CANONICAL_ID_RE = re.compile(r"^FR-[A-Z]+-[0-9]{3}$")
_UPSTREAM_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")
_MANDATORY_RULE_ID = "FR-SYS-001"


class DirectiveKind(StrEnum):
    """Supported inline suppression directive keywords."""

    CANONICAL = "frappe-ignore"
    UPSTREAM = "nosemgrep"


class QuoteChar(StrEnum):
    """Quote characters recognized as illustrative quoted regions inside comments."""

    SINGLE = "'"
    DOUBLE = '"'
    BACKTICK = "`"


_QUOTE_CHARS = frozenset(QuoteChar)


@dataclass(frozen=True, slots=True)
class InlineDirective:
    """Single validated inline suppression directive associated with one 1-based target line."""

    kind: DirectiveKind
    selectors: frozenset[str]
    is_bare_upstream: bool
    target_line: int
    comment_span: SourceSpan


@dataclass(frozen=True, slots=True)
class SuppressionParseResult:
    """Parsed directives plus sanitized diagnostics for malformed or unknown selectors."""

    directives: tuple[InlineDirective, ...]
    malformed_spans: tuple[SourceSpan, ...] = ()
    unknown_selectors: tuple[tuple[str, SourceSpan], ...] = ()


class SuppressionIndex:
    """Fast line-indexed matcher for canonical and upstream inline suppressions."""

    def __init__(self, result: SuppressionParseResult) -> None:
        self._result = result
        self._canonical_by_line: dict[int, set[str]] = {}
        self._upstream_by_line: dict[int, set[str]] = {}
        self._bare_upstream_lines: set[int] = set()

        for directive in result.directives:
            line = directive.target_line
            if directive.kind is DirectiveKind.CANONICAL:
                self._canonical_by_line.setdefault(line, set()).update(directive.selectors)
            elif directive.kind is DirectiveKind.UPSTREAM:
                if directive.is_bare_upstream:
                    self._bare_upstream_lines.add(line)
                else:
                    self._upstream_by_line.setdefault(line, set()).update(directive.selectors)

    @property
    def parse_result(self) -> SuppressionParseResult:
        return self._result

    def is_canonically_suppressed(self, rule_id: str, anchor_lines: Iterable[int]) -> bool:
        """Return True if *rule_id* is canonically suppressed at any 1-based line in *anchor_lines*."""
        if rule_id == _MANDATORY_RULE_ID:
            return False
        for line in anchor_lines:
            if rule_id in self._canonical_by_line.get(line, ()):
                return True
        return False

    def is_upstream_suppressed(self, upstream_selectors: Iterable[str], anchor_line: int) -> bool:
        """Return True if a branch's non-empty upstream selector set is suppressed at *anchor_line*."""
        selectors = tuple(upstream_selectors)
        if not selectors:
            return False
        if anchor_line in self._bare_upstream_lines:
            return True
        line_sels = self._upstream_by_line.get(anchor_line)
        if not line_sels:
            return False
        return all(sel in line_sels for sel in selectors)


# ---------------------------------------------------------------------------
# Comment stripping, segment splitting & target line association
# ---------------------------------------------------------------------------


def _extract_comment_body(comment: CommentFact, language: SourceLanguage) -> str | None:
    """Strip language comment delimiters; for multiline block comments return final content line."""
    raw = comment.text
    if language in (SourceLanguage.PYTHON, SourceLanguage.PATCHES):
        if not raw.startswith("#"):
            return None
        return raw[1:]
    if language is SourceLanguage.JAVASCRIPT:
        if comment.is_block:
            if not (raw.startswith("/*") and raw.endswith("*/") and len(raw) >= 4):
                return None
            inner = raw[2:-2]
            lines = inner.splitlines()
            if not lines:
                return ""
            if len(lines) == 1:
                return lines[0]
            # Multiline block comment: only final content line may carry a directive.
            for line in reversed(lines):
                stripped = line.strip()
                if stripped.startswith("*"):
                    stripped = stripped[1:].strip()
                if stripped:
                    return stripped
            return ""
        if not raw.startswith("//"):
            return None
        return raw[2:]
    return None


def _resolve_target_line(text: str, comment: CommentFact, smap: SourceMap) -> int | None:
    """Compute the 1-based target line for *comment* per exact anchor rules."""
    _, _ = smap.to_position(comment.span.start)
    end_line_0, _ = smap.to_position(comment.span.end)

    # Check if there is non-horizontal-whitespace code before the comment on its start line
    # or after the comment on its end line.
    line_start_offset = text.rfind("\n", 0, comment.span.start)
    line_start_offset = 0 if line_start_offset == -1 else line_start_offset + 1
    before = text[line_start_offset : comment.span.start]
    has_code_before = any(ch not in (" ", "\t", "\r") for ch in before)

    line_end_offset = text.find("\n", comment.span.end)
    if line_end_offset == -1:
        after = text[comment.span.end :]
        is_last_line = True
    else:
        after = text[comment.span.end : line_end_offset]
        is_last_line = False
    has_code_after = any(ch not in (" ", "\t", "\r") for ch in after)

    end_line_1 = end_line_0 + 1
    if has_code_before or (comment.is_block and has_code_after):
        return end_line_1

    # Standalone comment: targets immediately following line, or None at EOF.
    if is_last_line:
        return None
    return end_line_1 + 1


def _split_segments(body: str, language: SourceLanguage) -> tuple[list[str], bool]:
    """Split *body* into directive segments respecting balanced quotes and same-language markers.

    Returns ``(segments, has_unterminated_quote)``.
    """
    segments: list[str] = []
    buf: list[str] = []
    quote: str | None = None
    n = len(body)
    i = 0
    while i < n:
        ch = body[i]
        if quote is not None:
            buf.append(ch)
            if ch == "\\" and i + 1 < n:
                i += 1
                buf.append(body[i])
            elif ch == quote:
                quote = None
            i += 1
            continue

        if ch in _QUOTE_CHARS:
            quote = ch
            buf.append(ch)
            i += 1
            continue

        # Explicit reason delimiter " -- " terminates current segment's directive payload.
        if body[i : i + 4] == " -- ":
            segments.append("".join(buf))
            buf.clear()
            # Consume remainder until next semicolon or end of body.
            i += 4
            while i < n and body[i] != ";":
                i += 1
            if i < n and body[i] == ";":
                i += 1
            continue

        if ch == ";":
            segments.append("".join(buf))
            buf.clear()
            i += 1
            continue

        if language in (SourceLanguage.PYTHON, SourceLanguage.PATCHES) and ch == "#":
            segments.append("".join(buf))
            buf.clear()
            i += 1
            continue

        if language is SourceLanguage.JAVASCRIPT and body[i : i + 2] == "//":
            segments.append("".join(buf))
            buf.clear()
            i += 2
            continue

        buf.append(ch)
        i += 1

    if quote is not None:
        return segments, True

    segments.append("".join(buf))
    return segments, False


def _parse_selector_list(
    raw_list: str,
    *,
    is_canonical: bool,
    known_ids: AbstractSet[str] | None,
    comment_span: SourceSpan,
    unknown_out: list[tuple[str, SourceSpan]],
) -> tuple[frozenset[str] | None, bool]:
    """Parse a comma-separated selector list.

    Returns ``(valid_known_selectors_or_None_if_malformed, is_malformed)``.
    """
    trimmed = raw_list.strip(" \t")
    if not trimmed:
        return None, True

    parts = trimmed.split(",")
    pattern = _CANONICAL_ID_RE if is_canonical else _UPSTREAM_ID_RE
    accepted: set[str] = set()

    for part in parts:
        token = part.strip(" \t")
        if not token or not pattern.match(token):
            # Malformed whole-list grammar suppresses nothing.
            return None, True
        if is_canonical and token == _MANDATORY_RULE_ID:
            # FR-SYS-001 cannot be suppressed.
            unknown_out.append((token, comment_span))
            continue
        if known_ids is not None and token not in known_ids:
            unknown_out.append((token, comment_span))
            continue
        accepted.add(token)

    return frozenset(accepted), False


def parse_inline_suppressions(
    text: str,
    language: SourceLanguage,
    comments: Iterable[CommentFact],
    smap: SourceMap,
    *,
    known_rule_ids: AbstractSet[str] | None = None,
    known_upstream_ids: AbstractSet[str] | None = None,
) -> SuppressionParseResult:
    """Parse inline ``frappe-ignore`` and ``nosemgrep`` directives from parser comments."""
    if language is SourceLanguage.JSON:
        return SuppressionParseResult(directives=())

    directives: list[InlineDirective] = []
    malformed_spans: list[SourceSpan] = []
    unknown_selectors: list[tuple[str, SourceSpan]] = []

    for comment in comments:
        body = _extract_comment_body(comment, language)
        if body is None or not body.strip():
            continue

        target_line = _resolve_target_line(text, comment, smap)
        if target_line is None:
            continue

        segments, has_unterminated_quote = _split_segments(body, language)
        if has_unterminated_quote:
            malformed_spans.append(comment.span)

        for seg in segments:
            trimmed = seg.strip(" \t")
            if not trimmed:
                continue

            # Canonical directive: 'frappe-ignore' hws* ':' hws* selector-list
            if trimmed == DirectiveKind.CANONICAL.value or trimmed.startswith(
                f"{DirectiveKind.CANONICAL.value} "
            ) or trimmed.startswith(f"{DirectiveKind.CANONICAL.value}\t") or trimmed.startswith(
                f"{DirectiveKind.CANONICAL.value}:"
            ):
                rest = trimmed[len(DirectiveKind.CANONICAL.value) :].lstrip(" \t")
                if not rest.startswith(":"):
                    malformed_spans.append(comment.span)
                    continue
                sels, bad = _parse_selector_list(
                    rest[1:],
                    is_canonical=True,
                    known_ids=known_rule_ids,
                    comment_span=comment.span,
                    unknown_out=unknown_selectors,
                )
                if bad:
                    malformed_spans.append(comment.span)
                elif sels:
                    directives.append(
                        InlineDirective(
                            kind=DirectiveKind.CANONICAL,
                            selectors=sels,
                            is_bare_upstream=False,
                            target_line=target_line,
                            comment_span=comment.span,
                        )
                    )
                continue

            # Upstream directive: 'nosemgrep' (hws* ':' hws* selector-list)?
            if trimmed == DirectiveKind.UPSTREAM.value:
                directives.append(
                    InlineDirective(
                        kind=DirectiveKind.UPSTREAM,
                        selectors=frozenset(),
                        is_bare_upstream=True,
                        target_line=target_line,
                        comment_span=comment.span,
                    )
                )
                continue

            if (
                trimmed.startswith(f"{DirectiveKind.UPSTREAM.value}:")
                or trimmed.startswith(f"{DirectiveKind.UPSTREAM.value} ")
                or trimmed.startswith(f"{DirectiveKind.UPSTREAM.value}\t")
            ):
                rest = trimmed[len(DirectiveKind.UPSTREAM.value) :].lstrip(" \t")
                if not rest.startswith(":"):
                    malformed_spans.append(comment.span)
                    continue
                sels, bad = _parse_selector_list(
                    rest[1:],
                    is_canonical=False,
                    known_ids=known_upstream_ids,
                    comment_span=comment.span,
                    unknown_out=unknown_selectors,
                )
                if bad:
                    malformed_spans.append(comment.span)
                elif sels:
                    directives.append(
                        InlineDirective(
                            kind=DirectiveKind.UPSTREAM,
                            selectors=sels,
                            is_bare_upstream=False,
                            target_line=target_line,
                            comment_span=comment.span,
                        )
                    )
                continue

    return SuppressionParseResult(
        directives=tuple(directives),
        malformed_spans=tuple(malformed_spans),
        unknown_selectors=tuple(unknown_selectors),
    )


def build_suppression_index(
    text: str,
    language: SourceLanguage,
    comments: Iterable[CommentFact],
    smap: SourceMap,
    *,
    known_rule_ids: AbstractSet[str] | None = None,
    known_upstream_ids: AbstractSet[str] | None = None,
) -> SuppressionIndex:
    """Convenience wrapper returning a :class:`SuppressionIndex`."""
    return SuppressionIndex(
        parse_inline_suppressions(
            text,
            language,
            comments,
            smap,
            known_rule_ids=known_rule_ids,
            known_upstream_ids=known_upstream_ids,
        )
    )

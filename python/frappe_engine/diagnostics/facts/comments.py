"""Cross-language source comment extraction for suppression and diagnostics (C08)."""

from __future__ import annotations

from dataclasses import dataclass
import io
import tokenize

from ...spans import SourceMap, SourceMapError, SourceSpan


@dataclass(frozen=True, slots=True)
class CommentFact:
    """Single source comment with exact root code-point span."""

    span: SourceSpan
    text: str
    is_block: bool = False


def extract_python_comments(text: str, smap: SourceMap) -> tuple[CommentFact, ...]:
    """Extract Python ``#`` comments with exact code-point spans without executing code."""
    comments: list[CommentFact] = []
    try:
        tokens = tokenize.generate_tokens(io.StringIO(text).readline)
        for tok in tokens:
            if tok.type == tokenize.COMMENT:
                try:
                    start_cp = smap.from_python_pos(tok.start[0], tok.start[1])
                    end_cp = smap.from_python_pos(tok.end[0], tok.end[1])
                    span = smap.span(start_cp, end_cp)
                    comments.append(CommentFact(span=span, text=tok.string, is_block=False))
                except SourceMapError:
                    continue
    except (tokenize.TokenError, IndentationError):
        # Partial/unterminated Python source: preserve comments extracted prior to error.
        pass
    return tuple(comments)

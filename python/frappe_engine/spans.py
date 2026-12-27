"""Lossless Unicode code-point spans and exact wire coordinate conversions.

This module is a strict stdlib leaf in component ``C29``. It never normalizes
newlines or Unicode characters and never clamps invalid coordinates. Every
out-of-bounds, split-CRLF, split-UTF-8, split-UTF-16-surrogate, or unpaired
surrogate input raises a typed :class:`SourceMapError`.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from enum import StrEnum
from typing import Literal

PositionEncoding = Literal["utf-8", "utf-16", "utf-32"]
NewlineKind = Literal["lf", "crlf", "cr", "mixed", "none"]


class PositionEncodingKind(StrEnum):
    """Supported wire position encodings for SourceMap coordinate conversion."""

    UTF8 = "utf-8"
    UTF16 = "utf-16"
    UTF32 = "utf-32"


_VALID_ENCODINGS = frozenset(PositionEncodingKind)


class SourceMapError(ValueError):
    """Base error raised for invalid source text, spans, offsets, or positions."""


class InvalidSourceTextError(SourceMapError):
    """Raised when source text is not valid Unicode scalar text (e.g. unpaired surrogates)."""


class InvalidSpanError(SourceMapError):
    """Raised when a SourceSpan has invalid bounds or splits a CRLF terminator."""


class InvalidOffsetError(SourceMapError):
    """Raised when a code-point or UTF-8 byte offset does not fall on a valid boundary."""


class InvalidPositionError(SourceMapError):
    """Raised when a line/column coordinate or position encoding is invalid."""


def _require_int(value: object, name: str, exc_cls: type[SourceMapError]) -> int:
    """Validate that *value* is a true ``int`` (rejecting ``bool`` subclasses)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise exc_cls(f"{name} must be an integer, got {type(value).__name__}")
    return value


def _utf8_scalar_width(code_point: int) -> int:
    """Return the exact UTF-8 byte width of a valid Unicode scalar value."""
    if code_point < 0x80:
        return 1
    if code_point < 0x800:
        return 2
    if code_point < 0x10000:
        return 3
    return 4


@dataclass(frozen=True, slots=True, order=True)
class SourceSpan:
    """Immutable half-open ``[start, end)`` Unicode code-point span.

    ``start`` is inclusive and ``end`` is exclusive. Zero-width spans
    (``start == end``) are permitted for legal insertion boundaries and EOF.
    """

    start: int
    end: int

    def __post_init__(self) -> None:
        start = _require_int(self.start, "start", InvalidSpanError)
        end = _require_int(self.end, "end", InvalidSpanError)
        if start < 0 or end < 0:
            raise InvalidSpanError(f"Span offsets must be non-negative: [{start}, {end})")
        if start > end:
            raise InvalidSpanError(f"Span start must be <= end: [{start}, {end})")

    @property
    def is_empty(self) -> bool:
        """Return True when the span is zero-width."""
        return self.start == self.end

    @property
    def length(self) -> int:
        """Return the span length in Unicode code points."""
        return self.end - self.start


class SourceMap:
    """Precomputed coordinate index for a single captured source string.

    Preserves raw LF, CRLF, and lone CR line endings verbatim without text
    normalization. All line lookups run in ``O(log L)`` time via binary search.
    """

    __slots__ = (
        "_text",
        "_length",
        "_is_ascii",
        "_line_starts",
        "_line_ends",
        "_crlf_interiors",
        "_newline_kind",
        "_cp_to_utf8",
        "_utf8_length",
        "_line_utf16_cache",
    )

    def __init__(self, text: str) -> None:
        if not isinstance(text, str):
            raise InvalidSourceTextError(f"Source text must be str, got {type(text).__name__}")
        # Reject unpaired surrogates immediately so UTF-8/UTF-16 conversions are lossless.
        try:
            text.encode("utf-8", errors="strict")
        except UnicodeEncodeError as exc:
            raise InvalidSourceTextError("Source text contains unpaired Unicode surrogate code points") from exc

        self._text = text
        self._length = len(text)
        self._is_ascii = text.isascii()

        line_starts: list[int] = [0]
        line_ends: list[int] = []
        crlf_interiors: set[int] = set()
        seen_lf = False
        seen_crlf = False
        seen_cr = False

        idx = 0
        n = self._length
        while idx < n:
            ch = text[idx]
            if ch == "\r":
                line_ends.append(idx)
                if idx + 1 < n and text[idx + 1] == "\n":
                    seen_crlf = True
                    crlf_interiors.add(idx + 1)
                    idx += 2
                else:
                    seen_cr = True
                    idx += 1
                line_starts.append(idx)
            elif ch == "\n":
                line_ends.append(idx)
                seen_lf = True
                idx += 1
                line_starts.append(idx)
            else:
                idx += 1
        line_ends.append(n)

        kinds_seen = int(seen_lf) + int(seen_crlf) + int(seen_cr)
        if kinds_seen == 0:
            newline_kind: NewlineKind = "none"
        elif kinds_seen > 1:
            newline_kind = "mixed"
        elif seen_crlf:
            newline_kind = "crlf"
        elif seen_lf:
            newline_kind = "lf"
        else:
            newline_kind = "cr"

        self._line_starts = tuple(line_starts)
        self._line_ends = tuple(line_ends)
        self._crlf_interiors = frozenset(crlf_interiors)
        self._newline_kind = newline_kind
        self._line_utf16_cache: dict[int, tuple[int, ...]] = {}

        if self._is_ascii:
            self._cp_to_utf8: tuple[int, ...] | None = None
            self._utf8_length = self._length
        else:
            offsets = [0] * (self._length + 1)
            running = 0
            for pos, ch in enumerate(text):
                running += _utf8_scalar_width(ord(ch))
                offsets[pos + 1] = running
            self._cp_to_utf8 = tuple(offsets)
            self._utf8_length = running

    @property
    def text(self) -> str:
        """Return the exact raw captured source text."""
        return self._text

    @property
    def line_count(self) -> int:
        """Return the number of wire lines (always >= 1, including trailing empty lines)."""
        return len(self._line_starts)

    @property
    def newline_kind(self) -> NewlineKind:
        """Return the exact observed newline classification of the source text."""
        return self._newline_kind

    def _validate_boundary(self, offset: int, name: str, exc_cls: type[SourceMapError]) -> int:
        offset = _require_int(offset, name, exc_cls)
        if offset < 0 or offset > self._length:
            raise exc_cls(f"{name} offset {offset} is out of bounds for length {self._length}")
        if offset in self._crlf_interiors:
            raise exc_cls(f"{name} offset {offset} splits a CRLF line terminator")
        return offset

    def _get_line_utf16_prefixes(self, line_0: int) -> tuple[int, ...]:
        cached = self._line_utf16_cache.get(line_0)
        if cached is not None:
            return cached
        line_text = self._text[self._line_starts[line_0] : self._line_ends[line_0]]
        prefixes = [0] * (len(line_text) + 1)
        running = 0
        for idx, ch in enumerate(line_text):
            running += 2 if ord(ch) > 0xFFFF else 1
            prefixes[idx + 1] = running
        result = tuple(prefixes)
        self._line_utf16_cache[line_0] = result
        return result

    def span(self, start: int, end: int) -> SourceSpan:
        """Construct and validate a :class:`SourceSpan` against this source map."""
        valid_start = self._validate_boundary(start, "start", InvalidSpanError)
        valid_end = self._validate_boundary(end, "end", InvalidSpanError)
        return SourceSpan(valid_start, valid_end)

    def from_python_pos(self, line_1: int, column_cp: int) -> int:
        """Convert 1-based Python ``(line, code_point_column)`` to an absolute code-point offset."""
        line_1 = _require_int(line_1, "line_1", InvalidPositionError)
        column_cp = _require_int(column_cp, "column_cp", InvalidPositionError)
        if line_1 < 1:
            raise InvalidPositionError(f"1-based line must be >= 1, got {line_1}")
        return self.from_position(line_1 - 1, column_cp, "utf-32")

    def to_utf8_offset(self, offset: int) -> int:
        """Convert a valid code-point offset to its exact UTF-8 byte offset."""
        valid = self._validate_boundary(offset, "offset", InvalidOffsetError)
        if self._cp_to_utf8 is None:
            return valid
        return self._cp_to_utf8[valid]

    def from_utf8_offset(self, offset: int) -> int:
        """Convert an exact UTF-8 byte boundary to its code-point offset."""
        byte_off = _require_int(offset, "offset", InvalidOffsetError)
        if byte_off < 0 or byte_off > self._utf8_length:
            raise InvalidOffsetError(
                f"UTF-8 byte offset {byte_off} is out of bounds for byte length {self._utf8_length}"
            )
        if self._cp_to_utf8 is None:
            cp = byte_off
        else:
            cp = bisect_left(self._cp_to_utf8, byte_off)
            if cp >= len(self._cp_to_utf8) or self._cp_to_utf8[cp] != byte_off:
                raise InvalidOffsetError(f"UTF-8 byte offset {byte_off} splits a multi-byte character")
        if cp in self._crlf_interiors:
            raise InvalidOffsetError(f"UTF-8 byte offset {byte_off} splits a CRLF line terminator")
        return cp

    def to_position(
        self, offset: int, encoding: PositionEncoding = "utf-16"
    ) -> tuple[int, int]:
        """Convert a valid code-point offset to 0-based ``(line, column)`` in *encoding*."""
        if encoding not in _VALID_ENCODINGS:
            raise InvalidPositionError(f"Unsupported position encoding: {encoding!r}")
        valid = self._validate_boundary(offset, "offset", InvalidPositionError)
        line_0 = bisect_right(self._line_starts, valid) - 1
        line_start = self._line_starts[line_0]
        if valid > self._line_ends[line_0]:
            raise InvalidPositionError(f"Offset {valid} lies inside a line terminator")

        if encoding == "utf-32" or self._is_ascii:
            return line_0, valid - line_start
        if encoding == "utf-8":
            assert self._cp_to_utf8 is not None
            return line_0, self._cp_to_utf8[valid] - self._cp_to_utf8[line_start]
        prefixes = self._get_line_utf16_prefixes(line_0)
        return line_0, prefixes[valid - line_start]

    def from_position(
        self, line_0: int, column: int, encoding: PositionEncoding = "utf-16"
    ) -> int:
        """Convert 0-based ``(line, column)`` in *encoding* to an absolute code-point offset."""
        if encoding not in _VALID_ENCODINGS:
            raise InvalidPositionError(f"Unsupported position encoding: {encoding!r}")
        line_0 = _require_int(line_0, "line_0", InvalidPositionError)
        column = _require_int(column, "column", InvalidPositionError)
        if line_0 < 0 or line_0 >= len(self._line_starts):
            raise InvalidPositionError(
                f"Line {line_0} is out of bounds for line count {len(self._line_starts)}"
            )
        if column < 0:
            raise InvalidPositionError(f"Column must be non-negative, got {column}")

        line_start = self._line_starts[line_0]
        line_end = self._line_ends[line_0]
        line_cp_len = line_end - line_start

        if encoding == "utf-32" or self._is_ascii:
            if column > line_cp_len:
                raise InvalidPositionError(
                    f"Column {column} exceeds line {line_0} length {line_cp_len}"
                )
            return line_start + column

        if encoding == "utf-8":
            assert self._cp_to_utf8 is not None
            base_byte = self._cp_to_utf8[line_start]
            end_byte = self._cp_to_utf8[line_end]
            target_byte = base_byte + column
            if target_byte > end_byte:
                raise InvalidPositionError(
                    f"UTF-8 column {column} exceeds line {line_0} byte length {end_byte - base_byte}"
                )
            cp = bisect_left(self._cp_to_utf8, target_byte, line_start, line_end + 1)
            if cp > line_end or self._cp_to_utf8[cp] != target_byte:
                raise InvalidPositionError(
                    f"UTF-8 column {column} on line {line_0} splits a multi-byte character"
                )
            return cp

        prefixes = self._get_line_utf16_prefixes(line_0)
        if column > prefixes[-1]:
            raise InvalidPositionError(
                f"UTF-16 column {column} exceeds line {line_0} UTF-16 length {prefixes[-1]}"
            )
        rel_cp = bisect_left(prefixes, column)
        if rel_cp >= len(prefixes) or prefixes[rel_cp] != column:
            raise InvalidPositionError(
                f"UTF-16 column {column} on line {line_0} splits a surrogate pair"
            )
        return line_start + rel_cp

    def slice(self, span: SourceSpan) -> str:
        """Validate *span* against this source map and return the exact raw substring."""
        if not isinstance(span, SourceSpan):
            raise InvalidSpanError(f"Expected SourceSpan, got {type(span).__name__}")
        self._validate_boundary(span.start, "start", InvalidSpanError)
        self._validate_boundary(span.end, "end", InvalidSpanError)
        return self._text[span.start : span.end]

"""Unit tests for lossless Unicode code-point SourceSpan and SourceMap."""

from __future__ import annotations

import ast
import pathlib
import sys
import unittest

PYTHON_DIR = pathlib.Path(__file__).resolve().parents[2]
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))

from frappe_engine.diagnostics.spans import (
    InvalidOffsetError,
    InvalidPositionError,
    InvalidSourceTextError,
    InvalidSpanError,
    SourceMap,
    SourceSpan,
)


class TestSourceSpans(unittest.TestCase):
    """Verify exact code-point, UTF-8, UTF-16, UTF-32, and CRLF mapping invariants."""

    def test_astral_crlf_utf8_utf16_roundtrip(self) -> None:
        # Worked example: "a😀b\r\nç"
        # Code points: 0:'a', 1:'😀', 2:'b', 3:'\r', 4:'\n', 5:'ç' (len=6)
        # UTF-8 bytes: 0:'a'(1), 1:'😀'(4), 5:'b'(1), 6:'\r'(1), 7:'\n'(1), 8:'ç'(2) (len=10)
        # Line 0 UTF-16: 0:'a'(1), 1:'😀'(2), 3:'b'(1), 4:EOL
        # Line 1 UTF-16: 0:'ç'(1), 1:EOF
        text = "a\U0001f600b\r\n\u00e7"
        smap = SourceMap(text)

        self.assertEqual(smap.line_count, 2)
        self.assertEqual(smap.newline_kind, "crlf")

        expected_boundaries = [
            # (cp, utf8_byte, utf8_pos, utf16_pos, utf32_pos)
            (0, 0, (0, 0), (0, 0), (0, 0)),
            (1, 1, (0, 1), (0, 1), (0, 1)),
            (2, 5, (0, 5), (0, 3), (0, 2)),
            (3, 6, (0, 6), (0, 4), (0, 3)),
            (5, 8, (1, 0), (1, 0), (1, 0)),
            (6, 10, (1, 2), (1, 1), (1, 1)),
        ]

        for cp, byte_off, pos8, pos16, pos32 in expected_boundaries:
            self.assertEqual(smap.to_utf8_offset(cp), byte_off)
            self.assertEqual(smap.from_utf8_offset(byte_off), cp)
            self.assertEqual(smap.to_position(cp, "utf-8"), pos8)
            self.assertEqual(smap.to_position(cp, "utf-16"), pos16)
            self.assertEqual(smap.to_position(cp, "utf-32"), pos32)
            self.assertEqual(smap.from_position(*pos8, "utf-8"), cp)
            self.assertEqual(smap.from_position(*pos16, "utf-16"), cp)
            self.assertEqual(smap.from_position(*pos32, "utf-32"), cp)

        # Span for 'b' is [2, 3), UTF-8 [5, 6), UTF-16 (0, 3)-(0, 4).
        b_span = smap.span(2, 3)
        self.assertEqual(smap.slice(b_span), "b")
        self.assertEqual(smap.to_utf8_offset(b_span.start), 5)
        self.assertEqual(smap.to_utf8_offset(b_span.end), 6)
        self.assertEqual(smap.to_position(b_span.start, "utf-16"), (0, 3))
        self.assertEqual(smap.to_position(b_span.end, "utf-16"), (0, 4))

        # Interior emoji byte offset 2, UTF-16 surrogate split col 2, and CRLF interior must fail.
        for bad_byte in (2, 3, 4, 7, 9):
            with self.assertRaises(InvalidOffsetError):
                smap.from_utf8_offset(bad_byte)

        with self.assertRaises(InvalidPositionError):
            smap.from_position(0, 2, "utf-16")
        with self.assertRaises(InvalidPositionError):
            smap.from_position(0, 2, "utf-8")
        with self.assertRaises(InvalidPositionError):
            smap.from_position(1, 1, "utf-8")

        # Offset 4 sits between '\r' and '\n' (split CRLF).
        with self.assertRaises(InvalidOffsetError):
            smap.to_utf8_offset(4)
        with self.assertRaises(InvalidPositionError):
            smap.to_position(4, "utf-16")
        with self.assertRaises(InvalidSpanError):
            smap.span(3, 4)
        with self.assertRaises(InvalidSpanError):
            smap.span(4, 5)

        # Complete CRLF span [3, 5) is legal.
        crlf_span = smap.span(3, 5)
        self.assertEqual(smap.slice(crlf_span), "\r\n")

    def test_empty_eof_and_trailing_newline(self) -> None:
        empty = SourceMap("")
        self.assertEqual(empty.line_count, 1)
        self.assertEqual(empty.newline_kind, "none")
        eof_empty = empty.span(0, 0)
        self.assertTrue(eof_empty.is_empty)
        self.assertEqual(empty.slice(eof_empty), "")
        self.assertEqual(empty.to_position(0, "utf-16"), (0, 0))
        self.assertEqual(empty.from_position(0, 0, "utf-16"), 0)
        self.assertEqual(empty.to_utf8_offset(0), 0)
        self.assertEqual(empty.from_utf8_offset(0), 0)
        with self.assertRaises(InvalidPositionError):
            empty.from_position(0, 1, "utf-16")
        with self.assertRaises(InvalidPositionError):
            empty.from_position(1, 0, "utf-16")

        trailing = SourceMap("x\n")
        self.assertEqual(trailing.line_count, 2)
        self.assertEqual(trailing.newline_kind, "lf")
        # End of line 0 before '\n' vs EOF on trailing empty line 1.
        self.assertEqual(trailing.to_position(1, "utf-16"), (0, 1))
        self.assertEqual(trailing.to_position(2, "utf-16"), (1, 0))
        self.assertEqual(trailing.from_position(0, 1, "utf-16"), 1)
        self.assertEqual(trailing.from_position(1, 0, "utf-16"), 2)
        self.assertEqual(trailing.slice(trailing.span(2, 2)), "")
        with self.assertRaises(InvalidPositionError):
            trailing.from_position(0, 2, "utf-16")
        with self.assertRaises(InvalidPositionError):
            trailing.from_position(1, 1, "utf-16")
        with self.assertRaises(InvalidPositionError):
            trailing.from_position(2, 0, "utf-16")

    def test_multiline_span_preserves_raw_text(self) -> None:
        text = "first\r\nsecond\r\nthird"
        smap = SourceMap(text)
        self.assertEqual(smap.line_count, 3)
        self.assertEqual(smap.newline_kind, "crlf")

        span = smap.span(2, 16)
        raw = smap.slice(span)
        self.assertEqual(raw, "rst\r\nsecond\r\nt")
        self.assertIn("\r\n", raw)
        self.assertEqual(smap.to_position(span.start, "utf-16"), (0, 2))
        self.assertEqual(smap.to_position(span.end, "utf-16"), (2, 1))

    def test_combining_mark_tab_and_lone_cr(self) -> None:
        # "e\u0301\tx\ry" -> 'e' (0), '\u0301' (1), '\t' (2), 'x' (3), '\r' (4), 'y' (5)
        text = "e\u0301\tx\ry"
        smap = SourceMap(text)
        self.assertEqual(smap.line_count, 2)
        self.assertEqual(smap.newline_kind, "cr")

        # Combining mark is its own scalar & UTF-16 unit; tab is 1 unit (not 4 or 8).
        self.assertEqual(smap.to_position(0, "utf-16"), (0, 0))
        self.assertEqual(smap.to_position(1, "utf-16"), (0, 1))
        self.assertEqual(smap.to_position(2, "utf-16"), (0, 2))
        self.assertEqual(smap.to_position(3, "utf-16"), (0, 3))
        self.assertEqual(smap.to_position(4, "utf-16"), (0, 4))
        self.assertEqual(smap.to_position(5, "utf-16"), (1, 0))
        self.assertEqual(smap.to_position(6, "utf-16"), (1, 1))

        # UTF-8 widths: 'e'=1, '\u0301'=2, '\t'=1, 'x'=1, '\r'=1, 'y'=1
        self.assertEqual(smap.to_utf8_offset(1), 1)
        self.assertEqual(smap.to_utf8_offset(2), 3)
        self.assertEqual(smap.to_utf8_offset(3), 4)
        self.assertEqual(smap.to_utf8_offset(5), 6)
        self.assertEqual(smap.slice(smap.span(0, 2)), "e\u0301")
        self.assertEqual(smap.slice(smap.span(2, 3)), "\t")
        self.assertEqual(smap.slice(smap.span(5, 6)), "y")

        # U+2028 / U+2029 are NOT wire line boundaries.
        ls_map = SourceMap("a\u2028b\u2029c")
        self.assertEqual(ls_map.line_count, 1)
        self.assertEqual(ls_map.newline_kind, "none")

    def test_invalid_span_never_clamped(self) -> None:
        smap = SourceMap("ab\r\ncd")
        # Negative, reversed, overrun, and split-CRLF (offset 3 sits between '\r' and '\n').
        for start, end in ((-1, 1), (2, 1), (0, 7), (7, 7), (2, 3), (3, 4)):
            with self.assertRaises(InvalidSpanError):
                smap.span(start, end)
        with self.assertRaises(InvalidSpanError):
            SourceSpan(-1, 0)
        with self.assertRaises(InvalidSpanError):
            SourceSpan(2, 1)
        with self.assertRaises(InvalidSpanError):
            SourceSpan(True, 2)  # type: ignore[arg-type]

        # slice validates against map bounds and CRLF boundaries even for a prebuilt SourceSpan.
        with self.assertRaises(InvalidSpanError):
            smap.slice(SourceSpan(0, 100))
        with self.assertRaises(InvalidSpanError):
            smap.slice(SourceSpan(2, 3))

        # Invalid positions and encodings never clamp.
        for bad_line, bad_col in ((-1, 0), (0, -1), (0, 3), (1, 3), (2, 0)):
            with self.assertRaises(InvalidPositionError):
                smap.from_position(bad_line, bad_col, "utf-16")
        with self.assertRaises(InvalidPositionError):
            smap.to_position(-1, "utf-16")
        with self.assertRaises(InvalidPositionError):
            smap.to_position(7, "utf-16")
        with self.assertRaises(InvalidPositionError):
            smap.to_position(0, "latin-1")  # type: ignore[arg-type]
        with self.assertRaises(InvalidPositionError):
            smap.from_position(0, 0, "latin-1")  # type: ignore[arg-type]
        with self.assertRaises(InvalidOffsetError):
            smap.from_utf8_offset(-1)
        with self.assertRaises(InvalidOffsetError):
            smap.from_utf8_offset(99)

    def test_unpaired_surrogate_rejected(self) -> None:
        for bad_text in ("ok\ud800bad", "\udfff", "a\ud83db"):
            with self.assertRaises(InvalidSourceTextError):
                SourceMap(bad_text)

    def test_from_python_pos_and_mixed_newlines(self) -> None:
        smap = SourceMap("line1\nline2\r\nline3")
        self.assertEqual(smap.newline_kind, "mixed")
        self.assertEqual(smap.from_python_pos(1, 0), 0)
        self.assertEqual(smap.from_python_pos(1, 5), 5)
        self.assertEqual(smap.from_python_pos(2, 0), 6)
        self.assertEqual(smap.from_python_pos(3, 2), 15)
        with self.assertRaises(InvalidPositionError):
            smap.from_python_pos(0, 0)
        with self.assertRaises(InvalidPositionError):
            smap.from_python_pos(4, 0)
        with self.assertRaises(InvalidPositionError):
            smap.from_python_pos(1, 6)

    def test_spans_module_has_zero_disallowed_imports(self) -> None:
        spans_path = PYTHON_DIR / "frappe_engine" / "diagnostics" / "spans.py"
        tree = ast.parse(spans_path.read_text(encoding="utf-8"))
        imported: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        allowed_stdlib = {"__future__", "bisect", "dataclasses", "typing"}
        self.assertTrue(
            imported.issubset(allowed_stdlib),
            f"Unexpected imports in spans.py: {imported - allowed_stdlib}",
        )


if __name__ == "__main__":
    unittest.main()

"""Unit & contract tests for inline comment suppression (Plan 03-A.1)."""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from frappe_engine.diagnostics.facts.comments import CommentFact, extract_python_comments
from frappe_engine.spans import SourceMap
from frappe_engine.diagnostics.suppression import (
    DirectiveKind,
    build_suppression_index,
    parse_inline_suppressions,
)
from frappe_engine.models import SourceLanguage

KNOWN_RULES = frozenset({"FR-SEC-001", "FR-TX-001", "FR-PF-001", "FR-CR-008"})
KNOWN_UPSTREAM = frozenset(
    {"frappe-manual-commit", "frappe-cur-frm-usage", "frappe-missing-translate-function-js"}
)


class TestInlineSuppression(unittest.TestCase):
    def test_python_trailing_and_standalone_canonical_and_nosemgrep(self) -> None:
        code = (
            "# nosemgrep: frappe-manual-commit\n"
            "frappe.db.commit()\n"
            "frappe.db.sql(query)  # nosemgrep\n"
            "frappe.get_doc('Customer', name)  # frappe-ignore: FR-PF-001, FR-TX-001\n"
            "frappe.db.commit()  # Required boundary; nosemgrep: frappe-manual-commit -- ok\n"
        )
        smap = SourceMap(code)
        comments = extract_python_comments(code, smap)
        idx = build_suppression_index(
            code,
            SourceLanguage.PYTHON,
            comments,
            smap,
            known_rule_ids=KNOWN_RULES,
            known_upstream_ids=KNOWN_UPSTREAM,
        )
        # Line 1 standalone targets line 2 (1-based)
        self.assertTrue(idx.is_upstream_suppressed(("frappe-manual-commit",), 2))
        self.assertFalse(idx.is_upstream_suppressed(("frappe-manual-commit",), 1))
        self.assertFalse(idx.is_canonically_suppressed("FR-TX-001", (2,)))

        # Line 3 trailing bare nosemgrep targets line 3 (upstream only, not canonical)
        self.assertTrue(idx.is_upstream_suppressed(("frappe-manual-commit",), 3))
        self.assertFalse(idx.is_canonically_suppressed("FR-SEC-001", (3,)))

        # Line 4 trailing multi-code canonical frappe-ignore targets line 4
        self.assertTrue(idx.is_canonically_suppressed("FR-PF-001", (4,)))
        self.assertTrue(idx.is_canonically_suppressed("FR-TX-001", (4,)))
        self.assertFalse(idx.is_canonically_suppressed("FR-SEC-001", (4,)))

        # Line 5 semicolon-separated directive with -- reason
        self.assertTrue(idx.is_upstream_suppressed(("frappe-manual-commit",), 5))

    def test_standalone_comment_does_not_skip_blank_line_or_target_eof(self) -> None:
        code = (
            "# frappe-ignore: FR-TX-001\n"
            "\n"
            "frappe.db.commit()\n"
            "# frappe-ignore: FR-TX-001"
        )
        smap = SourceMap(code)
        comments = extract_python_comments(code, smap)
        idx = build_suppression_index(
            code,
            SourceLanguage.PYTHON,
            comments,
            smap,
            known_rule_ids=KNOWN_RULES,
            known_upstream_ids=KNOWN_UPSTREAM,
        )
        # Targets line 2 (the blank line), NOT line 3
        self.assertTrue(idx.is_canonically_suppressed("FR-TX-001", (2,)))
        self.assertFalse(idx.is_canonically_suppressed("FR-TX-001", (3,)))
        # EOF standalone comment has no target
        self.assertFalse(idx.is_canonically_suppressed("FR-TX-001", (4,)))
        self.assertFalse(idx.is_canonically_suppressed("FR-TX-001", (5,)))

    def test_javascript_line_and_block_comments(self) -> None:
        code = (
            "// frappe-ignore: FR-CR-008\n"
            "cur_frm.refresh();\n"
            "/*\n"
            " * explanatory note\n"
            " * nosemgrep: frappe-cur-frm-usage\n"
            " */\n"
            "cur_frm.reload_doc();\n"
            "/* frappe-ignore: FR-CR-008 */ cur_frm.save();\n"
        )
        smap = SourceMap(code)
        c1_start = code.index("// frappe-ignore")
        c1_end = code.index("\n")
        c2_start = code.index("/*\n")
        c2_end = code.index("*/\n") + 2
        c3_start = code.index("/* frappe-ignore")
        c3_end = code.index("*/ cur_frm") + 2
        comments = (
            CommentFact(span=smap.span(c1_start, c1_end), text=code[c1_start:c1_end], is_block=False),
            CommentFact(span=smap.span(c2_start, c2_end), text=code[c2_start:c2_end], is_block=True),
            CommentFact(span=smap.span(c3_start, c3_end), text=code[c3_start:c3_end], is_block=True),
        )
        idx = build_suppression_index(
            code,
            SourceLanguage.JAVASCRIPT,
            comments,
            smap,
            known_rule_ids=KNOWN_RULES,
            known_upstream_ids=KNOWN_UPSTREAM,
        )
        self.assertTrue(idx.is_canonically_suppressed("FR-CR-008", (2,)))
        self.assertTrue(idx.is_upstream_suppressed(("frappe-cur-frm-usage",), 7))
        # Block comment before code on same line targets line 8
        self.assertTrue(idx.is_canonically_suppressed("FR-CR-008", (8,)))

    def test_malformed_unknown_quoted_and_strict_json_cases(self) -> None:
        code = (
            "x = 1  # frappe-ignore\n"
            "x = 2  # nosemgrep:\n"
            "x = 3  # nosemgrep: frappe-manual-commit,\n"
            "x = 4  # frappe-ignore: fr-tx-001\n"
            "x = 5  # example: 'nosemgrep'\n"
            "x = 6  # frappe-ignore: FR-TX-001, FR-UNKNOWN-999\n"
            "x = 7  # frappe-ignore: FR-TX-*\n"
        )
        smap = SourceMap(code)
        comments = extract_python_comments(code, smap)
        parsed = parse_inline_suppressions(
            code,
            SourceLanguage.PYTHON,
            comments,
            smap,
            known_rule_ids=KNOWN_RULES,
            known_upstream_ids=KNOWN_UPSTREAM,
        )
        idx = build_suppression_index(
            code,
            SourceLanguage.PYTHON,
            comments,
            smap,
            known_rule_ids=KNOWN_RULES,
            known_upstream_ids=KNOWN_UPSTREAM,
        )
        # Lines 1..5 and 7 must NOT suppress anything
        for line_no in (1, 2, 3, 4, 5, 7):
            self.assertFalse(idx.is_canonically_suppressed("FR-TX-001", (line_no,)))
            self.assertFalse(idx.is_upstream_suppressed(("frappe-manual-commit",), line_no))
        # Line 6: known FR-TX-001 applies; FR-UNKNOWN-999 recorded as unknown
        self.assertTrue(idx.is_canonically_suppressed("FR-TX-001", (6,)))
        self.assertEqual([u[0] for u in parsed.unknown_selectors], ["FR-UNKNOWN-999"])
        self.assertGreaterEqual(len(parsed.malformed_spans), 4)

        # Strict JSON has no comments
        json_code = '{"a": "// frappe-ignore: FR-TX-001"}'
        json_smap = SourceMap(json_code)
        json_parsed = parse_inline_suppressions(
            json_code, SourceLanguage.JSON, (), json_smap, known_rule_ids=KNOWN_RULES
        )
        self.assertEqual(json_parsed.directives, ())
        self.assertEqual(DirectiveKind.CANONICAL.value, "frappe-ignore")

    def test_lone_cr_line_endings_anchor_correctly(self) -> None:
        # Standalone comment on line 1 (lone CR) should target line 2;
        # trailing comment on line 3 should target line 3 (not leak across \r).
        code = "# frappe-ignore: FR-TX-001\rfrappe.db.commit()\rfrappe.db.rollback()  # frappe-ignore: FR-PF-001\r"
        smap = SourceMap(code)
        c1_start = 0
        c1_end = code.index("\r")
        c2_start = code.index("# frappe-ignore: FR-PF-001")
        c2_end = code.rindex("\r")
        comments = (
            CommentFact(span=smap.span(c1_start, c1_end), text=code[c1_start:c1_end], is_block=False),
            CommentFact(span=smap.span(c2_start, c2_end), text=code[c2_start:c2_end], is_block=False),
        )
        idx = build_suppression_index(
            code,
            SourceLanguage.PYTHON,
            comments,
            smap,
            known_rule_ids=KNOWN_RULES,
            known_upstream_ids=KNOWN_UPSTREAM,
        )
        self.assertTrue(idx.is_canonically_suppressed("FR-TX-001", (2,)))
        self.assertFalse(idx.is_canonically_suppressed("FR-TX-001", (1,)))
        self.assertTrue(idx.is_canonically_suppressed("FR-PF-001", (3,)))


if __name__ == "__main__":
    unittest.main()

"""TDD unit tests for the deterministic ordered patches.txt grammar (C06)."""

from __future__ import annotations

import pathlib
import sys
import unittest

PYTHON_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))

from frappe_engine.diagnostics.spans import SourceMap
from frappe_engine.patches import PatchDocument, PatchEntry, PatchPhase, parse_patches_document


class TestPatchesGrammar(unittest.TestCase):
    """Verify ordered sections, legacy files, inline execute:, duplicates, comments, and CRLF/BOM."""

    def test_mixed_sections_inline_duplicates_comments_and_spans(self) -> None:
        text = (
            "# top comment\n"
            "[pre_model_sync]\n"
            "my_app.patches.v1.p1 # trailing note\n"
            "execute:frappe.reload_doc('core', 'doctype', 'todo')\n"
            "\n"
            "[post_model_sync]\n"
            "my_app.patches.v1.p1\n"
            "my_app.patches.v1.p2 #2025-01-01\n"
            "my_app.patches.v1.p2 #2025-02-01\n"
        )
        doc = parse_patches_document(text)
        self.assertIsInstance(doc, PatchDocument)
        self.assertEqual(doc.issues, ())
        self.assertTrue(doc.has_sections)

        # Ordered entries preserved including duplicates.
        self.assertEqual(len(doc.entries), 5)
        e0, e1, e2, e3, e4 = doc.entries
        self.assertEqual(e0.phase, PatchPhase.PRE_MODEL_SYNC)
        self.assertEqual(e0.module_identity, "my_app.patches.v1.p1")
        self.assertEqual(e0.execution_key, "my_app.patches.v1.p1")
        self.assertFalse(e0.is_inline)

        self.assertEqual(e1.phase, PatchPhase.PRE_MODEL_SYNC)
        self.assertTrue(e1.is_inline)
        self.assertIsNone(e1.module_identity)
        self.assertTrue(e1.execution_key.startswith("execute:"))

        self.assertEqual(e2.phase, PatchPhase.POST_MODEL_SYNC)
        self.assertEqual(e2.module_identity, "my_app.patches.v1.p1")
        self.assertEqual(e2.ordinal, 2)

        # Suffixes distinguish execution keys while preserving shared module_identity.
        self.assertEqual(e3.module_identity, "my_app.patches.v1.p2")
        self.assertEqual(e4.module_identity, "my_app.patches.v1.p2")
        self.assertNotEqual(e3.execution_key, e4.execution_key)

        # Exact lossless spans verified via SourceMap.
        smap = SourceMap(text)
        self.assertEqual(smap.slice(e0.span), "my_app.patches.v1.p1")
        self.assertEqual(smap.slice(e1.span), "execute:frappe.reload_doc('core', 'doctype', 'todo')")

        # Comments include top comment and trailing note.
        self.assertGreaterEqual(len(doc.comments), 2)
        self.assertEqual(smap.slice(doc.comments[0].span), "# top comment")

    def test_legacy_sectionless_file_with_bom_and_crlf(self) -> None:
        text = "\ufeffmy_app.patches.a\r\nmy_app.patches.b\r\n"
        doc = parse_patches_document(text)
        self.assertFalse(doc.has_sections)
        self.assertEqual(doc.issues, ())
        self.assertEqual([e.phase for e in doc.entries], [PatchPhase.LEGACY, PatchPhase.LEGACY])
        self.assertEqual([e.module_identity for e in doc.entries], ["my_app.patches.a", "my_app.patches.b"])
        smap = SourceMap(text)
        self.assertEqual(smap.slice(doc.entries[0].span), "my_app.patches.a")
        self.assertEqual(smap.slice(doc.entries[1].span), "my_app.patches.b")

    def test_invalid_section_header_and_mixed_pre_section_entries_reported(self) -> None:
        text = (
            "my_app.patches.before_section\n"
            "[invalid_phase]\n"
            "my_app.patches.after_invalid\n"
        )
        doc = parse_patches_document(text)
        reasons = {issue.reason for issue in doc.issues}
        self.assertIn("invalid_section_header", reasons)
        self.assertEqual(len(doc.entries), 2)
        self.assertIsInstance(doc.entries[0], PatchEntry)


if __name__ == "__main__":
    unittest.main()

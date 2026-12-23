"""Unit tests for private prospective overlay proof engine (Plan 05.1, WP-04-B)."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from frappe_engine.diagnostics.prospective import (
    MAX_EDIT_TARGETS,
    FileEdit,
    ProspectiveStatus,
    ProspectiveValidator,
    TextReplacement,
    apply_text_replacements,
)
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.diagnostics.spans import SourceSpan
from frappe_engine.models import SourceLanguage
from frappe_engine.queries import OverlayRegistry, SemanticQueryService
from frappe_engine.storage.sqlite_store import AppRow, DocTypeRow, FileContribution, FileRow, SqliteStore


class TestProspectiveProof(unittest.TestCase):
    def setUp(self) -> None:
        self.svc = ValidationService()
        self.validator = ProspectiveValidator(self.svc)

    def test_clean_local_fix_is_proven(self) -> None:
        orig = 'frappe.throw("Invalid invoice")\n'
        # Replace `"Invalid invoice"` with `_("Invalid invoice")`
        start = orig.index('"Invalid invoice"')
        end = start + len('"Invalid invoice"')
        edit = FileEdit(
            file_path="/b/apps/my_app/my_app/a.py",
            language=SourceLanguage.PYTHON,
            original_text=orig,
            replacements=(TextReplacement(SourceSpan(start, end), '_("Invalid invoice")'),),
            app_name="my_app",
            rel_path="my_app/a.py",
        )
        proof = self.validator.verify_edit("FR-UX-001", (edit,))
        self.assertEqual(proof.status, ProspectiveStatus.PROVEN)
        self.assertTrue(proof.target_eliminated)
        self.assertEqual(proof.new_syntax_errors, ())
        self.assertEqual(proof.regressions, ())

    def test_fix_introducing_syntax_error_is_rejected(self) -> None:
        orig = 'frappe.throw("Invalid invoice")\n'
        start = orig.index('"Invalid invoice"')
        end = start + len('"Invalid invoice"')
        # Broken syntax: missing closing paren
        edit = FileEdit(
            file_path="/b/apps/my_app/my_app/a.py",
            language=SourceLanguage.PYTHON,
            original_text=orig,
            replacements=(TextReplacement(SourceSpan(start, end), '_("Invalid invoice"'),),
            app_name="my_app",
            rel_path="my_app/a.py",
        )
        proof = self.validator.verify_edit("FR-UX-001", (edit,))
        self.assertEqual(proof.status, ProspectiveStatus.REGRESSION)
        self.assertGreaterEqual(len(proof.new_syntax_errors), 1)

    def test_fix_introducing_new_diagnostic_regression_is_rejected(self) -> None:
        orig = 'frappe.throw("Invalid invoice")\n'
        start = orig.index('"Invalid invoice"')
        end = start + len('"Invalid invoice"')
        # Replaces FR-UX-001 with FR-TR-004 (f-string inside _()) -> regression!
        edit = FileEdit(
            file_path="/b/apps/my_app/my_app/a.py",
            language=SourceLanguage.PYTHON,
            original_text=orig,
            replacements=(TextReplacement(SourceSpan(start, end), '_(f"Invalid {x}")'),),
            app_name="my_app",
            rel_path="my_app/a.py",
        )
        proof = self.validator.verify_edit("FR-UX-001", (edit,))
        self.assertEqual(proof.status, ProspectiveStatus.REGRESSION)
        self.assertTrue(any(f.rule_id == "FR-TR-004" for f in proof.regressions))

    def test_private_isolation_never_mutates_sqlite_or_live_overlays(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = SqliteStore(pathlib.Path(tmp) / "iso.sqlite")
            try:
                store.upsert_app(AppRow("my_app", "my_app", "/b/apps/my_app", "custom", None, 0))
                fp = "/b/apps/my_app/my_app/a.py"
                store.upsert_file_contribution(
                    FileContribution(file=FileRow(fp, "my_app", "python", "my_app/a.py", 1, 1, 1, 30, "orig-dig"))
                )
                live_overlays = OverlayRegistry()
                qsvc = SemanticQueryService(store, overlays=live_overlays)
                pv = ProspectiveValidator(self.svc, query_service=qsvc)

                orig = 'frappe.throw("Hello")\n'
                s = orig.index('"Hello"')
                edit = FileEdit(
                    file_path=fp,
                    language=SourceLanguage.PYTHON,
                    original_text=orig,
                    replacements=(TextReplacement(SourceSpan(s, s + 7), '_("Hello")'),),
                    app_name="my_app",
                    rel_path="my_app/a.py",
                )
                proof = pv.verify_edit("FR-UX-001", (edit,))
                self.assertEqual(proof.status, ProspectiveStatus.PROVEN)
                # SQLite and live_overlays remain completely untouched!
                self.assertEqual(live_overlays.masked_paths(), frozenset())
                self.assertEqual(store.get_file_stat_map()[fp][4], "orig-dig")
            finally:
                store.close()

    def test_exceeds_target_bounds_and_overlapping_replacements_rejected(self) -> None:
        edits = tuple(
            FileEdit(f"/b/f{i}.py", SourceLanguage.PYTHON, "x = 1\n", ())
            for i in range(MAX_EDIT_TARGETS + 1)
        )
        proof = self.validator.verify_edit("FR-UX-001", edits)
        self.assertEqual(proof.status, ProspectiveStatus.EXCEEDS_BOUNDS)
        self.assertTrue(proof.needs_confirmation)

        with self.assertRaises(ValueError):
            apply_text_replacements(
                "abcdef",
                (
                    TextReplacement(SourceSpan(1, 4), "X"),
                    TextReplacement(SourceSpan(3, 5), "Y"),
                ),
            )


if __name__ == "__main__":
    unittest.main()

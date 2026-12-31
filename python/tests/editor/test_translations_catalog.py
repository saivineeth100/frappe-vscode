"""Unit tests for Task 08.4 (F079): Source Translation Catalogue Tooling."""

from __future__ import annotations

import os
import tempfile
import unittest

from frappe_engine.source_catalogs import (
    lookup_translation_entries,
    parse_translation_csv,
    validate_translation_placeholders,
)


class TestTranslationsCatalog(unittest.TestCase):
    def test_f079_parse_2_and_3_column_csv_preserving_provenance_and_duplicates(self) -> None:
        csv_text = (
            '"Submit","Absenden"\n'
            '"Submit","Einreichen","Form Button"\n'
            '"Submit","Senden","Form Button"\n'
            '"Line 1\nLine 2","Zeile 1\nZeile 2"\n'
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "de.csv")
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(csv_text)

            entries = parse_translation_csv(path, authorized_roots=(tmp,), language="de", app_name="demo_app")
            self.assertEqual(len(entries), 4)
            self.assertEqual(entries[0].source_text, "Submit")
            self.assertEqual(entries[0].translated_text, "Absenden")
            self.assertIsNone(entries[0].context)
            self.assertEqual(entries[1].context, "Form Button")
            # Duplicate context entry preserved (never silently collapsed)
            self.assertEqual(entries[2].context, "Form Button")
            self.assertTrue(entries[2].is_duplicate)
            # Multiline quoted entry preserved
            self.assertEqual(entries[3].source_text, "Line 1\nLine 2")

            matches = lookup_translation_entries(entries, "Submit", context="Form Button")
            self.assertEqual(len(matches), 2)

    def test_f079_placeholder_identity_and_multiplicity_validation(self) -> None:
        ok = validate_translation_placeholders(
            "Hello {0}, you have {1} items",
            "Hallo {1} Artikel für {0}",
        )
        self.assertTrue(ok.valid)

        missing = validate_translation_placeholders(
            "Invoice {0} for {customer}",
            "Rechnung {0}",
        )
        self.assertFalse(missing.valid)
        self.assertIn("{customer}", missing.missing_placeholders)

        extra = validate_translation_placeholders(
            "Total: %s",
            "Summe: %s (%s)",
        )
        self.assertFalse(extra.valid)
        self.assertIn("%s", extra.extra_placeholders)


import pathlib as _tr_pathlib
import tempfile as _tr_tmp


class TestTranslationsLookupRoute(unittest.TestCase):
    def test_f079_translations_lookup_route_parses_csv_and_detects_placeholder_mismatch(self) -> None:
        from frappe_engine.bench_graph import FrappeEngine
        from frappe_lsp.editor_handlers import handle_translations_lookup

        with _tr_tmp.TemporaryDirectory() as tmp:
            bench = _tr_pathlib.Path(tmp) / "bench"
            (bench / "sites").mkdir(parents=True)
            (bench / "sites" / "apps.txt").write_text("demo_app\n", encoding="utf-8")
            (bench / "sites" / "common_site_config.json").write_text("{}", encoding="utf-8")
            trans_dir = bench / "apps" / "demo_app" / "demo_app" / "translations"
            trans_dir.mkdir(parents=True)
            (bench / "apps" / "demo_app" / "demo_app" / "hooks.py").write_text(
                'app_name = "demo_app"\n', encoding="utf-8"
            )
            (trans_dir / "de.csv").write_text(
                '"Hello {0}","Hallo"\n"Save","Speichern"\n',
                encoding="utf-8",
            )
            engine = FrappeEngine(storage_dir=str(_tr_pathlib.Path(tmp) / "cache"))
            engine.initialize([str(bench)], configured_bench_path=str(bench))

            res = handle_translations_lookup(engine, {"sourceText": "Hello {0}"})
            self.assertTrue(res["ok"])
            self.assertEqual(len(res["matches"]), 1)
            self.assertEqual(res["matches"][0]["locale"], "de")
            self.assertEqual(len(res["placeholderMismatches"]), 1)

if __name__ == "__main__":
    unittest.main()

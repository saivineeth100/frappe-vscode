"""Differential Semgrep parity tests against read-only upstream fixtures (Task 06.5)."""

from __future__ import annotations

import csv
import hashlib
import pathlib
import unittest

from frappe_engine.diagnostics.context import ValidationRequest
from frappe_engine.diagnostics.models import IssueReason
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.models import (
    AnalysisSource,
    SnippetRevision,
    SourceLanguage,
    digest_source_text,
)
from frappe_lsp.diagnostic_mapping import classify_language, classify_source_role

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
UPSTREAM_ROOT = REPO_ROOT / "plans" / "test-inputs" / "upstream"
UPSTREAM_MANIFEST = REPO_ROOT / "plans" / "tracking" / "upstream-fixture-manifest.csv"


class TestSemgrepDifferentialParity(unittest.TestCase):
    """Verify upstream fixture integrity and canonical FR-* parity on upstream test files."""

    def test_upstream_fixture_manifest_hashes_are_intact(self) -> None:
        self.assertTrue(UPSTREAM_MANIFEST.is_file(), f"Missing {UPSTREAM_MANIFEST}")
        with UPSTREAM_MANIFEST.open("r", encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.assertGreater(len(rows), 10)
        for row in rows:
            rel = row["bundled_relative_path"]
            expected_sha = row["sha256"]
            fpath = UPSTREAM_ROOT / rel
            self.assertTrue(fpath.is_file(), f"Missing upstream fixture: {rel}")
            actual_sha = hashlib.sha256(fpath.read_bytes()).hexdigest()
            self.assertEqual(actual_sha, expected_sha, f"Checksum drift in read-only fixture {rel}")

    def test_upstream_semgrep_source_fixtures_produce_expected_canonical_rules(self) -> None:
        service = ValidationService()
        expected_by_fixture: dict[str, set[str]] = {
            "rules/ux.py": {"FR-UX-001"},
            "rules/ux.js": {"FR-UX-001", "FR-UX-002"},
            "rules/translate.py": {"FR-TR-001", "FR-TR-003", "FR-TR-004", "FR-TR-006"},
            "rules/translate.js": {"FR-TR-001", "FR-TR-003", "FR-TR-005"},
            "rules/code_quality.py": {"FR-SEC-004"},
            "rules/security/rce.py": {"FR-SEC-012"},
            "rules/security/whitelisted.py": {"FR-SEC-015", "FR-TX-001"},
            "rules/frappe_correctness.py": {"FR-CR-001", "FR-CR-002", "FR-SEC-002", "FR-TX-003"},
            "rules/frappe_correctness.js": {"FR-CR-009"},
            "rules/hooks.py": {"FR-HK-014"},
            "rules/report.py": {"FR-RP-001"},
        }

        for rel, expected_ids in expected_by_fixture.items():
            fpath = UPSTREAM_ROOT / rel
            self.assertTrue(fpath.is_file(), f"Missing fixture {rel}")
            text = fpath.read_text(encoding="utf-8")
            lang = classify_language(str(fpath))
            assert lang is not None
            from frappe_engine.models import DiskRevision

            digest = digest_source_text(text)
            src = AnalysisSource(
                canonical_path=str(fpath),
                origin="disk",
                language=lang,
                text=text,
                revision=DiskRevision(
                    canonical_path=str(fpath),
                    dev=0,
                    ino=0,
                    mtime_ns=0,
                    size_bytes=len(text.encode("utf-8")),
                    byte_digest=digest,
                    text_digest=digest,
                ),
                source_generation=0,
            )
            res = service.validate(
                ValidationRequest(
                    source=src,
                    app_name="my_app",
                    rel_path=rel,
                    source_role=classify_source_role(rel, lang),
                )
            )
            # Zero internal rule crashes or malformed outputs across all upstream fixtures.
            rule_errors = [
                i
                for i in res.issues
                if i.reason in (IssueReason.RULE_FAILED, IssueReason.INVALID_RULE_OUTPUT)
            ]
            self.assertEqual(rule_errors, [], f"Rule errors in {rel}: {rule_errors}")
            found_ids = {f.rule_id for f in res.findings}
            self.assertTrue(
                bool(found_ids & expected_ids),
                f"Expected at least one of {expected_ids} in {rel}, got {found_ids}",
            )


if __name__ == "__main__":
    unittest.main()

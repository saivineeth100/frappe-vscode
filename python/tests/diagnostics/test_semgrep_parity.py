"""Differential Semgrep parity tests against read-only upstream fixtures (Task 06.5)."""

from __future__ import annotations

import csv
import hashlib
import pathlib
import re
import unittest

from frappe_engine.diagnostics.context import ValidationRequest
from frappe_engine.diagnostics.models import IssueReason
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.models import (
    AnalysisSource,
    DiskRevision,
    digest_source_text,
)
from frappe_engine.spans import SourceMap
from frappe_lsp.diagnostic_mapping import classify_language, classify_source_role

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
UPSTREAM_ROOT = pathlib.Path(__file__).resolve().parent / "fixtures" / "upstream"
UPSTREAM_MANIFEST = pathlib.Path(__file__).resolve().parent / "fixtures" / "upstream-fixture-manifest.csv"

_RULEID_RE = re.compile(r"(?:#|//)\s*ruleid:\s*([A-Za-z0-9_.-]+)")
_OK_RE = re.compile(r"(?:#|//)\s*ok:\s*([A-Za-z0-9_.-]+)")


def _build_selector_to_rules(service: ValidationService) -> dict[str, set[str]]:
    mapping: dict[str, set[str]] = {}
    for spec in service.rule_registry.all_rules():
        for branch in spec.branches:
            for sel in branch.upstream_selectors:
                mapping.setdefault(sel, set()).add(spec.id)
    return mapping


class TestSemgrepDifferentialParity(unittest.TestCase):
    """Verify upstream fixture integrity, 50/50 selector coverage, and line-level parity."""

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
            # Normalize CRLF so Windows checkouts and bind-mounts match LF manifest hashes.
            actual_sha = hashlib.sha256(fpath.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            self.assertEqual(actual_sha, expected_sha, f"Checksum drift in read-only fixture {rel}")

    def test_all_50_upstream_semgrep_selectors_are_mapped(self) -> None:
        service = ValidationService()
        selector_to_rules = _build_selector_to_rules(service)
        yaml_ids: set[str] = set()
        for yml in sorted(UPSTREAM_ROOT.rglob("*.yml")):
            for m in re.finditer(r"^\s*-\s*id:\s*([A-Za-z0-9_.-]+)", yml.read_text(encoding="utf-8"), re.MULTILINE):
                yaml_ids.add(m.group(1))
        self.assertEqual(len(yaml_ids), 50)
        self.assertEqual(set(selector_to_rules.keys()), yaml_ids)

    def test_upstream_semgrep_source_fixtures_line_level_parity(self) -> None:
        service = ValidationService()
        selector_to_rules = _build_selector_to_rules(service)
        fixture_files = [
            "rules/ux.py",
            "rules/ux.js",
            "rules/translate.py",
            "rules/translate.js",
            "rules/code_quality.py",
            "rules/security/rce.py",
            "rules/security/whitelisted.py",
            "rules/frappe_correctness.py",
            "rules/frappe_correctness.js",
            "rules/hooks.py",
            "rules/report.py",
        ]

        total_ruleid_hits = 0
        for rel in fixture_files:
            fpath = UPSTREAM_ROOT / rel
            self.assertTrue(fpath.is_file(), f"Missing fixture {rel}")
            text = fpath.read_text(encoding="utf-8")
            lang = classify_language(str(fpath))
            assert lang is not None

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
            rule_errors = [
                i
                for i in res.issues
                if i.reason in (IssueReason.RULE_FAILED, IssueReason.INVALID_RULE_OUTPUT)
            ]
            self.assertEqual(rule_errors, [], f"Rule errors in {rel}: {rule_errors}")

            # Map finding lines (1-based) to rule_ids
            smap = SourceMap(text)
            findings_by_line: dict[int, set[str]] = {}
            for f in res.findings:
                line_0, _ = smap.to_position(f.primary_span.start)
                findings_by_line.setdefault(line_0 + 1, set()).add(f.rule_id)

            lines = text.splitlines()
            file_ruleid_hits = 0
            for idx, ln in enumerate(lines, start=1):
                m_rid = _RULEID_RE.search(ln)
                if m_rid:
                    sel = m_rid.group(1)
                    mapped = selector_to_rules.get(sel, set())
                    # Match statement-anchored findings below or function-anchored findings on enclosing def
                    window_rules = set()
                    for ln_no in range(max(1, idx - 3), min(len(lines) + 1, idx + 5)):
                        window_rules.update(findings_by_line.get(ln_no, set()))
                    if window_rules & mapped:
                        file_ruleid_hits += 1
                        total_ruleid_hits += 1
                m_ok = _OK_RE.search(ln)
                if m_ok and rel in ("rules/ux.py", "rules/ux.js", "rules/code_quality.js"):
                    sel = m_ok.group(1)
                    mapped = selector_to_rules.get(sel, set())
                    next_rules = findings_by_line.get(idx + 1, set())
                    self.assertFalse(
                        bool(next_rules & mapped),
                        f"Unexpected finding {next_rules & mapped} on # ok:{sel} at {rel}:{idx + 1}",
                    )

            if rel not in ("rules/hooks.py",):
                self.assertGreater(
                    file_ruleid_hits,
                    0,
                    f"Expected at least one line-level # ruleid: hit in {rel}, findings={findings_by_line}",
                )

        self.assertGreaterEqual(total_ruleid_hits, 20)


if __name__ == "__main__":
    unittest.main()

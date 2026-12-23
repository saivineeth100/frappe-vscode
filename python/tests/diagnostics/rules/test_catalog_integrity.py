"""Plan 04 Exit Gate: 86-rule catalog integrity, zero I/O boundary, and golden fixture smoke."""

from __future__ import annotations

import ast
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))

from frappe_engine.diagnostics.context import ValidationRequest
from frappe_engine.diagnostics.models import ValidationStatus
from frappe_engine.diagnostics.registry import RuleRegistry
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.models import AnalysisSource, BufferRevision, SourceLanguage, digest_source_text

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
RULES_DIR = REPO_ROOT / "python" / "frappe_engine" / "diagnostics" / "rules"
GOLDEN_DIR = REPO_ROOT / "plans" / "test-inputs"


class TestRuleCatalogIntegrity(unittest.TestCase):
    def test_exact_86_rules_74_on_and_12_opt_in(self) -> None:
        reg = RuleRegistry.discover_builtin_rules()
        rules = reg.all_rules()
        self.assertEqual(len(rules), 86, f"Expected 86 rules, got {len(rules)}")
        enabled_on = [r for r in rules if r.default_policy.enabled]
        opt_in = [r for r in rules if not r.default_policy.enabled]
        self.assertEqual(len(enabled_on), 74, f"Expected 74 On rules, got {len(enabled_on)}")
        self.assertEqual(len(opt_in), 12, f"Expected 12 Opt-in rules, got {len(opt_in)}")

        # Every rule has a callable detector and format_message
        for rule in rules:
            self.assertIsNotNone(rule.detector, f"{rule.id} missing detector")
            self.assertIsNotNone(rule.format_message, f"{rule.id} missing format_message")

    def test_zero_io_db_or_transport_imports_in_rules_modules(self) -> None:
        forbidden = {"sqlite3", "os", "shutil", "subprocess", "socket", "http", "urllib", "pygls", "lsprotocol", "storage"}
        for py_file in sorted(RULES_DIR.glob("*.py")):
            tree = ast.parse(py_file.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".")[0]
                        self.assertNotIn(top, forbidden, f"{py_file.name} imports forbidden module {alias.name}")
                elif isinstance(node, ast.ImportFrom):
                    mod = (node.module or "").split(".")[0]
                    self.assertNotIn(mod, forbidden, f"{py_file.name} imports from forbidden module {node.module}")

    def test_golden_fixtures_validate_without_internal_errors(self) -> None:
        if not GOLDEN_DIR.is_dir():
            self.skipTest("plans/test-inputs not present")
        svc = ValidationService()
        ext_to_lang = {
            ".py": SourceLanguage.PYTHON,
            ".js": SourceLanguage.JAVASCRIPT,
            ".json": SourceLanguage.JSON,
        }
        checked = 0
        for p in sorted(GOLDEN_DIR.rglob("*")):
            if not p.is_file():
                continue
            lang = SourceLanguage.PATCHES if p.name == "patches.txt" else ext_to_lang.get(p.suffix)
            if lang is None:
                continue
            try:
                text = p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            src = AnalysisSource(
                canonical_path=str(p),
                origin="live_editor",
                language=lang,
                text=text,
                revision=BufferRevision(1, 1, 1, digest_source_text(text)),
                source_generation=1,
            )
            res = svc.validate(ValidationRequest(source=src, app_name="fixture_app", rel_path=p.name))
            self.assertIn(res.status, (ValidationStatus.COMPLETE, ValidationStatus.PARTIAL))
            checked += 1
        self.assertGreater(checked, 0)


if __name__ == "__main__":
    unittest.main()

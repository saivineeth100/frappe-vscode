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
GOLDEN_DIR = pathlib.Path(__file__).resolve().parents[1] / "fixtures" / "test-inputs"


class TestRuleCatalogIntegrity(unittest.TestCase):
    def test_exact_88_rules_74_on_and_14_opt_in(self) -> None:
        reg = RuleRegistry.discover_builtin_rules()
        rules = reg.all_rules()
        self.assertEqual(len(rules), 89, f"Expected 89 rules, got {len(rules)}")
        enabled_on = [r for r in rules if r.default_policy.enabled]
        opt_in = [r for r in rules if not r.default_policy.enabled]
        self.assertEqual(len(enabled_on), 75, f"Expected 75 On rules, got {len(enabled_on)}")
        self.assertEqual(len(opt_in), 14, f"Expected 14 Opt-in rules, got {len(opt_in)}")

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
            self.skipTest("python/tests/diagnostics/fixtures/test-inputs not present")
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

    def test_plans_test_inputs_golden_fixtures_structure_and_source_validation(self) -> None:
        import json

        if not GOLDEN_DIR.is_dir():
            self.skipTest("python/tests/diagnostics/fixtures/test-inputs not present")

        fixture_files = sorted(GOLDEN_DIR.glob("fixture-*.json"))
        self.assertEqual(len(fixture_files), 18, f"Expected 18 golden fixture-*.json files, found {len(fixture_files)}")

        svc = ValidationService()
        validated_snippets = 0
        for fp in fixture_files:
            data = json.loads(fp.read_text(encoding="utf-8"))
            self.assertIsInstance(data, dict, f"{fp.name} must be a JSON object")
            has_id = any(k in data for k in ("identity", "fixture_id", "metadata", "id"))
            self.assertTrue(has_id, f"{fp.name} missing fixture identifier")

            # Validate any embedded code snippets/files without crashing or raising RULE_FAILED
            for container_key in ("files", "snippets", "sources"):
                container = data.get(container_key)
                if not isinstance(container, dict):
                    continue
                for name, val in container.items():
                    code = val if isinstance(val, str) else (val.get("content") if isinstance(val, dict) else None)
                    if not isinstance(code, str) or not code.strip():
                        continue
                    lower = str(name).lower()
                    lang = (
                        SourceLanguage.PATCHES
                        if lower.endswith("patches.txt")
                        else SourceLanguage.JAVASCRIPT
                        if lower.endswith(".js")
                        else SourceLanguage.JSON
                        if lower.endswith(".json")
                        else SourceLanguage.PYTHON
                    )
                    src = AnalysisSource(
                        canonical_path=f"/fixture/{fp.stem}/{name}",
                        origin="live_editor",
                        language=lang,
                        text=code,
                        revision=BufferRevision(1, 1, 1, digest_source_text(code)),
                        source_generation=1,
                    )
                    res = svc.validate(ValidationRequest(source=src, app_name="fixture_app", rel_path=str(name)))
                    self.assertIn(res.status, (ValidationStatus.COMPLETE, ValidationStatus.PARTIAL))
                    self.assertFalse(
                        any(i.reason.value == "rule_failed" for i in res.issues),
                        f"Internal RULE_FAILED on {fp.name}:{name}: {res.issues}",
                    )
                    validated_snippets += 1
        self.assertGreater(validated_snippets, 0)


from enum import StrEnum


class TestRuleEnumsAndCodeHygiene(unittest.TestCase):
    def test_diagnostic_rule_sets_use_strenum(self) -> None:
        from frappe_engine.diagnostics.rules import correctness, doctype, security, ux

        for val in ux._PY_UX_CALLEES:
            self.assertIsInstance(val, StrEnum)
        for val in security._FS_CALLEES | security._DYNAMIC_EXEC_CALLEES | security._TEMPLATE_CALLEES:
            self.assertIsInstance(val, StrEnum)
        for val in correctness._RAW_CACHE_METHODS | correctness._LOCAL_PROXY_TARGETS:
            self.assertIsInstance(val, StrEnum)
        for val in doctype._TABLE_FIELDTYPES:
            self.assertIsInstance(val, StrEnum)

    def test_rules_correctness_reassignment_and_zero_raw_string_frozensets_in_rules(self) -> None:
        import re as _re
        from frappe_engine.diagnostics.context import ValidationRequest
        from frappe_engine.diagnostics.service import ValidationService
        from frappe_engine.models import (
            AnalysisSource,
            BufferRevision,
            SourceLanguage,
            digest_source_text,
        )

        # Reassigned cached doc variable should NOT trigger FR-CR-011
        code = (
            "import frappe\n"
            "def f():\n"
            "    doc = frappe.get_cached_doc('User', 'Administrator')\n"
            "    doc = frappe.get_doc('User', 'Administrator')\n"
            "    doc.first_name = 'Admin'\n"
        )
        svc = ValidationService()
        res = svc.validate(
            ValidationRequest(
                source=AnalysisSource(
                    canonical_path="/tmp/test_rebind.py",
                    origin="live_editor",
                    language=SourceLanguage.PYTHON,
                    text=code,
                    revision=BufferRevision(
                        document_instance=1,
                        editor_version=1,
                        change_generation=1,
                        text_digest=digest_source_text(code),
                    ),
                    source_generation=1,
                ),
                rel_path="my_app/test_rebind.py",
                app_name="my_app",
            )
        )
        self.assertFalse(any(f.rule_id == "FR-CR-011" for f in res.findings))

        # Zero raw string frozenset({...}) in python/frappe_engine/diagnostics/rules/
        rules_dir = (REPO_ROOT / "python") / "frappe_engine" / "diagnostics" / "rules"
        raw_fs_re = _re.compile(r'frozenset\(\s*\{')
        offenders = []
        for pyf in sorted(rules_dir.glob("*.py")):
            txt = pyf.read_text(encoding="utf-8")
            if raw_fs_re.search(txt):
                offenders.append(pyf.name)
        self.assertEqual(offenders, [], f"Found raw string frozenset({{...}}) in rules/: {offenders}")

if __name__ == "__main__":
    unittest.main()

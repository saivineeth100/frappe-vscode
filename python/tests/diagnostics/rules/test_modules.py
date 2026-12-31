"""Unit tests for FR-MOD-001 (DocType/Report JSON module not in modules.txt)."""

from __future__ import annotations

import hashlib
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))

from frappe_engine.diagnostics.context import ValidationRequest
from frappe_engine.diagnostics.registry import RuleRegistry
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.models import AnalysisSource, Digest, SnippetRevision, SourceLanguage
from frappe_engine.queries import QueryCoverage, QueryResult
from frappe_engine.storage.sqlite_store import ModuleRow


class _FakeLookup:
    def __init__(self, modules: tuple[ModuleRow, ...], coverage: QueryCoverage = QueryCoverage.PRESENT) -> None:
        self._modules = modules
        self._cov = coverage

    def get_app_modules(self, app_id: str | None = None, *, source_kind: str | None = None):
        items = tuple(
            m
            for m in self._modules
            if (app_id is None or m.app_id == app_id)
            and (source_kind is None or m.source_kind == source_kind)
        )
        return QueryResult(coverage=self._cov, value=items if items else None)


class TestModulesRule(unittest.TestCase):
    def _validate(self, rel_path: str, payload: dict, lookup: object):
        text = json.dumps(payload, indent=2)
        digest = Digest(hashlib.sha256(text.encode("utf-8")).hexdigest())
        src = AnalysisSource(
            canonical_path=f"/bench/apps/demo/{rel_path}",
            origin="snippet",
            language=SourceLanguage.JSON,
            text=text,
            revision=SnippetRevision(request_nonce="test-nonce", text_digest=digest),
            source_generation=1,
        )
        req = ValidationRequest(
            source=src,
            app_name="demo",
            rel_path=rel_path,
            lookup=lookup,
        )
        return ValidationService().validate(req)

    def test_auto_discovered_in_registry(self) -> None:
        reg = RuleRegistry.discover_builtin_rules()
        self.assertIsNotNone(reg.get("FR-MOD-001"))

    def test_flags_unknown_module_in_doctype_and_report_json(self) -> None:
        lookup = _FakeLookup(
            (ModuleRow("/bench/apps/demo/demo/modules.txt", 0, "demo", "Demo Core", "demo_core", "modules_txt", line=1),)
        )
        bad_res = self._validate(
            "demo/demo_core/doctype/widget/widget.json",
            {"doctype": "DocType", "name": "Widget", "module": "Demo Croe"},
            lookup,
        )
        mod_findings = [f for f in bad_res.findings if f.rule_id == "FR-MOD-001"]
        self.assertEqual(len(mod_findings), 1)
        self.assertIn("Demo Croe", mod_findings[0].message)

        good_res = self._validate(
            "demo/demo_core/report/widget_list/widget_list.json",
            {"doctype": "Report", "name": "Widget List", "module": "Demo Core"},
            lookup,
        )
        self.assertEqual([f for f in good_res.findings if f.rule_id == "FR-MOD-001"], [])

    def test_abstains_when_modules_txt_missing_or_unknown(self) -> None:
        empty_lookup = _FakeLookup((), coverage=QueryCoverage.UNKNOWN)
        res = self._validate(
            "demo/demo_core/doctype/widget/widget.json",
            {"doctype": "DocType", "name": "Widget", "module": "Anything"},
            empty_lookup,
        )
        self.assertEqual([f for f in res.findings if f.rule_id == "FR-MOD-001"], [])


if __name__ == "__main__":
    unittest.main()

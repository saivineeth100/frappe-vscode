"""TDD unit tests for request-local memoized diagnostic fact providers (C08)."""

from __future__ import annotations

import ast
import pathlib
import sys
import unittest
from unittest import mock

PYTHON_DIR = pathlib.Path(__file__).resolve().parents[2]
REPO_ROOT = PYTHON_DIR.parent
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))

from frappe_engine import js_analyzer
from frappe_engine.diagnostics.facts import Capability, FactStore
from frappe_engine.diagnostics.models import FactStatus
from frappe_engine.models import (
    AnalysisSource,
    SnippetRevision,
    SourceLanguage,
    digest_source_text,
)
from lsp_common.native_bundle import NativeJSParser


def _make_source(
    text: str,
    language: SourceLanguage,
    *,
    canonical_path: str | None = None,
) -> AnalysisSource:
    rev = SnippetRevision(request_nonce="test-nonce", text_digest=digest_source_text(text))
    return AnalysisSource(
        canonical_path=canonical_path,
        origin="snippet",
        language=language,
        text=text,
        revision=rev,
        source_generation=1,
    )


class TestSharedFactProviders(unittest.TestCase):
    """Verify memoization, partial/unavailable propagation, all 9 capabilities, and golden fixtures."""

    def test_python_facts_memoize_single_parse_and_extract_translations_and_comments(self) -> None:
        code = (
            "# frappe-ignore: FR-CR-001\n"
            "import frappe\n"
            "from frappe import _\n"
            "def greet(user):\n"
            '    a = _("Hello {0}").format(user)\n'
            '    b = _(f"Hi {user}")\n'
            '    return frappe.get_doc("User", user)\n'
        )
        src = _make_source(code, SourceLanguage.PYTHON, canonical_path="/bench/apps/a/a/api.py")
        store = FactStore(src)

        from frappe_engine.diagnostics.facts import python as py_facts

        with mock.patch.object(py_facts, "analyze_python", wraps=py_facts.analyze_python) as spy:
            r1 = store.get(Capability.PYTHON)
            r2 = store.get(Capability.PYTHON)
            tr = store.get(Capability.TRANSLATIONS)
            cm = store.get(Capability.COMMENTS)
            self.assertEqual(spy.call_count, 1)

        self.assertIs(r1, r2)
        self.assertEqual(r1.status, FactStatus.COMPLETE)
        assert r1.value is not None
        self.assertEqual(len(r1.value.analysis.frappe_calls), 1)

        self.assertEqual(tr.status, FactStatus.COMPLETE)
        assert tr.value is not None
        self.assertEqual(len(tr.value.calls), 2)
        self.assertTrue(any(c.is_fstring for c in tr.value.calls))

        self.assertEqual(cm.status, FactStatus.COMPLETE)
        assert cm.value is not None
        self.assertEqual(len(cm.value), 1)
        self.assertIn("frappe-ignore: FR-CR-001", cm.value[0].text)

        # Requesting JAVASCRIPT on a Python source yields NOT_APPLICABLE.
        js_res = store.get(Capability.JAVASCRIPT)
        self.assertEqual(js_res.status, FactStatus.NOT_APPLICABLE)
        self.assertIsNone(js_res.value)

    def test_javascript_facts_and_unavailable_propagation(self) -> None:
        code = (
            "// line note\n"
            'frappe.ui.form.on("Note", {\n'
            "    refresh(frm) {\n"
            '        frappe.msgprint(__("Saved"));\n'
            "    }\n"
            "});\n"
        )
        src = _make_source(code, SourceLanguage.JAVASCRIPT, canonical_path="/bench/apps/a/a/note.js")
        store = FactStore(src)

        js_res = store.get(Capability.JAVASCRIPT)
        self.assertEqual(js_res.status, FactStatus.COMPLETE)
        assert js_res.value is not None
        self.assertEqual(len(js_res.value.scan.analysis.form_handlers), 1)

        tr_res = store.get(Capability.TRANSLATIONS)
        self.assertEqual(tr_res.status, FactStatus.COMPLETE)
        assert tr_res.value is not None
        self.assertEqual(len(tr_res.value.calls), 1)
        self.assertEqual(tr_res.value.calls[0].first_arg_value, "Saved")

        cm_res = store.get(Capability.COMMENTS)
        self.assertEqual(cm_res.status, FactStatus.COMPLETE)
        assert cm_res.value is not None
        self.assertEqual(len(cm_res.value), 1)

        # Simulated unavailable Tree-sitter propagates FactStatus.UNAVAILABLE cleanly.
        unavailable = NativeJSParser(
            available=False, language=None, parser_cls=None, version=None, reason="abi_mismatch"
        )
        js_analyzer._cached_scan.cache_clear()
        with mock.patch.object(js_analyzer, "load_js_parser", return_value=unavailable):
            degraded_store = FactStore(src)
            degraded = degraded_store.get(Capability.JAVASCRIPT)
            self.assertEqual(degraded.status, FactStatus.UNAVAILABLE)
            self.assertIsNone(degraded.value)
            self.assertTrue(degraded.issues)

    def test_hooks_patches_and_json_embedded_js_facts(self) -> None:
        hooks_code = (
            'app_name = "my_app"\n'
            'doc_events = {"Sales Invoice": {"validate": "my_app.events.validate_si"}}\n'
            'dynamic_hook = compute_hooks()\n'
        )
        hooks_src = _make_source(
            hooks_code, SourceLanguage.PYTHON, canonical_path="/bench/apps/my_app/my_app/hooks.py"
        )
        hooks_store = FactStore(hooks_src)
        hk = hooks_store.get(Capability.HOOKS)
        self.assertEqual(hk.status, FactStatus.COMPLETE)
        assert hk.value is not None
        self.assertIn("Sales Invoice", hk.value.values.get("doc_events", {}))
        self.assertTrue(any(op.hook_name == "dynamic_hook" for op in hk.value.opaque))

        patches_src = _make_source(
            "[pre_model_sync]\nmy_app.patches.p1 # note\n",
            SourceLanguage.PATCHES,
            canonical_path="/bench/apps/my_app/my_app/patches.txt",
        )
        p_store = FactStore(patches_src)
        p_res = p_store.get(Capability.PATCHES)
        self.assertEqual(p_res.status, FactStatus.COMPLETE)
        assert p_res.value is not None
        self.assertEqual(len(p_res.value.entries), 1)
        p_cm = p_store.get(Capability.COMMENTS)
        self.assertEqual(p_cm.status, FactStatus.COMPLETE)
        assert p_cm.value is not None
        self.assertEqual(len(p_cm.value), 1)

        json_src = _make_source(
            '{"doctype": "DocType", "name": "Note", "fields": [{"fieldname": "a", "fieldtype": "Data", "depends_on": "eval:doc.status == \'Open\'"}]}',
            SourceLanguage.JSON,
            canonical_path="/bench/apps/my_app/my_app/core/doctype/note/note.json",
        )
        j_store = FactStore(json_src)
        self.assertEqual(j_store.get(Capability.JSON).status, FactStatus.COMPLETE)
        emb = j_store.get(Capability.EMBEDDED_JS)
        self.assertEqual(emb.status, FactStatus.COMPLETE)
        assert emb.value is not None
        self.assertEqual(len(emb.value.units), 1)
        # Strict JSON has empty comments.
        j_cm = j_store.get(Capability.COMMENTS)
        self.assertEqual(j_cm.status, FactStatus.COMPLETE)
        self.assertEqual(j_cm.value, ())

    def test_golden_fixtures_parse_cleanly_through_shared_fact_providers(self) -> None:
        fixtures_dir = pathlib.Path(__file__).resolve().parent / "fixtures" / "test-inputs"
        fixture_files = sorted(fixtures_dir.glob("fixture-*.json"))
        self.assertGreater(
            len(fixture_files),
            0,
            "Expected read-only golden fixtures in python/tests/diagnostics/fixtures/test-inputs/",
        )
        for fpath in fixture_files:
            text = fpath.read_text(encoding="utf-8")
            src = _make_source(text, SourceLanguage.JSON, canonical_path=str(fpath))
            res = FactStore(src).get(Capability.JSON)
            self.assertEqual(res.status, FactStatus.COMPLETE, f"Failed to parse golden fixture {fpath.name}")
            assert res.value is not None
            self.assertEqual(res.value.errors, ())

    def test_lower_c06_modules_never_import_diagnostics_orchestration(self) -> None:
        for rel in ("python_source.py", "parso_analyzer.py", "hooks_evaluator.py"):
            path = PYTHON_DIR / "frappe_engine" / rel
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn("diagnostics", alias.name, f"{rel} imported {alias.name}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    self.assertNotIn("diagnostics", node.module, f"{rel} imported {node.module}")


if __name__ == "__main__":
    unittest.main()

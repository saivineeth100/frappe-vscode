"""End-to-end integration tests for Step 1 fixes:
1. LSP initialize() with editorContext (_editor_preferences import)
2. Diagnostic disk cache SHA-256 digest parity + read_slot hit path
3. EngineLookupAdapter.get_hooks, file_exists, get_file_text, and DependencyObservation recording
4. ProspectiveValidator _CandidateOverlayLookup QueryResult contract & non-syntax dependent regressions
"""

from __future__ import annotations

import asyncio
import json
import os
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

PYTHON_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))

from lsprotocol import types as lsp

from frappe_engine.bench_graph import FrappeEngine
from frappe_engine.dependency_tracking import DependencyKind, collect_observations
from frappe_engine.diagnostics.engine_lookup import EngineLookupAdapter
from frappe_engine.diagnostics.models import SourceLanguage
from frappe_engine.diagnostics.prospective import (
    FileEdit,
    ProspectiveStatus,
    ProspectiveValidator,
    TextReplacement,
)
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.models import AnalysisSource, digest_source_text
from frappe_engine.queries import QueryCoverage
from frappe_engine.spans import SourceSpan
from frappe_engine.storage.sqlite_store import DocTypeRow, HookRow, PatchRow
from frappe_lsp.diagnostics import LspDiagnosticsController


def _make_mini_bench(root: pathlib.Path) -> tuple[pathlib.Path, pathlib.Path, pathlib.Path]:
    (root / "sites").mkdir(parents=True, exist_ok=True)
    (root / "sites" / "apps.txt").write_text("demo_app\n", encoding="utf-8")
    (root / "sites" / "common_site_config.json").write_text("{}", encoding="utf-8")
    app_pkg = root / "apps" / "demo_app" / "demo_app"
    dt_dir = app_pkg / "demo_module" / "doctype" / "demo_doc"
    dt_dir.mkdir(parents=True, exist_ok=True)
    (app_pkg / "__init__.py").write_text("__version__ = '0.0.1'\n", encoding="utf-8")
    hooks_py = app_pkg / "hooks.py"
    hooks_py.write_text(
        'app_name = "demo_app"\n'
        'doc_events = {"Demo Doc": {"validate": "demo_app.api.on_validate"}}\n',
        encoding="utf-8",
    )
    (app_pkg / "patches.txt").write_text(
        "[pre_model_sync]\n[post_model_sync]\ndemo_app.patches.v1_0.init_patch\n",
        encoding="utf-8",
    )
    dt_json = dt_dir / "demo_doc.json"
    dt_json.write_text(
        json.dumps(
            {
                "doctype": "DocType",
                "name": "Demo Doc",
                "module": "Demo Module",
                "fields": [
                    {"fieldname": "title", "fieldtype": "Data", "label": "Title"},
                    {"fieldname": "status", "fieldtype": "Select", "label": "Status"},
                ],
            }
        ),
        encoding="utf-8",
    )
    api_py = app_pkg / "api.py"
    api_py.write_text(
        "import frappe\n\n"
        "def on_validate(doc, method=None):\n"
        "    frappe.throw('Untranslated')\n"
        "    return frappe.db.get_value('Demo Doc', doc.name, 'title')\n",
        encoding="utf-8",
    )
    return hooks_py, dt_json, api_py


class TestStep1EndToEndIntegration(unittest.TestCase):
    def test_lsp_initialize_handles_editor_context_without_name_error(self) -> None:
        import lsp_server  # pylint: disable=import-outside-toplevel

        params = lsp.InitializeParams(
            capabilities=lsp.ClientCapabilities(),
            root_uri=None,
            initialization_options={
                "editorContext": {
                    "site": "test.local",
                    "disabledApps": [],
                    "disabledAppsBySite": {},
                    "diagnostics": {"enabled": True},
                },
                "settings": [],
            },
        )
        # Must not raise NameError('_editor_preferences')
        asyncio.run(lsp_server.initialize(params))

    def test_diagnostic_disk_cache_writes_reads_and_clears_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bench = pathlib.Path(tmp) / "bench"
            _, _, api_py = _make_mini_bench(bench)
            engine = FrappeEngine(str(bench))
            try:
                engine.initialize([str(bench)], str(bench))
                self.assertIsNotNone(engine.sqlite_store)
                self.assertIsNotNone(engine.cache_store)

                published: list[tuple[str, int]] = []
                ctrl = LspDiagnosticsController(
                    publish_fn=lambda uri, ver, diags: published.append((uri, len(diags))),
                    sqlite_store=engine.sqlite_store,
                    cache_store=engine.cache_store,
                )
                lookup = EngineLookupAdapter(engine)
                text = api_py.read_text(encoding="utf-8")
                uri = api_py.as_uri()
                fs_path = os.path.normcase(os.path.realpath(str(api_py)))

                res1 = ctrl.validate_disk_file_sync(
                    uri=uri,
                    fs_path=fs_path,
                    text=text,
                    language_id="python",
                    app_name="demo_app",
                    rel_path="demo_app/api.py",
                    lookup=lookup,
                    all_bench_apps=("demo_app",),
                )
                self.assertGreater(len(res1.findings), 0)
                self.assertIsNotNone(
                    engine.cache_store.read_slot(fs_path),
                    "Expected SQLite diagnostic cache slot to be persisted with matching SHA-256 digest",
                )

                # Second disk validation of identical text must hit read_slot without re-invoking service.validate
                with mock.patch.object(
                    ctrl.validation_service,
                    "validate",
                    side_effect=AssertionError("Should have served cached disk diagnostics"),
                ):
                    res2 = ctrl.validate_disk_file_sync(
                        uri=uri,
                        fs_path=fs_path,
                        text=text,
                        language_id="python",
                        app_name="demo_app",
                        rel_path="demo_app/api.py",
                        lookup=lookup,
                        all_bench_apps=("demo_app",),
                    )
                self.assertEqual(len(res2.findings), len(res1.findings))
                cleared = engine.cache_store.clear_all_slots()
                self.assertGreaterEqual(cleared, 1)
            finally:
                engine.close()

    def test_engine_lookup_get_hooks_file_helpers_and_observations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bench = pathlib.Path(tmp) / "bench"
            hooks_py, dt_json, api_py = _make_mini_bench(bench)
            engine = FrappeEngine(str(bench))
            try:
                engine.initialize([str(bench)], str(bench))
                lookup = EngineLookupAdapter(engine)

                with collect_observations() as obs_collector:
                    hooks_res = lookup.get_hooks("doc_events", doctype_key="Demo Doc")
                    dt_res = lookup.get_doctype("Demo Doc")
                self.assertEqual(hooks_res.coverage, QueryCoverage.PRESENT)
                self.assertIsNotNone(hooks_res.value)
                self.assertTrue(all(isinstance(r, HookRow) for r in hooks_res.value))
                self.assertTrue(any(r.target_path == "demo_app.api.on_validate" for r in hooks_res.value))
                self.assertEqual(dt_res.coverage, QueryCoverage.PRESENT)
                self.assertGreater(len(obs_collector), 0)

                self.assertTrue(lookup.file_exists(str(api_py)))
                self.assertFalse(lookup.file_exists(str(bench / "apps" / "demo_app" / "nonexistent.py")))
                self.assertIn("on_validate", lookup.get_file_text(str(api_py)) or "")
                self.assertIsNotNone(lookup.get_file_text(str(hooks_py)))
                self.assertIsNotNone(lookup.get_file_text(str(dt_json)))
            finally:
                engine.close()

    def test_prospective_overlay_returns_query_results_and_catches_dependent_regressions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bench = pathlib.Path(tmp) / "bench"
            _, dt_json, api_py = _make_mini_bench(bench)
            engine = FrappeEngine(str(bench))
            try:
                engine.initialize([str(bench)], str(bench))
                lookup = EngineLookupAdapter(engine)
                service = ValidationService()
                prospective = ProspectiveValidator(service, query_service=lookup)

                # Candidate edit removes field "title" from Demo Doc JSON while api.py queries 'title'.
                original_json = dt_json.read_text(encoding="utf-8")
                mutated_json = original_json.replace('"fieldname": "title"', '"fieldname": "renamed_title"')
                edit = FileEdit(
                    file_path=str(dt_json),
                    language=SourceLanguage.JSON,
                    original_text=original_json,
                    replacements=(
                        TextReplacement(
                            span=SourceSpan(0, len(original_json)),
                            new_text=mutated_json,
                        ),
                    ),
                    app_name="demo_app",
                    rel_path="demo_app/demo_module/doctype/demo_doc/demo_doc.json",
                )

                # Verify _CandidateOverlayLookup satisfies C07 QueryResult contract with app_scope kwarg
                overlay = prospective._build_candidate_overlay({str(dt_json): mutated_json})
                self.assertIsNotNone(overlay)
                dt_res = overlay.get_doctype("Demo Doc", app_scope=("demo_app",))
                self.assertEqual(dt_res.coverage, QueryCoverage.PRESENT)
                self.assertIsInstance(dt_res.value, DocTypeRow)
                eff_res = overlay.get_effective_schema("Demo Doc", app_scope=("demo_app",))
                self.assertEqual(eff_res.coverage, QueryCoverage.PRESENT)
                self.assertIn("renamed_title", {f.fieldname for f in eff_res.value.fields})

                patches_txt = bench / "apps" / "demo_app" / "demo_app" / "patches.txt"
                p_overlay = prospective._build_candidate_overlay(
                    {str(patches_txt): "[post_model_sync]\ndemo_app.patches.v1_0.new_p\n"}
                )
                p_res = p_overlay.get_patches("demo_app")
                self.assertEqual(p_res.coverage, QueryCoverage.PRESENT)
                self.assertTrue(all(isinstance(r, PatchRow) for r in p_res.value))

                # Dependent check must catch non-syntax FR-DT-002 regression in api.py!
                api_text = api_py.read_text(encoding="utf-8")
                proof = prospective.verify_edit(
                    "FR-DT-003",
                    [edit],
                    dependent_sources={
                        str(api_py): (api_text, SourceLanguage.PYTHON, "demo_app", "demo_app/api.py")
                    },
                )
                self.assertEqual(proof.status, ProspectiveStatus.REGRESSION)
                self.assertTrue(
                    any(f.rule_id == "FR-DT-002" for f in proof.regressions),
                    f"Expected non-syntax FR-DT-002 regression on dependent file, got: {proof.regressions}",
                )

                # Unprovided dependency_store observer must yield INCONCLUSIVE (not silently skipped)
                class _StubDepStore:
                    def get_observers(self, kind: DependencyKind, key: str) -> set[str]:
                        return {str(api_py)}

                prospective_with_deps = ProspectiveValidator(
                    service,
                    query_service=lookup,
                    dependency_store=_StubDepStore(),  # type: ignore[arg-type]
                )
                proof_inc = prospective_with_deps.verify_edit("FR-DT-003", [edit])
                self.assertEqual(proof_inc.status, ProspectiveStatus.INCONCLUSIVE)
                self.assertTrue(proof_inc.needs_confirmation)
            finally:
                engine.close()


if __name__ == "__main__":
    unittest.main()

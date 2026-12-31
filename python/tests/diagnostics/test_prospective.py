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
from frappe_engine.spans import SourceSpan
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

    def test_dependent_file_sees_shadowed_candidate_overlay_and_ignores_preexisting_syntax_error(self) -> None:
        class _FakeLookup:
            def __init__(self, texts: dict[str, str]) -> None:
                self._texts = dict(texts)

            def get_file_text(self, path: str) -> str | None:
                return self._texts.get(path)

        orig_target = 'frappe.throw("Hello")\n'
        target_path = "/b/apps/my_app/my_app/target.py"
        dep_path = "/b/apps/my_app/my_app/dep_broken.py"
        # Dependent file has a PRE-EXISTING syntax error (unrelated to target edit)
        dep_broken = "def broken(:\n    pass\n"

        lookup = _FakeLookup({target_path: orig_target, dep_path: dep_broken})
        pv = ProspectiveValidator(validation_service=ValidationService(), query_service=lookup)

        s = orig_target.index('"Hello"')
        edit = FileEdit(
            file_path=target_path,
            language=SourceLanguage.PYTHON,
            original_text=orig_target,
            replacements=(TextReplacement(SourceSpan(s, s + 7), '_("Hello")'),),
            app_name="my_app",
            rel_path="my_app/target.py",
        )
        proof = pv.verify_edit(
            "FR-UX-001",
            (edit,),
            dependent_sources={
                dep_path: (dep_broken, SourceLanguage.PYTHON, "my_app", "my_app/dep_broken.py")
            },
        )
        # Pre-existing FR-SYS-001 in dep_broken.py MUST NOT cause a false REGRESSION!
        self.assertEqual(proof.status, ProspectiveStatus.PROVEN, f"Unexpected proof: {proof}")
        self.assertEqual(proof.new_syntax_errors, ())

        # Also verify the private CandidateOverlay wrapper shadows modified target text without mutating base lookup
        overlay = pv._build_candidate_overlay({target_path: 'frappe.throw(_("Hello"))\n'})
        self.assertEqual(overlay.get_file_text(target_path), 'frappe.throw(_("Hello"))\n')
        self.assertEqual(lookup.get_file_text(target_path), orig_target)


import tempfile as _prosp_tmp
from types import SimpleNamespace as _ProspNS
from typing import Any as _ProspAny
from frappe_engine.bench_graph import FrappeEngine as _ProspEngine
from frappe_engine.dependency_tracking import DependencyKind as _ProspDepKind
from frappe_engine.diagnostics.engine_lookup import EngineLookupAdapter as _ProspLookup
from frappe_engine.diagnostics.prospective import _CandidateOverlayLookup
from frappe_engine.queries import QueryCoverage as _ProspCoverage
from frappe_engine.storage.sqlite_store import DocTypeRow as _ProspDocTypeRow, PatchRow as _ProspPatchRow
from tests._helpers import make_mini_bench


def _make_prosp_bench(bench: pathlib.Path):
    created = make_mini_bench(bench.parent)
    app_pkg = created / "apps" / "demo_app" / "demo_app"
    return (
        app_pkg / "hooks.py",
        app_pkg / "demo_module" / "doctype" / "demo_doc" / "demo_doc.json",
        app_pkg / "api.py",
    )


class TestProspectiveOverlaySemantics(unittest.TestCase):
    def test_prospective_baseline_does_not_leak_candidate_edits_and_overlay_shadows_semantics(self) -> None:
        seen_lookups: list[tuple[str, _ProspAny]] = []

        class _FakeValidationService:
            def validate(self, req, cancellation=None):
                seen_lookups.append((req.source.origin, req.lookup))
                return _ProspNS(findings=(), status=_ProspNS(value="complete"))

        base_lookup = _ProspNS(
            get_file_text=lambda p: "old",
            get_doctype=lambda dt: None,
            get_patches=lambda app=None: (),
        )
        validator = ProspectiveValidator(_FakeValidationService(), query_service=base_lookup)
        edit = FileEdit(
            file_path="/bench/apps/my_app/my_app/patches.txt",
            language=SourceLanguage.PATCHES,
            original_text="my_app.p1\n",
            replacements=(TextReplacement(SourceSpan(10, 10), "my_app.p2\n"),),
            app_name="my_app",
        )
        validator.verify_edit("FR-PT-003", (edit,))
        live_lookups = [lk for origin, lk in seen_lookups if origin == "live_editor"]
        cand_lookups = [lk for origin, lk in seen_lookups if origin == "candidate"]
        self.assertEqual(len(live_lookups), 1)
        self.assertIs(live_lookups[0], base_lookup)
        self.assertIsInstance(cand_lookups[0], _CandidateOverlayLookup)

        overlay = _CandidateOverlayLookup(
            base_lookup,
            {
                "/bench/apps/my_app/my_app/patches.txt": "[post_model_sync]\nmy_app.patches.new_p\n",
                "/bench/apps/my_app/my_app/core/doctype/demo/demo.json": '{"name": "Demo", "fields": [{"fieldname": "title", "fieldtype": "Data"}]}',
            },
        )
        patches = overlay.get_patches("my_app")
        self.assertTrue(any("my_app.patches.new_p" in p.execution_key for p in patches.value))
        dt = overlay.get_doctype("Demo")
        self.assertIsNotNone(dt.value)
        self.assertEqual(dt.value.doctype_name, "Demo")

    def test_prospective_overlay_shadows_hooks_and_symbols_and_respects_app_scope(self) -> None:
        from frappe_engine.bench_graph import FrappeEngine
        from frappe_engine.diagnostics.prospective import _CandidateOverlayLookup
        from frappe_engine.queries import QueryCoverage

        with _prosp_tmp.TemporaryDirectory() as tmpdir:
            bench = make_mini_bench(pathlib.Path(tmpdir))
            cache_dir = pathlib.Path(tmpdir) / "cache"
            engine = FrappeEngine(storage_dir=str(cache_dir))
            try:
                engine.initialize([str(bench)], force_reindex=True)
                hooks_path = str(bench / "apps" / "demo_app" / "demo_app" / "hooks.py")
                api_path = str(bench / "apps" / "demo_app" / "demo_app" / "api.py")
                overlay = _CandidateOverlayLookup(
                    engine.query_service,
                    {
                        hooks_path: "override_doctype_class = {'Demo Doc': 'demo_app.overrides.ShadowDoc'}\n",
                        api_path: "import frappe\n@frappe.whitelist()\ndef shadow_endpoint():\n    return 1\n",
                    },
                )
                # App-scoped doctype query against SemanticQueryService must NOT drop app scoping!
                scoped_absent = overlay.get_doctype("Demo Doc", app_scope=("frappe",))
                self.assertEqual(scoped_absent.coverage, QueryCoverage.ABSENT)
                scoped_present = overlay.get_doctype("Demo Doc", app_scope=("demo_app",))
                self.assertEqual(scoped_present.coverage, QueryCoverage.PRESENT)

                # Shadowed hooks & Python symbols must be visible
                hk = overlay.get_hooks("override_doctype_class", doctype_key="Demo Doc")
                self.assertEqual(hk.coverage, QueryCoverage.PRESENT)
                self.assertTrue(any(r.target_path == "demo_app.overrides.ShadowDoc" for r in hk.value))

                sym = overlay.get_symbol("demo_app.api.shadow_endpoint")
                self.assertEqual(sym.coverage, QueryCoverage.PRESENT)
                self.assertTrue(sym.value.is_whitelisted)
            finally:
                engine.close()

    def test_prospective_overlay_returns_query_results_and_catches_dependent_regressions(self) -> None:
        with _prosp_tmp.TemporaryDirectory() as tmp:
            bench = pathlib.Path(tmp) / "bench"
            _, dt_json, api_py = _make_prosp_bench(bench)
            engine = _ProspEngine(str(bench))
            try:
                engine.initialize([str(bench)], str(bench))
                lookup = _ProspLookup(engine)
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
                self.assertEqual(dt_res.coverage, _ProspCoverage.PRESENT)
                self.assertIsInstance(dt_res.value, _ProspDocTypeRow)
                eff_res = overlay.get_effective_schema("Demo Doc", app_scope=("demo_app",))
                self.assertEqual(eff_res.coverage, _ProspCoverage.PRESENT)
                self.assertIn("renamed_title", {f.fieldname for f in eff_res.value.fields})

                patches_txt = bench / "apps" / "demo_app" / "demo_app" / "patches.txt"
                p_overlay = prospective._build_candidate_overlay(
                    {str(patches_txt): "[post_model_sync]\ndemo_app.patches.v1_0.new_p\n"}
                )
                p_res = p_overlay.get_patches("demo_app")
                self.assertEqual(p_res.coverage, _ProspCoverage.PRESENT)
                self.assertTrue(all(isinstance(r, _ProspPatchRow) for r in p_res.value))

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
                    def get_observers(self, kind: _ProspDepKind, key: str) -> set[str]:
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

"""TDD regression suite for Plan 10c Tasks 10c.1 and 10c.4 (Python runtime, overlays, lookups, diagnostics)."""

from __future__ import annotations

import json
import os
import pathlib
import sys
import tempfile
import unittest

_PY_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(_PY_ROOT) not in sys.path:
    sys.path.insert(0, str(_PY_ROOT))


def _make_mini_bench(tmp: pathlib.Path) -> pathlib.Path:
    """Create a realistic mini Frappe bench with DocType, Report, hooks, customizations, and patches."""
    bench = tmp / "bench"
    sites = bench / "sites"
    sites.mkdir(parents=True)
    (sites / "apps.txt").write_text("frappe\ndemo_app\n", encoding="utf-8")

    # Minimal frappe app
    frappe_pkg = bench / "apps" / "frappe" / "frappe"
    (frappe_pkg / "core" / "doctype" / "user").mkdir(parents=True)
    (frappe_pkg / "__init__.py").write_text("__version__ = '15.0.0'\n", encoding="utf-8")
    (frappe_pkg / "hooks.py").write_text("app_name = 'frappe'\n", encoding="utf-8")
    (frappe_pkg / "core" / "doctype" / "user" / "user.json").write_text(
        json.dumps(
            {
                "doctype": "DocType",
                "name": "User",
                "module": "Core",
                "fields": [
                    {"fieldname": "email", "fieldtype": "Data", "label": "Email", "reqd": 1},
                ],
            }
        ),
        encoding="utf-8",
    )

    # demo_app with hooks, fixtures (Custom Field + Property Setter), custom_json, patches.txt, report
    app_pkg = bench / "apps" / "demo_app" / "demo_app"
    (app_pkg / "demo_module" / "doctype" / "demo_doc").mkdir(parents=True)
    (app_pkg / "demo_module" / "report" / "demo_summary").mkdir(parents=True)
    (app_pkg / "demo_module" / "custom").mkdir(parents=True)
    (app_pkg / "fixtures").mkdir(parents=True)
    (app_pkg / "patches").mkdir(parents=True)
    (app_pkg / "__init__.py").write_text("__version__ = '1.0.0'\n", encoding="utf-8")
    (app_pkg / "modules.txt").write_text("Demo Module\n", encoding="utf-8")

    (app_pkg / "demo_module" / "doctype" / "demo_doc" / "demo_doc.json").write_text(
        json.dumps(
            {
                "doctype": "DocType",
                "name": "Demo Doc",
                "module": "Demo Module",
                "fields": [
                    {"fieldname": "title", "fieldtype": "Data", "label": "Title", "reqd": 1},
                ],
            }
        ),
        encoding="utf-8",
    )
    (app_pkg / "demo_module" / "report" / "demo_summary" / "demo_summary.json").write_text(
        json.dumps(
            {
                "doctype": "Report",
                "report_name": "Demo Summary",
                "ref_doctype": "Demo Doc",
                "report_type": "Script Report",
                "module": "Demo Module",
                "is_standard": "Yes",
            }
        ),
        encoding="utf-8",
    )
    (app_pkg / "hooks.py").write_text(
        "app_name = 'demo_app'\n"
        "doc_events = {\n"
        "    'Demo Doc': {\n"
        "        'validate': 'demo_app.api.on_validate',\n"
        "    }\n"
        "}\n"
        "override_doctype_class = {\n"
        "    'Demo Doc': 'demo_app.overrides.CustomDemoDoc',\n"
        "}\n"
        "override_whitelisted_methods = {\n"
        "    'frappe.ping': 'demo_app.api.custom_ping',\n"
        "}\n"
        "doctype_js = {\n"
        "    'Demo Doc': 'public/js/demo_doc.js',\n"
        "}\n",
        encoding="utf-8",
    )
    (app_pkg / "fixtures" / "custom_field.json").write_text(
        json.dumps(
            [
                {
                    "doctype": "Custom Field",
                    "dt": "Demo Doc",
                    "fieldname": "custom_tag",
                    "fieldtype": "Data",
                    "label": "Custom Tag",
                },
                {
                    "doctype": "Property Setter",
                    "doc_type": "Demo Doc",
                    "field_name": "title",
                    "property": "label",
                    "value": "Document Title",
                },
            ]
        ),
        encoding="utf-8",
    )
    (app_pkg / "demo_module" / "custom" / "user.json").write_text(
        json.dumps(
            {
                "doctype": "User",
                "custom_fields": [
                    {
                        "dt": "User",
                        "fieldname": "custom_badge",
                        "fieldtype": "Data",
                        "label": "Custom Badge",
                    }
                ],
                "property_setters": [],
            }
        ),
        encoding="utf-8",
    )
    (app_pkg / "patches.txt").write_text(
        "[pre_model_sync]\n"
        "demo_app.patches.v1_init\n"
        "[post_model_sync]\n"
        "demo_app.patches.v2_backfill\n",
        encoding="utf-8",
    )
    (app_pkg / "patches" / "v1_init.py").write_text("def execute():\n    pass\n", encoding="utf-8")
    (app_pkg / "patches" / "v2_backfill.py").write_text("def execute():\n    pass\n", encoding="utf-8")
    (app_pkg / "api.py").write_text(
        "import frappe\n"
        "def on_validate(doc, method=None):\n    pass\n"
        "@frappe.whitelist()\n"
        "def custom_ping():\n    return 'pong'\n",
        encoding="utf-8",
    )
    # Unindexed extra file on disk (not a tracked metadata/python kind) for file_exists test
    (app_pkg / "README.txt").write_text("hello bench\n", encoding="utf-8")
    return bench


class TestPlan10c1PythonRuntime(unittest.TestCase):
    """Task 10c.1 - Critical Python runtime, SQLite overlay, and lookup fixes."""

    def test_live_lsp_server_preserves_custom_params_and_defaults_omitted_params(self) -> None:
        import lsp_server
        from frappe_lsp._params import as_payload_dict

        msg = lsp_server.LSP_SERVER.protocol.structure_message(
            {
                "jsonrpc": "2.0",
                "id": 101,
                "method": "frappe/configureEditor",
                "params": {
                    "site": "demo.local",
                    "disabledBySite": [{"site": "demo.local", "apps": ["erpnext"]}],
                    "diagnostics": {"enabled": True, "rules": {"FR-SEC-001": "error"}},
                },
            }
        )
        plain = as_payload_dict(msg.params)
        self.assertEqual(plain["site"], "demo.local")
        self.assertEqual(plain["diagnostics"]["rules"]["FR-SEC-001"], "error")
        self.assertEqual(plain["disabledBySite"][0]["site"], "demo.local")

        # Omitted params on both frappe/* and standard requests default to None
        omitted_custom = lsp_server.LSP_SERVER.protocol.structure_message(
            {"jsonrpc": "2.0", "id": 102, "method": "frappe/getBenchStatus"}
        )
        self.assertIsNone(omitted_custom.params)

        omitted_notif = lsp_server.LSP_SERVER.protocol.structure_message(
            {"jsonrpc": "2.0", "method": "frappe/refresh"}
        )
        self.assertIsNone(omitted_notif.params)

        omitted_other = lsp_server.LSP_SERVER.protocol.structure_message(
            {"jsonrpc": "2.0", "method": "custom/ping"}
        )
        self.assertIsNone(omitted_other.params)

    def test_sqlite_hooks_customizations_patches_populated_on_disk_and_preserved_in_overlay(self) -> None:
        from frappe_engine.bench_graph import FrappeEngine
        from frappe_engine.queries import QueryCoverage

        with tempfile.TemporaryDirectory() as tmpdir:
            bench = _make_mini_bench(pathlib.Path(tmpdir))
            cache_dir = pathlib.Path(tmpdir) / "cache"
            engine = FrappeEngine(storage_dir=str(cache_dir))
            try:
                engine.initialize([str(bench)], force_reindex=True)
                qs = engine.query_service
                self.assertIsNotNone(qs)

                # 1. Disk ingestion populates SQLite hooks, customizations, patches
                de_res = qs.get_hooks("doc_events", doctype_key="Demo Doc")
                self.assertEqual(de_res.coverage, QueryCoverage.PRESENT)
                self.assertTrue(
                    any(h.target_path == "demo_app.api.on_validate" and h.event_name == "validate" for h in de_res.value)
                )

                ov_res = qs.get_hooks("override_doctype_class", doctype_key="Demo Doc")
                self.assertEqual(ov_res.coverage, QueryCoverage.PRESENT)
                self.assertTrue(
                    any(h.target_path == "demo_app.overrides.CustomDemoDoc" for h in ov_res.value)
                )

                eff_res = qs.get_effective_schema("Demo Doc")
                self.assertEqual(eff_res.coverage, QueryCoverage.PRESENT)
                field_names = {f.fieldname for f in eff_res.value.fields}
                self.assertIn("custom_tag", field_names)
                title_field = next(f for f in eff_res.value.fields if f.fieldname == "title")
                self.assertEqual(title_field.label, "Document Title")

                user_eff = qs.get_effective_schema("User")
                self.assertEqual(user_eff.coverage, QueryCoverage.PRESENT)
                self.assertIn("custom_badge", {f.fieldname for f in user_eff.value.fields})

                patch_res = qs.get_patches("demo_app")
                self.assertEqual(patch_res.coverage, QueryCoverage.PRESENT)
                self.assertEqual(
                    [p.module_identity for p in patch_res.value],
                    ["demo_app.patches.v1_init", "demo_app.patches.v2_backfill"],
                )

                # 2. Live overlays via set_buffer keep hooks, customizations, and patches faithful
                hooks_path = str(bench / "apps" / "demo_app" / "demo_app" / "hooks.py")
                engine.set_buffer(
                    hooks_path,
                    "app_name = 'demo_app'\n"
                    "doc_events = {'Demo Doc': {'on_submit': 'demo_app.api.on_submit_live'}}\n"
                    "override_doctype_class = {'Demo Doc': 'demo_app.overrides.LiveDemoDoc'}\n",
                    language_id="python",
                    version=1,
                )
                ov_live = qs.get_hooks("override_doctype_class", doctype_key="Demo Doc")
                self.assertEqual(ov_live.coverage, QueryCoverage.PRESENT)
                self.assertTrue(ov_live.from_overlay)
                self.assertTrue(any(h.target_path == "demo_app.overrides.LiveDemoDoc" for h in ov_live.value))

                fixture_path = str(bench / "apps" / "demo_app" / "demo_app" / "fixtures" / "custom_field.json")
                engine.set_buffer(
                    fixture_path,
                    json.dumps(
                        [
                            {
                                "doctype": "Custom Field",
                                "dt": "Demo Doc",
                                "fieldname": "custom_live_field",
                                "fieldtype": "Data",
                                "label": "Live Field",
                            }
                        ]
                    ),
                    language_id="json",
                    version=1,
                )
                eff_live = qs.get_effective_schema("Demo Doc")
                self.assertEqual(eff_live.coverage, QueryCoverage.PRESENT)
                self.assertTrue(eff_live.from_overlay)
                self.assertIn("custom_live_field", {f.fieldname for f in eff_live.value.fields})

                patches_path = str(bench / "apps" / "demo_app" / "demo_app" / "patches.txt")
                engine.set_buffer(
                    patches_path,
                    "[pre_model_sync]\ndemo_app.patches.v3_live\n",
                    language_id="plaintext",
                    version=1,
                )
                patch_live = qs.get_patches("demo_app")
                self.assertEqual(patch_live.coverage, QueryCoverage.PRESENT)
                self.assertTrue(patch_live.from_overlay)
                self.assertEqual([p.module_identity for p in patch_live.value], ["demo_app.patches.v3_live"])
            finally:
                engine.close()

    def test_engine_lookup_file_exists_and_get_hooks_sqlite_and_override_chain_fallback(self) -> None:
        from frappe_engine.bench_graph import FrappeEngine
        from frappe_engine.diagnostics.engine_lookup import EngineLookupAdapter
        from frappe_engine.queries import QueryCoverage

        with tempfile.TemporaryDirectory() as tmpdir:
            bench = _make_mini_bench(pathlib.Path(tmpdir))
            cache_dir = pathlib.Path(tmpdir) / "cache"
            engine = FrappeEngine(storage_dir=str(cache_dir))
            try:
                engine.initialize([str(bench)], force_reindex=True)
                lookup = EngineLookupAdapter(engine)

                # 1. file_exists on an unindexed disk file inside allowed_roots MUST return True
                readme_path = str(bench / "apps" / "demo_app" / "demo_app" / "README.txt")
                self.assertTrue(lookup.file_exists(readme_path))
                # Outside root MUST return False
                outside = pathlib.Path(tmpdir) / "outside.txt"
                outside.write_text("nope", encoding="utf-8")
                self.assertFalse(lookup.file_exists(str(outside)))

                # 2. get_hooks SQLite path with app_scope must work (previously raised swallowed TypeError)
                sql_res = lookup.get_hooks(
                    "override_doctype_class",
                    doctype_key="Demo Doc",
                    app_scope=("demo_app",),
                )
                self.assertEqual(sql_res.coverage, QueryCoverage.PRESENT)
                self.assertTrue(
                    any(h.target_path == "demo_app.overrides.CustomDemoDoc" for h in sql_res.value)
                )

                # 3. Fallback to MergedHooks must unwrap OverrideChain.entries cleanly
                orig_qs = engine.query_service
                engine.query_service = None
                try:
                    fb_res = lookup.get_hooks(
                        "override_doctype_class",
                        doctype_key="Demo Doc",
                        app_scope=("demo_app",),
                    )
                    self.assertEqual(fb_res.coverage, QueryCoverage.PRESENT)
                    self.assertEqual(len(fb_res.value), 1)
                    self.assertEqual(fb_res.value[0].target_path, "demo_app.overrides.CustomDemoDoc")
                    self.assertTrue(fb_res.value[0].file_path.endswith("hooks.py"))

                    wl_res = lookup.get_hooks(
                        "override_whitelisted_methods",
                        doctype_key="frappe.ping",
                        app_scope=("demo_app",),
                    )
                    self.assertEqual(wl_res.coverage, QueryCoverage.PRESENT)
                    self.assertEqual(wl_res.value[0].target_path, "demo_app.api.custom_ping")
                finally:
                    engine.query_service = orig_qs
            finally:
                engine.close()

    def test_extract_workspace_artifacts_returns_real_reports_and_client_scripts(self) -> None:
        from frappe_engine.bench_graph import FrappeEngine
        from frappe_lsp.live_handlers import _extract_workspace_artifacts

        with tempfile.TemporaryDirectory() as tmpdir:
            bench = _make_mini_bench(pathlib.Path(tmpdir))
            cache_dir = pathlib.Path(tmpdir) / "cache"
            engine = FrappeEngine(storage_dir=str(cache_dir))
            try:
                engine.initialize([str(bench)], force_reindex=True)
                artifacts = _extract_workspace_artifacts(engine, "Demo Doc")
                self.assertEqual(artifacts["reports"], ["Demo Summary"])
                self.assertEqual(artifacts["client_scripts"], ["public/js/demo_doc.js"])
            finally:
                engine.close()


class TestPlan10c3Contracts(unittest.TestCase):
    """Task 10c.3 - Cross-layer LSP contracts & DocType Inspector completeness."""

    def test_update_host_config_enforces_monotonic_revision_and_rejects_stale_updates(self) -> None:
        from frappe_lsp.diagnostics import LspDiagnosticsController

        ctrl = LspDiagnosticsController()
        try:
            ack2 = ctrl.update_host_config({"enabled": True}, site_name="site2.local", revision=2)
            self.assertEqual(ack2["status"], "accepted")
            # Stale lower revision must be rejected without reverting site/enabled
            ack1 = ctrl.update_host_config({"enabled": False}, site_name="site1.local", revision=1)
            self.assertEqual(ack1["status"], "stale")
            self.assertEqual(ctrl._site_name, "site2.local")
            self.assertTrue(ctrl._host_config.enabled)
        finally:
            ctrl.shutdown()

    def test_doctype_inspector_populates_extend_doctype_class_workflow_and_incoming_edges(self) -> None:
        from frappe_engine.bench_graph import FrappeEngine
        from frappe_vscode.codelens_service import build_doctype_inspector_payload

        with tempfile.TemporaryDirectory() as tmpdir:
            bench = _make_mini_bench(pathlib.Path(tmpdir))
            app_pkg = bench / "apps" / "demo_app" / "demo_app"
            # Add extend_doctype_class + workflow hook + another DocType linking to Demo Doc
            (app_pkg / "hooks.py").write_text(
                "app_name = 'demo_app'\n"
                "extend_doctype_class = {'Demo Doc': ['demo_app.mixins.DemoMixin']}\n"
                "workflow = {'Demo Doc': 'demo_app.workflows.approval'}\n",
                encoding="utf-8",
            )
            child_dir = app_pkg / "demo_module" / "doctype" / "demo_ref"
            child_dir.mkdir(parents=True)
            (child_dir / "demo_ref.json").write_text(
                json.dumps(
                    {
                        "doctype": "DocType",
                        "name": "Demo Ref",
                        "module": "Demo Module",
                        "fields": [
                            {"fieldname": "parent_demo", "fieldtype": "Link", "options": "Demo Doc", "label": "Demo"},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (app_pkg / "fixtures" / "workflow.json").write_text(
                json.dumps(
                    [
                        {
                            "doctype": "Workflow",
                            "name": "Demo Approval",
                            "document_type": "Demo Doc",
                            "is_active": 1,
                        }
                    ]
                ),
                encoding="utf-8",
            )
            cache_dir = pathlib.Path(tmpdir) / "cache"
            engine = FrappeEngine(storage_dir=str(cache_dir))
            try:
                engine.initialize([str(bench)], force_reindex=True)
                payload = build_doctype_inspector_payload(engine, "Demo Doc")
                self.assertIsNotNone(payload)
                hooks = payload["tabs"]["hooks"]
                self.assertIn("extend_doctype_class", hooks)
                self.assertTrue(
                    any(e.get("target") == "demo_app.mixins.DemoMixin" for e in hooks["extend_doctype_class"])
                )
                self.assertIn("workflow", hooks)
                self.assertTrue(len(hooks["workflow"]) >= 1)
                graph = payload["tabs"]["graph"]
                self.assertIn("incoming", graph)
                self.assertTrue(
                    any(
                        e.get("from") == "Demo Ref" and e.get("fieldname") == "parent_demo"
                        for e in graph["incoming"]
                    )
                )
            finally:
                engine.close()


class TestPlan10c4PythonFixes(unittest.TestCase):
    """Task 10c.4 - Python diagnostics, quick fixes, live bridge, concurrency & StrEnum polish."""

    def test_prospective_overlay_shadows_hooks_and_symbols_and_respects_app_scope(self) -> None:
        from frappe_engine.bench_graph import FrappeEngine
        from frappe_engine.diagnostics.prospective import _CandidateOverlayLookup
        from frappe_engine.queries import QueryCoverage

        with tempfile.TemporaryDirectory() as tmpdir:
            bench = _make_mini_bench(pathlib.Path(tmpdir))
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

    def test_get_data_search_resets_engine_on_fallback_and_deduplicates_fields_by_doctype(self) -> None:
        from frappe_engine.bench_graph import FrappeEngine
        from frappe_lsp.get_data import PaginatedDataCursorStore, execute_get_data

        with tempfile.TemporaryDirectory() as tmpdir:
            bench = _make_mini_bench(pathlib.Path(tmpdir))
            app_pkg = bench / "apps" / "demo_app" / "demo_app"
            # Add a second DocType with the same fieldname 'title' as Demo Doc
            d2 = app_pkg / "demo_module" / "doctype" / "demo_other"
            d2.mkdir(parents=True)
            (d2 / "demo_other.json").write_text(
                json.dumps(
                    {
                        "doctype": "DocType",
                        "name": "Demo Other",
                        "module": "Demo Module",
                        "fields": [{"fieldname": "title", "fieldtype": "Data", "label": "Other Title"}],
                    }
                ),
                encoding="utf-8",
            )
            cache_dir = pathlib.Path(tmpdir) / "cache"
            engine = FrappeEngine(storage_dir=str(cache_dir))
            try:
                engine.initialize([str(bench)], force_reindex=True)
                store = PaginatedDataCursorStore()
                # Field search for 'title' must return BOTH Demo Doc.title and Demo Other.title
                res_fields = execute_get_data(
                    engine, store, {"dataType": "search", "filter": "title", "category": "field"}
                )
                owners = {item.get("doctype") for item in res_fields["items"] if item.get("kind") == "field"}
                self.assertIn("Demo Doc", owners)
                self.assertIn("Demo Other", owners)

                # Empty FTS5 hit falling back to metadata must report searchEngine == 'metadata'
                res_fb = execute_get_data(
                    engine, store, {"dataType": "search", "filter": "zzz_no_fts_match_xyz"}
                )
                self.assertEqual(res_fb["searchEngine"], "metadata")
            finally:
                engine.close()

    def test_diagnostics_preserves_numeric_version_and_rejects_malformed_cache_json(self) -> None:
        from frappe_lsp.diagnostics import LspDiagnosticsController

        ctrl = LspDiagnosticsController()
        try:
            uri = "file:///tmp/demo_ver.py"
            ctrl.validate_open_document_sync(uri=uri, fs_path="/tmp/demo_ver.py", language_id="python", text="x = 1\n", version=5)
            ctrl.validate_open_document_sync(uri=uri, fs_path="/tmp/demo_ver.py", language_id="python", text="x = 2\n", version=None)
            self.assertEqual(ctrl._open_docs[uri][1], 5)

            # Malformed nested cache JSON with short list / missing __span__ keys must return None safely
            from frappe_engine.diagnostics.context import ValidationRequest
            from frappe_engine.models import (
                AnalysisSource,
                BufferRevision,
                SourceLanguage,
                digest_source_text,
            )

            sample_code = "x = 1\n"
            sample_digest = digest_source_text(sample_code)
            sample_src = AnalysisSource(
                canonical_path="/tmp/demo_ver.py",
                origin="live_editor",
                language=SourceLanguage.PYTHON,
                text=sample_code,
                revision=BufferRevision(
                    document_instance=1,
                    editor_version=1,
                    change_generation=1,
                    text_digest=sample_digest,
                ),
                source_generation=1,
            )
            req = ValidationRequest(source=sample_src, rel_path="demo_ver.py", app_name="demo")
            from types import SimpleNamespace
            from frappe_engine.diagnostics.policy import resolve_source_policy
            from frappe_engine.registry import DEFAULT_REGISTRY

            eff_pol = resolve_source_policy(
                ctrl._service.rule_registry.default_policies(),
                req.host_config,
                app_name=req.app_name,
                app_repo_policy=req.app_repo_policy,
                site_name=req.site_name,
                rel_path=req.rel_path,
            )
            from frappe_engine.diagnostics.service import compute_registry_digest

            bad_json = json.dumps(
                {
                    "format": 1,
                    "text_digest": sample_digest,
                    "policy_digest": eff_pol.policy_digest,
                    "registry_digest": compute_registry_digest(DEFAULT_REGISTRY, ctrl._service.rule_registry),
                    "findings": [
                        {
                            "rule_id": "FR-SEC-001",
                            "severity": "error",
                            "message": "m",
                            "subject_span": [0, 1],
                            "primary_span": [0, 1],
                            "evidence": [
                                {
                                    "subject_span": [0],
                                    "fields": [{"name": "x", "value": {"__span__": True}}],
                                }
                            ],
                        }
                    ],
                }
            )
            ctrl._cache_store = SimpleNamespace(read_slot=lambda *a, **kw: bad_json)
            parsed = ctrl._try_read_disk_cache("/tmp/demo_ver.py", sample_digest, req)
            self.assertIsNone(parsed)
        finally:
            ctrl.shutdown()

    def test_quick_fixes_handle_multiline_decorators_nested_in_list_and_multiline_fixme(self) -> None:
        from frappe_engine.diagnostics.fixes.local_code import _plan_use_includes, _plan_use_local_proxy
        from frappe_engine.diagnostics.fixes.security_and_tx import (
            _plan_restrict_http_methods,
            _plan_use_test_whitelist,
        )
        from frappe_engine.diagnostics.fixes.planner import FixContext
        from frappe_engine.diagnostics.models import (
            BranchRef,
            CapturedSourceIdentity,
            DiagnosticFinding,
            DiagnosticSeverity,
            Evidence,
            EvidenceField,
            FindingKey,
            ProofOrigin,
            SourceRole,
            SubjectKind,
        )
        from frappe_engine.models import (
            AnalysisSource,
            BufferRevision,
            SourceLanguage,
            digest_source_text,
        )
        from frappe_engine.spans import SourceMap, SourceSpan

        def _mk_ctx(code: str, start: int, end: int, rule_id: str, lang: SourceLanguage, fields=()):
            span = SourceSpan(start, end)
            rev = BufferRevision(
                document_instance=1,
                editor_version=1,
                change_generation=1,
                text_digest=digest_source_text(code),
            )
            src = AnalysisSource(
                canonical_path="/tmp/t.py",
                origin="live_editor",
                language=lang,
                text=code,
                revision=rev,
                source_generation=1,
            )
            src_id = CapturedSourceIdentity(
                canonical_path="/tmp/t.py",
                origin="live_editor",
                language=lang,
                role=SourceRole.ANY,
                text_digest=rev.text_digest,
                revision=rev,
                engine_epoch=1,
                source_generation=1,
            )
            ev = Evidence(
                branch=BranchRef(rule_id=rule_id, branch="b1"),
                kind=SubjectKind.CALL,
                subject_span=span,
                primary_span=span,
                suppression_span=span,
                discriminator="d1",
                proof_origin=ProofOrigin.EXACT,
                fields=tuple(fields),
            )
            finding = DiagnosticFinding(
                key=FindingKey(rule_id=rule_id, source=src_id, subject_span=span, discriminator="d1"),
                primary_span=span,
                severity=DiagnosticSeverity.WARNING,
                message="msg",
                evidence=(ev,),
            )
            return FixContext(finding=finding, source=src, source_map=SourceMap(code))

        # 1. Multi-line @frappe.whitelist(...) with parens inside string
        py_ml = "@frappe.whitelist(\n    allow_guest=True,  # note )\n    methods=['GET']\n)\ndef test_api():\n    pass\n"
        fn_pos = py_ml.index("def test_api")
        ctx_wl = _mk_ctx(py_ml, fn_pos, fn_pos + 12, "FR-SEC-012", SourceLanguage.PYTHON)
        plan_wl = _plan_use_test_whitelist(ctx_wl)
        self.assertIsNotNone(plan_wl)
        ed = plan_wl.edit.text_edits[0]
        after = py_ml[: ed.span.start] + ed.new_text + py_ml[ed.span.end :]
        self.assertEqual(after, "def test_api():\n    pass\n")

        # 2. _plan_restrict_http_methods with space before '(' and ')' inside string/comment
        py_rm = "@frappe.whitelist (allow_guest=True, x='a)b')\ndef update_doc():\n    pass\n"
        fn_pos2 = py_rm.index("def update_doc")
        ctx_rm = _mk_ctx(py_rm, fn_pos2, fn_pos2 + 14, "FR-SEC-009", SourceLanguage.PYTHON)
        plan_rm = _plan_restrict_http_methods(ctx_rm)
        self.assertIsNotNone(plan_rm)
        ed2 = plan_rm.edit.text_edits[0]
        self.assertEqual(
            py_rm[: ed2.span.start] + ed2.new_text + py_rm[ed2.span.end :],
            "@frappe.whitelist (allow_guest=True, x='a)b', methods=['POST'])\ndef update_doc():\n    pass\n",
        )

        # 3. in_list(['a', 'b'], val) -> ['a', 'b'].includes(val)
        js_code = "if (in_list(['a', 'b'], val)) {}\n"
        js_start = js_code.index("in_list")
        js_end = js_code.index("))") + 1
        ctx_js = _mk_ctx(js_code, js_start, js_end, "FR-QL-002", SourceLanguage.JAVASCRIPT)
        plan_js = _plan_use_includes(ctx_js)
        self.assertIsNotNone(plan_js)
        self.assertEqual(plan_js.edit.text_edits[0].new_text, "['a', 'b'].includes(val)")

        # 4. Multi-line snippet sanitized before '# FIXME:' single-line comment
        py_lp = "frappe.local = (\n    {}\n)\n"
        ctx_lp = _mk_ctx(
            py_lp,
            0,
            len(py_lp) - 1,
            "FR-CR-006",
            SourceLanguage.PYTHON,
            fields=(EvidenceField(name="target", value="frappe.local"),),
        )
        plan_lp = _plan_use_local_proxy(ctx_lp)
        self.assertIsNotNone(plan_lp)
        self.assertNotIn("\n", plan_lp.edit.text_edits[0].new_text)

    def test_live_site_bench_bridge_and_live_handlers_hardening(self) -> None:
        import subprocess
        from types import SimpleNamespace
        from frappe_engine.bench_bridge import BenchBridge, BenchBridgeValidationError
        from frappe_engine.live_site import classify_endpoint_response, prepare_endpoint_http_request
        from frappe_lsp.live_handlers import (
            _apply_live_customizations_to_fields,
            handle_compare_metadata,
            handle_peek_records,
        )

        # 1. Origin validation rejects userinfo, query, hash, backslash
        for bad in (
            "http://user:pass@localhost:8000",
            "http://localhost:8000?x=1",
            "http://localhost:8000#frag",
            "http://localhost:8000\\evil",
        ):
            self.assertFalse(
                prepare_endpoint_http_request(
                    origin=bad, site="demo.local", principal="u", dotted_endpoint="frappe.ping"
                ).ok,
                f"Expected rejection for {bad}",
            )

        # 2. classify_endpoint_response parses top-level JSON keys instead of substring match
        ok_resp = classify_endpoint_response(200, b'{"message": "mentions \\"exc\\" in text"}')
        self.assertTrue(ok_resp["business_ok"])
        err_resp = classify_endpoint_response(200, b'{"exc": "Traceback...", "exc_type": "ValidationError"}')
        self.assertFalse(err_resp["business_ok"])

        # 3. Property setter scalar normalization ("0"/"1" -> bool for reqd/hidden/read_only)
        merged = _apply_live_customizations_to_fields(
            [{"fieldname": "title", "fieldtype": "Data", "label": "Title", "reqd": True}],
            [],
            [{"field_name": "title", "property": "reqd", "value": "0"}],
        )
        self.assertIs(merged[0]["reqd"], False)

        # 4. BenchBridge refuses arbitrary '{' without sentinel & rejects all-invalid peek fields
        with tempfile.TemporaryDirectory() as tmpdir:
            bench = pathlib.Path(tmpdir) / "bench"
            (bench / "sites" / "demo.local").mkdir(parents=True)
            (bench / "sites" / "demo.local" / "site_config.json").write_text("{}", encoding="utf-8")
            fake_engine = SimpleNamespace(
                get_snapshot=lambda: SimpleNamespace(
                    discovery=SimpleNamespace(bench_root=str(bench), sites_dir=str(bench / "sites"), mode="bench"),
                    doctypes={"User": SimpleNamespace(name="User", fields={})},
                    reports={},
                    merged_hooks=None,
                ),
                get_doctype=lambda name: SimpleNamespace(name=name, fields={}) if name == "User" else None,
                get_effective_doctype=lambda name: SimpleNamespace(name=name, fields={}) if name == "User" else None,
            )

            # Arbitrary '{' without sentinel must raise ValueError
            bridge_no_sentinel = BenchBridge(
                fake_engine,
                allow_bench_execution=True,
                runner=lambda *a, **kw: SimpleNamespace(returncode=0, stdout='{"rogue": true}\n', stderr=""),
            )
            with self.assertRaises(ValueError):
                bridge_no_sentinel.inspect_live_customizations("demo.local", "User")

            # All-invalid peek fields must raise BenchBridgeValidationError
            with self.assertRaises(BenchBridgeValidationError):
                bridge_no_sentinel.peek_live_records(site="demo.local", doctype="User", fields=["bad;field", "a-b"])

            # TimeoutExpired caught cleanly by live_handlers
            def _raise_timeout(*_a, **_kw):
                raise subprocess.TimeoutExpired(cmd=["python"], timeout=30)

            bridge_timeout = BenchBridge(fake_engine, allow_bench_execution=True, runner=_raise_timeout)
            r_peek = handle_peek_records(
                fake_engine,
                {"site": "demo.local", "doctype": "User", "execute": True, "userConfirmed": True},
                bridge=bridge_timeout,
            )
            self.assertFalse(r_peek["ok"])
            self.assertIn("timed out", r_peek["error"].lower())

            r_cmp = handle_compare_metadata(
                fake_engine,
                {"site": "demo.local", "doctype": "User", "execute": True, "userConfirmed": True},
                bridge=bridge_timeout,
            )
            self.assertFalse(r_cmp["ok"])
            self.assertIn("timed out", r_cmp["error"].lower())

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
        rules_dir = _PY_ROOT / "frappe_engine" / "diagnostics" / "rules"
        raw_fs_re = _re.compile(r'frozenset\(\s*\{')
        offenders = []
        for pyf in sorted(rules_dir.glob("*.py")):
            txt = pyf.read_text(encoding="utf-8")
            if raw_fs_re.search(txt):
                offenders.append(pyf.name)
        self.assertEqual(offenders, [], f"Found raw string frozenset({{...}}) in rules/: {offenders}")

    def test_scaffold_plans_rejects_output_path_outside_workspace_roots(self) -> None:
        from frappe_engine.bench_graph import FrappeEngine
        from frappe_engine.scaffold_plans import ScaffoldKind, prepare_scaffold_plan

        with tempfile.TemporaryDirectory() as tmpdir:
            bench = pathlib.Path(tmpdir) / "bench"
            outside = pathlib.Path(tmpdir) / "outside.d.ts"
            app = bench / "apps" / "demo_app" / "demo_app"
            dt_dir = app / "demo_module" / "doctype" / "demo_doc"
            dt_dir.mkdir(parents=True)
            (bench / "sites").mkdir(parents=True)
            (bench / "sites" / "apps.txt").write_text("demo_app\n", encoding="utf-8")
            (app / "hooks.py").write_text('app_name = "demo_app"\n', encoding="utf-8")
            (app / "modules.txt").write_text("Demo Module\n", encoding="utf-8")
            (dt_dir / "demo_doc.json").write_text(
                json.dumps({"name": "Demo Doc", "module": "Demo Module", "fields": []}),
                encoding="utf-8",
            )
            eng = FrappeEngine(storage_dir=str(pathlib.Path(tmpdir) / "store"))
            try:
                eng.initialize([str(bench)], force_reindex=True)
                plan = prepare_scaffold_plan(
                    eng,
                    kind=ScaffoldKind.TYPESCRIPT_INTERFACE,
                    params={"doctype": "Demo Doc", "output_path": str(outside)},
                )
                self.assertFalse(plan.ok)
                self.assertIn("outside authorized workspace", (plan.error or "").lower())
            finally:
                eng.close()


class TestPlan10c6PackagingAndTests(unittest.TestCase):
    def test_verify_package_require_verified_and_vsix_native_sha256(self) -> None:
        import hashlib
        import importlib.util
        import zipfile

        repo_root = _PY_ROOT.parent
        spec = importlib.util.spec_from_file_location("verify_package", repo_root / "build" / "verify_package.py")
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        with tempfile.TemporaryDirectory() as tmpdir:
            root = pathlib.Path(tmpdir)
            manifest_path = root / "bundled" / "native" / "manifest.json"
            manifest_path.parent.mkdir(parents=True)
            unverified_manifest = {
                "schema_version": 1,
                "target": "linux-x64",
                "pins": {"tree-sitter": "0.25.2", "tree-sitter-javascript": "0.25.0"},
                "python_cells": [
                    {
                        "python_tag": "cp312",
                        "abi_tag": "cp312",
                        "relative_root": "bundled/native/linux-x64/cp312",
                        "status": "unverified",
                        "files": [],
                    }
                ],
                "grammar": {
                    "python_tag": "cp310",
                    "abi_tag": "abi3",
                    "relative_root": "bundled/native/linux-x64/grammar",
                    "status": "unverified",
                    "files": [],
                },
            }
            manifest_path.write_text(json.dumps(unverified_manifest), encoding="utf-8")

            # Default dev mode permits unverified placeholder; --require-verified must reject it
            self.assertEqual(mod.verify_manifest(manifest_path, repo_root=root), [])
            strict_errors = mod.verify_manifest(manifest_path, repo_root=root, require_verified=True)
            self.assertTrue(any("unverified" in e.lower() or "empty" in e.lower() for e in strict_errors), strict_errors)

            # VSIX check must confirm manifest-listed .so files exist in VSIX with matching SHA-256
            good_bytes = b"\x7fELFfake-so"
            good_sha = hashlib.sha256(good_bytes).hexdigest()
            verified_manifest = {
                "schema_version": 1,
                "target": "linux-x64",
                "pins": {"tree-sitter": "0.25.2", "tree-sitter-javascript": "0.25.0"},
                "python_cells": [
                    {
                        "python_tag": "cp312",
                        "abi_tag": "cp312",
                        "relative_root": "bundled/native/linux-x64/cp312",
                        "status": "verified",
                        "files": [{"path": "tree_sitter/_binding.so", "sha256": good_sha}],
                    }
                ],
                "grammar": {
                    "python_tag": "cp310",
                    "abi_tag": "abi3",
                    "relative_root": "bundled/native/linux-x64/grammar",
                    "status": "verified",
                    "files": [{"path": "tree_sitter_javascript/_binding.so", "sha256": good_sha}],
                },
            }

            def _build_vsix(vsix_file: pathlib.Path, *, include_native: bool, tamper: bool = False) -> None:
                with zipfile.ZipFile(vsix_file, "w") as zf:
                    zf.writestr("extension/package.json", "{}")
                    zf.writestr("extension/dist/extension.js", "")
                    zf.writestr("extension/dist/webview/frappe-webview.js", "")
                    zf.writestr("extension/dist/webview/frappe-webview.css", "")
                    zf.writestr("extension/dist/webview/view-bench-dashboard.js", "")
                    zf.writestr("extension/dist/webview/view-doctype-inspector.js", "")
                    zf.writestr("extension/dist/webview/view-doctype-graph.js", "")
                    zf.writestr("extension/dist/webview/view-site-workbench.js", "")
                    zf.writestr("extension/python/lsp_server.py", "")
                    zf.writestr("extension/python/validate_ci.py", "")
                    zf.writestr("extension/snippets/frappe.json", "{}")
                    zf.writestr("extension/skills/demo.md", "#")
                    zf.writestr("extension/bundled/libs/parso/__init__.py", "")
                    zf.writestr("extension/bundled/native/manifest.json", json.dumps(verified_manifest))
                    if include_native:
                        payload = b"TAMPERED" if tamper else good_bytes
                        zf.writestr("extension/bundled/native/linux-x64/cp312/tree_sitter/_binding.so", payload)
                        zf.writestr("extension/bundled/native/linux-x64/grammar/tree_sitter_javascript/_binding.so", good_bytes)

            vsix_missing = root / "missing.vsix"
            _build_vsix(vsix_missing, include_native=False)
            missing_errs = mod.verify_vsix(vsix_missing)
            self.assertTrue(any("_binding.so" in e for e in missing_errs), missing_errs)

            vsix_tampered = root / "tampered.vsix"
            _build_vsix(vsix_tampered, include_native=True, tamper=True)
            tamper_errs = mod.verify_vsix(vsix_tampered)
            self.assertTrue(any("sha-256" in e.lower() or "mismatch" in e.lower() for e in tamper_errs), tamper_errs)

            vsix_ok = root / "ok.vsix"
            _build_vsix(vsix_ok, include_native=True, tamper=False)
            self.assertEqual(mod.verify_vsix(vsix_ok), [])

    def test_verify_docs_checks_devcontainer_notifications_and_parity(self) -> None:
        import importlib.util

        repo_root = _PY_ROOT.parent
        spec = importlib.util.spec_from_file_location("verify_docs", repo_root / "build" / "verify_docs.py")
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        md_files = {p.relative_to(repo_root).as_posix() for p in mod.collect_markdown_files(repo_root)}
        self.assertIn(".devcontainer/README.md", md_files)

        notifs = mod.collect_emitted_lsp_notifications(repo_root)
        expected_notifs = {
            "frappe/parser_progress",
            "frappe/metadata_ready",
            "frappe/parser_initialized",
            "frappe/benchDetected",
            "frappe/mcpReady",
            "frappe/mcpLog",
            "frappe/editorContextChanged",
        }
        self.assertTrue(expected_notifs.issubset(notifs), f"Missing notifications: {expected_notifs - notifs}")
        self.assertEqual(mod.verify_docs_parity(repo_root), [])

    def test_lsp_common_lazy_server_import_and_ci_bundled_libs_path(self) -> None:
        import subprocess

        repo_root = _PY_ROOT.parent
        # Importing lsp_common.native_bundle must not require lsprotocol/pygls to be installed.
        probe = (
            "import sys; "
            f"sys.path.insert(0, {str(_PY_ROOT)!r}); "
            "sys.modules['lsprotocol'] = None; "
            "sys.modules['lsprotocol.types'] = None; "
            "sys.modules['pygls'] = None; "
            "from lsp_common.native_bundle import load_js_parser, reset_native_cache; "
            "print('OK', callable(load_js_parser), callable(reset_native_cache))"
        )
        proc = subprocess.run(
            [sys.executable, "-c", probe],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}\nstdout: {proc.stdout}")
        self.assertIn("OK True True", proc.stdout)

        # ToolServer and ToolServerConfig must remain importable from lsp_common
        from lsp_common import ToolServer, ToolServerConfig

        self.assertIsNotNone(ToolServer)
        self.assertIsNotNone(ToolServerConfig)

        # noxfile.py must own the real bundled/libs + bundled/native workflow without mutating lockfiles in setup/build_package
        nox_text = (repo_root / "noxfile.py").read_text(encoding="utf-8")
        for session_name in ("def setup(", "def lint(", "def tests(", "def e2e(", "def build_package(", "def update_packages("):
            self.assertIn(session_name, nox_text, f"noxfile.py missing session {session_name}")
        self.assertIn("build.package_native", nox_text)
        self.assertIn("build/verify_package.py", nox_text)
        self.assertIn("build/verify_docs.py", nox_text)
        self.assertIn("bundled/libs", nox_text)
        self.assertNotIn(
            "_update_pip_packages",
            nox_text.split("def setup(", 1)[1].split("def update_packages(", 1)[0],
            "setup/build_package must not mutate lockfiles via _update_pip_packages",
        )

        # CI and release workflows must delegate verification steps to noxfile.py on Python 3.11
        for wf_rel in (".github/workflows/ci.yml", ".github/workflows/release.yml"):
            text = (repo_root / wf_rel).read_text(encoding="utf-8")
            self.assertIn("requirements-dev.txt", text, f"{wf_rel} must install nox via requirements-dev.txt")
            for sess in ("setup", "lint", "tests", "e2e"):
                self.assertIn(f"python -m nox -s {sess}", text, f"{wf_rel} must run nox session {sess}")
        ci_text = (repo_root / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        self.assertIn("python -m nox -s build_package", ci_text)


if __name__ == "__main__":
    unittest.main()

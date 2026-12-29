"""Unit and contract tests for LSP diagnostics controller, mapping, and CodeActions (Task 06.1)."""

from __future__ import annotations

import asyncio
import pathlib
import tempfile
import threading
import time
import unittest

import lsprotocol.types as lsp

from frappe_engine.diagnostics.context import CancellationToken, ValidationRequest
from frappe_engine.diagnostics.fixes.edits import (
    ActionKind,
    ActionPlan,
    ActionRisk,
    CreateFileOp,
    Utf16Position,
    Utf16Range,
    VersionedTextEdit,
    WorkspaceEditPlan,
)
from frappe_engine.diagnostics.models import (
    DiagnosticFinding,
    DiagnosticResult,
    DiagnosticSeverity,
    ValidationStatus,
)
from frappe_engine.diagnostics.policy import HostDiagnosticConfig, parse_host_settings
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.spans import SourceMap, SourceMapError, SourceSpan
from frappe_engine.models import (
    AnalysisSource,
    BufferRevision,
    DiskRevision,
    SourceLanguage,
    digest_source_text,
)
from frappe_engine.storage.cache_store import DiagnosticCacheStore
from frappe_engine.storage.sqlite_store import SqliteStore
from frappe_lsp.code_actions import LspCodeActionProvider
from frappe_lsp.diagnostic_mapping import (
    finding_to_lsp_diagnostic,
    workspace_edit_plan_to_lsp,
)
from frappe_lsp.diagnostics import LspDiagnosticsController


def _make_test_finding(
    text: str,
    span: SourceSpan,
    *,
    rule_id: str = "FR-UX-001",
    severity: DiagnosticSeverity = DiagnosticSeverity.WARNING,
    message: str = "Wrap user message",
    discriminator: str = "d1",
) -> DiagnosticFinding:
    from frappe_engine.diagnostics.models import (
        BranchRef,
        CapturedSourceIdentity,
        Evidence,
        FindingKey,
        ProofOrigin,
        SourceRole,
    )

    digest = digest_source_text(text)
    src_id = CapturedSourceIdentity(
        canonical_path="/bench/apps/my_app/my_app/a.py",
        origin="live_editor",
        language=SourceLanguage.PYTHON,
        role=SourceRole.ANY,
        text_digest=digest,
        revision=BufferRevision(1, 1, 1, digest),
        engine_epoch=1,
        source_generation=1,
    )
    ev = Evidence(
        branch=BranchRef(rule_id=rule_id, branch="default"),
        kind="diagnostic",
        subject_span=span,
        primary_span=span,
        suppression_span=span,
        discriminator=discriminator,
        proof_origin=ProofOrigin.EXACT,
        fields=(),
    )
    return DiagnosticFinding(
        key=FindingKey(
            rule_id=rule_id,
            source=src_id,
            subject_span=span,
            discriminator=discriminator,
        ),
        primary_span=span,
        severity=severity,
        message=message,
        evidence=(ev,),
    )


class TestLspDiagnosticMapping(unittest.TestCase):
    """Exact UTF-16 coordinate mapping and WorkspaceEdit conversion."""

    def test_utf16_astral_mapping_matches_protocol_example(self) -> None:
        # Protocol contract: for "a😀b\r\nç", 'b' is [2,3) in code points -> LSP line 0 cols 3..4
        text = "a😀b\r\nç"
        smap = SourceMap(text)
        finding = _make_test_finding(text, SourceSpan(2, 3))
        diag = finding_to_lsp_diagnostic(
            finding,
            smap,
            session_id="sess-1",
            publication_id="pub-1",
            source_generation=7,
            document_instance=2,
            document_version=5,
            text_digest=digest_source_text(text),
            include_data=True,
        )
        self.assertEqual(diag.source, "frappe")
        self.assertEqual(diag.code, "FR-UX-001")
        self.assertIsNotNone(diag.code_description)
        assert diag.code_description is not None
        self.assertEqual(
            diag.code_description.href,
            "https://saivineeth100.github.io/frappe-vscode/docs/diagnostics/rules/ux.html#fr-ux-001",
        )
        self.assertEqual(diag.severity, lsp.DiagnosticSeverity.Warning)
        self.assertEqual(diag.range.start, lsp.Position(line=0, character=3))
        self.assertEqual(diag.range.end, lsp.Position(line=0, character=4))
        self.assertIsInstance(diag.data, dict)
        assert isinstance(diag.data, dict)
        self.assertEqual(diag.data["session"], "sess-1")
        self.assertEqual(diag.data["publication"], "pub-1")
        self.assertEqual(diag.data["document_instance"], 2)
        self.assertEqual(diag.data["document_version"], 5)

    def test_invalid_span_never_clamps_and_raises_source_map_error(self) -> None:
        text = "a\r\nb"
        smap = SourceMap(text)
        # Splitting CRLF at index 2 is illegal and must raise, never clamp.
        finding = _make_test_finding(
            text,
            SourceSpan(2, 3),
            rule_id="FR-DT-001",
            severity=DiagnosticSeverity.ERROR,
            message="Bad span",
            discriminator="bad",
        )
        with self.assertRaises(SourceMapError):
            finding_to_lsp_diagnostic(finding, smap)

    def test_workspace_edit_plan_to_lsp_preserves_needs_confirmation_and_create_file(self) -> None:
        plan = WorkspaceEditPlan(
            text_edits=(
                VersionedTextEdit(
                    file_path="/bench/apps/my_app/my_app/patches.txt",
                    version=3,
                    range_utf16=Utf16Range(Utf16Position(0, 0), Utf16Position(0, 0)),
                    span=SourceSpan(0, 0),
                    new_text="[post_model_sync]\nmy_app.patches.p1\n",
                ),
            ),
            create_files=(
                CreateFileOp(
                    file_path="/bench/apps/my_app/my_app/patches.txt",
                    content="",
                    ignore_if_exists=True,
                ),
            ),
            annotation_label="Register patch in patches.txt",
            needs_confirmation=True,
        )
        ws_edit = workspace_edit_plan_to_lsp(plan)
        self.assertIsNotNone(ws_edit.document_changes)
        self.assertEqual(len(ws_edit.document_changes or []), 2)
        self.assertIsNotNone(ws_edit.change_annotations)
        ann = next(iter((ws_edit.change_annotations or {}).values()))
        self.assertTrue(ann.needs_confirmation)
        self.assertEqual(ann.label, "Register patch in patches.txt")


class TestLspDiagnosticsController(unittest.TestCase):
    """Debouncing, currentness gate, cache write admission, and settings sync."""

    def test_publish_clear_and_disabled_setting(self) -> None:
        published: list[tuple[str, int | None, list[lsp.Diagnostic]]] = []

        def _publish(uri: str, version: int | None, diags: list[lsp.Diagnostic]) -> None:
            published.append((uri, version, diags))

        controller = LspDiagnosticsController(
            validation_service=ValidationService(),
            publish_fn=_publish,
            debounce_ms=10,
        )
        try:
            uri = "file:///bench/apps/my_app/my_app/a.py"
            code = 'frappe.throw("Untranslated")\n'
            res = controller.validate_open_document_sync(
                uri=uri,
                fs_path="/bench/apps/my_app/my_app/a.py",
                text=code,
                language_id="python",
                version=1,
                app_name="my_app",
                rel_path="my_app/a.py",
            )
            self.assertIn(res.status, (ValidationStatus.COMPLETE, ValidationStatus.PARTIAL))
            self.assertEqual(len(published), 1)
            self.assertEqual(published[-1][0], uri)
            self.assertEqual(published[-1][1], 1)
            self.assertTrue(any(d.code == "FR-UX-001" for d in published[-1][2]))

            # Disabling diagnostics via settings must clear all published diagnostics.
            ack = controller.update_host_config({"enabled": False})
            self.assertEqual(ack["status"], "accepted")
            self.assertEqual(published[-1][0], uri)
            self.assertEqual(published[-1][2], [])

            # Subsequent validation while disabled produces no findings and publishes nothing new.
            count_before = len(published)
            res2 = controller.validate_open_document_sync(
                uri=uri,
                fs_path="/bench/apps/my_app/my_app/a.py",
                text=code,
                language_id="python",
                version=2,
                app_name="my_app",
                rel_path="my_app/a.py",
            )
            self.assertEqual(res2.status, ValidationStatus.NOT_APPLICABLE)
            self.assertEqual(len(published), count_before)
        finally:
            controller.shutdown()

    def test_stale_result_never_overwrites_newer_publication(self) -> None:
        published: list[tuple[str, int | None, list[lsp.Diagnostic]]] = []
        controller = LspDiagnosticsController(
            validation_service=ValidationService(),
            publish_fn=lambda u, v, d: published.append((u, v, d)),
            debounce_ms=10,
        )
        try:
            uri = "file:///bench/apps/my_app/my_app/a.py"
            # Version 2 is published cleanly.
            controller.validate_open_document_sync(
                uri=uri,
                fs_path="/bench/apps/my_app/my_app/a.py",
                text='frappe.throw(_("Clean"))\n',
                language_id="python",
                version=2,
                app_name="my_app",
                rel_path="my_app/a.py",
            )
            self.assertEqual(len(published), 1)
            self.assertEqual(published[-1][2], [])

            # Stale version 1 attempt must be discarded by the currentness gate.
            stale_res = controller.validate_open_document_sync(
                uri=uri,
                fs_path="/bench/apps/my_app/my_app/a.py",
                text='frappe.throw("Stale bad")\n',
                language_id="python",
                version=1,
                app_name="my_app",
                rel_path="my_app/a.py",
            )
            self.assertEqual(stale_res.status, ValidationStatus.STALE)
            self.assertEqual(len(published), 1)
        finally:
            controller.shutdown()

    def test_sole_cache_admission_gate_only_persists_complete_disk_results(self) -> None:
        from frappe_engine.queries import SemanticQueryService

        with tempfile.TemporaryDirectory() as tmp:
            db_path = pathlib.Path(tmp) / "index.sqlite"
            store = SqliteStore(db_path)
            cache_store = DiagnosticCacheStore(store)
            query_svc = SemanticQueryService(store)
            disk_file = pathlib.Path(tmp) / "a.py"
            code = 'frappe.throw("Untranslated")\n'
            disk_file.write_text(code, encoding="utf-8")
            canonical = str(disk_file.resolve())
            digest = digest_source_text(code)

            # Seed file row in SQLite store so cache slot has a target row.
            with store.write_transaction() as conn:
                conn.execute(
                    """
                    INSERT INTO files (
                        file_path, app_id, kind, rel_path,
                        dev, ino, mtime_ns, size_bytes, content_digest, parse_status
                    ) VALUES (?, ?, ?, ?, 0, 0, 1, ?, ?, 'ok')
                    """,
                    (canonical, "my_app", "python", "my_app/a.py", len(code.encode("utf-8")), digest),
                )

            published: list[tuple[str, int | None, list[lsp.Diagnostic]]] = []
            controller = LspDiagnosticsController(
                validation_service=ValidationService(),
                publish_fn=lambda u, v, d: published.append((u, v, d)),
                cache_store=cache_store,
                sqlite_store=store,
            )
            try:
                uri = disk_file.as_uri()
                # Open buffer result must NEVER write to SQLite diagnostic slot.
                controller.validate_open_document_sync(
                    uri=uri,
                    fs_path=canonical,
                    text=code,
                    language_id="python",
                    version=1,
                    app_name="my_app",
                    rel_path="my_app/a.py",
                    lookup=query_svc,
                    all_bench_apps=("frappe", "my_app"),
                )
                self.assertIsNone(cache_store.read_slot(canonical))

                # Close buffer, partial disk result (lookup=None) must NOT persist.
                controller.did_close(uri)
                partial_res = controller.validate_disk_file_sync(
                    uri=uri,
                    fs_path=canonical,
                    text=code,
                    language_id="python",
                    content_digest=digest,
                    app_name="my_app",
                    rel_path="my_app/a.py",
                    lookup=None,
                )
                self.assertEqual(partial_res.status, ValidationStatus.PARTIAL)
                self.assertIsNone(cache_store.read_slot(canonical))

                # Complete stable disk file with lookup -> MUST persist slot.
                disk_res = controller.validate_disk_file_sync(
                    uri=uri,
                    fs_path=canonical,
                    text=code,
                    language_id="python",
                    content_digest=digest,
                    app_name="my_app",
                    rel_path="my_app/a.py",
                    lookup=query_svc,
                    all_bench_apps=("frappe", "my_app"),
                )
                self.assertEqual(disk_res.status, ValidationStatus.COMPLETE)
                slot = cache_store.read_slot(canonical, expected_content_digest=digest)
                self.assertIsNotNone(slot)
                assert slot is not None
                self.assertIn("FR-UX-001", slot)
            finally:
                controller.shutdown()
                store.close()


class TestLspCodeActions(unittest.TestCase):
    """Standard LSP CodeAction + codeAction/resolve + Manual Fix All."""

    def test_code_action_resolve_and_fix_all(self) -> None:
        published: list[tuple[str, int | None, list[lsp.Diagnostic]]] = []
        controller = LspDiagnosticsController(
            validation_service=ValidationService(),
            publish_fn=lambda u, v, d: published.append((u, v, d)),
        )
        provider = LspCodeActionProvider(controller=controller)
        try:
            uri = "file:///bench/apps/my_app/my_app/a.py"
            code = 'frappe.throw("Invalid")\n'
            controller.validate_open_document_sync(
                uri=uri,
                fs_path="/bench/apps/my_app/my_app/a.py",
                text=code,
                language_id="python",
                version=1,
                app_name="my_app",
                rel_path="my_app/a.py",
            )
            diags = published[-1][2]
            self.assertTrue(any(d.code == "FR-UX-001" for d in diags))

            params = lsp.CodeActionParams(
                text_document=lsp.TextDocumentIdentifier(uri=uri),
                range=diags[0].range,
                context=lsp.CodeActionContext(diagnostics=diags),
            )
            actions = provider.provide_code_actions(params)
            self.assertTrue(len(actions) >= 1)
            wrap_actions = [a for a in actions if "wrap" in a.title.lower() or "_(" in a.title]
            self.assertTrue(wrap_actions, f"Expected wrap quick fix in {[a.title for a in actions]}")
            resolved = provider.resolve_code_action(wrap_actions[0])
            self.assertIsNotNone(resolved.edit)

            # Fix All on certified safe-local actions (FR-API-002 / FR-DT-009 etc.)
            uri2 = "file:///bench/apps/my_app/my_app/b.py"
            code2 = 'frappe.db.get_value("User", "Administrator", ignore_permissions=True)\n'
            controller.validate_open_document_sync(
                uri=uri2,
                fs_path="/bench/apps/my_app/my_app/b.py",
                text=code2,
                language_id="python",
                version=3,
                app_name="my_app",
                rel_path="my_app/b.py",
            )
            # plan_fix_all with wrong version must return None
            self.assertIsNone(provider.plan_fix_all(uri=uri2, document_version=99))
        finally:
            controller.shutdown()


import json as _diag_json
import os as _diag_os
import pathlib as _diag_pathlib
import tempfile as _diag_tempfile
from unittest import mock as _diag_mock
from frappe_engine.bench_graph import FrappeEngine as _DiagEngine
from frappe_engine.dependency_tracking import collect_observations as _collect_obs
from frappe_engine.diagnostics.engine_lookup import EngineLookupAdapter as _DiagLookup
from frappe_engine.queries import QueryCoverage as _DiagCoverage
from frappe_engine.storage.sqlite_store import HookRow as _DiagHookRow
from tests._helpers import make_mini_bench


def _make_diag_bench(root: _diag_pathlib.Path):
    bench = make_mini_bench(root.parent)
    app_pkg = bench / "apps" / "demo_app" / "demo_app"
    return (
        app_pkg / "hooks.py",
        app_pkg / "demo_module" / "doctype" / "demo_doc" / "demo_doc.json",
        app_pkg / "api.py",
    )


class TestLspDiagnosticsCacheAndLookup(unittest.TestCase):
    def test_diagnostic_disk_cache_writes_reads_and_clears_end_to_end(self) -> None:
        with _diag_tempfile.TemporaryDirectory() as tmp:
            bench = _diag_pathlib.Path(tmp) / "bench"
            _, _, api_py = _make_diag_bench(bench)
            engine = _DiagEngine(str(bench))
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
                lookup = _DiagLookup(engine)
                text = api_py.read_text(encoding="utf-8")
                uri = api_py.as_uri()
                fs_path = _diag_os.path.normcase(_diag_os.path.realpath(str(api_py)))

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
                with _diag_mock.patch.object(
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
        with _diag_tempfile.TemporaryDirectory() as tmp:
            bench = _diag_pathlib.Path(tmp) / "bench"
            hooks_py, dt_json, api_py = _make_diag_bench(bench)
            engine = _DiagEngine(str(bench))
            try:
                engine.initialize([str(bench)], str(bench))
                lookup = _DiagLookup(engine)

                with _collect_obs() as obs_collector:
                    hooks_res = lookup.get_hooks("doc_events", doctype_key="Demo Doc")
                    dt_res = lookup.get_doctype("Demo Doc")
                self.assertEqual(hooks_res.coverage, _DiagCoverage.PRESENT)
                self.assertIsNotNone(hooks_res.value)
                self.assertTrue(all(isinstance(r, _DiagHookRow) for r in hooks_res.value))
                self.assertTrue(any(r.target_path == "demo_app.api.on_validate" for r in hooks_res.value))
                self.assertEqual(dt_res.coverage, _DiagCoverage.PRESENT)
                self.assertGreater(len(obs_collector), 0)

                self.assertTrue(lookup.file_exists(str(api_py)))
                self.assertFalse(lookup.file_exists(str(bench / "apps" / "demo_app" / "nonexistent.py")))
                self.assertIn("on_validate", lookup.get_file_text(str(api_py)) or "")
                self.assertIsNotNone(lookup.get_file_text(str(hooks_py)))
                self.assertIsNotNone(lookup.get_file_text(str(dt_json)))
            finally:
                engine.close()

    def test_engine_lookup_file_exists_and_get_hooks_sqlite_and_override_chain_fallback(self) -> None:
        from frappe_engine.bench_graph import FrappeEngine
        from frappe_engine.diagnostics.engine_lookup import EngineLookupAdapter
        from frappe_engine.queries import QueryCoverage

        with _diag_tempfile.TemporaryDirectory() as tmpdir:
            bench = make_mini_bench(_diag_pathlib.Path(tmpdir))
            cache_dir = _diag_pathlib.Path(tmpdir) / "cache"
            engine = FrappeEngine(storage_dir=str(cache_dir))
            try:
                engine.initialize([str(bench)], force_reindex=True)
                lookup = EngineLookupAdapter(engine)

                # 1. file_exists on an unindexed disk file inside allowed_roots MUST return True
                readme_path = str(bench / "apps" / "demo_app" / "demo_app" / "README.txt")
                self.assertTrue(lookup.file_exists(readme_path))
                # Outside root MUST return False
                outside = _diag_pathlib.Path(tmpdir) / "outside.txt"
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

            bad_json = _diag_json.dumps(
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

if __name__ == "__main__":
    unittest.main()

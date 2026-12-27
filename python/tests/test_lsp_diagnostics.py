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


if __name__ == "__main__":
    unittest.main()

"""TDD tests for Plan 10b.5 hardening items."""

from __future__ import annotations

from enum import StrEnum
import os
import pathlib
import tempfile
from types import SimpleNamespace
from typing import Any
import unittest

from frappe_engine.diagnostics.fixes.cross_file import _plan_register_patch
from frappe_engine.diagnostics.fixes.planner import FixPlanner
from frappe_engine.diagnostics.fixes.registry import FixContext
from frappe_engine.diagnostics.fixes.security_and_tx import _plan_restrict_http_methods
from frappe_engine.diagnostics.models import (
    BranchRef,
    CapturedSourceIdentity,
    DiagnosticFinding,
    DiagnosticSeverity,
    Evidence,
    EvidenceField,
    FindingKey,
    ProofOrigin,
    SourceDomain,
    SourceRole,
    SubjectKind,
)
from frappe_engine.diagnostics.prospective import (
    FileEdit,
    ProspectiveProofResult,
    ProspectiveStatus,
    ProspectiveValidator,
    TextReplacement,
    _CandidateOverlayLookup,
)
from frappe_engine.models import (
    AnalysisSource,
    BufferRevision,
    SourceLanguage,
    digest_source_text,
)
from frappe_engine.security import read_bounded_regular_bytes
from frappe_engine.spans import SourceMap, SourceSpan
from frappe_engine.storage.cache_store import DiagnosticCacheStore
from frappe_engine.storage.sqlite_store import SqliteStore


def _make_source(path: str, text: str, lang: SourceLanguage = SourceLanguage.PYTHON) -> AnalysisSource:
    return AnalysisSource(
        canonical_path=path,
        origin="live_editor",
        language=lang,
        text=text,
        revision=BufferRevision(1, 1, 1, digest_source_text(text)),
        source_generation=1,
    )


def _make_finding(
    src: AnalysisSource,
    rule_id: str,
    span: SourceSpan,
    message: str = "Issue",
    fields: dict[str, str] | None = None,
) -> DiagnosticFinding:
    ident = CapturedSourceIdentity(
        canonical_path=src.canonical_path,
        origin=src.origin,
        language=src.language,
        role=next(iter(SourceRole)),
        text_digest=digest_source_text(src.text),
        revision=src.revision,
        engine_epoch=1,
        source_generation=src.source_generation,
    )
    ev_fields = tuple(EvidenceField(name=k, value=v) for k, v in (fields or {}).items())
    return DiagnosticFinding(
        key=FindingKey(rule_id=rule_id, source=ident, subject_span=span, discriminator="test"),
        primary_span=span,
        severity=DiagnosticSeverity.WARNING,
        message=message,
        evidence=(
            Evidence(
                branch=BranchRef(rule_id=rule_id, branch="0"),
                kind=SubjectKind.CALL,
                subject_span=span,
                primary_span=span,
                suppression_span=span,
                discriminator="test",
                proof_origin=next(iter(ProofOrigin)),
                fields=ev_fields,
            ),
        ),
    )


class TestPlan10bHardening(unittest.TestCase):
    def test_security_read_bounded_regular_bytes_rejects_direct_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            real_file = pathlib.Path(tmp) / "real.json"
            real_file.write_text('{"ok": true}', encoding="utf-8")
            link_file = pathlib.Path(tmp) / "link.json"
            os.symlink(real_file, link_file)

            self.assertEqual(read_bounded_regular_bytes(real_file), b'{"ok": true}')
            with self.assertRaises(OSError):
                read_bounded_regular_bytes(link_file)

    def test_cache_store_preserves_deduplicated_touches_on_rejected_write_slot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = SqliteStore(pathlib.Path(tmp) / "idx.sqlite")
            cache = DiagnosticCacheStore(store)
            with cache._touch_lock:
                for _ in range(5):
                    cache._record_touch("/a.py")
                cache._record_touch("/b.py")
            # Attempt a rejected write (file does not exist in `files` table -> returns False)
            ok = cache.write_slot("/missing.py", '{"findings": []}')
            self.assertFalse(ok)
            self.assertIn("/a.py", cache._touched_paths)
            self.assertIn("/b.py", cache._touched_paths)
            self.assertEqual(len(cache._touched_paths), 2)
            store.close()

    def test_cross_file_register_patch_section_aware_and_utf16_column(self) -> None:
        existing = "[pre_model_sync]\nmy_app.patches.p1\n\n[post_model_sync]\nmy_app.patches.p2\n"
        lookup = SimpleNamespace(get_file_text=lambda p: existing if p.endswith("patches.txt") else None)
        src = _make_source("/bench/apps/my_app/my_app/patches/p3.py", "def execute():\n    pass\n")
        finding = _make_finding(
            src,
            "FR-PT-003",
            SourceSpan(0, 10),
            "Unregistered patch",
            fields={"module": "my_app.patches.p3", "section": "pre_model_sync"},
        )
        ctx = FixContext(
            source=src,
            finding=finding,
            source_map=SourceMap(src.text),
            app_name="my_app",
            rel_path="my_app/patches/p3.py",
            lookup=lookup,
        )
        plan = _plan_register_patch(ctx)
        self.assertIsNotNone(plan)
        te = plan.edit.text_edits[0]
        patched = existing[: te.span.start] + te.new_text + existing[te.span.end :]
        self.assertLess(patched.index("my_app.patches.p3"), patched.index("[post_model_sync]"))

        # Astral UTF-16 column check when appending without trailing newline
        emoji_existing = "my_app.patches.p1 # 🚀"
        lookup2 = SimpleNamespace(get_file_text=lambda p: emoji_existing if p.endswith("patches.txt") else None)
        finding2 = _make_finding(
            src,
            "FR-PT-003",
            SourceSpan(0, 10),
            "Unregistered patch",
            fields={"module": "my_app.patches.p3"},
        )
        ctx2 = FixContext(
            source=src,
            finding=finding2,
            source_map=SourceMap(src.text),
            app_name="my_app",
            rel_path="my_app/patches/p3.py",
            lookup=lookup2,
        )
        plan2 = _plan_register_patch(ctx2)
        self.assertIsNotNone(plan2)
        expected_utf16_col = len(emoji_existing.encode("utf-16-le")) // 2
        self.assertEqual(plan2.edit.text_edits[0].range_utf16.start.character, expected_utf16_col)

    def test_security_fix_restrict_http_methods_exact_token_and_multiline(self) -> None:
        custom_src = "@frappe.whitelist_custom()\ndef foo():\n    frappe.db.set_value('ToDo', '1', 'status', 'Closed')\n"
        idx = custom_src.index("def foo")
        src1 = _make_source("/a.py", custom_src)
        finding = _make_finding(src1, "FR-SEC-002", SourceSpan(idx, idx + 7), "Unrestricted methods")
        ctx = FixContext(source=src1, finding=finding, source_map=SourceMap(src1.text))
        self.assertIsNone(_plan_restrict_http_methods(ctx))

        multi_src = "@frappe.whitelist(\n    allow_guest=True\n)\ndef bar():\n    pass\n"
        idx2 = multi_src.index("def bar")
        src2 = _make_source("/b.py", multi_src)
        finding2 = _make_finding(src2, "FR-SEC-002", SourceSpan(idx2, idx2 + 7), "Unrestricted methods")
        ctx2 = FixContext(source=src2, finding=finding2, source_map=SourceMap(src2.text))
        plan2 = _plan_restrict_http_methods(ctx2)
        self.assertIsNotNone(plan2)
        te = plan2.edit.text_edits[0]
        updated = multi_src[: te.span.start] + te.new_text + multi_src[te.span.end :]
        self.assertIn("methods=['POST']", updated)

    def test_planner_plan_fix_all_guards_non_clean_prospective_statuses(self) -> None:
        text = 'app_name = "my_app"\njenv = {"methods": []}\n'
        start = text.index("jenv")
        src = _make_source("/hooks.py", text)
        finding = _make_finding(
            src,
            "FR-HK-012",
            SourceSpan(start, start + 4),
            "Deprecated hook jenv",
            fields={"hook": "jenv", "replacement": "jinja"},
        )
        planner = FixPlanner()

        for bad_status in (
            ProspectiveStatus.INCONCLUSIVE,
            ProspectiveStatus.EXCEEDS_BOUNDS,
            ProspectiveStatus.TIMED_OUT,
        ):
            fake_prospective = SimpleNamespace(
                verify_edit=lambda *_a, _s=bad_status, **_kw: ProspectiveProofResult(
                    status=_s,
                    target_eliminated=False,
                    needs_confirmation=True,
                    reason="unverified",
                )
            )
            plan = planner.plan_fix_all((finding,), src, prospective=fake_prospective)
            self.assertIsNotNone(plan)
            self.assertTrue(
                plan.needs_confirmation and plan.edit.needs_confirmation,
                f"plan_fix_all must require confirmation on {bad_status}",
            )

    def test_prospective_baseline_does_not_leak_candidate_edits_and_overlay_shadows_semantics(self) -> None:
        seen_lookups: list[tuple[str, Any]] = []

        class _FakeValidationService:
            def validate(self, req, cancellation=None):
                seen_lookups.append((req.source.origin, req.lookup))
                return SimpleNamespace(findings=(), status=SimpleNamespace(value="complete"))

        base_lookup = SimpleNamespace(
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

    def test_f079_translations_lookup_route_parses_csv_and_detects_placeholder_mismatch(self) -> None:
        from frappe_engine.bench_graph import FrappeEngine
        from frappe_lsp.editor_handlers import handle_translations_lookup

        with tempfile.TemporaryDirectory() as tmp:
            bench = pathlib.Path(tmp) / "bench"
            (bench / "sites").mkdir(parents=True)
            (bench / "sites" / "apps.txt").write_text("demo_app\n", encoding="utf-8")
            (bench / "sites" / "common_site_config.json").write_text("{}", encoding="utf-8")
            trans_dir = bench / "apps" / "demo_app" / "demo_app" / "translations"
            trans_dir.mkdir(parents=True)
            (bench / "apps" / "demo_app" / "demo_app" / "hooks.py").write_text(
                'app_name = "demo_app"\n', encoding="utf-8"
            )
            (trans_dir / "de.csv").write_text(
                '"Hello {0}","Hallo"\n"Save","Speichern"\n',
                encoding="utf-8",
            )
            engine = FrappeEngine(storage_dir=str(pathlib.Path(tmp) / "cache"))
            engine.initialize([str(bench)], configured_bench_path=str(bench))

            res = handle_translations_lookup(engine, {"sourceText": "Hello {0}"})
            self.assertTrue(res["ok"])
            self.assertEqual(len(res["matches"]), 1)
            self.assertEqual(res["matches"][0]["locale"], "de")
            self.assertEqual(len(res["placeholderMismatches"]), 1)

    def test_as_payload_dict_unwraps_real_pygls_namedtuple_object(self) -> None:
        from frappe_lsp._params import as_payload_dict
        from lsp_common import ToolServer, ToolServerConfig
        from pygls.lsp.server import LanguageServer

        # 1. ToolServer preserves hyphenated rule IDs and dotted site names on frappe/* methods
        ts = ToolServer(ToolServerConfig(tool_module="frappe", tool_display="Frappe"))
        custom_msg = ts.server.protocol.structure_message(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "frappe/configureEditor",
                "params": {
                    "site": "demo.local",
                    "disabledBySite": {"demo.local": ["erpnext"]},
                    "diagnostics": {"enabled": True, "rules": {"FR-SEC-001": "error"}},
                },
            }
        )
        custom_plain = as_payload_dict(custom_msg.params)
        self.assertEqual(custom_plain["site"], "demo.local")
        self.assertEqual(custom_plain["disabledBySite"]["demo.local"], ["erpnext"])
        self.assertEqual(custom_plain["diagnostics"]["rules"]["FR-SEC-001"], "error")

        # 2. Defensive fallback also unwraps default pygls.protocol.Object namedtuples
        raw_srv = LanguageServer("test", "0.1")
        obj_msg = raw_srv.protocol.structure_message(
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "frappe/sqlPreview",
                "params": {
                    "source": "frappe.get_all('User')",
                    "line": 1,
                    "dialect": "mariadb",
                    "items": [{"kind": "doctype", "name": "Demo Item"}],
                },
            }
        )
        obj_plain = as_payload_dict(obj_msg.params)
        self.assertEqual(obj_plain["dialect"], "mariadb")
        self.assertEqual(obj_plain["items"][0]["name"], "Demo Item")


if __name__ == "__main__":
    unittest.main()

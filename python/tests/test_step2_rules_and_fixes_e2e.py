"""Step 2 E2E tests: ValidationService -> LspCodeActionProvider -> FixPlanner + AST rules + VersionProfile."""

from __future__ import annotations

import ast
from dataclasses import replace
from pathlib import Path
import unittest

import lsprotocol.types as lsp

from frappe_engine.bench_graph import FrappeEngine
from frappe_engine.diagnostics.context import ValidationRequest
from frappe_engine.diagnostics.engine_lookup import EngineLookupAdapter
from frappe_engine.diagnostics.fixes.edits import ActionKind
from frappe_engine.diagnostics.fixes.planner import FixPlanner
from frappe_engine.diagnostics.fixes.registry import FixContext
from frappe_engine.diagnostics.models import BranchState
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.models import AnalysisSource, DiskRevision, SourceLanguage, digest_source_text
from frappe_engine.registry import get_registry
from frappe_engine.spans import SourceMap
from frappe_lsp.code_actions import LspCodeActionProvider
from frappe_lsp.diagnostics import LspDiagnosticsController


def _make_source(path: str, text: str, lang: SourceLanguage) -> AnalysisSource:
    digest = digest_source_text(text)
    return AnalysisSource(
        canonical_path=path,
        origin="disk",
        language=lang,
        text=text,
        revision=DiskRevision(
            canonical_path=path,
            dev=0,
            ino=0,
            mtime_ns=0,
            size_bytes=len(text.encode("utf-8")),
            byte_digest=digest,
            text_digest=digest,
        ),
        source_generation=1,
    )


def _apply_lsp_edits(text: str, edit: lsp.WorkspaceEdit) -> str:
    smap = SourceMap(text)
    edits: list[tuple[int, int, str]] = []
    if edit.document_changes:
        for ch in edit.document_changes:
            if isinstance(ch, lsp.TextDocumentEdit):
                for te in ch.edits:
                    s = smap.from_position(te.range.start.line, te.range.start.character)
                    e = smap.from_position(te.range.end.line, te.range.end.character)
                    edits.append((s, e, te.new_text))
    for s, e, new_txt in sorted(edits, key=lambda x: (x[0], x[1]), reverse=True):
        text = text[:s] + new_txt + text[e:]
    return text


class TestStep2RulesAndFixesE2E(unittest.TestCase):
    """End-to-end verification of real rules -> LSP code actions -> workspace edits."""

    def test_version_profile_withholds_api_and_hook_rules_when_clamped(self) -> None:
        svc = ValidationService()
        reg15 = get_registry(15)
        clamped_reg = replace(reg15, clamped=True)
        # Pick a removed Python method from v15 registry
        removed_api = next(iter(reg15.removed_py_methods.keys()))
        code = f"import frappe\n\ndef run():\n    {removed_api}()\n"
        src = _make_source("/bench/apps/demo/demo/a.py", code, SourceLanguage.PYTHON)

        res_unclamped = svc.validate(ValidationRequest(source=src, app_name="demo", rel_path="demo/a.py", registry=reg15))
        self.assertTrue(any(f.rule_id == "FR-API-001" for f in res_unclamped.findings))

        res_clamped = svc.validate(ValidationRequest(source=src, app_name="demo", rel_path="demo/a.py", registry=clamped_reg))
        self.assertFalse(any(f.rule_id == "FR-API-001" for f in res_clamped.findings))
        self.assertTrue(
            any(
                b.ref.rule_id == "FR-API-001" and b.state is BranchState.UNAVAILABLE
                for b in res_clamped.coverage.branches
            )
        )

    def test_real_validation_to_lsp_fix_all_replaces_deprecated_api(self) -> None:
        published: list[tuple[str, list[lsp.Diagnostic]]] = []
        controller = LspDiagnosticsController(publish_fn=lambda uri, _v, diags: published.append((uri, diags)))
        provider = LspCodeActionProvider(controller=controller)
        reg = get_registry(15)
        # Use a removed Python API with concrete replaced_by in v15
        dep_api = None
        dep_repl = None
        for name, info in reg.removed_py_methods.items():
            repl = getattr(info, "replaced_by", None)
            if repl and name != repl:
                dep_api = name
                dep_repl = repl
                break
        assert dep_api and dep_repl

        code = f"import frappe\n\ndef run():\n    return {dep_api}('ToDo', 'T1')\n"
        uri = "file:///bench/apps/demo/demo/api_use.py"
        controller.validate_open_document_sync(
            uri=uri,
            fs_path="/bench/apps/demo/demo/api_use.py",
            text=code,
            version=1,
            app_name="demo",
            rel_path="demo/api_use.py",
            registry=reg,
        )
        ws_edit = provider.plan_fix_all(uri=uri, document_version=1)
        self.assertIsNotNone(ws_edit)
        updated = _apply_lsp_edits(code, ws_edit)
        self.assertIn(dep_repl, updated)
        self.assertNotIn(dep_api, updated)

    def test_report_option_and_label_ast_fixes_leave_valid_syntax(self) -> None:
        svc = ValidationService()
        planner = FixPlanner()
        code = (
            "from frappe import _\n"
            "def get_columns():\n"
            "    # 'label': 'Commented Should Ignore'\n"
            "    return [\n"
            "        {'label': 'Customer', 'fieldtype': 'Link', 'options': _('Customer')},\n"
            "    ]\n"
        )
        src = _make_source("/bench/apps/demo/demo/report/sales/sales.py", code, SourceLanguage.PYTHON)
        res = svc.validate(ValidationRequest(source=src, app_name="demo", rel_path="demo/report/sales/sales.py"))
        by_rule = {f.rule_id: f for f in res.findings}
        self.assertIn("FR-RP-001", by_rule)
        self.assertIn("FR-RP-002", by_rule)
        # Commented line must NOT trigger FR-RP-001
        self.assertEqual(len([f for f in res.findings if f.rule_id == "FR-RP-001"]), 1)

        smap = SourceMap(code)
        rp2_plans = planner.plan_for_finding(
            FixContext(finding=by_rule["FR-RP-002"], source=src, source_map=smap, editor_version=1, app_name="demo", rel_path="demo/report/sales/sales.py")
        )
        sep_plan = next(p for p in rp2_plans if p.action_id == "frappe.fix.separate-report-option")
        assert sep_plan.edit is not None
        te = sep_plan.edit.text_edits[0]
        patched = code[: te.span.start] + te.new_text + code[te.span.end :]
        self.assertIn("'options': 'Customer'", patched)
        ast.parse(patched)  # Zero dangling ')' syntax error!

        rp1_plans = planner.plan_for_finding(
            FixContext(finding=by_rule["FR-RP-001"], source=src, source_map=smap, editor_version=1, app_name="demo", rel_path="demo/report/sales/sales.py")
        )
        lbl_plan = next(p for p in rp1_plans if p.action_id == "frappe.fix.wrap-report-label")
        assert lbl_plan.edit is not None
        te1 = lbl_plan.edit.text_edits[0]
        patched1 = code[: te1.span.start] + te1.new_text + code[te1.span.end :]
        self.assertIn("'label': _('Customer')", patched1)
        ast.parse(patched1)

    def test_use_local_proxy_in_if_suite_and_test_whitelist_stack_scoping(self) -> None:
        svc = ValidationService()
        planner = FixPlanner()
        # 1) FR-CR-006 inside an `if:` block -> must keep valid Python syntax
        code_proxy = "import frappe\ndef f(flag):\n    if flag:\n        frappe.db = None\n"
        src_p = _make_source("/bench/apps/demo/demo/p.py", code_proxy, SourceLanguage.PYTHON)
        res_p = svc.validate(ValidationRequest(source=src_p, app_name="demo", rel_path="demo/p.py"))
        finding_p = next(f for f in res_p.findings if f.rule_id == "FR-CR-006")
        plans_p = planner.plan_for_finding(
            FixContext(finding=finding_p, source=src_p, source_map=SourceMap(code_proxy), editor_version=1)
        )
        lp_plan = next(p for p in plans_p if p.action_id == "frappe.fix.use-local-proxy")
        assert lp_plan.edit is not None
        te = lp_plan.edit.text_edits[0]
        patched_p = code_proxy[: te.span.start] + te.new_text + code_proxy[te.span.end :]
        ast.parse(patched_p)

        # 2) FR-SEC-007 on second function must NOT touch first function's decorator
        code_wl = (
            "import frappe\n"
            "@frappe.whitelist()\n"
            "def first_helper():\n"
            "    return 1\n\n"
            "@frappe.whitelist()\n"
            "def second_helper():\n"
            "    return 2\n"
        )
        src_w = _make_source("/bench/apps/demo/demo/test_api.py", code_wl, SourceLanguage.PYTHON)
        res_w = svc.validate(ValidationRequest(source=src_w, app_name="demo", rel_path="demo/test_api.py"))
        sec7 = [f for f in res_w.findings if f.rule_id == "FR-SEC-007"]
        self.assertEqual(len(sec7), 2)
        second_finding = max(sec7, key=lambda f: f.primary_span.start)
        plans_w = planner.plan_for_finding(
            FixContext(finding=second_finding, source=src_w, source_map=SourceMap(code_wl), editor_version=1)
        )
        wl_plan = next(p for p in plans_w if p.action_id == "frappe.fix.use-test-whitelist")
        assert wl_plan.edit is not None
        te_w = wl_plan.edit.text_edits[0]
        patched_w = code_wl[: te_w.span.start] + te_w.new_text + code_wl[te_w.span.end :]
        self.assertEqual(patched_w.count("@frappe.whitelist()"), 1)
        self.assertIn("@frappe.whitelist()\ndef first_helper", patched_w)
        ast.parse(patched_w)

    def test_single_get_value_triggers_fr_dt_004_and_single_read_fix(self) -> None:
        import tempfile, json

        with tempfile.TemporaryDirectory() as td:
            bench = Path(td)
            (bench / "sites").mkdir(parents=True)
            (bench / "sites" / "apps.txt").write_text("demo\n", encoding="utf-8")
            dt_dir = bench / "apps" / "demo" / "demo" / "demo" / "doctype" / "demo_settings"
            dt_dir.mkdir(parents=True)
            (bench / "apps" / "demo" / "demo" / "hooks.py").write_text('app_name = "demo"\n', encoding="utf-8")
            (dt_dir / "demo_settings.json").write_text(
                json.dumps(
                    {
                        "doctype": "DocType",
                        "name": "Demo Settings",
                        "module": "Demo",
                        "issingle": 1,
                        "fields": [{"fieldname": "api_url", "fieldtype": "Data", "label": "API URL"}],
                    }
                ),
                encoding="utf-8",
            )
            engine = FrappeEngine()
            engine.initialize([str(bench)], str(bench))
            lookup = EngineLookupAdapter(engine)
            svc = ValidationService()
            code = "import frappe\ndef run():\n    return frappe.db.get_value('Demo Settings', None, 'api_url')\n"
            src = _make_source(str(bench / "apps" / "demo" / "demo" / "use.py"), code, SourceLanguage.PYTHON)
            res = svc.validate(ValidationRequest(source=src, app_name="demo", rel_path="demo/use.py", lookup=lookup))
            dt4 = next((f for f in res.findings if f.rule_id == "FR-DT-004"), None)
            self.assertIsNotNone(dt4)
            plans = FixPlanner().plan_for_finding(
                FixContext(finding=dt4, source=src, source_map=SourceMap(code), editor_version=1, lookup=lookup)
            )
            sr_plan = next((p for p in plans if p.action_id == "frappe.fix.single-read"), None)
            self.assertIsNotNone(sr_plan)
            assert sr_plan.edit is not None
            self.assertIn("frappe.db.get_single_value", sr_plan.edit.text_edits[0].new_text)

    def test_fr_hk_013_detects_real_missing_asset_file(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            bench = Path(td)
            (bench / "sites").mkdir(parents=True)
            (bench / "sites" / "apps.txt").write_text("demo\n", encoding="utf-8")
            pkg = bench / "apps" / "demo" / "demo"
            (pkg / "public" / "js").mkdir(parents=True)
            (pkg / "public" / "js" / "exists.js").write_text("console.log(1);\n", encoding="utf-8")
            hooks_path = pkg / "hooks.py"
            hooks_code = (
                'app_name = "demo"\n'
                'app_include_js = ["/assets/demo/js/exists.js", "/assets/demo/js/missing.js"]\n'
            )
            hooks_path.write_text(hooks_code, encoding="utf-8")
            engine = FrappeEngine()
            engine.initialize([str(bench)], str(bench))
            lookup = EngineLookupAdapter(engine)
            svc = ValidationService()
            src = _make_source(str(hooks_path), hooks_code, SourceLanguage.PYTHON)
            res = svc.validate(ValidationRequest(source=src, app_name="demo", rel_path="demo/hooks.py", lookup=lookup))
            hk13 = [f for f in res.findings if f.rule_id == "FR-HK-013"]
            self.assertEqual(len(hk13), 1)
            self.assertIn("missing.js", hk13[0].message)

    def test_fr_hk_013_allows_www_route_and_public_relative_assets(self) -> None:
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as td:
            bench = Path(td)
            pkg = bench / "apps" / "demo" / "demo"
            (pkg / "www").mkdir(parents=True)
            (pkg / "public" / "js").mkdir(parents=True)
            (bench / "sites").mkdir()
            (pkg / "__init__.py").write_text("", encoding="utf-8")
            (pkg / "www" / "website_script.py").write_text("def get_context(context):\n    pass\n", encoding="utf-8")
            (pkg / "public" / "custom.js").write_text("console.log(1);\n", encoding="utf-8")
            hooks_path = pkg / "hooks.py"
            hooks_code = (
                'app_name = "demo"\n'
                'web_include_js = ["website_script.js", "custom.js", "nonexistent_script.js"]\n'
            )
            hooks_path.write_text(hooks_code, encoding="utf-8")
            engine = FrappeEngine(storage_dir=str(bench / ".cache"))
            try:
                engine.initialize([str(bench)], str(bench))
                lookup = EngineLookupAdapter(engine)
                svc = ValidationService()
                src = _make_source(str(hooks_path), hooks_code, SourceLanguage.PYTHON)
                res = svc.validate(ValidationRequest(source=src, app_name="demo", rel_path="demo/hooks.py", lookup=lookup))
                hk13 = [f for f in res.findings if f.rule_id == "FR-HK-013"]
                self.assertEqual(len(hk13), 1)
                self.assertIn("nonexistent_script.js", hk13[0].message)
            finally:
                engine.close()


if __name__ == "__main__":
    unittest.main()

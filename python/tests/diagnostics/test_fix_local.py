"""Unit tests for local code, schema, security/tx, and translation/UX quick actions (Plan 05.3)."""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from frappe_engine.diagnostics.context import ValidationRequest
from frappe_engine.diagnostics.fixes import FixContext, FixPlanner
from frappe_engine.diagnostics.prospective import ProspectiveValidator, TextReplacement, apply_text_replacements
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.spans import SourceMap
from frappe_engine.models import AnalysisSource, BufferRevision, SourceLanguage, digest_source_text


def _run_and_plan(
    code: str,
    rule_id: str,
    action_id: str,
    *,
    lang: SourceLanguage = SourceLanguage.PYTHON,
    rel_path: str = "my_app/a.py",
    candidate: str | None = None,
    prospective: ProspectiveValidator | None = None,
):
    src = AnalysisSource(
        canonical_path=f"/b/apps/my_app/{rel_path}",
        origin="live_editor",
        language=lang,
        text=code,
        revision=BufferRevision(1, 1, 1, digest_source_text(code)),
        source_generation=1,
    )
    res = ValidationService().validate(ValidationRequest(source=src, app_name="my_app", rel_path=rel_path))
    matching = [f for f in res.findings if f.rule_id == rule_id]
    assert matching, f"Expected finding {rule_id}, got {[f.rule_id for f in res.findings]}"
    ctx = FixContext(
        finding=matching[0],
        source=src,
        source_map=SourceMap(code),
        editor_version=1,
        app_name="my_app",
        rel_path=rel_path,
        candidate_choice=candidate,
    )
    plans = FixPlanner().plan_for_finding(ctx, prospective=prospective)
    by_id = {p.action_id: p for p in plans}
    return by_id.get(action_id), src


class TestLocalQuickActions(unittest.TestCase):
    def test_ux_translation_and_js_local_fixes_produce_exact_edits(self) -> None:
        pv = ProspectiveValidator(ValidationService())

        # FR-UX-001 -> frappe.fix.wrap-user-message (prospectively proven!)
        plan, src = _run_and_plan('frappe.throw("Invalid")\n', "FR-UX-001", "frappe.fix.wrap-user-message", prospective=pv)
        assert plan is not None and plan.edit is not None
        out = apply_text_replacements(src.text, tuple(TextReplacement(e.span, e.new_text) for e in plan.edit.text_edits))
        self.assertEqual(out, 'frappe.throw(_("Invalid"))\n')

        # FR-TR-004 -> frappe.fix.format-python-after-translation
        plan2, src2 = _run_and_plan('msg = _(f"Hello {name}")\n', "FR-TR-004", "frappe.fix.format-python-after-translation", prospective=pv)
        assert plan2 is not None and plan2.edit is not None
        out2 = apply_text_replacements(src2.text, tuple(TextReplacement(e.span, e.new_text) for e in plan2.edit.text_edits))
        self.assertEqual(out2, 'msg = _("Hello {0}").format(name)\n')

        # FR-QL-002 -> frappe.fix.use-includes
        plan3, src3 = _run_and_plan("if (in_list(arr, x)) {}\n", "FR-QL-002", "frappe.fix.use-includes", lang=SourceLanguage.JAVASCRIPT, rel_path="my_app/a.js")
        assert plan3 is not None and plan3.edit is not None
        out3 = apply_text_replacements(src3.text, tuple(TextReplacement(e.span, e.new_text) for e in plan3.edit.text_edits))
        self.assertEqual(out3, "if (arr.includes(x)) {}\n")

        # FR-CR-008 -> frappe.fix.replace-cur-frm
        plan4, src4 = _run_and_plan("cur_frm.reload_doc();\n", "FR-CR-008", "frappe.fix.replace-cur-frm", lang=SourceLanguage.JAVASCRIPT, rel_path="my_app/a.js")
        assert plan4 is not None and plan4.edit is not None
        out4 = apply_text_replacements(src4.text, tuple(TextReplacement(e.span, e.new_text) for e in plan4.edit.text_edits))
        self.assertEqual(out4, "frm.reload_doc();\n")

    def test_security_and_tx_actions_always_set_needs_confirmation(self) -> None:
        # FR-SEC-001 -> frappe.fix.parameterize-sql
        plan, src = _run_and_plan(
            'frappe.db.sql(f"SELECT * FROM tabToDo WHERE name={n}")\n',
            "FR-SEC-001",
            "frappe.fix.parameterize-sql",
        )
        assert plan is not None and plan.edit is not None
        self.assertTrue(plan.needs_confirmation)
        self.assertTrue(plan.edit.needs_confirmation)
        out = apply_text_replacements(src.text, tuple(TextReplacement(e.span, e.new_text) for e in plan.edit.text_edits))
        self.assertIn("%s", out)
        self.assertIn("(n,)", out)

        # FR-SEC-004 -> frappe.fix.enforce-permission-throw
        plan_perm, src_perm = _run_and_plan(
            "frappe.has_permission('ToDo')\n",
            "FR-SEC-004",
            "frappe.fix.enforce-permission-throw",
        )
        assert plan_perm is not None and plan_perm.edit is not None
        self.assertTrue(plan_perm.needs_confirmation)
        out_perm = apply_text_replacements(src_perm.text, tuple(TextReplacement(e.span, e.new_text) for e in plan_perm.edit.text_edits))
        self.assertEqual(out_perm, "frappe.has_permission('ToDo', throw=True)\n")


import ast as _fl_ast
from pathlib import Path as _FlPath
from frappe_engine.bench_graph import FrappeEngine as _FlEngine
from frappe_engine.diagnostics.context import ValidationRequest as _FlValReq
from frappe_engine.diagnostics.engine_lookup import EngineLookupAdapter as _FlLookup
from frappe_engine.diagnostics.fixes.security_and_tx import _plan_restrict_http_methods
from frappe_engine.spans import SourceSpan
from frappe_engine.diagnostics.service import ValidationService as _FlValSvc
from tests._helpers import make_analysis_source as _fl_src, make_test_finding as _fl_finding


class TestLocalQuickFixEdgeCases(unittest.TestCase):
    def test_security_fix_restrict_http_methods_exact_token_and_multiline(self) -> None:
        custom_src = "@frappe.whitelist_custom()\ndef foo():\n    frappe.db.set_value('ToDo', '1', 'status', 'Closed')\n"
        idx = custom_src.index("def foo")
        src1 = _fl_src("/a.py", custom_src)
        finding = _fl_finding(src1, "FR-SEC-002", SourceSpan(idx, idx + 7), "Unrestricted methods")
        ctx = FixContext(source=src1, finding=finding, source_map=SourceMap(src1.text))
        self.assertIsNone(_plan_restrict_http_methods(ctx))

        multi_src = "@frappe.whitelist(\n    allow_guest=True\n)\ndef bar():\n    pass\n"
        idx2 = multi_src.index("def bar")
        src2 = _fl_src("/b.py", multi_src)
        finding2 = _fl_finding(src2, "FR-SEC-002", SourceSpan(idx2, idx2 + 7), "Unrestricted methods")
        ctx2 = FixContext(source=src2, finding=finding2, source_map=SourceMap(src2.text))
        plan2 = _plan_restrict_http_methods(ctx2)
        self.assertIsNotNone(plan2)
        te = plan2.edit.text_edits[0]
        updated = multi_src[: te.span.start] + te.new_text + multi_src[te.span.end :]
        self.assertIn("methods=['POST']", updated)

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

    def test_report_option_and_label_ast_fixes_leave_valid_syntax(self) -> None:
        svc = _FlValSvc()
        planner = FixPlanner()
        code = (
            "from frappe import _\n"
            "def get_columns():\n"
            "    # 'label': 'Commented Should Ignore'\n"
            "    return [\n"
            "        {'label': 'Customer', 'fieldtype': 'Link', 'options': _('Customer')},\n"
            "    ]\n"
        )
        src = _fl_src("/bench/apps/demo/demo/report/sales/sales.py", code, SourceLanguage.PYTHON)
        res = svc.validate(_FlValReq(source=src, app_name="demo", rel_path="demo/report/sales/sales.py"))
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
        _fl_ast.parse(patched)  # Zero dangling ')' syntax error!

        rp1_plans = planner.plan_for_finding(
            FixContext(finding=by_rule["FR-RP-001"], source=src, source_map=smap, editor_version=1, app_name="demo", rel_path="demo/report/sales/sales.py")
        )
        lbl_plan = next(p for p in rp1_plans if p.action_id == "frappe.fix.wrap-report-label")
        assert lbl_plan.edit is not None
        te1 = lbl_plan.edit.text_edits[0]
        patched1 = code[: te1.span.start] + te1.new_text + code[te1.span.end :]
        self.assertIn("'label': _('Customer')", patched1)
        _fl_ast.parse(patched1)

    def test_use_local_proxy_in_if_suite_and_test_whitelist_stack_scoping(self) -> None:
        svc = _FlValSvc()
        planner = FixPlanner()
        # 1) FR-CR-006 inside an `if:` block -> must keep valid Python syntax
        code_proxy = "import frappe\ndef f(flag):\n    if flag:\n        frappe.db = None\n"
        src_p = _fl_src("/bench/apps/demo/demo/p.py", code_proxy, SourceLanguage.PYTHON)
        res_p = svc.validate(_FlValReq(source=src_p, app_name="demo", rel_path="demo/p.py"))
        finding_p = next(f for f in res_p.findings if f.rule_id == "FR-CR-006")
        plans_p = planner.plan_for_finding(
            FixContext(finding=finding_p, source=src_p, source_map=SourceMap(code_proxy), editor_version=1)
        )
        lp_plan = next(p for p in plans_p if p.action_id == "frappe.fix.use-local-proxy")
        assert lp_plan.edit is not None
        te = lp_plan.edit.text_edits[0]
        patched_p = code_proxy[: te.span.start] + te.new_text + code_proxy[te.span.end :]
        _fl_ast.parse(patched_p)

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
        src_w = _fl_src("/bench/apps/demo/demo/test_api.py", code_wl, SourceLanguage.PYTHON)
        res_w = svc.validate(_FlValReq(source=src_w, app_name="demo", rel_path="demo/test_api.py"))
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
        _fl_ast.parse(patched_w)

    def test_single_get_value_triggers_fr_dt_004_and_single_read_fix(self) -> None:
        import tempfile, json

        with tempfile.TemporaryDirectory() as td:
            bench = _FlPath(td)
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
            engine = _FlEngine()
            engine.initialize([str(bench)], str(bench))
            lookup = _FlLookup(engine)
            svc = _FlValSvc()
            code = "import frappe\ndef run():\n    return frappe.db.get_value('Demo Settings', None, 'api_url')\n"
            src = _fl_src(str(bench / "apps" / "demo" / "demo" / "use.py"), code, SourceLanguage.PYTHON)
            res = svc.validate(_FlValReq(source=src, app_name="demo", rel_path="demo/use.py", lookup=lookup))
            dt4 = next((f for f in res.findings if f.rule_id == "FR-DT-004"), None)
            self.assertIsNotNone(dt4)
            plans = FixPlanner().plan_for_finding(
                FixContext(finding=dt4, source=src, source_map=SourceMap(code), editor_version=1, lookup=lookup)
            )
            sr_plan = next((p for p in plans if p.action_id == "frappe.fix.single-read"), None)
            self.assertIsNotNone(sr_plan)
            assert sr_plan.edit is not None
            self.assertIn("frappe.db.get_single_value", sr_plan.edit.text_edits[0].new_text)

if __name__ == "__main__":
    unittest.main()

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
from frappe_engine.diagnostics.spans import SourceMap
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


if __name__ == "__main__":
    unittest.main()

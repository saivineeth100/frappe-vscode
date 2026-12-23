"""Unit tests for policy, suppression, and guidance quick actions (Plan 05.3)."""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from frappe_engine.diagnostics.context import ValidationRequest
from frappe_engine.diagnostics.fixes import ActionKind, FixContext, FixPlanner
from frappe_engine.diagnostics.prospective import TextReplacement, apply_text_replacements
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.diagnostics.spans import SourceMap
from frappe_engine.models import AnalysisSource, BufferRevision, SourceLanguage, digest_source_text


class TestPolicyAndGuidanceQuickActions(unittest.TestCase):
    def test_suppress_occurrence_and_policy_actions_on_ordinary_finding(self) -> None:
        code = "frappe.db.commit()\n"
        src = AnalysisSource(
            "/b/apps/my_app/my_app/a.py",
            "live_editor",
            SourceLanguage.PYTHON,
            code,
            BufferRevision(1, 1, 1, digest_source_text(code)),
            1,
        )
        res = ValidationService().validate(ValidationRequest(source=src, app_name="my_app", rel_path="my_app/a.py"))
        tx1 = [f for f in res.findings if f.rule_id == "FR-TX-001"][0]
        ctx = FixContext(finding=tx1, source=src, source_map=SourceMap(code), app_name="my_app", rel_path="my_app/a.py")
        plans = {p.action_id: p for p in FixPlanner().plan_for_finding(ctx)}

        # Inline suppression appends `# frappe-ignore: FR-TX-001`
        sup = plans["frappe.fix.suppress-occurrence"]
        assert sup.edit is not None
        out = apply_text_replacements(code, tuple(TextReplacement(e.span, e.new_text) for e in sup.edit.text_edits))
        self.assertEqual(out, "frappe.db.commit()  # frappe-ignore: FR-TX-001\n")

        # All policy & guidance shared actions offered
        for aid in (
            "frappe.fix.suppress-file",
            "frappe.fix.suppress-app",
            "frappe.fix.disable-global-rule",
            "frappe.fix.set-app-rule-severity",
            "frappe.fix.reset-app-override",
            "frappe.fix.open-app-config",
            "frappe.fix.review-finding",
        ):
            self.assertIn(aid, plans)
            self.assertEqual(plans[aid].kind, ActionKind.COMMAND)

    def test_mandatory_fr_sys_001_offers_only_guidance_never_suppression_or_disable(self) -> None:
        code = "if broken\n    pass\n"
        src = AnalysisSource(
            "/b/apps/my_app/my_app/bad.py",
            "live_editor",
            SourceLanguage.PYTHON,
            code,
            BufferRevision(1, 1, 1, digest_source_text(code)),
            1,
        )
        res = ValidationService().validate(ValidationRequest(source=src, app_name="my_app", rel_path="my_app/bad.py"))
        sys1 = [f for f in res.findings if f.rule_id == "FR-SYS-001"][0]
        ctx = FixContext(finding=sys1, source=src, source_map=SourceMap(code), app_name="my_app", rel_path="my_app/bad.py")
        ids = {p.action_id for p in FixPlanner().plan_for_finding(ctx)}
        self.assertIn("frappe.fix.review-finding", ids)
        self.assertNotIn("frappe.fix.suppress-occurrence", ids)
        self.assertNotIn("frappe.fix.disable-global-rule", ids)
        self.assertNotIn("frappe.fix.suppress-file", ids)


if __name__ == "__main__":
    unittest.main()

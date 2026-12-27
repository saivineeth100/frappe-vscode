"""Unit tests for FR-SEC-001..015 security review rules (WP-R10)."""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))

from frappe_engine.diagnostics.context import ValidationRequest
from frappe_engine.diagnostics.policy import HostDiagnosticConfig, RuleOverride
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.models import AnalysisSource, BufferRevision, SourceLanguage, digest_source_text


def _src(text: str, lang: SourceLanguage, path: str) -> AnalysisSource:
    return AnalysisSource(
        canonical_path=path,
        origin="live_editor",
        language=lang,
        text=text,
        revision=BufferRevision(1, 1, 1, digest_source_text(text)),
        source_generation=1,
    )


class TestSecurityRules(unittest.TestCase):
    def test_sec_001_through_015(self) -> None:
        svc = ValidationService()
        cfg = HostDiagnosticConfig(
            enabled=True,
            rules={
                "FR-SEC-009": RuleOverride(enabled=True),
                "FR-SEC-010": RuleOverride(enabled=True),
                "FR-SEC-014": RuleOverride(enabled=True),
            },
        )

        py_code = (
            "@frappe.whitelist(allow_guest=True)\n"
            "def bad_endpoint(name):\n"
            "    frappe.db.sql(f'SELECT * FROM tabToDo WHERE name={name}')\n"
            "    frappe.db.truncate('ToDo')\n"
            "    frappe.has_permission('ToDo')\n"
            "    frappe.get_all('ToDo')\n"
            "    frappe.publish_realtime('ev', {'a': 1})\n"
            "    frappe.set_user('Administrator')\n"
            "    open('/tmp/x')\n"
            "    err = frappe.get_traceback()\n"
            "    eval('1+1')\n"
            "    frappe.render_template(name, {})\n"
            "    frappe.db.set_value('ToDo', name, 'status', 'Closed')\n"
        )
        res = svc.validate(
            ValidationRequest(
                source=_src(py_code, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/api.py"),
                app_name="my_app",
                rel_path="my_app/api.py",
                host_config=cfg,
            )
        )
        ids = {f.rule_id for f in res.findings}
        expected = {
            "FR-SEC-001", "FR-SEC-002", "FR-SEC-003", "FR-SEC-004", "FR-SEC-005",
            "FR-SEC-006", "FR-SEC-009", "FR-SEC-010", "FR-SEC-011", "FR-SEC-012",
            "FR-SEC-013", "FR-SEC-014", "FR-SEC-015",
        }
        self.assertTrue(expected.issubset(ids), msg=f"Missing: {expected - ids}")

        # FR-SEC-009 and FR-SEC-010 are opt-in (off by default).
        res_default = svc.validate(
            ValidationRequest(
                source=_src(py_code, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/api.py"),
                app_name="my_app",
                rel_path="my_app/api.py",
            )
        )
        default_ids = {f.rule_id for f in res_default.findings}
        self.assertNotIn("FR-SEC-009", default_ids)
        self.assertNotIn("FR-SEC-010", default_ids)

        # FR-SEC-007: @frappe.whitelist() inside test_*.py
        res_t = svc.validate(
            ValidationRequest(
                source=_src("@frappe.whitelist()\ndef helper():\n    pass\n", SourceLanguage.PYTHON, "/b/apps/my_app/my_app/test_api.py"),
                app_name="my_app",
                rel_path="my_app/test_api.py",
            )
        )
        self.assertTrue(any(f.rule_id == "FR-SEC-007" for f in res_t.findings))

        # FR-SEC-008: Broad 'All' role permission in DocType JSON
        bad_json = '{"doctype": "DocType", "name": "Note", "permissions": [{"role": "All", "write": 1}]}'
        res_j = svc.validate(
            ValidationRequest(source=_src(bad_json, SourceLanguage.JSON, "/b/apps/my_app/my_app/doctype/note/note.json"))
        )
        self.assertTrue(any(f.rule_id == "FR-SEC-008" for f in res_j.findings))

        # FR-SEC-008: Owner-scoped 'All' role permission (if_owner=1) is NOT broad.
        owner_json = '{"doctype": "DocType", "name": "Communication", "permissions": [{"role": "All", "delete": 1, "if_owner": 1}]}'
        res_owner = svc.validate(
            ValidationRequest(source=_src(owner_json, SourceLanguage.JSON, "/b/apps/my_app/my_app/doctype/communication/communication.json"))
        )
        self.assertFalse(any(f.rule_id == "FR-SEC-008" for f in res_owner.findings))

    def test_sec_015_ast_calls_not_test_and_warning_severity(self) -> None:
        from frappe_engine.diagnostics.models import DiagnosticSeverity

        svc = ValidationService()
        # Docstring/comment mentioning .save() must NOT trigger FR-SEC-015.
        docstring_only = (
            "@frappe.whitelist()\n"
            "def read_only():\n"
            '    """Calls doc.save() only in docstring; frappe.db.set_value() in comment."""\n'
            "    # doc.delete()\n"
            "    return frappe.get_all('ToDo')\n"
        )
        res_doc = svc.validate(
            ValidationRequest(
                source=_src(docstring_only, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/api.py"),
                app_name="my_app",
                rel_path="my_app/api.py",
            )
        )
        self.assertFalse(any(f.rule_id == "FR-SEC-015" for f in res_doc.findings))

        # Test files are excluded for FR-SEC-015.
        mutating_code = (
            "@frappe.whitelist()\n"
            "def update_item(name):\n"
            "    frappe.db.set_value('ToDo', name, 'status', 'Closed')\n"
        )
        res_test = svc.validate(
            ValidationRequest(
                source=_src(mutating_code, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/test_api.py"),
                app_name="my_app",
                rel_path="my_app/test_api.py",
            )
        )
        self.assertFalse(any(f.rule_id == "FR-SEC-015" for f in res_test.findings))

        # Production mutating GET-allowed endpoint emits WARNING.
        res_prod = svc.validate(
            ValidationRequest(
                source=_src(mutating_code, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/api.py"),
                app_name="my_app",
                rel_path="my_app/api.py",
            )
        )
        sec015 = [f for f in res_prod.findings if f.rule_id == "FR-SEC-015"]
        self.assertEqual(len(sec015), 1)
        self.assertEqual(sec015[0].severity, DiagnosticSeverity.WARNING)

    def test_whitelist_for_tests_is_not_flagged_as_frappe_whitelist(self) -> None:
        svc = ValidationService()
        code = (
            '@whitelist_for_tests(methods=["GET"])\n'
            "def get_only() -> str:\n"
            '    return "get"\n\n'
            "@frappe.whitelist_for_tests(allow_guest=True)\n"
            "def guest_test_helper():\n"
            "    return frappe.get_all('ToDo')\n"
        )
        res = svc.validate(
            ValidationRequest(
                source=_src(code, SourceLanguage.PYTHON, "/b/apps/my_app/my_app/tests/test_api.py"),
                app_name="my_app",
                rel_path="my_app/tests/test_api.py",
            )
        )
        found = {f.rule_id for f in res.findings}
        self.assertNotIn("FR-SEC-007", found)
        self.assertNotIn("FR-SEC-002", found)
        self.assertNotIn("FR-SEC-005", found)
        self.assertNotIn("FR-SEC-015", found)

        # Bare @whitelist() and @frappe.whitelist() must still trigger FR-SEC-007 in tests.
        for dec in ("@frappe.whitelist()", "@whitelist()"):
            with self.subTest(decorator=dec):
                res_bad = svc.validate(
                    ValidationRequest(
                        source=_src(
                            f"{dec}\ndef real_wl_in_test():\n    return 1\n",
                            SourceLanguage.PYTHON,
                            "/b/apps/my_app/my_app/tests/test_api.py",
                        ),
                        app_name="my_app",
                        rel_path="my_app/tests/test_api.py",
                    )
                )
                self.assertIn("FR-SEC-007", {f.rule_id for f in res_bad.findings})

    def test_category_fixture_file(self) -> None:
        from tests.diagnostics.rules._fixture_loader import load_category_fixture, run_fixture_case

        fixture = load_category_fixture("security")
        for case in fixture["cases"]:
            with self.subTest(case=case["id"]):
                res = run_fixture_case(case)
                found = {f.rule_id for f in res.findings}
                for rule_id in case.get("expect_present", ()):
                    self.assertIn(rule_id, found, f"Expected {rule_id} in case {case['id']}; got {found}")
                for rule_id in case.get("expect_absent", ()):
                    self.assertNotIn(rule_id, found, f"Unexpected {rule_id} in case {case['id']}; got {found}")

if __name__ == "__main__":
    unittest.main()

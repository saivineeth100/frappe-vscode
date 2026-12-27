"""Unit tests for FR-SYS-001 and FR-SYS-002 system rules (Plan 03-A.2)."""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))

from frappe_engine.diagnostics.context import ValidationRequest
from frappe_engine.diagnostics.models import (
    DiagnosticSeverity,
    SourceRole,
    ValidationStatus,
)
from frappe_engine.diagnostics.policy import HostDiagnosticConfig, RuleOverride
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.models import AnalysisSource, BufferRevision, SourceLanguage, digest_source_text


def _src(text: str, lang: SourceLanguage, path: str) -> AnalysisSource:
    return AnalysisSource(
        canonical_path=path,
        origin="live_editor",
        language=lang,
        text=text,
        revision=BufferRevision(
            document_instance=1,
            editor_version=1,
            change_generation=1,
            text_digest=digest_source_text(text),
        ),
        source_generation=1,
    )


class TestSystemRules(unittest.TestCase):
    def setUp(self) -> None:
        self.svc = ValidationService()

    def test_fr_sys_001_detects_syntax_errors_across_all_four_languages(self) -> None:
        # 1. Python syntax error
        py_res = self.svc.validate(
            ValidationRequest(source=_src("if order_name\n    print(order_name)\n", SourceLanguage.PYTHON, "/b/apps/a/a/x.py"))
        )
        self.assertTrue(any(f.rule_id == "FR-SYS-001" and f.severity is DiagnosticSeverity.ERROR for f in py_res.findings))

        # 2. JavaScript syntax error
        js_res = self.svc.validate(
            ValidationRequest(source=_src("if (isReady {\n    console.log('hi');\n}\n", SourceLanguage.JAVASCRIPT, "/b/apps/a/a/x.js"))
        )
        self.assertTrue(any(f.rule_id == "FR-SYS-001" and f.severity is DiagnosticSeverity.ERROR for f in js_res.findings))

        # 3. Strict JSON syntax error (trailing comma)
        json_res = self.svc.validate(
            ValidationRequest(source=_src('{"fieldname": "status",}', SourceLanguage.JSON, "/b/apps/a/a/x.json"))
        )
        self.assertTrue(any(f.rule_id == "FR-SYS-001" and f.severity is DiagnosticSeverity.ERROR for f in json_res.findings))

        # 4. Embedded JS syntax error inside DocType depends_on
        emb_json = (
            '{"doctype": "DocType", "name": "Order", "fields": ['
            '{"fieldname": "x", "fieldtype": "Data", "depends_on": "eval:(doc.status == \'Closed\'"}'
            "]}"
        )
        emb_res = self.svc.validate(
            ValidationRequest(
                source=_src(emb_json, SourceLanguage.JSON, "/b/apps/a/a/doctype/order/order.json"),
                source_role=SourceRole.ELIGIBLE_EMBEDDED_UNIT,
            )
        )
        self.assertTrue(any(f.rule_id == "FR-SYS-001" for f in emb_res.findings))

        # 5. patches.txt invalid section header
        patch_res = self.svc.validate(
            ValidationRequest(
                source=_src("[invalid_section]\nmy_app.patches.p1\n", SourceLanguage.PATCHES, "/b/apps/a/a/patches.txt")
            )
        )
        self.assertTrue(any(f.rule_id == "FR-SYS-001" for f in patch_res.findings))

    def test_fr_sys_001_clean_files_produce_no_syntax_findings(self) -> None:
        for text, lang, path in (
            ("if ok:\n    pass\n", SourceLanguage.PYTHON, "/b/apps/a/a/ok.py"),
            ("if (ok) { console.log(1); }\n", SourceLanguage.JAVASCRIPT, "/b/apps/a/a/ok.js"),
            ('{"a": 1}\n', SourceLanguage.JSON, "/b/apps/a/a/ok.json"),
            ("[pre_model_sync]\nmy_app.patches.p1\n", SourceLanguage.PATCHES, "/b/apps/a/a/patches.txt"),
        ):
            res = self.svc.validate(ValidationRequest(source=_src(text, lang, path)))
            self.assertFalse(any(f.rule_id == "FR-SYS-001" for f in res.findings), msg=f"Unexpected syntax error for {lang}")

    def test_fr_sys_002_is_opt_in_and_emits_framework_core_file_advisory(self) -> None:
        core_src = _src("x = 1\n", SourceLanguage.PYTHON, "/b/apps/frappe/frappe/desk/todo.py")

        # Default (disabled): silent even in core app with custom apps
        default_res = self.svc.validate(
            ValidationRequest(
                source=core_src,
                app_name="frappe",
                rel_path="frappe/desk/todo.py",
                all_bench_apps=("frappe", "erpnext", "my_custom_app"),
            )
        )
        self.assertFalse(any(f.rule_id == "FR-SYS-002" for f in default_res.findings))

        # Opt-in enabled: emits INFO advisory when core app + custom app present
        opt_in_cfg = HostDiagnosticConfig(
            enabled=True,
            rules={"FR-SYS-002": RuleOverride(enabled=True)},
        )
        enabled_res = self.svc.validate(
            ValidationRequest(
                source=core_src,
                app_name="frappe",
                rel_path="frappe/desk/todo.py",
                all_bench_apps=("frappe", "erpnext", "my_custom_app"),
                host_config=opt_in_cfg,
            )
        )
        sys2 = [f for f in enabled_res.findings if f.rule_id == "FR-SYS-002"]
        self.assertEqual(len(sys2), 1)
        self.assertEqual(sys2[0].severity, DiagnosticSeverity.INFO)
        self.assertIn("Framework core file advisory", sys2[0].message)

        # Core-only bench (frappe + erpnext + hrms, no custom app): silent even when enabled
        core_only_res = self.svc.validate(
            ValidationRequest(
                source=core_src,
                app_name="frappe",
                rel_path="frappe/desk/todo.py",
                all_bench_apps=("frappe", "erpnext", "hrms"),
                host_config=opt_in_cfg,
            )
        )
        self.assertEqual([f for f in core_only_res.findings if f.rule_id == "FR-SYS-002"], [])

        # Unknown bench catalogue when enabled inside core app -> PARTIAL
        unknown_res = self.svc.validate(
            ValidationRequest(
                source=core_src,
                app_name="frappe",
                rel_path="frappe/desk/todo.py",
                all_bench_apps=None,
                host_config=opt_in_cfg,
            )
        )
        self.assertEqual(unknown_res.status, ValidationStatus.PARTIAL)


if __name__ == "__main__":
    unittest.main()

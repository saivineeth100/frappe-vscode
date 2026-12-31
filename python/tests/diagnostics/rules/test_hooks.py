"""Unit tests for FR-HK-001..016 hooks & controller rules (WP-R02, F035)."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))

from frappe_engine.diagnostics.context import ValidationRequest
from frappe_engine.diagnostics.policy import HostDiagnosticConfig, RuleOverride
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.models import AnalysisSource, BufferRevision, SourceLanguage, digest_source_text
from frappe_engine.queries import SemanticQueryService
from frappe_engine.storage.sqlite_store import (
    AppRow,
    FileContribution,
    FileRow,
    HookRow,
    SqliteStore,
    SymbolRow,
)


def _src(text: str, path: str) -> AnalysisSource:
    return AnalysisSource(
        canonical_path=path,
        origin="live_editor",
        language=SourceLanguage.PYTHON,
        text=text,
        revision=BufferRevision(1, 1, 1, digest_source_text(text)),
        source_generation=1,
    )


class TestHooksRules(unittest.TestCase):
    def test_hooks_rules_and_lifecycle_typo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = SqliteStore(pathlib.Path(tmp) / "hk.sqlite")
            try:
                store.upsert_app(AppRow("my_app", "my_app", "/b/apps/my_app", "custom", None, 0))
                store.upsert_app(AppRow("other_app", "other_app", "/b/apps/other_app", "custom", None, 1))
                fp = "/b/apps/my_app/my_app/handlers.py"
                store.upsert_file_contribution(
                    FileContribution(
                        file=FileRow(fp, "my_app", "python", "my_app/handlers.py", 1, 1, 1, 100, "h1"),
                        symbols=(
                            SymbolRow(fp, 0, "my_app.handlers", "my_app.handlers.bad_doc_ev", "bad_doc_ev", None, "function", 1, 2, "(doc)", False, False),
                            SymbolRow(fp, 1, "my_app.handlers", "my_app.handlers.bad_perm", "bad_perm", None, "function", 4, 5, "()", False, False),
                            SymbolRow(fp, 2, "my_app.handlers", "my_app.handlers.not_a_class", "not_a_class", None, "function", 7, 8, "()", False, False),
                            SymbolRow(fp, 3, "my_app.handlers", "my_app.handlers.not_wl", "not_wl", None, "function", 10, 11, "()", False, False),
                        ),
                    )
                )
                # Two apps overriding Sales Invoice -> FR-HK-008
                for idx, (app, hpath) in enumerate([
                    ("my_app", "/b/apps/my_app/my_app/hooks.py"),
                    ("other_app", "/b/apps/other_app/other_app/hooks.py"),
                ]):
                    store.upsert_file_contribution(
                        FileContribution(
                            file=FileRow(hpath, app, "hooks_py", f"{app}/hooks.py", 1, 10 + idx, 1, 50, f"hk{idx}"),
                            hooks=(HookRow(hpath, 0, "override_doctype_class", "Sales Invoice", None, f"{app}.SI", "class", 1, False),),
                        )
                    )

                qsvc = SemanticQueryService(store, index_complete=True)
                svc = ValidationService()
                opt_cfg = HostDiagnosticConfig(
                    enabled=True,
                    rules={
                        "FR-HK-010": RuleOverride(enabled=True),
                        "FR-HK-015": RuleOverride(enabled=True),
                        "FR-HK-016": RuleOverride(enabled=True),
                    },
                )
                hooks_code = (
                    'doc_events = {"ToDo": {"validate": "my_app.handlers.bad_doc_ev", "on_magic": "my_app.handlers.missing"}}\n'
                    'permission_query_conditions = {"ToDo": "my_app.handlers.bad_perm"}\n'
                    'has_permission = {"ToDo": "my_app.handlers.bad_perm"}\n'
                    'update_website_context = "my_app.handlers.bad_perm"\n'
                    'override_doctype_class = {"Sales Invoice": "my_app.handlers.not_a_class"}\n'
                    'override_whitelisted_methods = {"frappe.ping": "my_app.handlers.not_wl"}\n'
                    'scheduler_events = {"every_decade": ["my_app.handlers.bad_perm"]}\n'
                    'app_include_js = ["../escape.js"]\n'
                    'unknown_custom_hook_xyz = True\n'
                    'fixtures = compute_dynamic_fixtures()\n'
                )
                res = svc.validate(
                    ValidationRequest(
                        source=_src(hooks_code, "/b/apps/my_app/my_app/hooks.py"),
                        app_name="my_app",
                        rel_path="my_app/hooks.py",
                        host_config=opt_cfg,
                        lookup=qsvc,
                    )
                )
                ids = {f.rule_id for f in res.findings}
                expected = {
                    "FR-HK-001", "FR-HK-002", "FR-HK-003", "FR-HK-004", "FR-HK-005",
                    "FR-HK-006", "FR-HK-007", "FR-HK-008", "FR-HK-009", "FR-HK-010",
                    "FR-HK-011", "FR-HK-013", "FR-HK-014", "FR-HK-015",
                }
                self.assertTrue(expected.issubset(ids), msg=f"Missing: {expected - ids}")

                # FR-HK-016: controller lifecycle method typo
                ctrl_code = "class Order(Document):\n    def on_save(self):\n        pass\n"
                res_ctrl = svc.validate(
                    ValidationRequest(
                        source=_src(ctrl_code, "/b/apps/my_app/my_app/doctype/order/order.py"),
                        app_name="my_app",
                        rel_path="my_app/doctype/order/order.py",
                        host_config=opt_cfg,
                    )
                )
                self.assertTrue(any(f.rule_id == "FR-HK-016" for f in res_ctrl.findings))
            finally:
                store.close()


    def test_category_fixture_file(self) -> None:
        from tests.diagnostics.rules._fixture_loader import load_category_fixture, run_fixture_case

        fixture = load_category_fixture("hooks")
        for case in fixture["cases"]:
            with self.subTest(case=case["id"]):
                res = run_fixture_case(case)
                found = {f.rule_id for f in res.findings}
                for rule_id in case.get("expect_present", ()):
                    self.assertIn(rule_id, found, f"Expected {rule_id} in case {case['id']}; got {found}")
                for rule_id in case.get("expect_absent", ()):
                    self.assertNotIn(rule_id, found, f"Unexpected {rule_id} in case {case['id']}; got {found}")

    def test_in_bench_init_reexport_resolves_without_hk001(self) -> None:
        from frappe_engine import FrappeEngine
        from frappe_engine.dep_inspector import DepInspector
        from frappe_engine.diagnostics.engine_lookup import EngineLookupAdapter
        from frappe_engine.queries import QueryCoverage

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "bench"
            (root / "apps" / "frappe" / "frappe").mkdir(parents=True)
            (root / "apps" / "frappe" / "frappe" / "__init__.py").write_text('__version__ = "15.10.0"\n', encoding="utf-8")
            (root / "apps" / "frappe" / "frappe" / "hooks.py").write_text('app_name = "frappe"\n', encoding="utf-8")
            (root / "sites").mkdir(parents=True)
            (root / "sites" / "apps.txt").write_text("frappe\nmy_app\n", encoding="utf-8")
            pkg = root / "apps" / "my_app" / "my_app" / "pkg"
            pkg.mkdir(parents=True)
            (root / "apps" / "my_app" / "my_app" / "__init__.py").write_text('__version__ = "0.0.1"\n', encoding="utf-8")
            (root / "apps" / "my_app" / "my_app" / "hooks.py").write_text(
                'app_name = "my_app"\n'
                'doc_events = {"ToDo": {"validate": "my_app.pkg.dispatch"}}\n',
                encoding="utf-8",
            )
            (pkg / "__init__.py").write_text(
                "from my_app.pkg.impl import dispatch\n__all__ = ['dispatch']\n",
                encoding="utf-8",
            )
            (pkg / "impl.py").write_text("def dispatch(doc, method=None):\n    pass\n", encoding="utf-8")

            engine = FrappeEngine(storage_dir=str(pathlib.Path(tmp) / "store"))
            try:
                engine.initialize([str(root)])
                lookup = EngineLookupAdapter(engine, dep_inspector=DepInspector(engine))
                res_ok = lookup.get_symbol("my_app.pkg.dispatch")
                self.assertIs(res_ok.coverage, QueryCoverage.PRESENT)
                res_miss = lookup.get_symbol("my_app.pkg.does_not_exist")
                self.assertIs(res_miss.coverage, QueryCoverage.ABSENT)

                hooks_text = (root / "apps" / "my_app" / "my_app" / "hooks.py").read_text(encoding="utf-8")
                v_res = ValidationService().validate(
                    ValidationRequest(
                        source=_src(hooks_text, str(root / "apps" / "my_app" / "my_app" / "hooks.py")),
                        app_name="my_app",
                        rel_path="my_app/hooks.py",
                        lookup=lookup,
                    )
                )
                hk001 = [f for f in v_res.findings if f.rule_id == "FR-HK-001"]
                self.assertEqual(hk001, [], f"Unexpected FR-HK-001 for __init__ re-export: {hk001}")
            finally:
                engine.close()


from pathlib import Path as _HookPath
from frappe_engine.bench_graph import FrappeEngine as _HookEngine
from frappe_engine.diagnostics.context import ValidationRequest as _HookValReq
from frappe_engine.diagnostics.engine_lookup import EngineLookupAdapter as _HookLookup
from frappe_engine.diagnostics.service import ValidationService as _HookValSvc
from frappe_engine.models import SourceLanguage as _HookLang
from tests._helpers import make_analysis_source as _hook_make_source


class TestHookAssetRuleIntegration(unittest.TestCase):
    def test_fr_hk_013_detects_real_missing_asset_file(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            bench = _HookPath(td)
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
            engine = _HookEngine()
            engine.initialize([str(bench)], str(bench))
            lookup = _HookLookup(engine)
            svc = _HookValSvc()
            src = _hook_make_source(str(hooks_path), hooks_code, _HookLang.PYTHON)
            res = svc.validate(_HookValReq(source=src, app_name="demo", rel_path="demo/hooks.py", lookup=lookup))
            hk13 = [f for f in res.findings if f.rule_id == "FR-HK-013"]
            self.assertEqual(len(hk13), 1)
            self.assertIn("missing.js", hk13[0].message)

    def test_fr_hk_013_allows_www_route_and_public_relative_assets(self) -> None:
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as td:
            bench = _HookPath(td)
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
            engine = _HookEngine(storage_dir=str(bench / ".cache"))
            try:
                engine.initialize([str(bench)], str(bench))
                lookup = _HookLookup(engine)
                svc = _HookValSvc()
                src = _hook_make_source(str(hooks_path), hooks_code, _HookLang.PYTHON)
                res = svc.validate(_HookValReq(source=src, app_name="demo", rel_path="demo/hooks.py", lookup=lookup))
                hk13 = [f for f in res.findings if f.rule_id == "FR-HK-013"]
                self.assertEqual(len(hk13), 1)
                self.assertIn("nonexistent_script.js", hk13[0].message)
            finally:
                engine.close()

if __name__ == "__main__":
    unittest.main()

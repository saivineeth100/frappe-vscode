"""Phase 6 tests: bench_bridge allowlist/security, broken-syntax fuzzing, and MCP gating."""

from __future__ import annotations

import json
import pathlib
import random
import types
import unittest
import sys
import tempfile

PYTHON_DIR = pathlib.Path(__file__).resolve().parent.parent
BUNDLED_LIBS_DIR = PYTHON_DIR.parent / "bundled" / "libs"

if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))
if BUNDLED_LIBS_DIR.is_dir() and str(BUNDLED_LIBS_DIR) not in sys.path:
    sys.path.append(str(BUNDLED_LIBS_DIR))

from frappe_engine import (  # pylint: disable=import-error,wrong-import-position
    BenchBridge,
    BenchBridgeDisabledError,
    BenchBridgeValidationError,
    FrappeEngine,
    analyze_js,
    analyze_python,
    evaluate_hooks_text,
)
from mcp_protocol import McpProtocolRouter  # pylint: disable=import-error,wrong-import-position


def _write(path: pathlib.Path, content: str) -> pathlib.Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


class TestPhase6BenchBridgeAndFuzz(unittest.TestCase):
    """Verify opt-in bench_bridge safety, MCP gating, and broken-syntax resilience."""

    def _make_bench(self, root: pathlib.Path) -> pathlib.Path:
        bench = root / "bench"
        _write(bench / "Procfile", "web: bench serve\n")
        _write(bench / "sites" / "apps.txt", "frappe\nmy_app\n")
        _write(bench / "sites" / "site1.local" / "site_config.json", '{"db_name": "site1"}')
        _write(bench / "apps" / "frappe" / "frappe" / "__init__.py", '__version__ = "15.8.0"\n')
        _write(bench / "apps" / "my_app" / "my_app" / "__init__.py", '__version__ = "0.1.0"\n')
        return bench

    def test_bench_bridge_disabled_by_default_and_mcp_gating(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench = self._make_bench(root)
            engine = FrappeEngine(storage_dir=str(root / "storage"))
            try:
                engine.initialize([str(bench)])
                bridge = BenchBridge(engine, allow_bench_execution=False)
                with self.assertRaises(BenchBridgeDisabledError):
                    bridge.run_frappe_tests("site1.local", "my_app", "my_app.tests.test_api")
                with self.assertRaises(BenchBridgeDisabledError):
                    bridge.inspect_live_customizations("site1.local", "Sales Invoice")

                router_off = McpProtocolRouter(engine, allow_bench_execution=False)
                tool_names_off = {t["name"] for t in router_off.list_tools()}
                self.assertNotIn("run_frappe_tests", tool_names_off)
                self.assertNotIn("inspect_live_customizations", tool_names_off)

                resp = router_off.call_tool(
                    "run_frappe_tests", {"site": "site1.local", "app": "my_app", "module": "my_app.tests"}
                )
                self.assertTrue(resp["isError"])
            finally:
                engine.close()

    def test_bench_bridge_rejects_injection_and_runs_allowlisted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bench = self._make_bench(root)
            engine = FrappeEngine(storage_dir=str(root / "storage"))
            captured_calls: list[dict] = []

            def _fake_runner(cmd, **kwargs):
                captured_calls.append({"cmd": cmd, "kwargs": kwargs})
                if "--site" in cmd:
                    return types.SimpleNamespace(
                        returncode=0,
                        stdout="Ran 4 tests in 0.42s\n\nOK\n",
                        stderr="",
                    )
                return types.SimpleNamespace(
                    returncode=0,
                    stdout=json.dumps(
                        {
                            "custom_fields": [{"fieldname": "custom_live", "fieldtype": "Data"}],
                            "property_setters": [],
                        }
                    ),
                    stderr="",
                )

            try:
                engine.initialize([str(bench)])
                bridge = BenchBridge(engine, allow_bench_execution=True, runner=_fake_runner)
                bridge._resolve_bench_executable = lambda: "bench"  # type: ignore[method-assign]

                for bad_site in ("../etc", "site1; rm -rf /", "nonexistent.site"):
                    with self.assertRaises(BenchBridgeValidationError):
                        bridge.run_frappe_tests(bad_site, "my_app", "my_app.tests")

                with self.assertRaises(BenchBridgeValidationError):
                    bridge.run_frappe_tests("site1.local", "unknown_app", "my_app.tests")

                with self.assertRaises(BenchBridgeValidationError):
                    bridge.run_frappe_tests("site1.local", "my_app", "bad;module")

                with self.assertRaises(BenchBridgeValidationError):
                    bridge.inspect_live_customizations("site1.local", "Sales;DROP TABLE")

                test_res = bridge.run_frappe_tests("site1.local", "my_app", "my_app.tests.test_api")
                self.assertTrue(test_res["passed"])
                self.assertEqual(test_res["tests_ran"], 4)
                self.assertFalse(captured_calls[-1]["kwargs"]["shell"])

                live_res = bridge.inspect_live_customizations("site1.local", "Sales Invoice")
                self.assertEqual(live_res["schema_scope"], "live_bench_enriched")
                self.assertEqual(live_res["custom_fields"][0]["fieldname"], "custom_live")
                self.assertFalse(captured_calls[-1]["kwargs"]["shell"])
            finally:
                engine.close()

    def test_broken_syntax_fuzz_never_raises(self) -> None:
        rng = random.Random(42)
        py_sample = (
            'import frappe\nclass Invoice(Document):\n    @frappe.whitelist(allow_guest=True)\n'
            '    def validate(self):\n        x = frappe.db.get_value("Sales Invoice", self.name, ["customer"])\n'
        )
        js_sample = (
            'frappe.ui.form.on("Sales Invoice", {\n'
            '  refresh(frm) { cur_frm.set_value("a", "b"); frappe.call({method: "x.y"}); }\n});\n'
        )
        hooks_sample = (
            'app_name = "my_app"\ndoc_events = {"Sales Invoice": {"validate": f"{app_name}.x.y"}}\n'
            'doc_events["Customer"] = {"on_update": foo()}\n'
        )
        for _ in range(40):
            cut_py = rng.randint(0, len(py_sample))
            analyze_python(py_sample[:cut_py], file_path="fuzz.py")
            cut_js = rng.randint(0, len(js_sample))
            analyze_js(js_sample[:cut_js], file_path="fuzz.js")
            cut_hk = rng.randint(0, len(hooks_sample))
            evaluate_hooks_text(hooks_sample[:cut_hk], app_name="my_app", file_path="hooks.py")


if __name__ == "__main__":
    unittest.main()

"""Unit tests for the `.frappenb` isolated Python cell harness (F066).

Executes the exact `ISOLATED_CELL_HARNESS` template exported by
`typescript/src/notebook/frappeNotebookCore.ts` against a lightweight mock
`frappe` module on `PYTHONPATH` to verify AST trailing-expression evaluation,
`as_dict()` JSON serialization, `None` suppression, structured error envelopes,
and guaranteed `frappe.destroy()` teardown.
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

ROOT_DIR = pathlib.Path(__file__).resolve().parents[3]
NOTEBOOK_CORE_TS = ROOT_DIR / "typescript" / "src" / "notebook" / "frappeNotebookCore.ts"
RESULT_MARKER = "__FRAPPE_NB_RESULT__:"
ERROR_MARKER = "__FRAPPE_NB_ERROR__:"

_MOCK_FRAPPE_MODULE = """
import json, os

_LOG_PATH = os.environ.get("FRAPPE_MOCK_LOG", "")


def _record(event, data=None):
    if not _LOG_PATH:
        return
    with open(_LOG_PATH, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"event": event, "data": data}) + "\\n")


def init(site=None):
    _record("init", site)


def connect():
    _record("connect", True)


def destroy():
    _record("destroy", True)


class FakeDoc:
    def __init__(self, name, status):
        self.name = name
        self.status = status

    def as_dict(self):
        return {"name": self.name, "status": self.status}


def get_list(doctype, **kwargs):
    return [{"doctype": doctype, "name": "TODO-001", "status": "Open", "kwargs": kwargs}]


def get_doc(doctype, name):
    return FakeDoc(name, "Draft")
""".lstrip()


def _load_isolated_cell_harness() -> str:
    """Extract the exact Python harness script from frappeNotebookCore.ts."""
    src = NOTEBOOK_CORE_TS.read_text(encoding="utf-8")
    match = re.search(r"export const ISOLATED_CELL_HARNESS = `([\s\S]*?)`\.trim\(\);", src)
    if not match:
        raise AssertionError(f"Could not find exported ISOLATED_CELL_HARNESS in {NOTEBOOK_CORE_TS}")
    script = match.group(1)
    script = script.replace("${JSON.stringify(FRAPPE_NB_RESULT_MARKER)}", json.dumps(RESULT_MARKER))
    script = script.replace("${JSON.stringify(FRAPPE_NB_ERROR_MARKER)}", json.dumps(ERROR_MARKER))
    return script.strip()


class TestNotebookIsolatedCellHarness(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = pathlib.Path(self._tmp.name)
        (self.tmp_path / "frappe.py").write_text(_MOCK_FRAPPE_MODULE, encoding="utf-8")
        self.log_path = self.tmp_path / "lifecycle.jsonl"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _run_cell(self, code: str, site: str = "demo.local") -> tuple[subprocess.CompletedProcess[str], list[dict]]:
        if self.log_path.exists():
            self.log_path.unlink()
        harness = _load_isolated_cell_harness()
        env = dict(os.environ)
        env["PYTHONPATH"] = str(self.tmp_path)
        env["FRAPPE_MOCK_LOG"] = str(self.log_path)
        proc = subprocess.run(
            [sys.executable, "-c", harness, site],
            input=code,
            capture_output=True,
            text=True,
            env=env,
            timeout=15,
            check=False,
        )
        events = [
            json.loads(line)
            for line in self.log_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ] if self.log_path.exists() else []
        return proc, events

    def test_trailing_expression_emits_result_marker_and_tears_down_frappe(self) -> None:
        proc, events = self._run_cell(
            'print("fetching rows")\n'
            'frappe.get_list("ToDo", limit_page_length=5)\n',
            site="site-a.local",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        lines = proc.stdout.splitlines()
        self.assertIn("fetching rows", lines)
        result_lines = [ln for ln in lines if ln.startswith(RESULT_MARKER)]
        self.assertEqual(len(result_lines), 1)
        payload = json.loads(result_lines[0][len(RESULT_MARKER) :])
        self.assertEqual(payload[0]["doctype"], "ToDo")
        self.assertEqual(payload[0]["name"], "TODO-001")
        self.assertEqual(
            events,
            [
                {"event": "init", "data": "site-a.local"},
                {"event": "connect", "data": True},
                {"event": "destroy", "data": True},
            ],
        )

    def test_as_dict_object_serializes_cleanly_via_default_json(self) -> None:
        proc, events = self._run_cell('frappe.get_doc("ToDo", "TD-42")\n')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result_lines = [ln for ln in proc.stdout.splitlines() if ln.startswith(RESULT_MARKER)]
        self.assertEqual(len(result_lines), 1)
        payload = json.loads(result_lines[0][len(RESULT_MARKER) :])
        self.assertEqual(payload, {"name": "TD-42", "status": "Draft"})
        self.assertEqual(events[-1]["event"], "destroy")

    def test_none_and_statement_only_cells_suppress_result_marker(self) -> None:
        proc_none, _ = self._run_cell("x = 10\nNone\n")
        self.assertEqual(proc_none.returncode, 0, proc_none.stderr)
        self.assertNotIn(RESULT_MARKER, proc_none.stdout)

        proc_assign, events = self._run_cell('msg = "ok"\nprint(msg)\n')
        self.assertEqual(proc_assign.returncode, 0, proc_assign.stderr)
        self.assertIn("ok", proc_assign.stdout)
        self.assertNotIn(RESULT_MARKER, proc_assign.stdout)
        self.assertEqual(events[-1]["event"], "destroy")

    def test_runtime_and_syntax_errors_emit_structured_error_marker_and_still_destroy(self) -> None:
        proc_err, events_err = self._run_cell('print("before boom")\nraise ValueError("bad field")\n')
        self.assertEqual(proc_err.returncode, 1)
        self.assertIn("before boom", proc_err.stdout)
        err_lines = [ln for ln in proc_err.stdout.splitlines() if ln.startswith(ERROR_MARKER)]
        self.assertEqual(len(err_lines), 1)
        err_obj = json.loads(err_lines[0][len(ERROR_MARKER) :])
        self.assertEqual(err_obj["name"], "ValueError")
        self.assertEqual(err_obj["message"], "bad field")
        self.assertIn("ValueError: bad field", err_obj["stack"])
        self.assertEqual(events_err[-1]["event"], "destroy")

        proc_syn, events_syn = self._run_cell("def broken(:\n    pass\n")
        self.assertEqual(proc_syn.returncode, 1)
        syn_lines = [ln for ln in proc_syn.stdout.splitlines() if ln.startswith(ERROR_MARKER)]
        self.assertEqual(len(syn_lines), 1)
        syn_obj = json.loads(syn_lines[0][len(ERROR_MARKER) :])
        self.assertEqual(syn_obj["name"], "SyntaxError")
        self.assertEqual(events_syn[-1]["event"], "destroy")


if __name__ == "__main__":
    unittest.main()

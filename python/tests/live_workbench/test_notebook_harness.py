"""Unit tests for the `.frappenb` isolated Python cell harness (F066).

Executes the exact `ISOLATED_CELL_HARNESS` template exported by
`typescript/src/notebook/frappeNotebookCore.ts` against a lightweight mock
`frappe` module on `PYTHONPATH` to verify AST trailing-expression evaluation,
multi-shape table normalization (`records`, `tuples`, `key-value`, `scalars`,
`dataframe`), `display()` multi-output emission, row/byte caps, `None`
suppression, structured error envelopes, and guaranteed `frappe.destroy()`.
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


def _extract_results(stdout: str) -> list[dict]:
    return [
        json.loads(line[len(RESULT_MARKER) :])
        for line in stdout.splitlines()
        if line.startswith(RESULT_MARKER)
    ]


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

    def test_trailing_expression_emits_normalized_records_table_and_tears_down_frappe(self) -> None:
        proc, events = self._run_cell(
            'print("fetching rows")\n'
            'frappe.get_list("ToDo", limit_page_length=5)\n',
            site="site-a.local",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("fetching rows", proc.stdout.splitlines())
        results = _extract_results(proc.stdout)
        self.assertEqual(len(results), 1)
        envelope = results[0]
        self.assertEqual(envelope["kind"], "table")
        table = envelope["table"]
        self.assertEqual(table["shape"], "records")
        col_names = [c["name"] for c in table["columns"]]
        self.assertEqual(col_names, ["doctype", "name", "status", "kwargs"])
        self.assertEqual(table["rows"][0][0], "ToDo")
        self.assertEqual(table["rows"][0][1], "TODO-001")
        self.assertEqual(
            events,
            [
                {"event": "init", "data": "site-a.local"},
                {"event": "connect", "data": True},
                {"event": "destroy", "data": True},
            ],
        )

    def test_as_dict_object_and_list_of_docs_normalize_cleanly(self) -> None:
        proc, events = self._run_cell('frappe.get_doc("ToDo", "TD-42")\n')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        results = _extract_results(proc.stdout)
        self.assertEqual(results[0]["kind"], "table")
        self.assertEqual(results[0]["table"]["shape"], "key-value")
        self.assertEqual(results[0]["table"]["rows"], [["name", "TD-42"], ["status", "Draft"]])
        self.assertEqual(events[-1]["event"], "destroy")

        proc_list, _ = self._run_cell('[frappe.get_doc("ToDo", "A"), frappe.get_doc("ToDo", "B")]\n')
        self.assertEqual(proc_list.returncode, 0, proc_list.stderr)
        list_table = _extract_results(proc_list.stdout)[0]["table"]
        self.assertEqual(list_table["shape"], "records")
        self.assertEqual(list_table["rows"], [["A", "Draft"], ["B", "Draft"]])

    def test_tuples_scalars_empty_and_dataframe_duck_typing(self) -> None:
        proc_tuples, _ = self._run_cell('[("TD-1", "Open"), ("TD-2", "Closed")]\n')
        self.assertEqual(proc_tuples.returncode, 0, proc_tuples.stderr)
        t_table = _extract_results(proc_tuples.stdout)[0]["table"]
        self.assertEqual(t_table["shape"], "tuples")
        self.assertEqual([c["name"] for c in t_table["columns"]], ["col_1", "col_2"])
        self.assertEqual(t_table["rows"], [["TD-1", "Open"], ["TD-2", "Closed"]])

        proc_scalars, _ = self._run_cell('["TD-1", "TD-2"]\n')
        self.assertEqual(proc_scalars.returncode, 0, proc_scalars.stderr)
        s_table = _extract_results(proc_scalars.stdout)[0]["table"]
        self.assertEqual(s_table["shape"], "scalars")
        self.assertEqual([c["name"] for c in s_table["columns"]], ["value"])
        self.assertEqual(s_table["rows"], [["TD-1"], ["TD-2"]])

        proc_empty, _ = self._run_cell("[]\n")
        self.assertEqual(proc_empty.returncode, 0, proc_empty.stderr)
        e_table = _extract_results(proc_empty.stdout)[0]["table"]
        self.assertEqual(e_table["totalRows"], 0)
        self.assertEqual(e_table["rows"], [])

        df_code = (
            "class FakeDF:\n"
            "    columns = ['item', 'qty']\n"
            "    def __len__(self): return 2\n"
            "    @property\n"
            "    def iloc(self): return self\n"
            "    def __getitem__(self, sl): return self\n"
            "    def to_dict(self, orient='records'):\n"
            "        return [{'item': 'A', 'qty': 3}, {'item': 'B', 'qty': 7}]\n"
            "FakeDF()\n"
        )
        proc_df, _ = self._run_cell(df_code)
        self.assertEqual(proc_df.returncode, 0, proc_df.stderr)
        df_table = _extract_results(proc_df.stdout)[0]["table"]
        self.assertEqual(df_table["shape"], "dataframe")
        self.assertEqual([c["name"] for c in df_table["columns"]], ["item", "qty"])
        self.assertEqual(df_table["rows"], [["A", 3], ["B", 7]])

    def test_display_helper_emits_multiple_titled_tables_with_explicit_columns(self) -> None:
        code = (
            'display([("TD-1", 10)], title="SQL Rows", columns=["name", "qty"])\n'
            'display({"ok": True, "count": 2}, title="Summary")\n'
            'frappe.get_list("ToDo")\n'
        )
        proc, events = self._run_cell(code)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        results = _extract_results(proc.stdout)
        self.assertEqual(len(results), 3)
        self.assertEqual(results[0]["table"]["title"], "SQL Rows")
        self.assertEqual([c["name"] for c in results[0]["table"]["columns"]], ["name", "qty"])
        self.assertEqual(results[1]["table"]["title"], "Summary")
        self.assertEqual(results[1]["table"]["shape"], "key-value")
        self.assertEqual(results[2]["table"]["shape"], "records")
        self.assertEqual(events[-1]["event"], "destroy")

    def test_row_and_byte_caps_truncate_cleanly_without_breaking_json(self) -> None:
        proc_rows, events_r = self._run_cell('[{"i": i} for i in range(620)]\n')
        self.assertEqual(proc_rows.returncode, 0, proc_rows.stderr)
        r_table = _extract_results(proc_rows.stdout)[0]["table"]
        self.assertEqual(len(r_table["rows"]), 500)
        self.assertEqual(r_table["totalRows"], 620)
        self.assertTrue(r_table["truncated"])
        self.assertEqual(r_table["truncationReason"], "row_limit")
        self.assertEqual(events_r[-1]["event"], "destroy")

        proc_bytes, events_b = self._run_cell('[{"i": i, "blob": "x" * 20000} for i in range(120)]\n')
        self.assertEqual(proc_bytes.returncode, 0, proc_bytes.stderr)
        b_lines = [ln for ln in proc_bytes.stdout.splitlines() if ln.startswith(RESULT_MARKER)]
        self.assertEqual(len(b_lines), 1)
        self.assertLessEqual(len(b_lines[0].encode("utf-8")), 768 * 1024 + 1024)
        b_table = json.loads(b_lines[0][len(RESULT_MARKER) :])["table"]
        self.assertTrue(b_table["truncated"])
        self.assertEqual(b_table["truncationReason"], "byte_limit")
        self.assertGreater(len(b_table["rows"]), 0)
        self.assertEqual(events_b[-1]["event"], "destroy")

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

    def test_bytes_cyclic_objects_non_string_keys_ragged_tuples_and_short_columns(self) -> None:
        code = (
            'display(None)\n'
            'cyclic = {}\n'
            'cyclic["self"] = cyclic\n'
            'display([(1, 2), (3,)], title="Ragged", columns=["only_one"])\n'
            'display({1: b"hello", 2: cyclic}, title="MixedDict")\n'
            'class BrokenDF:\n'
            '    columns = ["a"]\n'
            '    def __len__(self): return 1\n'
            '    @property\n'
            '    def iloc(self): return self\n'
            '    def __getitem__(self, sl): return self\n'
            '    def to_dict(self, orient="records"): raise RuntimeError("df boom")\n'
            'BrokenDF()\n'
        )
        proc, events = self._run_cell(code)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        results = _extract_results(proc.stdout)
        # display(None) must emit nothing; expected Ragged + MixedDict + BrokenDF fallback
        self.assertEqual(len(results), 3)
        ragged = results[0]["table"]
        self.assertEqual([c["name"] for c in ragged["columns"]], ["only_one", "col_2"])
        self.assertEqual(ragged["rows"], [[1, 2], [3, None]])
        mixed = results[1]["table"]
        self.assertEqual(mixed["shape"], "key-value")
        self.assertEqual(mixed["rows"][0], ["1", "hello"])
        self.assertEqual(events[-1]["event"], "destroy")

    def test_single_oversized_row_truncates_cells_into_valid_json_under_budget(self) -> None:
        proc, events = self._run_cell('[{"big": "y" * 900000}]\n')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        lines = [ln for ln in proc.stdout.splitlines() if ln.startswith(RESULT_MARKER)]
        self.assertEqual(len(lines), 1)
        self.assertLessEqual(len(lines[0].encode("utf-8")), 768 * 1024 + 1024)
        table = json.loads(lines[0][len(RESULT_MARKER) :])["table"]
        self.assertTrue(table["truncated"])
        self.assertEqual(table["truncationReason"], "byte_limit")
        self.assertEqual(len(table["rows"]), 1)
        self.assertEqual(events[-1]["event"], "destroy")

    def test_display_before_exception_still_emits_error_and_destroys_frappe(self) -> None:
        code = (
            'display([{"name": "BEFORE-ERR"}], title="Partial")\n'
            'raise RuntimeError("connect failed password=secret_pw api_secret=sec_val")\n'
        )
        proc, events = self._run_cell(code)
        self.assertEqual(proc.returncode, 1)
        results = _extract_results(proc.stdout)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["table"]["title"], "Partial")
        err_lines = [ln for ln in proc.stdout.splitlines() if ln.startswith(ERROR_MARKER)]
        self.assertEqual(len(err_lines), 1)
        err_obj = json.loads(err_lines[0][len(ERROR_MARKER) :])
        self.assertEqual(err_obj["name"], "RuntimeError")
        self.assertIn("password=secret_pw", err_obj["message"])
        self.assertEqual(events[-1]["event"], "destroy")


if __name__ == "__main__":
    unittest.main()

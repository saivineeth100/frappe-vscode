"""Unit tests for static runtime-field extraction & per-field call spans (ast_indexer + parso_analyzer)."""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from frappe_engine.ast_indexer import try_fast_python_analysis
from frappe_engine.parso_analyzer import analyze_python


_SAMPLE_CONTROLLER = """class File(Document):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.content = self.get("content") or b""
        self.decode = self.get("decode", False)
        self.flag = bool(self.pop("flag", False))
        self.buf = self.get("contnt")
        self.dyn = self.get(key_var)
        extra = kwargs.pop("extra_opt", None)
        _ = extra

    def validate(self):
        x = self.get("descriptin")
        return x
"""


class TestRuntimeFieldExtraction(unittest.TestCase):
    def test_ast_indexer_extracts_strict_init_runtime_fields(self) -> None:
        analysis = try_fast_python_analysis(_SAMPLE_CONTROLLER, file_path="/b/apps/frappe/frappe/core/doctype/file/file.py")
        self.assertIsNotNone(analysis)
        cls = analysis.classes[0]
        names = {(rf.fieldname, rf.source) for rf in cls.runtime_fields}
        self.assertEqual(
            names,
            {
                ("content", "init_self_get"),
                ("decode", "init_self_get"),
                ("flag", "init_self_get"),
                ("extra_opt", "init_kwargs"),
            },
        )
        # Ensure validate() typo, mismatched LHS/RHS, and dynamic key are NEVER extracted.
        extracted = {rf.fieldname for rf in cls.runtime_fields}
        self.assertNotIn("descriptin", extracted)
        self.assertNotIn("contnt", extracted)
        self.assertNotIn("dyn", extracted)

    def test_parso_analyzer_matches_ast_indexer_runtime_fields(self) -> None:
        analysis = analyze_python(_SAMPLE_CONTROLLER, file_path="/b/apps/frappe/frappe/core/doctype/file/file.py")
        cls = analysis.classes[0]
        names = {(rf.fieldname, rf.source) for rf in cls.runtime_fields}
        self.assertEqual(
            names,
            {
                ("content", "init_self_get"),
                ("decode", "init_self_get"),
                ("flag", "init_self_get"),
                ("extra_opt", "init_kwargs"),
            },
        )

    def test_parso_analyzer_records_field_filter_and_nested_child_spans(self) -> None:
        code = (
            "file = frappe.get_doc(\n"
            "    {\n"
            '        "doctype": "File",\n'
            '        "content": filedata,\n'
            '        "typo_key": 1,\n'
            '        "items": [{"item_code": "A", "typo_child": 2}],\n'
            "    }\n"
            ")\n"
            'frappe.get_all("File", filters={"content": "x"})\n'
        )
        analysis = analyze_python(code, file_path="/b/apps/my_app/my_app/use.py")
        get_doc_call = next(c for c in analysis.frappe_calls if c.callee == "frappe.get_doc")
        span_by_field = {name: (l, c, el, ec) for name, l, c, el, ec in get_doc_call.field_spans}
        self.assertIn("typo_key", span_by_field)
        # "typo_key" is on line 5 (1-indexed), not spanning the whole call (lines 1..8)
        l, _c, el, _ec = span_by_field["typo_key"]
        self.assertEqual(l, 5)
        self.assertEqual(el, 5)

        # Nested child row dict inside frappe.get_doc({...})
        self.assertIn(("items", "typo_child"), get_doc_call.child_field_targets)
        child_span_map = {(t, f): (l, c, el, ec) for t, f, l, c, el, ec in get_doc_call.child_field_spans}
        self.assertIn(("items", "typo_child"), child_span_map)
        self.assertEqual(child_span_map[("items", "typo_child")][0], 6)

        get_all_call = next(c for c in analysis.frappe_calls if c.callee == "frappe.get_all")
        flt_span_map = {(dt, f): (l, c, el, ec) for dt, f, l, c, el, ec in get_all_call.filter_field_spans}
        self.assertIn((None, "content"), flt_span_map)
        self.assertEqual(flt_span_map[(None, "content")][0], 9)


if __name__ == "__main__":
    unittest.main()

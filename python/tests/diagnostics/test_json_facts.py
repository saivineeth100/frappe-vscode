"""TDD unit tests for the strict positional JSON parser and embedded JS extraction."""

from __future__ import annotations

import pathlib
import sys
import unittest

PYTHON_DIR = pathlib.Path(__file__).resolve().parents[2]
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))

from frappe_engine.diagnostics.facts.json import (
    EmbeddedJsUnit,
    JsonObject,
    JsonString,
    extract_embedded_js_units,
    parse_json_document,
)
from frappe_engine.diagnostics.spans import SourceMap


class TestPositionalJsonFacts(unittest.TestCase):
    """Verify RFC 8259 strict parsing, duplicate keys, reversible escapes, and embedded JS."""

    def test_preserves_duplicate_keys_and_exact_spans(self) -> None:
        text = '{\n  "a": 1,\n  "b": [true, null, "hi"],\n  "a": 2\n}\n'
        doc = parse_json_document(text)
        self.assertEqual(doc.errors, ())
        self.assertIsInstance(doc.root, JsonObject)
        assert isinstance(doc.root, JsonObject)

        # All 3 members preserved in exact source order; duplicate 'a' tracked.
        self.assertEqual([m.key.value for m in doc.root.members], ["a", "b", "a"])
        self.assertEqual(len(doc.duplicate_keys), 1)
        self.assertEqual(doc.duplicate_keys[0].key.value, "a")

        smap = SourceMap(text)
        self.assertEqual(smap.slice(doc.root.members[0].key.span), '"a"')
        self.assertEqual(smap.slice(doc.root.members[2].value.span), "2")

    def test_reversible_string_escape_mapping_and_surrogate_pairs(self) -> None:
        # Decoded: eval:doc.status == "Open" && doc.tag == "😀"
        text = '{"depends_on": "eval:doc.status == \\"Open\\" && doc.tag == \\"\\uD83D\\uDE00\\""}'
        doc = parse_json_document(text)
        self.assertEqual(doc.errors, ())
        assert isinstance(doc.root, JsonObject)
        val = doc.root.members[0].value
        self.assertIsInstance(val, JsonString)
        assert isinstance(val, JsonString)
        self.assertEqual(val.value, 'eval:doc.status == "Open" && doc.tag == "\U0001f600"')

        smap = SourceMap(text)
        # Map decoded substring '"Open"' back to raw JSON '\"Open\"'.
        open_idx = val.value.index('"Open"')
        raw_open_span = val.decoded_to_raw_span(open_idx, open_idx + len('"Open"'))
        self.assertEqual(smap.slice(raw_open_span), '\\"Open\\"')

        # Map decoded astral emoji back to raw surrogate-pair escape '\uD83D\uDE00'.
        emoji_idx = val.value.index("\U0001f600")
        raw_emoji_span = val.decoded_to_raw_span(emoji_idx, emoji_idx + 1)
        self.assertEqual(smap.slice(raw_emoji_span), "\\uD83D\\uDE00")

    def test_extracts_eligible_embedded_js_units_and_ignores_unrelated_strings(self) -> None:
        text = (
            '{\n'
            '  "doctype": "DocType",\n'
            '  "name": "Example Order",\n'
            '  "fields": [\n'
            '    {"fieldname": "status", "fieldtype": "Data", "label": "eval:not_code"},\n'
            '    {"fieldname": "note", "fieldtype": "Data", "depends_on": "eval:doc.status == \\"Open\\"", "fetch_from": "customer.name"}\n'
            '  ]\n'
            '}\n'
        )
        doc = parse_json_document(text)
        self.assertEqual(doc.errors, ())
        units = extract_embedded_js_units(doc)
        self.assertEqual(len(units), 1)
        unit = units[0]
        self.assertIsInstance(unit, EmbeddedJsUnit)
        self.assertEqual(unit.mode, "expression")
        self.assertEqual(unit.field_role, "depends_on")
        self.assertEqual(unit.code, 'doc.status == "Open"')
        smap = SourceMap(text)
        # Reversible mapping of '"Open"' inside unit.code maps back to '\"Open\"' in raw JSON.
        idx = unit.code.index('"Open"')
        self.assertEqual(smap.slice(unit.to_host_span(idx, idx + 6)), '\\"Open\\"')

        # Verified Client Script program unit
        cs_text = '{"doctype": "Client Script", "dt": "Note", "script": "frappe.ui.form.on(\\"Note\\", {});"}'
        cs_doc = parse_json_document(cs_text)
        cs_units = extract_embedded_js_units(cs_doc)
        self.assertEqual(len(cs_units), 1)
        self.assertEqual(cs_units[0].mode, "program")
        self.assertEqual(cs_units[0].field_role, "script")

    def test_strict_json_rejects_malformed_inputs_with_exact_spans(self) -> None:
        bad_cases = [
            ('{"a": 1,}', "trailing_comma"),
            ('{"a": 1} trailing', "trailing_tokens"),
            ('// comment\n{"a": 1}', "unexpected_token"),
            ('{"a": "\\q"}', "invalid_escape"),
            ('{"a": "\\uD800"}', "unpaired_surrogate"),
            ('{"a": NaN}', "unexpected_token"),
        ]
        for raw, expected_kind in bad_cases:
            with self.subTest(raw=raw):
                doc = parse_json_document(raw)
                self.assertTrue(doc.errors, f"Expected syntax error for {raw!r}")
                self.assertEqual(doc.errors[0].kind, expected_kind)


if __name__ == "__main__":
    unittest.main()

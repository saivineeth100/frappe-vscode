"""Unit tests for Task 09-C.1: Live-Site Bridge (C15: F067, F069, F080)."""

from __future__ import annotations

import unittest

from frappe_engine.live_site import (
    DiffKind,
    MAX_LIVE_RESPONSE_BYTES,
    MAX_PEEK_ROWS,
    build_record_peek_plan,
    classify_endpoint_response,
    diff_workspace_vs_live_metadata,
    prepare_endpoint_http_request,
)


class TestLiveSiteBridge(unittest.TestCase):
    def test_f067_record_peeker_enforces_permissions_and_row_cap(self) -> None:
        ok = build_record_peek_plan(
            site="dev.local",
            doctype="Sales Invoice",
            fields=["name", "customer"],
            limit=25,
        )
        self.assertTrue(ok.ok)
        self.assertEqual(ok.api_method, "frappe.client.get_list")
        self.assertTrue(ok.enforce_permissions)

        # Rejects ignore_permissions=True
        denied = build_record_peek_plan(
            site="dev.local",
            doctype="Sales Invoice",
            fields=["name"],
            ignore_permissions=True,
        )
        self.assertFalse(denied.ok)

        # Rejects > 100 rows (SLA-6)
        too_many = build_record_peek_plan(
            site="dev.local",
            doctype="Sales Invoice",
            fields=["name"],
            limit=MAX_PEEK_ROWS + 1,
        )
        self.assertFalse(too_many.ok)

    def test_f069_diff_preserves_missing_vs_none_vs_empty_and_order(self) -> None:
        ws = [
            {"fieldname": "a", "default": None},
            {"fieldname": "b", "label": "B"},
        ]
        live = [
            {"fieldname": "b", "label": "B"},
            {"fieldname": "a", "default": ""},
            {"fieldname": "custom_x", "fieldtype": "Data"},
        ]
        diffs = diff_workspace_vs_live_metadata(ws, live)
        kinds = {(d.fieldname, d.property_name, d.kind) for d in diffs}
        self.assertIn(("a", "default", DiffKind.MODIFIED), kinds)
        self.assertIn(("custom_x", None, DiffKind.ADDED_IN_LIVE), kinds)
        self.assertIn(("__field_order__", "order", DiffKind.REORDERED), kinds)

    def test_f080_http_workbench_prohibits_arbitrary_urls_redacts_secrets_and_caps_response(self) -> None:
        ok = prepare_endpoint_http_request(
            origin="http://dev.local:8000",
            site="dev.local",
            principal="Administrator",
            dotted_endpoint="demo_app.api.get_summary",
            verb="POST",
            headers={"Authorization": "token abc:secret", "X-Custom": "1"},
        )
        self.assertTrue(ok.ok)
        self.assertEqual(ok.url, "http://dev.local:8000/api/method/demo_app.api.get_summary")
        self.assertFalse(ok.follow_redirects)
        self.assertTrue(bool(ok.confirmation_id))
        self.assertEqual(ok.redacted_headers["Authorization"], "<redacted>")
        self.assertEqual(ok.redacted_headers["X-Custom"], "1")

        # Prohibits arbitrary raw URLs
        bad = prepare_endpoint_http_request(
            origin="http://dev.local:8000",
            site="dev.local",
            principal="Administrator",
            dotted_endpoint="https://evil.example/steal",
        )
        self.assertFalse(bad.ok)

        # Distinguishes HTTP 200 with Frappe exc vs clean response, and bounds 1 MiB
        exc_res = classify_endpoint_response(200, b'{"exc_type": "PermissionError"}')
        self.assertEqual(exc_res["http_status"], 200)
        self.assertFalse(exc_res["business_ok"])

        big_res = classify_endpoint_response(200, b"x" * (MAX_LIVE_RESPONSE_BYTES + 100))
        self.assertTrue(big_res["truncated"])
        self.assertEqual(len(big_res["body_preview"]), MAX_LIVE_RESPONSE_BYTES)


if __name__ == "__main__":
    unittest.main()

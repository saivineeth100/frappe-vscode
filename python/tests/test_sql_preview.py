"""Unit tests for Task 08.4 (F068): Static SQL Preview for frappe.get_all & frappe.qb."""

from __future__ import annotations

import unittest

from frappe_engine.sql_preview import SqlDialect, SqlPreviewStatus, preview_static_sql


class TestStaticSqlPreview(unittest.TestCase):
    def test_get_all_mariadb_and_postgres_quoting_with_bound_params(self) -> None:
        src = (
            'import frappe\n'
            'rows = frappe.get_all(\n'
            '    "Sales Invoice",\n'
            '    fields=["name", "customer", "grand_total"],\n'
            '    filters={"status": "Submitted", "docstatus": 1},\n'
            '    order_by="modified desc",\n'
            '    limit_page_length=25,\n'
            ')\n'
        )
        res_maria = preview_static_sql(src, line=2, dialect=SqlDialect.MARIADB)
        self.assertEqual(res_maria.status, SqlPreviewStatus.OK)
        self.assertIn("`tabSales Invoice`", res_maria.sql)
        self.assertIn("`name`, `customer`, `grand_total`", res_maria.sql)
        self.assertIn("ORDER BY `modified` DESC", res_maria.sql)
        self.assertIn("LIMIT 25", res_maria.sql)
        self.assertEqual([p.value for p in res_maria.params], ["Submitted", 1])

        res_pg = preview_static_sql(src, line=2, dialect=SqlDialect.POSTGRES)
        self.assertEqual(res_pg.status, SqlPreviewStatus.OK)
        self.assertIn('"tabSales Invoice"', res_pg.sql)
        self.assertIn('"name", "customer", "grand_total"', res_pg.sql)

    def test_qb_chain_static_compilation_and_secret_redaction(self) -> None:
        src = (
            'import frappe\n'
            'User = frappe.qb.DocType("User")\n'
            'q = frappe.qb.from_(User).select(User.name, User.email).where(User.api_secret == "super_secret_123").limit(10)\n'
        )
        res = preview_static_sql(src, line=3, dialect=SqlDialect.MARIADB)
        self.assertEqual(res.status, SqlPreviewStatus.OK)
        self.assertIn("FROM `tabUser`", res.sql)
        self.assertIn("`name`, `email`", res.sql)
        self.assertEqual(len(res.params), 1)
        self.assertTrue(res.params[0].redacted)
        self.assertEqual(res.params[0].value, "<redacted>")
        self.assertNotIn("super_secret_123", res.sql)

    def test_dynamic_expression_or_unknown_dialect_returns_unsupported(self) -> None:
        dyn_src = (
            'import frappe\n'
            'def run(dt, f):\n'
            '    return frappe.get_all(dt, filters=f)\n'
        )
        res = preview_static_sql(dyn_src, line=3, dialect=SqlDialect.MARIADB)
        self.assertEqual(res.status, SqlPreviewStatus.UNSUPPORTED)
        self.assertTrue(bool(res.reason))

        res_bad_dialect = preview_static_sql(
            'frappe.get_all("User", fields=["name"])\n', line=1, dialect="oracle"
        )
        self.assertEqual(res_bad_dialect.status, SqlPreviewStatus.UNSUPPORTED)


if __name__ == "__main__":
    unittest.main()

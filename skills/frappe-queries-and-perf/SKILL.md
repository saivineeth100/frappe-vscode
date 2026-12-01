---
name: frappe-queries-and-perf
description: High-performance, SQL-injection-safe Frappe database queries using frappe.qb, frappe.get_all, frappe.get_list, frappe.db.get_value, and parameterized frappe.db.sql. Use whenever writing ORM or database queries in Frappe/ERPNext.
---

# Frappe Queries & Performance Standards

Before writing any query, call `get_effective_doctype` to verify exact fieldnames and child table names.

## Query API Selection

1. **Single field / existence checks:**
   - Use `frappe.db.get_value(doctype, filters, fieldname)` or `frappe.db.exists(doctype, filters)`.
   - Use `frappe.get_cached_doc` / `frappe.get_cached_value` for frequently read Single or master DocTypes (`Company`, `Selling Settings`).
2. **List queries (`get_all` vs `get_list`):**
   - `frappe.get_all(...)`: **bypasses user permissions**—use in internal server logic/background jobs.
   - `frappe.get_list(...)`: **enforces user permissions**—use inside `@frappe.whitelist()` endpoints serving user requests.
3. **Complex joins & aggregations (`frappe.qb` / PyPika, v14+ / v15+):**
   - Prefer `frappe.qb.DocType("Sales Invoice")` with `.select(...)`, `.where(...)`, `.run(as_dict=True)`.
   - Check `resolve_frappe_symbol` if unsure about query builder helpers in your bench version.
4. **Raw SQL (`frappe.db.sql`):**
   - Never use f-strings, `%`, `.format()`, or `+` string concatenation to inject values. Always pass parameterized placeholders (`%s` or `%(key)s`) with a tuple/dict second argument.

## Performance Anti-Patterns to Avoid

- **Eliminate N+1 `frappe.get_doc` in loops:** Batch-fetch child/linked records in one `get_all` / `frappe.qb` query keyed by parent/name.
- **Avoid `SELECT *` / full `get_doc` when reading 1–2 columns:** Use `pluck="name"` or explicit `fields=[...]`.
- Run `validate_frappe_file` to catch invalid fieldnames and unsafe `frappe.db.sql` interpolation.

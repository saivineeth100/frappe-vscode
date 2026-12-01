---
name: frappe-client-scripts
description: Modern Frappe Desk client script patterns (frappe.ui.form.on, child table grid events, frm.set_query, frm.call vs frappe.call, and cur_frm removal). Use when authoring or updating DocType .js scripts.
---

# Frappe Client Scripts (`frappe.ui.form.on`)

Inspect the parent and child table fields with `get_effective_doctype(include_child_tables="full")` and existing JS hooks with `trace_doctype_hooks` before writing client scripts.

## Modern Form & Child Table Patterns

- **Parent form events:** Use `frappe.ui.form.on("DocType Name", { setup(frm) {}, refresh(frm) {}, validate(frm) {}, fieldname(frm) {} });`.
- **Child table events:** Register on the child DocType name:
  ```js
  frappe.ui.form.on("Sales Invoice Item", {
      items_add(frm, cdt, cdn) { /* row added */ },
      items_remove(frm, cdt, cdn) { /* row removed */ },
      item_code(frm, cdt, cdn) {
          const row = locals[cdt][cdn];
          // Use frappe.model.set_value(cdt, cdn, "fieldname", value)
      }
  });
  ```
- **Never use `cur_frm`:** `cur_frm` is deprecated in v14+ and breaks multi-form/dialog contexts. Always use `frm`.
- **Dynamic Link filters:** Configure `frm.set_query("field", () => ({ filters: { ... } }))` inside `setup` or `onload` (not inside tight field loops).
- **Server calls:** Prefer `frm.call({ method: "...", doc: frm.doc, args: {...} })` for document controller methods, or `frappe.call({ method: "app.module.fn", args: {...} })` for standalone `@frappe.whitelist()` endpoints (verify dotted paths via `search_whitelisted_apis`).

Validate modified `.js` files with `validate_frappe_file` before finishing.

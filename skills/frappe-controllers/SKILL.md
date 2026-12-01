---
name: frappe-controllers
description: Frappe Document controller lifecycle hooks, transaction safety, db_set vs self assignment, and frappe.throw validation patterns. Use when writing or editing DocType controllers or doc_events handlers.
---

# Frappe Document Controllers & Lifecycle Rules

Before editing a controller or `doc_events` handler, inspect the effective schema with `get_effective_doctype` and active hooks with `trace_doctype_hooks`.

## Document Lifecycle Order

1. **Insert / Save:** `before_insert` → `before_naming` → `autoname` → `before_validate` → `validate` → `before_save` → *(DB write)* → `after_insert` / `on_update` → `on_change`
2. **Submit:** `before_validate` → `validate` → `before_submit` → *(DB write, `docstatus = 1`)* → `on_submit` → `on_update` / `on_change`
3. **Cancel:** `before_cancel` → *(DB write, `docstatus = 2`)* → `on_cancel` → `on_change`
4. **Delete:** `on_trash` → *(DB delete)* → `after_delete`

## Non-Negotiable Rules

- **Never call `frappe.db.commit()` inside document hooks:** Frappe manages request/job transactions atomically; manual commits break rollback on downstream validation errors.
- **Mutate `self` before DB write:** Set/normalize fields in `before_validate` or `validate`. In `on_update` or `on_submit` (post-write), mutating `self.field = x` does **not** persist—use `self.db_set("field", value, update_modified=False)` only when necessary.
- **Fail loudly with translations:** Use `frappe.throw(_("Clear message"))` (imported from `frappe import _`) rather than silent `return` or bare exceptions.
- **Guard `self.flags` carefully:** Only set `ignore_permissions`, `ignore_validate`, or `ignore_mandatory` when strictly intentional and scoped.
- **Validate before finishing:** Run `validate_frappe_file` on the controller or hook handler to catch lifecycle commits and invalid fieldnames.

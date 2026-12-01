---
name: frappe-patches-and-fixtures
description: Idempotent Frappe database patches (patches.txt pre/post model sync, reload_doc, batched commits) and tightly scoped fixtures in hooks.py. Use when writing schema/data migrations or exporting Custom Fields and Property Setters.
---

# Frappe Patches & Fixtures

Check `frappe://bench/overview` to confirm whether the bench uses Frappe v14+ `[pre_model_sync]` / `[post_model_sync]` `patches.txt` sections.

## Writing Idempotent `patches.txt` Migrations

- **Placement:**
  - `[pre_model_sync]`: runs *before* DocType JSON schema migration (use when reading columns about to be renamed/removed).
  - `[post_model_sync]`: runs *after* schema migration (default for most data backfills).
- **Reload schema when needed:** Call `frappe.reload_doc(module_scrubbed, "doctype", doctype_scrubbed)` before querying newly added fields.
- **Idempotency:** Always check whether a record/value is already migrated so re-running `bench migrate` is safe.
- **Batch large updates:** Only inside patches/background jobs, commit in batches (e.g., every `500–1000` rows) to avoid giant transaction locks.

## Scoping `fixtures` in `hooks.py`

- **Never export unfiltered `"Custom Field"` or `"Property Setter"`:** Without filters, `bench export-fixtures` dumps customizations from every app on the site.
- **Always filter tightly** in `hooks.py`:
  ```python
  fixtures = [
      {
          "dt": "Custom Field",
          "filters": [["module", "in", ["My Custom Module"]]],
      },
      {
          "dt": "Property Setter",
          "filters": [["module", "in", ["My Custom Module"]]],
      },
  ]
  ```
- Validate modified patch Python files and `hooks.py` with `validate_frappe_file`.

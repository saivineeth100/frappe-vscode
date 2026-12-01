---
name: erpnext-safe-extensions
description: Upgrade-safe patterns for extending ERPNext and core Frappe DocTypes via custom apps (Custom Fields, Property Setters, doc_events, override_doctype_class, override_whitelisted_methods). Use whenever modifying ERPNext or core Frappe behavior.
---

# Upgrade-Safe ERPNext & Core Extensions

**Hard Rule:** Never modify files inside `apps/frappe/` or `apps/erpnext/`. All changes belong inside your custom app.

## Extension Decision Hierarchy (Lowest Coupling First)

1. **Schema & UI Tweaks (`Custom Field` / `Property Setter`):**
   - Export via `fixtures` (filtered by module/name) or Customize Form (`<module>/custom/*.json`).
   - Always check `get_effective_doctype` first to see existing custom fields and `insert_after` anchors.
2. **Side Effects & Extra Validation (`doc_events`):**
   - Register in your custom app's `hooks.py`.
   - Call `trace_doctype_hooks` first so you see all sibling app handlers and wildcard `"*"` events.
3. **Method Replacement (`override_doctype_class`):**
   - Only use when `doc_events` cannot intercept internal controller logic.
   - Check `trace_doctype_hooks` for existing overrides (`sites/apps.txt` is last-app-wins!).
   - Always subclass the active class (or upstream controller) and call `super().<method>(*args, **kwargs)` unless intentionally replacing behavior completely.
4. **API Overrides (`override_whitelisted_methods`):**
   - Preserve exact parameter signature (`resolve_frappe_symbol` on the target method) and enforce permission checks.

## Verification

- Verify all dotted paths in `hooks.py` and modified Python/JS files with `validate_frappe_file`.

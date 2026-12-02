---
name: Frappe Workspace Guardrails
description: Mandatory Frappe and ERPNext verification workflow using live bench MCP tools
applyTo: "**/*.{py,js,json}"
---

# Frappe & ERPNext Engineering Guardrails

Always follow this deterministic loop when working inside a Frappe bench workspace:

1. **Check Bench Versions First:** Read `frappe://bench/overview` before writing version-sensitive code (`v14` vs `v15` vs `v16`).
2. **Never Guess DocType Schemas:** Call `get_effective_doctype` (which merges base JSON, fixture `Custom Field`s, `Property Setter`s, child tables, and controller overrides) before referencing fieldnames, building queries, or writing client scripts.
3. **Never Override Blindly:** Call `trace_doctype_hooks` before adding `doc_events`, `override_doctype_class`, or `doctype_js` entries so existing sibling app hooks are respected.
4. **Trace Field Impact & Permissions:** Call `find_field_usages` before renaming, removing, or changing a DocType field, and call `explain_permission_chain` before modifying roles, `permlevel`s, `permission_query_conditions`, or `has_permission` hooks.
5. **Verify Framework & App APIs:** Call `resolve_frappe_symbol` or `search_whitelisted_apis` before calling unfamiliar Frappe/ERPNext helpers or `frappe.call` endpoints.
6. **Never Edit Core Apps:** Put all customizations inside your custom app—never modify files under `apps/frappe/` or `apps/erpnext/`.
7. **Mandatory Self-Correction Gate:** After creating or modifying any `.py`, `.js`, or DocType `.json` file, run `validate_frappe_file` and fix all `error` diagnostics before presenting your final response.

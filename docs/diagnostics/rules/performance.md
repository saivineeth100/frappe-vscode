# Performance

[User guide](../../index.md) · [All diagnostics](../README.md) · [Settings](../configuration.md) · [Quick fixes](../quick-actions.md)

Read the explanation and example for the diagnostic code in your editor. Examples assume the named APIs and metadata are available in the relevant version.

## On this page

- [FR-PF-001 — Repeated query in a loop](#fr-pf-001)

<a id="fr-pf-001"></a>
## Repeated query in a loop (FR-PF-001)

**Severity:** Information · **Default:** On

### Why this appears

A database-related call evaluated repeatedly in a loop may cause unnecessary work. Static analysis cannot measure the number of actual database queries.

### What to check or change

Review repeated `frappe.get_doc` calls over many rows. Batching may help, but preserve permissions, caching, result shape and required document behavior.

Further reading: [code-review guidance, Performance section](https://github.com/frappe/skills/blob/main/skills/frappe-code-review/SKILL.md) · [Frappe Database API — get_value](https://docs.frappe.io/framework/user/en/api/database#frappedbget_value) · [Frappe Database API — get_all](https://docs.frappe.io/framework/user/en/api/database#frappedbget_all).

**Quick fix:** Review manually; settings actions may be available.

---

[Back to all diagnostics](../README.md)

# Performance diagnostics

[Quick actions and reviewed fixes](../quick-actions.md)

The performance category identifies repeated database-access patterns that deserve review before they become expensive on large documents or datasets.

## Rule in this category

- [FR-PF-001 — N+1 query in loop](#fr-pf-001)

<a id="fr-pf-001"></a>
## N+1 query in loop (FR-PF-001)

**Default:** Information · enabled · configurable.

**Current behavior:** Keep proven repeated evaluation in same loop scope, not measured database count; exclude test files, `frappe.get_all`, `frappe.get_doc({...})` dict construction, one-shot phases, and unresolved API identity. Distinguish cache hit possibility, cardinality and permission semantics in guidance.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `query-loop` | PYTHON | not-test | any | any | — |

### Examples and limits

**Matching case:** Resolved query in repeated loop body => info.

**Nonmatching or legitimate case:** Query outside loop/one-shot iterator expression excluded.

**Unknown context:** Unknown loop/API identity => partial; cold/warm query count unresolved.

### Quick actions and suppression

No batching auto-fix. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `erpnext-version-15/erpnext/accounts/doctype/sales_invoice/sales_invoice.py` lines 788–798 (SHA-256 `330e873cd1e596aa31e33bbc107f7ab0797ca6020499e8ac3fecb0abf1ca6f33`).
- `erpnext-version-15/erpnext/accounts/doctype/sales_invoice/sales_invoice.py` lines 2998–3013 (SHA-256 `330e873cd1e596aa31e33bbc107f7ab0797ca6020499e8ac3fecb0abf1ca6f33`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [code-review guidance, Performance section](https://github.com/frappe/skills/blob/main/skills/frappe-code-review/SKILL.md)
- [Frappe Database API — get_value](https://docs.frappe.io/framework/user/en/api/database#frappedbget_value)
- [Frappe Database API — get_all](https://docs.frappe.io/framework/user/en/api/database#frappedbget_all)
- [get_list](https://docs.frappe.io/framework/user/en/api/database#frappedbget_list)
- [Frappe installer source](https://github.com/frappe/frappe/blob/develop/frappe/installer.py)
- [Frappe code-review checklist — Performance](https://github.com/frappe/skills/blob/main/skills/frappe-code-review/SKILL.md)
- [Frappe Recorder](https://docs.frappe.io/framework/user/en/profiling)
- [Document API](https://docs.frappe.io/framework/user/en/api/document)

## Further reading

- [Frappe Database API](https://docs.frappe.io/framework/user/en/api/database)
- [Frappe Document API](https://docs.frappe.io/framework/user/en/api/document)
- [Frappe Profiling and Monitoring](https://docs.frappe.io/framework/user/en/profiling)

The examples and applicability descriptions are documentation of the target rule; no example or performance measurement has been executed against a running Frappe site.

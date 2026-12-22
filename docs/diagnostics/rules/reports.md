# Reports

[User guide](../../index.md) · [All diagnostics](../README.md) · [Settings](../configuration.md) · [Quick fixes](../quick-actions.md)

Read the explanation and example for the diagnostic code in your editor. Examples assume the named APIs and metadata are available in the relevant version.

## On this page

- [FR-RP-001 — Untranslated report label](#fr-rp-001)
- [FR-RP-002 — Translated values used as business values](#fr-rp-002)

<a id="fr-rp-001"></a>
## Untranslated report label (FR-RP-001)

**Severity:** Warning · **Default:** On

### Why this appears

User-facing report column or filter labels should use the supported translator where applicable.

### What to check or change

For a Python report column with a literal label such as `"Customer"`, use the supported `_()` translator when the label is meant to be localized. Leave business keys unchanged.

Further reading: [Script Report guide — Columns and Filters](https://docs.frappe.io/framework/user/en/desk/reports/script-report) · [translation guide](https://docs.frappe.io/framework/user/en/translations).

**Quick fixes (when available):** [Wrap report label](../quick-actions.md#wrap-report-label). Review before applying.

<a id="fr-rp-002"></a>
## Translated values used as business values (FR-RP-002)

**Severity:** Warning · **Default:** On

### Why this appears

A report option's translated display text may be confused with its stable business value.

### What to check or change

For an option such as Open, keep the stored/filter value stable and localize the label using a supported label/value option form. Verify the control's API before changing the option shape.

Further reading: [Official Script Report guide — Adding filters](https://docs.frappe.io/framework/user/en/desk/reports/script-report) · [Frappe development-branch Select source](https://github.com/frappe/frappe/blob/develop/frappe/public/js/frappe/form/controls/select.js) · [Frappe v15 query-report source](https://github.com/frappe/frappe/blob/version-15/frappe/public/js/frappe/views/reports/query_report.js).

**Quick fixes (when available):** [Separate report option](../quick-actions.md#separate-report-option). Review before applying.

---

[Back to all diagnostics](../README.md)

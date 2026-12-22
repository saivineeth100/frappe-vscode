# Fixtures

[User guide](../../index.md) · [All diagnostics](../README.md) · [Settings](../configuration.md) · [Quick fixes](../quick-actions.md)

Read the explanation and example for the diagnostic code in your editor. Examples assume the named APIs and metadata are available in the relevant version.

## On this page

- [FR-FX-001 — Broad fixture export](#fr-fx-001)

<a id="fr-fx-001"></a>
## Broad fixture export (FR-FX-001)

**Severity:** Warning · **Default:** On

### Why this appears

Exporting sensitive fixture types without a filter may include more records than intended.

### What to check or change

For Custom Field fixtures, add a filter that selects the customization records you intend to export. A supported nonempty OR-only filter counts as a scope; deliberate full exports remain review items.

Further reading: [official custom-field installation guide](https://docs.frappe.io/framework/user/en/guides/app-development/how-to-create-custom-fields-during-app-installation) · [Frappe v15 Custom Field schema](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/custom/doctype/custom_field/custom_field.json) · [official fixtures hook guide](https://docs.frappe.io/framework/user/en/python-api/hooks#fixtures).

**Quick fixes (when available):** [Add fixture filter](../quick-actions.md#add-fixture-filter). Review before applying.

---

[Back to all diagnostics](../README.md)

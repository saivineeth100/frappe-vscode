# Fixture diagnostics

[Quick actions and reviewed fixes](../quick-actions.md)

[Diagnostics reference](../README.md) · [Configuration and suppression](../configuration.md) · [Hook diagnostics](hooks.md)

Fixtures let an app distribute selected database records as version-controlled JSON. The extension does not execute export commands or inspect live database records to determine the number of affected rows.

<a id="fr-fx-001"></a>
## Unfiltered fixture export (FR-FX-001)

**Default:** Warning · enabled · configurable.

**Current behavior:** Verify exact sensitive broad fixture role and omitted/empty filters and or_filters; nonempty supported OR-only filter counts as scope. Intentional full export remains review not defect; unknown filter shape => partial.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `unfiltered-export` | HOOKS | all | hooks-file | any | — |

### Examples and limits

**Matching case:** Verified sensitive unfiltered fixture registration => warning.

**Nonmatching or legitimate case:** Nonempty verified filters or supported or_filters; unrelated ordinary fixture type.

**Unknown context:** Unknown static filter/role => partial.

### Quick actions and suppression

Explicit typed filter choice only; no invented values. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/utils/fixtures.py` lines 63–87 (SHA-256 `0434efcce38d9653cec5ecab031ff242c2d114e67e6604482c6ac846d18a988a`).
- `frappe-version-15/frappe/translate.py` lines 432–439 (SHA-256 `b5c90a65ec15142ecfe3bae17e6716bbbb2b8f272511a6b5d2bf8399133b8327`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [official custom-field installation guide](https://docs.frappe.io/framework/user/en/guides/app-development/how-to-create-custom-fields-during-app-installation)
- [Frappe v15 Custom Field schema](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/custom/doctype/custom_field/custom_field.json)
- [official fixtures hook guide](https://docs.frappe.io/framework/user/en/python-api/hooks#fixtures)
- [v15 Property Setter schema](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/custom/doctype/property_setter/property_setter.json)
- [v15 fixture exporter](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/utils/fixtures.py)
- [v15 Print Format metadata](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/printing/doctype/print_format/print_format.json)
- [Database API](https://docs.frappe.io/framework/user/en/api/database)
- [v15 exporter](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/utils/fixtures.py)
- [v16 exporter](https://raw.githubusercontent.com/frappe/frappe/version-16/frappe/utils/fixtures.py)
- [v14 exporter source](https://raw.githubusercontent.com/frappe/frappe/version-14/frappe/utils/fixtures.py)
- [official Hooks guide](https://docs.frappe.io/framework/user/en/python-api/hooks#fixtures)
- [Exporting Customizations](https://docs.frappe.io/framework/user/en/guides/app-development/exporting-customizations)

# Report diagnostics

[Quick actions and reviewed fixes](../quick-actions.md)

Report labels are presentation text; filter values often form part of a business-data contract. Translating the former helps users read reports, whereas changing the latter with the user's language can break comparisons and saved filters.

## Rules in this category

- [FR-RP-001 — Untranslated report label](#fr-rp-001)
- [FR-RP-002 — Translated business logic values](#fr-rp-002)

## Applicability

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-RP-001` | `report-label` | PYTHON | report-python | any | any | `frappe-missing-translate-function-in-report-python` |
| `FR-RP-002` | `report-option` | JAVASCRIPT | report-js | any | any | `frappe-translated-values-in-business-logic` |

The Python profile selects a source with an exact ancestor directory `report` or basename `report.py`, except an exact ancestor `regional` or any segment beginning `test_` (including the filename). The JavaScript profile requires an exact ancestor `report`, with no regional or test exclusion. `reports`, `reporting` and `Report` are not equivalent directory names. A standalone `report.js` outside that directory is not selected. Embedded JavaScript in JSON is not selected.

Pathless snippets require authorized report context to establish applicability; unknown ancestry is not a clean result. Neither rule requires an indexed Report record or a known Frappe version for detection. Version-specific runtime proof is separate for executable actions.

<a id="fr-rp-001"></a>
## Untranslated report label (FR-RP-001)

**Default:** Warning · enabled · configurable.

Column headings should be localized while field identifiers remain stable. Frappe's [Script Report guide — Columns and Filters](https://docs.frappe.io/framework/user/en/desk/reports/script-report) demonstrates translated column labels in the `columns` returned by `execute`. The [translation guide](https://docs.frappe.io/framework/user/en/translations) explains marking literal source text for translation. The upstream selector `frappe-missing-translate-function-in-report-python` specifically flags raw string values in dictionary `label` entries and builtin `dict(label=...)` calls in report paths.

### Before — raw column label

**What changes:** Wrap the `"Amount"` label in **`_("Amount")`** and import `_` from Frappe. The fieldname and fieldtype stay unchanged.

<details>
<summary>View original code</summary>

```python
columns = [
    {"fieldname": "amount", "label": "Amount", "fieldtype": "Currency"},
]
```

</details>

### After — translate the presentation label

```python
from frappe import _

columns = [
    {"fieldname": "amount", "label": _("Amount"), "fieldtype": "Currency"},
]
```

The field identifier and type stay unchanged. The literal label is passed to the framework translator so the catalogue can provide localized presentation text. This is an original teaching example of the column contract in the official Script Report guide; it does not require changing the report's query or data keys. A catalogue entry must actually exist to show a translation in the chosen language.

### Before — builtin dictionary constructor

**What changes:** `label="Amount"` → **`label=_("Amount")`** and import `_` from Frappe; keep the column definition otherwise unchanged.

<details>
<summary>View original code</summary>

```python
column = dict(fieldname="amount", label="Amount", fieldtype="Currency")
```

</details>

### After — same column with translated label

```python
from frappe import _

column = dict(fieldname="amount", label=_("Amount"), fieldtype="Currency")
```

This second form follows the actual positive and negative dictionary-constructor cases in upstream `rules/report.py`. See the [pinned upstream rule file](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/report.yml) (supplied snapshot inspected locally; remote retrieval unsuccessful).

### When reported and exclusions

The `report-label` branch detects each explicitly authored ordinary Unicode string value at an exact `label` dictionary key, or explicit `label=` keyword of a verified builtin `dict` call (including a proven alias). Raw, empty, triple-quoted and statically adjacent ordinary string literals qualify. Parentheses do not change the literal. Duplicate or overwritten explicit labels still qualify individually, because detection reviews written occurrences rather than just the final dictionary.

Variables, computed keys, f-strings, bytes, `+` concatenation, formatting expressions, numeric values, arbitrary calls and unpack-only mappings do not match this exact branch. An existing translation call is not a raw literal even if its binding is shadowed; that is not proof it correctly translates. A shadowed `dict` is not builtin.

Unknown relevant syntax or binding may yield partial coverage; a helper dictionary in the selected path can be reported even if it is not actually a column. Review whether the label really is user-facing before changing it.

**Quick action:** `frappe.fix.wrap-report-label` — reviewed edit, no Fix All. Requires a verified effective user-facing label and translator (or safely insertable import), exact current source and no ambiguous competing member. The action preserves literal spelling, comments and other arguments, previews catalogue impact and does not edit translation files. Unknown runtime, recovery-only evidence or unproven role means guidance only.

**Suppression:** the anchor is the actual `label` key or keyword start, not necessarily the highlighted literal. Use `frappe-ignore: FR-RP-001` or `nosemgrep: frappe-missing-translate-function-in-report-python` in a real comment at the applicable same/preceding anchor line. See [suppression rules](../configuration.md).

<a id="fr-rp-002"></a>
## Translated business logic values (FR-RP-002)

**Default:** Warning · enabled · configurable.

The upstream `frappe-translated-values-in-business-logic` selector explicitly recommends separate `label` and `value` members instead of translated strings as direct option values. The report code may use the selected value in a server comparison, a default, a saved filter or a URL. Localizing the business key itself creates a language-dependent interface.

### Before — translating the option value itself

**What changes:** Separate translated **`label`** values from stable **`value`** strings (`"Open"`, `"Closed"`). Review the installed option contract and existing stored/filter values before migrating.

<details>
<summary>View original code</summary>

```javascript
frappe.query_reports["Order Status"] = {
    filters: [
        {
            fieldname: "status",
            label: __("Status"),
            fieldtype: "Select",
            options: [__("Open"), __("Closed")],
            default: "Open",
        },
    ],
};
```

</details>

### After — stable value, localized label (reviewed migration)

```javascript
frappe.query_reports["Order Status"] = {
    filters: [
        {
            fieldname: "status",
            label: __("Status"),
            fieldtype: "Select",
            options: [
                { label: __("Open"), value: "Open" },
                { label: __("Closed"), value: "Closed" },
            ],
            default: "Open",
        },
    ],
};
```

This example represents an application whose established business keys are `Open` and `Closed`. It is not a claim that every existing report has those keys, that a migration preserves old translated values, or that every Frappe release/control supports this object shape. Verify the installed Select control and the report's actual consumers before adopting it.

The default, saved filters, URL parameters, client comparisons, server-side filters and external callers must agree with the stable values; migration of those consumers is a separate reviewed change.

**Why the pattern is justified:**

- [Upstream `rules/report.yml` at the supplied snapshot](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/report.yml) explicitly specifies the label/value object recommendation. The actual YAML was inspected from the supplied archive, not retrieved remotely.
- [Official Script Report guide — Adding filters](https://docs.frappe.io/framework/user/en/desk/reports/script-report) documents JavaScript report filters and their availability in the Python `execute` filter dictionary. It also shows ordinary untranslated string options with a stable default. This is another candidate pattern to review when the installed control provides display localization automatically.
- [Frappe development-branch Select source](https://github.com/frappe/frappe/blob/develop/frappe/public/js/frappe/form/controls/select.js): `parse_option` separates object values from display labels; `add_options` assigns the option value and display text separately. Its primitive-option branch also keeps the value while translating the display label. This source was read directly, but a mutable development branch is not proof of support in a particular released version. The implementation can translate labels again, so verify actual locale/context/catalogue behavior rather than assuming a particular display string.
- [Frappe v15 query-report source](https://github.com/frappe/frappe/blob/version-15/frappe/public/js/frappe/views/reports/query_report.js): `setup_filters` constructs the controls and sets defaults; `get_filter_values` is used by URL serialization, report generation and saving reports. This establishes why stable values matter, not support for every option object on v15.

The v15/v16 Select source files and ERPNext Balance Sheet JavaScript were not retrievable in this review. No claim of verified release-specific object-option behavior is made. Prefer the actual installed source for that decision.

### Label and value flow

```mermaid
flowchart LR
    A[Stable source key] --> B[Select option value]
    A --> C[Translation lookup]
    C --> D[Display label]
    B --> E[Selected filter value]
    D --> F[User interface]
    E --> G[Report request]
    E --> H[Saved filter or URL]
    G --> I[Business comparison]
```

The diagram describes the intended separation for a verified control, not a claim that a particular runtime or translation catalogue has been tested.

### When reported and exclusions

The `report-option` branch detects a verified Frappe JavaScript translator call (including a stable proven alias) used directly as a non-spread element of a direct `options` array inside a direct filter object in a direct `filters` array. The call must be nonoptional and have exactly one ordinary quoted string argument, including an empty literal. The keys may be identifiers, exact quoted strings or proven constant computed strings.

The detector does not require a specific report name, assignment form or field type; that is a structural review scope, not proof of the control's actual behavior.

Plain strings and label/value objects do not match. Unrelated nested options, siblings of `filters`, callbacks, assigned arrays, spread-only elements, dynamic arguments, static templates, concatenations and multiargument calls are excluded from this branch. A proven shadow or foreign function is not the Frappe translator. Unknown translator identity or relevant uncertain ancestry yields partial coverage. Duplicate explicit properties can still produce warnings; unknown overwrites prevent an executable action.

This direct-containment policy is narrower than a generic upstream nested pattern.

**Quick action:** `frappe.fix.separate-report-option` — reviewed edit, no choices and no Fix All. It retains the original translation call as the label and uses the exact decoded source literal for the proposed stable value. The indexed report, effective property, installed control serialization, unique value, developer approval of the intended key, downstream behavior and current source must all be proven. If the intended value differs from the source literal, provide manual guidance, not an automatic different-key choice. Do not automatically migrate callers, saved filters, URLs, database data or catalogue entries. Unverified runtime, opaque spread, changed downstream contract or incomplete coverage means guidance only.

**Suppression:** the anchor is the start of the direct translation element call. Use `frappe-ignore: FR-RP-002` or `nosemgrep: frappe-translated-values-in-business-logic` at the same/preceding anchor line according to [configuration](../configuration.md). Multiple occurrences on the same physical line may share a suppression line; comment-looking strings do not count.

## Source-backed scope and related rules

Both upstream rules are warnings and contain no Semgrep `fix` field. The extension's planned reviewed actions are distinct from upstream autofix. The supplied upstream snapshot has four annotated Python report cases (two positive, two negative) and no annotated JavaScript report fixture. The JavaScript examples are original, justified by the YAML recommendation and the inspected framework source, not invented upstream test cases. Actual detector execution, parity and runtime acceptance remain pending.

- [Translation diagnostics](translations.md) cover literal and formatting issues independently; suppressing a report rule does not suppress a translation finding.
- [Code-quality diagnostics](quality.md) and [correctness diagnostics](correctness.md) describe additional structural concerns, including duplicate keys.
- [Configuration and suppression](../configuration.md) explains policy and comment syntax.
- [Diagnostics index](../README.md) lists the remaining categories.

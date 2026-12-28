# DocType and field diagnostics

[Quick actions and reviewed fixes](../quick-actions.md)

These diagnostics check references to Frappe DocTypes, effective fields, schema relationships, Single DocType APIs and controller lifecycle methods. They use the shared static analysis and metadata services; they do not import or execute Frappe, query a database, or guarantee that live database customizations match the indexed checkout.

## Rules in this category

- [FR-DT-001 - Unknown DocType](#fr-dt-001)
- [FR-DT-002 - Unknown field](#fr-dt-002)
- [FR-DT-003 - Invalid schema link/table/fetch reference](#fr-dt-003)
- [FR-DT-004 - Incorrect Single DocType read API](#fr-dt-004)
- [FR-DT-005 - Non-submittable lifecycle hook](#fr-dt-005)
- [FR-DT-006 - Incorrect Single DocType write API](#fr-dt-006)
- [FR-DT-007 - Non-table field used as table](#fr-dt-007)
- [FR-DT-008 - Non-DB field used in database query](#fr-dt-008)
- [Runtime field extraction logic](#runtime-field-extraction-logic)

## How effective schema validation works

```mermaid
flowchart TD
    B[Base DocType] --> E[Effective schema]
    C[Custom Fields] --> E
    P[Property Setters] --> E
    S[Captured bench, site and source overlay] --> E
    E --> L[Shared schema lookup]
    L --> A[Present]
    L --> M[Proven absent]
    L --> N[Proven not installed]
    L --> U[Unknown or incomplete]
    A --> R[Evaluate applicable rule]
    M --> R
    N --> R
    U --> I[Incomplete coverage; no speculative finding]
```

Customizations are considered in their approved order, not as unrelated schemas. An unknown lookup result is not treated as a missing DocType or field.

| Lookup state | Meaning |
|---|---|
| `PRESENT` | Unambiguous positive metadata in the captured effective scope. A field can be present but its kind unknown. |
| `ABSENT` | Authoritative negative result only after complete relevant authorized static metadata coverage. |
| `NOT_INSTALLED` | A positive, uniquely owned bench DocType is excluded by a verified selected site's installed-app list, with no alternative effective definition. DocType lookups only. |
| `UNKNOWN` | Insufficient coverage, denied metadata, conflicting definitions, unresolved membership, dynamic binding or unsupported version. Never a synonym for absence. |

The lookup order is exact DocType name followed by the existing unique `strip().lower()` match. A collision is unknown; field names are case-sensitive. Bench-derived app lists do not establish site membership.

If a selected site's membership is unknown, only unambiguous local field facts not affected by that uncertainty may be used. An unavailable installed app root prevents negative conclusions where coverage depends on it. Even a completely empty scope proves absence only when eligible roots were actually enumerated and metadata scans completed. Live database-only customization is outside scope; known unsynchronized metadata makes affected properties unknown.

Effective schema order is base, Custom Fields, then permitted Property Setters in captured app order, including authorized unsaved overlays. A malformed contributor or duplicate definition must not be silently ignored. Missing flags are unknown unless a complete well-formed record legitimately supplies a declared false default. Presence and field-kind certainty are distinct. No uninstalled customization layer is included when determining site field membership. A missing or malformed source cannot establish complete membership.
### How references are identified

The Python and JavaScript analyzers resolve canonical calls, receiver bindings, arguments and version-specific registry roles before projecting DocType and field occurrences. A proven framework global may be used without an explicit import where the existing semantic contract establishes it. A local shadow, arbitrary same-named method or unknown receiver is not a Frappe call. Duplicate arguments and opaque spreads make affected references indeterminate.

Unknown framework version allows only independently established version-invariant roles, not a guessed latest version.

The recognized roles include primary and secondary DocType arguments, supported document-object `doctype` members, qualified filter DocTypes and actual form registrations. `DOCNAME` is not a DocType merely because it is a string. A snippet hint cannot replace an explicit unresolved target. Fields are extracted from bound field arguments, projections, mapping keys, filters, verified child-row operations and proven document member accesses. A call's callable validity and schema validity are independent.

| Field role | Meaning |
|---|---|
| `field` | Direct registry field argument or appropriate field list |
| `projection` | Supported query projection or simple recognized ordering grammar |
| `filter` | Supported filter field/key, including a verified child filter |
| `field-map` | Keys of a field-value/document map, not values |
| `table` | Explicit table operand or proven parent component of child traversal |
| `child-row` | Child payload key or child-field argument against the resolved child |
| `doc-attribute` | Proven document member access |
| `doc-method` | Actual field operand of a verified document method, not its method-name slot |
| `embedded-doc` | Verified `doc` member in expression mode |
| `fixture-filter` | Verified fixture filter field |
| `schema-fetch` | Target-field role for schema relationships, owned by DT-003 |

More specific roles take precedence over generic field/map roles. Exact projection/filter roles are preferred over generic field; document roles apply only to actual document operands. Child-row binding retains the real child owner even in another field role.

### Field grammar and special fields

- Literal strings or supported literal sequences supply individual field occurrences. Map keys, not field values, are checked. Supported filters include mappings, triples `[field, operator, value]`, qualified quadruples `[doctype, field, operator, value]` and supported nested structures. A qualified owner is looked up separately. Unknown entries do not erase independent proven entries. No record name, operator, value, comment or arbitrary string is a field.
- Standard fields: `name`, `owner`, `creation`, `modified`, `modified_by`, `docstatus`, `idx`, `_user_tags`, `_comments`, `_assign`, `_liked_by`. Child-only `parent`, `parentfield`, `parenttype` require a proven child table; tree-only `lft`, `rgt`, `old_parent` require a proven tree. Unknown relevant flags make those lookups indeterminate.
- Runtime `doctype`, `flags`, `meta`, `__*` are exempt only in actual document attribute/method or verified embedded document roles, not in query projections or filters. Onload keys are not schema fields. Standard/runtime fields used as proven explicit table operands can be proven non-table.
- Projections use trimmed spelling for analysis while preserving source. `*` is not a field lookup. Bare names are exact. `items.qty` can resolve a proven child relation; `` `tabSales Invoice`.grand_total `` can use a verified explicit DocType qualifier. Missing parent fields are reported only where traversal is established. Unsupported SQL aliases, aggregates (`SUM(idx) as total`), computed SQL and unrelated qualifiers are not treated as literal fieldnames. No general SQL parser, arbitrary Link traversal or guarantee of physical column existence is implied. Layout fields remain valid where a form role permits them.
- Python document bindings and JS form/child contexts come from actual semantic facts, not names such as `frm`, `doc`, `cdt` or `cdn`. Returned child rows from verified `append` or `add_child` carry child ownership. A form's DocType reference belongs to its registration, not every inherited handler use.

### Coverage and evidence conventions

A branch is evaluated when all applicable candidates are determinate, partial when some relevant facts are unresolved, and unavailable when a required capability is wholly missing. Excluded constructs are not lookup failures. Only proven violations produce evidence. Unknown relevant binding or metadata must not become a false negative presented as complete validation. Independent proven findings can survive partial coverage.

<a id="fr-dt-001"></a>
## Unknown DocType (FR-DT-001)

A DocType typo or an unavailable owning app prevents references from being resolved against the intended schema.

**Default:** Error · enabled · configurable.

### Applicability and detection

| Branch | Capability / source role | Exact `reference_role` values |
|---|---|---|
| `python-reference` | PYTHON, any eligible source | `doctype`, `single-doctype`, `secondary-doctype`, `document-dict`, `qualified-filter` |
| `javascript-reference` | JAVASCRIPT, any eligible source | Same five roles plus `form-registration` |
| `hook-key` | HOOKS, actual hooks-file | `doc-events`, `doctype-class-map`, `doctype-callable-map`, `doctype-asset-map`, `doctype-list` |
| `fixture-doctype` | HOOKS, actual hooks-file | `fixture-string`, `fixture-dt`, `fixture-doctype` |

Roles reflect actual registry slots and evaluated registration shape: a primary ordinary or Single DocType, nonprimary DocType argument, supported document-object member, qualified filter's owner element or form registration. Specific roles take precedence: form registration, document object, qualified filter, secondary, Single, ordinary. Hook keys/list values come from `DOC_EVENTS`, `DOCTYPE_CLASS_MAP`, `DOCTYPE_CALLABLE_MAP`, `DOCTYPE_ASSET_MAP`, `DOCTYPE_LIST`; wildcard is exempt only if the actual hook shape permits it.

Fixtures use literal list entries or actual `dt` member, with `doctype` alias only if the applicable contract verifies it. Opaque or unsupported expansion remains indeterminate. Scheduler frequencies, whitelisted endpoint paths and arbitrary keys are not DocType references. Static indirect registrations retain actual source-local provenance, not merged content from another file.

For every proven reference, resolve the captured DocType once. PRESENT is clean. ABSENT produces `not-indexed` with a message limited to the verified static scope. NOT_INSTALLED produces `app-not-installed` with actual site and owning app. UNKNOWN produces incomplete coverage.

Do not infer a target from a nearby controller or hint. No embedded DT-001 branch exists; unknown embedded ownership affects DT-002 coverage instead. A qualified projection's recognized owner is used for field lookup, not an additional speculative DT-001 producer.

### Example context

These are illustrative static-analysis examples, not a complete live ERPNext schema. Assume complete authorized effective metadata, a supported registry version (v16 unless stated otherwise), installed targets unless specified, and verified framework bindings. “Clean” refers only to this rule/branch.

- Existing DocTypes: `Customer` and `Sales Invoice` (regular; Sales Invoice is submittable).
- `Missing`, `Other Missing` and the misspellings in the examples are absent from the complete example index.
- The `Extra Record` example explicitly uses a separate selected site that excludes its owning app.

### Examples

| Example (supported binding) | Result |
|---|---|
| `frappe.get_doc("Customer", "C-1")` | Clean |
| `frappe.get_doc("Missing", "X")` | `python-reference`, `not-indexed` at `"Missing"` |
| `frappe.get_list("Sales Invoice", parent_doctype="Missing")` | Same reason at the secondary reference |
| `frappe.get_all("Sales Invoice", filters=[["Missing", "qty", "=", 1]])` | Independent qualified-filter DocType finding, no dependent missing field |
| `frappe.get_doc({"doctype": "Missing", "customer": "X"})` | One document-dict finding; `X` is not a DocType |
| `frappe.get_doc(dt, "X")` with unresolved dt | Partial, no guessed DocType |
| `frappe.ui.form.on("Missing", {refresh(form) { form.set_value("status", "Draft"); }})` | One `javascript-reference` at registration, not each handler |
| `doc_events={"*":{"validate":"my_app.ev.ok"}}` in hooks.py | Allowed wildcard, clean |
| `doctype_js={"Missing":"public/js/x.js"}` | `hook-key` at the DocType key |
| `fixtures=["Missing", {"dt":"Other Missing","filters":[]}]` | Two `fixture-doctype` occurrences |
| `frappe.get_doc("Extra Record")` where verified site excludes unique owning `extra_app` | `app-not-installed`; unknown membership does not justify this result |

A shadowed `frappe`, arbitrary object property or unrelated literal does not become a reference. Unique normalized `sales invoice` resolves without a separate spelling warning; conflicting owners are unknown.

### Source applicability and upstream compatibility

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-DT-001` | `python-reference` | PYTHON | not-test | any | any | - |
| `FR-DT-001` | `javascript-reference` | JAVASCRIPT | not-test | any | any | - |
| `FR-DT-001` | `hook-key` | HOOKS | all | hooks-file | any | - |
| `FR-DT-001` | `fixture-doctype` | HOOKS | all | hooks-file | any | - |

### Before and After

**Source and rationale:** [Document API - get_doc](https://docs.frappe.io/framework/user/en/api/document) identifies the first operand as a DocType; [ERPNext Customer schema](https://github.com/frappe/erpnext/blob/develop/erpnext/selling/doctype/customer/customer.json) confirms the corrected target. `C-1` is an example record identifier; choose the actual record. [Bench commands](https://docs.frappe.io/framework/user/en/bench/frappe-commands) documents list-apps and install-app; verify site membership and review migration impact before installation.

**What changes:** `Custmer` → **`Customer`** - use the actual indexed DocType.

<details>
<summary>View original code</summary>

**Before** - misspelled DocType in the example schema.

```python
frappe.get_doc("Custmer", "C-1")
```

</details>

**After** - refer to the actual indexed DocType.

```python
frappe.get_doc("Customer", "C-1")
```

If the correct DocType belongs to an app not installed on the selected site, verify site selection and installation instead of replacing a valid DocType name.

A JavaScript form registration and a Python hook mapping must also use the correct DocType.

**Source and rationale:** [Form Scripts](https://docs.frappe.io/framework/user/en/api/form) defines registration against the DocType name; [ERPNext Sales Invoice schema](https://github.com/frappe/erpnext/blob/develop/erpnext/accounts/doctype/sales_invoice/sales_invoice.json) is the corresponding schema. No claim is made that the sample handler performs business logic.

**What changes:** `Sales Invoce` → **`Sales Invoice`** - correct the form-handler DocType name.

<details>
<summary>View original code</summary>

**Before**

```javascript
frappe.ui.form.on("Sales Invoce", { refresh(frm) {} });
```

</details>

**After**

```javascript
frappe.ui.form.on("Sales Invoice", { refresh(frm) {} });
```

**Source and rationale:** [Hooks - Fixtures](https://docs.frappe.io/framework/user/en/python-api/hooks) documents DocType names and filtered fixture definitions. Limit the export to intended records; the example does not recommend exporting all Customer records.

**What changes:** `Custmer` → **`Customer`** - correct the fixture DocType; keep its filter unchanged.

<details>
<summary>View original code</summary>

**Before** (in the app's actual `hooks.py`)

```python
fixtures = [{"dt": "Custmer", "filters": [["name", "=", "C-1"]]}]
```

</details>

**After**

```python
fixtures = [{"dt": "Customer", "filters": [["name", "=", "C-1"]]}]
```

[Hooks - CRUD Events](https://docs.frappe.io/framework/user/en/python-api/hooks) also documents DocType keys in `doc_events`; replace a misspelled key only when the intended owner is proven. For example, change `{"Custmer": {"validate": "my_app.events.check"}}` to `{"Customer": {"validate": "my_app.events.check"}}` for an existing compatible handler.

The diagnostic only treats these as DocType references when the registration or fixture role is proven.

### Quick actions and suppression

A reviewed replacement may be offered for an indexed missing name. A separate confirmed install-app command may be offered only for proven site exclusion. No automatic installation or fuzzy app selection. Use [configuration and suppression](../configuration.md) for ordinary policy.

<a id="fr-dt-002"></a>
## Unknown field (FR-DT-002)

Incorrect field names can cause invalid projections, filters or document updates; child fields must be checked against the child DocType.

**Default:** Error · enabled · configurable.

### Applicability and detection

| Branch | Capability / source role | Allowed `reference_role` |
|---|---|---|
| `python-reference` | PYTHON, any eligible source | `field`, `projection`, `filter`, `field-map`, `table`, `child-row`, `doc-attribute`, `doc-method` |
| `javascript-reference` | JAVASCRIPT, any eligible source | Same eight roles, only verified JS roles/bindings |
| `expression-reference` | EMBEDDED_JS, eligible-embedded-unit | `embedded-doc` in expression mode; same eight JS roles in verified Client Script program mode |
| `fixture-filter` | HOOKS, hooks-file | `fixture-filter` |

Resolve the actual owner independently of DT-001's configuration. A known absent or uninstalled owner makes the field check inapplicable; unknown owner makes it partial. For a PRESENT owner, use exact field lookup with the role grammar above.

Only an independently proven ABSENT field emits `missing-field`. Do not require a known field kind for an absent field. Resolve a child table's parent field, kind, options and child metadata before checking child fields. Missing parent yields only the parent occurrence; a proven non-table operand belongs to DT-007 when the API explicitly requires a table. Invalid child options belong to DT-003 at the authored schema, not a guessed missing child field.

Where child binding is established, `doctype` is the actual canonical child owner, never the parent.

Fixture filter extraction follows actual fixture target, or explicit supported qualifier; bare string fixture has no filters. Embedded analysis applies only to approved JSON units (`eval:` expressions in verified eligible field properties, verified Client Script programs); bind `doc.field`/`doc[constant]` to proven owning DocType or Custom Field/Property Setter context. Unknown owner, computed or shadowed binding is not a guessed field.

No arbitrary JSON strings, Jinja expansion or embedded execution. Map exact use and owning local anchor to root source; unmappable required spans yield partial. Program mode uses normal JS binding, not a blanket `doc` global. There is no embedded DT-007 branch.

### Example context

These are illustrative static-analysis examples, not a complete live ERPNext schema. Assume complete authorized effective metadata, a supported registry version (v16 unless stated otherwise), installed targets unless specified, and verified framework bindings. “Clean” refers only to this rule/branch.

- `Sales Invoice`: `grand_total` (Currency), `customer` (Link to `Customer`), `items` (Table to `Sales Invoice Item`), `status` (Data).
- `Sales Invoice Item`: child DocType with `qty` and `item_code`.
- `Customer`: regular DocType with `customer_name`.
- `inv` is a verified Sales Invoice document. Form, child and embedded references require their stated semantic bindings.

### Examples

```python
frappe.db.get_value("Sales Invoice", "SI-1", "grand_total")  # clean
frappe.db.get_value("Sales Invoice", "SI-1", "grand_totl")   # missing-field
frappe.get_all("Sales Invoice", fields=["bogus", "bogus"])  # two occurrences
frappe.get_all("Sales Invoice", fields=["items.qty"])        # clean child field
frappe.get_all("Sales Invoice", fields=["items.bad"])        # child owner: Sales Invoice Item
frappe.get_all("Sales Invoice", fields=["SUM(idx) as total"]) # unsupported SQL excluded
```

| Example | Result |
|---|---|
| `frappe.get_all("Sales Invoice", fields=["doctype"])` | Missing query field in fixture; runtime exemption not applicable |
| `inv.get("doctype")` with proven Invoice document | Runtime field permitted |
| `inv.extend("items", [{"bad":1}])` | Missing child field `bad` |
| `inv.get("items", {"bad":1})` | Proven child-filter field missing |
| `inv.precision("bad", "items")` | Missing child field |
| `row=inv.append("items",{}); row.db_set("bad",1)` | Returned child owner preserved |
| `inv.get("customer", "default")` | Generic get, not a table requirement |
| `frappe.ui.form.on("Sales Invoice", {refresh(form){form.doc.bad; form.set_value("bad",1);}})` | Two JS field occurrences |
| `frappe.model.set_value(cdt,cdn,"bad",1)` | Missing child field only with proven child binding; otherwise partial |
| Verified field property `"depends_on": "eval:doc.bad"` | Host-mapped expression-reference finding |
| Ordinary JSON string `"eval:doc.bad"` outside eligible unit | Not a candidate |
| `fixtures=[{"dt":"Customer","filters":[["bad","=","X"]]}]` | Fixture-filter finding at `bad`, not `=` or `X` |

Valid document member, known method, ordinary runtime/onload key and arbitrary non-document object must not be flagged as a field. A missing owner does not create DT-002 even if DT-001 is suppressed. A field added by an effective customization becomes present; removing it invalidates that result.

### Source applicability and upstream compatibility

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-DT-002` | `python-reference` | PYTHON | not-test | any | any | - |
| `FR-DT-002` | `javascript-reference` | JAVASCRIPT | not-test | any | any | - |
| `FR-DT-002` | `expression-reference` | EMBEDDED_JS | all | eligible-embedded-unit | any | - |
| `FR-DT-002` | `fixture-filter` | HOOKS | all | hooks-file | any | - |

### Before and After

**Source and rationale:** [Database API - get_value](https://docs.frappe.io/framework/user/en/api/database) specifies the field-name operand; [Sales Invoice schema](https://github.com/frappe/erpnext/blob/develop/erpnext/accounts/doctype/sales_invoice/sales_invoice.json) includes `grand_total`.

**What changes:** `grand_totl` → **`grand_total`** - use the existing Sales Invoice field.

<details>
<summary>View original code</summary>

**Before**

```python
frappe.db.get_value("Sales Invoice", "SI-1", "grand_totl")
```

</details>

**After**

```python
frappe.db.get_value("Sales Invoice", "SI-1", "grand_total")
```

Child-row example (assume `inv` is a bound Sales Invoice):

**Source and rationale:** [Document API - doc.append](https://docs.frappe.io/framework/user/en/api/document) uses a child table field and row mapping; [Sales Invoice schema](https://github.com/frappe/erpnext/blob/develop/erpnext/accounts/doctype/sales_invoice/sales_invoice.json) maps `items` to Sales Invoice Item and [the child schema](https://github.com/frappe/erpnext/blob/develop/erpnext/accounts/doctype/sales_invoice_item/sales_invoice_item.json) declares `qty`. These are row fragments, not sufficient fields for submitting an invoice.

**What changes:** `quantty` → **`qty`** - use the field from the child DocType.

<details>
<summary>View original code</summary>

**Before**

```python
inv.append("items", {"quantty": 1})
```

</details>

**After**

```python
inv.append("items", {"qty": 1})
```

Use the actual Sales Invoice Item field, not a similarly named parent field.

**Source and rationale:** [Form Scripts - frm.set_value](https://docs.frappe.io/framework/user/en/api/form) describes field-change handling and [Customer schema](https://github.com/frappe/erpnext/blob/develop/erpnext/selling/doctype/customer/customer.json) defines `customer_name`. This is a deliberately invoked custom handler, not a recommendation to overwrite a name on refresh or bypass validation.

**What changes:** `customer_nam` → **`customer_name`** - use the verified Customer field; retain the assigned value.

<details>
<summary>View original code</summary>

**Before** - verified form handler.

```javascript
frappe.ui.form.on("Customer", {
    update_display_name(frm) {
        return frm.set_value("customer_nam", "Example Trading");
    }
});
```

</details>

**After**

```javascript
frappe.ui.form.on("Customer", {
    update_display_name(frm) {
        return frm.set_value("customer_name", "Example Trading");
    }
});
```

**Source and rationale:** [DocField](https://docs.frappe.io/framework/user/en/basics/doctypes/docfield) illustrates `depends_on` using `eval: doc.<field>`; [Sales Invoice schema](https://github.com/frappe/erpnext/blob/develop/erpnext/accounts/doctype/sales_invoice/sales_invoice.json) supplies the corrected field. The extension limits which embedded expression roles it can analyze.

**What changes:** `doc.grand_totl` → **`doc.grand_total`** - correct the embedded expression field, not the comparison.

<details>
<summary>View original code</summary>

**Before** - eligible embedded field expression in verified Sales Invoice schema.

```json
{"depends_on": "eval:doc.grand_totl > 0"}
```

</details>

**After**

```json
{"depends_on": "eval:doc.grand_total > 0"}
```

**Source and rationale:** [Hooks - Fixtures](https://docs.frappe.io/framework/user/en/python-api/hooks) defines filter lists and [Customer schema](https://github.com/frappe/erpnext/blob/develop/erpnext/selling/doctype/customer/customer.json) identifies the filter field. Check intended record scope before export.

**What changes:** `custmer_name` → **`customer_name`** - correct the fixture filter field, preserving operator and value.

<details>
<summary>View original code</summary>

**Before** - actual fixture filter in `hooks.py`.

```python
fixtures = [{"dt": "Customer", "filters": [["custmer_name", "=", "Example"]]}]
```

</details>

**After**

```python
fixtures = [{"dt": "Customer", "filters": [["customer_name", "=", "Example"]]}]
```

### Quick actions and suppression

A reviewed field replacement may be offered for an exact missing-field reference with a compatible same-owner choice. No automatic schema creation or field rename. Use [configuration and suppression](../configuration.md) for ordinary policy.

<a id="fr-dt-003"></a>
## Invalid schema link/table/fetch reference (FR-DT-003)

A Link points to a DocType, while a Table must point to a child DocType. A fetch path must identify a real Link and a field on its target.

**Default:** Error · enabled · configurable.

Both `link-table` and `fetch-from` require JSON capability and actual `schema-json` ownership. Recognized sources are verified DocType field arrays, Custom Field records/fixtures/module exports, and supported Property Setter fieldtype/options/fetch_from records whose effective owner/type can be proven.

Use the actual authored member in the current source; obtain effective counterpart facts with correct provenance. A later setter overriding a member does not make its authored relationship invisible, nor justify repeating the older member's finding in another file. Unknown owner or ambiguous duplicate member is incomplete. Ordinary JSON, layout options and unresolved Dynamic Link target are not static Link/Table relationships.

### Link and table algorithm (`link-table`)

For verified Link, Table or Table MultiSelect, test the source options member for usable string, then resolve target. Link only requires target existence (no unsupported normal/child/Single restriction). Table and Table MultiSelect require target `istable=True`; unknown flag is incomplete. No additional multi-select layout validation is implied. DT-003 owns this schema reference; do not also emit DT-001.

| Condition | Diagnostic reason |
|---|---|
| Absent options, empty string or whitespace-only string | `missing-options` |
| Present nonstring options, including null | `invalid-options-type` |
| Usable decoded string and authoritative ABSENT lookup | `missing-target` |
| Usable string and verified NOT_INSTALLED | `target-app-not-installed` |
| Table/Table MultiSelect, PRESENT target with proven `istable=False` | `target-not-child-table` |

Unknown target or conflicting options yields partial, not a wrong-kind finding.

### Fetch algorithm (`fetch-from`)

A missing, null, empty string, or bare `"."` (whitespace-trimmed; an unconfigured placeholder ignored by Frappe's `_get_fetch_from_link_fieldname`, as in core `Form Tour`) is unconfigured and clean. Otherwise require exactly two nonempty identifier tokens `link_field.target_field`, no surrounding whitespace, no extra dots. ASCII fieldname identifier grammar applies; Unicode identifiers are allowed when exact metadata supports them. Resolve local effective field, verify Link and usable options, resolve target, then look up target field in `schema-fetch` role (no runtime exemptions). A Dynamic Link with unresolved target is incomplete.

Broken Link options own the root failure; do not also claim the dependent fetch target missing. Only the first proven cause of a given fetch member is emitted, with independent options findings retained.

No multi-hop or child traversal. An unindexed new Custom Field may supply its local authored facts, but parent/other fields must come from the captured overlay; no temporary parallel schema.

| Condition | Diagnostic reason |
|---|---|
| Present nonstring fetch value, except null | `invalid-fetch-type` |
| Nonempty string violates grammar | `invalid-fetch-syntax` |
| Valid syntax, local field ABSENT | `missing-link-field` |
| Valid syntax, local field proven non-Link | `fetch-source-not-link` |
| Verified Link, valid options, PRESENT target and ABSENT target field | `missing-fetch-target-field` |

### Example context

These are illustrative static-analysis examples, not a complete live ERPNext schema. Assume complete authorized effective metadata, a supported registry version (v16 unless stated otherwise), installed targets unless specified, and verified framework bindings. “Clean” refers only to this rule/branch.

- `Sales Invoice`: `customer` (Link to `Customer`), `items` (Table to `Sales Invoice Item`), `status` (Data).
- `Customer`: regular DocType with `customer_name`.
- `Sales Invoice Item`: child DocType with `qty` and `item_code`.
- Treat JSON fragments as authored members of verified schema records, not arbitrary JSON.

### Examples

| Authored member in verified schema | Result |
|---|---|
| `{"fieldname":"customer","fieldtype":"Link","options":"Customer"}` | Clean |
| `{"fieldname":"customer","fieldtype":"Link","options":"Missing"}` | `missing-target` |
| `{"fieldname":"items","fieldtype":"Table","options":"Customer"}` | `target-not-child-table` |
| `{"fieldname":"items","fieldtype":"Table MultiSelect","options":"Sales Invoice Item"}` | Clean for this rule |
| `{"fieldname":"customer","fieldtype":"Link"}` | `missing-options`, field record subject |
| `"options": "   "` / `"options": null` for Link | `missing-options` / `invalid-options-type` |
| `"fetch_from": "customer.customer_name"` | Clean on Sales Invoice |
| `"fetch_from": "customer.x.y"` | `invalid-fetch-syntax` |
| `"fetch_from": "missing.customer_name"` | `missing-link-field` |
| `"fetch_from": "status.customer_name"` | `fetch-source-not-link` |
| `"fetch_from": "customer.bad"` | `missing-fetch-target-field` if root Link valid |
| `"fetch_from": null`, `""`, or `"."` | Unconfigured |

### Source applicability and upstream compatibility

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-DT-003` | `link-table` | JSON | all | schema-json | any | - |
| `FR-DT-003` | `fetch-from` | JSON | all | schema-json | any | - |

### Before and After

**Source and rationale:** [Child / Table DocType](https://docs.frappe.io/framework/user/en/basics/doctypes/child-doctype) requires the table options to name the child DocType; [Sales Invoice schema](https://github.com/frappe/erpnext/blob/develop/erpnext/accounts/doctype/sales_invoice/sales_invoice.json) actually pairs `items` with Sales Invoice Item.

**What changes:** `Customer` → **`Sales Invoice Item`** in `options` - point the Table field at the intended child DocType.

<details>
<summary>View original code</summary>

**Before** - a table incorrectly targets a regular DocType.

```json
{"fieldname":"items","fieldtype":"Table","options":"Customer"}
```

</details>

**After** - the intended child DocType in the example schema.

```json
{"fieldname":"items","fieldtype":"Table","options":"Sales Invoice Item"}
```

**Source and rationale:** [Updating a field from a linked DocType](https://docs.frappe.io/framework/guides-app-development/updating-a-field-from-a-linked-doctype) describes Fetch From. [Sales Invoice schema](https://github.com/frappe/erpnext/blob/develop/erpnext/accounts/doctype/sales_invoice/sales_invoice.json) contains `customer.customer_name`; [Customer schema](https://github.com/frappe/erpnext/blob/develop/erpnext/selling/doctype/customer/customer.json) defines the target. The two-token static check is an extension scope restriction.

**What changes:** `customer.name.value` → **`customer.customer_name`** - use the verified direct Link fetch path.

<details>
<summary>View original code</summary>

**Before** - invalid multi-hop fetch.

```json
{"fieldname":"customer_label","fieldtype":"Data","fetch_from":"customer.name.value"}
```

</details>

**After**

```json
{"fieldname":"customer_label","fieldtype":"Data","fetch_from":"customer.customer_name"}
```

```mermaid
flowchart LR
    P[Sales Invoice] -->|customer: Link| C[Customer]
    C -->|customer_name| V[Fetch value]
    P -->|items: Table| I[Sales Invoice Item - child]
    I --> Q[qty and item_code]
```

Choose the target based on intended data model, not similarity of names. Strict JSON does not support inline comments.

**Source and rationale:** [Field Types](https://docs.frappe.io/framework/user/en/basics/doctypes/fieldtypes) describes Link fields; [Sales Invoice schema](https://github.com/frappe/erpnext/blob/develop/erpnext/accounts/doctype/sales_invoice/sales_invoice.json) uses `customer` with `options: Customer`. The target must exist in the selected schema.

**What changes:** `Custmer` → **`Customer`** in `options` - refer to the existing Link target.

<details>
<summary>View original code</summary>

**Before** - Link options refer to a missing name.

```json
{"fieldname":"customer","fieldtype":"Link","options":"Custmer"}
```

</details>

**After**

```json
{"fieldname":"customer","fieldtype":"Link","options":"Customer"}
```

### Quick actions and suppression

A reviewed schema-reference replacement is eligible only for `missing-target`, `missing-link-field` or `missing-fetch-target-field` with an existing compatible replacement and verified downstream relationship. Missing/nonstring options and wrong target kind require manual review. Use [configuration and suppression](../configuration.md) for ordinary policy.

<a id="fr-dt-004"></a>
## Incorrect Single DocType read API (FR-DT-004)

**Default:** Warning · enabled · configurable.

**Current behavior:** Retain only proved incompatible API/target/projection combinations under existing reason domains. In verified v15 get_value/get_values supported Single fallback (None/equal-name and missing-table route where applicable) is not an invalid read; exclude those supported shapes from all three branches. Unsupported combinations need actual API/target proof; no assertion that get_all or JS equivalents share Python fallback. Legacy preference is documentation, not a new reason or profile predicate.

### Applicability

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-DT-004` | `single-read-api` | PYTHON | all | any | any | - |
| `FR-DT-004` | `single-read-js` | JAVASCRIPT | all | any | any | - |
| `FR-DT-004` | `structural-single-read` | PYTHON | all | any | any | `frappe-single-value-type-safety` |

### Example context

These are illustrative static-analysis examples, not a complete live ERPNext schema. Assume complete authorized effective metadata, a supported registry version (v16 unless stated otherwise), installed targets unless specified, and verified framework bindings. “Clean” refers only to this rule/branch.

- `System Settings`: Single DocType with illustrative fields `country` and `duration`.
- `Customer`: regular DocType with `customer_name`.
- The supported legacy read examples specifically use verified v15 Python API behavior. The generic v16 example assumption does not establish equivalent Single fallback for another version or language.

### Examples and limits

**Matching case:** Synthetic known unsupported Single-only read of regular DocType with verified contract.

**Nonmatching or legitimate case:** Observed LDAP Settings and Accounts Settings get_value calls; scalar and multi-field supported Single shapes.

**Unknown context:** Unverified version, JS forwarding, filters or cache equivalence => partial or no action.

**Additional verification examples:**

- Verified supported v15 legacy Single scalar and multi-field reads: no DT-004 for supported shape. Ordinary DocType named filter and supported Single read distinguish. No JS fallback assumption, no get_all inference; cache/return semantics mismatch => no single-read action.

### Quick actions and suppression

single-read only if independently proven same result shape, cache behavior, filters, flags, errors and effects; supported reads no finding, therefore no action. No reverse or invented rewrite. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `F:frappe/database/database.py:628-672` - supplied v15 source snapshot.
- `F:frappe/www/login.py:99` - supplied v15 source snapshot.

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [Database API - get_single_value](https://docs.frappe.io/framework/user/en/api/database)
- [upstream correctness rules](https://github.com/frappe/semgrep-rules/blob/develop/rules/frappe_correctness.yml)
- [System Settings controller](https://github.com/frappe/frappe/blob/develop/frappe/core/doctype/system_settings/system_settings.py)
- [Database API](https://docs.frappe.io/framework/user/en/api/database)
- [Customer schema](https://github.com/frappe/erpnext/blob/develop/erpnext/selling/doctype/customer/customer.json)
- [Server Calls - get_value and get_single_value](https://docs.frappe.io/framework/user/en/api/server-calls)

### Suppression example - independent evidence

A supported v15 legacy Single read has no DT-004 finding to suppress. For a *proven incompatible* read with both native and upstream structural support, `nosemgrep: frappe-single-value-type-safety` removes only upstream support. A canonical `frappe-ignore: FR-DT-004` removes both supports at that occurrence. These outcomes require the current source compatibility-04 applicability proof; they do not turn supported legacy reads into errors.

The following example uses a regular `Customer` DocType. Because `frappe.db.set_single_value` is a Single-only write API, passing a regular DocType is reported under **`FR-DT-006`** (write rule, native branch `single-only-write-on-regular`), not `FR-DT-004` (read rule). An upstream `nosemgrep: frappe-set-value-semantics` comment does not suppress the independent native branch.

```python
frappe.db.set_single_value("Customer", "customer_name", "X")  # nosemgrep: frappe-set-value-semantics
```

<a id="fr-dt-005"></a>
## Non-submittable lifecycle hook (FR-DT-005)

**Default:** Warning · enabled · configurable.

**Current behavior:** Retain proven non-submittable effective controller and known submit event; require sole proven applicable controller association, no known alternate submittable association or explicit independent invocation. Unknown effective association => partial. Message submit lifecycle mismatch, not dead code proof.

### Applicability

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-DT-005` | `controller-lifecycle` | PYTHON | all | controller-candidate | any | - |

### Example context

These are illustrative static-analysis examples, not a complete live ERPNext schema. Assume complete authorized effective metadata, a supported registry version (v16 unless stated otherwise), installed targets unless specified, and verified framework bindings. “Clean” refers only to this rule/branch.

- `Draft Settings`: illustrative non-submittable DocType with a sole verified applicable controller.
- `Sales Invoice`: regular, submittable DocType.
- Distinguish a verified submit lifecycle registration from a method with independent invocation or a shared controller.

### Examples and limits

**Matching case:** Synthetic direct owned non-submittable submit handler with verified schema/role.

**Nonmatching or legitimate case:** Submittable Sales Invoice; ordinary User on_update; shared controller with submittable association or known manual use excluded.

**Unknown context:** Unknown mixin, effective site schema or alternate association => partial.

### Quick actions and suppression

Guidance only. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `erpnext-version-15/erpnext/accounts/doctype/sales_invoice/sales_invoice.py` lines 518–526 (SHA-256 `330e873cd1e596aa31e33bbc107f7ab0797ca6020499e8ac3fecb0abf1ca6f33`).
- `erpnext-version-15/erpnext/accounts/doctype/sales_invoice/sales_invoice.json` lines 2191–2197 (SHA-256 `f4b091e9020430f3538ddc1cdfeec6ee9457c6efb42dd12fae5bcbd250e80172`).
- `frappe-version-15/frappe/core/doctype/user/user.py` lines 230–244 (SHA-256 `857f60d0123bb89705bf7306712f5f38639fea09ac70e98c95fe7b5454f1d3cf`).
- `frappe-version-15/frappe/core/doctype/user/user.json` lines 1–16 (SHA-256 `ab643f99f9cb31bf25f06c5db44e04eb3e6595d32182aaa4acdf28292c8b37a2`).
- `frappe-version-15/frappe/model/document.py` lines 1324–1358 (SHA-256 `85c3c263cccbf3f7287e825067bd91591dd83865d89c13c7a223c752e8130140`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [Controller hooks table](https://docs.frappe.io/framework/user/en/basics/doctypes/controllers)

<a id="fr-dt-006"></a>
## Incorrect Single DocType write API (FR-DT-006)

A scalar update to a Single should use the supported Single API when its persistence and return semantics are compatible, and Single-only write APIs (`frappe.db.set_single_value`) must not target regular DocTypes.

**Default:** Error · enabled · configurable. Branches: `structural-single-write` (regular write on Single) and `single-only-write-on-regular` (Single-only write on regular DocType).

### Example context

These are illustrative static-analysis examples, not a complete live ERPNext schema. Assume complete authorized effective metadata, a supported registry version (v16 unless stated otherwise), installed targets unless specified, and verified framework bindings. “Clean” refers only to this rule/branch.

- `System Settings`: illustrative Single DocType with `country` and `duration`. The source-backed administrative example separately uses `deny_multiple_sessions`.
- `Customer`: regular DocType with `customer_name`.
- Scalar, mapping and repeated-expression shapes have different action eligibility.

### Algorithm and examples

Match canonical `frappe.db.set_value($DOCTYPE,None,...)` or equal first/second expressions with actual explicit second argument and verified binding against a proven Single schema (`structural-single-write`), or `frappe.db.set_single_value($REGULAR_DOCTYPE, ...)` against a proven non-Single DocType (`single-only-write-on-regular`). Known compatible targets are clean; unknown schema is partial.

| Call | Result |
|---|---|
| `frappe.db.set_value("System Settings",None,"country","IN")` | `regular-write-on-single`, `none-name` |
| `frappe.db.set_value("System Settings","System Settings","country","IN")` | Same reason, `same-expression` |
| `frappe.db.set_value("System Settings",None,{"country":"IN"})` | Structural finding; no scalar executable rewrite |
| `frappe.db.set_single_value("Customer","customer_name","X")` | `single-only-write-on-regular` (`FR-DT-006`) |
| `frappe.db.set_value("Customer","C-1","customer_name","X")` | Clean for branch |
| `frappe.db.set_single_value("System Settings","country","IN")` | Clean for branch |

### Source applicability and upstream compatibility

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-DT-006` | `structural-single-write` | PYTHON | all | any | any | `frappe-set-value-semantics` |

### Before and After

**Source and rationale:** [Frappe database implementation - set_single_value](https://github.com/frappe/frappe/blob/develop/frappe/database/database.py) explicitly illustrates this field and boolean value on System Settings. The [upstream correctness rules](https://github.com/frappe/semgrep-rules/blob/develop/rules/frappe_correctness.yml) selector `frappe-set-value-semantics` recommends the Single API for this structural pattern. This is a direct database update in a deliberately authorized administrative context, not an instruction to change a live security setting or bypass controller checks.

**What changes:** `set_value` → **`set_single_value`** and remove the `None` record argument, only when the scalar write contract is compatible.

<details>
<summary>View original code</summary>

**Before**

```python
frappe.db.set_value("System Settings", None, "deny_multiple_sessions", True)
```

</details>

**After** - when the scalar write contract is compatible.

```python
frappe.db.set_single_value("System Settings", "deny_multiple_sessions", True)
```

Do not mechanically convert mapping overloads or expressions evaluated more than once.

### Quick actions and suppression

A reviewed `single-write` action may convert compatible scalar writes only. Mapping overloads, unknown flags and repeated side-effectful expressions are not eligible. The upstream selector `frappe-set-value-semantics` suppresses this structural branch, not the native reverse-write finding under FR-DT-004. Use [configuration and suppression](../configuration.md) for ordinary policy.

<a id="fr-dt-007"></a>
## Non-table field used as table (FR-DT-007)

A child-row operation requires a real Table or Table MultiSelect field, not merely an existing field name.

**Default:** Error · enabled · configurable.

| Branch | Capability | Actual explicit table-operation role |
|---|---|---|
| `python-table-operation` | PYTHON | Verified `append`, `extend`, `get_table_field_doctype`, `is_child_table_same`, `precision` parentfield, `update_child_table`, `validate_table_has_rows` |
| `javascript-table-operation` | JAVASCRIPT | Verified form `set_df_property` table argument, optional `set_query` table operand, `clear_table`, `add_child` |

### Example context

These are illustrative static-analysis examples, not a complete live ERPNext schema. Assume complete authorized effective metadata, a supported registry version (v16 unless stated otherwise), installed targets unless specified, and verified framework bindings. “Clean” refers only to this rule/branch.

- `Sales Invoice`: regular, submittable DocType with `customer` (Link), `items` (Table to `Sales Invoice Item`), `grand_total` (Currency) and `status` (Data).
- `Sales Invoice Item`: child DocType with `qty` and `item_code`.
- `inv` and `form` refer to a verified Sales Invoice document and form, respectively.

### Algorithm

Only an actual proven table argument to a registry-supported operation requiring table kind is eligible. Resolve effective owner and literal table operand. A known missing field belongs to DT-002; unknown kind/owner is incomplete; present Table or Table MultiSelect is clean for this concern. PRESENT field with a proven non-table kind emits `not-table-field`. Standard/runtime pseudo-fields are also non-table when the role proves their identity.

Broken options or unknown child target does not make the parent non-table: that is DT-003 at schema source, with dependent child validation incomplete. Generic `get`/`getone` is not an explicit table operation; a function-valued optional `set_query` argument is not a table name.

Use actual receiver binding, not a same-named method of an unrelated object. No embedded DT-007 branch.

| Example (verified Invoice/form binding) | Result |
|---|---|
| `inv.append("customer",{})` | DT-007, actual Link kind |
| `inv.append("name",{})` | DT-007, actual Standard kind |
| `inv.append("missing",{})` | DT-002 only |
| `inv.append("items",{})` | Clean for DT-007 |
| `form.clear_table("customer")` | JS DT-007 |
| `form.add_child("items",{bad:1})` | DT-002 for actual child field, no DT-007 |
| `form.set_query("customer",()=>({}))` | Callback, no table error |
| Table field with known Table kind but unresolved options | No DT-007; independent relationship proof required |

### Source applicability and upstream compatibility

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-DT-007` | `python-table-operation` | PYTHON | all | any | any | - |
| `FR-DT-007` | `javascript-table-operation` | JAVASCRIPT | all | any | any | - |

### Before and After

**Source and rationale:** [Document API - doc.append](https://docs.frappe.io/framework/user/en/api/document) specifies child-table operations; [Sales Invoice schema](https://github.com/frappe/erpnext/blob/develop/erpnext/accounts/doctype/sales_invoice/sales_invoice.json) establishes `customer` as Link and `items` as Table. This row fragment is for an intentional line addition only.

**What changes:** `customer` → **`items`** - append to the Table field, not the Link, when adding a line item.

<details>
<summary>View original code</summary>

**Before** - `customer` is a Link, not a table.

```python
inv.append("customer", {"qty": 1})
```

</details>

**After** - when the intention is to add a line item.

```python
inv.append("items", {"qty": 1})
```

If the intention is to assign the customer, assign the Link value instead. Do not change the field type merely to silence a diagnostic.

**Source and rationale:** [Form Scripts - frm.add_child and frm.refresh_field](https://docs.frappe.io/framework/user/en/api/form) documents adding a child row and refreshing the table field. [Sales Invoice schema](https://github.com/frappe/erpnext/blob/develop/erpnext/accounts/doctype/sales_invoice/sales_invoice.json) confirms the table operand. The sample custom handler adds an illustrative row fragment only when requested; supply mandatory item fields before saving. The clear-table detector contract is retained, but no version-independent clear-table recommendation is made.

**What changes:** `add_child("customer", …)` → **`add_child("items", …)`**; add `frm.refresh_field("items")` to refresh that table. Use only for the stated line-item intent.

<details>
<summary>View original code</summary>

**Before** - a verified Sales Invoice form uses a Link as a table.

```javascript
frappe.ui.form.on("Sales Invoice", {
    add_requested_line(frm) {
        frm.add_child("customer", {qty: 1});
    }
});
```

</details>

**After** - if the explicitly intended operation is to add a line item.

```javascript
frappe.ui.form.on("Sales Invoice", {
    add_requested_line(frm) {
        frm.add_child("items", {qty: 1});
        frm.refresh_field("items");
    }
});
```

The examples isolate the field-kind contract, not a complete invoice-entry routine. Supply the required item data and confirm the intended operation before changing any mutating call.

### Quick actions and suppression

A reviewed replacement may be offered for a compatible same-owner table with usable child schema and compatible downstream row fields. No automatic schema-type change or guessed child owner. Use [configuration and suppression](../configuration.md) for ordinary policy.

<a id="fr-dt-008"></a>
## Non-DB field used in database query (FR-DT-008)

**Default:** Error · enabled · configurable.

Reports runtime-only controller fields and non-DB DocField types (`NON_DB_FIELD_TYPES`: `Section Break`, `Tab Break`, `Column Break`, `Fold`, `HTML`, `Button`, `Heading`, `Table`, `Table MultiSelect`) referenced in SQL/ORM query APIs (`frappe.get_all`, `frappe.get_list`, `frappe.get_value`, `frappe.db.get_all`, `frappe.db.get_list`, `frappe.db.get_value`, `frappe.db.set_value`, `frappe.db.count`, `frappe.db.delete`, `frappe.db.exists`, `frappe.db.get_single_value`, `frappe.db.set_single_value`, `frappe.db.get`, `frappe.db.add_index`, `frappe.db.add_unique`, `frappe.db.bulk_insert`, `frappe.db.drop_columns`, `frappe.db.get_single_dict`).

| Rule ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-DT-008` | `python-non-db-query-field` | PYTHON | not-test | any | any | - |
| `FR-DT-008` | `js-non-db-query-field` | JAVASCRIPT | not-test | any | any | - |

When `FR-DT-008` applies, `FR-DT-002` defers that field so users receive one accurate diagnostic on the exact offending field/key span instead of duplicate findings.

<a id="runtime-field-extraction-logic"></a>
## Runtime field extraction logic

Frappe controllers commonly accept transient attributes in `frappe.get_doc({...})` that do not exist in the DocType JSON schema or SQL table (for example `File.content` and `File.decode` in `frappe/core/doctype/file/file.py`). Rather than hardcoding framework-specific names, the indexer extracts them statically from controller `__init__` methods.

### Extraction pipeline

```mermaid
flowchart TD
    PY["Controller .py (__init__)"] --> EXT["ast_indexer._extract_init_runtime_fields_from_fn<br/>(reused by parso_analyzer)"]
    EXT -->|"ClassSymbol.runtime_fields"| BG["bench_graph._summarize_python_text<br/>→ files.payload_json cls[i]['rf']"]
    BG --> SYM["SymbolRow.meta_json<br/>(pure SQLite queries)"]
    BG --> SM["SchemaMerger.get_effective_doctype<br/>(base + override_doctype_class)"]
    SM --> EFF["EffectiveDocType.runtime_fields<br/>(kept separate from fields)"]
    EFF --> DIAG["FR-DT-002 / FR-DT-008"]
    EFF --> UI["Explorer TreeView (get_data.py)<br/>+ DocType Inspector"]
```

### Strict positive rules and false-positive guards

Because `self.get("...")` inside a controller is itself validated by `FR-DT-002`, naively treating every `self.get("<key>")` as a runtime field would whitelist real typos. Only two high-signal idioms inside `__init__` qualify:

| Pattern inside `__init__` | Extracted? | `source` | Notes |
|---|---|---|---|
| `self.<k> = self.get("<k>", ...)` (incl. `or ...`, `bool(...)`, ternary) | Yes | `init_self_get` | LHS attribute name must match RHS key literal |
| `self.<k> = self.pop("<k>", ...)` | Yes | `init_self_get` | LHS attribute name must match RHS key literal |
| `kwargs.get("<k>", ...)` / `kwargs.pop("<k>", ...)` when `**kwargs` is declared | Yes | `init_kwargs` | Explicit constructor kwarg consumption |
| `self.get("descriptin")` in `validate()` / `on_update()` / other methods | No | - | Prevents self-whitelisting controller typos |
| `self.other = self.get("contnt")` in `__init__` | No | - | Mismatched LHS/RHS identifier |
| `self.x = self.get(key_var)` | No | - | Dynamic key |

### Context-aware validation matrix

- **Dict-doc construction (`is_dict_doc=True`, e.g. `frappe.get_doc({...})`):** accepts `schema_fields | standard_fields | runtime_fields` (and recursively validates nested `Table` / `Table MultiSelect` row dicts against their child DocType schemas).
- **In-memory doc methods (`doc.get`, `doc.set`, `doc.append`, `doc.extend`):** accepts `schema_fields | standard_fields | runtime_fields`; `child_field_targets` are validated against the resolved child DocType schema.
- **SQL/ORM query APIs (`_DB_QUERY_CALLEES`):** accepts only DB-backed schema fields plus standard/child/tree fields (`TREE_DOC_FIELDS` when `is_tree=True`). Runtime-only fields emit `FR-DT-008` (`runtime_only_field`); non-DB fieldtypes emit `FR-DT-008` (`non_db_fieldtype`).

### Per-field spans and UI surfacing

- `FrappeCallSite` records `field_spans`, `filter_field_spans`, and `child_field_spans` so `FR-DT-002` and `FR-DT-008` underline only the offending string literal or dictionary key rather than the entire call expression.
- `EffectiveDocType.runtime_fields` is included in `EditorSchemas.fingerprints` so controller `__init__` edits invalidate cached diagnostics automatically.
- In the Frappe Explorer TreeView (`get_data.py`, `frappeExplorerCore.ts`, `frappeExplorer.ts`) runtime fields appear inline alongside schema fields with the `Runtime · controller __init__` description and `symbol-property` icon; clicking opens the controller file at the extracted line. The DocType Inspector (`codelens_service.py`, `doctype_inspector_html.ts`) displays `Runtime (<source>)` in its Fields tab.
- In semantic highlighting (`semantic_tokens.py`), `eff.runtime_fields` are emitted as `frappeField` tokens inside `allows_dict_doc` calls (such as `frappe.get_doc({...})`), but **not** in SQL/ORM query APIs.

## Suppression and independent detection

All rules inherit [configuration and suppression](../configuration.md); none is mandatory syntax. Inline directives require actual comment tokens at a matching subject/anchor line, not string content. A standalone directive targets the immediately following line (not skipping blanks), an inline directive its own line. Multiline calls anchor at the first call token; hook and fixture references anchor to their actual registration; lifecycle to def/async; embedded units have isolated logical anchors mapped to host.

JSON records have scoped policy suppression only; do not insert a raw JSON comment. Exact locations and policy actions are separate from reported evidence.

See the [FR-DT-004 suppression example](#fr-dt-004) for the distinction between structural and native support.

A bare `nosemgrep` removes upstream-assigned supports only. Only DT-004 structural-single-read and DT-006 structural-single-write have upstream selectors; no other DT branch inherits them. Canonical suppression removes all support in the same finding group, not all occurrences of that ID in a file. Disabling DT-001 does not make unknown owners valid; disabling DT-007 does not make present non-table fields absent.

DT-003 owns authored root schema errors, DT-002 owns absent field uses, DT-007 owns actual wrong-kind table operations; none substitutes for an unavailable prerequisite.

## Quick-action safety

All specific DocType transformations are reviewed edits or confirmed commands; none participates in Fix All. The Before/After examples show intended manual corrections. A quick fix is offered only when the current source and metadata prove it is safe. Shared policy actions are separate from code corrections.

## Further reading

- [Diagnostic reference](../README.md)
- [Configuration and suppression](../configuration.md)
- [Developer guide](../../dev.md) and [registry guide](../../registry.md)

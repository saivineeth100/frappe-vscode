# DocTypes and fields

[User guide](../../index.md) · [All diagnostics](../README.md) · [Settings](../configuration.md) · [Quick fixes](../quick-actions.md)

Read the explanation and example for the diagnostic code in your editor. Examples assume the named APIs and metadata are available in the relevant version.

## On this page

- [FR-DT-001 — Unknown DocType](#fr-dt-001)
- [FR-DT-002 — Unknown field](#fr-dt-002)
- [FR-DT-003 — Invalid field relationship](#fr-dt-003)
- [FR-DT-004 — Incompatible Single DocType read](#fr-dt-004)
- [FR-DT-005 — Submit hook on a non-submittable DocType](#fr-dt-005)
- [FR-DT-006 — Incompatible Single DocType write](#fr-dt-006)
- [FR-DT-007 — Non-table field used as table](#fr-dt-007)
- [FR-DT-008 — Non-DB field used in database query](#fr-dt-008)

<a id="fr-dt-001"></a>
## Unknown DocType (FR-DT-001)

**Severity:** Error · **Default:** On

### Why this appears

Check a DocType name or the app that provides it. A missing reference is reported only when the extension has enough workspace information.

### What to check or change

If `frappe.get_doc("Custmer", name)` refers to Customer, use `frappe.get_doc("Customer", name)`. If the spelling is correct, check the active site and installed apps.

**What changes:** `Custmer` → **`Customer`** — use the actual DocType name.

<details>
<summary>View original code</summary>

**Before**

```python
frappe.get_doc("Custmer", name)
```

</details>

**After (illustrative)**

```python
frappe.get_doc("Customer", name)
```

Further reading: [Document API — get_doc](https://docs.frappe.io/framework/user/en/api/document) · [ERPNext Customer schema](https://github.com/frappe/erpnext/blob/develop/erpnext/selling/doctype/customer/customer.json) · [Bench commands](https://docs.frappe.io/framework/user/en/bench/frappe-commands).

**Quick fixes (when available):** [Replace DocType](../quick-actions.md#replace-doctype), [Install app](../quick-actions.md#install-app). Review before applying.

<a id="fr-dt-002"></a>
## Unknown field (FR-DT-002)

**Severity:** Error · **Default:** On

### Why this appears

Check that a field belongs to the DocType you are using, including fields in nested child tables. Diagnostics highlight the specific field or dictionary key rather than the entire call.

Runtime-only attributes accepted by a DocType controller's `__init__` (such as `content` and `decode` on `File`) are accepted when constructing documents via `frappe.get_doc({...})` and inside in-memory document methods. Using those runtime fields in database queries is reported separately as [FR-DT-008](#fr-dt-008).

### What to check or change

For a Sales Invoice with a `grand_total` field, correct a typo such as `grand_totl`. A field in an invoice item belongs to Sales Invoice Item, not the parent invoice.

Assuming `name` is the intended invoice identifier and `grand_total` exists:

**What changes:** `grand_totl` → **`grand_total`** — correct just the field name to match the Sales Invoice schema.

<details>
<summary>View original code</summary>

**Before**

```python
frappe.db.get_value("Sales Invoice", name, "grand_totl")
```

</details>

**After (illustrative)**

```python
frappe.db.get_value("Sales Invoice", name, "grand_total")
```

Further reading: [Database API — get_value](https://docs.frappe.io/framework/user/en/api/database) · [Sales Invoice schema](https://github.com/frappe/erpnext/blob/develop/erpnext/accounts/doctype/sales_invoice/sales_invoice.json) · [Document API — doc.append](https://docs.frappe.io/framework/user/en/api/document).

**Quick fixes (when available):** [Replace field](../quick-actions.md#replace-field). Review before applying.

<a id="fr-dt-003"></a>
## Invalid field relationship (FR-DT-003)

**Severity:** Error · **Default:** On

### Why this appears

Check Link and Table targets and `fetch_from` references against the available schema. Empty or bare `"."` `fetch_from` placeholders (ignored by Frappe, such as in core `Form Tour`) are treated as unconfigured.

### What to check or change

For a Link field `customer` that points to Customer, `customer.customer_name` is a valid fetch reference if that field exists. Verify the intended target rather than changing an arbitrary string.

Further reading: [Child / Table DocType](https://docs.frappe.io/framework/user/en/basics/doctypes/child-doctype) · [Sales Invoice schema](https://github.com/frappe/erpnext/blob/develop/erpnext/accounts/doctype/sales_invoice/sales_invoice.json) · [Updating a field from a linked DocType](https://docs.frappe.io/framework/guides-app-development/updating-a-field-from-a-linked-doctype).

**Quick fixes (when available):** [Replace schema reference](../quick-actions.md#replace-schema-reference). Review before applying.

<a id="fr-dt-004"></a>
## Incompatible Single DocType read (FR-DT-004)

**Severity:** Warning · **Default:** On

### Why this appears

Check that the read API and the target DocType are compatible for your framework version. This is not a blanket ban on `get_value` for Single DocTypes.

### What to check or change

For v15, supported `get_value` reads of Single settings are legitimate. Use `get_single_value` when it fits the intended scalar read; do not change result shape, cache behavior or filters merely to follow a convention.

Further reading: [Database API — get_single_value](https://docs.frappe.io/framework/user/en/api/database) · [System Settings controller](https://github.com/frappe/frappe/blob/develop/frappe/core/doctype/system_settings/system_settings.py) · [Customer schema](https://github.com/frappe/erpnext/blob/develop/erpnext/selling/doctype/customer/customer.json).

**Quick fixes (when available):** [Single read](../quick-actions.md#single-read). Review before applying.

<a id="fr-dt-005"></a>
## Submit hook on a non-submittable DocType (FR-DT-005)

**Severity:** Warning · **Default:** On

### Why this appears

A controller may declare a submit lifecycle method even though its verified DocType is not submittable. This does not prove that the method is unused.

### What to check or change

If a non-submittable settings DocType declares `on_submit`, check whether the work belongs in another lifecycle event. Do not rename it without checking other calls and registrations.

Further reading: [Controller hooks table](https://docs.frappe.io/framework/user/en/basics/doctypes/controllers).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-dt-006"></a>
## Incompatible Single DocType write (FR-DT-006)

**Severity:** Error · **Default:** On

### Why this appears

Check whether the selected write API supports the target DocType. Version-specific write semantics require care; support for the exact API/version combination must be established.

### What to check or change

If a regular DocType is passed to a Single-only write API, verify the actual record and choose a compatible operation. Do not replace a write automatically when persistence, permissions or effects may change.

Further reading: [Frappe database implementation — set_single_value](https://github.com/frappe/frappe/blob/develop/frappe/database/database.py).

**Quick fixes (when available):** [Single write](../quick-actions.md#single-write). Review before applying.

<a id="fr-dt-007"></a>
## Non-table field used as table (FR-DT-007)

**Severity:** Error · **Default:** On

### Why this appears

A child-row operation needs a field that actually holds a child table.

### What to check or change

Assume Sales Invoice has a Link field `customer` and a Table field `items`. If you intend to append an invoice line, use `inv.append("items", {...})`, not `inv.append("customer", {...})`. Check the child row's fields and intended behavior.

Further reading: [Document API — doc.append](https://docs.frappe.io/framework/user/en/api/document) · [Sales Invoice schema](https://github.com/frappe/erpnext/blob/develop/erpnext/accounts/doctype/sales_invoice/sales_invoice.json) · [Form Scripts — frm.add_child and frm.refresh_field](https://docs.frappe.io/framework/user/en/api/form).

**Quick fixes (when available):** [Replace field](../quick-actions.md#replace-field). Review before applying.

<a id="fr-dt-008"></a>
## Non-DB field used in database query (FR-DT-008)

**Severity:** Error · **Default:** On

### Why this appears

A database/ORM query (`frappe.get_all`, `frappe.get_list`, `frappe.db.get_value`, `frappe.db.set_value`, `filters`, and related APIs) references a field that does not exist as a SQL column on the DocType's table. Two cases trigger this rule:

- **Runtime-only controller field:** initialized transiently in the controller's `__init__` (for example, `content` and `decode` on `File`). Valid in `frappe.get_doc({...})`, not in SQL/ORM queries.
- **Non-DB DocField type:** layout or child-table field types (`Section Break`, `Tab Break`, `Column Break`, `Fold`, `HTML`, `Button`, `Heading`, `Table`, `Table MultiSelect`).

### What to check or change

Remove the non-DB field from the query projection/filter, or fetch the document with `frappe.get_doc(...)` when you need controller-computed attributes or child table rows. For child table columns in `frappe.get_all`, use a dotted reference such as `items.item_code`.

**Before**

```python
frappe.db.get_value("File", name, "content")
```

**After (illustrative)**

```python
frappe.get_doc("File", name).get_content()
```

---

[Back to all diagnostics](../README.md)

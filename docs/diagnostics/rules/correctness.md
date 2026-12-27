# Frappe correctness

[User guide](../../index.md) · [All diagnostics](../README.md) · [Settings](../configuration.md) · [Quick fixes](../quick-actions.md)

Read the explanation and example for the diagnostic code in your editor. Examples assume the named APIs and metadata are available in the relevant version.

## On this page

- [FR-CR-001 — Site-specific state evaluated at import time](#fr-cr-001)
- [FR-CR-002 — Raw cache access review](#fr-cr-002)
- [FR-CR-003 — Child table changed during iteration](#fr-cr-003)
- [FR-CR-004 — Duplicate dictionary key](#fr-cr-004)
- [FR-CR-005 — Global Redis flush](#fr-cr-005)
- [FR-CR-006 — Overwriting a Frappe local proxy](#fr-cr-006)
- [FR-CR-007 — Query ordering compatibility](#fr-cr-007)
- [FR-CR-008 — Global current form review](#fr-cr-008)
- [FR-CR-009 — Debounce lifetime review](#fr-cr-009)
- [FR-CR-010 — Runtime monkey patch review](#fr-cr-010)
- [FR-CR-011 — Cached document mutation](#fr-cr-011)
- [FR-CR-012 — Child table script placement](#fr-cr-012)

<a id="fr-cr-001"></a>
## Site-specific state evaluated at import time (FR-CR-001)

**Severity:** Error · **Default:** On

### Why this appears

A site-bound API evaluated during module or class definition can retain values across requests or sites.

### What to check or change

Read site-specific settings during the relevant request or job instead of storing an evaluated value globally. Preserve legitimate constants and non-site-bound values.

Further reading: [Frappe v15 initialization code](https://github.com/frappe/frappe/blob/version-15/frappe/__init__.py#L164-L245) · [Caching guide](https://docs.frappe.io/framework/user/en/guides/caching) · [v15 System Settings schema](https://github.com/frappe/frappe/blob/version-15/frappe/core/doctype/system_settings/system_settings.json#L124-L129).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-cr-002"></a>
## Raw cache access review (FR-CR-002)

**Severity:** Warning · **Default:** On

### Why this appears

Raw cache operations may bypass site-specific key handling. They can also be intentional and correctly scoped.

### What to check or change

Review raw `get` or `set` on the Frappe cache. A proven intentional raw operation with a properly scoped key is excluded. Use site-aware cache APIs when appropriate; missing `make_key` spelling alone proves nothing.

Further reading: [Caching guide](https://docs.frappe.io/framework/user/en/guides/caching) · [v15 RedisWrapper](https://github.com/frappe/frappe/blob/version-15/frappe/utils/redis_wrapper.py#L25-L100).

**Quick fixes (when available):** [Replace cache method](../quick-actions.md#replace-cache-method). Review before applying.

<a id="fr-cr-003"></a>
## Child table changed during iteration (FR-CR-003)

**Severity:** Error · **Default:** On

### Why this appears

Changing the child collection being iterated can skip rows or extend the loop.

### What to check or change

If removing matching invoice items, collect the intended rows first and then remove them, rather than removing from the same collection while traversing it. Check document mutation semantics.

Further reading: [Python iteration guidance](https://docs.python.org/3/tutorial/controlflow.html#for-statements) · [Frappe v15 BaseDocument.remove](https://github.com/frappe/frappe/blob/version-15/frappe/model/base_document.py#L286-L294).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-cr-004"></a>
## Duplicate dictionary key (FR-CR-004)

**Severity:** Error · **Default:** On

### Why this appears

A repeated key can silently overwrite an earlier value.

### What to check or change

In `{"status": "Draft", "status": "Open"}`, the final key value wins. Determine which value was intended before deleting the other; evaluating the discarded expression may have effects.

Assuming `Open` was the intended value and both values are literals:

**What changes:** Remove the duplicate `"status": "Draft"` entry; retain **`"status": "Open"`** if Open is the intended value.

<details>
<summary>View original code</summary>

**Before**

```python
values = {"status": "Draft", "status": "Open"}
```

</details>

**After (illustrative)**

```python
values = {"status": "Open"}
```

Further reading: [Python dictionary display contract](https://docs.python.org/3/reference/expressions.html#dictionary-displays).

**Quick fixes (when available):** [Remove duplicate key](../quick-actions.md#remove-duplicate-key). Review before applying.

<a id="fr-cr-005"></a>
## Global Redis flush (FR-CR-005)

**Severity:** Error · **Default:** On

### Why this appears

Flushing all Redis databases can remove unrelated application or site data.

### What to check or change

If the intention is to invalidate one known cache key, choose a verified targeted cache operation. Replacing `flushall` with `flushdb` is not automatically safe.

Further reading: [Redis FLUSHALL documentation](https://redis.io/docs/latest/commands/flushall/) · [Caching guide](https://docs.frappe.io/framework/user/en/guides/caching) · [v15 delete_value](https://github.com/frappe/frappe/blob/version-15/frappe/utils/redis_wrapper.py#L125-L142).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-cr-006"></a>
## Overwriting a Frappe local proxy (FR-CR-006)

**Severity:** Error · **Default:** On

### Why this appears

Replacing a shared module proxy can break access to site-local state.

### What to check or change

Review assignments such as `frappe.db = ...`. Use a verified local-state mechanism when genuinely required, or choose narrower application state.

Further reading: [Frappe v15 initialization](https://github.com/frappe/frappe/blob/version-15/frappe/__init__.py#L164-L209).

**Quick fixes (when available):** [Use local proxy](../quick-actions.md#use-local-proxy). Review before applying.

<a id="fr-cr-007"></a>
## Query ordering compatibility (FR-CR-007)

**Severity:** Error · **Default:** On

### Why this appears

Check query-builder argument semantics only when the actual pinned dependency contract is verified.

### What to check or change

An ordering argument may need a keyword such as `order=` depending on the API. The supplied v15 corpus did not establish the exact PyPika dependency contract; do not offer a correction based on spelling alone.

Further reading: [Query Builder guide](https://docs.frappe.io/framework/user/en/api/query-builder) · [v15 builder source](https://github.com/frappe/frappe/blob/version-15/frappe/query_builder/builder.py).

**Quick fixes (when available):** [Keyword orderby](../quick-actions.md#keyword-orderby). Review before applying.

<a id="fr-cr-008"></a>
## Global current form review (FR-CR-008)

**Severity:** Information · **Default:** On

### Why this appears

Using the global `cur_frm` can make form ownership less clear. It is not always incorrect.

### What to check or change

Within a verified form handler, use its local `frm` when it represents the same form. Global uses elsewhere require a context review, not blind replacement.

Further reading: [Form Scripts guide](https://docs.frappe.io/framework/user/en/api/form).

**Quick fixes (when available):** [Replace cur frm](../quick-actions.md#replace-cur-frm). Review before applying.

<a id="fr-cr-009"></a>
## Debounce lifetime review (FR-CR-009)

**Severity:** Information · **Default:** On

### Why this appears

Creating and immediately calling a debounce wrapper may defeat reuse across repeated events. A one-shot delay may be intentional.

### What to check or change

For repeated events, consider reusing an appropriate debounced function. Verify its lifetime and behavior before moving it outside the current function.

Further reading: [Frappe v15 debounce implementation](https://github.com/frappe/frappe/blob/version-15/frappe/public/js/frappe/utils/utils.js#L853-L867).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-cr-010"></a>
## Runtime monkey patch review (FR-CR-010)

**Severity:** Warning · **Default:** On

### Why this appears

Changing an imported object's behavior at runtime can create conflicts or upgrade issues.

### What to check or change

Review assignments to imported framework objects. Prefer supported extension hooks when they meet the requirement; intentional adapters are not automatically invalid.

Further reading: [Hooks guide](https://docs.frappe.io/framework/user/en/python-api/hooks#crud-events) · [Frappe v15 ToDo controller](https://github.com/frappe/frappe/blob/version-15/frappe/desk/doctype/todo/todo.py#L35-L66).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-cr-011"></a>
## Cached document mutation (FR-CR-011)

**Severity:** Warning · **Default:** On

### Why this appears

Changing a cached document can affect other users of that cached object.

### What to check or change

If you intend to modify a document obtained from `get_cached_doc`, consider obtaining the appropriate fresh document instead. Verify cache, permission and persistence behavior.

Further reading: [Document API](https://docs.frappe.io/framework/user/en/api/document#frappeget_cached_doc) · [v15 get_cached_doc](https://github.com/frappe/frappe/blob/version-15/frappe/__init__.py#L1119-L1135) · [v15 RedisWrapper](https://github.com/frappe/frappe/blob/version-15/frappe/utils/redis_wrapper.py#L49-L100).

**Quick fixes (when available):** [Use fresh document](../quick-actions.md#use-fresh-document). Review before applying.

<a id="fr-cr-012"></a>
## Child table script placement (FR-CR-012)

**Severity:** Warning · **Default:** On

### Why this appears

A child-table handler may be placed in a script that is not loaded by the intended parent form.

### What to check or change

Check where the parent form loads scripts for its child rows. Move or register the handler only after verifying the intended parent and asset-loading behavior.

Further reading: [Form Scripts guide, Child Table Events](https://docs.frappe.io/framework/user/en/api/form#child-table-events) · [Sales Invoice schema](https://github.com/frappe/erpnext/blob/version-15/erpnext/accounts/doctype/sales_invoice/sales_invoice.json#L722-L733) · [child schema](https://github.com/frappe/erpnext/blob/version-15/erpnext/accounts/doctype/sales_invoice_item/sales_invoice_item.json#L984-L996).

**Quick fix:** Review manually; settings actions may be available.

---

[Back to all diagnostics](../README.md)

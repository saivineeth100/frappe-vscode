# Coding style

[User guide](../../index.md) · [All diagnostics](../README.md) · [Settings](../configuration.md) · [Quick fixes](../quick-actions.md)

Read the explanation and example for the diagnostic code in your editor. Examples assume the named APIs and metadata are available in the relevant version.

## On this page

- [FR-QL-001 — Single parameter named args](#fr-ql-001)
- [FR-QL-002 — Legacy in_list helper](#fr-ql-002)
- [FR-QL-003 — Redundant get_doc dict construction](#fr-ql-003)
- [FR-QL-004 — Print statement review](#fr-ql-004)
- [FR-QL-005 — Map or filter coding style](#fr-ql-005)
- [FR-QL-006 — Query debug argument review](#fr-ql-006)

<a id="fr-ql-001"></a>
## Single parameter named args (FR-QL-001)

**Severity:** Information · **Default:** Off (opt-in)

### Why this appears

Optional naming convention for a function with one ordinary parameter named `args`. It is not a correctness error.

### What to check or change

Use a descriptive name if helpful, but preserve required framework signatures. `*args` and `**kwargs` are not the same pattern.

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-ql-002"></a>
## Legacy in_list helper (FR-QL-002)

**Severity:** Warning · **Default:** On

### Why this appears

Consider the supported native JavaScript membership method when it has equivalent behavior.

### What to check or change

For a verified array and compatible helper, `items.includes(item)` may replace `in_list(items, item)`. Check the installed API and receiver before making the change.

**Quick fixes (when available):** [Use includes](../quick-actions.md#use-includes). Review before applying.

<a id="fr-ql-003"></a>
## Redundant get_doc dict construction (FR-QL-003)

**Severity:** Information · **Default:** Off (opt-in)

### Why this appears

Optional preference for keyword arguments in a supported `get_doc` construction. Both forms may be valid.

### What to check or change

Compare `frappe.get_doc(dict(doctype="ToDo", description="Task"))` with the supported keyword form. Use the alternative only when the construction behavior is equivalent.

Further reading: [Frappe Document API](https://docs.frappe.io/framework/user/en/api/document) · [v15 document source](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/model/document.py) · [v16 document source](https://raw.githubusercontent.com/frappe/frappe/version-16/frappe/model/document.py).

**Quick fixes (when available):** [Unwrap get doc dict](../quick-actions.md#unwrap-get-doc-dict). Review before applying.

<a id="fr-ql-004"></a>
## Print statement review (FR-QL-004)

**Severity:** Information · **Default:** Off (opt-in)

### Why this appears

Optional review of builtin `print` in DocType source. Debugging and command-line tools may intentionally print.

### What to check or change

If a print is intended for a user or production log, choose appropriate message or logging behavior. Do not assume every print should be removed.

Further reading: [Frappe Logging API](https://docs.frappe.io/framework/user/en/api/logging).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-ql-005"></a>
## Map or filter coding style (FR-QL-005)

**Severity:** Information · **Default:** Off (opt-in)

### Why this appears

Optional team convention favoring comprehensions over builtin `map` or `filter`. Neither style is inherently wrong.

### What to check or change

Choose the clearest form while preserving lazy evaluation, iteration order and side effects. Do not replace an iterator with a list if callers depend on laziness.

Further reading: [Python tutorial on list comprehensions](https://docs.python.org/3/tutorial/datastructures.html#list-comprehensions).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-ql-006"></a>
## Query debug argument review (FR-QL-006)

**Severity:** Information · **Default:** Off (opt-in)

### Why this appears

Optional reminder to check deliberate debugging options on relevant query APIs.

### What to check or change

Review `debug=True` on a verified query call. Keep it when intentional, especially in debug tooling; remove it only when debugging output is not needed.

Further reading: [v15 Frappe API forwarding source](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/__init__.py) · [v15 query implementation](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/model/db_query.py) · [Database API](https://docs.frappe.io/framework/user/en/api/database).

**Quick fixes (when available):** [Remove debug argument](../quick-actions.md#remove-debug-argument). Review before applying.

---

[Back to all diagnostics](../README.md)

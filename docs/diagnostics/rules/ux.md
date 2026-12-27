# User-facing messages

[User guide](../../index.md) · [All diagnostics](../README.md) · [Settings](../configuration.md) · [Quick fixes](../quick-actions.md)

Read the explanation and example for the diagnostic code in your editor. Examples assume the named APIs and metadata are available in the relevant version.

## On this page

- [FR-UX-001 — Untranslated user-facing message](#fr-ux-001)
- [FR-UX-002 — Untranslated custom button label](#fr-ux-002)

<a id="fr-ux-001"></a>
## Untranslated user-facing message (FR-UX-001)

**Severity:** Warning · **Default:** On

### Why this appears

Literal text shown to users should be localizable when it belongs to a supported message role.

### What to check or change

For a Python dialog, `frappe.msgprint(_("Welcome"))` can localize the message when `_` is the verified translator. Keep exception types, titles and formatting roles intact.

**What changes:** `"Welcome"` → **`_("Welcome")`** — translate the message, retaining the same call and assuming `_` is available.

<details>
<summary>View original code</summary>

**Before**

```python
frappe.msgprint("Welcome")
```

</details>

**After (illustrative)**

```python
frappe.msgprint(_("Welcome"))
```

Further reading: [translation guide](https://docs.frappe.io/framework/user/en/translations) · [Python dialog API](https://docs.frappe.io/framework/user/en/api/py-dialog) · [server implementation](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/__init__.py).

**Quick fixes (when available):** [Wrap user message](../quick-actions.md#wrap-user-message). Review before applying.

<a id="fr-ux-002"></a>
## Untranslated custom button label (FR-UX-002)

**Severity:** Warning · **Default:** On

### Why this appears

A literal form button label may need localization.

### What to check or change

For an intended translated button, use `frm.add_custom_button(__("Refresh"), callback)` with the supported translator; keep the callback and button behavior unchanged.

**What changes:** `"Refresh"` → **`__("Refresh")`** — translate only the button label; the callback stays the same.

<details>
<summary>View original code</summary>

**Before**

```javascript
frm.add_custom_button("Refresh", callback);
```

</details>

**After (illustrative)**

```javascript
frm.add_custom_button(__("Refresh"), callback);
```

Further reading: [custom-button guide](https://docs.frappe.io/framework/user/en/guides/app-development/adding-custom-button-to-form) · [v15 form implementation](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/public/js/frappe/form/form.js).

**Quick fixes (when available):** [Wrap user message](../quick-actions.md#wrap-user-message). Review before applying.

---

[Back to all diagnostics](../README.md)

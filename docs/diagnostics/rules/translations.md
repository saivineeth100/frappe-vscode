# Translations

[User guide](../../index.md) · [All diagnostics](../README.md) · [Settings](../configuration.md) · [Quick fixes](../quick-actions.md)

Read the explanation and example for the diagnostic code in your editor. Examples assume the named APIs and metadata are available in the relevant version.

## On this page

- [FR-TR-001 — Empty translation key](#fr-tr-001)
- [FR-TR-002 — Placeholder-only translation key](#fr-tr-002)
- [FR-TR-003 — Boundary whitespace in translation key](#fr-tr-003)
- [FR-TR-004 — Python formatting before translation](#fr-tr-004)
- [FR-TR-005 — JavaScript formatting before translation](#fr-tr-005)
- [FR-TR-006 — Split translation key review](#fr-tr-006)
- [FR-TR-007 — Untranslated field label in translated message](#fr-tr-007)

<a id="fr-tr-001"></a>
## Empty translation key (FR-TR-001)

**Severity:** Information · **Default:** On

### Why this appears

An empty translation key may be redundant; it is not necessarily invalid.

### What to check or change

Review `__("")`. The v15 JavaScript translator has an explicit empty-string path; removing the call in another language may not be equivalent.

**Quick fixes (when available):** [Remove empty translation](../quick-actions.md#remove-empty-translation). Review before applying.

<a id="fr-tr-002"></a>
## Placeholder-only translation key (FR-TR-002)

**Severity:** Information · **Default:** Off (opt-in)

### Why this appears

Optional guidance about translation keys containing placeholders but no meaningful text.

### What to check or change

Review `_("{0}").format(value)` for intent. Catalogue or translation context may make the form legitimate; meaningful sentences are not the same pattern.

**Quick fixes (when available):** [Remove placeholder wrapper](../quick-actions.md#remove-placeholder-wrapper). Review before applying.

<a id="fr-tr-003"></a>
## Boundary whitespace in translation key (FR-TR-003)

**Severity:** Information · **Default:** On

### Why this appears

Leading or trailing spaces in a translation key may be accidental or significant.

### What to check or change

Check whether the spaces in `_(" Welcome ")` are intentional. Moving whitespace changes the key and may change the translated result.

**Quick fixes (when available):** [Extract translation whitespace](../quick-actions.md#extract-translation-whitespace). Review before applying.

<a id="fr-tr-004"></a>
## Python formatting before translation (FR-TR-004)

**Severity:** Warning · **Default:** On

### Why this appears

Translating a value after inserting dynamic content can make lookup and extraction less reliable.

### What to check or change

Translate the stable template first, then insert the value when the version's formatter and catalogue support it: `_("Invoice {0}").format(invoice_no)`.

Assuming `_` is the Frappe translator and `invoice_no` is a string:

**What changes:** Translate **`"Invoice {0}"`** first and apply `.format(invoice_no)` afterward instead of interpolating the f-string.

<details>
<summary>View original code</summary>

**Before**

```python
_(f"Invoice {invoice_no}")
```

</details>

**After (illustrative)**

```python
_("Invoice {0}").format(invoice_no)
```

**Quick fixes (when available):** [Format python after translation](../quick-actions.md#format-python-after-translation). Review before applying.

<a id="fr-tr-005"></a>
## JavaScript formatting before translation (FR-TR-005)

**Severity:** Warning · **Default:** On

### Why this appears

Use a stable translation key instead of interpolating the value before translation.

### What to check or change

For a verified translator and replacement array, use `__("Invoice {0}", [invoiceNo])` instead of a dynamic template string. Preserve escaping and catalogue behavior.

**What changes:** Translate **`"Invoice {0}"`** with `[invoiceNo]` as the replacement array, rather than interpolating the template literal first.

<details>
<summary>View original code</summary>

**Before**

```javascript
__(`Invoice ${invoiceNo}`)
```

</details>

**After (illustrative)**

```javascript
__("Invoice {0}", [invoiceNo])
```

**Quick fixes (when available):** [Format JS after translation](../quick-actions.md#format-js-after-translation). Review before applying.

<a id="fr-tr-006"></a>
## Split translation key review (FR-TR-006)

**Severity:** Information · **Default:** On

### Why this appears

Optional maintainability guidance on fragmented translation expressions, not a blanket extraction failure.

### What to check or change

Prefer a meaningful complete sentence where appropriate. The v15 JavaScript extractor supports static literal concatenation; a split literal can be valid.

**Quick fixes (when available):** [Merge translation literal](../quick-actions.md#merge-translation-literal). Review before applying.

<a id="fr-tr-007"></a>
## Untranslated field label in translated message (FR-TR-007)

**Severity:** Warning · **Default:** On

### Why this appears

A raw, translatable field label inside a translated message may need contextual translation.

### What to check or change

For metadata labels, check the field's actual label and the supported `get_translated_label()` API. It handles context and default labels; blindly wrapping `get_label()` is not equivalent.

**Quick fixes (when available):** [Wrap label translation](../quick-actions.md#wrap-label-translation). Review before applying.

---

[Back to all diagnostics](../README.md)

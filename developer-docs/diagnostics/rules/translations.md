# Translation diagnostics

[Quick actions and reviewed fixes](../quick-actions.md)

All seven rules are configurable; defaults vary by rule and FR-TR-002 is opt-in. The rules check coding patterns; they do not translate messages, validate all locales, or prove runtime equivalence of a proposed edit.

## How translation and formatting interact

```mermaid
flowchart TD
    A[Authored literal message key] --> B[Extract translatable keys]
    B --> C[Language catalogue]
    A --> D[Lookup with language and context]
    C --> D
    D --> E[Translated template or original key]
    F[Runtime values] --> G[Format resolved template]
    E --> G
    G --> H[Displayed message]
```

Examples illustrate documented localization patterns; they are not executed tests or guarantees of catalogue equivalence.

### Verified sources

- [Official Frappe translation guide](https://docs.frappe.io/framework/user/en/translations): Literal strings, Variables, Blocks, No Trailing Spaces and context sections, inspected for extraction and formatting advice.
- [Frappe v15 Python translator, `_`](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/__init__.py): inspected language/context lookup, trimmed lookup key and original-value fallback (source lines 91–125).
- [Frappe v16 JavaScript translator, `frappe._` and `window.__`](https://raw.githubusercontent.com/frappe/frappe/version-16/frappe/public/js/frappe/translate.js): inspected empty/non-string return, context lookup and subsequent replacement formatting (lines 4–24).
- [Frappe v15 metadata label lookup, `Meta.get_label`](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/model/meta.py): inspected stored labels and default label behavior (lines 235–242).
- [Upstream Semgrep translation rules](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/translate.yml): all eight exact selectors and supplied Python/JS annotated fixtures inspected from the supplied archive at this commit; remote pinned file unavailable. The earlier remote v15 JS runtime retrieval was unavailable; the supplied v15 source archive was subsequently inspected in the source compatibility corpus audit. Branch URLs identify release families, not immutable runtime receipts. No executed parity result is claimed.

## Canonical defaults

| Rule ID | Title | Default enabled | Severity | Configurable |
|---|---|---|---|---|
| `FR-TR-001` | Empty translation key | true | info | yes |
| `FR-TR-002` | Placeholder-only translation key | false | info | yes |
| `FR-TR-003` | Boundary whitespace in translation key | true | info | yes |
| `FR-TR-004` | Python formatting before translation | true | warning | yes |
| `FR-TR-005` | JavaScript formatting before translation | true | warning | yes |
| `FR-TR-006` | Split translation keys | true | info | yes |
| `FR-TR-007` | Untranslated label within translated message | true | warning | yes |

## Intrinsic applicability and upstream selectors

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-TR-001` | `empty-python` | PYTHON | all | any | any | `frappe-translation-empty-string` |
| `FR-TR-001` | `empty-js` | JAVASCRIPT | all | any | any | `frappe-translation-empty-string` |
| `FR-TR-001` | `empty-embedded` | EMBEDDED_JS | all | eligible-embedded-unit | any | `frappe-translation-empty-string` |
| `FR-TR-002` | `placeholder-python` | PYTHON | all | any | any | `frappe-translation-variable-only` |
| `FR-TR-002` | `placeholder-js` | JAVASCRIPT | all | any | any | `frappe-translation-variable-only` |
| `FR-TR-002` | `placeholder-embedded` | EMBEDDED_JS | all | eligible-embedded-unit | any | `frappe-translation-variable-only` |
| `FR-TR-003` | `whitespace-python` | PYTHON | all | any | any | `frappe-translation-trailing-spaces` |
| `FR-TR-003` | `whitespace-js` | JAVASCRIPT | all | any | any | `frappe-translation-trailing-spaces` |
| `FR-TR-003` | `whitespace-embedded` | EMBEDDED_JS | all | eligible-embedded-unit | any | `frappe-translation-trailing-spaces` |
| `FR-TR-004` | `native-format` | PYTHON | all | any | any | — |
| `FR-TR-004` | `upstream-format` | PYTHON | all | any | any | `frappe-translation-python-formatting` |
| `FR-TR-005` | `native-template` | JAVASCRIPT | all | any | any | — |
| `FR-TR-005` | `upstream-template` | JAVASCRIPT | all | any | any | `frappe-translation-js-formatting` |
| `FR-TR-005` | `embedded-template` | EMBEDDED_JS | all | eligible-embedded-unit | any | `frappe-translation-js-formatting` |
| `FR-TR-006` | `python-split` | PYTHON | all | any | any | `frappe-translation-python-splitting` |
| `FR-TR-006` | `javascript-split` | JAVASCRIPT | all | any | any | `frappe-translation-js-splitting` |
| `FR-TR-006` | `embedded-split` | EMBEDDED_JS | all | eligible-embedded-unit | any | `frappe-translation-js-splitting` |
| `FR-TR-007` | `label-format` | PYTHON | all | any | any | `frappe-untranslated-label-in-translated-message` |

All branches require the relevant shared translation and source-map facts and a proven lexical translator binding. Unrelated `_` or `__`, shadows and unknown aliases are not proof. No version gate means the branch is selected independent of version, not that every runtime overload is verified. An uncertain required fact produces partial coverage rather than a speculative finding.

## Embedded JavaScript in JSON

Five embedded branches are selected only for verified DocType or Custom Field `depends_on`, `mandatory_depends_on` and `read_only_depends_on` values beginning with exact `eval:`, verified Property Setter values targeting those properties, and a verified Client Script `script` program (including an explicitly identifiable pathless record). General JSON strings, Server Script, Jinja, labels and options are not interpreted as JavaScript. A host document with invalid JSON is not repaired implicitly.

```mermaid
flowchart TD
    A[Strict JSON host] --> B{Verified supported record and property}
    B -->|No| C[Not applicable or unknown coverage]
    B -->|Yes| D[Decode eligible JS unit]
    D --> E[Parse expression or program]
    E --> F[Translation facts]
    F --> G[Five eligible embedded branches]
    G --> H[Map exact spans to raw JSON]
    H --> I[Host diagnostic and coverage]
```

For a concrete Client Script transformation, see [FR-TR-005](#fr-tr-005).

Inner JavaScript edits require exact reversible raw-host mapping, JSON escaping and validation of both the unit and host. Strict JSON does not accept inline comments; a real decoded JS comment may suppress only the matching unit, not siblings or the host. See [configuration](../configuration.md).

<a id="fr-tr-001"></a>
## Empty translation key (FR-TR-001)

**Default:** Information · enabled · configurable.

**Current behavior:** Keep exact empty ordinary key translator shape across existing domains; redundancy not invalid localization. No universal equivalence based on JS fast path for Python.

### Applicability

See the category applicability matrix above.

### Example context

Use a verified Python `_` (from `frappe import _`) or Frappe JavaScript `__` binding. An eligible embedded JavaScript unit uses the same proven translator identity.

### Examples and limits

**Matching case:** Verified empty translation key => info.

**Nonmatching or legitimate case:** Nonempty key or unrelated helper excluded.

**Unknown context:** Unknown catalogue/translator/host map => action withheld.

### Quick actions and suppression

remove-empty-translation requires exact language/catalogue behavior and statement/docstring/directive guard. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/public/js/frappe/translate.js` lines 5–26 (SHA-256 `6c3a6e5beddd59b5c5ba6b6b3a4a4d6725c17282709287a4580762aa256afe7a`).
- `frappe-version-15/frappe/__init__.py` lines 101–141 (SHA-256 `ff23edde8e2addfb58625a51d4fadfb60428037b92ce26302bc3d538ecc1c860`).
- `frappe-version-15/frappe/translate.py` lines 620–665 (SHA-256 `b5c90a65ec15142ecfe3bae17e6716bbbb2b8f272511a6b5d2bf8399133b8327`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [`frappe-translation-empty-string`](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/translate.yml)

<a id="fr-tr-002"></a>
## Placeholder-only translation key (FR-TR-002)

**Default:** Information · disabled (opt-in) · configurable.

**Current behavior:** Optional exact placeholder-only translation key review; meaningful sentence excluded; catalogue/context may make placeholder use valid.

### Applicability

See the category applicability matrix above.

### Example context

Use a verified translator and a literal key consisting only of placeholders. Enable this opt-in rule explicitly; the translator and catalogue behavior still require proof.

### Examples and limits

**Matching case:** Opt-in placeholder-only literal => info.

**Nonmatching or legitimate case:** Meaningful sentence with placeholder excluded.

**Unknown context:** Unknown formatter/catalogue => no action; unknown key partial.

### Quick actions and suppression

remove-placeholder-wrapper only proven whole expression formatting/cooked result and catalogue semantics; no blind removal. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/desk/doctype/event/event.js` lines 77–94 (SHA-256 `c17ccdbbecff206b166d4f471b331b91ae6aff3528be0113dd6a3421ac89b97a`).
- `frappe-version-15/frappe/public/js/frappe/translate.js` lines 5–23 (SHA-256 `6c3a6e5beddd59b5c5ba6b6b3a4a4d6725c17282709287a4580762aa256afe7a`).
- `frappe-version-15/frappe/__init__.py` lines 115–136 (SHA-256 `ff23edde8e2addfb58625a51d4fadfb60428037b92ce26302bc3d538ecc1c860`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [`frappe-translation-variable-only`](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/translate.yml)

<a id="fr-tr-003"></a>
## Boundary whitespace in translation key (FR-TR-003)

**Default:** Information · enabled · configurable.

**Current behavior:** Keep exact decoded boundary-whitespace review; significant spacing may be intended, no blanket translation failure.

### Applicability

See the category applicability matrix above.

### Example context

Use a verified translator with a decoded literal key. Preserve the distinction between authored whitespace and actual cooked whitespace; catalogue equivalence is a separate edit prerequisite.

### Examples and limits

**Matching case:** Verified key with boundary space/tab => info.

**Nonmatching or legitimate case:** No boundary whitespace; real translated prefix is legitimate, may receive info.

**Unknown context:** Unknown decoded key/catalogue => partial or action withheld.

### Quick actions and suppression

extract-translation-whitespace only exact whitespace, locale/cooked value and format contract proven. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/model/document.py` lines 1799–1808 (SHA-256 `85c3c263cccbf3f7287e825067bd91591dd83865d89c13c7a223c752e8130140`).
- `frappe-version-15/frappe/__init__.py` lines 115–136 (SHA-256 `ff23edde8e2addfb58625a51d4fadfb60428037b92ce26302bc3d538ecc1c860`).
- `frappe-version-15/frappe/public/js/frappe/translate.js` lines 5–23 (SHA-256 `6c3a6e5beddd59b5c5ba6b6b3a4a4d6725c17282709287a4580762aa256afe7a`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [`frappe-translation-trailing-spaces`](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/translate.yml)

<a id="fr-tr-004"></a>
## Python formatting before translation (FR-TR-004)

**Default:** Warning · enabled · configurable.

Translate the stable message template first, then substitute values. This makes source extraction and lookup independent of a particular invoice number.

### Example context

Python examples use `from frappe import _`. `invoice_no` is an existing plain string. The Before/After pairs illustrate template-first translation, not guaranteed identical locale/catalogue behavior.

### Before — Python

**What changes:** Translate the static key **`"Invoice {0} is ready"`** first, then call `.format(invoice_no)` on the translated result instead of using an f-string.

<details>
<summary>View original code</summary>

```python
message = _(f"Invoice {invoice_no} is ready")
```

</details>

### After — Python

```python
message = _("Invoice {0} is ready").format(invoice_no)
```

### Before — Python

**What changes:** Replace `%s` with **`{0}`** in the translation key and move substitution to `.format(invoice_no)` after translation.

<details>
<summary>View original code</summary>

```python
message = _("Invoice %s is ready" % invoice_no)
```

</details>

### After — Python

```python
message = _("Invoice {0} is ready").format(invoice_no)
```

### Before — Python

**What changes:** Move **`.format(invoice_no)`** outside `_()` — translate the static key before formatting.

<details>
<summary>View original code</summary>

```python
message = _("Invoice {0} is ready".format(invoice_no))
```

</details>

### After — Python

```python
message = _("Invoice {0} is ready").format(invoice_no)
```

### Before — Python

**What changes:** Pass **`"Invoice {0} is ready"`** directly to `_()` and format afterward instead of translating an already formatted `key`.

<details>
<summary>View original code</summary>

```python
key = "Invoice {0} is ready".format(invoice_no)
message = _(key)
```

</details>

### After — Python

```python
message = _("Invoice {0} is ready").format(invoice_no)
```

**Why this correction is justified:** The official guide prescribes indexed brace placeholders after Python translation; the upstream formatting rule covers percent/format operations and assigned keys. These examples use a plain string invoice number, no custom format behavior, and an intended complete catalogue key. The assigned example is a manual correction for a local single-use value; do not delete or rewrite a shared definition. Review conversion, width/precision, mapping formats, repeated fields and context separately.

**Source rule:** [`frappe-translation-python-formatting`](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/translate.yml). See the verified framework sources above.

**When reported and exclusions:** Native branch: interpolated f-string or proven string percent format, direct or unique reaching origin; verified first key role. Upstream branch: literal percent format or literal-receiver .format (including zero arguments), direct or reaching assignment, exactly one translation argument. Static f-string is not a native match; numeric modulo and unrelated .format are excluded. Unknown origins partial. Native and upstream percent matches coalesce. Highlight the key use; suppress at call start, not earlier assignment.

**Quick action:** `frappe.fix.format-python-after-translation` — reviewed edit only with exact formatting equivalence and preserved evaluation/context. No guessed conversion for arbitrary percent/specifiers, side effects, shared assignments or catalogue collisions. All variants require explicit review; none participates in Fix All.

**Suppression:** use the canonical ID `FR-TR-004` with the documented anchor. Upstream `nosemgrep` selector removes only its allocated support; it cannot remove independent native support. Use scoped policy for strict JSON where no actual inner comment can be safely used. See [suppression guidance](../configuration.md).

<a id="fr-tr-005"></a>
## JavaScript formatting before translation (FR-TR-005)

**Default:** Warning · enabled · configurable.

Use an ordinary quoted key with indexed placeholders and the translator’s replacement array.

### Example context

JavaScript examples use the Frappe-provided `__` binding. `invoiceNo` is an existing plain string. The replacement array and cooked literal must be verified for the installed version.

### Before — JavaScript

**What changes:** Use **`__("Invoice {0} is ready", [invoiceNo])`** instead of interpolating the template literal before translation.

<details>
<summary>View original code</summary>

```javascript
const message = __(`Invoice ${invoiceNo} is ready`);
```

</details>

### After — JavaScript

```javascript
const message = __("Invoice {0} is ready", [invoiceNo]);
```

### Before — JavaScript

**What changes:** Replace the template-literal delimiters with double quotes: **`__("Ready")`**. The static message stays the same.

<details>
<summary>View original code</summary>

```javascript
const message = __(`Ready`);
```

</details>

### After — JavaScript

```javascript
const message = __("Ready");
```

**Why this correction is justified:** The official Variables guidance and v16 JavaScript source establish the replacement-array mechanism: lookup precedes formatting. Use the interpolation correction for a plain string invoice number with verified replacement behavior. Static backticks are an upstream structural coding standard, even without interpolation; ordinary quoting preserves the intended decoded key only if escapes are equivalent. v15 JavaScript source was not accessible in this review; verify the installed version before applying a rewrite.

**Source rule:** [`frappe-translation-js-formatting`](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/translate.yml). See the verified framework sources above.

**When reported and exclusions:** Native standalone JS: direct untagged template with actual substitutions, including extra arguments. Upstream standalone/embedded: exactly one direct untagged template argument, including static backticks. Assigned/tagged templates, ordinary strings and unrelated translator shadows excluded. Escaped interpolation marker is not a substitution. Native branch not selected in JSON. Overlapping standalone matches coalesce. Highlight template; suppress at call start.

**Quick action:** `frappe.fix.format-js-after-translation` — reviewed edit with exact cooked segments, coercion, placeholder mapping, context and replacement-array semantics; unknown Symbol/object/null conversions or extra arguments require review. All variants require explicit review; none participates in Fix All.

**Suppression:** use the canonical ID `FR-TR-005` with the documented anchor. Upstream `nosemgrep` selector removes only its allocated support; it cannot remove independent native support. Use scoped policy for strict JSON where no actual inner comment can be safely used. See [suppression guidance](../configuration.md).

### Before and After — embedded Client Script

**What changes:** Inside the embedded script, replace template interpolation with **`__("Invoice {0} is ready", [frm.doc.name])`**; retain the Client Script context and use only with supported substitution semantics.

<details>
<summary>View original code</summary>

Before (verified Client Script record):

```json
{"doctype":"Client Script","dt":"Sales Invoice","script":"frappe.ui.form.on('Sales Invoice', {refresh(frm) { frappe.show_alert(__(`Invoice ${frm.doc.name} is ready`)); }});"}
```

</details>

After, for a verified plain string name and supported replacement-array semantics:

```json
{"doctype": "Client Script", "dt": "Sales Invoice", "script": "frappe.ui.form.on('Sales Invoice', {refresh(frm) { frappe.show_alert(__(\"Invoice {0} is ready\", [frm.doc.name])); }});"}
```

Inner JavaScript edits require the same exact reversible raw-host mapping and host/unit validation described in [Embedded JavaScript in JSON](#embedded-javascript-in-json).

<a id="fr-tr-006"></a>
## Split translation keys (FR-TR-006)

**Default:** Information · enabled · configurable.

**Current behavior:** Keep exact split-key and split-expression supports as optional maintainability information; v15 JS extractor handles static literal concatenation, so no extraction-failure claim for static split. Distinguish independently translated fragments and supported key from broken extraction; no additional Babel assumptions.

### Applicability

See the category applicability matrix above.

### Example context

Use a verified Python `_` or Frappe JavaScript `__` binding. Distinguish literal concatenation from independently translated fragments. No extraction failure is assumed for supported v15 JavaScript literal concatenation.

### Examples and limits

**Matching case:** Split literal or independent translator fragments => info, not asserted extraction failure.

**Nonmatching or legitimate case:** Single unsplit key excluded; extracted JS static concat is valid, may receive style info.

**Unknown context:** Unknown cooked escape/Babel behavior => partial or withheld action.

**Additional verification examples:**

- Extracted static JS concatenation receives at most info, not extraction failure. Independent translators split-expression no merge action. Literal cooked-value equivalent single translator with unchanged key only eligible subject to catalogue proof; unsupported Python Babel behavior remains partial proof.

### Quick actions and suppression

merge-translation-literal only same cooked key and catalogue proof for single translator; never merge separate translated calls. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/gettext/extractors/javascript.py` lines 163–183 (SHA-256 `bc0c6a95e6d47b461288d87e27abe9803a920c00da019de9037039e46b57051f`).
- `frappe-version-15/frappe/translate.py` lines 620–642 (SHA-256 `b5c90a65ec15142ecfe3bae17e6716bbbb2b8f272511a6b5d2bf8399133b8327`).
- `frappe-version-15/frappe/tests/test_translate.py` lines 264–299 (SHA-256 `4e43f07540737ca6482bf75a132854e9c1d20f78b114a247e2c966de588e0342`).
- `erpnext-version-15/erpnext/assets/doctype/asset_category/asset_category.py` lines 110–116 (SHA-256 `734fc53b28c6743a29e52e98d14e2d8135b6df6be39ac804e3ffd14060550a73`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [`frappe-translation-python-splitting`](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/translate.yml)
- [`frappe-translation-js-splitting`](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/translate.yml)

<a id="fr-tr-007"></a>
## Untranslated label within translated message (FR-TR-007)

**Default:** Warning · enabled · configurable.

**Current behavior:** Only actual resolved metadata get_label in exact translated format role with proven raw translatable effective field label; exclude known default/context-aware already translated label. Unknown/custom label provenance => partial. get_translated_label has context and default handling, not universally equivalent.

### Applicability

See the category applicability matrix above.

### Example context

Use a verified metadata receiver and translated format role. The effective field label must be proven raw and translatable; already translated or default labels are not assumed to require wrapping.

### Examples and limits

**Matching case:** Verified raw field label requiring translation in format => warning.

**Nonmatching or legitimate case:** Known get_translated_label or default/nontranslatable label excluded.

**Unknown context:** Unknown effective metadata, catalogue/context or receiver => partial/no action.

**Additional verification examples:**

- Verified raw metadata field label may report; get_translated_label default/context behavior not equivalent to naive wrapper. Missing/custom/unknown field context not proof. Withhold wrap-label-translation until locale/context equivalence.

### Quick actions and suppression

wrap-label-translation withheld unless exact catalogue/context equivalence proven; context-aware alternative guidance only, no new provider. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/model/meta.py` lines 44–55 (SHA-256 `9178412360f7e20281c67a792a5318a3cc216baad761b32378032e25354604cb`).
- `frappe-version-15/frappe/model/meta.py` lines 251–266 (SHA-256 `9178412360f7e20281c67a792a5318a3cc216baad761b32378032e25354604cb`).
- `frappe-version-15/frappe/email/doctype/email_account/email_account.py` lines 175–179 (SHA-256 `8f51da95133618c72c99b12fabf3895b2f379d229c50cce0e1eac56fc81a5545`).
- `erpnext-version-15/erpnext/manufacturing/doctype/bom/bom.py` lines 1131–1135 (SHA-256 `d25f663ac6f54b4cbe2d7db3dcb4dcf06e866e51ed28d656f91e343c6109b5dc`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [`frappe-untranslated-label-in-translated-message`](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/translate.yml)

## Review and related diagnostics

The public examples do not promise unchanged output in every locale. Verify the actual catalogue, context, supported translation API, value conversion and placeholders; never infer translations for users. Advanced formats, uncertain bindings, unavailable or incomplete source and unrepresentable embedded mappings may prevent an executable action. A clean structural diagnostic is not proof of complete localization. The upstream mixed dynamic JavaScript splitting TODO is not an approved positive case.

See [configuration and suppression](../configuration.md), [security diagnostics](security.md) and [API diagnostics](api.md).

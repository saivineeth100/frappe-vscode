# User-facing message and button diagnostics

[Quick actions and reviewed fixes](../quick-actions.md)

Messages and action labels are part of the application's user interface. Keep the text that a user reads translatable, without translating machine identifiers or changing the behavior of an action.

## Rules in this category

- [FR-UX-001 - Untranslated user-facing message](#fr-ux-001)
- [FR-UX-002 - Untranslated button label](#fr-ux-002)

## Applicability

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-UX-001` | `native-python-message` | PYTHON | all | any | any | - |
| `FR-UX-001` | `upstream-python-message` | PYTHON | all | any | any | `frappe-missing-translate-function-python` |
| `FR-UX-001` | `upstream-js-message` | JAVASCRIPT | all | any | any | `frappe-missing-translate-function-js` |
| `FR-UX-002` | `button-label` | JAVASCRIPT | all | any | any | `frappe-missing-translation-button-text` |

Both rules are enabled, configurable warnings. They apply to standalone source in their respective language, with no additional path, role or version restriction. Verified callable or receiver identity is still required. Embedded JavaScript in JSON is not included in either UX rule; see [translation diagnostics](translations.md) for the independently defined embedded translation checks. Unknown binding or required argument information can produce incomplete coverage, not a proof of correct localization.

<a id="fr-ux-001"></a>
## Untranslated user-facing message (FR-UX-001)

**Default:** Warning · enabled · configurable.

Translate authored message text at the presentation boundary. Frappe's [translation guide](https://docs.frappe.io/framework/user/en/translations) describes literal keys and positional formatting. Its [Python dialog API](https://docs.frappe.io/framework/user/en/api/py-dialog) distinguishes message content, title and exception arguments. The v15 [server implementation](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/__init__.py) defines `msgprint` with `msg` and `title`, and `throw` forwards these to `msgprint` with the exception. These sources support the following original examples; they do not prove the planned detector has been executed.

### Before - raw Python message

**What changes:** Import `_` from Frappe and wrap **`"Invalid reference"`** in `_()`; keep `frappe.throw` unchanged.

<details>
<summary>View original code</summary>

```python
import frappe

frappe.throw("Invalid reference")
```

</details>

### After - translate the literal

```python
import frappe
from frappe import _

frappe.throw(_("Invalid reference"))
```

The same exception operation is retained. The text is a catalogue key; actual translation depends on the user's language and available entries. The official translation guide and upstream `frappe-missing-translate-function-python` support this direct-literal correction.

### Before - explicit message keyword

**What changes:** Import `_` and change the message to **`msg=_("Changes saved")`**, preserving the keyword binding.

<details>
<summary>View original code</summary>

```python
import frappe

frappe.msgprint(msg="Changes saved")
```

</details>

### After - preserve argument binding

```python
import frappe
from frappe import _

frappe.msgprint(msg=_("Changes saved"))
```

The v15 `msgprint` signature and official Python dialog documentation establish this keyword. The native branch covers it where the actual invocation contract verifies the message role; the upstream positional branch alone does not.

### Before - independent untranslated title

**What changes:** `title="Validation failed"` → **`title=_("Validation failed")`** - translate the title independently.

<details>
<summary>View original code</summary>

```python
import frappe
from frappe import _

frappe.throw(_("Invalid reference"), title="Validation failed")
```

</details>

### After - translate the title separately

```python
import frappe
from frappe import _

frappe.throw(_("Invalid reference"), title=_("Validation failed"))
```

Both presentation roles can be localized without changing the exception class. The explicit `title=` pattern is present in the upstream YAML and its Python fixture. The server source confirms title forwarding. A raw body and raw title can each receive their own warning.

### Before - concatenate a sentence from fragments

**What changes:** Translate the complete sentence **`"Reference {0} is invalid"`** and call `.format(reference)` afterward; add the `_` import. Review the original string-expression intent.

<details>
<summary>View original code</summary>

```python
import frappe

# Within a handler where reference is an ordinary string.
frappe.throw("Reference " + reference + " is invalid")
```

</details>

### After - translate the complete sentence before substitution

```python
import frappe
from frappe import _

frappe.throw(_("Reference {0} is invalid").format(reference))
```

The [translation guide, Variables and Blocks](https://docs.frappe.io/framework/user/en/translations) supports a single sentence with positional substitution. Review argument type, evaluation order, escaping and catalogue impact before adapting this example. It is a manual correction for a dynamic expression, not a claim that the extension can safely convert arbitrary concatenations.

### Before - raw JavaScript dialog and alert messages

**What changes:** Wrap **`"Changes saved"`** and **`"Export ready"`** with `__()`; the alert duration remains `5`.

<details>
<summary>View original code</summary>

```javascript
frappe.msgprint("Changes saved");
frappe.show_alert("Export ready", 5);
```

</details>

### After - translate at the call boundary

```javascript
frappe.msgprint(__("Changes saved"));
frappe.show_alert(__("Export ready"), 5);
```

The [JavaScript Dialog API](https://docs.frappe.io/framework/user/en/api/dialog) documents message display and the alert duration. The [v15 message implementation](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/public/js/frappe/ui/messages.js) accepts string messages and converts alerts into a message object. The upstream `frappe-missing-translate-function-js` covers these direct literal forms. Duration and other arguments are unchanged.

### Before - raw JavaScript validation message

**What changes:** `"Choose a reference"` → **`__("Choose a reference")`** - translate the message without changing the throw operation.

<details>
<summary>View original code</summary>

```javascript
frappe.throw("Choose a reference");
```

</details>

### After - preserve the throw operation

```javascript
frappe.throw(__("Choose a reference"));
```

The same v15 implementation forwards the message to the dialog and raises a JavaScript error. Translating the text changes presentation, not the intended control flow; review any code that compares the exception message itself. The translation guide and upstream selector support this correction. Do not replace a throw with an alert to silence the warning.

### Detection boundaries

| Branch | Selected occurrence | Important exclusions |
|---|---|---|
| `native-python-message` | Verified `frappe.throw` or `frappe.msgprint` nonempty raw ordinary string in the message slot; verified first positional or explicit `msg=` | Empty, title, concatenation and assigned or computed expressions |
| `upstream-python-message` | Same two APIs: direct first positional ordinary string (including empty); leading raw literal in a plus tree; explicit raw ordinary `title=` | Keyword message, positional title, f-string, assigned variable, translated leading segment |
| `upstream-js-message` | Verified `frappe.msgprint`, `frappe.throw`, `frappe.show_alert` first ordinary quoted literal; trailing arguments allowed | Object message/title, dynamic text, concatenation, template literal; microtemplate exception for msgprint and throw only |

Stable proven imports and aliases qualify; unrelated or shadowed APIs do not. Python adjacent ordinary literal tokens qualify where the decoded value satisfies the relevant branch. A native nonempty positional message and its upstream match share the same subject, yielding one diagnostic with two supporting records. A title is separate. A leading-literal concatenation has one finding over the complete expression, highlighting the leading raw literal.

A missing or ambiguous binding cannot be inferred from spelling. Explicit title evidence can survive unrelated argument uncertainty if its own binding is valid.

The absence of a warning is not evidence that every message is translated. For example, assigned raw variables and a JS object containing a raw `message` are outside these structural patterns. Follow the official translation guidance when authoring those messages too, but do not expect this rule to diagnose them.

### Microtemplate exceptions

<!-- {% raw %} -->
The original upstream JavaScript rule exempts `msgprint` and `throw` when the decoded literal contains an ordered `{{`, underscore and `}}` on the same line. This is a structural exception, not a test of valid template syntax or successful server rendering. `show_alert` does not have the exception. An alert with the same template-like text may therefore be reported, but it must not be automatically wrapped.
<!-- {% endraw %} -->

Review where rendering occurs and whether the final text is already translated. No template is executed by analysis.

The approved pattern is `\{\{.*\_.*\}\}` with case-insensitive matching and no DOTALL. A multiline delimiter sequence, reversed order or missing underscore is not sufficient for this exception. The same predicate applies to the button rule below. The source for this narrow behavior is the supplied upstream YAML, not a general recommendation to embed templates in dialog messages.

### Message translation flow

```mermaid
flowchart LR
    A[Authored literal sentence] --> B[Extractable translation key]
    B --> C[Lookup in user language]
    C --> D[Localized text or source text]
    D --> E[Substitute positional values]
    E --> F[Message or alert]
    E --> G[Throw with existing exception behavior]
```

The diagram explains the intended literal-key and substitution workflow; not every message has placeholders, and the actual catalogue and runtime must be available.

**Quick action:** `frappe.fix.wrap-user-message` - reviewed edit, no choices, no Fix All. It selects a single proven raw message or title, using a verified translator or a conflict-free authorized Python import. It cannot double-wrap, change unrelated arguments or infer an executable correction from a dynamic concatenation. A static plus expression can qualify only when the full expression is proven equivalent to one literal, with catalogue impact reviewed. Reject microtemplates, recovered/unknown bindings, changed evaluation or unsupported return semantics. Translating an empty message is not an unconditional useful correction; review intent and independent empty-key diagnostics. A JSON-encoded string passed to JS `msgprint` may have nonpresentation semantics (the v15 source parses strings beginning with `{`); review its role and do not blindly wrap it. No claim of universal semantic equivalence.

**Suppression:** anchor at the enclosing API call start, not an arbitrary literal line. `frappe-ignore: FR-UX-001` suppresses the canonical occurrence; `nosemgrep: frappe-missing-translate-function-python` or `nosemgrep: frappe-missing-translate-function-js` suppresses only the corresponding upstream support. The independent native Python support can survive. See [configuration](../configuration.md) for same-line/preceding-line comments and scoped policy.

<a id="fr-ux-002"></a>
## Untranslated button label (FR-UX-002)

**Default:** Warning · enabled · configurable.

Localize the label passed to the form toolbar without changing the callback. The official [custom-button guide](https://docs.frappe.io/framework/user/en/guides/app-development/adding-custom-button-to-form) demonstrates a translated button label inside a `frappe.ui.form.on` refresh handler. The [v15 form implementation](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/public/js/frappe/form/form.js) defines `add_custom_button(label, fn, group)` and passes the same label and callback to the page UI. It also indexes `custom_buttons` by label. These facts support the following reviewed correction, not a promise that all label rewrites are behavior-neutral.

### Before - raw custom-button label

**What changes:** `"Show message"` → **`__("Show message")`** - translate only the custom-button label; keep the callback unchanged.

<details>
<summary>View original code</summary>

```javascript
frappe.ui.form.on("User", {
    refresh(form) {
        form.add_custom_button("Show message", () => {
            frappe.msgprint(__("Profile selected"));
        });
    },
});
```

</details>

### After - translate only the button label

```javascript
frappe.ui.form.on("User", {
    refresh(form) {
        form.add_custom_button(__("Show message"), () => {
            frappe.msgprint(__("Profile selected"));
        });
    },
});
```

This original illustrative handler uses a known form registration and keeps the same callback. The upstream `frappe-missing-translation-button-text` recommends translating the label. The form guide establishes the receiver and API shape; the actual v15 code establishes why label-based removal, lookup and related UI actions must be checked when changing the label. A group argument, if supplied, is not changed by this rule.

The official guide also demonstrates localized group text, but group detection is not allocated here.

### Detection and binding

```mermaid
flowchart TD
    A[add_custom_button call] --> B{Verified Frappe form receiver}
    B -->|Unrelated receiver| C[Outside rule]
    B -->|Unknown| D[Partial coverage]
    B -->|Yes| E{First argument ordinary raw string}
    E -->|No| F[No match for this shape]
    E -->|Yes| G{Same-line microtemplate exception}
    G -->|Yes| F
    G -->|No| H[FR-UX-002 warning]
    H --> I[Independent reviewed action eligibility]
```

The `button-label` branch accepts a proven form-handler parameter of any spelling, or a stable verified alias. A variable named `frm` alone does not establish a form receiver. A proven unrelated object is excluded, while an unresolved plausible form binding yields partial coverage. The first ordinary string label (including empty) is selected; missing, dynamic, translated, object or template-literal labels are not. Trailing group/callback arguments are not analyzed by this branch.

The same exact microtemplate predicate as `msgprint` and `throw` applies. There is no embedded JSON UX branch.

**Quick action:** `frappe.fix.wrap-user-message` - reviewed edit, no choices, no Fix All. It wraps only the selected first argument after proving the form receiver, translator and current exact source. Preserve callback, group and other argument evaluation. If the label participates in application lookup or removal, review those uses and the catalogue effect; no automatic caller or data migration is authorized. Unknown form identity, template-like text, shadowed translation function or uncertain semantics mean guidance only.

**Suppression:** use `frappe-ignore: FR-UX-002` or `nosemgrep: frappe-missing-translation-button-text` at the call-start anchor according to [configuration](../configuration.md). Comments inside strings are not directives.

## Upstream and framework references

- [Frappe translation guide](https://docs.frappe.io/framework/user/en/translations): literal keys, complete phrases and positional substitution.
- [Python dialog API](https://docs.frappe.io/framework/user/en/api/py-dialog) and [JavaScript Dialog API](https://docs.frappe.io/framework/user/en/api/dialog): message/title and alert contracts.
- [v15 server source](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/__init__.py), [v15 client message source](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/public/js/frappe/ui/messages.js) and [v15 form source](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/public/js/frappe/form/form.js): inspected API behavior. These are release-branch observations, not proof of identical semantics in every release.
- [Pinned upstream UX YAML](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/ux.yml), [Python fixture](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/ux.py) and [JavaScript fixture](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/ux.js): actual supplied archive bytes inspected, remote YAML unavailable. All three selectors are warnings without a Semgrep autofix. The 21 annotated UX cases (9 positive, 12 negative) retain their original expectations. The native receiver proof is intentionally stricter than the upstream bare-`frm` pattern; original fixtures are not rewritten. Runtime parity and actual preview rendering remain pending.

## Related documentation

- [Translation diagnostics](translations.md) for placeholder, formatting and split-string standards.
- [Report diagnostics](reports.md) for presentation labels and stable filter values.
- [Configuration and suppression](../configuration.md) for effective policy and comments.
- [Diagnostics index](../README.md) for all categories.

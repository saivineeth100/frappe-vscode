# System diagnostics

[Quick actions and reviewed fixes](../quick-actions.md)

System diagnostics distinguish a confirmed source syntax error from a project-specific advisory about customizing framework code. Neither rule executes application code, inspects Git changes or substitutes for host authorization.

## Rules in this category

- [FR-SYS-001 — Invalid source syntax](#fr-sys-001)
- [FR-SYS-002 — Framework core file advisory](#fr-sys-002)

## Applicability

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-SYS-001` | `python` | PYTHON | all | any | any | — |
| `FR-SYS-001` | `javascript` | JAVASCRIPT | all | any | any | — |
| `FR-SYS-001` | `json` | JSON | all | any | any | — |
| `FR-SYS-001` | `embedded-expression` | EMBEDDED_JS | all | eligible-embedded-unit | any | — |
| `FR-SYS-001` | `patches` | PATCHES | all | any | any | — |
| `FR-SYS-002` | `protected-core` | SUPPORTED | all | core-edit | any | — |

Both rules are native extension diagnostics. Neither has an upstream Semgrep selector. The language grammar sources below justify syntax corrections; Frappe's documented customization mechanisms justify the recommended alternative to editing core source. The specific warning predicate is an extension policy, not a universal Frappe restriction.

<a id="fr-sys-001"></a>
## Invalid source syntax (FR-SYS-001)

**Default:** Error · enabled · mandatory (not configurable).

A syntax error prevents a source region from being interpreted according to its grammar. Report only a trustworthy, confirmed error at an actual source region or verified missing-token insertion boundary. Parser recovery, unsupported grammar, incomplete semantic information and access denial are distinct states; none alone establishes invalid syntax.

### Python — missing statement delimiter

**What changes:** Add **`:`** after `if order_name` — complete the Python statement header.

<details>
<summary>View original code</summary>

**Before** — the compound statement lacks its required colon.

```python
if order_name
    print(order_name)
```

</details>

**After** — restore the statement header delimiter.

```python
if order_name:
    print(order_name)
```

The [Python language reference, compound statements](https://docs.python.org/3/reference/compound_stmts.html) defines the colon and suite in an `if` statement. This correction preserves the intended condition and body; it does not establish that `order_name` exists. [Parso's parser documentation](https://parso.readthedocs.io/en/latest/docs/usage.html) explains recovery and grammar error inspection. The extension requires a supported requested grammar; a recovery node alone is not sufficient. Runtime-compatible CPython syntax confirmation may independently establish a syntax verdict without executing application code.

If CPython accepts a region that Parso cannot represent, the structural analysis may be partial rather than erroneous. No semantic parser fallback or project execution is implied.

### JavaScript — missing closing parenthesis

**What changes:** Add **`)`** after `isReady` — close the JavaScript condition; leave its body unchanged.

<details>
<summary>View original code</summary>

**Before** — the condition is not closed.

```javascript
if (isReady {
    console.log("Ready");
}
```

</details>

**After** — close the condition, retaining the body.

```javascript
if (isReady) {
    console.log("Ready");
}
```

[MDN's missing-parenthesis explanation](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Errors/Missing_parenthesis_after_condition) supports the correction. [Tree-sitter's ERROR and MISSING node documentation](https://tree-sitter.github.io/tree-sitter/using-parsers/queries/1-syntax.html) describes structural recovery evidence. The extension uses confirmed regions from its selected JavaScript grammar, not every possible ECMAScript early error, runtime exception or TypeScript construct. It cannot promise that a syntactically valid program is executable or logically correct.

### Strict JSON — trailing comma

**What changes:** Remove the **trailing comma** after `"Data"` — make the JSON valid.

<details>
<summary>View original code</summary>

**Before** — invalid JSON document.

```json
{"fieldname": "status", "fieldtype": "Data",}
```

</details>

**After** — remove the trailing comma.

```json
{"fieldname": "status", "fieldtype": "Data"}
```

[RFC 8259, sections 2 and 4](https://www.rfc-editor.org/rfc/rfc8259.html#section-4) defines the separators and object grammar; a comma must separate members, not terminate the final member. Strict JSON also rejects comments, unquoted keys, nonfinite numeric literals, invalid escapes and trailing non-whitespace. The example illustrates syntax only, not a complete DocType schema. Duplicate keys are syntactically permitted by the grammar but can cause interoperability problems; duplication itself is not a JSON syntax error. The separate [FR-CR-004](correctness.md#fr-cr-004) rule checks Python dictionary keys, not JSON member duplication.

### Embedded JavaScript — malformed dependency expression

**What changes:** Add **`)`** after `'Closed'` inside the `depends_on` string — close the expression without changing the outer JSON or comparison.

<details>
<summary>View original code</summary>

**Before** — the outer JSON is valid, but the condition is incomplete inside a recognized DocType field.

```json
{
  "doctype": "DocType",
  "name": "Example Order",
  "fields": [
    {"fieldname": "status", "fieldtype": "Data"},
    {"fieldname": "completed_by", "fieldtype": "Link", "options": "User",
     "depends_on": "eval:(doc.status == 'Closed'"}
  ]
}
```

</details>

**After** — close the expression without changing the JSON structure or comparison operator.

```json
{
  "doctype": "DocType",
  "name": "Example Order",
  "fields": [
    {"fieldname": "status", "fieldtype": "Data"},
    {"fieldname": "completed_by", "fieldtype": "Link", "options": "User",
     "depends_on": "eval:(doc.status == 'Closed')"}
  ]
}
```

Frappe's [DocField guide](https://docs.frappe.io/framework/user/en/basics/doctypes/docfield) documents `eval:` dependency conditions. The v15 [form layout implementation](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/public/js/frappe/form/layout.js) (`evaluate_depends_on_value`, lines 703–740 in the inspected source) removes the prefix, evaluates the remainder with document context and handles invalid expressions. The example is original, based on that actual supported property and grammar, not an entire deployable DocType. The extension parses but does not evaluate the expression.

The same structural distinction applies to `mandatory_depends_on` and `read_only_depends_on`, and verified Property Setter records targeting these properties. A verified Client Script record's `script` is a JavaScript program, not a single expression. Extra statements in expression mode are not valid expression shape; program mode must not use that rejection.

Only eligible verified record contexts are parsed. An arbitrary JSON object with a `script` key, generic labels/options, Server Script/Python, Jinja, arbitrary `eval:` strings and `fetch_from` references are not automatically embedded JavaScript. A malformed outer JSON document does not authorize guessed inner evidence. See [FR-DT-003](doctype.md#fr-dt-003) for schema relationships.

```mermaid
flowchart TD
    A[Authorized captured source] --> B{Source domain}
    B -->|Python| C[Requested Python grammar]
    B -->|JavaScript| D[Selected JS grammar]
    B -->|JSON| E[Strict JSON parse]
    E -->|Verified eligible string| F[Decode and map boundaries]
    F --> G[Parse expression or program]
    C --> H{Confirmed real error}
    D --> H
    E -->|Structural error| H
    G --> H
    H -->|Yes| I[Mandatory syntax finding]
    H -->|Unknown or unsupported| J[Explicit incomplete coverage]
    H -->|No| K[No syntax finding for this region]
```

The embedded diagnostic range must map back to actual authored JSON characters, excluding synthetic parser wrappers. A verified insertion point may be zero-width; a missing or unmappable boundary must not be widened, guessed or clamped. Independent trustworthy regions may still be analyzed. No claim is made that recovery permits all subsequent semantic checks.

**Quick actions and suppression:** `review-finding` guidance only. There is no guaranteed syntax rewrite, ordinary suppression, severity override, enable/disable action or Fix All participation. The mandatory rule remains active for eligible authorized input even when ordinary diagnostics are disabled or the applicable policy is invalid. Cancellation, stale results, protected access and I/O outcomes remain service states rather than synthetic syntax findings.

<a id="fr-sys-002"></a>
## Framework core file advisory (FR-SYS-002)

**Default:** Information · disabled (opt-in) · configurable.

**Current behavior:** Keep existing verified framework-core plus qualifying custom app predicate only as optional source-context advisory. Rename displayed message to core source review (not actual modification); no Git/dirty-state dependency introduced.

### Applicability

See the category applicability matrix above.

### Examples and limits

**Matching case:** Opt-in existing verified core+custom-app context produces info.

**Nonmatching or legitimate case:** Read-only core and contributor checkout silent by default; noncore never matches.

**Unknown context:** Unknown owner/catalogue => partial when enabled.

### Quick actions and suppression

Existing ordinary shared policy/review only; no migration or source edits. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/desk/doctype/todo/todo.json` lines 170–191 (SHA-256 `fd043d6d40cf6653f457b1923ad57461a1092dceb2873bfb34820a0352af2aae`).
- `erpnext-version-15/erpnext/hooks.py` lines 1–19 (SHA-256 `2d8c84a27c2575903140e0b15b28616babb5dab6ca80dc315d84d3239a358033`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [v15 ToDo definition](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/desk/doctype/todo/todo.json)
- [Frappe Customize DocTypes guide](https://docs.frappe.io/framework/user/en/basics/doctypes/customize)
- [Export Customizations workflow](https://docs.frappe.io/framework/user/en/guides/app-development/exporting-customizations)
- [Frappe Hooks guide](https://docs.frappe.io/framework/user/en/python-api/hooks)

## References and limitations

The language grammar, parser documentation and version-specific Frappe sources linked beside the examples were inspected for this guide. The approved extension-specific rules have no upstream Semgrep counterparts; the supplied upstream rule archive is not cited as justification for a nonexistent selector. Examples explain the target behavior, not executed parser, editor, framework or migration tests. Exact parser availability, native packaging and Mermaid rendering remain subject to verification.

- [Diagnostics index](../README.md)
- [Configuration and suppression](../configuration.md)
- [Developer guide](../../dev.md)

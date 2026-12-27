# Source syntax and core files

[User guide](../../index.md) · [All diagnostics](../README.md) · [Settings](../configuration.md) · [Quick fixes](../quick-actions.md)

Read the explanation and example for the diagnostic code in your editor. Examples assume the named APIs and metadata are available in the relevant version.

## On this page

- [FR-SYS-001 — Invalid source syntax](#fr-sys-001)
- [FR-SYS-002 — Framework core source review](#fr-sys-002)

<a id="fr-sys-001"></a>
## Invalid source syntax (FR-SYS-001)

**Severity:** Error · **Default:** On (cannot be suppressed while extension diagnostics are enabled)

### Why this appears

A confirmed syntax error prevents the affected source from being interpreted. This check is always on while `frappe-vscode.diagnostics.enabled` is `true`.

### What to check or change

For example, a trailing comma in strict JSON is invalid: remove it if that is the intended object. An unsupported grammar or incomplete metadata is not automatically a syntax error.

**What changes:** Remove the **trailing comma** after `"Example"` — strict JSON does not allow it.

<details>
<summary>View original code</summary>

**Before**

```json
{ "name": "Example", }
```

</details>

**After (illustrative)**

```json
{ "name": "Example" }
```

Further reading: [Python language reference, compound statements](https://docs.python.org/3/reference/compound_stmts.html) · [Parso's parser documentation](https://parso.readthedocs.io/en/latest/docs/usage.html) · [MDN's missing-parenthesis explanation](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Errors/Missing_parenthesis_after_condition).

No automatic syntax correction is planned; review the syntax error and fix the intended code. This check cannot be suppressed.

<a id="fr-sys-002"></a>
## Framework core file advisory (FR-SYS-002)

**Severity:** Information · **Default:** Off (opt-in)

### Why this appears

Optional informational advisory when viewing or editing files inside framework core apps (`frappe`/`erpnext`) in a bench that also contains custom apps. It does not assert that the file has been modified.

### What to check or change

If working in framework code, consider whether an app-level hook would meet your need. Intentional upstream contributions are legitimate; this advisory does not inspect Git changes.

Further reading: [v15 ToDo definition](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/desk/doctype/todo/todo.json) · [Frappe Customize DocTypes guide](https://docs.frappe.io/framework/user/en/basics/doctypes/customize) · [Export Customizations workflow](https://docs.frappe.io/framework/user/en/guides/app-development/exporting-customizations).

**Quick fix:** Review manually; settings actions may be available.

---

[Back to all diagnostics](../README.md)

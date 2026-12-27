# APIs and callable targets

[User guide](../../index.md) · [All diagnostics](../README.md) · [Settings](../configuration.md) · [Quick fixes](../quick-actions.md)

Read the explanation and example for the diagnostic code in your editor. Examples assume the named APIs and metadata are available in the relevant version.

## On this page

- [FR-API-001 — API or hook unavailable in your version](#fr-api-001)
- [FR-API-002 — Deprecated API](#fr-api-002)
- [FR-API-003 — Deprecated keyword argument](#fr-api-003)
- [FR-API-004 — Invalid background job target](#fr-api-004)
- [FR-API-005 — Invalid client request endpoint](#fr-api-005)
- [FR-API-006 — Invalid Python callable target](#fr-api-006)
- [FR-API-007 — Missing required call arguments](#fr-api-007)

<a id="fr-api-001"></a>
## API or hook unavailable in your version (FR-API-001)

**Severity:** Warning · **Default:** On

### Why this appears

A verified framework API or hook is unavailable in the selected version.

### What to check or change

Check the installed version's actual API contract. A missing registry entry alone does not establish unavailability; choose an available equivalent only when behavior is established.

Further reading: [v16 migration guide](https://github.com/frappe/frappe/wiki/Migrating-to-version-16) · [Form Scripts](https://docs.frappe.io/framework/user/en/api/form) · [Hooks — Extend DocType Class](https://docs.frappe.io/framework/user/en/python-api/hooks).

**Quick fixes (when available):** [Replace compatible API](../quick-actions.md#replace-compatible-api), [Replace compatible hook](../quick-actions.md#replace-compatible-hook). Review before applying.

<a id="fr-api-002"></a>
## Deprecated API (FR-API-002)

**Severity:** Warning · **Default:** On

### Why this appears

A known API is deprecated for the selected framework version and conditions.

### What to check or change

Consult that version's migration guidance. A suggested replacement may behave differently and need additional changes.

Further reading: [v16 migration guide](https://github.com/frappe/frappe/wiki/Migrating-to-version-16) · [Form Scripts](https://docs.frappe.io/framework/user/en/api/form).

**Quick fixes (when available):** [Replace compatible API](../quick-actions.md#replace-compatible-api). Review before applying.

<a id="fr-api-003"></a>
## Deprecated keyword argument (FR-API-003)

**Severity:** Warning · **Default:** On

### Why this appears

A specific argument is deprecated under verified conditions, not every use of a familiar name.

### What to check or change

In v15, `job_name` and `job_id` are not universally interchangeable. Check the queue behavior before changing the argument.

Further reading: [Database API](https://docs.frappe.io/framework/user/en/api/database) · [query builder migration guide](https://github.com/frappe/frappe/wiki/query-builder-migration).

**Quick fixes (when available):** [Rename keyword](../quick-actions.md#rename-keyword). Review before applying.

<a id="fr-api-004"></a>
## Invalid background job target (FR-API-004)

**Severity:** Error · **Default:** On

### Why this appears

A background job must point to a usable callable.

### What to check or change

If `frappe.enqueue("my_app.jobs.proces")` should call an existing `process` function, verify and correct the path. Background jobs do not inherently require a whitelist decorator.

Further reading: [Background Jobs](https://docs.frappe.io/framework/user/en/api/background_jobs).

**Quick fixes (when available):** [Replace call target](../quick-actions.md#replace-call-target). Review before applying.

<a id="fr-api-005"></a>
## Invalid client request endpoint (FR-API-005)

**Severity:** Error · **Default:** On

### Why this appears

A client call must point to a usable endpoint and meet its exposure requirements.

### What to check or change

Check the Python function named by `frappe.call({method: "my_app.api.fetch"})`. A nonexistent target and an existing private function are different problems; do not automatically expose the latter.

Further reading: [Server Calls — frappe.call](https://docs.frappe.io/framework/user/en/api/server-calls) · [Frappe AJAX guide](https://docs.frappe.io/framework/user/en/guides/basics/frappe_ajax_call) · [request.js implementation](https://github.com/frappe/frappe/blob/develop/frappe/public/js/frappe/request.js).

**Quick fixes (when available):** [Replace call target](../quick-actions.md#replace-call-target). Review before applying.

<a id="fr-api-006"></a>
## Invalid Python callable target (FR-API-006)

**Severity:** Warning · **Default:** On

### Why this appears

Check the target type and exposure required by the particular Python API that uses it.

### What to check or change

A lookup that retrieves a Python object is not necessarily an invocation. Verify the API's role before changing a target or adding a decorator.

Further reading: [Python frappe.call implementation](https://github.com/frappe/frappe/blob/develop/frappe/__init__.py) · [Server Calls (AJAX)](https://docs.frappe.io/framework/user/en/api/server-calls).

**Quick fixes (when available):** [Replace call target](../quick-actions.md#replace-call-target). Review before applying.

<a id="fr-api-007"></a>
## Missing required call arguments (FR-API-007)

**Severity:** Warning · **Default:** On

### Why this appears

The callable cannot receive a required argument under the verified invocation contract.

### What to check or change

For a function requiring `name`, check whether the caller actually supplies it. In v15, `frappe.call` filters forwarded keyword arguments; direct Python calls do not apply that same filtering.

Further reading: [Background Jobs](https://docs.frappe.io/framework/user/en/api/background_jobs) · [Server Calls — frappe.call](https://docs.frappe.io/framework/user/en/api/server-calls).

**Quick fixes (when available):** [Supply required arguments](../quick-actions.md#supply-required-arguments). Review before applying.

---

[Back to all diagnostics](../README.md)

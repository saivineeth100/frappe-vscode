# Security reviews

[User guide](../../index.md) · [All diagnostics](../README.md) · [Settings](../configuration.md) · [Quick fixes](../quick-actions.md)

Read the explanation and example for the diagnostic code in your editor. Examples assume the named APIs and metadata are available in the relevant version.

## On this page

- [FR-SEC-001 - SQL interpolation review](#fr-sec-001)
- [FR-SEC-002 - Guest-accessible endpoint review](#fr-sec-002)
- [FR-SEC-003 - Broad destructive database operation](#fr-sec-003)
- [FR-SEC-004 - Ignored permission check](#fr-sec-004)
- [FR-SEC-005 - Permission bypass inside endpoint](#fr-sec-005)
- [FR-SEC-006 - Site-wide realtime event review](#fr-sec-006)
- [FR-SEC-007 - Unprotected test endpoint](#fr-sec-007)
- [FR-SEC-008 - Broad All-role permission review](#fr-sec-008)
- [FR-SEC-009 - Session identity switching review](#fr-sec-009)
- [FR-SEC-010 - Filesystem access review](#fr-sec-010)
- [FR-SEC-011 - Exception formatting review](#fr-sec-011)
- [FR-SEC-012 - Dynamic execution review](#fr-sec-012)
- [FR-SEC-013 - Template rendering review](#fr-sec-013)
- [FR-SEC-014 - Endpoint annotation review](#fr-sec-014)
- [FR-SEC-015 - Side effects in safe HTTP endpoint](#fr-sec-015)

<a id="fr-sec-001"></a>
## SQL interpolation review (FR-SEC-001)

**Severity:** Warning · **Default:** On

### Why this appears

Constructing SQL with interpolated values can introduce injection risks. A matching expression alone does not prove exploitable injection.

### What to check or change

Use the SQL API's supported parameter binding for data values where appropriate. Identifiers and SQL fragments require different handling; do not blindly convert every interpolated expression.

Further reading: [Database API](https://docs.frappe.io/framework/user/en/api/database#frappedbsql).

**Quick fixes (when available):** [Parameterize SQL](../quick-actions.md#parameterize-sql). Review before applying.

<a id="fr-sec-002"></a>
## Guest-accessible endpoint review (FR-SEC-002)

**Severity:** Information · **Default:** On

### Why this appears

A guest endpoint is reachable without an authenticated user. That may be intentional.

### What to check or change

Review authorization, input handling, rate limits and side effects for `@frappe.whitelist(allow_guest=True)`. Public endpoints are not inherently vulnerable.

Further reading: [v15 whitelist implementation](https://github.com/frappe/frappe/blob/version-15/frappe/__init__.py) · [v15 rate limiter source](https://github.com/frappe/frappe/blob/version-15/frappe/rate_limiter.py) · [rate-limiting guide](https://docs.frappe.io/framework/deployment/rate-limiting).

**Quick fixes (when available):** [Add rate limiter](../quick-actions.md#add-rate-limiter). Review before applying.

<a id="fr-sec-003"></a>
## Broad destructive database operation (FR-SEC-003)

**Severity:** Warning · **Default:** On

### Why this appears

Deleting without effective filters or truncating a table can remove all records.

### What to check or change

Before calling an unfiltered delete or truncate, confirm the scope, permissions, transaction impact and recovery plan. An intentional maintenance purge still deserves review.

Further reading: [Database API](https://docs.frappe.io/framework/user/en/api/database#frappedbdelete).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-sec-004"></a>
## Ignored permission check (FR-SEC-004)

**Severity:** Error · **Default:** On

### Why this appears

Calling a permission function without acting on its result may fail to enforce the intended permission.

### What to check or change

If a read must be authorized, use a verified check that stops the operation when permission is denied. A boolean-returning call by itself is not enforcement.

Further reading: [ERPNext security guidelines](https://github.com/frappe/erpnext/wiki/Code-Security-Guidelines#apply-permissions-by-default).

**Quick fixes (when available):** [Enforce permission throw](../quick-actions.md#enforce-permission-throw). Review before applying.

<a id="fr-sec-005"></a>
## Permission bypass inside endpoint (FR-SEC-005)

**Severity:** Warning · **Default:** On

### Why this appears

An exposed endpoint that bypasses normal permission checks may need an independent authorization mechanism.

### What to check or change

Review `ignore_permissions=True` in an exposed operation. Confirm whether a deliberate, effective authorization check protects the same action and target; do not remove or add bypass flags mechanically.

Further reading: [Document API](https://docs.frappe.io/framework/user/en/api/document) · [ERPNext security guidelines](https://github.com/frappe/erpnext/wiki/Code-Security-Guidelines#apply-permissions-by-default).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-sec-006"></a>
## Site-wide realtime event review (FR-SEC-006)

**Severity:** Warning · **Default:** On

### Why this appears

A realtime event may be delivered to the whole site. The rule requires evidence of actual site-wide room selection, not merely missing keywords.

### What to check or change

Check the intended audience and the framework's event, room, user, document and task behavior. A call without an explicit room can still have an implicit scope.

Further reading: [v15 realtime implementation](https://github.com/frappe/frappe/blob/version-15/frappe/realtime.py).

**Quick fixes (when available):** [Scope realtime event](../quick-actions.md#scope-realtime-event). Review before applying.

<a id="fr-sec-007"></a>
## Unprotected test endpoint (FR-SEC-007)

**Severity:** Error · **Default:** On

### Why this appears

A test endpoint should not be unintentionally exposed outside its intended test environment.

### What to check or change

Check the actual test-only decorator and availability in your version before exposing a test helper. Do not assume a decorator name is interchangeable across releases.

Further reading: [v15 tests utils file](https://github.com/frappe/frappe/blob/version-15/frappe/tests/utils.py).

**Quick fixes (when available):** [Use test whitelist](../quick-actions.md#use-test-whitelist). Review before applying.

<a id="fr-sec-008"></a>
## Broad All-role permission review (FR-SEC-008)

**Severity:** Warning · **Default:** On

### Why this appears

The `All` role in a verified permission record can grant access more widely than intended. It is not identical to Guest.

### What to check or change

Review who needs the relevant read, write or other permission. The actual effective permissions depend on the site, roles and users.

Further reading: [Users and Permissions guide](https://docs.frappe.io/framework/user/en/basics/users-and-permissions#automatic-roles).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-sec-009"></a>
## Session identity switching review (FR-SEC-009)

**Severity:** Information · **Default:** Opt-in

### Why this appears

Changing the session user affects the identity under which subsequent work runs.

### What to check or change

Review a verified `frappe.set_user` call. Authentication setup or controlled impersonation can be legitimate; check restoration and authorization where relevant.

Further reading: [v15 set_user implementation](https://github.com/frappe/frappe/blob/version-15/frappe/__init__.py).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-sec-010"></a>
## Filesystem access review (FR-SEC-010)

**Severity:** Information · **Default:** Opt-in

### Why this appears

A file operation may deserve review of its path and access boundaries. Opening a file is not itself a vulnerability.

### What to check or change

Check whether an `open` path comes from trusted input and stays within the intended directory. A fixed trusted path can be entirely legitimate.

Further reading: [ERPNext filesystem security guidance](https://github.com/frappe/erpnext/wiki/Code-Security-Guidelines#unauthorized-readwrites-to-file-system).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-sec-011"></a>
## Exception formatting review (FR-SEC-011)

**Severity:** Information · **Default:** On

### Why this appears

Formatting a raw caught exception into a translated message can raise disclosure or formatting concerns.

### What to check or change

Check whether the message is intended for the user and what conversion and disclosure are appropriate. Wrapping an exception with `str()` is not a universal security fix.

**Quick fixes (when available):** [Stringify exception](../quick-actions.md#stringify-exception). Review before applying.

<a id="fr-sec-012"></a>
## Dynamic execution review (FR-SEC-012)

**Severity:** Information · **Default:** On

### Why this appears

Dynamic evaluation and callable dispatch may run code or select targets at runtime. Legitimate framework uses exist.

### What to check or change

Review the origin and authority of input to APIs such as `safe_eval`, `get_attr` and `frappe.call`. An invocation alone does not establish code injection.

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-sec-013"></a>
## Template rendering review (FR-SEC-013)

**Severity:** Information · **Default:** On

### Why this appears

Rendering templates with dynamic input can warrant checking the template source and restrictions.

### What to check or change

Review whether `render_template` receives an intended template path or trusted template content and how input is handled. Rendering a template is not proof of template injection.

Further reading: [v15 render_template](https://github.com/frappe/frappe/blob/version-15/frappe/utils/jinja.py).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-sec-014"></a>
## Endpoint annotation review (FR-SEC-014)

**Severity:** Information · **Default:** Off (opt-in)

### Why this appears

Optional team policy for type annotations on exposed endpoint parameters. Missing annotations are not a vulnerability.

### What to check or change

Annotate parameters with their intended types if the team requires it. Do not guess `str` or change runtime validation just to clear a notice.

Further reading: [ERPNext security guidelines](https://github.com/frappe/erpnext/wiki/Code-Security-Guidelines#check-parameter-types) · [v15 whitelist source](https://github.com/frappe/frappe/blob/version-15/frappe/__init__.py).

**Quick fixes (when available):** [Annotate endpoint parameter](../quick-actions.md#annotate-endpoint-parameter). Review before applying.

<a id="fr-sec-015"></a>
## Side effects in safe HTTP endpoint (FR-SEC-015)

**Severity:** Warning · **Default:** On

### Why this appears

A verified endpoint that permits safe HTTP methods may perform operations that change state.

### What to check or change

If an endpoint commits data or performs other verified side effects, review its intended HTTP methods and callers. Changing supported methods can break clients; use a reviewed migration.

Further reading: [v15 whitelist source](https://github.com/frappe/frappe/blob/version-15/frappe/__init__.py) · [REST API documentation](https://docs.frappe.io/framework/user/en/guides/integration/rest_api).

**Quick fixes (when available):** [Restrict HTTP methods](../quick-actions.md#restrict-http-methods). Review before applying.

---

[Back to all diagnostics](../README.md)

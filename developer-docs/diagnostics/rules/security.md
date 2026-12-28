# Security diagnostics

[Quick actions and reviewed fixes](../quick-actions.md)

[Diagnostics reference](../README.md) · [Configuration and suppression](../configuration.md) · [Transaction diagnostics](transactions.md) · [API diagnostics](api.md) · [Frappe correctness](correctness.md)

These planned checks identify structural review obligations; they do not establish exploitability, attacker control, effective authorization or safety. All rules in this category are configurable; see individual defaults below. Source references were inspected on 13 December 2026; v15 branch URLs are version-specific, not immutable receipts. Exact upstream selectors were checked in the supplied YAML archive at commit `81a6e3d47a328249e8ddf04c586e493dd5553002`; remote pinned links identify the source, not a claim of remote retrieval.

Examples are explanatory adaptations, not executed tests. Unknown bindings or unavailable proof remain partial. Native-only rules are extension policies, not upstream Frappe prohibitions.

```mermaid
flowchart TD
    A[Authorized source] --> B[Shared lexical and semantic facts]
    B --> C{Proven matching shape}
    C -->|Yes| D[Structural security review]
    C -->|Unknown| E[Partial coverage]
    D --> F[Human authorization and runtime review]
    F --> G[Reviewed correction or guidance]
```

<a id="fr-sec-001"></a>
## SQL interpolation risk (FR-SEC-001)

**Default:** Warning · enabled · configurable.

**Current behavior:** Retain exact native/upstream SQL interpolation shapes on resolved SQL API; message structural risk not exploitable injection; distinguish identifier/fragment from value only where proven. Do not infer taint.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `native-sql` | PYTHON | all | any | any | - |
| `upstream-sql` | PYTHON | not-test | any | any | `frappe-sql-format-injection` |

### Examples and limits

**Matching case:** Proven interpolated query with f-string/format shape => review.

**Nonmatching or legitimate case:** Bound values parameterized, unrelated string function excluded; allowlisted identifier construction may receive structural review.

**Unknown context:** Unknown origin/driver/slot => partial or action withheld.

### Quick actions and suppression

parameterize-sql only proven data slots, dialect placeholders and unchanged effects/values; no identifier placeholders. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/commands/utils.py` lines 720–738 (SHA-256 `ac317fec946c752d51bdb543676bfbbe430f54a5aae9bf80a71928a86839224f`).
- `frappe-version-15/frappe/printing/doctype/letter_head/letter_head.py` lines 119–123 (SHA-256 `587edf7ea9461ee41520bf5f5e0b5063611487d5cfe5bee18318abd1cc8eb901`).
- `frappe-version-15/frappe/core/doctype/doctype/doctype.py` lines 668–671 (SHA-256 `ad1a720c02719a9076ab7c80f45623d76a991e716257bcb825fd46379c2b0139`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [`frappe-sql-format-injection` - supplied upstream YAML](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/security/sql.yml)
- [Database API](https://docs.frappe.io/framework/user/en/api/database#frappedbsql)

<a id="fr-sec-002"></a>
## Guest-accessible endpoint (FR-SEC-002)

**Default:** Information · enabled · configurable.

**Current behavior:** Keep guest-exposure and native missing-safeguard supports as exposure review; absence of proven limiter/validation not proof of vulnerable endpoint. Both share one canonical info severity. Actual auth/effects review described, no new vulnerability rule.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `guest-safeguards` | PYTHON | all | any | any | - |
| `guest-exposure` | PYTHON | all | any | any | `guest-whitelisted-method` |

### Examples and limits

**Matching case:** Proven guest endpoint with missing safeguard evidence => info.

**Nonmatching or legitimate case:** Private endpoint excluded; intentional constant public ping may receive info, not vulnerability.

**Unknown context:** Unknown decorator/safeguard => partial; no guessed limiter.

### Quick actions and suppression

add-rate-limiter only native missing-rate evidence, explicitly selected limit/time, version/import/decorator proof; no guest-removal fix. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/__init__.py` lines 2472–2474 (SHA-256 `ff23edde8e2addfb58625a51d4fadfb60428037b92ce26302bc3d538ecc1c860`).
- `frappe-version-15/frappe/website/doctype/help_article/help_article.py` lines 136–141 (SHA-256 `8c47b9ba42b38cacdc0321f4351981b366c2a80711808ca0cbd1d6e752d06416`).
- `frappe-version-15/frappe/__init__.py` lines 834–850 (SHA-256 `ff23edde8e2addfb58625a51d4fadfb60428037b92ce26302bc3d538ecc1c860`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [`guest-whitelisted-method` - supplied upstream YAML](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/security/whitelisted.yml)
- [v15 whitelist implementation](https://github.com/frappe/frappe/blob/version-15/frappe/__init__.py)
- [v15 rate limiter source](https://github.com/frappe/frappe/blob/version-15/frappe/rate_limiter.py)
- [rate-limiting guide](https://docs.frappe.io/framework/deployment/rate-limiting)

<a id="fr-sec-003"></a>
## Unfiltered destructive database operation (FR-SEC-003)

**Default:** Warning · enabled · configurable.

**Current behavior:** Keep exact destructive effect review for resolved delete omitted/None/empty filters or truncate; intentional privileged purge still warning, not bypass claim. Filter truth must be proven.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `unfiltered-delete` | PYTHON | all | any | any | - |

### Examples and limits

**Matching case:** Known empty filter/delete or truncate => warning.

**Nonmatching or legitimate case:** Proven nonempty supported filter excludes broad-delete shape.

**Unknown context:** Unknown filters or receiver => partial.

### Quick actions and suppression

No invented filter/truncate conversion. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/core/doctype/error_log/error_log.py` lines 35–42 (SHA-256 `7aab7acf93e64e5288f9fdd985cefbd1d2e0e3fb5e9bdd933673bb825fb8aa79`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [Database API](https://docs.frappe.io/framework/user/en/api/database#frappedbdelete)

<a id="fr-sec-004"></a>
## Unchecked permission return (FR-SEC-004)

**Default:** Error · enabled · configurable.

A permission check with a discarded Boolean may not enforce access.

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `ignored-permission` | PYTHON | not-test | any | any | `unchecked-frappe-permission-call` |

**Upstream basis:** [`unchecked-frappe-permission-call` - supplied upstream YAML](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/code_quality.yml).

### Before and After

**What changes:** Add **`throw=True`** to `has_permission` only if the intended failure path is an exception; this changes control flow.

<details>
<summary>View original code</summary>

**Before**

```python
frappe.has_permission("ToDo", "read")
```

</details>

**After - conditional on the stated intent**

```python
frappe.has_permission("ToDo", "read", throw=True)
```

The upstream unchecked-permission rule and [ERPNext security guidelines](https://github.com/frappe/erpnext/wiki/Code-Security-Guidelines#apply-permissions-by-default) support enforcing the result. The exact throw=True correction requires verified installed signature and raising behavior; the v15 module search did not locate the implementation directly. For a particular document, use its documented `doc.check_permission("read")` when that is the intended scope.

### Detection and exclusions

Only canonical frappe.has_permission, standalone discarded call with omitted throw; any explicit throw excluded, including False. Consumed results, assignment, return, conditions, comprehensions and asserts excluded; unknown unpack partial. Exclusion is not authorization. Highlight callee; anchor call start.

**Quick action:** `enforce-permission-throw`: reviewed edit with verified raising behavior, intended target and denial path; no caught-and-ignored denial. No Fix All. See [configuration and suppression](../configuration.md); use this canonical ID for policy and its exact upstream selector only for the corresponding upstream evidence.

<a id="fr-sec-005"></a>
## Permission bypass inside endpoint (FR-SEC-005)

**Default:** Warning · enabled · configurable.

Avoid bypassing document permissions from a whitelisted endpoint.

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `permission-bypass` | PYTHON | all | any | any | - |

**Source ownership:** Native extension rule; no upstream selector.

### Before and After

**What changes:** Remove **`ignore_permissions=True`** from `doc.save()` so the normal permission checks apply, when that matches the intended operation.

<details>
<summary>View original code</summary>

**Before**

```python
@frappe.whitelist(methods=["POST"])
def update_todo(name: str, description: str):
    doc = frappe.get_doc("ToDo", name)
    doc.description = description
    doc.save(ignore_permissions=True)
```

</details>

**After - conditional on the stated intent**

```python
@frappe.whitelist(methods=["POST"])
def update_todo(name: str, description: str):
    doc = frappe.get_doc("ToDo", name)
    doc.description = description
    doc.save()
```

The [Document API](https://docs.frappe.io/framework/user/en/api/document) and [ERPNext security guidelines](https://github.com/frappe/erpnext/wiki/Code-Security-Guidelines#apply-permissions-by-default) describe normal save permission enforcement. This alternative is for a normal user-owned write; application-specific field restrictions and business validation still need review. A legitimate privileged workflow needs an independently designed authorization boundary.

### Detection and exclusions

Proven whitelisted owner, direct call with actual supported permission-bypass role and explicit true ignore_permissions. A verified rejecting guard for same target and operation must dominate all reaching paths; stale, caught, wrong-target or ignored checks do not qualify. Unknown guard can coexist with structural review and partial coverage. Flag bypass argument; anchor call start.

**Quick action:** Guidance only; no automatic removal of bypass or insertion of guessed permission check. No Fix All. See [configuration and suppression](../configuration.md); use this canonical ID for policy and its exact upstream selector only for the corresponding upstream evidence.

```mermaid
flowchart TD
    R[Authenticated request] --> P[Verify target and required permission]
    P -->|Denied| D[Reject operation]
    P -->|Allowed| W[Normal document write]
    W --> V[Framework validation]
```
The normal write path is preferred for an ordinary user operation. A privileged workflow requires a distinct reviewed authorization design.

<a id="fr-sec-006"></a>
## Unscoped realtime event (FR-SEC-006)

**Default:** Warning · enabled · configurable.

**Current behavior:** For known v15 bind actual publish_realtime arguments, default message/event, task fallback and event-specific overrides, then actual room selection. Report only proved site-room delivery, not missing scope keyword. Explicit falsy scope or doctype alone can still broadcast; unknown task context or dynamic message/room/audience => partial. Scope proof may be unavailable under existing facts; never execute room functions.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `realtime-scope` | PYTHON | all | any | any | `frappe-realtime-pick-room` |

### Examples and limits

**Matching case:** Known non-task ordinary event, no effective room/user/doc pair => site fallback.

**Nonmatching or legitimate case:** Proven msgprint current-user, list_update doctype room, docinfo_update document room, task progress scope.

**Unknown context:** Unknown task context, dynamically derived scope or other-version contract => partial.

**Additional verification examples:**

- Proven task absent + no room/user/doc pair = effective-site-scope; explicit room=None still falls through. Known list_update/docinfo_update/msgprint or task room negative. Explicit room overriding implicit audience respected except actual special event override. Unknown task fallback => partial. Old reasons rejected by candidate schema; one specific selector and all shared selectors exact new reason. No scope-realtime-event without equivalent authorized audience/timing proof.
- Reject old schema/reason, wrong effective_audience, absent scope with names, explicit scope missing names, duplicate or out-of-order names; no publication on malformed producer record. Revalidate exact surviving evidence and candidate context before plan/apply.

### Quick actions and suppression

scope-realtime-event retains reviewed scope selection only for new effective-site-scope reason and full verified before/after audience/effect proof; no guessed user, document or room. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `F:frappe/realtime.py:45-77` - supplied v15 source snapshot.

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [`frappe-realtime-pick-room` - supplied upstream YAML](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/frappe_correctness.yml)
- [v15 realtime implementation](https://github.com/frappe/frappe/blob/version-15/frappe/realtime.py)

<a id="fr-sec-007"></a>
## Unprotected test endpoint (FR-SEC-007)

**Default:** Error · enabled · configurable.

Keep test-only endpoints inaccessible in normal operation.

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `test-whitelist` | PYTHON | test-or-helper | any | any | `frappe-test-whitelist-missing-protection` |

**Upstream basis:** [`frappe-test-whitelist-missing-protection` - supplied upstream YAML](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/frappe_correctness.yml).

### Before and review

**Before**

```python
# In test_api.py
@frappe.whitelist()
def test_endpoint():
    return "test"
```

**After - manual review required; no universal replacement.**

The upstream test-whitelist rule recommends its test-only decorator. Verify the actual installed `whitelist_for_tests` helper, import, supported arguments and test-mode guard before replacing. The retrieved [v15 tests utils file](https://github.com/frappe/frappe/blob/version-15/frappe/tests/utils.py) did not establish the helper body, so no unconditional import or code replacement is offered. If no HTTP access is required, use a non-whitelisted test helper instead; review the test callers.

### Detection and exclusions

Proven whitelist call decorator in test_*.py or exact frappe/tests/ui_test_helpers.py; verified test-only protection excludes, unrelated same-name does not, unknown protection partial. Highlight/anchor selected decorator.

**Quick action:** `use-test-whitelist`: reviewed only with verified equivalent runtime helper and arguments, import and decorator order. No Fix All. See [configuration and suppression](../configuration.md); use this canonical ID for policy and its exact upstream selector only for the corresponding upstream evidence.

<a id="fr-sec-008"></a>
## Broad role permission (FR-SEC-008)

**Default:** Warning · enabled · configurable.

**Current behavior:** Retain broad All role review only in verified permission record roles with known capability; exclude unrelated JSON role/member. Distinguish All from Guest; no claim effective ACL without site/user evidence.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `role-all` | JSON | all | any | any | `relaxed-permissions` |

### Examples and limits

**Matching case:** Actual permission record role All => review.

**Nonmatching or legitimate case:** Unrelated JSON role All or Guest (not this predicate) excluded.

**Unknown context:** Unknown record role/capability => partial.

### Quick actions and suppression

No automatic role changes. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/permissions.py` lines 30–37 (SHA-256 `efe6de57546d7c59a4c2ebe44fde123bdcdbfd83bbd7ec4bb889c562ecedc73a`).
- `frappe-version-15/frappe/permissions.py` lines 510–536 (SHA-256 `efe6de57546d7c59a4c2ebe44fde123bdcdbfd83bbd7ec4bb889c562ecedc73a`).
- `frappe-version-15/frappe/desk/doctype/todo/todo.json` lines 170–191 (SHA-256 `fd043d6d40cf6653f457b1923ad57461a1092dceb2873bfb34820a0352af2aae`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [`relaxed-permissions` - supplied upstream YAML](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/security/authorization.yml)
- [Users and Permissions guide](https://docs.frappe.io/framework/user/en/basics/users-and-permissions#automatic-roles)

<a id="fr-sec-009"></a>
## Session user switching (FR-SEC-009)

**Default:** Information · opt-in (disabled by default) · configurable.

**Current behavior:** Keep resolved set_user identity-switch review; actual authentication setup or restored impersonation may be legitimate. No automatic escalation based on call spelling.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `set-user` | PYTHON | not-test | any | any | `frappe-setuser` |

### Examples and limits

**Matching case:** Resolved user-switch call => info.

**Nonmatching or legitimate case:** Unrelated helper excluded; legitimate auth use still informational review.

**Unknown context:** Unknown binding => partial; untrusted identity flow not certified.

### Quick actions and suppression

Guidance only. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/auth.py` lines 673–685 (SHA-256 `40f05e9fc1d726057a342d9beca7fc9281bd95b802b3a35a70c72920eea20340`).
- `frappe-version-15/frappe/auth.py` lines 725–740 (SHA-256 `40f05e9fc1d726057a342d9beca7fc9281bd95b802b3a35a70c72920eea20340`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [`frappe-setuser` - supplied upstream YAML](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/security/authorization.yml)
- [v15 set_user implementation](https://github.com/frappe/frappe/blob/version-15/frappe/__init__.py)

<a id="fr-sec-010"></a>
## Filesystem access review (FR-SEC-010)

**Default:** Information · opt-in (disabled by default) · configurable.

**Current behavior:** Keep actual builtin open structural filesystem review with existing exclusions; fixed trusted path may be legitimate. No traversal claim without origin/containment proof; no new taint engine.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `file-access` | PYTHON | not-test | any | any | `frappe-security-file-traversal` |

### Examples and limits

**Matching case:** Verified builtin open with user-dependent path => review.

**Nonmatching or legitimate case:** Shadowed open excluded; trusted fixed path may receive info.

**Unknown context:** Unknown builtin binding => partial; containment/exploitability not inferred.

### Quick actions and suppression

No guessed path rewrite. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/core/doctype/data_import/importer.py` lines 374–385 (SHA-256 `1df8d8c9d9ab9f507b22c121ebbd70c955fb788185213a0b81c6601497cb47e0`).
- `frappe-version-15/frappe/client.py` lines 413–424 (SHA-256 `60ea6683bbdf1ae9a9e1c6a8c6c3eaf4b68c8717dcc187e7caeff9b34a0b1cdb`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [`frappe-security-file-traversal` - supplied upstream YAML](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/security/filesystem.yml)
- [ERPNext filesystem security guidance](https://github.com/frappe/erpnext/wiki/Code-Security-Guidelines#unauthorized-readwrites-to-file-system)

<a id="fr-sec-011"></a>
## Exception format string injection (FR-SEC-011)

**Default:** Information · enabled · configurable.

**Current behavior:** Keep exact handler-bound raw exception formatting support as review; distinguish conversion behavior and disclosure/format access, no injection claim. One severity per rule.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `exception-format` | PYTHON | not-test | any | any | `frappe-format-string-injection` |

### Examples and limits

**Matching case:** Exact raw caught exception passed to translated format => info.

**Nonmatching or legitimate case:** Already stringified or unrelated variable excluded.

**Unknown context:** Unknown binding/format behavior => partial/no action.

### Quick actions and suppression

stringify-exception only exact equivalent builtin conversion, no sanitization claim. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/integrations/doctype/google_drive/google_drive.py` lines 115–122 (SHA-256 `7d5ccad267680ba8cff0f34e9b440657bd317dd961c60610aaec2178112a5244`).
- `frappe-version-15/frappe/automation/doctype/assignment_rule/assignment_rule.py` lines 203–212 (SHA-256 `4dab1a3ef1b925ad9e27a071ff78cb76cf14dcdcd0c9d27e55160ba6766ba61a`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [`frappe-format-string-injection` - supplied upstream YAML](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/security/format_string_injection.yml)

<a id="fr-sec-012"></a>
## Dynamic execution review (FR-SEC-012)

**Default:** Information · enabled · configurable.

**Current behavior:** Retain exact six-family resolved structural match as dynamic execution review. Message describes API family and need to inspect executable input, target authority and provenance; never labels invocation as injection. No taint engine or per-branch severity. Unresolved family => partial.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `dynamic-execution` | PYTHON | not-test | any | any | `frappe-codeinjection-eval` |

### Examples and limits

**Matching case:** Opted-in or default structural review of resolved eval/safe_eval/get_attr/frappe.call etc; no vulnerability claim.

**Nonmatching or legitimate case:** Unrelated shadowed helper excluded; real assignment_rule safe_eval is valid contextual use, still may receive info.

**Unknown context:** Unknown identity => partial; actual exploitability not inferred.

**Additional verification examples:**

- Resolved safe_eval/configured assignment and frappe.call review info; no injection claim. Unresolved target partial; unrelated local helper negative. No automatic execution or rewrite.

### Quick actions and suppression

Guidance only; no automatic rewrite or claimed safe_eval safety. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `F:frappe/automation/doctype/assignment_rule/assignment_rule.py:203-206` - supplied v15 source snapshot.
- `F:frappe/__init__.py:1766-1773` - supplied v15 source snapshot.

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [`frappe-codeinjection-eval` - supplied upstream YAML](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/security/rce.yml)

<a id="fr-sec-013"></a>
## Template injection review (FR-SEC-013)

**Default:** Information · enabled · configurable.

**Current behavior:** Retain resolved render_template with actual template argument; distinguish path/inline/sandbox/restriction in guidance only. No injection claim solely from call, no inferred trust from sandbox. Unknown binding => partial.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `template-render` | PYTHON | not-test | any | any | `frappe-ssti` |

### Examples and limits

**Matching case:** Resolved template argument receives review information.

**Nonmatching or legitimate case:** Unrelated renderer excluded; real assignment description restricted rendering is legitimate, may receive info.

**Unknown context:** Unknown argument binding or authority => partial/no vulnerability claim.

**Additional verification examples:**

- Known template path and restricted assignment render are legitimate info review; inline untrusted-origin source not automatically exploitability proof; unknown template binding partial; no execution/rendering.

### Quick actions and suppression

Review only. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `F:frappe/utils/jinja.py:88-117` - supplied v15 source snapshot.
- `F:frappe/automation/doctype/assignment_rule/assignment_rule.py:92` - supplied v15 source snapshot.

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [`frappe-ssti` - supplied upstream YAML](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/security/rce.yml)
- [v15 render_template](https://github.com/frappe/frappe/blob/version-15/frappe/utils/jinja.py)

<a id="fr-sec-014"></a>
## Missing endpoint parameter annotation (FR-SEC-014)

**Default:** Information · disabled (opt-in) · configurable.

**Current behavior:** Optional typed endpoint policy; exact proven whitelist parameter roles and existing exclusions, missing annotation not vulnerability.

### Applicability

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `endpoint-annotation` | PYTHON | all | any | any | `missing-argument-type-hint` |

### Examples and limits

**Matching case:** Opt-in actual untyped endpoint parameter => info.

**Nonmatching or legitimate case:** Already annotated or excluded receiver/variadic parameter.

**Unknown context:** Unknown endpoint binding/version typing => partial/no action.

### Quick actions and suppression

annotate-endpoint-parameter explicitly selected verified annotation and caller/coercion proof, no invented str. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/utils/typing_validations.py` lines 21–34 (SHA-256 `f0d61bf9e42799c4b5a89189fb63aa67d014d54274c331944e797c9e77bfc02f`).
- `frappe-version-15/frappe/utils/typing_validations.py` lines 82–99 (SHA-256 `f0d61bf9e42799c4b5a89189fb63aa67d014d54274c331944e797c9e77bfc02f`).
- `frappe-version-15/frappe/client.py` lines 407–414 (SHA-256 `60ea6683bbdf1ae9a9e1c6a8c6c3eaf4b68c8717dcc187e7caeff9b34a0b1cdb`).
- `frappe-version-15/frappe/client.py` lines 81–94 (SHA-256 `60ea6683bbdf1ae9a9e1c6a8c6c3eaf4b68c8717dcc187e7caeff9b34a0b1cdb`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [`missing-argument-type-hint` - supplied upstream YAML](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/security/whitelisted.yml)
- [ERPNext security guidelines](https://github.com/frappe/erpnext/wiki/Code-Security-Guidelines#check-parameter-types)
- [v15 whitelist source](https://github.com/frappe/frappe/blob/version-15/frappe/__init__.py)

<a id="fr-sec-015"></a>
## Side effects in safe HTTP endpoint (FR-SEC-015)

**Default:** Warning · enabled · configurable.

Restrict side-effecting endpoints to intended unsafe HTTP methods.

| Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|
| `safe-http-side-effect` | PYTHON | not-test | any | any | `whitelisted-side-effect-on-get` |

**Upstream basis:** [`whitelisted-side-effect-on-get` - supplied upstream YAML](https://github.com/frappe/semgrep-rules/blob/81a6e3d47a328249e8ddf04c586e493dd5553002/rules/security/whitelisted.yml).

### Before and After

**What changes:** `@frappe.whitelist()` → **`@frappe.whitelist(methods=["POST"])`** - restrict the endpoint to the intended POST method after checking callers and supported semantics.

<details>
<summary>View original code</summary>

**Before**

```python
@frappe.whitelist()
def queue_refresh():
    frappe.enqueue("my_app.jobs.refresh")
```

</details>

**After - conditional on the stated intent**

```python
@frappe.whitelist(methods=["POST"])
def queue_refresh():
    frappe.enqueue("my_app.jobs.refresh")
```

The upstream safe-method-side-effect rule recommends POST restriction; the [v15 whitelist source](https://github.com/frappe/frappe/blob/version-15/frappe/__init__.py) confirms omitted methods include GET. [REST API documentation](https://docs.frappe.io/framework/user/en/guides/integration/rest_api) describes HTTP RPC. The application job name is illustrative, not a verified framework function; assume an existing authorized internal refresh operation only for this example. Check caller migration, permissions, CSRF configuration and transaction behavior independently.

### Detection and exclusions

Omitted methods or verified exact GET/HEAD/OPTIONS/QUERY intersection plus direct owned commit, enqueue/enqueue_doc, sendmail or listed DDL. Enqueue matches when now=True, or enqueue_after_commit omitted/proven False; deferred True with no proven immediate execution excluded, unresolved timing partial. Unknown methods partial; no arbitrary effects or nested deferred body traversal. Highlight effect callee; anchor call start.

**Quick action:** `restrict-http-methods`: reviewed verified nonempty unsafe-method restriction, caller compatibility and explicit confirmation. Independent transaction/guest findings may remain. No Fix All. See [configuration and suppression](../configuration.md); use this canonical ID for policy and its exact upstream selector only for the corresponding upstream evidence.

```mermaid
flowchart TD
    E[Whitelisted endpoint] --> M{Effective HTTP methods}
    M -->|Safe method accepted| S{Recognized escaping effect}
    S -->|Yes| W[SEC-015 review]
    S -->|Unknown| U[Partial coverage]
    M -->|Unsafe only| N[No match for this branch]
    N --> A[Independent permission and transaction checks]
```

## Related diagnostics

See [transaction timing](transactions.md), [API and argument binding](api.md), and [configuration](../configuration.md). A clean result in one category does not certify another.

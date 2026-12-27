# API and callable diagnostics

[Quick actions and reviewed fixes](../quick-actions.md)

APIs change between framework versions. A valid call must refer to the intended available API, and an invocation must resolve to a usable target with the required arguments. These checks analyze Python, JavaScript and hook registrations statically, without importing Frappe or running jobs or endpoints.

## Rules in this category

- [FR-API-001 — API or hook unavailable in framework version](#fr-api-001)
- [FR-API-002 — Deprecated API](#fr-api-002)
- [FR-API-003 — Deprecated keyword argument](#fr-api-003)
- [FR-API-004 — Invalid enqueue callable](#fr-api-004)
- [FR-API-005 — Invalid JavaScript endpoint](#fr-api-005)
- [FR-API-006 — Invalid other Python callable](#fr-api-006)
- [FR-API-007 — Missing required call arguments](#fr-api-007)

## How calls are validated

```mermaid
flowchart TD
    S[Actual source call or hook key] --> B[Resolve lexical binding and canonical role]
    V[Captured registry and verified version] --> B
    B --> A{Known availability}
    A -->|Unavailable| U[FR-API-001]
    A -->|Unknown| P[Incomplete version coverage]
    A -->|Available| D[Check API and keyword deprecation]
    B --> R[Resolve applicable target role]
    R --> T{Usable target proven}
    T -->|Invalid or absent| X[FR-API-004, 005 or 006]
    T -->|Unknown| Q[Incomplete target coverage]
    T -->|Present| W{Exposure required and proven}
    W -->|Required but false| F[Whitelist finding]
    W -->|Satisfied or not required| I{Actual invocation and forwarding proven}
    I -->|Yes| M[Bind required parameters]
    I -->|Lookup only| L[No invocation check]
    I -->|Unknown| Z[Incomplete argument coverage]
    M --> N[FR-API-007 if definitely missing]
```

An unavailable API prevents dependent checks that require a usable invocation. Independently proven version-invariant role checks may still run when version is unknown. Disabling or suppressing a prerequisite diagnostic does not change the underlying resolution facts. Imported aliases resolve to their canonical identities; shadowed local names, ordinary object members and unknown receivers are not automatically Frappe APIs.

The extension uses the actual verified version, never a guessed latest release or a clamped registry to prove absence or version-specific deprecation.

### Call roles and forwarded arguments

| Verified call | Target check | Forwarding boundary |
|---|---|---|
| `frappe.enqueue` and registered background-jobs alias | Background callable; no whitelist required | Job kwargs minus verified framework controls; expand a mapping only if proven by the actual version contract |
| `frappe.call` in Python | Other callable; whitelist only when registry requires it | Proven explicit kwargs and any actually expanded mapping |
| `frappe.get_attr` | Lookup; kind appropriate to registered role | No invocation check |
| `frappe.enqueue_task` or other registered callable role | Other callable unless explicitly registered as enqueue alias | Verify invocation separately |
| JS `frappe.call(method, args, callback, headers)` | Dotted RPC | Args payload only under proven forwarding; callback and headers are not parameters |
| JS `frappe.call({method, args, ...})` | Dotted RPC | Effective args member, not outer transport options |
| JS `frappe.xcall(method, params, type, opts)` | Dotted RPC | Params payload, not type/opts |
| Verified form `form.call(method, args, callback)` or options form | Short controller method or supported dotted RPC | Actual overload, payload and receiver proof required |
| `frappe.request.app_uses_json(cmd)` | Valid proven dotted lookup only | No whitelist or missing-arguments requirement |

These are supported candidate shapes. Runtime forwarding, version applicability and controller dispatch must be established before dependent checks; a display signature or editor completion role is not enough. URL-only options are not RPC symbol paths.

<a id="fr-api-001"></a>
## API or hook unavailable in framework version (FR-API-001)

**Default:** Warning · enabled · configurable.

**Current behavior:** Only exact resolved callable/hook identity and proven unavailable for captured version; registry omission, deprecation warning or removal prose not evidence of absence. No extrapolation from v15.

### Applicability

| Rule ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-API-001` | `python-api` | PYTHON | all | any | availability | — |
| `FR-API-001` | `javascript-api` | JAVASCRIPT | all | any | availability | — |
| `FR-API-001` | `hook-event` | HOOKS | all | hooks-file | availability | — |

### Examples and limits

**Matching case:** Known version-specific unavailable export with closed metadata.

**Nonmatching or legitimate case:** Observed v15 uploadfile and is_column_missing still exist.

**Unknown context:** Unknown version/fork/export completeness => partial.

### Quick actions and suppression

replace-compatible-api/hook certified equivalent only; never infer from migration prose. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/utils/jinja.py` lines 220–226 (SHA-256 `8262a59cc93eb23a98c300cbcf96b5465bbd1cedd0fe1c2a2fec80a1c3f008bd`).
- `frappe-version-15/frappe/patches/v13_0/jinja_hook.py` lines 9–17 (SHA-256 `64660b2402a17323bc7c8d0e3e776fafffbe985ebd7613bd910e664a062453eb`).
- `frappe-version-15/frappe/handler.py` lines 135–141 (SHA-256 `f6cd8e243a123fa7129470fa90305fb7de516e56744ae8d9f1aacef6e6101a1f`).
- `frappe-version-15/frappe/database/database.py` lines 1396–1399 (SHA-256 `55c311cc48d7a76aa8ae025849c1b0054f9dc5ec7e6df6195fd165b0a9a9b5e9`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [v16 migration guide](https://github.com/frappe/frappe/wiki/Migrating-to-version-16)
- [Form Scripts](https://docs.frappe.io/framework/user/en/api/form)
- [Hooks — Extend DocType Class](https://docs.frappe.io/framework/user/en/python-api/hooks)

<a id="fr-api-002"></a>
## Deprecated API (FR-API-002)

**Default:** Warning · enabled · configurable.

**Current behavior:** Known resolved deprecated API and version/condition proven; no old-name heuristic. Separate migration guidance from certified replacement.

### Applicability

| Rule ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-API-002` | `python-api` | PYTHON | all | any | deprecation | — |
| `FR-API-002` | `javascript-api` | JAVASCRIPT | all | any | deprecation | — |

### Examples and limits

**Matching case:** Actual verified deprecated callable with satisfied condition.

**Nonmatching or legitimate case:** Available nondeprecated callable or different receiver.

**Unknown context:** Unknown registry/condition => partial.

### Quick actions and suppression

replace-compatible-api requires actual equivalence; uploadfile/upload_file not certified by text. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/handler.py` lines 135–141 (SHA-256 `f6cd8e243a123fa7129470fa90305fb7de516e56744ae8d9f1aacef6e6101a1f`).
- `frappe-version-15/frappe/database/database.py` lines 1396–1399 (SHA-256 `55c311cc48d7a76aa8ae025849c1b0054f9dc5ec7e6df6195fd165b0a9a9b5e9`).
- `frappe-version-15/frappe/utils/deprecations.py` lines 11–22 (SHA-256 `e66861ad94d00ca215419314cb51599075073a005bae5648a888ea55e6e6a4b0`).
- `frappe-version-15/frappe/client.py` lines 407–414 (SHA-256 `60ea6683bbdf1ae9a9e1c6a8c6c3eaf4b68c8717dcc187e7caeff9b34a0b1cdb`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [v16 migration guide](https://github.com/frappe/frappe/wiki/Migrating-to-version-16)
- [Form Scripts](https://docs.frappe.io/framework/user/en/api/form)

<a id="fr-api-003"></a>
## Deprecated keyword argument (FR-API-003)

**Default:** Warning · enabled · configurable.

**Current behavior:** Exact deprecated keyword role and conditional value guard from pinned API; job_name warning only for source-proven condition, not all occurrences. No replacement field for uncertified equivalent pair; prose username not a registry alias.

### Applicability

| Rule ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-API-003` | `python-keyword` | PYTHON | all | any | deprecation | — |

### Examples and limits

**Matching case:** Explicit truthy job_name in verified deprecated v15 enqueue path.

**Nonmatching or legitimate case:** Falsy known value not reaching warning; unrelated keyword; explicit job_id unaffected.

**Unknown context:** Dynamic truthiness, wrapper or version unknown => partial; no rename.

**Additional verification examples:**

- Pinned v15 truthy job_name reaches warning; false/None/empty does not; dynamic condition unknown. job_id dedup namespace != display job_name, no replacement or manual Fix All; other certified equivalent pairs unchanged.

### Quick actions and suppression

rename-keyword and Fix All exclude job_name→job_id absent independent equivalence; retain certified other pairs. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/utils/background_jobs.py` lines 59–88 (SHA-256 `50d3a3a2f94b81d5688c351f8e4579bc484c45e835f95767c14115685392d43b`).
- `frappe-version-15/frappe/utils/background_jobs.py` lines 107–120 (SHA-256 `50d3a3a2f94b81d5688c351f8e4579bc484c45e835f95767c14115685392d43b`).
- `frappe-version-15/frappe/utils/background_jobs.py` lines 143–172 (SHA-256 `50d3a3a2f94b81d5688c351f8e4579bc484c45e835f95767c14115685392d43b`).
- `erpnext-version-15/erpnext/accounts/doctype/process_payment_reconciliation/process_payment_reconciliation.py` lines 160–166 (SHA-256 `904b9eb242559b1ae94662ad562245742603e8cdf3d98ea0ec4c9cb40d448c6b`).
- `frappe-version-15/frappe/core/doctype/user/user.py` lines 972–985 (SHA-256 `857f60d0123bb89705bf7306712f5f38639fea09ac70e98c95fe7b5454f1d3cf`).
- `frappe-version-15/frappe/auth.py` lines 531–548 (SHA-256 `40f05e9fc1d726057a342d9beca7fc9281bd95b802b3a35a70c72920eea20340`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [Database API](https://docs.frappe.io/framework/user/en/api/database)
- [query builder migration guide](https://github.com/frappe/frappe/wiki/query-builder-migration)

<a id="fr-api-004"></a>
## Invalid enqueue callable (FR-API-004)

**Default:** Error · enabled · configurable.

A background job path must resolve to a callable that the selected enqueue contract can use. The absence of a whitelist decorator does not prevent background execution.

### Enqueue-target

Complete authorized index proves proces absent; process is the intended usable job.

**Source and rationale:** [Background Jobs](https://docs.frappe.io/framework/user/en/api/background_jobs) documents `enqueue` accepting a callable or dotted Python path and forwarding job kwargs. The custom job name is schematic; inspect actual target and argument compatibility. No whitelist is required simply for a background job.

**What changes:** `my_app.jobs.proces` → **`my_app.jobs.process`** — use the intended, resolved job target.

<details>
<summary>View original code</summary>

**Before**

```python
frappe.enqueue("my_app.jobs.proces", order_id="A")
```

</details>

**After**

```python
frappe.enqueue("my_app.jobs.process", order_id="A")
```

An empty, whitespace-padded or malformed dotted string such as my_app..run is invalid without lookup. A proven module or noncallable ordinary value is wrong kind. Direct callable expressions are outside the original literal-path obligation. Do not infer a missing string path from dynamic code.

A proven selected-site exclusion requires independently established owning app and nonmembership, with no alternative effective target. An absent path requires complete authorized negative lookup. Denied roots, opaque exports, unresolved membership/order and exhausted lookup budgets remain incomplete. A usable present target is not equivalent to a callable of arbitrary kind; class constructors or callable objects require role-specific proof. No speculative whitelist or missing-argument diagnostic follows an unusable target.

### Quick actions and suppression

replace-call-target requires an explicitly selected, authorized indexed candidate, exact direct writable literal and complete compatible forwarded payload. No invented stub, import, app installation or whitelist insertion. Reviewed edit; no Fix All.

Canonical directive: `frappe-ignore: FR-API-004` at a supported anchor. Actual target argument use; literal content if nonempty and exact, otherwise full expression; enclosing call start. See [configuration](../configuration.md) for exact comment association and scoped policy. No upstream selector is assigned to any branch in this category.

### Applicability

| Rule ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-API-004` | `enqueue-target` | PYTHON | all | any | any | — |

<a id="fr-api-005"></a>
## Invalid JavaScript endpoint (FR-API-005)

**Default:** Error · enabled · configurable.

A client request must resolve to a usable Python endpoint under the actual dispatch contract. A missing target and a private endpoint are different failures.

### Endpoint-target

Known RPC contract and complete index; missing is absent, fetch is usable and exposed.

**Source and rationale:** [Server Calls — frappe.call](https://docs.frappe.io/framework/user/en/api/server-calls) documents the dotted whitelisted target and args payload; the intended custom function must exist and be authorized.

**What changes:** `my_app.api.missing` → **`my_app.api.fetch`** — choose the intended existing endpoint; the argument stays the same.

<details>
<summary>View original code</summary>

**Before**

```javascript
frappe.call({method: "my_app.api.missing", args: {order_id: "1"}});
```

</details>

**After**

```javascript
frappe.call({method: "my_app.api.fetch", args: {order_id: "1"}});
```

The options and positional forms use actual target arguments. For a verified form receiver, short method resolution uses the effective controller, not an arbitrary similarly named function.

### Endpoint-whitelist

private_helper is a proven private function; public_fetch is an existing intentionally exposed endpoint with equivalent intended purpose and payload.

**Source and rationale:** [Frappe AJAX guide](https://docs.frappe.io/framework/user/en/guides/basics/frappe_ajax_call) documents whitelist requirements for server calls. [request.js implementation](https://github.com/frappe/frappe/blob/develop/frappe/public/js/frappe/request.js) is the source for `xcall` forwarding. Select an already intentionally exposed compatible endpoint; do not expose a private helper automatically.

**What changes:** `my_app.api.private_helper` → **`my_app.api.public_fetch`** — choose the intended authorized whitelisted endpoint, not a private helper.

<details>
<summary>View original code</summary>

**Before**

```javascript
frappe.xcall("my_app.api.private_helper", {order_id: "1"});
```

</details>

**After**

```javascript
frappe.xcall("my_app.api.public_fetch", {order_id: "1"});
```

An existing private function is not a missing target. Choose a deliberately exposed endpoint after authorization review; never blindly add @frappe.whitelist or enable guest access. An unknown wrapper is incomplete, not proven private.

A proven selected-site exclusion requires independently established owning app and nonmembership, with no alternative effective target. An absent path requires complete authorized negative lookup. Denied roots, opaque exports, unresolved membership/order and exhausted lookup budgets remain incomplete. A usable present target is not equivalent to a callable of arbitrary kind; class constructors or callable objects require role-specific proof. No speculative whitelist or missing-argument diagnostic follows an unusable target.

### Effective controller and options resolution

```mermaid
flowchart TD
    C[Verified form or RPC call] --> R{Dispatch role}
    R -->|Dotted RPC| O[Resolve authorized endpoint and selected override]
    R -->|Short form method| P[Resolve actual parent form DocType]
    P --> M[Effective controller, mixins and inheritance]
    O --> S[Actual selected definition]
    M --> S
    S --> W{Known whitelist}
    W -->|False| F[FR-API-005 endpoint-whitelist]
    W -->|True| A[Check arguments if forwarding proven]
    W -->|Unknown| U[Incomplete coverage]
```

The proven form receiver can have any local parameter name. A child handler's form refers to the actual parent DocType when proven. Resolve inheritance and effective override/mixin selection using verified membership and order; do not fall through a private effective member to a public base method. Unknown earlier bases, opaque mixins or dispatch uncertainty can prevent a definite result. See [hook overrides](hooks.md#fr-hk-008).

An available guest-whitelisted endpoint is not private under this rule; security policy checks are separate.

Options objects follow ordered member semantics: a known later property or spread can replace a previous method; an unknown later spread can make it uncertain; a final explicit method restores certainty for that key. Computed keys require proof, getters are not executed, mutable aliases and escaped objects may become unknown.

For `frappe.request.app_uses_json`, only a proven valid dotted lookup path participates; non-dotted/special commands do not establish invalid-path, and no exposure or invocation requirement is introduced.

### Quick actions and suppression

Reviewed replace-call-target only for endpoint-target, never for endpoint-whitelist. Candidate must retain actual RPC/controller/lookup role and dispatch shape, required exposure and compatible invocation. Whitelist findings have review/navigation only; no automated exposure. No Fix All.

Canonical directive: `frappe-ignore: FR-API-005` at a supported anchor. Target use at call, not remote assignment; exact literal content or full expression; call start. Related origin or selected definition only when proven and authorized. See [configuration](../configuration.md) for exact comment association and scoped policy. No upstream selector is assigned to any branch in this category.

### Applicability

| Rule ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-API-005` | `endpoint-target` | JAVASCRIPT | all | any | any | — |
| `FR-API-005` | `endpoint-whitelist` | JAVASCRIPT | all | any | any | — |

<a id="fr-api-006"></a>
## Invalid other Python callable (FR-API-006)

**Default:** Warning · enabled · configurable.

Other registered Python callable roles have their own target-kind and exposure requirements. A lookup does not necessarily invoke the result, and enqueue has a separate diagnostic.

### Callable-target

Verified frappe.call callable role; missing path is absent and fetch is the intended usable target.

**Source and rationale:** [Python frappe.call implementation](https://github.com/frappe/frappe/blob/develop/frappe/__init__.py) resolves string targets and binds kwargs. This custom typo example changes only the intended verified target, not the exposure contract.

**What changes:** `my_app.api.missing` → **`my_app.api.fetch`** — choose the intended resolved callable without changing its arguments.

<details>
<summary>View original code</summary>

**Before**

```python
frappe.call("my_app.api.missing", order_id="1")
```

</details>

**After**

```python
frappe.call("my_app.api.fetch", order_id="1")
```

A registered get_attr lookup can permit noncallable retrieval depending on its contract. Do not enforce invocation on retrieval. Re-exports may resolve statically; uncertain external or binary exports do not prove missing targets.

### Callable-whitelist

Assume the actual registered callable role explicitly requires exposure, private_helper is proven private and public_fetch is a suitable existing public target.

**Review guidance:** The [Python frappe.call implementation](https://github.com/frappe/frappe/blob/develop/frappe/__init__.py) resolves a path and forwards compatible arguments; it does not itself impose an RPC whitelist check. Only a separately verified registered role with an explicit exposure contract qualifies for this branch. [Server Calls (AJAX)](https://docs.frappe.io/framework/user/en/api/server-calls) documents the client-side RPC requirement, not an unconditional requirement for Python `frappe.call`. Do not replace private internal Python functions with public endpoints or add whitelist decorators merely to satisfy the rule. No concrete reviewed correction is prescribed for an unverified role.

Do not apply this check to every Python call: only an explicit whitelist requirement and proven usable target with false whitelist qualify. A missing or unsuitable target belongs to callable-target.

A proven selected-site exclusion requires independently established owning app and nonmembership, with no alternative effective target. An absent path requires complete authorized negative lookup. Denied roots, opaque exports, unresolved membership/order and exhausted lookup budgets remain incomplete. A usable present target is not equivalent to a callable of arbitrary kind; class constructors or callable objects require role-specific proof. No speculative whitelist or missing-argument diagnostic follows an unusable target.

### Quick actions and suppression

Reviewed replace-call-target only on callable-target. Whitelist branch has guidance/navigation, no exposure mutation. Exact direct writable literal and role-compatible selected indexed target required; no Fix All.

Canonical directive: `frappe-ignore: FR-API-006` at a supported anchor. Actual target argument use; exact literal content if trustworthy and nonempty, else full expression; enclosing call start. See [configuration](../configuration.md) for exact comment association and scoped policy. No upstream selector is assigned to any branch in this category.

### Applicability

| Rule ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-API-006` | `callable-target` | PYTHON | all | any | any | — |
| `FR-API-006` | `callable-whitelist` | PYTHON | all | any | any | — |

<a id="fr-api-007"></a>
## Missing required call arguments (FR-API-007)

**Default:** Warning · enabled · configurable.

**Current behavior:** Apply exact verified adapter forwarding first, then shared binder. v15 frappe.call get_newargs filters keywords by signature names or **kwargs and always drops flags/ignore_permissions; direct calls do not. Only actually missing required parameter after filtering reports. Other JS/HTTP/queue adapters require their own pinned proof.

### Applicability

| Rule ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-API-007` | `python-call` | PYTHON | all | any | any | — |
| `FR-API-007` | `javascript-call` | JAVASCRIPT | all | any | any | — |

### Examples and limits

**Matching case:** Required flags dropped by frappe.call or required unsupplied argument => finding.

**Nonmatching or legitimate case:** Direct call supplying flags; compatible filtered extras and **kwargs.

**Unknown context:** Unknown unpack/target/wrapper/JS adapter => partial.

**Additional verification examples:**

- Actual get_newargs removes flags and ignore_permissions even with **kwargs; post-filter missing required flags detected if a compatible binding completion exists. Direct call retains them. Filtered doctype extras, positional-only keyword mismatch, duplicate explicit args retain existing incompatible-binding exclusion. No fix inserts stripped controls.

### Quick actions and suppression

supply-required-arguments explicit typed choice only when forwarded to actual required parameter; never insert stripped controls or positional-only keywords. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/__init__.py` lines 1766–1812 (SHA-256 `ff23edde8e2addfb58625a51d4fadfb60428037b92ce26302bc3d538ecc1c860`).
- `frappe-version-15/frappe/tests/test_utils.py` lines 1281–1301 (SHA-256 `840fd28334e97b6f80f729b4100caa8fa843533033475313f80cc29a81f4ab81`).
- `frappe-version-15/frappe/utils/background_jobs.py` lines 118–128 (SHA-256 `50d3a3a2f94b81d5688c351f8e4579bc484c45e835f95767c14115685392d43b`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [Background Jobs](https://docs.frappe.io/framework/user/en/api/background_jobs)
- [Server Calls — frappe.call](https://docs.frappe.io/framework/user/en/api/server-calls)

## Related documentation

- [Diagnostic reference](../README.md)
- [Configuration and suppression](../configuration.md)
- [DocType and field diagnostics](doctype.md)
- [Hook diagnostics](hooks.md)
- [Registry guide](../../registry.md)
- [Developer guide](../../dev.md)

# Hook diagnostics

[Quick actions and reviewed fixes](../quick-actions.md)

Frappe hooks connect application code to document events, permission checks, website behavior, scheduled tasks and extension points. A hook is a registration: a string path or key must mean the right thing in the actual app and framework version, not merely be syntactically valid Python.

## Rules in this category

- [FR-HK-001 — Unresolved hook target](#fr-hk-001)
- [FR-HK-002 — Invalid permission query signature](#fr-hk-002)
- [FR-HK-003 — Invalid permission handler signature](#fr-hk-003)
- [FR-HK-004 — Invalid document event signature](#fr-hk-004)
- [FR-HK-005 — Unknown document event](#fr-hk-005)
- [FR-HK-006 — Invalid website/social hook signature](#fr-hk-006)
- [FR-HK-007 — Invalid override or mixin target kind](#fr-hk-007)
- [FR-HK-008 — Conflicting app overrides](#fr-hk-008)
- [FR-HK-009 — Non-whitelisted override target](#fr-hk-009)
- [FR-HK-010 — Unknown hook name](#fr-hk-010)
- [FR-HK-011 — Unknown scheduler event](#fr-hk-011)
- [FR-HK-012 — Deprecated hook or event](#fr-hk-012)
- [FR-HK-013 — Missing hook asset](#fr-hk-013)
- [FR-HK-014 — Opaque hook expression](#fr-hk-014)
- [FR-HK-015 — Controller replacement policy](#fr-hk-015)
- [FR-HK-016 — Invalid controller lifecycle method](#fr-hk-016)

## How hook validation works

```mermaid
flowchart TD
    H[Verified app hooks.py] --> S[Shared static evaluation]
    S --> E[Effective registrations with source provenance]
    S --> O[Opaque or uncertain contribution]
    V[Captured framework registry and version] --> K[Hook and event recognition]
    E --> K
    K --> T[Static target resolution]
    I[Authorized symbol and asset index] --> T
    T --> B[Kind, binding and signature checks]
    E --> C[Conflict analysis]
    M[Verified installed app membership] --> C
    R[Verified app precedence if available] --> C
    O --> P[Incomplete coverage and optional advisory]
    B --> F[Local findings]
    C --> F
```

The extension evaluates supported literal maps, sequences, names and statically resolvable mutations without importing or executing the application. An unsaved hook buffer replaces its matching indexed contribution. A later opaque write can make an earlier known value uncertain; an independently proven unaffected key can still be checked. Source provenance identifies the actual registration use, not merely the shared variable containing its value.

A pathless snippet does not prove it belongs to an app's hooks file. Unknown, inaccessible or incomplete metadata is not evidence of absence.

### Registration shapes

| Registration | What is inspected |
|---|---|
| `permission_query_conditions`, `has_permission` | DocType map key and each handler target |
| `doc_events` | DocType key, direct event key, each callable target |
| `override_doctype_class`, `extend_doctype_class` | DocType key and class targets; replacement and mixin have different semantics |
| `override_whitelisted_methods` | Original dotted endpoint key and each replacement target |
| `scheduler_events` | Direct frequency key, nested cron data when present, callable targets |
| `doctype_js` and recognized DocType asset maps | DocType key and app-package-relative asset values |
| Recognized scalar/list callable hooks | Each statically established target |

DocType names in these maps have independent [DocType and field diagnostics](doctype.md). Not every top-level variable, dotted string or dictionary is a hook. Recognized custom hooks need independent evidence of their consumers.

### Name and version precedence

```mermaid
flowchart TD
    N[Actual hook name or direct event key] --> K{Exact registry knowledge?}
    K -->|No| U[Incomplete coverage]
    K -->|Yes| A{Known availability?}
    A -->|Unavailable or removed| API[FR-API-001]
    A -->|Available and deprecated| D[FR-HK-012]
    A -->|Available and current| C[No name finding]
    A -->|Proven absent| H[HK-005, HK-010 or HK-011 by role]
```

A registry entry explicitly unavailable at the captured version is not an unknown hook. Disabling the API rule does not change this ownership. A clamped or unknown registry version cannot prove a name absent. Static recognition of a requested hook contract is not proof that it exists in every Frappe release.

### Signature binding

Bind actual version-proven dispatcher shapes using the shared callable binder and actual forwarding rules. For verified v15 use `get_newargs` filtering for permission hooks, direct positional dispatch for document events and website hooks, and withhold unverified social-login invocation findings. No invented mandatory parameter names or synthetic invocation shapes.

<a id="fr-hk-001"></a>
## Unresolved hook target (FR-HK-001)

**Default:** Error · enabled · configurable.

A missing or invalid target prevents a registered hook from resolving to the intended callable or class. Correct the registration, not a similarly named unrelated symbol.

### Detection and Before/After examples

Check each actual Python registration, including original and replacement endpoint paths independently. Empty, unqualified, malformed or whitespace-padded dotted paths are invalid without lookup. A complete authorized negative symbol lookup establishes a missing target. A verified selected site excluding a proven target app establishes `target-app-not-installed` only when no legitimate alternative resolves it. A proven module or other noncallable in a nonoverride registration is invalid. Wrong-kind override targets belong to HK-007.

Static re-exports can resolve without executing package initialization; cycles, binary exports, denied roots and incomplete indexing remain uncertain.

**Source and rationale:** [Hooks — Install Hooks](https://docs.frappe.io/framework/user/en/python-api/hooks) documents module-path registrations and corresponding Python functions; [Bench commands](https://docs.frappe.io/framework/user/en/bench/frappe-commands) distinguishes site app installation. The custom target is illustrative; inspect its actual definition and site before replacing it.

**What changes:** `app_one.events.missing` → **`app_one.events.install`** — choose the intended indexed hook callable.

<details>
<summary>View original code</summary>

**Before** — `app_one.events.missing` is absent in the complete index.

```python
after_install = "app_one.events.missing"
```

</details>

**After** — assume the intended, indexed callable is `app_one.events.install`.

```python
after_install = "app_one.events.install"
```

Do not replace a valid target solely because its app is not installed; confirm the selected site and intended app configuration.

### Applicability

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-HK-001` | `python-target` | HOOKS | all | hooks-file | any | — |

### Quick actions and suppression

A reviewed `replace-hook-target` action may offer a compatible indexed path. It requires explicit selection, correct role, binding, invocation and whitelist where relevant. It cannot create a target or install an app. No computed/shared-origin edits. Use `frappe-ignore: FR-HK-001` at the matching anchor described below, or configure the rule via [policy](../configuration.md).

### Example — suppress only one registration occurrence

In actual `hooks.py`, assume `Customer` is present and both registered target paths are proven absent in the complete authorized index.

```python
doc_events = {
    "Customer": {
        "validate": [
            "app_one.events.missing",
            "app_one.events.missing",  # frappe-ignore: FR-HK-001
        ]
    }
}
```

Assuming both targets are proven missing, only the second occurrence is suppressed. Other concerns remain independently evaluated.

<a id="fr-hk-002"></a>
## Invalid permission query signature (FR-HK-002)

**Default:** Error · enabled · configurable.

**Current behavior:** For verified v15 permission_query_conditions bind one positional user and keyword doctype through get_newargs. Retain names accepted by signature or **kwargs, strip flags and ignore_permissions, then bind actual Python parameter kinds. Never require literal first parameter user. Only proven failed actual invocation reports.

### Applicability

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-HK-002` | `permission-query` | HOOKS | all | hooks-file | any | — |

### Examples and limits

**Matching case:** Required keyword-only user without positional capacity fails.

**Nonmatching or legitimate case:** for_user positional or *args capable of accepting user binds; Notification Log registration is a real negative.

**Unknown context:** Unknown target, wrapper or dispatch version => partial.

**Additional verification examples:**

- q(account), q(user,/), q(*args), q(for_user,doctype=None), q(for_user,**kwargs) bind actual v15 positional user + filtered doctype; q(), q(*,user), q(user,*,company) fail; q(user,doctype,/) fails because doctype forwarded as keyword. Unknown decorator partial. reason first-user-parameter never emitted.

### Quick actions and suppression

No signature edits; review only. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `F:frappe/model/db_query.py:1516-1522` — supplied v15 source snapshot.
- `F:frappe/desk/doctype/notification_log/notification_log.py:103` — supplied v15 source snapshot.

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [Hooks — Modify List Query](https://docs.frappe.io/framework/user/en/python-api/hooks)

<a id="fr-hk-003"></a>
## Invalid permission handler signature (FR-HK-003)

**Default:** Error · enabled · configurable.

**Current behavior:** For verified v15 has_permission bind p()k(doc,ptype,user,debug) after exact get_newargs filtering (same forwarding as HK-002). No artificial positional or permission_type shapes. Compatibility does not prove permission semantics or optional unused ptype consumption.

### Applicability

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-HK-003` | `has-permission` | HOOKS | all | hooks-file | any | — |

### Examples and limits

**Matching case:** Required permission_type without supplied alias or required other argument fails.

**Nonmatching or legitimate case:** Actual Note(doc,user), Event(doc,ptype=None,user=None), Dashboard Chart(doc,ptype,user) bind.

**Unknown context:** Unknown signature, decorator or forwarding => partial, no guessed error.

**Additional verification examples:**

- p(doc,user), p(doc,ptype,user), p(doc,*,user=None), p(**kw) pass actual filtered keyword dispatch; p(doc,permission_type) fails missing parameter; p(doc,/) fails keyword doc; p(*args) receives no keywords and binds but not proof of permission correctness. Optional differently named ptype substitute not error merely for name; unknown decorated signature partial.

### Quick actions and suppression

No signature edits; review only. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `F:frappe/permissions.py:455-473` — supplied v15 source snapshot.
- `F:frappe/__init__.py:1766-1812` — supplied v15 source snapshot.

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [official Document Permissions hook documentation](https://docs.frappe.io/framework/user/en/python-api/hooks)
- [Frappe issue #27042](https://github.com/frappe/frappe/issues/27042)
- [v16 migration guide](https://github.com/frappe/frappe/wiki/Migrating-to-version-16)
- [framework permissions source](https://github.com/frappe/frappe/blob/develop/frappe/permissions.py)

<a id="fr-hk-004"></a>
## Invalid document event signature (FR-HK-004)

**Default:** Error · enabled · configurable.

**Current behavior:** For verified v15 doc_events use direct p(doc,method) plus only additional event-specific shapes independently proved from caller source; no synthetic doc-only call. Wildcard evaluated against known applicable dispatches, not guessed complete event set. Emit on any proven failed actual shape; unknown additional shapes affect coverage.

### Applicability

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-HK-004` | `doc-event` | HOOKS | all | hooks-file | any | — |

### Examples and limits

**Matching case:** def handler(doc) cannot bind actual doc,event.

**Nonmatching or legitimate case:** Required second argument named event or state passes base dispatch; existing file attachment/workflow handlers.

**Unknown context:** Unresolved event-specific extra args or dynamic target => partial absent proven failure.

**Additional verification examples:**

- h(doc,method), h(x,y), h(doc,method=None), h(*args) pass base dispatch; h(doc), h(doc,*,method=None), h(doc,event,required) fail base. A proven caller with extra argument shape must bind too; unknown extra shape marks coverage partial. Wildcard/multiple targets preserve independent occurrence anchors.

### Quick actions and suppression

No signature edits; review only. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `F:frappe/model/document.py:1513-1533` — supplied v15 source snapshot.
- `F:frappe/core/doctype/file/utils.py:313` — supplied v15 source snapshot.

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [Hooks — CRUD Events](https://docs.frappe.io/framework/user/en/python-api/hooks)

<a id="fr-hk-005"></a>
## Unknown document event (FR-HK-005)

**Default:** Warning · enabled · configurable.

A misspelled event key can prevent the handler from running at the intended document lifecycle point.

### Detection and Before/After examples

Validate only direct event keys inside effective `doc_events` mappings against the exact supported registry. A DocType key is not an event key. `validate`, `after_save` and `*` are recognized in the supplied registry (subject to captured availability). A recognized deprecated event belongs to HK-012; a removed event belongs to API-001. Unknown version or dynamic key remains incomplete.

**Source and rationale:** [Hooks — CRUD Events](https://docs.frappe.io/framework/user/en/python-api/hooks) and [controller lifecycle table](https://docs.frappe.io/framework/user/en/basics/doctypes/controllers) establish document event registration and `validate`. Verify the intended lifecycle rather than selecting a similar spelling when it changes timing.

**What changes:** `valdate` → **`validate`** — correct the intended document event key.

<details>
<summary>View original code</summary>

**Before** — assume the intended event is `validate`.

```python
doc_events = {"Customer": {"valdate": "app_one.events.check"}}
```

</details>

**After**

```python
doc_events = {"Customer": {"validate": "app_one.events.check"}}
```

Do not choose a similar spelling without confirming when the business logic should run.

### Applicability

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-HK-005` | `event-key` | HOOKS | all | hooks-file | known-hook-registry | — |

### Quick actions and suppression

A reviewed `replace-hook-key` choice may be offered for an available event with compatible invocation and no duplicate key. The action does not automatically change lifecycle behavior. Use `frappe-ignore: FR-HK-005` at the matching anchor described below, or configure the rule via [policy](../configuration.md).

<a id="fr-hk-006"></a>
## Invalid website/social hook signature (FR-HK-006)

**Default:** Error · enabled · configurable.

**Current behavior:** For verified v15 website-context p(context), website-cache p(path) with path possibly None; direct positional binding not keyword spelling. Social-login consumer not established in supplied snapshot: withhold that branch as incomplete until pinned actual consumer/forwarding contract, not absent/invalid-hook claim.

### Applicability

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-HK-006` | `website-context` | HOOKS | all | hooks-file | any | — |
| `FR-HK-006` | `website-cache` | HOOKS | all | hooks-file | any | — |
| `FR-HK-006` | `social-login` | HOOKS | all | hooks-file | any | — |

### Examples and limits

**Matching case:** Keyword-only ctx without positional capacity or additional required argument fails direct website shape.

**Nonmatching or legitimate case:** Positional-only context or path=None compatible.

**Unknown context:** Social-login or wrapper/version unknown => partial.

**Additional verification examples:**

- Website positional-only one arg accepted, keyword-only without *args rejected; path=None valid value, not omitted arg. Social-login expected v15 result unavailable, no signature finding; existing stays recorded, runtime assertion gated on actual consumer contract.

### Quick actions and suppression

Review only. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/website/page_renderers/base_template_page.py` lines 69–75 (SHA-256 `99776444e1a5d1effc873cdbf5b35bb04e1094953faf65f01ccc3c6cbe6a8e66`).
- `frappe-version-15/frappe/website/utils.py` lines 426–431 (SHA-256 `b2664131cd3f73e4b74e4c2928395af7e812ff28a56b1d353fa8a74d68944674`).
- `frappe-version-15/frappe/website/doctype/help_article/help_article.py` lines 131–133 (SHA-256 `8c47b9ba42b38cacdc0321f4351981b366c2a80711808ca0cbd1d6e752d06416`).
- `frappe-version-15/frappe/utils/oauth.py` lines 325–343 (SHA-256 `fa8e04f70cda31fdb3a247c99f33d7bc17cd4d2fcd3f7a2c8b7c4c85f8bc745f`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [Hooks — Website Context](https://docs.frappe.io/framework/user/en/python-api/hooks)
- [Hooks — Website Clear Cache](https://docs.frappe.io/framework/user/en/python-api/hooks)
- [Frappe OAuth implementation](https://github.com/frappe/frappe/blob/develop/frappe/utils/oauth.py)

<a id="fr-hk-007"></a>
## Invalid override or mixin target kind (FR-HK-007)

**Default:** Error · enabled · configurable.

An override or mixin must resolve to the kind of target the hook actually expects. A Python class being callable as a constructor does not make it a valid endpoint function.

### Detection and Before/After examples

`override_doctype_class` and `extend_doctype_class` require a proven class; they do not impose an additional speculative inheritance test. `override_whitelisted_methods` checks both original and replacement as functions or proven callable methods. A known instance-unbound method is invalid for an endpoint; a verified static or class-bound method can be valid. Unknown binding and opaque values are indeterminate; missing path is HK-001. Whitelist status is checked separately by HK-009.

**Source and rationale:** [Hooks — Extend DocType Class](https://docs.frappe.io/framework/user/en/python-api/hooks) documents v16+ class mixins. The target is a real class in the example application, not an arbitrary function; check inheritance and cooperative behavior. [Hooks — Override Whitelisted Methods](https://docs.frappe.io/framework/user/en/python-api/hooks) separately requires a compatible callable signature for endpoint overrides.

**What changes:** `add_fields` → **`CustomerMixin`** — choose a compatible class rather than a function, on a version supporting the hook.

<details>
<summary>View original code</summary>

**Before** — assume `add_fields` resolves to a function, not a class.

```python
extend_doctype_class = {"Customer": ["app_one.customer.add_fields"]}
```

</details>

**After** — use the intended compatible class, on a version supporting this hook.

```python
extend_doctype_class = {"Customer": ["app_one.customer.CustomerMixin"]}
```

For an endpoint, select an actual compatible callable with the required whitelist and signature instead of a class or unbound instance method. Do not manufacture a class simply to remove a finding.

### Applicability

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-HK-007` | `target-kind` | HOOKS | all | hooks-file | any | — |

### Quick actions and suppression

A reviewed `replace-hook-target` choice is possible for a compatible indexed symbol, with exact writable occurrence and role-specific checks. No class-base rewrite or endpoint exposure. Use `frappe-ignore: FR-HK-007` at the matching anchor described below, or configure the rule via [policy](../configuration.md).

<a id="fr-hk-008"></a>
## Conflicting app overrides (FR-HK-008)

**Default:** Warning · enabled · configurable.

Multiple installed applications replacing the same controller or endpoint can shadow each other. The conflict exists independently of whether the extension can establish the final winner.

### Detection and Before/After examples

A conflict requires verified selected-site membership of the local app and at least one other distinct installed app with effective competing registrations. Bench app order is not installed membership. Multiple entries in one app do not establish a cross-app collision. Identical target strings across two distinct apps still conflict. A broken target can also conflict; its independent target error remains. A mixin or document event is not a controller replacement.

For controller keys normalize only via proven DocType identity; endpoint keys remain the exact original dotted registration key, not the resolved alias.

```mermaid
flowchart TD
    L[Local effective registration] --> M{At least two proven installed owners?}
    M -->|No, complete scope| N[No conflict]
    M -->|No, incomplete scope| I[Incomplete coverage]
    M -->|Yes| C[Report local conflict]
    C --> O{Relative order verified?}
    O -->|No| D[Lexical display only; no winner]
    O -->|Yes| W{Final effective entry proven?}
    W -->|Yes| Y[Show proven winner]
    W -->|No| P[Omit winner; retain conflict]
```

Unknown additional contributions may make coverage partial without erasing a proven conflict. Report once per effective local key, not once per replacement list item. An unknown effective local list entry can be described using its proven candidates without calling any candidate the winner.

**Source and rationale:** [Hooks — conflict resolution and Extend DocType Class](https://docs.frappe.io/framework/user/en/python-api/hooks) describes override precedence and cumulative extensions; the supplied `override-doctype-class` rule in `rules/hooks.yml` explicitly recommends events or class extension. [Upstream hooks rules](https://github.com/frappe/semgrep-rules/blob/develop/rules/hooks.yml) is the repository location (remote rendering could not be verified; the supplied YAML was read directly). Use events only when both apps need independent event callbacks.

**What changes:** Replace the competing `override_doctype_class` registrations with **`doc_events`** registrations only if both requirements can be expressed as compatible document events. This is a redesign, not an automatic substitution.

<details>
<summary>View original code</summary>

**Before** — controller replacements in two installed apps

```python
# app_one/hooks.py
override_doctype_class = {"Customer": "app_one.customer.Customer"}

# app_two/hooks.py
override_doctype_class = {"Customer": "app_two.customer.Customer"}
```

</details>

**After** — illustrative redesign, only if both requirements can be expressed as compatible document events; remove the competing replacements.

```python
# app_one/hooks.py
doc_events = {"Customer": {"validate": "app_one.customer.validate"}}

# app_two/hooks.py
doc_events = {"Customer": {"validate": "app_two.customer.validate"}}
```

If class extension is necessary, review supported mixins, their ordering and method resolution, or explicitly consolidate ownership. The example is not a semantics-preserving automatic conversion.

**Source and rationale:** [Hooks — conflict resolution and Override Whitelisted Methods](https://docs.frappe.io/framework/user/en/python-api/hooks) documents last-effective endpoint override and signature compatibility. Consolidation is an application design choice, not a framework-mandated rewrite; preserve both apps’ required behavior.

**What changes:** Retain the intended `app_one` replacement; **remove the competing `app_two` registration** only after integrating and testing its required behavior.

<details>
<summary>View original code</summary>

**Before** — endpoint replacements in two installed apps

```python
# app_one/hooks.py
override_whitelisted_methods = {"frappe.api.example": "app_one.api.example"}

# app_two/hooks.py
override_whitelisted_methods = {"frappe.api.example": "app_two.api.example"}
```

</details>

**After** — one intentionally owned compatible replacement, with the other app's required behavior integrated and tested by the developer.

```python
# app_one/hooks.py
override_whitelisted_methods = {"frappe.api.example": "app_one.api.example"}

# app_two/hooks.py: no competing registration for this key
```

The endpoint paths in this example are schematic; assume they resolve to authorized compatible endpoints in the illustrative index. Do not remove required business logic or alter app installation/order just to silence the warning.

### Applicability

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-HK-008` | `controller-conflict` | HOOKS | all | hooks-file | any | — |
| `FR-HK-008` | `endpoint-conflict` | HOOKS | all | hooks-file | any | — |

### Quick actions and suppression

Review only. No automatic app reordering, uninstallation, override-to-mixin conversion or merging of business logic. Suppressing a local warning never removes the app from other conflict analysis. Use `frappe-ignore: FR-HK-008` at the matching anchor described below, or configure the rule via [policy](../configuration.md).

<a id="fr-hk-009"></a>
## Non-whitelisted override target (FR-HK-009)

**Default:** Error · enabled · configurable.

Endpoint overrides must respect the existing callable exposure contract. Replacing an endpoint with a private function is not merely a spelling mistake.

### Detection and Before/After examples

Inspect original and replacement roles of `override_whitelisted_methods` independently. Report only when a proven callable endpoint has a proven absent canonical whitelist decorator. Alias recognition requires lexical binding. Unknown wrappers, binary targets and incomplete decorator knowledge are not false whitelist facts. Missing targets and wrong kinds are separate HK-001/HK-007 findings. Guest access is a different security concern.

**Source and rationale:** [Server Calls (AJAX)](https://docs.frappe.io/framework/user/en/api/server-calls) documents RPC to whitelisted methods, and [Hooks — Override Whitelisted Methods](https://docs.frappe.io/framework/user/en/python-api/hooks) requires a compatible replacement signature. The corrected custom endpoint must already be intentionally exposed and enforce suitable authorization; never add a decorator simply to satisfy the diagnostic.

**What changes:** `private_handler` → **`public_handler`** — select an existing authorized compatible whitelisted replacement when genuinely intended.

<details>
<summary>View original code</summary>

**Before** — assume `frappe.api.example` is an illustrative existing whitelisted endpoint, and the replacement is proven private.

```python
override_whitelisted_methods = {"frappe.api.example": "app_one.api.private_handler"}
```

</details>

**After** — choose an already authorized, compatible whitelisted endpoint when replacement is genuinely intended.

```python
override_whitelisted_methods = {"frappe.api.example": "app_one.api.public_handler"}
```

If the original endpoint is not whitelisted, reconsider the registration rather than exposing it. Adding `@frappe.whitelist()` or enabling guest access solely to remove a diagnostic can create a security problem.

### Applicability

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-HK-009` | `override-whitelist` | HOOKS | all | hooks-file | any | — |

### Quick actions and suppression

Navigation and security review only. No automatic whitelist insertion, guest change or permission mutation. Use `frappe-ignore: FR-HK-009` at the matching anchor described below, or configure the rule via [policy](../configuration.md).

<a id="fr-hk-010"></a>
## Unknown hook name (FR-HK-010)

**Default:** Information · disabled (opt-in) · configurable.

**Current behavior:** Optional unknown-standard-hook review; retain proven custom consumer exclusion and exact public export role; unknown catalogue/consumer coverage partial, never assert invalid custom hook merely because registry missing name. Strong typo intent is not presumed.

### Applicability

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-HK-010` | `unknown-hook` | HOOKS | all | hooks-file | known-hook-registry | — |

### Examples and limits

**Matching case:** Opt-in unknown public export under complete configured known catalogue and no traced custom consumer => review.

**Nonmatching or legitimate case:** ERPNext custom accounting_dimension_doctypes/regional_overrides with proven consumer excluded.

**Unknown context:** External/dynamic consumer or incomplete scope => partial.

### Quick actions and suppression

replace-hook-key only explicit selection with complete declared consumer, role and collision proof; otherwise guidance. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/__init__.py` lines 1603–1622 (SHA-256 `ff23edde8e2addfb58625a51d4fadfb60428037b92ce26302bc3d538ecc1c860`).
- `erpnext-version-15/erpnext/hooks.py` lines 568–579 (SHA-256 `2d8c84a27c2575903140e0b15b28616babb5dab6ca80dc315d84d3239a358033`).
- `erpnext-version-15/erpnext/accounts/doctype/accounting_dimension/accounting_dimension.py` lines 260–263 (SHA-256 `b739f738e6ca2c0e542a81486dc0e6efd73a9294fe370cd21818204a18fdb950`).
- `erpnext-version-15/erpnext/hooks.py` lines 636–648 (SHA-256 `2d8c84a27c2575903140e0b15b28616babb5dab6ca80dc315d84d3239a358033`).
- `erpnext-version-15/erpnext/__init__.py` lines 139–147 (SHA-256 `684539389baaed3e82f8cdeb1f746c79c37cef30c216e55834b96d83355bc2c5`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [Hooks — CRUD Events and list of available hooks](https://docs.frappe.io/framework/user/en/python-api/hooks)

<a id="fr-hk-011"></a>
## Unknown scheduler event (FR-HK-011)

**Default:** Error · enabled · configurable.

A scheduler registration must use a frequency recognized by the selected framework version. A misspelling can cause scheduled work not to run.

### Detection and Before/After examples

Only check the direct keys in `scheduler_events`. Nested strings under the recognized `cron` frequency are cron expressions, not frequency names; this rule does not validate cron grammar. Known removed frequency belongs to API-001; an available deprecated frequency belongs to HK-012 if metadata declares it. Uncertain version or dynamic key remains incomplete.

**Source and rationale:** [Hooks — Scheduler Events](https://docs.frappe.io/framework/user/en/python-api/hooks) documents `daily` and other supported frequencies, separate from nested cron expressions. Verify the intended frequency and follow the documented migration procedure after changing scheduler registrations.

**What changes:** `daliy` → **`daily`** — correct the intended scheduler frequency.

<details>
<summary>View original code</summary>

**Before** — assume a daily schedule is intended.

```python
scheduler_events = {"daliy": ["app_one.jobs.refresh"]}
```

</details>

**After**

```python
scheduler_events = {"daily": ["app_one.jobs.refresh"]}
```

Review frequency, timing and idempotency before changing the registration. The detector does not run any scheduled job.

### Applicability

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-HK-011` | `scheduler-event` | HOOKS | all | hooks-file | known-hook-registry | — |

### Quick actions and suppression

Reviewed `replace-hook-key` choice for a verified available direct frequency, preserving registration shape and avoiding collisions. No automatic rescheduling. Use `frappe-ignore: FR-HK-011` at the matching anchor described below, or configure the rule via [policy](../configuration.md).

<a id="fr-hk-012"></a>
## Deprecated hook or event (FR-HK-012)

**Default:** Warning · enabled · configurable.

**Current behavior:** Exact verified version-specific deprecation, not migration text or disappearance alone; distinguish unavailable API and deprecated-but-present. jenv migration evidence alone insufficient for current runtime support.

### Applicability

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-HK-012` | `deprecated-hook` | HOOKS | all | hooks-file | deprecation | — |

### Examples and limits

**Matching case:** Synthetic currently consumed hook with verified active deprecation.

**Nonmatching or legitimate case:** Current jinja consumer not deprecated by old jenv migration note.

**Unknown context:** Unverified historical/current version => partial.

### Quick actions and suppression

replace-compatible-hook and Fix All require exact declared replacement and certified equivalent same-domain role, otherwise withheld. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/patches/v13_0/jinja_hook.py` lines 9–17 (SHA-256 `64660b2402a17323bc7c8d0e3e776fafffbe985ebd7613bd910e664a062453eb`).
- `frappe-version-15/frappe/patches.txt` lines 176–176 (SHA-256 `a264a3dc74dc82ccaf5b8ef7ec38357a09c6273232a6f2614a4a891435ada2bc`).
- `frappe-version-15/frappe/utils/jinja.py` lines 220–226 (SHA-256 `8262a59cc93eb23a98c300cbcf96b5465bbd1cedd0fe1c2a2fec80a1c3f008bd`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [maintainer v14 migration guide](https://github.com/frappe/frappe/wiki/Migrating-to-Version-14/eb7ddf02014594a99120eded99084322e24c97a9)
- [Maintainer v14 migration guide — jenv to jinja](https://github.com/frappe/frappe/wiki/Migrating-to-Version-14/eb7ddf02014594a99120eded99084322e24c97a9)
- [Hooks — Jinja Customization](https://docs.frappe.io/framework/user/en/python-api/hooks)

<a id="fr-hk-013"></a>
## Missing hook asset (FR-HK-013)

**Default:** Error · enabled · configurable.

An app-relative asset registration must point to a real asset owned by that app. Wrong roots or filenames can leave a DocType form without its intended client script.

### Detection and Before/After examples

Check only recognized DocType asset-map shapes. Resolve paths relative to the app package (`<app-root>/<app-name>/`), not the repository root or a global `/assets/` URL. Use the authorized owning app index; normalize separators only under the existing path convention. Empty, absolute, drive/UNC, URL and traversal forms are invalid without reading them. Missing asset needs a safe relative path and complete authorized negative lookup. Unreadable/unindexed roots or symlink escape do not establish absence.

Global include hooks and external include URLs are outside this rule.

```mermaid
flowchart LR
    H[doctype_js registration] --> P[Owning app package]
    P --> A[public/js/main.js]
    H --> V{Safe relative path?}
    V -->|No| X[Invalid path; no read]
    V -->|Yes| I[Same-app asset index]
    I --> E[Exists or proven absent or unknown]
```

**Source and rationale:** [Hooks — Override Form Scripts](https://docs.frappe.io/framework/user/en/python-api/hooks) documents `doctype_js` with package-relative `public/js/...` paths. `main.js` is a custom illustrative existing file. The extension’s authorized same-app lookup and traversal restrictions are its safety policy.

**What changes:** `public/js/mian.js` → **`public/js/main.js`** — use the asset that actually exists in the owning package.

<details>
<summary>View original code</summary>

**Before** — the owning package contains `public/js/main.js`, not `mian.js`.

```python
doctype_js = {"Sales Invoice": "public/js/mian.js"}
```

</details>

**After**

```python
doctype_js = {"Sales Invoice": "public/js/main.js"}
```

Do not select a similarly named file from another app, manufacture a URL or create a file just to clear a diagnostic.

### Applicability

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-HK-013` | `asset-path` | HOOKS | all | hooks-file | any | — |

### Quick actions and suppression

Reviewed `replace-asset` choice only from the complete same-app authorized index, for the appropriate JS asset and exact writable literal. External URLs, traversal, absolute/drive/UNC escape, denied or unknown root and shared origin block the edit. No file creation. Use `frappe-ignore: FR-HK-013` at the matching anchor described below, or configure the rule via [policy](../configuration.md).

<a id="fr-hk-014"></a>
## Opaque hook expression (FR-HK-014)

**Default:** Information · enabled · configurable.

**Current behavior:** Retain opaque static evaluator region as incomplete coverage information, not invalid hook. Exact supported tuple/literal contribution is not opaque; no runtime execution.

### Applicability

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-HK-014` | `opaque-expression` | HOOKS | all | hooks-file | any | — |

### Examples and limits

**Matching case:** Bounded unsupported factory expression yields info and lost dependent coverage.

**Nonmatching or legitimate case:** Supported static tuple, literal map and resolvable import per existing evaluator.

**Unknown context:** Unresolved dynamic contribution remains unknown; no negative existence claim.

### Quick actions and suppression

Review only. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/__init__.py` lines 1603–1622 (SHA-256 `ff23edde8e2addfb58625a51d4fadfb60428037b92ce26302bc3d538ecc1c860`).
- `erpnext-version-15/erpnext/hooks.py` lines 622–630 (SHA-256 `2d8c84a27c2575903140e0b15b28616babb5dab6ca80dc315d84d3239a358033`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [Hooks — CRUD Events](https://docs.frappe.io/framework/user/en/python-api/hooks)

<a id="fr-hk-015"></a>
## Controller replacement policy (FR-HK-015)

**Default:** Warning · disabled (opt-in) · configurable.

**Current behavior:** Retain exact upstream verified controller-replacement declaration as an optional maintenance-policy check; message says controller replacement is intentional-supported review, not invalid. HK-007/008 retain independent wrong-kind/conflict detection. Never treat v16 mixin as available in v15.

### Applicability

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-HK-015` | `override-policy` | HOOKS | hooks-file | hooks-file | any | `override-doctype-class` |

### Examples and limits

**Matching case:** Opted-in verified single override emits review warning.

**Nonmatching or legitimate case:** ERPNext Address override silent by default; wrong-kind/conflict separately checked.

**Unknown context:** Unknown registry/ownership => partial when enabled.

**Additional verification examples:**

- ERPNext override Address silent with default disabled; explicit enable yields maintenance review (not runtime defect). Independently invalid class and two effective overriding apps continue to HK-007/008. v15 no unsupported extend_doctype_class suggestion.

### Quick actions and suppression

No automatic hook/mixin migration. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `E:erpnext/hooks.py:47` — supplied v15 source snapshot.
- `E:erpnext/accounts/custom/address.py:14-20` — supplied v15 source snapshot.

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [Hooks — Override DocType Class and Extend DocType Class](https://docs.frappe.io/framework/user/en/python-api/hooks)
- [upstream file](https://github.com/frappe/semgrep-rules/blob/develop/rules/hooks.yml)

<a id="fr-hk-016"></a>
## Invalid controller lifecycle method (FR-HK-016)

**Default:** Information · disabled (opt-in) · configurable.

**Current behavior:** Optional structural after_save naming review on verified controller; do not claim invalid method. Exclude verified independent invocation/custom registration; no invented lifecycle intent. Default disabled because method name alone cannot prove defect.

### Applicability

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-HK-016` | `after-save` | PYTHON | all | any | any | `frappe-after-save-controller-hook` |

### Examples and limits

**Matching case:** Opt-in verified controller method named after_save with no independently proven alternative role => review only.

**Nonmatching or legitimate case:** Ordinary helper with actual independent invocation or valid lifecycle method excluded.

**Unknown context:** Unknown controller binding => partial when enabled.

### Quick actions and suppression

No rename or relocation. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/model/document.py` lines 1294–1358 (SHA-256 `85c3c263cccbf3f7287e825067bd91591dd83865d89c13c7a223c752e8130140`).
- `frappe-version-15/frappe/core/doctype/user/user.py` lines 230–244 (SHA-256 `857f60d0123bb89705bf7306712f5f38639fea09ac70e98c95fe7b5454f1d3cf`).
- `erpnext-version-15/erpnext/accounts/doctype/sales_invoice/sales_invoice.py` lines 518–526 (SHA-256 `330e873cd1e596aa31e33bbc107f7ab0797ca6020499e8ac3fecb0abf1ca6f33`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [Upstream correctness rule](https://github.com/frappe/semgrep-rules/blob/develop/rules/frappe_correctness.yml)
- [controller hooks table](https://docs.frappe.io/framework/user/en/basics/doctypes/controllers)

## Suppression anchors and independent findings

A target diagnostic is associated with the actual local registration use; suppression attaches to its enclosing key/value pair, list item or scalar assignment. A name/event/frequency diagnostic is attached to the owning assignment or nested key/value pair, not the target declaration. HK-014 attaches to the actual opaque assignment or mutation. HK-015 uses the assignment anchor; HK-016 uses the actual method declaration start.

A conflict with no proven effective local list entry uses the local map key/pair. Exact parser comment tokens are required; a string containing a directive is not a suppression.

See the [FR-HK-001 occurrence example](#fr-hk-001). For HK-015 and HK-016, the exact upstream selectors in their applicability tables can also be used with `nosemgrep`. See [inline suppression rules](../configuration.md) for the full grammar and policy limits. Prefer correcting code; suppress only deliberate, documented exceptions.

## Quick-action safety

Only the four specifically allocated hook action providers can propose hook-specific changes. All other hook rules provide review/navigation and conditional shared policy/guidance actions. An executable edit requires current exact source, proof of the selected target/key and complete prospective safety for affected contributions; recovered-proven findings do not themselves authorize edits. An indexed choice is never silently auto-selected. Unknown or stale facts, incomplete affected scope, unsupported host capability and unauthorized access withhold executable actions.

A manual correction shown in this guide is not a promise that the corresponding automated action is available.

## Further reading

- [Diagnostic reference](../README.md)
- [Configuration and suppression](../configuration.md)
- [DocType and field diagnostics](doctype.md)
- [API availability and callable diagnostics](api.md)
- [Registry guide](../../registry.md)
- [Developer guide](../../dev.md)

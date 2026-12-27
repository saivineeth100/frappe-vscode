# Transaction diagnostics

[Quick actions and reviewed fixes](../quick-actions.md)

Frappe normally manages the database transaction for the surrounding request or job. Document lifecycle callbacks, background jobs and external effects need to respect that boundary. A premature commit can break atomicity; a later in-memory assignment may not be persisted; a background job can start before the originating changes are visible. An external HTTP request or email can escape a transaction that subsequently rolls back.

## Rules in this category

- [FR-TX-001 — Manual database commit](#fr-tx-001)
- [FR-TX-002 — Unpersisted post-save mutations](#fr-tx-002)
- [FR-TX-003 — Enqueue before commit](#fr-tx-003)
- [FR-TX-004 — Transaction-hook side effects](#fr-tx-004)

## Transaction boundaries

```mermaid
flowchart TD
    R[Request or background job] --> T[Framework-managed transaction]
    T --> W[Document writes and lifecycle hooks]
    W --> E{Transaction outcome}
    E -->|Success| C[Commit changes]
    E -->|Failure| B[Roll back uncommitted changes]
    C --> A[Verified after-commit callbacks and deferred jobs]
    W -.-> M[Premature manual commit]
    W -.-> H[Immediate external HTTP or email]
    W -.-> J[Job with unclear timing]
    M --> X[Review transaction boundary]
    H --> Y[External effect may survive rollback]
    J --> Z[Job may see stale data]
```

This diagram summarizes the [Frappe database transaction model](https://docs.frappe.io/framework/user/en/api/database#database-transaction-model) for successful write requests and ordinary background jobs. It is not the transaction model for every call: GET does not implicitly commit, and handling an exception transfers rollback responsibility to the application. The [transaction callback API](https://docs.frappe.io/framework/user/en/api/database#database-transaction-hooks) is documented from v15. The static rules do not execute any of these operations.

<a id="fr-tx-001"></a>
## Manual database commit (FR-TX-001)

**Default:** Warning · enabled · configurable.

**Current behavior:** Retain native lifecycle/event and upstream commit supports only when actual bound zero-arg commit in proven framework-owned transaction; known explicit owner/CLI/batch/maintenance boundary excluded. No generic owner inferred from path. General branch must also prove owner, so structural upstream deviation recorded.

### Applicability

See the category applicability matrix above.

### Examples and limits

**Matching case:** Synthetic framework-managed event commit splitting transaction.

**Nonmatching or legitimate case:** CLI deliberate commit, explicit maintenance boundary, valid approved exemptions.

**Unknown context:** Unknown owner/context => partial; no action.

### Quick actions and suppression

remove-manual-commit requires control-flow, ownership, suite validity and effect equivalence review; no universal removal. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/commands/utils.py` lines 170–184 (SHA-256 `ac317fec946c752d51bdb543676bfbbe430f54a5aae9bf80a71928a86839224f`).
- `frappe-version-15/frappe/handler.py` lines 126–132 (SHA-256 `f6cd8e243a123fa7129470fa90305fb7de516e56744ae8d9f1aacef6e6101a1f`).
- `frappe-version-15/frappe/app.py` lines 445–459 (SHA-256 `b64896c4573d2df3b8d288df7ae4a3446dd3ee5c5ed4478ecb36ccce41f516fe`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [Frappe database transaction model](https://docs.frappe.io/framework/user/en/api/database#database-transaction-model)
- [Frappe Semgrep correctness rules — `frappe-manual-commit`](https://github.com/frappe/semgrep-rules/blob/develop/rules/frappe_correctness.yml)
- [v16 migration guide](https://github.com/frappe/frappe/wiki/Migrating-to-version-16#frappedbcommit-is-not-supported-from-document-hooks)
- [controller hook table](https://docs.frappe.io/framework/user/en/basics/doctypes/controllers#controller-hooks)
- [REST API](https://docs.frappe.io/framework/user/en/api/rest)
- [transaction model](https://docs.frappe.io/framework/user/en/api/database#database-transaction-model)
- [Frappe translation rules](https://docs.frappe.io/framework/user/en/translations)
- [CRUD event registration and `(doc, method=None)` signature](https://docs.frappe.io/framework/user/en/python-api/hooks#crud-events)
- [documented `frappe.db.set_value` API](https://docs.frappe.io/framework/user/en/api/database#frappedbset_value)
- [background job API](https://docs.frappe.io/framework/user/en/api/background_jobs)
- [ERPNext setup/install.py](https://github.com/frappe/erpnext/blob/develop/erpnext/setup/install.py)

<a id="fr-tx-002"></a>
## Unpersisted post-save mutations (FR-TX-002)

**Default:** Error · enabled · configurable.

Assignments to an in-memory document after its normal write do not by themselves demonstrate persistence. The [Frappe controller lifecycle](https://docs.frappe.io/framework/user/en/basics/doctypes/controllers#controller-hooks) establishes the timing; [ERPNext issue #33252](https://github.com/frappe/erpnext/issues/33252) records actual correctness concerns from post-submit, post-insert and post-update mutations. Upstream [Semgrep correctness rules](https://github.com/frappe/semgrep-rules/blob/develop/rules/frappe_correctness.yml) `frappe-modifying-but-not-comitting` and `frappe-modifying-but-not-comitting-other-method` explicitly flag this concern. The extension reviews supported mutation and persistence paths in `on_submit`, `on_cancel`, `after_insert`, `on_update` and `on_update_after_submit`; it does not claim to prove actual database contents.

### Direct-mutation

**Scenario:** a custom `custom_processed` stored field on Sales Order must reflect a completed submission operation. The value is set in `on_submit`; if it must be determined after the normal write, a deliberate direct field write can persist it. See [Document API — `doc.db_set`](https://docs.frappe.io/framework/user/en/api/document#docdb_set) and the direct-mutation Semgrep rule above.

**What changes:** Add **`self.db_set("custom_processed", self.custom_processed)`** after the assignment, only for the reviewed persistence intent.

<details>
<summary>View original code</summary>

**Before**

```python
class SalesOrder(Document):
    def on_submit(self):
        self.custom_processed = 1
```

</details>

**After**

```python
class SalesOrder(Document):
    def on_submit(self):
        self.custom_processed = 1
        self.db_set("custom_processed", self.custom_processed)
```

These controller excerpts use `Document` from `frappe.model.document`. The documented `db_set` API directly writes the field and bypasses controller validations; the [controller hook table](https://docs.frappe.io/framework/user/en/basics/doctypes/controllers#controller-hooks) also documents that `on_change` can run for `db_set`. This example is appropriate only for a deliberately designed direct write.

When the field can be computed before submission, `before_submit` is the documented earlier phase and avoids the extra write. Do not move operations across lifecycle phases when their business dependencies require the later phase. Neither correction is an automated fix.

A write to another field, a write of a different value, persistence before the mutation or persistence only on some successful exits does not establish discharge for the outstanding mutation.

```mermaid
flowchart TD
    A[Direct self.field assignment] --> P[Pending mutation]
    P --> Q{Later operation on same receiver}
    Q -->|Verified same field and value db_set| D[Discharged]
    Q -->|Verified save covers field| D
    Q -->|Later same-field assignment| S[Supersede previous obligation]
    S --> P
    Q -->|Wrong field or value| N[Pending]
    Q -->|Unsupported flow or unknown effect| U[Unknown]
    N --> X{Supported normal exit}
    X -->|Pending at exit| F[Review diagnostic]
    U --> I[Incomplete coverage if no proven pending path]
    D --> C[No pending obligation for this path]
```

All relevant reachable successful exits matter. A proven abort path does not establish a pending normal exit. The check considers bounded flow and immutable or proven value identities rather than running the method. Unknown conditions can expose a supported pending path, but an entirely unknown analysis does not justify a definite error.

The direct branch matches simple `self.field = value` assignments with a stable first ordinary `self` parameter and an exact lifecycle name. It excludes the `ignore_linked_doctypes` and `status_updater` attribute prefixes. Nested deferred code, augmented assignments, tuple/subscript targets and unrelated method names are outside this branch. A standalone function with the matching structural shape can be reviewed; a controller proof is not an extra prerequisite.

### Helper-mutation

**Scenario:** the same custom stored field is assigned in an ordinary same-class helper called by `on_submit`. [ERPNext issue #33252](https://github.com/frappe/erpnext/issues/33252) includes actual helper-based mutation findings, and upstream `frappe-modifying-but-not-comitting-other-method` recognizes a helper `db_set` write as an exception.

**What changes:** Add **`self.db_set("custom_processed", self.custom_processed)`** in `mark_processed()` after the assignment, only for the reviewed persistence intent.

<details>
<summary>View original code</summary>

**Before**

```python
class SalesOrder(Document):
    def on_submit(self):
        self.mark_processed()

    def mark_processed(self):
        self.custom_processed = 1
```

</details>

**After**

```python
class SalesOrder(Document):
    def on_submit(self):
        self.mark_processed()

    def mark_processed(self):
        self.custom_processed = 1
        self.db_set("custom_processed", self.custom_processed)
```

The [Document API](https://docs.frappe.io/framework/user/en/api/document#docdb_set) supports the explicit same-field write; the same validation and `on_change` caveats as the direct branch apply. Review the business logic before adding a write. The helper branch follows a directly owned zero-argument `self.helper()` call from the exact lifecycle methods into the effective same-class declaration, regardless of whether it appears before or after the caller. It is not a recursive or inherited call-graph search.

It deliberately does not inherit the direct branch's ignored-attribute exclusions.

```mermaid
flowchart LR
    H[Lifecycle method] --> K[Direct self.helper call]
    K --> M[Same-class helper mutation]
    M --> V{Helper persistence}
    V -->|Verified same field and value db_set| D[Discharged]
    V -->|Pending at return| R[Return to caller]
    R --> S{Verified caller save on all relevant paths}
    S -->|Yes| D
    S -->|Supported missing path| F[Review finding]
    V -->|Helper save alone| T[Structural review]
    R -->|Caller db_set alone| T
```

The helper branch preserves the upstream-specific distinction: helper `db_set` with exact field/value proof or a verified caller `save()` covering all relevant continuing paths may exclude a finding. A helper `save()` alone or caller `db_set()` alone remains a structural review case. These findings do **not** assert that those operations cannot persist the mutation. Multiple helper call sites can support a single finding at the assignment; related locations identify each relevant caller.

Unknown dispatch or unsupported flow yields partial coverage rather than invented writes.

**Quick action:** no specific executable mutation rewrite is approved. Review the relevant assignment, callers and persistence timing manually. Do not insert a save, remove the mutation, or automatically introduce `db_set`; recursion, side effects and changed transaction semantics may result.

**Suppression:** the assignment start is the anchor, and the field identifier is highlighted; for the helper branch, anchor the helper assignment rather than the caller. `frappe-ignore: FR-TX-002` suppresses canonical support at that anchor. `nosemgrep: frappe-modifying-but-not-comitting` and `nosemgrep: frappe-modifying-but-not-comitting-other-method` select the direct and helper branches respectively. Independent support may survive.

<a id="fr-tx-003"></a>
## Enqueue before commit (FR-TX-003)

**Default:** Information · enabled · configurable.

**Current behavior:** Retain upstream structural timing review for actual bound enqueue/ enqueue_doc only, within existing method scope and timing exemptions; honor pinned actual synchronous/after-commit semantics, migration behavior; structural-unbound may not produce resolved risk. No asserted uncommitted dependency from shape.

### Applicability

See the category applicability matrix above.

### Examples and limits

**Matching case:** Known dependent async job lacking flag produces info, user may raise severity.

**Nonmatching or legitimate case:** now=True or is_async=False; explicit timing flag; unrelated unbound helper excluded.

**Unknown context:** Dynamic flags, migration mode or consumer dependency => partial or action withheld; no dataflow added.

### Quick actions and suppression

enqueue-after-commit only proved relevant pending writes, dependent async consumer and intended timing, no explicit false or unknown kwargs; otherwise guidance. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/utils/background_jobs.py` lines 110–172 (SHA-256 `50d3a3a2f94b81d5688c351f8e4579bc484c45e835f95767c14115685392d43b`).
- `frappe-version-15/frappe/core/doctype/user/user.py` lines 230–244 (SHA-256 `857f60d0123bb89705bf7306712f5f38639fea09ac70e98c95fe7b5454f1d3cf`).
- `erpnext-version-15/erpnext/utilities/bulk_transaction.py` lines 45–57 (SHA-256 `3e1b4750493c1909cf5d518852d716a3018118c14fd31ce46f69306d0a1873ed`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [background job API](https://docs.frappe.io/framework/user/en/api/background_jobs)
- [upstream rule `frappe-enqueue-without-after-commit`](https://github.com/frappe/semgrep-rules/blob/develop/rules/frappe_correctness.yml)
- [framework implementation](https://github.com/frappe/frappe/blob/develop/frappe/utils/background_jobs.py)

<a id="fr-tx-004"></a>
## Transaction-hook side effects (FR-TX-004)

**Default:** Warning · enabled · configurable.

External side effects cannot generally be undone by a database rollback. Sending a message or making an HTTP request during `on_update` or `on_submit` can expose a change that has not yet committed. Design deferred effects with appropriate retry and idempotency behavior for the business operation.

### Hook-side-effect

**Scenario:** a custom integration notifies an external fulfillment service of a submitted Sales Order. The requirement is to send the notification only after successful commit; the order submission does not depend on an immediate response from that service. Frappe’s [integration helper source](https://github.com/frappe/frappe/blob/develop/frappe/integrations/utils.py) implements `make_post_request` as a synchronous HTTP request. The [database transaction hooks documentation](https://docs.frappe.io/framework/user/en/api/database#database-transaction-hooks) describes deferring non-database effects until commit (introduced in v15).

**Before**

Immediate HTTP request.

```python
from frappe.integrations.utils import make_post_request
from frappe.model.document import Document

class SalesOrder(Document):
    def on_submit(self):
        make_post_request(
            "https://fulfillment.example.com/orders",
            json={"order": self.name},
        )
```

**After**

Register an after-commit callback (v15+).

```python
import frappe
from frappe.integrations.utils import make_post_request
from frappe.model.document import Document

class SalesOrder(Document):
    def on_submit(self):
        order_name = self.name
        frappe.db.after_commit.add(
            lambda: make_post_request(
                "https://fulfillment.example.com/orders",
                json={"order": order_name},
            )
        )
```

This is a source-derived application of the documented transaction callback API, not a copied Frappe controller. The example endpoint is a placeholder for an app-controlled integration destination. The callback captures the order identifier and defers the actual HTTP call. The callback is not a durable queue or an exactly-once delivery guarantee; a reviewed deferred background job can be more appropriate for durable retries.

Frappe's [webhook implementation](https://github.com/frappe/frappe/blob/develop/frappe/integrations/doctype/webhook/webhook.py) provides a real reference for HTTP delivery, request logging and retry scheduling; it is not an assertion that every webhook has the same transaction timing.

**Email distinction:** do not infer immediate delivery merely from `frappe.sendmail` or even `now=True`. Frappe's [v16 migration notes](https://github.com/frappe/frappe/wiki/Migrating-to-version-16) document removal of an implicit transaction commit, while the inspected [current email implementation](https://github.com/frappe/frappe/blob/develop/frappe/email/__init__.py) uses an after-commit callback for its `now` path. This is why the native extension check must establish the actual version's deferral semantics rather than label all email calls unsafe. The upstream sources justify the design guidance; no new detector predicate or version gate is introduced.

Passing a callable reference or lambda body is different from passing an eagerly evaluated call such as `frappe.db.after_commit.add(frappe.sendmail(...))`: the latter performs the effect while evaluating the registration argument.

```mermaid
sequenceDiagram
    participant H as Lifecycle hook
    participant DB as Database transaction
    participant Q as Deferred job or callback
    participant E as External service
    H->>DB: Record document changes
    H->>Q: Register verified after-commit work
    alt Transaction succeeds
        DB->>DB: Commit
        DB-->>Q: Release deferred work
        Q->>E: Send HTTP request or email
    else Transaction fails
        DB->>DB: Rollback
        Note over Q: Work must respect the verified commit contract
    end
```

**When reported:** a proven immediate HTTP/email effect directly owned by a controller `on_update` or `on_submit`, or an effective registered handler for either event. Verified aliases and the approved HTTP/email API families are recognized: `frappe.sendmail`, verified `frappe.utils.email_lib.sendmail`, supported `requests` and `httpx` request methods, `urllib.request.urlopen`, and verified Frappe integration request helpers. Recognized `requests.Session` or `httpx.Client` methods require receiver-origin proof. Exact families and supported runtime contracts constrain the check; similar method names or arbitrary helpers do not prove an effect. Known deferred-only email behavior is exempt only with verified after-commit semantics, not merely a queueing flag. A deferred callback body is not itself directly executed in the registration call. An eagerly evaluated argument is. Direct awaited calls can qualify. Unverified identity or deferral cannot establish a safe exemption; plausible unknown candidates produce partial coverage. This rule is distinct from enqueue timing and endpoint HTTP-method policy.

**Quick action:** no specific executable action. Review the transaction boundary, callback capture, job availability, retries and idempotency. No automatic callback movement, lambda/closure rewrite or enqueue insertion.

**Suppression:** actual call-start anchor, callee highlighted. Canonical `frappe-ignore: FR-TX-004` is supported; there is no upstream selector for this branch.

## Exact applicability declarations

The following declaration table is the permanent reference for intrinsic branch applicability. `all` is unrestricted within authorized Python sources; other path profiles follow the exact definitions in [configuration](../configuration.md). `any` does not remove the branch-specific binding and ownership proof described above.

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-TX-001` | `controller-commit` | PYTHON | all | any | any | — |
| `FR-TX-001` | `event-handler-commit` | PYTHON | all | any | any | — |
| `FR-TX-001` | `general-commit` | PYTHON | not-patch-demo | any | any | `frappe-manual-commit` |
| `FR-TX-002` | `direct-mutation` | PYTHON | all | any | any | `frappe-modifying-but-not-comitting` |
| `FR-TX-002` | `helper-mutation` | PYTHON | all | any | any | `frappe-modifying-but-not-comitting-other-method` |
| `FR-TX-003` | `enqueue-timing` | PYTHON | not-test | any | any | `frappe-enqueue-without-after-commit` |
| `FR-TX-004` | `hook-side-effect` | PYTHON | all | any | any | — |

## Source provenance and example boundaries

The external links above identify the specific framework API or upstream rule supporting each recommended pattern. The supplied Semgrep snapshot used to define the extension's detector contracts is `81a6e3d47a328249e8ddf04c586e493dd5553002`; the public repository link points to its moving `develop` branch, not a claim of byte-identical remote history. Native lifecycle and external-effect checks are extension policies derived from the documented transaction behavior. They are not additional official Frappe Semgrep rules.

Examples illustrate the described custom app context; runtime behavior and prospective edit safety still require version-specific verification.

## Related documentation

- [Configuration and suppression](../configuration.md)
- [Hook diagnostics](hooks.md)
- [API and callable diagnostics](api.md)
- [DocType and field diagnostics](doctype.md)
- [Diagnostics reference](../README.md)
- [Developer guide](../../dev.md)

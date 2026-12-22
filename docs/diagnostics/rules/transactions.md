# Transactions and background jobs

[User guide](../../index.md) · [All diagnostics](../README.md) · [Settings](../configuration.md) · [Quick fixes](../quick-actions.md)

Read the explanation and example for the diagnostic code in your editor. Examples assume the named APIs and metadata are available in the relevant version.

## On this page

- [FR-TX-001 — Manual commit in a framework-owned transaction](#fr-tx-001)
- [FR-TX-002 — Post-save changes not persisted](#fr-tx-002)
- [FR-TX-003 — Background job timing review](#fr-tx-003)
- [FR-TX-004 — External side effects during transaction hooks](#fr-tx-004)

<a id="fr-tx-001"></a>
## Manual commit in a framework-owned transaction (FR-TX-001)

**Severity:** Warning · **Default:** On

### Why this appears

A manual commit can prevent the surrounding operation from rolling back atomically.

### What to check or change

Review a `frappe.db.commit()` inside a verified document lifecycle transaction. A deliberate transaction owner in a maintenance job is not the same situation. Do not simply remove a commit without checking effects.

Further reading: [Frappe database transaction model](https://docs.frappe.io/framework/user/en/api/database#database-transaction-model) · [v16 migration guide](https://github.com/frappe/frappe/wiki/Migrating-to-version-16#frappedbcommit-is-not-supported-from-document-hooks) · [controller hook table](https://docs.frappe.io/framework/user/en/basics/doctypes/controllers#controller-hooks).

**Quick fixes (when available):** [Remove manual commit](../quick-actions.md#remove-manual-commit). Review before applying.

<a id="fr-tx-002"></a>
## Post-save changes not persisted (FR-TX-002)

**Severity:** Error · **Default:** On

### Why this appears

An in-memory field change after the normal document write may not reach the database.

### What to check or change

If a post-save method assigns `self.status`, check whether that update is actually persisted. Choose the appropriate lifecycle point or persistence operation after considering recursion, events and transaction behavior.

Further reading: [Frappe controller lifecycle](https://docs.frappe.io/framework/user/en/basics/doctypes/controllers#controller-hooks) · [ERPNext issue #33252](https://github.com/frappe/erpnext/issues/33252) · [Document API — `doc.db_set`](https://docs.frappe.io/framework/user/en/api/document#docdb_set).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-tx-003"></a>
## Background job timing review (FR-TX-003)

**Severity:** Information · **Default:** On

### Why this appears

A job queued before the surrounding transaction commits may read data before it is available. The notice is about timing, not proof of a race.

### What to check or change

If a job needs the just-saved record, consider the verified `enqueue_after_commit=True` option. Synchronous execution or jobs independent of the transaction may have different requirements.

Further reading: [background job API](https://docs.frappe.io/framework/user/en/api/background_jobs) · [framework implementation](https://github.com/frappe/frappe/blob/develop/frappe/utils/background_jobs.py).

**Quick fixes (when available):** [Enqueue after commit](../quick-actions.md#enqueue-after-commit). Review before applying.

<a id="fr-tx-004"></a>
## External side effects during transaction hooks (FR-TX-004)

**Severity:** Warning · **Default:** On

### Why this appears

External effects may survive even if the database changes roll back.

### What to check or change

If `on_update` sends an email or makes an HTTP request, consider an appropriate after-commit operation with retries and idempotency. Review the business requirements rather than moving the call mechanically.

Further reading: [integration helper source](https://github.com/frappe/frappe/blob/develop/frappe/integrations/utils.py) · [database transaction hooks documentation](https://docs.frappe.io/framework/user/en/api/database#database-transaction-hooks) · [webhook implementation](https://github.com/frappe/frappe/blob/develop/frappe/integrations/doctype/webhook/webhook.py).

**Quick fix:** Review manually; settings actions may be available.

---

[Back to all diagnostics](../README.md)

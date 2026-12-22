# Patches

[User guide](../../index.md) · [All diagnostics](../README.md) · [Settings](../configuration.md) · [Quick fixes](../quick-actions.md)

Read the explanation and example for the diagnostic code in your editor. Examples assume the named APIs and metadata are available in the relevant version.

## On this page

- [FR-PT-001 — Invalid registered patch](#fr-pt-001)
- [FR-PT-002 — Duplicate patch registration](#fr-pt-002)
- [FR-PT-003 — Possible unregistered patch module](#fr-pt-003)
- [FR-PT-004 — Invalid patch entry syntax](#fr-pt-004)

<a id="fr-pt-001"></a>
## Invalid registered patch (FR-PT-001)

**Severity:** Error · **Default:** On

### Why this appears

A registered patch must resolve to a usable patch target.

### What to check or change

Check a dotted module path in `patches.txt` and whether its required `execute` function exists. Confirm the intended patch before creating or correcting a file.

Further reading: [Frappe deployment migration guide](https://docs.frappe.io/framework/user/en/guides/deployment/migrations) · [v15 handler](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/modules/patch_handler.py) · [`execute_patch` in the v16 handler](https://raw.githubusercontent.com/frappe/frappe/version-16/frappe/modules/patch_handler.py).

**Quick fixes (when available):** [Scaffold patch](../quick-actions.md#scaffold-patch). Review before applying.

<a id="fr-pt-002"></a>
## Duplicate patch registration (FR-PT-002)

**Severity:** Warning · **Default:** On

### Why this appears

A patch registration appears more than once under the applicable registration identity.

### What to check or change

Review the actual phase and suffix before removing an apparent duplicate. A suffix or other registration identity may intentionally distinguish executions.

Further reading: [database migrations reference, Patch execution order](https://docs.frappe.io/framework/user/en/database-migrations) · [v15 handler](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/modules/patch_handler.py) · [v16 handler's `parse_as_configfile`](https://raw.githubusercontent.com/frappe/frappe/version-16/frappe/modules/patch_handler.py).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-pt-003"></a>
## Possible unregistered patch module (FR-PT-003)

**Severity:** Information · **Default:** Off (opt-in)

### Why this appears

Optional reminder that an owned patch module with an `execute` function has no matching verified registration.

### What to check or change

If a new migration module is meant to run, confirm the intended registration and phase. An `execute` function alone does not establish that a module should run as a patch.

Further reading: [database migrations reference, Writing a patch and Post-Model sync patches](https://docs.frappe.io/framework/user/en/database-migrations) · [v16 handler](https://raw.githubusercontent.com/frappe/frappe/version-16/frappe/modules/patch_handler.py).

**Quick fixes (when available):** [Register patch](../quick-actions.md#register-patch). Review before applying.

<a id="fr-pt-004"></a>
## Invalid patch entry syntax (FR-PT-004)

**Severity:** Error · **Default:** On

### Why this appears

The patch section or entry does not follow the supported patch-file grammar.

### What to check or change

Check a misspelled section such as `[post_model_syncc]` against `[post_model_sync]`. Use the intended phase and preserve valid inline or suffix-based registrations.

Further reading: [v15 patch handler's `PatchType` and `parse_as_configfile`](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/modules/patch_handler.py) · [Frappe's documented sectioned format](https://docs.frappe.io/framework/user/en/database-migrations) · [v16 handler's module documentation and `execute_patch`](https://raw.githubusercontent.com/frappe/frappe/version-16/frappe/modules/patch_handler.py).

**Quick fixes (when available):** [Correct patch section](../quick-actions.md#correct-patch-section). Review before applying.

---

[Back to all diagnostics](../README.md)

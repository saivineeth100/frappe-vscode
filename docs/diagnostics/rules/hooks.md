# Hooks and controllers

[User guide](../../index.md) · [All diagnostics](../README.md) · [Settings](../configuration.md) · [Quick fixes](../quick-actions.md)

Read the explanation and example for the diagnostic code in your editor. Examples assume the named APIs and metadata are available in the relevant version.

## On this page

- [FR-HK-001 - Unresolved hook target](#fr-hk-001)
- [FR-HK-002 - Permission query handler signature](#fr-hk-002)
- [FR-HK-003 - Permission handler signature](#fr-hk-003)
- [FR-HK-004 - Document event handler signature](#fr-hk-004)
- [FR-HK-005 - Unknown document event](#fr-hk-005)
- [FR-HK-006 - Website or social hook signature](#fr-hk-006)
- [FR-HK-007 - Wrong override or mixin target](#fr-hk-007)
- [FR-HK-008 - Conflicting app overrides](#fr-hk-008)
- [FR-HK-009 - Override target is not whitelisted](#fr-hk-009)
- [FR-HK-010 - Unrecognized hook name review](#fr-hk-010)
- [FR-HK-011 - Unknown scheduler event](#fr-hk-011)
- [FR-HK-012 - Deprecated hook or event](#fr-hk-012)
- [FR-HK-013 - Missing hook asset](#fr-hk-013)
- [FR-HK-014 - Hook expression could not be checked](#fr-hk-014)
- [FR-HK-015 - Controller replacement review](#fr-hk-015)
- [FR-HK-016 - Controller lifecycle method naming review](#fr-hk-016)

<a id="fr-hk-001"></a>
## Unresolved hook target (FR-HK-001)

**Severity:** Error · **Default:** On

### Why this appears

A registered Python hook points to a target that cannot be found in the available app source.

### What to check or change

Check `my_app.events.validate` in `hooks.py` against the actual module and function. A missing dependency or incomplete workspace is not proof that the target is invalid.

Further reading: [Hooks - Install Hooks](https://docs.frappe.io/framework/user/en/python-api/hooks) · [Bench commands](https://docs.frappe.io/framework/user/en/bench/frappe-commands).

**Quick fixes (when available):** [Replace hook target](../quick-actions.md#replace-hook-target). Review before applying.

<a id="fr-hk-002"></a>
## Permission query handler signature (FR-HK-002)

**Severity:** Error · **Default:** On

### Why this appears

The permission query handler must accept the arguments actually passed by your Frappe version.

### What to check or change

In verified v15, the call supplies the user positionally and may forward `doctype`. A compatible function need not name its first parameter `user`. Check the actual call, not a rigid signature template.

Further reading: [Hooks - Modify List Query](https://docs.frappe.io/framework/user/en/python-api/hooks).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-hk-003"></a>
## Permission handler signature (FR-HK-003)

**Severity:** Error · **Default:** On

### Why this appears

The permission hook must accept the actual arguments sent by the framework.

### What to check or change

In verified v15, the framework forwards supported keywords from `doc`, `ptype`, `user` and `debug`. Do not rename `ptype` to `permission_type` simply to satisfy a style rule. A compatible signature alone does not guarantee correct permission logic.

Further reading: [official Document Permissions hook documentation](https://docs.frappe.io/framework/user/en/python-api/hooks) · [Frappe issue #27042](https://github.com/frappe/frappe/issues/27042) · [v16 migration guide](https://github.com/frappe/frappe/wiki/Migrating-to-version-16).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-hk-004"></a>
## Document event handler signature (FR-HK-004)

**Severity:** Error · **Default:** On

### Why this appears

Check that a `doc_events` handler accepts the arguments for the registered event.

### What to check or change

In verified v15, a normal document event passes the document and method as positional arguments. For example, `def validate(doc, method=None):` can accept those two arguments. Other event-specific calls need their own verification.

Further reading: [Hooks - CRUD Events](https://docs.frappe.io/framework/user/en/python-api/hooks).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-hk-005"></a>
## Unknown document event (FR-HK-005)

**Severity:** Warning · **Default:** On

### Why this appears

Check the event name against the lifecycle events supported in your framework version.

### What to check or change

If you meant the standard `on_update` event, correct a misspelling such as `on_updte`. Do not rename a custom event without checking its registration and callers.

Further reading: [Hooks - CRUD Events](https://docs.frappe.io/framework/user/en/python-api/hooks) · [controller lifecycle table](https://docs.frappe.io/framework/user/en/basics/doctypes/controllers).

**Quick fixes (when available):** [Replace hook key](../quick-actions.md#replace-hook-key). Review before applying.

<a id="fr-hk-006"></a>
## Website or social hook signature (FR-HK-006)

**Severity:** Error · **Default:** On

### Why this appears

Check the arguments a website hook really receives. Social-login hook verification is incomplete for the supplied v15 source.

### What to check or change

In verified v15, website-context and website-cache hooks receive one positional argument. The cache path can be `None`. The rule does not establish a social-login signature without evidence.

Further reading: [Hooks - Website Context](https://docs.frappe.io/framework/user/en/python-api/hooks) · [Frappe OAuth implementation](https://github.com/frappe/frappe/blob/develop/frappe/utils/oauth.py).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-hk-007"></a>
## Wrong override or mixin target (FR-HK-007)

**Severity:** Error · **Default:** On

### Why this appears

A registered controller override or extension must point to the kind of Python target required by the installed version.

### What to check or change

Check whether the override path resolves to the intended class rather than a function or unrelated object. Verify version support before choosing a different hook.

Further reading: [Hooks - Extend DocType Class](https://docs.frappe.io/framework/user/en/python-api/hooks).

**Quick fixes (when available):** [Replace hook target](../quick-actions.md#replace-hook-target). Review before applying.

<a id="fr-hk-008"></a>
## Conflicting app overrides (FR-HK-008)

**Severity:** Warning · **Default:** On

### Why this appears

Two apps can replace the same controller or whitelisted method. Review their interaction; an override winner depends on verified app order.

### What to check or change

If both apps replace the Customer controller, examine the active site's app order and whether both behaviors are required. Do not assume which one wins when order is unknown.

Further reading: [Hooks - conflict resolution and Extend DocType Class](https://docs.frappe.io/framework/user/en/python-api/hooks).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-hk-009"></a>
## Override target is not whitelisted (FR-HK-009)

**Severity:** Error · **Default:** On

### Why this appears

A whitelisted-method override needs the required exposure on the relevant target.

### What to check or change

Check the original and replacement method and their intended public API. Adding a whitelist decorator exposes a callable; do not do so merely to remove a diagnostic.

Further reading: [Server Calls (AJAX)](https://docs.frappe.io/framework/user/en/api/server-calls) · [Hooks - Override Whitelisted Methods](https://docs.frappe.io/framework/user/en/python-api/hooks).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-hk-010"></a>
## Unrecognized hook name review (FR-HK-010)

**Severity:** Information · **Default:** Off (opt-in)

### Why this appears

Optional guidance about an unfamiliar standard hook. Custom hooks can be valid.

### What to check or change

If a hook name is unfamiliar, check the supported framework hooks or your application's own consumer. Do not delete a custom hook because it is not in a standard list.

Further reading: [Hooks - CRUD Events and list of available hooks](https://docs.frappe.io/framework/user/en/python-api/hooks).

**Quick fixes (when available):** [Replace hook key](../quick-actions.md#replace-hook-key). Review before applying.

<a id="fr-hk-011"></a>
## Unknown scheduler event (FR-HK-011)

**Severity:** Error · **Default:** On

### Why this appears

Check a scheduler event key against supported event names, or check a `scheduler_events["cron"]` key as a valid 5-field cron expression (`minute hour day-of-month month day-of-week`).

### What to check or change

If you intended the daily event, use `daily` rather than a typo such as `daliy`. For `cron` entries, use a valid 5-field cron expression (hover any cron key in `hooks.py` to see its plain-English description, field table, and next UTC run times; trigger completions inside `scheduler_events["cron"]` for common presets).

Further reading: [Hooks - Scheduler Events](https://docs.frappe.io/framework/user/en/python-api/hooks).

**Quick fixes (when available):** [Replace hook key](../quick-actions.md#replace-hook-key). Review before applying.

<a id="fr-hk-012"></a>
## Deprecated hook or event (FR-HK-012)

**Severity:** Warning · **Default:** On

### Why this appears

A verified hook or event has been deprecated for the selected framework version.

### What to check or change

Check the migration notes and actual availability for that version before replacing it. A hook that is deprecated but still works is different from an unavailable hook.

Further reading: [maintainer v14 migration guide](https://github.com/frappe/frappe/wiki/Migrating-to-Version-14/eb7ddf02014594a99120eded99084322e24c97a9) · [Hooks - Jinja Customization](https://docs.frappe.io/framework/user/en/python-api/hooks).

**Quick fixes (when available):** [Replace compatible hook](../quick-actions.md#replace-compatible-hook). Review before applying.

<a id="fr-hk-013"></a>
## Missing hook asset (FR-HK-013)

**Severity:** Error · **Default:** On

### Why this appears

A registered asset cannot be found within the relevant app source.

### What to check or change

For a hook that names `public/js/form.js`, check that the intended file exists in the app and that its registered path is correct. Do not guess a replacement file.

Further reading: [Hooks - Override Form Scripts](https://docs.frappe.io/framework/user/en/python-api/hooks).

**Quick fixes (when available):** [Replace asset](../quick-actions.md#replace-asset). Review before applying.

<a id="fr-hk-014"></a>
## Hook expression could not be checked (FR-HK-014)

**Severity:** Information · **Default:** On

### Why this appears

Some dynamically constructed hook values cannot be checked without running application code. This is a coverage notice, not an invalid-hook error.

### What to check or change

If `doc_events` is built by calling your own function, inspect the resulting registration yourself. Supported literal and tuple values are not automatically opaque.

Further reading: [Hooks - CRUD Events](https://docs.frappe.io/framework/user/en/python-api/hooks).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-hk-015"></a>
## Controller replacement review (FR-HK-015)

**Severity:** Warning · **Default:** Off (opt-in)

### Why this appears

Optional team policy for reviewing controller replacements. `override_doctype_class` is supported in v15; use is not inherently a defect.

### What to check or change

Review whether the replacement conflicts with another installed app or loses base behavior. Do not switch to `extend_doctype_class` unless the installed version supports it and the change is appropriate.

Further reading: [Hooks - Override DocType Class and Extend DocType Class](https://docs.frappe.io/framework/user/en/python-api/hooks).

**Quick fix:** Review manually; settings actions may be available.

<a id="fr-hk-016"></a>
## Controller lifecycle method naming review (FR-HK-016)

**Severity:** Information · **Default:** Off (opt-in)

### Why this appears

Optional guidance about a method named `after_save` on a verified controller, not a claim that the Python method is invalid.

### What to check or change

If you expected Frappe to run `after_save` automatically, verify the supported lifecycle event. Keep it if it is an intentionally called helper or a custom registration.

Further reading: [controller hooks table](https://docs.frappe.io/framework/user/en/basics/doctypes/controllers).

**Quick fix:** Review manually; settings actions may be available.

---

[Back to all diagnostics](../README.md)

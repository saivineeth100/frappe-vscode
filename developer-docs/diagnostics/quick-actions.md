# Quick-action provider reference

[Diagnostics reference](README.md) · [Configuration and suppression](configuration.md) · [Developer guide](../dev.md)

A diagnostic is evidence of a particular condition, not permission to rewrite code. A quick action is an optional, current, individually proven operation. The examples linked below are the existing source-reviewed rule examples; the short preview descriptions here identify the intended action delta, not an additional Frappe coding standard or a guarantee that the action will be offered.

No new runtime recommendations are introduced in this guide. Version-specific limitations and upstream references in those guides still apply. In particular, review-only coding guidance is not an executable action.

**In this guide**

- [How to use a quick action](#how-to-use-a-quick-action)
- [Risk and effect](#risk-and-effect)
- [Find an action by ID](#find-an-action-by-id)
- [Provider details](#provider-details)
- [Replace-doctype](#replace-doctype)
- [Replace-field](#replace-field)
- [Replace-schema-reference](#replace-schema-reference)
- [Install-app](#install-app)
- [Single-read](#single-read)
- [Single-write](#single-write)
- [Policy effects and saving](#policy-effects-and-saving)
- [Independent patch creation](#independent-patch-creation)
- [Limits and related documentation](#limits-and-related-documentation)


## How to use a quick action

Select a current diagnostic in the editor and request Quick Fix. Only surviving, unsuppressed evidence from the exact current document and context can support an offer. A required choice must be explicitly supplied from the verified list or structured fields; an unavailable or ambiguous operation is withheld, not guessed. The host presents the plan and effects, including any other impacted findings.

Policy changes, resource creation, commands, and risky or cross-file reviewed edits require explicit confirmation (`needs_confirmation=True`, triggering VS Code's native Refactor Preview or confirmation dialog). Narrow single-file `REVIEWED_EDIT` providers whose replacement is locally unambiguous (for example local syntax/translation/suppression edits in `local_code.py`, `translations_and_ux.py`, `policy_and_guidance.py`, and `schema_and_hooks.py`) set `needs_confirmation=False` so VS Code applies them as a standard single-step undo edit; certified `SAFE_LOCAL` operations still need current proof and guarded application and are never automatic background edits. Any change to the document, site, version, policy or required dependency invalidates stale plans. Source analysis, preview and validation do not invoke Frappe, run migrations or write files.

```mermaid
flowchart TD
    A[Current selected finding] --> B{Exact surviving evidence and proof?}
    B -->|No| C[No executable offer]
    B -->|Yes| D{Required choice?}
    D -->|Yes| E[Explicit verified input]
    D -->|No| F[Prepare bounded plan]
    E --> F
    F --> G{Prospective checks and host capability valid?}
    G -->|No| C
    G -->|Yes| H[Preview and required confirmation]
    H --> I{Recheck same source and context}
    I -->|Changed| C
    I -->|Current| J[Guarded host application]
    J --> K[Report observed outcome]
```

An offer is not a completed edit; a plan is not execution. No automatic save, silent retry, arbitrary command, source-wide rewrite or fallback to unguarded disk writes. Related navigation is authorization-checked. A partial or uncertain post-dispatch outcome is reported as such; do not assume rollback. MCP validation is read-only and never applies these operations.

## Risk and effect

| Risk | Effect and review |
|---|---|
| `SAFE_LOCAL` | Only a certified equivalent local variant; no inferred equivalence from the action ID. |
| `REVIEWED_EDIT` | Reviewed edit; multi-file, security, transaction, and uncertain edits set `needs_confirmation=True` (VS Code Refactor Preview), while narrow unambiguous local edits set `needs_confirmation=False` for single-step undo application. |
| `RESOURCE_EDIT` | Explicitly reviewed exclusive resource creation; no overwrite or arbitrary directories. |
| `POLICY_CHANGE` | Change an explicitly selected configuration layer, not the source problem. |
| `CONFIRMED_COMMAND` | Structured app-install intent only, fresh authorization and explicit confirmation. |
| `GUIDANCE` | Explain or navigate; no mutation or execution. |

## Find an action by ID

Each action ID starts with `frappe.fix.`. The section heading uses the exact stable suffix, e.g. `#replace-doctype`. Related rule pages contain the canonical diagnostic IDs, applicability, defaults, source-backed examples and limitations. A branch allocation alone never authorizes an operation.

| Provider | Risk | Manual Fix All |
|---|---|---|
| [replace-doctype](#replace-doctype) | REVIEWED_EDIT | No |
| [replace-field](#replace-field) | REVIEWED_EDIT | No |
| [replace-schema-reference](#replace-schema-reference) | REVIEWED_EDIT | No |
| [install-app](#install-app) | CONFIRMED_COMMAND | No |
| [single-read](#single-read) | REVIEWED_EDIT | No |
| [single-write](#single-write) | REVIEWED_EDIT | No |
| [replace-hook-target](#replace-hook-target) | REVIEWED_EDIT | No |
| [replace-hook-key](#replace-hook-key) | REVIEWED_EDIT | No |
| [replace-asset](#replace-asset) | REVIEWED_EDIT | No |
| [replace-compatible-api](#replace-compatible-api) | SAFE_LOCAL | Yes, certified variant |
| [replace-compatible-hook](#replace-compatible-hook) | SAFE_LOCAL | Yes, certified variant |
| [rename-keyword](#rename-keyword) | SAFE_LOCAL | Yes, certified variant |
| [replace-call-target](#replace-call-target) | REVIEWED_EDIT | No |
| [supply-required-arguments](#supply-required-arguments) | REVIEWED_EDIT | No |
| [remove-manual-commit](#remove-manual-commit) | REVIEWED_EDIT | No |
| [enqueue-after-commit](#enqueue-after-commit) | REVIEWED_EDIT | No |
| [scaffold-patch](#scaffold-patch) | RESOURCE_EDIT | No |
| [register-patch](#register-patch) | REVIEWED_EDIT | No |
| [correct-patch-section](#correct-patch-section) | REVIEWED_EDIT | No |
| [add-fixture-filter](#add-fixture-filter) | REVIEWED_EDIT | No |
| [use-includes](#use-includes) | REVIEWED_EDIT | No |
| [unwrap-get-doc-dict](#unwrap-get-doc-dict) | REVIEWED_EDIT | No |
| [remove-debug-argument](#remove-debug-argument) | REVIEWED_EDIT | No |
| [replace-cache-method](#replace-cache-method) | REVIEWED_EDIT | No |
| [remove-duplicate-key](#remove-duplicate-key) | REVIEWED_EDIT | No |
| [use-local-proxy](#use-local-proxy) | REVIEWED_EDIT | No |
| [keyword-orderby](#keyword-orderby) | REVIEWED_EDIT | No |
| [replace-cur-frm](#replace-cur-frm) | REVIEWED_EDIT | No |
| [use-fresh-document](#use-fresh-document) | REVIEWED_EDIT | No |
| [parameterize-sql](#parameterize-sql) | REVIEWED_EDIT | No |
| [add-rate-limiter](#add-rate-limiter) | REVIEWED_EDIT | No |
| [enforce-permission-throw](#enforce-permission-throw) | REVIEWED_EDIT | No |
| [scope-realtime-event](#scope-realtime-event) | REVIEWED_EDIT | No |
| [use-test-whitelist](#use-test-whitelist) | REVIEWED_EDIT | No |
| [stringify-exception](#stringify-exception) | REVIEWED_EDIT | No |
| [annotate-endpoint-parameter](#annotate-endpoint-parameter) | REVIEWED_EDIT | No |
| [restrict-http-methods](#restrict-http-methods) | REVIEWED_EDIT | No |
| [remove-empty-translation](#remove-empty-translation) | REVIEWED_EDIT | No |
| [remove-placeholder-wrapper](#remove-placeholder-wrapper) | REVIEWED_EDIT | No |
| [extract-translation-whitespace](#extract-translation-whitespace) | REVIEWED_EDIT | No |
| [format-python-after-translation](#format-python-after-translation) | REVIEWED_EDIT | No |
| [format-js-after-translation](#format-js-after-translation) | REVIEWED_EDIT | No |
| [merge-translation-literal](#merge-translation-literal) | REVIEWED_EDIT | No |
| [wrap-label-translation](#wrap-label-translation) | REVIEWED_EDIT | No |
| [wrap-report-label](#wrap-report-label) | REVIEWED_EDIT | No |
| [separate-report-option](#separate-report-option) | REVIEWED_EDIT | No |
| [wrap-user-message](#wrap-user-message) | REVIEWED_EDIT | No |
| [suppress-occurrence](#suppress-occurrence) | REVIEWED_EDIT | No |
| [suppress-file](#suppress-file) | POLICY_CHANGE | No |
| [suppress-app](#suppress-app) | POLICY_CHANGE | No |
| [disable-global-rule](#disable-global-rule) | POLICY_CHANGE | No |
| [set-app-rule-severity](#set-app-rule-severity) | POLICY_CHANGE | No |
| [reset-app-override](#reset-app-override) | POLICY_CHANGE | No |
| [open-app-config](#open-app-config) | GUIDANCE | No |
| [review-finding](#review-finding) | GUIDANCE | No |

## Provider details

The following 47 actions each describe their exact intended change and user-facing limits. The eight shared actions follow them.

## Replace-doctype

**Action ID:** `frappe.fix.replace-doctype`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Replace a mistyped DocType name with an explicitly selected indexed name.

**Preview:** `Custmer` → selected `Customer` at the same direct reference.

**Input:** candidate:INDEXED.

**When withheld / review boundary:** Only an actual visible compatible DocType, not a guessed name or missing installation. Recheck dependent fields, duplicate hook keys and sibling ownership.

**Related source-backed guidance:** [FR-DT-001](rules/doctype.md#fr-dt-001).

## Replace-field

**Action ID:** `frappe.fix.replace-field`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Replace an invalid field or wrong-kind table reference with a compatible indexed field.

**Preview:** A mistyped `quantitty` → selected `qty` in the same child schema.

**Input:** candidate:INDEXED.

**When withheld / review boundary:** Keep the owner, role, alias, filter and row keys. A table choice must have compatible child metadata; never swap parent and child fields or create fields.

**Related source-backed guidance:** [FR-DT-002](rules/doctype.md#fr-dt-002) · [FR-DT-007](rules/doctype.md#fr-dt-007).

## Replace-schema-reference

**Action ID:** `frappe.fix.replace-schema-reference`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Repair an authored Link/Table options or fetch path component.

**Preview:** `customer.custmer_name` → selected compatible `customer.customer_name`.

**Input:** candidate:INDEXED.

**When withheld / review boundary:** Only the failing string component in strict JSON. No schema creation, field-kind change, missing or nonstring member edit; complete downstream relationship proof is required. A proven missing reference is distinct from a missing source member (the latter is not editable by this recipe).

**Related source-backed guidance:** [FR-DT-003](rules/doctype.md#fr-dt-003).

## Install-app

**Action ID:** `frappe.fix.install-app`
**Risk:** `CONFIRMED_COMMAND` · **Fix All:** No

Offer the verified app installation intent for a known site where the owning indexed app is absent.

**Preview:** Preview exact executable, arguments, site, app and working directory; dispatch once only after confirmation.

**Input:** None; current proven selected site and owning app only.

**When withheld / review boundary:** No selection of a guessed app/site, dependency install, migrate, shell interpolation or retry. Re-read membership even on failure/unknown result; exit success alone does not prove installation.

**Related source-backed guidance:** [FR-DT-001](rules/doctype.md#fr-dt-001).

## Single-read

**Eligibility:**

- `FR-DT-004/single-read-api`: `regular-read-on-single`. single-read only if independently proven same result shape, cache behavior, filters, flags, errors and effects; supported reads no finding, therefore no action. No reverse or invented rewrite.
- `FR-DT-004/single-read-js`: `regular-read-on-single`. single-read only if independently proven same result shape, cache behavior, filters, flags, errors and effects; supported reads no finding, therefore no action. No reverse or invented rewrite.
- `FR-DT-004/structural-single-read`: `regular-read-on-single`. single-read only if independently proven same result shape, cache behavior, filters, flags, errors and effects; supported reads no finding, therefore no action. No reverse or invented rewrite.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.single-read`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Convert a proven compatible scalar Single read to the version-supported Single API.

**Preview:** `get_value` with an explicit None or equal immutable name → verified `get_single_value` overload.

**Input:** none.

**When withheld / review boundary:** No list/get_all, reverse direction, unknown projection, dynamic repeated name or incompatible return/await behavior.

**Related source-backed guidance:** [FR-DT-004](rules/doctype.md#fr-dt-004).

## Single-write

**Action ID:** `frappe.fix.single-write`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Convert a supported scalar Single write to the verified Single API.

**Preview:** `set_value` with redundant name → verified `set_single_value` overload.

**Input:** none.

**When withheld / review boundary:** Review persistence, flags and return contract; no mapping overload or dropping effects; not for ordinary DocTypes.

**Related source-backed guidance:** [FR-DT-006](rules/doctype.md#fr-dt-006).

## Replace-hook-target

**Action ID:** `frappe.fix.replace-hook-target`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Choose an indexed target matching the original hook registration role.

**Preview:** Replace just the selected dotted path string with the verified target.

**Input:** candidate:INDEXED.

**When withheld / review boundary:** Correct class/callable/endpoint kind, binding, signature, site membership and whitelist where relevant; never expose a private endpoint or modify shared origins.

**Related source-backed guidance:** [FR-HK-001](rules/hooks.md#fr-hk-001) · [FR-HK-007](rules/hooks.md#fr-hk-007).

## Replace-hook-key

**Eligibility:**

- `FR-HK-010/unknown-hook`: `unknown-hook`. replace-hook-key only explicit selection with complete declared consumer, role and collision proof; otherwise guidance.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.replace-hook-key`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Choose an available name in the actual hook, event or scheduler domain.

**Preview:** A mistyped direct event key → selected known event.

**Input:** candidate:INDEXED.

**When withheld / review boundary:** Preserve shape and invocation; no DocType-key or cron rewrite, colliding key, shared references or unreviewed rescheduling.

**Related source-backed guidance:** [FR-HK-005](rules/hooks.md#fr-hk-005) · [FR-HK-010](rules/hooks.md#fr-hk-010) · [FR-HK-011](rules/hooks.md#fr-hk-011).

## Replace-asset

**Action ID:** `frappe.fix.replace-asset`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Choose an existing-app asset for the actual DocType asset map.

**Preview:** `public/js/mian.js` → selected existing `public/js/main.js`.

**Input:** candidate:INDEXED.

**When withheld / review boundary:** Only verified owning package-relative path, appropriate JS asset and direct literal. No cross-app fallback, traversal, external URL, absolute path or file creation.

**Related source-backed guidance:** [FR-HK-013](rules/hooks.md#fr-hk-013).

## Replace-compatible-api

**Eligibility:**

- `FR-API-001/python-api`: `unavailable-version`. replace-compatible-api/hook certified equivalent only; never infer from migration prose.
- `FR-API-001/javascript-api`: `unavailable-version`. replace-compatible-api/hook certified equivalent only; never infer from migration prose.
- `FR-API-002/python-api`: `deprecated-api`. replace-compatible-api requires actual equivalence; uploadfile/upload_file not certified by text.
- `FR-API-002/javascript-api`: `deprecated-api`. replace-compatible-api requires actual equivalence; uploadfile/upload_file not certified by text.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.replace-compatible-api`
**Risk:** `SAFE_LOCAL` · **Fix All:** Yes, certified variant

Replace a terminal API token only when the registry-declared alternative is certified equivalent for the captured version.

**Preview:** Old terminal name → declared compatible terminal name; all arguments unchanged.

**Input:** none.

**When withheld / review boundary:** Same namespace, binding, defaults, effects, returns/exceptions/coercion. No imports or guessed replacement. Synthetic version examples are not release recommendations.

**Related source-backed guidance:** [FR-API-001](rules/api.md#fr-api-001) · [FR-API-002](rules/api.md#fr-api-002).

## Replace-compatible-hook

**Eligibility:**

- `FR-HK-012/deprecated-hook`: `deprecated-hook; deprecated-event`. replace-compatible-hook and Fix All require exact declared replacement and certified equivalent same-domain role, otherwise withheld.
- `FR-API-001/hook-event`: `unavailable-version`. replace-compatible-api/hook certified equivalent only; never infer from migration prose.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.replace-compatible-hook`
**Risk:** `SAFE_LOCAL` · **Fix All:** Yes, certified variant

Rename a deprecated/unavailable hook or event only if the declared same-domain replacement is certified equivalent.

**Preview:** Old direct key → declared equivalent key, with no choice list.

**Input:** None; exact declared replacement only.

**When withheld / review boundary:** Identical registration, timing and invocation; no override-to-mixin conversion. Replacement evidence is mandatory for the selector, and fresh equivalence proof is separate. Earlier generic choice wording remains a development clarification.

**Related source-backed guidance:** [FR-HK-012](rules/hooks.md#fr-hk-012) · [FR-API-001](rules/api.md#fr-api-001).

## Rename-keyword

**Eligibility:**

- `FR-API-003/python-keyword`: `deprecated-keyword`. rename-keyword and Fix All exclude job_name→job_id absent independent equivalence; retain certified other pairs.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.rename-keyword`
**Risk:** `SAFE_LOCAL` · **Fix All:** Yes, certified variant

Rename an explicit deprecated keyword using verified equivalent version metadata.

**Preview:** Old keyword token → declared replacement; retain original value.

**Input:** none.

**When withheld / review boundary:** No collision, uncertain unpacking, changed default, unavailable version or invented replacement. No imports.

**Related source-backed guidance:** [FR-API-003](rules/api.md#fr-api-003).

## Replace-call-target

**Action ID:** `frappe.fix.replace-call-target`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Choose a usable indexed callable for a target-resolution failure.

**Preview:** Replace only the target literal, retaining the actual dispatch and payload.

**Input:** candidate:INDEXED.

**When withheld / review boundary:** Prove signature forwarding, membership, kind and exposure for that role; not for whitelist-only findings, no stubs or implicit installation.

**Related source-backed guidance:** [FR-API-004](rules/api.md#fr-api-004) · [FR-API-005](rules/api.md#fr-api-005) · [FR-API-006](rules/api.md#fr-api-006).

## Supply-required-arguments

**Eligibility:**

- `FR-API-007/python-call`: `missing-required-arguments`. supply-required-arguments explicit typed choice only when forwarded to actual required parameter; never insert stripped controls or positional-only keywords.
- `FR-API-007/javascript-call`: `missing-required-arguments`. supply-required-arguments explicit typed choice only when forwarded to actual required parameter; never insert stripped controls or positional-only keywords.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.supply-required-arguments`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Supply missing named arguments with explicit developer-provided typed literal values.

**Preview:** Insert the selected missing values into the verified call or payload boundary.

**Input:** values:STRUCTURED MissingValues.

**When withheld / review boundary:** Do not guess defaults or types, alter framework controls, insert arbitrary expressions or invent positional/forwarding support.

**Related source-backed guidance:** [FR-API-007](rules/api.md#fr-api-007).

## Remove-manual-commit

**Eligibility:**

- `FR-TX-001/controller-commit`: `controller-commit`. remove-manual-commit requires control-flow, ownership, suite validity and effect equivalence review; no universal removal.
- `FR-TX-001/event-handler-commit`: `event-handler-commit`. remove-manual-commit requires control-flow, ownership, suite validity and effect equivalence review; no universal removal.
- `FR-TX-001/general-commit`: `general-commit`. remove-manual-commit requires control-flow, ownership, suite validity and effect equivalence review; no universal removal.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.remove-manual-commit`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Remove a standalone zero-argument commit only where transaction ownership and intent are established.

**Preview:** Remove the isolated commit statement in a framework-owned transaction.

**Input:** none.

**When withheld / review boundary:** Review execution context using the linked transaction sources; never remove a required transaction boundary, sole suite statement, inline expression or comment that cannot survive.

**Related source-backed guidance:** [FR-TX-001](rules/transactions.md#fr-tx-001).

## Enqueue-after-commit

**Eligibility:**

- `FR-TX-003/enqueue-timing`: `enqueue-without-explicit-timing`. enqueue-after-commit only proved relevant pending writes, dependent async consumer and intended timing, no explicit false or unknown kwargs; otherwise guidance.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.enqueue-after-commit`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Add the omitted after-commit keyword where the actual enqueue contract and caller intent support it.

**Preview:** Insert `enqueue_after_commit=True`.

**Input:** none.

**When withheld / review boundary:** Do not override explicit False or unknown kwargs, synchronous intent or structural-only unbound calls. Review timing and lifecycle.

**Related source-backed guidance:** [FR-TX-003](rules/transactions.md#fr-tx-003).

## Scaffold-patch

**Action ID:** `frappe.fix.scaffold-patch`
**Risk:** `RESOURCE_EDIT` · **Fix All:** No

Create an incomplete stub for an exactly identified missing registered patch module.

**Preview:** Absent authorized module → preview new UTF-8 stub with execute function.

**Input:** none.

**When withheld / review boundary:** Exclusive creation under an existing verified parent package only; no directory/init creation, registration change, overwrite, patch execution or migrate.

**Related source-backed guidance:** [FR-PT-001](rules/patches.md#fr-pt-001).

## Register-patch

**Eligibility:**

- `FR-PT-003/unregistered-module`: `unregistered-patch`. register-patch only verified intended patch selected by developer with explicit phase and identity/parent guards.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.register-patch`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Register an existing verified unregistered patch in the developer-selected phase.

**Preview:** Insert its exact module entry in pre/post section or create a valid missing patches.txt.

**Input:** phase:ENUM(pre,post); allow_plain_conversion:BOOLEAN required only conversion variant.

**When withheld / review boundary:** No inferred phase, duplicate or changed prior execution key. Plain-to-sectioned post conversion needs explicit review; existing identities, comments and newline style preserved.

**Related source-backed guidance:** [FR-PT-003](rules/patches.md#fr-pt-003).

## Export-bench-command

**Action ID:** `frappe.fix.export-bench-command`
**Risk:** `SAFE_LOCAL` · **Fix All:** No

Add an unexported top-level Click command or group function name to the module-level `commands = [...]` (or tuple) list in `commands.py` / `commands/__init__.py`, or create `commands = [<func_name>]` if missing.

**Preview:** Single-file `WorkspaceEdit` appending the function identifier while preserving existing single-line or multi-line layout.

**Related source-backed guidance:** [FR-CMD-001](rules/commands.md#fr-cmd-001).

## Correct-patch-section

**Action ID:** `frappe.fix.correct-patch-section`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Correct one unambiguous malformed header or add a missing empty header.

**Preview:** Rename an authorized header to selected legal phase, or insert empty missing section.

**Input:** phase:ENUM(pre,post) for rename; none for missing-header variant.

**When withheld / review boundary:** No duplicate/mixed/invalid payload repair, guessed phase, changed execution key or movement of entries between phases without the exact reviewed contract.

**Related source-backed guidance:** [FR-PT-004](rules/patches.md#fr-pt-004).

## Add-fixture-filter

**Eligibility:**

- `FR-FX-001/unfiltered-export`: `unfiltered-fixture-export`. Explicit typed filter choice only; no invented values.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.add-fixture-filter`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Restrict an unfiltered export with a developer-defined valid predicate.

**Preview:** String fixture → dictionary with dt and filters, or add a verified filter to existing dict.

**Input:** filter:STRUCTURED FixturePredicate.

**When withheld / review boundary:** Select actual field/operator and typed operand; no invented predicates, empty placeholders, shared origin edits or fixture export.

**Related source-backed guidance:** [FR-FX-001](rules/fixtures.md#fr-fx-001).

## Use-includes

**Action ID:** `frappe.fix.use-includes`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Replace the legacy membership helper when native array semantics are proven equivalent.

**Preview:** `in_list` call → compatible array `.includes` operation.

**Input:** none.

**When withheld / review boundary:** Actual helper equality, evaluation order and method lookup must be verified. The linked guide's helper-source limitation remains; no unconditional rewrite.

**Related source-backed guidance:** [FR-QL-002](rules/quality.md#fr-ql-002).

## Unwrap-get-doc-dict

**Eligibility:**

- `FR-QL-003/get-doc-dict`: `redundant-dict-wrapper`. unwrap-get-doc-dict only verified identical keyword/evaluation/control semantics.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.unwrap-get-doc-dict`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Use the verified get_doc keyword overload instead of a redundant builtin dict wrapper.

**Preview:** `get_doc(dict(...))` → `get_doc(...)` with unchanged keywords.

**Input:** none.

**When withheld / review boundary:** Only unshadowed builtin dict, explicit kwargs, no unpack, framework control conflict or unknown overload.

**Related source-backed guidance:** [FR-QL-003](rules/quality.md#fr-ql-003).

## Remove-debug-argument

**Eligibility:**

- `FR-QL-006/debug-argument`: `debug-enabled`. remove-debug-argument only explicit intent, equivalent default and safe edit; no auto.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.remove-debug-argument`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Remove an explicit debug keyword where the verified default disables debugging.

**Preview:** Remove the selected literal debug argument and delimiter.

**Input:** none.

**When withheld / review boundary:** Developer reviews changed debugging behavior; no unknown receiver, required arg, lost comments or uncertain unpacking.

**Related source-backed guidance:** [FR-QL-006](rules/quality.md#fr-ql-006).

## Replace-cache-method

**Eligibility:**

- `FR-CR-002/raw-cache`: `raw-cache-get; raw-cache-set`. replace-cache-method retains reviewed risk; require same key prefix, encoding/serialization, expiry, return, atomic operation and alias/effect proof; NX/counter or unknown => withheld.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.replace-cache-method`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Use the framework cache value API where compatible with the actual call.

**Preview:** `get`/`set` → verified `get_value`/`set_value`.

**Input:** none.

**When withheld / review boundary:** Verify key scope, serialization, expiry, defaults and return use; not equivalent to all raw Redis operations.

**Related source-backed guidance:** [FR-CR-002](rules/correctness.md#fr-cr-002).

## Remove-duplicate-key

**Action ID:** `frappe.fix.remove-duplicate-key`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Remove the selected redundant earlier mapping entry without changing observable evaluation.

**Preview:** Remove an earlier duplicate entry; retain the later effective value.

**Input:** earlier:INDEXED.

**When withheld / review boundary:** Review key identity/type, value effects and insertion order. Reject spreads, side effects or remaining unresolved duplicates.

**Related source-backed guidance:** [FR-CR-004](rules/correctness.md#fr-cr-004).

## Use-local-proxy

**Action ID:** `frappe.fix.use-local-proxy`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Redirect a proven assignment to the framework-supported local proxy target.

**Preview:** `frappe.<attr>` → verified `frappe.local.<attr>` assignment target.

**Input:** none.

**When withheld / review boundary:** Only exact registered proxy and valid lexical root; review lifetime, preserve RHS, no complex/multiple target or shadowed receiver.

**Related source-backed guidance:** [FR-CR-006](rules/correctness.md#fr-cr-006).

## Keyword-orderby

**Eligibility:**

- `FR-CR-007/orderby-order`: `positional-order`. keyword-orderby withheld until exact dependency and effect proof.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.keyword-orderby`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Make the supported query-builder ordering argument explicit.

**Preview:** Insert `order=` before the existing verified ordering argument.

**Input:** none.

**When withheld / review boundary:** No changed field evaluation, duplicate order, unknown enum/string or unsupported version.

**Related source-backed guidance:** [FR-CR-007](rules/correctness.md#fr-cr-007).

## Replace-cur-frm

**Eligibility:**

- `FR-CR-008/global-cur-frm`: `global-cur-frm`. replace-cur-frm only unique verified equivalent form binding, no writes or async ambiguity; preserve shorthand key.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.replace-cur-frm`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Replace a proven global read with the one verified lexical binding for the intended form.

**Preview:** `cur_frm` → actual form parameter; shorthand preserves key as `cur_frm: form`.

**Input:** None; exactly one eligible lexical binding required.

**When withheld / review boundary:** Exactly one eligible binding; no candidate choice for multiple bindings. No global write, shadow/reassignment or uncertain parent/child or asynchronous lifetime.

**Related source-backed guidance:** [FR-CR-008](rules/correctness.md#fr-cr-008).

## Use-fresh-document

**Action ID:** `frappe.fix.use-fresh-document`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Change a unique cached-document retrieval origin to the verified fresh-document API.

**Preview:** `get_cached_doc` → compatible `get_doc` at the exact origin.

**Input:** none.

**When withheld / review boundary:** Review complete alias/use closure, signatures, identity and effects; no shared/escaping origin or unrelated read changes.

**Related source-backed guidance:** [FR-CR-011](rules/correctness.md#fr-cr-011).

## Parameterize-sql

**Eligibility:**

- `FR-SEC-001/native-sql`: `fstring-interpolation; percent-interpolation; format-interpolation; dynamic-concat`. parameterize-sql only proven data slots, dialect placeholders and unchanged effects/values; no identifier placeholders.
- `FR-SEC-001/upstream-sql`: `upstream-fstring; upstream-literal-format`. parameterize-sql only proven data slots, dialect placeholders and unchanged effects/values; no identifier placeholders.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.parameterize-sql`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Bind values separately from SQL text in a verified dialect/API.

**Preview:** Replace proven value slots with bound placeholders and exact original operands in order.

**Input:** none.

**When withheld / review boundary:** Only proven value positions, no identifier/fragment substitution, unknown driver, existing values or complex/assigned origins without proof. Never execute SQL. See the security guide for the supported parameter-binding examples.

**Related source-backed guidance:** [FR-SEC-001](rules/security.md#fr-sec-001).

## Add-rate-limiter

**Eligibility:**

- `FR-SEC-002/guest-safeguards`: `missing-rate-limit-evidence; missing-both-safeguards`. add-rate-limiter only native missing-rate evidence, explicitly selected limit/time, version/import/decorator proof; no guest-removal fix.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.add-rate-limiter`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Add an explicitly configured supported rate limiter for proven missing native rate evidence.

**Preview:** Insert verified decorator (and safe import if needed) with user-selected limit and seconds.

**Input:** limit:INTEGER(1..2147483647); seconds:INTEGER(1..2147483647); both further restricted to verified runtime contract.

**When withheld / review boundary:** No invented defaults, guessed import/key/scope or guest-exposure-only edit. Review decorator order; missing validation or exposure evidence may remain. Does not certify endpoint security.

**Related source-backed guidance:** [FR-SEC-002](rules/security.md#fr-sec-002).

## Enforce-permission-throw

**Action ID:** `frappe.fix.enforce-permission-throw`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Request the proven raising behavior when an ignored permission call omits throw.

**Preview:** Add `throw=True` to the exact supported standalone permission call.

**Input:** none.

**When withheld / review boundary:** Review denial control flow and transaction; no explicit False change, unknown signature or caught exception undermining enforcement. Not an authorization certification.

**Related source-backed guidance:** [FR-SEC-004](rules/security.md#fr-sec-004).

## Scope-realtime-event

**Eligibility:**

- `FR-SEC-006/realtime-scope`: `effective-site-scope`. scope-realtime-event retains reviewed scope selection only for new effective-site-scope reason and full verified before/after audience/effect proof; no guessed user, document or room.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.scope-realtime-event`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Review a proven site-room delivery and offer a verified supported destination using developer input.

**Preview:** Insert one supported scope keyword (`doctype`, `docname`, `room` or `user`) and the developer-selected value.

**Input:** scope:ENUM(doctype,docname,room,user); value:TEXT(1..512).

**When withheld / review boundary:** No offer unless the captured v15 audience is proved to be site delivery (`effective-site-scope`), exact current evidence includes `effective_audience=site`, and the selected candidate passes verified before/after audience/effect proof. No guessed destination or unknown task context.

**Related source-backed guidance:** [FR-SEC-006](rules/security.md#fr-sec-006).

## Use-test-whitelist

**Action ID:** `frappe.fix.use-test-whitelist`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Use a verified test-only decorator where the actual supported helper is available.

**Preview:** Replace selected test whitelist decorator, with safe verified import if necessary.

**Input:** none.

**When withheld / review boundary:** No invented module path, unsupported arguments, non-test path or exposure widening. The version-specific helper limitation in the security guide remains.

**Related source-backed guidance:** [FR-SEC-007](rules/security.md#fr-sec-007).

## Stringify-exception

**Eligibility:**

- `FR-SEC-011/exception-format`: `raw-exception-format`. stringify-exception only exact equivalent builtin conversion, no sanitization claim.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.stringify-exception`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Wrap the direct handler-bound exception argument with a compatible builtin string conversion.

**Preview:** `e` → `str(e)` at the exact format argument.

**Input:** none.

**When withheld / review boundary:** Verify handler binding, unshadowed builtin, compatible conversion and evaluation; not sanitization, redaction or a security guarantee.

**Related source-backed guidance:** [FR-SEC-011](rules/security.md#fr-sec-011).

## Annotate-endpoint-parameter

**Eligibility:**

- `FR-SEC-014/endpoint-annotation`: `missing-endpoint-annotation`. annotate-endpoint-parameter explicitly selected verified annotation and caller/coercion proof, no invented str.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.annotate-endpoint-parameter`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Add an explicitly chosen verified runtime-compatible parameter annotation.

**Preview:** `name` → `name: str` only if the developer chooses and proves that type.

**Input:** type:INDEXED.

**When withheld / review boundary:** No inferred type, arbitrary expression or unsupported conversion; review callers and preserve defaults/parameter kind.

**Related source-backed guidance:** [FR-SEC-014](rules/security.md#fr-sec-014).

## Restrict-http-methods

**Action ID:** `frappe.fix.restrict-http-methods`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Restrict a verified side-effecting endpoint to explicitly chosen supported unsafe HTTP methods.

**Preview:** Insert or replace the literal methods list with a nonempty developer-selected subset of verified POST, PUT, PATCH and DELETE methods.

**Input:** methods:STRUCTURED UnsafeMethods.

**When withheld / review boundary:** Review all callers and runtime effects; no guessed verb, changed unrelated decorator options or assertion that the endpoint is secure.

**Related source-backed guidance:** [FR-SEC-015](rules/security.md#fr-sec-015).

## Remove-empty-translation

**Eligibility:**

- `FR-TR-001/empty-python`: `empty-key`. remove-empty-translation requires exact language/catalogue behavior and statement/docstring/directive guard.
- `FR-TR-001/empty-js`: `empty-key`. remove-empty-translation requires exact language/catalogue behavior and statement/docstring/directive guard.
- `FR-TR-001/empty-embedded`: `empty-key`. remove-empty-translation requires exact language/catalogue behavior and statement/docstring/directive guard.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.remove-empty-translation`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Remove a proven empty translation wrapper without changing the value contract.

**Preview:** Empty literal translation call → exact empty literal.

**Input:** none.

**When withheld / review boundary:** Require actual binding and verified empty-key behavior, no extra argument/evaluation loss, docstring or directive-prologue hazard; preserve embedded host mapping.

**Related source-backed guidance:** [FR-TR-001](rules/translations.md#fr-tr-001).

## Remove-placeholder-wrapper

**Eligibility:**

- `FR-TR-002/placeholder-python`: `placeholder-only`. remove-placeholder-wrapper only proven whole expression formatting/cooked result and catalogue semantics; no blind removal.
- `FR-TR-002/placeholder-js`: `placeholder-only`. remove-placeholder-wrapper only proven whole expression formatting/cooked result and catalogue semantics; no blind removal.
- `FR-TR-002/placeholder-embedded`: `placeholder-only`. remove-placeholder-wrapper only proven whole expression formatting/cooked result and catalogue semantics; no blind removal.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.remove-placeholder-wrapper`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Remove a placeholder-only lookup only when the whole formatting expression is proven equivalent.

**Preview:** For Python retain the ordinary key literal, format call and original operands; for JavaScript require an equivalent verified existing formatter.

**Input:** none.

**When withheld / review boundary:** No blind wrapper deletion or dropped interpolation/context/catalogue behavior; otherwise review guidance.

**Related source-backed guidance:** [FR-TR-002](rules/translations.md#fr-tr-002).

## Extract-translation-whitespace

**Eligibility:**

- `FR-TR-003/whitespace-python`: `boundary-whitespace`. extract-translation-whitespace only exact whitespace, locale/cooked value and format contract proven.
- `FR-TR-003/whitespace-js`: `boundary-whitespace`. extract-translation-whitespace only exact whitespace, locale/cooked value and format contract proven.
- `FR-TR-003/whitespace-embedded`: `boundary-whitespace`. extract-translation-whitespace only exact whitespace, locale/cooked value and format contract proven.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.extract-translation-whitespace`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Move significant boundary whitespace outside a stable translation key.

**Preview:** Translate the trimmed key and preserve the exact surrounding whitespace.

**Input:** none.

**When withheld / review boundary:** Verify catalogue intent, string operations and encoding; no whitespace-only or ambiguous escape/context rewrite.

**Related source-backed guidance:** [FR-TR-003](rules/translations.md#fr-tr-003).

## Format-python-after-translation

**Action ID:** `frappe.fix.format-python-after-translation`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Translate a stable key before formatting in the proven Python expression.

**Preview:** Construct stable numbered placeholders, then format original operands.

**Input:** none.

**When withheld / review boundary:** Preserve evaluation order, conversions, lookup and format semantics; no unknown formatting spec, shared origin or effectful operand rewrite.

**Related source-backed guidance:** [FR-TR-004](rules/translations.md#fr-tr-004).

## Format-js-after-translation

**Action ID:** `frappe.fix.format-js-after-translation`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Use a stable ordinary string and verified substitution array instead of a template lookup.

**Preview:** Template key → literal key with indexed placeholders and original substitutions.

**Input:** none.

**When withheld / review boundary:** Prove cooked values, coercion, order, placeholder escaping, translator binding and exact embedded mapping; no collisions or unsupported extra args.

**Related source-backed guidance:** [FR-TR-005](rules/translations.md#fr-tr-005).

## Merge-translation-literal

**Eligibility:**

- `FR-TR-006/python-split`: `split-key`. merge-translation-literal only same cooked key and catalogue proof for single translator; never merge separate translated calls.
- `FR-TR-006/javascript-split`: `split-key`. merge-translation-literal only same cooked key and catalogue proof for single translator; never merge separate translated calls.
- `FR-TR-006/embedded-split`: `split-key`. merge-translation-literal only same cooked key and catalogue proof for single translator; never merge separate translated calls.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.merge-translation-literal`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Merge a call-local static split key into one ordinary literal.

**Preview:** Static concat/continuation → one identical decoded key.

**Input:** none.

**When withheld / review boundary:** Never merge independently translated calls or dynamic expressions; preserve comments, cooked value and catalogue identity.

**Related source-backed guidance:** [FR-TR-006](rules/translations.md#fr-tr-006).

## Wrap-label-translation

**Eligibility:**

- `FR-TR-007/label-format`: `untranslated-label`. wrap-label-translation withheld unless exact catalogue/context equivalence proven; context-aware alternative guidance only, no new provider.

The current guards above are required in addition to unchanged generic action proof and lifecycle; any older preview wording does not authorize a different finding or broader edit.

**Action ID:** `frappe.fix.wrap-label-translation`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Wrap a direct verified user-facing label format argument.

**Preview:** Selected `get_label` result → verified translator wrapping that argument.

**Input:** none.

**When withheld / review boundary:** Prove receiver, label return type, evaluation and localization contract; do not double-localize or guess a field label.

**Related source-backed guidance:** [FR-TR-007](rules/translations.md#fr-tr-007).

## Wrap-report-label

**Action ID:** `frappe.fix.wrap-report-label`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Wrap one verified report column label in the supported translator.

**Preview:** Ordinary label literal → translated label, with safe Python import if needed.

**Input:** none.

**When withheld / review boundary:** Actual report metadata and exact property required; no overwritten field, shadowed binding or unrelated structural helper rewrite.

**Related source-backed guidance:** [FR-RP-001](rules/reports.md#fr-rp-001).

## Separate-report-option

**Action ID:** `frappe.fix.separate-report-option`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Separate the displayed translated option label from its approved stable value.

**Preview:** Translated literal option → object retaining original translator call as label and original decoded key as value.

**Input:** none.

**When withheld / review boundary:** Actual report filters/filter/options/element AST, supported Select serialization and stable-value review. No unknown spreads or automatic caller/default migration; version-specific limitation retained.

**Related source-backed guidance:** [FR-RP-002](rules/reports.md#fr-rp-002).

## Wrap-user-message

**Action ID:** `frappe.fix.wrap-user-message`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Translate one verified raw message, title or actual form button label.

**Preview:** Selected ordinary literal → verified translator call; preserve other arguments.

**Input:** none.

**When withheld / review boundary:** No dynamic, server microtemplate, unknown form receiver or embedded UX rewrite. Static concat only if whole key and evaluation proven. Review label-key consumers; independent body/title findings may remain.

**Related source-backed guidance:** [FR-UX-001](rules/ux.md#fr-ux-001) · [FR-UX-002](rules/ux.md#fr-ux-002).

## Shared policy and guidance providers

These eight providers operate on canonical findings, not on arbitrary editor selections. Seven ordinary providers have 96 configurable branch allocations each; review-finding has those 96 plus five mandatory `FR-SYS-001` syntax branches (101 total for review-finding; 773 allocations across all eight shared providers). Mandatory syntax is review-only. The source-level core advisory can use ordinary providers only when their own guards succeed; access-denial/service issues are not findings.

## Suppress-occurrence

**Action ID:** `frappe.fix.suppress-occurrence`
**Risk:** `REVIEWED_EDIT` · **Fix All:** No

Suppress the selected canonical finding using a safe source comment.

**Preview:** Preview a `frappe-ignore: FR-…` directive at a legally associated anchor.

**Input:** none.

**When withheld / review boundary:** One valid group anchor can suppress all surviving supports; preview additional same-ID effects. No new strict JSON/embedded comments, unsafe continuation, mandatory syntax or changed patch identity.

**Related source-backed guidance:** [Configuration and suppression](configuration.md) · [All diagnostic rules](README.md#rule-categories).

## Suppress-file

**Action ID:** `frappe.fix.suppress-file`
**Risk:** `POLICY_CHANGE` · **Fix All:** No

Suppress a canonical rule at the exact selected app-relative file within an explicit app policy layer.

**Preview:** Add one validated path/rule/reason record.

**Input:** target:ENUM(workspace-app,workspace-site-app,repository-app); reason:TEXT(1..512).

**When withheld / review boundary:** No glob metacharacter guessing, unavailable owner/site, redundant effect or untrusted policy. Review actual scope and effective result.

**Related source-backed guidance:** [Configuration and suppression](configuration.md) · [All diagnostic rules](README.md#rule-categories).

## Suppress-app

**Action ID:** `frappe.fix.suppress-app`
**Risk:** `POLICY_CHANGE` · **Fix All:** No

Suppress a canonical rule across the chosen app scope.

**Preview:** Add an app-scoped `**` path with the selected rule and reason.

**Input:** target:ENUM(workspace-app,workspace-site-app,repository-app); reason:TEXT(1..512).

**When withheld / review boundary:** Never global or site-wide blanket action; review effective inheritance and all intended impact.

**Related source-backed guidance:** [Configuration and suppression](configuration.md) · [All diagnostic rules](README.md#rule-categories).

## Disable-global-rule

**Action ID:** `frappe.fix.disable-global-rule`
**Risk:** `POLICY_CHANGE` · **Fix All:** No

Disable only the chosen configurable rule at the workspace-global layer.

**Preview:** Set its enabled property to false, preserving severity.

**Input:** none (explicit workspace target confirmation).

**When withheld / review boundary:** No master switch or user-global settings update. Withhold if a higher layer keeps the selected rule enabled.

**Related source-backed guidance:** [Configuration and suppression](configuration.md) · [All diagnostic rules](README.md#rule-categories).

## Set-app-rule-severity

**Action ID:** `frappe.fix.set-app-rule-severity`
**Risk:** `POLICY_CHANGE` · **Fix All:** No

Change a rule's severity in the explicitly selected app layer.

**Preview:** Update only its severity to the selected error, warning or info.

**Input:** target:ENUM(workspace-app,workspace-site-app,repository-app); severity:ENUM(error,warning,info).

**When withheld / review boundary:** Do not edit severityMap or inherited policy; require actual changed effective severity.

**Related source-backed guidance:** [Configuration and suppression](configuration.md) · [All diagnostic rules](README.md#rule-categories).

## Reset-app-override

**Action ID:** `frappe.fix.reset-app-override`
**Risk:** `POLICY_CHANGE` · **Fix All:** No

Remove a selected workspace app rule entry or the explicitly selected local app entry.

**Preview:** Restore inheritance by removing only the chosen override.

**Input:** target:ENUM(workspace-app,workspace-site-app); reset:ENUM(rule,app).

**When withheld / review boundary:** No repository/global/site-wide reset; whole app preview includes local rules, map, gate and suppressions. Preserve siblings and inherited layers.

**Related source-backed guidance:** [Configuration and suppression](configuration.md) · [All diagnostic rules](README.md#rule-categories).

## Open-app-config

**Action ID:** `frappe.fix.open-app-config`
**Risk:** `GUIDANCE` · **Fix All:** No

Navigate to the authorized app-root policy file.

**Preview:** Open existing readable frappe-diagnostics.json, or show creation guidance when verified absent.

**Input:** none.

**When withheld / review boundary:** No implicit creation, overwrite, policy mutation or disclosure of unauthorized paths.

**Related source-backed guidance:** [Configuration and suppression](configuration.md) · [All diagnostic rules](README.md#rule-categories).

## Review-finding

**Action ID:** `frappe.fix.review-finding`
**Risk:** `GUIDANCE` · **Fix All:** No

Explain the exact current finding and offer authorized related navigation where possible.

**Preview:** Show bounded reason-specific guidance or verified parser/error-kind syntax guidance.

**Input:** none.

**When withheld / review boundary:** No mutation, shell command, guessed correction or protected service-outcome action. Text-only if related navigation is unavailable.

**Related source-backed guidance:** [Configuration and suppression](configuration.md) · [All diagnostic rules](README.md#rule-categories).

## Manual Fix All

The only approved combined fix command is `frappe-vscode.fixAllDiagnostics`, invoked explicitly on the active authorized document. It is not a `source.fixAll` provider, save action, workspace-wide action or MCP mutation. It considers only the certified equivalent `SAFE_LOCAL` variants of [replace-compatible-api](#replace-compatible-api), [replace-compatible-hook](#replace-compatible-hook) and [rename-keyword](#rename-keyword); all other 52 providers are excluded. No imports, choices, commands, policy, resource or security/transaction-changing variants.

At most 100 findings, 256 replacements, one existing active buffer and 2 MiB aggregate (subject to stricter existing bounds). Over-budget requests are rejected rather than silently truncated. Identical complete edits can be deduplicated. All members of a conflicting connected component are skipped; there is no severity-based winner. The remaining combined candidate must pass complete prospective proof, including affected consumers; an unsuccessful combined check rejects the plan rather than applying a serial subset.

When prospective proof returns `PROVEN` (`planner.py`), the combined `WorkspaceEdit` is applied directly in one undo unit without autosave (`actions.ts`); when proof returns `INCONCLUSIVE`, `EXCEEDS_BOUNDS`, or `TIMED_OUT`, `needsConfirmation: true` is attached so VS Code opens Refactor Preview for explicit confirmation before applying. No eligible remaining edit means no application.

```mermaid
flowchart TD
    A[Explicit active-document command] --> B[Certified variants only]
    B --> C[Deduplicate identical edits]
    C --> D[Skip entire conflicting components]
    D --> E{Combined prospective proof outcome?}
    E -->|REJECTED / regression| F[Reject combined plan]
    E -->|PROVEN| H[Apply guarded edit in one undo unit]
    E -->|INCONCLUSIVE / EXCEEDS_BOUNDS / TIMED_OUT| G[Preview and confirm via ChangeAnnotation]
    G --> H
```

## Policy effects and saving

For file/app suppression and app severity, choose the actual workspace-app, workspace-site-app or repository-app policy. File/app suppression requires a nonblank single-line reason of 1–512 Unicode code points without controls. The selected site is required for site-app policy. Existing repository JSON must be trusted, authorized and valid saved content, and the current buffer must be proven; creating a missing policy requires verified absence and an exclusive guarded create under an existing authorized parent.

A dirty divergent buffer is not an empty policy. Workspace and repository operations require distinct proven capabilities; no fallback between them. A repository-buffer edit is pending save, not a successful effective policy change. Normal save and watcher reconciliation establish the effective policy. A workspace update requires guarded exact update, readback and accepted acknowledgement.

No forced save. See the [configuration guide](configuration.md) for policy precedence and suppression syntax.

## Independent patch creation

`frappe-vscode.newPatch` is the separate explicit patch-scaffolding workflow, **not** a 56th diagnostic action. It may create finite missing descendants and package initializers under the selected verified app package using guarded parent-bound operations, then register the patch last. This differs from diagnostic [scaffold-patch](#scaffold-patch) and [register-patch](#register-patch), which require existing parents and cannot create directories/initializers. An existing patch is opened without mutation. Existing registration identities and selected phase must be verified before resource creation.

Preview all operations, never overwrite, execute patches or migrate. Actual partial/unknown results must be reconciled; no blind cleanup. Only explicitly confirmed, unchanged, proven-owned resources created by that independent plan may be considered for guarded cleanup. See [patch diagnostics](rules/patches.md).

## Limits and related documentation

The rule pages explain why each coding recommendation is appropriate and cite the verified framework or upstream source. This guide describes extension-specific offer and application policy. No action is guaranteed solely because a rule reports. Several version-specific runtime contracts remain unverified; conditional guidance is not upgraded to a certified fix. Host capability, stale-plan, policy, parser and combined-proof behavior remain acceptance requirements, not observed runtime results.

- [All diagnostic rules](README.md#rule-categories)
- [Configuration and suppression](configuration.md)
- [Developer guide](../dev.md)

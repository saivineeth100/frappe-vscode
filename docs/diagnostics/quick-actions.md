# Use quick fixes

[Home](../index.md) · [Diagnostics](README.md) · [Settings](configuration.md)

**In this guide**

- [Review a suggested fix](#review-a-suggested-fix)
- [What kinds of actions may be offered?](#what-kinds-of-actions-may-be-offered)
- [Fix All is deliberately limited](#fix-all-is-deliberately-limited)
- [When no fix appears](#when-no-fix-appears)
- [Available quick-fix reference](#available-quick-fix-reference)
- [Settings and guidance actions](#settings-and-guidance-actions)


## Review a suggested fix

1. Select a diagnostic in the editor and open Quick Fix (the lightbulb menu).
2. Safe local edits apply via standard VS Code `CodeAction` / `WorkspaceEdit`; multi-file or risky edits (such as security, transaction or patch-creation changes) open VS Code's native Refactor Preview (`needsConfirmation`) so you can review every diff before applying.
3. Environment or guidance actions dispatch through **Frappe: Apply Diagnostic Action** (`frappe-vscode.applyDiagnosticAction`) with explicit confirmation.
4. Check the updated code and rerun relevant application tests before committing.

A warning may have no automatic fix. Some checks only provide guidance because changing the code could alter permissions, data, transaction timing or behavior. If you edit the file while reviewing a fix, request a fresh proposal.

## What kinds of actions may be offered?

| Action | What to consider |
|---|---|
| Correct a DocType, field or hook reference | Choose the intended, verified target. |
| Replace an API or keyword | Check version support and behavior, not only the spelling. |
| Change code or a registration | Read the proposed edit and check the intended effect. |
| Create or register a patch | Confirm the intended file, migration phase and execution behavior. |
| Install an app | Confirm the active site and the actual command; it can change your environment. |
| Change a diagnostic setting or suppression | Choose the correct rule, scope and reason. |
| Review a finding | Use the guidance to make your own decision. |

For rule-specific guidance, open its entry in the [diagnostic catalog](README.md).

**Reading correction examples:** Start with **What changes** to see the exact field, argument or operation that differs. Expand **View original code** only when you need the full comparison. The corrected example is visible for copying; the rule’s eligibility and review conditions still apply.

## Fix All is deliberately limited

Run **Frappe: Fix All Safe Local Diagnostics** (`frappe-vscode.fixAllDiagnostics`) to apply certified behavior-preserving local fixes in the active document only:

- `frappe.fix.replace-compatible-api`
- `frappe.fix.replace-compatible-hook`
- `frappe.fix.rename-keyword`

It excludes commands, security or transaction changes, resource creation and policy edits, and is never an automatic save action or workspace-wide rewrite. When prospective verification proves the combined edit batch is clean, edits apply directly as one undo step without saving automatically; if verification is inconclusive, exceeds bounds, or times out, VS Code opens Refactor Preview (`needsConfirmation`) before applying.

## When no fix appears

The available source or metadata may be incomplete, the intended replacement may be ambiguous, or the change may not be safe to automate. Read the rule's example and review the relevant framework behavior. A missing quick fix is not permission to guess a replacement.

## Available quick-fix reference

The following reference covers all **55 implemented actions** (47 code/environment fixes + 8 settings and guidance actions). Every action has a canonical `frappe.fix.<slug>` identifier matching its heading (for example, **Replace DocType** → `frappe.fix.replace-doctype`; **Suppress occurrence** → `frappe.fix.suppress-occurrence`; full ID list in [developer quick-actions reference](../../developer-docs/diagnostics/quick-actions.md)). Only the three certified variants listed above are eligible for manual Fix All.

### Replace DocType

**ID:** `frappe.fix.replace-doctype` · Choose the intended existing DocType. No app installation or guessed name.

Related diagnostics: [FR-DT-001](rules/doctype.md#fr-dt-001).

### Replace field

**ID:** `frappe.fix.replace-field` · Choose a compatible field of the same DocType or child table. Do not create a new field or silently switch the owner.

Related diagnostics: [FR-DT-002](rules/doctype.md#fr-dt-002), [FR-DT-007](rules/doctype.md#fr-dt-007).

### Replace schema reference

**ID:** `frappe.fix.replace-schema-reference` · Correct an existing Link, Table or fetch reference component after verifying its target.

Related diagnostics: [FR-DT-003](rules/doctype.md#fr-dt-003).

### Install app

**ID:** `frappe.fix.install-app` · Offer the verified missing app and selected site for confirmation. Review the actual command before running it; it does not run migrations automatically.

Related diagnostics: [FR-DT-001](rules/doctype.md#fr-dt-001).

### Single read

**ID:** `frappe.fix.single-read` · Use a verified equivalent Single read only for an incompatible read. Supported v15 legacy reads do not need a fix. Preserve results and cache behavior.

Related diagnostics: [FR-DT-004](rules/doctype.md#fr-dt-004).

### Single write

**ID:** `frappe.fix.single-write` · Offer a compatible Single write only when persistence, flags, results and effects are established; separate version-specific verification is still required.

Related diagnostics: [FR-DT-006](rules/doctype.md#fr-dt-006).

### Replace hook target

**ID:** `frappe.fix.replace-hook-target` · Choose a real hook target with the required kind and invocation compatibility. It does not expose private endpoints.

Related diagnostics: [FR-HK-001](rules/hooks.md#fr-hk-001), [FR-HK-007](rules/hooks.md#fr-hk-007).

### Replace hook key

**ID:** `frappe.fix.replace-hook-key` · Choose the intended supported hook or event name. An unfamiliar custom hook is not enough to justify a rename.

Related diagnostics: [FR-HK-005](rules/hooks.md#fr-hk-005), [FR-HK-010](rules/hooks.md#fr-hk-010), [FR-HK-011](rules/hooks.md#fr-hk-011).

### Replace asset

**ID:** `frappe.fix.replace-asset` · Choose the intended existing asset in the owning app, rather than creating a file or guessing another app's asset.

Related diagnostics: [FR-HK-013](rules/hooks.md#fr-hk-013).

### Replace compatible API

**ID:** `frappe.fix.replace-compatible-api` · Replace an API only when a verified equivalent exists for the installed version. Migration advice alone is insufficient.

Related diagnostics: [FR-API-001](rules/api.md#fr-api-001), [FR-API-002](rules/api.md#fr-api-002).

### Replace compatible hook

**ID:** `frappe.fix.replace-compatible-hook` · Replace a hook only when the installed version supports an equivalent hook for the same role.

Related diagnostics: [FR-API-001](rules/api.md#fr-api-001), [FR-HK-012](rules/hooks.md#fr-hk-012).

### Rename keyword

**ID:** `frappe.fix.rename-keyword` · Rename a deprecated keyword when the replacement is equivalent. `job_name` to `job_id` is not automatically equivalent in v15.

Related diagnostics: [FR-API-003](rules/api.md#fr-api-003).

### Replace call target

**ID:** `frappe.fix.replace-call-target` · Choose a verified usable callable for a missing or invalid target. It does not add a whitelist decorator.

Related diagnostics: [FR-API-004](rules/api.md#fr-api-004), [FR-API-005](rules/api.md#fr-api-005), [FR-API-006](rules/api.md#fr-api-006).

### Supply required arguments

**ID:** `frappe.fix.supply-required-arguments` · Choose the actual missing arguments and their values explicitly, accounting for what the API really forwards.

Related diagnostics: [FR-API-007](rules/api.md#fr-api-007).

### Remove manual commit

**ID:** `frappe.fix.remove-manual-commit` · Review removal only when the transaction owner and effect of removal are established. Not every explicit commit should be removed.

Related diagnostics: [FR-TX-001](rules/transactions.md#fr-tx-001).

### Enqueue after commit

**ID:** `frappe.fix.enqueue-after-commit` · Offer after-commit scheduling only for an applicable asynchronous job with a proven dependency on pending writes and the intended timing.

Related diagnostics: [FR-TX-003](rules/transactions.md#fr-tx-003).

### Scaffold patch

**ID:** `frappe.fix.scaffold-patch` · Preview a new incomplete patch stub for an identified missing module. It does not overwrite files, create parent packages or execute the patch.

Related diagnostics: [FR-PT-001](rules/patches.md#fr-pt-001).

### Register patch

**ID:** `frappe.fix.register-patch` · Register an existing intended patch in an explicitly chosen phase. A module with `execute()` alone does not establish intent.

Related diagnostics: [FR-PT-003](rules/patches.md#fr-pt-003).

### Correct patch section

**ID:** `frappe.fix.correct-patch-section` · Correct a verified malformed patch section or add a missing empty section, preserving registration identity and phase.

Related diagnostics: [FR-PT-004](rules/patches.md#fr-pt-004).

### Export bench command

**ID:** `frappe.fix.export-bench-command` · Add an unexported Click command or group function name to the module-level `commands = [...]` list (or create the list if missing).

Related diagnostics: [FR-CMD-001](rules/commands.md#fr-cmd-001).

### Add fixture filter

**ID:** `frappe.fix.add-fixture-filter` · Use an explicitly chosen filter that matches the desired export scope. The extension does not invent filter values.

Related diagnostics: [FR-FX-001](rules/fixtures.md#fr-fx-001).

### Use includes

**ID:** `frappe.fix.use-includes` · Replace the legacy membership helper with a compatible native JavaScript membership call only when behavior matches.

Related diagnostics: [FR-QL-002](rules/quality.md#fr-ql-002).

### Unwrap get doc dict

**ID:** `frappe.fix.unwrap-get-doc-dict` · Remove a redundant wrapper when the supported keyword form has the same construction behavior.

Related diagnostics: [FR-QL-003](rules/quality.md#fr-ql-003).

### Remove debug argument

**ID:** `frappe.fix.remove-debug-argument` · Remove a deliberate debug argument only when you intend the default behavior and the change is equivalent apart from the requested debugging change.

Related diagnostics: [FR-QL-006](rules/quality.md#fr-ql-006).

### Replace cache method

**ID:** `frappe.fix.replace-cache-method` · Review a site-aware cache alternative only when the key namespace, return values and effects can be preserved.

Related diagnostics: [FR-CR-002](rules/correctness.md#fr-cr-002).

### Remove duplicate key

**ID:** `frappe.fix.remove-duplicate-key` · Remove an unintended duplicate literal dictionary entry only when evaluation and the intended retained value are verified.

Related diagnostics: [FR-CR-004](rules/correctness.md#fr-cr-004).

### Use local proxy

**ID:** `frappe.fix.use-local-proxy` · Review a compatible site-local target when a proxy assignment must be changed; do not rewrite arbitrary shared state.

Related diagnostics: [FR-CR-006](rules/correctness.md#fr-cr-006).

### Keyword orderby

**ID:** `frappe.fix.keyword-orderby` · Change the ordering argument only once the exact dependency and equivalent call semantics are verified. The supplied v15 dependency verification is open.

Related diagnostics: [FR-CR-007](rules/correctness.md#fr-cr-007).

### Replace cur frm

**ID:** `frappe.fix.replace-cur-frm` · Replace the global reference only with a verified equivalent local form binding; no guessed receiver.

Related diagnostics: [FR-CR-008](rules/correctness.md#fr-cr-008).

### Use fresh document

**ID:** `frappe.fix.use-fresh-document` · Review a fresh document read for an intended mutation when its ownership, permission and read semantics are appropriate.

Related diagnostics: [FR-CR-011](rules/correctness.md#fr-cr-011).

### Parameterize SQL

**ID:** `frappe.fix.parameterize-sql` · Parameterize proven data values using the supported SQL API. Do not substitute a value placeholder for an identifier or SQL fragment.

Related diagnostics: [FR-SEC-001](rules/security.md#fr-sec-001).

### Add rate limiter

**ID:** `frappe.fix.add-rate-limiter` · Choose the applicable limit and time explicitly when a verified compatible limiter is appropriate. Guest access alone does not justify this change.

Related diagnostics: [FR-SEC-002](rules/security.md#fr-sec-002).

### Enforce permission throw

**ID:** `frappe.fix.enforce-permission-throw` · Use a verified throwing permission check when the intended behavior is to reject unauthorized access. Review changed error and control flow.

Related diagnostics: [FR-SEC-004](rules/security.md#fr-sec-004).

### Scope realtime event

**ID:** `frappe.fix.scope-realtime-event` · Choose the intended verified audience when site-wide delivery is not desired. Do not guess a user, document or room.

Related diagnostics: [FR-SEC-006](rules/security.md#fr-sec-006).

### Use test whitelist

**ID:** `frappe.fix.use-test-whitelist` · Review the actual supported test-only exposure mechanism for a verified test endpoint.

Related diagnostics: [FR-SEC-007](rules/security.md#fr-sec-007).

### Stringify exception

**ID:** `frappe.fix.stringify-exception` · Review a compatible conversion for an exception value only when formatting semantics are established; it is not a sanitization guarantee.

Related diagnostics: [FR-SEC-011](rules/security.md#fr-sec-011).

### Annotate endpoint parameter

**ID:** `frappe.fix.annotate-endpoint-parameter` · Choose the intended verified type after reviewing callers and runtime conversion. No guessed type annotation.

Related diagnostics: [FR-SEC-014](rules/security.md#fr-sec-014).

### Restrict HTTP methods

**ID:** `frappe.fix.restrict-http-methods` · Choose the intended supported write methods explicitly, after reviewing clients and side effects.

Related diagnostics: [FR-SEC-015](rules/security.md#fr-sec-015).

### Remove empty translation

**ID:** `frappe.fix.remove-empty-translation` · Remove a redundant empty translation call only when language, catalogue and surrounding statement behavior are preserved.

Related diagnostics: [FR-TR-001](rules/translations.md#fr-tr-001).

### Remove placeholder wrapper

**ID:** `frappe.fix.remove-placeholder-wrapper` · Remove a placeholder-only wrapper only when the complete formatting and translation behavior is equivalent.

Related diagnostics: [FR-TR-002](rules/translations.md#fr-tr-002).

### Extract translation whitespace

**ID:** `frappe.fix.extract-translation-whitespace` · Move boundary spaces only when exact displayed text, formatting and translation lookup behavior are preserved.

Related diagnostics: [FR-TR-003](rules/translations.md#fr-tr-003).

### Format python after translation

**ID:** `frappe.fix.format-python-after-translation` · Use a stable translation template before formatting, preserving operands, order and conversion behavior.

Related diagnostics: [FR-TR-004](rules/translations.md#fr-tr-004).

### Format JS after translation

**ID:** `frappe.fix.format-js-after-translation` · Use a stable translation key with the supported replacement array, preserving values and escaping.

Related diagnostics: [FR-TR-005](rules/translations.md#fr-tr-005).

### Merge translation literal

**ID:** `frappe.fix.merge-translation-literal` · Merge literal fragments only when the same translation key and catalogue behavior are proven. Do not merge independent translated calls.

Related diagnostics: [FR-TR-006](rules/translations.md#fr-tr-006).

### Wrap label translation

**ID:** `frappe.fix.wrap-label-translation` · Review translation of a verified raw field label only when catalogue and context behavior are equivalent; the contextual label API may need manual review instead.

Related diagnostics: [FR-TR-007](rules/translations.md#fr-tr-007).

### Wrap report label

**ID:** `frappe.fix.wrap-report-label` · Translate an actual report label where supported, without changing business keys.

Related diagnostics: [FR-RP-001](rules/reports.md#fr-rp-001).

### Separate report option

**ID:** `frappe.fix.separate-report-option` · Keep the original stable business value and translated display label in a supported option shape; review consumers of the value.

Related diagnostics: [FR-RP-002](rules/reports.md#fr-rp-002).

### Wrap user message

**ID:** `frappe.fix.wrap-user-message` · Translate an applicable literal message, title or button label without changing callbacks or unrelated arguments.

Related diagnostics: [FR-UX-001](rules/ux.md#fr-ux-001), [FR-UX-002](rules/ux.md#fr-ux-002).

## Settings and guidance actions

These are not automatic source corrections. Ordinary policy changes do not apply to mandatory syntax.

### Suppress occurrence

**ID:** `frappe.fix.suppress-occurrence` · Add a local canonical suppression comment when the file supports it and the selected finding is suppressible.

### Suppress file

**ID:** `frappe.fix.suppress-file` · Hide the chosen ordinary diagnostic in the selected file at an explicit app policy scope. Give a meaningful reason.

### Suppress app

**ID:** `frappe.fix.suppress-app` · Hide the chosen ordinary diagnostic across the selected app scope. Review the impact and give a reason.

### Disable global rule

**ID:** `frappe.fix.disable-global-rule` · Disable one ordinary rule at the workspace level, if more specific settings do not keep it enabled. This is not the master switch.

### Set app rule severity

**ID:** `frappe.fix.set-app-rule-severity` · Change the selected rule's severity in the chosen app policy layer.

### Reset app override

**ID:** `frappe.fix.reset-app-override` · Remove the selected local workspace-app rule or app override to restore inheritance. Review the resulting settings.

### Open app config

**ID:** `frappe.fix.open-app-config` · Open the existing app policy file or show creation guidance when absent. No automatic policy creation.

### Review finding

**ID:** `frappe.fix.review-finding` · Explain the finding and navigate to relevant source when available. Does not edit code or run a command.

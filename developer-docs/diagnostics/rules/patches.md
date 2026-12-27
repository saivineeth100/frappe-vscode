# Patch diagnostics

[Quick actions and reviewed fixes](../quick-actions.md)

[Diagnostics reference](../README.md) · [Configuration and suppression](../configuration.md)

Patches change existing site data or schema during migration. The extension inspects registrations and source statically: it never imports a patch module, executes inline statements, reads a live Patch Log, or runs migration. The four rules are native diagnostics, not Semgrep translations.

## Rules in this category

| Diagnostic | Default severity | Enabled | Configurable |
|---|---|---|---|
| [FR-PT-001 — Invalid registered patch entry](#fr-pt-001) | Error | Yes | Yes |
| [FR-PT-002 — Duplicate registered patch](#fr-pt-002) | Warning | Yes | Yes |
| [FR-PT-003 — Unregistered Python patch](#fr-pt-003) | Information | No | Yes |
| [FR-PT-004 — Invalid patch section or entry syntax](#fr-pt-004) | Error | Yes | Yes |

## Applicability

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-PT-001` | `target-module` | PATCHES | all | patches-source | any | — |
| `FR-PT-001` | `execute-function` | PATCHES | all | patches-source | any | — |
| `FR-PT-002` | `duplicate-entry` | PATCHES | all | patches-source | any | — |
| `FR-PT-003` | `unregistered-module` | PYTHON | all | patch-module | any | — |
| `FR-PT-004` | `section-entry` | PATCHES | all | patches-source | any | — |

The role `patches-source` means the verified app-package registration file or an explicitly typed patch-list snippet. Ordinary text files are not patch lists. `patch-module` requires a uniquely identified Python module inside the owning app's top-level `patches/` package. Syntax and duplication can be checked on a pathless patch-list snippet, but authoritative target resolution requires verified application context. Version profile `any` does not remove the need for version-specific evidence for a particular runtime format.

## How patch registration works

Frappe's [deployment migration guide](https://docs.frappe.io/framework/user/en/guides/deployment/migrations) explains the relationship between app registration and a Python migration entry point. The [database migrations reference](https://docs.frappe.io/framework/user/en/database-migrations) describes the sectioned format and inline statement form. The approved patch grammar and registration source review (12 December 2026) also recorded the [v14 patch handler](https://raw.githubusercontent.com/frappe/frappe/version-14/frappe/modules/patch_handler.py); this is a retained branch-head reference, not a fresh fetch or proof of installed runtime behavior.

Compare the actual [v15 patch handler](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/modules/patch_handler.py) (`get_patches_from_app`, `parse_as_configfile`, `execute_patch`, `executed`) and [v16 patch handler](https://raw.githubusercontent.com/frappe/frappe/version-16/frappe/modules/patch_handler.py) for version-specific dispatch and logging.

```mermaid
flowchart TD
    A[App package patches.txt] --> B{Entry format}
    B -->|Module token| C[Resolve module in captured index]
    C --> D[Check effective execute export]
    B -->|Inline execute| E[Check isolated Python payload syntax]
    C -. proven missing .-> F[FR-PT-001]
    D -. proven invalid .-> F
    E -. malformed .-> G[FR-PT-004]
    A --> H[Compare registration occurrences and keys]
    H -. repeated .-> I[FR-PT-002]
    J[Owned patch module with execute] --> K[Check owning app registration]
    K -. proven absent .-> L[FR-PT-003]
```

The diagram depicts static validation, not patch execution. Source ownership, completeness and actual exported symbols matter; unresolved context is not evidence of absence.

### Schema phases

```mermaid
flowchart LR
    A[Registered pre-model-sync patches] --> B[Standard DocType schema synchronization]
    B --> C[Registered post-model-sync patches]
    C --> D[Remaining migration operations]
```

Select a phase according to the migration's data and schema dependencies. A migration that reads a field before it is removed has different requirements from a backfill of a field introduced by the new schema. The [v15 and v16 handler source](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/modules/patch_handler.py) describes this sequence; the [migration orchestrator](https://github.com/frappe/frappe/blob/develop/frappe/migrate.py) provides the broader lifecycle. In the inspected develop-branch `SiteMigration`, fixture and customization synchronization occurs in `post_schema_updates`, after `run_schema_updates`.

Do not assume that a custom field delivered by a fixture is already available during post-model-sync. Check the installed version and application-specific hooks. Do not infer that phase placement alone makes a migration safe. The examples below are original illustrative application code, not executed migrations or copies of framework source.

<a id="fr-pt-001"></a>
## Invalid registered patch entry (FR-PT-001)

**Default:** Error · enabled · configurable.

A registration must identify a real module with an effective callable entry point that can be invoked without arguments. Failing either prerequisite can prevent a pending patch from running successfully. The two branches share the same configurable diagnostic ID.

### Example context — app layout

The illustrative app package contains the registration file and the intended patch module:

```text
my_app/                  # Repository root
└── my_app/              # Indexed app package
    ├── patches.txt
    └── patches/
        ├── __init__.py
        └── v1_0/
            ├── __init__.py
            └── backfill_task_priority.py
```

### Target-module

**What changes:** `backfill_task_priorty` → **`backfill_task_priority`** — match the verified module path in the unreleased patch list.

<details>
<summary>View original code</summary>

**Before — misspelled registered module**

The app has the file `my_app/patches/v1_0/backfill_task_priority.py` shown above. Its intended registration has been misspelled in an unreleased patch list.

```text
[pre_model_sync]
[post_model_sync]
my_app.patches.v1_0.backfill_task_priorty
```

</details>

**After — use the verified module path**

```text
[pre_model_sync]
[post_model_sync]
my_app.patches.v1_0.backfill_task_priority
```

**Basis:** The [Frappe deployment migration guide](https://docs.frappe.io/framework/user/en/guides/deployment/migrations) documents the package-relative dotted module registration. The [v15 handler](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/modules/patch_handler.py) (`execute_patch`) resolves the registered module's entry point. The corrected spelling is a project-specific choice backed by the actual example file, not a universal suggested rename. For a previously distributed registration, assess the migration history and execution key before changing it.

Detection requires a structurally valid module token and a complete authorized lookup. Reasons are `missing-module` (proven absent) and `not-module` (the name resolves to a proven function, method, class or variable rather than a module). A denied or unreadable target, ambiguous owner, incomplete index or unresolved binary does not prove either reason. A verified cross-app module can satisfy structural resolution even when runtime availability is unverified.

### Execute-function

**What changes:** `execute(default_priority)` → **`execute()`**; pass the application-selected `"Medium"` to `backfill_priority` inside the entry point.

<details>
<summary>View original code</summary>

**Before — incompatible mandatory parameter**

`my_app/patches/v1_0/backfill_task_priority.py` is a verified registered module. The project has an existing helper `backfill_priority` that accepts a default priority, and its migration design specifies Medium for this backfill.

```python
from my_app.migrations.task_priority import backfill_priority

def execute(default_priority):
    backfill_priority(default_priority)
```

</details>

**After — supply the application-selected value within a zero-argument entry point**

```python
from my_app.migrations.task_priority import backfill_priority

def execute():
    backfill_priority("Medium")
```

**Basis:** [`execute_patch` in the v16 handler](https://raw.githubusercontent.com/frappe/frappe/version-16/frappe/modules/patch_handler.py) obtains the callable and invokes it without application arguments. The [migration guide](https://docs.frappe.io/framework/user/en/guides/deployment/migrations) describes the patch entry point. Choosing the actual data value and helper is the developer's migration decision. Do not blindly remove arguments or invent values just to satisfy the signature check.

| Proven effective module export | Result |
|---|---|
| No `execute` binding, only `helper` or nested/class method | `missing-execute` |
| `execute = 7` | `noncallable-execute` |
| `def execute(value): ...` or required keyword-only argument | `incompatible-execute` |
| `def execute(): ...` | No finding from this branch |
| `def execute(value=None): ...` or compatible variadic signature | No finding from this branch |
| Verified callable import/re-export compatible with zero arguments | No finding from this branch |
| Opaque reassignment, async or unverified callable semantics | Incomplete coverage, review |

The second branch runs only for a proven module. A missing or unresolved module does not also produce a missing-execute finding. The extension does not judge the migration's data transformations by the signature alone.

### Quick actions and suppression

`scaffold-patch` may create the exact proven missing Python file only within an authorized custom app and an existing verified parent package. A created stub is incomplete migration code, not a successful fix for the application's data.

No overwrite, directory/initializer creation, automatic migration or Fix All. An existing module with an incompatible or missing entry point requires manual review. The independent New Patch command has a separate guarded workflow and is not an expansion of this diagnostic action.

The highlight and occurrence anchor refer to the registered module token. Prefer a standalone preceding canonical suppression comment if appropriate; see [safe suppression](#safe-suppression-for-patch-lists). No automatic path replacement is offered by this rule.

<a id="fr-pt-002"></a>
## Duplicate registered patch (FR-PT-002)

**Default:** Warning · enabled · configurable.

Repeated registrations need review because the same module can be scheduled more than once, or the registration list can become invalid. Distinguish the module identity from the recorded execution key. The [database migrations reference, Patch execution order](https://docs.frappe.io/framework/user/en/database-migrations) documents unique registration lines and intentional suffix-based reruns. The [v15 handler](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/modules/patch_handler.py) compares the registered key with recorded successful patches; module dispatch uses the first module token.

### Duplicate-entry

**What changes:** Remove **one duplicate registration** of `my_app.patches.v1_0.backfill_task_priority` in the unreleased list; retain its intended phase.

<details>
<summary>View original code</summary>

**Before — accidental duplicate in an unreleased list**

```text
[pre_model_sync]
[post_model_sync]
my_app.patches.v1_0.backfill_task_priority
my_app.patches.v1_0.backfill_task_priority
```

</details>

**After — keep a single intended registration**

```text
[pre_model_sync]
[post_model_sync]
my_app.patches.v1_0.backfill_task_priority
```

**Basis:** The migration reference's unique-line requirement and the [v16 handler's `parse_as_configfile`](https://raw.githubusercontent.com/frappe/frappe/version-16/frappe/modules/patch_handler.py) establish the rationale for removing this accidental duplicate. This example is restricted to an unreleased list with no intention to run twice. Do not apply the same deletion mechanically to existing deployed history.

**Review-only example — intentional rerun**

```text
[pre_model_sync]
[post_model_sync]
my_app.patches.v1_0.backfill_task_priority # original-release
my_app.patches.v1_0.backfill_task_priority # intentional-rerun
```

The extension reports the second occurrence as a repeated module with a distinct execution key. The suffix may intentionally request a new run; it is not disposable text. Preserve the keys and review whether both executions are intended. If they are intentional, use scoped suppression rather than changing the keys.

```mermaid
flowchart TD
    A[Later valid registration] --> B{Same exact dotted module as earlier entry?}
    B -->|Yes| C{Different execution key or proven phase?}
    C -->|No| D[Duplicate module warning]
    C -->|Yes| E[Repeated module warning: review rerun or phase]
    B -->|No| F{Same exact inline entry?}
    F -->|Yes| G[Duplicate inline warning]
    F -->|No| H[No duplicate finding]
```

The detector compares exact case-sensitive module identities within one document, in textual order. It relates each later occurrence to the first. A phase-only difference is not necessarily a different Patch Log key. Exact repeated inline entries also warn; unrelated code, unsupported syntax and distinct payloads are not equated. Unknown phase does not cancel an independently proven same-key duplicate. The detector never queries site history or predicts the number of executions.

### Quick actions and suppression

There is no automatic deletion, suffix normalization, relocation or deduplication. Review the first and later entries, actual release history and intended phase. The later dotted token or inline payload is highlighted. Occurrence suppression associates with the first token of the later registration, not the first occurrence. Use [safe suppression](#safe-suppression-for-patch-lists).

### Example — suppress an intentional repeated module

Only use this if both registrations are intentionally retained; the standalone directive does not alter their execution keys.

```text
[pre_model_sync]
[post_model_sync]
my_app.patches.v1_0.backfill_task_priority # original-release
# frappe-ignore: FR-PT-002
my_app.patches.v1_0.backfill_task_priority # intentional-rerun
```
See [safe suppression](#safe-suppression-for-patch-lists) for anchor and execution-key restrictions.

<a id="fr-pt-003"></a>
## Unregistered Python patch (FR-PT-003)

**Default:** Information · disabled (opt-in) · configurable.

**Current behavior:** Optional exact owned patch-module, callable execute, complete ordered registration absence (including suffix and phase identities); cannot prove intended registration from execute alone. Advisory message possible unregistered module; no automatic intent or execution history claim.

### Applicability

See the category applicability matrix above.

### Examples and limits

**Matching case:** Opt-in actual patch module absent from complete registry => review.

**Nonmatching or legitimate case:** Known suffix registration, inline registration evaluated by own identity, nonpatch helper excluded.

**Unknown context:** Incomplete registration or owner => partial; no action.

### Quick actions and suppression

register-patch only verified intended patch selected by developer with explicit phase and identity/parent guards. All original action safety gates still apply. See [quick actions](../quick-actions.md) and [configuration and suppression](../configuration.md).

### Source and rationale

- `frappe-version-15/frappe/modules/patch_handler.py` lines 101–129 (SHA-256 `36da2498a2b793374f39f645e8a7dbcc655874a779d063370eead264417db39c`).
- `frappe-version-15/frappe/patches/v10_0/enhance_security.py` lines 5–8 (SHA-256 `63ca3e4f02f5804a1696d7a56226a32eff033d063e0752fe714186770ebdd3b1`).
- `frappe-version-15/frappe/patches.txt` lines 76–76 (SHA-256 `a264a3dc74dc82ccaf5b8ef7ec38357a09c6273232a6f2614a4a891435ada2bc`).

The v15 corpus supports these bounded conditions; unknown version, binding, source role or required proof cannot be replaced by assumptions. Runtime acceptance remains pending.

Retained reference links (the current scoped contract above governs; mutable branches and upstream style selectors are not unconditional runtime rules):

- [database migrations reference, Writing a patch and Post-Model sync patches](https://docs.frappe.io/framework/user/en/database-migrations)
- [v16 handler](https://raw.githubusercontent.com/frappe/frappe/version-16/frappe/modules/patch_handler.py)

<a id="fr-pt-004"></a>
## Invalid patch section or entry syntax (FR-PT-004)

**Default:** Error · enabled · configurable.

Frappe supports a sectionless registration format and a sectioned format, as well as explicit one-line Python statements. This rule validates the approved static subset without executing or guessing unsupported syntax. It is configurable patch grammar checking, separate from the mandatory syntax diagnostic in Python, JavaScript and JSON.

### Section-entry

**What changes:** `[post_model_syn]` → **`[post_model_sync]`** — correct the intended phase header without moving the patch.

<details>
<summary>View original code</summary>

**Before — incorrect phase header**

```text
[pre_model_sync]
[post_model_syn]
my_app.patches.v1_0.backfill_task_priority
```

</details>

**After — select and spell the intended phase correctly**

```text
[pre_model_sync]
[post_model_sync]
my_app.patches.v1_0.backfill_task_priority
```

**Basis:** The [v15 patch handler's `PatchType` and `parse_as_configfile`](https://raw.githubusercontent.com/frappe/frappe/version-15/frappe/modules/patch_handler.py) and [Frappe's documented sectioned format](https://docs.frappe.io/framework/user/en/database-migrations) establish the two valid phase identifiers. Correction is appropriate only when the developer confirms the intended post-sync phase and the whole list remains valid. An unrecognized name alone does not establish which phase was intended.

**What changes:** `execute:` → **`execute:print("Migration marker")`** — illustrates a complete inline statement only if that statement is actually intended; review the migration.

<details>
<summary>View original code</summary>

**Before — empty inline statement**

```text
execute:
```

</details>

**After — review the intended migration; use a complete statement if one is genuinely required**

```text
execute:print("Migration marker")
```

**Basis:** The [v16 handler's module documentation and `execute_patch`](https://raw.githubusercontent.com/frappe/frappe/version-16/frappe/modules/patch_handler.py) show the inline Python statement format. This is a syntax illustration, not a replacement for a real migration. A log message does not migrate data. Recover the intended statement from the application change or remove an accidental unreleased entry after review; never invent migration logic to eliminate the diagnostic.

| Reason | Detection and review guidance |
|---|---|
| `unknown-section` | Unrecognized section name; confirm the intended phase before replacing it. |
| `duplicate-section` | Later occurrence of a valid header; inspect both bodies and order, no automatic merge. |
| `malformed-section` | Malformed header or unsupported trailing header text; repair the actual header only when phase and body are unambiguous. |
| `entry-before-section` | Entries precede the first header in a sectioned file; review their intended phase, no automatic movement. |
| `missing-section` | A required named phase is absent in a verified sectioned runtime contract; report at EOF. An empty file or valid plain list is not missing a phase. |
| `malformed-module` | Invalid dotted identifier token, such as `app..patch` or `app.class`; no target lookup for that token. |
| `empty-execute` | Missing non-whitespace inline payload; inspect intended migration. |
| `invalid-execute` | Proven invalid isolated Python payload; correct actual syntax without executing it. |

### Supported formats and limitations

- Headerless valid module registrations have the implicit pre phase. Empty or comment-only input is valid. In the verified sectioned contract both named sections are required; empty sections are allowed. Their textual order does not determine migration phase order. If the version is unknown, the missing-section semantic check is incomplete. Invalid/unknown headers prevent speculative phase inference and redundant missing-phase errors.
- Module tokens in the approved strict grammar are two or more dot-separated Python identifiers, excluding keywords. Preserve case and whitespace-delimited `#` suffixes. `module#note` is not a valid supported module token. Unsupported argument-like suffixes and continuation forms are incomplete coverage rather than asserted runtime violations.
- The inline statement's actual source is retained, including `#` within quoted text. Only proven syntax errors are reported; there is no normal nested Python diagnostic execution for the payload. `finally:` and ambiguous additional `execute:` substrings are preserved with incomplete semantic coverage. These are extension boundaries, not a claim that every supported Frappe version rejects those forms.

### Quick actions and suppression

`correct-patch-section` is a reviewed correction only for an unknown/malformed header with complete unambiguous body and an explicitly selected unused valid phase, or for the exact proven missing-header insertion at a valid boundary without changing existing phases or keys.

No action for duplicate headers, mixed/ambiguous lists, invalid payloads or incompatible issues. No Fix All. Invalid module/inline grammar is reviewed manually. Suppression anchors refer to the actual header/entry prefix. EOF missing-phase has no inline suppression action; use scoped policy if justified. Suppressing the grammar check never makes an invalid token an eligible module for target checking.

## Safe suppression for patch lists

A trailing comment on a module registration can change its recorded execution identity. Do not add a comment to an existing key merely to suppress a warning. Prefer an adjacent standalone comment in a verified safe position, or use file/app policy.

See the [FR-PT-002 intentional rerun suppression example](#fr-pt-002).

This is an extension-specific suppression syntax documented in [configuration](../configuration.md). The reason for retaining both entries must be established separately from the warning. A blank-line gap does not associate a preceding directive with the entry. An existing genuine suffix comment may be interpreted by the extension according to policy, but generated suppression edits must not modify the execution key. Text inside an inline payload is not a patch-list suppression comment.

`nosemgrep` does not apply to these native rules. A suppression is not proof that a migration is correct or safe.

## Related documentation

- [Transaction diagnostics](transactions.md) — review transaction boundaries for migration code.
- [DocType and field diagnostics](doctype.md) — check the effective schema used by application code.
- [API diagnostics](api.md) — verify callable contracts and availability.
- [Configuration and suppression](../configuration.md) — enablement, severity and policy.

## Source and verification scope

The public references above were inspected on 13 December 2026. The official migration documentation and readable v15/v16 handler sources establish the cited formats and invocation behavior. Branch URLs are not immutable release pins. The v14 handler URL could not be reopened in this review; the previously approved v14–v16 design and its required release-specific checks are retained, not freshly certified.

No upstream Semgrep selector is assigned to these rules. No examples, migrations, native parser tests or editor rendering have been executed.

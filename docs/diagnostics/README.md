# Diagnostics

[Home](../index.md) · [Settings](configuration.md) · [Quick fixes](quick-actions.md)

## Understand a finding

Open VS Code’s Problems panel or hover over an underlined section of code to see a diagnostic. Each finding has an `FR-...` code. Search the [rule index](#find-a-rule-by-code) for that code to find a clear explanation, example and available quick fixes.

| Severity | Meaning |
|---|---|
| Error | A proven condition that needs attention, such as invalid syntax or an incompatible verified reference. |
| Warning | A risk, compatibility issue or policy concern worth reviewing. |
| Information | A suggestion or coverage notice, not necessarily a defect. |

Some optional coding conventions are off by default. A finding does not prove an exploitable security problem or guarantee a safe fix. Checks depend on available source, metadata and verified framework behavior. Missing information is not proof that code is invalid.

## Rule categories

| Category | Rules |
|---|---:|
| [APIs and callable targets](rules/api.md) | 7 |
| [Frappe correctness](rules/correctness.md) | 12 |
| [DocTypes and fields](rules/doctype.md) | 8 |
| [Fixtures](rules/fixtures.md) | 1 |
| [Hooks and controllers](rules/hooks.md) | 16 |
| [Patches](rules/patches.md) | 4 |
| [Performance](rules/performance.md) | 1 |
| [Coding style](rules/quality.md) | 6 |
| [Reports](rules/reports.md) | 2 |
| [Security reviews](rules/security.md) | 15 |
| [Source syntax and core files](rules/system.md) | 2 |
| [Transactions and background jobs](rules/transactions.md) | 4 |
| [Translations](rules/translations.md) | 7 |
| [User-facing messages](rules/ux.md) | 2 |

## Find a rule by code

| Code | What it checks | Severity | Default |
|---|---|---|---|
| [FR-API-001](rules/api.md#fr-api-001) | API or hook unavailable in your version | Warning | On |
| [FR-API-002](rules/api.md#fr-api-002) | Deprecated API | Warning | On |
| [FR-API-003](rules/api.md#fr-api-003) | Deprecated keyword argument | Warning | On |
| [FR-API-004](rules/api.md#fr-api-004) | Invalid background job target | Error | On |
| [FR-API-005](rules/api.md#fr-api-005) | Invalid client request endpoint | Error | On |
| [FR-API-006](rules/api.md#fr-api-006) | Invalid Python callable target | Warning | On |
| [FR-API-007](rules/api.md#fr-api-007) | Missing required call arguments | Warning | On |
| [FR-CR-001](rules/correctness.md#fr-cr-001) | Site-specific state evaluated at import time | Error | On |
| [FR-CR-002](rules/correctness.md#fr-cr-002) | Raw cache access review | Warning | On |
| [FR-CR-003](rules/correctness.md#fr-cr-003) | Child table changed during iteration | Error | On |
| [FR-CR-004](rules/correctness.md#fr-cr-004) | Duplicate dictionary key | Error | On |
| [FR-CR-005](rules/correctness.md#fr-cr-005) | Global Redis flush | Error | On |
| [FR-CR-006](rules/correctness.md#fr-cr-006) | Overwriting a Frappe local proxy | Error | On |
| [FR-CR-007](rules/correctness.md#fr-cr-007) | Query ordering compatibility | Error | On |
| [FR-CR-008](rules/correctness.md#fr-cr-008) | Global current form review | Information | On |
| [FR-CR-009](rules/correctness.md#fr-cr-009) | Debounce lifetime review | Information | On |
| [FR-CR-010](rules/correctness.md#fr-cr-010) | Runtime monkey patch review | Warning | On |
| [FR-CR-011](rules/correctness.md#fr-cr-011) | Cached document mutation | Warning | On |
| [FR-CR-012](rules/correctness.md#fr-cr-012) | Child table script placement | Warning | On |
| [FR-DT-001](rules/doctype.md#fr-dt-001) | Unknown DocType | Error | On |
| [FR-DT-002](rules/doctype.md#fr-dt-002) | Unknown field | Error | On |
| [FR-DT-003](rules/doctype.md#fr-dt-003) | Invalid field relationship | Error | On |
| [FR-DT-004](rules/doctype.md#fr-dt-004) | Incompatible Single DocType read | Warning | On |
| [FR-DT-005](rules/doctype.md#fr-dt-005) | Submit hook on a non-submittable DocType | Warning | On |
| [FR-DT-006](rules/doctype.md#fr-dt-006) | Incompatible Single DocType write | Error | On |
| [FR-DT-007](rules/doctype.md#fr-dt-007) | Non-table field used as table | Error | On |
| [FR-DT-008](rules/doctype.md#fr-dt-008) | Non-DB field used in database query | Error | On |
| [FR-FX-001](rules/fixtures.md#fr-fx-001) | Broad fixture export | Warning | On |
| [FR-HK-001](rules/hooks.md#fr-hk-001) | Unresolved hook target | Error | On |
| [FR-HK-002](rules/hooks.md#fr-hk-002) | Permission query handler signature | Error | On |
| [FR-HK-003](rules/hooks.md#fr-hk-003) | Permission handler signature | Error | On |
| [FR-HK-004](rules/hooks.md#fr-hk-004) | Document event handler signature | Error | On |
| [FR-HK-005](rules/hooks.md#fr-hk-005) | Unknown document event | Warning | On |
| [FR-HK-006](rules/hooks.md#fr-hk-006) | Website or social hook signature | Error | On |
| [FR-HK-007](rules/hooks.md#fr-hk-007) | Wrong override or mixin target | Error | On |
| [FR-HK-008](rules/hooks.md#fr-hk-008) | Conflicting app overrides | Warning | On |
| [FR-HK-009](rules/hooks.md#fr-hk-009) | Override target is not whitelisted | Error | On |
| [FR-HK-010](rules/hooks.md#fr-hk-010) | Unrecognized hook name review | Information | Opt-in |
| [FR-HK-011](rules/hooks.md#fr-hk-011) | Unknown scheduler event | Error | On |
| [FR-HK-012](rules/hooks.md#fr-hk-012) | Deprecated hook or event | Warning | On |
| [FR-HK-013](rules/hooks.md#fr-hk-013) | Missing hook asset | Error | On |
| [FR-HK-014](rules/hooks.md#fr-hk-014) | Hook expression could not be checked | Information | On |
| [FR-HK-015](rules/hooks.md#fr-hk-015) | Controller replacement review | Warning | Opt-in |
| [FR-HK-016](rules/hooks.md#fr-hk-016) | Controller lifecycle method naming review | Information | Opt-in |
| [FR-MOD-001](rules/modules.md#fr-mod-001) | Module not listed in modules.txt | Warning | On |
| [FR-PF-001](rules/performance.md#fr-pf-001) | Repeated query in a loop | Information | On |
| [FR-PT-001](rules/patches.md#fr-pt-001) | Invalid registered patch | Error | On |
| [FR-PT-002](rules/patches.md#fr-pt-002) | Duplicate patch registration | Warning | On |
| [FR-PT-003](rules/patches.md#fr-pt-003) | Possible unregistered patch module | Information | Opt-in |
| [FR-PT-004](rules/patches.md#fr-pt-004) | Invalid patch entry syntax | Error | On |
| [FR-QL-001](rules/quality.md#fr-ql-001) | Single parameter named args | Information | Opt-in |
| [FR-QL-002](rules/quality.md#fr-ql-002) | Legacy in_list helper | Warning | On |
| [FR-QL-003](rules/quality.md#fr-ql-003) | Redundant get_doc dict construction | Information | Opt-in |
| [FR-QL-004](rules/quality.md#fr-ql-004) | Print statement review | Information | Opt-in |
| [FR-QL-005](rules/quality.md#fr-ql-005) | Map or filter coding style | Information | Opt-in |
| [FR-QL-006](rules/quality.md#fr-ql-006) | Query debug argument review | Information | Opt-in |
| [FR-RP-001](rules/reports.md#fr-rp-001) | Untranslated report label | Warning | On |
| [FR-RP-002](rules/reports.md#fr-rp-002) | Translated values used as business values | Warning | On |
| [FR-SEC-001](rules/security.md#fr-sec-001) | SQL interpolation review | Warning | On |
| [FR-SEC-002](rules/security.md#fr-sec-002) | Guest-accessible endpoint review | Information | On |
| [FR-SEC-003](rules/security.md#fr-sec-003) | Broad destructive database operation | Warning | On |
| [FR-SEC-004](rules/security.md#fr-sec-004) | Ignored permission check | Error | On |
| [FR-SEC-005](rules/security.md#fr-sec-005) | Permission bypass inside endpoint | Warning | On |
| [FR-SEC-006](rules/security.md#fr-sec-006) | Site-wide realtime event review | Warning | On |
| [FR-SEC-007](rules/security.md#fr-sec-007) | Unprotected test endpoint | Error | On |
| [FR-SEC-008](rules/security.md#fr-sec-008) | Broad All-role permission review | Warning | On |
| [FR-SEC-009](rules/security.md#fr-sec-009) | Session identity switching review | Information | Opt-in |
| [FR-SEC-010](rules/security.md#fr-sec-010) | Filesystem access review | Information | Opt-in |
| [FR-SEC-011](rules/security.md#fr-sec-011) | Exception formatting review | Information | On |
| [FR-SEC-012](rules/security.md#fr-sec-012) | Dynamic execution review | Information | On |
| [FR-SEC-013](rules/security.md#fr-sec-013) | Template rendering review | Information | On |
| [FR-SEC-014](rules/security.md#fr-sec-014) | Endpoint annotation review | Information | Opt-in |
| [FR-SEC-015](rules/security.md#fr-sec-015) | Side effects in safe HTTP endpoint | Warning | On |
| [FR-SYS-001](rules/system.md#fr-sys-001) | Invalid source syntax | Error | On |
| [FR-SYS-002](rules/system.md#fr-sys-002) | Framework core file advisory | Information | Opt-in |
| [FR-TR-001](rules/translations.md#fr-tr-001) | Empty translation key | Information | On |
| [FR-TR-002](rules/translations.md#fr-tr-002) | Placeholder-only translation key | Information | Opt-in |
| [FR-TR-003](rules/translations.md#fr-tr-003) | Boundary whitespace in translation key | Information | On |
| [FR-TR-004](rules/translations.md#fr-tr-004) | Python formatting before translation | Warning | On |
| [FR-TR-005](rules/translations.md#fr-tr-005) | JavaScript formatting before translation | Warning | On |
| [FR-TR-006](rules/translations.md#fr-tr-006) | Split translation key review | Information | On |
| [FR-TR-007](rules/translations.md#fr-tr-007) | Untranslated field label in translated message | Warning | On |
| [FR-TX-001](rules/transactions.md#fr-tx-001) | Manual commit in a framework-owned transaction | Warning | On |
| [FR-TX-002](rules/transactions.md#fr-tx-002) | Post-save changes not persisted | Error | On |
| [FR-TX-003](rules/transactions.md#fr-tx-003) | Background job timing review | Information | On |
| [FR-TX-004](rules/transactions.md#fr-tx-004) | External side effects during transaction hooks | Warning | On |
| [FR-UX-001](rules/ux.md#fr-ux-001) | Untranslated user-facing message | Warning | On |
| [FR-UX-002](rules/ux.md#fr-ux-002) | Untranslated custom button label | Warning | On |

73 rules are on by default, including mandatory syntax; 14 are opt-in. [Change diagnostic settings](configuration.md).

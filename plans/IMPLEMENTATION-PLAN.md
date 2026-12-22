# Frappe VS Code — Implementation plan

Implement the ten plans in order, reusing existing code and completing the dependent tasks and tests. The task IDs below are implementation/dependency and verification identifiers, not separate approval cycles. All source implementation and runtime qualification are pending.

## Implementation order

| Plan | Task range | Scope |
|---|---:|---|
| [01-foundation.md](plans/01-foundation.md) | 01–02 | Environment, source and model foundations |
| [02-parsers-and-index.md](plans/02-parsers-and-index.md) | 03–03 | Parsers, semantic facts and index projections |
| [03-engine-and-storage.md](plans/03-engine-and-storage.md) | 04–05 | Validation engine, policy and atomic storage |
| [04-diagnostic-rules.md](plans/04-diagnostic-rules.md) | 06–18 | All diagnostic rule categories |
| [05-prospective-and-actions.md](plans/05-prospective-and-actions.md) | 19–20 | Prospective proof and quick actions |
| [06-diagnostics-integration.md](plans/06-diagnostics-integration.md) | 21–22 | LSP/MCP and independent diagnostics release |
| [07-bench-and-site.md](plans/07-bench-and-site.md) | 23–38 | Shared host services, Bench, sites and apps |
| [08-editor-and-scaffolds.md](plans/08-editor-and-scaffolds.md) | 39–68 | Editor intelligence, navigation and scaffolds |
| [09-workbench-and-ai.md](plans/09-workbench-and-ai.md) | 69–88 | Explorer, tests, debugging, Inspector, live-site tools, AI/MCP and CI |
| [10-final-release.md](plans/10-final-release.md) | 89–94 | Documentation closure, packaging and final verification |

## Dependency sequence

```mermaid
flowchart TD
  A[01 Foundation] --> B[02 Shared parsers and lookup ports]
  B --> C[03 Validation and atomic SQLite cutover]
  C --> D[04 All diagnostic rules]
  D --> E[05 Prospective validation and quick actions]
  E --> F[06 LSP/MCP and diagnostics qualification]
  F --> G[07 Bench and site management]
  G --> H[08 Editor intelligence and scaffolds]
  H --> I[09 Explorer and workbench features]
  I --> J[10 Integrated verification and packaging]
```

| Order | Task | Prerequisite | Feature identities |
|---:|---|---|---|
| 01 | `WP-00` — Local development setup and native parser compatibility | Local checkout and relevant dependencies | — |
| 02 | `WP-01` — Common source, dependency and model contracts | WP-00 | — |
| 03 | `WP-02` — Shared parsers, facts, lookup ports and fixture inputs | WP-01 | — |
| 04 | `WP-03` — Validation engine, policy and mandatory system rules | WP-02 | — |
| 05 | `WP-04-A` — Persistence and targeted prospective validation — storage foundation | WP-03 | — |
| 06 | `WP-R01` — Doctype diagnostics | WP-04-A | — |
| 07 | `WP-R02` — Hooks diagnostics | WP-R01 | F035 |
| 08 | `WP-R03` — Api diagnostics | WP-R02 | — |
| 09 | `WP-R04` — Transactions diagnostics | WP-R03 | — |
| 10 | `WP-R05` — Performance diagnostics | WP-R04 | — |
| 11 | `WP-R06` — Patches diagnostics | WP-R05 | F037 |
| 12 | `WP-R07` — Fixtures diagnostics | WP-R06 | — |
| 13 | `WP-R08` — Quality diagnostics | WP-R07 | — |
| 14 | `WP-R09` — Correctness diagnostics | WP-R08 | — |
| 15 | `WP-R10` — Security diagnostics | WP-R09 | — |
| 16 | `WP-R11` — Translations diagnostics | WP-R10 | — |
| 17 | `WP-R12` — Reports diagnostics | WP-R11 | — |
| 18 | `WP-R13` — Ux diagnostics | WP-R12 | — |
| 19 | `WP-04-B` — Persistence and targeted prospective validation — prospective proof | WP-R13 | F017 |
| 20 | `WP-05` — Action planning and provider registration | WP-04-B | F049, F050, F051, F052, F053, F054, F055, F056, F057, F058, F059, F060, F061 |
| 21 | `WP-06` — LSP/MCP cutover and client action integration | WP-05 | — |
| 22 | `WP-07` — Repository documentation, native packaging and release verification | WP-06 | — |
| 23 | `S01` — Host/session admission and lifecycle | WP-07 | — |
| 24 | `S02` — Host effect admission and dispatch | S01 | — |
| 25 | `S03` — Shared webview lifecycle | S02 | — |
| 26 | `I-F012` — Automatic Bench & Cross-App Import Resolution | S03 | F012 |
| 27 | `I-F011` — Site Switcher (Status Bar) | I-F012 | F011 |
| 28 | `I-F009` — Environment Health Check | I-F011 | F009 |
| 29 | `I-F001` — Site Management | I-F009 | F001 |
| 30 | `I-F002` — Developer Mode | I-F001 | F002 |
| 31 | `I-F003` — Server Control | I-F002 | F003 |
| 32 | `I-F004` — App Management | I-F003 | F004 |
| 33 | `I-F006` — Maintenance & Build | I-F004 | F006 |
| 34 | `I-F007` — Interactive Console | I-F006 | F007 |
| 35 | `I-F010` — Bench Control Panel | I-F007 | F010 |
| 36 | `I-F013` — Smart Cache & Build Nudges | I-F010 | F013 |
| 37 | `I-F014` — New App Wizard | I-F013 | F014 |
| 38 | `I-F075` — Site backup, restore and clone | I-F014 | F075 |
| 39 | `I-F018` — DocType Autocomplete | I-F075 | F018 |
| 40 | `I-F019` — Field Autocomplete | I-F018 | F019 |
| 41 | `I-F020` — `eval:` Expression IntelliSense | I-F019 | F020 |
| 42 | `I-F034` — Dotted Path Autocomplete | I-F020 | F034 |
| 43 | `I-F036` — Section & Dotted Path Autocomplete | I-F034 | F036 |
| 44 | `I-F038` — Patches (`patches.txt`) | I-F036 | F038 |
| 45 | `I-F039` — Hooks (`hooks.py`) | I-F038 | F039 |
| 46 | `I-F040` — Whitelisted Methods in JS | I-F039 | F040 |
| 47 | `I-F041` — DocType References | I-F040 | F041 |
| 48 | `I-F076` — Safe source rename-impact preview | I-F041 | F076 |
| 49 | `I-F079` — Source translation catalogue tooling | I-F076 | F079 |
| 50 | `I-F042` — Frappe Context Suggestions | I-F079 | F042 |
| 51 | `I-F043` — Document Field Suggestions | I-F042 | F043 |
| 52 | `I-F044` — Child Table Loop Awareness | I-F043 | F044 |
| 53 | `I-F005` — Patch Creation | I-F044 | F005 |
| 54 | `I-F022` — `frappe.ui.form.on` (Form script boilerplate with `refresh`, `validate`, etc.) | I-F005 | F022 |
| 55 | `I-F023` — `frappe.call` / `frappe.xcall` (Async & callback variants) | I-F022 | F023 |
| 56 | `I-F024` — `frappe.db.get_value` / `frappe.db.get_list` | I-F023 | F024 |
| 57 | `I-F025` — `frm.add_custom_button` | I-F024 | F025 |
| 58 | `I-F026` — `@frappe.whitelist()` (Standard and `allow_guest=True` variants) | I-F025 | F026 |
| 59 | `I-F027` — `frappe.get_all` / `frappe.get_list` / `frappe.qb.get_query` | I-F026 | F027 |
| 60 | `I-F028` — `frappe.db.get_value` / `frappe.db.set_value` | I-F027 | F028 |
| 61 | `I-F029` — `frappe.get_doc` / `frappe.new_doc` | I-F028 | F029 |
| 62 | `I-F030` — `doc_events` dictionary boilerplate | I-F029 | F030 |
| 63 | `I-F031` — `scheduler_events` (`all`, `daily`, `hourly`, `weekly`, `monthly`, `cron`) | I-F030 | F031 |
| 64 | `I-F032` — `override_whitelisted_methods`, `override_doctype_class`, & `extend_doctype_class` | I-F031 | F032 |
| 65 | `I-F033` — `fixtures` export configuration | I-F032 | F033 |
| 66 | `I-F071` — Whitelisted API Pair | I-F033 | F071 |
| 67 | `I-F072` — Scheduler Job Helper | I-F071 | F072 |
| 68 | `I-F073` — TypeScript Interface Generator | I-F072 | F073 |
| 69 | `I-F015` — Frappe App Tree View | I-F073 | F015 |
| 70 | `I-F016` — Desk Quick-Open | I-F015 | F016 |
| 71 | `I-F008` — CodeLens `bench execute` | I-F016 | F008 |
| 72 | `I-F062` — Effective Execution Chain (CodeLens & Side Panel) | I-F008 | F062 |
| 73 | `I-F045` — Separate Test Panel | I-F062 | F045 |
| 74 | `I-F046` — Auto-Expand Context | I-F045 | F046 |
| 75 | `I-F047` — Granular Execution | I-F046 | F047 |
| 76 | `I-F048` — Inline Status | I-F047 | F048 |
| 77 | `I-F064` — One-Click Debug Configurations (`debugpy`) | I-F048 | F064 |
| 78 | `I-F065` — Structured Multi-Process Log Stream | I-F064 | F065 |
| 79 | `I-F063` — Merged Effective Schema View | I-F065 | F063 |
| 80 | `I-F070` — Interactive DocType Relationship Graph | I-F063 | F070 |
| 81 | `I-F077` — Report source explorer and coding assistance | I-F070 | F077 |
| 82 | `I-F066` — Site-Connected Scratchpad / VS Code Notebook (`.frappenb`) | I-F077 | F066 |
| 83 | `I-F067` — Quick Record Peeker (Last *N* Records) | I-F066 | F067 |
| 84 | `I-F068` — Live `frappe.get_all` / `frappe.qb` SQL Preview | I-F067 | F068 |
| 85 | `I-F069` — Side-by-Side Diff (Active DB vs. Workspace Files) | I-F068 | F069 |
| 86 | `I-F080` — Authorized endpoint HTTP request workbench | I-F069 | F080 |
| 87 | `I-F074` — Expose Workspace Index to AI Agents | I-F080 | F074 |
| 88 | `I-F078` — Headless CI validation | I-F074 | F078 |
| 89 | `D-DOMAIN` — Domain documentation completion | I-F078 | — |
| 90 | `D-DIAG` — Diagnostics documentation continuity | D-DOMAIN | — |
| 91 | `D-INTERNAL` — Internal requirements traceability | D-DIAG | — |
| 92 | `D-RELEASE` — Overview, release and support documentation | D-INTERNAL | — |
| 93 | `I-PACK` — Integrated package acceptance preparation | D-RELEASE | — |
| 94 | `I-FINAL` — Integrated product verification and owner release decision | I-PACK | — |

## Completion criteria

Implement the real production behavior, register actual commands/providers/transport, preserve existing UI and exact diagnostic and action semantics, and run the applicable positive, negative, edge, security, concurrency, resource, regression and installed-host tests in the compatible test environment. Use the [single tracker](tracking/master-verification-tracker.md). Shared constraints are in [shared engineering contracts](contracts/shared-engineering.md). Test fixtures, bindings, parent joins, later-owner evidence and current qualifications are included locally; no external planning archive is required. Do not repeat historical audits. F021 remains blocked by the missing original supported-method inventory. Unknown released SQLite schema history, version/dispatch proof, native platform qualification and conditional consumer equivalence are explicit gates. The updated documentation is a separate deliverable; reconcile actual behavior before publication. Original rendered mockups remain unavailable; implement the embedded reconstructed layouts.

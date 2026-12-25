# Master Feature, Documentation & Verification Tracker

Single concise traceability matrix mapping every feature (`F001`–`F087`) and platform milestone to its plan, owning components, user doc (`docs/`), contributor doc (`developer-docs/`), and execution status.

## 1. Milestone Checklist

| Plan | Milestone | Prerequisite | Status |
|---:|---|---|---|
| 01 | `WP-00` Local Environment & `WP-01` Leaf Contracts | — | DONE (`feat/plan-01-foundation`: `test_spans`, `test_dependency_tracking`, `test_models`, `test_security_reads` + full CI suite passing) |
| 02 | `WP-02` Shared Parsers, Facts & Versioned Registry (`F021`, `F083`) | Plan 01 | DONE (`feat/plan-02-parsers-and-index`: Tree-sitter JS, `patches.py`, positional JSON, `v15`/`v17` deltas, `FactStore` + `.frappe-bench` smoke verified) |
| 03-A | `WP-03` ValidationService, Policy, Suppression & `FR-SYS-001/002` | Plan 02 | DONE (`feat/plan-03-engine-and-storage`: `test_policy`, `test_suppression`, `test_registry`, `test_service`, `rules/test_system` — 47 passed) |
| 03-B | `WP-04-A` Lean SQLite v7 + FTS5 Store, Stat Fast-Path & Query Ports | Plan 02 | DONE (`feat/plan-03-engine-and-storage`: `test_sqlite_store`, `test_query_ports`, `test_perf_smoke` + `.frappe-bench` 6,848-file telemetry: Phase 1 DocTypes/Reports/Patches 1.068s, full cold 1.727s, warm 0.176s / 0 hashes, FTS5 p95 1.04ms, 76.9 MiB peak RSS) |
| 04 | `WP-R01`–`WP-R13` All 13 Diagnostic Rule Categories (84 rules, parallel) | Plan 03-A & 03-B | DONE (`feat/plan-04-diagnostic-rules`: all 86 rules = 74 On + 12 Opt-in across 14 OCP modules, 20 rule/integrity/golden tests passing, `.frappe-bench` 164 real files validated with 0 rule/schema errors, 124.9 MiB peak RSS) |
| 05 | `WP-04-B` Prospective Proof & `WP-05` 55 Quick-Action Planners | Plan 04 | DONE (`feat/plan-05-prospective-and-actions`: `ProspectiveValidator`, `FixPlanner`, 55/55 `frappe.fix.*` providers, 3-action Fix All whitelist — 14 tests passing in 1.72s) |
| 06 | `WP-06` LSP/MCP Cutover, Cache Cmds (`F086`), Headless CI (`F078`) & `WP-07` Packaging | Plan 05 | DONE (`feat/plan-06-diagnostics-integration`: `LspDiagnosticsController`, `LspCodeActionProvider`, `validator.py` retired, MCP cutover + paginated `frappe/get_data`, `F086` cache commands, `F078` `validate_ci.py`, `WP-07` native wheel packaging + Semgrep parity + SLA-2/SLA-3 perf gate — 236 Python + 24 Node tests passing, `typecheck`/`lint`/`package`/`verify_package` green) |
| 06b | Plans 01–06 Closure, Runtime Wiring & Hardening Gate | Plan 06 | DONE (`feat/plan-06b-closure-and-hardening`: SQLite v7 + FTS5 + `SemanticQueryService` + `DIAGNOSTICS_CONTROLLER.set_stores(...)` wired live, v6 mirrors/`_DISK_DIAGNOSTICS` retired, native wheel layout + `timeout_micros` + zip/sha256 + CI discovery parity, `discovery.py`/`validate_ci.py`/`mcp_stdio.py` bounded security reads, prospective `CandidateOverlay` + planner/cross_file/URI fixes, `spans.py` C04 leaf + AST boundary tests + LRU/partition PK/lone-CR/settings issues, all 13 category fixtures, docs parity reconciled) |
| 07-S | `S01` Session Manager, `S02` Tiered Effect Gateway, `S03` Webview Shell | Plan 03-B & 06b | DONE (`feat/plan-07-bench-and-site`: `SessionManager`/`WatcherBatcher`/`ProtocolClient`, `EffectGateway` tiered safety + locks + redaction, `WebviewSession`/`WebviewRegistry` with `retainContextWhenHidden: false`, thin `extension.ts` composition root + modular `features/` registrars) |
| 07 | Bench, Sites, Apps, Dashboard, Backup/Restore & LSP App Toggles | `S01`–`S03` | DONE (`feat/plan-07-bench-and-site`: `bench_ui`, `site_commands`, `app_commands`, `maintenance_commands`, `backup_commands`, `bench_dashboard`, `registerBenchFeature` — 54 Node unit/host tests, `typecheck`, `lint`, `package`, and `.frappe-bench` read-only telemetry green) |
| 08 | Editor Intelligence, Semantic Tokens, Static SQL (`F068`), Jinja, Native Snippets & Scaffolds | `S01`–`S03` | DONE (`feat/plan-08-editor-and-scaffolds`: `editor_service`, `navigation_service`, `sql_preview`, `rename_impact`, `source_catalogs`, `template_context`, `scaffold_plans`, native snippets `F022`–`F033`, LSP routes & host commands — 303 Python + 60 Node tests passing, `typecheck`/`lint`/`package` green) |
| 09-A | Explorer, Desk Quick-Open, CodeLens, DocType Inspector, Graph & Reports | `S01`–`S03` | DONE (`feat/plan-09-workbench-and-ai`: `frappeExplorer`, `buildDeskUrl`, `inspect_report_source`, `codelens_service`, 5-tab `doctype_inspector_html`, bounded relationship graph — `explorerCore`, `test_report_catalog`, `test_codelens_and_inspector`, `host/inspector` green) |
| 09-B | Native Testing, One-Click `debugpy` & Structured Logs | `S01`–`S03` | DONE (`feat/plan-09-workbench-and-ai`: `frappeTestCore`, `debug_commands`, `BoundedLogRing` + `LogStreamRegistry` (`SLA-7`/`SLA-8`) — `frappeTestCore`, `logStreamerCore`, `host/testing` green) |
| 09-C | Live-Site Workbench, AI/MCP Server & Chat Skills | `S01`–`S03` | DONE (`feat/plan-09-workbench-and-ai`: `live_site.py`, `.frappenb` `FrappeNotebookSerializer`, `registerWorkbenchFeature`, 10-tool/3-resource/3-prompt MCP + 5 Chat Skills verified, `SLA-4` 1,000-cycle webview memory check passing — 310 Python + 71 Node tests green) |
| 10 | Docs Parity Audit, Cross-Platform VSIX Packaging & Final Release Gate | Plans 06–09 | PENDING |

---

## 2. Complete Feature-to-Plan-to-Docs Traceability (`F001`–`F087`)

| ID | Feature | Plan | Components | User Doc (`docs/`) | Developer Doc (`developer-docs/`) | Status |
|---|---|---|---|---|---|---|
| `F001` | Site Management | 07 | `C18 C16 C05` | `docs/bench-and-sites.md` | `developer-docs/bench-and-explorer.md` | DONE (`feat/plan-07-bench-and-site`) |
| `F002` | Developer & Maintenance Mode | 07 | `C18 C16 C05` | `docs/bench-and-sites.md` | `developer-docs/bench-and-explorer.md` | DONE (`feat/plan-07-bench-and-site`) |
| `F003` | Server Control | 07 | `C18 C16` | `docs/bench-and-sites.md` | `developer-docs/bench-and-explorer.md` | DONE (`feat/plan-07-bench-and-site`) |
| `F004` | App Management (incl. `F014` New App Wizard) | 07 | `C18 C16 C05` | `docs/bench-and-sites.md` | `developer-docs/bench-and-explorer.md` | DONE (`feat/plan-07-bench-and-site`) |
| `F005` | Patch Creation (`newPatch`) | 08 | `C19 C28 C06 C16` | `docs/snippets-and-scaffolding.md` | `developer-docs/snippets-and-scaffolding.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F006` | Maintenance & Build | 07 | `C18 C16` | `docs/bench-and-sites.md` | `developer-docs/bench-and-explorer.md` | DONE (`feat/plan-07-bench-and-site`) |
| `F007` | Interactive Console | 07 | `C18 C16` | `docs/bench-and-sites.md` | `developer-docs/bench-and-explorer.md` | DONE (`feat/plan-07-bench-and-site`) |
| `F008` | CodeLens `bench execute` | 09 | `C12 C18 C25 C16` | `docs/bench-and-sites.md`, `docs/editor-intelligence.md` | `developer-docs/bench-and-explorer.md` | DONE (`feat/plan-09-workbench-and-ai`) |
| `F009` | Environment Health Check | 07 | `C18 C01 C05` | `docs/bench-and-sites.md` | `developer-docs/bench-and-explorer.md` | DONE (`feat/plan-07-bench-and-site`) |
| `F010` | Bench Control Panel / Dashboard | 07 | `C18 C20 C16` | `docs/bench-and-sites.md` | `developer-docs/bench-and-explorer.md` | DONE (`feat/plan-07-bench-and-site`) |
| `F011` | Site Switcher (Status Bar) | 07 | `C18 C01 C05` | `docs/bench-and-sites.md` | `developer-docs/bench-and-explorer.md` | DONE (`feat/plan-07-bench-and-site`) |
| `F012` | Automatic Bench & Cross-App Import Resolution | 07 | `C01 C05 C18` | `docs/getting-started.md`, `docs/bench-and-sites.md` | `developer-docs/bench-and-explorer.md` | DONE (`feat/plan-07-bench-and-site`) |
| `F013` | Smart Cache & Build Nudges | 07 | `C18 C01` | `docs/bench-and-sites.md` | `developer-docs/bench-and-explorer.md` | DONE (`feat/plan-07-bench-and-site`) |
| `F014` | New App Wizard (cohesive with `F004`) | 07 | `C18 C16` | `docs/bench-and-sites.md` | `developer-docs/bench-and-explorer.md` | DONE (`feat/plan-07-bench-and-site`) |
| `F015` | Frappe App Explorer (Native TreeView) | 09 | `C18 C07 C02` | `docs/explorer-and-doctype-inspector.md` | `developer-docs/bench-and-explorer.md` | DONE (`feat/plan-09-workbench-and-ai`) |
| `F016` | Desk Quick-Open | 09 | `C18 C07` | `docs/explorer-and-doctype-inspector.md` | `developer-docs/bench-and-explorer.md` | DONE (`feat/plan-09-workbench-and-ai`) |
| `F017` | SQLite Workspace Index & Prospective Proof | 03/05 | `C05 C08 C11` | `docs/getting-started.md`, `docs/diagnostics/README.md` | `developer-docs/source-index.md`, `developer-docs/diagnostics/validation.md` | DONE (`feat/plan-03-engine-and-storage` + `feat/plan-05-prospective-and-actions`) |
| `F018` | DocType Autocomplete | 08 | `C12 C06 C07` | `docs/editor-intelligence.md` | `developer-docs/editor-intelligence.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F019` | Field Autocomplete | 08 | `C12 C06 C07` | `docs/editor-intelligence.md` | `developer-docs/editor-intelligence.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F020` | `eval:` Expression & JSON IntelliSense | 08 | `C12 C06 C07` | `docs/editor-intelligence.md` | `developer-docs/editor-intelligence.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F021` | Supported Methods Specification (Registry-Backed) | 02/08 | `C06 C12` | `docs/editor-intelligence.md` | `developer-docs/registry.md`, `developer-docs/editor-intelligence.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F022`–`F033` | Native Python, JS, Hooks & Fixtures Snippets (12 templates) | 08 | `C19` | `docs/snippets-and-scaffolding.md` | `developer-docs/snippets-and-scaffolding.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F034` | Dotted Path Autocomplete (`hooks.py`) | 08 | `C12 C06 C07` | `docs/editor-intelligence.md` | `developer-docs/editor-intelligence.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F035` | Expanded Hook Validation & Signature Checks | 04 | `C09 C07` | `docs/diagnostics/rules/hooks.md` | `developer-docs/diagnostics/rules/hooks.md` | DONE (`feat/plan-04-diagnostic-rules`: `FR-HK-001`–`FR-HK-016` in `rules/hooks.py`) |
| `F036` | `patches.txt` Section & Module Autocomplete | 08 | `C12 C06 C07` | `docs/editor-intelligence.md` | `developer-docs/editor-intelligence.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F037` | `patches.txt` Duplicate & `execute()` Validation | 04 | `C09 C06 C07` | `docs/diagnostics/rules/patches.md` | `developer-docs/diagnostics/rules/patches.md` | DONE (`feat/plan-04-diagnostic-rules`: `FR-PT-001`–`FR-PT-004` in `rules/patches.py`) |
| `F038` | `patches.txt` Registration Navigation | 08 | `C12 C06 C07` | `docs/editor-intelligence.md` | `developer-docs/editor-intelligence.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F039` | `hooks.py` Registration & Target Navigation | 08 | `C12 C06 C07` | `docs/editor-intelligence.md` | `developer-docs/editor-intelligence.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F040` | Whitelisted Methods in JS Navigation | 08 | `C12 C06 C07` | `docs/editor-intelligence.md` | `developer-docs/editor-intelligence.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F041` | DocType & Field References (Def / Refs / Peek) | 08 | `C12 C07` | `docs/editor-intelligence.md` | `developer-docs/editor-intelligence.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F042` | Jinja Frappe Context Suggestions | 08 | `C13 C12 C07` | `docs/templates.md` | `developer-docs/templates.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F043` | Jinja Document Field Suggestions | 08 | `C13 C12 C07` | `docs/templates.md` | `developer-docs/templates.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F044` | Jinja Child Table & Nested Loop Awareness | 08 | `C13 C12 C07` | `docs/templates.md` | `developer-docs/templates.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F045`–`F048` | Native Test Explorer (Panel, Auto-Expand, Granular Run, Inline Status) | 09 | `C22 C16` | `docs/testing-debugging-and-logs.md` | `developer-docs/testing-debugging-and-logs.md` | DONE (`feat/plan-09-workbench-and-ai`) |
| `F049`–`F061` | Core Diagnostic Quick Actions (part of 55 `frappe.fix.*` catalog) | 05 | `C10 C11 C17` | `docs/diagnostics/quick-actions.md` | `developer-docs/diagnostics/quick-actions.md` | DONE (`feat/plan-05-prospective-and-actions`: all 55 `frappe.fix.*` planners in `diagnostics/fixes/`) |
| `F062` | Effective Execution Chain (CodeLens & Panel) | 09 | `C07 C12 C21` | `docs/explorer-and-doctype-inspector.md`, `docs/editor-intelligence.md` | `developer-docs/bench-and-explorer.md` | DONE (`feat/plan-09-workbench-and-ai`) |
| `F063` | Merged Effective Schema View (5-Tab DocType Inspector) | 09 | `C21 C07 C20` | `docs/explorer-and-doctype-inspector.md` | `developer-docs/bench-and-explorer.md` | DONE (`feat/plan-09-workbench-and-ai`) |
| `F064` | One-Click Debug Configurations (`debugpy`) | 09 | `C22 C16` | `docs/testing-debugging-and-logs.md` | `developer-docs/testing-debugging-and-logs.md` | DONE (`feat/plan-09-workbench-and-ai`) |
| `F065` | Structured Multi-Process Log Stream | 09 | `C22 C20` | `docs/testing-debugging-and-logs.md` | `developer-docs/testing-debugging-and-logs.md` | DONE (`feat/plan-09-workbench-and-ai`) |
| `F066` | Site-Connected Scratchpad / Notebook (`.frappenb`) | 09 | `C23 C15 C16` | `docs/live-site-workbench.md` | `developer-docs/live-site-workbench.md` | DONE (`feat/plan-09-workbench-and-ai`) |
| `F067` | Quick Record Peeker (Last *N* Records) | 09 | `C23 C15 C20` | `docs/live-site-workbench.md` | `developer-docs/live-site-workbench.md` | DONE (`feat/plan-09-workbench-and-ai`) |
| `F068` | Static `frappe.get_all` / `frappe.qb` SQL Preview | 08 | `C12 C07` | `docs/editor-intelligence.md` (cross-linked from `docs/live-site-workbench.md`) | `developer-docs/editor-intelligence.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F069` | Side-by-Side Diff (Active Site DB vs. Workspace Source) | 09 | `C23 C15 C07` | `docs/live-site-workbench.md`, `docs/explorer-and-doctype-inspector.md` | `developer-docs/live-site-workbench.md` | DONE (`feat/plan-09-workbench-and-ai`) |
| `F070` | Interactive DocType Relationship Graph | 09 | `C21 C07 C20` | `docs/explorer-and-doctype-inspector.md` | `developer-docs/bench-and-explorer.md` | DONE (`feat/plan-09-workbench-and-ai`) |
| `F071` | Whitelisted API Pair Scaffold | 08 | `C19 C28 C16` | `docs/snippets-and-scaffolding.md` | `developer-docs/snippets-and-scaffolding.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F072` | Scheduler Job Helper Scaffold | 08 | `C19 C28 C16` | `docs/snippets-and-scaffolding.md` | `developer-docs/snippets-and-scaffolding.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F073` | TypeScript Interface Generator (`.d.ts`) | 08 | `C19 C28 C07` | `docs/snippets-and-scaffolding.md` | `developer-docs/snippets-and-scaffolding.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F074` | Expose Workspace Index to AI Agents (MCP Server, 10 Tools, 3 Resources, 3 Prompts, Config Export) | 09 | `C14 C24 C07 C08` | `docs/ai.md` | `developer-docs/ai.md`, `developer-docs/protocols.md` | DONE (`feat/plan-09-workbench-and-ai`) |
| `F075` | Site Backup, Restore & Clone | 07 | `C18 C16` | `docs/bench-and-sites.md` | `developer-docs/bench-and-explorer.md` | DONE (`feat/plan-07-bench-and-site`) |
| `F076` | Safe Source Rename-Impact Preview (`Frappe: Preview Rename Impact`) | 08 | `C12 C07` | `docs/editor-intelligence.md` | `developer-docs/editor-intelligence.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F077` | Report Source Explorer & Coding Assistance | 09 | `C26 C18 C21` | `docs/explorer-and-doctype-inspector.md` | `developer-docs/bench-and-explorer.md` | DONE (`feat/plan-09-workbench-and-ai`) |
| `F078` | Headless CI Validation (`python/validate_ci.py`) | 06 | `C27 C08 C05` | `docs/ci-validation.md` | `developer-docs/ci-validation.md` | DONE (`feat/plan-06-diagnostics-integration`: `python/validate_ci.py`, `test_validate_ci.py`) |
| `F079` | Source Translation Catalogue Tooling | 08 | `C26 C12 C07` | `docs/editor-intelligence.md` | `developer-docs/editor-intelligence.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F080` | Authorized Endpoint HTTP Request Workbench | 09 | `C23 C15 C16 C20` | `docs/live-site-workbench.md` | `developer-docs/live-site-workbench.md` | DONE (`feat/plan-09-workbench-and-ai`) |
| `F081` | Semantic Highlighting & Semantic Tokens | 08 | `C12 C25` | `docs/editor-intelligence.md`, `docs/reference.md` | `developer-docs/editor-intelligence.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F082` | Hover, Signature Help, Inlay Hints & Document Outline | 08 | `C12 C06 C07` | `docs/editor-intelligence.md` | `developer-docs/editor-intelligence.md` | DONE (`feat/plan-08-editor-and-scaffolds`) |
| `F083` | Versioned API & Hooks Registry (`frappeVersion`, v15/v16/v17 deltas) | 02 | `C06` | `docs/getting-started.md`, `docs/reference.md` | `developer-docs/registry.md`, `developer-docs/registry-maintenance.md` | DONE |
| `F084` | Per-Workspace & Per-Site LSP App Toggles | 07 | `C01 C18` | `docs/bench-and-sites.md`, `docs/diagnostics/configuration.md` | `developer-docs/diagnostics/configuration.md` | DONE (`feat/plan-07-bench-and-site`) |
| `F085` | VS Code Chat Skills, Instructions & Workspace Skill Sync | 09 | `C24 C16` | `docs/ai.md` | `developer-docs/ai.md` | DONE (`feat/plan-09-workbench-and-ai`) |
| `F086` | Cache & Index Management Commands (`reindexBench`, `clearDiagnosticCache`, `showIndexStatistics`) | 06 | `C05 C11 C18` | `docs/bench-and-sites.md`, `docs/troubleshooting.md`, `docs/reference.md` | `developer-docs/diagnostics/validation.md`, `developer-docs/source-index.md` | DONE (`feat/plan-06-diagnostics-integration`: `cache_commands.py`, `cache_commands.ts`, `test_cache_commands.py`) |
| `F087` | Core Utility Commands, Quick Menu & Extension Settings | 07 | `C01 C18 C22` | `docs/getting-started.md`, `docs/reference.md` | `developer-docs/dev.md` | DONE (`feat/plan-07-bench-and-site`) |

# Shared Engineering Contracts

Single source of truth for component boundaries, dependency directions, storage architecture, effect safety, performance SLAs, and testing tiers across all ten implementation plans. Tasks reference sections here by ID instead of repeating contracts.

---

## 1. Logical Architecture & Dependency Direction (SOLID / SoC)

Dependencies flow strictly downward. Lower layers MUST NEVER import higher layers, and there are zero circular dependencies.

```mermaid
flowchart TD
  subgraph Host["VS Code Extension Host (TypeScript)"]
    C01["C01 Host Composition & Session"] --> C02["C02 Protocol Client (leaf)"]
    C01 --> C16["C16 Tiered Effect Gateway"]
    C01 --> C17["C17 Diagnostics & CodeAction Host"]
    C01 --> C18["C18 Bench, Explorer & Status UI"]
    C01 --> C19["C19 Snippets & Scaffolds"]
    C01 --> C20["C20 Shared Webview Shell"]
    C01 --> C21["C21 DocType Inspector & Graph"]
    C01 --> C22["C22 Native Testing, Debug & Logs"]
    C01 --> C23["C23 Live-Site Workbench UI"]
    C01 --> C24["C24 AI, MCP & Skills Host"]
    C01 --> C25["C25 Editor & Semantic Token Host"]
    C17 --> C16
    C18 --> C16
    C19 --> C16
    C21 --> C20
    C22 --> C16
    C23 --> C16
    C23 --> C20
    C24 --> C16
    C24 --> C20
  end

  subgraph Engine["Python Semantic & Validation Engine"]
    C03["C03 Python Composition Root"] --> C11["C11 LSP Diagnostics & Actions Adapter"]
    C03 --> C12["C12 Editor Semantic Projections"]
    C03 --> C14["C14 MCP Router & Transport"]
    C03 --> C27["C27 Headless CI Adapter"]
    C11 --> C08["C08 ValidationService (headless, read-only)"]
    C11 --> C10["C10 Quick-Action Planner"]
    C14 --> C08
    C14 --> C12
    C14 --> C15["C15 Live-Site Bridge (opt-in)"]
    C27 --> C08
    C10 --> C08
    C08 --> C09["C09 Rule Registry & Pure Rules"]
    C08 --> C29["C29 Neutral Diagnostic Contracts (leaf)"]
    C09 --> C29
    C09 --> C07["C07 Shared Semantic Lookup Ports"]
    C12 --> C07
    C12 --> C13["C13 Static Jinja Context"]
    C12 --> C26["C26 Report & Translation Catalogues"]
    C12 --> C28["C28 Pure Scaffold Edit Planners"]
    C07 --> C05["C05 SQLite Index & Storage"]
    C07 --> C06["C06 Shared Parsers & Versioned Registry"]
    C05 --> C04["C04 Source Identity, Security & Dep Protocol (leaf)"]
    C06 --> C04
    C29 --> C04
  end

  C02 <-->|LSP / JSON-RPC stdio| C03
```

---

## 2. Component Ownership Matrix (`C01`–`C29`)

### Extension Host (TypeScript)

| ID | Component | Primary Owner Paths | Allowed Deps | Responsibility & Guardrails |
|---|---|---|---|---|
| **C01** | Host Composition & Session | `typescript/src/extension.ts`, `common/{session,server,setup,settings}.ts` | `C02`, `C16`–`C25` | Thin activation/disposal root calling per-domain `register*Feature()` modules. Manages authorized workspace/bench root, active site, interpreter, epoch, and watcher batching. Zero semantic index in TS. |
| **C02** | Host Protocol Client | `typescript/src/common/{types,utilities,protocol}.ts` | None (leaf) | Typed LSP/custom JSON-RPC DTO validation, cancellation routing, and generation checks. |
| **C16** | Tiered Effect Gateway | `typescript/src/commands/{effects,bench_terminal_core,bench_commands}.ts` | `C02` | Central dispatch for Bench/filesystem/process effects with canonical path/host/site validation, per-bench conflict locks, bounded output, and **tiered safety** (Section 4). |
| **C17** | Host Diagnostics Integration | `typescript/src/diagnostics/{actions,settings}.ts` | `C02`, `C16` | Native VS Code diagnostic settings sync, `frappe-vscode.fixAllDiagnostics` command, and confirmed command execution for non-edit quick actions (`install-app`, `open-app-config`, `review-finding`). |
| **C18** | Bench & Explorer UI | `typescript/src/explorer/frappeExplorer.ts`, `views/bench_dashboard.ts`, `common/status.ts`, `commands/bench_ui.ts` | `C02`, `C16`, `C20` | Native `frappe_explorer` TreeView (lazy paged queries), Bench Dashboard webview, Site Switcher status bar, Quick Menu, and Desk Quick-Open. |
| **C19** | Snippets & Scaffolds | `snippets/*.json`, `typescript/src/commands/{scaffold_commands,scaffold_core}.ts` | `C02`, `C16` | Declarative `contributes.snippets` JSON (`F022`–`F033`) + multi-file scaffold commands (`newPatch`, `newWhitelistedApi`, `newScheduledJob`, `generateTypeScriptInterface`, `generateFixturesSnippet`) using native `WorkspaceEdit` (`needsConfirmation`). |
| **C20** | Shared Webview Shell | `typescript/src/views/{webview_utils,webview_session}.ts` | `C02` | Strict CSP, HTML escaping, typed message envelope, stale-generation guard, `retainContextWhenHidden: false` + `getState`/`setState` restoration, keyboard/theme accessibility. |
| **C21** | DocType Inspector & Graph | `typescript/src/views/{doctype_inspector,doctype_graph_webview}.ts` | `C02`, `C20`, `C22` | Read-only 5-tab Inspector (`Fields`, `Hooks`, `Files`, `Tests`, `Graph`) reusing `F070` graph renderer and native Testing state. Never triggers implicit live DB reads. |
| **C22** | Testing, Debug & Logs | `typescript/src/testing/{frappeTestController,frappeTestCore}.ts`, `views/{log_streamer,log_streamer_core}.ts`, `commands/debug_commands.ts` | `C02`, `C16` | Cohesive native `TestController`, `debugpy` launch/attach configurations, and bounded multi-process log streams with rotation/gap detection. |
| **C23** | Live-Site Workbench UI | `typescript/src/views/site_workbench.ts`, `notebook/frappeNotebook.ts` | `C02`, `C16`, `C20` | Explicit user-confirmed live workflows only: `.frappenb` notebook (`F066`), Quick Record Peeker (`F067`), Live vs. Workspace Diff (`F069`), and Endpoint HTTP Workbench (`F080`). |
| **C24** | AI, MCP & Skills Host | `typescript/src/mcp/mcpProvider.ts`, `skills/{skillSync,skillSyncCore}.ts`, `views/ai_mcp_webview.ts` | `C02`, `C16`, `C20` | Embedded MCP registration, external client config export (`copyMcpConfig`), and Agent Skills workspace sync (`syncSkills`). |
| **C25** | Host Editor Adapters | `typescript/src/semantic/{semanticTokensProvider,semanticTokensCore}.ts`, `common/vscodeapi.ts` | `C02`, `C16` | Semantic token layering on top of Pylance/JS, CodeLens command bridging, and native editor integration. |

### Python Engine & Adapters

| ID | Component | Primary Owner Paths | Allowed Deps | Responsibility & Guardrails |
|---|---|---|---|---|
| **C03** | Python Composition Root | `python/lsp_server.py`, `lsp_common/server.py`, `frappe_engine/session.py`, `mcp_stdio.py` | `C04`–`C15`, `C26`–`C28` | Wires engine, storage, parsers, services, and transports via dependency injection. No cross-process singletons. |
| **C04** | Source Identity, Security & Dep Protocol | `python/frappe_engine/{security,models,dependency_tracking}.py`, `lsp_common/paths.py` | None (**strict leaf**) | Immutable `SourceRevision`, `AnalysisSource`, canonical path/root authorization, safe bounded reads, pure `ContextVar` dependency collector, and `DependencyStore` `Protocol` (**zero SQLite/I/O imports**). |
| **C05** | SQLite Index & Storage | `python/frappe_engine/storage/{sqlite_store,discovery,invalidation,cache_store}.py`, `bench_graph.py`, `index.py`, `site_context.py` | `C04`, `C06` | Sole owner of the normalized SQLite v7 + FTS5 index, `(dev, ino, mtime_ns, size)` stat fast-path, `SqliteDependencyStore` implementation, bounded read pool, and lazy diagnostic cache slots. |
| **C06** | Shared Parsers & Versioned Registry | `python/frappe_engine/{python_source,parso_analyzer,js_analyzer,patches}.py`, `registry/*`, `lsp_common/native_bundle.py` | `C04` | Single shared parse per captured revision: `parso` 0.8.7 (Python), `tree-sitter` + `tree-sitter-javascript` (JS), positional JSON parser, ordered `patches.txt` grammar, and immutable `VersionedRegistry` (authoritative inventory for `F021`). |
| **C07** | Shared Semantic Lookup Ports | `python/frappe_engine/{queries,schema_index,schema_merger,dep_inspector,hook_index,hooks_evaluator}.py` | `C04`, `C05`, `C06` | Typed, overlay-aware read ports for DocTypes, effective schemas, hooks, symbols, endpoints, relationships, and SQL preview AST compilation. |
| **C08** | ValidationService & Facts | `python/frappe_engine/diagnostics/{service,context,cache}.py`, `diagnostics/facts/*` | `C04`, `C05`, `C06`, `C07`, `C09`, `C29` | Sole headless validation entry point (`validate(request, cancellation)`) shared by LSP, MCP, and CI. Strictly read-only (no DB writes). Request-local memoized facts. |
| **C09** | Rule Registry & Pure Rules | `python/frappe_engine/diagnostics/{registry,runner,policy,suppression}.py`, `diagnostics/rules/*.py` | `C04`, `C06`, `C07`, `C29` | 86 canonical `FR-*` rules across 14 self-registering category modules (**OCP**). Pure detectors consuming injected facts/lookup ports only; zero I/O or side effects. |
| **C10** | Quick-Action Planner | `python/frappe_engine/diagnostics/fixes/*` | `C04`, `C06`, `C07`, `C08`, `C09`, `C29` | 55 `frappe.fix.*` providers producing standard `WorkspaceEdit` plans (verified via private prospective overlay) or confirmed command descriptors. Never mutates disk directly. |
| **C11** | LSP Diagnostics & Actions Adapter | `python/frappe_lsp/{diagnostics,diagnostic_mapping,code_actions}.py` | `C04`, `C05`, `C08`, `C10`, `C29` | Debounced scheduling, UTF-16 span mapping, publication currentness gate, standard LSP `CodeAction`/`codeAction/resolve`, and sole admission gate for eligible stable-disk cache writes. |
| **C12** | Editor Semantic Projections | `python/frappe_vscode/editor_service.py`, `frappe_engine/{signature_help,semantic_tokens,sql_preview}.py`, `frappe_vscode/handlers/*` | `C04`, `C05`, `C06`, `C07`, `C13`, `C26` | Completion, hover, signature help, inlay hints, document outline, go-to-definition, references, semantic tokens, CodeLens facts, rename-impact preview (`F076`), and **Static SQL Preview (`F068`)**. |
| **C13** | Static Jinja Context | `python/frappe_engine/template_context.py` | `C04`, `C06`, `C07` | Static Print Format / Web View context, `doc.<field>`, child-table loops, includes/macros (`F042`–`F044`). Never renders/executes templates. |
| **C14** | MCP Router & Transport | `python/mcp_protocol.py`, `python/mcp_server.py` | `C04`, `C05`, `C07`, `C08`, `C12`, `C15`, `C26`, `C29` | Embedded localhost Streamable HTTP & standalone stdio MCP servers exposing 10 tools, 3 resources, 3 prompts, paged context bundles, and read-only `validate_frappe_file`. |
| **C15** | Live-Site Bridge | `python/frappe_engine/{bench_bridge,live_site}.py` | `C04`, `C05` | Opt-in, explicitly authorized subprocess/HTTP bridge for live site reads, metadata diffs, notebook cell execution, and confirmed endpoint requests. Live data never enters static SQLite. |
| **C26** | Report & Translation Catalogues | `python/frappe_engine/source_catalogs.py` | `C04`, `C06`, `C07` | Static report metadata/JS filters/Python/SQL joins (`F077`) and CSV translation catalogue tooling (`F079`). |
| **C27** | Headless CI Adapter | `python/validate_ci.py` | `C04`, `C05`, `C08`, `C29` | Standalone CLI invoking `C08` with explicit `--workspace` & `--settings`, streaming UTF-8 NDJSON with exit codes `0` / `1` / `2` / `130` (`F078`). |
| **C28** | Pure Scaffold Edit Planners | `python/frappe_engine/scaffold_plans.py` | `C04`, `C06`, `C07` | Pure deterministic edit planners for `newPatch` (`F005`), `newWhitelistedApi` (`F071`), `newScheduledJob` (`F072`), and TypeScript `.d.ts` interfaces (`F073`). |
| **C29** | Neutral Diagnostic Contracts | `python/frappe_engine/diagnostics/{models,spans}.py` | `C04` | Immutable Unicode code-point `SourceSpan`, `SourceMap` (UTF-8/16/32 lossless conversion, no clamping), `DiagnosticFinding`, typed category evidence, and coverage/status enums. |

---

## 3. Lean SQLite Storage & Indexing Contract (`C05`)

Replaces all resident workspace maps (`BenchSnapshot`, `SnapshotMap`, `TextIndex`, `NameIndex`, `_DISK_DIAGNOSTICS`) with **one normalized SQLite v7 database per authorized Bench/workspace** (WAL mode, `synchronous=NORMAL`, `foreign_keys=ON`, `cache_size=-8192`).

### Core Tables (~11 normalized tables + FTS5)
1. `meta(key PRIMARY KEY, value)` — `schema_version=7`, `parser_version`, `registry_version`, `store_epoch`, `index_seq`, `coverage_state`.
2. `apps(app_id PRIMARY KEY, name, root_path UNIQUE, kind, version, discovered_order)`.
3. `files(file_path PRIMARY KEY, app_id, kind, rel_path, dev, ino, mtime_ns, size_bytes, content_digest, parse_status, diagnostics_json, diagnostics_size, diagnostics_write_seq)`.
4. `doctypes(file_path, doctype_name, app_id, module, issingle, istable, is_submittable, is_virtual, payload_json)`.
5. `fields(file_path, doctype_name, field_ordinal, fieldname, fieldtype, label, options, reqd, fetch_from, meta_json)`.
6. `customizations(file_path, ordinal, target_doctype, record_role, fieldname, property, value_json)` — Custom Fields & Property Setters in app order.
7. `symbols(file_path, ordinal, module_name, dotted_path, qualname, owner_class, kind, line, end_line, signature, is_whitelisted, allow_guest, meta_json)`.
8. `hooks(file_path, ordinal, hook_name, doctype_key, event_name, target_path, target_kind, line, is_opaque)`.
9. `patches(file_path, ordinal, app_id, phase, execution_key, module_identity, line, is_inline)`.
10. `references_and_relations(file_path, ordinal, source_entity, target_kind, target_key, role, certainty, span_start, span_end)` — powers Go-to-Def, Find References, Rename-Impact Preview, and Relationship Graph.
11. `dependencies(observer_path, dep_kind, dep_key, dep_signature)` — lean 6-kind reverse invalidation index (`file`, `doctype`, `symbol`, `hook`, `patch`, `policy`).
12. `search_fts` (SQLite **FTS5** virtual table with `unicode61` / `trigram` tokenizer) — indexes DocTypes, fields, symbols, reports, and endpoints without manual multi-million-row n-gram tables.

### Indexing & Query Invariants
- **Warm-start stat fast-path:** Compare `(dev, ino, mtime_ns, size_bytes)` first; compute SHA-256 only when stat differs, on file save/edit, or on explicit `Reindex Bench Cache`.
- **Active-buffer overlays:** Unsaved editor text lives only in memory (never written to SQLite). Queries overlay active buffers over committed SQLite rows on the fly; save reconciles disk bytes and clears the overlay.
- **Short-lived read pool:** Maintain a small pool (up to 4 readers) opening short `BEGIN DEFERRED` read transactions per query batch and rolling back immediately on completion (no long-pinned WAL snapshots).
- **Safe migration:** Rebuild only a positively identified obsolete extension-owned schema (`< 7`); never silently delete unknown or future databases.

---

## 4. Tiered Effect Safety & Native Action Contract (`C16` / `C17` / `C19`)

### Standard VS Code Quick Fixes & Scaffolds
- **Local edits:** Returned directly via LSP `textDocument/codeAction` / `codeAction/resolve` as `CodeAction.edit` (`WorkspaceEdit`) guarded by `OptionalVersionedTextDocumentIdentifier`.
- **Multi-file or risky edits/scaffolds:** Returned with `ChangeAnnotation { needsConfirmation: true }` so VS Code renders its native side-by-side Refactor Preview before writing.
- **Non-edit actions (`install-app`, `open-app-config`, `review-finding`):** Dispatched via `frappe-vscode.applyDiagnosticAction` through `C16` with explicit target confirmation.
- **Manual Fix All (`frappe-vscode.fixAllDiagnostics`):** Active document only, limited to the 3 certified behavior-preserving local actions (`replace-compatible-api`, `replace-compatible-hook`, `rename-keyword`), previewed as a single atomic undo step.

### Tiered Bench & Live-Site Confirmation Policy (PoLA)
| Tier | Operations | Authorization UX |
|---|---|---|
| **Tier 0 — Read-only / Static** | Indexing, completion, hover, navigation, diagnostics, Inspector tabs, Static SQL Preview (`F068`), Rename-Impact Preview (`F076`), log streaming | Immediate, zero prompts, zero side effects. |
| **Tier 1 — Routine Non-Destructive Dev** | `bench clear-cache`, `bench build`, `bench watch`, open interactive console (`bench console` / DB shell), `bench start`/`stop`/`restart` owned server | Direct execution on the visible active site/bench (status bar shows target; cancelable; per-bench conflict guard). |
| **Tier 2 — Mutating / Destructive / Live Execution** | `new-site`, `drop-site`, `migrate`, `reload-doc`, `export-fixtures`, `install-app`/`uninstall-app`, backup/restore/clone, CodeLens `bench execute`, `.frappenb` cell run, HTTP Workbench `Send`, `install-app` quick fix | Explicit modal/preview confirmation showing exact host, bench, site, account/principal, and command/payload. Never auto-retried on failure or disconnect. |

---

## 5. System SLAs (8 Measurable Budgets)

Replaces 30 overlapping budget IDs (`B01`–`B30`) with 8 crisp, testable SLAs:

| SLA | Scope | Target / Ceiling |
|---|---|---|
| **SLA-1: Indexing & Warm Start** | Cold index (10k–100k files) / Warm start (stat fast-path) | Cold ≤ 30s (10k) / ≤ 180s (100k); Warm ≤ 3s (10k) / ≤ 15s (100k). |
| **SLA-2: Interactive Latency** | Warm completion, hover, definition, first-page Inspector/Explorer | Service p95 ≤ 150 ms; UI first-page render p95 ≤ 350 ms; max ≤ 2s. |
| **SLA-3: Concurrency & Fairness** | Per-engine shared workers & queues | Max 2 resident engines/host; 4 shared CPU workers/engine (1 reserved for interactive/open-buffer); 150 ms typing debounce; cooperative cancel ≤ 100 ms; native parse guard ≤ 2s. |
| **SLA-4: Memory & Webview Lifecycle** | Engine + host + webviews | Single engine settled ≤ 512 MiB (typical bench) / ≤ 1.5 GiB (100k corpus); max 8 active webviews (`retainContextWhenHidden: false`), ≤ 4 MiB retained DTO/view; 1,000 open/close cycles ≤ 64 MiB settled host growth. |
| **SLA-5: Disk & Cache Footprint** | SQLite DB + WAL + SHM + diagnostic slots | Per-file source cap 2 MiB; per-slot diagnostic cache cap 1 MiB; total diagnostic payload cap 512 MiB; total cache ≤ 2 GiB settled. |
| **SLA-6: Paging & Transport Caps** | Custom IPC pages, Graph, Peeker, MCP | Custom pages ≤ 200 items / 1 MiB (32 cursors, 60s TTL); Graph ≤ 200 nodes / 1,000 edges per expansion; Peeker ≤ 100 rows / 1 MiB; MCP body ≤ 2 MiB, result ≤ 64 KiB; HTTP slow-client deadlines 10s idle / 30s body. |
| **SLA-7: Subprocess & Log Bounds** | Finite effects, managed process groups, log streams | Max 4 finite effects & 4 managed process groups/host (1 mutating effect/bench); 64 KiB read chunks; 1 MiB redacted ring per operation/stream; max 4 active log streams/host; 30s live metadata timeout. |
| **SLA-8: Shutdown & Cleanup** | Deactivation, restart, site switch | Revoke active epoch immediately; cancel queued work; wait for owned workers/processes to exit before closing SQLite; zero leaked watchers/timers/handles; target UI ack ≤ 5s. |

---

## 6. Two-Tier TDD & Verification Pyramid

| Tier | Runner & Speed | Scope | When It Runs |
|---|---|---|---|
| **Tier 1 — Inner TDD Loop** | `pytest` / `unittest` (Python), `node --test` (TS core logic) — **< 2s** | Pure unit & contract tests written **first (Red → Green → Refactor)** for every module in the same task. Uses temp/in-memory fixtures + golden inputs from `plans/test-inputs/`. | Every single commit / Red-Green-Refactor step. |
| **Tier 2 — Outer Verification Loop** | LSP stdio harness, MCP HTTP/stdio tests, per-domain VS Code Extension Host suites (`host/{diagnostics,bench,editor,inspector,workbench,ai}.test.ts`), Semgrep differential checks, domain perf smoke benchmarks | Real transport, real SQLite concurrency/WAL interleaving, real VS Code host UI/accessibility/CSP, isolated Frappe v15/v16 bench tests, VSIX packaging. | End of each Plan milestone (Plans 03, 06, 07, 08, 09, 10) and CI. |

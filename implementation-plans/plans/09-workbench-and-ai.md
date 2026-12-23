# Plan 09 — Explorer, Inspector, Testing/Debug/Logs, Live-Site Workbench & AI/MCP

**Prerequisite:** Plan 07 Shared Host Core (`S01`–`S03`) · **Parallelism:** **Tracks A, B, and C are independent and can execute in parallel (and alongside Plans 07 & 08).** · **SLAs:** `SLA-2`, `SLA-4`, `SLA-6`, `SLA-7`, `SLA-8`
**References (read before coding):** [Bench & Explorer contracts](../../developer-docs/bench-and-explorer.md) · [Testing, debugging & logs](../../developer-docs/testing-debugging-and-logs.md) · [Live-site workbench contracts](../../developer-docs/live-site-workbench.md) · [AI & MCP internals](../../developer-docs/ai.md) · [Protocols & private routes](../../developer-docs/protocols.md)
**Reconstructed UI wireframes & keyboard/state specs (DRY — retained in legacy Plan 09):** [App Explorer (`F015`)](../../plans/plans/09-workbench-and-ai.md#ui-layout-and-interaction-implementation--app-explorer-tree) · [Desk routes (`F016`)](../../plans/plans/09-workbench-and-ai.md#ui-layout-and-interaction-implementation--qualified-native-desk-routes) · [Execution Chain (`F062`)](../../plans/plans/09-workbench-and-ai.md#ui-layout-and-interaction-implementation--effective-execution-chain--hooks-projection) · [Native Testing (`F045`–`F048`)](../../plans/plans/09-workbench-and-ai.md#ui-layout-and-interaction-implementation--native-testing-view) · [Debugging (`F064`)](../../plans/plans/09-workbench-and-ai.md#ui-layout-and-interaction-implementation--application-debugging) · [Structured Logs (`F065`)](../../plans/plans/09-workbench-and-ai.md#ui-layout-and-interaction-implementation--structured-logs) · [5-Tab DocType Inspector (`F063`)](../../plans/plans/09-workbench-and-ai.md#ui-layout-and-interaction-implementation--unified-doctype-inspector--doctype-viewer) · [Relationship Graph (`F070`)](../../plans/plans/09-workbench-and-ai.md#ui-layout-and-interaction-implementation--relationship-graph-and-accessible-list) · [Report Detail (`F077`)](../../plans/plans/09-workbench-and-ai.md#ui-layout-and-interaction-implementation--report-source-detail) · [`.frappenb` Notebook (`F066`)](../../plans/plans/09-workbench-and-ai.md#ui-layout-and-interaction-implementation--site-connected-native-notebook) · [Quick Record Peeker (`F067`)](../../plans/plans/09-workbench-and-ai.md#ui-layout-and-interaction-implementation--quick-record-peeker) · [Live vs. Workspace Diff (`F069`)](../../plans/plans/09-workbench-and-ai.md#ui-layout-and-interaction-implementation--source-effective-versus-site-comparison) · [Endpoint HTTP Workbench (`F080`)](../../plans/plans/09-workbench-and-ai.md#ui-layout-and-interaction-implementation--authorized-endpoint-http-workbench) · [AI/MCP View (`F074`)](../../plans/plans/09-workbench-and-ai.md#ui-layout-and-interaction-implementation--aimcp-status-and-context-display)

---

## Track A — Explorer, CodeLens, DocType Inspector, Graph & Reports (`F008`, `F015`, `F016`, `F062`, `F063`, `F070`, `F077`)

### Task 09-A.1 — Native Frappe Explorer TreeView, Desk Quick-Open & Report Explorer (`F015`, `F016`, `F077`)

**Files:** `typescript/src/explorer/frappeExplorer.ts`, `typescript/src/features/registerInspectorFeature.ts`, `python/frappe_engine/source_catalogs.py`, `package.json`, `typescript/test/explorerCore.test.ts`

**Behavior:**
- **`F015` Frappe App Explorer (`frappe_explorer`):** Native `vscode.window.createTreeView` loading apps → modules → DocTypes / fields / reports lazily via paginated `frappe/get_data` (`SLA-6`), with server-side search across unexpanded items and exact app/root disambiguation. Retires legacy `apps_webview.ts` tree rendering (SRP).
- **`F016` Desk Quick-Open:** Opens verified native Desk URLs (list, form with record ID, Single route, Customize Form, Role Permissions) for the active site/origin; never fabricates standalone pages for child tables.
- **`F077` Report Source Explorer & Assistance (`C26`):** Inspect report JSON metadata, literal JS filter definitions, and linked Python/SQL files without executing SQL or building a native Desk report editor.

**TDD Cycle:** Red → Green → Refactor in `explorerCore.test.ts` and `python/tests/test_report_catalog.py`.

### Task 09-A.2 — CodeLens `bench execute`, Execution Chain, 5-Tab Inspector & Relationship Graph (`F008`, `F062`, `F063`, `F070`)

**Files:** `typescript/src/views/{doctype_inspector,doctype_graph_webview}.ts`, `python/frappe_vscode/codelens_service.py`, `typescript/test/host/inspector.test.ts`

**Behavior:**
- **`F008` CodeLens `bench execute`:** Lazy CodeLens on eligible callables; displaying/navigating never executes; clicking routes through `C16` Tier-2 confirmation showing exact callable and active site.
- **`F062` Effective Execution Chain:** CodeLens + Inspector `Hooks` tab tracing controller inheritance, `override_doctype_class`, `extend_doctype_class`, `doc_events`, client form handlers, and permission hooks (separating registration locations from definitions and flagging dynamic/ambiguous chains).
- **`F063` 5-Tab DocType Inspector (`frappe-vscode.openDocTypeInspector`, `C21`):** Read-only webview (`retainContextWhenHidden: false`, `C20`) with unified revision-locked tabs: `Fields` (base vs effective with Custom Fields & Property Setters), `Hooks` (`F062`), `Files`, `Tests` (reusing native Test Explorer status), and `Graph` (`F070`). Never runs live DB queries on open; explicit button hands off to `F069` live diff.
- **`F070` Interactive DocType Relationship Graph (`frappe-vscode.showDocTypeGraph`):** Reused inside Inspector and standalone; shows `Link`, `Table`, `Table MultiSelect`, and `Dynamic Link` edges (bounded 200 nodes / 1,000 edges per expansion, cycle-safe, paired with an accessible keyboard-navigable list).

**TDD Cycle:** Red → Green → Refactor (Python + TS unit tests + `typescript/test/host/inspector.test.ts`).

---

## Track B — Native Testing, One-Click `debugpy` & Structured Logs (`F045`–`F048`, `F064`, `F065`)

### Task 09-B.1 — Cohesive Native Test Controller (`F045`, `F046`, `F047`, `F048` Consolidated)

**Files:** `typescript/src/testing/{frappeTestController,frappeTestCore}.ts`, `typescript/test/frappeTestCore.test.ts`

**SRP Consolidation (1 cohesive module instead of 4 fragmented tasks):**
- **`F045` Native Testing Panel:** `vscode.tests.createTestController` grouping workspace/app/module/file/class/method/parameterized leaves via static SQLite discovery (never importing/executing code on discovery; retiring stale leaves; flagging incomplete discovery rather than silently truncating).
- **`F046` Auto-Expand Context:** Reveal the active editor's test method/class/controller association without stealing focus, changing site, or overriding user collapse.
- **`F047` Granular Execution:** Deduplicated app/module/class/method/parameterized selection + exclusions + Rerun Failed; rejects unsupported subsets rather than widening to the whole module; requires disposable/verified test site (`C16` Tier-2 confirmation).
- **`F048` Inline Status & Output:** Accurate per-run attributable states (queued, started, passed, failed, skipped with reason, canceled, stale history) — never marking all tests passed from exit code `0` alone; bounded redacted output (`SLA-7`).

**TDD Cycle:** Red → Green → Refactor in `frappeTestCore.test.ts`.

### Task 09-B.2 — One-Click `debugpy` Configurations (`F064`) & Structured Multi-Process Log Stream (`F065`)

**Files:** `typescript/src/commands/debug_commands.ts`, `typescript/src/views/{log_streamer,log_streamer_core}.ts`, `python/_debug_server.py`, `typescript/test/logStreamerCore.test.ts`, `typescript/test/host/testing.test.ts`

**Behavior:**
- **`F064` One-Click `debugpy`:** Temporary debug sessions (or previewed additive `launch.json` writes preserving existing user entries) for web, worker, test (carrying exact `F047` selection), and patch targets; verifies interpreter, `debugpy`, port availability, and path mappings without installing packages implicitly; distinguishes **Stop** (owned processes) vs **Detach** (external processes).
- **`F065` Structured Multi-Process Log Stream (`frappe-vscode.streamBenchLogs`):** Site vs Bench-wide scope, process/severity/static-asset filtering without mutating byte cursors, rotation/truncation gap markers, 64 KiB read chunks & initial tail, 1 MiB redacted ring per stream, max 4 streams/host (`SLA-7`), optional opt-in request/worker correlation, and complete watcher/descriptor cleanup on close (`SLA-8`).

**TDD Cycle:** Red → Green → Refactor in `logStreamerCore.test.ts` + `typescript/test/host/testing.test.ts`.

---

## Track C — Live-Site Workbench, AI/MCP Server & Chat Skills (`F066`, `F067`, `F069`, `F074`, `F080`, `F085`)

*(Note: Static SQL Preview `F068` lives in Plan 08 and Headless CI `F078` lives in Plan 06 — keeping Track C strictly focused on Live-Site Workbench and AI/MCP.)*

### Task 09-C.1 — Live-Site Bridge (`C15`) & Workbench UI (`F066`, `F067`, `F069`, `F080`)

**Files:** `python/frappe_engine/{bench_bridge,live_site}.py`, `typescript/src/notebook/frappeNotebook.ts`, `typescript/src/views/site_workbench.ts`, `typescript/src/features/registerWorkbenchFeature.ts`, `package.json`, `python/tests/test_live_site.py`, `typescript/test/host/workbench.test.ts`

**Behavior & Safety (Zero implicit live reads; live data NEVER written to static SQLite):**
- **`F066` Site-Connected Notebook (`.frappenb`, `frappe-vscode.newSiteNotebook`):** Native VS Code Notebook serializer + controller storing cell ID, language, and source only (never outputs, credentials, or site binding). Opening/saving never executes; running a single cell requires explicit Tier-2 confirmation and runs isolated by default with bounded, sanitized output.
- **`F067` Quick Record Peeker (`frappe-vscode.peekRecords`):** Read-only, server-permission-enforced preview of last *N* records (explicit field selection, max 100 rows / 1 MiB per page, `SLA-6`); never falls back to `get_all`, `ignore_permissions`, or raw SQL.
- **`F069` Side-by-Side Live vs. Workspace Diff (`frappe-vscode.compareSiteMetadata`):** Explicit comparison of base or source-effective metadata vs authorized live site metadata (DocType, Custom Field, Property Setter, Client/Server Script, Print Format, Report, Fixtures), preserving missing vs `null` vs empty distinctions and relative order; strictly read-only (no auto-sync).
- **`F080` Authorized Endpoint HTTP Workbench (`frappe-vscode.openEndpointWorkbench`):** Resolve exact effective route/override, verb, arguments, origin, site, and principal; require single-use confirmation per request; prohibit raw arbitrary URLs, automatic authenticated redirects, or credential logging; distinguish HTTP status from business-effect status with bounded 1 MiB redacted response (`SLA-6`).

**TDD Cycle:** Red → Green → Refactor in `python/tests/test_live_site.py` + `typescript/test/host/workbench.test.ts`.

### Task 09-C.2 — AI & MCP Server (`F074`) + VS Code Chat Skills & Sync (`F085`)

**Files:** `python/mcp_protocol.py`, `python/mcp_server.py`, `python/frappe_engine/schema_compressor.py`, `typescript/src/mcp/mcpProvider.ts`, `typescript/src/skills/{skillSync,skillSyncCore}.ts`, `typescript/src/views/ai_mcp_webview.ts`, `typescript/src/features/registerAiFeature.ts`, `typescript/test/skillSync.test.ts`, `typescript/test/host/ai.test.ts`

**Behavior:**
- **`F074` Expose Workspace Index to AI Agents:**
  - Embedded localhost Streamable HTTP MCP server (`frappe-vscode.mcp.enabled`) sharing `C05`/`C07`/`C08` + standalone stdio MCP (`python/mcp_stdio.py`).
  - Complete documented surface: **10 tools** (`get_effective_doctype`, `trace_doctype_hooks`, `resolve_frappe_symbol`, `search_whitelisted_apis`, `find_doctype_references`, `find_field_usages`, `explain_permission_chain`, `validate_frappe_file`, plus opt-in `run_frappe_tests` & `inspect_live_customizations` gated by `frappe-vscode.mcp.allowBenchExecution`), **3 resources** (`Frappe Bench Overview`, `Merged Bench Hooks`, `Traced frappe.get_hooks Calls`), and **3 prompts** (`scaffold-safe-override`, `create-whitelisted-api`, `write-idempotent-patch`).
  - Bounded paged context bundles (200 items / 1 MiB, 32 cursors, 60s TTL; 64 KiB MCP result cap, `SLA-6`), prompt-injection isolation (source content treated strictly as data), and `frappe-vscode.copyMcpConfig` for external clients (Claude Code, Cursor).
- **`F085` VS Code Chat Skills, Instructions & Workspace Sync:** Maintain `chatInstructions` (`skills/frappe-workspace.instructions.md`), all 5 `chatSkills`, and `frappe-vscode.syncSkills` with previewed destination review and zero silent writes.

**TDD Cycle:** Red → Green → Refactor in `test_mcp_server.py`, `skillSync.test.ts`, and `typescript/test/host/ai.test.ts`, plus webview lifecycle memory check (`SLA-4`: 1,000 open/close cycles ≤ 64 MiB settled host growth).

---

## Plan 09 Exit Gate

- Tracks A, B, and C pass all Tier 1 unit suites and per-domain Tier 2 host suites (`host/{inspector,testing,workbench,ai}.test.ts`).
- Webview memory & log-stream resource leak smoke tests pass (`SLA-4`, `SLA-7`, `SLA-8`).
- `docs/explorer-and-doctype-inspector.md`, `docs/testing-debugging-and-logs.md`, `docs/live-site-workbench.md`, `docs/ai.md`, and their `developer-docs/` counterparts match 100%.

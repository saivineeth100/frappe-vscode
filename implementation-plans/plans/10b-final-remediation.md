# Plan 10b — Final Remediation Gate (Post-Plan-10 Audit)

**Baseline:** `feat/plan-10-final-release` (`1dbefdc`, v`0.1.0`) · **Follows:** [AGENTS.md](../AGENTS.md), [shared-engineering.md](../contracts/shared-engineering.md) · **Prior remediation:** [06b-closure-and-hardening.md](06b-closure-and-hardening.md)

This document lists **every remaining bug, stub, unwired module, safety violation, test gap, CI/packaging gap, and documentation mismatch** found after auditing `feat/plan-10-final-release`. Complete Tasks `10b.1`–`10b.8` (strict **Red → Green → Refactor** TDD) before tagging and publishing `0.1.0`.

> **Already verified clean (do NOT rework):**
> - Plan 06b critical core: `SqliteStore` v7 + FTS5 + `SqliteDependencyStore` (`dep_partition` PK) + `DiagnosticCacheStore` + `SemanticQueryService` + `DIAGNOSTICS_CONTROLLER.set_stores(...)`; v6 mirrors (`CACHE_SCHEMA_VERSION = 6`, `BenchSnapshot`, `SnapshotMap`, `TextIndex`, `NameIndex`, `_DISK_DIAGNOSTICS`, `_DIAGNOSTIC_DEPENDENTS`) retired; `F086` `clearDiagnosticCache`/`indexStatistics` fixed; `extension.ts` thinned to 660 lines; `C04`/`C06`/`C09`/`C10`/`C08` AST boundaries clean; zero `import frappe` in static code; all 13 `python/tests/diagnostics/fixtures/<category>.json` exist; `unittest discover` matches `pytest` at 315 top-level tests.
> - Plan 07 core: `S01` (`SessionManager`, `ProtocolClient`), `S02` (`EffectGateway`), `S03` (`WebviewSession`/`WebviewRegistry`), `F010` (`bench_dashboard.ts`), `F075` (`backup_commands.ts`), `F084` (`configureEditor`), all 45 `package.json` commands wired 1-to-1.
> - Plan 08 core: `editor_service.py`, `navigation_service.py`, `template_context.py`, `sql_preview.py` (`F068`, strictly static), `rename_impact.py` (`F076`), `F022`–`F033` snippets (14 Python + 8 JS).
> - Plan 09-C AI/MCP: 10 MCP tools, 3 resources, 3 prompts, `bench_bridge.py`, `copyMcpConfig`, 5 `skills/*/SKILL.md`, `syncSkills`, `ai_mcp_webview.ts`.
> - Docs baseline: `build/verify_docs.py` passes, 0 broken links/anchors (incl. `skills/**`), `docs/reference.md` has all 45 commands & 19 settings with exact scopes, `55/55` `frappe.fix.*` IDs match, `CHANGELOG.md` matches `0.1.0`, `manifest.json` honestly marks cells `unverified`.

---

## Summary Matrix

| Task | Severity | Area | Scope |
|---|---|---|---|
| **10b.1** | High | Plan 09-C (`F066`, `F067`, `F069`, `F080`) | Replace toast stubs with real Live-Site Workbench UI, LSP routes, HTTP client, and `.frappenb` `NotebookController` |
| **10b.2** | High | Plan 09-A (`F008`, `F063`, `F070`, `F015`, `F077`) | Fix `doctype_graph_webview.ts` `retainContextWhenHidden: true`, complete 5-tab Inspector + `WebviewSession`, wire CodeLens `bench execute`, retire `apps_webview.ts`, paginate Explorer, wire `reportDetail` |
| **10b.3** | High | Plan 09-B (`F045`–`F048`, `F064`, `F065`) | Harden `frappeTestController.ts` (safety/accuracy), wire `debug_commands.ts`, wire & fix `log_streamer.ts` / `log_streamer_core.ts` redaction & truncation bugs |
| **10b.4** | High | Plan 10 (`host/*.test.ts`, `tsconfig.json`) | Fix broken `host/ai.test.ts`, typecheck `typescript/test/`, and run genuine Extension Host / isolated-VSIX tests |
| **10b.5** | Medium | Plan 06b residuals | Finish `lsp_server.py` modularization, `prospective.py` semantic shadowing/baseline, `planner.py` `plan_fix_all()`, `cross_file.py` section-aware patch registration, `cache_store.py` touch-flush, `StrEnum` & `read_bounded_regular_bytes` |
| **10b.6** | Medium | Plans 07 & 08 polish | Trim Command Palette (~20 visible), wire `suggestCrossAppExtraPaths` & `reload-doc` & `F079` translations, route `newPatch`/`newWhitelistedApi` through `frappe/scaffolds/prepare` preview, fix `createFile`+`insert` guard & inlay-hint setting |
| **10b.7** | Medium | CI, Packaging & Formatting | Fix 26 Prettier files, stage `bundled/native/` via `build/package_native.py` in CI/release, fix `vsce ls | grep`, run Python `3.11`+`3.14` in `release.yml`, align `tree-sitter` test env |
| **10b.8** | High | Docs & `TRACKER.md` Parity | Fix stale `127 branches` / `50–58 selectors`, `source-index.md` DDL, `protocols.md` methods, `validation.md`, `quick-actions.md`, `registry.md`, `rules/system.md`, `docs/reference.md`, snippet prefixes, typos, `verify_docs.py`, and honest `TRACKER.md` statuses |

---

## Task 10b.1 — Live-Site Workbench (`F066`, `F067`, `F069`, `F080`)

**Severity:** High · **Components:** `C15`, `C20`, `C23`

### Remaining Defects
1. **`typescript/src/features/registerWorkbenchFeature.ts:37-74`:** `peekRecords` (`F067`), `compareSiteMetadata` (`F069`), and `openEndpointWorkbench` (`F080`) only prompt for input and call `vscode.window.showInformationMessage('Prepared ...')`.
   - No `typescript/src/views/site_workbench.ts` exists.
   - `python/frappe_engine/live_site.py` helpers (`build_record_peek_plan`, `diff_workspace_vs_live_metadata`, `classify_endpoint_response`) are not exposed by any LSP route.
   - `frappe/live/prepareEndpoint` (`python/lsp_server.py:2183-2198`) is never called by TypeScript.
   - No confirmed HTTP execution client exists for `F080`.
2. **`typescript/src/notebook/frappeNotebook.ts` & `registerWorkbenchFeature.ts:18-36` (`F066`):**
   - `FrappeNotebookSerializer` exists and strips outputs/credentials/site binding, **but zero `vscode.notebooks.createNotebookController` exists anywhere in `typescript/src/`**, so cells cannot run.
   - `newSiteNotebook` opens an untitled `language: 'json'` text document instead of a `.frappenb` notebook editor.

### Required Changes
- **`F066` `.frappenb` Notebook:**
  - Implement and register a `NotebookController` for `FRAPPE_NOTEBOOK_TYPE` requiring explicit **Tier-2 modal confirmation** per cell execution (host, bench, site, code preview; isolated by default; bounded sanitized output; never auto-retried).
  - Update `newSiteNotebook` to create/open a real notebook document (`vscode.workspace.openNotebookDocument(FRAPPE_NOTEBOOK_TYPE, data)` + `vscode.window.showNotebookDocument(...)`).
- **`F067` / `F069` / `F080` Workbench UI & LSP Routes:**
  - Wire `frappe/live/peekRecords`, `frappe/live/compareMetadata`, and `frappe/live/prepareEndpoint` in `python/lsp_server.py` (calling `live_site.py` + `bench_bridge.py`, enforcing explicit target authorization, read-only permissions for `F067`/`F069`, zero writes to static SQLite).
  - Create `typescript/src/views/site_workbench.ts` built on `WebviewSession` / `WebviewRegistry` (`retainContextWhenHidden: false`, nonce CSP, `SLA-6` caps: Peeker ≤ 100 rows / 1 MiB, HTTP response ≤ 1 MiB redacted).
  - Implement single-use confirmed HTTP execution for `F080` (no raw arbitrary URLs, no automatic authenticated redirects, redact credentials, distinguish HTTP status vs. business-effect status).
  - Replace the three toast stubs in `registerWorkbenchFeature.ts` with real calls into `site_workbench.ts`.

### TDD Cycle
- Python unit tests for the live LSP routes (`python/tests/test_live_site.py`).
- Node unit tests for notebook controller confirmation/cancellation and workbench message/cap validation (`typescript/test/workbenchCore.test.ts`).

---

## Task 10b.2 — DocType Graph, 5-Tab Inspector, CodeLens, Explorer & Reports (`F008`, `F015`, `F016`, `F062`, `F063`, `F070`, `F077`)

**Severity:** High · **Components:** `C18`, `C20`, `C21`, `C25`, `C26`

### Remaining Defects
1. **`typescript/src/views/doctype_graph_webview.ts:27` (`F070`):** Still sets **`retainContextWhenHidden: true`** (violates `SLA-4`, `S03`, `AGENTS.md` §6), creates a raw `createWebviewPanel` bypassing `WebviewSession`/`WebviewRegistry`, and never disposes `onDidReceiveMessage`.
2. **`typescript/src/views/doctype_inspector_html.ts:74-136` & `typescript/src/features/registerInspectorFeature.ts:53-64` (`F063`):**
   - Renders 5 tab buttons (`fields`, `hooks`, `files`, `tests`, `graph`) but only **2** `<section role="tabpanel">` blocks (`fields`, `graph`). `Hooks`, `Files`, and `Tests` panels are missing.
   - Inline `<script>` has **zero tab-switching JS** (only handles `#compare-live-btn`).
   - `registerInspectorFeature.ts` bypasses `WebviewSession`/`WebviewRegistry` (no 8-view cap, no visibility cancellation, no message validation, undisposed `onDidReceiveMessage`).
   - `doctype_inspector_html.ts:3-22` duplicates `escapeHtml`/`buildStrictCsp` instead of reusing `webview_session.ts`.
3. **`python/frappe_vscode/codelens_service.py:46-85` (`F008`):** `compute_bench_execute_lenses` is never imported or called by `python/lsp_server.py`, and line 80 emits nonexistent command `frappe-vscode.benchExecuteCallable`.
4. **Legacy `apps_webview.ts` (1,598 lines) not retired:** Still registered as `frappe_apps` (`package.json:59,93,643,648`, `extension.ts:49,229-232`, `tree_view_helper.ts`), and `view/title` buttons still target `frappe_apps` instead of `frappe_explorer`.
5. **`typescript/src/explorer/frappeExplorer.ts:23-32,67-76` (`F015`):** Calls unpaginated `{ dataType: 'app' }` via `tree_view_helper.ts:312` instead of paginated `frappe/get_data` (`app-summary` / `children` / `search`), and `setSearchFilter()` / `refresh()` have zero callers.
6. **`frappe/reportDetail` (`F077`, `lsp_server.py:2164-2180`):** Unwired on the TS side; clicking a report in `frappeExplorer.ts:54-60` calls `openDocTypeController`.
7. **`registerInspectorFeature.ts:83-87` (`F016`):** `openInDesk` hardcodes `'http://localhost:8000'` instead of reading the active site's configured origin/`host_name`.

### Required Changes
- Migrate `DocTypeGraphPanel` and `openDocTypeInspector` onto `WebviewSession` + `WebviewRegistry` with `createWebviewPanelOptions()` (`retainContextWhenHidden: false`), proper disposal, and shared `escapeHtml`/`buildStrictCsp`.
- Implement all 5 Inspector tab panels (`fields`, `hooks`, `files`, `tests`, `graph`) + accessible keyboard/click tab switching JS + `getState`/`setState` persistence.
- Wire `compute_bench_execute_lenses` into LSP `textDocument/codeLens`, register `frappe-vscode.benchExecuteCallable` (routing through `EffectGateway` Tier-2 confirmation showing exact callable & active site), and add it to `docs/reference.md`.
- Wire `frappeExplorer.ts` to paginated `frappe/get_data` (and update `lsp_server.py:1819-1837` `search` branch to query SQLite `search_fts` instead of iterating in-memory dicts), hook up `refresh`/`search` actions, move `view/title` buttons to `frappe_explorer`, and retire `apps_webview.ts` / `frappe_apps`.
- Wire `frappe/reportDetail` to open report source detail (metadata/filters/Python/SQL files without executing SQL).
- Resolve active site origin in `openInDesk` before falling back to manual prompt.

### TDD Cycle
- Unit tests confirming `retainContextWhenHidden === false` across every webview creator, all 5 Inspector tab panels + tab-switch wiring, paginated `frappeExplorer` cursor loading, `frappe/get_data` FTS5 search, CodeLens `bench execute` Tier-2 routing, and `reportDetail` wiring.

---

## Task 10b.3 — Native Testing, `debugpy` & Structured Log Stream (`F045`–`F048`, `F064`, `F065`)

**Severity:** High · **Components:** `C16`, `C22`, `C20`

### Remaining Defects
1. **`typescript/src/testing/frappeTestController.ts` (`F045`–`F048`):**
   - Line 294: Calls `cp.spawn(benchExe, args, { cwd, shell: false })` directly, **bypassing `EffectGateway`** (zero Tier-2 confirmation dialog, zero per-bench mutating conflict lock).
   - Lines 242–254: Only passes `--test` when `group.items.length === 1`; selecting multiple methods in one module **silently widens execution to the entire module**.
   - Lines 274–275: Marks all tests passed on exit code `0` alone even without per-test attribution.
   - Line 101: `findFiles(..., 250)` silently truncates at 250 files/app instead of querying SQLite discovery and reporting incomplete coverage.
   - Lines 298–307: Unbounded `output += str` accumulation (no 1 MiB redacted ring).
   - Missing: `Rerun Failed`, active-editor auto-expand (`F046`), parameterized test leaves, and stale-leaf pruning on rediscovery.
2. **`typescript/src/commands/debug_commands.ts` (`F064`):** Completely unwired dead code (zero imports anywhere in `typescript/src/`). Also verify whether `python/_debug_server.py` (excluded at `.vscodeignore:11`) is intentionally dev-only.
3. **`typescript/src/views/log_streamer.ts:111-185` (`F065`):**
   - Lines 124–128: `Buffer.alloc(stat.size - offset)` performs **unbounded read/allocation** (no 64 KiB chunk cap on incremental reads).
   - Line 130: Writes raw unredacted bytes — ignores `redactLogLine`, `classifyLogSeverity`, and ring buffer in `log_streamer_core.ts`.
   - Does not enforce max 4 concurrent streams (`log_streamer_core.ts:227-244` unused) or provide site vs. bench-wide scope and process/severity/static-asset filtering.
4. **Bugs in `typescript/src/views/log_streamer_core.ts`:**
   - Lines 113, 126–128: `redactLogLine()` calls `full.replace(secretVal, '<redacted>')`, which replaces the **key** instead of the **value** when `secretVal` matches/substrings the key (e.g., `password=password` → `<redacted>=password`). `SECRET_RE` also misses `Authorization: Bearer <token>` (only redacts `Bearer`), quoted values with spaces, `cookie`/`set-cookie`, and generic `secret`.
   - Lines 179, 192: `appendChunk()` slices UTF-16 characters (`chunk.slice(0, LOG_CHUNK_BYTES)`) while advancing `cursorOffset = fileSizeBytes`, silently dropping trailing log data without a gap marker.

### Required Changes
- **`frappeTestController.ts`:** Route execution through `EffectGateway` (Tier-2 confirm + per-bench lock + 1 MiB redacted output ring); emit exact per-method invocations or reject unsupported subsets instead of widening; require per-test output attribution (mark unattributed as errored/skipped, never auto-pass from exit code `0`); discover via SQLite + report incomplete coverage; prune stale leaves; add `Rerun Failed`, parameterized leaves, and non-stealing `F046` auto-expand.
- **`debug_commands.ts`:** Wire one-click `debugpy` command(s) (web, worker, test carrying `F047` selection, patch) into `registerInspectorFeature`/`registerTestingFeature` (temporary sessions or previewed additive `launch.json` writes; Stop vs. Detach distinction).
- **`log_streamer.ts` & `log_streamer_core.ts`:**
  - Fix `redactLogLine()` to replace matched capture group positions (value span, never key span) and cover `Authorization: Bearer <token>`, quoted values with spaces, `cookie`/`set-cookie`, and `secret`.
  - Fix `appendChunk()` to enforce byte-accurate 64 KiB reads (`fs.read` loop with fixed buffer), advance `cursorOffset` only by bytes actually read, and emit explicit truncation/rotation gap markers.
  - Wire `log_streamer.ts` to use `log_streamer_core.ts` redaction, ring buffer, max-4-stream guard, and site/bench/process/severity/static-asset filters.

### TDD Cycle
- Tests in `typescript/test/logStreamerCore.test.ts` (`password=password`, `Authorization: Bearer tok`, quoted secrets, multi-byte UTF-8 boundary chunks, 4-stream cap, rotation gap marker) and `typescript/test/frappeTestCore.test.ts` (multi-method non-widening, unattributed exit-0 handling, stale-leaf pruning, bounded output).

---

## Task 10b.4 — Fix `host/ai.test.ts`, Typecheck Tests & Run Real Extension Host Tests

**Severity:** High · **Area:** Plan 10 (`10.2`, `10.3`)

### Remaining Defects
1. **`typescript/test/host/ai.test.ts:93,98` is silently broken:**
   - Calls `new WebviewSession(\`inspector-${i}\`)` and `registry.unregister(session.id)`.
   - Actual constructor (`typescript/src/views/webview_session.ts:119`) requires `WebviewSessionConfig` (`{ viewId, allowedMessageTypes, postMessage }`), and the property is `session.viewId`, not `session.id`.
   - At runtime under Node type-stripping, all 1,000 cycles overwrite key `undefined` in `WebviewRegistry.sessions`, so the `SLA-4` test passes falsely.
2. **`tsconfig.json:6` only includes `typescript/src`:** Type errors in `typescript/test/**` are never caught by `npm run typecheck`.
3. **`typescript/test/host/*.test.ts` are pure `node:test` unit/manifest checks:** None of the 7 files launch a VS Code Extension Host or install/verify the built `frappe-vscode.vsix`.

### Required Changes
- Fix `typescript/test/host/ai.test.ts` to construct valid `WebviewSessionConfig` objects and unregister `session.viewId` (asserting `registry.activeCount` rises and returns to `0` on each cycle).
- Add a test typecheck config (e.g., `tsconfig.test.json` covering `typescript/test/**/*.ts`, wired into `npm run typecheck`) so test API mismatches fail CI immediately.
- Add real `@vscode/test-electron` (or documented isolated-host runner) verification executing all 6 domain suites (`diagnostics`, `bench`, `editor`, `inspector`, `workbench`, `ai`) against the installed `.vsix`, or honestly rename the Node unit files and mark GUI Extension Host verification as `unverified` in `TRACKER.md` and release notes if running headless without display.

---

## Task 10b.5 — Remaining Plan 06b Hardening & Refactoring Items

**Severity:** Medium · **Components:** `C03`, `C04`, `C05`, `C08`, `C09`, `C10`, `C16`

### Remaining Defects & Fixes
1. **`python/lsp_server.py` (2,461 lines):** Only `cache_handlers.py` (39 lines) was extracted. Split remaining handler groups into cohesive modules under `python/frappe_lsp/` (diagnostics/actions, editor/navigation/scaffolds, bench/config/get_data, inspector/live/MCP lifecycle) so `lsp_server.py` stays a thin composition root.
2. **`python/frappe_engine/diagnostics/prospective.py:117-144,277`:**
   - `_CandidateOverlayLookup` currently shadows only `get_file_text` and `file_exists`; shadow DocType/hook/symbol/patch query methods (or re-parse shadowed text on read) so cross-file edits reflect in dependent checks.
   - Line 277 runs `before_res` on each edited target file using `private_lookup` instead of `self._query_service`, leaking cross-file candidate edits into the target's baseline.
3. **`python/frappe_engine/diagnostics/fixes/planner.py:147-149`:** `plan_fix_all()` only checks `ProspectiveStatus.REGRESSION`; skip (or flag `needs_confirmation=True`) on `INCONCLUSIVE`, `EXCEEDS_BOUNDS`, and `TIMED_OUT` as `plan_for_finding()` does.
4. **`python/frappe_engine/diagnostics/fixes/cross_file.py:85-141`:** `_plan_register_patch` always appends to EOF instead of inserting inside the requested `[pre_model_sync]` / `[post_model_sync]` section, and computes `len(lines[-1])` instead of UTF-16 length when `prefix == "\n"`.
5. **`python/frappe_engine/storage/cache_store.py:56-113`:** `pending_touches` are popped before guarded early returns (losing touches when `write_slot` rejects) and are non-deduplicated (hot-file reads can push older unique touches past the 4,096 slice). Use an `OrderedDict` / deduplicated set and pop only after commit.
6. **`python/frappe_engine/security.py:270-278`:** `read_bounded_regular_bytes()` calls `normalize_path()` (`os.path.realpath`) *before* `O_NOFOLLOW`, so directly passed symlinks are followed (if rejecting symlinked `--settings` files is intended, open with `O_NOFOLLOW` on the raw path).
7. **`security_and_tx.py` minor edge case:** `_plan_restrict_http_methods` `startswith("@frappe.whitelist")` also matches `@frappe.whitelist_custom`; tighten to exact token match (followed by whitespace, `(`, or EOL) and handle multi-line decorators.
8. **`child_process` bypasses:** Route `typescript/src/commands/site_commands.ts:246` and `bench_commands.ts:34` through `EffectGateway` (both already use `shell: false` / `execFile`).
9. **Remaining raw string `frozenset`s:** Convert to `StrEnum` in `rules/{ux.py:28, security.py:35-37, correctness.py:50, doctype.py:64}`.

---

## Task 10b.6 — Plan 07 & Plan 08 Polish Items

**Severity:** Medium

1. **Command Palette hygiene (`F087`, `package.json:382-639`):** Currently **42 visible** commands (only 3 hidden via `when: "false"`). Move secondary/contextual commands behind `showQuickMenu` or `when: "false"` / tree context menus to hit the ~20-command target.
2. **`F012` `suggestCrossAppExtraPaths` (`typescript/src/commands/bench_ui.ts:29`):** Wire into Bench discovery / Health Check / Quick Menu (currently zero callers).
3. **`F006` `reload-doc` (`typescript/src/features/registerBenchFeature.ts:850-858`):** Add `reload-doc` option to the `benchMaintenance` QuickPick (already supported in `effects.ts` and `maintenance_commands.ts`).
4. **`F005` (`newPatch`) & `F071` (`newWhitelistedApi`) (`typescript/src/commands/scaffold_commands.ts:99-187`):** Route through `frappe/scaffolds/prepare` + native `WorkspaceEdit` (`needsConfirmation: true`) instead of direct `fs.writeFile`; add the matching JSDoc-typed JS `frappe.call`/`xcall` pair for `newWhitelistedApi`. (Also check `generateFixturesSnippetCommand`.)
5. **`F079` Translation Catalogue (`python/frappe_engine/source_catalogs.py:45-132`):** Wire `parse_translation_csv`, `lookup_translation_entries`, and `validate_translation_placeholders` to LSP/UI (currently unwired).
6. **Minor polish:**
   - `registerBenchFeature.ts:508-518`: add HTTP/port readiness check before reporting dev server started (`F003`).
   - `app_commands.ts:79-146`: include git branch and dirty-worktree checks (`F004`/`F014`).
   - `registerEditorFeature.ts:67-69`: guard `op_kind === 'create'` so it refuses/skips if the file already exists instead of pairing `ignoreIfExists: true` with an unconditional `(0, 0)` insert.
   - `lsp_server.py:2083`: read inlay-hints enabled setting instead of hardcoding `enabled=True`.

---

## Task 10b.7 — CI, Packaging & Formatting

**Severity:** Medium

1. **Prettier formatting:** Run `npx prettier --write` on the 26 failing files flagged by `npm run format-check` (25 files under `typescript/src/**` + `.github/FUNDING.yml`).
2. **Native wheel staging in CI & release (`.github/workflows/ci.yml:58-61`, `.github/workflows/release.yml:81-84`):**
   - Both `pip install tree-sitter==0.25.2 tree-sitter-javascript==0.25.0` globally instead of running `python -m build.package_native` to stage/test `bundled/native/` resolution (currently shipping empty/unverified `bundled/native/`).
   - Add a `bundled/native/` resolution smoke test in CI.
   - Run `build/verify_package.py --vsix frappe-vscode.vsix` and replace `vsce ls | grep -E` (which passes if *any one* entry matches) with explicit per-entry checks.
   - Expand `release.yml:54` test matrix from Python `3.14` only to `['3.11', '3.14']` (matching `ci.yml`).
3. **Local/dev `tree-sitter` installation:** Install pinned `tree-sitter==0.25.2 tree-sitter-javascript==0.25.0` in the verification/dev environment so all 315 Python tests pass (0 failures).

---

## Task 10b.8 — Documentation, `verify_docs.py` & `TRACKER.md` Parity

**Severity:** High

### High Priority Doc Fixes
- [ ] **Stale `127 branches` / `50–58 selectors` counts** (actual: **97 branches**, **5** mandatory `FR-SYS-001` + **92** ordinary, **9** unique `upstream_selectors` / **9** assignments):
  - `developer-docs/diagnostics/architecture.md:28`
  - `developer-docs/diagnostics/validation.md:95`
  - `developer-docs/ai.md:257`
  - `developer-docs/diagnostics/quick-actions.md:1005`
  - `developer-docs/diagnostics/testing.md:28,126`
  - `developer-docs/verification-and-release.md:92`
  - `implementation-plans/IMPLEMENTATION-PLAN.md:9`
- [ ] **`developer-docs/source-index.md:307-313`:** Fix `idx_files_diag_seq` (not a partial index), add `meta_json` to `symbols`, and replace old column names in `hooks` (`doctype_key`, `event_name`, `target_path`, `target_kind`) and `patches` (`phase`, `execution_key`, `module_identity`, `is_inline`).
- [ ] **`developer-docs/protocols.md`:**
  - Document the 16 missing registered `frappe/*` handlers (`availableSites`, `clearDiagnosticCache`, `configureEditor`, `diagnostics/cancelWorkspaceValidation`, `diagnostics/validateWorkspace`, `doctypeGraph`, `filesChanged`, `get_hooks_summary`, `get_mcp_status`, `indexStatistics`, `live/prepareEndpoint`, `refresh`, `reindex`, `renameImpact`, `reportDetail`, `semanticTokens`).
  - Reconcile the 4 unregistered `frappe/siteWorkbench/*` methods (line 299) once Task 10b.1 implements them.
  - Remove `*(Planned — Plan 08)*` from `frappe/scaffolds/prepare` (line 110).
  - Fix line 273 caller (`tree_view_helper.ts:312`, not `apps_webview.ts`) and line 287 FTS5 claim once `frappe/get_data` `search` actually queries `search_fts`.
- [ ] **`developer-docs/diagnostics/validation.md`:** Fix `frappe/reindexBench` → `frappe/reindex` (line 457); reconcile `validateWorkspace`/`cancelWorkspaceValidation` run-ID wording (line 288) with actual request/response shape.
- [ ] **Quick actions preview/risk alignment:**
  - `docs/diagnostics/quick-actions.md:48`: reconcile Fix All preview claim with `needs_confirmation=False` direct `applyEdit` (either add preview or update doc).
  - `developer-docs/diagnostics/quick-actions.md:87,451`: align `register-patch` risk (`REVIEWED_EDIT` only).
  - Reconcile `developer-docs/diagnostics/quick-actions.md:18,58` with the 15 `REVIEWED_EDIT` providers that set `needs_confirmation=False` (`policy_and_guidance.py`, `translations_and_ux.py`, `local_code.py`).
- [ ] **`developer-docs/registry.md:339`:** Replace removed `FrappeValidator(engine).validate_snippet(...)` snippet with `ValidationService`.

### Medium & Low Doc Fixes
- [ ] `developer-docs/diagnostics/rules/system.md:16-20`: add the 5th `FR-SYS-001` branch (`patches`).
- [ ] `package.json:246` vs `docs/reference.md:35`: remove `"off"` from `frappe-vscode.diagnostics.rules` description (`policy.py` rejects `"off"`).
- [ ] `docs/reference.md:98-99,116` & `developer-docs/dev.md:35`: match exact command titles (`New Scheduled Job`, `Generate TypeScript Interface (.d.ts)`) and update `frappe_apps` wording once retired in Task 10b.2.
- [ ] `developer-docs/snippets-and-scaffolding.md`: list all 22 snippet prefixes (14 Python + 8 JS).
- [ ] Fix 13 repeated-word typos (`docs/ci-validation.md:77`, `developer-docs/ci-validation.md:45`, `developer-docs/ai.md:386`, `developer-docs/bench-and-explorer.md:60,104,134,150,164,180,216,232`, `developer-docs/snippets-and-scaffolding.md:81`, `developer-docs/testing-debugging-and-logs.md:170`).
- [ ] Update stale tense in `developer-docs/diagnostics/architecture.md:93`; note `-h` in `docs/ci-validation.md:33`; deduplicate the single repeated note paragraph between `docs/` and `developer-docs/` `quick-actions.md`.
- [ ] Strengthen `build/verify_docs.py` to also scan `skills/**` and check snippet prefixes, command titles, setting scopes, LSP method parity, and branch/selector counts.
- [ ] **`implementation-plans/TRACKER.md`:** Keep statuses strictly honest (mark `F066`, `F067`, `F069`, `F080`, `F008`, `F063`, `F064`, `F065`, `F070`, `F079` `DONE` only after Tasks `10b.1`–`10b.3` and `10b.6` pass).

---

## Plan 10b Exit Gate (Required Before Tagging `v0.1.0`)

```bash
npm run lint && npm run typecheck && npm run format-check && npm test && npm run package
python -m compileall -q python
python build/verify_package.py
python build/verify_docs.py
python -m pytest -q python/tests
python -m unittest discover -s python/tests -p "test_*.py"
```

- [ ] Zero `retainContextWhenHidden: true` across all of `typescript/src/`.
- [ ] `F066`, `F067`, `F069`, `F080` are fully working (zero toast stubs); `F064` & `F008` wired; `F063` has all 5 tabs + switching JS; `F045`–`F048` & `F065` pass safety/redaction/bounded-read tests.
- [ ] `typescript/test/host/ai.test.ts` fixed and typechecked; test suite runs cleanly with `tree-sitter` installed (0 failures).
- [ ] CI/release workflows stage `bundled/native/` or explicitly record unverified target cells honestly in release notes.
- [ ] All Task `10b.8` doc fixes complete and `TRACKER.md` accurately reflects verified status.

# Plan 10c — Deep Audit Remediation & Pre-Release Bugfix Gate

**Baseline:** `feat/plan-10-final-release` (`eae75db`, v`0.1.0`) · **Follows:** [AGENTS.md](../AGENTS.md), [shared-engineering.md](../contracts/shared-engineering.md) · **Prior remediations:** [06b-closure-and-hardening.md](06b-closure-and-hardening.md), [10b-final-remediation.md](10b-final-remediation.md)

This document captures **every verified bug, regression, silent failure, security gap, LSP contract mismatch, packaging gap, and doc drift** remaining after inspecting `857d01f` and the newly fetched `eae75db` commit. Every claim below was **re-verified skeptically** against full caller chains and live Python/Node repros on `eae75db` (**0 false positives**; overstated/partial items and fix hazards are marked explicitly). Execute Tasks `10c.1`–`10c.7` using strict **Red → Green → Refactor** TDD before tagging `v0.1.0`.

> **What `eae75db` improved (keep):**
> - Added real `@vscode/test-electron` Extension Host E2E harness (`typescript/test/e2e/runTest.ts`, `suite/extension.e2e.test.ts`, `tsconfig.e2e.json`) and wired `xvfb-run -a npm run test:e2e` into CI/release.
> - Added `python/frappe_lsp/_params.py` (`as_payload_dict`) across `bench_handlers.py`, `editor_handlers.py`, `inspector_handlers.py`, and `live_handlers.py`.
> - Expanded `.github/workflows/release.yml` to a 6-target platform VSIX matrix (`linux-x64`, `linux-arm64`, `darwin-arm64`, `darwin-x64`, `win32-x64`, `win32-arm64`) with `cp311`–`cp314` + `abi3` wheel staging.
> - Prettier formatting (`npm run format-check`), `verify_package.py`, and `verify_docs.py` all pass on `eae75db`.
> - `registerWorkbenchFeature.ts` now accepts `TreeNode`-shaped objects from Explorer context menus, and `registerEditorFeature.ts` accepts optional `dialectArg`.
>
> **Critical regression introduced inside `eae75db`:** See **Task 10c.1 #1** (`lsp_server.py:110-115` overwrites `ToolServer._preserve_custom_params`, so live `LSP_SERVER` still mangles `"FR-SEC-001"` into `_0`).

---

## Summary Matrix

| Task | Severity | Scope |
|---|---|---|
| **10c.1** | Critical | Python LSP, SQLite hooks/customizations/patches ingestion & overlay correctness, silent `except Exception:` bugs (`eae75db` converter override, `bench_graph.py`, `engine_lookup.py`, `live_handlers.py`) |
| **10c.2** | Critical / High | TypeScript security & reliability (`EffectGateway` URL secret leak & pre-abort, `VERIFIED_METHOD_URL_RE` bypass, missing `isTrusted`, stale-generation race, Notebook `EPIPE`, parameterized test widening, `debugFrappe` `spawnSync`, hardcoded `hostId: 'local'`) |
| **10c.3** | High | Retired `frappe_apps` references in `tree_view_helper.ts`, cross-layer LSP contract mismatches (`frappe/configureEditor`, `frappe/mcpReady`, `validatePagedResponse`, `doctypeInspector`) |
| **10c.4** | Medium | Python diagnostics, quick-fix, bridge & concurrency bugs (`prospective.py` + kwarg-standardization hazard, `code_actions.py`, `get_data.py`, `diagnostics.py`, `security_and_tx.py`, `local_code.py`, `live_site.py`, `bench_bridge.py`, `lsp_server.py`, 7 remaining raw `frozenset`s) |
| **10c.5** | Medium | TypeScript lifecycle, error handling, restore verification, `log_streamer`, `bench_dashboard`, `app_commands`, path containment & races |
| **10c.6** | High / Medium | CI/release packaging & E2E test integrity (`verify_package.py`, `release.yml`, `ci.yml`, `extension.e2e.test.ts`, `test_step1_e2e_integration.py`, `test_plan_10b_hardening.py`) |
| **10c.7** | High / Medium | Remaining docs parity, `.devcontainer/README.md` broken link, `97/92/9/58/741` stale counts, `protocols.md` notifications, `verify_docs.py` blind spots & Low polish |

---

## Task 10c.1 — Critical Python Runtime, Overlay & Silent-Swallow Fixes

1. **[CRITICAL — Regression in `eae75db`] `python/lsp_server.py:110-115` overwrites `ToolServer._preserve_custom_params`**
   - `ToolServer.__init__` (`python/lsp_common/server.py:123-129`) registers `_preserve_custom_params` on `server.protocol._converter`, but `lsp_server.py:110-115` (helper at `:103`) immediately overwrites the hook for `JsonRPCRequestMessage` and `JsonRPCNotification` with `_structure_optional_params`.
   - **Verified empirically on `eae75db`:** `lsp_server.LSP_SERVER.protocol.structure_message({"method": "frappe/configureEditor", "params": {"site": "demo.local", "diagnostics": {"rules": {"FR-SEC-001": "error"}}}})` still produces `Object(site='demo.local', diagnostics=Object(rules=Object(_0='error')))`, silently breaking hyphenated rule IDs and dotted site names on the live server. (Omitted `params` returns `None`.)
   - **Fix:** Fold `if "params" not in obj: obj = {**obj, "params": None}` into `_preserve_custom_params` inside `lsp_common/server.py` and delete the overwriting hook in `lsp_server.py:103-115`. Update `test_as_payload_dict_unwraps_real_pygls_namedtuple_object` (`test_plan_10b_hardening.py:307-348`) to assert against **`lsp_server.LSP_SERVER`** directly (not only a fresh `ToolServer` at `:313`).

2. **[HIGH] Wrong `hooks` payload key & invalid `HookRow` kwargs** — `python/frappe_engine/bench_graph.py:672-688`
   - `_payload_to_contribution` is called on **both** disk ingestion (`bench_graph.py:819` in `apply_delta`) and live overlays (`bench_graph.py:2478` in `set_buffer`).
   - `_hooks_payload` (`bench_graph.py:2577-2584`) produces `hook_usages`, `hook_values`, `opaque_hooks`, `text` — never `"hooks"`. SQLite `hooks` table stays empty for real `hooks.py` files.
   - Lines `677-686` pass invalid kwargs (`app_id`, `key_path`, `target`) to `HookRow`, whose actual fields (`sqlite_store.py:155-164`) are `(file_path, ordinal, hook_name, doctype_key, event_name, target_path, target_kind, line, is_opaque)` → verified `TypeError`.
   - **Fix:** Populate `HookRow` tuples from the real `_hooks_payload` structures using exact field names.

3. **[HIGH — On-disk + Overlay] Empty `customizations` & `patches` in `_payload_to_contribution`** — `python/frappe_engine/bench_graph.py:563-699,2472-2490`
   - `_payload_to_contribution` is the **only** production caller of `upsert_file_contributions_batch` (`bench_graph.py:836`) and leaves `customizations=()` and `patches=()` empty — so SQLite `customizations`, `patches`, and `hooks` tables are empty **on disk too**, not merely wiped when overlaid.
   - When pre-populated rows exist, `set_buffer` → `_prepare_live_contribution` (`:2603-2609`) → `overlays.set_overlay` also causes `queries.py:331,762` to mask disk rows with empty tuples.
   - **Fix:** Populate `customizations` and `patches` inside `_payload_to_contribution` (matching the disk parser output) so both disk indexing and live overlays stay faithful.

4. **[HIGH] Nonexistent `self._engine.get_allowed_roots()` silently swallowed** — `python/frappe_engine/diagnostics/engine_lookup.py:75-81`
   - `FrappeEngine` exposes `allowed_roots()` (`bench_graph.py:1213`); `get_allowed_roots()` does not exist anywhere in `python/frappe_engine/`. Line `75` raises `AttributeError`, swallowed by `except Exception: return False` (`:80-81`).
   - Callers: `prospective.py:220`, `fixes/cross_file.py:50`, `rules/hooks.py:585`, and `test_step1_e2e_integration.py:185-186` (only passed because `api_py` hit `snap.file_index` at `:73` and `nonexistent.py` hit the swallowed `AttributeError`).
   - **Fix:** Call `self._engine.allowed_roots()` and narrow the `except` clause so programming errors surface in tests.

5. **[HIGH] Wrong kwarg `app_scope=` silently disables SQLite `hooks` queries** — `python/frappe_engine/diagnostics/engine_lookup.py:248-256`
   - `FrappeEngine._open_cache` (`bench_graph.py:1233`) attaches `self.query_service = SemanticQueryService(...)`, whose `get_hooks` (`queries.py:666-672`) expects `app_order=`, not `app_scope=`. Every call throws `TypeError`, swallowed by `except Exception: pass` (`:255-256`). *(Note: SQLite `hooks` remains empty until #2 is fixed too.)*
   - **Fix:** Pass `app_order=app_scope` (or standardize kwarg across ports — see Task 10c.4 hazard) and narrow exception handling.

6. **[HIGH] `MergedHooks` fallback fails to unwrap `OverrideChain.entries`** — `python/frappe_engine/diagnostics/engine_lookup.py:285-307`
   - `models.py:581-582` and `hooks_evaluator.py:946-963` populate `override_doctype_class` and `override_whitelisted_methods` as `dict[str, OverrideChain]` (fields: `['key', 'entries']`), not `list[HookEntry]`. Lines `290-291` wrap `OverrideChain` in a 1-tuple, yielding empty `.target`/`.file_path`/`.app_name` and dropping entries on `app_scope` filtering.
   - **Fix:** Unwrap `chain.entries` cleanly.

7. **[HIGH] `_extract_workspace_artifacts` always returns empty `reports` & `client_scripts`** — `python/frappe_lsp/live_handlers.py:64-76`
   - `ReportInfo` (`models.py:137-146`) has no `ref_doctype` field (`:68-69` also has a redundant boolean check). **Root cause extends to ingestion:** `_parse_report_json` (`bench_graph.py:929-953`) drops `ref_doctype` completely (even though `bench_graph.py:614` reads `payload.get("ref_doctype")`).
   - `WorkspaceState` (`models.py:246`) stores `merged_hooks`, not `hooks` (`:71` is always `None`), and `merged_hooks.doctype_js` maps to `list[HookEntry]` (`hooks_evaluator.py:966-986`), so `:77` `str(v)` would stringify `HookEntry(...)` instead of `v.target`.
   - **Fix:** Carry `ref_doctype` in `ReportInfo` + `_parse_report_json` (or read raw JSON/SQLite), and read `snap.merged_hooks.doctype_js` `entry.target` values.

### TDD Acceptance
- Unit tests asserting `lsp_server.LSP_SERVER` preserves `"FR-SEC-001"` and `"demo.local"` AND defaults omitted `"params"` to `None`.
- Unit tests confirming `hooks`, `customizations`, and `patches` populate SQLite on disk AND remain present when overlaid via `set_buffer`.
- Unit tests verifying `EngineLookupAdapter.file_exists`, `get_hooks` (SQLite path + `OverrideChain` fallback), and `live_handlers._extract_workspace_artifacts` return real non-empty results.

---

## Task 10c.2 — High-Severity TypeScript Security & Correctness Fixes

1. **Git URL userinfo credentials leaked in `EffectGateway` modal & output ring** — `typescript/src/commands/effects.ts:124-128,366-376`, `registerBenchFeature.ts:1215-1222`
   - `registerBenchFeature.ts` sanitizes label/summary via `sanitizeRemoteUrlForDisplay`, but passes raw `repoUrl` in `validated.argv`.
   - **Verified empirically:** `redactSecrets()` leaves `https://user:ghp_secret123@github.com/org/repo.git`, `access_token=...`, `private_key=...`, `secret=...`, and `passwd=...` unredacted (only `password=` matched).
   - **Fix:** Add URL userinfo redaction + missing KV/JSON secret keys (`token`, `secret`, `access_token`, `private_key`, `passwd`) to `redactSecrets`.

2. **URL validation bypass in `VERIFIED_METHOD_URL_RE`** — `typescript/src/views/site_workbench_core.ts:31-32,106-108,156` (also `live_site.py:24`, `site_workbench.ts:46`, `frappeExplorerCore.ts:238`, `registerInspectorFeature.ts:63-80,643-656`)
   - **Verified empirically:** `[^/\s]+` matches `?`, `#`, `\`, and `@`:
     - `http://localhost:8000?x=/api/method/frappe.ping` → `pathname='/'`
     - `http://localhost:8000#/api/method/frappe.ping` → `pathname='/'`
     - `http://localhost:8000\api\resource\User/api/method/frappe.ping` → `pathname='/api/resource/User/api/method/frappe.ping'`
     - `http://user:pass@localhost:8000/api/method/frappe.ping` → `username='user'`
   - `new URL()` (`:156`) has zero post-parse checks on `pathname`, `search`, `hash`, `username`, or `password`. Same bypass confirmed in `live_site.py:24` `_ORIGIN_RE`, unanchored `^https?:\/\/[^/\s]+` in `site_workbench.ts:46`/`frappeExplorerCore.ts:238`, and `isApprovedDeskOrigin` (`registerInspectorFeature.ts:63-80`).
   - **Fix:** Parse with `new URL(...)`, forbid `username`/`password`, allow only `http:`/`https:`, verify exact `parsed.pathname === '/api/method/' + dottedEndpoint`, reject `?`/`#`/`\` in origin/path, and compare normalized `.origin`.

3. **Missing Workspace Trust checks on `runPeek` / `runCompare`** — `typescript/src/views/site_workbench.ts:153-236`
   - Unlike `sendEndpoint` (`:293`), `runPeek` and `runCompare` skip `vscode.workspace.isTrusted` and pass `execute: true, userConfirmed: true` (`:192-193,231-232`).
   - `live_handlers.py:121,218` set `effective_allow = bool(allow_bench_execution or user_confirmed)`, and `bench_bridge.py:209,290` spawns `<bench>/env/bin/python` importing workspace apps.
   - **Fix:** Guard both with `if (!vscode.workspace.isTrusted)` (and re-check after modal).

4. **Stale-generation race & tab-switch abort in `SiteWorkbenchPanel`** — `typescript/src/views/site_workbench.ts:136,141,158-235,258-275,301-365`
   - `gen = session.nextGeneration()` executes *before* confirmation modals without re-checking `session.currentGeneration === gen`, `session.isDisposed`, or `vscode.workspace.isTrusted` afterward (`sendEndpoint` still consumes the ticket at `:334` and fires HTTP at `:358`). `prepareEndpoint` (`:258-275`) also stores a ticket even if `gen` changed before `postProjection`.
   - Clicking `switchMode` (`:141`) calls `nextGeneration()` → `cancelInFlightReads()` (`webview_session.ts:266-270`), aborting an in-flight confirmed HTTP POST.
   - **Fix:** Re-check `gen`/`isDisposed`/active site/trust after modal; keep confirmed HTTP request cancellation separate from tab-switch generation.

5. **Pre-aborted `AbortSignal` ignored in `EffectGateway.executeFinite`** — `typescript/src/commands/effects.ts:321-418`
   - `signal?.addEventListener('abort', onExternalAbort, { once: true })` (`:404-406`) never fires for an already-aborted signal.
   - **Fix:** Check `if (signal?.aborted)` on entry AND after `await this.hooks.confirmTier2(...)` before spawning subprocesses.

6. **Uncaught `EPIPE` on `child.stdin` in Notebook runner** — `typescript/src/notebook/frappeNotebook.ts:91-133`
   - Attach `child.stdin?.on('error', ...)` before `child.stdin?.end(source, 'utf8')` (`:132`) so early exit (or `SIGTERM` at `:116-117`) cannot crash the Extension Host.

7. **Parameterized test subset silently widens to full module** — `typescript/src/testing/frappeTestCore.ts:202`, `frappeTestController.ts:215,258-265,387-388,411-419`
   - Compares selected **case** count (`items.length`) against total **method** count (`totalInModule`). Selecting 2 cases of 1 parameterized method in a 2-method module yields `2 >= 2` → drops `--test` and runs the entire module. *(Also, `PlannedTestItem` lacks case identity, so even 1 selected case runs all cases of that method.)*
   - **Fix:** Track unique selected methods and case identity separately so partial case selection never widens.

8. **Blocking `spawnSync` without Workspace Trust check in `debugFrappe`** — `typescript/src/features/registerInspectorFeature.ts:118-225` (`:204`), `debug_commands.ts:51`
   - Executes `cp.spawnSync` (up to 5s sync) on workspace-controllable `frappe-vscode.interpreter` (`scope: "resource"`) with no `vscode.workspace.isTrusted` guard.
   - **Fix:** Check `vscode.workspace.isTrusted` before probing and switch `probeDebugpyImportable` to async `execFile` (with timeout).

9. **Hardcoded `hostId: 'local'` in diagnostic `install-app`** — `typescript/src/diagnostics/actions.ts:156`
   - Only caller hardcoding `'local'` (all others use `vscode.env.remoteName || 'local'`), bypassing `EffectGateway.mutatingBenchLocks` and `activeFiniteCountByHost` (`effects.ts:268-272`) on Remote-SSH / WSL / DevContainer.
   - **Fix:** Replace with `vscode.env.remoteName || 'local'`.

---

## Task 10c.3 — Retired `frappe_apps` & Cross-Layer LSP Contract Fixes

1. **4 stale `frappe_apps` references** — `typescript/src/tree_view_helper.ts:130,169,256,413`
   - Replace `'frappe_apps.focus'` → `'frappe_explorer.focus'` and `viewId: 'frappe_apps'` → `'frappe_explorer'`.
   - Remove dead `getDataFromServer()` (`:314`, zero callers) and unused `legacy_apps_getter` in `bench_handlers.py:58` / `get_data.py:168,181-182` (only test caller: `test_server.py:188`).
   - Expand `typescript/test/host/inspector.test.ts:88` to assert zero `frappe_apps` references across ALL `typescript/src/`.

2. **`frappe/configureEditor` sent as notification instead of request** — `typescript/src/extension.ts:252-273` ↔ `python/frappe_lsp/bench_handlers.py:149-176`
   - Switch to `sendRequest('frappe/configureEditor', { ...readEditorContext(site), revision })`, handle/log the `ack`, reject `bool` in `bench_handlers.py:165` (`isinstance(revision, int) and not isinstance(revision, bool)`), and enforce monotonic revision ordering in `DiagnosticsController.update_host_config` (`diagnostics.py:188-230`).

3. **`validateMcpReadyPayload` strips `benchRoot`, `apps`, `version`** — `typescript/src/common/protocol.ts:48-55,126-151` (called at `extension.ts:552`)
   - Preserve `benchRoot`, `apps`, and `version` emitted by `lsp_server.py:1986-1999` (consumed in `typescript/src/mcp/mcpProvider.ts:50,61`).

4. **`validatePagedResponse` reads `raw.total` instead of `counts.total`** *(low impact: zero production callers)* — `typescript/src/common/protocol.ts:65-73`
   - Align with `PaginatedDataCursorStore.paginate` (`counts: { total, returned, remaining }`, `get_data.py:120-130`) and update `sessionCore.test.ts:181,193,208` (which currently uses `'frappe/getData'` instead of `'frappe/get_data'`).

5. **`frappe/doctypeInspector` payload completeness** — `python/frappe_vscode/codelens_service.py:110-192`
   - Populate `extend_doctype_class`, `workflow`, and `incoming` relationship graph edges (rendered in `doctype_inspector_html.ts:35-36,53,111-122,192,204,257-258`).
   - **Root cause note:** `MergedHooks` (`models.py:577-593`) does not track `extend_doctype_class` or `workflow` yet — add them to `MergedHooks` / `hooks_evaluator.py` first.

6. **`TreeViewHelper.getPaginatedData` parameter type** — `typescript/src/tree_view_helper.ts:297-302`
   - Add optional `category?: string` to match callers (`frappeExplorer.ts:127-132`, `registerEditorFeature.ts:442-445`) and Python (`get_data.py:188,352`).

---

## Task 10c.4 — Medium Python Diagnostics, Fix, Bridge & Concurrency Fixes

- **`prospective.py:126-248` *(fix hazard noted)*:**
  - `EngineLookupAdapter` (`engine_lookup.py:97,127`) expects **`app_scope=`**, while `SemanticQueryService` (`queries.py:197,271`) expects **`app_order=`** — **do NOT pass `app_order=` unconditionally** until both lookup ports standardize on one kwarg name!
  - Remove the `except TypeError:` retry that silently drops app scoping (`:232-235,247-250`).
  - Shadow `hooks` and Python `symbols` in `_CandidateOverlayLookup`.
- **`code_actions.py:167-174,243-250`:** stop using `zip(state.result.findings, state.lsp_diagnostics)` (misaligns when `diagnostics.py:945-947` skips findings on `SourceMapError`); include `subject_span` in match key.
- **`get_data.py:359,368-370,374,416-420`:** reset `search_engine = "metadata"` when falling back from empty/errored FTS5; deduplicate field hits on `(kind, owner_doctype, name)` instead of `(kind, name)`; note `search_fts` virtual table (`sqlite_store.py:369-377`) has **no `line` column**, so returning actual `line` requires a schema/index update or secondary lookup.
- **`diagnostics.py:341-347,679-706`:** never overwrite a known numeric `version` with `None`; validate nested cache JSON dict keys and list/tuple lengths/types before indexing.
- **`security_and_tx.py:161,182-187,271-272` & `local_code.py:160,165,286`:**
  - Fix `_plan_use_test_whitelist` to delete through closing `)` on multi-line `@frappe.whitelist(...)` decorators (ignore parens inside strings/comments).
  - Replace naive `text.find(")")` with balanced paren/string/comment scanning in `_plan_restrict_http_methods` (also allow optional whitespace before `(`) and `_plan_use_includes`.
  - Fix `in_list` regex (verified: splits `in_list(['a', 'b'], val)` into `("['a'", "'b'], val")`); sanitize newlines before interpolating into single-line `# FIXME:` comments in `local_code.py:286`.
- **`live_site.py:24,135` & `live_handlers.py:139-140,182-187,221-222,284-285`:** tighten `_ORIGIN_RE` (forbid `userinfo@`, `?`, `#`, `\`); normalize Property Setter scalar types & falsy/null handling; remove bare `except Exception: return []` in `_resolve_whitelisted_override` (`:284-285`); catch `subprocess.TimeoutExpired` from `BenchBridge` (`timeout=30` at `bench_bridge.py:223,307`).
- **`bench_bridge.py:244,246-255,286-288,322`:** remove arbitrary `{` line fallback when `_JSON_SENTINEL` is missing; raise `BenchBridgeValidationError` when all requested peek fields are invalid instead of falling back to `["name", "modified"]`; check `isinstance(parsed, dict)` at both `:244` and `:322`.
- **`lsp_server.py:478-484`:** guard `_DIAG_TIMERS.pop` / `_DIAG_TASKS.pop` inside `_clear_problems` with `_DIAG_LOCK`.
- **Low Python polish:**
  - `bench_handlers.py:119-126` (don't propagate prior failed `PARSER_TASK` during forced reindex).
  - `editor_handlers.py:57,225` (guard `int(payload.get("line") or 1)` at `:225` and bound `placeholderMismatches` when `query` is non-empty).
  - `bench_graph.py:770-787,836-847` (single transaction in `apply_delta`).
  - `template_context.py:272-279` (authorize before `os.path.isfile`).
  - `mcp_stdio.py:52` (pure text-stream fallback `readline(max_bytes + 1)` caps by *chars*, up to 4× bytes for UTF-8; byte check at `:65` is already accurate).
  - `rules/correctness.py:425,446-455` (clear reassigned cached vars; drop unused `scope_stack`).
  - `rules/api.py:73,84,108,130` (handle root `hooks.py` and use AST key span instead of `text.find`).
  - Convert all **7** remaining raw string `frozenset`s in `rules/` to `StrEnum`: `ux.py:38`, `correctness.py:38`, `doctype.py:66`, `performance.py:25`, `hooks.py:69`, `hooks.py:82`, and `_helpers.py:247`.

---

## Task 10c.5 — Medium TypeScript Lifecycle, Redaction, Restore & Race Fixes

- **`bench_dashboard.ts:41-91,132-133`:** register inside `try/catch` (dispose leaked panel on 8-view cap), use `handleBoundedMessage`, catch `handleAction`/`refresh` rejections, drop dead `postProjection` call (no `message` listener in `bench_dashboard_html.ts:292-339`).
- **`site_workbench_core.ts:181,241-242,473` & `site_workbench.ts:156-157`:** wrap `transport.request` in `try/catch`; parse JSON top-level keys (`exc`/`exc_type`) instead of substring match for `businessOk` (also `live_site.py:251`); mutate `peekStart` only after confirmation; `Math.trunc` `limit`/`start` (Python already casts `int(...)`, so floats only affect modal display text).
- **Missing `try/catch` / `isRunning()` guards:**
  - `site_workbench.ts:107,186,228,258,358` (missing `try/catch` on all 5; `isRunning()` already checked pre-modal at `:145`, re-check post-modal at `:186,228`).
  - `doctype_graph_webview.ts:103` (missing outer `try/catch`; `tree_view_helper.ts:382-391` already guards `getDocTypeGraph`).
  - `registerInspectorFeature.ts:301,360,419`, `registerEditorFeature.ts:235,307,344,395,428`, `scaffold_commands.ts:102,189,257`, `extension.ts:631-632,695`.
- **`log_streamer.ts:195,226,265,278-292` & `log_streamer_core.ts:75-111,126-128,322-333` & `effects.ts:160,414-416`:**
  - Attach `watcher.on('error', ...)` (`:288`).
  - Call `cleanup()` in `open()` catch so an errored terminal doesn't hold a stream slot while open (`onDidCloseTerminal` at `:308` frees it on close).
  - Re-check `isAllowedBenchLogFile` on `open()`/`readChunk()` (TOCTOU symlink swap).
  - **Verified empirically:** redact JSON `"cookie"` / `"Set-Cookie"` in `log_streamer_core.ts:126-128`.
  - Buffer trailing partial line across 64 KiB chunk boundaries before redacting (also `effects.ts:160,414-416`).
  - Avoid same-ms `Date.now()` stream key collision (`log_streamer.ts:195`).
  - Restrict `mapTracebackPathToLocal` containment (`openFileAtLine` already blocks unauthorized opens on click, so current impact is bogus links).
- **`registerBenchFeature.ts:928,967-972`:** verify `publicFilesPath` and `privateFilesPath` (existence, non-empty, containment, SHA-256) in addition to `dbPath` *(note: `backup_commands.ts:79` filters symlinks at listing time; remaining gap is TOCTOU + integrity)*.
- **`extension.ts:137-165,465-477,531-544,613-617`:** push restored `storedSite` to LSP via `configureEditor` when `frappe/benchDetected` fires; clear `testController`/`logStreamer` context in `stopCurrentClient()`; clear session refs on `restartServer` failure.
- **`registerBenchFeature.ts:576`:** normalize `path.resolve(benchRoot)` when matching `startProcessGroup` records (`effects.ts:513`) for Stop/Restart.
- **`app_commands.ts:71-92`:** reject leading `-` and `ext::` / `file://` / unsafe schemes in `repoUrl`.
- **`frappeNotebook.ts:65-78,109-115,181-265,229-244` & `frappeTestController.ts:117-121,142-187,295-362,434-454` & `effects.ts:594,660-674`:**
  - Re-check active site/bench/trust post-confirmation in Notebook (in Tests, `effects.ts:323` already re-checks trust; only site/bench drift is unchecked).
  - Restrict `resolveBenchPython` to `<bench>/env/` (trust-gated; currently accepts arbitrary `configuredInterpreter` despite docstring).
  - Add `SIGKILL` escalation after `SIGTERM` timeout in Notebook and `effects.ts:594,660-674`.
  - Abort remaining queued notebook cells when cell 1 is cancelled.
  - Add concurrency guard to `discoverAllTests()`; call `probeDebugpyImportable` in `debugTests()`.
  - Migrate discovery off 500-file `findFiles` cap (currently warns on truncation at `:182-186`) and stop silently skipping `frappe`/`erpnext`/`hrms` when custom apps exist (`:147-148`), or disclose it explicitly.
- **`doctype_graph_webview.ts:63-155,428-466`:** add generation guard before `await getDocTypeGraph(doctype)` in `show()` and align `partialBanner` with Graph SVG's 18-node cap (`:465-466`; List view caps at 100).
- **Path containment & prototype safety:** validate `appName`/`isAuthorizedWorkspacePath` in `diagnostics/actions.ts:134-138,152-162`, `registerInspectorFeature.ts:232-234`, `registerEditorFeature.ts:94-116` (+ `scaffold_plans.py`), and site helpers (`site_commands.ts:183`, `app_commands.ts:220`, `backup_commands.ts:65,131,187`); block `__proto__`/`constructor`/`prototype` in `applyPolicyChangeAction` (`diagnostics/actions.ts:33-112`).
- **Low TS polish:** use `resolveBenchExecutable(benchRoot)` in `actions.ts:160`/`registerInspectorFeature.ts:573`; read `webserver_port` from `common_site_config.json` instead of hardcoding `8000` (`registerBenchFeature.ts:325,649,679,683`, `debug_commands.ts:129`, `bench_dashboard_html.ts:103`); abort on InputBox `=== undefined` cancel (`scaffold_commands.ts:250-253`, `registerEditorFeature.ts:331-334`, `registerInspectorFeature.ts:165-169`); add `seenCursors` guard in `loadAllPaginatedItems` (`frappeExplorerCore.ts:292-311`, currently bounded by `maxPages = 32`); reset stale state in `tree_view_helper.ts:174-205,233-242` (and drop dead `getDataFromServer` at `:315`); fix `registerWorkbenchFeature.ts:61-103` (`ExplorerTreeNode` uses `doctypeName`, not `doctype`/`entityName`, and endpoint nodes lack `endpoint`/`method`/`entityName`); remove `hideFromUser: true` on interactive `benchConsole` (`registerBenchFeature.ts:84`).

---

## Task 10c.6 — CI, Packaging & Test Integrity

1. **`build/verify_package.py:35-120`:** Add a `--require-verified` (release-mode) flag rejecting `status == "unverified"` / empty `files: []`, and verify `verify_vsix()` confirms all manifest-listed `.so`/`.pyd` files exist inside the VSIX with matching SHA-256.
2. **`.github/workflows/ci.yml:16,84-88` & `.github/workflows/release.yml:18,158-207,248`:**
   - Expand test matrix to include Python `3.12` and `3.13` (not only `3.11` & `3.14`).
   - Add per-entry `.so`/`.pyd` checks in `release.yml`'s `vsce ls` check (and note cross-compiled non-Linux cells stay unprobed until tested on native OS runners).
   - Align `actions/download-artifact@v5` (`release.yml:248`) with `actions/upload-artifact@v7` (`release.yml:207`).
3. **`typescript/test/e2e/suite/extension.e2e.test.ts:183,203`:** Fix misleading `FR-PT-001` comment/assertion — verified via `RuleRegistry` that `FR-PT-001` = *"Invalid registered patch"*, `FR-PT-002` = *"Duplicate patch registration in patches.txt"*. Assert both `FR-PT-001` and `FR-PT-002`. Also note `runTest.ts` tests the dev directory with `--disable-workspace-trust`, so add an isolated-VSIX install + untrusted-workspace check when releasing.
4. **`python/tests/test_step1_e2e_integration.py:98` & `test_plan_10b_hardening.py:320`:**
   - `test_step1_e2e_integration.py:98`: replace `"disabledAppsBySite": {}` with `"disabledBySite": []` (list of `{"site": str, "apps": list[str]}` matching `bench_handlers.py:22` and `extension.ts:264`).
   - `test_plan_10b_hardening.py:320`: change `"disabledBySite": {"demo.local": ["erpnext"]}` (wrong dict shape) to `[{"site": "demo.local", "apps": ["erpnext"]}]`.
5. **Dev environment note:** Run `npm ci` after pulling `eae75db` so `@types/mocha` is present for `tsconfig.e2e.json` (`npm run typecheck`), and ensure pinned `tree-sitter==0.25.2 tree-sitter-javascript==0.25.0` are installed so all 357+ Python tests pass.

---

## Task 10c.7 — Documentation, `verify_docs.py` & `package.json` Parity

- [ ] **Update all 9 stale `97 / 92 / 9 / 58 / 741` count sites** to live `RuleRegistry` ground truth (**86 rules, 99 branches = 5 mandatory `FR-SYS-001` + 94 ordinary, 50 unique `upstream_selectors` / 50 assignments, 757 allocations**):
  - `CHANGELOG.md:10` (also note unverified GUI/OS-ABI cells to match `TRACKER.md:24`)
  - `implementation-plans/IMPLEMENTATION-PLAN.md:9`
  - `developer-docs/registry-maintenance.md:41`
  - `developer-docs/ai.md:257`
  - `developer-docs/ci-validation.md:198`
  - `developer-docs/diagnostics/configuration.md:303`
  - `developer-docs/diagnostics/testing.md:28,86,126,349`
  - `developer-docs/diagnostics/validation.md:95`
  - `developer-docs/diagnostics/quick-actions.md:1003`
- [ ] **Fix broken link** `.devcontainer/README.md:25`: `../docs/dev.md` → `../developer-docs/dev.md`.
- [ ] **`developer-docs/protocols.md`:** Document all 7 server→client `frappe/*` notifications (`parser_progress`, `metadata_ready`, `parser_initialized`, `benchDetected`, `mcpReady`, `mcpLog`, `editorContextChanged`).
- [ ] **`developer-docs/diagnostics/quick-actions.md:1131,1140`:** Align Fix All preview wording with `planner.py:137-172` & `actions.ts:227` (direct apply when `PROVEN`; preview when `INCONCLUSIVE`/`EXCEEDS_BOUNDS`/`TIMED_OUT`).
- [ ] **`developer-docs/source-index.md:303-318`:** List the other 13 secondary SQLite indexes from `sqlite_store.py:399-412`.
- [ ] **`package.json:384,388`:** Add `"category": "Frappe"` and remove `"Frappe: "` prefix from `configureWorkspaceLspApps` / `configureSiteLspApps` titles (matching the other 48 commands).
- [ ] **`build/verify_docs.py`:** Include `.devcontainer/README.md` in `collect_markdown_files()`, check `.notify("frappe/...")` notifications, assert `99`/`50` counts globally (incl. `CHANGELOG.md` and `IMPLEMENTATION-PLAN.md`), broaden stale regex to catch `97`/`92`/`9`/`58`/`741`, and validate `menus`/duplicate command IDs/`when` clauses.

---

## Plan 10c Exit Gate (Required Before Tagging `v0.1.0`)

```bash
npm ci
npm run lint && npm run typecheck && npm run format-check && npm test && npm run package
xvfb-run -a npm run test:e2e
python -m compileall -q python
python build/verify_package.py
python build/verify_docs.py
python -m pytest -q python/tests
python -m unittest discover -s python/tests -p "test_*.py"
```

- [ ] Live `lsp_server.LSP_SERVER` preserves `"FR-SEC-001"` / `"demo.local"` and defaults omitted `"params"` to `None`.
- [ ] Zero `frappe_apps` references anywhere in `typescript/src/`.
- [ ] All Tasks `10c.1`–`10c.7` have regression tests written test-first and passing with 0 failures (with `tree-sitter==0.25.2` + `tree-sitter-javascript==0.25.0` installed).
- [ ] Zero silent `except Exception:` masks hiding `AttributeError`/`TypeError` in `engine_lookup.py` or `live_handlers.py`.
- [ ] Non-probed OS/ABI cells remain honestly documented in release notes.

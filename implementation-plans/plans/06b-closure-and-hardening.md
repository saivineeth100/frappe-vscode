# Plan 06b — Plans 01–06 Closure, Runtime Wiring & Hardening Gate

**Prerequisite:** Plan 06 (`feat/plan-06-diagnostics-integration`) · **Blocks:** Plan 07 (`S01`–`S03`), Plan 08, Plan 09, Plan 10 · **Components:** `C03`, `C04`, `C05`, `C06`, `C07`, `C08`, `C09`, `C10`, `C11`, `C14`, `C17`, `C27`, `C29` · **SLAs:** `SLA-1`–`SLA-8` · **Follows:** [AGENTS.md](../AGENTS.md), [shared-engineering.md](../contracts/shared-engineering.md)

This document captures **every missed, incomplete, buggy, or drifted item from Plans 01–06** identified during the post-Plan-06 audit. Complete every task below (strict **Red → Green → Refactor** TDD) **before** starting [Plan 07](07-bench-and-site.md), because Plans 07–09 assume SQLite v7 + FTS5, `SemanticQueryService`, `LspDiagnosticsController` store wiring, and `F086` cache commands are live and healthy.

> **Out of scope here (intentionally owned by Plans 07–10):**
> - Thinning `typescript/src/extension.ts` into domain registrars → **Plan 07, Task 07.1 (`S01`)**
> - Routing `install-app` / host commands through central `C16` `EffectGateway` → **Plan 07, Task 07.2 (`S02`)**
> - Switching legacy webviews (`apps_webview.ts`, `doctype_graph_webview.ts`) to `retainContextWhenHidden: false` → **Plan 07, Task 07.3 (`S03`)** & **Plan 09 (`09-A.1`, `09-A.2`)**
> - Full `F021` editor completion integration (registry half already done) → **Plan 08, Task 08.1**
> - Implementing the 10 planned commands & `frappe_explorer` view listed in `docs/reference.md` → **Plans 07–09**
> - Retiring legacy `dataType == "app"` branch in `frappe/get_data` once Explorer migrates → **Plan 09, Task 09-A.1** (or optionally in Task 06b.1 if no callers remain)
> - Staging real cross-platform native `tree-sitter` wheels & isolated installed-VSIX tests → **Plan 10, Task 10.2** *(the **path-layout mismatch** between `package_native.py` and `native_bundle.py` IS fixed here in Task 06b.2)*

---

## Summary Matrix

| Task | Severity | Originating Plan(s) | Scope |
|---|---|---|---|
| **06b.1** | Critical | 03-B.2, 06.1, 06.3 | Wire SQLite v7 + FTS5 & `SemanticQueryService` into engine/LSP; retire v6 mirrors & `_DISK_DIAGNOSTICS`; fix `F086` crash; thin `lsp_server.py` |
| **06b.2** | Critical | 02.1, 06.5 | Fix native wheel path mismatch, parse timeout guard, zip prefix check, CI test discovery (34 skipped tests), `test_diag_perf.py`, and `ci.yml` gaps |
| **06b.3** | High | 01.5, 03-B.1, 06.2, 06.4 | Close security & bounded-read bypasses in `discovery.py`, `validate_ci.py`, `mcp_stdio.py`; align `policy.py` size limit |
| **06b.4** | Medium | 05.1, 05.2, 05.3 | Fix `prospective.py` overlay shadowing & dependent regressions, `planner.py` non-proven handling, and `cross_file.py`/`security_and_tx.py`/`edits.py` bugs |
| **06b.5** | Medium | 01–04 | Fix `C06`/`C09` boundary leaks, `settings.ts` silent coercion, `SqliteDependencyStore` partitions, LRU eviction, lone-CR suppressions, span docstrings & `StrEnum` |
| **06b.6** | High | 04 | Add missing `python/tests/diagnostics/fixtures/<category>.json` for all 13 rule categories |
| **06b.7** | High | 02–06 Parity Gate | Reconcile overdue drift in `docs/`, `developer-docs/`, `CHANGELOG.md`, and `TRACKER.md` |

---

## Task 06b.1 — Wire SQLite v7 + FTS5, Retire Legacy v6 Mirrors & Fix `F086` Runtime Bugs

**Severity:** Critical · **Missed from:** Plan 03-B.2, Plan 06.1, Plan 06.3 · **Components:** `C03`, `C04`, `C05`, `C07`, `C11`

### Current Defects
1. `python/frappe_engine/bench_graph.py` (3,475 lines) still uses `CACHE_SCHEMA_VERSION = 6` (`python/frappe_engine/models.py:19`), imports `sqlite3` directly (lines 11, 33, 534–561), and only creates `meta` + `files`.
2. Legacy full-workspace resident mirrors remain active:
   - `BenchSnapshot`: `models.py:226`, `bench_graph.py:36,68,879-886,930-963,1529-1627,2075-2492`, `frappe_parser.py:13,69,212`, `lsp_server.py:57,133,203`.
   - `SnapshotMap`: `index.py:13,102`, `bench_graph.py:28,2267-2278`, `hook_index.py:7,74-87`, `schema_index.py:10,95-103`.
   - `TextIndex` & `NameIndex`: `index.py:58,98`, `models.py:13,262-267` (also forces `C04` `models.py` to import `index.py`), `bench_graph.py:28,2059,2344-2357`.
   - `_DISK_DIAGNOSTICS` / `_DIAGNOSTIC_DEPENDENTS`: `python/lsp_server.py:128-129,1925-1926,2151`.
3. `SqliteStore`, `DiagnosticCacheStore`, `SemanticQueryService`, and `DIAGNOSTICS_CONTROLLER.set_stores(...)` (`python/frappe_lsp/diagnostics.py:164-172`) are never wired in `python/lsp_server.py` or `bench_graph.py`.
4. **Runtime failures caused by (1)–(3):**
   - `frappe/clearDiagnosticCache` (`python/lsp_server.py:1920-1930`) always sees `_sqlite_store = None` and returns `{"ok": True, "clearedSlots": 0}` after clearing the dead `_DISK_DIAGNOSTICS` dict.
   - `frappe/indexStatistics` (`python/lsp_server.py:1933-1941`) calls `collect_index_statistics(None, engine=FRAPPE_PARSER.engine)`, hitting `python/frappe_lsp/cache_commands.py:76-78` (`snap.modules.values()`), which crashes with `AttributeError: 'BenchSnapshot' object has no attribute 'modules'` (`BenchSnapshot` defines `python_modules`).
5. `python/frappe_lsp/cache_commands.py:12-29` duplicates `DiagnosticCacheStore.clear_all_slots()` (`python/frappe_engine/storage/cache_store.py:182-198`).
6. `python/lsp_server.py` is 2,299 lines instead of a thin composition root (`AGENTS.md` SRP; Plan 07 only refactors `extension.ts`).

### Required Changes
- **Cut over engine storage to `storage/` + `queries.py`:**
  - Instantiate `SqliteStore` (v7 + FTS5), `SqliteDependencyStore`, `DiagnosticCacheStore`, and `SemanticQueryService` inside the bench/engine session lifecycle.
  - Wire `DIAGNOSTICS_CONTROLLER.set_stores(sqlite_store=..., cache_store=...)` during server init (`_run_parser_init` / session startup) and pass live overlay updates into `SemanticQueryService`.
  - Migrate `bench_graph.py`, `index.py`, `schema_index.py`, `schema_merger.py`, `hook_index.py`, and `dep_inspector.py` to delegate to `storage/` and `queries.py`.
  - Remove `CACHE_SCHEMA_VERSION = 6` (`models.py:19`), the `index.py` import in `models.py:13`, and retire `BenchSnapshot`, `SnapshotMap`, `TextIndex`, `NameIndex`, `_DISK_DIAGNOSTICS`, and `_DIAGNOSTIC_DEPENDENTS`. *(If any Plan 08/09 editor projection still needs a lightweight metadata struct, keep it strictly paged/scoped via `queries.py` — no full-workspace mirrors.)*
- **Fix `F086` cache commands:**
  - Replace duplicated SQL in `frappe_lsp/cache_commands.py:12-29` with `DiagnosticCacheStore.clear_all_slots()`.
  - Ensure `frappe/clearDiagnosticCache` clears persisted SQLite diagnostic slots and returns the real `clearedSlots` count while leaving semantic index tables intact.
  - Fix `collect_index_statistics()` to read from `SqliteStore` directly (and remove the broken `snap.modules` fallback — or if a no-store state is possible before init completes, return explicit `coverage: "unavailable"` with zero crash).
- **Thin `python/lsp_server.py`:**
  - Extract cohesive LSP handler registration modules under `python/frappe_lsp/` (e.g., diagnostics/actions, cache/maintenance, editor projections, MCP lifecycle) so `lsp_server.py` stays a thin composition root ready for Plans 08–09.
- **Check `frappe/get_data` legacy branch (`python/lsp_server.py:1743-1746`):**
  - Remove `dataType == "app"` if unused, or explicitly document it as temporary until Plan `09-A.1` replaces `apps_webview.ts`.

### TDD Cycle & Acceptance Criteria
1. **Red:** Add integration tests in `python/tests/test_cache_commands.py` and `python/tests/test_lsp_diagnostics.py` verifying:
   - `DIAGNOSTICS_CONTROLLER` receives non-null `sqlite_store` and `cache_store` after init and persists eligible disk diagnostic slots into SQLite v7.
   - `frappe/clearDiagnosticCache` returns `clearedSlots > 0` after persisting a slot and leaves `doctypes`/`symbols` intact.
   - `frappe/indexStatistics` succeeds both before and after init (no `AttributeError`) and reports accurate `fileCount`, `docTypeCount`, `symbolCount`, `diagnosticSlots`, `diagnosticBytes`, `dbSizeBytes`, `coverage`, and `parsers`.
   - Zero imports/references to `CACHE_SCHEMA_VERSION`, `TextIndex`, `NameIndex`, `SnapshotMap`, or `_DISK_DIAGNOSTICS`.
2. **Green & Refactor:** Implement the cutover and verify `.frappe-bench` cold/warm indexing telemetry (elapsed time, RSS, DB+WAL+SHM size, file/entity counts, 0 errors).

---

## Task 06b.2 — Native Wheel Path Alignment, Packaging Guard & CI Test Discovery

**Severity:** Critical · **Missed from:** Plan 02.1, Plan 06.5 · **Components:** `C06`, CI/Packaging

### Current Defects
1. **Native wheel path mismatch (blocks bundled JS parsing):**
   - `python/lsp_common/native_bundle.py:53-62` searches `bundled/native/<sys.platform>-<machine>-pyXY` (e.g., `bundled/native/linux-x86_64-py312`) and `bundled/native/`.
   - `build/package_native.py:103,126` and `bundled/native/manifest.json:16,27,38,49,61` stage into `bundled/native/<target>/<cp>` (e.g., `bundled/native/linux-x64/cp312`) and `bundled/native/<target>/grammar`.
   - Result: staged wheels under the manifest layout are never discovered by `load_js_parser()`.
2. **Post-hoc timeout check in `native_bundle.py:40-47`:**
   - `parse_bytes()` checks elapsed time *after* `parser.parse(source_bytes)` returns synchronously; a pathological file blocks the worker thread until parsing completes.
3. **Zip path-traversal prefix bug in `build/package_native.py:68`:**
   - Uses `if not str(target).startswith(str(dest_resolved)):` (matches `/tmp/dest_evil` for `/tmp/dest`).
4. **Silent SHA-256 skip in `build/verify_package.py:77`:**
   - `if expected_sha and actual_sha != expected_sha:` silently passes if a manifest entry has an empty/missing `sha256`.
5. **CI silently skips 34 Python tests (`.github/workflows/ci.yml:68`):**
   - `python -m unittest discover -s python/tests -p "test_*.py" -v` only discovers **203** tests vs. **237** in `pytest` because `python/tests/diagnostics/rules/` and `python/tests/storage/` have no `__init__.py`.
6. **Standalone import error in `python/tests/diagnostics/test_diag_perf.py:14`:**
   - Lacks `sys.path` setup (or `conftest.py` / `PYTHONPATH=python`), causing `ModuleNotFoundError: No module named 'frappe_engine'` under `unittest discover`.
7. **CI workflow gaps (`.github/workflows/ci.yml:58-75`):**
   - Installs `tree-sitter` globally rather than exercising `bundled/native/` staging/resolution.
   - Does not run `python build/verify_package.py --vsix frappe-vscode.vsix` after `npm run vsce-package`.
8. **Dev environment note:** `tree-sitter==0.25.2` and `tree-sitter-javascript==0.25.0` are not in `python/tests/requirements.txt` (or documented separately as native dev installs), causing 29 top-level test failures (34 incl. subtests) in fresh environments that install only `python/tests/requirements.txt`.

### Required Changes
- **Unify native staging layout** in `native_bundle.py` (single source of truth matching `package_native.py` / `manifest.json`):
  - Map `(sys.platform, platform.machine())` → VSIX target (`linux-x64`, `linux-arm64`, `win32-x64`, `win32-arm64`, `darwin-x64`, `darwin-arm64`) and `sys.version_info` → `cp311`–`cp314`.
  - Add both `bundled/native/<target>/<cp>` and `bundled/native/<target>/grammar` to `sys.path` (while preserving dev venv fallback).
- **Harden `parse_bytes()`:** use `tree-sitter` 0.25's `progress_callback` (if supported by the loaded wheel) to abort parsing when `time.monotonic()` exceeds `timeout_ms`; if unavailable, document honestly that timeout enforcement is post-parse.
- **Fix `build/package_native.py:68`:** replace `str(target).startswith(str(dest_resolved))` with `target.is_relative_to(dest_resolved)`.
- **Fix `build/verify_package.py:75-78`:** fail if `expected_sha` is missing/empty for any listed file in `files`.
- **Fix test discovery & CI:**
  - Add empty `__init__.py` files in `python/tests/diagnostics/rules/__init__.py` and `python/tests/storage/__init__.py`.
  - Add standard `sys.path` bootstrap in `python/tests/diagnostics/test_diag_perf.py` (matching the rest of `python/tests/`), OR run CI with `PYTHONPATH=python` and `pytest -q python/tests`.
  - Update `.github/workflows/ci.yml` to verify **all 237+** tests and invoke `python build/verify_package.py --vsix frappe-vscode.vsix`.
  - Document the pinned native dev install (`tree-sitter==0.25.2 tree-sitter-javascript==0.25.0`) clearly in `developer-docs/environment.md` (and `python/requirements-dev.txt` if appropriate).

### TDD Cycle & Acceptance Criteria
1. **Red:** Add tests in `python/tests/test_js_parser_bootstrap.py` and `python/tests/test_skills_and_packaging.py` (or a new `test_packaging.py`) covering:
   - `native_bundle._candidate_native_dirs()` resolves `bundled/native/<target>/cp312` and `bundled/native/<target>/grammar` for all 6 supported targets.
   - `extract_verified_wheel()` rejects sibling-prefix escape paths (e.g., `dest_evil/x`).
   - `verify_manifest()` rejects entries with missing/empty `sha256`.
   - `parse_bytes()` aborts/returns `None` on timeout.
2. **Green & Refactor:** Confirm `python -m unittest discover -s python/tests -p "test_*.py"` and `pytest python/tests` collect the **exact same test count** and both exit `0` when native `tree-sitter` is installed.

---

## Task 06b.3 — Security & Bounded-Read Hardening

**Severity:** High · **Missed from:** Plan 01.5, Plan 03-B.1, Plan 06.2, Plan 06.4 · **Components:** `C04`, `C05`, `C14`, `C27`

### Current Defects
1. **`python/frappe_engine/storage/discovery.py:104-114,217`:**
   - `_classify_file()` classifies *any* `.json` file (including `site_config.json`, `common_site_config.json`, `*secret*.json`, `*credentials*.json`) as `IndexedFileKind.JSON`.
   - `diff_discovered_files()` opens files directly via `open(item.file_path, "rb")` instead of calling `security.read_authorized_bytes()` (bypassing `O_NOFOLLOW`, root checks, and denylist enforcement).
2. **`python/validate_ci.py:161,257,282-284`:**
   - Line 161: `settings_bytes = settings_path.read_bytes()` reads unbounded bytes *before* checking `MAX_SETTINGS_BYTES`.
   - Line 257: `raw_bytes = pathlib.Path(canonical_path).read_bytes()` reads unbounded bytes *before* checking `2_000_000` (bypassing `read_authorized_bytes`, `O_NOFOLLOW`, and pre/post stat identity check).
   - Lines 282–284: hardcodes `dev=0, ino=0, mtime_ns=0` in `DiskRevision` instead of using the real stat identity from `read_authorized_bytes()`.
3. **`python/mcp_stdio.py:43`:**
   - `raw = p.read_bytes()` reads `--diagnostics-settings` unboundedly *before* checking `MAX_STDIO_LINE_BYTES` (2 MiB).
4. **Policy size-limit mismatch:**
   - `python/frappe_engine/diagnostics/policy.py:22` defines `MAX_REPO_POLICY_BYTES = 262_144` (256 KiB, matching `developer-docs/diagnostics/configuration.md:109-118`), whereas Plan 03 (`03-engine-and-storage.md:15`) states `≤ 2 MiB`.

### Required Changes
- **`discovery.py`:**
  - Consult `security.is_sensitive_path()` (or a pure filename denylist helper in `C04` `security.py`) in `_classify_file()` / `_walk()` so secret-bearing JSON files are never classified or hashed.
  - Route the stat-mismatch SHA-256 read in `diff_discovered_files()` through `read_authorized_bytes(item.file_path, roots, max_bytes=MAX_INDEXED_FILE_BYTES)` (keeping `roots` explicitly passed).
- **`validate_ci.py`:**
  - Replace `settings_path.read_bytes()` with a bounded read helper (`O_NOFOLLOW` + regular-file check + `MAX_SETTINGS_BYTES + 1` cap).
  - Replace `pathlib.Path(canonical_path).read_bytes()` with `read_authorized_bytes(canonical_path, allowed_roots, max_bytes=2_000_000)` and populate `DiskRevision` with the real returned `(dev, ino, mtime_ns, size_bytes, byte_digest, text_digest)`.
- **`mcp_stdio.py`:**
  - Replace `p.read_bytes()` with the same bounded settings reader (checking `MAX_STDIO_LINE_BYTES` before reading unbounded bytes).
- **`policy.py` vs. Plan 03:**
  - Decide one single authoritative value (`262_144` = 256 KiB matches `developer-docs/diagnostics/configuration.md`, so prefer updating Plan 03 prose to `256 KiB` rather than loosening the security bound; or vice versa if 2 MiB is intentional).

### TDD Cycle & Acceptance Criteria
1. **Red:** Add negative tests in:
   - `python/tests/storage/test_sqlite_store.py`: `site_config.json` / `secrets.json` / symlink-escape files inside an app directory are skipped and never hashed or inserted into `files`.
   - `python/tests/test_validate_ci.py`: oversized `--settings` file, symlinked source file, and oversized source file fail cleanly without unbounded reads; `DiskRevision` carries non-zero stat identity on POSIX.
   - `python/tests/test_mcp_validation.py`: oversized `--diagnostics-settings` file is rejected via bounded read.
2. **Green & Refactor:** Reuse a single shared bounded-read helper from `frappe_engine/security.py` (DRY — zero copy-pasted read guards).

---

## Task 06b.4 — Prospective Overlay Proof & Quick-Action Planner Fixes

**Severity:** Medium · **Missed from:** Plan 05.1, 05.2, 05.3 · **Components:** `C08`, `C10`

### Current Defects
1. **`python/frappe_engine/diagnostics/prospective.py:209`:**
   - Sets `private_lookup = self._query_service` — despite the comment on line 208, no private request-local `CandidateOverlay` lookup wrapper is built, so dependent files and cross-file schema/hook edits are validated against **unmodified** SQLite rows.
2. **`python/frappe_engine/diagnostics/prospective.py:345-347`:**
   - Appends every `FR-SYS-001` finding in dependent files without comparing before vs. after. Pre-existing syntax errors in an unrelated dependent file falsely reject valid candidate fixes as `ProspectiveStatus.REGRESSION`.
3. **`python/frappe_engine/diagnostics/fixes/planner.py:80-82`:**
   - Only skips `ProspectiveStatus.REGRESSION`; ignores `INCONCLUSIVE`, `EXCEEDS_BOUNDS`, and `TIMED_OUT` instead of forcing `needs_confirmation=True` (or declining cleanly) per Plan 05.1.
4. **`python/frappe_engine/diagnostics/fixes/cross_file.py:29-57` (`_plan_scaffold_patch`):**
   - Sets `ignore_if_exists=True` on `CreateFileOp` while unconditionally pairing it with a `VersionedTextEdit` inserting `content` at `(0, 0)` — if the target file already exists, `content` gets prepended to it.
   - Line 29 drops `.`/`..` parts from `module_id` but does not reject `/`, `\`, or validate `target_path` against authorized app roots via `security`.
5. **`python/frappe_engine/diagnostics/fixes/cross_file.py:84-92` (`_plan_register_patch`):**
   - Inserts `f"{module_id}\n"` at `(0, 0)` (top of `patches.txt`, **before** `[pre_model_sync]` / `[post_model_sync]` headers) instead of appending to the target section or EOF.
6. **`python/frappe_engine/diagnostics/fixes/security_and_tx.py:206-227` (`_plan_restrict_http_methods`):**
   - Uses `text.rfind("@frappe.whitelist(", 0, ctx.finding.primary_span.start)`, which can match an **earlier unrelated function** when the target endpoint uses bare `@frappe.whitelist` without parentheses.
7. **`python/frappe_engine/diagnostics/fixes/edits.py:88,99` (`WorkspaceEditPlan.to_lsp_dict`):**
   - Builds raw `f"file://{path}"` URIs without percent-encoding spaces/special chars or handling Windows drive paths (unlike `python/frappe_lsp/diagnostic_mapping.py:171-175`, which uses `pygls.uris.from_fs_path`).

### Required Changes
- **`prospective.py`:**
  - Build a true request-local `CandidateOverlay` lookup wrapper over `self._query_service` shadowing modified target files (DocTypes, hooks, symbols, patches, raw text) without touching SQLite or live `OverlayRegistry`.
  - Run a baseline validation pass on each dependent file (or diff `(rule_id, primary_span)` sets before vs. after) so only **newly introduced** `FR-SYS-001` errors or regressions fail the proof.
- **`planner.py`:**
  - When `proof.status` is `INCONCLUSIVE`, `EXCEEDS_BOUNDS`, or `TIMED_OUT`, escalate `needs_confirmation=True` on both the `ActionPlan` and its `WorkspaceEditPlan` (or skip from automatic Fix All).
- **`cross_file.py`:**
  - Reject any `module_id` segment containing `/`, `\`, whitespace, or invalid Python identifiers; verify `target_path` stays inside `app_root` via canonical path check.
  - In `_plan_scaffold_patch`, guard against pre-existing files (return `None` if file already exists via lookup/stat, or use `overwrite=False` without unconditional `(0, 0)` edit on an existing file).
  - In `_plan_register_patch`, read the current `patches.txt` via context/lookup and append to the requested section (or EOF with a leading newline if missing).
- **`security_and_tx.py`:**
  - Match the target function's own decorator stack using Python fact AST/CST spans (or nearest decorator immediately preceding the endpoint `def`), handling both `@frappe.whitelist` (inserting `(methods=['POST'])`) and `@frappe.whitelist(...)` (appending `methods=['POST']`).
- **`edits.py`:**
  - Encode file URIs cleanly via `pathlib.Path(path).resolve().as_uri()` (stdlib — keeps `C10` free of `pygls`/LSP imports) or share a pure URI helper in `C04` `lsp_common/paths.py`.

### TDD Cycle & Acceptance Criteria
1. **Red:** Add failing tests in `test_prospective.py`, `test_fix_planner.py`, `test_fix_cross_file.py`, and `test_fix_policy.py` covering:
   - Dependent-file validation sees shadowed candidate edits (cross-file fix resolves dependent error).
   - Pre-existing `FR-SYS-001` in a dependent file does NOT cause false `REGRESSION`.
   - `EXCEEDS_BOUNDS`/`TIMED_OUT`/`INCONCLUSIVE` proof sets `needs_confirmation=True`.
   - `scaffold-patch` rejects path-traversal module IDs and never prepends into an existing file.
   - `register-patch` preserves `[pre_model_sync]` / `[post_model_sync]` ordering.
   - `restrict-http-methods` handles bare `@frappe.whitelist` without touching an earlier decorated function.
   - `WorkspaceEditPlan.to_lsp_dict()` encodes paths containing spaces and Windows drive letters.
2. **Green & Refactor:** All Plan 05 unit tests pass in < 2s.

---

## Task 06b.5 — Layer Boundaries, Pureness, Storage & Diagnostic Edge-Case Fixes

**Severity:** Medium · **Missed from:** Plans 01–04 · **Components:** `C04`, `C05`, `C06`, `C09`, `C17`, `C29`

### Current Defects & Required Fixes
1. **`C06` imports `diagnostics.*` (violates `shared-engineering.md §2` & Plan 02):**
   - `python/frappe_engine/js_analyzer.py:24` and `python/frappe_engine/patches.py:14` import `from .diagnostics.spans import SourceMap, SourceMapError, SourceSpan`.
   - **Fix:** Move `spans.py` to a pure `C04` leaf (e.g., `python/frappe_engine/spans.py`, re-exported from `diagnostics/spans.py` temporarily only if external callers need it — prefer direct import updates with no alias per Plan 01/AGENTS.md), eliminating `C06 → C29` entirely.
2. **`C09` imports `pathlib` (pure `PurePosixPath` only, zero I/O):**
   - `python/frappe_engine/diagnostics/rules/correctness.py:6,414`, `rules/patches.py:5,113`, `runner.py:7,74`.
   - **Fix:** Replace `pathlib.PurePosixPath` with `posixpath` (or move pure path-classification helpers to `C04` `lsp_common/paths.py`) so `diagnostics/rules/*.py` and `runner.py` have zero `pathlib` imports.
3. **Silent settings coercion in `typescript/src/diagnostics/settings.ts:28-34`:**
   - Currently silently replaces non-boolean `enabled` with `true`, non-object `rules`/`apps`/`sites` with `{}`, and non-array `suppressions` with `[]`.
   - **Fix:** Return `{ snapshot, issues: DiagnosticSettingsIssue[] }` (typed configuration issues surfaced cleanly via notification/status and forwarded to the server) instead of silently pretending malformed settings are valid. Update `typescript/test/host/diagnostics.test.ts`.
4. **`SqliteDependencyStore` drops distinct `partition` observations:**
   - `dependency_tracking.py:87` defines observation identity as `(kind, key, partition)`, whereas `storage/invalidation.py:28` deduplicates on `(obs.kind.value, obs.key)` and `sqlite_store.py:363` uses PK `(observer_path, dep_kind, dep_key)`.
   - **Fix:** Either include `dep_partition TEXT NOT NULL DEFAULT ''` in the `dependencies` primary key (keeping schema v7 consistent before v7 ships publicly) or explicitly collapse partitions in `dependency_tracking.py` if partition isn't needed — pick one single source of truth.
5. **FIFO vs. LRU eviction in `python/frappe_engine/storage/cache_store.py:30-50,111`:**
   - `read_slot()` never updates `diagnostics_write_seq`, so pruning evicts oldest-written (FIFO), not least-recently-used (LRU).
   - **Fix:** Either bump access recency (without triggering WAL churn on hot reads — e.g., lightweight in-memory touch buffer flushed on write/prune, or separate `last_access_seq` updated opportunistically), OR honestly rename/document the eviction policy as FIFO in `cache_store.py` and `developer-docs/diagnostics/validation.md`.
6. **Lone-CR line endings in `python/frappe_engine/diagnostics/suppression.py:150-161`:**
   - Uses `text.rfind("\n", ...)` / `text.find("\n", ...)`, ignoring lone `\r` supported by `SourceMap`.
   - **Fix:** Derive line start/end offsets from `smap` directly instead of manual `\n` scanning.
7. **Misleading "without clamping" docstrings:**
   - `python/frappe_engine/diagnostics/rules/system.py:67-76` and `python/frappe_engine/diagnostics/rules/_helpers.py:87-110` clamp with `max(1, line)` / `max(0, col)` / `if end_cp < start_cp` / `min(len(smap.text), ...)` and swallow `SourceMapError` into `SourceSpan(0, 0)`.
   - **Fix:** Either reject invalid spans cleanly into explicit parser/coverage issues (preferred per Plan 01/03) or fix the docstrings/behavior accurately.
8. **Minor `StrEnum` guideline cleanups:**
   - Replace raw string `frozenset` literals with `StrEnum` where appropriate in `diagnostics/fixes/registry.py:28`, `diagnostics/spans.py:18`, and `diagnostics/rules/{correctness.py:50,doctype.py:64,security.py:35-37,ux.py:28}`.

### TDD Cycle & Acceptance Criteria
- Add targeted unit tests for each fixed edge case (`test_sqlite_store.py`, `test_suppression.py`, `test_spans.py`, `typescript/test/host/diagnostics.test.ts`), plus an AST import-boundary test verifying `C04`, `C06`, `C09`, `C10`, and `C29` allowed dependencies from `shared-engineering.md §2`.

---

## Task 06b.6 — Add Missing Plan 04 Per-Category Fixture Files

**Severity:** High · **Missed from:** Plan 04 (`04-diagnostic-rules.md:13`) · **Components:** `C09` tests

### Current Defect
- `python/tests/diagnostics/fixtures/` does not exist at all. Plan 04 specifies one per-category fixture file per rule category (`python/tests/diagnostics/fixtures/<category>.json`) so categories remain self-contained and OCP-extensible.

### Required Changes
- Create `python/tests/diagnostics/fixtures/<category>.json` for all 13 non-system rule categories:
  1. `doctype.json` (`FR-DT-001`–`007`)
  2. `hooks.json` (`FR-HK-001`–`016`)
  3. `api.json` (`FR-API-001`–`007`)
  4. `transactions.json` (`FR-TX-001`–`004`)
  5. `performance.json` (`FR-PF-001`)
  6. `patches.json` (`FR-PT-001`–`004`)
  7. `fixtures.json` (`FR-FX-001`)
  8. `quality.json` (`FR-QL-001`–`006`)
  9. `correctness.json` (`FR-CR-001`–`012`)
  10. `security.json` (`FR-SEC-001`–`015`)
  11. `translations.json` (`FR-TR-001`–`007`)
  12. `reports.json` (`FR-RP-001`–`002`)
  13. `ux.json` (`FR-UX-001`–`002`)
- Wire each `python/tests/diagnostics/rules/test_<category>.py` to load its own fixture file (covering positive, negative/false-positive guard, edge-case, version-specific, and incomplete-coverage cases).

### Acceptance Criteria
- All 13 fixture files exist under `python/tests/diagnostics/fixtures/`, are valid JSON, and are actively asserted by their matching `test_<category>.py` modules in < 2s total.

---

## Task 06b.7 — Reconcile Overdue Documentation & Tracker Parity (Plans 01–06)

**Severity:** High · **Missed from:** Plans 02–06 Documentation Parity Gates (`AGENTS.md` §8)

Update each owning document in the same commit(s) as the code fixes above:

### High Priority Doc Fixes
- [ ] [`developer-docs/source-index.md`](../../developer-docs/source-index.md) (lines 305–328): replace obsolete ~20-table schema (`coverage`, `search_grams`, `observers`, `observations`, etc.) and `TextIndex`/`NameIndex` references with the actual **14 tables/virtual tables** in `sqlite_store.py` (`meta`, `apps`, `files`, `doctypes`, `fields`, `customizations`, `symbols`, `hooks`, `patches`, `references_and_relations`, `dependencies`, `search_fts`, `reports`, `search_fts_map`).
- [ ] [`developer-docs/registry-maintenance.md`](../../developer-docs/registry-maintenance.md) (lines 13–33): replace fictional `RuleRegistry(declarations, *, capability_graph)` / `build_rule_registry` / `CapabilityGraph` / `RuleDeclaration` API with actual `RuleRegistry.discover_builtin_rules()`, `all_rules()`, `all_upstream_selectors()`, `configurable_rule_ids()`, `default_policies()`, `get()`, `register()`, `register_many()`, `register_module()`, and `RuleSpec`.
- [ ] **Branch & upstream-selector counts** (currently say "127 branches" and "50 upstream selectors / 58 mappings"; actual `RuleRegistry` has **97 branches** — `API:9, CR:13, DT:8, FX:1, HK:16, PF:1, PT:4, QL:6, RP:4, SEC:15, SYS:6, TR:7, TX:4, UX:3` — and **9 unique `upstream_selectors`**):
  - [`developer-docs/diagnostics/README.md`](../../developer-docs/diagnostics/README.md) (lines 34–47)
  - [`developer-docs/diagnostics/architecture.md`](../../developer-docs/diagnostics/architecture.md) (line 28)
  - [`developer-docs/diagnostics/testing.md`](../../developer-docs/diagnostics/testing.md) (line 28)
  - [`developer-docs/registry-maintenance.md`](../../developer-docs/registry-maintenance.md) (line 41)
  - [`developer-docs/verification-and-release.md`](../../developer-docs/verification-and-release.md) (line 92)
- [ ] [`docs/reference.md`](../../docs/reference.md) (lines 35–38): fix scope of `frappe-vscode.diagnostics.{rules,suppressions,apps,sites}` from `resource` to `window` (matching `package.json:206-235`).
- [ ] [`developer-docs/diagnostics/validation.md`](../../developer-docs/diagnostics/validation.md):
  - Lines 455–459: align `F086` command titles (`Frappe: Reindex Bench Cache`) and actual response payloads (`clearDiagnosticCache` → `{ok, clearedSlots}`; `showIndexStatistics` → `{fileCount, docTypeCount, symbolCount, diagnosticSlots, diagnosticBytes, dbSizeBytes, coverage, parsers}`).
  - Lines 300–302: replace `frappe/diagnostics/startWorkspace` / `status` with `frappe/diagnostics/validateWorkspace` / `cancelWorkspaceValidation`.
- [ ] [`developer-docs/registry.md`](../../developer-docs/registry.md) (line 176): remove retired `validator.py` from the `reg.js_methods` consumer list.

### Medium Priority Doc Fixes
- [ ] [`developer-docs/diagnostics/rules/system.md`](../../developer-docs/diagnostics/rules/system.md) (lines 10, 173, 177): update old `FR-SYS-002` title (`Direct framework core modification` / "core source review") to `Framework core file advisory`.
- [ ] [`docs/diagnostics/quick-actions.md`](../../docs/diagnostics/quick-actions.md):
  - Fix title `Fix All Safe Diagnostics` → `Fix All Safe Local Diagnostics` (lines 19, 42; also `docs/reference.md:87`).
  - Reconcile Fix All preview claim (line 48; also `developer-docs/diagnostics/quick-actions.md:1133`) with actual behavior (`needs_confirmation=False`, applied directly) — decide whether Fix All should preview or apply directly and align both code & docs.
  - Update `55 planned actions` (line 56) and add explicit `frappe.fix.*` ID lines for the 50 actions that omit them.
- [ ] [`developer-docs/diagnostics/quick-actions.md`](../../developer-docs/diagnostics/quick-actions.md) (lines 32, 58, 87, 451): align `frappe.fix.register-patch` risk (`REVIEWED_EDIT` only, or update code if creating missing `patches.txt`), and reconcile the 15 `REVIEWED_EDIT` planners that set `needs_confirmation=False` (9 in `translations_and_ux.py`, 5 in `local_code.py`, `suppress-occurrence` in `policy_and_guidance.py`).
- [ ] [`developer-docs/protocols.md`](../../developer-docs/protocols.md) (lines 109–110, 271–285): document `coverage: "metadata"`, `counts.remaining`, remove unused `session` param on `planFixAll` (or wire it), mark `frappe/scaffolds/prepare` as planned (Plan 08), and remove/mark legacy `dataType == "app"`.
- [ ] [`developer-docs/registry.md`](../../developer-docs/registry.md) (line 364): reflect that `v15.py` is registered in `VERSION_DELTAS` and `v17.py` exists as an unregistered forward-hop scaffold.
- [ ] [`implementation-plans/TRACKER.md`](../TRACKER.md) (line 50): change `F021` status from `PENDING` to `PARTIAL` (registry done in Plan 02; editor completion pending Plan 08).
- [ ] [`implementation-plans/plans/03-engine-and-storage.md`](03-engine-and-storage.md) (line 15): align `frappe-diagnostics.json` size cap with `policy.py` & `configuration.md` (`256 KiB` vs. `2 MiB`).

### Low Priority Doc Fixes
- [ ] Clean up pre-cutover conditional wording in `developer-docs/diagnostics/{architecture,validation,testing}.md` and `developer-docs/source-index.md`; move implemented Plans 01–06 items out of `### Planned` in [`CHANGELOG.md`](../../CHANGELOG.md) (and include `Reindex Bench Cache` + `v17.py` scaffold).
- [ ] Mark planned Plans 07–09 commands and `frappe_explorer` view clearly in `docs/reference.md` until implemented (avoiding confusion with current `package.json` / `frappe_apps`).
- [ ] Fix `docs/ci-validation.md:33` (`-h`/`--help` anywhere in argv exits `0`), deduplicate the single repeated note paragraph between `docs/` and `developer-docs/` `quick-actions.md`, and clean up the 13 repeated-word typos across `docs/ci-validation.md`, `developer-docs/{ci-validation,ai,bench-and-explorer,snippets-and-scaffolding,testing-debugging-and-logs}.md`.

---

## Plan 06b Exit Gate (Required Before Starting Plan 07)

Run and confirm all pass with zero regressions:

```bash
npm run lint && npm run typecheck && npm test && npm run package
python -m compileall -q python
python build/verify_package.py
python -m pytest -q python/tests
python -m unittest discover -s python/tests -p "test_*.py"   # must match pytest test count
```

Also verify:
- [ ] `SqliteStore` v7 + FTS5 + `SemanticQueryService` + `DIAGNOSTICS_CONTROLLER.set_stores(...)` are active in live `lsp_server.py`; `CACHE_SCHEMA_VERSION = 6`, `BenchSnapshot`, `SnapshotMap`, `TextIndex`, `NameIndex`, and `_DISK_DIAGNOSTICS` are gone.
- [ ] `frappe/clearDiagnosticCache` clears persisted slots and `frappe/indexStatistics` succeeds without `AttributeError`.
- [ ] `native_bundle.py` matches `package_native.py` / `manifest.json` staging paths.
- [ ] All 13 `python/tests/diagnostics/fixtures/<category>.json` files exist and are loaded by tests.
- [ ] AST import-boundary test confirms zero `C06 → diagnostics.*`, zero `C04 → storage/index/diagnostics`, zero `C09` I/O, and zero `import frappe`.
- [ ] Read-only `.frappe-bench` (`frappe` + `erpnext`) verification telemetry recorded (cold/warm wall-clock, peak & settled RSS, `.sqlite`/`-wal`/`-shm` footprint, entity counts, 0 errors).
- [ ] All Task 06b.7 docs & `TRACKER.md` updates complete; `TRACKER.md` shows Plan `06b` as `DONE` before beginning Plan `07-S`.

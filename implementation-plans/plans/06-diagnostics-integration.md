# Plan 06 — LSP/MCP Cutover, Cache Commands (`F086`), Headless CI (`F078`) & Native Packaging

**Prerequisite:** Plan 05 · **Components:** `C03`, `C11`, `C14`, `C17`, `C27` · **SLAs:** `SLA-2`, `SLA-3`, `SLA-5`, `SLA-6`, `SLA-8` · **Features:** `F078`, `F086`
**References (read before coding):** [LSP/MCP/CI protocols & `frappe/get_data`](../../developer-docs/protocols.md) · [Validation & cache lifecycle](../../developer-docs/diagnostics/validation.md) · [Headless CI NDJSON contract](../../developer-docs/ci-validation.md) · [Diagnostics testing & parity](../../developer-docs/diagnostics/testing.md) · [Native wheel packaging matrix](../../developer-docs/release-procedure.md) · [Upstream Semgrep manifest](../../plans/tracking/upstream-fixture-manifest.csv) · [Upstream Semgrep fixtures](../../plans/test-inputs/upstream/) · [Legacy integration reference](../../plans/plans/06-diagnostics-integration.md) *(superseded by native `CodeAction`/`WorkspaceEdit` where they differ)*

Wire the complete diagnostic and quick-action pipeline into LSP, MCP, and Headless CI (`python/validate_ci.py`), retire legacy `validator.py` / `FRAPPE_*` codes cleanly, expose cache management commands (`F086`), and establish native `tree-sitter` wheel packaging and Semgrep differential verification.

---

## Task 06.1 — `WP-06.1`: LSP Diagnostics Controller, Native CodeActions & Legacy Cutover (`C11` / `C17`)

**Files:** `python/frappe_lsp/{__init__,diagnostics,diagnostic_mapping,code_actions}.py`, `python/lsp_server.py`, `python/frappe_engine/validator.py` (retired), `typescript/src/diagnostics/{actions,settings}.ts`, `package.json`, `python/tests/test_lsp_diagnostics.py`, `typescript/test/host/diagnostics.test.ts`

**Behavior & Invariants:**
- `frappe_lsp/diagnostics.py`: debounced (150 ms) scheduling over 4 shared CPU workers (1 interactive reserve, `SLA-3`), coalescing by path, publication currentness gate (stale/cancelled results never overwrite newer publications), and **sole admission gate** for eligible complete stable-disk cache writes into `C05`.
- `frappe_lsp/diagnostic_mapping.py`: exact Unicode code-point → UTF-16 LSP `Range` mapping via `SourceMap` (never clamps).
- `frappe_lsp/code_actions.py`: standard LSP `textDocument/codeAction` + `codeAction/resolve` returning `CodeAction.edit` (`WorkspaceEdit` with `ChangeAnnotation.needsConfirmation` where required) or `frappe-vscode.applyDiagnosticAction` command.
- Register the 5 diagnostic settings (`frappe-vscode.diagnostics.{enabled,rules,suppressions,apps,sites}`), `frappe-vscode.applyDiagnosticAction`, `frappe-vscode.fixAllDiagnostics`, `frappe-vscode.validateWorkspace`, and `frappe-vscode.cancelWorkspaceValidation` in `package.json`.
- **Clean cutover (DRY):** Delete legacy `validator.py` and old `FRAPPE_*` codes; migrate existing validator tests to canonical `FR-*` assertions.

**TDD Cycle:**
1. **Red:** Write `test_lsp_diagnostics.py` (publish/clear/stale-discard, UTF-16 astral mapping, `codeAction` + `codeAction/resolve`, `fixAllDiagnostics`, settings sync) and `typescript/test/host/diagnostics.test.ts`.
2. **Green:** Implement `frappe_lsp/*`, `typescript/src/diagnostics/*`, wire into `lsp_server.py` & `extension.ts`, and remove legacy `validator.py`.
3. **Refactor:** Verify zero `FRAPPE_*` diagnostic codes remain in source; run Python + TS tests.

---

## Task 06.2 — `WP-06.2`: MCP Validation Cutover & Paginated `frappe/get_data` Wire (`C14` / `C03`)

**Files:** `python/mcp_protocol.py`, `python/mcp_server.py`, `python/mcp_stdio.py`, `python/tests/test_mcp_validation.py`

**Behavior & Invariants:**
- Route `validate_frappe_file` (single input mode: authorized `file_path` OR `code`+`language`) through `ValidationService` (`C08`), strictly read-only (never enqueues SQLite diagnostic writes), returning Unicode code-point ranges within the 64 KiB result cap (`SLA-6`).
- Enforce HTTP session initialization for validation, HTTP 202 cancellation notifications, `resource_limit` overload envelope, slow-client deadlines (`10s` idle / `30s` body), and standalone `--diagnostics-settings` strict JSON loading. Preserve existing optional-session behavior for non-validation MCP tools.
- Finalize closed paginated internal wire `frappe/get_data` (`{dataType: "app-summary" | "children" | "search", parent?, filter?, cursor?}` → `{generation, items, nextCursor?, coverage, counts}`) bounded by `SLA-6` (200 items / 1 MiB, 32 cursors, 60s TTL).

**TDD Cycle:**
1. **Red:** Write `test_mcp_validation.py` covering file vs snippet mode, 64 KiB truncation with omitted counts, read-only SQLite guarantee, HTTP session/cancellation/overload, and `frappe/get_data` cursor pagination + stale-generation rejection.
2. **Green:** Wire `mcp_protocol.py`, `mcp_server.py`, `mcp_stdio.py`, and `lsp_server.py` (`frappe/get_data`).
3. **Refactor:** Run `test_mcp_server.py` + `test_mcp_validation.py`.

---

## Task 06.3 — `F086`: Cache & Index Management Commands (`C05` / `C11` / `C18`)

**Files:** `python/lsp_server.py`, `typescript/src/commands/cache_commands.ts`, `package.json`, `python/tests/test_cache_commands.py`

**Behavior:**
- Wire `frappe/reindex`, `frappe/clearDiagnosticCache`, and `frappe/indexStatistics` to VS Code commands:
  - `frappe-vscode.reindexBench` (`Frappe: Reindex Bench Cache`) — full SHA-256 reconciliation rebuild.
  - `frappe-vscode.clearDiagnosticCache` (`Frappe: Clear Diagnostic Cache`) — clears `diagnostics_json` slots without wiping semantic index tables.
  - `frappe-vscode.showIndexStatistics` (`Frappe: Show Index Statistics`) — displays file/DocType/symbol counts, DB+WAL size, coverage state, and parser availability.

**TDD Cycle:**
1. **Red:** Write `test_cache_commands.py` verifying slot clearing preserves indexed DocTypes/symbols, statistics accuracy, and forced SHA-256 reindex.
2. **Green:** Implement LSP handlers and TS command bindings.
3. **Refactor:** Confirm commands appear in `docs/bench-and-sites.md`, `docs/troubleshooting.md`, and `docs/reference.md`.

---

## Task 06.4 — `F078`: Headless CI Validation CLI (`C27`)

*(Relocated here in the DAG because Headless CI depends ONLY on Plan 03–06 diagnostics, not on HTTP Workbench or AI views!)*

**Files:** `python/validate_ci.py`, `python/tests/test_validate_ci.py`

**Behavior & Invariants:**
- Standalone trusted CLI: `python validate_ci.py --workspace <path> --settings <config.json>` (both required; unknown/duplicate flags fail closed; `--help` exits `0`).
- Uses the exact same `C05` index + `C08` `ValidationService` + `C09` policy (read-only, zero diagnostic cache writes, zero code execution).
- Streams UTF-8 **NDJSON** (schema version `1`: start record with digests → deterministic ordered per-source records using Unicode code-point ranges → single terminal summary record after workers drain). Never emits SARIF.
- Deterministic exit codes: `0` (complete, ≥ 1 eligible source, 0 findings, 0 required omissions), `1` (complete, ≥ 1 finding), `2` (invalid/incomplete/stale/empty scope/omitted required evidence), `130` (cooperative interrupt).

**TDD Cycle:**
1. **Red:** Write `test_validate_ci.py` covering exit codes `0`/`1`/`2`/`130`, NDJSON framing/digests/counts, parity with LSP/MCP on identical disk files, invalid settings rejection, and empty-workspace exit `2`.
2. **Green:** Implement `python/validate_ci.py`.
3. **Refactor:** Verify `docs/ci-validation.md` and `developer-docs/ci-validation.md` match CLI flags and output schema verbatim.

---

## Task 06.5 — `WP-07`: Native Wheel Packaging, Semgrep Differential Parity & Perf Gate

**Files:** `build/package_native.py`, `build/verify_package.py`, `bundled/native/manifest.json`, `.github/workflows/ci.yml`, `python/tests/diagnostics/test_semgrep_parity.py`, `python/tests/diagnostics/test_diag_perf.py`

**Behavior & Verification:**
- Stage verified `tree-sitter==0.25.2` + `tree-sitter-javascript==0.25.0` wheels per target platform/Python ABI (`3.11`–`3.14`) with SHA-256 verification and `bundled/native/manifest.json`. Report untested OS/ABI cells honestly as unverified (never fabricate cross-platform claims).
- Run differential parity tests (`test_semgrep_parity.py`) against read-only upstream fixtures in `plans/test-inputs/upstream/`.
- **Incremental Performance Gate (`SLA-2`, `SLA-3`):** `test_diag_perf.py` verifies open-file validation p95 ≤ 150 ms warm and cooperative cancellation ≤ 100 ms.

---

## Plan 06 Exit Gate

- Diagnostics, quick actions, cache commands (`F086`), MCP validation, and Headless CI (`F078`) all pass Tier 1 & Tier 2 suites.
- Legacy `validator.py` and `FRAPPE_*` codes fully retired.
- Diagnostics perf smoke benchmark passes (`SLA-2`, `SLA-3`).

# Implementation Agent Playbook (`implementation-plans/`)

Work directly in this repository following [IMPLEMENTATION-PLAN.md](IMPLEMENTATION-PLAN.md) and [contracts/shared-engineering.md](contracts/shared-engineering.md).

> **Historical reference only:** The legacy `plans/` directory is retained untouched as a read-only archive and golden test-fixture source (`plans/test-inputs/`). All active engineering work follows `implementation-plans/`.

---

## 1. Mandatory Task Execution Loop (Strict TDD)

Every task in `implementation-plans/plans/01-*.md` through `10-*.md` MUST follow this exact cycle:

1. **Read & Scope:** Inspect the task's acceptance behaviors, owning component boundaries ([shared-engineering.md](contracts/shared-engineering.md)), and **every linked reference** (owning `developer-docs/` contract, reconstructed UI wireframes in legacy `plans/plans/07–09`, `plans/tracking/current-vcp-clauses.csv`, `plans/tracking/upstream-fixture-manifest.csv`, and golden fixtures in `plans/test-inputs/`). `implementation-plans/` stays DRY by referencing those authoritative specs rather than duplicating them. Reuse existing services; never duplicate them.
2. **Red (Tests First):** Write focused, failing unit/contract tests covering positive, negative, edge, and error/incomplete states inside the owning domain test module **before** editing production code. Run the fast test suite to confirm the new tests fail for the expected reason.
3. **Green (Minimal Clean Code):** Implement the cleanest, simplest production code that satisfies SOLID boundaries, security guards, and performance SLAs until all new and existing unit tests pass.
4. **Refactor & Verify:** Remove duplication, extract cohesive helpers/protocols, check lint/types (`npm run lint`, `npm run typecheck`, `python -m compileall -q python`), and run both the fast unit suite and applicable outer integration tests (LSP/MCP/Host/Bench).
5. **Document & Track:** Update the owning `docs/` and `developer-docs/` page if any user-visible behavior, command, setting, rule, quick action, or protocol changed, and update status in [TRACKER.md](TRACKER.md).

**Hard TDD rules:**
- Never defer unit tests for newly written modules to a later plan or task.
- Never claim pass from mocked-out production logic or skipped tests; report actual unrun environment-gated tests explicitly.
- Preserve all golden fixtures in `plans/test-inputs/` as read-only differential/regression inputs.

---

## 2. Design & Coding Standards

### KISS & YAGNI
- Prefer native VS Code APIs:
  - Standard LSP `CodeAction` + `WorkspaceEdit` (with `ChangeAnnotation.needsConfirmation = true` for multi-file or risky edits) instead of custom multi-RPC action state machines or `false`-by-default capability flags.
  - Declarative `contributes.snippets` JSON for boilerplate snippets (`F022`–`F033`) instead of custom snippet pickers.
  - Native `vscode.window.createTreeView` (`frappe_explorer`) and `vscode.tests.createTestController`.
- Keep the SQLite schema lean (~10–12 normalized tables + SQLite FTS5) and dependency tracking concise (6 kinds: `file`, `doctype`, `symbol`, `hook`, `patch`, `policy`).
- Do not build speculative abstractions, unused feature flags, or legacy compatibility aliases (`FRAPPE_*` codes are retired at cutover).
- **Use `StrEnum` instead of raw string `frozenset`s:** Represent closed string taxonomies (AST node types, keywords, punctuation, token/status/role/kind tags) with `enum.StrEnum` (deriving `frozenset(MyEnum)` only when fast membership checks are needed) instead of raw string `frozenset`s or magic string literals.

### DRY
- One authoritative definition per concept:
  - API/hooks/version specs live only in `python/frappe_engine/registry/` (which also serves as `F021`).
  - Diagnostic rules live only in `python/frappe_engine/diagnostics/rules/<category>.py`.
  - Shared engineering boundaries and SLAs live only in `implementation-plans/contracts/shared-engineering.md`.
  - Contributor docs live only in `developer-docs/`; user guides live only in `docs/`.

### SOLID & Separation of Concerns
- **SRP:** Keep `typescript/src/extension.ts` and `python/lsp_server.py` as thin composition roots delegating to per-domain registrars (`registerBenchFeature`, `registerEditorFeature`, `registerDiagnosticsFeature`, `registerInspectorFeature`, `registerWorkbenchFeature`, `registerAiFeature`). Split `bench_graph.py` cleanly into discovery, SQLite store, query ports, and invalidation.
- **OCP:** Each diagnostic category module self-registers its rules (`RULES` tuple + `register()`) with its own fixture file (`tests/diagnostics/fixtures/<category>.json`) so categories can be built and tested in parallel.
- **LSP / ISP / DIP:** `dependency_tracking.py` (`C04`) defines pure value types, `ContextVar` collection, and a `DependencyStore` `Protocol` with **zero I/O imports**; `C05` implements `SqliteDependencyStore` and the composition root injects it (eliminating any `C04 ↔ C05` cycle).
- **Static vs. Live Separation:** Static SQL Preview (`F068`) lives in Editor Intelligence (`C12`/`C07`), never in Live-Site Workbench (`C15`/`C23`).

### Principle of Least Astonishment (PoLA)
- Quick fixes and `New Patch` work out of the box using standard VS Code APIs and safe path/version guards.
- Route Single write misuse (`frappe.db.set_single_value` on regular DocTypes) under `FR-DT-006` (write rule), never `FR-DT-004` (read rule).
- Label `FR-SYS-002` accurately as **"Framework core file advisory"** (opt-in info), not a false modification warning.
- Respect `frappe-vscode.diagnostics.enabled: false` honestly (disabling all extension diagnostics).
- Use **tiered effect safety**: routine non-destructive commands (`bench clear-cache`, `bench build`, `open-console`) run directly on the active site; destructive/mutating operations (`drop-site`, `restore`, `clone`, `migrate`, `bench execute`, HTTP workbench requests, notebook execution) require explicit confirmation.
- Keep the Command Palette focused (~20 cohesive top-level commands + Quick Menu + contextual menus).
- Label `F076` explicitly as **"Frappe: Preview Rename Impact"** so read-only previews are never confused with mutating `F2` Rename Symbol.
- Surface a single actionable notification if native `tree-sitter` JS wheels are unavailable for the chosen Python interpreter.

---

## 3. Performance & Resource Guardrails

- **SQLite-first, zero full-workspace mirrors:** Never retain full workspace `BenchSnapshot`, symbol maps, or all-app renderer DTOs in memory.
- **Stat fast-path on warm startup:** Check `(dev, ino, mtime_ns, size_bytes)` first; compute SHA-256 only on stat mismatch, active file edit/save, or explicit reindex.
- **Short-lived read leases:** Use a bounded read-connection pool with transaction-per-query-batch; never pin connections across idle UI states.
- **Webviews:** Always set `retainContextWhenHidden: false` and persist lightweight view state via `vscode.getState()`/`setState()`.
- **Mandatory post-plan `.frappe-bench` verification & telemetry:** After completing **every plan**, run a read-only verification pass against the real `.frappe-bench` apps (`frappe` + `erpnext`) and report actual measurements:
  - **Elapsed time:** cold/warm wall-clock duration for the plan's pipeline.
  - **Memory usage:** peak and settled RSS (`resource.getrusage` / `/proc/self/status`) and Python heap (`tracemalloc`).
  - **SQLite DB footprint:** on-disk `.sqlite`, `-wal`, and `-shm` file sizes (whenever storage/indexing is exercised).
  - **Coverage & errors:** processed file/entity counts and zero unexpected errors.
- **Incremental perf verification:** Run domain performance and memory smoke tests at the end of Plans 03, 06, 08, and 09 — never leave all benchmarking until final release.

---

## 4. Security & Runtime Safety

- Zero runtime `import frappe` or execution of workspace Python/JS/Jinja in static analysis, editor intelligence, or CI.
- Validate canonical paths against authorized workspace/bench roots before every read or write; reject symlinks escaping roots and secret files (`.env`, `site_config.json` secrets, private keys).
- Redact tokens, passwords, and API keys before buffering subprocess output, logs, or MCP responses.
- Never run destructive tests against real user sites or data; use isolated temporary fixtures or disposable test benches.

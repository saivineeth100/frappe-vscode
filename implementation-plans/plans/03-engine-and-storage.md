# Plan 03 — Validation Engine & Lean SQLite Storage (`F017`)

**Prerequisite:** Plan 02 · **Components:** `C05`, `C07`, `C08`, `C09`, `C29` · **SLAs:** `SLA-1`, `SLA-2`, `SLA-3`, `SLA-4`, `SLA-5` · **Parallel Tracks:** Track A and Track B are independent and can execute in parallel.
**References (read before coding):** [Diagnostic policy & suppression](../../developer-docs/diagnostics/configuration.md) · [Validation & cache lifecycle](../../developer-docs/diagnostics/validation.md) · [System rules (`FR-SYS-001/002`)](../../developer-docs/diagnostics/rules/system.md) · [SQLite index & query lifecycle](../../developer-docs/source-index.md#sqlite-backed-semantic-index-and-query-lifecycle) · [Shared SQLite schema & SLAs](../contracts/shared-engineering.md#3-lean-sqlite-storage--indexing-contract-c05) · [Legacy policy/storage reference](../../plans/plans/03-engine-and-storage.md) *(superseded by lean FTS5 + stat fast-path where they differ)*

---

## Track A (`WP-03`) — Validation Service, Policy, Suppression & System Rules

### Task 03-A.1 — Hierarchical Policy & Inline Suppression (`C09`)

**Files:** `python/frappe_engine/diagnostics/policy.py`, `python/frappe_engine/diagnostics/suppression.py`, `python/tests/diagnostics/test_policy.py`, `python/tests/diagnostics/test_suppression.py`

**Behavior & Invariants:**
- Implement the 5-key VS Code diagnostic configuration (`frappe-vscode.diagnostics.{enabled,rules,suppressions,apps,sites}`) plus team app policy (`<app-root>/frappe-diagnostics.json`, strict UTF-8 JSON ≤ 256 KiB).
- **Precedence:** Default rule catalog → workspace `rules` → app `frappe-diagnostics.json` → workspace `apps` → active `sites` → active `sites.<site>.apps`. Suppressions are cumulative; `severityMap` remaps before explicit rule overrides.
- **PoLA fixes:**
  - Setting `frappe-vscode.diagnostics.enabled: false` honestly disables all extension diagnostics (letting VS Code's built-in Python/JS servers handle syntax errors).
  - Invalid settings or malformed `frappe-diagnostics.json` report a clear typed configuration issue rather than silently falling back.
- **Suppression:** Comment-based `# frappe-ignore: FR-...` (Python/`patches.txt`) and `// frappe-ignore: FR-...` (JS) using exact canonical rule IDs (no category wildcards), plus `nosemgrep` compatibility for upstream Semgrep rule IDs where mapped.

**TDD Cycle:**
1. **Red:** Write `test_policy.py` (all 6 precedence layers, cumulative suppressions, `severityMap`, global `enabled: false`, invalid JSON rejection) and `test_suppression.py` (Python/JS inline comments, multi-code lists, `nosemgrep`, strict JSON comment absence).
2. **Green:** Implement `policy.py` and `suppression.py`.
3. **Refactor:** Keep both modules pure functions over immutable config objects; zero disk I/O inside policy evaluation.

### Task 03-A.2 — OCP Rule Registry, Runner, `ValidationService` & `FR-SYS-001/002` (`C08` / `C09`)

**Files:** `python/frappe_engine/diagnostics/{registry,runner,context,service}.py`, `python/frappe_engine/diagnostics/rules/{__init__,system}.py`, `python/tests/diagnostics/{test_registry,test_service,rules/test_system}.py`

**Behavior & Invariants:**
- **OCP Rule Registration:** `RuleRegistry` discovers/registers category modules (`rules/<category>.py`) exporting `RULES: tuple[RuleSpec, ...]` — adding a new category never requires editing shared central lists.
- **`ValidationService.validate(request, cancellation)`:** Sole headless read-only entry point used by LSP, MCP, and CI. Captures immutable `ValidationContext` (source, revision, lookup ports, policy, memoized facts), executes eligible rules, applies suppression/policy/deduplication, and returns `DiagnosticResult` with explicit status & coverage. Never writes to SQLite.
- **System Rules (`rules/system.py`):**
  - `FR-SYS-001` (Error, On): Invalid source syntax in Python, JS, JSON, or `patches.txt` (derived directly from shared parser syntax issues).
  - `FR-SYS-002` (Info, Opt-in): **Framework core file advisory** (renamed cleanly for PoLA) — optional informational banner when viewing/editing files inside core `frappe`/`erpnext` apps in a bench that contains custom apps.

**TDD Cycle:**
1. **Red:** Write `test_registry.py` (OCP category registration, duplicate ID rejection, default severity/enabled checks), `test_service.py` (read-only guarantee, cancellation, partial/unavailable coverage propagation, deterministic sorting/dedup), and `rules/test_system.py` (`FR-SYS-001` across all 4 languages, `FR-SYS-002` opt-in advisory behavior).
2. **Green:** Implement `registry.py`, `runner.py`, `context.py`, `service.py`, and `rules/system.py`.
3. **Refactor:** Verify zero DB/transport imports in `C08`/`C09`; confirm < 2s test run.

---

## Track B (`WP-04-A`) — Lean SQLite v7 + FTS5 Storage & Query Ports (`C05` / `C07`)

### Task 03-B.1 — Split Storage Layer & Lean SQLite v7 + FTS5 Schema (`C05`)

**Files:** `python/frappe_engine/storage/{__init__,sqlite_store,discovery,invalidation,cache_store}.py`, `python/tests/storage/test_sqlite_store.py`

**SRP & Performance Redesign (per [shared-engineering.md §3](../contracts/shared-engineering.md#3-lean-sqlite-storage--indexing-contract-c05)):**
- Break god-file responsibilities out of `bench_graph.py` into focused `storage/` modules:
  - `sqlite_store.py`: Schema v7 (~11 normalized tables + `search_fts` FTS5 virtual table), WAL mode, bounded read-connection pool (max 4 short-lived read transactions), safe migration (rebuild only positively identified extension schema `< 7`; refuse/report unknown future schemas without destructive deletion).
  - `discovery.py`: Bounded directory walker with **`(dev, ino, mtime_ns, size_bytes)` stat fast-path** on warm startup (SHA-256 computed only on stat mismatch, edit/save, or explicit reindex — avoiding 100k-file warm read thrash).
  - `invalidation.py`: `SqliteDependencyStore` implementing `C04`'s `DependencyStore` `Protocol` over the lean 6-kind `dependencies` table (`file`, `doctype`, `symbol`, `hook`, `patch`, `policy`) — strictly preserving `C05 → C04` dependency direction.
  - `cache_store.py`: Lazy diagnostic cache slot reader/writer (`diagnostics_json`, `diagnostics_size <= 1 MiB`, `diagnostics_write_seq`, total cap `512 MiB` with LRU pruning).

**TDD Cycle:**
1. **Red:** Write `python/tests/storage/test_sqlite_store.py` covering schema v7 creation, atomic per-file upsert/delete, FTS5 search, stat fast-path vs content-change detection, safe migration from v6 (rebuild) vs unknown v99 (refuse cleanly), `SqliteDependencyStore` reverse invalidation, diagnostic slot 1 MiB/512 MiB pruning, and concurrent read/write WAL safety.
2. **Green:** Implement the four `storage/` modules.
3. **Refactor:** Verify short-lived read transactions release immediately; run unit + concurrency tests.

### Task 03-B.2 — Typed Overlay-Aware Semantic Query Ports & Consumer Cutover (`C05` / `C07`)

**Files:** `python/frappe_engine/{queries,bench_graph,index,schema_index,schema_merger,hook_index,hooks_evaluator,dep_inspector,site_context}.py`, `python/tests/storage/test_query_ports.py`, `python/tests/storage/test_perf_smoke.py`

**Behavior & Invariants:**
- Expose clean typed query ports in `queries.py` (`get_doctype`, `get_effective_schema`, `search_entities`, `list_children`, `get_symbol`, `get_hooks`, `get_patches`, `get_references`, `get_relationships`) backed by `SqliteStore` + active in-memory editor overlays.
- Active overlays replace all disk contributions for open unsaved buffers on the fly (never persisted to SQLite) and reconcile cleanly on save/close.
- Cut over `bench_graph.py`, `index.py`, `schema_index.py`, `schema_merger.py`, `hook_index.py`, and `dep_inspector.py` to delegate to `storage/` + `queries.py`, retiring all resident full-workspace maps (`BenchSnapshot`, `SnapshotMap`, `TextIndex`, `NameIndex`).
- **Incremental Performance Gate (`SLA-1`, `SLA-2`, `SLA-4`):** Add `test_perf_smoke.py` measuring cold index, warm stat-fast-path start, FTS5 query p95, and memory footprint on a synthetic 2,000-file bench fixture.

**TDD Cycle:**
1. **Red:** Write `test_query_ports.py` (overlay masking disk rows, site-scoped app ordering, keyset pagination without `OFFSET`, absent vs unknown coverage) and `test_perf_smoke.py`.
2. **Green:** Implement `queries.py` and cut over `bench_graph.py` & semantic consumers.
3. **Refactor:** Delete dead resident-map code; run all existing Python tests + new storage/query/perf tests.

---

## Plan 03 Exit Gate

- Track A (`ValidationService`, Policy, Suppression, `FR-SYS-001/002`) and Track B (SQLite v7 + FTS5 + Query Ports) both pass all Tier 1 unit tests and Track B's incremental perf smoke test (`SLA-1`/`SLA-2`).
- Zero `C04 ↔ C05` import cycles; zero resident full-workspace index mirrors.

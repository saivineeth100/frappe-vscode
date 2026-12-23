# Plan 01 — Environment, Source Identity & Leaf Contracts

**Prerequisite:** None · **Components:** `C04`, `C29` · **SLAs:** `SLA-5`, `SLA-8` · **Follows:** [AGENTS.md](../AGENTS.md), [shared-engineering.md](../contracts/shared-engineering.md)
**References (read before coding):** [Source identity & neutral fact dataclasses](../../developer-docs/source-index.md#source-identity-and-authorized-acquisition) · [Security & path boundaries](../../developer-docs/security.md) · [Diagnostic architecture](../../developer-docs/diagnostics/architecture.md) · [Legacy `SourceMap` / `SourceRevision` contract reference](../../plans/plans/01-foundation.md)

Establish the verified local development environment and pure, zero-I/O leaf contracts (`SourceSpan`, `SourceMap`, immutable `SourceRevision`/`AnalysisSource`, guarded byte acquisition, and the pure `DependencyStore` protocol). Every subtask follows strict **Red → Green → Refactor** with immediate unit tests in the same task.

---

## Task 01.1 — `WP-00`: Local Environment & Native Parser Check

**Goal:** Verify the local toolchain before writing code.
- Confirm Python (`3.11`–`3.14`), Node (`22.x`), SQLite (`sqlite3` with FTS5 enabled), `parso==0.8.7`, and native `tree-sitter==0.25.2` + `tree-sitter-javascript==0.25.0` availability on the active interpreter.
- Confirm existing test suites run cleanly (`npm run lint`, `npm run typecheck`, `npm test`, `python -m unittest discover -s python/tests -p "test_*.py"`).
- Check current SQLite cache schema version on disk (reference checkout is schema `6`; no automatic migration during setup).
- **No repository writes.**

---

## Task 01.2 — `WP-01.01`: Lossless `SourceSpan` & `SourceMap`

**Files:** `python/frappe_engine/diagnostics/__init__.py`, `python/frappe_engine/diagnostics/spans.py`, `python/tests/diagnostics/test_spans.py`

**Behavior & Invariants:**
- Immutable half-open Unicode code-point `SourceSpan(start, end)` (`0 <= start <= end <= len(text)`).
- `SourceMap` indexes line starts/ends preserving raw LF, CRLF, and lone CR without text normalization.
- Exact conversions between code-point offsets, UTF-8 byte offsets, and LSP UTF-16 `(line, character)` positions using binary search over precomputed line tables (`O(log L)`).
- **Strict rejection (never clamp):** reject negative, out-of-range, split-CRLF, split-surrogate, or unpaired surrogate inputs with explicit typed errors. Allow empty documents, EOF, and legal zero-width insertion spans.

**TDD Cycle:**
1. **Red:** Write failing unit tests in `python/tests/diagnostics/test_spans.py` covering astral emoji + CRLF round-trips (`a😀b\r\nç`), empty/EOF/trailing newline, combining marks/tabs/lone CR, multiline raw slicing, invalid-span rejection (no clamping), and unpaired surrogate rejection.
2. **Green:** Implement `SourceSpan` and `SourceMap` in `spans.py`.
3. **Refactor:** Ensure zero external imports (pure stdlib leaf) and `O(log L)` lookup; re-run `pytest -q python/tests/diagnostics/test_spans.py`.

---

## Task 01.3 — `WP-01.02`: Pure Dependency Tracking & `DependencyStore` Protocol (`C04` Leaf Fix)

**Files:** `python/frappe_engine/dependency_tracking.py`, `python/frappe_engine/diagnostic_cache.py` (removed), direct callers (`bench_graph.py`, `dep_inspector.py`, `schema_merger.py`, `validator.py`, `lsp_server.py`), `python/tests/test_dependency_tracking.py`

**SOLID Fix:** Keeps `C04` strictly I/O-free (resolving the `C04 ↔ C05` circular dependency):
- Move `depend_on`, `collect_inputs`, and `input_signature` atomically from `diagnostic_cache.py` to `dependency_tracking.py`, updating all direct imports in the same commit with no compatibility alias.
- Define the lean 6-kind `DependencyKind` enum (`file`, `doctype`, `symbol`, `hook`, `patch`, `policy`), immutable `DependencyObservation(kind, key, state, signature)`, and a pure `DependencyStore(Protocol)` interface (implemented later by `SqliteDependencyStore` in `C05` during Plan 03-B).

**TDD Cycle:**
1. **Red:** Write `python/tests/test_dependency_tracking.py` testing `ContextVar` isolation across nested/exception scopes, deduplication, present/absent/unknown observation states, and zero imports of `sqlite3`/`bench_graph`.
2. **Green:** Relocate and implement `dependency_tracking.py`; remove `diagnostic_cache.py`; update direct callers.
3. **Refactor:** Re-run new unit tests + existing engine/validator regression tests.

---

## Task 01.4 — `WP-01.03`: Neutral Source Revision & Diagnostic Contracts

**Files:** `python/frappe_engine/models.py`, `python/frappe_engine/diagnostics/models.py`, `python/tests/diagnostics/test_models.py`

**Behavior & Invariants:**
- In `models.py` (`C04`): define frozen `slots=True` `DiskRevision` (incl. `dev`, `ino`, `mtime_ns`, `size_bytes`, `byte_digest`, `text_digest`), `BufferRevision` (`document_instance`, `editor_version`, `change_generation`, `text_digest`), `SnippetRevision`, `CandidateRevision`, and `AnalysisSource`.
- In `diagnostics/models.py` (`C29`): define `DiagnosticFinding`, `DiagnosticResult`, `ValidationStatus` (`complete`, `partial`, `failed`, `rejected`, `not_applicable`, `cancelled`, `stale`), `CoverageInfo`, `RuleSpec`, and clean typed category evidence dataclasses (no transport/LSP types; legacy `DiagnosticItem` remains intact until Plan 06 cutover).

**TDD Cycle:**
1. **Red:** Write `python/tests/diagnostics/test_models.py` verifying immutability, equality/hashing semantics (equal text ≠ equal revision identity), validation status transitions, and zero LSP/storage imports.
2. **Green:** Implement models in `models.py` and `diagnostics/models.py`.
3. **Refactor:** Verify clean separation between `C04` (source models) and `C29` (diagnostic models) and run unit tests.

---

## Task 01.5 — `WP-01.04`: Guarded Bounded Source-Byte Acquisition

**Files:** `python/frappe_engine/security.py`, `python/tests/test_security_reads.py`

**Behavior & Invariants:**
- Factor a single reusable `read_authorized_bytes(path, roots, max_bytes=2_000_000)` primitive in `security.py`:
  - Requires non-empty authorized `roots`; rejects path traversal, symlinks escaping roots, secret-bearing denylisted paths (`.env`, `site_config.json`, private keys), non-regular files, and files exceeding `max_bytes` (`SLA-5`).
  - Performs single bounded read returning exact `(bytes, stat_identity, sha256_digest)` and strict UTF-8 decode helper for diagnostic capture (rejecting invalid UTF-8 rather than silently replacing bytes), while preserving existing tolerant `safe_read_text` behavior for legacy callers.

**TDD Cycle:**
1. **Red:** Write `python/tests/test_security_reads.py` covering authorized reads, exact 2,000,000-byte boundary (inclusive pass, +1 byte reject), symlink escape, denylisted secret file, empty roots rejection, and strict UTF-8 decode errors.
2. **Green:** Implement guarded byte-acquisition helper in `security.py`.
3. **Refactor:** Deduplicate path-checking logic inside `security.py` and run `test_security_reads.py` + `test_bench_engine.py` security regressions.

---

## Plan 01 Exit Gate

- All Tier 1 unit tests (`test_spans.py`, `test_dependency_tracking.py`, `test_models.py`, `test_security_reads.py`) written test-first and passing in < 2s.
- Existing Python/TS suites remain green (`python -m unittest discover -s python/tests -p "test_*.py"`).
- `C04` and `C29` have zero imports of SQLite, parsers, diagnostics orchestration, or transports.

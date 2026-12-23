# Plan 02 — Shared Parsers, Facts & Versioned Registry (`F021`, `F083`)

**Prerequisite:** Plan 01 · **Components:** `C06`, `C07`, `C08` · **SLAs:** `SLA-2`, `SLA-3`, `SLA-5` · **Features:** `F021` (unblocked), `F083`
**References (read before coding):** [Shared parser & fact contracts](../../developer-docs/source-index.md#shared-parser-contracts) · [Versioned API & hooks registry](../../developer-docs/registry.md) · [Registry maintenance](../../developer-docs/registry-maintenance.md) · [Native `tree-sitter` wheel matrix](../../developer-docs/release-procedure.md#dependencies-and-supported-platforms) · [Golden test fixtures](../../plans/test-inputs/) · [Semgrep fixture manifest](../../plans/tracking/upstream-fixture-manifest.csv) · [Legacy parser & fact contract details](../../plans/plans/02-parsers-and-index.md)

Provide one shared parse per captured source identity across Python, JavaScript, JSON, `patches.txt`, and `hooks.py`, unify the versioned API/hooks registry as the authoritative method inventory (`F021` + `F083`), and expose memoized request-local fact providers consumed identically by diagnostics, editor intelligence, MCP, and CI.

---

## Task 02.1 — Native JS Parser Bootstrap (`tree-sitter`)

**Files:** `python/lsp_common/native_bundle.py`, `python/frappe_engine/js_analyzer.py`, `python/tests/test_js_parser_bootstrap.py`

**Behavior & Invariants:**
- Load platform-appropriate `tree-sitter==0.25.2` + `tree-sitter-javascript==0.25.0` from `bundled/native/` (or dev venv) before any JS analyzer import.
- Replace legacy regex/token heuristics in `js_analyzer.py` with a single Tree-sitter AST visitor producing `JSScan` facts (form handlers, `frappe.call`/`xcall`/`frm.call`, `frappe.db.*`, `cur_frm`, child-table handlers, translations, comments) with exact Unicode code-point spans via `SourceMap`.
- **PoLA graceful degradation:** If native wheels are unavailable for the user's Python ABI (e.g., unsupported PyPy/Python 3.10), return typed `FactStatus.UNAVAILABLE` with an explicit actionable reason code so the host surfaces one clear notification rather than crashing or silently returning clean results.
- Retain bounded prepared JS cache (max 8 entries) and `<= 2s` parse guard (`SLA-3`).

**TDD Cycle:**
1. **Red:** Write `test_js_parser_bootstrap.py` covering Tree-sitter AST extraction (`frappe.ui.form.on`, `frappe.call` object/positional, `frappe.xcall`, nested template literals, comments, astral UTF-16 spans) and simulated unavailable native wheel returning `FactStatus.UNAVAILABLE`.
2. **Green:** Implement `native_bundle.py` and migrate `js_analyzer.py` to Tree-sitter AST extraction.
3. **Refactor:** Remove dead legacy regex scanners; verify existing `test_static_analysis.py` and `test_semantic_tokens.py` stay green.

---

## Task 02.2 — Ordered `patches.txt` Grammar & Strict Positional JSON Parser

**Files:** `python/frappe_engine/patches.py`, `python/frappe_engine/diagnostics/facts/json.py`, `python/tests/test_patches_grammar.py`, `python/tests/diagnostics/test_json_facts.py`

**Behavior & Invariants:**
- `patches.py` (`C06`): deterministic line parser preserving order, `[pre_model_sync]`/`[post_model_sync]` sections, legacy sectionless files, inline `execute:` expressions, duplicate entries, comments, suffix keys, and exact `SourceSpan` per entry (replacing set-based handling).
- `facts/json.py` (`C08`): strict position-aware recursive-descent JSON parser preserving duplicate object keys, raw/decoded string maps, and reversible source-span extraction for recognized embedded JS (`eval:` expressions, `depends_on`, `mandatory_depends_on`, `read_only_depends_on`) and encoded link-filter JSON. Rejects malformed escapes/unpaired surrogates cleanly.

**TDD Cycle:**
1. **Red:** Write unit tests for `patches.py` (mixed phases, legacy plain file, duplicates, inline `execute:`, comments, CRLF/BOM, invalid section headers) and `facts/json.py` (duplicate keys, nested spans, escaped `eval:` reversible offsets, malformed JSON syntax errors).
2. **Green:** Implement `patches.py` and `facts/json.py`.
3. **Refactor:** Ensure zero shared mutable state and bounded memory (`SLA-5`).

---

## Task 02.3 — Versioned Registry Qualification & Unblocking `F021` (`F083`, `F021`)

**Files:** `python/frappe_engine/registry/{types,constants,py_core,py_db,py_doc,py_client_perms,py_runtime_utils,js_apis,hooks,resolver}.py`, `python/frappe_engine/registry/versions/{__init__,v15,v17}.py`, `python/tests/test_versioned_registry.py`

**Behavior & Invariants (`F021` unblocked + `F083`):**
- Establish `python/frappe_engine/registry/` as the **single authoritative method & hook specification** for both editor completion (`F021`) and diagnostics — retiring the artificial missing-file blocker.
- Verify bidirectional version deltas (`v16` baseline ↔ `v15` ↔ `v17`), `frappe-vscode.frappeVersion` precedence (`explicit setting → FRAPPE_VERSION env → detected apps/frappe version → baseline 16`), deprecation/removal tombstones, aliases (`propagate_to_aliases`), and `ArgRole` metadata (Single DocTypes, child tables, kwargs, `returns_doc`, `is_commit`, `n_plus_one_in_loop`, `require_whitelist`).
- Distinguish diagnostic version qualification (unknown version withholds version-specific rules rather than guessing) from editor clamping (`reg.clamped`).

**TDD Cycle:**
1. **Red:** Expand `test_versioned_registry.py` with tests for v15/v16/v17 method/kwarg/hook deltas, `frappeVersion` resolution precedence, alias propagation, and complete inventory consistency checks across Python, Document (`doc.*`), and JS specs.
2. **Green:** Complete any missing Frappe v15/v16 API/hook/event entries and version metadata.
3. **Refactor:** Ensure immutable `MappingProxyType` + `@lru_cache` lookups with zero per-request allocation.

---

## Task 02.4 — Shared Request-Local Fact Providers (`C06` / `C08`)

**Files:** `python/frappe_engine/python_source.py`, `python/frappe_engine/parso_analyzer.py`, `python/frappe_engine/diagnostics/facts/{__init__,python,javascript,hooks,translations,comments}.py`, `python/tests/diagnostics/test_facts.py`

**Behavior & Invariants:**
- Define generic `FactResult[T](status, value, issues, uncertain_spans)` (`COMPLETE`, `PARTIAL`, `UNAVAILABLE`, `NOT_APPLICABLE`).
- Build memoized request-local fact providers over a single captured parse:
  - `PYTHON` (`parso` 0.8.7 CST, scoped bindings, calls, loops, controller/method context, decorators, `self`/`doc` types, bounded 64 entries / 1M chars cache)
  - `JAVASCRIPT` (Tree-sitter `JSScan` projection)
  - `JSON` & `EMBEDDED_JS` (from Task 02.2)
  - `PATCHES` (from Task 02.2)
  - `HOOKS` (static `hooks.py` AST projection with exact spans & opacity markers, reusing `hooks_evaluator.py`)
  - `TRANSLATIONS` (Python `_()` and JS `__()` extraction with format/concatenation spans)
  - `COMMENTS` (Python/JS/`patches.txt` comments for inline suppressions)
- Golden fixture smoke check: verify all read-only fixtures in `plans/test-inputs/` parse cleanly through the shared fact providers.

**TDD Cycle:**
1. **Red:** Write `python/tests/diagnostics/test_facts.py` verifying memoization (parse invoked once per request), `PARTIAL`/`UNAVAILABLE` propagation, scoped Python bindings, hook spans/opacity, translation extraction, and comment spans.
2. **Green:** Implement fact providers and connect `python_source.py`/`parso_analyzer.py`.
3. **Refactor:** Verify lower `C06` modules never import `diagnostics.*`; run full Plan 02 unit suite.

---

## Plan 02 Exit Gate

- `tree-sitter` JS AST, `parso` Python CST, positional JSON, ordered `patches.txt`, and `VersionedRegistry` (`F021`, `F083`) all pass Tier 1 unit tests (< 2s).
- Zero regex fallback in `js_analyzer.py`; clean `UNAVAILABLE` degradation tested.
- `developer-docs/registry.md` and `docs/editor-intelligence.md` reflect the registry-backed `F021` contract.

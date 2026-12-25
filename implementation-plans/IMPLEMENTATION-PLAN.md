# Frappe VS Code — Implementation Plan

Clean, TDD-first, SOLID implementation roadmap covering **100% of product features (`F001`–`F087`)**, all **86 diagnostic rules across 14 categories**, all **55 quick actions**, and full bidirectional parity with `docs/` and `developer-docs/`.

- **Agent rules & TDD workflow:** [AGENTS.md](AGENTS.md) (and root [../AGENTS.md](../AGENTS.md))
- **Component boundaries, SQLite schema, effect tiers & 8 SLAs:** [contracts/shared-engineering.md](contracts/shared-engineering.md)
- **Live execution & feature-to-doc traceability:** [TRACKER.md](TRACKER.md)
- **Detailed technical contracts (DRY — referenced, not duplicated here):**
  - **Rule predicates, 97 branches (5 mandatory `FR-SYS-001` + 92 ordinary), false-positive guards & Frappe v15/v16 citations:** [`../developer-docs/diagnostics/rules/`](../developer-docs/diagnostics/rules/doctype.md) (all 14 categories; see index in [developer-docs/diagnostics/README.md](../developer-docs/diagnostics/README.md))
  - **All 55 quick-action eligibility & safety specs:** [developer-docs/diagnostics/quick-actions.md](../developer-docs/diagnostics/quick-actions.md)
  - **Dataclasses, validation lifecycle, policy, protocols, CI NDJSON & wheel matrix:** [source-index.md](../developer-docs/source-index.md), [validation.md](../developer-docs/diagnostics/validation.md), [configuration.md](../developer-docs/diagnostics/configuration.md), [protocols.md](../developer-docs/protocols.md), [ci-validation.md](../developer-docs/ci-validation.md), [release-procedure.md](../developer-docs/release-procedure.md)
  - **Reconstructed ASCII UI wireframes & keyboard/state layouts:** retained in legacy [plans/plans/07-bench-and-site.md](../plans/plans/07-bench-and-site.md), [08-editor-and-scaffolds.md](../plans/plans/08-editor-and-scaffolds.md), and [09-workbench-and-ai.md](../plans/plans/09-workbench-and-ai.md) (linked directly inside Plans 07–09)
  - **Golden test fixtures, Semgrep-to-`FR-*` manifest & VCP compatibility clauses:** [`../plans/test-inputs/`](../plans/test-inputs/), [upstream-fixture-manifest.csv](../plans/tracking/upstream-fixture-manifest.csv), and [current-vcp-clauses.csv](../plans/tracking/current-vcp-clauses.csv)

---

## 1. Ten-Plan Overview

| Plan | File | Scope | Parallelizability | Feature IDs Covered |
|---:|---|---|---|---|
| **01** | [01-foundation.md](plans/01-foundation.md) | Environment, `SourceSpan`/`SourceMap`, neutral models, guarded reads, pure `DependencyStore` protocol | Root prerequisite | Infrastructure (`WP-00`, `WP-01`) |
| **02** | [02-parsers-and-index.md](plans/02-parsers-and-index.md) | Shared parsers (Parso, Tree-sitter JS, JSON, `patches.txt`), Versioned Registry & unblocked `F021`, request-local fact providers | After Plan 01 | `F021`, `F083` (`WP-02`) |
| **03** | [03-engine-and-storage.md](plans/03-engine-and-storage.md) | **Track A:** `ValidationService`, Policy, Suppression, `FR-SYS-001/002`<br>**Track B:** Lean SQLite v7 + FTS5 store, stat fast-path, overlays, query ports | **Track A & Track B run in parallel** after Plan 02 | `F017` storage (`WP-03`, `WP-04-A`) |
| **04** | [04-diagnostic-rules.md](plans/04-diagnostic-rules.md) | All 13 non-system diagnostic rule categories (84 rules; 86 total with Plan 03) via OCP self-registering modules | **All 13 categories run in parallel** after Plan 03 | `F035`, `F037` (`WP-R01`–`WP-R13`) |
| **05** | [05-prospective-and-actions.md](plans/05-prospective-and-actions.md) | Targeted prospective overlay proof (`WP-04-B`) & all 55 quick-action planners (`WP-05`) returning standard `CodeAction` / `WorkspaceEdit` | After Plan 04 | `F017`, `F049`–`F061` |
| **06** | [06-diagnostics-integration.md](plans/06-diagnostics-integration.md) | LSP/MCP diagnostics cutover, native `CodeAction`/`fixAllDiagnostics`, cache commands, Headless CI (`F078`), native packaging & Semgrep parity | After Plan 05 | `F078`, `F086` (`WP-06`, `WP-07`) |
| **07** | [07-bench-and-site.md](plans/07-bench-and-site.md) | Shared Host Core (`S01`–`S03`), Bench/Site/App lifecycle, Dashboard, Site Switcher, LSP app toggles, Backup/Restore/Clone, Core commands | After Plan 03-B & Plan 06 (`S01`–`S03` first) | `F001`–`F004`, `F006`–`F007`, `F009`–`F014`, `F075`, `F084`, `F087` |
| **08** | [08-editor-and-scaffolds.md](plans/08-editor-and-scaffolds.md) | Autocomplete, Semantic Highlighting, Hover/Sig/Inlays/Outline, Navigation, Rename-Impact Preview, Static SQL Preview (`F068`), Translations, Jinja, Native Snippets (`F022`–`F033`), Multi-file Scaffolds | **Parallel with Plans 07 & 09** after `S01`–`S03` | `F005`, `F018`–`F034`, `F036`, `F038`–`F044`, `F068`, `F071`–`F073`, `F076`, `F079`, `F081`, `F082` |
| **09** | [09-workbench-and-ai.md](plans/09-workbench-and-ai.md) | **Track A:** Explorer, Desk Quick-Open, CodeLens, Inspector, Graph, Reports<br>**Track B:** Native Testing, `debugpy`, Structured Logs<br>**Track C:** Live-Site Workbench, AI/MCP & Chat Skills | **Tracks A, B, C run in parallel** after `S01`–`S03` | `F008`, `F015`–`F016`, `F045`–`F048`, `F062`–`F067`, `F069`–`F070`, `F074`, `F077`, `F080`, `F085` |
| **10** | [10-final-release.md](plans/10-final-release.md) | Final docs parity verification, cross-platform VSIX packaging, release verification & sign-off | After Plans 06–09 | Documentation & Release Gates |

---

## 2. True Dependency DAG (No Artificial Waterfall)

```mermaid
flowchart TD
  P01["Plan 01: Foundation & Leaf Contracts"] --> P02["Plan 02: Parsers, Facts & Versioned Registry (F021, F083)"]
  P02 --> P03A["Plan 03-A: Validation Engine, Policy & FR-SYS"]
  P02 --> P03B["Plan 03-B: Lean SQLite + FTS5 Store & Query Ports"]
  P03A --> P04["Plan 04: 13 Diagnostic Rule Categories (Parallel OCP)"]
  P03B --> P04
  P04 --> P05["Plan 05: Prospective Proof & 55 Quick Actions"]
  P05 --> P06["Plan 06: LSP/MCP Cutover, Cache Cmds (F086) & Headless CI (F078)"]
  P03B --> S["Plan 07-S: Shared Host Core (S01 Session, S02 Effects, S03 Webview)"]
  P06 --> S
  S --> P07["Plan 07: Bench, Sites, Apps & Toggles (F001–004/006–007/009–014/075/084/087)"]
  S --> P08["Plan 08: Editor, Semantic Tokens, Jinja, Static SQL (F068) & Snippets/Scaffolds"]
  S --> P09A["Plan 09-A: Explorer, CodeLens, Inspector, Graph & Reports"]
  S --> P09B["Plan 09-B: Native Testing, Debug & Logs"]
  S --> P09C["Plan 09-C: Live-Site Workbench, AI/MCP & Chat Skills"]
  P07 --> P10["Plan 10: Docs Closure, Packaging & Final Release"]
  P08 --> P10
  P09A --> P10
  P09B --> P10
  P09C --> P10
```

---

## 3. Key Architectural Improvements Baked Into This Plan

1. **Performance:** Lean ~11-table SQLite v7 + built-in **FTS5** (eliminating 25-table manual n-gram bloat), `(dev, ino, mtime_ns, size)` warm-start stat fast-path (no mandatory 100k warm SHA-256 reads), short-lived pooled read transactions, mandatory `retainContextWhenHidden: false` webviews, and incremental per-plan perf gates.
2. **KISS & YAGNI:** Standard LSP `CodeAction` + `WorkspaceEdit` (`ChangeAnnotation.needsConfirmation` for risky/multi-file edits) working out of the box (replacing the 5-RPC + 6-all-false capability-flag state machine and `C31` inode protocol); native `contributes.snippets` JSON for `F022`–`F033` (1 cohesive task instead of 12); lean 6-kind dependency graph.
3. **DRY:** One authoritative contract in [shared-engineering.md](contracts/shared-engineering.md), one tracker in [TRACKER.md](TRACKER.md), zero copy-pasted boilerplate across plans, and retired duplicate legacy docs removed from `docs/`.
4. **SOLID & SoC:** Fixed `C04 ↔ C05` cycle via `DependencyStore` `Protocol` in `C04`; modular TS feature registrars and split Python storage modules; OCP self-registering diagnostic categories; `F068` Static SQL Preview moved to Editor Intelligence (`C12`/`C07`); per-domain Extension Host test suites.
5. **PoLA:** Quick fixes and `New Patch` work out of the box; `set_single_value` on regular DocTypes routed under `FR-DT-006` (write rule); `FR-SYS-002` named *"Framework core file advisory"*; `diagnostics.enabled: false` disables extension diagnostics cleanly; routine non-destructive commands (`clear-cache`, `build`) run directly while destructive/mutating operations confirm explicitly; ~20 cohesive top-level commands + Quick Menu instead of 56.
6. **Strict TDD:** Every single task specifies Red (failing unit/contract tests first) → Green (minimal clean implementation) → Refactor → Outer Verification, with zero deferred unit tests.

---

## 4. Definition of Done (Every Plan & Final Release)

- All Tier 1 unit/contract tests written test-first and passing in < 2s.
- All applicable Tier 2 integration, LSP/MCP transport, per-domain host, and domain performance checks passing (or environment-blocked cells explicitly documented, never faked).
- Zero circular dependencies, zero lint/type errors (`npm run lint`, `npm run typecheck`, `python -m compileall -q python`), and zero undocumented commands, settings, rules, quick actions, or MCP tools across `docs/` and `developer-docs/`.
- [TRACKER.md](TRACKER.md) updated with exact status and verification evidence.

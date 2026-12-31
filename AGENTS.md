# Frappe VS Code - Agent Coding Instructions

All coding agents working in this repository MUST follow these rules alongside the contributor architecture and contracts in [developer-docs/architecture.md](developer-docs/architecture.md), [developer-docs/source-index.md](developer-docs/source-index.md), and [developer-docs/dev.md](developer-docs/dev.md).

## Non-Negotiable Engineering Principles

1. **Test-Driven Development (TDD - Red → Green → Refactor):**
   - Write failing unit/contract tests **before** writing production code for every behavior, edge case, and error path.
   - Never defer unit tests for a module to a later milestone.
   - Keep an **inner fast TDD loop (< 2s)** using pure Python (`pytest`/`unittest`) and Node (`node --test`) unit tests with in-memory/temp fixtures, separate from the **outer verification loop** (LSP/MCP transport, VS Code Extension Host, Frappe bench integration, and performance benchmarks).
   - **VS Code E2E suite lifecycle (`useE2eLifecycle`):** Every E2E suite under `typescript/test/e2e/suite/<feature>/*.e2e.test.ts` MUST declare top-level Mocha `suite(...)` and `test(...)` blocks (never hide `suite`/`test` inside a custom base class, which breaks `ms-vscode.extension-test-runner` static discovery) and register shared setup/cleanup via `const ctx = useE2eLifecycle(options?)` from `../_helpers`. Never hand-roll `suiteSetup`, `suiteTeardown`, or `workbench.action.closeAllEditors` in individual E2E files — pass `{ withWebServer, afterAll }` to `useE2eLifecycle` so activation, optional `bench serve`, and dirty-editor/resource cleanup always run (even on test failures) and Debug mode closes cleanly. Enforced by `typescript/test/testing/e2eLifecycleContract.test.ts`.
   - **Pre-PR CI parity gate:** Before opening or updating a PR, run the shared `noxfile.py` checks (`python -m nox -s lint` and `python -m nox -s tests`, covering ESLint, all 4 `tsc` projects, Prettier `format-check`, Python `compileall`, `build/verify_package.py`, `build/verify_docs.py`, `npm test`, and Python `pytest`).
2. **KISS & YAGNI:**
   - Use standard VS Code APIs (`CodeAction`, `WorkspaceEdit` with `ChangeAnnotation.needsConfirmation`, `contributes.snippets`, native `TreeView`, native `TestController`) rather than inventing custom RPC state machines or capability-flag gates.
   - Do not add speculative abstractions, unused flags, duplicate services, or legacy compatibility aliases.
3. **DRY:**
   - Maintain a single source of truth for schemas, diagnostic rules, API registry entries, and documentation.
   - Never duplicate contracts, boilerplate, or documentation pages across `docs/` and `developer-docs/`.
4. **SOLID & Separation of Concerns (SoC):**
   - **Strict unidirectional dependencies:** Lower layers (`C04` source/models/security/dependency protocols, `C05` SQLite store, `C06` parsers/registry) MUST NEVER import higher layers (diagnostics, LSP, MCP, UI). Never introduce `C04 ↔ C05` cycles.
   - **Single Responsibility (SRP):** Keep composition roots (`typescript/src/extension.ts`, `python/lsp_server.py`) thin; register features via modular domain registrars and split large storage/engine concerns into cohesive modules.
   - **Open/Closed (OCP):** Each diagnostic rule category registers itself via its own module (`rules/<category>.py`) and per-category fixture file so adding rules never causes shotgun surgery across shared files.
   - Keep static analysis features (including Static SQL Preview `F068`) strictly separate from live-site execution (`C15`/`C23`).
5. **Principle of Least Astonishment (PoLA):**
   - Quick fixes, snippets, and scaffolds work out of the box with standard VS Code UX (never hidden behind `false`-by-default capability flags).
   - Reserve confirmation dialogs for **destructive or mutating operations** (`drop-site`, `restore`, `clone`, `migrate`, `bench execute`, HTTP workbench requests, notebook execution); run routine non-destructive dev commands (`bench clear-cache`, `bench build`) directly against the visible active site.
   - Keep diagnostic rule names, categories, and switches honest (`set_single_value` write misuse belongs in `FR-DT-006`, `FR-SYS-002` is clearly labeled as an advisory, and `frappe-vscode.diagnostics.enabled: false` disables extension diagnostics).
   - Keep the Command Palette clean (~20 cohesive top-level commands + Quick Menu + contextual menus).
6. **Performance:**
   - Use the single normalized **SQLite + FTS5** index with a **`(dev, ino, mtime_ns, size)` stat fast-path** (verifying SHA-256 on stat mismatch, save, or explicit reindex - never hashing 100k unchanged files on warm startup).
   - No full-workspace resident mirrors, no `retainContextWhenHidden: true` webviews (use `getState`/`setState`), bounded read pools with short-lived transactions, bounded subprocess/log rings, and per-milestone performance checks.
7. **Security & Authorization:**
   - Never `import frappe` or execute workspace code during static analysis.
   - Never store plaintext secrets in caches, logs, telemetry, or command history; redact before buffering.
   - Live reads and effects require explicit user intent and active host/site/principal verification; never auto-retry mutating effects.
8. **Documentation Parity Gate:**
   - Any change to a feature, command, setting, diagnostic rule, quick action, or MCP tool MUST update its single owning `docs/` (user) and `developer-docs/` (contributor) file in the same change.
   - Preserve existing comments/docstrings unrelated to your changes and explain non-obvious invariants, concurrency/transaction guards, and security choices beside the code.
9. **Control Flow & Shared Constants:**
   - **Never nest more than 3 `if` levels** - flatten with early returns, guard clauses, or cohesive helper functions.
   - **Use enums (`StrEnum` in Python, string enums/unions in TypeScript)** instead of repeating the same string literals across multiple places, and prefer `match`/`case` (or `switch` / mapping dispatch) over long `if`/`elif` chains on enums.

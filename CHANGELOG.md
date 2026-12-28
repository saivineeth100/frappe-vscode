# Change Log

All notable changes to **Frappe Framework Support for VS Code** are documented in this file.

## [Unreleased]

### Added
- **Frappe Test Management (`FrappeTestController`):** Enhanced static test discovery (custom `*TestCase`/`*TestSuite`/`BaseTest*` bases, transitive same-file subclasses, multi-line class headers, `async def test_*`, and exact `@parameterized.expand` runtime names), runnable **App → Module → File → Class → Method → Case** hierarchy with a Testing view toolbar toggle (**Group by Module** / **Flat File List**), version-aware (`v14`/`v15`/`v16+`) CLI selector planning (`--app`, `--module-def`, v16 `--module-list-path`, `--module`, `--case`, `--test`), JUnit XML + version-aware `--verbose` text result parsing with failure peek line locations, live redacted output streaming, `frappe-vscode.runAppTests` + Quick Menu Testing shortcuts, and fixed `--case`/`--test` `debugpy` test selectors.
- **Reusable VS Code-themed approval dialog (`requestThemedApproval`):** Replaced native OS `modal: true` Tier-2 confirmation dialogs with a centered VS Code-themed transient Webview approval card (full command & context preview, Enter/Esc keyboard shortcuts, auto-closing on decision) for bench operations, test runs, `allow_tests` site enablement, and test debugging.

### Changed
- Redesigned the **Frappe Bench Dashboard** (`frappe-vscode.showBenchDashboard`) as a 6-tab React management console (`Overview`, `Sites`, `Apps`, `Processes`, `Maintenance`, `Health`) with inline forms (New Site, Backups verify/restore/clone, New App, Get App, Reload Doc, Export Fixtures), explicit per-site actions, live validation, non-blocking refreshes with draft persistence, Tier-2 confirmation markers, and a collapsible Recent Activity strip, backed by a shared `BenchWorkflows` service also used by Command Palette QuickPick commands.

## [0.1.0]

### Added
- Full 88-rule canonical `FR-*` static diagnostic catalog across 15 categories (102 branches = 5 mandatory `FR-SYS-001` + 97 ordinary, 50 unique upstream Semgrep selectors across 50 assignments), 56 native VS Code quick actions (`frappe.fix.*`), prospective candidate overlay proof, and 3-action Manual Fix All (`Fix All Safe Local Diagnostics`).
- Lean SQLite v7 + FTS5 semantic index (`SqliteStore`, `SemanticQueryService`, `DiagnosticCacheStore` with LRU pruning, `SqliteDependencyStore` with partition-aware invalidation) and cache management commands (`Reindex Bench Cache`, `Clear Diagnostic Cache`, `Show Index Statistics`).
- Headless read-only CI validation CLI (`python/validate_ci.py`, NDJSON schema v1), MCP validation cutover (`validate_frappe_file`), paginated `frappe/get_data`, native Tree-sitter JS wheel layout alignment (`v15.py` delta + `v17.py` forward-hop scaffold), and strict AST layer-boundary / security read enforcement.

- Shared VS Code host core (`SessionManager`, `WatcherBatcher`, `ProtocolClient`), tiered `EffectGateway` with per-bench conflict locks and secret redaction, `WebviewSession`/`WebviewRegistry` (`retainContextWhenHidden: false`), and thin modular `extension.ts` composition root.
- Bench, site, app, and configuration workflows: Site Switcher, Environment Health Check, Bench Dashboard (`frappe-vscode.showBenchDashboard`), Server Control, Site Backup/Restore/Clone, New App Wizard, Save Nudges, Interactive Console, and per-workspace/per-site LSP app toggles.
- Editor intelligence and scaffolding: registry-backed DocType/field/hook/patch completion & navigation, Static SQL Preview (`frappe-vscode.previewStaticSql`), Read-Only Rename-Impact Preview (`frappe-vscode.previewRenameImpact`), Jinja template context (`F042`–`F044`), source translation catalogue tooling, native declarative `contributes.snippets` (`F022`–`F033`), and previewed multi-file scaffolds (`newPatch`, `newWhitelistedApi`, `newScheduledJob`, `generateTypeScriptInterface`, `generateFixturesSnippet`).
- Explorer, Inspector, Testing, Debugging, Logs & Live-Site Workbench: native `frappe_explorer` TreeView, Desk Quick-Open, 5-tab DocType Inspector, CodeLens `bench execute` & effective execution chain, report source catalogue, native `TestController`, one-click `debugpy` helpers, bounded multi-process log ring (`streamBenchLogs`), `.frappenb` Site Notebook, Quick Record Peeker, Live vs. Workspace Diff, and Endpoint HTTP Workbench.
- Automated documentation parity, link/anchor/registry verification (`build/verify_docs.py`), and hardened VSIX allowlist verification (`build/verify_package.py`).

### Known Verification Scope
- Native Tree-sitter wheel loading and headless VS Code Extension Host E2E tests are verified on `linux-x64` (`xvfb-run`). Cross-compiled non-`linux-x64` platform VSIX targets (`linux-arm64`, `darwin-arm64`, `darwin-x64`, `win32-x64`, `win32-arm64`) are verified for archive presence and SHA-256 integrity during release packaging, while runtime native-wheel execution and interactive desktop GUI walkthroughs on macOS/Windows/ARM64 remain unprobed (`staged_unprobed`/`unverified`) until run on native OS runners.

## [0.0.2]

### Added
- Pure-Python static Frappe engine (`parso`, SQLite WAL cache, zero runtime `import frappe`) and versioned Frappe API & hooks registry (`v15`/`v16`).
- Embedded localhost Streamable HTTP MCP server (`10` tools, `3` resources, `3` prompts), `Copy / Generate MCP Config`, and bundled VS Code Chat Skills & Instructions with `Sync AI Agent Skills to Workspace`.
- Semantic highlighting layered safely on Pylance/JS (`frappeDocType`, `frappeField`, `frappeEndpoint`, `frappeHook` + `frappeCustom`, `frappeWhitelisted`, `frappeGuest`).
- Per-workspace and per-site LSP app toggles (`configureWorkspaceLspApps`, `configureSiteLspApps`), DocType relationship graph, native Test Explorer foundation, Bench task commands, log streaming, and initial scaffolds.
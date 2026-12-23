# Plan 07 — Shared Host Core (`S01`–`S03`), Bench, Sites, Apps & Toggles

**Prerequisite:** Plan 03-B & Plan 06 (`S01`–`S03` unblock Plans 07, 08, and 09 in parallel) · **Components:** `C01`, `C02`, `C05`, `C16`, `C18`, `C20` · **SLAs:** `SLA-3`, `SLA-4`, `SLA-7`, `SLA-8` · **Features:** `F001`–`F004`, `F006`–`F007`, `F009`–`F014`, `F075`, `F084`, `F087`
**References (read before coding):** [Architecture & session lifecycle](../../developer-docs/architecture.md) · [Security & effect boundaries](../../developer-docs/security.md) · [Bench & Explorer contracts](../../developer-docs/bench-and-explorer.md) · [Tiered Effect Safety](../contracts/shared-engineering.md#4-tiered-effect-safety--native-action-contract-c16--c17--c19)
**Reconstructed UI wireframes & keyboard/state specs (DRY — retained in legacy Plan 07):** [Shared webview shell](../../plans/plans/07-bench-and-site.md#ui-layout-and-interaction-implementation--shared-presentation-lifecycle) · [Site Switcher](../../plans/plans/07-bench-and-site.md#ui-layout-and-interaction-implementation--editor-context-switcher) · [Health Check](../../plans/plans/07-bench-and-site.md#ui-layout-and-interaction-implementation--health-check-projection) · [New/Drop Site](../../plans/plans/07-bench-and-site.md#ui-layout-and-interaction-implementation--newdrop-site-and-host-mapping-previews) · [Dev/Maintenance Mode](../../plans/plans/07-bench-and-site.md#ui-layout-and-interaction-implementation--scoped-mode-controls) · [Server Control](../../plans/plans/07-bench-and-site.md#ui-layout-and-interaction-implementation--bench-process-controls) · [App Lifecycle](../../plans/plans/07-bench-and-site.md#ui-layout-and-interaction-implementation--application-lifecycle-presentation) · [Maintenance Preview](../../plans/plans/07-bench-and-site.md#ui-layout-and-interaction-implementation--maintenance-recipe-preview) · [Interactive Console](../../plans/plans/07-bench-and-site.md#ui-layout-and-interaction-implementation--interactive-console) · [Bench Dashboard (`F010`)](../../plans/plans/07-bench-and-site.md#ui-layout-and-interaction-implementation--bench-management--control-panel) · [Save Nudges](../../plans/plans/07-bench-and-site.md#ui-layout-and-interaction-implementation--advisory-save-nudges) · [New App Wizard](../../plans/plans/07-bench-and-site.md#ui-layout-and-interaction-implementation--new-app-wizard) · [Backup/Restore/Clone](../../plans/plans/07-bench-and-site.md#ui-layout-and-interaction-implementation--backup-restore-and-clone)

Build the thin, modular VS Code host foundation first (`S01`–`S03`), then deliver cohesive Bench, Site, App, and workspace-configuration workflows following **Tiered Effect Safety** (PoLA) and a clean Command Palette footprint.

---

## Shared Host Core (`S01`–`S03` — Prerequisite for Plans 07, 08, 09)

### Task 07.1 — `S01`: Host Composition Root & Session Lifecycle (`C01` / `C02`)

**Files:** `typescript/src/extension.ts`, `typescript/src/common/{session,protocol,server,settings,setup}.ts`, `typescript/test/sessionCore.test.ts`

**SOLID & SRP Design:**
- Refactor `extension.ts` into a **thin composition root** that wires `SessionManager` and delegates feature registration to per-domain registrars (`registerBenchFeature`, `registerEditorFeature`, `registerDiagnosticsFeature`, `registerInspectorFeature`, `registerWorkbenchFeature`, `registerAiFeature`) — eliminating 29-task god-file churn.
- `SessionManager` owns canonical root/host identity, active site (strictly editor-scoped, never running `bench use`), interpreter, monotonic epoch, watcher batching, and graceful drain on deactivate/restart (`SLA-3`, `SLA-8`, max 2 resident engines/host).
- `protocol.ts` (`C02` leaf) validates typed request/response DTOs and routes cancellation/generation checks.

**TDD Cycle:**
1. **Red:** Write `typescript/test/sessionCore.test.ts` covering compatible session reuse, 2-engine cap, site-switch epoch bump (without running `bench use`), watcher batching, and clean drain.
2. **Green:** Implement `session.ts`, `protocol.ts`, and modular registrar hooks in `extension.ts`.
3. **Refactor:** Run `npm run lint && npm run typecheck && npm test`.

### Task 07.2 — `S02`: Tiered Host Effect Gateway (`C16`)

**Files:** `typescript/src/commands/{effects,bench_terminal_core}.ts`, `typescript/test/effectsCore.test.ts`

**PoLA & Security Design (see [shared-engineering.md §4](../contracts/shared-engineering.md#4-tiered-effect-safety--native-action-contract-c16--c17--c19)):**
- Central `EffectGateway` validates host/bench/site/trust, canonical paths, argv allowlists (zero raw shell interpolation), per-bench mutating conflict locks (`SLA-7`), bounded redacted output (64 KiB chunks, 1 MiB ring), and owned process-group tracking.
- **Tiered confirmation:** Tier 1 routine non-destructive commands (`clear-cache`, `build`, `watch`, `console`, `start`/`stop`/`restart`) execute directly against the visible active site; Tier 2 mutating/destructive operations (`new-site`, `drop-site`, `migrate`, `reload-doc`, `export-fixtures`, `install-app`/`uninstall-app`, backup/restore/clone, `bench execute`) require explicit modal confirmation showing exact target.

**TDD Cycle:**
1. **Red:** Write `typescript/test/effectsCore.test.ts` testing Tier 1 vs Tier 2 dispatch, per-bench conflict lock rejection, argv safety, secret redaction, and cancellation without killing unowned processes.
2. **Green:** Implement `effects.ts` and refactor `bench_terminal_core.ts`.
3. **Refactor:** Ensure zero duplicate subprocess wrappers across commands.

### Task 07.3 — `S03`: Shared Webview Shell (`C20`)

**Files:** `typescript/src/views/{webview_utils,webview_session}.ts`, `typescript/test/webviewShell.test.ts`

**Performance & Security Design:**
- Strict nonce-based CSP, mandatory HTML escaping, typed closed message validation, stale-generation discard, and **mandatory `retainContextWhenHidden: false`** (`SLA-4`) with lightweight state persistence via `vscode.getState()`/`setState()`.
- Automatic cancellation of in-flight reads and listener/timer cleanup on hide/dispose (max 8 active views, ≤ 4 MiB DTO/view).

**TDD Cycle:**
1. **Red:** Write `typescript/test/webviewShell.test.ts` testing CSP generation, HTML escaping, stale-generation rejection, hide/dispose cancellation, and `retainContextWhenHidden === false`.
2. **Green:** Implement `webview_session.ts` and update `webview_utils.ts`.
3. **Refactor:** Confirm all existing webviews can adopt `WebviewSession` cleanly.

---

## Bench, Sites, Apps & Configuration Features

### Task 07.4 — Bench Discovery, Site Switcher, LSP App Toggles & Core Utilities (`F012`, `F011`, `F084`, `F087`)

**Files:** `typescript/src/commands/bench_ui.ts`, `typescript/src/common/status.ts`, `typescript/src/features/registerBenchFeature.ts`, `package.json`, `typescript/test/benchUiCore.test.ts`

**Behavior:**
- **`F012` Automatic Bench & Cross-App Import Resolution:** Detect Bench root (`frappe-vscode.benchPath` → upward walk → `bench find` → single-app fallback), detect interpreter (`frappe-vscode.interpreter` → `ms-python.python`), and surface suggested cross-app `extraPaths` (read-only suggestion; never mutates user Python/Pylance settings automatically).
- **`F011` Site Switcher:** Status bar item showing active Bench + Site; switching updates editor session context only (canceling stale reads, never invoking `bench use`). Disappearing/disconnected site displays unavailable rather than silently switching.
- **`F084` Per-Workspace & Per-Site LSP App Toggles:** Wire `frappe-vscode.configureWorkspaceLspApps` (`frappe-vscode.lsp.disabledApps`) and `frappe-vscode.configureSiteLspApps` (`frappe-vscode.lsp.disabledAppsBySite`) via `frappe/configureEditor` so users can mute noisy apps without losing metadata.
- **`F087` Core Utilities & Command Palette Hygiene (PoLA):** Keep the Command Palette concise (~20 cohesive top-level commands) anchored by `frappe-vscode.showQuickMenu`, plus core utilities (`findDocType`, `refreshApps`, `restart`, `showLogs`, `copyName`, `openDocTypeController`, `openDocTypeSchema`) and settings (`benchPath`, `benchExecutable`, `interpreter`, `importStrategy`, `showNotifications`, `args`, `path`).

**TDD Cycle:** Red → Green → Refactor in `benchUiCore.test.ts`.

### Task 07.5 — Site Lifecycle, Modes, Server Control & Health Check (`F001`, `F002`, `F003`, `F009`)

**Files:** `typescript/src/commands/bench_commands.ts`, `typescript/src/commands/site_commands.ts`, `typescript/test/siteCommandsCore.test.ts`

**Behavior:**
- **`F009` Environment Health Check:** Read-only probes for Python, Bench CLI, Node/Yarn, MariaDB/Postgres, Redis, workers, and scheduler; unknown/unavailable states stay distinct from healthy; repair hints never install software silently.
- **`F001` Site Management:** Cohesive `Bench: Manage Site` QuickPick (Create Site with name/DB validation & post-create rediscovery; Drop Site with fresh exact-target confirmation; optional host-mapping preview).
- **`F002` Developer & Maintenance Mode:** Inspect effective vs inherited site config (non-secret keys only); toggle with Tier-2 confirmation and post-write refresh.
- **`F003` Server Control:** Start, stop, and restart extension-owned Bench dev server process groups (`SLA-7`); verify readiness before reporting running; never kill external user-owned processes on port conflicts.

**TDD Cycle:** Red → Green → Refactor in `siteCommandsCore.test.ts`.

### Task 07.6 — Cohesive App Management, New App Wizard, Maintenance, Console & Save Nudges (`F004`, `F014`, `F006`, `F007`, `F013`)

**Files:** `typescript/src/commands/app_commands.ts`, `typescript/src/commands/maintenance_commands.ts`, `typescript/test/appAndMaintenanceCore.test.ts`

**Behavior:**
- **`F004` + `F014` App Management & New App Wizard (consolidated — SRP/DRY):** Inspect app repo branch/version separately from site installed apps; fetch (`get-app`), install, uninstall, and interactive **New App Wizard** (validating app identity, target Bench, and dirty worktrees; optional separate install step) in one cohesive module.
- **`F006` Maintenance & Build:** Tier-1 direct (`bench clear-cache`, website cache, `bench build`, asset watch) and Tier-2 confirmed (`bench migrate`, `reload-doc`, `export-fixtures` with filter/file preview).
- **`F007` Interactive Console:** Open host- and site-bound Python (`bench console`) or DB (`bench mariadb`/`postgres`) terminal; never auto-sends statements or retargets on site switch.
- **`F013` Smart Cache & Build Nudges:** Debounced, dismissible advisory notifications on relevant file saves (`hooks.py`, DocType JSON, JS/CSS assets); saving never runs builds/migrations automatically.

**TDD Cycle:** Red → Green → Refactor in `appAndMaintenanceCore.test.ts`.

### Task 07.7 — Bench Control Panel Dashboard & Site Backup/Restore/Clone (`F010`, `F075`)

**Files:** `typescript/src/views/bench_dashboard.ts`, `typescript/src/commands/backup_commands.ts`, `typescript/test/host/bench.test.ts`

**Behavior:**
- **`F010` Bench Dashboard (`frappe-vscode.showBenchDashboard`):** Dedicated webview built on `C20` (`retainContextWhenHidden: false`) unifying Health (`F009`), Processes (`F003`), Sites (`F001`/`F002`), and Apps (`F004`/`F014`), strictly delegating all operations to `C16` (no second process tracker or data mirror). Distinct loading/partial/empty/unavailable states and full keyboard/theme accessibility.
- **`F075` Site Backup, Restore & Clone:** Explicit source/target selection, component selection, artifact existence verification (not exit code alone), Tier-2 confirmation for restore/clone, and safe non-retry handling on interruption.

**TDD Cycle:** Red → Green → Refactor (unit tests + domain Extension Host suite `typescript/test/host/bench.test.ts`).

---

## Plan 07 Exit Gate

- Shared host core (`S01`–`S03`) and all Bench/Site/App/Toggle features pass Tier 1 unit tests and Tier 2 `host/bench.test.ts`.
- `extension.ts` is a thin registrar root; `apps_webview.ts` is no longer overloaded as a Bench Dashboard.
- `docs/bench-and-sites.md`, `docs/getting-started.md`, `docs/reference.md`, and `developer-docs/bench-and-explorer.md` match implemented commands and settings.

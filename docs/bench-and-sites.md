# Manage your Bench and sites

[User guide](index.md) · [Explore apps and DocTypes](explorer-and-doctype-inspector.md)

Use the Bench dashboard to see your development environment, choose a site, manage apps and run routine maintenance. You can do source-only work even when a site is unavailable.

**In this guide**

- [Choose the right Bench and site](#choose-the-right-bench-and-site)
- [Use the Bench dashboard](#use-the-bench-dashboard)
- [Manage sites and configuration](#manage-sites-and-configuration)
- [Control development processes](#control-development-processes)
- [Manage apps and create an app](#manage-apps-and-create-an-app)
- [Maintenance, build and console](#maintenance-build-and-console)
- [Backup, restore and clone](#backup-restore-and-clone)
- [Troubleshooting and safety](#troubleshooting-and-safety)


## Choose the right Bench and site

1. Open the Bench or app workspace on the host where it actually runs (local, WSL, SSH or container).
2. If several Benches are detected, select the intended one. Review the detected Python interpreter and import paths. These are suggestions; the extension does not install tooling or change Python/Pylance settings for you.
3. Use the site switcher to select the site you want to work with. Check the displayed Bench and site before running a command.

**Editor selection is not the Bench CLI default.** Switching the editor's site does not run `bench use` or change global configuration. Changing the CLI default is a separate action. Canceling the picker leaves your selection unchanged. If a site disappears or the remote host disconnects, the extension marks it unavailable instead of switching to another site.

## Use the Bench dashboard

The Bench dashboard (`frappe-vscode.showBenchDashboard`) is an in-editor management console that keeps everyday site, app, process, maintenance, command, and health workflows inside one panel (while Command Palette menus such as `Manage Site`, `Manage Apps`, `Bench Maintenance`, and `Server Control` remain available as keyboard fast paths sharing the same underlying workflow owner).

- **Header:** displays the active Bench path (click to copy), an in-place **Active site** selector, a non-blocking **Refresh** control (keeps your current tab, scroll position, and unsaved form drafts intact), and the last-updated timestamp.
- **Overview:** status cards for the Dev Server, Asset Watcher, Active Site modes (Developer Mode, Maintenance Mode, Scheduler Paused), Environment Health summary, and active-site quick actions.
- **Sites:** master/detail view of every discovered site with an inline **New Site** form (live name validation, DB backend, optional `--install-app` checkboxes, and command preview). The detail pane targets the selected site explicitly (named on each button) with mode switches, site quick actions, a capped 10-artifact **Backups** table (Backup with optional files, inline SHA-256 Verify, Restore, Clone to another site, Reveal), read-only `/etc/hosts` preview, and a typed-confirmation **Danger zone** for Drop Site.
- **Apps:** filterable app inventory showing version, Git branch/dirty status, active-site install status, per-app **Editor features** toggles, per-row Install/Uninstall/Build/Reveal actions, and inline **Get App** and single-screen 6-field **New App** forms.
- **Processes:** manages extension-owned dev server and asset watcher process groups (`Output`, `Restart`, `Stop`) while displaying any externally started server on the configured webserver port as read-only.
- **Maintenance:** Tier-1 and Tier-2 recipe cards (Clear Cache, Clear Website Cache, Build/Watch Assets, Migrate) plus inline **Reload Doc** and **Export Fixtures** (with `hooks.py` preview) forms.
- **Commands:** searchable catalog of Bench CLI, installed-app, and custom-app Click commands with full parameter/flag details, source links, copyable usage, and typed execution dialogs.
- **Health:** read-only probes for Python, Bench, Node/Yarn, database, Redis, workers, and scheduler with expandable repair hints, **Re-run probes**, and read-only **Copy extraPaths**.
- **Recent activity:** collapsible bottom strip tracking the 20 most recent operations with status, duration, **Show output**, and contextual follow-ups (for example, installing a newly created app on the active site).

Loading, partial, empty, and unavailable are distinct states. Buttons that run Tier-2 mutating operations carry a `confirms` marker and still require explicit confirmation before executing. Tab selection, selected site, and form drafts persist across hide/show via VS Code webview state (`retainContextWhenHidden: false`).

Scheduler actions require separate site/job authorization; health checks do not modify queues.

## Manage sites and configuration

### Create a site

1. Choose **New Site** and review the host and Bench.
2. Enter a valid single site name, such as `demo.local`, and choose a supported database option.
3. Review any optional app installation, editor selection or CLI default change separately. Confirm the creation.
4. Refresh the site list and check that the exact new site appears. A successful command without rediscovery does not establish creation.

An existing site or unsafe name is rejected. A failed or partial creation is not silently retried. Dropping a site requires fresh confirmation of the exact disposable target. Host-file mapping, if supported, is a separate privileged action; creation never edits host files silently.

### Developer and maintenance mode

Review the effective value for your selected site, including whether it is inherited or set explicitly. Confirm the intended site-level change and refresh to see the resulting value. Unknown or malformed configuration is not treated as disabled. Only allowed nonsecret configuration values are shown.

## Control development processes

Start, stop and restart operate on the Bench development server, not the language server or production services. **Starting** does not mean **running**: the dashboard waits for readiness and verifies the owned process group. Stop only applies to a process group owned by the extension. A port conflict does not permit killing another process.

Restart waits for the old owned process group to exit before starting a new one. A remote disconnect never triggers an automatic restart or a local fallback.

## Manage apps and create an app

Check the repository's branch/version and the selected site's installed apps separately. Fetching an app does not install it on a site; uninstalling does not automatically delete the repository. If the installed-app list cannot be read, its state is unknown, not empty.

To create an app, open the **New App Wizard**, enter the supported app metadata, and review the target Bench and intended identity. Confirm creation; installation is an optional, separately reviewed action. Existing paths and dirty or conflicting worktrees are protected. Verify repository discovery and installation independently.

Failed or partial operations are not automatically retried or rolled back.

## Maintenance, build and console

Bench operations follow a **tiered safety model** so everyday development stays fast while mutating actions remain explicit:

- **Direct execution (Tier 1 — routine non-destructive dev):** `bench clear-cache`, website cache clear, `bench build`, asset watch, opening an interactive Python/DB console, and starting/stopping/restarting extension-owned dev servers run directly against the visible active site shown in the status bar.
- **Explicit confirmation (Tier 2 — mutating or destructive):** `new-site`, `drop-site`, `bench migrate`, `reload-doc`, `export-fixtures`, `install-app`/`uninstall-app`, backup/restore/clone, and CodeLens `bench execute` always show a confirmation preview with exact host, Bench, site and command before running.

| Task | Safety | What to check |
|---|---|---|
| Clear cache, clear website cache, build or watch assets | Tier 1 (direct) | Active Bench/site in the status bar. |
| Open Python or database console | Tier 1 (direct) | Correct host, site and backend. Opening a terminal never sends statements automatically. |
| Migrate or reload a document | Tier 2 (confirm) | Exact site. Reload can change schema; review known patch registrations and migration history. |
| Export fixtures | Tier 2 (confirm) | Registered app, filters, expected files and conflicts. Inspect the actual file changes afterward. |

Previewing does not execute a command. Later steps do not run after a failed, canceled or uncertain prerequisite. Switching sites cannot retarget a running command or open console.

When a **▶ bench execute** CodeLens is available above a public synchronous Python callable (Click / custom bench CLI commands such as `@click.command` are excluded and handled separately via **▶ bench `<cmd>`**), click it to open the execution dialog. If the callable accepts parameters, enter them directly in the same dialog (required parameters are marked, optional ones can be left blank to use defaults). Click **Proceed** to run via the guarded dialog (streaming progress and displaying the redacted response or extracted error and traceback tail), or click **Run in Terminal** to launch the validated command in a reusable **Frappe Bench** integrated terminal for that bench. Full redacted output is also written to the **Frappe** Output channel, and if you close the dialog early, a notification with a **Show Output** action appears when the run finishes. Navigating to source or displaying a lens does not execute it.

For Click / custom bench CLI commands defined in `commands.py` or `commands/` (`@click.command`, `@click.group`, nested subcommands, and `group.add_command(...)`), click **▶ bench `<cmd>`** to open a typed parameter dialog supporting `--site`, `--help`, `--version`, boolean flag pairs (`--flag/--no-flag`), `Choice` dropdowns, mutually-exclusive `flag_value` groups, `multiple` / `count` / `nargs`, `Tuple`, `IntRange` / `FloatRange`, `UUID`, `DateTime`, `Path` / `File`, `@click.confirmation_option` (unchecked `--yes` checkbox), and `@click.password_option` / `hide_input=True` (masked inputs with confirmation). Click commands outside `commands.py` / `commands/` (such as `frappe/utils/bench_helper.py`) are excluded from both **▶ bench execute** and **▶ bench `<cmd>`** because `bench` only discovers app commands from `<app>.commands`. Password values are redacted in dialog previews/logs and scrubbed from captured output; choosing **Run in Terminal** omits secret flags so Click prompts interactively inside the terminal instead of exposing secrets in shell history. For subcommands on external groups, an editable **Command prefix / group** field is shown. Top-level commands in `commands.py` / `commands/__init__.py` omitted from `commands = [...]` are flagged by [`FR-CMD-001`](diagnostics/rules/commands.md#fr-cmd-001) with a one-click Quick Fix.

Save-related cache and build suggestions are advisory. Saving a file never runs a build, cache clear, reload or migration automatically; repeated or stale notices do not duplicate operations.

### Per-workspace and per-site LSP app toggles

To mute Frappe editor noise in specific apps (for example, large upstream apps) while keeping their DocType schemas indexed:

- **Frappe: Configure Workspace LSP Apps** (`frappe-vscode.configureWorkspaceLspApps`) updates `frappe-vscode.lsp.disabledApps`.
- **Frappe: Configure Active Site LSP Apps** (`frappe-vscode.configureSiteLspApps`) updates `frappe-vscode.lsp.disabledAppsBySite` for the active site.

### Index and diagnostic cache commands

- **Frappe: Reindex Bench Cache** (`frappe-vscode.reindexBench`) — force a full SHA-256 reconciliation of the SQLite source index.
- **Frappe: Clear Diagnostic Cache** (`frappe-vscode.clearDiagnosticCache`) — clear cached diagnostic results without wiping the semantic index.
- **Frappe: Show Index Statistics** (`frappe-vscode.showIndexStatistics`) — view indexed file/DocType/symbol counts, DB+WAL size, coverage status and parser availability.

Use **Frappe: Show Quick Menu** (`frappe-vscode.showQuickMenu`) to reach routine Bench, site, explorer and cache actions without cluttering the Command Palette.

## Backup, restore and clone

Select the exact source and target. Review the supported backup components, storage location, integrity and compatibility. Verify the artifacts themselves, not just the command's exit status. Restore or clone requires a separate reviewed target, permission and a verified recovery method. A successful backup does not prove a restore works.

If recovery is interrupted, inspect the actual target before taking further action. Do not automatically rerun or delete it. Backup contents and secrets are not exposed in ordinary views.

## Troubleshooting and safety

| What you see | What to do |
|---|---|
| No site available | Continue source-only work or select the correct Bench/site. |
| Unknown configuration or installed apps | Refresh the authorized view rather than assuming an empty list or a disabled setting. |
| Operation rejected before it starts | Check trust, permissions, target and supported command. |
| Connection lost after it starts | Reconcile the actual outcome before retrying. |
| Site changed during an operation | Inspect the outcome under the original site; it must not overwrite the new site's view. |
| Unsupported command, version or backend | Do not guess a replacement command or use another host. |

See [Commands and settings reference](reference.md) for all command IDs, and [Bench and Explorer](../developer-docs/bench-and-explorer.md) for engineering details.

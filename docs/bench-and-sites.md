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

The dashboard brings the existing site, application, mode, process and environment controls together. Open it using the Bench Dashboard command when available (`frappe-vscode.showBenchDashboard`).

- **Health:** inspect the Python interpreter, Bench, asset tools, database, Redis, workers and scheduler. Unknown, stale or unavailable checks are not reported as healthy. Repair suggestions do not install or repair software automatically.
- **Processes:** review the development server status, then start, stop or restart it when appropriate.
- **Sites and apps:** inspect observed state and choose the relevant operation. Use the explicit Desk action to open a verified native destination.

Loading, partial, empty and unavailable are distinct states. Source browsing uses the shared index, including in large workspaces. A disconnected view is not an empty Bench. The dashboard is keyboard-accessible and uses the same operation owners as the rest of the extension, not another process tracker.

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

Choose a supported operation and review its target before confirming:

| Task | What to check |
|---|---|
| Migrate, reload a document, clear cache or website cache | Exact site. Reload can change schema; it is not an Inspector read. Review known patch registrations and observed migration history. Unknown history does not establish a pending patch. |
| Build or watch assets | Selected app or Bench. |
| Export fixtures | Registered app, filters, expected files and conflicts. Inspect the actual file changes afterward. |
| Open Python or database console | Correct host, site and backend. A console can modify data; opening it does not prove a connection and no statements are sent automatically. |

Previewing does not execute a command. Later steps do not run after a failed, canceled or uncertain prerequisite. Switching sites cannot retarget a running command or open console.

When a supported **Run with Bench execute** CodeLens is available, review the exact callable and site before authorizing execution. Navigating to source or displaying a lens does not execute it. Unresolved targets cannot be guessed.

Save-related cache and build suggestions are advisory. Saving a file never runs a build, cache clear, reload or migration automatically; repeated or stale notices do not duplicate operations.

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

For engineering details, see [Bench and Explorer](../developer-docs/bench-and-explorer.md).

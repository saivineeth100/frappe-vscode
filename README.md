<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/saivineeth100/frappe-vscode/main/resources/frappe-vscode_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/saivineeth100/frappe-vscode/main/resources/frappe-vscode.png">
  <img src="https://raw.githubusercontent.com/saivineeth100/frappe-vscode/main/resources/frappe-vscode.png" alt="Frappe Framework Support for VS Code" width="140">
</picture>

# Frappe Framework Support for VS Code

**Your all-in-one companion for building Frappe & ERPNext apps - faster, safer, and without leaving VS Code.**

[![Visual Studio Marketplace Version](https://vsmarketplacebadges.dev/version/saivineeth.frappe-vscode.svg)](https://marketplace.visualstudio.com/items?itemName=saivineeth.frappe-vscode) [![Visual Studio Marketplace Installs](https://vsmarketplacebadges.dev/installs-short/saivineeth.frappe-vscode.svg)](https://marketplace.visualstudio.com/items?itemName=saivineeth.frappe-vscode) [![Visual Studio Marketplace Rating](https://vsmarketplacebadges.dev/rating-short/saivineeth.frappe-vscode.svg)](https://marketplace.visualstudio.com/items?itemName=saivineeth.frappe-vscode) [![License: MIT](https://img.shields.io/github/license/saivineeth100/frappe-vscode)](LICENSE)

Smart IntelliSense, **89 Frappe-aware diagnostics**, **56 quick fixes**, **Bench CLI command explorer & runner**, a **7-tab Bench Dashboard**, **native Test Explorer**, **Live-Site Workbench**, **embedded MCP server**, and **5 AI Agent Skills** - with core IntelliSense, diagnostics, and exploration working offline.

[Quick Start](#get-started-in-3-steps) · [See It in Action](#see-it-in-action) · [Bench Commands](#bench-dashboard-commands--site-management) · [User Guide](docs/index.md) · [Diagnostics](docs/diagnostics/README.md) · [Changelog](CHANGELOG.md) · [Report an Issue](https://github.com/saivineeth100/frappe-vscode/issues)

</div>

---

## Why Developers Love It

| What you're trying to do | How this extension helps |
| --- | --- |
| **Write DocType & field names without guessing** | Context-aware IntelliSense, hover info, semantic highlighting, and Go to Definition across Python, JS, JSON, hooks, patches, and Jinja. |
| **Catch Frappe bugs before runtime** | **89 static diagnostics** and **56 native quick fixes** covering DocTypes, hooks, security, transactions, queries, patches, and translations. |
| **Run & inspect Bench CLI commands** | Searchable catalog of **Bench CLI, installed-app, and custom-app Click commands** with full flags/options docs, `▶ bench <cmd>` CodeLens, and typed confirmation dialogs. |
| **Manage your Bench & sites** | A **7-tab Bench Dashboard**, active site switcher, site modes, SHA-256 backups/restore/clone, health probes, and tiered safety confirmations. |
| **Trace hooks & preview cron schedules** | `hooks.py` dotted-path completion & navigation, execution chains, traced `frappe.get_hooks()` call sites, and **human-readable cron hover previews with next UTC runs**. |
| **Work with patches safely** | `patches.txt` phase header completion & outline, invalid/duplicate/unregistered patch diagnostics, and a previewed **New Patch** scaffold wizard. |
| **Explore an unfamiliar app or bench** | Native **Frappe Explorer**, **5-tab DocType Inspector**, **Relationship Graph**, and **Report Source Explorer**. |
| **Run tests, debug & read logs** | Native **VS Code Test Explorer** (`v14`/`v15`/`v16+`), one-click **`debugpy`**, and filtered, secret-redacted **live log streaming**. |
| **Inspect a live site safely** | Opt-in **`.frappenb` Site Notebooks**, **Quick Record Peeker**, **Live vs. Workspace Diff**, and **Endpoint HTTP Workbench**. |
| **Enforce standards in CI** | Headless CLI validator (`python/validate_ci.py`) running the exact same rule engine in your CI pipelines. |
| **Code with AI assistants** | Built-in **MCP server** (13 tools, 3 resources, 3 prompts) plus **5 Frappe/ERPNext Chat Skills** ready out of the box. |

---

## See It in Action

### Editor Intelligence, Hooks, Cron & Patches

![DocType completion, field completion, and cron hover preview in Frappe hooks.py](https://raw.githubusercontent.com/saivineeth100/frappe-vscode/main/docs/gif/doctype-field-cron-intellisense.gif)

Work with your custom DocTypes, Custom Fields, and standard Frappe/ERPNext schemas directly in the editor - no running site or database needed.

- **Smart DocType & field completion:** Works inside `frappe.get_doc`, `frappe.get_list`, `frappe.get_all`, `frappe.get_cached_doc`, `frappe.db.get_value`, `frappe.db.exists`, dict-doc calls, 4-tuple filters, `frappe.ui.form.on`, `frappe.db.*`, `frm.add_child`, `frm.set_value`, and DocType JSON `fetch_from` / `eval:` expressions.
- **Hooks & cron schedules:** Dotted-path completion and Go to Definition inside `hooks.py` (`doc_events`, `override_doctype_class`, `override_whitelisted_methods`, `scheduler_events`), traced `frappe.get_hooks()` call sites, invalid-cron warnings, and **cron hover previews** showing field breakdowns and next UTC run times.
- **Patches (`patches.txt`):** Phase header completion (`[pre_model_sync]` / `[post_model_sync]`), outline navigation to module `execute()` targets, syntax/duplicate checks, and a guarded **New Patch** scaffold.
- **Instant navigation & hovers:** Go to Definition, Find All References, Peek, signature help, DocType binding inlay hints, and hover cards that clearly distinguish base fields from Custom Fields.
- **Semantic highlighting:** Cleanly layered on top of Pylance and JavaScript for `frappeDocType`, `frappeField`, `frappeEndpoint`, and `frappeHook` - with visual cues for Custom Fields, `@frappe.whitelist`, and `allow_guest=True`.
- **Inline CodeLenses:** One-click lenses on controllers, schemas, and form scripts for `Frappe Hooks`, `py usages`, `js usages`, `schema refs`, `custom`, `reports`, **`▶ bench execute`**, and **`▶ bench <cmd>`**.
- **Rename-Impact & literal SQL previews (read-only):** Check known usages + migration impact before renaming a DocType or field, plus an optional AST shape preview for simple literal `frappe.get_all` / `frappe.qb` queries (not runtime Frappe SQL).
- **Jinja & Translation tools:** Context-aware completion in Print Formats and Web Views (`doc.*`, child-table loops, Jinja methods/filters, includes, macros), plus quick lookup for CSV translation keys.

[Read the Editor Intelligence Guide](docs/editor-intelligence.md) · [Jinja Templates Guide](docs/templates.md)

---

### <img src="https://raw.githubusercontent.com/saivineeth100/frappe-vscode/main/resources/frappe-precision-validator.png" alt="" width="24" align="absmiddle"> 89 Static Diagnostics & 56 Quick Fixes

![Frappe static diagnostics in the Problems panel and native Quick Fix menu](https://raw.githubusercontent.com/saivineeth100/frappe-vscode/main/docs/gif/diagnostics-quick-fixes.gif)

Spot framework-specific mistakes as you type across Python, JavaScript, DocType JSON, `hooks.py`, `patches.txt`, and `modules.txt`.

For example, if you mistype a field name on `Sales Invoice`:

```python
# Before: misspelled field name
frappe.db.get_value("Sales Invoice", name, "grand_totl")

# After: one-click Quick Fix -> verified field name
frappe.db.get_value("Sales Invoice", name, "grand_total")
```

- **56 native quick fixes**, including guided Refactor Previews for multi-file or behavior-sensitive edits.
- **Safe bulk fixes:** **Fix All Safe Local Diagnostics** only applies certified behavior-preserving fixes in the active file - never silently rewriting your workspace.
- **Your rules, your way:** Configure severity globally, per app, or per site, or disable diagnostics anytime with `frappe-vscode.diagnostics.enabled: false`.

<details>
<summary>Browse all 16 diagnostic categories (89 rules)</summary>

| Category | Rules | Examples of what it checks |
| --- | ---: | --- |
| [Hooks & controllers](docs/diagnostics/rules/hooks.md) | 16 | Unresolved targets, handler signatures, conflicting overrides, missing assets, cron/scheduler keys |
| [Security reviews](docs/diagnostics/rules/security.md) | 15 | SQL interpolation, ignored permission checks, guest endpoints, unsafe HTTP side effects |
| [Frappe correctness](docs/diagnostics/rules/correctness.md) | 12 | Import-time site state, child-table mutation during iteration, duplicate keys, proxy overwrites |
| [DocTypes & fields](docs/diagnostics/rules/doctype.md) | 8 | Unknown DocTypes/fields, invalid Link/Table relations, Single read/write misuse, non-DB query fields |
| [APIs & callable targets](docs/diagnostics/rules/api.md) | 7 | Version compatibility, deprecated APIs/kwargs, invalid job or `frappe.call` targets, missing args |
| [Translations](docs/diagnostics/rules/translations.md) | 7 | Empty keys, formatting before `_()` / `__()`, boundary whitespace, split literals |
| [Coding style](docs/diagnostics/rules/quality.md) | 6 | Legacy `in_list`, redundant `get_doc` dict wrappers, debug args (mostly opt-in) |
| [Patches](docs/diagnostics/rules/patches.md) | 4 | Invalid or duplicate `patches.txt` registrations, invalid section syntax, unregistered modules |
| [Transactions & background jobs](docs/diagnostics/rules/transactions.md) | 4 | Manual commits in framework transactions, unpersisted post-save edits, `enqueue` timing |
| [Reports](docs/diagnostics/rules/reports.md) | 2 | Untranslated report labels, translated values used as business keys |
| [Source syntax & core files](docs/diagnostics/rules/system.md) | 2 | Invalid Python/JS/JSON syntax (`FR-SYS-001`), optional framework core file advisory |
| [User-facing messages](docs/diagnostics/rules/ux.md) | 2 | Untranslated messages and custom button labels |
| [Custom bench commands](docs/diagnostics/rules/commands.md) | 1 | Unexported top-level `@click.command` / `@click.group` missing from `commands = [...]` |
| [Fixtures](docs/diagnostics/rules/fixtures.md) | 1 | Broad un-filtered fixture exports |
| [Module registration](docs/diagnostics/rules/modules.md) | 1 | DocTypes/Reports missing from `modules.txt` |
| [Performance](docs/diagnostics/rules/performance.md) | 1 | Repeated queries inside loops |

</details>

[Browse all 89 rules](docs/diagnostics/README.md) · [Configure rules & suppressions](docs/diagnostics/configuration.md) · [Quick actions reference](docs/diagnostics/quick-actions.md)

---

### Bench Dashboard, Commands & Site Management

![7-tab Frappe Bench Dashboard with active site, modes, sites, apps, commands, and live health probes](https://raw.githubusercontent.com/saivineeth100/frappe-vscode/main/docs/gif/bench-dashboard-commands.gif)

Manage everyday Bench tasks and explore every Click CLI command from a clean **7-tab Bench Dashboard** (`Overview`, `Sites`, `Apps`, `Processes`, `Maintenance`, `Commands`, `Health`) - or use the keyboard-first **Quick Menu** (`Frappe: Extension: Show Quick Menu`).

| Inspect any Bench command (`bench init`) | Run commands with typed inputs (`bench list-apps`) |
| :---: | :---: |
| ![Inspecting bench init options, types, defaults, and source location in the Commands tab](https://raw.githubusercontent.com/saivineeth100/frappe-vscode/main/docs/gif/bench-commands-init-info.gif) | ![Running bench list-apps through the typed approval dialog and viewing live output](https://raw.githubusercontent.com/saivineeth100/frappe-vscode/main/docs/gif/bench-run-list-apps.gif) |

- **Bench CLI & custom Click commands:** Search **Bench CLI**, **installed-app**, and **custom-app** commands (ignoring case/spaces/`-`/`_`), inspect every argument, option, default, type, and source line, jump to source, copy usage, or run via typed dialogs (`--site`, `Choice` dropdowns, flag pairs, masked passwords, terminal reuse) - plus **`▶ bench <cmd>`** CodeLens and `FR-CMD-001` export checks.
- **Sites & backups:** Inline **New Site** form, one-click mode toggles (Developer Mode, Maintenance Mode, Scheduler), SHA-256 verified Backups, Restore, Clone, `/etc/hosts` preview, and guarded Drop Site.
- **Apps & processes:** App inventory with git branch/dirty status, inline **Get App** / **New App** forms, extension-owned dev server & asset watcher controls, and live health probes (Python, Bench, Node/Yarn, DB, Redis, workers, scheduler).
- **Tiered safety confirmations:** Routine actions (clear cache, build/watch assets, open console) run immediately, while mutating or destructive commands (`new-site`, `drop-site`, `migrate`, `export-fixtures`, `bench execute`, etc.) always show a clear confirmation card with the exact host, site, and command preview first.

[Manage your Bench and sites](docs/bench-and-sites.md)

---

### Testing, Debugging & Structured Logs

![Running Frappe integration tests via the native Testing view with approval dialog and live pass/fail output](https://raw.githubusercontent.com/saivineeth100/frappe-vscode/main/docs/gif/test-explorer-run.gif)

- **Native VS Code Test Explorer:** Discovers your tests automatically without running Python imports - supporting `FrappeTestCase`, `IntegrationTestCase`, `UnitTestCase`, `unittest.TestCase`, custom `*TestCase` subclasses, `async def test_*`, and `@parameterized.expand`.
  - Works seamlessly across **Frappe `v14`, `v15`, and `v16+`** with version-aware CLI flags.
  - Live pass/fail/skip streaming, inline failure peek locations, gutter ▶ icons, and **Rerun Failed**.
- **One-click `debugpy` debugging:** Debug web, worker, or test runs without clobbering your existing `launch.json`.
- **Structured log streaming:** Filter by process, severity, or static assets with automatic secret redaction and low memory usage.

[Testing, debugging and logs guide](docs/testing-debugging-and-logs.md)

---

### Explorer, Inspector, Live-Site Workbench & Snippets

- **Frappe Explorer & 5-tab DocType Inspector:** Browse **All**, **DocTypes**, **Reports**, and **Hooks** with instant search, inspect effective fields & hook execution chains, visualize **Relationship Graphs**, expand **Commands** & **Hooks** (with cron descriptions), and open Desk directly.
- **Live-Site Workbench (strictly opt-in):** Run isolated **`.frappenb` Site Notebooks**, peek records with server-enforced ACLs, diff live customizations against your workspace, and test endpoints with masked auth headers.
- **38 Snippets & 5 Previewed Scaffolds:** Tab-complete common Python (`fwhitelist`, `fdocclass`, `fsubmithooks`, `fqb`, `fdbsql`, `fenqueue`, `freport`, `fmappeddoc`, `ftest`, `fdocevents`, `fscheduler`, `fcron`, `ffixtures`, …), JS (`fform`, `fcall`, `fxcall`, `fbtn`, …), and JSON (`ffield`, `fdepends`, `fperm`, `freportjson`, `fdoctype`) patterns, or scaffold patches, APIs, scheduled jobs, and `.d.ts` interfaces with Refactor Preview.
- **Headless CI Validation:** Run `python/validate_ci.py` in CI pipelines for machine-readable output and clear exit codes (`0` clean, `1` findings, `2` invalid).

[Explorer & Inspector](docs/explorer-and-doctype-inspector.md) · [Live-Site Workbench](docs/live-site-workbench.md) · [Snippets & Scaffolding](docs/snippets-and-scaffolding.md) · [Headless CI](docs/ci-validation.md)

---

### AI & Embedded MCP Server

Give your AI coding assistants grounded, accurate knowledge of your Frappe workspace via the built-in localhost **Model Context Protocol (MCP)** server (local, authenticated, and enabled by default).

- **11 read-only MCP tools:** `get_effective_doctype`, `trace_doctype_hooks`, `resolve_frappe_symbol`, `search_whitelisted_apis`, `find_doctype_references`, `find_field_usages`, `explain_permission_chain`, `list_bench_commands`, `list_scheduler_jobs`, `find_api_usages`, and `validate_frappe_file`.
- **2 opt-in Bench tools** *(disabled by default)*: `run_frappe_tests` and `inspect_live_customizations`.
- **3 MCP resources & 3 prompts:** Bench overview, merged/traced hooks, and guided prompts for safe overrides, whitelisted APIs, and idempotent patches.
- **5 bundled VS Code Chat Skills:** `frappe-controllers`, `erpnext-safe-extensions`, `frappe-queries-and-perf`, `frappe-client-scripts`, and `frappe-patches-and-fixtures`.
- **Works with external clients:** Run **Frappe: Extension: Copy / Generate MCP Config** for Claude Code, Cursor, or other MCP clients.

> **Try asking your assistant:**
> *"Which fields does Sales Invoice have in my workspace, including custom fields?"*
> *"Trace every hook and controller override attached to Delivery Note."*

[Set up AI & MCP](docs/ai.md)

---

## Get Started in 3 Steps

1. **Install** **Frappe Framework Support for VS Code** from the Marketplace, or run:

   ```bash
   code --install-extension saivineeth.frappe-vscode
   ```

2. **Open** your Frappe Bench or app folder in VS Code (local, WSL, SSH, or Dev Container) and select your bench's Python interpreter.
3. **Start coding!** Open any controller, form script, or `hooks.py`. Check the **Frappe** sidebar for Explorer and AI & MCP, open the **Bench Dashboard** via `Frappe: Bench: Dashboard` (or `Frappe: Extension: Show Quick Menu`), and use the **Problems** panel for live diagnostics.

### Requirements

| Requirement | Details |
| --- | --- |
| **VS Code** | `1.109.0` or later |
| **Required Extension** | Microsoft Python (`ms-python.python`) |
| **Python Runtime** | 64-bit CPython `3.11`–`3.14` (for full JS analysis; Python & DocType JSON work even without it) |
| **Frappe Versions** | Versioned API & hooks registry for `v15` and `v16` (`auto` detected); Test Explorer also supports `v14` |

### Popular Settings

```json
{
  "frappe-vscode.benchPath": "/home/frappe/frappe-bench",
  "frappe-vscode.frappeVersion": "auto",
  "frappe-vscode.diagnostics.enabled": true,
  "frappe-vscode.mcp.enabled": true,
  "frappe-vscode.lsp.disabledApps": []
}
```

See the [Commands & Settings Reference](docs/reference.md) for all 20 settings and 58 contributed commands.

---

## Fast, Local & Safe by Design

- **Core features work offline:** IntelliSense, hooks/cron previews, diagnostics, Explorer, and Inspector work even when your site or database is stopped.
- **Never executes your code:** Static analysis inspects your workspace safely without running or importing your apps.
- **Fast on large benches:** Unchanged files are skipped on warm startups so VS Code stays responsive.
- **Secrets stay redacted:** Sensitive values and tokens are automatically redacted before buffering, logging, or display.

<details>
<summary>Under the hood (for curious developers)</summary>

- Backed by a local incremental **SQLite + FTS5** index with zero runtime `import frappe`.
- Native **JavaScript `tree-sitter`** parsing alongside Python AST and DocType JSON analysis.
- Headless CI runner (`python/validate_ci.py`) streams **NDJSON (schema v1)** for automated pipelines.

</details>

---

## Documentation

| Guide | What it covers |
| --- | --- |
| [Getting Started](docs/getting-started.md) | Installation, bench detection, Python runtime, cache maintenance |
| [Editor Intelligence](docs/editor-intelligence.md) | Completions, navigation, hooks/cron, semantic highlighting, Rename Impact |
| [Diagnostics](docs/diagnostics/README.md) | All 89 `FR-*` rules, [configuration](docs/diagnostics/configuration.md), and [56 quick actions](docs/diagnostics/quick-actions.md) |
| [Bench & Sites](docs/bench-and-sites.md) | 7-tab dashboard, site/app lifecycle, Bench CLI commands, tiered safety |
| [Explorer & Inspector](docs/explorer-and-doctype-inspector.md) | Native TreeView, 5-tab Inspector, Relationship Graph, Reports |
| [Testing, Debugging & Logs](docs/testing-debugging-and-logs.md) | Test Explorer, `debugpy`, structured log streaming |
| [Live-Site Workbench](docs/live-site-workbench.md) | `.frappenb` notebooks, Record Peeker, metadata diff, HTTP workbench |
| [Snippets & Scaffolding](docs/snippets-and-scaffolding.md) | Native snippets and previewed multi-file generators |
| [Jinja Templates](docs/templates.md) | Template context, child-table loops, Jinja hooks |
| [Headless CI Validation](docs/ci-validation.md) | `validate_ci.py`, NDJSON schema v1, exit codes |
| [AI & MCP](docs/ai.md) | Embedded MCP server, external clients, Chat Skills, validation tool |
| [Troubleshooting](docs/troubleshooting.md) | Common setup issues, parser checks, index cache tools |

---

## Open Source & Community

Frappe Framework Support for VS Code is open source under the [MIT License](LICENSE).

Enjoying the extension? [Leave a quick review on the Marketplace](https://marketplace.visualstudio.com/items?itemName=saivineeth.frappe-vscode&ssr=false#review-details) or [star the repo on GitHub](https://github.com/saivineeth100/frappe-vscode) - it helps other Frappe & ERPNext developers find it!

[Report a Bug](https://github.com/saivineeth100/frappe-vscode/issues/new?template=01-bug.yml) · [Diagnostic Feedback](https://github.com/saivineeth100/frappe-vscode/issues/new?template=02-diagnostic.yml) · [Suggest a Feature](https://github.com/saivineeth100/frappe-vscode/issues/new?template=03-feature.yml) · [Support](SUPPORT.md) · [Contribute](CONTRIBUTING.md) · [Security](SECURITY.md) · [Sponsor](https://github.com/sponsors/saivineeth100)

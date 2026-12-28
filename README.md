<div align="center">

# Frappe Framework Support for VS Code

**Build Frappe and ERPNext apps faster. Catch mistakes while you code. Manage your Bench without leaving VS Code.**

[![Visual Studio Marketplace Version](https://vsmarketplacebadges.dev/version/saivineeth.frappe-vscode.svg)](https://marketplace.visualstudio.com/items?itemName=saivineeth.frappe-vscode) [![Visual Studio Marketplace Installs](https://vsmarketplacebadges.dev/installs-short/saivineeth.frappe-vscode.svg)](https://marketplace.visualstudio.com/items?itemName=saivineeth.frappe-vscode) [![Visual Studio Marketplace Rating](https://vsmarketplacebadges.dev/rating-short/saivineeth.frappe-vscode.svg)](https://marketplace.visualstudio.com/items?itemName=saivineeth.frappe-vscode) [![License: MIT](https://img.shields.io/github/license/saivineeth100/frappe-vscode)](LICENSE)

Deterministic language intelligence, **89 framework-aware diagnostics**, **56 quick fixes**, a **7-tab Bench Dashboard**, **native Test Explorer**, **Live-Site Workbench**, **embedded MCP server**, and **5 bundled AI Agent Skills** - powered by a fast static SQLite + FTS5 index with **zero runtime `import frappe`**.

**[Install from Marketplace](https://marketplace.visualstudio.com/items?itemName=saivineeth.frappe-vscode)** · [Features](#whats-included) · [Getting Started](#get-started-in-3-steps) · [User Guide](docs/index.md) · [Diagnostics](docs/diagnostics/README.md) · [AI & MCP](docs/ai.md) · [Changelog](CHANGELOG.md) · [Report an Issue](https://github.com/saivineeth100/frappe-vscode/issues)

</div>

---

## Why Use Frappe Framework Support?

| When you need to… | The extension gives you… |
| --- | --- |
| Write DocType & field names accurately | Context-aware IntelliSense, hover info, semantic tokens, and Go to Definition across Python, JS, JSON, hooks, patches, and Jinja. |
| Catch Frappe bugs before runtime | **89 static diagnostics** and **56 native quick fixes** covering DocTypes, hooks, security, transactions, queries, patches, and translations. |
| Understand an unfamiliar app | Native **Frappe Explorer**, **5-tab DocType Inspector**, **Relationship Graph**, **Report Explorer**, and **Static SQL Preview**. |
| Work with AI coding assistants | An embedded **MCP server** (13 tools, 3 resources, 3 prompts) plus **5 Frappe/ERPNext Chat Skills** ready out of the box. |
| Run everyday Bench & site tasks | A **7-tab Bench Dashboard**, active site switcher, **typed `bench execute` / Click command dialogs**, and tiered safety confirmations. |
| Run tests, debug, and read logs | Native **VS Code Test Explorer** (`v14`/`v15`/`v16+`), one-click **`debugpy`**, and filtered, redacted **structured log streaming**. |
| Inspect a live site safely | **`.frappenb` Site Notebooks**, **Quick Record Peeker**, **Live vs. Workspace Diff**, and **Endpoint HTTP Workbench** — strictly opt-in. |
| Enforce rules in CI | Headless **NDJSON CLI validator** (`python/validate_ci.py`) running the exact same rule engine without VS Code. |

---

## What's Included

### Editor Intelligence & Source Navigation

![DocType completion, field completion, and cron hover preview in Frappe hooks.py](https://raw.githubusercontent.com/saivineeth100/frappe-vscode/main/docs/gif/doctype-field-cron-intellisense.gif)

Work with your own custom DocTypes, Custom Fields, and standard Frappe/ERPNext definitions directly in the editor  without running your app or hitting the database.

- **DocType & field completion:** Suggestions inside `frappe.get_doc`, `frappe.get_list`, `frappe.get_all`, `frappe.get_cached_doc`, `frappe.db.get_value`, `frappe.db.exists`, dict-doc calls, 4-tuple filter lists, `frappe.ui.form.on`, `frappe.db.*`, `frm.add_child`, `frm.set_value`, DocType JSON `fetch_from` and `eval:` expressions, `hooks.py` dotted paths, and `patches.txt` phase headers.
- **Navigation, hovers & hints:** Go to Definition, Find All References, Peek, signature help, DocType binding inlay hints, and hover provenance distinguishing base vs. Custom Field definitions.
- **Semantic highlighting:** Layered cleanly on top of Pylance and JavaScript tokens for `frappeDocType`, `frappeField`, `frappeEndpoint`, and `frappeHook` — with modifiers for Custom Fields, `@frappe.whitelist`, and `allow_guest=True`.
- **Inline CodeLenses:** Clickable lenses on controllers, schemas, and form scripts for `Frappe Hooks`, `py usages`, `js usages`, `schema refs`, `custom`, `reports`, **`▶ bench execute`**, and **`▶ bench <cmd>`** for custom Click CLI commands.
- **Static SQL Preview (read-only):** Preview compiled SQL shape and redacted bound parameters for supported `frappe.get_all` and `frappe.qb` expressions with zero database connection.
- **Rename-Impact Preview (read-only):** Inspect known usages, uncertain dynamic candidates, generated artifacts, and migration impact before renaming a DocType or field.
- **Jinja template intelligence:** Context-aware completion and navigation inside Print Formats and Web Views (`doc.*`, `doc.get_formatted(...)`, child-table nested loops, registered Jinja methods/filters, includes, and macros).
- **Translation catalogue tools:** Look up source CSV keys, placeholders, duplicates, and contexts right from VS Code.

[Read the editor intelligence guide](docs/editor-intelligence.md) · [Jinja templates guide](docs/templates.md)

---

### 89 Static Diagnostics & 56 Quick Fixes

![Frappe static diagnostics in the Problems panel and native Quick Fix menu](https://raw.githubusercontent.com/saivineeth100/frappe-vscode/main/docs/gif/diagnostics-quick-fixes.gif)

Catch framework-specific mistakes across Python, JavaScript, DocType JSON, `hooks.py`, `patches.txt`, and `modules.txt`. The catalog covers **89 canonical `FR-*` rules across 16 categories** (**103 detection branches** — **75 enabled by default**, including mandatory syntax checking, and **14 opt-in**).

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

For example, when a field name is misspelled on `Sales Invoice`:

**What changes:** `grand_totl` → **`grand_total`** — replace with a verified field on `Sales Invoice`.

<details>
<summary>View before and after example</summary>

```python
# Before: misspelled field name
frappe.db.get_value("Sales Invoice", name, "grand_totl")

# After: verified field name
frappe.db.get_value("Sales Invoice", name, "grand_total")
```

</details>

- **56 native quick actions** (`frappe.fix.*`), including guided Refactor Previews (`needsConfirmation`) for multi-file or behavior-sensitive edits.
- **Fix All Safe Local Diagnostics** applies only 3 certified behavior-preserving fixes (`replace-compatible-api`, `replace-compatible-hook`, `rename-keyword`) in the active file — never silently rewriting workspace code.
- **Granular control:** Configure rules globally, per app, or per site, or turn everything off with `frappe-vscode.diagnostics.enabled: false`.

[Browse all 89 rules](docs/diagnostics/README.md) · [Configure rules & suppressions](docs/diagnostics/configuration.md) · [Quick actions reference](docs/diagnostics/quick-actions.md)

---

### AI & Embedded MCP Server

Give supported AI coding assistants structured, grounded access to your Frappe workspace via the embedded localhost **Model Context Protocol (MCP)** server (enabled by default, local and authenticated).

- **11 read-only MCP tools:** `get_effective_doctype`, `trace_doctype_hooks`, `resolve_frappe_symbol`, `search_whitelisted_apis`, `find_doctype_references`, `find_field_usages`, `explain_permission_chain`, `list_bench_commands`, `list_scheduler_jobs`, `find_api_usages`, and `validate_frappe_file`.
- **2 opt-in Bench tools** *(disabled by default via `frappe-vscode.mcp.allowBenchExecution`)*: `run_frappe_tests` and `inspect_live_customizations`.
- **3 MCP resources:** `frappe://bench/overview`, `frappe://hooks/merged`, `frappe://hooks/traced`.
- **3 MCP prompts:** `scaffold-safe-override`, `create-whitelisted-api`, `write-idempotent-patch`.
- **5 bundled VS Code Chat Skills** (auto-activated in Frappe workspaces): `frappe-controllers`, `erpnext-safe-extensions`, `frappe-queries-and-perf`, `frappe-client-scripts`, and `frappe-patches-and-fixtures` — plus workspace instructions (`chatInstructions`).
- **Works with external clients:** Run **Frappe: Extension: Copy / Generate MCP Config** for Claude Code, Cursor, and other MCP clients, or **Frappe: Extension: Sync AI Agent Skills to Workspace** to export skills with a full preview.

*Example questions to ask your assistant:*
> "Which fields does Sales Invoice have in my workspace, including custom fields?"
> "Trace every hook and controller override attached to Delivery Note."
> "Where is this whitelisted API called from JS, Python, and routes?"

[Set up AI & MCP](docs/ai.md)

---

### Native Explorer, DocType Inspector & Relationship Graph

- **Frappe Explorer (`frappe_explorer`):** Native VS Code TreeView with category switching (**All**, **DocTypes**, **Reports**, **Hooks**), fast FTS5 search across 7 entity kinds (`doctype`, `field`, `symbol`, `endpoint`, `hook`, `report`, `command`), **Installed** vs. **Custom** badges, expandable **Commands** & **Hooks** (with human-readable cron descriptions and invalid-cron warnings), traced `frappe.get_hooks()` call sites, inline open actions (Controller, Client Script, JSON Schema, Copy Name), and **Desk Quick-Open**.
- **5-tab DocType Inspector:** Inspect **Fields** (base vs. source-effective with Custom Fields & Property Setters), **Hooks** (execution chains), **Files**, **Tests**, and **Graph** in one read-only panel.
- **Relationship Graph:** Visually trace `Link`, `Table`, `Table MultiSelect`, `Dynamic Link`, and incoming references — cycle-safe and searchable.
- **Report Source Explorer:** Inspect report metadata, literal JS filter definitions, and Python/SQL source without executing queries.

[Explore apps & inspect DocTypes](docs/explorer-and-doctype-inspector.md)

---

### Bench Dashboard & Site Management

Manage everyday Bench work inside VS Code with a **7-tab React Bench Dashboard** (`Overview`, `Sites`, `Apps`, `Processes`, `Maintenance`, `Commands`, `Health`) — plus keyboard-first Command Palette shortcuts and a Quick Menu (`Frappe: Extension: Show Quick Menu`).

![7-tab Frappe Bench Dashboard with active site, modes, sites, apps, commands, and live health probes](https://raw.githubusercontent.com/saivineeth100/frappe-vscode/main/docs/gif/bench-dashboard-commands.gif)

| Inspect any Bench command (`bench init`) | Run commands with typed inputs (`bench list-apps`) |
| :---: | :---: |
| ![Inspecting bench init options, types, defaults, and source location in the Commands tab](https://raw.githubusercontent.com/saivineeth100/frappe-vscode/main/docs/gif/bench-commands-init-info.gif) | ![Running bench list-apps through the typed approval dialog and viewing live output](https://raw.githubusercontent.com/saivineeth100/frappe-vscode/main/docs/gif/bench-run-list-apps.gif) |

- **Sites & backups:** Inline **New Site** form with live validation, mode toggles (Developer Mode, Maintenance Mode, Scheduler), Backup with SHA-256 verification, Restore, Clone, `/etc/hosts` preview, and typed-confirmation Drop Site.
- **Apps & scaffolding:** App inventory with branch/dirty status, install status, per-app editor feature toggles, inline **Get App** and **New App** forms.
- **Processes & health:** Start/stop/restart extension-owned dev server and asset watcher groups, and run read-only probes for Python, Bench, Node/Yarn, database, Redis, workers, and scheduler.
- **Typed CLI execution:** Click **`▶ bench execute`** above public Python callables or **`▶ bench <cmd>`** above Click commands (`Choice`, flags, `IntRange`, masked password inputs, `--site`, and terminal reuse).
- **Tiered safety model:**
  - *Direct (Tier 1):* Clear cache, clear website cache, build/watch assets, open Python/DB console, and manage extension-owned dev servers run right away against the visible active site.
  - *Confirmed (Tier 2):* Mutating or destructive commands (`new-site`, `drop-site`, `migrate`, `reload-doc`, `export-fixtures`, `install-app`, backup/restore/clone, `bench execute`) show a **VS Code-themed confirmation card** with the exact host, site, and command preview first.
- **Flexible scoping:** Switch the active editor site independently of `bench use`, and mute editor noise in specific apps via `frappe-vscode.lsp.disabledApps` / `disabledAppsBySite`.

[Manage your Bench and sites](docs/bench-and-sites.md)

---

### Testing, Debugging & Structured Logs

![Running Frappe integration tests via the native Testing view with approval dialog and live pass/fail output](https://raw.githubusercontent.com/saivineeth100/frappe-vscode/main/docs/gif/test-explorer-run.gif)

- **Native VS Code Test Explorer:** Static discovery (zero Python imports) supporting `FrappeTestCase`, `IntegrationTestCase`, `UnitTestCase`, `unittest.TestCase`, custom `*TestCase`/`*TestSuite`/`BaseTest*` bases, subclasses, `async def test_*`, and `@parameterized.expand` literal cases.
  - Switch between **App → Module → File → Class → Method → Case** and **Flat File List** from the Testing toolbar.
  - Version-aware CLI selectors across **Frappe `v14`, `v15`, and `v16+`** (`--app`, `--module-def`, `--module-list-path`, `--module`, `--case`, `--test`).
  - Pre-run `allow_tests` & dev-dependency checks, live per-test pass/fail/skip streaming, failure peek locations, gutter ▶ icons, and **Rerun Failed**.
- **One-click `debugpy` debugging:** Debug web, worker, or test selections while preserving your existing `launch.json` entries.
- **Structured log streaming:** Bounded 1 MiB rings per stream with process/severity/static-asset filtering, secret redaction, and explicit rotation/gap markers.

[Testing, debugging and logs guide](docs/testing-debugging-and-logs.md)

---

### Live-Site Workbench (Opt-In & Explicit)

All live operations are strictly opt-in, site-scoped, and never run automatically on open or save:

- **`.frappenb` Site Notebooks:** Run isolated Python cells against the active site with explicit confirmation; outputs are never written back to source files.
- **Quick Record Peeker:** Read-only, server-enforced ACL previews with explicit field selection and pagination.
- **Live vs. Workspace Diff:** Compare DocTypes, Custom Fields, Property Setters, Scripts, Print Formats, Reports, and Fixtures with typed diffs.
- **Endpoint HTTP Workbench:** Override-aware request previews, per-request confirmation, masked auth headers, and zero automatic redirects or retries.

[Live-site workbench guide](docs/live-site-workbench.md)

---

### Snippets, Scaffolding & Headless CI

- **22 native VS Code snippets** (expand with `Tab`):
  - **Python (14):** `fwhitelist`, `fwhitelist_guest`, `fgetlist`, `fgetall`, `fqb`, `fdbget`, `fdbset`, `fdbsetsingle`, `fgetdoc`, `fnewdoc`, `fdocevents`, `fscheduler`, `foverride`, `ffixtures`
  - **JavaScript (8):** `fform`, `fcall`, `fxcall`, `ffrmcall`, `fdbget`, `fdblist`, `fbtn`, `fbtng`
- **5 previewed multi-file scaffolds** (Refactor Preview before writing): New Patch, New Whitelisted API / Background Job, New Scheduled Job, Generate TypeScript Interface (`.d.ts`), and Generate Fixture Filter Snippet.
- **Headless CI validation (`python/validate_ci.py`):** Run the exact same diagnostic engine in CI pipelines and stream machine-readable NDJSON (schema v1) with deterministic exit codes (`0` clean, `1` findings, `2` incomplete/invalid).

[Snippets & scaffolding](docs/snippets-and-scaffolding.md) · [Headless CI validation](docs/ci-validation.md)

---

## Fast, Local & Safe by Design

- **Zero runtime `import frappe`:** Static analysis never imports or executes your workspace code.
- **Fast incremental index:** Single normalized **SQLite + FTS5** cache using a `(dev, ino, mtime_ns, size)` fast-path — unchanged files are never re-hashed on warm startup.
- **Works offline:** Source intelligence, diagnostics, Explorer, Inspector, and Static SQL Preview work even when no site or database is running.
- **Low memory overhead:** On-demand tree loading, bounded log/output rings, and webviews that persist state without `retainContextWhenHidden: true`.
- **Secrets stay redacted:** Sensitive values and tokens are redacted before buffering, logging, or display.

---

## Get Started in 3 Steps

1. **Install** **Frappe Framework Support for VS Code** from the Extensions view, or run:

   ```bash
   code --install-extension saivineeth.frappe-vscode
   ```

2. **Open** your Frappe Bench or app workspace in VS Code (local, WSL, SSH, or Dev Container) and select your bench's Python interpreter.
3. **Start coding** — open any Python controller, JavaScript form script, or `hooks.py`. Use the **Frappe** sidebar for Explorer and AI & MCP, and the **Problems** panel for diagnostics.

### Requirements

| Requirement | Details |
| --- | --- |
| VS Code | `1.109.0` or later |
| Required dependency | Microsoft Python (`ms-python.python`) |
| Python runtime | Standard 64-bit CPython `3.11`–`3.14` (required for native JS `tree-sitter` analysis; Python & DocType JSON work even if JS parsing is unavailable) |
| Frappe versions | Versioned API & hooks registry for `v15` and `v16` (`auto` detected by default); Test Explorer also supports `v14` CLI selectors |

### Common Settings

```json
{
  "frappe-vscode.benchPath": "/home/frappe/frappe-bench",
  "frappe-vscode.frappeVersion": "auto",
  "frappe-vscode.diagnostics.enabled": true,
  "frappe-vscode.mcp.enabled": true,
  "frappe-vscode.lsp.disabledApps": []
}
```

See the full [Commands and Settings Reference](docs/reference.md) for all 20 settings and 58 contributed commands (21 top-level in the Command Palette + Quick Menu and contextual menus).

---

## Documentation

| Guide | What it covers |
| --- | --- |
| [Getting Started](docs/getting-started.md) | Installation, bench detection, Python runtime, cache maintenance |
| [Editor Intelligence](docs/editor-intelligence.md) | Completions, navigation, semantic highlighting, Static SQL, Rename Impact |
| [Diagnostics](docs/diagnostics/README.md) | All 89 `FR-*` rules, [configuration](docs/diagnostics/configuration.md), and [56 quick actions](docs/diagnostics/quick-actions.md) |
| [AI & MCP](docs/ai.md) | Embedded MCP server, external clients, Chat Skills, validation tool |
| [Bench & Sites](docs/bench-and-sites.md) | 7-tab dashboard, site/app lifecycle, Bench CLI commands, tiered safety |
| [Explorer & Inspector](docs/explorer-and-doctype-inspector.md) | Native TreeView, 5-tab Inspector, Relationship Graph, Reports |
| [Testing, Debugging & Logs](docs/testing-debugging-and-logs.md) | Test Explorer, `debugpy`, structured log streaming |
| [Live-Site Workbench](docs/live-site-workbench.md) | `.frappenb` notebooks, Record Peeker, metadata diff, HTTP workbench |
| [Snippets & Scaffolding](docs/snippets-and-scaffolding.md) | Native snippets and previewed multi-file generators |
| [Jinja Templates](docs/templates.md) | Template context, child-table loops, Jinja hooks |
| [Headless CI Validation](docs/ci-validation.md) | `validate_ci.py`, NDJSON schema v1, exit codes |
| [Troubleshooting](docs/troubleshooting.md) | Common setup issues, parser checks, index cache tools |

---

## Open Source & Community

Frappe Framework Support for VS Code is open source under the [MIT License](LICENSE).

If it saves you time on Frappe or ERPNext projects, please consider [leaving a Marketplace review](https://marketplace.visualstudio.com/items?itemName=saivineeth.frappe-vscode&ssr=false#review-details) or [starring the repository on GitHub](https://github.com/saivineeth100/frappe-vscode).

[Report a Bug](https://github.com/saivineeth100/frappe-vscode/issues/new?template=01-bug.yml) · [Diagnostic Feedback](https://github.com/saivineeth100/frappe-vscode/issues/new?template=02-diagnostic.yml) · [Suggest a Feature](https://github.com/saivineeth100/frappe-vscode/issues/new?template=03-feature.yml) · [Support](SUPPORT.md) · [Contribute](CONTRIBUTING.md) · [Security](SECURITY.md) · [Sponsor](https://github.com/sponsors/saivineeth100)

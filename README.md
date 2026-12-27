# Frappe Framework Support for VS Code

> This guide describes the intended feature set. Check the installed extension and release notes for available features, supported versions and platforms.

[![Visual Studio Marketplace Version](https://img.shields.io/visual-studio-marketplace/v/saivineeth.frappe-vscode?label=Visual%20Studio%20Marketplace)](https://marketplace.visualstudio.com/items?itemName=saivineeth.frappe-vscode) [![Marketplace Installs](https://img.shields.io/visual-studio-marketplace/i/saivineeth.frappe-vscode?label=installs)](https://marketplace.visualstudio.com/items?itemName=saivineeth.frappe-vscode) [![Marketplace Rating](https://img.shields.io/visual-studio-marketplace/r/saivineeth.frappe-vscode?label=rating)](https://marketplace.visualstudio.com/items?itemName=saivineeth.frappe-vscode&ssr=false#review-details)

**Build Frappe and ERPNext apps faster. Catch mistakes while you code. Give your AI coding assistant the context it needs.**

Bring DocType-aware IntelliSense, cross-app navigation, framework-specific diagnostics, quick fixes and AI assistance into VS Code. Work with the apps, fields, hooks and APIs in your own Frappe workspace instead of constantly switching between source files and the Desk.

**[Install from VS Code Marketplace](https://marketplace.visualstudio.com/items?itemName=saivineeth.frappe-vscode)** · [User guide](docs/index.md) · [Report an issue](https://github.com/saivineeth100/frappe-vscode/issues)

## Why use Frappe Framework Support?

| When you need to… | The extension helps you… |
| --- | --- |
| Find a DocType or field | Complete names from your workspace and jump to definitions. |
| Catch mistakes before running your app | Check references, hooks, API usage and common Frappe pitfalls in the editor. |
| Understand an unfamiliar app | Explore modules, schemas, controllers, reports and DocType relationships. |
| Work with an AI coding assistant | Give supported clients structured access to your Frappe project context. |
| Run common Bench tasks | Access development commands without leaving VS Code. |

## 86 Frappe-aware diagnostics and quick fixes

Catch framework-specific issues in Python, JavaScript, DocType JSON, hooks and patches. The diagnostic catalog covers **86 rules across 14 categories**, with configurable defaults and guided quick actions.

- **Correctness:** find unknown DocTypes and fields, invalid relationships, unresolved hook targets and incompatible API calls.
- **Reliability:** review transaction boundaries, background jobs, patch registrations and repeated queries.
- **Security and maintainability:** review sensitive APIs, translation mistakes and optional team coding conventions.

For example, if `grand_totl` is not a field on your Sales Invoice DocType, the editor can flag the reference and offer a compatible field correction when one is available.

**What changes:** `grand_totl` → **`grand_total`** — use the existing field name.

<details>
<summary>View original and corrected examples</summary>

```python
# Before: misspelled field name
frappe.db.get_value("Sales Invoice", name, "grand_totl")

# After: use the actual field name
frappe.db.get_value("Sales Invoice", name, "grand_total")
```

</details>

**Corrected code**

```python
frappe.db.get_value("Sales Invoice", name, "grand_total")
```

Use the Problems panel to understand findings and the Quick Fix menu to review available actions. Not every warning is a defect, and not every diagnostic has a safe automatic fix. Optional style rules are off by default, so you can focus on issues relevant to your project.

[Explore all diagnostics](docs/diagnostics/README.md) · [Configure checks](docs/diagnostics/configuration.md) · [Use quick fixes](docs/diagnostics/quick-actions.md)

## IntelliSense that understands Frappe

Get DocType and field suggestions in supported Python and JavaScript APIs, including `frappe.get_doc`, `frappe.get_list`, `frappe.db.get_value` and `frappe.ui.form.on`. View hover information and navigate to the source of supported references.

Suggestions use the app metadata available in your workspace, helping you work with your own custom DocTypes and fields as well as standard Frappe and ERPNext definitions.

## Explore apps, DocTypes and relationships

Browse apps, modules, DocTypes, fields and reports in the Frappe sidebar. Open a controller or schema directly from the explorer, find a DocType by name, and inspect its relationship graph to understand connected records.

## Make AI assistance Frappe-aware

Use the embedded **Model Context Protocol (MCP)** server to give supported AI coding assistants relevant workspace information. Ask an assistant to inspect a DocType, trace its hooks, resolve a Python symbol, find a whitelisted API, locate references or validate a file.

- Connect supported VS Code AI clients through the embedded MCP server.
- Use **Frappe: Copy / Generate MCP Config** for supported external clients such as Claude Code and Cursor.
- Sync the included Frappe and ERPNext agent skills into your workspace for more framework-aware coding assistance.

The embedded MCP connection is local and authenticated. Review what your chosen AI client receives and its data-handling settings.

[Set up AI and MCP](docs/ai.md)

## Everyday Bench workflows

Open common Bench commands for migration, building assets, clearing cache, opening the console and streaming logs. Scaffold patches, whitelisted APIs and background jobs, or generate fixture filter snippets. Check the selected site before running operations that change your environment.

[Explore all features](docs/features.md)

## Get started in three steps

1. Install **Frappe Framework Support for VS Code** from the Extensions view, or run:

   ```bash
   code --install-extension saivineeth.frappe-vscode
   ```

2. Open your Frappe Bench or app workspace in VS Code, including the appropriate remote environment if applicable. Select the correct Python interpreter.
3. Open a Python controller or JavaScript form script and start typing. Use the Frappe sidebar to explore your apps and the Problems panel to review findings.

If the bench is not detected automatically, set `frappe-vscode.benchPath` in VS Code Settings.

[Installation and setup guide](docs/getting-started.md) · [Troubleshooting](docs/troubleshooting.md)

## Open source and community

Frappe Framework Support for VS Code is open source under the [MIT License](https://github.com/saivineeth100/frappe-vscode/blob/main/LICENSE).

If the extension helps your development workflow, consider [leaving a Marketplace review](https://marketplace.visualstudio.com/items?itemName=saivineeth.frappe-vscode&ssr=false#review-details) or [starring the project on GitHub](https://github.com/saivineeth100/frappe-vscode). Your feedback helps prioritize improvements.

[Report an issue](https://github.com/saivineeth100/frappe-vscode/issues/new/choose) · [Suggest a feature](https://github.com/saivineeth100/frappe-vscode/issues/new?template=03-feature.yml) · [Contribute](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [Sponsor development](https://github.com/sponsors/saivineeth100)

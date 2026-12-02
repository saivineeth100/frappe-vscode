# Frappe Framework Support for VS Code

**Deterministic Language Intelligence, Native MCP Server, and Version-Aware Agent Skills for AI-Assisted Frappe & ERPNext Development.**

[Install from Visual Studio Marketplace](https://marketplace.visualstudio.com/items?itemName=saivineeth.frappe-vscode)

## What's Included

- **Error-Tolerant Language Intelligence (LSP):** DocType and fieldname autocomplete (`frappe.get_doc`, `frappe.get_all`, `frappe.get_list`, `frappe.db.*`, `frappe.qb.DocType`, JS `frappe.ui.form.on`), hover documentation, go-to-definition, and live diagnostics powered by pure-Python `parso` without modifying your bench environment.
- **Frappe Apps & AI Webviews:** Browse installed apps in `sites/apps.txt` order, modules, DocTypes, fields, and reports in the **Apps** sidebar view, and inspect bench mode, MCP endpoint port, hook counts, and opaque hook warnings in **AI & MCP**.
- **Zero-Config Embedded MCP Server:** Automatically starts a localhost Streamable HTTP MCP server (`127.0.0.1`, Bearer-authenticated) for VS Code Agent Mode / Copilot with 6 deterministic tools (`get_effective_doctype`, `trace_doctype_hooks`, `resolve_frappe_symbol`, `search_whitelisted_apis`, `find_doctype_references`, `validate_frappe_file`), 2 resources (`frappe://bench/overview`, `frappe://hooks/merged`), and 3 prompts.
- **External AI Client Support (`stdio`):** Export a ready-to-use `.mcp.json` via **Frappe: Copy / Generate MCP Config** for Cursor, Claude Code, Windsurf, or CLI agents.
- **Version-Aware Agent Skills:** Ships native `chatInstructions` and 5 Frappe/ERPNext `SKILL.md` playbooks active inside Frappe workspaces, plus **Frappe: Sync AI Agent Skills to Workspace** for `.agents/skills/`, `.github/instructions/`, and `.cursor/rules/`.

![Intellisense](docs/gif/frappe_intellisense.gif)

![Tree View](docs/gif/frappe_tree_view.gif)

## Migration Note (Existing Users)

All existing DocType navigation, schema browsing, and autocomplete features remain intact—now backed by a decoupled `frappe_engine` with SQLite WAL caching, live unsaved buffer awareness, and zero runtime `import frappe` side effects.

## Support

Contributions, issues, and feature ideas are welcome on [GitHub Issues](https://github.com/saivineeth100/frappe-vscode/issues) and [Discussions](https://github.com/saivineeth100/frappe-vscode/discussions/categories/ideas). If you find this useful, please star the repo or [sponsor](https://github.com/sponsors/saivineeth100).

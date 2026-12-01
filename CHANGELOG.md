# Change Log

All notable changes to the `frappe-vscode` extension are documented here.

## Unreleased

### Added
- Headless `python/frappe_engine/` core with bundled pure-Python `parso 0.8.7`, SQLite WAL disk cache (`globalStorageUri`), live `.py`/`.js`/`.json` editor buffer overlay, and non-overridable secret/symlink denylist (`security.py`).
- Error-tolerant `parso_analyzer.py`, pure-Python state-machine `js_analyzer.py`, budgeted static `hooks_evaluator.py`, and non-executing `PathFinder` `dep_inspector.py`.
- Effective DocType `schema_merger.py` (base JSON + `fixtures/*.json` + `<module>/custom/*.json` + controller/override methods), `schema_compressor.py` (`>=75%` token reduction), and unified deterministic `validator.py` wired to LSP diagnostics.
- Zero-dependency stdlib Streamable HTTP MCP server (`mcp_server.py`) with VS Code `McpServerDefinitionProvider` auto-registration, plus `mcp_stdio.py` and `Frappe VSCode: Copy / Generate MCP Config` for external agents.
- Bundled Frappe/ERPNext `chatInstructions` and 5 `chatSkills` (`skills/`) gated on `frappe-vscode.isBenchWorkspace`, plus `Frappe VSCode: Sync AI Agent Skills to Workspace`.
- Optional gated `bench_bridge.py` (`frappe-vscode.mcp.allowBenchExecution`, disabled by default), dedicated `Frappe AI / MCP` Output Channel, Status Bar QuickPick menu, and TreeView **AI & MCP** section.
- End-to-end LSP and engine/MCP/security/fuzz test suites (`python/tests/test_*.py`).

### Changed
- Raised minimum supported VS Code version to `^1.109.0` to support native `contributes.chatSkills`, `contributes.chatInstructions`, and `contributes.mcpServerDefinitionProviders`.
- Replaced runtime `import frappe` in `frapee_parser.py` with static `frappe_engine` parsing and added single-app workspace support.
- Upgraded `vscode-languageclient` (`^12.0.0`), `@vscode/python-extension` (`^1.0.6`), `fs-extra` (`^11.4.1`), `typescript` (`~6.0.3`), `eslint` (`^10.16.0` flat config), `typescript-eslint` (`^8.74.0`), `@vscode/vsce` (`^4.1.1`), `webpack` / `webpack-cli`, and `prettier`.
- Upgraded bundled Python language-server stack to `pygls` `3.0.0` with `lsprotocol` `2025.0.0`.
- Switched VS Code Python debug launch configurations to `debugpy`.

## 0.0.2

- Initial preview releases and Query Builder / Report tree-view support. See [GitHub Releases](https://github.com/saivineeth100/frappe-vscode/releases) for historical release notes.

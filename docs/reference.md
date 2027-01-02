# Commands, Settings & Contributions Reference

[User guide](index.md) · [Getting started](getting-started.md) · [Diagnostics configuration](diagnostics/configuration.md)

Single authoritative reference for all commands, settings, views, semantic token scopes, and AI/MCP contributions in Frappe Framework Support for VS Code.

---

## 1. Settings

### Workspace, Bench & Runtime
| Setting | Type | Default | Scope | Description |
|---|---|---|---|---|
| `frappe-vscode.benchPath` | `string` | `""` | `resource` | Absolute path to your Frappe Bench. When empty, the extension auto-detects via upward walk or `bench find`. |
| `frappe-vscode.benchExecutable` | `string` | `""` | `resource` | Optional path to the `bench` CLI executable used by Bench commands and Test Explorer. |
| `frappe-vscode.frappeVersion` | `string` | `"auto"` | `resource` | Target Frappe Framework version (`"auto"`, `"15"`, `"16"`, `"17"`, etc.) for the versioned API and hooks registry. |
| `frappe-vscode.interpreter` | `string[]` | `[]` | `resource` | Explicit Python executable (and optional args) for the language server, overriding `ms-python.python`. |
| `frappe-vscode.importStrategy` | `"useBundled" \| "fromEnvironment"` | `"useBundled"` | `window` | Load pure-Python server libraries from `bundled/libs` first (`useBundled`) or prefer the active Python environment (`fromEnvironment`). |
| `frappe-vscode.path` | `string[]` | `[]` | `resource` | Custom executable path overriding the default Python LSP server launch. |
| `frappe-vscode.args` | `string[]` | `[]` | `resource` | Extra CLI arguments passed to the language server. |
| `frappe-vscode.showNotifications` | `"off" \| "onError" \| "onWarning" \| "always"` | `"off"` | `machine` | Controls popup notifications emitted by the language server. |

### Editor, Semantic Highlighting & Per-App LSP Toggles
| Setting | Type | Default | Scope | Description |
|---|---|---|---|---|
| `frappe-vscode.semanticHighlighting.enabled` | `boolean` | `true` | `window` | Enable Frappe semantic tokens layered on top of Pylance (Python) and JavaScript highlighting. |
| `frappe-vscode.semanticHighlighting.mode` | `"auto" \| "frappeOnly" \| "off"` | `"auto"` | `window` | `auto` merges safely with upstream range tokens and yields to full-only providers; `frappeOnly` emits only Frappe tokens; `off` disables them. |
| `frappe-vscode.inlayHints.enabled` | `boolean` | `true` | `window` | Enable Frappe inline type and field inlay hints (for example `Link` target types and DocType hints). |
| `frappe-vscode.lsp.disabledApps` | `string[]` | `[]` | `window` | App names with Frappe editor features muted across this workspace. |
| `frappe-vscode.lsp.disabledAppsBySite` | `object` | `{}` | `window` | Map of `siteName -> string[]` of additional apps with Frappe editor features muted for that site. |

### Diagnostics
| Setting | Type | Default | Scope | Description |
|---|---|---|---|---|
| `frappe-vscode.diagnostics.enabled` | `boolean` | `true` | `window` | Master switch for Frappe diagnostics. Setting `false` disables all extension diagnostics. |
| `frappe-vscode.diagnostics.rules` | `object` | `{}` | `window` | Per-rule overrides keyed by canonical `FR-*` code (`{ "enabled": bool, "severity": "error"\|"warning"\|"info" }`). |
| `frappe-vscode.diagnostics.suppressions` | `array` | `[]` | `window` | Workspace-level scoped suppressions (`[{ "paths": [...], "rules": [...], "reason": "..." }]`). |
| `frappe-vscode.diagnostics.apps` | `object` | `{}` | `window` | Per-app diagnostic enablement, `severityMap`, and rule overrides. |
| `frappe-vscode.diagnostics.sites` | `object` | `{}` | `window` | Per-site diagnostic policies (with optional nested `apps` overrides). |

### AI & MCP
| Setting | Type | Default | Scope | Description |
|---|---|---|---|---|
| `frappe-vscode.mcp.enabled` | `boolean` | `true` | `window` | Start the embedded localhost Streamable HTTP MCP server and register it with VS Code AI tools. |
| `frappe-vscode.mcp.allowBenchExecution` | `boolean` | `false` | `resource` | Opt-in to allowlisted local Bench MCP tools (`run_frappe_tests`, `inspect_live_customizations`). Disabled by default. |

---

## 2. Commands

Commands marked **Tier 1** run directly against the visible active site; **Tier 2** commands show an explicit confirmation/preview before mutating state. The Command Palette stays clean with **20 primary top-level commands** visible by default; the remaining contextual/secondary commands are accessible via **Frappe: Show Quick Menu** (`frappe-vscode.showQuickMenu`), CodeLens, Explorer title/item context menus, or keybindings.

### Quick Menu, Navigation & Views
| Command ID | Title | Guide |
|---|---|---|
| `frappe-vscode.showQuickMenu` | Frappe: Extension: Show Quick Menu | [Bench and sites](bench-and-sites.md) |
| `frappe-vscode.findDocType` | Frappe: Extension: Find DocType | [Explorer and Inspector](explorer-and-doctype-inspector.md) |
| `frappe-vscode.openDocTypeInspector` | Frappe: Extension: Open DocType Inspector | [Explorer and Inspector](explorer-and-doctype-inspector.md) |
| `frappe-vscode.openInDesk` | Frappe: Bench: Open DocType in Desk | [Explorer and Inspector](explorer-and-doctype-inspector.md) |
| `frappe-vscode.showDocTypeGraph` | Frappe: Extension: Show DocType Relationship Graph | [Explorer and Inspector](explorer-and-doctype-inspector.md) |
| `frappe-vscode.openReportDetail` | Frappe: Extension: Inspect Report Source | [Explorer and Inspector](explorer-and-doctype-inspector.md) |
| `frappe-vscode.searchExplorer` | Frappe: Extension: Search Explorer | [Explorer and Inspector](explorer-and-doctype-inspector.md) |
| `frappe-vscode.setExplorerCategory` | Frappe: Extension: Switch Explorer Category | [Explorer and Inspector](explorer-and-doctype-inspector.md) |
| `frappe-vscode.clearExplorerFilter` | Frappe: Extension: Clear Explorer Filter | [Explorer and Inspector](explorer-and-doctype-inspector.md) |
| `frappe-vscode.showBenchDashboard` | Frappe: Bench: Dashboard | [Bench and sites](bench-and-sites.md) |
| `frappe-vscode.previewRenameImpact` | Frappe: Extension: Preview Rename Impact (Read-Only) | [Editor intelligence](editor-intelligence.md) |
| `frappe-vscode.previewStaticSql` | Frappe: Extension: Preview Static SQL (Read-Only) | [Editor intelligence](editor-intelligence.md) |
| `frappe-vscode.lookupTranslations` | Frappe: Extension: Lookup Translation Catalogue | [Editor intelligence](editor-intelligence.md) |
| `frappe-vscode.refreshApps` | Frappe: Extension: Refresh Apps Explorer | [Explorer and Inspector](explorer-and-doctype-inspector.md) |
| `frappe-vscode.restart` | Frappe: Extension: Restart Language Server | [Troubleshooting](troubleshooting.md) |
| `frappe-vscode.showLogs` | Frappe: Extension: Show Language Server Logs | [Troubleshooting](troubleshooting.md) |

*(Explorer inline/context-menu item actions: `frappe-vscode.openDocTypeController` - Frappe: Open Python Controller; `frappe-vscode.openDocTypeClientScript` - Frappe: Open Client Script (.js); `frappe-vscode.openDocTypeSchema` - Frappe: Open JSON Schema; `frappe-vscode.copyName` - Frappe: Copy Name.)*

### Bench, Sites, Testing, Debugging & Cache
| Command ID | Title | Safety | Guide |
|---|---|---|---|
| `frappe-vscode.switchSite` | Frappe: Bench: Switch Active Site | Tier 0 (editor only; `bench use` Tier 2) | [Bench and sites](bench-and-sites.md) |
| `frappe-vscode.manageSite` | Frappe: Bench: Manage Site | Tier 0 preview / Tier 2 mutate | [Bench and sites](bench-and-sites.md) |
| `frappe-vscode.manageApps` | Frappe: Bench: Manage Apps & New App Wizard | Tier 0 inspect / Tier 2 mutate | [Bench and sites](bench-and-sites.md) |
| `frappe-vscode.checkEnvironmentHealth` | Frappe: Bench: Environment Health Check | Tier 0 (read-only probes) | [Bench and sites](bench-and-sites.md) |
| `frappe-vscode.serverControl` | Frappe: Bench: Server Control (Start / Stop / Restart) | Tier 1 (extension-owned groups) | [Bench and sites](bench-and-sites.md) |
| `frappe-vscode.benchMaintenance` | Frappe: Bench: Maintenance, Build & Fixtures | Tier 1 / Tier 2 (per recipe) | [Bench and sites](bench-and-sites.md) |
| `frappe-vscode.configureWorkspaceLspApps` | Frappe: Extension: Configure Workspace LSP Apps | Tier 0 | [Bench and sites](bench-and-sites.md) |
| `frappe-vscode.configureSiteLspApps` | Frappe: Extension: Configure Active Site LSP Apps | Tier 0 | [Bench and sites](bench-and-sites.md) |
| `frappe-vscode.benchClearCache` | Frappe: Bench: Clear Cache | Tier 1 | [Bench and sites](bench-and-sites.md) |
| `frappe-vscode.benchBuild` | Frappe: Bench: Build Assets | Tier 1 | [Bench and sites](bench-and-sites.md) |
| `frappe-vscode.benchConsole` | Frappe: Bench: Open Console | Tier 1 | [Bench and sites](bench-and-sites.md) |
| `frappe-vscode.benchMigrate` | Frappe: Bench: Migrate Active Site | Tier 2 (confirm) | [Bench and sites](bench-and-sites.md) |
| `frappe-vscode.benchExecuteCallable` | Frappe: Bench: Execute Callable | Tier 2 (confirm) | [Explorer and Inspector](explorer-and-doctype-inspector.md) |
| `frappe-vscode.runBenchCommand` | Frappe: Bench: Run Custom Command | Tier 2 (confirm) | [Bench and sites](bench-and-sites.md) |
| `frappe-vscode.showCommandDetail` | Frappe: Bench: View Command Details | Read-only | [Explorer and Inspector](explorer-and-doctype-inspector.md) |
| `frappe-vscode.debugFrappe` | Frappe: Bench: Debug Frappe (debugpy) | Tier 1 / Tier 2 | [Testing, debugging and logs](testing-debugging-and-logs.md) |
| `frappe-vscode.runAppTests` | Frappe: Bench: Run App Tests… | Tier 2 (themed approval) | [Testing, debugging and logs](testing-debugging-and-logs.md) |
| `frappe-vscode.groupTestsByModule` | Frappe: Tests: Group by Module | Tier 0 (Testing view toolbar) | [Testing, debugging and logs](testing-debugging-and-logs.md) |
| `frappe-vscode.ungroupTestsByModule` | Frappe: Tests: Show Flat File List | Tier 0 (Testing view toolbar) | [Testing, debugging and logs](testing-debugging-and-logs.md) |
| `frappe-vscode.streamBenchLogs` | Frappe: Bench: Stream Logs | Tier 0 | [Testing, debugging and logs](testing-debugging-and-logs.md) |
| `frappe-vscode.reindexBench` | Frappe: Extension: Rebuild Local Index Cache | Tier 0 | [Troubleshooting](troubleshooting.md) |
| `frappe-vscode.clearDiagnosticCache` | Frappe: Extension: Clear Diagnostic Cache | Tier 0 | [Troubleshooting](troubleshooting.md) |
| `frappe-vscode.showIndexStatistics` | Frappe: Extension: Show Index Statistics | Tier 0 | [Troubleshooting](troubleshooting.md) |

### Diagnostics & Scaffolding
| Command ID | Title | Guide |
|---|---|---|
| `frappe-vscode.applyDiagnosticAction` | Frappe: Apply Diagnostic Action | [Quick fixes](diagnostics/quick-actions.md) |
| `frappe-vscode.fixAllDiagnostics` | Frappe: Extension: Fix All Safe Local Diagnostics | [Quick fixes](diagnostics/quick-actions.md) |
| `frappe-vscode.validateWorkspace` | Frappe: Extension: Validate Workspace Diagnostics | [Diagnostics](diagnostics/README.md) |
| `frappe-vscode.cancelWorkspaceValidation` | Frappe: Extension: Cancel Workspace Validation | [Diagnostics](diagnostics/README.md) |
| `frappe-vscode.newPatch` | Frappe: Scaffold: New Patch | [Snippets and scaffolding](snippets-and-scaffolding.md) |
| `frappe-vscode.newWhitelistedApi` | Frappe: Scaffold: New Whitelisted API / Background Job | [Snippets and scaffolding](snippets-and-scaffolding.md) |
| `frappe-vscode.newScheduledJob` | Frappe: Scaffold: New Scheduled Job | [Snippets and scaffolding](snippets-and-scaffolding.md) |
| `frappe-vscode.generateTypeScriptInterface` | Frappe: Scaffold: Generate TypeScript Interface (.d.ts) | [Snippets and scaffolding](snippets-and-scaffolding.md) |
| `frappe-vscode.generateFixturesSnippet` | Frappe: Scaffold: Generate Fixture Filter Snippet | [Snippets and scaffolding](snippets-and-scaffolding.md) |

### Live-Site Workbench & AI / MCP
| Command ID | Title | Safety | Guide |
|---|---|---|---|
| `frappe-vscode.newSiteNotebook` | Frappe: Bench: New Site Notebook (.frappenb) | Tier 2 on cell run | [Live-site workbench](live-site-workbench.md) |
| `frappe-vscode.exportSiteNotebook` | Frappe: Bench: Export Site Notebook (.ipynb / .py) | Tier 0 (source only) | [Live-site workbench](live-site-workbench.md) |
| `frappe-vscode.revokeNotebookSession` | Frappe: Revoke Notebook Session Approval | Tier 0 (status pill) | [Live-site workbench](live-site-workbench.md) |
| `frappe-vscode.peekRecords` | Frappe: Bench: Quick Record Peeker | Tier 0 (server ACL) | [Live-site workbench](live-site-workbench.md) |
| `frappe-vscode.compareSiteMetadata` | Frappe: Bench: Compare Site Metadata with Workspace | Tier 0 (explicit read) | [Live-site workbench](live-site-workbench.md) |
| `frappe-vscode.openEndpointWorkbench` | Frappe: Bench: Open Endpoint HTTP Workbench | Tier 2 on Send | [Live-site workbench](live-site-workbench.md) |
| `frappe-vscode.copyMcpConfig` | Frappe: Extension: Copy / Generate MCP Config | Tier 0 | [AI and MCP](ai.md) |
| `frappe-vscode.syncSkills` | Frappe: Extension: Sync AI Agent Skills to Workspace | Tier 2 (preview) | [AI and MCP](ai.md) |

---

## 3. Views, Notebooks & Semantic Tokens

- **Activity Bar Views:** `frappe_explorer` (native App Explorer TreeView; the legacy `frappe_apps` webview tree has been retired) and `frappe_ai_mcp` (AI & MCP view).
- **Panels & Notebooks:** `frappe.doctypeInspector` (5-tab DocType Inspector), Bench Dashboard, Relationship Graph, Site Workbench, and `.frappenb` Notebook (`frappe-vscode.notebook`) with the zero-messaging `frappe-vscode.table-renderer` (`application/vnd.frappe-vscode.table+json`).
- **Semantic Token Types:** `frappeDocType` (`class`), `frappeField` (`property`), `frappeEndpoint` (`function`), `frappeHook` (`event`).
- **Semantic Token Modifiers:** `frappeCustom` (Custom Field), `frappeWhitelisted` (`@frappe.whitelist`), `frappeGuest` (`allow_guest=True`).
- **AI Contributions:** `mcpServerDefinitionProviders` (`frappe-vscode.mcp`), `chatInstructions` (`skills/frappe-workspace.instructions.md`), and 5 `chatSkills` (`frappe-controllers`, `erpnext-safe-extensions`, `frappe-queries-and-perf`, `frappe-client-scripts`, `frappe-patches-and-fixtures`).

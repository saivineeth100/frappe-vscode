# Change Log

All notable changes to **Frappe Framework Support for VS Code** are documented in this file.

## [Unreleased]

### Added
- Full 86-rule canonical `FR-*` static diagnostic catalog across 14 categories (97 branches, 9 upstream Semgrep selectors), 55 native VS Code quick actions (`frappe.fix.*`), prospective candidate overlay proof, and 3-action Manual Fix All (`Fix All Safe Local Diagnostics`).
- Lean SQLite v7 + FTS5 semantic index (`SqliteStore`, `SemanticQueryService`, `DiagnosticCacheStore` with LRU pruning, `SqliteDependencyStore` with partition-aware invalidation) and cache management commands (`Reindex Bench Cache`, `Clear Diagnostic Cache`, `Show Index Statistics`).
- Headless read-only CI validation CLI (`python/validate_ci.py`, NDJSON schema v1), MCP validation cutover (`validate_frappe_file`), paginated `frappe/get_data`, native Tree-sitter JS wheel layout alignment (`v15.py` delta + `v17.py` forward-hop scaffold), and strict AST layer-boundary / security read enforcement.

### Planned
- Native `frappe_explorer` TreeView, 5-tab DocType Inspector, Bench Dashboard, Site Backup/Restore/Clone, Static SQL Preview, Rename-Impact Preview, and Jinja template intelligence.
- Native VS Code declarative snippets (`contributes.snippets`) and previewed multi-file scaffolds (Patch, Whitelisted API Pair, Scheduled Job, TypeScript `.d.ts` generator).
- Live-Site Workbench (`.frappenb` notebook, Record Peeker, Live vs. Workspace Diff, Endpoint HTTP Workbench), and expanded MCP context bundles.

## [0.0.2]

### Added
- Pure-Python static Frappe engine (`parso`, SQLite WAL cache, zero runtime `import frappe`) and versioned Frappe API & hooks registry (`v15`/`v16`).
- Embedded localhost Streamable HTTP MCP server (`10` tools, `3` resources, `3` prompts), `Copy / Generate MCP Config`, and bundled VS Code Chat Skills & Instructions with `Sync AI Agent Skills to Workspace`.
- Semantic highlighting layered safely on Pylance/JS (`frappeDocType`, `frappeField`, `frappeEndpoint`, `frappeHook` + `frappeCustom`, `frappeWhitelisted`, `frappeGuest`).
- Per-workspace and per-site LSP app toggles (`configureWorkspaceLspApps`, `configureSiteLspApps`), DocType relationship graph, native Test Explorer foundation, Bench task commands, log streaming, and initial scaffolds.
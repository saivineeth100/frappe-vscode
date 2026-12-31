# Explore apps and inspect DocTypes

[User guide](index.md) · [Bench and sites](bench-and-sites.md)

The Explorer helps you find source files without searching the whole repository manually. The DocType Inspector brings fields, hooks, files, tests and relationships into one read-only view. Neither view requires a live database read.

**In this guide**

- [Explore the source workspace](#explore-the-source-workspace)
- [Inspect a DocType](#inspect-a-doctype)
- [Explore report source](#explore-report-source)
- [Compare live metadata only on request](#compare-live-metadata-only-on-request)
- [Troubleshooting](#troubleshooting)
- [Large workspaces](#large-workspaces)


## Explore the source workspace

1. Open the native **Frappe Explorer** (`frappe_explorer`). The view header shows live indexing/loading, error, empty-bench, active-filter, zero-match, and summary counts (`TreeView.description` / `TreeView.message`).
2. Switch browse categories between **All**, **DocTypes**, **Reports**, and **Hooks** from the view toolbar using **Switch Explorer Category** (`frappe-vscode.setExplorerCategory`), search the SQLite FTS5 index across all 7 entity categories (`all`, `doctype`, `field`, `symbol`, `endpoint`, `hook`, `report`, `command`) via **Search Explorer** (`frappe-vscode.searchExplorer`) or **Frappe Quick Menu** (`frappe-vscode.showQuickMenu`), and reset active category or search filters with **Clear Explorer Filter** (`frappe-vscode.clearExplorerFilter`).
3. Inspect app metadata directly in the tree: app versions, **Installed** vs **Custom** badges, module/DocType/report/hook counts, custom field provenance (`Custom · <app>`) and required (`*`) indicators, expandable **Commands** nodes (Click / bench CLI commands across custom apps, installed apps, and the versioned `frappe/bench` CLI registry - automatically prioritizing live workspace repo source whenever `frappe/bench` is open), and expandable **Hooks** nodes (`hooks.py` registrations with human-readable cron descriptions and invalid-cron warnings on `scheduler_events`, plus traced `frappe.get_hooks()` locations jumping directly to `file:line`).
4. Use inline hover actions on rows (DocType Inspector, Relationship Graph, **Open Client Script (.js)** (`frappe-vscode.openDocTypeClientScript`), **Open JSON Schema** (`frappe-vscode.openDocTypeSchema`), **Inspect Report Source**, and **Copy Name**) or the context menu for **Open Python Controller**, **Desk Quick-Open**, **Quick Record Peeker**, and **Compare Site Metadata with Workspace**. Dynamic, missing and ambiguous targets are shown as unresolved.

**Desk Quick-Open** opens a supported native list, form, Customize Form or Role Permissions destination for your selected site. A form needs an actual record identity or a supported native route. Singles use their own route; child tables do not automatically get standalone pages. A verified origin and remote mapping are required. Opening the browser does not prove login, record existence or permission.

## Inspect a DocType

Open the single-instance **DocType Inspector** from a supported source location or Explorer entry (**Open DocType Inspector**). The header displays DocType trait badges (`Submittable`, `Child Table`, `Single`), quick-open buttons for source files, and actions for **Interactive Graph**, **Compare with Live Site**, and **Open in Desk**. It keeps the same DocType, source revision and persisted view state (`getState`/`setState`) as you switch tabs or hide and reveal the panel.

| Tab | Use it to |
|---|---|
| Fields | Compare the base schema with source-effective fields, including Custom Fields and Property Setters; filter by search text, provenance (`Effective` / `Base Only` / `Custom Only`), `Required Only`, or field type; click `Link` / `Table` options to jump directly to the target DocType Inspector. |
| Hooks | Follow registrations and execution chains across `doc_events`, `override_doctype_class`, `extend_doctype_class`, Workflows, Client Scripts, and Permission Hooks; inspect ambiguous chains and jump to source definitions. |
| Files | Open the actual related source artifacts (`.json`, `.py`, `.js`). |
| Tests | See native Test Explorer discovery and status. Run or debug only through a separately selected test action. |
| Graph | Inspect outgoing and incoming relationships, jump directly to linked DocTypes, or open the interactive graph canvas. |

The base schema and source-effective schema are different views. Missing, explicit null and actual values stay distinct. If app order or merge precedence cannot be determined, the effective schema is marked incomplete. A required field, Link or permission hook does not prove live permission. Switching tabs never changes sites or queries live records.

### Follow execution chains

Use Hooks to trace controller inheritance, overrides/extensions, `doc_events`, client form handlers and permission hooks. Registration locations and actual function/class definitions are separate links. Local registration order is not the same as active app order or observed runtime execution. Conflicting overrides, cycles, imports or dynamic registrations may leave the chain incomplete.

Workflow and role-related source links are for inspection, not evaluating permission or running workflow transitions.

### Inspect relationships

The interactive **DocType Relationship Graph** shows Link, Table, Table MultiSelect and supported Dynamic Link relationships with a dynamic auto-sized SVG canvas, pan/zoom controls (`−`, `+`, `Fit`, `Reset`), edge kind and direction filters, and an accessible **List** view. For example, a `customer` Link and an `items` Table are separate edges to their respective schemas. Incoming links use the same source relationships in reverse. Parallel fields retain separate provenance; cycles, including a child referring to its parent, are shown without expanding forever.

A Dynamic Link with an unknown selector stays unresolved; a declared default is not a live record target. Dashboard and other nonstandard relationships have their own kind. Focus, search, filter, click nodes to re-center, open the current DocType in the Inspector, or use the list with the same filters. A bounded partial graph does not mean there are no more relationships.

Opening a node checks the current source and authorized target; switching context discards old results.

## Explore report source

Select the exact app, module and report. Inspect report metadata, literal JavaScript filter definitions and the Python or SQL source associated with the report type. A Script Report without Python is incomplete; a Query Report need not have a Python file. Known filter types, required flags and defaults are separated from dynamic or unresolved filters.

A prepared-report flag does not mean a report was run.

Review any suggested code insertion against the current source. The Explorer does not create companion files, run SQL or implement a report builder. Open the native Desk report creation or run destination separately when available.

## Compare live metadata only on request

The Inspector is source-only by default. Choose an explicit comparison through the [live-site workbench](live-site-workbench.md) to read authorized metadata from the selected site. The diff preserves typed values, identity and meaningful order. Missing data cannot be inferred from denied, unknown or incomplete access.

The comparison cannot apply changes, sync files, import or migrate. Fixture export is a separate reviewed [maintenance operation](bench-and-sites.md#maintenance-build-and-console).

## Troubleshooting

| What you see | What it means |
|---|---|
| No source target | The target may be missing, ambiguous or unresolved; don't guess a file. |
| Partial effective schema | A source contributor or its ordering is unknown. |
| Stale graph or tab | Refresh the selected source; don't reuse a previous site's result. |
| Desk link unavailable | Check the selected origin, remote mapping and supported route. |
| Live side denied or incomplete | Equality, additions and removals cannot be established for that scope. |

## Large workspaces

The Explorer loads children on demand from the SQLite source index. The Inspector uses the same source information for all five tabs. Active unsaved changes appear only in their authorized editor context. A stale response cannot replace your current selection. Opening these views does not query site records.

See [developer documentation](../developer-docs/bench-and-explorer.md) for query, lifecycle and resource details.

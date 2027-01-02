# Live-site workbench and static SQL preview

[Documentation home](index.md) · [Bench and sites](bench-and-sites.md) · [Inspector](explorer-and-doctype-inspector.md) · [Editor intelligence](editor-intelligence.md) · [Developer contracts](../developer-docs/live-site-workbench.md)

**In this guide**

- [Choose the authorized context](#choose-the-authorized-context)
- [Site-connected scratchpad / notebook](#site-connected-scratchpad--notebook)
- [Quick record peeker](#quick-record-peeker)
- [Static SQL preview](#static-sql-preview)
- [Compare active site metadata with workspace source](#compare-active-site-metadata-with-workspace-source)
- [Authorized endpoint HTTP workbench](#authorized-endpoint-http-workbench)
- [Limits and unavailable operations](#limits-and-unavailable-operations)
- [Notebook files and private execution](#notebook-files-and-private-execution)


## Choose the authorized context

Choose the workspace, host, Bench and site you intend to use. Review the account under which the operation will run. A connection does not give you permission to read every record or run every command. Live reads require your explicit request and server-enforced permissions. Notebook code and HTTP requests can modify data. Source-only inspection remains available when its own requirements are met.

Opening a view, switching site, reconnecting, reading metadata in the editor or restoring a notebook does not silently run, fetch or replay anything. Credentials stay in the existing secret broker and request-local scope; never enter secrets into a copied request or rely on a display mask as permission enforcement.

Stale context, revoked credentials and unknown permission must prevent new admission or current publication. All examples below use synthetic data and illustrative APIs, not qualified installed behavior.

## Site-connected scratchpad / notebook

Create or open a `.frappenb` notebook using the extension’s notebook command when available. The file stores cell source, order and language. Editing or saving does not run code. Choose a supported Python cell and check the code, current revision, site, account and possible effects before running it. A Python language selection alone does not establish that the site-connected kernel is available.

Confirm the exact developer execution context in the themed approval dialog before running the selected cell (per-cell confirmation is the default). You may optionally check **Approve this notebook on this site for 15 minutes** to skip repeated modals for the same notebook, host, Bench and site; approval is revoked automatically on site/Bench change, Workspace Trust loss, notebook close, expiry, or clicking the **Session Approved** status pill (`frappe-vscode.revokeNotebookSession`). Each Python cell displays a clickable **Site** status pill (to switch the active site), an **Isolated · Confirms** (or **Session Approved**) indicator, and the last run duration. Arbitrary Python may change database, filesystem, network and external systems, including commits. It is not read-only because it looks like a SELECT or print, and no sandbox or rollback is promised. A credential or trust checkbox alone is insufficient.

Use a separate supported read-only feature, such as Record Peeker, when you only need to inspect records.

For example, consider a notebook with two separate Python cells:

```python
print("alpha")
```

```python
print(previous_value)
```

Running the first cell runs only that cell on the selected site; its expected output is `alpha`. It does not run the second cell or any preceding cells. Each execution is isolated by default, so the second cell cannot assume that `previous_value` or earlier globals exist. Persistent state, if supported, requires a separate explicit context.

No hidden run-all, replay, implicit save, shell interpolation or Administrator fallback.

Inspect live-streamed bounded text and inert interactive results: stdout/stderr streams while the cell runs, and trailing expressions or `display(value, title=..., columns=...)` calls render via the built-in zero-messaging **Frappe Data Table** renderer (`Table | Chart | JSON`). Supported shapes include `frappe.get_list` / Document record lists, `frappe.db.sql` / `as_list=True` tuple rows, single dicts/`get_doc` key-value views, `pluck` scalar lists, and DataFrames (up to 500 rows / 768 KiB JSON per output, with explicit truncation badges). The renderer supports sorting, live filtering, column visibility toggling, pagination, row detail drawers for full untruncated values, Copy CSV/JSON/Markdown, and pure SVG Bar/Line charts for numeric columns; VS Code's **Change Presentation** switcher retains Markdown and JSON tree fallbacks. Uncaught Python exceptions render as structured error cards. HTML, JS and remote MIME are never executed or fetched. Unsafe output is redacted or omitted with a typed indication (sensitive keys inside structured tables are masked as `<redacted>` without corrupting JSON parsing); output is never saved into notebook source/history or indexed/exported to AI. Use the notebook toolbar **Export** button (`frappe-vscode.exportSiteNotebook`) for source-only `.ipynb` (nbformat 4.5, empty outputs) or `# %%` `.py` exports. Starter cells include `import frappe` for Pylance IntelliSense. Avoid credentials in authored source: the extension does not promise to remove user-written secrets.

Cancel before dispatch has no effect; cancel after dispatch may leave effects indeterminate even if the process exited. Reconciliation is separate from retry; no automatic retry or rollback. Late responses must not populate a different cell or site epoch.

## Quick record peeker

Open Record Peeker for a known DocType. Select the fields you need and enter a positive finite number of records (N). Review the site, account and sort order, then request the rows.

No automatic all-fields or wildcard selection or arbitrary SQL. General list preview is for supported regular DocTypes; Single, child and Virtual require their own proven permission-aware retrieval semantics or remain unsupported. The server must enforce row and field permissions; `get_all`, `ignore_permissions` and raw SQL/QB are not fallback paths.

Source schema is not proof of record permission. The peeker is read-only and not a CRUD client.

For example, request two Sales Invoice records with the `name` and `creation` fields, sorted by `creation desc`, then `name desc`. An authorized result for the example user Alice could look like this:

| Name | Creation (UTC) |
|---|---|
| I2 | 2026-01-02 00:00:00 |
| I1 | 2026-01-02 00:00:00 |

If I3 is on the next page, request it explicitly. Records and fields Alice cannot read (such as I9 or `token` in this example) must not be returned. The unique name resolves equal creation times. Creation is the default order only when supported; it is not the same as `modified`.

Continue with the next page using the structured **Previous** / **Next** pagination controls only while the same site, account, fields, ordering and context remain current. Changing any of them requires a new request. Paging does not promise snapshot isolation. Zero authorized rows differs from denied, unavailable, timed out or partial. A single oversized record requires an explicit narrower projection, not an incomplete JSON row labelled complete. Each page contains at most 100 rows or 1 MiB.

A qualified native Desk link remains a separate explicit action.

## Static SQL preview

Static `frappe.get_all` / `frappe.qb` SQL preview (`frappe-vscode.previewStaticSql`) is a **purely static editor feature** - it never connects to a live site, imports user code or runs SQL. See [Editor intelligence - Static SQL preview](editor-intelligence.md#static-sql-preview) for supported expressions, dialect quoting and safety boundaries.

## Compare active site metadata with workspace source

From the Inspector or workbench, choose the artifact and site you want to compare, then request the comparison explicitly. Choose base source or source-effective metadata as the workspace side; label both sides separately. The live side is a separately authorized acquisition with revision/receipt and coverage.

No implicit polling, no durable mirror, no changes when opening a native read-only diff. Match canonical artifact/field identity rather than labels or path stems. Qualified kinds can include DocType, Custom Field, Property Setter, Client/Server Script, Print Format, report and fixture artifacts; each needs its own proven serializer, identity and permission semantics.

Source script/template is never executed.

For example, a comparison with complete access to these selected fields might show:

| Key | Source | Live | Result |
|---|---|---|---|
| customer | Link | Link | Unchanged |
| amount | 10 | 12 | Changed |
| notes | Missing | null | Presence change |
| old_source | Data | Missing | Source-only |
| extra_live | Missing | Data | Live-only |

Meaningful relative ordering of `customer` and `amount` also changes. These are illustrative metadata values. Keep missing, null, empty and typed values distinct; retain significant whitespace and enabled/disabled scripts. Denied/unknown/incomplete is not absence and cannot justify an added/removed claim. Timestamp filters (if qualified) limit coverage; equal timestamps do not prove equal content.

A changed source or observed new receipt invalidates the current comparison. Explicit refresh is required. No automatic sync, migration, import, apply or edit. Export review delegates to the approved `fixtures` export configuration/Maintenance & Build registered fixture export workflow and does not itself write; it is not general export authority.

See the Inspector guide for source-only views.

## Authorized endpoint HTTP workbench

Start from a known endpoint in your source. The source view can show a method even when it cannot be invoked over HTTP; inspecting it does not give permission to call it. Before Send, resolve the exact effective route/override (including `override_whitelisted_methods` targets shown in the confirmation preview), supported verb, argument binding, target origin, site, principal, credential epoch and record context if applicable. A dotted endpoint and controller forwarding are distinct.

If the route or Server Script override is unknown, the verb is unsupported, or the source is stale, sending is unavailable. The extension never falls back to guest or administrator credentials.

Review required/optional arguments and qualified encoding, masked sensitive values and whether the operation can modify data. For example, a request preview may show:

| Field | Synthetic value |
|---|---|
| Origin | `https://test-a.example.test` |
| Route | `/api/method/sales.api.quote` |
| Method | POST |
| Principal | alice |
| Effect | Potential mutation |

```json
{"customer":"C1","limit":2}
```

This is an example preview, not a real endpoint or a request to send it. `customer` is a required string and `limit` an optional integer in the fixture; explicit null is not qualified. The installed framework must support the actual route and argument forwarding. Confirm each exact request once, including reviewed arguments and current credentials.

Changing the site, source, arguments, binding or principal requires a fresh preview and confirmation. Double-clicks, old intents and reconnects cannot replay. Requests are capped at 256 KiB and send only protocol-required headers (`X-Frappe-Site-Name` and an optional request-local, unpersisted `Authorization` header); no raw URL, arbitrary headers, custom authentication override, generic CRUD or automatic redirects (including same origin). Credentials are never placed in history, query or copied output.

GET does not establish that an operation is read-only.

Observe HTTP status, bounded redacted response and independently established business-effect status separately. A 200 may include a business error; an HTTP error does not prove that no side effect occurred. Malformed/partial response is not complete JSON; untrusted HTML is inert.

Cancellation before dispatch sends nothing; after dispatch, timeout or lost connection may be indeterminate until authorized reconciliation. No automatic retry or rollback. A confirmed request does not modify endpoint source or permissions. A native Desk route is separately qualified.

## Limits and unavailable operations

| Budget | Applicable boundary |
|---|---|
| New paged projections | 200 items/1 MiB whole-record pages where applicable; 32 cursors, 60 s idle |
| Live site read concurrency | Two host live reads, one per site; metadata timeout 30 s (not an arbitrary Python runtime timeout) |
| Bench effects | Four finite effects per host, one mutation per canonical Bench |
| Non-diagnostic IPC ingress/Live workbench projections | 256 KiB request cap; notebook/peeker 100 rows/1 MiB page; endpoint 1 MiB retained response |
| Webview data memory | 4 MiB per view, 16 MiB aggregate |

The most restrictive applicable limit wins. Subprocess output is bounded and sensitive values are removed before retention. Source comparisons and previews also obey the shared source-size limit.

No hidden refresh, secret persistence, automatic external rendering or cross-context reuse. Closing a view revokes its publication epoch and releases its resources; owned transport/process accounting remains until actual terminal evidence. These are configured limits, not measured performance results.

If a capability or permission cannot be qualified, use the explicitly unsupported/unknown state rather than bypassing controls.

## Notebook files and private execution

A `.frappenb` file stores cell identifiers, language and source, not outputs, credentials or site selection. Opening or saving is not execution; unsupported cell languages remain visible but cannot run, and malformed or unsupported versions are not overwritten.

Live notebook execution, record peeking, metadata comparison and endpoint requests each require a qualified site/principal and exact reviewed user confirmation (independent of `frappe-vscode.mcp.allowBenchExecution`, which gates only autonomous AI/MCP bench tools). Static SQL preview does not execute SQL.

If the required live capability is unavailable, the action stays unavailable.

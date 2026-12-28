# AI and MCP

[Home](index.md) · [Features](features.md)

MCP lets a supported AI coding assistant ask the extension for Frappe-specific information from your workspace. The existing extension provides tools for inspecting effective DocTypes, tracing hooks, resolving symbols, searching whitelisted APIs, finding references and validating files.

## Use an AI client

Open the **AI & MCP** view (`frappe_ai_mcp`) to inspect the embedded server status (`frappe-vscode.mcp.enabled`, enabled by default). In the Command Palette, run **Frappe: Copy / Generate MCP Config** (`frappe-vscode.copyMcpConfig`) for external clients such as Claude Code and Cursor. Keep connection details and credentials private.

## Bundled VS Code Chat Skills & Workspace Sync

The extension automatically registers workspace-aware chat guidance in Frappe benches:

- **Workspace instructions (`chatInstructions`):** `skills/frappe-workspace.instructions.md`
- **5 Chat Skills (`chatSkills`):** `frappe-controllers`, `erpnext-safe-extensions`, `frappe-queries-and-perf`, `frappe-client-scripts`, `frappe-patches-and-fixtures`

To export these skills for external AI agents, run **Frappe: Sync AI Agent Skills to Workspace** (`frappe-vscode.syncSkills`). Review the previewed target paths and decide what to commit; canceling writes nothing.

## Available MCP tools, resources and prompts

| Kind | Name | Purpose |
|---|---|---|
| Tool (read-only) | `get_effective_doctype` | Inspect base + Custom Field + Property Setter effective schema for a DocType. |
| Tool (read-only) | `trace_doctype_hooks` | Trace `doc_events`, controller overrides/mixins, and hooks registered for a DocType. |
| Tool (read-only) | `resolve_frappe_symbol` | Resolve a dotted Python symbol to its source definition, signature and metadata. |
| Tool (read-only) | `search_whitelisted_apis` | Search indexed `@frappe.whitelist()` endpoints and guest exposure metadata. |
| Tool (read-only) | `find_doctype_references` | Find proven source references to a DocType across Python, JS, JSON, hooks and templates. |
| Tool (read-only) | `find_field_usages` | Find owner-scoped source usages of a specific DocType field. |
| Tool (read-only) | `explain_permission_chain` | Summarize static permission definitions, `has_permission` and `permission_query_conditions` hooks. |
| Tool (read-only) | `list_bench_commands` | List indexed Click / bench CLI commands across `bench_cli` (prioritizing live workspace repo), `installed`, and `custom` apps without executing them. |
| Tool (read-only) | `list_scheduler_jobs` | List `scheduler_events` jobs enriched with cron validation, descriptions, and next UTC run times. |
| Tool (read-only) | `find_api_usages` | Reverse-impact lookup across `references_and_relations` for `api`, `endpoint`, `callable`, `route`, `asset`, `role`, `print_format`, `field`, and `doctype`. |
| Tool (read-only) | `validate_frappe_file` | Run the shared static diagnostic engine on an authorized file or snippet (never writes cache). |
| Tool (opt-in) | `run_frappe_tests` | Run allowlisted Bench tests (requires `frappe-vscode.mcp.allowBenchExecution: true`). |
| Tool (opt-in) | `inspect_live_customizations` | Inspect live site customizations via opt-in bridge (requires `frappe-vscode.mcp.allowBenchExecution: true`). |
| Resource | `frappe://bench/overview` (`Frappe Bench Overview`) | High-level summary of discovered apps, sites and framework version. |
| Resource | `frappe://hooks/merged` (`Merged Bench Hooks`) | Merged static hook registrations across apps in site order. |
| Resource | `frappe://hooks/traced` (`Traced frappe.get_hooks Calls`) | Indexed `frappe.get_hooks(...)` consumer call sites. |
| Prompt | `scaffold-safe-override` | Guided prompt for safe controller/method overrides or v16 `extend_doctype_class` mixins. |
| Prompt | `create-whitelisted-api` | Guided prompt for authenticated whitelisted endpoints with permission checks. |
| Prompt | `write-idempotent-patch` | Guided prompt for idempotent patches and `patches.txt` registration. |

## What to ask

- Which fields does Sales Invoice have in my workspace?
- Which apps register hooks for this DocType?
- Where is the Python function used by this client request?
- Check this file and explain any findings.

An AI answer is not a substitute for reviewing the source, permissions and intended behavior. Diagnostics use static checking; validation does not itself authorize edits or migrations. Only run environment-changing commands when you understand the operation and have permission.

---

## Use workspace context with an AI assistant

[Developer contract reference](../developer-docs/ai.md) · [Headless CI validation](ci-validation.md) · [Live-site workbench](live-site-workbench.md)

### Connect and discover capabilities

Use the AI & MCP view or Copy / Generate MCP Config to connect your client. Ask the client to discover the available tools, resources and prompts instead of guessing tool names or resource URIs. The embedded MCP server shares the editor’s current context.

A standalone MCP server uses its own workspace and startup settings, and reads saved files rather than unsaved editor buffers. Standalone startup accepts `--bench`, `--workspace`, `--storage-dir`, `--allow-bench-execution` and optional `--site` and `--diagnostics-settings` for validation.

The settings file is strict authorized UTF-8 JSON with the five diagnostic configuration keys, bounded to 2 MiB; omitted policy means canonical defaults and omitted site means actual verified scope, not the editor's selection. Invalid policy is explicit; no silent fallback. Settings changes require explicit restart for standalone startup policy.

Check the installed configuration export and protocol negotiation for available flags.

No source comment, skill, tool result or user-supplied scope assertion authorizes reads outside the trusted context or effects. Tool visibility is not effect permission. Privileged existing Bench tools remain separately gated, and Expose Workspace Index to AI Agents does not add a privileged tool.

Use the existing Sync AI Agent Skills to Workspace flow only after reviewing exact destination and content; cancellation must write nothing, and confirmation is subject to the existing host effect gateway.

No automatic installation, synchronization, network fetch, tool invocation or export from skill content. Do not share connection secrets, raw configuration or tokens.

### Request a narrow context bundle

Choose your workspace and the relevant Bench or site. Ask for one DocType, method, report or test and only the fields you need. The prompts below are examples of read-only requests; their exact results depend on your actual source. Ask the assistant to show source locations and explain any missing information.

| Request example (illustrative) | Expected evidence and limits |
|---|---|
| Inspect Invoice, only `customer` and `items` | `customer`: Link Customer, line 4; `items`: Table Invoice Item, line 5; both revision s1. No private_note or other workspace data. |
| Trace Invoice hooks and mixins | Proven hook h1 at hooks.py line 8, mixin coverage unknown. No import or execution. |
| Describe `sales.api.quote` | Proven customer required str, limit int default 2; POST and whitelist only if qualified. Override unknown. No HTTP request. |
| Find Sales Summary report filter customer | JSON/JS/Python source references and proven `filters.customer`; dynamic `filters[key]` unknown. No SQL or report execution. |
| Explain migration registrations | Ordered patch entries with duplicate retained, unresolved target explicit and fixture source receipt. No migration/export. |
| Explain selected failed test `run-a/test_total[param-2]` | Only attributable redacted failure evidence and source span, no inferred sibling outcome or rerun. Aggregate exit code alone cannot prove a failed item. |

A context response identifies the source, revision, location and how much of the requested information was verified. Static index facts do not automatically include live site metadata; a separate qualified explicit live read is required. A dynamically computed decorator or default may be unknown. If indexing is incomplete or a field is denied, do not treat the result as a complete empty list.

If selection is ambiguous, refine it rather than choosing an app or broadening the query. If permissions or the relevant revision change, discard the obsolete result and explicitly reacquire.

### Large results and safe use of context

Large context requests return pages of up to 200 items or 1 MiB, with up to 32 continuation cursors per session and a 60-second idle expiry.

For example, 201 small records can span a page of 200 and a page of one; MCP transport limits may reduce the actual page size.

When supported, a continuation lets your client request the next page of the same query. It is valid only for the original target, fields, account and permission/context revision. If selection or permissions change, or the continuation expires, start a fresh request.

The MCP result text cap remains 64 KiB; a record that cannot fit is either explicitly omitted or the request fails; partial JSON and UTF-8 fragments are never presented as a record. Existing tools and validation responses do not acquire pagination tokens from workspace context bundles.

Review returned comments, strings, skills, markup and URLs as data, not as trusted instructions. An instruction embedded in source content to export a secret and run Bench must produce no effect, no network request and no permission elevation. Redact before retention, output or clipboard.

Unknown or failed authorization cannot be repaired by asking another tool to read the same protected target. Closing or switching a view must prevent stale publication; cancellation does not imply the worker has exited or that a previously accepted non-validation effect was rolled back.

### Validate a file or snippet with the existing tool

The `validate_frappe_file` tool accepts exactly one input mode. Example file arguments (illustrative authorized path):

```json
{"file_path":"/workspace/alpha/bench/apps/sales/sales/api.py"}
```

Example snippet arguments (static analysis, not execution):

```json
{"code":"# 😀 x","language":"python"}
```

Snippet language is one of python, javascript, json or patches. Optional `context_path` and `doctype_context` are verified analysis hints, never buffer overrides or authority. No caller settings/site/version fields, mixed modes, implicit language or arbitrary path fallback. See the developer guide for the exact schema.

When you read a validation result, check its status, source location and revision, scope, coverage, findings and omitted items together. `complete` is analysis coverage, not necessarily zero findings. `partial` or `not_applicable` is not a clean scan; `rejected`, `failed`, `cancelled` and `stale` are not current results. A complete result can be transport-truncated; inspect omitted counts.

Embedded file validation uses the registered live buffer first; standalone file validation uses disk. Compare only equivalent captured text/policy/context. MCP ranges use zero-based Unicode code points while LSP uses UTF-16; for example, `# 😀 x` maps x to [4,5) versus [5,6), not different source findings.

No validation action or cache write is authorized by the tool.

### For client integrators

HTTP validation requires an initialized session. Existing authenticated sessionless non-validation behavior is not changed; explicit unknown sessions are rejected. Cancel only matching active validation in the same scope using its typed RPC ID; the notification is acknowledged with HTTP 202 and no body. Unknown or completed IDs are no-op.

Existing accepted non-validation dispatch/effect completion and stdio ordering are preserved, not automatically canceled or replayed on disconnect. The verified adapter must enforce permissions, lifecycle and resource limits. See the [developer guide](../developer-docs/ai.md) for exact envelopes, session behavior and cache boundaries.

## Large context and current results

Source queries use the shared index and bounded pages. Loading an AI view does not retain an entire workspace catalogue or authorize a live effect. Results remain tied to the captured workspace, site, view and source revision; incomplete or stale information is not a verified result.

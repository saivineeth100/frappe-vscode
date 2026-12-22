# Shared engineering contracts

These are implementation constraints, not additional tasks or a planning archive. Component, budget and proof identifiers referenced in the ten plans resolve here. Current SQLite-first storage and current VCP/CRC behavior take precedence over historical representations. No runtime certificate is implied.

## Component boundaries

Use injected interfaces/callbacks and the listed logical dependency direction; no reverse dependency or ambient authority. Logical edges are not literal imports or IPC permissions. Ownership paths describe responsibility, not permission to edit outside an implementation task.

```mermaid
flowchart TD
  Host[VS Code host and native views] --> Client[Session-bound protocol client]
  Client --> Composition[Python composition]
  Composition --> Query[Shared facts and typed lookup ports]
  Query --> Storage[C05 normalized SQLite]
  Query --> Parser[Shared parsers and registry]
  Validation[Validation and rule runner] --> Query
  Actions[Guarded action planning] --> Validation
  LSP[LSP projection] --> Validation
  MCP[MCP projection] --> Validation
  Host --> Effects[Explicit guarded effect gateway]
  Composition --> Site[Qualified site bridge]
```

### C01 — Host composition/session
**Owner paths:** `typescript/src/extension.ts; typescript/src/common/server.ts; typescript/src/common/setup.ts; typescript/src/common/settings.ts; typescript/src/common/session.ts`.
**Allowed logical dependencies:** C02 C16 C17 C18 C19 C20 C21 C22 C23 C24 C25.
Single activation/deactivation owner; one client per authorized analysis root, remote host identity, selected site and generation, watcher batching, cancellation and disposal. No semantic index in TS.
**State:** Compatible authorized context key (host, canonical Bench/workspace, roots, trust and interpreter identity); epoch and selected site revision; watchers and client handles
**Operations:** Acquire/dispose session lease; route explicit captured intent; batch watcher events, ack config; single activation owner
**Guard:** One owner of lifecycle, no engine or site data mirror. Drain old epoch before replacement if resident cap reached
**Budgets:** B01 B08 B10 B14 B15 B20 B22 B24 B30.

### C02 — Host protocol client
**Owner paths:** `typescript/src/common/types.ts; typescript/src/common/utilities.ts; typescript/src/common/protocol.ts`.
**Allowed logical dependencies:** None (leaf).
Transport DTO validation, session-bound requests and acknowledged events; does not derive semantic facts or grant authority.
**State:** Connection-bound validated DTOs and transport IDs
**Operations:** Decode closed schema, route cancellation/status, compare current generation
**Guard:** No semantic reinterpretation or authority from ID; exact P20 spans/settings unchanged
**Budgets:** B06 B10 B20 B30.

### C03 — Python composition
**Owner paths:** `python/lsp_server.py; python/lsp_common/server.py; python/frappe_engine/session.py; python/mcp_stdio.py`.
**Allowed logical dependencies:** C04 C05 C06 C07 C08 C09 C10 C11 C12 C13 C14 C15 C26 C27 C28.
Composition roots construct and inject explicit engine session and domain services. Embedded MCP uses same engine/service, standalone owns its own engine. No cross-process singleton.
**State:** Composition-owned engine session, admission ledger, injected services; separate standalone/CI
**Operations:** Acquire bounded leases and CPU slots, release after actual worker exit; no nested permit acquisition. Metadata-ready permits authorized supported open-source structural and known-metadata validation with explicitly partial relevant symbol coverage; mandatory syntax remains scheduled where eligible, including diagnostics-disabled ordinary rules or invalid app policy. Preserve existing participation exclusions and authorization; no clean claim for missing index. Full workspace cursor starts only at source-ready or reports blocked/partial when unavailable; recover on later source-ready event.
**Guard:** No global singleton or duplicate pool; no callback under lock; explicit overload
**Budgets:** B01 B02 B03 B04 B05 B11 B26 B30.

### C04 — Source and authorization
**Owner paths:** `python/frappe_engine/security.py; python/frappe_engine/models.py; python/frappe_engine/dependency_tracking.py; python/lsp_common/paths.py`.
**Allowed logical dependencies:** None (leaf).
Neutral captured views/source identities, typed observations, authorized paths/reads, revisions and dependency tracking; roots nonempty for path validation.
**State:** Authorized captured source and typed observation; exact raw/text identity and parser/registry/policy context
**Operations:** Check root and path before/after capture; stable reads and currentness; negative observations
**Guard:** No stat-only reuse, no trust widening, no output of secret paths; exact P19 codec
**Budgets:** B25 B26.

### C05 — Engine, index and storage
**Owner paths:** `python/frappe_engine/bench_graph.py; python/frappe_engine/index.py; python/frappe_engine/site_context.py`.
**Allowed logical dependencies:** C04 C06.
FrappeEngine and CacheStore remain sole logical storage owners per engine; no cross-process writer exclusivity claim; P19/CRC transactional guards and cross-store qualification remain binding; discovery, canonical contributions, snapshot deltas and SQLite transactions; engine controls publication and exact currentness. No DB access from rules or UI.
**State:** Existing FrappeEngine/CacheStore; normalized SQLite v7 guarded rows, committed identity and bounded read leases; no resident workspace index
**Operations:** Bounded discovery/read/decode/update; commit epoch/revision; publish current view; bounded maintenance
**Guard:** No eager all-slot decode or duplicate index, no conditional field removal before parity; local storage only qualified
**Budgets:** B02 B03 B23 B25 B27 B28 B30.

### C06 — Shared source analysis
**Owner paths:** `python/frappe_engine/python_source.py; python/frappe_engine/parso_analyzer.py; python/frappe_engine/js_analyzer.py; python/frappe_engine/patches.py; python/frappe_engine/registry/`.
**Allowed logical dependencies:** C04.
Existing PythonSource/JSScan contracts and version registry; approved Parso/Tree-sitter qualification; one shared prepared source per identity; ordered patches and bounded pure parsing.
**State:** Prepared Python/JS per exact authorized identity; immutable syntax and grammar; request memo
**Operations:** Prepare once per capture or retained revision; isolated native parser, bounded cache and cancellation
**Guard:** No new parser fallback, full project tree cache or byte guesses; eviction not freshness
**Budgets:** B02 B25 B26 B28.

### C07 — Shared semantic lookups
**Owner paths:** `python/frappe_engine/schema_index.py; python/frappe_engine/schema_merger.py; python/frappe_engine/dep_inspector.py; python/frappe_engine/hook_index.py; python/frappe_engine/hooks_evaluator.py; python/frappe_engine/queries.py`.
**Allowed logical dependencies:** C04 C05 C06.
Schema/field/child table, symbols, hooks, endpoint and graph projections; capture negative/unknown and provenance; request-local merger and compact indexed references; no new authoritative model.
**State:** Shared immutable semantic lookup/projection, scoped dependency proof and effective schemas
**Operations:** Query by captured view, preserve ordering, unknowns, negative dependency universe; page only when supported
**Guard:** No second index or full SchemaMerger cache; lazy exact source when needed
**Budgets:** B03 B05 B06 B07 B27 B28 B29.

### C08 — Validation service and facts
**Owner paths:** `python/frappe_engine/diagnostics/service.py; python/frappe_engine/diagnostics/context.py; python/frappe_engine/diagnostics/facts/; python/frappe_engine/diagnostics/cache.py`.
**Allowed logical dependencies:** C04 C05 C06 C07 C09 C29.
Sole headless validation API, captured immutable context, shared memoized facts, neutral result and cache codec; no writes.
**State:** Single headless ValidationService, facts, neutral cache record and codec
**Operations:** Capture, policy, prepared source, facts and rules, neutral result with explicit outcome/coverage and observations; read eligible proof, return internal eligibility only; no persistence writes.
**Guard:** No writes or adapter-specific validator; prior P05/P19/CRC exact contract
**Budgets:** B02 B25 B28.

### C09 — Rule registry and runner
**Owner paths:** `python/frappe_engine/diagnostics/registry.py; python/frappe_engine/diagnostics/runner.py; python/frappe_engine/diagnostics/policy.py; python/frappe_engine/diagnostics/suppression.py; python/frappe_engine/diagnostics/rules/`.
**Allowed logical dependencies:** C04 C06 C07 C29.
86 IDs, 127 branches, exact policy/evidence/defaults. Access via supplied context/fact ports; not direct engine I/O. Consume neutral C29 value contracts, never service orchestration.
**State:** Canonical rule registry, runner, policy, suppression
**Operations:** Pure rule execution using injected context, bounded facts; explicit unknown/partial
**Guard:** 86/127 unchanged; no I/O, no side effects, no altered eligibility
**Budgets:** B02 B26.

### C10 — Action planning
**Owner paths:** `python/frappe_engine/diagnostics/fixes/`.
**Allowed logical dependencies:** C04 C06 C07 C08 C09 C29.
55 action IDs, prospective overlay and exact evidence eligibility; plans and receipts only, never execute edits/commands.
**State:** Approved action planner and bounded reference/overlay proof
**Operations:** Resolve eligibility, capture candidates and closure; validate through C08; release overlay
**Guard:** No global index writes, no effect; exact P17–20 ceilings and command-only offers
**Budgets:** B02 B25 B26.

### C11 — LSP diagnostics adapters
**Owner paths:** `python/frappe_lsp/diagnostics.py; python/frappe_lsp/diagnostic_mapping.py; python/frappe_lsp/code_actions.py`.
**Allowed logical dependencies:** C04 C05 C08 C10 C29.
Loop-owned scheduling, neutral cache read/write coordination, currentness and publication; UTF-16 mapping; command-only offers, session references.
**State:** Loop-owned validation jobs, publication edges, pending writes and current tokens
**Operations:** Coalesce, reserve/fair scheduling; Metadata-ready permits authorized supported open-source structural and known-metadata validation with explicitly partial relevant symbol coverage; mandatory syntax remains scheduled where eligible, including diagnostics-disabled ordinary rules or invalid app policy. Preserve existing participation exclusions and authorization; no clean claim for missing index. Full workspace cursor starts only at source-ready or reports blocked/partial when unavailable; recover on later source-ready event. Final loop-owned currentness/authority gate: Current complete: update neutral publication and reverse edges atomically; publish proven findings or clear old list if zero, retain coverage and negative observations. Only C11 may queue guarded complete eligible indexed-disk persistence accepted by controller, with exact stable disk-only dependencies, related locations, identity and currentness; live (including saved-open), candidate, snippet, partial, failed, rejected, not_applicable, stale and cancelled never persist. MCP reads eligible slots only; never queues writes. Current partial: publish proven findings plus coverage/status, retain observations for retry and invalidation (including negative observations); no persistence and never claim clean. Current failed/rejected/not_applicable: clear previous findings and expose typed issue/status; no persistence or empty successful result. Stale/cancelled: discard, no publication, clear, edge replacement or persistence; old token cannot release newer job.
**Guard:** No post-revoke publication, no edge drop, no per-file task flood, no adapter-specific reparse. No stale clears or MCP persistence writes.
**Budgets:** B02 B03 B26 B30.

### C12 — Editor semantic projections
**Owner paths:** `python/frappe_vscode/editor_service.py; python/frappe_engine/signature_help.py; python/frappe_engine/semantic_tokens.py; python/frappe_vscode/`.
**Allowed logical dependencies:** C04 C05 C06 C07 C13 C26.
Completion, definition, references, hover, hints, symbols, CodeLens intent, safe rename preview, semantic tokens. Reuse existing suggestion handlers and registry; no effects.
**State:** Editor projections and resolve intent
**Operations:** Use shared lookup and captured context; lazy CodeLens; cancellation and navigation currentness
**Guard:** No duplicate semantic model or guessed fields, F021 remains blocked; no silently truncated LSP results
**Budgets:** B04 B05 B06 B21 B27 B29.

### C13 — Template context
**Owner paths:** `python/frappe_engine/template_context.py`.
**Allowed logical dependencies:** C04 C06 C07.
Static Jinja context and child table bindings; no rendering or execution, parser feasibility in RF-P09.
**State:** Static template context, source provenance
**Operations:** Resolve bounded captured syntax and context; explicit dynamic unknown
**Guard:** No template execution or runtime import; RF-P09 grammar qualification
**Budgets:** B02 B05 B25 B27.

### C14 — MCP routing and transport
**Owner paths:** `python/mcp_protocol.py; python/mcp_server.py`.
**Allowed logical dependencies:** C04 C05 C07 C08 C12 C15 C26 C29.
Existing HTTP/stdio router, bounded typed outputs, explicit session and privacy; same validation service; execution only independently opt-in allowlisted bridge.
**State:** Existing MCP transport/router/session references and bounded request ownership
**Operations:** Existing HTTP listener: initialized session required only for validation; authenticated non-validation retains existing optional-session behavior (valid explicit session accepted; explicitly unknown session rejected). Preserve 2 MiB body and P20 64 KiB result. Bound before handler/body buffering where controllable; no pending per-client thread flood. Validation overload returns exact P20 failed resource_limit envelope; no generic busy replacement. Session expiry/delete cancels only its active validations and removes its tokens; unknown/completed cancellation ID no-op; same-scope active validation cancellation only, no notification response (HTTP 202). Preserve existing non-validation semantics, including sessionless authenticated calls and effect completion; any change to non-validation admission/cancellation requires separate scoped authorization and qualification. Pre-parse admission cannot assume control classification. Do not evict active authorization as silent success. Close stalled connection only on qualified route; apply approved P20 validation cancellation/currentness and no stale output; do not release worker until actual exit. Preserve accepted non-validation dispatch/effect completion and stdio drain semantics; do not infer cancellation of non-validation from socket close or session expiry/delete. Preserve authenticated control availability after qualified routing; no new permission. Share validation/index; read eligible cache only.
**Guard:** No per-path full analyses, no new diagnostic mutation tools, no diagnostic persistence writes; exact P20 output/status and non-validation semantics.
**Budgets:** B02 B05 B11 B12 B19 B20 B28 B30.

### C15 — Live site bridge
**Owner paths:** `python/frappe_engine/bench_bridge.py; python/frappe_engine/live_site.py`.
**Allowed logical dependencies:** C04 C05.
Existing opt-in BenchBridge with narrowly separated site-qualified live metadata/read or explicitly authorized execution ports; no application imports in static process; permission-aware retrieval not arbitrary SQL.
**State:** Qualified live bridge, site/principal/credential-scoped request
**Operations:** Explicit authorization then bounded child or request, verify target and output; no auto retry
**Guard:** No live metadata writes to static index, no implicit interpreter/site fallback; exact public DTO parity
**Budgets:** B13 B16 B18 B19 B30.

### C16 — Host effect gateway
**Owner paths:** `typescript/src/commands/bench_terminal_core.ts; typescript/src/commands/bench_commands.ts; typescript/src/commands/effects.ts`.
**Allowed logical dependencies:** C02.
Qualified typed host intent, argv/cwd/host/site/trust checks, confirmations, conflict admission, result/exit and reconciliation; no blanket fallback for controlled actions.
**State:** Host effect intent, exact target, conflict lease, outcome and process identity
**Operations:** Validate capability, trust, confirmation and target at admission/effect; bounded output and reconcile
**Guard:** No generic shell fallback, no background mutation, no retry of unknown effect
**Budgets:** B14 B15 B16 B19 B30.

### C17 — Host diagnostics integration
**Owner paths:** `typescript/src/diagnostics/actions.ts; typescript/src/diagnostics/settings.ts`.
**Allowed logical dependencies:** C02 C16.
P20 guarded diagnostic action offers and policy acknowledgement, no new action API or bypass.
**State:** Diagnostic command refs and guarded host capability receipts
**Operations:** Exact P20 action resolve/recheck/apply path; settings acknowledgement
**Guard:** No direct generic edits or new fix API; unavailable provider guidance only
**Budgets:** B10 B14 B30.

### C18 — Bench and explorer UI
**Owner paths:** `typescript/src/tree_view_helper.ts; typescript/src/models/FrappeApp.ts; typescript/src/views/apps_webview.ts; typescript/src/common/status.ts; typescript/src/commands/bench_ui.ts`.
**Allowed logical dependencies:** C02 C16 C20.
Site/app tree, status, visible new site, qualified command palette and Bench panel, native Desk quick-open. DTO only.
**State:** Bench/app tree/status and UI selection
**Operations:** Query C05 via C02; route command intent C16; generation-bound page, independent discovery
**Guard:** No default site mutation by selection; no independent cached site authority
**Budgets:** B06 B08 B14 B15 B21.

### C19 — Scaffold and snippets
**Owner paths:** `typescript/src/commands/scaffold_commands.ts; typescript/src/commands/scaffold_core.ts`.
**Allowed logical dependencies:** C02 C16.
Preview deterministic source generation; shared approved patch grammar/insertion, guarded explicit host write, snippets from package contribution.
**State:** Source scaffold preview and explicit effect intent
**Operations:** Deterministic preview, exact guard, existing P11 grammar, apply via C16
**Guard:** No duplicate builder or unqualified createFile; no direct disk mutation
**Budgets:** B14 B25.

### C20 — Shared webview host/renderer contract
**Owner paths:** `typescript/src/views/webview_utils.ts; typescript/src/views/webview_session.ts`.
**Allowed logical dependencies:** C02.
Versioned closed messages, CSP, escaping, lifecycle and stale-generation protection, keyboard/theme/error/loading common UX. Renderer has no raw filesystem or process access.
**State:** Shared webview message, view generation, presentation cache
**Operations:** Validate closed DTO, theme/keyboard/CSP, bounded pages, cancel on hide/dispose
**Guard:** No duplicate event listeners, untrusted HTML, source data mirror or direct effect
**Budgets:** B06 B08 B09 B10 B20 B24 B30.

### C21 — DocType Inspector
**Owner paths:** `typescript/src/views/doctype_inspector.ts; typescript/src/views/doctype_graph_webview.ts`.
**Allowed logical dependencies:** C02 C20 C22.
F063 presentation owner; reuse F015/019/041/045/062/069/070 through typed projections; source-backed tabs; no live reads implicit. F070 graph implementation reused, not duplicate.
**State:** F063 read-only inspector composition; selected entity/view generation
**Operations:** Fields/Hooks/Files/Tests/Graph via existing providers, no automatic live read, currentness across tabs
**Guard:** Reuse F070 and native Test Explorer; no schema editor or live cache
**Budgets:** B06 B07 B08 B09 B18 B21 B24.

### C22 — Test, debug and logs
**Owner paths:** `typescript/src/testing/frappeTestController.ts; typescript/src/testing/frappeTestCore.ts; typescript/src/views/log_streamer.ts; typescript/src/views/log_streamer_core.ts; python/_debug_server.py`.
**Allowed logical dependencies:** C02 C16.
Native Testing, qualified debugger, log correlation and bounded stream ownership; explicit site captured per run; cancel and dispose. Python debugger is a separate process entrypoint, not a host import.
**State:** Native Testing run handles, debug and log resource ownership
**Operations:** Capture run target, real results, bounded streams, stop only owned children, close watcher
**Guard:** No claim test passed from launch, no raw secret/unbounded log; user-owned processes untouched
**Budgets:** B14 B15 B16 B17 B19 B24 B30.

### C23 — Host site workbench
**Owner paths:** `typescript/src/views/site_workbench.ts`.
**Allowed logical dependencies:** C02 C16 C20.
F066–069/F080 explicit live request UI, notebook, permissioned peeker and query preview, bounded redacted output and separate confirmation for arbitrary effects.
**State:** Site workbench view state and scoped live intent
**Operations:** Bounded peeker/notebook/request preview, explicit authorization and result page
**Guard:** No site or credential cross-talk; no Desk clone, no hidden network activity
**Budgets:** B08 B09 B13 B18 B19 B24.

### C24 — Host MCP and skills
**Owner paths:** `typescript/src/mcp/mcpProvider.ts; typescript/src/skills/skillSync.ts; typescript/src/skills/skillSyncCore.ts; typescript/src/views/ai_mcp_webview.ts`.
**Allowed logical dependencies:** C02 C16 C20.
Existing discovery/export, opt-in and skill sync, protect credentials and generated config; no arbitrary autonomous effects.
**State:** Host MCP/skill discovery, user-approved export/sync
**Operations:** Minimize context; route host writes via C16; release token/view on close
**Guard:** No implicit exports or secret leak, no new authority from AI response
**Budgets:** B08 B10 B14 B19 B24.

### C25 — Host editor adapters
**Owner paths:** `typescript/src/semantic/semanticTokensCore.ts; typescript/src/semantic/semanticTokensProvider.ts; typescript/src/common/vscodeapi.ts`.
**Allowed logical dependencies:** C02 C16.
Native editor UI and semantic token projection; resolve commands through authorized host gateway, avoid duplicate LSP semantic logic.
**State:** Native editor adapter DTOs and command intent
**Operations:** Use LSP/native semantic result; capture site/epoch; lazy resolve; route effects via C16
**Guard:** No JS shadow semantics; P20 exact LSP positions and capability boundaries
**Budgets:** B04 B21 B29.

### C26 — Report/translation source projections
**Owner paths:** `python/frappe_engine/source_catalogs.py`.
**Allowed logical dependencies:** C04 C06 C07.
Source report JSON/JS/Python/SQL and translation catalogue joins; reuse shared parsing and VCP evidence; do not run reports or edit Desk data.
**State:** Report/translation source catalogue projections
**Operations:** Use shared captured syntax and bounded scans, preserve provenance/version
**Guard:** No report execution or native Desk builder; no duplicate source index
**Budgets:** B05 B06 B21 B27.

### C27 — Headless CI adapter
**Owner paths:** `python/validate_ci.py`.
**Allowed logical dependencies:** C04 C05 C08 C29.
Explicit trusted startup and same validation pipeline, no alternate validator or changed defaults; output/exit/SARIF qualification RF-P13.
**State:** Trusted CI adapter, same validation service and policy
**Operations:** Explicit scoped input, bounded workspace cursor, coverage and exit evidence
**Guard:** No alternate validator, no silent partial success; RF-P13 exact output and qualification
**Budgets:** B02 B25 B26 B28.

### C28 — Source edit planning for independent scaffolds
**Owner paths:** `python/frappe_engine/scaffold_plans.py`.
**Allowed logical dependencies:** C04 C06 C07.
Pure non-diagnostic patch and companion source plans; reuse P11 grammar and insertion algorithm; host applies independently guarded edits, not diagnostic authority.
**State:** Pure scaffold plans and exact source guards
**Operations:** Reuse captured syntax and approved patch grammar; host owns effect
**Guard:** No persistence or host I/O, no unapproved grammar
**Budgets:** B05 B25 B26.

### C29 — Neutral diagnostic contracts
**Owner paths:** `python/frappe_engine/diagnostics/models.py; python/frappe_engine/diagnostics/spans.py`.
**Allowed logical dependencies:** C04.
Closed P05 finding/evidence, coverage and neutral source spans. Shared contract leaf within diagnostics; never imports service or rules.
**State:** Neutral P05 findings/evidence/spans and shared value contracts
**Operations:** Immutable neutral values, exact codec and UTF-16 adapter separation
**Guard:** No orchestration, storage or policy ownership; no new diagnostic identities
**Budgets:** B25.

## Shared resource and lifecycle limits

All limits below are design requirements/qualification targets, not measured results. SIDX-specific storage targets and exact existing native protocol semantics apply in their own scope.

### B01 — Resident host analysis sessions
**Scope/owner:** One extension host; include starting/draining engines; discovered roots are not capped (C01 C03).
**Limit:** 2 resident engines; 1 cold index/rebuild at a time per host
**Overflow/safety:** Share compatible session only; additional roots remain selectable/queued by explicit selection. Never evict a busy/live session; report busy and request switch/close. No implicit broadened roots.
**Test oracle:** Actual PID/epoch and active cold index count; same-root vs incompatible roots; teardown (G01 G08 G11).

### B02 — Per-engine worker admission
**Scope/owner:** Per engine, incl actual executing indexing/semantic preparation/validation; independent standalone/CI processes measured separately (C03 C05 C06 C08 C11 C14).
**Limit:** Retain 4 validation workers, noninteractive <=3 when LSP active; at most 4 shared CPU preparation/validation slots in total during overlapping index/validation; host <=8 for 2 engines
**Overflow/safety:** Index work yields between bounded partitions; no separate unbounded parser pool. Admission never steals interactive reserve or changes P19 fairness. Hold until worker exit.
**Test oracle:** Actual executing work and waiting time per engine; no nesting deadlock (G01 G04 G11).

### B03 — Retained host snapshots and leases
**Scope/owner:** Each engine owns one current view, active capture references only (C03 C05 C07 C11 C12).
**Limit:** No idle historical snapshot retention; at most 4 active shared CPU capture workers plus bounded outstanding query leases B05; no new long-lived snapshot owner
**Overflow/safety:** Cancel/release superseded requests; cannot revoke active worker pointer prematurely; no version-count eviction of required proof
**Test oracle:** Track owners, pinned view generations, retired refs after actual exit (G01 G02 G03 G11).

### B04 — Additional semantic query queue
**Scope/owner:** Non-diagnostic static reads only; not P19 validation jobs (C03 C07 C12 C13 C26).
**Limit:** 64 pending per engine; 16 per session/route; one latest replaceable UI request per key; nonreplaceable explicit searches never silently overwritten
**Overflow/safety:** Coalesce only equivalent replaceable request; reject busy, cancellable user retry; fairness across sessions, 8 high dispatches then eligible lower without breaking diagnostic reserve
**Test oracle:** Pending count includes blocked dependencies; record rejection/coalescing and wait time (G01 G04 G11).

### B05 — Active non-diagnostic query leases
**Scope/owner:** Engine-held logical view leases; nested lookup inherits parent (C03 C05 C07 C12 C14 C26).
**Limit:** 8 total per engine; CPU-intensive work additionally B02; max 4 per external principal
**Overflow/safety:** Return busy before capture; close on cancel/result; active worker lease remains until actual exit
**Test oracle:** Concurrent editor/MCP/inspector query; worker and lease accounting (G01 G03 G10 G11).

### B06 — New paged projections
**Scope/owner:** New non-diagnostic IPC/host DTO pages only, not existing LSP/MCP semantics (C02 C07 C12 C18 C20 C21 C26).
**Limit:** 200 items/page and 1 MiB encoded UTF-8/page, whichever first; opaque continuation with current generation; <=32 live continuations per host session, idle 60 s
**Overflow/safety:** Whole-record boundaries; individual oversize record typed issue with qualified narrower projection; stale/expired cursor restarts explicit search; no semantic result completeness claim
**Test oracle:** Count serialized bytes, record order, continuation invalidation; no secret/path leak (G02 G08 G11 G12).

### B07 — New graph expansion
**Scope/owner:** Interactive F070 rendering; full authoritative index unaffected (C07 C20 C21).
**Limit:** 200 visible nodes, 1,000 visible edges per expansion page; no graph-wide cap on source truth; accessible list paged via B06
**Overflow/safety:** Require filter/expand or page; retain proven/unknown edge counts and provenance; never display missing edge as no relationship
**Test oracle:** Cycle/diamond/high fanout; deterministic continuation and screenreader alternative (G03 G11 G12).

### B08 — Host webview ownership
**Scope/owner:** Host-wide extension-owned visible/running view contexts (C20 C21 C18 C23 C24).
**Limit:** 8 active view instances; 2 in-flight replaceable read requests/view; 16 queued UI intents/view (effects not queued); hidden views release heavy DTO/lease on hide
**Overflow/safety:** Latest generation wins; hidden/disposed cancels data requests; no duplicate listeners; explicit busy for nonreplaceable
**Test oracle:** Listener/timer counts, retained projection bytes and view epochs across close/reopen (G01 G08 G11 G12).

### B09 — Webview data memory
**Scope/owner:** Per active view; new DTO presentation storage only (C20 C21).
**Limit:** 4 MiB encoded retained page data/view; 16 MiB aggregate across views; no raw source or credential mirror
**Overflow/safety:** Evict inactive presentation pages and requery on demand; never drop authoritative current proofs; oversize typed status
**Test oracle:** Encoded data accounting separate from actual renderer RSS/heap (G03 G08 G11 G12).

### B10 — Non-diagnostic IPC ingress
**Scope/owner:** New host/webview messages only; existing P20 and native protocol unchanged (C02 C20 C23).
**Limit:** 256 KiB UTF-8 closed request envelope; 1 MiB response page per B06; max 32 ordinary outstanding host custom read requests across sessions
**Overflow/safety:** Validate size/schema before effects or allocation where controllable; reject/ack busy; terminal status preserved
**Test oracle:** Fuzz wrong schema, oversize, slow consumer, stale generation; native frame measured separately (G08 G10 G11 G12).

### B11 — HTTP MCP admission
**Scope/owner:** Existing HTTP listener: initialized session required only for validation; authenticated non-validation retains existing optional-session behavior (valid explicit session accepted; explicitly unknown session rejected). Preserve 2 MiB body and P20 64 KiB result (C14 C03).
**Limit:** 8 in-flight ordinary transport requests per engine incl body read; 2 per MCP session; control/cancel lane 2 bounded; retain baseline 256 sessions / 3600 s idle defaults subject to exact P20 qualification
**Overflow/safety:** Bound before handler/body buffering where controllable; no pending per-client thread flood. Validation overload returns exact P20 failed resource_limit envelope; no generic busy replacement. Session expiry/delete cancels only its active validations and removes its tokens; unknown/completed cancellation ID no-op; same-scope active validation cancellation only, no notification response (HTTP 202). Preserve existing non-validation semantics, including sessionless authenticated calls and effect completion; any change to non-validation admission/cancellation requires separate scoped authorization and qualification. Pre-parse admission cannot assume control classification. Do not evict active authorization as silent success.
**Test oracle:** Connection/handler count and body bytes; unauthorized rejected before acquisition; slow body timeout B12; prove actual pre-handler and parsed control routing, not transport-wide boundedness by assumption. (G01 G08 G10 G11).

### B12 — HTTP slow client deadlines
**Scope/owner:** Proposed transport read/write progress safeguards, not diagnostic compute deadlines; changes to existing non-validation behavior require separate scoped authorization and qualification. (C14).
**Limit:** 10 s header/body progress idle; 30 s total body admission; 10 s stalled response write
**Overflow/safety:** Close stalled connection only on qualified route; apply approved P20 validation cancellation/currentness and no stale output; do not release worker until actual exit. Preserve accepted non-validation dispatch/effect completion and stdio drain semantics; do not infer cancellation of non-validation from socket close or session expiry/delete. Preserve authenticated control availability after qualified routing; no new permission.
**Test oracle:** Monotonic elapsed, slowloris-like bounded test on loopback disposable fixture (G08 G10 G11).

### B13 — Live site read concurrency
**Scope/owner:** Per extension host; per captured site; separate standalone instance scoped separately (C15 C23 C16).
**Limit:** 2 host-wide active read operations, 1 per site context; no automatic queued execution; 30 s for bounded metadata read (existing bridge precedent), other reads capability-qualified
**Overflow/safety:** Require explicit retry, cancel/timeout distinct from empty; no fallback to different interpreter/site; release only on actual exit
**Test oracle:** Track exact target, child count, timeout, no live cache in static index (G08 G09 G10 G11).

### B14 — Bench effects
**Scope/owner:** Extension-owned finite effects; persistent Bench start/test/debug covered B15; user-owned external terminals not controlled (C16 C18 C19 C22 C23 C24).
**Limit:** 4 finite effects host-wide; 1 mutating operation per canonical Bench conflict domain; no automatic queue or retry; one independently qualified concurrency exception requires owner review
**Overflow/safety:** Busy or explicit cancel; no redirect on site switch; verify independent discovery; cancellation/timeout after possible effect = indeterminate until reconciliation
**Test oracle:** Actual children and lock lifetime, conflict matrix, repeated activation no duplicate commands (G08 G09 G11).

### B15 — Persistent process groups
**Scope/owner:** Extension-owned start/watch/test/debug process groups; external Bench processes observed only (C16 C22 C18).
**Limit:** 4 managed groups host-wide; 1 start/watch group per Bench, 1 test/debug run group per site by default; count actual owned tree, not individual Frappe worker count
**Overflow/safety:** Reject new conflicting start, attach only if separately qualified; user-owned process not killed; explicit stop with ownership proof; actual exits before release
**Test oracle:** PID/start identity, child tree, cancellation and exit, no duplicate start (G01 G08 G09 G11).

### B16 — Finite subprocess output
**Scope/owner:** New host effects and live reads; preserve exact legacy public output tails and timeouts (C15 C16 C22 C23).
**Limit:** 64 KiB max read chunk; 1 MiB retained redacted streaming output per operation; <=4 MiB host aggregate; bounded structured response B06, MCP stricter P20 cap
**Overflow/safety:** Stream/drain without retaining full stdout/stderr, bounded parser for test/result metadata, explicit truncation/counts; structured oversize error, not parse prefix as complete; secret redaction before retention
**Test oracle:** Bytes read/retained/omitted, decoder boundary, child exit when stdout full (G08 G09 G10 G11).

### B17 — Log stream lifetime and output
**Scope/owner:** Extension-owned read-only log streams, not Bench log rotation policy (C22).
**Limit:** 4 active streams/host; 64 KiB read chunk and initial tail; 1 MiB redacted ring/stream; one watcher and optional poll timer/stream
**Overflow/safety:** Bounded incremental async reads; lag indication/explicit skip to tail; rotation/truncation generation; close watcher/timer/descriptor; no unbounded catch-up allocation
**Test oracle:** Large append, rotated/truncated file, split UTF-8, denied path, stream disposal (G01 G08 G09 G11).

### B18 — Live workbench projections
**Scope/owner:** Record peeker, notebook result and endpoint HTTP workbench; new user-driven requests only (C15 C23).
**Limit:** 100 rows/page, 1 MiB serialized/page, 4 MiB retained per workbench view (included B09); request body <=256 KiB unless approved feature-specific qualification; endpoint response streamed <=1 MiB retained
**Overflow/safety:** Require explicit page/filter; no automatic requests/redirect with auth; no raw secret logging; distinguish body omission/unsupported result from successful complete parse
**Test oracle:** Byte/row counts and principal, redirects, content type, site switch (G08 G09 G10 G11).

### B19 — Credential and telemetry retention
**Scope/owner:** All extension-owned contexts (C01 C14 C15 C16 C23 C24).
**Limit:** No plaintext durable secret, no secret in cache/telemetry/command history; only existing qualified secret store or request-local credential lifetime; no default telemetry upload
**Overflow/safety:** Redact before buffering/logging; refuse unqualified secret transport; dispose references and revoke tokens; do not promise secure heap erasure
**Test oracle:** Synthetic marker scan, exception and cancellation, no egress by default (G08 G10 G11).

### B20 — Host metrics and event history
**Scope/owner:** Local opt-in diagnostic counters; no per-file event history by default (C01 C03 C05 C14 C20 C22).
**Limit:** 1,024 recent redacted events / 1 MiB per host; 256 counters per fixed metric family with bounded labels; per-benchmark raw samples external disposable test output
**Overflow/safety:** Drop oldest nonterminal debug events with omission counters; terminal state retained in owning operation; unavailable metrics marked unavailable; no arbitrary source/path labels
**Test oracle:** Encoded bytes, labels, disabled mode zero event buffer, no user source (G08 G11 G12).

### B21 — New UI responsiveness target
**Scope/owner:** Warm metadata on pinned reference profile; excludes remote effect/network time, not semantic failures (C01 C02 C07 C12 C18 C20 C21).
**Limit:** p95 <=250 ms service for new first-page static queries; p95 <=500 ms request-to-first-page render; max 2 s; 100 samples after 5 warmups
**Overflow/safety:** Explicit busy/partial only if justified; cannot pass latency by dropping required scope; report full completion separately
**Test oracle:** Nearest-rank p95/max, queue/service/IPC/render timings; P22 existing stricter targets unchanged (G11 G12 G13).

### B22 — Host multi-session resource qualification
**Scope/owner:** Two distinct resident engines on P22 4 vCPU/8 GiB reference profile; single engine unchanged (C01 C03 C05 C06 C20).
**Limit:** Proposed combined host+engines peak increment <=4 GiB, settled <=3 GiB after 10 min; each engine <=2 GiB peak /1.5 GiB settled; single-host P22 <=3 GiB unchanged
**Overflow/safety:** Measured gate, not portable runtime RSS hard cap; defer second cold start under pressure; refuse new heavy work when ownership limits reached; no cancellation of active correctness proof to pass benchmark
**Test oracle:** Actual process-tree RSS/PSS where available, cgroup memory and renderer separately; single and two-root workloads, actual startup delays (G01 G11 G13 G14).

### B23 — Aggregate persistent disk qualification
**Scope/owner:** Two distinct bench cache locations, not doubled when same authorized cache shared (C05 C01).
**Limit:** Each DB+WAL+SHM <=2 GiB settled /3 GiB peak and diagnostic payload <=512 MiB; 2 distinct caches <=4 GiB settled /6 GiB peak on reference profile; 1 cold maintenance at a time
**Overflow/safety:** No automatic delete unrelated caches or vacuum; disk pressure skips persistence with typed issue, scope and currentness preserved; unbounded historical directories not claimed controlled
**Test oracle:** Sum unique physical files per cache, free-space errors, interleavings; record other stale dirs separately (G02 G03 G11).

### B24 — Additional metadata/renderer lifecycle qualification
**Scope/owner:** 1,000 open/close/switch cycles plus repeated cancelled reads, host and renderer separately (C01 C20 C21 C22 C23 C24).
**Limit:** Proposed additional host-owned settled RSS growth <=64 MiB (P22 engine growth independently unchanged); zero retired view/lease/child references attributable to extension
**Overflow/safety:** Fail acceptance on retained owner or increasing trend; do not treat GC timing alone as proof; collect object counts and process RSS
**Test oracle:** Pinned host renderer measurement, idle 10 min, controlled barriers, raw run logs (G01 G11 G12 G13).

### B25 — User data and source scope
**Scope/owner:** All static/authorized live sources; source max inherited P19 2,000,000 bytes; not arbitrary large log or archive file (C04 C05 C07 C15 C16).
**Limit:** Exact path identity and byte gate before capture; no raw full file persistence; no new aggregate live-buffer byte limit until qualified
**Overflow/safety:** Reject unsafe path, oversize source explicit partial/not applicable as approved; preserve VS Code owned buffers; do not close editor or delete data
**Test oracle:** Digest same-size changes, symlink/root crossing, large live sources, unknown capability (G02 G03 G04 G08 G11).

### B26 — New request CPU fairness
**Scope/owner:** Shared per-engine expensive work B02; P19 diagnostic scheduler remains controlling (C03 C05 C06 C07 C12 C14).
**Limit:** Bounded cooperative checkpoints at partition/scan boundaries; target <=100 ms cancellation check where cooperative; inherited native parse max 2s measured separately
**Overflow/safety:** No force-kill thread; explicit stale rejection; no lock held across user callback/network/wait; no spin retry
**Test oracle:** Barrier tests, parser not interruptible, nested calls reuse reservation (G01 G02 G04 G11).

### B27 — Read-only source catalogue scan
**Scope/owner:** References/report/translation/template lookup that lacks complete compact coverage (C07 C12 C13 C26).
**Limit:** 64-source iteration partitions; no whole-workspace AST materialization; one active cursor per query lease, B05; no global total source-count cap
**Overflow/safety:** Use exact bounded authorized fallback scan, cancellable pages; mark partial/unknown for unavailable scope; no false negative; release each partition
**Test oracle:** Reference equivalence including unknown patterns and cancellation; count parse/reads (G02 G03 G04 G11).

### B28 — Cache byte/object budget qualification
**Scope/owner:** Prepared Python/JS objects and reusable memo facts; active ownership separate (C05 C06 C07 C08 C14).
**Limit:** Existing 64 Python entries /1M source chars, 8 JS entries; no new heap byte cap until measured and separately approved per CRC; one retained prepared revision per exact identity
**Overflow/safety:** No oversize cold object, active capture only; no unbounded MCP dictionary; memory pressure retire reusable unpinned only; cannot prune active proof
**Test oracle:** Count entries, char volume, actual native RSS, heap and leases; propose any new byte/object ceiling via change control (G03 G04 G11 G15).

### B29 — New source navigation and CodeLens work
**Scope/owner:** Non-diagnostic editor UI result rendering; existing diagnostic offers untouched (C12 C25 C07).
**Limit:** 200 eagerly displayed non-diagnostic items/page where provider supports continuation; lazy CodeLens resolve; 1 replaceable request/document/provider; use B04/B05; no new cap on native LSP completeness
**Overflow/safety:** If protocol cannot represent pagination, qualify exact feature semantics and measure; no silent truncated refs/completions; unknown/partial only per approved contract
**Test oracle:** Large file, cancelled lazy resolve, stale site, baseline p95 P22 (G02 G04 G11 G12).

### B30 — Shutdown and cleanup
**Scope/owner:** All session-owned work; standalone distinct (C01 C03 C05 C11 C14 C16 C20 C22).
**Limit:** No new work after draining; proposed 5 s host UI acknowledgement target, actual workers/processes remain accounted until exit; no arbitrary kill of unowned process
**Overflow/safety:** Revoke epoch, close listeners and pending intents, cooperative cancellation, safe owned process termination if qualified, close DB after actual exits; indeterminate effect reconciliation; no late output
**Test oracle:** Controlled barrier during index, validation, HTTP, terminal effect, close/restart; exact owner/exit receipts (G01 G02 G08 G09 G10 G11).

### Additional inherited limits

The following exact constraints supplement the preceding budgets and the owning algorithms. They do not authorize materializing a complete resident index.

- **INH-001:** Concurrent validation workers | 4 total; reserve one open/interactive slot when workspace work running — Exact per-engine scheduling bound
- **INH-002:** Pending path jobs | 512 total, coalesced by path — Exact per-engine scheduling bound
- **INH-003:** Workspace cursor batch | 64 — Exact per-engine scheduling bound
- **INH-004:** Consecutive high-priority dispatches while lower priority pending | 8, then dispatch one lower-priority if slot available — Exact per-engine scheduling bound
- **INH-005:** Pending persistence write entries | 256 — Exact per-engine scheduling bound
- **INH-006:** Active workspace cursors | 1 per current controller scope — Exact per-engine scheduling bound
- **INH-007:** Source bytes per job | 2,000,000 (existing disk limit extended P03) — Exact per-engine scheduling bound
- **INH-008:** BASE | Exact supplied extension and original fixture trees, same pinned disposable bench where applicable | Existing regression and common feature comparison — Exact corpus/operation/measurement contract; no substitution
- **INH-009:** PARITY | P21-H original fixtures, 166 mandatory annotations; TODO reference only; P21 cases | Exact branch and action semantics, never performance-only substitute — Exact corpus/operation/measurement contract; no substitution
- **INH-010:** SMALL | Generator seed 2201, 10 apps × 100 files, same distribution scaled below | Development smoke; not release scale substitute — Exact corpus/operation/measurement contract; no substitution
- **INH-011:** LARGE | Generator seed 2201, 100 apps × 1,000 diagnostic-eligible files exactly | Required 100k operation and resource workload — Exact corpus/operation/measurement contract; no substitution
- **INH-012:** LIMIT | Deterministic generated large source, deep/invalid syntax, high fanout, oversized record and queues | Explicit limit handling, not expected all-complete — Exact corpus/operation/measurement contract; no substitution
- **INH-013:** REAL | Owner-approved immutable Frappe/ERPNext/app corpus, no private data | Representative real workload; unavailable pins => blocked — Exact corpus/operation/measurement contract; no substitution
- **INH-014:** Cold LARGE | Exactly one authoritative acquisition per validation capture; no repeated parse for consumers of the same retained prepared revision; shared fact provider once per capture. Count index-stage preparation separately, as explained below. — Exact corpus/operation/measurement contract; no substitution
- **INH-015:** Warm unchanged LARGE | 100k content verification reads as eligible (plus declared metadata reads); zero unchanged source reparse when persistent payload/result compatible; 100% eligible persisted result hits when within disk/edge budgets — Exact corpus/operation/measurement contract; no substitution
- **INH-016:** One app severity policy (P06-T77) | Read affected policy once, <=1,000 affected candidate files, zero unrelated parse/revalidation/rebuild — Exact corpus/operation/measurement contract; no substitution
- **INH-017:** Ten schema consumers | Revalidate exact affected dependency consumer closure plus changed schema, zero unrelated consumers; report counts per key — Exact corpus/operation/measurement contract; no substitution
- **INH-018:** Negative lookup recovery | Exact ten consumers revalidated, no full text scan — Exact corpus/operation/measurement contract; no substitution
- **INH-019:** Single buffer edit | One parse per retained live revision across completion/hover/tokens/validation, no per-rule parse; no unrelated file reads — Exact corpus/operation/measurement contract; no substitution
- **INH-020:** Registry-only change | Reuse syntax tree, recompute affected facts/results; no unnecessary syntax parse — Exact corpus/operation/measurement contract; no substitution
- **INH-021:** Workspace queue | <=512 pending, <=4 actual running, one cursor, 64-source batch, reserve interactive slot; max 8 high dispatches before lower eligible dispatch — Exact corpus/operation/measurement contract; no substitution
- **INH-022:** Action candidate | <=8 targets/256 replacements, closure <=64 sources/8 MiB, no global index mutation or persistence — Exact corpus/operation/measurement contract; no substitution
- **INH-023:** Source unchanged size/mtime | Digest change observed, no stale cache hit — Exact corpus/operation/measurement contract; no substitution
- **INH-024:** Journal or edge saturation | Explicit partial/withheld publication, no dropped proof treated as current — Exact corpus/operation/measurement contract; no substitution
- **INH-025:** Cold full index LARGE (discovery to index-ready) | 180 s each run — Exact corpus/operation/measurement contract; no substitution
- **INH-026:** Warm unchanged index and digest verification LARGE | 60 s each run — Exact corpus/operation/measurement contract; no substitution
- **INH-027:** Cold full workspace validation after index-ready LARGE | 600 s each run — Exact corpus/operation/measurement contract; no substitution
- **INH-028:** Warm full workspace validation after index-ready LARGE | 180 s each run — Exact corpus/operation/measurement contract; no substitution
- **INH-029:** One-app policy revalidation LARGE (1,000 candidates) | 15 s each run — Exact corpus/operation/measurement contract; no substitution
- **INH-030:** Interactive validation ≤16 KiB, warm metadata | p95 150 ms service, p95 350 ms event-to-publication including debounce; max 1 s excluding explicit superseded requests — Exact corpus/operation/measurement contract; no substitution
- **INH-031:** Interactive validation competing with workspace/MCP | p95 500 ms event-to-publication, max 2 s; no starvation — Exact corpus/operation/measurement contract; no substitution
- **INH-032:** Completion/hover/navigation/tokens common operations | Candidate p95 <=1.25 × baseline p95 + 10 ms; absolute p95 <=250 ms service for <=16 KiB — Exact corpus/operation/measurement contract; no substitution
- **INH-033:** Single local action offer/plan | p95 250/500 ms, max 2 s on <=16 KiB; candidate closure cases measured separately <=3 s for <=64 sources/8 MiB — Exact corpus/operation/measurement contract; no substitution
- **INH-034:** Cancel observation and worker exit | Token check <=100 ms at cooperative checkpoints; max 2 s for measured <=2,000,000-byte parse cases; slot remains until exit even if ceiling fails — Exact corpus/operation/measurement contract; no substitution
- **INH-035:** Large engine peak RSS | <=2 GiB including native parse, SQLite, index and current snapshots; steady after 10 min idle <=1.5 GiB — Exact corpus/operation/measurement contract; no substitution
- **INH-036:** Combined extension host + engine peak increment | <=3 GiB above idle host baseline; measure actual process tree — Exact corpus/operation/measurement contract; no substitution
- **INH-037:** Repeated edit/close/restart | 1,000 cycles; settled RSS growth <=64 MiB and no retained stale request/worker/action refs — Exact corpus/operation/measurement contract; no substitution
- **INH-038:** Persistent disk | diagnostics payload budget 512 MiB, total SQLite db+WAL+SHM <=2 GiB after checkpoint; physical peak <=3 GiB; report actual metadata footprint — Exact corpus/operation/measurement contract; no substitution
- **INH-039:** Package size | <=25 MiB compressed per target, <=100 MiB extracted; delta to pure baseline reported — Exact corpus/operation/measurement contract; no substitution
- **INH-040:** Startup after index already prepared | activation to ready p95 <=3 s (10 measured launches, max 5 s); cold index measured separately — Exact corpus/operation/measurement contract; no substitution
- **INH-041:** P03/P19 | 2,000,000 UTF-8 source bytes | Explicit resource issue; no truncated analysis — Preserve exact scope and over-limit behavior; CRC scoped precedence
- **INH-042:** P04-A | Existing Python cache 64 entries / 1M characters plus live weak references | Evict unowned entries; retain active captures, measure memory — Preserve exact scope and over-limit behavior; CRC scoped precedence
- **INH-043:** P04/P09 | One parse per captured source/grammar; request-local memoization | No repeated per-rule parse or fallback — Preserve exact scope and over-limit behavior; CRC scoped precedence
- **INH-044:** P08/P15 | Five-hop static re-export resolution | Unknown/partial, not absent — Preserve exact scope and over-limit behavior; CRC scoped precedence
- **INH-045:** P09/P13/P15 | 4,096 flow transfer steps and 128 tracked identities per function | Partial proof; no speculative resolution — Preserve exact scope and over-limit behavior; CRC scoped precedence
- **INH-046:** P10 | 128 class identities / 4,096 merge operations | Explicit incomplete controller lookup — Preserve exact scope and over-limit behavior; CRC scoped precedence
- **INH-047:** P13 | 128 pending mutation obligations, one helper depth | Partial; no unbounded traversal — Preserve exact scope and over-limit behavior; CRC scoped precedence
- **INH-048:** P13/P14/P15 | 4,096 entries per relevant container | Partial; no silent truncation — Preserve exact scope and over-limit behavior; CRC scoped precedence
- **INH-049:** P17/P18 | 64 findings/request, 20 candidates/provider, 100 Fix All findings | Reject over-limit request; no partial Fix All — Preserve exact scope and over-limit behavior; CRC scoped precedence
- **INH-050:** P17/P18 | 256 replacements, 8 targets, 2 MiB edited source, 256 references/session | Reject plan or expire bounded reference; no incomplete edit — Preserve exact scope and over-limit behavior; CRC scoped precedence
- **INH-051:** P19-B | 2,048 journal batches, 100,000 changed keys | Old capture stale/uncertain; no false currentness — Preserve exact scope and over-limit behavior; CRC scoped precedence
- **INH-052:** P19-B | 1 MiB record, 2,048 observations/record | Nonpersistable result if current proof complete — Preserve exact scope and over-limit behavior; CRC scoped precedence
- **INH-053:** P19-B | 1,000,000 active reverse edges | Evict reusable unpublished; clear/mark affected coverage if proof cannot fit — Preserve exact scope and over-limit behavior; CRC scoped precedence
- **INH-054:** P19-B/C | 64 read/write batch, 256 pending persistence writes | Skip storage on saturation; bounded cursor — Preserve exact scope and over-limit behavior; CRC scoped precedence
- **INH-055:** P19-C/P20 | 4 actual workers, one interactive reserve, 512 jobs, 64 workspace batch, one cursor | Coalesce, dirty partition cursor; actual exit releases slot — Preserve exact scope and over-limit behavior; CRC scoped precedence
- **INH-056:** P19-C | 150 ms open-buffer change debounce, save/open 0 ms after reconciliation | Coalesce current revisions, do not publish stale — Preserve exact scope and over-limit behavior; CRC scoped precedence
- **INH-057:** P19-C | 8 consecutive high-priority dispatches | Fair lower-priority dispatch when eligible — Preserve exact scope and over-limit behavior; CRC scoped precedence
- **INH-058:** P19-C | 64 candidate closure sources, 8 MiB closure bytes | Withhold when closure proof unavailable — Preserve exact scope and over-limit behavior; CRC scoped precedence
- **INH-059:** P20-A | 512 watcher paths per batch; debounce 250 ms/max delay 1,000 ms; overflow reconciliation; progress ≤4/s | No dropped events, terminal event preserved — Preserve exact scope and over-limit behavior; CRC scoped precedence
- **INH-060:** P20-C | 2 MiB request body/stdio line and startup settings file, 32 ordinary stdio messages, 64 KiB response text | Reject/drain oversized input, whole-record omission counters — Preserve exact scope and over-limit behavior; CRC scoped precedence
- **INH-061:** P22-C new | 512 MiB diagnostics payload per bench | Bounded pruning, skip storage safely — Preserve exact scope and over-limit behavior; CRC scoped precedence
- **INH-062:** 1. Initial index enumerates all authorized classified files, reuses unchanged contributions only after required identity proof. Iterate partitions and serialize in bounded 64-source batches, not whole-cache encoded rows plus decoded rows plus unbounded upsert list; preserve P19-B read transaction identity across partitions and committed mutation guard. If bounded coherent snapshot cannot be obtained, refuse durable proof, reconcile rather than mix epochs. Release batch payload/serialization once accepted; publish early metadata with source-index-ready false until remaining scope complete. Use existing worker/queue limits, not new per-file task or pool. — Controlling bounded retention clauses
- **INH-063:** 2. One shared prepared source per exact authorized source/parser revision, one preparation per capture. Remove MCP per-file `_py_index_cache`/`_js_index_cache` strong references to full analyses. Existing shared Python and JS parser cache bounds are initial ceilings (64 / nominal 1,000,000 Python characters and 8 JS entries), not proof of heap bytes. Do not keep a single oversize cold entry merely to satisfy hit counts. Proposed rule: source text above retention budget is request-local only; P19 source max 2,000,000 bytes remains. All active buffers and actual workers counted separately, existing P19/P22 bounds and RSS gate binding. Exact replacement shared byte/object limits need measurement approval; no arbitrary new budget declared. Distinct registry-specific facts invalidated independently of syntax when safe. Release on close/eviction/cancel; keep actual worker slot until worker exits. Avoid second whole-project `SchemaMerger` cache per MCP service by using shared effective views for equivalent behavior, otherwise request-local specialized view (include_behavior flag and current coverage preserved). No retained old snapshots outside actual active captures/current controller references. — Controlling bounded retention clauses
- **INH-064:** 3. Use one bounded workspace cursor, 512 pending coalesced jobs, 4 running workers, 64-source batch, existing interactive reserve/fairness and cancellation. Maintain current findings and negative observations; do not remove reverse edges required to certify a published result. At 1,000,000 edge cap follow P19-B explicit incompleteness/clear affected publication, not silently forget. Reusable record eviction doesn't remove necessary current observations. — Controlling bounded retention clauses
- **INH-065:** 4. Retain persisted diagnostic slots with P19 strict `CacheKey`, neutral codec, dependency proof and 1 MiB per record / 512 MiB aggregate; fetch by current canonical path or bounded selected batch, no all-slots `load_file_diagnostics()` eager dictionary. Decode and verify on demand. Current publication controller may keep compact current record and evidence required for actions; no second reusable full copy. On startup rebuild current dependency edges only for accepted published results; unselected disk slots aren't current publications. Subsequent workspace cursor verifies all applicable files. No assumption that cached unseen source has no dependents for prospective safety. Storage failures are cache misses with typed issue and fresh analysis, not permission to return stale output. Never run full VACUUM per edit; preserve WAL, transactional accounting and multi-process guard. — Controlling bounded retention clauses

## Runtime qualification conditions

Verify these conditions at the applicable implementation owner and release gate. No requirement to repeat historical design audits.

### G01 — Session ownership, dependencies, dynamic dispatch and lifecycle
Design: map current and proposed owner, entrypoints, external dispatch, import phase, aliases, queue/teardown contracts; retain unknown routes. Implementation: emitted JS and actual Python imports, event/registration, retirement, cancellation, worker joins, no stale results.
**Reject / block:** No consolidation or retirement without consumer identity, ownership and lifecycle proof.

### G02 — Exact source capture, currentness, publication and invalidation
Design: captured source, digest/epoch/sequence, policy/registry/scope/site and typed dependency currentness; negative/incomplete dependencies; reverse observations independent of payload; bounded coalescing and prospective validation. Implementation: same-revision acquisition, cancellation and late response tests, persistent codec and migration, incompatible producer invalidation.
**Reject / block:** No publication, persisted reuse, action offer or cutover from legacy incomplete identity.

### G03 — Index, projections, field retention and conditional equivalence
Design: exact producer and consumer routes, Python API vs wire DTO, symbol reconstruction vs fresh analysis, layout fields, app/schema/hook order, missing/null and arbitrary record semantics, unknown hook and external caller universes, provenance/raw source acquisition and cache slots. Implementation: compare old/new consumer outputs and reverse observation/invalidation, migration, measurement.
**Reject / block:** No deletion, projection cutover or claimed memory reduction until field-specific parity and authorized removal; all 24 replacement proofs still open.

### G04 — Shared prepared facts, source parsing and editor context
Design: exact authorized facts, scope, positions/encoding, parser reuse boundaries, AST/JS/JSON/hook provenance, canonical vs heuristics; retain distinct editor context. Implementation: native parity, reexports without execution, partial fact correctness, measured reuse and resource caps.
**Reject / block:** No replacing exact diagnostic predicates with editor heuristics; no parser/index removal without consumer parity.

### G05 — Diagnostic registry, predicates, branch and acceptance identity
Design: preserve canonical rules, branches, provider evidence and effective defaults, exact VCP acceptance precedence; explicit unknown version/availability. Implementation: verify all affected positive, negative, incomplete, policy and rule/provider cases; no legacy ID/severity or predicate adoption.
**Reject / block:** No release certification by static review; affected rules blocked on actual proof and existing P24 residual gates.

### G06 — Guarded actions, prospective validation and effects
Design: exact eligibility, capability, revision, source anchor, affected set, outcome/cleanup proof, manual-only Fix All, no source.fixAll; distinguish independent user command. Implementation: guarded edit/creation/cross-file/prospective validation and failure cases.
**Reject / block:** No direct legacy client-message-derived edit; no unsafe apply, widened capability, or waived cleanup/currentness proof.

### G07 — Upstream version and source blockers
Design/preflight: obtain exact social-login dispatch evidence; pinned PyPika; exact version catalogue/deprecation availability; Babel extraction and effective label/context; independent DT-006 blocker and P06-D retained. Implementation: affected rule/provider acceptance with exact source facts.
**Reject / block:** No absence inference or unsupported version claims; affected work blocked until exact required proof.

### G08 — Source, navigation, site and effect authorization
Design: distinguish principal, route, source scope, private site reader, external dependency trust, open identity, guarded effects, path normalization and symlink/TOCTOU, capability and secrets. Implementation: adversarial and permitted-path cases, no unauthenticated widening, exact acquired bytes, valid navigation.
**Reject / block:** No effect or source read authority inferred from route, manifest, file existence, transport token or inferred app path.

### G09 — Bench, scaffolding, skills, tests/logs and local resource effects
Design: explicit selected site/workspace/bench/executable, separate user/MCP principals, argv/shell grammar, phase registration, consent, scoped atomic resource writes/cleanup, bounded output/logs/rotation. Implementation: actual shell, process tree, file effects and failure paths.
**Reject / block:** No widening or routing user commands through privileged MCP; no partial write assumed rolled back; no new feature changes without approval.

### G10 — MCP transport, privileged opt-in, export and privacy
Design: transport checks, session identity/admission, cancellation and bounded request/read/output, stable tool/resource/prompt shape, endpoint identity, default-deny privileged operations, configuration and secrets. Implementation: actual HTTP/stdio, session/lifecycle and isolation, site read and process tests.
**Reject / block:** No inferred privileged access from tool listing; no token/secret exposure or unbounded retained analysis.

### G11 — Resource bounds, performance and measurement
Design: preserve exact numeric ceilings, representative corpus, memory/disk/IPC/output/queues/latency budget. Implementation/release: pinned environments, warm/cold and stress corpus, retained heap, cleanup, measured regression/limits; no invented targets.
**Reject / block:** No performance improvement or memory savings claim without measured evidence; no release if required ceiling fails.

### G12 — Webview/tree UI, lifecycle and projection semantics
Design: DTO, event/request identity, graph filter and layout, focus, keyboard, CSP/text/escape sinks, clipboard, hidden view lifecycle. Implementation: browser/host tests, authorized navigation, stale response, state bounds, DOM and heap.
**Reject / block:** No behavior removal/consolidation absent parity; historical UI demos not acceptance proof.

### G13 — Test reachability, targeted assertions and parity
Design: preserve affected test intent, distinguish direct/indirect/mock/unknown, conditional skips, fixture and collection, exact Test Explorer selection and qualified outcomes; map remaining evidence only when affected. Implementation: actual collection and execution, positive/negative/incomplete, cancellation, failure, migration and parity; retain missing test evidence as gap.
**Reject / block:** No static count equals executed coverage; no runtime pass or skip outcome claimed; do not force 687 indirect links now.

### G14 — Non-code resources, package integrity and release
Design/preflight: complete affected resource/config semantics, pinned toolchain and ABI/native packaging, exact manifest and supported environments. Release: packaged VSIX actual contents and platform/host capability, documentation and tests; historical demo not evidence.
**Reject / block:** No release without actual required resource inclusion, pinned toolchain and supported runtime proof.

### G15 — Preserved P24 residual obligations and independent acceptance
Retain 47/127,13/47,348/988 independent examination coverage and 29 correction obligations, not certification. Resolve exact scoped contradictions and remaining independent checks at already assigned WP before affected acceptance; no normative correction now.
**Reject / block:** No affected acceptance on unresolved material ambiguity; no reapproval of P24 or G6; no general repeat audit.

### G16 — Original feature scope and product completeness
Preserve current status and gaps; decide product scope and identities only in RF-P02; later feature contracts and test evidence.
**Reject / block:** Preserve the intended feature scope and component responsibilities.

### G17 — Implementation scope

Preserve the specified architecture, resource limits and product behavior. Implement necessary integration changes locally. Do not publish or perform destructive operations without an explicit request.

## Cross-component invariants

- **Topology:** Host session per compatible authorized Bench/root context; distinct stdio engine and CI explicit composition. No cross-process singleton, no automatic root expansion; aggregate budgets RF-P04.
- **Shared semantics:** Retain FrappeEngine/CacheStore and neutral lookup services; no new semantic index. CRC field parity before removal; P19/CRC scope remains controlling.
- **Validation:** Existing single approved service, registry, runner, planner and controller ownership. No diagnostic contract changes or new endpoint; RF-P05 reconciles exact P24 path budgets.
- **Host effects:** Separate host controlled effect admission from standalone opt-in site execution and static preview. No authority from selected UI/DTO; no blanket terminal fallback or privileged default.
- **Inspector and webviews:** C21 owns F063 surface; reuse seven integrations and C20 message/lifecycle contract. No separate model, graph store or native Desk clone.
- **Incremental lifecycle:** Exact transaction-scoped read captures and SQL source-owned deltas, lifecycle/generation proof and existing bounds. No stat-only reuse or late publication; non-diagnostic budgets RF-P04.
- **Package structure:** 29 logical components, exact prior paths + proposed reservations, conditional atomic migration. No write budget, no empty stubs, no alias; prior diagnostic overlay controls.
- **Documentation and qualification:** RF-P02-DOC-01, actual version-qualified feature and diagnostics evidence. No unverified release or pending/future product docs; F021 remains blocked.
- **Session topology:** RF-P03 AD-01; no root widening or cross-process singleton.
- **Shared CPU admission:** P19 P20 diagnostic reserve and exact worker lifetime control; RF-P05 reconcile path/behavior.
- **Retention:** CRC field equivalence and P19 v7 currentness; no new heap byte ceiling.
- **Projection and UI:** Existing LSP/MCP result semantics and F063 scope unchanged.
- **Transport:** P20 exact body/text/stdio/cancel semantics; initialized HTTP session for validation only; session expiry/delete cancels active validations only; existing non-validation behavior unchanged absent separate scoped authorization; exact failed resource_limit validation envelope; no new tool or permission..
- **Effects and output:** No unqualified execution or Desk cloning; owning feature phases qualify.
- **Qualification:** P22 single-engine targets unchanged; no benchmark result or universal resource guarantee.
- **Delivery:** RF-P02-DOC-01 and RF-P03; P24 narrow first release; RF-P05 separate approval.
- Validation-only session gate and expiry/delete cancellation; existing non-validation optional-session/effect semantics; exact failed resource_limit; preparse/control qualification.
- Metadata-ready authorized open structural/known metadata and mandatory syntax; only full cursor waits source-ready; blocked/partial status.
- Separate current complete/partial/terminal vs stale/cancelled; retain observations; only C11 accepted eligible disk writes, MCP read-only.

## Excluded native Desk workflows

Do not implement a duplicate Desk administration or designer. Preserve the distinct developer-oriented features listed below.

- **DocType builder and creation wizard:** Native DocType form; no create/edit schema UI or automatic companion artifacts via wizard. Retain F015/F041/F063/F016.
- **Customize Form, Custom Field, Property Setter editor:** Read-only provenance/diff, source export and native link only; no live metadata mutation/sync UI. Retain F017/F063/F069/F033.
- **Client Script, Server Script and Print Format editors:** Native form editing; ordinary workspace source support and read-only diff allowed; no site-backed edit clone. Retain F042/F043/F044/F069/F016.
- **Workflow designer and permission manager:** Source condition/hook/role navigation only; no native workflow editing, transition execution or effective ACL manager. Retain F062/F063/F016/F041.
- **Report creation UI and live report runner:** Source exploration and existing companion coding assistance; use native report form/runner. Retain F077/F016.
- **Translation record editor:** Source catalogue navigation and file diff only; no Translation DocType record editor. Retain F079/F059/F060.
- **Workspace, Page, dashboard, list-view builders:** Source navigation only, no recreating Desk asset builders. Retain F015/F016/F062/F070.
- **Recorder/profiler dashboard:** Correlate approved logs and source; open native Recorder; no Recorder clone. Retain F065/F016/F064.
- **Scheduler/job administration dashboard:** Bench health/CLI maintenance and native Desk links; no job CRUD, queue payload/purge UI. Retain F009/F010/F065/F072.
- **Generic system console and Desk record browser:** Preserve distinct source-aware workspace notebook and bounded contextual sample only; no generic admin console/data-browser clone. Retain F066/F067.
- **Link-filter GUI builder:** Encoded source filter editing assistance only; native field/customize UI owns graphical filter configuration. Retain F020/F019.

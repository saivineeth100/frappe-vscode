# Architecture of Frappe VS Code

**In this guide**

- [Overview](#overview)
- [Deployment and dependency directions](#deployment-and-dependency-directions)
- [How the extension is organized](#how-the-extension-is-organized)
- [Request lifetime and safety](#request-lifetime-and-safety)
- [Session lifecycle and readiness](#session-lifecycle-and-readiness)
- [Resource limits](#resource-limits)
- [Performance testing](#performance-testing)
- [SQLite index and shared queries](#sqlite-index-and-shared-queries)


## Overview

The TypeScript extension host and Python semantic engine have distinct responsibilities. One shared source-analysis and validation pipeline supplies the editor, Inspector, MCP and CI. Lower-level parsers and storage never depend on transport or UI; live operations pass through explicitly authorized effect gateways. The diagrams describe logical service boundaries and dependency directions, not independently deployed services. See the [diagnostic architecture](diagnostics/architecture.md) for rule and action internals. Native Desk administration remains in Desk.

## Deployment and dependency directions

The TypeScript extension host owns activation, selected context, trusted effects and presentation. It runs where the authorized workspace is accessible, including the remote extension host; the desktop machine does not acquire remote path authority. The Python LSP process is the existing composition root. Embedded MCP shares its engine and validation service. Explicit standalone MCP and CI create their own authorized engine contexts, without editor buffers or automatic policy/site inheritance.

Debugger/application processes remain outside the static semantic engine. A worker is not another service. No TS semantic mirror, independent AI index or alternative validator.

```mermaid
flowchart LR
  subgraph H[VS Code extension host — local or remote workspace authority]
    ACT[Activation and session Host session manager] --> RPC[Protocol client Host protocol client]
    UI[Native editor, tree, Testing, webviews] --> RPC
    UI --> EFFECT[Explicit host effect gateway Host effect gateway]
    EFFECT --> BENCH[Qualified Bench process / user terminal]
  end
  subgraph L[LSP Python process]
    ROOT[Composition Python composition root] --> E[Shared engine Engine and index storage]
    RPC <-->|LSP and qualified requests| ROOT
    ROOT --> V[Single validation service Validation service]
    ROOT --> M[Embedded MCP MCP router]
    V --> E
    M --> V
    E --> DB[(Existing files/meta SQLite)]
    M --> LIVE[Explicit opt-in live bridge Live site bridge]
  end
  subgraph S[Explicit standalone MCP process]
    SR[Trusted stdio composition] --> SE[Own engine and scope]
    SR --> SV[Same validation implementation]
    SV --> SE
  end
  subgraph CI[Explicit CI process]
    CR[CI adapter CI adapter] --> CV[Same validation implementation]
    CV --> CE[Own captured engine context]
  end
  AGENT[MCP client] --> M
  AGENT --> SR
  LIVE --> SITE[Authorized site and principal]
```

```mermaid
flowchart TD
  Python_composition_root[Composition] --> LSP_diagnostics_adapter[LSP diagnostics]
  Python_composition_root --> Editor_semantic_projections[Editor projections]
  Python_composition_root --> MCP_router[MCP router]
  Python_composition_root --> CI_adapter[CI adapter]
  LSP_diagnostics_adapter --> Quick_action_planner[Action planner]
  LSP_diagnostics_adapter --> Validation_service[Validation service]
  MCP_router --> Validation_service
  CI_adapter --> Validation_service
  Quick_action_planner --> Validation_service
  Validation_service --> Diagnostic_registry_and_runner[Registry / runner / rules / policy]
  Validation_service --> Neutral_diagnostic_contracts[Neutral diagnostic contracts]
  Diagnostic_registry_and_runner --> Neutral_diagnostic_contracts
  Diagnostic_registry_and_runner -->|Injected facts and lookups| Semantic_lookup_service[Schema / hooks / symbols / references]
  Editor_semantic_projections --> Semantic_lookup_service
  Editor_semantic_projections --> Template_context_service[Jinja context]
  Editor_semantic_projections --> Report_and_translation_catalogue[Report and translation source]
  Template_context_service --> Semantic_lookup_service
  Report_and_translation_catalogue --> Semantic_lookup_service
  Semantic_lookup_service --> Engine_and_index_storage[Engine / index / storage]
  Engine_and_index_storage --> Shared_source_analysis[Shared parser and API registry]
  Semantic_lookup_service --> Shared_source_analysis
  Shared_source_analysis --> Source_identity_and_authorization[Source identity / authorization / dependency tracking]
  Engine_and_index_storage --> Source_identity_and_authorization
  Neutral_diagnostic_contracts --> Source_identity_and_authorization
```

Arrows show logical use and request/projection boundaries, not literal imports or new IPC routes. Python composition root injects lower service ports into Validation service/Diagnostic registry and runner and Editor semantic projections; Neutral diagnostic models are a leaf relative to diagnostic orchestration. Rules consume facts and lookups rather than importing the engine, SQLite, LSP or MCP.

Engine and index storage remains storage owner, Validation service is the sole neutral validator, Quick-action planner plans but does not execute, LSP diagnostics adapter coordinates accepted publication, MCP router projects MCP and CI adapter is a headless adapter. Neither a read-only projection nor a view grants an effect. Live site bridge and Host effect gateway remain separately authorized.

Lower index and parsers must not depend on higher diagnostics or transport; no cycles or ambient authority.

## How the extension is organized

**VS Code host.** `typescript/src/extension.ts` owns activation and disposal. The common session and server modules manage the authorized root, remote host, selected site, interpreter, generation and client. The protocol client validates typed messages and routes cancellation without deriving semantic facts. Commands, native views, webviews and editor adapters consume these services; the host never builds its own workspace index. Bench commands, scaffolds and diagnostic actions go through the trusted host effect gateway, which checks target, trust, capabilities, confirmation and conflicts before dispatch. A view, tool response or identifier cannot grant permission to write or execute.

**Python engine.** `python/lsp_server.py` and `python/lsp_common/server.py` compose the shared analysis session. `python/mcp_stdio.py` composes an independent authorized session when explicitly launched. Neutral source identity, authorization and dependency observations belong to the source models, security and dependency-tracking modules. These have no dependency on transports, rules or UI. `FrappeEngine` and `CacheStore` in the engine/index layer own discovery, normalized SQLite, coherent captures, atomic updates and guarded persistence. Only the engine opens storage; use typed query ports rather than direct database access from rules or presentation. See [source indexing](source-index.md) for parser, schema, module, hook, symbol, endpoint and relationship resolution.

**Diagnostics.** The validation service is the sole headless analysis entry. Prepared source, facts and the framework registry feed the rule runner; detectors return neutral evidence without I/O or effects. The policy layer controls applicability, severity, suppression and deduplication. Quick-action providers use surviving evidence and private prospective validation to produce guarded plans, not edits. Only the LSP adapter coordinates accepted current publications and eligible stable-disk persistence. MCP and CI use the same validation service without acquiring write authority. See [diagnostic architecture](diagnostics/architecture.md), [validation and caching](diagnostics/validation.md) and [quick actions](diagnostics/quick-actions.md).

**Feature services.** Editor completion, signatures, navigation, tokens, reference searches, report and translation catalogues use the same facts and query services. Jinja analysis is static, not template execution. The App Explorer, Inspector and graph share source projections and native Testing identities; opening an Inspector never fetches live metadata. The [Bench and Explorer](bench-and-explorer.md), [editor intelligence](editor-intelligence.md), [scaffolding](snippets-and-scaffolding.md) and [template](templates.md) guides explain the respective entry points and integration. [Testing, debugging and logs](testing-debugging-and-logs.md) own their run handles and streams. The [site workbench](live-site-workbench.md) uses a separately authorized, principal-bound live bridge for reads and explicitly reviewed effects; live records do not enter the static index. [AI/MCP](ai.md) owns context projection, tool routing and approved skill synchronization, not another analyzer or arbitrary autonomous execution. [Headless CI](ci-validation.md) uses the same validation policy and reports incomplete or failed coverage explicitly.

## Request lifetime and safety

Capture the authorized source revision, context and generation at admission. Reuse prepared source only for the exact identity; file timestamps alone do not prove freshness. Each query uses a coherent database read lease and relevant private overlays. Nested lookups reuse the parent lease; release cursors and worker ownership at actual exit. Superseded or revoked work cannot publish, clear newer findings, replace dependency edges or persist results.

Incomplete coverage and negative observations remain explicit. See [source index](source-index.md#query-and-capture-contract) and [validation](diagnostics/validation.md) for the capture, publication, invalidation and persistence rules.

Every effect is bound to its original host, site, principal and target. Recheck authority and currentness at dispatch; timeout or cancellation after a possible effect leaves an indeterminate outcome until reconciliation. Never retry automatically or stop an unowned process. Source navigation, selection, preview and inspection are not effect authorization. The [security guide](security.md) describes exact path, secret, capability and effect boundaries.

Webviews exchange closed versioned messages, render escaped data under CSP, and use generation-bound requests. Hide, replacement and disposal cancel applicable reads, release heavy pages and remove owned listeners, timers and tokens. Native keyboard, theme and accessibility behavior stays with the presentation layer. Read-only pages cannot invoke arbitrary files, commands or protected data. See [protocols](protocols.md) for transport, MCP sessions, editor coordinate mapping and private routes.

Existing authenticated non-validation MCP calls keep their session and effect-completion semantics; validation-specific cancellation, persistence and overload rules do not automatically extend to other tools.

## Session lifecycle and readiness

Session compatibility requires canonical remote authority, Bench/workspace analysis identity, exact authorized roots, trust and runtime/interpreter identity. Reuse only compatible sessions; do not implicitly broaden access for overlapping folders. Root discovery does not start every discovered Bench. Site switch is selected-context change, not a CLI default-site mutation; unknown installed-app membership is not verified membership. App-only source mode needs neither site nor a Bench executable. Route each document exactly; ambiguity requires selection or refusal.

Metadata-ready may admit eligible local source structural analysis with partial symbol coverage; source-ready is required for a complete workspace cursor. No inferred readiness from nonempty metadata. Old epochs retire references before disposal; actual workers and process trees retain ownership until exit.

```mermaid
flowchart TD
  H[Host session manager extension host] --> D[Authorized root discovery]
  D --> Q{Compatible resident session?}
  Q -->|yes| R[Reuse current client and engine]
  Q -->|no| L{Resident count under 2?}
  L -->|yes| S[Python composition root start and count engine]
  L -->|no| B[Explicit busy or safe switch]
  S --> M[Metadata ready]
  M --> I[One cold index or rebuild per host]
  I --> F[Source ready]
  I -->|unavailable| Z[Explicit blocked or partial workspace status]
  R --> J{Actual readiness}
  J -->|metadata| M
  J -->|source| F
  M --> O[Authorized eligible open-source capture]
  O --> P[Structural and known-metadata validation; partial symbol coverage]
  P --> A[Bounded per-engine admission; interactive reserve]
  F --> G[Captured site and request generation]
  G --> A
  F --> W[Full eligible workspace cursor]
  W --> A
  A --> E[Engine and index storage Shared source analysis Semantic lookup service shared semantics]
  A --> V[Validation service LSP diagnostics adapter diagnostic service]
  G --> X[Host effect gateway separately guarded effects]
  T[Standalone MCP or CI] --> O[Own explicit independent engine]
```

```mermaid
stateDiagram-v2
  [*] --> Discovering
  Discovering --> Blocked: unknown or unauthorized context
  Discovering --> MetadataReady: authorized root
  MetadataReady --> SourceReady: coherent source index ready
  MetadataReady --> Partial: source scan incomplete
  Partial --> SourceReady: authorized reconciliation
  SourceReady --> SourceReady: acknowledged site/policy change
  SourceReady --> Retiring: close / trust revocation / restart
  MetadataReady --> Retiring
  Partial --> Retiring
  Blocked --> Retiring
  Retiring --> Draining: revoke references and cancel
  Draining --> Closed: actual workers exit; close owned engine
  Closed --> [*]
```

```mermaid
sequenceDiagram
  participant H as Host session manager host
  participant S as Python composition root engine session
  participant W as LSP diagnostics adapter and other workers
  participant T as MCP router ingress
  participant D as Engine and index storage store
  H->>S: Drain old epoch
  S->>S: Stop new admissions, revoke generations
  S->>T: Close ingress and cancel scoped requests
  H->>H: Dispose watchers and views
  S->>W: Cancel queued/running and retire publications
  W-->>S: Actual worker exit, no late effects
  T-->>S: Handler ownership released
  S->>D: Close owned store once
  S-->>H: Exact terminal release receipt
  H->>H: Release resident slot
```

<a id="resource-contracts-and-qualification"></a>
## Resource limits

These are design limits and qualification targets, not measured performance. Resource admission must retain correctness, coverage and authority. Detailed parser, validation and SQLite limits are in [source index](source-index.md#sqlite-backed-semantic-index-and-query-lifecycle) and [validation](diagnostics/validation.md#resource-limits-and-failure-behavior). The [testing guide](diagnostics/testing.md) covers measurement and failure assertions.

### Engine and query limits

- Per extension host: at most two resident engines (including startup and drain) and one cold index/rebuild at a time. Discovered roots are not capped. Reuse a compatible session; never evict busy work or widen its roots silently.
- Per engine: four shared CPU preparation/validation slots; at most three noninteractive workers while LSP is active (eight total CPU slots for two engines). Indexing yields between bounded partitions. Eight ordinary query leases, at most four per external principal; nested lookups inherit the lease. At most 64 pending non-diagnostic queries per engine and 16 per session/route. Coalesce only equivalent replaceable requests; allow one latest request per key, never overwrite an explicit nonreplaceable search. After eight high-priority dispatches, serve an eligible lower-priority request without stealing the diagnostic reserve. Busy is explicit.
- Capture at most 2,000,000 source bytes per eligible source. Fallback source scans use partitions of 64 and one active cursor per query lease, with no arbitrary overall source-count cap. Prepared caches retain at most 64 Python entries / 1 million source characters and eight JS entries, one retained prepared revision per identity. Do not retain whole-workspace ASTs, idle captures or raw full source in storage. Active proof remains owned until completion; evict only reusable unpinned objects. Cooperative cancellation target: 100 ms at safe boundaries; native parsing has a separately measured 2 s limit. No forced thread termination or lock across a callback, network request or wait.

### Host presentation and transport

- Non-diagnostic custom pages: at most 200 items and 1 MiB encoded UTF-8, whole records, stable continuation; at most 32 live continuations per host session, expiring after 60 s idle. Stale continuations restart explicitly. No silent truncation of native LSP results. Lazy CodeLens and one replaceable editor request per document/provider.
- Graph expansion: 200 visible nodes and 1,000 visible edges per page; use filters, continuation and accessible lists, not a cap on authoritative relationships. Preserve unknowns and provenance.
- Webviews: eight active instances per host, two in-flight replaceable reads and 16 queued UI intents per view (not effects); 4 MiB retained encoded page data per view, 16 MiB aggregate. Hidden views release heavy DTOs and leases. New custom ingress: 256 KiB request envelope, 1 MiB response page, 32 ordinary outstanding custom reads across host sessions. Validate size and schema before effects or allocation where controllable. Reject oversized individual records explicitly; never parse a truncated response as complete.
- HTTP MCP: 2 MiB body and 64 KiB result bounds; eight ordinary in-flight requests per engine including body reads, two per session, bounded control/cancel lane of two. Existing session defaults are 256 sessions and 3,600 s idle. Validation requires initialization; authenticated non-validation can be sessionless but an explicitly unknown session is rejected. Validation overload uses its exact `resource_limit` failure envelope. Expiry/delete cancels only applicable active validations and retires their tokens; unknown/completed cancel is a no-op, cancellation notification has HTTP 202 and no notification response. Proposed qualified slow-client deadlines: 10 s progress idle, 30 s total body admission, 10 s stalled write. Apply only on qualified routes; do not infer non-validation cancellation from connection loss, change accepted effect completion or assume the request class before decoding. See [MCP protocols](protocols.md) for exact wire semantics.

### Live effects, logs and credentials

- Live reads: two active per host, one per captured site, no automatic queued execution; 30 s bounded metadata read, other reads capability-qualified. No fallback to another interpreter or site. Four finite Bench effects per host, one mutating operation per canonical Bench conflict domain unless separately qualified; no auto retry. Four managed process groups per host, one start/watch group per Bench and one test/debug run group per site by default. Count actual owned groups through exit; do not kill external processes.
- Finite effect output: 64 KiB maximum read chunk, 1 MiB retained redacted stream per operation, 4 MiB aggregate. Keep established public output tails and timeouts. Log streaming: four active streams/host; 64 KiB read chunk and initial tail, 1 MiB redacted ring per stream, one watcher and optional poll timer. Report lag, rotation, truncation and omitted bytes; close all resources on disposal. See [testing, debugging and logs](testing-debugging-and-logs.md).
- Workbench: 100 rows or 1 MiB serialized per page, 4 MiB retained per view within the shared webview limit, 256 KiB request body unless feature-specific qualification allows otherwise, 1 MiB retained endpoint response. Explicit scope/filter/continuation; no automatic authenticated redirects or hidden requests. Never put plaintext durable secrets in caches, logs, telemetry or command history; redact before retention and use only qualified secret transport. No default telemetry upload or promised secure heap erasure.
- Opt-in host metrics: 1,024 recent redacted events / 1 MiB per host and 256 bounded-label counters per fixed metric family. Drop oldest nonterminal debug events with omission counters; terminal state belongs to its operation. Disabled collection retains no event buffer.

### Performance and shutdown

On the pinned 4 vCPU/8 GiB reference profile, warm first-page static service p95 is at most 250 ms, first-page render p95 at most 500 ms, maximum 2 s, measured in 100 samples after five warmups. Exclude remote effect/network time, not semantic failures. Report full completion separately.

For two distinct engines, target combined host/engine peak increment of 4 GiB and settled 3 GiB after 10 minutes; each engine stays within 2 GiB peak/1.5 GiB settled and the single-host ceiling remains 3 GiB. These are measured gates, not portable hard RSS caps. For 1,000 view open/close/switch cycles, target additional settled host RSS growth at most 64 MiB with no retired view, lease or child references; engine growth is measured separately.

SQLite storage targets are 2 GiB settled/3 GiB peak per unique cache including journal and staging space, 512 MiB diagnostic payloads; two distinct caches 4 GiB settled/6 GiB peak, one cold maintenance at a time. See [WAL pressure and migration](source-index.md#wal-pressure-and-migration) for guarded pressure behavior.

Do not delete unrelated caches or active journals.

During shutdown, stop admission, revoke the epoch and close owned listeners/intent references. The proposed host UI acknowledgement target is 5 s, not permission to free running workers. Keep resources accounted until actual exit, reconcile uncertain effects and close owned storage only afterward. No unowned process termination or late publication.

## Performance testing

Measure semantic correctness and resource use together. Use the existing BASE, PARITY, SMALL, LARGE, LIMIT and REAL corpora, and exercise distinct-root and shared-root sessions, Inspector/graph expansion, editor/reference queries, mixed MCP/UI/validation traffic, disposable-site effects, logs, repeated lifecycle changes and storage pressure. Compare with the independent semantic oracle; retain full results, unknown coverage, raw timing, resource and operation measurements. The [testing](diagnostics/testing.md#performance-and-large-repositories) and [release verification](verification-and-release.md) guides describe the detailed test procedure.

Run qualification on exact pinned environments; untested capabilities remain unverified.

```mermaid
flowchart TD
  P[Pin actual environment and corpus] --> B[Exact baseline and semantic oracle]
  B --> R[Repeat cold/warm and interactive workloads]
  R --> M[Actual counters, RSS, disk, queue and output]
  M --> C{Complete semantics and safety?}
  C -->|no| F[Fail or blocked; preserve evidence]
  C -->|yes| N{All applicable numeric targets met?}
  N -->|no| F
  N -->|yes| A[Qualification evidence for review]
  A --> G[Explicit release authorization later]
```

## SQLite index and shared queries

The engine and index storage service (`C05`, split into `storage/{sqlite_store,discovery,invalidation,cache_store}.py`) owns a lean normalized SQLite v7 + FTS5 index and short-lived pooled read transactions; there is no resident workspace catalogue or duplicate TypeScript/renderer inventory. Warm startups use a `(dev, ino, mtime_ns, size_bytes)` stat fast-path (re-hashing only on mismatch, save, or explicit reindex). `dependency_tracking.py` (`C04`) stays a strictly I/O-free leaf defining the `DependencyStore` `Protocol`, while `C05` provides `SqliteDependencyStore` (zero `C04 ↔ C05` cycles). All webviews use `retainContextWhenHidden: false` with `getState`/`setState` restoration.

See [source index](source-index.md#sqlite-backed-semantic-index-and-query-lifecycle), [protocols](protocols.md#bounded-source-projections-and-private-routes), and [shared engineering contracts](../implementation-plans/contracts/shared-engineering.md) for the authoritative component matrix, tiered effect safety, 8 system SLAs, and two-tier TDD verification pyramid.

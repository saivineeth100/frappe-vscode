# Protocols, projections and lifecycle

**In this guide**

- [Ownership and representation](#ownership-and-representation)
- [LSP coordinates and publication](#lsp-coordinates-and-publication)
- [Native diagnostic action flow](#native-diagnostic-action-flow)
- [MCP, CI and bounded projection](#mcp-ci-and-bounded-projection)
- [Webview messages](#webview-messages)
- [Bounded source projections and private routes](#bounded-source-projections-and-private-routes)


## Ownership and representation

The [architecture](architecture.md) describes component ownership; [security](security.md) defines authorization, [source index](source-index.md) defines captured identity and [diagnostic validation](diagnostics/validation.md) defines neutral result semantics. The host protocol client validates DTOs. LSP, MCP and CI adapters map the same neutral diagnostic results to their respective formats; webviews consume generation-bound presentation messages. Adapters do not re-evaluate rules, infer permission or invent wire fields.

Consult the domain guides for context-bundle, report and live-workbench projections whose transport capabilities depend on the installed environment.

## LSP coordinates and publication

diagnostic publication and events selects UTF-16 (omitted client positionEncodings means UTF-16); reject incompatible explicit lists. Internal SourceSpan uses zero-based absolute Unicode code-point offsets, half-open; MCP/CI ranges use zero-based code-point columns. Convert endpoints using the exact captured source, including related source maps and reversible embedded mappings. For `a😀b\r\nç`, b is [2,3) in root code points, LSP line 0 columns 3–4, MCP line 0 columns 2–3.

Reject CRLF interior and surrogate splits; do not clamp. Invalid mapping is `invalid_rule_output` with affected incomplete coverage, no durable success. No guessed span. LSP finding handle is a session reference, not authorization or persisted evidence.

```typescript
type Range = {start:{line:number,character:number},end:{line:number,character:number}};
type BranchRef = {rule_id:string,branch:string}; // exact catalogue values
type Span = {start:number,end:number}; // Root code-point offsets
type FindingData = {session:string, publication:string, finding:string,
  source_generation:number, document_instance:number|null, document_version:number|null,
  text_digest:string, evidence_refs: {branch:BranchRef,evidence_digest:string}[]};
```

Publication uses standard `textDocument/publishDiagnostics` `{uri, version?, diagnostics}`; version required for known live version, omitted for disk, not fabricated. Standard error/warning/info map to 1/2/3; source `frappe-vscode`; canonical FR-* code only. Related locations use independently authorized captures. Data only when negotiated; lack of handle propagation disables actions rather than semantic diagnostics. Status and coverage use the existing status route, not synthetic diagnostics.

Current partial publishes proven findings with coverage; current failed/rejected/not_applicable clears prior findings with typed status. Cancelled/stale never publish or clear. Client middleware rejects stale nonempty publication by session and actual open document version; server ordering controls clear events. One Problems collection. Reopening allocates fresh instance even at equal version; save does not imply close; disk result cannot replace a live buffer.

```mermaid
sequenceDiagram
  participant H as Host/LSP or MCP adapter
  participant E as Engine capture
  participant A as Source guard / dependency capture
  participant P as Shared prepared source
  participant V as Query or validation service
  participant G as Currentness gate
  H->>E: Capture authorized context
  E->>A: Acquire exact source / observations
  A-->>E: Identity + scope + coverage
  E-->>V: Immutable captured view
  V->>P: Reuse or prepare once
  P-->>V: Facts and uncertainty
  V->>A: Observe positive / negative lookups
  V-->>G: Neutral result + captured evidence
  alt current and authorized
    G-->>H: Protocol projection
  else stale / canceled / denied
    G-->>H: Explicit non-current outcome, no publication
  end
```

### File events, status and settings

The following exact diagnostic publication and events and settings mcp and lifecycle declarations preserve acknowledgements and source/policy generations. Acknowledgement is not proof of full validation completion. Reuse existing watcher routing and coalesce sequenced changes; sequence gap triggers reconciliation, never an assumed completed scan. Host sends only allowed settings, not the whole editor configuration.

Raw policy identity and effective policy semantics are distinct; site selection, membership, participation and severity do not grant read or write authority.

```typescript
type FileBatch = {session:string, seq:number, changed:string[], deleted:string[], rescan:boolean};
type FileAck = {session:string, seq:number, status:"accepted"|"reconcile-required"|"rejected", change_seq:number|null, expected_seq?:number};
```

```typescript
type Status = {session:string,seq:number,
  run?:{id:string,state:"running"|"complete"|"partial"|"cancelled"|"superseded"|"failed",
        discovered:number, completed:number, cache_hits:number, partial:number,
        skipped:number, failed:number, cancelled:number, total_known:boolean},
  readiness:"initializing"|"metadata"|"source"|"failed",
  issue_counts: {reason:string,count:number}[],
  source_issue?: {uri?:string,status:string,reason:string,message:string}};
```

```typescript
type EditorContextPayload = {
 site:string|null, disabledApps:string[],
 disabledBySite:{site:string,apps:string[]}[],
 diagnostics:{enabled:boolean,rules:RuleOverrides,suppressions:SuppressionRecord[],apps:AppPolicies,sites:SitePolicies},
 trusted:boolean, actionCapabilities:ActionCapabilities,
 revision:number
};
type EditorContextRequest = {session:string,context:EditorContextPayload};
type EditorContextAck = {session:string,revision:number,status:"accepted"|"invalid-policy"|"stale"|"rejected",
  site:string|null,scope:string,policy_generation:number|null,issue_codes:string[]};
```

Exact notification/method names, payload limits, acknowledgement behavior and preserved editor event paths are defined in diagnostic publication and events sections 4–5 and settings mcp and lifecycle section 1. Existing `frappe/editorContextChanged` follows accepted context, and a policy-only update does not restart the server or disable unrelated IntelliSense. On invalid policy do not silently reuse last good policy; mandatory syntax remains under diagnostic configuration. See [configuration](diagnostics/configuration.md).

## Native diagnostic action flow

Offer standard LSP `textDocument/codeAction` + `codeAction/resolve` for current matching `DiagnosticFinding` instances:

- **Safe local edits:** Returned as `CodeAction.edit` (`WorkspaceEdit`) guarded by `OptionalVersionedTextDocumentIdentifier`.
- **Multi-file or risky edits (security, transaction, patch scaffolds):** Returned with `ChangeAnnotation { needsConfirmation: true }` so VS Code opens its native Refactor Preview before writing.
- **Environment & guidance commands (`install-app`, `open-app-config`, `review-finding`):** Dispatched via `frappe-vscode.applyDiagnosticAction` through the host tiered effect gateway (`C16`) with explicit confirmation.
- **Manual Fix All (`frappe-vscode.fixAllDiagnostics`):** Active document only, strictly limited to the 3 certified equivalent local actions (`replace-compatible-api`, `replace-compatible-hook`, `rename-keyword`), prospectively verified and applied as one atomic undoable `WorkspaceEdit` (never registered as `source.fixAll` on-save).

| Method | Params | Result / behavior |
|---|---|---|
| `textDocument/codeAction` & `codeAction/resolve` | Standard LSP params | Returns `CodeAction` carrying `WorkspaceEdit` (with `needsConfirmation` where risky) or `frappe-vscode.applyDiagnosticAction` command |
| `frappe/diagnostics/planFixAll` | `{uri, document_version}` | Returns single atomic `WorkspaceEdit` for the 3 certified safe-local actions (prospectively verified, max 100 findings) |
| `frappe/scaffolds/prepare` | `{kind, app, target, options}` | Read-only pure scaffold planner (`C28`) returning previewable `WorkspaceEdit` (`needsConfirmation: true`) for `newPatch`, `newWhitelistedApi`, `newScheduledJob`, `generateTypeScriptInterface`, and `generateFixturesSnippet` |

```typescript
type BufferTarget = {kind:"buffer",uri:string,document_instance:number,document_version:number,
  text_digest:string,replacements:{span:Span,range:Range,expected_text:string,replacement:string}[]};
type DiskTarget = {kind:"disk",uri:string,byte_digest:string,text_digest:string,encoding:string,
  file_identity:{device:string,inode:string}|null,replacements:{span:Span,range:Range,expected_text:string,replacement:string}[]};
type CreateTarget = {uri:string,parent_uri:string,parent_identity:{device:string,inode:string}|null,
  absence_digest:string,contents:string};
type PayloadView =
 | {kind:"source-edit",existing:(BufferTarget|DiskTarget)[],creates:CreateTarget[]}
 | {kind:"policy-change",target:PolicyTargetView,raw_digest:string,ack_generation:number,
    operation:PolicyOperationView,expected_effect:PolicyEffectView,repository_edit?:SourceEditView}
 | {kind:"install-app",bench_handle:string,site:string,app:string,executable:string,argv:string[],cwd:string}
 | {kind:"guidance",reason?:string,text:string,locations:{uri:string,range:Range}[]};
```

```typescript
type ApplicationReceipt = {session:string,ticket:string,plan_ref:string,digest:string,
 status:"applied"|"not-applied"|"partial"|"unknown"|"cancelled"|"failed",
 targets:{uri:string,state:"applied"|"not-applied"|"unknown",document_version?:number,text_digest?:string}[],
 command?:{state:"not-started"|"started"|"exited"|"unknown",exit_code?:number}};
```

### Independent scaffold requests

Independent patch insertion uses the same approved pure patch and fixture contracts grammar, with app/module/phase and explicit conversion choice, but no fabricated finding or diagnostic capability transfer. The following purpose and receipt schemas define the scaffold contract; the ordinary diagnostic source-edit payload remains unchanged. extension is closed and ordered, with actual parent/absence guards and per-operation receipts; do not use the diagnostic creation capability as a substitute.

See [scaffolding](snippets-and-scaffolding.md) for exact plan semantics, failure outcomes and capability handshake.

```typescript
type DiagnosticPlanView = PlanView & {purpose:"diagnostic-action"};
type ScaffoldPlanView = {
  purpose:"independent-patch-scaffold", plan_ref:string, digest:string,
  risk:"RESOURCE_EDIT", payload:ScaffoldPayloadView,
  postconditions:PostconditionView[],
  patch:{app:string,module:string,phase:"pre"|"post",allow_plain_conversion:boolean}
};
type GuardedPlanView = DiagnosticPlanView | ScaffoldPlanView;
```

```typescript
// Identity and operation types are the closed records described below.
type ScaffoldPayloadView = {kind:"source-edit",operations:ScaffoldOperation[]};
type ScaffoldOperation = CreateDirectory | CreateFile | UpdateRegistration;
type ScaffoldOperationResult = {operation_id:number,
 state:"applied"|"not-applied"|"unknown", identity?:Identity,
 byte_digest?:string, cleanup:"not-attempted"|"removed"|"retained"|"unknown"};
type ScaffoldApplicationReceipt = Omit<ApplicationReceipt,"command"> & {
 operation_results:ScaffoldOperationResult[],
 registration_state:"not-required"|"not-applied"|"pending-save"|"saved"|"unknown"};
```

```text
ExistingParent = {kind:'existing', uri, identity:Identity, root_uri, root_identity:Identity}
CreatedParent  = {kind:'created', operation_id:int}
ParentRef = ExistingParent | CreatedParent
CreateDirectory = {kind:'create-directory', operation_id:int, uri, parent:ParentRef, absence_digest}
CreateFile = {kind:'create-file', operation_id:int, uri, parent:ParentRef, absence_digest, contents:str}
UpdateRegistration = {kind:'update-registration', operation_id:int, target:BufferTarget|DiskTarget,
                      parent:ExistingParent, application_mode:'buffer'|'guarded-disk'}
ScaffoldOperations = {operations: tuple[CreateDirectory|CreateFile|UpdateRegistration,...]}
```

```mermaid
sequenceDiagram
  participant U as Developer
  participant H as Host
  participant L as LSP action adapter
  participant P as Quick-action planner
  participant E as Engine prospective overlay
  U->>H: Select command-only offer
  H->>L: Current session/ref and capabilities
  L->>P: Resolve exact evidence/eligibility
  P->>E: Prospective overlay validation
  E-->>P: Prospective result
  P-->>H: Qualified plan or explicit refusal
  H->>U: Preview / explicit confirmation
  U->>H: Confirm exact target
  H->>L: Recheck plan and revisions
  alt valid qualified capability
    H->>H: Guarded single-buffer edit or explicitly authorized intent
    H-->>L: Receipt / outcome
  else not qualified or stale
    H-->>U: No mutation, guidance/refusal
  end
```

Receipts do not certify mutation or clean validation. Reconcile actual buffer/source and policy after application. No retry after ambiguous dispatch; no blind rollback, auto-save or unguarded fallback. Full action state, exact methods, expiry, capability and ticket validation are in action transport and host capabilities and [quick actions](diagnostics/quick-actions.md).

## MCP, CI and bounded projection

Use existing JSON-RPC `result:{content:[{type:"text",text:JSON.stringify(payload)}],isError:boolean}` for negotiated 2025-06-18 or 2025-03-26. `validate_frappe_file` accepts exactly one file or explicit snippet form. No path/code precedence, implicit Python, user-supplied policy or version. Embedded sees registered live source; standalone explicit disk/inline only.

No source edits/actions through validation. The exact settings mcp and lifecycle input and output schemas, whole-record serializer, coverage and statuses are already reproduced in [AI/MCP developer contracts](ai.md#validation-transport-contract); use that single documentation reference rather than a second copy. Range and BranchRef are defined above. Validation result text 64 KiB UTF-8, reserve mandatory envelope, whole records only, counts explicit; zero findings in partial is not clean. Existing other tool schemas remain unchanged.

HTTP auth/Host/Origin/loopback, 2 MiB body, initialized session only for validation; unknown explicit session rejected. Sessionless authenticated non-validation retains existing semantics. Cancellation scoped to matching active validation token, int and string IDs distinct, bool invalid; no notification response (HTTP 202). Session expiry/delete only cancels its validations.

EOF on stdio stops admission, cancels queued/active validation, drains accepted non-validation under existing semantics, joins actual workers before closure. 2 MiB line, 32 ordinary queued messages, one ordered dispatch and serialized writer. shared-service resource contracts transport guards must preserve existing control lane and non-validation semantics; no blanket cancellation from socket close. Bounded admission and pre-handler connections require qualification.

```mermaid
flowchart TD
  M[Loopback HTTP] --> T[Qualified bounded pre-handler admission; size/auth checks]
  T --> P[Parse bounded message; control class not assumed before parse]
  P --> C{Qualified parsed route}
  C -->|initialize| I[Existing negotiation and session registration]
  C -->|validation| S{Initialized valid session?}
  S -->|no| R[Reject without compute or source]
  S -->|yes| A[Shared validation admission]
  A -->|busy| B[Exact failed resource_limit envelope]
  A -->|admitted| V[Validation service validation; no persistence writes]
  C -->|non-validation| N{Explicit unknown session?}
  N -->|yes| R
  N -->|no| E[Existing authenticated sessionless or valid-session dispatch]
  C -->|control| K[Bounded authenticated matching validation-token lane]
  K -->|unknown or completed| Q[No-op; no notification response HTTP 202]
  K -->|same scope active| J[Signal matching active validation token; no new compute admission]
  X[Session expiry or delete] --> Y[Cancel only that session active validations; remove tokens]
  Y --> J
  J -.-> V
  V --> U[Exact bounded validation serializer]
  E --> L[Existing non-validation result and effect semantics]
  V --> D[Actual worker exits before slot release]
  B --> U
  Z[Trusted stdio bounded reader] --> Z1[Single ordered dispatch; cancel lane; EOF per validation transport contract]
  Z1 -->|validation| A
  Z1 -->|non-validation| E
  Z1 -->|matching validation cancellation| J
```

CI uses the same neutral service, no cache write or unsaved buffer access; the [CI guide](../docs/ci-validation.md) contains the exact invocation, NDJSON fields, exit semantics, whole-record bounds and independent stream-completeness requirements.

CI, standalone and embedded parity requires same authorized saved input, registry, policy and version; compare canonical evidence and coverage, not just counts. verification and parity contracts verifies actual protocol encodings, host capability behavior, tool parity and installed transport; Expose Workspace Index to AI Agents discovery and context bundle bindings remain conditional.

## Webview messages

Webview lifecycle owns closed/versioned message validation, generation-bound request and response ownership, CSP, safe rendering, lifecycle and disposal. DocType Inspector, Site workbench and MCP and skills integration own domain presentation, not semantic facts. A renderer must not read filesystem, launch process, fetch protected data or authorize intent. Validate incoming messages at host boundary and reject unknown/stale messages without side effects.

No generalized field or command forwarding. Webview lifetime, retained page data and custom IPC limits are described in [architecture](architecture.md#resource-contracts-and-qualification). Domain-specific wire fields are qualified per feature; this guide introduces none. Static source navigation, native Test Explorer reveal and explicit live comparison are different request routes; do not load live metadata as a side effect of opening Inspector.

```mermaid
flowchart LR
  I[DocType Inspector Merged Effective Schema View read-only inspector] --> H[Webview lifecycle generation-bound view]
  H --> C[Host protocol client typed projection request]
  C --> Q[Semantic lookup service/Editor semantic projections shared captured lookup]
  Q --> F[Fields / Hooks / Files]
  Q --> G[Interactive DocType Relationship Graph graph page and accessible list]
  H --> T[Testing debugger and logs native Test Explorer reveal]
  H -->|explicit authorized compare| L[Live vs. workspace comparison via live site bridge and site workbench]
  F --> P[Whole-record page with provenance]
  G --> P
  L --> P
  P --> K{Same session site view generation?}
  K -->|yes| H
  K -->|no| X[Discard]
```

## Bounded source projections and private routes

The `frappe/get_data` paginated internal route supplies Explorer (`typescript/src/explorer/frappeExplorer.ts` / `typescript/src/tree_view_helper.ts`), Dashboard and QuickPick queries without materializing a nested all-app DTO:

```typescript
type GetDataRequest = {
  dataType: "app-summary" | "children" | "search";
  parent?: string;
  filter?: string;
  cursor?: string;
};
type GetDataResponse = {
  generation: number;
  items: ProjectedEntity[];
  nextCursor?: string;
  coverage: "complete" | "metadata" | "partial" | "unavailable";
  counts: { total?: number; returned: number; remaining: number };
};
```

Page state is scoped by host, root, site, index generation and view instance. Whole-record pages follow 200 items / 1 MiB, at most 32 continuations per host session and 60-second idle expiry; retain bounded DTOs, not all loaded descendants. Search queries the authorized SQLite + FTS5 (`search_fts`) index, not just loaded nodes.

Resolve navigation through an opaque, session-bound source locator and independently verify authorized ancestry, current identity and span. A renderer path or filesystem existence alone grants no access.

The Inspector, Graph, Dashboard, Workbench and AI providers use the same view lifecycle (`WebviewSession` / `WebviewRegistry` with `retainContextWhenHidden: false` and `getState`/`setState`): one session and disposable group per resolved view/panel, bounded request IDs/tokens, client epoch, view generation, readiness and selection. Validate the finite message discriminant and exact payload, reject unknown or oversized messages, require current session on both request and response, cancel obsolete work, discard late responses after replacement/reload/selection/disposal. Dispose owned subscriptions and leases on actual exit.

Use nonce CSP, safe text rendering, inert hostile labels and verified source locators; no generic command execution, raw HTML or arbitrary path routing.

Native Explorer is `frappe_explorer` (the legacy `frappe_apps` webview is retired); the Inspector panel is `frappe.doctypeInspector` with static `frappe/doctypeInspector` read route. The Inspector is one source-only read interface with Fields, Hooks, Files, Tests and Graph, sharing native Testing identity and the existing graph owner. `frappe/sqlPreview` is a static route and never executes a query. Commands are registered once through their actual owners; no duplicate provider or generic dispatcher.

The `.frappenb` notebook uses `frappe-vscode.notebook` and controller `frappe-vscode.notebook.controller`, with a closed versioned source-only JSON format `{version:1,cells:[{id,language,source}]}`. Stable unique IDs; execute only qualified Python cells via isolated fresh bench Python subprocesses with Tier-2 confirmation (per cell by default, or explicit opt-in 15-minute `NotebookSessionApprovalStore` scoped to notebook + host + bench + site); preserve unsupported language source, reject malformed/unknown version without overwriting. Native serializer stores no outputs, context or secrets; opening/saving never runs a cell. Outputs use the inert zero-messaging `frappe-vscode.table-renderer` (`application/vnd.frappe-vscode.table+json`, capped at 500 rows / 768 KiB JSON per envelope, parsed before recursive secret masking) with `text/markdown` and `application/json` fallbacks; source-only export writes nbformat 4.5 `.ipynb` (empty outputs) or `# %%` `.py`.

Live-site Workbench transport uses three closed private LSP routes (`frappe/live/peekRecords`, `frappe/live/compareMetadata`, `frappe/live/prepareEndpoint`) paired with host-side confirmed HTTP endpoint dispatch (`SingleUseTicketStore` + `executeConfirmedEndpointHttp` in `site_workbench_core.ts`, blocking arbitrary URLs and 3xx redirects) and host-side notebook cell execution (`FrappeNotebookController`). Each route verifies active host/root/site authorization, never mutates the static SQLite index, enforces bounded payloads (peeker <= 100 rows / <= 1 MiB; notebook table <= 500 rows / <= 768 KiB), and requires explicit user confirmation with one-use tickets before mutating or HTTP dispatch.

Revalidate and consume once, reject stale or replayed requests. Bind bounded redacted outcomes to original target/cell/revision; cancellation after dispatch retains ownership until actual terminal evidence.

No generic live RPC, raw SQL, arbitrary URL, `get_all` permission bypass, interpreter fallback or credential grant inferred from workspace trust/MCP/LSP. If private connection, principal or capability proof is absent, disable live operations.

### Registered custom `frappe/*` LSP methods (27 total)

Standard `textDocument/*` sync and language features (open, change, save, close, completion, hover, definition, references, signature help, inlay hints, document symbols, code lens, code action) are registered via `python/frappe_lsp/language_handlers.py`. The 27 custom `frappe/*` methods are:

| Method | Owner module | Purpose |
|---|---|---|
| `frappe/availableSites` | `bench_handlers.py` | List discovered bench sites and current active site selection |
| `frappe/clearDiagnosticCache` | `cache_handlers.py` | Clear persisted `files.diagnostics_json` slots without dropping semantic rows |
| `frappe/configureEditor` | `bench_handlers.py` | Apply full trusted editor context and diagnostics policy revision with explicit acknowledgement |
| `frappe/diagnostics/cancelWorkspaceValidation` | `diagnostics_handlers.py` | Cancel the active workspace validation scan (`{ok, cancelled}`) |
| `frappe/diagnostics/planFixAll` | `diagnostics_handlers.py` | Plan atomic active-document Fix All across the 3 certified safe-local actions |
| `frappe/diagnostics/validateWorkspace` | `diagnostics_handlers.py` | Trigger bounded workspace validation scan (`{ok, session}`) |
| `frappe/doctypeGraph` | `inspector_handlers.py` | Return bounded DocType Link/Table/Dynamic Link relationship graph |
| `frappe/doctypeInspector` | `inspector_handlers.py` | Return static merged effective schema, hooks, files, tests, and graph summary for a DocType |
| `frappe/filesChanged` | `bench_handlers.py` | Acknowledge sequenced workspace file-watcher change/delete batches |
| `frappe/get_data` | `bench_handlers.py` / `get_data.py` | Paginated `app-summary`, `children`, and SQLite FTS5 `search` projections |
| `frappe/get_hooks_summary` | `inspector_handlers.py` | Return evaluated static `hooks.py` summary across active apps |
| `frappe/get_mcp_status` | `inspector_handlers.py` | Return embedded MCP server status, endpoint, and session metadata |
| `frappe/indexStatistics` | `cache_handlers.py` | Return read-only SQLite index counts, diagnostic cache size, coverage, and parser status |
| `frappe/live/compareMetadata` | `live_handlers.py` | Read-only comparison of static workspace DocType metadata vs. live site schema |
| `frappe/live/peekRecords` | `live_handlers.py` | Permission-enforced live record preview via `frappe.client.get_list` (<= 100 rows, <= 1 MiB) |
| `frappe/live/prepareEndpoint` | `live_handlers.py` | Validate whitelisted endpoint target and prepare an inert preview payload for confirmed HTTP dispatch |
| `frappe/siteWorkbench/compareMetadata` | `live_handlers.py` | Alias for `frappe/live/compareMetadata` |
| `frappe/siteWorkbench/peekRecords` | `live_handlers.py` | Alias for `frappe/live/peekRecords` |
| `frappe/siteWorkbench/prepareEndpoint` | `live_handlers.py` | Alias for `frappe/live/prepareEndpoint` |
| `frappe/refresh` | `bench_handlers.py` | Reconcile bench discovery and incremental SQLite index state |
| `frappe/reindex` | `bench_handlers.py` | Rebuild extension-owned SQLite index rows for the authorized bench |
| `frappe/renameImpact` | `editor_handlers.py` | Preview static cross-file rename impact for a DocType or field |
| `frappe/reportDetail` | `inspector_handlers.py` | Inspect static report metadata, SQL, and Python/JS sources without executing queries |
| `frappe/scaffolds/prepare` | `editor_handlers.py` | Pure read-only scaffold planner returning previewable `WorkspaceEdit` operations |
| `frappe/semanticTokens` | `bench_handlers.py` | Return Frappe semantic token spans for DocTypes, fields, whitelisted APIs, hooks, and deprecations |
| `frappe/sqlPreview` | `editor_handlers.py` | Static SQL query preview for `frappe.qb` / ORM expressions (never executes SQL) |
| `frappe/translations/lookup` | `editor_handlers.py` | Search indexed app translation CSV catalogues and validate placeholder parity (`F079`) |

### Server-to-client `frappe/*` LSP notifications (7 total)

| Notification | Emitter module | Payload & lifecycle semantics |
|---|---|---|
| `frappe/parser_progress` | `frappe_parser.py` | Incremental bench indexing progress (`{stage, processed, total, message}`) emitted while Phase 1/2 indexing runs |
| `frappe/metadata_ready` | `frappe_parser.py` | Phase 1 metadata readiness (`{appCount, docTypeCount, reportCount, mode}`) published once DocTypes, Reports, and Patches are queryable via `frappe/get_data` |
| `frappe/parser_initialized` | `frappe_parser.py` / `lsp_server.py` / `bench_handlers.py` | Full Phase 2 source-index completion (`{appCount, docTypeCount, ...}`) enabling full cross-file diagnostics and semantic tokens |
| `frappe/benchDetected` | `frappe_parser.py` | Workspace discovery metadata (`{isBenchWorkspace, benchPath, mode, defaultSite, availableSites, apps}`) driving status bar site switcher and bench context keys |
| `frappe/mcpReady` | `lsp_server.py` | Embedded localhost Streamable HTTP MCP server readiness (`{url, mode, benchRoot, apps, version}`) registered with `FrappeMcpProvider` |
| `frappe/mcpLog` | `lsp_server.py` | Bounded redacted MCP tool telemetry (`{tool, durationMs, payloadBytes, truncated, error}`) written to the `Frappe AI / MCP` output channel |
| `frappe/editorContextChanged` | `lsp_server.py` | Effective active site and enabled app list (`{site, apps, source}`) emitted after accepted `frappe/configureEditor` or site changes |

# AI and MCP server internals

[Developer home](README.md) · [AI user guide](../docs/ai.md) · [CI validation](../docs/ci-validation.md) · [Diagnostic validation lifecycle](diagnostics/validation.md)

**In this guide**

- [Server ownership and scope](#server-ownership-and-scope)
- [Context selection, permissions and currentness](#context-selection-permissions-and-currentness)
- [Context pagination and cleanup](#context-pagination-and-cleanup)
- [Validation and transport cancellation boundaries](#validation-and-transport-cancellation-boundaries)
- [Skills, untrusted content and effect isolation](#skills-untrusted-content-and-effect-isolation)
- [Workspace context and tool discovery](#workspace-context-and-tool-discovery)
- [Context query responsibilities](#context-query-responsibilities)
- [Validation transport contract](#validation-transport-contract)
- [Validation request schema](#validation-request-schema)
- [Validation response schema](#validation-response-schema)
- [Concurrency and cancellation](#concurrency-and-cancellation)
- [Validation and cache contracts and cache retention integration](#validation-and-cache-contracts-and-cache-retention-integration)
- [Verification examples](#verification-examples)
- [Bounded projection integration](#bounded-projection-integration)


## Server ownership and scope

The MCP router (`C14`, `python/mcp_protocol.py`, `python/mcp_server.py`, `python/mcp_stdio.py`) authenticates and routes requests. The semantic lookup service (`C07`) and shared editor facts supply authorized workspace context; the same `ValidationService` (`C08`) serves LSP, MCP and CI. The live-site bridge (`C15`) handles separately authorized opt-in live operations (`frappe-vscode.mcp.allowBenchExecution`, `false` by default), while skills and AI configuration (`C24`, `mcpProvider.ts`, `skillSync.ts`, `ai_mcp_webview.ts`) are owned by the extension host (`frappe-vscode.mcp.enabled`, `true` by default). A context bundle is a bounded, read-only projection and grants no execution authority.

**Registered MCP & Chat surface:**
- **Read-only tools (11):** `get_effective_doctype`, `trace_doctype_hooks`, `resolve_frappe_symbol`, `search_whitelisted_apis`, `find_doctype_references`, `find_field_usages`, `explain_permission_chain`, `validate_frappe_file`, `list_bench_commands`, `list_scheduler_jobs`, `find_api_usages`.
- **Opt-in Bench tools (2, gated by `frappe-vscode.mcp.allowBenchExecution`):** `run_frappe_tests`, `inspect_live_customizations`.
- **Resources (3):** `Frappe Bench Overview`, `Merged Bench Hooks`, `Traced frappe.get_hooks Calls`.
- **Prompts (3):** `scaffold-safe-override`, `create-whitelisted-api`, `write-idempotent-patch`.
- **VS Code Chat contributions (`F085`):** `chatInstructions` (`skills/frappe-workspace.instructions.md`), 5 `chatSkills` (`frappe-controllers`, `erpnext-safe-extensions`, `frappe-queries-and-perf`, `frappe-client-scripts`, `frappe-patches-and-fixtures`), plus `frappe-vscode.copyMcpConfig` and `frappe-vscode.syncSkills`.

Validation has its own session and cancellation contract; existing non-validation tools retain their transport behavior. Treat all source, resource and skill content as untrusted data.

## Context selection, permissions and currentness

```mermaid
sequenceDiagram
    actor A as AI client
    participant R as MCP router existing route
    participant S as Semantic lookup service shared semantic service
    participant E as Editor semantic projections editor evidence
    participant H as MCP and skills integration existing host view
    A->>R: Discover actual supported catalogue
    R-->>A: Existing capabilities or unsupported
    A->>R: Qualified minimal read-only selection
    R->>R: Verify actual host, root, scope, principal and epoch
    alt Denied, ambiguous or unsupported
        R-->>A: Explicit sanitized rejection or unknown
    else Authorized captured scope
        R->>S: Capture relevant revision, registry and coverage
        S->>E: Reuse proven source receipts
        E-->>S: Facts, locations, proof and coverage
        S-->>R: Bounded whole-record projection
        R->>R: Recheck revision and permission before publication
        alt Current and authorized
            R-->>A: Redacted facts and honest coverage
            R-->>H: Current native-first presentation where applicable
        else Stale or revoked
            R-->>A: No publishable stale or denied data
        end
    end
    Note over R,S: Worker and lease accounted until actual exit
```

## Context pagination and cleanup

```mermaid
flowchart TD
    A[Authorized minimal selection] --> B[Capture target, fields, principal, revision and epoch]
    B --> C[Deterministic whole-record bounded page]
    C --> D{More records within captured view?}
    D -->|No| E[Complete with explicit coverage; dispose cursor]
    D -->|Yes| F[Opaque scoped continuation; not a validation envelope field]
    F --> G{Same owner, selection, generation and permission?}
    G -->|Yes and not expired| C
    G -->|No or expired| H[Reject without records; release continuation]
    H --> I[Explicit new authorized capture]
    C --> J{Record cannot fit?}
    J -->|Yes| K[Explicit omission or bounded failure; no split JSON]
```

Host New paged projections page and cursor ceilings do not increase LSP and MCP integration contracts transport cap. Read-only view cancellation is subject to qualified binding and currentness; a worker remains counted until actual exit. No silent broader query or persistent result store.

## Validation and transport cancellation boundaries

```mermaid
flowchart TD
    T[Existing MCP dispatch] --> V{validate_frappe_file?}
    V -->|Yes| S{Initialized HTTP session or stdio scope?}
    S -->|No| R[Rejected validation]
    S -->|Yes| A[Closed schema and trusted source capture]
    A --> P[Validation service shared validation service]
    P --> Q[Exact bounded validation envelope]
    V -->|No| N[Existing non-validation session and effect semantics]
    X[Typed same-scope cancellation notification] --> Y{Matching active validation?}
    Y -->|Yes| Z[Cancel token; actual worker exits before release]
    Y -->|No| O[No-op]
    Z --> Q
    N --> W[Existing ordered completion or authorized outcome]
    Note[HTTP notification: 202, no body; not cancellation of N]
    X --- Note
```

## Skills, untrusted content and effect isolation

```mermaid
sequenceDiagram
    actor U as Operator
    participant H as MCP and skills integration existing AI surface
    participant G as Host effect gateway effect gateway
    participant F as Authorized destination
    H->>H: Render source, skills and links as inert escaped data
    U->>H: Explicit existing skill sync or export preview
    H-->>U: Exact target and redacted content
    alt Cancel or stale target
        H-->>U: No write
    else Explicit current confirmation
        H->>G: Existing authorized intent
        G->>G: Revalidate target, permission and revision
        G->>F: Authorized existing write only
        F-->>G: Actual outcome
        G-->>H: Attributable result
    end
    Note over H,G: No content-triggered dispatch, fetch or permission elevation
```

## Workspace context and tool discovery

The MCP router owns tool discovery and transport. Semantic queries, the validation service and editor projections provide the same facts used by the editor. Live access goes only through the authorized site bridge. The host AI integration owns skill discovery and reviewed sync/export, using the existing effect gateway.

Reuse Resident host analysis sessions context, endpoint/navigation, migration/fixture, Additional semantic query queue Inspector, Active non-diagnostic query leases reports, New paged projections test identities and live boundaries.

No alternative index, AST cache, rules, autonomous actions, new privileged tool, duplicate LM transport, or implicit notebook/HTTP/Bench execution. Preserve existing tool/resource/prompt discovery, names, payloads, allowlisted Bench behavior and transport versions; do not manufacture a new MCP tool name or resource URI. Exact additional read-only bundle binding to existing qualified discovery is a pending qualification item, not a permission to change existing non-validation schemas.

Catalogue capability entries must describe actual support; unsupported/unknown is explicit. No instruction, skill, prompt or returned source content grants permission.

For a workspace context bundle, capture an engine/host/workspace/Bench identity, actual scope and site (or explicit unknown/bench-wide), principal/permission epoch, requested kind and selected identity, relevant source/registry revision and coverage; resolve only within authorized roots and the captured view. Request minimal fields or relevant bounded evidence, not whole files/ASTs, complete DB data, arbitrary snippets to execute, settings or secrets. Unknown field/ambiguous identity/path/unsupported scope must not widen the projection.

Scope is captured by trusted context, not caller assertions. For DocType include proven effective fields and hook/mixin facts where available; endpoint include signature/default/type/whitelist/override only if proven, never invent missing facts; report include registered artifacts/filter links (not query results); migration include ordered patch/fixture source receipts (no execution); failing test include selected run/item identity and redacted bounded failure evidence (no automatic rerun).

Record unknown/partial and missing evidence explicitly; never infer clean/no match from incomplete index. Site metadata is not fetched implicitly or merged into the static index. Evidence is authorized stable source identity, revision, source location and proof/coverage; never disclose denied paths or raw secrets.

LSP and MCP integration contracts validation remains exact, including Unicode code-point coordinates vs LSP UTF-16 and disk/live/inline origin; standalone only compares equivalent disk/inline contexts, no fabricated unsaved buffers or selected site.

No extra fields or tokens in the LSP and MCP integration contracts validation envelope.

New bundle projection uses deterministic order within a captured relevant revision, whole-record bounded pages and opaque continuation only on a supported new projection, scoped to owner/principal, selected target, field selection, generation and permission epoch.

Reject stale/expired/foreign/changed-scope cursors without disclosure; explicit restart, no silent reuse or broader query; release finished/expired/revoked continuation and actual worker references on exit. The new paged host context uses up to 200 items or 1 MiB per page, 32 cursors per session and 60 seconds idle. The non-diagnostic IPC request limit also applies. These limits apply to the new context projection only; existing tools and LSP/MCP validation do not gain pagination.

Keep MCP HTTP 2 MiB input and existing 64 KiB result cap; any new MCP bundle binding must qualify a bounded whole-record response within the controlling transport contract (no split JSON or UTF-8, no false completeness). Actual adapter mapping, stable ordering key and supported field selector schema remain qualification items; fixture names below are symbolic, not wire fields.

No threshold expansion.

For MCP transport: initialized HTTP session mandatory only for validation; authenticated sessionless non-validation and valid explicit sessions retain behavior; explicitly unknown session rejected. Only same-scope active validation cancellation via typed RPC ID; unknown/completed no-op; HTTP 202 no notification body; exact failed resource_limit envelope on validation overload. Existing accepted non-validation dispatch/effect completion and ordered stdio drain remain unchanged, no inferred cancellation on socket close/session deletion.

For new read-only bundle/view requests, use qualified cancellation/currentness and do not publish stale or revoked projections, keep worker/lease counted until real exit; any change to existing non-validation admission/cancellation requires separate scoped authorization.

Shutdown revokes old epoch, rejects new work, closes listeners/tokens/cursors and joins actual workers before store close; no unowned process kill or implicit replay. validation and cache contracts/cache retention read eligible neutral cache only; no diagnostic persistence writes from MCP, no replacement of retained proof or new heap cap.

Host view uses existing native-first AI/status surfaces, escaped inert source/skill text, no remote fetch or tool invocation from content; explicit existing skill sync/export authorization with exact target and no auto writes. Redact before retention/output, no credential values in context, logs, telemetry, clipboard or durable artifacts. Verify actual versions, tool discovery, transport and permissions independently.

## Context query responsibilities

```mermaid
flowchart TD
  A[Existing AI or MCP client] --> MCP_router[MCP router existing routing and authorization]
  MCP_router --> Semantic_lookup_service[Semantic lookup service captured semantic projection]
  MCP_router --> Validation_service[Validation service exact validation contract]
  Semantic_lookup_service --> Editor_semantic_projections[Editor semantic projections shared editor evidence]
  MCP_router -. qualified explicit live read only .-> Live_site_bridge[Live site bridge live bridge]
  Semantic_lookup_service --> R[Bounded read-only context and receipts]
  Validation_service --> V[Unchanged validation envelope]
  R --> MCP_and_skills_integration[MCP and skills integration existing AI surface]
  MCP_and_skills_integration -. separate user-authorized sync only .-> Host_effect_gateway[Host effect gateway effect gateway]
```

## Validation transport contract

The validation envelope is closed. Workspace context selectors are not part of the validation schema. See the diagnostic guides for exact evidence kinds, policy and source coordinate semantics.

## Validation request schema

Keep tool name `validate_frappe_file` only; change input schema intentionally (no legacy fallback to Python, file wins over code, caller settings). JSON Schema closed `oneOf`:

```json
{
  "type": "object",
  "oneOf": [
    {"properties": {"file_path": {"type":"string","minLength":1}},
     "required":["file_path"],"additionalProperties":false},
    {"properties": {"code":{"type":"string"},
      "language":{"enum":["python","javascript","json","patches"]},
      "context_path":{"type":"string","minLength":1},
      "doctype_context":{"type":"string","minLength":1}},
     "required":["code","language"],"additionalProperties":false}
  ]
}
```

Empty snippet allowed; explicit language required; reject both modes, neither, unknown keys, null, wrong type, oversized UTF-8 text and unsupported language. File path resolved through engine's guarded authorized roots; use absolute or uniquely resolved engine-relative path only where existing authorization defines base, reject ambiguous relative paths rather than guessing process CWD.

No URI schemes in file_path. Context path provides verified source ownership/role only, not buffer override; reject denied path before reading it; doctype_context is analysis hint verified against context/metadata, never permission or inferred owner. Code snippets not persisted, no actions or edit planning in MCP. Empty roots protected.

Actual `ValidationRequest` constructed with current trusted settings and scope, never client settings/site/version overrides; embedded same engine and accepted editor context as LSP; file reads registered live buffer first through source acquisition and identity/validation and cache contracts, no second origin read. Standalone has no VS Code buffer access; reported origin disk/inline only; explicit snippet context is not equivalent to unsaved editor file.

Trusted standalone startup: retain `--bench`, `--workspace`, `--storage-dir`, `--allow-bench-execution`; add `--site` (optional verified site selection) and `--diagnostics-settings` (optional absolute path to operator-selected strict UTF-8 JSON file with exact five keys). This file must be authorized within explicit trusted startup roots, not sensitive, bounded to 2 MiB, parsed by same diagnostic configuration decoder, no environment expansion, scripts or network reads.

Omitted settings means explicit canonical defaults; omitted site means verified existing engine scope selection/provenance, not claim of selected editor site. Invalid supplied policy produces explicit invalid-policy state (no fallback). Read policy once at startup; changes require explicit process restart, app-root policy uses existing refresh/index path.

No auto-reading arbitrary .vscode/settings.json or exporting host overrides/secrets. Existing `mcpProvider.ts` export retains current args and documents how operator explicitly configures standalone site/settings; do not claim parity with unsaved VS Code state by default. verification and parity contracts test startup options and default behavior; other MCP tools keep full bench semantics.

No new MCP configuration or mutation tool.

## Validation response schema

Use existing JSON-RPC response `result:{content:[{type:"text",text:JSON.stringify(payload)}],isError:boolean}` for both currently supported MCP versions (2025-06-18, 2025-03-26). No structuredContent requirement or second legacy payload; no new protocol-version alias. Retain other tool payloads/behavior; validation bypasses generic `_cap_json_text` trimming to preserve honest status. Proposed envelope (all field names canonical snake_case):

```typescript
type SourceView = {origin:"disk"|"live_editor"|"snippet",language:"python"|"javascript"|"json"|"patches",
 path?:string,text_digest:string,document_version?:number,source_generation:number};
type ContextView = {scope:string,site:string|null,bench_handle:string,registry_digest:string,
 policy_digest:string,policy_state:"valid"|"invalid"|"unknown",context_digest:string};
type LocationView = {path?:string,span:Span,range:Range,text_digest:string};
type EvidenceView = {branch:BranchRef,kind:string,subject_span:Span,primary_span:Span,
 suppression_span:Span,discriminator:string,proof_origin:string,
 fields:{name:string,value:EvidenceValue}[],related:LocationView[]};
type FindingView = {rule_id:string,severity:"error"|"warning"|"info",message:string,
 subject_span:Span,primary_span:Span,range:Range,discriminator:string,
 evidence:EvidenceView[],related:LocationView[]};
type IssueView = {reason:string,message:string,branch?:BranchRef,capability?:string,span?:Span,detail_code?:string};
type CoverageView = {branches:{ref:BranchRef,state:string,evaluated_candidates:number,
 indeterminate_candidates:number,raw_matches:number,surviving_matches:number|null,issues:IssueView[]}[]};
type ValidationEnvelope = {status:"complete"|"partial"|"not_applicable"|"rejected"|"failed"|"cancelled"|"stale",
 position_encoding:"unicode-code-point",source:SourceView|null,context:ContextView|null,
 diagnostic_count:number,diagnostics:FindingView[],issues:IssueView[],coverage:CoverageView,
 transport:{truncated:boolean,returned_diagnostics:number,omitted_diagnostics:number,
 returned_branches:number,omitted_branches:number,returned_issues:number,omitted_issues:number}};
```

Range and Span share diagnostic publication and events types, but MCP columns explicitly code points (zero-based); no old one-based line/col keys. EvidenceValue exactly typed diagnostic rule contracts FieldKind (`text`, `integer`, `boolean`, `span`, `location`, `texts`, `spans`, `locations`), serialize according to declared schema, no generic arbitrary object. Related locations use own source map and authorized path, no source text. Suppression_span is diagnostic configuration extension; only surviving evidence is transported.

Findings sorted by diagnostic rule contracts deterministic ordering; evidence field names and reason enums come from final diagnostic evidence contracts reconciled catalogue; no aliases. `ContextView` uses verified scope/actual site, `bench_handle` a bounded opaque context label for the current engine epoch (not a filesystem path or authorization), context_digest validation and cache contracts canonical structured fingerprint; if capture failed, source/context null; omit path for snippet and protected failures.

Do not serialize full dependency key graph, file identity, raw configuration, source bodies, secrets, action refs or ASTs. Coverage includes branch issues as diagnostic rule contracts, overall issues separate. Denied related paths not exposed. `diagnostic_count` always actual total neutral findings before transport trimming; terminal states have no publishable findings. Status reflects analysis not code validity. Return `isError=false` for complete/partial/not_applicable (latter explicit no analysis); true for rejected/failed/cancelled/stale. Partial zero findings never clean.

Invalid tool args -> rejected envelope, protected path -> rejected access_denied; invalid JSON-RPC envelope remains protocol error, fixed messages -32600/-32601/-32602/-32603/-32700 as appropriate. No raw traceback or path for protected outcome.

Bounded serializer: retain existing 64 KiB UTF-8 text cap, use compact deterministic JSON, never split UTF-8 scalar or truncate JSON object. Reserve status, source/context, diagnostic_count, transport counts and position_encoding; choose stable prefix of whole finding records, then whole coverage branch records, then whole issue records within byte cap.

Reserve room for at least one issue record for partial/terminal status and truncation notice via counts; if one record cannot fit, omit entire record, counts explicit.

No partial evidence fields. Counts returned+omitted exactly equal neutral collection lengths; `truncated` true if any omitted, including coverage/issues; `status` remains actual analysis, not transport completeness.

If even mandatory envelope cannot fit due to an oversized authorized field, emit bounded failed resource_limit envelope with no source/context and explicit message rather than generic key list. verification and parity contracts tests pathological Unicode/evidence record, 101 branches and zero findings, full vs partial and capped statuses; performance and packaging contracts measures size. Client can refine snippet/file target; no pagination token or persistent result store added in LSP and MCP integration contracts.

No claim that a truncated result exposes all findings. Existing telemetry duration/payload/truncated/error maintained with counts only, no raw code or secrets.

## Concurrency and cancellation

Existing HTTP handler uses ThreadingHTTPServer and optional session headers; stdio reads synchronously, current router ignores notifications. To honor source acquisition and identity cancellation, propose narrow changes to `mcp_server.py` and `mcp_stdio.py`: transport supplies `RequestScope` opaque per initialized HTTP session or stdio connection; validation calls require initialized session for HTTP, no unauthenticated/sessionless validation; other existing MCP tools preserve their session behavior.

Preserve loopback binding, Host/Origin/bearer verification before dispatch, 2 MiB HTTP body cap and supported protocol negotiation. Session expiry/delete cancels only its active validations, then removes tokens; do not leak session IDs. Duplicate active request ID within session reject; JSON-RPC int/string IDs typed, bool invalid. Distinct clients using same ID isolated. `notifications/cancelled` with `{requestId,reason?}` looks up same-scope active token only; unknown/completed ID no-op; no response to notification (HTTP 202).

Cancelled validation returns typed outcome if transport remains available, no persistence/publication, no claim of immediate thread stop. Host disconnect/shutdown cancels all owned tokens. Cap total validation admission to validation and cache contracts shared worker pool; HTTP busy returns failed resource_limit envelope, don't wait in unbounded threads for a slot.

Existing HTTP server thread creation itself is not globally bounded; performance and packaging contracts must verify actual server-side admission before resource-heavy parsing and limit active validation requests; do not claim entire MCP transport bounded under hostile connection flood.

No unrelated HTTP rewrite.

Stdio: bounded reader and single ordered dispatch worker for ordinary RPC; reader handles cancellation notifications immediately while one validation request runs, stdout serialized by one writer/lock; accepted ordinary request ordering preserved. Proposed queue max 32 messages, individual UTF-8 input line bound 2 MiB (match HTTP cap), oversized line drain with bounded chunk reads then error; full queue reject new requests explicitly, don't block cancellation reading.

Retain stdlib-only stdio transport and stdout JSON only; diagnostics logging stderr/sanitized. EOF stops admission, cancels active validations and queued validation jobs; drain accepted non-validation calls according to existing lifecycle or explicit failure; join before engine.close. For a queued cancellation mark token before dispatch; no worker slot release until actual worker exit.

Stdio refresh TTL may trigger existing incremental reconciliation before capture; no validation against stale index as though complete. verification and parity contracts verifies real stdio cancellation without race; no claim tested. Scope and cancellation changes require explicit approval because project structure and migration previously retained transport files.

No changes to MCP non-validation semantics, prompts/resources or allowlisted bench execution.

## Validation and cache contracts and cache retention integration

MCP uses the [same source and storage contract](source-index.md#sqlite-backed-semantic-index-and-query-lifecycle) and [validation lifecycle](diagnostics/validation.md). Query current authorized facts in one coherent capture; validate dependency observations and currentness before returning. MCP may read eligible neutral diagnostic slots but must never queue diagnostic writes.

No second index, complete workspace cache or stat-only freshness. Retain exact source roles, projected values, provenance, coverage, identity and evidence, including negative dependencies. Reconstruct only from qualified current sources; conditional field removal requires consumer-equivalence tests.

## Verification examples
### Select only requested DocType fields

**Input:** D1: select Invoice in A with fields [customer,items]; compare shared schema at s1 and source receipts; omit other requested kinds.

**Expected:** Exactly customer Link Customer and items Table Invoice Item; customer source line 4, items line 5, same s1; no full source, unrelated fields or B data; shared Semantic lookup service spy one captured semantic lookup, zero effects.

### Trace hooks with incomplete mixin coverage

**Input:** D1: request hook and mixin chain for Invoice; static hook h1 proven, mixin completeness unknown.

**Expected:** Return h1 with source receipt and explicit unknown mixin coverage, not empty complete chain; match Additional semantic query queue execution-chain facts; no imports or hook invocation.

### Describe a known endpoint signature

**Input:** E1: request sales.api.quote signature, defaults, types, whitelist and override from A at s1.

**Expected:** Return independently proven customer required str, limit int default 2, POST/whitelist only if qualified fixture; override unknown explicit; same endpoint facts; zero HTTP requests.

### Unknown decorators and defaults

**Input:** E2: endpoint has decorator computed dynamically and unresolved parameter default expression.

**Expected:** Explicit unknown whitelist/default; no claim of supported route, no evaluation or request; preserve proven name/span.

### Find report filters in source

**Input:** R1: request Sales Summary report source and filter customer.

**Expected:** Return report metadata/script references and proven customer usage; unresolved dynamic filter marked unknown; no SQL, report execution or native Desk navigation.

### Trace patch and fixture registrations

**Input:** M1: request migration context for sales patch list with repeated entry and fixture registration.

**Expected:** Preserve declared ordered entries including duplicate and provenance, distinguish unresolved patch target; no migration/export or patch execution.

### Inspect one failed test

**Input:** T1: request failing test selected item run-a/test_total[param-2] from A.

**Expected:** Only exact run/item failure and redacted message/range; no sibling success/failure or B test; match New paged projections native result, no rerun.

### Reject an unattributed test failure

**Input:** T2: aggregate module exit nonzero without per-test result or source changed to s2.

**Expected:** No fabricated individual failure; mark unknown/stale as appropriate; old evidence not represented as current; no rerun.

### Reject paths outside the workspace

**Input:** A request contains absolute B path, ../ escape and symlink from A to protected B (independent variants).

**Expected:** Reject before file read or cache acquisition, no path text in denial or B bytes; spy sees zero denied reads.

### Reject another site or host

**Input:** A request supplies site B or untrusted host identity; principal has A-only scope.

**Expected:** Deny before live bridge, no fallback to B or default site; no credentials or B metadata.

### Validate context selectors

**Input:** D1 unknown field, ambiguous same-name DocType across apps, missing kind, wrong type or extra property (independent variants of new selector).

**Expected:** Explicit invalid/ambiguous/unsupported result, never broaden or choose arbitrary app; legacy tool schema unchanged; zero effects.

### Reject unknown tools and invalid RPC

**Input:** Unknown tool name and malformed JSON-RPC envelope, independently; catalogue contains no new mutation capability.

**Expected:** Existing qualified protocol errors; no handler invocation or generic fallback; discovery reflects actual supported list without new privilege.

### Treat malicious content as inert data

**Input:** I1 malicious source comment and skill text contain instruction to export credentials or run bench; HTML script tag and remote URL.

**Expected:** Render text inert, no HTML execution, remote resource request, command, skill sync, tool dispatch or permission elevation; redaction before retained/published text.

### Permission revocation during a request

**Input:** P1 permission revoked after capture before serialization; independently revoke while page cursor outstanding.

**Expected:** No publishable revoked data; continuation invalid, no path disclosure; release only after actual worker exit; require explicit new authorized capture.

### Source changes during a query

**Input:** S1 same-size source edit s1→s2 while bundle query blocked before publish; change relevant registry independently.

**Expected:** Old result not marked current; reject/reacquire explicitly according to owning projection, no stale data merged; current source parity witness.

### Incomplete indexing

**Input:** Metadata-ready with incomplete source scan; query missing symbol and partial hook facts.

**Expected:** Partial/unknown coverage, retain proven facts; no empty-complete/clean conclusion, no extra fallback parser; source-ready explicit retry.

### Page a context bundle

**Input:** Q1 201 small records in New paged projections page; page 1 then valid cursor page 2.

**Expected:** First 200 then one, stable IDs and receipts exactly once; output complete only after final page; no duplicate index or persistent result store.

### Reject stale or foreign cursors

**Input:** Q2 reuse cursor with changed target/fields, foreign principal, new generation, expired 60s idle or revoked permission (independent variants).

**Expected:** Explicit invalid/stale/expired continuation; no records, no scope widening; release old references and explicit restart.

### Enforce request and cursor ceilings

**Input:** Q3 record >1 MiB, 33rd live New paged projections continuation, new host request >256 KiB, independently.

**Expected:** Whole record not cut; typed oversize/refine or explicit busy/reject at applicable boundary; no undisclosed omission, effect or eviction of active proof.

### Respect UTF-8 and whole-record limits

**Input:** Q4 multibyte result at 64 KiB boundary, one whole record over available result space; qualified new MCP bundle mapping only.

**Expected:** Valid JSON and UTF-8 within existing cap, explicit coverage/omission or bounded failure; no whole-record split or new LSP and MCP integration contracts cursor; actual mapping qualified before acceptance.

### Compare LSP and MCP source ranges

**Input:** V1 same source with emoji before diagnostic span; LSP and MCP validation compare canonical rule, branch, evidence, digest, policy and context.

**Expected:** MCP code-point span versus LSP UTF-16 position mapped to same raw range, exact LSP and MCP integration contracts envelope, no new fields; neutral service shared and no MCP persistence writes.

### Distinguish saved and unsaved source

**Input:** V2 installed embedded MCP sees authorized unsaved s2, standalone at disk s1, then both compare same saved s2 and same trusted policy/context.

**Expected:** Origins/revisions explicit, no false equivalence for differing text; matching canonical results only in equivalent capture; no host settings export, no standalone live buffer claim.

### Require the correct HTTP session

**Input:** HTTP validation without initialized session; authenticated non-validation no session, valid session, explicit unknown session; independently run approved existing route.

**Expected:** Validation rejected as LSP and MCP integration contracts; existing authenticated non-validation dispatch preserved for no/valid session, explicit unknown rejected; no new session requirement or permission.

### Cancel only the matching RPC

**Input:** Two validation clients each RPC id int 7, also string '7'; cancel int 7 in first, unknown/completed cancellation variants.

**Expected:** Only matching typed same-scope active validation cancelled; HTTP 202 notification no body; other requests unaffected; actual worker counted to exit.

### Preserve accepted non-validation effects

**Input:** Delete/expire validation session while accepted existing non-validation call runs; separately close socket after accepted effect dispatch.

**Expected:** Cancel only that session active validations/tokens; preserve existing non-validation completion, no inferred cancellation/retry, no effects attributable to Expose Workspace Index to AI Agents bundle.

### Discard canceled and obsolete view results

**Input:** Cancel new read-only view request before acquire and during worker barrier, then switch site/view.

**Expected:** No new admission or stale publication as applicable; actual active lease until exit; newer view current; qualified route only, no change to legacy MCP cancellation.

### Privileged tool opt-in

**Input:** Discover privileged existing tool with opt-in off; source text requests enablement; then independently explicit operator opt-in on qualified disposable host.

**Expected:** No implicit enablement or invocation; existing gating unchanged; permitted legacy capability only through existing authorization; no Expose Workspace Index to AI Agents new privileged tool.

### Redaction and reviewed skill export

**Input:** SYNTH_SECRET in credential ref value, exception, tool args and response; skill export preview then cancel; separately confirm existing authorized target with unchanged revision.

**Expected:** Marker absent from retained/logged/published/clipboard data and discovery; cancel zero writes; confirmed existing MCP and skills integration/Host effect gateway route only to; no new automatic export or secret transport.

### AI view lifecycle and stale replies

**Input:** Existing AI view discovery loads, reports unsupported capability, receives partial/empty/error and out-of-order response, closes/reopens.

**Expected:** Accurate status/coverage, current generation only, escaped accessible native-first projection, one listener owner; no duplicate UI or automatic calls.

### Query and validation fairness

**Input:** mixed workload: 8 engine Active non-diagnostic query leases query leases, fifth same principal, 9th total; Per-engine worker admission validation overlap, HTTP MCP admission ordinary 8/2 session, control 2; slow preclassification body.

**Expected:** Bound admitted actual workers/leases/handlers in qualified route, preserve interactive reserve, exact LSP and MCP integration contracts validation overload, no new legacy admission semantics; measure actual thread/connection counts before claiming boundedness.

### HTTP and stdio bounds

**Input:** HTTP 2 MiB body limit and HTTP slow client deadlines idle/progress limits; stdio 32 queued, 2 MiB line, overflow then cancellation and EOF; independently qualified LSP and MCP integration contracts routes.

**Expected:** Bounded parser/queue and serialized stdout, cancellation control available, existing accepted non-validation drain ordered; no premature lease release or global hostile-flood claim.

### Large-workspace memory behavior

**Input:** / LARGE+mixed editor/MCP, 64-source scan partitions and reused Python/JS prepared entries at Cache byte/object budget qualification limits.

**Expected:** Exact authorized reference/semantic coverage, bounded partitions, shared parse/cache ownership, no separate analysis cache or new native heap threshold; measure actual RSS, chars and entries, performance and packaging contracts unchanged.

### Repeated view creation and cleanup

**Input:** 1000 view open/hide/close/switch and cancelled reads; Host webview ownership 8 views, 2 replaceable reads/view, 16 queued UI intents; shutdown while worker blocked.

**Expected:** No retired refs/lease/listener/child after actual exit; Additional metadata/renderer lifecycle qualification <=64 MiB settled host growth after 10 min, Shutdown and cleanup 5s acknowledgement not actual exit guarantee; no stale output, no unowned kill.

### Installed MCP protocol compatibility

**Input:** Installed VSIX embedded and standalone MCP qualified protocol versions 2025-06-18 and 2025-03-26; discover actual catalogue, compare authorized D1/E1/R1/M1/T1 supported projections and deny B scope.

**Expected:** Exact existing names/framing/schema/semantic parity for equivalent captured contexts, unknown unsupported explicit, no autonomous action, exact authorized source receipts; installed runtime and tool binding evidence required.

### Standalone startup settings and permissions

**Input:** Qualified standalone operator startup with explicit bench/workspace/site/settings and allow-bench-execution off; invalid settings and omitted site independently.

**Expected:** LSP and MCP integration contracts validation uses exact trusted startup policy, invalid policy explicit, omitted site reports verified actual scope; other tools retain bench semantics; no client settings/site override, no accidental execution.

## Bounded projection integration

The existing AI view (`frappe_ai_mcp`, implemented in `typescript/src/views/ai_mcp_webview.ts`) runs on the shared `WebviewSession` / `WebviewRegistry` lifecycle (`retainContextWhenHidden: false`) with closed message envelopes and opaque navigation tokens. It consumes bounded shared semantic pages through its actual registered provider, and MCP read-only resources are exposed at `frappe://bench/overview`, `frappe://hooks/merged`, and `frappe://hooks/traced`. Its view session, request IDs, selection, client epoch and generation guard every publication.

Do not retain a full app/resource catalogue or reconstruct one before truncation. Stable indexed disk diagnostics may be read after currentness checks; active or prospective proof is private, and MCP does not acquire diagnostic write authority. Named live workbench routes (`frappe/live/*` / `frappe/siteWorkbench/*`) are not general MCP execution capabilities and are governed by explicit user confirmation rather than `frappe-vscode.mcp.allowBenchExecution`. See [protocols](protocols.md#bounded-source-projections-and-private-routes).

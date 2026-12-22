# Plan 06 — LSP/MCP cutover and first release

**Storage invariant:** Use the SQLite-backed capture/query design in Plan 03 after WP-04-A; no resident workspace mirror or legacy fallback.


<!-- task WP-06 -->

## 21 — WP-06: LSP/MCP cutover and client action integration

Prerequisite: WP-05. Components: C01 C02 C03 C05 C11 C14 C16 C17 C19.  Resource budgets: B01 B02 B03 B11 B12 B14 B25 B26 B30.

### Qualification requirements

**Current host/transport proof.** Check current installed artifact, actual LSP/MCP shared core, context, exact ABI/bootstrap and host type/API qualification. Do not equate pinned source, native manifest or mock with actual installed host receiving-side guard, closed-document publication parity, C15 principal-bound live capability or version-dependent provider certificate. Existing P20 and RINT tests remain exact; unavailable actual native or cross-process proof retains conditional capability/partial coverage rather than fallback. No later-feature-only proof required to close WP-07 independent diagnostics scope.


### Complete production registry and shared acceptance

Activate the one production registry only after all concern declarations and action providers exist. Execute P06-T01, P06-T02, P06-T04 and `test_production_catalogue_exact` against the actual complete registry. Assert exact 86 IDs, 127 branches, 14 owners, 50 distinct upstream selector IDs / 58 allocations, 29 error / 32 warning / 25 information, 74 enabled and 12 opt-in, mandatory syntax only. Run shared cross-rule tests against actual detector functions and current VCP policy. Earlier synthetic runner/selector tests are not evidence of complete production registration. The selected original binding assignments in the test register are authoritative for scheduling; rerun earlier suites after final activation.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/diagnostics/test_facts_python.py` | 1 |
| `python/tests/diagnostics/test_lsp_actions.py` | 55 |
| `python/tests/diagnostics/test_lsp_diagnostics.py` | 67 |
| `python/tests/diagnostics/test_mcp_validation.py` | 36 |
| `python/tests/diagnostics/test_policy.py` | 22 |
| `python/tests/diagnostics/test_registry.py` | 3 |
| `python/tests/diagnostics/test_runner.py` | 1 |
| `python/tests/diagnostics/test_service.py` | 17 |
| `python/tests/diagnostics/test_sqlite_index.py` | 1 |
| `python/tests/diagnostics/test_suppression.py` | 3 |
| `python/tests/test_server.py` | 2 |
| `typescript/test/diagnostics.test.ts` | 25 |
| `typescript/test/dxFeatures.test.ts` | 1 |


### SIDX-01 — final transport binding

WP-04-A has already migrated every preexisting index reader and app DTO path; verify that before final neutral diagnostic cutover. LSP, standalone/embedded MCP share the same captured C07 lookup ports, not an independent index or service cache. Preserve exact P20 wire envelopes, UTF-16 vs Unicode ranges, cancel/currentness, standalone settings, guarded editor writes and original host lifecycle. Internal `frappe/get_data` page contract is the one approved storage cutover exception; all other existing public protocol semantics unchanged. No idle SQLite lease in token, callback or host page; new query work uses actual admission and closes after worker exit. Keep original diagnostic statistics/cache/reindex controls, counts from selected SQL query. SIDX tests below add cross-transport parity, not replacement of P20/P21.

### SIDX-01 — exact added test bindings (NOT RUN)

These are additional acceptance cases, not replacement IDs. Implement only within authorized owning checkpoint;  In the compatible local test environment, execute the listed Python nodes with `python -m pytest <path>::<node>` from the repository root (substitute the literal binding below); for TypeScript use the repository’s existing qualified test runner/build and exact named test case. Installed-host, cross-process and benchmark cases require their actual stipulated topology/evidence, not a mocked pass. A path or node label is not an executed test.

**SIDX-T36 — `python/tests/diagnostics/test_sqlite_index.py::test_transport_capture_parity`**

Fixture: Same authorized captured disk/buffer through LSP and standalone/embedded MCP, different scope/epoch, cancellation

Assert: Exact existing neutral findings/coverage/evidence/order/ranges, volatile nonpersistable, UTF16 vs Unicode unchanged; same shared query owner, no old adapter fallback.

Preserves: P20,P21. Status: NOT_RUN.

### SIDX-01 — narrow path ceiling overlay

These exact additional or revised path responsibilities supersede only incompatible inherited storage dispositions. Existing 859 allocations remain traceable. Actual source-task admission remains explicit; no unrelated edits or new feature activation. Full exact scoped responsibility is in the included `tracking/sqlite-index-scope.csv`.

| Path | Owner | Scope |
|---|---|---|
| `python/tests/diagnostics/test_sqlite_index.py` | VERIFY | SCOPED MODIFY exact SIDX test cases SIDX-T36 only; all NOT_RUN until execution. |

Switch LSP and standalone MCP to the same neutral validation service without duplicating the engine. Map LSP ranges with negotiated UTF-16 contract and MCP Unicode coordinate contract, preserving exact syntax zero-width and evidence identity. Route document open/change/close, watchers, site/config and source-ready events through captured epoch and current generation; cancel or suppress stale publication and clear closed/revoked state. Wire resolved actions through exact command/choice/edit DTOs with current raw revision, capability and authorization checks at host dispatch; no executable effect from action offer or render. Preserve non-validation MCP operations and cancellation semantics, LSP lifecycle and existing non-diagnostic consumers. Retire old validator/DiagnosticItem only after all direct consumers are switched, no aliases. No source.fixAll registration; U02/U03-dependent independent scaffold mutation held. PB-01 only with specific necessity and authorization. Verify parity and real compatible native host behavior before release qualification.


Controlling contracts: `P20-A-diagnostic-publication-and-events.md`, `P20-B-action-transport-and-host-capabilities.md`, `P20-C-settings-mcp-and-lifecycle.md`, P20-D and C30/C31 deltas.

### Regression suites (run after all referenced implementations exist)

```bash
python -m pytest python/tests/diagnostics/test_lsp_actions.py python/tests/diagnostics/test_lsp_diagnostics.py python/tests/diagnostics/test_mcp_validation.py python/tests/diagnostics/test_service.py python/tests/test_mcp_server.py python/tests/test_schema_and_validator.py python/tests/test_server.py
```


### Implementation requirements

Documentation is verified at WP-07.

**Completion criteria:** Atomic final transport cutover. Validation-only HTTP initialized-session/expiry cancel; preserve non-validation routes; exact resource_limit. Metadata-ready open validation, current partial publication, complete disk persistence only, MCP read-only. UTF-16 vs code-point mapping, guarded action and separate scaffold; A04 U01 U02 U03. PB-01 proposes conditional C03 module only after approved slice necessity; PB-02–06 use existing allocated paths; see adjudication. No write authority.

### Implementation scope

Wire both transports to single service; remove old validator and old DiagnosticItem once direct consumers migrate. Preserve non-diagnostic behavior and LSP/MCP lifecycle; guarded actions, watcher/ack, no source.fixAll registration. Hold affected independent scaffold mutation until U02/U03 resolved.

1. Inspect existing symbols, consumer usages and tests in actual checkout. Preserve unrelated existing changes.
2. Select a small coherent slice; compare scope to exact allowlist below. Use existing components and preserve all other responsibilities. Implement real behavior with meaningful docstrings and comments.
3. Add corresponding positive, negative, incomplete and regression assertions from owning acceptance tables; no empty stubs or placeholder tests.
4. Run the targeted tests locally and check actual assertions and results.
5. Check the changes and test results; record remaining failures or unavailable prerequisites and continue with independent work.


### Additional regression suites (run once their nodes exist)

```bash
python -m pytest python/tests/diagnostics/test_lsp_actions.py python/tests/diagnostics/test_lsp_diagnostics.py python/tests/diagnostics/test_mcp_validation.py python/tests/diagnostics/test_service.py python/tests/test_mcp_server.py python/tests/test_schema_and_validator.py python/tests/test_server.py
```



### Interfaces and algorithms

Current amended predicates and schemas control. Implement shared dependencies in their owning tasks.

#### P20-lsp-and-mcp-integration — operative technical contract

#### 1. Scope and normative references

Preserve the single ValidationService (P03), source maps (P04), 86 canonical rule IDs and 127 branches (P05/P16-E), hierarchical policy (P06), 55 action IDs and safety ceilings (P17/P18), and P19 capture/cache/scheduling contracts. This document and P20-A, P20-B, P20-C, P20-D specify the adapters; they do not add a validator, cache, parser, policy resolver, action provider or public MCP mutation tool. The final integrated wire contracts below are approved design; implementation, actual host capabilities and runtime verification remain pending. Preserve all 931 mandatory P06–P19 scenario families and earlier architecture requirements. P06-D stays reference-only.

#### 2. Source-grounded migration boundaries

Basis: supplied `frappe-vscode-main(2).zip`; paths refer to its repository root. Static inspection, not an execution result.

| Source | Observed behavior | Required disposition |
|---|---|---|
| `python/lsp_server.py:249–299` | Extension gate excludes patches.txt; `_format_diagnostics` subtracts one from line and copies columns; no data or related information | Use P04 domain classification and strict mapped ranges; structured result handles |
| `lsp_server.py:331–495,598–670` | Legacy cache and asynchronous tasks; document queue and publication state intertwined | Delegate scheduling/publication to P19 controller after authoritative document preparation |
| `lsp_server.py:1722–1966` | Message-regex code actions, WorkspaceEdit and commands | Replace atomically with P17 planner adapter; no message parsing or old dispatcher |
| `lsp_server.py:1985–2042,2077–2089,2139–2182` | FilesChanged, refresh, reindex, editor configure; broad refresh | Single accepted change batch, sequenced policy acknowledgement, scoped invalidation |
| `lsp_server.py:2212–2430` | Embedded HTTP router, staged index, initialization and shutdown | Inject shared validation service and host policy capture, close worker ownership before engine |
| `python/mcp_protocol.py:100–145,812–850` | Cached validator in service tuple; double read; file wins over snippet; defaults language Python | Explicit input union, single service invocation, typed outcome |
| `mcp_protocol.py:29–94,230–265,430–495` | 64 KiB JSON text trimming, synchronous dispatcher, notifications ignored | Validation-specific bounded serializer; scoped cancellation; no exception leakage |
| `python/mcp_server.py:139–265` | Loopback HTTP, bearer, Host and Origin validation, optional session header, 2 MiB request cap | Preserve security and body cap; validation requires initialized session for cancellation isolation |
| `python/mcp_stdio.py:main` | One blocking stdin loop, trusted bench/workspace CLI options, own engine | Explicit trusted diagnostic settings and bounded cancellable dispatcher |
| `typescript/src/extension.ts:132–230,350–374,566–715,1145–1153` | Debounced watcher, unacknowledged configureEditor, restart lifecycle | Sequence batches, policy ack, session-owned actions and progress |
| `typescript/src/common/server.ts`, `types.ts`, `utilities.ts` | Shared language client startup, initialization options and selector | Extend options and add file plaintext/ini selectors with server exact patch-role gate |
| `typescript/src/common/settings.ts` | Effective configuration read | Keep non-diagnostic settings; use approved `diagnostics/settings.ts` for five diagnostics values |
| `typescript/src/commands/scaffold_commands.ts`, `scaffold_core.ts` | Separate patch insertion code | Shared P11 pure insertion plan adapter; preserve independent UI, don't grant diagnostic authority |
| `typescript/src/commands/bench_commands.ts`, `bench_terminal_core.ts` | Terminal dispatch incl. fallback | Preserve ordinary commands; never use fallback for diagnostic install intent |
| `typescript/src/mcp/mcpProvider.ts` | Embedded definition and explicit stdio export | Preserve existing export; document explicit standalone context parameters, not automatic policy mirroring |
| `package.json`, `package-lock.json`, `python/requirements.txt` | VS Code engine ^1.109.0; client locked 12.0.0; @types/vscode locked 1.146.0; pygls 3.0.0, lsprotocol 2025.0.0 | Minimum-host capability test required; newer types do not prove minimum runtime capability; no new dependencies in P20 |

#### 3. Composition and ownership

| Exact path | Responsibility |
|---|---|
| `python/lsp_server.py` | Existing registration, document preparation, trusted initialization and injection; remove migrated diagnostics functions/state |
| `python/frappe_lsp/diagnostics.py` | P19 controller; accepted event routing, publication/currentness and run status |
| `python/frappe_lsp/diagnostic_mapping.py` | Neutral finding/issue/coverage wire projection, strict ranges, authoritative reference indexing |
| `python/frappe_lsp/code_actions.py` | LSP offers and custom action requests, session refs, capability/recheck/receipt coordination |
| `python/mcp_protocol.py` | Same validation service, request schema, bounded result, scoped cancellation; other tools unchanged |
| `python/mcp_server.py` | Narrow proposed session and cancellation context forwarding; HTTP security/transport retained |
| `python/mcp_stdio.py` | Narrow proposed trusted settings startup and bounded input/dispatch separation |
| `python/frappe_engine/security.py` | Reuse P19 guarded read and P17 authorized write intent validation; no writes from engine |
| `typescript/src/diagnostics/actions.ts` | Host actions, preview, typed choices, capability probes, guarded application and run UI |
| `typescript/src/diagnostics/settings.ts` | Read raw settings, revisioned sync, policy destination verification |
| `typescript/src/extension.ts` | Attach/detach per-client adapters, watchers, trust/site/configuration events, command registration |
| `typescript/src/common/server.ts`, `types.ts`, `utilities.ts` | Initialization, selector and diagnostic middleware only; preserve launch and unrelated providers |
| `typescript/src/commands/scaffold_commands.ts`, `scaffold_core.ts` | P11 planner transport and UI; delete duplicate insertion algorithm at coordinated cutover |
| `package.json` | Five P06 window settings, explicit action/Fix All/validation commands, restricted-workspace behavior for diagnostic operations |

P02 previously retained mcp_server.py and mcp_stdio.py unchanged. P20 explicitly proposes the two narrow dispositions above, not a transport rewrite. `common/utilities.ts` selector amendment and `common/types.ts` initialization contract are scoped to new diagnostic participation; P23/P24 reconcile exact ledger entries. No new production files beyond approved reservations. Existing non-diagnostic MCP service tuple shrinks only to remove validator; its callers and scope stay unchanged. Embedded router receives the same service and policy provider from LSP; stdio constructs one service for its own engine. No singleton across processes. Storage remains P19-owned. All controller callbacks on owning loop; HTTP worker threads never mutate controller state. Use existing locks, no callback while holding engine lock. A shared per-engine validation admission budget covers LSP, MCP and prospective validation; P19 four workers is total, not four per adapter. Noninteractive callers can use at most three slots while LSP active; interactive reserved slot is not held by a waiting network request. Reject excess demand explicitly, never enqueue unbounded threads/jobs.

#### 4. Protocol boundary

Use standard LSP UTF-16 push diagnostics and `textDocument/codeAction` command-only offers; P20-A defines ranges, projection and currentness. A single custom namespace `frappe/diagnostics/` covers policy sync, status, plan/recheck/outcome and workspace run requests. Existing `frappe/configureEditor` becomes acknowledged request (same name, new closed contract, no old notification alias), `frappe/filesChanged` becomes sequenced acknowledged request (same name). Other existing methods remain unchanged. See exact request table in appendices. No server-side `workspace/applyEdit`, no alternate direct client diagnostic parser, no autonomous action application. MCP keeps `validate_frappe_file`, explicit schema and stable result envelope, no second validation endpoint. No backwards-compatible legacy result keys or diagnostic aliases.

All custom JSON records are closed: required fields present, unknown fields/type mismatch/duplicate keys invalid; optional fields omitted rather than null unless explicitly nullable. Integers are nonnegative safe JSON integers unless explicitly otherwise; exact large filesystem counters and digests use P19 encoding with decimal strings for values outside JS safe range, validated before decoding. Null never substitutes unknown branch or failure. Requests carry current session ID for LSP custom operations; standard protocol messages are connection-bound. Request IDs and references are opaque; reject stale or foreign refs, never use IDs as paths or authorization. Schema validation precedes acquisition; versioned neutral wire projection does not redefine P05 Evidence. All error strings fixed or sanitized; never serialize exception repr, secrets or protected paths. Runtime validation does not execute analyzed application code.

#### 5. Host capability position

The public VS Code 1.109 API and version-tagged extension-host code support a candidate single visible buffer edit using TextEditor.edit; the edit builder captures the version and transmits it to the editor. This is evidence for a candidate mechanism, not proof of all platform race guarantees. No equivalent expected-version parameter is exposed on public WorkspaceConfiguration.update or arbitrary WorkspaceEdit.replace. A createFile overwrite=false option is not proof of a stable authorized parent identity. P20-B selects strict gates and no unconditional fallback. All write/command capability flags start false until verified in the compatible test environment on the supported hosts. Explicitly unavailable providers continue their approved guidance-only disposition. P21 verifies runtime and action races; P22 host matrix, platform/native requirements and budgets. If a needed capability cannot be established, affected executable action is blocked pending owner-approved scope/architecture change, not silently reported complete. Current source inspection does not include installed host binaries or node_modules; no runtime tests performed.

#### 6. Technical requirements and limitations

Approve: UTF-16 LSP and code-point MCP projection; command-only actions with one explicit execution path; sequence/ack settings and watcher contracts; explicit standalone CLI context; narrow MCP transport/selector amendments; session-scoped cancellation and shared admission; bounded response/status behavior; conservative single-buffer capability candidate and withholding unproven config/create/multi-file operations; explicit manual Fix All command (not on-save code action). P21 must verify exact protocol integration and host capabilities, P22 limits/platform matrix, P23 reconcile all evidence schemas and file dispositions. G4 design gate only after P20 approval; no implementation authorization.

#### P20-A-diagnostic-publication-and-events — operative technical contract

#### 1. LSP initialization and coordinates

Select UTF-16 as the supported diagnostic wire encoding. In initialize, check `capabilities.general.positionEncodings` (omitted means standard UTF-16); advertise `positionEncoding: "utf-16"` when supported. Reject incompatible explicit lists for this server, do not silently select a different encoding or corrupt existing editor consumers. Verify pygls 3.0.0 capability negotiation and actual position conversion in P21; any required common server amendment needs P23 approval. Standard LSP ranges are zero-based line and UTF-16 code units, half-open. Internal P04 SourceSpan is code-point offset; SourceMap must convert both endpoints using exact captured source. No subtraction from raw parser line numbers, clamping or surrogate splitting. Related spans use their own captured source map and authorization, never the primary file's line map. Embedded JSON maps decoded JS to root first, then wire conversion. Invalid output is typed `invalid_rule_output`; cannot produce editable evidence. If mapping failure prevents a trustworthy finding, mark affected branch incomplete and no persistent record for that result. No new synthetic diagnostic ID.

Example: `a😀b\r\nç` — code-point span of b [2,3), LSP range {start:{line:0,character:3},end:{line:0,character:4}}; code-point range line 0 columns 2–3 for MCP. EOF insertion range may be empty. Invalid CRLF interior offset is rejected. Keep exact CRLF, BOM/encoding behavior per P04/P19; do not use normalized editor text to claim disk byte identity. Reject malformed source Unicode before conversion.

#### 2. Neutral result to wire mapping

`diagnostic_mapping.py::map_result(result, source_maps, publication_ref) -> MappedPublication` consumes accepted P19 result; no I/O except authorized captured map acquisition already in service, no detector. Reuse one projection for MCP where fields are neutral, never use LSP Diagnostic as neutral storage. Canonical wire types (JSON notation; `?` means omitted when absent):

```typescript
type Range = {start:{line:number,character:number},end:{line:number,character:number}};
type BranchRef = {rule_id:string,branch:string}; // exact catalogue values
type Span = {start:number,end:number}; // P04 root code-point offsets
type FindingData = {session:string, publication:string, finding:string,
  source_generation:number, document_instance:number|null, document_version:number|null,
  text_digest:string, evidence_refs: {branch:BranchRef,evidence_digest:string}[]};
```

`finding` and `publication` are unguessable server-session opaque references; not serialized FindingKey or trust token. P19 source generation and document instance/version correspond to exact accepted capture; null only for disk. evidence_refs include surviving branches only; no full raw evidence in Problems data. Maintain current authoritative neutral result indexed by publication/finding; P17 action ref limit 256 covers offers/plans, not publication finding refs. Reuse P19 current accepted neutral records; do not retain old results for action lookup. For closed files evicted from resident record store, data may be display-only; action request obtains current authoritative result through normal bounded validation, accepts only exact matching ref that remains valid, otherwise stale/unavailable and refresh. No rebuilding authoritative evidence from wire fields. P22 size/memory budgets must account for current published handles; if necessary withhold handles for bounded overflow, preserve findings and explicitly indicate actions unavailable. Never persist session refs. Client must treat even valid diagnostic data as untrusted hints; only server currentness authorizes.

| LSP field | Mapping |
|---|---|
| `range` | Finding.primary_span mapped by exact root SourceMap |
| `severity` | error=1, warning=2, info=3; unknown invalid output, not default warning |
| `code` | Canonical FR-* ID, no alias |
| `source` | `frappe-vscode` |
| `message` | P05 deterministic formatter after policy |
| `relatedInformation` | Authorized related location range + fixed related-location message; only if negotiated support |
| `data` | FindingData if client supports diagnostic data; otherwise no data-dependent action offers |
| `tags`, `codeDescription` | Omit unless later explicitly approved; no inferred unnecessary/deprecated tags |

`textDocument/publishDiagnostics` standard params `{uri, version?, diagnostics}`. File URI from canonical authorized path mapped to current open URI alias when present; one publication per canonical source, clear prior alias on transition. Version required for live document with known version; omit for disk, never synthesize version zero. Unknown live version permits proven diagnostics only after instance/currentness check, no executable action. No separate custom publication stream or pull diagnostics. LSP result status/coverage not encoded as fake diagnostics: session status notification below. Mandatory FR-SYS-001 and core advisory mapped same as normal; protected access/I/O outcome not configurable, not a FRAPPE_SECURITY_DENIED legacy finding. Redact inaccessible related locations and record partial where proof requires them.

#### 3. Publication lifecycle and client filtering

P19 gate is authoritative: current source/instance/version, scope/policy/observations, authorization and generation verified after worker returns on loop. Recheck mapping before publish; clear old publication/ref atomically with new result. Drop cancelled/superseded results, including stale clear attempts. Current failed/rejected/not_applicable clears prior findings and emits status, not clean success. Partial publishes only proven matches; no cache write. Disable ordinary diagnostics clears only affected ordinary findings; eligible syntax persists. Source delete/close/participation exclusion/trust change clears affected publication and invalidates handles; close then queue disk after reconciliation. Existing open-doc completion and tokens still work under their original eligibility. No asynchronous publication from worker callback.

Client `handleDiagnostics` middleware on existing language client applies only Frappe source results: reject entire nonempty publication if session mismatches or any mapped open-document version differs from current local doc, or disk publication targets open buffer; do not merge stale entries into current collection. Validate actual library's data propagation in P21; lack of preservation disables action lookup, not semantic diagnostics. Standard LSP version may be used by client library; do not assume it checks it. Empty standard clears cannot carry per-finding data; server ordering guarantees no stale clears dispatched after a newer accepted result, but a queued clear during local edits can temporarily clear before newer publication arrives. Treat as transient visibility, not proof of a clean source. P21 race tests must verify version behavior and that older results never replace later accepted findings. No second Problems collection. On disconnect library clears its collection; dispose status/UI and refs. Client state is no authority for engine currentness.

#### 4. Source event routing

Retain existing document preparation and shared engine buffer overlays. Change handler snapshots authoritative pygls document once; reject invalid/stale incremental edits via protocol handling, no ad hoc patching. `didOpen` allocates instance, captures exact text and indexes overlay before controller `on_document_ready`. `didChange` latest version coalesced, immediate supersession of pending diagnostic generation before asynchronous preparation. `didSave` reconcile disk bytes + buffer while keeping live identity; no implicit close. `didClose` retire instance, remove live contribution then disk revalidation only for eligible indexed file. On same URI reopen even same numeric version new instance. Changes affecting schema/symbols/hooks feed neutral ChangeBatch once to diagnostic and existing editor observers. Existing editor refresh for unrelated features remains, no full diagnostic refresh via `_refresh_editor_results` on every edit. Source readiness metadata-only partial open validation and later ready event follows P19.

Patch selector: add `file`/`plaintext` and `file`/`ini` (existing custom-language mappings can be plaintext); Python/JS/JSX/JSON selectors unchanged. Server detects only exact authorized app-root `patches.txt` according to P04/P11; generic text/INI no diagnostics and no new IntelliSense results. Do not globally assign language ID to all txt files. Include indexed patches in workspace cursor. Virtual/untitled/notebook URI may still serve unrelated editor features but no file diagnostic unless approved authorized file identity; pathless snippets only MCP explicit input. No arbitrary remote URI normalization to local paths. Test VS Code remote extension host `file` authority in P22; virtual unsupported not clean.

Watchers reuse `registerBenchFileWatcher` and existing ignored paths. Preserve patterns for apps and sites/apps.txt, apps.json, currentsite.txt, site apps.txt/site_config.json; include exact tracked app-root policy file, authorized schema/patch/hooks/assets, and registry inputs under approved roots. Never read sensitive site_config raw values into diagnostic wire. Rename = delete+create, canonical alias resolution in engine. Proposed bounded watcher coalescing: 250 ms debounce/1000 ms max delay as existing; maximum 512 distinct paths per pending batch, overflow sets `rescan` for affected authorized watch root; no discarded events or unbounded path array. One in-flight request per watcher session, later events coalesce; on failure or sequence gap request explicit root reconciliation using existing incremental index, not unconditional full rebuild. No duplicate standard didChangeWatchedFiles path for these events. File notifications are hints, not proof: server verifies roots and actual presence/digests; buffer overlay remains authoritative for open files. Unknown path outside roots rejected before reads. Index policy files safely according to P06, not arbitrary JSON execution.

```typescript
type FileBatch = {session:string, seq:number, changed:string[], deleted:string[], rescan:boolean};
type FileAck = {session:string, seq:number, status:"accepted"|"reconcile-required"|"rejected", change_seq:number|null, expected_seq?:number};
```

`frappe/filesChanged` request replaces notification. Arrays contain file URIs (not filesystem strings); normalize/canonicalize after authorization, reject duplicate/conflicting raw inputs except client's coalescing last state; rescan requires empty arrays and implies current authorized watcher roots only, not client-provided paths. Sequence begins 1 per session, increases by one per batch; duplicate accepted seq with identical digest returns same ack, different content rejected; gap returns reconcile-required with mandatory expected_seq (last accepted seq + 1), next rescan at exactly expected_seq restarts baseline; expected_seq forbidden for other states; retain last accepted sequence/digest/ack only, reject conflicting or older replays, new session if history unavailable. Ack after engine/index commit and invalidation routing, not after full validation. Root/trust changes retire session and restart with new watcher. No missed delivery guarantee: external modifications not delivered are P19 limitation, manual refresh/index reconcile authoritative. Progress/reconnect failure must not mark stale index ready.

#### 5. Workspace progress and commands

Use P19 single cursor, coalesced pending jobs and 4-slot shared admission. Explicit commands `frappe-vscode.validateWorkspace` and `frappe-vscode.cancelWorkspaceValidation`; no new MCP workspace tool. Request `frappe/diagnostics/startWorkspace` params `{session}` returns `{session,run_id,status:"running"|"blocked"}`; cancel request `frappe/diagnostics/cancelWorkspace` `{session,run_id}` returns `{session,run_id,accepted:boolean}`. Same scope as captured host, never caller-selected app path. Existing automatic workspace run on ready/relevant scope changes remains; explicit run supersedes previous workspace cursor, not open/changed work. Existing refresh/reindex commands use current lifecycle and publish actual progress, no bench command. Cancel only named current run; do not cancel independent requests. `$/cancelRequest` cancels request before accepted start; once acknowledged use run cancellation.

Notification `frappe/diagnostics/status`:

```typescript
type Status = {session:string,seq:number,
  run?:{id:string,state:"running"|"complete"|"partial"|"cancelled"|"superseded"|"failed",
        discovered:number, completed:number, cache_hits:number, partial:number,
        skipped:number, failed:number, cancelled:number, total_known:boolean},
  readiness:"initializing"|"metadata"|"source"|"failed",
  issue_counts: {reason:string,count:number}[],
  source_issue?: {uri?:string,status:string,reason:string,message:string}};
```

Run counters nonnegative, cache_hits subset of completed, completed is terminal processed count (including partial/failed/cancelled/skipped where counted); do not present a percentage until cursor enumeration total known. Pending jobs inferred only from actual run progress, not number of filesystem files. `blocked` start result reports reason through status; no invented complete run. Emit coalesced aggregate status at most four per second, always terminal; source_issue only for focused/current request or protected operational failure, URI omitted when protected. Do not send every file status for 100k files. Issue counts use P05 closed reasons; status partial not error-free. Client stores newest seq only for current session/run; use status bar and cancellable `window.withProgress` for explicit run, no 100k notifications. Reuse existing logs channel with sanitized summaries. P22 measures notification volume, queue and client collection memory.

#### CR22 — C30 confirmed insertion boundary

For the exact FR-SYS-001 branch/parser/error-kind pairs in P05 CR22, subject, primary and suppression are identical at a verified insertion boundary (including interior and EOF). Preserve equal endpoints through actual raw-host mapping, Unicode code points and UTF-16; reject synthetic/unmappable/split-escape/invalid boundaries rather than widening. No generic ordinary zero-width exception. Mandatory syntax remains review-only. Existing parser, coverage and coordinate proof rules remain mandatory.

#### P20-B-action-transport-and-host-capabilities — operative technical contract

#### 1. Verified surface and limitations

The supplied manifest targets VS Code ^1.109.0. Lockfile resolves languageclient 12.0.0 and @types/vscode 1.146.0; test at minimum and explicitly supported current host, not merely compilation against newer types. Review references (external, separate from repository source):

- [VS Code 1.109.0 API declaration](https://github.com/microsoft/vscode/blob/1.109.0/src/vscode-dts/vscode.d.ts): public editor edit, workspace edit, file-create options, configuration update, tasks, trust and document versions.
- [VS Code 1.109.0 extension-host editor](https://github.com/microsoft/vscode/blob/1.109.0/src/vs/workbench/api/common/extHostTextEditor.ts): TextEditorEdit captures document.version in constructor; finalizes immutable edit data; `_applyEdit` rejects overlap and forwards captured version to `$tryApplyEdits` (lines 48–70, 459–465, 586–632 in retrieved source). The receiving main-thread version check must still be verified on supported binary; retrieval of its relevant method was not completed in this design stage.
- [VS Code public API reference](https://code.visualstudio.com/api/references/vscode-api): `ProcessExecution(process,args,options)` avoids shell interaction; `WorkspaceEdit` creation options do not accept expected parent identity; configuration update does not take expected prior version. Public API availability is not equivalent to compare-and-swap.
- [LSP 3.17 WorkspaceEdit](https://github.com/microsoft/language-server-protocol/blob/gh-pages/_specifications/lsp/3.17/types/workspaceEdit.md): protocol supports versioned text document edits and client-declared failure handling; does not prove languageclient preserves enforcement through host conversion. No versioned workspace edit path selected here.

| Capability (P17 ActionCapabilities) | Candidate mechanism | Initial disposition |
|---|---|---|
| `preview`, `choose`, `navigation` | bounded diff view, QuickPick/input, authorized location | Verify on supported host; no write implication |
| `guarded_buffer_edit` | visible TextEditor.edit with synchronous final identity/substring checks and version transmission | Conditional, enable only after actual reject-on-version-race tests |
| `guarded_create` | WorkspaceEdit.createFile no-overwrite; no proven parent/target identity guarantee | False until exact exclusive and parent-bound mechanism verified; no path-based write alternative |
| `guarded_workspace_settings_update` | Workspace settings mutation requires expected raw-value guard | False until actual guard proven; not the repository buffer capability |
| `report_partial_application` | host receipt and current source recapture, per-target status | Verify; not promise atomic rollback |
| `confirmed_argv_dispatch` | ProcessExecution with verified executable/argv/cwd | Conditional; confirm structured process lifecycle and executable identity |

Public APIs do not establish guarded writes across multiple files as one transaction. P20 proposes only one visible existing buffer and no creation for initial executable diagnostic source-edit capability. Multi-file/resource plans remain fully specified in P17/P18 but unavailable until their all-target checks and application-time guarantees are established. Do not silently apply diagnostic subset, convert diagnostic edits to sequential edits, create a directory in diagnostic actions, use unguarded fs.writeFile, unconditional workspace.applyEdit, shell terminal or raw configuration update. Guidance is approved action disposition, not a fallback execution mechanism. This limitation may block original F061 and some policy/registration actions; do not mark them implemented unless verified or owner explicitly revises scope. No automatic saving, rewriting Git-tracked settings or running migrations. A disk target may be opened for user inspection; opening changes capture to live buffer and requires a fresh plan/confirmation; no rebasing old disk plan. Unsupported capability is returned before executable offer; no optimistic `true` flags from client/version strings.

#### 2. Action wire flow

`textDocument/codeAction` is the only standard offer path. Accept current authorized document URI, range in UTF-16 and context diagnostics. Require exact matching current FindingData with surviving evidence; `source`, code, range and message are not authority. Verify range intersects subject under LSP selection semantics; no diagnostic supplied means no ordinary quick-fix offer. Ignore foreign diagnostics and forged/stale handles; no whole bench scan. Filter `context.only` to `quickfix`; no source.fixAll family registered, advertised or offered (including descendants and on-save); source/source.fixAll-only requests return no Fix All offer. For valid `context.triggerKind=Automatic` may return bounded informational quickfix offers but no planning/application or confirmation; no actions execute automatically. Offer cap follows P17 (64 selected findings, 20 indexed options/provider, 256 refs/session). Order stable by finding and action ID. `CodeAction` title, kind `quickfix`, diagnostic reference and `isPreferred` only if P17 safety/uniqueness proof; `command` is `{title,command:"frappe-vscode.applyDiagnosticAction",arguments:[{session,offer_ref}]}`. Never include `edit`. Unavailable may be omitted or shown as disabled with fixed reason when negotiated; guidance has distinct ID, no hidden write. Standard `codeAction/resolve` not registered; resolution is exactly the explicit custom plan request below, because it requires developer selections and user-owned preview. No LSP executeCommand write handler. Action IDs remain 55 canonical P18 IDs, not host command IDs. Manual Fix All is explicit command `frappe-vscode.fixAllDiagnostics` for the active eligible document; no codeActionsOnSave contribution, no automatic provider invocation, same plan application gate. Client command palette or code action selection is a request to inspect current offer, never implicit authorization for reviewed changes. Even an externally invoked extension command cannot bypass interactive confirmation.

All requests on the trusted active LSP connection, session-bound, JSON closed; Python adapter validates and maps to P17 types. Responses contain status plus only fields permitted for state. `ActionReason` enum P17; no arbitrary exception messages. Reference tables live only within current session and invalidate on evidence, source, raw policy, relevant dependencies, capability, trust or scope change. Single-use application tickets, never persistent. Outstanding offer/plan count combined <=256; deterministic oldest unclaimed eviction, expired references stale (proposed lifetime 120 seconds idle; confirmation does not extend plan identity). P22 tune bounds. The client receives authoritative sanitized preview but cannot submit edited plan payload or choose paths/commands.

```typescript
type OfferRef = {session:string,offer_ref:string};
type ActionOfferView = {offer_ref:string,action_id:string,title:string,risk:string,
  state:"offered"|"needs-input"|"unavailable"|"stale"|"cancelled"|"failed",
  choices:ChoiceDescriptor[],reason?:string,preferred:boolean};
// ChoiceDescriptor = P17 ParameterField + options [{id,label}], truncated boolean;
// indexed handles opaque; STRUCTURED records exactly P18 schemas, no arbitrary JSON.
type Choice = {name:string,value:string|number|boolean|StructuredChoice};
type PlanRequest = OfferRef & {choices:Choice[]};
type PlanView = {plan_ref:string,digest:string,risk:string,action_ids:string[],payload:PayloadView,
  postconditions:PostconditionView[]};
type PlanResponse = {session:string,status:"planned"|"unavailable"|"stale"|"cancelled"|"failed",
  plan?:GuardedPlanView,reason?:string};
type ConfirmRequest = {session:string,plan_ref:string,digest:string,confirmed:boolean};
type TicketResponse = {session:string,status:"current"|"stale"|"cancelled"|"unavailable"|"failed",
  ticket?:string,reason?:string};
```

`PostconditionView` is `{kind:string,summary:string}` derived only from P17/P18 registered postcondition kinds, not callable or executable text. `ChoiceDescriptor` serializes exact P17 field properties (`name,kind,required,allowed_values,min_value,max_value,record_schema`) and options/truncated; nullable constraints when absent. StructuredChoice uses exact registered P18 `MissingValues`, `FixturePredicate`, `UnsafeMethods` and other explicitly declared literal choice variants, no additional keys. Require all required choices once, reject unknown names/invalid values and expired candidate handles. Send actual evidence refs to client only for diagnostic identity, not authorizing choices; plan computes proof from server.

| Method | Params | Result / behavior |
|---|---|---|
| `frappe/diagnostics/getOffer` | OfferRef | `{session,offer:ActionOfferView}` or `{session,status:"stale" or "unavailable",reason}`; verify current finding before returning descriptors |
| `frappe/diagnostics/planAction` | PlanRequest | PlanResponse; P17 planner revalidates current evidence and candidate closure |
| `frappe/diagnostics/planFixAll` | `{session,uri,document_instance,document_version,text_digest}` | PlanResponse; current authoritative eligible document, 100-finding P17 cap, no user edit spans |
| `frappe/diagnostics/recheckAction` | ConfirmRequest | TicketResponse; selected exact digest, current proof and host caps; false confirmation cancels |
| `frappe/diagnostics/actionOutcome` | ApplicationReceipt or sealed-purpose ScaffoldApplicationReceipt | `{session,accepted:boolean}`; consume ticket, schedule actual refresh, not proof of mutation |
| `frappe/diagnostics/planPatchInsertion` | `{session,app,module,phase,allow_plain_conversion}` | Server-owned scoped scaffold plan reference from pure P11 insertion planner; validate module/owner/phase, source and parent revision, no arbitrary paths or fabricated diagnostic finding |

Independent scaffolding adapter uses the exact app name from the bounded `frappe/get_data` page contract introduced by SIDX-01, resolves it to a unique authorized app in the current captured catalogue (no path accepted), exact dotted module validated by P11, phase `pre` or `post` mapped to the P11 section identities, and explicit boolean `allow_plain_conversion` (true only for reviewed plain-to-sectioned conversion). Return typed independent ScaffoldPlanView (exact C12 outer purpose and CR22 ordered payload), not ActionPlan with fabricated finding. Existing scaffold UI still owns explicit creation and its independent permissions; new registration uses same version/identity guard rather than old append parser. If supported host application unavailable, show insertion preview and do not silently write old parser output. Test the actual existing patch command workflow, including the guard-unavailable rejection.

##### PayloadView (tagged closed union)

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

SourceEditView is the source-edit variant. Identity values are decimal strings to preserve platform integer precision; absent identity explicit null denies identity-sensitive operations. Path URI from authorized engine targets only, related locations authorized; no raw parent path from choices. Span code points and UTF-16 range both generated from same captured text, client recomputes/rejects mismatch, not editable. Server full ActionPlan stays authoritative; payload view contains only bounded required preview/operation values. `PolicyTargetView` tagged `workspace-global`, `workspace-app` + app, `workspace-site-app` + site/app, `repository-app` + app/authorized URI; `PolicyOperationView` exact P17-B/P18-E registered operation tagged `suppress`, `disable`, `severity`, `reset` with only relevant fields (canonical rule, path pattern, reason or severity as appropriate); `PolicyEffectView` `{scope:string,rule_id:string,before:{enabled:boolean,severity:string,suppressed:boolean},after:{enabled:boolean,severity:string,suppressed:boolean},affected_candidates:number|null}`. No generic settings key/raw JSON write. If effects vary per file, present bounded verified representative effects and explicit unknown aggregate; never claim entire app changed identically. P18 operation names and partial-remediation postcondition remain authoritative; P23 verifies exact schema reconciliation.

#### 3. Client application algorithm

1. Active session command receives only offer or explicit active-document Fix All, verify workspace trust, file scheme and session. Get current offer; prompt choices with bounded UI (cancel => no request to mutate). For guidance, display explanation and authorized navigation; no ticket required. Plan request validates current proof via P19 prospective overlay; show exact bounded diff/targets and risks. Preview text not saved to disk; use existing editor readonly preview/virtual document only if tested, otherwise display bounded textual diff, no fabricated file. No application if preview capability absent for reviewed risk.
2. Require explicit modal confirmation of plan digest for reviewed/resource/policy/command. SAFE_LOCAL uses explicit action selection; if selection initiated externally or origin cannot be verified, show confirmation also. Fix All explicit command requires preview and confirmation. No confirmation from JSON argument alone. Call recheck with exact digest, consume one-use ticket; TTL proposed 10 seconds from issue, reject replay; server marks ticket in-flight once, never returns different plan. Recheck does not execute or hold engine lock across UI/network. User selection and digest bind confirmation; stale requires fresh action, not auto replan.
3. Immediately before host call verify local session/trust, current document object/instance mapped to server source, exact version/text digest, expected substrings and range, writable target and current authorization. Any awaited preview/open/hash/recheck work completed before final synchronous check. Do not await between final version check and invoking `TextEditor.edit`; callback synchronously verifies same version/identity, expected text and builds replacements, no side effects if invalid (abort before edit invocation, throw on callback mismatch). Hash uses P19 domain-separated SHA-256 exact UTF-8 text; no async hash after final gate. TextEditor.edit must capture same version used for validation and reject when main model changes before apply. Actual version rejection and no partial source edits require P21 host tests; keep flag false absent proof. Keep edit one undo unit, no auto save, no implicit closed-file write. Unobserved external dependency change is P19 stated limit; no guarantee of global atomic workspace transaction.
4. Diagnostic resource plans: require proven authorized parent binding + target absence and atomic exclusive creation with correct UTF-8 contents; reject symlink, parent replacement, existing target even identical content, unknown file identity. Public `createFile` overwrite false/ignoreIfExists false is candidate non-overwrite only, not sufficient proof for P17; guarded_create false until verified. Do not emulate with check-then-write or cleanup deletion. Multi-file plan unavailable unless all targets enforce required guard at application, and actual per-target outcomes observable. If partial outcome despite supported mechanism, do not rollback blindly, report affected targets and refresh. This is a release verification gate, not claim that all 55 actions can execute.
5. Settings plans: repository strict JSON edits follow single-buffer guard where possible; opening disk file requires fresh plan. Repository policy activates only after normal save/reconciliation (P06), so report buffer applied pending save, not effective policy changed. Workspace update API lacks expected raw revision; no executable policy mutation through it until equivalent guarded host mechanism proven. Do not write JSONC settings via guessed path; explicit actual setting scope and raw value from `inspect`, guard and readback required. Open authorized config/guidance remain available; invalid policy cannot be patched by guessing. P21 verifies guard or blocks affected actions.
6. Receipt after host settles; never claim success at plan time. Compare expected post-edit text against actual captured buffer and report actual host result. No forced save. If host error after dispatch, unknown/partial outcome until fresh reconciliation. Cancellation before dispatch => cancelled; after dispatch wait for outcome, don't claim undo. Ticket single-use and receipt idempotent; if connection lost no retry of edit, new session refresh reads actual state.

```typescript
type ApplicationReceipt = {session:string,ticket:string,plan_ref:string,digest:string,
 status:"applied"|"not-applied"|"partial"|"unknown"|"cancelled"|"failed",
 targets:{uri:string,state:"applied"|"not-applied"|"unknown",document_version?:number,text_digest?:string}[],
 command?:{state:"not-started"|"started"|"exited"|"unknown",exit_code?:number}};
```

Receipt is client observation, not new evidence; adapter verifies exact known target set, current actual engine source and policy via ordinary events. Missing/unknown actual state triggers authorized recapture. Do not cache candidate results. Ticket expiration after dispatch does not erase need for actual result; accept first matching receipt while retained, duplicate exact receipt ack only; expired/unrecognized receipt triggers safe normal refresh, not write or replay. P18 partial remediation preview explicitly lists residual evidence; post-edit validation compares real result, not asserted clean state. P19 dependent scheduling targeted.

#### 4. Install-app command

Only P17/P18 `frappe.fix.install-app` uses command payload. Verify actual configured/resolved bench executable and process environment on host, bench cwd, known selected site, indexed application and proven not-installed membership; no use of arbitrary args/source strings. Require trusted workspace and explicit user confirmation displaying exact argv and cwd, independent of MCP allowBenchExecution flag (that flag governs unrelated MCP bench tools, never grants diagnostic execution). Recheck membership/bench identity immediately before dispatch; if installed or unknown, stale/unavailable. Candidate `vscode.ProcessExecution(executable,["--site",site,"install-app",app],{cwd:benchRoot})` via task API, no shell. Use private session-owned task definition (type `frappe-diagnostic-install`, opaque ticket, not app path) and track exact returned TaskExecution and process-end event. No fallback to existing terminal shell integration/sendText, no arbitrary command intent. Executable resolution must be verified path within intended execution environment; no guessed system shell, path substitution or cross-host invocation. P21 verify actual args, quoting, exit signal, duplicate dispatch and process event ordering on supported host; if task API cannot report actual process outcome or executable identity, command capability false. A zero exit code means process success, not proven installation; refresh verified membership/index, report final known state. Nonzero/unknown exit may have changed site, refresh anyway; never automatically retry or uninstall. Existing bench commands and MCP allowlisted test/build tools remain unchanged.


#### Independent patch scaffold and dispatch lifetime

Independent scaffolding uses the existing command UI, shared P11 insertion algorithm and an explicit scaffold-purpose plan reference (not a diagnostic finding/action ID). Seal source/parent revision, app/module/phase, absent target proof, exact resource/registration edits and digest in the same session-owned plan table. Require preview and confirmation, recheck all guards before issuing a one-use application ticket, then the same ApplicationReceipt lifecycle. Required unverified creation or registration capability blocks the executable operation and leaves the existing functional requirement unresolved; no separate TS insertion parser or unguarded write. Exact scaffold wire union is C12 with CR22 independent-only extension below; actual host tests remain unexecuted.

Use monotonic idle expiry of 120 seconds only before dispatch; offers/plans expire or are deterministically evicted only when unclaimed, under the combined 256-ref cap. Atomically consume one ticket at dispatch, pin its ownership until terminal receipt or explicit unknown on session close/disconnect; never evict active dispatched ownership to admit work. Reject capacity exhaustion if all entries active. First matching receipt transitions terminal; identical duplicate is idempotent, different receipt cannot overwrite. No automatic retry after unknown; reconcile actual authorized state. No session or ticket survives restart.


#### C12 — Independent scaffold plan wire and guard refinement (authorized scope)

The existing `frappe/diagnostics/planPatchInsertion` request remains closed: `{session,app,module,phase,allow_plain_conversion}`; no path, arbitrary stub, edit or executable text accepted. The selected app and dotted module must resolve to the existing independent command's uniquely indexed authorized writable app package and supported patch location; diagnostic custom-app restriction does not widen or narrow the independent command. Capture current patches.txt (or verified absent file), exact target and parent identities, and selected phase. A missing target parent is NOT equivalent to a verified existing parent; only ordered independently planned C31 parent creation may satisfy the independent operation. Return the existing PlanResponse status envelope, with `plan` on `planned` only, using the following discriminated plan view:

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

The existing PlanResponse `plan` is GuardedPlanView; planAction/planFixAll return only DiagnosticPlanView; planPatchInsertion only ScaffoldPlanView. Scaffold has no action_ids or finding reference. No new diagnostic/action identity. Authoritative server table stores purpose, captured context/dependencies, exact source/absence/parent revisions, all proposed existing-file replacements and exclusive file creations, phase and exact execution keys before/after, user choices and postconditions. Seal purpose plus these values under the plan digest. Reject unauthorized app, invalid module, ambiguous phase, unproven absence, duplicate conflicting execution identity, unsupported grammar, incomplete prospective closure and unverified required host capability. Existing module: authorized navigation/guidance only, no overwrite. C31 independent registration uses the saved guarded disk update or explicitly selected guarded buffer mode; no implicit save. Existing exact registration: do not insert duplicate; if missing module is being created, prove its intended association with the existing registration and use the verified resource plan only. No independent duplicate parser.

Use the existing ConfirmRequest, recheckAction and TicketResponse unchanged. For actionOutcome use the exact existing ApplicationReceipt for diagnostic-action and ScaffoldApplicationReceipt for independent-patch-scaffold; select by sealed server-held plan purpose, never a caller-selected tag. Resolve only from server-held plan_ref; check the purpose and original request endpoint, not a caller-supplied plan payload. Modal preview and confirmation mandatory, including every creation and registration edit; one-use ticket, exact parent/source versions, no check-then-write, no auto-save or auto-run. Reserve all overlapping targets through terminal receipt, reject stale/replayed ticket and unknown ownership. Receipt reports only sealed targets and independent operation results, partial/unknown explicitly, then normal authorized reconciliation; never retry or roll back automatically; narrowly preconfirmed C31 conditional compensation only. A missing parent, directory initialization, or multiple unverified operations cannot be bypassed with old fs.ensureDir/fs.writeFile. Keep existing UI choices, sanitizePatchName, buildPatchStub and unrelated commands; do not alter non-patch scaffolds. Independent directory creation/initialization is specified in CR22 C31 below; remains a real-host verification gate, not an implemented or dropped requirement. Verify P11-T45/T46, P20-T32/T38/T79 and preserved dxFeatures scaffold tests; actual host gates remain outstanding.

#### CR22 — C31 integrated C12 wire binding

The recovered CR08/CR17 exact P20-B SHA-256 is `87376c2b35ca8c95e60f389a165a5a3d4ef8627864a1b3d0a50d40b84ab7768e`. Keep `DiagnosticPlanView` and `ApplicationReceipt` unchanged. In the purpose-specific `ScaffoldPlanView`, use the following closed independent payload; `kind` is the existing source-edit discriminator, never a new generic payload variant. No `existing`, `creates`, `action_ids`, finding or ordinary action ID in the independent plan. No alternate old file-only scaffold decoder. The outer `purpose`, `plan_ref`, `digest`, `risk`, `postconditions`, `patch` and PlanResponse session/status fields are exactly C12. Retain existing BufferTarget/DiskTarget wire shape and stable identity domain. All operation fields below are required unless explicitly optional; operation IDs integers, not user choices.

```typescript
// Identity and operation types are the closed records specified in C31 below.
type ScaffoldPayloadView = {kind:"source-edit",operations:ScaffoldOperation[]};
type ScaffoldOperation = CreateDirectory | CreateFile | UpdateRegistration;
type ScaffoldOperationResult = {operation_id:number,
 state:"applied"|"not-applied"|"unknown", identity?:Identity,
 byte_digest?:string, cleanup:"not-attempted"|"removed"|"retained"|"unknown"};
type ScaffoldApplicationReceipt = Omit<ApplicationReceipt,"command"> & {
 operation_results:ScaffoldOperationResult[],
 registration_state:"not-required"|"not-applied"|"pending-save"|"saved"|"unknown"};
```

Server decodes by the authoritative table's purpose after matching session/ticket/ref/digest; no caller-selected receipt purpose, no command field for scaffold, no directory URI in `targets`, no scaffold-only fields on diagnostic receipt. File-target observations and per-operation observations are correlated as in C31. An absent registration update is not-required only on proven already-registered no-insert case. A created patches.txt is a create-file operation at final registration step; successful creation does not itself prove saved execution identity until authorized readback. `guarded-scaffold` is not a generic action or capability. Capabilities exact names below; false until P21 actual supported-host tests. C12 planPatchInsertion input, preview, confirm, recheck, one-use ticket, target reservation, expiry/dispatch and idempotent outcome handling unchanged. Explicit ordered C31 independent operation is not a multi-resource diagnostic transaction.


#### 2. C31 — independent scaffold scope and preservation

The existing `newPatchCommand` (source lines 34–120) chooses indexed app, version folder, sanitized patch filename and pre/post phase, derives `<app.Path>/<app.Name>/patches/<version>/<patch>.py` and app-package `patches.txt`. Existing patch opens read-only-to-command (no creation or registration changes); otherwise creates missing `patches`, version directory, empty initializers for both packages, generated stub from `buildPatchStub`, then shared registration. Existing source uses `ensureDir`, check-then-write and direct writeFile; none is a proof of exclusive parent-bound application. Keep app/version/name/phase UI and documented independent permissions, preserve sanitizer and exact existing independent stub content, open existing authorized patch without mutation; do not impose diagnostic custom-only eligibility on independent workflow (existing protected/write/trust and approved app permissions still enforced). Actual selected app package itself must already be uniquely indexed and authorized; never create an app/package root or guess layout. Validate sanitized name and version as legal P11 module segments; do not preserve invalid Python names or old parser behavior. Never execute patch/migrate. Unrelated API/job and fixture snippet commands unchanged. Missing directory and initializer creation remains a REQUIRED independent workflow, not removed; unavailable real guard is release blocker, not permission to drop it or use old unguarded write.

##### Separation of purposes

| Purpose | Resource authority | Registration effect |
|---|---|---|
| Diagnostic `frappe.fix.scaffold-patch` | Exact absent registered module under existing verified authorized custom app package, existing parent package, guarded_create; no directory/init creation | Preserve original entry bytes and execution identity; no registration edit |
| Diagnostic `frappe.fix.register-patch` | Existing authorized patch, shared P11 insertion; existing guarded text edit or exclusive new patches.txt under existing parent | Explicit phase and exact existing identities; no directory/init creation |
| Existing independent `frappe-vscode.newPatch` | Explicit selection, existing indexed app package, finite missing descendants only, new ordered C31 operations | Shared P11 plan, registration last, no duplicate or unintended identity/phase change |

No new provider/action ID, new diagnostic branch, new arbitrary command endpoint, general directory resource API, or widened diagnostic `SourceEditPlan.creates`. C31 extends ONLY C12 independent scaffold purpose. Ordinary P17 no resource rename/delete/overwrite unchanged; cleanup exception below is confined to owned newly created independent resources. C12 confirmed digest/ticket and receipt unchanged for existing parent-only workflow; new directory plan is not a second write path. Pure `planPatchInsertion` remains the P20 existing method with exactly `{session,app,module,phase,allow_plain_conversion}`. Resolve module strictly to selected app.patches.version.patch, not arbitrary path. Existing pure insertion implementation P11 remains sole parser. Parent-only cases use same new plan resource list with no directory operations; no alternate fallback decoder. If existing patch authorized and present, show/open, no plan; if absent and one valid matching existing registration is verified (exact execution key, selected phase and no conflicting duplicate, including preserved suffix), preview existing identity explicitly and create only missing module/package resources without appending a second entry. P11 insertion itself still rejects duplicate registration; independent already-registered no-insert disposition is not a second parser. Ambiguous repeated module, inline execution, phase mismatch, invalid/unknown grammar or absent proof => no executable independent plan. For missing patches.txt, shared P11 generates both sections; for sectionless pre append, post only explicitly reviewed conversion, exact original execution keys, BOM/newlines/comments preserved. Existing patch file is never overwritten. Verify registration target and full plan before any writes; no creating a stub first and discovering malformed registration after.

#### 3. Exact independent resource plan extension

Neutral types in existing P17 edits.py and planner.py; wire views in existing P20 adapter. This is design notation, not implementation. Immutable closed nested record `ScaffoldOperations` within the existing C12 purpose-specific plan, replacing its independent file-only target list at integration; ordinary SourceEditPlan untouched. The verified CR17 C12 outer view has purpose independent-patch-scaffold, plan_ref, digest, risk RESOURCE_EDIT, payload, postconditions and patch; action_ids is absent, not an empty array. Use existing session envelope, recheck/receipt and bounded preview. `operations` is an ordered tuple of the following tagged records (only keys listed); operation IDs are plan-local consecutive integers starting at 1, no arbitrary client input. URI canonical authorized source target derived from captured catalogue; no untrusted path. `Identity` = non-null host-proven `{device:string,inode:string}` or actual supported equivalent stable platform identity encoded as the same verified canonical identity domain, not a fabricated inode; if host cannot prove this exact identity representation then capability false until explicit integration design approval. Parent ref is a closed union:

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

BufferTarget/DiskTarget are exact existing P20 records and expected old substrings/replacements, not new shapes. `application_mode` must match target kind, fixed at preview (no mode switch on race). `contents` exact intended UTF-8 text; initializers empty, stub exact `buildPatchStub` with selected module and approved current UI; new patches.txt exact shared P11 planned contents. Each operation URI derived solely from authorized package + selected valid module segments; file creation role inferred from exact path set (not choice field). `absence_digest` binds typed observation of **actual verified absence** to authorized ancestor/root identity, exact relative segments, capture generation and relevant P19 negative dependencies. For a not-yet-created parent, it binds verified absent ancestor branch plus planned earlier parent operation ID (not a claim a nonexistent child was individually statted); runtime after parent creation must verify target absence exclusively on bound new parent. No null identity, no string path as substitute, no arbitrary parent references; created parent references only prior successful directory op with immediate host-recorded actual stable identity, exact direct child relation and same authorized root. Parent URI must derive exactly from target's dirname. Existing ancestor chain non-symlink/non-reparse, authorized and writable; every ancestor checked and bound by application-time mechanism, not merely a preflight realpath. A moved/detached parent (even same open handle moved outside root), substituted ancestor, symlink/junction/reparse or unverifiable containment denies operation. No unmanaged recursive ensureDir. Resource operations finite: zero to two `patches` / `patches/<version>` directories, zero to two __init__.py files, one patch file, zero or one registration creation or update. Maximum six operations and four file targets (within P17 max eight files, 2 MiB, 256 replacements and existing lower limits); no additional trees. Validate exact allowed paths, no duplicate canonical path or file/directory alias, no root-target equality, no child before parent, no existing-target create, no unindexed absent-as-missing proof. Operation IDs and parent refs digested, not arbitrary host-supplied plans. Empty operations not a mutating plan.

Order: (1) absent patches directory, (2) absent version directory, (3) missing patches/__init__.py, (4) missing version/__init__.py, (5) absent patch file, (6) missing patches.txt create OR exact existing registration update, omitting only already verified present no-op targets. Existing directories and initializers are captured and reused unchanged; missing initializer still created even when directory exists. Existing initializer must be authorized ordinary file; no truncation. Every op dependencies and expected contents/revision included in immutable plan digest. Existing registration update last; no mutation of existing registration when any prerequisite failed. Plan preview lists every created directory/file, unchanged reused path, complete registration diff/phase and exact selected execution identity, risk of incomplete scaffold and expected save behavior. Preview no writes. User confirms digest plus explicit sequential independent resource operation semantics; not an atomic multi-file diagnostic edit. Same C12 recheck and one-use ticket, no new request that accepts client paths or operations. Recheck all targets, trusted current host, active scope, actual write authorization, absence and dependency/capability generation before ticket, and again at each dispatch. Ticket consumed once when operation sequence starts within P20 TTL; no replay/new plan on timeout, no parallel or hidden retry. Scope/trust change stops remaining operations. No diagnostic plan gains sequential execution permission.

#### 4. Actual host capability gates, not claimed implementations

| Capability | Required real guarantee | State until installed-host proof |
|---|---|---|
| existing `guarded_create` | Atomic exclusive file creation bound to actual authorized parent identity, exact UTF-8 bytes, no existing target even identical; detect partial/unknown write | false |
| new `guarded_directory_create` (independent only) | Exclusive single directory creation under verified parent; prove created directory identity and retained containment; fail on existing dir, symlink/junction/ancestor replacement; no recursive ensureDir | false |
| existing `guarded_buffer_edit` | P20 version/identity/substring checked edit; pending user save | false until tested |
| new `guarded_scaffold_disk_update` (independent only) | Existing registration's exact raw revision and identity compare-and-apply at mutation, preserving expected bytes/encoding/newline and unrelated bytes; no check-then-write, unconditional replacement or stale buffer overwrite | false |
| existing `report_partial_application` | Per-op known/unknown actual receipts, recapture and reconcile including directories | false until tested |
| new `guarded_scaffold_cleanup` (independent only, optional) | Conditional identity/unchanged-content bound unlink or nonrecursive empty-directory removal of exclusively owned resources, under still-bound authorized parent | false |

Capability names are explicit proposed design decisions authorized by C31, scoped to actual verified host/environment, not claims that VS Code/fs-extra provides them. No general guarded overwrite API exposed. Directory/file guards must enforce exclusion and containment at application, not check-then-create; a held parent handle alone is not proof of retained authorized ancestry. Public WorkspaceEdit.createFile no-overwrite does not provide parent identity; `fs.ensureDir`/`mkdir recursive`/`writeFile` and preflight-only lstat/realpath cannot satisfy this. Guarded disk update capability is necessary to preserve existing independent direct saved-registration behavior when truly supported; otherwise offer explicit current buffer plan with user save (new preview/confirmation, not fallback mid-plan), or unavailable. No claim of actual CAS mechanism. Existing disk open/dirty/reopen ABA, external changes and conflicting buffer always deny disk mode; buffer mode captures actual authoritative editor and preserves pending unsaved user content. Buffer update success is `applied` to buffer pending save; no 'updated patches.txt' or effective registration until normal saved watcher/readback confirms exact intended registration; no automatic saving. New registration file created exclusively with full correct contents, no preexisting disk/unsaved buffer. Any required guard false or cannot be enforced => unavailable before any mutation, display honest guidance and release blocker. Cleanup capability optional because leaving verified partial resources is safer than unsafe rollback; preview explicitly discloses cleanup availability. Preview and confirmation mandatory. No path-based fallback or shell; local/remote filesystem authority must match captured host; actual host tests must cover each capability separately on supported OS/filesystem/extension host. No new dependency/native host library or file authorized here; if implementation needs one, record C18 change and seek approval, not silently add.

#### 5. Ordered execution, receipt, partial results and cleanup

Before each create verify actual root/ancestor/parent guard, current absence, exact planned identity and earlier completed op; record actual identity immediately from exclusive operation, compare exact resulting bytes or empty new directory, revalidate containment; no adoption of directory/file created by another writer (even if content same). If op reports error after dispatch, state unknown until actual authorized recapture, and do not execute later operations unless this operation's exact successful ownership and result are verified as part of same current application. For this bounded design stop on any failed, ambiguous, cancelled-after-start, capability or dependency change; never resume automatically. Creation of file with partial bytes is not a successful creation postcondition. Existing registration update must satisfy exact version/raw guard and intended resulting text; apply only after all preceding resources proven. External interleaving is possible across operations; no multi-resource atomicity claim. No implicit lock across UI/network or global workspace transaction. On pre-dispatch cancel all not-applied, no write. After dispatch cancel stops future ops, wait for actual result; disconnect unknown, no retry or replay; authoritative normal recapture after reconnection.

Use existing C12 tagged application receipt with same outer status vocabulary (applied/not-applied/partial/unknown/cancelled/failed), session/ticket/plan_ref/digest. Add independent-only `operation_results` exact ordered list matching all planned IDs (including unstarted) and `registration_state`. Each result `{operation_id, state:'applied'|'not-applied'|'unknown', identity?:Identity, byte_digest?:string, cleanup:'not-attempted'|'removed'|'retained'|'unknown'}`. Identity mandatory for a proven created directory/file applied result; byte_digest mandatory for proven created file applied, absent for directories; optional captured identity/digest for unknown only when actually observed and authorized, never used to assert ownership. For existing update use existing target receipt version/digest, no creation identity claimed; cleanup always not-attempted. `registration_state` exact `not-required` (verified existing single registration preserved), `not-applied`, `pending-save` (buffer applied, disk not yet confirmed), `saved` (actual authorized disk and execution identity confirmed), `unknown`. Existing receipt.targets remains actual authorized target observations for all planned file targets using P20 existing shape; directory status only in independent operation_results, no synthetic document revision. Common outer applied iff all requested operations achieved, including buffer result explicitly pending-save; independent workflow is not reported fully saved unless registration_state saved or not-required. Outer unknown if any target unknown and no known applied operations; partial if some effects retained and other requested results not achieved or unknown; not-applied when none changed and no uncertainty (cancelled for explicit before-dispatch cancel; failed for observed pre-dispatch error). If cleanup removed all owned created resources and no registration update happened, final state not-applied (or failed if explicit observed error), with historical per-op result + cleanup removed, no claim atomic rollback. If registration was applied/unknown or pending save, preserve all dependent package resources; no auto-delete. Never change ordinary diagnostic receipt or ActionReason enum. Reason mapping: unauthorized-target for denied root, read-only-target for trust/write inability, invalid-choice for invalid module/phase, ambiguous-target for duplicate/conflicting identity, unknown-proof for unknown absence/identity, stale-source/stale-dependency/stale-context for proven changes, unsupported-capability for unavailable guard, budget-exceeded, failed-postcondition or internal-failure as existing P17; no raw OS errors or denied paths. Receipts are observations only, server checks exact plan IDs and accepted target set, idempotent ack only, never authorizing writes; actual recapture authoritative.

Cleanup is a narrow independent-plan compensation, NOT generic diagnostic deletion or rollback. User reviews proposed possible cleanup during original confirmation; no cleanup when not explicitly authorized by that preview, guard false, disconnected/unobservable outcome, changed root/parent/trust, registered/possibly registered patch, unknown pending editor content/references or unknown external effects. Allow only resources exclusively created by this exact in-flight plan with recorded creation identity and exact unchanged content/identity since creation (including relevant metadata/current editor state and no external ownership/usage claim; if cannot prove unchanged and unreferenced, retain). After a proven failure before registration mutation, guarded cleanup may remove only these files in reverse creation order if unchanged, then owned directories in reverse creation order only if provably empty and unchanged except known plan operations. Nonrecursive conditional removal bound to same parent/root, not a path-based delete or check-then-rmdir; no removal of existing/reused dirs or initializer, user-edited files, external new children, partial bytes of uncertain ownership, registration text or other files. No cleanup of an operation whose exclusive ownership/result is unknown. If cleanup itself fails/unknown, stop cleanup of dependent ancestors, record retained/unknown and reconcile; no forced deletion, recursive rollback, restoration of old registration, overwrite, undo of user buffer or retry. Preserve retained resources and report exact authorized paths/status and what remains to review; fresh explicit plan for later work, not an auto retry. Unavailable guard means no destructive fallback. P20 normal events re-read actual disk/buffer; only saved registration validated as saved. Open new patch after verified file creation only with truthful status (partial remains partial); existing patch remains open-only behavior.

#### 6. C12/C14/C18/C20 integration amendments

C12: retain existing independent purpose, exact common reference/digest/ticket and outcome lifecycle from CR08. Extend its independent payload and receipt only as above; CR08 and CR17 exact P20-B bytes verified. Preserve original purpose tag, extend the independent payload and receipt only; no replacement by older P20-B. Diagnostic existing-parent-only scaffold still exact provider. C14: prospective directory/file absence, parent identities, guard capabilities, registration raw revision and accepted save state captured as dependencies; never persist plans/tickets/partial/unknown/candidate outcomes. Existing committed SQLite epoch/revision and cache byte/sequence/prune transaction guards unchanged; actual created/deleted resources produce ordinary targeted path/negative-dependency invalidation, not direct cache mutation or invented index revision. Raw editor version/save and host identity checks not solved by SQLite lock. C20: prospective pure overlay contains all planned new files plus existing registration candidate and planned directory/package relationships, no real creates or filesystem reads from hypothetical paths. Directory operation does not imply parseable module; prove actual planned initializers, stub callable and exact registration identity/phase, no unexpected new finding or incomplete coverage; complete affected consumer census under P19 CR08 contribution witness/census rules and actual negative prefix/package/module, registration and hook consumers. Existing no-op registration still validate negative module observers; pending-save buffer prospective result not actual saved index. No optimistic cache writes, publication or global mutation; incomplete affected closure denies plan. No one-file/local proof shortcut. C18: narrow implementation ownership remains existing paths listed in P23-AX, no new production or test file reservation; new host capability mechanism feasibility is pending, requiring explicit authorization if more paths/dependencies necessary. Preserve original scaffold UI and nonpatch commands, remove duplicate TS insertion parser only at coordinated cutover with guarded host verified; no old parser/writes fallback. Original source and upstream fixtures remain untouched.

#### P20-C-settings-mcp-and-lifecycle — operative technical contract

#### 1. Trusted settings synchronization

`diagnostics/settings.ts::readDiagnosticSettings(config)` implements P06: read the five effective window values without coercion. Use `inspect()` to preserve raw destination values for policy preview and guard, not for independent rule resolution. Only Python resolves rules/branches and inheritance. package.json contributes exactly `frappe-vscode.diagnostics.enabled` (true), `.rules` ({}), `.suppressions` ([]), `.apps` ({}), `.sites` ({}), all window scope. Schema enumerates exactly 85 configurable IDs (no FR-SYS-001); nested ScopePolicy, rule override and suppression schema from P06-C; reject additional fields, unknown rule IDs, invalid enums, null, bool-as-int. P06 bounds 2 MiB host payload, 256 KiB repository policy, 512 suppression records/layer, 128 paths and 85 IDs/record, exact reason/path limits unchanged. Schema/defaults generated or statically checked from canonical declarations during packaging (P22); no independent TS runtime rule catalogue. No new settings for worker count, hidden compatibility flags or Semgrep runtime.

Extend `IInitOptions.editorContext` to one exact trusted `EditorContextPayload` (below). `initialize` validates full policy before first diagnostic request. Generate a nonrepeating server session ID on engine/controller startup; use existing `frappe/parser_initialized` event with additional `diagnosticSession` and `settingsRevision` fields for initial sync; existing app/tree fields retained. No diagnostic action until session ready and current settings ack. Initialization invalid policy not silently replaced with defaults; retain invalid-state snapshot, emit sanitized status and mandatory syntax where otherwise eligible. Existing unrelated editor settings remain available. Trust flag is host assertion, not sufficient alone: all engine root/path authorization remains mandatory. Restricted mode must not run diagnostic edits or install intents; if server started before trust granted, invalidate on transition and reinitialize scope before accepting actions. No MCP caller can supply this host context.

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

`RuleOverrides`, `SuppressionRecord`, `AppPolicies`, `SitePolicies` exactly P06-C, not arbitrary dictionaries. Host receives invalid raw config values as unknown at validation boundary and serializes unchanged (subject to JSON/size limits); nominal TypeScript type describes valid wire payload only. `ActionCapabilities` exact P17 fields, initially false for unverified writes, server intersects advertised flags with trusted adapter and verified capability matrix. Wire `scope` is exactly `site`, `bench` or `unknown`: site selection is known (membership may remain incomplete), bench-wide scope explicitly established, or scope cannot be established, respectively; preserve P19 internal provenance separately. `site` is the verified selected site or null. No caller-selected path. Initial revision 1, each accepted local configuration/site/trust/capability change increments monotonically; same revision+same canonical payload returns same ack, differing content rejected. Send full snapshot not patch over uncertain previous state. One in-flight config request per client; coalesce latest desired state, no implicit old defaults if newer invalid. During config sync do not offer client actions; old accepted server work can finish only under P19 relevant currentness gate, host ignores obsolete-session actions. `frappe/configureEditor` acknowledged request, replaces prior notification. On error/gap resubmit full latest snapshot under current session, not blind config rollback. Server validates and atomically commits one trusted host snapshot + scope before invalidation. Ack indicates acceptance or invalid-policy state, not workspace validation complete. Invalid config snapshot has explicit coverage, no last-good policy fallback. Existing `frappe/editorContextChanged` reports actual site/apps/source after commit for unrelated consumers; no additional site selection service.

Site switch: workspaceState stores explicit user selection as existing; ensure current known site identity or explicit unknown; no fabricated installed membership. Reuse existing configure_editor and P19 changes; site switch changes host lifecycle/scope generation, invalidates prior action refs and site-scoped result records, shared index not rebuilt. `lsp.disabledApps` and `disabledAppsBySite` remain participation controls separate from diagnostic policy (P06); excluded source yields not_applicable for same LSP/MCP scope after authorization. No policy change disables completion/navigation/semantic tokens. Repository root policy discovered by current app owner, loaded strictly after actual save; unsaved repository policy does not affect global accepted policy. Effective policy changes invalidate affected candidates only; raw reason/order changes invalidate policy edit plans without unnecessary lint reanalysis. Invalid host/root config blocks affected ordinary coverage, mandatory syntax remains. Global change invalidates relevant scope, no language server restart just for policy. Preserve existing interpreter/bench/version restart behavior.

Host configuration mutation (P17-B/P18-E): raw revision is canonical JSON digest of exact inspected selected window destination value plus explicit absent marker, chosen scope and latest ack generation. Distinguish user default, global, workspace and inherited values; no implicit update to user/global profile when user chose workspace. `settings.ts` provides read/preview/guard ports only until verified guarded update exists; configuration `update` does not prove CAS. Never serialize all VS Code settings or credentials to server. Repository strict JSON edit via P20-B visible-buffer mechanism; saved policy must be acknowledged by watcher/index capture before claim of effective change. Guidance and open config remain available; no hidden disk write fallback.

#### 2. MCP validation input and context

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

Empty snippet allowed; explicit language required; reject both modes, neither, unknown keys, null, wrong type, oversized UTF-8 text and unsupported language. File path resolved through engine's guarded authorized roots; use absolute or uniquely resolved engine-relative path only where existing authorization defines base, reject ambiguous relative paths rather than guessing process CWD. No URI schemes in file_path. Context path provides verified source ownership/role only, not buffer override; reject denied path before reading it; doctype_context is analysis hint verified against context/metadata, never permission or inferred owner. Code snippets not persisted, no actions or edit planning in MCP. Empty roots protected. Actual `ValidationRequest` constructed with current trusted settings and scope, never client settings/site/version overrides; embedded same engine and accepted editor context as LSP; file reads registered live buffer first through P03/P19, no second origin read. Standalone has no VS Code buffer access; reported origin disk/inline only; explicit snippet context is not equivalent to unsaved editor file.

Standalone trusted startup proposal (narrow P02 amendment): retain `--bench`, `--workspace`, `--storage-dir`, `--allow-bench-execution`; add `--site` (optional verified site selection) and `--diagnostics-settings` (optional absolute path to operator-selected strict UTF-8 JSON file with exact five keys). This file must be authorized within explicit trusted startup roots, not sensitive, bounded to 2 MiB, parsed by same P06 decoder, no environment expansion, scripts or network reads. Omitted settings means explicit canonical defaults; omitted site means verified existing engine scope selection/provenance, not claim of selected editor site. Invalid supplied policy produces explicit invalid-policy state (no fallback). Read policy once at startup; changes require explicit process restart, app-root policy uses existing refresh/index path. No auto-reading arbitrary .vscode/settings.json or exporting host overrides/secrets. Existing `mcpProvider.ts` export retains current args and documents how operator explicitly configures standalone site/settings; do not claim parity with unsaved VS Code state by default. P21 test startup options and default behavior; other MCP tools keep full bench semantics. No new MCP configuration or mutation tool.

#### 3. MCP result wire schema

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

Range and Span share P20-A types, but MCP columns explicitly code points (zero-based); no old one-based line/col keys. EvidenceValue exactly typed P05 FieldKind (`text`, `integer`, `boolean`, `span`, `location`, `texts`, `spans`, `locations`), serialize according to declared schema, no generic arbitrary object. Related locations use own source map and authorized path, no source text. Suppression_span is P06 extension; only surviving evidence is transported. Findings sorted by P05 deterministic ordering; evidence field names and reason enums come from final P23 reconciled catalogue; no aliases. `ContextView` uses verified scope/actual site, `bench_handle` a bounded opaque context label for the current engine epoch (not a filesystem path or authorization), context_digest P19 canonical structured fingerprint; if capture failed, source/context null; omit path for snippet and protected failures. Do not serialize full dependency key graph, file identity, raw configuration, source bodies, secrets, action refs or ASTs. Coverage includes branch issues as P05, overall issues separate. Denied related paths not exposed. `diagnostic_count` always actual total neutral findings before transport trimming; terminal states have no publishable findings. Status reflects analysis not code validity. Return `isError=false` for complete/partial/not_applicable (latter explicit no analysis); true for rejected/failed/cancelled/stale. Partial zero findings never clean. Invalid tool args -> rejected envelope, protected path -> rejected access_denied; invalid JSON-RPC envelope remains protocol error, fixed messages -32600/-32601/-32602/-32603/-32700 as appropriate. No raw traceback or path for protected outcome.

Bounded serializer: retain existing 64 KiB UTF-8 text cap, use compact deterministic JSON, never split UTF-8 scalar or truncate JSON object. Reserve status, source/context, diagnostic_count, transport counts and position_encoding; choose stable prefix of whole finding records, then whole coverage branch records, then whole issue records within byte cap. Reserve room for at least one issue record for partial/terminal status and truncation notice via counts; if one record cannot fit, omit entire record, counts explicit. No partial evidence fields. Counts returned+omitted exactly equal neutral collection lengths; `truncated` true if any omitted, including coverage/issues; `status` remains actual analysis, not transport completeness. If even mandatory envelope cannot fit due to an oversized authorized field, emit bounded failed resource_limit envelope with no source/context and explicit message rather than generic key list. P21 tests pathological Unicode/evidence record, 127 branches and zero findings, full vs partial and capped statuses; P22 measures size. Client can refine snippet/file target; no pagination token or persistent result store added in P20. No claim that a truncated result exposes all findings. Existing telemetry duration/payload/truncated/error maintained with counts only, no raw code or secrets.

#### 4. MCP concurrency and cancellation

Existing HTTP handler uses ThreadingHTTPServer and optional session headers; stdio reads synchronously, current router ignores notifications. To honor P03 cancellation, propose narrow changes to `mcp_server.py` and `mcp_stdio.py`: transport supplies `RequestScope` opaque per initialized HTTP session or stdio connection; validation calls require initialized session for HTTP, no unauthenticated/sessionless validation; other existing MCP tools preserve their session behavior. Preserve loopback binding, Host/Origin/bearer verification before dispatch, 2 MiB HTTP body cap and supported protocol negotiation. Session expiry/delete cancels only its active validations, then removes tokens; do not leak session IDs. Duplicate active request ID within session reject; JSON-RPC int/string IDs typed, bool invalid. Distinct clients using same ID isolated. `notifications/cancelled` with `{requestId,reason?}` looks up same-scope active token only; unknown/completed ID no-op; no response to notification (HTTP 202). Cancelled validation returns typed outcome if transport remains available, no persistence/publication, no claim of immediate thread stop. Host disconnect/shutdown cancels all owned tokens. Cap total validation admission to P19 shared worker pool; HTTP busy returns failed resource_limit envelope, don't wait in unbounded threads for a slot. Existing HTTP server thread creation itself is not globally bounded; P22 must verify actual server-side admission before resource-heavy parsing and limit active validation requests; do not claim entire MCP transport bounded under hostile connection flood. No unrelated HTTP rewrite.

Stdio: bounded reader and single ordered dispatch worker for ordinary RPC; reader handles cancellation notifications immediately while one validation request runs, stdout serialized by one writer/lock; accepted ordinary request ordering preserved. Proposed queue max 32 messages, individual UTF-8 input line bound 2 MiB (match HTTP cap), oversized line drain with bounded chunk reads then error; full queue reject new requests explicitly, don't block cancellation reading. Retain stdlib-only stdio transport and stdout JSON only; diagnostics logging stderr/sanitized. EOF stops admission, cancels active validations and queued validation jobs; drain accepted non-validation calls according to existing lifecycle or explicit failure; join before engine.close. For a queued cancellation mark token before dispatch; no worker slot release until actual worker exit. Stdio refresh TTL may trigger existing incremental reconciliation before capture; no validation against stale index as though complete. P21 verifies real stdio cancellation without race; no claim tested. Scope and cancellation changes require explicit approval because P02 previously retained transport files. No changes to MCP non-validation semantics, prompts/resources or allowlisted bench execution.

#### 5. Lifecycle and error ownership

At initialize create one session/epoch and composition, validate trusted options and roots, publish readiness only after actual stage. During metadata stage only applicable partial results as P19; no synthetic clean. `initialized` starts index, existing embedded server starts only with existing enablement and trusted authorized context; host security settings independent from diagnostics. Existing `frappe/parser_initialized`, `frappe/mcpReady`, `frappe/editorContextChanged`, app tree, semantic tokens and status remain intact; add fields without alternate method or legacy diagnostic payload. LSP restart/deactivate: retire client session and command registrations, cancel progress, dispose watcher/timers, stop new action tickets; old callbacks ignore session. Server shutdown stops controller/admission and MCP validation tokens, drops pending writes, joins actual worker ownership before engine close; no synchronous fallback or late publish. `exit` cleanup idempotent; if abnormal process kill cannot report final completion, next session reconciles actual disk/metadata. Trust/root removal revoke authorized writes and invalidate affected findings; host API trust-grant event plus lifecycle check (not assume revocation event exists); process/session invalidation when trust loss observed. No hidden asynchronous mutation after cancellation. P21 verifies event ordering, graceful close and abnormal interruption, P22 worst-case shutdown latency and worker budgets. Existing unrelated editor/test/logging/MCP features remain regression requirements.


MCP validation reads eligible cached disk records through the same service; it never queues diagnostic persistence writes. The LSP controller owns accepted writes; standalone does not import or instantiate that controller. Candidate and live results remain nonpersistable.

#### CR22 — C30 confirmed insertion boundary

#### CR22 — C29/C24 codec validation

The existing closed issue envelope serializes IssueReason.SUPPRESSION_UNAVAILABLE as `suppression_unavailable`, requiring affected branch and fixed sanitized P06-B message; reject unknown or mixed values and preserve partial status and actual counts. Exact producer payload validates P07-A CR22, rejecting `candidate_names` and mixed fields. No extra protocol envelope, parser issue or alias.

#### CR22 — Independent C31 capability handshake

ActionCapabilities includes guarded_directory_create, guarded_scaffold_disk_update and guarded_scaffold_cleanup as exact boolean members from P17 CR22. All default false unless the actual supported host independently verifies the guard. A new trusted capture/capability generation invalidates stale plans; these members never grant ordinary diagnostic directory or cleanup authority.


### Conditional integration paths

Use these precise boundaries; a reservation is not a mandatory file or authority to expand scope.

- **PB-01 — `python/frappe_engine/session.py`:** Conditional WP-06 creation; not mandatory. C03 composition-only session lifetime/admission coordination shared by LSP and standalone; no second engine/controller/pool, no parser/fact/cache ownership, no new transport API. Existing route: `python/lsp_server.py; python/mcp_stdio.py; python/mcp_protocol.py; python/mcp_server.py; python/frappe_engine/bench_graph.py (existing lifecycle consumer cutover only)`. At WP-06 slice preflight prove existing approved paths cannot provide the shared composition without duplicated admission or reverse dependency; present exact symbols, allowed imports, callers, test impact and scope; obtain approval if the necessary change exceeds the assigned scope. If not necessary do not create. No earlier WP-01 expansion. Do not introduce second scheduler, engine or parser; reserve module only if actual integration needs it. **Test:** One embedded engine/service; standalone separate; metadata readiness; shared worker cap/reserve; cancel scope and actual join before close; test in existing LSP/MCP/service files. RF-P04-A01/A02/A03; B11/B30; P19/P20/CRC cases.
- **PB-02 — `typescript/src/common/session.ts`:** NO WP expansion; retain RF-P03 reservation. C01 current host lifecycle through existing extension and server; broader multi-bench orchestration reserved to owning phase. Existing route: `typescript/src/extension.ts; typescript/src/common/server.ts; typescript/src/common/settings.ts`. If current paths cannot satisfy actual compatible-session/cancellation/drain proof, block affected cutover and propose separate bounded path rebind. Preserve B01/B30 and multi-session workload qualification when applicable. No general multi-bench UI or additional discovery design. **Test:** Site A→B→A generation; old callbacks suppressed; trust/root revocation; restart cancellation; actual worker/host process ownership; RF-P04-A01/A03 and B30; existing diagnostics host and LSP tests.
- **PB-03 — `typescript/src/common/protocol.ts`:** NO WP expansion; retain RF-P03 reservation. C02 exact diagnostic DTO and generation checks inside allowed types/server and diagnostic action adapter; no new wire or paging. Existing route: `typescript/src/common/types.ts; typescript/src/common/server.ts; typescript/src/diagnostics/actions.ts`. No separate protocol.ts without demonstrated shared consumer and scope change. No legacy alias, ID-as-authority, duplicate semantic decode. P20 exact wire unchanged; B06/B10 non-diagnostic paging never applies to P20. **Test:** Reject forged/stale/malformed DTOs, mismatched UTF-16 spans/Unicode coordinates, wrong generation and wrong session; exact P20 schema, existing diagnostics.test.ts and LSP/MCP mapping cases.
- **PB-04 — `typescript/src/commands/effects.ts`:** NO WP expansion; retain RF-P03 reservation. C16 diagnostic intents only via existing approved action/host guard and independent scaffold adapter; generic gateway remains owning-phase work. Existing route: `typescript/src/diagnostics/actions.ts; typescript/src/commands/scaffold_commands.ts; typescript/src/commands/scaffold_core.ts; typescript/src/extension.ts`. No new terminal fallback, generic effects module or unapproved writes to bench_terminal_core.ts. If shared guard cannot fit, hold exact effect and request new scope; preserve U01/U02/U03. No new generic Bench command feature; no terminal bypass; U01/U02/U03 retained. **Test:** Wrong target/epoch/trust, stale version/hash, confirmation denial, post-dispatch unknown, no retry, independent scaffold purpose and absence/parent proof, exact P17/P18/P20/CRC acceptance. Existing diagnostics.test.ts and dxFeatures.test.ts.
- **PB-05 — `python/tests/test_session_lifecycle.py`:** NO WP expansion; retain RF-P03 reservation. Use existing approved Python diagnostics and integration test owners; no new test suite identity needed. Existing route: `python/tests/diagnostics/test_service.py; python/tests/diagnostics/test_lsp_diagnostics.py; python/tests/diagnostics/test_mcp_validation.py; python/tests/test_mcp_server.py; python/tests/test_server.py`. If distinct lifecycle harness genuinely needed beyond existing scopes, require separate path authorization; never replace original cases or treat test location as test execution. No replacement of existing test files/IDs. **Test:** Actual overlap, cancellation/expiry/delete, non-validation completion, metadata readiness, partial publication/no MCP write, shutdown joins; bind existing P19/P20/P21/P22 and RF-P04 cases.
- **PB-06 — `typescript/test/sessionLifecycle.test.ts`:** NO WP expansion; retain RF-P03 reservation. Use existing host diagnostics test file and scoped scaffold regression file. Existing route: `typescript/test/diagnostics.test.ts; typescript/test/dxFeatures.test.ts`. No new sessionLifecycle.test.ts without proven test-owner or runner need and authorization; real host integration remains qualification obligation. No new runtime executed in planning. **Test:** Restart/epoch/trust and disposal barriers, stale response/action rejection, guarded edits and independent scaffold regressions; actual supported host tests in P21/P22 and RF-P13, not inferred from unit tests.

**Open proof condition A04:** Stale status only. Later explicit manual-only C23 is controlling; no source.fixAll or automatic save. Do not implement earlier proposed/unmodified wording.

**Open proof condition U01:** Existing selected site/proven owning app only; no new action-level choice or implicit site switch. Withhold command offer if contradictory context needs adjudication.

**Open proof condition U02:** Unknown cleanup after applied creation: no proven rollback or retained effect inference. Resolve total aggregate outcome before enabling affected independent mutation.

**Open proof condition U03:** Independent resource overlay/cleanup purpose must remain distinct from ordinary source edit. Resolve affected purpose/receipt contract; no diagnostic directory/deletion capability.

### Additional implementation and test paths

| Path | Narrow responsibility |
|---|---|
| `python/tests/diagnostics/test_registry.py` | Exact existing P06-T01 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P06-T02 test assertion(s) after required production detectors/transport exist; no production scope.; Original named infrastructure assertion test_production_catalogue_exact; exact source oracle, test-only. |
| `python/tests/diagnostics/test_policy.py` | Exact existing P06-T04 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P06-T06 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P06-T15 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P06-T18 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P06-T19 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P06-T21 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P06-T40 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P06-T41 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P07-T52 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P08-T65 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P09-T61 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P09-T62 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P10-T57 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P12-T35 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P12-T37 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P13-T67 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P14-T25 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P14-T26 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P15-T62 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P15-T63 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P16-T63 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P16-T66 test assertion(s) after required production detectors/transport exist; no production scope. |
| `python/tests/diagnostics/test_suppression.py` | Exact existing P06-T27 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P06-T28 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P12-T36 test assertion(s) after required production detectors/transport exist; no production scope. |
| `python/tests/diagnostics/test_service.py` | Exact existing P06-T77 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P07-T45 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P08-T62 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P08-T66 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P09-T64 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P09-T68 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P10-T53 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P10-T58 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P11-T42 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P11-T48 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P13-T69 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P13-T71 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P13-T72 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P14-T31 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P15-T70 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P16-T64 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P16-T70 test assertion(s) after required production detectors/transport exist; no production scope. |
| `python/tests/diagnostics/test_lsp_diagnostics.py` | Original named infrastructure assertion test_late_worker_cannot_overwrite_newer_document; exact source oracle, test-only.; Original named infrastructure assertion test_site_or_policy_switch_invalidates_pending_result; exact source oracle, test-only.; Original named infrastructure assertion test_close_delete_disable_shutdown_drop_pending_work; exact source oracle, test-only.; Original named infrastructure assertion test_workspace_job_cannot_overwrite_open_buffer; exact source oracle, test-only.; Original named infrastructure assertion test_partial_and_failure_not_reported_as_clean; exact source oracle, test-only.; Original named infrastructure assertion test_lsp_and_mcp_equal_context_parity; exact source oracle, test-only. |
| `python/tests/diagnostics/test_mcp_validation.py` | Original named infrastructure assertion test_concurrent_mcp_and_lsp_use_same_rules_without_shared_mutable_context; exact source oracle, test-only.; Original named infrastructure assertion test_rejected_path_and_internal_error_are_sanitized; exact source oracle, test-only.; Original named infrastructure assertion test_mcp_reads_source_once_and_reports_actual_origin; exact source oracle, test-only. |
| `python/tests/diagnostics/test_facts_python.py` | Original named infrastructure assertion test_one_tree_across_index_editor_and_diagnostics; exact source oracle, test-only. |
| `python/tests/diagnostics/test_runner.py` | Original named infrastructure assertion test_invalid_evidence_field_types_rejected; exact source oracle, test-only. |
| `typescript/test/host/diagnosticsHost.test.ts` | Prepare actual host runner before any WP-06 native capability tests; extend later for owning feature cases. |
| `typescript/test/host/tsconfig.json` | Prepare actual host runner before any WP-06 native capability tests; extend later for owning feature cases. |

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| package.json | MODIFY | PACKAGE | Declare diagnostics configuration; patch language selector support only if contribution required; no unrelated commands. | Use for this task only |
| python/frappe_engine/__init__.py | SCOPED SHARED | C05 | remove obsolete validator/DiagnosticItem exports at cutover | Use for this task only |
| python/frappe_engine/bench_graph.py | SCOPED SHARED | C05 | service lifecycle consumer cutover only | Use for this task only |
| python/frappe_engine/diagnostics/fixes/edits.py | SCOPED SHARED | C10 | C31 independent operation serialization integration only | Use for this task only |
| python/frappe_engine/diagnostics/fixes/planner.py | SCOPED SHARED | C10 | C12 purpose transport integration only | Use for this task only |
| python/frappe_engine/diagnostics/registry.py | SCOPED SHARED | C09 | final full registry activation only | Use for this task only |
| python/frappe_engine/diagnostics/runner.py | SCOPED SHARED | C09 | complete registry activation only | Use for this task only |
| python/frappe_engine/diagnostics/service.py | SCOPED SHARED | C08 | activation/cutover only | Use for this task only |
| python/frappe_engine/models.py | SCOPED SHARED | C04 | remove DiagnosticItem after last direct consumer migrates | Use for this task only |
| python/frappe_engine/validator.py | MOVE/REWRITE | C08 | python/frappe_engine/diagnostics/service.py` — Replace monolithic validator with service and rule/fact/policy modules; remove root module. | Use for this task only |
| python/frappe_lsp/__init__.py | CREATE | PACKAGE | Transport package marker; no import of server entrypoint. | Use for this task only |
| python/frappe_lsp/code_actions.py | CREATE | C11 | Convert planned edits/intent into LSP code actions; enforce client capability and freshness. | Use for this task only |
| python/frappe_lsp/diagnostic_mapping.py | CREATE | C11 | LSP diagnostic serialization/range conversion. | Use for this task only |
| python/frappe_lsp/diagnostics.py | CREATE | C11 | LSP diagnostic controller, scheduling, publication, generation and reverse indexes. | Use for this task only |
| python/lsp_common/native_bundle.py | SCOPED SHARED | C03 | call existing shared bootstrap only; no native packaging redesign | Use for this task only |
| python/lsp_server.py | MODIFY | C03 | Composition/registration, diagnostic migration and native bootstrap; preserve unrelated editor features. | Use for this task only |
| python/mcp_protocol.py | MODIFY | C14 | Replace validator import, services and tool result schema; same headless engine; retain other tools. | Use for this task only |
| python/mcp_server.py | MODIFY | C14 | Session context and cancellation only; preserve security and unrelated tools. | Use for this task only |
| python/mcp_stdio.py | MODIFY | C03 | Trusted startup site/settings, bounded cancellable dispatch, shared native bootstrap. | Use for this task only |
| python/tests/diagnostics/test_lsp_actions.py | CREATE | VERIFY | Focused diagnostics test suite; exact cases in subsequent specifications. | Use for this task only |
| python/tests/diagnostics/test_lsp_diagnostics.py | CREATE | VERIFY | Focused diagnostics test suite; exact cases in subsequent specifications. | Use for this task only |
| python/tests/diagnostics/test_mcp_validation.py | CREATE | VERIFY | Focused diagnostics test suite; exact cases in subsequent specifications. | Use for this task only |
| python/tests/diagnostics/test_service.py | SCOPED SHARED | VERIFY | real service cutover regressions only | Use for this task only |
| python/tests/test_mcp_server.py | MODIFY | VERIFY | Migrate diagnostic imports/assertions or add regression checks; retain unrelated tests. See P02-B. | Use for this task only |
| python/tests/test_schema_and_validator.py | SCOPED SHARED | VERIFY | migrate old validator consumer tests; retain original regression semantics | Use for this task only |
| python/tests/test_server.py | MODIFY | VERIFY | Migrate diagnostic imports/assertions or add regression checks; retain unrelated tests. See P02-B. | Use for this task only |
| typescript/src/commands/scaffold_commands.ts | MODIFY | C19 | Shared guarded patch insertion adapter; preserve nonpatch scaffolds. | Use for this task only |
| typescript/src/commands/scaffold_core.ts | MODIFY | C19 | Remove duplicate patch insertion at coordinated cutover; preserve unrelated helpers. | Use for this task only |
| typescript/src/common/server.ts | MODIFY | C01 | Language client diagnostic integration; preserve unrelated launch/providers. | Use for this task only |
| typescript/src/common/settings.ts | MODIFY | C01 | Conditional diagnostics configuration plumbing only. | Use for this task only |
| typescript/src/common/types.ts | MODIFY | C02 | New diagnostic editor context only. | Use for this task only |
| typescript/src/common/utilities.ts | MODIFY | C02 | Exact patches.txt participation with server classification. | Use for this task only |
| typescript/src/diagnostics/actions.ts | CREATE | C17 | Register only approved diagnostic command intents and confirmation; P18/P20 settle exact command contract. | Use for this task only |
| typescript/src/diagnostics/settings.ts | CREATE | C17 | Read and normalize rule settings for existing configuration transport. | Use for this task only |
| typescript/src/extension.ts | MODIFY | C01 | Extend existing readEditorContext/configureEditor and settings-change hook; register approved actions; preserve unrelated commands. | Use for this task only |
| typescript/test/diagnostics.test.ts | CREATE | VERIFY | Rule configuration and patch selector / action integration regression tests; existing test runner discovers top-level file. | Use for this task only |
| typescript/test/dxFeatures.test.ts | MODIFY | VERIFY | Preserve existing scaffold and bench tests; adapt only shared helper contract if changed. | Use for this task only |
| python/frappe_lsp/diagnostics.py | CRC scoped overlay | C11 | Current proof, lazy reads, revocation and maintenance scheduling | Use for this task only |
| python/lsp_server.py | CRC scoped overlay | C03 | Trusted clear/stats/reindex lifecycle and RPC; no eager hydration | Use for this task only |
| python/mcp_protocol.py | CRC scoped overlay | C14 | Verify no unbounded caches at transport cutover; no new mutation tools | Use for this task only |
| typescript/src/extension.ts | CRC scoped overlay | C01 | Register approved trusted maintenance commands | Use for this task only |
| package.json | CRC scoped overlay | PACKAGE | Declare exact approved maintenance IDs and labels only | Use for this task only |
| typescript/test/diagnostics.test.ts | CRC scoped overlay | VERIFY | Command guards and response/maintenance tests | Use for this task only |
| python/frappe_engine/session.py | PB-01 conditional CREATE | C03 | Composition-only session lifetime/admission; prove necessity, no second scheduler/engine/parser or new transport API. | Separate explicit necessity and slice authorization; otherwise no creation |


### Acceptance tests

Execute tests assigned to `WP-06` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task WP-07 -->

## 22 — WP-07: Repository documentation, native packaging and release verification

Prerequisite: WP-06. Components: C01 C03 C05 C06 C11 C14.  Resource budgets: B20 B22 B23 B24 B28 B30.

### Qualification requirements

**Qualification closure, not additional implementation.** Use the 14 original R01–R14 grouping records and 24 candidate native target/minor cells in `tracking/qualification-evidence.csv`. These are evidence joins, not new canonical test families, automatically supported targets or instructions to provision/download. Source/archive hash and exact static predicate evidence are distinct from real safe isolated runtime result. Pin exact Frappe/ERPNext/app/Bench commits/releases, actual dispatch and app order, dependency lock, DB/Redis, Python/Node, native host and artifact/fixture; exercise v15/v16 where claimed in approved support set and v14 only if separately retained/qualified; synthetic v17/v18 algebra is not actual version proof. For R01–R14, join actual applicable original family cases, precise VCP current oracle, safe source/dispatch receipt and actual runtime probes; unsupported or missing exact cell is BLOCKED/NOT RUN, independent structural coverage still retained. A diagnostic/action certificate cannot authorize an unrelated feature or broaden support. Carry exact BL-01–07 and P24 residual IDs without declaring them closed. Only WP-07 diagnostics-scope required proof; later-feature-only cases stay with their owners, not retroactive release blockers.

**Native packaging:** candidate six mainstream targets × regular 64-bit GIL CPython 3.11/3.12/3.13/3.14, selected `tree-sitter==0.25.2` and `tree-sitter-javascript==0.25.0`, exact publisher filename/hash/tag/RECORD/license/vulnerability check, one compatible grammar cp310-abi3 per target. All selected cells verified before relevant build and actual import/grammar ABI/source-map test for every claimed cell; record actual extension-host target, not UI host. Cross-extraction is not native import, Linux Docker is not Windows/macOS host evidence; alpine-x64 metadata candidate not silently accepted, alpine-arm64 and unsupported runtimes no fallback. Preserve 1.109.0 declared minimum; actual source locks @types/vscode 1.146.0, so qualify minimum-compatible declarations or actual API checks and installed minimum host, plus exact additional pinned host. No silent version raise, environment parser override, sdist/universal fallback, or floating lock update. Select actual support scope only by owner decision with exact blocked/excluded cells and original obligations preserved. P22-T01–20 and applicable actual runtime/native tests use exact existing bindings. P22-T19 must use SIDX/CRC version-gated positive rebuild and reject unknown/incompatible released-v7 path before write. P22-T21–40 plus SIDX memory cases use original bounds and actual pinned raw measurements; no PASS from manifest/collection or provisional target.

**Release:** two isolated immutable per-target stages, canonical entry digests, raw VSIX digest, qualified actual installed host, allowlist/metadata/notices/ABI/remote tests and all applicable V21 checks. Verify publish consumes exact previously qualified artifact hash and tag/version/channel + owner authorization, not fresh universal rebuild. No credentials in test CI; no publication here. The approved P22-B per-target staged procedure below governs over any historical repository universal command. No new capability or unsupported support claim if evidence is unavailable.


### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/diagnostics/test_packaging.py` | 50 |
| `python/tests/diagnostics/test_performance.py` | 25 |
| `python/tests/diagnostics/test_runner.py` | 4 |
| `python/tests/diagnostics/test_sqlite_index.py` | 6 |


**Documentation destination correction:** `developer-docs/dev.md`, `developer-docs/publish.md`, `developer-docs/registry.md` are the current destinations supported by frozen permanent-doc evidence. The corresponding `docs/` paths are retired; exact page authorization is still necessary. Preserve original route identities; do not create legacy pages.

### SIDX-01 — first diagnostics release resource qualification

Verify preexisting editor/app view/command integrations migrated at WP-04-A; no later UI feature prerequisite. Run original P21/P22 and CRC parity cases plus SIDX-T37–T42 against the exact compatible runtime and artifact. Instrument semantic object/owner census, actual SQL query plan and row visits, warm/cold digests and parser operations, RSS/PSS and tracemalloc incl active workers, SQLite native page cache, DB/WAL/SHM/stage/temp bytes, lease/cursor cleanup. Same mix 1k/10k/100k (original LARGE seed 2201), fixed active workload, 10-minute settle, 1,000 cycles. No resident workspace map, additional proposed <=16MiB semantic retained heap growth 10k→100k, unchanged approved P22/B23/B28 limits, no speed claim from omitted scope. Block unsupported actual DB/ABI cells, do not relax target. The added SIDX tests must be independently executed and pass; release remains NOT_RUN until evidence.

### SIDX-01 — exact added test bindings (NOT RUN)

These are additional acceptance cases, not replacement IDs. Implement only within authorized owning checkpoint;  In the compatible local test environment, execute the listed Python nodes with `python -m pytest <path>::<node>` from the repository root (substitute the literal binding below); for TypeScript use the repository’s existing qualified test runner/build and exact named test case. Installed-host, cross-process and benchmark cases require their actual stipulated topology/evidence, not a mocked pass. A path or node label is not an executed test.

**SIDX-T37 — `python/tests/diagnostics/test_sqlite_index.py::test_large_memory_scaling`**

Fixture: Same mix at 1k/10k/100k and existing LARGE seed2201; fixed 1 buffer, same bounded query/validation activity, idle 10min

Assert: No resident workspace-sized containers by object/owner census; attributable semantic heap difference <=16MiB 10k→100k proposed target; P22 peak/steady and actual RSS/PSS measured incl workers; count SQLite page caches separately.

Preserves: RA-15,P22-T34,B28. Status: NOT_RUN.

**SIDX-T38 — `python/tests/diagnostics/test_sqlite_index.py::test_indexed_query_work`**

Fixture: 10k/100k matched data; exact file, module, symbol, directory, reverse key, prefix/contains, one-file mutation

Assert: EXPLAIN QUERY PLAN + observed row visits/queries shows indexed narrow lookup, no unrelated full scan or N+1 all owners; same relevant results/order; report true global scan separately.

Preserves: RA-15,B21,B27,P22. Status: NOT_RUN.

**SIDX-T39 — `python/tests/diagnostics/test_sqlite_index.py::test_cold_warm_and_full_validation`**

Fixture: Pinned SMALL/LARGE, identical eligible census, cold and warm exact digest, full validation and reference baseline

Assert: P22 180/60/600/180s targets, same scope/results and completeness; exact parse/read counts, no omitted failures; no resource pass from dropping scope.

Preserves: P22,CR-C-T24. Status: NOT_RUN.

**SIDX-T40 — `python/tests/diagnostics/test_sqlite_index.py::test_disk_and_wal_peak`**

Fixture: LARGE plus held reader, 512MiB slot workload, stage/posting growth and free-space fault

Assert: B23 2/3GiB DB+WAL+SHM per cache settled/peak, 4/6GiB two caches; account temp/stage; no false hard pragma cap; if cannot fit block qualification.

Preserves: P22-T35,B23. Status: NOT_RUN.

**SIDX-T41 — `python/tests/diagnostics/test_sqlite_index.py::test_cycles_and_retired_owners`**

Fixture: 1,000 edit/close/restart/cancel/switch cycles with 10min settled; old reader barriers

Assert: <=64MiB inherited settled growth, zero retired worker/view/lease refs after actual exit; no increasing trend; measure engine/host separately.

Preserves: P22-T34,B24,B30. Status: NOT_RUN.

**SIDX-T42 — `python/tests/diagnostics/test_sqlite_index.py::test_installed_existing_host_queries`**

Fixture: Exact pinned VSIX/host with preexisting app view, command pickers and diagnostics, remote qualified scope

Assert: Actual installed path works and consumes page data, no legacy wire, stale responses rejected, original first diagnostics release independent of future UI.

Preserves: G08,G11,P22-T16. Status: NOT_RUN.

### SIDX-01 — narrow path ceiling overlay

These exact additional or revised path responsibilities supersede only incompatible inherited storage dispositions. Existing 859 allocations remain traceable. Actual source-task admission remains explicit; no unrelated edits or new feature activation. Full exact scoped responsibility is in the included `tracking/sqlite-index-scope.csv`.

| Path | Owner | Scope |
|---|---|---|
| `python/tests/diagnostics/test_sqlite_index.py` | VERIFY | SCOPED MODIFY exact SIDX test cases SIDX-T37, SIDX-T38, SIDX-T39, SIDX-T40, SIDX-T41, SIDX-T42 only; all NOT_RUN until execution. |

Independently qualify the first diagnostics release at checkpoint 22. Verify already-authored diagnostics and quick-action user/developer docs against the actual implemented registry and capabilities; admit exact page paths (37 conditional references are not automatic write grants). Pin native runtimes, wheels, ABI/platform cells and build inputs; build the exact candidate VSIX once under qualified conditions, inspect manifest/allowlist and verify installed-host execution. Run targeted and integrated P21/P22 tests, parity, resource workloads and 11 release gates with actual results. Unknown native cell, missing evidence or failed proof remains unqualified; no moving tags, fresh-build publishing or publication based on unit tests. F021 and later F078 are not automatic blockers of the independent diagnostics release. Publication is separate owner approval.


Read P21-C/P21-G, P22-A–C, WP-07 and actual C01 qualification evidence routes.

### Regression suites (run after all referenced implementations exist)

```bash
python -m pytest python/tests/diagnostics/test_packaging.py python/tests/diagnostics/test_performance.py python/tests/test_skills_and_packaging.py
```


### Implementation requirements

Documentation is verified at WP-07.

**Completion criteria:** Actual P21/P22 and 24 CRC case qualification, installed VSIX and native host proof; approved docs bundle and RF-P02-DOC-01; no pending-status public docs or release without exact evidence/owner authorization. Applicable DOC-01 admission within WP-07; no later F078 or whole-product feature dependencies.

### Native host and framework test requirements

#### Real host test contract

Existing `npm test` runs top-level TS helpers only, no `@vscode/test-electron` dependency. Proposed minimal host runner: `typescript/test/host/diagnosticsHost.test.ts` exports asynchronous `run()` returning normally only after all asserted cases complete, throws otherwise, compiled by existing tsc with separate `host/tsconfig.json` into a temporary directory. Use `node:assert/strict` and actual `vscode` API, no new test library. Root tsconfig includes only `typescript/src`; host test config must set rootDir to host test directory, module/CommonJS output compatible with pinned Extension Development Host, types node and vscode, no source build change. If actual host cannot load entrypoint with these settings, block and obtain necessary narrowly scoped test-only adjustment; do not replace with mocks. Use fixture workspace under temp root and dedicated profile/user-data/extensions directories, no user data. Activate actual extension from candidate checkout or installed exact VSIX in separate tests. Record host executable and commit, architecture, runtime Node/client and Python, `vscode.env.remoteName`, workspace trust, version and package digest. P20 source inspection at VS Code tag 1.109.0 is not proof of receiving-model check. Minimum declared `^1.109.0` and newest explicitly supported candidate must each be pinned/verified; lock `@types/vscode` 1.146.0 does not raise minimum runtime automatically. P22 determines supported host OS/architecture, remote topology and native ABI. Run actual applicable host combinations in compatible environments; leave unsupported/unavailable platform and topology cells unverified.

| Gate / node in host entrypoint | P20 family | Actual required assertion |
|---|---|---|
| `host_buffer_edit_success` | T27 | Open visible temp source, valid exact action, actual TextEditor.edit succeeds, resulting text exact, one undo unit, not saved |
| `host_buffer_edit_main_thread_race` | T28 | Deterministic test instrumentation observes actual extension-host construction and pauses before receiving main-thread model application; mutate same model/version through independent host path, resume original apply, reject/no old edit; verify actual implementation trace, not mock |
| `host_reopen_aba` | T29–30 | Close/reopen same URI, undo/redo identical bytes; old document instance/generation or mismatched expected substring rejects; Unicode ranges exact |
| `host_no_unversioned_fallback` | T31 | Guard false no executable offer, no workspace.applyEdit/raw file write; use actual extension and inspect source state |
| `host_creation_race` | T32 | If candidate capability exists, actual exclusive no-overwrite and parent-identity guard tested with existing target and replaced parent/symlink; otherwise capability false, original F061 remains unresolved |
| `host_multi_target_guard` | T33 | Verified all-target application guarantee or false; no sequential/subset fallback; partial receipt observed, no rollback |
| `host_workspace_settings_race` | T34 | Actual raw settings change between recheck and update; guarded API must reject without clobber; absent guard false, no direct update |
| `host_repository_policy_save` | T35 | Existing visible policy file edited via proven guard, unsaved buffer not active; save/watch acknowledgement activates exact intended effective policy |
| `host_structured_argv` | T36–37 | Actual ProcessExecution with harmless fixture executable writes argv/cwd to temp report, special chars passed literally, actual exit observed; changed membership blocks real install intent; no shell/sendText |
| `host_cancel_replay` | T38/T77 | Before dispatch cancellation no effect, after dispatch actual receipt/unknown reconcile, consumed ticket never repeats |
| `host_settings_watch_lifecycle` | T39–54/T76/T78 | Actual configuration events and watch ack; stale/gap/restart ordering and unrelated editor features preserved |
| `host_scaffold_shared_insertion` | T79 | Actual explicit scaffold command uses shared P11 insertion and phase, preserves suffix; unavailable guard does not regress to old append parser; blocked independent workflow remains unresolved |
| `host_supported_matrix` | T80 | Record actual host/extension host locality and capabilities, runtime versions and package hashes; unsupported operations false |

For main-thread race, a normal call to `TextEditor.edit` plus later `await` is not sufficient to force the race. P20 requires source inspection of receiving `$tryApplyEdits` version check and deterministic instrumentation at that boundary using test host build/debugger hook or equivalent verified trace of the actual binary. If instrumentation cannot be established on actual supported host, T28 is BLOCKED, capability false. Do not certify based solely on a simulated API. No production test-hook exposed in shipped extension. For exclusive creation, do not propose raw fs write based on prechecking parent. For config CAS, do not use unconditional `workspace.getConfiguration().update` as a substitute. For command dispatch prove actual structured execution, but test harmless command and exact install intent construction; actual installation only in disposable pinned site with explicit authorization and noncustomer data. All unsupported capability requirements remain open, not completed by denial tests. User chooses explicit change control if capability not feasible.

#### Real transport and concurrency verification

Use existing `python/tests/lsp_test_client/` and actual `python/lsp_server.py` subprocess with pipes, verify initialize UTF-16, document lifecycle and diagnostic publication version/data/coverage. MCP test_server existing real HTTP security/session tests remain; extend actual stdio and HTTP routes. Use loopback ephemeral port, isolated session/secret, Host/Origin/bearer checks, two concurrent sessions with identical request IDs, cancellation notification while worker blocked, release only after observed cancel; no cross-session leak. Actual output size byte count including UTF-8 text and JSON; preserve status/counts, ensure no partial invalid object. Tests use P20 exact schemas; no action mutations via MCP. Verify clean shutdown with queued writes and running worker; wait for ownership release. For race tests use explicit event trace and captured source versions; no sleep-based order. For SQLite, run real database/temp roots, verify v7 rebuild, conditional write rejection and index/cache atomicity. Cover all 1,011 family IDs and earlier named tests per A; host and runtime probes are additional execution modes of existing obligations, not new exhaustive families.

##### Oracle in the compatible test environment

Use a temporary writable directory for `EVIDENCE` in the local test environment before executing the oracle commands.

```bash
# Explicit approved values must exist; absent pin blocks gate, no latest fallback
: "${SEM_GREP_VERSION:?approved exact Semgrep version required}"
: "${UPSTREAM_ROOT:?materialized P21-H fixture root required}"
# Use a separately provisioned isolated venv/container with exact approved dependency lock.
# The lock includes semgrep==$SEM_GREP_VERSION; do not install into the extension runtime.
semgrep --version | tee "$EVIDENCE/semgrep-version.txt"
cd "$UPSTREAM_ROOT"
semgrep --validate --config="$PWD/rules" "$PWD" | tee "$EVIDENCE/semgrep-validate.txt"
semgrep --test --strict --test-ignore-todo "$PWD" | tee "$EVIDENCE/semgrep-test.txt"
semgrep scan --config "$PWD/rules" --json --output "$EVIDENCE/semgrep-scan.json" "$PWD/rules"
```

Use exact approved pin and verify actual version before execution, source file hashes from H. Original Makefile `make test` equivalent flags preserved. Nonzero upstream test result is recorded, including original known annotation/path inconsistencies; investigate exact reasons and approved deviations before native comparison. For synthetic variants run individually with same config and record target path. Do not silently ignore exit codes. To collect scan after an upstream failure, explicitly run separate command and retain both exit statuses; no `|| true` pass masking. No actual oracle installed or run here.

##### Actual host probe in the compatible test environment (conditional on approved binary and display)

Release certification uses the installed candidate procedure in P22-B, not a development checkout. On an isolated compatible GUI host install the exact hash-verified VSIX and pinned required Python extension into the isolated extension directory. Use only the compiled test-driver extension as `--extensionDevelopmentPath`; assert actual loaded extension path, version and manifest/file identity against the installed candidate. Do not use blanket `--disable-extensions`.

```bash
: "${VSCODE_BIN:?pinned host binary required}"
: "${HOST_DRIVER:?compiled test-only driver root required}"
: "${HOST_TEST_ENTRY:?compiled actual-host test entrypoint required}"
: "${HOST_EXTENSIONS:?isolated installed extensions directory required}"
: "${HOST_PROFILE:?isolated user-data directory required}"
: "${HOST_FIXTURE:?disposable workspace required}"
"$VSCODE_BIN" --extensionDevelopmentPath="$HOST_DRIVER" \
  --extensionTestsPath="$HOST_TEST_ENTRY" \
  --extensions-dir="$HOST_EXTENSIONS" --user-data-dir="$HOST_PROFILE" "$HOST_FIXTURE"
```

Record actual scenario outcomes, not merely process exit. Missing binary/display/driver/required race instrumentation means BLOCKED. A separate development-checkout test is permitted for development evidence only, never V5/V7 release certification. No bypass of trust, sandbox or authorization. Remote host topology requires its own verified route.

##### Framework contracts

Use exact commit and image digests, dedicated disposable bench/site; no checkout of user's existing Frappe app or mutation of existing volume. Before probes, in dedicated bench `git -C apps/frappe rev-parse HEAD`, `bench version`, `env/bin/python --version`, DB and client versions; match approved R01–R14 certificate matrix. Provisioning of actual pinned releases and test app/site names is P22/P24 work; commands depend on owner-approved commit and disposable site, cannot be inferred from supplied moving branch. The proposed probe driver uses actual safe framework unit/runtime tests scoped to disposable test app, no source fixture execution. `bench --site "$PROBE_SITE" run-tests --app "$PROBE_APP"` only once verified app/site and approved exact runtime probe tests exist; fail closed if names/membership/pin differ. Client report/RPC tests use actual pinned assets and host client, not just Python stubs. No runtime executed now.

#### 4. Verification closure and mandatory evidence checks

| Check ID | Assertion and source obligations |
|---|---|
| V21-01 | D–F exactly 1,011 distinct family IDs; G P03–P05 and original suites collected; P06-D excluded |
| V21-02 | Registry 86/127 and 50/58 exact selector mapping, no aliases or placeholders; P05/P06/P16-E |
| V21-03 | Every rule case asserts real native result, exact range, coverage and suppression; P07–P16 |
| V21-04 | Original 166 annotated parameters and 1 TODO reference, missing fixtures and approved parity deltas recorded; P12–P16 |
| V21-05 | All 55 action IDs positive/reject and 13 original obligations; P18, I |
| V21-06 | Runtime R01–R14 exact certificate state, no unverified executable actions; P07–P18 |
| V21-07 | Actual host T27/T28/T29 version/instance/ABA and no fallback, required resource/config/multi-file capability unresolved unless proven; P20 |
| V21-08 | Actual transport cancellation/session isolation, exact response bytes, worker accounting and restart; P03/P19/P20 |
| V21-09 | Baseline and candidate regression coverage and existing functionality preserved; P02/G |
| V21-10 | P22 scale/native packaging exact candidate and pins; no performance claim from operation counts |
| V21-11 | Complete signed-off evidence record with exact source and lock hash; no skips/unexplained failures or unapproved capability gaps |

These are release checklist IDs, not additional feature-rule scenario families. For each gate retain machine-readable raw outputs plus mapping of family/parameter -> actual result, command, elapsed time, environment pins, package/source hashes, discrepancy and owner-approved change if any. Gate is blocked by missing evidence or unapproved scope changes. Use the current VCP, CRC, SIDX and RINT contracts; do not rerun historical planning audits.


C23 actual package and explicit manual command registration only; C31 new independent capability guards each separately tested in installed VSIX host, no fallback;

### Implementation scope

Materialize permanent docs and update actual implementation status. Reproducible package, exact manifests, installed-host and benchmark gates. No release or commit-as-passed without required evidence.

1. Inspect existing symbols, consumer usages and tests in actual checkout. Preserve unrelated existing changes.
2. Select a small coherent slice; compare scope to exact allowlist below. Use existing components and preserve all other responsibilities. Implement real behavior with meaningful docstrings and comments.
3. Add corresponding positive, negative, incomplete and regression assertions from owning acceptance tables; no empty stubs or placeholder tests.
4. Run the targeted tests locally and check actual assertions and results.
5. Check the changes and test results; record remaining failures or unavailable prerequisites and continue with independent work.


### Additional regression suites (run once their nodes exist)

```bash
python -m pytest python/tests/diagnostics/test_packaging.py python/tests/diagnostics/test_performance.py python/tests/test_skills_and_packaging.py
```



### Interfaces and algorithms

Current amended predicates and schemas control. Implement shared dependencies in their owning tasks.

#### P21-test-architecture-and-rule-parity — operative technical contract

#### 1. Companion documents

- P21-A — Test organization, fixtures and traceability
- P21-B — Rule parity and pinned framework contracts
- P21-C — Real host and test execution
- P21-D — P06–P10 acceptance traceability
- P21-E — P11–P16 acceptance traceability
- P21-F — P17–P20 acceptance traceability
- P21-G — P03–P05 infrastructure and existing regressions
- P21-H — Exact branch/selector matrix and upstream reference
- P21-I — Individual action coverage

#### 2. Scope and actual baseline

The supplied extension archive is the baseline, not a new framework project. `noxfile.py::tests` uses pytest across Python 3.11, 3.12, 3.13, 3.14. `python/pyproject.toml` has `testpaths=["tests"]`. Existing unittest discovery is used in CI and the documentation; `package.json` uses `node --test typescript/test/*.test.ts`, `tsc -p . --noEmit`, `webpack` production package. `.nvmrc` is Node 22, `runtime.txt` is Python 3.14.10. `typescript/test` has four top-level Node test files; `python/tests` contains ten top-level mixed suites plus shared LSP client and sample formatting inputs. Test code contains synthetic benches constructed in temporary directories (not an installed Frappe runtime). `P21-G` inventories actual declared tests; actual collection counts may differ due to parametrization and dynamic discovery. No existing real VS Code extension-host test runner is supplied. Existing dependencies are preserved unless approved P22 feasibility needs a specific change.

| Layer | Actual baseline | Target test mechanism |
|---|---|---|
| Unit and rule | pytest 9.2.0 and unittest | Same runners; focused files; explicit pytest parameters |
| Python protocol | stdlib process/thread fixtures and lsp_test_client | Real LSP stdio and HTTP/stdio MCP; deterministic events |
| TypeScript | Node built-in test/assert | Existing top-level test glob, diagnostics.test.ts |
| Host capability | No existing extension host harness | Separate actual host probe, proposed dependency-free entrypoint |
| Upstream oracle | MIT Semgrep YAML/fixtures; Makefile and unpinned CI | Optional isolated pinned CLI during development; release parity evidence required |
| Framework runtime | Dev Container branch `version-16` (or override) | Separate pinned disposable bench for exact supported versions |
| Packaging | CI Python 3.11/3.14 on Ubuntu; nox build | P22 native ABI matrix; exact candidate package tests |

#### 3. Acceptance inventory

| Source | Mandatory family count | Trace document |
|---|---:|---|
| P06 | 80 | D |
| P07 | 52 | D |
| P08 | 66 | D |
| P09 | 68 | D |
| P10 | 58 | D |
| P11 | 48 | E |
| P12 | 42 | E |
| P13 | 76 | E |
| P14 | 32 | E |
| P15 | 71 | E |
| P16 | 72 | E |
| P17 | 64 | F |
| P18 | 126 | F |
| P19 | 76 | F |
| P20 | 80 | F |
| Total | 1,011 | D–F |

These are mandatory scenario families, not collected test counts. 135 named earlier infrastructure references from P03–P05 and the existing regression baseline are tracked separately in G; shared/overlapping tests must still satisfy each referenced assertion. 166 original positive/negative annotation cases are nested parameter obligations, not extra families (86 positive, 80 negative); the one TODO is reference-only. P21-I lists 55 actions and their 110 action-specific positive/rejection families; P18-T111–126 remain shared requirements. P21-H maps the exact 127 branch refs, 86 unique rule IDs, 50 unique selectors and 58 selector assignments; all defaults, domains, paths, roles and version profiles come from P06-A. P05-B original requirement mapping remains mandatory; P17-B/P18-F original action requirement mapping remains mandatory. No rule ID aliases, fallback parser, runner or Semgrep runtime dependency.

#### 4. Test result semantics and release gates

The evidence manifest MUST distinguish planned, collected, pass, fail, blocked, not run and explicitly approved not applicable. A passing denial-path test is evidence of safe withholding, not evidence that an executable capability works. `xfail`, skip, incomplete result, synthetic fixture success, annotation agreement and mocked host success cannot satisfy a capability requiring actual runtime evidence. Preserve exact environment and source candidate hashes; a different source/lock/host/runtime invalidates that certification until the affected test is rerun. Reuse validated targeted results only under a documented identical candidate/environment and dependency scope; do not run repeated full suites for every incremental edit. Execute the final integrated gate on the exact release candidate.

| Gate | Required evidence | Failure disposition |
|---|---|---|
| V1 Collection and coverage | Every mandatory family mapped to actual collected case(s); earlier contracts and existing suites preserved; no orphan registry entries | Stop before interpreting pass counts |
| V2 Native semantics | Exact matches, evidence, coverage, suppression, source spans, policy and unknown behavior; all 127 branches | Correct implementation or approved spec correction |
| V3 Upstream parity | Original 166 annotated parameters plus every selector's synthetic missing-fixture coverage; pinned oracle differential and approved deviations | No unexplained delta |
| V4 Runtime semantics | Pinned framework and DB/client contracts for every enabled runtime-dependent action or predicate | Withhold action; unresolved obligation not completed |
| V5 Host and transport | Actual LSP/MCP, host race/guard tests, scoped cancellation, config and creation/command support | Keep capability false; resolve required functionality via explicit owner approval |
| V6 Regression and scale | Full existing tests, all mandatory operation-count checks, P22 benchmarks and native packaging | No release with unexplained regression |
| V7 Candidate sign-off | Exact package hash, source and lock pins, complete acceptance manifest, P23 and P24 approved | No implementation/release claim |

P21 establishes only verification design. Gate G4 approved on P20 owner acceptance, not a runtime certificate. G5 requires P21/P22 design approval. Host/resource/configuration and runtime action equivalence remain outstanding. If P22 cannot support the selected parser, or a required operation cannot be guarded, stop and request a scoped design change; no fallback or legacy compatibility route.

#### 5. Unresolved technical requirements

1. Use existing pytest/unittest and Node test runners; no new production or test-library dependency. Add one test-only host entrypoint and a small traceability checker as specified in A/C; no new runtime module.
2. Keep one family manifest linking stable prior IDs to actual node IDs and parameter IDs; preserve every existing mixed suite, migrate only approved assertions.
3. Use copied, hashed upstream fixtures and an isolated, explicitly pinned Semgrep oracle for differential evidence; never require it in shipped diagnostics. Unpinned upstream CI is not a release reproducibility standard.
4. Require explicit framework release/commit, runtime, database, host and dependency pins before actual verification. Unavailable exact source/build/host is BLOCKED; do not assume latest branch head or use unrelated runtime as a substitute.
5. Exercise actual host guards on the compatible local host; keep unsupported capabilities disabled. Proposed host harness and trace checker paths are test-only additions to P02. P22 validates build/ABI feasibility and performance; P23 completes independent semantic/evidence consistency.

Master tracker

#### P21-A-test-organization-and-fixtures — operative technical contract

#### 1. Exact test tree and ownership

All files under `python/tests/diagnostics/` unless otherwise stated. P02 reserved these focused paths; P18 added the two provider test files. New test-only material below is proposed; no test infrastructure is duplicated in production. Keep all existing mixed suites where they are. Existing Python tests commonly use `unittest.TestCase`, tempfile-created bench roots and direct engine methods; use pytest functions for new parameter cases where appropriate, reuse unittest helpers rather than wholesale conversion. The existing `lsp_test_client` implements request/response/session handling; use its real server process handshake and extend it only where the P20 protocol needs it. Node tests import TS helpers directly and use node:test and node:assert/strict; keep this convention.

```text
python/tests/
  conftest.py                       # P02 approved shared test bootstrap
  diagnostics/
    __init__.py
    conftest.py                     # diagnostic-only fixtures (proposed)
    test_registry.py
    test_runner.py
    test_policy.py
    test_suppression.py
    test_spans.py
    test_service.py
    test_cache.py
    test_facts_python.py
    test_facts_javascript.py
    test_facts_json.py
    test_facts_patches.py
    test_facts_hooks.py
    test_facts_translations.py
    test_fix_planner.py
    test_fix_edits.py
    test_fix_local.py
    test_fix_cross_file.py
    test_lsp_diagnostics.py
    test_lsp_actions.py
    test_mcp_validation.py
    rules/
      __init__.py
      test_system.py
      test_doctype.py
      test_hooks.py
      test_api.py
      test_transactions.py
      test_performance.py
      test_patches.py
      test_fixtures.py
      test_quality.py
      test_correctness.py
      test_security.py
      test_translations.py
      test_reports.py
      test_ux.py
    fixtures/
      upstream/                    # P21-H exact MIT source inputs
      cases.json                   # stable obligation/case mapping; no executable source
      runtime-contracts.json       # approved exact-version runtime certificates
    verify_traceability.py         # proposed test-only CLI; standard library
  test_*.py                        # original suites retained in place
  test_data/sample1/               # original formatting inputs unchanged
  lsp_test_client/                 # existing helpers retained

typescript/test/
  diagnostics.test.ts              # existing Node test glob; P02 reserved
  host/diagnosticsHost.test.ts      # proposed real-host entrypoint, excluded from Node glob
  host/tsconfig.json                # proposed isolated compilation to temporary output
```

`python/tests/diagnostics/conftest.py` must be thin: `tmp_path`, `monkeypatch`, typed test builders; `python/tests/conftest.py` owns import bootstrap shared with original tests. Avoid import of production Frappe code. No custom pytest plugin, xdist, snapshot framework, Hypothesis, pytest-asyncio or Jest requirement. Node test mocks are allowed for port logic, never host certification. Host entrypoint is isolated, not `npm test` replacement. Keep `unittest discover` functioning for original suites; pytest is mandatory for collecting all new parameterized test functions. Existing CI unittest-only step cannot prove new pytest cases have executed; update the test invocation to run pytest once with existing locked test deps, not replace the original coverage with a narrower filter. CI file change is a proposed narrow test-invocation amendment; no CI execution authorized now.

#### 2. Fixture contracts

| Fixture / helper | Ownership and input | Required behavior |
|---|---|---|
| `bench_root(tmp_path)` | conftest: synthetic authorized directory, apps/sites | Use existing FrappeEngine index and actual files; unique path, no actual bench init |
| `schema_bench` | P07 baseline Sales Invoice/Item, Customer, System Settings, Draft Settings, Account, Extra Record | Exact JSON with flags/types/options, sites with verified installed app membership; no guesses from filename |
| `hook_bench` | P08 multi-app hook fixture, symbols, assets, overrides, re-exports | Real static modules and `hooks.py`; sentinel raises if imported, never executed |
| `python_source` | P04/P09 explicit language, exact text and optional verified role | Captured text, code-point expected spans, lexical identities from actual parser |
| `js_source` | P04/P10 explicit client context and synthetic API metadata | Verified global/form binding; unknown path distinct; no JS evaluator |
| `json_source` | P04/P07/P16 ordered strict JSON + eligible embedded units | Preserve duplicate keys, escapes, source maps; no raw string matching |
| `patch_bench` | P11 sectioned/sectionless/missing registration, indexed modules | Original bytes, execution keys incl. suffixes, explicit phase, no patch execution |
| `policy_context` | P06 exact layer inputs and raw revisions | Use parser and policy factory, no direct mutable setting bypass |
| `capture_pair` | P19 source/context A/B with exact digests/generations | Use real capture service, deterministic dependency observation state |
| `candidate_overlay` | P17–P19 closed edit/create plan | Build request-local overlay; live index/cache/files unchanged |
| `upstream_case` | P21-H original path, bytes, marker line, selector | Materialize in temp authorized root, separate actual path from logical oracle path, never import fixtures |
| `transport_session` | P20 real server subprocess/HTTP fixture | Actual handshake, initialize, scoped session IDs, cleanup and capture logs |
| `controlled_worker` | P03/P19/P20 events/barriers and injected clock where approved | Block actual worker at known boundary; assert ordering without sleep-based assumptions |
| `scale_index` | P06/P09/P10/P13–P20 synthetic 100 apps × 1,000 files | Reuse a generated bounded fixture, counters for affected reads/parses/queue edges; separate P11 patch scale (100,000 indexed patches); P22 times independently |

Function-scoped mutable fixtures. Session-scoped upstream raw bytes, read-only registry declarations and immutable test case definitions allowed. Recreate mutable engine/store/temp roots per case or explicitly reset and verify all state. Never share live mutable snapshots across parallel tests. For repeated operation-count families reuse same generator and parameterized fixture; avoid 100k on every small unit test. Use deterministic IDs, no external services in synthetic/native tests. Actual runtime verification is separate in B/C. No actual Redis flush, database destruction, unauthorized file reads, network calls or arbitrary analyzed code execution in synthetic tests.

#### 3. Exact assertion and parameter contract

For every branch case: assert selected domain/path/role/version policy and selected BranchRef; compare full result status, exact canonical finding count and surviving BranchRefs, default/effective severity, exact primary/subject/discriminator and suppression spans, related locations and typed reason/fields; ensure absent/unknown and negative dependencies distinct; compare branch coverage, raw/surviving counts, and sanitized issues. A negative case asserts the selected branch does not match; independent canonical findings may be expected. A partial case cannot pass merely because result is empty. Use exact half-open code-point offsets independently calculated from original fixture text by explicit unique markers/expected substrings; strip markers before parsing; never derive expected ranges from detector output. For duplicate lexemes specify occurrence index. Transport expected UTF-16 offsets independently compute by counting UTF-16 code units on original text; do not re-use production converter to calculate expected result. Include astral/CRLF/escape cases where previously required.

Test the real shared parsers and ValidationService at least once for each recipe/domain; pure rule tests may inject closed typed facts to isolate complex logic but cannot certify parser or integration behavior. No synthetic RawMatch-only test satisfies an actual detector obligation. For overlapping branches execute native-only, upstream-only, both and neither where applicable; check suppression each direction and independent diagnoses. Use existing P06 selection fixtures; mandatory syntax cannot be disabled, downgraded or suppressed. Rule failure/unsupported grammar must show explicit incomplete/failed coverage. For action case, assert exact ActionId, surviving EvidenceRef, closed choice schema, typed reason, risk, exact edits + expected text, plan digest/currentness, rejection/no writes, prospective neutral validation and postconditions; full host behavior separately. Assertions for blocked host are distinct from actual supported tests. Parameterize only approved branch examples and predicate alternatives; do not add exhaustive Cartesian product. Existing named test requirements remain authoritative even when one physical function covers multiple IDs.

#### 4. Traceability and collection

D–F provide exact 1,011 family IDs and allocated test nodes linked to the full approved scenario rows. G gives earlier named infrastructure contracts and original regression declarations. H gives exact branch/selector/domain/profile keys; I gives each action's required pair. During implementation build `fixtures/cases.json` with one entry per stable family and additional early references; never manufacture entries for nonexistent tests. P24 must carry these approved source assertions into final agent deliverable, not leave links to discarded planning docs. Keep the fixture manifest independent of production registry so a deleted declaration cannot silently delete its expectation. Example schema (strict closed keys, JSON file UTF-8):

```json
{"schema":1,"families":[{"id":"P18-T003","nodes":[{"runner":"pytest","node":"python/tests/diagnostics/test_fix_local.py::test_p18_t003","parameters":["valid-child-field"]}],"branches":[{"rule_id":"FR-DT-002","branch":"python-reference"}],"actions":["frappe.fix.replace-field"],"requires":[]}]}
```

This example is illustrative; actual branch binding must come from P18-B/P18-A and exact case context. `requires` uses closed gate names `native`, `oracle`, `framework`, `host`, `scale`, `package`; actual source and version context in separate result manifest. Stable param IDs use explicit slugs, e.g. `P07-T01[alias]`, never dynamic memory addresses. For TS, `node` is exact test title including family ID; where approved name is camelCase retain it in title after family ID. Earlier non-numbered cases use exact `P03/<path>::<name>` etc. For P20 multi-owner rows require both Python and TS/protocol nodes as applicable; no counting both as extra families. New `verify_traceability.py` reads only approved expected manifest and actual pytest collection/test result/Node report/oracle/runtime/host result artifacts; compare set membership, no duplicate family IDs, missing parameter IDs, exact branch/action/selector counts; validate every node was collected and actually executed for its required gate. Reject skips, empty tests, swallowed errors, fabricated pass or unmatched case ids. Use pytest `--collect-only -q`, `--junitxml` and Node `--test-reporter=tap` with exact names; normalize module prefix, parameter bracket and class names, not substring matching. For collection records use explicit mapping of `pytest` node IDs to JUnit `classname`/`name` and fail on ambiguity. Keep raw logs, no relying on terminal summary. Result status values NOT_RUN, PASS, FAIL, BLOCKED, NOT_APPLICABLE (only explicit approved scope); don't merge environment variants. Check all 127 branch records have real positive/negative (and where contract requires unknown) case IDs; all 55 actions both positive-plan and rejection cases; 50 selectors exact mapping, no invented branches. Check original suites count and test identities against G, preserve modified assertions via approved migration mapping. Do not automatically rewrite expected manifests from collected output.

#### 5. Deterministic concurrency and regression

For P03/P19/P20 races use barriers before/after capture, lookup, publication, conditional SQLite write, overlay creation, worker exit and host dispatch. Release A only after B has observed new revision; assert stale A never publishes or writes, B current and exact source/context. Test A→B→A and journal overflow. Use real SQLite in temp directory (fresh v7 schema, seed old v6 row only to verify rebuild; no migration/fallback). Test close/reopen and identical bytes with different document instance. Instrument actual calls, not only counters set by test. Check bounded worker queue and shared admission with real worker ownership until exit; event timeouts are watchdogs, not ordering. `pytest` full suite runs sequentially by default; user-controlled parallel Docker workers may partition independent corpora only with separate temp paths/cache and shared resource accounting in performance tests. No triple rerun or blanket environment mutation.

Original regression inventories in G and P02-B remain authoritative: retain schema/bench/explorer/completion/hover/signature/navigation/semantic tokens, skills packaging, security and MCP tools, independent scaffold, terminal commands, test explorer and log-streamer behavior. Only approved diagnostic-ID/message/evidence, version/policy and patch/guarded action changes may alter assertions. Preserve fixtures and existing unrelated code. Collect and run original suites on baseline before implementation when authorized; compare to final candidate and record genuine preexisting failures separately, never waive a new regression. No baseline execution here.

#### P21-B-rule-parity-and-runtime-contracts — operative technical contract

#### 1. Exact oracle inputs and result model

Use P21-H's exact copy of every YAML file, original Python/JS fixture, license and Makefile; original supplied archive revision 81a6e3d47a328249e8ddf04c586e493dd5553002. Source snapshot is pinned, CLI version is not supplied: upstream CI runs `pip install semgrep` unpinned. Do not use that command for acceptance. Select an explicit compatible Semgrep version and record full installed version/lock and executable digest before the oracle run in an isolated test environment; user/P22 must approve actual pin. No network dependency in normal/native validation or VSIX. Oracle output is development verification evidence only. Run original Makefile's validate/test flags exactly in materialized root, then collect machine-readable matches via a separate scan per YAML/path suite; do not treat annotation as executable truth. Compare original selector and intended occurrence. CLI crashes, parsing errors, skipped targets, missing dependencies, path exclusion and unsupported grammar are distinct from no match. Never execute fixture functions. Use exact original bytes for oracle; if native fixture needs explicit imports/schema/form metadata, keep separate adaptation source with raw-span mapping and report context delta. Preserve original path case and separator semantics; for path-specific rules create verified path variants (including original excluded path) in isolated synthetic bench. No automatic broadening to make oracle or fixtures pass.

Record `selector`, YAML digest, fixture path and digest, marker line, target occurrence span, oracle matched/clean/excluded/failed, native canonical branch and actual status, expected native predicate, approved deviation reference, and result. Oracle JSON range is a tool-specific location; map it independently to occurrence, not same raw column as native. Do not compare aggregate total findings or entire messages. Native default severity is canonical, not raw Semgrep severity. A discrepancy is accepted only if explicitly approved in P07–P16 and exact test asserts intended behavior; otherwise fail parity gate. Record annotation-vs-oracle mismatch, not rewrite original fixture. TODO from upstream `--test-ignore-todo` reference-only.

#### 2. Mandatory original fixture inventory

| Source group | Positive | Negative | Required families |
|---|---:|---:|---|
| Code quality | 2 | 13 | P12-T01/T24 and P12 acceptance |
| Correctness | 30 | 25 | P13-T76, reuse P07/P08/P10 cases |
| Hooks/reports | 4 | 5 | P14-T32 (reuse P08 hook cases) |
| Security | 15 | 14 | P15-T71 |
| Translation/UX | 35 | 23 | P16-T72 |
| Total | 86 | 80 | 166 annotated cases, 1 TODO excluded |

All 50 selectors are enumerated in H with their actual annotated case counts. For a selector with no fixture, use the corresponding approved P07–P16 positive/negative and exclusion examples, materialize exact authorized source/path and compare pinned oracle on representable upstream cases; do not invent requirements beyond approved semantics. Some selectors apply across domains: run each of the 58 exact branch-selector assignments; embedded JSON branch uses approved host allowlist, raw YAML may match arbitrary JSON. Assert correct branch-specific applicability and no duplicate detector. For Python/JS source tests add real lexical binding context, not a bypass of analyzer. For system branches (not upstream) test `test_system.py::test_mandatory_syntax_domains` parameterized with four exact P06 branches, clean+confirmed syntax error+unsupported grammar+recovery+disabled/suppressed config; strict patch grammar errors remain PT-004. Core advisory P19-T75 plus P19-T49. These consolidate existing mandatory requirements, not extra canonical rules.

#### 3. Approved parity refinements and required differential expectations

| Scope | Native intended expectation (not measured) | Source contract |
|---|---|---|
| Single APIs | Metadata-proven Single/normal, exact same-expression/None shapes and list-read exclusions; native reverse write independent | P07-B/C, P13 reuse |
| Hook override/lifecycle | Verified role and structural assignment; actual after_save lifecycle method not arbitrary textual definition | P08-B/C, P14 reuse |
| Code quality | Sole ordinary args variants; actual builtin/helper identity; explicit argument arity; standalone ignored permission return, any explicit throw excluded | P12-A/B |
| Site state, cache and mutation | Eager execution ownership; verified cache binding; same receiver/field/value and all-path persistence, bounded same-class helper; structural review for documented asymmetric exclusions | P13-A/B |
| Child-table loop | Same table or approved structural review for uncertain removal; different table/list copy excluded | P13-B |
| Dict keys/order | Literal Python equality incl. numeric/bool, pair-collection form; query ordering final positional enum | P13-B |
| Commit/enqueue | Upstream try/patch/demo exclusions not applied to native commit; explicit enqueue_after_commit excludes TX-003 even false | P13-A |
| Realtime / monkey patch / test endpoint | Explicit scope keyword exclusion is not proof of security; six attribute-depth variants; original test-whitelist fixture path excluded, relocated intended cases tested | P13-B/C/D |
| Global cur_frm / debounce | Lexical global and actual nested invocation; preserve P10 no version gate and merged selector | P10-B/C, P13-C |
| Report paths | RP-001 broad path scope and constructor/literal variants; RP-002 direct filter ownership, computed constant and lexical translator; metadata required only for guarded action | P14-A/B |
| Security review | Actual lexical identity for open/eval/exec/Frappe APIs, not exploitability/taint proof; structural role All across JSON | P15-A |
| Exception format | Actual caught binding, individual unconverted arguments, converted sibling does not hide remaining | P15-A |
| SQL | Unique reaching assignments; assigned multisql extension; upstream direct format vs independent native percent/concat, path exclusion branch-local | P15-B, P09-B |
| Endpoint annotations/guest | Named variadics included, self/cls excluded; guest exposure independent of safeguards | P15-B |
| HTTP methods and timing | Exact safe method tokens, explicit unknown partial, true deferred flag exception only with not-now, TX-003 distinct | P15-B |
| Translation | Exact empty/placeholder keys/arity, ASCII whitespace, actual continuation tokens, unique reaching formatting origins, static JS backtick upstream only | P16-A/B |
| Embedded JS/UX | Approved JSON contexts only; no Server Script/Jinja/arbitrary string; raw title independent, exact microtemplate exception asymmetry, verified form button | P16-A/B/C |

Use full exact rule-specific exclusions and parameter expectations from the linked specifications, not this summary as a replacement. P12-B/P13-D/P14-B/P15-C/P16-C specify original annotation mappings. A later discovered unapproved difference is a P23 change-control finding, not a test adjustment. No claim of exact parity until executed.

#### 4. Pinned Frappe runtime contract matrix

Actual repository includes versioned registry metadata, not a complete Frappe runtime or immutable supported-release list. P11 inspected v14–v16 branch heads; they do not certify release commits. Synthetic v17/v18 deltas in P09/P10 test version algebra only, not real releases. Verify every runtime contract against exact supported major/minor/release/commit decided in P22 and owner-approved support matrix. At minimum exercise v15/v16 where extension dev instructions explicitly support them; v14 only if retained in supported contract set; older/unknown versions test unavailable/clamped semantics without invented equivalence. A version without evidence keeps version-dependent transform unavailable. Preserve independent structural diagnostics. Runtime proof fixture records `contract_id`, Frappe commit, version, Python exact version, installed app order, database backend/version, client source digest/host version where relevant, signature and source location hashes, actual probe case/result, and fixture/environment hash. No latest fallback. Static reading of runtime source is evidence of source implementation, not execution proof; execute safe isolated probe only after separate authorization. Disposable synthetic test app/site, no customer data; never run analyzed fixture code or destructive DB/Redis operations. Probe dangerous APIs via intercepted trusted test harness and assert dispatch/transaction routing without actual destructive operations. A mock alone cannot certify runtime equivalence; use real framework functions on temporary harmless data for permitted behavior, plus source contract evidence. Scope exceptions explicitly.

| Contract ID | Required runtime cases | Dependent family/contracts |
|---|---|---|
| R01 | Python grammar accepted/rejected syntax and Parso support; actual Python 3.11–3.14 relevant combinations | P04, P05, P22 |
| R02 | DocType flags/Single read/write scalar return, list/map overloads, child metadata, get_doc dict vs kwargs | P07, P12 QL-003, P18 single/get-doc |
| R03 | Hook signatures, lifecycle events, scheduler modes, effective controller overrides/mixins order and private overrides, static re-export meaning | P08, P09, P10, P14, P18 |
| R04 | Python API availability/deprecation/keyword replacements, forwarding mappings vs framework kwargs, enqueue job args | P09, P18; exact release metadata |
| R05 | JS frappe.call/xcall/frm.call positional and options overloads, controller dispatch, app_uses_json lookup only, forwarded keys and args | P10, P18; actual client and Python endpoint |
| R06 | Patch registration formats, sections, exact execution key suffix, inline execute grammar, finally/continuation uncertainties, zero-arg execute invocation | P11, P18; disposable site or source-only pending |
| R07 | Fixture doctype/dt precedence and filters/or_filters semantics, empty collections vs RHS | P11, P18 |
| R08 | in_list vs includes; builtin dict construction evaluation/overload; permission throw semantics | P12, P18 |
| R09 | Lifecycle persistence and db_set/save value identity, commit and enqueue timing, cache/local proxy, query builder ordering | P13, P18; harmless fixture docs/intercept side effects |
| R10 | Report Select option labels/values, saved/default filter serialization and actual report server payload | P14, P18; real client control |
| R11 | SQL value parameter binding (per supported DB dialect), format escaping and argument mapping, no identifier rewriting | P09/P15, P18; read-only harmless query |
| R12 | Whitelist decorator forms, annotation conversion, rate-limiter identity and signature, guest handling, safe HTTP method defaults and timing flags, test-only decorator | P15, P18; isolated endpoint, no public exposure |
| R13 | Translation format placeholders, literal escaping/whitespace, Python/JS evaluation order, label return semantics and embedded JSON source | P16, P18; synthetic catalogue, no mutation of customer translations |
| R14 | All three Fix All semantic-equivalence certificates (API/hook/keyword) including negative incompatible version or shape | P17/P18; no action enabled on missing certificate |

Each R ID is a verification checklist grouping existing obligations, not a new rule/test-family count. For each exact supported version and operation, test positive compatible shape and explicit negative unsafe shape already specified in P07–P18. Record actual method signature and source dispatch plus runtime outputs before/after reviewed candidate. If a proposed conversion is not equivalent, block it; no alternative inferred from registry text. If contract is genuinely unsupported, record why and obtain explicit owner decision on original requested functionality. P21 does not choose exact release commits without verified supported matrix; P22/P24 must include approved pins and reproducible fixture provisioning before release. No actual runtime or oracle tests executed here.

#### CR22 — Correction-specific acceptance subcases

C24–C30 exact native/host-mapped evidence and provider proofs, original upstream bytes unchanged; C28 native context harness distinct from original bare frm; no executed parity claim.

#### P21-G-infrastructure-and-regression-inventory — operative technical contract

#### 1. P03–P05 named infrastructure obligations

| Test node | Source contract |
|---|---|
| `python/tests/diagnostics/test_service.py::test_capture_pins_registry_and_site` | P03-A-request-lifecycle-and-concurrency L153 |
| `python/tests/diagnostics/test_service.py::test_index_digest_mismatch_is_stale` | P03-A-request-lifecycle-and-concurrency L154 |
| `python/tests/diagnostics/test_service.py::test_document_snapshot_must_match_registered_buffer` | P03-A-request-lifecycle-and-concurrency L155 |
| `python/tests/diagnostics/test_service.py::test_snippet_without_bench_can_run_structural_rules` | P03-A-request-lifecycle-and-concurrency L156 |
| `python/tests/diagnostics/test_service.py::test_missing_site_metadata_not_proof_of_installation` | P03-A-request-lifecycle-and-concurrency L157 |
| `python/tests/diagnostics/test_service.py::test_parallel_views_do_not_leak_dependencies` | P03-A-request-lifecycle-and-concurrency L158 |
| `python/tests/diagnostics/test_service.py::test_shared_snapshot_not_mutated` | P03-A-request-lifecycle-and-concurrency L159 |
| `python/tests/diagnostics/test_runner.py::test_failed_fact_skips_only_dependent_rules` | P03-A-request-lifecycle-and-concurrency L160 |
| `python/tests/diagnostics/test_lsp_diagnostics.py::test_late_worker_cannot_overwrite_newer_document` | P03-A-request-lifecycle-and-concurrency L161 |
| `python/tests/diagnostics/test_lsp_diagnostics.py::test_site_or_policy_switch_invalidates_pending_result` | P03-A-request-lifecycle-and-concurrency L162 |
| `python/tests/diagnostics/test_lsp_diagnostics.py::test_close_delete_disable_shutdown_drop_pending_work` | P03-A-request-lifecycle-and-concurrency L163 |
| `python/tests/diagnostics/test_lsp_diagnostics.py::test_workspace_job_cannot_overwrite_open_buffer` | P03-A-request-lifecycle-and-concurrency L164 |
| `python/tests/diagnostics/test_lsp_diagnostics.py::test_partial_and_failure_not_reported_as_clean` | P03-A-request-lifecycle-and-concurrency L165 |
| `python/tests/diagnostics/test_cache.py::test_noncomplete_and_external_unstable_results_not_persisted` | P03-A-request-lifecycle-and-concurrency L166 |
| `python/tests/diagnostics/test_cache.py::test_delayed_write_cannot_resurrect_invalidated_record` | P03-A-request-lifecycle-and-concurrency L167 |
| `python/tests/diagnostics/test_cache.py::test_negative_lookup_dependency_revalidated` | P03-A-request-lifecycle-and-concurrency L168 |
| `python/tests/diagnostics/test_mcp_validation.py::test_concurrent_mcp_and_lsp_use_same_rules_without_shared_mutable_context` | P03-A-request-lifecycle-and-concurrency L169 |
| `python/tests/diagnostics/test_mcp_validation.py::test_rejected_path_and_internal_error_are_sanitized` | P03-A-request-lifecycle-and-concurrency L170 |
| `python/tests/diagnostics/test_service.py::test_file_and_document_use_same_pipeline` | P03-diagnostics-architecture L174 |
| `python/tests/diagnostics/test_service.py::test_snippet_requires_explicit_supported_language` | P03-diagnostics-architecture L175 |
| `python/tests/diagnostics/test_service.py::test_denied_path_never_reaches_parser` | P03-diagnostics-architecture L176 |
| `python/tests/diagnostics/test_service.py::test_shared_fact_provider_runs_once` | P03-diagnostics-architecture L177 |
| `python/tests/diagnostics/test_service.py::test_unknown_metadata_is_not_missing` | P03-diagnostics-architecture L178 |
| `python/tests/diagnostics/test_service.py::test_status_distinguishes_errors_from_failure` | P03-diagnostics-architecture L179 |
| `python/tests/diagnostics/test_runner.py::test_independent_rule_survives_rule_exception` | P03-diagnostics-architecture L180 |
| `python/tests/diagnostics/test_runner.py::test_cancellation_stops_additional_rules` | P03-diagnostics-architecture L181 |
| `python/tests/diagnostics/test_service.py::test_context_releases_dependency_scope_after_exception` | P03-diagnostics-architecture L182 |
| `python/tests/diagnostics/test_mcp_validation.py::test_mcp_reads_source_once_and_reports_actual_origin` | P03-diagnostics-architecture L183 |
| `python/tests/diagnostics/test_lsp_diagnostics.py::test_lsp_and_mcp_equal_context_parity` | P03-diagnostics-architecture L184 |
| `python/tests/diagnostics/test_fix_planner.py::test_planning_has_no_workspace_side_effects` | P03-diagnostics-architecture L185 |
| `python/tests/diagnostics/test_spans.py::test_astral_crlf_utf8_utf16_roundtrip` | P04-A-python-and-source-coordinates L85 |
| `python/tests/diagnostics/test_spans.py::test_empty_eof_and_trailing_newline` | P04-A-python-and-source-coordinates L86 |
| `python/tests/diagnostics/test_spans.py::test_multiline_span_preserves_raw_text` | P04-A-python-and-source-coordinates L86 |
| `python/tests/diagnostics/test_spans.py::test_combining_mark_tab_and_lone_cr` | P04-A-python-and-source-coordinates L86 |
| `python/tests/diagnostics/test_spans.py::test_invalid_span_never_clamped` | P04-A-python-and-source-coordinates L86 |
| `python/tests/diagnostics/test_spans.py::test_unpaired_surrogate_rejected` | P04-A-python-and-source-coordinates L86 |
| `python/tests/diagnostics/test_facts_python.py::test_all_call_trailers_and_ordered_args` | P04-A-python-and-source-coordinates L87 |
| `python/tests/diagnostics/test_facts_python.py::test_function_owner_excludes_nested_and_defaults` | P04-A-python-and-source-coordinates L88 |
| `python/tests/diagnostics/test_facts_python.py::test_signature_kinds_and_exact_ranges` | P04-A-python-and-source-coordinates L89 |
| `python/tests/diagnostics/test_facts_python.py::test_alias_shadow_and_forward_local` | P04-A-python-and-source-coordinates L90 |
| `python/tests/diagnostics/test_facts_python.py::test_nonlocal_global_class_and_comprehension` | P04-A-python-and-source-coordinates L90 |
| `python/tests/diagnostics/test_facts_python.py::test_branch_join_unknown_and_mutable_alias_escape` | P04-A-python-and-source-coordinates L90 |
| `python/tests/diagnostics/test_facts_python.py::test_dict_entries_duplicate_and_unpack` | P04-A-python-and-source-coordinates L91 |
| `python/tests/diagnostics/test_facts_python.py::test_format_parts_conversion_and_nested_spec` | P04-A-python-and-source-coordinates L91 |
| `python/tests/diagnostics/test_facts_python.py::test_comment_trivia_not_strings` | P04-A-python-and-source-coordinates L91 |
| `python/tests/diagnostics/test_facts_python.py::test_recovered_region_blocks_fix_evidence` | P04-A-python-and-source-coordinates L92 |
| `python/tests/diagnostics/test_facts_python.py::test_unsupported_grammar_no_substitution` | P04-A-python-and-source-coordinates L92 |
| `python/tests/diagnostics/test_facts_python.py::test_valid_syntax_unsupported_structure_is_partial` | P04-A-python-and-source-coordinates L92 |
| `python/tests/diagnostics/test_facts_python.py::test_one_tree_across_index_editor_and_diagnostics` | P04-A-python-and-source-coordinates L92 |
| `python/tests/diagnostics/test_facts_python.py::test_registry_change_reuses_structural_tree` | P04-A-python-and-source-coordinates L93 |
| `python/tests/diagnostics/test_facts_python.py::test_cancel_and_budget_marks_affected_coverage` | P04-A-python-and-source-coordinates L93 |
| `python/tests/diagnostics/test_facts_javascript.py::test_calls_on_call_results_and_optional_chain` | P04-B-javascript-analysis L72 |
| `python/tests/diagnostics/test_facts_javascript.py::test_js_hoisting_tdz_and_block_shadow` | P04-B-javascript-analysis L73 |
| `python/tests/diagnostics/test_facts_javascript.py::test_import_destructure_and_reassignment` | P04-B-javascript-analysis L74 |
| `python/tests/diagnostics/test_facts_javascript.py::test_form_binding_identity_and_nested_shadow` | P04-B-javascript-analysis L75 |
| `python/tests/diagnostics/test_facts_javascript.py::test_template_segments_nested_escapes_and_tag` | P04-B-javascript-analysis L76 |
| `python/tests/diagnostics/test_facts_javascript.py::test_regex_division_and_comment_tokens` | P04-B-javascript-analysis L77 |
| `python/tests/diagnostics/test_facts_javascript.py::test_object_members_spreads_duplicates_and_computed` | P04-B-javascript-analysis L78 |
| `python/tests/diagnostics/test_facts_javascript.py::test_recovery_uses_proven_siblings_only` | P04-B-javascript-analysis L79 |
| `python/tests/diagnostics/test_facts_javascript.py::test_unicode_byte_ranges_roundtrip` | P04-B-javascript-analysis L80 |
| `python/tests/diagnostics/test_facts_javascript.py::test_one_js_tree_per_revision_across_consumers` | P04-B-javascript-analysis L81 |
| `python/tests/diagnostics/test_facts_javascript.py::test_concurrent_parser_isolation_and_cache_bound` | P04-B-javascript-analysis L82 |
| `python/tests/diagnostics/test_facts_json.py::test_nested_members_duplicate_keys_and_exact_ranges` | P04-C-json-patches-hooks-translations L87 |
| `python/tests/diagnostics/test_facts_json.py::test_strict_json_rejects_comments_trailing_comma_nonfinite` | P04-C-json-patches-hooks-translations L88 |
| `python/tests/diagnostics/test_facts_json.py::test_invalid_escape_and_eof` | P04-C-json-patches-hooks-translations L88 |
| `python/tests/diagnostics/test_facts_json.py::test_bounded_depth_and_cancellation` | P04-C-json-patches-hooks-translations L88 |
| `python/tests/diagnostics/test_facts_json.py::test_embedded_allowlist_rejects_arbitrary_string` | P04-C-json-patches-hooks-translations L89 |
| `python/tests/diagnostics/test_facts_json.py::test_eval_field_and_property_setter_context` | P04-C-json-patches-hooks-translations L89 |
| `python/tests/diagnostics/test_facts_json.py::test_client_script_record_and_unknown_owner` | P04-C-json-patches-hooks-translations L89 |
| `python/tests/diagnostics/test_facts_json.py::test_fetch_from_is_reference_not_js` | P04-C-json-patches-hooks-translations L89 |
| `python/tests/diagnostics/test_facts_json.py::test_embedded_escape_astral_and_synthetic_span_mapping` | P04-C-json-patches-hooks-translations L90 |
| `python/tests/diagnostics/test_facts_json.py::test_invalid_surrogate_no_embedded_analysis` | P04-C-json-patches-hooks-translations L90 |
| `python/tests/diagnostics/test_facts_json.py::test_distinct_units_share_selected_js_parser` | P04-C-json-patches-hooks-translations L90 |
| `python/tests/diagnostics/test_facts_patches.py::test_order_duplicates_sections_and_comments` | P04-C-json-patches-hooks-translations L91 |
| `python/tests/diagnostics/test_facts_patches.py::test_entries_before_section_and_repeated_unknown_headers` | P04-C-json-patches-hooks-translations L91 |
| `python/tests/diagnostics/test_facts_patches.py::test_execute_opaque_not_run` | P04-C-json-patches-hooks-translations L91 |
| `python/tests/diagnostics/test_facts_patches.py::test_crlf_and_eof_ranges` | P04-C-json-patches-hooks-translations L91 |
| `python/tests/diagnostics/test_facts_patches.py::test_missing_vs_empty_vs_unknown` | P04-C-json-patches-hooks-translations L91 |
| `python/tests/diagnostics/test_facts_patches.py::test_live_overlay_and_dependency_capture` | P04-C-json-patches-hooks-translations L91 |
| `python/tests/diagnostics/test_facts_hooks.py::test_static_assignment_and_nested_key_provenance` | P04-C-json-patches-hooks-translations L92 |
| `python/tests/diagnostics/test_facts_hooks.py::test_opaque_hook_is_not_absent` | P04-C-json-patches-hooks-translations L92 |
| `python/tests/diagnostics/test_facts_hooks.py::test_external_registration_uses_own_identity` | P04-C-json-patches-hooks-translations L92 |
| `python/tests/diagnostics/test_facts_hooks.py::test_shared_cst_and_static_evaluator_once` | P04-C-json-patches-hooks-translations L92 |
| `python/tests/diagnostics/test_facts_hooks.py::test_symbol_signature_and_negative_dependency` | P04-C-json-patches-hooks-translations L92 |
| `python/tests/diagnostics/test_facts_translations.py::test_python_percent_format_fstring_concat` | P04-C-json-patches-hooks-translations L93 |
| `python/tests/diagnostics/test_facts_translations.py::test_assigned_value_shadow_and_branch_unknown` | P04-C-json-patches-hooks-translations L93 |
| `python/tests/diagnostics/test_facts_translations.py::test_js_templates_tagged_escapes_and_concat` | P04-C-json-patches-hooks-translations L93 |
| `python/tests/diagnostics/test_facts_translations.py::test_placeholders_escaped_and_named` | P04-C-json-patches-hooks-translations L93 |
| `python/tests/diagnostics/test_facts_translations.py::test_message_argument_spans_and_raw_binding` | P04-C-json-patches-hooks-translations L93 |
| `python/tests/diagnostics/test_facts_translations.py::test_embedded_translation_spans_map_to_json` | P04-C-json-patches-hooks-translations L93 |
| `python/tests/diagnostics/test_facts_translations.py::test_translation_provider_does_not_reparse` | P04-C-json-patches-hooks-translations L93 |
| `python/tests/diagnostics/test_registry.py::test_production_catalogue_exact` | P05-C-runner-coverage-and-acceptance L142 |
| `python/tests/diagnostics/test_registry.py::test_duplicate_rule_id_rejected` | P05-C-runner-coverage-and-acceptance L143 |
| `python/tests/diagnostics/test_registry.py::test_duplicate_branch_rejected` | P05-C-runner-coverage-and-acceptance L144 |
| `python/tests/diagnostics/test_registry.py::test_invalid_id_and_unknown_lookup` | P05-C-runner-coverage-and-acceptance L145 |
| `python/tests/diagnostics/test_registry.py::test_capability_domain_and_cycle_rejected` | P05-C-runner-coverage-and-acceptance L146 |
| `python/tests/diagnostics/test_registry.py::test_evidence_schema_and_mandatory_validation` | P05-C-runner-coverage-and-acceptance L147 |
| `python/tests/diagnostics/test_registry.py::test_upstream_selectors_are_not_lookup_aliases` | P05-C-runner-coverage-and-acceptance L148 |
| `python/tests/diagnostics/test_registry.py::test_registry_order_independent_of_input_order` | P05-C-runner-coverage-and-acceptance L149 |
| `python/tests/diagnostics/test_runner.py::test_selection_complete_and_exact` | P05-C-runner-coverage-and-acceptance L150 |
| `python/tests/diagnostics/test_runner.py::test_disabled_branch_no_provider_work` | P05-C-runner-coverage-and-acceptance L151 |
| `python/tests/diagnostics/test_runner.py::test_shared_fact_prepared_once` | P05-C-runner-coverage-and-acceptance L152 |
| `python/tests/diagnostics/test_runner.py::test_rule_invoked_once_for_multiple_branches` | P05-C-runner-coverage-and-acceptance L153 |
| `python/tests/diagnostics/test_runner.py::test_ineligible_embedded_units` | P05-C-runner-coverage-and-acceptance L154 |
| `python/tests/diagnostics/test_runner.py::test_unknown_path_applicability` | P05-C-runner-coverage-and-acceptance L155 |
| `python/tests/diagnostics/test_runner.py::test_complete_empty_provider` | P05-C-runner-coverage-and-acceptance L156 |
| `python/tests/diagnostics/test_runner.py::test_unavailable_provider_no_fallback` | P05-C-runner-coverage-and-acceptance L157 |
| `python/tests/diagnostics/test_runner.py::test_partial_provider_preserves_proven_match` | P05-C-runner-coverage-and-acceptance L158 |
| `python/tests/diagnostics/test_runner.py::test_partial_provider_does_not_claim_clean` | P05-C-runner-coverage-and-acceptance L159 |
| `python/tests/diagnostics/test_runner.py::test_unknown_metadata_is_not_missing` | P05-C-runner-coverage-and-acceptance L160 |
| `python/tests/diagnostics/test_runner.py::test_rule_failure_discards_only_its_invocation` | P05-C-runner-coverage-and-acceptance L161 |
| `python/tests/diagnostics/test_runner.py::test_invalid_branch_output_isolated` | P05-C-runner-coverage-and-acceptance L162 |
| `python/tests/diagnostics/test_runner.py::test_wrong_branch_ownership_rejected` | P05-C-runner-coverage-and-acceptance L163 |
| `python/tests/diagnostics/test_runner.py::test_invalid_evidence_field_types_rejected` | P05-C-runner-coverage-and-acceptance L164 |
| `python/tests/diagnostics/test_runner.py::test_exact_unicode_subject_spans` | P05-C-runner-coverage-and-acceptance L165 |
| `python/tests/diagnostics/test_runner.py::test_cancellation_during_provider_and_detector` | P05-C-runner-coverage-and-acceptance L166 |
| `python/tests/diagnostics/test_runner.py::test_dependency_observations_survive_unknown_and_failure` | P05-C-runner-coverage-and-acceptance L167 |
| `python/tests/diagnostics/test_runner.py::test_deterministic_raw_order` | P05-C-runner-coverage-and-acceptance L168 |
| `python/tests/diagnostics/test_policy.py::test_same_subject_two_branches_one_finding` | P05-C-runner-coverage-and-acceptance L169 |
| `python/tests/diagnostics/test_policy.py::test_upstream_suppression_does_not_erase_native_branch` | P05-C-runner-coverage-and-acceptance L170 |
| `python/tests/diagnostics/test_policy.py::test_distinct_concerns_at_same_span_preserved` | P05-C-runner-coverage-and-acceptance L171 |
| `python/tests/diagnostics/test_policy.py::test_coverage_preserved_after_suppression` | P05-C-runner-coverage-and-acceptance L172 |
| `python/tests/diagnostics/test_service.py::test_authorization_denial_ignores_disabled_settings` | P05-C-runner-coverage-and-acceptance L173 |
| `python/tests/diagnostics/test_service.py::test_read_failure_not_clean` | P05-C-runner-coverage-and-acceptance L174 |
| `python/tests/diagnostics/test_service.py::test_syntax_mandatory_recovered_coverage` | P05-C-runner-coverage-and-acceptance L175 |
| `python/tests/diagnostics/test_service.py::test_unsupported_grammar_is_incomplete_not_syntax_error` | P05-C-runner-coverage-and-acceptance L176 |
| `python/tests/diagnostics/test_service.py::test_stale_after_policy_discards_results` | P05-C-runner-coverage-and-acceptance L177 |
| `python/tests/diagnostics/test_service.py::test_concurrent_requests_do_not_share_mutable_context` | P05-C-runner-coverage-and-acceptance L178 |
| `python/tests/diagnostics/test_service.py::test_complete_status_does_not_mean_no_findings` | P05-C-runner-coverage-and-acceptance L179 |
| `python/tests/diagnostics/test_service.py::test_fact_dag_rejects_cycles` | P04-analysis-context-and-parsers L119 |
| `python/tests/diagnostics/test_service.py::test_provider_memoizes_partial_and_failure` | P04-analysis-context-and-parsers L119 |
| `python/tests/diagnostics/test_service.py::test_independent_provider_survives_failure` | P04-analysis-context-and-parsers L119 |
| `python/tests/diagnostics/test_service.py::test_fact_lookup_cancellation_releases_context` | P04-analysis-context-and-parsers L119 |
| `python/tests/diagnostics/test_service.py::test_snippet_path_role_is_not_inferred` | P04-analysis-context-and-parsers L119 |
| `python/tests/diagnostics/test_service.py::test_same_capture_reuses_prepared_source` | P04-analysis-context-and-parsers L119 |

#### 2. Existing regression test declarations

Preserve every existing test body/assertion unless a specifically approved diagnostic migration changes its expectation. Full original suites are the regression baseline; no pruning by name. For each changed expectation cite P02-B and the later rule/action contract. Retain helper setup, teardown, parameterization and skip conditions; a changed skip is not approval.

| Existing test source | SHA-256 | Named test declarations |
|---|---|---:|
| `python/tests/test_bench_engine.py` | `86b2a6af89e742712341a15972e0cbf36113f42330aa019942103e450bf57472` | 16 |
| `python/tests/test_frappe_server.py` | `b71204299c5f0c355edccc3abfd00a01ff662321f51ba2b5db705658c5fdc98f` | 5 |
| `python/tests/test_mcp_server.py` | `add358ef9b2c230bc0449cc59e071a4654f09568cef4ea53e753d084d39a1140` | 8 |
| `python/tests/test_registry_python_tree_and_hooks.py` | `4729d8389593959cad750d8f754a3d7323933450388d4cf4d7b4cec39f8dd2ec` | 5 |
| `python/tests/test_schema_and_validator.py` | `b26ae12dc74123042dbcfba90b555f63976a33f9881494be37fb88a9fab9eba1` | 7 |
| `python/tests/test_semantic_tokens.py` | `29a81015724f3e766af10cfef7a17919cac61b3629c1144eb7a5a316287371ce` | 16 |
| `python/tests/test_server.py` | `7ce58ac769ba61274875b31cabca6d325c905b7dc8cc02da4f76e1f9ad35ebee` | 1 |
| `python/tests/test_skills_and_packaging.py` | `ab50016fb742bab450c86e1bfaec6727d67628448cf061f55c2239332d4d353a` | 5 |
| `python/tests/test_static_analysis.py` | `8ea12b923e71898e355e7ed128af96c472fa63710375aa9930852f370742467b` | 10 |
| `python/tests/test_versioned_registry.py` | `6eaa2c5f6d411248e8b631e97bde5c8bc60b06fd41b61c057b92a2a5411ca5e3` | 23 |
| `typescript/test/dxFeatures.test.ts` | `c1ae47ac7d61432ac92f32d2402faa47473c02347f87e62ef1123223aa434679` | 6 |
| `typescript/test/semanticTokens.test.ts` | `3f4b087782e78aa86a18c93c33557c98c22997e24c494288fded616b6c6881ed` | 9 |
| `typescript/test/semanticTokensProvider.test.ts` | `b309353a32207fccef3adc1aeb602ba7c726310a15a0ed20fd110842557ccbe4` | 3 |
| `typescript/test/skillSync.test.ts` | `f6124408a333b1520e1669418ec98e64db382a3221050843333a2c28c9e69b32` | 3 |

##### `python/tests/test_bench_engine.py`

| Original declared test | Source line |
|---|---:|
| `TestBenchEngine::test_parso_loads_from_bundled_libs` | 46 |
| `TestBenchEngine::test_lsp_server_imports_without_frappe_module` | 64 |
| `TestBenchEngine::test_bench_discovery_and_static_version_without_execution` | 74 |
| `TestBenchEngine::test_sqlite_wal_cache_schema_rebuild_and_pruning` | 112 |
| `TestBenchEngine::test_live_buffer_overlay_and_parser_dto_adapter` | 179 |
| `TestBenchEngine::test_security_denylist_blocks_secrets_traversal_and_symlinks` | 232 |
| `TestBenchEngine::test_copy_on_write_snapshot_concurrency_and_split_revisions` | 262 |
| `TestBenchEngine::test_sync_from_snapshot_noop_and_incremental_reconcile` | 355 |
| `TestBenchEngine::test_site_filtering_keeps_opted_out_apps_indexed` | 404 |
| `TestBenchEngine::test_unified_index_reuses_python_payloads_and_prepares_hooks_on_write` | 452 |
| `TestBenchEngine::test_directory_changes_and_wrapper_edits_patch_only_related_records` | 494 |
| `TestBenchEngine::test_prepared_schema_graph_and_diagnostics_survive_unchanged_reads` | 536 |
| `TestBenchEngine::test_diagnostics_refresh_old_syntax_results_from_sqlite` | 578 |
| `TestBenchEngine::test_metadata_stage_uses_filtered_sqlite_reads_and_site_schemas` | 609 |
| `TestBenchEngine::test_tolerant_cache_deserialization_and_regular_file_read` | 671 |
| `TestBenchEngine::test_sqlite_v2_python_index_sites_patches_and_doctype_graph` | 690 |

##### `python/tests/test_frappe_server.py`

| Original declared test | Source line |
|---|---:|
| `TestPythonCommonLayout::test_resolve_bundle_path_adds_python_and_libs` | 25 |
| `TestPythonCommonLayout::test_tool_server_defaults_and_workspace_routing` | 34 |
| `TestPythonCommonLayout::test_lsp_server_initialize_resolves_bench_location` | 47 |
| `TestPythonCommonLayout::test_base_doc_fields_and_mcp_setting_precedence` | 54 |
| `TestPythonCommonLayout::test_debugpy_path_normalization_validates_package` | 87 |

##### `python/tests/test_mcp_server.py`

| Original declared test | Source line |
|---|---:|
| `TestMcpServerAndBenchBridge::test_streamable_http_security_sessions_and_all_capabilities` | 101 |
| `TestMcpServerAndBenchBridge::test_mcp_stdio_roundtrip_and_ttl_refresh` | 286 |
| `TestMcpServerAndBenchBridge::test_bench_bridge_disabled_by_default_and_mcp_gating` | 363 |
| `TestMcpServerAndBenchBridge::test_bench_bridge_rejects_injection_and_runs_allowlisted` | 388 |
| `TestMcpServerAndBenchBridge::test_origin_validation_session_eviction_and_protocol_version` | 444 |
| `TestMcpServerAndBenchBridge::test_find_refs_custom_field_dynamic_link_and_utf8_cap` | 522 |
| `TestMcpServerAndBenchBridge::test_bench_bridge_env_python_sentinel_and_stdio_execution_flag` | 590 |
| `TestMcpServerAndBenchBridge::test_find_field_usages_explain_permission_chain_and_enriched_hooks` | 648 |

##### `python/tests/test_registry_python_tree_and_hooks.py`

| Original declared test | Source line |
|---|---:|
| `TestRegistryPythonTreeAndHooks::test_registry_method_specs_drive_analyzer_validator_router_and_tokens` | 127 |
| `TestRegistryPythonTreeAndHooks::test_snapshot_builds_full_python_tree_assets_and_live_buffer_overlay` | 186 |
| `TestRegistryPythonTreeAndHooks::test_hooks_validation_unknown_hook_events_scheduler_class_callable_and_assets` | 269 |
| `TestRegistryPythonTreeAndHooks::test_hooks_cursor_context_and_lsp_completions` | 349 |
| `TestRegistryPythonTreeAndHooks::test_trace_direct_and_indirect_get_hooks_doctypes_and_app_differentiation` | 462 |

##### `python/tests/test_schema_and_validator.py`

| Original declared test | Source line |
|---|---:|
| `TestSchemaAndValidator::test_sales_invoice_compression_exceeds_75_percent` | 36 |
| `TestSchemaAndValidator::test_fixtures_and_module_custom_json_precedence` | 167 |
| `TestSchemaAndValidator::test_validator_rules_and_false_positive_guards` | 234 |
| `TestSchemaAndValidator::test_property_setter_allowlist_and_call_enqueue_validation` | 327 |
| `TestSchemaAndValidator::test_schema_merger_cache_invalidates_on_live_fixture_and_hooks` | 381 |
| `TestSchemaAndValidator::test_validator_nested_filters_doctype_column_and_hooks_keys` | 424 |
| `TestSchemaAndValidator::test_n_plus_one_unregistered_patch_suppression_and_js_call_checks` | 477 |

##### `python/tests/test_semantic_tokens.py`

| Original declared test | Source line |
|---|---:|
| `TestSharedAnalysis::test_aliases_and_literals_across_features` | 127 |
| `TestSharedAnalysis::test_shadowed_dynamic_and_unrelated_methods` | 160 |
| `TestSharedAnalysis::test_decorators_and_bound_document` | 191 |
| `TestSharedAnalysis::test_bound_document_method_keeps_original_receiver` | 206 |
| `TestSharedAnalysis::test_one_parse_per_live_revision` | 229 |
| `TestSharedAnalysis::test_registry_change_reuses_syntax_but_rechecks_alias` | 261 |
| `TestSharedAnalysis::test_js_shared_scan_and_scoped_values` | 283 |
| `TestSharedAnalysis::test_js_arrow_shadowing_and_filter_values` | 310 |
| `TestSharedAnalysis::test_form_fields_and_trigger_events` | 328 |
| `TestSharedAnalysis::test_unsaved_schema_fixture_controller_and_hook_updates` | 366 |
| `TestSharedAnalysis::test_controller_and_hook_receivers_are_verified` | 401 |
| `TestSharedAnalysis::test_await_and_positional_orm_arguments` | 417 |
| `TestSharedAnalysis::test_endpoint_lookup_and_size_guards` | 429 |
| `TestFrappeSemanticTokens::test_python_doctype_field_custom_endpoint_and_whitelist_augment` | 448 |
| `TestFrappeSemanticTokens::test_hooks_py_and_js_client_script_tokens` | 524 |
| `TestFrappeSemanticTokens::test_lsp_semantic_tokens_endpoint_contract` | 572 |

##### `python/tests/test_server.py`

| Original declared test | Source line |
|---|---:|
| `TestLspServerEndToEnd::test_lsp_handshake_completion_and_diagnostics` | 49 |

##### `python/tests/test_skills_and_packaging.py`

| Original declared test | Source line |
|---|---:|
| `TestSkillsAndPackaging::test_package_json_chat_skills_and_instructions_exist` | 29 |
| `TestSkillsAndPackaging::test_vscodeignore_keeps_skills_and_excludes_newplan` | 55 |
| `TestSkillsAndPackaging::test_activation_events_and_dependabot_hygiene` | 64 |
| `TestSkillsAndPackaging::test_ci_never_publishes_and_release_only_on_tags` | 74 |
| `TestSkillsAndPackaging::test_restart_command_and_debug_sourcemap_config` | 104 |

##### `python/tests/test_static_analysis.py`

| Original declared test | Source line |
|---|---:|
| `TestStaticAnalysis::test_parso_broken_class_and_half_typed_call_recovery` | 48 |
| `TestStaticAnalysis::test_python_syntax_diagnostics_accept_type_aliases_in_init` | 87 |
| `TestStaticAnalysis::test_js_analyzer_handles_broken_syntax_and_cur_frm` | 109 |
| `TestStaticAnalysis::test_hooks_evaluator_static_and_opaque_fallback` | 125 |
| `TestStaticAnalysis::test_hooks_multi_app_precedence_with_live_bench` | 150 |
| `TestStaticAnalysis::test_dep_inspector_resolves_reexports_without_executing_init` | 182 |
| `TestStaticAnalysis::test_parso_lsp_completion_on_incomplete_line` | 233 |
| `TestStaticAnalysis::test_broken_syntax_fuzz_never_raises` | 272 |
| `TestStaticAnalysis::test_parso_filters_decorators_js_lexing_and_autocomplete` | 294 |
| `TestStaticAnalysis::test_python_attribute_inference_child_tables_js_context_and_hooks_reverse` | 394 |

##### `python/tests/test_versioned_registry.py`

| Original declared test | Source line |
|---|---:|
| `TestVersionParsingAndEnums::test_str_enums_are_str_compatible` | 126 |
| `TestVersionParsingAndEnums::test_parse_frappe_version` | 137 |
| `TestV16BaselineRegistry::test_v16_baseline_specs_and_derived_sets` | 160 |
| `TestV16BaselineRegistry::test_coverage_tracker_matches_intellisense_sources` | 224 |
| `TestBidirectionalVersionDeltas::test_alias_inheritance_overlays_and_tombstones` | 246 |
| `TestBidirectionalVersionDeltas::test_document_and_javascript_alias_lifecycle` | 271 |
| `TestBidirectionalVersionDeltas::test_prev_delta_v15_add_remove_modify_and_tombstones` | 408 |
| `TestBidirectionalVersionDeltas::test_next_multihop_v17_v18_and_boundary_clamping` | 438 |
| `TestEndToEndVersionedDiagnosticsAndAnalysis::test_v16_diagnostics_deprecated_kwarg_hook_and_non_single_doctype` | 485 |
| `TestEndToEndVersionedDiagnosticsAndAnalysis::test_custom_version_delta_triggers_unavailable_diagnostics_and_overrides` | 542 |
| `TestEndToEndVersionedDiagnosticsAndAnalysis::test_js_spec_driven_cursor_contexts` | 613 |
| `TestLspCompletionsHoverQuickFixesAndEdgeCases::test_controller_event_child_tokens_and_versioned_document_methods` | 746 |
| `TestLspCompletionsHoverQuickFixesAndEdgeCases::test_signature_offsets_separators_and_nested_defaults` | 776 |
| `TestLspCompletionsHoverQuickFixesAndEdgeCases::test_document_filter_order_and_keyword_completions` | 791 |
| `TestLspCompletionsHoverQuickFixesAndEdgeCases::test_document_diagnostics_and_false_positive_guards` | 846 |
| `TestLspCompletionsHoverQuickFixesAndEdgeCases::test_native_signature_and_hover_dispatch` | 874 |
| `TestLspCompletionsHoverQuickFixesAndEdgeCases::test_python_completions_single_doctype_permissions_queues_and_deprecated_kwargs` | 920 |
| `TestLspCompletionsHoverQuickFixesAndEdgeCases::test_dynamic_version_delta_updates_router_and_completions` | 966 |
| `TestLspCompletionsHoverQuickFixesAndEdgeCases::test_hooks_completions_and_hover_with_deprecation_and_deltas` | 1001 |
| `TestLspCompletionsHoverQuickFixesAndEdgeCases::test_js_completions_single_doctype_table_field_docfield_prop_and_lifecycle_delta` | 1045 |
| `TestLspCompletionsHoverQuickFixesAndEdgeCases::test_quick_fixes_for_deprecated_kwarg_hook_api_unavailable_and_cur_frm` | 1082 |
| `TestLspCompletionsHoverQuickFixesAndEdgeCases::test_edge_cases_aliases_dynamic_args_immutability_malformed_versions_and_settings` | 1167 |
| `TestLspCompletionsHoverQuickFixesAndEdgeCases::test_older_unregistered_version_clamps_gracefully_without_future_deprecation_noise` | 1247 |

##### `typescript/test/dxFeatures.test.ts`

| Original declared test | Source line |
|---|---:|
| `parseFrappeTestFile discovers FrappeTestCase, IntegrationTestCase, and UnitTestCase methods` | 27 |
| `inferAppAndModule and parseBenchTestOutput resolve modules and failures` | 57 |
| `insertPatchIntoPatchesTxt handles sectioned, empty, and duplicate patches cleanly` | 85 |
| `log_streamer_core enforces bench logs boundary and maps container traceback paths` | 103 |
| `formatBenchCommand quotes safely across shells without mutating simple commands` | 139 |
| `dispatchTerminalCommand prefers shellIntegration, falls back once, and cancels on close` | 154 |

##### `typescript/test/semanticTokens.test.ts`

| Original declared test | Source line |
|---|---:|
| `decodeSemanticTokens preserves Pylance custom types and modifiers accurately` | 17 |
| `mergeSemanticTokenSpans keeps all Pylance tokens and layers Frappe string tokens cleanly` | 40 |
| `augment mode preserves Pylance tokenType and unions Frappe modifiers on top` | 69 |
| `overlay mode splits enclosing base span cleanly without overlaps or negative deltas` | 112 |
| `fallback mode never overrides an existing Pylance span and fills empty spans` | 133 |
| `extendCompositeLegend absorbs new upstream tokens while bounding modifier bitmask size` | 147 |
| `decideProviderRegistration handles Pylance, BasedPyright full-only, restart reclaim, and off modes` | 162 |
| `dense overlays keep upstream modifiers and round-trip without overlap` | 236 |
| `invalid positions do not produce wrapped delta tokens` | 251 |

##### `typescript/test/semanticTokensProvider.test.ts`

| Original declared test | Source line |
|---|---:|
| `a pending probe cannot re-register after disabling highlighting` | 106 |
| `full-only providers retain priority and mode changes discard in-flight responses` | 119 |
| `new upstream types require a new legend and large JSX retains upstream colors` | 139 |

##### `typescript/test/skillSync.test.ts`

| Original declared test | Source line |
|---|---:|
| `formatForTarget puts YAML --- on line 1 and marker immediately after closing ---` | 11 |
| `classifyExistingManagedFile supports legacy top-of-file managed marker migration` | 37 |
| `getTargetExcludeDir records exact subdirectories and never excludes .github/` | 45 |

#### 3. Existing fixture and harness files

`python/tests/test_data/sample1/sample.py`, `sample.unformatted` are existing formatting test inputs; preserve bytes and do not repurpose. `python/tests/lsp_test_client/` contains defaults, session, utils and constants; reuse actual JSON-RPC handshake/client facilities. Existing temporary bench fixtures are constructed in the mixed suites; factor only duplicated diagnostics-only construction into conftest under P02, preserve independent tests.

#### P21-H-catalogue-and-upstream-reference — operative technical contract

#### 1. Branch parameter matrix

Each row expands the approved recipe into a positive, negative and applicable uncertainty/path/version/suppression case; reuse corresponding earlier scenario nodes in D–F, not a second detector or automatically create redundant tests. Mandatory system exceptions use the exact syntax/core contract. Branch-level result comparison and actual evidence required.

| Rule | Branch | Test module | Recipe | Domain | Path | Role | Version | Selector |
|---|---|---|---|---|---|---|---|---|
| FR-SYS-001 | `python` | `python/tests/diagnostics/rules/test_system.py` | P04/P19/P21 | PYTHON | all | any | any | — |
| FR-SYS-001 | `javascript` | `python/tests/diagnostics/rules/test_system.py` | P04/P19/P21 | JAVASCRIPT | all | any | any | — |
| FR-SYS-001 | `json` | `python/tests/diagnostics/rules/test_system.py` | P04/P19/P21 | JSON | all | any | any | — |
| FR-SYS-001 | `embedded-expression` | `python/tests/diagnostics/rules/test_system.py` | P04/P19/P21 | EMBEDDED_JS | all | eligible-embedded-unit | any | — |
| FR-SYS-002 | `protected-core` | `python/tests/diagnostics/rules/test_system.py` | P19/P20 | SUPPORTED | all | core-edit | any | — |
| FR-DT-001 | `python-reference` | `python/tests/diagnostics/rules/test_doctype.py` | P07 | PYTHON | all | any | any | — |
| FR-DT-001 | `javascript-reference` | `python/tests/diagnostics/rules/test_doctype.py` | P07 | JAVASCRIPT | all | any | any | — |
| FR-DT-001 | `hook-key` | `python/tests/diagnostics/rules/test_doctype.py` | P07 | HOOKS | all | hooks-file | any | — |
| FR-DT-001 | `fixture-doctype` | `python/tests/diagnostics/rules/test_doctype.py` | P07 | HOOKS | all | hooks-file | any | — |
| FR-DT-002 | `python-reference` | `python/tests/diagnostics/rules/test_doctype.py` | P07 | PYTHON | all | any | any | — |
| FR-DT-002 | `javascript-reference` | `python/tests/diagnostics/rules/test_doctype.py` | P07 | JAVASCRIPT | all | any | any | — |
| FR-DT-002 | `expression-reference` | `python/tests/diagnostics/rules/test_doctype.py` | P07 | EMBEDDED_JS | all | eligible-embedded-unit | any | — |
| FR-DT-002 | `fixture-filter` | `python/tests/diagnostics/rules/test_doctype.py` | P07 | HOOKS | all | hooks-file | any | — |
| FR-DT-003 | `link-table` | `python/tests/diagnostics/rules/test_doctype.py` | P07 | JSON | all | schema-json | any | — |
| FR-DT-003 | `fetch-from` | `python/tests/diagnostics/rules/test_doctype.py` | P07 | JSON | all | schema-json | any | — |
| FR-DT-004 | `single-read-api` | `python/tests/diagnostics/rules/test_doctype.py` | P07 | PYTHON | all | any | any | — |
| FR-DT-004 | `single-read-js` | `python/tests/diagnostics/rules/test_doctype.py` | P07 | JAVASCRIPT | all | any | any | — |
| FR-DT-004 | `structural-single-read` | `python/tests/diagnostics/rules/test_doctype.py` | P07 | PYTHON | all | any | any | `frappe-single-value-type-safety` |
| FR-DT-005 | `controller-lifecycle` | `python/tests/diagnostics/rules/test_doctype.py` | P07 | PYTHON | all | controller-candidate | any | — |
| FR-DT-006 | `structural-single-write` | `python/tests/diagnostics/rules/test_doctype.py` | P07 | PYTHON | all | any | any | `frappe-set-value-semantics` |
| FR-DT-007 | `python-table-operation` | `python/tests/diagnostics/rules/test_doctype.py` | P07 | PYTHON | all | any | any | — |
| FR-DT-007 | `javascript-table-operation` | `python/tests/diagnostics/rules/test_doctype.py` | P07 | JAVASCRIPT | all | any | any | — |
| FR-HK-001 | `python-target` | `python/tests/diagnostics/rules/test_hooks.py` | P08 | HOOKS | all | hooks-file | any | — |
| FR-HK-002 | `permission-query` | `python/tests/diagnostics/rules/test_hooks.py` | P08 | HOOKS | all | hooks-file | any | — |
| FR-HK-003 | `has-permission` | `python/tests/diagnostics/rules/test_hooks.py` | P08 | HOOKS | all | hooks-file | any | — |
| FR-HK-004 | `doc-event` | `python/tests/diagnostics/rules/test_hooks.py` | P08 | HOOKS | all | hooks-file | any | — |
| FR-HK-005 | `event-key` | `python/tests/diagnostics/rules/test_hooks.py` | P08 | HOOKS | all | hooks-file | known-hook-registry | — |
| FR-HK-006 | `website-context` | `python/tests/diagnostics/rules/test_hooks.py` | P08 | HOOKS | all | hooks-file | any | — |
| FR-HK-006 | `website-cache` | `python/tests/diagnostics/rules/test_hooks.py` | P08 | HOOKS | all | hooks-file | any | — |
| FR-HK-006 | `social-login` | `python/tests/diagnostics/rules/test_hooks.py` | P08 | HOOKS | all | hooks-file | any | — |
| FR-HK-007 | `target-kind` | `python/tests/diagnostics/rules/test_hooks.py` | P08 | HOOKS | all | hooks-file | any | — |
| FR-HK-008 | `controller-conflict` | `python/tests/diagnostics/rules/test_hooks.py` | P08 | HOOKS | all | hooks-file | any | — |
| FR-HK-008 | `endpoint-conflict` | `python/tests/diagnostics/rules/test_hooks.py` | P08 | HOOKS | all | hooks-file | any | — |
| FR-HK-009 | `override-whitelist` | `python/tests/diagnostics/rules/test_hooks.py` | P08 | HOOKS | all | hooks-file | any | — |
| FR-HK-010 | `unknown-hook` | `python/tests/diagnostics/rules/test_hooks.py` | P08 | HOOKS | all | hooks-file | known-hook-registry | — |
| FR-HK-011 | `scheduler-event` | `python/tests/diagnostics/rules/test_hooks.py` | P08 | HOOKS | all | hooks-file | known-hook-registry | — |
| FR-HK-012 | `deprecated-hook` | `python/tests/diagnostics/rules/test_hooks.py` | P08 | HOOKS | all | hooks-file | deprecation | — |
| FR-HK-013 | `asset-path` | `python/tests/diagnostics/rules/test_hooks.py` | P08 | HOOKS | all | hooks-file | any | — |
| FR-HK-014 | `opaque-expression` | `python/tests/diagnostics/rules/test_hooks.py` | P08 | HOOKS | all | hooks-file | any | — |
| FR-HK-015 | `override-policy` | `python/tests/diagnostics/rules/test_hooks.py` | P08 | HOOKS | hooks-file | hooks-file | any | `override-doctype-class` |
| FR-HK-016 | `after-save` | `python/tests/diagnostics/rules/test_hooks.py` | P08 | PYTHON | all | any | any | `frappe-after-save-controller-hook` |
| FR-API-001 | `python-api` | `python/tests/diagnostics/rules/test_api.py` | P09 | PYTHON | all | any | availability | — |
| FR-API-001 | `javascript-api` | `python/tests/diagnostics/rules/test_api.py` | P10 | JAVASCRIPT | all | any | availability | — |
| FR-API-001 | `hook-event` | `python/tests/diagnostics/rules/test_api.py` | P08/P09 + P16-E | HOOKS | all | hooks-file | availability | — |
| FR-API-002 | `python-api` | `python/tests/diagnostics/rules/test_api.py` | P09 | PYTHON | all | any | deprecation | — |
| FR-API-002 | `javascript-api` | `python/tests/diagnostics/rules/test_api.py` | P10 | JAVASCRIPT | all | any | deprecation | — |
| FR-API-003 | `python-keyword` | `python/tests/diagnostics/rules/test_api.py` | P09 | PYTHON | all | any | deprecation | — |
| FR-API-004 | `enqueue-target` | `python/tests/diagnostics/rules/test_api.py` | P09 | PYTHON | all | any | any | — |
| FR-API-005 | `endpoint-target` | `python/tests/diagnostics/rules/test_api.py` | P10 | JAVASCRIPT | all | any | any | — |
| FR-API-005 | `endpoint-whitelist` | `python/tests/diagnostics/rules/test_api.py` | P10 | JAVASCRIPT | all | any | any | — |
| FR-API-006 | `callable-target` | `python/tests/diagnostics/rules/test_api.py` | P09 | PYTHON | all | any | any | — |
| FR-API-006 | `callable-whitelist` | `python/tests/diagnostics/rules/test_api.py` | P09 | PYTHON | all | any | any | — |
| FR-API-007 | `python-call` | `python/tests/diagnostics/rules/test_api.py` | P09 | PYTHON | all | any | any | — |
| FR-API-007 | `javascript-call` | `python/tests/diagnostics/rules/test_api.py` | P10 | JAVASCRIPT | all | any | any | — |
| FR-TX-001 | `controller-commit` | `python/tests/diagnostics/rules/test_transactions.py` | P09 | PYTHON | all | any | any | — |
| FR-TX-001 | `event-handler-commit` | `python/tests/diagnostics/rules/test_transactions.py` | P09 | PYTHON | all | any | any | — |
| FR-TX-001 | `general-commit` | `python/tests/diagnostics/rules/test_transactions.py` | P13 | PYTHON | not-patch-demo | any | any | `frappe-manual-commit` |
| FR-TX-002 | `direct-mutation` | `python/tests/diagnostics/rules/test_transactions.py` | P13 | PYTHON | all | any | any | `frappe-modifying-but-not-comitting` |
| FR-TX-002 | `helper-mutation` | `python/tests/diagnostics/rules/test_transactions.py` | P13 | PYTHON | all | any | any | `frappe-modifying-but-not-comitting-other-method` |
| FR-TX-003 | `enqueue-timing` | `python/tests/diagnostics/rules/test_transactions.py` | P13 | PYTHON | not-test | any | any | `frappe-enqueue-without-after-commit` |
| FR-TX-004 | `hook-side-effect` | `python/tests/diagnostics/rules/test_transactions.py` | P09 | PYTHON | all | any | any | — |
| FR-PF-001 | `query-loop` | `python/tests/diagnostics/rules/test_performance.py` | P09 | PYTHON | all | any | any | — |
| FR-PT-001 | `target-module` | `python/tests/diagnostics/rules/test_patches.py` | P11 | PATCHES | all | patches-source | any | — |
| FR-PT-001 | `execute-function` | `python/tests/diagnostics/rules/test_patches.py` | P11 | PATCHES | all | patches-source | any | — |
| FR-PT-002 | `duplicate-entry` | `python/tests/diagnostics/rules/test_patches.py` | P11 | PATCHES | all | patches-source | any | — |
| FR-PT-003 | `unregistered-module` | `python/tests/diagnostics/rules/test_patches.py` | P11 | PYTHON | all | patch-module | any | — |
| FR-PT-004 | `section-entry` | `python/tests/diagnostics/rules/test_patches.py` | P11 | PATCHES | all | patches-source | any | — |
| FR-FX-001 | `unfiltered-export` | `python/tests/diagnostics/rules/test_fixtures.py` | P11 | HOOKS | all | hooks-file | any | — |
| FR-QL-001 | `single-args` | `python/tests/diagnostics/rules/test_quality.py` | P12 | PYTHON | all | any | any | `overusing-args` |
| FR-QL-002 | `in-list` | `python/tests/diagnostics/rules/test_quality.py` | P12 | JAVASCRIPT | all | any | any | `use-vanilla-js-include` |
| FR-QL-003 | `get-doc-dict` | `python/tests/diagnostics/rules/test_quality.py` | P12 | PYTHON | all | any | any | `useless-get-doc-dict` |
| FR-QL-004 | `doctype-print` | `python/tests/diagnostics/rules/test_quality.py` | P13 | PYTHON | doctype-tree | any | any | `frappe-print-function-in-doctypes` |
| FR-QL-005 | `map-filter` | `python/tests/diagnostics/rules/test_quality.py` | P13 | PYTHON | all | any | any | `frappe-no-functional-code` |
| FR-QL-006 | `debug-argument` | `python/tests/diagnostics/rules/test_quality.py` | P13 | PYTHON | all | any | any | `frappe-query-debug-statement` |
| FR-CR-001 | `site-bound-assignment` | `python/tests/diagnostics/rules/test_correctness.py` | P13 | PYTHON | not-test | any | any | `frappe-breaks-multitenancy` |
| FR-CR-002 | `raw-cache` | `python/tests/diagnostics/rules/test_correctness.py` | P13 | PYTHON | all | any | any | `frappe-cache-breaks-multitenancy` |
| FR-CR-003 | `iteration-mutation` | `python/tests/diagnostics/rules/test_correctness.py` | P13 | PYTHON | doctype-tree | any | any | `frappe-modifying-child-tables-while-iterating` |
| FR-CR-004 | `duplicate-key` | `python/tests/diagnostics/rules/test_correctness.py` | P13 | PYTHON | all | any | any | `frappe-same-key-assigned-twice` |
| FR-CR-005 | `redis-flush` | `python/tests/diagnostics/rules/test_correctness.py` | P13 | PYTHON | all | any | any | `frappe-redis-flush` |
| FR-CR-006 | `proxy-assignment` | `python/tests/diagnostics/rules/test_correctness.py` | P13 | PYTHON | all | any | any | `frappe-overriding-local-proxies` |
| FR-CR-007 | `orderby-order` | `python/tests/diagnostics/rules/test_correctness.py` | P13 | PYTHON | all | any | any | `frappe-qb-incorrect-order-usage` |
| FR-CR-008 | `global-cur-frm` | `python/tests/diagnostics/rules/test_correctness.py` | P10 | JAVASCRIPT | all | any | any | `frappe-cur-frm-usage` |
| FR-CR-009 | `debounce-call` | `python/tests/diagnostics/rules/test_correctness.py` | P13 | JAVASCRIPT | all | any | any | `frappe-incorrect-debounce` |
| FR-CR-010 | `monkey-patch` | `python/tests/diagnostics/rules/test_correctness.py` | P13 | PYTHON | not-test | any | any | `frappe-monkey-patching-not-allowed` |
| FR-CR-011 | `cached-doc-mutation` | `python/tests/diagnostics/rules/test_correctness.py` | P09 | PYTHON | all | any | any | — |
| FR-CR-012 | `child-form-script` | `python/tests/diagnostics/rules/test_correctness.py` | P10 | JAVASCRIPT | all | doctype-script | any | — |
| FR-SEC-001 | `native-sql` | `python/tests/diagnostics/rules/test_security.py` | P09 | PYTHON | all | any | any | — |
| FR-SEC-001 | `upstream-sql` | `python/tests/diagnostics/rules/test_security.py` | P15 | PYTHON | not-test | any | any | `frappe-sql-format-injection` |
| FR-SEC-002 | `guest-safeguards` | `python/tests/diagnostics/rules/test_security.py` | P09 | PYTHON | all | any | any | — |
| FR-SEC-002 | `guest-exposure` | `python/tests/diagnostics/rules/test_security.py` | P15 | PYTHON | all | any | any | `guest-whitelisted-method` |
| FR-SEC-003 | `unfiltered-delete` | `python/tests/diagnostics/rules/test_security.py` | P09 | PYTHON | all | any | any | — |
| FR-SEC-004 | `ignored-permission` | `python/tests/diagnostics/rules/test_security.py` | P12 | PYTHON | not-test | any | any | `unchecked-frappe-permission-call` |
| FR-SEC-005 | `permission-bypass` | `python/tests/diagnostics/rules/test_security.py` | P09 | PYTHON | all | any | any | — |
| FR-SEC-006 | `realtime-scope` | `python/tests/diagnostics/rules/test_security.py` | P13 | PYTHON | all | any | any | `frappe-realtime-pick-room` |
| FR-SEC-007 | `test-whitelist` | `python/tests/diagnostics/rules/test_security.py` | P13 | PYTHON | test-or-helper | any | any | `frappe-test-whitelist-missing-protection` |
| FR-SEC-008 | `role-all` | `python/tests/diagnostics/rules/test_security.py` | P15 | JSON | all | any | any | `relaxed-permissions` |
| FR-SEC-009 | `set-user` | `python/tests/diagnostics/rules/test_security.py` | P15 | PYTHON | not-test | any | any | `frappe-setuser` |
| FR-SEC-010 | `file-access` | `python/tests/diagnostics/rules/test_security.py` | P15 | PYTHON | not-test | any | any | `frappe-security-file-traversal` |
| FR-SEC-011 | `exception-format` | `python/tests/diagnostics/rules/test_security.py` | P15 | PYTHON | not-test | any | any | `frappe-format-string-injection` |
| FR-SEC-012 | `dynamic-execution` | `python/tests/diagnostics/rules/test_security.py` | P15 | PYTHON | not-test | any | any | `frappe-codeinjection-eval` |
| FR-SEC-013 | `template-render` | `python/tests/diagnostics/rules/test_security.py` | P15 | PYTHON | not-test | any | any | `frappe-ssti` |
| FR-SEC-014 | `endpoint-annotation` | `python/tests/diagnostics/rules/test_security.py` | P15 | PYTHON | all | any | any | `missing-argument-type-hint` |
| FR-SEC-015 | `safe-http-side-effect` | `python/tests/diagnostics/rules/test_security.py` | P15 | PYTHON | all | any | any | `whitelisted-side-effect-on-get` |
| FR-TR-001 | `empty-python` | `python/tests/diagnostics/rules/test_translations.py` | P16 | PYTHON | all | any | any | `frappe-translation-empty-string` |
| FR-TR-001 | `empty-js` | `python/tests/diagnostics/rules/test_translations.py` | P16 | JAVASCRIPT | all | any | any | `frappe-translation-empty-string` |
| FR-TR-001 | `empty-embedded` | `python/tests/diagnostics/rules/test_translations.py` | P16 | EMBEDDED_JS | all | eligible-embedded-unit | any | `frappe-translation-empty-string` |
| FR-TR-002 | `placeholder-python` | `python/tests/diagnostics/rules/test_translations.py` | P16 | PYTHON | all | any | any | `frappe-translation-variable-only` |
| FR-TR-002 | `placeholder-js` | `python/tests/diagnostics/rules/test_translations.py` | P16 | JAVASCRIPT | all | any | any | `frappe-translation-variable-only` |
| FR-TR-002 | `placeholder-embedded` | `python/tests/diagnostics/rules/test_translations.py` | P16 | EMBEDDED_JS | all | eligible-embedded-unit | any | `frappe-translation-variable-only` |
| FR-TR-003 | `whitespace-python` | `python/tests/diagnostics/rules/test_translations.py` | P16 | PYTHON | all | any | any | `frappe-translation-trailing-spaces` |
| FR-TR-003 | `whitespace-js` | `python/tests/diagnostics/rules/test_translations.py` | P16 | JAVASCRIPT | all | any | any | `frappe-translation-trailing-spaces` |
| FR-TR-003 | `whitespace-embedded` | `python/tests/diagnostics/rules/test_translations.py` | P16 | EMBEDDED_JS | all | eligible-embedded-unit | any | `frappe-translation-trailing-spaces` |
| FR-TR-004 | `native-format` | `python/tests/diagnostics/rules/test_translations.py` | P09 | PYTHON | all | any | any | — |
| FR-TR-004 | `upstream-format` | `python/tests/diagnostics/rules/test_translations.py` | P16 | PYTHON | all | any | any | `frappe-translation-python-formatting` |
| FR-TR-005 | `native-template` | `python/tests/diagnostics/rules/test_translations.py` | P10 | JAVASCRIPT | all | any | any | — |
| FR-TR-005 | `upstream-template` | `python/tests/diagnostics/rules/test_translations.py` | P16 | JAVASCRIPT | all | any | any | `frappe-translation-js-formatting` |
| FR-TR-005 | `embedded-template` | `python/tests/diagnostics/rules/test_translations.py` | P16 | EMBEDDED_JS | all | eligible-embedded-unit | any | `frappe-translation-js-formatting` |
| FR-TR-006 | `python-split` | `python/tests/diagnostics/rules/test_translations.py` | P16 | PYTHON | all | any | any | `frappe-translation-python-splitting` |
| FR-TR-006 | `javascript-split` | `python/tests/diagnostics/rules/test_translations.py` | P16 | JAVASCRIPT | all | any | any | `frappe-translation-js-splitting` |
| FR-TR-006 | `embedded-split` | `python/tests/diagnostics/rules/test_translations.py` | P16 | EMBEDDED_JS | all | eligible-embedded-unit | any | `frappe-translation-js-splitting` |
| FR-TR-007 | `label-format` | `python/tests/diagnostics/rules/test_translations.py` | P16 | PYTHON | all | any | any | `frappe-untranslated-label-in-translated-message` |
| FR-RP-001 | `report-label` | `python/tests/diagnostics/rules/test_reports.py` | P14 | PYTHON | report-python | any | any | `frappe-missing-translate-function-in-report-python` |
| FR-RP-002 | `report-option` | `python/tests/diagnostics/rules/test_reports.py` | P14 | JAVASCRIPT | report-js | any | any | `frappe-translated-values-in-business-logic` |
| FR-UX-001 | `native-python-message` | `python/tests/diagnostics/rules/test_ux.py` | P09 | PYTHON | all | any | any | — |
| FR-UX-001 | `upstream-python-message` | `python/tests/diagnostics/rules/test_ux.py` | P16 | PYTHON | all | any | any | `frappe-missing-translate-function-python` |
| FR-UX-001 | `upstream-js-message` | `python/tests/diagnostics/rules/test_ux.py` | P16 | JAVASCRIPT | all | any | any | `frappe-missing-translate-function-js` |
| FR-UX-002 | `button-label` | `python/tests/diagnostics/rules/test_ux.py` | P16 | JAVASCRIPT | all | any | any | `frappe-missing-translation-button-text` |

#### 2. Exact upstream selector inventory

| Selector | YAML path | Canonical branches | Annotated cases |
|---|---|---|---:|
| `frappe-after-save-controller-hook` | `rules/frappe_correctness.yml` | FR-HK-016/after-save | 2 |
| `frappe-breaks-multitenancy` | `rules/frappe_correctness.yml` | FR-CR-001/site-bound-assignment | 14 |
| `frappe-cache-breaks-multitenancy` | `rules/frappe_correctness.yml` | FR-CR-002/raw-cache | 4 |
| `frappe-codeinjection-eval` | `rules/security/rce.yml` | FR-SEC-012/dynamic-execution | 1 |
| `frappe-cur-frm-usage` | `rules/frappe_correctness.yml` | FR-CR-008/global-cur-frm | 0 |
| `frappe-enqueue-without-after-commit` | `rules/frappe_correctness.yml` | FR-TX-003/enqueue-timing | 7 |
| `frappe-format-string-injection` | `rules/security/format_string_injection.yml` | FR-SEC-011/exception-format | 6 |
| `frappe-incorrect-debounce` | `rules/frappe_correctness.yml` | FR-CR-009/debounce-call | 1 |
| `frappe-manual-commit` | `rules/frappe_correctness.yml` | FR-TX-001/general-commit | 0 |
| `frappe-missing-translate-function-in-report-python` | `rules/report.yml` | FR-RP-001/report-label | 4 |
| `frappe-missing-translate-function-js` | `rules/ux.yml` | FR-UX-001/upstream-js-message | 5 |
| `frappe-missing-translate-function-python` | `rules/ux.yml` | FR-UX-001/upstream-python-message | 14 |
| `frappe-missing-translation-button-text` | `rules/ux.yml` | FR-UX-002/button-label | 2 |
| `frappe-modifying-but-not-comitting` | `rules/frappe_correctness.yml` | FR-TX-002/direct-mutation | 4 |
| `frappe-modifying-but-not-comitting-other-method` | `rules/frappe_correctness.yml` | FR-TX-002/helper-mutation | 3 |
| `frappe-modifying-child-tables-while-iterating` | `rules/frappe_correctness.yml` | FR-CR-003/iteration-mutation | 0 |
| `frappe-monkey-patching-not-allowed` | `rules/frappe_correctness.yml` | FR-CR-010/monkey-patch | 3 |
| `frappe-no-functional-code` | `rules/frappe_correctness.yml` | FR-QL-005/map-filter | 3 |
| `frappe-overriding-local-proxies` | `rules/frappe_correctness.yml` | FR-CR-006/proxy-assignment | 3 |
| `frappe-print-function-in-doctypes` | `rules/frappe_correctness.yml` | FR-QL-004/doctype-print | 0 |
| `frappe-qb-incorrect-order-usage` | `rules/frappe_correctness.yml` | FR-CR-007/orderby-order | 2 |
| `frappe-query-debug-statement` | `rules/frappe_correctness.yml` | FR-QL-006/debug-argument | 2 |
| `frappe-realtime-pick-room` | `rules/frappe_correctness.yml` | FR-SEC-006/realtime-scope | 0 |
| `frappe-redis-flush` | `rules/frappe_correctness.yml` | FR-CR-005/redis-flush | 0 |
| `frappe-same-key-assigned-twice` | `rules/frappe_correctness.yml` | FR-CR-004/duplicate-key | 0 |
| `frappe-security-file-traversal` | `rules/security/filesystem.yml` | FR-SEC-010/file-access | 0 |
| `frappe-set-value-semantics` | `rules/frappe_correctness.yml` | FR-DT-006/structural-single-write | 0 |
| `frappe-setuser` | `rules/security/authorization.yml` | FR-SEC-009/set-user | 0 |
| `frappe-single-value-type-safety` | `rules/frappe_correctness.yml` | FR-DT-004/structural-single-read | 3 |
| `frappe-sql-format-injection` | `rules/security/sql.yml` | FR-SEC-001/upstream-sql | 0 |
| `frappe-ssti` | `rules/security/rce.yml` | FR-SEC-013/template-render | 0 |
| `frappe-test-whitelist-missing-protection` | `rules/frappe_correctness.yml` | FR-SEC-007/test-whitelist | 4 |
| `frappe-translated-values-in-business-logic` | `rules/report.yml` | FR-RP-002/report-option | 0 |
| `frappe-translation-empty-string` | `rules/translate.yml` | FR-TR-001/empty-python, FR-TR-001/empty-js, FR-TR-001/empty-embedded | 4 |
| `frappe-translation-js-formatting` | `rules/translate.yml` | FR-TR-005/upstream-template, FR-TR-005/embedded-template | 3 |
| `frappe-translation-js-splitting` | `rules/translate.yml` | FR-TR-006/javascript-split, FR-TR-006/embedded-split | 6 |
| `frappe-translation-python-formatting` | `rules/translate.yml` | FR-TR-004/upstream-format | 7 |
| `frappe-translation-python-splitting` | `rules/translate.yml` | FR-TR-006/python-split | 4 |
| `frappe-translation-trailing-spaces` | `rules/translate.yml` | FR-TR-003/whitespace-python, FR-TR-003/whitespace-js, FR-TR-003/whitespace-embedded | 8 |
| `frappe-translation-variable-only` | `rules/translate.yml` | FR-TR-002/placeholder-python, FR-TR-002/placeholder-js, FR-TR-002/placeholder-embedded | 6 |
| `frappe-untranslated-label-in-translated-message` | `rules/translate.yml` | FR-TR-007/label-format | 0 |
| `guest-whitelisted-method` | `rules/security/whitelisted.yml` | FR-SEC-002/guest-exposure | 0 |
| `missing-argument-type-hint` | `rules/security/whitelisted.yml` | FR-SEC-014/endpoint-annotation | 5 |
| `override-doctype-class` | `rules/hooks.yml` | FR-HK-015/override-policy | 5 |
| `overusing-args` | `rules/code_quality.yml` | FR-QL-001/single-args | 3 |
| `relaxed-permissions` | `rules/security/authorization.yml` | FR-SEC-008/role-all | 0 |
| `unchecked-frappe-permission-call` | `rules/code_quality.yml` | FR-SEC-004/ignored-permission | 12 |
| `use-vanilla-js-include` | `rules/code_quality.yml` | FR-QL-002/in-list | 0 |
| `useless-get-doc-dict` | `rules/code_quality.yml` | FR-QL-003/get-doc-dict | 0 |
| `whitelisted-side-effect-on-get` | `rules/security/whitelisted.yml` | FR-SEC-015/safe-http-side-effect | 17 |

#### 3. Original annotation parameter identities

Original path and marker line are stable; target is the following intended syntax occurrence, not the marker line or arbitrary whole-file count. See P12–P16 parity tables for approved native context adaptations and deviations; preserve original bytes. TODO remains reference-only.

| Fixture path | Marker line | Annotation | Selector |
|---|---:|---|---|
| `rules/code_quality.py` | 1 | ruleid | `overusing-args` |
| `rules/code_quality.py` | 6 | ok | `overusing-args` |
| `rules/code_quality.py` | 11 | ok | `overusing-args` |
| `rules/code_quality.py` | 21 | ruleid | `unchecked-frappe-permission-call` |
| `rules/code_quality.py` | 24 | ok | `unchecked-frappe-permission-call` |
| `rules/code_quality.py` | 27 | ok | `unchecked-frappe-permission-call` |
| `rules/code_quality.py` | 30 | ok | `unchecked-frappe-permission-call` |
| `rules/code_quality.py` | 34 | ok | `unchecked-frappe-permission-call` |
| `rules/code_quality.py` | 37 | ok | `unchecked-frappe-permission-call` |
| `rules/code_quality.py` | 42 | ok | `unchecked-frappe-permission-call` |
| `rules/code_quality.py` | 48 | ok | `unchecked-frappe-permission-call` |
| `rules/code_quality.py` | 51 | ok | `unchecked-frappe-permission-call` |
| `rules/code_quality.py` | 54 | ok | `unchecked-frappe-permission-call` |
| `rules/code_quality.py` | 57 | ok | `unchecked-frappe-permission-call` |
| `rules/code_quality.py` | 60 | ok | `unchecked-frappe-permission-call` |
| `rules/frappe_correctness.js` | 2 | ruleid | `frappe-incorrect-debounce` |
| `rules/frappe_correctness.py` | 9 | ruleid | `frappe-breaks-multitenancy` |
| `rules/frappe_correctness.py` | 12 | ruleid | `frappe-breaks-multitenancy` |
| `rules/frappe_correctness.py` | 16 | ruleid | `frappe-breaks-multitenancy` |
| `rules/frappe_correctness.py` | 19 | ruleid | `frappe-breaks-multitenancy` |
| `rules/frappe_correctness.py` | 22 | ruleid | `frappe-breaks-multitenancy` |
| `rules/frappe_correctness.py` | 25 | ruleid | `frappe-breaks-multitenancy` |
| `rules/frappe_correctness.py` | 29 | ruleid | `frappe-modifying-but-not-comitting` |
| `rules/frappe_correctness.py` | 35 | ok | `frappe-breaks-multitenancy` |
| `rules/frappe_correctness.py` | 38 | ok | `frappe-breaks-multitenancy` |
| `rules/frappe_correctness.py` | 41 | ok | `frappe-breaks-multitenancy` |
| `rules/frappe_correctness.py` | 46 | ruleid | `frappe-breaks-multitenancy` |
| `rules/frappe_correctness.py` | 50 | ok | `frappe-breaks-multitenancy` |
| `rules/frappe_correctness.py` | 53 | ok | `frappe-breaks-multitenancy` |
| `rules/frappe_correctness.py` | 56 | ok | `frappe-breaks-multitenancy` |
| `rules/frappe_correctness.py` | 59 | ok | `frappe-breaks-multitenancy` |
| `rules/frappe_correctness.py` | 63 | ok | `frappe-modifying-but-not-comitting` |
| `rules/frappe_correctness.py` | 71 | ok | `frappe-modifying-but-not-comitting` |
| `rules/frappe_correctness.py` | 80 | ok | `frappe-modifying-but-not-comitting` |
| `rules/frappe_correctness.py` | 87 | ruleid | `frappe-modifying-but-not-comitting-other-method` |
| `rules/frappe_correctness.py` | 97 | ok | `frappe-modifying-but-not-comitting-other-method` |
| `rules/frappe_correctness.py` | 108 | ok | `frappe-modifying-but-not-comitting-other-method` |
| `rules/frappe_correctness.py` | 119 | ruleid | `frappe-query-debug-statement` |
| `rules/frappe_correctness.py` | 122 | ruleid | `frappe-query-debug-statement` |
| `rules/frappe_correctness.py` | 125 | ruleid | `frappe-overriding-local-proxies` |
| `rules/frappe_correctness.py` | 128 | ok | `frappe-overriding-local-proxies` |
| `rules/frappe_correctness.py` | 133 | ruleid | `frappe-overriding-local-proxies` |
| `rules/frappe_correctness.py` | 138 | ruleid | `frappe-single-value-type-safety` |
| `rules/frappe_correctness.py` | 143 | ok | `frappe-single-value-type-safety` |
| `rules/frappe_correctness.py` | 147 | ruleid | `frappe-after-save-controller-hook` |
| `rules/frappe_correctness.py` | 156 | ok | `frappe-after-save-controller-hook` |
| `rules/frappe_correctness.py` | 163 | ruleid | `frappe-qb-incorrect-order-usage` |
| `rules/frappe_correctness.py` | 168 | ok | `frappe-qb-incorrect-order-usage` |
| `rules/frappe_correctness.py` | 175 | ruleid | `frappe-cache-breaks-multitenancy` |
| `rules/frappe_correctness.py` | 178 | ruleid | `frappe-cache-breaks-multitenancy` |
| `rules/frappe_correctness.py` | 183 | ok | `frappe-cache-breaks-multitenancy` |
| `rules/frappe_correctness.py` | 186 | ok | `frappe-cache-breaks-multitenancy` |
| `rules/frappe_correctness.py` | 190 | ruleid | `frappe-no-functional-code` |
| `rules/frappe_correctness.py` | 193 | ruleid | `frappe-no-functional-code` |
| `rules/frappe_correctness.py` | 196 | ruleid | `frappe-no-functional-code` |
| `rules/frappe_correctness.py` | 200 | ruleid | `frappe-monkey-patching-not-allowed` |
| `rules/frappe_correctness.py` | 206 | ruleid | `frappe-monkey-patching-not-allowed` |
| `rules/frappe_correctness.py` | 211 | ruleid | `frappe-monkey-patching-not-allowed` |
| `rules/frappe_correctness.py` | 217 | ok | `frappe-single-value-type-safety` |
| `rules/frappe_correctness.py` | 223 | ruleid | `frappe-enqueue-without-after-commit` |
| `rules/frappe_correctness.py` | 227 | ruleid | `frappe-enqueue-without-after-commit` |
| `rules/frappe_correctness.py` | 231 | ruleid | `frappe-enqueue-without-after-commit` |
| `rules/frappe_correctness.py` | 237 | ok | `frappe-enqueue-without-after-commit` |
| `rules/frappe_correctness.py` | 241 | ok | `frappe-enqueue-without-after-commit` |
| `rules/frappe_correctness.py` | 245 | ok | `frappe-enqueue-without-after-commit` |
| `rules/frappe_correctness.py` | 249 | ok | `frappe-enqueue-without-after-commit` |
| `rules/frappe_correctness.py` | 255 | ruleid | `frappe-test-whitelist-missing-protection` |
| `rules/frappe_correctness.py` | 260 | ok | `frappe-test-whitelist-missing-protection` |
| `rules/frappe_correctness.py` | 265 | ruleid | `frappe-test-whitelist-missing-protection` |
| `rules/frappe_correctness.py` | 270 | ok | `frappe-test-whitelist-missing-protection` |
| `rules/hooks.py` | 3 | ruleid | `override-doctype-class` |
| `rules/hooks.py` | 6 | ruleid | `override-doctype-class` |
| `rules/hooks.py` | 11 | ok | `override-doctype-class` |
| `rules/hooks.py` | 14 | ok | `override-doctype-class` |
| `rules/hooks.py` | 23 | ok | `override-doctype-class` |
| `rules/report.py` | 4 | ruleid | `frappe-missing-translate-function-in-report-python` |
| `rules/report.py` | 7 | ruleid | `frappe-missing-translate-function-in-report-python` |
| `rules/report.py` | 11 | ok | `frappe-missing-translate-function-in-report-python` |
| `rules/report.py` | 14 | ok | `frappe-missing-translate-function-in-report-python` |
| `rules/security/format_string_injection.py` | 8 | ruleid | `frappe-format-string-injection` |
| `rules/security/format_string_injection.py` | 14 | ruleid | `frappe-format-string-injection` |
| `rules/security/format_string_injection.py` | 22 | ok | `frappe-format-string-injection` |
| `rules/security/format_string_injection.py` | 28 | ok | `frappe-format-string-injection` |
| `rules/security/format_string_injection.py` | 31 | ok | `frappe-format-string-injection` |
| `rules/security/format_string_injection.py` | 37 | ok | `frappe-format-string-injection` |
| `rules/security/rce.py` | 2 | ruleid | `frappe-codeinjection-eval` |
| `rules/security/whitelisted.py` | 6 | ruleid | `missing-argument-type-hint` |
| `rules/security/whitelisted.py` | 11 | ok | `missing-argument-type-hint` |
| `rules/security/whitelisted.py` | 16 | ok | `missing-argument-type-hint` |
| `rules/security/whitelisted.py` | 21 | ok | `missing-argument-type-hint` |
| `rules/security/whitelisted.py` | 27 | ruleid | `missing-argument-type-hint` |
| `rules/security/whitelisted.py` | 36 | ruleid | `whitelisted-side-effect-on-get` |
| `rules/security/whitelisted.py` | 42 | ruleid | `whitelisted-side-effect-on-get` |
| `rules/security/whitelisted.py` | 49 | ruleid | `whitelisted-side-effect-on-get` |
| `rules/security/whitelisted.py` | 55 | ruleid | `whitelisted-side-effect-on-get` |
| `rules/security/whitelisted.py` | 61 | ok | `whitelisted-side-effect-on-get` |
| `rules/security/whitelisted.py` | 67 | ok | `whitelisted-side-effect-on-get` |
| `rules/security/whitelisted.py` | 73 | ok | `whitelisted-side-effect-on-get` |
| `rules/security/whitelisted.py` | 79 | ruleid | `whitelisted-side-effect-on-get` |
| `rules/security/whitelisted.py` | 85 | ruleid | `whitelisted-side-effect-on-get` |
| `rules/security/whitelisted.py` | 91 | ok | `whitelisted-side-effect-on-get` |
| `rules/security/whitelisted.py` | 97 | ruleid | `whitelisted-side-effect-on-get` |
| `rules/security/whitelisted.py` | 103 | ruleid | `whitelisted-side-effect-on-get` |
| `rules/security/whitelisted.py` | 109 | ruleid | `whitelisted-side-effect-on-get` |
| `rules/security/whitelisted.py` | 115 | ruleid | `whitelisted-side-effect-on-get` |
| `rules/security/whitelisted.py` | 121 | ok | `whitelisted-side-effect-on-get` |
| `rules/security/whitelisted.py` | 126 | ok | `whitelisted-side-effect-on-get` |
| `rules/security/whitelisted.py` | 132 | ok | `whitelisted-side-effect-on-get` |
| `rules/translate.js` | 1 | ruleid | `frappe-translation-empty-string` |
| `rules/translate.js` | 3 | ruleid | `frappe-translation-empty-string` |
| `rules/translate.js` | 6 | ruleid | `frappe-translation-variable-only` |
| `rules/translate.js` | 8 | ruleid | `frappe-translation-variable-only` |
| `rules/translate.js` | 10 | ruleid | `frappe-translation-variable-only` |
| `rules/translate.js` | 13 | ok | `frappe-translation-js-formatting` |
| `rules/translate.js` | 16 | ruleid | `frappe-translation-js-formatting` |
| `rules/translate.js` | 19 | ok | `frappe-translation-js-formatting` |
| `rules/translate.js` | 23 | ok | `frappe-translation-trailing-spaces` |
| `rules/translate.js` | 26 | ruleid | `frappe-translation-trailing-spaces` |
| `rules/translate.js` | 28 | ruleid | `frappe-translation-trailing-spaces` |
| `rules/translate.js` | 30 | ruleid | `frappe-translation-trailing-spaces` |
| `rules/translate.js` | 33 | ok | `frappe-translation-js-splitting` |
| `rules/translate.js` | 36 | todoruleid | `frappe-translation-js-splitting` |
| `rules/translate.js` | 39 | ruleid | `frappe-translation-js-splitting` |
| `rules/translate.js` | 42 | ruleid | `frappe-translation-js-splitting` |
| `rules/translate.js` | 46 | ok | `frappe-translation-js-splitting` |
| `rules/translate.js` | 49 | ruleid | `frappe-translation-js-splitting` |
| `rules/translate.py` | 7 | ok | `frappe-translation-python-formatting` |
| `rules/translate.py` | 10 | ruleid | `frappe-translation-python-formatting` |
| `rules/translate.py` | 12 | ruleid | `frappe-translation-python-formatting` |
| `rules/translate.py` | 15 | ruleid | `frappe-translation-python-formatting` |
| `rules/translate.py` | 18 | ruleid | `frappe-translation-python-formatting` |
| `rules/translate.py` | 23 | ruleid | `frappe-translation-python-formatting` |
| `rules/translate.py` | 29 | ok | `frappe-translation-python-formatting` |
| `rules/translate.py` | 32 | ok | `frappe-translation-python-splitting` |
| `rules/translate.py` | 36 | ok | `frappe-translation-python-splitting` |
| `rules/translate.py` | 41 | ruleid | `frappe-translation-trailing-spaces` |
| `rules/translate.py` | 43 | ruleid | `frappe-translation-trailing-spaces` |
| `rules/translate.py` | 45 | ruleid | `frappe-translation-trailing-spaces` |
| `rules/translate.py` | 48 | ok | `frappe-translation-trailing-spaces` |
| `rules/translate.py` | 51 | ruleid | `frappe-translation-python-splitting` |
| `rules/translate.py` | 55 | ruleid | `frappe-translation-empty-string` |
| `rules/translate.py` | 57 | ruleid | `frappe-translation-empty-string` |
| `rules/translate.py` | 60 | ruleid | `frappe-translation-variable-only` |
| `rules/translate.py` | 62 | ruleid | `frappe-translation-variable-only` |
| `rules/translate.py` | 64 | ruleid | `frappe-translation-variable-only` |
| `rules/translate.py` | 68 | ok | `frappe-translation-python-splitting` |
| `rules/ux.js` | 2 | ok | `frappe-missing-translate-function-js` |
| `rules/ux.js` | 5 | ruleid | `frappe-missing-translate-function-js` |
| `rules/ux.js` | 8 | ok | `frappe-missing-translate-function-js` |
| `rules/ux.js` | 11 | ruleid | `frappe-missing-translate-function-js` |
| `rules/ux.js` | 14 | ok | `frappe-missing-translate-function-js` |
| `rules/ux.js` | 18 | ruleid | `frappe-missing-translation-button-text` |
| `rules/ux.js` | 23 | ok | `frappe-missing-translation-button-text` |
| `rules/ux.py` | 5 | ruleid | `frappe-missing-translate-function-python` |
| `rules/ux.py` | 8 | ruleid | `frappe-missing-translate-function-python` |
| `rules/ux.py` | 11 | ruleid | `frappe-missing-translate-function-python` |
| `rules/ux.py` | 14 | ruleid | `frappe-missing-translate-function-python` |
| `rules/ux.py` | 18 | ok | `frappe-missing-translate-function-python` |
| `rules/ux.py` | 21 | ok | `frappe-missing-translate-function-python` |
| `rules/ux.py` | 24 | ok | `frappe-missing-translate-function-python` |
| `rules/ux.py` | 27 | ok | `frappe-missing-translate-function-python` |
| `rules/ux.py` | 30 | ok | `frappe-missing-translate-function-python` |
| `rules/ux.py` | 35 | ruleid | `frappe-missing-translate-function-python` |
| `rules/ux.py` | 38 | ok | `frappe-missing-translate-function-python` |
| `rules/ux.py` | 41 | ok | `frappe-missing-translate-function-python` |
| `rules/ux.py` | 44 | ruleid | `frappe-missing-translate-function-python` |
| `rules/ux.py` | 47 | ok | `frappe-missing-translate-function-python` |

#### 4. Pinned upstream parity inputs

All 27 exact files are included under `test-inputs/upstream/`. The manifest verifies their original SHA-256 and bytes. The historical upstream CI file is a fixture, not the extension release workflow.

| Relative fixture path | SHA-256 | Bytes |
| --- | --- | --- |
| LICENSE | abf723bf3ba8076007029ae128f8894aec378d23c2a59beae3f670d416a39dc9 | 1109 |
| Makefile | 5384a3bc9c00948ac6eeaf1af4d8a30ccbffd05f9c9b85065b6dbd3ac55fbb44 | 103 |
| .github/workflows/ci.yml | fc410c9524b4b87cc569394c00e1924976c20e725a9fcfbe9961a6a68c0ca1cc | 278 |
| rules/code_quality.py | 1f64166dae8ae97ef91ac981511dd2bd68e71167aee103ed06c0f9e22e641775 | 1595 |
| rules/code_quality.yml | 50406a71656e54d3840b5757e5f8db435f3c576f71cc2eaa06a6c1d9b3de9e07 | 2079 |
| rules/frappe_correctness.js | 489f2cdd3e8855d3b087ef9869116f9b9f40f2ed7e2f36dd89f7c8548caf3fc5 | 79 |
| rules/frappe_correctness.py | 1381b0b81ff8ee3bf45f96efbc366ef7d7e42158df6f7d39c0679df9ae6879a5 | 7019 |
| rules/frappe_correctness.yml | 6537ce6fae62a3ab8719e8ba4828701c468425b513053ddace6073cbeebc2231 | 12887 |
| rules/hooks.py | 3d535f0447ed91c73846e601e8fbe791aac42f472cc3862cc106febee4b9e5a4 | 620 |
| rules/hooks.yml | e3cd2cab1c7585b963a024d00118bcd6e9ae6d565ba7937e2d483ee8c06c7995 | 534 |
| rules/report.py | 1a8051a8b7664f7abd3ed7df4f90d92f7c8bfe48fdfdbc1d7bcb47e96b5f834f | 371 |
| rules/report.yml | 9603dd9b751d3db14999f0a8516c0bdcbf5faf45622d674a891ab2197859ece5 | 1223 |
| rules/security/authorization.yml | b7c1acaa87ee259d572fea5dc3843aa30f5e79278ef26bc05159042fdfe4eee2 | 573 |
| rules/security/filesystem.yml | 21b0e501b6710731917d09148234f41ce82d8d02379d357b77c457f27177e05e | 328 |
| rules/security/format_string_injection.py | c424d4f3d0a42d52e7defb1586ea0a829bbebbdfb66dc84b3cfb472d6a1a8451 | 784 |
| rules/security/format_string_injection.yml | 8c293287700304086f4cca45eb2a7b1a78368107bfce061762ed0770f24056d7 | 1054 |
| rules/security/rce.py | 9115fc011565cb6486b7d2503f9c1b6efc648f979981124f5e5d0c644780bc1b | 76 |
| rules/security/rce.yml | ef3613a991be46cafde7e9caf8a418a94ddc17763bcb434945d31c6b6b0c671a | 866 |
| rules/security/sql.yml | 219f3436665cfb2cf57df4bf783c137afcfa86e13a98b693b0814edf73c34d7c | 861 |
| rules/security/whitelisted.py | 92205341d2fed4269830bca58317e2682a0ccaeee07b3eb50d2c98c14f964919 | 3007 |
| rules/security/whitelisted.yml | 64a1b4f2b34eb927d1bd9f71298d30497af88f47580306d533a32621fab5cd21 | 2993 |
| rules/translate.js | 7d8bc9486abbbd006b46c5f34fbb0e95aa6fd1b04a459b478cfe08f08cc5643b | 1502 |
| rules/translate.py | 8a42ff0bd7c11e871ccc1703b1404e57e1c7990e93f6ff705009c438a12271ee | 2181 |
| rules/translate.yml | ea8560f305810f69c0c6bdfc2e079f565f0a7b2d0bf9fc3904c2eb246af2ce99 | 3126 |
| rules/ux.js | 7893dd2133a2f9e18a3ee87fabf95dc6649770354ad760cc453c16a9d13c47be | 664 |
| rules/ux.py | f95e8c80fcf082210ec3db496609099e2aac48cccc9c2ca0b78769c360377518 | 1297 |
| rules/ux.yml | b8f42126483ec70341a8928b9768440e43dd9061a15d923ef4fb667f7fd62e3a | 2458 |

#### 5. Branch-to-acceptance case groups

These are concrete family group allocations; within a group use the domain, exact branch, and individual input/outcome in the approved scenario row. A shared group does not imply every member matches every branch; only its relevant parameter cases count. P21-A requires actual collected case-level proof, including positive, negative and applicable uncertain cases. No source implementation or runtime test is certified by this allocation.

| Canonical rule | Branch | Required primary case group(s) |
|---|---|---|
| FR-SYS-001 | `python` | P04 syntax/fact tests; P06 mandatory syntax; P20-T07; P21-B system matrix |
| FR-SYS-001 | `javascript` | P04 syntax/fact tests; P06 mandatory syntax; P20-T07; P21-B system matrix |
| FR-SYS-001 | `json` | P04 syntax/fact tests; P06 mandatory syntax; P20-T07; P21-B system matrix |
| FR-SYS-001 | `embedded-expression` | P04 syntax/fact tests; P06 mandatory syntax; P20-T07; P21-B system matrix |
| FR-SYS-002 | `protected-core` | P19-T49,75 |
| FR-DT-001 | `python-reference` | P07-T01–03,07–09 |
| FR-DT-001 | `javascript-reference` | P07-T04,07–09 |
| FR-DT-001 | `hook-key` | P07-T05,07–09 |
| FR-DT-001 | `fixture-doctype` | P07-T06,07–09 |
| FR-DT-002 | `python-reference` | P07-T10–14,17–18 |
| FR-DT-002 | `javascript-reference` | P07-T15–18 |
| FR-DT-002 | `expression-reference` | P07-T19–20 |
| FR-DT-002 | `fixture-filter` | P07-T21 |
| FR-DT-003 | `link-table` | P07-T22–23,26 |
| FR-DT-003 | `fetch-from` | P07-T24–26 |
| FR-DT-004 | `single-read-api` | P07-T27,32,37,43 |
| FR-DT-004 | `single-read-js` | P07-T28,32 |
| FR-DT-004 | `structural-single-read` | P07-T29–32; P13-T37–39 |
| FR-DT-005 | `controller-lifecycle` | P07-T33–34 |
| FR-DT-006 | `structural-single-write` | P07-T35–36; P13-T40–42 |
| FR-DT-007 | `python-table-operation` | P07-T38,40 |
| FR-DT-007 | `javascript-table-operation` | P07-T39–40 |
| FR-HK-001 | `python-target` | P08-T01–06 |
| FR-HK-002 | `permission-query` | P08-T07–09 |
| FR-HK-003 | `has-permission` | P08-T10–12 |
| FR-HK-004 | `doc-event` | P08-T13–15 |
| FR-HK-005 | `event-key` | P08-T16–17,50 |
| FR-HK-006 | `website-context` | P08-T18 |
| FR-HK-006 | `website-cache` | P08-T19 |
| FR-HK-006 | `social-login` | P08-T20 |
| FR-HK-007 | `target-kind` | P08-T21–23 |
| FR-HK-008 | `controller-conflict` | P08-T24–25,27–29 |
| FR-HK-008 | `endpoint-conflict` | P08-T26–29 |
| FR-HK-009 | `override-whitelist` | P08-T30–32 |
| FR-HK-010 | `unknown-hook` | P08-T33–35 |
| FR-HK-011 | `scheduler-event` | P08-T36–37 |
| FR-HK-012 | `deprecated-hook` | P08-T38–39 |
| FR-HK-013 | `asset-path` | P08-T40–41 |
| FR-HK-014 | `opaque-expression` | P08-T42–44 |
| FR-HK-015 | `override-policy` | P08-T45–47; P14-T32 |
| FR-HK-016 | `after-save` | P08-T48–50; P13-T43–45 |
| FR-API-001 | `python-api` | P09-T01–02 |
| FR-API-001 | `javascript-api` | P10-T01–04 |
| FR-API-001 | `hook-event` | P16-T71; P08-T17,37,39,65; P06-T21 |
| FR-API-002 | `python-api` | P09-T03,06 |
| FR-API-002 | `javascript-api` | P10-T05–06 |
| FR-API-003 | `python-keyword` | P09-T04–06 |
| FR-API-004 | `enqueue-target` | P09-T07–11 |
| FR-API-005 | `endpoint-target` | P10-T07–19,25–32 |
| FR-API-005 | `endpoint-whitelist` | P10-T07–09,14–19,25–32 |
| FR-API-006 | `callable-target` | P09-T12,14 |
| FR-API-006 | `callable-whitelist` | P09-T13–14 |
| FR-API-007 | `python-call` | P09-T15–20 |
| FR-API-007 | `javascript-call` | P10-T07,10–12,16–18,20–32 |
| FR-TX-001 | `controller-commit` | P09-T21–23,25–26 |
| FR-TX-001 | `event-handler-commit` | P09-T24–26 |
| FR-TX-001 | `general-commit` | P13-T28–30 |
| FR-TX-002 | `direct-mutation` | P13-T07–09 |
| FR-TX-002 | `helper-mutation` | P13-T10–12 |
| FR-TX-003 | `enqueue-timing` | P13-T49–51 |
| FR-TX-004 | `hook-side-effect` | P09-T51–54 |
| FR-PF-001 | `query-loop` | P09-T44–47 |
| FR-PT-001 | `target-module` | P11-T01–03,08,24–25 |
| FR-PT-001 | `execute-function` | P11-T01,04–08,24–25 |
| FR-PT-002 | `duplicate-entry` | P11-T09–12,24 |
| FR-PT-003 | `unregistered-module` | P11-T13–16 |
| FR-PT-004 | `section-entry` | P11-T17–25 |
| FR-FX-001 | `unfiltered-export` | P11-T26–37 |
| FR-QL-001 | `single-args` | P12-T01–07 |
| FR-QL-002 | `in-list` | P12-T08–15 |
| FR-QL-003 | `get-doc-dict` | P12-T16–23 |
| FR-QL-004 | `doctype-print` | P13-T13–15 |
| FR-QL-005 | `map-filter` | P13-T16–18 |
| FR-QL-006 | `debug-argument` | P13-T19–21 |
| FR-CR-001 | `site-bound-assignment` | P13-T01–03 |
| FR-CR-002 | `raw-cache` | P13-T04–06 |
| FR-CR-003 | `iteration-mutation` | P13-T22–24 |
| FR-CR-004 | `duplicate-key` | P13-T25–27 |
| FR-CR-005 | `redis-flush` | P13-T31–33 |
| FR-CR-006 | `proxy-assignment` | P13-T34–36 |
| FR-CR-007 | `orderby-order` | P13-T46–48 |
| FR-CR-008 | `global-cur-frm` | P10-T33–38; P13-T52–54 |
| FR-CR-009 | `debounce-call` | P13-T55–57 |
| FR-CR-010 | `monkey-patch` | P13-T61–63 |
| FR-CR-011 | `cached-doc-mutation` | P09-T48–50 |
| FR-CR-012 | `child-form-script` | P10-T39–42 |
| FR-SEC-001 | `native-sql` | P09-T27–32 |
| FR-SEC-001 | `upstream-sql` | P15-T30–39 |
| FR-SEC-002 | `guest-safeguards` | P09-T33–36 |
| FR-SEC-002 | `guest-exposure` | P15-T46–50 |
| FR-SEC-003 | `unfiltered-delete` | P09-T37–38 |
| FR-SEC-004 | `ignored-permission` | P12-T24–34 |
| FR-SEC-005 | `permission-bypass` | P09-T39–43 |
| FR-SEC-006 | `realtime-scope` | P13-T58–60 |
| FR-SEC-007 | `test-whitelist` | P13-T64–66 |
| FR-SEC-008 | `role-all` | P15-T01–05 |
| FR-SEC-009 | `set-user` | P15-T06–09 |
| FR-SEC-010 | `file-access` | P15-T10–13 |
| FR-SEC-011 | `exception-format` | P15-T14–20 |
| FR-SEC-012 | `dynamic-execution` | P15-T21–25 |
| FR-SEC-013 | `template-render` | P15-T26–29 |
| FR-SEC-014 | `endpoint-annotation` | P15-T40–45 |
| FR-SEC-015 | `safe-http-side-effect` | P15-T51–61 |
| FR-TR-001 | `empty-python` | P16-T01–05 |
| FR-TR-001 | `empty-js` | P16-T01–05 |
| FR-TR-001 | `empty-embedded` | P16-T01–05 |
| FR-TR-002 | `placeholder-python` | P16-T06–10 |
| FR-TR-002 | `placeholder-js` | P16-T06–10 |
| FR-TR-002 | `placeholder-embedded` | P16-T06–10 |
| FR-TR-003 | `whitespace-python` | P16-T11–15 |
| FR-TR-003 | `whitespace-js` | P16-T11–15 |
| FR-TR-003 | `whitespace-embedded` | P16-T11–15 |
| FR-TR-004 | `native-format` | P09-T55–57 |
| FR-TR-004 | `upstream-format` | P16-T16–23 |
| FR-TR-005 | `native-template` | P10-T43–48 |
| FR-TR-005 | `upstream-template` | P16-T24–30 |
| FR-TR-005 | `embedded-template` | P16-T24–30 |
| FR-TR-006 | `python-split` | P16-T31–40 |
| FR-TR-006 | `javascript-split` | P16-T31–40 |
| FR-TR-006 | `embedded-split` | P16-T31–40 |
| FR-TR-007 | `label-format` | P16-T41–45 |
| FR-RP-001 | `report-label` | P14-T01–12 |
| FR-RP-002 | `report-option` | P14-T13–24 |
| FR-UX-001 | `native-python-message` | P09-T58–60 |
| FR-UX-001 | `upstream-python-message` | P16-T46–55 |
| FR-UX-001 | `upstream-js-message` | P16-T46–55 |
| FR-UX-002 | `button-label` | P16-T56–60 |

##### Native requirement bindings

| Original requirement | Canonical rule / branch keys | Disposition |
|---|---|---|
| `FR-DT-001` | `FR-DT-001`: `python-reference`, `javascript-reference`, `hook-key` | Covered by canonical rule |
| `FR-DT-002` | `FR-DT-002`: `python-reference`, `javascript-reference` | Covered by canonical rule |
| `FR-DT-003` | `FR-DT-003`: `link-table`, `fetch-from` | Covered by canonical rule |
| `FR-DT-004` | `FR-DT-004`: `single-read-api`, `single-read-js` | Covered by canonical rule |
| `FR-DT-005` | `FR-DT-005`: `controller-lifecycle` | Covered by canonical rule |
| `FR-HK-001` | `FR-HK-001`: `python-target` | Covered by canonical rule |
| `FR-HK-002` | `FR-HK-002`: `permission-query` | Covered by canonical rule |
| `FR-HK-003` | `FR-HK-003`: `has-permission` | Covered by canonical rule |
| `FR-HK-004` | `FR-HK-004`: `doc-event` | Covered by canonical rule |
| `FR-HK-005` | `FR-HK-005`: `event-key` | Covered by canonical rule |
| `FR-HK-006` | `FR-HK-006`: `website-context`, `website-cache`, `social-login` | Covered by canonical rule |
| `FR-HK-007` | `FR-HK-001`: `python-target`; `FR-HK-007`: `target-kind`; `FR-HK-009`: `override-whitelist` | Split by distinct concerns |
| `FR-HK-008` | `FR-HK-008`: `controller-conflict`, `endpoint-conflict` | Covered by canonical rule |
| `FR-JS-001` | `FR-API-005`: `endpoint-target`, `endpoint-whitelist` | Covered by canonical rule |
| `FR-JS-002` | `FR-CR-012`: `child-form-script` | Covered by canonical rule |
| `FR-JS-003` | `FR-TR-005`: `native-template` | Covered by canonical rule |
| `FR-PT-001` | `FR-PT-001`: `target-module`, `execute-function` | Covered by canonical rule |
| `FR-PT-002` | `FR-PT-002`: `duplicate-entry` | Covered by canonical rule |
| `FR-PT-003` | `FR-FX-001`: `unfiltered-export` | Covered by canonical rule |
| `FR-PY-001` | `FR-TX-001`: `controller-commit`, `event-handler-commit` | Covered by canonical rule |
| `FR-PY-002` | `FR-SEC-001`: `native-sql` | Covered by canonical rule |
| `FR-PY-003` | `FR-SEC-002`: `guest-safeguards` | Covered by canonical rule |
| `FR-PY-004` | `FR-SEC-003`: `unfiltered-delete` | Covered by canonical rule |
| `FR-PY-005` | `FR-API-004`: `enqueue-target` | Covered by canonical rule |
| `FR-PY-006` | `FR-TR-004`: `native-format` | Covered by canonical rule |
| `FR-PY-007` | `FR-UX-001`: `native-python-message` | Covered by canonical rule |
| `FR-PY-008` | `FR-SEC-005`: `permission-bypass` | Covered by canonical rule |
| `FR-PY-009` | `FR-PF-001`: `query-loop` | Covered by canonical rule |
| `FR-PY-010` | `FR-CR-011`: `cached-doc-mutation` | Covered by canonical rule |
| `FR-PY-011` | `FR-TX-004`: `hook-side-effect` | Covered by canonical rule |

##### Upstream requirement bindings

| Requirement | Exact YAML ID | YAML language set | Canonical rule / branch keys | Source YAML path |
|---|---|---|---|---|
| `FR-SG-001` | `overusing-args` | python | `FR-QL-001`: `single-args` | `rules/code_quality.yml` |
| `FR-SG-002` | `use-vanilla-js-include` | javascript | `FR-QL-002`: `in-list` | `rules/code_quality.yml` |
| `FR-SG-003` | `useless-get-doc-dict` | python | `FR-QL-003`: `get-doc-dict` | `rules/code_quality.yml` |
| `FR-SG-004` | `unchecked-frappe-permission-call` | python | `FR-SEC-004`: `ignored-permission` | `rules/code_quality.yml` |
| `FR-SG-101` | `frappe-breaks-multitenancy` | python | `FR-CR-001`: `site-bound-assignment` | `rules/frappe_correctness.yml` |
| `FR-SG-102` | `frappe-cache-breaks-multitenancy` | python | `FR-CR-002`: `raw-cache` | `rules/frappe_correctness.yml` |
| `FR-SG-103` | `frappe-modifying-but-not-comitting` | python | `FR-TX-002`: `direct-mutation` | `rules/frappe_correctness.yml` |
| `FR-SG-104` | `frappe-modifying-but-not-comitting-other-method` | python | `FR-TX-002`: `helper-mutation` | `rules/frappe_correctness.yml` |
| `FR-SG-105` | `frappe-print-function-in-doctypes` | python | `FR-QL-004`: `doctype-print` | `rules/frappe_correctness.yml` |
| `FR-SG-106` | `frappe-no-functional-code` | python | `FR-QL-005`: `map-filter` | `rules/frappe_correctness.yml` |
| `FR-SG-107` | `frappe-query-debug-statement` | python | `FR-QL-006`: `debug-argument` | `rules/frappe_correctness.yml` |
| `FR-SG-108` | `frappe-modifying-child-tables-while-iterating` | python | `FR-CR-003`: `iteration-mutation` | `rules/frappe_correctness.yml` |
| `FR-SG-109` | `frappe-same-key-assigned-twice` | python | `FR-CR-004`: `duplicate-key` | `rules/frappe_correctness.yml` |
| `FR-SG-110` | `frappe-manual-commit` | python | `FR-TX-001`: `general-commit` | `rules/frappe_correctness.yml` |
| `FR-SG-111` | `frappe-redis-flush` | python | `FR-CR-005`: `redis-flush` | `rules/frappe_correctness.yml` |
| `FR-SG-112` | `frappe-overriding-local-proxies` | python | `FR-CR-006`: `proxy-assignment` | `rules/frappe_correctness.yml` |
| `FR-SG-113` | `frappe-single-value-type-safety` | python | `FR-DT-004`: `structural-single-read` | `rules/frappe_correctness.yml` |
| `FR-SG-114` | `frappe-set-value-semantics` | python | `FR-DT-006`: `structural-single-write` | `rules/frappe_correctness.yml` |
| `FR-SG-115` | `frappe-after-save-controller-hook` | python | `FR-HK-016`: `after-save` | `rules/frappe_correctness.yml` |
| `FR-SG-116` | `frappe-qb-incorrect-order-usage` | python | `FR-CR-007`: `orderby-order` | `rules/frappe_correctness.yml` |
| `FR-SG-117` | `frappe-enqueue-without-after-commit` | python | `FR-TX-003`: `enqueue-timing` | `rules/frappe_correctness.yml` |
| `FR-SG-118` | `frappe-cur-frm-usage` | javascript | `FR-CR-008`: `global-cur-frm` | `rules/frappe_correctness.yml` |
| `FR-SG-119` | `frappe-incorrect-debounce` | javascript | `FR-CR-009`: `debounce-call` | `rules/frappe_correctness.yml` |
| `FR-SG-120` | `frappe-realtime-pick-room` | python | `FR-SEC-006`: `realtime-scope` | `rules/frappe_correctness.yml` |
| `FR-SG-121` | `frappe-monkey-patching-not-allowed` | python | `FR-CR-010`: `monkey-patch` | `rules/frappe_correctness.yml` |
| `FR-SG-122` | `frappe-test-whitelist-missing-protection` | python | `FR-SEC-007`: `test-whitelist` | `rules/frappe_correctness.yml` |
| `FR-SG-201` | `override-doctype-class` | python | `FR-HK-015`: `override-policy` | `rules/hooks.yml` |
| `FR-SG-301` | `frappe-missing-translate-function-in-report-python` | python | `FR-RP-001`: `report-label` | `rules/report.yml` |
| `FR-SG-302` | `frappe-translated-values-in-business-logic` | javascript | `FR-RP-002`: `report-option` | `rules/report.yml` |
| `FR-SG-401` | `relaxed-permissions` | json | `FR-SEC-008`: `role-all` | `rules/security/authorization.yml` |
| `FR-SG-402` | `frappe-setuser` | python | `FR-SEC-009`: `set-user` | `rules/security/authorization.yml` |
| `FR-SG-403` | `frappe-security-file-traversal` | python | `FR-SEC-010`: `file-access` | `rules/security/filesystem.yml` |
| `FR-SG-404` | `frappe-format-string-injection` | python | `FR-SEC-011`: `exception-format` | `rules/security/format_string_injection.yml` |
| `FR-SG-405` | `frappe-codeinjection-eval` | python | `FR-SEC-012`: `dynamic-execution` | `rules/security/rce.yml` |
| `FR-SG-406` | `frappe-ssti` | python | `FR-SEC-013`: `template-render` | `rules/security/rce.yml` |
| `FR-SG-407` | `frappe-sql-format-injection` | python | `FR-SEC-001`: `upstream-sql` | `rules/security/sql.yml` |
| `FR-SG-408` | `missing-argument-type-hint` | python | `FR-SEC-014`: `endpoint-annotation` | `rules/security/whitelisted.yml` |
| `FR-SG-409` | `guest-whitelisted-method` | python | `FR-SEC-002`: `guest-exposure` | `rules/security/whitelisted.yml` |
| `FR-SG-410` | `whitelisted-side-effect-on-get` | python | `FR-SEC-015`: `safe-http-side-effect` | `rules/security/whitelisted.yml` |
| `FR-SG-501` | `frappe-translation-empty-string` | python, javascript, json | `FR-TR-001`: `empty-python`, `empty-js`, `empty-embedded` | `rules/translate.yml` |
| `FR-SG-502` | `frappe-translation-variable-only` | python, javascript, json | `FR-TR-002`: `placeholder-python`, `placeholder-js`, `placeholder-embedded` | `rules/translate.yml` |
| `FR-SG-503` | `frappe-translation-trailing-spaces` | python, javascript, json | `FR-TR-003`: `whitespace-python`, `whitespace-js`, `whitespace-embedded` | `rules/translate.yml` |
| `FR-SG-504` | `frappe-translation-python-formatting` | python | `FR-TR-004`: `upstream-format` | `rules/translate.yml` |
| `FR-SG-505` | `frappe-translation-js-formatting` | javascript, json | `FR-TR-005`: `upstream-template`, `embedded-template` | `rules/translate.yml` |
| `FR-SG-506` | `frappe-translation-python-splitting` | python | `FR-TR-006`: `python-split` | `rules/translate.yml` |
| `FR-SG-507` | `frappe-translation-js-splitting` | javascript, json | `FR-TR-006`: `javascript-split`, `embedded-split` | `rules/translate.yml` |
| `FR-SG-508` | `frappe-untranslated-label-in-translated-message` | python | `FR-TR-007`: `label-format` | `rules/translate.yml` |
| `FR-SG-601` | `frappe-missing-translate-function-python` | python | `FR-UX-001`: `upstream-python-message` | `rules/ux.yml` |
| `FR-SG-602` | `frappe-missing-translate-function-js` | javascript | `FR-UX-001`: `upstream-js-message` | `rules/ux.yml` |
| `FR-SG-603` | `frappe-missing-translation-button-text` | javascript | `FR-UX-002`: `button-label` | `rules/ux.yml` |

#### P21-I-action-coverage-matrix — operative technical contract

#### Original action requirements

| Requirement | Action IDs (prefix `frappe.fix.`) | Disposition |
| --- | --- | --- |
| F049 | replace-doctype | Explicit indexed choice |
| F050 | replace-field | Explicit same-schema choice |
| F051 | install-app | Confirmed typed command |
| F052 | single-read; review-finding | Only verified scalar conversion; list/read-shape and reverse guidance |
| F053 | review-finding | Hook signature and navigation only; no auto signature changes |
| F054 | replace-hook-key | Verified event selection |
| F055 | review-finding | Controller architecture guidance; HK-008/HK-015; no rewrite |
| F056 | review-finding | API-005 endpoint-whitelist; HK-009; no exposure |
| F057 | parameterize-sql | Reviewed value binding |
| F058 | add-rate-limiter | Native missing rate evidence only |
| F059 | format-python-after-translation; format-js-after-translation | Verified reviewed format migration |
| F060 | wrap-user-message | Reviewed wrapper and import |
| F061 | scaffold-patch | Exclusive missing module stub |

P18-T111 verifies all 13 original dispositions against the registered action catalogue; the named providers above retain positive and rejection cases.

#### P22-performance-and-packaging — operative technical contract

#### 1. Scope and normative status

P21 approved; retain all 1,011 mandatory P06–P20 families, 135 earlier infrastructure references, 86 rules, 127 branches, 55 actions, 50 selectors/58 assignments and 166 annotated parameters. P06-D remains deferred. P22 defines 40 additional mandatory packaging/performance scenario families (P22-D), not executed tests. No runtime/host gate is passed. This is the last technical design proposal before P23 independent consistency review and P24 consolidated delivery. Native parser selection is conditional; failure requires a scoped owner-approved change, not a fallback. No source edits, installs or runtime execution authorized.

#### 2. Source-grounded decisions

| Actual supplied path / symbol | Existing constraint | Target disposition |
|---|---|---|
| `noxfile.py::_install_bundle`, `_setup_template_environment`, `build_package` | pip `--implementation py`, `--upgrade`, no deps; setup/build regenerates locks, npm install | Separate explicit lock maintenance from deterministic offline staging; never mutate locks during verification |
| `python/requirements.in`, `requirements.txt` | Seven pinned pure dependencies in runtime lock, no hashes despite compile comment | Preserve pins, add two native packages in separate exact wheel manifest, hashes for all wheels |
| `python/requirements-dev.txt`, `python/tests/requirements.txt`, `runtime.txt` | Development pins, test lock generated on 3.14.10, test dependencies include native ujson | Verify all supported interpreter cells; no test libs in VSIX |
| `.nvmrc`, `package-lock.json`, `package.json` | Node 22 major only; lock v3; webpack entry dist/extension.js; VS Code ^1.109.0 | Preserve dependency graph, pin exact build runtime, align minimum-host types/API usage through P23 |
| `webpack.config.js` | Node target, vscode external, production source-map | Preserve extension entry and mapping; exclude build-only inputs |
| `.vscodeignore` | Excludes tests, requirements, dist-info, dev tooling; no requirements/implementation-plan exclusions | Exclude final design docs from VSIX; retain native manifests, license and required package metadata |
| `.github/workflows/ci.yml`, `release.yml` | Ubuntu-only pure bundle, CI 3.11/3.14, release 3.14; tag publish builds again | Target-aware deterministic staging, verify exact candidate package before publish; environment-specific verification |
| `.devcontainer/docker-compose.yml`, `devcontainer.json`, `setup-bench.sh` | Moving bench:latest, redis:alpine, MariaDB 11.8; postCreate installs and initializes branch | Separate disposable verification project with immutable pins; never rewrite existing user bench mount/volume |
| `typescript/src/common/constants.ts`, `python.ts`, `server.ts`, `extension.ts` | Minimum Python 3.11, interpreter selection on extension host, process launch; no upper/native ABI gate | Preserve selection; check actual server ABI and host target, not UI OS |
| `python/lsp_server.py`, `mcp_stdio.py` bootstrap | bundled/libs inserted or appended according to import strategy | Shared exact native bundle selection before parser import; no alternate native parser |
| `bench_graph.py::CacheStore`, `python_source.py::python_source` | SQLite WAL, staged index, bounded shared Python source cache | Preserve index and cache lifecycle; P19 schema v7, measure digest scan and retained memory |
| `python/tests/test_bench_engine.py`, `test_semantic_tokens.py`, `test_schema_and_validator.py`, `test_skills_and_packaging.py` | Existing regression checks for WAL, incremental index, parser reuse, packaging; no complete measured large benchmark | Preserve tests, add focused instrumentation and installed package gates |

#### 3. Package design

Propose tree-sitter==0.25.2 and tree-sitter-javascript==0.25.0, candidate pins only. Platform-specific VSIX with four CPython-minor native binding payloads and one stable-ABI JS grammar per target; use existing pure bundle for the remaining packages. Exact wheel filename and SHA-256 per target/ABI must be approved and verified. No pip execution on activation, no global install, no sdist compilation, no scanner fallback. P22-A defines target disposition, bootstrap and proof. Windows/macOS native-host tests cannot be assumed from Linux alone; do not release those cells without actual evidence and owner-approved verification environment. Platform scope changes require owner approval. P22-B defines reproducible build staging, release evidence and package contents.

#### 4. Performance design

P22-C fixes the deterministic synthetic 100-app/100,000-file workload and comparison baseline, separates cold indexing, warm exact hashing, rule analysis, publication, candidate planning and host performance. P22-D retains prior bounds and specifies 40 executable scenario families. All numerical targets are proposed acceptance ceilings, not measurements. No target justifies dropping checks or falsely claiming complete coverage. If caps fail on the agreed workload, investigate and request an explicit adjustment with measurement evidence. P19 storage budget adds bounded pruning of diagnostics only, not deletion of index metadata.

#### 5. Additional implementation paths

No change to 14 rule modules, common validation pipeline, action identities or canonical contracts. Proposed new build-only `build/package_native.py`, `build/native-wheel-lock.json`, `build/verification-pins.json`, `build/verify-package.py`; generated bundle `bundled/native/<target>/cp<minor>/`, `bundled/native/<target>/grammar/`, `bundled/native/manifest.json`; shared bootstrap `python/lsp_common/native_bundle.py` (new, used by LSP and standalone MCP). Test-only `python/tests/diagnostics/test_packaging.py`, `test_performance.py`, `fixtures/benchmark_corpus.py`; reuse P21 actual-host test entrypoint with test-only driver manifest `typescript/test/host/fixture-extension/package.json` to verify installed rather than development extension. Extend existing cache/scheduler counters without new telemetry service. Narrow P02 changes: noxfile, .vscodeignore, Python runtime lock inputs, CI/release workflows, common/constants.ts and bootstrap entrypoints; explicit test-only and packaging paths; devcontainer remains unchanged for ordinary development, verification uses separate immutable Docker project described in B. No unrelated dependency upgrades. P23 must reconcile P21 host command disabling required Python extension, action host gates, evidence names, bounded parser-retention lifecycle and P02 ledger.

#### 6. release requirements

Approve proposed pins, platform-specific layout, conditional support matrix, explicit unsupported interpreter types, hash locks and staging, bounded disk pruning, fixed corpus and numerical thresholds, test paths and 40 mandatory families. P21 V1–V7 and V21-01–11 remain mandatory; no release while any required capability/pin is absent. G5 is a design gate on P22 approval, not evidence of execution. P23 independently reconciles all documents including exact resource contracts. P24 produces only accepted self-contained requirements and implementation instructions, excludes planning/audit history. All generated verification files are external to user's checkout or disposable staging.

#### 7. Appendices

- Native dependencies and platforms
- Reproducible build and deployment
- Performance corpora and budgets
- Acceptance and resource reconciliation

#### P22-A-native-dependencies-and-platforms — operative technical contract

#### 1. Dependency pins and evidence

Preserve existing runtime lock: attrs 26.1.0, cattrs 26.2.1, lsprotocol 2025.0.0, packaging 26.4, parso 0.8.7, pygls 3.0.0, typing-extensions 4.16.0. Proposed native pins: `tree-sitter==0.25.2`, `tree-sitter-javascript==0.25.0`. They are not latest-version recommendations; selected as a concrete feasibility pair with wheel metadata for regular CPython 3.11–3.14 on mainstream platforms. Native imports and grammar ABI compatibility remain NOT_RUN. Both release pages list Python >=3.10, MIT license; wheel publication does not prove import or security suitability. Source: [binding release files](https://pypi.org/project/tree-sitter/0.25.2/#files), [grammar release files](https://pypi.org/project/tree-sitter-javascript/0.25.0/#files). Verify artifacts against publisher SHA-256, license, wheel RECORD and vulnerability policy before acceptance. No actual wheel downloaded or installed. Keep Semgrep outside runtime. SQLite is stdlib sqlite3; record runtime SQLite version, WAL/locking capabilities, do not add alternate SQL library.

Existing Node direct locks (not installed proof):

| Package | Exact version in supplied lock |
|---|---|
| `@vscode/python-extension` | 1.0.6 |
| `dotenv` | 17.4.2 |
| `fs-extra` | 11.4.1 |
| `vscode-languageclient` | 12.0.0 |
| `@types/fs-extra` | 11.0.4 |
| `@types/node` | 22.20.7 |
| `@types/vscode` | 1.146.0 |
| `@vscode/vsce` | 4.1.1 |
| `eslint` | 10.16.0 |
| `prettier` | 3.10.1 |
| `ts-loader` | 9.6.2 |
| `typescript` | 6.0.3 |
| `typescript-eslint` | 8.74.0 |
| `webpack` | 5.113.0 |
| `webpack-cli` | 7.3.1 |

Preserve transitive package-lock.json integrity entries. Node exact patch and npm version not supplied; `.nvmrc` only 22. @types/vscode lock 1.146.0 exceeds declared min ^1.109.0; compile against approved exact minimum-compatible declarations or explicit version API checks, verify actual min host. Propose pinning types to 1.109.0 conditional on artifact availability and compiling all existing features; no silent min-version raise. Nox 2026.10.20, pip-tools 7.7.0 are actual dev lock pins; test lock pytest 9.2.0, ujson 6.1.0 etc retained, validate per Python minor and keep test-only dependencies separate. Lock update is a distinct reviewed operation; freeze exact pip/wheel build tooling as part of environment pin manifest.

#### 2. Wheel availability matrix and support

Each cell describes public metadata only. Binding tags cp311-cp311, cp312-cp312, cp313-cp313, cp314-cp314 are required per target; grammar tag cp310-abi3. Use regular GIL-enabled CPython, 64-bit. Exact effective host OS/CPU/ABI may be stricter than wheel tags; VS Code runtime OS requirements also apply. Use marketplace target nomenclature from [VS Code platform packaging](https://code.visualstudio.com/api/working-with-extensions/publishing-extension#platform-specific-extensions).

| Target | Binding wheel platform family | Grammar platform family | Release disposition |
|---|---|---|---|
| linux-x64 | manylinux x86_64 glibc >=2.17 | manylinux x86_64 | Primary Linux host candidate; four minors required |
| linux-arm64 | manylinux aarch64 glibc >=2.17 | manylinux aarch64 | Candidate, requires actual ARM64 worker and host |
| win32-x64 | win_amd64 | win_amd64 | Candidate, native Windows evidence blocked by current Linux-only test execution setup |
| win32-arm64 | win_arm64 | win_arm64 | Candidate, actual Windows ARM64 host required |
| darwin-x64 | macosx x86_64 (3.14 binding minimum 10.13) | macosx x86_64 | Candidate, actual macOS host evidence required |
| darwin-arm64 | macosx_11_0_arm64 | macosx_11_0_arm64 | Candidate, actual macOS host evidence required |
| alpine-x64 | musllinux_1_2_x86_64 | musllinux_1_2_x86_64 | Metadata candidate only, proposed excluded from first release pending host/bench verification |
| alpine-arm64 | No matching binding wheel in listed 0.25.2 release | musllinux_1_2_aarch64 | Unsupported by selected pair; no sdist fallback |
| linux-armhf / web / 32-bit | No supported selected matrix | Not sufficient | Unsupported, explicit product scope decision |
| PyPy, free-threaded CPython, CPython outside 3.11–3.14 | Not selected | Not sufficient | Unsupported native runtime, no ABI guessing |

For six mainstream targets, 24 binding cells and six grammar wheel selections, all must be manifest-verified before relevant artifact build; 24 runtime import cells; host acceptance at minimum 1.109.0 and an exact approved additional supported host version per claimed topology. No claim that v14 Frappe necessarily uses supported CPython; R01–R14 certificates only on actual supported interpreter/framework combinations. Do not silently drop earlier functionality or platforms: owner approves exclusion or additional verification path before release. Under environment-specific restriction, native Windows/macOS cells remain blocked, not declared tested by cross-extraction. Remote SSH/WSL/Dev Containers select server extension-host OS/arch, not client UI OS. Need actual remote-host tests, not just local Linux test. Windows client connected to Linux Docker uses Linux payload, conditional. Unsupported or mismatched server interpreter reports actionable capability status, no misleading complete diagnostics.

#### 3. Bundle layout and bootstrap

```
bundled/libs/                     # pure runtime packages + metadata/licenses
bundled/native/manifest.json      # target, exact versions, file digests, ABI choices
bundled/native/<target>/cp311/tree_sitter/ ...
bundled/native/<target>/cp312/tree_sitter/ ...
bundled/native/<target>/cp313/tree_sitter/ ...
bundled/native/<target>/cp314/tree_sitter/ ...
bundled/native/<target>/grammar/tree_sitter_javascript/ ...
```

Each cp directory also includes its dist-info; grammar includes its own. Only one target per VSIX; no duplicate binding packages on sys.path. Build manifest schema: target string from table, python_cells list of four records `{python_tag,abi_tag,wheel_filename,wheel_sha256,relative_root,files:[{path,sha256,bytes}]}`, grammar record same without per-minor duplication, pure records and manifest schema version. Reject duplicate entries, absolute/parent paths, symlinks, unlisted native binary or unexpected root. Bootstrap `python/lsp_common/native_bundle.py::configure_native_bundle()` uses actual sys.implementation, version_info, sysconfig SOABI, pointer width, platform.machine/system, libc tags and immutable installed target manifest. Cross-check Python process target with extension-host target when provided; standalone selects installed target manifest directly. Verify selected roots under immutable extension installation, hash selected payload, validate loaded module origins and exact versions, grammar Language ABI within binding advertised compatibility range. Use one binding and grammar, instantiate request/worker-local Parser and share immutable language only after probe. Never select a different minor after import failure. Do not insert workspace/bench-controlled paths ahead of native packages. LSP and stdio bootstrap call same helper before imports; embedded MCP shares already configured engine. `fromEnvironment` remains an explicit existing import strategy for unrelated pure packages; native pair always from exact bundled payload, no environmental parser override or fallback. Pin/certify pure package compatibility in either supported import strategy; no silent fallback for failed diagnostics. P23 must reconcile existing explicit path/custom server override contract: arbitrary external server not certified by this VSIX; retain ordinary feature behavior but no claim of verified native diagnostics for mismatched server. Report typed startup/analysis capability failure (not new diagnostic ID). No executable fixes or complete JS/embedded coverage when native parser unavailable, preserve independently proven other-domain behavior if initialization permits; release candidate fails required native gate.

#### 4. Feasibility checks

For every selected cell load actual installed package in clean interpreter with no preinstalled parser, verify version, loaded paths, `Language(tree_sitter_javascript.language())`, `Parser(language)`, grammar ABI constants, parse valid/recovered JS, template literals, optional calls, comments, Unicode byte mapping, embedded JSON and scope regressions. Compare AST projection and syntax evidence against P04/P10/P16 fixtures. Record wall time/peak RSS; no runtime execution of analyzed code. Binding parse cancellation responsiveness measured at P22-C; no force thread termination. Fail incompatible grammar/unsupported construct as explicit capability limitation, no scanner retained. Test actual installed VSIX not just repository PYTHONPATH. Native import smoke must run every supported minor, not only build interpreter. P21 actual host and Frappe runtime certificates remain separate from this gate.


#### P22-B-reproducible-build-and-deployment — operative technical contract

#### 1. Pin manifest and unresolved inputs

Use the local checkout for development. Use isolated data and exact artifact/source identity for release verification. `build/verification-pins.json` proposed schema fields: source tree/archive sha, target, image digests per service, host OS/arch/libc, CPython executable/version/SOABI/digest for each minor, Node/npm/pip versions and artifact digests, dependency-lock digests, exact Frappe/ERPNext/app commits and asset hashes, DB/Redis image digests, SQLite runtime version, host VS Code version/commit/binary SHA, Python extension version/VSIX SHA, remote server commit and bundle SHA where applicable, Semgrep isolated version/image/digest and full test environment lock, corpus manifest hash, resource profile. Required missing value is null with BLOCKED gate, not wildcard. Existing actual pins: runtime.txt Python 3.14.10, Node 22 (major), Frappe default version-16 branch, MariaDB 11.8, redis:alpine, bench:latest. These are not immutable. No exact Frappe commit, host binary SHA, Docker digest, oracle version or full wheel hash manifest provided. Require owner-authorized pin resolution before executing, P21 R01–R14 and V21 checks; no invented values. Version 1.109.0 minimum host selected for verification, additional exact host pin unresolved. Test host must load required ms-python.python pinned VSIX, not disable required dependencies with a blanket `--disable-extensions` flag. P23 reconciles P21-C example; isolated extension directory holds only candidate and approved dependencies. No user credentials/site data in fixtures.

#### 2. Deterministic staging and build sequence

Proposed `build/package_native.py` reads verified wheel lock and stages exact wheels. No runtime installation. Build-only `build/native-wheel-lock.json` includes exact filename, source URL, SHA-256, package/version, PEP425 tag, target/ABI, license; complete pure runtime lock with hashes too. Resolve and review artifacts once in an isolated build environment; `pip download --only-binary=:all: --no-deps --require-hashes` with per-cell lock and explicit `--platform`, `--implementation cp`, `--python-version`, `--abi` for cross-fetch; reject resolver-selected alternatives. Use actual wheel install for native target or validated wheel unpack/relocation for cross-staging; reject `.data` schemes requiring unimplemented relocation, path traversal, symlink, RECORD mismatch, unexpected scripts and executable package hooks. Cross-staging proves contents only, never host import. Stage pure wheels only py3-none-any verified, with pinned hash; never use original `--implementation py --upgrade` for native pair. Preserve metadata and licenses; VSIX includes native hash manifest, not wheel archives. Install test tools only in isolated verified venv, not user bench env. CI and Nox build must consume locked artifacts, not call pip-compile or npm install to mutate lock. Lock maintenance separate, Python 3.11 compatibility test and all 4 minors. npm ci consumes existing integrity lock; no network after approved artifact preparation. Pin build tool versions and environment. Stage from pristine source, fresh output dirs, record exact canonical sorted file hashes. Package two independent staging dirs; compare normalized ZIP entry path/content hashes, permissions and manifest, record raw VSIX SHA of each. Timestamp-only difference is not bit reproducibility; require raw equality if claiming byte-reproducible; otherwise documented normalized equality plus selected exact signed-off artifact. Reject different content, unexpected file or lock mutation.

Illustrative executable sequence for future implemented build scripts, not commands run in planning:

```bash

set -euo pipefail
: "${STAGE:?fresh isolated candidate staging checkout required}"
: "${EVIDENCE:?external evidence directory required}"
: "${WHEELHOUSE:?approved offline wheel artifacts required}"
: "${TARGET:?approved VSIX target required}"
# Run in the pinned test execution service; verify exact mounts before use.
cd "$STAGE"
python build/package_native.py --pins build/verification-pins.json --lock build/native-wheel-lock.json --wheelhouse "$WHEELHOUSE" --target "$TARGET" --stage-root "$STAGE"
npm ci --offline
npm run typecheck
npm run lint
npm test

# vsce invokes existing vscode:prepublish -> npm run package exactly once
./node_modules/.bin/vsce package --target "$TARGET" --no-dependencies -o "$EVIDENCE/frappe-vscode-$TARGET.vsix"
python build/verify-package.py --pins build/verification-pins.json --target "$TARGET" --vsix "$EVIDENCE/frappe-vscode-$TARGET.vsix" --evidence "$EVIDENCE"
sha256sum "$EVIDENCE/frappe-vscode-$TARGET.vsix" > "$EVIDENCE/vsix.sha256"
```

Use an isolated staging directory and the compatible toolchain for the selected release target. A local or containerized environment may be used; record exact artifact and dependency versions for release verification.

Run the staging sequence in a compatible environment. GUI and live framework tests require the actual host and isolated test sites. Use disposable fixture sites and isolated test data; the local checkout is the implementation target. In actual build/test image use approved preinstalled dependency cache; verify locks first and skip redundant install. Run `python -m pytest python/tests` from root after candidate implementation, `npm test`; P21 oracle and disposable framework tests unchanged. Use actual pinned VS Code binary in the compatible test environment with display and isolated user-data/extension paths; install exact candidate `"$VSCODE_BIN" --install-extension "$EVIDENCE/frappe-vscode-$TARGET.vsix" --extensions-dir "$HOST_EXTENSIONS" --user-data-dir "$HOST_PROFILE"` plus pinned Python extension. Launch actual installed extension, not only development path. Run real host tests through a test-only driver extension, not by setting the target repository as extensionDevelopmentPath. Proposed `typescript/test/host/fixture-extension/package.json` and compiled test entrypoint are external to VSIX; driver activates installed `saivineeth.frappe-vscode` via real `vscode.extensions.getExtension` and asserts extensionPath is the installed artifact, not checkout. No additional test runner dependency. Verify required Python extension enabled, actual server process and version races P20. Illustrative command after driver build and actual pinned host provisioning:

```bash
: "${VSCODE_BIN:?pinned host binary required}"
: "${HOST_DRIVER:?compiled test-only driver root required}"
: "${HOST_TEST_ENTRY:?compiled actual-host test entrypoint required}"
: "${HOST_EXTENSIONS:?isolated installed extensions directory required}"
: "${HOST_PROFILE:?isolated user-data directory required}"
: "${HOST_FIXTURE:?disposable workspace required}"
"$VSCODE_BIN" --extensionDevelopmentPath="$HOST_DRIVER" \
  --extensionTestsPath="$HOST_TEST_ENTRY" \
  --extensions-dir="$HOST_EXTENSIONS" --user-data-dir="$HOST_PROFILE" "$HOST_FIXTURE"
```

 If no pinned host/display/remote topology, record BLOCKED. Do not bypass sandbox or trust. Windows and macOS compatibility require actual target-host evidence; a Linux cross-build or QEMU alone cannot establish it.

#### 3. VSIX allowlist and exclusions

Require package.json manifest, LICENSE/README/SUPPORT/CHANGELOG, dist/extension.js and approved sourcemap, resources and five skills + instruction, production Python packages/scripts incl LSP and MCP, shared bundled pure libs, selected native roots (four minors + one grammar) and metadata/licenses/manifest. Inspect ZIP exact paths/entry digests, VSIX target metadata, manifest command/config references and executable contents. Current .vscodeignore excludes `bundled/libs/*.dist-info/**`; amend to retain needed distribution metadata/license and version checks. Exclude raw wheelhouse, other target binaries, tests, benchmarks, runtime probe sources, Semgrep executable/YAML/fixtures, test dependencies, caches/SQLite/WAL, credentials, local workspace data, source planning docs, requirements/ and implementation-plan/, build scripts/pins with local paths, `.git`, devcontainer, node_modules, TS sources, pyc and dev tools; package-lock is build provenance external, not required runtime. Source map reviewed for secrets, existing debug behavior retained. Record compressed VSIX and extracted byte sizes. No copying Frappe/ERPNext source into package. Required third-party notices retained; package immutable after verification. `vsce ls` alone insufficient: inspect final actual archive and installed file paths.

#### 4. Guarded release

Preserve CI never publishing and release tag validation + package.json version match + prerelease channel logic. Narrow workflow amendments: no floating install or build in publish job; build candidate(s) in immutable verification matrix, collect exact hashes and P21 V1–V7/P22 certificates; publish only approved exact artifact per verified target, not fresh rebuild. Protect tag workflow with explicit release authorization; no publish credential in test jobs. Gate unsupported cells by explicit owner-approved release scope; failure in required cell blocks release. GitHub release attaches same per-target artifacts and manifest. No automatic fallback universal VSIX. Existing packaging regression asserting literal `publish --packagePath frappe-vscode.vsix` must be migrated to actual per-target verified artifact assertion without weakening tag/auth checks. Upgrading an independently identified extension-owned cache uses the single SIDX-01 normalized rebuild at the exact authorized version (v7 only on the qualified branch; unknown release/schema identity blocks; incompatible released v7 needs separate exact replacement-version approval). No legacy migration or destructive workspace operations. Rollback means explicitly reinstall separately approved previous release, never mixed native/legacy parser within candidate. Startup checks failure does not auto-install, run bench commands, write settings or alter source. No deployment performed.

#### 5. Evidence files

External evidence bundle: `pins.json`, `source-manifest.json`, `wheel-manifest.json`, `package-manifest.json`, `vsix.sha256`, `test_results.json` (P21), `runtime-certificates.json`, `host-capabilities.json`, `benchmark-results.json`, `benchmark-samples.jsonl`, `operation-counts.json`, `commands.jsonl`, sanitized stdout/stderr and return codes. Every result includes exact source/lock/artifact/environment hash and target, status PASS/FAIL/BLOCKED/NOT_RUN, timestamps, command, elapsed and raw evidence ref. Never treat a missing report or skipped test as passed. Retain raw data to allow independent recalculation. No telemetry uploads by engine.


#### 6. Inspected supplied source identities

| Source path | SHA-256 |
|---|---|
| `noxfile.py` | `e8a155e7989c872c6db1fcc07d6a6eb47abbd6cd6cf6cf9f309608ee7b4a242d` |
| `python/requirements.in` | `5f9dc67b67ddb642a323d029a572a207cef099873e2357e0dd5552b2dd9b9712` |
| `python/requirements.txt` | `0edc757e9abb000c938748c1482ad1a8cde0b0f8c8d80e0badcee5a3a45234c0` |
| `python/requirements-dev.txt` | `07ec4b7ec30c9b647c50d62eb29a53e0f5d8435ab626dbb1f31aa5e8f1a381e8` |
| `python/tests/requirements.txt` | `f529749d152d3a7cb51c15ff953e279790574be4db9a6efd7bc21d959dfdbaf9` |
| `python/pyproject.toml` | `486cdb0a8930749b5c2715a030da474bf3ad2785481ae871227db89905646bc4` |
| `runtime.txt` | `b4fe1c58f1dcecc7901cc4f37394fe142ac7433d20dca4fdb4a09d00bdfc49c4` |
| `.nvmrc` | `f14b4987904bcb5814e4459a057ed4d20f58a633152288a761214dcd28780b56` |
| `package.json` | `0639822175d4db4ae56d07c97e8fd07c102336d29828cf6133100f3cac21245b` |
| `package-lock.json` | `0aba2a5f0712487d53a317804bc2ac8f573808a7b5fd5a24ba61044976c63f88` |
| `webpack.config.js` | `c7ff6ddde33b546369b2946323d49c0cee03582512dac9fbd92e5b23ba4957e0` |
| `.vscodeignore` | `bba7ff5be239c8049ba7002e88a307e306777168b4c6737d22edcca6440cd845` |
| `.github/workflows/ci.yml` | `94d2723465158079ecd76c36ec9886f6d71d836503d657548427796eb26c803c` |
| `.github/workflows/release.yml` | `6ee8caa8941faa1532bd8d4ce0216722e057f21fdf61f29ce50357dad451c350` |
| `.devcontainer/devcontainer.json` | `988c8a500d66ef99e9908066bfdb371bba4b6e217fc5996e03f736aa4fc9603a` |
| `.devcontainer/docker-compose.yml` | `566ecdde7fc32c68e9559f5c7b48fea4cf9cfc4615eed53839bc580cdee9ad9d` |
| `.devcontainer/setup-bench.sh` | `3924641008edef6af01e3d210ccb4833c5ffeff5f9f08ca98dea6a87e532da50` |
| `python/lsp_server.py` | `b889728cdd2a288cb440f7024605247bf65a956f6a2ff1cf8440817503515809` |
| `python/mcp_stdio.py` | `5dc5118affc2b58af7f11e26c0131d9ebae96f619b5ecdb998995adf3f5d4c9e` |
| `typescript/src/common/constants.ts` | `19e496424b4562b5431d08bce7637db8f8d9ba302857e531f4dc6c03d8ca13d7` |
| `typescript/src/common/python.ts` | `206ac9eeacccb6b9d54a0a5194821a31523cc70c9820705c8156234bfabb3782` |
| `typescript/src/common/server.ts` | `ceeca0824bcfaf78000803fbb3e89fe84acb1ef9f486c807cca5415847f9a455` |
| `typescript/src/extension.ts` | `7856bfa3cdc7a698ddf7d9747d408f29b9bfeaa7ab4f186bcf53255ab6cd8676` |
| `python/frappe_engine/bench_graph.py` | `2a348b03b1d67ff98da4518057812d50ee4b037541938f0146041409f024657e` |
| `python/frappe_engine/python_source.py` | `feb392e32a65789208d6a0332f3617004e073cf42cc4bc1a9620790406ce0653` |
| `python/tests/test_bench_engine.py` | `86b2a6af89e742712341a15972e0cbf36113f42330aa019942103e450bf57472` |
| `python/tests/test_skills_and_packaging.py` | `ab50016fb742bab450c86e1bfaec6727d67628448cf061f55c2239332d4d353a` |
| `python/tests/test_semantic_tokens.py` | `29a81015724f3e766af10cfef7a17919cac61b3629c1144eb7a5a316287371ce` |
| `python/tests/test_schema_and_validator.py` | `b26ae12dc74123042dbcfba90b555f63976a33f9881494be37fb88a9fab9eba1` |

#### P22-C-performance-corpora-and-budgets — operative technical contract

#### 1. Measurement protocol

Baseline = exact supplied source archive (156 files) executed in same controlled test environment and same comparable feature operations. No baseline numbers supplied. Candidate and baseline use separate disposable copies, index locations and profiles. Baseline legacy diagnostics do not implement identical rule scope; compare common index/editor features and report difference in scope, do not require identical finding sets. New diagnostics budgets absolute plus operation-count constraints; parity and coverage must pass separately. Reference profile proposal: Linux x64 native worker, 4 vCPU quota, 8 GiB memory, local SSD-backed test storage, 4 validation workers (P19/P20), no competing workloads; record CPU model, host memory, filesystem/mount, cgroup limits, OS, interpreter, SQLite, corpus hash. Windows bind mounts and emulated ARM are separate measurements, never mixed into reference. No timing claim from this planning turn. Use monotonic elapsed clock, OS process RSS peak including native memory, process-tree RSS separately, cgroup memory. Measure disk index db+WAL+SHM bytes and bundle bytes. Instrument test-only counters around actual shared parse/index/cache operations; no per-finding persistent logging. Measure cold cache using fresh disposable DB (not claim OS cache cold); warm reopen exact unchanged bytes; record page cache regime. Run 3 independent cold and warm workspace passes each, retain all, require each wall-time ceiling; interactive 5 warmups excluded then 100 measured requests per language/operation, p95 nearest-rank, max separately. No selective reruns; record failure and scope, rerun only after explicit changed candidate or environment. Cancellation tests controlled barriers; no time-only correctness claims.

#### 2. Corpora and workload

| Corpus | Deterministic input | Required purpose |
|---|---|---|
| BASE | Exact supplied extension and original fixture trees, same pinned disposable bench where applicable | Existing regression and common feature comparison |
| PARITY | P21-H original fixtures, 166 mandatory annotations; TODO reference only; P21 cases | Exact branch and action semantics, never performance-only substitute |
| SMALL | Generator seed 2201, 10 apps × 100 files, same distribution scaled below | Development smoke; not release scale substitute |
| LARGE | Generator seed 2201, 100 apps × 1,000 diagnostic-eligible files exactly | Required 100k operation and resource workload |
| LIMIT | Deterministic generated large source, deep/invalid syntax, high fanout, oversized record and queues | Explicit limit handling, not expected all-complete |
| REAL | Owner-approved immutable Frappe/ERPNext/app corpus, no private data | Representative real workload; unavailable pins => blocked |

`python/tests/diagnostics/fixtures/benchmark_corpus.py` proposed deterministic generator. For LARGE, apps `app_000`–`app_099`, each contains exactly 600 Python, 250 JS, 149 DocType/fixture JSON, 1 patches.txt; total 60k Python/25k JS/14,900 JSON/100 patches. Include hooks.py among Python; app package __init__ counts within Python quota; required module/app/site manifests and assets counted separately as non-diagnostic metadata, report actual index size and require exactly 100k eligible, adjust generator classification before measurement, not after seeing outcome. Use valid module/doctype folder names per actual classifier. Each app has 100 DocTypes each with 12 fields including Link, Table, Single flags and target references, 49 fixture/metadata JSON; ensure valid parent/child definitions. Two sites: all apps installed in same deterministic order; second differs in one installed-app membership and priority. Policy for app_042 initially absent then created with one override. Include per-app 10 intentionally missing symbols/fields, exact 10 known consumers of `app_042` chosen DocType field and 10 of missing asset, no other references to selected keys. 10% of eligible sources with known findings, remainder clean under explicit expected coverage manifest; adjust construction to actual approved detectors using certified patterns, not by suppressing inconvenient findings. 90% files 1–4 KiB, 9% 4–16 KiB, 1% 16–64 KiB (exact counts 90k/9k/1k, deterministic padding with valid comments/JSON whitespace, no accidental semantic change). Include non-ASCII, CRLF, embedded expressions and malformed syntax in dedicated LIMIT cases; no unexplained partial in normal LARGE. All inputs generated by fixed seed algorithm/index ordinal; manifest sorted by relative path with bytes/hash/type/app, expected dependency consumers and findings; pin manifest hash after implementation. SMALL scales by integer per app (60 Python,25 JS,14 JSON,1 patches), expected cases explicitly recorded. No hidden dependence on random OS paths/time. Existing original 100k acceptance families retain exact earlier scenario-specific distributions (e.g. patch-only stress) as separate variants, not replaced by LARGE.

#### 3. Operation counts (hard correctness requirements)

| Workload | Required bound / outcome |
|---|---|
| Cold LARGE | Exactly one authoritative acquisition per validation capture; no repeated parse for consumers of the same retained prepared revision; shared fact provider once per capture. Count index-stage preparation separately, as explained below. |
| Warm unchanged LARGE | 100k content verification reads as eligible (plus declared metadata reads); zero unchanged source reparse when persistent payload/result compatible; 100% eligible persisted result hits when within disk/edge budgets |
| One app severity policy (P06-T77) | Read affected policy once, <=1,000 affected candidate files, zero unrelated parse/revalidation/rebuild |
| Ten schema consumers | Revalidate exact affected dependency consumer closure plus changed schema, zero unrelated consumers; report counts per key |
| Negative lookup recovery | Exact ten consumers revalidated, no full text scan |
| Single buffer edit | One parse per retained live revision across completion/hover/tokens/validation, no per-rule parse; no unrelated file reads |
| Registry-only change | Reuse syntax tree, recompute affected facts/results; no unnecessary syntax parse |
| Workspace queue | <=512 pending, <=4 actual running, one cursor, 64-source batch, reserve interactive slot; max 8 high dispatches before lower eligible dispatch |
| Action candidate | <=8 targets/256 replacements, closure <=64 sources/8 MiB, no global index mutation or persistence |
| Source unchanged size/mtime | Digest change observed, no stale cache hit |
| Journal or edge saturation | Explicit partial/withheld publication, no dropped proof treated as current |

Cold indexing and subsequent workspace validation are separate lifecycle stages. A bounded prepared-source cache cannot promise retention of 100,000 full syntax trees: after eviction or separate capture, re-acquisition/reparse may be necessary. Instrument index-stage parses and validation-stage parses separately; reuse a retained prepared revision whenever available, forbid duplicate parses within a capture or a retained live revision, and require no unrelated reparses for targeted changes. Do not retain every tree merely to satisfy a global counter. P23 must reconcile this explicit lifecycle boundary with any earlier literal global one-parse wording; if a previously approved obligation is stricter, preserve the stricter requirement and report the conflict.

Read counts distinguish physical file reads, logical capture and digest bytes; shared index preparation may use source once then hand captured data to validation; warm hit requires reading/hash verification, not timestamp-only. Track expected vs actual eligibility; oversize or unstable dependency cannot be excluded silently to improve hit rate. Baseline comparisons record all failures and semantic differences.

#### 4. Proposed measurable ceilings (not tested)

| Metric on reference profile | Proposed release ceiling |
|---|---|
| Cold full index LARGE (discovery to index-ready) | 180 s each run |
| Warm unchanged index and digest verification LARGE | 60 s each run |
| Cold full workspace validation after index-ready LARGE | 600 s each run |
| Warm full workspace validation after index-ready LARGE | 180 s each run |
| One-app policy revalidation LARGE (1,000 candidates) | 15 s each run |
| Interactive validation ≤16 KiB, warm metadata | p95 150 ms service, p95 350 ms event-to-publication including debounce; max 1 s excluding explicit superseded requests |
| Interactive validation competing with workspace/MCP | p95 500 ms event-to-publication, max 2 s; no starvation |
| Completion/hover/navigation/tokens common operations | Candidate p95 <=1.25 × baseline p95 + 10 ms; absolute p95 <=250 ms service for <=16 KiB |
| Single local action offer/plan | p95 250/500 ms, max 2 s on <=16 KiB; candidate closure cases measured separately <=3 s for <=64 sources/8 MiB |
| Cancel observation and worker exit | Token check <=100 ms at cooperative checkpoints; max 2 s for measured <=2,000,000-byte parse cases; slot remains until exit even if ceiling fails |
| Large engine peak RSS | <=2 GiB including native parse, SQLite, index and current snapshots; steady after 10 min idle <=1.5 GiB |
| Combined extension host + engine peak increment | <=3 GiB above idle host baseline; measure actual process tree |
| Repeated edit/close/restart | 1,000 cycles; settled RSS growth <=64 MiB and no retained stale request/worker/action refs |
| Persistent disk | diagnostics payload budget 512 MiB, total SQLite db+WAL+SHM <=2 GiB after checkpoint; physical peak <=3 GiB; report actual metadata footprint |
| Package size | <=25 MiB compressed per target, <=100 MiB extracted; delta to pure baseline reported |
| Startup after index already prepared | activation to ready p95 <=3 s (10 measured launches, max 5 s); cold index measured separately |

These are measurable performance targets, not measured results. Timing measured only if required semantic result/currentness and coverage pass; failure must not be hidden by returning partial or dropping scope. Scheduler responsiveness includes actual waiting, not just rule CPU time. Track enqueue/dequeue/parse/fact/rule/cache/serialize/publication timestamps; exclude superseded requests from latency distribution but count and require stale rejection. Measure queue max, actual worker count, bytes read, parse calls per language, facts per capture, dependency observations, reverse edges, cache hits/misses/writes/skipped, SQLite rows/transactions, pending sources, cancelled/stale publications, action plan targets, closure bytes, parser/native module paths, process RSS and package bytes. Output raw samples and summary per corpus/environment/commit, no claim of universal performance.

#### 5. Disk retention proposal

Preserve single-slot per indexed file. Existing shared SQLite store only. Add bounded diagnostic payload budget 512 MiB per bench cache, track actual encoded UTF-8 bytes in existing row metadata or transactional aggregate (P23 schema reconciliation); before accepted write batch, prune oldest diagnostic records by stable deterministic last accepted write sequence + canonical path until batch fits. Never prune index metadata, never remove live publication dependency proof. If record exceeds budget or pruning cannot proceed safely, skip persistence; current result unaffected if complete proof remains. Eviction is cache miss only. Do not use file timestamp as recency proof. Checkpoint WAL under existing lock at bounded idle/write-batch threshold, no blocking forced vacuum in interactive path; physical DB may retain free pages. Measure actual physical peak/settled budget, fail release gate if exceeds; explicit authorized maintenance rebuild only using existing schema/index lifecycle, no new cache migration or deletion of unrelated data. Multi-process same bench guarded writes and budget accounting tested; no assumptions of WAL on network filesystem. Storage location existing local cache path, no write in workspace except explicit user action. No unbounded LRU maps; use persisted sequence/index and bounded batches. If full disk/SQLite unavailable, explicit cache issue and current validation as P19; never old cache fallback.



##### C14 budget accounting cross-reference

Use P19-B's v7 transaction-owned aggregate, committed index epoch/revision, sequence and exact slot columns. The 512 MiB limit is checked before accepting each record (net replacement delta) and at transaction commit; deterministic pruning never removes index rows. Cross-process revision mismatch skips persistence, not validation. P22-T35 includes rollback/restart and two-store interleavings in addition to measured physical peak/settled ceilings. Do not infer filesystem freshness or successful benchmark from this specification.

#### P22-D-acceptance-and-resource-reconciliation — operative technical contract

#### 1. Resource reconciliation (existing proposals retained, no silent changes)

| Owner | Bound | Required over-limit behavior |
|---|---|---|
| P03/P19 | 2,000,000 UTF-8 source bytes | Explicit resource issue; no truncated analysis |
| P04-A | Existing Python cache 64 entries / 1M characters plus live weak references | Evict unowned entries; retain active captures, measure memory |
| P04/P09 | One parse per captured source/grammar; request-local memoization | No repeated per-rule parse or fallback |
| P08/P15 | Five-hop static re-export resolution | Unknown/partial, not absent |
| P09/P13/P15 | 4,096 flow transfer steps and 128 tracked identities per function | Partial proof; no speculative resolution |
| P10 | 128 class identities / 4,096 merge operations | Explicit incomplete controller lookup |
| P13 | 128 pending mutation obligations, one helper depth | Partial; no unbounded traversal |
| P13/P14/P15 | 4,096 entries per relevant container | Partial; no silent truncation |
| P17/P18 | 64 findings/request, 20 candidates/provider, 100 Fix All findings | Reject over-limit request; no partial Fix All |
| P17/P18 | 256 replacements, 8 targets, 2 MiB edited source, 256 references/session | Reject plan or expire bounded reference; no incomplete edit |
| P19-B | 2,048 journal batches, 100,000 changed keys | Old capture stale/uncertain; no false currentness |
| P19-B | 1 MiB record, 2,048 observations/record | Nonpersistable result if current proof complete |
| P19-B | 1,000,000 active reverse edges | Evict reusable unpublished; clear/mark affected coverage if proof cannot fit |
| P19-B/C | 64 read/write batch, 256 pending persistence writes | Skip storage on saturation; bounded cursor |
| P19-C/P20 | 4 actual workers, one interactive reserve, 512 jobs, 64 workspace batch, one cursor | Coalesce, dirty partition cursor; actual exit releases slot |
| P19-C | 150 ms open-buffer change debounce, save/open 0 ms after reconciliation | Coalesce current revisions, do not publish stale |
| P19-C | 8 consecutive high-priority dispatches | Fair lower-priority dispatch when eligible |
| P19-C | 64 candidate closure sources, 8 MiB closure bytes | Withhold when closure proof unavailable |
| P20-A | 512 watcher paths per batch; debounce 250 ms/max delay 1,000 ms; overflow reconciliation; progress ≤4/s | No dropped events, terminal event preserved |
| P20-C | 2 MiB request body/stdio line and startup settings file, 32 ordinary stdio messages, 64 KiB response text | Reject/drain oversized input, whole-record omission counters |
| P22-C new | 512 MiB diagnostics payload per bench | Bounded pruning, skip storage safely |

Any additional earlier bound defined in exact approved source remains controlling (including individual parser/lookup depth, policy size and transport limits); the following source excerpts retain the numeric proposals in context to prevent silent scope loss. P23 reconciles inconsistencies before implementation. Proposed performance ceilings supplement, do not replace semantic gates.

#### 2. Named mandatory P22 scenario families

All are planned, NOT_RUN. Exact test identities `test_p22_<suffix>`; group `native`/`package` -> `python/tests/diagnostics/test_packaging.py`; group `perf` -> `python/tests/diagnostics/test_performance.py`. Actual host cases require P21 host entrypoint and external evidence, Python verifier asserts real result, not mock. Each scenario parameterizes affected target/minor, corpus and boundary as applicable; missing approved cell is BLOCKED. P21 traceability manifest extended to include these 40 families, separate from original 1,011 (new total 1,051 P06–P22 families). Preserve all original 135 infrastructure references and P06-D deferred.

| ID | Group | Test function | Required assertion |
|---|---|---|---|
| P22-T01 | native | `test_p22_binding_wheel_matrix` | All six targets × four minors have exact filename/hash/tag lock; reject missing cell, duplicate or incorrect ABI. |
| P22-T02 | native | `test_p22_grammar_wheel_matrix` | One cp310-abi3 grammar per target; verify compatible tag for all four regular minors. |
| P22-T03 | native | `test_p22_native_import_cells` | Actual isolated installed imports in every claimed target/minor; assert origin, version, ABI and parse result. |
| P22-T04 | native | `test_p22_unsupported_abi` | PyPy/free-threaded/3.10/3.15/32-bit/mismatched architecture reject native capability without alternate import. |
| P22-T05 | native | `test_p22_grammar_mismatch` | Corrupt grammar/ABI/native dependency reports capability failure, no scanner or runtime install. |
| P22-T06 | native | `test_p22_remote_host_target` | Windows UI to Linux remote uses actual extension-host target; mismatch and restart tested. |
| P22-T07 | native | `test_p22_native_source_mapping` | JS/embedded recovery, comments, Unicode, byte spans and lexical scope match P04/P10/P16. |
| P22-T08 | native | `test_p22_offline_bootstrap` | Clean interpreter offline imports exact bundle even with unrelated environment parser; no bench modification. |
| P22-T09 | native | `test_p22_parser_concurrency` | Four concurrent captures use isolated parsers and shared immutable grammar; cancellation does not leak slots. |
| P22-T10 | package | `test_p22_lock_preservation` | Two clean builds preserve source and lock hashes; no pip-compile/npm install update on verify. |
| P22-T11 | package | `test_p22_wheel_integrity` | Tampered hash, path traversal, symlink, unsupported relocation and unlisted binary rejected. |
| P22-T12 | package | `test_p22_pin_manifest` | Null or changed image/host/framework/oracle/toolchain pin blocks relevant gate; no moving fallback. |
| P22-T13 | package | `test_p22_vsix_allowlist` | Actual ZIP includes required runtime, skills, notices, native payloads and excludes tests/planning/cache/secrets. |
| P22-T14 | package | `test_p22_target_metadata` | VSIX target metadata matches native manifest; no wrong target or universal fallback. |
| P22-T15 | package | `test_p22_build_reproducibility` | Two independent clean stages identical canonical entry hashes; raw hashes recorded separately. |
| P22-T16 | package | `test_p22_installed_host` | Exact VSIX installed in isolated actual host, activates LSP/MCP, required Python dependency enabled. |
| P22-T17 | package | `test_p22_minimum_host` | Test real 1.109.0 and additional pinned host, type/API mismatches block unsupported capability. |
| P22-T18 | package | `test_p22_release_authorization` | CI never publishes; tag/version/channel/approved artifact digest verified; fail any mandatory gate. |
| P22-T19 | package | `test_p22_cache_schema_rebuild` | Existing v6 cache rebuilt v7 with no legacy migration; source/metadata preserved. |
| P22-T20 | package | `test_p22_package_sizes` | Compressed/extracted bytes within C ceilings and baseline delta recorded. |
| P22-T21 | perf | `test_p22_corpus_identity` | LARGE exactly 100 apps/100k eligible files; manifest hashes, category counts, dependencies and expected results verified. |
| P22-T22 | perf | `test_p22_baseline_common_features` | Exact baseline and candidate same pinned profile; common editor regressions and p95 budget. |
| P22-T23 | perf | `test_p22_cold_index` | Three fresh-cache runs meet cold index ceiling; parse/capture counts and correctness asserted. |
| P22-T24 | perf | `test_p22_warm_index` | Three unchanged digest scans meet warm ceiling; no unchanged parse, no mtime-only hit. |
| P22-T25 | perf | `test_p22_cold_workspace` | Full 100k validation within ceiling, complete expected results, no per-file async task explosion. |
| P22-T26 | perf | `test_p22_warm_workspace` | Eligible persisted hits and full coverage within warm ceiling; record skipped persistence explicitly. |
| P22-T27 | perf | `test_p22_policy_isolation` | P06-T77 one policy read, <=1000 candidate sources, 0 unrelated parse or revalidation, latency bound. |
| P22-T28 | perf | `test_p22_schema_negative_invalidation` | Ten exact consumers per target; changed/negative observations invalidate correct closure only. |
| P22-T29 | perf | `test_p22_interactive_reuse` | 100 requests per operation, one tree per retained live revision, correct result and service/publication p95/max. |
| P22-T30 | perf | `test_p22_competing_requests` | Actual LSP/MCP/candidate/workspace shared budget and fairness, interactive latency ceilings. |
| P22-T31 | perf | `test_p22_action_closure` | Exact local offer/plan and maximum bounded overlay; reject unproven closure; timing and no mutations. |
| P22-T32 | perf | `test_p22_cancellation` | Controlled barriers and large-source native parse; token/worker timing, no stale publish/write. |
| P22-T33 | perf | `test_p22_peak_memory` | RSS native/process-tree and cgroup measurements at cold and warm scale within ceilings. |
| P22-T34 | perf | `test_p22_retained_memory` | 1000 edit/close/restart cycles, settled RSS delta and zero retired ownership. |
| P22-T35 | perf | `test_p22_disk_budget` | 512 MiB payload pruning deterministically, <=2 GiB settled/3 GiB peak shared db; preserve index. |
| P22-T36 | perf | `test_p22_source_size_limit` | 2,000,000 byte exact boundary, over-limit disk/live/snippet no truncation or false complete. |
| P22-T37 | perf | `test_p22_resource_saturation` | Exercise prior caps in D table, explicit partial/withhold, no dropped dependency proofs. |
| P22-T38 | perf | `test_p22_startup` | 10 installed-host prepared-index launches; activation p95/max and unrelated features. |
| P22-T39 | perf | `test_p22_real_corpus` | Pinned real app/bench corpus identity; report comparative timing, coverage and limitations; missing pins block. |
| P22-T40 | perf | `test_p22_evidence_integrity` | Raw samples/operation counts recompute summary, environment/source/package digest match; NOT_RUN never PASS. |

#### 3. Source-bound resource references

The following verbatim lines from approved design documents identify additional numerical bounds; full normative contract remains in the linked original specification. This is a source-indexed reconciliation, not a new limit set. Include effective contracts only in P24 final deliverable.

##### P03-A-request-lifecycle-and-concurrency

```text
5. Apply source size limit to disk, live buffers, and inline text consistently (existing disk default 2,000,000 bytes; exact byte accounting and configurable resource limits P22). Do not truncate and analyze as if complete. For disk content, record file stamp/content digest; if observed change during acquisition or a captured indexed digest differs, return stale and request normal reconciliation before a new run. Do not mutate index directly from the service. If the source is valid and authorized but not represented in the index, capture it independently and make metadata-dependent conclusions only where supported; its result is nonpersistable until identity is established. No fallback parser.
```

##### P04-A-python-and-source-coordinates

```text
| `python_source.py:269–340` | lazy tree/bindings/syntax and bounded cache (64 entries/1M chars plus live weak refs) | Reuse; lock only preparation, no mutation by rules |
Canonical units are Python `str` Unicode code points, not UTF-8 bytes, UTF-16 units, visual columns or grapheme clusters. `SourceSpan` is half-open. Source text is exactly captured text; preserve CRLF, lone CR and trailing newline; no normalization before indexing. Empty source has line 0 start 0, EOF is legal zero-width span. For CRLF, no actionable endpoint between CR and LF; use before pair or next line start. Lone CR and LF recognized as line terminators; other characters including U+2028/U+2029 remain code points (JS lexical terminators are handled by its parser independently). Python/JS parser-native line conventions must have their own native conversion adapter where they differ.
```

##### P06-C-app-site-policy-and-scale

```text
P06 §3 defines five window settings: `enabled`, `rules`, `suppressions`, `apps`, `sites` under `frappe-vscode.diagnostics`. Scope `apps[name]`, `sites[name]`, `sites[name].apps[name]` and repository policy share the same closed ScopePolicy schema, except only site entries may have nested `apps`. All fields optional, absent means inherit/no contribution. No recursive scopes. App/site keys exact case-sensitive names from discovery; accept structurally valid not-yet-discovered names as inert overrides, so settings can be shared across benches without an error. Names nonempty, no whitespace at ends, slash, backslash, NUL/control characters, `.` or `..` entire key; never use key to construct filesystem paths. Reject ambiguous duplicate discovered names rather than choose a root. No wildcard names or matching by prefix. Actual site identity is the trusted captured site, not a string extracted from source.
SuppressionRecord requires exactly `paths: string[]`, `rules: string[]`, `reason: string`. Arrays nonempty, each element valid, unique after normalization. Reason nonempty after trim, single line, at most 512 code points, no controls; does not affect semantic suppression identity. Paths and rules within a record are OR, between dimensions AND; any matching record suppresses the canonical finding. Use `paths:["**"]` for whole app; use `rules` explicit canonical IDs only, no `*`, category selectors, upstream IDs, mandatory rule, or branch selector. Unknown fields, null, wrong enum/case, bool-as-int, malformed patterns and unknown IDs reject the containing snapshot/file; no legacy aliases. `severityMap` cannot disable a rule. Empty maps/arrays legal, empty rule override legal no-op. Duplicate JSON object keys rejected, including nested duplicates. JSON is UTF-8 strict, no comments, trailing commas, NaN/Infinity or executable references. BOM rejected. Existing protected path/size rules apply. Proposed additional policy resource limits: 256 KiB per disk file, 2 MiB serialized host payload, max 512 suppression records per layer, 128 paths and 85 IDs per record, path pattern <= 512 code points / <= 64 segments, max nesting as schema requires. Enforce before expensive matching; P22 must benchmark these bounds and approve changes if needed; oversized policy is invalid, never truncated. No new diagnostic IDs for configuration errors.
Never walk the app tree to discover policy files, expand globs or invalidate cached results. Use existing file index, diagnostic URI sets, dependency reverse index and captured ownership. Precompute scope layer effective rule vectors per (app root identity, site identity, accepted host snapshot, repository semantic state), sharing vectors across sources; match configured paths only for known eligible source or when scheduling/checking existing indexed sources in affected app/site. No per-file JSON parse or independent disk scan. Keep policy snapshots immutable; bound memoization with existing lifecycle and P22 memory budget. Config paths/reasons are not attached to 86 rule declarations. Use one canonical registry and compile suppression globs once per accepted layer. Disabled ordinary app rule branches do not prepare ordinary facts, but mandatory syntax may require parser and existing editor features retain their own analysis.
```

##### P08-A-hook-facts-and-resolution

```text
Extend `_eval_stmt`, `_eval_expr_stmt`, `_eval_mutating_call`, `_eval_expr` and collection construction to carry origins in lockstep with existing literal values. Preserve supported strings, list/tuple/dict literals, static names, concatenation, supported fstrings, version aliases, `+=`, subscript assignment, `.update`, `.append`, `.extend`, `.setdefault`; never execute any call other than emulating these explicitly supported operations on evaluator-owned values. Dictionary update replaces only overwritten keys, list append/extend retains separate indices; setdefault leaves existing origin unchanged; repeated assignment invalidates previous effective entries. Aliases of mutable values must share evaluator-local provenance or become unknown if mutation cannot be tracked. Unsupported alias escape, conditional mutation, dynamic assignment, malformed nested key/shape or exhausted budget marks affected key prefix unknown; an unknown later write must not leave an earlier value marked proven. An exact later unconditional replacement can restore certainty for that prefix. Never mark unobserved branches absent. Keep existing bounds MAX_EVAL_DEPTH=16/MAX_EVAL_STEPS=5000, count provenance work as part of bounded evaluation, check cancellation, no recursive unbounded key flattening. No second independent evaluator. Nested local definitions do not themselves mutate module hooks; if invoked through opaque code which could mutate exported hooks, record affected unknown scope, not guessed registrations. Opaque records only for recognized/traced hook names or verified hook-related mutations, not arbitrary helper values. Syntax recovery may retain independent exact facts per P04; no executable actions on recovered evidence.
Reuse `DepInspector.resolve_symbol` static module and re-export traversal, never execute `__init__.py` (existing regression). Extend results with completeness, exact source location, P04 signature kinds, decorator provenance and binding mode. Resolve exact dotted Python identifiers without fuzzy matching; invalid static target strings (empty, spaces in segments, no module qualification) are proven invalid-path for HK-001, no resolver call. Do not strip significant whitespace to make invalid input valid. Authorized captured app/external module roots only. Record dependencies on all attempted dotted prefixes, imports, module source identity, symbol signature/whitelist/exports, relevant membership and negative module/symbol keys. Existing five-hop re-export depth bound remains; cycle/depth, parse failure, denied root, incomplete index, dynamic module `__getattr__`, ambiguous export or unknown inherited method => UNKNOWN. A present module is a resolved noncallable kind, not a missing symbol. ABSENT requires complete authorized relevant root and export evidence; missing dependency package whose installation cannot be established is UNKNOWN. Binary symbols currently reported as found without proof of export: retain opaque presence for navigation but diagnostic lookup UNKNOWN unless independently proven. For known indexed app excluded from verified site, use ABSENT in selected-site scope with reason `target-app-not-installed` only if no legitimate alternative resolution; a source app not installed can still receive local diagnostics in bench-scoped validation, no installed-site claim. No broad scan or Python import to prove absence.
```

##### P10-A-javascript-api-and-endpoint-contracts

```text
2. For object shape inspect ordered object members, not collapsed text or `props()` map. For a known literal spread merge its proven own enumerable keys in order (bounded shared P09-style transfer budget; P22 confirms limits). Computed keys only when exact static string known. Last explicit definition wins; unknown spread/computed member invalidates prior possible overwritten value, but later explicit assignment restores certainty for that member. Getter/setter/method used as target or payload => unknown; never execute. Duplicate keys remain in structural facts, do not add new JS duplicate-key diagnostic. For arrays, primitives or other unknown payload shapes do not assume keyword map. If a known mapping contains later unknown spread, keys already present remain present, but values may be unknown; unknown extra keys can satisfy otherwise missing params. No prototype traversal. Mutation or escape invalidates affected object contents according to P04; prior captured immutable literal not retroactively changed by variable rebinding. Preserve source occurrence of final effective method for display; if arg0 is an alias, use arg0 token and related method origin (only authorized root source). For a proven empty object, known_keys=(); absent args is distinct from null/undefined and from unknown. Only verified version semantics can equate absent/explicit null/undefined with an empty map. No callback or transport option counted as forwarded argument.
```

##### P13-B-multitenancy-and-data-correctness

```text
## FR-CR-001 — check_multitenancy / site-bound-assignment
YAML six alternatives `from X import Y; ... Y.<attr-chain> = RHS`, chain lengths 1 through 6 (actual YAML includes six, despite original summary saying up to five). Use actual from-import declaration, alias binding proven at assignment, direct attribute target depth counted after imported root; no `import X` alone, no unbound or rebound root, subscript/augmented/delete/setattr excluded. Same lexical owner/reaching import, including stable imported global visible in function if proven; proposed cross-scope stable binding extension, no arbitrary runtime imports. Proven imported object suffices; don't require Frappe origin. P06 not-test. Each target subject full assignment plus target-span discriminator where needed, primary final member, anchor assignment start; related import declaration; fields `reason=imported-object-mutation`, `import_module`, `import_symbol`, `depth`, `target_span`. Unknown provenance partial. No automatic rewrite; review framework hooks where applicable, no suggestion that every monkey patch has supported hook. CR-006 independently reports local proxy assignment. Do not introduce legacy rule IDs.
```

##### P14-A-report-predicates-and-actions

```text
1. Walk complete ordered `DictEntryFact` pair occurrences (not collapsed mapping). Require a direct statically decoded ordinary string key exactly `label` and a direct ordinary Unicode string value (single/double/triple/raw strings, empty accepted, adjacent ordinary strings with known decoded concatenation accepted as one source occurrence; no bytes or f-string). Parentheses around a direct literal are transparent; use inner literal span including all adjacent tokens. Require proven syntax and bounded decode. Do not chase alias/key variables or `**` expansion to fabricate literal occurrences.
```

##### P17-quick-fix-architecture

```text
Reuse prepared parser facts, memoized lookups, existing app/site identity and negative dependencies. Lazy offer enumeration for selected findings only; no edit generation for all workspace results on publication. Proposed bounds subject to P22: 64 selected findings per ordinary request, 20 candidates per provider, 100 findings per document Fix All, 256 text replacements per plan, 8 file targets, 2 MiB aggregate candidate text, 256 outstanding offer/plan references per host session (LRU with invalidation, no persisted text). Existing lower source/config/analysis limits always apply. Reject an over-bound combined plan (no silent truncation of edits); explicit limited suggestion list may omit additional choices with a visible truncation reason, never auto-select. Cancel at capture, per candidate/provider, before/after overlay validation and before handoff; no partially computed executable result. Cache only complete ordinary validation, never hypothetical edits, action refs or confirmations. Unrelated policy updates preserve current unaffected offers if dependency/currentness gate passes; site/app/registry relevant changes invalidate. P19/P20 specify concrete identities, generation, host lifecycle and wire transport. P22 verifies bounds, not performance claims. P23/P24 consolidate accepted normative content only; exclude internal review history. Stop at P17 approval.
```

##### P19-B-persistence-and-invalidation

```text
`FR-SYS-002` records source ownership and catalogue custom presence; do not use current app path prefix heuristic on raw lexical path. Custom app addition/removal updates relevant catalogue keys and invalidates applicable core sources even if their source bytes unchanged. Disabled ordinary app diagnostics do not affect catalogue evidence for other apps. `FR-SYS-001` mandatory syntax continues to evaluate eligible files when all ordinary rules disabled or applicable policy invalid; coverage records ordinary unavailable vs disabled exactly. Security/I/O remain protected outcomes, not cacheable findings. P06 app policy absence observation is tracked separately from file source existence; policy path watcher updates only policy provider (do not index policy as hook or schema), strict JSON editor validation still applies to open config file.
| Changed key entries retained in journal | 100,000 | Collapse oversized change into explicit uncertainty partition, never lose invalidation |
| Persistent record encoded bytes | 1 MiB | Skip storage, still return current result |
| Active reverse dependency edges | 1,000,000 | Evict unpublished reusable memory entries first; if published tracking cannot fit, clear affected publication and mark workspace incomplete, resume on explicit refresh/change, never silently drop edges |
```

##### P19-C-scheduling-and-prospective-validation

```text
| Concurrent validation workers | 4 total; reserve one open/interactive slot when workspace work running |
| Consecutive high-priority dispatches while lower priority pending | 8, then dispatch one lower-priority if slot available |
| Pending persistence write entries | 256 |
| Source bytes per job | 2,000,000 (existing disk limit extended P03) |
1. Acquire one coherent authorized base view and original current result/evidence, every edit target and related proof through P19-A. Check P17 limits (8 file targets, 256 replacements, aggregate 2 MiB, etc.), exact expected substrings, base revisions/absence and approved capability. Recheck after developer choice. No rename/delete; only existing edits or approved exclusive creation. Normalize edits once, preserve exact text/encoding and map old to new offsets via sorted replacements. No mutation of global buffer or SQLite.
3. Compute changed keys and affected semantic closure from candidate contributions and recorded reverse observations. For source-local edit that leaves shared contributions unchanged, closure is edited sources plus any required related proof; no whole-bench scan. If shared schema/symbol/hook/patch change, include current known observing sources, relevant negative dependencies and source paths needed for provider postconditions; use exact current graph, not merely original target. Cannot assume unvalidated paths have no dependencies. Where provider requires no new unrelated findings across affected consumers and complete closure cannot be established (unvalidated/unindexed candidates, opaque effects, unbounded impact), decline executable action; do not claim globally safe. P18 explicitly reviewed intended policy-scope changes preview effective scope via indexed app paths, no requirement to run every ordinary detector when change is only policy; verify policy effect and required representative/target postconditions, P17 reviewed declared scope exception. Bound closure validation to 64 sources and aggregate 8 MiB captured text, proposed P22; 8 edited targets remains unchanged. Over budget -> guidance/no executable plan, no partial success.
4. Validate original and prospective affected sources using same coherent registry/scope, source identities and policy (prospective only for explicit policy action). Each distinct text/config prepared once per request. Cache hit may serve original only if current proof complete; candidate always fresh same pipeline. Track observations of both views; map original vs candidate spans using offset map and declared provider target mapping (including embedded JSON). For unchanged regions compare rule, subject discriminator, mapped spans, surviving evidence/reason and severity/coverage; do not compare raw finding keys with differing source digest as if new unrelated finding. For replaced subject require explicit provider mapping and proof. Reject new syntax, new unrelated findings, unexplained disappearance or new/changed incomplete coverage; preserved existing unrelated findings allowed. Target finding removed or P18 explicit partial remediation (rate-limit evidence resolved, independent guest branch remains) must be proven. No source fix may use changed policy/suppression to hide target. Verify required semantic proof, patch identity preservation, resource creation absent, no unauthorized related location. Policy action compares expected effective gate/severity/suppression rather than pretending source transformation. Any unknown relevant proof -> no executable action.
```

##### P20-A-diagnostic-publication-and-events

```text
`finding` and `publication` are unguessable server-session opaque references; not serialized FindingKey or trust token. P19 source generation and document instance/version correspond to exact accepted capture; null only for disk. evidence_refs include surviving branches only; no full raw evidence in Problems data. Maintain current authoritative neutral result indexed by publication/finding; P17 action ref limit 256 covers offers/plans, not publication finding refs. Reuse P19 current accepted neutral records; do not retain old results for action lookup. For closed files evicted from resident record store, data may be display-only; action request obtains current authoritative result through normal bounded validation, accepts only exact matching ref that remains valid, otherwise stale/unavailable and refresh. No rebuilding authoritative evidence from wire fields. P22 size/memory budgets must account for current published handles; if necessary withhold handles for bounded overflow, preserve findings and explicitly indicate actions unavailable. Never persist session refs. Client must treat even valid diagnostic data as untrusted hints; only server currentness authorizes.
Watchers reuse `registerBenchFileWatcher` and existing ignored paths. Preserve patterns for apps and sites/apps.txt, apps.json, currentsite.txt, site apps.txt/site_config.json; include exact tracked app-root policy file, authorized schema/patch/hooks/assets, and registry inputs under approved roots. Never read sensitive site_config raw values into diagnostic wire. Rename = delete+create, canonical alias resolution in engine. Proposed bounded watcher coalescing: 250 ms debounce/1000 ms max delay as existing; maximum 512 distinct paths per pending batch, overflow sets `rescan` for affected authorized watch root; no discarded events or unbounded path array. One in-flight request per watcher session, later events coalesce; on failure or sequence gap request explicit root reconciliation using existing incremental index, not unconditional full rebuild. No duplicate standard didChangeWatchedFiles path for these events. File notifications are hints, not proof: server verifies roots and actual presence/digests; buffer overlay remains authoritative for open files. Unknown path outside roots rejected before reads. Index policy files safely according to P06, not arbitrary JSON execution.
```

##### P20-C-settings-mcp-and-lifecycle

```text
`diagnostics/settings.ts::readDiagnosticSettings(config)` implements P06: read the five effective window values without coercion. Use `inspect()` to preserve raw destination values for policy preview and guard, not for independent rule resolution. Only Python resolves rules/branches and inheritance. package.json contributes exactly `frappe-vscode.diagnostics.enabled` (true), `.rules` ({}), `.suppressions` ([]), `.apps` ({}), `.sites` ({}), all window scope. Schema enumerates exactly 85 configurable IDs (no FR-SYS-001); nested ScopePolicy, rule override and suppression schema from P06-C; reject additional fields, unknown rule IDs, invalid enums, null, bool-as-int. P06 bounds 2 MiB host payload, 256 KiB repository policy, 512 suppression records/layer, 128 paths and 85 IDs/record, exact reason/path limits unchanged. Schema/defaults generated or statically checked from canonical declarations during packaging (P22); no independent TS runtime rule catalogue. No new settings for worker count, hidden compatibility flags or Semgrep runtime.
Standalone trusted startup proposal (narrow P02 amendment): retain `--bench`, `--workspace`, `--storage-dir`, `--allow-bench-execution`; add `--site` (optional verified site selection) and `--diagnostics-settings` (optional absolute path to operator-selected strict UTF-8 JSON file with exact five keys). This file must be authorized within explicit trusted startup roots, not sensitive, bounded to 2 MiB, parsed by same P06 decoder, no environment expansion, scripts or network reads. Omitted settings means explicit canonical defaults; omitted site means verified existing engine scope selection/provenance, not claim of selected editor site. Invalid supplied policy produces explicit invalid-policy state (no fallback). Read policy once at startup; changes require explicit process restart, app-root policy uses existing refresh/index path. No auto-reading arbitrary .vscode/settings.json or exporting host overrides/secrets. Existing `mcpProvider.ts` export retains current args and documents how operator explicitly configures standalone site/settings; do not claim parity with unsaved VS Code state by default. P21 test startup options and default behavior; other MCP tools keep full bench semantics. No new MCP configuration or mutation tool.
Bounded serializer: retain existing 64 KiB UTF-8 text cap, use compact deterministic JSON, never split UTF-8 scalar or truncate JSON object. Reserve status, source/context, diagnostic_count, transport counts and position_encoding; choose stable prefix of whole finding records, then whole coverage branch records, then whole issue records within byte cap. Reserve room for at least one issue record for partial/terminal status and truncation notice via counts; if one record cannot fit, omit entire record, counts explicit. No partial evidence fields. Counts returned+omitted exactly equal neutral collection lengths; `truncated` true if any omitted, including coverage/issues; `status` remains actual analysis, not transport completeness. If even mandatory envelope cannot fit due to an oversized authorized field, emit bounded failed resource_limit envelope with no source/context and explicit message rather than generic key list. P21 tests pathological Unicode/evidence record, 127 branches and zero findings, full vs partial and capped statuses; P22 measures size. Client can refine snippet/file target; no pagination token or persistent result store added in P20. No claim that a truncated result exposes all findings. Existing telemetry duration/payload/truncated/error maintained with counts only, no raw code or secrets.
Existing HTTP handler uses ThreadingHTTPServer and optional session headers; stdio reads synchronously, current router ignores notifications. To honor P03 cancellation, propose narrow changes to `mcp_server.py` and `mcp_stdio.py`: transport supplies `RequestScope` opaque per initialized HTTP session or stdio connection; validation calls require initialized session for HTTP, no unauthenticated/sessionless validation; other existing MCP tools preserve their session behavior. Preserve loopback binding, Host/Origin/bearer verification before dispatch, 2 MiB HTTP body cap and supported protocol negotiation. Session expiry/delete cancels only its active validations, then removes tokens; do not leak session IDs. Duplicate active request ID within session reject; JSON-RPC int/string IDs typed, bool invalid. Distinct clients using same ID isolated. `notifications/cancelled` with `{requestId,reason?}` looks up same-scope active token only; unknown/completed ID no-op; no response to notification (HTTP 202). Cancelled validation returns typed outcome if transport remains available, no persistence/publication, no claim of immediate thread stop. Host disconnect/shutdown cancels all owned tokens. Cap total validation admission to P19 shared worker pool; HTTP busy returns failed resource_limit envelope, don't wait in unbounded threads for a slot. Existing HTTP server thread creation itself is not globally bounded; P22 must verify actual server-side admission before resource-heavy parsing and limit active validation requests; do not claim entire MCP transport bounded under hostile connection flood. No unrelated HTTP rewrite.
Stdio: bounded reader and single ordered dispatch worker for ordinary RPC; reader handles cancellation notifications immediately while one validation request runs, stdout serialized by one writer/lock; accepted ordinary request ordering preserved. Proposed queue max 32 messages, individual UTF-8 input line bound 2 MiB (match HTTP cap), oversized line drain with bounded chunk reads then error; full queue reject new requests explicitly, don't block cancellation reading. Retain stdlib-only stdio transport and stdout JSON only; diagnostics logging stderr/sanitized. EOF stops admission, cancels active validations and queued validation jobs; drain accepted non-validation calls according to existing lifecycle or explicit failure; join before engine.close. For a queued cancellation mark token before dispatch; no worker slot release until actual worker exit. Stdio refresh TTL may trigger existing incremental reconciliation before capture; no validation against stale index as though complete. P21 verifies real stdio cancellation without race; no claim tested. Scope and cancellation changes require explicit approval because P02 previously retained transport files. No changes to MCP non-validation semantics, prompts/resources or allowlisted bench execution.
```

#### 4. Verification closure

Every P22 gate requires raw evidence under B, actual measured ceilings under C, approved exact artifact/pins and no unexplained failures. P21 V21-10 connects native packaging and performance; V21-11 requires complete evidence. Required unsupported host capability remains unresolved (not completed by withholding). If user chooses release subset, explicit owner change records effects on supported platforms and original action requirements. Verify the applicable current scenario identities, exact runtime evidence and release gates; no planning audit is required.



### Current source-corpus qualification and VCP decisions

### Approved source-corpus diagnostic amendments

The 47 current version-qualified corrections are binding; runtime qualification is pending.

74 enabled by default (including mandatory FR-SYS-001); 12 opt-in. One canonical severity per rule. All 85 ordinary rules remain configurable. No new profile settings key, detector branch, provider, or architecture.

The current scoped predicates, fields, defaults and action guards override older behavior; preserve unchanged branches, evidence, anchors and acceptance identities.

#### Default-policy verification

Assert all 86 defaults against the single canonical catalogue in Plan 03, not an independently maintained release table.

#### Current rule contracts

Implement and verify the current 47 version-qualified predicates, schemas and action guards in Plans 03–05. Exact remaining amended schema/selector/oracle rows are consolidated in [current VCP clauses](../tracking/current-vcp-clauses.csv); they are binding, not a second rule implementation.

#### Real hook regression cases


| Case ID | Rule | Target | Signature | Expected | Source |
| --- | --- | --- | --- | --- | --- |
| VCP-HOOK-001 | FR-HK-002 | frappe.desk.doctype.notification_log.notification_log.get_permission_query_conditions | for_user | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/desk/doctype/notification_log/notification_log.py:103; 7831f4a6f53cd67fac7e9cd92e7363e27d21727e92a07acfd33d2ccf50270c82 |
| VCP-HOOK-002 | FR-HK-003 | frappe.desk.doctype.event.event.has_permission | doc, ptype=None, user=None | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/desk/doctype/event/event.py:294; 45e4ab8fe4fa41a86e768cd56a900652ea5fb33a9c819f14735b0a77213106d9 |
| VCP-HOOK-003 | FR-HK-003 | frappe.desk.doctype.todo.todo.has_permission | doc, ptype='read', user=None | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/desk/doctype/todo/todo.py:163; 322137be88c4b90151b9bc6db9dc699598c247c9cc941d8f84d9176ecf2fc8f6 |
| VCP-HOOK-004 | FR-HK-003 | frappe.desk.doctype.note.note.has_permission | doc, user | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/desk/doctype/note/note.py:77; 0d17c0b57a4f8904f93af8b1bc84824cbfd08ef25933eff50c9abfa32890cc6f |
| VCP-HOOK-005 | FR-HK-003 | frappe.core.doctype.user.user.has_permission | doc, user | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/core/doctype/user/user.py:1286; 857f60d0123bb89705bf7306712f5f38639fea09ac70e98c95fe7b5454f1d3cf |
| VCP-HOOK-006 | FR-HK-003 | frappe.desk.doctype.dashboard_chart.dashboard_chart.has_permission | doc, ptype, user | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/desk/doctype/dashboard_chart/dashboard_chart.py:70; 441f7b2e4c62d152edd6a930e61ad5dad872017280b925ee26ee2f67d1dfa996 |
| VCP-HOOK-007 | FR-HK-003 | frappe.desk.doctype.number_card.number_card.has_permission | doc, ptype, user | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/desk/doctype/number_card/number_card.py:106; 1620f093eddbd54eb705d1be46017c1d9ae66630e82edff6bcb4e55a83ccca74 |
| VCP-HOOK-008 | FR-HK-003 | frappe.desk.doctype.kanban_board.kanban_board.has_permission | doc, ptype, user | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/desk/doctype/kanban_board/kanban_board.py:58; ef49727bb75423ccc8166fe59efffdf6b13f9ae95093c412d788bd39ed0b68d3 |
| VCP-HOOK-009 | FR-HK-003 | frappe.contacts.address_and_contact.has_permission | doc, ptype, user | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/contacts/address_and_contact.py:19; e600997ec2fc139f41fd43353a946f56d5ce37f0a8b1263b47b287a4b16f5601 |
| VCP-HOOK-010 | FR-HK-003 | frappe.contacts.address_and_contact.has_permission | doc, ptype, user | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/contacts/address_and_contact.py:19; e600997ec2fc139f41fd43353a946f56d5ce37f0a8b1263b47b287a4b16f5601 |
| VCP-HOOK-011 | FR-HK-003 | frappe.core.doctype.comment.comment.has_permission | doc, ptype='read', user=None, debug=False | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/core/doctype/comment/comment.py:125; 01f9bb9d02a71722e0f75ce2d5586dec44e84f1dc87749986db128c1fb078614 |
| VCP-HOOK-012 | FR-HK-003 | frappe.core.doctype.communication.communication.has_permission | doc, ptype, user=None, debug=False | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/core/doctype/communication/communication.py:524; 295cc26eda042c81868e09e2b3ef5d90e830b3d336ff02b292394318dc96f985 |
| VCP-HOOK-013 | FR-HK-003 | frappe.workflow.doctype.workflow_action.workflow_action.has_permission | doc, user | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/workflow/doctype/workflow_action/workflow_action.py:84; d9406e01782976c8e1d408a67956c407821a66e526e13fee5757d8e56022121c |
| VCP-HOOK-014 | FR-HK-003 | frappe.core.doctype.file.file.has_permission | doc, ptype=None, user=None, debug=False | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/core/doctype/file/file.py:1094; bae798c5adf72673d3fc99d023582de1b3b32a10a0c4bcbf772af37ae3d2edb3 |
| VCP-HOOK-015 | FR-HK-003 | frappe.core.doctype.prepared_report.prepared_report.has_permission | doc, user | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/core/doctype/prepared_report/prepared_report.py:303; b10674200bb265af229318b450f5bedaa14b75916ebeabe93542d51aba7c7652 |
| VCP-HOOK-016 | FR-HK-003 | frappe.desk.doctype.notification_settings.notification_settings.has_permission | doc, ptype='read', user=None | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/desk/doctype/notification_settings/notification_settings.py:177; 9bd3cd346bbc5a7217d5a795de86c453b579e8b59841400a98b45eb94f24f872 |
| VCP-HOOK-017 | FR-HK-003 | frappe.desk.doctype.dashboard_settings.dashboard_settings.has_permission | doc, ptype='read', user=None | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/desk/doctype/dashboard_settings/dashboard_settings.py:45; d8b0b6847255293e6f24e2d4554becec8a49640fbe3e5e6709301faf25aa3408 |
| VCP-HOOK-018 | FR-HK-003 | frappe.desk.doctype.notification_log.notification_log.has_permission | doc, ptype='read', user=None | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/desk/doctype/notification_log/notification_log.py:113; 7831f4a6f53cd67fac7e9cd92e7363e27d21727e92a07acfd33d2ccf50270c82 |
| VCP-HOOK-019 | FR-HK-003 | frappe.email.doctype.document_follow.document_follow.has_permission | doc, ptype='read', user=None | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/email/doctype/document_follow/document_follow.py:18; e529106c432c9940bd95f3f7a358727798dabb9fab32fa8a5718feee8930c276 |
| VCP-HOOK-020 | FR-HK-003 | frappe.desk.doctype.workspace.workspace.has_permission | doc, ptype='read', user=None, debug=False | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/desk/doctype/workspace/workspace.py:532; 32445b5466c9c0b25f9851af8ad5455bf99158b5b82c3a264f87e493fa4ade5d |
| VCP-HOOK-021 | FR-HK-004 | frappe.workflow.doctype.workflow_action.workflow_action.process_workflow_actions | doc, state | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/workflow/doctype/workflow_action/workflow_action.py:92; d9406e01782976c8e1d408a67956c407821a66e526e13fee5757d8e56022121c |
| VCP-HOOK-022 | FR-HK-004 | frappe.core.doctype.file.utils.attach_files_to_document | doc: 'Document', event | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/core/doctype/file/utils.py:313; 19c2cda04ac7576e5431a117fb886da8bfb9393fa49e6197e958c08ab6ca0267 |
| VCP-HOOK-023 | FR-HK-004 | frappe.workflow.doctype.workflow_action.workflow_action.process_workflow_actions | doc, state | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/workflow/doctype/workflow_action/workflow_action.py:92; d9406e01782976c8e1d408a67956c407821a66e526e13fee5757d8e56022121c |
| VCP-HOOK-024 | FR-HK-004 | frappe.workflow.doctype.workflow_action.workflow_action.process_workflow_actions | doc, state | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/workflow/doctype/workflow_action/workflow_action.py:92; d9406e01782976c8e1d408a67956c407821a66e526e13fee5757d8e56022121c |
| VCP-HOOK-025 | FR-HK-004 | frappe.workflow.doctype.workflow_action.workflow_action.process_workflow_actions | doc, state | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/workflow/doctype/workflow_action/workflow_action.py:92; d9406e01782976c8e1d408a67956c407821a66e526e13fee5757d8e56022121c |
| VCP-HOOK-026 | FR-HK-004 | frappe.core.doctype.file.utils.attach_files_to_document | doc: 'Document', event | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/core/doctype/file/utils.py:313; 19c2cda04ac7576e5431a117fb886da8bfb9393fa49e6197e958c08ab6ca0267 |
| VCP-HOOK-027 | FR-HK-004 | frappe.social.doctype.energy_point_rule.energy_point_rule.process_energy_points | doc, state | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/social/doctype/energy_point_rule/energy_point_rule.py:112; 2d7498240b34ff5778a7251678b060d458b8145b11d8feae315f79f6bb320e00 |
| VCP-HOOK-028 | FR-HK-004 | frappe.automation.doctype.milestone_tracker.milestone_tracker.evaluate_milestone | doc, event | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/automation/doctype/milestone_tracker/milestone_tracker.py:47; 58dce851bb04bfc0f34cdee7343ed3cc6e31bf722e725db925a79c6e639ec97d |
| VCP-HOOK-029 | FR-HK-003 | erpnext.assets.doctype.asset_activity.asset_activity.has_permission | doc, user=None, ptype=None | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/assets/doctype/asset_activity/asset_activity.py:49; 3cf0f071db309205ed6b8f39e0d0f7a837300ccbd292fc77a182aac7d4fa31b2 |
| VCP-HOOK-030 | FR-HK-003 | erpnext.crm.doctype.contract.contract.has_permission | doc: Contract, ptype: str \| None=None, user: str \| None=None | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/crm/doctype/contract/contract.py:257; 89f3a6bc79aa90286f9e6f9196dedd61323633963f3e047b75ee667f82e07c79 |
| VCP-HOOK-031 | FR-HK-003 | erpnext.telephony.doctype.voice_call_settings.voice_call_settings.has_permission | doc: VoiceCallSettings, ptype: str \| None=None, user: str \| None=None | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/telephony/doctype/voice_call_settings/voice_call_settings.py:39; ad707eb3e6e663191b605262bee01a81fba5a4760c18a95767911ca34284f440 |
| VCP-HOOK-032 | FR-HK-003 | erpnext.controllers.linked_company_permission.has_permission | doc, ptype=None, user=None | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/controllers/linked_company_permission.py:58; 9ce820f5c0f2e2e9aca3780d15cf2e5a903a0fc3a61515b4345afdb0244bf7e5 |
| VCP-HOOK-033 | FR-HK-003 | erpnext.controllers.linked_company_permission.has_permission | doc, ptype=None, user=None | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/controllers/linked_company_permission.py:58; 9ce820f5c0f2e2e9aca3780d15cf2e5a903a0fc3a61515b4345afdb0244bf7e5 |
| VCP-HOOK-034 | FR-HK-003 | erpnext.controllers.linked_company_permission.has_permission | doc, ptype=None, user=None | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/controllers/linked_company_permission.py:58; 9ce820f5c0f2e2e9aca3780d15cf2e5a903a0fc3a61515b4345afdb0244bf7e5 |
| VCP-HOOK-035 | FR-HK-003 | erpnext.controllers.linked_company_permission.has_permission | doc, ptype=None, user=None | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/controllers/linked_company_permission.py:58; 9ce820f5c0f2e2e9aca3780d15cf2e5a903a0fc3a61515b4345afdb0244bf7e5 |
| VCP-HOOK-036 | FR-HK-003 | erpnext.controllers.linked_company_permission.has_permission | doc, ptype=None, user=None | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/controllers/linked_company_permission.py:58; 9ce820f5c0f2e2e9aca3780d15cf2e5a903a0fc3a61515b4345afdb0244bf7e5 |
| VCP-HOOK-037 | FR-HK-003 | erpnext.controllers.linked_company_permission.has_permission | doc, ptype=None, user=None | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/controllers/linked_company_permission.py:58; 9ce820f5c0f2e2e9aca3780d15cf2e5a903a0fc3a61515b4345afdb0244bf7e5 |
| VCP-HOOK-038 | FR-HK-003 | erpnext.controllers.linked_company_permission.has_permission | doc, ptype=None, user=None | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/controllers/linked_company_permission.py:58; 9ce820f5c0f2e2e9aca3780d15cf2e5a903a0fc3a61515b4345afdb0244bf7e5 |
| VCP-HOOK-039 | FR-HK-003 | erpnext.controllers.linked_company_permission.has_permission | doc, ptype=None, user=None | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/controllers/linked_company_permission.py:58; 9ce820f5c0f2e2e9aca3780d15cf2e5a903a0fc3a61515b4345afdb0244bf7e5 |
| VCP-HOOK-040 | FR-HK-003 | erpnext.controllers.linked_company_permission.has_permission | doc, ptype=None, user=None | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/controllers/linked_company_permission.py:58; 9ce820f5c0f2e2e9aca3780d15cf2e5a903a0fc3a61515b4345afdb0244bf7e5 |
| VCP-HOOK-041 | FR-HK-004 | erpnext.stock.doctype.material_request.material_request.update_completed_and_requested_qty | stock_entry, method | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/stock/doctype/material_request/material_request.py:549; e8ad49df18b3d6832b0c5d2c528ccd7c3f45ae9e8b64430d8d5ace9eb6cbe1dd |
| VCP-HOOK-042 | FR-HK-004 | erpnext.stock.doctype.material_request.material_request.update_completed_and_requested_qty | stock_entry, method | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/stock/doctype/material_request/material_request.py:549; e8ad49df18b3d6832b0c5d2c528ccd7c3f45ae9e8b64430d8d5ace9eb6cbe1dd |
| VCP-HOOK-043 | FR-HK-004 | frappe.contacts.doctype.contact.contact.update_contact | doc, method | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | frappe-version-15/frappe/contacts/doctype/contact/contact.py:380; 41e11a33c168b48f8f409904d887bcf889866844b0f4dbf685f7f634b664313d |
| VCP-HOOK-044 | FR-HK-004 | erpnext.portal.utils.set_default_role | doc, method | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/portal/utils.py:4; 1ac75b44df39937d0774f1d29400d31149025f7f055e26aa80f11692c1a83a3d |
| VCP-HOOK-045 | FR-HK-004 | erpnext.support.doctype.service_level_agreement.service_level_agreement.on_communication_update | doc, status | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/support/doctype/service_level_agreement/service_level_agreement.py:886; 0c0a7c5780c7d2ae8e826f4dfe8d590eb58d2c1239233677278f9028a8e4f8da |
| VCP-HOOK-046 | FR-HK-004 | erpnext.support.doctype.issue.issue.set_first_response_time | communication, method | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/support/doctype/issue/issue.py:374; da8256c2df34b5d1de874e9a8744bb6982ab5e8f842079367a974f639bcbe5a3 |
| VCP-HOOK-047 | FR-HK-004 | erpnext.crm.utils.link_communications_with_prospect | communication, method | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/crm/utils.py:79; 522519adc0c23d20c260d60209dad6fba5ef12ade23c005142e870d7f2cf71af |
| VCP-HOOK-048 | FR-HK-004 | erpnext.crm.utils.update_modified_timestamp | communication, method | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/crm/utils.py:97; 522519adc0c23d20c260d60209dad6fba5ef12ade23c005142e870d7f2cf71af |
| VCP-HOOK-049 | FR-HK-004 | erpnext.crm.utils.link_events_with_prospect | event, method | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/crm/utils.py:128; 522519adc0c23d20c260d60209dad6fba5ef12ade23c005142e870d7f2cf71af |
| VCP-HOOK-050 | FR-HK-004 | erpnext.crm.utils.disable_opportunity_creation_on_contact_us_disabled | doc, method | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/crm/utils.py:11; 522519adc0c23d20c260d60209dad6fba5ef12ade23c005142e870d7f2cf71af |
| VCP-HOOK-051 | FR-HK-004 | erpnext.regional.italy.utils.sales_invoice_on_submit | doc, method | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/regional/italy/utils.py:353; 1263ba1ce56fe4d015ac695c694fe427456e079a2469d7119513cafe841fdf8e |
| VCP-HOOK-052 | FR-HK-004 | erpnext.regional.italy.utils.sales_invoice_on_cancel | doc, method | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/regional/italy/utils.py:420; 1263ba1ce56fe4d015ac695c694fe427456e079a2469d7119513cafe841fdf8e |
| VCP-HOOK-053 | FR-HK-004 | erpnext.regional.united_arab_emirates.utils.update_grand_total_for_rcm | doc, method | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/regional/united_arab_emirates/utils.py:91; 3d88f7bc8518c4e9023469cc7e4d588c75d60293bf5c62032ab3dd0f25aeac86 |
| VCP-HOOK-054 | FR-HK-004 | erpnext.regional.united_arab_emirates.utils.validate_returns | doc, method | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/regional/united_arab_emirates/utils.py:186; 3d88f7bc8518c4e9023469cc7e4d588c75d60293bf5c62032ab3dd0f25aeac86 |
| VCP-HOOK-055 | FR-HK-004 | erpnext.regional.italy.utils.set_state_code | doc, method | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/regional/italy/utils.py:509; 1263ba1ce56fe4d015ac695c694fe427456e079a2469d7119513cafe841fdf8e |
| VCP-HOOK-056 | FR-HK-004 | erpnext.support.doctype.issue.issue.update_issue | contact, method | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/support/doctype/issue/issue.py:333; da8256c2df34b5d1de874e9a8744bb6982ab5e8f842079367a974f639bcbe5a3 |
| VCP-HOOK-057 | FR-HK-004 | erpnext.telephony.doctype.call_log.call_log.link_existing_conversations | doc, state | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/telephony/doctype/call_log/call_log.py:181; 0ee0cf57e7f97b72346ee792bee48e1a43955839788c1279650304237295f213 |
| VCP-HOOK-058 | FR-HK-004 | erpnext.crm.utils.update_lead_phone_numbers | contact, method | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/crm/utils.py:16; 522519adc0c23d20c260d60209dad6fba5ef12ade23c005142e870d7f2cf71af |
| VCP-HOOK-059 | FR-HK-004 | erpnext.crm.doctype.email_campaign.email_campaign.unsubscribe_recipient | unsubscribe, method | No compatibility error for the observed base dispatch binding. Other proven additional event shapes may independently fail; unresolved forwarding yields partial. No signature mutation. | erpnext-version-15/erpnext/crm/doctype/email_campaign/email_campaign.py:258; 6e7fb907f9db85ed8e7c9130ce5449fdd024c240e27b1130f4f17b55077ba6a2 |

#### Policy acceptance

- **VCP-X-15** — Mandatory syntax stays always enabled/error despite presets, app/site override, suppression or global disabled. No branch severity, new settings key, new profile runtime or implicit fallback. (NOT RUN)

#### Retained limitations

Pinned PyPika commit unavailable; social-login dispatch unverified; other framework versions and catalogue equivalence not established; DT-006 separate and unchanged; A03/A04, U01–U07 and P06-D remain unresolved/deferred as before. No certification of 39 outside-scope rules. No general redesign.


### Package qualification and support cells

### RF-P13 — release, support and documentation gap closure (candidate)

No source/host tests, package build, support certification, docs publication or release performed. RF-P14 remains pending. Existing approved P21/P22/VCP/CRC, all RF-P04 resource budgets and RF-P05 WP-07 are controlling. Candidate evidence routes bind existing requirements rather than reproduce the diagnostic guides or audit. The first diagnostics release remains independent of F078 and later feature implementation; only applicable retained behavior, diagnostic tests and scope-approved gates bind that release. A full-scope release cannot advertise an unverified feature; F021 retains its exact missing-spec blocker.

#### Verification and support

Use cross-feature routes as witnesses against existing W01–W10, feature scenarios and G01–G17. The release evidence routes retain V21-01–11 verbatim and specify additional evidence joins, not additional canonical release checks. The support matrix expands P22-A six candidate mainstream targets × four CPython regular ABI minors; one grammar cp310-abi3 per target, 24 actual import cells and six grammar selections. Every cell remains NOT RUN or BLOCKED. P22-A metadata only: alpine-x64 candidate excluded pending separate host/Bench proof; alpine-arm64 no matching selected binding; linux-armhf/web/32-bit, PyPy/free-threaded or outside 3.11–3.14 unsupported by selected native pair. Do not convert these into new product exclusions or support claims without owner release-scope decision. Native Windows/macOS evidence blocked by current environment-specific scope; remote SSH/WSL/Dev Containers require actual server-host identity and topology, not client OS. Framework/ERPNext/Bench/CLI/DB exact version and runtime certificate combinations remain unqualified; no inferred matrix. Actual owner-supplied immutable environment and pins mandatory. No downloads, installs or runs. Use P22-A/B exact versions/locks, P21 real host and P22-C/D corpus/limits unchanged, including CR-C retention precedence. Current P22 performance targets are qualification ceilings, not observed claims.

#### Documentation destination and link ownership

C01 documentation destinations is a derived path projection of the approved 68 RF-P05 references, DOC-owned RF-P03 paths and split exact DOC-01 user/developer mappings. Duplicate compound paths are de-duplicated for destinations only; every feature/rule/action identity is preserved. Canonical per-domain guides own substantive topic; README/index/features link them, getting-started owns prerequisites, troubleshooting/support owns qualified failures, developer architecture/protocol/source-index/security guides link shared contracts, existing diagnostics individual rule and provider pages remain controlling. F069 and F008 cross-links preserve both exact mapped targets; no duplicate prose needed. Use the current `developer-docs/dev.md`, `developer-docs/publish.md`, and `developer-docs/registry.md` destinations. Do not restore retired paths. Internal requirements and exclusion records stay internal; existing docs reference outside RF-P03 path ledger is not write authority. F021 conditional only. RF-P02-NF-10-AC-01 preserves exact diagnostic profiles; RF-P02-PX-12-AC-01 and DX-01–11 remain internal deferred scope, user docs describe native Desk and verified source alternatives. DOC-01 mapping retains all 849 feature obligations (847 direct + 2 cross-scope), 86 rules, 127 branch references, 55 actions, 988 allocations, VCP/CRC; documentation does not substitute for execution. No current product guide regenerated.

Per applicable path record actual anchor, canonical identity/acceptance, build/hash, reviewer, link and example proof; check exact commands, configuration and schemas against installed candidate, accessible media, diagrams, text/escaping/CSP as relevant, no placeholder, secrets or roadmap/status in permanent guides. F021 must not appear as supported until resolved. Keep internal requirement status/fixtures out of public package. P22-B exact allowlist governs VSIX inclusion, not all docs destinations automatically bundled. Existing README/SUPPORT/LICENSE/CHANGELOG, runtime resources/skills and required notices only as P22 specifies; do not copy planning archive. Record canonical entry hashes, raw VSIX hash and installed artifact proof. Owner review gate on exact release scope and artifact. No automatic publishing.

```mermaid
flowchart LR
  A[Exact source, lock and environment pins] --> B[Existing P21/P22 and applicable feature tests]
  B --> C[Independent native and installed host proof]
  C --> D[Cross-feature and DOC-01 evidence]
  D --> E{Required gates and exact release scope pass?}
  E -->|No| F[FAIL or BLOCKED; retain evidence]
  E -->|Yes| G[Exact verified artifact and owner authorization]
  G --> H[Existing guarded release workflow]
```

Evidence bundle follows P22-B: pins.json, source-manifest.json, wheel-manifest.json, package-manifest.json, vsix.sha256, test_results.json, runtime-certificates.json, host-capabilities.json, benchmark-results.json, benchmark-samples.jsonl, operation-counts.json, commands.jsonl and sanitized stdout/stderr/exit. Record actual collection, raw receipts, status PASS/FAIL/BLOCKED/NOT_RUN; independent oracle and applicable gate, no unresolved required omission/skip. All 111 findings, seven blockers, 17 gates, nine P24 residuals, conditional PB-01 and 21 WPs unchanged. No implementation sequence changes; RF-P14 owns remaining slice/path/Git/test/doc admission planning only after separate authorization.

| target | python_abi | binding | binding_platform | grammar | grammar_platform | host | framework | status | gate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| linux-x64 | cp311-cp311 | tree-sitter==0.25.2 | manylinux x86_64 glibc >=2.17 | tree-sitter-javascript==0.25.0 cp310-abi3 | manylinux x86_64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | Primary Linux candidate; actual pinned host/import not run | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| linux-x64 | cp312-cp312 | tree-sitter==0.25.2 | manylinux x86_64 glibc >=2.17 | tree-sitter-javascript==0.25.0 cp310-abi3 | manylinux x86_64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | Primary Linux candidate; actual pinned host/import not run | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| linux-x64 | cp313-cp313 | tree-sitter==0.25.2 | manylinux x86_64 glibc >=2.17 | tree-sitter-javascript==0.25.0 cp310-abi3 | manylinux x86_64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | Primary Linux candidate; actual pinned host/import not run | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| linux-x64 | cp314-cp314 | tree-sitter==0.25.2 | manylinux x86_64 glibc >=2.17 | tree-sitter-javascript==0.25.0 cp310-abi3 | manylinux x86_64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | Primary Linux candidate; actual pinned host/import not run | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| linux-arm64 | cp311-cp311 | tree-sitter==0.25.2 | manylinux aarch64 glibc >=2.17 | tree-sitter-javascript==0.25.0 cp310-abi3 | manylinux aarch64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | Requires actual ARM64 worker and host; NOT RUN | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| linux-arm64 | cp312-cp312 | tree-sitter==0.25.2 | manylinux aarch64 glibc >=2.17 | tree-sitter-javascript==0.25.0 cp310-abi3 | manylinux aarch64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | Requires actual ARM64 worker and host; NOT RUN | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| linux-arm64 | cp313-cp313 | tree-sitter==0.25.2 | manylinux aarch64 glibc >=2.17 | tree-sitter-javascript==0.25.0 cp310-abi3 | manylinux aarch64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | Requires actual ARM64 worker and host; NOT RUN | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| linux-arm64 | cp314-cp314 | tree-sitter==0.25.2 | manylinux aarch64 glibc >=2.17 | tree-sitter-javascript==0.25.0 cp310-abi3 | manylinux aarch64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | Requires actual ARM64 worker and host; NOT RUN | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| win32-x64 | cp311-cp311 | tree-sitter==0.25.2 | win_amd64 | tree-sitter-javascript==0.25.0 cp310-abi3 | win_amd64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | BLOCKED native Windows topology under current environment-specific qualification | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| win32-x64 | cp312-cp312 | tree-sitter==0.25.2 | win_amd64 | tree-sitter-javascript==0.25.0 cp310-abi3 | win_amd64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | BLOCKED native Windows topology under current environment-specific qualification | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| win32-x64 | cp313-cp313 | tree-sitter==0.25.2 | win_amd64 | tree-sitter-javascript==0.25.0 cp310-abi3 | win_amd64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | BLOCKED native Windows topology under current environment-specific qualification | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| win32-x64 | cp314-cp314 | tree-sitter==0.25.2 | win_amd64 | tree-sitter-javascript==0.25.0 cp310-abi3 | win_amd64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | BLOCKED native Windows topology under current environment-specific qualification | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| win32-arm64 | cp311-cp311 | tree-sitter==0.25.2 | win_arm64 | tree-sitter-javascript==0.25.0 cp310-abi3 | win_arm64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | BLOCKED actual native Windows ARM64 host | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| win32-arm64 | cp312-cp312 | tree-sitter==0.25.2 | win_arm64 | tree-sitter-javascript==0.25.0 cp310-abi3 | win_arm64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | BLOCKED actual native Windows ARM64 host | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| win32-arm64 | cp313-cp313 | tree-sitter==0.25.2 | win_arm64 | tree-sitter-javascript==0.25.0 cp310-abi3 | win_arm64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | BLOCKED actual native Windows ARM64 host | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| win32-arm64 | cp314-cp314 | tree-sitter==0.25.2 | win_arm64 | tree-sitter-javascript==0.25.0 cp310-abi3 | win_arm64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | BLOCKED actual native Windows ARM64 host | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| darwin-x64 | cp311-cp311 | tree-sitter==0.25.2 | macosx x86_64 (3.14 minimum 10.13) | tree-sitter-javascript==0.25.0 cp310-abi3 | macosx x86_64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | BLOCKED native macOS topology | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| darwin-x64 | cp312-cp312 | tree-sitter==0.25.2 | macosx x86_64 (3.14 minimum 10.13) | tree-sitter-javascript==0.25.0 cp310-abi3 | macosx x86_64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | BLOCKED native macOS topology | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| darwin-x64 | cp313-cp313 | tree-sitter==0.25.2 | macosx x86_64 (3.14 minimum 10.13) | tree-sitter-javascript==0.25.0 cp310-abi3 | macosx x86_64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | BLOCKED native macOS topology | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| darwin-x64 | cp314-cp314 | tree-sitter==0.25.2 | macosx x86_64 (3.14 minimum 10.13) | tree-sitter-javascript==0.25.0 cp310-abi3 | macosx x86_64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | BLOCKED native macOS topology | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| darwin-arm64 | cp311-cp311 | tree-sitter==0.25.2 | macosx_11_0_arm64 | tree-sitter-javascript==0.25.0 cp310-abi3 | macosx_11_0_arm64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | BLOCKED native macOS topology | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| darwin-arm64 | cp312-cp312 | tree-sitter==0.25.2 | macosx_11_0_arm64 | tree-sitter-javascript==0.25.0 cp310-abi3 | macosx_11_0_arm64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | BLOCKED native macOS topology | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| darwin-arm64 | cp313-cp313 | tree-sitter==0.25.2 | macosx_11_0_arm64 | tree-sitter-javascript==0.25.0 cp310-abi3 | macosx_11_0_arm64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | BLOCKED native macOS topology | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |
| darwin-arm64 | cp314-cp314 | tree-sitter==0.25.2 | macosx_11_0_arm64 | tree-sitter-javascript==0.25.0 cp310-abi3 | macosx_11_0_arm64 | Actual target extension host; VS Code 1.109.0 + exact additional supported host version; pinned Python extension; actual remote topology if claimed | Exact installed framework/ERPNext/Bench/CLI/database/Python/Node combinations; R01–R14 as applicable; no inferred cross product support | BLOCKED native macOS topology | P22-A/T01–T08/T14/T16/T17; actual artifact/ABI/origin/hash/host proof and owner release scope required |

| id | kind | criterion | witness | scope | status |
| --- | --- | --- | --- | --- | --- |
| V21-01 | existing mandatory P21 release check | \| V21-01 \| D–F exactly 1,011 distinct family IDs; G P03–P05 and original suites collected; P06-D excluded \| | Exact existing P21 oracle/fixture and applicable P22/CRC evidence, actual collected test node, command and raw result, source/lock/installed artifact/environment hashes; independent review; no unexplained skip | Applicable approved release, no change to original criterion | NOT RUN |
| V21-02 | existing mandatory P21 release check | \| V21-02 \| Registry 86/127 and 50/58 exact selector mapping, no aliases or placeholders; P05/P06/P16-E \| | Exact existing P21 oracle/fixture and applicable P22/CRC evidence, actual collected test node, command and raw result, source/lock/installed artifact/environment hashes; independent review; no unexplained skip | Applicable approved release, no change to original criterion | NOT RUN |
| V21-03 | existing mandatory P21 release check | \| V21-03 \| Every rule case asserts real native result, exact range, coverage and suppression; P07–P16 \| | Exact existing P21 oracle/fixture and applicable P22/CRC evidence, actual collected test node, command and raw result, source/lock/installed artifact/environment hashes; independent review; no unexplained skip | Applicable approved release, no change to original criterion | NOT RUN |
| V21-04 | existing mandatory P21 release check | \| V21-04 \| Original 166 annotated parameters and 1 TODO reference, missing fixtures and approved parity deltas recorded; P12–P16 \| | Exact existing P21 oracle/fixture and applicable P22/CRC evidence, actual collected test node, command and raw result, source/lock/installed artifact/environment hashes; independent review; no unexplained skip | Applicable approved release, no change to original criterion | NOT RUN |
| V21-05 | existing mandatory P21 release check | \| V21-05 \| All 55 action IDs positive/reject and 13 original obligations; P18, I \| | Exact existing P21 oracle/fixture and applicable P22/CRC evidence, actual collected test node, command and raw result, source/lock/installed artifact/environment hashes; independent review; no unexplained skip | Applicable approved release, no change to original criterion | NOT RUN |
| V21-06 | existing mandatory P21 release check | \| V21-06 \| Runtime R01–R14 exact certificate state, no unverified executable actions; P07–P18 \| | Exact existing P21 oracle/fixture and applicable P22/CRC evidence, actual collected test node, command and raw result, source/lock/installed artifact/environment hashes; independent review; no unexplained skip | Applicable approved release, no change to original criterion | NOT RUN |
| V21-07 | existing mandatory P21 release check | \| V21-07 \| Actual host T27/T28/T29 version/instance/ABA and no fallback, required resource/config/multi-file capability unresolved unless proven; P20 \| | Exact existing P21 oracle/fixture and applicable P22/CRC evidence, actual collected test node, command and raw result, source/lock/installed artifact/environment hashes; independent review; no unexplained skip | Applicable approved release, no change to original criterion | NOT RUN |
| V21-08 | existing mandatory P21 release check | \| V21-08 \| Actual transport cancellation/session isolation, exact response bytes, worker accounting and restart; P03/P19/P20 \| | Exact existing P21 oracle/fixture and applicable P22/CRC evidence, actual collected test node, command and raw result, source/lock/installed artifact/environment hashes; independent review; no unexplained skip | Applicable approved release, no change to original criterion | NOT RUN |
| V21-09 | existing mandatory P21 release check | \| V21-09 \| Baseline and candidate regression coverage and existing functionality preserved; P02/G \| | Exact existing P21 oracle/fixture and applicable P22/CRC evidence, actual collected test node, command and raw result, source/lock/installed artifact/environment hashes; independent review; no unexplained skip | Applicable approved release, no change to original criterion | NOT RUN |
| V21-10 | existing mandatory P21 release check | \| V21-10 \| P22 scale/native packaging exact candidate and pins; no performance claim from operation counts \| | Exact existing P21 oracle/fixture and applicable P22/CRC evidence, actual collected test node, command and raw result, source/lock/installed artifact/environment hashes; independent review; no unexplained skip | Applicable approved release, no change to original criterion | NOT RUN |
| V21-11 | existing mandatory P21 release check | \| V21-11 \| Complete signed-off evidence record with exact source and lock hash; no skips/unexplained failures or unapproved capability gaps \| | Exact existing P21 oracle/fixture and applicable P22/CRC evidence, actual collected test node, command and raw result, source/lock/installed artifact/environment hashes; independent review; no unexplained skip | Applicable approved release, no change to original criterion | NOT RUN |
| RC01-R01 | Artifact pins and scope | Null/changed image, Python minor, Node/npm, actual host/framework/toolchain or wheel/lock hash blocks affected cell. Six candidate targets ×4 ABI cells; one grammar per target; no moving downloads or fallback. | P22-T01–T12; C01-support-matrix.csv; exact owner scope and raw wheel/native import receipts | Candidate RF-P13 evidence route; no new acceptance identity or release authorization | NOT RUN |
| RC01-R02 | Independent clean build and allowlist | Two clean isolated stages, canonical entry hashes equal, raw VSIX hashes separately recorded. Verify actual archive and installed paths; one native target, runtime resources/licenses/skills; exclude tests, planning, cache, secrets, other wheels. | P22-T10–T16; actual ZIP entries, checksums, size and source maps; no new path | Candidate RF-P13 evidence route; no new acceptance identity or release authorization | NOT RUN |
| RC01-R03 | Host and support claims | Test installed exact VSIX at minimum 1.109.0 and additional pinned version per claimed topology, real Python origin, native ABI, remote server target and startup; unsupported cells blocked or excluded only by owner. | P22-T03/T06/T16/T17; host and runtime certificates; F078 CLI smoke only if claimed | Candidate RF-P13 evidence route; no new acceptance identity or release authorization | NOT RUN |
| RC01-R04 | Cross-feature and resources | Use W01–W10 and C01-X01–X10 applicable routes; actual semantic correctness before performance, exact RF-P04/P22 limits, no resource improvement claim from counts. | Raw samples, eligibility/coverage, RSS/disk/worker/transport receipts; separate feature release scope | Candidate RF-P13 evidence route; no new acceptance identity or release authorization | NOT RUN |
| RC01-R05 | Documentation and media | All applicable DOC-01 topic mappings and exact destination receipts: source/test/build anchor, commands/settings/tool schema, successful and negative examples, links/diagrams, dark/light/high contrast, secrets and stale roadmap scan. No unverified F021 or native builder claims. | C01-documentation-destinations.csv; original feature/rule/action/exclusion registers; internal evidence only | Candidate RF-P13 evidence route; no new acceptance identity or release authorization | NOT RUN |
| RC01-R06 | Independent diagnostic release | WP-07 existing diagnostic docs, P21/P22 and CRC gates apply; no F078 or unimplemented Round A/B feature as prerequisite; unresolved applicable blocker remains fail/blocked; narrow documentation only verified scope. | RF-P05 approved work-package integration, WP-07, P24 residual and VCP/CRC evidence; owner scope decision | Candidate RF-P13 evidence route; no new acceptance identity or release authorization | NOT RUN |
| RC01-R07 | Release authorization | CI never publishes. Match exact tag/package version/channel, verified artifact hash and owner authorization, no fresh rebuild; missing/failing required cell blocks. | P22-T18; actual immutable manifest/VSIX, owner release approval; no publication now | Candidate RF-P13 evidence route; no new acceptance identity or release authorization | NOT RUN |
| RC01-R08 | Evidence completeness and no false certification | Each claimed scope record has exact source/fixture/command/pins, environment+lock+artifact hash, actual exit/outcome and raw evidence locator, independent expected oracle, reviewer disposition PASS/FAIL/BLOCKED/NOT_RUN; not applicable reason approved, no required missing evidence. | V21-11; P22-B evidence files; exact canonical IDs, no double-counting allocations or reference rows | Candidate RF-P13 evidence route; no new acceptance identity or release authorization | NOT RUN |


### Additional implementation and test paths

| Path | Narrow responsibility |
|---|---|
| `python/tests/diagnostics/test_runner.py` | Exact existing P13-T76 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P14-T32 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P15-T71 test assertion(s) after required production detectors/transport exist; no production scope.; Exact existing P16-T72 test assertion(s) after required production detectors/transport exist; no production scope. |

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| .github/workflows/ci.yml | MODIFY | PACKAGE | Collect pytest mandatory cases and verify exact package; no publish. | Use for this task only |
| .github/workflows/release.yml | MODIFY | PACKAGE | Verify and publish exact artifact; preserve release tag, version and channel checks. | Use for this task only |
| .vscodeignore | MODIFY | PACKAGE | Required runtime native metadata/licenses; exclude test/dev/audit material. | Use for this task only |
| README.md | MODIFY | DOC | Update diagnostic feature description and link to requirements; retain unrelated content. | Use for this task only |
| build/native-wheel-lock.json | CREATE | PACKAGE | Approved wheel artifact pins | Use for this task only |
| build/package_native.py | CREATE | PACKAGE | Platform/ABI wheel staging | Use for this task only |
| build/verification-pins.json | CREATE | PACKAGE | Immutable environment pin manifest | Use for this task only |
| build/verify-package.py | CREATE | PACKAGE | Exact VSIX verification | Use for this task only |
| bundled/native/manifest.json | CREATE | PACKAGE | Generated package manifest, not hand-written source | Use for this task only |
| docs/registry.md (RETIRED — developer-docs/registry.md) | MODIFY | DOC | Replace legacy diagnostic IDs and obsolete module references with canonical documentation links. | Historical original path only; no write to retired path |
| noxfile.py | MODIFY | PACKAGE | Separate lock maintenance and reproducible native packaging; retain runtime matrix. | Use for this task only |
| package.json | SCOPED SHARED | PACKAGE | only approved release/packaging script and minimum compatibility requirement if supported | Use for this task only |
| python/lsp_server.py | SCOPED SHARED | C03 | approved native bootstrap before parser import only | Use for this task only |
| python/mcp_stdio.py | SCOPED SHARED | C03 | approved native bootstrap before parser import only | Use for this task only |
| python/pyproject.toml | MODIFY | PACKAGE | Test discovery/bootstrap only if required, P21; no dependency decision. | Use for this task only |
| python/requirements-dev.txt | MODIFY | PACKAGE | Conditional test tooling changes only if P21/P22 approve. | Use for this task only |
| python/requirements.in | MODIFY | PACKAGE | Add approved proposed Tree-sitter pair subject to feasibility; no unrelated dependency upgrade. | Use for this task only |
| python/requirements.txt | MODIFY | PACKAGE | Regenerate exact approved runtime lock when feasibility proven; hash-verified manifest, no verification-time refresh. | Use for this task only |
| python/tests/diagnostics/fixtures/benchmark_corpus.py | CREATE | VERIFY | Deterministic corpus generator | Use for this task only |
| python/tests/diagnostics/fixtures/runtime-contracts.json | SCOPED SHARED | VERIFY | record actual runtime certificates only | Use for this task only |
| python/tests/diagnostics/test_packaging.py | CREATE | VERIFY | Native packaging tests | Use for this task only |
| python/tests/diagnostics/test_performance.py | CREATE | VERIFY | Benchmark acceptance tests, not rule-level performance tests | Use for this task only |
| python/tests/requirements.in | MODIFY | VERIFY | Conditional test dependency changes only if approved. | Use for this task only |
| python/tests/requirements.txt | MODIFY | VERIFY | Conditional regenerated test lock if approved. | Use for this task only |
| python/tests/test_skills_and_packaging.py | MODIFY | VERIFY | Migrate diagnostic imports/assertions or add regression checks; retain unrelated tests. See P02-B. | Use for this task only |
| requirements/README.md | CREATE | DOC | Permanent human-readable requirement and architecture documentation; P24 materializes accepted content. | Use for this task only |
| requirements/diagnostics/README.md | CREATE | DOC | Permanent human-readable requirement and architecture documentation; P24 materializes accepted content. | Use for this task only |
| requirements/diagnostics/architecture.md | CREATE | DOC | Permanent human-readable requirement and architecture documentation; P24 materializes accepted content. | Use for this task only |
| requirements/diagnostics/configuration.md | CREATE | DOC | Permanent human-readable requirement and architecture documentation; P24 materializes accepted content. | Use for this task only |
| requirements/diagnostics/quick-actions.md | CREATE | DOC | Permanent human-readable requirement and architecture documentation; P24 materializes accepted content. | Use for this task only |
| requirements/diagnostics/rule-catalog.md | CREATE | DOC | Permanent human-readable requirement and architecture documentation; P24 materializes accepted content. | Use for this task only |
| requirements/diagnostics/rules/api.md | CREATE | DOC | Canonical behavior, examples, status and action policy for this category. | Use for this task only |
| requirements/diagnostics/rules/correctness.md | CREATE | DOC | Canonical behavior, examples, status and action policy for this category. | Use for this task only |
| requirements/diagnostics/rules/doctype.md | CREATE | DOC | Canonical behavior, examples, status and action policy for this category. | Use for this task only |
| requirements/diagnostics/rules/fixtures.md | CREATE | DOC | Canonical behavior, examples, status and action policy for this category. | Use for this task only |
| requirements/diagnostics/rules/hooks.md | CREATE | DOC | Canonical behavior, examples, status and action policy for this category. | Use for this task only |
| requirements/diagnostics/rules/patches.md | CREATE | DOC | Canonical behavior, examples, status and action policy for this category. | Use for this task only |
| requirements/diagnostics/rules/performance.md | CREATE | DOC | Canonical behavior, examples, status and action policy for this category. | Use for this task only |
| requirements/diagnostics/rules/quality.md | CREATE | DOC | Canonical behavior, examples, status and action policy for this category. | Use for this task only |
| requirements/diagnostics/rules/reports.md | CREATE | DOC | Canonical behavior, examples, status and action policy for this category. | Use for this task only |
| requirements/diagnostics/rules/security.md | CREATE | DOC | Canonical behavior, examples, status and action policy for this category. | Use for this task only |
| requirements/diagnostics/rules/system.md | CREATE | DOC | Canonical behavior, examples, status and action policy for this category. | Use for this task only |
| requirements/diagnostics/rules/transactions.md | CREATE | DOC | Canonical behavior, examples, status and action policy for this category. | Use for this task only |
| requirements/diagnostics/rules/translations.md | CREATE | DOC | Canonical behavior, examples, status and action policy for this category. | Use for this task only |
| requirements/diagnostics/rules/ux.md | CREATE | DOC | Canonical behavior, examples, status and action policy for this category. | Use for this task only |
| requirements/diagnostics/testing.md | CREATE | DOC | Permanent human-readable requirement and architecture documentation; P24 materializes accepted content. | Use for this task only |
| requirements/diagnostics/validation.md | CREATE | DOC | Permanent human-readable requirement and architecture documentation; P24 materializes accepted content. | Use for this task only |
| requirements/features/feature-tracker.md | CREATE | DOC | Permanent human-readable requirement and architecture documentation; P24 materializes accepted content. | Use for this task only |
| skills/frappe-patches-and-fixtures/SKILL.md | MODIFY | DOC | Conditional update only if MCP invocation or patch validation guidance changes. | Use for this task only |
| skills/frappe-workspace.instructions.md | MODIFY | DOC | Conditional update validation tool usage for accepted MCP schema and patch validation. | Use for this task only |
| typescript/src/common/constants.ts | MODIFY | C01 | Native runtime/target selection configuration only; no unrelated constants. | Use for this task only |
| typescript/test/host/diagnosticsHost.test.ts | CREATE | VERIFY | Real VS Code host entrypoint | Use for this task only |
| typescript/test/host/fixture-extension/package.json | CREATE | VERIFY | Independent installed-host test driver | Use for this task only |
| typescript/test/host/tsconfig.json | CREATE | VERIFY | Isolated host test compilation | Use for this task only |
| python/tests/diagnostics/test_performance.py | CRC scoped overlay | VERIFY | CR-C-T23/T24 and existing P22 budgets; real measurements only | Use for this task only |


### Performance and lifecycle qualification workloads

- **W01 — P22 BASE/PARITY/SMALL/LARGE/LIMIT/REAL:** Exact P22-C/D; do not replace existing generator or counts **Measure:** Inherited exact metrics/semantic assertions (P22-T21–40, CR-C-T23/24).
- **W06 — MCP/UI/validation mixed pressure:** Initialized validation clients, authenticated sessionless and valid-session non-validation, explicit unknown session, sessionless validation; 2 MiB body boundary, slow pre-classification client, overload/cancel control, expiry/delete mixed requests; metadata-only barrier with open source and subsequent source-ready workspace cursor. **Measure:** Actual handler/thread/lease count, P20 caps and P22 fairness, transport vs service time; exact failed resource_limit validation envelope, existing non-validation behavior, validation-only expiry/delete, no pre-parse control assumption; open partial publish before source-ready and full cursor only after source-ready; no partial persistence, no stale clear. (B02 B04 B11 B12 B26).

### Acceptance tests

Execute tests assigned to `WP-07` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->

# Plan 05 — Prospective validation and quick actions

**Storage invariant:** Use the SQLite-backed capture/query design in Plan 03 after WP-04-A; no resident workspace mirror or legacy fallback.


<!-- task WP-04-B -->

## 19 — WP-04-B: Persistence and targeted prospective validation — prospective proof

Prerequisite: WP-R13. Components: C05 C08 C11 C14.  Resource budgets: B02 B03 B23 B25 B28 B30.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/diagnostics/test_cache.py` | 56 |
| `python/tests/diagnostics/test_sqlite_index.py` | 5 |


### SIDX-01 — bounded scheduler, dependency and candidate proof

Use generation-tagged indexed eligibility pages, 512 pending jobs/256 write entries and 64-source batches; exact changed key and partition cursors from C05 rather than all-path membership set. Closed durable slot observers queried by typed key/partition; active document proof stays active only. Preserve inherited 1,000,000 current proof-edge cap via SQL count/active owner accounting; clear affected publication and mark incomplete if proof cannot be retained, no silent loss. Dirty partition fallback must actually reconcile all potentially affected authorized sources; missing observer is not negative proof. Candidate overlay masks touched file rows including removals and new names over one pinned capture; candidate facts never stored, no global map clone or raw candidate temp file. Original P17/P18 scope limits, exact currentness, postconditions and no unsafe subset plan remain. This is WP-04-B only, not earlier provider implementation. See WP-04-A §§D–E for exact capture/invalidation contract.

### SIDX-01 — exact added test bindings (NOT RUN)

These are additional acceptance cases, not replacement IDs. Implement only within authorized owning checkpoint;  In the compatible local test environment, execute the listed Python nodes with `python -m pytest <path>::<node>` from the repository root (substitute the literal binding below); for TypeScript use the repository’s existing qualified test runner/build and exact named test case. Installed-host, cross-process and benchmark cases require their actual stipulated topology/evidence, not a mocked pass. A path or node label is not an executed test.

**SIDX-T31 — `python/tests/diagnostics/test_sqlite_index.py::test_reverse_dependency_fanout`**

Fixture: 10k closed-file slot observers, one exact key with 2 matches, wildcard partition, missing observer

Assert: Exact join visits relevant rows only for narrow delta; bounded batches for wildcard; missing proof triggers sound census, not absence; no in-memory closed-file graph.

Preserves: P19-T*,RA-02. Status: NOT_RUN.

**SIDX-T32 — `python/tests/diagnostics/test_sqlite_index.py::test_workspace_cursor_change_and_cancel`**

Fixture: 64-file page; new/delete path between pages, cancel while worker blocked; open and disabled sources

Assert: No mixed-generation completeness, bounded requeue/restart with disk dedup; no skipped additions or stale publish; no extra task per file; workers release after exit.

Preserves: P19-C,B02. Status: NOT_RUN.

**SIDX-T33 — `python/tests/diagnostics/test_sqlite_index.py::test_prospective_overlay_closure`**

Fixture: Candidate changes controller symbol and formerly absent reference; unrelated app, >64 or >8MiB closure, external unknown

Assert: Exact old/new typed key closure including negative lookups, no incomplete subset approval; no global overlay/disk candidate bytes; limits and original proof unchanged.

Preserves: P17/P18,P19-T67. Status: NOT_RUN.

**SIDX-T34 — `python/tests/diagnostics/test_sqlite_index.py::test_publication_lifecycle_without_closed_maps`**

Fixture: Complete persisted disk, partial nonpersistable, empty clean, closed/unindexed, delete/trust loss/site switch

Assert: Correct publish/clear/coverage, stable slot observers and dirty partition fallback, no full closed-finding map; stale job rejected and no hidden reappearance.

Preserves: P19/P20. Status: NOT_RUN.

**SIDX-T35 — `python/tests/diagnostics/test_sqlite_index.py::test_dependency_scope_and_policy`**

Fixture: Reason-only config edit, A→B→A effective change, app B unchanged, overlay-negative then close

Assert: Preserve semantic hit only with exact stable proof; action raw revision invalidated; affected old results rejected, unrelated app stable.

Preserves: P06,P19,P17. Status: NOT_RUN.

### SIDX-01 — narrow path ceiling overlay

These exact additional or revised path responsibilities supersede only incompatible inherited storage dispositions. Existing 859 allocations remain traceable. Actual source-task admission remains explicit; no unrelated edits or new feature activation. Full exact scoped responsibility is in the included `tracking/sqlite-index-scope.csv`.

| Path | Owner | Scope |
|---|---|---|
| `python/tests/diagnostics/test_sqlite_index.py` | VERIFY | SCOPED MODIFY exact SIDX test cases SIDX-T31, SIDX-T32, SIDX-T33, SIDX-T34, SIDX-T35 only; all NOT_RUN until execution. |
| `python/frappe_lsp/diagnostics.py` | C11 | Consume DB-backed reverse observations/dirty cursor; active proof only, preserve scheduler and publication contract; no closed-workspace maps. |
| `python/frappe_engine/diagnostics/context.py` | C08 | Private candidate overlay and coherent capture proof using SIDX ports; existing prospective limits and P19 gates unchanged. |
| `python/frappe_engine/dependency_tracking.py` | C04 | Typed positive/negative/unknown reverse observers and exact invalidation via C05; no unbounded map. |

After WP-R13, use the completed neutral service and rules to prove edits against request-local candidate overlays. Capture authorized base revisions or proven absence, construct proposed candidate texts without mutating buffers, disk, indexed source or persistent cache, and derive a bounded dependent affected set through observed dependencies. Validate before/after under the same pinned applicable context and policy. Require exact current baseline and complete affected-set proof for executable offers; unknown dependencies, cancellation, stale revision, suppressed support, unsafe collateral effects or out-of-scope files withhold proof. C20 defines prospective affected-set closure; C12/C14/C18/C20 amendments bind independent scaffold and retained index evidence. Do not make a clean claim from a partial candidate run. A DocType rename candidate may resolve a field in the edited file but introduce an invalid dependent Link: validate that affected closure, reject if outside admitted scope. Keep zero durable writes for candidate validation. Close WP-04 only when both gates pass. F017 is workspace indexing: reuse existing FrappeEngine and currentness, not a second index; complete workspace scope begins only at source-ready or explicit blocked/partial. Read P19-C and the integrated deltas for the exact closure and action proof interfaces.


Controlling contracts: `P19-C-scheduling-and-prospective-validation.md` §§4–5 and C20/CR22/C12/C14/C18/C20 sections; `P19-D-acceptance-and-migration.md`; gate B in WP-04, CRC amendment.

### Feature ownership preserved

- **F017 — Workspace Indexing:** Dependency — effective schema/index invalidation; live Desk sync deferred. Index source JSON, customizations and fixtures; refresh saved/overlaid source and invalidate affected references under approved P19/CRC. Site-only changes remain explicitly unknown until authorized acquisition/export; no automatic Desk sync promised. Negative/edge: A live-only change without authorized export does not silently change source index; missing/null properties, deleted/renamed input, invalid JSON and stale revision must not publish current result.

### Regression suites (run after all referenced implementations exist)

```bash
python -m pytest python/tests/diagnostics/test_cache.py python/tests/test_bench_engine.py
```


### Implementation requirements

Documentation is verified at WP-07.

**Completion criteria:** A: single atomic v7 storage and lazy-slot cutover after WP-03; B: prospective overlays and exact proof after all 13 rule packages. LSP accepted eligible complete disk results alone may queue persistence. Partial observations survive; U03 purpose remains distinct.

### Atomic gate A/B boundary (only assigned gate is authorized)

#### Approved CR-C bounded implementation addition

#### Execution ordering and atomic cutover

The 21 package identities remain unchanged, all PENDING. WP-00 first checks actual schema release status and matching baseline receipts. WP-01 defines common immutable contribution identity and lifetime. WP-02 prepares shared projections, compact references and consumer migration, tests parity before deleting old fields, and removes independently retained MCP analyses when the corresponding consumer is switched. WP-03 supplies neutral validation and policy.

WP-04 now has two bounded gates inside the same work package (not new package IDs): **A — storage foundation**, after WP-03 and before WP-R01–R13; **B — prospective proof**, after all WP-R01–R13, before WP-05. WP-04-A owns the sole coherent schema/storage cutover, together with the already prepared WP-02 producer and consumer changes. Do not publish an incompatible persisted format before all consumers are migrated. Where a consumer still reads the old representation, keep the old accepted index until the atomic cutover; do not introduce a durable compatibility shim or two live persisted models. Narrow LSP/MCP read/consumer changes needed by this cutover occur here; WP-06 retains final diagnostic transport and trusted maintenance command registration. WP-04 stays PENDING until both gates and their acceptance are satisfied. WP-05 keeps exact guarded action proofs, then WP-06 integrates transport and maintenance commands; WP-07 measures original and additional gates and prepares release. If proof of a field projection is incomplete, retain the necessary semantic value and gate its removal; never silently lose a public output or mark a failed projection complete. No whole-tree retained parser data to compensate for an incomplete index.

 Subsequent explicitly assigned implementation must honor the narrow path budgets, preserve unrelated source and tests, and stop for separately unapproved paths or semantics. Exact replacement shared memory byte/object limits, incompatible schema version after any released v7, and memory-only persistence remain separate decisions.


| Exact path | Permitted additional responsibility |
| --- | --- |
| python/frappe_engine/bench_graph.py | Sole v7 durable row/projection and lazy slot cutover, guarded 64-source batches, transactional clear and accounting |
| python/frappe_engine/index.py | Publish coherent new projection and scope views atomically |
| python/frappe_engine/dependency_tracking.py | Typed observation/negative dependency replay; no parallel capture |
| python/lsp_server.py | Adapt existing slot read/old publication consumer for atomic lazy storage cutover only; final neutral transport WP-06 |
| python/mcp_protocol.py | Complete atomic consumer migration if staged earlier; no legacy parallel format |
| python/tests/test_mcp_server.py | Verify same-contract consumer equivalence across storage cutover |
| python/tests/test_server.py | Lazy startup and coherent storage cutover regression |

| Additional case | Planned test owners (see full case binding for owning package) | Prior acceptance anchors |
| --- | --- | --- |
| CR-C-T01 | python/tests/test_bench_engine.py; python/tests/diagnostics/test_cache.py | P19-T12, P19-T14, P19-T38, P22-T19 |
| CR-C-T10 | python/tests/diagnostics/test_cache.py | P19-T07, P19-T10, P19-T36, P19-T39, P22-T24 |
| CR-C-T11 | python/tests/diagnostics/test_cache.py; python/tests/diagnostics/test_lsp_diagnostics.py | P19-T15, P19-T53, P19-T62, P22-T28 |
| CR-C-T12 | python/tests/diagnostics/test_cache.py; python/tests/diagnostics/test_lsp_diagnostics.py | P19-T16, P19-T20, P19-T22, P19-T49, P22-T28 |
| CR-C-T14 | python/tests/diagnostics/test_cache.py; python/tests/test_bench_engine.py | P19-T14, P19-T38, P19-T48, P19-T57, P22-T23, P22-T24 |
| CR-C-T15 | python/tests/diagnostics/test_cache.py; python/tests/diagnostics/test_lsp_diagnostics.py; python/tests/diagnostics/test_performance.py | P19-T32, P19-T33, P19-T57, P22-T26, P22-T38 |
| CR-C-T16 | python/tests/diagnostics/test_cache.py | P19-T34, P19-T35, P19-T41, P19-T42, P22-T35 |
| CR-C-T19 | python/tests/diagnostics/test_cache.py; python/tests/diagnostics/test_lsp_diagnostics.py; typescript/test/diagnostics.test.ts | P19-T39, P19-T40, P19-T41, P19-T42, P22-T35 |


### Additional regression suites (run once their nodes exist)

```bash
python -m pytest python/tests/diagnostics/test_cache.py python/tests/test_bench_engine.py
```



### Interfaces and algorithms

Current amended predicates and schemas control. Implement shared dependencies in their owning tasks.

#### P19-C-scheduling-and-prospective-validation — operative technical contract

#### 1. Controller and job ownership

`python/frappe_lsp/diagnostics.py::DiagnosticsController` is the sole LSP scheduler and publication owner. Construct from current engine, ValidationService, trusted policy provider, adapter document registry and callbacks at existing LSP composition root. Do not import lsp_server from controller or create second engine. Migrate `_DIAG_TASKS`, `_DIAG_TIMERS`, `_WORKSPACE_DIAGNOSTICS`, `_DIAGNOSTIC_GENERATION`, `_DISK_DIAGNOSTICS`, `_DIAGNOSTIC_DEPENDENTS`, `_PUBLISHED_DIAGNOSTICS` and old synchronous fallback into this controller; remove superseded state/paths. Existing `_EDITOR_DEPENDENTS`, document preparation and non-diagnostic features remain independent, consume shared change batch where necessary. All controller state on owning event loop. Worker only returns immutable result or typed failure. Never publish or modify cache from worker callback directly. No `asyncio.to_thread` per indexed file; bounded worker pool with cooperative cancellation.

```python
@dataclass(frozen=True, slots=True)
class ValidationJob:
    path: str
    document_instance: int | None
    source_generation: int
    request_generation: int
    engine_epoch: str
    scope_generation: int
    priority: Literal['open','changed','workspace']
    workspace_run_id: str | None
```

One latest desired job per canonical path in active pending map, one running job per path; generation increment on every superseding desired request/lifecycle. Canonical alias handling prevents duplicate jobs/publication. Priority open > changed disk > workspace cursor; open debounce 150 ms change, save/open 0 ms after engine buffer/index reconciliation (existing 250 ms scheduler/150 ms queue evidence; proposed P22 tunable constants). Debounce resets latest desired generation; one timer per active open source, no timers for every disk candidate. Cancel old running token immediately on newer request, but retain worker slot until it actually exits; do not treat cancelled await as stopped thread. After result or cancellation release slot, schedule latest desired generation if still eligible. No stale retry busy loop: reconciliation event or explicit refresh supplies new request; one coalesced retry on observed current state change, then wait for readiness event if unchanged.

Controller ports (internal names): `on_document_ready(path, instance, version)`, `on_document_closed(path, instance)`, `on_change_batch(batch)`, `on_policy_change(delta)`, `request_workspace_validation(scope)`, `cancel_workspace(run_id)`, `shutdown()`. All trigger exact eligibility/authorization. `on_document_ready` only after authoritative engine buffer registration, not competing parse of editor text; `didSave` first reconcile captured bytes and live contribution, still buffer origin until close. Close clears live findings/ref generation, removes buffer and waits for disk contribution reconciliation, then queues authorized indexed disk source; cannot publish closed live result. Delete, rename, trust loss or app opt-out cancels affected jobs, clears published URI and drops reverse edges. Engine replacement shuts down old controller generation, discards late results and pending writes, then new capture. P20 finalizes event wiring and status transport.

#### 2. Eligibility and workspace run

Workspace validation is an internal bounded LSP controller operation over existing indexed eligible files; no new MCP workspace tool or public validate API without separately approved protocol scope. Retain existing automatic workspace validation at metadata/source readiness and incremental changes. User-triggered refresh may reuse existing command/notification in P20; no automatic bench command. Source readiness phases: metadata-only can validate open source with explicitly partial relevant symbol coverage; full workspace cursor starts when source index ready (or explicitly reports blocked/partial if unavailable). No treating absent index as empty workspace success. `FileInput` for closed disk, `DocumentInput` for registered open source, `SnippetInput` only explicit headless validation. Every job still uses service authorization and P04/P06 classification.

| Candidate | Scheduling behavior |
|---|---|
| Indexed `.py`, `.js`, `.jsx`, eligible `.json`, exact app `patches.txt` | Workspace disk validation, unless existing editor participation gate excludes; P04 source role/domain decides branches |
| Open authorized supported but unindexed file | Structural/known metadata validation, nonpersistable; no fictitious owner |
| Existing LSP-disabled app/site app | Preserve editor participation exclusion (no LSP publication), metadata remains indexed; explicit headless scope handled per P03/P06 |
| Diagnostics-disabled ordinary app/global rule | Mandatory syntax still scheduled for otherwise eligible sources; no ordinary detector execution |
| Invalid app diagnostic policy | Mandatory syntax; ordinary coverage unavailable and explicit issue |
| Unknown ownership or selected site | Evaluate proven structural branches, partial affected metadata/policy as specified |
| Unsupported language, generic .txt, denied/sensitive path | No ordinary workspace job; explicit request gets typed nonapplicable/rejected outcome |
| Eligible file opened during disk job | Cancel/drop disk result; current buffer priority |

Workspace run owns a generation-tagged SQL keyset cursor, not a resident file_index. Enumerate eligible canonical rows in deterministic scope order in <=64-source pages and bounded pending queue; release read transaction between pages, validate each source in own coherent capture. On generation change resume only when delta proves unaffected range; otherwise restart census and disk-keyed dedup, coalesce affected partition without dropping work. Skip open/disabled/removed/unauthorized sources, recheck at dequeue. One current scope cursor; yield to loop, no task per file, cancellation only workspace-owned jobs with actual worker exit; open/changed requests independent. New scope run rejects old progress/results. Maintain exact discovered/current/cache-hit/partial/skipped/failed/cancelled counts, no fixed total before complete census. Status running/complete/partial/cancelled/superseded/failed derives actual coverage. P20 mapping unchanged.

#### 3. Bounds and fairness

| Resource | Proposed initial bound |
|---|---:|
| Concurrent validation workers | 4 total; reserve one open/interactive slot when workspace work running |
| Pending path jobs | 512 total, coalesced by path |
| Workspace cursor batch | 64 |
| Consecutive high-priority dispatches while lower priority pending | 8, then dispatch one lower-priority if slot available |
| Pending persistence write entries | 256 |
| Active workspace cursors | 1 per current controller scope |
| Source bytes per job | 2,000,000 (existing disk limit extended P03) |

Open/change events coalesce into latest desired generation; queue overflow uses dirty partition/cursor, never unbounded per-path shadow queue. Open documents retain existing document registry; if more open documents than queue capacity, iterate dirty open registry by priority rather than allocate overflow tasks. Bounded fair scheduling uses round-robin changed/whole-workspace after burst; reserve interactive slot, do not starve lower-priority work indefinitely when finite changes settle. Workers check cancellation before acquisition, parse/preparation boundaries, between facts/rules/candidates and bounded flow loops, before finalization. Shared parser may be noninterruptible for one call; no promise of immediate termination, stale result discarded and concurrency slot retained. No force-kill thread, no fallback parser. P22 measures limits and resource profile; no performance result yet.

Write queue: enqueue only accepted complete eligible disk records, dedup latest per path/generation; if full, skip persistence for new result rather than block interactive validation or lose finding. Flush up to 64 via engine guarded commit; on stale skip no retry, on storage failure explicit cache unavailable and continue current analysis. Shutdown cancels pending jobs, drops pending write tokens, waits for worker ownership release through controlled lifecycle; no post-shutdown publication/write. P20 handles actual async lifecycle and process shutdown; no synchronous diagnostic fallback if loop absent/closed.

#### 4. Publication gate and invalidation

After worker completes, on controller loop verify: same engine/controller epoch, current requested generation/path/document instance/version, authorized current source identity, current scope/policy projection, registry/parser identity, required observations/signatures and relevant change journal. No await between final acceptance and publication bookkeeping/dispatch; engine currentness check uses a fresh short C05 read transaction and generation/observation validation; never an unpinned resident view. A relevant change observed after decision is a new invalidation event; no guarantee against filesystem changes not delivered yet. If result stale/cancelled drop and never replace current edges. If failed/rejected/notapplicable clear previous finding publication for that source and expose typed issue/status; no empty successful result. If partial publish only proven current findings plus coverage status, record volatile retry observations in bounded active state, no persistent diagnostic slot. Complete current results update bounded active publication bookkeeping at owner-loop acceptance. The guarded asynchronous C05 writer commits eligible disk slots and persistent observation edges together; if commit is rejected, do not cache the result. Live, partial and candidate results never enter durable slots, map to LSP diagnostics only after gate; preserve P05 ordering and canonical IDs. For no findings clear old list if necessary while retaining current coverage/negative dependencies. P20 specifies versioned publish parameters and data mapping. Recheck authorization for related locations. Old worker must not remove newer pending/running entries by path alone; exact job token comparison on release.

Affected app policy change must not invalidate unaffected B app result solely because global provider generation incremented: compare current effective source semantics and relevant journal entries. A→B→A policy for same affected source rejects old capture; reason-only raw edit rejects affected action config plans but preserves diagnostic semantic result. All published/current refs invalidated on trust/site engine lifecycle as required; no resurrection from same content. LSP-disabled app metadata remains available for other apps' reference checks. No global cache flush for per-app severity change.

#### 5. Candidate overlays for P17/P18

`diagnostics/context.py` provides an internal trusted `CandidateOverlay` context port, used by FixPlanner only, never exposed as untrusted `SnippetInput` path override. `ValidationService.validate` remains sole rule pipeline; planner invokes it within scoped candidate capture through internal context factory, not new detector, registry or parser. No candidate read/write against global mutable engine. Candidate source origin is `candidate`, never eligible for persistence/publication/action reference issuance. Overlay is immutable after construction, tagged with nonce and base view identity.

```python
@dataclass(frozen=True, slots=True)
class CandidateSource:
    path: str
    base_revision: RawRevision | VerifiedAbsent
    text: str
    role: SourceRole
    text_digest: Digest

@dataclass(frozen=True, slots=True)
class CandidateOverlay:
    base_view: AnalysisView
    nonce: str
    sources: tuple[CandidateSource, ...]
    prospective_policy: DiagnosticSettingsSnapshot | None
    affected_keys: tuple[DependencyKey, ...]
```

Algorithm:

1. Acquire one coherent authorized base view and original current result/evidence, every edit target and related proof through P19-A. Check P17 limits (8 file targets, 256 replacements, aggregate 2 MiB, etc.), exact expected substrings, base revisions/absence and approved capability. Recheck after developer choice. No rename/delete; only existing edits or approved exclusive creation. Normalize edits once, preserve exact text/encoding and map old to new offsets via sorted replacements. No mutation of global buffer or SQLite.
2. Construct prospective text for every target, strict parse with same parser and source role. Build changed contributions with existing `_parse_file_payload`/live contribution shared extraction refactored as pure text projection; no disk read of candidate path. Use existing pure per-source projection, selected schema/hook merge, indexed module/symbol and reverse observation queries over private masked overlay and pinned DB capture (SIDX-01); never call side-effectful `set_buffer`, `reconcile_paths`, `_publish_visible_snapshot`, `CacheStore.apply_delta` or global registry updates. Existing functions that mutate state must be factored into pure delta helper in same file, not copied algorithm. Prospective source lookup first candidate map then verified captured base, not live current disk; missing/unreadable base means no proof. New patch scaffold/patches file contributes same grammar and symbols as real file. Policy edit parsed through same P06 strict resolver; prospective raw revision remains distinct. Preserve base site/registry and authorized roots; no hypothetical app install or live DB effects. Install command uses separate P17 confirmed-intent preconditions, not simulated migration.
3. Compute changed keys and affected semantic closure from candidate contributions and recorded reverse observations. For source-local edit that leaves shared contributions unchanged, closure is edited sources plus any required related proof; no whole-bench scan. If shared schema/symbol/hook/patch change, include current known observing sources, relevant negative dependencies and source paths needed for provider postconditions; use exact current graph, not merely original target. Cannot assume unvalidated paths have no dependencies. Where provider requires no new unrelated findings across affected consumers and complete closure cannot be established (unvalidated/unindexed candidates, opaque effects, unbounded impact), decline executable action; do not claim globally safe. P18 explicitly reviewed intended policy-scope changes preview effective scope via indexed app paths, no requirement to run every ordinary detector when change is only policy; verify policy effect and required representative/target postconditions, P17 reviewed declared scope exception. Bound closure validation to 64 sources and aggregate 8 MiB captured text, proposed P22; 8 edited targets remains unchanged. Over budget -> guidance/no executable plan, no partial success.
4. Validate original and prospective affected sources using same coherent registry/scope, source identities and policy (prospective only for explicit policy action). Each distinct text/config prepared once per request. Cache hit may serve original only if current proof complete; candidate always fresh same pipeline. Track observations of both views; map original vs candidate spans using offset map and declared provider target mapping (including embedded JSON). For unchanged regions compare rule, subject discriminator, mapped spans, surviving evidence/reason and severity/coverage; do not compare raw finding keys with differing source digest as if new unrelated finding. For replaced subject require explicit provider mapping and proof. Reject new syntax, new unrelated findings, unexplained disappearance or new/changed incomplete coverage; preserved existing unrelated findings allowed. Target finding removed or P18 explicit partial remediation (rate-limit evidence resolved, independent guest branch remains) must be proven. No source fix may use changed policy/suppression to hide target. Verify required semantic proof, patch identity preservation, resource creation absent, no unauthorized related location. Policy action compares expected effective gate/severity/suppression rather than pretending source transformation. Any unknown relevant proof -> no executable action.
5. Seal plan against exact base sources/target raw revisions, related base observations, candidate hashes, overlay result proof, current authority and policy raw revisions. Discard overlay in finally, no global index mutation, disk row, cache write, LSP publication, editor event or retained mutable facts. Recheck base capture and journal after validation and before plan handoff. If base changed relevantly, stale/replan and confirm again; never rebase old plan silently. Post-apply host outcome re-enters normal reconciliation, validation and targeted scheduling, not promoting hypothetical result. On partial multi-file application report actual host state and validate affected real files; no unsafe rollback or pretend all succeeded.

#### 6. Handoff

P20 specifies wire shapes, open/save/close/watch events, selected context and policy transport, controller lifecycle, status/progress and edit-host capabilities. P21 verifies pinned runtime and acceptance families in local development environment; P22 measures raw digest read cost, private per-source overlay and SQL capture cost, cache bounds and scheduling fairness. P23 reconciles evidence schema and stable reason enumeration. P24 consolidates normative contracts and implementation packages only, no internal audit history. No implementation authorized.


Prospective completeness proof: classify candidate delta by comparison of all diagnostic-relevant indexed contributions, including negative lookup universes. If no shared contribution changes, include all edited sources and required related proof. For changed shared contributions, known reverse edges are candidates only. Require a complete authorized consumer enumeration (including unvalidated sources, negative lookups and relevant unknown partitions) from existing indexed metadata or bounded inspection; prove no other consumer can observe the delta. If a required universe is incomplete, opaque or exceeds 64 sources/8 MiB, withhold executable action and record unresolved functional obligation. Policy-only declared scope exception remains P17/P18. A per-provider closure classification/consumer proof remains required in C05/C20 review.


#### C20 — Prospective affected-set proof (authorized refinement)

Use one of the following disjoint proof paths, selected by actual computed delta, not by action name or presumed low risk. A missing reverse edge never certifies no consumer.

1. **Contribution-preserving source edit.** Compare complete before/after semantic contributions using the same shared projection and dependency signatures, including exported names/signatures, registry-visible symbols, ownership, hook/schema/patch relationships, effective policy, completeness and negative lookup domains. Require complete proofs for both. If all externally observable signatures are unchanged and provider-specific external effects are excluded by its verified runtime/semantic contract, closure is edited sources plus actual related proof sources; include all affected local findings. A new local import must be checked, not automatically classified as local. Unknown dynamic effects or changed exports fall through to path 2, never assume unchanged.
2. **Contribution-changing source/resource edit.** Capture a complete authorized source census of every scope the changed keys can affect, including open overlays, indexed and eligible unindexed sources, cross-app consumers and negative lookups. Derive a sound narrowing set from complete existing semantic indexes only where their coverage and dependency-kind applicability are proven; otherwise include every eligible candidate in the affected scope. For each candidate either establish a current complete tracked observation set sufficient to exclude all changed keys (including absence/completeness domains), or validate original and prospective source with the same pipeline. A candidate with stale, missing, volatile, incomplete or untracked observations cannot be excluded. New source validated only prospectively with verified absent base; deleted/renamed targets remain forbidden. Count every source requiring capture or validation, including related proof, against 64 sources / 8 MiB, and retain 8 edited targets / 2 MiB edit budget. Use bounded cursor and stop as soon as proof cannot fit; do not enumerate all files per local edit or assume completeness from a partial cursor. If census scope is unknown/incomplete, dependencies cannot be statically bounded, or required source count/bytes exceeds cap, withhold the executable variant and report unresolved original functionality where required. No hidden subset or rollback.
3. **Explicit policy-only change.** Use P06 exact target hierarchy and raw revision; compare effective gate/severity/suppression across the explicitly declared affected indexed scope using policy-equivalence partitions. Include representative/target postconditions and no-effect detection; do not claim uniform effects for incomplete partitions or unrelated source fixes. Source diagnostics need not all run merely for approved intentional policy change. Saved-only policy semantics and host gates remain. Any source transform plus policy change outside approved recipe rejected.
4. **Confirmed install command.** Not simulated by overlay; P17 verified membership, authorized bench/site/app, exact argv, explicit confirmation and actual post-dispatch refresh. No source-fix postcondition inferred from command intent.

Retain a sealed closure witness with capture identity, proof path, changed signatures, census scope/completeness, included source revisions, exclusion proof dependency signatures (bounded, no unbounded path list), affected count/bytes and provider postconditions. Recheck all relevant witnesses and journal before handing off and at recheckAction; unknown or changed proof => stale/no action. Any unsupported required host operation remains a functional gate. P19-T66/T67/T73 and P22-T31 must assert an unvalidated consumer cannot be excluded merely by absence of reverse edges, an independently proven contribution-preserving edit needs no bench-wide scan, metadata-changing negative consumers included, unknown census/cap rejected, policy intended-effect exception preserved, and no real index/cache/publication mutation. These refine existing families; no new test identities.

#### CR22 — C20 independent prospective overlay

#### 6. C12/C14/C18/C20 integration amendments

C12: retain existing independent purpose, exact common reference/digest/ticket and outcome lifecycle from CR08. Extend its independent payload and receipt only as above; exact CR08/CR17 P20-B recovered; CR22 binds independent payload/receipt without changing ordinary purpose. Diagnostic existing-parent-only scaffold still exact provider. C14: prospective directory/file absence, parent identities, guard capabilities, registration raw revision and accepted save state captured as dependencies; never persist plans/tickets/partial/unknown/candidate outcomes. Existing committed SQLite epoch/revision and cache byte/sequence/prune transaction guards unchanged; actual created/deleted resources produce ordinary targeted path/negative-dependency invalidation, not direct cache mutation or invented index revision. Raw editor version/save and host identity checks not solved by SQLite lock. C20: prospective pure overlay contains all planned new files plus existing registration candidate and planned directory/package relationships, no real creates or filesystem reads from hypothetical paths. Directory operation does not imply parseable module; prove actual planned initializers, stub callable and exact registration identity/phase, no unexpected new finding or incomplete coverage; complete affected consumer census under P19 CR08 contribution witness/census rules and actual negative prefix/package/module, registration and hook consumers. Existing no-op registration still validate negative module observers; pending-save buffer prospective result not actual saved index. No optimistic cache writes, publication or global mutation; incomplete affected closure denies plan. No one-file/local proof shortcut. C18: narrow implementation ownership remains existing paths listed in P23-AX, no new production or test file reservation; new host capability mechanism feasibility is pending, requiring explicit authorization if more paths/dependencies necessary. Preserve original scaffold UI and nonpatch commands, remove duplicate TS insertion parser only at coordinated cutover with guarded host verified; no old parser/writes fallback. Original source and upstream fixtures remain untouched.

All C24–C28 providers require current surviving evidence and complete applicable prospective proof as P18-A/B/D CR22; no candidate list or structural finding constitutes transformation proof.


**Open proof condition U03:** Independent resource overlay/cleanup purpose must remain distinct from ordinary source edit. Resolve affected purpose/receipt contract; no diagnostic directory/deletion capability.

### Additional implementation and test paths

| Path | Narrow responsibility |
|---|---|
| `python/tests/diagnostics/test_cache.py` | Original named infrastructure assertion test_negative_lookup_dependency_revalidated; exact source oracle, test-only. |

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_engine/bench_graph.py | MODIFY | C05 | Update dependency import; structured patch parse and index support; retain CacheStore storage and engine lifecycle. | Shared WP-04 A/B scope; implement in dependency order |
| python/frappe_engine/diagnostics/cache.py | CREATE | C08 | Headless cache record identity, validation and serialization; no LSP objects or scheduler. | Shared WP-04 A/B scope; implement in dependency order |
| python/frappe_engine/diagnostics/context.py | SCOPED SHARED | C08 | dependency capture and cache proof only | Shared WP-04 A/B scope; implement in dependency order |
| python/frappe_engine/diagnostics/service.py | SCOPED SHARED | C08 | cache integration only | Shared WP-04 A/B scope; implement in dependency order |
| python/frappe_engine/security.py | SCOPED SHARED | C04 | approved narrow authorized read helper only | Shared WP-04 A/B scope; implement in dependency order |
| python/tests/diagnostics/test_cache.py | CREATE | VERIFY | Focused diagnostics test suite; exact cases in subsequent specifications. | Shared WP-04 A/B scope; implement in dependency order |
| python/tests/test_bench_engine.py | MODIFY | VERIFY | Migrate diagnostic imports/assertions or add regression checks; retain unrelated tests. See P02-B. | Shared WP-04 A/B scope; implement in dependency order |
| python/frappe_engine/bench_graph.py | CRC scoped overlay | C05 | Sole v7 durable row/projection and lazy slot cutover, guarded 64-source batches, transactional clear and accounting | Shared WP-04 A/B scope; implement in dependency order |
| python/frappe_engine/index.py | CRC scoped overlay | C05 | Publish coherent new projection and scope views atomically | Shared WP-04 A/B scope; implement in dependency order |
| python/frappe_engine/dependency_tracking.py | CRC scoped overlay | C04 | Typed observation/negative dependency replay; no parallel capture | Shared WP-04 A/B scope; implement in dependency order |
| python/lsp_server.py | CRC scoped overlay | C03 | Adapt existing slot read/old publication consumer for atomic lazy storage cutover only; final neutral transport WP-06 | Shared WP-04 A/B scope; implement in dependency order |
| python/mcp_protocol.py | CRC scoped overlay | C14 | Complete atomic consumer migration if staged earlier; no legacy parallel format | Shared WP-04 A/B scope; implement in dependency order |
| python/tests/test_mcp_server.py | CRC scoped overlay | VERIFY | Verify same-contract consumer equivalence across storage cutover | Shared WP-04 A/B scope; implement in dependency order |
| python/tests/test_server.py | CRC scoped overlay | VERIFY | Lazy startup and coherent storage cutover regression | Shared WP-04 A/B scope; implement in dependency order |


### Acceptance tests

Execute tests assigned to `WP-04-B` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task WP-05 -->

## 20 — WP-05: Action planning and provider registration

Prerequisite: WP-04-B. Components: C10 C08 C09 C29.  Resource budgets: B02 B03 B25 B26.

### Qualification requirements

**Runtime-dependent providers.** R14's three original Fix All variants (API/hook/keyword) require separate exact positive semantic-equivalence and negative incompatible-version/shape certificates; no action enabled on missing certificate, no `source.fixAll` or on-save route. Other runtime-dependent providers use the exact current VCP/CRC guards and R01–R13 applicable proof; source-only deterministic actions remain available only on their own proven eligibility. No certificate transferred across adapter, version, dependency, actual app order or host capability. Unproved actions return existing unavailable/review behavior rather than fabricated edits. Existing open P24 residuals U01–U07/A03/A04, DT-006 and P06-D are not globally waived; only exact already-authorized reconciliation governs.


### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/diagnostics/test_fix_cross_file.py` | 125 |
| `python/tests/diagnostics/test_fix_edits.py` | 9 |
| `python/tests/diagnostics/test_fix_local.py` | 90 |
| `python/tests/diagnostics/test_fix_planner.py` | 52 |
| `python/tests/diagnostics/test_policy.py` | 13 |
| `python/tests/diagnostics/test_service.py` | 1 |
| `python/tests/diagnostics/test_suppression.py` | 6 |


### SIDX-01 — provider query constraint

All 55 provider identities/allocations, evidence selectors, P17/P18 safety and C23 manual document-only Fix All remain unchanged. Query only the needed selected captured facts and reverse proof through C07/C05, not a file inventory or resident graph. Prospective proof uses completed WP-04-B private overlay, no persistent candidate or extra write permission. Missing/unknown/stale typed lookup follows existing guards; no executable action from incomplete closure. No rule or provider semantic changes in this amendment.

Use the completed rule evidence and prospective proof to implement pure typed action planning. Register exactly 55 identities, selectors, risk, choices and transformations from the current provider contracts; never infer an action from message text, stale or suppressed evidence. Resolve each plan against captured raw revisions and authorized paths; exact direct/reversible replacement, nonoverlapping edits and complete dependent proof are required. Separate reviewed edits, confirmed command intent, choice/guidance and guarded resource scaffold. A plan is not permission to execute host effects. Only three certified manual document Fix All variants; no automatic fix-all or source.fixAll. Hold U01/U05/U06/U07-dependent offers and all other unresolved proofs. P17/P18 and C23/C31 define exact behavior, not generic rewrites. The specific providers are below; use one provider or coherent shared group per authorization and test actual positive/rejection oracles. For independent scaffold and command effects, WP-06 owns transport and host enforcement, not this pure planner.


Controlling contracts: `P17-A-edit-planning-and-execution.md`, `P17-B-action-policy-and-disposition.md`, `P18-F-acceptance-and-allocation.md`, `P23-AT-C25-C28-specific-provider-delta.md`, `P23-AW-C23-C31-fix-all-and-guarded-scaffold-delta.md` for exact payload/choice/rejection/manual subset.

### Feature ownership preserved

- **F049 — DocType Typo Suggestion:** Reviewed DocType replacement with explicit indexed choice. Offer reviewed explicit indexed DocType choice only under approved evidence, then prospectively validate guarded edit. Negative/edge: Ambiguous choice, ordinary string, stale source, disabled rule, unauthorized edit; never automatically substitute fuzzy best match.

- **F050 — Field Typo Suggestion:** Reviewed field replacement, restricted to the proven effective owner and role. Offer reviewed indexed field replacement for proven owner/role and prospectively validate guarded edit. Negative/edge: Unknown parent/child owner, ambiguous field, invalid target, stale revision; no blind string edit.

- **F051 — Install Missing App:** Confirmed structured install-app command for the proven owning app and selected site; never infer installation from a fuzzy match. Offer confirmed structured install-app command only for proven owning app and explicit selected site; use qualified F004 operation and refresh actual result. Negative/edge: No trusted site, absent local app, stale evidence, cancellation or failure; no silent fetch or install.

- **F052 — Switch to Single DocType API:** Reviewed scalar Single conversion only when equivalent; other cases receive guidance. Offer reviewed scalar Single-read conversion only when approved equivalence holds; other shapes get guidance. Negative/edge: Unknown Single status, list/record or shape-changing conversion, incompatible arguments; no unapproved transformation.

- **F053 — Add Missing Hook Arguments:** Signature explanation and navigation via review-finding; no automatic parameter insertion or signature mutation. Display signature explanation and navigate to verified hook target through approved review-finding guidance. Negative/edge: Missing/ambiguous/decorated target, unsupported signature, stale evidence; no automatic parameter insertion or signature mutation.

- **F054 — Fix `doc_events` Event Name Typo:** Reviewed event-key replacement with explicit verified indexed choice. Replace event typo only for proven eligible hook/event and target. Negative/edge: Ambiguous name; custom hooks; unsupported version; duplicate target key.

- **F055 — Switch to `extend_doctype_class`:** Controller architecture guidance (also FR-HK-015); no automatic override-to-mixin rewrite. Offer reviewed controller-architecture guidance on proven eligible collisions, including version-qualified alternatives. Negative/edge: Unsupported extend hook, unresolved app order/MRO and conflicting overrides; no automatic override-to-mixin rewrite or hook rename.

- **F056 — Add `@frappe.whitelist()` Decorator:** Review endpoint evidence (also FR-HK-009); no automatic whitelist decorator or endpoint exposure. Display review-finding endpoint evidence and navigate to actual target when authorized. Negative/edge: Already whitelisted, alias or unknown target, guest exposure, stale revision; no automatic decorator insertion or endpoint exposure.

- **F057 — Parameterize `frappe.db.sql()`:** Reviewed SQL parameter binding when the actual expression and value binding are safe. Parameterize supported SQL pattern while preserving placeholders and argument order. Negative/edge: Dynamic identifiers; mixed formatting; unsupported expression; unsafe transformation refused.

- **F058 — Add `@rate_limit(...)` to Guest Endpoint:** Reviewed rate-limit addition only for the native missing-rate-evidence case with all prerequisites. Offer reviewed rate-limit addition only for native missing-rate-evidence branch with all approved import/decorator prerequisites. Negative/edge: Unsupported version, existing/unknown limiter, unspecified rate policy, stale scope; never infer guest exposure.

- **F059 — Fix Translation Format:** Reviewed Python/JavaScript format migration (also FR-TR-005) with equivalent evaluation. Correct approved translation-format branch preserving placeholders and argument binding. Negative/edge: Escaped braces, named placeholders, plural/context, dynamic text; no unsafe rewrite.

- **F060 — Wrap User-Facing String in `_()`:** Reviewed translation wrapper/import where safe; no automatic dynamic-expression rewrite. Wrap only proven user-facing translatable literal with approved helper. Negative/edge: Already translated; logging/internal identifier; dynamic text; JS vs Python helper; escaping.

- **F061 — Scaffold Missing Patch File:** Exclusive missing-module stub creation under a verified existing parent. No directory creation by the diagnostic action. Create exclusive missing patch-module stub only under verified existing parent, via approved guarded action. Negative/edge: Missing parent, symlink/path escape, existing file collision, stale evidence or cancellation; no directory creation or half-applied edit.

<!-- unit frappe.fix.replace-doctype -->
### `frappe.fix.replace-doctype`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T001 / P18-T002.
Branch allocation (not eligibility): FR-DT-001/python-reference, FR-DT-001/javascript-reference, FR-DT-001/hook-key, FR-DT-001/fixture-doctype.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/local.py::replace_doctype` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-DT-001 | python-reference; javascript-reference; hook-key; fixture-doctype | not-indexed | `doctype-reference` | `doctype:text, reference_role:text, reason:text` |

**Required evidence and rederived proof:** doctype, reference_role; subject use span; verified source literal/key and owning site scope. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** candidate:INDEXED.

**Algorithm:** Find bounded visible effective DocTypes through the existing index, filter by exact reference role, rank as P07/P08; choose one. Replace only direct literal or hook/fixture key token, re-encode according to language. Reject duplicate resulting hook key or changed target ownership of sibling entries.

**Before:**

```text
frappe.get_doc("Custmer", name)
```

**After / intended outcome:**

```text
frappe.get_doc("Customer", name)
```

**Reject / guidance boundary:** computed/shared alias, unknown site visibility, duplicate resulting key, incompatible fields.

**Specific postcondition:** Chosen DocType PRESENT; other field/schema findings not newly introduced. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: CR19 delta: exact four DT-001 / not-indexed selectors, doctype-reference, doctype/reference_role/reason text; canonical candidates only, current INDEXED choice, direct reversible use, same-role visibility and full dependent closure per P23-AQ §8. Individual contract reconciled in delta; runtime and integrated verification pending.

<!-- /unit -->


<!-- unit frappe.fix.replace-field -->
### `frappe.fix.replace-field`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T003 / P18-T004.
Branch allocation (not eligibility): FR-DT-002/python-reference, FR-DT-002/javascript-reference, FR-DT-002/expression-reference, FR-DT-002/fixture-filter, FR-DT-007/python-table-operation, FR-DT-007/javascript-table-operation.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/local.py::replace_field` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-DT-002 | python-reference; javascript-reference; expression-reference; fixture-filter | missing-field | `field-reference` | `doctype:text, field:text, reference_role:text, reason:text` |
| FR-DT-007 | python-table-operation; javascript-table-operation | not-table-field | `field-reference` | `doctype:text, field:text, reference_role:text, field_kind:text, reason:text` |

**Required evidence and rederived proof:** doctype, field, reference_role; field_kind for DT-007; child_doctype when resolved; exact field token. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** candidate:INDEXED.

**Algorithm:** Resolve same owning effective schema and field role, including child schema and projection alias restrictions. Select verified field; for DT-007 require Table/Table MultiSelect with usable child target and existing row keys compatible. Replace only reversible literal component or member identifier; preserve projection alias and other filter components; embedded edit uses unit mapping. Attribute replacement requires valid identifier and same reference role.

**Before:**

```text
inv.append("items", {"quantitty": 5})
```

**After / intended outcome:**

```text
inv.append("items", {"qty": 5})
```

**Reject / guidance boundary:** ambiguous owner, dynamic filter, nonidentifier member, changed child payload validity.

**Specific postcondition:** Selected field valid in same role; table kind and child references valid when applicable. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: CR19 delta: four DT-002 / missing-field and two DT-007 / not-table-field selectors, field-reference, doctype/field/reference_role/reason text plus field_kind for DT-007; same effective owner and role, current INDEXED choice, table/child compatibility, exact reversible mapping and prospective proof per P23-AQ §8. Individual contract reconciled in delta; runtime and integrated verification pending.

<!-- /unit -->


<!-- unit frappe.fix.replace-schema-reference -->
### `frappe.fix.replace-schema-reference`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T005 / P18-T006.
Branch allocation (not eligibility): FR-DT-003/link-table, FR-DT-003/fetch-from.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/local.py::replace_schema_reference` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-DT-003 | link-table | missing-target | `schema-member` | `member_name:text, reference_value:text, reason:text` |
| FR-DT-003 | fetch-from | missing-link-field; missing-fetch-target-field | `schema-member` | `member_name:text, reference_value:text, reason:text` |

**Required evidence and rederived proof:** member_name, reference_value, source_doctype/target_doctype when required, field when applicable; exact JSON string member. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** candidate:INDEXED.

**Algorithm:** For options choose existing compatible DocType (child flag for table). For fetch_from replace only failing link or target component; resolve local link type/options and downstream target field. Re-encode entire string value with strict JSON encoder; preserve neighboring members. No creation or change of schema type.

**Before:**

```text
"fetch_from": "customer.custmer_name"
```

**After / intended outcome:**

```text
"fetch_from": "customer.customer_name"
```

**Reject / guidance boundary:** unknown target, nonstring/missing options, wrong target kind, duplicate member, link resolves to incompatible downstream field.

**Specific postcondition:** Relationship and fetch path validated under overlay; no schema mutation outside selected member. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: F L68: link-table / missing-target; fetch-from / missing-link-field or missing-fetch-target-field — Exact current JSON string and resolved component; missing/nonstring/wrong-kind no edit; CR10 exact selector alternatives and conditional proof closed individually; runtime and shared eligibility open

<!-- /unit -->


<!-- unit frappe.fix.install-app -->
### `frappe.fix.install-app`
Owner `cross_file.py`; risk `CONFIRMED_COMMAND`; certified manual Fix All: No; acceptance P18-T007 / P18-T008.
Branch allocation (not eligibility): FR-DT-001/python-reference, FR-DT-001/javascript-reference, FR-DT-001/hook-key, FR-DT-001/fixture-doctype.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/cross_file.py::install_app` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `CONFIRMED_COMMAND`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-DT-001 | python-reference; javascript-reference; hook-key; fixture-doctype | app-not-installed | `doctype-reference` | `doctype:text, app:text, site:text, reference_role:text, reason:text` |

**Required evidence and rederived proof:** doctype, app, site, reference_role; verified NOT_INSTALLED lookup and bench identity. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Construct InstallAppIntent from captured verified site/app and membership. Preview exact argv and working directory; P20 dispatch structured argv only after fresh membership/authorization and confirmation. Observe actual process outcome then re-read site membership; never run migrate or install dependency automatically.

**Before:**

```text
site dev.localhost lacks indexed extra_app
```

**After / intended outcome:**

```text
intent argv: [bench, --site, dev.localhost, install-app, extra_app]
```

**Reject / guidance boundary:** unknown membership, app not owned by verified bench, shell metacharacter/path, unavailable guarded argv, already installed.

**Specific postcondition:** Only actual confirmed dispatch; refresh site state after outcome, never claim installation from intent. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: CR19 delta: exact four DT-001 / app-not-installed selectors, doctype-reference, doctype/reference_role/reason/app/site text; verified NOT_INSTALLED membership, no suggestions/choice, explicit structured command preview/confirmation and process/membership refresh per P23-AQ §8. Individual contract reconciled in delta; host capability and integrated verification pending.

<!-- /unit -->


<!-- unit frappe.fix.single-read -->
### `frappe.fix.single-read`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T009 / P18-T010.
Branch allocation (not eligibility): FR-DT-004/single-read-api, FR-DT-004/single-read-js, FR-DT-004/structural-single-read.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-04** `FR-DT-004/single-read-api` current selector `regular-read-on-single`: single-read only if independently proven same result shape, cache behavior, filters, flags, errors and effects; supported reads no finding, therefore no action. No reverse or invented rewrite. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.
- **VCP-04** `FR-DT-004/single-read-js` current selector `regular-read-on-single`: single-read only if independently proven same result shape, cache behavior, filters, flags, errors and effects; supported reads no finding, therefore no action. No reverse or invented rewrite. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.
- **VCP-04** `FR-DT-004/structural-single-read` current selector `regular-read-on-single`: single-read only if independently proven same result shape, cache behavior, filters, flags, errors and effects; supported reads no finding, therefore no action. No reverse or invented rewrite. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.single-read`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::single_read` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-DT-004 | single-read-api; single-read-js; structural-single-read | regular-read-on-single | `call` | `callee:text, reason:text, resolved_callee:text, doctype:text, issingle:boolean, doctype_span:span, name_span:span, field_span:span, pattern:text, projection_kind:text` |

**Required evidence and rederived proof:** callee, resolved_callee, doctype, issingle, doctype_span, name_span, field_span, projection_kind, pattern; version proof. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Only verified scalar get_value overload with explicit None/null name or equal immutable literal name and DocType, no omitted field, extra unsupported args, filters or dynamic equal expressions. Rebind new get_single_value signature (Python/JS independently); remove exact name argument plus delimiter, replace callee through verified binding, retain original DocType/field evaluation and supported controls. No get_all/list conversion.

**Illustrative transformation only — not an eligible offer for a supported v15 Single read:**

Verified v15 `get_value` Single fallback with `None` or equal-name is supported and produces no FR-DT-004 finding. Do not offer this action there. The following syntax illustration applies only to an independently proven incompatible read with a fully certified equivalent replacement.

**Before:**

```text
frappe.db.get_value("System Settings", None, "country")
```

**After / intended outcome:**

```text
frappe.db.get_single_value("System Settings", "country")
```

**Reject / guidance boundary:** regular DocType, list/tuple/map projection, dynamic name evaluation, incompatible return/await behavior.

**Specific postcondition:** Same scalar projection and verified return contract; no surviving DT-004 on call. Apply P17-A full overlay validation and proof requirements in addition.

<!-- /unit -->


<!-- unit frappe.fix.single-write -->
### `frappe.fix.single-write`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T011 / P18-T012.
Branch allocation (not eligibility): FR-DT-006/structural-single-write.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/local.py::single_write` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-DT-006 | structural-single-write | regular-write-on-single | `call` | `callee:text, reason:text, resolved_callee:text, doctype:text, issingle:boolean, doctype_span:span, name_span:span, field_span:span, pattern:text` |

**Required evidence and rederived proof:** callee, resolved_callee, doctype, issingle, doctype_span, name_span, field_span, pattern; version proof. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Restrict to exact scalar field/value set_value overload with explicit None or equal immutable literal name; verify set_single_value supports equivalent flags, update behavior and return use. Drop name argument and replace callee, retaining field and value order. Require reviewed write semantics and no unknown controls.

**Before:**

```text
frappe.db.set_value("System Settings", None, "country", "India")
```

**After / intended outcome:**

```text
frappe.db.set_single_value("System Settings", "country", "India")
```

**Reject / guidance boundary:** mapping overload, unknown flags, return contract mismatch, dynamically repeated name, ordinary DocType.

**Specific postcondition:** Same field/value and verified runtime contract; no DT-006. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: F L70: structural-single-write / regular-write-on-single — Exact scalar value overload, supported flags, reviewed write; mapping rejected; CR10 exact selector alternatives and conditional proof closed individually; runtime and shared eligibility open

<!-- /unit -->


<!-- unit frappe.fix.replace-hook-target -->
### `frappe.fix.replace-hook-target`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T013 / P18-T014.
Branch allocation (not eligibility): FR-HK-001/python-target, FR-HK-007/target-kind.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/local.py::replace_hook_target` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-HK-001 | python-target | invalid-dotted-path; missing-target; target-app-not-installed; noncallable-target | `hook-target` | `hook:text, target:text, reason:text, registration_role:text, key_path:texts` |
| FR-HK-007 | target-kind | wrong-target-kind; unbound-method | `hook-target` | `hook:text, target:text, reason:text, registration_role:text, expected_kind:text, actual_kind:text` |

**Required evidence and rederived proof:** hook, target, registration_role; key_path from the exact current registration (HK-001 emits it; HK-007 may require rederivation); expected_kind/actual_kind for HK-007; exact use span. Missing or ambiguous key_path prevents the edit, not the detector finding. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** candidate:INDEXED.

**Algorithm:** Use P08 ranked symbol index and exact registration role (original/replacement, class/mixin/callable), verify callable invocation/whitelist when role requires it. Replace direct string at one occurrence, no shared origin edit; for key replacement ensure no collision in effective map. Preserve registration shape.

**Before:**

```text
"validate": "my_app.events.valdate"
```

**After / intended outcome:**

```text
"validate": "my_app.events.validate"
```

**Reject / guidance boundary:** candidate unknown, incompatible signature/kind, private endpoint, computed/shared value.

**Specific postcondition:** Resolved target and required kind/invocation, no newly invalid hook or collision. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: H L40: HK-001/python-target: invalid-dotted-path, missing-target, target-app-not-installed, noncallable-target; HK-007/target-kind: wrong-target-kind, unbound-method — Common hook/target/reason, registration_role; key_path required from current exact registration, not manufactured; HK-007 expected_kind and actual_kind from current proof; one direct literal, compatible kind/signature/whitelist and no collision — Pair set agrees; H01/H04 still unresolved; reviewed only; CR11 exact selector and conditional proof closed individually (earlier H01/H03/H04/H08 resolved); actual host/runtime gates and overall certification open

<!-- /unit -->


<!-- unit frappe.fix.replace-hook-key -->
### `frappe.fix.replace-hook-key`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T015 / P18-T016.
Branch allocation (not eligibility): FR-HK-005/event-key, FR-HK-010/unknown-hook, FR-HK-011/scheduler-event.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-13** `FR-HK-010/unknown-hook` current selector `unknown-hook`: replace-hook-key only explicit selection with complete declared consumer, role and collision proof; otherwise guidance. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.replace-hook-key`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::replace_hook_key` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-HK-005 | event-key | unknown-event | `hook-key` | `hook:text, key:text, reason:text` |
| FR-HK-010 | unknown-hook | unknown-hook | `hook-key` | `hook:text, key:text, reason:text` |
| FR-HK-011 | scheduler-event | unknown-scheduler-event | `hook-key` | `hook:text, key:text, reason:text` |

**Required evidence and rederived proof:** hook, key, exact declaration/key use; captured version catalogue. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** candidate:INDEXED.

**Algorithm:** Use available versioned name list restricted to exact hook/event role; replace only direct static key or single top-level assignment identifier with no other references/mutations. Verify no duplicate key or exported name; verify handler invocation and shape against replacement. No cron rewrite.

**Before:**

```text
doc_events = {"Customer": {"valdate": "my_app.events.check"}}
```

**After / intended outcome:**

```text
doc_events = {"Customer": {"validate": "my_app.events.check"}}
```

**Reject / guidance boundary:** unknown version, colliding key, alias reference, unsupported handler invocation.

**Specific postcondition:** New key available and correctly shaped; no added hook diagnostic. Apply P17-A full overlay validation and proof requirements in addition.

<!-- /unit -->


<!-- unit frappe.fix.replace-asset -->
### `frappe.fix.replace-asset`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T017 / P18-T018.
Branch allocation (not eligibility): FR-HK-013/asset-path.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/local.py::replace_asset` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-HK-013 | asset-path | missing-asset; invalid-asset-path | `hook-target` | `hook:text, target:text, reason:text, app:text` |

**Required evidence and rederived proof:** hook,target, app, normalized_asset when known, exact registration occurrence. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** candidate:INDEXED.

**Algorithm:** Choose authorized indexed public asset of appropriate type and owning app via P08 resolution; use verified canonical app-package-relative path for that DOCTYPE_ASSET_MAP. Replace literal only; never use arbitrary path text or create asset.

**Before:**

```text
doctype_js = {"Sales Invoice": "public/js/mian.js"}
```

**After / intended outcome:**

```text
doctype_js = {"Sales Invoice": "public/js/main.js"}
```

**Reject / guidance boundary:** wrong asset type, external URL/unknown root, traversal, alias mutation.

**Specific postcondition:** Asset resolves under same hook path contract. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: C25 authorized normative delta: FR-HK-013/asset-path: missing-asset; invalid-asset-path. hook-target; hook:text, target:text, reason:text, app:text. Full CR11 conditional fields enforced: normalized_asset required for missing-asset, absent for invalid-asset-path; registration_role/key_path paired. INDEXED candidate, no free path. Verified current DOCTYPE_ASSET_MAP registration, exact single writable literal, same owning authorized app-package root, complete captured index and appropriate JS asset. Bound 64 inspected / five offered, only actual same-app entries; never invoke search fallback over other apps, filesystem probing or URL synthesis. Candidate decoded value app-package-relative (public/js/main.js), not /assets/ URL. Invalid-path selector alone does not authorize an edit: reject external URL, traversal, absolute/drive/UNC escape, denied/unknown root or shared origin; safe correctable malformed local literal only when all other proof holds. Recheck selected candidate existence/type/path, exact current occurrence and dependency revision; preserve key/collection and unrelated registrations. Target HK-013 removed by valid own-package resolution; no new DT/hook/syntax finding, no asset creation. Individual specific contract reconciled in delta; runtime and full integration pending.

**Additional eligibility and transformation requirements**

###### C25 — `frappe.fix.replace-asset`

Exact selectors: FR-HK-013/asset-path: missing-asset; invalid-asset-path.

hook-target; hook:text, target:text, reason:text, app:text. Full CR11 conditional fields enforced: normalized_asset required for missing-asset, absent for invalid-asset-path; registration_role/key_path paired. INDEXED candidate, no free path. Verified current DOCTYPE_ASSET_MAP registration, exact single writable literal, same owning authorized app-package root, complete captured index and appropriate JS asset. Bound 64 inspected / five offered, only actual same-app entries; never invoke search fallback over other apps, filesystem probing or URL synthesis. Candidate decoded value app-package-relative (public/js/main.js), not /assets/ URL. Invalid-path selector alone does not authorize an edit: reject external URL, traversal, absolute/drive/UNC escape, denied/unknown root or shared origin; safe correctable malformed local literal only when all other proof holds. Recheck selected candidate existence/type/path, exact current occurrence and dependency revision; preserve key/collection and unrelated registrations. Target HK-013 removed by valid own-package resolution; no new DT/hook/syntax finding, no asset creation.

Existing acceptance: P18-T017/018.

###### C25 — `frappe.fix.replace-asset`

Exact selectors: FR-HK-013/asset-path: missing-asset; invalid-asset-path.

Existing acceptance: P18-T017/018.

<!-- /unit -->


<!-- unit frappe.fix.replace-compatible-api -->
### `frappe.fix.replace-compatible-api`
Owner `local.py`; risk `SAFE_LOCAL`; certified manual Fix All: Yes, certified variant; acceptance P18-T019 / P18-T020.
Branch allocation (not eligibility): FR-API-001/python-api, FR-API-001/javascript-api, FR-API-002/python-api, FR-API-002/javascript-api.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-17** `FR-API-001/python-api` current selector `unavailable-version`: replace-compatible-api/hook certified equivalent only; never infer from migration prose. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.
- **VCP-17** `FR-API-001/javascript-api` current selector `unavailable-version`: replace-compatible-api/hook certified equivalent only; never infer from migration prose. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.
- **VCP-18** `FR-API-002/python-api` current selector `deprecated-api`: replace-compatible-api requires actual equivalence; uploadfile/upload_file not certified by text. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.
- **VCP-18** `FR-API-002/javascript-api` current selector `deprecated-api`: replace-compatible-api requires actual equivalence; uploadfile/upload_file not certified by text. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.replace-compatible-api`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::replace_compatible_api` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `SAFE_LOCAL`. Fix All: explicit equivalent single-file variant only.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-API-001 | python-api; javascript-api | unavailable-version | `api-use` | `callee:text, reason:text, resolved_callee:text, replacement:text` |
| FR-API-002 | python-api; javascript-api | deprecated-api | `api-use` | `callee:text, reason:text, resolved_callee:text, replacement:text` |

**Required evidence and rederived proof:** callee,resolved_callee,version (or captured version for deprecated),replacement; exact call callee token. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Only exact registry replacement with independently verified equivalent signatures, effects, result/exception/coercion behavior and version. Rebind complete call, require same receiver and argument roles. Replace only terminal member when same proven namespace and alias identity; no new import or source-wide rename in safe variant. If no proof, guidance.

**Before:**

```text
verified_api.old(value)
```

**After / intended outcome:**

```text
verified_api.new(value)
```

**Reject / guidance boundary:** replacement string alone, receiver/import changes, differing return/defaults, unavailable replacement.

**Specific postcondition:** Same invocation semantics and no availability/deprecation finding at target. Apply P17-A full overlay validation and proof requirements in addition.

<!-- /unit -->


<!-- unit frappe.fix.replace-compatible-hook -->
### `frappe.fix.replace-compatible-hook`
Owner `local.py`; risk `SAFE_LOCAL`; certified manual Fix All: Yes, certified variant; acceptance P18-T021 / P18-T022.
Branch allocation (not eligibility): FR-HK-012/deprecated-hook, FR-API-001/hook-event.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-14** `FR-HK-012/deprecated-hook` current selector `deprecated-hook; deprecated-event`: replace-compatible-hook and Fix All require exact declared replacement and certified equivalent same-domain role, otherwise withheld. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.
- **VCP-17** `FR-API-001/hook-event` current selector `unavailable-version`: replace-compatible-api/hook certified equivalent only; never infer from migration prose. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.replace-compatible-hook`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::replace_compatible_hook` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `SAFE_LOCAL`. Fix All: explicit equivalent single-file variant only.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-HK-012 | deprecated-hook | deprecated-hook; deprecated-event | `hook-key` | `hook:text, key:text, reason:text, replacement:text` |
| FR-API-001 | hook-event | unavailable-version | `api-use` | `callee:text, reason:text, resolved_callee:text, version:text, replacement:text` |

**Required evidence and rederived proof:** hook,key,replacement for HK-012; callee,resolved_callee,version,replacement for API-001; exact declaration/key. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Registry compatibility certificate must establish identical registration and invocation semantics. Rename only proven direct single key/assignment with no collisions, references or opaque mutations; no imports or role changes. Safe local only for this equivalence variant. No extend/override conversion.

**Before:**

```text
verified deprecated event key old_event
```

**After / intended outcome:**

```text
verified equivalent event key new_event
```

**Reject / guidance boundary:** mixin versus replacement, changed signature, unknown version, duplicate keys.

**Specific postcondition:** Equivalent available hook registration; no new hook problems. Apply P17-A full overlay validation and proof requirements in addition.

<!-- /unit -->


<!-- unit frappe.fix.rename-keyword -->
### `frappe.fix.rename-keyword`
Owner `local.py`; risk `SAFE_LOCAL`; certified manual Fix All: Yes, certified variant; acceptance P18-T023 / P18-T024.
Branch allocation (not eligibility): FR-API-003/python-keyword.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-19** `FR-API-003/python-keyword` current selector `deprecated-keyword`: rename-keyword and Fix All exclude job_name→job_id absent independent equivalence; retain certified other pairs. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.rename-keyword`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::rename_keyword` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `SAFE_LOCAL`. Fix All: explicit equivalent single-file variant only.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-API-003 | python-keyword | deprecated-keyword | `argument` | `role:text, reason:text, callee:text, replacement:text` |

**Required evidence and rederived proof:** callee,role,replacement; exact keyword name/value spans and verified API signature. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Validate replacement in selected registry version and equivalent binding including defaults. Replace keyword name token only, retain value and delimiters. Reject ** expansion not proven collision-free, duplicate replacement, computed keys and invalid source.

**Before:**

```text
frappe.get_all("ToDo", limit_start=10)
```

**After / intended outcome:**

```text
frappe.get_all("ToDo", offset=10)
```

**Reject / guidance boundary:** v15 or uncertain version, offset already present, unproven equivalence.

**Specific postcondition:** Same argument binding; deprecated keyword gone. Apply P17-A full overlay validation and proof requirements in addition.

<!-- /unit -->


<!-- unit frappe.fix.replace-call-target -->
### `frappe.fix.replace-call-target`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T025 / P18-T026.
Branch allocation (not eligibility): FR-API-004/enqueue-target, FR-API-005/endpoint-target, FR-API-006/callable-target.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/local.py::replace_call_target` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-API-004 | enqueue-target | invalid-path; missing-target; target-app-not-installed; noncallable-target | `call-target` | `target:text, caller_role:text, reason:text` |
| FR-API-005 | endpoint-target | invalid-path; missing-target; target-app-not-installed; noncallable-target | `call-target` | `target:text, caller_role:text, reason:text, call_span:span, invocation_shape:text` |
| FR-API-006 | callable-target | invalid-path; missing-target; target-app-not-installed; noncallable-target | `call-target` | `target:text, caller_role:text, reason:text` |

**Required evidence and rederived proof:** target,caller_role; call_span,invocation_shape for JS; resolved receiver/target kind and exact literal. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** candidate:INDEXED.

**Algorithm:** Choose authorized indexed callable with expected kind, current installed site, and forwarding shape; preserve short controller vs dotted dispatch. Validate whitelist only where required and bind existing payload to new signature. Replace only target literal, not shared assignment. No stub or implicit installation.

**Before:**

```text
frappe.enqueue("my_app.jobs.proces", order_id="A")
```

**After / intended outcome:**

```text
frappe.enqueue("my_app.jobs.process", order_id="A")
```

**Reject / guidance boundary:** private required endpoint, wrong kind, missing required payload, unknown effective controller.

**Specific postcondition:** Target usable and signature valid for actual invocation; no new API errors. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: J L42: API-004 enqueue-target; API-005 endpoint-target; API-006 callable-target: invalid-path, missing-target, target-app-not-installed, noncallable-target — No callable-whitelist/endpoint-whitelist branch; selected indexed candidate must satisfy actual caller role, authorization and forwarding. Assigned or controller-short expression proof stricter than detection.; CR12 exact selector alternatives and conditional proof closed individually; runtime and shared eligibility open

<!-- /unit -->


<!-- unit frappe.fix.supply-required-arguments -->
### `frappe.fix.supply-required-arguments`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T027 / P18-T028.
Branch allocation (not eligibility): FR-API-007/python-call, FR-API-007/javascript-call.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-20** `FR-API-007/python-call` current selector `missing-required-arguments`: supply-required-arguments explicit typed choice only when forwarded to actual required parameter; never insert stripped controls or positional-only keywords. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.
- **VCP-20** `FR-API-007/javascript-call` current selector `missing-required-arguments`: supply-required-arguments explicit typed choice only when forwarded to actual required parameter; never insert stripped controls or positional-only keywords. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.supply-required-arguments`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::supply_required_arguments` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-API-007 | python-call; javascript-call | missing-required-arguments | `call` | `callee:text, reason:text, target:text, missing_parameters:texts, framework_controls:texts` |

**Required evidence and rederived proof:** callee,target,missing_parameters,framework_controls; binding_mode and payload_span if applicable; complete signature proof. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** values:STRUCTURED MissingValues.

**Algorithm:** Use exact binder and verified forwarding contract. Require one typed literal value for each missing named parameter, reject control-name collision, positional-only not expressible by verified payload, duplicate/unpack ambiguity. Insert into explicit Python kwargs or literal mapping/JS object payload at parser-defined boundary, create payload only if verified omitted-overload semantics. Never alter framework controls.

**Before:**

```text
frappe.enqueue("my_app.jobs.process")
```

**After / intended outcome:**

```text
frappe.enqueue("my_app.jobs.process", order_id="A")
```

**Reject / guidance boundary:** args map forwarding unknown, missing/extra values, unrepresentable required slot, arbitrary expressions.

**Specific postcondition:** All missing required parameters bound; existing argument bindings unchanged. Apply P17-A full overlay validation and proof requirements in addition.

<!-- /unit -->


<!-- unit frappe.fix.remove-manual-commit -->
### `frappe.fix.remove-manual-commit`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T029 / P18-T030.
Branch allocation (not eligibility): FR-TX-001/controller-commit, FR-TX-001/event-handler-commit, FR-TX-001/general-commit.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-21** `FR-TX-001/controller-commit` current selector `controller-commit`: remove-manual-commit requires control-flow, ownership, suite validity and effect equivalence review; no universal removal. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.
- **VCP-21** `FR-TX-001/event-handler-commit` current selector `event-handler-commit`: remove-manual-commit requires control-flow, ownership, suite validity and effect equivalence review; no universal removal. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.
- **VCP-21** `FR-TX-001/general-commit` current selector `general-commit`: remove-manual-commit requires control-flow, ownership, suite validity and effect equivalence review; no universal removal. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.remove-manual-commit`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::remove_manual_commit` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-TX-001 | controller-commit | controller-commit | `call` | `callee:text, reason:text, resolved_callee:text` |
| FR-TX-001 | event-handler-commit | event-handler-commit | `call` | `callee:text, reason:text, resolved_callee:text` |
| FR-TX-001 | general-commit | general-commit | `call` | `callee:text, reason:text, resolved_callee:text` |

**Required evidence and rederived proof:** callee,resolved_callee; function when known; exact standalone statement. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Only standalone zero-arg call with verified transaction ownership and reviewed intent. Remove whole statement including its own line terminator if isolated; preserve comments, refuse sole suite statement or inline semicolon/control context. Verify no required transaction boundary is removed under pinned semantics.

**Before:**

```text
self.update_values()
frappe.db.commit()
```

**After / intended outcome:**

```text
self.update_values()
```

**Reject / guidance boundary:** sole suite, expression value used, inline statement, required commit or unknown transaction ownership.

**Specific postcondition:** Target commit absent; valid suite, explicit transaction proof and confirmation. Apply P17-A full overlay validation and proof requirements in addition.

**Additional eligibility and transformation requirements**

###### `frappe.fix.remove-manual-commit`

Exact selectors: TX-001/controller-commit=controller-commit; event-handler-commit=event-handler-commit; general-commit=general-commit.

call; minimum callee:text,reason:text,resolved_callee:text; native function required by producer, general optional. Recheck exact complete zero-argument standalone statement, owning transaction semantics and no sole-suite/inline/comment loss. Require reviewed intent and proof no needed boundary removed. Same-subject suppressed evidence never substitutes. Postcondition addressed commit gone, valid suite and transaction proof.

<!-- /unit -->


<!-- unit frappe.fix.enqueue-after-commit -->
### `frappe.fix.enqueue-after-commit`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T031 / P18-T032.
Branch allocation (not eligibility): FR-TX-003/enqueue-timing.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-22** `FR-TX-003/enqueue-timing` current selector `enqueue-without-explicit-timing`: enqueue-after-commit only proved relevant pending writes, dependent async consumer and intended timing, no explicit false or unknown kwargs; otherwise guidance. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.enqueue-after-commit`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::enqueue_after_commit` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-TX-003 | enqueue-timing | enqueue-without-explicit-timing | `call` | `callee:text, reason:text, binding_state:text, function:text, timing_keywords:texts` |

**Required evidence and rederived proof:** callee,binding_state,function,timing_keywords; exact invocation and verified enqueue signature. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Only resolved canonical enqueue with omitted timing controls and no conflicting kwargs or synchronous intent. Insert keyword enqueue_after_commit=True into argument list at parser boundary, preserving evaluation order and delimiters. Require reviewed lifecycle semantics and caller behavior; do not change explicit False (excluded by rule).

**Before:**

```text
frappe.enqueue("my_app.jobs.update")
```

**After / intended outcome:**

```text
frappe.enqueue("my_app.jobs.update", enqueue_after_commit=True)
```

**Reject / guidance boundary:** structural-unbound identity, explicit control, unknown **kwargs, incompatible caller/transaction.

**Specific postcondition:** Verified deferred invocation; target timing finding gone. Admission also requires proven relevant pending writes, dependent async consumer and intended timing; no explicit false or unknown kwargs (VCP-22). Apply P17-A full overlay validation and proof requirements in addition.

**Additional eligibility and transformation requirements**

###### `frappe.fix.enqueue-after-commit`

Exact selector: FR-TX-003/enqueue-timing=enqueue-without-explicit-timing.

call; minimum callee:text, reason:text, binding_state:text, function:text, timing_keywords:texts. binding_state=resolved and actual current owned invocation; verified version/signature/forwarding supports enqueue_after_commit, no explicit control conflict or unknown unpack; developer confirms scheduling. Preserve other argument order/evaluation. Postcondition verified intended deferred scheduling contract and addressed timing finding gone; independent SEC-015/API/TX-004 not claimed removed.

<!-- /unit -->


<!-- unit frappe.fix.scaffold-patch -->
### `frappe.fix.scaffold-patch`
Owner `cross_file.py`; risk `RESOURCE_EDIT`; certified manual Fix All: No; acceptance P18-T033 / P18-T034.
Branch allocation (not eligibility): FR-PT-001/target-module.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/cross_file.py::scaffold_patch` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `RESOURCE_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-PT-001 | target-module | missing-module | `patch-entry` | `entry:text, reason:text, module:text` |

**Required evidence and rederived proof:** module identity and entry span from patch-entry evidence; authorized app package and proven module absence. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Resolve unique app-owned package path via index, legal identifiers and existing parent packages. No new parent directories by default. Create only exact absent .py path with UTF-8 stub; preserve registration text and execution key. Preview explicit incomplete migration stub; no bench migrate. Exclusive create guard mandatory.

**Before:**

```text
my_app.patches.fix_balance (module absent)
```

**After / intended outcome:**

```text
new my_app/patches/fix_balance.py:
def execute():
    """TODO: implement migration."""
    pass

```

**Reject / guidance boundary:** module noncallable, existing file, missing parent package, unauthorized/core root, symlink/unsaved conflict.

**Specific postcondition:** ResourceAbsentThenCreated; execute callable present; original registration identity preserved. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: F L71: target-module / missing-module — Exclusive absent file with existing authorized package and no execution; host gate open; CR10 exact selector alternatives and conditional proof closed individually; runtime and shared eligibility open

<!-- /unit -->


<!-- unit frappe.fix.register-patch -->
### `frappe.fix.register-patch`
Owner `cross_file.py`; risk `REVIEWED_EDIT / RESOURCE_EDIT`; certified manual Fix All: No; acceptance P18-T035 / P18-T036.
Branch allocation (not eligibility): FR-PT-003/unregistered-module.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-24** `FR-PT-003/unregistered-module` current selector `unregistered-patch`: register-patch only verified intended patch selected by developer with explicit phase and identity/parent guards. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.register-patch`

Provider: `python/frappe_engine/diagnostics/fixes/cross_file.py::register_patch` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT` for existing registration; RESOURCE_EDIT when creating. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-PT-003 | unregistered-module | unregistered-patch | `source` | `source_role:text, reason:text, app:text, module:text` |

**Required evidence and rederived proof:** app,module,source_role, patch_location if known; captured PatchLookup and execute proof. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** phase:ENUM(pre,post); allow_plain_conversion:BOOLEAN required only conversion variant.

**Algorithm:** Use P11 plan_patch_insertion. Explicit phase, no inferred default. For found sectioned document insert at chosen body end before trailing blanks. Plain pre append; plain post requires explicit reviewed conversion preserving all existing entries as pre and keys unchanged. Empty/missing build both headers; missing uses RESOURCE_EDIT variant with exclusive creation. Preserve CRLF/EOF and suffix. No writes to Python patch source.

**Before:**

```text
[pre_model_sync]
[post_model_sync]

```

**After / intended outcome:**

```text
[pre_model_sync]
[post_model_sync]
my_app.patches.fix_balance

```

**Reject / guidance boundary:** unknown/invalid patch file, duplicate registration, phase not selected, changed old execution key.

**Specific postcondition:** RegistrationIdentityPreserved for old entries; selected module exactly once in chosen phase; target reverse warning gone. Apply P17-A full overlay validation and proof requirements in addition.

Variants `existing`, `create`, `plain-convert`: exact captured document state selects variant; `allow_plain_conversion=true` only for plain post choice. Otherwise no such field. Create only for proven missing file and existing authorized parent. No implicit upgrade from existing edit to resource creation on race.

<!-- /unit -->


<!-- unit frappe.fix.correct-patch-section -->
### `frappe.fix.correct-patch-section`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T037 / P18-T038.
Branch allocation (not eligibility): FR-PT-004/section-entry.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/local.py::correct_patch_section` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-PT-004 | section-entry | unknown-section; malformed-section; missing-section | `patch-entry` | `entry:text, reason:text` |

**Required evidence and rederived proof:** patch-entry reason, actual offending header span or EOF; captured full PatchDocument. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** phase:ENUM(pre,post) for rename; none for missing-header variant.

**Algorithm:** For unknown/malformed header only when a single unambiguous complete body and developer selects legal unused phase; replace header token with exact [pre_model_sync] or [post_model_sync], preserve entries. Missing required section: add empty header only at valid boundary; no change of any existing entry phase. Reject duplicate/mixed/invalid payload problems; guidance only. Confirm phase impact.

**Before:**

```text
[post_model_syn]
my_app.patches.fix_balance
```

**After / intended outcome:**

```text
[post_model_sync]
my_app.patches.fix_balance
```

**Reject / guidance boundary:** duplicate section, ambiguous body, invalid module/payload, changed execution key.

**Specific postcondition:** Valid grammar and selected phase; existing execution keys unchanged. Apply P17-A full overlay validation and proof requirements in addition.

Variants `rename-header` (phase required) and `insert-missing-header` (no choices, derived missing empty header only). Recovery allowed only for complete structural patch grammar issue with exact spans and valid candidate; mandatory Python/JS/JSON recovered proof never enables executable action. If existing P17 proof gate cannot establish exact relevant closure, guidance only.
Current selector and guard: F L73: section-entry / unknown-section, malformed-section, missing-section — Exact header or EOF and unambiguous phase/body, no recovered-proof shortcut; missing entry serialization open; CR10 exact selector alternatives and conditional proof closed individually; runtime and shared eligibility open

<!-- /unit -->


<!-- unit frappe.fix.add-fixture-filter -->
### `frappe.fix.add-fixture-filter`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T039 / P18-T040.
Branch allocation (not eligibility): FR-FX-001/unfiltered-export.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-25** `FR-FX-001/unfiltered-export` current selector `unfiltered-fixture-export`: Explicit typed filter choice only; no invented values. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.add-fixture-filter`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::add_fixture_filter` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-FX-001 | unfiltered-export | unfiltered-fixture-export | `hook-target` | `hook:text, target:text, reason:text` |

**Required evidence and rederived proof:** hook,target; filters_state,or_filters_state,registration_kind when known; exact registration shape and schema. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** filter:STRUCTURED FixturePredicate.

**Algorithm:** Choose verified field and supported operator, typed literal operand supplied by developer. String entry becomes dict with dt and filters; existing dict insert filters or replace proven empty direct collection; preserve doctype/dt precedence and other options, no alias edit. Validate supported operator/operand shape, no empty placeholder or export.

**Before:**

```text
fixtures = ["Custom Field"]
```

**After / intended outcome:**

```text
fixtures = [{"dt": "Custom Field", "filters": [["module", "=", "My App"]]}]
```

**Reject / guidance boundary:** unknown filter state, dynamic/shared value, invalid schema/operator, opaque ** expansion.

**Specific postcondition:** Valid nonempty predicate, same fixture target; no new field/fixture finding. Apply P17-A full overlay validation and proof requirements in addition.

<!-- /unit -->


<!-- unit frappe.fix.use-includes -->
### `frappe.fix.use-includes`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T041 / P18-T042.
Branch allocation (not eligibility): FR-QL-002/in-list.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/local.py::use_includes` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-QL-002 | in-list | legacy-in-list-helper | `call` | `callee:text, resolved_callee:text, reason:text, arguments:spans, list_span:span, item_span:span` |

**Required evidence and rederived proof:** callee,resolved_callee,arguments,list_span,item_span. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Verify actual helper semantics equal Array.includes on proven ordinary array and supported runtime; two direct arguments, no spreads/optional call. Parenthesize receiver as necessary, keep evaluation once and order, ensure method lookup cannot introduce observable effects; preserve comments or reject.

**Before:**

```text
in_list([1, 2], 2)
```

**After / intended outcome:**

```text
[1, 2].includes(2)
```

**Reject / guidance boundary:** unknown collection, custom includes, effects/property lookup, unsupported helper comparison semantics.

**Specific postcondition:** Verified equivalent result and evaluation; no legacy helper finding. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: F L75: in-list / legacy-in-list-helper — Exact ordered two args; intrinsic/helper equivalence, ordinary receiver, pure item, precedence; no Fix All

<!-- /unit -->


<!-- unit frappe.fix.unwrap-get-doc-dict -->
### `frappe.fix.unwrap-get-doc-dict`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T043 / P18-T044.
Branch allocation (not eligibility): FR-QL-003/get-doc-dict.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-27** `FR-QL-003/get-doc-dict` current selector `redundant-dict-wrapper`: unwrap-get-doc-dict only verified identical keyword/evaluation/control semantics. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.unwrap-get-doc-dict`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::unwrap_get_doc_dict` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-QL-003 | get-doc-dict | redundant-dict-wrapper | `call` | `callee:text, resolved_callee:text, reason:text, arguments:spans, constructor_span:span, keyword_spans:spans, has_unpack:boolean` |

**Required evidence and rederived proof:** callee,resolved_callee,arguments,constructor_span,keyword_spans,has_unpack. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Proven builtin dict with explicit keyword-only construction and no unpack. Verify get_doc keyword overload accepts same document fields and no framework control conflict. Replace inner constructor span with original keyword sequence (not reconstruct values); preserve whitespace and comments or refuse.

**Before:**

```text
frappe.get_doc(dict(doctype="ToDo", description="Task"))
```

**After / intended outcome:**

```text
frappe.get_doc(doctype="ToDo", description="Task")
```

**Reject / guidance boundary:** for_update/control keyword, **data, unknown overload, shadowed dict.

**Specific postcondition:** Same document construction semantics; no new DT/API finding. Apply P17-A full overlay validation and proof requirements in addition.

<!-- /unit -->


<!-- unit frappe.fix.remove-debug-argument -->
### `frappe.fix.remove-debug-argument`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T045 / P18-T046.
Branch allocation (not eligibility): FR-QL-006/debug-argument.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-30** `FR-QL-006/debug-argument` current selector `debug-enabled`: remove-debug-argument only explicit intent, equivalent default and safe edit; no auto. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.remove-debug-argument`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::remove_debug_argument` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-QL-006 | debug-argument | debug-enabled | `argument` | `role:text, reason:text, literal_kind:text, argument_span:span` |

**Required evidence and rederived proof:** role,literal_kind,argument_span; verified callee and keyword. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Require actual explicit debug keyword with bool/int literal and verified optional default disabling debugging. Remove whole keyword and exactly one separator; no source substring matching. Preserve other arguments and comments. Explicit review that debugging behavior changes.

**Before:**

```text
frappe.get_all("ToDo", debug=True)
```

**After / intended outcome:**

```text
frappe.get_all("ToDo")
```

**Reject / guidance boundary:** unknown receiver, required debug parameter, comments lost, ambiguous unpack.

**Specific postcondition:** Same other argument roles; debug omitted and disabled by verified default. Apply P17-A full overlay validation and proof requirements in addition.

**Additional eligibility and transformation requirements**

###### `frappe.fix.remove-debug-argument`

Exact selector: FR-QL-006/debug-argument=debug-enabled.

argument; minimum role:text, reason:text, literal_kind:text, argument_span:span. Exact current explicit debug keyword and verified bound optional parameter with disabled default; no unknown competing expansion; remove argument plus correct delimiter preserving other evaluation/comments. Unknown arbitrary call guidance. Postcondition same remaining argument roles, verified disabled default, target gone.

<!-- /unit -->


<!-- unit frappe.fix.replace-cache-method -->
### `frappe.fix.replace-cache-method`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T047 / P18-T048.
Branch allocation (not eligibility): FR-CR-002/raw-cache.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-06** `FR-CR-002/raw-cache` current selector `raw-cache-get; raw-cache-set`: replace-cache-method retains reviewed risk; require same key prefix, encoding/serialization, expiry, return, atomic operation and alias/effect proof; NX/counter or unknown => withheld. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.replace-cache-method`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::replace_cache_method` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-CR-002 | raw-cache | raw-cache-get; raw-cache-set | `call` | `callee:text, reason:text, cache_form:text` |

**Required evidence and rederived proof:** callee,cache_form; proven cache receiver origin. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Map get to get_value and set to set_value only for compatible exact call shape; verify key scoping, serialization, expiry/defaults and result contract. Replace terminal method token only; no assumed equivalence for raw Redis flags or return use.

**Before:**

```text
frappe.cache.get(key)
```

**After / intended outcome:**

```text
frappe.cache.get_value(key)
```

**Reject / guidance boundary:** unknown cache origin, differing expiry or serialization, return use incompatible.

**Specific postcondition:** Verified site-aware semantics for selected use; no raw-cache finding. Apply P17-A full overlay validation and proof requirements in addition.

**Additional eligibility and transformation requirements**

###### `frappe.fix.replace-cache-method`

Exact selector: FR-CR-002/raw-cache=raw-cache-get, raw-cache-set.

call; minimum callee:text, reason:text, cache_form:text. Reprove actual receiver and terminal token. get->get_value only for raw-cache-get; set->set_value only for raw-cache-set. Verify runtime key scoping, expiry, defaults, serialization and return/argument semantics, no incompatible raw Redis flags or return use; explicitly preview namespace behavior change. Postcondition selected use site-aware, raw-cache finding gone. No flush provider.

<!-- /unit -->


<!-- unit frappe.fix.remove-duplicate-key -->
### `frappe.fix.remove-duplicate-key`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T049 / P18-T050.
Branch allocation (not eligibility): FR-CR-004/duplicate-key.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/local.py::remove_duplicate_key` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-CR-004 | duplicate-key | equal-literal-key | `dictionary-key` | `key:text, reason:text, container_kind:text, key_kind:text` |

**Required evidence and rederived proof:** key,container_kind,key_kind are detector fields; previous_keys and previous_values are optional evidence and must be present or rederived from exact current related entry facts. The redacted key display is never equality proof. Only equal-literal-key may enter this executable provider; structural-repeat retains review-finding guidance and no executable offer. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** earlier:INDEXED.

**Algorithm:** Choose earlier occurrence in same exact container with proven equal immutable key. Only remove earlier entry when key/value evaluation pure and no insertion-order, key identity/type or observable effects change (e.g. adjacent identical string key entries, no intervening distinct keys). Remove one complete entry plus delimiter; preserve later value. If multiple duplicates and target remains, decline unless single reviewed plan removes all necessary proven earlier entries; choice represents bounded exact group.

**Before:**

```text
{"a": 1, "a": 2}
```

**After / intended outcome:**

```text
{"a": 2}
```

**Reject / guidance boundary:** side-effecting earlier value, 1 versus True key identity, intervening keys with observable order, spread.

**Specific postcondition:** Last value and observed key/order semantics preserved; selected duplicate group gone. Apply P17-A full overlay validation and proof requirements in addition.

Initial executable choice represents one earlier entry or exact complete group; if earlier removal would expose a different duplicate warning, reject combined candidate.
Current selector and guard: CR-004/duplicate-key=equal-literal-key. Exact producer schema compatibility and current-source proof in CR14; individual provider closed; runtime and shared eligibility open

**Additional eligibility and transformation requirements**

###### `frappe.fix.remove-duplicate-key`

Exact selector: FR-CR-004/duplicate-key=equal-literal-key.

dictionary-key; minimum key:text, reason:text, container_kind:text, key_kind:text. Earlier INDEXED choice from current exact same-container entries; rederive paired previous keys/values even when optional absent; redacted key not proof. Prove builtin equality and same actual surviving key identity/type and insertion order, pure earlier key/value evaluation, valid supported constructor semantics, no unknown spread/comments loss. Reject structural-repeat, 1 vs True identity change, intervening distinct key order change; remove all necessary earlier proven entries or withhold. Postcondition selected duplicate group gone with last value/key/order semantics retained.

<!-- /unit -->


<!-- unit frappe.fix.use-local-proxy -->
### `frappe.fix.use-local-proxy`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T051 / P18-T052.
Branch allocation (not eligibility): FR-CR-006/proxy-assignment.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/local.py::use_local_proxy` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-CR-006 | proxy-assignment | overwrite-local-proxy | `assignment` | `target:text, operation:text, reason:text, attribute:text, target_span:span, resolved_base:text` |

**Required evidence and rederived proof:** target,operation,attribute,target_span,resolved_base. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Only verified direct assignment target to registered Frappe local proxy where framework supports local.<attr> assignment. Replace exact target with proven lexical Frappe root plus .local.<attr>; preserve RHS and evaluation once; no augmented/multiple-target rewrite without proof. Review state lifetime.

**Before:**

```text
frappe.flags = flags
```

**After / intended outcome:**

```text
frappe.local.flags = flags
```

**Reject / guidance boundary:** shadowed frappe, unverified proxy mapping, complex target assignment.

**Specific postcondition:** Actual local target and preserved RHS; no proxy overwrite finding. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: CR-006/proxy-assignment=overwrite-local-proxy. Exact producer schema compatibility and current-source proof in CR14; individual provider closed; runtime and shared eligibility open

**Additional eligibility and transformation requirements**

###### `frappe.fix.use-local-proxy`

Exact selector: FR-CR-006/proxy-assignment=overwrite-local-proxy.

assignment; minimum target:text, operation:text, reason:text, attribute:text, target_span:span, resolved_base:text. Exact current direct attribute target and proven root binding; independently verify corresponding actual local proxy mapping and assignment semantics, preserve RHS once, reject unsupported multi-target/complex effects, developer confirms state lifetime. Postcondition supported local assignment, target finding gone; do not promise removal of independent CR-010.

<!-- /unit -->


<!-- unit frappe.fix.keyword-orderby -->
### `frappe.fix.keyword-orderby`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T053 / P18-T054.
Branch allocation (not eligibility): FR-CR-007/orderby-order.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-31** `FR-CR-007/orderby-order` current selector `positional-order`: keyword-orderby withheld until exact dependency and effect proof. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.keyword-orderby`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::keyword_orderby` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-CR-007 | orderby-order | positional-order | `argument` | `role:text, reason:text, order_kind:text, receiver_state:text, argument_span:span, callee:text` |

**Required evidence and rederived proof:** role,order_kind,receiver_state,argument_span,callee. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Require verified QB receiver and last positional Order enum or literal accepted by exact version. Insert order= before argument expression, preserve preceding fields and evaluation; reject existing order keyword, unknown unpack, invalid string/enum.

**Before:**

```text
query.orderby("creation", Order.desc)
```

**After / intended outcome:**

```text
query.orderby("creation", order=Order.desc)
```

**Reject / guidance boundary:** unbound structural receiver, duplicate order, unsupported enum.

**Specific postcondition:** Verified binder maps same field list and order; no positional-order finding. Apply P17-A full overlay validation and proof requirements in addition.

**Additional eligibility and transformation requirements**

###### `frappe.fix.keyword-orderby`

Exact selector: FR-CR-007/orderby-order=positional-order.

argument; minimum role:text, reason:text, order_kind:text, receiver_state:text, argument_span:span, callee:text. receiver_state=verified-qb, independent proof of exact enum or string meaning and supported signature; final positional token with earlier fields, no existing order/opaque unpack. Insert order= without changing expression or order of evaluation. Reject structural receiver/unbound Order or unsupported value. Postcondition verified same field list and intended bound order, target gone.

<!-- /unit -->


<!-- unit frappe.fix.replace-cur-frm -->
### `frappe.fix.replace-cur-frm`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T055 / P18-T056.
Branch allocation (not eligibility): FR-CR-008/global-cur-frm.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-32** `FR-CR-008/global-cur-frm` current selector `global-cur-frm`: replace-cur-frm only unique verified equivalent form binding, no writes or async ambiguity; preserve shorthand key. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.replace-cur-frm`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::replace_cur_frm` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-CR-008 | global-cur-frm | global-cur-frm | `reference` | `name:text, reason:text` |

**Required evidence and rederived proof:** name and reason are detector minimum. Exact current global binding, replacement binding, identifier span and verified form registration must be present or rederived from the same surviving occurrence before planning; missing proof withholds the edit, not the diagnostic. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none; exactly one eligible current lexical form binding required; zero or multiple withhold executable action.

**Algorithm:** Proven global read and current exact form callback binding; prove exactly one visible stable parameter/alias by declaration identity, no shadow or reassignment. Multiple distinct eligible bindings reject ambiguous-target. Replace identifier with actual spelling; for shorthand object use cur_frm: form to preserve property name. Reject writes or unknown global-vs-current identity; reviewed migration not equivalence claim.

**Before:**

```text
frappe.ui.form.on("Sales Invoice", {refresh(form) { cur_frm.refresh(); }});
```

**After / intended outcome:**

```text
frappe.ui.form.on("Sales Invoice", {refresh(form) { form.refresh(); }});
```

**Reject / guidance boundary:** no proven form binding, write to global, stale binding, parent/child mismatch.

**Specific postcondition:** No global reference at occurrence; valid lexical form receiver, property key unchanged. Apply P17-A full overlay validation and proof requirements in addition.

Variants `unique-binding` (no choices) and `selected-binding` (indexed candidate), never auto-select from multiple.

**Additional eligibility and transformation requirements**

###### C26 — `frappe.fix.replace-cur-frm`

Exact selectors: FR-CR-008/global-cur-frm: global-cur-frm.

reference; name:text, reason:text. Choice schema NONE; remove conditional INDEXED branch. Require exactly one independently proven accessible lexical binding for the same intended current Frappe form at this use, identified by declaration identity, not name or arbitrary ordering. Count distinct eligible bindings including distinct aliases; dedup duplicate facts of same declaration only. Zero => unknown-proof or no-safe-transform if conclusively unsuitable; multiple => ambiguous-target, guidance only. Require actual global read and exact identifier span; optional replacement_binding/replacement_span/form_registration evidence rederived or verified from same surviving record. Reject writes, shadow/reassignment/TDZ, ambiguous parent/child, uncertain async lifetime/current document, unrelated receiver; only approved reviewed key-preserving shorthand rewrite `cur_frm: form` when unique binding and full semantics proven; no automatic rewrite of object key. Replace actual identifier with actual spelling, no introduction of a variable. Confirm intentional migration (not guaranteed same active global form); exact subject removed, other keys/uses preserved and same intended lexical receiver verified.

Existing acceptance: P18-T055/056.

###### C26 — `frappe.fix.replace-cur-frm`

Exact selectors: FR-CR-008/global-cur-frm: global-cur-frm.

Existing acceptance: P18-T055/056.

<!-- /unit -->


<!-- unit frappe.fix.use-fresh-document -->
### `frappe.fix.use-fresh-document`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T057 / P18-T058.
Branch allocation (not eligibility): FR-CR-011/cached-doc-mutation.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/local.py::use_fresh_document` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-CR-011 | cached-doc-mutation | cached-attribute-write; cached-item-write; cached-delete; cached-mutator | `mutation` | `target:text, operation:text, reason:text` |

**Required evidence and rederived proof:** target,operation; origin API and related origin span from approved evidence; exact identity/alias facts. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Resolve unique direct local get_cached_doc origin; verify same get_doc signature and chosen fresh-document semantics. Replace terminal callee at origin only if every relevant alias/use is within analyzed closure and reviewed; never alter shared function or unrelated origins. Verify no new call or schema diagnostic and mutation no longer cached.

**Before:**

```text
doc = frappe.get_cached_doc("System Settings")
doc.country = "India"
```

**After / intended outcome:**

```text
doc = frappe.get_doc("System Settings")
doc.country = "India"
```

**Reject / guidance boundary:** shared/escaping origin, other reads depend on cached identity, unknown args, multiple mutated objects.

**Specific postcondition:** Selected mutation uses fresh origin; other affected alias behavior explicitly reviewed. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: CR-011/cached-doc-mutation=cached-attribute-write, cached-item-write, cached-delete, cached-mutator. Exact producer schema compatibility and current-source proof in CR13; individual provider closed; runtime and shared eligibility open

**Additional eligibility and transformation requirements**

###### `frappe.fix.use-fresh-document`

Exact selectors: CR-011/cached-doc-mutation=cached-attribute-write, cached-item-write, cached-delete, cached-mutator.

mutation; minimum target:text,operation:text,reason:text, plus origin_api:text,origin:location (producer required), mutation_method conditional. Re-derive exact local get_cached_doc origin call and same get_doc overload/signature, all affected alias/read/mutation uses and closure; origin location alone not edit span. Reject escapes, shared function, ambiguous identity, dependent cache semantics or unknown args. Postcondition selected mutation no longer cached, verified new call/schema and reviewed affected uses.

`replace-cur-frm`: C26 integrated in CR22 below; exactly one current eligible lexical binding, no choices. Producer contract unchanged.

<!-- /unit -->


<!-- unit frappe.fix.parameterize-sql -->
### `frappe.fix.parameterize-sql`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T059 / P18-T060.
Branch allocation (not eligibility): FR-SEC-001/native-sql, FR-SEC-001/upstream-sql.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-35** `FR-SEC-001/native-sql` current selector `fstring-interpolation; percent-interpolation; format-interpolation; dynamic-concat`: parameterize-sql only proven data slots, dialect placeholders and unchanged effects/values; no identifier placeholders. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.
- **VCP-35** `FR-SEC-001/upstream-sql` current selector `upstream-fstring; upstream-literal-format`: parameterize-sql only proven data slots, dialect placeholders and unchanged effects/values; no identifier placeholders. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.parameterize-sql`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::parameterize_sql` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-SEC-001 | native-sql | fstring-interpolation; percent-interpolation; format-interpolation; dynamic-concat | `call` | `callee:text, reason:text, resolved_callee:text, format_kind:text, query_span:span, origin_span:span` |
| FR-SEC-001 | upstream-sql | upstream-fstring; upstream-literal-format | `call` | `callee:text, reason:text, resolved_callee:text, format_kind:text, query_span:span, origin_span:span, origin_kind:text, values_state:text` |

**Required evidence and rederived proof:** callee,resolved_callee,format_kind,query_span,origin_span; operand spans and values state from matching branch or rederived exact facts. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Restrict initial executable variant to direct single SQL string with verified dialect/driver/API separate values contract, no existing values and simple value slots. Tokenize SQL with quote/comment/identifier awareness using bounded pure scanner in local.py for edit proof only, not a detector/parser service. Recognize only unambiguously proven value positions in supported comparison/VALUES shapes; no dynamic SQL fragments, identifiers, quoted interpolation with literal prefix/suffix, dialect-dependent escapes, placeholder collision or unknown type coercion. Remove enclosing quotes only for exact entire quoted value slot if binding equivalence reviewed, preserve literal SQL tokens and escape percent per pinned driver. Build positional tuple in original operand order, one-element trailing comma; insert values argument via verified binder. For assigned queries no source edit unless exact single-use pure origin and unchanged evaluation proof; initial variant guidance only for assigned/multisql maps/complex formats. Never interpolate dynamic expressions into SQL text or execute SQL.

**Before:**

```text
frappe.db.sql(f"SELECT name FROM tabCustomer WHERE name = '{name}'")
```

**After / intended outcome:**

```text
frappe.db.sql("SELECT name FROM tabCustomer WHERE name = %s", (name,))
```

**Reject / guidance boundary:** identifier/fragment interpolation, unknown dialect, existing values, format conversion/side effects, shared origin.

**Specific postcondition:** Verified value binding and preserved query/operand semantics; no SQL interpolation finding; no new argument diagnostics. Apply P17-A full overlay validation and proof requirements in addition.

**Additional eligibility and transformation requirements**

###### `frappe.fix.parameterize-sql`

Exact selectors: SEC-001/native-sql=fstring-interpolation, percent-interpolation, format-interpolation, dynamic-concat; upstream-sql=upstream-fstring, upstream-literal-format.

call; native min callee,reason,resolved_callee,format_kind,query_span,origin_span (text/text/text/text/span/span); producer also requires operands:spans,values_state:text. Upstream adds origin_kind:text,values_state:text required, operands optional. Recheck direct single query string, values_state=absent, actual nonempty supported value slot operands and exact local spans, verified dialect/driver/values signature, preserved SQL text/escaping/percent and conversion/evaluation order; no identifier/fragment/complex format, assigned or multisql-map initial edit. Static f-string or zero-operand form guidance only. Postcondition all addressed SQL interpolation absent and actual value binding/no new argument defect; no execution or broad security claim.

<!-- /unit -->


<!-- unit frappe.fix.add-rate-limiter -->
### `frappe.fix.add-rate-limiter`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T061 / P18-T062.
Branch allocation (not eligibility): FR-SEC-002/guest-safeguards.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-36** `FR-SEC-002/guest-safeguards` current selector `missing-rate-limit-evidence; missing-both-safeguards`: add-rate-limiter only native missing-rate evidence, explicitly selected limit/time, version/import/decorator proof; no guest-removal fix. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.add-rate-limiter`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::add_rate_limiter` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-SEC-002 | guest-safeguards | missing-rate-limit-evidence; missing-both-safeguards | `function` | `function:text, reason:text, decorator_span:span, rate_limit_state:text, validation_state:text` |

**Required evidence and rederived proof:** function,decorator_span,rate_limit_state,validation_state; explicit not_observed rate limit and verified endpoint identity. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** limit:INTEGER(1..2147483647); seconds:INTEGER(1..2147483647); both further restricted to verified runtime contract.

**Algorithm:** Require actual supported Frappe rate limiter identity/signature, decorator order, key/scope and import safety. Insert verified decorator with explicit developer-selected limit and window at exact verified order position; insert conflict-free import if necessary. If runtime requires additional scope/key choice not represented by these fields, no executable variant; no invented defaults. Never alter whitelist exposure or claim endpoint secure.

**Before:**

```text
@frappe.whitelist(allow_guest=True)
def get_status(): ...
```

**After / intended outcome:**

```text
illustrative only after verification: @frappe.whitelist(allow_guest=True)
@rate_limit(limit=chosen_limit, seconds=chosen_seconds)
def get_status(): ...
```

**Reject / guidance boundary:** guest-exposure-only evidence, validation-only reason, unknown API/order/scope, existing opaque limiter.

**Specific postcondition:** RequiredSemanticProof rate limit observed; allow independent guest exposure or missing validation finding to remain; no new unrelated finding. Apply P17-A full overlay validation and proof requirements in addition.

Postcondition clarification: `TargetFindingRemoved` is required only for the addressed missing-rate evidence; canonical FR-SEC-002 may remain because native validation evidence or independent upstream exposure survives. This reviewed partial remediation must preview the residual evidence and use RequiredSemanticProof of the addressed safeguard, not claim canonical removal. P17-A step 4 requires target addressed, not every independent branch eliminated. No Fix All.

**Additional eligibility and transformation requirements**

###### `frappe.fix.add-rate-limiter`

Exact selectors: SEC-002/guest-safeguards=missing-rate-limit-evidence, missing-both-safeguards.

function; minimum function:text,reason:text,decorator_span:span,rate_limit_state:text,validation_state:text. Rate must be not_observed, validation state follows exact table; known missing rate may survive unknown validation, but executable offer requires fresh exact effective endpoint and independently proven no incompatible/opaque limiter, verified runtime identity/signature, decorator order/import/scope. Explicit limit/seconds positive integers within pinned contract; no invented defaults. Guest-exposure alone or validation-only never qualifies. RequiredSemanticProof addressed limiter, preview surviving native validation/upstream exposure and incomplete coverage; do not require canonical removal.

<!-- /unit -->


<!-- unit frappe.fix.enforce-permission-throw -->
### `frappe.fix.enforce-permission-throw`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T063 / P18-T064.
Branch allocation (not eligibility): FR-SEC-004/ignored-permission.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/local.py::enforce_permission_throw` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-SEC-004 | ignored-permission | permission-return-discarded | `call` | `callee:text, reason:text, resolved_callee:text, arguments:spans, use_kind:text, throw_state:text` |

**Required evidence and rederived proof:** callee,resolved_callee,arguments,use_kind,throw_state; exact standalone call. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Require verified has_permission throw=True raising semantics, omitted throw and no unknown unpack. Append explicit keyword at argument boundary. Confirm changed control flow/transaction and intended denial behavior. No automatic application, no modification of throw=False (excluded).

**Before:**

```text
frappe.has_permission("ToDo", "read")
```

**After / intended outcome:**

```text
frappe.has_permission("ToDo", "read", throw=True)
```

**Reject / guidance boundary:** consumed result, explicit throw, unknown signature or caught exception context undermining intended enforcement.

**Specific postcondition:** Throw argument bound true and target review finding gone; do not certify authorization. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: F L77: ignored-permission / permission-return-discarded — Exact discarded call, throw omitted, pinned raising behavior and confirmation; no Fix All

<!-- /unit -->


<!-- unit frappe.fix.scope-realtime-event -->
### `frappe.fix.scope-realtime-event`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T065 / P18-T066.
Branch allocation (not eligibility): FR-SEC-006/realtime-scope.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-07** `FR-SEC-006/realtime-scope` current selector `effective-site-scope`: scope-realtime-event retains reviewed scope selection only for new effective-site-scope reason and full verified before/after audience/effect proof; no guessed user, document or room. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.scope-realtime-event`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::scope_realtime_event` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-SEC-006 | realtime-scope | effective-site-scope | `call` | `callee:text, reason:text, scope_shape:text, effective_audience:text` |

**Required evidence and rederived proof:** callee,reason,scope_shape,effective_audience; exact verified bound arguments and proven effective site-room audience; require full before/after audience and effect proof. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** scope:ENUM(doctype,docname,room,user); value:TEXT(1..512).

**Algorithm:** Require verified API scope semantics and developer-selected concrete recipient/scope literal; allow only a single scope when verified sufficient, no guessing pairs. For positional or unpack review, executable only if full binding proves no conflicting existing scope and supported keyword. Encode chosen text literal, append exact keyword. Confirm recipient intent; never invent current user.

**Before:**

```text
frappe.publish_realtime("updated")
```

**After / intended outcome:**

```text
frappe.publish_realtime("updated", user="alice@example.invalid")
```

**Reject / guidance boundary:** unknown effective scope, unsupported room/doctype combination, dynamic source snippets, uncertain audience.

**Specific postcondition:** Selected scope actually bound; no unscoped finding; do not claim access restriction proven. Apply P17-A full overlay validation and proof requirements in addition.

**Additional eligibility and transformation requirements**

###### `frappe.fix.scope-realtime-event`

Exact selector: FR-SEC-006/realtime-scope=effective-site-scope.

call; minimum callee:text, reason:text, scope_shape:text, effective_audience:text. Require reason=effective-site-scope and actual site-room delivery before edit; verify exact current binding including every positional/unpacked argument and full before/after audience and effect proof. Conflicting recipient intent withholds edit. Developer selects existing P18 scope ENUM(doctype,docname,room,user) and bounded TEXT value; verify supported single keyword sufficient and no conflicting payload; no inferred session user. Postcondition selected scope bound, addressed structural finding gone, no authorization guarantee.

<!-- /unit -->


<!-- unit frappe.fix.use-test-whitelist -->
### `frappe.fix.use-test-whitelist`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T067 / P18-T068.
Branch allocation (not eligibility): FR-SEC-007/test-whitelist.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/local.py::use_test_whitelist` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-SEC-007 | test-whitelist | unprotected-test-endpoint | `function` | `function:text, reason:text, decorator_span:span` |

**Required evidence and rederived proof:** function,decorator_span; verified exact decorator identity and path profile. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Resolve actual supported test-only decorator and invocation signature; replace only selected whitelist decorator when verified equivalent test contract and no unsupported args. Add conflict-free verified import if needed; preserve decorator order. No path widening or endpoint exposure; do not invent module path.

**Before:**

```text
@frappe.whitelist()
def test_endpoint(): ...
```

**After / intended outcome:**

```text
@whitelist_for_tests()
def test_endpoint(): ...
```

**Reject / guidance boundary:** unknown decorator origin/version, guest or method arguments not supported, non-test path, order uncertainty.

**Specific postcondition:** Verified test-only decorator applied, no unprotected-test finding. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: SEC-007/test-whitelist=unprotected-test-endpoint. Exact producer schema compatibility and current-source proof in CR14; individual provider closed; runtime and shared eligibility open

**Additional eligibility and transformation requirements**

###### `frappe.fix.use-test-whitelist`

Exact selector: FR-SEC-007/test-whitelist=unprotected-test-endpoint.

function; minimum function:text, reason:text, decorator_span:span. Reprove exact current selected whitelist call and eligible test path, verified supported test-only decorator and arguments/order, conflict-free authorized import. No generic removal/exposure; unsupported guest/method args reject. Multiple decorators retain separate evidence and candidate must satisfy addressed finding/postcondition, not claim protection from a name alone. Postcondition verified test-only decorator applied and target addressed, independent guest evidence preserved.

<!-- /unit -->


<!-- unit frappe.fix.stringify-exception -->
### `frappe.fix.stringify-exception`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T069 / P18-T070.
Branch allocation (not eligibility): FR-SEC-011/exception-format.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-41** `FR-SEC-011/exception-format` current selector `raw-exception-format`: stringify-exception only exact equivalent builtin conversion, no sanitization claim. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.stringify-exception`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::stringify_exception` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-SEC-011 | exception-format | raw-exception-format | `argument` | `role:text, reason:text, callee:text, exception_name:text, handler_span:span, binding_span:span, format_span:span` |

**Required evidence and rederived proof:** role,callee,exception_name,handler_span,binding_span,format_span; exact argument subject span. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Verify exact handler-bound name and unshadowed builtin str at use, compatible format conversion and no changed evaluation count. Wrap only direct offending argument as str(original); preserve others. Do not treat this as sanitization or redact automatically.

**Before:**

```text
_("Error: {0}").format(e)
```

**After / intended outcome:**

```text
_("Error: {0}").format(str(e))
```

**Reject / guidance boundary:** shadowed str, uncertain handler binding, custom format semantics not compatible.

**Specific postcondition:** Selected raw exception argument removed; other arguments unchanged; no security guarantee. Apply P17-A full overlay validation and proof requirements in addition.

**Additional eligibility and transformation requirements**

###### `frappe.fix.stringify-exception`

Exact selector: FR-SEC-011/exception-format=raw-exception-format.

argument; required role:text, reason:text, callee:text, exception_name:text, handler_span:span, binding_span:span, format_span:span. Select exactly one still-bound raw name subject in owned handler; verify current literal translator and format call, builtin str unshadowed, compatible conversion semantics and single evaluation, preserve grouping/comments/other arguments. No choices. Reject shadow, rebound/alias, recovered or stale source, uncertain conversion; explicit disclosure review, not sanitization. Postcondition selected raw argument removed, other arguments unchanged, applicable independent evidence preserved. P18-T069/070.

<!-- /unit -->


<!-- unit frappe.fix.annotate-endpoint-parameter -->
### `frappe.fix.annotate-endpoint-parameter`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T071 / P18-T072.
Branch allocation (not eligibility): FR-SEC-014/endpoint-annotation.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-42** `FR-SEC-014/endpoint-annotation` current selector `missing-endpoint-annotation`: annotate-endpoint-parameter explicitly selected verified annotation and caller/coercion proof, no invented str. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.annotate-endpoint-parameter`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::annotate_endpoint_parameter` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-SEC-014 | endpoint-annotation | missing-endpoint-annotation | `parameter` | `name:text, kind:text, reason:text, function_location:location, decorator_location:location, parameter_span:span` |

**Required evidence and rederived proof:** name,kind,function_location,decorator_location,parameter_span; exact unannotated parameter. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** type:INDEXED.

**Algorithm:** Select from verified available and runtime-supported annotation type identities, initially simple builtins str/int/float/bool only when compatible with endpoint contract; no inferred type or arbitrary expression. Insert colon + chosen type after name before default, preserve * or ** prefix and comma. Require reviewed caller conversion and signature semantics, no type inference. If nonbuiltin needed, guidance until explicit safe type/import contract exists.

**Before:**

```text
def get_order(name):
```

**After / intended outcome:**

```text
def get_order(name: str):
```

**Reject / guidance boundary:** type unknown or shadowed, runtime conversion unverified, caller incompatible, unsupported variadic conversion.

**Specific postcondition:** Selected annotation exists and all other parameters unchanged; explicit conversion review. Apply P17-A full overlay validation and proof requirements in addition.

**Additional eligibility and transformation requirements**

###### `frappe.fix.annotate-endpoint-parameter`

Exact selector: FR-SEC-014/endpoint-annotation=missing-endpoint-annotation.

parameter; required name:text, kind:text, reason:text, function_location:location, decorator_location:location, parameter_span:span. Verify same current declaration, exact name and unannotated syntax, actual parameter kind and effective endpoint decorator. INDEXED choice of verified compatible builtin str/int/float/bool, never inferred; prove caller/coercion, variadic support, type binding and annotation evaluation; insert only after name, preserve default, separators and comments. Multiple or opaque wrappers require effective proof; reject unknown runtime, incompatible caller or unsupported conversion. Postcondition selected annotation exists, others unchanged and intended caller contract reviewed. P18-T071/072.

<!-- /unit -->


<!-- unit frappe.fix.restrict-http-methods -->
### `frappe.fix.restrict-http-methods`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T073 / P18-T074.
Branch allocation (not eligibility): FR-SEC-015/safe-http-side-effect.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/local.py::restrict_http_methods` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-SEC-015 | safe-http-side-effect | safe-method-commit; safe-method-enqueue; safe-method-mail; safe-method-ddl | `call` | `callee:text, reason:text, resolved_callee:text, function:text, decorator_span:span, methods_state:text, matched_safe_methods:texts, effect_kind:text` |

**Required evidence and rederived proof:** callee,resolved_callee,function,decorator_span,methods_state,matched_safe_methods,effect_kind; methods_span when known. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** methods:STRUCTURED UnsafeMethods.

**Algorithm:** Require single effective whitelist invocation and verified supported uppercase unsafe method set. Developer chooses nonempty subset of verified POST/PUT/PATCH/DELETE (no safe methods); insert or replace literal methods list only, preserve other args/order and no opaque expansions. Require caller review including JS/HTTP clients; no implicit migration. Multiple SEC-015 effects on same endpoint coalesce same plan; preview all affected findings.

**Before:**

```text
@frappe.whitelist()
```

**After / intended outcome:**

```text
@frappe.whitelist(methods=["POST"])
```

**Reject / guidance boundary:** unknown methods or decorator wrappers, unsafe caller compatibility unresolved, empty set, duplicated methods.

**Specific postcondition:** No safe-method acceptance under verified contract; remove affected SEC-015 group, preserve independent guest/transaction diagnostics. Apply P17-A full overlay validation and proof requirements in addition.


For parameterize-sql, direct origin is the exact query argument span. An assigned origin span must be the proven same-source reaching assignment. Cross-source origin_location may support a diagnostic but cannot serve as a local replacement range. Missing exact operands, origin or scalar parameter binding proof prevents executable planning.
Current selector and guard: FR-SEC-015/safe-http-side-effect=safe-method-commit, safe-method-enqueue, safe-method-mail, safe-method-ddl. Exact producer schema and current-source proof closed CR15; runtime and shared eligibility open

**Additional eligibility and transformation requirements**

###### `frappe.fix.restrict-http-methods`

Exact selector: FR-SEC-015/safe-http-side-effect=safe-method-commit, safe-method-enqueue, safe-method-mail, safe-method-ddl.

call; required callee:text, reason:text, resolved_callee:text, function:text, decorator_span:span, methods_state:text, matched_safe_methods:texts, effect_kind:text. One coherent record, validate exact effect/reason map. One effective whitelist invocation, verified actual supported methods/default/forwarding semantics; full binding, no opaque expansion, literal methods edit span when known (if optional missing rederive exactly, otherwise guidance). STRUCTURED UnsafeMethods nonempty unique subset of supported POST/PUT/PATCH/DELETE; explicit developer choice, caller/CSRF/transaction impact confirmation; no inferred POST, no client rewrite. Coalesce affected effects only for same exact decorator plan; candidate proof every affected effect loses qualifying safe-method acceptance, retain guest/TX/other independent findings. P18-T073/074.

<!-- /unit -->


<!-- unit frappe.fix.remove-empty-translation -->
### `frappe.fix.remove-empty-translation`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T075 / P18-T076.
Branch allocation (not eligibility): FR-TR-001/empty-python, FR-TR-001/empty-js, FR-TR-001/empty-embedded.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-43** `FR-TR-001/empty-python` current selector `empty-key`: remove-empty-translation requires exact language/catalogue behavior and statement/docstring/directive guard. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.
- **VCP-43** `FR-TR-001/empty-js` current selector `empty-key`: remove-empty-translation requires exact language/catalogue behavior and statement/docstring/directive guard. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.
- **VCP-43** `FR-TR-001/empty-embedded` current selector `empty-key`: remove-empty-translation requires exact language/catalogue behavior and statement/docstring/directive guard. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.remove-empty-translation`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::remove_empty_translation` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-TR-001 | empty-python; empty-js; empty-embedded | empty-key | `translation` | `role:text, reason:text, key_span:span, argument_count:integer` |

**Required evidence and rederived proof:** role,key_span,argument_count; exact wrapper identity and decoded empty key. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Replace entire single-argument translator call with ordinary encoded empty string literal, only when verified empty translation return and no lost context/effects. Parenthesize if needed; prevent JS directive-prologue change or Python docstring change at statement start. For embedded unit round-trip host JSON.

**Before:**

```text
_ ("")
```

**After / intended outcome:**

```text
""
```

**Reject / guidance boundary:** extra args, translator can return different value, statement directive/docstring hazard.

**Specific postcondition:** Exact empty string result and target empty-key finding gone. Apply P17-A full overlay validation and proof requirements in addition.

**Additional eligibility and transformation requirements**

###### `frappe.fix.remove-empty-translation`

Exact selector: FR-TR-001/empty-python=empty-key; empty-js=empty-key; empty-embedded=empty-key.

translation; minimum role:text, reason:text, key_span:span, argument_count:integer. Exact one ordinary empty key and complete call; verify return exactly empty string, no lost evaluation, context, locale/catalogue or observable effect. Replace whole call only, preserve precedence and comments, reject Python docstring or JS directive-prologue change. No choices. Postcondition same empty result, target absent. P18-T075/076.

<!-- /unit -->


<!-- unit frappe.fix.remove-placeholder-wrapper -->
### `frappe.fix.remove-placeholder-wrapper`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T077 / P18-T078.
Branch allocation (not eligibility): FR-TR-002/placeholder-python, FR-TR-002/placeholder-js, FR-TR-002/placeholder-embedded.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-44** `FR-TR-002/placeholder-python` current selector `placeholder-only`: remove-placeholder-wrapper only proven whole expression formatting/cooked result and catalogue semantics; no blind removal. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.
- **VCP-44** `FR-TR-002/placeholder-js` current selector `placeholder-only`: remove-placeholder-wrapper only proven whole expression formatting/cooked result and catalogue semantics; no blind removal. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.
- **VCP-44** `FR-TR-002/placeholder-embedded` current selector `placeholder-only`: remove-placeholder-wrapper only proven whole expression formatting/cooked result and catalogue semantics; no blind removal. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.remove-placeholder-wrapper`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::remove_placeholder_wrapper` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-TR-002 | placeholder-python; placeholder-js; placeholder-embedded | placeholder-only | `translation` | `role:text, reason:text, key_span:span, key:text, placeholder_count:integer` |

**Required evidence and rederived proof:** role,key_span,key,placeholder_count; exact whole enclosing format expression and operand map. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Only proven complete formatting expression with all required operands and verified catalogue identity/no locale change. For Python replace translation subcall by original ordinary key literal while retaining .format call and exact operands; JS only if verified equivalent existing formatter can be used without changing conversion/order, otherwise guidance. Never substitute operands directly or invent them; reject missing operands, mismatched fields, context.

**Before:**

```text
_("{0}").format(name)
```

**After / intended outcome:**

```text
"{0}".format(name)
```

**Reject / guidance boundary:** bare placeholder call, unknown translation mapping, extra context, format/coercion uncertainty.

**Specific postcondition:** Same output, operand count/order and format behavior under verified key contract. Apply P17-A full overlay validation and proof requirements in addition.

**Additional eligibility and transformation requirements**

###### `frappe.fix.remove-placeholder-wrapper`

Exact selector: FR-TR-002/placeholder-python=placeholder-only; placeholder-js=placeholder-only; placeholder-embedded=placeholder-only.

translation; minimum role:text, reason:text, key_span:span, key:text, placeholder_count:integer. Verify exact four-key token mapping and complete surrounding formatting expression, existing actual operands, conversion/order/count, verified unchanged catalogue/locale semantics and return. Python retain whole .format expression replacing only translation subcall with original literal; JS only proven equivalent existing formatter, never invent operands, context or formatter. Reject bare call, missing/repeated effectful operands, uncertainty. No choices. Postcondition same formatting behavior, selected wrapper gone. P18-T077/078.

<!-- /unit -->


<!-- unit frappe.fix.extract-translation-whitespace -->
### `frappe.fix.extract-translation-whitespace`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T079 / P18-T080.
Branch allocation (not eligibility): FR-TR-003/whitespace-python, FR-TR-003/whitespace-js, FR-TR-003/whitespace-embedded.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-45** `FR-TR-003/whitespace-python` current selector `boundary-whitespace`: extract-translation-whitespace only exact whitespace, locale/cooked value and format contract proven. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.
- **VCP-45** `FR-TR-003/whitespace-js` current selector `boundary-whitespace`: extract-translation-whitespace only exact whitespace, locale/cooked value and format contract proven. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.
- **VCP-45** `FR-TR-003/whitespace-embedded` current selector `boundary-whitespace`: extract-translation-whitespace only exact whitespace, locale/cooked value and format contract proven. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.extract-translation-whitespace`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::extract_translation_whitespace` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-TR-003 | whitespace-python; whitespace-js; whitespace-embedded | boundary-whitespace | `translation` | `role:text, reason:text, key_span:span, leading_count:integer, trailing_count:integer` |

**Required evidence and rederived proof:** role,key_span,leading_count,trailing_count; decoded ordinary literal and verified wrapper. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Split decoded key into exact leading/interior/trailing slices; nonempty interior required in initial executable variant. Replace call with parenthesized concatenation of encoded prefix/suffix and translator with interior key. Retain extra arguments only if verified compatible; for external format operation preserve association and placeholders. Catalogue change explicit review; no normalization of internal whitespace. Embedded mapping per parent.

**Before:**

```text
_(" Welcome ")
```

**After / intended outcome:**

```text
(" " + _("Welcome") + " ")
```

**Reject / guidance boundary:** all whitespace, uncertain catalogue/format behavior, comment loss, invalid encoding.

**Specific postcondition:** Exact boundary characters preserved and key no longer starts/ends in space/tab; no new split finding under P16. Apply P17-A full overlay validation and proof requirements in addition.

**Additional eligibility and transformation requirements**

###### `frappe.fix.extract-translation-whitespace`

Exact selector: FR-TR-003/whitespace-python=boundary-whitespace; whitespace-js=boundary-whitespace; whitespace-embedded=boundary-whitespace.

translation; minimum role:text, reason:text, key_span:span, leading_count:integer, trailing_count:integer. Rederive exact decoded literal and nonoverlap counts; nonempty interior required; use exact prefix/interior/suffix, encode correct literals and parenthesize preserving operator association, external formatting, compatible extra args/evaluation. Explicit reviewed catalogue key impact; no catalogue mutation. Reject all-whitespace, unsupported overload, comment loss or uncertain formatting. No choices. Postcondition identical boundary text preserved, selected interior translation has no boundary finding. P18-T079/080.

<!-- /unit -->


<!-- unit frappe.fix.format-python-after-translation -->
### `frappe.fix.format-python-after-translation`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T081 / P18-T082.
Branch allocation (not eligibility): FR-TR-004/native-format, FR-TR-004/upstream-format.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/local.py::format_python_after_translation` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-TR-004 | native-format | fstring-before-translation; percent-before-translation | `translation` | `role:text, reason:text, format_kind:text, assigned:boolean` |
| FR-TR-004 | upstream-format | percent-before-translation; format-before-translation | `translation` | `role:text, reason:text, format_kind:text, assigned:boolean` |

**Required evidence and rederived proof:** role,format_kind,operand spans, wrapper/origin when known; for both branches, assigned state is mandatory detector evidence; exact same-source origin_span and operand_spans must be present or rederived for any executable conversion; a related origin_location cannot serve as a local edit span. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Direct single key only initial variant. For simple literal .format with exact simple positional fields, move original .format call suffix after translator literal; for %s or simple f-string substitutions create indexed brace placeholders in source order, escape literal braces, preserve conversion semantics with proof (simple string operands or exact compatible str conversion). Verify no evaluation reorder effects across translator lookup, no format spec or mapping ambiguity; assigned origins guidance unless independent unique-use evaluation proof. Do not mutate origin shared by other calls. Preserve parentheses and existing operands, reject extra context unless verified.

**Before:**

```text
_(f"Welcome {name}")
```

**After / intended outcome:**

```text
_("Welcome {0}").format(name)
```

**Reject / guidance boundary:** unknown coercion, dynamic width/spec, shared assigned origin, side-effecting operand, mixed placeholder numbering.

**Specific postcondition:** Same reviewed formatting intent, verified operand mapping/order, no format-before-translation finding. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: TR-004/native-format=fstring-before-translation, percent-before-translation; upstream-format=percent-before-translation, format-before-translation. Exact producer schema compatibility and current-source proof in CR13; individual provider closed; runtime and shared eligibility open

**Additional eligibility and transformation requirements**

###### `frappe.fix.format-python-after-translation`

Exact selectors: TR-004/native-format=fstring-before-translation, percent-before-translation; upstream-format=percent-before-translation, format-before-translation.

translation; minimum role:text,reason:text,format_kind:text,assigned:boolean; origin_span and operand_spans optional in detection but exact same-source proof mandatory for edit, origin_location not substitute. Initial direct single key (assigned=false), verified translator/signature, literal format, conversion/escaping/numbering/order, no unsupported conversion/debug/nested format or side effects, collisions or shared origin; no catalogue mutation. Postcondition addressed format-before-translation absent and equivalent reviewed operand mapping.

<!-- /unit -->


<!-- unit frappe.fix.format-js-after-translation -->
### `frappe.fix.format-js-after-translation`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T083 / P18-T084.
Branch allocation (not eligibility): FR-TR-005/native-template, FR-TR-005/upstream-template, FR-TR-005/embedded-template.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/local.py::format_js_after_translation` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-TR-005 | native-template | interpolated-template | `translation` | `role:text, reason:text, template_span:span, substitution_spans:spans` |
| FR-TR-005 | upstream-template | interpolated-template; static-template | `translation` | `role:text, reason:text, template_span:span, substitution_spans:spans` |
| FR-TR-005 | embedded-template | interpolated-template; static-template | `translation` | `role:text, reason:text, template_span:span, substitution_spans:spans` |

**Required evidence and rederived proof:** role,template_span,substitution_spans; decoded segments and actual translator/argument shape. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Static template: replace with ordinary quoted JS literal of exact cooked value. Interpolated: single argument, build decoded key by concatenating literal segments and indexed placeholders, encode ordinary JS literal and append array of exact original substitutions in order. Require verified Frappe placeholder escaping and coercion equivalence including null/undefined/Symbol/object, no additional args or collisions in initial variant. Preserve nested expression once and evaluation order; reject if unproven. Embedded re-encode full host string once with decoded equality.

**Before:**

```text
__(`Welcome ${name}`)
```

**After / intended outcome:**

```text
__("Welcome {0}", [name])
```

**Reject / guidance boundary:** tagged template, unknown cooked segments, placeholder collision, coercion unknown, extra translation args.

**Specific postcondition:** Verified placeholder map and round-trip source; no surviving template finding. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: TR-005/native-template=interpolated-template; upstream-template=interpolated-template, static-template; embedded-template=interpolated-template, static-template. Exact producer schema compatibility and current-source proof in CR13; individual provider closed; runtime and shared eligibility open

**Additional eligibility and transformation requirements**

###### `frappe.fix.format-js-after-translation`

Exact selectors: TR-005/native-template=interpolated-template; upstream-template=interpolated-template, static-template; embedded-template=interpolated-template, static-template.

translation; minimum role:text,reason:text,template_span:span,substitution_spans:spans; exact decoded segments and current one-argument translator, no added args/collision, exact JS coercion and eval count/order, quote/escape round-trip. Static only zero substitutions in upstream/embedded, cooked value exact. For embedded verify exact host JSON mapping and re-encode host string once with decoded equality. Postcondition no addressed template finding; no mutation of translation catalogue.

`wrap-user-message`: native selector retained; full four-branch C28 provider contract integrated in CR22 below.

<!-- /unit -->


<!-- unit frappe.fix.merge-translation-literal -->
### `frappe.fix.merge-translation-literal`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T085 / P18-T086.
Branch allocation (not eligibility): FR-TR-006/python-split, FR-TR-006/javascript-split, FR-TR-006/embedded-split.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-46** `FR-TR-006/python-split` current selector `split-key`: merge-translation-literal only same cooked key and catalogue proof for single translator; never merge separate translated calls. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.
- **VCP-46** `FR-TR-006/javascript-split` current selector `split-key`: merge-translation-literal only same cooked key and catalogue proof for single translator; never merge separate translated calls. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.
- **VCP-46** `FR-TR-006/embedded-split` current selector `split-key`: merge-translation-literal only same cooked key and catalogue proof for single translator; never merge separate translated calls. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.merge-translation-literal`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::merge_translation_literal` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-TR-006 | python-split; javascript-split; embedded-split | split-key | `translation` | `role:text, reason:text, forms:texts, operand_spans:spans, continuation_spans:spans` |

**Required evidence and rederived proof:** role,forms,operand_spans,continuation_spans; exact cooked literal and source boundaries. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Only call-local all-static literal concat or actual continuation with proven decoded value; replace complete key expression with one ordinary quoted literal preserving cooked text and exact escapes. Never merge independent translator calls or dynamic mixed expression. Reject comments that cannot survive and catalogue uncertainty. Embedded host map applies.

**Before:**

```text
__("Welcome" + " to ERPNext")
```

**After / intended outcome:**

```text
__("Welcome to ERPNext")
```

**Reject / guidance boundary:** translated-concat form, dynamic operand, unknown cooked value, continuation ambiguity.

**Specific postcondition:** Same decoded key and wrapper args; no split-key finding. Apply P17-A full overlay validation and proof requirements in addition.

**Additional eligibility and transformation requirements**

###### `frappe.fix.merge-translation-literal`

Exact selector: FR-TR-006/python-split=split-key; javascript-split=split-key; embedded-split=split-key.

translation; minimum role:text, reason:text, forms:texts, operand_spans:spans, continuation_spans:spans. Select local static concat/actual continuation only; rederive exact whole key and all offending spans, every targeted continuation must be safely removed by the key replacement (continuation elsewhere in arguments is guidance unless target postcondition proven by approved key-only edit). Cooked key equal, verified wrapper/context args, no dropped comments/evaluation, correct literal escaping. No independent translated-concat, mixed dynamic, guessed key or blanket backslash deletion. No choices. Postcondition exact same decoded key/args and selected split-key absent. P18-T085/086.

<!-- /unit -->


<!-- unit frappe.fix.wrap-label-translation -->
### `frappe.fix.wrap-label-translation`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T087 / P18-T088.
Branch allocation (not eligibility): FR-TR-007/label-format.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
- **VCP-47** `FR-TR-007/label-format` current selector `untranslated-label`: wrap-label-translation withheld unless exact catalogue/context equivalence proven; context-aware alternative guidance only, no new provider. Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required.

**Additional eligibility and transformation requirements**

###### `frappe.fix.wrap-label-translation`

Provider: `python/frappe_engine/diagnostics/fixes/local.py::wrap_label_translation` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-TR-007 | label-format | untranslated-label | `argument` | `role:text, reason:text, callee:text, argument_span:span, format_call_span:span, translation_call_span:span` |

**Required evidence and rederived proof:** role,callee,argument_span,format_call_span,translation_call_span; verified metadata label return. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Wrap exact direct format argument with verified available translator binding from same scope; add import only under shared import guard. Preserve one evaluation of get_label and formatting args. Require verified return type and translation contract; no guessed field label.

**Before:**

```text
_("{0} is required").format(self.meta.get_label("customer"))
```

**After / intended outcome:**

```text
_("{0} is required").format(_(self.meta.get_label("customer")))
```

**Reject / guidance boundary:** unverified receiver/label type, shadowed translator, context changes.

**Specific postcondition:** Only selected label wrapped; other raw label findings remain independent. Apply P17-A full overlay validation and proof requirements in addition.

**Additional eligibility and transformation requirements**

###### `frappe.fix.wrap-label-translation`

Exact selector: FR-TR-007/label-format=untranslated-label.

argument; minimum role:text, reason:text, callee:text, argument_span:span, format_call_span:span, translation_call_span:span. Current exact direct argument in actual translated literal .format; independently prove document receiver, get_label return type and translator accepts it, safe available binding or guarded import. Preserve one evaluation, other args, comments and formatting. No choices; no guessed label. Postcondition selected label wrapped, other findings unaffected. P18-T087/088.

<!-- /unit -->


<!-- unit frappe.fix.wrap-report-label -->
### `frappe.fix.wrap-report-label`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T089 / P18-T090.
Branch allocation (not eligibility): FR-RP-001/report-label.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/local.py::wrap_report_label` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-RP-001 | report-label | untranslated-report-label | `argument` | `role:text, reason:text, form:text, container_span:span, member_span:span, literal_span:span` |

**Required evidence and rederived proof:** role,form,container_span,member_span,literal_span; verified actual user-facing report column metadata. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Wrap exact ordinary label literal with verified Python translator, insert safe import if needed. Require genuine report column/user-facing use, not structural helper only; reject overwritten/ambiguous members. Preserve dict shape and other arguments.

**Before:**

```text
{"label": "Amount", "fieldname": "amount"}
```

**After / intended outcome:**

```text
{"label": _("Amount"), "fieldname": "amount"}
```

**Reject / guidance boundary:** no report metadata/user-facing proof, shadowed wrapper, duplicate/overwritten property.

**Specific postcondition:** Same column structure with translated label; no target RP-001. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: RP-001/report-label=untranslated-report-label. Exact producer schema compatibility and current-source proof in CR14; individual provider closed; runtime and shared eligibility open

**Additional eligibility and transformation requirements**

###### `frappe.fix.wrap-report-label`

Exact selector: FR-RP-001/report-label=untranslated-report-label.

argument; minimum role:text, reason:text, form:text, container_span:span, member_span:span, literal_span:span. Exact current literal and effective label member, actual verified user-facing column/control role per narrower P18 executable recipe; structural helper alone not enough. Verified Python translator or safe conflict-free import, preserve literal token spelling/adjacency/comments, evaluation and unrelated args, reject duplicates/unknown overwrite/unsupported runtime. Preview catalogue key effect, no catalogue edits. Postcondition same report structure and translated selected label, target gone.

<!-- /unit -->


<!-- unit frappe.fix.separate-report-option -->
### `frappe.fix.separate-report-option`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T091 / P18-T092.
Branch allocation (not eligibility): FR-RP-002/report-option.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/local.py::separate_report_option` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-RP-002 | report-option | translated-report-option-value | `argument` | `role:text, reason:text, filters_span:span, filter_span:span, options_span:span, element_span:span, literal_span:span, translation_binding:text` |

**Required evidence and rederived proof:** role,filters_span,filter_span,options_span,element_span; the P14-A detector also requires literal_span and translation_binding. Verify these fields against the current exact direct element, and independently establish effective report/control identity and stable value semantics. A report metadata record alone is not proof of control semantics. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Replace direct translated literal option element with object {label: original call, value: encoded original decoded key}; only verified Select/control accepts object and stable value serialization. Preview impact on saved filters/defaults/server comparisons; require explicit review and current proof. No conversion of nonliteral options or unknown spreads.

**Before:**

```text
frappe.query_reports["Order Status"] = {filters: [{fieldname: "status", fieldtype: "Select", options: [__("Open")]}]};
```

**After / intended outcome:**

```text
frappe.query_reports["Order Status"] = {filters: [{fieldname: "status", fieldtype: "Select", options: [{label: __("Open"), value: "Open"}]}]};
```

**Reject / guidance boundary:** unverified control/version, changed defaults/callers not reviewed, overwritten option, extra translator semantics.

**Specific postcondition:** Stable selected value and localized label under verified control; no RP-002 at element. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: C27 authorized normative delta: FR-RP-002/report-option: translated-report-option-value. argument; role:text, reason:text, filters_span:span, filter_span:span, options_span:span, element_span:span, literal_span:span, translation_binding:text. Choice schema NONE. Exact standalone report JS, actual verified translator, direct one ordinary literal argument, effective direct filters array -> filter object -> options array -> selected nonspread translation element. Actual AST relationships, not merely range containment. Verify indexed report and effective supported Select/control, pinned runtime object option/value serialization, no conflicting duplicate or opaque effective property/spread; intended stable decoded key explicitly approved (not localized output); if different value required, guidance (no new choice). Preserve original call as label, encode exact decoded value without additional translator evaluation; preserve siblings, other props and comments. Preview impact on defaults, saved filters, URL/server comparisons and external callers; no automatic caller migration. Target RP-002 removed, selected stable value and localized label verified, no unrelated change. Individual specific contract reconciled in delta; runtime and full integration pending.

**Additional eligibility and transformation requirements**

###### C27 — `frappe.fix.separate-report-option`

Exact selectors: FR-RP-002/report-option: translated-report-option-value.

argument; role:text, reason:text, filters_span:span, filter_span:span, options_span:span, element_span:span, literal_span:span, translation_binding:text. Choice schema NONE. Exact standalone report JS, actual verified translator, direct one ordinary literal argument, effective direct filters array -> filter object -> options array -> selected nonspread translation element. Actual AST relationships, not merely range containment. Verify indexed report and effective supported Select/control, pinned runtime object option/value serialization, no conflicting duplicate or opaque effective property/spread; intended stable decoded key explicitly approved (not localized output); if different value required, guidance (no new choice). Preserve original call as label, encode exact decoded value without additional translator evaluation; preserve siblings, other props and comments. Preview impact on defaults, saved filters, URL/server comparisons and external callers; no automatic caller migration. Target RP-002 removed, selected stable value and localized label verified, no unrelated change.

Existing acceptance: P18-T091/092.

###### C27 — `frappe.fix.separate-report-option`

Exact selectors: FR-RP-002/report-option: translated-report-option-value.

Existing acceptance: P18-T091/092.

<!-- /unit -->


<!-- unit frappe.fix.wrap-user-message -->
### `frappe.fix.wrap-user-message`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T093 / P18-T094.
Branch allocation (not eligibility): FR-UX-001/native-python-message, FR-UX-001/upstream-python-message, FR-UX-001/upstream-js-message, FR-UX-002/button-label.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/local.py::wrap_user_message` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

| Canonical ID | Exact branches | Accepted reason codes | SubjectKind | Required FieldSpecs (minimum) |
| --- | --- | --- | --- | --- |
| FR-UX-001 | native-python-message | untranslated-python-message | `argument` | `role:text, reason:text, callee:text, argument_span:span, literal_span:span` |
| FR-UX-001 | upstream-python-message | untranslated-python-message; untranslated-python-title; untranslated-python-concat | `argument` | `role:text, reason:text, callee:text, argument_span:span, literal_span:span` |
| FR-UX-001 | upstream-js-message | untranslated-js-message | `argument` | `role:text, reason:text, callee:text, argument_span:span, literal_span:span` |
| FR-UX-002 | button-label | untranslated-button-label | `argument` | `role:text, reason:text, callee:text, argument_span:span, literal_span:span, receiver_span:span` |

**Required evidence and rederived proof:** role,callee; exact argument occurrence and literal span (rederive native literal span); receiver_span for button. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Wrap selected raw ordinary literal using verified translator identity; Python import guard, JS existing verified global/alias only. Independently target body/title/button. For raw leading concat executable only if entire expression is statically cooked into one literal and reviewed catalogue change; otherwise guidance. Reject server microtemplate-like string even show_alert structural finding, unknown form binding or altered return type. Preserve callback/group/options and all other args.

**Before:**

```text
frappe.throw("Invalid order", title="Validation failed")
```

**After / intended outcome:**

```text
frappe.throw(_("Invalid order"), title="Validation failed")
```

**Reject / guidance boundary:** dynamic message, shadowed translator, microtemplate, lost concat evaluation, wrong form receiver.

**Specific postcondition:** Selected argument translated; independently untranslated title/body remains; no new syntax/translation diagnostic. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: C28 authorized normative delta: FR-UX-001/native-python-message: untranslated-python-message; FR-UX-001/upstream-python-message: untranslated-python-message, untranslated-python-title, untranslated-python-concat; FR-UX-001/upstream-js-message: untranslated-js-message; FR-UX-002/button-label: untranslated-button-label. argument; each alternative requires role:text, reason:text, callee:text, argument_span:span, literal_span:span; button additionally receiver_span:span. Choice schema NONE. Exact branch/reason role correlation (message/title/button-label), surviving current record. For simple literal require exact argument=value span; Python native actual approved msg slot, upstream explicit first positional or title value; concat entire supported static plus expression must cook to one literal with no changed evaluation and explicit catalogue-impact review, not just leading raw fragment. Verify translator identity and return semantics; safe conflict-free Python import only under P18/P17; JS existing verified global/alias only. Reject dynamic, shadowed, recovered, changed eval, server microtemplate including show_alert, embedded UX, unknown or unrelated form, wrong label role. For button actual verified handler binding or stable alias, first raw ordinary literal only; preserve callback, group, arguments and evaluation. Target selected argument translated and independently untranslated title/body remains; no new syntax/translation finding. Individual specific contract reconciled in delta; runtime and full integration pending.

**Additional eligibility and transformation requirements**

###### C28 — `frappe.fix.wrap-user-message`

Exact selectors: FR-UX-001/native-python-message: untranslated-python-message; FR-UX-001/upstream-python-message: untranslated-python-message, untranslated-python-title, untranslated-python-concat; FR-UX-001/upstream-js-message: untranslated-js-message; FR-UX-002/button-label: untranslated-button-label.

argument; each alternative requires role:text, reason:text, callee:text, argument_span:span, literal_span:span; button additionally receiver_span:span. Choice schema NONE. Exact branch/reason role correlation (message/title/button-label), surviving current record. For simple literal require exact argument=value span; Python native actual approved msg slot, upstream explicit first positional or title value; concat entire supported static plus expression must cook to one literal with no changed evaluation and explicit catalogue-impact review, not just leading raw fragment. Verify translator identity and return semantics; safe conflict-free Python import only under P18/P17; JS existing verified global/alias only. Reject dynamic, shadowed, recovered, changed eval, server microtemplate including show_alert, embedded UX, unknown or unrelated form, wrong label role. For button actual verified handler binding or stable alias, first raw ordinary literal only; preserve callback, group, arguments and evaluation. Target selected argument translated and independently untranslated title/body remains; no new syntax/translation finding.

Existing acceptance: P18-T093/094.

###### C28 — `frappe.fix.wrap-user-message`

Exact selectors: FR-UX-001/native-python-message: untranslated-python-message; FR-UX-001/upstream-python-message: untranslated-python-message, untranslated-python-title, untranslated-python-concat; FR-UX-001/upstream-js-message: untranslated-js-message; FR-UX-002/button-label: untranslated-button-label.

Existing acceptance: P18-T093/094.

<!-- /unit -->


<!-- unit frappe.fix.suppress-occurrence -->
### `frappe.fix.suppress-occurrence`
Owner `local.py`; risk `REVIEWED_EDIT`; certified manual Fix All: No; acceptance P18-T095 / P18-T096.
Branch allocation (not eligibility): 123 exact configurable branch refs; all schema-supported in cumulative delta.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/local.py::suppress_occurrence` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `REVIEWED_EDIT`. Fix All: never.

**Binding:** all 123 exact branch pairs of the 85 configurable rules; FR-SYS-001 excluded in P18-F, each with its approved closed reason set. Construct explicit per-branch declaration at registry build; no wildcard reason or matching unknown code. Source/role and additional conditions restrict actual offers.

**Required evidence and rederived proof:** exact current surviving evidence with suppression_span, canonical finding and source role; no optional fields required. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Use P06 actual comment tokens and P17-B anchor union. Choose preceding standalone comment or safe same-line existing comment merge (never append to patch execution line). Compute minimal anchor set covering every surviving branch of selected finding; preview all same-ID findings additionally suppressed by same anchor. No new embedded/strict JSON comments. Preserve unrelated directives, comments and execution identities. Re-evaluate policy with candidate overlay; no suppression if other canonical ID accidentally hidden.

**Before:**

```text
frappe.db.commit()
```

**After / intended outcome:**

```text
# frappe-ignore: FR-TX-001
frappe.db.commit()
```

**Reject / guidance boundary:** recovered/mandatory/protected, no safe token anchor, continuation/string/template, strict JSON or embedded, unpredictable collateral suppression.

**Specific postcondition:** Only explicitly reviewed canonical group(s) suppressed; no new syntax; patch identities unchanged. Apply P17-A full overlay validation and proof requirements in addition.

Current selector and guard: CR17 behavioral contract and exact selector expansion retained. CR18/CR19 resolve all assigned producer rows in delta; complete integrated registration and independent review not yet certified. No extra branch-local fields; full producer schema, current surviving evidence, provider-specific proof and actual host gates required.

<!-- /unit -->


<!-- unit frappe.fix.suppress-file -->
### `frappe.fix.suppress-file`
Owner `cross_file.py`; risk `POLICY_CHANGE`; certified manual Fix All: No; acceptance P18-T097 / P18-T098.
Branch allocation (not eligibility): 123 exact configurable branch refs; all schema-supported in cumulative delta.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/cross_file.py::suppress_file` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `POLICY_CHANGE`. Fix All: never.

**Required evidence and rederived proof:** current finding, verified app ownership and exact relative path; policy snapshot and raw revision. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** target:ENUM(workspace-app,workspace-site-app,repository-app); reason:TEXT(1..512).

**Algorithm:** Use P17-B suppress-file operation. Literal app-relative path only; reject glob metacharacters not representable, no caller-supplied path. Append validated suppression record with paths=[relative], rules=[canonical ID], reason. Dedup existing effective suppression; preview exact scope and inherited layers. Repository update strict JSON, pending save if buffer edited.

**Before:**

```text
rules for my_app, no suppression
```

**After / intended outcome:**

```text
suppressions: [{"paths":["my_app/api.py"],"rules":["FR-TX-001"],"reason":"Reviewed transaction"}]
```

**Reject / guidance boundary:** unknown path/owner/site, mandatory ID, invalid raw config, untrusted repository, unsupported guarded update.

**Specific postcondition:** PolicyEffectVerified at chosen scope and no unrelated property change. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: CR17 behavioral contract and exact selector expansion retained. CR18/CR19 resolve all assigned producer rows in delta; complete integrated registration and independent review not yet certified. No extra branch-local fields; full producer schema, current surviving evidence, provider-specific proof and actual host gates required.

<!-- /unit -->


<!-- unit frappe.fix.suppress-app -->
### `frappe.fix.suppress-app`
Owner `cross_file.py`; risk `POLICY_CHANGE`; certified manual Fix All: No; acceptance P18-T099 / P18-T100.
Branch allocation (not eligibility): 123 exact configurable branch refs; all schema-supported in cumulative delta.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/cross_file.py::suppress_app` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `POLICY_CHANGE`. Fix All: never.

**Required evidence and rederived proof:** current finding, verified owning app/site and accepted raw policy. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** target:ENUM(workspace-app,workspace-site-app,repository-app); reason:TEXT(1..512).

**Algorithm:** Same policy operation as file but paths=["**"] for explicitly selected app scope. Site-app choice requires known selected site. No global wildcard rule or hidden repository selection; additive suppressions preserved and preview scope.

**Before:**

```text
app suppressions absent
```

**After / intended outcome:**

```text
suppressions: [{"paths":["**"],"rules":["FR-QL-006"],"reason":"Reviewed debugging policy"}]
```

**Reject / guidance boundary:** unknown app/site, duplicate effective suppression, invalid scope, shadowed/unavailable effect.

**Specific postcondition:** PolicyEffectVerified; only intended app layer changes. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: CR17 behavioral contract and exact selector expansion retained. CR18/CR19 resolve all assigned producer rows in delta; complete integrated registration and independent review not yet certified. No extra branch-local fields; full producer schema, current surviving evidence, provider-specific proof and actual host gates required.

<!-- /unit -->


<!-- unit frappe.fix.disable-global-rule -->
### `frappe.fix.disable-global-rule`
Owner `cross_file.py`; risk `POLICY_CHANGE`; certified manual Fix All: No; acceptance P18-T101 / P18-T102.
Branch allocation (not eligibility): 123 exact configurable branch refs; all schema-supported in cumulative delta.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/cross_file.py::disable_global_rule` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `POLICY_CHANGE`. Fix All: never.

**Required evidence and rederived proof:** current ordinary finding; accepted global rules setting and raw revision. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none (explicit workspace target confirmation).

**Algorithm:** Update only global rules[canonical ID].enabled=false; never master enabled or global user settings. Preserve other rule properties and scopes. Preview more-specific enabled overrides; if no effective change for selected context, explain rather than offer misleading edit.

**Before:**

```text
rules: {"FR-PF-001":{"severity":"info"}}
```

**After / intended outcome:**

```text
rules: {"FR-PF-001":{"severity":"info","enabled":false}}
```

**Reject / guidance boundary:** mandatory, stale settings, unsupported guarded update, current scope unaffected.

**Specific postcondition:** Exact rule property changed; preview actual hierarchy, other rules unchanged. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: CR17 behavioral contract and exact selector expansion retained. CR18/CR19 resolve all assigned producer rows in delta; complete integrated registration and independent review not yet certified. No extra branch-local fields; full producer schema, current surviving evidence, provider-specific proof and actual host gates required.

<!-- /unit -->


<!-- unit frappe.fix.set-app-rule-severity -->
### `frappe.fix.set-app-rule-severity`
Owner `cross_file.py`; risk `POLICY_CHANGE`; certified manual Fix All: No; acceptance P18-T103 / P18-T104.
Branch allocation (not eligibility): 123 exact configurable branch refs; all schema-supported in cumulative delta.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/cross_file.py::set_app_rule_severity` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `POLICY_CHANGE`. Fix All: never.

**Required evidence and rederived proof:** current ordinary finding; verified app/site and raw policy. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** target:ENUM(workspace-app,workspace-site-app,repository-app); severity:ENUM(error,warning,info).

**Algorithm:** Modify only selected layer rules[id].severity; preserve explicit enabled and other entries; do not alter severityMap or inherited policy. Validate prospective full settings, preview actual effective severity and shadowing; team policy explicitly chosen.

**Before:**

```text
rules: {"FR-PF-001":{"enabled":true}}
```

**After / intended outcome:**

```text
rules: {"FR-PF-001":{"enabled":true,"severity":"info"}}
```

**Reject / guidance boundary:** unknown app/site, no effect due to higher precedence, invalid target, unavailable guarded update.

**Specific postcondition:** Effective severity preview correct; unrelated properties preserved. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: CR17 behavioral contract and exact selector expansion retained. CR18/CR19 resolve all assigned producer rows in delta; complete integrated registration and independent review not yet certified. No extra branch-local fields; full producer schema, current surviving evidence, provider-specific proof and actual host gates required.

<!-- /unit -->


<!-- unit frappe.fix.reset-app-override -->
### `frappe.fix.reset-app-override`
Owner `cross_file.py`; risk `POLICY_CHANGE`; certified manual Fix All: No; acceptance P18-T105 / P18-T106.
Branch allocation (not eligibility): 123 exact configurable branch refs; all schema-supported in cumulative delta.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/cross_file.py::reset_app_override` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `POLICY_CHANGE`. Fix All: never.

**Required evidence and rederived proof:** current ordinary finding, exact selected local app/site-app entry and raw revision. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** target:ENUM(workspace-app,workspace-site-app); reset:ENUM(rule,app).

**Algorithm:** Remove selected rule override entry or whole local app entry only when explicitly selected; do not remove inherited repository/global/site entries or suppression records elsewhere. Whole app reset preview all affected local properties including local suppressions; remove empty container only when no unrelated data. No arbitrary JSON path.

**Before:**

```text
apps.my_app.rules[FR-PF-001] = {severity: info}
```

**After / intended outcome:**

```text
remove that selected rules entry; inherit parent
```

**Reject / guidance boundary:** target missing, repository selected, stale raw snapshot, no effect.

**Specific postcondition:** PolicyEffectVerified including restored inheritance and exact selected scope. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: CR17 behavioral contract and exact selector expansion retained. CR18/CR19 resolve all assigned producer rows in delta; complete integrated registration and independent review not yet certified. No extra branch-local fields; full producer schema, current surviving evidence, provider-specific proof and actual host gates required.

<!-- /unit -->


<!-- unit frappe.fix.open-app-config -->
### `frappe.fix.open-app-config`
Owner `cross_file.py`; risk `GUIDANCE`; certified manual Fix All: No; acceptance P18-T107 / P18-T108.
Branch allocation (not eligibility): 123 exact configurable branch refs; all schema-supported in cumulative delta.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/cross_file.py::open_app_config` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `GUIDANCE`. Fix All: never.

**Required evidence and rederived proof:** current ordinary finding, authorized verified app root and saved policy status. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Navigate to exact authorized app-root frappe-diagnostics.json only if present/readable and navigation capability. If verified absent, show explicit creation guidance/preview; no implicit creation. Invalid file may be navigated for review if authorized, never overwrite. Policy edit provider can create when explicitly selected and guarded.

**Before:**

```text
my_app owns finding; policy exists
```

**After / intended outcome:**

```text
open authorized my_app/frappe-diagnostics.json
```

**Reject / guidance boundary:** unknown root, denied path, navigation unsupported.

**Specific postcondition:** No source write or policy change; exact authorized location only. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: CR17 behavioral contract and exact selector expansion retained. CR18/CR19 resolve all assigned producer rows in delta; complete integrated registration and independent review not yet certified. No extra branch-local fields; full producer schema, current surviving evidence, provider-specific proof and actual host gates required.

<!-- /unit -->


<!-- unit frappe.fix.review-finding -->
### `frappe.fix.review-finding`
Owner `cross_file.py`; risk `GUIDANCE`; certified manual Fix All: No; acceptance P18-T109 / P18-T110.
Branch allocation (not eligibility): 127 exact branch refs; 123 ordinary + 4 tagged syntax; all schema-supported in cumulative delta.
Implement only when the exact surviving evidence, selector minimum, choice/target, current revision and prospective/host guard are satisfied. Refuse unknown or stale target; no message parsing or host side effect.
**Implementation recipe**
Provider: `python/frappe_engine/diagnostics/fixes/cross_file.py::review_finding` (explicit ActionProvider object, neutral offer/plan signatures). Risk: `GUIDANCE`. Fix All: never.

**Binding:** all 127 exact branch pairs in P18-F; ordinary rows use their exact closed reason sets, the four FR-SYS-001 syntax-region rows use only the P05 exact (parser, error_kind) pairs via P17 syntax-guidance selector, without reason. Construct explicit per-branch declaration at registry build; no wildcard reason or matching unknown code. Source/role and additional conditions restrict actual offers.

**Required evidence and rederived proof:** current canonical finding and one surviving schema-valid evidence record; authorized related locations only. Match one coherent surviving evidence record against the branch schema; optional fields needed for this recipe must be present or exact proof rederived from its own current source fact, not from suppressed evidence.

**Choice schema:** none.

**Algorithm:** Render bounded rule-specific review text from the disposition ledger below, including exact reason and applicable prerequisite, not a speculative edit. Navigate only to current authorized related target if available. No shell text or automatic commands; no action for protected service outcomes. Syntax guidance renders the verified parser/error-kind tag and mapped error range, not an ordinary reason, raw parser exception, suppression or guessed correction.

**Before:**

```text
private endpoint, incompatible hook signature or ambiguous migration
```

**After / intended outcome:**

```text
review guidance and authorized related location; unchanged source
```

**Reject / guidance boundary:** stale or forged finding, no authorized related location for navigation (text guidance may remain).

**Specific postcondition:** No mutation, no execution; verified reason and scope displayed. Apply P17-A full overlay validation and proof requirements in addition.
Current selector and guard: CR17 behavioral contract and exact selector expansion retained. CR18/CR19 resolve all assigned producer rows in delta; complete integrated registration and independent review not yet certified. No extra branch-local fields; full producer schema, current surviving evidence, provider-specific proof and actual host gates required.

<!-- /unit -->


### Regression suites (run after all referenced implementations exist)

```bash
python -m pytest python/tests/diagnostics/test_fix_cross_file.py python/tests/diagnostics/test_fix_edits.py python/tests/diagnostics/test_fix_local.py python/tests/diagnostics/test_fix_planner.py
```


### Implementation requirements

Documentation is verified at WP-07.

**Completion criteria:** All 55 providers and 988 shared allocations; exact evidence and choices, prospective proof WP-04-B. Only certified manual document Fix All; residuals A04 U01 U05 U06 U07; no host effects in planner.


### Provider eligibility and shared action dispatch

| Change | Rule/branch | Provider | Current selector | Exact guard | Minimum |
| --- | --- | --- | --- | --- | --- |
| VCP-04 | FR-DT-004/single-read-api | frappe.fix.single-read | regular-read-on-single | single-read only if independently proven same result shape, cache behavior, filters, flags, errors and effects; supported reads no finding, therefore no action. No reverse or invented rewrite. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-04 | FR-DT-004/single-read-js | frappe.fix.single-read | regular-read-on-single | single-read only if independently proven same result shape, cache behavior, filters, flags, errors and effects; supported reads no finding, therefore no action. No reverse or invented rewrite. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-04 | FR-DT-004/structural-single-read | frappe.fix.single-read | regular-read-on-single | single-read only if independently proven same result shape, cache behavior, filters, flags, errors and effects; supported reads no finding, therefore no action. No reverse or invented rewrite. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-06 | FR-CR-002/raw-cache | frappe.fix.replace-cache-method | raw-cache-get; raw-cache-set | replace-cache-method retains reviewed risk; require same key prefix, encoding/serialization, expiry, return, atomic operation and alias/effect proof; NX/counter or unknown => withheld. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-07 | FR-SEC-006/realtime-scope | frappe.fix.scope-realtime-event | effective-site-scope | scope-realtime-event retains reviewed scope selection only for new effective-site-scope reason and full verified before/after audience/effect proof; no guessed user, document or room. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-13 | FR-HK-010/unknown-hook | frappe.fix.replace-hook-key | unknown-hook | replace-hook-key only explicit selection with complete declared consumer, role and collision proof; otherwise guidance. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-14 | FR-HK-012/deprecated-hook | frappe.fix.replace-compatible-hook | deprecated-hook; deprecated-event | replace-compatible-hook and Fix All require exact declared replacement and certified equivalent same-domain role, otherwise withheld. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-17 | FR-API-001/python-api | frappe.fix.replace-compatible-api | unavailable-version | replace-compatible-api/hook certified equivalent only; never infer from migration prose. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-17 | FR-API-001/javascript-api | frappe.fix.replace-compatible-api | unavailable-version | replace-compatible-api/hook certified equivalent only; never infer from migration prose. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-17 | FR-API-001/hook-event | frappe.fix.replace-compatible-hook | unavailable-version | replace-compatible-api/hook certified equivalent only; never infer from migration prose. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-18 | FR-API-002/python-api | frappe.fix.replace-compatible-api | deprecated-api | replace-compatible-api requires actual equivalence; uploadfile/upload_file not certified by text. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-18 | FR-API-002/javascript-api | frappe.fix.replace-compatible-api | deprecated-api | replace-compatible-api requires actual equivalence; uploadfile/upload_file not certified by text. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-19 | FR-API-003/python-keyword | frappe.fix.rename-keyword | deprecated-keyword | rename-keyword and Fix All exclude job_name→job_id absent independent equivalence; retain certified other pairs. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-20 | FR-API-007/python-call | frappe.fix.supply-required-arguments | missing-required-arguments | supply-required-arguments explicit typed choice only when forwarded to actual required parameter; never insert stripped controls or positional-only keywords. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-20 | FR-API-007/javascript-call | frappe.fix.supply-required-arguments | missing-required-arguments | supply-required-arguments explicit typed choice only when forwarded to actual required parameter; never insert stripped controls or positional-only keywords. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-21 | FR-TX-001/controller-commit | frappe.fix.remove-manual-commit | controller-commit | remove-manual-commit requires control-flow, ownership, suite validity and effect equivalence review; no universal removal. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-21 | FR-TX-001/event-handler-commit | frappe.fix.remove-manual-commit | event-handler-commit | remove-manual-commit requires control-flow, ownership, suite validity and effect equivalence review; no universal removal. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-21 | FR-TX-001/general-commit | frappe.fix.remove-manual-commit | general-commit | remove-manual-commit requires control-flow, ownership, suite validity and effect equivalence review; no universal removal. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-22 | FR-TX-003/enqueue-timing | frappe.fix.enqueue-after-commit | enqueue-without-explicit-timing | enqueue-after-commit only proved relevant pending writes, dependent async consumer and intended timing, no explicit false or unknown kwargs; otherwise guidance. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-24 | FR-PT-003/unregistered-module | frappe.fix.register-patch | unregistered-patch | register-patch only verified intended patch selected by developer with explicit phase and identity/parent guards. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-25 | FR-FX-001/unfiltered-export | frappe.fix.add-fixture-filter | unfiltered-fixture-export | Explicit typed filter choice only; no invented values. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-27 | FR-QL-003/get-doc-dict | frappe.fix.unwrap-get-doc-dict | redundant-dict-wrapper | unwrap-get-doc-dict only verified identical keyword/evaluation/control semantics. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-30 | FR-QL-006/debug-argument | frappe.fix.remove-debug-argument | debug-enabled | remove-debug-argument only explicit intent, equivalent default and safe edit; no auto. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-31 | FR-CR-007/orderby-order | frappe.fix.keyword-orderby | positional-order | keyword-orderby withheld until exact dependency and effect proof. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-32 | FR-CR-008/global-cur-frm | frappe.fix.replace-cur-frm | global-cur-frm | replace-cur-frm only unique verified equivalent form binding, no writes or async ambiguity; preserve shorthand key. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-35 | FR-SEC-001/native-sql | frappe.fix.parameterize-sql | fstring-interpolation; percent-interpolation; format-interpolation; dynamic-concat | parameterize-sql only proven data slots, dialect placeholders and unchanged effects/values; no identifier placeholders. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-35 | FR-SEC-001/upstream-sql | frappe.fix.parameterize-sql | upstream-fstring; upstream-literal-format | parameterize-sql only proven data slots, dialect placeholders and unchanged effects/values; no identifier placeholders. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-36 | FR-SEC-002/guest-safeguards | frappe.fix.add-rate-limiter | missing-rate-limit-evidence; missing-both-safeguards | add-rate-limiter only native missing-rate evidence, explicitly selected limit/time, version/import/decorator proof; no guest-removal fix. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-41 | FR-SEC-011/exception-format | frappe.fix.stringify-exception | raw-exception-format | stringify-exception only exact equivalent builtin conversion, no sanitization claim. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-42 | FR-SEC-014/endpoint-annotation | frappe.fix.annotate-endpoint-parameter | missing-endpoint-annotation | annotate-endpoint-parameter explicitly selected verified annotation and caller/coercion proof, no invented str. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-43 | FR-TR-001/empty-python | frappe.fix.remove-empty-translation | empty-key | remove-empty-translation requires exact language/catalogue behavior and statement/docstring/directive guard. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-43 | FR-TR-001/empty-js | frappe.fix.remove-empty-translation | empty-key | remove-empty-translation requires exact language/catalogue behavior and statement/docstring/directive guard. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-43 | FR-TR-001/empty-embedded | frappe.fix.remove-empty-translation | empty-key | remove-empty-translation requires exact language/catalogue behavior and statement/docstring/directive guard. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-44 | FR-TR-002/placeholder-python | frappe.fix.remove-placeholder-wrapper | placeholder-only | remove-placeholder-wrapper only proven whole expression formatting/cooked result and catalogue semantics; no blind removal. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-44 | FR-TR-002/placeholder-js | frappe.fix.remove-placeholder-wrapper | placeholder-only | remove-placeholder-wrapper only proven whole expression formatting/cooked result and catalogue semantics; no blind removal. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-44 | FR-TR-002/placeholder-embedded | frappe.fix.remove-placeholder-wrapper | placeholder-only | remove-placeholder-wrapper only proven whole expression formatting/cooked result and catalogue semantics; no blind removal. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-45 | FR-TR-003/whitespace-python | frappe.fix.extract-translation-whitespace | boundary-whitespace | extract-translation-whitespace only exact whitespace, locale/cooked value and format contract proven. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-45 | FR-TR-003/whitespace-js | frappe.fix.extract-translation-whitespace | boundary-whitespace | extract-translation-whitespace only exact whitespace, locale/cooked value and format contract proven. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-45 | FR-TR-003/whitespace-embedded | frappe.fix.extract-translation-whitespace | boundary-whitespace | extract-translation-whitespace only exact whitespace, locale/cooked value and format contract proven. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-46 | FR-TR-006/python-split | frappe.fix.merge-translation-literal | split-key | merge-translation-literal only same cooked key and catalogue proof for single translator; never merge separate translated calls. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-46 | FR-TR-006/javascript-split | frappe.fix.merge-translation-literal | split-key | merge-translation-literal only same cooked key and catalogue proof for single translator; never merge separate translated calls. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-46 | FR-TR-006/embedded-split | frappe.fix.merge-translation-literal | split-key | merge-translation-literal only same cooked key and catalogue proof for single translator; never merge separate translated calls. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |
| VCP-47 | FR-TR-007/label-format | frappe.fix.wrap-label-translation | untranslated-label | wrap-label-translation withheld unless exact catalogue/context equivalence proven; context-aware alternative guidance only, no new provider. | Exact P23-S/P18 selector minimum and proof retained except explicitly proposed SEC-006 reason/schema replacement. No widening; full current producer validation and all existing host guards required. |

| Change | Rule/branch | Current reason selector | Allocation | Condition |
| --- | --- | --- | --- | --- |
| VCP-01 | FR-HK-002/permission-query | incompatible-invocation | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-02 | FR-HK-003/has-permission | incompatible-invocation | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-03 | FR-HK-004/doc-event | incompatible-invocation | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-04 | FR-DT-004/single-read-api | single-read-on-regular; regular-read-on-single; single-only-write-on-regular | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-04 | FR-DT-004/single-read-js | single-read-on-regular; regular-read-on-single | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-04 | FR-DT-004/structural-single-read | regular-read-on-single | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-05 | FR-HK-015/override-policy | controller-replacement-policy | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-06 | FR-CR-002/raw-cache | raw-cache-get; raw-cache-set | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-07 | FR-SEC-006/realtime-scope | effective-site-scope | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-08 | FR-SEC-012/dynamic-execution | dynamic-execution-review | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-09 | FR-SEC-013/template-render | template-render-review | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-10 | FR-SYS-002/protected-core | source_role:text=framework-core, reason:text=core-source-with-custom-apps, app:text=frappe or erpnext | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-11 | FR-DT-005/controller-lifecycle | non-submittable-lifecycle | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-12 | FR-HK-006/website-context | incompatible-invocation | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-12 | FR-HK-006/website-cache | incompatible-invocation | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-12 | FR-HK-006/social-login | incompatible-invocation | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-13 | FR-HK-010/unknown-hook | unknown-hook | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-14 | FR-HK-012/deprecated-hook | deprecated-hook; deprecated-event | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-15 | FR-HK-014/opaque-expression | static-analysis-limited | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-16 | FR-HK-016/after-save | invalid-after-save-method | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-17 | FR-API-001/python-api | unavailable-version | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-17 | FR-API-001/javascript-api | unavailable-version | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-17 | FR-API-001/hook-event | unavailable-version | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-18 | FR-API-002/python-api | deprecated-api | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-18 | FR-API-002/javascript-api | deprecated-api | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-19 | FR-API-003/python-keyword | deprecated-keyword | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-20 | FR-API-007/python-call | missing-required-arguments | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-20 | FR-API-007/javascript-call | missing-required-arguments | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-21 | FR-TX-001/controller-commit | controller-commit | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-21 | FR-TX-001/event-handler-commit | event-handler-commit | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-21 | FR-TX-001/general-commit | general-commit | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-22 | FR-TX-003/enqueue-timing | enqueue-without-explicit-timing | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-23 | FR-PF-001/query-loop | repeated-db-query | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-24 | FR-PT-003/unregistered-module | unregistered-patch | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-25 | FR-FX-001/unfiltered-export | unfiltered-fixture-export | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-26 | FR-QL-001/single-args | sole-args-parameter | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-27 | FR-QL-003/get-doc-dict | redundant-dict-wrapper | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-28 | FR-QL-004/doctype-print | doctype-print | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-29 | FR-QL-005/map-filter | map-usage; filter-usage | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-30 | FR-QL-006/debug-argument | debug-enabled | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-31 | FR-CR-007/orderby-order | positional-order | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-32 | FR-CR-008/global-cur-frm | global-cur-frm | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-33 | FR-CR-009/debounce-call | immediate-debounce-invocation | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-34 | FR-CR-010/monkey-patch | imported-object-mutation | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-35 | FR-SEC-001/native-sql | fstring-interpolation; percent-interpolation; format-interpolation; dynamic-concat | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-35 | FR-SEC-001/upstream-sql | upstream-fstring; upstream-literal-format | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-36 | FR-SEC-002/guest-safeguards | missing-rate-limit-evidence; missing-validation-evidence; missing-both-safeguards | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-36 | FR-SEC-002/guest-exposure | guest-exposure | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-37 | FR-SEC-003/unfiltered-delete | delete-omitted-filters; delete-none-filters; delete-empty-filters; truncate | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-38 | FR-SEC-008/role-all | broad-role | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-39 | FR-SEC-009/set-user | user-switch-review | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-40 | FR-SEC-010/file-access | filesystem-review | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-41 | FR-SEC-011/exception-format | raw-exception-format | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-42 | FR-SEC-014/endpoint-annotation | missing-endpoint-annotation | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-43 | FR-TR-001/empty-python | empty-key | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-43 | FR-TR-001/empty-js | empty-key | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-43 | FR-TR-001/empty-embedded | empty-key | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-44 | FR-TR-002/placeholder-python | placeholder-only | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-44 | FR-TR-002/placeholder-js | placeholder-only | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-44 | FR-TR-002/placeholder-embedded | placeholder-only | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-45 | FR-TR-003/whitespace-python | boundary-whitespace | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-45 | FR-TR-003/whitespace-js | boundary-whitespace | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-45 | FR-TR-003/whitespace-embedded | boundary-whitespace | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-46 | FR-TR-006/python-split | split-key; split-expression | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-46 | FR-TR-006/javascript-split | split-key; split-expression | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-46 | FR-TR-006/embedded-split | split-key; split-expression | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |
| VCP-47 | FR-TR-007/label-format | untranslated-label | Same seven ordinary providers plus review-finding; no added/removed relationships | Full proposed exact producer schema required; fields=() remains no additional selector minimum; current surviving evidence only. No change to ordinary shared proof/lifecycle. |


### Shared action dispatch for remaining branches

| Rule | Branch | Subject kind | Selector | Exact reason or syntax pairs | Providers |
| --- | --- | --- | --- | --- | --- |
| FR-SYS-001 | python | syntax-region | syntax-guidance | (parso, confirmed-syntax); (cpython, confirmed-syntax) | review-finding |
| FR-SYS-001 | javascript | syntax-region | syntax-guidance | (tree-sitter-javascript, error-node); (tree-sitter-javascript, missing-node) | review-finding |
| FR-SYS-001 | json | syntax-region | syntax-guidance | (strict-json, invalid-json) | review-finding |
| FR-SYS-001 | embedded-expression | syntax-region | syntax-guidance | (tree-sitter-javascript, error-node); (tree-sitter-javascript, missing-node); (tree-sitter-javascript, invalid-expression-shape) | review-finding |
| FR-DT-001 | python-reference | doctype-reference | ordinary | not-indexed; app-not-installed | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-DT-001 | javascript-reference | doctype-reference | ordinary | not-indexed; app-not-installed | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-DT-001 | hook-key | doctype-reference | ordinary | not-indexed; app-not-installed | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-DT-001 | fixture-doctype | doctype-reference | ordinary | not-indexed; app-not-installed | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-DT-002 | python-reference | field-reference | ordinary | missing-field | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-DT-002 | javascript-reference | field-reference | ordinary | missing-field | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-DT-002 | expression-reference | field-reference | ordinary | missing-field | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-DT-002 | fixture-filter | field-reference | ordinary | missing-field | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-DT-003 | link-table | schema-member | ordinary | missing-options; invalid-options-type; missing-target; target-app-not-installed; target-not-child-table | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-DT-003 | fetch-from | schema-member | ordinary | invalid-fetch-type; invalid-fetch-syntax; missing-link-field; fetch-source-not-link; missing-fetch-target-field | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-DT-006 | structural-single-write | call | ordinary | regular-write-on-single | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-DT-007 | python-table-operation | field-reference | ordinary | not-table-field | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-DT-007 | javascript-table-operation | field-reference | ordinary | not-table-field | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-HK-001 | python-target | hook-target | ordinary | invalid-dotted-path; missing-target; target-app-not-installed; noncallable-target | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-HK-005 | event-key | hook-key | ordinary | unknown-event | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-HK-007 | target-kind | hook-target | ordinary | wrong-target-kind; unbound-method | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-HK-008 | controller-conflict | hook-target | ordinary | multiple-app-overrides | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-HK-008 | endpoint-conflict | hook-target | ordinary | multiple-app-overrides | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-HK-009 | override-whitelist | hook-target | ordinary | original-not-whitelisted; replacement-not-whitelisted | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-HK-011 | scheduler-event | hook-key | ordinary | unknown-scheduler-event | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-HK-013 | asset-path | hook-target | ordinary | missing-asset; invalid-asset-path | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-API-004 | enqueue-target | call-target | ordinary | invalid-path; missing-target; target-app-not-installed; noncallable-target | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-API-005 | endpoint-target | call-target | ordinary | invalid-path; missing-target; target-app-not-installed; noncallable-target | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-API-005 | endpoint-whitelist | call-target | ordinary | not-whitelisted | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-API-006 | callable-target | call-target | ordinary | invalid-path; missing-target; target-app-not-installed; noncallable-target | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-API-006 | callable-whitelist | call-target | ordinary | not-whitelisted | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-TX-002 | direct-mutation | mutation | ordinary | unpersisted-direct | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-TX-002 | helper-mutation | mutation | ordinary | unpersisted-helper | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-TX-004 | hook-side-effect | call | ordinary | direct-http-effect; direct-email-effect | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-PT-001 | target-module | patch-entry | ordinary | missing-module; not-module | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-PT-001 | execute-function | patch-entry | ordinary | missing-execute; noncallable-execute; incompatible-execute | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-PT-002 | duplicate-entry | patch-entry | ordinary | duplicate-module; repeated-module-distinct-execution-key; duplicate-inline-entry | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-PT-004 | section-entry | patch-entry | ordinary | unknown-section; duplicate-section; malformed-section; entry-before-section; missing-section; malformed-module; empty-execute; invalid-execute | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-QL-002 | in-list | call | ordinary | legacy-in-list-helper | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-CR-001 | site-bound-assignment | assignment | ordinary | import-time-site-state | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-CR-003 | iteration-mutation | call | ordinary | iteration-append; iteration-remove | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-CR-004 | duplicate-key | dictionary-key | ordinary | equal-literal-key; structural-repeat | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-CR-005 | redis-flush | call | ordinary | global-redis-flush | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-CR-006 | proxy-assignment | assignment | ordinary | overwrite-local-proxy | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-CR-011 | cached-doc-mutation | mutation | ordinary | cached-attribute-write; cached-item-write; cached-delete; cached-mutator | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-CR-012 | child-form-script | call | ordinary | child-own-script | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-SEC-004 | ignored-permission | call | ordinary | permission-return-discarded | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-SEC-005 | permission-bypass | call | ordinary | permission-check-not-observed; permission-check-unproven | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-SEC-007 | test-whitelist | function | ordinary | unprotected-test-endpoint | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-SEC-015 | safe-http-side-effect | call | ordinary | safe-method-commit; safe-method-enqueue; safe-method-mail; safe-method-ddl | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-TR-004 | native-format | translation | ordinary | fstring-before-translation; percent-before-translation | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-TR-004 | upstream-format | translation | ordinary | percent-before-translation; format-before-translation | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-TR-005 | native-template | translation | ordinary | interpolated-template | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-TR-005 | upstream-template | translation | ordinary | interpolated-template; static-template | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-TR-005 | embedded-template | translation | ordinary | interpolated-template; static-template | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-RP-001 | report-label | argument | ordinary | untranslated-report-label | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-RP-002 | report-option | argument | ordinary | translated-report-option-value | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-UX-001 | native-python-message | argument | ordinary | untranslated-python-message | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-UX-001 | upstream-python-message | argument | ordinary | untranslated-python-message; untranslated-python-title; untranslated-python-concat | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-UX-001 | upstream-js-message | argument | ordinary | untranslated-js-message | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |
| FR-UX-002 | button-label | argument | ordinary | untranslated-button-label | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding |

### Correction-specific assertions

### Correction-specific acceptance subcases

**Current contract overlay:** VCP r0.4.0 and approved normative amendment supersede conflicting scoped rows only. All unaffected contracts remain normative.

All 29 obligations retained. Execute only as subcases of existing named acceptance families; no new identity. Unexecuted. The integrated owning P04–P22 specifications and P21 family matrices contain the precise assertions.

| Obligation | Requirement 1 |
| --- | --- |
| C23-A01 | inspect P17/P18/P20/P21 and package registration, remove contradictory `source.fixAll`/automatic or save-trigger registration while preserving explicit command |
| C23-A02 | only the three already equivalence-certified variants may participate, with surviving evidence, document-only atomic guard, combined prospective proof and confirmation; reject reviewed/policy/cross-file variants, stale or unsupported host |
| C23-A03 | no ordinary LSP code action kind advertising automatic Fix All; verify actual host and all existing manual Fix All cases. |
| C24-A01 | DT-001 evidence declaration, producer, renderer, serializer and provider consume canonical `candidates` only; reject `candidate_names` and both-field payloads |
| C24-A02 | retain bounded same-scope visible ranked suggestions, no suggestion required for detection, no fabricated app/site |
| C24-A03 | rederive current authorized indexed choice, never auto-select; verify separate missing-app path and DT-002/007 role and schema-specific suggestion contracts without broadening scope. |
| C25-A01 | positive fixture uses actual supported DocType asset map with owning package and exact literal |
| C25-A02 | global `app_include_js`, unrelated app, missing package/path proof, unsafe path and ambiguous/opaque origin remain excluded from executable action |
| C25-A03 | existing P18-T017/018 and HK-013 producer preserved, no changed upstream fixture. |
| C26-A01 | proven global use and exactly one intended lexical Frappe form binding, same context and exact replacement span |
| C26-A02 | zero or multiple bindings, shadowing, ambiguity, stale capture remain guidance only |
| C26-A03 | reconcile P10/P18 choice schema and native acceptance with no automatic or hardcoded frm assumption, retain CR-008 selector and nosemgrep behavior. |
| C27-A01 | native positive has direct filters array/object/options array and actual verified one-literal translator call, existing report path |
| C27-A02 | unrelated nested/sibling or indirect options, unknown effective control/runtime and invalid value semantics withhold action |
| C27-A03 | preserve original YAML and fixtures, P18-T091/092, RP-002 producer and exact label/value postcondition. |
| C28-A01 | positive native fixture has proven Frappe form handler binding, exact first raw label and untouched callbacks/groups |
| C28-A02 | bare frm spelling, unrelated/shadowed receiver, dynamic label, microtemplate and embedded UX rejected under existing rules |
| C28-A03 | preserve original upstream fixture and all message/title/concat variants; P18-T093/094 and P16 receiver cases retain identities. |
| C29-A01 | enum and exact serialization accept only canonical value with affected branch and sanitized issue |
| C29-A02 | withheld uncertain evidence, retained independent and mandatory findings, raw/evaluation counts unchanged, PARTIAL and no persistent write |
| C29-A03 | no affected candidate or known JSON no-comments does not itself yield issue; malformed/unknown enum fails validation, no raw path or traceback; P06-T34 and existing P20 issue transport cases preserved. |
| C30-A01 | confirmed real interior or EOF insertion has identical zero-width subject/primary/suppression, no fabricated adjacent span |
| C30-A02 | allow only FR-SYS-001 tagged mandatory syntax, existing source-level/EOF contracts retained, ordinary interior zero-width rejected |
| C30-A03 | strict UTF-8/code-point/UTF-16 and embedded host boundary roundtrip, reject synthetic/clamped/invalid boundary |
| C30-A04 | no suppression or mutation even with master off or unavailable comment facts, review only; existing P06-T32 and P04/P20 range/host mapping cases preserved. |
| C31-A01 | model explicit ordered directory and file resource creation under proven existing authorized ancestor, revalidate each new parent identity, no symlink/race/overwrite or recursive uncontrolled ensureDir |
| C31-A02 | preserve independent patch generator missing directory and __init__.py behavior and existing-parent diagnostic scaffold |
| C31-A03 | preflight/preview/confirmation, exclusive guards, precise partial outcome/cleanup of only owned unchanged resources, no destructive rollback or fallback |
| C31-A04 | prove actual host capabilities with real host tests; unavailable guard withholds operation without declaring feature complete; reconcile C12/P11/P17/P19/P20 and exact C18 paths. |

#### Exact manual Fix All and independent scaffold acceptance mappings

| Correction obligation | Existing family IDs | Exact added assertions / rejection variants |
|---|---|---|
| C23-A01 | P17-T59, P18-T120, P20-T21, P20-T22 | Manual-only registration, no source/save/automatic provider; actual command palette and command-only quickfix; package/extension and initialize inspection. |
| C23-A02 | P17-T59, P17-T60, P17-T61, P17-T62, P18-T120, P19-T73, P20-T25, P20-T26, P20-T27, P20-T28, P20-T29, P20-T30, P20-T31 | Three exact certified variants; immutable combined one-buffer proof, graph conflicts, budget, stale/dependency/ABA, no imports/commands, explicit preview/confirm and version race. |
| C23-A03 | P20-T21, P20-T22, P20-T80 | No source.fixAll descendants/advertisement or codeActionsOnSave, only manual command; real supported host, no fake capability. |
| C31-A01 | P17-T23, P17-T24, P17-T25, P17-T26, P19-T72, P20-T32, P20-T33, P20-T79 | Independent ordered directory/file creation, absent ancestry proof, non-null parent identity after creation, ancestor replacement/renamed parent/reparse/symlink race, another writer same-name target, no recursive mkdir or alternate unsafe write. Missing parent rejection for diagnostic unchanged. |
| C31-A02 | P11-T45, P11-T46, P18-T033, P18-T034, P18-T035, P18-T036, P18-T118, P20-T79 | Independent cases neither directory/only version absent/both present, missing initializers in existing dirs, existing patch opens only, exact already registered identity no duplicate, missing registration file, plain pre/post review, CRLF/suffix preserved, invalid/duplicate/phase mismatch stops before write; unrelated scaffolds preserved. |
| C31-A03 | P17-T27, P17-T28, P17-T29, P17-T30, P17-T31, P17-T32, P19-T65, P19-T66, P19-T67, P19-T72, P19-T74, P20-T25, P20-T26, P20-T31, P20-T32, P20-T33, P20-T38, P20-T77, P20-T79 | All-target preflight and confirmation, failure/cancel/disconnect at each op, partial write/unknown ownership, no registration before prerequisites, pending save vs saved, no replay, cleanup reverse only exact unchanged owned paths and empty dirs; external edits/new children/unknown register state retained. |
| C31-A04 | P20-T27, P20-T28, P20-T29, P20-T31, P20-T32, P20-T33, P20-T38, P20-T77, P20-T79, P20-T80 | Real installed host, local/remote and supported FS, exclusive identity and actual CAS/partial/cleanup capabilities separately verified, otherwise false and unavailable release blocker, never emulate via check-then-write. |


### Implementation scope

Implement typed action registry, local/cross-file recipes and choices, edit/command proof, complete surviving evidence and guards. No host side effects. Only three certified manual Fix All variants. Hold U01/U05/U06/U07-dependent offers until their exact contract is resolved.

1. Inspect existing symbols, consumer usages and tests in actual checkout. Preserve unrelated existing changes.
2. Select a small coherent slice; compare scope to exact allowlist below. Use existing components and preserve all other responsibilities. Implement real behavior with meaningful docstrings and comments.
3. Add corresponding positive, negative, incomplete and regression assertions from owning acceptance tables; no empty stubs or placeholder tests.
4. Run the targeted tests locally and check actual assertions and results.
5. Check the changes and test results; record remaining failures or unavailable prerequisites and continue with independent work.


### Additional regression suites (run once their nodes exist)

```bash
python -m pytest python/tests/diagnostics/test_fix_cross_file.py python/tests/diagnostics/test_fix_edits.py python/tests/diagnostics/test_fix_local.py python/tests/diagnostics/test_fix_planner.py
```



### Interfaces and algorithms

Current amended predicates and schemas control. Implement shared dependencies in their owning tasks.

#### P17-quick-fix-architecture — operative technical contract

#### 1. Scope and invariants

P03–P16 are approved. Implement one headless action planner over the final P05 `Finding`, P06 surviving evidence and policy, P04 source facts and P03 captured authorized context. P17 specifies architecture, not transformation recipes: P17-A — edit and execution lifecycle, P17-B — policy actions and disposition, and P17-C — acceptance and migration are integral. P18 assigns individual action IDs, exact provider bindings, typed parameters, proof/transform recipes and tests; P19 supplies capture/overlay/cache compatibility; P20 specifies wire and client capability contracts. P21 verifies runtime equivalence and P22 verifies proposed resource bounds. No source modifications or runtime execution in this stage.

- Preserve 86 canonical rule IDs, 127 branches, 665 named P06–P16 mandatory scenario families, all existing infrastructure obligations, and deferred-only P06-D. Actions are not diagnostics; their availability cannot change rule selection, severity, suppression, coverage or reporting.
- Never parse message/title/suggested-fix strings to identify action, target or edit. No legacy ID aliases, duplicate fixers, runtime plugin discovery or text-search fallback. No arbitrary code or command execution by planner/validation/MCP. Use exact approved evidence and fresh proof; recovered-proof findings remain valid diagnostics but cannot authorize edits before clean revalidation. Protected issues are not action targets.
- Diagnostic validity is weaker than edit validity. An upstream YAML fix or replacement metadata is a candidate, not proof of runtime equivalence. Never infer authorization, endpoint safety, migration intent, missing argument values or app ownership. Prefer guidance over unsupported edits, not an alternate implementation.
- User action selection is required even for safe local fixes. Review, resource creation, configuration and commands have stronger explicit consent. No edits at diagnosis, listing, resolving or preview. No general-purpose edit/command RPC. Neither source text, LSP diagnostics supplied by a client nor MCP data authorizes a write.

#### 2. Production ownership

| Exact path | Responsibility |
|---|---|
| `python/frappe_engine/diagnostics/fixes/__init__.py` | Package marker; no side-effect registration |
| `python/frappe_engine/diagnostics/fixes/edits.py` | Immutable neutral edit/action types, normalized ranges, conflict checks, pure application to in-memory candidate views |
| `python/frappe_engine/diagnostics/fixes/registry.py` | Immutable explicit provider declarations, closed parameter and proof requirements, `build_fix_registry` |
| `python/frappe_engine/diagnostics/fixes/planner.py` | `FixPlanner`, current finding/evidence selection, deterministic enumeration, guarded plan/preview, confirmation-bound recheck, combined plan, typed failures |
| `python/frappe_engine/diagnostics/fixes/local.py` | P18 local source transforms, inline suppression, embedded unit replacement |
| `python/frappe_engine/diagnostics/fixes/cross_file.py` | P18 related-source edits, patch scaffold/registration, policy operations and closed command intents, no I/O writes |
| `python/frappe_engine/diagnostics/context.py` | Authorized captures, same shared lookup/metadata and dependency observation ports; no independent fix analyzer |
| `python/frappe_engine/diagnostics/service.py` | Single validation service for candidate overlay checks; no edit execution |
| `python/frappe_engine/diagnostics/policy.py`, `suppression.py` | Existing policy and suppression semantics, including prospective config normalization |
| `python/frappe_engine/patches.py` | Shared P11 section-aware insertion and execution identity |
| `python/frappe_lsp/code_actions.py` | LSP action conversion, bounded authoritative result/offer references, capability enforcement and application-time recheck adapter |
| `python/lsp_server.py` | Composition/registration only, obtain captured current document and delegate |
| `typescript/src/diagnostics/actions.ts` | Host-owned action UI, confirmation, supported edit application, typed command dispatch and actual outcome reporting |
| `typescript/src/diagnostics/settings.ts` | Shared trusted workspace setting update, revisions and ack; no new config parser |
| `typescript/src/extension.ts` | Register adapter/commands and retain existing unrelated commands |
| `typescript/src/commands/scaffold_commands.ts`, `scaffold_core.ts` | P11 shared patch insertion adapter; remove duplicate insertion algorithm at coordinated cutover; retain existing UI/name/stub behavior where appropriate |
| `python/mcp_protocol.py` | Same validation findings; no write or execute tool in P17 |
| `package.json` | Only approved action registration/capability contributions where required by P20 |

No new production modules beyond prior P02 reservations. Neutral types in `edits.py` import P05 models and P04 coordinates, not service, registry or providers. Registry imports explicit declarations from local/cross_file; providers import neutral types and context read ports only; planner depends on injected registry, capture/validation port. Adapters depend on planner public contracts; no engine import of VS Code/LSP. Existing `security.py` boundary reused and strengthened for explicit write intent as a guard, not a second path resolver. P20/P24 must scope any needed shared security amendment explicitly.

#### 3. Neutral contracts

Python 3.11-compatible pseudocode; use existing P03/P04/P05/P06 types by reference. Fields below are the proposed contract, not runtime code. Canonicalized fields are immutable, tuples sorted where order is not semantic. `ActionId` is separate from `RuleId`: ASCII `frappe.fix.<lowercase-kebab-key>`; each registered provider owns exactly one ID (P18), reusable across explicitly declared rules/branches. User choice variants do not create providers. `OfferRef`/`PlanRef` opaque host-session references, not a command string or client-authored edit.

```python
class ActionRisk(Enum):
    SAFE_LOCAL = 'safe-local'  # proven equivalent, single source
    REVIEWED_EDIT = 'reviewed-edit'
    RESOURCE_EDIT = 'resource-edit'
    POLICY_CHANGE = 'policy-change'
    CONFIRMED_COMMAND = 'confirmed-command'
    GUIDANCE = 'guidance'

class ActionState(Enum):
    OFFERED = 'offered'
    NEEDS_INPUT = 'needs-input'
    UNAVAILABLE = 'unavailable'
    STALE = 'stale'
    CANCELLED = 'cancelled'
    FAILED = 'failed'

@dataclass(frozen=True, slots=True)
class EvidenceRef:
    finding: FindingKey
    branch: BranchRef
    evidence_digest: str  # canonical typed encoding, includes anchor/proof

@dataclass(frozen=True, slots=True)
class ActionSubject:
    finding: FindingKey
    evidence: tuple[EvidenceRef, ...]  # only current surviving supports

@dataclass(frozen=True, slots=True)
class ActionDeclaration:
    id: ActionId
    rules: tuple[RuleId, ...]
    branches: tuple[BranchRef, ...]  # explicit; no wildcard registration
    proof_requirements: tuple[EvidenceRequirement, ...]
    parameter_schema: ParameterSchema
    risk: ActionRisk  # minimum; never downgrade
    fix_all: bool  # default False, opt-in only after P18 proof
    provider: ActionProvider

@dataclass(frozen=True, slots=True)
class ActionRequest:
    source: CapturedSourceIdentity
    context: CapturedContextIdentity
    subjects: tuple[ActionSubject, ...]
    requested_kind: ActionRequestKind  # quickfix or document-fix-all
    capabilities: ActionCapabilities

@dataclass(frozen=True, slots=True)
class ActionOffer:
    ref: OfferRef
    action_id: ActionId
    subject: ActionSubject
    title: str
    risk: ActionRisk
    state: ActionState
    choices: tuple[ChoiceDescriptor, ...]
    reason: ActionReason | None
    preferred: bool

@dataclass(frozen=True, slots=True)
class ActionPlan:
    ref: PlanRef
    action_ids: tuple[ActionId, ...]
    subjects: tuple[ActionSubject, ...]
    context: CapturedContextIdentity
    dependencies: tuple[DependencyObservation, ...]
    payload: ActionPayload  # union in P17-A
    risk: ActionRisk
    postconditions: tuple[Postcondition, ...]
    digest: str

class FixPlanner:
    def offer(self, request: ActionRequest, *, cancellation: CancellationToken) -> OfferResult: ...
    def plan(self, offer: OfferRef, choices: ActionChoices, *, cancellation: CancellationToken) -> PlanResult: ...
    def plan_fix_all(self, request: ActionRequest, *, cancellation: CancellationToken) -> PlanResult: ...
    def recheck(self, plan: ActionPlan, *, cancellation: CancellationToken) -> RecheckResult: ...
```

`EvidenceRequirement` specifies exact allowed branch + kind and a tagged selector: ordinary exact reason, or syntax-guidance exact allowed (parser, error_kind) pair for the specific FR-SYS-001 branch in P05; named required field specs of P05 (including approved extensions); all-of requirements on **one coherent evidence occurrence**, or explicitly declared compatible multi-evidence group with same subject/revision. No stitching partial fields from unrelated branches or suppressed evidence. `ParameterSchema` is closed ordered typed fields with required/optional, bounds and choice validators; supported input categories are verified indexed candidate identity, enumerated selection, explicit bounded text (e.g. suppression reason), typed scalar and provider-specific structured selections defined in P18. Never take raw edit spans, executable strings, filesystem paths or arbitrary JSON from choice values. Candidate identity is server-owned from current lookup, rechecked on use. `ActionProvider` pure `offer(input: ActionInput, /) -> tuple[ProviderOffer, ...]` and `plan(input: ActionInput, choices: ActionChoices, /) -> ProviderPlanResult`; `ActionInput` is read-only captured subject/evidence, shared context and cancellation. `ProviderOffer` is neutral variant key + choices + label + risk floor + proof status; `ProviderPlanResult` returns typed payload/postconditions or reason, not host refs. Planner assigns refs and validates. `OfferResult` and `PlanResult` contain explicit status, immutable offers or one plan, sanitized reason, no exceptions/raw source on failure. `RecheckResult` only `current`, `stale`, `cancelled`, `unavailable`, `failed`; never returns a changed plan silently. `ActionCapabilities` captures verified host ability to preview, select, version-check edits, exclusively create, update specified configuration scope, dispatch confirmed command and report outcomes; absent capability denies affected action, not fallback.

`ActionReason` closed codes: `no-current-finding`, `suppressed-or-disabled`, `protected-issue`, `recovered-source`, `unknown-proof`, `invalid-evidence`, `unknown-version-contract`, `invalid-choice`, `no-safe-transform`, `ambiguous-target`, `unauthorized-target`, `read-only-target`, `unsupported-capability`, `invalid-policy`, `stale-source`, `stale-context`, `stale-policy`, `stale-dependency`, `conflicting-edits`, `failed-postcondition`, `budget-exceeded`, `cancelled`, `internal-failure`. Guide with sanitized user-facing text; no arbitrary exception detail. No diagnostics created for action failures.

##### 3.1 Supporting type definitions and ownership

Use `edits.py` for neutral records below. `registry.py` owns the declaration/lookup behavior; `planner.py` owns references and lifetime. `ActionId = str`, `OfferRef = str`, `PlanRef = str` with validated host-session opaque unguessable references (not hashes that can be forged from source). `ActionRequestKind` is `quickfix` or `document-fix-all`. The trusted adapter constructs `ActionRequest`; an untrusted wire object never directly instantiates it. P20 assigns exact wire shapes without broadening values.

```python
class ChoiceKind(Enum):
    INDEXED = 'indexed'
    ENUM = 'enum'
    TEXT = 'text'
    INTEGER = 'integer'
    BOOLEAN = 'boolean'
    STRUCTURED = 'structured'  # P18 explicitly registered closed record schema only

@dataclass(frozen=True, slots=True)
class ParameterField:
    name: str
    kind: ChoiceKind
    required: bool
    allowed_values: tuple[str, ...]  # ENUM only
    min_value: int | None
    max_value: int | None  # TEXT code-point length; INTEGER numeric bound
    record_schema: str | None  # STRUCTURED: exact registered P18 schema identity

@dataclass(frozen=True, slots=True)
class ParameterSchema:
    fields: tuple[ParameterField, ...]

@dataclass(frozen=True, slots=True)
class ChoiceOption:
    id: str  # opaque indexed candidate handle, or exact enumerated value
    label: str

@dataclass(frozen=True, slots=True)
class ChoiceDescriptor:
    field: ParameterField
    options: tuple[ChoiceOption, ...]
    truncated: bool

@dataclass(frozen=True, slots=True)
class ChoiceValue:
    name: str
    value: str | int | bool | StructuredChoice  # closed P18 record union

ActionChoices = tuple[ChoiceValue, ...]

@dataclass(frozen=True, slots=True)
class EvidenceRequirement:
    branch: BranchRef
    kind: SubjectKind
    reasons: tuple[str, ...]  # exact codes for ordinary selector; empty for syntax selector
    selector: Literal["ordinary", "syntax-guidance"]
    syntax_pairs: tuple[tuple[str, str], ...]  # exact P05 (parser, error_kind) pairs; empty for ordinary
    fields: tuple[FieldSpec, ...]  # P05 schema subset, required for this provider

@dataclass(frozen=True, slots=True)
class ActionCapabilities:
    preview: bool
    choose: bool
    guarded_buffer_edit: bool
    guarded_create: bool
    guarded_directory_create: bool  # independent C31 only
    guarded_scaffold_disk_update: bool  # independent C31 only
    guarded_scaffold_cleanup: bool  # independent C31 only
    guarded_workspace_settings_update: bool
    report_partial_application: bool
    confirmed_argv_dispatch: bool
    navigation: bool

@dataclass(frozen=True, slots=True)
class ActionInput:
    finding: Finding
    selected_evidence: tuple[Evidence, ...]
    context: AnalysisContext  # P03/P04 read-only context; actual type reused
    capabilities: ActionCapabilities
    cancellation: CancellationToken

@dataclass(frozen=True, slots=True)
class ProviderOffer:
    variant: str  # provider-owned closed key, validated P18
    title: str
    risk: ActionRisk
    choices: tuple[ChoiceDescriptor, ...]
    state: ActionState
    reason: ActionReason | None

@dataclass(frozen=True, slots=True)
class ProviderPlanResult:
    payload: ActionPayload | None
    postconditions: tuple[Postcondition, ...]
    reason: ActionReason | None

@dataclass(frozen=True, slots=True)
class OfferResult:
    state: ActionState
    offers: tuple[ActionOffer, ...]
    reason: ActionReason | None

class PlanStatus(Enum):
    READY = 'ready'
    UNAVAILABLE = 'unavailable'
    STALE = 'stale'
    CANCELLED = 'cancelled'
    FAILED = 'failed'

@dataclass(frozen=True, slots=True)
class PlanResult:
    status: PlanStatus
    plan: ActionPlan | None
    reason: ActionReason | None
    skipped: tuple[SkippedAction, ...]  # only document Fix All

@dataclass(frozen=True, slots=True)
class SkippedAction:
    finding: FindingKey
    action_id: ActionId | None
    reason: ActionReason

@dataclass(frozen=True, slots=True)
class RecheckResult:
    status: RecheckStatus  # current/stale/cancelled/unavailable/failed
    reason: ActionReason | None
```

`EvidenceRequirement` tuple is an OR of complete alternative requirements by default (each one matches a single evidence record); a provider that needs several supports declares an explicit ordered all-of compatible group in P18, not accidental cross-product. `ProviderOffer.variant` and selection context are retained in server-side offer records, not trusted client input. `ActionOffer` title is presentation; `preferred` is planner-calculated, never provider-controlled. Reject duplicate choice fields, unexpected/missing required fields, bool-as-int and invalid bounded text; indexed choices resolve only inside originating offer. Structured choices have no free-form dictionaries or source snippets, their exact schemas are required in P18 before registration. `ProviderPlanResult` payload present iff reason absent, postconditions only with payload; `PlanResult.plan` present iff READY, cancelled/stale/failed/unavailable never carry an executable plan. OfferResult OFFERED may contain zero offers (no applicable provider) with explicit reason, all states other than OFFERED/NEEDS_INPUT contain no executable offer. `GuidancePlan` may be ready without a source write; host renders only. No `ActionInput` or callable crosses protocol or persistent cache. References remain host-session scoped, and actual authorization and proof rechecked regardless of reference secrecy. P17-A defines payload tags; P17-B defines policy operation tags; exact P18 action fields must follow this type model rather than create competing contracts.

#### 4. Registration and selection

`build_fix_registry(rule_registry)` imports explicit declarations in deterministic order, validates uniqueness, canonical ID/branch ownership, schema compatibility and callable signatures by construction (no reflection-based discovery), risk floor, and Fix All constraint. Mandatory syntax and protected outcomes cannot register suppress/disable or automatic source corrections. Generic policy actions use one provider per operation with explicit ordinary-rule applicability derived once from immutable catalogue; not 85 implementations. P18 ledger accounts for every rule, including no-action/guidance dispositions, with original F049–F061 requirements reconciled in P17-B. Unknown ID/branch, duplicate provider, invalid evidence reference or unsafe Fix All declaration fails construction; no fallback registry.

1. Adapter obtains authoritative current result for active document and capture context, including policy generation. Validate incoming diagnostics against server-side result handle and finding key; filter by actual selected range/kind. Never trust client-supplied message/code/range alone. Missing/stale/forged handle yields no edit; refresh validation, ask user to reopen menu, no fuzzy relocation.
2. Acquire read-only authorized capture; compare current source identity, context, applicable policy and dependencies to result. Require complete relevant proof, reliable clean syntax for executable actions, exact unit mapping and no unresolved relevant prerequisites. A partial overall result can offer guidance; executable plan permitted only when required capabilities and affected validation closure are proven complete under P17-A, never merely because unrelated finding survived.
3. Intersect declarations with surviving evidence; evaluate exact provider requirements once per coherent occurrence; use P06 suppression and branch selection only once in validation, not independent rule dispatch. An upstream-only action cannot consume suppressed upstream evidence. Shared action may use surviving native proof only if explicitly registered for it. Distinct semantic discriminator (message title vs body, parameter occurrence) retained.
4. Enumerate valid choices via bounded shared indexes (no per-finding workspace scan); explicit choice when multiple. Same provider + finding + proof-compatible variant + canonical choice key coalesced, not by title or range. Evidence digest includes branch, subject/primary/suppression spans, discriminator, origin, fields and related authorized identities in P05 order. Different action risk or payload not conflated. Use canonical serialization with type tags and SHA-256, not Python hash or message. Stable sort by finding key, risk class, action ID, variant and choice identity. At most one preferred offer per finding, only a unique proven SAFE_LOCAL plan; no preference on behavior-changing, configuration, command or ambiguous alternatives. Guidance not executable.
5. Offer references are scoped to host session/current source/result; bounded in-memory retention only, evict on affected policy/source/context change, close/restart/cancel; no persistence or reusable approval token. On plan resolution recapture and revalidate exact evidence; every choice is rechecked. If evidence changed, return stale; do not silently rebase. If multiple valid choices, no auto-select first. Preview is inert. P17-A final check binds exact plan digest and all target revisions to consent.

#### 5. Scale and ownership handoff

Reuse prepared parser facts, memoized lookups, existing app/site identity and negative dependencies. Lazy offer enumeration for selected findings only; no edit generation for all workspace results on publication. Proposed bounds subject to P22: 64 selected findings per ordinary request, 20 candidates per provider, 100 findings per document Fix All, 256 text replacements per plan, 8 file targets, 2 MiB aggregate candidate text, 256 outstanding offer/plan references per host session (LRU with invalidation, no persisted text). Existing lower source/config/analysis limits always apply. Reject an over-bound combined plan (no silent truncation of edits); explicit limited suggestion list may omit additional choices with a visible truncation reason, never auto-select. Cancel at capture, per candidate/provider, before/after overlay validation and before handoff; no partially computed executable result. Cache only complete ordinary validation, never hypothetical edits, action refs or confirmations. Unrelated policy updates preserve current unaffected offers if dependency/currentness gate passes; site/app/registry relevant changes invalidate. P19/P20 specify concrete identities, generation, host lifecycle and wire transport. P22 verifies bounds, not performance claims. P23/P24 consolidate accepted normative content only; exclude internal review history. Stop at P17 approval.


#### Exact evidence selection refinement

Each ordinary selector binds a single canonical BranchRef, SubjectKind and the explicit reason set for that branch; declaration validation rejects impossible pairs. `syntax-guidance` is a distinct tagged selector, permitted only for `frappe.fix.review-finding` on the four FR-SYS-001 branches. It requires exact parser/error_kind fields validated by the approved parser contract, no ordinary reason field, and cannot authorize mutation or suppression. No wildcard reason, inferred reason from message, or cross-record proof assembly. Complete branch enums still require C05 closure.

##### C06/C07 selector validation refinement

Ordinary selectors require a nonempty closed `reasons` tuple for that single branch and an empty `syntax_pairs` tuple. Syntax-guidance selectors require empty reasons, a nonempty exact `syntax_pairs` tuple from the P05 system refinement and kind `syntax-region`; only `frappe.fix.review-finding` may use them, with `CONFIRMED_SYNTAX`. Compare full pairs, never independent parser/error-kind sets or wildcard reason. Registry rejects duplicate, unknown, impossible or cross-tag selectors and mutation providers bound to mandatory syntax. Protected issues have no branch and no provider. Guidance does not acquire executable capability and may render sanitized text without navigation. Generic ordinary allocations are derived by enumerating finalized manifest rows and their explicit reasons; no runtime wildcard or treating this partial review as a complete registry. No change to P20 manual-only Fix All scope; C23 remains separately proposed.

#### CR22 — C23 registry gate

Manual document command only, no source-action registration. fix_all=True only exact equivalence-certified SAFE_LOCAL variant of replace-compatible-api, replace-compatible-hook or rename-keyword as P17-A CR22; all 52 others false, no imports, no automatic execution.

#### P17-A-edit-planning-and-execution — operative technical contract

#### 1. Payload contracts

The closed neutral union in `python/frappe_engine/diagnostics/fixes/edits.py` contains `SourceEditPlan`, `PolicyChangePlan`, `CommandIntent`, `GuidancePlan`. No arbitrary command names, scripts, LSP structures or provider callbacks in payloads. Types below are Python 3.11 pseudocode.

```python
@dataclass(frozen=True, slots=True)
class TextReplacement:
    span: SourceSpan  # half-open Unicode code point offsets in captured root
    expected_text: str
    replacement: str

@dataclass(frozen=True, slots=True)
class ExistingFileEdit:
    source: CapturedSourceIdentity
    raw_revision: RawRevision  # exact bytes for disk; buffer version + digest for editor
    replacements: tuple[TextReplacement, ...]

@dataclass(frozen=True, slots=True)
class CreateFileEdit:
    authorized_path: str
    parent_identity: ParentIdentity
    absence_observation: DependencyObservation
    contents: str  # explicit UTF-8 new file

@dataclass(frozen=True, slots=True)
class SourceEditPlan:
    existing: tuple[ExistingFileEdit, ...]
    creates: tuple[CreateFileEdit, ...]

@dataclass(frozen=True, slots=True)
class PolicyChangePlan:
    target: PolicyTarget
    raw_revision: RawRevision
    operation: PolicyOperation
    expected_effect: PolicyEffect
    repository_edit: SourceEditPlan | None

@dataclass(frozen=True, slots=True)
class InstallAppIntent:
    bench_identity: BenchIdentity
    site: str
    app: str
    membership_observation: DependencyObservation

@dataclass(frozen=True, slots=True)
class CommandIntent:
    install_app: InstallAppIntent  # only approved diagnostic execution intent

@dataclass(frozen=True, slots=True)
class GuidancePlan:
    reason: ActionReason | None
    text: str  # bounded, sanitized, static or structured evidence template
    locations: tuple[LocatedSpan, ...]

ActionPayload = SourceEditPlan | PolicyChangePlan | CommandIntent | GuidancePlan
```

`RawRevision` discriminated buffer `(document instance, editor version, exact text digest)` vs disk `(canonical file identity, byte digest, encoding/newline facts)` vs host configuration `(scope, exact accepted raw value digest, revision/ack generation)`; policy creation uses a verified absent observation. Metadata identities and exact serialization are P19/P20 contracts, not duplicated snapshot infrastructure. `ParentIdentity` records canonical parent, authorized root and filesystem identity where available; no creation under an unverified parent. No rename/delete/overwrite resources in P17. Directory creation not authorized by diagnostic fixes; when required package parents are absent, guidance, not a guessed directory tree. Existing independent scaffolding retains explicitly selected directory creation subject to its own workflow; only its registration parser is migrated here. All paths derived from verified metadata and current source, not choice text; reject empty roots, unsupported schemes, symlink escapes, denylisted lexical or resolved paths and unauthorized target even if source is authorized. Reuse `security.py::validated_path` with nonempty trusted normalized roots, additional current write/trust checks in host, not relaxed read authorization. Path validation is not a filesystem lock; if current parent/target cannot be enforced at application, do not offer resource edit. Denied paths never appear in related location or error detail.

`Postcondition` closed typed records: `TargetFindingRemoved` (original finding/subject mapped through edit), `NoNewSyntax`, `NoNewUnrelatedFindings` (affected evaluated rules), `RequiredSemanticProof` (provider-specific P18 guard), `PolicyEffectVerified`, `ResourceAbsentThenCreated`, `RegistrationIdentityPreserved`. P18 may refine explicit provider-specific postconditions, not arbitrary executable callbacks in plans. Commands have verified prerequisites and explicit outcome refresh rather than speculative source postconditions. `PolicyEffect` captures intended scope, inherited policy, ordinary-rule effective change and impacted candidates, not raw secrets. Preview shows diff, file count/paths, risk, selected alternatives, affected scope, no unsupported claim of semantic safety.

#### 2. Pure planning pipeline

1. Resolve `OfferRef` in authoritative session; reject replay after close, stale invalidation, expiration/eviction or mismatched scope. Validate closed choices. Reacquire exact source, live buffer first, through P03 context; never treat editor-supplied content as authority for another target. Validate all required proof and metadata revision against current surviving finding; stale means no implicit relocation or substitute action. Acquire only necessary related targets and negative observations through existing read ports. New target must be proven absent, not unreadable, unsaved or unindexed. Observe relevant dependency keys including missing targets, policy files and site membership.
2. Provider proposes inert normalized replacements. All spans are root P04 code-point half-open ranges, checked against exact captured source and expected old substring. For embedded JS, use verified unit map; plan edits over decoded unit then re-encode the entire containing JSON string token when direct mapping cannot preserve escapes, preserving decoded unchanged text and other members. Require exact round-trip decoded result, strict host JSON and valid embedded JS; no cross-unit edits or inline JSON comments. Do not normalize unrelated indentation, line endings, encoding, BOM or trailing newline. Unrepresentable original encoding, lossy capture or incomplete unit denies edit. Insertions have empty expected text; validate anchor and whole source revision, not just empty match. No regex relocation by message or line text.
3. Canonicalize targets by path plus identity; reject duplicate aliases, inconsistent revisions, protected targets and unrepresentable spans. Sort replacements by `(start,end,replacement)` per target; identical complete operations dedup; conflict if nonidentical nonempty intervals overlap, multiple distinct insertions at same offset, or insertion touches/inside replacement interval (conservative including endpoints). Disjoint adjacent nonempty replacements allowed; provider must combine intended same-point insertions into one ordered replacement before returning. No order-dependent result. Apply in descending offset order to captured immutable text; compare expected substring first. Creates are unique, cannot also edit same path, no overwrite/ignore-if-exists. All targets validated before any handoff. No merge of command/policy/resource into document Fix All.
4. Validate candidate in request-local overlay of all affected files using **same** source parser/facts, rule service, registry and policy (prospective policy for policy edit). Overlay is internal trusted context port, not a second public `validate` entry or a user-supplied arbitrary filesystem override. P19 defines coherent overlay capture and dependency mapping; do not persist hypothetical result, mutate live index or publish candidate findings. Schema/hooks/patch/related metadata use consistent prospective view for affected closure, not stale merged metadata. If shared services cannot establish that closure, no executable action. For local edits compare original and prospective results using deterministic offset map for unchanged regions and provider declared target mapping for replaced subjects; require target addressed, no new syntax, no new unrelated evaluated finding; unexplained removed unrelated finding or new/changed incomplete coverage denies edit unless explicit reviewed intended change is declared and proven (policy intentionally changes scope). Related-source diagnostics evaluated where actually affected, bounded by P17 limits. Do not treat disappearance of diagnostic due to disabled policy, changed path or partial coverage as a source fix. Existing unrelated known findings allowed only if preserved; no global 'clean' claim.
5. Seal immutable plan and digest over action IDs, subject/evidence, context/dependencies, risk, exact target revisions, sorted edits/creates, choices represented by resulting payload and postconditions. Return inert preview or typed no-action. No read/write side effects beyond authorized captures. Use session-local reference and consume once on successful handoff; explicit user selection/confirmation binds digest, no cached approval for a changed plan. Cancel invalidates pending plan and releases view.

#### 3. Host execution and concurrency

The LSP adapter resolves authoritative offers; `typescript/src/diagnostics/actions.ts` performs only host-selected operations. Proposed application flow: list → select choice → plan → preview → confirm if required → recheck → apply or dispatch → report → refresh. P20 must pin exact wire methods and existing VS Code/pygls capability support. Offer code action with inert reference; no unconditional `WorkspaceEdit.changes` emitted from list. For execution use one guarded host command workflow, including SAFE_LOCAL, to enforce final freshness. No generic command dispatch from server-provided strings. A direct LSP edit is not an alternate path around confirmation; proposed contract requires guarded application adapter for all executable offers. If host cannot enforce required semantics, guidance only, not fallback edit.

| Risk | Required interaction |
|---|---|
| SAFE_LOCAL | Explicit action selection; no extra modal only if unique, verified equivalent, single current source and no resource/policy effects |
| REVIEWED_EDIT | Preview exact diff and affected behavior, explicit confirmation of sealed plan |
| RESOURCE_EDIT | Preview all targets, create path and exclusive-create proof, explicit confirmation |
| POLICY_CHANGE | Explicit scope/target, prospective effective policy, affected scope and reason where applicable, confirmation |
| CONFIRMED_COMMAND | Show exact bench/site/app and argv, consequence and operation context, explicit confirmation immediately before dispatch |
| GUIDANCE | Show reason and authorized navigation only; no application capability |

Before apply recheck same plan digest, source and all related buffer/disk revisions, existence/parent identity, raw config revisions, captured site/registry/metadata/policy generation, relevant dependency observations, workspace trust and write rights; recheck after user interaction and immediately before handoff. Compare actual document versions rather than current display ranges. Plan A→B→A source or policy transitions invalidate by generation, even if text returns to original. Unrelated app updates do not stale plan without effective dependency change. New plan after stale requires new user selection/confirmation. Serial host in-flight application per overlapping canonical target/scope; no lock held over UI wait. Disjoint work can proceed only with independent dependencies. Release on cancellation/failure/disposal. Repeated click/duplicate invocation cannot execute same plan twice.

Prefer version-checked `TextDocumentEdit` semantics for open buffers; unopened existing files must first become verified authoritative versioned editor targets or supported equivalent compare-and-apply operation. No unversioned write based on a stale disk digest. If opening changes source identity relative to preview, recapture/replan and re-confirm. Check exact UTF-16 or negotiated LSP position conversion via source map; no code-point to UTF-16 assumption. Resource create must enforce absent-at-apply (no overwrite, no ignoreIfExists); combined create/edit needs host capability for ordering and failure handling. P20 verifies actual host version-check support; public VS Code `WorkspaceEdit` APIs alone do not guarantee compare-and-swap or multi-file atomicity. Do not assert atomicity or use a check-then-unconditional-write as equivalent. If host cannot enforce required versioned edit/create and trustworthy failure behavior, withhold affected action. Configuration host API similarly needs verified scope and revision guard; if concurrent external update cannot be protected, withhold programmatic write or offer open-settings guidance, not blind `update`.

Apply accepted edits through supported client workflow only, never Python writes. Multi-target plan must reject known conflicts before applying; for clients with no atomic/transactional guarantee, allow only if all per-target guards enforceable and reviewed partial outcome handling is supported; otherwise no action. No automatic rollback by rewriting saved source or replaying inverse edits over user changes. A partial resource/multifile application is explicit `partial` outcome with verified affected targets, no success claim; preserve user changes and guide manual reconciliation. Do not retry automatically. Host reports `applied`, `not-applied`, `partial`, `unknown`, `cancelled`, or `failed`; after dispatch or apply begins cancellation cannot claim no effect. Inspect observed source state where authorized, invalidate affected results, notify user honestly. No background task or automatic retry. Post-edit validation uses normal P03/P19 service with actual new source and dependency view, not hypothetical plan; schedule affected open docs and dependent sources only. Never force save, run migration or hide residual findings. `applied` means host confirmed edit; not proof of runtime correctness. Actual validation can remain partial or report surviving/new errors; surface them normally, no second edit automatically.

#### 4. Document Fix All

One explicit user-invoked document-scope command `frappe-vscode.fixAllDiagnostics`, through P20 planFixAll; never register or advertise `source.fixAll` (including descendants), workspace Fix All, or on-save/unattended execution. P18 must opt in provider per concrete safe variant with equivalent semantics, exact proof, complete relevant coverage, single current source and no choices. No reviewed change, security/transaction/exposure effect, migration, cross-file/import into another file, suppression, configuration, resource create, command or guidance. No speculative type or argument insertion. Import insertion is excluded from manual Fix All (P18-T120); ordinary individual reviewed actions retain their own approved import guards. At most one eligible unambiguous safe preferred action per finding; ambiguous alternatives skipped with reason. Obtain offers against same original capture, normalize exact operations, dedup identical edits, build overlap graph by sorted interval sweep, exclude all conflicting proposals (including transitive conflicts) with explicit skipped reason. Do not greedily select by severity. Rebuild merged plan from surviving independent proposals; validate combined candidate once for all target postconditions, preserving skipped findings. Failure of combined check denies entire plan, no sequential reapplication or fallback. Show count of selected/fixed/skipped and preview; explicit user applies; no iterative auto-run. Limits P17. Over budget reject, not partially apply a hidden subset. Recheck combined digest/context immediately before apply; stale any target invalidates entire plan. No automatic fix-all for recovered or incomplete relevant analysis.

#### 5. Command intent and patch scaffolding

F051 install-app only: provider requires exact DT-001 `NOT_INSTALLED` proof, verified active site, indexed app, authorized bench and proven not installed. No command for missing/unresolved app, typo candidate or unknown site. Host derives `bench --site <site> install-app <app>` from trusted bench executable and closed args `('--site', site, 'install-app', app)`; user chooses site/app only among verified identities, no arbitrary string or shell fragments, no environment/working directory from source. P20 verifies supported argv execution in correct host/bench, exit status and cancellation reporting. Reuse existing bench context, not unrestricted terminal dispatch; `bench_terminal_core.ts::dispatchTerminalCommand` currently has timed `sendText` fallback, which is not authorized for diagnostic execution. Do not pass a command to a shell when safe argv dispatch unavailable; show exact guidance. No auto install, migrate, export or destructive commands. No mixed edit+command plan, no auto retry; revalidate membership at dispatch, report actual completion/unknown and refresh targeted app/site context only after observed outcome. P18 defines exact action input and validation. No new MCP execution ability.

Patch resource action uses P11 `PatchLookup` and insertion planner, exclusive create of authorized missing Python file under verified existing package, safe `execute()` stub only; does not execute patch or register automatically for an already registered missing module. Unregistered patch action requires developer-selected execution phase and exact registration identity, uses same parser; no unconditional EOF insertion, no `ignore_if_exists`. P11 standalone `newPatchCommand` already selects phase but writes directly and uses duplicate TypeScript insertion parser; P18/P20 coordinate shared planning/guard adapter, keep independent scaffold UI and nonpatch commands; never create or overwrite unrelated files through diagnostic workflow.


Use `not-applied` for a proven rejection with closed ActionReason (e.g. stale-source or unauthorized-target). `cancelled` is legal only before dispatch or where no mutation is proven; uncertain post-dispatch outcome is `unknown`, not cancelled. P20 ApplicationReceipt is the only wire outcome vocabulary. No aliases.

#### 1. C23 — one explicit manual document command

Source conflict: P17-A §4 starts with `source.fixAll` family; P20-B §2 and P20-T22 explicitly require `frappe-vscode.fixAllDiagnostics` and no source.fixAll on-save registration. Original package.json contributes `frappe-vscode.newPatch` but not the proposed diagnostics Fix All command; extension.ts registers existing patch command; original lsp_server.py lines 1722–1965 advertises QuickFix results and a textDocument/codeAction handler, not source.fixAll. Therefore this is correction of a planned registration, not a claim that a production Fix All registration already exists.

Replace the first sentence of P17-A §4 with: “One explicit user-invoked document-scope command `frappe-vscode.fixAllDiagnostics`, through P20 planFixAll; never register or advertise `source.fixAll` (including descendants), workspace Fix All, or on-save/unattended execution.” All following P17 overlap, budget, preview, semantic and recheck rules remain in force, with P18-T120's import exclusion stronger than P17 generic same-file import allowance. No provider may add import insertion to manual Fix All. The ordinary `quickfix` listing remains independent and command-only; no edit or write via LSP `executeCommand`, no standard `codeAction/resolve` write/plan route. Filter `context.only`: accept quickfix-compatible ordinary requests, return no Fix All offer for `source.fixAll`, `source.fixAll.frappe`, `source` or save action requests; no source action family advertisement in initialize capabilities, VS Code registerCodeActionsProvider metadata, configuration defaults, command activation or save listeners. Do not remove unrelated commands or user settings. Explicit command contributes one palette entry in package.json and one extension.ts registration through existing lifecycle. Same P20 `frappe/diagnostics/planFixAll` input: session, active authorized URI, document_instance, document_version, text_digest; no provider IDs or edit payload in command arguments. Direct invocation or supplied JSON cannot pre-confirm; authoritative active document and explicit preview/modal confirmation required. No MCP mutating Fix All tool. Ordinary Automatic codeAction trigger may list ordinary bounded quickfix offers only; no planning, confirmation or mutation.

##### Exact certified subset (unchanged selectors and action identities)

| Provider | Exact branch/reason alternatives | Additional required proof |
|---|---|---|
| frappe.fix.replace-compatible-api | FR-API-001/python-api, javascript-api = unavailable-version; FR-API-002/python-api, javascript-api = deprecated-api | CR12 exact declared available replacement; same receiver, binding, defaults, effects, return/exceptions/coercion; only terminal token, no imports or namespace change. |
| frappe.fix.replace-compatible-hook | FR-HK-012/deprecated-hook = deprecated-hook or deprecated-event; FR-API-001/hook-event = unavailable-version | CR11 exact available replacement in same registry domain, certified equivalent invocation/registration/timing, no reference collision, alias ambiguity or opaque mutation; only exact token. |
| frappe.fix.rename-keyword | FR-API-003/python-keyword = deprecated-keyword | CR12 exact explicit keyword and value spans, registry-declared replacement, equivalent binding/defaults/behavior, no collision or unknown expansion; replace name only. |

`fix_all=True` remains allowed ONLY on the already approved equivalence-certified SAFE_LOCAL variant of these three providers; never infer eligibility from risk or canonical ID alone. All other 52 providers remain ineligible. No change to P18 specific evidence/choice contracts, 127 branch schemas or eight shared operations. Build registry rejects other declarations (`invalid-evidence`/construction failure according to P17 construction contract), not a fallback. At request: capture one current authoritative result with exact surviving evidence, complete applicable proof, current registry/site/policy and same source. No recovered/unknown target, choices, commands, policy, resource, import, security/transaction/exposure-changing or cross-file variants. One unambiguous eligible preferred proposal per finding; skip ambiguous/unsupported findings with closed reason. No external selection of provider by message text. Bound at 100 findings, 256 replacements, one existing active buffer, aggregate 2 MiB and stricter existing limits. Over-bound combined request reject, not truncate. Normalize same original offsets and expected substrings; dedup identical complete edits, build overlap graph with P17 insertion-endpoint conflicts, skip all nodes of conflicting connected components with `conflicting-edits`. No severity-based winner. Build one combined candidate and prove all addressed findings removed and skipped/unrelated results preserved, no new syntax/findings/incomplete relevant coverage; complete P19 affected consumer proof (not just one file). Combined failure rejects entire plan; no serial fallback or hidden subset. Preview count selected/eligible/skipped + reason, diff and impact; confirm exact digest, recheck all dependencies and version, one-use P20 ticket. Actual visible-buffer guarded edit in one undo unit, no autosave, no await between final synchronous check and host call; stale/unsupported/cancelled deny before dispatch; post-dispatch unknown/partial reconcile actual outcome, no retry or auto-run. If no independent eligible edit remains, guidance/no plan; no empty application. This resolves C23 without claiming any equivalence certificate or host guard was executed.

#### CR22 — C31 independent plan type and application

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

Neutral types in existing P17 edits.py and planner.py; wire views in existing P20 adapter. This is design notation, not implementation. Immutable closed nested record `ScaffoldOperations` within the existing C12 purpose-specific plan, replacing its independent file-only target list at integration; ordinary SourceEditPlan untouched. P20-B CR22 binds exact recovered C12 outer purpose and wire; action_ids absent, not empty. Use independent ordered resource plan, not ordinary SourceEditPlan or fabricated finding. Existing plan lifecycle retained. `operations` is an ordered tuple of the following tagged records (only keys listed); operation IDs are plan-local consecutive integers starting at 1, no arbitrary client input. URI canonical authorized source target derived from captured catalogue; no untrusted path. `Identity` = non-null host-proven `{device:string,inode:string}` or actual supported equivalent stable platform identity encoded as the same verified canonical identity domain, not a fabricated inode; if host cannot prove this exact identity representation then capability false until explicit integration design approval. Parent ref is a closed union:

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

Exact application capabilities, partial receipt and safe conditional compensation are P20-B CR22. No ordinary diagnostic directory/delete/rename authority.

#### P17-B-action-policy-and-disposition — operative technical contract

#### 1. Policy operation contracts

`PolicyTarget` is a closed tagged union: `WorkspaceGlobal`, `WorkspaceApp(app_identity)`, `WorkspaceSiteApp(site_identity, app_identity)`, `RepositoryApp(app_root_identity)`. Workspace targets refer to the trusted current host configuration scope, not arbitrary settings URI, user profile or caller-selected remote host. `WorkspaceSite(site_identity)` may be read for previews; P06-C actions target site-app explicitly, no broad site write introduced. `PolicyOperation` variants:

| Operation | Payload and effect |
|---|---|
| `suppress-file` | Exact owning-app-relative pattern, canonical rule, nonempty user reason; chosen workspace app/site-app or explicitly selected repository target |
| `suppress-app` | Pattern `**`, canonical rule, nonempty user reason; same target selection |
| `disable-global-rule` | Set only global `rules[id].enabled=false`; never master `enabled` |
| `set-app-rule-severity` | Explicit `error`, `warning`, `info` for canonical rule; workspace app default, explicit site-app or repository choice |
| `reset-app-override` | Remove selected workspace app entry or specific selected rule override; site-app only if explicitly chosen; never edit repository or remove inherited suppressions |
| `open-app-config` | Guidance/navigation to exact authorized app policy or explicit creation preview; no implicit file creation |

Occurrence suppression is a source edit provider, not policy operation. `PolicyChangePlan` holds only validated operation parameters, intended exact target, raw snapshot revision and preview; repository operations carry strict JSON `SourceEditPlan`. Host config change uses accepted settings schema from P06 (five settings), one scoped property delta, no generic `set key value` intent. P18 assigns exact field update and validation functions. Do not permit additional actions such as global severity-map rewrite or arbitrary site-wide deletion by implication.

##### Resolution and preview

1. Current ordinary finding, authorized owning source, known scope and root required for file/app actions; pathless snippets and unverified context never authorize edits. `FR-SYS-001` and protected outcomes unavailable. Current source's app is policy owner even if finding relates to another app's function or DocType. Existing read-only vendor root blocks repository edits; local workspace override only when user selects it and host guard supports it, never fallback after failed repository edit. Global rule disable allowed only at explicit user-selected workspace target, with scope warning. No implicit global user setting write.
2. Apply operation to exact chosen layer's raw accepted snapshot in memory; preserve unrelated properties, explicit inherited reset semantics and ordering/formatting where safe. Strict repository JSON (UTF-8, no BOM, no comments/duplicates, closed schema and limits) is parsed using shared policy parser; invalid/unreadable/untrusted existing policy is not absent, do not overwrite. New file requires verified absent observation and exclusive creation. Read saved repository policy as P06 requires. If unsaved open policy buffer differs from saved file, decline tracked edit until user resolves it. For repository edits existing file may be modified as a guarded buffer, but effective policy only changes when saved by user; report pending-save, never force save or claim active suppression early.
3. Construct exact path pattern from known canonical ownership and normalized relative path, validate grammar; no escaping scheme for `*` or `?` invented (if filename cannot be represented literally, no exact-file action). `**` applies only selected app layer. No mandatory ID, upstream selector, wildcard rule, blank reason, control character or malformed glob. Preserve additive suppressions; identical already-effective suppression not duplicated; if chosen severity/global enable property cannot change effective current policy due to higher scope, explain shadowing, do not claim effect. Global disable may be overridden by more-specific rule enabled; preview actual applicable hierarchy, not master disable. Reset cannot remove repository or inherited suppression. Validate prospective snapshot as whole against existing closed schema and effective policy before applying; no silent partial write of invalid property tree.
4. Preview chosen layer, whether team-tracked or local, rule, relative path, reason, previous/prospective state, inherited contributions, and affected app/site/source scope (bounded counts from existing index; not scan all code). Require explicit confirmation; team policy never chosen silently. Exact effective changes may be broader than selected occurrence, say so. P06 semantic identity may be unchanged while raw revision differs; compare raw revision and exact target at execution. If invalid/stale, return no edit, not fallback. P19 invalidates only effective affected scope; host ack and saved-policy watcher P20; rejected update preserves P06 accepted state where applicable.

#### 2. Occurrence suppression

Canonical only: `frappe-ignore: FR-...`; preserve upstream `nosemgrep` semantics but never insert it or blanket directives. Use final surviving evidence's actual `suppression_span` anchor union, not displayed line or related target. Select one verified safe trailing comment on anchor line or immediately preceding standalone comment in correct syntax/indentation, merge existing canonical selectors only if exact token and directive grammar preserve unrelated selectors/explanation. Multiple anchor lines for same canonical group require prospective suppression proof; choose minimal safe anchor(s) as P18 specifies. If one anchor suppresses other same-line findings of same ID, preview all affected subjects and require explicit reviewed scope; if unable to determine reliably, no edit. Suppression is always reviewed, never preferred or Fix All. P06-B demands exact current ordinary finding and no recovered-region, unrelated hidden finding, mandatory/protected or coverage suppression. Use actual comment tokens and parser, not text regex search. No insert into string, template, continuation or strict JSON. Patch suppression uses preceding standalone comment, never append to execution entry; preserve exact execution keys/section grammar. P06-B currently allows ordinary Python/JS/patch occurrence actions only; embedded JS user-authored comment suppression remains supported by P06/P16, but P17 offers no automatic embedded occurrence insertion (scoped JSON policy alternative). This is a conservative action availability decision, not narrowing detection or authored suppression.

Validate candidate through same parser and policy, prove intended canonical group(s) removed by suppression, unchanged non-target findings and syntax, preserve patch execution identities. No action on denied source, mandatory syntax, service issues or unrelated related target. Existing user-authored upstream/canonical suppressions work independently of UI support.

#### 3. Original thirteen action requirements

These are original requirement checklist identities F049–F061; canonical destinations only are emitted in product. Differences from original automatic-request language follow already approved P07–P16 safety decisions. P18 must explicitly carry each disposition, not quietly omit a requirement.

| Feature | Original action | Canonical destination | Required disposition |
|---|---|---|---|
| F049 | DocType typo | FR-DT-001 | Bounded authorized indexed suggestion, explicit selection; exact proven reference |
| F050 | Field typo | FR-DT-002 | Same resolved owning schema/field role, explicit choice |
| F051 | Install missing app | FR-DT-001 | Confirmed command only with verified not-installed membership; P17-A |
| F052 | Switch Single API | FR-DT-004 | Guarded compatible scalar read; get_all to get_doc review guidance (shape changes); reverse needs developer info |
| F053 | Add missing hook args | FR-HK-002/003/004/006 | Navigation, exact required invocation evidence and review guidance only; no automatic signature edits per P08 |
| F054 | Event typo | FR-HK-005 | Explicit verified version-compatible event choice |
| F055 | Switch to extend_doctype_class | FR-HK-008 | Architecture migration guidance only; P08 HK-015 shares guidance |
| F056 | Add whitelist | FR-API-005, FR-HK-009 | Security review and verified target navigation only; no decorator insertion, including original HK-007 misclassification |
| F057 | Parameterize SQL | FR-SEC-001 | Reviewed value-only transformation with pinned runtime API/dialect proof |
| F058 | Add rate limiter | FR-SEC-002 | Reviewed developer-selected values/verified import for native missing-rate evidence; upstream guest-only review not invented missing safeguard |
| F059 | Fix translation formatting | FR-TR-004/005 | Reviewed exact formatting conversion, preserve coercion, placeholders and evaluation |
| F060 | Wrap user-facing string | FR-UX-001 | Guarded reviewed translation wrapper and conflict-free import when needed |
| F061 | Scaffold missing patch | FR-PT-001 | Exclusive create with verified package path and stub, explicit confirmation; no execute |

Also retain existing deprecation/availability keyword/API/hook fixes, global cur_frm migration, unregistered patch registration, suppression; eliminate obsolete behavior (message regex, unversioned direct edit, arbitrary `frm`, automatic mixin-to-override rename, append-to-EOF, indiscriminate comments). P18 specifies additional action variants under approved rules and YAML fixes; no raw YAML autofix execution. The rate-limiter path and behavior remain P21 runtime gates.

#### 4. Rule-level action ceilings for P18

All 86 IDs below have a disposition; branches and exact detectors remain in P16-E, including five system branches. `R` reviewed edit if individually proven, `S?` candidate for safe local only if P18 proves semantic equivalence (default reviewed), `C` confirmed command, `N` navigation/guidance, `X` exclusive resource edit. No rule is automatically Fix All eligible by this matrix. Common P06 policy actions for 85 configurable rules are separate from source fixes; syntax/protected outcomes excluded. Unknown metadata, source or runtime prevents action even if structural diagnosis remains. Provider may offer guidance for any guarded action when proof not sufficient; guidance is not a legacy fallback engine. Specific branch/reason constraints below are normative ceilings.

| Canonical ID | Source recipe | Action ceiling |
|---|---|---|
| FR-SYS-001 | P04/P19/P21 | N: syntax guidance; mandatory, no suppression or automatic correction |
| FR-SYS-002 | P19/P20 | N: core edit advisory; no source rewrite |
| FR-DT-001 | P07 | R: explicit indexed DocType typo choice; C: confirmed NOT_INSTALLED only |
| FR-DT-002 | P07 | R: explicit field choice in resolved owning schema |
| FR-DT-003 | P07 | R: exact compatible schema target typo; N for wrong relationship kind or missing/dynamic options |
| FR-DT-004 | P07 | R: verified scalar read conversion; N for shape-changing get_all or reverse read/write |
| FR-DT-005 | P07 | N: lifecycle review, no flag or method mutation |
| FR-DT-006 | P07 | R: verified compatible write conversion, never unattended |
| FR-DT-007 | P07 | R: explicit compatible table-field choice; N otherwise |
| FR-HK-001 | P08 | R: explicit resolved target selection |
| FR-HK-002 | P08 | N: handler signature review |
| FR-HK-003 | P08 | N: handler signature review |
| FR-HK-004 | P08 | N: handler signature review |
| FR-HK-005 | P08 | R: explicit event key choice |
| FR-HK-006 | P08 | N: website/social invocation review |
| FR-HK-007 | P08 | R: verified replacement symbol of correct kind |
| FR-HK-008 | P08 | N: conflict navigation and migration; no app reordering |
| FR-HK-009 | P08 | N: security review; no whitelist insertion |
| FR-HK-010 | P08 | R: verified hook name choice |
| FR-HK-011 | P08 | R: verified scheduler event choice |
| FR-HK-012 | P08 | S?: verified compatible rename only; no mixin-to-replacement conversion |
| FR-HK-013 | P08 | R: explicit indexed asset choice |
| FR-HK-014 | P08 | N: opaque expression review |
| FR-HK-015 | P08 | N: controller replacement architecture review |
| FR-HK-016 | P08 | N: lifecycle review; no method rename |
| FR-API-001 | P08/P09 + P16-E, P09, P10 | S?: verified compatible API/hook replacement including hook-event; no incompatible mixin rewrite |
| FR-API-002 | P09, P10 | S?: verified compatible deprecated API replacement |
| FR-API-003 | P09 | S?: exact compatible keyword rename, no duplicate keyword |
| FR-API-004 | P09 | R: verified enqueue target choice |
| FR-API-005 | P10 | R: explicit endpoint choice only for target issue; N private endpoint |
| FR-API-006 | P09 | R: verified callable choice for target issue; N exposure review |
| FR-API-007 | P09, P10 | N: missing arguments guidance or R with explicit developer-supplied values and proven forwarding; no defaults invented |
| FR-TX-001 | P09, P13 | R: reviewed standalone removal if transaction proof; N otherwise |
| FR-TX-002 | P13 | N: persistence review and related navigation |
| FR-TX-003 | P13 | R: reviewed after-commit argument with verified semantics |
| FR-TX-004 | P09 | N: deferred effect guidance, no code motion |
| FR-PF-001 | P09 | N: batching guidance, no automatic hoist |
| FR-PT-001 | P11 | X: scaffold proven missing module only; N for missing/noncallable execute or invalid signature |
| FR-PT-002 | P11 | N: duplicate and rerun review; no automatic deletion |
| FR-PT-003 | P11 | R/X: selected phase registration, exclusive create only if permitted |
| FR-PT-004 | P11 | R: reviewed verified structure correction; N for ambiguous syntax/phase |
| FR-FX-001 | P11 | R: developer-selected valid filter proposal, no invented predicates |
| FR-QL-001 | P12 | N: function signature guidance only |
| FR-QL-002 | P12 | R: verified includes conversion |
| FR-QL-003 | P12 | R: compatible get_doc overload conversion |
| FR-QL-004 | P13 | N: logger/message guidance |
| FR-QL-005 | P13 | N: comprehension guidance |
| FR-QL-006 | P13 | R: guarded debug argument removal |
| FR-CR-001 | P13 | N: runtime-scope migration guidance |
| FR-CR-002 | P13 | R: verified cache method conversion |
| FR-CR-003 | P13 | N: iteration strategy review |
| FR-CR-004 | P13 | R: guarded duplicate removal when earlier evaluation safely preserved |
| FR-CR-005 | P13 | N: destructive Redis review only |
| FR-CR-006 | P13 | R: verified local proxy target conversion |
| FR-CR-007 | P13 | R: guarded order keyword insertion |
| FR-CR-008 | P10 | R: proven current form binding migration |
| FR-CR-009 | P13 | N: debounce wrapper lifetime review |
| FR-CR-010 | P13 | N: extension-hook guidance, no automatic monkey-patch migration |
| FR-CR-011 | P09 | R: reviewed fresh-document retrieval when verified; N otherwise |
| FR-CR-012 | P10 | N: script placement and parent navigation |
| FR-SEC-001 | P09, P15 | R: parameterization only for proven SQL value positions |
| FR-SEC-002 | P09, P15 | R: developer-selected rate limiter for proven missing native evidence; N guest exposure alone |
| FR-SEC-003 | P09 | N: destructive operation review |
| FR-SEC-004 | P12 | R: explicit throw=True reviewed only with verified raising semantics |
| FR-SEC-005 | P09 | N: permission enforcement review |
| FR-SEC-006 | P13 | R: developer-selected explicit scope with verified signature/intent; N default |
| FR-SEC-007 | P13 | R: verified test-only decorator replacement |
| FR-SEC-008 | P15 | N: broad role review, no guessed role |
| FR-SEC-009 | P15 | N: user switching review |
| FR-SEC-010 | P15 | N: filesystem review |
| FR-SEC-011 | P15 | R: verified builtin str wrapper, not sanitization claim |
| FR-SEC-012 | P15 | N: dynamic execution review |
| FR-SEC-013 | P15 | N: template rendering review |
| FR-SEC-014 | P15 | R: developer-selected type, no inferred str |
| FR-SEC-015 | P15 | R: reviewed HTTP method restriction with verified callers/runtime implications |
| FR-TR-001 | P16 | R: verified empty wrapper removal |
| FR-TR-002 | P16 | R: proven whole formatting expression substitution only; N default |
| FR-TR-003 | P16 | R: reviewed whitespace extraction |
| FR-TR-004 | P09, P16 | R: exact verified format-after-translation conversion |
| FR-TR-005 | P10, P16 | R: verified template conversion, including eligible mapped embedded branch |
| FR-TR-006 | P16 | R: literal merge only; N separate translated calls |
| FR-TR-007 | P16 | R: verified label translation wrapper |
| FR-RP-001 | P14 | R: verified user-facing label wrapper/import |
| FR-RP-002 | P14 | R: reviewed stable label/value conversion with report-control contract |
| FR-UX-001 | P09, P16 | R: verified raw message/title wrapper, independently per argument |
| FR-UX-002 | P16 | R: verified form button label wrapper |

P18 must bind exact branch and reason to an action rather than treating the rule-level ceiling as a blanket edit permission. No provider may use a branch that has been suppressed, disabled or not selected. P21 verifies exact runtime contracts before executable variants become available. The five system branches retain their designated P19/P20/P21 behavior.


Repository policy edits require `guarded_buffer_edit` plus raw saved-policy identity and a prospective saved-only preview; creation also requires `guarded_create`. Workspace setting writes require `guarded_workspace_settings_update`. An applied repository buffer receipt is pending user save and not an effective policy update. No automatic save.

#### P18-individual-quick-fix-specifications — operative technical contract

#### 1. Production ownership and registration

All provider objects explicitly declared in `python/frappe_engine/diagnostics/fixes/local.py` or `cross_file.py`, names in A–E. `registry.py::build_fix_registry` constructs immutable `ActionDeclaration` records once from those objects; `planner.py::FixPlanner` owns authorization, selection, identity, risk, choices, overlay validation and recheck; `edits.py` owns neutral payloads and conflict handling. No new production module. The exact function-object interface remains P17 ActionProvider.offer(input: ActionInput, /) → tuple[ProviderOffer, ...] and plan(input: ActionInput, choices: ActionChoices, /) → ProviderPlanResult. Explicit provider variants are validated against retained offer record, never client-selected unchecked variant strings. P18 provider names are module-level ActionProvider objects, not independent execution functions. Each provider may share pure helper functions in the existing module; do not duplicate signature binder, parser, hook or schema lookups. No reflection or runtime plugin discovery.

Registration binds exact `(RuleId, BranchRef, SubjectKind, reasons, fields)` alternatives from A–E. Use P16-E for actual branch keys and P05-A/P07–P16 per-branch evidence contracts for SubjectKind and types, not ID-prefix inference. A–D explicitly specify accepted reason subsets, SubjectKind and typed minimum FieldSpecs. Require all branch schema mandatory fields in addition to the listed minimum. Other named proof facts in the prose are freshly rederived structural/metadata conditions, not new untyped evidence fields. E uses complete applicable branch schema. The tables are authoritative for EvidenceRequirement.fields; field types are P05 FieldKind. For general policy/guidance, expand the approved closed reason enumeration per branch at registry construction (not wildcard, not a free text match); validate exactly against the branch's declared schema. No reason not declared by its detector can authorize an action. Proposed exact action-side naming resolution: for FR-DT-001/002/007 use the later approved `reference_role` field (not a duplicate `role` field); for FR-DT-003 use `member_name` and `reference_value` (not duplicate `member` and `reference` fields). P07 also requires `reason` for its references. P23 must reconcile the P05 base declarations with these specific recipes by explicit change control before registry implementation; no alias or parallel field representation. P19/P20 finalize system evidence, including core advisory reasons. Mandatory syntax has `parser` and `error_kind` rather than `reason`: the guidance-only binding uses empty reason tuple only for those four syntax branches, and requires these exact typed fields and recognized parser issue. This is a proposed narrow P17 EvidenceRequirement clarification; it is not an all-reason wildcard. Other generic providers expand the exact declared reason set at registry construction; unresolved reason contracts block the affected provider until resolved. Until coherent typed evidence is available the action is unavailable. Each binding consumes one surviving evidence record; structural proof not itself an evidence field must be rederived from that same current source occurrence. Required fields listed in A–E only use branch-applicable evidence; optional metadata may be required for an edit even when not required for diagnosis. No cross-branch evidence stitching. For multi-finding changes (same endpoint decorator, shared origin), planner maps and previews every affected current finding; no silent broadening. `review-finding` is a separate explicit guidance action, not a fallback implementation or an executable provider on failed apply.

`python/frappe_lsp/code_actions.py` and `typescript/src/diagnostics/actions.ts` own UI interaction and guarded application. `typescript/src/diagnostics/settings.ts` owns exact host configuration port. P20 specifies actual transport and compare-and-apply feasibility. `python/frappe_engine/patches.py::plan_patch_insertion` shared by reverse registration and explicit scaffold command; no alternate TS parser. `signature_help.py` shared binder; `diagnostics/facts/*` neutral proof; `diagnostics/context.py` read-only authorized lookups. All action declarations require current `ProofOrigin.EXACT`, except guidance can render recovered proven findings with explicit limitation. Patch grammar issue correction is only eligible when actual header provenance and entire affected closure are exact (not generic recovered Python/JS/JSON).

#### 2. Exact action catalogue

| Action ID | Provider file | Risk | Fix All |
| --- | --- | --- | --- |
| frappe.fix.replace-doctype | local.py | REVIEWED_EDIT | No |
| frappe.fix.replace-field | local.py | REVIEWED_EDIT | No |
| frappe.fix.replace-schema-reference | local.py | REVIEWED_EDIT | No |
| frappe.fix.install-app | cross_file.py | CONFIRMED_COMMAND | No |
| frappe.fix.single-read | local.py | REVIEWED_EDIT | No |
| frappe.fix.single-write | local.py | REVIEWED_EDIT | No |
| frappe.fix.replace-hook-target | local.py | REVIEWED_EDIT | No |
| frappe.fix.replace-hook-key | local.py | REVIEWED_EDIT | No |
| frappe.fix.replace-asset | local.py | REVIEWED_EDIT | No |
| frappe.fix.replace-compatible-api | local.py | SAFE_LOCAL | Yes, certified variant |
| frappe.fix.replace-compatible-hook | local.py | SAFE_LOCAL | Yes, certified variant |
| frappe.fix.rename-keyword | local.py | SAFE_LOCAL | Yes, certified variant |
| frappe.fix.replace-call-target | local.py | REVIEWED_EDIT | No |
| frappe.fix.supply-required-arguments | local.py | REVIEWED_EDIT | No |
| frappe.fix.remove-manual-commit | local.py | REVIEWED_EDIT | No |
| frappe.fix.enqueue-after-commit | local.py | REVIEWED_EDIT | No |
| frappe.fix.scaffold-patch | cross_file.py | RESOURCE_EDIT | No |
| frappe.fix.register-patch | cross_file.py | REVIEWED_EDIT / RESOURCE_EDIT | No |
| frappe.fix.correct-patch-section | local.py | REVIEWED_EDIT | No |
| frappe.fix.add-fixture-filter | local.py | REVIEWED_EDIT | No |
| frappe.fix.use-includes | local.py | REVIEWED_EDIT | No |
| frappe.fix.unwrap-get-doc-dict | local.py | REVIEWED_EDIT | No |
| frappe.fix.remove-debug-argument | local.py | REVIEWED_EDIT | No |
| frappe.fix.replace-cache-method | local.py | REVIEWED_EDIT | No |
| frappe.fix.remove-duplicate-key | local.py | REVIEWED_EDIT | No |
| frappe.fix.use-local-proxy | local.py | REVIEWED_EDIT | No |
| frappe.fix.keyword-orderby | local.py | REVIEWED_EDIT | No |
| frappe.fix.replace-cur-frm | local.py | REVIEWED_EDIT | No |
| frappe.fix.use-fresh-document | local.py | REVIEWED_EDIT | No |
| frappe.fix.parameterize-sql | local.py | REVIEWED_EDIT | No |
| frappe.fix.add-rate-limiter | local.py | REVIEWED_EDIT | No |
| frappe.fix.enforce-permission-throw | local.py | REVIEWED_EDIT | No |
| frappe.fix.scope-realtime-event | local.py | REVIEWED_EDIT | No |
| frappe.fix.use-test-whitelist | local.py | REVIEWED_EDIT | No |
| frappe.fix.stringify-exception | local.py | REVIEWED_EDIT | No |
| frappe.fix.annotate-endpoint-parameter | local.py | REVIEWED_EDIT | No |
| frappe.fix.restrict-http-methods | local.py | REVIEWED_EDIT | No |
| frappe.fix.remove-empty-translation | local.py | REVIEWED_EDIT | No |
| frappe.fix.remove-placeholder-wrapper | local.py | REVIEWED_EDIT | No |
| frappe.fix.extract-translation-whitespace | local.py | REVIEWED_EDIT | No |
| frappe.fix.format-python-after-translation | local.py | REVIEWED_EDIT | No |
| frappe.fix.format-js-after-translation | local.py | REVIEWED_EDIT | No |
| frappe.fix.merge-translation-literal | local.py | REVIEWED_EDIT | No |
| frappe.fix.wrap-label-translation | local.py | REVIEWED_EDIT | No |
| frappe.fix.wrap-report-label | local.py | REVIEWED_EDIT | No |
| frappe.fix.separate-report-option | local.py | REVIEWED_EDIT | No |
| frappe.fix.wrap-user-message | local.py | REVIEWED_EDIT | No |
| frappe.fix.suppress-occurrence | local.py | REVIEWED_EDIT | No |
| frappe.fix.suppress-file | cross_file.py | POLICY_CHANGE | No |
| frappe.fix.suppress-app | cross_file.py | POLICY_CHANGE | No |
| frappe.fix.disable-global-rule | cross_file.py | POLICY_CHANGE | No |
| frappe.fix.set-app-rule-severity | cross_file.py | POLICY_CHANGE | No |
| frappe.fix.reset-app-override | cross_file.py | POLICY_CHANGE | No |
| frappe.fix.open-app-config | cross_file.py | GUIDANCE | No |
| frappe.fix.review-finding | cross_file.py | GUIDANCE | No |

#### 3. Typed choices and literal rendering

No raw source, command, filesystem path, code expression or arbitrary dictionary choice. P17 ParameterSchema fields are closed, required unless variant explicitly says otherwise. INDEXED values are opaque offer-scoped handles generated from authorized candidate lookup, revalidated by identity and current semantic metadata, not name search at execution. Candidate ranking follows existing P07/P08 bounded indexes (at most 64 considered for symbol typo search, threshold/top 5 as relevant; P17 maximum 20 returned per provider). No global scans. If multiple candidates require explicit selection; no best-score automatic selection. For API/hook compatible replacement use actual approved metadata replacement plus runtime equivalence, never string message. No new user input for safe certified variant. ENUM values exact case; INTEGER strict non-bool bounds; TEXT bounded code points, reject controls where P06 requires reason/path safety. All text choices are data encoded into literals, not parsed as source.

Define the following closed structured records for P17 `StructuredChoice`, in `edits.py` (neutral). Exact tags `missing-values`, `fixture-predicate`, `unsafe-methods`. The schema is a finite tagged union:

```python
LiteralValue = NullValue | BoolValue | IntValue | FloatValue | StringValue
# tagged records with tag and one scalar value; NullValue has no value field.
# ints within signed 32-bit, finite float only (round-trip, no NaN/Infinity),
# string at most 512 Unicode code points, reject lone surrogate/control chars.
@dataclass(frozen=True, slots=True)
class MissingValue:
    parameter: str  # exact missing named parameter from retained offer
    value: LiteralValue
@dataclass(frozen=True, slots=True)
class MissingValues:
    entries: tuple[MissingValue, ...]  # tag missing-values; 1..64; no duplicate names
@dataclass(frozen=True, slots=True)
class FixturePredicate:
    field: str  # opaque indexed field handle
    operator: str  # exact enumerated supported operator from offer
    value: LiteralValue  # initial scalar variant only
@dataclass(frozen=True, slots=True)
class UnsafeMethods:
    methods: tuple[str, ...]  # tag unsafe-methods; nonempty unique subset POST/PUT/PATCH/DELETE
```

Structured wire discriminators and scalar field schemas are explicit: `{tag:'null'}`, `{tag:'bool',value:boolean}`, `{tag:'int',value:integer}`, `{tag:'float',value:finite-number}`, `{tag:'string',value:string}`; record keys as above, reject all others. P20 validates exact protocol type; no dynamic JSON tree. `MissingValues` must contain exactly the missing names (canonical order at serialization); no framework-control collisions or positional-only ambiguity; bound by plan budget. Fixture operator initially `=` only, or other scalar operators explicitly verified by pinned registry and chosen by user; no list-valued or dynamic operators in initial executable variant. All other cases guidance. Type annotation candidate is verified simple builtin type identity, never arbitrary annotation source. Method choices restricted to actual supported unsafe methods, preserve developer order. Rate-limit fields must meet actual runtime bound and signature; if runtime API unavailable no offer.

Literal encoding is pure and deterministic. Python: choose ordinary quoted string with escapes for backslash, quote, CR/LF/tab/control, valid Unicode representation in captured encoding; use True/False/None for corresponding literal, decimal integer/finite float with round-trip representation; never eval/repr user object. JS: ordinary double-quoted string with JSON-style escaping, additionally escape U+2028/U+2029 and controls, never template literal for data; true/false/null and finite exact numeric literal, reject unrepresentable numeric/coercion. Strict JSON uses standard valid JSON literal encoding, no NaN/Infinity or lone surrogate. When replacing direct literal component, decode entire old token, update only selected value/component, re-encode entire token if exact subspan unsafe; preserve unchanged decoded value and exact other source. Embedded JS: edit within decoded verified unit, map to full host JSON string if needed, round-trip decode equal to proposed unit plus untouched prefix (including `eval:`), preserve unrelated members and source bytes. No comments inserted into host JSON. Validate encoding and exact newline convention; reject loss. SourceMap handles root Unicode offsets and adapter converts UTF-16 at transport. Never split an escape sequence or surrogate pair.

#### 4. Shared edit algorithms

- All changes construct `TextReplacement(span, expected_text, replacement)` against exact source; actual parser nodes and trivia, no regex text search. Replacement subject mapping explicit: old selected occurrence maps to new invocation/argument/member or removed statement; unchanged ranges map by ordered deltas. For removal, delete exact node and one adjacent delimiter, choose following comma if available otherwise preceding; preserve trailing comma where legal, comments and multiline whitespace; refuse if comment attachment ambiguous. For insertion use existing closing token and indentation/newline style, preserve delimiters and trailing comma, combine same-offset insertions before normalization. No unrelated formatting. Require exact syntax of candidate and same semantic argument roles. No blindly moving expressions.
- Python import insertion: prefer current proven visible translator/other required binding; else only an exact verified import declaration with no collision across scope or global/nonlocal, no conditional/opaque import, no alias change. Insert after shebang/encoding, module docstring and all `__future__` imports, at legal module import boundary; preserve CRLF/indent/comments. Reuse existing verified alias without adding duplicate. If module import graph or binding would change existing semantics, refuse; no JavaScript global import invention. P21 verifies actual rate-limit/test decorator import and order, no arbitrary import path from user. Multi-edit import+call is reviewed, not Fix All.
- SQL token proof is bounded local transformation guard only; no generic taint analysis, query execution, external parser or runtime Semgrep requirement. P21 validates exact supported dialect/driver/values signatures and quoted-value semantics. No interpolation of user choice into query syntax.
- Provider `offer` checks sufficient current proof and capability, bounded indexed choices, and no protected target. `plan` rechecks selection and proof, computes complete candidate overlay via same ValidationService and policy. `recheck` in P17 validates exact plan digest, relevant source/site/registry/config/dependency generation and authorization immediately before handoff. No implicit rebase. For cross-file resource creation verify canonical target/parent, absent observation and exclusive host creation; all targets captured before application. No path strings from untrusted evidence used directly. In case of partial application report actual state, never unsafe rollback.

#### 5. Risk, postconditions and rejection

Every executable source edit has `NoNewSyntax`, `NoNewUnrelatedFindings`, `RequiredSemanticProof` for the exact named provider guard, plus `TargetFindingRemoved` for the addressed mapped occurrence except explicit reviewed partial remediation (rate limiter, residual independent guest evidence). Policy actions use `PolicyEffectVerified`; occurrence suppression uses exact reviewed canonical scope and preserved unrelated findings; resource edits use `ResourceAbsentThenCreated`, patch edits `RegistrationIdentityPreserved`; command uses fresh membership proof and actual outcome refresh; guidance never writes. Provider-specific proof key is the exact action ID and variant, with typed branch/subject/captured dependency references; no arbitrary callbacks. Compare whole affected closure under same policy, no disappearance from partial coverage or disabled rules. If closure unavailable, no executable action. Explicitly review intended business behavior (translation key, transaction, endpoint semantics); no guarantee of semantic equivalence absent pinned evidence. Post-edit validation actual host state remains required even after prospective success.

Return P17 closed ActionReason: invalid-evidence for branch/field mismatch; unknown-proof for incomplete relevant facts; unknown-version-contract for unverified runtime signature/equivalence; invalid-choice for malformed/out-of-offer selections; ambiguous-target for unresolved alternatives; no-safe-transform for unsupported shape/side effects/comments; unauthorized-target/read-only-target/unsupported-capability for host and scope; invalid-policy for invalid existing/proposed policy; stale-source/context/policy/dependency as appropriate; conflicting-edits, failed-postcondition, budget-exceeded, cancelled or internal-failure as defined. Never give executable payload on rejection. Do not automatically apply guidance after a failed write or retry via another mechanism. No host action succeeds until actual host outcome. P17 risk is floor; `register-patch` declaration floor REVIEWED_EDIT with RESOURCE_EDIT create variant; only three certified SAFE_LOCAL recipes can opt into document-only Fix All. Even they require exact guard, explicit user selection, current compatible registry semantics and P20 version-guarded host; otherwise not offered. No automatic on-save Fix All. Resource/config/security/translation/review actions never Fix All. Scope budgets unchanged (64 ordinary findings, 20 provider choices, 100 Fix All findings, 256 replacements, 8 targets, 2 MiB candidate text, 256 outstanding references), P22 verifies feasibility. Cancellation checkpoints as P17, no partial executable plan.

#### 6. Verification handoff and Technical requirements and limitations

P18 proposes closed action IDs, conservative initial executable shapes, typed literal selections, two provider test modules, three equivalence-certified Fix All candidates and explicit rate-limit partial-remediation postcondition. P20 must establish version-guarded host application, scoped settings update, exclusive creation, structured argv dispatch and shared scaffold adapter. P21 verifies pinned runtime/driver/translation/report/hook semantics and all approved tests; if unavailable, action remains guidance-only, never a fallback edit. P23 must reconcile the proposed action-side naming resolution with P05/P07, and verify complete reason enums before code implementation; no silent aliases. P24 materializes self-contained requirements and agent work packages excluding internal review history. No implementation authorized.

#### P18-F-acceptance-and-allocation — operative technical contract

#### 1. Complete branch disposition

Each row is one canonical branch; `SubjectKind` is the exact P05-A subject contract. For the four mandatory syntax branches only, guidance uses exact P05 parser/error_kind pairs via the P17 syntax-guidance selector rather than a reason field (C06). Other generic actions use the approved exact reason enumeration; P19/P23 must finalize any unresolved system or evidence schema contracts before registration. Source/command recipes are candidate providers only, not unconditional eligibility. `review-finding` is a single registered guidance provider using the rule-specific disposition text in §2 and exact branch reason/subject schemas. All rows other than FR-SYS-001 additionally have the seven ordinary policy/suppression/navigation providers defined in P18-E, subject to their distinct guards. This is an explicit allocation, not runtime wildcard dispatch. Where a branch has an executable candidate for only some reasons, all other approved reasons have review-only disposition. No executable candidate implies no source/command edit, not missing implementation. Existing P16-E detector ownership is unchanged.

| Canonical ID | Branch | Specific provider keys (prefix `frappe.fix.`) | Guidance | SubjectKind |
| --- | --- | --- | --- | --- |
| FR-SYS-001 | python | None | review-finding | `syntax-region` |
| FR-SYS-001 | javascript | None | review-finding | `syntax-region` |
| FR-SYS-001 | json | None | review-finding | `syntax-region` |
| FR-SYS-001 | embedded-expression | None | review-finding | `syntax-region` |
| FR-SYS-002 | protected-core | None | review-finding | `source` |
| FR-DT-001 | python-reference | replace-doctype; install-app | review-finding | `doctype-reference` |
| FR-DT-001 | javascript-reference | replace-doctype; install-app | review-finding | `doctype-reference` |
| FR-DT-001 | hook-key | replace-doctype; install-app | review-finding | `doctype-reference` |
| FR-DT-001 | fixture-doctype | replace-doctype; install-app | review-finding | `doctype-reference` |
| FR-DT-002 | python-reference | replace-field | review-finding | `field-reference` |
| FR-DT-002 | javascript-reference | replace-field | review-finding | `field-reference` |
| FR-DT-002 | expression-reference | replace-field | review-finding | `field-reference` |
| FR-DT-002 | fixture-filter | replace-field | review-finding | `field-reference` |
| FR-DT-003 | link-table | replace-schema-reference | review-finding | `schema-member` |
| FR-DT-003 | fetch-from | replace-schema-reference | review-finding | `schema-member` |
| FR-DT-004 | single-read-api | single-read | review-finding | `call` |
| FR-DT-004 | single-read-js | single-read | review-finding | `call` |
| FR-DT-004 | structural-single-read | single-read | review-finding | `call` |
| FR-DT-005 | controller-lifecycle | None | review-finding | `function` |
| FR-DT-006 | structural-single-write | single-write | review-finding | `call` |
| FR-DT-007 | python-table-operation | replace-field | review-finding | `field-reference` |
| FR-DT-007 | javascript-table-operation | replace-field | review-finding | `field-reference` |
| FR-HK-001 | python-target | replace-hook-target | review-finding | `hook-target` |
| FR-HK-002 | permission-query | None | review-finding | `hook-target` |
| FR-HK-003 | has-permission | None | review-finding | `hook-target` |
| FR-HK-004 | doc-event | None | review-finding | `hook-target` |
| FR-HK-005 | event-key | replace-hook-key | review-finding | `hook-key` |
| FR-HK-006 | website-context | None | review-finding | `hook-target` |
| FR-HK-006 | website-cache | None | review-finding | `hook-target` |
| FR-HK-006 | social-login | None | review-finding | `hook-target` |
| FR-HK-007 | target-kind | replace-hook-target | review-finding | `hook-target` |
| FR-HK-008 | controller-conflict | None | review-finding | `hook-target` |
| FR-HK-008 | endpoint-conflict | None | review-finding | `hook-target` |
| FR-HK-009 | override-whitelist | None | review-finding | `hook-target` |
| FR-HK-010 | unknown-hook | replace-hook-key | review-finding | `hook-key` |
| FR-HK-011 | scheduler-event | replace-hook-key | review-finding | `hook-key` |
| FR-HK-012 | deprecated-hook | replace-compatible-hook | review-finding | `hook-key` |
| FR-HK-013 | asset-path | replace-asset | review-finding | `hook-target` |
| FR-HK-014 | opaque-expression | None | review-finding | `hook-key` |
| FR-HK-015 | override-policy | None | review-finding | `hook-key` |
| FR-HK-016 | after-save | None | review-finding | `function` |
| FR-API-001 | python-api | replace-compatible-api | review-finding | `api-use` |
| FR-API-001 | javascript-api | replace-compatible-api | review-finding | `api-use` |
| FR-API-001 | hook-event | replace-compatible-hook | review-finding | `api-use` |
| FR-API-002 | python-api | replace-compatible-api | review-finding | `api-use` |
| FR-API-002 | javascript-api | replace-compatible-api | review-finding | `api-use` |
| FR-API-003 | python-keyword | rename-keyword | review-finding | `argument` |
| FR-API-004 | enqueue-target | replace-call-target | review-finding | `call-target` |
| FR-API-005 | endpoint-target | replace-call-target | review-finding | `call-target` |
| FR-API-005 | endpoint-whitelist | None | review-finding | `call-target` |
| FR-API-006 | callable-target | replace-call-target | review-finding | `call-target` |
| FR-API-006 | callable-whitelist | None | review-finding | `call-target` |
| FR-API-007 | python-call | supply-required-arguments | review-finding | `call` |
| FR-API-007 | javascript-call | supply-required-arguments | review-finding | `call` |
| FR-TX-001 | controller-commit | remove-manual-commit | review-finding | `call` |
| FR-TX-001 | event-handler-commit | remove-manual-commit | review-finding | `call` |
| FR-TX-001 | general-commit | remove-manual-commit | review-finding | `call` |
| FR-TX-002 | direct-mutation | None | review-finding | `mutation` |
| FR-TX-002 | helper-mutation | None | review-finding | `mutation` |
| FR-TX-003 | enqueue-timing | enqueue-after-commit | review-finding | `call` |
| FR-TX-004 | hook-side-effect | None | review-finding | `call` |
| FR-PF-001 | query-loop | None | review-finding | `call` |
| FR-PT-001 | target-module | scaffold-patch | review-finding | `patch-entry` |
| FR-PT-001 | execute-function | None | review-finding | `patch-entry` |
| FR-PT-002 | duplicate-entry | None | review-finding | `patch-entry` |
| FR-PT-003 | unregistered-module | register-patch | review-finding | `source` |
| FR-PT-004 | section-entry | correct-patch-section | review-finding | `patch-entry` |
| FR-FX-001 | unfiltered-export | add-fixture-filter | review-finding | `hook-target` |
| FR-QL-001 | single-args | None | review-finding | `function` |
| FR-QL-002 | in-list | use-includes | review-finding | `call` |
| FR-QL-003 | get-doc-dict | unwrap-get-doc-dict | review-finding | `call` |
| FR-QL-004 | doctype-print | None | review-finding | `call` |
| FR-QL-005 | map-filter | None | review-finding | `call` |
| FR-QL-006 | debug-argument | remove-debug-argument | review-finding | `argument` |
| FR-CR-001 | site-bound-assignment | None | review-finding | `assignment` |
| FR-CR-002 | raw-cache | replace-cache-method | review-finding | `call` |
| FR-CR-003 | iteration-mutation | None | review-finding | `call` |
| FR-CR-004 | duplicate-key | remove-duplicate-key | review-finding | `dictionary-key` |
| FR-CR-005 | redis-flush | None | review-finding | `call` |
| FR-CR-006 | proxy-assignment | use-local-proxy | review-finding | `assignment` |
| FR-CR-007 | orderby-order | keyword-orderby | review-finding | `argument` |
| FR-CR-008 | global-cur-frm | replace-cur-frm | review-finding | `reference` |
| FR-CR-009 | debounce-call | None | review-finding | `call` |
| FR-CR-010 | monkey-patch | None | review-finding | `assignment` |
| FR-CR-011 | cached-doc-mutation | use-fresh-document | review-finding | `mutation` |
| FR-CR-012 | child-form-script | None | review-finding | `call` |
| FR-SEC-001 | native-sql | parameterize-sql | review-finding | `call` |
| FR-SEC-001 | upstream-sql | parameterize-sql | review-finding | `call` |
| FR-SEC-002 | guest-safeguards | add-rate-limiter | review-finding | `function` |
| FR-SEC-002 | guest-exposure | None | review-finding | `function` |
| FR-SEC-003 | unfiltered-delete | None | review-finding | `call` |
| FR-SEC-004 | ignored-permission | enforce-permission-throw | review-finding | `call` |
| FR-SEC-005 | permission-bypass | None | review-finding | `call` |
| FR-SEC-006 | realtime-scope | scope-realtime-event | review-finding | `call` |
| FR-SEC-007 | test-whitelist | use-test-whitelist | review-finding | `function` |
| FR-SEC-008 | role-all | None | review-finding | `json-member` |
| FR-SEC-009 | set-user | None | review-finding | `call` |
| FR-SEC-010 | file-access | None | review-finding | `call` |
| FR-SEC-011 | exception-format | stringify-exception | review-finding | `argument` |
| FR-SEC-012 | dynamic-execution | None | review-finding | `call` |
| FR-SEC-013 | template-render | None | review-finding | `call` |
| FR-SEC-014 | endpoint-annotation | annotate-endpoint-parameter | review-finding | `parameter` |
| FR-SEC-015 | safe-http-side-effect | restrict-http-methods | review-finding | `call` |
| FR-TR-001 | empty-python | remove-empty-translation | review-finding | `translation` |
| FR-TR-001 | empty-js | remove-empty-translation | review-finding | `translation` |
| FR-TR-001 | empty-embedded | remove-empty-translation | review-finding | `translation` |
| FR-TR-002 | placeholder-python | remove-placeholder-wrapper | review-finding | `translation` |
| FR-TR-002 | placeholder-js | remove-placeholder-wrapper | review-finding | `translation` |
| FR-TR-002 | placeholder-embedded | remove-placeholder-wrapper | review-finding | `translation` |
| FR-TR-003 | whitespace-python | extract-translation-whitespace | review-finding | `translation` |
| FR-TR-003 | whitespace-js | extract-translation-whitespace | review-finding | `translation` |
| FR-TR-003 | whitespace-embedded | extract-translation-whitespace | review-finding | `translation` |
| FR-TR-004 | native-format | format-python-after-translation | review-finding | `translation` |
| FR-TR-004 | upstream-format | format-python-after-translation | review-finding | `translation` |
| FR-TR-005 | native-template | format-js-after-translation | review-finding | `translation` |
| FR-TR-005 | upstream-template | format-js-after-translation | review-finding | `translation` |
| FR-TR-005 | embedded-template | format-js-after-translation | review-finding | `translation` |
| FR-TR-006 | python-split | merge-translation-literal | review-finding | `translation` |
| FR-TR-006 | javascript-split | merge-translation-literal | review-finding | `translation` |
| FR-TR-006 | embedded-split | merge-translation-literal | review-finding | `translation` |
| FR-TR-007 | label-format | wrap-label-translation | review-finding | `argument` |
| FR-RP-001 | report-label | wrap-report-label | review-finding | `argument` |
| FR-RP-002 | report-option | separate-report-option | review-finding | `argument` |
| FR-UX-001 | native-python-message | wrap-user-message | review-finding | `argument` |
| FR-UX-001 | upstream-python-message | wrap-user-message | review-finding | `argument` |
| FR-UX-001 | upstream-js-message | wrap-user-message | review-finding | `argument` |
| FR-UX-002 | button-label | wrap-user-message | review-finding | `argument` |

#### 2. Rule-specific guidance text and safety ceilings

Display approved action disposition in plain language with reason and authorized related locations. Guidance is never a source mutation, executable command or replacement detector.

| Canonical ID | Required review content / ceiling |
| --- | --- |
| FR-SYS-001 | N: syntax guidance; mandatory, no suppression or automatic correction |
| FR-SYS-002 | N: core edit advisory; no source rewrite |
| FR-DT-001 | R: explicit indexed DocType typo choice; C: confirmed NOT_INSTALLED only |
| FR-DT-002 | R: explicit field choice in resolved owning schema |
| FR-DT-003 | R: exact compatible schema target typo; N for wrong relationship kind or missing/dynamic options |
| FR-DT-004 | R: verified scalar read conversion; N for shape-changing get_all or reverse read/write |
| FR-DT-005 | N: lifecycle review, no flag or method mutation |
| FR-DT-006 | R: verified compatible write conversion, never unattended |
| FR-DT-007 | R: explicit compatible table-field choice; N otherwise |
| FR-HK-001 | R: explicit resolved target selection |
| FR-HK-002 | N: handler signature review |
| FR-HK-003 | N: handler signature review |
| FR-HK-004 | N: handler signature review |
| FR-HK-005 | R: explicit event key choice |
| FR-HK-006 | N: website/social invocation review |
| FR-HK-007 | R: verified replacement symbol of correct kind |
| FR-HK-008 | N: conflict navigation and migration; no app reordering |
| FR-HK-009 | N: security review; no whitelist insertion |
| FR-HK-010 | R: verified hook name choice |
| FR-HK-011 | R: verified scheduler event choice |
| FR-HK-012 | S?: verified compatible rename only; no mixin-to-replacement conversion |
| FR-HK-013 | R: explicit indexed asset choice |
| FR-HK-014 | N: opaque expression review |
| FR-HK-015 | N: controller replacement architecture review |
| FR-HK-016 | N: lifecycle review; no method rename |
| FR-API-001 | S?: verified compatible API/hook replacement including hook-event; no incompatible mixin rewrite |
| FR-API-002 | S?: verified compatible deprecated API replacement |
| FR-API-003 | S?: exact compatible keyword rename, no duplicate keyword |
| FR-API-004 | R: verified enqueue target choice |
| FR-API-005 | R: explicit endpoint choice only for target issue; N private endpoint |
| FR-API-006 | R: verified callable choice for target issue; N exposure review |
| FR-API-007 | N: missing arguments guidance or R with explicit developer-supplied values and proven forwarding; no defaults invented |
| FR-TX-001 | R: reviewed standalone removal if transaction proof; N otherwise |
| FR-TX-002 | N: persistence review and related navigation |
| FR-TX-003 | R: reviewed after-commit argument with verified semantics |
| FR-TX-004 | N: deferred effect guidance, no code motion |
| FR-PF-001 | N: batching guidance, no automatic hoist |
| FR-PT-001 | X: scaffold proven missing module only; N for missing/noncallable execute or invalid signature |
| FR-PT-002 | N: duplicate and rerun review; no automatic deletion |
| FR-PT-003 | R/X: selected phase registration, exclusive create only if permitted |
| FR-PT-004 | R: reviewed verified structure correction; N for ambiguous syntax/phase |
| FR-FX-001 | R: developer-selected valid filter proposal, no invented predicates |
| FR-QL-001 | N: function signature guidance only |
| FR-QL-002 | R: verified includes conversion |
| FR-QL-003 | R: compatible get_doc overload conversion |
| FR-QL-004 | N: logger/message guidance |
| FR-QL-005 | N: comprehension guidance |
| FR-QL-006 | R: guarded debug argument removal |
| FR-CR-001 | N: runtime-scope migration guidance |
| FR-CR-002 | R: verified cache method conversion |
| FR-CR-003 | N: iteration strategy review |
| FR-CR-004 | R: guarded duplicate removal when earlier evaluation safely preserved |
| FR-CR-005 | N: destructive Redis review only |
| FR-CR-006 | R: verified local proxy target conversion |
| FR-CR-007 | R: guarded order keyword insertion |
| FR-CR-008 | R: proven current form binding migration |
| FR-CR-009 | N: debounce wrapper lifetime review |
| FR-CR-010 | N: extension-hook guidance, no automatic monkey-patch migration |
| FR-CR-011 | R: reviewed fresh-document retrieval when verified; N otherwise |
| FR-CR-012 | N: script placement and parent navigation |
| FR-SEC-001 | R: parameterization only for proven SQL value positions |
| FR-SEC-002 | R: developer-selected rate limiter for proven missing native evidence; N guest exposure alone |
| FR-SEC-003 | N: destructive operation review |
| FR-SEC-004 | R: explicit throw=True reviewed only with verified raising semantics |
| FR-SEC-005 | N: permission enforcement review |
| FR-SEC-006 | R: developer-selected explicit scope with verified signature/intent; N default |
| FR-SEC-007 | R: verified test-only decorator replacement |
| FR-SEC-008 | N: broad role review, no guessed role |
| FR-SEC-009 | N: user switching review |
| FR-SEC-010 | N: filesystem review |
| FR-SEC-011 | R: verified builtin str wrapper, not sanitization claim |
| FR-SEC-012 | N: dynamic execution review |
| FR-SEC-013 | N: template rendering review |
| FR-SEC-014 | R: developer-selected type, no inferred str |
| FR-SEC-015 | R: reviewed HTTP method restriction with verified callers/runtime implications |
| FR-TR-001 | R: verified empty wrapper removal |
| FR-TR-002 | R: proven whole formatting expression substitution only; N default |
| FR-TR-003 | R: reviewed whitespace extraction |
| FR-TR-004 | R: exact verified format-after-translation conversion |
| FR-TR-005 | R: verified template conversion, including eligible mapped embedded branch |
| FR-TR-006 | R: literal merge only; N separate translated calls |
| FR-TR-007 | R: verified label translation wrapper |
| FR-RP-001 | R: verified user-facing label wrapper/import |
| FR-RP-002 | R: reviewed stable label/value conversion with report-control contract |
| FR-UX-001 | R: verified raw message/title wrapper, independently per argument |
| FR-UX-002 | R: verified form button label wrapper |

#### 3. Original requirement reconciliation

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

#### 4. Retained production behavior and regression ownership

| Existing path and symbol | Required disposition |
|---|---|
| `python/lsp_server.py::_compute_code_actions` | Remove legacy IDs, regex message parsing, unversioned edits and inline raw suppression; route exact current canonical finding through P17/P18 and P20. |
| `python/lsp_server.py::provide_code_actions` | Preserve LSP feature entry; adapter delegates to `python/frappe_lsp/code_actions.py`. |
| `typescript/src/commands/scaffold_core.ts::insertPatchIntoPatchesTxt` | Remove duplicate parser/insertion function at shared insertion cutover; use `python/frappe_engine/patches.py::plan_patch_insertion`. |
| `typescript/src/commands/scaffold_commands.ts::newPatchCommand` | Preserve explicit app/version/name/phase selection and independent scaffold functionality; consume same pure insertion plan before writes; P20 host guard for creation/edit. No diagnostic auto-run. Existing explicit package creation UI remains separate; no new diagnostic directories. |
| `typescript/src/commands/scaffold_core.ts::buildPatchStub` | Preserve independent UI stub semantics; missing-module diagnostic stub defined in P18-B; no duplicate patch parser. |
| `typescript/src/commands/scaffold_commands.ts::newWhitelistedApiCommand` | Preserve explicit independent scaffold feature; never invoke it as an endpoint exposure fix. |
| `typescript/src/commands/scaffold_commands.ts::generateFixturesSnippetCommand` | Preserve independent snippet behavior; no fixture export from diagnostics. |
| `typescript/src/commands/bench_commands.ts`, `bench_terminal_core.ts::dispatchTerminalCommand` | Retain ordinary bench command workflow; diagnostic install-app uses confirmed structured intent only, never terminal timed sendText fallback. |
| `python/tests/test_versioned_registry.py::test_quick_fixes_for_deprecated_kwarg_hook_api_unavailable_and_cur_frm` | Migrate multiline offset and jenv/jinja exact edits with verified equivalence; removed get_lazy_doc→get_doc only with verified equivalent behavior (synthetic replacement metadata insufficient); extend→override MUST yield guidance only; cur_frm uses proven actual binding and reviewed risk; canonical comment selector only. |
| `python/tests/test_semantic_tokens.py` | Retain code-action capability registration and unrelated editor regression. |
| `python/tests/test_bench_engine.py`, `test_schema_and_validator.py` | Retain patch index/validation semantics with structured lookup migration. |
| `typescript/test/dxFeatures.test.ts` (verified existing path) | Migrate insertion cases to shared planner plus adapter contract; retain independent scaffold tests. |

No backward-compatible action IDs, legacy aliases, regex dispatcher or unguarded edit path. Existing quick-fix descriptions may be replaced; behavior retained subject to already approved safety ceilings.

#### 5. Mandatory scenario families

Every named action positive family is parameterized over its exact accepted branch/reason alternatives and supported source/variant shapes; a positive fixture must provide exact current proof, verified runtime metadata (test fixtures explicitly marked synthetic, plus P21 pinned real contracts), current authorized host capability and required user choice. Where the recipe deliberately narrows executable shape, test the valid variant and the guidance-only shape independently; no fabricated runtime guarantee. Every negative family tests listed rejects individually plus forged/wrong reason, suppressed branch, absent required evidence, missing capability and stale context as appropriate. Assert exact immutable plan or no executable payload, risk, Fix All flag, required confirmation, exact before/after bytes (untouched text), postconditions and no writes by planner. Guidance/command/policy families assert typed payload and actual host outcome separately; no live commands in tests. Test each listed reason as eligible or explicitly rejected by its additional guards, not merely one example per rule.

| Test ID | Named scenario | Input / required result | Owner module |
| --- | --- | --- | --- |
| P18-T001 | replace-doctype — exact plan | frappe.get_doc("Custmer", name) → frappe.get_doc("Customer", name); Chosen DocType PRESENT; other field/schema findings not newly introduced. | test_fix_local.py |
| P18-T002 | replace-doctype — rejection matrix | computed/shared alias, unknown site visibility, duplicate resulting key, incompatible fields; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T003 | replace-field — exact plan | inv.append("items", {"quantitty": 5}) → inv.append("items", {"qty": 5}); Selected field valid in same role; table kind and child references valid when applicable. | test_fix_local.py |
| P18-T004 | replace-field — rejection matrix | ambiguous owner, dynamic filter, nonidentifier member, changed child payload validity; no executable plan; exact closed ActionReason and no writes. CR24 A01: otherwise valid DT-002 records carrying `field_kind` (each of four branches) fail exact evidence validation (`invalid-evidence` when reached under existing lifecycle precedence); no executable plan or repair-by-stripping. DT-007 missing or invalid actual kind also rejects; valid reviewed DT-002 and DT-007 remain eligible under unchanged proof. | test_fix_local.py |
| P18-T005 | replace-schema-reference — exact plan | "fetch_from": "customer.custmer_name" → "fetch_from": "customer.customer_name"; Relationship and fetch path validated under overlay; no schema mutation outside selected member. | test_fix_local.py |
| P18-T006 | replace-schema-reference — rejection matrix | unknown target, nonstring/missing options, wrong target kind, duplicate member, link resolves to incompatible downstream field; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T007 | install-app — exact plan | site dev.localhost lacks indexed extra_app → intent argv: [bench, --site, dev.localhost, install-app, extra_app]; Only actual confirmed dispatch; refresh site state after outcome, never claim installation from intent. | test_fix_cross_file.py |
| P18-T008 | install-app — rejection matrix | unknown membership, app not owned by verified bench, shell metacharacter/path, unavailable guarded argv, already installed; no executable plan; exact closed ActionReason and no writes. | test_fix_cross_file.py |
| P18-T009 | single-read — exact plan | frappe.db.get_value("System Settings", None, "country") → frappe.db.get_single_value("System Settings", "country"); Same scalar projection and verified return contract; no surviving DT-004 on call. | test_fix_local.py |
| P18-T010 | single-read — rejection matrix | regular DocType, list/tuple/map projection, dynamic name evaluation, incompatible return/await behavior; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T011 | single-write — exact plan | frappe.db.set_value("System Settings", None, "country", "India") → frappe.db.set_single_value("System Settings", "country", "India"); Same field/value and verified runtime contract; no DT-006. | test_fix_local.py |
| P18-T012 | single-write — rejection matrix | mapping overload, unknown flags, return contract mismatch, dynamically repeated name, ordinary DocType; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T013 | replace-hook-target — exact plan | "validate": "my_app.events.valdate" → "validate": "my_app.events.validate"; Resolved target and required kind/invocation, no newly invalid hook or collision. | test_fix_local.py |
| P18-T014 | replace-hook-target — rejection matrix | candidate unknown, incompatible signature/kind, private endpoint, computed/shared value; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T015 | replace-hook-key — exact plan | doc_events = {"Customer": {"valdate": "my_app.events.check"}} → doc_events = {"Customer": {"validate": "my_app.events.check"}}; New key available and correctly shaped; no added hook diagnostic. | test_fix_local.py |
| P18-T016 | replace-hook-key — rejection matrix | unknown version, colliding key, alias reference, unsupported handler invocation; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T017 | replace-asset — exact plan | doctype_js = {"Sales Invoice": "public/js/mian.js"} → doctype_js = {"Sales Invoice": "public/js/main.js"}; verified owning package and actual indexed same-app asset; Asset resolves under same hook path contract. | test_fix_local.py |
| P18-T018 | replace-asset — rejection matrix | wrong asset type, external URL/unknown root, traversal, alias mutation; no executable plan; exact closed ActionReason and no writes.; global app_include_js outside scope, unrelated app or missing complete owner index | test_fix_local.py |
| P18-T019 | replace-compatible-api — exact plan | verified_api.old(value) → verified_api.new(value); Same invocation semantics and no availability/deprecation finding at target. | test_fix_local.py |
| P18-T020 | replace-compatible-api — rejection matrix | replacement string alone, receiver/import changes, differing return/defaults, unavailable replacement; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T021 | replace-compatible-hook — exact plan | verified deprecated event key old_event → verified equivalent event key new_event; Equivalent available hook registration; no new hook problems. | test_fix_local.py |
| P18-T022 | replace-compatible-hook — rejection matrix | mixin versus replacement, changed signature, unknown version, duplicate keys; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T023 | rename-keyword — exact plan | frappe.get_all("ToDo", limit_start=10) → frappe.get_all("ToDo", offset=10); Same argument binding; deprecated keyword gone. | test_fix_local.py |
| P18-T024 | rename-keyword — rejection matrix | v15 or uncertain version, offset already present, unproven equivalence; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T025 | replace-call-target — exact plan | frappe.enqueue("my_app.jobs.proces", order_id="A") → frappe.enqueue("my_app.jobs.process", order_id="A"); Target usable and signature valid for actual invocation; no new API errors. | test_fix_local.py |
| P18-T026 | replace-call-target — rejection matrix | private required endpoint, wrong kind, missing required payload, unknown effective controller; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T027 | supply-required-arguments — exact plan | frappe.enqueue("my_app.jobs.process") → frappe.enqueue("my_app.jobs.process", order_id="A"); All missing required parameters bound; existing argument bindings unchanged. | test_fix_local.py |
| P18-T028 | supply-required-arguments — rejection matrix | args map forwarding unknown, missing/extra values, unrepresentable required slot, arbitrary expressions; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T029 | remove-manual-commit — exact plan | self.update_values() frappe.db.commit() → self.update_values(); Target commit absent; valid suite, explicit transaction proof and confirmation. | test_fix_local.py |
| P18-T030 | remove-manual-commit — rejection matrix | sole suite, expression value used, inline statement, required commit or unknown transaction ownership; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T031 | enqueue-after-commit — exact plan | frappe.enqueue("my_app.jobs.update") → frappe.enqueue("my_app.jobs.update", enqueue_after_commit=True); Verified deferred invocation; target timing finding gone. | test_fix_local.py |
| P18-T032 | enqueue-after-commit — rejection matrix | structural-unbound identity, explicit control, unknown **kwargs, incompatible caller/transaction; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T033 | scaffold-patch — exact plan | my_app.patches.fix_balance (module absent) → new my_app/patches/fix_balance.py: def execute():     """TODO: implement migration."""     pass ; ResourceAbsentThenCreated; execute callable present; original registration identity preserved. | test_fix_cross_file.py |
| P18-T034 | scaffold-patch — rejection matrix | module noncallable, existing file, missing parent package, unauthorized/core root, symlink/unsaved conflict; no executable plan; exact closed ActionReason and no writes. | test_fix_cross_file.py |
| P18-T035 | register-patch — exact plan | [pre_model_sync] [post_model_sync]  → [pre_model_sync] [post_model_sync] my_app.patches.fix_balance ; RegistrationIdentityPreserved for old entries; selected module exactly once in chosen phase; target reverse warning gone. | test_fix_cross_file.py |
| P18-T036 | register-patch — rejection matrix | unknown/invalid patch file, duplicate registration, phase not selected, changed old execution key; no executable plan; exact closed ActionReason and no writes. | test_fix_cross_file.py |
| P18-T037 | correct-patch-section — exact plan | [post_model_syn] my_app.patches.fix_balance → [post_model_sync] my_app.patches.fix_balance; Valid grammar and selected phase; existing execution keys unchanged. | test_fix_local.py |
| P18-T038 | correct-patch-section — rejection matrix | duplicate section, ambiguous body, invalid module/payload, changed execution key; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T039 | add-fixture-filter — exact plan | fixtures = ["Custom Field"] → fixtures = [{"dt": "Custom Field", "filters": [["module", "=", "My App"]]}]; Valid nonempty predicate, same fixture target; no new field/fixture finding. | test_fix_local.py |
| P18-T040 | add-fixture-filter — rejection matrix | unknown filter state, dynamic/shared value, invalid schema/operator, opaque ** expansion; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T041 | use-includes — exact plan | in_list([1, 2], 2) → [1, 2].includes(2); Verified equivalent result and evaluation; no legacy helper finding. | test_fix_local.py |
| P18-T042 | use-includes — rejection matrix | unknown collection, custom includes, effects/property lookup, unsupported helper comparison semantics; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T043 | unwrap-get-doc-dict — exact plan | frappe.get_doc(dict(doctype="ToDo", description="Task")) → frappe.get_doc(doctype="ToDo", description="Task"); Same document construction semantics; no new DT/API finding. | test_fix_local.py |
| P18-T044 | unwrap-get-doc-dict — rejection matrix | for_update/control keyword, **data, unknown overload, shadowed dict; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T045 | remove-debug-argument — exact plan | frappe.get_all("ToDo", debug=True) → frappe.get_all("ToDo"); Same other argument roles; debug omitted and disabled by verified default. | test_fix_local.py |
| P18-T046 | remove-debug-argument — rejection matrix | unknown receiver, required debug parameter, comments lost, ambiguous unpack; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T047 | replace-cache-method — exact plan | frappe.cache.get(key) → frappe.cache.get_value(key); Verified site-aware semantics for selected use; no raw-cache finding. | test_fix_local.py |
| P18-T048 | replace-cache-method — rejection matrix | unknown cache origin, differing expiry or serialization, return use incompatible; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T049 | remove-duplicate-key — exact plan | {"a": 1, "a": 2} → {"a": 2}; Last value and observed key/order semantics preserved; selected duplicate group gone. | test_fix_local.py |
| P18-T050 | remove-duplicate-key — rejection matrix | side-effecting earlier value, 1 versus True key identity, intervening keys with observable order, spread; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T051 | use-local-proxy — exact plan | frappe.flags = flags → frappe.local.flags = flags; Actual local target and preserved RHS; no proxy overwrite finding. | test_fix_local.py |
| P18-T052 | use-local-proxy — rejection matrix | shadowed frappe, unverified proxy mapping, complex target assignment; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T053 | keyword-orderby — exact plan | query.orderby("creation", Order.desc) → query.orderby("creation", order=Order.desc); Verified binder maps same field list and order; no positional-order finding. | test_fix_local.py |
| P18-T054 | keyword-orderby — rejection matrix | unbound structural receiver, duplicate order, unsupported enum; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T055 | replace-cur-frm — exact plan | frappe.ui.form.on("Sales Invoice", {refresh(form) { cur_frm.refresh(); }}); → frappe.ui.form.on("Sales Invoice", {refresh(form) { form.refresh(); }});; exactly one eligible binding; No global reference at occurrence; valid lexical form receiver, property key unchanged. | test_fix_local.py |
| P18-T056 | replace-cur-frm — rejection matrix | no proven form binding, write to global, stale binding, parent/child mismatch; no executable plan; exact closed ActionReason and no writes.; two distinct eligible aliases reject ambiguous-target; no INDEXED selection | test_fix_local.py |
| P18-T057 | use-fresh-document — exact plan | doc = frappe.get_cached_doc("System Settings") doc.country = "India" → doc = frappe.get_doc("System Settings") doc.country = "India"; Selected mutation uses fresh origin; other affected alias behavior explicitly reviewed. | test_fix_local.py |
| P18-T058 | use-fresh-document — rejection matrix | shared/escaping origin, other reads depend on cached identity, unknown args, multiple mutated objects; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T059 | parameterize-sql — exact plan | frappe.db.sql(f"SELECT name FROM tabCustomer WHERE name = '{name}'") → frappe.db.sql("SELECT name FROM tabCustomer WHERE name = %s", (name,)); Verified value binding and preserved query/operand semantics; no SQL interpolation finding; no new argument diagnostics. | test_fix_local.py |
| P18-T060 | parameterize-sql — rejection matrix | identifier/fragment interpolation, unknown dialect, existing values, format conversion/side effects, shared origin; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T061 | add-rate-limiter — exact plan | @frappe.whitelist(allow_guest=True) def get_status(): ... → illustrative only after verification: @frappe.whitelist(allow_guest=True) @rate_limit(limit=chosen_limit, seconds=chosen_seconds) def get_status(): ...; RequiredSemanticProof rate limit observed; allow independent guest exposure or missing validation finding to remain; no new unrelated finding. | test_fix_local.py |
| P18-T062 | add-rate-limiter — rejection matrix | guest-exposure-only evidence, validation-only reason, unknown API/order/scope, existing opaque limiter; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T063 | enforce-permission-throw — exact plan | frappe.has_permission("ToDo", "read") → frappe.has_permission("ToDo", "read", throw=True); Throw argument bound true and target review finding gone; do not certify authorization. | test_fix_local.py |
| P18-T064 | enforce-permission-throw — rejection matrix | consumed result, explicit throw, unknown signature or caught exception context undermining intended enforcement; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T065 | scope-realtime-event — exact plan | frappe.publish_realtime("updated") → frappe.publish_realtime("updated", user="alice@example.invalid"); Selected scope actually bound; no unscoped finding; do not claim access restriction proven. | test_fix_local.py |
| P18-T066 | scope-realtime-event — rejection matrix | unknown effective scope, unsupported room/doctype combination, dynamic source snippets, uncertain audience; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T067 | use-test-whitelist — exact plan | @frappe.whitelist() def test_endpoint(): ... → @whitelist_for_tests() def test_endpoint(): ...; Verified test-only decorator applied, no unprotected-test finding. | test_fix_local.py |
| P18-T068 | use-test-whitelist — rejection matrix | unknown decorator origin/version, guest or method arguments not supported, non-test path, order uncertainty; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T069 | stringify-exception — exact plan | _("Error: {0}").format(e) → _("Error: {0}").format(str(e)); Selected raw exception argument removed; other arguments unchanged; no security guarantee. | test_fix_local.py |
| P18-T070 | stringify-exception — rejection matrix | shadowed str, uncertain handler binding, custom format semantics not compatible; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T071 | annotate-endpoint-parameter — exact plan | def get_order(name): → def get_order(name: str):; Selected annotation exists and all other parameters unchanged; explicit conversion review. | test_fix_local.py |
| P18-T072 | annotate-endpoint-parameter — rejection matrix | type unknown or shadowed, runtime conversion unverified, caller incompatible, unsupported variadic conversion; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T073 | restrict-http-methods — exact plan | @frappe.whitelist() → @frappe.whitelist(methods=["POST"]); No safe-method acceptance under verified contract; remove affected SEC-015 group, preserve independent guest/transaction diagnostics. | test_fix_local.py |
| P18-T074 | restrict-http-methods — rejection matrix | unknown methods or decorator wrappers, unsafe caller compatibility unresolved, empty set, duplicated methods; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T075 | remove-empty-translation — exact plan | _ ("") → ""; Exact empty string result and target empty-key finding gone. | test_fix_local.py |
| P18-T076 | remove-empty-translation — rejection matrix | extra args, translator can return different value, statement directive/docstring hazard; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T077 | remove-placeholder-wrapper — exact plan | _("{0}").format(name) → "{0}".format(name); Same output, operand count/order and format behavior under verified key contract. | test_fix_local.py |
| P18-T078 | remove-placeholder-wrapper — rejection matrix | bare placeholder call, unknown translation mapping, extra context, format/coercion uncertainty; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T079 | extract-translation-whitespace — exact plan | _(" Welcome ") → (" " + _("Welcome") + " "); Exact boundary characters preserved and key no longer starts/ends in space/tab; no new split finding under P16. | test_fix_local.py |
| P18-T080 | extract-translation-whitespace — rejection matrix | all whitespace, uncertain catalogue/format behavior, comment loss, invalid encoding; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T081 | format-python-after-translation — exact plan | _(f"Welcome {name}") → _("Welcome {0}").format(name); Same reviewed formatting intent, verified operand mapping/order, no format-before-translation finding. | test_fix_local.py |
| P18-T082 | format-python-after-translation — rejection matrix | unknown coercion, dynamic width/spec, shared assigned origin, side-effecting operand, mixed placeholder numbering; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T083 | format-js-after-translation — exact plan | __(`Welcome ${name}`) → __("Welcome {0}", [name]); Verified placeholder map and round-trip source; no surviving template finding. | test_fix_local.py |
| P18-T084 | format-js-after-translation — rejection matrix | tagged template, unknown cooked segments, placeholder collision, coercion unknown, extra translation args; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T085 | merge-translation-literal — exact plan | __("Welcome" + " to ERPNext") → __("Welcome to ERPNext"); Same decoded key and wrapper args; no split-key finding. | test_fix_local.py |
| P18-T086 | merge-translation-literal — rejection matrix | translated-concat form, dynamic operand, unknown cooked value, continuation ambiguity; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T087 | wrap-label-translation — exact plan | _("{0} is required").format(self.meta.get_label("customer")) → _("{0} is required").format(_(self.meta.get_label("customer"))); Only selected label wrapped; other raw label findings remain independent. | test_fix_local.py |
| P18-T088 | wrap-label-translation — rejection matrix | unverified receiver/label type, shadowed translator, context changes; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T089 | wrap-report-label — exact plan | {"label": "Amount", "fieldname": "amount"} → {"label": _("Amount"), "fieldname": "amount"}; Same column structure with translated label; no target RP-001. | test_fix_local.py |
| P18-T090 | wrap-report-label — rejection matrix | no report metadata/user-facing proof, shadowed wrapper, duplicate/overwritten property; no executable plan; exact closed ActionReason and no writes. | test_fix_local.py |
| P18-T091 | separate-report-option — exact plan | frappe.query_reports["Order Status"] = {filters: [{fieldname: "status", fieldtype: "Select", options: [__("Open")]}]}; → frappe.query_reports["Order Status"] = {filters: [{fieldname: "status", fieldtype: "Select", options: [{label: __("Open"), value: "Open"}]}]};; actual indexed report and control proof; Stable selected value and localized label under verified control; no RP-002 at element. | test_fix_local.py |
| P18-T092 | separate-report-option — rejection matrix | unverified control/version, changed defaults/callers not reviewed, overwritten option, extra translator semantics; no executable plan; exact closed ActionReason and no writes.; bare/sibling/indirect options and missing filters containment | test_fix_local.py |
| P18-T093 | wrap-user-message — exact plan | frappe.throw("Invalid order", title="Validation failed") → frappe.throw(_("Invalid order"), title="Validation failed"); Selected argument translated; independently untranslated title/body remains; no new syntax/translation diagnostic.; Additional verified handler subcase: frappe.ui.form.on("Asset", {refresh(form) {form.add_custom_button("Transfer Asset", function() {}, "Actions");}}); → frappe.ui.form.on("Asset", {refresh(form) {form.add_custom_button(__("Transfer Asset"), function() {}, "Actions");}});; preserve callback and group | test_fix_local.py |
| P18-T094 | wrap-user-message — rejection matrix | dynamic message, shadowed translator, microtemplate, lost concat evaluation, wrong form receiver; no executable plan; exact closed ActionReason and no writes.; bare frm unknown, unrelated/shadowed form, embedded UX, opaque alias; preserve original upstream fixture | test_fix_local.py |
| P18-T095 | suppress-occurrence — exact plan | frappe.db.commit() → # frappe-ignore: FR-TX-001 frappe.db.commit(); Only explicitly reviewed canonical group(s) suppressed; no new syntax; patch identities unchanged. | test_suppression.py |
| P18-T096 | suppress-occurrence — rejection matrix | recovered/mandatory/protected, no safe token anchor, continuation/string/template, strict JSON or embedded, unpredictable collateral suppression; no executable plan; exact closed ActionReason and no writes. | test_suppression.py |
| P18-T097 | suppress-file — exact plan | rules for my_app, no suppression → suppressions: [{"paths":["my_app/api.py"],"rules":["FR-TX-001"],"reason":"Reviewed transaction"}]; PolicyEffectVerified at chosen scope and no unrelated property change. | test_policy.py |
| P18-T098 | suppress-file — rejection matrix | unknown path/owner/site, mandatory ID, invalid raw config, untrusted repository, unsupported guarded update; no executable plan; exact closed ActionReason and no writes. | test_policy.py |
| P18-T099 | suppress-app — exact plan | app suppressions absent → suppressions: [{"paths":["**"],"rules":["FR-QL-006"],"reason":"Reviewed debugging policy"}]; PolicyEffectVerified; only intended app layer changes. | test_policy.py |
| P18-T100 | suppress-app — rejection matrix | unknown app/site, duplicate effective suppression, invalid scope, shadowed/unavailable effect; no executable plan; exact closed ActionReason and no writes. | test_policy.py |
| P18-T101 | disable-global-rule — exact plan | rules: {"FR-PF-001":{"severity":"info"}} → rules: {"FR-PF-001":{"severity":"info","enabled":false}}; Exact rule property changed; preview actual hierarchy, other rules unchanged. | test_policy.py |
| P18-T102 | disable-global-rule — rejection matrix | mandatory, stale settings, unsupported guarded update, current scope unaffected; no executable plan; exact closed ActionReason and no writes. | test_policy.py |
| P18-T103 | set-app-rule-severity — exact plan | rules: {"FR-PF-001":{"enabled":true}} → rules: {"FR-PF-001":{"enabled":true,"severity":"info"}}; Effective severity preview correct; unrelated properties preserved. | test_policy.py |
| P18-T104 | set-app-rule-severity — rejection matrix | unknown app/site, no effect due to higher precedence, invalid target, unavailable guarded update; no executable plan; exact closed ActionReason and no writes. | test_policy.py |
| P18-T105 | reset-app-override — exact plan | apps.my_app.rules[FR-PF-001] = {severity: info} → remove that selected rules entry; inherit parent; PolicyEffectVerified including restored inheritance and exact selected scope. | test_policy.py |
| P18-T106 | reset-app-override — rejection matrix | target missing, repository selected, stale raw snapshot, no effect; no executable plan; exact closed ActionReason and no writes. | test_policy.py |
| P18-T107 | open-app-config — exact plan | my_app owns finding; policy exists → open authorized my_app/frappe-diagnostics.json; No source write or policy change; exact authorized location only. | test_policy.py |
| P18-T108 | open-app-config — rejection matrix | unknown root, denied path, navigation unsupported; no executable plan; exact closed ActionReason and no writes. | test_policy.py |
| P18-T109 | review-finding — exact plan | private endpoint, incompatible hook signature or ambiguous migration → review guidance and authorized related location; unchanged source; No mutation, no execution; verified reason and scope displayed. | test_fix_planner.py |
| P18-T110 | review-finding — rejection matrix | stale or forged finding, no authorized related location for navigation (text guidance may remain); no executable plan; exact closed ActionReason and no writes. | test_fix_planner.py |
| P18-T111 | Registry completeness | All explicit branch/reason rows; 86 IDs/127 branches, all 13 F049–061 dispositions; reject duplicate action ID, incompatible subject/field or reason; no alias IDs. | test_fix_planner.py |
| P18-T112 | Branch survival | SEC-001 native survives nosemgrep; upstream-only proof absent; guest-exposure-only never offers rate limiter; message title and body distinct. | test_fix_planner.py |
| P18-T113 | String and span encoding | Python quotes/backslash/CRLF/non-BMP, JS U+2028/U+2029, escaped JSON surrogate pair and eval prefix; exact decode round trip and root spans; reject lossy mapping. | test_fix_edits.py |
| P18-T114 | Import guard | Existing from frappe import _, verified alias, no import + safe insertion after future imports, shadowed parameter, conflicting import, conditional import, module docstring; exact bytes and no duplicate imports. | test_fix_local.py |
| P18-T115 | Delimiter and comment guard | First/middle/last argument, trailing comma, multiline comments and semicolon statement; exact edits only if comments preserved; otherwise no action. | test_fix_local.py |
| P18-T116 | Structured choice schema | MissingValues, FixturePredicate, UnsafeMethods exact closed tags; reject extra fields, arbitrary code, bool-as-int, nonfinite float, unknown indexed handle and over-bound input. | test_fix_planner.py |
| P18-T117 | Partial remediation | Rate limiter removes addressed missing-rate proof while guest-exposure remains; native missing validation may remain; preview residual finding; no misleading fixed-all state. | test_fix_planner.py |
| P18-T118 | Patch phase and execution key | Plain pre append, reviewed plain→sectioned post conversion, missing file exclusive create, CRLF and #2 suffix preserved; invalid phase/opaque prefix no plan. | test_fix_cross_file.py |
| P18-T119 | Scope and raw revision | App/site-app/repository explicit destination, additive suppression, higher-precedence shadow, saved config differs from buffer; no blind update, no unintended property deletion. | test_policy.py |
| P18-T120 | Fix All approved subset | Explicit manual frappe-vscode.fixAllDiagnostics only; no source.fixAll family. Only rename-keyword and equivalence-certified API/hook variants; reviewed edits and import/resource/config excluded; overlap rejects both; combined overlay no new diagnostics or incomplete coverage. | test_fix_planner.py |
| P18-T121 | Host application gate | P20 capability absent denies even SAFE_LOCAL; version mismatch, ABA, symlink and policy changes invalidate; create exists at apply denies, partial outcome accurately reported. | test_lsp_actions.py |
| P18-T122 | Command dispatch | InstallAppIntent constructed from verified identities, display exact argv and cwd, cancel/no host guard no process, actual failure no success claim, re-read membership on completion. | test_lsp_actions.py |
| P18-T123 | Scale and bounded choices | 100 apps/100000 files synthetic; selected findings only; bounded candidate ranking and request-local overlay; unrelated app no rescans; budget rejection no partial executable plan. | test_fix_planner.py |
| P18-T124 | Existing regression migration | Exact multiline keyword and proven jenv rename, get_lazy_doc metadata-only denial, extend-to-override denial, actual callback form replacement reviewed, canonical suppression; old dispatcher absent. | test_lsp_actions.py |
| P18-T125 | Scaffold adapter parity | Existing explicit scaffold uses same patch insertion planner, no TS parallel parser; no unexpected writes on invalid/missing guard; retain independent snippet/whitelist scaffold behavior. | typescript/test/diagnostics.test.ts |
| P18-T126 | Transport isolation | MCP validation never executes/plans writes from diagnostic content; LSP inert refs; cancel clears plan; user consent exact digest. | test_mcp_validation.py |

Total: 126 mandatory P18 scenario families (110 individual action families plus 16 shared/integration families); all prior 729 preserved. No deferred verification cases promoted.

Test module paths: use `python/tests/diagnostics/test_fix_planner.py`, `test_fix_edits.py`, `test_fix_local.py`, `test_fix_cross_file.py` under that same diagnostics directory; P17 test ownership for policy/suppression/LSP/MCP and TypeScript integration remains authoritative. The two individual-provider test files are proposed scoped additions to the P02 test disposition, not new production modules. P21 pins exact test invocations and P22 verifies scale; no host execution now.

#### CR22 — Correction-specific acceptance subcases

C31 independent workflow subcases under existing P11/P17/P19/P20 families as P23-AX; no new action identity. C24 exact suggestion/command proofs and C25–C28 native fixtures integrated above.

#### P23-AO-C24-C29-C30-normative-delta — operative technical contract

#### C24 — Suggestion identity

In P07 §3 replace the operative field `candidate_names` with `candidates:texts` (the existing P05 doctype-reference suggestion field). In P05 exhaustive DT-001 schemas and all four producer branches, permit only optional `candidates:texts` as suggestion payload. `doctype:text`, `reference_role:text`, `reason:text` remain the pending manifest minimum; `reference_role` branch vocabulary still needs individual closure. `app:text`, `site:text` required together for proven app-not-installed; not-indexed suggestion search follows P07-A §1.2 (64 candidates, deterministic ranking, threshold .60, max five, actual authorized effective scope). Candidate list, when present, is ordered unique canonical names with exact proof, nonempty, max five; omitted when no proven candidate or search unavailable. No null, old key, alias or mixed payload. Suggestions are not necessary for detection and are not installed-app evidence. No candidate list for app-not-installed; use exact independent membership proof. P18-A replace-doctype rederives current ranked eligible INDEXED choice from same authorized scope; no automatic choose-first, alias/shared-origin edit, duplicate hook key or introduced dependent field error. Install-app consumes proven app/site, not suggestion list. P19 record codec and P20 LSP/MCP field validation reject legacy names and mixed payload; invalidate incompatible diagnostic build/codec records without migrating them. No extra schema/table. P07-A similar_fields stays on actual owner and existing role; DT-002/007 field-kind/child/candidate correlations still need exact individual adjudication. Original requirements FR-DT-001/002 and quick actions retained. C24 naming resolved, not full DT closure.

#### C29 — Suppression unavailable service outcome

Add the following member to P05 §5 `IssueReason` (no diagnostic ID, parser reason, evidence reason or alias):

```python
SUPPRESSION_UNAVAILABLE = 'suppression_unavailable'
```

The P06-B §1.2 step 5 suppression phase emits `ValidationIssue(reason=IssueReason.SUPPRESSION_UNAVAILABLE, message='Suppression status could not be established.', branch=affected_branch, capability=actual_known_capability_or_None, span=actual_authorized_root_anchor_or_None, detail_code=None)`. Fixed message is a selected sanitized design value; it contains no source text, paths or provider exception. Branch is required for this reason. Optional capability and span only from actual authorized capture, never invented. This is service-level uncertainty in suppression association, not a new P04 parser FactIssue detail code. Preserve existing FactIssue enum unless a separate correction demonstrates need. Use deterministic existing issue ordering/dedup for the branch and span; ordinary evidence can survive if independently suppression-proven. Do not change detector evaluation state/raw counts. Withhold only affected uncertain evidence, update surviving counts according to existing P05/P06 partial coverage contract; preserve null/unknown if the final count is not established rather than manufacturing zero. If otherwise complete, overall status partial; terminal access/rejection/cancellation/stale rules retain precedence. Mandatory syntax bypasses suppression, as does known no-comments host JSON policy in the sense of no applicable inline directive; eligible mapped embedded units follow actual P06 unit policy. No affected candidates means no new issue or partial solely due to unavailable comment facts. No raw scan fallback. No action from the issue itself or withheld evidence.

P19-B cache codec accepts canonical IssueReason as a typed issue but refuses persistent partial outcomes, including partial with zero findings. An inconsistent complete record carrying this issue is rejected. Existing source digest, build compatibility and committed-index transaction guards remain. P20 LSP status/coverage and MCP IssueView carry canonical reason, sanitized message, exact branch and proven optional fields, using existing bounded transport; no new protocol key or diagnostic. MCP partial is not clean even when zero findings; existing truncation counts preserve issue omission semantics. P17/P18 guidance requires surviving finding, never protected/withheld evidence. Verify P06-T34 and existing P20 issue/status/coverage serialization plus P19 cache rejection. No new capability or execution result.

#### C30 — Mandatory syntax anchor and exhaustive syntax schemas

Amend P06-B §1.2's zero-length restriction: in addition to existing source-level or EOF cases, a *confirmed* FR-SYS-001 parser insertion at a proven interior root boundary may use zero-width `subject_span`, `primary_span` and required `suppression_span`, all equal to `[p,p)`. This is a narrow schema representation exception, not suppression eligibility. P04 SourceMap validation applies to both endpoints: no split UTF-8 scalar, UTF-16 surrogate or CRLF pair, no clamping, no guessed neighbor token. P05 normalizer and codec reject an interior zero-width anchor for ordinary evidence. For nonempty mandatory syntax region use the same actual confirmed region for subject, primary and suppression. Optional `error_region` only if it is the exact independently proven actual parser region in the same root/source; absent when not proven, no synthetic range. Optional `expected_token` only exact bounded grammar token label independently provided by the trusted grammar/confirmation source, not extracted from arbitrary exception messages, omitted when unavailable. No generic optional inheritance or `reason` on syntax evidence.

| Branch | Subject kind | Required fields and exact allowed pair | Optional fields | Domain and proof |
|---|---|---|---|---|
| FR-SYS-001/python | syntax-region | parser:text, error_kind:text; (parso, confirmed-syntax), (cpython, confirmed-syntax) | expected_token:text, error_region:span | Requested supported Python grammar, confirmed syntax only; Parso recovery alone insufficient, CPython only runtime-compatible syntax verdict, no execution or semantic parser fallback |
| FR-SYS-001/javascript | syntax-region | parser:text, error_kind:text; (tree-sitter-javascript, error-node), (tree-sitter-javascript, missing-node) | expected_token:text, error_region:span | Verified trusted ERROR/MISSING from selected grammar, no claim of all early errors; missing-node exact insertion boundary |
| FR-SYS-001/json | syntax-region | parser:text, error_kind:text; (strict-json, invalid-json) | expected_token:text, error_region:span | First trustworthy structural error in strict JSON; duplicate members not syntax; valid zero-width insertion permitted; unavailable mapping alone not invalid JSON |
| FR-SYS-001/embedded-expression | syntax-region | parser:text, error_kind:text; (tree-sitter-javascript, error-node), (tree-sitter-javascript, missing-node), (tree-sitter-javascript, invalid-expression-shape) | expected_token:text, error_region:span | Only approved mapped eligible embedded JS unit; invalid-expression-shape only expression mode, not program; subtract synthetic wrapper and add actual prefix through boundary mapping, all ranges host mapped; synthetic/unmappable evidence withheld with existing issue/partial, no fabricated syntax |

All four: CONFIRMED_SYNTAX; empty discriminator; mandatory error, no Semgrep selector; exact root SourceIdentity; no related location invented. Subject/primary/suppression equality for zero-width confirmed insertion; actual nonempty confirmed region otherwise. Preserve distinct parser/error-kind evidence per approved P05 grouping, no fabricated duplicate finding. Unknown parser import/grammar/encoding or unconfirmed recovery -> appropriate unavailable/partial service outcome, not syntax. Review-finding only via exact syntax-guidance EvidenceRequirement, ordinary reasons empty, syntax_pairs exactly above, fields=() in consumer (full producer schema still validated). No suppress-occurrence/file/app, severity, disable, reset or ordinary guidance provider allocation for mandatory syntax. No code edit. Mandatory survives disabled master, invalid ordinary policy, and nearby directives; authorized source/read still prerequisite. LSP UTF-16 and MCP code-point projection retain equal endpoints; no widen-to-one-character display hack. Existing source-level core advisory untouched.

Required checks: P04-A coordinate and grammar confirmation, P04-B trusted ERROR/MISSING, P04-C strict JSON and embedded raw boundary mapping, P06-T32 mandatory syntax immunity, P20 exact wire ranges and typed syntax-guidance selector, P19 codec invalid enum/range/build and partial cache refusal. Verify zero-width at interior, EOF, astral-character boundary, CRLF-adjacent valid boundary, embedded raw escaped/paired-surrogate boundary; reject interior split escape, synthetic-only prefix/suffix and malformed offsets. All are correction sub-obligations, not replacement scenario IDs. Native Tree-sitter, grammar pins, host rendering and runtime test gates remain unverified.

#### Integration and residual review

C12 diagnostic existing-parent-only scaffold and ordinary guarded host operations unchanged; C31 independent-only ordered directory/file operations and receipt are binding as specified in WP-04-B/WP-05/WP-06. C14 complete-only persistence, exact issue enum, range validation and record-build invalidation use SIDX-01 current storage and guards. C18 existing P05/P06/P19/P20 owners and exact admitted paths remain binding; C20 current surviving evidence, complete prospective overlay and affected-consumer proof mandatory. C24 candidate is display/choice input, not proof. Preserve all exact integrated 127 branch schemas, 988 ordinary/syntax allocations and 55 provider identities. Runtime and host qualification, P06-D deferral and genuine residual gates remain pending; no additional planning archive or authoring-stage approval.

#### P23-AQ-doctype-field-and-syntax-normative-delta — operative technical contract

#### 1. Authority, baseline and status

C01–C31 are integrated approved design contracts in the frozen baseline; preserve the 28 P23-AN acceptance identities and the exact current amendments, without any separate CR17/CR18 archive dependency. This section retains the applicable exact normative producer/action clauses; existing path, proof and actual runtime qualification gates remain.

The integrated current registry contains 127 branch schemas, 55 provider identities and 988 exact shared allocations; preserve C23–C31, including C24/C29/C30 and independent-only C31, as approved design. No fixture identity changes; actual registry/host/runtime qualification remains pending.

#### 2. Common exact evidence and anchors (P05/P07 amendments)

The ten rows below replace all earlier generic/incomplete field summaries for these exact BranchRefs only. Field allowlists exhaustive; no generic optional inheritance. `reference_role` is the only role key for these ten producers (matching P07/P18/CR17); retire base `role` only for these schemas, not other subject kinds. `candidates:texts` only; reject candidate_names, role aliases, null, extra keys, mixed fields or wrong FieldKind. Use actual captured canonical owner for resolved fields, exact decoded authored missing DocType for DT-001, exact requested field component for DT-002/007 (case-sensitive). Optional values omitted, never invented. Strings obey existing P05/P22 bounds; no raw source bodies. Proof EXACT or independently RECOVERED_PROVEN; latter not executable. Mandatory syntax CONFIRMED_SYNTAX never used here.

Subject and primary equal the exact use occurrence (literal including delimiters, or reversible proven component span, identifier/member token); no full-call subject fallback for reference finding. When component cannot be mapped independently but full literal use and semantic component are proven, use actual full literal span for display/subject, never invent interior range or grant edit; if actual occurrence itself cannot be established, partial. Related origin only actual authorized source from same capture; never substitute for use or edit. Suppression span exact owning call/member or source-local registration/fixture entry starting at its actual token, not the alias definition or displayed field line. Embedded spans map both endpoints through the same unit before any transport. For member-only access use the complete proven member-access expression as suppression construct. Ordinary zero-width interior spans forbidden. Preserve P06 canonical group union and per-unit logical line semantics.

Discriminator empty unless multiple independent same-rule resolved targets share one physical subject span. For such group use stable semantic owner/target and role (not branch ID, severity, order, hash, source text or index). Exact serialization decision for this delta: `target:<N>:<target>:<reference_role>`, where N is Unicode-code-point length of exact canonical target/owner text in decimal without leading zeroes. Use exact requested decoded DocType for unresolved DT-001 target; use resolved owner for DT-002/007. Same target and role at one span dedups, distinct targets/roles retain identities. For same physical span representing two distinct field components on same owner, include field identity via `target:<N>:<target>:<reference_role>:field:<M>:<field>` for all independent component subjects in that group; only when necessary to preserve P07 independent violations. Bounds checked by P05/P22, no truncation or collision; inability to encode exact identity marks affected evidence incomplete. This concrete serialization is a representation choice under C05, not a new detector. P06 still selects final evidence only after suppression. Unknown dynamic values, missing prerequisite, inaccessible/denied metadata and unsupported relevant role never become a fabricated ABSENT match. Preserve P05 branch evaluation and dependency accounting.

#### 3. Exact branch allowlists and role mapping

| Rule | Branch | Kind | Reason | Required fields | Optional/conditional fields | Subject/primary/suppression | Specific providers | Closed correlation |
|---|---|---|---|---|---|---|---|---|
| FR-DT-001 | python-reference | doctype-reference | not-indexed; app-not-installed | doctype:text, reference_role:text, reason:text | candidates:texts (not-indexed only); app:text, site:text (both mandatory for app-not-installed, forbidden for not-indexed) | exact reference use; primary=same occurrence; suppression=actual owning call/registration; discriminator per §2 | replace-doctype; install-app | PYTHON. reference_role in {doctype, single-doctype, secondary-doctype, document-dict, qualified-filter}; role precedence and proof §3. Exact decoded target at independently bound occurrence, not record name. Qualified quadruple owner checked independently. Not-indexed vs app-not-installed mutually exclusive per §4. |
| FR-DT-001 | javascript-reference | doctype-reference | not-indexed; app-not-installed | doctype:text, reference_role:text, reason:text | candidates:texts (not-indexed only); app:text, site:text (both mandatory for app-not-installed, forbidden for not-indexed) | exact reference use; primary=same occurrence; suppression=actual owning call/registration; discriminator per §2 | replace-doctype; install-app | JAVASCRIPT. reference_role in {doctype, single-doctype, secondary-doctype, document-dict, qualified-filter, form-registration}; actual verified JS registry slot or form registration, not inherited handler repetition; document-dict only for proven supported document-object role. No embedded DT-001 branch. §3/4. |
| FR-DT-001 | hook-key | doctype-reference | not-indexed; app-not-installed | doctype:text, reference_role:text, reason:text | candidates:texts (not-indexed only); app:text, site:text (both mandatory for app-not-installed, forbidden for not-indexed) | exact source-local key/list member use; primary=same; suppression=owning registration; discriminator per §2 | replace-doctype; install-app | HOOKS, hooks-file. reference_role in {doc-events, doctype-class-map, doctype-callable-map, doctype-asset-map, doctype-list}; actual HookShape in current verified registry; only supported wildcard exempt. Static indirect use retains source-local provenance. No scheduler/whitelisted-target/arbitrary key. §3/4. |
| FR-DT-001 | fixture-doctype | doctype-reference | not-indexed; app-not-installed | doctype:text, reference_role:text, reason:text | candidates:texts (not-indexed only); app:text, site:text (both mandatory for app-not-installed, forbidden for not-indexed) | exact fixture target value occurrence; primary=same; suppression=owning entry/registration; discriminator per §2 | replace-doctype; install-app | HOOKS, hooks-file. reference_role in {fixture-string, fixture-dt, fixture-doctype}; latter only actual verified supported alias. No unrelated mapping key; verified ordered occurrence, opaque partial. §3/4. |
| FR-DT-002 | python-reference | field-reference | missing-field | doctype:text, field:text, reference_role:text, reason:text | child_doctype:text (only proven child relation); candidates:texts (same effective owner and role); field_kind:text allowed only with independently proven actual kind, therefore absent for missing-field (no expected-kind substitute) | exact field use; primary=same occurrence; suppression=owning call/member/registration; discriminator per §2 | replace-field | PYTHON. reference_role in {field, projection, filter, field-map, table, child-row, doc-attribute, doc-method}. Doc-method only actual field operand, never method-name slot. Resolve actual owner independently; absent field proof §5. For projection/qualified filter use exact component if reversible; table operand missing stays DT-002, not DT-007. Child target independently verified. |
| FR-DT-002 | javascript-reference | field-reference | missing-field | doctype:text, field:text, reference_role:text, reason:text | child_doctype:text (only proven child relation); candidates:texts (same effective owner and role); field_kind:text allowed only with independently proven actual kind, therefore absent for missing-field (no expected-kind substitute) | exact field use; primary=same occurrence; suppression=owning call/member/registration; discriminator per §2 | replace-field | JAVASCRIPT. reference_role in {field, projection, filter, field-map, table, child-row, doc-attribute, doc-method}; only roles actually proven by captured JS registry/receiver facts. Form context not based on variable spelling, cdt/cdn only proven child bindings; no arbitrary object property. §5. |
| FR-DT-002 | expression-reference | field-reference | missing-field | doctype:text, field:text, reference_role:text, reason:text | child_doctype:text (only proven child relation); candidates:texts (same effective owner and role); field_kind:text allowed only with independently proven actual kind, therefore absent for missing-field (no expected-kind substitute) | exact host-mapped field use and local owning anchor mapped to root; discriminator per §2 | replace-field | EMBEDDED_JS, eligible-embedded-unit. Expression mode reference_role=embedded-doc for verified owner doc.field or doc[constant]; program mode (verified Client Script) same JS roles {field, projection, filter, field-map, table, child-row, doc-attribute, doc-method} as standalone, with actual bound owner. No new source domain or embedded DT-007. Unmappable required span partial. §5/6. |
| FR-DT-002 | fixture-filter | field-reference | missing-field | doctype:text, field:text, reference_role:text, reason:text | child_doctype:text (only proven child relation); candidates:texts (same effective owner and role); field_kind:text allowed only with independently proven actual kind, therefore absent for missing-field (no expected-kind substitute) | exact filter key/field operand; primary=same; suppression=owning fixture registration; discriminator per §2 | replace-field | HOOKS, hooks-file. reference_role=fixture-filter; direct mapping key or supported filter field operand in actual fixture entry; explicit verified qualifier may change actual owner. No operator/value, unknown filter shape partial. §5. |
| FR-DT-007 | python-table-operation | field-reference | not-table-field | doctype:text, field:text, reference_role:text, reason:text, field_kind:text | candidates:texts (compatible same-owner table fields only); child_doctype forbidden for wrong-kind subject | exact table operand use; primary=same; suppression=owning call; discriminator per §2 | replace-field | PYTHON. reference_role=table only, PRESENT field with proven non-table kind. field_kind exact validated effective schema kind or Standard/Runtime per §5; no fabricated Data, no Table/Table MultiSelect, no missing/unknown. Candidate table and child proof kept separate, not subject child_doctype. Actual approved API table roles only, §7. |
| FR-DT-007 | javascript-table-operation | field-reference | not-table-field | doctype:text, field:text, reference_role:text, reason:text, field_kind:text | candidates:texts (compatible same-owner table fields only); child_doctype forbidden for wrong-kind subject | exact table operand use; primary=same; suppression=owning call; discriminator per §2 | replace-field | JAVASCRIPT. reference_role=table only, PRESENT field with proven non-table kind. field_kind exact validated effective schema kind or Standard/Runtime per §5; no fabricated Data, no Table/Table MultiSelect, no missing/unknown. Candidate table and child proof kept separate, not subject child_doctype. Actual approved API table roles only, §7. |

##### 3.1 DocType role vocabulary

The following labels are selected closed normalized evidence codes for the existing approved extraction, not extra registry roles or API aliases. P07-A DocTypeReference.role is currently text; define its closed projection using this table. Verify actual version-applicable signature, binding and occurrence before mapping. Where multiple extraction paths represent the same occurrence, select the most specific applicable role below (form registration, document object, qualified filter, secondary, Single, ordinary); do not create two representations of the same proof. Hook/fixture roles come from actual registered shape/entry and are disjoint.

| Role | Exact existing predicate/role mapping |
|---|---|
| doctype | Verified primary ordinary ArgRole.DOCTYPE slot, positional/keyword/object property as actually supported. |
| single-doctype | Verified primary ArgRole.SINGLE_DOCTYPE slot; existence checked separately from Single type mismatch. |
| secondary-doctype | Verified registry DocType or Single DocType argument marked nonprimary, e.g. parent_doctype/reference_doctype; retain applicable Single constraint in candidate proof. |
| document-dict | Actual supported document object doctype member (P07-A document-form extraction); JS only if existing registry-backed document object is supported; not arbitrary object property. |
| qualified-filter | Explicit DocType element of supported qualified quadruple in recognized filter slot. |
| form-registration | Actual verified JS frappe.ui.form.on registration target; once at registration. |
| doc-events | HookShape.DOC_EVENTS key, wildcard only if allowed. |
| doctype-class-map | HookShape.DOCTYPE_CLASS_MAP key. |
| doctype-callable-map | HookShape.DOCTYPE_CALLABLE_MAP key. |
| doctype-asset-map | HookShape.DOCTYPE_ASSET_MAP key. |
| doctype-list | HookShape.DOCTYPE_LIST entry (not a mapping key by spelling). |
| fixture-string | Literal fixture-list entry. |
| fixture-dt | Actual fixture dict dt member value. |
| fixture-doctype | Actual supported fixture dict doctype alias value, only verified by applicable contract. |

No inferred DocType from DOCNAME, unknown receiver or dynamic target. Qualified projection syntax follows P07-A: verified exact supported qualifier is used for field ownership, unsupported/unrelated SQL alias remains excluded/indeterminate, no new speculative DT-001 rule. Verify source-local evaluated hook registration, not merged unrelated-file evidence. In JS use verified structural form target, never spelling `frm`. No secondary or Single role inferred from spelling. P06-A domains unchanged.

##### 3.2 FieldRole mapping

Retain P07-A enum values without aliases: field, projection, filter, field-map, table, child-row, doc-attribute, doc-method, embedded-doc, fixture-filter, schema-fetch. Only allowed branch subsets in table above; schema-fetch belongs to DT-003, not these ten. `field` direct registry field role; `projection` approved field-list/projection/recognized simple ORDER field grammar, not SQL parsing or every FIELDS operand (form field-list is actual field role); `filter` explicit mapping key, supported triple/quadruple field or approved child-filter; `field-map` keys of FIELD_VALUE_MAP and verified document creation/field-value maps, not values; `table` explicit TABLE_FIELD operand or proven parent component of child traversal, DT-007 only actual operation requiring table per §7; `child-row` proven child-row payload keys/child field role incl precision childfield; `doc-attribute` proven document member access; `doc-method` verified document method's actual field operand where P07-A document runtime exemptions apply (never DOC_METHOD method-name argument); `embedded-doc` expression-mode verified doc property; `fixture-filter` verified fixture filter field. Where more specific role applies, retain it (table, child-row, fixture-filter, embedded-doc before generic field/map; explicit projection and filter before field; document method/attribute only for that role, not all framework calls). For child document returned from append/add_child and other proven child bindings, resolved child owner retained even if role is field, doc-method or doc-attribute. Exact role is derived from actual operand semantics and cannot be chosen to gain a runtime exemption. If role not proven, do not emit speculative evidence. No expansion of supported registry or field grammar.

#### 4. DT-001 reason and suggestion correlations (C24)

| Lookup state | Match / fields | Required proof |
|---|---|---|
| PRESENT | no DT-001 | Unambiguous captured effective positive; unique normalized match per P07-A. |
| ABSENT | not-indexed; app/site forbidden; candidates optional | Complete relevant authorized static metadata and membership/scope coverage, no conflicting definition. |
| NOT_INSTALLED | app-not-installed; app and site required together; candidates forbidden | Positive bench schema, unique actual owner app, verified selected site membership excludes app, no alternative effective definition. |
| UNKNOWN | partial or unavailable as P05 | Incomplete index, unresolved membership, conflicting owners, uncertain binding/metadata; never absent by default. |

A bench-static view can prove absence in its declared complete scope, but cannot claim an app is not installed. SiteContext.source=bench is not installed-app proof. Positive local field facts only under P07-A unambiguous relevant completeness; do not merge uninstalled customization layers. No live DB completeness claim. App/site text exact authorized canonical identifiers verified by context, not user-controlled command text or guessed app names. `candidates` optional ordered nonempty unique exact canonical visible names max five; 64 candidate scoring bound, SequenceMatcher(casefold, autojunk=False), threshold .60, descending score then lexical canonical name; existing authorized effective index and role compatibility. Omit no eligible candidate or unavailable optional search. No inactive app exposure, no auto choose-first. Suggestion completeness does not change proven absence. For app-not-installed suggestions never substitute for membership.

#### 5. DT-002 and DT-007 field owner/kind correlations

P07-A lookup state must be PRESENT for effective owner, and field lookup independently ABSENT for missing-field (membership complete for requested field). Known absent/uninstalled owner means prerequisite inapplicable; unknown owner partial. Case-sensitive field key, role-specific standard fields, child/tree flags and runtime exemptions retained. Standard `name,owner,creation,modified,modified_by,docstatus,idx,_user_tags,_comments,_assign,_liked_by`; child `parent,parentfield,parenttype` only proven istable; tree `lft,rgt,old_parent` only proven is_tree; unknown relevant flag incomplete. Runtime `doctype,flags,meta,__*` only actual doc role, not query projection/filter; onload keys not schema fields. No inferred SQL, alias, record-name or value fields. P07-A exact simple projections/qualifications remain; preserve whitespace/quoting and no unsupported expression absence. Known parent missing => parent field occurrence only; proven non-table => DT-007 only for explicit table operation; malformed table options owned by DT-003, not invented child or wrong-kind evidence. For valid child traversal, actual child DocType resolved independently, missing field against that child, doctype equals canonical child owner; optional child_doctype exactly that same child identity only when actual relation/binding proved (not an alternate parent, suggestion or field options guess). Direct lookup on child owner without relation proof can omit child_doctype. Optional `field_kind` cannot describe the missing field: omit it on missing-field; earlier optional declaration is retained only as impossible conditional value, no inferred expected type or candidate kind. This is a deliberate C05 consistency clarification of P07 optional proven-kind wording, not a change to detection. No executable action needs that missing field kind. If independent actual PRESENT kind proven, missing-field predicate cannot simultaneously hold.

For DT-007 field_kind is required: exact actual `FieldLookup.kind` from PRESENT proven effective field, or exact `Standard` / `Runtime` for proven pseudo-field per P07-A. A dependent value domain, not a frozen list of every historical Frappe DocField type: accept only exact validated kind for that captured field and version, nonempty, not Table or Table MultiSelect; no arbitrary free string, malformed metadata or fallback `Data`. When kind unknown, partial. Source model fieldtype is string and approved P07-A kind contract is schema-dependent; fixed guessed enum would silently narrow supported custom/version-specific types. Table kind known but missing child target does not match. No child_doctype for wrong-kind subject; candidate child target is separate current lookup. `candidates` optional ordered nonempty unique canonical field keys <=5, 256 scored bound, deterministic same-owner ranking threshold .60 and lexical tie, role eligibility; for DT-007 only Table/Table MultiSelect with usable authorized child schema and existing row keys compatible when present, otherwise omit candidate. Never suggest parent fields for child owner or switch owner. Field type/projection requirements for exact role verified from actual current metadata; no inferred column availability. No extra registry fallback. Shared policy action cannot waive prerequisites.

#### 6. Embedded field occurrence and coordinate handling

Only P04-C eligible units, not arbitrary JSON text. Expression mode uses verified owner DocType/Custom Field/Property Setter and actual unshadowed doc binding, ordinary member or constant bracket property. Program mode only verified Client Script with actual JS form/receiver context; no blanket doc binding. Preserve all approved JS role cases under expression-reference, not separate JS source branch. No embedded DT-007 producer introduced. Exact unit/root identities, actual source use plus suppression mapping, reject synthetic spans, split surrogate, CRLF interior, partial escape endpoints or unknown owner. Exact mapped component edits only if reversible; otherwise whole literal display with no fabricated component edit. P18 reverse map selected slice, encode once into actual JSON host, preserve prefix and unrelated escapes; reparse host and same unit under prospective overlay. Ordinary strict JSON does not accept inline comments.

#### 7. Explicit table-operation role

Python: exact verified TABLE_FIELD slots in P07-A and captured py_doc.py for append, extend, get_table_field_doctype, is_child_table_same, precision parentfield, update_child_table, validate_table_has_rows. Use actual semantic receiver/parent binding, not arbitrary same-named method. JS: verified form set_df_property table argument, set_query optional table operand, clear_table, add_child from current registry. Function-valued set_query optional argument is not a table. Generic get/getone is not explicit table requirement. Known missing operand emits DT-002 `table`; known non-table emits DT-007; present table clean for DT-007, child schema validated independently where needed. A missing table field must not create child-row findings; a table with broken options remains DT-003 on actual schema source only. Unknown table kind does not create not-table-field. Preserve independent standard/runtime table non-kind detection. No automatic schema edits or child-target guesses.

#### 8. Specific action provider closure (P18-A)

All require one coherent surviving exact schema-valid evidence record, fresh authorized source and current context/policy, current exact proof not borrowed from suppressed records, existing P17/P19 preview/confirmation/prospective validation, P20 capability gates, no Fix All. No new choice schema, action or risk class. Current proof can rederive optional data from actual capture, never invent or reuse stale candidate choice.

| Provider | Exact branch/reason and minimum fields | Current proof, rejection and postcondition |
|---|---|---|
| replace-doctype (local.py, REVIEWED_EDIT, P18-T001/002) | DT-001 python-reference, javascript-reference, hook-key, fixture-doctype; not-indexed only; doctype, reference_role, reason (text) | INDEXED candidate from current bounded same-scope, role-compatible visible effective names. Exact direct reversible use (literal/key/entry value), re-encode preserving language and qualifiers; no computed/shared alias, missing role/owner/site proof, duplicate effective hook key, changed sibling ownership, incompatible dependent field or unknown consumer closure. No install from similarity. Postcondition chosen PRESENT and no introduced dependent field/schema finding, complete P19 applicable closure. |
| replace-field (local.py, REVIEWED_EDIT, P18-T003/004) | DT-002 four branches / missing-field: doctype, field, reference_role, reason text; DT-007 two branches / not-table-field same plus field_kind:text | INDEXED choice rederived on exact owner/role. Only direct reversible selected field component/identifier, valid identifier and exact projection/filter grammar; preserve other fields/values/aliases and original owner. Table replacement require verified compatible Table/Table MultiSelect with usable child schema and complete relevant row-key/filter/child-use proof; no parent/child switch, unknown relation, duplicate resulting key, incompatible type, computed/shared alias or opaque spread. Embedded exact reverse mapping and host/unit revalidation. Postcondition selected field valid same role, table and child references valid when applicable; no new relevant finding and affected-consumer closure. |
| install-app (cross_file.py, CONFIRMED_COMMAND, P18-T007/008) | DT-001 four branches / app-not-installed only; doctype, reference_role, reason, app, site all text | No choices. Verify exact current bench identity, authorized indexed actual owning app and selected site with proven absent membership (not bench fallback); structured InstallAppIntent and host executable/environment/cwd proof. Preview exact executable/argv `--site`, site, `install-app`, app and cwd; trusted workspace and explicit confirmation; fresh membership and ticket before one dispatch; no shell, arbitrary command, automatic dependency install/migrate, retry, uninstall or MCP diagnostic execution. Withhold if already installed, unknown, stale, conflicting owner, invalid site/app, host capability not proven. Observe real process outcome, refresh actual membership/index even on nonzero/unknown, report observed final state (zero exit not membership proof). No actual dispatch in planning. |

Do not apply C25–C28 fixture/provider fixes, C23 Fix All or C31 directory scaffolding in this pass. Their authorization survives unchanged.

#### 9. CR18 C24/C29/C30 integration instructions and four syntax recheck

C24 naming and branch schemas: update latest P05 field declarations for these ten only and P07/P07-A role mapping, P18-A exact selectors, P23-R/S current rows and P18-E expansion. C29 add exact closed IssueReason member and sanitized service issue as P23-AO, P06-B withholding partial outcome, P19 codec/persistence and P20 LSP/MCP transport; no extra rule or parser issue, no cache migration. C30 explicitly amend P06-B zero-length exception and P05/P04/P20 range validation per P23-AO. Do not insert these as duplicate conflicting operative paragraphs; replace affected current wording only and retain prior correction sections and historical audits. These are precise pending merge instructions, not changes to unavailable latest complete documents.

| Syntax branch | Recovered source contract checked | Delta-level verification / remaining gate |
|---|---|---|
| python | P04-A §6; P23-P system pairs | parso/cpython confirmed-syntax only, recovery not proof, unsupported grammar incomplete, CPython static compatible verdict only. C30 exact insertion or region. Latest full-package and actual grammar verification pending. |
| javascript | P04-B syntax/recovery; P23-P | tree-sitter-javascript error-node/missing-node only, trusted native parser; verified zero-width MISSING, no synthetic widening. Parser packaging and actual mapping gates pending. |
| json | P04-C strict JSON | strict-json invalid-json, first trustworthy structural error, duplicate members not syntax, unpaired surrogate mapping uncertainty distinct. Actual region or boundary. |
| embedded-expression | P04-C §3; P23-P | tree-sitter-javascript error-node/missing-node/invalid-expression-shape (expression only), exact same-unit host mapping, synthetic prefix rejected, no clamping. Program does not get expression-shape error. |

All four schema rows retained byte-for-byte from CR18. P05 syntax evidence no reason; optional expected_token/error_region proven only. Actual confirmed range subject=primary=suppression; zero-width interior exception only for verified mandatory insertion (source-level/EOF existing contract intact); no suppression or mutation, review-finding only. P06-B recovered historical line 44 explicitly restricts zero-length to source-level/EOF; CR18 exception resolves it once merged. P20-A §1 endpoints exact UTF-16; MCP code-point, JSON mapping first; astral, CRLF, EOF/insertion tests under C30-A01–04. Unknown grammar, invalid mapping, native import failure are incomplete, not manufactured syntax. No new mandatory acceptance identity. Actual current latest complete specification cannot be certified without CR17 archive. Do not treat these recovered-file checks as latest integrated verification.

#### 10. Shared provider allocation and residual audit

127 exact branch rows: 123 ordinary × 8 plus 4 syntax × review-finding = 988. Preserve exact current VCP reason/tag selectors and full producer schema, not a generic wildcard/Cartesian provider expansion or partial runtime registry. `fields=()` means no additional selector fields, never missing full evidence validation. Ordinary and syntax pairs use their exact approved reason/tag domains. Eight shared providers and all specific providers require actual integrated registration and C29 proof/outcome tests; no old incomplete-delta count or separate archive dependency.

#### 11. Scoped R03 acceptance traceability (no execution)

| Existing family | Semantic check in this delta |
|---|---|
| P07-T01–06 | Role-specific exact uses; primary/secondary, qualified filter, document dict, JS registration, hook shapes/wildcard and fixture entry. |
| P07-T07–09 | Positive bench vs verified membership vs complete absence vs unknown/duplicate; negative name dependencies. |
| P07-T10–14 | Repeated exact occurrences; standard/child/tree/runtime roles, filter key vs values, projection qualification and SQL exclusions, child payload and return binding. |
| P07-T15–21 | Actual JS form/child bindings, effective customizations, absent/unknown owner, embedded exact host mapping, fixture scope. |
| P07-T22–37 | Prior schema/single/lifecycle branches not changed; preserve independent upstream/retained reverse-write obligations. |
| P07-T38–40 | Explicit table roles, missing vs non-table vs malformed child relationship; no callback false positive. |
| P07-T41–44 | Exact CRLF/Unicode/escaped spans, recovery noneditable, bounded explicit candidate choice, guarded actions/JSON policy. |
| P07-T45–52 | Negative dependency invalidation, site switch, field/child fingerprints, shared fact reuse, embedded mapping, hook provenance, LSP/MCP parity and independent suppression. |
| P18-T001/002, T003/004, T007/008 | Three provider exact positive/rejection pairs, structured command outcome, no inferred install, no runtime claim. |
| C24-A01–03, C29-A01–03, C30-A01–04 | Canonical fields/issue, conditional membership, partial with withheld evidence, exact tagged syntax and zero-width mapping; all remain acceptance obligations, not results. |

No original requirement, existing scenario ID or fixture changed. DT-001/002/007 are native; original upstream Single selectors/annotations remain unchanged. Prior P21 trace counts retained as historical receipts, not re-certified here.

#### 12. C12/C14/C18/C20 and R01–R06

C12: C31 independent-only scaffold contract is binding; diagnostic existing-parent-only scaffold unchanged; install-app structured command distinct from file creation. C14: capture scope/site source revision, complete index metadata, registry identity, schema/child flags/options/kinds, customization order and negative lookups; invalidate affected missing or clean results when changes resolve or remove facts. Persist only existing eligible complete immutable records under exact source digest/build/codec and committed-index guards; C24/C29/C30 codec rejects retired names, invalid dependent values and inconsistent complete partial issue. No migration or extra cache. C20: candidate suggestions are inputs, not proof; current overlay must prove role, schema, affected dependency closure and no introduced finding, including sibling and child relations; no single-file shortcut. Install command not speculative overlay success, use verified outcome refresh. C18 scoped path verification below. R01 ten producer schemas and four prior syntax checks at delta level; R02 three specific providers and finite shared allocation reconciliation; R03 scoped existing families; R04 scoped path receipts; R05 scoped cache/transport/closure; R06 static row/hash preservation only. All six overall groups remain open; no final review or release readiness. Integrated approved design governs; actual runtime and host qualification remain pending.

##### Actual source receipts and path ownership

Source observed: registry/types.py ArgRole and HookShape; py_doc.py table/child arg slots; js_apis.py table optional function union and child data; py_core.py secondary parent/reference DocType; hooks.py registered shapes; constants.py standard/child/tree fields; site_context.py:55–75 bench fallback vs verified site sources; validator.py:419–513 whole-call/dedup/unknown-field weaknesses; models.py fieldtype:str, schema_merger.py:280 defaults Data, schema_index.py field-kind dependencies. These justify typed occurrences and actual field-kind proof; no runtime equivalence claim.

| Exact scoped path | Recovered P23-E disposition/owner | Source member SHA-256 if original |
|---|---|---|
| `python/frappe_engine/registry/types.py` | MODIFY | `945674fbc63cf3c66418c4c6ef85aa67c85007f2b9679fa14b600775d3521095` |
| `python/frappe_engine/registry/constants.py` | MODIFY | `cdfbf638a58dbb06514079b60386112967700be309b6ed083b56b89752cbda11` |
| `python/frappe_engine/registry/py_doc.py` | MODIFY | `9101fe836fbee01ca8a6296082dd9af7d218ca30a78ab9218b4728110bbbd97b` |
| `python/frappe_engine/registry/js_apis.py` | MODIFY | `9e061dfeeaceea92f3fdb579d828430b5909424773c8521cc3d0abbcdf33adf6` |
| `python/frappe_engine/registry/py_core.py` | MODIFY | `6251a55c2f213c4cf0fc717181a783a8a0a5617c8b790a20680ba787950c239e` |
| `python/frappe_engine/registry/hooks.py` | MODIFY | `12f149bb1a88823a058ca3e2fcab4534b41a506fbb7c9aabfeb5834c97ddc993` |
| `python/frappe_engine/site_context.py` | MODIFY | `5938561b7aa2a8666cd25f18761a08e6acf25ae44f5c7a50641f8c6e580c85f8` |
| `python/frappe_engine/validator.py` | MOVE/REWRITE | `9abe420934dfd51041c7808d46e1e4046fed08b01212462098bd7f3df9783f1f` |
| `python/frappe_engine/models.py` | MODIFY | `d8ced9e35ee34c8f3369a5fc6939a63d6c2cb620290141e88f611e11befa2912` |
| `python/frappe_engine/schema_merger.py` | MODIFY | `ac2b9103209868ea79e2e79fc85e76f680edcd62a8300ab42e69c93c6a755c5e` |
| `python/frappe_engine/schema_index.py` | MODIFY | `a7f649fab9a8696a0664bb830c7b8255854197ea808900fed3201d040eefe2a6` |
| `python/frappe_engine/diagnostics/context.py` | P02-A | planned path, not original |
| `python/frappe_engine/diagnostics/models.py` | P02-A | planned path, not original |
| `python/frappe_engine/diagnostics/facts/python.py` | P02-A | planned path, not original |
| `python/frappe_engine/diagnostics/facts/javascript.py` | P02-A | planned path, not original |
| `python/frappe_engine/diagnostics/facts/hooks.py` | P02-A | planned path, not original |
| `python/frappe_engine/diagnostics/facts/json.py` | P02-A | planned path, not original |
| `python/frappe_engine/diagnostics/rules/doctype.py` | P02-A | planned path, not original |
| `python/frappe_engine/diagnostics/fixes/local.py` | P02-A | planned path, not original |
| `python/frappe_engine/diagnostics/fixes/cross_file.py` | P02-A | planned path, not original |
| `python/tests/diagnostics/rules/test_doctype.py` | P02-A | planned path, not original |
| `python/tests/diagnostics/test_facts_python.py` | P02-A | planned path, not original |
| `python/tests/diagnostics/test_facts_javascript.py` | P02-A | planned path, not original |
| `python/tests/diagnostics/test_facts_hooks.py` | P02-A | planned path, not original |
| `python/tests/diagnostics/test_facts_json.py` | P02-A | planned path, not original |
| `requirements/diagnostics/rules/doctype.md` | P02-A | planned path, not original |

No new path reservation. Latest full-package C18 ownership still requires integration and independent audit. Actual source ZIPs untouched.

#### P23-AR-shared-allocation-delta — operative technical contract

Apply to latest P18-E and registration expansion after exact baseline merge; historical P23-AL remains unchanged. Exact selector tags, branch and provider IDs and reasons are unchanged. The fourteen rows below are the only former unsupported rows; schema-supported at delta level, full all-branch registration and independent review pending.

| Rule | Branch | Exact selector | Assigned providers (frappe.fix. prefix) | Normative schema |
|---|---|---|---|---|
| FR-SYS-001 | python | syntax-guidance: (parso, confirmed-syntax); (cpython, confirmed-syntax) | review-finding | P23-AO-C24-C29-C30-normative-delta.md |
| FR-SYS-001 | javascript | syntax-guidance: (tree-sitter-javascript, error-node); (tree-sitter-javascript, missing-node) | review-finding | P23-AO-C24-C29-C30-normative-delta.md |
| FR-SYS-001 | json | syntax-guidance: (strict-json, invalid-json) | review-finding | P23-AO-C24-C29-C30-normative-delta.md |
| FR-SYS-001 | embedded-expression | syntax-guidance: (tree-sitter-javascript, error-node); (tree-sitter-javascript, missing-node); (tree-sitter-javascript, invalid-expression-shape) | review-finding | P23-AO-C24-C29-C30-normative-delta.md |
| FR-DT-001 | python-reference | ordinary: not-indexed; app-not-installed | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding | P23-AQ-doctype-field-and-syntax-normative-delta.md |
| FR-DT-001 | javascript-reference | ordinary: not-indexed; app-not-installed | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding | P23-AQ-doctype-field-and-syntax-normative-delta.md |
| FR-DT-001 | hook-key | ordinary: not-indexed; app-not-installed | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding | P23-AQ-doctype-field-and-syntax-normative-delta.md |
| FR-DT-001 | fixture-doctype | ordinary: not-indexed; app-not-installed | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding | P23-AQ-doctype-field-and-syntax-normative-delta.md |
| FR-DT-002 | python-reference | ordinary: missing-field | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding | P23-AQ-doctype-field-and-syntax-normative-delta.md |
| FR-DT-002 | javascript-reference | ordinary: missing-field | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding | P23-AQ-doctype-field-and-syntax-normative-delta.md |
| FR-DT-002 | expression-reference | ordinary: missing-field | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding | P23-AQ-doctype-field-and-syntax-normative-delta.md |
| FR-DT-002 | fixture-filter | ordinary: missing-field | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding | P23-AQ-doctype-field-and-syntax-normative-delta.md |
| FR-DT-007 | python-table-operation | ordinary: not-table-field | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding | P23-AQ-doctype-field-and-syntax-normative-delta.md |
| FR-DT-007 | javascript-table-operation | ordinary: not-table-field | suppress-occurrence, suppress-file, suppress-app, disable-global-rule, set-app-rule-severity, reset-app-override, open-app-config, review-finding | P23-AQ-doctype-field-and-syntax-normative-delta.md |

Original 904 schema-supported allocations unchanged. Four CR18 syntax plus 80 CR19 ordinary = 988/988 delta-level supported. No additional action identities, no registration of a partial manifest. Exact full 127-row/55-provider registry consistency still requires complete merged package and R01–R06.

#### P23-AT-C25-C28-specific-provider-delta — operative technical contract

#### 1. Material source contradictions and actual implementation limits

| Correction | Recovered specification | Original source evidence and required change |
|---|---|---|
| C25 | P08-A §4.2 and P08-B §8/CR11 scope; P18-A replace-asset example and URL recipe; P18-F T017 | registry/hooks.py:92–124 declares five DOCTYPE_ASSET_MAP hooks; app package path, not global include URL. validator.py:1185–1207 strips leading slash and uses os.path.isfile fallback; forbidden under P08. bench_graph.py:2900–2918 searches all apps when requested app missing; guard captured owner/index before calling existing port. Do not modify source. |
| C26 | P10-B §2 exactly one binding; P18-B replace-cur-frm choice allows multiple; P18-F T055 context incomplete | js_analyzer.py:434–446 tracks lexical envs/form blocks and bare global token, not proof of exact binding/current form. Original correctness YAML cur_frm selector unchanged. No new branch or runtime guarantee. |
| C27 | P14-A direct array containment and stronger control proof; P18-D example and P18-F T091 lack filters ancestor | report.yml selector is pattern-inside filters plus options pattern; P14 explicit direct containment refinement retained. bench_graph.py:698–722 report metadata does not prove control behavior. No upstream fixture rewrite. |
| C28 | P16-B §4 button-label requires actual verified form receiver; P16-C T56–60 and P18-F T093/094; upstream ux.js:18–24 bare frm | ux.yml pattern uses literal frm spelling; original fixture remains byte-identical; add native context harness for actual handler, not name heuristic. Preserve original annotations and conditional parity expectation. |

#### 2. Exact specific provider contracts

All four retain REVIEWED_EDIT, local.py owner, existing action ID, no Fix All. Use one complete surviving current evidence record satisfying exact producer schema; independent proof cannot be borrowed from suppressed evidence. EXACT source, authorization, bounds, raw revision, current dependency/registry and policy capture, P17 plan/preview/confirmation, P19 complete prospective proof and P20 verified guarded buffer application required. No host capability presumed. If proof unavailable, withhold executable plan; existing shared review guidance remains independently eligible. No runtime operation or test performed.

##### C25 — `frappe.fix.replace-asset`

Exact selectors: FR-HK-013/asset-path: missing-asset; invalid-asset-path.

Existing acceptance: P18-T017/018.

##### C26 — `frappe.fix.replace-cur-frm`

Exact selectors: FR-CR-008/global-cur-frm: global-cur-frm.

Existing acceptance: P18-T055/056.

##### C27 — `frappe.fix.separate-report-option`

Exact selectors: FR-RP-002/report-option: translated-report-option-value.

Existing acceptance: P18-T091/092.

##### C28 — `frappe.fix.wrap-user-message`

Exact selectors: FR-UX-001/native-python-message: untranslated-python-message; FR-UX-001/upstream-python-message: untranslated-python-message, untranslated-python-title, untranslated-python-concat; FR-UX-001/upstream-js-message: untranslated-js-message; FR-UX-002/button-label: untranslated-button-label.

Existing acceptance: P18-T093/094.

#### 3. Integration operations (exact sections, no blanket rewrite)

- P18-A `replace-asset`: replace Algorithm phrase “verified canonical hook asset URL form” with “verified canonical app-package-relative path for that DOCTYPE_ASSET_MAP”; replace Before/After with C25 fixture in P23-AU. Retain INDEXED, both reasons and current proof; append CR20 specific eligibility. P08-B CR11 last HK-013 sentence no longer blocked in delta; preserve detector field definitions and P08-A lookup restrictions.
- P18-B `replace-cur-frm`: replace Choice schema “candidate:INDEXED only if multiple proven equivalent form bindings, otherwise none.” with “none; exactly one eligible current lexical form binding required; multiple or zero withhold executable action.” Replace Algorithm choice wording with exact C26 proof above; use actual handler in examples. P10-B §2 is controlling; retain original global reads/writes detection and nosemgrep. No additional evidence field.
- P18-D `separate-report-option`: selector minimum includes literal_span and translation_binding (already required producer fields); replace bare options example with C27 full fixture. Keep no-choice stable source key recipe. P14-A CR14 unresolved action annotation superseded only; no change to direct containment predicate.
- P18-D `wrap-user-message`: add argument_span/literal_span to native selector minimum (already producer-required); retain all four branch alternatives, no choices. Add C28 verified handler variant alongside existing Python before/after. Replace CR16 scoped/unresolved provider status with CR20 individual design reconciliation. P16-B CR16 unresolved fixture annotation superseded; producer proof unchanged.
- P18-F eight existing families: apply only P23-AU replacement text/additional subcases under same IDs and test functions; keep P21-F references, P21-I risk/owner/IDs, P08-C/P10-C/P14-B/P16-C existing families, original YAML/fixtures. Add C28 native positive/negative context to P16-T56/T57/T60; do not alter original upstream input or claim parity passed. All 12 C25–C28 correction obligations remain mandatory and unexecuted.

#### 4. Rejection and prospective proof mapping

Use existing closed P17 ActionReason enum, not new reason codes. Invalid evidence => invalid-evidence; unsupported/recovered current source => recovered-source when recovered, otherwise unknown-proof for missing semantic facts; incompatible verified transformation => no-safe-transform; multiple eligible cur_frm bindings => ambiguous-target; invalid/stale indexed selection => invalid-choice or applicable stale-source/context/dependency at recheck; unknown required version/forwarding/control contract => unknown-version-contract; denied target => unauthorized-target, unwritable => read-only-target; absent host guard => unsupported-capability. Preserve P17 planner sequencing, cancellation/budget and conflict/failed-postcondition outcomes; this mapping is not a new global precedence rule. No silent alternative selection, raw path payload or fallback. No writes on rejection.

C20: revalidate both original and candidate coherent overlay, compare actual contributions and observed consumers, including negative edges. Asset change can affect registration/path observers; unique lexical form proof must survive mapping and relevant binding/context changes; report option changes require full relevant consumer/value proof rather than local absence of RP-002; wrapper/import may alter exports/catalogue keys, preserve affected siblings. Complete applicable affected-consumer census required unless P19 contribution-preserving proof holds. Unknown consumer scope or new/changed incomplete coverage withholds action. No catalogue write or DB/report migration. C14: retain committed-index guards, raw revisions separate from semantic dependency identity; candidate results never persistent; exact producer field schemas and parser identity round-trip. Observe app-package index positives/negatives/completeness, lexical binding/registration and report metadata/control dependencies only where actually consumed. Report metadata not required for detection. C12 and C31: no resource creation in these four providers, previous guards unchanged; C31 remains queued. C23 manual Fix All cross-cutting correction queued, none of four participates.

#### P23-AW-C23-C31-fix-all-and-guarded-scaffold-delta — operative technical contract

#### 1. C23 — one explicit manual document command

##### Exact certified subset (unchanged selectors and action identities)

| Provider | Exact branch/reason alternatives | Additional required proof |
|---|---|---|
| frappe.fix.replace-compatible-api | FR-API-001/python-api, javascript-api = unavailable-version; FR-API-002/python-api, javascript-api = deprecated-api | CR12 exact declared available replacement; same receiver, binding, defaults, effects, return/exceptions/coercion; only terminal token, no imports or namespace change. |
| frappe.fix.replace-compatible-hook | FR-HK-012/deprecated-hook = deprecated-hook or deprecated-event; FR-API-001/hook-event = unavailable-version | CR11 exact available replacement in same registry domain, certified equivalent invocation/registration/timing, no reference collision, alias ambiguity or opaque mutation; only exact token. |
| frappe.fix.rename-keyword | FR-API-003/python-keyword = deprecated-keyword | CR12 exact explicit keyword and value spans, registry-declared replacement, equivalent binding/defaults/behavior, no collision or unknown expansion; replace name only. |

`fix_all=True` remains allowed ONLY on the already approved equivalence-certified SAFE_LOCAL variant of these three providers; never infer eligibility from risk or canonical ID alone. All other 52 providers remain ineligible. No change to P18 specific evidence/choice contracts, 127 branch schemas or eight shared operations. Build registry rejects other declarations (`invalid-evidence`/construction failure according to P17 construction contract), not a fallback. At request: capture one current authoritative result with exact surviving evidence, complete applicable proof, current registry/site/policy and same source. No recovered/unknown target, choices, commands, policy, resource, import, security/transaction/exposure-changing or cross-file variants. One unambiguous eligible preferred proposal per finding; skip ambiguous/unsupported findings with closed reason. No external selection of provider by message text. Bound at 100 findings, 256 replacements, one existing active buffer, aggregate 2 MiB and stricter existing limits. Over-bound combined request reject, not truncate. Normalize same original offsets and expected substrings; dedup identical complete edits, build overlap graph with P17 insertion-endpoint conflicts, skip all nodes of conflicting connected components with `conflicting-edits`. No severity-based winner. Build one combined candidate and prove all addressed findings removed and skipped/unrelated results preserved, no new syntax/findings/incomplete relevant coverage; complete P19 affected consumer proof (not just one file). Combined failure rejects entire plan; no serial fallback or hidden subset. Preview count selected/eligible/skipped + reason, diff and impact; confirm exact digest, recheck all dependencies and version, one-use P20 ticket. Actual visible-buffer guarded edit in one undo unit, no autosave, no await between final synchronous check and host call; stale/unsupported/cancelled deny before dispatch; post-dispatch unknown/partial reconcile actual outcome, no retry or auto-run. If no independent eligible edit remains, guidance/no plan; no empty application. This resolves C23 without claiming any equivalence certificate or host guard was executed.

#### 2. C31 — independent scaffold scope and preservation

##### Separation of purposes

| Purpose | Resource authority | Registration effect |
|---|---|---|
| Diagnostic `frappe.fix.scaffold-patch` | Exact absent registered module under existing verified authorized custom app package, existing parent package, guarded_create; no directory/init creation | Preserve original entry bytes and execution identity; no registration edit |
| Diagnostic `frappe.fix.register-patch` | Existing authorized patch, shared P11 insertion; existing guarded text edit or exclusive new patches.txt under existing parent | Explicit phase and exact existing identities; no directory/init creation |
| Existing independent `frappe-vscode.newPatch` | Explicit selection, existing indexed app package, finite missing descendants only, new ordered C31 operations | Shared P11 plan, registration last, no duplicate or unintended identity/phase change |

#### 3. Exact independent resource plan extension

Neutral types in existing P17 edits.py and planner.py; wire views in existing P20 adapter. This is design notation, not implementation. Immutable closed nested record `ScaffoldOperations` within the existing C12 purpose-specific plan, replacing its independent file-only target list at integration; ordinary SourceEditPlan untouched. The exact C12 outer view is purpose independent-patch-scaffold, plan_ref, digest, risk RESOURCE_EDIT, payload, postconditions and patch; action_ids is absent, not an empty array. Use the existing session envelope, common recheck/receipt and bounded preview (same closed WP-06 envelope). `operations` is an ordered tuple of the following tagged records (only keys listed); operation IDs are plan-local consecutive integers starting at 1, no arbitrary client input. URI canonical authorized source target derived from captured catalogue; no untrusted path. `Identity` = non-null host-proven `{device:string,inode:string}` or actual supported equivalent stable platform identity encoded as the same verified canonical identity domain, not a fabricated inode; if host cannot prove this exact identity representation then capability false until explicit integration design approval. Parent ref is a closed union:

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

C12: retain existing independent purpose, exact common reference/digest/ticket and outcome lifecycle from CR08. Extend its independent payload and receipt only as above; the final closed C12 purpose/outer serialization and receipt are embedded in WP-06; preserve purpose, exact independent payload/receipt fields and no old decoder. Diagnostic existing-parent-only scaffold still exact provider. C14: prospective directory/file absence, parent identities, guard capabilities, registration raw revision and accepted save state captured as dependencies; never persist plans/tickets/partial/unknown/candidate outcomes. Existing committed SQLite epoch/revision and cache byte/sequence/prune transaction guards unchanged; actual created/deleted resources produce ordinary targeted path/negative-dependency invalidation, not direct cache mutation or invented index revision. Raw editor version/save and host identity checks not solved by SQLite lock. C20: prospective pure overlay contains all planned new files plus existing registration candidate and planned directory/package relationships, no real creates or filesystem reads from hypothetical paths. Directory operation does not imply parseable module; prove actual planned initializers, stub callable and exact registration identity/phase, no unexpected new finding or incomplete coverage; complete affected consumer census under P19 CR08 contribution witness/census rules and actual negative prefix/package/module, registration and hook consumers. Existing no-op registration still validate negative module observers; pending-save buffer prospective result not actual saved index. No optimistic cache writes, publication or global mutation; incomplete affected closure denies plan. No one-file/local proof shortcut. C18: narrow implementation ownership remains existing paths listed in P23-AX, no new production or test file reservation; new host capability mechanism feasibility is pending, requiring explicit authorization if more paths/dependencies necessary. Preserve original scaffold UI and nonpatch commands, remove duplicate TS insertion parser only at coordinated cutover with guarded host verified; no old parser/writes fallback. Original source and upstream fixtures remain untouched.

#### 7. Integration destinations

| Destination | Exact authorized amendment |
|---|---|
| P17-A §4, P17 base, P18-A and P18-F, P20-B §2, P20-D/P21-F | Manual command only; exact three flags/variants; no source.fixAll family, imports excluded; existing acceptance IDs unchanged. |
| P11-A §7, P11-C, P17-A payload/§5, P17-C, P18-B/F, P20-B C12 purpose, P20-D, P21-E/F | Independent-only ordered parent-bound directory/file operations, last registration, exact plan/receipt/capability and cleanup; diagnostic missing-parent rejection unchanged. |
| P19-B/C/D, P23-E/C12/C14/C18/C20 | Preserve prior revision/closure/accounting guards, finite plan dependencies, actual outcome and scoped ownership. |

C23–C31 are integrated approved design: manual document-only Fix All and independent-only C31 scaffold are binding in their existing checkpoints. Actual P21/P22 tests, G6 execution evidence, supported-host capabilities and unresolved P24 residuals remain pending; P06-D deferred. No source-plan recovery or further design approval is required for these already approved contracts; bounded implementation authorization remains required.


**Open proof condition A04:** Stale status only. Later explicit manual-only C23 is controlling; no source.fixAll or automatic save. Do not implement earlier proposed/unmodified wording.

**Open proof condition U01:** Existing selected site/proven owning app only; no new action-level choice or implicit site switch. Withhold command offer if contradictory context needs adjudication.

**Open proof condition U05:** Preserve exact missing-reference reason selectors; distinguish missing source member/unavailable replacement. Withhold ambiguous transformations rather than interpreting rejection to exclude valid selector.

**Open proof condition U06:** Required selector replacement must be present in surviving evidence; external proof is not field borrowing. Clarify earlier wording before claiming all variant acceptance.

**Open proof condition U07:** No-choice compatible-hook variant stays no-choice. Clarify generic acceptance wording before final acceptance.

### Additional implementation and test paths

| Path | Narrow responsibility |
|---|---|
| `python/tests/diagnostics/test_fix_planner.py` | Original named infrastructure assertion test_planning_has_no_workspace_side_effects; exact source oracle, test-only. |

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_engine/diagnostics/fixes/__init__.py | CREATE | C10 | Quick-fix package marker. | Use for this task only |
| python/frappe_engine/diagnostics/fixes/cross_file.py | CREATE | C10 | Cross-file edit and explicit command intent planning; no command execution. | Use for this task only |
| python/frappe_engine/diagnostics/fixes/edits.py | CREATE | C10 | Headless edit/resource descriptions and validation; no filesystem side effects. | Use for this task only |
| python/frappe_engine/diagnostics/fixes/local.py | CREATE | C10 | Local deterministic and guarded transforms. | Use for this task only |
| python/frappe_engine/diagnostics/fixes/planner.py | CREATE | C10 | Action selection, precondition checks and plan generation. | Use for this task only |
| python/frappe_engine/diagnostics/fixes/registry.py | CREATE | C10 | Action registration tied to canonical rules and evidence. | Use for this task only |
| python/tests/diagnostics/test_fix_cross_file.py | CREATE | VERIFY | Cross-file provider tests | Use for this task only |
| python/tests/diagnostics/test_fix_edits.py | CREATE | VERIFY | Focused diagnostics test suite; exact cases in subsequent specifications. | Use for this task only |
| python/tests/diagnostics/test_fix_local.py | CREATE | VERIFY | Local provider positive/rejection tests | Use for this task only |
| python/tests/diagnostics/test_fix_planner.py | CREATE | VERIFY | Focused diagnostics test suite; exact cases in subsequent specifications. | Use for this task only |


### Acceptance tests

Execute tests assigned to `WP-05` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->

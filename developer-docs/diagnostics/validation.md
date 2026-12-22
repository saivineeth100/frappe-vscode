# Validation, caching and lifecycle

It complements the [architecture](architecture.md), [configuration](configuration.md) and [quick actions](quick-actions.md) guides. It does not execute Frappe code, change the workspace, or require a live application database to validate source. Dynamic runtime metadata and database-only customizations can be outside the static analysis universe.

**In this guide**

- [Validation entry points](#validation-entry-points)
- [Source identity and coherent capture](#source-identity-and-coherent-capture)
- [Results and coverage](#results-and-coverage)
- [Dependency observations](#dependency-observations)
- [Cache identity and reuse](#cache-identity-and-reuse)
- [Persistence and cross-process coherence](#persistence-and-cross-process-coherence)
- [Incremental invalidation](#incremental-invalidation)
- [Scheduling and cancellation](#scheduling-and-cancellation)
- [Prospective validation](#prospective-validation)
- [LSP transport](#lsp-transport)
- [Invalidation and maintenance](#invalidation-and-maintenance)
- [Cache management commands](#cache-management-commands)
- [Captured SQL reads and durable observation queries](#captured-sql-reads-and-durable-observation-queries)


## Validation entry points

| Entry point | Source and context |
|---|---|
| Open editor document | Exact registered buffer and current trusted editor context; unsaved text wins over disk |
| Closed indexed file | Authorized disk bytes with exact identity and captured bench/site metadata |
| Workspace validation | Bounded iteration of eligible indexed sources in the selected scope; open sources have their own priority |
| Embedded MCP file request | Same service and accepted editor scope; registered live buffer first |
| Standalone MCP file request | Authorized disk source in its own engine and trusted startup scope, no access to VS Code buffers |
| MCP snippet | Explicit language and text, optional authorized context; never read a context path as replacement snippet text |
| Prospective validation | Isolated candidate overlay for an approved action; never a published result or durable cache entry |

All entry points share one headless `ValidationService` per engine, the same policy resolution, prepared facts and rule registry. The LSP controller owns scheduling, current publications and diagnostic cache writes. The MCP adapter has no diagnostic mutation tool or publication ownership. See [component ownership](architecture.md).

```mermaid
flowchart TD
  E[Editor events] --> C[LSP controller]
  W[Workspace cursor] --> C
  M[MCP file or snippet] --> V[Validation service]
  C --> V
  A[Action planner] --> V
  V --> S[Authorized source and coherent capture]
  S --> P[Effective policy and applicability]
  P --> H{Eligible verified cache hit?}
  H -->|Yes| R[Rehydrate current neutral result]
  H -->|No| F[Prepare shared facts and run rules]
  F --> R
  R --> G[Consumer currentness gate]
  G --> L[LSP publication if current]
  G --> O[MCP bounded response]
  G --> X[ proof only]
  L -->|Eligible complete disk result| D[Controller write queue]
```

## Source identity and coherent capture

A validation request pins an authorized SQLite read transaction and matching active-source overlays, rather than materializing an immutable workspace view or mixing metadata from different moments. Capture includes the engine epoch, change sequence, verified bench/site scope, source role, registry and parser identities, effective policy, authorization roots and readiness. Immutable snapshots share the existing index contributions. Capture and publication barriers do not hold locks during slow disk reads or parsing.

Currentness is checked against live, unpinned state.

| Identity | What distinguishes it |
|---|---|
| Disk revision | Canonical path, verified platform file identity where available, nanosecond timestamp, byte size, raw byte and decoded text digests, UTF-8 and newline kind |
| Buffer revision | Open-document instance, editor version if known, accepted change generation and exact text digest |
| Snippet revision | Request nonce and exact text digest |
| Candidate revision | Overlay nonce, authorized base revision or proven absence and candidate text digest |
| Raw edit precondition | Exact source revision, trusted host configuration revision or guarded target absence; not just a path or matching text |

Source text is strict UTF-8 for diagnostics. The limit is 2,000,000 encoded bytes, inclusive, with no truncated validation. Invalid encoding or unpaired surrogates cannot be silently replaced. The guarded disk read verifies authorized roots, regular-file status and identity before and after acquisition; a buffer opening during the read invalidates the disk capture. Exact hashes detect same-size edits even when timestamps are restored.

Source and structured digests are domain-separated SHA-256; no source normalization, newline conversion or digest abbreviation. Startup digest verification may require linear I/O even when parsing is reused.

```mermaid
sequenceDiagram
  participant H as Host or adapter
  participant E as Shared engine
  participant V as Validation service
  participant I as Captured SQLite read lease
  H->>E: Request authorized context
  E-->>V: Pin epoch, sequence, scope and policy
  V->>I: Resolve facts against captured view
  V->>V: Verify source identity and collect observations
  H->>E: Relevant edit or metadata change
  E->>E: Publish change batch
  V-->>H: Neutral result and captured proof
  H->>E: Verify current source and observations
  E-->>H: Accept or discard stale result
```

An observed A → B → A transition is not the original revision merely because its final digest equals A. A close/reopen with the same editor version still has a new document instance. A version-only change can reuse prepared parse facts when valid, but cannot reuse stale edit authorization. No claim of an atomic filesystem snapshot is made; undelivered external changes remain a limitation.

## Results and coverage

A status describes analysis, not the correctness of the application. `complete` may contain errors, and `partial` may have zero findings. Each of the 127 branches retains explicit coverage and any surviving evidence. A rule disabled by policy or proven nonapplicable is different from an applicable rule that could not be evaluated.

| Status | Meaning | Publication or persistence |
|---|---|---|
| `complete` | Required applicable analysis finished | Publish current findings; eligible disk results may persist, including zero findings |
| `partial` | Some required proof unavailable | Publish independently proven findings and coverage issue; never persist |
| `not_applicable` | Source outside supported domain or participation scope | Clear prior current publication where applicable; no persistence |
| `rejected` | Request or authorization rejected | Protected outcome, no findings or persistence |
| `failed` | Analysis could not finish | Explicit failure; no persistence |
| `cancelled` | Cancellation accepted | No new publication or persistence |
| `stale` | Captured state no longer current | Discard result; no persistence |

Malformed rule output, invalid mappings, unavailable suppression association and unknown metadata cannot be converted into clean results. The `suppression_unavailable` issue is tied to an affected branch and uses the fixed sanitized message defined by policy; it withholds uncertain ordinary matches, not independent valid findings. Mandatory syntax follows its approved bypass and exact anchor rules. See [configuration](configuration.md) and [system diagnostics](rules/system.md). Authorization failures are service outcomes, not synthetic FR-* rule codes.

No protected path, secret or raw traceback is exposed.

## Dependency observations

Validation observes the actual lookups made against the captured context. An observation identifies a typed dependency key, a stable scope partition, the lookup state, reason, signature, stability and capture-local generation. Present, proven absent and unknown are distinct; absence requires a complete relevant universe. A missing installed app in site scope is not a missing app in the bench catalogue.

| Dependency family | What it tracks |
|---|---|
| `source`, `ownership` | Exact source and role/owner/availability |
| `app`, `catalogue`, `site` | Presence, scope membership, discovery, ordering and readiness |
| `doctype`, `controller` | Effective schema and controller chain, members and completeness |
| `symbol`, `module`, `bindings` | Exact names, re-export attempts, signatures and resolved imports |
| `hook`, `hook-name`, `asset`, `patches`, `report` | Relevant registration/name/asset/patch/report facts and scope completeness |
| `registry`, `policy` | Actual version declarations and effective source policy |
| `completeness`, `external` | Relevant universe readiness and verified external resolver fingerprints |

The collector is request-local and nested scopes are isolated. Shared memo hits replay their observations, not just their value. Equal duplicate observations merge; contradictory observations make a capture stale. Negative lookups record exact absence and completeness, not a hash of every unrelated name. Each independent link target and each attempted symbol prefix is observed. A required unknown or unstable observation prevents durable reuse.

An overlay-only contributor, even a negative lookup affected by unsaved edits, makes persistence ineligible.

```mermaid
flowchart LR
  F[Sales Invoice consumer] --> D[DocType lookup]
  F --> T[Child table lookup]
  F --> N[Negative field lookup]
  D --> K[Exact typed keys]
  T --> K
  N --> K
  N --> P[Completeness partition]
  M[Metadata change] --> K
  M --> P
  K --> R[Reverse observation map]
  P --> R
  R --> Q[Only affected active consumers]
```

For example, a newly added custom field may invalidate a previously proven missing-field finding without changing the consumer source. A field addition in an unrelated DocType need not invalidate that result. The [DocType guide](rules/doctype.md) explains the diagnostic itself.

## Cache identity and reuse

The diagnostic cache reuses the existing bench-specific SQLite WAL store (`CacheStore`), with one diagnostic slot per indexed file. There is no separate database or per-site copy of the index. The normalized schema is v7 only when positive release-history evidence establishes that incompatible v7 never shipped; otherwise an incompatible released v7 requires an explicit next-version decision. Unknown history, unrecognized schema, unsafe storage or unqualified active writer blocks mutation.

Diagnostic record format 1 remains unchanged. Old incompatible payloads are not migrated or read through a compatibility alias. A shared schema rebuild is from authorized source; a rule-only semantic change can invalidate diagnostic slots without rebuilding the shared index.

The stable cache key includes full analysis build digest, bench identity, canonical path, source role/language, text and byte digests, parser and registry identities, bench/site scope and site name, authorization projection and effective policy identity. A hit must also verify all stable observations, related source identities and span boundaries. Engine epoch, publication references and editor generations are not persisted as a durable cache key; rehydration reconstructs current identities and finding handles.

Raw reason-only policy changes do not alter effective diagnostic policy identity, but can invalidate configuration-edit plans.

| Candidate result | Durable eligibility |
|---|---|
| Authorized complete indexed disk analysis with stable dependencies | Eligible after currentness checks |
| Complete zero findings or legitimately disabled/nonapplicable branches | Eligible when required coverage and policy proof are complete |
| Open buffer (even saved), snippet, candidate or unindexed file | Never |
| Disk result depending on live-only metadata or related locations | Never |
| Partial, failed, rejected, stale, cancelled or not-applicable result | Never |
| Required unknown/volatile/denied observations or exceeded storage cap | Never |

```mermaid
flowchart TD
  A[Authorize and capture exact source] --> B[Read one eligible candidate slot]
  B --> C{Strict schema and key match?}
  C -->|No| F[Fresh shared validation]
  C -->|Yes| D{Every dependency and span current?}
  D -->|No| F
  D -->|Yes| E[Replay observations and rebuild current finding identities]
  E --> G[Publication or response gate]
  F --> G
  G -->|LSP accepted eligible disk miss| W[Bounded write queue]
  G -->|MCP or ineligible result| N[No diagnostic persistence write]
```

Cache decode or storage failure is a sanitized storage issue. Semantic validation continues through the normal service, not a second fallback validator; no stale cached result is presented as clean. Records contain closed evidence, coverage, stable dependencies and sanitized messages, not raw source, credentials, ASTs, raw configuration or action tickets.

Exact evidence schema and range validation apply to cache writes and reads, including the DT-002 forbidden `field_kind`, canonical `candidates`, and mandatory syntax insertion boundaries. A valid digest alone is not authorization or proof against malicious tampering.

## Persistence and cross-process coherence

The existing `files` and `meta` tables retain identity and slot accounting; normalized relational tables own semantic rows and observations. Empty diagnostic slot is exactly `(NULL, 0, NULL)` for `diagnostics_json`, `diagnostics_size`, `diagnostics_write_seq`. `content_digest` is the exact indexed source-byte identity. The shared meta keys are `diagnostics_total_bytes`, `diagnostics_next_write_seq`, `diagnostics_index_epoch`, `diagnostics_index_revision`. Rebuilds create a fresh epoch; committed proof-relevant index or metadata mutations increment revision. Slot-only writes do not increment the index revision.

Read the committed epoch, revision, relevant metadata and needed row partitions in one SQLite read transaction. End it before expensive parsing. Schema creation/rebuild and initial metadata are atomic. An update derived from a prior census compares the expected committed identity inside its mutation transaction; stale deltas are discarded and reconciled, never relabeled with a later revision.

```mermaid
sequenceDiagram
  participant C as LSP controller
  participant E as Engine currentness gate
  participant S as CacheStore
  participant D as SQLite
  C->>E: Eligible sealed disk result
  E->>E: Recheck authority, source and journal
  E->>S: Guarded write under engine then store lock
  S->>D: BEGIN IMMEDIATE
  S->>D: Compare committed epoch, revision and row identity
  alt Exact proof and sufficient capacity
    S->>D: Prune bounded oldest slots if needed
    S->>D: Update slot, size, sequence and total atomically
    S->>D: COMMIT
  else Changed identity or failed guard
    S->>D: Skip or rollback
  end
  S-->>C: Write outcome, independent of finding validity
```

Pruning is deterministic by accepted write sequence then canonical path, with bounded batches; it preserves index metadata. Clears compare both record digest and sequence, including identical-content newer writes. All slot changes, pruning and aggregate updates roll back together on abort. Startup accounting must be verified before writes; corruption disables writes until authorized bounded reconciliation. A process-local lock cannot prove another process's index state. Cross-process writer and host capabilities remain release gates.

Embedded and standalone MCP can read eligible records but never queue diagnostic persistence writes.

## Incremental invalidation

The engine publishes neutral change batches after authoritative committed index changes. Batches carry epoch, sequence interval, exact changed keys, uncertainty partitions and source lifecycle events. The bounded journal supports currentness checks, including intervening A → B → A transitions. A gap or overflow prevents a false proof of unchanged state. Relevant unknown partitions cause conservative revalidation, not silent retention of stale findings.

| Change | Affected analysis |
|---|---|
| Python edit or new export | Source and observers of changed module/symbol/binding keys, including previous misses |
| Schema edit | Exact DocType, child/table-parent and direct link observers |
| Hook or whitelist change | Exact registration, chain and symbol observers |
| Patch create/delete | App patch and negative registration observers |
| Policy change | Affected app/site paths and effective semantic policy; no global index rebuild |
| Site switch | Retire prior selected-site publication and revalidate eligible sources; retain shared index |
| Trust/root revocation | Cancel, clear and revoke affected handles before further access |
| Readiness recovery | Retry affected partial or negative observations |

Only active accepted results have reverse observation edges; an unpublished source without edges is not proven unaffected for a prospective action. On new accepted result, replace its old edges atomically. Unchanged current findings can remain visible; stale findings must clear if proof fails. A disk slot may remain physically present yet fail full verification on the next read. Unrelated completion, navigation and semantic tokens retain their own editor observation lifecycle.

## Scheduling and cancellation

The LSP controller owns one event-loop scheduler. It coalesces one latest desired job per canonical path, with one running job per path. Priority is open document, changed disk, workspace cursor; fairness permits lower-priority dispatch after eight consecutive high-priority dispatches when eligible. Open changes debounce 150 ms; open/save schedule immediately after authoritative preparation.

Cancellation is cooperative, and the worker slot is retained until actual exit. No unbounded per-file tasks or busy retries. Workspace discovery uses one bounded cursor; total is unknown until enumeration completes. Metadata-only readiness can produce partial open-file results, not a clean workspace result.

```mermaid
stateDiagram-v2
  [*] --> Desired
  Desired --> Running: Eligible dispatch
  Running --> Superseded: New generation or cancel
  Superseded --> Desired: Worker exits and newer request eligible
  Running --> CurrentnessCheck: Result returns
  CurrentnessCheck --> Accepted: Exact current proof
  CurrentnessCheck --> Discarded: Stale or protected
  Accepted --> [*]
  Discarded --> [*]
```

An editor save retains live-buffer identity until close. Closing retires the instance, removes the overlay and reconciles disk before scheduling disk validation. Workspace cancellation affects that run only, not independent open/changed requests. Shutdown stops admission, retires sessions, cancels jobs and joins actual workers before closing the engine. Late results or writes from retired sessions are discarded.

## Prospective validation

A quick action is not safe just because its edit matches a diagnostic. It must use the same validation pipeline with a pure request-local overlay. Compare original and candidate using mapped spans, stable branch/evidence and coverage, provider-specific postconditions and exact authority.

Preserve unrelated findings; reject new unrelated findings, new syntax errors, unexplained disappearance, or changed incomplete coverage. An explicitly permitted partial remediation must still prove its own effect. Source fixes cannot hide findings through changed suppression or policy.

```mermaid
flowchart TD
  A[Exact current finding and provider proof] --> B[Build isolated prospective overlay]
  B --> C{Computed semantic delta}
  C -->|Contribution preserving| D[Prove complete equal external signatures]
  C -->|Contribution changing| E[Complete authorized consumer census]
  C -->|Explicit policy only| F[Prove effective policy scope and partitions]
  C -->|Confirmed install command| G[Actual post-dispatch reconciliation]
  D --> H[Validate edited and related proof sources]
  E --> H
  F --> I[Verify expected policy effects]
  H --> J{Complete closure and postconditions?}
  I --> J
  J -->|Yes| K[Seal proof and recheck before application]
  J -->|No| L[Withhold executable action]
```

Contribution-preserving proof covers every externally observable semantic signature, including negative lookup domains. Contribution-changing proof needs a complete census of eligible sources, including open overlays, cross-app and previously unvalidated consumers; absent reverse edges alone cannot exclude them. Current complete observations may prove exclusion, otherwise validate the original and candidate. Closure counts every needed source including related proof against 64 sources / 8 MiB, within 8 edited targets / 2 MiB and 256 replacements.

Exceeding bounds or unknown census means no executable variant. Explicit policy-only actions use declared policy partitions; install commands require real authorized dispatch and actual membership reconciliation, not hypothetical source success. Independent patch scaffolding includes planned directories, initializers and registration in the pure overlay, with no real resource creation during validation. Actual host guard support and unresolved outcome contracts remain gates; see [quick actions](quick-actions.md).

## LSP transport

LSP ranges are zero-based UTF-16 code units, mapped from half-open root code-point spans. MCP ranges are zero-based Unicode code points. For `a😀b`, the `b` span is `[2,3)` in code points and `[3,4)` in UTF-16. Related locations have their own source maps; embedded expressions map to the raw JSON host first. Mandatory syntax may have verified zero-width insertion boundaries; ordinary anchors retain their stricter constraints. No clamping, surrogate splitting or invented ranges.

The `textDocument/publishDiagnostics` collection uses canonical rule code, source `frappe-vscode`, severity mapping error=1, warning=2, info=3 and authorized related information if negotiated. Data contains opaque current publication/finding references and surviving evidence digests if supported. These are not trusted edit authorization; stale handles fail. `codeDescription` and tags are omitted until separately approved; the [rule guides](README.md#rule-links) already supply stable destinations. Partial coverage and operational failures are status messages, not new diagnostic codes.

`frappe/filesChanged` is acknowledged and sequenced per session. Gaps require rescan at the returned `expected_seq`; duplicate accepted sequence with identical payload is idempotent. Batches contain changed/deleted file URIs or a rescan flag with empty arrays. Watcher events are hints; authorize and verify actual source state. `frappe/configureEditor` carries a full trusted context and revision, with one in-flight request and explicit accepted/invalid-policy/stale/rejected acknowledgement.

Invalid desired policy is not silently treated as current last-good policy; the diagnostic configuration/LSP and MCP integration contracts wording boundary remains in [configuration](configuration.md). Actions wait for current session and accepted settings acknowledgement. Workspace commands `frappe-vscode.validateWorkspace` and `frappe-vscode.cancelWorkspaceValidation` use run IDs; status reports readiness and actual processed counts at bounded frequency, including terminal events.

No percentage until total known.

```mermaid
sequenceDiagram
  participant V as VS Code
  participant E as Engine and controller
  V->>E: frappe/configureEditor full revision
  E-->>V: Accepted or explicit invalid policy
  V->>E: frappe/filesChanged session and seq
  E-->>V: Ack after reconciliation and invalidation
  V->>E: frappe/diagnostics/startWorkspace
  E-->>V: Run ID and running or blocked
  E-->>V: frappe/diagnostics/status bounded progress
  E-->>V: Current publishDiagnostics
  V->>E: Cancel named workspace run if requested
  E-->>V: Actual terminal status
```

## MCP transport

The only validation tool remains `validate_frappe_file`. It accepts exactly one of a file request or a snippet request. The following are illustrative valid argument shapes, not executed requests:

```json
{"file_path":"/authorized/app/example.py"}
```

```json
{"code":"print('example')","language":"python"}
```

Snippet languages are `python`, `javascript`, `json`, `patches`; optional `context_path` and `doctype_context` are validated context only. No caller-supplied policy, site, version, execution or action parameters; no legacy implicit Python/file-wins fallback. Standalone startup retains trusted bench/workspace/storage options and supports explicit `--site` and `--diagnostics-settings` under approved roots. An omitted settings file uses canonical defaults; invalid supplied settings remain invalid. The operator-selected file is strict bounded JSON, no arbitrary settings export or secrets.

Embedded MCP shares the accepted LSP context; standalone cannot claim unsaved-editor parity.

The response uses the existing MCP text content JSON envelope with `isError`. It reports `status`, `position_encoding`, nullable source/context, actual `diagnostic_count`, `diagnostics`, `issues`, `coverage` and explicit transport returned/omitted counts. Complete, partial and not-applicable are non-error tool results; rejected, failed, cancelled and stale are error results. A 64 KiB UTF-8 cap preserves whole records and truthful counts; status is analysis status, not transport completeness. Truncated zero visible findings is not proof of clean code.

No pagination token or retained result store. HTTP validation requires initialized session; duplicate active request IDs are rejected per session, cancellation only affects the matching session and typed ID. Stdio reads cancellation independently of bounded ordered dispatch. Session expiry, disconnect and shutdown cancel owned validations; no unrelated tool behavior changes.

## Resource limits and failure behavior

These are design bounds and measurement obligations, not benchmark results. Other exact parser, lookup, policy and action limits remain in their respective guides and requirements.

| Resource | Bound | On limit |
|---|---:|---|
| Source bytes | 2,000,000 UTF-8 bytes | Explicit resource issue, no truncation |
| Actual validation workers | 4 total per engine; 1 interactive reserve while workspace active | Bounded admission, busy response if necessary |
| Pending path jobs / workspace batch | 512 / 64 | Coalesce and dirty-partition cursor |
| Workspace cursors / fairness | 1 per controller scope / 8 high-priority dispatches | Yield to eligible lower priority |
| Open change debounce / open or save | 150 ms / 0 ms after reconciliation | Coalesce current generation |
| Change journal | 2,048 batches / 100,000 changed keys | Stale older capture or explicit uncertainty partition |
| Active reverse edges | 1,000,000 | Evict unpublished reusable records first; clear affected publication if proof cannot fit |
| Record bytes / stable observations | 1 MiB / 2,048 | Skip persistence, not semantic correctness |
| Read/write batch / write queue | 64 / 256 | Bounded cursor or skip storage |
| Diagnostic slot payload budget | 512 MiB per bench | Deterministic bounded pruning |
| Prospective closure | 64 sources / 8 MiB | Withhold action |
| Action edit budget | 8 targets / 2 MiB / 256 replacements | Reject plan |
| Watcher batch / debounce / max delay | 512 paths / 250 ms / 1,000 ms | Explicit authorized rescan |
| Progress notifications | At most 4 per second, always terminal | Coalesce |
| HTTP body / stdio line / startup settings | 2 MiB each | Reject or bounded drain |
| Ordinary stdio queue | 32 messages | Reject excess, keep cancellation responsive |
| MCP response text | 64 KiB UTF-8 | Whole-record omission with counts |

The performance and packaging contracts performance targets include 150 ms p95 service and 350 ms p95 event-to-publication for warm small interactive sources, 512 MiB diagnostic payload storage with 2 GiB settled SQLite total and 3 GiB physical peak. These require measurement on actual supported hosts. Do not infer performance, shared-writer correctness, transport flood resistance, safe host writes or native parser availability from the design alone.

## Related documentation

- [Diagnostics reference](README.md)
- [Architecture and shared analysis](architecture.md)
- [Configuration and suppression](configuration.md)
- [Quick actions and safety](quick-actions.md)
- [Developer guide](../dev.md)
- [Publishing guide](../publish.md)

## Retention and maintenance lifecycle

The source index stores canonical per-source contributions in normalized rows; retained data must satisfy the existing semantic and navigation contracts.

## Cache row identity

Preserve existing `files` primary key (canonical path), app, role, stat hints, `payload_json`, and approved persistence and invalidation `content_digest`, `diagnostics_json`, `diagnostics_size`, `diagnostics_write_seq`. Use the planned v7 schema cutover if v7 has not been released; do not introduce a second transition or compatibility shim.

If an existing v7 implementation has been released, the new payload must have a separately approved incompatible schema version. Exact indexed text/byte identities, projection/build/parser/registry identity, source role, status and provenance are carried by the same authorized captured source and closed projection, never inferred from timestamps. Retain the full approved validation and cache contracts transactional meta epoch/revision/sequence/aggregate contracts.

A compact payload cannot be labeled complete until its required facts and lookup universes are proven. Keep failures and incomplete coverage distinct from absence. Neither slot nor source cache becomes an authorization bypass.

Closed envelope (conceptual fields, final exact serialized spelling and digest codec must follow approved capture and dependency contracts/B; no extra parallel revision representation): `role`, `source_revision`, `projection_identity`, `coverage`, `contribution`. The row owner/path and existing identity fields may supply envelope values instead of duplicate JSON keys. `coverage` retains applicable proven/unavailable/partial facts and source/provenance limits.

No legacy fallback, raw source or AST. Arbitrary source-derived strings are allowed only where part of an actual public/semantic value (e.g. field default, hook target, expression, docstring); do not indiscriminately erase these. Avoid storing raw sensitive data; source acquisition and identity/validation and cache contracts denied path and error sanitation remain binding.

## Stored semantic data by source kind

The projections below describe the retained fields and on-demand reconstruction rules. Remove a field only after targeted parity checks establish equivalent behavior; unproven dynamic containers remain unavailable rather than guessed.

### Python symbols and references

Canonical function, method and class rows are stored once per source, with exact source order and identity. Canonical function/method attributes: name, qualname, start/end line/column, parameter descriptors (name, annotation, default, precise parameter kind including version-qualified binding facts), return annotation, docstring, decorators, whitelist/guest status, explicit proof/coverage where required. Class attributes: name, start/end line/column, bases, decorators, methods and proof/coverage. Derive `file_path` from row; preserve file-specific source identity and order.

Remove redundant `fns`, `cls`, `wl` serialized copies at same cutover; replace all consumers with shared canonical record access, not three adapter caches. Derive endpoint dotted path using exact current module and qualname; preserve existing filtering/order and method/class identities. `has_exec` derives from the canonical top-level function candidate with proof, not a substitute for patch contract validation.

`calls_db_commit` and analysis-only syntax flags move to exact prepared source only when direct resolution/diagnostic parity is established; otherwise preserve them. Keep imported aliases and module identities; re-export resolution remains bounded. Module-variable records retain name/line plus source locator; raw RHS and literal value returned by existing MCP symbol tool are extracted from the same captured authorized revision on demand, not dropped from output.

No source-independent guessed result.

Python cross-references: retain each existing `calls` record (`c`, `dt`, `f`, `ff`, `l`), exact occurrence/provenance, applicable binding/completeness required by approved rules. Retain direct hook access fields `h,l,c,k,sym,dts,def,typ,app,expr`, wrapper definitions `q,i,p,l` and candidates `callee,pos,kw,line,col,symbol,expr`.

Keep positional holes, keyword keys, duplicate calls and source positions. For MCP `find_doctype_references`, existing behavior emits call sites when `doctype_arg` equals query and (if specified) field membership matches; use this indexed projection when exact coverage proves equivalence. For JS add a compact reference projection of call sites used by same tool (callee, DocType argument, source location and current coverage; keep actual JS field-filter behavior until separately approved).

Keep JS asset relative paths. For new reference types required by approved diagnostics, add only documented fields; dynamic/uncertain paths remain unknown. Existing `find_field_usages` also performs source-level textual scans and controller-related checks: use compact reference hits first and preserve its bounded authorized source scans for uncovered patterns; no claim of completeness from current call summary alone.

No new cross-reference feature semantics implied.

### DocTypes, reports and customization data

Keep normalized ordered DocType metadata and every DocTypeField property listed in the register. Derive repeated app/path and base source from row; keep exact public DTO output. Retain full ordered `links` and `permissions` records because graph and MCP consumers expose them. `actions`/`states` are conditional lazy candidates only after public serialization and parity check.

Do not remove a metadata field just because one diagnostic does not use it. Report identity/type/module/standard flag remain. Base/effective schemas may share immutable unchanged field records; copy only changed field/property values; retain overrides, source provenance, child links and distinct scope views. Maintain effective editor schemas and reverse relationship maps, not full source copies. Existing schema compressor output remains byte/semantic equivalent after normalized comparison.

For `fixture_json`/`custom_json`, replace `records` with ordered projection of Custom Fields and Property Setters. Each record includes original envelope kind, source occurrence/ordinal, effective target DocType, original present-key values (missing distinct from null), exact provenance and coverage. Custom Field keys: `doctype`, `dt`, `fieldname`, `fieldtype`, `label`, `options`, `reqd`, `unique`, `read_only`, `hidden`, `default`, `fetch_from`, `depends_on`, `mandatory_depends_on`, `read_only_depends_on`, `in_list_view`, `in_standard_filter`, `length`, `precision`, `permlevel`, `insert_after`. Property Setter keys: `doctype`, `doc_type`, `property`, `value`, `field_name`, `doctype_or_field`.

Preserve actual merge order `(app rank, file path, record order)` and current type/coercion, envelope default target and old/new `customization_targets` census. Other record types are not added to schema merge, but preserve any target hints consumed by current invalidation, and acquire raw source for fixture diagnostics and any additional consumer. Don't collapse duplicate keys/order in diagnostics (use shared analysis and parsers positional parser).

Malformed input must retain explicit incomplete projection, not turn into empty valid records. Unknown extra consumers or fields gate removal; record exact reasons and do not replace unknown with false.

### Hooks, patches and other files

Hook projection keeps evaluated tracked values, registration occurrence/role/context key/target, locator, opaque provenance, display usages and version/projection identity. Compute each current merge location at producer using the same `_find_hook_line(code,target,context_key)` input when preserving old display behavior; proposed shared analysis and parsers exact provenance is authoritative for new diagnostics. Include ordered `doc_events`, override chains, doctype JS/list/tree/calendar, fixtures (dt and filters), scheduler including cron, permission hooks, known/unknown names and source completeness.

Static hook values may include nested data; retain until exact public consumer coverage establishes safe projection. `hook_usages` currently caps displayed doctypes/targets at 20/15; not proof of full diagnostic coverage. Avoid interpreting opaque registrations as absent.

Preserve app/version/site order semantics; unresolved /remain unchanged. No raw full `text` field. For navigation/quick-action exact span acquire authorized source if locator alone cannot prove target.

Patch contribution is existing approved patch grammar and registration/validation and cache contracts shared ordered grammar: all occurrences, raw registration identity (including suffix/inline), phase/section, resolved target if proven, comment/position spans, malformed/unknown evidence and exact source digest.

No `text` in index. Existing set-returning `parse_patches_txt` consumer moves to shared grammar/derived membership where appropriate. Patch creation reads current original raw bytes/text using approved source/RawRevision and guarded host operation.

No reconstruction of entire original file from compact rows. Generic JSON, report SQL and workspace Python/JS inventory rows retain role/module, exact identity and coverage; read on demand or scheduled validation; no full raw file content.

## Bounded reads and memory

1. Initial index enumerates all authorized classified files, reuses unchanged contributions only after required identity proof. Iterate partitions and serialize in bounded 64-source batches, not whole-cache encoded rows plus decoded rows plus unbounded upsert list; preserve persistence and invalidation read transaction identity across partitions and committed mutation guard. If bounded coherent snapshot cannot be obtained, refuse durable proof, reconcile rather than mix epochs. Release batch payload/serialization once accepted; publish early metadata with source-index-ready false until remaining scope complete. Use existing worker/queue limits, not new per-file task or pool.
2. One shared prepared source per exact authorized source/parser revision, one preparation per capture. Remove MCP per-file `_py_index_cache`/`_js_index_cache` strong references to full analyses. Existing shared Python and JS parser cache bounds are initial ceilings (64 / nominal 1,000,000 Python characters and 8 JS entries), not proof of heap bytes. Do not keep a single oversize cold entry merely to satisfy hit counts. Proposed rule: source text above retention budget is request-local only; validation and cache contracts source max 2,000,000 bytes remains. All active buffers and actual workers counted separately, existing validation and cache contracts/performance and packaging contracts bounds and RSS gate binding. Exact replacement shared byte/object limits need measurement approval; no arbitrary new budget declared. Distinct registry-specific facts invalidated independently of syntax when safe. Release on close/eviction/cancel; keep actual worker slot until worker exits. Avoid second whole-project `SchemaMerger` cache per MCP service by using shared effective views for equivalent behavior, otherwise request-local specialized view (include_behavior flag and current coverage preserved). No retained old snapshots outside actual active captures/current controller references.
3. Use one bounded workspace cursor, 512 pending coalesced jobs, 4 running workers, 64-source batch, existing interactive reserve/fairness and cancellation. Maintain current findings and negative observations; do not remove reverse edges required to certify a published result. At 1,000,000 edge cap follow persistence and invalidation explicit incompleteness/clear affected publication, not silently forget. Reusable record eviction doesn't remove necessary current observations.
4. Retain persisted diagnostic slots with validation and cache contracts strict `CacheKey`, neutral codec, dependency proof and 1 MiB per record / 512 MiB aggregate; fetch by current canonical path or bounded selected batch, no all-slots `load_file_diagnostics()` eager dictionary. Decode and verify on demand. Current publication controller may keep compact current record and evidence required for actions; no second reusable full copy. On startup rebuild current dependency edges only for accepted published results; unselected disk slots aren't current publications. Subsequent workspace cursor verifies all applicable files. No assumption that cached unseen source has no dependents for prospective safety. Storage failures are cache misses with typed issue and fresh analysis, not permission to return stale output. Never run full VACUUM per edit; preserve WAL, transactional accounting and multi-process guard.

## Invalidation and maintenance

| Event | Exact required behavior |
| --- | --- |
| Open / edit | Register authoritative document instance/version/text; compare compact contribution and observed signatures; coalesce latest job; invalidate old live currentness; revalidate changed file and relevant consumers; do not persist unsaved source/results. |
| Save / external edit | Guarded exact byte and text identity; compute changed contribution; transaction compare captured epoch/revision; commit current index rows, old/new indexed observation keys and relevant negative lookups; queue changed/affected files only. Live origin stays live until close. |
| Close | Remove matching live instance/overlay; release unpinned source and facts, retire action/publication identity; re-read authorized disk revision or verify proof and enqueue applicable current disk work. |
| Delete / rename | Remove old row, slot and edges transactionally; add new role only if authorized; invalidate consumers of old/new keys including prior misses; clear obsolete URI diagnostics. |
| DocType / fixture / Property Setter change | Rebuild affected effective schema, old/new targets, dependent Link/Table/Dynamic Link or child parents and all observed consumers; maintain property provenance. |
| Python symbol / alias / hook wrapper change | Invalidate exact module, old/new export identities, wrapper definition/caller edges and hook/schema/controller consumers; use scoped closure. |
| Hook / patch change | Recompute ordered contributions and location/identity; invalidate registered consumers and negative lookups; preserve site order semantics. |
| Policy / registry / parser / selected site | Apply diagnostic configuration/validation and cache contracts effective scope; invalidate relevant results and semantic projections; reuse unaffected exact syntax/metadata only when proof valid; no blanket index clear unless incompatible projection requires rebuild. |
| App removal / trust revoked | Stop new reads, cancel stale captures, remove/retire unauthorized records and publications, purge reusable slots/objects; do not expose old protected text. |
| Unknown / missed watcher sequence | Mark relevant partition dirty, bounded reconciliation cursor; no silent false negative from incomplete graph or missing observation. |
| Late result / candidate | Compare current source, epoch, policy, registry and dependency observations; reject stale/unauthorized result. Candidate overlay never persists or mutates accepted index. validation and cache contracts closure limits 64 sources/8 MiB remain. |
| Slot eviction / cache I/O failure | Keep metadata and active proof; revalidate when needed; typed cache issue; no stale reuse or whole-workspace cache deletion. |

Changed file does not always imply changed semantic contribution. Reuse unaffected consumers only when all relevant observations and currentness are proven; revalidate the changed source itself even if public symbols are unchanged (e.g. body-only security change). Never suppress initial configured workspace scan or explicit full validation merely to meet memory metric. Full-text reference search may legitimately read more files when the index cannot prove coverage, but retain no whole-project analysis cache.

## Cache management commands

| Command | Host/API contract |
| --- | --- |
| `Frappe: Clear Diagnostic Cache` (`frappe-vscode.clearDiagnosticCache`, `frappe/clearDiagnosticCache`) | Trusted VS Code command for current authorized bench, no arbitrary filesystem path input. Cancel/retire queued reuse/write tokens and use existing store transaction to clear slots (`NULL,0,NULL`) and update aggregate; do not delete semantic rows. Use generation guard against in-flight write resurrection. Release only reusable memory records, not live buffers or proof of current accepted findings; queue applicable open/current validation as needed. Return `ok`, `cleared_records`, `cleared_payload_bytes`, status/typed issue; do not claim physical DB shrink. |
| `Frappe: Rebuild Workspace Index` | Reuse `frappe-vscode.reindexBench` and `frappe/reindex` existing path, label can be clearer. Confirm user intent, stop obsolete jobs, rebuild authorized extension-owned rows and slots in fresh epoch under approved validation and cache contracts lifecycle, reapply authoritative live overlays, restart eligible validation. Preserve source files, settings, site DB and unrelated caches. Success only after coherent ready state; failure/partial status honest. |
| `Frappe: Show Index Statistics` (`frappe-vscode.showIndexStatistics`, `frappe/indexStatistics`) | Read-only trusted command, no arbitrary path or raw text. Return captured current scope status, counts by file kind, complete/partial/unavailable contributions, indexed payload encoded bytes, diagnostic slot count/bytes, db/WAL/SHM sizes, prepared-cache entries/source volume, current publication/reverse-edge counts, hit/miss/eviction counters and process RSS only if actual measured. Values with unavailable instrumentation explicitly unavailable, not zero. No user source, paths, secrets or telemetry upload. |

Use existing extension and LSP protocol composition, not MCP mutation tools or direct UI deletion of SQLite files. Serialize maintenance against current store/accounting and cross-process ownership; on busy/denied/unknown no success. Clear/rebuild do not touch the app tree. No separate "clear whole file tree" operation needed. Maintenance requires explicit permission; command availability must be qualified.

## Captured SQL reads and durable observation queries

Use the [shared SQLite lifecycle](../source-index.md#sqlite-backed-semantic-index-and-query-lifecycle). A read lease pins the store generation and matching active overlays; the neutral rule service consumes typed facts, not SQL. Capture and publication are distinct: recheck source, authorization, policy and observed dependencies before publishing.

Only accepted stable complete indexed-disk slots own durable `observers`/`observations` rows; replace or clear both atomically. Closed-file reverse dependency queries use indexed keys, including negative observations. Active/editor/volatile proof is bounded to actual active ownership. Candidate overlays mask removed facts and never persist bytes or results. On save, close, create, delete or rename, reconcile exact per-source contributions and old/new keys. Workspace enumeration uses bounded generation-tagged pages and does not retain an entire source inventory.

Dirty partitions and unavailable coverage remain explicit. No eager hydration or resident fallback. Schema/version mismatch is not permission to delete a store; verify ownership, release history and actual writer/WAL conditions first.

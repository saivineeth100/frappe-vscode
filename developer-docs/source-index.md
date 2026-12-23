# Source index and semantic queries

**In this guide**

- [How indexing and validation share source facts](#how-indexing-and-validation-share-source-facts)
- [Source identity and authorized acquisition](#source-identity-and-authorized-acquisition)
- [Shared parser contracts](#shared-parser-contracts)
- [Typed dependencies and invalidation](#typed-dependencies-and-invalidation)
- [Persistence and maintenance](#persistence-and-maintenance)
- [Resource and qualification orientation](#resource-and-qualification-orientation)
- [SQLite-backed semantic index and query lifecycle](#sqlite-backed-semantic-index-and-query-lifecycle)


## How indexing and validation share source facts

`FrappeEngine` and its split `storage/` modules (`sqlite_store.py`, `discovery.py`, `invalidation.py`, `cache_store.py`) own the lean normalized SQLite v7 + FTS5 index, warm-start `(dev, ino, mtime_ns, size_bytes)` stat fast-path, and short-lived pooled read transactions. `dependency_tracking.py` (`C04`) stays a pure, zero-I/O leaf defining the 6-kind `DependencyStore` `Protocol`, implemented by `SqliteDependencyStore` in `C05`. The shared parsers (`C06`) and semantic query ports (`C07`) supply schema, hook, controller, symbol, endpoint and graph projections to editor features, diagnostics, MCP, CI and UI.

Only the LSP diagnostic controller (`C11`) can admit eligible accepted disk results for persistence; MCP (`C14`) may read eligible slots but cannot enqueue writes, and CI (`C27`) has no diagnostic persistence write authority.

No live records, HTTP bodies, notebook output or logs belong in this index. See [shared engineering contracts](../implementation-plans/contracts/shared-engineering.md#3-lean-sqlite-storage--indexing-contract-c05), [diagnostic architecture](diagnostics/architecture.md#lean-semantic-index), and [validation and caching](diagnostics/validation.md#retention-and-maintenance-lifecycle).

```mermaid
flowchart TB
  S[Authorized disk source] --> ID[Exact byte and text identity]
  ID --> P[Compact contribution producer]
  P --> TX[Guarded index transaction]
  TX --> DB[(Normalized SQLite WAL index)]
  DB --> BASE[Read transaction and exact identity]
  BASE --> V[Scoped bench query]
  BASE --> SITE[Site-qualified query]
  B[Authoritative open buffers] --> LIVE[Request-local/live overlays]
  V --> LIVE
  SITE --> LIVE
  LIVE --> Q[Captured queries and validation]
  Q --> F[Current neutral findings]
  F --> CTRL[LSP controller currentness gate]
  CTRL -->|Eligible complete disk result only| SLOT[Neutral codec / guarded slot]
  SLOT --> TX
  DB -->|Lazy bounded candidate read| Q
  PROS[Prospective overlay] --> Q
  PROS -. never persists .-> NO[No mutation of accepted rows]
```

```mermaid
flowchart LR
  S[Captured source] --> P[Shared source analysis bounded prepared objects]
  P --> F[Compact canonical contribution]
  F --> I[Engine and index storage SQLite index and captured read lease]
  P --> V[Validation service validation]
  I --> V
  V --> R[Neutral result]
  R --> C{validation and cache contracts currentness and eligibility}
  C -->|current complete| U[LSP diagnostics adapter publication and active reverse proof]
  C -->|current partial| J[Publish proven findings and coverage; retain observations; no write]
  C -->|current failed rejected not_applicable| K[Clear prior findings; typed status; no write]
  C -->|stale cancelled| N[Discard; no clear or edge replacement]
  U --> H{LSP_diagnostics_adapter accepts complete eligible stable indexed disk?}
  H -->|yes| D[Lazy guarded slot 1 MiB / 512 MiB]
  H -->|no| L[No write; live candidate snippet or unstable proof]
  V --> M[MCP reads only; never queues writes]
  D -->|verify on demand| V
  P -->|evict unowned| X[Release reusable object]
  D -->|prune slots only| X
  U -->|revocation or saturation| Y[Clear affected / incomplete]
```

## Source identity and authorized acquisition

Source capture binds authorized roots, epoch, scope, registry/policy, source role and exact byte/text identity, plus currentness observations. Distinct disk, editor buffer, snippet and candidate revisions are not interchangeable. Equal text does not equate current lifetime or file identity; buffer document instance changes at reopen even if version same. Capture live editor once, never mix disk bytes with live text. Disk read authorization, actual identity and exact bytes/digest (not stat-only) precede analysis.

Snippet explicit language/context role, no guessed file ownership or persistence. Candidate overlays are request-local, nonpersisting and nonpublishing. Shared SourceRevision is DiskRevision | BufferRevision | SnippetRevision | CandidateRevision; RawRevision is separate edit precondition union. Exact identity declarations below are capture and dependency contracts excerpt; further CandidateRevision/RawRevision and canonical encoding are controlled by validation and cache contracts and authorized Editor semantic projections/MCP router/Bench and explorer UI/Webview lifecycle/CR22 amendments.

No new wire fields.

```python
# root models.py (shared, transport-free)
@dataclass(frozen=True, slots=True)
class DiskRevision:
    canonical_path: str
    dev: int | None  # device/inode pair (file_identity property returns tuple[int, int] | None)
    ino: int | None
    mtime_ns: int
    size_bytes: int
    byte_digest: Digest
    text_digest: Digest
    encoding: str = "utf-8"  # verified utf-8
    newline_kind: Literal['lf','crlf','cr','mixed','none'] = "none"

@dataclass(frozen=True, slots=True)
class BufferRevision:
    document_instance: int  # monotonic open generation within engine epoch
    editor_version: int | None
    change_generation: int  # increment for every accepted version/text lifecycle event
    text_digest: Digest

@dataclass(frozen=True, slots=True)
class SnippetRevision:
    request_nonce: str
    text_digest: Digest

@dataclass(frozen=True, slots=True)
class AnalysisSource:
    canonical_path: str | None
    origin: Literal['disk','live_editor','snippet','candidate']
    language: SourceLanguage  # Source classification, not raw extension
    text: str  # request-local only
    revision: SourceRevision
    source_generation: int
```

Pin coherent view; authorization and dependency observations accompany the exact values returned. A later source read must match chosen indexed contribution or yield unknown/stale.

No atomic global filesystem snapshot guarantee; accepted engine event sequence and actual source read checks are proof boundary. Readiness is per-kind and relevant app/scope; metadata-only may produce partial structural evidence, not a clean entire workspace. An absent result requires complete relevant universe, distinct from unknown due to denied/unreadable/unsupported/dynamic metadata. Database-only customization not silently inferred from files.

## Shared parser contracts

| Language | Structural parser | Existing capability retained | Required change |
|---|---|---|---|
| Python | Parso, existing pinned 0.8.7 | `PythonSource`, grammar/cache, CST, symbol analysis | General call/assignment/context facts, strict version availability, scoped binding and recovery evidence |
| JavaScript | Tree-sitter JavaScript grammar via Python bindings | `JSScan`, registry-driven call/field/form/cursor projections | Replace token scanner and heuristic lexical analysis with shared syntax tree and structural visitor; do not keep old parser as fallback |
| JSON | Strict position-aware recursive-descent JSON parser in `facts/json.py` | Existing indexed schemas and Python JSON decoding semantics for literals | Parse captured source once; retain duplicate members and spans; controlled embedded JS |
| patches.txt | Deterministic line grammar in shared `frappe_engine/patches.py` | Indexed raw text, live buffers, dependency tracking | Replace set contract with ordered typed entries and sections |
| hooks.py | Same PythonSource CST | Static hook evaluator and merged hooks | Add source provenance and exact spans, not another evaluator |

Python uses existing PythonSource and Parso 0.8.7; the approved CPython syntax confirmation is not a second semantic parser. No silent grammar substitution. JS uses the selected shared Tree-sitter JS grammar and shared JSScan structural facts; old scanner is not fallback at qualified cutover. Pins/ABI/platform and grammar coverage require performance and packaging contracts feasibility, not assumed installed wheel support.

JSON diagnostic positional parser remains in diagnostics facts/json.py; lower index metadata decoding remains the existing contract, not a second diagnostic parser. Preserve duplicate members and reversible decoded-to-root mapping for recognized embedded JS. Patches use ordered entries and sections, not sets; hooks use the same Python CST and static evaluator. Jinja is static context adapter Template context service, no rendering/exec; actual grammar and versioned helpers require qualification.

Exact lexical resolution, ownership, uncertainty and provider contracts are in python and source coordinates/B/C and [editor intelligence](editor-intelligence.md), [templates](templates.md), [scaffolding](snippets-and-scaffolding.md). The source compatibility approved rule-specific evidence and registry amendments remain authoritative; do not infer framework binding from arbitrary dotted spelling.

### Neutral fact contracts

```python
@dataclass(frozen=True, slots=True)
class SourceSpan:
    start: int  # absolute Unicode code-point offset inclusive
    end: int    # exclusive, start <= end <= len(text)

class FactStatus(Enum):
    COMPLETE = 'complete'
    PARTIAL = 'partial'
    UNAVAILABLE = 'unavailable'
    NOT_APPLICABLE = 'not_applicable'

@dataclass(frozen=True, slots=True)
class FactIssue:
    reason: str  # stable non-rule reason, see below
    span: SourceSpan | None

@dataclass(frozen=True, slots=True)
class FactResult(Generic[T]):
    status: FactStatus
    value: T | None
    issues: tuple[FactIssue, ...]
    uncertain_spans: tuple[SourceSpan, ...]
```

COMPLETE may be empty; PARTIAL carries only proven facts; UNAVAILABLE/NOT_APPLICABLE carry no value. Request-local typed providers memoize failures and successes, freeze output, replay observations on memo hit, check cancellation and release with actual worker lifetime. No independent rule parser or import/application execution. Provider DAG exact shared analysis and parsers table below; SOURCE_MAP root offset conversion handles CRLF, BOM and Unicode; embedded maps before wire mapping. See [protocols](protocols.md) for wire encodings.

| Key | Output / owner | Dependencies | Applicability |
|---|---|---|---|
| SOURCE_MAP | SourceMap / `spans.py` | captured source | all supported inputs |
| PYTHON | PythonFacts / `facts/python.py` | SOURCE_MAP, shared PythonSource, captured registry | Python |
| JAVASCRIPT | JavaScriptFacts / `facts/javascript.py` | SOURCE_MAP, shared JSScan, captured registry | JS |
| JSON | JsonFacts / `facts/json.py` | SOURCE_MAP | JSON |
| EMBEDDED_JS | EmbeddedJsFacts / `facts/json.py` | JSON, shared JS parser, captured registry | recognized JSON fields only |
| PATCHES | PatchDocument / shared `patches.py` | SOURCE_MAP, captured text | patches.txt |
| HOOKS | HookFacts / `facts/hooks.py` | PYTHON, static hook evaluator, captured hook/symbol services | verified hooks.py context |
| TRANSLATIONS | TranslationFacts / `facts/translations.py` | PYTHON or JAVASCRIPT or EMBEDDED_JS according to language | Python, JS, eligible JSON |
| COMMENTS | tuple[CommentFact, ...] | PYTHON or JAVASCRIPT or PATCHES; JSON returns empty | all |

## Typed dependencies and invalidation

| Kind | Identity tuple | Signature material (closed projection) |
|---|---|---|
| `source` | path | authorized content digest, role, owner, availability, related span source identity projection |
| `ownership` | path | app identity/root, relative path, file kind, classified role, completeness |
| `app` | app | root, presence, kind, installed state in selected scope, metadata readiness |
| `catalogue` | facet | discovered apps/custom-app presence or relevant name universe and completeness; shared catalogue query with site scope |
| `site` | site or explicit scope tag | membership/order/provenance and readiness, not arbitrary config secrets |
| `doctype` | normalized name | lookup state, effective schema fingerprint and completeness |
| `controller` | DocType | effective replacement/mixin chain, class order, member signatures, binding completeness |
| `symbol` | dotted name | exact kind, signature kinds/default presence, decorators, whitelist, export/source/provenance, completeness |
| `module` | dotted prefix | presence, origin, export table/provenance, relevant digest and readiness |
| `bindings` | module | resolved imports and controller/event bindings with provenance |
| `hook` | hook name, key or explicit wildcard | effective ordered registrations and opaque/completeness state, exact source provenance |
| `hook-name` | hook/event family, key | registry/traced name state, version availability/deprecation/metadata provenance |
| `asset` | app, normalized relative path | exact indexed existence and completeness, authorized location if exposed |
| `patches` | app | ordered patch grammar, identities, exact source digest, file availability and completeness |
| `report` | app, indexed report identity | exact relevant ReportInfo/provenance, ambiguity/readiness; action-only when hook and report diagnostics requires |
| `registry` | namespace, exact API/hook key or explicit version facet | requested/resolved version, known/unknown and full declaration semantics (roles, forwarding, flags, replacement certification) |
| `policy` | app/root or trusted scope, source relative path | usable/unusable state, effective diagnostic configuration source semantics (not raw reason/order) |
| `completeness` | app or catalogue scope, capability family | enumeration/parse/readiness/errors summarized by stable codes; no raw secrets |
| `external` | authorized resolver identity | reproducible fingerprint only if verified; otherwise unstable, no persistence |

```python
@dataclass(frozen=True, slots=True)
class DependencyObservation:
    key: DependencyKey
    state: Literal['present','absent','unknown']
    signature: Digest | None
    reason: DependencyReason  # closed state-specific reason code
    stability: Literal['stable','volatile']
    observed_generation: int  # capture-local comparison, not persisted as durable identity
```

Capture positive, negative and unknown observations; exact key normalization follows actual lookup, not arbitrary normalization. Observe every attempted prefix or target, required completeness and applicability; stable absence only in complete relevant scope. Distinguish site-filtered from Bench-wide results. Merge equal observations; conflicting values mean stale/internal context issue. Currentness requires exact signatures and nonintersecting change journal including ABA, source lifecycle, epoch and policy scope.

On journal gap/overflow reject in-flight and reconcile affected eligible sources; do not imply unrelated workspace revalidation on every edit. Raw reason/order-only policy edit invalidates relevant plan without ordinary reanalysis where effective semantics unchanged. One neutral ChangeBatch feeds existing semantic and diagnostic consumers; preserve separate reverse ownership. Exact fingerprint projection and observation reason enum remain in capture and dependency contracts.

No whole-tree clones per request or eager native object retention.

```mermaid
sequenceDiagram
  participant W as Watcher or edit
  participant S as Source identity and authorization authorized capture
  participant I as Engine and index storage index/store
  participant V as LSP diagnostics adapter controller
  W->>V: Ordered event, dirty affected proof
  V->>S: Capture exact bytes or overlay
  S->>I: Compare revision and contribution
  I->>I: Old/new keys, negative universe, guarded transaction
  alt commit current
    I-->>V: Coherent snapshot delta
    V->>V: Requeue changed and exact affected consumers
  else conflict or overflow
    I-->>V: Explicit uncertainty
    V->>V: Bounded reconciliation cursor
  end
  V-->>W: Actual coverage/progress
```

## Persistence and maintenance

Reuse the authorized `files` and `meta` SQLite identity and normalized tables. Rebuild from source only for a positively identified obsolete cache when incompatible v7 has never shipped; reuse an exact qualified normalized v7; block unknown history, incompatible released v7, future or unrecognized schemas and unsafe ownership.

No old reader, parallel DB, ALTER compatibility or eager all-slot hydration. Engine and index storage owns guarded transactional index contribution and neutral slot writes, LSP diagnostics adapter sole accepted diagnostic write admission.

Diagnostic format 1 is closed, with exact row identity, content, context, version/policy/parser/registry/build and complete stable proof. cache retention shared-row identity and field dispositions supersede older retention wording only in named scope; no arbitrary row deletion or clearing user data. validation and cache contracts transactional diagnostics_size/write_seq and aggregate accounting on replace, clear/prune/delete/update; WAL and guarded row/context concurrency.

Process-local token cannot prove another process's filesystem; cross-process write sharing only after qualification or isolate/refuse writable mode. Codec-only change clears incompatible diagnostic slots, not unrelated index.

Only eligible accepted complete stable indexed disk result persists. Current partial retains proven findings/coverage and observations without write; current failed/rejected/not_applicable clears with status; stale/cancelled cannot replace current findings, clear or reverse edges. Candidate overlay includes affected-set proof, never mutates accepted rows. Actual worker/lease retained until exit. Approved cache management commands are in linked validation guide and cache retention; no additional cleanup command, broad deletion or automatic vacuum. 

```mermaid
flowchart TD
  O[Authorized eligible open or edit; metadata-ready allowed] --> J[Coalesced latest desired path]
  W[Watcher batches and changed keys] --> J
  S[Source index ready] --> C[One workspace cursor 64-source partition]
  C --> J
  J --> L{Pending below 512?}
  L -->|no| D[Mark affected dirty partition]
  D --> C
  L -->|yes| P[Existing validation and cache contracts priority and 8-dispatch fairness]
  Q[Non-diagnostic query queue Additional semantic query queue] --> A[Python composition root shared CPU admission Per-engine worker admission]
  P --> A
  A --> R[Four actual validation slots; reserve interactive]
  R --> F{Currentness gate}
  F -->|current complete| U[Publish with coverage and active proof]
  U --> H{LSP_diagnostics_adapter accepted eligible stable indexed disk?}
  H -->|yes| V[Guarded lazy persistence]
  H -->|no| N[No persistence]
  F -->|current partial| Y[Publish proven findings; retain observations; no write]
  F -->|current failed rejected not_applicable| K[Clear prior findings; typed status; no write]
  F -->|stale cancelled| X[Discard; no clear or edge replacement]
  R -->|cancel| T[Wait actual exit, release exact slot]
```

## Resource and qualification orientation

See the [shared resource limits](architecture.md#resource-contracts-and-qualification), [validation limits](diagnostics/validation.md#resource-limits-and-failure-behavior) and [performance tests](diagnostics/testing.md#target-ceilings--not-measurements). Four actual validation workers share an interactive reserve, 512 pending jobs and a 64-source workspace cursor. Sources are bounded to 2,000,000 bytes; lazy diagnostic slots to 1 MiB each and 512 MiB total; prepared Python to 64 entries/1M source characters and JS to eight entries. Active captures remain accounted until workers exit.

Static fallback scans use authorized 64-source partitions with explicit incomplete coverage, no arbitrary total source-count limit or whole-workspace AST retention. Require exact semantic and source-map parity, SQLite interleaving tests, same-stat edit/ABA tests and actual resource measurements before claiming a performance improvement.

## SQLite-backed semantic index and query lifecycle

The extension has one authoritative static SQLite index per authorized Bench/workspace. FrappeEngine/CacheStore owns writes and transactions; shared semantic services resolve typed lookup results. Rules, quick-action planners, LSP, MCP, CI and UI consume those services, not SQLite directly. There is no full resident `BenchSnapshot`, `SnapshotMap`, `file_index`, `file_payloads`, `python_tree`, `python_modules`, full schema/hook or symbol/search map, `_file_stats`, `_indexed_descendants`, closed-file reverse dependency collection, `_cachedApps` or all-app renderer DTO.

Equivalent renamed containers and transient full-workspace materializations are also excluded. Active editor buffers, request-local results, active native testing items, bounded parser caches and small control metadata are distinct from the static inventory. Required complete native results may be assembled request-locally; report incomplete coverage or block qualification rather than silently truncate required semantics.

No legacy map or parallel database.

```mermaid
flowchart TD
    S[Authorized source and watcher events] --> P[Per-source semantic extraction]
    P --> W[Guarded writer transaction]
    W --> DB[(Normalized SQLite)]
    DB --> R[Captured read transaction]
    B[Active buffer revisions] --> O[Private per-source overlays]
    O --> R
    R --> Q[Shared typed semantic lookups]
    Q --> V[Validation and quick actions]
    Q --> E[LSP and MCP]
    Q --> U[Bounded host and UI pages]
    V --> A[Accepted stable disk slot admission]
    A --> W
```

### Relational storage

Reuse the existing canonical `files.file_path` primary key and `meta` identity; normalize searchable fields into relational tables with explicit foreign-key or owner-transaction integrity, stable occurrence ordinals, exact provenance and binary identity ordering. Preserve required cache-retention fields and conditional consumer equivalence. The following logical tables specify required keys and indexes, not a second cache.

| Relation / primary key | Columns, constraints and required indexes | Owner / semantics |
|---|---|---|
| `meta(key)` | schema version, analysis/parser/registry/projection identity, store epoch (non-repeating), index seq, coverage generation, existing diagnostic aggregate and next-write sequence, reconciliation state. Exact typed value decoding. | C05; authoritative committed token, not stat hint. |
| `roots(root_id)` | canonical root identity, role, host/Bench scope, authorization provenance; unique canonical identity; no credentials. | C05/C04; revalidate actual captured/current authorization outside DB; row is not permission. |
| `apps(app_id)` | canonical app root, package/name, version evidence, discovered order, kind, readiness; unique root identity; index `(name,root_id)`, `(order,app_id)`. | Preserve ambiguity, original order and core/custom distinctions. |
| `scope_apps(scope_key,app_id)` | observed membership, order/provenance, complete/unknown; only qualified observed scope; index `(scope_key,rank,app_id)`. | Site membership independent of editor disabled-app policy. Do not persist per-site file/schema copies. Unknown order remains unknown. |
| `directories(dir_id)` | root, parent_id (self FK), canonical dir key and segment, unique `(root_id,canonical_key)`; index `(parent_id,segment,dir_id)`; root parent null. | Directory identity only, no per-ancestor descendant mirrors; remove empty non-root dirs by indexed NOT EXISTS. |
| `files(file_path)` | root_id, dir_id, app_id, kind, normalized root-relative binary path key, mtime_ns, byte_size, observed identity as available, content_digest, projection/parser/build identity, source readiness/error code, stable discovery ordinal, last_seen_scan token; existing `payload_json` is **only** a closed per-file compact non-query residual (CRC fields not in normalized rows, no raw file, no duplicated semantic index or full AST). Preserve `diagnostics_json`, `diagnostics_size`, `diagnostics_write_seq` exact P19 invariants. Index `(root_id,relative_key,file_path)`, `(dir_id,file_path)`, `(app_id,kind,file_path)`, `(kind,file_path)`, partial `(diagnostics_write_seq,file_path)` for nonempty slot. | Stat hints, exact digest, file info, counts; source identity still guarded. Retain one slot per file, no diagnostic-result table duplication. |
| `coverage(scope_key,capability,partition)` | exact state, reason/provenance, generation, readiness, completed scan token; index on affected app/kind. | Complete only after qualified census; incomplete/unavailable distinguish from empty; partial metadata readiness independent of Python/JS completeness. |
| `modules(module_id)` + `module_origins(module_id,file_path,ordinal)` | dotted name, parent module key, segment, kind(package/module), app; unique owner+name+kind; exact origin including synthetic package without `__init__`, source order. Index `(app_id,dotted_name)`, `(dotted_name,app_id)`, `(parent_module_id,segment,module_id)`, origin by path. | Resolve ambiguity and implicit ancestors; remove package only after no child/origin; no resident tree. |
| `symbols(file_path,ordinal)` | module key, exact dotted path, name, qualname, owner class, kind, line/span, typed parameters/default presence, bases, whitelist evidence, guest, docstring only if CRC retained, lexical/export provenance; indexes `(dotted_path,file_path,ordinal)`, `(module_id,owner_class,ordinal)`, `(module_id,kind,ordinal)`, `(name_fold,dotted_path,file_path,ordinal)`. | One canonical symbol; methods distinct from class; no nested duplicate summary/tree symbol. |
| `bindings(file_path,ordinal)` | module, lexical role, local name, resolved/opaque target, scope/provenance and span; index `(module_id,local_name,ordinal)`, `(target_kind,target_key,file_path)`; include attempted negative import/re-export lookup keys. | Resolve imports and relative exports using shared facts, not execution. |
| `endpoints(file_path,symbol_ordinal,endpoint_role)` | FK symbol, exact endpoint key/controller role, declared whitelist metadata and availability evidence; index `(endpoint_key,file_path,symbol_ordinal)`. | Only specialized eligibility/location data not already in symbol; join canonical signature and docs. Do not infer runtime permission. |
| `doctypes(file_path,ordinal)` | app/module, exact name, normalized lookup key, flags, json path/provenance and ordered metadata; index `(name_fold,app_id,file_path,ordinal)`, `(app_id,module_id,name_fold)`. | Preserve owner, duplicate candidate and base schema selection semantics; no duplicate full effective schema. |
| `fields(file_path,doctype_ordinal,field_ordinal)` | FK DocType, fieldname/type/label/options/flags/CRC properties and exact locators; index `(file_path,doctype_ordinal,fieldname)`, `(fieldtype,options_fold,file_path)`. Separate ordered `doctype_metadata` rows for links, actions, states, permission/source projections where required. | Preserve order, layout vs value roles, parent/child distinction; no invented ACL. |
| `customizations(file_path,ordinal)` | target DocType normalized+exact, record role, field/property identity, ordered typed projected values, provenance; index `(target_fold,record_role,file_path,ordinal)`. | Only approved Custom Field/Property Setter fields, exact original order/app precedence; full arbitrary fixtures not retained. |
| `reports(file_path,ordinal)` | qualified name/type/module/standard flag and exact locator, index `(app_id,name_fold,file_path)`, `(module_id,name_fold,file_path)`. | Source report metadata, not execution. |
| `assets(file_path,ordinal)` | app, relative asset path, role, exact source location, normalized search key; index `(app_id,relative_path,file_path)`, `(app_id,path_fold,file_path)`. | Preserve app-relative grammar and VCP/C25 exact package asset qualification. |
| `hooks(file_path,ordinal)` | exact hook/key/event/target role, ordered registration path, target kind, source locator, opacity/completeness and projected source facts; indexes `(hook_name,qualified_key,file_path,ordinal)`, `(target_kind,target_key,file_path)`, `(doctype_fold,hook_name,file_path)`. | No persisted whole merged-hook map; evaluate effective order over captured scope. |
| `hook_wrappers(file_path,ordinal)` and `hook_calls(file_path,ordinal)` | qualified definition or candidate callee, parameter/binding proof, direct/indirect role, exact position and targets; indexes `(callee,file_path,ordinal)`, `(hook_name,file_path,ordinal)`, `(doctype_fold,file_path,ordinal)` where applicable. | Index both definition and caller for newly available/removed wrappers, not Python maps by name/path. |
| `patch_entries(file_path,ordinal)` | phase/order, execution_key, module_identity, suffix/inline/comment classification, source range/coverage; indexes `(execution_key,file_path,ordinal)`, `(module_identity,file_path,ordinal)`. | P04/P11 ordered patch grammar, preserve duplicate occurrences and invalid structures without guessing. |
| `semantic_refs(file_path,ordinal)` | typed target partition/key, role, certainty, owner, exact span and optional unresolved expression classification; index `(target_kind,target_key,role,file_path,ordinal)` and source role. | Complete only for proven supported extraction roles; B27 guarded fallback for unindexed semantic contexts, not missing if unknown. |
| `relationships(file_path,ordinal)` | source schema/field or hook identity, target key, edge kind, provenance and certainty; indexes `(source_key,edge_kind,file_path)`, `(target_key,edge_kind,file_path)`. | Forward and reverse base relation candidates; effective relations recomputed for captured scope including customization/override; dynamic link no assumed live value. |
| `search_items(item_kind,item_key,field_role)` and `search_grams(gram,item_kind,item_key,field_role)` | item FK to exact canonical entity via typed source/ordinal identity; casefold text only for search, stable rank key; BINARY index `(item_kind,text_fold,item_key)`, gram PK leading gram (1–3 code points, Python casefold). Delete postings atomically with source. | Implements existing `TextIndex` / `NameIndex` semantics without resident postings; see C. Store one search-specific normalized string per required field, no full object. |
| `observers(observer_id)` and `observations(observer_id,ordinal)` | exact accepted stable disk diagnostic slot identity (no durable editor/volatile publication proof), dependent source, partition, policy/parser/context fingerprint, state/signature/reason/stability. FK to source where indexed; indexes `(source_path,scope_key)`, `(kind,partition,key_encoding,observer_id)` and `(partition,observer_id)`. | Persist only observations belonging to eligible stable disk slots; active/editor/live-only observations request/session-local and bounded by actual active ownership. Retain typed negative and unknown observations; no raw paths outside authorized scope. Slot replacement/clear atomically clears corresponding durable observer rows. |
| `scan_stage`, `scan_frontier`, `dirty_keys`, `dirty_partitions` (DB-owned transient work relations) | scan/epoch token, canonical identity, role, progress, base expected revision; source records ordered by PK; uniqueness deduplicates; no raw text; foreign keys and deletion by retired token. | Disk-backed reconciliation and bounded work cursors; not a second authoritative format. Crash discards incomplete staging; no active results from staging rows. Do not persist unsaved or prospective contents here. |

Only necessary non-indexed per-source fields remain in `payload_json`. Store search accelerators and dependency observations transactionally with canonical rows; use parameterized SQL, no extension loading or alternate DB library. Count DB, WAL, SHM, staging and temporary space against the storage budget. No unsaved source, live records, secrets or prospective contents in persisted index or temporary disk spool.

### Query and capture contract

Use explicit typed ports for file/module/symbol/DocType/report/asset lookups, source facts, hooks, customizations, incoming/outgoing edges, observed dependents, file iteration, children, search and count. Return present/absent/unknown with coverage, provenance and typed observations.

Use segment-boundary directory ranges, indexed keyset pagination with stable tie-breakers, SQL aggregates, Python casefold search keys and indexed 1–3 code-point grams with exact contains verification.

Preserve existing relevance, source order, site/app scope and completion limits (ordinary DocType 10, Single 20, fields 30, dotted paths 40). No mapping-like lazy facade or hidden concatenation of all pages. 

`IndexIdentity` captures host, authorized root, engine/store epochs, committed index sequence, coverage generation, scope/order and parser/registry/build/config/policy/authorization identities. `IndexCapture` is a nonserializable lease owned by the worker thread, not a snapshot of all files. Admit under the engine publication barrier; open one read transaction and immediately read `meta` to pin SQLite's snapshot; capture matching overlay references; release the lock before queries/I/O.

A writer compares generation in `BEGIN IMMEDIATE`, commits once and advances the proof-relevant index revision. Old readers observe the old committed rows; new readers observe the new rows. Recheck current authorization and relevant observations before publication. Close cursors, roll back read transactions and release connections on actual worker exit.

Nested reads reuse the lease; no reader-to-writer upgrade, cross-thread connection sharing, lock held across await, idle transaction in a continuation or force-release on cancellation.

Retain the existing worker and lease limits (four CPU workers, eight ordinary query leases per engine, four per external principal), interactive reserve, cooperative cancellation target 100 ms and native parse limit 2 s. Initial tuning targets: SQLite cache_size=-8192 KiB per connection, mmap_size=0, at most 64 source owners per fetch; these are not process-memory guarantees.

No additional cross-request semantic cache initially. Keep existing bounded prepared Python (64 / 1M characters) and JS (8) caches. Page tokens carry bounded scope, generation and keyset only; stale/expired tokens reject. Long workspace scans release transactions between generation-tagged pages; restart or prove an unaffected continuation if generation changes, with disk-backed deduplication.

Never claim coherence by mixing generations.

### Unsaved sources and incremental changes

Active editor text remains owned by the document registry. A captured overlay replaces **all** disk contributions for that source, including removed symbols, and can supply overlay-only module ancestors. Mask disk rows before applying result limits; fetch past masked matches until enough valid candidates or actual exhaustion. Merge only relevant active overlays and disk rows with exact order. Negative overlay observations are volatile.

Save reconciles exact bytes and removes the overlay only if the saved instance/version/digest is still current; close re-evaluates relevant observations. Prospective action overlays are private, never installed in the active registry or persisted; preserve existing 8-target/256-replacement/2 MiB and 64-source/8 MiB closure limits. Source contribution replacement/deletion atomically updates owned rows, postings, old/new observed keys and affected stable slots. Disk staging/frontier/dirty relations support bounded discovery, exact census, deletions and renames without a whole-workspace list.

Uncertain changes retain dirty partition proof and incomplete status until reconciled.

### WAL pressure and migration

Use one qualified writer, WAL/NORMAL and bounded busy handling. Checkpoint passively after bounded writes or at idle; truncate only during explicitly qualified idle maintenance. Measure physical DB/WAL/SHM/stage/temp bytes; inherited corpus ceilings are 2 GiB settled / 3 GiB peak per cache, 512 MiB diagnostic slots.

Proposed pressure threshold is 80% of peak: stop new long reads and cancel superseded/nonessential reads cooperatively; at peak or insufficient free space pause nonessential persistence before the next batch. Reserve measured worst-case batch growth and checkpoint headroom; journal_size_limit is not a hard cap.

Never unlink active WAL/SHM or close another process to pass a test. Cross-process same-cache operation requires actual lock, identity and currentness qualification; otherwise refuse concurrent writable mode, without a parallel fallback store.

If incompatible v7 was released, obtain explicit next-version authorization; if history is unknown, do not mutate. Rebuild only positively identified obsolete extension-owned caches from exact authorized source in guarded transactions; failed DDL rolls back; partial source rebuild remains incomplete. Reuse exact qualified normalized schema, not a rebuild merely for a codec change.

See [protocols](protocols.md#bounded-source-projections-and-private-routes), [validation](diagnostics/validation.md#retention-and-maintenance-lifecycle) and [verification](verification-and-release.md#sqlite-query-and-residency-qualification). These describe required behavior, not measured runtime results.

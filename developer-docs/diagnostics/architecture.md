# Diagnostics architecture

[Diagnostics reference](README.md) · [Configuration](configuration.md) · [Quick actions](quick-actions.md) · [Extension developer guide](../dev.md) · [API registry](../registry.md)

**In this guide**

- [Purpose and boundaries](#purpose-and-boundaries)
- [Component responsibilities](#component-responsibilities)
- [Diagnostic package structure](#diagnostic-package-structure)
- [Authorized source requests](#authorized-source-requests)
- [Source identity and coordinates](#source-identity-and-coordinates)
- [Workspace context](#workspace-context)
- [Shared parsing and semantic facts](#shared-parsing-and-semantic-facts)
- [Rules, evidence and coverage](#rules-evidence-and-coverage)
- [Dependencies and cache reuse](#dependencies-and-cache-reuse)
- [Concurrency and publication](#concurrency-and-publication)
- [LSP, MCP and host operations](#lsp-mcp-and-host-operations)
- [Design limitations](#design-limitations)
- [Lean semantic index](#lean-semantic-index)


## Purpose and boundaries

The extension provides static Frappe-aware analysis for developers using VS Code and MCP clients. Diagnostics reuse the same workspace metadata, parser services and framework-version registry as other editor features. A single headless validation service evaluates source and returns structured findings and coverage, independently of transport.

This is what allows two callers with the same authorized source and captured context to obtain the same semantic result, even though the LSP and MCP presentations differ.

The catalogue contains 89 canonical rules, 103 detection branches (5 mandatory `FR-SYS-001` branches and 98 ordinary branches) and 56 action providers. Their actual predicates, default settings, examples and correction guidance belong to the [individual diagnostic guides](README.md#rule-categories), not this architecture page.

The design has five essential boundaries:

- **Static analysis:** no import or execution of workspace application code, hooks, JavaScript or patches; no Bench command, live database query or source mutation during validation. The bounded static hook evaluator interprets supported source structures, not arbitrary code.
- **One semantic pipeline:** no legacy validator, parallel Semgrep runtime, duplicated detector or transport-specific analyzer. Upstream rule compatibility is represented by canonical rule branches and exact selectors.
- **Shared services:** one workspace index and shared framework metadata, source parsing, symbol resolution and dependency tracking; no diagnostic-only copy of the workspace.
- **Coherent capture:** actual source, scope, registry, policy and observations must agree. Unknown facts do not establish absence, and stale results cannot become current findings.
- **Separate mutations:** a finding does not authorize a change. The action planner prepares inert proposals; the trusted host alone can perform a verified, confirmed operation where its capability permits it.

## Component responsibilities

The existing TypeScript extension starts the Python language server and registers the embedded MCP host. The headless `frappe_engine` discovers benches and indexes schema and source metadata. The existing validator combines several diagnostic responsibilities; editor scheduling, diagnostic storage decisions and action dispatch are also interleaved with the LSP composition root. See the [developer guide](../dev.md) for the baseline's setup and layout.

```mermaid
flowchart LR
    VS[VS Code extension host] -->|stdio LSP| LSP[Python language server]
    AI[MCP client] -->|Embedded HTTP or standalone transport| MCP[MCP protocol router]
    LSP --> E[Existing Frappe engine]
    MCP --> E
    E --> I[Bench discovery and index]
    E --> A[Shared Python and JS analysis]
    E --> R[Framework API registry]
    I --> DB[Existing SQLite cache]
    I --> W[Authorized workspace and bench files]
```

The target retains the existing engine, transports and unrelated editor functionality. The redesigned diagnostic subsystem separates capture, rule execution, policy, actions and persistence instead of replacing the whole extension.

```mermaid
flowchart TD
    VS[TypeScript extension] --> LSP[lsp_server.py]
    LSP --> AD[frappe_lsp diagnostics and code actions]
    MCP[mcp_protocol.py] --> S[ValidationService]
    AD --> S
    AD --> FIX[FixPlanner]
    AD --> CACHE[Diagnostic cache contract]
    S --> CTX[AnalysisContext and facts]
    S --> RUN[RuleRunner and registry]
    S --> POL[Policy and suppression]
    RUN --> RULES[Concern-based rule detectors]
    RULES --> CTX
    FIX --> CTX
    FIX --> MODEL[Neutral diagnostic models and spans]
    CTX --> MODEL
    CTX --> SHARED[Shared Frappe engine services]
    CACHE --> TRACK[Shared dependency tracking]
    SHARED --> TRACK
    SHARED --> PATCH[Shared patch grammar]
    AD --> STORE[Existing engine storage API]
```

Arrows indicate consumer-to-dependency relationships, not necessarily direct imports. The registry provides immutable declarations to the runner; detectors do not import the registry that registers them. Neither facts nor shared engine services import the runner, planner or adapters. Existing completion, navigation, semantic tokens and other editor features continue to use the shared services directly. Plain explicit dependencies and typed interfaces suffice; there is no global service locator or dependency-injection framework requirement.

## Diagnostic package structure

The [whole-product architecture](../architecture.md) describes the host, engine and transport boundaries; [source index](../source-index.md) documents the shared parser, registry and SQLite services. Diagnostic code belongs under `python/frappe_engine/diagnostics/`:

- `service.py`: the sole headless `ValidationService.validate` entry; `models.py` and `spans.py`: immutable request/result, evidence, coverage and neutral coordinates.
- `context.py` and `facts/`: captured analysis and typed fact/lookup ports. Reuse shared parser, schema, hook, symbol, dependency and ordered patch services; adapt facts only when needed. Do not introduce a duplicate parser or a pass-through module just for directory symmetry.
- `registry.py`, `runner.py`, `rules/`: canonical declarations and independent deterministic detectors. `policy.py` and `suppression.py`: applicability, severity, comment-aware suppression and deduplication.
- `cache.py`: neutral cache identity, eligibility and codec, not a database owner. `fixes/`: provider eligibility, edit plans, prospective validation and proof, not effect execution.

`python/frappe_lsp/diagnostics.py` owns scheduling and current publication; `diagnostic_mapping.py` and `code_actions.py` project neutral results and action offers. `python/lsp_server.py` owns LSP composition and registration. `python/mcp_protocol.py`, `mcp_server.py` and `mcp_stdio.py` reuse the validation service with their own transport boundaries. `typescript/src/diagnostics/settings.ts` and `actions.ts` integrate trusted settings and guarded host execution. Paths describe the intended implementation, not verified installed files.

The framework API registry describes versioned API roles and availability; the rule registry describes detector identity and fact requirements. Shared source models never own diagnostic results. The former `validator.py` and the shared dependency module's former `diagnostic_cache.py` name have been retired without compatibility shims. Lower parsers and storage never import diagnostics, and detectors do not access storage, transport or UI directly.

## Authorized source requests

The service handles three distinct input forms. An editor document is a trusted internal adapter input; it is not a general-purpose permission to supply arbitrary replacement text for an existing file.

| Input | Source acquisition | Scope and persistence |
|---|---|---|
| `FileInput` | Authorize a canonical file and acquire the current registered live buffer before disk | Actual origin recorded from the same acquisition; only eligible disk results may persist |
| `DocumentInput` | Verify the exact authoritative editor instance, version and text | Live result; never a persistent disk record |
| `SnippetInput` | Explicit inline text and supported language (`python`, `javascript`, `json`, `patches`) | Optional independently authorized context path and verified DocType hint; no file override or persistence |

A file or context path requires explicit nonempty authorized roots, containment and denylist checks, canonical symlink handling and appropriate regular-file/access validation. A denied input is not parsed. A supported unindexed file can have structural coverage but cannot invent ownership or a persistable identity.

No language is inferred from arbitrary snippet contents; generic text and unrelated JSON do not acquire Frappe-specific roles by their contents alone. Read and decode errors are distinct from syntax errors. Strict diagnostic UTF-8 preserves exact text and rejects malformed bytes or unencodable surrogate text. The source limit is 2,000,000 encoded bytes, inclusive, for disk, buffers and snippets; no truncation is used to claim complete coverage.

```mermaid
flowchart TD
    A[Validation request] --> B{Input mode}
    B -->|File| C[Authorize canonical path]
    C --> D{Registered live buffer?}
    D -->|Yes| E[Capture buffer identity and text]
    D -->|No| F[Guarded disk acquisition]
    B -->|Document| G[Verify authoritative editor instance and text]
    B -->|Snippet| H[Explicit language and authorized optional context]
    E --> J[Exact source identity]
    F --> J
    G --> J
    H --> J
    J --> K[Prepare pinned context]
    K --> L[Single headless validation pipeline]
    C -->|Denied| M[Rejected protected outcome]
```

Authorization is checked again before publication, related-location exposure and action application. Source acquisition does not imply permission to write the file. No protected paths, source text or raw exception messages appear in public error results. Standalone MCP has no VS Code live buffer access.

## Source identity and coordinates

Equal text is not equal lifecycle identity. A saved file, an open document and an inline sample may have identical text yet different validity, edit authority and cache eligibility.

| Revision | Meaning |
|---|---|
| `DiskRevision` | Canonical path, verified file identity where available, mtime/size, exact byte and text digests, encoding and newline kind |
| `BufferRevision` | Document instance, actual editor version if supplied, change generation and exact text digest |
| `SnippetRevision` | Request identity and exact text digest |
| `CandidateRevision` | Trusted request-local speculative overlay; cannot publish or persist |

The shared `SourceRevision` tagged union lives in neutral engine models. The diagnostic capture adds role, origin, path, epoch and generation. A separate `RawRevision` represents edit-precondition identity, including host configuration or proven absence where applicable. A parser's private objects are not revision tokens. Source and structured digest formats are domain-separated and canonical; text is never Unicode-normalized or newline-normalized to manufacture equality.

All diagnostic spans are absolute Unicode code-point offsets and half-open. `SourceMap` maps native parser offsets to these canonical ranges, then maps to the requested presentation encoding. LSP diagnostic publication uses UTF-16; MCP reports code-point coordinates. The map supports explicit UTF-8, UTF-16 and UTF-32 conversions; this does not authorize negotiating a different LSP encoding. For the source `a😀b`, the emoji occupies code-point span `[1,2)`:

| Boundary | Start | After `a` | After `😀` | EOF |
|---|---:|---:|---:|---:|
| Code points | 0 | 1 | 2 | 3 |
| UTF-8 bytes | 0 | 1 | 5 | 6 |
| UTF-16 units | 0 | 1 | 3 | 4 |

```mermaid
flowchart LR
    P[Parser-native positions] --> M[Exact SourceMap]
    M --> S[Root code-point span]
    S --> L[UTF-16 LSP range]
    S --> C[Code-point MCP range]
    E[Decoded embedded JS positions] --> H[Reversible decoded to raw host map]
    H --> M
```

Reject invalid or split-character boundaries rather than clamp them. CRLF has no actionable endpoint between its two characters; lone CR, LF and trailing newlines retain their exact identity. Embedded script locations are first mapped to actual root JSON boundaries; synthetic wrapper positions are never edit ranges. A related location carries its own verified source identity and map.

Confirmed mandatory syntax may have equal subject, primary and suppression spans at a proven insertion boundary, including interior or EOF; ordinary interior zero-width findings are not thereby authorized. See [system diagnostics](rules/system.md#fr-sys-001).

## Workspace context

A request pins more than a snapshot pointer. Registry identity, selected scope, root authorization, source and policy must describe the same coherent view. The capture retains the full visible bench catalogue separately from the site-scoped view. An indexed app is not necessarily installed on the selected site. Neither absence from a partial index nor unknown membership is proof of a missing DocType or endpoint.

```mermaid
flowchart TD
    LOCK[Short engine capture lock] --> C[Immutable captured references]
    C --> SRC[Source revision and authorization]
    C --> REG[API registry and framework version]
    C --> SCOPE[Bench catalogue and selected site view]
    C --> POLICY[Effective policy identity]
    C --> IDX[Indexed contributions and sequence]
    SRC --> CTX[Request-local AnalysisContext]
    REG --> CTX
    SCOPE --> CTX
    POLICY --> CTX
    IDX --> CTX
    CTX --> LOOK[Prepared lookup ports]
    LOOK --> SCH[Effective schema]
    LOOK --> SYM[Symbols and bindings]
    LOOK --> HOOK[Hook chains and provenance]
    LOOK --> OTHER[Assets, reports and patch registration]
```

The engine lock protects coherent reference capture and short acceptance operations, not parsing or long I/O. Reuse prepared `editor_schemas`, merged hooks and indexed summaries; only unresolved work uses request-local merger/resolver state. Additional target reads must be independently authorized and match the captured contribution. Lookups are scoped and record positive, proven negative and unknown outcomes.

Relevant schema signatures include effective field properties, controller/mixin facts and completeness; linked and child schemas are independent observed dependencies. Ordered hook registrations preserve precedence only where proven. Installed membership and relative order are separate evidence: a conflict may be established without a known winner, as described in [hook diagnostics](rules/hooks.md#fr-hk-008). The exact lookup-port representation of this distinction remains a recorded design question, not an excuse to infer an order.

Database-only customizations are outside the static metadata view. Site provenance, app visibility, selected version and completeness remain explicit. Changing site or trust does not mutate an already captured view; it changes whether that view can still be used as current.

## Shared parsing and semantic facts

Facts describe what is known, not whether it violates a coding standard. A detector consumes prepared facts instead of parsing a file again. General editor-relevant structural facts belong to shared analyzers. Diagnostic fact providers add only necessary normalized and request-local projections.

| Source | Selected target and reusable service | Important constraint |
|---|---|---|
| Python | Existing Parso 0.8.7 `PythonSource` CST and binding service; extend shared `parso_analyzer` | Explicit grammar; separate static syntax confirmation from CST coverage, no silent substitution |
| JavaScript / JSX | Tree-sitter JavaScript Python bindings in shared `js_analyzer` | One shared structural analyzer for editor and diagnostics; native packaging, ABI, grammar and consumer cutover still require verification |
| JSON | Strict positional structural parser | Keep ordered duplicate members and raw/decoded spans; duplicate keys alone are not syntax errors; no comments/trailing commas |
| Eligible embedded JS | Same JS parser, separate decoded source units | Expression and program roles differ; every usable root span needs a reversible host map |
| App-root `patches.txt` | Shared ordered line grammar in `patches.py` | Preserve phase, registration identity, occurrence, comments and spans; do not collapse to a set |
| Verified `hooks.py` | Shared Python CST and bounded static hook evaluator | Preserve registration path, role, exact target and opaque provenance; no execution |

The parser selection is a design decision, not evidence of compatibility on every supported host. Relevant parser references retained from the design are [Parso 0.8.7](https://pypi.org/project/parso/0.8.7/), [Tree-sitter Python bindings](https://tree-sitter.github.io/py-tree-sitter/) and [Tree-sitter JavaScript package](https://pypi.org/project/tree-sitter-javascript/). A parser's recovered tree is not a second parser or semantic fallback. Valid source unsupported by the configured grammar yields a capability limitation, not a fabricated syntax finding.

A reliable subtree in a recovered file may yield a proven finding, but not executable edits without clean revalidation.

```mermaid
flowchart TD
    SOURCE[Exact source] --> MAP[SOURCE_MAP]
    MAP --> PY[PYTHON]
    MAP --> JS[JAVASCRIPT]
    MAP --> JSON[JSON]
    MAP --> PATCH[PATCHES]
    JSON --> EMB[EMBEDDED_JS]
    JSG[Shared JS grammar] --> JS
    JSG --> EMB
    REG[Captured registry] --> PY
    REG --> JS
    REG --> EMB
    PY --> HK[HOOKS]
    HKE[Shared hook evaluator and lookups] --> HK
    PY --> TR[TRANSLATIONS]
    JS --> TR
    EMB --> TR
    PY --> CO[COMMENTS]
    JS --> CO
    PATCH --> CO
```

The diagram flows from prerequisites to facts. Translation and comment providers use the relevant language-specific inputs, not every possible input at once. Strict JSON has an empty host-comment result. The closed capabilities are `SOURCE_MAP`, `PYTHON`, `JAVASCRIPT`, `JSON`, `EMBEDDED_JS`, `PATCHES`, `HOOKS`, `TRANSLATIONS` and `COMMENTS`.

For each request, `facts.get` prepares an applicable capability once, including partial or unavailable results, checks cancellation and rejects cycles. Freeze facts before exposing them; replay any memoized lookup observations into the current capture. Lexical resolution distinguishes resolved identity, unbound name, shadowed name and unknown dynamic/ambiguous value. A spelling alone does not establish a framework API. A known missing target requires complete authoritative metadata.

Ordered calls, decorators, parameter kinds, binding provenance, mutation/assignment facts and translator facts are shared structural inputs; detection and source-specific policy belong to the relevant rules.

```mermaid
flowchart TD
    J[Strict JSON structural facts] --> R{Verified eligible field role?}
    R -->|No| N[No embedded JS capability]
    R -->|Dependency expression with eval prefix| E[Decoded expression unit]
    R -->|Verified Client Script script| P[Decoded program unit]
    E --> S[Shared JS parser]
    P --> S
    S --> M{Exact reversible mapping?}
    M -->|Yes| F[Mapped structural facts]
    M -->|No| U[Uncertain region and partial coverage]
```

Eligible JSON source includes the supported field dependency expressions and corresponding Property Setter values, and verified Client Script `script` records. `fetch_from` is a structured field reference, not JavaScript. Arbitrary JSON strings, Server Script Python and Jinja are not treated as embedded JS. Comments inside a decoded JS unit cannot be used as host JSON suppression comments.

The language's native grammar boundaries and exact host escape mapping determine which source locations can support findings and edits.

## Rules, evidence and coverage

The service selects applicable canonical rules under the current policy and invokes the runner. Each canonical rule is dispatched once per applicable input; its declared branches account for different source roles or predicates. Rules do not emit severity overrides, execute actions, or bypass policy. Branches are not separately configurable diagnostic IDs. Native and upstream structural evidence can support the same canonical occurrence.

```mermaid
flowchart TD
    A[Authorized capture] --> C[Prepared context and facts]
    C --> S[Policy selects applicable rules]
    S --> R[Runner evaluates each selected canonical rule]
    R --> V[Validate exact branch evidence]
    V --> G[Group by canonical occurrence]
    G --> P[Filter branch evidence by suppression and precedence]
    P --> F[Deterministic final findings and severity]
    V --> I[Isolated invalid output or incomplete branch issue]
    I --> Q[Coverage and status]
    F --> Q
    Q --> X[Neutral ValidationResult]
```

An evidence record identifies the branch, subject kind, exact subject/primary/suppression spans, stable discriminator, proof origin, closed typed fields and authorized related locations. Each branch's exhaustive field allowlist and correlations are authoritative; generic subject minima cannot add optional fields to a closed branch. Unknown optional values are omitted, not represented as false or null.

Findings contain surviving evidence and a deterministic formatted message, not AST nodes, mutable services, action descriptors or raw exception content. Recovered proven evidence differs from confirmed syntax and complete structural evidence. A branch failure does not erase other independently valid findings.

The occurrence key uses canonical rule ID and exact source subject identity with an approved discriminator for independent violations. The policy filters individual supports before finalizing a group. A native support may survive suppression of an upstream selector at the same occurrence. This produces at most one canonical finding for that key, not one per provenance. See [configuration and suppression](configuration.md) for the actual policy, and the [rule reference](README.md#rule-categories) for branch-specific examples.

### Fact status versus validation status

| Fact status | Meaning |
|---|---|
| `complete` | Proven facts for applicable scope; may be empty |
| `partial` | Usable proven facts with uncertain spans or unavailable portions |
| `unavailable` | Required capability unavailable, no value |
| `not_applicable` | Capability not required for the input |

| Validation status | Meaning |
|---|---|
| `complete` | Required applicable coverage established; can contain diagnostic errors |
| `partial` | Some relevant coverage incomplete; independent proven findings may remain |
| `not_applicable` | Unsupported or out-of-scope request, not a clean result |
| `rejected` | Invalid or unauthorized input |
| `failed` | Unrecoverable read or analysis failure |
| `cancelled`, `stale` | No publishable findings for this request |

Coverage records branch-level evaluation and unresolved conditions. Service issues are sanitized machine-readable outcomes, not configurable detector codes. For uncertain ordinary suppression, withhold affected evidence and record `suppression_unavailable`; retain independently valid supports. Mandatory confirmed syntax is review-only and bypasses ordinary disabling and suppression. An invalid or unavailable policy must not masquerade as a clean result. The retained wording boundary for invalid desired host configuration versus last accepted snapshot is explained in [configuration](configuration.md).

## Dependencies and cache reuse

A lookup records the actual result together with its typed dependency key, partition, state, reason, signature, stability and capture generation. Shared `dependency_tracking.py` owns these contracts and request-local capture.

No rule computes an after-the-fact signature from a different snapshot. Positive lookups and proven misses must both be observed; completeness dependencies are needed wherever an uncertain contributor can change the answer. Unknown is a separate state and cannot become a cacheable proven miss. Nested contexts are isolated and restored even on failure or cancellation. The existing editor refresh mechanism remains separate from diagnostic publication state.

```mermaid
flowchart LR
    L[Pinned lookup] --> V[Return value and observation together]
    V --> F[Prepared facts and rules]
    V --> O[Request dependency observations]
    F --> R[Neutral result]
    O --> R
    C[Accepted index or policy change] --> K[Changed keys and partitions]
    K --> E[Controller reverse observations]
    E --> G[Recheck currentness]
    G -->|Affected| N[Coalesce current validation]
    G -->|Proven unaffected| P[Retain current result]
```

The cache contract is an optimization of the same pipeline, not a second engine. The existing SQLite WAL store and one indexed-file diagnostic slot are retained. Complete authorized disk results are the only persistable results; live, inline, candidate, partial, volatile, denied or stale results do not qualify. Reads recheck exact source/build/parser/registry/policy/scope and all required observations, including proven misses.

A cache hit replays observations, and a storage error permits fresh validation without using an obsolete record. The accepted index epoch/revision, guarded conditional writes and transactional accounting prevent obsolete results from being accepted as current. Cross-process SQLite serialization is not a filesystem snapshot or a guarantee of unseen external modifications.

For proposed edits, the planner uses a trusted immutable candidate overlay with the same validation service. The candidate neither mutates the accepted index nor publishes or persists. Contributions and affected consumers must be proven; a changed contribution requires the complete bounded census described by the approved validation contract (64 sources / 8 MiB).

If proof is unavailable, the executable proposal is withheld. Detailed cache identity, change sequencing, resource accounting and prospective proof are validation/persistence concerns; the [quick-action guide](quick-actions.md) explains their user-visible effect.

No extra index, storage database or hidden source rewrite is introduced by this architecture.

## Concurrency and publication

The controller owns pending jobs, source generations, current accepted records and reverse observations on the LSP event loop. Workers use immutable capture and cooperative cancellation. Cancelling the awaiting task does not prove a running parser or worker stopped: retain its slot until it exits. Open documents take priority over disk work; the bounded workspace cursor does not materialize one task per file.

Coalesce newer desired generations and do not retry in a busy loop. Cache writes are separately bounded and only queued after acceptance.

```mermaid
sequenceDiagram
    participant Host as Editor host
    participant Ctrl as Diagnostics controller
    participant Eng as Shared engine
    participant Work as Validation worker
    Host->>Eng: Register authoritative buffer
    Eng-->>Ctrl: Ready source and change batch
    Ctrl->>Work: Capture and validate generation A
    Host->>Eng: New document version
    Eng-->>Ctrl: Supersede A and schedule B
    Ctrl->>Work: Cooperative cancellation for A
    Work-->>Ctrl: Late result A
    Note over Ctrl: Reject obsolete capture and keep current records
    Ctrl->>Work: Validate latest eligible generation B
    Work-->>Ctrl: Result B and observations
    Ctrl->>Eng: Check actual current source, scope and dependencies
    Eng-->>Ctrl: Currentness evidence
    Ctrl-->>Host: Publish only if current and authorized
```

At final acceptance, verify actual live engine/controller epoch, source lifecycle and generation, authorization, source identity, selected scope, effective policy, parser/registry and required dependencies against the accepted change journal. Unrelated changes can preserve a result when nonintersection and current signature equality are proven; a relevant A-to-B-to-A change invalidates old captures even when final text is identical. A sequence gap or uncertain partition requires bounded reconciliation rather than guessing freshness.

No await between final acceptance and publication bookkeeping. A disk result cannot replace a current live buffer result. Stale or cancelled work never publishes or replaces current dependency edges. Current rejected/failed/nonapplicable outcomes clear obsolete markers and report actual status, not successful clean analysis. Closing, deleting, site/trust changes and shutdown retire appropriate references. Workspace scans and current editor jobs share this same pipeline.

## LSP, MCP and host operations

```mermaid
flowchart TD
    S[Neutral validation result] --> L[LSP mapping]
    S --> M[MCP response mapping]
    L --> P[Versioned Problems publication and status]
    M --> J[Structured evidence, coverage and status]
    P --> A[Current finding reference]
    A --> F[FixPlanner and current proof]
    F --> V[Preview and explicit choice or confirmation]
    V --> G[Recheck and guarded dispatch]
    G --> H[Verified host operation]
    H --> R[Receipt and reconciliation]
    R --> S2[Current validation]
```

LSP uses UTF-16 diagnostic ranges, canonical FR-* codes, the `frappe-vscode` source and negotiated related information. Data carries current session/publication/finding references when supported; it is not authoritative evidence or a trusted edit token. Current authoritative findings remain on the server, and stale references are rejected. The stable Markdown-native rule anchors in the [diagnostics reference](README.md#rule-links) are intended documentation destinations.

The finalized LSP and MCP integration contracts mapping omits `codeDescription` and tags unless separately approved; publishing the documentation does not itself authorize or implement that wire change.

MCP retains the `validate_frappe_file` tool and the same headless semantic pipeline, with exclusive file or explicit inline-code input. The caller cannot override trusted settings, editor buffers, selected site/version or authorization. Embedded MCP observes the accepted editor context; standalone uses its own trusted startup scope and has only disk/inline origins. Its structured JSON result reports code-point positions, source/context identity, findings, evidence, issues, coverage and honest transport truncation status.

MCP validation is read-only: no edit planner, workspace validation command, policy mutation, source write or diagnostic persistence write through that call. Existing unrelated MCP tools retain their separate behavior.

The settings and watcher protocol uses acknowledged full trusted editor configuration snapshots and sequenced change batches. A missing watcher sequence requires explicit reconciliation at the expected sequence; acknowledgment is not proof that every file has been validated. Watchers deliver hints and the index verifies actual authorized source state. An editor's current saved policy is established through actual save/index reconciliation, not by a preview or an unsaved repository policy buffer. See [configuration](configuration.md).

The planner returns inert proposals supported by current surviving evidence and independently verified transformation proof. A reference or digest alone does not prove the host can atomically apply an edit.

Only verified capabilities permit the corresponding guarded operation, and confirmations and dispatch lifetimes are distinct from planning. Manual Fix All is the explicit document-only command, not an on-save source action; only the three certified variants are eligible. The independent patch scaffold is a distinct purpose, not a diagnostic action: its guarded resource operations and receipt must not widen diagnostic file-creation authority. Its `action_ids` field is absent, not empty or null.

Unknown application or cleanup outcomes are not a proven rollback. The detailed 55-provider contracts and related user guidance are in [quick actions](quick-actions.md).

## Design limitations

- [Diagnostics reference](README.md) is the catalogue of all permanent guides and canonical IDs.
- [Configuration](configuration.md) owns policy, enablement, severity, applicability controls and suppression syntax; defaults and rule-specific examples live in the category guides.
- [Quick actions](quick-actions.md) owns user-facing action behavior and safety restrictions.
- [Developer guide](../dev.md), [registry reference](../registry.md) and [publishing guide](../publish.md) retain the development environment and registry metadata.

The design does not itself certify runtime support. Version-specific dispatch and conflict order, guarded edit capabilities, parser ABI, source-map and selector parity, watcher races, coverage, resource limits and installed-extension behavior must be verified. See [testing](testing.md) for verification requirements and [configuration](configuration.md) for policy semantics.

For validation lifecycle, persistent cache identity, invalidation, scheduling, prospective proof, resource limits and the LSP/MCP contracts, see [Validation, caching and lifecycle](validation.md).

## Lean semantic index

Normalized SQLite rows and indexed forward/reverse observations are the source of scoped semantic lookups. There is no reusable full-workspace index or cross-reference map. Preserve exact source/role/projection identity, proven and unknown coverage, ordered registration data and required public semantic values. Shared prepared source is bounded and request-local when oversized. Active buffer overlays and read leases are pinned only by actual work.

Changed sources are analyzed even when exported metadata is unchanged; consumers revalidate when relevant observed values (including proven negative lookups) change or a dirty partition requires reconciliation. Workspace validation enumerates authorized files in bounded keyset pages. One diagnostic slot per file is read lazily, with exact currentness checks and existing 1 MiB/512 MiB budgets.

No second store, resident fallback or eager result hydration.

```mermaid
flowchart TD
  E[Authorized source] --> I[(Normalized SQLite contributions)]
  I --> G[Indexed observation queries]
  G --> Q[Changed and affected sources]
  B[Active buffers] --> Q
  Q --> A[Shared bounded prepared analysis]
  A --> V[Current neutral findings and proof]
  A --> R[Release unpinned source and trees]
  V -. eligible disk only .-> S[Existing bounded SQLite slots]
  S -->|Lazy verified read| V
```

See [source-index contracts](../source-index.md#sqlite-backed-semantic-index-and-query-lifecycle) for normalized relations, captures and lifecycle.

No raw `hooks.py` or `patches.txt` in the target index: use ordered registrations and exact provenance, read current authorized source for guarded navigation/scaffolds. Fixture/Custom Field/Property Setter projection and symbol deduplication require consumer equivalence; missing/null, ordering, scope and unknown state remain distinct. MCP public symbol RHS/literal values are reconstructed from exact authorized revision when needed. Retain full ordered permissions/links and all used schema metadata.

Unknown dynamic containers and additional consumer fields must be retained until proof supports safe projection. No silent data loss or false complete coverage. See validation guide for maintenance contracts.

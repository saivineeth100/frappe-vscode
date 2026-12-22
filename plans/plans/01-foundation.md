# Plan 01 — Environment, source models and foundations

Establish the pinned execution environment, exact source identities, coordinate mapping, neutral diagnostic models and dependency capture. The SQLite-backed index is cut over in Plan 03; this plan establishes its neutral interfaces only. Shared component boundaries and numeric limits are in [Shared engineering contracts](../contracts/shared-engineering.md). 

<!-- task WP-00 -->

## 01 — WP-00: Local development setup and native parser compatibility

### Local setup

Use the current checkout and inspect existing code, dependencies and test commands. Reuse existing implementations. Install missing declared development dependencies when necessary in the available local environment; do not require a separate Docker handoff. Verify the Python and Node versions, SQLite runtime and native parser import/grammar compatibility relevant to the task. Pure source-coordinate work can proceed independently of later live-framework or installed-host tests.

For the storage migration, determine the actual extension-owned database schema and released schema history. The reference checkout uses schema 6, which does not establish whether v7 has shipped. Unknown or incompatible released schema identities must not trigger an automatic rebuild. Leave unrelated data untouched. Plan 03 contains the exact migration contract.

For framework and native release support, verify actual version/dispatch behavior and platform/ABI combinations at the relevant implementation stage. Moving branch and image tags do not prove exact release compatibility. Keep missing qualification evidence explicit without delaying unrelated code changes.

### Local compatibility check

Use the repository's current interpreter and Node version, declared dependencies and existing scripts. Check Python/SQLite imports, exact supported parser pair on the actual development interpreter, and basic source encoding. Do not collect tests for modules that do not exist yet. Full host/transport, Semgrep differential and framework runtime checks belong to Plan 06 after their implementation. An unavailable release-platform cell does not prevent local implementation on a supported cell. No automatic schema migration during setup.

### Permitted file changes

No repository writes in this checkpoint.


### Acceptance tests

Execute tests assigned to `WP-00` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task WP-01 -->

## 02 — WP-01: Common source, dependency and model contracts

Prerequisite: WP-00. Components: C04 C05 C06 C29.  Resource budgets: B03 B25 B28.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/diagnostics/test_spans.py` | 8 |


### SIDX-01 — immutable capture and source contract

Define `IndexIdentity` (committed store/engine epochs, index/coverage sequence, exact authorized scope, policy/registry/parser identities, active overlay generation) and explicit lease-owned lookup port in existing model/index owners. A capture is not a collection or mapping. No full workspace source objects in `AnalysisView`, action token or DTO. Keep per-source revision, exact span, typed present/absent/unknown observations and existing authorization unchanged. Pure identity/port and neutral model tests only; no schema cutover or production consumer rewrite yet. WP-04-A contains exact relational/capture design. Existing COW tests later assert coherent read generation rather than object sharing. WP-01 path admission amended only by exact SIDX scope rows; no new module owner.

### SIDX-01 — narrow path ceiling overlay

These exact additional or revised path responsibilities supersede only incompatible inherited storage dispositions. Existing 859 allocations remain traceable. Actual source-task admission remains explicit; no unrelated edits or new feature activation. Full exact scoped responsibility is in the included `tracking/sqlite-index-scope.csv`.

| Path | Owner | Scope |
|---|---|---|
| `python/frappe_engine/models.py` | C04 | Define immutable IndexIdentity, per-source fact identity and capture contracts; retain existing reference implementation until atomic WP-04-A, no new workspace resident structures. |
| `python/frappe_engine/index.py` | C05 | Define explicit typed lease/port contract only; no dual production data path. |

Introduce precise leaf contracts before changing parser or service behavior. WP-01.01 creates the strict half-open scalar SourceSpan/SourceMap: exact UTF-8/16/32 boundary mapping, CRLF preservation, reject clamping, unpaired surrogate and invalid interior endpoints. Six primitive tests establish exact outputs. WP-01.02 atomically moves dependency capture from diagnostic_cache.py to dependency_tracking.py, changing only the exact approved consumers; preserve ContextVar isolation and current signatures; no alias. WP-01.03 introduces neutral immutable source revision and diagnostic models while retaining live legacy consumers until WP-06. WP-01.04 factors authorized bounded byte acquisition without changing tolerant legacy text reads. The CRC addition establishes immutable contribution/view sharing through models.py and index.py under its own admission; no conditional field deletion. The bounded implementation walkthrough below defines exact subtask ceilings: the checkpoint envelope also includes later cleanup that cannot occur early. An example `a😀b\r\nç` maps b at scalar [2,3), UTF-8 [5,6), UTF-16 (0,3)–(0,4); reject CRLF interior and emoji split positions.

### Regression suites (run after all referenced implementations exist)

```bash
python -m pytest python/tests/diagnostics/test_spans.py
```


### Implementation requirements

Documentation is verified at WP-07.

**Completion criteria:** Immutable capture/dependency identity and neutral span/result leaf; no reverse import or new durable store; define capture/port contracts only; existing reference implementation remains unchanged until single WP-04-A cutover (no parallel production reader).

### Exact admitted WP-01 subtask boundaries

#### Bounded task sequence for the assigned coding agent

Implement these subtasks in order. Their path limits, field declarations and acceptance criteria are binding.

| Task | Scope | Exact permitted paths for this task |
|---|---|---|
| WP-01.01 | Canonical source spans and coordinate conversion | `python/frappe_engine/diagnostics/__init__.py`, `python/frappe_engine/diagnostics/spans.py`, `python/tests/diagnostics/test_spans.py` |
| WP-01.02 | Shared dependency module relocation and import cutover | `python/frappe_engine/diagnostic_cache.py`, `python/frappe_engine/dependency_tracking.py`, `python/frappe_engine/bench_graph.py`, `python/frappe_engine/dep_inspector.py`, `python/frappe_engine/schema_merger.py`, `python/frappe_engine/validator.py`, `python/lsp_server.py` |
| WP-01.03 | Neutral source and diagnostic model contracts | `python/frappe_engine/models.py`, `python/frappe_engine/diagnostics/models.py` |
| WP-01.04 | Guarded source-byte acquisition primitive | `python/frappe_engine/security.py` |

The full package budget above is a ceiling, not permission for each task to touch every path. Keep `diagnostics/context.py` creation at WP-03 (WP-01 only defines the model interface); keep old `DiagnosticItem`, root exports and validator until WP-06 atomic migration. No eager imports from the package marker. A later change to an existing path not authorized by that package requires a narrow recorded scope decision, not a hidden extra edit.

##### WP-01.01 — Source spans and coordinate conversion

**Read first:** P04-A §2 and acceptance §7, P05 §4.1, P20-A coordinate mapping, P21-G named span tests. Inspect existing `semantic_tokens.py` coordinate conversion and Python parser position conventions. Retain existing unrelated editor conversions; do not reuse clamping as diagnostic proof.

**Implementation instructions:** Build the immutable half-open absolute Unicode code-point span contract and the exact `SourceMap` interface in P04-A. Retain source text as captured (no normalization). Index line starts and content ends for LF, CRLF and lone CR; keep Python-native coordinates separate where required. Support exact UTF-8 byte-boundary conversion and negotiated UTF-8/16/32 wire position conversion. Reject negative, out-of-range, split-code-point, split-surrogate and split-CRLF endpoints; do not clamp. Empty documents, EOF and proven zero-width insertion boundaries are legal under the applicable contract. Reject malformed surrogate text instead of replacement encoding. Use bounded/precomputed boundary indexes, not repeated whole-source scanning. Leave AST/native-parser mapping and LSP publication integration with their owning packages.

**Named repository tests:** `test_astral_crlf_utf8_utf16_roundtrip`, `test_empty_eof_and_trailing_newline`, `test_multiline_span_preserves_raw_text`, `test_combining_mark_tab_and_lone_cr`, `test_invalid_span_never_clamped`, `test_unpaired_surrogate_rejected`. Cover raw slices, valid boundary round trips, rejected internal encoded offsets, final empty line and no clamping. Use actual parser-native evidence where required; otherwise leave that acceptance pending rather than inventing conventions.

**local test environment:**

```bash
PYTHONPATH="$PWD/python${PYTHONPATH:+:$PYTHONPATH}" python -m pytest -q python/tests/diagnostics/test_spans.py
```

**Exit:** exact three-path ceiling, six named cases authored, diff checked, runtime result supplied by owner or pending. No new validator, model migration or transport work.

##### WP-01.02 — Shared dependency ownership

**Read first:** P02 ownership/consumer ledgers, P03-A §2.2, P19-A §§3–4, P19-D dependency acceptance. Original source `diagnostic_cache.py` contains `depend_on`, `collect_inputs`, `input_signature` with a ContextVar, not a result cache. Its five direct importers in the reference archive are `bench_graph.py`, `dep_inspector.py`, `schema_merger.py`, `validator.py`, `lsp_server.py`. Reinspect all references and dynamic use in the authorized checkout. The existing signatures cover doctype, symbols, bindings, file, patches, hooks and hook_names; do not collapse missing and empty values during relocation.

**Implementation instructions:** First perform the behavior-preserving move to the root shared `dependency_tracking.py`; migrate all direct imports in the same change and remove the old module. Retain capture isolation and reset-on-exception, existing lookup normalization and existing editor dependency refresh. No forwarding aliases. Do not implement SQLite, a diagnostics-result cache, a second collector, or a separate resolver. The final P19-A typed observation/partition/reason/generation semantics require actual pinned lookup results; do not claim them satisfied by the move or fabricate positive/negative evidence from legacy signatures. The eventual typed cutover must migrate all consumers coherently. The present WP-02/WP-04 budgets do not list `dependency_tracking.py`; if a later typed cutover requires that path, record the narrow authorization needed before editing it, alongside the relevant consumer paths. This is a deferred path-ownership gate, not permission to introduce a compatibility layer or a parallel collector.

**Regression verification (existing tests, no edits to their paths):**

```bash
export PYTHONPATH="$PWD/python${PYTHONPATH:+:$PYTHONPATH}"
python -m pytest -q \
  python/tests/test_bench_engine.py::TestBenchEngine::test_prepared_schema_graph_and_diagnostics_survive_unchanged_reads \
  python/tests/test_bench_engine.py::TestBenchEngine::test_diagnostics_refresh_old_syntax_results_from_sqlite \
  python/tests/test_schema_and_validator.py::TestSchemaAndValidator::test_schema_merger_cache_invalidates_on_live_fixture_and_hooks \
  python/tests/test_registry_python_tree_and_hooks.py::TestRegistryPythonTreeAndHooks::test_hooks_validation_unknown_hook_events_scheduler_class_callable_and_assets \
  python/tests/test_semantic_tokens.py::TestSharedAnalysis::test_unsaved_schema_fixture_controller_and_hook_updates
```

Check direct imports by static search and exact diff. Focused new collector tests belong to existing authorized owning acceptance suites (P19-T14/T15/T16–18 and P03 context-release case); no new repository test path in this slice. If a focused new test is necessary before that suite exists, request a narrow test-path authorization rather than writing it into unrelated `test_spans.py`. Do not mark relocation as full P19 verification.

##### WP-01.03 — Neutral source/revision and diagnostic models

**Read first:** P19-A §1, P03 §5, P05 §§3–5 and later integrated C24/C29/C30/A01 refinements, exact producer schemas. Inspect root `models.py`, its exports and all consumers. `DiagnosticItem` remains active in `validator.py`, `lsp_server.py` and baseline tests. Do not remove or wrap it until WP-06.

**Implementation instructions:** Introduce only actual shared source identity/revision records in root models, including the tagged `SourceRevision` union (DiskRevision, BufferRevision, SnippetRevision, CandidateRevision) and AnalysisSource as specified in P19-A; keep `RawRevision` separate, including its host-config and absence cases. Preserve exact source identity, raw/text digest, origin and generation distinctions; equal content is not equal lifecycle identity. Use the approved domain-separated SHA-256 and canonical encoding rules at their owning boundary. Do not create an unapproved module for hashing. Diagnostic-only captured identities, requests/results, issues, evidence, finding and rule declaration contracts belong in `diagnostics/models.py`, with source spans from WP-01.01. Preserve immutable tuple/enum semantics and exact per-branch evidence obligations; no transport dependencies or raw text in serialized captured identity. No second shared model set, registry population, runner or cache implementation. Add only contracts whose exact field types and owning dependencies can be implemented coherently now; record those requiring WP-02/03/04 rather than inventing stand-ins. The old live API remains until its designated cutover, not as a post-cutover compatibility alias.

**Acceptance ownership:** P19-T02/T04–06 (identity and lifecycle), P19-T12 (canonical encoding), P05-C typed evidence and registry/runner cases, P03 §9 service outcomes. These use the owning suites in WP-03/04; do not create these paths early under WP-01. Existing regression: `python/tests/test_bench_engine.py::TestBenchEngine::test_copy_on_write_snapshot_concurrency_and_split_revisions` and `python/tests/test_schema_and_validator.py::TestSchemaAndValidator::test_validator_rules_and_false_positive_guards`. Run only in local development environment. Record exactly which assertions remain pending.

##### WP-01.04 — Guarded byte acquisition

**Read first:** P19-A §2, P03-A §2.1, P22 resource limits; inspect `security.py::validated_path`, `assert_path_allowed`, `safe_read_text` and all existing callers. Factor the existing bounded regular-file read into an internal reusable primitive, preserving non-diagnostic caller semantics. Diagnostic capture requires nonempty authorized roots, lexical and canonical path checks, bounded single read with regular-file/size verification, pre/post file identity checks, strict UTF-8 decode and exact raw/text identity at the specified owning boundary. Do not silently replacement-decode diagnostic bytes, accept out-of-root paths or claim a race-free filesystem snapshot. Preserve ordinary `safe_read_text` behavior for non-diagnostic callers. The engine capture, live-buffer precedence, pinned index comparison and currentness integration belong to later owning packages; do not edit the engine for this slice.

**Existing regression commands (local development environment):**

```bash
export PYTHONPATH="$PWD/python${PYTHONPATH:+:$PYTHONPATH}"
python -m pytest -q \
  python/tests/test_bench_engine.py::TestBenchEngine::test_security_denylist_blocks_secrets_traversal_and_symlinks \
  python/tests/test_bench_engine.py::TestBenchEngine::test_tolerant_cache_deserialization_and_regular_file_read
```

**Pending owning acceptance:** P19-T03/T08/T09/T10 and P03 `test_denied_path_never_reaches_parser` in the service suite; test actual read counts, race, strict decode, inclusive 2,000,000-byte boundary, revocation, and protected-path behavior there. Do not mark end-to-end acceptance passed from a helper-only change.


### Additional regression suites (run once their nodes exist)

```bash
python -m pytest python/tests/diagnostics/test_spans.py
```


### Implementation steps

#### 1. Feature context: why the foundation is necessary

The extension currently performs static analysis for editor assistance, schema and hook lookup, and its original validator. The new diagnostic service will produce exact source-based evidence for 86 rules and later safe actions. It must be able to prove which characters, source revision, lookup state and authorized path produced a finding. A line number or an unchanged file timestamp alone cannot do that.

Consider a Python call containing a misspelled field after an astral Unicode character. Python strings count code points; UTF-8 parsers count bytes; the VS Code protocol commonly counts UTF-16 code units. If the validator treats one as another or clamps an invalid coordinate, it can highlight or edit the wrong token. Similarly, if it remembers only that a DocType name was queried but later fingerprints a different snapshot, a diagnostic may claim a field is missing even when the captured schema was incomplete or has changed. WP-01 builds the small shared primitives that later packages will use to avoid these failures.

##### Existing code and what must change

The following observations refer to the exact reference archive identified in the master plan. Inspect the actual assigned checkout before writing; reuse any already correct implementation.

| Existing owner | Current reference behavior | Change in this checkpoint |
|---|---|---|
| `semantic_tokens.py::_py_col_to_utf16`, `_to_utf16_span` (lines 73–98) | Converts single-line editor token columns, including clamping | Do not modify. Introduce a strict separate coordinate primitive for diagnostics. |
| `diagnostic_cache.py` | ContextVar collector of `(kind, name)` and snapshot signatures, not a full diagnostic result cache | Move to neutral `dependency_tracking.py` and migrate direct consumers atomically, preserving behavior. |
| `models.py::DiagnosticItem` (line 644 onward) | Frozen record with rule ID, severity, file, line/column, message and optional suggested fix | Retain the live class until WP-06; introduce separate exact new model contracts, not a wrapper of old findings. |
| `security.py::safe_read_text` | Validates path, checks stat size, reads bounded bytes, decodes with replacement | Factor a guarded reusable byte acquisition primitive. Diagnostic path uses strict identity/decoding; existing non-diagnostic callers retain their semantics. |
| `index.py::SnapshotMap` (line 13 onward) | 128-bucket map with bucket-level copy-on-write; copies share buckets and copy the first changed bucket | Historical implementation evidence only; remove the complete COW map and replace it with transaction-scoped query leases at WP-04-A. WP-01 defines identity/port contracts only. |

#### 2. Target dependency and delivery boundary

```mermaid
flowchart TD
    ROOT[Shared root source and revision models]
    SEC[Shared security and guarded acquisition]
    DEP[Neutral dependency tracking]
    IDX[Shared immutable contribution views]
    SPAN[Strict diagnostic SourceMap]
    DM[Neutral diagnostic models]
    FACT[Later shared fact and parser preparation]
    SERVICE[Later validation service and runner]
    CACHE[Later persistent and currentness gates]
    HOST[Later LSP and MCP adapters]
    DM --> ROOT
    DM --> SPAN
    FACT --> ROOT
    FACT --> DEP
    FACT --> IDX
    SERVICE --> DM
    SERVICE --> SEC
    SERVICE --> FACT
    CACHE --> ROOT
    CACHE --> DEP
    HOST --> SERVICE
```

Arrows denote dependency on a lower-level contract, not new runtime call sites in WP-01. Root models, security, index and dependency code must not import diagnostics. `diagnostics/models.py` must not runtime-import context, registry, runner, policy, or rules. Use postponed annotations/type-checking references for later-owned types; don't add fake runtime implementations or placeholder registries. The diagnostics package marker has no eager imports. Leave creation of `diagnostics/context.py` to WP-03 and leave the existing validator and its exported API active until the coordinated WP-06 switch. Temporary staged use of old implementation before its approved cutover is not permission to maintain a compatibility alias afterward.

#### 3. WP-01.01 — Strict source spans and coordinate mapping

##### 3.1 What to build and where

| Path | Scope for this subtask only |
|---|---|
| `python/frappe_engine/diagnostics/__init__.py` | New package marker, no service/registry imports. |
| `python/frappe_engine/diagnostics/spans.py` | Immutable half-open `SourceSpan`, exact `SourceMap` interface, boundary checking and conversion. |
| `python/tests/diagnostics/test_spans.py` | Six approved named primitive tests and applicable source-range proof within its admitted scope. |

The canonical span is a half-open interval of absolute Python `str` code-point offsets into the captured text. `start` is included and `end` excluded. This is not a wire position, UTF-8 offset, UTF-16 column, display column or grapheme index. `SourceMap` owns conversion; it must retain the raw string including newline spelling, combining marks and trailing newline. Neither parser nor later rule may silently normalize text.

Exact approved interface (contract declarations, not runnable stubs to commit):

```python
class SourceMap:
    def __init__(self, text: str): ...
    def span(self, start: int, end: int) -> SourceSpan: ...
    def from_python_pos(self, line_1: int, column_cp: int) -> int: ...
    def from_utf8_offset(self, offset: int) -> int: ...
    def to_utf8_offset(self, offset: int) -> int: ...
    def to_position(self, offset: int, encoding: Literal['utf-8','utf-16','utf-32']) -> tuple[int,int]: ...
    def from_position(self, line_0: int, column: int, encoding: Literal['utf-8','utf-16','utf-32']) -> int: ...
    def slice(self, span: SourceSpan) -> str: ...
```

##### 3.2 Implementation walkthrough

1. Define an immutable span value. Make `SourceMap.span` validate the actual captured source bounds and valid endpoints; it must reject negative indices, start greater than end, end beyond source length and a boundary inside CRLF. Do not accept a malformed offset and clamp it to a plausible token. Empty spans at valid insertion points, including EOF, are legal. Keep source identity outside the primitive; later model `LocatedSpan` binds a range to its capture.
2. Validate input Unicode scalar text before indexing; reject unpaired surrogate code points. Build the line starts and content ends in a single walk of the exact string. A CR followed by LF consumes one line break; lone CR and lone LF also terminate a line. Do not treat U+2028/U+2029 as general wire line boundaries. JS lexical terminators and native parser conventions have their own adapters. Include the last empty line when input ends in a terminator, and line 0 in an empty document.
3. Record cumulative UTF-8 boundary offsets for code points. UTF-8 encoding width depends on the scalar; UTF-16 counts BMP scalars as one unit and astral scalars as two; UTF-32 counts scalars. For wire conversion, use line-local prefix widths and an exact boundary search. Avoid scanning the whole source on each conversion. The approved implementation permits an ASCII fast path and lazy per-line prefixes; select a coherent bounded representation rather than a second text cache. Reject an unsupported encoding and all indices that do not land at a valid boundary.
4. Map absolute offset to line and character with binary search of starts and explicit content-end validation. An offset before a line terminator maps to the end of line; the next line begins after the complete terminator. Do not map the internal CRLF boundary to an arbitrary neighbor. Convert line-local code-point columns to negotiated encoding units using the prefix data.
5. Reverse map `line_0` and encoded column by validating line existence, checking line content length in the requested unit and looking up the exact encoded boundary. A UTF-8 continuation byte or second unit of a surrogate pair is not a character boundary. Return the absolute scalar index only for a valid endpoint.
6. Implement byte conversions as exact inverse lookup of cumulative UTF-8 boundaries, rejecting invalid interior endpoints. Implement `slice` by validating the span against this source before returning the exact string interval, including any complete line terminators covered. Ensure no newline rewriting or error replacement.
7. Keep the Python adapter separate from wire line handling: Parso native line/column conventions must be backed by qualified evidence, especially lone CR. The current reference does not justify inventing coordinates for a parser that cannot represent an input faithfully. Keep CPython AST byte-column conversion and SyntaxError-specific conventions at their later owning adapters. Do not pass UTF-16 columns into CST queries. Do not make a mandatory native-parser test an unexplained blocker for this pure coordinate leaf.
8. Add meaningful docstrings describing unit, bounds, raw-text retention and error behavior. Tests must assert raw slices and independently computed expected positions, not simply compare the output of one conversion with its own inverse. Preserve the existing editor token conversion helpers unchanged.

##### 3.3 Worked example: Unicode, CRLF and an exact correction location

Use the approved string `a😀b\r\nç` (actual CRLF). It contains 6 Unicode code points, 10 UTF-8 bytes, and two wire lines. The following boundary table is derived directly from the approved coordinate semantics.

| Code-point boundary | UTF-8 boundary | Wire UTF-16 position | Valid actionable endpoint? |
|---:|---:|---|---|
| 0 | 0 | (0, 0) | Yes |
| 1 | 1 | (0, 1) | Yes, before emoji |
| 2 | 5 | (0, 3) | Yes, after emoji / before b |
| 3 | 6 | (0, 4) | Yes, before CRLF |
| 4 | 7 | — | No, inside CRLF |
| 5 | 8 | (1, 0) | Yes, next line |
| 6 | 10 | (1, 1) | Yes, EOF |

A diagnostic on `b` must use `[2,3)`, UTF-8 bytes `[5,6)`, UTF-16 wire `(0,3)` to `(0,4)`. Returning byte offset 5 as a scalar index would instead point to `ç`. Encoded byte offset 2 and UTF-16 column 2 on line 0 split the emoji and must fail. The span `[3,5)` legitimately covers the complete CRLF; `[3,4)` does not have a valid endpoint. Neither mapping nor a later quick fix may silently shift the target.

```mermaid
flowchart LR
    A[Captured exact text] --> B[Build line and scalar boundary index]
    B --> C[Absolute code point span]
    C --> D[Exact raw slice]
    C --> E[UTF-8 byte boundary]
    C --> F[Negotiated wire position]
    E --> G{Exact valid boundary?}
    F --> G
    G -->|Yes| C
    G -->|No| H[Reject invalid evidence]
```

##### 3.4 Tests to author and expected behavior

These are the six exact named primitive tests from P04-A/P21-G. The additional examples below clarify test oracles; they do not replace any approved case.

| Named test | Arrange and act | Assert |
|---|---|---|
| `test_astral_crlf_utf8_utf16_roundtrip` | Use the worked example; test each valid endpoint in UTF-8/16/32 and byte offsets | Exact positions, raw `b`, all valid boundary round trips; reject byte 2, UTF-16 column 2, and CRLF interior. |
| `test_empty_eof_and_trailing_newline` | Map empty source and `x\n`; request zero-width EOF; map final empty line | Empty source has (0,0); `x\n` EOF maps to (1,0); end-of-line and EOF differ; invalid line/column rejected. |
| `test_multiline_span_preserves_raw_text` | Span across complete CRLF and adjacent characters | Exact CRLF retained in slice; no replacement or universal-newline normalization. |
| `test_combining_mark_tab_and_lone_cr` | Use combining mark, tab and lone CR; compare scalar/UTF-16 units against exact text | Combining sequence is multiple scalar positions; tab counts as one code unit, not visual indentation; lone CR produces a wire line boundary. Native parser-specific evidence stays separate. |
| `test_invalid_span_never_clamped` | Negative, reversed, overrun spans/columns, interior encoded offset and split CRLF | Every invalid request fails explicitly; no result points at a different token. |
| `test_unpaired_surrogate_rejected` | Construct malformed Unicode text (unpaired high or low surrogate) | Reject before byte parsing or index use; no replacement encoding. |

The approved routing also records `P12-T40` (`test_spans.py::test_code_quality_unicode_crlf_and_recovery`) and `P13-T68` (`test_source_ranges`). P12-T40 requires exact spans and no executable action from recovered proof. P13-T68 additionally requires actual preceding-comment semantics and integration mapping. Build coordinate evidence now; leave rule/recovery/action/protocol-dependent assertions pending for their owning packages instead of inventing passing tests without those implementations. A later scoped test-path admission may be required for the full integration assertion.

local development environment targeted command (after implementation):

```bash
PYTHONPATH="$PWD/python${PYTHONPATH:+:$PYTHONPATH}" python -m pytest -q python/tests/diagnostics/test_spans.py
```

##### 3.5 Completion and handoff

Implement the coordinate module, inert package marker and named tests first. Review exact changed paths and the test output; no runner, rule, parser rewrite, cache, host transport, root-model migration or other edits. Run the relevant tests locally, then continue to WP-01.02. Record unexecuted tests accurately.

#### 4. WP-01.02 — Move dependency capture into the shared engine

##### 4.1 Why a move is needed rather than a rewrite

The old `diagnostic_cache.py` is misnamed. It owns lookup observation infrastructure used by the engine and editor. It must be available without importing any diagnostics package because schema and symbol lookups are shared with completion, navigation and future rules. A second dependency collector would omit memo-hit observations or disagree with editor invalidation. This bounded step is a behavior-preserving module move. Typed observations and stronger currentness will be wired later against actual pinned lookup results. Do not claim the final P19 cache contract is implemented simply by changing names.

The actual reference code has a `_TOUCHED` ContextVar, `depend_on(kind, name)`, `collect_inputs()` and `input_signature(snapshot, kind, name)`. `depend_on` adds a normalized DocType name (`strip().lower()` in the legacy behavior) or the exact other name to the current set when capture is active. The context manager creates a fresh set, saves the token, yields, then resets it in `finally`. `input_signature` looks at the passed snapshot. It is not a currentness guarantee that spans multiple accepted generations.

##### 4.2 Exact callers and edits

| Existing path | Reference usage | Required edit |
|---|---|---|
| `python/frappe_engine/diagnostic_cache.py` | Collector, signatures | Move the owning implementation, then remove the obsolete path in the same coherent change. |
| `python/frappe_engine/dependency_tracking.py` | New neutral owner | Preserve current signatures, imports and behavior during relocation. |
| `python/frappe_engine/bench_graph.py` | Import `depend_on` (26); DocType, hook names and patch lookups (2488,2728,2976) | Import from new owner only. |
| `python/frappe_engine/dep_inspector.py` | Import (11); external and dotted symbol prefix queries (214,217) | Import from new owner only. |
| `python/frappe_engine/schema_merger.py` | Import (12); file/bindings dependencies (409,421) | Import from new owner only. |
| `python/frappe_engine/validator.py` | Import (26); hook dependency (56) | Import from new owner only; keep old validator. |
| `python/lsp_server.py` | Import (57); cache comparison, capture, serialization and editor invalidation (340,344,352,515,579) | Update import only; preserve capture and refresh logic. |

Line references describe the frozen source, not authoritative positions in a different checkout. Verify all actual direct imports and dynamically referenced module names in the assigned tree. If an unlisted caller must change, stop for path admission; do not leave an alias at the old path or edit beyond authorization.

##### 4.3 Concrete sequence and invariants

1. Read the original module and the direct caller regions. Establish that the destination is free or compatible with the intended owner. Preserve the old `input_signature` behavior exactly during relocation. The reference branches for `doctype`, `symbols`, `bindings`, `file`, `patches`, `hooks` and `hook_names` return the existing snapshot-derived values; other kinds fall through to `None`. Preserve the `external` special handling in LSP. Do not normalize all keys uniformly; the legacy DocType normalization is specific to its current lookup.
2. Move the implementation into `dependency_tracking.py` with an accurate docstring explaining neutral ownership. Retain a single ContextVar. Update all five direct importer modules in the same admitted change. Remove the original module without a compatibility forwarding alias. Do not change the old cache serialization or editor refresh algorithms in this step.
3. Demonstrate isolation: a capture A sees only its observations; a nested capture B uses its own set; after B exits normally or by exception, the A collector is restored. No active capture means observation is a no-op. Preserve actual ContextVar isolation across requests; do not replace it with module-global mutable shared state.
4. Check snapshot-based signature parity for existing present and missing lookups. In particular, do not replace `None` or JSON-serialized values with an invented typed absence signature in this step. The new typed semantics will be implemented only after actual shared lookup results are instrumented.
5. Search the admitted tree for imports from the obsolete module. Review the diff for import-only changes outside the new owner. Run existing regression assertions in local test environment; tests are not currently in the write budget for this subtask.

```mermaid
sequenceDiagram
    participant L as Existing LSP caller
    participant T as Shared dependency tracking
    participant E as Existing engine lookup
    L->>T: collect_inputs enters capture A
    L->>E: Lookup DocType or dotted symbol
    E->>T: depend_on with existing kind and name
    E-->>L: Existing lookup result
    L->>T: Read signature from passed snapshot
    T-->>L: Existing signature
    L->>T: Leave capture and restore token
```

##### 4.4 Future contract the agent must understand but not prematurely implement

The later typed `DependencyKey` uses closed kind, stable scope partition and tuple identity. `DependencyObservation` includes key, state (`present/absent/unknown`), signature, reason, stability and observed generation. Actual observed values and completeness must be captured at lookup time. A stable absence means a complete relevant universe proved the exact target absent. Unknown metadata, unreadable target, opaque or incomplete scope is not absence. Cache hits replay their dependency observations. Same-key conflicting observations make the capture stale; an A→B→A change can invalidate a prior capture even if the final digest equals A. A bench-wide DocType and absence on one site are different partitions.

These requirements explain why the neutral owner must stay unique. The existing module move cannot fabricate them from legacy signatures. P19-T14–18 and later currentness tests remain mandatory. The approved WP-02/WP-04 path budgets do not independently authorize changing the newly relocated `dependency_tracking.py`; request narrow later admission if needed for the atomic typed cutover. Do not make a second collector or pretend the move closes the later contracts.

##### 4.5 Regression verification

Use the exact existing tests listed by WP-01. No edits to their paths in this slice.

```bash
export PYTHONPATH="$PWD/python${PYTHONPATH:+:$PYTHONPATH}"
python -m pytest -q \
  python/tests/test_bench_engine.py::TestBenchEngine::test_prepared_schema_graph_and_diagnostics_survive_unchanged_reads \
  python/tests/test_bench_engine.py::TestBenchEngine::test_diagnostics_refresh_old_syntax_results_from_sqlite \
  python/tests/test_schema_and_validator.py::TestSchemaAndValidator::test_schema_merger_cache_invalidates_on_live_fixture_and_hooks \
  python/tests/test_registry_python_tree_and_hooks.py::TestRegistryPythonTreeAndHooks::test_hooks_validation_unknown_hook_events_scheduler_class_callable_and_assets \
  python/tests/test_semantic_tokens.py::TestSharedAnalysis::test_unsaved_schema_fixture_controller_and_hook_updates
```

If focused collector assertions are needed before the owning service/cache suites exist, obtain narrow test-path authorization; do not put unrelated tests into `test_spans.py`. Complete atomic import relocation and regression evidence before the next dependent task, or record the missing evidence. No SQLite, typed-observation migration or actual rule implementation.

#### 5. WP-01.03 — Create immutable source identity and diagnostic models

##### 5.1 The distinction that must be preserved

One exact source text can be observed in different lifecycles. A disk file containing `A`, an editor buffer containing `A`, a closed and reopened buffer containing `A`, and a speculative edit candidate containing `A` must not be confused. Text equality is useful for sharing parsed facts but not enough to prove an action still targets the current buffer or file. Likewise, a diagnostic finding must carry exact structured proof rather than parsing its own human-facing message later.

Implement only the neutral model layer in the two admitted paths: `python/frappe_engine/models.py` and `python/frappe_engine/diagnostics/models.py`. Do not remove the old root `DiagnosticItem` or change its existing exports and callers; that happens in the authorized WP-06 atomic cutover. Do not create a second source or result model set.

##### 5.2 Root source revision contracts

Use frozen slotted dataclasses and the approved exact types. Root models are transport-free; source text belongs to the request-local analysis object, not a persisted identity. The exact initial field declarations are from P19-A §1:

| Type | Fields and meaning |
|---|---|
| `DiskRevision` | `canonical_path: str`; `file_identity: tuple[int,int] \| None`; `mtime_ns: int`; `size_bytes: int`; `byte_digest: Digest`; `text_digest: Digest`; `encoding: str` (verified UTF-8); `newline_kind` one of `lf`, `crlf`, `cr`, `mixed`, `none`. |
| `BufferRevision` | `document_instance: int` (monotonic open generation within epoch); `editor_version: int \| None`; `change_generation: int` (every accepted version/text lifecycle event); `text_digest: Digest`. |
| `SnippetRevision` | `request_nonce: str`; `text_digest: Digest`. |
| `CandidateRevision` | Overlay nonce, base authorized revision or proven absent target, candidate text digest; never persisted. Use exact approved declaration and typed absence proof, not a path-only placeholder. |
| `SourceRevision` | Tagged union of the four above; keep it neutral and defined in root models after the variants. |
| `AnalysisSource` | `canonical_path: str \| None`, `origin` in `disk/live_editor/snippet/candidate`, `language: SourceLanguage`, `text: str` request-local only, `revision: SourceRevision`, `source_generation: int`. |
| `RawRevision` | Separate edit-precondition union: disk, buffer, host-config revision and proven absence. Host config includes trusted target scope, canonical raw-value digest and acknowledgement generation; absence includes key, authorized parent identity and generation. Not interchangeable with `SourceRevision`. |

`Digest` means full lowercase SHA-256 hex, using domain-separated length-delimited canonical bytes; both prefix and payload lengths are unsigned 64-bit big-endian, preceding their respective bytes. Raw source bytes and exact UTF-8 text use separate domains, no newline or Unicode normalization. Structured values use UTF-8 JSON with sorted string keys, compact separators, `ensure_ascii=False`, `allow_nan=False`, no duplicates, explicit enum strings and tagged unions, ordered sequences preserved, set-like collections sorted by canonical encoded bytes. No arbitrary floats, datetime, repr, object addresses or bare ambiguous tuples. Approved domain prefixes: `frappe.source.bytes.v1`, `frappe.source.text.v1`, `frappe.context.v1`, `frappe.dependency.v1`, `frappe.policy.v1`, `frappe.cache.v1`. Retain unrelated existing index digest behavior; do not reinterpret BLAKE2b as the diagnostic digest or create an unapproved hashing module. Implement identity declarations and applicable exact encoding at its approved owner, not a transport/persistence codec ahead of WP-04.

Worked example: a buffer open instance 3 with editor version 7 and change generation 10 has exact text `A`. A version-only event increments generation despite identical text digest. Close and reopen may yield the same version/text but a different document instance. A previously captured action cannot become current simply by comparing its text hash. For disk, absence of device/inode is explicit; do not fabricate identity or permit an effect when safe equivalence cannot be established.

##### 5.3 Neutral diagnostic evidence contracts

Add the required diagnostic identities, request/result, issue, coverage and rule-declaration model contracts in the diagnostic model owner. Use `SourceSpan` from WP-01.01 and shared root revision types. Do not import service, registry or context at runtime; P05 permits postponed annotations/`TYPE_CHECKING` for lookup and capability types. If a dependency type cannot be defined coherently until its owner exists, document the deferred contract and stop rather than define a dummy substitute. Exact branch schemas and later amendments govern fields; the generic subject table is not permission to accept arbitrary fields.

| Model | Required behavior and fields |
|---|---|
| `CapturedSourceIdentity` | Canonical path or nonce virtual identity, origin, source language/role, text digest, raw revision, engine epoch and source generation; no raw text. |
| `CapturedContextIdentity` | Engine epoch, capture sequence, stable bench identity, scope kind, verified site or explicit unknown, registry semantic digest, parser/config digest, effective per-source policy digest/state, ownership and authorization identity, host/site generation. No snapshot handles in serialized identity. |
| `LocatedSpan` | `source: CapturedSourceIdentity`, `span: SourceSpan`. Related locations bind their own source and are authorized/observed only. |
| `FindingKey` | `rule_id`, `source`, `subject_span`, `discriminator` (empty by default). Branch label, message, severity and text hash alone are not finding identity. |
| `BranchRef` | `rule_id`, `branch` (closed kebab-case branch key). No legacy ID aliases. |
| `EvidenceField` | `name`, `value` of approved closed type. |
| `Evidence` | `branch`, `kind`, `subject_span`, `primary_span`, `suppression_span`, `discriminator`, `proof_origin`, `fields` (sorted unique immutable tuple), `related` (authorized immutable tuple). |
| `RawMatch` | `evidence`; no raw-match severity assignment. |
| `Finding` | `key`, `primary_span`, `severity`, `message`, surviving `evidence`, `related`; no AST, callable, mutable node, cache closure, arbitrary source body or edit descriptor. |
| `ValidationIssue` | `reason`, sanitized `message`, optional `branch`, `capability`, authorized `span` and closed `detail_code`. Access denial, I/O and stale outcomes are not diagnostic rule codes. |
| `RuleBranch` | `key`, `domain`, immutable deduplicated `capabilities`, exact `upstream_selectors`, typed `applicability`, `evidence_schema`. |
| `RuleDeclaration` | `id`, `title`, `subject_kind`, `branches`, `detector`, `format_message`, `mandatory`, `default_policy`. Mandatory true only for FR-SYS-001. |

Proof origins are exactly `exact`, `recovered_proven`, `confirmed_syntax`. Confirmed syntax is restricted to syntax rules; recovered proof cannot itself authorize an executable edit. Closed evidence value union: `str`, `int`, `bool`, `SourceSpan`, `LocatedSpan`, `tuple[str,...]`, `tuple[LocatedSpan,...]`, `tuple[SourceSpan,...]`. `FieldKind` is `text`, `integer`, `boolean`, `span`, `location`, `texts`, `spans`, `locations`; no dict, node, arbitrary JSON or `None` for an unknown optional field. Reject bool as int, duplicate and undeclared fields, and mismatched tuple element types at the owning validation boundary. `SubjectKind` uses the 20 canonical values, not arbitrary labels. The exact complete per-branch producer register, mandatory syntax anchor and integrated corrections remain binding; do not pre-populate a registry with incomplete declarations in this slice.

For the remaining exact service request, rule input, coverage and run types, use the approved P03 §5, P05 §§3–5, P05-C and integrated producer schemas together. Include the real required fields for each type when implementing, not only the names in the table. Scope here is the model definition; branch selection, policy, provider construction, registry validation and service execution belong to WP-03 and later rule packages.

##### 5.4 Example: structured evidence versus message text

Suppose two proven branches of one SQL concern target the same exact call span. Both evidence values share a canonical rule ID and subject, but carry separate branch provenance. The future policy can suppress one branch without suppressing the other. A later finding still uses one `FindingKey` for the same concern. Storing only a combined warning message or a single mutable dictionary would make that impossible. The model permits independently typed, immutable evidence; do not implement the SQL predicate or policy in this task. Conversely, incomplete lookup must remain an issue/coverage outcome, not a fabricated definitive missing-field finding.

```mermaid
flowchart TD
    A[Exact source revision] --> B[Captured source identity]
    S[Validated source span] --> C[Located span]
    B --> C
    C --> D[Structured branch evidence]
    E[Typed rule declaration] --> D
    D --> F[Later policy selects surviving evidence]
    F --> G[Finding keyed by concern and subject]
    G --> H[Later adapter and guarded action]
```

##### 5.5 Implement in coherent order and verify

1. Inspect root dataclasses and exports, preserve existing live consumers. Define neutral shared revision/identity types and source contracts in root models, with exact tags and immutable fields. Preserve old model names/behavior not assigned for replacement.
2. Introduce diagnostic contracts referencing the lower-level span and neutral revision types. Use exact declared fields/enums and closed tuple semantics; do not let source text or parsed objects leak into identity/finding payloads. Define only coherent leaf contracts. Inspect actual import graph; no reverse dependency.
3. Read the corrected producer schemas for every field affected by integrated amendments. Do not create duplicate alias fields for old evidence names. Keep model declarations decoupled from registration and execution. No `diagnostics/context.py` creation, no provider stubs, no transport serialization, no durable store.
4. Use the owning acceptance suites when available: `P19-T02` (different engine epochs); T04 (buffer precedence), T05 (equal text/reopen), T06 (ABA), T12 (canonical encoding); P05-C typed evidence/registry contracts. The later service and cache assertions must still test actual live state, not just construct dataclasses. WP-01 does not authorize those new test files. Obtain separate scoped admission if necessary rather than adding unrelated tests to the span suite.
5. Run existing regression tests in local development environment where applicable, preserving old validator behavior:

```bash
export PYTHONPATH="$PWD/python${PYTHONPATH:+:$PYTHONPATH}"
python -m pytest -q \
  python/tests/test_bench_engine.py::TestBenchEngine::test_copy_on_write_snapshot_concurrency_and_split_revisions \
  python/tests/test_schema_and_validator.py::TestSchemaAndValidator::test_validator_rules_and_false_positive_guards
```

Stop with the exact neutral model changes, import check and actual evidence or pending test disposition. Do not claim final capture, cache, action or service correctness from the existence of model classes. The approved CRC contribution overlay below is separate within this checkpoint.

#### 6. WP-01.04 — Factor bounded authorized byte acquisition

##### 6.1 Existing behavior and reason for the change

In the original `security.py`, `validated_path` obtains lexical and resolved paths, blocks protected paths in either form, and checks resolved containment when roots are supplied. `safe_read_text` calls `assert_path_allowed`, performs `os.stat`, requires a regular file, checks size, reads at most `max_bytes+1`, rejects over-limit data and returns `raw.decode('utf-8', errors='replace')`. That tolerant decode is intentionally used by existing non-diagnostic readers. It cannot certify an exact diagnostic source revision, because different malformed byte sequences can decode to the same replacement text. Also, `os.stat` before opening alone does not prove the opened file is the same regular file.

Only `python/frappe_engine/security.py` may change in this subtask. Keep existing `SensitivePathError`, `FileTooLargeError`, path denylist and existing public read semantics. Factor an internal reusable guarded byte acquisition primitive; its exact internal naming is an implementation detail within that authorized owner. Do not build a second path authorization subsystem. No broad hardening unrelated to this specified acquisition behavior.

##### 6.2 Required acquisition workflow

1. Preserve lexical and canonical path checks and the non-overridable secret denylist. For diagnostic acquisition, require nonempty authorized roots. Check the lexical target and resolved target against the approved authority, including protected names, symlink escapes, and the relevant root scope. Existing tolerant readers may have different empty-root behavior; do not silently change their contracts. Never use an untrusted request path to expand roots.
2. Use the existing bounded read limit (2,000,000 bytes inclusive for diagnostic source). A byte limit is not a character limit. Check regular-file type and size before reading; verify the actual opened handle with `fstat` before and after the read. Read at most limit+1 once, reject oversize data, compare file identity and metadata before/after and recheck resolved path/identity. If safe identity cannot be established or changes, report failure/staleness rather than produce a certified capture. Do not claim this creates a race-free filesystem snapshot.
3. Return exact acquired bytes and verified metadata to the authorized caller at the approved owning boundary, without a second read merely to determine origin. Close the handle on every exit including read/identity failure. The later engine capture verifies the indexed digest and authorization generation, checks buffer precedence and cancellation, and constructs the full captured revision. Do not edit the engine here or claim those checks already occur in this helper.
4. Preserve the existing `safe_read_text` public signature and replacement decoding for non-diagnostic consumers by using the shared byte read at the appropriate boundary. Diagnostic decoding must be strict UTF-8, without replacement, and digest both the raw and exact UTF-8 text at the owning source-capture boundary. Rejected paths must not reach parser/cache. Avoid leaking the denied path or contents into later serialized issue messages.
5. Test the actual failure paths through existing regression suites where authorized; the later service suite verifies one acquisition, revocation, buffer/disk races, strict decoding and full identity. Do not introduce an unrelated new test file under this subtask.

```mermaid
flowchart TD
    A[Authorized read request] --> B[Lexical and canonical checks]
    B --> C{Path and roots allowed?}
    C -->|No| Z[Reject without parsing]
    C -->|Yes| D[Open and verify regular file identity]
    D --> E[One bounded byte read]
    E --> F[Post-read identity and size checks]
    F --> G{Stable and in limit?}
    G -->|No| H[Explicit failed or stale outcome]
    G -->|Yes| I[Exact bytes and metadata]
    I --> J[Existing tolerant reader]
    I --> K[Diagnostic strict decode and later capture identity]
```

##### 6.3 Concrete acceptance examples

| Input or event | Expected outcome |
|---|---|
| Authorized regular UTF-8 file with CRLF | Exact raw bytes, no newline rewrite; diagnostic strict decode retains text. |
| Valid multibyte data of exactly 2,000,000 bytes | Accepted if all other checks pass; 2,000,001 bytes rejected, never truncated. |
| Invalid UTF-8 bytes | Diagnostic decode failure; ordinary legacy text caller retains replacement behavior. |
| Protected lexical name, symlink into protected path, or outside authorized roots | Denied; no diagnostic parser/cache activity. |
| Directory, special file, changed opened identity, or changed resolved target | No certified source result; explicit failure/stale handling. |
| Buffer opens during disk acquisition or authority revoked | Later capture/currentness must reject; helper alone does not prove publication. |

local development environment existing tests:

```bash
export PYTHONPATH="$PWD/python${PYTHONPATH:+:$PYTHONPATH}"
python -m pytest -q \
  python/tests/test_bench_engine.py::TestBenchEngine::test_security_denylist_blocks_secrets_traversal_and_symlinks \
  python/tests/test_bench_engine.py::TestBenchEngine::test_tolerant_cache_deserialization_and_regular_file_read
```

Later exact obligations: P19-T03 single acquisition, T08 read race, T09 strict bytes/limit, T10 authority capture/revocation, P03 `test_denied_path_never_reaches_parser`. They remain pending until the owning service tests execute. Complete and verify this helper before its consumers; do not change host authorization, parser, engine, cache or unrelated callers.

#### 7. Approved retention addition — Immutable contribution identity and ownership

This is an already-approved addition to WP-01, not a new checkpoint or expansion. Its exact two path responsibilities are `python/frappe_engine/models.py` (canonical projection/revision model and immutable sharing only) and `python/frappe_engine/index.py` (immutable source contribution and capture identity; no full-workspace COW interface in target). Obtain separate bounded admission before editing `index.py`; the original four task path lists do not grant that additional edit by themselves.

##### 7.1 Why this matters

The existing SnapshotMap shares mutable bucket references; this is reference-source evidence, not target architecture. Define immutable per-source facts, capture identity and explicit query ports in WP-01; WP-02 prepares pure producers; WP-04-A replaces the entire resident index and all existing consumers atomically. No new production dual reader.

##### 7.2 Required steps

- Inspect existing model and index consumers; define explicit lease-owned query ports, immutable identity and per-source fact projection. Do not implement or retain complete COW/search mirrors after WP-04-A. Define the common immutable contribution/view identity at the approved root model and index owners, referencing existing source revisions rather than duplicating them. The approved conceptual envelope consists of role, source revision, projection identity, coverage and contribution. Row owner and existing identity fields may supply values rather than duplicate JSON keys. Exact durable spelling and digest codec are P19-A/B ownership, not a new WP-01 row format.
- Make immutable sharing a real contract: publication must not expose mutable nested state that a later writer can mutate under an old captured view. Capture holds only needed existing immutable references. No entire graph clone per validation or new full source/AST retention. Preserve stable provenance and complete/partial/unavailable coverage distinctions; a compact value is not automatically a complete one.
- Do not remove any semantic value, introduce durable schema changes, discard necessary fields, switch all index consumers, or claim memory savings. The field retention register requires parity before any conditional deletion. WP-02 and WP-04-A own those operations. If existing state cannot meet the invariant without a broader consumer migration, stop and record the exact later proof requirement; do not create a durable compatibility shim.
- Retain the previously approved source and resource bounds. Later qualification measures actual RSS, parser preparations, retained objects, cache read/write and dependent correctness. Do not select arbitrary replacement heap limits in this slice.

Illustrative invariant: take a snapshot view with a contribution for a DocType containing a field named `grand_total`. Publish a new contribution with an added field. Old view must retain the former field tuple; new view sees the addition; the pinned SQLite read transaction must see old field rows and a new capture the new rows. No materialized whole graph or bucket sharing assertion. Existing `test_copy_on_write_snapshot_concurrency_and_split_revisions` remains relevant; exact later CR-C consumer parity cases and P19-T14 are not satisfied simply by defining immutable types. No additional test path is authorized by this overlay alone.

#### 8. Package completion — what must be true before WP-02

Every original subtask has a distinct admitted diff and actual verification status. The retention overlay has its own disposition and admission, not silently omitted. Preserve the deferred WP-06 removal of root legacy exports and `DiagnosticItem`, WP-03 creation of context, later typed dependency migration, and atomic WP-04 storage gate. The package-wide path ceiling is not permission to touch all files in one subtask. The next package requires exact WP-01 foundations and applicable proof; do not label a merely authored or partially verified package complete.

Run the applicable tests and record failures or unavailable prerequisites in the progress tracker.


### Interfaces and algorithms

Current amended predicates and schemas control. Implement shared dependencies in their owning tasks.

#### P02-B-consumer-and-test-migration — operative technical contract

#### 1. Required direct consumer cutover

- `python/frappe_engine/__init__.py`: remove old validator/model exports; do not re-export legacy aliases. All direct consumers import their new owners.
- `python/frappe_engine/{bench_graph,dep_inspector,schema_merger}.py` and `python/lsp_server.py`: change imports from `diagnostic_cache` to `dependency_tracking` in the same atomic move. Shared editor dependency capture remains available, not moved into diagnostics.
- `python/lsp_server.py`: compose the new diagnostic controller and action adapter. No imported module may import `lsp_server` back. Retain LSP registrations, `_DocSnapshot`, `_prepare_document`, `_swap_document`, `_queue_document`, completion/hover/signature/definition/lens/tokens and `_EDITOR_DEPENDENTS` in the server. Rewire diagnostic calls from these functions; preserve metadata-only indexing behavior.
- `python/mcp_protocol.py`: `_make_services`, `_cached_services`, `list_tools`, `call_tool`, `_tool_validate_file` switch to the new service and result model. Preserve `validate_frappe_file` tool purpose; exact schema and error semantics P20. Both `mcp_stdio.py` and `mcp_server.py` transitively use the router; no new transport.
- `python/frappe_engine/bench_graph.py`: `FrappeEngine.parse_patches_txt` changes to use structured patch parsing from `patches.py`; no legacy set method. `_build`/live payload handling already stores patch text; preserve indexing and revise affected result contracts. Consumers: old validator `_check_unregistered_patch`, LSP patch-registration action and `test_bench_engine.py` patch assertion. The direct patch action currently accesses payload text itself; replace with shared parsed entries.
- `typescript/src/common/utilities.ts:getDocumentSelector`: add file-scoped patch selector (`**/patches.txt`, not blanket plaintext). `common/server.ts` consumes selector. `extension.ts:readEditorContext`, `configureEditor`, `onDidChangeConfiguration` and initialization options send policy consistently. Existing `.lsp` disabled-app configuration is not replaced by diagnostic severity settings. `package.json` contributes new policy settings. Existing `npm test` uses `typescript/test/*.test.ts`, so new TS diagnostics suite stays top-level.
- `docs/registry.md`: update outdated diagnostic identities and validator/action ownership; preserve registry API/version docs. `README.md` links clean requirements. `skills/frappe-workspace.instructions.md` and MCP tool prompts must match accepted validation schema, including patch file support, if changed. Do not ship internal audits.

#### 2. Static repository-local Python import inventory

Rows are obtained by AST inspection of the supplied production Python sources, including local imports inside functions. These are observed imports, not a claim that dynamic imports or every runtime relationship is statically discoverable. New import direction is specified in P02. Relative imports are shown as written.

| Consumer | Line | Imported module | Names |
|---|---:|---|---|
| `python/_debug_server.py` | 24 | `lsp_common` | `setup_debugpy` |
| `python/frappe_engine/__init__.py` | 3 | `.bench_bridge` | `BenchBridge, BenchBridgeDisabledError, BenchBridgeValidationError` |
| `python/frappe_engine/__init__.py` | 8 | `.bench_graph` | `CacheStore, FrappeEngine, classify_app_kind, discover_bench` |
| `python/frappe_engine/__init__.py` | 9 | `.dep_inspector` | `DepInspector` |
| `python/frappe_engine/__init__.py` | 10 | `.hooks_evaluator` | `HooksCursorContext, evaluate_bench_hooks, evaluate_hooks_text, extract_hooks_cursor_context, get_doctype_hooks` |
| `python/frappe_engine/__init__.py` | 17 | `.signature_help` | `ParsedParam, ParsedSignature, parse_method_signature, resolve_active_parameter, build_signature_payload, format_api_hover_markdown, format_field_hover_markdown` |
| `python/frappe_engine/__init__.py` | 26 | `.js_analyzer` | `JSHoverTarget, extract_js_call_at_position, extract_js_hover_target` |
| `python/frappe_engine/__init__.py` | 27 | `.js_analyzer` | `JSCursorContext, analyze_js, extract_js_cursor_context` |
| `python/frappe_engine/__init__.py` | 28 | `.models` | `CACHE_SCHEMA_VERSION, AppInfo, BenchDiscovery, BenchSnapshot, ClassSymbol, DiagnosticItem, DocTypeField, DocTypeSchema, EffectiveDocType, FrappeCallSite, FunctionSymbol, HookCallSite, HookEntry, HookRegistrationUsage, HookWrapperSpec, JSFileAnalysis, JSFormRegistration, LiveBuffer, MergedHooks, ModuleInfo, OpaqueHookValue, OverrideChain, ParamInfo, PropertyOverride, PythonFileAnalysis, PythonSymbolNode, PythonTreeNode, ReportInfo, SyntaxErrorInfo, TracedHookCallSite, TracedHookInfo, WhitelistedApiInfo, scrub` |
| `python/frappe_engine/__init__.py` | 63 | `.parso_analyzer` | `CallHoverTarget, extract_python_call_hover_target, AttributeCursorContext, CursorCallContext, analyze_python, extract_call_at_position, extract_python_attribute_context` |
| `python/frappe_engine/__init__.py` | 71 | `.registry` | `ArgRole, ArgSpec, FILTER_OPERATORS, RUNTIME_DOC_ATTRS, BASE_DOC_FIELDS, BASELINE_VERSION, CHILD_DOC_FIELDS, CompletionGroup, DEFAULT_REGISTRY, DOCFIELD_MUTABLE_PROPERTIES, DeprecationInfo, DocFieldProperty, DocMethodPatch, DocMethodSpec, EventPatch, EventSpec, FrappeVersion, HookPatch, HookShape, HookSpec, JSArgSpec, JSMethodPatch, JSMethodSpec, JSScope, LAYOUT_FIELD_TYPES, MethodPatch, MethodSpec, PERMISSION_TYPES, PermissionType, QUEUE_NAMES, QueueName, RemovalInfo, STANDARD_DOC_FIELDS, TREE_DOC_FIELDS, VERSION_DELTAS, VersionDelta, VersionedRegistry, build_registry, get_registry, parse_frappe_version` |
| `python/frappe_engine/__init__.py` | 113 | `.schema_compressor` | `compress_doctype_schema` |
| `python/frappe_engine/__init__.py` | 114 | `.schema_merger` | `SchemaMerger` |
| `python/frappe_engine/__init__.py` | 115 | `.semantic_tokens` | `FrappeSemanticTokenizer, SemanticTokenSpan` |
| `python/frappe_engine/__init__.py` | 116 | `.security` | `FileTooLargeError, SensitivePathError, assert_path_allowed, is_sensitive_path, normalize_path, safe_read_text` |
| `python/frappe_engine/__init__.py` | 124 | `.validator` | `FrappeValidator` |
| `python/frappe_engine/bench_bridge.py` | 15 | `.bench_graph` | `FrappeEngine` |
| `python/frappe_engine/bench_graph.py` | 26 | `.diagnostic_cache` | `depend_on` |
| `python/frappe_engine/bench_graph.py` | 27 | `.hook_index` | `FileHooks, HookTraceIndex` |
| `python/frappe_engine/bench_graph.py` | 28 | `.index` | `NameIndex, SnapshotMap, TextIndex` |
| `python/frappe_engine/bench_graph.py` | 29 | `.python_source` | `PythonSource, python_source` |
| `python/frappe_engine/bench_graph.py` | 30 | `.site_context` | `SiteContext, resolve_site_context` |
| `python/frappe_engine/bench_graph.py` | 32 | `.models` | `CACHE_SCHEMA_VERSION, AppInfo, BenchDiscovery, BenchSnapshot, DocTypeField, DocTypeSchema, HookRegistrationUsage, LiveBuffer, ModuleInfo, PythonSymbolNode, PythonTreeNode, ReportInfo, TracedHookCallSite, TracedHookInfo, WhitelistedApiInfo, scrub` |
| `python/frappe_engine/bench_graph.py` | 50 | `.registry` | `DEFAULT_REGISTRY, HookShape, LAYOUT_FIELD_TYPES, VersionedRegistry, get_registry, parse_frappe_version` |
| `python/frappe_engine/bench_graph.py` | 58 | `.security` | `FileTooLargeError, SensitivePathError, assert_path_allowed, is_sensitive_path, normalize_path, safe_read_text, validated_path` |
| `python/frappe_engine/bench_graph.py` | 141 | `.hooks_evaluator` | `_find_hook_line, evaluate_hooks_text` |
| `python/frappe_engine/bench_graph.py` | 2165 | `.hooks_evaluator` | `evaluate_hooks_text` |
| `python/frappe_engine/bench_graph.py` | 2255 | `.hooks_evaluator` | `merge_indexed_hooks` |
| `python/frappe_engine/bench_graph.py` | 2276 | `.dep_inspector` | `DepInspector` |
| `python/frappe_engine/bench_graph.py` | 2379 | `.schema_index` | `EditorSchemas, changed_doctypes` |
| `python/frappe_engine/bench_graph.py` | 2380 | `.schema_merger` | `SchemaMerger` |
| `python/frappe_engine/bench_graph.py` | 2547 | `.parso_analyzer` | `analyze_python` |
| `python/frappe_engine/bench_graph.py` | 2650 | `.dep_inspector` | `DepInspector` |
| `python/frappe_engine/bench_graph.py` | 3000 | `.hooks_evaluator` | `evaluate_bench_hooks, get_doctype_hooks` |
| `python/frappe_engine/bench_graph.py` | 3001 | `.schema_merger` | `SchemaMerger` |
| `python/frappe_engine/bench_graph.py` | 3132 | `.hooks_evaluator` | `evaluate_bench_hooks, get_doctype_hooks` |
| `python/frappe_engine/bench_graph.py` | 3133 | `.js_analyzer` | `analyze_js` |
| `python/frappe_engine/bench_graph.py` | 3134 | `.schema_merger` | `SchemaMerger` |
| `python/frappe_engine/bench_graph.py` | 3366 | `.hooks_evaluator` | `evaluate_bench_hooks, get_doctype_hooks` |
| `python/frappe_engine/bench_graph.py` | 3367 | `.schema_merger` | `SchemaMerger` |
| `python/frappe_engine/dep_inspector.py` | 11 | `.diagnostic_cache` | `depend_on` |
| `python/frappe_engine/dep_inspector.py` | 12 | `.parso_analyzer` | `analyze_python` |
| `python/frappe_engine/dep_inspector.py` | 13 | `.security` | `FileTooLargeError, SensitivePathError, normalize_path, safe_read_text` |
| `python/frappe_engine/dep_inspector.py` | 16 | `.bench_graph` | `FrappeEngine` |
| `python/frappe_engine/dep_inspector.py` | 139 | `.models` | `ClassSymbol, FunctionSymbol, ParamInfo, PythonFileAnalysis` |
| `python/frappe_engine/hook_index.py` | 7 | `.index` | `SnapshotMap` |
| `python/frappe_engine/hook_index.py` | 8 | `.models` | `HookRegistrationUsage, TracedHookCallSite` |
| `python/frappe_engine/hooks_evaluator.py` | 13 | `.models` | `HookEntry, MergedHooks, OpaqueHookValue, OverrideChain` |
| `python/frappe_engine/hooks_evaluator.py` | 19 | `.python_source` | `python_source` |
| `python/frappe_engine/hooks_evaluator.py` | 20 | `.registry` | `DEFAULT_REGISTRY, VersionedRegistry` |
| `python/frappe_engine/hooks_evaluator.py` | 23 | `.bench_graph` | `FrappeEngine` |
| `python/frappe_engine/js_analyzer.py` | 12 | `.models` | `FrappeCallSite, JSFileAnalysis, JSFormRegistration, SyntaxErrorInfo` |
| `python/frappe_engine/js_analyzer.py` | 18 | `.registry` | `ArgRole, DEFAULT_REGISTRY, JSMethodSpec, VersionedRegistry, get_registry` |
| `python/frappe_engine/models.py` | 9 | `.index` | `NameIndex, TextIndex` |
| `python/frappe_engine/models.py` | 12 | `.hook_index` | `HookTraceIndex` |
| `python/frappe_engine/models.py` | 13 | `.schema_index` | `EditorSchemas` |
| `python/frappe_engine/parso_analyzer.py` | 13 | `.models` | `ClassSymbol, FrappeCallSite, FunctionSymbol, HookCallSite, HookWrapperSpec, ParamInfo, PythonFileAnalysis` |
| `python/frappe_engine/parso_analyzer.py` | 22 | `.python_source` | `Bindings, PythonSource, dotted_head, import_paths, python_source` |
| `python/frappe_engine/parso_analyzer.py` | 23 | `.registry` | `ArgRole, DEFAULT_REGISTRY, VersionedRegistry` |
| `python/frappe_engine/python_source.py` | 16 | `.models` | `PythonFileAnalysis, SyntaxErrorInfo` |
| `python/frappe_engine/registry/__init__.py` | 5 | `.constants` | `FILTER_OPERATORS, RUNTIME_DOC_ATTRS, BASE_DOC_FIELDS, CHILD_DOC_FIELDS, DEFAULT_REGISTRY_FLAGS, DOCFIELD_MUTABLE_PROPERTIES, ENQUEUE_FRAMEWORK_KWARGS, KWARG_COMPLETION_META, LAYOUT_FIELD_TYPES, PERMISSION_TYPES, QUEUE_NAMES, STANDARD_DOC_FIELDS, TREE_DOC_FIELDS` |
| `python/frappe_engine/registry/__init__.py` | 20 | `.resolver` | `VersionedRegistry, build_registry, get_registry` |
| `python/frappe_engine/registry/__init__.py` | 21 | `.types` | `UNSET, ArgRole, ArgSpec, CompletionGroup, DeprecationInfo, DocFieldProperty, DocMethodPatch, DocMethodSpec, EventPatch, EventSpec, FrappeVersion, HookPatch, HookShape, HookSpec, JSArgSpec, JSMethodPatch, JSMethodSpec, JSScope, MethodPatch, MethodSpec, PermissionType, QueueName, RemovalInfo, VersionDelta, parse_frappe_version` |
| `python/frappe_engine/registry/__init__.py` | 48 | `.versions` | `BASELINE_VERSION, VERSION_DELTAS` |
| `python/frappe_engine/registry/constants.py` | 7 | `.types` | `DocFieldProperty, PermissionType, QueueName` |
| `python/frappe_engine/registry/hooks.py` | 5 | `.types` | `DeprecationInfo, EventSpec, HookShape, HookSpec` |
| `python/frappe_engine/registry/js_apis.py` | 5 | `.types` | `ArgRole, EventSpec, JSArgSpec, JSMethodSpec, JSScope` |
| `python/frappe_engine/registry/py_client_perms.py` | 5 | `.types` | `ArgRole, ArgSpec, CompletionGroup, DeprecationInfo, MethodSpec` |
| `python/frappe_engine/registry/py_core.py` | 5 | `.constants` | `ENQUEUE_FRAMEWORK_KWARGS` |
| `python/frappe_engine/registry/py_core.py` | 6 | `.types` | `ArgRole, ArgSpec, CompletionGroup, DeprecationInfo, MethodSpec` |
| `python/frappe_engine/registry/py_db.py` | 5 | `.types` | `ArgRole, ArgSpec, CompletionGroup, MethodSpec` |
| `python/frappe_engine/registry/py_doc.py` | 5 | `.types` | `ArgRole, ArgSpec, DocMethodSpec` |
| `python/frappe_engine/registry/py_runtime_utils.py` | 5 | `.types` | `ArgRole, ArgSpec, CompletionGroup, MethodSpec` |
| `python/frappe_engine/registry/resolver.py` | 12 | `.constants` | `DEFAULT_REGISTRY_FLAGS, KWARG_COMPLETION_META` |
| `python/frappe_engine/registry/resolver.py` | 13 | `.hooks` | `DOC_EVENT_CATALOG, HOOK_SPEC_LIST, SCHEDULER_EVENT_CATALOG` |
| `python/frappe_engine/registry/resolver.py` | 14 | `.js_apis` | `JS_LIFECYCLE_EVENT_SPECS, JS_METHOD_SPECS` |
| `python/frappe_engine/registry/resolver.py` | 15 | `.py_client_perms` | `PY_CLIENT_PERMS_METHOD_SPECS` |
| `python/frappe_engine/registry/resolver.py` | 16 | `.py_core` | `PY_CORE_METHOD_SPECS` |
| `python/frappe_engine/registry/resolver.py` | 17 | `.py_db` | `PY_DB_METHOD_SPECS` |
| `python/frappe_engine/registry/resolver.py` | 18 | `.py_doc` | `DOC_METHOD_SPECS` |
| `python/frappe_engine/registry/resolver.py` | 19 | `.py_runtime_utils` | `PY_RUNTIME_UTILS_METHOD_SPECS` |
| `python/frappe_engine/registry/resolver.py` | 20 | `.types` | `UNSET, ArgRole, CompletionGroup, DeprecationInfo, DocMethodPatch, DocMethodSpec, EventPatch, EventSpec, FrappeVersion, HookPatch, HookShape, HookSpec, JSMethodPatch, JSMethodSpec, JSScope, MethodPatch, MethodSpec, RemovalInfo, VersionDelta, parse_frappe_version` |
| `python/frappe_engine/registry/resolver.py` | 42 | `.versions` | `BASELINE_VERSION, VERSION_DELTAS` |
| `python/frappe_engine/registry/versions/__init__.py` | 10 | `..types` | `VersionDelta` |
| `python/frappe_engine/registry/versions/_template.py` | 10 | `..types` | `ArgRole, ArgSpec, CompletionGroup, DeprecationInfo, EventPatch, EventSpec, HookPatch, HookShape, HookSpec, JSMethodPatch, MethodPatch, MethodSpec, RemovalInfo, VersionDelta` |
| `python/frappe_engine/schema_compressor.py` | 7 | `.models` | `DocTypeField, EffectiveDocType` |
| `python/frappe_engine/schema_compressor.py` | 8 | `.registry` | `LAYOUT_FIELD_TYPES` |
| `python/frappe_engine/schema_index.py` | 10 | `.index` | `SnapshotMap` |
| `python/frappe_engine/schema_index.py` | 11 | `.models` | `EffectiveDocType` |
| `python/frappe_engine/schema_merger.py` | 11 | `.dep_inspector` | `DepInspector` |
| `python/frappe_engine/schema_merger.py` | 12 | `.diagnostic_cache` | `depend_on` |
| `python/frappe_engine/schema_merger.py` | 13 | `.hooks_evaluator` | `evaluate_bench_hooks` |
| `python/frappe_engine/schema_merger.py` | 14 | `.models` | `DocTypeField, EffectiveDocType, MergedHooks, PropertyOverride, scrub` |
| `python/frappe_engine/schema_merger.py` | 21 | `.parso_analyzer` | `analyze_python` |
| `python/frappe_engine/schema_merger.py` | 22 | `.security` | `FileTooLargeError, SensitivePathError, normalize_path` |
| `python/frappe_engine/schema_merger.py` | 25 | `.bench_graph` | `FrappeEngine` |
| `python/frappe_engine/semantic_tokens.py` | 16 | `.dep_inspector` | `DepInspector` |
| `python/frappe_engine/semantic_tokens.py` | 17 | `.js_analyzer` | `scan_js` |
| `python/frappe_engine/semantic_tokens.py` | 18 | `.parso_analyzer` | `_extract_decorators, _extract_list_elements, _extract_trailer_args, call_parts, dict_entries, doctype_node, method_class, expression_members, query_table_type, table_argument, filter_nodes, string_nodes, _safe_string_literal` |
| `python/frappe_engine/semantic_tokens.py` | 33 | `.python_source` | `dotted_head, python_source` |
| `python/frappe_engine/semantic_tokens.py` | 34 | `.registry` | `ArgRole, CHILD_DOC_FIELDS, HookShape, LAYOUT_FIELD_TYPES, STANDARD_DOC_FIELDS, TREE_DOC_FIELDS` |
| `python/frappe_engine/semantic_tokens.py` | 42 | `.schema_merger` | `SchemaMerger` |
| `python/frappe_engine/semantic_tokens.py` | 43 | `.security` | `FileTooLargeError, SensitivePathError, is_sensitive_path` |
| `python/frappe_engine/semantic_tokens.py` | 46 | `.bench_graph` | `FrappeEngine` |
| `python/frappe_engine/site_context.py` | 55 | `.security` | `safe_read_text` |
| `python/frappe_engine/validator.py` | 12 | `.dep_inspector` | `DepInspector` |
| `python/frappe_engine/validator.py` | 13 | `.hooks_evaluator` | `evaluate_bench_hooks, evaluate_hooks_text` |
| `python/frappe_engine/validator.py` | 14 | `.js_analyzer` | `analyze_js` |
| `python/frappe_engine/validator.py` | 15 | `.models` | `DiagnosticItem, FrappeCallSite, MergedHooks` |
| `python/frappe_engine/validator.py` | 16 | `.parso_analyzer` | `analyze_python` |
| `python/frappe_engine/validator.py` | 17 | `.python_source` | `python_source` |
| `python/frappe_engine/validator.py` | 18 | `.registry` | `CHILD_DOC_FIELDS, RUNTIME_DOC_ATTRS, HookShape, STANDARD_DOC_FIELDS, TREE_DOC_FIELDS` |
| `python/frappe_engine/validator.py` | 25 | `.schema_merger` | `SchemaMerger` |
| `python/frappe_engine/validator.py` | 26 | `.diagnostic_cache` | `depend_on` |
| `python/frappe_engine/validator.py` | 27 | `.security` | `FileTooLargeError, SensitivePathError, is_sensitive_path, normalize_path` |
| `python/frappe_engine/validator.py` | 30 | `.bench_graph` | `FrappeEngine` |
| `python/frappe_vscode/__init__.py` | 3 | `frappe_engine` | `CompletionGroup, DepInspector` |
| `python/frappe_vscode/__init__.py` | 4 | `frappe_vscode.doc_type_helpers` | `FunctionCallRouter` |
| `python/frappe_vscode/__init__.py` | 5 | `frappe_vscode.frappe_parser` | `FrappeParser` |
| `python/frappe_vscode/__init__.py` | 6 | `frappe_vscode.handlers.suggestion_handlers.get_list_suggestion_handler` | `GetListSuggestionHandler` |
| `python/frappe_vscode/__init__.py` | 9 | `frappe_vscode.handlers.suggestion_handlers.query_builder.doc_type_handler` | `QueryBuilderDocTypeSuggestionHandler` |
| `python/frappe_vscode/doc_type_helpers.py` | 12 | `frappe_engine` | `CompletionGroup, CursorCallContext, extract_call_at_position` |
| `python/frappe_vscode/doc_type_helpers.py` | 13 | `frappe_vscode.frappe_parser` | `FrappeParser` |
| `python/frappe_vscode/doc_type_helpers.py` | 14 | `frappe_vscode.handlers.base_function_suggestion_handler` | `FunctionSuggestionsHandler` |
| `python/frappe_vscode/doc_type_helpers.py` | 17 | `frappe_vscode.models.function_details` | `FunctionArgument, FunctionDetails` |
| `python/frappe_vscode/doc_type_helpers.py` | 20 | `frappe_engine` | `FrappeEngine, VersionedRegistry` |
| `python/frappe_vscode/doc_type_helpers.py` | 77 | `frappe_vscode` | `ROUTER` |
| `python/frappe_vscode/frappe_parser.py` | 13 | `frappe_engine` | `BenchSnapshot, FrappeEngine, SchemaMerger, classify_app_kind` |
| `python/frappe_vscode/frappe_parser.py` | 14 | `frappe_engine.registry` | `LAYOUT_FIELD_TYPES` |
| `python/frappe_vscode/frappe_parser.py` | 15 | `frappe_vscode.models.frappe_app` | `FrappeApp, FrappeDocType, FrappeDocTypeField, FrappeHook, FrappeHookCallSite, FrappeHookUsage, FrappeModule, FrappeReport` |
| `python/frappe_vscode/handlers/base_function_suggestion_handler.py` | 1 | `frappe_vscode.frappe_parser` | `FrappeParser` |
| `python/frappe_vscode/handlers/base_function_suggestion_handler.py` | 2 | `frappe_vscode.models.function_details` | `FunctionDetails` |
| `python/frappe_vscode/handlers/suggestion_handlers/get_list_suggestion_handler.py` | 7 | `frappe_engine.signature_help` | `parse_method_signature` |
| `python/frappe_vscode/handlers/suggestion_handlers/get_list_suggestion_handler.py` | 10 | `frappe_engine` | `CursorCallContext, SchemaMerger` |
| `python/frappe_vscode/handlers/suggestion_handlers/get_list_suggestion_handler.py` | 11 | `frappe_engine.registry` | `ArgRole, FILTER_OPERATORS, LAYOUT_FIELD_TYPES, PERMISSION_TYPES, QUEUE_NAMES` |
| `python/frappe_vscode/handlers/suggestion_handlers/get_list_suggestion_handler.py` | 18 | `frappe_vscode.frappe_parser` | `FrappeParser` |
| `python/frappe_vscode/handlers/suggestion_handlers/get_list_suggestion_handler.py` | 19 | `frappe_vscode.handlers.base_function_suggestion_handler` | `FunctionSuggestionsHandler` |
| `python/frappe_vscode/handlers/suggestion_handlers/get_list_suggestion_handler.py` | 22 | `frappe_vscode.models.function_details` | `FunctionDetails` |
| `python/frappe_vscode/handlers/suggestion_handlers/get_list_suggestion_handler.py` | 23 | `frappe_vscode.utils` | `get_default_doc_fields, get_doc_type_suggestions` |
| `python/frappe_vscode/handlers/suggestion_handlers/query_builder/doc_type_handler.py` | 7 | `frappe_engine` | `CursorCallContext` |
| `python/frappe_vscode/handlers/suggestion_handlers/query_builder/doc_type_handler.py` | 8 | `frappe_engine.registry` | `ArgRole` |
| `python/frappe_vscode/handlers/suggestion_handlers/query_builder/doc_type_handler.py` | 9 | `frappe_vscode.handlers.base_function_suggestion_handler` | `FunctionSuggestionsHandler` |
| `python/frappe_vscode/handlers/suggestion_handlers/query_builder/doc_type_handler.py` | 12 | `frappe_vscode.models.function_details` | `FunctionDetails` |
| `python/frappe_vscode/handlers/suggestion_handlers/query_builder/doc_type_handler.py` | 13 | `frappe_vscode.utils` | `get_doc_type_suggestions` |
| `python/frappe_vscode/utils.py` | 2 | `frappe_vscode.frappe_parser` | `FrappeParser` |
| `python/frappe_vscode/utils.py` | 64 | `frappe_engine.registry` | `BASE_DOC_FIELDS, CHILD_DOC_FIELDS` |
| `python/lsp_common/__init__.py` | 5 | `.debug` | `setup_debugpy` |
| `python/lsp_common/__init__.py` | 6 | `.paths` | `CWD_LOCK, SERVER_CWD, PythonFileKind, as_list, classify_python_file, get_extensions_dir, get_relative_path, get_sys_config_paths, is_current_interpreter, is_match, is_same_path, normalize_path, reset_caches, sanitize_path_for_name_max` |
| `python/lsp_common/__init__.py` | 22 | `.process_runner` | `resolve_bundle_path, update_environ_path, update_sys_path` |
| `python/lsp_common/__init__.py` | 27 | `.server` | `ToolServer, ToolServerConfig` |
| `python/lsp_common/_routing.py` | 15 | `.` | `_settings` |
| `python/lsp_common/_routing.py` | 18 | `.server` | `ToolServer` |
| `python/lsp_common/_settings.py` | 11 | `.server` | `ToolServerConfig` |
| `python/lsp_common/debug.py` | 10 | `.process_runner` | `update_sys_path` |
| `python/lsp_common/server.py` | 20 | `.` | `_routing, _settings` |
| `python/lsp_common/server.py` | 21 | `.paths` | `normalize_path` |
| `python/lsp_server.py` | 38 | `lsp_common` | `ToolServer, ToolServerConfig, resolve_bundle_path` |
| `python/lsp_server.py` | 45 | `frappe_engine` | `FrappeSemanticTokenizer, FrappeValidator, SchemaMerger, analyze_python, evaluate_bench_hooks, extract_call_at_position, extract_hooks_cursor_context, extract_js_cursor_context, extract_python_attribute_context, get_doctype_hooks` |
| `python/lsp_server.py` | 57 | `frappe_engine.diagnostic_cache` | `collect_inputs, input_signature` |
| `python/lsp_server.py` | 58 | `frappe_engine.models` | `BenchSnapshot, DiagnosticItem` |
| `python/lsp_server.py` | 59 | `frappe_engine.site_context` | `SiteContext` |
| `python/lsp_server.py` | 60 | `frappe_engine.schema_index` | `changed_doctypes` |
| `python/lsp_server.py` | 61 | `frappe_engine.js_analyzer` | `JSScan, extract_js_call_at_position, extract_js_hover_target, scan_js, use_js_scan` |
| `python/lsp_server.py` | 62 | `frappe_engine.parso_analyzer` | `extract_python_call_hover_target` |
| `python/lsp_server.py` | 63 | `frappe_engine.signature_help` | `build_signature_payload, format_api_hover_markdown, format_field_hover_markdown` |
| `python/lsp_server.py` | 64 | `frappe_engine.registry` | `ArgRole, DOCFIELD_MUTABLE_PROPERTIES, LAYOUT_FIELD_TYPES` |
| `python/lsp_server.py` | 69 | `frappe_engine.python_source` | `python_source` |
| `python/lsp_server.py` | 70 | `frappe_engine.security` | `is_sensitive_path, FileTooLargeError, SensitivePathError, assert_path_allowed, normalize_path` |
| `python/lsp_server.py` | 77 | `frappe_vscode` | `DEP_INSPECTOR, FRAPPE_PARSER` |
| `python/lsp_server.py` | 78 | `frappe_vscode.utils` | `get_default_doc_fields, get_doc_type_suggestions` |
| `python/lsp_server.py` | 79 | `mcp_protocol` | `McpProtocolRouter` |
| `python/lsp_server.py` | 80 | `mcp_server` | `EmbeddedMcpHttpServer` |
| `python/lsp_server.py` | 1064 | `frappe_vscode` | `ROUTER` |
| `python/lsp_server.py` | 1065 | `frappe_vscode.doc_type_helpers` | `getFunctionDetails` |
| `python/mcp_protocol.py` | 14 | `frappe_engine` | `BenchBridge, DepInspector, FrappeEngine, FrappeValidator, SchemaMerger, analyze_js, analyze_python, compress_doctype_schema, evaluate_bench_hooks, get_doctype_hooks` |
| `python/mcp_protocol.py` | 26 | `frappe_engine.security` | `FileTooLargeError, SensitivePathError` |
| `python/mcp_server.py` | 14 | `mcp_protocol` | `SUPPORTED_PROTOCOL_VERSIONS, McpProtocolRouter` |
| `python/mcp_stdio.py` | 26 | `frappe_engine` | `FrappeEngine` |
| `python/mcp_stdio.py` | 27 | `mcp_protocol` | `McpProtocolRouter` |

#### 3. Exact source reference inventory

These line references supplement the AST graph with uses of the moved contracts, LSP functions and MCP tool. They are baseline locations only; implementing agent must recheck after each approved migration.

```text
python/frappe_engine/schema_merger.py:12:from .diagnostic_cache import depend_on
python/frappe_engine/models.py:644:class DiagnosticItem:
python/frappe_engine/bench_graph.py:26:from .diagnostic_cache import depend_on
python/frappe_engine/bench_graph.py:2974:    def parse_patches_txt(self, app_name: str) -> set[str]:
python/frappe_engine/__init__.py:34:    DiagnosticItem,
python/frappe_engine/__init__.py:124:from .validator import FrappeValidator
python/frappe_engine/__init__.py:192:    "DiagnosticItem",
python/frappe_engine/__init__.py:200:    "FrappeValidator",
python/frappe_engine/validator.py:15:from .models import DiagnosticItem, FrappeCallSite, MergedHooks
python/frappe_engine/validator.py:26:from .diagnostic_cache import depend_on
python/frappe_engine/validator.py:38:class FrappeValidator:
python/frappe_engine/validator.py:61:    def validate_file(self, file_path: str) -> list[DiagnosticItem]:
python/frappe_engine/validator.py:66:                DiagnosticItem(
python/frappe_engine/validator.py:82:                DiagnosticItem(
python/frappe_engine/validator.py:95:                DiagnosticItem(
python/frappe_engine/validator.py:125:    ) -> list[DiagnosticItem]:
python/frappe_engine/validator.py:127:        diagnostics: list[DiagnosticItem] = []
python/frappe_engine/validator.py:144:        code: str, diagnostics: list[DiagnosticItem]
python/frappe_engine/validator.py:145:    ) -> list[DiagnosticItem]:
python/frappe_engine/validator.py:165:        filtered: list[DiagnosticItem] = []
python/frappe_engine/validator.py:177:        self, file_path: str, diagnostics: list[DiagnosticItem]
python/frappe_engine/validator.py:192:                        DiagnosticItem(
python/frappe_engine/validator.py:210:        self, code: str, file_path: str, diagnostics: list[DiagnosticItem]
python/frappe_engine/validator.py:216:                DiagnosticItem(
python/frappe_engine/validator.py:233:        diagnostics: list[DiagnosticItem],
python/frappe_engine/validator.py:239:                DiagnosticItem(
python/frappe_engine/validator.py:257:                    DiagnosticItem(
python/frappe_engine/validator.py:274:                    DiagnosticItem(
python/frappe_engine/validator.py:299:                    DiagnosticItem(
python/frappe_engine/validator.py:338:        diagnostics: list[DiagnosticItem],
python/frappe_engine/validator.py:350:                    DiagnosticItem(
python/frappe_engine/validator.py:369:                DiagnosticItem(
python/frappe_engine/validator.py:403:                DiagnosticItem(
python/frappe_engine/validator.py:423:        diagnostics: list[DiagnosticItem],
python/frappe_engine/validator.py:431:                DiagnosticItem(
python/frappe_engine/validator.py:519:        diagnostics: list[DiagnosticItem],
python/frappe_engine/validator.py:532:                DiagnosticItem(
python/frappe_engine/validator.py:550:                    DiagnosticItem(
python/frappe_engine/validator.py:575:                    DiagnosticItem(
python/frappe_engine/validator.py:598:                            DiagnosticItem(
python/frappe_engine/validator.py:619:                    DiagnosticItem(
python/frappe_engine/validator.py:643:                    DiagnosticItem(
python/frappe_engine/validator.py:692:                            DiagnosticItem(
python/frappe_engine/validator.py:714:                        DiagnosticItem(
python/frappe_engine/validator.py:732:        self, file_path: str, analysis: Any, diagnostics: list[DiagnosticItem]
python/frappe_engine/validator.py:754:            registered = self.engine.parse_patches_txt(app_name)
python/frappe_engine/validator.py:757:                    DiagnosticItem(
python/frappe_engine/validator.py:772:        self, code: str, file_path: str, diagnostics: list[DiagnosticItem]
python/frappe_engine/validator.py:855:                    DiagnosticItem(
python/frappe_engine/validator.py:881:                    DiagnosticItem(
python/frappe_engine/validator.py:908:                DiagnosticItem(
python/frappe_engine/validator.py:962:                                        DiagnosticItem(
python/frappe_engine/validator.py:987:                                        DiagnosticItem(
python/frappe_engine/validator.py:1011:                                            DiagnosticItem(
python/frappe_engine/validator.py:1069:                                DiagnosticItem(
python/frappe_engine/validator.py:1094:                                DiagnosticItem(
python/frappe_engine/validator.py:1131:                        DiagnosticItem(
python/frappe_engine/validator.py:1154:                    DiagnosticItem(
python/frappe_engine/validator.py:1169:                    DiagnosticItem(
python/frappe_engine/validator.py:1198:                        DiagnosticItem(
python/frappe_engine/validator.py:1213:                DiagnosticItem(
python/frappe_engine/dep_inspector.py:11:from .diagnostic_cache import depend_on
python/mcp_protocol.py:18:    FrappeValidator,
python/mcp_protocol.py:117:        self._cached_services: tuple[Any, DepInspector, SchemaMerger, FrappeValidator] | None = None
python/mcp_protocol.py:140:            validator = FrappeValidator(
python/lsp_server.py:47:    FrappeValidator,
python/lsp_server.py:57:from frappe_engine.diagnostic_cache import collect_inputs, input_signature
python/lsp_server.py:58:from frappe_engine.models import BenchSnapshot, DiagnosticItem
python/lsp_server.py:128:_DISK_DIAGNOSTICS: dict[str, dict[str, Any]] = {}
python/lsp_server.py:129:_DIAGNOSTIC_DEPENDENTS: dict[tuple[str, str], set[str]] = {}
python/lsp_server.py:130:_EDITOR_DEPENDENTS: dict[tuple[str, str], set[str]] = {}
python/lsp_server.py:263:def _validate_diagnostics(fs_path: str, doc: _DocSnapshot | None = None) -> list[DiagnosticItem]:
python/lsp_server.py:265:    validator = FrappeValidator(
python/lsp_server.py:281:def _format_diagnostics(items: list[DiagnosticItem]) -> list[lsp.Diagnostic]:
python/lsp_server.py:313:    old = _DISK_DIAGNOSTICS.pop(path, None)
python/lsp_server.py:317:            paths = _DIAGNOSTIC_DEPENDENTS.get(key)
python/lsp_server.py:321:                    _DIAGNOSTIC_DEPENDENTS.pop(key, None)
python/lsp_server.py:326:    _DISK_DIAGNOSTICS[path] = entry
python/lsp_server.py:328:        _DIAGNOSTIC_DEPENDENTS.setdefault((kind, name), set()).add(path)
python/lsp_server.py:342:            return _format_diagnostics([DiagnosticItem(**item) for item in cached["items"]]), None
python/lsp_server.py:383:            _editor_request, _compute_diagnostics, fs_path, doc, _DISK_DIAGNOSTICS.get(key),
python/lsp_server.py:539:        paths = _EDITOR_DEPENDENTS[key]
python/lsp_server.py:542:            _EDITOR_DEPENDENTS.pop(key)
python/lsp_server.py:546:            _EDITOR_DEPENDENTS.setdefault(key, set()).add(uri)
python/lsp_server.py:581:        disk.update(_DIAGNOSTIC_DEPENDENTS.get(key, ()))
python/lsp_server.py:582:        open_uris.update(_EDITOR_DEPENDENTS.get(key, ()))
python/lsp_server.py:1722:def _compute_code_actions(
python/lsp_server.py:1965:    return await asyncio.to_thread(_editor_request, _compute_code_actions, params, doc) if doc is not None else []
python/lsp_server.py:2288:        _DISK_DIAGNOSTICS.clear()
python/lsp_server.py:2289:        _DIAGNOSTIC_DEPENDENTS.clear()
python/tests/test_versioned_registry.py:35:    FrappeValidator,
python/tests/test_versioned_registry.py:492:                validator = FrappeValidator(engine)
python/tests/test_versioned_registry.py:576:                validator = FrappeValidator(engine)
python/tests/test_versioned_registry.py:717:        validator = FrappeValidator(self.engine)
python/tests/test_versioned_registry.py:744:        return uri, lsp_diags, self.lsp_server._compute_code_actions(params, snap_doc)  # pylint: disable=protected-access
python/tests/test_versioned_registry.py:765:        validator = FrappeValidator(self.engine)
python/tests/test_versioned_registry.py:859:        validator = FrappeValidator(self.engine)
python/tests/test_versioned_registry.py:1101:        self.assertEqual(FrappeValidator(self.engine).validate_snippet(fixed, "python"), [])
python/tests/test_versioned_registry.py:1165:        self.assertEqual(FrappeValidator(self.engine).validate_snippet(suppressed, "python"), [])
python/tests/test_versioned_registry.py:1168:        validator = FrappeValidator(self.engine)
python/tests/test_versioned_registry.py:1255:        validator = FrappeValidator(self.engine)
python/tests/test_bench_engine.py:583:        from frappe_engine.models import DiagnosticItem
python/tests/test_bench_engine.py:595:                    item = DiagnosticItem(
python/tests/test_bench_engine.py:741:                self.assertIn("my_app.patches.v1_0.init_data", engine.parse_patches_txt("my_app"))
python/tests/test_schema_and_validator.py:21:    FrappeValidator,
python/tests/test_schema_and_validator.py:278:                validator = FrappeValidator(engine)
python/tests/test_schema_and_validator.py:363:                validator = FrappeValidator(engine)
python/tests/test_schema_and_validator.py:458:                validator = FrappeValidator(engine)
python/tests/test_schema_and_validator.py:512:                validator = FrappeValidator(engine)
python/tests/test_registry_python_tree_and_hooks.py:25:    FrappeValidator,
python/tests/test_registry_python_tree_and_hooks.py:164:                validator = FrappeValidator(engine)
python/tests/test_registry_python_tree_and_hooks.py:273:                validator = FrappeValidator(engine)
python/tests/test_semantic_tokens.py:33:from frappe_engine.validator import FrappeValidator
python/tests/test_semantic_tokens.py:151:        errors = FrappeValidator(self.engine).validate_file(str(self.path))
python/tests/test_semantic_tokens.py:246:            FrappeValidator(self.engine).validate_file(path)
python/tests/test_semantic_tokens.py:257:            FrappeValidator(self.engine).validate_file(path)
python/tests/test_semantic_tokens.py:301:            errors = FrappeValidator(self.engine).validate_file(path)
python/tests/test_semantic_tokens.py:324:        self.assertFalse(FrappeValidator(self.engine).validate_snippet(js, "javascript"))
python/tests/test_semantic_tokens.py:363:        errors = FrappeValidator(self.engine).validate_snippet(js, "javascript")
python/tests/test_static_analysis.py:26:    FrappeValidator,
python/tests/test_static_analysis.py:93:        validator = FrappeValidator(FrappeEngine())
```

#### 4. Existing test inventory and disposition

Keep mixed regression suites in their original paths; do not move an entire suite merely because it contains some diagnostics. Existing import bootstraps calculate parent directories, so moving tests blindly breaks setup. Update old imports/IDs and intentional behavior assertions in place. New focused diagnostic tests live in `python/tests/diagnostics/`; use shared test bootstrap, no duplicate bench fixture trees unless independent cases require them. Existing `unittest` and pytest discovery remain supported. Extract only genuinely diagnostic-only tests when P21 identifies concrete fixture ownership; P02 does not authorize deleting coverage.

| Existing test source | Line | Test | Matched contract / ID family |
|---|---:|---|---|
| `python/tests/test_bench_engine.py` | 536 | `test_prepared_schema_graph_and_diagnostics_survive_unchanged_reads` | `_compute_diagnostics, _validate_diagnostics` |
| `python/tests/test_bench_engine.py` | 578 | `test_diagnostics_refresh_old_syntax_results_from_sqlite` | `DiagnosticItem, FRAPPE_SYNTAX, _compute_diagnostics` |
| `python/tests/test_bench_engine.py` | 690 | `test_sqlite_v2_python_index_sites_patches_and_doctype_graph` | `parse_patches_txt` |
| `python/tests/test_mcp_server.py` | 101 | `test_streamable_http_security_sessions_and_all_capabilities` | `FRAPPE_UNKNOWN, validate_frappe_file` |
| `python/tests/test_registry_python_tree_and_hooks.py` | 127 | `test_registry_method_specs_drive_analyzer_validator_router_and_tokens` | `FRAPPE_UNKNOWN, FrappeValidator` |
| `python/tests/test_registry_python_tree_and_hooks.py` | 269 | `test_hooks_validation_unknown_hook_events_scheduler_class_callable_and_assets` | `FRAPPE_BROKEN, FRAPPE_UNKNOWN, FrappeValidator` |
| `python/tests/test_schema_and_validator.py` | 234 | `test_validator_rules_and_false_positive_guards` | `FRAPPE_BROKEN, FRAPPE_COMMIT, FRAPPE_CORE, FRAPPE_DEPRECATED, FRAPPE_SECURITY, FRAPPE_UNKNOWN, FRAPPE_UNSAFE, FrappeValidator` |
| `python/tests/test_schema_and_validator.py` | 327 | `test_property_setter_allowlist_and_call_enqueue_validation` | `FRAPPE_UNKNOWN, FrappeValidator` |
| `python/tests/test_schema_and_validator.py` | 424 | `test_validator_nested_filters_doctype_column_and_hooks_keys` | `FRAPPE_BROKEN, FRAPPE_UNKNOWN, FrappeValidator` |
| `python/tests/test_schema_and_validator.py` | 477 | `test_n_plus_one_unregistered_patch_suppression_and_js_call_checks` | `FRAPPE_MISSING, FRAPPE_NOT_WHITELISTED, FRAPPE_N_PLUS, FRAPPE_UNKNOWN, FRAPPE_UNREGISTERED, FrappeValidator` |
| `python/tests/test_semantic_tokens.py` | 127 | `test_aliases_and_literals_across_features` | `FRAPPE_UNKNOWN, FrappeValidator` |
| `python/tests/test_semantic_tokens.py` | 229 | `test_one_parse_per_live_revision` | `FrappeValidator` |
| `python/tests/test_semantic_tokens.py` | 283 | `test_js_shared_scan_and_scoped_values` | `FRAPPE_UNKNOWN, FrappeValidator` |
| `python/tests/test_semantic_tokens.py` | 310 | `test_js_arrow_shadowing_and_filter_values` | `FrappeValidator` |
| `python/tests/test_semantic_tokens.py` | 328 | `test_form_fields_and_trigger_events` | `FRAPPE_UNKNOWN, FrappeValidator` |
| `python/tests/test_server.py` | 49 | `test_lsp_handshake_completion_and_diagnostics` | `FRAPPE_N_PLUS, FRAPPE_UNKNOWN` |
| `python/tests/test_static_analysis.py` | 87 | `test_python_syntax_diagnostics_accept_type_aliases_in_init` | `FRAPPE_SYNTAX, FrappeValidator` |
| `python/tests/test_versioned_registry.py` | 485 | `test_v16_diagnostics_deprecated_kwarg_hook_and_non_single_doctype` | `FRAPPE_DEPRECATED, FRAPPE_NON_SINGLE, FrappeValidator` |
| `python/tests/test_versioned_registry.py` | 542 | `test_custom_version_delta_triggers_unavailable_diagnostics_and_overrides` | `FRAPPE_UNAVAILABLE, FrappeValidator` |
| `python/tests/test_versioned_registry.py` | 746 | `test_controller_event_child_tokens_and_versioned_document_methods` | `FRAPPE_DEPRECATED, FRAPPE_UNAVAILABLE, FrappeValidator` |
| `python/tests/test_versioned_registry.py` | 846 | `test_document_diagnostics_and_false_positive_guards` | `FRAPPE_INVALID, FRAPPE_UNKNOWN, FrappeValidator` |
| `python/tests/test_versioned_registry.py` | 1082 | `test_quick_fixes_for_deprecated_kwarg_hook_api_unavailable_and_cur_frm` | `FRAPPE_DEPRECATED, FRAPPE_UNAVAILABLE, FrappeValidator` |
| `python/tests/test_versioned_registry.py` | 1167 | `test_edge_cases_aliases_dynamic_args_immutability_malformed_versions_and_settings` | `FRAPPE_DEPRECATED, FRAPPE_UNAVAILABLE, FRAPPE_UNKNOWN, FrappeValidator` |
| `python/tests/test_versioned_registry.py` | 1247 | `test_older_unregistered_version_clamps_gracefully_without_future_deprecation_noise` | `FRAPPE_DEPRECATED, FrappeValidator` |

This is a conservative static reference inventory, not the complete semantic test coverage. Tests using helper indirection may not appear above; preserve entire suites and run the full suite at integration gates.

| Existing suite | Required migration/regression |
|---|---|
| `test_schema_and_validator.py` | Update diagnostic assertions; retain schema compression, custom fields and merge cache tests. |
| `test_registry_python_tree_and_hooks.py` | Update hook/registry diagnostic expectations; distinguish policy diagnostics from valid target resolution. |
| `test_versioned_registry.py` | Migrate `_compute_code_actions` helper callers, validation assertions and suppression; retain API version, signature, hover and completion behavior. |
| `test_bench_engine.py` | Update cached DiagnosticItem deserialization and structured patches result; retain SQLite/index/schema tests. |
| `test_semantic_tokens.py` | Update validator imports only as needed; retain shared parse-count, scope and token assertions. |
| `test_static_analysis.py` | Update validator and syntax cases; preserve static analysis and hook safety. |
| `test_server.py` | Update end-to-end diagnostics expectation and patch lifecycle tests; retain handshake and completion. |
| `test_mcp_server.py` | Update validation result and error schema; preserve HTTP/stdio/session security. |
| `test_skills_and_packaging.py` | Add checks for new runtime modules and exclusion of requirements, audit/plan files, test fixtures. |
| `typescript/test/diagnostics.test.ts` (new) | Settings and patch-selector tests; command confirmation only if approved. |

Parent P02


### Additional implementation and test paths

| Path | Narrow responsibility |
|---|---|
| `python/tests/diagnostics/test_spans.py` | Original named infrastructure assertion test_astral_crlf_utf8_utf16_roundtrip; exact source oracle, test-only.; Original named infrastructure assertion test_empty_eof_and_trailing_newline; exact source oracle, test-only.; Original named infrastructure assertion test_multiline_span_preserves_raw_text; exact source oracle, test-only.; Original named infrastructure assertion test_combining_mark_tab_and_lone_cr; exact source oracle, test-only.; Original named infrastructure assertion test_invalid_span_never_clamped; exact source oracle, test-only.; Original named infrastructure assertion test_unpaired_surrogate_rejected; exact source oracle, test-only. |

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_engine/__init__.py | MODIFY | C05 | Remove old diagnostic imports and __all__ entries; consumers use new owning modules directly. | Use for this task only |
| python/frappe_engine/bench_graph.py | SCOPED SHARED | C05 | dependency import move only | Use for this task only |
| python/frappe_engine/dep_inspector.py | SCOPED SHARED | C07 | dependency import cutover only | Use for this task only |
| python/frappe_engine/dependency_tracking.py | CREATE | C04 | Replace corresponding old path; no compatibility alias. | Use for this task only |
| python/frappe_engine/diagnostic_cache.py | MOVE/REWRITE | C04 | python/frappe_engine/dependency_tracking.py` — Move shared dependency capture/signatures; remove old module. Not diagnostic-result cache. | Use for this task only |
| python/frappe_engine/diagnostics/__init__.py | CREATE | C05 | Package marker; no eager imports of service or rules. | Use for this task only |
| python/frappe_engine/diagnostics/context.py | SCOPED SHARED | C08 | immutable core model interface only | Use for this task only |
| python/frappe_engine/diagnostics/models.py | CREATE | C29 | Diagnostic result, evidence and rule contracts; replaces DiagnosticItem ownership in shared models. | Use for this task only |
| python/frappe_engine/diagnostics/spans.py | CREATE | C29 | Source offsets, precise spans and conversion primitives; transport mapping remains in adapter. | Use for this task only |
| python/frappe_engine/models.py | MODIFY | C04 | Remove DiagnosticItem after cutover; retain all shared schema, symbol, snapshot and parser models; extend only necessary facts. | Use for this task only |
| python/frappe_engine/schema_merger.py | SCOPED SHARED | C07 | dependency import cutover only | Use for this task only |
| python/frappe_engine/security.py | MODIFY | C04 | Factor guarded byte acquisition; preserve non-diagnostic read semantics. | Use for this task only |
| python/frappe_engine/validator.py | SCOPED SHARED | C08 | dependency import cutover only; keep live validator until atomic WP-06 cutover | Use for this task only |
| python/lsp_server.py | SCOPED SHARED | C03 | dependency import cutover only | Use for this task only |
| python/tests/diagnostics/test_spans.py | CREATE | VERIFY | Focused diagnostics test suite; exact cases in subsequent specifications. | Use for this task only |
| python/frappe_engine/models.py | CRC scoped overlay | C04 | Canonical projection/revision model and immutable sharing only | Use for this task only |
| python/frappe_engine/index.py | CRC scoped overlay | C05 | Define per-source contribution/capture identity and typed query interfaces only; remove old full COW API at WP-04-A | Use for this task only |


### Acceptance tests

Execute tests assigned to `WP-01` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->

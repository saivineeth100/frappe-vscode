# Plan 03 — Validation engine, configuration and atomic storage

**Storage invariant:** Use the SQLite-backed capture/query design in Plan 03 after WP-04-A; no resident workspace mirror or legacy fallback.


<!-- task WP-03 -->

## 04 — WP-03: Validation engine, policy and mandatory system rules

Prerequisite: WP-02. Components: C08 C09 C29.  Resource budgets: B02 B03 B26.

### Registry construction and test order

Implement the complete canonical policy metadata (86 IDs/defaults and 127 branch definitions), generic registry validation, and the two system detectors here. Metadata is not an executable registration. For runner tests use an explicitly constructed test-only registry of actual implemented system declarations and deterministic synthetic test detectors under reserved canonical IDs; never register placeholder production detectors. Compose actual declarations progressively for tests; after WP-R13 all 14 modules are available for prospective validation and actions. WP-06 performs the final public LSP/MCP activation of the complete registry. Each rule task tests its actual declarations using the same registry constructor and complete relevant fixture facts. WP-04-B and WP-05 use the composed real declarations in isolated tests; WP-06 activates the complete production registry once. Full catalogue, full branch matrix and all-rule policy counts are asserted against actual production registration at WP-06, not against placeholder rows. The original acceptance IDs, default counts, selectors and predicates are unchanged. Cross-rule/real-detector tests with later prerequisites run at the final registry or exact upstream qualification owner; pure policy/runner unit tests remain here.

### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/diagnostics/rules/test_system.py` | 5 |
| `python/tests/diagnostics/test_policy.py` | 28 |
| `python/tests/diagnostics/test_registry.py` | 8 |
| `python/tests/diagnostics/test_runner.py` | 21 |
| `python/tests/diagnostics/test_service.py` | 48 |
| `python/tests/diagnostics/test_suppression.py` | 14 |


### SIDX-01 — neutral validation and capture ownership

Validation service consumes C04/C07 typed lookup ports with one captured lease; no storage imports in rules or result model. Test service against bounded isolated facts at this checkpoint. WP-04-A supplies actual SQL port and current live consumer migration; do not introduce production dual reader. Scope/registry/applicability/severity/suppression/coverage and mandatory system rule behavior remain unchanged. Distinguish source-local independently proven checks from unavailable index; no absent/clean inference from DB failure. `AnalysisView` holds only identity, lease and necessary active source/overlay facts. Cache identity/codec remains P19.

### SIDX-01 — narrow path ceiling overlay

These exact additional or revised path responsibilities supersede only incompatible inherited storage dispositions. Existing 859 allocations remain traceable. Actual source-task admission remains explicit; no unrelated edits or new feature activation. Full exact scoped responsibility is in the included `tracking/sqlite-index-scope.csv`.

| Path | Owner | Scope |
|---|---|---|
| `python/frappe_engine/diagnostics/context.py` | C08 | AnalysisView uses neutral lease/query contract; isolated tests, production cutover WP-04-A. |

Compose neutral validation service above the shared capture/fact ports. Resolve policy at the captured source and app; preserve mandatory syntax even with ordinary rules disabled/invalid app policy. Validate the closed registry against the approved current defaults; choose branch applicability before requesting facts; distinguish evaluated, not applicable, disabled, unavailable and partial. Run deterministic detectors against pinned context, validate each immutable evidence record and related span, then apply suppression per evidence before grouping surviving proof by canonical finding key. Keep mandatory syntax as the four exact FR-SYS-001 branches; FR-SYS-002 is optional source-context review, not Git-modification detection (VCP-10). Do not emit an unknown/denied lookup as a negative finding. A finding supported by two branches survives suppression of only one branch; an action may use only surviving eligible proof. Later packages register the remaining declarations; do not invent placeholder rule implementations. Establish exact currentness/cancellation and resource admission; no final transport switch.

### Rule implementations

<!-- unit FR-SYS-001 -->
### FR-SYS-001 — Invalid source syntax
Current default: enabled=true, severity=error, configurable=no.
**Branch `python`**
- Kind `syntax-region`; reason/tag: parser:text=parso or cpython; error_kind:text=confirmed-syntax; required: parser:text=parso or cpython; error_kind:text=confirmed-syntax; optional/conditional: expected_token:text, error_region:span (proven only; exhaustive).
- Anchor, subject, proof: Actual confirmed root region; verified insertion may be [p,p), subject=primary=suppression; CONFIRMED_SYNTAX; empty discriminator. Specific allocation: None.
- Predicate/scope: PYTHON, any authorized applicable role; review-finding only (normative owner P04/P05/P06).
**Branch `javascript`**
- Kind `syntax-region`; reason/tag: parser:text=tree-sitter-javascript; error_kind:text=error-node or missing-node; required: parser:text=tree-sitter-javascript; error_kind:text=error-node or missing-node; optional/conditional: expected_token:text, error_region:span (proven only; exhaustive).
- Anchor, subject, proof: Actual confirmed root region; verified insertion may be [p,p), subject=primary=suppression; CONFIRMED_SYNTAX; empty discriminator. Specific allocation: None.
- Predicate/scope: JAVASCRIPT, authorized applicable source; review-finding only (normative owner P04/P05/P06).
**Branch `json`**
- Kind `syntax-region`; reason/tag: parser:text=strict-json; error_kind:text=invalid-json; required: parser:text=strict-json; error_kind:text=invalid-json; optional/conditional: expected_token:text, error_region:span (proven only; exhaustive).
- Anchor, subject, proof: Actual confirmed root region; verified insertion may be [p,p), subject=primary=suppression; CONFIRMED_SYNTAX; empty discriminator. Specific allocation: None.
- Predicate/scope: JSON, strict supported document; review-finding only (normative owner P04/P05/P06).
**Branch `embedded-expression`**
- Kind `syntax-region`; reason/tag: parser:text=tree-sitter-javascript; error_kind:text=error-node, missing-node or invalid-expression-shape (expression only); required: parser:text=tree-sitter-javascript; error_kind:text=error-node, missing-node or invalid-expression-shape (expression only); optional/conditional: expected_token:text, error_region:span (proven only; exhaustive).
- Anchor, subject, proof: Actual confirmed root region; verified insertion may be [p,p), subject=primary=suppression; CONFIRMED_SYNTAX; empty discriminator. Specific allocation: None.
- Predicate/scope: EMBEDDED_JS, eligible embedded unit; review-finding only (normative owner P04/P05/P06).


<!-- /unit -->


<!-- unit FR-SYS-002 -->
### FR-SYS-002 — Direct framework core modification
Current default: enabled=false, severity=info, configurable=yes.
**Detection:** Keep existing verified framework-core plus qualifying custom app predicate only as optional source-context advisory. Rename displayed message to core source review (not actual modification); no Git/dirty-state dependency introduced.
Action boundary: Existing ordinary shared policy/review only; no migration or source edits.
**Branch `protected-core`**
- Current subject `source`; reason `source_role:text=framework-core, reason:text=core-source-with-custom-apps, app:text=frappe or erpnext`; required: source_role:text=framework-core, reason:text=core-source-with-custom-apps, app:text=frappe or erpnext; optional/conditional: none for this branch.
- Evidence requirements: UNCHANGED exact baseline fields/correlations/anchor; new proof belongs to prepared facts; no invented evidence fields.
- Anchor/proof: [0,0) primary/subject/anchor; EXACT; discriminator protected-core. Specific allocation: None (provider guards in Plan 05).
Approved amendment cases (exact current fixtures):
- `VCP-10-P`: Opt-in existing verified core+custom-app context produces info. → Only expected proved finding/review with proposed canonical policy; if fixture is marked opt-in enable explicitly; if blocked no runtime assertion until evidence gate.
- `VCP-10-N`: Read-only core and contributor checkout silent by default; noncore never matches. → No defect claim; exact negative or legitimate review per stated predicate/default.
- `VCP-10-U`: Unknown owner/catalogue => partial when enabled. → Explicit incomplete coverage or review-only as specified; no guessed finding or executable action.


<!-- /unit -->


### Regression suites (run after all referenced implementations exist)

```bash
python -m pytest python/tests/diagnostics/rules/test_system.py python/tests/diagnostics/test_policy.py python/tests/diagnostics/test_registry.py python/tests/diagnostics/test_runner.py python/tests/diagnostics/test_service.py python/tests/diagnostics/test_suppression.py python/tests/test_schema_and_validator.py
```


### Implementation requirements

Documentation is verified at WP-07.

**Completion criteria:** One neutral headless service and rule registry/runner; mandatory syntax under qualified metadata-ready participation; incomplete coverage never a false clean. No effects or storage writes.


### Canonical policy catalogue — all 86 current defaults

| ID | Title | Enabled | Severity | Configurable |
| --- | --- | --- | --- | --- |
| FR-SYS-001 | Invalid source syntax | true | error | no |
| FR-SYS-002 | Direct framework core modification | false | info | yes |
| FR-DT-001 | Unknown DocType | true | error | yes |
| FR-DT-002 | Unknown field | true | error | yes |
| FR-DT-003 | Invalid schema link/table/fetch reference | true | error | yes |
| FR-DT-004 | Incorrect Single DocType read API | true | warning | yes |
| FR-DT-005 | Non-submittable lifecycle hook | true | warning | yes |
| FR-DT-006 | Incorrect Single DocType write API | true | error | yes |
| FR-DT-007 | Non-table field used as table | true | error | yes |
| FR-HK-001 | Unresolved hook target | true | error | yes |
| FR-HK-002 | Invalid permission query signature | true | error | yes |
| FR-HK-003 | Invalid permission handler signature | true | error | yes |
| FR-HK-004 | Invalid document event signature | true | error | yes |
| FR-HK-005 | Unknown document event | true | warning | yes |
| FR-HK-006 | Invalid website/social hook signature | true | error | yes |
| FR-HK-007 | Invalid override or mixin target kind | true | error | yes |
| FR-HK-008 | Conflicting app overrides | true | warning | yes |
| FR-HK-009 | Non-whitelisted override target | true | error | yes |
| FR-HK-010 | Unknown hook name | false | info | yes |
| FR-HK-011 | Unknown scheduler event | true | error | yes |
| FR-HK-012 | Deprecated hook or event | true | warning | yes |
| FR-HK-013 | Missing hook asset | true | error | yes |
| FR-HK-014 | Opaque hook expression | true | info | yes |
| FR-HK-015 | Controller replacement policy | false | warning | yes |
| FR-HK-016 | Invalid controller lifecycle method | false | info | yes |
| FR-API-001 | API or hook unavailable in framework version | true | warning | yes |
| FR-API-002 | Deprecated API | true | warning | yes |
| FR-API-003 | Deprecated keyword argument | true | warning | yes |
| FR-API-004 | Invalid enqueue callable | true | error | yes |
| FR-API-005 | Invalid JavaScript endpoint | true | error | yes |
| FR-API-006 | Invalid other Python callable | true | warning | yes |
| FR-API-007 | Missing required call arguments | true | warning | yes |
| FR-TX-001 | Manual database commit | true | warning | yes |
| FR-TX-002 | Unpersisted post-save mutations | true | error | yes |
| FR-TX-003 | Enqueue before commit | true | info | yes |
| FR-TX-004 | Transaction-hook side effects | true | warning | yes |
| FR-PF-001 | N+1 query in loop | true | info | yes |
| FR-PT-001 | Invalid registered patch entry | true | error | yes |
| FR-PT-002 | Duplicate registered patch | true | warning | yes |
| FR-PT-003 | Unregistered Python patch | false | info | yes |
| FR-PT-004 | Invalid patch section or entry syntax | true | error | yes |
| FR-FX-001 | Unfiltered fixture export | true | warning | yes |
| FR-QL-001 | Single args parameter | false | info | yes |
| FR-QL-002 | Legacy in_list helper | true | warning | yes |
| FR-QL-003 | Redundant get_doc dict construction | false | info | yes |
| FR-QL-004 | Print in DocType source | false | info | yes |
| FR-QL-005 | Functional map/filter usage | false | info | yes |
| FR-QL-006 | Query debugging argument | false | info | yes |
| FR-CR-001 | Import-time site-bound state | true | error | yes |
| FR-CR-002 | Raw cache get/set | true | warning | yes |
| FR-CR-003 | Child table mutation while iterating | true | error | yes |
| FR-CR-004 | Duplicate dictionary key | true | error | yes |
| FR-CR-005 | Global Redis flush | true | error | yes |
| FR-CR-006 | Overwrite Frappe local proxy | true | error | yes |
| FR-CR-007 | Incorrect query builder ordering | true | error | yes |
| FR-CR-008 | Global cur_frm usage | true | info | yes |
| FR-CR-009 | Immediately invoked debounce | true | info | yes |
| FR-CR-010 | Runtime monkey patch | true | warning | yes |
| FR-CR-011 | Cached document mutation | true | warning | yes |
| FR-CR-012 | Child table script placement | true | warning | yes |
| FR-SEC-001 | SQL interpolation risk | true | warning | yes |
| FR-SEC-002 | Guest-accessible endpoint | true | info | yes |
| FR-SEC-003 | Unfiltered destructive database operation | true | warning | yes |
| FR-SEC-004 | Unchecked permission return | true | error | yes |
| FR-SEC-005 | Permission bypass inside endpoint | true | warning | yes |
| FR-SEC-006 | Unscoped realtime event | true | warning | yes |
| FR-SEC-007 | Unprotected test endpoint | true | error | yes |
| FR-SEC-008 | Broad role permission | true | warning | yes |
| FR-SEC-009 | Session user switching | true | info | yes |
| FR-SEC-010 | Filesystem access review | true | info | yes |
| FR-SEC-011 | Exception format string injection | true | info | yes |
| FR-SEC-012 | Dynamic execution review | true | info | yes |
| FR-SEC-013 | Template injection review | true | info | yes |
| FR-SEC-014 | Missing endpoint parameter annotation | false | info | yes |
| FR-SEC-015 | Side effects in safe HTTP endpoint | true | error | yes |
| FR-TR-001 | Empty translation key | true | info | yes |
| FR-TR-002 | Placeholder-only translation key | false | info | yes |
| FR-TR-003 | Boundary whitespace in translation key | true | info | yes |
| FR-TR-004 | Python formatting before translation | true | warning | yes |
| FR-TR-005 | JavaScript formatting before translation | true | warning | yes |
| FR-TR-006 | Split translation keys | true | info | yes |
| FR-TR-007 | Untranslated label within translated message | true | warning | yes |
| FR-RP-001 | Untranslated report label | true | warning | yes |
| FR-RP-002 | Translated business logic values | true | warning | yes |
| FR-UX-001 | Untranslated user-facing message | true | warning | yes |
| FR-UX-002 | Untranslated button label | true | warning | yes |

**Current totals:** false/info=11, false/warning=1, true/error=29, true/info=14, true/warning=31. These totals and per-ID values supersede prior default summaries, including older P06 counts. Mandatory FR-SYS-001 remains unconfigurable.

### Implementation scope

Build coherent headless service/runner/policy/suppression, deterministic normalization, system syntax/core checks and canonical registry. Stage new service without activating two diagnostic engines. Register only complete declared recipes at final cutover; interim isolated tests must not claim full registry.

1. Inspect existing symbols, consumer usages and tests in actual checkout. Preserve unrelated existing changes.
2. Select a small coherent slice; compare scope to exact allowlist below. Use existing components and preserve all other responsibilities. Implement real behavior with meaningful docstrings and comments.
3. Add corresponding positive, negative, incomplete and regression assertions from owning acceptance tables; no empty stubs or placeholder tests.
4. Run the targeted tests locally and check actual assertions and results.
5. Check the changes and test results; record remaining failures or unavailable prerequisites and continue with independent work.


### Additional regression suites (run once their nodes exist)

```bash
python -m pytest python/tests/diagnostics/rules/test_system.py python/tests/diagnostics/test_policy.py python/tests/diagnostics/test_registry.py python/tests/diagnostics/test_runner.py python/tests/diagnostics/test_service.py python/tests/diagnostics/test_suppression.py python/tests/test_schema_and_validator.py
```


### Implementation steps

#### 1. Follow one request from source to result

Imagine a developer opens a Python controller. An app policy disables an ordinary check. A comment suppresses the upstream branch of a second check. The parser recovers from an unrelated damaged line. The developer changes sites while the worker is finishing. A list of messages cannot explain which checks ran, what the comment removed, which facts were still reliable or whether any message still belongs on the screen.

This checkpoint answers those questions in one synchronous, headless operation. For each authorized source, the operation pins a single view, chooses eligible branches, evaluates them against prepared facts, validates the evidence and applies presentation policy once. It returns findings, issues, coverage and dependencies tied to the same capture. In the example, the site change makes the old result stale even if every individual finding was correct for its original site.

Read this section and the relevant bounded section below, then use the appendices for the exact declarations and tests. The section suffixes are navigation aids. The approved checkpoint, path assignments, acceptance IDs and scheduling boundaries stay intact.

| Section | Work within WP-03 | Main observable outcome |
|---|---|---|
| [2 · a](#2-wp-03a--capture-the-input-and-its-policy-context) | Capture and contextual policy inputs | One authorized revision and one coherent dependency scope |
| [3 · b](#3-wp-03b--construct-the-registry-and-protect-its-invariants) | Registry and rule metadata | Every declaration has a validated identity and explicit capabilities |
| [4 · c](#4-wp-03c--resolve-one-effective-policy-for-the-source) | Settings and repository policy | One immutable source-specific decision, including invalid and unknown states |
| [5 · d](#5-wp-03d--select-branches-before-requesting-facts) | Applicability and branch selection | One sorted selection per branch, including skipped branches |
| [6 · e](#6-wp-03e--evaluate-once-and-validate-every-returned-record) | Runner, evidence and failure isolation | A validated raw run with exact counters |
| [7 · f](#7-wp-03f--implement-the-five-system-branches) | Mandatory syntax and opt-in core review | Five system branches with closed evidence contracts |
| [8 · g](#8-wp-03g--determine-suppression-without-losing-independent-proof) | Scoped and inline suppression | Only proven, matching support is suppressed |
| [9 · h](#9-wp-03h--normalize-findings-from-the-remaining-support) | Grouping, overlap and presentation | Stable findings from surviving evidence |
| [10 · i](#10-wp-03i--compose-the-service-and-finish-inside-the-capture) | Service composition and currentness | A neutral result that a later host can safely accept or discard |
| [11](#11-resource-limits-verification-and-stopping-point) | Resource bounds, tests and completion | Measured obligations and explicit remaining proof |

**Reference tables**

[A. Source and paths](#appendix-a--authority-and-file-boundaries) · [B. Interfaces](#appendix-b--exact-interface-reference) · [C. Defaults and branches](#appendix-c--current-defaults-branch-matrix-and-evidence) · [D. Tests and assertions](#appendix-d--exact-verification-routes-and-assertions) · [E. Resource and release gates](#appendix-e--resource-proof-and-integration-gates)

Read the exact approved work package under `authority/diagnostic-execution/implementation-plan/work-packages/WP-03.md`. Within the extracted approved package, the historical `specifications/` links resolve by filename under `authority/diagnostic-planning/planning-record/`. Use the current VCP and CRC amendments there. Preserve the P23 corrections, especially C29 and C30.

```mermaid
flowchart TD
    Input["Trusted request and token"] --> Capture["C08 · Capture and authorize"]
    Capture -->|Accepted| Select["C09 · Resolve policy and select"]
    Capture -->|Terminal outcome| Final["C08 · Neutral result"]
    Select --> Run["C09 · Prepare and evaluate"]
    Facts["WP-02 · Shared facts and lookups"] --> Run
    Run --> Validate["Validate evidence and coverage"]
    Validate --> Apply["C09 · Filter and group once"]
    Apply --> Current{"Still current?"}
    Current -->|Yes| Final
    Current -->|No| Discard["Stale or cancelled"]
    Discard --> Final
```

##### 1.1 Start from the reference implementation

The following observations describe the supplied snapshot. Inspect the corresponding functions and consumers in the assigned checkout before an admitted change. Keep the old path in use until the coordinated consumer cutover. A headless service under isolated tests can be developed without enabling another publication path.

| Reference source under `python/` | What it does today | What must change at the owning boundary |
|---|---|---|
| `frappe_engine/validator.py` lines 38–59 | `FrappeValidator` retains the engine, dependency inspector, merger and optional hooks. `_get_hooks` records a broad dependency and lazily evaluates hooks. | Capture shared inputs once. Let typed lookup results record actual dependencies. Avoid carrying mutable analysis state between requests. |
| Same file, lines 61–140 | `validate_file` checks access, reads text, selects an extension and calls `validate_snippet`. That method checks core first, dispatches by language and separately handles hooks. | Preserve file and document identity through evaluation. Classify explicit snippets independently. Move operational failures to the result status and issue channel. |
| Same file, lines 143–174 | `_filter_ignored` searches physical lines with a regex, uppercases selectors and indexes the comment line and sometimes its successor. | Use verified comment tokens, exact IDs, unit-local line association and per-support decisions. |
| Same file, lines 176–207 | `_check_core_modification` examines discovered apps and normalized paths, lists custom apps and suggests an intervention. | Apply VCP-10. Require a verified eligible source and catalogue, make the advisory opt-in and disclose no app list. |
| Same file, lines 209–249 and 514–546 | JSON uses a whole-document decode. JS and Python consume analyzer errors and construct legacy items. Python re-reads snapshot, registry, version and controller bindings. | Consume the WP-02 prepared syntax verdicts, retain precise host spans and preserve independent semantic uncertainty. |
| `lsp_server.py` lines 249–278 | `_should_validate_uri` filters participation. `_validate_diagnostics` creates the validator and may bind a prepared JS scan for an editor snapshot. | Preserve editor participation and prepared revision reuse. The future adapter submits trusted `DocumentInput` or `FileInput`. |
| `mcp_protocol.py` lines 814–850 | The file path probes `get_text` for origin before validating the file. Snippets default to Python. | Derive origin during the single service acquisition. The new explicit snippet contract requires a validated language. |

##### 1.2 Keep the scope narrow

WP-01 owns the neutral models, coordinates, source revisions and shared capture foundation. WP-02 owns the parser and lookup preparation. WP-03 consumes both. A missing model field or incomplete shared parser is a dependency problem for its original owner. Do not define a local duplicate to make a selected test pass.

The path ledger labels `context.py` as CREATE here, while WP-02 has scoped work in the same path. Preserve its existing dispatcher and extend only the admitted responsibilities. Likewise, package markers already present must survive. The term CREATE in a planned inventory never permits overwriting a populated file. C29 owns neutral types. C08 owns service and capture. C09 owns the registry, runner, system rules and policy.

#### 2. WP-03.a — Capture the input and its policy context

##### 2.1 Establish the read boundary

Start in `diagnostics/context.py`. The reference `bench_graph.py` already exposes `allowed_roots` at line 873, `get_text` at 2140, `editor_view` at 2415, `is_lsp_enabled` at 2457, `get_snapshot` at 2462 and `get_registry` at 2724. The shared analysis view established in WP-01 is the bridge to those services. The validator must not acquire a fresh combination of current values for each detector.

At entry validate the input variant, trusted host scope, accepted settings and cancellation token. Under the existing engine publication barrier capture the instance epoch, change sequence, selected view, full visible catalogue, site provenance, active registry and digest, disabled apps, root and trust identities, policy view, parser identity and readiness. Share immutable references. Release the lock before any file I/O, parsing or callback. Bind the worker view for the duration of the operation and restore its previous binding in a finally path, including when cancellation occurs inside a lookup.

```mermaid
flowchart TD
    Kind{"Input variant"} -->|File| Guard["Check lexical and canonical path"]
    Kind -->|Document| Guard
    Kind -->|Snippet| Context{"Has a context path?"}
    Context -->|Yes| Guard
    Context -->|No| Inline["Use exact inline text"]
    Guard -->|Denied| Reject["Rejected before source access"]
    Guard -->|File| Acquire["Live buffer first or one guarded disk read"]
    Guard -->|Document| Registered{"Matches registered instance and version?"}
    Guard -->|Snippet| Inline
    Registered -->|No| Stale["Stale"]
    Registered -->|Yes| Check["Check identity, bytes and eligibility"]
    Acquire --> Check
    Inline --> Check
```

For every path require nonempty captured roots and authorized lexical and resolved identities. Apply participation and recognized source-kind checks before preparation. Use `security.assert_path_allowed` and the guarded source operation supplied by the earlier checkpoint. A caller cannot turn a denied file into a legal snippet by sending its text as a document. A snippet with a denied context path is rejected even when its inline body would otherwise be valid.

| Input | Use as source | Observe and prove | Critical negative case |
|---|---|---|---|
| `FileInput` | Exact live revision first, otherwise one stable disk acquisition | Canonical path, actual origin, generation, tagged revision, raw disk identity where relevant, exact digest | A same-size replacement with an unchanged timestamp fails the old revision proof. Do not probe once for origin and read again for content. |
| `DocumentInput` | Trusted current registered buffer | Instance, version if supplied, change generation, digest and path authorization | The submitted v17 snapshot races registered v18. Return stale. Falling back to disk would validate the wrong source. |
| `SnippetInput` | Exact supplied text with explicit supported language | Virtual identity, optional verified path role, site and policy provenance | A verified path can affect a profile. It grants no permission to load that file as the snippet, publish to it or edit it. |

For disk acquisition, check regular file identity and size before and after the read and recheck the resolved target. Use strict UTF-8 for diagnostic identity. Preserve original line endings and avoid a replacement-character decode. Respect 2,000,000 encoded bytes inclusive for all input variants. If an expected indexed contribution has a different digest, return stale for reconciliation. An authorized open file without an indexed contribution may still receive trustworthy structural findings. Withhold metadata negatives that would require a complete index. That open-source result has no persistence entitlement.

##### 2.2 Preserve evidence that a lookup could change

Bind source mapping, request-local memo, cancellation, read-only `AnalysisLookups` and the dependency collector to one lifetime. A missing key observed against a complete partition supports a negative conclusion. A lookup against an unfinished partition records uncertainty and its dependency. A positive lookup can still depend on order or ownership. Preserve these distinctions even when the output contains zero findings.

For example, current code in `_validate_python` computes `bool(snap.doctypes)`. One known DocType cannot show that a different app's schema is complete. If a field is absent in an unfinished partition, use the supplied lookup's incomplete state. Record the relevant completeness observation and the requested key. When the missing contribution arrives, the later controller can invalidate just the results whose proof depended on it. This section adds no index scan or cache writer.

At metadata readiness allow qualified authorized open-source checks, mandatory syntax and known metadata checks. Full workspace enumeration waits for source readiness. A disabled editor app can remain indexed as a contributor. The validation participation decision and the ordinary rule master switch have different effects. A supported participating file with ordinary checks disabled still receives compatible mandatory syntax checks.

##### 2.3 Test the boundary before wiring rule logic

Use `test_service.py` with acquisition counters and barriers. Pin A, publish B and release the worker. Its reads still see A, but the final unpinned proof rejects A. Repeat with A → B → A and with equal generation numbers in different engine instances. Check restoration of the surrounding dependency collector after a failed read and after cancellation. P19-T01, T04, T06, T09, T11, T13 and T14 establish the respective capture, precedence, revision, encoding, snippet, readiness and lifetime obligations. The full allocation is in the exact in-plan contract and acceptance sections.

#### 3. WP-03.b — Construct the registry and protect its invariants

##### 3.1 Separate the two registries

The engine's existing versioned registry describes Frappe APIs. A diagnostic registry describes what the validator can check. A change in API availability can change the proof for a call without creating, deleting or renumbering a diagnostic. Give the runner and policy the same immutable `RuleRegistry` instance. Expose versioned API knowledge through the captured lookup port.

```mermaid
flowchart TD
    Model["C29 · Immutable rule contracts"] --> System["System declarations"]
    Model --> Later["Later concern declarations"]
    Model --> Context["C08 · Fact capabilities"]
    System --> Registry["Explicit RuleRegistry construction"]
    Later --> Registry
    Context --> Graph["Validated capability graph"]
    Graph --> Registry
    Registry --> Policy["DiagnosticPolicy"]
    Registry --> Runner["RuleRunner"]
    Policy --> Service["ValidationService"]
    Runner --> Service
```

The arrows show what feeds construction. Rule modules import neutral records and the approved capability names. They never import a live runner, registry or service. Keep `rules/__init__.py` free of registration side effects. The shared engine remains independent of diagnostics. The host later depends only on the neutral service and model boundary.

##### 3.2 Build deterministic indexes in one pass over the declarations

Use explicit module declaration tuples. Validate the capability graph once at composition, including the absence of cycles. For each declaration validate the exact catalogue ID, expected concern and ordinal, subject, callable ownership, pure formatter, mandatory bit and current default. Reject a duplicate before touching an existing entry. Require one detector function per canonical ID. Sharing an unregistered helper is compatible with that rule.

Within the declaration, visit each branch once. Its identity is the pair `BranchRef(rule_id, branch)`. Check local uniqueness, the exact domain, spelling of the profile, permitted role and version profile, upstream selector set and closed evidence schema. Verify the capability tuple includes the source map and only declared, domain-compatible, nonduplicated keys. A typo in an evidence field cannot be repaired by copying the generic subject dictionary. A later concern may narrow that generic shape.

After validation, freeze the sorted declaration sequence, the exact reference index and each domain's sorted branch references. `get` and `branch` raise `KeyError` on unknown exact identities. `for_domain` returns only that domain. Selection combines domains once without double-counting a branch. Never expose legacy FRAPPE names, planning labels or YAML suppression IDs as lookup keys.

**Isolated construction.** A test can inject an explicitly bounded expected catalogue using valid canonical declarations. This makes it possible to test two system rules and the selection machinery while the thirteen concern packages are pending. A test with a synthetic SQL detector can exercise grouping. It cannot prove SQL analysis.

**Production construction.** `build_rule_registry(capability_graph)` eventually imports the complete approved set from 14 modules. The exact set must match 86 canonical declarations and 127 branches. Across the matrix 50 unique upstream selectors have 58 assignments. Validate the set, ownership and fields as well as counts. Keep all twelve opt-in declarations present. A missing recipe prevents activation. Do not fill missing modules with no-op detectors, discover code from a workspace or activate a reduced production catalogue.

##### 3.3 Understand what to assert

For `FR-SYS-001` there is one detector and four branch references. The JSON and embedded branches can both be runnable in one request. The result is one detector call with the two prepared branches. Sorting the input declarations in reverse must leave lookup answers, domain indexes and coverage order unchanged. Swap one selector between two otherwise valid branches and construction must reject the matrix even though the selector count has stayed the same.

Use `test_registry.py` for the malformed cases in the exact in-plan contract and acceptance sections, including duplicate branch, duplicate function owner, invalid ordinal, unsupported graph edge, invalid mandatory flag, schema conflict and unknown lookup. In the final complete catalogue compare every row against the exact in-plan contract and acceptance sections. P06-T01 and P06-T02 are whole-catalogue obligations. A two-rule demonstration does not discharge them.

#### 4. WP-03.c — Resolve one effective policy for the source

##### 4.1 Parse the five host values without losing intent

Begin with `parse_settings(payload, registry)` in `diagnostics/policy.py`. The trusted host supplies the effective window values under `frappe-vscode.diagnostics`. The five keys are `enabled`, `rules`, `suppressions`, `apps` and `sites`. Initial defaults are true, an empty map, an empty array and two empty maps. Validate shape and enum values before normalization. Reject unknown fields, nulls, coercions, legacy IDs, branch overrides, wildcard selectors, invalid nesting and an override of mandatory syntax. A global `severityMap` is outside this schema.

A scope can set `enabled`, `rules`, `severityMap` and `suppressions`. Only a site may additionally contain an `apps` map. An ordinary rule override can set its boolean enablement or one of the three severities independently. Preserve explicit false and preserve an explicit severity equal to the registry default. The latter can reverse an inherited value. Normalize keys and sets deterministically. Empty overrides have no effect.

Keys for apps and sites are exact and case-sensitive. Reject empty names, surrounding whitespace, controls, separators and the whole names `.` and `..`. A valid name that has not been discovered is inert. An ambiguous discovered owner cannot silently become the first matching app. Never build a path from a settings key. Reject invalid host payloads atomically with sorted sanitized setting paths and reasons. An invalid initial snapshot leaves the diagnostic service unavailable. An invalid update leaves the last accepted host snapshot active and reports the rejection.

##### 4.2 Install repository observations without stale policy fallback

Use the engine-owned `PolicyStore` from the context contract. Its input is the discovered authorized root map. Look only for the exact saved `frappe-diagnostics.json` at each app root. No per-file directory traversal is necessary. Check authorization, trust and regular file identity, deny an escaping target or symlink/reparse leaf and guard against replacement during the read. An untrusted host may only establish authorized existence or absence. If absence cannot be established, ordinary policy is unavailable.

For trusted bytes, require strict UTF-8 JSON, reject BOM, comments, nonfinite constants, duplicate keys at any depth and trailing commas. Do not run the diagnostics service recursively on its own settings input. Use `parse_repository_policy(text, registry)` for the same closed scope contract, without a nested apps map.

| Observation | Example | Effect on an eligible source |
|---|---|---|
| `ABSENT` | The exact authorized location is verified missing | Omit this layer. Retain the absence observation so later creation matters. |
| `VALID` | A stable saved file passes every check | Install its immutable contribution with its raw revision. |
| `INVALID` | Malformed, unsafe or oversized policy | Quarantine affected ordinary work. Remove eligibility of obsolete ordinary results. Preserve independent syntax. |
| `UNAVAILABLE` | Permission error or unstable read | Expose uncertainty. A read failure cannot prove deletion. |

Refresh outside the publication lock. Commit the new observation only if the captured update sequence and identity remain current. A slow earlier refresh must never replace a newer one. Track host revision, changed roots, raw-only changes and affected ownership scopes in the change set. Keep scheduling outside the store.

When ordinary resolution fails, carry `effective_policy=None` and `policy_issue`. Use `IssueReason.CONTEXT_FAILED` and the applicable closed detail `policy_invalid`, `policy_unavailable`, `policy_ownership_unknown` or `policy_untrusted`. Keep a globally disabled ordinary gate disabled even when a known policy error is reported separately. A false global switch does not require preparing ordinary rule facts.

##### 4.3 Resolve the layers in order

```mermaid
flowchart TD
    Defaults["Declaration defaults"] --> Global["Window rules and suppressions"]
    Global --> Repo["Owning repository"]
    Repo --> App["Workspace app"]
    App --> Site["Selected site"]
    Site --> Pair["Selected site and app"]
    Pair --> Ordinary["Effective ordinary policy"]
    Master["Hard global gate"] --> Ordinary
    Protection["Mandatory syntax"] --> Result["Final rule vector"]
    Ordinary --> Result
```

Resolve for the app owning the source, even if the source references metadata in another app. Choose site membership from the captured scope. Start the scope gate at true, and the rule's enabled field and severity at its declaration values. Visit only applicable layers. The last explicit scope enablement in the repository, app, site and site-app layers sets the scope gate. The last explicit rule enablement sets the rule field. For ordinary rules take the conjunction of global, scope and rule. Evaluate mandatory syntax as enabled/error independently.

At each applicable layer map the incoming severity once, then apply that layer's explicit rule severity if present. A map with error → warning and warning → info maps an incoming error to warning. Mapping until stable would produce the wrong result. Accumulate scoped suppressions by union. Re-enabling a rule in a higher layer never removes a lower suppression.

Consider a verified file in `my_app`, with `prod.localhost` selected and an existing SQL check. The values below are a worked example of the approved settings structure.

```json
{
  "frappe-vscode.diagnostics.enabled": true,
  "frappe-vscode.diagnostics.rules": {"FR-SEC-001": {"severity": "error"}},
  "frappe-vscode.diagnostics.suppressions": [],
  "frappe-vscode.diagnostics.apps": {
    "my_app": {"enabled": false, "severityMap": {"warning": "info"}}
  },
  "frappe-vscode.diagnostics.sites": {
    "prod.localhost": {
      "rules": {"FR-SEC-001": {"severity": "error"}},
      "apps": {
        "my_app": {
          "enabled": true,
          "severityMap": {"error": "warning"},
          "rules": {"FR-SEC-001": {"severity": "error"}}
        }
      }
    }
  }
}
```

Assume the repository file contributes `{"severityMap":{"error":"warning","warning":"info"}}`. Resolve one field at a time.

| After layer | Scope gate | SQL severity | Reason |
|---|---|---|---|
| Declaration | true | warning | Current default for FR-SEC-001 |
| Global | true | error | Explicit override |
| Repository | true | warning | One map application |
| App | false | info | The rule remains configured even when gated |
| Site | false | error | Changing severity leaves the scope gate untouched |
| Site-app | true | error | Scope re-enabled, incoming error maps to warning, explicit error wins |

Remove the site-app severity override alone and obtain warning. Remove the site-app scope enable instead and the app gate stays false. Set the global switch false and both variants disable ordinary rules. Repeat with the original settings and a repository suppression for the same rule and file. The detector can run, with a positive raw count and no surviving finding. That distinction is the reason suppression is resolved separately from enablement.

##### 4.4 Separate semantic invalidation from edit freshness

Build the immutable vector for all 86 declarations, matched and unknown suppression IDs, applicable gate, ownership and policy state. Use the P19 policy identity codec. Keep raw origin and revision separately for edit previews. A reason-only change or reordering that leaves effective policy identical need not invalidate the source result. A pending edit against the old raw revision still fails freshness. A real policy A → B → A transition invalidates work dispatched before B even if its final digest matches A.

For an app-local update compare only relevant indexed, open, published, cached and in-flight candidates in that ownership partition. Reuse scope vectors and compiled patterns. An inactive site's settings change need not restart the active site's validation. A source relocation from app A to B changes both ownership and effective policy dependencies. Preserve generation checks and coalescing across these changes.

Exercise P06-T51–T66 and T77–T79 with explicit expected vectors and store read counters. P06-D remains deferred. No new settings key, selectable runtime profile, watcher, host adapter or eager full-workspace traversal belongs in WP-03.

#### 5. WP-03.d — Select branches before requesting facts

`DiagnosticPolicy.select(ctx, registry)` must describe the entire registry in canonical order, including branches that do no work. Validate that the supplied registry is the one bound to policy. Selection uses trusted domain, settings and captured context. It never runs a detector or parses a file to decide whether to parse it.

```mermaid
flowchart TD
    Start["Next registered branch"] --> Domain{"Incompatible domain?"}
    Domain -->|Yes| NA["Not applicable"]
    Domain -->|No| Mandatory{"Mandatory syntax?"}
    Mandatory -->|Yes| Scope{"Path and role decision"}
    Mandatory -->|No| Gate{"Effective gate"}
    Gate -->|Disabled| Disabled["Disabled"]
    Gate -->|Unresolved policy| Excluded{"Known exclusion?"}
    Excluded -->|Yes| NA
    Excluded -->|No| U["Selected for unavailable coverage only"]
    Gate -->|Enabled| Scope
    Scope -->|Proven exclusion| NA
    Scope -->|Insufficient context| Unknown["Unknown applicability"]
    Scope -->|Eligible or fact dependent| Prepare["Select for preparation"]
```

##### 5.1 Resolve the independent dimensions

Start with domain. An eligible `hooks.py` participates as both Python and a verified hooks source. JSON may contain a verified expression or program. Never feed the entire JSON document to a standalone JS detector. The exact `patches.txt` source and an explicitly typed `patches` snippet support structural patch checks. The ordinary patch grammar diagnostic is FR-PT-004. It is outside the four mandatory syntax branches.

A proven domain mismatch wins even for a disabled rule. On a compatible ordinary branch, a hard disable returns `DISABLED` before uncertain path or role checks. An unavailable ordinary policy with the master on still respects known exclusions. For potentially applicable branches use the approved `policy_unavailable` selection reason for coverage only. The runner records `UNAVAILABLE` without detector or fact work. Never invent a fifth selection state or use a synthetic resolved policy. Mandatory syntax proceeds independently.

For enabled checks test the intrinsic path profile and the verified role. When one can prove exclusion, an unknown value in the other cannot make the excluded branch partial. When neither excludes and a required contextual fact is unknown, choose `UNKNOWN_APPLICABILITY`. Some roles are conditional on prepared facts. A JSON embedded branch can be selected before the JSON provider establishes that the document contains no eligible units. Then the runner can return `NOT_APPLICABLE`. Failure to establish whether a supported unit exists has different coverage.

Use the closed reasons `domain_mismatch`, `master_disabled`, `scope_disabled`, `rule_disabled`, `path_excluded`, `path_not_included`, `path_unknown`, `role_mismatch`, `role_unknown`, `policy_unavailable` and `selected` or the approved empty selected reason. Provider-derived uncertainty uses the applicable issue vocabulary. A reason string is never a new branch or ID.

##### 5.2 Work through the path decisions

Use authorized path segments with their real case. Normalize platform separators to `/`. Keep the verified bench or workspace ancestry needed by intrinsic profiles, including the app-root name for the full helper suffix. Do not walk an unauthorized parent to complete an uncertain suffix. Configured suppression paths instead start at the owning app root or uniquely verified workspace root.

| Source and established facts | Branch | Expected selection |
|---|---|---|
| `apps/shop/shop/test_orders.py` | FR-SEC-001/upstream-sql | Excluded by `not-test` |
| Same source | FR-SEC-001/native-sql | Selected when enabled. The upstream exclusion has no native effect. |
| `shop/contest_orders.py` | Upstream SQL | Eligible. The basename does not begin with `test_`. |
| Pathless Python snippet | Upstream SQL | Unknown path, even for an exclusion-only profile |
| `shop/report/sales/test_data/run.py` | `report-python` | Excluded by the segment starting with `test_` |
| `shop/reports/sales/run.js` | `report-js` | No exact `report` ancestor |
| Authorized snippet with verified `hooks.py` context | Hooks declarations | Use the verified role. The snippet still carries its own virtual identity. |
| Generic file with a variable named `doc_events` | Hooks declarations | A variable cannot confer the hooks role. |

Keep confirmed site absence distinct from incomplete discovery. For a genuinely pathless source use global and verified site policy only. A supplied DocType name cannot establish source ownership.

##### 5.3 Keep version tests at candidate level

A version-independent rule can run when the framework version is unknown. For availability, compare the actual configured or discovered target against the introduction/removal proof. For deprecation, first establish availability, then apply effective deprecation at the precision supported by the data. For known hook registry tests, distinguish active, removed, custom-discovered, truly unknown and unproved states. A configured override has precedence. Nearest registry data for an unsupported target cannot by itself prove absence.

In a version test, supply an API with a verified introduction at v15 and an actual numeric v14 target. The introduction can independently prove unavailability. Replace the target with an unverified develop build and remove the independent proof. The candidate is indeterminate. Suppressing the availability finding cannot convert it into an unknown-hook finding. A version-sensitive branch with a completely enumerated empty candidate set may still be evaluated with zero candidates. Check FR-CR-008 separately across v13, v14 and unknown. It has no version gate.

#### 6. WP-03.e — Evaluate once and validate every returned record

##### 6.1 Prepare the branch set

The runner receives the registry through construction. Before touching facts compare the sorted selection to the complete expected reference sequence. Reject missing, additional, reordered or duplicate references where the ordered contract is violated. A corrupted selection is a service configuration failure. Continuing with a subset would make absent branches appear checked.

For each declaration, check cancellation and currentness. Make coverage records for skipped branches immediately. For a runnable branch ask `ctx.facts.get` for the declared keys, source map first, following the provider prerequisites. WP-02 memoizes positive, partial and failed results for the capture. Share object references across `PreparedBranch` values. In particular, retrieving JSON and then embedded JS must reuse the same root JSON facts.

```mermaid
flowchart TD
    Decl["One canonical declaration"] --> Branch["Visit each selected branch"]
    Branch --> Facts{"Required facts"}
    Facts -->|Unavailable or exception| Record["Record affected coverage"]
    Facts -->|Proven no eligible unit| Record
    Facts -->|Usable| Prepared["Attach declared facts"]
    Record --> Ready{"Any runnable branches?"}
    Prepared --> Ready
    Ready -->|No| Next["Next declaration"]
    Ready -->|Yes| Detector["One detector call"]
    Detector --> Verify["Validate ownership and schema"]
    Verify --> Freeze["Freeze matches, coverage and issues"]
    Freeze --> Next
```

| Input observation | Runner action | Meaning of an empty output |
|---|---|---|
| Complete provider with empty values | Pass the valid facts | May be an evaluated empty candidate set |
| Partial provider with reliable subtrees | Pass proven facts and uncertainty | Retain partial coverage unless the owning recipe proves complete scope |
| Provider says inapplicable with verified absence of eligible units | Emit the inapplicable record directly | No applicable unit in this capture |
| Unexpected provider inapplicability | Record the relevant capability problem | Cannot claim no candidate exists |
| Required capability unavailable | Skip the dependent branch, issue and unavailable coverage | No proof |
| Provider exception | Memoize sanitized failure and fail affected dependent branches | Independent branches can still run |

Construct one immutable `RuleInput` with the source identity, tuple of runnable branches, captured lookup port and cancellation token. Call the declaration's detector only when the tuple is nonempty. No branch receives the engine, mutable cache, policy, filesystem, live registry or request from a client. Detectors can share a private traversal over the same prepared structure. They may not call each other. Check the token inside candidate traversal and around each lookup. Do not submit nested work to another pool.

##### 6.2 Count candidates separately from matches

A candidate is a semantic object in the branch's declared static domain. Increment `evaluated_candidates` once for each proven yes or no. Increment `indeterminate_candidates` once per identified candidate with an unknown required predicate. Never guess the size of an unseen damaged region. Partial coverage can have zero indeterminate candidates when the missing region cannot be enumerated. Record the issue that explains that gap.

Suppose a branch examines three references. One is verified present, a second is proved absent and the third depends on an incomplete metadata partition. If the recipe reports the missing reference, the branch is partial with two evaluated, one indeterminate and one raw match. A successful canonical suppression changes the final surviving count to zero. It cannot repair the incomplete partition. If all three were resolved with no violations, the branch would be evaluated with three determinate candidates, zero indeterminate and zero raw matches.

The detector can report `EVALUATED`, `PARTIAL`, `UNAVAILABLE`, `FAILED` or an established `NOT_APPLICABLE`. Only selection and runner assign disabled and unknown-applicability outcomes. A failed, unavailable or inapplicable branch cannot carry matches. An ordinary limit exit is partial with validated work, or unavailable when no safe result and no completed candidate exist. Hidden truncation is a correctness defect.

##### 6.3 Validate the envelope before validating values

First compare returned branch count, unique references and ownership with the prepared subset. A missing branch, duplicate reference or a claim for another rule destroys confidence in the partition. Reject the entire invocation, preserving earlier independent rules. For a well-partitioned return validate each branch atomically. Any corrupt record invalidates its branch, even when earlier records in that branch look usable.

```mermaid
flowchart TD
    Return["Detector returns"] --> Envelope{"Exact branch partition?"}
    Envelope -->|No| All["Fail this invocation"]
    Envelope -->|Yes| One{"Branch output valid?"}
    One -->|No| Bad["Discard this branch"]
    One -->|Yes| Good["Retain validated branch"]
    Thrown["Ordinary detector exception"] --> All
    Token["Cancellation or stale capture"] --> End["Abort the request"]
    All --> Rest["Continue independent work"]
    Bad --> Rest
    Good --> Rest
```

In `test_runner.py` change only one condition in each fixture. With two prepared branches, a return that claims the wrong reference must lose both results. A correctly partitioned result with an extra forbidden field in one branch loses just that branch. An explicit failed evaluation can coexist with a valid sibling. An ordinary detector exception discards the invocation and records `rule_failed`. Invalid structure or evidence yields `invalid_rule_output`. Neither exception text nor source appears in a public issue. Stale and cancellation signals cross the runner boundary intact. Never catch `BaseException`.

##### 6.4 Apply the closed evidence contract

Treat a `RawMatch` as one proof record. Validate branch, subject kind, proof origin, required field presence, allowed optional values, exact correlations, constrained literals and the root source boundaries. The declaration's branch-specific refinement controls. Generic subject fields are a vocabulary, not a free set of optional additions. For example, the corrected missing-field branches of FR-DT-002 reject `field_kind` even when its type looks correct. A different branch of FR-DT-007 can require that same field.

Use unique sorted `EvidenceField` names. Reject a boolean passed as an integer, a heterogeneous tuple, unknown fields, duplicate names and null in place of an absent optional field. Enforce code-point start and end bounds against the correct authorized capture. A related target requires its own verified identity, span and observed dependency. No tree node, full source, stack trace, callable, edit or mutable lookup object belongs in the record.

For normal proof use `EXACT`. A trusted independent subtree within a recovered region can supply `RECOVERED_PROVEN` only under its recipe. It cannot support an executable edit until clean proof exists. `CONFIRMED_SYNTAX` is exclusive to the mandatory syntax contract. Preserve the subject, primary and suppression spans independently until a specific schema requires equality.

Sort validated raw records by `(rule_id, subject.start, subject.end, discriminator, branch_key, primary.start, primary.end, typed_evidence_sort_key)`. Compare typed values using their schema tags, ordered field names and the P19 canonical identity of each authorized location. Use no process hash, object identity, message text, clock or iteration order. Freeze `RuleRun` with a coverage record per registered branch. At this stage `surviving_matches` is still unknown.

#### 7. WP-03.f — Implement the five system branches

Place both named detectors and their immutable declarations in `diagnostics/rules/system.py`. Even though the historical path description mentions access and read errors, those failures terminate at service acquisition. They have no detector, configurable ID or suppression selector.

##### 7.1 Run the syntax detector on prepared verdicts

`check_syntax(input: RuleInput, /) -> tuple[BranchEvaluation, ...]` owns FR-SYS-001. Each runnable branch consumes `SOURCE_MAP` and its declared provider. Keep the four branches separate even when two use the same JavaScript parser. All report subject kind `syntax-region`, proof `CONFIRMED_SYNTAX`, empty discriminator and equal root subject, primary and suppression spans. Mandatory severity is error. There is no ordinary `reason` or upstream selector.

```mermaid
flowchart TD
    Input["Prepared branch"] --> Trusted{"Trusted syntax verdict?"}
    Trusted -->|Unavailable| Gap["Issue and incomplete coverage"]
    Trusted -->|No error with full proof| Clean["Evaluated with no match"]
    Trusted -->|Confirmed error| Region{"Exact root boundaries?"}
    Region -->|No| Gap
    Region -->|Yes| Pair{"Allowed parser and error kind?"}
    Pair -->|No| Invalid["Invalid output"]
    Pair -->|Yes| Evidence["Confirmed syntax evidence"]
```

**Python.** The reference `python_source.py` at line 34 collects Parso issues and uses a version-sensitive CPython check. Keep the shared tree prepared by WP-02. Recovery alone is insufficient. A trustworthy requested grammar verdict permits `parso / confirmed-syntax`. An independent compatible CPython verdict permits `cpython / confirmed-syntax`. If CPython accepts a construct Parso recovered, keep structural uncertainty without an invented syntax error. If the target grammar is unavailable, use the corresponding unavailable outcome. Never change target grammar to obtain a convenient answer. A CPython syntax check neither executes user code nor supplies semantic facts. Equivalent confirmation of the same subject produces one finding.

**JavaScript and JSX.** Consume structural ERROR and MISSING observations from the qualified Tree-sitter grammar. Accept `tree-sitter-javascript / error-node` for a proved range and `tree-sitter-javascript / missing-node` for an exact insertion. A recovered enclosing node, an unavailable binding or an unverified parser installation cannot prove another error. Do not claim full ECMAScript early-error coverage. Test the binding and grammar in the qualified owner environment before asserting real parser results.

**Strict JSON.** Accept only `strict-json / invalid-json` at the first trustworthy structural error. Preserve duplicate keys as occurrences. The JSON text `{"a":1,"a":2}` contains duplicate members but does not justify a syntax finding. A verified offending token in `{"a":1,}` can justify one. An over-budget traversal or broken offset map supplies no structural verdict by itself. Never call a second whole-document decoder from this rule.

**Embedded expression or program.** Reuse verified fields in DocType or Custom Field records, the corresponding Property Setter values and recognized Client Script records. A supported `depends_on`, `mandatory_depends_on` or `read_only_depends_on` expression begins exactly with `eval:`. A Client Script is a program. A random `script` key, `fetch_from`, unrecognized label or ordinary JSON text is outside this parser path. ERROR and MISSING use the JavaScript pairs above. Only an expression unit can emit `tree-sitter-javascript / invalid-expression-shape` for a proven violation of the exactly-one-expression rule over real user text.

##### 7.2 Work a coordinate example by hand

Suppose a verified field's raw JSON string content is `eval:doc.\u0061+`. Let `b` be the absolute code-point boundary just inside the opening quote. The JSON decoder yields `eval:doc.a+`. Before the escape there are nine raw characters. The one decoded `a` covers raw offsets `[b+9,b+15)` and the real plus covers `[b+15,b+16)`. The decoded expression after the prefix is `doc.a+`. If the qualified grammar proves a missing operand at its end, map the expression boundary 6 to decoded boundary 11, then to raw boundary `b+16`. The grammar's verdict must come from the provider. This arithmetic does not predict a particular parser build's node selection.

```mermaid
flowchart TD
    Native["Parser byte boundaries"] --> Scalar["Verify scalar boundaries"]
    Scalar --> Wrapper["Remove synthetic wrapper offsets"]
    Wrapper --> Unit["Restore actual eval prefix"]
    Unit --> Map["Use decoded to raw boundary array"]
    Map --> Host{"Both offsets valid in root?"}
    Host -->|Yes| Exact["Use exact host span"]
    Host -->|No| Withhold["Withhold unmappable proof"]
```

C30 permits a verified interior zero-width insertion for confirmed syntax. In the example all three spans are `[b+16,b+16)`. Preserve equal endpoints at EOF too. Refuse an endpoint inside the six-character escape, a surrogate pair, a scalar encoding, a CRLF pair or synthetic-only wrapper text. Never widen to a nearby visible token. In `a😀b` the boundary before `b` is code-point offset 2 and UTF-16 column 3. The neutral span remains `[2,2)`. Later LSP projection yields equal columns 3 and 3, MCP equal columns 2 and 2 for that line.

The two required text fields are `parser` and `error_kind`. Add `expected_token` only for an independently proven, bounded, safe grammar label, and `error_region` only for the exact proven host region. Do not mine an exception message. Reject ordinary reason fields, invented related locations and mismatched parser pairs. Review guidance is the only allocated syntax action. It uses the syntax pair selector after full producer validation. The consumer's empty extra field requirement never erases the producer's required fields.

##### 7.3 Apply VCP-10 to the core-source advisory

`check_core_modification(input: RuleInput, /) -> tuple[BranchEvaluation, ...]` keeps its canonical name. Its behavior is a review of source context. VCP-10 supersedes the older warning default and modification wording. The rule is **disabled by default with info severity**. Its catalogue title stays unchanged. Use ordinary policy and a message about reviewing a supported extension point. Never infer an actual edit, inspect Git state, list custom apps or propose an automatic migration.

The branch is `FR-SYS-002/protected-core`, domain `SUPPORTED`, capability `SOURCE_MAP`, path `all` and role `core-edit`. Resolve verified ownership and applicable catalogue through the shared context. The declared input has no general engine handle. Reuse the approved role and lookup proof. A missing prerequisite cannot be solved by passing the entire engine or a mutable snapshot into the detector.

| Captured circumstances, with the rule enabled unless specified | Decision |
|---|---|
| Actual eligible file or registered document under verified `frappe` or `erpnext` with a qualifying custom app in the selected scope | One source review at the start of the file, info absent a severity override |
| Same input with default settings | Disabled, no ordinary match |
| Only `frappe`, `erpnext` and `hrms` in a complete applicable catalogue | No qualifying custom app |
| Source in `hrms`, an ordinary custom app or a directory whose spelling resembles a core name | No verified core role |
| Snippet with or without a verified context path | No actual core file or document, no advisory |
| Selected-site catalogue incomplete or ownership unknown | Withhold the advisory, preserve incomplete coverage and relevant observations |
| Access denied | Protected service rejection before detector work |

A bench-wide list cannot prove site membership. Resolve the scoped catalogue and record ownership, root, site or bench selection, completeness, custom presence and effective policy dependencies. Test a selected-site transition where a custom app exists in the bench but is absent in one site. Do not claim installed membership based solely on discovery order.

For a verified frappe source the exact closed fields, in sorted order, are `app="frappe"`, `reason="core-source-with-custom-apps"` and `source_role="framework-core"`. The other allowed app is `erpnext`. Use subject kind `source`, discriminator `protected-core`, proof `EXACT`, no related locations and `[0,0)` for all three spans. The anchor is line zero. A standalone first-line comment targets line one, so it cannot be treated as a file-wide suppression. A matching scoped suppression can remove the group.

Exercise VCP-10-P, VCP-10-N, VCP-10-U and P19-T75 with the explicit policy switch. VCP-X-15 covers mandatory immunity. VCP-X-16 separately checks the opt-in default of FR-QL-001 and the consequences of changing effective policy. No quick-action implementation is part of this checkpoint.

#### 8. WP-03.g — Determine suppression without losing independent proof

##### 8.1 Match configured paths against captured identities

Place `match_scoped_suppressions` in `diagnostics/suppression.py`. A record contains exactly `paths`, `rules` and `reason`. Each of the two arrays is nonempty and unique after normalization. A reason has 1–512 code points after trimming, one line and no control characters. Validate canonical ordinary IDs only. Records combine by union. Within a record require one matching path and one listed rule.

Match the entire case-sensitive relative path. Literal segments match exactly. A single `?` consumes one code point inside a segment. `*` consumes zero or more characters inside the segment. The whole segment `**` consumes zero or more path segments. Reject empty, rooted, drive-prefixed, dot, parent traversal, backslash, trailing slash and embedded double-star forms. Also reject unsupported bracket, brace, negation and tilde syntax. Reject bad input at settings ingestion. Never pass patterns to the shell, expand them across the disk or turn them into unbounded regular expressions.

One way to implement the specified bounded dynamic program is to track reachable path positions after each pattern segment. Start with only zero consumed. For `**` retain every previously reachable position and propagate forward to consume complete segments. For a normal segment advance exactly one position when the character matcher succeeds. In that inner matcher, `*` takes either the previous pattern row at the same character or the current row one character earlier. A literal or `?` advances diagonally by one. Initialize empty prefixes carefully so `patches/**/*.py` can match `patches/a.py`. Accept only when both inputs are exhausted. Reuse rolling rows, compile each unique pattern once per accepted layer and check cancellation while matching.

| Policy pattern | Relative input | Expected result |
|---|---|---|
| `patches/**/*.py` | `patches/a.py` or `patches/v1/a.py` | Match |
| `patches/**/*.py` | `other/patches/a.py` | No match |
| `**/test_?.py` | `test_é.py` | Match one code point |
| `**/test_?.py` | `test_ab.py` | No match |
| `**` | Unknown path for an inline snippet | Unknown for listed rules |
| `legacy/**` | `Legacy/x.py` | No match |
| `a/**b` | Any | Reject pattern before installation |

A known configured suppression for a group can be resolved without comment facts. Unknown path suppression still matters when evaluating an unsuppressed ordinary finding. Treat a missing relative path as unknown, even for a whole-root pattern.

##### 8.2 Build the comment index once, only when needed

`build_suppression_index(ctx, registry)` consumes real parser tokens. Python and patch comments use `#`, JS uses `//` or block comments. Host JSON has no comment tokens. Only eligible mapped JS code inside JSON can carry a unit-local comment. Exclude Python strings, JS regex literals and templates, ordinary JSON strings, untrusted error-node text and patch `execute:` payloads. Index physical lines in the root or decoded logical lines for the particular embedded unit.

```mermaid
flowchart TD
    Token["Proven comment token"] --> Strip["Remove delimiters and block decoration"]
    Strip --> Grammar{"Valid directive segment?"}
    Grammar -->|No| Ignore["Ignore invalid segment"]
    Grammar -->|Yes| Pos{"Standalone?"}
    Pos -->|Yes| After["Immediately following line"]
    Pos -->|No| Same["Same or closing line"]
    After --> Key["Index by source, unit and target line"]
    Same --> Key
    Key --> Canon["Canonical group decision"]
    Key --> Upstream["Per-branch selector decision"]
```

The bounded token-body scan starts at the beginning of a trimmed comment or after a literal semicolon or same-language comment marker. Horizontal whitespace is space or tab. Respect balanced single, double and backtick quoted examples. An unterminated quoted example cannot form a valid directive segment. End a selector list at its segment boundary or explicit ` -- ` explanation delimiter. A single-line block is eligible. In a multiline block accept a directive only on its final content line, after conventional leading star decoration is removed. Associate it with the closing line.

```text
canonical-id  := FR-[A-Z]+-[0-9]{3}
upstream-id   := [A-Za-z0-9_-]+
selector-list := id (hws* ',' hws* id)*
upstream      := 'nosemgrep' (hws* ':' hws* selector-list)?
canonical     := 'frappe-ignore' hws* ':' hws* selector-list
hws           := space or tab
```

Require exact case and known registrations. A valid list can contain an unknown but grammatically well-formed selector alongside a known one. Keep only known applicable selectors. A wholly unknown list must never become blanket suppression. A malformed list, trailing comma, bare `frappe-ignore` or empty `nosemgrep:` suppresses nothing. Bare `nosemgrep` is the one supported upstream blanket form. Upstream names are never aliases for the configuration map.

Determine whether only horizontal whitespace surrounds the comment on its boundary lines. A standalone token applies to the immediately following line, with no skipping of blank lines or another comment. EOF has no following target. A trailing or inline token applies to its own closing line. A block before code on the same line is inline. Never scan the whole span of a multiline finding for a matching directive.

##### 8.3 Trace one canonical key through three kinds of suppression

Take a controlled fixture with validated `FR-SEC-001/native-sql` and `FR-SEC-001/upstream-sql` records for the same call. Use the already-proven supports to isolate the policy behavior. Later real SQL recipe tests must independently prove the call facts. Both support records have the same canonical subject. Their evidence fields, primary spans and suppression anchors can differ.

| Directive associated with the applicable anchor | Native support | Upstream support | Findings for this key |
|---|---|---|---|
| None | Keep | Keep | One with two supports |
| `# nosemgrep: frappe-sql-format-injection` | Keep | Remove | One with native support |
| `# nosemgrep` | Keep | Remove | One with native support |
| `# nosemgrep: frappe-manual-commit` | Keep | Keep | One with both |
| `# frappe-ignore: FR-SEC-001` | Remove | Remove | Zero |
| `# frappe-ignore: fr-sec-001` | Keep | Keep | One with both |
| Valid configured suppression matching the call's source and canonical rule | Remove | Remove | Zero even if comment facts are unavailable |

Group canonical suppression considers the subject start and the union of valid support anchors for this key. An upstream suppression must match the actual branch anchor and cover every selector of that branch. A branch with no upstream selector always survives an upstream-only directive. A second call on an unrelated line belongs to another key. The single upstream-backed branch of FR-CR-008 has no invented native duplicate to retain.

For embedded code, two strings may both contain a decoded line zero. Their raw unit spans differ. Index each with the enclosing source and the correct unit span, and map the root anchor back through the verified boundary array. A directive in one cannot affect another unit, even if both raw strings occupy the same physical JSON line.

##### 8.4 Handle missing comment coverage explicitly

Use the three decisions `KEEP`, `SUPPRESS` and `UNKNOWN`. A certainly matching suppression settles the affected evidence. A verified canonical suppression settles the entire group. When a canonical decision remains unknown, withhold any support whose survival cannot be proved. If all supports are certainly suppressed independently, there is no unresolved survivor. When only the upstream decision for one record is unknown, preserve independent known survivors.

C29 requires `IssueReason.SUPPRESSION_UNAVAILABLE` for affected uncertainty. The exact fixed message is `Suppression status could not be established.` Attach the affected branch and only a known capability or authorized root anchor when available. Keep `detail_code=None`. Preserve raw counts and detector states. A proven empty survivor set has count zero. Preserve the unknown count if the final count cannot be established. Do not convert uncertainty to zero just to satisfy a serializer.

No candidate affected means no new issue solely because the comments provider is unavailable. A host JSON literal has a known absence of inline comments. Mandatory syntax bypasses this entire phase. Test P06-T22–T34, including the distinction between a missing provider with no evidence and an undecidable suppression for an actual finding.

#### 9. WP-03.h — Normalize findings from the remaining support

##### 9.1 Keep semantic identity stable

Use the exact `FindingKey(rule_id, source, subject_span, discriminator)`. The source is the full authorized capture identity. A primary span is a display choice. A suppression span records the matching construct. Neither can replace the semantic subject. The discriminator is empty unless the approved recipe distinguishes independent violations of the same subject. Never use the message, severity, branch key, traversal index, timestamp or text hash to force uniqueness.

```mermaid
flowchart TD
    Raw["Validated raw supports"] --> Keys["Partition by FindingKey"]
    Keys --> C{"Canonical suppression?"}
    C -->|Yes| Drop["Remove group"]
    C -->|No or uncertain| Per["Resolve each upstream support"]
    Per --> Safe["Keep only proven survivors"]
    Safe --> Review["Check causal conflicts"]
    Review --> Order["Deduplicate and rank proof"]
    Order --> Format["Format once and union related locations"]
    Format --> Result["Sort findings and fill coverage"]
```

Policy uses the same bound registry and immutable effective settings as selection. Validate that all supports correspond to authorized selected branches. A returned disabled match indicates a contract violation. It is unsafe to treat that defect as a normal user suppression.

After suppression remove exact duplicate supports by their full typed values, including branch reference, kind, subject, primary, suppression anchor, discriminator, proof, fields and related locations. Keep independent branches and distinct proofs. Rank by `(proof_rank, primary.start, primary.end, branch_key, typed_evidence_sort_key)`. Exact and confirmed syntax rank 0, recovered proven evidence ranks 1. Choose the first surviving primary. Call the declaration formatter once with the sorted surviving tuple. If it fails or returns an invalid or empty message, withhold the finding, add a sanitized issue and retain partial status.

Apply the one effective canonical severity. Deduplicate authorized related spans by source identity and span, then sort deterministically. Do not leak locations or values from a discarded support. Sort final findings by `(primary.start, primary.end, rule_id, subject.start, subject.end, discriminator)`. Deduplicate issues by reason, affected branch, capability, span and detail code. Ordering by severity would reorder results after a display-only change.

##### 9.2 Test exact counts with shuffled input

Start with three validated raw records for one subject, two identical native records and one upstream. Count records before policy and distinct represented support after policy. In the following example the raw run explicitly supplies all three records.

| Scenario | Native raw | Upstream raw | Native surviving | Upstream surviving | Final findings |
|---|---:|---:|---:|---:|---:|
| Both branches survive | 2 | 1 | 1 | 1 | 1 |
| Suppress upstream only | 2 | 1 | 1 | 0 | 1 |
| Suppress the canonical group | 2 | 1 | 0 | 0 | 0 |

Shuffle the records and related spans and require equal results. Remove the support that used to provide the preferred primary. Require the message, primary and related locations to follow the remaining support. A formatter that emits prose derived from the removed branch has failed even if the count is still correct. Run the fixture with the same primary but a different approved discriminator, then a different canonical rule. Both cases must preserve distinct identities.

##### 9.3 Resolve causal overlap without relying on presentation

A proven missing DocType cannot establish that a particular field is also missing. A schema-member failure belongs to the schema recipe. An independent embedded expression can still support a field finding. An unresolved callable cannot support a signature error that requires a known signature. Conversely a resolved callable can independently fail a whitelist and a signature check. A manual commit and a separately established side-effect concern may share a location and both remain valid.

The absence or suppression of a prerequisite diagnostic never changes the underlying metadata. If two proofs make mutually exclusive claims about the same candidate, withhold the contradictory evidence, surface the contract problem and mark the result partial. There is no highest-severity winner. the exact in-plan contract and acceptance sections preserves the full approved overlap table. This checkpoint tests the common behavior without pulling later detectors into its path allocation.

#### 10. WP-03.i — Compose the service and finish inside the capture

##### 10.1 Use one neutral entry point

Inject `ContextFactory`, the immutable registry, runner and policy into `ValidationService`. The synchronous entry is `validate(request, *, cancellation)`. An engine can later share the service between its LSP controller and embedded MCP router. Standalone MCP constructs the same service against its own engine. No process-global mutable merger, second public validator or transport-specific diagnostic implementation is required.

```mermaid
sequenceDiagram
    participant H as Host worker
    participant S as ValidationService
    participant C as AnalysisContext
    participant P as DiagnosticPolicy
    participant R as RuleRunner
    H->>S: validate request and token
    S->>C: Open capture and verify source
    S->>P: Select against shared registry
    P-->>S: RuleSelection
    S->>R: Run with prepared context
    R-->>S: RuleRun
    S->>P: Apply to the run once
    P-->>S: PolicyResult
    S->>C: Freeze evidence and check currentness
    alt Current
        S-->>H: Neutral result and dependencies
    else Superseded
        S-->>H: Stale or cancelled outcome
    end
```

Start with the token check and open the context. For a successful fresh evaluation call select, run and apply once in that order. Read `PolicyResult.findings`, `coverage` and `issues`. The P06-B result shape refines the early two-value P03-A sketch. Preserve policy issues alongside capture, provider and runner issues. If a report contains a C29 issue but the service reads only `run.issues`, an uncertain suppression can incorrectly look clean.

Freeze the dependencies while the collector is active, including negative lookups, incomplete partitions and policy observations. Recheck the token and actual unpinned state before returning. Check source generation, identity, engine epoch, relevant authorization and ownership, site lifecycle, registry semantics, effective policy generation and dependencies. Keep the collector and pins scoped through finalization, then unwind once on every exit. Later consumers recheck independently because a result can go stale after it leaves the service.

##### 10.2 Pick the result status from coverage and trust

| Status | Concrete trigger | What remains usable |
|---|---|---|
| `complete` | Every configured applicable obligation has complete proof | Zero or more findings. An error is compatible with complete analysis. |
| `partial` | Independent proof exists, with an unresolved applicable branch, policy or relevant provider issue | Only proven current findings, issues and dependencies. Zero findings can still be partial. |
| `not_applicable` | Unsupported ordinary source kind or excluded participation after authorization | No success claim for the source |
| `rejected` | Invalid request, unsupported explicit snippet language, protected target or missing required authorization | Sanitized failure without source access or publishable findings |
| `failed` | Unreadable source, invalid decoding, exceeded source limit or no trustworthy analysis after fatal context failure | No fabricated clean record |
| `cancelled` | Cooperative cancellation at a request boundary | No publishable or actionable findings |
| `stale` | Superseded source, ownership, scope, policy or required dependency | Discard without clearing newer results |

If every applicable provider fails, determine whether any trustworthy required analysis remains. Losing all such proof is a failure. A proven independent result plus a failed sibling is partial. When all ordinary rules are disabled and compatible mandatory work completes, report configured coverage without implying every possible rule ran.

##### 10.3 Verify the race that motivates the design

```mermaid
sequenceDiagram
    participant A as Worker A
    participant E as Live engine
    participant B as Worker B
    participant H as Later controller
    A->>E: Pin site A and revision 17
    E->>E: Select site B and register revision 18
    B->>E: Pin B and revision 18
    B-->>H: Current B result
    A->>E: Check live identity after apply
    E-->>A: Superseded
    A-->>H: Stale without findings
    H->>H: Preserve revision 18
```

Use barriers, never timing guesses. Pause immediately after policy application. Change the selected site or source instance. Release the older worker and require no stale publication, clearing of the newer result, action offer or storage write. Repeat with an unrelated app's raw reason-only policy change and no effect on the selected source. A demonstrably unaffected request retains eligibility. If proof is incomplete, never claim a safe reuse.

The later controller can accept current complete and partial findings under its Technical verification requirements. It retains relevant partial observations. A current failed, rejected or inapplicable outcome clears the corresponding obsolete publication and exposes its status. Only an accepted eligible complete disk-source result can later enter the guarded LSP persistence queue. Live, snippet, candidate, partial and MCP requests have no such write entitlement. WP-03 has no persistent reader or writer rollout, scheduler cutover, transport change or edit side effect.

#### 11. Resource limits, verification and stopping point

##### 11.1 Bound work by what changed

P06-T77 uses a 100-app, 100,000-source bench with 1,000 indexed sources in the affected app. Establish counters for discovery reads, refresh reads, candidate sources, acquisitions, provider runs, unrelated reparses and index rebuilds. Create a previously absent policy in one app. Verify at most one initial policy read per root, one changed-root read, at most 1,000 affected candidates and zero unrelated parse or rebuild work. Then repeat with a reason-only change. Raw edit freshness should change without re-running an unaffected rule. A genuinely global semantic change can touch every participating source.

```mermaid
flowchart TD
    Event["Saved policy or host update"] --> Normalize["Validate and normalize outside lock"]
    Normalize --> Current{"Latest observation?"}
    Current -->|No| Drop["Discard superseded update"]
    Current -->|Yes| Scope["Identify affected ownership scopes"]
    Scope --> Compare{"Effective decision changed?"}
    Compare -->|No| Raw["Refresh raw edit provenance"]
    Compare -->|Yes| Advance["Advance affected generations"]
    Advance --> Priority["Prioritize open or explicit requests"]
    Priority --> Batch["Bounded indexed candidates"]
```

Bound settings before expensive matching. A repository policy has a 256 KiB ceiling and the serialized host payload 2 MiB. Allow at most 512 suppression records per layer, 128 paths and 85 rule IDs per record. A pattern has at most 512 code points and 64 segments. Invalid or oversized policy is rejected rather than truncated. Enforce both the layer limits and total byte limits. Test the exact limit and one beyond, using non-ASCII text to distinguish bytes from code points.

Preserve the four actual CPU slots per engine across expensive preparation, indexing and validation. While LSP is active reserve the interactive slot and admit at most three noninteractive workers. Nested work shares its reservation. Cancellation leaves a worker counted until actual exit. The later scheduler retains one cursor, 64-source batches, at most 512 pending diagnostic jobs and fairness after eight consecutive high-priority dispatches. This service never creates an extra pool. the exact in-plan contract and acceptance sections relates these checks to the approved budgets, measurement conditions and open Technical verification requirements.

##### 11.2 Preserve the mixed regression suite

The single existing test file in scope contains seven methods. Keep all seven. Move assertions to canonical results only as their owning behavior becomes available. During intermediate development, independent isolated service tests can coexist with the still-active legacy consumer tests. Do not disable old tests, add a runtime alias, activate both engines or update expectations solely to make a currently missing detector appear successful.

| Reference lines in `python/tests/test_schema_and_validator.py` | What to preserve or adapt |
|---|---|
| 36–166 | Sales Invoice compression and field order, including the custom field and child-table lookup |
| 167–233 | Custom JSON and fixture precedence, source metadata and field overrides |
| 234–326 | Positive bad Python and clean control, broken hook target, core context, JS usage and protected site configuration. Separate default silence and explicit VCP-10 opt-in. Denial must still conceal sensitive contents. |
| 327–380 | Property Setter allowlist and the single unresolved callable without a spurious DocType error |
| 381–423 | Live fixture and hook invalidation without disturbing schema merger behavior |
| 424–476 | Nested filters, valid and invalid column cases, exact missing hook-key DocTypes, wildcard handling and target error |
| 477 onward | Loop occurrence and location, exact suppression behavior, patch registration and helper exclusion, three distinct JS call outcomes |

In the last test the reference fixture uses `FRAPPE_N_PLUS_ONE` on the second qualifying read. The P05-B mapping is `FR-PF-001/query-loop`. Use `# frappe-ignore: FR-PF-001` on that occurrence in the migrated positive case and keep the other qualifying read visible. Preserve the behavioral intention of suppressing just the matching occurrence while updating valid syntax to the canonical ID at the authorized migration. Add a negative case for the old spelling. A test that silently keeps a legacy selector recognized by production would contradict the approved breaking change.

##### 11.3 Run only when authorized

Inspect existing code and tests in the current repository. For the selected bounded change, inspect the relevant existing tests, add the failing behavior assertion, implement the narrow behavior and document the public contracts and non-obvious invariants. Keep unrelated edits untouched.

Run the following from the local repository root with its Python environment:

```bash
python -m pytest python/tests/diagnostics/rules/test_system.py python/tests/diagnostics/test_policy.py python/tests/diagnostics/test_registry.py python/tests/diagnostics/test_runner.py python/tests/diagnostics/test_service.py python/tests/diagnostics/test_suppression.py python/tests/test_schema_and_validator.py
```

During bounded development select the relevant existing node from the exact in-plan contract and acceptance sections in that same environment. Report the exact node and input, identity of the tested tree, output and remaining proof, or the pending owner command if unavailable. Collection is insufficient. Keep full P21/P22 qualification bound to the integrated candidate and required supported cells. No agent-host installation, application test execution, dependency update, staging, commit or release was performed while writing this guide.

##### 11.4 What completion would mean

For the eventual checkpoint, demonstrate a single headless service, correct selection and evidence isolation, five verified system branches, no fabricated clean coverage, deterministic policy behavior, a complete account of the 17 admitted paths and the remaining integrated proof. Keep all 138 routed family identities tied to their owning tests. A route to a shared test file grants no permission to implement a later provider, persistence capability or adapter. Record execution in the existing RF-VT tracker and evidence ledger only.

The next **guide** is checkpoint 05, WP-04-A, the storage foundation. WP-04-B remains after the thirteen rule packages. No storage migration, field retirement, prospective overlay, host activation or implementation authorization follows from finishing this document.


### Interfaces and algorithms

Current amended predicates and schemas control. Implement shared dependencies in their owning tasks.

#### P03-diagnostics-architecture — operative technical contract

#### 1. Scope and acceptance boundary

P00, P01 and P02 (including P02-A/B) are approved. This document and its integral appendix P03-A — Request lifecycle, consistency and concurrency specify the headless validation architecture, component ownership, dependency injection, request contracts, input authorization, analysis lifecycle, failure behavior and concurrency. The existing 80 diagnostic requirements and distinct existing behaviors remain in scope; the 13 core quick actions and existing useful actions consume the same findings. 

The owner expressly allows a separate `facts/` package where necessary. Keep the P02 paths as ownership reservations, not a mandate to duplicate existing analyzers or create pass-through files. Breaking extension diagnostic contracts are allowed; no old imports, IDs, fallback engines or duplicate detectors. Preserve unrelated editor features and framework-version support. Internal planning and audits will not ship with the final implementation instructions or permanent requirements.

P04 decides parser technology, precise fact/span representation and syntax recovery. P05 decides canonical rule IDs, rule/evidence contracts and registry execution details. P06 decides policy, P07–P16 individual algorithms, P17–P18 edit contracts, P19 cache keys/invalidation, P20 wire contracts and P21–P22 verification/resources. No choice in those domains is finalized here unless it is a necessary architecture invariant. Proposed names in this document are new interfaces, not current source symbols.

#### 2. Existing source inspection and constraints

Paths are relative to the extension repository. Evidence is from the supplied snapshot; test names establish coverage intentions, not runtime results.

| Source | Actual behavior | Architecture consequence |
|---|---|---|
| `python/frappe_engine/validator.py:38–176` | `FrappeValidator` optionally creates a resolver/merger, holds `_hooks`, file reads prefer buffers; snippet validation dispatches by language; suppression applied on output | Replace with single explicit dependency-injected service; no cached mutable hook state on the service; one pipeline for files and snippets |
| `python/frappe_engine/models.py:222–272,644–660` | `BenchSnapshot` immutable by convention, with mutable nested dicts; `DiagnosticItem` holds line/col, message and optional text fix | Reference source only; use immutable capture identity and per-source fact rows; remove full snapshot in WP-04-A; move diagnostics result contracts out of root models; do not use message text as edit data |
| `python/frappe_engine/bench_graph.py:2140–2147,2415–2422,2462–2466,2724–2725` | `get_text()` checks current roots under lock, then buffer/disk; `editor_view()` pins a snapshot using `ContextVar`; `get_registry()` still returns current registry | Snapshot pin alone is insufficient; capture registry, site metadata, roots and source together; validate reads against the captured view |
| `python/frappe_engine/bench_graph.py:1154–1230` | File payloads are digests and summaries; some include text (patches/hooks), Python and DocType payloads need not contain full source | Do not assume snapshot contains all source; guarded read of needed source, verify content against captured evidence; no copying the entire repository per request |
| `python/frappe_engine/schema_merger.py:110–147,216–252` | Mutable effective-schema caches and optional fixed hook object; prepared `editor_schemas` may supply effective schema directly | Use indexed selected schema/override/child rows and request-local merger; no full prepared EditorSchemas or mutable merger cache |
| `python/frappe_engine/dep_inspector.py:124–154,174–235` | Indexed symbol resolver and static resolver; latter can read module text when indexed summary absent; no application imports | Use shared resolver; pin/index reads; instrument positive and negative lookup dependencies; missing or external source must not imply invalid target |
| `python/frappe_engine/hooks_evaluator.py:898–912` | Uses snapshot's merged hooks or computes from indexed payloads | Context owns a single hook view; do not execute hooks or rebuild for every rule |
| `python/frappe_engine/python_source.py:269–340` | Cached `PythonSource`, lazy bindings protected by locks, bounded cache with live references | Preserve shared parse cache, avoid independent per-rule parses; use immutable/request-local derived facts |
| `python/frappe_engine/js_analyzer.py:259–266,752–` | JSScan and analysis entrypoint already shared with editor features | Reuse/extend under P04; no new parser decision here |
| `python/frappe_engine/diagnostic_cache.py` | `collect_inputs` contextvar, `depend_on`, `input_signature`; shared by non-diagnostic editor requests | Move whole module as approved P02; service collects dependencies within worker, not global cross-request mutable sets |
| `python/lsp_server.py:136–139,141–216,249–490` | Editor snapshots and preparation, per-validation merger/validator, `asyncio.to_thread`, disk cache and generation checks | Keep editor state in composition root; inject document/snapshot providers into controller; centralize cache/validation semantics; do not block event loop |
| `python/mcp_protocol.py:126–145,437–480,812–849` | Caches services by selected revisions; validation reads file once to identify source and again for analysis; default MCP validation uses broader snapshot than LSP editor view | Validation must have a single captured input and explicit shared scope; don't reuse stale validation merger or change unrelated MCP tools |
| `python/frappe_engine/security.py:72–end` | Denylist, containment, normalized symlink target, regular-file and max-byte checks; empty roots mean denylist-only | Preserve security module; enforce explicit nonempty roots for path-based validation; no arbitrary filesystem reads or secret exposure |
| `python/frappe_engine/site_context.py:19–end` | SiteContext includes provenance; may return bench app list when actual site installed-app metadata unavailable | Distinguish known bench visibility from verified site installation; do not infer actual site installation from unavailable metadata |

Existing tests to retain/migrate: `python/tests/test_schema_and_validator.py::test_validator_rules_and_false_positive_guards`, `test_property_setter_allowlist_and_call_enqueue_validation`, `test_schema_merger_cache_invalidates_on_live_fixture_and_hooks`; `test_bench_engine.py::test_security_denylist_blocks_secrets_traversal_and_symlinks`, `test_prepared_schema_graph_and_diagnostics_survive_unchanged_reads`, `test_diagnostics_refresh_old_syntax_results_from_sqlite`; `test_server.py::test_lsp_handshake_completion_and_diagnostics`; `test_mcp_server.py::test_streamable_http_security_sessions_and_all_capabilities`; `test_versioned_registry.py::test_v16_diagnostics_deprecated_kwarg_hook_and_non_single_doctype`. Keep non-diagnostic assertions intact.

#### 3. Architecture invariants

| ID | Invariant |
|---|---|
| A03-01 | Exactly one semantic validation pipeline; LSP and MCP are callers, not alternative implementations. Equal authorized input and context produce equal findings. |
| A03-02 | Each request observes a coherent captured source, metadata, API version and policy. A result from a superseded capture cannot publish or persist as current. |
| A03-03 | Static-only: never execute, import or evaluate arbitrary application source as code, start Bench, query a live database or alter project files during analysis. Existing bounded static hook evaluator is allowed. |
| A03-04 | Every file read and action target is subject to the existing security boundary; denied inputs are not parsed, cached or exposed through messages or logs. |
| A03-05 | Parsers and workspace metadata services remain shared. Facts are read-only structured views, not a second AST/index. One preparation per distinct source and analysis configuration per request. |
| A03-06 | Rules do not manage filesystem I/O, transport, caches, policy, global state or edits. All lookups use context services with dependency capture. |
| A03-07 | No false certainty from incomplete metadata. Distinguish missing, unknown, not applicable and analysis failure; no empty result masquerading as successful validation. |
| A03-08 | Finding identity, source span and structured evidence are independent of presentation text; actions are planned, not executed by the engine. |
| A03-09 | Cancellation, exceptions, stale inputs and skipped capabilities are explicit; never persist incomplete or failed runs as complete. |
| A03-10 | No compatibility import, legacy diagnostic ID emission, dual active runner or fallback detector. Upstream Semgrep selectors are only required suppression metadata. |
| A03-11 | No shared mutable request facts, hook caches, or rule configuration; LSP state changes occur on its owning loop. |
| A03-12 | No new dependency from a shared parser/schema/symbol module to diagnostics; no diagnostics import of LSP/MCP/VS Code protocol types. |

#### 4. Component contracts and exact ownership

All paths below are under `python/frappe_engine/diagnostics/` unless explicitly qualified. Interfaces are architectural ports; concrete rule and wire schemas remain for P05/P20. Avoid introducing a dependency injection framework: plain constructor arguments and typed protocols/callables suffice. No global service locator.

| File | Proposed symbol/operation | Responsibility and restrictions |
|---|---|---|
| `service.py` | `ValidationService.validate(request, *, cancellation) -> ValidationResult` | Sole public headless validation entry; acquire authorized capture, prepare context, execute registry/runner, apply policy, finalize result; no publication, command execution or storage writes |
| `models.py` | `FileInput`, `SnippetInput`, `DocumentInput`, `ValidationRequest`, `ValidationResult`, `ValidationIssue`, `CancellationToken` | Transport-free immutable input/output and issue contracts; P05 elaborates Finding/evidence and P04 spans |
| `context.py` | `ContextFactory.open(request, cancellation)`; `AnalysisContext` | Acquire coherent shared view, build request-local fact/lookup providers, dependency scope, close on all outcomes |
| `spans.py` | source span utilities | Convert captured-source positions to internal spans, validate bounds; P04 decides coordinate system; adapters alone convert to wire positions |
| `registry.py` | `RuleRegistry` | Immutable rule declarations, dependencies on facts, registration validation; not the existing Frappe API registry; P05 owns contracts |
| `runner.py` | `RuleRunner.run(ctx, selection) -> RuleRun` | Dispatch once per applicable canonical rule; cancellation and rule failure isolation; deterministic raw findings; no severity/suppression policy |
| `policy.py` | `DiagnosticPolicy.select(ctx, registry)`, `apply(ctx, run)` | Resolve applicability/settings and final severity/suppression/dedup; invoke suppression module; no parsing or rule-specific detection; P06 |
| `suppression.py` | comment selection and matching | Read approved comment-token facts; no textual substring matching in strings; P06 resolves selector syntax |
| `cache.py` | headless record eligibility/identity/codec | Validate compatible complete results against dependencies, expose storage-agnostic records; P19 defines exact keys and persistence; no DB ownership |
| `facts/*` | request-local fact providers | Adapt/enrich existing analyzer outputs only where needed; no independent parser or workspace index; see §6 |
| `rules/*` | rule-specific detector functions | Existing behavior migrated into P02 concern categories; return findings with evidence via P05 contract |
| `fixes/registry.py`, `planner.py`, `edits.py`, `local.py`, `cross_file.py` | `FixPlanner.plan(...)` | Reuse context and structured evidence to construct action proposals; never apply/write/execute; P17/P18 decide contract and safety |
| `python/frappe_lsp/diagnostics.py` | `DiagnosticsController` | Request scheduling, generation checks, reverse dependency index, publication and cache writes through existing storage API; loop-owned state |
| `python/frappe_lsp/diagnostic_mapping.py` | result-to-LSP mapping | Severity/range/data conversion, structured issue presentation per P20; no detector or parsing |
| `python/frappe_lsp/code_actions.py` | action adapter | Map planner proposals to LSP supported capabilities and client approval intent; no parsing diagnostic messages |
| `python/mcp_protocol.py` | validation tool handler | Construct same request, invoke service once, serialize result and error/completeness status; keep other tools and transport ownership |

Dependency directions: adapter → service → context, runner, policy; registry → detector declarations; runner → rule contract and context; detectors → context/facts/models; context/facts → shared engine; fix planner → context/models and fix declarations; cache → model/dependency helpers. Shared modules never import higher layers. No runner ↔ registry cycle: the registry provides immutable declarations to runner; detectors do not import the registry instance that registers them. Policy's `select` precedes evaluation; `apply` is post-evaluation. Rule semantics and branch-specific applicability cannot be moved into transport policy.

#### 5. Public request and result architecture

The following pseudocode is the required architectural shape, not runnable code. P04/P05/P19 can refine field types without weakening the semantics; no parser/rule identity/wire schema is selected. New symbols use Python 3.11-compatible constructs. The only headless validation entry is `validate`; former `validate_file`/`validate_snippet` callers migrate to explicit input variants, not compatibility methods.

```python
@dataclass(frozen=True)
class FileInput:
    path: str  # authorized canonical filesystem path resolved by the service

@dataclass(frozen=True)
class DocumentInput:
    path: str
    text: str
    version: int | None  # actual editor version, None only when not supplied
    language_hint: str | None

@dataclass(frozen=True)
class SnippetInput:
    text: str
    language: str  # explicit, validated; no implicit Python fallback
    context_path: str | None = None
    doctype_context: str | None = None

@dataclass(frozen=True)
class ValidationRequest:
    source: FileInput | DocumentInput | SnippetInput
    settings: DiagnosticSettingsSnapshot  # P06 type; trusted host value
    scope: ValidationScope                # captured host site/bench selection

@dataclass(frozen=True)
class ValidationResult:
    status: ValidationStatus  # complete, partial, not_applicable, rejected, failed, cancelled, stale
    source: CapturedSourceIdentity | None
    context: CapturedContextIdentity | None
    findings: tuple[Finding, ...]
    issues: tuple[ValidationIssue, ...]
    dependencies: tuple[DependencyObservation, ...]
    coverage: CoverageSummary
```

`DocumentInput` is an internal trusted adapter input, not permission to bypass security or accept an untrusted MCP text override of a file. The engine validates its text/version against current authoritative editor state before analysis. `FileInput` reads a live buffer before disk and reports the actual origin from the same acquisition. `SnippetInput` is inline-only; an optional context path supplies context, not a command to read/replace an arbitrary file. Validate path containment before using it and never allow caller-selected path to impersonate a protected or external source. Do not infer a path, installed site, framework version, language or DocType that isn't available. Exact path/scope applicability and supported snippets (including patches) are P04/P06/P19 decisions. Unnamed snippets are not persistable and cannot offer filesystem changes without separate authorized targets.

The result's `status` is about analysis coverage, not code validity: `complete` can contain errors, and `partial` can contain no findings. `not_applicable` is an explicit unsupported/out-of-scope request, not a clean result. `rejected` covers security/invalid input. `failed` is an unexpected/unrecoverable failure or unreadable input. `cancelled` and `stale` return no publishable findings. `ValidationIssue` records a machine-readable reason, affected capability/rule if known, and sanitized message; these are not canonical detector IDs. Required syntax/core/security/I/O diagnostic behavior must be accounted for in P05 system-rule disposition. Fatal authorization rejection must be represented as a protected service outcome even when policy disables all rules; any system finding projection must not expose protected contents or enable suppression of denial. No result field contains ASTs, mutable services, raw secret source or exception tracebacks. P05 decides exact per-rule evidence and coverage schema; P19 specifies dependency serialization and identity equality; P20 maps these states to protocol results.

`CancellationToken` is a read-only cooperative cancellation interface to the service (`is_cancelled`/`raise_if_cancelled`), backed by a thread-safe event provided by the caller. No direct `asyncio.Task` inside the engine. Ordinary errors are result issues, not exceptions to clients. Programming errors may be raised within components and caught at service/runner boundaries as described in appendix.

#### 6. Facts and shared analysis design

A fact answers what is present in the source or known from metadata, not whether that behavior is a violation. A rule consumes facts, applies its own predicate and supplies evidence for its diagnostic/action. There is no need for a mirror dataclass for every existing analyzer class.

| Provider path | Reuse | Add only when necessary |
|---|---|---|
| `facts/python.py` | `PythonSource`, `Bindings`, `PythonFileAnalysis`, call/function/symbol metadata | General call and ownership/assignment/context queries not already available. Extend shared analyzer first for editor-relevant facts. |
| `facts/javascript.py` | JSScan, existing JS analysis | Shared lexical/call/expression and template access needed by diagnostics; P04 decides parser and general facts. |
| `facts/json.py` | Shared schema parsing/indexed metadata | Source-local structural nodes and approved embedded-expression views; strict JSON remains strict. |
| `facts/hooks.py` | `evaluate_hooks_text`, merged hooks, resolver, hook indexes | Source-specific hook assignments, target locations and lookup provenance; not a second hook evaluator. |
| `facts/patches.py` | `frappe_engine/patches.py` and engine lookup | Adapt shared parsed entries to context; no duplicate parser, no redundant wrapper if direct context access suffices. |
| `facts/translations.py` | Python/JS/JSON facts | Cross-language translation call/format/literal facts shared by multiple rules; no untranslated-string decisions inside fact provider. |

`AnalysisContext` exposes a request-local `facts` accessor keyed by capability (defined P04) and `lookups` for schema, symbols, hooks, patch registration and API metadata. A provider computes only once on demand for that context. All consumers see the same immutable output; recursive provider requests are a design error (dependency DAG verified P04/P05). Do not memoize different parser configurations under the same key. Do not precompute every fact for every source. The context can reuse an existing prepared analysis only when captured source text, language, path where relevant, version and analyzer configuration match exactly; mismatch means prepare with the sole selected analyzer, not a second fallback algorithm.

For example, Python endpoint metadata may already include whitelist/guest flags and parameter annotations; do not copy it into a new `FunctionFact` just to rename fields. Extend shared structure with missing ranges/ownership, then let security and API rules use that one representation. Add facts modules only when they implement real shared extraction or normalization responsibilities. If a reserved path proves redundant, P04 must record the disposition and reconcile P02 before final delivery, rather than creating empty modules. This clarifies, rather than changes, the approved P02 reservation policy.

Lookup results must distinguish `FOUND`, `ABSENT` (complete relevant search), and `UNKNOWN` (incomplete index, dynamic expression, external unreadable/opaque target, unavailable site metadata). An unsupported capability is not a fabricated empty collection. Unknown dynamic values are normal limits of static analysis, not automatically a request failure; rules can still make independent proven findings. A required unavailable capability or failed provider makes affected rule coverage partial. Rule-specific unknown treatment is defined in P07–P16. Absence and uncertainty still record dependencies so new metadata can cause revalidation.

#### 7. Dependency injection and service construction

- Composition roots: `lsp_server.py` constructs one validation service for its `FrappeEngine` and hands it to `DiagnosticsController` and embedded MCP router; standalone MCP composition constructs the same service using its own process's engine. One implementation, not a cross-process singleton. Exact transport construction signatures and settings notification shapes are P20.
- `ValidationService` receives `ContextFactory`, immutable registry, runner and policy dependencies by constructor. `ContextFactory` receives the existing engine and shared resolver/merger construction functions and source preparation provider. No implicit `DepInspector()`/`SchemaMerger()` creation inside rules. Use request-local mutable instances with captured view, shared immutable/indexed data and existing bounded parse caches. Never share a mutable merger across concurrent requests with different site/version context.
- The same `DiagnosticSettingsSnapshot` and `ValidationScope` originate from trusted host configuration for both LSP and MCP validation. MCP validation uses the selected editor/site view when running on the same engine with that configuration; standalone uses its explicitly configured scope. Do not change scope semantics of non-validation MCP tools. Parity is for identical source, version, scope and settings; never compare two different sites as though equivalent. P20 defines how standalone gets settings and how scope is reported.
- Keep existing `FrappeEngine` as index/storage owner. Introduce shared capture support in `bench_graph.py` and, if required, a shared read-only capture type in root `models.py` (both already MODIFY in P02-A); no diagnostic types imported by engine. Preserve `editor_view` users and existing editor features. Appendix defines capture operations, no broad engine redesign.
- Cached parsed sources are safe to share only under existing locks/read-only conventions. Dependency capture is established inside worker execution, resets on exit, never inherited as a mutable set by another request. P19 owns persistence and full dependency key definitions.
- Quick fixes receive authorized source identity plus finding/evidence and current captured context; a changed source requires revalidation, not a stale edit or fuzzy search on messages. Only the VS Code adapter/command workflow can apply confirmed changes. No action executes during analysis.

#### 8. File and symbol changes for the eventual implementation

| Existing | Disposition under P02 |
|---|---|
| `validator.py:FrappeValidator` and helpers | Remove at atomic consumer cutover. Extract system, schema, API, hooks, transaction, performance, patch etc. semantics into approved `rules/` modules. New `ValidationService` does not reproduce the monolithic detector branches. |
| root `models.py:DiagnosticItem` | Remove and replace by new diagnostic contracts; update all consumers and serializers together. Shared capture type permitted only if lower-layer neutral. |
| `diagnostic_cache.py` | Move to `dependency_tracking.py` in M1; preserve non-diagnostic capture users. |
| `bench_graph.py:editor_view,get_snapshot,get_registry,get_text` | Retain shared ownership, extend capture/read consistency as specified in appendix; no protocol dependencies; retain unrelated indexing APIs. |
| `schema_merger.py`, `dep_inspector.py`, `hooks_evaluator.py` | Reuse; add necessary capture/dependency-aware behavior within shared service boundaries, no second index. |
| `lsp_server.py:_validate_diagnostics,_compute_diagnostics,_publish_diagnostics*` | Replace diagnostic control logic in `frappe_lsp/diagnostics.py`; preserve document preparation, editor dependency index, lifecycle registrations. |
| `mcp_protocol.py:_make_services,_tool_validate_file` | Remove validator from mutable cached service tuple, update all tuple consumers; validation uses injected service once. Preserve non-validation tools. |
| `security.py` | Retain unchanged; enforce its guards with captured roots and explicit nonempty-root check in calling boundary. No direct file reads that bypass it. |
| `typescript/src/extension.ts`, settings/actions modules | Later P20 composition and settings/action integration only; not new parser or validation logic. |

Ordered recipe (design, not executable work package): (1) establish shared capture and dependency-tracking migration; (2) add immutable request/result contracts and context providers with test doubles; (3) prepare runner/policy and migrate baseline detector behavior after P04–P16 contracts; (4) wire one validation service into both adapters in the atomic M3–M5 cutover, migrate existing tests and remove old class/model/imports; (5) connect cache/actions/scheduling per their designs; (6) verify full regression and package exclusions. P24 determines buildable batches; never commit a broken consumer or a second active validator. No source changes now.

#### 9. Architecture acceptance tests

New paths are approved P02 test reservations. P21 will select fixtures and exact test commands; these tests define required observable architecture behavior and may be implemented using fakes around the real ports. No parser or canonical diagnostic ID needed for these cases; use test-only rule declarations and synthetic findings.

| Test path (under `python/tests/diagnostics/`) | Named test and required result |
|---|---|
| `test_service.py` | `test_file_and_document_use_same_pipeline`: same authorized text and scope, one source prepare and identical finding content for both. |
| `test_service.py` | `test_snippet_requires_explicit_supported_language`: missing/unknown language rejected; no Python fallback. |
| `test_service.py` | `test_denied_path_never_reaches_parser`: protected, escaping/symlink, empty roots and forged DocumentInput; no source/fact reads, no persisted result, sanitized rejection. |
| `test_service.py` | `test_shared_fact_provider_runs_once`: two test rules demand same capability; one preparation, one fact extraction, no mutable cross-request data. |
| `test_service.py` | `test_unknown_metadata_is_not_missing`: incomplete index and dynamic values cannot yield false missing-target finding; coverage reflects unavailable mandatory capability. |
| `test_service.py` | `test_status_distinguishes_errors_from_failure`: complete run with a code error, partial run with no findings, and rejected/failed inputs remain distinct. |
| `test_runner.py` | `test_independent_rule_survives_rule_exception`: failing detector isolated; independent finding preserved; partial result never cache eligible. |
| `test_runner.py` | `test_cancellation_stops_additional_rules`: cancel between rules; no actionable/publishable result and dependency scope released. |
| `test_service.py` | `test_context_releases_dependency_scope_after_exception`: next request starts fresh; no leakage. |
| `test_mcp_validation.py` | `test_mcp_reads_source_once_and_reports_actual_origin`: instrument acquisition, live buffer wins; no duplicate read solely for origin. |
| `test_lsp_diagnostics.py` | `test_lsp_and_mcp_equal_context_parity`: compare normalized headless finding fields, not wire encoding; same context exact equality. |
| `test_fix_planner.py` | `test_planning_has_no_workspace_side_effects`: verify no write/command call and stale evidence refused. |

Appendix adds capture/concurrency/cache boundary tests. Preserve the named baseline tests in §2 and P02-B. Runtime validation is NOT RUN; no dependencies installed. Exact test execution remains in local test environment under P21/P24.

#### 10. Decisions, dependencies and review gate

| Decision | Proposed P03 disposition |
|---|---|
| D03-01 | Single typed `validate` service with explicit input variants and transport-free coverage/result status. |
| D03-02 | Captured coherent site/bench view, registry and authorized source; request-local providers and mutable lookups. |
| D03-03 | Conditional facts modules; existing analyzers and models are primary, no wrappers without value. |
| D03-04 | Same validation scope/settings for LSP and MCP when configured identically; preserve other MCP tool scope. |
| D03-05 | No result publication/cache on stale/cancelled runs; partial results visible as partial, not reusable complete records. |
| D03-06 | No implicit snippet language, no unauthorized file or path context; denial not a configurable rule. |
| D03-07 | Worker-side cooperative cancellation, loop-side generation/publication, request-local dependencies, no global analysis lock across rule execution. |

E02 architecture/safety receives proposed resolution in P03/P03-A; capability implementation remains P04. E03–E15 remain owned by their approved design stages. No change to P02 paths, except explicit future reconciliation of reserved unused fact modules. P04 must define language fact contracts and exact coordinate conversions, malformed/incomplete source capabilities and provider DAG; P05 must define declarations, per-rule coverage and canonical identities; P06 must implement policy on this boundary; P19/P20 must refine capture tokens/cache/wire mapping without weakening the invariants. P23 checks consistency before P24 delivers self-contained final instructions.

Review checklist:
- [x] Inspect actual engine, shared services, LSP/MCP source and existing tests.
- [x] Define ownership, dependency direction, request/result and DI boundaries without parser or rule identity choices.
- [x] Define fact reuse, static analysis and security constraints.
- [x] Specify lifecycle/error/concurrency and verification in appendix.

- [ ] Runtime verification after implementation authorization.

Master planning tracker

#### P03-A-request-lifecycle-and-concurrency — operative technical contract

#### 1. Why capture must be coherent

`FrappeEngine.editor_view()` in `python/frappe_engine/bench_graph.py:2415–2422` sets `_EDITOR_SNAPSHOT` for the calling context. `get_snapshot()` honors that pin, but `get_registry()` reads `self._registry`, `get_text()` reads current buffers/disk under the lock, `is_lsp_enabled()` reads current disabled-app configuration, and `allowed_roots()` defaults to current discovery. Some static symbol lookups call `_analyze_module()` in `dep_inspector.py:124–134`, which reads source when indexed summaries are absent. A snapshot reference by itself does not therefore guarantee consistent data. `McpProtocolRouter._make_services()` at `python/mcp_protocol.py:126–145` caches mutable services by a subset of revisions and does not pin a validation view. `_tool_validate_file()` reads twice. `lsp_server.py:_publish_diagnostics_async` already compares generation, document identity and payload identity; preserve the intent and extend it to the complete capture. Existing `get_snapshot()` and read paths serve other editor functionality, so do not globally change their default semantics or duplicate the workspace index.

#### 2. Shared capture and access contract

Add generic analysis-capture support to the existing `python/frappe_engine/bench_graph.py`; if a data class is required it belongs in root `models.py`. Do not import diagnostics. Proposed shared operations:

```python
# Shared engine boundary (proposed; P19 fixes exact identity representation)
def capture_analysis_view(self, *, site_scoped: bool) -> AnalysisView: ...
@contextmanager
def analysis_view(self, view: AnalysisView): ...
def is_analysis_view_current(self, view: AnalysisView) -> bool: ...
def read_analysis_source(self, view: AnalysisView, path: str) -> AnalysisSource: ...
```

`AnalysisView` owns a bounded lease and `IndexIdentity` (SIDX-01), including selected site and bench-wide lookup scopes within one pinned SQLite transaction, captured API registry, selected SiteContext/provenance, effective disabled-app selection, canonical allowed roots and engine lifecycle/configuration identity. Establish identity and read token under the existing publication barrier, then release lock before I/O/evaluation. Bind the active capture in the owning worker, reset ContextVar in finally; nested getters use the same capture, not `get_snapshot()`. WP-03 defines the neutral port and tests; WP-04-A replaces all live consumers atomically. Unknown site metadata cannot prove installation. No alternate scope or validator on failure.

Capture is a read-only view, not a new persistent index. The exact revision/digest/version fields and equality strategy are owned by P19. Required semantics: engine replacement/reinitialization, registry change, site/disabled-app switch and relevant index/source updates invalidate the applicable view. Equal revision numbers across distinct engines/views do not prove equality. Currentness checks must compare against the engine’s actual current unpinned state under lock, not `get_snapshot()` while the captured ContextVar is bound. Ordinary reads do not themselves mutate the snapshot. Unrelated changes may conservatively invalidate an in-flight request; P19 may optimize using proven complete dependencies. Snapshot dictionaries and nested payloads are never mutated by diagnostics. Existing shared publication must remain atomic; add a targeted regression if a snapshot producer mutates previously captured data.

##### 2.1 Source acquisition (`diagnostics/context.py`)

1. Check cancellation and validate request shape. Trusted host supplies scope and settings; input supplies content or path, not authority. Capture shared view as above. Nonempty authorized roots are required for all path-based input; no path I/O if roots unknown. Inline snippets with no context path may run structural rules without a discovered bench; metadata-dependent applicability is explicit.
2. For a path, enforce `security.assert_path_allowed(raw_path, captured_roots)` on the raw lexical and resolved path, retaining the canonical identity. Recheck current authorization before any filesystem access if roots/configuration changed; stale or denied rather than expanding authority. Preserve existing denylist, path containment and regular-file guards. An empty roots tuple must not turn this into unrestricted disk access. A denied context path is rejected, not silently removed.
3. Resolve target eligibility from trusted scope and supported source kind. P04/P06 define the exact recognized path/extension/language table (include exact `patches.txt` not generic plaintext); use one shared classification contract. A mismatched explicit language/path must not be reinterpreted as Python. Reject invalid explicit inputs; an unsupported normal workspace file is `not_applicable`. P20 defines whether disabled/untracked paths are scheduled; service still enforces captured authorization.
4. For `FileInput` call `read_analysis_source(view, path)` once, extracting the existing `get_text()` read semantics rather than duplicating path handling. The new lower-layer operation returns immutable text, actual origin, buffer version if live, and disk stamp/content digest if disk; its result type is transport-neutral. Capture buffer text/version under the engine lock with metadata; for disk, capture authorization and expected identity under lock, use existing `safe_read_text` outside the capture lock, then recheck current state and file identity under the lock. Verify read identity against captured indexed digest/text when available. Existing non-diagnostic `get_text()` callers retain their semantics. This is a single guarded source acquisition, not an alternative parser or old-validator adapter. Do not read merely to discover origin. For `DocumentInput`, verify the submitted immutable editor snapshot is the current authorized buffer, or that the trusted editor adapter has completed registering it in engine state. If registration is pending, report stale/defer scheduling; do not parse mismatched content with an older index contribution. Do not accept untrusted text as a file override. For `SnippetInput`, use its exact content; path is context only, no source acquisition from it.
5. Apply source size limit to disk, live buffers, and inline text consistently (existing disk default 2,000,000 bytes; exact byte accounting and configurable resource limits P22). Do not truncate and analyze as if complete. For disk content, record file stamp/content digest; if observed change during acquisition or a captured indexed digest differs, return stale and request normal reconciliation before a new run. Do not mutate index directly from the service. If the source is valid and authorized but not represented in the index, capture it independently and make metadata-dependent conclusions only where supported; its result is nonpersistable until identity is established. No fallback parser.
6. Return immutable captured source (canonical path or virtual snippet identity, exact text held only request-local, actual origin, language, source version/digest as available). Captured source identity in result excludes raw text. Do not hold engine lock over parsing or rule execution.

##### 2.2 Shared metadata lookups (`diagnostics/context.py`, shared services)

Construct request-local DepInspector and SchemaMerger over the same capture and selected SQL lookups; do not use full prepared EditorSchemas or merged hooks. `get_effective_doctype()` queries only relevant rows; installed-vs-available compares site membership and Bench-wide lookup in same pinned transaction, without a second effective schema or catalogue copy. Hook and override precedence uses qualified captured app order. Do not execute hooks or conflate unknown/dynamic registrations with absence.

Static symbol resolution remains in `dep_inspector.py`, not in rules. Prefer its indexed representation for bench-owned symbols; if an indexed summary lacks necessary source information, acquire source through the shared guarded acquisition with verified identity, then use the chosen shared analyzer. No untracked live reads of a bench target under a pinned snapshot. When source/index is not sufficiently current, record unknown/stale as appropriate, never fabricate an absent symbol. Existing external package resolution stays static and bounded, must respect the shared resolver's security constraints and must not import modules. External observations without stable reproducible signatures are nonpersistable; P19 defines dependency identity and P04/P07–P16 define exact supported external capabilities. No arbitrary dependency target reads by rules. An unresolved dynamic or binary target is unknown rather than absent unless a rule explicitly requires and can prove a missing reference.

Capture dependencies for positive and negative schema/symbol/hook/patch/registry/path lookups. `depend_on()` is lower-layer instrumentation and remains available to existing shared services. Where existing methods omit dependencies (e.g. indexed resolution of missing symbols), extend their shared path or record at the context lookup boundary. Never record only successful matches. P19 defines stable signatures and invalidation, including unknown-to-known transitions and site/catalogue changes. All request observations come from the worker's own `collect_inputs()` scope. Nested editor requests may not share mutable dependency sets with diagnostic tasks. No cache key or serialized signature format is finalized in P03.

#### 3. Validation lifecycle

`ValidationService.validate` in `diagnostics/service.py` is synchronous, transport-neutral, and called from the host's worker context. Pseudocode expresses ordering; final types are refined by P04/P05/P19. A context factory may raise typed internal aborts for expected noncomplete outcomes; the service translates them into results. It must never leak raw exception messages to the client.

```python
def validate(request, *, cancellation):
    try:
        cancellation.raise_if_cancelled()
        with context_factory.open(request, cancellation) as ctx:
            # open establishes capture, authorization and dependency scope;
            # source preparation and facts are memoized and demand-driven.
            selection = policy.select(ctx, registry)
            run = runner.run(ctx, selection)
            findings, coverage = policy.apply(ctx, run)
            cancellation.raise_if_cancelled()
            if not ctx.is_current():
                return stale_result(ctx.identity)
            return ctx.finish(findings, coverage, run.issues)
    except CancelledAnalysis:
        return cancelled_result()
    except StaleAnalysis:
        return stale_result()
    except ExpectedInputFailure as exc:
        return sanitized_input_failure(exc)
    except Exception:
        # log a sanitized operational event; no source/secret/path payload
        return failed_result()
```

All internal helper names are proposed responsibilities, not final rule or transport names. `ContextFactory.open` closes dependency and view contexts even if preparation fails. `policy.select` operates on captured applicability (language/path/settings/framework) and required facts; it does not run detectors. Syntax preparation exposes parse status and reliable regions to the runner. A required syntax/system finding cannot be lost because ordinary rules are disabled; P05/P06 designate nonconfigurable service protections and syntax behavior. A malformed document can produce reliable syntax findings; affected semantic checks are skipped/partial where facts unavailable, not rerun with text regex. P04 decides whether a single chosen parser can supply reliable partial regions. No rule runs a different parser on failure. `runner` handles individual rule/provider failures, retains independent proven findings, tracks affected coverage, checks cancellation at boundaries and yields a deterministic result. `policy.apply` handles configured severity, allowed suppression and overlap once; P06 defines exact order and precedence. No write, publish, command execution or SQLite persistence here.

```mermaid
sequenceDiagram
    participant H as LSP or MCP host
    participant S as ValidationService
    participant C as ContextFactory / shared engine
    participant R as Policy and runner
    H->>S: validate(request, cancellation)
    S->>C: capture view and acquire authorized source
    C-->>S: context and dependency scope
    S->>R: select applicable rules
    R->>C: request shared facts and metadata
    C-->>R: facts / known or unknown observations
    R-->>S: findings, coverage, issues
    S->>C: verify captured view and source current
    C-->>S: current / stale
    S-->>H: immutable result
    H->>H: recheck before publishing or persisting
```

An authorization/unsupported-input failure occurs before analysis. Result construction occurs while dependency scope is available; `finish()` freezes dependency observations and coverage. Service currentness test is necessary but not sufficient: host rechecks at use, because source may change between service return and publication. No synchronous fallback path on absence of the LSP loop; normal host lifecycle controls requests.

#### 4. Error and completeness matrix

| Condition | Service status and semantics | Host behavior |
|---|---|---|
| Authorized supported file; all selected rules evaluated | `complete`, findings may be empty or contain any severity | Eligible for normal publication; cache only if P19 eligibility passes |
| All ordinary rules explicitly disabled | `complete` for configured coverage, still enforce authorization and mandatory protections | Clear superseded diagnostic state for current document; no claim all possible rules ran |
| Unsupported normal source kind | `not_applicable` | Skip; clear old published state when no longer eligible |
| Invalid request, unsupported explicit snippet language, protected path, out of scope/empty roots | `rejected`, sanitized reason; no parse or protected source read | MCP explicit error; LSP no findings on protected paths, clear old publication if applicable; no cache |
| Missing/unreadable file, size bound, decoding failure when relevant | `failed` with expected issue, no fabricated clean result; P05 maps required system I/O behavior | No successful cache record; report sanitized failure, clear obsolete source-version results |
| Syntax errors with available reliable regions | Syntax finding per P04/P05; `partial` if selected rules cannot evaluate mandatory facts | Publish reliable current findings and completeness information per P20, no complete record on partial |
| Missing metadata/index pending | `partial` when needed capability unavailable; local findings allowed; dynamic unknown alone not a failure | Schedule revalidation on readiness/dependency change; no invalid references asserted from unknown |
| Independent rule/provider raises ordinary exception | `partial`, record failure and affected scope, keep independent proven findings | Publish current proven findings with incomplete status; no complete cache record; sanitized logging |
| Capture/context failure preventing trustworthy analysis | `failed`, discard untrusted findings | Report operational issue, do not publish fabricated empty success |
| Cancellation | `cancelled`, no publishable/actionable findings | No cache writes or result publication; newer work independent |
| Source/context changed or superseded | `stale`, no publishable/actionable findings | Drop result, rely on event-driven rescheduling; do not overwrite current result |

Do not catch `BaseException`; preserve process termination and host cancellation semantics. Catch specific input/security/IO exceptions at acquisition, provider/rule exceptions at execution boundary, unexpected ordinary errors once at service boundary. `ValidationIssue` is not a second diagnostic numbering scheme. P05 determines how required system diagnostics are derived, P20 maps error/completeness metadata; no raw traceback or secret content is included in protocol output. Logs use sanitized categories, rule ID where safe, host request correlation, and no source text, credentials, full query strings or denied paths. A failed or partial result must not silently reuse an older result as if newly validated. Old markers may be cleared for invalidated/failed source versions; this is lifecycle cleanup, not a valid clean analysis. P20 specifies the UI channel for operational issues and incomplete coverage.

#### 5. Concurrency and scheduling

##### 5.1 State ownership and worker execution

- `frappe_lsp/diagnostics.py:DiagnosticsController` owns per-URI schedule state, pending tasks, cancellation events, diagnostic generation/epoch, reverse dependency index, disk-result memory records and published URI tracking. All mutations occur on the owning asyncio loop. Existing server lifecycle callbacks submit notifications to that loop using the existing thread-safe dispatch pattern. `lsp_server.py` retains editor documents/preparation tasks, semantic results and editor dependency index. No back-import from controller to server.
- Controller receives immutable document snapshots and trusted host settings/site view providers, service, result storage boundary, loop/worker executor and publication callback through injection. It does not read pygls mutable document state on a worker. Only snapshot capture and source analysis happen off-loop. `asyncio.to_thread` or the existing configured executor may be reused; P22 sets exact bounded concurrency, debounce and resource limits. No unbounded queue for each keystroke/file; at most one latest pending request per target, superseded pending requests coalesced.
- LSP open/change/save/close, watcher events, scope/policy changes, index readiness, shutdown feed controller methods; event routing remains in P20. Each invalidation increments an appropriate request generation before starting new work. Timer callback checks generation and eligibility before submitting. A replacement cancels previous task and signals its thread-safe token. `Task.cancel()` alone cannot stop already executing thread work; token + completion gate is mandatory. Do not block the event loop waiting for a worker to honor cancellation.
- No global lock around rule execution. Engine lock only for brief capture/metadata publication/read boundaries, existing parser locks only for shared lazy creation; request-local facts/merger otherwise independent. Never await, call transport, or execute a rule while holding engine lock. Do not hold controller bookkeeping locks across worker submission or publication; loop ownership replaces most cross-thread mutation. Storage uses existing synchronized `CacheStore`, not a second DB.
- MCP concurrent calls use the same headless contract and per-call cancellation/dependency scope. Standalone and embedded hosts have separate process/engine lifetime as applicable; no assumption of globally synchronized settings across processes. MCP handler must not cache a mutable validation merger across calls or fall back to stale service results. Existing `call_tool()` error envelope and transport restrictions remain; P20 specifies new validation response shape. Other MCP tools can retain their own service cache.

##### 5.2 Publication and stale-result gate

For each scheduled job capture target URI/path, host generation, actual document version/identity (or indexed disk identity), settings/site selection and cancellation token. Start service with this immutable request. At completion, before mapping/publishing on the loop, require all of:

1. Controller and engine lifecycle still active, generation for target equals job generation; job token not cancelled.
2. Target remains eligible and authorized under current scope; closed/deleted/disabled targets cannot be resurrected by late worker output.
3. Open target is still the captured document identity/version/text; disk target still represents current disk/index source, is not superseded by an open document, and actual source identity matches result.
4. Captured context and required observations are still current, including settings, site/registry, source and dependency changes; P19 defines exact currentness criteria and P20 transport mapping.
5. Result is publishable (`complete` or reliable `partial` with explicit status); expected failures go through failure reporting and stale marker cleanup, not clean success. Never publish cancelled/stale results.

Check these without an intervening await before the final publication decision on the loop. A worker can finish after cancellation, a site change or shutdown; dropping it is correct. Existing `_DIAGNOSTIC_GENERATION` and per-document guards are the behavior to preserve/extend, not duplicate. If the index or settings changed after service validation, drop and coalesce a new current request via normal events. No busy-loop retries and no alternative analyzer. Workspace diagnostics use the same service and gate, iterate only eligible disk candidates, prioritize live documents, and never overwrite a current live result. Use bounded batches and cancellation between candidates (P22 decides numerical bounds; existing 64-write batching is evidence, not a new target).

##### 5.3 Persistence and dependency invalidation

`diagnostics/cache.py` owns compatibility/eligibility and record identity; `bench_graph.py` keeps storage. Only a current, complete, authorized, persistable disk-source result may be stored. Do not persist live or snippet results, partial/failed/rejected/cancelled/stale outcomes or observations with unstable signatures. Do not cache protected source text. Cache hit must be semantically equivalent to fresh validation for the current source/context/registry/policy and all positive/negative dependencies; old record formats rejected, not migrated. Cache is an optimization of the same pipeline, never a fallback engine. P19 must define keys, completeness checks, negative dependency invalidation, and serialization; store no transport-specific types.

Apply the publication gate also to accepted cache records. Queued storage writes can race index/config changes after the loop gate: P19 must provide a conditional write at the storage boundary against the applicable current file/cache identity (existing file version guards are a starting point), and scope invalidation must prevent obsolete records from ever being read as current. If exact currentness cannot be proven, skip writing. No delayed write may resurrect invalidated cache entries or reverse-dependency state. Update reverse dependency index on the loop only for accepted records; remove obsolete observations when replacing/invalidation/closing as appropriate. Preserve separate editor dependencies. External changes or unknown-to-known lookups must trigger re-evaluation when dependency evidence becomes available. P19 owns detailed mechanics and P20 event routing.

#### 6. Quick-action boundary

`FixPlanner` obtains current authorized context and verified finding/evidence from the same source, not a second analyzer. No reliance on diagnostic message text. A stale diagnostic is not authorization to edit; revalidate against the current version/context before offering a changed plan, and decline if the same required finding/evidence cannot be established. Every target (including a new file parent/path) uses security boundary, workspace/client capabilities and confirmation policy. Headless planner returns inert proposals only; action application is adapter/client responsibility. P17/P18 decide exact transforms, risk classes, preconditions, source identities, workspace edit ordering and revalidation; P20 maps command handling. Neither validator nor planner runs Bench, edits files, or exposes protected sources. No compatibility quick-fix dispatcher.

#### 7. Architecture verification scenarios

Concrete named tests below supplement parent tests. P21 chooses fixture organization and exact execution commands. Use controllable barriers/fakes for races, not wall-clock sleeps; 

| Path under `python/tests/diagnostics/` | Test | Setup and expected result |
|---|---|---|
| `test_service.py` | `test_capture_pins_registry_and_site` | Capture site A/version A, switch to site B/version B mid-analysis; no mixed lookup, result stale rather than current. |
| `test_service.py` | `test_index_digest_mismatch_is_stale` | Indexed digest for old content, guarded disk read returns new content; analysis does not publish as current, no forced reindex inside service. |
| `test_service.py` | `test_document_snapshot_must_match_registered_buffer` | Editor text v2 but index/buffer v1; old source not validated as v2; newer coherent request succeeds. |
| `test_service.py` | `test_snippet_without_bench_can_run_structural_rules` | No path/root/site; explicit supported language; local facts evaluated, unavailable metadata marked when needed, no filesystem access. |
| `test_service.py` | `test_missing_site_metadata_not_proof_of_installation` | SiteContext provenance only bench list; no assertion of installed/not installed without evidence. |
| `test_service.py` | `test_parallel_views_do_not_leak_dependencies` | Two threads, separate site snapshots, different lookup sets and merger state; identities/findings/dependencies isolated; scope restored afterward. |
| `test_service.py` | `test_shared_snapshot_not_mutated` | Compare snapshot payloads and shared schema data before/after rule execution including failure; no mutation. |
| `test_runner.py` | `test_failed_fact_skips_only_dependent_rules` | Provider raises, two dependent rules skipped, unrelated rule still runs, partial and nonpersistable. |
| `test_lsp_diagnostics.py` | `test_late_worker_cannot_overwrite_newer_document` | Block v1 worker, complete v2 then unblock v1 even if it ignores cancel; only v2 publishes. |
| `test_lsp_diagnostics.py` | `test_site_or_policy_switch_invalidates_pending_result` | Same text/version, switch scope/settings while worker blocked; old result dropped and current request scheduled. |
| `test_lsp_diagnostics.py` | `test_close_delete_disable_shutdown_drop_pending_work` | Parameterized lifecycle events, release worker; no resurrected diagnostic publication/cache write. |
| `test_lsp_diagnostics.py` | `test_workspace_job_cannot_overwrite_open_buffer` | Disk candidate becomes live during analysis, disk output dropped; open result wins. |
| `test_lsp_diagnostics.py` | `test_partial_and_failure_not_reported_as_clean` | Partial reliable result then fatal error on newer source; no fake complete result and no stale markers presented as current. |
| `test_cache.py` | `test_noncomplete_and_external_unstable_results_not_persisted` | Parameterize all disallowed status/origin/dependency combinations; no storage call. |
| `test_cache.py` | `test_delayed_write_cannot_resurrect_invalidated_record` | Queue a complete record then change file identity/scope; conditional write/read validation rejects old currentness. |
| `test_cache.py` | `test_negative_lookup_dependency_revalidated` | Missing target on complete index then target added; old dependent result invalidated. |
| `test_mcp_validation.py` | `test_concurrent_mcp_and_lsp_use_same_rules_without_shared_mutable_context` | Same authorized context and source concurrent requests, normalized findings equal, dependency scopes independent. |
| `test_mcp_validation.py` | `test_rejected_path_and_internal_error_are_sanitized` | Protected path, injected exception containing sensitive sentinel; no sentinel in protocol result or diagnostic logs. |

#### 8. Handoff and constraints

P04 establishes concrete source facts, parser choice, incomplete syntax, coordinates, capability DAG and support classification. P05 establishes registry/runner/evidence/result detail and system diagnostic dispositions. P06 establishes rule configuration and suppression. P19 establishes exact capture identity, result/cache/dependency signatures, invalidation and conditional storage semantics; it must not weaken authorization, completeness, stale/cancellation invariants. P20 establishes concrete LSP/MCP request/result and settings/issue transport and lifecycle entrypoints. P21/P22 establish test fixtures, execution commands, resource bounds and measured acceptance. P24 consolidates only accepted executable instructions, not this internal design history. No source code or dependencies changed; all runtime tests NOT RUN.

Parent P03 · Master planning tracker

#### P05-rule-contracts-registry-and-runner — operative technical contract

#### 1. Scope and approved dependencies

Implement one concern-based rule registry for the headless `ValidationService` under the approved P02 file structure. This specification refines P03's request/result/service architecture and P04's source maps, typed fact capability DAG and parser contracts. P04 is approved subject to P22 native packaging and grammar feasibility; this document does not reopen parser selection. P06 owns severity, detailed settings, path/version applicability, suppression syntax/precedence and final overlap policy. P07–P16 own individual detection predicates and exact edge cases. P17–P18 own action plans and edit preconditions; P19/P20 own persistence and wire schemas. No code or dependencies changed.

Read the proposed catalogue P05-A, internal crosswalk P05-B and execution/acceptance appendix P05-C as one approval unit. 86 canonical rules, 127 obligation branches, 14 concern modules; 80 original requirements and 25 existing IDs accounted for (23 map to rules; authorization/I/O become protected service outcomes). Branches are not independent configurable rules or extra emitted codes. No origin-specific FR-SG/PY/JS namespace or legacy compatibility. Upstream exact suppression selectors are per branch, not aliases. Canonical IDs are proposed until this document is approved; after approval, changes require explicit change control.

#### 2. Existing implementation and migration boundary

The current `python/frappe_engine/validator.py` emits 25 literal IDs from `validate_file`, `_validate_python`, `_validate_js`, `_validate_json`, `_validate_call_schema`, `_validate_callable_call`, `_validate_hooks_py`, `_check_core_modification` and `_check_unregistered_patch`. `_filter_ignored` and `python/lsp_server.py:_compute_code_actions` currently depend on legacy IDs or messages. `DiagnosticItem` lives in root `models.py`; it combines line/column, message, severity and optional suggested fix. This is replaced, not wrapped. `registry/` is Frappe API metadata and remains separate. New rule registry must not copy it. Shared `PythonSource`, JS analysis, `schema_merger`, `dep_inspector`, `hooks_evaluator`, `bench_graph` and dependency tracking provide existing facts/lookup services. The `require_whitelist` boolean in current callable detector spans multiple caller roles; split resolution rules by caller, retain required-argument checking separately. Existing broken-hook code combines missing path, wrong class kind and missing asset; split by cause. P05-B records source-grounded destinations and direct test consumers. No changes to unrelated editor features.

All paths in the next sections are relative to `python/frappe_engine/diagnostics/` unless specified. Declarations below are target contracts in Python 3.11-compatible pseudocode, not runnable production code. Existing P03/P04 types are reused; no duplicate definitions. Names/type values not already fixed by P03/P04 are proposed here. No placeholder detectors shipped.

#### 3. Rule declaration, branch ownership and imports

##### 3.1 Contract ownership

| Path | Required symbols / ownership |
|---|---|
| `models.py` | `RuleId`, `BranchKey`, `BranchRef`, `RuleBranch`, `RuleDeclaration`, `RuleInput`, `BranchEvaluation`, `Detector`, `SubjectKind`, `Evidence`, `RawMatch`, `FindingKey`, `Finding`, `ValidationIssue`, `BranchCoverage`, `CoverageSummary`, `RuleSelection`, `RuleRun`, related enums; extend P03/P04 result types |
| `registry.py` | `RuleRegistry`, `build_rule_registry()`; registration and validation, explicit declarations imported from concern modules |
| `runner.py` | `RuleRunner`; execute with dependency/cancellation/coverage guards |
| `context.py` | P03 context; P04 capability enum and `facts.get`; provide read-only request-scoped lookup port, exact source identity, currentness and dependency tracking |
| `rules/<concern>.py` | One named `check_*` function per canonical rule; immutable declaration records colocated with functions, no import of live registry/service |
| `policy.py` | Select and apply P06 policy using declaration metadata and branch evidence; no detector invocation within policy |
| `service.py` | Existing approved service lifecycle; construct/use registry and runner, apply policy exactly once, assemble result |
| `fixes/*` | Later consume final Finding and evidence; no inference from strings; only postvalidation actions |

Avoid registry ↔ rules import cycle: neutral contract types (`RuleBranch`, `RuleDeclaration`, `RuleInput`, `BranchEvaluation`, `Detector`) are defined in `models.py`. `registry.py` owns their construction validation and exposes them via its imported names for internal use, but rule modules import neutral types directly from models, never the registry or runner. This is dependency ownership clarification, not additional modules. `models.py` must not import context, registry, runner, policy or rules at runtime; use postponed annotations and `TYPE_CHECKING` for lookup port and P04 capability enum forward references. Keep the capability enum and DAG in `context.py` as approved in P04; rule modules import that enum from context and neutral contracts from models. Context never imports declarations, registry or runner. Do not use runtime introspection to register or resolve detectors. Adapter imports only service/model types. Shared lower-level engine does not import diagnostics. No runtime plug-in discovery, filesystem scanning or auto-registration decorators with import side effects.

##### 3.2 Types and declaration

```python
RuleId = str      # validated FR-<CONCERN>-NNN, ASCII, never arbitrary code
BranchKey = str   # lower-case kebab-case, unique within rule

@dataclass(frozen=True, slots=True, order=True)
class BranchRef:
    rule_id: RuleId
    branch: BranchKey

class SourceDomain(Enum):
    PYTHON = 'python'
    JAVASCRIPT = 'javascript'
    JSON = 'json'
    PATCHES = 'patches'
    HOOKS = 'hooks'  # Python source with verified hooks.py role, not a new language
    EMBEDDED_JS = 'embedded_js'  # verified JSON expression/program units
    SUPPORTED = 'supported'  # generic source-map check across supported roots

@dataclass(frozen=True, slots=True)
class RuleBranch:
    key: BranchKey
    domain: SourceDomain
    capabilities: tuple[Capability, ...]  # includes SOURCE_MAP
    upstream_selectors: tuple[str, ...]  # exact YAML IDs, only for suppression
    applicability: BranchApplicability   # typed language/path/role/version declaration, P06 shape
    evidence_schema: EvidenceSchema     # closed subject-specific field names/types

@dataclass(frozen=True, slots=True)
class RuleDeclaration:
    id: RuleId
    title: str
    subject_kind: SubjectKind
    branches: tuple[RuleBranch, ...]
    detector: Detector
    format_message: MessageFormatter
    mandatory: bool                     # True only for FR-SYS-001
    default_policy: RuleDefaultPolicy   # exact type and values P06
```

`MessageFormatter` is a pure callable `(evidence: tuple[Evidence, ...]) -> str` owned by the detector's module. It sees only surviving validated evidence after policy and formats one concise user-facing message. No use of message to select fix, match suppression, assign identity, choose severity or deduplicate. No raw source/exception dumps. A stable title is catalogue metadata, not the finding key. Branch capability tuples are explicit, immutable and deduplicated; domain-specific capabilities in P05-A expand to P04 keys, not invented strings. `TRANSLATIONS:EMBEDDED_JS` = SOURCE_MAP, EMBEDDED_JS, TRANSLATIONS, not a new capability. Require provider DAG acyclicity and known keys. Path/site/registry applicability details are P06 values; branch declarations are the only scope declarations, never hidden duplicate global filters in detectors. Individual structural predicates may still determine a candidate's semantic context (P07–P16).

Mandatory syntax branches cannot be disabled or suppressed by ordinary rule configuration. Core advisory is ordinary rule, but path authorization is always enforced at service acquisition. Access denied and read failure are not declarations and cannot be registered as rules.

##### 3.3 Registry construction and validation

```python
class RuleRegistry:
    def __init__(self, declarations: Iterable[RuleDeclaration], *,
                 capability_graph: CapabilityGraph) -> None: ...
    def get(self, rule_id: RuleId) -> RuleDeclaration: ...
    def all(self) -> tuple[RuleDeclaration, ...]: ...
    def branch(self, ref: BranchRef) -> RuleBranch: ...
    def for_domain(self, domain: SourceDomain) -> tuple[BranchRef, ...]: ...

def build_rule_registry(capability_graph: CapabilityGraph) -> RuleRegistry: ...
```

`CapabilityGraph` is the P04 closed provider DAG, not an extra dynamic registry. `get/branch` raise `KeyError` on unknown exact identity. `all()` returns sorted immutable tuple; domain indexes store sorted branch refs with no duplicate entries; selection composes eligible domains (e.g. hooks.py is Python AND HOOKS; JSON may contain EMBEDDED_JS; SUPPORTED is generic). No unverified role inferred from text. `build_rule_registry` explicitly imports declaration tuples from the 14 approved modules and constructs once per service composition; no dynamic import of workspace modules. Detect invalid catalogue before service is usable: duplicate canonical ID; duplicate branch within rule; malformed/unknown prefix or ordinal; duplicate function ownership; missing callable/formatter; empty branches; unknown/duplicate capability; malformed or unexpected upstream selector; unsupported/inconsistent domain-capability combination; evidence schema mismatch; illegal mandatory flag; incomplete coverage of approved catalogue; unknown or cyclic provider dependency. Runtime registry contains only canonical IDs, not legacy/requirement label lookup. No silent registration overwrite; construction error prevents diagnostic service activation rather than falling back to old validator. P20 defines sanitized host reporting. Disabled settings do not remove declarations from the registry. Tests may inject a bounded synthetic registry with explicit test catalogue expectation; production build verifies approved complete canonical set. One rule ID per function even if same common helper is shared; no per-rule parser or independently cached index.

#### 4. Structured evidence and finding contracts

##### 4.1 Source-bound evidence and identity

Use P04 absolute code-point `SourceSpan` and P03 `CapturedSourceIdentity` (P19 defines exact equality/serialization). Root text positions are always host positions, including escaped JSON embedded code. Cross-file related locations carry their own authorized captured source identity; no unverified target range. A semantic subject is an exact node/literal/argument/assignment span selected consistently across all branches of a rule. Multiple branch matches on same subject may have different primary evidence spans. All same-concern branches must normalize to same subject span and discriminator for equivalent facts; distinct subjects remain distinct even when primary spans overlap. Scope per single source capture; cross-source identity is explicit, not inferred by filename.

```python
@dataclass(frozen=True, slots=True)
class LocatedSpan:
    source: CapturedSourceIdentity
    span: SourceSpan

@dataclass(frozen=True, slots=True)
class FindingKey:
    rule_id: RuleId
    source: CapturedSourceIdentity
    subject_span: SourceSpan
    discriminator: str   # empty for one concern per subject; semantic key only if necessary

class ProofOrigin(Enum):
    EXACT = 'exact'
    RECOVERED_PROVEN = 'recovered_proven'
    CONFIRMED_SYNTAX = 'confirmed_syntax'

# Closed transport-neutral scalar/tuple union; no dict, node, callable or arbitrary object.
EvidenceValue = str | int | bool | SourceSpan | LocatedSpan | tuple[str, ...] | tuple[LocatedSpan, ...] | tuple[SourceSpan, ...]

@dataclass(frozen=True, slots=True)
class EvidenceField:
    name: str
    value: EvidenceValue

@dataclass(frozen=True, slots=True)
class Evidence:
    branch: BranchRef
    kind: SubjectKind
    subject_span: SourceSpan
    primary_span: SourceSpan
    suppression_span: SourceSpan  # exact P06 branch anchor in root host source
    discriminator: str
    proof_origin: ProofOrigin
    fields: tuple[EvidenceField, ...]  # sorted unique field names
    related: tuple[LocatedSpan, ...]   # authorized, observed locations only

@dataclass(frozen=True, slots=True)
class RawMatch:
    evidence: Evidence

@dataclass(frozen=True, slots=True)
class Finding:
    key: FindingKey
    primary_span: SourceSpan
    severity: DiagnosticSeverity     # P06 enum
    message: str
    evidence: tuple[Evidence, ...]   # only surviving proof after policy
    related: tuple[LocatedSpan, ...]
```

`Finding.key.rule_id` is sole emitted ID. `source` matches result source identity; root primary/subject spans valid in that capture. `Finding` contains no AST, `FactResult`, `NodeRef` with parser object, dependency service, cached closure or edit descriptor. Exact edits use current source + typed evidence and fresh proof (P17). `ProofOrigin.RECOVERED_PROVEN` is a genuine finding in a reliable subtree of recovered source, but no executable edit until clean revalidation. `CONFIRMED_SYNTAX` is restricted to syntax rule. No uncertain findings; an unknown mandatory fact produces incomplete coverage instead. Related spans must be verified through context and recorded dependencies; absent target may not have location. No accidental public exposure of external/denied paths. Evidence values are bounded (resource limits P22), source-backed and sanitized; do not embed arbitrary source bodies or secrets. Related locations and their mapping to wire output are P20.

The subject discriminator is `''` by default. When one syntax subject has several independent same-rule violations (e.g. one call with separate missing required parameters, if rule spec chooses separate findings), P07–P16 specify a stable field/argument identity, not the branch label, message, severity, array iteration position, hash of text or occurrence count. For a duplicate dictionary key, anchor the repeated occurrence, not whole dictionary; for merged SQL use one SQL call anchor; for guest use decorated function; for manual commit use the exact commit call; for shared mutation use the mutation target occurrence with distinct caller evidence. Different canonical rules at the same span are not automatically duplicates. P06 governs cross-rule precedence and deterministic primary/message selection from surviving branches. All branch-level provenance must survive until suppression is applied.

##### 4.2 Closed evidence schema

`SubjectKind` is the closed enum of 20 values in P05-A §2 (hyphenated lowercase values). `EvidenceSchema` is frozen `required: tuple[FieldSpec, ...]`, `optional: tuple[FieldSpec, ...]`; `FieldSpec` is `(name: str, kind: FieldKind)`, with closed `FieldKind` values `text`, `integer`, `boolean`, `span`, `location`, `texts`, `spans`, `locations`. Tuple values are typed homogeneously by schema (empty allowed); reject bool as int, unknown fields and duplicate field names. Use a tuple of immutable `EvidenceField` records, not a generic dict or JSON blob. Per-subject schema below is the initial minimum schema; later individual recipes declare additional explicitly typed fields where necessary, and P17/P18 define action evidence requirements, not new runtime aliases. Branch-specific schema uses the base subject required fields plus any approved branch-specific typed fields; detector cannot emit undeclared fields. A field listed optional is omitted when unknown, never `None` interpreted as false. `reason` is a closed branch/reason code, not arbitrary prose; allow additional stable subreason values only with rule specification approval. Evidence is proof of the exact candidate, not a snapshot of the entire function.

| Subject kind | Required `name:type` | Optional `name:type` |
|---|---|---|
| syntax-region | `parser:text, error_kind:text` | `expected_token:text, error_region:span` |
| source | `source_role:text, reason:text` (for FR-SYS-002 `protected-core`, also `app:text`) | `app:text` only optional for other source branches; `module:text, patch_location:location` subject to branch contract |
| doctype-reference | `doctype:text, reference_role:text, reason:text` | `app:text, site:text, candidates:texts` |
| field-reference | `doctype:text, field:text, reference_role:text, reason:text` | `field_kind:text, child_doctype:text, candidates:texts` |
| schema-member | `member_name:text, reference_value:text, reason:text` | `source_doctype:text, target_doctype:text, field:text, member_location:location` |
| call | `callee:text, reason:text` | `resolved_callee:text, receiver:text, version:text, replacement:text, arguments:spans` |
| api-use | `callee:text, reason:text` | `resolved_callee:text, receiver:text, version:text, replacement:text, arguments:spans` |
| call-target | `target:text, caller_role:text, reason:text` | `symbol_kind:text, whitelisted:boolean, target_location:location` |
| function | `function:text, reason:text` | `decorator_span:span, owner_kind:text, parameters:spans` |
| hook-target | `hook:text, target:text, reason:text` | `app:text, target_location:location, expected_kind:text, actual_kind:text, conflicts:locations` |
| hook-key | `hook:text, key:text, reason:text` | `candidate:text, replacement:text, registration:location` |
| argument | `role:text, reason:text` | `callee:text, literal:text, operands:spans, replacement:text` |
| mutation | `target:text, operation:text, reason:text` | `owner:text, callers:spans, persistence:spans` |
| assignment | `target:text, operation:text, reason:text` | `owner:text, callers:spans, persistence:spans` |
| patch-entry | `entry:text, reason:text` | `section:text, module:text, first_entry:location, execute_location:location` |
| dictionary-key | `key:text, reason:text` | `previous:location, value_span:span` |
| reference | `name:text, reason:text` | `binding:text, replacement_binding:text` |
| json-member | `member:text, value:text, reason:text` | `object_path:texts` |
| parameter | `name:text, kind:text, reason:text` | `function_location:location, decorator_location:location, annotation:text` |
| translation | `role:text, reason:text` | `key:text, placeholders:texts, operands:spans, wrapper:text, catalogue_effect:boolean` |

There are 20 enum values (call/api-use and mutation/assignment separate); no separate wrapper types for each language. Required `function` may use a deterministic anonymous syntax identity if a rule genuinely applies to anonymous code; never fabricate a named function. Required text fields representing decoded values may be empty when semantically valid. Raw strings from workspace are not formatted as code or command strings; output is escaped by adapter. An opaque hook's source expression is not required evidence and must not be copied verbatim into a result. Typed `call-target` proof of absence comes from authoritative lookup outcome, not from a missing dictionary field. Structured reasons and actual source nodes allow guarded edits to be derived without reading diagnostic text. P05-A assigns each rule its subject schema.

##### 4.3 Example of one canonical finding with two branches

For an authorized Python call matching both `native-sql` and `upstream-sql`, emit two RawMatch evidence records sharing `FR-SEC-001` and the exact SQL call subject span. `policy.apply` may remove upstream evidence based on rule-specific `nosemgrep`, yet the independently required native evidence remains. If all evidence is filtered there is no finding. If one or more survives there is exactly one canonical finding, with its final severity determined by P06 and message based on remaining evidence. Do not assign raw match severity, mark suppressed findings as complete matches from different rules, or store legacy IDs in `Finding`. The exact SQL predicate and span extraction belong to P09/P15.

#### 5. Service-level issues and coverage

```python
class IssueReason(Enum):
    ACCESS_DENIED = 'access_denied'
    INVALID_REQUEST = 'invalid_request'
    OUT_OF_SCOPE = 'out_of_scope'
    UNSUPPORTED_SOURCE = 'unsupported_source'
    SOURCE_READ_FAILED = 'source_read_failed'
    SOURCE_LIMIT = 'source_limit'
    SOURCE_DECODE_FAILED = 'source_decode_failed'
    CONTEXT_FAILED = 'context_failed'
    CAPABILITY_UNAVAILABLE = 'capability_unavailable'
    PROVIDER_FAILED = 'provider_failed'
    RULE_FAILED = 'rule_failed'
    INVALID_RULE_OUTPUT = 'invalid_rule_output'
    APPLICABILITY_UNKNOWN = 'applicability_unknown'
    INCOMPLETE_ANALYSIS = 'incomplete_analysis'
    SUPPRESSION_UNAVAILABLE = 'suppression_unavailable'
    RESOURCE_LIMIT = 'resource_limit'
    CANCELLED = 'cancelled'
    STALE = 'stale'

@dataclass(frozen=True, slots=True)
class ValidationIssue:
    reason: IssueReason
    message: str                  # sanitized fixed host text, no traceback or denied path
    branch: BranchRef | None = None
    capability: Capability | None = None
    span: SourceSpan | None = None  # only authorized root span
    detail_code: str | None = None  # closed P04 FactIssue reason or later approved enum
```

This extends P03 without a second diagnostic numbering scheme. `rejected` access/security never reaches parser or cache even if all rules disabled. Read/decode/size failures are `failed`; malformed validly read source may yield mandatory syntax finding and partial semantic coverage. Unsupported normal files are `not_applicable`, invalid explicit snippet language rejected. Operational errors never masquerade as missing DocType, missing field or syntax violation. Coverage is branch-level and separate from final findings; see P05-C. P06 policy does not convert unavailable facts into successful checks or change terminal statuses. P19 serializes exact identities and complete eligible results; P20 decides protocol representation of issues, including old security and I/O behavior without leaking protected contents.

#### 6. Technical requirements and later work

| Decision | Proposed result |
|---|---|
| D05-01 | 86 canonical IDs, 14 concern namespaces, 127 branch obligations, one detector per canonical ID; no legacy alias. |
| D05-02 | Preserve mandatory source syntax rule; access/I/O are protected service outcomes; direct core edit and opaque hook remain distinct advisory concerns. |
| D05-03 | Preserve branch-local provenance through suppression and dedup; identical canonical subject emits once; no blanket range-only dedup. |
| D05-04 | Immutable explicit registry; typed capability requirements; no runtime discovery, global side effects or circular imports. |
| D05-05 | Source-bound structured proof and closed evidence schemas; pure message rendering; no edits or command execution in rules. |
| D05-06 | Deterministic sequential per-request runner, explicit branch coverage, failure isolation and cooperative cancellation; independent request parallelism only. |

P06 must choose exact severity defaults/overrides, branch scope/version matching, mandatory policy, comment-token suppression and precedence; it must not invent new identities without change control. Later rule docs refine evidence schema fields and subject normalization details as needed; no hidden branch capabilities or incomplete coverage disguised as clean. P21/P22 validate runtime feasibility and performance. P24 produces self-contained agent instructions and permanent repository docs, excluding planning audits and history. No implementation or runtime execution in P05.


#### Consolidated branch evidence refinements (authorized P23 correction candidate)

For DT-001, `reason` is exactly `not-indexed` or `app-not-installed`; the latter requires `app:text` and `site:text`. DT-002 reason is `missing-field`. DT-007 reason is `not-table-field` and requires `field_kind:text`. DT-003 uses the exact link-table and fetch-from reason sets in P07-B; the `<missing>`/`<non-string>` placeholders are tagged by the relevant reason, not interpreted as candidate names. DT-005 uses `function:text`, `method_span:span`, `owner_kind:text`, `is_submittable:boolean` (false), and proven `doctype:text` or `doctypes:texts`. SYS-002 requires `app:text` in addition to `source_role:text, reason:text`. TR-004 uses `format_kind:text`, not a new FieldKind; use `operand_spans:spans`, `origin_span:span` for same-source proof, `origin_location:location` for related proof and `assigned:boolean` as specified in P09-C/P16-B. Do not alias old names or manufacture missing operand spans. `suppression_span` is mandatory on each Evidence and is mapped into the captured root source, including embedded JSON. Zero-length source-level and EOF spans remain legal only for defined anchors; verified FR-SYS-001 mandatory insertion boundaries may additionally be interior, with identical subject/primary/suppression endpoints (C30). Codec, branch suppression and all constructors must use the field. The remaining per-branch reason/field closure is an implementation-blocking P23-C05 obligation; these refinements alone do not certify the full manifest.

#### C05/C06 system branch evidence refinement

For FR-SYS-001, `parser` and `error_kind` are required normalized text tags, never raw exception names/messages or ordinary `reason`. Exact permitted triples of branch, parser and error_kind:

| Branch | Parser | Error kind | Proven emission condition |
|---|---|---|---|
| python | parso | confirmed-syntax | Trustworthy selected grammar verdict, not merely recovered CST |
| python | cpython | confirmed-syntax | Independent P04-A runtime-compatible syntax confirmation; not semantic parser substitution |
| javascript | tree-sitter-javascript | error-node | Confirmed structural ERROR with valid source range |
| javascript | tree-sitter-javascript | missing-node | Confirmed structural MISSING at verified insertion boundary |
| json | strict-json | invalid-json | First trustworthy strict JSON structural error |
| embedded-expression | tree-sitter-javascript | error-node | Confirmed ERROR in supported decoded unit, reversible host mapping |
| embedded-expression | tree-sitter-javascript | missing-node | Confirmed MISSING in supported decoded unit, reversible host mapping |
| embedded-expression | tree-sitter-javascript | invalid-expression-shape | Verified expression unit violates exactly-one-expression contract, with offending real-text range |

These are normalized evidence labels selected under C05/C06, not parser API names or an assertion of installed parser behavior. No other combinations, no reason field, no raw parser message in evidence. Optional `expected_token:text` only when exact grammar token is known and safe to expose; `error_region:span` only for verified host-source region. Never fabricate either. `ProofOrigin.CONFIRMED_SYNTAX` required; canonical subject and primary are the confirmed root-mapped error region/boundary, default discriminator empty; equivalent confirmations at same subject normalize to one finding and retain authoritative provenance without duplicating parser fallback output. Mandatory suppression span is rooted in the same source; C30 permits verified zero-width interior insertion anchors only for FR-SYS-001 CONFIRMED_SYNTAX, with identical subject, primary and suppression spans; no clamping to unrelated token. Unsupported grammar, unavailable parser, failed decode, unmapped embedded region, budget/authorization failures are issues/coverage, not syntax matches. Patch grammar violations remain FR-PT-004. FR-SYS-002 uses exactly `source_role=framework-core`, `reason=core-source-with-custom-apps`, `app` equal to verified `frappe` or `erpnext`; primary, subject and suppression spans [0,0), discriminator `protected-core`, EXACT proof of predicate, no related location or other source fields required or emitted. P19 ownership/catalogue dependencies mandatory. No Git-state claim. No change to other source-subject branches. Runtime parser behavior and installed package feasibility remain P21/P22 gates.


#### CR09 branch-specific schema reconciliation (C05)

For exactly FR-QL-001/single-args, FR-QL-002/in-list, FR-QL-003/get-doc-dict and FR-SEC-004/ignored-permission the complete field allowlists and correlated values in P12-A CR09 supersede the initial generic optional superset in §4.2. For FR-FX-001/unfiltered-export use P11-B CR09. For FR-SYS-002/protected-core the existing C03/C05 system refinement (§4.2 and final system normalization section) is already complete: exactly source_role, reason and app, no optional fields, EXACT, no related locations, [0,0) spans, discriminator protected-core. No generic optional fields are implicitly inherited for these six exact branches. No schema changes for other branches or C23–C31. The closed individual contracts do not constitute full C05 manifest closure; all remaining branches must be adjudicated before registry certification.

#### CR10 closed branch-specific schemas (C05)

For the five FR-PT-001/target-module, FR-PT-001/execute-function, FR-PT-002/duplicate-entry, FR-PT-003/unregistered-module and FR-PT-004/section-entry branches, P11-A CR10 is the exact exhaustive field/reason/conditional/anchor contract. For FR-DT-003/link-table, FR-DT-003/fetch-from, FR-DT-004/single-read-api, FR-DT-004/single-read-js, FR-DT-004/structural-single-read, FR-DT-005/controller-lifecycle and FR-DT-006/structural-single-write, P07-B CR10 is the exact exhaustive contract. No implicit inheritance of generic optional fields for these twelve branches. Preserve CR09 six closed schemas; no other branches certified. P18-A/B CR10 closes six specific provider selector/proof contracts; shared providers still pending. C23–C31 status superseded by CR22 integration; independent verification open. Closed individual design contracts not overall C05 or independent R01–R06 sign-off.

#### CR11 — Hook evidence schema reconciliation (C05)

All 19 P08 FR-HK branches and FR-API-001/hook-event use the exact exhaustive branch field allowlists and correlated values/anchors in P08 CR11, P08-B CR11 and P16-E CR11 respectively. No implicit generic optional field inheritance. The two conflict branches add `conflict_order:text` and conditional `local_targets:texts` solely to preserve membership vs precedence and actual local list evidence; neither field authorizes a new reason, predicate or host operation. Three exact specific provider contracts in P18-A CR11; C25 replace-asset integrated in P18-A CR22. Existing CR09/CR10 18 branch schemas and 10 provider contracts unchanged. Overall C05/C07/C08 and independent certification remain open. See CR22 integrated amendments for current C23–C31 status.

#### CR12 — Python and JavaScript API branch evidence (C05)

For exactly the seven API branches in P09-A CR12 and five in P10-A CR12, those exhaustive field allowlists and correlations supersede generic §4.2 optional fields and older non-exhaustive tables. Preserve CR09–CR11 contracts including hook-event. No generic optional field inheritance. `keyword_span`/`value_span` are the existing P09 field names; deprecated keyword replacement is conditional on metadata (including validate_filters with no replacement), never a prerequisite for detection. Version-sensitive actual version proof, exact callable roles and invocation modes, separate whitelist and missing-required obligations remain mandatory. Four P18-A CR12 specific provider contracts close C07/C08 locally; shared provider closure and independent final verification remain outstanding. No C23–C31 changes.

#### CR13 — Native effects and shared format evidence (C05)

For the exact 20 branches listed in P09-B, P09-C, P10-B, P13-A, P15-B and P16-B CR13, the exhaustive individual schemas and correlations there supersede generic §4.2 optionals and older non-exhaustive tables. `query_span` (not query_argument_span), `origin_span` and typed `operands` govern native SQL; `wrapper` (not wrapper_binding) and exact argument/literal spans govern native message. These are single canonical fields with no compatibility aliases. Other branch contracts (including 50 prior closures) unchanged. Evidence normalization does not create new detection predicates or certify runtime behavior. C26 and C28 provider amendments integrated in P18-B/D CR22; shared static registration consistency verified, independent eligibility audit open.

#### CR14 — Correctness and report evidence (C05)

For the 19 individual branches in P13-A/B/C and P14-A CR14, the exhaustive schemas and reason/value correlations supersede the generic optional schema and non-exhaustive earlier field summaries. No implicit inheritance. The source identity and suppression_span rules remain unchanged. CR-004 uses optional paired previous_keys/previous_values, not the base singular aliases; redacted key is display only. Prior 70 closed schemas unchanged. Nine P18 specific providers reconciled; C27 report-option provider integrated in P18-D CR22. No extra branch, action or runtime capability authorized.

#### CR15 — Remaining security evidence (C05)

The eight P15-A/B CR15 individual contracts are exhaustive, superseding generic optional fields for those branches only. SEC-008 optional privacy-bounded structural path, SEC-012/013 family labels after verified identity, SEC-011 exact handler binding, SEC-014 P04 five parameter kinds and SEC-015 method/effect/timing correlations govern. Prior 89 closed schemas unchanged; no implicit field inheritance or compatibility alias. Existing P15 approved detection scope and P06 policy remain unchanged.

#### CR16 — Remaining translation and UX evidence (C05)

The sixteen individual contracts in P16-A/B CR16 are exhaustive for those branches. Exact decoded placeholder tuples, boundary counts, split-form correlations, label/message/form argument ownership and mapped embedded spans govern. `operands:spans` denotes exact applicable operand expressions, not arbitrary extra arguments; `placeholder_spans:spans` and `placeholders:texts` are distinct; `source_domain` when permitted uses P04 python/javascript/embedded_js. Earlier 97 individually closed contracts remain unchanged. No compatibility alias or new predicate. C28 provider and native fixture design integrated in P18-D and P16-C CR22; execution proof open.

#### CR22 — Integrated reference and mandatory syntax schema closure

P07-A CR22 exact ten schemas, as narrowed by authorized CR24 A01, govern, including `reference_role` and `candidates:texts` only for those branches. Reject legacy or mixed fields. No generic optional inheritance. For the four FR-DT-002/missing-field branches, the exhaustive required fields are `doctype:text, field:text, reference_role:text, reason:text`; optional fields are only `child_doctype:text, candidates:texts` subject to existing P07-A correlations. `field_kind` is undeclared and forbidden regardless of its value or type; reject the invalid record before normalization, never drop the key, coerce it, or infer a field kind. The generic field-reference subject summary in §4.2 remains a superset, not a registration schema. FR-DT-007/not-table-field still requires `field_kind:text` with its existing proven PRESENT non-table correlation. P05-C branch failure isolation, P19-B closed codec and P17/P18 current evidence validation apply unchanged. The four mandatory syntax schemas below are exhaustive (C30), not ordinary reason-bearing records. Other CR09–CR16 individual refinements unchanged.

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

#### P05-A-canonical-diagnostic-catalogue — operative technical contract

#### 1. Numbering and ownership

Use `FR-<CONCERN>-<NNN>` (uppercase ASCII, three decimal digits, 001–999); ID is stable after approval, unique and never reassigned to a different concern. Branch keys are lower-case kebab-case local to the rule and are not user-configurable identities. Do not emit or recognize legacy extension IDs. Original requirement labels and actual upstream Semgrep selectors appear only in internal traceability appendix P05-B; runtime suppression selectors are exact upstream YAML IDs, not the `FR-SG-*` requirement labels. No `FR-SG`, `FR-PY` or `FR-JS` origin namespaces remain. Some DT/HK/PT codes coincide with requirement labels because the new concern and ordinal happen to match; these are canonical codes, not aliases.

The proposed catalogue contains **86 canonical diagnostic rules and 127 declared coverage branches**. Counts are registry design, not implemented rules. No rules may be added, removed or reassigned without explicit change control. A rule has one detector function in its owning module; multiple branches are separate obligations of that detector, not separate registrations or code paths in transport. Branch details in this document are coverage boundaries, not finalized matching algorithms. P06 owns severity, settings, scope and suppression. P07–P16 own precise matching and exclusions; P17–P18 own edits.

| Prefix | Module below `python/frappe_engine/diagnostics/rules/` | Count |
|---|---|---:|
| FR-SYS | `system.py` | 2 |
| FR-DT | `doctype.py` | 7 |
| FR-HK | `hooks.py` | 16 |
| FR-API | `api.py` | 7 |
| FR-TX | `transactions.py` | 4 |
| FR-PF | `performance.py` | 1 |
| FR-PT | `patches.py` | 4 |
| FR-FX | `fixtures.py` | 1 |
| FR-QL | `quality.py` | 6 |
| FR-CR | `correctness.py` | 12 |
| FR-SEC | `security.py` | 15 |
| FR-TR | `translations.py` | 7 |
| FR-RP | `reports.py` | 2 |
| FR-UX | `ux.py` | 2 |
| **Total** | | **86** |

#### 2. Branch capability notation and mandatory evidence

`PYTHON`, `JAVASCRIPT`, `JSON`, `PATCHES`, `HOOKS`, `EMBEDDED_JS`, `TRANSLATIONS`, `SOURCE_MAP` are P04 capability keys. Every branch also implicitly requires SOURCE_MAP. `TRANSLATIONS:PYTHON` means that language-specific prerequisite plus TRANSLATIONS; corresponding JavaScript and embedded variants use their own prerequisite. `HOOKS` applies to verified hooks.py only. Ordinary Python lookups of cross-app hook registration use `ctx.lookups` (not HOOKS as a local-source capability). `EMBEDDED_JS` only applies to the approved JSON contexts, never arbitrary JSON strings. Capability requirements listed are minimum declared dependencies; P07–P16 may add necessary requirements explicitly, not dynamically in a rule.

Each branch declares its applicable source domain, one subject kind and the structured evidence shape below. An evidence subject is a captured source location with a stable semantic discriminator; a finding must never use prose or branch ID as its duplicate key. Shared subject shapes are used for typed contracts, not as another AST. Each candidate carries exact primary and subject spans plus branch-specific fields. `symbol`/`doctype`/`field`/`argument` etc are bounded decoded source-derived values, not guesses; unknown information must be marked unavailable rather than fabricated. Evidence required for a finding is proven for the particular candidate; action-specific extra requirements are reserved for P17/P18.

| Subject kind | Required evidence fields (in addition to subject/span/proof) | Optional useful evidence (must be proven) |
|---|---|---|
| syntax-region | parser kind, error kind | expected token, related region |
| source | source role, reason | app name, module, patch location |
| doctype-reference | literal DocType name, reference role | app, site, candidate names |
| field-reference | resolved DocType name, field name, reference role | field kind, child DocType, candidate names |
| schema-member | member name, reference value, reason | source DocType, target DocType, field, member location |
| call / api-use | callee spelling, reason | resolved callee, receiver, framework version, replacement, argument locations |
| call-target | target string, caller role, reason | resolved symbol kind, whitelist state, target location |
| function | function name or stable anonymous identity, reason | decorator span, owner kind, parameter locations |
| hook-target | hook name, target literal, reason | app, target location, expected/actual kind, conflicting registrations |
| hook-key | hook name, key, reason | valid candidate, replacement, registration location |
| argument | argument role, reason | callee, decoded literal, argument/operand spans, replacement |
| mutation / assignment | target spelling, operation, reason | owner, helper/caller spans, persistence evidence |
| patch-entry | entry text or section token, reason | section, module, first entry location, execute location |
| dictionary-key | key representation, reason | earlier key location, value span |
| reference | name, reason | resolved binding and replacement binding |
| json-member | member name, decoded value, reason | object path |
| parameter | name, kind, reason | function/decorator location, annotation |
| translation | translation call or split-expression role, reason | decoded key, placeholders, operand spans, wrapper, catalogue effects |

`reason` here is a stable branch-specific machine code, defined below by the branch key unless later approved rule specification enumerates a closed set of subreasons (e.g. missing vs wrong kind). It is not the diagnostic message. The key cannot be used as duplicate identity when equivalent branches cover the same semantic subject. See P05 for contracts and P05-C for execution/coverage.

#### 3. Complete canonical catalogue

##### System — `rules/system.py`

###### FR-SYS-001 — Invalid source syntax

Detector: `check_syntax` · design owner: P04/P19/P21 · evidence subject: `syntax-region`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `python` | `PYTHON` | Confirmed Python syntax failure; preserve independent syntax check and CST recovery distinction. |
| `javascript` | `JAVASCRIPT` | Confirmed structural JS syntax errors; do not claim all ECMAScript early errors. |
| `json` | `JSON` | Strict JSON syntax error. |
| `embedded-expression` | `EMBEDDED_JS` | Malformed supported embedded JS expression/program; host span mapping required. |

###### FR-SYS-002 — Direct framework core modification

Detector: `check_core_modification` · design owner: P19/P20 · evidence subject: `source`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `protected-core` | `SOURCE_MAP` | Keep existing verified framework-core plus qualifying custom app predicate only as optional source-context advisory. Rename displayed message to core source review (not actual modification); no Git/dirty-state dependency introduced. |

##### Doctype — `rules/doctype.py`

###### FR-DT-001 — Unknown DocType

Detector: `check_unknown_doctype` · design owner: P07/P08/P11 · evidence subject: `doctype-reference`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `python-reference` | `PYTHON` | Primary and secondary static references; installed/indexed distinction. |
| `javascript-reference` | `JAVASCRIPT` | Static DocType references in supported APIs. |
| `hook-key` | `HOOKS` | DocType keys, except valid wildcard. |
| `fixture-doctype` | `HOOKS` | Static fixture DocType name. |

###### FR-DT-002 — Unknown field

Detector: `check_unknown_field` · design owner: P07/P11 · evidence subject: `field-reference`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `python-reference` | `PYTHON` | Effective schema, standard, tree, child, filter and projection fields. |
| `javascript-reference` | `JAVASCRIPT` | Resolved form/doc and API references. |
| `expression-reference` | `EMBEDDED_JS` | Static known doc field references within eligible expression fields. |
| `fixture-filter` | `HOOKS` | Field names in statically known fixture filters. |

###### FR-DT-003 — Invalid schema link/table/fetch reference

Detector: `check_schema_reference` · design owner: P07/P11 · evidence subject: `schema-member`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `link-table` | `JSON` | Link, Table, Table MultiSelect options target and appropriate target type. |
| `fetch-from` | `JSON` | Validate link-field.target-field syntax and schema; Custom Field JSON included. |

###### FR-DT-004 — Incorrect Single DocType read API

Detector: `check_single_read_api` · design owner: P07/P13 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `single-read-api` | `PYTHON` | Retain only proved incompatible API/target/projection combinations under existing reason domains. In verified v15 get_value/get_values supported Single fallback (None/equal-name and missing-table route where applicable) is not an invalid read; exclude those supported shapes from all three branches. Unsupported combinations need actual API/target proof; no assertion that get_all or JS equivalents share Python fallback. Legacy preference is documentation, not a new reason or profile predicate. |
| `single-read-js` | `JAVASCRIPT` | Retain only proved incompatible API/target/projection combinations under existing reason domains. In verified v15 get_value/get_values supported Single fallback (None/equal-name and missing-table route where applicable) is not an invalid read; exclude those supported shapes from all three branches. Unsupported combinations need actual API/target proof; no assertion that get_all or JS equivalents share Python fallback. Legacy preference is documentation, not a new reason or profile predicate. |
| `structural-single-read` | `PYTHON` | Retain only proved incompatible API/target/projection combinations under existing reason domains. In verified v15 get_value/get_values supported Single fallback (None/equal-name and missing-table route where applicable) is not an invalid read; exclude those supported shapes from all three branches. Unsupported combinations need actual API/target proof; no assertion that get_all or JS equivalents share Python fallback. Legacy preference is documentation, not a new reason or profile predicate. |

###### FR-DT-005 — Non-submittable lifecycle hook

Detector: `check_submittable_lifecycle` · design owner: P07 · evidence subject: `function`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `controller-lifecycle` | `PYTHON` | Retain proven non-submittable effective controller and known submit event; require sole proven applicable controller association, no known alternate submittable association or explicit independent invocation. Unknown effective association => partial. Message submit lifecycle mismatch, not dead code proof. |

###### FR-DT-006 — Incorrect Single DocType write API

Detector: `check_single_write_api` · design owner: P07/P13 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `structural-single-write` | `PYTHON` | set_value equal name/doctype or None patterns; metadata-aware fix preconditions. |

###### FR-DT-007 — Non-table field used as table

Detector: `check_table_field_kind` · design owner: P07 · evidence subject: `field-reference`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `python-table-operation` | `PYTHON` | Existing field exists but is not table kind for table operation. |
| `javascript-table-operation` | `JAVASCRIPT` | Same wrong-kind check for applicable JS APIs. |

##### Hooks — `rules/hooks.py`

###### FR-HK-001 — Unresolved hook target

Detector: `check_hook_target` · design owner: P08 · evidence subject: `hook-target`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `python-target` | `HOOKS` | Missing module/class/function; original and replacement paths; single owner for resolution failure. |

###### FR-HK-002 — Invalid permission query signature

Detector: `check_permission_query_signature` · design owner: P08 · evidence subject: `hook-target`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `permission-query` | `HOOKS` | For verified v15 permission_query_conditions bind one positional user and keyword doctype through get_newargs. Retain names accepted by signature or **kwargs, strip flags and ignore_permissions, then bind actual Python parameter kinds. Never require literal first parameter user. Only proven failed actual invocation reports. |

###### FR-HK-003 — Invalid permission handler signature

Detector: `check_permission_signature` · design owner: P08 · evidence subject: `hook-target`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `has-permission` | `HOOKS` | For verified v15 has_permission bind p()k(doc,ptype,user,debug) after exact get_newargs filtering (same forwarding as HK-002). No artificial positional or permission_type shapes. Compatibility does not prove permission semantics or optional unused ptype consumption. |

###### FR-HK-004 — Invalid document event signature

Detector: `check_doc_event_signature` · design owner: P08 · evidence subject: `hook-target`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `doc-event` | `HOOKS` | For verified v15 doc_events use direct p(doc,method) plus only additional event-specific shapes independently proved from caller source; no synthetic doc-only call. Wildcard evaluated against known applicable dispatches, not guessed complete event set. Emit on any proven failed actual shape; unknown additional shapes affect coverage. |

###### FR-HK-005 — Unknown document event

Detector: `check_doc_event_name` · design owner: P08 · evidence subject: `hook-key`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `event-key` | `HOOKS` | Unknown lifecycle event key, version-aware availability separated. |

###### FR-HK-006 — Invalid website/social hook signature

Detector: `check_website_social_signature` · design owner: P08 · evidence subject: `hook-target`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `website-context` | `HOOKS` | For verified v15 website-context p(context), website-cache p(path) with path possibly None; direct positional binding not keyword spelling. Social-login consumer not established in supplied snapshot: withhold that branch as incomplete until pinned actual consumer/forwarding contract, not absent/invalid-hook claim. |
| `website-cache` | `HOOKS` | For verified v15 website-context p(context), website-cache p(path) with path possibly None; direct positional binding not keyword spelling. Social-login consumer not established in supplied snapshot: withhold that branch as incomplete until pinned actual consumer/forwarding contract, not absent/invalid-hook claim. |
| `social-login` | `HOOKS` | For verified v15 website-context p(context), website-cache p(path) with path possibly None; direct positional binding not keyword spelling. Social-login consumer not established in supplied snapshot: withhold that branch as incomplete until pinned actual consumer/forwarding contract, not absent/invalid-hook claim. |

###### FR-HK-007 — Invalid override or mixin target kind

Detector: `check_hook_target_kind` · design owner: P08 · evidence subject: `hook-target`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `target-kind` | `HOOKS` | Resolved wrong class/function kind; preserve existing class target validation and extend mixins. |

###### FR-HK-008 — Conflicting app overrides

Detector: `check_override_conflict` · design owner: P08 · evidence subject: `hook-target`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `controller-conflict` | `HOOKS` | Multiple installed apps replace same controller. |
| `endpoint-conflict` | `HOOKS` | Multiple installed apps override same endpoint. |

###### FR-HK-009 — Non-whitelisted override target

Detector: `check_hook_whitelist` · design owner: P08 · evidence subject: `hook-target`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `override-whitelist` | `HOOKS` | Resolved applicable original/replacement whitelist requirements; not unresolved path or wrong kind. |

###### FR-HK-010 — Unknown hook name

Detector: `check_hook_name` · design owner: P08 · evidence subject: `hook-key`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `unknown-hook` | `HOOKS` | Optional unknown-standard-hook review; retain proven custom consumer exclusion and exact public export role; unknown catalogue/consumer coverage partial, never assert invalid custom hook merely because registry missing name. Strong typo intent is not presumed. |

###### FR-HK-011 — Unknown scheduler event

Detector: `check_scheduler_event` · design owner: P08 · evidence subject: `hook-key`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `scheduler-event` | `HOOKS` | Unknown scheduler frequency/event. |

###### FR-HK-012 — Deprecated hook or event

Detector: `check_deprecated_hook` · design owner: P08 · evidence subject: `hook-key`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `deprecated-hook` | `HOOKS` | Exact verified version-specific deprecation, not migration text or disappearance alone; distinguish unavailable API and deprecated-but-present. jenv migration evidence alone insufficient for current runtime support. |

###### FR-HK-013 — Missing hook asset

Detector: `check_hook_asset` · design owner: P08 · evidence subject: `hook-target`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `asset-path` | `HOOKS` | Missing referenced app-relative asset; authorized indexed lookup only. |

###### FR-HK-014 — Opaque hook expression

Detector: `check_opaque_hook` · design owner: P08 · evidence subject: `hook-key`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `opaque-expression` | `HOOKS` | Retain opaque static evaluator region as incomplete coverage information, not invalid hook. Exact supported tuple/literal contribution is not opaque; no runtime execution. |

###### FR-HK-015 — Controller replacement policy

Detector: `check_controller_override_policy` · design owner: P14 · evidence subject: `hook-key`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `override-policy` | `HOOKS` | Retain exact upstream verified controller-replacement declaration as an optional maintenance-policy check; message says controller replacement is intentional-supported review, not invalid. HK-007/008 retain independent wrong-kind/conflict detection. Never treat v16 mixin as available in v15. |

###### FR-HK-016 — Invalid controller lifecycle method

Detector: `check_invalid_controller_hook` · design owner: P13 · evidence subject: `function`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `after-save` | `PYTHON` | Optional structural after_save naming review on verified controller; do not claim invalid method. Exclude verified independent invocation/custom registration; no invented lifecycle intent. Default disabled because method name alone cannot prove defect. |

##### Api — `rules/api.py`

###### FR-API-001 — API or hook unavailable in framework version

Detector: `check_version_availability` · design owner: P07/P08/P09/P10 · evidence subject: `api-use`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `python-api` | `PYTHON` | Only exact resolved callable/hook identity and proven unavailable for captured version; registry omission, deprecation warning or removal prose not evidence of absence. No extrapolation from v15. |
| `javascript-api` | `JAVASCRIPT` | Only exact resolved callable/hook identity and proven unavailable for captured version; registry omission, deprecation warning or removal prose not evidence of absence. No extrapolation from v15. |
| `hook-event` | `HOOKS` | Only exact resolved callable/hook identity and proven unavailable for captured version; registry omission, deprecation warning or removal prose not evidence of absence. No extrapolation from v15. |

###### FR-API-002 — Deprecated API

Detector: `check_deprecated_api` · design owner: P09/P10 · evidence subject: `api-use`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `python-api` | `PYTHON` | Known resolved deprecated API and version/condition proven; no old-name heuristic. Separate migration guidance from certified replacement. |
| `javascript-api` | `JAVASCRIPT` | Known resolved deprecated API and version/condition proven; no old-name heuristic. Separate migration guidance from certified replacement. |

###### FR-API-003 — Deprecated keyword argument

Detector: `check_deprecated_keyword` · design owner: P09 · evidence subject: `argument`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `python-keyword` | `PYTHON` | Exact deprecated keyword role and conditional value guard from pinned API; job_name warning only for source-proven condition, not all occurrences. No replacement field for uncertified equivalent pair; prose username not a registry alias. |

###### FR-API-004 — Invalid enqueue callable

Detector: `check_enqueue_target` · design owner: P09 · evidence subject: `call-target`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `enqueue-target` | `PYTHON` | Unresolved or wrong-kind background job path; no false certainty for external symbols. |

###### FR-API-005 — Invalid JavaScript endpoint

Detector: `check_js_endpoint` · design owner: P10 · evidence subject: `call-target`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `endpoint-target` | `JAVASCRIPT` | Unresolved or wrong-kind JS method target. |
| `endpoint-whitelist` | `JAVASCRIPT` | Resolved endpoint lacks required whitelist; no arbitrary exposure fix. |

###### FR-API-006 — Invalid other Python callable

Detector: `check_python_callable` · design owner: P09 · evidence subject: `call-target`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `callable-target` | `PYTHON` | Registry-declared other callable arguments; exclude enqueue-owned path checks. |
| `callable-whitelist` | `PYTHON` | Other Python API explicitly requires whitelist according to metadata; retain only applicable branch. |

###### FR-API-007 — Missing required call arguments

Detector: `check_required_arguments` · design owner: P09/P10 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `python-call` | `PYTHON` | Apply exact verified adapter forwarding first, then shared binder. v15 frappe.call get_newargs filters keywords by signature names or **kwargs and always drops flags/ignore_permissions; direct calls do not. Only actually missing required parameter after filtering reports. Other JS/HTTP/queue adapters require their own pinned proof. |
| `javascript-call` | `JAVASCRIPT` | Apply exact verified adapter forwarding first, then shared binder. v15 frappe.call get_newargs filters keywords by signature names or **kwargs and always drops flags/ignore_permissions; direct calls do not. Only actually missing required parameter after filtering reports. Other JS/HTTP/queue adapters require their own pinned proof. |

##### Transactions — `rules/transactions.py`

###### FR-TX-001 — Manual database commit

Detector: `check_manual_commit` · design owner: P09/P13 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `controller-commit` | `PYTHON` | Retain native lifecycle/event and upstream commit supports only when actual bound zero-arg commit in proven framework-owned transaction; known explicit owner/CLI/batch/maintenance boundary excluded. No generic owner inferred from path. General branch must also prove owner, so structural upstream deviation recorded. |
| `event-handler-commit` | `PYTHON` | Retain native lifecycle/event and upstream commit supports only when actual bound zero-arg commit in proven framework-owned transaction; known explicit owner/CLI/batch/maintenance boundary excluded. No generic owner inferred from path. General branch must also prove owner, so structural upstream deviation recorded. |
| `general-commit` | `PYTHON` | Retain native lifecycle/event and upstream commit supports only when actual bound zero-arg commit in proven framework-owned transaction; known explicit owner/CLI/batch/maintenance boundary excluded. No generic owner inferred from path. General branch must also prove owner, so structural upstream deviation recorded. |

###### FR-TX-002 — Unpersisted post-save mutations

Detector: `check_unpersisted_mutation` · design owner: P13 · evidence subject: `mutation`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `direct-mutation` | `PYTHON` | Direct mutation, ordered persistence and ignored attributes. |
| `helper-mutation` | `PYTHON` | Helper mutation reached from lifecycle hook; distinct helper/caller persistence exclusions. |

###### FR-TX-003 — Enqueue before commit

Detector: `check_enqueue_timing` · design owner: P13 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `enqueue-timing` | `PYTHON` | Retain upstream structural timing review for actual bound enqueue/ enqueue_doc only, within existing method scope and timing exemptions; honor pinned actual synchronous/after-commit semantics, migration behavior; structural-unbound may not produce resolved risk. No asserted uncommitted dependency from shape. |

###### FR-TX-004 — Transaction-hook side effects

Detector: `check_hook_side_effect` · design owner: P09 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `hook-side-effect` | `PYTHON` | HTTP/email side effects in lifecycle hook; distinct from endpoint HTTP method policy. |

##### Performance — `rules/performance.py`

###### FR-PF-001 — N+1 query in loop

Detector: `check_n_plus_one` · design owner: P09 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `query-loop` | `PYTHON` | Keep proven repeated evaluation in same loop scope, not measured database count; exclude one-shot phases, unresolved API identity. Distinguish cache hit possibility, cardinality and permission semantics in guidance. |

##### Patches — `rules/patches.py`

###### FR-PT-001 — Invalid registered patch entry

Detector: `check_patch_target` · design owner: P11 · evidence subject: `patch-entry`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `target-module` | `PATCHES` | Registered dotted path not resolvable. |
| `execute-function` | `PATCHES` | Existing module missing callable execute. |

###### FR-PT-002 — Duplicate registered patch

Detector: `check_duplicate_patch` · design owner: P11 · evidence subject: `patch-entry`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `duplicate-entry` | `PATCHES` | Repeat entry, preserve first occurrence/section as evidence. |

###### FR-PT-003 — Unregistered Python patch

Detector: `check_unregistered_patch` · design owner: P11 · evidence subject: `source`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `unregistered-module` | `PYTHON` | Optional exact owned patch-module, callable execute, complete ordered registration absence (including suffix and phase identities); cannot prove intended registration from execute alone. Advisory message possible unregistered module; no automatic intent or execution history claim. |

###### FR-PT-004 — Invalid patch section or entry syntax

Detector: `check_patch_structure` · design owner: P11 · evidence subject: `patch-entry`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `section-entry` | `PATCHES` | Invalid section or malformed entry, with execute: payload grammar specified in P11. |

##### Fixtures — `rules/fixtures.py`

###### FR-FX-001 — Unfiltered fixture export

Detector: `check_fixture_export` · design owner: P11 · evidence subject: `hook-target`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `unfiltered-export` | `HOOKS` | Verify exact sensitive broad fixture role and omitted/empty filters and or_filters; nonempty supported OR-only filter counts as scope. Intentional full export remains review not defect; unknown filter shape => partial. |

##### Quality — `rules/quality.py`

###### FR-QL-001 — Single args parameter

Detector: `check_single_args` · design owner: P12 · evidence subject: `function`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `single-args` | `PYTHON` | Optional exact sole named args convention; exclude known framework/callable contract roles; never interpret *args/**kwargs as same. |

###### FR-QL-002 — Legacy in_list helper

Detector: `check_in_list` · design owner: P12 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `in-list` | `JAVASCRIPT` | in_list(list,item) call. |

###### FR-QL-003 — Redundant get_doc dict construction

Detector: `check_get_doc_dict` · design owner: P12 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `get-doc-dict` | `PYTHON` | Optional existing exact unshadowed dict wrapper/verified get_doc kwargs shape; redundant style, not invalid. |

###### FR-QL-004 — Print in DocType source

Detector: `check_doctype_print` · design owner: P13 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `doctype-print` | `PYTHON` | Optional structural print review in approved DocType scope with actual builtin binding; exempt known CLI/debug tooling purpose; no production leak inference from directory. |

###### FR-QL-005 — Functional map/filter usage

Detector: `check_functional_style` · design owner: P13 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `map-filter` | `PYTHON` | Optional lexical builtin map/filter convention; preserve laziness and effects; do not claim incorrect or slow. |

###### FR-QL-006 — Query debugging argument

Detector: `check_query_debug` · design owner: P13 · evidence subject: `argument`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `debug-argument` | `PYTHON` | Optional explicit debug true/1 in verified relevant query API; exclude proven debug tooling; no generic unrelated keyword finding. Do not infer unwanted output from argument alone. |

##### Correctness — `rules/correctness.py`

###### FR-CR-001 — Import-time site-bound state

Detector: `check_multitenancy` · design owner: P13 · evidence subject: `assignment`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `site-bound-assignment` | `PYTHON` | Module/class-body site-dependent API evaluation. |

###### FR-CR-002 — Raw cache get/set

Detector: `check_raw_cache` · design owner: P13 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `raw-cache` | `PYTHON` | Resolved raw cache get/set; exclude only proven site-scoped key from actual make_key contract and intentional known raw operation. Known unscoped key or unresolved namespace with proven raw call => review only, no multitenancy claim. Unknown receiver => partial. Do not infer unscoped from missing make_key spelling. |

###### FR-CR-003 — Child table mutation while iterating

Detector: `check_child_table_mutation` · design owner: P13 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `iteration-mutation` | `PYTHON` | append/remove against iterated child table; path semantics. |

###### FR-CR-004 — Duplicate dictionary key

Detector: `check_duplicate_dict_key` · design owner: P13 · evidence subject: `dictionary-key`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `duplicate-key` | `PYTHON` | Literal and upstream constructor duplicate patterns. |

###### FR-CR-005 — Global Redis flush

Detector: `check_redis_flush` · design owner: P13 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `redis-flush` | `PYTHON` | flushall via supported cache forms; no unattended destructive rewrite. |

###### FR-CR-006 — Overwrite Frappe local proxy

Detector: `check_proxy_assignment` · design owner: P13 · evidence subject: `assignment`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `proxy-assignment` | `PYTHON` | Protected local-proxy attribute assignment. |

###### FR-CR-007 — Incorrect query builder ordering

Detector: `check_orderby` · design owner: P13 · evidence subject: `argument`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `orderby-order` | `PYTHON` | Gate actual QB binding and direction semantics on exact pinned PyPika dependency source; no v15 certification from conventional ordering spelling. Block executable predicate for unverified captured dependency; record unavailable branch. |

###### FR-CR-008 — Global cur_frm usage

Detector: `check_cur_frm` · design owner: P10/P13 · evidence subject: `reference`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `global-cur-frm` | `JAVASCRIPT` | Retain proven global cur_frm read/use review; known form ownership/lifetime is guidance, not universal defect. Unrelated lexical binding excluded. |

###### FR-CR-009 — Immediately invoked debounce

Detector: `check_debounce` · design owner: P13 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `debounce-call` | `JAVASCRIPT` | Retain immediate invocation of proven debounce wrapper as lifetime review, not automatic failure; one-shot delay may be intentional. No repeated-event proof claim. |

###### FR-CR-010 — Runtime monkey patch

Detector: `check_monkey_patch` · design owner: P13 · evidence subject: `assignment`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `monkey-patch` | `PYTHON` | Keep proven imported external object mutation, bounded depth and existing test exclusions. Exclude unrelated local/instance mutation and shadowed imports; intentional adapters remain review, not universally prohibited. |

###### FR-CR-011 — Cached document mutation

Detector: `check_cached_doc_mutation` · design owner: P09 · evidence subject: `mutation`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `cached-doc-mutation` | `PYTHON` | Mutation of object returned by get_cached_doc. |

###### FR-CR-012 — Child table script placement

Detector: `check_child_script_location` · design owner: P10 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `child-form-script` | `JAVASCRIPT` | Child form handler in own JS file instead of parent context. |

##### Security — `rules/security.py`

###### FR-SEC-001 — SQL interpolation risk

Detector: `check_sql_interpolation` · design owner: P09/P15 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `native-sql` | `PYTHON` | Retain exact native/upstream SQL interpolation shapes on resolved SQL API; message structural risk not exploitable injection; distinguish identifier/fragment from value only where proven. Do not infer taint. |
| `upstream-sql` | `PYTHON` | Retain exact native/upstream SQL interpolation shapes on resolved SQL API; message structural risk not exploitable injection; distinguish identifier/fragment from value only where proven. Do not infer taint. |

###### FR-SEC-002 — Guest-accessible endpoint

Detector: `check_guest_endpoint` · design owner: P09/P15 · evidence subject: `function`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `guest-safeguards` | `PYTHON` | Keep guest-exposure and native missing-safeguard supports as exposure review; absence of proven limiter/validation not proof of vulnerable endpoint. Both share one canonical info severity. Actual auth/effects review described, no new vulnerability rule. |
| `guest-exposure` | `PYTHON` | Keep guest-exposure and native missing-safeguard supports as exposure review; absence of proven limiter/validation not proof of vulnerable endpoint. Both share one canonical info severity. Actual auth/effects review described, no new vulnerability rule. |

###### FR-SEC-003 — Unfiltered destructive database operation

Detector: `check_unfiltered_delete` · design owner: P09 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `unfiltered-delete` | `PYTHON` | Keep exact destructive effect review for resolved delete omitted/None/empty filters or truncate; intentional privileged purge still warning, not bypass claim. Filter truth must be proven. |

###### FR-SEC-004 — Unchecked permission return

Detector: `check_permission_return` · design owner: P12 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `ignored-permission` | `PYTHON` | Standalone permission call and upstream explicit throw exclusions. |

###### FR-SEC-005 — Permission bypass inside endpoint

Detector: `check_permission_bypass` · design owner: P09 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `permission-bypass` | `PYTHON` | ignore_permissions=True without explicit permission checks in whitelisted endpoint. |

###### FR-SEC-006 — Unscoped realtime event

Detector: `check_realtime_scope` · design owner: P13 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `realtime-scope` | `PYTHON` | For known v15 bind actual publish_realtime arguments, default message/event, task fallback and event-specific overrides, then actual room selection. Report only proved site-room delivery, not missing scope keyword. Explicit falsy scope or doctype alone can still broadcast; unknown task context or dynamic message/room/audience => partial. Scope proof may be unavailable under existing facts; never execute room functions. |

###### FR-SEC-007 — Unprotected test endpoint

Detector: `check_test_whitelist` · design owner: P13 · evidence subject: `function`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `test-whitelist` | `PYTHON` | Whitelist decorator in configured test paths; guard imports/action. |

###### FR-SEC-008 — Broad role permission

Detector: `check_broad_role` · design owner: P15 · evidence subject: `json-member`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `role-all` | `JSON` | Retain broad All role review only in verified permission record roles with known capability; exclude unrelated JSON role/member. Distinguish All from Guest; no claim effective ACL without site/user evidence. |

###### FR-SEC-009 — Session user switching

Detector: `check_set_user` · design owner: P15 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `set-user` | `PYTHON` | Keep resolved set_user identity-switch review; actual authentication setup or restored impersonation may be legitimate. No automatic escalation based on call spelling. |

###### FR-SEC-010 — Filesystem access review

Detector: `check_file_access` · design owner: P15 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `file-access` | `PYTHON` | Keep actual builtin open structural filesystem review with existing exclusions; fixed trusted path may be legitimate. No traversal claim without origin/containment proof; no new taint engine. |

###### FR-SEC-011 — Exception format string injection

Detector: `check_exception_format` · design owner: P15 · evidence subject: `argument`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `exception-format` | `PYTHON` | Keep exact handler-bound raw exception formatting support as review; distinguish conversion behavior and disclosure/format access, no injection claim. One severity per rule. |

###### FR-SEC-012 — Dynamic execution review

Detector: `check_dynamic_execution` · design owner: P15 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `dynamic-execution` | `PYTHON` | Retain exact six-family resolved structural match as dynamic execution review. Message describes API family and need to inspect executable input, target authority and provenance; never labels invocation as injection. No taint engine or per-branch severity. Unresolved family => partial. |

###### FR-SEC-013 — Template injection review

Detector: `check_template_render` · design owner: P15 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `template-render` | `PYTHON` | Retain resolved render_template with actual template argument; distinguish path/inline/sandbox/restriction in guidance only. No injection claim solely from call, no inferred trust from sandbox. Unknown binding => partial. |

###### FR-SEC-014 — Missing endpoint parameter annotation

Detector: `check_endpoint_annotations` · design owner: P15 · evidence subject: `parameter`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `endpoint-annotation` | `PYTHON` | Optional typed endpoint policy; exact proven whitelist parameter roles and existing exclusions, missing annotation not vulnerability. |

###### FR-SEC-015 — Side effects in safe HTTP endpoint

Detector: `check_safe_method_side_effect` · design owner: P15 · evidence subject: `call`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `safe-http-side-effect` | `PYTHON` | Endpoint method restrictions and calls escaping rollback incl enqueue flags; distinct from TX rules. |

##### Translations — `rules/translations.py`

###### FR-TR-001 — Empty translation key

Detector: `check_empty_translation` · design owner: P16 · evidence subject: `translation`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `empty-python` | `TRANSLATIONS:PYTHON` | Keep exact empty ordinary key translator shape across existing domains; redundancy not invalid localization. No universal equivalence based on JS fast path for Python. |
| `empty-js` | `TRANSLATIONS:JAVASCRIPT` | Keep exact empty ordinary key translator shape across existing domains; redundancy not invalid localization. No universal equivalence based on JS fast path for Python. |
| `empty-embedded` | `TRANSLATIONS:EMBEDDED_JS` | Keep exact empty ordinary key translator shape across existing domains; redundancy not invalid localization. No universal equivalence based on JS fast path for Python. |

###### FR-TR-002 — Placeholder-only translation key

Detector: `check_placeholder_translation` · design owner: P16 · evidence subject: `translation`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `placeholder-python` | `TRANSLATIONS:PYTHON` | Optional exact placeholder-only translation key review; meaningful sentence excluded; catalogue/context may make placeholder use valid. |
| `placeholder-js` | `TRANSLATIONS:JAVASCRIPT` | Optional exact placeholder-only translation key review; meaningful sentence excluded; catalogue/context may make placeholder use valid. |
| `placeholder-embedded` | `TRANSLATIONS:EMBEDDED_JS` | Optional exact placeholder-only translation key review; meaningful sentence excluded; catalogue/context may make placeholder use valid. |

###### FR-TR-003 — Boundary whitespace in translation key

Detector: `check_translation_whitespace` · design owner: P16 · evidence subject: `translation`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `whitespace-python` | `TRANSLATIONS:PYTHON` | Keep exact decoded boundary-whitespace review; significant spacing may be intended, no blanket translation failure. |
| `whitespace-js` | `TRANSLATIONS:JAVASCRIPT` | Keep exact decoded boundary-whitespace review; significant spacing may be intended, no blanket translation failure. |
| `whitespace-embedded` | `TRANSLATIONS:EMBEDDED_JS` | Keep exact decoded boundary-whitespace review; significant spacing may be intended, no blanket translation failure. |

###### FR-TR-004 — Python formatting before translation

Detector: `check_python_translation_format` · design owner: P09/P16 · evidence subject: `translation`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `native-format` | `TRANSLATIONS:PYTHON` | Native f-string/percent formatting. |
| `upstream-format` | `TRANSLATIONS:PYTHON` | Percent/format and assignment-derived patterns. |

###### FR-TR-005 — JavaScript formatting before translation

Detector: `check_js_translation_format` · design owner: P10/P16 · evidence subject: `translation`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `native-template` | `TRANSLATIONS:JAVASCRIPT` | Interpolated template literal. |
| `upstream-template` | `TRANSLATIONS:JAVASCRIPT` | Exact upstream template branch; static backticks policy later. |
| `embedded-template` | `TRANSLATIONS:EMBEDDED_JS` | Approved embedded JSON scope. |

###### FR-TR-006 — Split translation keys

Detector: `check_split_translation` · design owner: P16 · evidence subject: `translation`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `python-split` | `TRANSLATIONS:PYTHON` | Keep exact split-key and split-expression supports as optional maintainability information; v15 JS extractor handles static literal concatenation, so no extraction-failure claim for static split. Distinguish independently translated fragments and supported key from broken extraction; no additional Babel assumptions. |
| `javascript-split` | `TRANSLATIONS:JAVASCRIPT` | Keep exact split-key and split-expression supports as optional maintainability information; v15 JS extractor handles static literal concatenation, so no extraction-failure claim for static split. Distinguish independently translated fragments and supported key from broken extraction; no additional Babel assumptions. |
| `embedded-split` | `TRANSLATIONS:EMBEDDED_JS` | Keep exact split-key and split-expression supports as optional maintainability information; v15 JS extractor handles static literal concatenation, so no extraction-failure claim for static split. Distinguish independently translated fragments and supported key from broken extraction; no additional Babel assumptions. |

###### FR-TR-007 — Untranslated label within translated message

Detector: `check_label_translation` · design owner: P16 · evidence subject: `argument`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `label-format` | `TRANSLATIONS:PYTHON` | Only actual resolved metadata get_label in exact translated format role with proven raw translatable effective field label; exclude known default/context-aware already translated label. Unknown/custom label provenance => partial. get_translated_label has context and default handling, not universally equivalent. |

##### Reports — `rules/reports.py`

###### FR-RP-001 — Untranslated report label

Detector: `check_report_label` · design owner: P14 · evidence subject: `argument`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `report-label` | `TRANSLATIONS:PYTHON` | Report column label dict forms; path exclusions local. |

###### FR-RP-002 — Translated business logic values

Detector: `check_report_option_values` · design owner: P14 · evidence subject: `argument`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `report-option` | `TRANSLATIONS:JAVASCRIPT` | Translated options rather than stable values. |

##### Ux — `rules/ux.py`

###### FR-UX-001 — Untranslated user-facing message

Detector: `check_untranslated_message` · design owner: P09/P16 · evidence subject: `argument`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `native-python-message` | `TRANSLATIONS:PYTHON` | Raw user-facing Python throw/msgprint literal. |
| `upstream-python-message` | `TRANSLATIONS:PYTHON` | Python message/title/concatenation branches. |
| `upstream-js-message` | `TRANSLATIONS:JAVASCRIPT` | JS message APIs, title and microtemplate exceptions per YAML. |

###### FR-UX-002 — Untranslated button label

Detector: `check_button_label` · design owner: P16 · evidence subject: `argument`.

| Branch key | Required capability | Distinct required behavior |
|---|---|---|
| `button-label` | `TRANSLATIONS:JAVASCRIPT` | frm.add_custom_button text; exact receiver policy P16. |

#### 4. Policy boundaries and ownership decisions

- Syntax is a mandatory rule, separate from protected authorization, I/O, cancellation and stale outcomes. Its branches distinguish confirmed source errors from unsupported parser capabilities; confirmed syntax errors can coexist with partial semantic analysis. Embedded syntax applies only to approved expression contexts; P06/P07 finalize its applicability. Direct core modification remains advisory, not access denial.
- Single-read and Single-write have separate identities because the affected API and remediation differ. Wrong-kind table field is separate from missing field. A schema JSON Link/Table/fetch option is not a call-site field lookup.
- Hook missing target, target kind, whitelist requirement, signature, version availability, deprecation, conflict and override policy are separate concerns. A missing target cannot simultaneously be called wrong-kind or non-whitelisted without evidence; avoid duplicate path diagnostics for override targets.
- SQL, manual commit, guest exposure and direct/helper persistence each use one identity per concern with separate branches. Preserve branch-level upstream exclusions and independent native scopes. Guest safeguards and guest exposure may both support one finding. SQL and transaction rules do not imply proven vulnerabilities.
- Separate Python/JS formatting identities because transformation and runtime formatting APIs differ; split-key and user-message rules merge languages because the concern is identical, with separate language-specific branch coverage and action eligibility.
- Preserve old general callable checks, required arguments, version/deprecation checks, core advisory, reverse patch registration, opaque hook advisory and asset checks. Do not drop existing distinct behavior because not in original numbered list. New patch structure and embedded-expression syntax branches cover unnumbered feature validation requirements already within P01-E scope.
- Cross-concern overlap is not a reason to suppress findings by range alone. A manual commit in a safe HTTP endpoint may support two distinct diagnostics. P06 defines explicit precedence for mutually exclusive causes and suppression; this catalogue does not decide detailed severity or suppression policy.

#### 5. Delivery and migration

This catalogue is a planning candidate. In the final repo catalogue include canonical ID, title, user-facing behavior, supported scope, severity and available actions; no internal requirement IDs or old-code migration audit. Agent instructions include canonical declarations, exact branch semantics, fixtures, tests and explicit producer/consumer removal instructions; no dependence on this planning document. Every rule module has an explicit test module at `python/tests/diagnostics/rules/test_<module>.py`; test case recipes in later specifications bind each branch. No empty placeholder detectors or registrations in a shipping build. P24 determines atomic cutover sequence and build completeness gate.

#### P05-B-reconciliation-and-migration — operative technical contract

#### 1. Internal reconciliation only

This document reconciles 30 native requirement identities, 50 Semgrep requirement identities and 25 literal legacy validator identities against the proposed 86-rule catalogue in P05-A. Keep this audit out of both final deliverables. Preserve previously approved audits; no source edits. Original status remains 1 completed, 13 partial, 66 pending requirements from P01-E; no claim that a merged rule is implemented. Canonical counts are not implementation counts. Exact source of truth for original IDs: the supplied requirement tables, the actual 12 YAML files and the literal IDs in `python/frappe_engine/validator.py`. The full original matching behavior remains required; unresolved discrepancies are explicitly assigned to later owners.

#### 2. Native requirement mapping (30)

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

#### 3. Semgrep requirement and exact suppression selector mapping (50)

Runtime selector metadata is per branch. No rule or settings alias is registered under any source requirement label or YAML selector. A branch may carry the exact upstream ID for rule-specific suppression; native branches do not acquire that selector simply because they share a canonical ID. P06 owns line/comment matching and precedence. Exact YAML definitions, language lists and exclusions remain obligations for the later rule recipes.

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

#### 4. Existing emitted identities (25)

| Existing emitted identity | Target disposition |
|---|---|
| `FRAPPE_BROKEN_HOOK` | `FR-HK-001`: `python-target`; `FR-HK-007`: `target-kind`; `FR-HK-013`: `asset-path` |
| `FRAPPE_COMMIT_IN_HOOK` | `FR-TX-001`: `controller-commit`, `event-handler-commit` |
| `FRAPPE_CORE_MODIFICATION` | `FR-SYS-002`: `protected-core` |
| `FRAPPE_DEPRECATED_API` | `FR-API-002`: `python-api`, `javascript-api` |
| `FRAPPE_DEPRECATED_CUR_FRM` | `FR-CR-008`: `global-cur-frm` |
| `FRAPPE_DEPRECATED_HOOK` | `FR-HK-012`: `deprecated-hook` |
| `FRAPPE_DEPRECATED_KWARG` | `FR-API-003`: `python-keyword` |
| `FRAPPE_INVALID_TABLE_FIELD` | `FR-DT-007`: `python-table-operation`, `javascript-table-operation` |
| `FRAPPE_IO_ERROR` | ValidationIssue(source_read_failed or source_limit), failed; no successful clean result. |
| `FRAPPE_MISSING_REQUIRED_ARG` | `FR-API-007`: `python-call`, `javascript-call` |
| `FRAPPE_NON_SINGLE_DOCTYPE` | `FR-DT-004`: `single-read-api`, `single-read-js` |
| `FRAPPE_NOT_WHITELISTED` | `FR-API-005`: `endpoint-whitelist`; `FR-API-006`: `callable-whitelist` |
| `FRAPPE_N_PLUS_ONE` | `FR-PF-001`: `query-loop` |
| `FRAPPE_OPAQUE_HOOK` | `FR-HK-014`: `opaque-expression` |
| `FRAPPE_SECURITY_DENIED` | ValidationIssue(access_denied), rejected; no parsing, no suppressed denial, no rule identity. |
| `FRAPPE_SYNTAX` | `FR-SYS-001`: `python`, `javascript`, `json` |
| `FRAPPE_UNAVAILABLE_IN_VERSION` | `FR-API-001`: `python-api`, `javascript-api`, `hook-event` |
| `FRAPPE_UNKNOWN_CALLABLE` | `FR-API-004`: `enqueue-target`; `FR-API-005`: `endpoint-target`; `FR-API-006`: `callable-target` |
| `FRAPPE_UNKNOWN_DOCTYPE` | `FR-DT-001`: `python-reference`, `javascript-reference`, `hook-key` |
| `FRAPPE_UNKNOWN_DOC_EVENT` | `FR-HK-005`: `event-key` |
| `FRAPPE_UNKNOWN_FIELD` | `FR-DT-002`: `python-reference`, `javascript-reference` |
| `FRAPPE_UNKNOWN_HOOK` | `FR-HK-010`: `unknown-hook` |
| `FRAPPE_UNKNOWN_SCHEDULER_EVENT` | `FR-HK-011`: `scheduler-event` |
| `FRAPPE_UNREGISTERED_PATCH` | `FR-PT-003`: `unregistered-module` |
| `FRAPPE_UNSAFE_SQL` | `FR-SEC-001`: `native-sql` |

#### 5. Additional in-scope feature validation and preservation

| Original feature subrequirement | Mapping / dependency |
|---|---|
| `F017.validation` | `FR-DT-002`: `python-reference`, `javascript-reference` |
| `F020.validation` | `FR-SYS-001`: `embedded-expression`; `FR-DT-002`: `expression-reference`; `FR-DT-003`: `fetch-from` |
| `F035.events` | `FR-HK-004`: `doc-event`; `FR-HK-005`: `event-key` |
| `F035.fixtures` | `FR-DT-001`: `fixture-doctype`; `FR-DT-002`: `fixture-filter`; `FR-FX-001`: `unfiltered-export` |
| `F035.mixin` | `FR-DT-001`: `hook-key`; `FR-HK-001`: `python-target`; `FR-HK-007`: `target-kind` |
| `F035.permissions` | `FR-HK-002`: `permission-query`; `FR-HK-003`: `has-permission` |
| `F035.website-social` | `FR-HK-006`: `website-context`, `website-cache`, `social-login` |
| `F035.whitelist` | `FR-HK-001`: `python-target`; `FR-HK-007`: `target-kind`; `FR-HK-009`: `override-whitelist` |
| `F036.parser` | `FR-PT-004`: `section-entry` |
| `F037.entries` | `FR-PT-001`: `target-module`, `execute-function`; `FR-PT-002`: `duplicate-entry`; `FR-PT-004`: `section-entry` |
| F062.facts / F063.facts | Shared schema/hook provenance retained via P03/P04; no extra UI. |
| F074.validation | P20 shared service and structured coverage, no new unrelated MCP tools. |

F020 autocomplete, patch navigation/autocomplete, Jinja, X-Ray UI and other unrelated pending features remain deferred. All 13 core actions remain in P17/P18; this mapping does not imply any fix is automatically safe. Existing deprecation replacements, cur_frm, patch registration and suppression actions require structured evidence and migration; no message-regex parsing.

#### 6. Decisions and unresolved behavior (handoff to later owners)

| Owner | Required resolution without renumbering |
|---|---|
| P06 | Default and branch severity conflicts (manual commit old error vs requested warning, unknown doc_event old error vs warning, Python UX info vs upstream warning, guest info/warning); path/include/exclude and unknown path semantics, upstream selector matching, canonical settings, precedence for mutually exclusive causes, version gates (especially cur_frm), dedup after suppression. |
| P07/P13 | Single read/write structural None/equality vs semantic metadata; projection exceptions; neither metadata unknown nor contradiction automatically justifies an API fix; effective fields/options/installed site semantics. |
| P08 | Hook target kind, whitelist rules and version-aware names; hook resolution failure owner; opaque hook advisories and incompleteness; wrong-kind/asset checks preserved. |
| P09/P13/P15 | Native manual commit and SQL scopes independent from upstream exclusions; guest safeguards vs unconditional exposure; N+1 and callable arguments; transaction, security and persistence ordering. |
| P12/P13 | Explicit throw/after_commit false exceptions; cache aliases; after_save inherited class scope; constructor duplicate patterns; six attribute-chain levels; positional orderby; direct/helper persistence ordering; test fixture paths. |
| P14/P15 | Hook override policy vs conflict; safe HTTP method branches and explicit flags; filesystem/template/dynamic execution as review, not confirmed exploit. |
| P16 | Exact placeholder patterns, regex parity, static backticks, TODO split-key examples, approved embedded JS contexts only, microtemplate exclusions and form receiver binding. |
| P17/P18 | Typed fix preconditions and import/permission/transaction/catalogue/SQL safety; no unattended commands or invented values. |
| P19/P20 | Source identity and cache invalidation; coverage/issue transport and existing authorization behavior. |
| P21/P22 | Annotated fixtures, deliberate parity deviations, actual parser compatibility and native packaging, runtime proof. |

All old extension IDs are removed as emitted/configured identifiers, not retained as aliases. Some original FR-DT/HK/PT requirement labels equal new canonical IDs by intentional concern/ordinal choice; they are not multiple accepted names. All 50 exact upstream selectors are retained only for suppression. No general aliases, old cache migration, compatibility imports or fallback detectors. P24 coordinates atomic cutover: update registry, callers, wire mapping, configuration, action dispatch, tests, docs and incompatible cache format together. No duplicate engines.

#### 7. Existing consumer regression inventory

Direct source tests that contain old diagnostic IDs (exact token scan; source verification, not test execution):

| Existing test path | IDs referenced |
|---|---|
| `python/tests/test_bench_engine.py` | `FRAPPE_SYNTAX` |
| `python/tests/test_mcp_server.py` | `FRAPPE_UNKNOWN_FIELD` |
| `python/tests/test_registry_python_tree_and_hooks.py` | `FRAPPE_BROKEN_HOOK`, `FRAPPE_UNKNOWN_DOC_EVENT`, `FRAPPE_UNKNOWN_FIELD`, `FRAPPE_UNKNOWN_HOOK`, `FRAPPE_UNKNOWN_SCHEDULER_EVENT` |
| `python/tests/test_schema_and_validator.py` | `FRAPPE_BROKEN_HOOK`, `FRAPPE_COMMIT_IN_HOOK`, `FRAPPE_CORE_MODIFICATION`, `FRAPPE_DEPRECATED_CUR_FRM`, `FRAPPE_MISSING_REQUIRED_ARG`, `FRAPPE_NOT_WHITELISTED`, `FRAPPE_N_PLUS_ONE`, `FRAPPE_SECURITY_DENIED`, `FRAPPE_UNKNOWN_CALLABLE`, `FRAPPE_UNKNOWN_DOCTYPE`, `FRAPPE_UNKNOWN_FIELD`, `FRAPPE_UNREGISTERED_PATCH`, `FRAPPE_UNSAFE_SQL` |
| `python/tests/test_semantic_tokens.py` | `FRAPPE_UNKNOWN_DOCTYPE`, `FRAPPE_UNKNOWN_FIELD` |
| `python/tests/test_server.py` | `FRAPPE_N_PLUS_ONE`, `FRAPPE_UNKNOWN_DOCTYPE` |
| `python/tests/test_static_analysis.py` | `FRAPPE_SYNTAX` |
| `python/tests/test_versioned_registry.py` | `FRAPPE_DEPRECATED_API`, `FRAPPE_DEPRECATED_CUR_FRM`, `FRAPPE_DEPRECATED_HOOK`, `FRAPPE_DEPRECATED_KWARG`, `FRAPPE_INVALID_TABLE_FIELD`, `FRAPPE_NON_SINGLE_DOCTYPE`, `FRAPPE_UNAVAILABLE_IN_VERSION`, `FRAPPE_UNKNOWN_DOCTYPE`, `FRAPPE_UNKNOWN_FIELD` |

P02-B also identifies consumers of DiagnosticItem and validator imports that do not spell literal IDs. Do not limit migration to string replacement; update assertion semantics, mandatory failure results, exact ranges, partial statuses, typed evidence, actions and applicable severities. Retain editor/indexing behavior. P21 owns detailed extraction of mixed test modules. P24 will convert actionable migration instructions without copying this internal audit.

#### P05-C-runner-coverage-and-acceptance — operative technical contract

#### 1. Rule selection is branch-aware

`DiagnosticPolicy.select(ctx, registry)` returns exactly one selection record per declared branch, in canonical `(rule_id, branch)` order. Selection evaluates only trusted captured source domain, settings and context (including required verified role/path/version facts). It does not parse or call detectors. An eligible JSON embedded-expression branch may be selected conditionally before the provider knows whether any supported expression units exist; if the provider establishes none, branch evaluation becomes not applicable, not unavailable. P06 specifies exact path matching and unknown applicability policy. The contract distinguishes an explicitly disabled rule from unavailable context, so the validator cannot claim a rule was checked merely because its input is missing.

```python
class SelectionState(Enum):
    SELECTED = 'selected'
    DISABLED = 'disabled'
    NOT_APPLICABLE = 'not_applicable'
    UNKNOWN_APPLICABILITY = 'unknown_applicability'

@dataclass(frozen=True, slots=True)
class BranchSelection:
    ref: BranchRef
    state: SelectionState
    reason: str | None  # closed P06 reason codes, not prose

@dataclass(frozen=True, slots=True)
class RuleSelection:
    branches: tuple[BranchSelection, ...]
```

Policy must select mandatory syntax branches for each supported root regardless of ordinary rule disable settings. P04 grammar/parse outcomes determine whether syntax could be confirmed; unsupported grammar is incomplete, not an invented syntax failure. Source validation/authorization precede all selection. Selection may not classify known denied files as merely not applicable. A source input not supported at all returns the P03 terminal result without selecting branches. User settings never select internal branch keys or upstream IDs. P06 decides enable/disable precedence at canonical rule level and path/version applicability at branch level; these are separate concerns.

#### 2. Detector input/output and coverage

Define neutral contracts in `diagnostics/models.py` as P05 §3 establishes. `RuleRunner` lives in `runner.py`. Type names below extend P03/P04, not alternative contracts.

```python
class BranchState(Enum):
    EVALUATED = 'evaluated'       # all required candidates evaluated to the defined static scope
    PARTIAL = 'partial'           # some proven evaluation but required coverage incomplete
    UNAVAILABLE = 'unavailable'   # selected, necessary facts cannot be obtained
    FAILED = 'failed'             # provider/detector exception or invalid output
    DISABLED = 'disabled'         # policy, no detector work
    NOT_APPLICABLE = 'not_applicable'
    UNKNOWN_APPLICABILITY = 'unknown_applicability'

@dataclass(frozen=True, slots=True)
class BranchCoverage:
    ref: BranchRef
    state: BranchState
    evaluated_candidates: int
    indeterminate_candidates: int
    raw_matches: int
    surviving_matches: int | None  # None in RuleRun; policy fills after filtering
    issues: tuple[ValidationIssue, ...]

@dataclass(frozen=True, slots=True)
class CoverageSummary:
    branches: tuple[BranchCoverage, ...]
    # Derived property counts by BranchState; not separately mutable counters.
    # Canonical rule coverage is a derived view from branch statuses.

@dataclass(frozen=True, slots=True)
class PreparedBranch:
    ref: BranchRef
    facts: tuple[tuple[Capability, FactResult], ...]
    # Only declared capabilities. FactResult and provider state from P04.

@dataclass(frozen=True, slots=True)
class RuleInput:
    source: CapturedSourceIdentity
    branches: tuple[PreparedBranch, ...] # runnable selected branches for this rule
    lookups: AnalysisLookups            # approved read-only context port
    cancellation: CancellationToken
    # No registry, policy, engine, filesystem, transport or mutable caches.

@dataclass(frozen=True, slots=True)
class BranchEvaluation:
    ref: BranchRef
    state: BranchState                  # EVALUATED/PARTIAL/UNAVAILABLE/FAILED/NOT_APPLICABLE
    matches: tuple[RawMatch, ...]
    evaluated_candidates: int
    indeterminate_candidates: int
    issues: tuple[ValidationIssue, ...]

class Detector(Protocol):
    def __call__(self, input: RuleInput, /) -> tuple[BranchEvaluation, ...]: ...

@dataclass(frozen=True, slots=True)
class RuleRun:
    matches: tuple[RawMatch, ...]
    coverage: CoverageSummary
    issues: tuple[ValidationIssue, ...]

class RuleRunner:
    def run(self, ctx: AnalysisContext, selection: RuleSelection) -> RuleRun: ...
```

A detector receives all runnable branches for its canonical rule once per request. It may use private common helpers to avoid repeated traversal, but does not call another registered detector. Branch evaluation records are required for each prepared branch; no evaluation record for branches runner itself marks disabled/ineligible/unavailable. All matching obligations per branch, including multiple alternative pattern forms, are specified in P07–P16. Same exact immutable fact objects can be shared in multiple PreparedBranch entries; do not duplicate ASTs, lookup instances or fact arrays. `AnalysisLookups` is the P03/P04 authorized, dependency-capturing port; concrete metadata result types remain with relevant rule specs. Detector reads source-derived literals and spans from prepared facts/lookup evidence; source text read where needed through the prepared source-map fact, not through direct filesystem. Fact access is restricted to PreparedBranch capability entries. `RuleRunner` receives registry as a constructor dependency and selection ref validation uses that same registry; no service global.

##### 2.1 Coverage semantics

- Counts are nonnegative; each independently enumerated semantic candidate evaluated to a determinate yes/no increments `evaluated_candidates` once per branch. Unknown mandatory predicate increments `indeterminate_candidates` once per affected enumerated candidate. Multiple matches for one candidate are possible only when later rule spec defines distinct subjects/discriminators. Do not invent count for unseen candidates in unavailable regions. A PARTIAL state with zero indeterminate counts is valid when the candidate universe itself cannot be enumerated (record issue).
- `EVALUATED` requires every required candidate in the declared static scope evaluated, no unresolved mandatory predicates, no relevant incomplete provider coverage. A COMPLETE fact may legitimately be empty; this is not unavailable. A P04 PARTIAL provider does not automatically make all branches incomplete if a later rule recipe proves its required candidate universe complete; absent such explicit proof, classify partial even if local positive findings are valid. Record relevant uncertainty and dependent metadata misses. Do not treat an unresolved dynamic call excluded by a rule's explicitly static scope as a missing target; if dynamic values are outside scope, document that in the rule design rather than claim whole-program verification.
- `PARTIAL` permits proven matches, including reliably recovered regions where P04 permits analysis. `UNAVAILABLE` or `FAILED` permits no matches from that branch. `NOT_APPLICABLE` permits no matches; allowed from detector only when established by domain/role or absence of eligible embedded units, not simply no violations. `DISABLED` and `UNKNOWN_APPLICABILITY` are assigned only by selection/runner, not detector.
- `raw_matches` counts validated evidence records before policy, not final findings. `surviving_matches` counts surviving distinct evidence records after suppression/precedence; policy may coalesce repeated identical evidence. One canonical finding can contain more than one surviving record. Count final findings separately via `len(result.findings)`. Neither suppression nor dedup changes evaluation status or candidate counts. An ordinary rule disabled by settings is not counted as evaluated. Distinct branches with no eligible candidates can be EVALUATED with zero counts or NOT_APPLICABLE when their verified source domain has no applicable unit; P06 and rule specs specify distinction.
- Rule-level coverage derived: any applicable FAILED/UNAVAILABLE/PARTIAL/UNKNOWN_APPLICABILITY means incomplete; all selected evaluated means complete for configured branches; disabled/inapplicable-only rule reported as disabled/not applicable as appropriate. Do not claim an entire rule complete when one branch is disabled due to its source role; report configured scope. Branch records remain the authoritative coverage vector. Overall source status follows P03: `complete` if supported authorized input and all applicable configured mandatory/ordinary branches evaluated (including zero ordinary rules), otherwise `partial` when trustworthy independent analysis available; if capture or context fails entirely `failed`. `rejected`, `failed`, `cancelled`, `stale`, `not_applicable` are service-level terminal outcomes, not rule findings. Terminal outcomes have no publishable findings and may have empty coverage because runner never ran or result discarded. If all providers fail after capture, partial vs failed follows whether any trustworthy required analysis exists; record explicit failure issue and never cache. No result claims that code is valid solely from `complete` plus zero findings; complete means configured static checks completed.

#### 3. Exact runner sequence

1. Caller `ValidationService.validate` opens P03 authorized context. Before executing runner validate selection uniqueness, completeness and refs against registry. Selection inconsistency is a service configuration error; return sanitized failed outcome, not a partially fabricated catalogue. RuleRunner never accepts untrusted caller-supplied rule function or registry name.
2. For each declaration in `registry.all()` canonical order, check cancellation/currentness at safe boundaries. For each branch, consume its selection. For disabled/inapplicable/unknown applicability create matching coverage with zero counts and no facts requested. Unknown applicability includes an issue and contributes incomplete coverage.
3. For selected branches, request declared required capabilities through P04 `ctx.facts.get(key)` with memoization and dependency capture. SOURCE_MAP first and DAG dependencies in prerequisite order; do not reparse. If a required capability reports unavailable, mark affected branch UNAVAILABLE (or FAILED for provider exception). Do not invoke its detector branch. If a provider reports NOT_APPLICABLE and this is a verified no-eligible-unit case (e.g. JSON with no recognized embedded code), record NOT_APPLICABLE; otherwise record explicit capability error. For mandatory confirmed syntax, a provider's reliable error facts must remain available as P04 PARTIAL/COMPLETE value; do not fabricate syntax issue from unavailable provider. If partial and usable value, allow detector to inspect only proven regions and conservative candidate scope. Runner defaults to PARTIAL unless later rule design explicitly proves coverage complete for that branch. Provider failures are memoized and sanitized; independent branches continue.
4. If no runnable branches for a declaration, do not call detector. Otherwise create immutable RuleInput with prepared branch tuples and context lookup port. Call the detector once. Check cancellation inside candidate traversal and before/after each lookup; P22 establishes resource boundaries. If detector exceeds explicit bound, return PARTIAL with issue and only already validated, proven results, or UNAVAILABLE if no safe results and no completed candidates; no silent truncation. Do not run rules concurrently inside one context; request concurrency is external P03. No mutable class-level detector state, no global registration mutation.
5. Verify exact branch output count and refs, allowed branch states, nonnegative counts, candidate coverage invariants, subject kind, branch ownership, proof kind, schema, mandatory fields, exact span bounds and source identities. Reject invalid spans rather than clamp. Validate related target evidence through context authorization and observations. Detector must not emit other rule IDs or branch refs. If detector throws ordinary exception, discard that invocation's matches and mark all its runnable branches FAILED; keep earlier independent rule results and dependency observations. If only a branch explicitly returns FAILED and valid sibling results, retain siblings. If return structure is malformed or wrong ownership, discard whole invocation (cannot trust partition); if an individual branch's output violates schema/bounds, discard that branch atomically and preserve independently valid sibling branches. Capture sanitized issue `invalid_rule_output` or `rule_failed` and affected branch; no traceback/source/denied paths exposed. Do not catch `BaseException`. Cancellation/stale exceptions propagate to service, not classified as rule failures. A provider failure affects its dependents but not unrelated providers.
6. Freeze raw matches, branch records and issues in canonical stable order. Sort raw matches using `(rule_id, subject.start, subject.end, discriminator, branch_key, primary.start, primary.end, typed_evidence_sort_key)`; field values normalized by schema in field-name order, location identities ordered by canonical authorized identity using P19 codec; never compare heterogeneous values directly. Identical raw evidence can be normalized deterministically; do not merge different branch support before policy. Deterministic ordering uses stable strings/integers, never Python hash iteration, memory addresses, clock or request ID. P19 fixes serializable source equality. Ensure coverage vector has exactly one record per registered branch for nonterminal run. Group issues by stable reason/branch/capability/span/detail code; sanitize fixed message. Return RuleRun without severity, suppression or edits.
7. Service invokes `policy.apply(ctx, run)` once. Policy filters upstream-specific support at branch level before canonical dedup; canonical disable and blanket suppression per P06; preserves independent support. Groups surviving matches by FindingKey, selects deterministic primary/message/severity per P06, keeps sorted evidence and related locations. Coverage statuses and raw counts unchanged; fill surviving counts from surviving support records. Sort final findings by `(primary.start, primary.end, rule_id, subject.start, subject.end, discriminator)`; no severity-dependent nondeterministic sort. P06 defines overlap exceptions, not runner. Service checks cancellation/currentness, finalizes source/context identity/dependencies and immutable result under P03 capture. LSP/MCP check again at use; no transport or persistence in runner.

##### 3.1 Data/control flow example (contract only)

Input ordinary Python, selected SQL and commit concerns. PYTHON provider returns exact structural facts once; source-map prepared once. Runner invokes canonical SQL detector with native/upstream branches and commit detector with native controller/event/general branches. Hook registration lookup may be UNKNOWN; controller branch or general branch may still be determinately checked. SQL evidence carries two supports for one call. If upstream SQL suppression applies, native support remains; final emitted ID is unchanged. Coverage retains raw support counts for both branches. If commit helper's metadata is unknown, request is partial despite proven SQL finding. If source changes mid-run, P03 stale gate prevents publication/persistence of either. Neither path needs a second parser, legacy rule ID or fallback detector. Concrete matching algorithms and scopes are intentionally not specified here.

#### 4. File and migration instructions for later implementation

| File | Precise work boundary |
|---|---|
| `python/frappe_engine/diagnostics/models.py` | Add immutable neutral contracts/enum, typed evidence validator schema types; keep request/result/fact contracts from P03/P04. Remove old root DiagnosticItem only at consumer cutover. |
| `python/frappe_engine/diagnostics/registry.py` | Implement constructor validation, immutable exact lookup and domain indexes; test-only scoped registry now; explicit imports of all 14 rule module declaration tuples and production complete-catalogue check at WP-06. |
| `python/frappe_engine/diagnostics/runner.py` | Implement one detector invocation per selected canonical rule, fact gating, output validation, coverage synthesis, failure isolation and stable order. No syntax parsing or edits. |
| `python/frappe_engine/diagnostics/context.py` | Reuse P04 DAG and memoized FactResult; expose read-only lookup and location verification; enforce captured source/authorized target access. |
| `python/frappe_engine/diagnostics/rules/*.py` | Move existing covered predicates and later implement missing branches; all declarations listed in P05-A. Each function emits validated RawMatch and BranchEvaluation, not DiagnosticItem. |
| `python/frappe_engine/diagnostics/policy.py` | Implement selection/application later in P06; do not let runner decide policy. |
| `python/frappe_engine/diagnostics/service.py` | Call selection, runner, policy once; preserve P03 failure and currentness gates; no dual validator. |
| `python/frappe_engine/validator.py` | Remove after atomic migration of all producers/consumers per P02/P24; no wrapper. |
| `python/frappe_lsp/diagnostic_mapping.py`, `python/frappe_lsp/code_actions.py`, `python/mcp_protocol.py` | P20 canonical ID/issue and source-span transport; no legacy lookup. |
| `python/frappe_engine/diagnostics/cache.py` | P19 stores only compatible eligible results, invalidate old ID/evidence schema; no migration fallback. |

P24 determines exact Git-ready batches and tests. Only paths allowed by P02 and explicitly justified later amendments may change. Existing shared API registry remains untouched except approved metadata additions. Keep no duplicate registry list in TypeScript; user-facing docs and settings should be generated/verified from authoritative rule declarations by later approved tooling, not silently drift.

#### 5. Named acceptance tests

Test locations are under `python/tests/diagnostics/`; use deterministic synthetic rules and fake fact/lookup providers in contract unit tests; do not use real user Bench data. These scenarios are concrete test requirements, not claims of test execution. P21 owns full corpus and fixtures. Use the included exact pytest bindings. Each synthetic rule uses a valid reserved canonical declaration in a test-only registry, never a production test rule ID. Use immutable source fixtures, explicit result-state assertions, dependency observations and invocation counters.

| Test module / test function | Input and required result |
|---|---|
| `test_registry.py::test_production_catalogue_exact` | Compare ordered ID set, 86 declarations, 127 branch refs and 14 owners to the approved catalogue. All 50 exact upstream selector IDs represented in branch metadata, no legacy runtime aliases; no placeholder callable. |
| `test_registry.py::test_duplicate_rule_id_rejected` | Two declarations same ID, different functions; construction fails, no overwrite. |
| `test_registry.py::test_duplicate_branch_rejected` | Same local key twice under one rule; reject; same key under distinct rules allowed. |
| `test_registry.py::test_invalid_id_and_unknown_lookup` | Invalid prefix, ordinal 000, legacy FRAPPE_* and origin namespace rejected; exact lookup for unknown ID raises KeyError. |
| `test_registry.py::test_capability_domain_and_cycle_rejected` | Invalid capability, JS branch requiring unrelated Python fact, cyclic graph; construction fails. |
| `test_registry.py::test_evidence_schema_and_mandatory_validation` | Unknown required kind, duplicate field declaration, mandatory on non-syntax, missing mandatory syntax branch; reject production registration. |
| `test_registry.py::test_upstream_selectors_are_not_lookup_aliases` | Exact YAML ID present as branch metadata, `get(yaml_id)` fails; native sibling has no upstream selector. |
| `test_registry.py::test_registry_order_independent_of_input_order` | Reverse declarations/branches in fixture; same canonical outputs and indexes. |
| `test_runner.py::test_selection_complete_and_exact` | Missing/extra/duplicate branch selection, mismatched registry; fail without invoking detectors. |
| `test_runner.py::test_disabled_branch_no_provider_work` | All ordinary branches disabled, authorized source; only mandatory syntax prepared as applicable; disabled coverage not evaluated. |
| `test_runner.py::test_shared_fact_prepared_once` | Two rules require PYTHON and one TRANSLATIONS backed by same PYTHON; counters each one, exact same objects reused. |
| `test_runner.py::test_rule_invoked_once_for_multiple_branches` | Two selected branches same canonical ID, one disabled; one invocation with two prepared branches; third branch disabled. |
| `test_runner.py::test_ineligible_embedded_units` | Strict JSON with no eligible expression; embedded provider establishes none; branch not applicable, no JS detector call. |
| `test_runner.py::test_unknown_path_applicability` | Unnamed snippet and required report role unknown; branch unknown applicability with issue, no false match. |
| `test_runner.py::test_complete_empty_provider` | Valid prepared source with no calls, complete provider; evaluated with zero candidates and zero matches. |
| `test_runner.py::test_unavailable_provider_no_fallback` | Provider unavailable; dependent branch unavailable with issue, no alternate parser; independent branch still evaluated. |
| `test_runner.py::test_partial_provider_preserves_proven_match` | One proven region and uncertain recovered region; valid match retained with recovered proof, incomplete coverage; no executable fix. |
| `test_runner.py::test_partial_provider_does_not_claim_clean` | No matches in known region, unknown remainder; partial coverage, not evaluated/complete. |
| `test_runner.py::test_unknown_metadata_is_not_missing` | Symbol lookup UNKNOWN then ABSENT in distinct contexts; first incomplete/no missing finding, second determinate match; both observe dependency. |
| `test_runner.py::test_rule_failure_discards_only_its_invocation` | First rule returns valid evidence, second raises after local work, third completes; first/third retained, second failed, sanitized issue. |
| `test_runner.py::test_invalid_branch_output_isolated` | Valid sibling branch and invalid evidence span in one branch; invalid branch discarded with failure, sibling retained. |
| `test_runner.py::test_wrong_branch_ownership_rejected` | Detector returns another rule's ref or repeats ref; discard invocation and mark failed. |
| `test_runner.py::test_invalid_evidence_field_types_rejected` | Unknown field, missing required field, bool used as int, mutable dict, invalid related span; discard affected branch. CR24 A01 subcases: inject `field_kind` (text or null) into otherwise valid missing-field evidence for each of four DT-002 branches; reject before normalization, no stripping, no affected branch support; independent valid sibling retained. Valid DT-002 without that key still accepted, subject to correlations; DT-007 requires its exact proven non-table `field_kind`, rejects missing/invalid value. |
| `test_runner.py::test_exact_unicode_subject_spans` | Astral char, CRLF and embedded escaped mapping; raw spans match host source, invalid bounds rejected not clamped. |
| `test_runner.py::test_cancellation_during_provider_and_detector` | Cancel between provider steps/candidates; service cancelled, no publishable result/cache; context closes. |
| `test_runner.py::test_dependency_observations_survive_unknown_and_failure` | Lookup missing/unknown and subsequent detector error; request-local observation retained; no next-request leakage. |
| `test_runner.py::test_deterministic_raw_order` | Reverse provider candidate order and test declaration order; normalized raw output and coverage vector identical. |
| `test_policy.py::test_same_subject_two_branches_one_finding` | Two RawMatch records with same canonical subject, differing branch keys; one finding with two proof records. |
| `test_policy.py::test_upstream_suppression_does_not_erase_native_branch` | Same subject with upstream-specific suppression; only native evidence survives, one finding. Exact syntax and precedence P06. |
| `test_policy.py::test_distinct_concerns_at_same_span_preserved` | Two canonical IDs at same commit call; both retained unless explicit approved precedence; no range-only dedup. |
| `test_policy.py::test_coverage_preserved_after_suppression` | Suppress all raw matches; evaluation state unchanged, raw count positive, surviving count zero. |
| `test_service.py::test_authorization_denial_ignores_disabled_settings` | Protected path even all rules disabled; rejected, no parser/runner/cache access and sanitized issue. |
| `test_service.py::test_read_failure_not_clean` | Missing/unreadable/oversized source; failed, no syntax fabrication or cache. |
| `test_service.py::test_syntax_mandatory_recovered_coverage` | Confirmed syntax issue plus proven independent region, disabled ordinary rules; mandatory canonical finding remains and relevant coverage explicit. |
| `test_service.py::test_unsupported_grammar_is_incomplete_not_syntax_error` | P04 unsupported grammar result; explicit incomplete capability, no fabricated syntax finding. |
| `test_service.py::test_stale_after_policy_discards_results` | Change captured view after rule execution before result finalization; stale, no publishable findings. |
| `test_service.py::test_concurrent_requests_do_not_share_mutable_context` | Two source captures, same registry; distinct fact memo/lookup observations, same deterministic result for equal context. |
| `test_service.py::test_complete_status_does_not_mean_no_findings` | All selected checks evaluated with a valid error finding; complete with nonempty findings. |

Rule-level tests in P07–P16 must include at least positive/negative per distinct branch, branch-specific path/version exclusions, unknown/partial context, exact subject/range/evidence, overlap and applicable suppression/action expectations. For merged branches include a fixture matching both and one matching each exclusively. For split old behavior include missing path vs wrong kind vs whitelist, so only intended cause is emitted; independent signature/argument/override conflicts remain separate. Upstream tests and missing fixtures are P21 obligations. No acceptance requires claiming perfect parity before actual test runs. All test executions NOT RUN during P05.

#### 6. Handoff to P06 and remaining phases

P06 must define `BranchApplicability`, `RuleDefaultPolicy`, severity enum, exact reasons and settings snapshot, branch selector suppression, duplicate/overlap precedence and policy tests. It cannot silently collapse a branch to an empty result because path or version metadata unknown. P07–P16 refine precise predicate/evidence, subject normalization and branch-specific coverage completeness, preserving all 127 obligations or requesting approved changes. P17/P18 design action evidence requirements and guarded edits; no fix planner reads human message. P19 establishes identity serialization/dependency/cache rules and invalidates old records. P20 maps issue/coverage and canonical ID to wire protocol. P21/P22 execute tests, grammar/native package feasibility and resource limits inside local development environment when authorized. P24 consolidates final exact instructions and user documentation without internal audits, source-reconciliation history or alternate architecture. Stop for approval of P05 and all three appendices; do not proceed to P06 or implementation.

#### P06-configuration-severity-and-suppression — operative technical contract

#### 1. Scope and required decisions

P05 and P05-A/B/C are approved: 86 canonical IDs, 127 branches, 14 concern modules; preserve every identity and branch. This specification defines the policy contracts used by P03 `ValidationService`, P04 captured sources and fact providers, and P05 registry/runner. Read the exact P06-A defaults and applicability matrix and P06-B suppression, overlap and acceptance with this document. Read P06-C app/site policy and scale for hierarchical settings and repository policy. The four normative documents remain one approval unit. P06-D comprehensive configuration verification is a low-priority deferred reference only, not part of mandatory implementation or acceptance. Revision 1.2 adds this reference; revision 1.1 policy semantics remain unchanged. P07–P16 specify exact detectors; P17–P18 specify edit/action contracts; P19/P20 own persistence and transport details; P21/P22 establish actual parity, resource and packaging evidence. No new diagnostic IDs, branch deletions, compatibility settings or fallback analysis.

#### 2. Source inspection and migration obligations

| Actual source | Existing behavior | Required change |
|---|---|---|
| `package.json` configuration | `frappe-vscode.lsp.disabledApps`, `lsp.disabledAppsBySite` (window); no per-rule settings. | Add five diagnostic settings below; do not remove unrelated editor controls. |
| `typescript/src/extension.ts:readEditorContext`, `configureEditor`, `onDidChangeConfiguration` | Sends `frappe/configureEditor` with selected site and disabled app lists; reconfigures on `.lsp` changes. | Read normalized diagnostic settings from `diagnostics/settings.ts`; include complete snapshot in initialization and configuration updates; diagnostic changes do not restart unrelated editor services. |
| `typescript/src/common/settings.ts`, `common/server.ts` | Existing shared settings and initialization-options handling. | Reuse transport plumbing, not a parallel settings store. Keep machine/interpreter settings untouched. |
| `python/lsp_server.py:_editor_preferences`, `configure_editor`, `_refresh_editor_results` | Configures selected site and filters, refreshes results. | Validate diagnostic payload and atomically install snapshot via composition root; invalidate/requeue affected diagnostics with per-target generation. Exact wire shape P20. |
| `python/frappe_engine/bench_graph.py:configure_editor`, `is_lsp_enabled`, `get_app_for_path` | Editor participation by app and selected site; uses current mutable state. | Use P03 captured view for scope; preserve editor eligibility separately from lint settings. Discover root policy files through captured app ownership; route file events per P06-C. |
| `python/frappe_engine/validator.py:_filter_ignored`, `_FRAPPE_IGNORE_RE` | Searches raw lines; uppercases IDs; same/next line comments; no `nosemgrep`. Can misread strings; exceptions only for old security/syntax IDs. | Remove with validator. Use actual comment tokens and exact selectors; mandatory syntax always retained. |
| `python/lsp_server.py:_compute_code_actions` | Generic suppression appends `#` or `//` on reported start line; can edit JSON and misplace comments. | Remove generic text-based logic; plan canonical suppression via typed evidence and safe comment insertion. |
| `python/lsp_server.py:_format_diagnostics`, `_diagnostic_scope`, `_compute_diagnostics` | String severity map defaults unknown severity to warning; cache scope does not contain per-rule config. | Explicit total enum conversion; include captured effective settings and policy/catalogue identity in cache key and publication guards. |
| `python/mcp_protocol.py` validation handler | Constructs old validator and returns diagnostic lists without canonical settings. | Same trusted settings snapshot and service as LSP; no per-call settings override or caller-selected policy bypass. |
| `python/frappe_engine/registry/types.py:DeprecationInfo.applies_to_version`, `resolver.py:VersionedRegistry`, `bench_graph.py:get_frappe_version/get_frappe_major_version/get_registry` | Registry can resolve/clamp to supported major; unknown version can trigger deprecations. | Diagnostics must distinguish requested actual version and resolved registry coverage; no unsupported version fallback for diagnostic conclusions. Existing unrelated editor metadata behavior not redesigned here. |
| `python/tests/test_schema_and_validator.py` (inline suppression), `test_server.py` (suppression code action), `test_versioned_registry.py` (deprecations, old `cur_frm` gates, unknown/older versions) | Assertions depend on old identities, raw comment search and old gating. | Migrate IDs and assertion semantics; retain independent completion, hover, signature and versioned metadata regressions. |

#### 3. Settings: exact public contract

Five VS Code window-scoped settings (one captured bench/site per engine). Normal VS Code user/workspace precedence is resolved by the host first; no additional workspace-folder merge. Scope layers and app policy files are specified completely in P06-C.

| Key (prefix `frappe-vscode.diagnostics.`) | Type | Default |
|---|---|---|
| `enabled` | boolean, hard global gate | true |
| `rules` | canonical rule override map | `{}` |
| `suppressions` | array of scoped suppression records | `[]` |
| `apps` | map of exact app names to scope policies | `{}` |
| `sites` | map of exact site names to scope policies plus `apps` map | `{}` |

Repository file: exactly `<authorized-app-root>/frappe-diagnostics.json`; no nested discovery, no other filename, no executable config. Root JSON object is one scope policy. Scope policies may contain optional `enabled`, `rules`, `severityMap`, `suppressions`; site scope additionally permits `apps`. Global severity overrides use `rules` (no global severityMap setting). No branch-specific settings, wildcard IDs or alternate configuration formats. P06-C defines closed schema and precedence. Mandatory syntax and authorization cannot be overridden. Example:

```json
{
  "frappe-vscode.diagnostics.enabled": true,
  "frappe-vscode.diagnostics.rules": {"FR-SEC-001": {"severity": "error"}},
  "frappe-vscode.diagnostics.apps": {
    "frappe": {"enabled": false},
    "erpnext": {"severityMap": {"error": "warning", "warning": "info"}}
  },
  "frappe-vscode.diagnostics.sites": {
    "dev.localhost": {"apps": {"my_app": {"rules": {"FR-QL-004": {"enabled": false}}}}}
  }
}
```

##### 3.1 Typed settings and default policy

Define neutral immutable types in `diagnostics/models.py` alongside P05 contracts:

```python
class DiagnosticSeverity(str, Enum):
    ERROR = 'error'
    WARNING = 'warning'
    INFO = 'info'

@dataclass(frozen=True, slots=True)
class RuleDefaultPolicy:
    enabled: bool
    severity: DiagnosticSeverity

@dataclass(frozen=True, slots=True)
class RuleOverride:
    rule_id: RuleId
    enabled: bool | None
    severity: DiagnosticSeverity | None

@dataclass(frozen=True, slots=True)
class EffectiveRulePolicy:
    enabled: bool
    severity: DiagnosticSeverity
```

`DiagnosticSettingsSnapshot`, `ScopePolicy`, `SitePolicy`, repository observation and effective source policy contracts are defined in P06-C. Registry defaults remain the sole declaration defaults; P06-A is unchanged in identities, branches, defaults and selectors. `DiagnosticPolicy.effective(rule, settings: EffectiveSourcePolicy)` reads the resolved per-rule policy for this request. Mandatory returns `(true,error)` independent of ordinary gates. No raw configuration lookup during runner or apply.

##### 3.2 Validation and snapshot installation

`diagnostics/policy.py:parse_settings(payload: object, registry: RuleRegistry) -> DiagnosticSettingsSnapshot` parses the complete five-key trusted host payload, raising `SettingsValidationError` with sorted sanitized `(setting_path, reason)` records. P06-C defines strict validation and canonical normalization. Absent keys take documented initial defaults only; full host payload includes all keys. Reject invalid initial settings explicitly (diagnostic service unavailable, independent editor services unaffected). Invalid host update rejected atomically; last accepted host snapshot stays installed with rejection visible. Invalid on-disk policy differs: quarantine the owning app's ordinary policy, do not silently reuse previous file contents. See P06-C for failure and mandatory syntax semantics.

`typescript/src/diagnostics/settings.ts:readDiagnosticSettings(config: WorkspaceConfiguration) -> DiagnosticSettingsPayload` reads all five effective settings without coercing invalid values, and sends a complete payload. Python is authoritative. `package.json` schema must reflect exact 85 configurable IDs; P22 verifies nested schema consistency with Python declarations. No second runtime registry in TS. P20 defines acknowledgement and transport names. P06-C defines source-specific equality, scoped generation, invalidation and scheduling; P19 owns encoding/storage details. No whole-bench index rebuild, parser flush or extension restart solely for a policy change. Preserve currentness guarantees of P03 using relevant policy dependencies rather than requiring equality of unrelated global configuration revisions.

#### 4. Applicability contracts

```python
class PathProfile(str, Enum):
    ALL = 'all'
    NOT_TEST = 'not-test'
    DOCTYPE_TREE = 'doctype-tree'
    NOT_PATCH_DEMO = 'not-patch-demo'
    TEST_OR_HELPER = 'test-or-helper'
    HOOKS_FILE = 'hooks-file'
    REPORT_PYTHON = 'report-python'
    REPORT_JS = 'report-js'

class SourceRole(str, Enum):
    ANY = 'any'
    CORE_EDIT = 'core-edit'
    SCHEMA_JSON = 'schema-json'
    CONTROLLER_CANDIDATE = 'controller-candidate'
    PATCH_MODULE = 'patch-module'
    DOCTYPE_SCRIPT = 'doctype-script'
    HOOKS_FILE = 'hooks-file'
    PATCHES_SOURCE = 'patches-source'
    ELIGIBLE_EMBEDDED_UNIT = 'eligible-embedded-unit'

class VersionProfile(str, Enum):
    ANY = 'any'
    AVAILABILITY = 'availability'
    DEPRECATION = 'deprecation'
    KNOWN_HOOK_REGISTRY = 'known-hook-registry'

@dataclass(frozen=True, slots=True)
class BranchApplicability:
    path: PathProfile
    role: SourceRole
    version: VersionProfile
```

Neutral definitions in `models.py`; `RuleBranch.domain` stays separate (do not duplicate domain). Registry validates profile enums and their allowed combinations against P06-A; one profile per dimension. `policy.py` owns pure match functions and `DiagnosticPolicy.select(ctx, registry) -> RuleSelection`, `apply(ctx, run) -> PolicyResult` (P05 names and result shape). Source/role acquisition is `context.py`, using captured view and P04 capability provider; no new filesystem reads in policy. Version metadata consumed via authorized lookups; detector owns candidate-specific checks using captured registry proof, not hidden source-wide gates. No user override of intrinsic branch applicability; P06-C scoped suppression globs are a separate post-match policy. No regex or dynamic filter expressions.

##### 4.1 Selection order and scope

1. P03 source authorization and capture precede policy. Denied/failed reads are protected results irrespective of settings, roles or version. Unsupported source returns `not_applicable` (or rejected unsupported snippet language as P04). Existing LSP app exclusion is source eligibility, not lint severity. P03/P20 use same captured validation scope for MCP/LSP; explicitly excluded source returns `not_applicable` without parser access after authorization, never clean. Pathless snippets lack app membership; use global and verified site policy only, recording absent ownership; path-independent checks can run without guessing an app. P06-C specifies path-dependent configured suppression uncertainty.
2. For each branch in stable registry order, if source language/domain demonstrably incompatible return NOT_APPLICABLE (`domain_mismatch`); `SUPPORTED` includes all supported roots. Python hooks are both PYTHON and HOOKS when verified; JSON is JSON plus potential EMBEDDED_JS, not ordinary JAVASCRIPT. A patch snippet with explicit `patches` language is PATCHES even without app; Python snippets are not HOOKS without verified context. Mandatory syntax participates only in compatible syntax domains; patch syntax is the approved ordinary PT-004 rule, not an added mandatory branch.
3. If ordinary rule disabled return DISABLED (`master_disabled`, `scope_disabled` or `rule_disabled`) before unknown role/path/version checks. Mandatory ignores ordinary enablement. This ensures disabled rules do not introduce false partial coverage. If ordinary policy unavailable and master is on, select potentially applicable branches for UNAVAILABLE coverage only (reason `policy_unavailable` per P06-C); known domain/path/role exclusion still wins. Do not call their detectors. Domain-incompatible branches remain NOT_APPLICABLE even if disabled.
4. Evaluate path profile then role; proven exclusion/mismatch gives NOT_APPLICABLE, known matching gives selected subject to remaining conditions, missing required context gives UNKNOWN_APPLICABILITY. If either dimension can prove exclusion, exclusion wins over unknown in other dimension. Candidate-dependent roles may be selected pending prepared facts: provider/runner decides NOT_APPLICABLE when zero eligible units, UNAVAILABLE/PARTIAL when uncertain. Policy selection itself does not parse source. Version profiles are candidate-level, not a global source-wide skip: version-independent branches proceed; version-dependent branch checks distinguish known, unknown, unsupported and candidate irrelevant states (§4.3).
5. Return one BranchSelection per approved branch, sorted canonical ID then branch key. Only SELECTED is passed for execution. Use closed reasons: `domain_mismatch`, `master_disabled`, `scope_disabled`, `rule_disabled`, `path_excluded`, `path_not_included`, `path_unknown`, `role_mismatch`, `role_unknown`, `policy_unavailable`, `selected` (or None for selected); provider-derived absence is evaluated in runner with `no_eligible_unit`, `version_unknown`, `version_unsupported`, `metadata_incomplete` issues. Do not add branch statuses beyond P05.

##### 4.2 Path normalization and role semantics

P06-A contains all exact path profiles, derived from supplied YAML. Normalize verified source path relative to owning bench root when known; otherwise verified enclosing workspace/app root, without synthesizing missing ancestor segments. For an app-root-only capture, match positive observed suffix/ancestor segments; an exclusion requiring unobserved parent information is unknown only when the missing path could change the match (e.g. snippet path not supplied, or app root itself lacks known full segment ancestry). Use the authorized canonical path's full segment ancestry within the verified bench/workspace and actual app-root name if necessary for the `frappe/tests/ui_test_helpers.py` suffix. Retain root provenance; no traversal above authorized root for file access. Match separators as `/` after platform path normalization; preserve actual filename spelling for case-sensitive policy checks (Windows authorization may separately case-fold identity). No substring matches (e.g. `my_doctype`, `reports`, `test_utils.py.bak` not exact profiles). `*` in basename matches zero or more non-separator characters; directory patterns select descendants as explicitly listed, not a generic fnmatch against absolute path. For a verified filename within authorized roots, ordinary source path is known. With no path and ALL, selection does not require path. With no path and any non-ALL profile, UNKNOWN_APPLICABILITY, including exclusion-only. A verified authorized `context_path` supplies path role only for the snippet as explicitly requested; no spoofed file identity or path-based action authority.

| Role | Known eligible condition / uncertainty |
|---|---|
| any | No extra role gate. |
| core-edit | Captured real file under indexed frappe or erpnext app root with at least one non-core custom app (excluding hrms as in current advisory); actual non-core source not applicable; pathless snippet not applicable (not actual edit); unknown app catalogue partial/unknown. |
| schema-json | Recognized DocType, Custom Field or applicable Property Setter/fixture schema record according to P04/P07; ordinary JSON not applicable; malformed/unresolved role cannot be declared clean. |
| controller-candidate | Verified controller file/class metadata or candidate relation from prepared Python facts; no filename heuristic invents a DocType; unknown mapping for actual lifecycle candidate gives partial. |
| patch-module | Actual Python module in verified app patch context; require ownership and registration lookup in P11; other Python files not applicable; unknown path/owner yields unknown. |
| doctype-script | Verified DocType-associated JavaScript source with metadata context for child-table placement; unrelated scripts not applicable, unresolved role partial. |
| hooks-file | Actual or authorized snippet context `hooks.py` with supported Python role; ordinary Python not HOOKS, unbound snippet unknown where hook role is required. |
| patches-source | Verified `patches.txt` or explicit patch snippet; app ownership only required for module/registration resolution, not syntax/duplicate checks. |
| eligible-embedded-unit | JSON with P04-approved expression/program units; ordinary JSON strings are never code; provider proves absence -> NOT_APPLICABLE, malformed supported expression -> mandatory syntax and appropriate incomplete facts. |

##### 4.3 Version applicability and conflicts

All upstream branches are version-independent unless supplied YAML declares a version scope (none does). No old `deprecate_cur_frm` flag or v14 minimum for FR-CR-008. Do not globally gate controller replacement policy to v16; version affects later fix eligibility only. Native static semantic rules operate on verified API/DocType/hook metadata for the actual captured version, not invented methods.

`VersionProfile.AVAILABILITY`: FR-API-001 emits only for a recognized API/hook/event that is proven unavailable at actual target version from applicable registry introduction/removal records. `DEPRECATION`: FR-API-002/003 and HK-012 emit only for available known subjects with deprecation effective for actual version; use parsed major comparisons where metadata provides major, full versions where metadata provides full precision and captured version is sufficient. `KNOWN_HOOK_REGISTRY`: HK-005/010/011 distinguish truly unknown name from known unavailable name using captured active/tombstone metadata and verified discovered hook catalogue. A known removed/unavailable candidate belongs only to API-001, not unknown/deprecated. An active custom hook proven by captured discovery is not unknown merely because registry lacks it.

Capture requested/detected version and resolved metadata identity. Existing explicit configured override takes precedence over discovered version as in `get_frappe_version()`. Unknown/auto-without-detection, develop-without exact verified metadata, unsupported/clamped version cannot establish absence or effective deprecation merely by using default/latest/nearest metadata. If a specific introduction/removal fact remains proven independently of clamped metadata, e.g. known introduction version and actual numeric target below it, emit only that proven fact; otherwise record candidate indeterminate, not a false negative or speculative warning. For version-dependent candidates that cannot be decided, branch PARTIAL/UNAVAILABLE and issue `version_unknown`/`version_unsupported`; for no relevant candidates, EVALUATED zero. Do not turn all version-independent rules partial merely because Frappe version unknown. Never modify shared registry behavior for unrelated editor features solely to implement policy. P07–P16 define exact candidate metadata obligations; P19 captures version and registry dependency identity. Tests must cover v13/v14/v15/v16 as available in baseline registry plus unknown, develop and clamped target; no implicit latest assumption.

#### 5. Ownership, changes and acceptance gates

| Target file | Exact responsibility |
|---|---|
| `python/frappe_engine/diagnostics/models.py` | Policy enums, immutable settings/default/branch applicability types, neutral suppression contracts as P06-B; extend P05 evidence with required suppression anchor refinement. |
| `diagnostics/policy.py` | Strict settings parse, effective policy, path/role/version selection, suppression application, canonical grouping, deterministic severity/message/related locations and coverage. |
| `diagnostics/suppression.py` | Parse verified comment tokens, exact selectors and anchor matching; no raw-line search. |
| `diagnostics/context.py` | Capture verified path/role/version, app/site and resolved policy; memoize comments only for applicable source; record relevant dependency observations. |
| `diagnostics/registry.py`, `rules/*.py` | Validate declarations against exact P06-A defaults/profiles and selectors. No legacy IDs. |
| `diagnostics/service.py` | One policy selection/apply, protected outcomes, cancellation/currentness and incomplete coverage handling. |
| `diagnostics/cache.py`, `bench_graph.py` | P19 includes effective policy identity; no reuse across incompatible snapshots. |
| `frappe_lsp/diagnostic_mapping.py`, `frappe_lsp/diagnostics.py` | Total enum mapping error=1 warning=2 info=3; versioned result publication; no default severity fallback. |
| `frappe_lsp/code_actions.py`, `diagnostics/fixes/*` | Later use typed evidence and safe suppression plan; no direct edit/command execution in policy. |
| `lsp_server.py`, `mcp_protocol.py`, `typescript/src/extension.ts`, `typescript/src/diagnostics/settings.ts`, root `package.json` | Shared accepted settings, startup/update propagation, schema, lifecycle; P20 exact protocol. |
| `requirements/diagnostics/configuration.md`, `rule-catalog.md` | Clean defaults, public settings and suppression examples; no audit history. |

P06-B and P06-C contain exact algorithms and acceptance matrices (80 named scenarios). Registry tests must compare 86 IDs and 127 branches to P05-A and the policy matrix, 50 unique upstream selectors and 58 branch-selector assignments; every nonempty upstream path declaration covered. Verify current default severity counts 29 error, 32 warning, 25 info; 74 enabled, 12 opt-in; 85 configurable, one mandatory. P24 owns bounded implementation sequence and allowed changes. P06 makes no implementation changes and runs no extension tests. Exact source-coordinate match parity, native packaging and resource limits remain verification obligations. The 80 named scenarios remain mandatory. P06-D reference ideas must not become current implementation tasks, CI gates, or release prerequisites in P21–P24. Stop for approval of P06 and its three normative appendices. No P07 yet.

#### P06-A-defaults-and-applicability-matrix — operative technical contract

#### 1. Canonical rule defaults

Use the canonical 86-rule policy catalogue above. FR-SYS-001 is mandatory, always enabled/error, and cannot be disabled, downgraded or suppressed. The other 85 rules are configurable. One severity per rule, not branch-specific; no hint/off severity or branch-key setting.

#### 2. Complete branch policy matrix

Every row corresponds to exactly one approved branch. Domain shorthand `PYTHON` / `JAVASCRIPT` / `JSON` / `HOOKS` / `PATCHES` / `EMBEDDED_JS` / `SUPPORTED` is the P05 SourceDomain. Translation capability notation is normalized to its language domain here, without changing its capability dependency. `all` means no additional path filter, never no authorization. The profiles below are the only additional source-path gates. `availability`, `deprecation` and `known-hook-registry` designate candidate-level version metadata checks; no global version exclusion. All upstream selectors listed here are exact, case-sensitive names for suppression only. A dash means no upstream selector.

| Canonical ID | Branch | Domain | Path profile | Verified role | Version profile | Upstream selector |
|---|---|---|---|---|---|---|
| `FR-SYS-001` | `python` | PYTHON | all | any | any | — |
| `FR-SYS-001` | `javascript` | JAVASCRIPT | all | any | any | — |
| `FR-SYS-001` | `json` | JSON | all | any | any | — |
| `FR-SYS-001` | `embedded-expression` | EMBEDDED_JS | all | eligible-embedded-unit | any | — |
| `FR-SYS-002` | `protected-core` | SUPPORTED | all | core-edit | any | — |
| `FR-DT-001` | `python-reference` | PYTHON | all | any | any | — |
| `FR-DT-001` | `javascript-reference` | JAVASCRIPT | all | any | any | — |
| `FR-DT-001` | `hook-key` | HOOKS | all | hooks-file | any | — |
| `FR-DT-001` | `fixture-doctype` | HOOKS | all | hooks-file | any | — |
| `FR-DT-002` | `python-reference` | PYTHON | all | any | any | — |
| `FR-DT-002` | `javascript-reference` | JAVASCRIPT | all | any | any | — |
| `FR-DT-002` | `expression-reference` | EMBEDDED_JS | all | eligible-embedded-unit | any | — |
| `FR-DT-002` | `fixture-filter` | HOOKS | all | hooks-file | any | — |
| `FR-DT-003` | `link-table` | JSON | all | schema-json | any | — |
| `FR-DT-003` | `fetch-from` | JSON | all | schema-json | any | — |
| `FR-DT-004` | `single-read-api` | PYTHON | all | any | any | — |
| `FR-DT-004` | `single-read-js` | JAVASCRIPT | all | any | any | — |
| `FR-DT-004` | `structural-single-read` | PYTHON | all | any | any | `frappe-single-value-type-safety` |
| `FR-DT-005` | `controller-lifecycle` | PYTHON | all | controller-candidate | any | — |
| `FR-DT-006` | `structural-single-write` | PYTHON | all | any | any | `frappe-set-value-semantics` |
| `FR-DT-007` | `python-table-operation` | PYTHON | all | any | any | — |
| `FR-DT-007` | `javascript-table-operation` | JAVASCRIPT | all | any | any | — |
| `FR-HK-001` | `python-target` | HOOKS | all | hooks-file | any | — |
| `FR-HK-002` | `permission-query` | HOOKS | all | hooks-file | any | — |
| `FR-HK-003` | `has-permission` | HOOKS | all | hooks-file | any | — |
| `FR-HK-004` | `doc-event` | HOOKS | all | hooks-file | any | — |
| `FR-HK-005` | `event-key` | HOOKS | all | hooks-file | known-hook-registry | — |
| `FR-HK-006` | `website-context` | HOOKS | all | hooks-file | any | — |
| `FR-HK-006` | `website-cache` | HOOKS | all | hooks-file | any | — |
| `FR-HK-006` | `social-login` | HOOKS | all | hooks-file | any | — |
| `FR-HK-007` | `target-kind` | HOOKS | all | hooks-file | any | — |
| `FR-HK-008` | `controller-conflict` | HOOKS | all | hooks-file | any | — |
| `FR-HK-008` | `endpoint-conflict` | HOOKS | all | hooks-file | any | — |
| `FR-HK-009` | `override-whitelist` | HOOKS | all | hooks-file | any | — |
| `FR-HK-010` | `unknown-hook` | HOOKS | all | hooks-file | known-hook-registry | — |
| `FR-HK-011` | `scheduler-event` | HOOKS | all | hooks-file | known-hook-registry | — |
| `FR-HK-012` | `deprecated-hook` | HOOKS | all | hooks-file | deprecation | — |
| `FR-HK-013` | `asset-path` | HOOKS | all | hooks-file | any | — |
| `FR-HK-014` | `opaque-expression` | HOOKS | all | hooks-file | any | — |
| `FR-HK-015` | `override-policy` | HOOKS | hooks-file | hooks-file | any | `override-doctype-class` |
| `FR-HK-016` | `after-save` | PYTHON | all | any | any | `frappe-after-save-controller-hook` |
| `FR-API-001` | `python-api` | PYTHON | all | any | availability | — |
| `FR-API-001` | `javascript-api` | JAVASCRIPT | all | any | availability | — |
| `FR-API-001` | `hook-event` | HOOKS | all | hooks-file | availability | — |
| `FR-API-002` | `python-api` | PYTHON | all | any | deprecation | — |
| `FR-API-002` | `javascript-api` | JAVASCRIPT | all | any | deprecation | — |
| `FR-API-003` | `python-keyword` | PYTHON | all | any | deprecation | — |
| `FR-API-004` | `enqueue-target` | PYTHON | all | any | any | — |
| `FR-API-005` | `endpoint-target` | JAVASCRIPT | all | any | any | — |
| `FR-API-005` | `endpoint-whitelist` | JAVASCRIPT | all | any | any | — |
| `FR-API-006` | `callable-target` | PYTHON | all | any | any | — |
| `FR-API-006` | `callable-whitelist` | PYTHON | all | any | any | — |
| `FR-API-007` | `python-call` | PYTHON | all | any | any | — |
| `FR-API-007` | `javascript-call` | JAVASCRIPT | all | any | any | — |
| `FR-TX-001` | `controller-commit` | PYTHON | all | any | any | — |
| `FR-TX-001` | `event-handler-commit` | PYTHON | all | any | any | — |
| `FR-TX-001` | `general-commit` | PYTHON | not-patch-demo | any | any | `frappe-manual-commit` |
| `FR-TX-002` | `direct-mutation` | PYTHON | all | any | any | `frappe-modifying-but-not-comitting` |
| `FR-TX-002` | `helper-mutation` | PYTHON | all | any | any | `frappe-modifying-but-not-comitting-other-method` |
| `FR-TX-003` | `enqueue-timing` | PYTHON | not-test | any | any | `frappe-enqueue-without-after-commit` |
| `FR-TX-004` | `hook-side-effect` | PYTHON | all | any | any | — |
| `FR-PF-001` | `query-loop` | PYTHON | all | any | any | — |
| `FR-PT-001` | `target-module` | PATCHES | all | patches-source | any | — |
| `FR-PT-001` | `execute-function` | PATCHES | all | patches-source | any | — |
| `FR-PT-002` | `duplicate-entry` | PATCHES | all | patches-source | any | — |
| `FR-PT-003` | `unregistered-module` | PYTHON | all | patch-module | any | — |
| `FR-PT-004` | `section-entry` | PATCHES | all | patches-source | any | — |
| `FR-FX-001` | `unfiltered-export` | HOOKS | all | hooks-file | any | — |
| `FR-QL-001` | `single-args` | PYTHON | all | any | any | `overusing-args` |
| `FR-QL-002` | `in-list` | JAVASCRIPT | all | any | any | `use-vanilla-js-include` |
| `FR-QL-003` | `get-doc-dict` | PYTHON | all | any | any | `useless-get-doc-dict` |
| `FR-QL-004` | `doctype-print` | PYTHON | doctype-tree | any | any | `frappe-print-function-in-doctypes` |
| `FR-QL-005` | `map-filter` | PYTHON | all | any | any | `frappe-no-functional-code` |
| `FR-QL-006` | `debug-argument` | PYTHON | all | any | any | `frappe-query-debug-statement` |
| `FR-CR-001` | `site-bound-assignment` | PYTHON | not-test | any | any | `frappe-breaks-multitenancy` |
| `FR-CR-002` | `raw-cache` | PYTHON | all | any | any | `frappe-cache-breaks-multitenancy` |
| `FR-CR-003` | `iteration-mutation` | PYTHON | doctype-tree | any | any | `frappe-modifying-child-tables-while-iterating` |
| `FR-CR-004` | `duplicate-key` | PYTHON | all | any | any | `frappe-same-key-assigned-twice` |
| `FR-CR-005` | `redis-flush` | PYTHON | all | any | any | `frappe-redis-flush` |
| `FR-CR-006` | `proxy-assignment` | PYTHON | all | any | any | `frappe-overriding-local-proxies` |
| `FR-CR-007` | `orderby-order` | PYTHON | all | any | any | `frappe-qb-incorrect-order-usage` |
| `FR-CR-008` | `global-cur-frm` | JAVASCRIPT | all | any | any | `frappe-cur-frm-usage` |
| `FR-CR-009` | `debounce-call` | JAVASCRIPT | all | any | any | `frappe-incorrect-debounce` |
| `FR-CR-010` | `monkey-patch` | PYTHON | not-test | any | any | `frappe-monkey-patching-not-allowed` |
| `FR-CR-011` | `cached-doc-mutation` | PYTHON | all | any | any | — |
| `FR-CR-012` | `child-form-script` | JAVASCRIPT | all | doctype-script | any | — |
| `FR-SEC-001` | `native-sql` | PYTHON | all | any | any | — |
| `FR-SEC-001` | `upstream-sql` | PYTHON | not-test | any | any | `frappe-sql-format-injection` |
| `FR-SEC-002` | `guest-safeguards` | PYTHON | all | any | any | — |
| `FR-SEC-002` | `guest-exposure` | PYTHON | all | any | any | `guest-whitelisted-method` |
| `FR-SEC-003` | `unfiltered-delete` | PYTHON | all | any | any | — |
| `FR-SEC-004` | `ignored-permission` | PYTHON | not-test | any | any | `unchecked-frappe-permission-call` |
| `FR-SEC-005` | `permission-bypass` | PYTHON | all | any | any | — |
| `FR-SEC-006` | `realtime-scope` | PYTHON | all | any | any | `frappe-realtime-pick-room` |
| `FR-SEC-007` | `test-whitelist` | PYTHON | test-or-helper | any | any | `frappe-test-whitelist-missing-protection` |
| `FR-SEC-008` | `role-all` | JSON | all | any | any | `relaxed-permissions` |
| `FR-SEC-009` | `set-user` | PYTHON | not-test | any | any | `frappe-setuser` |
| `FR-SEC-010` | `file-access` | PYTHON | not-test | any | any | `frappe-security-file-traversal` |
| `FR-SEC-011` | `exception-format` | PYTHON | not-test | any | any | `frappe-format-string-injection` |
| `FR-SEC-012` | `dynamic-execution` | PYTHON | not-test | any | any | `frappe-codeinjection-eval` |
| `FR-SEC-013` | `template-render` | PYTHON | not-test | any | any | `frappe-ssti` |
| `FR-SEC-014` | `endpoint-annotation` | PYTHON | all | any | any | `missing-argument-type-hint` |
| `FR-SEC-015` | `safe-http-side-effect` | PYTHON | all | any | any | `whitelisted-side-effect-on-get` |
| `FR-TR-001` | `empty-python` | PYTHON | all | any | any | `frappe-translation-empty-string` |
| `FR-TR-001` | `empty-js` | JAVASCRIPT | all | any | any | `frappe-translation-empty-string` |
| `FR-TR-001` | `empty-embedded` | EMBEDDED_JS | all | eligible-embedded-unit | any | `frappe-translation-empty-string` |
| `FR-TR-002` | `placeholder-python` | PYTHON | all | any | any | `frappe-translation-variable-only` |
| `FR-TR-002` | `placeholder-js` | JAVASCRIPT | all | any | any | `frappe-translation-variable-only` |
| `FR-TR-002` | `placeholder-embedded` | EMBEDDED_JS | all | eligible-embedded-unit | any | `frappe-translation-variable-only` |
| `FR-TR-003` | `whitespace-python` | PYTHON | all | any | any | `frappe-translation-trailing-spaces` |
| `FR-TR-003` | `whitespace-js` | JAVASCRIPT | all | any | any | `frappe-translation-trailing-spaces` |
| `FR-TR-003` | `whitespace-embedded` | EMBEDDED_JS | all | eligible-embedded-unit | any | `frappe-translation-trailing-spaces` |
| `FR-TR-004` | `native-format` | PYTHON | all | any | any | — |
| `FR-TR-004` | `upstream-format` | PYTHON | all | any | any | `frappe-translation-python-formatting` |
| `FR-TR-005` | `native-template` | JAVASCRIPT | all | any | any | — |
| `FR-TR-005` | `upstream-template` | JAVASCRIPT | all | any | any | `frappe-translation-js-formatting` |
| `FR-TR-005` | `embedded-template` | EMBEDDED_JS | all | eligible-embedded-unit | any | `frappe-translation-js-formatting` |
| `FR-TR-006` | `python-split` | PYTHON | all | any | any | `frappe-translation-python-splitting` |
| `FR-TR-006` | `javascript-split` | JAVASCRIPT | all | any | any | `frappe-translation-js-splitting` |
| `FR-TR-006` | `embedded-split` | EMBEDDED_JS | all | eligible-embedded-unit | any | `frappe-translation-js-splitting` |
| `FR-TR-007` | `label-format` | PYTHON | all | any | any | `frappe-untranslated-label-in-translated-message` |
| `FR-RP-001` | `report-label` | PYTHON | report-python | any | any | `frappe-missing-translate-function-in-report-python` |
| `FR-RP-002` | `report-option` | JAVASCRIPT | report-js | any | any | `frappe-translated-values-in-business-logic` |
| `FR-UX-001` | `native-python-message` | PYTHON | all | any | any | — |
| `FR-UX-001` | `upstream-python-message` | PYTHON | all | any | any | `frappe-missing-translate-function-python` |
| `FR-UX-001` | `upstream-js-message` | JAVASCRIPT | all | any | any | `frappe-missing-translate-function-js` |
| `FR-UX-002` | `button-label` | JAVASCRIPT | all | any | any | `frappe-missing-translation-button-text` |

#### 3. Exact source path profiles

The following table includes every non-empty upstream `paths` declaration in the supplied YAML, normalized into explicit segment tests. These are the proposed native scope semantics, not a claim that the upstream Semgrep executable was run. All other branches have no upstream path restriction. See P06-B for normalization, unknown context, fixture path mapping and precedence.

| Profile | Include patterns (any) | Exclude patterns (any) | Deterministic match |
|---|---|---|---|
| all | — | — | true without path context |
| not-test | — | `**/test_*.py` | reject basename matching case-sensitive `test_*.py` |
| doctype-tree | `**/doctype/*` | — | require exact `doctype` ancestor segment and at least one descendant segment |
| not-patch-demo | — | `**/patches/**`, `**/demo/**` | reject exact `patches` or `demo` ancestor directory segment |
| test-or-helper | `**/test_*.py`, `**/frappe/tests/ui_test_helpers.py` | — | basename `test_*.py` OR suffix segments `frappe/tests/ui_test_helpers.py` |
| hooks-file | `hooks.py` | — | basename equals `hooks.py`; HOOKS domain additionally requires verified hook role |
| report-python | `**/report`, `report.py` | `**/regional`, `**/test_*` | exact `report` ancestor directory OR basename `report.py`; reject exact `regional` ancestor directory OR any segment starting `test_` |
| report-js | `**/report` | — | exact `report` ancestor directory |

YAML scope is branch-local; native `FR-TX-001` controller/event branches and `FR-SEC-001` native SQL branch are not narrowed by upstream exclusions. Verified roles and structural conditions are separate from path checks. `FR-CR-008` has no version gate; upstream behavior applies to v13 and unknown versions as well as modern versions. Controller replacement policy remains version-independent; advice about `extend_doctype_class` is version-guarded later, not the detection itself.

#### 4. Default severity decisions and source discrepancies

| Concern | Source discrepancy | Proposed final policy |
|---|---|---|
| `FR-TX-001` | Existing lifecycle commit error, native and YAML warning | warning for all three branches; independent safe-HTTP rule remains error |
| `FR-HK-005` | Existing unknown lifecycle event error, requested warning | warning; known unavailable event is API-001 instead |
| `FR-API-004`, `FR-API-005` | Existing shared callable warnings, requested enqueue and JS endpoint errors | error; other Python callable and required argument warnings retained |
| `FR-DT-001` | Existing hook DocType key severity can be info when index incomplete | error only for proven absence; incomplete metadata means partial coverage, not downgraded assertion |
| `FR-SEC-002` | Native info/warn, historical YAML warning | current info; preserve independent exposure and safeguard evidence; no vulnerability claim |
| `FR-UX-001` | Native Python message info, upstream Python and JS warning | warning across all branches |
| `FR-HK-014` | Existing opaque hook info | info; still report incomplete affected coverage |
| `FR-API-001/002/003`, `FR-HK-010/011/012/013` | Existing registry checks | warning/warning/warning and info (off)/error/warning/error respectively |
| `FR-PT-004` | New explicit patch section/entry obligation | error for proven malformed syntax; duplicate remains warning; unregistered patch is optional info (off) |
| `FR-SYS-001`, `FR-SYS-002` | Existing syntax error / core warning | mandatory error / optional info (off); access denial and I/O are protected issues, not settings |

No additional severity is inferred from the number of branches or the number of evidence records. Current canonical defaults are exactly the 86-row policy catalogue in WP-03, including the 12 opt-in rules. Original upstream selector severities are provenance only, never rule or branch policy. No detector supplies severity. Configuration may alter ordinary rule presentation only; it never alters evidence or authorization.

#### P06-B-suppression-overlap-and-acceptance — operative technical contract

#### 1. Suppression semantics

Only actual comment tokens from P04's selected parser or structured patch parser are recognized. No search of raw lines, string contents, regex literals, JSON text or error-node text. A comment is local to its root source or verified embedded JavaScript unit; no file-wide, directory-wide or cross-file suppression by comments. Declarative scoped suppression is separately defined in P06-C. Rule-specific upstream selectors are exactly the 50 supplied YAML IDs in P06-A. They are accepted only in `nosemgrep` directives and do not register aliases or settings. `frappe-ignore` accepts only canonical rule IDs; mandatory syntax is never suppressible. A bare `nosemgrep` suppresses upstream-backed branches only, not every extension rule. This is an explicit interpretation of the requirement to honor upstream comments while retaining independent native checks. It cannot be advertised as zero false positives or complete upstream Semgrep parity before verification.

##### 1.1 Supported syntax

The grammar applies to the comment body after removing actual delimiters. Python and patches use `#`, JavaScript uses `//` and `/* ... */`. Strict JSON has no comments. Inside a verified embedded JS unit only, recognize actual decoded JS comments; ordinary JSON string text is not a directive. Do not insert suppression comments into JSON via automatic action. No `nosem`, lowercase canonical IDs, wildcard, category or branch key alias. Keywords and IDs case-sensitive. `# frappe-ignore: FR-SEC-001, FR-TX-001` is valid; no bare `frappe-ignore` form. Examples:

```python
# nosemgrep: frappe-manual-commit
frappe.db.commit()
frappe.db.sql(query)  # nosemgrep
frappe.get_doc('Customer', name)  # frappe-ignore: FR-PF-001
frappe.db.commit()  # Required operational boundary; nosemgrep: frappe-manual-commit
```

```javascript
// frappe-ignore: FR-CR-008
cur_frm.refresh();
frappe.msgprint('Welcome'); // nosemgrep: frappe-missing-translate-function-js
/* nosemgrep */
frappe.msgprint('Message');
```

Formal directive grammar (ASCII identifier matching, horizontal whitespace only):

```text
canonical-id  := FR-[A-Z]+-[0-9]{3}     (must be exact registered ordinary ID)
upstream-id   := [A-Za-z0-9_-]+         (must be exact registered YAML selector)
selector-list := id (hws* ',' hws* id)*
upstream      := 'nosemgrep' (hws* ':' hws* selector-list)?
canonical     := 'frappe-ignore' hws* ':' hws* selector-list
hws           := space or tab
```

A directive starts at the beginning of a trimmed comment body or immediately after a literal semicolon or same-language comment marker inside that body, with optional horizontal whitespace. This permits an explanatory prefix such as `# deliberate maintenance; nosemgrep`. Stop the selector payload at a semicolon or an explicit ` -- ` reason delimiter or same-language comment marker; do not treat arbitrary following prose as selectors. One directive per segment. Ignore delimiters inside balanced single/double/backtick quoted comment examples; an unterminated quoted example is not a valid directive segment. This is a bounded comment-body scan, not a source parser. Bare `nosemgrep` is valid only if remainder is empty or an explicit reason delimiter/next directive. Bare `nosemgrep:` or trailing comma, mixed invalid grammar, keyword inside a word or quoted illustrative code within a comment are not directives. For block comments, strip delimiters and conventional leading `*` on each physical line; accept directive only if the entire block is single-line, or its own final content line contains the directive (anchor at closing line). Multiline blocks with directive on an earlier line are ignored to avoid suppression across ambiguous source. Document this deliberate supported syntax; P21 tests actual upstream parity including common comments with rationale. No broad fuzzy parsing or silent aliasing. Unknown syntactically valid selectors do not suppress; known selectors in a syntactically valid comma list still apply. Invalid entire list grammar suppresses nothing. Report sanitized configuration/telemetry for malformed/unknown selectors only when requested by diagnostic tooling, not a new diagnostic ID or coverage failure. Repeated valid selectors deduplicated.

##### 1.2 Anchor and association

P05 Evidence has primary and subject spans; neither is necessarily the upstream match start. Refine its closed evidence contract with required `suppression_span: SourceSpan` (nonempty when a token/node exists, zero-length only for a defined source-level/EOF anchor or a verified FR-SYS-001 CONFIRMED_SYNTAX insertion boundary (C30), with identical subject/primary/suppression spans; inside captured root, not related file). This is an explicit P06 contract addition requiring approval, not a new rule or evidence kind. Each detector sets this span to the matching construct at its actual suppression anchor: e.g. call expression start for commits/SQL; decorator or function match start for endpoint policy as specified by rule recipe; repeated key occurrence for duplicate keys; hook assignment/key for hook checks. For upstream branch use actual equivalent pattern match's start, not a guessed `Finding.primary_span`; later detailed rule docs bind anchors per branch. For native/canonical suppression, use semantic subject start shared across branches and `suppression_span` of any supporting evidence for that same FindingKey. The union ensures a canonical suppression at one valid branch anchor removes all same-finding support, while branch-specific upstream suppression remains local. No unrelated range-based grouping.

`SourceMap` maps root spans to physical zero-based lines. For embedded JS, derive unique verified unit from enclosing mapped raw host string and map the anchor to decoded unit offsets; use the unit's logical line numbers and comment token spans. Do not let a comment in one embedded unit suppress any other unit or host JSON diagnostic. Source identity and unit mapping must be captured together. For zero-length syntax regions, mandatory immunity applies. For core source advisory anchor start-of-file line; no broad file directive. A comment on the final line of a multiline construct does not suppress an anchor on its first line unless a separate matching branch actually anchors there. Rule recipe and documentation must state anchor location. No matching against all lines spanned by a diagnostic.

Association algorithm for each actual comment token (or single recognized directive within it):

1. Determine logical comment end line and whether comment is standalone: only horizontal whitespace from physical/logical line start to first delimiter and from closing delimiter to end of line. For multiline block use first/last lines and ensure no code before/after block; comment anchor is closing line. Python/JS line comment trailing after code is not standalone; patch parser distinguishes actual comment from `execute:` payload.
2. Trailing/inline comment applies to anchor on its same line (including block comment before code on that line). Standalone comment applies only to immediately following physical/logical line; no blank/comment skipping, no range/indentation propagation and no scan for next statement. For inline multiline block, only closing line association allowed. EOF standalone has no target. Comment on unrelated lines cannot suppress.
3. For canonical directive collect target lines and exact rule IDs in source/unit-specific index. For upstream directive collect wildcard or exact selectors in same index. Never cross URI/source identity. Match line numbers via SourceMap, not raw text substring offsets or display UTF-16 columns.
4. Mandatory syntax bypasses suppression. `frappe-ignore` suppresses the whole canonical group if any accepted anchor matches; `nosemgrep` suppresses only evidence whose branch has a nonempty selector set and whose entire selector set is matched by applicable directives (bare upstream covers every selector). All current 58 assignments have one exact selector per mapped branch. Upstream-only support can disappear, but native support never gains upstream selectors through merging. The upstream rule `FR-CR-008` is a merged single upstream-backed branch, so `nosemgrep: frappe-cur-frm-usage` suppresses that branch, including old equivalent behavior; it is not separately duplicated as native support.
5. If actual comment coverage unavailable in a region with suppressible evidence, do not interpret raw lines or pretend absence of directives. Withhold only affected evidence whose suppression status cannot be established; attach sanitized `ValidationIssue(suppression_unavailable)` to affected branch, mark overall validation PARTIAL if otherwise complete, without rewriting detector evaluation status or raw count. Mandatory syntax and other reliably covered findings remain. P03/P19 prohibit caching partial outcomes. An unavailable comment provider with no affected candidates does not itself make result partial. JSON without eligible embedded unit uses known no-comments policy, not unavailable. In recovered parse regions only proven comment tokens and reliable anchor mapping are used; uncertain comments are not fabricated; no fix on recovered proof.

##### 1.3 Neutral contracts and implementation file

Add neutral types to `diagnostics/models.py`. `suppression.py` consumes `CommentFact`, source map and captured unit maps, with no parser or transport dependency and no filesystem access.

```python
class SuppressionKind(str, Enum):
    CANONICAL = 'canonical'
    UPSTREAM = 'upstream'

@dataclass(frozen=True, slots=True)
class SuppressionDirective:
    kind: SuppressionKind
    selectors: tuple[str, ...]   # sorted unique exact valid selectors
    blanket: bool                # upstream only; selectors empty iff blanket
    comment_span: SourceSpan     # host coordinates
    unit_span: SourceSpan | None # enclosing raw JSON string span; None for root
    target_line: int             # zero-based in root/unit logical text

@dataclass(frozen=True, slots=True)
class SuppressionIndex:
    directives: tuple[SuppressionDirective, ...]
    # implementation may build immutable lookup keyed by (unit_span, line)

class SuppressionDecision(str, Enum):
    KEEP = 'keep'
    SUPPRESS = 'suppress'
    UNKNOWN = 'unknown'
```

Required pure functions: `build_suppression_index(ctx, registry) -> SuppressionIndex` (context read-only comment capability plus mapping/coverage; registry provides exact valid names); `canonical_suppression(index, key, evidence, declaration, ctx) -> SuppressionDecision`; `upstream_suppression(index, evidence, branch, ctx) -> SuppressionDecision`. `ctx` is captured read-only source mapping and comment coverage, not an engine handle. The policy owns group-level canonical decision; suppression module does not format messages, select severity or mutate evidence. Memoize once per request, only if suppressible raw evidence exists in relevant domains. No independent parser and no dynamic selector regex built from user data. Cancellation checked during index construction and policy loops.

#### 2. Overlap and precedence

Policy must distinguish invalidity prerequisites from independent concerns. The following matrix is exhaustive at policy level; any new cross-rule overlap exception requires explicit design approval. Prefer mutually exclusive evidence predicates in detector recipes instead of dropping independently true findings after execution. No global severity-wins or range-only suppression. The table is a required detector semantic contract: e.g. a wrong-kind rule cannot assert on an unresolved target; no dependent diagnostic hidden merely because predecessor rule disabled or suppressed. A subject-specific valid proof is necessary for dependent checks even when prerequisite diagnostic is disabled.

| Relationship | Required precedence / independence |
|---|---|
| API-001 vs API-002/API-003, HK-005/010/011/012 | Known unavailable candidate only API-001 for that availability failure; deprecated applies only to known available subject. Unknown names only when absence proven in appropriate metadata; no unknown + unavailable duplicate. Separate unrelated keyword issues on independent available subject retained. |
| DT-001 vs DT-002/004/005/006/007 | Missing/unknown DocType cannot prove missing field, metadata-based Single mismatch or controller state. Structural upstream Single pattern may still independently match without metadata; keep it, not hidden by missing DocType. |
| DT-002 vs DT-007 | Same resolved field: missing field only DT-002; known existing wrong table kind only DT-007. No duplicate if both primary ranges coincide. |
| DT-003 vs DT-001/002 | Schema member link/table/fetch failure owned by DT-003, including missing target within its declared JSON role; do not re-emit generic field/DocType rule for same member. Independent references in embedded expressions keep DT-002. |
| HK-001 vs HK-007/HK-009/HK-002/003/004/006 | Unresolved path -> HK-001; resolved wrong kind -> HK-007; resolved correct callable kind with missing whitelist -> HK-009 as applicable. Signature checking requires a resolved appropriate callable; whitelist and signature failures can both be true. Missing assets owned by HK-013. No generic path error for asset. |
| HK-008 vs HK-015 | Override conflict and controller replacement policy are distinct; retain both if independently proven, even at same hook assignment. |
| HK-014 vs other hook rules | Opaque expression advisory does not fabricate unresolved target; independent proven hook facts still evaluated. |
| API-004/005/006 | Caller role is mutually exclusive (enqueue, JS endpoint, other Python callable). For JS endpoint, unresolved target/wrong kind vs resolved function lacking whitelist are distinct causal branches; do not assert both for same target. API-007 missing args only when resolved usable signature, not fabricated from unresolved/wrong-kind target. |
| PT-004 vs PT-001/002 | Malformed entry not valid dotted module; no invented resolution or duplicate from invalid token. Valid entries elsewhere remain checked. Missing module vs missing execute mutually exclusive; valid duplicate can also reference missing module, retain both. PT-003 refers to Python module registration, not broken text entry. |
| TX-001 vs SEC-015 / TX-004 | Manual commit, safe-method side effects and lifecycle external effects are independent concerns; no cross-ID hide. |
| TX-003 vs SEC-015 | Enqueue timing and safe HTTP semantics independent; native/upstream explicit flags may differ, preserve both matching obligations. |
| SEC-002 vs SEC-005/014/015 | Guest exposure, permission bypass, missing annotations and side effects independently proven; no blanket security dedup. |
| CR-006 vs CR-010 | Local proxy overwrite and imported-object monkey patch distinct; both allowed if same assignment proves both. |
| TR-001/002/003 | Empty decoded key not placeholder-only; whitespace-only is boundary whitespace unless exact upstream predicate independently proves another concern. Do not silently broaden exact placeholder patterns. |
| TR-004/005/006 vs UX-001/RP-001/002/UX-002/TR-007 | Bad translation construction and untranslated message/label distinct; a recognized translation wrapper is not raw untranslated text just because its argument format is bad. Report options/business values independently proven. |
| SYS-001 vs all others | Confirmed syntax always retained; proven independent facts in recovered source may still yield findings. No source-wide blanket hide and no uncertain findings or fixes. |

No post-policy cross-rule winner table beyond these semantic ownership/prerequisite rules: if runner outputs mutually incompatible proof for same candidate, treat as detector contract defect (sanitized issue, withhold conflicting evidence, partial result), never choose highest severity or suppress the lower rule. Concrete conflict keys require same source/candidate and reason, not overlapping spans alone. Later individual specs define candidate normalization and prerequisite lookup; P06 does not implement their predicates. P21 fixtures must prove disabled or suppressed prerequisite diagnostic does not cause dependent false positives. Independent evidence always survives unless its own policy suppresses it.

#### 3. Deterministic application contract

Use P05 `RuleRun`, `FindingKey`, `Finding`, `CoverageSummary`, `ValidationIssue`; add neutral result type:

```python
@dataclass(frozen=True, slots=True)
class PolicyResult:
    findings: tuple[Finding, ...]
    coverage: CoverageSummary
    issues: tuple[ValidationIssue, ...]
```

`DiagnosticPolicy.apply(ctx, run) -> PolicyResult` uses the same immutable registry injected into policy at construction (or exact registry passed to select captured for request; choose constructor injection for a single catalogue instance). `select(ctx, registry)` asserts that registry identity matches policy instance. No re-reading configuration or registry during apply. Policy verifies run matches selected branch refs and captured context; invalid results produce runner/service issue per P05, not fallback output.

Algorithm:

1. Check cancellation and captured currentness per P03; if stale/cancelled return terminal through service, no publication/cache. Copy immutable raw evidence in P05 stable ordering. Ensure each evidence branch is known, selected and schema-valid, including required anchor. Defense-in-depth verify effective enablement; disabled matches indicate runner defect, not a reason to publish. Mandatory syntax cannot be silently lost due to configuration.
2. Group raw records by exact P05 FindingKey `(rule_id, source, subject_span, discriminator)` before suppression only to compute group canonical-anchor union; retain all branch-level records. Do not yet coalesce across branches or choose message. For each group evaluate P06-C configured canonical suppression first (matching root host path; mandatory exempt), then inline canonical suppression; if true remove all supports (except mandatory). Else for each evidence apply upstream decision. Known suppression from any applicable configured or inline directive wins over unknown for that evidence; unknown configured or inline canonical suppression means withhold group unless all supports already certainly suppressed, with issue as §1.2. Group with no survivors emits nothing. Preserve surviving evidence from independently proven branches.
3. Check mutually incompatible evidence as required by §2. No removal of independently true findings. Identical raw evidence records deduplicate using P05 typed stable key including branch ref, subject, primary, suppression span, proof origin, field values and related locations. Same branch/subject with different relevant evidence remains distinct. Keep no discarded/suppressed evidence in public Finding or action payload. For a single canonical group sort surviving supports by `(proof_rank, primary.start, primary.end, branch_key, typed_evidence_sort_key)` where `EXACT` and `CONFIRMED_SYNTAX` rank 0, `RECOVERED_PROVEN` rank 1. P05 validated typed values use canonical order (field name and type-tagged value; related span with source identity); no Python hash ordering. Choose first surviving primary span. Format message once via declaration formatter using surviving evidence only, same stable order; do not use text for keys. If formatter fails or returns invalid/empty output, record issue, withhold finding, mark partial; no generic message fallback. Do not expose raw exceptions.
4. Severity comes from `effective(declaration, ctx.effective_policy)` alone (mandatory error), no per-branch max or severity escalation based on count. Union authorized related locations from surviving support, dedup by captured source identity + span, stable sort. Keep evidence tuple immutable in stable order. Final findings sorted per P05 `(primary.start, primary.end, rule_id, subject.start, subject.end, discriminator)`. Suppression and dedup never affect authorization or syntax mandatory status.
5. Coverage vector remains one record per branch. `raw_matches` remains count of validated records before policy; `surviving_matches` counts distinct evidence actually represented in emitted findings, zero for suppressed/disabled/not-applicable branches. Keep evaluated/indeterminate counts and branch states unchanged by presentation. Add issues for withheld uncertain or contradictory evidence without changing evaluation count. Overall partial on unresolved policy issue even if all detector branches evaluated; distinguish policy issue from intentional suppression. Aggregate duplicate issues by P05 stable reason/branch/capability/span/detail. No claim of clean when all ordinary rules disabled; coverage explicitly shows disabled states; complete means all enabled applicable obligations evaluated, not a guarantee of program correctness. No cache writes for incomplete results.
6. Service finalizes immutable result and dependencies and rechecks currentness. LSP mapping does not reapply suppression, severity, dedup or infer error from missing IDs. MCP receives identical findings/coverage for identical inputs. P19 cache records store policy-compatible final evidence and coverage; no old IDs, no migration fallback.

#### 4. Suppression quick-action boundary

P17/P18 implement executable actions, not P06. This section specifies occurrence suppression only; P06-C defines separate scoped configuration actions, including strict JSON file suppression via policy. This policy requires the canonical action to use `frappe-ignore: <canonical-id>` only, never insert blanket `nosemgrep` or old IDs. Offer only ordinary currently surviving exact findings in eligible Python/JS/patch source. Use verified safe trailing comment on exact target anchor line or standalone immediately preceding anchor; if statement layout, backslash continuation, string/template/comment boundaries, indentation, existing directive, other same-line findings or stale evidence make insertion ambiguous, no executable action unless a guarded transformation preserves syntax and previews affected findings. Do not append another directive into a string, insert into strict JSON, change a parser recovery region, execute source or mutate files. Merge existing canonical selector list only when safe and preserve explanation and unrelated selectors. No automatic suppression of mandatory syntax, access denial, I/O, incomplete coverage or cross-file related target. Revalidate proposed edit with same accepted settings and context; suppression should remove intended canonical finding, not hide additional unrelated concerns unexpectedly. P17 chooses review/confirmation rules and exact edit mechanics; P18 binds rule-specific actions. User-authored directives remain valid independently of action availability.

#### 5. Named acceptance matrix (planned tests, not executed)

Use approved paths under `python/tests/diagnostics/`; `typescript/test/diagnostics.test.ts` for settings client. Each test supplies a minimal fixture and explicit expected state. Parameterize canonical/branch matrix and path examples rather than create repetitive test modules. Existing mixed suites remain migration regressions (P21).

| ID | Test location/name | Input / required assertion |
|---|---|---|
| P06-T01 | `test_registry.py::test_policy_catalogue_exact_defaults` | All 86 canonical IDs, exact current P06-A defaults, 29 E/32 W/25 I; mandatory syntax only. 74 enabled and 12 opt-in; compare all declared defaults, not merely enabled findings. |
| P06-T02 | `test_registry.py::test_policy_branch_matrix_complete` | Exactly 127 distinct refs; exact domain/profile/role/version/selector matrix; 50 unique selectors, 58 assignments. |
| P06-T03 | `test_registry.py::test_policy_invalid_declaration_rejected` | Bad enum, unknown profile, wrong selector or mandatory flag -> registry construction error. |
| P06-T04 | `test_policy.py::test_default_settings_all_rules_enabled` | true, `{}` -> 74 enabled, 12 opt-in disabled; declaration default severity only. Explicitly enabling each ordinary opt-in uses existing canonical override. Mandatory syntax remains protected. |
| P06-T05 | `test_policy.py::test_master_disable_keeps_syntax` | false + per-rule true -> all applicable ordinary disabled, syntax selected. |
| P06-T06 | `test_policy.py::test_per_rule_severity_override` | SEC-001 error override affects both matching branches and exactly one finding. |
| P06-T07 | `test_policy.py::test_invalid_settings_atomic_rejection` | Mixed valid override and old ID, unknown selector, wrong case, branch key, mandatory ID, bool-as-int, null, unknown field, invalid severity -> reject full payload. |
| P06-T08 | `test_policy.py::test_normalization_and_override_removal` | Reordered object -> same normalized snapshot; explicit default-equal override is retained (may override inherited policy); remove override -> inherited value; compare effective source policy to decide invalidation. |
| P06-T09 | `test_service.py::test_invalid_initial_configuration_not_clean` | Invalid initial host settings -> configuration issue, no successful clean validation. |
| P06-T10 | `test_service.py::test_invalid_update_retains_accepted_snapshot` | Rejected update explicit; current accepted snapshot unchanged; corrected update accepted. |
| P06-T11 | `test_policy.py::test_all_path_profiles` | Parameterized P06-A profiles with positive/negative boundaries: `test_a.py`, `contest_a.py`, `test_a.py.bak`, exact `doctype`/`report`/`regional`/`patches`/`demo` segments, nested files, root `hooks.py`, `frappe/tests/ui_test_helpers.py`. |
| P06-T12 | `test_policy.py::test_path_normalization_windows_and_posix` | Same logical relative segments with either separator, case-sensitive file spelling; no substring matches. |
| P06-T13 | `test_policy.py::test_missing_snippet_path_not_assumed_allowed` | Pathless Python: ALL selected, exclusion-only not-test unknown, include-only doctype unknown; compatible mandatory syntax selected. |
| P06-T14 | `test_policy.py::test_verified_snippet_context_role` | Authorized context supplies path scope; unauthorized context rejected before selection; snippet not real disk identity. |
| P06-T15 | `test_policy.py::test_native_scope_survives_upstream_exclusion` | test_*.py SQL and patches/demo lifecycle commit: native branches selected, upstream excluded. |
| P06-T16 | `test_policy.py::test_known_exclusion_beats_unknown_role` | Known excluded path and unknown role -> not applicable; disabled compatible branch not unknown. |
| P06-T17 | `test_policy.py::test_hooks_and_embedded_domains` | Verified hooks Python both domains; normal Python not hooks; JSON eligible embedded only, no standalone JS branch leakage. |
| P06-T18 | `test_policy.py::test_patch_snippet_without_app` | PT-004 and duplicate structural checks available; target resolution partial when ownership required. |
| P06-T19 | `test_policy.py::test_cur_frm_not_version_gated` | v13, v14, unknown -> same upstream global reference branch. |
| P06-T20 | `test_policy.py::test_version_unknown_and_clamped_no_false_deprecation` | Unknown, develop, clamped versions without proof -> indeterminate; exact independent intro fact permits only proven unavailable; no latest substitution. |
| P06-T21 | `test_policy.py::test_known_unavailable_not_unknown_or_deprecated` | Known removed event -> API-001 only; unknown distinct key -> HK-005; disabling API-001 does not create false unknown. |
| P06-T22 | `test_suppression.py::test_python_inline_and_previous_line` | Canonical and upstream comments anchored same/next line; intervening blank line no suppression. |
| P06-T23 | `test_suppression.py::test_javascript_comment_tokens` | `//`, single-line block, final-line multiline block; literal URL, regex, template text not comments. |
| P06-T24 | `test_suppression.py::test_python_strings_and_patch_payload_not_comments` | Triple-quoted/string text and `execute:` payload don't suppress; actual patch comment does. |
| P06-T25 | `test_suppression.py::test_exact_selectors_and_lists` | Exact comma lists, duplicate selectors, unknown valid selector alongside known; malformed list, wrong case, bare frappe-ignore, empty nosemgrep: suppress nothing. |
| P06-T26 | `test_suppression.py::test_reason_delimiters` | `# rationale; nosemgrep: ... -- explanation` parsed; keyword inside longer word or quoted illustration ignored. |
| P06-T27 | `test_suppression.py::test_upstream_blanket_only_upstream` | Native+upstream SQL match with bare nosemgrep -> native survives. |
| P06-T28 | `test_suppression.py::test_upstream_specific_branch_scope` | Distinct TX-002 direct/helper selectors; suppress only matching branch and anchor. |
| P06-T29 | `test_suppression.py::test_canonical_group_suppression_at_branch_anchor` | One canonical group two primary/anchor spans; canonical directive at either valid anchor suppresses both, unrelated same ID at another subject retained. |
| P06-T30 | `test_suppression.py::test_multiline_anchor_not_span_overlap` | Directive on last line of multiline call not first-line anchor -> keep unless branch anchor there. |
| P06-T31 | `test_suppression.py::test_embedded_json_unit_isolation` | Escaped embedded comments map to unit logical line, no cross-unit/host suppression; ordinary strings no directive. |
| P06-T32 | `test_suppression.py::test_mandatory_syntax_not_suppressible` | Both directive kinds near confirmed syntax, master off -> syntax error retained. |
| P06-T33 | `test_suppression.py::test_unicode_crlf_and_eof` | Astral character, CRLF, EOF and block comment coordinate mappings exact. |
| P06-T34 | `test_policy.py::test_unavailable_comment_facts_partial` | Withhold uncertain suppressible evidence, preserve reliable independent evidence, raw counts unchanged, issue and partial result. |
| P06-T35 | `test_policy.py::test_same_subject_two_branches_one_finding` | Two surviving supports -> one canonical finding; duplicate identical evidence -> one support per distinct record. |
| P06-T36 | `test_policy.py::test_distinct_subjects_and_concerns_preserved` | Same primary span differing discriminator or canonical ID -> separate findings. |
| P06-T37 | `test_policy.py::test_primary_and_message_from_surviving_evidence` | Remove preferred upstream support; native primary/message and related locations recomputed; no suppressed proof in action payload. |
| P06-T38 | `test_policy.py::test_deterministic_order_under_shuffled_matches` | Shuffle raw matches, duplicate support, related locations -> identical result ordering and severity. |
| P06-T39 | `test_policy.py::test_coverage_preserved_after_suppression` | Raw 2, surviving 1 or 0, evaluated and indeterminate counts unchanged; disabled distinct from evaluated. |
| P06-T40 | `test_policy.py::test_overlap_prerequisite_independence` | Parameterized §2 missing/wrong-kind/whitelist/field/patch scenarios; disabled/suppressed prerequisite does not generate dependent false positive. |
| P06-T41 | `test_policy.py::test_independent_security_transaction_findings` | Same call proves TX-001 and SEC-015 -> both, distinct severity; override policy+conflict both. |
| P06-T42 | `test_policy.py::test_formatter_failure_no_message_fallback` | Formatter exception -> affected finding withheld, issue/partial, other findings preserved. |
| P06-T43 | `test_service.py::test_authorization_before_policy` | Denied source with master off and comment -> rejected, no parser access. |
| P06-T44 | `test_service.py::test_settings_change_stales_inflight_result` | Worker captured old severity; accepted update affecting this source -> stale, cannot publish/cache or offer action. |
| P06-T45 | `test_cache.py::test_settings_and_policy_identity_isolation` | Changed effective settings/policy/version invalidates cache; equal normalized settings permit eligible reuse; no old record migration. |
| P06-T46 | `test_lsp_diagnostics.py::test_exact_severity_mapping` | Error=1 warning=2 info=3; invalid enum impossible or explicit error, never default warning. |
| P06-T47 | `test_mcp_validation.py::test_shared_policy_no_caller_override` | Equivalent captured context -> same findings/settings; untrusted extra override rejected. |
| P06-T48 | `test_lsp_actions.py::test_suppression_action_eligibility` | Exact ordinary Python/JS/patch finding eligible; mandatory, JSON, recovered, stale, ambiguous or protected source no edit. |
| P06-T49 | `typescript/test/diagnostics.test.ts::readsEffectiveDiagnosticSettings` | All five defaults, user/workspace override, removed keys, master off payload; no manual coercion. |
| P06-T50 | `typescript/test/diagnostics.test.ts::diagnosticSettingsChangeDoesNotRestartEditor` | New complete payload, no unrelated restart, P20 acknowledgement and refresh. |

P21 additionally runs upstream annotated fixtures with their intended logical path, never infer from test archive filename alone where rule path excludes fixture directory. Explicitly record approved deviations between native matching and upstream patterns; compare upstream executable behavior where feasible in the compatible test environment, not a runtime Semgrep dependency. Include all original 50 selectors and paths in permanent documentation as user-facing semantics without internal audit history. All 50 cases above (plus P06-C cases) are planned acceptance obligations; no test implementation or execution authorized in P06.

#### C29 — Suppression unavailable service outcome

Add the following member to P05 §5 `IssueReason` (no diagnostic ID, parser reason, evidence reason or alias):

```python
SUPPRESSION_UNAVAILABLE = 'suppression_unavailable'
```

The P06-B §1.2 step 5 suppression phase emits `ValidationIssue(reason=IssueReason.SUPPRESSION_UNAVAILABLE, message='Suppression status could not be established.', branch=affected_branch, capability=actual_known_capability_or_None, span=actual_authorized_root_anchor_or_None, detail_code=None)`. Fixed message is a selected sanitized design value; it contains no source text, paths or provider exception. Branch is required for this reason. Optional capability and span only from actual authorized capture, never invented. This is service-level uncertainty in suppression association, not a new P04 parser FactIssue detail code. Preserve existing FactIssue enum unless a separate correction demonstrates need. Use deterministic existing issue ordering/dedup for the branch and span; ordinary evidence can survive if independently suppression-proven. Do not change detector evaluation state/raw counts. Withhold only affected uncertain evidence, update surviving counts according to existing P05/P06 partial coverage contract; preserve null/unknown if the final count is not established rather than manufacturing zero. If otherwise complete, overall status partial; terminal access/rejection/cancellation/stale rules retain precedence. Mandatory syntax bypasses suppression, as does known no-comments host JSON policy in the sense of no applicable inline directive; eligible mapped embedded units follow actual P06 unit policy. No affected candidates means no new issue or partial solely due to unavailable comment facts. No raw scan fallback. No action from the issue itself or withheld evidence.

P19-B cache codec accepts canonical IssueReason as a typed issue but refuses persistent partial outcomes, including partial with zero findings. An inconsistent complete record carrying this issue is rejected. Existing source digest, build compatibility and committed-index transaction guards remain. P20 LSP status/coverage and MCP IssueView carry canonical reason, sanitized message, exact branch and proven optional fields, using existing bounded transport; no new protocol key or diagnostic. MCP partial is not clean even when zero findings; existing truncation counts preserve issue omission semantics. P17/P18 guidance requires surviving finding, never protected/withheld evidence. Verify P06-T34 and existing P20 issue/status/coverage serialization plus P19 cache rejection. No new capability or execution result.

C30: mandatory verified insertion boundary may be interior or EOF; ordinary interior zero-width anchors forbidden. No suppression of mandatory syntax.

#### P06-C-app-site-policy-and-scale — operative technical contract

#### 1. Objectives and existing integration points

Support benches with multiple first-party and vendor apps, multiple sites, standalone app checkouts, remote extension hosts and large indexed workspaces. Diagnostics are independent from completion, navigation, schema/symbol indexing and semantic highlighting: disabling diagnostics on an app never removes its metadata from other apps' analysis. No policy-controlled expansion of access roots or site membership. The source's owning app, not the app defining a referenced DocType or hook target, controls the finding. Related locations in other apps never change this ownership.

Existing source verified in supplied extension archive:

| Actual location | Reuse / required change |
|---|---|
| `python/frappe_engine/bench_graph.py:873–879`, `allowed_roots` | Reuse authorized discovery roots; no arbitrary config path. |
| `bench_graph.py:2437–2451`, `get_app_for_path` | Currently reads current snapshot/file index and `_app_roots`; extend P03 capture to use immutable ownership and root records, including new unsaved file ownership by unique containing root. |
| `bench_graph.py:2423–2432,2457–2460`, `configure_editor`, `is_lsp_enabled` | Preserve existing editor participation independently. Diagnostic policy never re-enables excluded source. |
| `bench_graph.py:2140–2147`, `get_text` | Ordinary reads may prefer editor buffer; policy files require guarded disk-only read, not this buffer preference. |
| `typescript/src/extension.ts:149–225`, `registerBenchFileWatcher` | Existing bench `apps/**` / standalone `**` watchers batch create/change/delete; reuse event plumbing and explicitly cover each discovered authorized app root not covered by existing watcher (including linked roots). No watcher per source file. |
| `typescript/src/extension.ts:704–714` | Add diagnostics-specific change dispatch; no restart or general editor reconfiguration solely for policy. |
| `python/lsp_server.py:2139–2175`, `_refresh_editor_results`, `configure_editor` | Existing refresh increments global generation and requeues editor/workspace; extract targeted policy invalidation to proposed `frappe_lsp/diagnostics.py` rather than calling general refresh for every override. |
| `lsp_server.py:306–309`, `_diagnostic_scope` | Current disk cache scope lacks diagnostic settings/app policy; P19 includes effective source policy and policy observation. |
| `python/mcp_protocol.py:812–850`, `_tool_validate_file` | Same authorized captured source ownership and policy resolution for files and verified snippet context; no caller override. Standalone host loads same on-disk app policies with trusted host settings. |

#### 2. Public schema and examples

P06 §3 defines five window settings: `enabled`, `rules`, `suppressions`, `apps`, `sites` under `frappe-vscode.diagnostics`. Scope `apps[name]`, `sites[name]`, `sites[name].apps[name]` and repository policy share the same closed ScopePolicy schema, except only site entries may have nested `apps`. All fields optional, absent means inherit/no contribution. No recursive scopes. App/site keys exact case-sensitive names from discovery; accept structurally valid not-yet-discovered names as inert overrides, so settings can be shared across benches without an error. Names nonempty, no whitespace at ends, slash, backslash, NUL/control characters, `.` or `..` entire key; never use key to construct filesystem paths. Reject ambiguous duplicate discovered names rather than choose a root. No wildcard names or matching by prefix. Actual site identity is the trusted captured site, not a string extracted from source.

| ScopePolicy key | JSON contract |
|---|---|
| `enabled` | boolean; optional |
| `rules` | object with only 85 configurable canonical keys; optional `enabled:boolean`, `severity`: one of `error`, `warning`, `info`; no additional keys |
| `severityMap` | object with only `error`, `warning`, `info` keys; values one of same three strings; no chaining within a layer |
| `suppressions` | array of SuppressionRecord objects, exact shape below |
| `apps` (site scope only) | map of app keys to ScopePolicy, without further nesting |

SuppressionRecord requires exactly `paths: string[]`, `rules: string[]`, `reason: string`. Arrays nonempty, each element valid, unique after normalization. Reason nonempty after trim, single line, at most 512 code points, no controls; does not affect semantic suppression identity. Paths and rules within a record are OR, between dimensions AND; any matching record suppresses the canonical finding. Use `paths:["**"]` for whole app; use `rules` explicit canonical IDs only, no `*`, category selectors, upstream IDs, mandatory rule, or branch selector. Unknown fields, null, wrong enum/case, bool-as-int, malformed patterns and unknown IDs reject the containing snapshot/file; no legacy aliases. `severityMap` cannot disable a rule. Empty maps/arrays legal, empty rule override legal no-op. Duplicate JSON object keys rejected, including nested duplicates. JSON is UTF-8 strict, no comments, trailing commas, NaN/Infinity or executable references. BOM rejected. Existing protected path/size rules apply. Proposed additional policy resource limits: 256 KiB per disk file, 2 MiB serialized host payload, max 512 suppression records per layer, 128 paths and 85 IDs per record, path pattern <= 512 code points / <= 64 segments, max nesting as schema requires. Enforce before expensive matching; P22 must benchmark these bounds and approve changes if needed; oversized policy is invalid, never truncated. No new diagnostic IDs for configuration errors.

Example VS Code `settings.json`:

```json
{
  "frappe-vscode.diagnostics.enabled": true,
  "frappe-vscode.diagnostics.rules": {"FR-SEC-001": {"severity": "error"}},
  "frappe-vscode.diagnostics.suppressions": [],
  "frappe-vscode.diagnostics.apps": {
    "frappe": {"enabled": false},
    "erpnext": {"severityMap": {"error": "warning", "warning": "info"}},
    "my_app": {"suppressions": [{"paths": ["my_app/patches/**/*.py"], "rules": ["FR-TX-001"], "reason": "Intentional patch transaction boundary"}]}
  },
  "frappe-vscode.diagnostics.sites": {
    "dev.localhost": {"rules": {"FR-QL-004": {"enabled": false}}},
    "prod.localhost": {"apps": {"my_app": {"rules": {"FR-QL-004": {"enabled": true, "severity": "error"}}}}}
  }
}
```

Example tracked `<app-root>/frappe-diagnostics.json` (path relative to actual app checkout root, not Python package directory):

```json
{
  "rules": {"FR-SEC-001": {"severity": "error"}},
  "suppressions": [
    {"paths": ["my_app/legacy/**/*.js"], "rules": ["FR-CR-008"], "reason": "Migration tracked by team"}
  ]
}
```

For a bench `apps/my_app/my_app/patches/a.py`, suppression path is `my_app/patches/a.py`. For global and site suppressions, also use app-relative paths for owned sources; an identical pattern can match multiple apps by design. For authorized unowned source use path relative to its unique containing workspace root; app layers never apply. No pathless matching by guessing a file name. No per-directory config file cascade, `.semgrepignore` reader, `.gitignore` reinterpretation, or dynamic policy script. Workspace policy changes do not alter branch applicability matrix or source permissions.

#### 3. Effective policy algorithm (normative)

Resolve ordinary policy in increasing priority:

1. Canonical declarations.
2. Global workspace `rules`, `suppressions`.
3. Authorized owning app-root repository policy (if present and valid).
4. Workspace `apps[app]`.
5. Workspace `sites[site]` (exclude its nested apps map from this layer).
6. Workspace `sites[site].apps[app]`.

Mandatory protection is outside the hierarchy. `global.enabled=false` is a hard gate for all ordinary rules; no scope or rule true can defeat it. Scope gate starts true, nearest explicit `enabled` in layers 3–6 replaces previous scope gate (site-app may explicitly re-enable app for one site). Ordinary rule state starts registry default, each layer's explicit rule `enabled` replaces that field only. Effective enabled = global gate AND scope gate AND rule state. A rule override cannot defeat a false scope gate. `FR-SYS-001` always enabled/error for eligible source; all existing authorization and participation checks occur first.

Severity starts declaration default. At each applicable layer, map incoming severity once using that layer's `severityMap` (identity if absent/key absent), then replace with that layer's explicit per-rule severity if present. A higher-layer map can remap a lower explicit override; higher-layer explicit rule override wins over its own map. No recursive mapping (`error→warning`, `warning→info` maps incoming error to warning, not info). Apply per canonical rule, not branch. Example global SEC-001 error, repository map error→warning, app map warning→info, site rule error, site-app map error→warning and rule error => final error. Removing site-app explicit severity => warning. This makes all layer precedence mechanically predictable. Proposed scope semantics explicitly permit a site or site-app enable to override a lower scoped disable; global remains hard.

Suppression records from applicable layers are additive union, never removed by a higher layer or explicit `enabled:true`. To remove a suppression, edit the defining layer. Global/site suppressions may be broad; prefer app or site-app for exceptions. Configuration suppresses entire canonical group regardless of originating branch, with no upstream selector allowed. Inline `nosemgrep` remains upstream-only; `frappe-ignore` remains canonical. No re-enable directive. Matching configured suppression before inline suppression avoids requiring comment facts for an already certainly suppressed group. Raw evidence/coverage stays evaluated; configured suppressions are not branch disabling, and can be counted with P05 surviving-match counts without introducing a diagnostic ID. P06-B conflict and dedup semantics unchanged.

Pathless snippet: apply global + verified selected site policy; no app or repository policy; no implicit ownership from doctype_context. Report the policy scope as unowned/pathless in context summary; if any applicable configured suppression could affect an ordinary finding but relative path unknown, return UNKNOWN for that group unless an independent inline suppression proves all evidence suppressed. P06-B withholding/partial rules apply. A verified snippet context path uses that app and matching path policy but remains a snippet, with no disk edit authority. Unknown app/site identity due to incomplete discovery is distinct from known absence; do not silently select a less-specific policy for an actual source whose ownership cannot be established. Mark ordinary validation partial/unavailable as appropriate with structured issue; mandatory syntax still independently evaluated.

#### 4. Neutral types and interfaces

Extend `python/frappe_engine/diagnostics/models.py` (all frozen/slots; nested tuples immutable). `RuleOverride`, `DiagnosticSeverity`, `EffectiveRulePolicy` defined in P06. App/site identities refer to trusted capture, not user strings. Use concrete string name and canonical root identity already held in P03 view; no path construction from name.

```python
@dataclass(frozen=True, slots=True)
class ScopedSuppression:
    paths: tuple[str, ...]
    rules: tuple[RuleId, ...]
    reason: str

@dataclass(frozen=True, slots=True)
class ScopePolicy:
    enabled: bool | None
    overrides: tuple[RuleOverride, ...]
    severity_map: tuple[tuple[DiagnosticSeverity, DiagnosticSeverity], ...]
    suppressions: tuple[ScopedSuppression, ...]

@dataclass(frozen=True, slots=True)
class SitePolicy:
    policy: ScopePolicy
    apps: tuple[tuple[str, ScopePolicy], ...]

@dataclass(frozen=True, slots=True)
class DiagnosticSettingsSnapshot:
    enabled: bool
    overrides: tuple[RuleOverride, ...]
    suppressions: tuple[ScopedSuppression, ...]
    apps: tuple[tuple[str, ScopePolicy], ...]
    sites: tuple[tuple[str, SitePolicy], ...]

class RepositoryPolicyState(str, Enum):
    ABSENT = 'absent'
    VALID = 'valid'
    INVALID = 'invalid'
    UNAVAILABLE = 'unavailable'

@dataclass(frozen=True, slots=True)
class RepositoryPolicyObservation:
    app_name: str
    app_root: str  # authorized canonical identity; never serialized to untrusted clients indiscriminately
    state: RepositoryPolicyState
    content_identity: str | None
    policy: ScopePolicy | None
    issue: ValidationIssue | None

@dataclass(frozen=True, slots=True)
class EffectiveSourcePolicy:
    app_name: str | None
    site_name: str | None
    relative_path: str | None
    ordinary_gate: bool
    rules: tuple[tuple[RuleId, EffectiveRulePolicy], ...] # all 86 sorted
    suppressed_ids: tuple[RuleId, ...] # path matched
    unknown_suppression_ids: tuple[RuleId, ...] # path not established
    issues: tuple[ValidationIssue, ...]
    semantic_identity: str # P19 canonical encoding
```

`ValidationRequest.settings` remains P03 trusted `DiagnosticSettingsSnapshot`; `AnalysisContext` adds `effective_policy: EffectiveSourcePolicy | None` and `policy_issue: ValidationIssue | None`. `EffectiveSourcePolicy` represents only a resolved policy; if ordinary policy cannot be resolved (invalid/unavailable repository file or ambiguous ownership), context records an unavailable policy issue; policy selects compatible mandatory branches normally, and selects otherwise potentially applicable ordinary branches with reason `policy_unavailable` for coverage accounting only. Runner marks those branches UNAVAILABLE without preparing facts or calling their detectors (do not mark disabled or evaluated). P06 selection first excludes incompatible domains; global hard disable makes ordinary policy unnecessary and returns disabled, while host surfaces known configuration issues separately. No successful clean ordinary validation under invalid applicable policy. No new BranchState. Use `IssueReason.CONTEXT_FAILED` with closed detail codes `policy_invalid`, `policy_unavailable`, `policy_ownership_unknown`, or `policy_untrusted`; `policy_unavailable` selection reason is the explicit P06 refinement to P05-C. Source-global gate false still produces DISABLED. Mandatory policy is handled without dereferencing a missing effective policy. Do not expose fake `EffectiveSourcePolicy` defaults as usable. P19/P20 define final wire/encoding; source identity remains unchanged.

In `diagnostics/policy.py`:

- `parse_settings(payload: object, registry: RuleRegistry) -> DiagnosticSettingsSnapshot` (P06).
- `parse_repository_policy(text: str, registry: RuleRegistry) -> ScopePolicy` (strict JSON; duplicate-preserving object hook detects duplicates; reuse general strict JSON facility if appropriate, not diagnostics recursion).
- `resolve_scope_policy(settings, repository, *, app_name, site_name, relative_path, registry) -> EffectiveSourcePolicy` (pure; resolution failure returns typed issue through context rather than default policy; use closed internal `PolicyUnavailableError` carrying issue).
- `DiagnosticPolicy.effective(rule, settings: EffectiveSourcePolicy) -> EffectiveRulePolicy`.
- `diagnostics/suppression.py:match_scoped_suppressions(records: tuple[ScopedSuppression,...], relative_path: str | None) -> tuple[tuple[RuleId,...],tuple[RuleId,...]]` (matched and unknown sorted ID sets).

Normalize keys sorted; discard empty overrides only; do NOT discard explicit values equal to declaration defaults, because they may reverse inherited values. Normalize pattern and rule sets; deduplicate records by semantic paths/rules while retaining deterministic provenance/reason list for display/config editing (never choose an edit target by deduplicated semantic record). Preserve raw source revision separately from semantic policy identity. Identity includes effective gate, effective enabled/severity for ordinary rules, matched/unknown suppression sets and usable/unusable state; P19 also includes canonical registry/policy version and other source/context dependencies. Disabled rule severity changes need not invalidate if effective enabled remains false; ignored reason/order-only changes never invalidate findings, but stale configuration edits must be rejected by raw revision checks. Store rule and suppression origin separately for configuration action previews; don't attach every scope map to every finding.

#### 5. Path matching and security

Normalize authorized captured source path to its owner-relative spelling with `/`; no filesystem reads by matcher. Config patterns are case-sensitive, anchored to root, not substring matches. Supported grammar: literal path segments, `*` (zero or more chars within segment), `?` (one code point within segment), whole segment `**` (zero or more complete segments). `**` alone matches every known path. No regex, brackets, braces, negation, `~`, drive prefixes, absolute paths, backslash escapes, empty segments, trailing slash, `.`/`..` segments or embedded `**` (e.g. `foo**bar` invalid). `legacy/**` matches descendants; `**/test_*.py` matches root and nested tests; `patches/**/*.py` matches `patches/a.py` and nested ones, not `other/patches/a.py`. Exact file path is literal unless includes metacharacter; configuration action declines automatic path suppression if actual filename includes `*`/`?` or other unsupported characters. Glob matching is bounded dynamic programming over segments and segment characters; no regex backtracking or expansion across disk. Compile each unique pattern once per accepted policy layer; memoize by policy identity/path and cancellation. For pathless input `**` is not inferred to match unknown root/path; path-dependent applicability unknown. Suppression never affects source access, branch path filters or indexing.

#### 6. Repository policy discovery, trust and failures

Read exactly one `frappe-diagnostics.json` per discovered authorized app root, not every directory or source. At startup or app discovery changes, use immutable captured app root map (including authorized external app roots) and existing `security.py` checks. Require trusted workspace for repository policy ingestion (host trust supplied by composition; standalone MCP explicit trusted host scope, no caller-controlled trust). If host does not grant policy trust, only authorized metadata existence check is allowed, not policy bytes. Confirmed absence can use no repository layer. Presence or inability to establish absence makes ordinary policy unavailable with clear issue; do not silently ignore an existing untrusted policy. Never follow policy symlink outside owning canonical root; require regular file, deny symlink/reparse at policy leaf or escape via path resolution; guard open/read/identity checks against replacement, P03 security invariants. Read saved disk bytes only; unsaved editor config text is not installed. Capture stable disk identity and content digest; verify read coherence before installation. Strict size/encoding/schema checks. `ABSENT` only for confirmed missing exact file; permission/read/unstable failure `UNAVAILABLE`, malformed/oversize/unsafe policy `INVALID`. Invalid or unavailable app policy quarantines ordinary diagnostics for that app, clears old ordinary findings/action eligibility, emits explicit sanitized configuration issue per owning app; valid mandatory syntax may still publish. Other apps continue. Repaired/deleted file re-evaluates scope and resumes; deletion must be verified, not inferred from read failure. No previous valid disk policy fallback. Invalid workspace settings update remains atomic rejection retaining explicitly accepted snapshot per P06, not automatic file fallback. Don't parse the policy file as executable content; regular strict JSON syntax check remains available on editor text, but config schema error surfaced via config issue, not new rule. No policy contents in telemetry except sanitized identifiers and error location.

`bench_graph.py` exposes captured discovered ownership, file events and guarded disk reads, not diagnostic policy types (P02 dependency direction). `diagnostics/context.py` owns injected `PolicyStore` and capture of immutable policy observation map; lower-layer bench services must not import diagnostics. Host event adapter routes policy file events to store. Reuse existing watcher batches; do not rebuild schema index solely for policy file edit. At discovery/startup load each root once; standalone MCP uses existing refresh-before-call freshness mechanism to check policy paths, and per-request checks relevant owning policy currentness. For untrusted/invalid roots no policy file may extend access. Positive AND negative policy observations matter (creating a previously absent file invalidates affected scope). The store is a composition-root singleton per engine, not global. Required internal interfaces in `context.py` (exact transport calls P20):

```python
class PolicyStore:
    def capture(self) -> CapturedPolicyView: ...
    def install_host_settings(self, settings: DiagnosticSettingsSnapshot) -> PolicyChangeSet: ...
    def refresh_app_policies(self, app_roots: tuple[str, ...]) -> PolicyChangeSet: ...
    def is_source_policy_current(self, captured: EffectiveSourcePolicy) -> bool: ...
```

`CapturedPolicyView` holds accepted host snapshot, immutable tuple of repository observations, monotonically increasing store revision and captured app-root identities. `PolicyChangeSet` reports changed host layers, changed root observations, raw-revision-only changes and affected active ownership scopes; it does not list all source paths or call the scheduler. `refresh_app_policies` takes roots only from trusted discovery/event resolution; reads outside store lock, compare captured update sequence before committing; removal of a discovered root removes its observation, invalidates that ownership scope. Controller resolves source candidates from existing index. Resolve effective policy against one captured view, never current mutable store during execution. `is_source_policy_current` checks effective semantic identity at the same verified source ownership/path; controller separately checks per-target generation and source/site/metadata currentness. `PolicyStore` never publishes, parses source code or invokes validation. P19 defines exact dependency tokens (app root identity + policy slot and semantic state) and conditional writes. P20 defines trust/event/ack wire details, host lifecycle and issue display.

#### 7. Large-repository invalidation and scheduling

Never walk the app tree to discover policy files, expand globs or invalidate cached results. Use existing file index, diagnostic URI sets, dependency reverse index and captured ownership. Precompute scope layer effective rule vectors per (app root identity, site identity, accepted host snapshot, repository semantic state), sharing vectors across sources; match configured paths only for known eligible source or when scheduling/checking existing indexed sources in affected app/site. No per-file JSON parse or independent disk scan. Keep policy snapshots immutable; bound memoization with existing lifecycle and P22 memory budget. Config paths/reasons are not attached to 86 rule declarations. Use one canonical registry and compile suppression globs once per accepted layer. Disabled ordinary app rule branches do not prepare ordinary facts, but mandatory syntax may require parser and existing editor features retain their own analysis.

Update procedure (host change, disk policy event, discovery or site change):

1. Validate/normalize new configuration outside publication critical section; capture update sequence; reject stale load completions using sequence and observation currentness. Install atomically under existing engine/controller synchronization; no await between final currentness and commit. Coalesce bursts using existing watcher/controller scheduling. Snapshot installation records affected scope keys and raw revision.
2. Determine candidate affected ownership scopes by diff: global change all participating scopes; app override/file change that root only; selected-site override current site only; site-app change only that pair. Inactive site updates need no current revalidation; old persistent records remain unusable when their effective policy changes (lazy check P19). Ownership change re-evaluate old/new scopes and source eligibility; true site/registry/index change follows P03 broader semantic invalidation, not optimized away as policy-only.
3. Compare effective rule vector and matched/unknown suppression sets per candidate indexed/published/open/inflight/cached source. If unchanged, leave generation, diagnostics, cache eligibility and analysis tasks intact; only raw revision changes affect config-edit actions. If changed, increment per-target policy generation/currentness, cancel old work, remove incompatible ordinary findings/actions and schedule eligible sources; mandatory findings may be retained only if source/context still current. New disabled scopes clear ordinary findings immediately; run mandatory syntax when no current valid syntax result. No unrelated editor preparation, symbol index or parser cache invalidation. Do not enqueue inactive scope work.
4. Prioritize open documents and explicit validation, then affected indexed files using existing bounded workspace queue/cancellation. Batch large app refresh, don't create one unbounded task per file. P22 establishes numeric concurrency/latency/memory targets using synthetic large bench, P19 defines cache record compatibility and P20 exact controller signatures. Workspace aggregate status must distinguish disabled, partial, stale and not-yet-evaluated; never report a whole workspace clean while revalidation is outstanding.
5. Publication and storage gate checks captured source, metadata/registry/site and current effective source policy + applicable policy observation, not unrelated global host revision. Policy A→B→A across actual semantic transitions still cancels superseded work via per-target generation; unchanged path under another app edit remains publishable. Guard delayed cache writes and action apply similarly; cache identity cannot resurrect old severity/suppression. If a site change also changes schema, P03 full dependency rules apply even when diagnostic policy identical.

Expected complexity: policy discovery O(discovered apps), normalization O(config size), resolution O(86 × applicable layers) amortized per scope plus bounded suppression matching per source; targeted app update O(indexed/published/inflight sources in affected app) worst case, not O(all bench sources). Glob-only changes may compare candidate paths without reparsing source. A global change may necessarily touch all participating sources; no assertion of constant time. P22 must measure operation counts, latency and memory in the compatible test environment; design does not claim measured scale.

#### 8. Scoped configuration actions (P17/P18 obligations)

Quick-action planner consumes current finding + captured effective policy + authorized edit targets, never writes or runs a command. Offer suppress occurrence (P06-B), suppress current file/app, disable rule globally, set rule severity for current app, open app config, reset current app overrides. No mandatory syntax or protected issue suppression. File/app suppression defaults to tracked app-root policy when writable/trusted and user chooses shared team policy; offer workspace app override as local alternative; never silently choose shared file. File suppression uses exact root-relative path, app suppression `**`, required user-provided reason; preview affected scope, existing inherited suppression and whether action will actually suppress/disable. Severity app action edits workspace `apps[app].rules[id].severity` by default, not repository unless explicit team choice. Global disable edits `rules[id].enabled=false`, not master. Reset app override removes only selected workspace app entry (or specific rule override when chosen); repository config remains, preview inherited result; no implicit site-app reset or unsuppress. Site-specific actions can target selected site-app explicitly with same preview. App configuration can be created only at exact authorized root with confirmed absent file; never overwrite invalid policy. Existing config edits preserve unrelated fields and formatting where safe; strict parse and prospective policy validation before apply. Read-only vendor roots, unknown ownership, snippet, stale source/config, untrusted workspace or nonrepresentable path => no app file edit; show explanatory guidance, not fallback edits. Workspace config operations require appropriate writable target, no global user-setting write unless explicitly selected. Compare raw disk/host revision on apply, not only effective semantic hash. P17/P18 finalize edit descriptors, user interaction and concurrency; P19 validates after edit, P20 transport.

#### 9. File ownership / migration amendments

No new production file outside approved P02 reservations required. Reuse `diagnostics/context.py` for store and captured policy acquisition, `policy.py` pure hierarchy, `suppression.py` scoped matching, `models.py` neutral contracts; `bench_graph.py` lower-level root and event support only, `security.py` existing read guard reused (if changes needed, P22/P24 must explicitly scope them). `frappe_lsp/diagnostics.py` per-target scheduling; `diagnostics/cache.py` compatibility; `frappe_lsp/code_actions.py` and `diagnostics/fixes/*` scoped action plans; `typescript/src/diagnostics/settings.ts` five keys/typed payload, `actions.ts` approved client-side action application, `extension.ts` watcher/notification, root `package.json` nested closed schema; `mcp_protocol.py` same host policy provider. Document public config in `requirements/diagnostics/configuration.md` and action guidance in `quick-actions.md`; no internal audits. Repository policy examples belong in tests/docs, not a default policy file added to every app. No change to unrelated source modules, no parallel runtime engine. P24 must include atomic migration with settings consumer and all old suppression logic removed.

#### 10. Additional named acceptance obligations (planned, not executed)

All original P06-T01–T50 remain with revised hierarchical expectations. Add these tests (paths relative to `python/tests/diagnostics/` unless stated):

| ID | Test module/name | Fixture and expected result |
|---|---|---|
| P06-T51 | `test_policy.py::test_scope_precedence_all_layers` | Registry warning, global error, repo map to warning, app info, site warning, site-app error => error; remove site-app => warning. |
| P06-T52 | `test_policy.py::test_map_one_pass_and_explicit_override` | error→warning and warning→info in same layer maps error once; explicit severity overrides map. |
| P06-T53 | `test_policy.py::test_scope_gate_and_master` | App false, site-app true permits ordinary rule; rule true alone cannot defeat scope false; global false defeats all; syntax still error. |
| P06-T54 | `test_policy.py::test_explicit_default_value_not_elided` | Lower layer error, higher explicit registry-default warning retained; removal restores error. |
| P06-T55 | `test_policy.py::test_owner_not_referenced_app` | Custom app references ERPNext DocType; custom policy governs finding; ERPNext disabled metadata remains available. |
| P06-T56 | `test_policy.py::test_inactive_unknown_names_and_site_context` | Valid undiscovered override inert; exact different-case name no match; selected site only. |
| P06-T57 | `test_policy.py::test_closed_nested_schema` | Parameterize extra keys, branch/legacy/mandatory IDs, wildcard names, invalid map, nulls, nested apps and oversized host payload => rejection. |
| P06-T58 | `test_suppression.py::test_scoped_glob_boundaries` | `patches/**/*.py` direct/nested positive, unrelated path and case mismatch negative; `**` whole app; `?` single char. |
| P06-T59 | `test_suppression.py::test_bad_globs_rejected` | Absolute, traversal, `foo**bar`, bracket, negation, backslash, trailing slash, excessive lengths fail closed. |
| P06-T60 | `test_suppression.py::test_scoped_union_and_inline_precedence` | Repo suppression persists under higher enabled:true; matching canonical group fully suppressed; nosemgrep only upstream when no scoped match. |
| P06-T61 | `test_suppression.py::test_json_scoped_suppression_and_mandatory` | Ordinary JSON finding suppressed by matching file pattern; syntax retained; no comment inserted. |
| P06-T62 | `test_policy.py::test_pathless_snippet_scope_uncertainty` | Global/site rules apply, app not inferred; possible scoped suppression unknown, affected finding withheld/partial; verified context matches. |
| P06-T63 | `test_service.py::test_policy_discovery_exact_root_only` | Root file loaded once; nested and similarly named files ignored; multiple source validations no policy reparse. |
| P06-T64 | `test_service.py::test_untrusted_or_escaping_policy_not_read` | Trust absent/escape/symlink leaf => protected policy unavailable; no unauthorized bytes; other authorized app unaffected. |
| P06-T65 | `test_service.py::test_invalid_policy_quarantines_only_owner` | Invalid JSON duplicate key, bad schema or oversize in app A => partial/unavailable ordinary, mandatory syntax works, app B completes. |
| P06-T66 | `test_service.py::test_saved_only_and_repair_delete` | Unsaved policy ignored; valid save changes policy; invalid save quarantines; verified delete removes layer; unreadable not absent. |
| P06-T67 | `test_lsp_diagnostics.py::test_app_policy_update_scoped_invalidation` | A/B with open, disk, inflight records; A changed severity => only A affected, B remains publishable, no index rebuild. |
| P06-T68 | `test_lsp_diagnostics.py::test_path_suppression_update_exact_affected_paths` | A/legacy/a.js vs A/other/b.js; only matching path invalidated when suppression changes. |
| P06-T69 | `test_lsp_diagnostics.py::test_inactive_site_update_no_current_requeue` | Site B settings change while A active; no current queue change; switch B resolves B settings. |
| P06-T70 | `test_cache.py::test_policy_absence_dependency_and_conditional_write` | Cache with absent file; creation changes effective policy; delayed old result rejected, unaffected app eligible. |
| P06-T71 | `test_cache.py::test_reason_order_only_no_semantic_invalidation` | Reason/order-only update leaves diagnostic hash unchanged, raw config revision changes, stale config edit rejected. |
| P06-T72 | `test_lsp_diagnostics.py::test_policy_load_races_and_aba` | Two disk events finish reversed; newest wins; A→B→A invalidates superseded workers even if final hash equals initial. |
| P06-T73 | `test_mcp_validation.py::test_shared_app_site_repo_policy` | Same trusted context and file/snippet path => same effective policy as LSP; standalone loads root policy, caller policy injection rejected. |
| P06-T74 | `test_lsp_actions.py::test_scoped_action_preview_and_revision` | Exact file pattern, user reason, chosen team/workspace target; invalid/read-only/stale/mandatory/snippet no edit. |
| P06-T75 | `test_lsp_actions.py::test_reset_app_override_preserves_repository_layer` | Remove chosen local override only; preview inherited team severity/suppression. |
| P06-T76 | `typescript/test/diagnostics.test.ts::readsHierarchicalSettingsAndRoutesPolicyWatch` | All five keys, nested deletion, saved policy event from discovered root, no unrelated restart. |
| P06-T77 | `test_service.py::test_large_bench_policy_operation_counts` | Synthetic 100 apps × 1,000 indexed files, one app policy change; discovery ≤ one policy read/app initially, changed root only on event, candidates ≤ 1,000 for affected app, zero unrelated parse/index rebuild; bounded queue; P22 measures runtime. |
| P06-T78 | `test_policy.py::test_global_disable_skips_ordinary_policy_and_facts` | Master false, app policy invalid; ordinary disabled by hard gate, mandatory syntax selected, known config issue still surfaced; no ordinary fact preparation. |
| P06-T79 | `test_service.py::test_ownership_ambiguity_and_relocation` | Duplicate app roots/unknown membership => explicit unavailable ordinary; move from A to B switches policy; no guessed names/path access. |
| P06-T80 | `test_lsp_diagnostics.py::test_app_disabled_does_not_disable_editor_services` | Frappe/ERPNext ordinary findings cleared, schema completion/navigation and mandatory syntax remain; re-enable schedules only affected scope. |

P21 integrates these tests and existing suppression fixtures. P22 verifies scale operation counts plus real resource/latency/native packaging targets; numbers above are synthetic acceptance workload, not measured performance. P19 specifies persistent key encoding, revision and conditional storage details. P20 specifies host trust/ack and watcher transport. P17/P18 specify executable configuration actions; do not implement here. Stop for approval of revised P06 as a unit.


### Additional implementation and test paths

| Path | Narrow responsibility |
|---|---|
| `python/tests/diagnostics/test_service.py` | Original named infrastructure assertion test_capture_pins_registry_and_site; exact source oracle, test-only.; Original named infrastructure assertion test_index_digest_mismatch_is_stale; exact source oracle, test-only.; Original named infrastructure assertion test_document_snapshot_must_match_registered_buffer; exact source oracle, test-only.; Original named infrastructure assertion test_snippet_without_bench_can_run_structural_rules; exact source oracle, test-only.; Original named infrastructure assertion test_missing_site_metadata_not_proof_of_installation; exact source oracle, test-only.; Original named infrastructure assertion test_parallel_views_do_not_leak_dependencies; exact source oracle, test-only.; Original named infrastructure assertion test_file_and_document_use_same_pipeline; exact source oracle, test-only.; Original named infrastructure assertion test_snippet_requires_explicit_supported_language; exact source oracle, test-only.; Original named infrastructure assertion test_denied_path_never_reaches_parser; exact source oracle, test-only.; Original named infrastructure assertion test_shared_fact_provider_runs_once; exact source oracle, test-only.; Original named infrastructure assertion test_unknown_metadata_is_not_missing; exact source oracle, test-only.; Original named infrastructure assertion test_status_distinguishes_errors_from_failure; exact source oracle, test-only.; Original named infrastructure assertion test_context_releases_dependency_scope_after_exception; exact source oracle, test-only.; Original named infrastructure assertion test_authorization_denial_ignores_disabled_settings; exact source oracle, test-only.; Original named infrastructure assertion test_read_failure_not_clean; exact source oracle, test-only.; Original named infrastructure assertion test_syntax_mandatory_recovered_coverage; exact source oracle, test-only.; Original named infrastructure assertion test_unsupported_grammar_is_incomplete_not_syntax_error; exact source oracle, test-only.; Original named infrastructure assertion test_stale_after_policy_discards_results; exact source oracle, test-only.; Original named infrastructure assertion test_concurrent_requests_do_not_share_mutable_context; exact source oracle, test-only.; Original named infrastructure assertion test_complete_status_does_not_mean_no_findings; exact source oracle, test-only.; Original named infrastructure assertion test_fact_dag_rejects_cycles; exact source oracle, test-only.; Original named infrastructure assertion test_provider_memoizes_partial_and_failure; exact source oracle, test-only.; Original named infrastructure assertion test_independent_provider_survives_failure; exact source oracle, test-only.; Original named infrastructure assertion test_fact_lookup_cancellation_releases_context; exact source oracle, test-only.; Original named infrastructure assertion test_snippet_path_role_is_not_inferred; exact source oracle, test-only.; Original named infrastructure assertion test_same_capture_reuses_prepared_source; exact source oracle, test-only. |
| `python/tests/diagnostics/test_runner.py` | Original named infrastructure assertion test_failed_fact_skips_only_dependent_rules; exact source oracle, test-only.; Original named infrastructure assertion test_independent_rule_survives_rule_exception; exact source oracle, test-only.; Original named infrastructure assertion test_cancellation_stops_additional_rules; exact source oracle, test-only.; Original named infrastructure assertion test_selection_complete_and_exact; exact source oracle, test-only.; Original named infrastructure assertion test_disabled_branch_no_provider_work; exact source oracle, test-only.; Original named infrastructure assertion test_shared_fact_prepared_once; exact source oracle, test-only.; Original named infrastructure assertion test_rule_invoked_once_for_multiple_branches; exact source oracle, test-only.; Original named infrastructure assertion test_ineligible_embedded_units; exact source oracle, test-only.; Original named infrastructure assertion test_unknown_path_applicability; exact source oracle, test-only.; Original named infrastructure assertion test_complete_empty_provider; exact source oracle, test-only.; Original named infrastructure assertion test_unavailable_provider_no_fallback; exact source oracle, test-only.; Original named infrastructure assertion test_partial_provider_preserves_proven_match; exact source oracle, test-only.; Original named infrastructure assertion test_partial_provider_does_not_claim_clean; exact source oracle, test-only.; Original named infrastructure assertion test_unknown_metadata_is_not_missing; exact source oracle, test-only.; Original named infrastructure assertion test_rule_failure_discards_only_its_invocation; exact source oracle, test-only.; Original named infrastructure assertion test_invalid_branch_output_isolated; exact source oracle, test-only.; Original named infrastructure assertion test_wrong_branch_ownership_rejected; exact source oracle, test-only.; Original named infrastructure assertion test_exact_unicode_subject_spans; exact source oracle, test-only.; Original named infrastructure assertion test_cancellation_during_provider_and_detector; exact source oracle, test-only.; Original named infrastructure assertion test_dependency_observations_survive_unknown_and_failure; exact source oracle, test-only.; Original named infrastructure assertion test_deterministic_raw_order; exact source oracle, test-only. |
| `python/tests/diagnostics/test_registry.py` | Original named infrastructure assertion test_duplicate_rule_id_rejected; exact source oracle, test-only.; Original named infrastructure assertion test_duplicate_branch_rejected; exact source oracle, test-only.; Original named infrastructure assertion test_invalid_id_and_unknown_lookup; exact source oracle, test-only.; Original named infrastructure assertion test_capability_domain_and_cycle_rejected; exact source oracle, test-only.; Original named infrastructure assertion test_evidence_schema_and_mandatory_validation; exact source oracle, test-only.; Original named infrastructure assertion test_upstream_selectors_are_not_lookup_aliases; exact source oracle, test-only.; Original named infrastructure assertion test_registry_order_independent_of_input_order; exact source oracle, test-only. |
| `python/tests/diagnostics/test_policy.py` | Original named infrastructure assertion test_upstream_suppression_does_not_erase_native_branch; exact source oracle, test-only.; Original named infrastructure assertion test_distinct_concerns_at_same_span_preserved; exact source oracle, test-only. |

### Permitted file changes

| Path | Disposition | Owner | Permitted responsibility | Admission |
| --- | --- | --- | --- | --- |
| python/frappe_engine/diagnostics/context.py | CREATE | C08 | Request-scoped prepared source, snapshot, settings and dependency access. | Use for this task only |
| python/frappe_engine/diagnostics/policy.py | CREATE | C09 | Severity, enablement, rule overlap and filtering decisions. | Use for this task only |
| python/frappe_engine/diagnostics/registry.py | CREATE | C09 | Canonical rule metadata and registration; distinct from existing API registry. | Use for this task only |
| python/frappe_engine/diagnostics/rules/__init__.py | CREATE | C09 | Rule package marker; registration explicit in registry. | Use for this task only |
| python/frappe_engine/diagnostics/rules/system.py | CREATE | C09 | Syntax, access/read errors and core modification policy. | Use for this task only |
| python/frappe_engine/diagnostics/runner.py | CREATE | C09 | Applicable rule selection and execution over shared facts. | Use for this task only |
| python/frappe_engine/diagnostics/service.py | CREATE | C08 | Replace corresponding old path; no compatibility alias. | Use for this task only |
| python/frappe_engine/diagnostics/suppression.py | CREATE | C09 | Language-aware comment recognition and upstream suppression selectors. | Use for this task only |
| python/tests/diagnostics/__init__.py | CREATE | VERIFY | Test package marker. | Use for this task only |
| python/tests/diagnostics/rules/__init__.py | CREATE | VERIFY | Test package marker. | Use for this task only |
| python/tests/diagnostics/rules/test_system.py | CREATE | VERIFY | Rule-specific unit and boundary tests for matching production rule module. | Use for this task only |
| python/tests/diagnostics/test_policy.py | CREATE | VERIFY | Focused diagnostics test suite; exact cases in subsequent specifications. | Use for this task only |
| python/tests/diagnostics/test_registry.py | CREATE | VERIFY | Focused diagnostics test suite; exact cases in subsequent specifications. | Use for this task only |
| python/tests/diagnostics/test_runner.py | CREATE | VERIFY | Focused diagnostics test suite; exact cases in subsequent specifications. | Use for this task only |
| python/tests/diagnostics/test_service.py | CREATE | VERIFY | Focused diagnostics test suite; exact cases in subsequent specifications. | Use for this task only |
| python/tests/diagnostics/test_suppression.py | CREATE | VERIFY | Focused diagnostics test suite; exact cases in subsequent specifications. | Use for this task only |
| python/tests/test_schema_and_validator.py | MODIFY | VERIFY | Migrate diagnostic imports/assertions or add regression checks; retain unrelated tests. See P02-B. | Use for this task only |


### Acceptance tests

Execute tests assigned to `WP-03` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->


<!-- task WP-04-A -->

## 05 — WP-04-A: Persistence and targeted prospective validation — storage foundation

Prerequisite: WP-03. Components: C05 C08 C11 C14.  Resource budgets: B02 B03 B23 B25 B28 B30.

### Qualification requirements

**Schema and atomic migration decision (RA-19).** C05 owns the single store. Before any mutation, capture the authorized canonical extension-owned cache identity and actual schema/build/ownership, and the WP-00 release-history receipt. (1) Identified v6/older *approved obsolete cache* plus positive unreleased-incompatible-v7 evidence: choose normalized v7, use one guarded DDL transaction, exact source-derived rebuild, no legacy reads. (2) Exact current normalized v7 schema + matching qualified identities: reuse after schema/integrity/capability/currentness checks; no rebuild solely because diagnostics codec changes. (3) Incompatible released v7: block until owner approves an exact next-version amendment. (4) Unknown history, future/unrecognized schema, path/owner mismatch, denied or unsafe storage, or another active/unqualified writer: block or existing qualified unavailable behavior; no destructive mismatch shortcut, silent next-version choice, legacy/dual store, or user-file/site DB deletion. A disposed temporary fixture is not proof of release history. Check actual SQLite FK enforcement, read/write transaction behavior, WAL checkpoint and concurrent process behavior on the pinned host; use SIDX admission, leases, pressure limits and G03/B23. Never unlink a live WAL/SHM or force-close another process to make migration pass. Inject existing crash/failure cases in disposable store; failed DDL must roll back and no mixed format may be published; partial authorized rebuild stays explicitly incomplete and is reconciled by exact source census. Reuse currentness/epoch and diagnostic record format 1; no independent persistent duplicate index. SIDX-T01/T02 and existing P19/CRC/P22-T19 bindings retain their exact fixtures; P22-T19's v6→v7 oracle is the qualified unreleased-v7 positive branch, not a universal version choice. Unknown/incompatible branch must reject without writing. Conditional CRC consumer equivalence remains mandatory before removal; never claim memory or native support from static design.


### Required tests

Run the exact assigned nodes in the local [test bindings](../tracking/readiness-test-bindings.csv). For shared files, select the named nodes for this task; run the full suite after its dependencies exist.

| Test module | Assigned bindings |
|---|---:|
| `python/tests/diagnostics/test_cache.py` | 10 |
| `python/tests/diagnostics/test_service.py` | 2 |
| `python/tests/diagnostics/test_sqlite_index.py` | 27 |
| `python/tests/test_bench_engine.py` | 2 |
| `typescript/test/sqliteIndexProjection.test.ts` | 3 |


### RA-01–03 / RA-15 — SQLite-first index: authoritative amended storage contract

**Amendment SIDX-01.** The owner explicitly requires elimination of complete resident workspace indexes. This section replaces only the resident-index, COW, full materialization and associated storage/currentness mechanics in RF-VT r0.1.21. The existing 94 checkpoints, C01–C29 ownership and feature IDs, diagnostic/quick-action predicates, source spans, CRC projection field dispositions, P19 neutral diagnostic codec, VCP, UI, effect authorization and original acceptance intent remain binding. `tracking/sqlite-index-consumers.csv` is the source-specific migration register, `tracking/sqlite-index-scope.csv` is the narrow path/scope amendment, and `tracking/sqlite-index-tests.csv` binds the added tests to existing checkpoints. These are part of this standalone plan, not external planning dependencies. Each new numeric storage tuning choice below is an implementation target of this amendment, subject to measured qualification; do not relax inherited limits to pass.

#### A. Residency invariant and ownership

C05 FrappeEngine/CacheStore owns the **only authoritative static index**, one authorized cache per canonical Bench/workspace identity. C04 owns guarded source identities and observation keys. C06 produces pure per-source facts. C07 reads C05 ports and computes request-local semantics. C08/C11 own neutral validation and scheduling, C12/C14/C26/C27 adapt existing semantic services, C20 renders bounded pages. No rule imports sqlite3, no per-feature DB, no side index in TS, no live-site record storage. Only C05 writes static tables. C11 admits accepted disk diagnostic slots through C05; C14/C27 do not acquire write authority. Existing guarded effect/transport boundaries remain distinct.

Remove `BenchSnapshot` full catalogues, `SnapshotMap`, `TextIndex`, `NameIndex`, `file_index`, `file_payloads`, `python_tree`, `python_modules`, `symbols`, `endpoints`, `endpoints_by_file`, `_file_stats`, `_indexed_descendants`, full `EditorSchemas`, `HookTraceIndex` maps, `SchemaMerger` full customization/merged-hook caches, `FrappeParser.FrappeApps/FrappeDocTypes/FrappeDocTypeNames`, MCP per-file analysis dictionaries, LSP `_DISK_DIAGNOSTICS` and closed-file `_DIAGNOSTIC_DEPENDENTS`, host `_cachedApps` and webview full tree state. Remove equivalent renamed full-workspace structures, including transient `disk_entries`, `cached_rows`, `payload_by_path`, `missing`, `deleted_paths`, all-source sort/set/list, full merged-hook resources assembled before truncation, process-pool submissions for all files and full serialized DTOs. Retain only bounded request records, active editor buffers, active native Testing items as a required UI projection (lazy discovery/expansion; not a second file inventory), exact active work/lease state, small context/discovery control metadata, version registry independent of workspace cardinality, and bounded caches. App/site/root lists may be fetched in pages; do not embed nested source inventory in a capture. Existing owner-provided live buffers are not arbitrarily closed or dropped. Do not silently cap authoritative source coverage or native references. User-visible result materialization is a distinct unavoidable cost for a native protocol requiring a complete result; it is request-local, not a reusable index, and separately measured. If a protocol cannot deliver required semantics under the approved budgets, block that cell and resolve explicitly rather than truncating invisibly.

**No fallback to resident lookup, no compatibility map or mapping-like lazy facade** (`dict(capture.files)` is not an API). Remove old getters and their consumers in the same cutover, not an adapter that hides N+1 queries. Retain per-record domain models where useful but remove recursive graph ownership. No automatic migration of old cache rows; authorized source is the source of truth. Rebuilding is not deleting any user file or site. A projection containing required CRC fields may be kept on disk or reconstructed from guarded source only with the original conditional equivalence proof. Do not use the new residency requirement to drop necessary facts.

```mermaid
flowchart TD
    FS[Authorized source and watcher receipts] --> P[C04 exact bytes and C06 prepared facts]
    P --> W[C05 bounded writer transaction]
    W --> DB[(Single SQLite static index)]
    B[Active buffers] --> O[Immutable per-source overlay facts]
    DB --> R[C05 captured read transaction]
    O --> R
    R --> Q[C07 typed semantic lookup]
    Q --> V[C08 validation and actions]
    Q --> E[LSP and MCP]
    Q --> U[Bounded host and UI pages]
    V --> A[C11 guarded disk slot admission]
    A --> W
```

#### B. Logical schema and exact constraints

Reuse existing `CacheStore` database identity and `files`/`meta` ownership. If schema v7 has never been released, the **one** new normalized layout is v7. If an incompatible v7 was already released, stop for exact next-version authorization as originally required; never choose silently, add ALTER compatibility or read old formats. Meta retains P19 diagnostic format 1 and exact aggregate/write sequence keys. Use ordinary sqlite3, parameterized SQL and qualified SQLite features, no added DB dependency, extension loading or FTS assumption. The following relational contract is normative (physical identifier formatting can vary only if all keys and tests are equivalent); keep `files.file_path` canonical unique PK as inherited; internal compact integer IDs for dependent tables optional but not a second identity. BINARY key ordering, host-native canonical paths and explicit Python casefolded search columns; SQLite NOCASE is not Unicode casefold. No identity chosen by basename. Each child row has `file_path` FK ON DELETE CASCADE unless specified; each occurrence has stable per-file ordinal and exact typed source locator. Enable foreign_keys on every connection. Use deterministic ordinal from source/approved ordering, never ROWID as semantic precedence. Use NOT NULL for required typed fields, CHECKs for enum/boolean/count/range, versioned closed value codecs, exact unique constraints; malformed row unavailable, not absence. Preserve duplicate candidates where ambiguity matters. Never `INSERT OR REPLACE` a parent row (would cascade-delete children/slots unexpectedly); explicit UPSERT plus guarded child replacement in one transaction.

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

`payload_json` contains only necessary non-indexed per-source fields after normalization and CRC conditional parity; keyed query fields live in typed rows. If a field requires preservation until proof, keep it in the single appropriate disk representation, not a full resident mirror. Internal persistent derived search/edge rows are query accelerators, not another owner: rebuild atomically with source contributions. Explicit FK or owner-transaction validation for polymorphic search/refs (reject orphan keys); no serialized Python objects. Row codec rejects unknown schema/build, protects exact positions, source digest, null vs absent. Use `EXPLAIN QUERY PLAN` on pinned representative schema; prove indexed exact/prefix/reverse queries and bounded row visits, no workspace full scan for narrow queries. Rebuild/scope scans and genuinely global searches are allowed to traverse DB in bounded partitions, not in-memory materialize. Count database bytes including postings, stage, WAL/SHM and temp spool against B23. Use SQLite temp_store=FILE for large authorized disk-only sort/census; temp data under protected cache location/qualified runtime, no live candidate bytes in disk spool. If secure temp placement cannot be established, use indexed keyset algorithms or block the affected operation, not leak data. No raw secrets, live site data or candidate source in persistent tables/temp files.

#### C. Query ports and ordering

Use explicit lease-owned typed methods; names below define intended internal port (not new public tools). `lookup_file(path)`, `lookup_module(dotted,scope)`, `lookup_symbol(dotted,kind,scope)`, `lookup_doctype(name,scope)`, `lookup_report`, `lookup_asset`, `source_facts(path,projection)`, `hooks_for(key,scope)`, `customizations_for(target,scope)`, `incoming/outgoing_edges(key,scope)`, `observed_dependents(keys,scope)`, `iter_files(filters,cursor,limit)`, `list_children(parent,filters,cursor,limit)`, `search(kind,query,role,filters,cursor,limit)`, `count(kind,filters)`. Return typed present/absent/unknown + coverage/provenance and observation material; no dict of all records. Parameterized predicates use scoped DB joins; SQL never infers permission, callback behavior or VCP predicate. C07 remains semantic resolver; indexes accelerate eligible candidates. Index `root_id,relative_key`: range `[directory_prefix_with_separator, next_lexicographic_prefix)` on binary encoded path, plus equality for exact file; derive prefix by canonical segment boundary, not `LIKE 'dir%'`, reject `a/b` matching `a/b2`; root deletion scoped by exact root identity. Where host path identity cannot be losslessly encoded, use indexed directory adjacency traversal with disk frontier, never guess. `ORDER BY` existing app ranks, source/semantic order, exact case/rank keys and stable unique tie-breaker; keyset cursor includes all sort fields, no growing OFFSET walk. Counts use SQL aggregate; no `len(list(...))`. Existing internal max_count and native completion caps unchanged (ordinary DocType 10/Single 20, field 30, dotted 40 per owning contract). For existing `TextIndex` contains search: normalize in Python casefold, choose a 1–3-codepoint gram (use indexed count/selectivity if needed), fetch candidate IDs using indexed postings, verify substring in canonical normalized strings and rank prefix first only for the original route. For name search preserve original `NameIndex` candidate order and tie-break; inspect `index.py` exact comparator, differential test ordering including Unicode folds and class method drilldown. Escape `%`/`_` as literal or avoid LIKE; never treat input as SQL pattern/code. Empty query uses ordered item index. Candidate SQL filters must be sound supersets; no missing edge due to partial projection. Large result iterates at most 64 source owners per internal partition, page encoded limits at public B06; old LSP/MCP response shapes/caps unchanged except internal `frappe/get_data` cutover below. For MCP capped resources build exact bounded output incrementally rather than build all JSON then truncate; preserve established truncation shape/hint/count using streaming byte count and whole records, do not return a partial result as complete. Qualify old oversize cases and result ordering; when exact existing contract cannot fit without excess retention, record an explicit unresolved parity gate rather than silently changing it.

#### D. Coherent capture, concurrency and resource lifecycle

`IndexIdentity` is immutable value: host, authorized root/Bench key, engine epoch, store epoch, committed index_seq, coverage generation, selected scope/membership/order provenance, registry/parser/build/config/policy fingerprints and current authorization generation. `IndexCapture` is a non-serializable read lease with connection, identity and active overlay generation/read set; no embedded file catalogue. Create in worker/owning thread, not event-loop then transfer a sqlite3 connection. Use one existing C05 writer connection, one read connection per admitted capture; nested reads reuse capture, never acquire extra lease or DB while holding lock. Open read-only URI for normal readers where qualified; use query_only as defense, never enable write in reader. Read `meta` in explicit `BEGIN` immediately (deferred BEGIN alone does not fix snapshot). Establish generation under engine publication barrier and verify expected store token; acquire current overlay references and scope with same capture, then release engine lock before queries/parse/I/O. If a writer committed between capture identity and read pin, roll back and retry bounded or stale. `ContextVar` may convey active lease internally to preexisting owning services until all consumers pass capture explicitly, not a global pointer or legacy `get_snapshot`; reset in finally. Never await or invoke host callbacks under engine/store lock. Engine-before-store lock order preserved; writer must not wait for readers while holding engine lock. Avoid nested write transaction or read-to-write upgrade. No read transaction shared across threads/tasks. No idle lease in continuation, DTO, action token or service cache. Close statement/cursor and rollback read txn/connection on actual worker exit; cancellation requested does not release accounting early. Source reads require captured **and current** allowed roots/trust and exact source digest/identity; concurrent unauthorized source or mismatched digest yields stale/unknown, never missing. Currentness checks unpinned live token, overlay generation, policy/registry and exact dependency observations; retain existing P19 proof of unaffected local result only if complete relevant deltas known. External/cross-process change without certified delta => discard/retry, not stamp old result with new seq. Site switch changes scope generation without rebuilding index or redirecting a captured effect. Publication/result and slot commit recheck exact current identity. Diagnostic write uses original stable neutral codec and expected token, content/row identity plus proof revalidation, transaction-owned aggregate/eviction; no diagnostics persistence for volatile or partial state.

Reader policy: inherit B03/B05 (max four CPU workers, max eight ordinary query leases total per engine, four per external principal), B02 interactive reserve, B04 pending limits, B26 cooperative cancellation target <=100 ms and native parse limit 2 s. No extra pool. Default tuning proposed by SIDX: negative `PRAGMA cache_size=-8192` KiB **per connection**, disable mmap (`mmap_size=0`), keep per-reader SQL cursors and fetch partitions of at most 64 source owners. Page cache is not strict total process cap; measure actual resident/native/allocator overhead. No extra cross-request semantic value cache initially; reuse existing bounded 64 Python/1M chars and eight JS prepared caches with exact text+configuration key; per-lease memo evict at batch boundaries, no global full-schema cache. Source-dependent record counts are not allowed to grow in reusable memory. Active buffers/active proof working set measured separately. No new aggregate live-buffer cap. For long native complete result, use coherent read during bounded cooperative processing; enforce WAL pressure guard rather than universal result timeout. Long-running workspace validation uses generation-tagged keyset **enumeration pages** that release transaction between pages; each source has its own captured validation proof. If enumeration generation changes, resume only on proven unaffected range/delta, otherwise restart census and deduplicate via disk work identity. Never combine pages from different revisions into a claimed coherent read result. Ordinary continuation closes lease after response and stores bounded scope/generation + keyset token, rejects stale/expired token rather than pin WAL. For parse requiring I/O, extract only selected exact rows then close or keep lease as necessary: if closed, require new capture token equality and observations before proceeding; do not mix snapshots. Prospective atomic proof may hold a lease within existing limits, never write in it.

WAL: retain NORMAL/WAL and existing bounded busy timeout where qualified; use transaction-owned generation compare under `BEGIN IMMEDIATE`, no busy spin, report typed unavailable/skip persistence as existing contract. Passive checkpoint after bounded writes/at idle (record busy/log/checkpointed), truncate only explicit qualified idle maintenance when all relevant readers exited. Count unique DB+WAL+SHM+stage bytes against B23 (2 GiB settled/3 GiB peak per cache on reference corpus, 512 MiB diagnostic slots; two distinct caches 4/6 GiB). Proposed guard: sample physical size before every write batch and after commit; soft pressure at 80% peak, stop admission of new long static reads and request cancellation of superseded/nonessential reads; at peak or insufficient free disk refuse additional nonessential persistence, cancel pressure-causing captures cooperatively and pause writer before next batch. A single transaction may exceed estimate; reserve conservative measured worst-case batch growth plus checkpoint headroom before admitting, qualify maximum batch/WAL growth; do not claim hard byte cap from `journal_size_limit` or checkpoint pragma. Retain work and currentness in bounded dirty partition state, report partial/unavailable until reconcile resumes. Never delete active DB/foreign cache, force-release reader or silently keep serving stale data. If disk projection alone cannot fit inherited corpus limit or external reader blocks WAL, stop qualification and seek explicit scope/resource amendment. Cross-process same-cache reads/writes only after original P19/CRC actual lock/identity/membership proof; otherwise refuse concurrent writable mode (explicit typed unavailable, no parallel fallback index/database). Use exclusive qualified migration/maintenance ownership; do not infer cross-process lock from Python RLock. Owner-approved reindex cannot remove data of another process. On shutdown revoke epoch, cancel queues, retain actual worker leases through exit, close connections after exit, no late publication, preserve B30.

```mermaid
sequenceDiagram
    participant R as Read worker
    participant E as C05 capture barrier
    participant D as SQLite WAL
    participant W as Writer
    R->>E: authorize and admit lease
    R->>D: BEGIN; read exact meta token
    E-->>R: matching overlay/scope generation
    R->>D: indexed reads at seq n
    W->>D: BEGIN IMMEDIATE; compare; commit n+1
    R->>D: same snapshot n, not n+1
    R->>D: close cursor; rollback read
    R->>E: check current authorization and proofs
    alt changed relevant proof or unknown delta
      E-->>R: stale; discard or bounded recapture
    else verified current
      E-->>R: publish exact authorized result
    end
```

#### E. Unsaved/candidate overlays and incremental reconciliation

Active document registry remains source text owner. Immutable per-source overlay contribution includes path/virtual ID, instance/version/generation, base exact revision or proven absence, source digest, typed fact rows, tombstone/masking state and coverage. Retain only active buffers and active captured references. A buffer replaces all disk contributions for that file (including symbols removed by edit) at a captured generation, not just additions; overlay-only new module adds synthetic ancestors logically for relevant query. Merge disk cursor and relevant overlay candidates in deterministic order, filter by path tombstones and exact key. For indexed search page, iterate disk candidates past masked rows until enough valid results or actual exhaustion; avoid `LIMIT N` before masking. Overlay index limited to active sources, no global shadow copy. Effective schema/hooks computed from relevant disk rows + overlay rows in captured app order; wildcard/unknown broad effects flag partition, not clone graph. Overlay dependencies volatile including negative absence introduced by masking; no persistent slot or facts/bytes for unsaved state, no SQLite TEMP table for live text. Capturing immutable active revisions may pin them until actual worker exit; do not copy all source text per capture. Save: reconcile exact disk bytes/identity, commit disk rows, remove overlay only if current document instance/version/content is same accepted saved revision, otherwise retain newer overlay. Close removes overlay and re-evaluates relevant observations; new/deleted/rename and same-stat case covered. Candidate fixes: private overlay on exact base capture, no global buffer install, no candidate writes or disk temp, existing 8 target/256 replacement/2 MiB and affected closure 64 sources/8 MiB limits. Replay changed positive and negative keys plus complete sound candidate universe; missing observer is not absence proof. Reject incomplete/over-limit/no currentness rather than approve subset. No new provider behavior.

Startup/reindex: stream `scandir` with bounded frontier in DB (not `os.walk` wide list of all file entries), exact classification and allowed-root checks; per-directory errors mark coverage unknown, no delete based on unreadable subtree. Stage scan token and rows in bounded batches; track seen token in staging/committed rows; compare via SQL anti-join at completion for exact enumerated scope. Stage only disk-derived compact contributions and exact revision proofs. Digest even stat-equal on warm required scan, parse only changed digest/config/kind/owner or incomplete. B02 max workers, bounded in-flight <=64 source batch, release decoded bytes/AST after write. Stage all projected rows for a file, compare expected committed token and source currentness at write. Replace children + observer/slot invalidation + changed-key/dirty partition event + new meta seq in transaction. For initial incompatible format create schema in one guarded exclusive DDL transaction; do not serve old/new mixed, mark readiness partial until actual partitions committed. Compatible incremental scan may publish coherent batch generations with explicit readiness; missing deletes only after complete authorized census. If cancel/crash, prior committed batches coherent, unfinished scope partial, discard abandoned scan_stage; retry exact census. No all-key comparison, no global snapshot rebuild. Directory delete/rename: authorize canonical old/new identities, enumerate old subtree via indexed range in bounded batches, apply tombstone/deletion only with positive deletion observation or complete census, stage new subtree, preserve root/app role and order. Rename treated delete+create with nonrepeating generation even if bytes equal; never reuse stale action target. For true multi-file atomic semantic changes requiring one transaction, use DB stage and SQL set-oriented commit; qualify disk headroom and cancellation; do not split an atomic proof into independently visible false-complete pieces.

Incremental delta: C05 collect old/new per-file typed keys **before** deleting rows, including exact and negative universe keys (symbol/module/doctype/report/hook/asset/patch/relationship/owner/completeness); compare ordered projection and signature. Persist deduplicated `dirty_keys`/`dirty_partitions` for current revision, not unbounded Python sets. Cursor bounded fanout and inverse indexes find current observers; exact unchanged proof stays valid, changed/wildcard/unknown triggers appropriate partition enumeration. Do not retain historical generations forever; retire journal after active readers/proofs no longer require it, or mark inability to prove nonintersection and force recapture. Observations for valid disk slots normalized in same write transaction, deletion/eviction/clear removes only corresponding rows. Closed-file publication state cannot be a second complete finding cache: use durable accepted slot+observer when eligible; for nonpersistable current publication retain only actual outstanding protocol ownership metadata and compact dirty scope, with bounded cursor revalidation/clear on scope change; do not retain finding lists or per-file dependency graphs for all closed files. LSP diagnostics remain visible through VS Code native Problems; qualification must preserve existing complete publication/clearing behavior and exact P20 current publication/finding identity checks. Eviction of a disk slot is not itself authorization to change an outstanding publication identity, treat old action data as current, or drop findings. Resolve from the eligible current slot or guarded revalidation of the exact identity; if proof is unavailable, use only the existing P20 stale/disabled and publication replacement/clearing behavior, not an invented ID or a silent partial result. Where exact closed-publication parity cannot be established without forbidden retention, block the atomic cutover qualification and require an explicit owner decision; no new persistence of volatile/partial findings is authorized. If protocol requires unbounded per-URI host state, distinguish native owned presentation from extension duplicate, explicitly qualify actual memory and lifecycle. Disk-disabled/unavailable mode: report capability, still support independently proven source-local rules using authorized active facts, no synthetic complete workspace, no resident fallback. New file can satisfy previously absent key, reverse edge to absent lookup must survive. Recompute effective schema dependent on child/customization/controller/wildcard with exact order and relevant coverage, not only changed filename. Patch invalidation tracks execution_key/module_identity separately. Hook wrapper definition change queries callers by callee and updates affected direct/indirect projections; no whole-workspace trace recomputation on narrow event. Full affected scope if genuinely necessary handled streaming, with truthful partial state.

#### F. Atomic migration and internal host transport

WP-01 defines identities/ports and no new resident data. WP-02 implements pure per-source facts and contract-specific SQL query design/tests (may prepare isolated fixtures; no production dual index). WP-03 engine/policy remains neutral to storage; existing live transport before cutover unchanged. WP-04-A is the one atomic schema **and all existing consumer** cutover; admit exact scope register under separate source-task authorization. Remove old production index fields, construction and consumers in same accepted candidate. Before commit, static census has no old full index API usage (historical test names/comments excluded), Python and TS build/typecheck, all applicable existing regressions + SIDX tests pass in local development environment; no release/cutover claim for partial path set. WP-04-B adds prospective and scheduled invalidation proof over completed DB ports; WP-06 final diagnostic transport cutover remains in place, no early providers/rule implementation. Existing host integration needed for old features at WP-04-A is a narrow exception to later UI scope, not permission to implement later features early.

`frappe/get_data` currently returns every app/module/DocType/field/hook. Replace internal app wire and cached nested models atomically at WP-04-A: use existing route name with closed request `{dataType: 'app-summary'|'children'|'search', parent?: typed stable source node key, filter?: closed typed filter {appId?, kind?, sourcePath?, name?, query?}, cursor?: opaque current token}` and response `{generation, items, nextCursor, coverage, counts?}`; exact shape is amendment design, not a new public MCP/LSP standard. No legacy `dataType:'app'` bulk response after cutover. App summaries include only current app id/name/version/path/kind and aggregate counts; child records include existing navigable fields and provenance only for requested app/module/DocType/hook; child fields query on expand. Search operates server-side across full authorized scope and returns matching paths/ancestors bounded (no search of only loaded nodes falsely complete). Use B06 (200 items/1 MiB, 32 continuations per host session, idle 60s), B09 retained DTO caps, generation checks on each page; reuse actual `TreeViewHelper`/Apps webview lifecycle, existing display labels, copy/open/nav behavior and theme. Counts are SQL aggregates; app picker and existing commands need summaries not nested modules. Test discovery enumerates app roots and authorized test file pages; keep native Testing semantics, avoid second resident file tree. Existing FrappeApp DTO classes must become summaries/individual nodes or be removed where unused; no hidden nested collections. Exact directory/DocType picker lookup uses a qualified canonical sourcePath filter under captured app/root authorization and indexed source/directory ownership, never a basename match; show ambiguity or unknown as existing behavior requires. Interactive choices use bounded server-side search with generation checks, not a hidden concatenation of pages. Adjust extension.ts two actual getDataFromServer callers, scaffold_commands.ts three picker consumers, log_streamer.ts app selection and testing controller; preserve their commands, effects and authorization. Use same internal route/client release pairing; no new public command or legacy fallback. Later I-F015 native lazy Explorer and I-F063 Inspector wireframes remain unchanged and consume same bounded ports; do not add them here. Existing LSP definitions, hovers, completions, hooks summary/graph/status and MCP tools/resources retain their qualified semantic results and caps. Do not add new feature or UI design. C01/C20 captured identity and stale response guard on host; no URI alone authorizes file navigation.

#### G. Acceptance and proof

All original test IDs retained; obsolete assertions specifically about full resident representation (COW object identity, `get_python_tree` shape or nested all-app DTO) are superseded **only** by equivalent semantic query/order/currentness assertions plus absence of resident index. Preserve public semantic output and no-reparse/no-op assertions. `tracking/sqlite-index-tests.csv` defines additional exact fixtures, outcomes and owning test nodes; all pending until actual test and installed-host execution. No testing via production-generated expected output; use independent fixture/original qualified reference outputs, explicit ordering, source span and coverage oracles; old implementation comparison is test-only, never shipping fallback. P22 and CRC 24 consumer equivalence cases and all 849/1051/1168 routed acceptance contracts retained. Record exact candidate tree, SQLite version, schema/DB sizes, SQL query plan/rows visited, raw parse and source read counts, RSS/PSS/tracemalloc/object census, worker/lease counts and results. Benchmark original SMALL/LARGE 100k seed 2201 plus repeated 1k/10k/100k same-size file mixes and optional 1M stress (not a claim that 1M fits B23; failure or cap requires explicit review). Warm/cold identical scope and coverage, no skipping failures. Qualify engine, workers, host, renderer separately. After close and 10-minute idle, zero workspace-wide resident containers; fixed active workload means retained extension-owned semantic item count bounded by active buffers + existing parser caps + leased pages, not indexed source count. Test structural invariant directly via instrumented allocation/owner census, SQL page cache and external native allocations measured separately. Proposed additional settled growth acceptance: between 10k and 100k with same active workload, attributable non-native semantic retained heap difference <=16 MiB; object census must still prove absence of all-workspace retention, not just RSS. This is an amendment design target, not an existing approved benchmark measurement. Keep original P22 LARGE cold <=180s, warm digest <=60s, cold validation <=600s, warm <=180s, peak RSS <=2 GiB, settled <=1.5 GiB, cycle growth <=64 MiB, B21 p95 limits for new pages, B23 disk cap. If targets conflict with actual DB footprint/capability, block affected gate; no unapproved relaxation. Compare same query count/rows inspected on 10k vs100k for single-file update, symbol lookup and reverse dependency hit; indexed lookup must not scan unrelated inventory (allow log-depth B-tree work; high-fanout actual relevant result work proportional to matches). Existing exact Technical verification requirements G01–G17 and release independence unchanged. No native build, DB migration, actual tests or source edits performed by amendment authoring.

#### H. Exact original regression preservation (representation assertions only)

Retain all original test functions and behavior, including the following source-observed cases. Replace old implementation-mechanism assertions with exact semantic/operation assertions, not delete tests:

| Actual existing test in `python/tests/test_bench_engine.py` | Amended assertion |
|---|---|
| `test_sqlite_wal_cache_schema_rebuild_and_pruning` | Conditional current normalized schema rebuild; existing slot pruning/aggregate and cache identity, no user data change. |
| `test_live_buffer_overlay_and_parser_dto_adapter` | Same fields/layout exclusion (e.g. Note title not sec1), active-only override/close, paged DTO equality; no parser.FrappeDocTypes map. |
| `test_copy_on_write_snapshot_concurrency_and_split_revisions` | Barrier old reader sees original row set, new reader sees committed new rows, split revisions and no mixed generation; assert no resident graph instead of bucket identity. |
| `test_sync_from_snapshot_noop_and_incremental_reconcile` | Exact unchanged semantic generation/count/parse, no materialized DTO object identity; changed row only. |
| `test_site_filtering_keeps_opted_out_apps_indexed` | Full Bench inventory persists; scope filter changes queries, not duplicate copy or deletion. |
| `test_unified_index_reuses_python_payloads_and_prepares_hooks_on_write` | No repeated unchanged preparation; selected rows resolve Python and hooks, no whole-tree builder. |
| `test_directory_changes_and_wrapper_edits_patch_only_related_records` | SQL descendant-range and indexed callee reverse joins; exact unaffected records and operation counts. |
| `test_prepared_schema_graph_and_diagnostics_survive_unchanged_reads` | Exact effective schema/graph/fingerprint/slot parity and no reparse; stable digest not Python object identity. |
| `test_diagnostics_refresh_old_syntax_results_from_sqlite` | Old format rejected, new syntax result; no old reader. |
| `test_metadata_stage_uses_filtered_sqlite_reads_and_site_schemas` | Metadata-ready selected-site query, source unknown until complete; bounded reads, unchanged warm parse zero. |
| `test_tolerant_cache_deserialization_and_regular_file_read` | Preserve permitted non-diagnostic decode and guarded regular-file behavior; typed malformed row unavailable. |
| `test_sqlite_v2_python_index_sites_patches_and_doctype_graph` | Preserve historical test name and exact current qualified semantic results via queries, not old schema. |

`test_registry_python_tree_and_hooks.py::test_snapshot_builds_full_python_tree_assets_and_live_buffer_overlay` preserves exact my_app/events module and method/asset/overlay results via selected lookup/child pages; no `snap.python_tree` or `python_modules` assertions. `test_trace_direct_and_indirect_get_hooks_doctypes_and_app_differentiation` preserves exact hook trace/usage ordering and editor completions with app/hook pages instead of parser.FrappeApps. `test_server.py::test_lsp_handshake_completion_and_diagnostics` replaces only the existing `frappe/get_data` bulk request/shape assertion with exact new summary+child/search roundtrip; all handshake/completion/diagnostic expectations remain. `test_mcp_server.py::test_find_refs_custom_field_dynamic_link_and_utf8_cap` and `test_find_field_usages_explain_permission_chain_and_enriched_hooks` preserve actual output, caps, field roles and authorization; no whole index assembly. P19-T14, test_shared_snapshot_not_mutated and all old COW/whole DTO implementation assertions now test exact captured transaction consistency, unchanged semantics and absence of resident graph. All original case IDs retained. No product tests run here.

### SIDX-01 — exact added test bindings (NOT RUN)

These are additional acceptance cases, not replacement IDs. Implement only within authorized owning checkpoint;  In the compatible local test environment, execute the listed Python nodes with `python -m pytest <path>::<node>` from the repository root (substitute the literal binding below); for TypeScript use the repository’s existing qualified test runner/build and exact named test case. Installed-host, cross-process and benchmark cases require their actual stipulated topology/evidence, not a mocked pass. A path or node label is not an executed test.

**SIDX-T01 — `python/tests/diagnostics/test_sqlite_index.py::test_schema_and_foreign_keys`**

Fixture: Disposable v6 DB with legacy slots; v7 unreleased receipt; variant already released incompatible v7

Assert: Only new current schema; no legacy reads/ALTER migration; FK enabled on writer and readers; orphan child rejected; existing v7 variant blocks without modifying DB; no user file touched.

Preserves: P19-B, P22-T19, CR-C-T01. Status: NOT_RUN.

**SIDX-T02 — `python/tests/diagnostics/test_sqlite_index.py::test_source_owned_atomic_replace`**

Fixture: Two files A/B with symbols, hooks, search postings, diagnostics and observations; replace A; inject failure after child delete

Assert: Rollback restores exact prior rows and meta seq/slot bytes; success removes old A child/gram/observer, retains B rows/slot; no dangling FK; new seq once.

Preserves: P19-B, CRC. Status: NOT_RUN.

**SIDX-T03 — `python/tests/diagnostics/test_sqlite_index.py::test_casefold_literal_search_order`**

Fixture: Names Straße, STRASSE, foo_bar, foo%bar, FOO, fooBar, nested classes; empty, prefix and contains queries

Assert: Python casefold and literal wildcard equivalence; exact order and role/cap match independently enumerated original semantics; one canonical row per symbol, no duplicate class methods.

Preserves: F018,F034,P07,CR-C-T02. Status: NOT_RUN.

**SIDX-T04 — `python/tests/diagnostics/test_sqlite_index.py::test_module_origins_and_ambiguity`**

Fixture: Two apps same dotted name, implicit package, __init__, re-export, class+method, removed only child

Assert: Return all proven candidates/approved ambiguity; exact origins; deleting final child prunes synthetic ancestor only; no guessed winner.

Preserves: F034,F038,F040,CR-C-T02. Status: NOT_RUN.

**SIDX-T05 — `python/tests/diagnostics/test_sqlite_index.py::test_directory_boundary_and_rename`**

Fixture: a/b, a/b2, a/b/c, sibling case variants on qualified host, symlink outside; rename a/b to a/d

Assert: Only exact descendant range touched; a/b2 unchanged; old key absent if complete, new distinct identity despite equal bytes; symlink denied; no full-inventory Python set.

Preserves: G02,P19,CR-C-T10. Status: NOT_RUN.

**SIDX-T06 — `python/tests/diagnostics/test_sqlite_index.py::test_same_stat_and_warm_digest`**

Fixture: Change one byte preserving mtime and size; unchanged B; known watch event and warm restart

Assert: New digest and rows for A; B not reparsed; warm read/hash all required but parse only changed; exactly scoped change keys.

Preserves: CR-C-T10,P22. Status: NOT_RUN.

**SIDX-T07 — `python/tests/diagnostics/test_sqlite_index.py::test_metadata_readiness`**

Fixture: Complete metadata phase, delayed Python/JS partition, unreadable app dir, cancel mid-census

Assert: Metadata query available where proven; symbol unknown not absent; no deletion under unreadable/cancelled scope; complete only after exact census.

Preserves: P03,P19,CR-C-T14. Status: NOT_RUN.

**SIDX-T08 — `python/tests/diagnostics/test_sqlite_index.py::test_bounded_discovery_staging`**

Fixture: Wide directory 10k files, deep dirs, worker barrier/cancel; crash after staging then after committed batch

Assert: <=64 source batch, B02 worker counts; no O(N) lists/upserts; restart ignores incomplete stage, coherent committed generations, partial coverage until complete.

Preserves: B02,B25,B27,CR-C-T14. Status: NOT_RUN.

**SIDX-T09 — `python/tests/diagnostics/test_sqlite_index.py::test_site_scope_no_copy`**

Fixture: Bench A/B; site S includes A, T includes B; disabled editor app still metadata contributor; unknown order

Assert: Exact scoped lookup and bench-wide availability; site switch no static row rewrite or reparse; unknown order not lexical winner; old view stale, no per-site copy.

Preserves: P06,P08,F011,CR-C-T14. Status: NOT_RUN.

**SIDX-T10 — `python/tests/diagnostics/test_sqlite_index.py::test_pinned_reader_writer_barrier`**

Fixture: Read seq n file+symbol, writer commits n+1 replacing/deleting it, reader reads related hook/schema

Assert: Reader sees n consistently, next capture sees n+1, publication rejects relevant change; no object identity requirement; all cursors closed.

Preserves: P19-T14, B03/B05, CR-C-T14. Status: NOT_RUN.

**SIDX-T11 — `python/tests/diagnostics/test_sqlite_index.py::test_capture_race_and_aba`**

Fixture: Pause after engine identity before first meta SELECT; writer commits; delete/recreate same bytes/path; old context A→B→A

Assert: Mismatched capture retry/reject, no mixed meta/rows; nonrepeating source/epoch rejects old action and publish even if digest same.

Preserves: P19,P20,CR-C-T14. Status: NOT_RUN.

**SIDX-T12 — `python/tests/diagnostics/test_sqlite_index.py::test_read_lease_limits_and_cleanup`**

Fixture: 8 ordinary readers, ninth; external principal 4+1; nested queries, exception and cancel with worker barrier

Assert: Busy before acquisition; nested reuse, no lock/wait deadlock; slot/connection retained until actual exit, then zero retired refs.

Preserves: B03,B05,B26,B30. Status: NOT_RUN.

**SIDX-T13 — `python/tests/diagnostics/test_sqlite_index.py::test_wal_pressure_and_cross_process`**

Fixture: Long reader n, repeated writer batches, injected free-space pressure; second process without qualified writer receipt

Assert: Passive checkpoint reports pinned pages; pressure guard pauses new work before reserved limit; no forced close; resume after release; unauthorized second writable mode refused; no extra DB.

Preserves: B23,P19,CRC. Status: NOT_RUN.

**SIDX-T14 — `python/tests/diagnostics/test_sqlite_index.py::test_active_overlay_masking`**

Fixture: Disk module f has x,y, unsaved removes y/adds z, creates module new with implicit ancestors; search page includes masked rows

Assert: Old disk capture x,y; overlay x,z/new; masked disk rows skipped before cap; no unsaved text/facts in DB/WAL/temp; disk slot ineligible on volatile dependency.

Preserves: P19,CR-C-T03,T04. Status: NOT_RUN.

**SIDX-T15 — `python/tests/diagnostics/test_sqlite_index.py::test_save_close_overlay_races`**

Fixture: Buffer version 5 saved, version 6 arrives while reconcile 5; close/reopen same path; disk save mismatch

Assert: Only accepted v5 disk facts persisted; v6 stays overlay; closing removes current overlay, correct disk visible; old job cannot remove new buffer; no stale publish.

Preserves: P19,P20. Status: NOT_RUN.

**SIDX-T16 — `python/tests/diagnostics/test_sqlite_index.py::test_effective_schema_precedence`**

Fixture: Base Sales Invoice + app custom fields/property setters, Table child, Dynamic Link, override/mixin; ordered vs unknown site

Assert: Exact field order/type/provenance and child fingerprints; opaque/unknown not invented; no full schema cache; original CRC field parity.

Preserves: P07,CRC,F019,F063. Status: NOT_RUN.

**SIDX-T17 — `python/tests/diagnostics/test_sqlite_index.py::test_hook_wrappers_reverse_join`**

Fixture: Definition of wrapper in A, caller B, unrelated C; change/remove/restore wrapper; two candidates

Assert: Only relevant callee edges rederived; exact traces/argument binding and installed/custom provenance; ambiguity/opaque preserved; C unchanged.

Preserves: P08,VCP,CR-C-T06. Status: NOT_RUN.

**SIDX-T18 — `python/tests/diagnostics/test_sqlite_index.py::test_patch_roles_and_asset_queries`**

Fixture: Pre/post patch with comment/inline execute/duplicate suffix; doctype_js package vs invalid path

Assert: Exact execution key/module identity and ordered entries, no raw full text persisted, asset qualification agrees VCP/C25; invalid path unknown/rejected.

Preserves: P11,C25,CR-C-T08. Status: NOT_RUN.

**SIDX-T19 — `python/tests/diagnostics/test_sqlite_index.py::test_endpoint_signature_parity`**

Fixture: Whitelisted function, class method, guest flag, re-export, nonwhitelisted; Python/JS version and keyword roles

Assert: Exact signature/roles/owner/availability and source ranges as approved; no inferred permission; query caps/order; no new diagnostic predicate.

Preserves: P09/P10,VCP-17–20,CR-C-T02. Status: NOT_RUN.

**SIDX-T20 — `python/tests/diagnostics/test_sqlite_index.py::test_typed_negative_dependency`**

Fixture: Missing DocType/symbol/asset/patch in complete scope; partial other app; create formerly missing key

Assert: Absent distinct from unknown; exact key/partition observer; creation invalidates affected clean or finding record; unrelated app stable.

Preserves: P19-B,CRC. Status: NOT_RUN.

**SIDX-T21 — `python/tests/diagnostics/test_sqlite_index.py::test_slot_accounting_and_eviction`**

Fixture: Scaled aggregate/record cap, accepted write seq, replacement, clear, delete, eviction, injected rollback

Assert: P19 exact size UTF8 and seq order, empty tuple, aggregate correct; observer rows removed only with slot; unrelated semantic rows preserved.

Preserves: P19-B,C14,CR-C-T11–T13. Status: NOT_RUN.

**SIDX-T22 — `python/tests/diagnostics/test_sqlite_index.py::test_db_unavailable_no_resident_fallback`**

Fixture: Denied cache path, malformed rows, SQLITE_BUSY/FULL, cross process token change

Assert: Typed partial/unavailable; authorized source-local facts possible; no full map or fake complete/empty; no automatic delete or fallback format.

Preserves: P19,CRC,G02. Status: NOT_RUN.

**SIDX-T23 — `python/tests/diagnostics/test_sqlite_index.py::test_guarded_source_and_secret_boundary`**

Fixture: Path traversal, symlink changed after capture, wrong root, invalid UTF8, oversize, SQL wildcard/injection in search

Assert: No unauthorized acquisition/rows/locators or source write; strict diagnostics decode; exact typed unknown/stale; parameterized SQL; B25 unchanged.

Preserves: G02,B25,P04. Status: NOT_RUN.

**SIDX-T24 — `python/tests/diagnostics/test_sqlite_index.py::test_qualified_reference_and_graph_parity`**

Fixture: Direct fields, child rows, unresolved Dynamic Link, duplicate Doctype owners, incoming/outgoing edge, unknown expression

Assert: Exact proven references/spans/provenance and order; guarded B27 fallback for unsupported roles; unknown not absent; no full graph materialization.

Preserves: F041,F070,CR-C-T05. Status: NOT_RUN.

**SIDX-T25 — `python/tests/diagnostics/test_sqlite_index.py::test_mcp_existing_results_and_cap`**

Fixture: Large hooks/resource/reference result, Unicode near byte boundary, missing module, source-only scope

Assert: Preserve existing tool/resource schema, deterministic output and UTF8 cap/truncation, no eager full result object, same authorization/unknown behavior.

Preserves: P20,B11,CR-C-T09. Status: NOT_RUN.

**SIDX-T26 — `python/tests/diagnostics/test_sqlite_index.py::test_lsp_existing_consumer_cutover`**

Fixture: Open source and indexed disk, completions/hover/definition/lenses/token, old diagnostic slot, metadata stage

Assert: Same qualified output/ranges, no stale diagnostics or old index reader; original live validator behavior until WP06.

Preserves: P04,P19,CR-C-T02–T09. Status: NOT_RUN.

**SIDX-T27 — `typescript/test/sqliteIndexProjection.test.ts::summary_child_search_wire`**

Fixture: App > modules > DocTypes > fields/hooks, 201 nodes and 1 MiB boundary, search not-yet-loaded item

Assert: Closed new internal wire, <=200/1MiB, exact counts and continuation, field copy/navigation preserved; old bulk shape rejected; no whole DTO cache.

Preserves: B06,B09,F015. Status: NOT_RUN.

**SIDX-T28 — `typescript/test/sqliteIndexProjection.test.ts::host_stale_page_disposal`**

Fixture: Client A pending page, switch B, hidden/reopen, stale/expired cursor and hostile source label

Assert: Late A discarded, hidden releases retained page/lease, safe text rendering and source authorization, reload explicit; no bulk data retention.

Preserves: B08,B09,G08. Status: NOT_RUN.

**SIDX-T29 — `typescript/test/sqliteIndexProjection.test.ts::existing_command_picker_and_testing`**

Fixture: App picker > existing scaffold/execute/log/testing routes, multiple Bench/site identities

Assert: Only exact selected summary/child target used; existing command semantics and guards unchanged; native tests still reachable, no second inventory.

Preserves: F005,F007,F045,C16. Status: NOT_RUN.

**SIDX-T30 — `python/tests/diagnostics/test_sqlite_index.py::test_no_full_index_static_and_runtime_census`**

Fixture: 10k files; capture idle, after requests and reindex; inspect owners and actual produced structures

Assert: No old resident fields or equivalent renamed dict/set/tree/DTO; no all-result fetchall/dict/list in narrow readers; independent source census matches changed code; active owner exceptions measured.

Preserves: RA-01,RA-02,CRC. Status: NOT_RUN.

### SIDX-01 — narrow path ceiling overlay

These exact additional or revised path responsibilities supersede only incompatible inherited storage dispositions. Existing 859 allocations remain traceable. Actual source-task admission remains explicit; no unrelated edits or new feature activation. Full exact scoped responsibility is in the included `tracking/sqlite-index-scope.csv`.

| Path | Owner | Scope |
|---|---|---|
| `python/frappe_engine/bench_bridge.py` | C15 | Atomic index cutover only: READ authorized captured site/app identity and observed membership using exact query; never use DB presence as effect permission; retain actual bridge allowlist and confirmation. |
| `python/frappe_engine/bench_graph.py` | C05 | Atomic index cutover only: KEEP store ownership; one normalized v7 conditional rebuild, foreign_keys on every connection, writer/read lease separation, WAL and bounded page cache. No ALTER old reader. |
| `python/frappe_engine/dep_inspector.py` | C07 | Atomic index cutover only: QUERY captured roots and exact module origins; retain authorized external resolver semantics and no execution, preserve ambiguous/unavailable path proof. |
| `python/frappe_engine/hook_index.py` | C07 | Atomic index cutover only: KEEP per-file typed extraction and exact wrapper argument binding; query relevant definitions by callee and qualified owner/order; no globally provided definitions dictionary. |
| `python/frappe_engine/hooks_evaluator.py` | C07 | Atomic index cutover only: KEEP version-registry hook name set as registry-sized input (not workspace catalogue); evaluate only authorized per-module syntax and preserve opacity; no global hook mirror. |
| `python/frappe_engine/index.py` | C05 | Atomic index cutover only: DELETE COW collection implementation after all callers migrated; no map-like DB facade; semantic concurrency verified by pinned read txn. |
| `python/frappe_engine/models.py` | C04 | Atomic index cutover only: REMOVE workspace-owning dataclasses/recursive dictionaries at cutover; retain only per-record summary/domain types and IndexIdentity/IndexCapture; remove obsolete imports/test representation assertions. |
| `python/frappe_engine/schema_index.py` | C07 | Atomic index cutover only: KEEP per-source projected target extraction and ordered source role; no full fixture retention; target indexed for invalidation. |
| `python/frappe_engine/schema_merger.py` | C07 | Atomic index cutover only: REMOVE whole customization, effective-schema and merged-hook caches; query exact target DocType ordered CF/PS and relevant hooks within same capture, memo only bounded request facts, preserve precedence and opaque state. |
| `python/frappe_engine/semantic_tokens.py` | C12 | Atomic index cutover only: REUSE existing prepared active source and exact captured registry/schema/binding lookup; same token spans/signature behavior and no complete snapshot. |
| `python/frappe_engine/validator.py` | C08 | Atomic index cutover only: QUERY exact owner/kind and captured authorized scope, preserve current detection and source anchor, no new rule changes. |
| `python/frappe_vscode/doc_type_helpers.py` | C12 | Atomic index cutover only: REUSE existing prepared active source and exact captured registry/schema/binding lookup; same token spans/signature behavior and no complete snapshot. |
| `python/frappe_vscode/frappe_parser.py` | C12 | Atomic index cutover only: REMOVE full app/DocType DTO member declarations; summary and child projections only, current generation metadata instead of retained nested catalogue. |
| `python/lsp_server.py` | C03 | Atomic index cutover only: REMOVE obsolete full-index imports/global declarations with atomic consumer cutover; keep only active-document/controller state and captured identity. |
| `python/mcp_protocol.py` | C14 | Atomic index cutover only: PRESERVE existing public MCP tool/resource schema and authorization; use captured selected queries, capped incremental serialization/count, no whole result materialized before cap; no new tools or early P20 replacement. |
| `typescript/src/commands/scaffold_commands.ts` | C25 | Atomic index cutover only: MIGRATE existing scaffold selection to bounded app/module summaries, exact selected target and guard; no new templates or C31 behavior. |
| `typescript/src/extension.ts` | C25 | Atomic index cutover only: MIGRATE existing command pickers and context consumers to app summaries or selected query; retain command registration, exact captured scope and effects; no later feature wiring. |
| `typescript/src/models/FrappeApp.ts` | C25 | Atomic index cutover only: REPLACE nested ownership with summary/individual node DTOs, preserve exact visible fields/provenance, no full-tree compatibility class. |
| `typescript/src/testing/frappeTestController.ts` | C25 | Atomic index cutover only: MIGRATE existing test discovery to selected app roots and paged authorized test files; active native Testing items remain real UI not duplicate inventory; retain exact runner selection/effects. |
| `typescript/src/tree_view_helper.ts` | C25 | Atomic index cutover only: REMOVE nested DTO cache/promise; replace with bounded current summary/child/search request, generation checks and SQL counts; keep progress and current-client identity. |
| `typescript/src/views/apps_webview.ts` | C25 | Atomic index cutover only: REWRITE existing app view to bounded pages and server-side search, lazy expand and release hidden pages; preserve exact labels, counts, open/copy/navigation and authorized generation; no complete serialized mirror. |
| `typescript/src/views/doctype_graph_webview.ts` | C25 | Atomic index cutover only: CONSUME selected graph projection only, retain original graph behavior and stale/disposal guards; no full file/schema inventory or early F070 layout expansion. |
| `typescript/src/views/log_streamer.ts` | C25 | Atomic index cutover only: MIGRATE app/site chooser to summaries only, preserve existing log acquisition and authorization; no later stream redesign. |
| `python/frappe_engine/__init__.py` | C05 | Remove exports of removed workspace-owning BenchSnapshot/PythonTreeNode and obsolete index types; export only required owning typed capture/query contracts. |
| `python/frappe_engine/dependency_tracking.py` | C04 | Moved former diagnostic_cache.py (WP-01); migrate exact typed observation signatures to captured SQL ports, not legacy module recreation. |
| `python/frappe_vscode/models/frappe_app.py` | C12 | Remove nested full application/DocType DTO ownership, preserve selected summary and child data fields only. |
| `python/tests/test_bench_engine.py` | VERIFY | Adapt only representation-specific old snapshot/index/DTO assertions and exact storage consumer fixtures; preserve all original behavior, IDs and unrelated tests. |
| `python/tests/test_mcp_server.py` | VERIFY | Adapt only representation-specific old snapshot/index/DTO assertions and exact storage consumer fixtures; preserve all original behavior, IDs and unrelated tests. |
| `python/tests/test_registry_python_tree_and_hooks.py` | VERIFY | Adapt only representation-specific old snapshot/index/DTO assertions and exact storage consumer fixtures; preserve all original behavior, IDs and unrelated tests. |
| `python/tests/test_schema_and_validator.py` | VERIFY | Adapt only representation-specific old snapshot/index/DTO assertions and exact storage consumer fixtures; preserve all original behavior, IDs and unrelated tests. |
| `python/tests/test_server.py` | VERIFY | Adapt only representation-specific old snapshot/index/DTO assertions and exact storage consumer fixtures; preserve all original behavior, IDs and unrelated tests. |
| `python/tests/test_frappe_server.py` | VERIFY | Adapt only representation-specific old snapshot/index/DTO assertions and exact storage consumer fixtures; preserve all original behavior, IDs and unrelated tests. |
| `python/tests/test_semantic_tokens.py` | VERIFY | Adapt only representation-specific old snapshot/index/DTO assertions and exact storage consumer fixtures; preserve all original behavior, IDs and unrelated tests. |
| `python/tests/test_versioned_registry.py` | VERIFY | Adapt only representation-specific old snapshot/index/DTO assertions and exact storage consumer fixtures; preserve all original behavior, IDs and unrelated tests. |
| `python/tests/test_static_analysis.py` | VERIFY | Adapt only representation-specific old snapshot/index/DTO assertions and exact storage consumer fixtures; preserve all original behavior, IDs and unrelated tests. |
| `python/tests/diagnostics/test_service.py` | VERIFY | Adapt only representation-specific old snapshot/index/DTO assertions and exact storage consumer fixtures; preserve all original behavior, IDs and unrelated tests. |
| `python/tests/diagnostics/test_cache.py` | VERIFY | Adapt only representation-specific old snapshot/index/DTO assertions and exact storage consumer fixtures; preserve all original behavior, IDs and unrelated tests. |
| `python/tests/diagnostics/test_sqlite_index.py` | VERIFY | CREATE exact SIDX test cases SIDX-T01, SIDX-T02, SIDX-T03, SIDX-T04, SIDX-T05, SIDX-T06, SIDX-T07, SIDX-T08, SIDX-T09, SIDX-T10, SIDX-T11, SIDX-T12, SIDX-T13, SIDX-T14, SIDX-T15, SIDX-T16, SIDX-T17, SIDX-T18, SIDX-T19, SIDX-T20, SIDX-T21, SIDX-T22, SIDX-T23, SIDX-T24, SIDX-T25, SIDX-T26, SIDX-T30 only; all NOT_RUN until execution. |
| `typescript/test/sqliteIndexProjection.test.ts` | VERIFY | CREATE exact SIDX test cases SIDX-T27, SIDX-T28, SIDX-T29 only; all NOT_RUN until execution. |

Implement the storage half of WP-04 as an atomic gate, not a series of publishable dual formats. Check actual schema v7 release status; if the incompatible format was already released, obtain the approved replacement-version decision. Migrate the sole durable index to compact immutable contributions, bounded lazy reads and exact byte/text identity. Capture dependency observations at lookup time including complete negative proof, replay on hits; distinguish unknown from absence, reject ABA/currentness mismatch. Use closed neutral cache key/codec and only complete eligible rows; acquire coherent epoch/revision, transactionally account/prune writes, reject stale writers, keep cancellation and worker lifetime correct. Verify existing LSP/MCP consumers where storage requires migration, but defer final transport cutover. Preserve all 234 CRC field dispositions, 24 conditional consumer proofs and 24 CRC acceptance identities. No eager all-slot decode, second persisted representation or stat-only reuse. The existing CACHE_SCHEMA_VERSION owner may still be outside the exact ceiling; do not edit models.py here without narrow approval. Finish gate A only; gate B follows all rule packages.

### Regression suites (run after all referenced implementations exist)

```bash
python -m pytest python/tests/diagnostics/test_cache.py python/tests/test_bench_engine.py
```


### Implementation requirements

Documentation is verified at WP-07.

**Completion criteria:** A: single atomic v7 storage and lazy-slot cutover after WP-03; B: prospective overlays and exact proof after all 13 rule packages. LSP accepted eligible complete disk results alone may queue persistence. Partial observations survive; U03 purpose remains distinct.

### Current storage and retention amendment (CR-C01–12)

### P24-CRC — Approved lean semantic index and cache retention amendment



**Authority:** The owner approved the exact audit ZIP SHA-256 `af602468244aed54d29433b94efb478dde7135d10b73e7e7eeef0505bc5aefc1`. The scoped approved retention clauses below control contradictory earlier storage/lifetime/ordering statements in P02/P03/P04/P19/P20/P21/P22/P24 and their owner extracts; they do not alter VCP semantic contracts, canonical rules, evidence, eligibility, dependencies, currentness or prior acceptance assertions. Earlier wording is retained as historical reference where superseded. Conditions in the proposal are conditions on implementation, not blanket removal permission. The closed serialized spelling remains tied to P19-A/B; no new alternative codec, unapproved numeric limit, or guessed dynamic field set. In particular preserve all current publication evidence and reverse edges; diagnostic disk persistence is retained, lazy and bounded. Preserve all 86 rules, 127 branches, 55 action IDs, 988 shared allocations, 1,051 original acceptance families, 135 infrastructure references, VCP-01–47 and all prior VCP acceptance cases. The 24 CR-C-T cases are additive, not a renumbering. A03/A04/U01–U07, P06-D, VCP blockers, DT-006 and F021 remain open as previously recorded. No runtime, dependency installation, user settings or implementation performed.

#### Exact baseline hashes

| Input | SHA-256 |
| --- | --- |
| frappe-cache-retention-audit-r0.1.0.zip | af602468244aed54d29433b94efb478dde7135d10b73e7e7eeef0505bc5aefc1 |
| frappe-diagnostics-approved-planning-vcp-r0.4.0.zip | ed2609735927109ab29756148faa36275ca654d6a35af7c925bd88de56105db5 |
| frappe-diagnostics-implementation-plan-streamlined-r1.1.0.zip | dd203ee55c1b26f895a835ed44ecb22e96da4feca1af0c9efb3c4462fe9311e5 |
| frappe-vscode-documentation-and-issues-r0.4.4.zip | 38370d332f8fd35fac264c5f0860c1787955e4913063dd1e7a44c37c5ac4fb88 |
| frappe-vscode-main(2).zip | 1ff8c3051a00a90ba0b26f9f58dcc977d95965f213865654b275ad5e245525ea |

#### Findings (original source receipts)


| Finding | Evidence in source | Consequence / recommendation |
| --- | --- | --- |
| CR-C01 — Full source is not the normal persistent Python payload | `bench_graph.py:1154–1249,2520–2673` | Existing `python` rows retain extracted summaries, not entire Python files. Preserve useful semantic facts. |
| CR-C02 — Duplicate symbol representations | `bench_graph.py:1270–1325,2520–2673`; `dep_inspector.py:127–154`; `schema_merger.py:204–218` | `fns`, `cls`, `wl` and `symbol_functions`, `symbol_classes` overlap; each includes repeated signatures/docstrings. Store one symbol representation; project endpoint/tree/controller views from it. |
| CR-C03 — Full Python/JS MCP analyses accumulate | `mcp_protocol.py:118–119,150–192,756–795` | Whole-project reference search calls `_get_cached_python`/`_get_cached_js` for every matching indexed file; dictionaries retain analysis per path, prune removed paths during search, and have no size or count bound. Replace with compact reference queries and bounded shared prepared sources. This is distinct from SQLite. |
| CR-C04 — Full customization and fixture records | `bench_graph.py:1199–1207,2197–2202`; `schema_merger.py:142–190,276–333`; `schema_index.py:15–53` | Persist only exact consumed fields, target membership and order; load rest when requested/needed. No loss of permission/schema customization behavior or fixture diagnostics. |
| CR-C05 — Raw hooks source | `bench_graph.py:2164–2178`; `hooks_evaluator.py:868–893,915–1038` | `text` used to derive line locations during merging. Produce locator data once during capture; retain hook values, ordered contributions, trace and opaque evidence, not whole source. |
| CR-C06 — Raw patches text | `bench_graph.py:1208–1214,2982–2994`; `diagnostic_cache.py:44`; `lsp_server.py:1889` | Replace by approved ordered patch grammar; scaffold reads authorized exact text at action preparation. Do not reduce patch data to set membership. |
| CR-C07 — Eager hydration of persisted diagnostics | `bench_graph.py:561–574`; `lsp_server.py:312–342,2290–2295` | All nonempty slots decoded into `_DISK_DIAGNOSTICS`, reverse edges reconstructed at initialization. Load one bounded batch only when needed. Retain current publication proof, not all reusable payloads. |
| CR-C08 — Startup and snapshot overlap | `bench_graph.py:974–1088,1498–1575,2237–2248,2330–2415`; `index.py:13–61`; `schema_index.py:93–151` | Encoded rows, decoded payloads and upserts can coexist during initial scan; base/visible/site views coexist. Existing copy-on-write maps already share buckets, so not all views are full independent copies. Replace all resident catalogue/view copies with normalized SQLite and bounded read leases; stream row partitions, no eager full decoded view. |
| CR-C09 — Existing parser cache is bounded by source volume, not actual tree bytes | `python_source.py:270–333`; `js_analyzer.py:732–748` | Python cache max 64 entries and nominal one million code characters (one oversize entry permitted); JS scan cache eight entries. Live references may outlive LRU. Source characters are not measured heap size. Retain bounded shared cache, account for actual memory and eliminate independent MCP caches. |
| CR-C10 — Module RHS expressions can be large | `parso_analyzer.py:523–527`; `dep_inspector.py:312–325` | Existing `resolve_frappe_symbol` returns raw variable RHS and literal value. Cannot delete these public outputs: keep variable locator, acquire same revision for details; if unavailable return honest result. |
| CR-C11 — Current index refresh uses stat-only reuse in places | `bench_graph.py:985–993`; `mcp_protocol.py:150–175` | Same-size/same-mtime modifications can defeat stat-only proof. Preserve P19 exact byte/text identities, parser/registry policy, authorization and completeness. |
| CR-C12 — Existing rebuild command | `typescript/src/extension.ts:752–778`; `package.json:380`; `lsp_server.py:2077–2087` | Reuse existing `frappe-vscode.reindexBench` / `frappe/reindex`; do not create another rebuild implementation. |


#### Normative storage and invalidation contracts

Revision 0.1.0 text accepted by owner; scoped normative retention contract. All implementation and verification pending.

#### A. Shared row identity

Preserve existing `files` primary key (canonical path), app, role, stat hints, `payload_json` as closed residual only (normalized query fields in SIDX-01 relations), and approved P19-B `content_digest`, `diagnostics_json`, `diagnostics_size`, `diagnostics_write_seq`. Use the planned v7 schema cutover if v7 has not been released; do not introduce a second transition or compatibility shim. If an existing v7 implementation has been released, the new payload must have a separately approved incompatible schema version. Exact indexed text/byte identities, projection/build/parser/registry identity, source role, status and provenance are carried by the same authorized captured source and closed projection, never inferred from timestamps. Retain the full approved P19 transactional meta epoch/revision/sequence/aggregate contracts. A compact payload cannot be labeled complete until its required facts and lookup universes are proven. Keep failures and incomplete coverage distinct from absence. Neither slot nor source cache becomes an authorization bypass.

Proposed closed envelope (conceptual fields, final exact serialized spelling and digest codec must follow approved P19-A/B; no extra parallel revision representation): `role`, `source_revision`, `projection_identity`, `coverage`, `contribution`. The row owner/path and existing identity fields may supply envelope values instead of duplicate JSON keys. `coverage` retains applicable proven/unavailable/partial facts and source/provenance limits. No legacy fallback, raw source or AST. Arbitrary source-derived strings are allowed only where part of an actual public/semantic value (e.g. field default, hook target, expression, docstring); do not indiscriminately erase these. Avoid storing raw sensitive data; P03/P19 denied path and error sanitation remain binding.

#### B. Kind-specific projection

The field-level CSV is the proposed change register. The following gives precise target shape and guarded disposition; any fields not proven removable remain until targeted parity checks. Structural proposals are not implementation-ready for unproven dynamic containers.

##### B1. Python symbols and references

One canonical `functions`/`classes` collection per Python source. Canonical function/method attributes: name, qualname, start/end line/column, parameter descriptors (name, annotation, default, precise parameter kind including VCP-required binding facts), return annotation, docstring, decorators, whitelist/guest status, explicit proof/coverage where required. Class attributes: name, start/end line/column, bases, decorators, methods and proof/coverage. Derive `file_path` from row; preserve file-specific source identity and order. Remove redundant `fns`, `cls`, `wl` serialized copies at same cutover; replace all consumers with shared canonical record access, not three adapter caches. Derive endpoint dotted path using exact current module and qualname; preserve existing filtering/order and method/class identities. `has_exec` derives from the canonical top-level function candidate with proof, not a substitute for patch contract validation. `calls_db_commit` and analysis-only syntax flags move to exact prepared source only when direct resolution/diagnostic parity is established; otherwise preserve them. Keep imported aliases and module identities; re-export resolution remains bounded. Module-variable records retain name/line plus source locator; raw RHS and literal value returned by existing MCP symbol tool are extracted from the same captured authorized revision on demand, not dropped from output. No source-independent guessed result.

Python cross-references: retain each existing `calls` record (`c`, `dt`, `f`, `ff`, `l`), exact occurrence/provenance, applicable binding/completeness required by approved rules. Retain direct hook access fields `h,l,c,k,sym,dts,def,typ,app,expr`, wrapper definitions `q,i,p,l` and candidates `callee,pos,kw,line,col,symbol,expr`. Keep positional holes, keyword keys, duplicate calls and source positions. For MCP `find_doctype_references`, existing behavior emits call sites when `doctype_arg` equals query and (if specified) field membership matches; use this indexed projection when exact coverage proves equivalence. For JS add a compact reference projection of call sites used by same tool (callee, DocType argument, source location and current coverage; keep actual JS field-filter behavior until separately approved). Keep JS asset relative paths. For new reference types required by approved diagnostics, add only documented fields; dynamic/uncertain paths remain unknown. Existing `find_field_usages` also performs source-level textual scans and controller-related checks: use compact reference hits first and preserve its bounded authorized source scans for uncovered patterns; no claim of completeness from current call summary alone. No new cross-reference feature semantics implied.

##### B2. DocTypes, reports, customization data

Keep normalized ordered DocType metadata and every DocTypeField property listed in the register. Derive repeated app/path and base source from row; keep exact public DTO output. Retain full ordered `links` and `permissions` records because graph and MCP consumers expose them. `actions`/`states` are conditional lazy candidates only after public serialization and parity check. Do not remove a metadata field just because one diagnostic does not use it. Report identity/type/module/standard flag remain. Base/effective schemas may share immutable unchanged field records; copy only changed field/property values; retain overrides, source provenance, child links and distinct scope views. Maintain effective editor schemas and reverse relationship maps, not full source copies. Existing schema compressor output remains byte/semantic equivalent after normalized comparison.

For `fixture_json`/`custom_json`, replace `records` with ordered projection of Custom Fields and Property Setters. Each record includes original envelope kind, source occurrence/ordinal, effective target DocType, original present-key values (missing distinct from null), exact provenance and coverage. Custom Field keys: `doctype`, `dt`, `fieldname`, `fieldtype`, `label`, `options`, `reqd`, `unique`, `read_only`, `hidden`, `default`, `fetch_from`, `depends_on`, `mandatory_depends_on`, `read_only_depends_on`, `in_list_view`, `in_standard_filter`, `length`, `precision`, `permlevel`, `insert_after`. Property Setter keys: `doctype`, `doc_type`, `property`, `value`, `field_name`, `doctype_or_field`. Preserve actual merge order `(app rank, file path, record order)` and current type/coercion, envelope default target and old/new `customization_targets` census. Other record types are not added to schema merge, but preserve any target hints consumed by current invalidation, and acquire raw source for fixture diagnostics and any additional consumer. Don't collapse duplicate keys/order in diagnostics (use P04 positional parser). Malformed input must retain explicit incomplete projection, not turn into empty valid records. Unknown extra consumers or fields gate removal; record exact reasons and do not replace unknown with false.

##### B3. Hooks, patches, generic files

Hook projection keeps evaluated tracked values, registration occurrence/role/context key/target, locator, opaque provenance, display usages and version/projection identity. Compute each current merge location at producer using the same `_find_hook_line(code,target,context_key)` input when preserving old display behavior; proposed approved P04 exact provenance is authoritative for new diagnostics. Include ordered `doc_events`, override chains, doctype JS/list/tree/calendar, fixtures (dt and filters), scheduler including cron, permission hooks, known/unknown names and source completeness. Static hook values may include nested data; retain until exact public consumer coverage establishes safe projection. `hook_usages` currently caps displayed doctypes/targets at 20/15; not proof of full diagnostic coverage. Avoid interpreting opaque registrations as absent. Preserve app/version/site order semantics; unresolved A03/A04 remain unchanged. No raw full `text` field. For navigation/quick-action exact span acquire authorized source if locator alone cannot prove target.

Patch contribution is existing approved P11-A/P19 shared ordered grammar: all occurrences, raw registration identity (including suffix/inline), phase/section, resolved target if proven, comment/position spans, malformed/unknown evidence and exact source digest. No `text` in index. Existing set-returning `parse_patches_txt` consumer moves to approved shared grammar/derived membership where appropriate. Patch creation reads current original raw bytes/text using approved source/RawRevision and guarded host operation. No reconstruction of entire original file from compact rows. Generic JSON, report SQL and workspace Python/JS inventory rows retain role/module, exact identity and coverage; read on demand or scheduled validation; no full raw file content.

#### C. Bounded reads and memory lifecycle

1. Initial index enumerates all authorized classified files, reuses unchanged contributions only after required identity proof. Iterate partitions and serialize in bounded 64-source batches, not whole-cache encoded rows plus decoded rows plus unbounded upsert list; preserve P19-B read transaction identity across partitions and committed mutation guard. If bounded coherent snapshot cannot be obtained, refuse durable proof, reconcile rather than mix epochs. Release batch payload/serialization once accepted; publish early metadata with source-index-ready false until remaining scope complete. Use existing worker/queue limits, not new per-file task or pool.
2. One shared prepared source per exact authorized source/parser revision, one preparation per capture. Remove MCP per-file `_py_index_cache`/`_js_index_cache` strong references to full analyses. Existing shared Python and JS parser cache bounds are initial ceilings (64 / nominal 1,000,000 Python characters and 8 JS entries), not proof of heap bytes. Do not keep a single oversize cold entry merely to satisfy hit counts. Proposed rule: source text above retention budget is request-local only; P19 source max 2,000,000 bytes remains. All active buffers and actual workers counted separately, existing P19/P22 bounds and RSS gate binding. Exact replacement shared byte/object limits need measurement approval; no arbitrary new budget declared. Distinct registry-specific facts invalidated independently of syntax when safe. Release on close/eviction/cancel; keep actual worker slot until worker exits. Avoid second whole-project `SchemaMerger` cache per MCP service by using shared effective views for equivalent behavior, otherwise request-local specialized view (include_behavior flag and current coverage preserved). No retained old snapshots outside actual active captures/current controller references.
3. Use one bounded workspace cursor, 512 pending coalesced jobs, 4 running workers, 64-source batch, existing interactive reserve/fairness and cancellation. Maintain current findings and negative observations; do not remove reverse edges required to certify a published result. At 1,000,000 edge cap follow P19-B explicit incompleteness/clear affected publication, not silently forget. Reusable record eviction doesn't remove necessary current observations.
4. Retain persisted diagnostic slots with P19 strict `CacheKey`, neutral codec, dependency proof and 1 MiB per record / 512 MiB aggregate; fetch by current canonical path or bounded selected batch, no all-slots `load_file_diagnostics()` eager dictionary. Decode and verify on demand. Current publication controller may keep compact current record and evidence required for actions; no second reusable full copy. On startup rebuild current dependency edges only for accepted published results; unselected disk slots aren't current publications. Subsequent workspace cursor verifies all applicable files. No assumption that cached unseen source has no dependents for prospective safety. Storage failures are cache misses with typed issue and fresh analysis, not permission to return stale output. Never run full VACUUM per edit; preserve WAL, transactional accounting and multi-process guard.

#### D. Invalidation contract

| Event | Exact required behavior |
| --- | --- |
| Open / edit | Register authoritative document instance/version/text; compare compact contribution and observed signatures; coalesce latest job; invalidate old live currentness; revalidate changed file and relevant consumers; do not persist unsaved source/results. |
| Save / external edit | Guarded exact byte and text identity; compute changed contribution; transaction compare captured epoch/revision; update current snapshot, old/new reverse key sets and relevant negative lookups; queue changed/affected files only. Live origin stays live until close. |
| Close | Remove matching live instance/overlay; release unpinned source and facts, retire action/publication identity; re-read authorized disk revision or verify proof and enqueue applicable current disk work. |
| Delete / rename | Remove old row, slot and edges transactionally; add new role only if authorized; invalidate consumers of old/new keys including prior misses; clear obsolete URI diagnostics. |
| DocType / fixture / Property Setter change | Rebuild affected effective schema, old/new targets, dependent Link/Table/Dynamic Link or child parents and all observed consumers; maintain property provenance. |
| Python symbol / alias / hook wrapper change | Invalidate exact module, old/new export identities, wrapper definition/caller edges and hook/schema/controller consumers; use scoped closure. |
| Hook / patch change | Recompute ordered contributions and location/identity; invalidate registered consumers and negative lookups; preserve site order semantics. |
| Policy / registry / parser / selected site | Apply approved P06/P19 effective scope; invalidate relevant results and semantic projections; reuse unaffected exact syntax/metadata only when proof valid; no blanket index clear unless incompatible projection requires rebuild. |
| App removal / trust revoked | Stop new reads, cancel stale captures, remove/retire unauthorized records and publications, purge reusable slots/objects; do not expose old protected text. |
| Unknown / missed watcher sequence | Mark relevant partition dirty, bounded reconciliation cursor; no silent false negative from incomplete graph or missing observation. |
| Late result / candidate | Compare current source, epoch, policy, registry and dependency observations; reject stale/unauthorized result. Candidate overlay never persists or mutates accepted index. P19 closure limits 64 sources/8 MiB remain. |
| Slot eviction / cache I/O failure | Keep metadata and active proof; revalidate when needed; typed cache issue; no stale reuse or whole-workspace cache deletion. |

Changed file does not always imply changed semantic contribution. Reuse unaffected consumers only when all relevant observations and currentness are proven; revalidate the changed source itself even if public symbols are unchanged (e.g. body-only security change). Never suppress initial configured workspace scan or explicit full validation merely to meet memory metric. Full-text reference search may legitimately read more files when the index cannot prove coverage, but retain no whole-project analysis cache.

#### E. Approved cache management commands (implementation pending)

| Command | Proposed host/API contract |
| --- | --- |
| `Frappe: Clear Diagnostic Cache` (`frappe-vscode.clearDiagnosticCache`, proposed `frappe/clearDiagnosticCache`) | Trusted VS Code command for current authorized bench, no arbitrary filesystem path input. Cancel/retire queued reuse/write tokens and use existing store transaction to clear slots (`NULL,0,NULL`) and update aggregate; do not delete semantic rows. Use generation guard against in-flight write resurrection. Release only reusable memory records, not live buffers or proof of current accepted findings; queue applicable open/current validation as needed. Return `ok`, `cleared_records`, `cleared_payload_bytes`, status/typed issue; do not claim physical DB shrink. |
| `Frappe: Rebuild Workspace Index` | Reuse `frappe-vscode.reindexBench` and `frappe/reindex` existing path, label can be clearer. Confirm user intent, stop obsolete jobs, rebuild authorized extension-owned rows and slots in fresh epoch under approved P19 lifecycle, reapply authoritative live overlays, restart eligible validation. Preserve source files, settings, site DB and unrelated caches. Success only after coherent ready state; failure/partial status honest. |
| `Frappe: Show Index Statistics` (`frappe-vscode.showIndexStatistics`, proposed `frappe/indexStatistics`) | Read-only trusted command, no arbitrary path or raw text. Return captured current scope status, counts by file kind, complete/partial/unavailable contributions, indexed payload encoded bytes, diagnostic slot count/bytes, db/WAL/SHM sizes, prepared-cache entries/source volume, current publication/reverse-edge counts, hit/miss/eviction counters and process RSS only if actual measured. Values with unavailable instrumentation explicitly unavailable, not zero. No user source, paths, secrets or telemetry upload. |

Use existing extension and LSP protocol composition, not MCP mutation tools or direct UI deletion of SQLite files. Serialize maintenance against current store/accounting and cross-process ownership; on busy/denied/unknown no success. Clear/rebuild do not touch the app tree. No separate "clear whole file tree" operation needed. Explicit maintenance permission and command IDs are approved design; no commands implemented or executed.

#### Execution ordering and atomic cutover

The 21 package identities remain unchanged, all PENDING. WP-00 first checks actual schema release status and matching baseline receipts. WP-01 defines common immutable contribution identity and lifetime. WP-02 prepares shared projections, compact references and consumer migration, tests parity before deleting old fields, and removes independently retained MCP analyses when the corresponding consumer is switched. WP-03 supplies neutral validation and policy.

WP-04 now has two bounded gates inside the same work package (not new package IDs): **A — storage foundation**, after WP-03 and before WP-R01–R13; **B — prospective proof**, after all WP-R01–R13, before WP-05. WP-04-A owns the sole coherent schema/storage cutover, together with the already prepared WP-02 producer and consumer changes. Do not publish an incompatible persisted format before all consumers are migrated. Where a consumer still reads the old representation, keep the old accepted index until the atomic cutover; do not introduce a durable compatibility shim or two live persisted models. Narrow LSP/MCP read/consumer changes needed by this cutover occur here; WP-06 retains final diagnostic transport and trusted maintenance command registration. WP-04 stays PENDING until both gates and their acceptance are satisfied. WP-05 keeps exact guarded action proofs, then WP-06 integrates transport and maintenance commands; WP-07 measures original and additional gates and prepares release. If proof of a field projection is incomplete, retain the necessary semantic value and gate its removal; never silently lose a public output or mark a failed projection complete. No whole-tree retained parser data to compensate for an incomplete index.

 Subsequent explicitly assigned implementation must honor the narrow path budgets, preserve unrelated source and tests, and stop for separately unapproved paths or semantics. Exact replacement shared memory byte/object limits, incompatible schema version after any released v7, and memory-only persistence remain separate decisions.

#### Narrow future implementation path budget amendments

| Package | Exact path | Narrow retention responsibility |
| --- | --- | --- |
| WP-01 | python/frappe_engine/models.py | Canonical projection/revision model and immutable sharing only |
| WP-01 | python/frappe_engine/index.py | Define per-source contribution and capture identity/port; full COW removal WP-04-A |
| WP-02 | python/frappe_engine/index.py | Shared bucket/view projection integration; no duplicate index |
| WP-02 | python/frappe_engine/bench_graph.py | Prepare compact contribution producers and consumer adapters, not durable migration |
| WP-02 | python/frappe_engine/schema_index.py | Share immutable records; preserve effective metadata and reverse edges |
| WP-02 | python/frappe_engine/schema_merger.py | Guarded fixture/custom projections; shared effective views; parity |
| WP-02 | python/frappe_engine/hook_index.py | Structured ordered hook contributions and provenance |
| WP-02 | python/frappe_engine/hooks_evaluator.py | Capture locators from actual source; guarded projection |
| WP-02 | python/frappe_engine/dep_inspector.py | Canonical symbols and lazy exact RHS/literal resolution |
| WP-02 | python/frappe_engine/python_source.py | Bounded shared prepared-source lifetime; no oversize cold entries |
| WP-02 | python/frappe_engine/parso_analyzer.py | Canonical symbols, compact call and binding facts |
| WP-02 | python/frappe_engine/js_analyzer.py | Compact call-reference projection and bounded prepared source |
| WP-02 | python/frappe_engine/patches.py | Approved ordered grammar; no raw text in index |
| WP-02 | python/mcp_protocol.py | Reference query and symbol consumer migration; remove independent full-analysis caches at coherent cutover; no diagnostic tool switch |
| WP-02 | python/tests/test_mcp_server.py | CR-C-T03/T08/T09 consumer parity; preserve existing tests |
| WP-02 | python/tests/test_bench_engine.py | CR-C-T01/T04/T05 projection equivalence |
| WP-04 | python/frappe_engine/bench_graph.py | Sole v7 durable row/projection and lazy slot cutover, guarded 64-source batches, transactional clear and accounting |
| WP-04 | python/frappe_engine/index.py | Publish coherent new projection and scope views atomically |
| WP-04 | python/frappe_engine/dependency_tracking.py | Typed observation/negative dependency replay; no parallel capture |
| WP-04 | python/lsp_server.py | Adapt existing slot read/old publication consumer for atomic lazy storage cutover only; final neutral transport WP-06 |
| WP-04 | python/mcp_protocol.py | Complete atomic consumer migration if staged earlier; no legacy parallel format |
| WP-04 | python/tests/test_mcp_server.py | Verify same-contract consumer equivalence across storage cutover |
| WP-04 | python/tests/test_server.py | Lazy startup and coherent storage cutover regression |
| WP-06 | python/frappe_lsp/diagnostics.py | Current proof, lazy reads, revocation and maintenance scheduling |
| WP-06 | python/lsp_server.py | Trusted clear/stats/reindex lifecycle and RPC; no eager hydration |
| WP-06 | python/mcp_protocol.py | Verify no unbounded caches at transport cutover; no new mutation tools |
| WP-06 | typescript/src/extension.ts | Register approved trusted maintenance commands |
| WP-06 | package.json | Declare exact approved maintenance IDs and labels only |
| WP-06 | typescript/test/diagnostics.test.ts | Command guards and response/maintenance tests |
| WP-07 | python/tests/diagnostics/test_performance.py | CR-C-T23/T24 and existing P22 budgets; real measurements only |

#### Approved additional acceptance cases

Retain all 1,051 prior acceptance families, all VCP cases and previously accepted obligations. Cases below have approved CR-C-T identifiers, do not overwrite any original test ID, and augment P19/P22 and existing editor/MCP regressions. Each is NOT RUN. Exact additive bindings are recorded in the current amendment; these do not authorize changes to existing assertions.

| Proposed ID | Test setup | Mandatory expected outcome |
| --- | --- | --- |
| CR-C-T01 | Cold index known Python, JS, hooks, patches, fixture and metadata samples; inspect persistent encoded records | No full raw source/tree/analysis or duplicated Python symbol representations; retained semantic projection round trips exactly; no live/candidate storage |
| CR-C-T02 | Compare old/new symbol resolution, endpoint search, completion, hover, definition and signature help including classes, methods, aliases and package imports | Same public facts/order and verified source locations; parameter kind, decorator, docstring and guest/whitelist semantics preserved |
| CR-C-T03 | Resolve module variable with large literal and raw RHS; mutate source during acquisition | Correct raw/value via exact source or honest stale/unknown result; no persistent raw RHS copy |
| CR-C-T04 | Base DocType plus ordered multiple-app Custom Fields and Property Setters, duplicates, missing/null, unknown property | Equivalent effective schema, field order, link/child graph, permissions, provenance and compressor output |
| CR-C-T05 | Non-Custom Field fixture, envelope default target, invalid JSON/partial fixture and unknown records | Preserve invalidation target census; fixture diagnostics read source; incomplete remains incomplete, not proven absence |
| CR-C-T06 | Hook target appears several times with different context keys, custom/unknown hooks, opaque value, overrides and scheduler cron | Equal current navigation locations and ordered merge behavior; exact new diagnostic evidence; no raw hooks text retained; unresolved precedence not guessed |
| CR-C-T07 | Patch registration duplicates across phases, suffixes, inline syntax, comments, live buffer edits, scaffold | Shared grammar preserves identity/order/spans; exact authorized raw text used only for guarded scaffold; no text in index; no candidate persistence |
| CR-C-T08 | MCP reference search across LARGE and v15 real corpus, repeat with/without field filter and pagination | Existing normalized result set, ordering, total count/paging preserved; use compact references when proof available; no per-path full-analysis accumulation; ambiguous cases bounded scans |
| CR-C-T09 | Field usage query with both indexed call and non-indexed textual/controller matches | Preserve existing reference matches; no falsely complete result if projection cannot cover scan; full analysis released after each required source |
| CR-C-T10 | New/changed file with same stat size/mtime; parser/registry change; denied path | Exact digest detects changed content; scoped invalidation; no unauthorized read/result; reuse syntax only with proof |
| CR-C-T11 | Change function body while exported signature unchanged; unrelated app consumers | Revalidate source itself; only proven dependent consumers, no unrelated reparses for targeted case |
| CR-C-T12 | Missing DocType/field/export resolved by new contribution; delete/rename and changed child schema | Prior negative observations recover; correct old/new graph edges and diagnostics; deleted source publication cleared |
| CR-C-T13 | Open buffer, edits, save, close, unsaved invalid JSON and delayed work | Correct live/disk lifecycle, no old data labeled current, no persisted live source, release obsolete prepared objects |
| CR-C-T14 | Large cold index and warm unchanged index with staged metadata, concurrent store mutation and interrupted read | Bounded encoded/decoded batches; coherent P19-B epoch/revision; no mixed partitions; no stale deletion census |
| CR-C-T15 | LARGE startup with populated diagnostic slots | No eager hydration of all slots or full reusable result dictionaries; lazy verification, required warm eligible hits and publication parity |
| CR-C-T16 | Slot eviction, cache disabled by I/O error, oversized record, full disk | Fresh current results with typed cache issue; no metadata eviction or stale reuse; exact aggregate rollback |
| CR-C-T17 | Reverse edge limit/unknown graph, journal gaps and dirty partition | Explicit incomplete status/withheld findings where proof unavailable; bounded reconciliation; no silent edge loss or false safety |
| CR-C-T18 | Site/app/policy changes, trust revocation, shutdown, repeated editor activity | Correct scoped invalidation; release unauthorized/obsolete cached data; no retained post-close analysis except actual active bounded capture; old worker cannot publish |
| CR-C-T19 | Clear diagnostic cache with an in-flight write, another store and existing open documents | Generation/transaction proof rejects stale resurrection; slot count/bytes exact; index and user data intact; no loss of active proof |
| CR-C-T20 | Rebuild command with open unsaved buffer, cancellation and DB busy | Existing command path reused; fresh epoch, live overlay preserved, old jobs rejected, honest failure/partial status; no source/site DB deletion |
| CR-C-T21 | Index statistics before/after slot write/clear/rebuild; unavailable RSS metric | Exact captured counts/encoded bytes/physical sizes; unknown metric explicit; no raw source or sensitive path disclosure |
| CR-C-T22 | Candidate fix that changes shared contribution, unvalidated consumer and over-budget closure | Same P19/P17 prospective rules and 64-source/8 MiB bound; no executable action without full proof; no disk/cache mutation |
| CR-C-T23 | 1,000 edit/close/restart cycles and repeated MCP searches | P22 settled RSS growth and retention limits satisfied; no unbounded maps, stale worker/action/source objects or snapshots |
| CR-C-T24 | Compare baseline and compact implementation on identical SMALL/LARGE plus real Frappe/ERPNext v15 inputs | Same authorized inventory, scope and semantic results; report per-kind bytes, db+WAL+SHM, actual memory and latency, no selective omission of partial/failing cases |

#### Performance gate (no speculative savings)

P22-C currently specifies LARGE cold index <=180 s, warm unchanged index/digest verification <=60 s, cold full validation <=600 s, warm full validation <=180 s, large engine peak RSS <=2 GiB, steady RSS after ten minutes <=1.5 GiB, settled growth <=64 MiB over 1,000 cycles; persistent diagnostic aggregate <=512 MiB; total settled DB/WAL/SHM <=2 GiB and physical peak <=3 GiB. Preserve these and all other approved P22-C/D targets, including interactive latency, pending/running bounds and eligible persisted-hit assertions. No warm hit claims for records actually reparsed.

Collect on the same local test environment, exact source and authorized scope:

- Baseline existing source (actual behavior, not an assumed full raw text store), then approved lean semantic index + lazy disk diagnostic slots. Record cold and warm runs, exact corpus hashes, process tree and build identities. Separate baseline from revised diagnostics rule outputs when semantics differ; use a same-contract candidate comparison for retention experiments.
- Per-kind row count, encoded semantic payload bytes and diagnostic bytes; actual DB/WAL/SHM settled and peak; source reads/bytes and parse counts per phase; memory of engine, workers and extension host; current vs reusable record counts; live and cold prepared-cache entries and retained source volumes; current reverse edges and old snapshot lifetime; MCP reference-search result count/paging and p95 latency.
- Preserve completeness and exact semantic output gates; no claims of speed from skipping scans or lowering coverage. Keep original accepted P22 hit-rate constraints for the persisted profile. Replacing durable slots with memory-only results would require separate mode contract and measured release thresholds; do not implement it as part of this change.

No performance measurement, test execution, dependency installation or release certification has occurred. Only the compact index and bounded/lazy memory strategy are approved. Numeric changes and optional persistence policy remain separate decisions.

#### Exact acceptance bindings

| New case | Owning package / integration gate | Exact planned test file(s) | Existing family anchors (additive) | Status |
| --- | --- | --- | --- | --- |
| CR-C-T01 | WP-02/WP-04 | python/tests/test_bench_engine.py; python/tests/diagnostics/test_cache.py | P19-T12, P19-T14, P19-T38, P22-T19 | NOT RUN |
| CR-C-T02 | WP-02 | python/tests/test_registry_python_tree_and_hooks.py; python/tests/test_static_analysis.py | P19-T22, P19-T23, P19-T26, P22-T22 | NOT RUN |
| CR-C-T03 | WP-02 | python/tests/test_mcp_server.py | P19-T03, P19-T08, P19-T10, P22-T22 | NOT RUN |
| CR-C-T04 | WP-02 | python/tests/test_bench_engine.py | P19-T19, P19-T20, P19-T21, P22-T22 | NOT RUN |
| CR-C-T05 | WP-02 | python/tests/test_bench_engine.py; python/tests/diagnostics/test_facts_json.py | P19-T17, P19-T21 | NOT RUN |
| CR-C-T06 | WP-02 | python/tests/diagnostics/test_facts_hooks.py; python/tests/test_registry_python_tree_and_hooks.py | P19-T24, P19-T26, P19-T47 | NOT RUN |
| CR-C-T07 | WP-02/WP-05/WP-06 | python/tests/diagnostics/test_facts_patches.py; python/tests/diagnostics/test_fix_cross_file.py; typescript/test/dxFeatures.test.ts | P19-T25, P19-T65, P19-T72, P20-T12 | NOT RUN |
| CR-C-T08 | WP-02/WP-07 | python/tests/test_mcp_server.py; python/tests/diagnostics/test_performance.py | P19-T14, P19-T57, P19-T76, P22-T22, P22-T29, P22-T33, P22-T39 | NOT RUN |
| CR-C-T09 | WP-02 | python/tests/test_mcp_server.py; python/tests/test_static_analysis.py | P19-T17, P19-T29, P22-T22 | NOT RUN |
| CR-C-T10 | WP-04 | python/tests/diagnostics/test_cache.py | P19-T07, P19-T10, P19-T36, P19-T39, P22-T24 | NOT RUN |
| CR-C-T11 | WP-04/WP-06 | python/tests/diagnostics/test_cache.py; python/tests/diagnostics/test_lsp_diagnostics.py | P19-T15, P19-T53, P19-T62, P22-T28 | NOT RUN |
| CR-C-T12 | WP-04/WP-06 | python/tests/diagnostics/test_cache.py; python/tests/diagnostics/test_lsp_diagnostics.py | P19-T16, P19-T20, P19-T22, P19-T49, P22-T28 | NOT RUN |
| CR-C-T13 | WP-06 | python/tests/diagnostics/test_lsp_diagnostics.py | P19-T04, P19-T05, P19-T06, P19-T52, P20-T14, P20-T17 | NOT RUN |
| CR-C-T14 | WP-04 | python/tests/diagnostics/test_cache.py; python/tests/test_bench_engine.py | P19-T14, P19-T38, P19-T48, P19-T57, P22-T23, P22-T24 | NOT RUN |
| CR-C-T15 | WP-04/WP-06/WP-07 | python/tests/diagnostics/test_cache.py; python/tests/diagnostics/test_lsp_diagnostics.py; python/tests/diagnostics/test_performance.py | P19-T32, P19-T33, P19-T57, P22-T26, P22-T38 | NOT RUN |
| CR-C-T16 | WP-04 | python/tests/diagnostics/test_cache.py | P19-T34, P19-T35, P19-T41, P19-T42, P22-T35 | NOT RUN |
| CR-C-T17 | WP-06 | python/tests/diagnostics/test_lsp_diagnostics.py | P19-T43, P19-T48, P19-T59, P19-T63, P22-T37 | NOT RUN |
| CR-C-T18 | WP-06 | python/tests/diagnostics/test_lsp_diagnostics.py | P19-T47, P19-T50, P19-T51, P19-T55, P22-T32, P22-T34 | NOT RUN |
| CR-C-T19 | WP-04/WP-06 | python/tests/diagnostics/test_cache.py; python/tests/diagnostics/test_lsp_diagnostics.py; typescript/test/diagnostics.test.ts | P19-T39, P19-T40, P19-T41, P19-T42, P22-T35 | NOT RUN |
| CR-C-T20 | WP-06 | python/tests/test_server.py; python/tests/diagnostics/test_lsp_diagnostics.py; typescript/test/diagnostics.test.ts | P19-T52, P19-T55, P20-T18 | NOT RUN |
| CR-C-T21 | WP-06/WP-07 | python/tests/test_server.py; typescript/test/diagnostics.test.ts; python/tests/diagnostics/test_performance.py | P20-T18, P22-T33, P22-T35, P22-T40 | NOT RUN |
| CR-C-T22 | WP-05 | python/tests/diagnostics/test_fix_planner.py | P19-T64, P19-T65, P19-T66, P19-T67, P19-T72, P22-T31 | NOT RUN |
| CR-C-T23 | WP-07 | python/tests/diagnostics/test_performance.py | P19-T14, P19-T51, P19-T55, P22-T33, P22-T34 | NOT RUN |
| CR-C-T24 | WP-07 | python/tests/diagnostics/test_performance.py | P22-T21, P22-T22, P22-T23, P22-T24, P22-T25, P22-T26, P22-T33, P22-T35, P22-T39, P22-T40 | NOT RUN |

#### Field-level retention register (234 entries)

| Payload kind | Field/path | Producer source | Consumer source | Approved conditional disposition | Exact contract |
| --- | --- | --- | --- | --- | --- |
| meta | cache_schema_version | python/frappe_engine/bench_graph.py:504-534 | python/frappe_engine/bench_graph.py:504-534 | KEEP | Use final lean shared schema cutover, no legacy reader; v7 if no prior v7 release, next schema otherwise (separate approval). |
| meta | analysis_fingerprint | python/frappe_engine/bench_graph.py:950-953,1088 | python/frappe_engine/bench_graph.py:985-993 | REPLACE | Use approved exact build/parser/registry/projection identity; version/role changes affect relevant rows only. |
| files row | file_path | python/frappe_engine/bench_graph.py:515-523,978-1016 | python/frappe_engine/bench_graph.py:553-560,603-614,950-1016 | KEEP | Canonical authorized locator, ownership, role and stat hints; stat alone cannot certify same contents. |
| files row | app_name | python/frappe_engine/bench_graph.py:515-523,978-1016 | python/frappe_engine/bench_graph.py:553-560,603-614,950-1016 | KEEP | Canonical authorized locator, ownership, role and stat hints; stat alone cannot certify same contents. |
| files row | file_kind | python/frappe_engine/bench_graph.py:515-523,978-1016 | python/frappe_engine/bench_graph.py:553-560,603-614,950-1016 | KEEP | Canonical authorized locator, ownership, role and stat hints; stat alone cannot certify same contents. |
| files row | mtime_ns | python/frappe_engine/bench_graph.py:515-523,978-1016 | python/frappe_engine/bench_graph.py:553-560,603-614,950-1016 | KEEP | Canonical authorized locator, ownership, role and stat hints; stat alone cannot certify same contents. |
| files row | file_size | python/frappe_engine/bench_graph.py:515-523,978-1016 | python/frappe_engine/bench_graph.py:553-560,603-614,950-1016 | KEEP | Canonical authorized locator, ownership, role and stat hints; stat alone cannot certify same contents. |
| files row | payload_json | python/frappe_engine/bench_graph.py:522,1015,1707 | python/frappe_engine/bench_graph.py:553,989,1518-1567 | COMPACT | One closed kind-specific projection, exact identity and status; no raw full source or complete parse tree. |
| files row | diagnostics_json | python/frappe_engine/bench_graph.py:529,567-574 | python/lsp_server.py:331-356,483-486,2290-2295 | KEEP BOUNDED / LAZY | Retain approved P19-B slot; do not eagerly hydrate all records. Separate optional no-persistence mode requires additional approval. |
| all content-bearing kinds | digest | python/frappe_engine/bench_graph.py:1167-1246,2214 | python/lsp_server.py:337,339; python/frappe_engine/diagnostic_cache.py:34-44; python/frappe_engine/bench_graph.py:1738,2186-2187 | KEEP / EXPAND | P19 exact byte/text digests, parse/projection identity, status and role. JS/generic currently lack digest; do not infer clean coverage. |
| doctype_json | name | python/frappe_engine/models.py:86; python/frappe_engine/bench_graph.py:640-696 | python/frappe_engine/schema_merger.py:250-267; python/frappe_engine/schema_compressor.py:75-108; python/frappe_engine/bench_graph.py:1527-1560 | KEEP | Preserve field/DocType semantics and public metadata; do not remove because not needed by a single rule. |
| doctype_json | module | python/frappe_engine/models.py:87; python/frappe_engine/bench_graph.py:640-696 | python/frappe_engine/schema_merger.py:250-267; python/frappe_engine/schema_compressor.py:75-108; python/frappe_engine/bench_graph.py:1527-1560 | KEEP | Preserve field/DocType semantics and public metadata; do not remove because not needed by a single rule. |
| doctype_json | app_name | python/frappe_engine/models.py:88; python/frappe_engine/bench_graph.py:640-696 | python/frappe_engine/bench_graph.py:1527-1560,1842-1888 | DERIVE | Derive from canonical row locator/owner, reconstruct identical public values (live overlay too). |
| doctype_json | dir_path | python/frappe_engine/models.py:89; python/frappe_engine/bench_graph.py:640-696 | python/frappe_engine/bench_graph.py:1527-1560,1842-1888 | DERIVE | Derive from canonical row locator/owner, reconstruct identical public values (live overlay too). |
| doctype_json | json_path | python/frappe_engine/models.py:90; python/frappe_engine/bench_graph.py:640-696 | python/frappe_engine/bench_graph.py:1527-1560,1842-1888 | DERIVE | Derive from canonical row locator/owner, reconstruct identical public values (live overlay too). |
| doctype_json | description | python/frappe_engine/models.py:91; python/frappe_engine/bench_graph.py:640-696 | python/frappe_engine/schema_merger.py:250-267; python/frappe_engine/schema_compressor.py:75-108; python/frappe_engine/bench_graph.py:1527-1560 | KEEP | Preserve field/DocType semantics and public metadata; do not remove because not needed by a single rule. |
| doctype_json | issingle | python/frappe_engine/models.py:92; python/frappe_engine/bench_graph.py:640-696 | python/frappe_engine/schema_merger.py:250-267; python/frappe_engine/schema_compressor.py:75-108; python/frappe_engine/bench_graph.py:1527-1560 | KEEP | Preserve field/DocType semantics and public metadata; do not remove because not needed by a single rule. |
| doctype_json | istable | python/frappe_engine/models.py:93; python/frappe_engine/bench_graph.py:640-696 | python/frappe_engine/schema_merger.py:250-267; python/frappe_engine/schema_compressor.py:75-108; python/frappe_engine/bench_graph.py:1527-1560 | KEEP | Preserve field/DocType semantics and public metadata; do not remove because not needed by a single rule. |
| doctype_json | is_submittable | python/frappe_engine/models.py:94; python/frappe_engine/bench_graph.py:640-696 | python/frappe_engine/schema_merger.py:250-267; python/frappe_engine/schema_compressor.py:75-108; python/frappe_engine/bench_graph.py:1527-1560 | KEEP | Preserve field/DocType semantics and public metadata; do not remove because not needed by a single rule. |
| doctype_json | is_tree | python/frappe_engine/models.py:95; python/frappe_engine/bench_graph.py:640-696 | python/frappe_engine/schema_merger.py:250-267; python/frappe_engine/schema_compressor.py:75-108; python/frappe_engine/bench_graph.py:1527-1560 | KEEP | Preserve field/DocType semantics and public metadata; do not remove because not needed by a single rule. |
| doctype_json | autoname | python/frappe_engine/models.py:96; python/frappe_engine/bench_graph.py:640-696 | python/frappe_engine/schema_merger.py:250-267; python/frappe_engine/schema_compressor.py:75-108; python/frappe_engine/bench_graph.py:1527-1560 | KEEP | Preserve field/DocType semantics and public metadata; do not remove because not needed by a single rule. |
| doctype_json | track_changes | python/frappe_engine/models.py:97; python/frappe_engine/bench_graph.py:640-696 | python/frappe_engine/schema_merger.py:250-267; python/frappe_engine/schema_compressor.py:75-108; python/frappe_engine/bench_graph.py:1527-1560 | KEEP | Preserve field/DocType semantics and public metadata; do not remove because not needed by a single rule. |
| doctype_json | fields | python/frappe_engine/models.py:98; python/frappe_engine/bench_graph.py:640-696 | python/frappe_engine/schema_merger.py:250-267; python/frappe_engine/schema_index.py:55-151; python/frappe_engine/schema_compressor.py:10-160 | KEEP | One canonical ordered field map; see individual DocTypeField entries. Do not keep duplicate parsed JSON. |
| doctype_json | links | python/frappe_engine/models.py:99; python/frappe_engine/bench_graph.py:640-696 | python/frappe_engine/schema_index.py:55-76; python/mcp_protocol.py:716-727 | KEEP | Preserve complete ordered link records; graph and MCP references. |
| doctype_json | actions | python/frappe_engine/models.py:100; python/frappe_engine/bench_graph.py:640-696 | python/frappe_engine/bench_graph.py:1527-1560,1842-1888 | LAZY / PROOF GATE | No concrete direct consumer outside serialization identified in reviewed core; retain until all external serialization surfaces and differential proof checked. Then exact authorized read for existing DTO if needed. |
| doctype_json | states | python/frappe_engine/models.py:101; python/frappe_engine/bench_graph.py:640-696 | python/frappe_engine/bench_graph.py:1527-1560,1842-1888 | LAZY / PROOF GATE | No concrete direct consumer outside serialization identified in reviewed core; retain until all external serialization surfaces and differential proof checked. Then exact authorized read for existing DTO if needed. |
| doctype_json | permissions | python/frappe_engine/models.py:102; python/frappe_engine/bench_graph.py:640-696 | python/frappe_engine/schema_merger.py:250-267; python/frappe_engine/schema_compressor.py:152-153; python/frappe_engine/bench_graph.py:3418 | KEEP | Preserve full existing public permission dictionaries, including unrecognized keys; lazy exact read optional only after parity. |
| report_json | name | python/frappe_engine/models.py:140; python/frappe_engine/bench_graph.py:700-721 | python/frappe_engine/bench_graph.py:1527-1560,1842-1888 | KEEP | Preserve existing value and type; no normalization changes. Share immutable record with view projections. |
| report_json | report_type | python/frappe_engine/models.py:141; python/frappe_engine/bench_graph.py:700-721 | python/frappe_engine/bench_graph.py:1527-1560,1842-1888 | KEEP | Preserve existing value and type; no normalization changes. Share immutable record with view projections. |
| report_json | module | python/frappe_engine/models.py:142; python/frappe_engine/bench_graph.py:700-721 | python/frappe_engine/bench_graph.py:1527-1560,1842-1888 | KEEP | Preserve existing value and type; no normalization changes. Share immutable record with view projections. |
| report_json | app_name | python/frappe_engine/models.py:143; python/frappe_engine/bench_graph.py:700-721 | python/frappe_engine/bench_graph.py:1527-1560,1842-1888 | DERIVE | Derive from canonical row locator/owner, reconstruct identical public values (live overlay too). |
| report_json | dir_path | python/frappe_engine/models.py:144; python/frappe_engine/bench_graph.py:700-721 | python/frappe_engine/bench_graph.py:1527-1560,1842-1888 | DERIVE | Derive from canonical row locator/owner, reconstruct identical public values (live overlay too). |
| report_json | json_path | python/frappe_engine/models.py:145; python/frappe_engine/bench_graph.py:700-721 | python/frappe_engine/bench_graph.py:1527-1560,1842-1888 | DERIVE | Derive from canonical row locator/owner, reconstruct identical public values (live overlay too). |
| report_json | is_standard | python/frappe_engine/models.py:146; python/frappe_engine/bench_graph.py:700-721 | python/frappe_engine/bench_graph.py:1527-1560,1842-1888 | KEEP | Preserve existing value and type; no normalization changes. Share immutable record with view projections. |
| doctype_json.fields[*] | fieldname | python/frappe_engine/models.py:44; python/frappe_engine/bench_graph.py:640-676 | python/frappe_engine/schema_merger.py:250-333; python/frappe_engine/schema_compressor.py:10-51; python/frappe_engine/schema_index.py:55-151 | KEEP | Keep exact normalized attribute, including defaults and metadata used by schema projection, property setters and editor queries. Preserve order, provenance and unknown completeness. |
| doctype_json.fields[*] | fieldtype | python/frappe_engine/models.py:45; python/frappe_engine/bench_graph.py:640-676 | python/frappe_engine/schema_merger.py:250-333; python/frappe_engine/schema_compressor.py:10-51; python/frappe_engine/schema_index.py:55-151 | KEEP | Keep exact normalized attribute, including defaults and metadata used by schema projection, property setters and editor queries. Preserve order, provenance and unknown completeness. |
| doctype_json.fields[*] | label | python/frappe_engine/models.py:46; python/frappe_engine/bench_graph.py:640-676 | python/frappe_engine/schema_merger.py:250-333; python/frappe_engine/schema_compressor.py:10-51; python/frappe_engine/schema_index.py:55-151 | KEEP | Keep exact normalized attribute, including defaults and metadata used by schema projection, property setters and editor queries. Preserve order, provenance and unknown completeness. |
| doctype_json.fields[*] | options | python/frappe_engine/models.py:47; python/frappe_engine/bench_graph.py:640-676 | python/frappe_engine/schema_merger.py:250-333; python/frappe_engine/schema_compressor.py:10-51; python/frappe_engine/schema_index.py:55-151 | KEEP | Keep exact normalized attribute, including defaults and metadata used by schema projection, property setters and editor queries. Preserve order, provenance and unknown completeness. |
| doctype_json.fields[*] | reqd | python/frappe_engine/models.py:48; python/frappe_engine/bench_graph.py:640-676 | python/frappe_engine/schema_merger.py:250-333; python/frappe_engine/schema_compressor.py:10-51; python/frappe_engine/schema_index.py:55-151 | KEEP | Keep exact normalized attribute, including defaults and metadata used by schema projection, property setters and editor queries. Preserve order, provenance and unknown completeness. |
| doctype_json.fields[*] | unique | python/frappe_engine/models.py:49; python/frappe_engine/bench_graph.py:640-676 | python/frappe_engine/schema_merger.py:250-333; python/frappe_engine/schema_compressor.py:10-51; python/frappe_engine/schema_index.py:55-151 | KEEP | Keep exact normalized attribute, including defaults and metadata used by schema projection, property setters and editor queries. Preserve order, provenance and unknown completeness. |
| doctype_json.fields[*] | read_only | python/frappe_engine/models.py:50; python/frappe_engine/bench_graph.py:640-676 | python/frappe_engine/schema_merger.py:250-333; python/frappe_engine/schema_compressor.py:10-51; python/frappe_engine/schema_index.py:55-151 | KEEP | Keep exact normalized attribute, including defaults and metadata used by schema projection, property setters and editor queries. Preserve order, provenance and unknown completeness. |
| doctype_json.fields[*] | hidden | python/frappe_engine/models.py:51; python/frappe_engine/bench_graph.py:640-676 | python/frappe_engine/schema_merger.py:250-333; python/frappe_engine/schema_compressor.py:10-51; python/frappe_engine/schema_index.py:55-151 | KEEP | Keep exact normalized attribute, including defaults and metadata used by schema projection, property setters and editor queries. Preserve order, provenance and unknown completeness. |
| doctype_json.fields[*] | default | python/frappe_engine/models.py:52; python/frappe_engine/bench_graph.py:640-676 | python/frappe_engine/schema_merger.py:250-333; python/frappe_engine/schema_compressor.py:10-51; python/frappe_engine/schema_index.py:55-151 | KEEP | Keep exact normalized attribute, including defaults and metadata used by schema projection, property setters and editor queries. Preserve order, provenance and unknown completeness. |
| doctype_json.fields[*] | fetch_from | python/frappe_engine/models.py:53; python/frappe_engine/bench_graph.py:640-676 | python/frappe_engine/schema_merger.py:250-333; python/frappe_engine/schema_compressor.py:10-51; python/frappe_engine/schema_index.py:55-151 | KEEP | Keep exact normalized attribute, including defaults and metadata used by schema projection, property setters and editor queries. Preserve order, provenance and unknown completeness. |
| doctype_json.fields[*] | depends_on | python/frappe_engine/models.py:54; python/frappe_engine/bench_graph.py:640-676 | python/frappe_engine/schema_merger.py:250-333; python/frappe_engine/schema_compressor.py:10-51; python/frappe_engine/schema_index.py:55-151 | KEEP | Keep exact normalized attribute, including defaults and metadata used by schema projection, property setters and editor queries. Preserve order, provenance and unknown completeness. |
| doctype_json.fields[*] | mandatory_depends_on | python/frappe_engine/models.py:55; python/frappe_engine/bench_graph.py:640-676 | python/frappe_engine/schema_merger.py:250-333; python/frappe_engine/schema_compressor.py:10-51; python/frappe_engine/schema_index.py:55-151 | KEEP | Keep exact normalized attribute, including defaults and metadata used by schema projection, property setters and editor queries. Preserve order, provenance and unknown completeness. |
| doctype_json.fields[*] | read_only_depends_on | python/frappe_engine/models.py:56; python/frappe_engine/bench_graph.py:640-676 | python/frappe_engine/schema_merger.py:250-333; python/frappe_engine/schema_compressor.py:10-51; python/frappe_engine/schema_index.py:55-151 | KEEP | Keep exact normalized attribute, including defaults and metadata used by schema projection, property setters and editor queries. Preserve order, provenance and unknown completeness. |
| doctype_json.fields[*] | in_list_view | python/frappe_engine/models.py:57; python/frappe_engine/bench_graph.py:640-676 | python/frappe_engine/schema_merger.py:250-333; python/frappe_engine/schema_compressor.py:10-51; python/frappe_engine/schema_index.py:55-151 | KEEP | Keep exact normalized attribute, including defaults and metadata used by schema projection, property setters and editor queries. Preserve order, provenance and unknown completeness. |
| doctype_json.fields[*] | in_standard_filter | python/frappe_engine/models.py:58; python/frappe_engine/bench_graph.py:640-676 | python/frappe_engine/schema_merger.py:250-333; python/frappe_engine/schema_compressor.py:10-51; python/frappe_engine/schema_index.py:55-151 | KEEP | Keep exact normalized attribute, including defaults and metadata used by schema projection, property setters and editor queries. Preserve order, provenance and unknown completeness. |
| doctype_json.fields[*] | length | python/frappe_engine/models.py:59; python/frappe_engine/bench_graph.py:640-676 | python/frappe_engine/schema_merger.py:250-333; python/frappe_engine/schema_compressor.py:10-51; python/frappe_engine/schema_index.py:55-151 | KEEP | Keep exact normalized attribute, including defaults and metadata used by schema projection, property setters and editor queries. Preserve order, provenance and unknown completeness. |
| doctype_json.fields[*] | precision | python/frappe_engine/models.py:60; python/frappe_engine/bench_graph.py:640-676 | python/frappe_engine/schema_merger.py:250-333; python/frappe_engine/schema_compressor.py:10-51; python/frappe_engine/schema_index.py:55-151 | KEEP | Keep exact normalized attribute, including defaults and metadata used by schema projection, property setters and editor queries. Preserve order, provenance and unknown completeness. |
| doctype_json.fields[*] | permlevel | python/frappe_engine/models.py:61; python/frappe_engine/bench_graph.py:640-676 | python/frappe_engine/schema_merger.py:250-333; python/frappe_engine/schema_compressor.py:10-51; python/frappe_engine/schema_index.py:55-151 | KEEP | Keep exact normalized attribute, including defaults and metadata used by schema projection, property setters and editor queries. Preserve order, provenance and unknown completeness. |
| doctype_json.fields[*] | source | python/frappe_engine/models.py:62; python/frappe_engine/bench_graph.py:640-676 | python/frappe_engine/schema_merger.py:250-333; python/frappe_engine/schema_compressor.py:10-51; python/frappe_engine/schema_index.py:55-151 | DERIVE | Base source is constant base; effective provenance derived from customization layers. |
| fixture_json/custom_json | records | python/frappe_engine/bench_graph.py:1199-1207,2197-2202 | python/frappe_engine/schema_merger.py:142-190; python/frappe_engine/schema_index.py:15-53 | PROJECT | Remove full parsed records from persistent and resident index. Keep ordered relevant Custom Field/Property Setter projection and exact target census; raw source for diagnostics and non-projected details. |
| customization envelope | doctype | python/frappe_engine/bench_graph.py:1204,2199 | python/frappe_engine/schema_merger.py:160-188; python/frappe_engine/schema_index.py:15-33 | PROJECT | Preserve envelope kind/default target and original target membership semantics. Flatten to typed entries with occurrence ordinal and effective target; retain exact old/new target sets including unclassified target hints; no arbitrary field truncation. |
| customization envelope | dt | python/frappe_engine/bench_graph.py:1204,2199 | python/frappe_engine/schema_merger.py:160-188; python/frappe_engine/schema_index.py:15-33 | PROJECT | Preserve envelope kind/default target and original target membership semantics. Flatten to typed entries with occurrence ordinal and effective target; retain exact old/new target sets including unclassified target hints; no arbitrary field truncation. |
| customization envelope | doc_type | python/frappe_engine/bench_graph.py:1204,2199 | python/frappe_engine/schema_merger.py:160-188; python/frappe_engine/schema_index.py:15-33 | PROJECT | Preserve envelope kind/default target and original target membership semantics. Flatten to typed entries with occurrence ordinal and effective target; retain exact old/new target sets including unclassified target hints; no arbitrary field truncation. |
| customization envelope | custom_fields | python/frappe_engine/bench_graph.py:1204,2199 | python/frappe_engine/schema_merger.py:160-188; python/frappe_engine/schema_index.py:15-33 | PROJECT | Preserve envelope kind/default target and original target membership semantics. Flatten to typed entries with occurrence ordinal and effective target; retain exact old/new target sets including unclassified target hints; no arbitrary field truncation. |
| customization envelope | property_setters | python/frappe_engine/bench_graph.py:1204,2199 | python/frappe_engine/schema_merger.py:160-188; python/frappe_engine/schema_index.py:15-33 | PROJECT | Preserve envelope kind/default target and original target membership semantics. Flatten to typed entries with occurrence ordinal and effective target; retain exact old/new target sets including unclassified target hints; no arbitrary field truncation. |
| customization.CustomField | fieldname | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:276-303 | KEEP PROJECTION | Copy original present key/value (missing distinct from null); retain existing coercion at merge time. |
| customization.CustomField | fieldtype | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:276-303 | KEEP PROJECTION | Copy original present key/value (missing distinct from null); retain existing coercion at merge time. |
| customization.CustomField | label | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:276-303 | KEEP PROJECTION | Copy original present key/value (missing distinct from null); retain existing coercion at merge time. |
| customization.CustomField | options | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:276-303 | KEEP PROJECTION | Copy original present key/value (missing distinct from null); retain existing coercion at merge time. |
| customization.CustomField | reqd | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:276-303 | KEEP PROJECTION | Copy original present key/value (missing distinct from null); retain existing coercion at merge time. |
| customization.CustomField | unique | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:276-303 | KEEP PROJECTION | Copy original present key/value (missing distinct from null); retain existing coercion at merge time. |
| customization.CustomField | read_only | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:276-303 | KEEP PROJECTION | Copy original present key/value (missing distinct from null); retain existing coercion at merge time. |
| customization.CustomField | hidden | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:276-303 | KEEP PROJECTION | Copy original present key/value (missing distinct from null); retain existing coercion at merge time. |
| customization.CustomField | default | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:276-303 | KEEP PROJECTION | Copy original present key/value (missing distinct from null); retain existing coercion at merge time. |
| customization.CustomField | fetch_from | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:276-303 | KEEP PROJECTION | Copy original present key/value (missing distinct from null); retain existing coercion at merge time. |
| customization.CustomField | depends_on | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:276-303 | KEEP PROJECTION | Copy original present key/value (missing distinct from null); retain existing coercion at merge time. |
| customization.CustomField | mandatory_depends_on | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:276-303 | KEEP PROJECTION | Copy original present key/value (missing distinct from null); retain existing coercion at merge time. |
| customization.CustomField | read_only_depends_on | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:276-303 | KEEP PROJECTION | Copy original present key/value (missing distinct from null); retain existing coercion at merge time. |
| customization.CustomField | in_list_view | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:276-303 | KEEP PROJECTION | Copy original present key/value (missing distinct from null); retain existing coercion at merge time. |
| customization.CustomField | in_standard_filter | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:276-303 | KEEP PROJECTION | Copy original present key/value (missing distinct from null); retain existing coercion at merge time. |
| customization.CustomField | length | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:276-303 | KEEP PROJECTION | Copy original present key/value (missing distinct from null); retain existing coercion at merge time. |
| customization.CustomField | precision | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:276-303 | KEEP PROJECTION | Copy original present key/value (missing distinct from null); retain existing coercion at merge time. |
| customization.CustomField | permlevel | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:276-303 | KEEP PROJECTION | Copy original present key/value (missing distinct from null); retain existing coercion at merge time. |
| customization.CustomField | doctype | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:163-183,304-306 | KEEP PROJECTION | Record kind, effective target and insertion position; preserve order and duplicates. |
| customization.CustomField | dt | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:163-183,304-306 | KEEP PROJECTION | Record kind, effective target and insertion position; preserve order and duplicates. |
| customization.CustomField | insert_after | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:163-183,304-306 | KEEP PROJECTION | Record kind, effective target and insertion position; preserve order and duplicates. |
| customization.PropertySetter | doctype | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:165-188,307-333 | KEEP PROJECTION | Retain original present keys/values and order, even for unsupported properties; no execution, current property allowlists apply only during merge. |
| customization.PropertySetter | doc_type | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:165-188,307-333 | KEEP PROJECTION | Retain original present keys/values and order, even for unsupported properties; no execution, current property allowlists apply only during merge. |
| customization.PropertySetter | property | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:165-188,307-333 | KEEP PROJECTION | Retain original present keys/values and order, even for unsupported properties; no execution, current property allowlists apply only during merge. |
| customization.PropertySetter | value | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:165-188,307-333 | KEEP PROJECTION | Retain original present keys/values and order, even for unsupported properties; no execution, current property allowlists apply only during merge. |
| customization.PropertySetter | field_name | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:165-188,307-333 | KEEP PROJECTION | Retain original present keys/values and order, even for unsupported properties; no execution, current property allowlists apply only during merge. |
| customization.PropertySetter | doctype_or_field | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:165-188,307-333 | KEEP PROJECTION | Retain original present keys/values and order, even for unsupported properties; no execution, current property allowlists apply only during merge. |
| customization.other keys / arbitrary records | * | python/frappe_engine/bench_graph.py:1204 | python/frappe_engine/schema_merger.py:158-188; python/frappe_engine/schema_index.py:15-33 | READ ON DEMAND | Do not retain arbitrary fixture data beyond consumed target hints. Any unproven consumer or malformed/opaque projection remains blocked, use original authorized source rather than silently drop coverage. |
| patches_txt | text | python/frappe_engine/bench_graph.py:1208-1214,2203 | python/frappe_engine/bench_graph.py:2982-2994; python/frappe_engine/diagnostic_cache.py:44; python/lsp_server.py:1889 | REPLACE | Use approved shared P11/P19 ordered patch grammar; record phase, registration identity, suffix/inline occurrence, exact spans, syntax/completeness and revision. Patch scaffold reads current raw source when preparing guarded edit. |
| python | app | python/frappe_engine/bench_graph.py:1225-1229,2658-2660,2215 | python/frappe_engine/bench_graph.py:1270-1419,1832-1833,1889-1890,2190; python/lsp_server.py:573 | DERIVE / KEEP | Derive app and display module from owner/inventory only when exact mapping proven; keep dotted module id, package ambiguity and role. |
| python | module | python/frappe_engine/bench_graph.py:1225-1229,2658-2660,2215 | python/frappe_engine/bench_graph.py:1270-1419,1832-1833,1889-1890,2190; python/lsp_server.py:573 | DERIVE / KEEP | Derive app and display module from owner/inventory only when exact mapping proven; keep dotted module id, package ambiguity and role. |
| python | mod | python/frappe_engine/bench_graph.py:1225-1229,2658-2660,2215 | python/frappe_engine/bench_graph.py:1270-1419,1832-1833,1889-1890,2190; python/lsp_server.py:573 | DERIVE / KEEP | Derive app and display module from owner/inventory only when exact mapping proven; keep dotted module id, package ambiguity and role. |
| python | fns | python/frappe_engine/bench_graph.py:2520-2610,2661-2663 | python/frappe_engine/bench_graph.py:1270-1325,2931; python/frappe_engine/schema_merger.py:204-218 | ELIMINATE DUPLICATE | Use single canonical functions/classes projection and derive tree/controller/whitelisted endpoint views; keep exact output ordering and names. No parallel serialized summaries. |
| python | cls | python/frappe_engine/bench_graph.py:2520-2610,2661-2663 | python/frappe_engine/bench_graph.py:1270-1325,2931; python/frappe_engine/schema_merger.py:204-218 | ELIMINATE DUPLICATE | Use single canonical functions/classes projection and derive tree/controller/whitelisted endpoint views; keep exact output ordering and names. No parallel serialized summaries. |
| python | wl | python/frappe_engine/bench_graph.py:2520-2610,2661-2663 | python/frappe_engine/bench_graph.py:1270-1325,2931; python/frappe_engine/schema_merger.py:204-218 | ELIMINATE DUPLICATE | Use single canonical functions/classes projection and derive tree/controller/whitelisted endpoint views; keep exact output ordering and names. No parallel serialized summaries. |
| python.fns[] | n | python/frappe_engine/bench_graph.py:2535-2570 | python/frappe_engine/bench_graph.py:1270-1325; python/frappe_engine/schema_merger.py:204-218 | DERIVE | Map from canonical FunctionSymbol fields; docstring keep or exact lazy fetch only if output/latency parity. |
| python.fns[] | q | python/frappe_engine/bench_graph.py:2535-2570 | python/frappe_engine/bench_graph.py:1270-1325; python/frappe_engine/schema_merger.py:204-218 | DERIVE | Map from canonical FunctionSymbol fields; docstring keep or exact lazy fetch only if output/latency parity. |
| python.fns[] | l | python/frappe_engine/bench_graph.py:2535-2570 | python/frappe_engine/bench_graph.py:1270-1325; python/frappe_engine/schema_merger.py:204-218 | DERIVE | Map from canonical FunctionSymbol fields; docstring keep or exact lazy fetch only if output/latency parity. |
| python.fns[] | wl | python/frappe_engine/bench_graph.py:2535-2570 | python/frappe_engine/bench_graph.py:1270-1325; python/frappe_engine/schema_merger.py:204-218 | DERIVE | Map from canonical FunctionSymbol fields; docstring keep or exact lazy fetch only if output/latency parity. |
| python.fns[] | g | python/frappe_engine/bench_graph.py:2535-2570 | python/frappe_engine/bench_graph.py:1270-1325; python/frappe_engine/schema_merger.py:204-218 | DERIVE | Map from canonical FunctionSymbol fields; docstring keep or exact lazy fetch only if output/latency parity. |
| python.fns[] | doc | python/frappe_engine/bench_graph.py:2535-2570 | python/frappe_engine/bench_graph.py:1270-1325; python/frappe_engine/schema_merger.py:204-218 | DERIVE | Map from canonical FunctionSymbol fields; docstring keep or exact lazy fetch only if output/latency parity. |
| python.fns[].p[] | n | python/frappe_engine/bench_graph.py:2522-2533 | python/frappe_engine/bench_graph.py:1284,1318; python/frappe_engine/dep_inspector.py:179-185 | DERIVE | Map ParamInfo name/annotation/default/kind; preserve VCP exact signature binding including positional-only/keyword-only facts. |
| python.fns[].p[] | a | python/frappe_engine/bench_graph.py:2522-2533 | python/frappe_engine/bench_graph.py:1284,1318; python/frappe_engine/dep_inspector.py:179-185 | DERIVE | Map ParamInfo name/annotation/default/kind; preserve VCP exact signature binding including positional-only/keyword-only facts. |
| python.fns[].p[] | df | python/frappe_engine/bench_graph.py:2522-2533 | python/frappe_engine/bench_graph.py:1284,1318; python/frappe_engine/dep_inspector.py:179-185 | DERIVE | Map ParamInfo name/annotation/default/kind; preserve VCP exact signature binding including positional-only/keyword-only facts. |
| python.fns[].p[] | k | python/frappe_engine/bench_graph.py:2522-2533 | python/frappe_engine/bench_graph.py:1284,1318; python/frappe_engine/dep_inspector.py:179-185 | DERIVE | Map ParamInfo name/annotation/default/kind; preserve VCP exact signature binding including positional-only/keyword-only facts. |
| python.cls[].m[] | n | python/frappe_engine/bench_graph.py:2535-2570 | python/frappe_engine/bench_graph.py:1270-1325; python/frappe_engine/schema_merger.py:204-218 | DERIVE | Map from canonical FunctionSymbol fields; docstring keep or exact lazy fetch only if output/latency parity. |
| python.cls[].m[] | q | python/frappe_engine/bench_graph.py:2535-2570 | python/frappe_engine/bench_graph.py:1270-1325; python/frappe_engine/schema_merger.py:204-218 | DERIVE | Map from canonical FunctionSymbol fields; docstring keep or exact lazy fetch only if output/latency parity. |
| python.cls[].m[] | l | python/frappe_engine/bench_graph.py:2535-2570 | python/frappe_engine/bench_graph.py:1270-1325; python/frappe_engine/schema_merger.py:204-218 | DERIVE | Map from canonical FunctionSymbol fields; docstring keep or exact lazy fetch only if output/latency parity. |
| python.cls[].m[] | wl | python/frappe_engine/bench_graph.py:2535-2570 | python/frappe_engine/bench_graph.py:1270-1325; python/frappe_engine/schema_merger.py:204-218 | DERIVE | Map from canonical FunctionSymbol fields; docstring keep or exact lazy fetch only if output/latency parity. |
| python.cls[].m[] | g | python/frappe_engine/bench_graph.py:2535-2570 | python/frappe_engine/bench_graph.py:1270-1325; python/frappe_engine/schema_merger.py:204-218 | DERIVE | Map from canonical FunctionSymbol fields; docstring keep or exact lazy fetch only if output/latency parity. |
| python.cls[].m[] | doc | python/frappe_engine/bench_graph.py:2535-2570 | python/frappe_engine/bench_graph.py:1270-1325; python/frappe_engine/schema_merger.py:204-218 | DERIVE | Map from canonical FunctionSymbol fields; docstring keep or exact lazy fetch only if output/latency parity. |
| python.cls[].m[].p[] | n | python/frappe_engine/bench_graph.py:2522-2533 | python/frappe_engine/bench_graph.py:1284,1318; python/frappe_engine/dep_inspector.py:179-185 | DERIVE | Map ParamInfo name/annotation/default/kind; preserve VCP exact signature binding including positional-only/keyword-only facts. |
| python.cls[].m[].p[] | a | python/frappe_engine/bench_graph.py:2522-2533 | python/frappe_engine/bench_graph.py:1284,1318; python/frappe_engine/dep_inspector.py:179-185 | DERIVE | Map ParamInfo name/annotation/default/kind; preserve VCP exact signature binding including positional-only/keyword-only facts. |
| python.cls[].m[].p[] | df | python/frappe_engine/bench_graph.py:2522-2533 | python/frappe_engine/bench_graph.py:1284,1318; python/frappe_engine/dep_inspector.py:179-185 | DERIVE | Map ParamInfo name/annotation/default/kind; preserve VCP exact signature binding including positional-only/keyword-only facts. |
| python.cls[].m[].p[] | k | python/frappe_engine/bench_graph.py:2522-2533 | python/frappe_engine/bench_graph.py:1284,1318; python/frappe_engine/dep_inspector.py:179-185 | DERIVE | Map ParamInfo name/annotation/default/kind; preserve VCP exact signature binding including positional-only/keyword-only facts. |
| python.cls[] | n | python/frappe_engine/bench_graph.py:2548-2570 | python/frappe_engine/bench_graph.py:1289-1325; python/frappe_engine/schema_merger.py:204-218 | DERIVE | Class name/line/bases/method sequence from single canonical class. |
| python.cls[] | l | python/frappe_engine/bench_graph.py:2548-2570 | python/frappe_engine/bench_graph.py:1289-1325; python/frappe_engine/schema_merger.py:204-218 | DERIVE | Class name/line/bases/method sequence from single canonical class. |
| python.cls[] | b | python/frappe_engine/bench_graph.py:2548-2570 | python/frappe_engine/bench_graph.py:1289-1325; python/frappe_engine/schema_merger.py:204-218 | DERIVE | Class name/line/bases/method sequence from single canonical class. |
| python.cls[] | m | python/frappe_engine/bench_graph.py:2548-2570 | python/frappe_engine/bench_graph.py:1289-1325; python/frappe_engine/schema_merger.py:204-218 | DERIVE | Class name/line/bases/method sequence from single canonical class. |
| python.wl[] | d | python/frappe_engine/bench_graph.py:2575-2602 | python/frappe_engine/bench_graph.py:2925-2938 | DERIVE | Filter canonical whitelisted functions/methods, derive dotted/qualified paths and fields. |
| python.wl[] | q | python/frappe_engine/bench_graph.py:2575-2602 | python/frappe_engine/bench_graph.py:2925-2938 | DERIVE | Filter canonical whitelisted functions/methods, derive dotted/qualified paths and fields. |
| python.wl[] | l | python/frappe_engine/bench_graph.py:2575-2602 | python/frappe_engine/bench_graph.py:2925-2938 | DERIVE | Filter canonical whitelisted functions/methods, derive dotted/qualified paths and fields. |
| python.wl[] | g | python/frappe_engine/bench_graph.py:2575-2602 | python/frappe_engine/bench_graph.py:2925-2938 | DERIVE | Filter canonical whitelisted functions/methods, derive dotted/qualified paths and fields. |
| python.wl[] | p | python/frappe_engine/bench_graph.py:2575-2602 | python/frappe_engine/bench_graph.py:2925-2938 | DERIVE | Filter canonical whitelisted functions/methods, derive dotted/qualified paths and fields. |
| python.wl[] | doc | python/frappe_engine/bench_graph.py:2575-2602 | python/frappe_engine/bench_graph.py:2925-2938 | DERIVE | Filter canonical whitelisted functions/methods, derive dotted/qualified paths and fields. |
| python.wl[].p[] | n | python/frappe_engine/bench_graph.py:2522-2533 | python/frappe_engine/bench_graph.py:2925-2938 | DERIVE | Same parameter record; no duplicated copy. |
| python.wl[].p[] | a | python/frappe_engine/bench_graph.py:2522-2533 | python/frappe_engine/bench_graph.py:2925-2938 | DERIVE | Same parameter record; no duplicated copy. |
| python.wl[].p[] | df | python/frappe_engine/bench_graph.py:2522-2533 | python/frappe_engine/bench_graph.py:2925-2938 | DERIVE | Same parameter record; no duplicated copy. |
| python.wl[].p[] | k | python/frappe_engine/bench_graph.py:2522-2533 | python/frappe_engine/bench_graph.py:2925-2938 | DERIVE | Same parameter record; no duplicated copy. |
| python.symbol_functions[] / symbol_classes[].methods[] | name | python/frappe_engine/models.py:317; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. |
| python.symbol_functions[] / symbol_classes[].methods[] | qualname | python/frappe_engine/models.py:318; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. |
| python.symbol_functions[] / symbol_classes[].methods[] | file_path | python/frappe_engine/models.py:319; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | DERIVE | Owner row path supplies identical file path on output. |
| python.symbol_functions[] / symbol_classes[].methods[] | line | python/frappe_engine/models.py:320; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. |
| python.symbol_functions[] / symbol_classes[].methods[] | col | python/frappe_engine/models.py:321; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. |
| python.symbol_functions[] / symbol_classes[].methods[] | end_line | python/frappe_engine/models.py:322; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. |
| python.symbol_functions[] / symbol_classes[].methods[] | end_col | python/frappe_engine/models.py:323; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. |
| python.symbol_functions[] / symbol_classes[].methods[] | params | python/frappe_engine/models.py:324; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. |
| python.symbol_functions[] / symbol_classes[].methods[] | return_annotation | python/frappe_engine/models.py:325; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. Preserve source-derived value; no shortening before public output parity. |
| python.symbol_functions[] / symbol_classes[].methods[] | docstring | python/frappe_engine/models.py:326; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. Preserve source-derived value; no shortening before public output parity. |
| python.symbol_functions[] / symbol_classes[].methods[] | decorators | python/frappe_engine/models.py:327; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. Preserve source-derived value; no shortening before public output parity. |
| python.symbol_functions[] / symbol_classes[].methods[] | is_whitelisted | python/frappe_engine/models.py:328; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. |
| python.symbol_functions[] / symbol_classes[].methods[] | allow_guest | python/frappe_engine/models.py:329; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. |
| python.symbol_functions[] / symbol_classes[].methods[] | has_syntax_error | python/frappe_engine/models.py:330; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | LAZY / PROOF GATE | Used by analysis/validation; move to prepared source only after all direct consumers use exact source, never derive negative from absence. |
| python.symbol_functions[] / symbol_classes[].methods[] | calls_db_commit | python/frappe_engine/models.py:331; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | LAZY / PROOF GATE | Used by analysis/validation; move to prepared source only after all direct consumers use exact source, never derive negative from absence. |
| python.symbol_classes[] | name | python/frappe_engine/models.py:338; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. |
| python.symbol_classes[] | file_path | python/frappe_engine/models.py:339; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | DERIVE | Owner row path supplies identical file path on output. |
| python.symbol_classes[] | line | python/frappe_engine/models.py:340; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. |
| python.symbol_classes[] | col | python/frappe_engine/models.py:341; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. |
| python.symbol_classes[] | end_line | python/frappe_engine/models.py:342; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. |
| python.symbol_classes[] | end_col | python/frappe_engine/models.py:343; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. |
| python.symbol_classes[] | bases | python/frappe_engine/models.py:344; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. |
| python.symbol_classes[] | decorators | python/frappe_engine/models.py:345; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. Preserve source-derived value; no shortening before public output parity. |
| python.symbol_classes[] | methods | python/frappe_engine/models.py:346; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. |
| python.symbol_classes[] | has_syntax_error | python/frappe_engine/models.py:347; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | LAZY / PROOF GATE | Used by analysis/validation; move to prepared source only after all direct consumers use exact source, never derive negative from absence. |
| python.canonical params[] | name | python/frappe_engine/models.py:307; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. |
| python.canonical params[] | annotation | python/frappe_engine/models.py:308; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. Preserve source-derived value; no shortening before public output parity. |
| python.canonical params[] | default | python/frappe_engine/models.py:309; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. Preserve source-derived value; no shortening before public output parity. |
| python.canonical params[] | kind | python/frappe_engine/models.py:310; python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:137-154,275-324; python/frappe_engine/bench_graph.py:1270-1325; python/mcp_protocol.py:597-604 | KEEP | One canonical semantic projection; preserve direct resolution, navigation, controller and endpoint behavior; use fresh full analysis for diagnostics. |
| python | symbol_functions | python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:127-154 | CANONICALIZE | Keep once, with closed index-only shape; use fresh analysis for full-analysis-only fields. Remove duplicate compact representations in same cutover. |
| python | symbol_classes | python/frappe_engine/bench_graph.py:2671-2672 | python/frappe_engine/dep_inspector.py:127-154 | CANONICALIZE | Keep once, with closed index-only shape; use fresh analysis for full-analysis-only fields. Remove duplicate compact representations in same cutover. |
| python | calls | python/frappe_engine/bench_graph.py:2604-2618 | python/frappe_engine/bench_graph.py:3232-3267; python/mcp_protocol.py:756-795 | KEEP | Cross-reference call summary retained; approved context and completeness guards; do not interpret bounded summary as exhaustive full text search. |
| python.calls[] | c | python/frappe_engine/bench_graph.py:2604-2618 | python/frappe_engine/bench_graph.py:3232-3267 | KEEP | Callee, DocType, field list, filter target pairs, line; preserve ordered occurrence identity and separate negative/completeness facts. |
| python.calls[] | dt | python/frappe_engine/bench_graph.py:2604-2618 | python/frappe_engine/bench_graph.py:3232-3267 | KEEP | Callee, DocType, field list, filter target pairs, line; preserve ordered occurrence identity and separate negative/completeness facts. |
| python.calls[] | f | python/frappe_engine/bench_graph.py:2604-2618 | python/frappe_engine/bench_graph.py:3232-3267 | KEEP | Callee, DocType, field list, filter target pairs, line; preserve ordered occurrence identity and separate negative/completeness facts. |
| python.calls[] | ff | python/frappe_engine/bench_graph.py:2604-2618 | python/frappe_engine/bench_graph.py:3232-3267 | KEEP | Callee, DocType, field list, filter target pairs, line; preserve ordered occurrence identity and separate negative/completeness facts. |
| python.calls[] | l | python/frappe_engine/bench_graph.py:2604-2618 | python/frappe_engine/bench_graph.py:3232-3267 | KEEP | Callee, DocType, field list, filter target pairs, line; preserve ordered occurrence identity and separate negative/completeness facts. |
| python | hooks | python/frappe_engine/bench_graph.py:2626-2667 | python/frappe_engine/hook_index.py:17-73 | KEEP | Direct access facts, wrapper definitions and callers for reverse invalidation; no full Python source. |
| python | hook_wrappers | python/frappe_engine/bench_graph.py:2626-2667 | python/frappe_engine/hook_index.py:17-73 | KEEP | Direct access facts, wrapper definitions and callers for reverse invalidation; no full Python source. |
| python | wrapper_candidates | python/frappe_engine/bench_graph.py:2626-2667 | python/frappe_engine/hook_index.py:17-73 | KEEP | Direct access facts, wrapper definitions and callers for reverse invalidation; no full Python source. |
| python.hooks[] | h | python/frappe_engine/bench_graph.py:2626-2640 | python/frappe_engine/hook_index.py:17-31 | KEEP | Preserve exposed trace fields, bounded expressions/defaults; review sensitive or oversized values using approved authorization and coverage rules. |
| python.hooks[] | l | python/frappe_engine/bench_graph.py:2626-2640 | python/frappe_engine/hook_index.py:17-31 | KEEP | Preserve exposed trace fields, bounded expressions/defaults; review sensitive or oversized values using approved authorization and coverage rules. |
| python.hooks[] | c | python/frappe_engine/bench_graph.py:2626-2640 | python/frappe_engine/hook_index.py:17-31 | KEEP | Preserve exposed trace fields, bounded expressions/defaults; review sensitive or oversized values using approved authorization and coverage rules. |
| python.hooks[] | k | python/frappe_engine/bench_graph.py:2626-2640 | python/frappe_engine/hook_index.py:17-31 | KEEP | Preserve exposed trace fields, bounded expressions/defaults; review sensitive or oversized values using approved authorization and coverage rules. |
| python.hooks[] | sym | python/frappe_engine/bench_graph.py:2626-2640 | python/frappe_engine/hook_index.py:17-31 | KEEP | Preserve exposed trace fields, bounded expressions/defaults; review sensitive or oversized values using approved authorization and coverage rules. |
| python.hooks[] | dts | python/frappe_engine/bench_graph.py:2626-2640 | python/frappe_engine/hook_index.py:17-31 | KEEP | Preserve exposed trace fields, bounded expressions/defaults; review sensitive or oversized values using approved authorization and coverage rules. |
| python.hooks[] | def | python/frappe_engine/bench_graph.py:2626-2640 | python/frappe_engine/hook_index.py:17-31 | KEEP | Preserve exposed trace fields, bounded expressions/defaults; review sensitive or oversized values using approved authorization and coverage rules. |
| python.hooks[] | typ | python/frappe_engine/bench_graph.py:2626-2640 | python/frappe_engine/hook_index.py:17-31 | KEEP | Preserve exposed trace fields, bounded expressions/defaults; review sensitive or oversized values using approved authorization and coverage rules. |
| python.hooks[] | app | python/frappe_engine/bench_graph.py:2626-2640 | python/frappe_engine/hook_index.py:17-31 | KEEP | Preserve exposed trace fields, bounded expressions/defaults; review sensitive or oversized values using approved authorization and coverage rules. |
| python.hooks[] | expr | python/frappe_engine/bench_graph.py:2626-2640 | python/frappe_engine/hook_index.py:17-31 | KEEP | Preserve exposed trace fields, bounded expressions/defaults; review sensitive or oversized values using approved authorization and coverage rules. |
| python.hook_wrappers[] | q | python/frappe_engine/bench_graph.py:2641-2649 | python/frappe_engine/hook_index.py:39-40 | KEEP | Definition qualname/index/name required; line retained for exact provenance until proven unused. |
| python.hook_wrappers[] | i | python/frappe_engine/bench_graph.py:2641-2649 | python/frappe_engine/hook_index.py:39-40 | KEEP | Definition qualname/index/name required; line retained for exact provenance until proven unused. |
| python.hook_wrappers[] | p | python/frappe_engine/bench_graph.py:2641-2649 | python/frappe_engine/hook_index.py:39-40 | KEEP | Definition qualname/index/name required; line retained for exact provenance until proven unused. |
| python.hook_wrappers[] | l | python/frappe_engine/bench_graph.py:2641-2649 | python/frappe_engine/hook_index.py:39-40 | KEEP | Definition qualname/index/name required; line retained for exact provenance until proven unused. |
| python.wrapper_candidates[] | callee | python/frappe_engine/parso_analyzer.py:1116-1123; python/frappe_engine/bench_graph.py:2650-2656 | python/frappe_engine/hook_index.py:42-73 | KEEP | Resolve relative import once, preserve positional holes and keyword mapping. Invalidate former/new callers when definition changes. |
| python.wrapper_candidates[] | pos | python/frappe_engine/parso_analyzer.py:1116-1123; python/frappe_engine/bench_graph.py:2650-2656 | python/frappe_engine/hook_index.py:42-73 | KEEP | Resolve relative import once, preserve positional holes and keyword mapping. Invalidate former/new callers when definition changes. |
| python.wrapper_candidates[] | kw | python/frappe_engine/parso_analyzer.py:1116-1123; python/frappe_engine/bench_graph.py:2650-2656 | python/frappe_engine/hook_index.py:42-73 | KEEP | Resolve relative import once, preserve positional holes and keyword mapping. Invalidate former/new callers when definition changes. |
| python.wrapper_candidates[] | line | python/frappe_engine/parso_analyzer.py:1116-1123; python/frappe_engine/bench_graph.py:2650-2656 | python/frappe_engine/hook_index.py:42-73 | KEEP | Resolve relative import once, preserve positional holes and keyword mapping. Invalidate former/new callers when definition changes. |
| python.wrapper_candidates[] | col | python/frappe_engine/parso_analyzer.py:1116-1123; python/frappe_engine/bench_graph.py:2650-2656 | python/frappe_engine/hook_index.py:42-73 | KEEP | Resolve relative import once, preserve positional holes and keyword mapping. Invalidate former/new callers when definition changes. |
| python.wrapper_candidates[] | symbol | python/frappe_engine/parso_analyzer.py:1116-1123; python/frappe_engine/bench_graph.py:2650-2656 | python/frappe_engine/hook_index.py:42-73 | KEEP | Resolve relative import once, preserve positional holes and keyword mapping. Invalidate former/new callers when definition changes. |
| python.wrapper_candidates[] | expr | python/frappe_engine/parso_analyzer.py:1116-1123; python/frappe_engine/bench_graph.py:2650-2656 | python/frappe_engine/hook_index.py:42-73 | KEEP | Resolve relative import once, preserve positional holes and keyword mapping. Invalidate former/new callers when definition changes. |
| python | has_exec | python/frappe_engine/bench_graph.py:2657,2668 | python/frappe_engine/bench_graph.py:2657,2668; python/frappe_engine/dep_inspector.py:137-154 | DERIVE | Top-level execute candidate from canonical symbols; P11 distinguishes callable/registration and syntax completeness. |
| python | imports | python/frappe_engine/bench_graph.py:2669 | python/frappe_engine/dep_inspector.py:141,199-204,327-331; python/frappe_engine/bench_graph.py:2274 | KEEP | Exact alias/re-export mappings and source identity for symbol/hook resolution. |
| python | module_vars | python/frappe_engine/bench_graph.py:2670 | python/frappe_engine/parso_analyzer.py:523-527; python/frappe_engine/dep_inspector.py:142-143,195-198,312-325 | PROJECT / LAZY | Keep variable name and definition locator; raw RHS and literal result must remain available on authorized same-revision request. No eager large RHS text/literal copies. |
| python.module_vars[] | [0] line | python/frappe_engine/parso_analyzer.py:523-527 | python/frappe_engine/dep_inspector.py:195-198,312-325 | SPLIT | Line durable; RHS and literal request-local, reconstruct from exact current capture. On stale/unavailable return honest outcome not mixed old/new fields. |
| python.module_vars[] | [1] raw RHS | python/frappe_engine/parso_analyzer.py:523-527 | python/frappe_engine/dep_inspector.py:195-198,312-325 | SPLIT | Line durable; RHS and literal request-local, reconstruct from exact current capture. On stale/unavailable return honest outcome not mixed old/new fields. |
| python.module_vars[] | [2] literal | python/frappe_engine/parso_analyzer.py:523-527 | python/frappe_engine/dep_inspector.py:195-198,312-325 | SPLIT | Line durable; RHS and literal request-local, reconstruct from exact current capture. On stale/unavailable return honest outcome not mixed old/new fields. |
| hooks | module | python/frappe_engine/bench_graph.py:2164-2178 | python/frappe_engine/hook_index.py:34-38; python/frappe_engine/hooks_evaluator.py:915-1038; python/frappe_engine/bench_graph.py:991 | KEEP / PROJECT | Retain static values, ordered tracked contributions and opaque provenance; version included in projection identity. Preserve untracked hook registrations visible in current trace. |
| hooks | app_version | python/frappe_engine/bench_graph.py:2164-2178 | python/frappe_engine/hook_index.py:34-38; python/frappe_engine/hooks_evaluator.py:915-1038; python/frappe_engine/bench_graph.py:991 | KEEP / PROJECT | Retain static values, ordered tracked contributions and opaque provenance; version included in projection identity. Preserve untracked hook registrations visible in current trace. |
| hooks | hook_usages | python/frappe_engine/bench_graph.py:2164-2178 | python/frappe_engine/hook_index.py:34-38; python/frappe_engine/hooks_evaluator.py:915-1038; python/frappe_engine/bench_graph.py:991 | KEEP / PROJECT | Retain static values, ordered tracked contributions and opaque provenance; version included in projection identity. Preserve untracked hook registrations visible in current trace. |
| hooks | hook_values | python/frappe_engine/bench_graph.py:2164-2178 | python/frappe_engine/hook_index.py:34-38; python/frappe_engine/hooks_evaluator.py:915-1038; python/frappe_engine/bench_graph.py:991 | KEEP / PROJECT | Retain static values, ordered tracked contributions and opaque provenance; version included in projection identity. Preserve untracked hook registrations visible in current trace. |
| hooks | opaque_hooks | python/frappe_engine/bench_graph.py:2164-2178 | python/frappe_engine/hook_index.py:34-38; python/frappe_engine/hooks_evaluator.py:915-1038; python/frappe_engine/bench_graph.py:991 | KEEP / PROJECT | Retain static values, ordered tracked contributions and opaque provenance; version included in projection identity. Preserve untracked hook registrations visible in current trace. |
| hooks | text | python/frappe_engine/bench_graph.py:2177 | python/frappe_engine/hooks_evaluator.py:918,941,961,984,1012,1018,1034; python/frappe_engine/bench_graph.py:2187 | REPLACE | At same source acquisition materialize exact per-registration locator using existing line helper (or approved P04 provenance). Merge uses stored locator instead of rescanning raw source. Preserve context key, target and occurrence, provenance/unknown; no source-wide text retained. |
| hooks.hook_usages[] | h | python/frappe_engine/bench_graph.py:181-188 | python/frappe_engine/hook_index.py:34-38 | KEEP | Preserve current displayed lists (currently bounded 20/15); do not use truncated display as authoritative complete diagnostic facts. |
| hooks.hook_usages[] | l | python/frappe_engine/bench_graph.py:181-188 | python/frappe_engine/hook_index.py:34-38 | KEEP | Preserve current displayed lists (currently bounded 20/15); do not use truncated display as authoritative complete diagnostic facts. |
| hooks.hook_usages[] | dts | python/frappe_engine/bench_graph.py:181-188 | python/frappe_engine/hook_index.py:34-38 | KEEP | Preserve current displayed lists (currently bounded 20/15); do not use truncated display as authoritative complete diagnostic facts. |
| hooks.hook_usages[] | t | python/frappe_engine/bench_graph.py:181-188 | python/frappe_engine/hook_index.py:34-38 | KEEP | Preserve current displayed lists (currently bounded 20/15); do not use truncated display as authoritative complete diagnostic facts. |
| hooks.opaque_hooks[] | app_name | python/frappe_engine/models.py:553; python/frappe_engine/bench_graph.py:2176 | python/frappe_engine/hooks_evaluator.py:922; python/mcp_protocol.py:580-582 | KEEP / DERIVE | Retain opaque status and exact source provenance; derive path/app from row only when equal; raw expression is not full source. |
| hooks.opaque_hooks[] | hook_name | python/frappe_engine/models.py:554; python/frappe_engine/bench_graph.py:2176 | python/frappe_engine/hooks_evaluator.py:922; python/mcp_protocol.py:580-582 | KEEP / DERIVE | Retain opaque status and exact source provenance; derive path/app from row only when equal; raw expression is not full source. |
| hooks.opaque_hooks[] | file_path | python/frappe_engine/models.py:555; python/frappe_engine/bench_graph.py:2176 | python/frappe_engine/hooks_evaluator.py:922; python/mcp_protocol.py:580-582 | KEEP / DERIVE | Retain opaque status and exact source provenance; derive path/app from row only when equal; raw expression is not full source. |
| hooks.opaque_hooks[] | line | python/frappe_engine/models.py:556; python/frappe_engine/bench_graph.py:2176 | python/frappe_engine/hooks_evaluator.py:922; python/mcp_protocol.py:580-582 | KEEP / DERIVE | Retain opaque status and exact source provenance; derive path/app from row only when equal; raw expression is not full source. |
| hooks.opaque_hooks[] | raw_expr | python/frappe_engine/models.py:557; python/frappe_engine/bench_graph.py:2176 | python/frappe_engine/hooks_evaluator.py:922; python/mcp_protocol.py:580-582 | KEEP / DERIVE | Retain opaque status and exact source provenance; derive path/app from row only when equal; raw expression is not full source. |
| hooks.hook_values | * (dynamic hook names) | python/frappe_engine/bench_graph.py:2149-2177 | python/frappe_engine/hooks_evaluator.py:919-1038; python/frappe_engine/hook_index.py:34-38 | CONDITIONAL PROJECT | Keep existing tracked values and unknown registration names/provenance. Before dropping any untracked full value verify user-facing trace consumers and registry changes; unknown/custom values may be read on demand from exact revision. |
| js | module | python/frappe_engine/bench_graph.py:1233-1236 | python/frappe_engine/bench_graph.py:1353-1365,1925; python/mcp_protocol.py:786-795 | KEEP / DERIVE | Keep asset identity; derive display/module when exact; no whole JS source in index. Preserve JS call-site queries via bounded on-demand analysis or proven compact reference summary. |
| js | rel_path | python/frappe_engine/bench_graph.py:1233-1236 | python/frappe_engine/bench_graph.py:1353-1365,1925; python/mcp_protocol.py:786-795 | KEEP / DERIVE | Keep asset identity; derive display/module when exact; no whole JS source in index. Preserve JS call-site queries via bounded on-demand analysis or proven compact reference summary. |
| json | module | python/frappe_engine/bench_graph.py:1249 | python/frappe_engine/bench_graph.py:2190; python/lsp_server.py:467-483 | KEEP / DERIVE | Inventory-only currently; exact source identity and explicit coverage; read on demand for applicable feature. No full text payload. |
| report_sql | module | python/frappe_engine/bench_graph.py:1249 | python/frappe_engine/bench_graph.py:2190; python/lsp_server.py:467-483 | KEEP / DERIVE | Inventory-only currently; exact source identity and explicit coverage; read on demand for applicable feature. No full text payload. |
| workspace_python | module | python/frappe_engine/bench_graph.py:1249 | python/frappe_engine/bench_graph.py:2190; python/lsp_server.py:467-483 | KEEP / DERIVE | Inventory-only currently; exact source identity and explicit coverage; read on demand for applicable feature. No full text payload. |
| workspace_js | module | python/frappe_engine/bench_graph.py:1249 | python/frappe_engine/bench_graph.py:2190; python/lsp_server.py:467-483 | KEEP / DERIVE | Inventory-only currently; exact source identity and explicit coverage; read on demand for applicable feature. No full text payload. |
| baseline diagnostics record | version | python/lsp_server.py:350-356 | python/lsp_server.py:331-342,2290-2295 | SUPERSEDE | Use approved P19 neutral record codec (not legacy). Fetch eligible record lazily by canonical path; no wholesale load on startup. |
| baseline diagnostics record | digest | python/lsp_server.py:350-356 | python/lsp_server.py:331-342,2290-2295 | SUPERSEDE | Use approved P19 neutral record codec (not legacy). Fetch eligible record lazily by canonical path; no wholesale load on startup. |
| baseline diagnostics record | scope | python/lsp_server.py:350-356 | python/lsp_server.py:331-342,2290-2295 | SUPERSEDE | Use approved P19 neutral record codec (not legacy). Fetch eligible record lazily by canonical path; no wholesale load on startup. |
| baseline diagnostics record | items | python/lsp_server.py:350-356 | python/lsp_server.py:331-342,2290-2295 | SUPERSEDE | Use approved P19 neutral record codec (not legacy). Fetch eligible record lazily by canonical path; no wholesale load on startup. |
| baseline diagnostics record | inputs | python/lsp_server.py:350-356 | python/lsp_server.py:331-342,2290-2295 | SUPERSEDE | Use approved P19 neutral record codec (not legacy). Fetch eligible record lazily by canonical path; no wholesale load on startup. |
| baseline diagnostics.items[] | rule_id | python/frappe_engine/models.py:647; python/lsp_server.py:352 | python/lsp_server.py:281-300,342 | SUPERSEDE | Approved neutral findings/coverage/evidence with exact range mapping; ephemeral action references not persisted. |
| baseline diagnostics.items[] | severity | python/frappe_engine/models.py:648; python/lsp_server.py:352 | python/lsp_server.py:281-300,342 | SUPERSEDE | Approved neutral findings/coverage/evidence with exact range mapping; ephemeral action references not persisted. |
| baseline diagnostics.items[] | file | python/frappe_engine/models.py:649; python/lsp_server.py:352 | python/lsp_server.py:281-300,342 | SUPERSEDE | Approved neutral findings/coverage/evidence with exact range mapping; ephemeral action references not persisted. |
| baseline diagnostics.items[] | line | python/frappe_engine/models.py:650; python/lsp_server.py:352 | python/lsp_server.py:281-300,342 | SUPERSEDE | Approved neutral findings/coverage/evidence with exact range mapping; ephemeral action references not persisted. |
| baseline diagnostics.items[] | col | python/frappe_engine/models.py:651; python/lsp_server.py:352 | python/lsp_server.py:281-300,342 | SUPERSEDE | Approved neutral findings/coverage/evidence with exact range mapping; ephemeral action references not persisted. |
| baseline diagnostics.items[] | end_line | python/frappe_engine/models.py:652; python/lsp_server.py:352 | python/lsp_server.py:281-300,342 | SUPERSEDE | Approved neutral findings/coverage/evidence with exact range mapping; ephemeral action references not persisted. |
| baseline diagnostics.items[] | end_col | python/frappe_engine/models.py:653; python/lsp_server.py:352 | python/lsp_server.py:281-300,342 | SUPERSEDE | Approved neutral findings/coverage/evidence with exact range mapping; ephemeral action references not persisted. |
| baseline diagnostics.items[] | message | python/frappe_engine/models.py:654; python/lsp_server.py:352 | python/lsp_server.py:281-300,342 | SUPERSEDE | Approved neutral findings/coverage/evidence with exact range mapping; ephemeral action references not persisted. |
| baseline diagnostics.items[] | suggested_fix | python/frappe_engine/models.py:655; python/lsp_server.py:352 | python/lsp_server.py:281-300,342 | SUPERSEDE | Approved neutral findings/coverage/evidence with exact range mapping; ephemeral action references not persisted. |
| baseline diagnostics.inputs[] | [0] kind | python/lsp_server.py:354-355 | python/frappe_engine/diagnostic_cache.py:28-50; python/lsp_server.py:312-342 | SUPERSEDE | P19 typed observations with state/reason/signature; preserve positive and proven negative lookup closure. Patch signature no raw text. |
| baseline diagnostics.inputs[] | [1] name | python/lsp_server.py:354-355 | python/frappe_engine/diagnostic_cache.py:28-50; python/lsp_server.py:312-342 | SUPERSEDE | P19 typed observations with state/reason/signature; preserve positive and proven negative lookup closure. Patch signature no raw text. |
| baseline diagnostics.inputs[] | [2] value | python/lsp_server.py:354-355 | python/frappe_engine/diagnostic_cache.py:28-50; python/lsp_server.py:312-342 | SUPERSEDE | P19 typed observations with state/reason/signature; preserve positive and proven negative lookup closure. Patch signature no raw text. |

#### Source hash receipts (20)

| Source | SHA-256 | Bytes |
| --- | --- | --- |
| package.json | 0639822175d4db4ae56d07c97e8fd07c102336d29828cf6133100f3cac21245b | 19294 |
| python/frappe_engine/bench_graph.py | 2a348b03b1d67ff98da4518057812d50ee4b037541938f0146041409f024657e | 150641 |
| python/frappe_engine/dep_inspector.py | f6ac0c67584cb59024ede37205ea19c262674abc79f01ac1f191c7759dfb8731 | 16747 |
| python/frappe_engine/diagnostic_cache.py | cff304a6958ccff62787a69172cac47f7d425922455e11a48b7c2e9432b557b1 | 1659 |
| python/frappe_engine/hook_index.py | 820e1cac74bb7e8722f54e052a30aa32addb4bece199fca8533344625594b778 | 7923 |
| python/frappe_engine/hooks_evaluator.py | 208322e2710bf5de4ae9d8b416330d5d38be307ba212fdbd5438b640b7403be8 | 42693 |
| python/frappe_engine/index.py | a7e51b51c7a8b8a0fd47cfce32398eace8f5d18fcf2eb6176f2d1040bd67b6ff | 4759 |
| python/frappe_engine/js_analyzer.py | 3f41a5ade97b5067f0d2f447b03acaae8f1dc54910e2862f40e4483a414daa66 | 37403 |
| python/frappe_engine/models.py | d8ced9e35ee34c8f3369a5fc6939a63d6c2cb620290141e88f611e11befa2912 | 20446 |
| python/frappe_engine/parso_analyzer.py | abba676364953a77457aa2488db718c2e92106df556f5041ccbe5fc4d2affcda | 73094 |
| python/frappe_engine/python_source.py | feb392e32a65789208d6a0332f3617004e073cf42cc4bc1a9620790406ce0653 | 12831 |
| python/frappe_engine/schema_compressor.py | 748898b0c636bd8d0e1fe95060c28be5168804c292ded608e26d1aed1fae17dd | 5364 |
| python/frappe_engine/schema_index.py | a7f649fab9a8696a0664bb830c7b8255854197ea808900fed3201d040eefe2a6 | 7597 |
| python/frappe_engine/schema_merger.py | ac2b9103209868ea79e2e79fc85e76f680edcd62a8300ab42e69c93c6a755c5e | 17908 |
| python/lsp_server.py | b889728cdd2a288cb440f7024605247bf65a956f6a2ff1cf8440817503515809 | 101002 |
| python/mcp_protocol.py | d2f2113f66dd5ff1b7cfa58f44b1241ea82108adbcbe24696fa20d70b9e756b3 | 48298 |
| python/tests/test_bench_engine.py | 86b2a6af89e742712341a15972e0cbf36113f42330aa019942103e450bf57472 | 39638 |
| python/tests/test_server.py | 7ce58ac769ba61274875b31cabca6d325c905b7dc8cc02da4f76e1f9ad35ebee | 28934 |
| typescript/src/extension.ts | 7856bfa3cdc7a698ddf7d9747d408f29b9bfeaa7ab4f186bcf53255ab6cd8676 | 52065 |
| typescript/src/views/ai_mcp_webview.ts | 5e66c95c1b4830f410499698def1ca2b4677046ed73b5aad9c186e41bf264d2e | 12501 |

#### Source access census (128 exact lines)

| Source | Line | Scope | Exact line |
| --- | --- | --- | --- |
| python/frappe_engine/bench_graph.py | 561 | production | def load_file_diagnostics(self) -> dict[str, str]: |
| python/frappe_engine/bench_graph.py | 567 | production | def save_file_diagnostics(self, entries) -> None: |
| python/frappe_engine/bench_graph.py | 856 | production | self._live_contributions: dict[str, tuple[str, str, dict[str, Any]]] = {} |
| python/frappe_engine/bench_graph.py | 974 | production | payload_by_path: dict[str, tuple[str, str, dict[str, Any]]] = {} |
| python/frappe_engine/bench_graph.py | 993 | production | payload_by_path[fpath] = (app_name, fkind, payload) |
| python/frappe_engine/bench_graph.py | 1002 | production | payload = self._parse_file_payload( |
| python/frappe_engine/bench_graph.py | 1017 | production | payload_by_path[fpath] = (app_name, fkind, payload) |
| python/frappe_engine/bench_graph.py | 1035 | production | discovery, module_lookups, {path: payload_by_path[path] for path in early_paths}, |
| python/frappe_engine/bench_graph.py | 1071 | production | missing_pending = [entry for entry in missing if entry[0] not in payload_by_path] |
| python/frappe_engine/bench_graph.py | 1080 | production | payload_by_path = {path: payload_by_path[path] for path in disk_entries} |
| python/frappe_engine/bench_graph.py | 1136 | production | base_snap = self._build_snapshot(discovery, module_lookups, payload_by_path) |
| python/frappe_engine/bench_graph.py | 1139 | production | self._live_contributions.clear() |
| python/frappe_engine/bench_graph.py | 1154 | production | def _parse_file_payload( |
| python/frappe_engine/bench_graph.py | 1224 | production | live = self._live_contributions.get(fpath) |
| python/frappe_engine/bench_graph.py | 1227 | production | summary = self._summarize_python_text(text, fpath, app_name, paths_map, ver) |
| python/frappe_engine/bench_graph.py | 1246 | production | return self._hooks_payload(text, fpath, app_name, app_ver, ver, module_name) |
| python/frappe_engine/bench_graph.py | 1330 | production | file_payloads: dict[str, dict[str, Any]], |
| python/frappe_engine/bench_graph.py | 1353 | production | payload = file_payloads.get(fpath) or {} |
| python/frappe_engine/bench_graph.py | 1498 | production | payload_by_path: dict[str, tuple[str, str, dict[str, Any]]], |
| python/frappe_engine/bench_graph.py | 1518 | production | file_payloads: dict[str, dict[str, Any]] = {} |
| python/frappe_engine/bench_graph.py | 1520 | production | for fpath, (app_name, fkind, payload) in payload_by_path.items(): |
| python/frappe_engine/bench_graph.py | 1522 | production | file_payloads[fpath] = payload |
| python/frappe_engine/bench_graph.py | 1560 | production | python_tree, python_modules, app_assets = self._build_python_tree_and_assets(discovery, file_index, file_payloads) |
| python/frappe_engine/bench_graph.py | 1567 | production | file_payloads=file_payloads, |
| python/frappe_engine/bench_graph.py | 1620 | production | if before.file_payloads.get(path) != after.file_payloads.get(path)) |
| python/frappe_engine/bench_graph.py | 1697 | production | payload = self._parse_file_payload( |
| python/frappe_engine/bench_graph.py | 1705 | production | previous_payload=snap.file_payloads.get(p) if snap.file_index.get(p) == (matched_app, fkind) else None, |
| python/frappe_engine/bench_graph.py | 1726 | production | or snap.file_payloads.get(path) is not parsed_updates[path][2]) |
| python/frappe_engine/bench_graph.py | 1739 | production | self._live_contributions.pop(path, None) |
| python/frappe_engine/bench_graph.py | 1766 | production | or snap.file_payloads.get(path) is not parsed_updates[path][2] |
| python/frappe_engine/bench_graph.py | 1774 | production | file_payloads = snap.file_payloads.copy() |
| python/frappe_engine/bench_graph.py | 1828 | production | old_payload = file_payloads.pop(fpath, None) or {} |
| python/frappe_engine/bench_graph.py | 1870 | production | file_payloads[p] = payload |
| python/frappe_engine/bench_graph.py | 1925 | production | previous.discard(snap.file_payloads.get(path, {}).get("rel_path")) |
| python/frappe_engine/bench_graph.py | 1944 | production | file_index=file_index, file_payloads=file_payloads, python_tree=python_tree, |
| python/frappe_engine/bench_graph.py | 2036 | production | def load_file_diagnostics(self) -> dict[str, str]: |
| python/frappe_engine/bench_graph.py | 2038 | production | return self._cache.load_file_diagnostics() if self._cache else {} |
| python/frappe_engine/bench_graph.py | 2040 | production | def save_file_diagnostics(self, entries) -> None: |
| python/frappe_engine/bench_graph.py | 2043 | production | self._cache.save_file_diagnostics(entries) |
| python/frappe_engine/bench_graph.py | 2086 | production | old = self._live_contributions.get(norm) |
| python/frappe_engine/bench_graph.py | 2088 | production | if old != self._live_contributions.get(norm) or fkind in ("fixture_json", "custom_json", "hooks"): |
| python/frappe_engine/bench_graph.py | 2110 | production | old = self._live_contributions.pop(norm, None) |
| python/frappe_engine/bench_graph.py | 2164 | production | def _hooks_payload(self, text, path, app, version, py_version, module): |
| python/frappe_engine/bench_graph.py | 2183 | production | old = self._live_contributions.pop(path, None) |
| python/frappe_engine/bench_graph.py | 2186 | production | disk = snap.file_payloads.get(path, {}) |
| python/frappe_engine/bench_graph.py | 2194 | production | payload = self._summarize_python_text(text, path, app, disc.app_paths, disc.python_version) |
| python/frappe_engine/bench_graph.py | 2196 | production | payload = self._hooks_payload(text, path, app, disc.app_versions.get(app), disc.python_version, module) |
| python/frappe_engine/bench_graph.py | 2208 | production | self._live_contributions[path] = old |
| python/frappe_engine/bench_graph.py | 2216 | production | self._live_contributions[path] = (app, kind, payload) |
| python/frappe_engine/bench_graph.py | 2227 | production | contributions = {path: FileHooks.from_payload(path, app, app_kinds[app], snapshot.file_payloads[path]) |
| python/frappe_engine/bench_graph.py | 2229 | production | if self._has_hook_contribution(kind, snapshot.file_payloads[path])} |
| python/frappe_engine/bench_graph.py | 2237 | production | file_index=SnapshotMap(snapshot.file_index), file_payloads=SnapshotMap(snapshot.file_payloads), |
| python/frappe_engine/bench_graph.py | 2240 | production | endpoints_by_file={path: self._file_endpoints(path, app, snapshot.file_payloads[path]) |
| python/frappe_engine/bench_graph.py | 2242 | production | if kind == "python" and snapshot.file_payloads[path].get("wl")}, |
| python/frappe_engine/bench_graph.py | 2255 | production | from .hooks_evaluator import merge_indexed_hooks |
| python/frappe_engine/bench_graph.py | 2257 | production | merged = merge_indexed_hooks(snapshot, self._registry) |
| python/frappe_engine/bench_graph.py | 2273 | production | payload = snapshot.file_payloads.get(node.file_path, {}) if node else {} |
| python/frappe_engine/bench_graph.py | 2304 | production | payload = snapshot.file_payloads.get(os.path.normcase(os.path.join(app.path, name, "hooks.py")), {}) |
| python/frappe_engine/bench_graph.py | 2332 | production | active = self._live_contributions |
| python/frappe_engine/bench_graph.py | 2353 | production | if path in self._live_contributions: |
| python/frappe_engine/bench_graph.py | 2354 | production | records[path] = self._live_contributions[path] |
| python/frappe_engine/bench_graph.py | 2356 | production | records[path] = (*meta, self._snapshot.file_payloads[path]) |
| python/frappe_engine/bench_graph.py | 2400 | production | records = {path: (*meta, snap.file_payloads.get(path, {})) |
| python/frappe_engine/bench_graph.py | 2539 | production | def _summarize_python_text( |
| python/frappe_engine/bench_graph.py | 2938 | production | for item in cls._file_endpoints(path, app, snapshot.file_payloads[path]) |
| python/frappe_engine/bench_graph.py | 2982 | production | text = snap.file_payloads.get(os.path.normcase(patches_path), {}).get("text", "") |
| python/frappe_engine/bench_graph.py | 3232 | production | entry = snap.file_payloads.get(fpath) |
| python/frappe_engine/bench_graph.py | 3442 | production | payload = engine._parse_file_payload( |
| python/frappe_engine/dep_inspector.py | 127 | production | payload = snap.file_payloads.get(path, {}) |
| python/frappe_engine/dep_inspector.py | 129 | production | return self._deserialize_analysis(path, payload) |
| python/frappe_engine/dep_inspector.py | 137 | production | def _deserialize_analysis(file_path: str, raw: dict[str, Any]): |
| python/frappe_engine/dep_inspector.py | 194 | production | payload = snap.file_payloads.get(module.file_path, {}) |
| python/frappe_engine/diagnostic_cache.py | 34 | production | return snapshot.file_payloads.get(node.file_path, {}).get("digest") if node else None |
| python/frappe_engine/diagnostic_cache.py | 38 | production | return snapshot.file_payloads.get(name, {}).get("digest") |
| python/frappe_engine/diagnostic_cache.py | 44 | production | return snapshot.file_payloads.get(path, {}).get("text") |
| python/frappe_engine/hooks_evaluator.py | 903 | production | return merge_indexed_hooks(snapshot, engine.get_registry()) |
| python/frappe_engine/hooks_evaluator.py | 906 | production | def merge_indexed_hooks(snapshot, reg: VersionedRegistry) -> MergedHooks: |
| python/frappe_engine/hooks_evaluator.py | 915 | production | payload = snapshot.file_payloads.get(os.path.normcase(hooks_path), {}) |
| python/frappe_engine/js_analyzer.py | 733 | production | def _cached_scan(code: str, file_path: str, version: str \| None) -> JSScan: |
| python/frappe_engine/js_analyzer.py | 748 | production | return _cached_scan(code, file_path, reg.requested_version) |
| python/frappe_engine/models.py | 230 | production | file_payloads: dict[str, dict[str, Any]] = field(default_factory=dict) |
| python/frappe_engine/schema_index.py | 14 | production | def customization_targets(payload): |
| python/frappe_engine/schema_index.py | 42 | production | payload = snapshot.file_payloads[path] |
| python/frappe_engine/schema_index.py | 46 | production | names.update(customization_targets(payload)) |
| python/frappe_engine/schema_index.py | 48 | production | adjacent = snapshot.file_payloads.get(os.path.splitext(path)[0] + ".json", {}) |
| python/frappe_engine/schema_merger.py | 158 | production | raw = snap.file_payloads.get(fpath, {}).get("records") |
| python/frappe_engine/schema_merger.py | 204 | production | payload = self.engine.get_snapshot().file_payloads.get(os.path.normcase(py_path), {}) |
| python/frappe_engine/schema_merger.py | 410 | production | dt = snap.doctypes.get(snap.file_payloads.get(json_path, {}).get("name")) |
| python/frappe_engine/schema_merger.py | 417 | production | module = snap.file_payloads.get(path, {}).get("mod") or self.engine.infer_dotted_module( |
| python/lsp_server.py | 128 | production | _DISK_DIAGNOSTICS: dict[str, dict[str, Any]] = {} |
| python/lsp_server.py | 129 | production | _DIAGNOSTIC_DEPENDENTS: dict[tuple[str, str], set[str]] = {} |
| python/lsp_server.py | 313 | production | old = _DISK_DIAGNOSTICS.pop(path, None) |
| python/lsp_server.py | 317 | production | paths = _DIAGNOSTIC_DEPENDENTS.get(key) |
| python/lsp_server.py | 321 | production | _DIAGNOSTIC_DEPENDENTS.pop(key, None) |
| python/lsp_server.py | 326 | production | _DISK_DIAGNOSTICS[path] = entry |
| python/lsp_server.py | 328 | production | _DIAGNOSTIC_DEPENDENTS.setdefault((kind, name), set()).add(path) |
| python/lsp_server.py | 337 | production | digest = snapshot.file_payloads.get(key, {}).get("digest") |
| python/lsp_server.py | 381 | production | payload = engine.get_snapshot().file_payloads.get(key) |
| python/lsp_server.py | 383 | production | _editor_request, _compute_diagnostics, fs_path, doc, _DISK_DIAGNOSTICS.get(key), |
| python/lsp_server.py | 386 | production | and engine.get_snapshot().file_payloads.get(key) is payload |
| python/lsp_server.py | 483 | production | await asyncio.to_thread(engine.save_file_diagnostics, writes) |
| python/lsp_server.py | 486 | production | await asyncio.to_thread(engine.save_file_diagnostics, writes) |
| python/lsp_server.py | 573 | production | module = view.file_payloads.get(path, {}).get("mod") |
| python/lsp_server.py | 581 | production | disk.update(_DIAGNOSTIC_DEPENDENTS.get(key, ())) |
| python/lsp_server.py | 639 | production | if before.file_payloads.get(key) is not after.file_payloads.get(key): |
| python/lsp_server.py | 1889 | production | existing_text = snap.file_payloads.get(key, {}).get("text", "") |
| python/lsp_server.py | 2288 | production | _DISK_DIAGNOSTICS.clear() |
| python/lsp_server.py | 2289 | production | _DIAGNOSTIC_DEPENDENTS.clear() |
| python/lsp_server.py | 2290 | production | for path, record in (await asyncio.to_thread(FRAPPE_PARSER.engine.load_file_diagnostics)).items(): |
| python/mcp_protocol.py | 118 | production | self._py_index_cache: dict[str, tuple[tuple[Any, ...], Any, str \| None]] = {} |
| python/mcp_protocol.py | 119 | production | self._js_index_cache: dict[str, tuple[tuple[Any, ...], Any]] = {} |
| python/mcp_protocol.py | 169 | production | cached = self._py_index_cache.get(fpath) |
| python/mcp_protocol.py | 175 | production | self._py_index_cache[fpath] = (full_sig, analysis, mod_dotted) |
| python/mcp_protocol.py | 186 | production | cached = self._js_index_cache.get(fpath) |
| python/mcp_protocol.py | 191 | production | self._js_index_cache[fpath] = (sig, analysis) |
| python/mcp_protocol.py | 759 | production | for stale_path in [p for p in self._py_index_cache if p not in snap.file_index]: |
| python/mcp_protocol.py | 760 | production | self._py_index_cache.pop(stale_path, None) |
| python/mcp_protocol.py | 761 | production | for stale_path in [p for p in self._js_index_cache if p not in snap.file_index]: |
| python/mcp_protocol.py | 762 | production | self._js_index_cache.pop(stale_path, None) |
| python/tests/test_bench_engine.py | 425 | test | with patch.object(engine, "_parse_file_payload", side_effect=AssertionError("unexpected parse")): |
| python/tests/test_bench_engine.py | 513 | test | patch.object(engine, "_parse_file_payload", wraps=engine._parse_file_payload) |
| python/tests/test_bench_engine.py | 560 | test | engine.save_file_diagnostics([(json.dumps(record), path, *record["version"])]) |
| python/tests/test_bench_engine.py | 561 | test | cached = json.loads(engine.load_file_diagnostics()[path]) |
| python/tests/test_bench_engine.py | 601 | test | engine.save_file_diagnostics([(json.dumps(legacy), path, *version)]) |
| python/tests/test_bench_engine.py | 602 | test | cached = json.loads(engine.load_file_diagnostics()[path]) |
| python/tests/test_bench_engine.py | 656 | test | engine, "_parse_file_payload", wraps=engine._parse_file_payload |
| python/tests/test_server.py | 103 | test | parse_file = lsp_server.FRAPPE_PARSER.engine._parse_file_payload |
| python/tests/test_server.py | 115 | test | lsp_server.FRAPPE_PARSER.engine._parse_file_payload = gated_parse |


#### Field retention

Apply the single 234-entry field-level retention register in this storage task, including its conditional consumer proof obligations. Do not reconstruct a second register.

### Atomic gate A/B boundary (only assigned gate is authorized)

#### Approved CR-C bounded implementation addition

#### Execution ordering and atomic cutover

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


### Implementation steps

#### 1. What the agent is building

The extension already indexes a Bench into SQLite, supplies completion and navigation from shared Python state, and reuses some diagnostic results. The purpose here is to make that single existing storage owner a trustworthy, bounded source of **semantic contributions and reusable diagnostic records**. This is not a database abstraction rewrite, a second validator, a general purpose cache framework, or an implementation of quick fixes.

The most important distinction is between (a) the shared, persisted index that describes authorized saved sources and their semantic contributions, (b) an immutable current view of that index plus live editor contributions, (c) a neutral validation result produced by the WP-03 service, (d) a reusable persistent candidate record, and (e) a currently accepted diagnostic publication. These objects have different lifetimes and authorities. A slot in SQLite is not a publication and is not a grant to read a file. A current partial result may carry necessary observations for retry without being eligible for storage. Evicting a slot does not remove a current publication's proof. An editor document that has just been saved is still a live buffer until its matching close event.

A typical failure in the original architecture is a Python file containing `grand_totl` that is edited to another same-length name with its mtime restored. A stat-only cache can incorrectly return the previous finding. A second failure is a consumer that observed the absence of a DocType; adding that DocType elsewhere should invalidate that exact negative observation even though the consumer's text has not changed. A third is a delayed SQLite writer from an earlier index generation writing over a newer record. WP-04-A must address all three without repeatedly parsing every file or retaining an unbounded collection of old analyses.

##### 1.1 Authority and scope precedence

The controlling input is the immutable RF-VT r0.1.21 ZIP, SHA-256 `a978b9af8a1fffba747cc64172a380594d61ffed7ae6bc7aad2c123e30e31462` (713 manifest entries). The inspected source archive `frappe-vscode-main(2).zip` has SHA-256 `1ff8c3051a00a90ba0b26f9f58dcc977d95965f213865654b275ad5e245525ea`. The actual implementation checkout is not assigned in this authoring task; the archive describes the original implementation, not a claim that the previous three WPs have already been coded. Inspect the actual checkout at admission and reuse already implemented equivalent behavior.

Read P19-A/B and the approved amendments before changing any persistence interface. P19-B C14 and CR09 define the exact committed index transaction, accounting, stale-write and stale-clear requirements. The approved P24-CRC amendment supersedes earlier conflicting retention and execution ordering, including the historical sentence in WP-04 that describes the retention proposal as not yet authorized. Apply the final approved CRC scope, not every proposal in the historical documents. VCP overrides only its exact rule/branch changes, including VCP-10; P23/P24 integrated schema corrections constrain the codec. C02 fixes A before the 13 rule packages and B after them. 

##### 1.2 Deliverable boundary

Gate A delivers one coherent storage format, compact contributions and lazy per-path diagnostic slot access, exact identity/digest validation, transactional index/slot accounting, dependency observations and guarded acceptance integration. It supplies the shared facilities that the 13 rule packages will consume. Where an exact assertion requires a rule that has not yet been implemented, retain its test identity and mark that parameter or integration assertion pending; do not invent a detector or use a stub as a passing rule. WP-04-B will implement and prove the prospective overlay/affected-set logic **after** WP-R13. At A, candidate records are categorically nonpersistable, but do not implement prospective overlay construction, closure computation or fix planning. WP-05 owns action recipes; WP-06 owns the final LSP/MCP transport and maintenance command registration; WP-07 owns performance qualification and release documentation. U03 retains its separate purpose and receipts; ordinary cache operations do not acquire resource-creation authority.

##### 1.3 Original source investigation

The following are exact reference-source anchors; line positions will differ in an evolved checkout. They are navigation points for inspecting the smallest actual change, not permission to rewrite the files.

| Reference implementation | Observed behavior | Gate-A consequence |
|---|---|---|
| `frappe_engine/models.py:15` (`CACHE_SCHEMA_VERSION = 6`), exported by `__init__.py` | Original shared version constant lives outside the store | Resolve actual schema release/version ownership before cutover; see path blocker below. |
| `bench_graph.py:482–628`, `CacheStore` | Single sqlite3 connection, per-instance RLock, WAL, NORMAL synchronous, 5s timeout; schema creates `files`, adds old diagnostics column by `ALTER TABLE` | Reuse this store and connection owner. Transactional creation/rebuild, explicit columns, bounded reads and guarded mutations replace old shape. |
| `bench_graph.py:549–572`, `load_files`, `load_all_files`, `load_file_diagnostics`, `save_file_diagnostics` | Materializes partition dictionaries and all nonempty diagnostic slots; writes by path/mtime/size | Bounded coherent row reads, lazy authorized slot reads, exact committed identity and sealed entries, no old reader/writer. |
| `bench_graph.py:574–623`, `apply_delta`, `clear_all` | Transactional file row upserts/deletes; keep slot on payload equality; clear just deletes files | Account all slot columns and aggregate with row mutations; compare expected committed token and content identity. |
| `FrappeEngine._open_cache` (881–891) | Existing bench/workspace-derived database filename under extension storage, closes old store | Retain storage topology; no database per site or second cache service. Stable key identity is not this filename or truncated hash. |
| `initialize` (892–1152) | Reads fingerprint and partitions separately, `find_misses` trusts stat/registry label, `collect` accumulates encoded upserts and decoded payloads; process-worker batches of 128; commits rows then `set_metadata` | Capture consistent token, exact digest warm verification, bounded 64-source preparation/serialization, same-transaction metadata, no partial ready flag. |
| `_parse_file_payload` (1154–1250), `_summarize_python_text` (2539–2673), `_hooks_payload` (2164–2178) | Python summaries, duplicate symbol projections; full fixture records; raw hook/patch text; JS module/relative path | Use WP-02 prepared canonical projections; keep proven semantic content. Strict diagnostic source identity is distinct from existing BLAKE2b/tolerant reads. |
| `_build_snapshot` (1494–1575), `_apply_content_delta` (1763 onward), `_publish_visible_snapshot` (2330 onward), `_make_site_snapshot` (2378 onward) | Existing shared disk, visible and site projections; COW updates and derived lookups | Replace historical full view builders with normalized atomic SQL deltas and captured scope/overlay queries; preserve effective schemas/site filters; attach token only to actual committed rows. |
| `reconcile_paths` (1591–1745) | Early return on same stats; builds delta and mutates cache then snapshots | Same-stat known events must read exact bytes; compare committed census token before applying mutations; return explicit incomplete on proof loss. |
| `file_diagnostic_version`, `load_file_diagnostics`, `save_file_diagnostics` (2032–2043) | Stat tuple and pass-through cache access | Replace at atomic consumer migration with exact source/row identity and narrow neutral port. |
| `index.py:13–55`, `SnapshotMap.copy`, `_bucket` | Copies bucket references and copies a bucket on first mutation | Delete COW API at atomic migration; pinned read lease preserves old row generation without a full resident graph. |
| `lsp_server.py:306–404`, `_diagnostic_scope`, `_compute_diagnostics`, `_remember_disk_diagnostics`, `_publish_diagnostics_async` | Version-2 scope/tuple inputs, stat OR digest hit, recomputes signatures after rule run; remembers full records | Remove old persistent format and eager reusable result ownership at atomic cutover. Only same-contract neutral cache candidate may be reused; current publication proof stays. Full final transport migration is WP-06. |
| `lsp_server.py:467–490`, `_workspace_diagnostics`, and initialization 2288–2295 | Workspace path loop flushes writes at 64; startup loads every slot into `_DISK_DIAGNOSTICS` and builds edges | Lazy per-path or selected-batch lookup; keep bounded accepted-write queue, current edges only. |
| `mcp_protocol.py:117–192,756–795`, `_make_services`, `_get_cached_python`, `_get_cached_js`, reference search | Retains per-path complete analyses in two unbounded dictionaries, plus cached services | Complete WP-02 compact reference migration, remove duplicate full analyses, preserve tool contract and nonvalidation semantics. MCP diagnostic persistence remains read-only. |
| `diagnostic_cache.py` (original), `depend_on`, `collect_inputs`, `input_signature` | ContextVar sets `(kind,name)` and recomputes snapshot signatures | WP-01 moved owner to neutral `dependency_tracking.py`; complete typed observed-value replay, no parallel collector. |

**Schema version ownership:** `models.py` declares `CACHE_SCHEMA_VERSION`; the SIDX cutover explicitly includes this path at WP-04-A. Set the one controlling version only after resolving released-schema identity. Update its actual imports and consumers atomically; no duplicate version constant or fallback.

##### 1.4 Target ownership and dependency direction

```mermaid
flowchart TD
    Source[Authorized saved source] --> Acquire[Shared guarded acquisition]
    Acquire --> Prepare[Shared WP-02 prepared facts]
    Prepare --> Compact[Immutable semantic contribution]
    Compact --> Store[Existing CacheStore files and meta]
    Store --> Disk[Committed disk view with epoch and revision]
    Disk --> Views[Current visible and site views]
    Live[Authoritative live editor contribution] --> Views
    Views --> Context[WP-03 captured validation context]
    Context --> Service[Neutral ValidationService]
    Store --> Reader[Bounded authorized slot read]
    Reader --> Codec[Neutral strict cache codec]
    Codec --> Service
    Service --> Accept[Owning controller accepts current result]
    Accept --> Queue[Bounded LSP write queue]
    Queue --> Guard[Engine currentness and committed row guard]
    Guard --> Store
    Service --> MCP[Read-only MCP result projection]
```

No arrow grants a new source or write authority. `diagnostics/cache.py` is a neutral codec and eligibility/proof owner; it does not own SQLite, LSP objects, scheduler, user commands or policy resolution. `bench_graph.py:CacheStore` owns actual transactions. `context.py` records actual captured dependencies and currentness evidence; `service.py` reads an injected port and uses the existing WP-03 pipeline on miss. The controller is the sole owner of accepted diagnostic write requests. MCP may use the same eligible saved-file slot for a read-only validation; MCP's ordinary semantic index mutations still participate in shared accounting. The final controller module and message routes belong to WP-06, not a new folder in WP-04-A.

#### 2. Bounded subtask A.1 — Establish schema identity and the atomic admission unit

The A.1–A.9 headings in this guide are explanatory subdivisions of the **existing** WP-04-A gate, not new checkpoint/test IDs or authorizations. They are deliberately ordered to allow design/implementation preparation, but an incompatible durable representation must not be published between them. The admitted atomic cutover has to contain every actual consumer change needed to keep one coherent persisted model. Preparation of a pure codec may be a smaller independently admitted slice; publication of a half-compatible DB is not.

##### 2.1 Preconditions and version decision

Before coding, recover WP-00's exact actual checkout receipt, schema release evidence, prior WP-02 producer/consumer parity and WP-03 service interfaces. Verify direct callers of `CacheStore` and `FrappeEngine` slot methods, including test monkeypatches and all other process entry points. Compare the intended diff with the 14 C02 path-allocation rows (13 unique paths; exact the exact in-plan contract and acceptance sections records control). The WP-04 gate A/B envelopes are intentionally identical; use the narrow A responsibility, not the later prospective permissions. Check dirty/staged overlaps and existing source paths as C02 requires. Authoring does not substitute for inspection of actual current checkout.

The version decision is exact: if v7 has not been released, combine the lean projection shape and P19 diagnostic storage into the one v6→v7 rebuild. If any released v7 would have an incompatible representation, the new version requires separate approval. No migration of old stored payloads, old v2 diagnostics, compatibility alias, automatic downgrade or parallel table. Rebuild authorized extension-owned index rows from actual source. Keep unrelated settings, files, caches, app data and site database intact. An empty cache and a failed/denied source are not the same thing.

##### 2.2 Schema fields and committed index token

Retain existing `files` canonical path primary key, app name, kind, mtime and size hints, `payload_json`, and app/kind indexes. Define current columns in `CREATE TABLE`, not `ALTER TABLE` for legacy diagnostic payloads. The following are the exact P19-B/C14 column responsibilities; DDL formatting and internal helper names are illustrative, not a separate physical schema contract.

| Column | Purpose / invariant |
|---|---|
| `file_path TEXT PRIMARY KEY` | Canonical authorized row locator, not an authorization grant. |
| `app_name TEXT NOT NULL`, `file_kind TEXT NOT NULL` | Exact row ownership and role/classification. |
| `mtime_ns INTEGER NOT NULL`, `file_size INTEGER NOT NULL` | Stat hints; not proof of source equality. |
| `payload_json TEXT NOT NULL` | Closed compact semantic contribution and required projection/source/provenance/coverage identity; not full source/tree. |
| `content_digest TEXT NOT NULL` | P19-A domain-separated raw-byte digest of successfully captured source; explicit empty sentinel for non-source/unreadable row, never persistable. Do not infer from JSON substring or old payload `digest`. |
| `diagnostics_json TEXT` | One optional closed neutral record, format 1; no LSP diagnostics objects or old `DiagnosticItem` list. |
| `diagnostics_size INTEGER NOT NULL DEFAULT 0` | Actual UTF-8 encoded record byte size, not string characters, page count or SQL `length` of TEXT. |
| `diagnostics_write_seq INTEGER` | Positive accepted-write sequence for a nonempty slot. Empty slot exactly `(NULL,0,NULL)`. |

Reserve metadata in existing `meta` table:

| Exact key | Initial value / behavior |
|---|---|
| `cache_schema_version` | The approved actual version, conditional on release evidence. |
| `analysis_fingerprint` | Exact relevant build/parser/registry/projection identity; stored in the transaction establishing corresponding rows. |
| `diagnostics_total_bytes` | Validated nonnegative decimal integer; exact sum of slot sizes. |
| `diagnostics_next_write_seq` | Initially 1; validated decimal integer; monotonic within an epoch, never reused or wrapped. |
| `diagnostics_index_epoch` | Fresh opaque non-repeating rebuild identity. |
| `diagnostics_index_revision` | Starts at 0 on v7 creation; increases for every committed authoritative index mutation, including proof-relevant metadata-only mutation. Slot-only operations do not change it. |

Add the approved ordering index on `(diagnostics_write_seq,file_path)` for nonempty slots. This supports bounded deterministic eviction by actual accepted write sequence, not file modification time or last access. The record format is **1** independently of index schema version; a rule/codec/build change causes ordinary diagnostic misses, not an automatic index rebuild. Shared incompatible projection shape requires the approved shared schema version change. `clear_all` subtracts all removed slot bytes and increments index revision, but does not reset sequence or epoch; an authorized rebuild creates a fresh epoch. Exhaustion of the sequence blocks persistence until authorized rebuild.

##### 2.3 Implement `_ensure_schema` and accounting startup

Reuse `CacheStore._configure` and the existing connection. Apply WAL configuration in the existing setup (not a new persistent store). Under store lock, begin one `BEGIN IMMEDIATE` transaction encompassing schema check, creation/rebuild of obsolete index tables, creation of current explicit schema and indexes, fresh epoch/revision where rebuilding, and initial counters. Check actual existing meta; a concurrent opener must observe either the old committed shape or the fully committed new shape, never a newly written version number with old rows. Roll back the whole transaction on failure. Do not hold the store lock across a user prompt, process call, parsing or notification.

For an already current schema, validate exact aggregate and slot invariants before permitting writes. Iterate exact row accounting in bounded partitions; read payload sizes using encoded UTF-8 bytes, not trusting prior counters. Validate total, slot null/size/sequence consistency, sequence bounds and next-sequence identity. A failure disables slot writes until authorized bounded reconciliation proves exact sizes/aggregate. Do not reset unrelated storage or silently relabel corrupt records as empty successful validation. If no writer can establish the cross-process committed identity guard, shared writer capability stays unavailable while normal validation can continue. A healthy current index may still contain an incompatible or malformed individual diagnostic slot; that is handled as a record miss at read time.

```mermaid
sequenceDiagram
    participant A as Store opener A
    participant DB as Existing SQLite store
    participant B as Store opener B
    A->>DB: Begin immediate transaction
    A->>DB: Check version and create coherent schema
    B->>DB: Attempt schema transaction
    A->>DB: Write fresh epoch and initial counters
    A->>DB: Commit all schema and meta changes
    DB-->>B: Read committed current version
    B->>DB: Verify accounting before writes
```

##### 2.4 Verification and stop

Prepare the real storage acceptance in `python/tests/diagnostics/test_cache.py` and scoped existing `test_bench_engine.py` tests. A seeded v6 DB with legacy diagnostic data must rebuild without reading old results; verify current columns, version, fresh epoch, counter invariants, WAL, surviving unrelated storage and actual rebuilt semantic outputs. With controlled concurrent schema openers, inject a failure after schema creation but before version/epoch commit and assert no half version. Use two real SQLite connections in the same authorized disposable test DB, not a mock proving nothing about cross-process transactions. P19-T38 and CR-C-T14/CR09 are the relevant original assertions; actual test allocation and scope are in the exact in-plan contract and acceptance sections. Stop if version or source ownership requires an amendment. Do not deploy a new schema until A.2–A.9 consumers and gate-specific proofs are coherent.

#### 3. Bounded subtask A.2 — Integrate compact immutable contributions without losing semantics

##### 3.1 Reuse WP-01 and WP-02, do not redesign their producers

WP-01 defines immutable source revisions, capture identity and query ports; WP-02 prepares role-specific pure parsers and per-source projections with all CRC fields and parity. Gate A persists normalized query rows and bounded residuals, then switches every existing consumer atomically to SIDX-01 leases. No COW maps, full decoded contributions, legacy aliases or duplicate index remain. The CRC conditional field-removal proof remains mandatory; required fields are preserved in SQL or guarded exact source acquisition.

CRC defines the conceptual envelope `role`, `source_revision`, `projection_identity`, `coverage`, `contribution`; row owner/path and existing identity fields may supply these without duplicate JSON keys. Exact serialization spelling follows P19-A/B and the already accepted WP-02 representation. Do not independently invent a second canonical representation or hash an entire mutable snapshot. Carry exact source byte/text identity, parser/build/registry identity where relevant, kind, origin/provenance and completeness. Keep failure and unknown coverage distinct from absence. Never persist raw full source, AST, live/candidate analysis, or arbitrary source-derived secrets. Legitimate source-derived semantic values such as a docstring, field default, expression or hook target may be required public output; not all strings are redundant.

##### 3.2 Per-kind migration: what to keep, what to derive, and when to read

The following table is the implementation reading order for the 234 approved field dispositions (the exact in-plan contract and acceptance sections preserves all exact entries). Use actual WP-02 evidence for each conditional removal; otherwise retain necessary semantic value until parity, without inventing a whole-tree retention fallback.

| Kind / original producer | Compact authoritative contribution | Consumers to prove before removing old fields |
|---|---|---|
| Python `_summarize_python_text`, `_symbols_from_py_summary` | One ordered canonical functions/classes collection, precise parameter descriptors/kinds/defaults/annotations, returns, decorators, docstrings, start/end positions, method identity, whitelist and guest proof, bases, coverage, import aliases and module identity | Tree, completion, hover, signature help, controller/schema resolution, endpoint search, `resolve_frappe_symbol`, reference tools. Remove `fns`, `cls`, `wl` duplicated serialized projections only at same cutover. Derive dotted endpoints from actual module and qualname; preserve ordering and filtering. `has_exec` derives from proven top-level candidate, not substitute for full patch grammar. `calls_db_commit` and syntax-only facts conditional on exact prepared proof. |
| Python module variables | Name/line/source locator; raw RHS and actual literal value read from same authorized source revision when requested | `resolve_frappe_symbol` must return identical raw/value on proven read or honest stale/unknown. Do not omit public raw/value because it is not needed by diagnostics. No stored large RHS duplicate. |
| Python reference projection | Existing calls `c,dt,f,ff,l` and exact occurrence/provenance, relevant binding/completeness; hook access `h,l,c,k,sym,dts,def,typ,app,expr`, wrappers `q,i,p,l`, candidate fields `callee,pos,kw,line,col,symbol,expr` | Preserve positional holes, keyword keys, repeated calls and positions; exact result ordering/count/paging of MCP references and prior field usage scans. No claim of full dynamic coverage. |
| JS | Preserve asset `rel_path`, module/role and actual qualified call-reference projection (callee, DocType argument, location, coverage) | Same existing JS field-filter behavior until separately approved, not a new cross-reference feature. Unknown paths stay unknown. |
| DocType and report | Normalized ordered fields with every consumed property, exact flags, full ordered links and permissions; report identity/type/module/standard | Effective schema, graph, permissions, public DTO/compressor. Derive duplicate app/path/base provenance from row. `actions`/`states` conditional lazy only with exact public parity. |
| Fixtures/custom JSON | Ordered Custom Field/Property Setter projections with envelope kind, ordinal, target, original present keys, provenance and coverage; preserve other target hints used by invalidation | `schema_merger` and `schema_index` merge, effective field order, invalidation census, original merge coercions. Strict positional parser reads source for diagnostics; not a stored full `records` dump. |
| Hooks | Ordered tracked values, registration role/key/target locator, opaque proof, version, display usages; no full `text` | Hook evaluator/trace, exact display navigation, overrides, fixtures, scheduler, permission hooks, unknown names. Preserve tracked nested values until public proof. Display limits are not full diagnostic coverage. |
| Patches | Approved shared ordered patch grammar: every registration occurrence, raw identity/suffix/inline, section/phase, target proof, positions/comment spans, malformed/unknown evidence and source digest | Membership where expected, order and duplicate identity, navigation and scaffold exact source read. Never reconstruct raw patch file from a set or compact projection. |
| Generic inventory / report SQL | Exact identity, role/module, coverage; bounded authorized source read when required | Preserve structural classification and normal editor/report consumers. Do not store full raw source. |

For Custom Field retain exact keys `doctype`, `dt`, `fieldname`, `fieldtype`, `label`, `options`, `reqd`, `unique`, `read_only`, `hidden`, `default`, `fetch_from`, `depends_on`, `mandatory_depends_on`, `read_only_depends_on`, `in_list_view`, `in_standard_filter`, `length`, `precision`, `permlevel`, `insert_after`. Property Setter keys: `doctype`, `doc_type`, `property`, `value`, `field_name`, `doctype_or_field`. Preserve original present-key distinction (missing ≠ null), record order and envelope default target. Merge order is app rank, file path, record order, with existing coercions. Other fixture record types do not enter schema merge but may contribute invalidation targets. Read raw fixture for other necessary facts; duplicate JSON keys and malformed input remain positional proof/partial, not empty valid records.

##### 3.3 Worked projection examples

**Function identity.** A Python module has one module-level whitelisted function `get_invoice(name: str, *, include_items=False)` plus a class method of the same name. One canonical projection retains the qualified identities, parameter order/kind/default, decorators, docstring, return annotation, source positions, guest state and completeness. The existing endpoint, tree and lookup consumers derive views from these records. The class method cannot collapse into the module function just because the last name matches. On a body-only source change with identical exported signature, revalidate that source itself, retain unrelated stable signature observers only if their actual proof still holds. Test both function kinds, imports/re-exports, changed decorator, shifted source location, and unknown binding. No second symbol cache is needed for the endpoint view.

**Fixture missing versus null.** A Custom Field record for `Sales Invoice` omits `default`; another explicitly sets `default` to null. A compact projection must preserve original key presence and ordinal for both, not convert them to the same null field. Compare exact effective output before/after storage round-trip under original merge rules. When malformed customization metadata is repaired, its completeness partition changes even if the DocType base name stays the same. An existing partial missing-field observation must retry. Do not persist a complete schema proof from an incomplete fixture list.

**Hook source locators.** One target occurs under two context keys. Existing `_find_hook_line(code,target,context_key)` used raw hooks source for display. The WP-02 producer must have captured equivalent display locators while exact positional facts distinguish the registrations for new diagnostics. Persist locators and ordered semantic data, not entire hook source or a single guessed line. Compare old/public navigation results for both contexts; new exact occurrence proof may be more precise, but no loss of expected display result. Unknown precedence remains unknown (A03/A04 unresolved), not assumed from dictionary order.

**Patch list identity.** An app's `patches.txt` registers the same module twice in different sections with suffixes. Persist every ordered occurrence and exact grammar/coverage. A membership query can derive a set, but deleting one occurrence must not remove evidence of the other. Guarded patch creation later reads actual raw authorized bytes with matching revision; compact row cannot recover comments or line endings by joining modules. No patch/migration execution here.

```mermaid
flowchart TD
    Raw[Exact authorized revision] --> Facts[Prepared role-specific facts]
    Facts --> Canon[Canonical compact contribution]
    Canon --> Rows[One serialized semantic row]
    Canon --> Shared[Immutable shared view]
    Shared --> Symbols[Symbol and endpoint projection]
    Shared --> Schemas[Effective schema and graph]
    Shared --> Refs[Compact reference query]
    Shared --> Hooks[Ordered hook and patch view]
    Refs --> Need{Additional source proof needed?}
    Need -->|Yes| Read[Bounded exact revision read]
    Need -->|No| Result[Existing result contract]
    Read --> Result
```

##### 3.4 Implementation steps and Technical verification requirements

1. Enumerate actual fields written/read by the prepared producer and each current consumer. Use the exact 234-field disposition register and the conditional deeper proofs, not only a static type name search; include dynamic dictionary/DTO use and serialization. Compare the reference line anchors to actual checkout; account for consumers already migrated by WP-02. Unknown use blocks removal, not a license to change output.
2. Adopt the canonical immutable contribution object at the row and snapshot boundary. Parse/serialize each role using the exact prepared source revision and role-specific identity; round-trip stable field order, source provenance and completeness. Avoid storing derived endpoint/graph copies; compute existing projections from shared values. A published snapshot must not share a mutable nested dict/list with an in-place writer.
3. Replace old read paths in the actual atomic cutover, including `file_payloads` usage and MCP reference readers. No durable compatibility shim, alias field, or second index. Do not move rule predicates into storage. Where an applicable consumer path is not in A scope and WP-02 migration is incomplete, stop and obtain narrowly authorized completion at its original owner before the new format is visible.
4. For module variable details and non-indexed reference patterns, route existing bounded authorized read using exact captured revision, recheck digest after acquisition, and use request-local analysis; report honest unknown/stale on mismatch. Keep existing textual/controller field usage results, JS field filtering, authorization and exact pagination; an index projection with insufficient coverage cannot produce a falsely complete query.
5. Compare the old and new representation on the same contract and authorized source set. Require semantic and public DTO equivalence, not merely smaller JSON. Verify complete/partial/unavailable counts and output ordering, positions, field order, source role, app/site scopes, and old/new reverse keys. Only after exact conditional parity remove redundant retained fields. Preserve required values if proof is incomplete, and do not claim the lean projection or release passed where removal remains blocked.

Tests: CR-C-T01 cold durable inspection and round-trip, CR-C-T02–T09 existing WP-02 consumer proofs, CR-C-T14 coherent batch and snapshot, CR-C-T10 same-stat and authority. Exact owners remain as approved; many WP-02 test paths are not admitted here. Use scoped `test_bench_engine.py`, `test_mcp_server.py`, `test_cache.py`, and `test_server.py` for cutover assertions; later performance suite remains WP-07. Do not mark a conditional field removal proven merely because its producer can serialize.

#### 4. Bounded subtask A.3 — Coherent bounded index load, exact source digest and mutation census

##### 4.1 Why separate SQLite reads are insufficient

Original `initialize` calls `cache.has_files`, `get_metadata("analysis_fingerprint")`, `load_files(METADATA_FILE_KINDS)`, and later `load_files(..., exclude=True)` (or `load_all_files`). Even though each method holds one store's RLock, another process can commit between these reads. Reading metadata at revision 5 and Python rows at revision 6, then stamping both with revision 6, is a false coherent snapshot. Similarly, `apply_delta` derived from an earlier census may delete a file added by another writer if it doesn't compare its expected token. CR09 controls this transaction boundary.

Use a single SQLite read transaction for authoritative epoch/revision and needed metadata/row queries; read meta first to pin generation. Fetch bounded partitions of at most 64 source owners, release each after use; never retain a full decoded view or all-file identity/census map. Long workspace enumeration uses generation-tagged pages with exact recapture/restart rules in SIDX-01, not a long idle WAL reader. Close transaction before expensive parse where possible; if reopened require same generation/proof or restart. If coherence cannot be obtained, report unavailable/stale and bounded recapture; do not stamp mixed generations.

##### 4.2 Algorithm for `initialize`

- Under existing engine capture boundary obtain discovery/authorization, current registry and parser/projection identity. Establish exact store selection and committed read token, current relevant meta and file inventory. Use existing `_scan_app_files`, `_classify_app_file`, `_classify_workspace_file`, `_module_from_path` and app ordering; do not broaden source eligibility to arbitrary files. Protect scope and denylist before acquisition. An early metadata view can be visible with `source_index_ready=False`; no complete metadata-dependent negative proof from unready source partition.
- For each bounded source batch, acquire raw bytes once using the WP-01 authorized regular-file primitive with exact identity, strict diagnostic decode and byte bound. A digest pass on warm startup is deliberately linear I/O, not a full parse. For old row reuse require exact content digest **and** applicable parser/projection/build identity, role, app ownership, completeness/provenance. Stat hints alone cannot satisfy a hit. If digest is unchanged and projection compatible, reuse compact contribution without preparing syntax anew. If changed, parse exact captured text once through WP-02 shared facts. Do not first decode tolerantly then certify the result against a raw digest, or perform a second read just to label origin.
- Release encoded row and serialized batch payload after accepted processing. Existing process/thread worker paths (`worker_count=min(4,cpu_count)`, prior process chunks of 128) must fit shared B02 admission and CRC 64-source batches; not a second unbounded preparation pool. Use actual owner-approved runtime path; if native parser capability unavailable keep it unavailable, not an unapproved fallback. An already open buffer may reuse exact prepared text where saved digest equality/provenance is proved, but live-only contribution state is not written to disk.
- Prepare the authoritative row delta from the coherent census and exact source proofs. Use `apply_delta` with expected committed epoch/revision, row app/kind/content/projection identity, and same-transaction proof-relevant metadata. The exact new internal signature is an implementation detail within approved owner; the required compare-and-commit semantics and typed outcomes are normative. Reuse current transaction/engine lifecycle; do not create a staging DB or incompatible old/new visible formats. If bounded staging of a complete compatible update cannot be achieved, stop and preserve the prior coherent accepted view; no invented unbounded upsert list or mixed-schema publication. Any intermediate batch commit must be a coherent authorized format/revision with truthful readiness, not an assertion that remaining scope has finished. The atomic incompatible format cutover itself still requires all consumers migrated together.
- After successful transaction, use the **returned** exact committed token only for the view incorporating that delta and its input proofs. Do not label a previously built stale view with a fresh separately read token. Publish only committed identity, coverage and current scope generation; apply active source overlays in captured queries (SIDX-01); remove the old full view builders. Mark source index ready only when actual scope complete. If a nonintersecting change occurs, existing journal and local currentness decide unaffected results; a cross-process token mismatch may conservatively skip persistence even if local result is semantically current.

```mermaid
flowchart TD
    Start[Capture authorized scope] --> Read[One SQLite read transaction]
    Read --> Token[Read epoch revision and metadata]
    Token --> Rows[Read compact row partitions in bounded batches]
    Rows --> Finish[Finish transaction]
    Finish --> Digest[Guarded exact byte digest pass]
    Digest --> Match{Compatible contribution and digest?}
    Match -->|Yes| Reuse[Reuse compact contribution]
    Match -->|No| Parse[Prepare exact source once]
    Reuse --> Delta[Prepare coherent delta]
    Parse --> Delta
    Delta --> Commit{Expected committed token still matches?}
    Commit -->|No| Retry[Abandon stale delta and recapture]
    Commit -->|Yes| Publish[Commit row accounting and metadata together]
    Publish --> View[Publish matching disk view and reapply live overlays]
```

##### 4.3 Incremental `reconcile_paths` and `apply_delta`

Existing `reconcile_paths` compares `_file_stats` and skips same stat. Replace known change-event behavior with exact source digest refresh; a file with same size and timestamp is not unchanged until proven. Keep unchanged-read fast path based on exact content and applicable semantic identity. Resolve newly classified/removed paths through authorized discovery. Rediscovery for structural app/site changes remains existing behavior. Never use old row `mtime_ns`/`file_size` as diagnostic write precondition. On delete/rename/denial remove affected row and slot transactionally, invalidate old and new keys including previous misses. Keep permission failure distinct from proven absence. Do not remove other apps' metadata when diagnostic participation is disabled.

Every authoritative mutation derived from a previous census compares its expected epoch/revision **inside** `BEGIN IMMEDIATE` under the store lock. This includes initialization, force reindex, active-app prune, reconcile and metadata-only completeness/fingerprint change. If mismatch, abandon old delta rather than blindly retry the same row list. Prepare a fresh bounded census. Compute changed semantic contribution and exact source identity independently: a body-only change may leave exported facts identical, but the source itself needs validation and slot invalidation. Conversely, stat-only change with equal raw digest, app/kind and payload semantic identity can preserve the slot, while raw revision and action freshness still update as required.

Row mutation transaction clears/preserves all three slot columns together. Clear if content digest, owner, role or payload semantic identity changes; deletion and app pruning subtract removed sizes; metadata-only authoritative change increments revision. Update `analysis_fingerprint` in the same transaction; remove the separate `set_metadata` path for proof-relevant changes. Do not leave a bypass mutating proof metadata without revision. Generic unrelated metadata must not acquire authority to change the proof token. Return committed identity from the actual commit. On rollback preserve row, slot, size, sequence, aggregate and revision together. Publish no new durable proof for a stale or failed delta.

##### 4.4 Concrete race example and test assertions

Store A captures `(E,12)` and sees file `/fixture/A.py` plus app set `{a,b}`. Store B adds app c and updates an indexed symbol, commits `(E,13)`. Store A's old deletion/pruning census would remove c; it must compare `(E,12)` within its mutation transaction and refuse. Store A may not read the current revision then relabel its old census `(E,13)`. Test with two connections and barriers between read completion and mutation; assert B's row and metadata remain and exact revision unchanged by refused A. Include a metadata-only analysis fingerprint change with no file upsert and concurrent schema open. Separately read partitions under one read transaction while another connection commits; either same-snapshot old partitions are obtained or durable proof refused, never mixed rows claimed current. Test interruption/read failure, exact same-stat changed bytes, unchanged warm digest without rule/parse invocation, metadata-ready source flag, and authorization denied before read. CR-C-T10/T14, P19-T07/T38–42 and P22-T19/T24/T35 remain exact anchors.

#### 5. Bounded subtask A.4 — Typed dependency observations and targeted invalidation

##### 5.1 Replace the name-only collector without adding a second one

The original neutral collector's `(kind,name)` set and `input_signature(snapshot,kind,name)` were adequate hints but did not record the value actually returned by the pinned lookup. WP-01 relocated it; WP-02/WP-03 prepared the typed lookup ports and pinned analysis view. WP-04-A must complete actual observed dependency replay and persistent proof integration at those shared boundaries. Use the closed P19-A `DependencyKey(kind,partition,identity)` and `DependencyObservation` declared in the exact in-plan contract and acceptance sections. Capture the actual lookup value, state, signature, completeness and provenance atomically with the returned value. Do not recompute a later snapshot's fingerprint after rule evaluation. Lower-level modules cannot import diagnostic service/models. If actual typed caller migration needs an unlisted path, it is an admission blocker; never keep a parallel legacy collector or fake observations by wrapping old tuple output.

The key partition encodes stable Bench identity, Bench vs verified site scope and relevant site name. The identity tuple is tagged by kind. Normalize exactly as actual lookup: authorized canonical paths, casefold DocType only where existing lookup does, Python dotted symbols/hook keys case-sensitive, verified app/site canonical identities. No stripping or arbitrary query string that turns invalid input into valid. Whole-family/catalogue observation only when actual semantics require it (opaque wildcard, global conflict); not every lookup depends on whole Bench. Capture completeness partition when affected by incomplete metadata. In particular, absence in site A is not absence in full Bench if app installed only in B.

##### 5.2 Three states and stable proof

- `present`: actual observed resolved value with relevant typed semantic signature.
- `absent`: only exact name missing in a **complete relevant static universe**, or verified `not-installed` in that site membership scope. Encode key + relevant completeness projection + state/reason, not hash of all unrelated names.
- `unknown`: incomplete enumeration/customizations, opaque/ambiguous contributor, unreadable, denied, unsupported, external unstable, exhausted budget. May have stable known coverage signature for retry, but required unknown never makes a record persistable. Denied data does not leak path/content into signatures or transport/cache.

`stability=volatile` for live-only contributor or any negative/completeness state altered by unsaved metadata, unverified external lookup, or provenance that cannot be proved disk-derived. Do not decide stable from equal visible/disk content alone: use shared immutable contribution identity plus origin markers and actual observed related locations. Capture generation is local transient proof, not a persisted semantic identity. Equal duplicate observations merge; same key observed with conflicting value marks capture stale/internal context issue, no publish/cache. Use one ContextVar request-local immutable observation set, nested scope restoration in `finally` including cancel/exception. Memo hits replay their exact observations; no lookup instrumentation bypass just because computation was cached. The old editor refresh owner may consume same signatures but retains separate editor lifecycle/reverse map.

##### 5.3 Fingerprint actual consumed semantic projection

Use canonical domain-separated length-delimited digest from P19-A (the exact in-plan contract and acceptance sections) over typed projection, not `repr`, timestamps, registry major alone, or entire serialized snapshot. Source digest and text digest are separate domains. Schema signature includes effective field names/types/options/default, fetch_from and all expression properties, required flags, provenance and completeness; include controller/mixin/member/signature/decorator/whitelist facts if actually consumed. Child schema change propagates parent Table shape via `table_parents`. Arbitrary Link traversal observes each independently resolved target and each negative step; avoid recursive whole-graph hashing through cycles. Symbols include actual module prefix/export/re-export/provenance/signature, not only function name. Hook order is semantic, preserve registration order, context and opaque provenance. Related source spans depend on exact source digest even when symbol signature unchanged. Report-path-only detectors do not observe unrelated report metadata. Policy uses effective per-source semantics, not reason/order raw text; registry uses actual semantic declaration and version availability, not only requested/resolved major. Preserve declaration details that determine branch applicability even if a rule is disabled/nonapplicable now.

##### 5.4 Emit change facts and maintain currentness, not an extra reverse database

Emit one neutral ChangeBatch after atomic SQL contribution/coverage commit. It carries epoch/from_seq/to_seq, bounded changed-key page or typed dirty partition, source lifecycle events and scope/policy/readiness changes. Old/new relevant rows are compared in transaction; durable dirty keys/partition cursors provide bounded fanout. Missing/overflow journal invalidates affected capture, not silent drop. Site-only metadata change may have no source writes. Preserve exact typed negative keys and A→B→A currentness.

C05 supplies lazy accepted disk slots, typed durable observations and indexed reverse query ports; C11 owns active/queued/published protocol lifecycle but no closed-workspace result/dependency mirror. Partial/volatile/empty current publications retain bounded active proof or dirty-scope revalidation/clearing, not persisted findings. Stale/cancelled result cannot replace proof. Slot read alone is not current acceptance. A migrates only existing storage consumers; complete prospective proof WP-04-B and final transport WP-06. Missing observer never proves a source unaffected.

##### 5.5 Worked cases

| Change | Dependency signature / affected work | Required result |
|---|---|---|
| Add `Customer Extra` where complete lookup previously absent | Exact new DocType key + completeness where relevant | Retry exact negative observers, unrelated absent lookup unchanged; current old record misses. |
| Existing function body changes but signature and related proof unchanged | Exact source key changes; observed symbol shape may remain | Changed file revalidated; only proven affected consumers; do not skip source itself. |
| Function becomes non-whitelisted or parameter kind changes | Exact symbol/controller/hook/caller observations | Revalidate affected callers, even if function name unchanged. |
| Add child field on Table child | Child effective schema + exact parent linked shape | Parent Table observers and direct link steps affected; unrelated parent not reparsed. |
| Move related declaration down a line | Related source digest/location | Old related span invalid; never present stale navigation even if symbol semantic shape identical. |
| Add missing asset or patch registration | App/asset or ordered patch key and relevant completeness | Previous negative observer retries; suffix/phase order preserved. |
| Opaque hook wildcard becomes qualified | Affected partition plus keys | Retry partial/unknown, don't claim earlier missing registration definite. |
| Policy reason-only change | Raw revision changes, effective digest same | Ordinary findings may remain; action raw precondition stale later. |
| Site membership changes without file upsert | Site/chain/schema completeness keys | Publish metadata delta; preserve Bench-wide shared index. |
| App policy invalid then repaired/deleted | Policy presence/effective state and scope | Mandatory syntax remains eligible; ordinary coverage unavailable while invalid, no previous policy fallback. |
| Trust revoked | Authority/root/source lifecycle and affected partition | Cancel affected reads/writes, clear publication/refs, no protected result. |

VCP-10 controls FR-SYS-002 optional core source review (`false / info` default): qualified framework core and verified custom-app catalogue only, no Git/dirty-state dependency. Observe ownership and relevant catalogue custom presence; addition/removal invalidates applicable opted-in core source even unchanged bytes. Unknown ownership/catalogue remains partial when enabled. FR-SYS-001 mandatory syntax still evaluated for otherwise eligible source despite ordinary rules disabled/invalid policy; protected access/I/O are typed outcomes, not persistable diagnostics. Do not reintroduce old core modification warning or new rule codes here.

```mermaid
sequenceDiagram
    participant C as Captured context
    participant Q as Shared typed lookup
    participant J as Engine journal
    participant V as Currentness gate
    C->>Q: Lookup exact key in pinned view
    Q-->>C: Actual value and observation
    J->>J: Accept relevant change A to B to A
    C->>V: Finalize result with capture sequence
    V->>J: Compare intervening keys and partitions
    J-->>V: Relevant observed change exists
    V-->>C: Stale proof, no accepted cache write
```

Acceptance: P19-T15–T31, T43–T49 and existing P03-A negative/memo/currentness cases remain binding at their actual owners. For A use concrete test_cache assertions for actual value captured before mutation, exact negative addition, site/Bench scopes, schema flags/fetch, child/link edges, prefix/re-export, signatures, hook keys, asset/patch, related spans, registry semantic change and external/live stability. Service-only tests belong to their already assigned scope; final controller tests remain later, no new file admissions. Preserve partial observations even when storage refuses a record. See exact acceptance table and route split in the exact in-plan contract and acceptance sections.

#### 6. Bounded subtask A.5 — Neutral cache key, strict closed codec and read-time eligibility

##### 6.1 Implement the pure codec before enabling a writer

Create `python/frappe_engine/diagnostics/cache.py` under its exact path reservation. Reuse WP-01 immutable source identities, WP-03 neutral result/coverage and rule registry/evidence validation. Do not import LSP types, scheduler, sqlite3 store ownership or host policy-edit objects. This module owns cache compatibility, eligibility, record identity, closed encoding/decoding and proof inputs. It is not a second registry or a store. P19-B supplies exact `CacheKey`, `StableObservation` and `CachedValidation` declarations (the exact in-plan contract and acceptance sections). Their frozen slotted declarations, field names and meanings control; do not introduce alternate names or a transport-oriented result representation. The sealed write descriptor uses existing root source revision and engine/currentness context rather than duplicating the source model.

A cache key must identify all behavior that makes a saved-file result reusable without requiring the same ephemeral request instance after restart. Distinguish stable compatibility from current acceptance: the DB key alone cannot establish either current authorization or journal currentness. The key includes format 1, deterministic analysis build digest, stable Bench identity, authorized canonical path, source role/language, exact byte and text digests, parser/registry identities, Bench/site scope and site name, authorization and effective policy identities. Do not include every transient engine counter in stable key; the current acceptance/commit guard separately checks those. Do not include whole app order into every key; observe actual membership/order used by the evaluated branches.

`analysis_build_digest` is the approved deterministic semantic revision including parser/runtime versions, canonical branch/selector declarations, runner, policy/suppression, evidence codec, rules and facts and resource profile. Read the owning P22 packaged build identity contract; development changes must affect identity or explicit tested version bump. An unchanged extension version or Frappe major is insufficient. Do not implement build tooling in this path. A parser identity change can invalidate a contribution; a pure rule declaration change may invalidate just diagnostic slots. Keep the distinction from shared index `analysis_fingerprint` and schema version.

##### 6.2 Serialization algorithm

1. Take a complete neutral result with actual captured context, authorized disk origin, exact indexed primary byte/text digest and source extent. Verify eligibility below; source role/language from classifier, not guessed extension. Use the captured stable key; do not look up mutable current context while serializing and substitute its values.
2. Project P05 finding and surviving evidence into the exact stable `PersistedFinding` contract: stable source path/role/text digest/extent, exact subject/primary/evidence/suppression/related spans, canonical rule and branch, evidence discriminators, effective severity, message parameters and sanitized rendered text. Retain complete 127-branch coverage and typed issues and exact stable observations in deterministic order. Omit all ephemeral request/document versions, finding/action references, AST/native nodes, raw full source, raw config, credentials, untrusted paths and arbitrary exception strings. Do not omit evidence required for deterministic aggregation merely because the displayed message would stay the same. Source-derived typed semantic values are allowed only by closed declarations.
3. Validate the entire stable model against the exact registered schema. Reuse the WP-03 evidence validator and P19 codec-specific stable identity/span/coverage validation. No dynamic generic JSON evidence dictionary, missing required field, unknown optional field, implicit coercion, unknown enum or alias. Respect `bool` distinct from integer and exact tuple element type. Spans are half-open code-point offsets on the appropriate exact source; related locations have their own identity/extent. Enforce consistent coverage/status/counts and exact branch applicability, not just shape of a list. Complete legitimately disabled/nonapplicable branches retain coverage and relevant observations. Do not manufacture complete branch coverage before the applicable rule packages are actually implemented.
4. Canonical encode structured values: sorted string keys, compact separators, exact UTF-8, `ensure_ascii=False`, `allow_nan=False`, tagged unions, ordered sequences retained, set-like collections explicitly sorted by canonical encoded bytes. Compute `record_digest` over all fields except itself using approved domain-separated canonical bytes. This detects accidental corruption, not authentication. Restrict storage to existing extension-owned directory; no trust expansion from a valid hash. Validate actual encoded byte count (not Python characters), source bounds and observation count. If over limit (1 MiB record, 2,048 observations), skip storage; do not truncate evidence or silently downgrade semantic result. No persistent full-source buffer.
5. Return sealed immutable record/eligibility evidence to the owning controller. It may enqueue after actual current acceptance only. No slot write in service/codec, no callbacks into host under engine/store lock. Recheck cancellation and local currentness at finalization; no writer token for stale result. Hit re-publication need not rewrite identical slot, and a read must not change accepted write sequence.

##### 6.3 Strict decoder and exact corrections

Decode only a bounded selected candidate record after authorization and capture. Strictly reject malformed JSON, duplicate keys (including nested objects), unknown fields, invalid enum/reason/ID/branch/evidence-field mapping, incorrect version/build, wrong source role, unsupported origin, nonfinite numbers, invalid/negative offsets, CRLF or encoded-interior boundaries when checked against current source, inconsistent coverage/counts, duplicate finding/observation keys, oversize payload, invalid digest and unrecognized format. The record is all-or-nothing; do not decode partial list or drop invalid fields and keep the rest. Do not convert legacy v2 LSP record or map old `FRAPPE_*` rule names. An exact same-key record with invalid data is still a miss. Treat corruption as a sanitized cache issue, not a source diagnostic code. Actual denied input is a protected outcome, not just a cache miss that authorizes fresh read.

C14 / CR22 and CR24 A01 amend the exact codec contracts. The generic P05 subject value union is **not** the per-branch field allowlist. In all four FR-DT-002 missing-field branches, `field_kind` is forbidden even when it has a valid text type or is null. FR-DT-007 retains the required proven field kind in its own exact declaration. Validate against the final integrated producer register on both encode and decode. Inject forbidden `field_kind` into otherwise valid DT-002 record, recompute valid digest and use current build: reject the entire record, no stripping or migration. Valid exact DT-002 and DT-007 records must round-trip independently, missing required DT-007 kind rejects. These cases are P19-T35 subcases and are still pending with actual detector integration where necessary. C30 range checks retain strict source-bound exact proof; C29 partial issue/no cache refusal and CR22 `IssueReason.SUPPRESSION_UNAVAILABLE = 'suppression_unavailable'` are part of the typed codec, not permission to persist partial results. C31 observed resource/registration facts may later affect actual dependencies; never persist planned directory, hypothetical resource, action ticket, receipt, candidate or unknown state as an accepted source. VCP changes are scoped to exact branch declarations/predicates and acceptance, not a new cache schema. Include their changed semantic declarations in `analysis_build_digest`.

##### 6.4 Eligibility matrix and concrete cases

| Result / observation | Eligibility and reason |
|---|---|
| Complete authorized indexed saved-file result, exact source/context and stable observations | Eligible **only after** current proof and controller acceptance. |
| Complete with zero findings | Eligible with full coverage and observations, not empty dependency list by default. |
| Complete, branch legitimately disabled or nonapplicable | Eligible if actual coverage is complete and policy/applicability dependency retained. |
| Partial, failed, rejected, cancelled, stale, not_applicable | Not persistable. Retain partial current observations for retry where appropriate; no store call. |
| Live buffer, including saved but open; snippet; candidate | Never persist. Do not infer disk origin from path or saved text equality. |
| Unindexed source or index digest mismatch | No persistent record; structural evaluation may still be possible as WP-03 defines. |
| Required unknown/volatile/external unstable, denied or untracked dependency | No persistent record, no fabricated clean. |
| Disk primary source with any live-only contributor or related location | Nonpersistable even if complete for the visible view. Stable disk-derived provenance must be proved. |
| Record exceeds 1 MiB / 2,048 observations; accounting unavailable | Skip persistence without altering complete valid result; preserve cache status/issue as specified. |
| Unsupported or unqualified parser/profile | Keep applicable coverage explicitly unavailable, no fallback parser. |

Example: a file uses `frappe.get_doc("Customer Extra", name)` and a complete saved-file check proves the DocType absent. Store the complete finding and stable absence dependency only if all other eligible conditions hold. When the DocType is added later, the source's CacheKey may remain identical, but absence signature changes; the old record is invalid. If the absence was based on an unreadable fixture, no stable negative proof ever existed: retain partial observation for retry, refuse storage. A clean source using a present DocType likewise retains the dependency; deleting DocType invalidates clean result. Site A and B use one slot by path; A record must not hit B merely because text matches. B may replace A after acceptance; switch back A gets miss/fresh validation, not a second slot or site-index copy.

```mermaid
flowchart TD
    Result[Neutral result and captured proof] --> Status{Complete and authorized disk origin?}
    Status -->|No| Refuse[Nonpersistable result]
    Status -->|Yes| Stable{All required observations stable?}
    Stable -->|No| Refuse
    Stable -->|Yes| Encode[Validate closed evidence and canonical encode]
    Encode --> Size{Record and observation bounds met?}
    Size -->|No| Refuse
    Size -->|Yes| Seal[Return sealed eligibility evidence]
    Seal --> Gate[Later controller acceptance and guarded commit]
```

Concrete named assertions are P19-T12, T30, T31, T33–T37 and P03-A `test_noncomplete_and_external_unstable_results_not_persisted`. T35 must exercise all malformed/legacy/unknown/range/duplicate/size cases with independently constructed bytes rather than testing only encoder→decoder of happy path. Use actual closed registry declarations, real coverage/issue schema, and exact digest inputs. No tests masquerading as successful full rules. If later rule packages or exact proof integration are not present, author coherent codec assertions using the applicable approved declarations/fixtures and retain remaining integration obligations for their owners.

#### 7. Bounded subtask A.6 — Lazy authorized slot reuse in the single validation service

##### 7.1 Replace eager hydration, not just its data structure

Original `load_file_diagnostics()` materializes all nonnull records; `lsp_server` initializes `_DISK_DIAGNOSTICS` and reverse map from every decoded slot. This both wastes memory and treats reusable candidates as current dependency state. The replacement must read at most the actual selected path or bounded selected batch and validate it on use. An unselected persisted record contributes no current publication or dependency edges. Keep only current controller record and required proof, not a second reusable in-memory copy of all disk slots. Preserve workspace scan; lazy reuse is not a reason to skip background validation of the authorized universe.

P19-B exact operations on existing store:

```text
load_file_diagnostics(paths: Sequence[str]) -> dict[str, bytes]
save_file_diagnostics(entries: Sequence[DiagnosticWrite]) -> tuple[WriteOutcome, ...]
clear_file_diagnostics(paths) — conditional by expected record digest AND sequence when clearing an observed slot
```

The read path is selected authorized candidate paths only, bounded 64 per operation. `DiagnosticWrite` carries sealed record, captured raw revision, engine epoch, publication generation, capture sequence and dependencies, plus exact committed epoch/revision and current row/context proof as refined in C14/CR09. Queue no raw text. The engine-level `commit_diagnostic_records` wrapper owns currentness before calling guarded store writes. `WriteOutcome` per entry: `written`, `skipped-stale`, `skipped-ineligible`, `storage-failed`. No old no-argument reader or tuple writer compatibility signature after cutover. Exact field/type declaration ownership in the approved models/cache/store boundaries controls; no novel API wire contract. Clear operation of an entire authorized bench is distinct from targeted conditional clear and final trusted command registration belongs WP-06.

##### 7.2 Reuse algorithm in `ValidationService.validate`

1. Capture authorized source/context and resolve effective policy using WP-03 sole entry point. Source read uses P19-A exact acquisition; index expectation and source origin confirmed. Do not consult cache to authorize path; no candidate path expansion or legacy path fallback. Check cancellation before/after I/O and context pinning. If authorized source is unindexed or incomplete, service may perform proven structural evaluation, not claim a persistent hit.
2. For eligible candidate source, ask injected cache reader for only that canonical indexed path (or bounded batch selection at caller). Do not execute DB commands directly inside diagnostics service or create a new cache owner. Read-time storage errors produce sanitized issue; no stale result fallback. Decode strict neutral record as A.5, verify current record/build/key compatibility including actual source digest, scope, authorization and effective policy. Check role/source extent and all branch evidence.
3. Validate every persisted stable observation against actual pinned lookup result/complete negative proof and relevant journal. Check related source authorization, exact revision digest, extent and span validity, using guarded read if required. Unknown, denied, missing, stale or live-only contributor invalidates durable proof; actual denial is protected. Do not compare only primary file stat or entire index revision alone. Replaying all valid observations into current request collector gives hit same invalidation edges as fresh evaluation. Use exact code-point spans from WP-01, check CRLF and appropriate related source; do not convert to LSP/MCP offsets here.
4. Rehydrate **current** neutral result and reconstruct finding keys from current captured source/subject. Rebind every related identity, do not carry previous document instance, action ref, confirmation or old ephemeral capture. Keep identical deterministic finding/coverage/issue semantics. A valid hit runs no rule or primary parser (apart from separately required index preparation). Recheck actual currentness at accepted publication; if structural facts later needed for an action, use current shared parser once at that owner, not an alternate validation engine.
5. Miss runs the existing WP-03 pipeline exactly once with current capture. Cache read/codec/SQLite failures may disable cache for operation/session and report typed issue; normal service executes, not an old validator fallback. Distinguish empty complete result from failed or partial coverage. No previously cached stale findings published because fresh evaluation unavailable.
6. Return neutral result and sealed internal eligibility, if any. Only LSP controller after actual acceptance can queue a write; standalone and embedded MCP use cache read-only. A hit may be republished without rewriting. Controller may preserve current complete/partial observations required for active proof. Cancellation/stale result never updates current record, reverse graph or queue. Recheck current authority before returning related paths. No synchronous callback or transport await under locks.

```mermaid
sequenceDiagram
    participant C as Current capture
    participant S as ValidationService
    participant R as Bounded cache read port
    participant D as Strict neutral codec
    participant F as Shared facts and runner
    participant O as Owning controller
    C->>S: Authorized request and policy context
    S->>R: Read selected canonical slot
    R-->>S: Bounded bytes or miss
    S->>D: Validate schema and stable key
    alt Key and every observation proven current
        D-->>S: Neutral record
        S->>S: Replay observations and rebind identities
    else Ineligible or invalid record
        S->>F: Run existing pipeline once
        F-->>S: Current result and observed proof
    end
    S-->>O: Result with internal eligibility only
    O->>O: Verify current acceptance
```

##### 7.3 Narrow LSP/MCP migration at atomic gate

In `lsp_server.py`, remove initialization all-slot load and old v2 record reuse. Adapt `_compute_diagnostics`/slot read and old publication consumer only to the extent necessary to use the new neutral lazy read proof and safe accepted writer. Preserve actual editor feature behavior, existing cancellation/currentness intent and publication status; do not prematurely replace final message registration, UTF-16/Unicode adapters, host editing or maintenance command wiring. If the old publication consumer cannot express neutral result and currentness safely before WP-06, leave incompatible use disabled until proved rather than retain a second format or enable an unsafe writer. This is a qualification limitation, not permission to omit mandatory diagnostic scope. Obtain narrow atomic admission where an actual additional owner must change. The eventual final transport integration remains WP-06. No automatic registration of `source.fixAll`, no new MCP mutation tool.

In `mcp_protocol.py`, complete WP-02 prepared reference/symbol consumer migration where staged: replace `_get_cached_python` and `_get_cached_js` per-file retained full-analysis maps with compact reference lookup and bounded shared prepared-source access, preserving exact tool output, current page/count/field filter and fallback **authorized scan for uncovered existing reference patterns**. Such a scan is existing semantic behavior, not an old validator fallback. `_make_services` currently caches schema merger and validator; reuse equivalent shared effective schema or request-local specialization preserving `include_behavior` and completeness, no second whole-project persistent merger. Do not change unrelated nonvalidation tool protocol or replace final validation transport early. MCP must not queue/write diagnostic slots, including on cache hit or miss; its existing index refresh uses guarded row accounting as other store writers do. Remove strong references at coherent cutover; do not remove a consumer's actual output merely to shrink cache.

##### 7.4 Tests and edge assertions

- P19-T32: seed a complete valid disk record through actual neutral codec, reopen equivalent saved scope, count source verification and dependency reads; assert zero primary rule invocations/parse on actual hit, exact semantic result including coverage/spans with current identities. Independently create fresh comparable result; equal incorrect adapters alone do not prove correctness.
- P19-T33/T37: complete zero finding still has stable observations; deletion forces miss. Single slot A→B→A; exact scope match and no cross-site reuse. Record count stays one per file.
- P19-T34/T42: no writes from all disallowed result/origin/dependency types or failed storage; invalid record goes through sole fresh service with issue. If actual source rejected, no parser or cache access.
- CR-C-T15: seed many nonempty slots in a disposable store; instrument startup, candidate reads and current reverse map. No `load_file_diagnostics()` without selected paths, no eager decode of every slot, no all-record full memory map. Metadata startup publishes honest `source_index_ready=False`; bounded workspace scan later checks candidates. Verify actual eligible warm hits, not merely count unread slots. Exact installed host performance proof stays WP-07.
- CR-C-T08/T09 and scoped `test_mcp_server.py`: compare existing reference/field usage outputs with source and approved result contract; preserve ordering/total/page and uncovered textual/controller matches, no unbounded cached analyses. Actual shared prepared cache entries/volume counted, active worker refs separate. Keep existing test_server handshake/completion/metadata-stage behavior. Final P19-T76 full transport parity/no-write proof is not closed by a mock or storage-only test.

#### 8. Bounded subtask A.7 — Conditional write, clear, pruning and exact transactional accounting

##### 8.1 What makes a write different from a hit

A valid record can become stale between a worker result, controller acceptance, queue flush and DB commit. The accepted LSP write descriptor binds the exact captured source raw revision, epoch/generation/sequence and stable observations; in addition it must include the exact committed index `(epoch,revision)` associated with the captured immutable disk view, row path/app/kind/content digest and local policy/context/journal proof. A snapshot without demonstrable committed derivation cannot enqueue. Skip persistence rather than disable validation. Local engine counters are not a substitute for another process's committed identity. Cross-process shared writer capability remains false until actual guarded mutations and interleavings prove it. External file changes outside watcher delivery remain a limitation; SQLite is not a filesystem transaction.

##### 8.2 Guarded commit algorithm

Prepare bounded sealed records and any required authorized read proof outside long-held locks. At flush (up to 64 entries), check cancellation, current epoch, current source/document instance and authority; raw content/identity and relevant policy/registry/dependency proof. If filesystem read is needed, perform bounded read outside lock then recheck accepted event sequence and exact identity; no slow parse or I/O under long currentness gate. Under existing engine currentness barrier then store lock, `BEGIN IMMEDIATE`. Verify captured committed epoch/revision against actual `meta` and current canonical row path/app/kind/content digest. Check journal/generation and current relevant proof including context not protected by store. Any mismatch skips old entry; do not rebind to a newer revision or insert a missing row. A changed cross-process revision may conservatively reject even unaffected persistence; do not trigger unrelated full workspace validation because a write skipped.

Only after all guards pass, read current slot size and accepted sequence from transaction state. Use actual record encoded length, not a caller's cached estimate. Apply deterministic bounded eviction and row/aggregate update below. Check final counters and commit; only then return actual `written`. On transaction failure roll back all touched rows, victims and counters; report `storage-failed` for affected writes, no stale retry. Release locks before any controller callback/transport. Queue retains sealed proof, no raw text. Any future retry is fresh validation/capture as appropriate, not resubmission of stale payload.

```mermaid
sequenceDiagram
    participant L as Accepted LSP controller
    participant E as Engine currentness barrier
    participant D as CacheStore transaction
    L->>E: Flush bounded sealed entries
    E->>E: Check local source, journal and authority
    E->>D: Begin immediate with captured token
    D->>D: Compare committed epoch revision and row digest
    alt Proof still current
        D->>D: Read old size and prune bounded victims
        D->>D: Update slot, aggregate and sequence
        D-->>E: Commit written outcome
    else Mismatch or storage failure
        D-->>E: Skip stale or roll back failed write
    end
    E-->>L: Per-entry outcomes after releasing locks
```

##### 8.3 Exact accounting and eviction invariant

Maintain `diagnostics_total_bytes = sum(diagnostics_size)` over nonempty current rows, and empty slot exactly `(NULL,0,NULL)`. For candidate of encoded size `new`, compute `net_total = current_total - target_old_size + new` **inside transaction**. If exceeds 512 MiB, select oldest nonempty victims ordered by `(diagnostics_write_seq,file_path)`, excluding the replacement target. Read at most 64 victim rows per bounded batch. Clear victim payload,size,sequence together, decrement aggregate, retain semantic rows and active publication proof. If cannot safely make room within bounded contract, skip entry; no aggregate overshoot. Assign current `diagnostics_next_write_seq` to accepted target, increment it, set exact size and record, adjust aggregate and commit all at once. Slot-only replacement/prune does not change committed index revision. Read hit does not update sequence; eviction is last **accepted write**, not access mtime. No unbounded recency dictionary. Never delete metadata row to make diagnostic record fit.

Worked arithmetic (illustrative scaled numbers, not new caps): aggregate 100 units, target old size 10, candidate 18, limit 105 → desired 108. Oldest other victim 5 units clears → total becomes 95, then replace target: `95 - 10 + 18 = 103`. Target new sequence s, next sequence s+1. If write fails after victim cleared but before commit, exact original total 100, victim, target, sequence and revision remain after rollback. On actual approved cap use bytes: 512 MiB = 536,870,912; per record 1 MiB = 1,048,576. For unit tests exercise actual bounds without claiming scaled illustration is new release budget. P22 verifies real physical DB+WAL+SHM separately.

For index mutation (A.3), compute deletion/row replacement removed bytes from **current rows in the guarded transaction**. Clear all three columns when row no longer has same exact content/role/owner/payload identity. Active-app pruning and delete subtract sizes, clear_all subtracts all slots. Commit row changes, metadata/fingerprint, revision and aggregate together. Clear all is authoritative row deletion, not clear-diagnostic-cache. A rebuild needs fresh epoch; no sequence reuse in old epoch. A previously queued write to deleted path may not `INSERT` a row. `set_metadata` cannot independently change proof fingerprint. Reopening store validates actual aggregate before further writes.

##### 8.4 Conditional targeted clear and clear-cache primitive

Targeted invalidation clear is best effort but must match expected previous record digest **and** accepted write sequence. Same payload can be written twice with different sequence; a clear of earlier slot must leave newer identical bytes. Read-time proof always validates full current context, so stale unselected slot may remain harmless miss. No bulk rewrite of every slot on app policy or site change merely to delete incompatible candidates. Keep current publication proof until revalidated/retired by controller; persistent slot deletion is not the same as publication invalidation.

Provide existing-store transaction behavior needed by approved `Frappe: Clear Diagnostic Cache`: retire prior write/reuse token generation, clear only diagnostic slot triples, update exact counters, return actual cleared records/payload bytes and typed failure if busy/denied. No delete source/semantic rows, no physical shrink guarantee, no direct deletion of DB file. Guard against in-flight writes across actual ownership/cross-process proof; do not claim success if cannot establish generation and shared guard. Clear does not discard active live buffers or necessary current accepted observations. Keep metadata and eligible current revalidation. The final host command (`frappe-vscode.clearDiagnosticCache`, proposed `frappe/clearDiagnosticCache`) is explicitly WP-06; A implements/proves storage/accounting only, not new trusted UI/RPC registration. The same applies to existing reindex lifecycle and statistics data collection (A.9). Do not add an unapproved meta key to solve cross-process clear unless separately approved; if existing committed-token and clear-generation contract cannot enforce it, record the capability gap and request exact scope decision. A slot-only mutation does not advance index revision; do not secretly change that rule to make a clear test pass.

##### 8.5 Deterministic race and rollback matrix

Use actual SQLite two-store tests in a disposable bench cache with explicit barriers between capture/read, acceptance, queued write and transaction. Do not use wall-clock sleeps as proof, or monkeypatch the exact store compare predicate under test. Inject controlled failure at transaction boundaries. Independently query committed rows and metadata after interleaving/restart. These examples illustrate existing P19-T38–42/T76 and CR-C-T14/T16/T19 / P22-T35 obligations, not new test IDs.

| Scenario | Controlled interleave | Independent expected assertions |
|---|---|---|
| Same-stat edit | Queue A, replace source bytes with same length and original mtime, reconcile exact digest, flush A | `skipped-stale`; changed row digest, old slot cleared/miss; no new row insert. |
| Dependency/policy ABA | Queue at sequence n, accepted dependency/policy changes A→B→A, newer current result accepted | Earlier token refused despite equal final digest; no old publication/slot resurrection. |
| Cross-store row change | Store A captures E/r; B commits authoritative update E/r+1, A writes old entry | Committed token mismatch, no slot/counter/sequence change from A. |
| Cross-store rebuild | A captures old E/r; B rebuilds with fresh epoch even same content/revision number | Reject old epoch proof, old queue not replayed. |
| Missing row/app pruning | Delete path or prune app in B; A tries write | No INSERT, exact removed bytes accounted; metadata remaining unaffected. |
| Same-payload newer write | A sees digest d and seq 4; B writes same bytes d at seq 5; A conditionally clears old | Seq mismatch preserves B slot, total unchanged; digest alone insufficient. |
| Abort after pruning | Force error after victim clear, before replacement commit | All victims/target/counters/sequence/revision rolled back; restart exact aggregate. |
| Startup accounting corruption | Seed inconsistent total or slot size/null/seq, reopen | Writer disabled until bounded authorized reconciliation, not destructive unrelated reset. |
| DB busy / full disk | Hold writer transaction or inject real storage error at owning boundary | Typed `storage-failed`/unavailable; current valid semantic result unaffected; no stale fallback or spin retry. |
| Clear with in-flight write | Retire clear-generation while old accepted writer pending and other store active | No stale resurrection or claimed clear success without proof; cleared count/bytes exact, semantic index and active proof intact. |
| Sequence exhaustion | Seed validated boundary condition in actual store | Block further persistence, no wrap/reset in same epoch; authorized rebuild separate. |

Record Technical verification requirements and actual per-entry outcomes, not `rowcount` alone. Run rollback and restart checks separately from codec malformed record tests. Keep tests hermetic and exact names in P19-D. P22 measured disk/latency gates, WP-06 actual trusted clear command tests and P19-T76 cross-transport parity are later integration evidence, not claims this authoring step can close.

#### 9. Bounded subtask A.8 — Currentness, resource lifetimes, cancellation and recovery

##### 9.1 Keep storage and scheduling bounded under simultaneous work

Storage must not introduce separate task-per-file processing, a second scheduler, or independent full result map. Respect approved P19/P22/RF-P04 budgets (the exact in-plan contract and acceptance sections exact rows) across indexing and diagnostic work. The final workspace scheduler belongs to WP-06; A must supply bounded storage ports and actual ownership limits without expanding that work. B02 covers shared CPU preparation/validation across overlapping indexing, including noninteractive <=3 when LSP active, at most four actual shared CPU slots per engine and host <=8 for two engines; hold slot until real worker exit. No nested pool that steals interactive reserve. One bounded workspace cursor per controller, 512 pending coalesced paths, 64-source selected batches, 256 pending accepted persistence entries, flush <=64, skip persistence on queue full rather than blocking interactive validation. Fairness (max eight high dispatches before eligible lower) and actual controller final tests retain P19-C ownership. Do not schedule entire 100k corpus as separate asyncio tasks or materialize unbounded list of diagnostic records.

Engine retains only committed identity, bounded read leases, active overlay facts and approved prepared caches. B28 64 Python entries/nominal 1M source chars and eight JS entries; no oversize cold object; B25 exact 2,000,000 bytes. No arbitrary aggregate live-buffer cap. Retire unpinned state only after actual worker exit. Preserve existing 1,000,000 current dependency-edge cap (count accepted current proof via indexed SQL + active proof, not a full resident graph); if required proof cannot fit, clear affected publication and report incomplete rather than silently lose edges. SIDX-01 page-cache/WAL and memory qualification additions apply; no full resident index or history.

##### 9.2 Currentness and shutdown boundary

Cancellation check at acquisition boundaries, before/after cache read/decode, between bounded partitions, before expensive preparation, before rule/commit finalization. A native parser may be noninterruptible for one call; cancellation of awaiting future does not imply thread exited. Keep actual worker ownership and capture reference until real exit. A stale result must not write, publish, remove newer current job or replace reverse edges. Do not force-kill an unowned process/thread. Hold existing lock order engine→CacheStore for short guarded commit; never await transport, invoke rule/parser, user callback or network while locked. B30 drain lifecycle: stop new work, revoke epoch, cancel pending write tokens, maintain actual worker accounting until exit, close DB after actual exits. No late results or cache writes. Existing host acknowledgement target separate from worker termination. WP-06 owns actual controller shutdown/registration; A store/cache behavior must preserve revocation/currentness and close under owning lifecycle, not create a second shutdown manager.

```mermaid
flowchart TD
    Work[Accepted captured work] --> Check{Current and authorized?}
    Check -->|No| Stop[Reject result or queued write]
    Check -->|Yes| Batch[One bounded storage batch]
    Batch --> Cancel{Cancellation or scope change observed?}
    Cancel -->|Yes| Retire[Retire token, retain actual worker lease]
    Cancel -->|No| Tx[Short guarded commit]
    Tx --> Outcome[Return actual outcome after locks released]
    Retire --> Exit[Release lease only on worker exit]
    Stop --> Exit
    Outcome --> Exit
```

##### 9.3 Failure handling and no false completeness

| Failure | Behavior in A |
|---|---|
| Busy/locked DB, unavailable storage, disk full | Explicit sanitized cache issue, no false hit; normal sole service evaluates if otherwise eligible. No stale result/legacy cache fallback, no retry loop of stale writes. |
| Corrupt current diagnostic record | Reject whole record, use fresh same service; preserve unrelated semantic index. Do not strip bad evidence. |
| Corrupt/inconsistent row accounting | Disable slot writes; authorized bounded reconciliation needed; do not trust metadata total or reset all storage. |
| Index read interruption or mixed committed token | Refuse durable proof, bounded recapture; partial/unknown coverage explicit, no falsely ready view. |
| Schema released v7 incompatible | Block cutover until approved version; no automatic downgrade or migration shim. |
| Source unreadable, oversize, invalid UTF-8, protected | Typed outcome; no unauthorized read or persistent proof. Tolerant unrelated readers retain existing semantics only within approved read helper. |
| Live buffer changes / closes during disk read | Captured source stale; no disk result overwriting live. Saving still live. Close re-acquires authorized disk currentness. |
| Journal gap/edge exhaustion | Reject affected proof and bounded retry/clear where necessary; explicit incomplete. |
| Denied or revoked scope | Stop new reads, retire refs, remove unauthorized records/publications as approved; no sensitive error/telemetry. |
| Required provider/consumer projection parity unresolved | Preserve necessary semantic value and report gate pending. Do not retain whole trees or create legacy parallel format; stop atomic publication if coherence unavailable. |

Test the actual status and no-store/no-parse/no-publication assertions with controlled race points; do not claim a failing DB always returns zero findings or makes diagnostics unavailable. Resource saturation is not a reason to return complete by omitting work. Warm hit counts exclude reparsed records, current publication proof distinct from slot count. Full performance profile qualification remains WP-07.

#### 10. Bounded subtask A.9 — Atomic consumer cutover, proof receipts, maintenance handoff and stop

##### 10.1 Coherent integration order inside gate A

The A.1–A.8 subsections describe necessary responsibilities, not permission to commit independently visible incompatible models. Before changing the durable format, verify all actual consumers now read canonical compact projections and exact slot records. If the prior producer/consumer work was staged while old representation remains accepted, finish the required admitted migration as one coherent cutover. Use the literal 14-row envelope and smaller actual scope; `bench_graph.py` appears twice for distinct P24/CRC allocations, do not count that as two physical stores. Migrate `index.py` ownership and typed `dependency_tracking.py` observations, `diagnostics/cache.py` pure codec, context/service injection, narrow security helper, and actual slot users in LSP/MCP only as needed. Where `models.py`, other parser/schema owners, host scheduler/test file or version declaration requires change beyond ceiling, stop and obtain exact smallest admission. A compatible prerequisite already done should be reused, not rewritten. Do not call unmodified legacy consumers with new fields and hide failures. No source edits outside actual owner approval; do not run tests or install packages on agent host.

```mermaid
flowchart TD
    Prereq[WP-01 to WP-03 accepted relevant contracts] --> Prep[Prepare exact storage and consumer changes]
    Prep --> Proof{Version and conditional consumer parity proven?}
    Proof -->|No| Hold[Hold cutover and request narrow admission or proof]
    Proof -->|Yes| Commit[One coherent format cutover with guarded transactions]
    Commit --> Verify[Verify shared index, lazy reads and accounting]
    Verify --> Done{Applicable storage gate evidence complete?}
    Done -->|No| Hold
    Done -->|Yes| Rules[WP-R01 through WP-R13 after authorization]
    Rules --> B[WP-04-B prospective proof later]
```

##### 10.2 Maintain existing behavior and tests through the new representation

Use exact P19-D migration obligations (the exact in-plan contract and acceptance sections). Preserve original tests for SQLite WAL/schema rebuild/app pruning, live buffer overlay and paged DTO parity, pinned transaction concurrency and split revisions (supersedes COW object identity), no-op incremental reconcile, site filtering/indexing opted-out apps, prepared schema/graph/diagnostic reuse, old syntax record rejection, early metadata stage filtered reads, tolerant unrelated payload and secure regular-file read, Python index/site/patch/DocType graph. Some original test names contain `v2` or old internals; update assertions to approved current semantics, not keep old format or weaken coverage. Example: `test_metadata_stage_uses_filtered_sqlite_reads_and_site_schemas` in frozen source patches `CacheStore.load_files` and counts early/late queries plus cold/warm parser calls. Adapt to the coherent new bounded read path and independently assert early metadata including selected-site filtered schema, no source symbol until source-ready, then final symbol. Warm digest scan may perform reads but zero unchanged-source parse. Do not remove these assertions to fit a new reader API. `test_diagnostics_refresh_old_syntax_results_from_sqlite` seeds old diagnostic record; assert complete rejection and fresh current syntax, no legacy reader. Full final neutral transport assertions need WP-06; gate A records pending where actual ownership not available. Keep unrelated `test_mcp_server.py` tools, reference semantics and `test_server.py` handshake/completion unchanged; verify the actual admitted narrow cutover.

##### 10.3 Maintenance and observability handoff

The approved CRC maintenance operations have exact meanings, not new UI scope here. Clear Diagnostic Cache clears slots only (see A.7), does not delete semantic rows or guarantee physical shrink. Existing `frappe-vscode.reindexBench` / `frappe/reindex` remains rebuild route, explicit owner confirmation, fresh epoch, authorized index and slots only, reapply live overlays, reject old jobs and honest partial/failure; never delete user files, site database, settings or unrelated caches. A provides coherent existing storage rebuild behavior, WP-06 owns trusted command lifecycle and registration. Show Index Statistics (`frappe-vscode.showIndexStatistics`, proposed `frappe/indexStatistics`) is read-only captured current scope counts by kind, complete/partial/unavailable contributions, actual encoded index and slot bytes/count, physical DB/WAL/SHM, prepared-cache entries/source volume, current publication/reverse edges, hits/misses/evictions and actual RSS when measured. Unknown metric explicit unavailable not zero. No raw source, paths, secrets, telemetry upload or arbitrary path input. Capture exact consistent counts, not mixed commits; no new MCP mutation tools or commands in A. WP-06/WP-07 qualify actual host statistics and clear/rebuild commands. U03 independent intent remains separate, not a cache command or resource-creation permission.

Measure per-kind row count and encoded semantic/diagnostic bytes, actual physical sizes and process memory/parse counts later in qualified local development environment. P22 retains LARGE cold index <=180s, warm unchanged digest verification <=60s, cold full validation <=600s, warm full <=180s, large engine peak <=2 GiB, steady <=1.5 GiB after ten minutes, <=64 MiB settled growth over 1,000 cycles, persistent payload <=512 MiB and physical settled/peak <=2/3 GiB. These are approved gates, not measurements. Reference benchmark includes same authorized inventory and common output comparisons on SMALL/LARGE and real v15 corpus; no speed claims from omitted failures or skipped scope. No arbitrary memory-only mode, new heap cap, forced per-edit VACUUM or auto deletion of unrelated cache directories. WAL checkpoint only under approved existing bounded idle/write-batch threshold; actual physical budget must be measured. If exact threshold or additional limit needs decision, request it rather than pick a new contract.

##### 10.4 local test environment and required evidence

Use P21-C authorized preflight and pinned actual environment. Run only after the files are present. The existing WP-04 targeted command is:

```bash
export PYTHONPATH="$PWD/python${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
python -m pytest python/tests/diagnostics/test_cache.py python/tests/test_bench_engine.py
```

For actual admitted CRC consumer cutover, run targeted collected nodes from `python/tests/test_mcp_server.py` and `python/tests/test_server.py`; verify actual test class and node IDs in assigned checkout, no invented CLI switches. Full integrated P21/P22 gate once per exact candidate/supported cell, not each tiny subtask. Use declared dependencies; do not run tests against real user site data. Exact later tests in `test_service.py`, `test_lsp_diagnostics.py`, `test_mcp_validation.py`, `test_performance.py`, `test_packaging.py`, TypeScript command suites and action cases retain their own path budgets and prerequisites. Do not edit or mark those tests complete under A simply because P19/T routes to B or CRC references them.

Record schema/version and committed-token proof, applicable consumer-parity results, resource measurements and outstanding test limitations.

##### 10.5 Exit conditions and explicit deferred work

Before considering A complete: actual source version choice proven; one coherent schema and compact projection, no old parallel slot reader/format; all applicable consumers preserve contract; strict codec and eligibility; bounded lazy slot access and accepted LSP-only writer path (shared writer enabled only with actual proof); correct cross-process read/transaction/accounting, currentness, no stale resurrection, failure and eviction handling; scoped tests pass or unresolved gate honestly blocks; correct integration scope. Do not bypass missing required proof by claiming store disabled fulfills the entire package. A storage foundation may be authored before actual later full-rule and host evidence, but full WP-04 remains pending until A and B and applicable original acceptance pass. The current P19/C02 route split means many acceptance families are collected at B and later, while A implements foundational behavior; preserve every original identity, not new duplicate case counts.

**Next after the storage foundation is implemented and tested:** WP-R01 (DocType and field diagnostics) through WP-R13, in order. Do not build CandidateOverlay, prospective validation affected closure, action postcondition mapping, fix-all, host effect application, directory scaffolding or U03 receipt implementation here. P19-C limits for prospective proof remain binding later, but this guide does not implement that work. No general architecture change, new storage service, memory-only persistence mode or release action.


### Interfaces and algorithms

Current amended predicates and schemas control. Implement shared dependencies in their owning tasks.

#### P19-validation-cache-and-dependencies — operative technical contract

#### 1. Scope and binding contracts

P18 and its six appendices are approved. P19 specifies the single P03 validation pipeline's captured identities, dependency observation, incremental invalidation, persistent record compatibility, workspace scheduling and prospective action validation. Preserve P05's 86 rules/127 branches, P06's configuration and suppression semantics, P07–P16 predicates, P17/P18's 55 action IDs, and all 855 P06–P18 mandatory acceptance families. P06-D remains deferred reference only. Never run destructive migrations against real user data in tests.

Read together with P19-A — Capture and dependency contracts, P19-B — Persistence and invalidation, P19-C — Scheduling and prospective validation, and P19-D — Acceptance and migration. These form one approval unit. P20 owns exact wire/event adapters, P21 executable verification, P22 measured feasibility and P23 reconciliation. No new public validation method, workspace index, database, runtime scanner, legacy record reader or fallback validator.

#### 2. Source baseline and required changes

The source is the supplied `frappe-vscode-main(2).zip`, not a newer checkout. The following are implementation dispositions, not separate infrastructure to add.

| Existing path / symbol | Observed behavior | Required disposition |
|---|---|---|
| `python/frappe_engine/diagnostic_cache.py` | ContextVar collects `(kind,name)` set; signatures return None for both missing/unsupported; global hooks signature | MOVE/REWRITE into `dependency_tracking.py`; typed observed value and completeness, preserve neutral instrumentation for shared consumers |
| `python/frappe_engine/bench_graph.py:CacheStore` | SQLite WAL, `files.diagnostics_json` single slot, conditional UPDATE on path/mtime/size | Reuse same store and slot; exact digest and current write authorization; remove old codec and schema ALTER compatibility path |
| `bench_graph.py:reconcile_paths`, `_apply_content_delta`, `_publish_visible_snapshot`, `_make_site_snapshot` | Incremental COW contributions, split revisions, metadata-only site refresh; same stat skips read | Emit coherent typed changes including site-only updates and completeness changes; known change events cannot be skipped solely by stat |
| `bench_graph.py:set_buffer`, `remove_buffer`, `get_text`, `editor_view` | Live text wins, snapshot pin alone does not pin registry/roots/buffers; equal text updates version without revision bump | Add P03 capture/read ports; track per-document instance and version even equal text; retain editor consumers |
| `frappe_engine/schema_index.py:EditorSchemas.build`, `changed_doctypes` | Reverse table parents, incremental schema fingerprints; shape omits submittable/fetch_from | Extend relevant semantic shape, completeness/provenance and child dependency propagation |
| `frappe_engine/dep_inspector.py:resolve_symbol` | Prefix observations, external sentinel | Exact lookup outcome plus prefix/exports/source dependencies; preserve existing resolver |
| `frappe_engine/schema_merger.py` | File/binding observations | Extend typed shared capture; no independent schema merger implementation |
| `python/lsp_server.py:_compute_diagnostics` | Old cache accepts stat OR digest; builds LSP diagnostics before freshness gate | Replace with neutral result/cache validation and controller mapping |
| `lsp_server.py:_refresh_changed_inputs`, `_workspace_diagnostics`, `_schedule_diagnostics`, `_publish_diagnostics_async` | Reverse disk map, separate editor dependencies, per-URI timers/tasks, unbounded targeted tasks, 64 writes per batch | One loop-owned controller with bounded queue, delta keys, gated publication and writes; preserve editor dependency refresh |
| `python/mcp_protocol.py:_tool_validate_file` | File text read twice, separate validator | One service invocation and actual captured origin; read-only, no LSP cache/publication ownership |

#### 3. Invariants

- I19-01: source equality is exact captured content and domain, not mtime or object address. Request currentness additionally includes monotonic lifetime/generation tokens; cache compatibility across sessions does not depend on ephemeral tokens.
- I19-02: every semantic observation (positive, proven negative, unknown, including absence and completeness) made by applicability, facts, detectors, suppression or related-location resolution is captured before use; missing instrumentation cannot authorize persistence.
- I19-03: cache records contain complete neutral findings and coverage, never LSP diagnostics, ASTs, raw source bodies, actions or mutable objects. Only authorized complete indexed disk results with stable dependencies may persist. A cache miss uses the same service pipeline, not an alternative implementation.
- I19-04: relevant invalidation is indexed and coalesced; unrelated changes preserve valid results when dependencies and effective context are unchanged. No per-rule whole-bench scans. Unknown impact must be conservatively scoped, never assumed irrelevant.
- I19-05: a stale/cancelled/failed worker cannot publish or persist success. No late write can become a valid record for a superseded capture. Partial results carry coverage and dependency observations, are not persisted, and are not silently clean.
- I19-06: candidate overlays are trusted request-local per-source masked overlays over pinned DB capture, never global buffers, SQLite rows or LSP publications. All affected observations must be evaluated consistently using the existing index delta and schema/hook services, otherwise decline edit.
- I19-07: no authority from cache keys, caller paths, snippets, stale action data or a prior successful read. Recheck trust and containment before use; protect denied contents. No execution or live DB query.
- I19-08: editor participation remains separate from diagnostic configuration. Disabled ordinary rules do not remove metadata or mandatory syntax coverage for eligible source. Existing editor features remain independent.

#### 4. Exact ownership and interfaces

| Production path | Owner contract |
|---|---|
| `python/frappe_engine/models.py` | Neutral AnalysisView, AnalysisSource, revisions, coverage of shared index; CACHE_SCHEMA_VERSION bump when payload changes |
| `python/frappe_engine/dependency_tracking.py` | Shared typed keys/observations, collection and signature resolution; no diagnostics import |
| `python/frappe_engine/bench_graph.py` | Capture/read/guard, SIDX-01 transactional source-owned row deltas, change batch, existing CacheStore storage operations |
| `python/frappe_engine/security.py` | Existing validated path/read guard; narrow verified byte acquisition extension proposed in P19-A |
| `python/frappe_engine/schema_index.py`, `schema_merger.py`, `hook_index.py`, `hooks_evaluator.py`, `dep_inspector.py`, `registry/resolver.py` | Extend existing lookup facts and indexed dependency signatures only |
| `python/frappe_engine/diagnostics/models.py` | CapturedSourceIdentity, CapturedContextIdentity, typed ValidationResult and cache-neutral evidence |
| `python/frappe_engine/diagnostics/context.py` | Capture effective policy and memoized lookups, observation completeness, internal overlay port |
| `python/frappe_engine/diagnostics/cache.py` | CacheKey, CachedValidation, strict codec, compatibility and eligibility; no DB connection |
| `python/frappe_engine/diagnostics/service.py` | Sole validation entry; optional authorized cache candidate check after capture, prepare/run on miss; no storage writes |
| `python/frappe_engine/diagnostics/rules/system.py` | P04 syntax branches unchanged; FR-SYS-002 recipe below |
| `python/frappe_engine/diagnostics/fixes/planner.py`, `edits.py` | Candidate overlay request and exact prospective comparison, never apply |
| `python/frappe_lsp/diagnostics.py` | Loop-owned scheduling, accepted record/publication lifecycle, reverse dependency graph, write batching |
| `python/frappe_lsp/diagnostic_mapping.py`, `code_actions.py`, `python/lsp_server.py` | Map current results, delegate lifecycle and freshness; no duplicate state |
| `python/mcp_protocol.py` | Same service, read-only per-call scope; no duplicate validator |

No new production module beyond P02 reservations. Narrow amendment: `security.py` may be modified only to factor the existing regular-file bounded read into a guarded capture returning byte identity; P22/P24 must include this file's precise disposition. `__init__.py` exports and imports referencing removed diagnostic_cache module updated atomically. Existing public non-diagnostic source-reading behavior remains unchanged.

```python
# shared engine boundary; neutral dataclasses in root models.py
capture_analysis_view(*, site_scoped: bool) -> AnalysisView
read_analysis_source(view: AnalysisView, path: str) -> AnalysisSource
is_analysis_view_current(view: AnalysisView) -> bool
# context manager analysis_view(view) pins same shared view in worker
# headless cache module (pure, supplied current lookup port)
encode_record(record: CachedValidation) -> bytes
decode_record(payload: bytes) -> CachedValidation | None
can_reuse(record: CachedValidation, current: CacheProbe) -> bool
make_record(result: ValidationResult, probe: CacheProbe) -> CachedValidation | None
# controller supplies candidate through an injected read-only cache reader
# service still exposes only validate(request, *, cancellation)
```

Implementation may choose exact internal constructor wiring without introducing a second validate API. Cache reader optional by host composition, never a client-provided record; MCP may omit reader while preserving semantic parity. The service acquires source once, validates candidate under same capture, binds identities to current capture and returns neutral result. Controller owns disk storage writes. Existing non-diagnostic editor lookup observations use the neutral collector through its current callers, not diagnostic results.

#### 5. Remaining system advisory

`FR-SYS-002`, branch `protected-core`, `check_core_modification(input: RuleInput, /) -> tuple[BranchEvaluation, ...]` in `diagnostics/rules/system.py`; capability SOURCE_MAP, SUPPORTED domain, P06 `core-edit` verified role, `all` path profile (authorization and actual core ownership still required), default warning, configurable. No new ID. Verified actual file/document under canonical indexed `frappe` or `erpnext` root and at least one verified non-core custom app in applicable captured catalogue (exclude `frappe`, `erpnext`, `hrms` from custom list per existing logic). Use selected captured scope consistently: membership and completeness required for site-specific claim, bench catalogue in bench scope; when custom presence proven but site membership unknown, do not claim installed membership. If P06 applicability unknown, return partial/unknown, no guessed advisory. `hrms` source itself is not core under this existing predicate. No pathless snippet or context-only snippet advisory (not actual file editing); disk validation of eligible core source preserves existing advisory behavior, does not assert git modifications. No Git invocation. Use zero-length span [0,0) at actual source start, discriminator `protected-core`, reason `core-source-with-custom-apps`, source_role `framework-core`, app exact core name; message "Direct use of core app source '{app}' for customizations may be lost on update; prefer a supported extension point." No list of potentially sensitive paths. Observe ownership, scope catalogue/custom presence and path policy; unrelated source changes do not invalidate. Suppression anchor [0,0) source start only per P06 actual comment grammar, scoped suppression available. Guidance `frappe.fix.review-finding` only plus ordinary P18 policy actions; no automatic override/mixin creation. Authorization denial is protected service issue, never emitted as this rule. P20 maps editor eligibility, P21 verifies syntax/system cases, P23 reconciles exact source reason schema.

#### 6. Acceptance boundary

P19-D defines 76 new mandatory scenario families (not executed), including all earlier infrastructure lifecycle obligations by explicit cross-reference. All numeric resource proposals in P19-B/C are P22 feasibility gates. P06's 100-app/100,000-file targeted policy scenario, P07–P18 per-concern invalidation and action freshness scenarios remain mandatory. No exhaustive deferred P06-D programme added. P23 must review schema field names and reason enumerations; no compatibility aliases.

#### P19-A-capture-and-dependency-contracts — operative technical contract

#### 1. Identity types and canonical encoding

Use frozen slotted dataclasses, enums and tuples. `Digest` is lowercase 64-hex SHA-256 over domain-separated, length-delimited canonical bytes (prefix and payload length encoded as unsigned 64-bit big-endian lengths followed by their bytes); source byte digest over raw bytes with source-byte domain, text digest over exact UTF-8 encoded Unicode string with source-text domain. No Unicode normalization, case folding of source or newline conversion. Canonical structured digest: UTF-8 JSON with sorted string keys, compact separators, ensure_ascii=False, allow_nan=False, no duplicate keys, explicit enum string values, tagged unions (`kind`), ordered sequences preserved, set-like collections explicitly sorted by canonical encoded bytes, no repr/object addresses, arbitrary floats or datetime. Integers for offsets/versions; no bare tuple ambiguity in wire codec. Stable domain prefixes `frappe.source.bytes.v1`, `frappe.source.text.v1`, `frappe.context.v1`, `frappe.dependency.v1`, `frappe.policy.v1`, `frappe.cache.v1`. Use full digests; equality includes constituent typed values where applicable. Existing index BLAKE2b digest may remain for non-diagnostic payload reuse; new exact diagnostic content digests are explicit distinct fields, not interpreted as old hashes. P23 aligns all references to these types.

```python
# root models.py (shared, transport-free)
@dataclass(frozen=True, slots=True)
class DiskRevision:
    canonical_path: str
    file_identity: tuple[int, int] | None  # device/inode or verified platform equivalent
    mtime_ns: int
    size_bytes: int
    byte_digest: Digest
    text_digest: Digest
    encoding: str  # verified utf-8
    newline_kind: Literal['lf','crlf','cr','mixed','none']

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
    language: SourceLanguage  # P04 source classification, not raw extension
    text: str  # request-local only
    revision: SourceRevision
    source_generation: int
```

`CandidateRevision` contains overlay nonce, base authorized revision or proven absent target, candidate text digest. Never persist. `RawRevision` used by P17/P18: DiskRevision (exact bytes, encoding, newline), BufferRevision (instance/version/change generation), HostConfigRevision (trusted target scope, canonical raw-value digest, acknowledgement generation; P20 supplies raw host representation), absence observation (key, authorized parent identity, generation). No edit targeting a path-only source identity. Device/inode absence is explicit; if equivalence cannot be safely enforced at host application, withhold action. Content equality alone is insufficient for application.

`CapturedSourceIdentity` in diagnostics/models.py: canonical path (or nonce virtual identity), source origin, P04 language/role, text digest, raw revision tagged as above, engine epoch and source generation; no raw text. Related locations carry the same type for their own source. `CapturedContextIdentity`: engine epoch, capture sequence, stable bench identity, scope kind, verified site name or explicit unknown, registry semantic digest, parser/config digest, effective per-source policy digest/state, relevant ownership and authorization identity, host lifecycle/site generation. Read lease only in `AnalysisView`, never serialized, full index not retained. Equality of captured identities means full fields equal; cache reuse uses stable projection described P19-B, not dataclass equality of transient captures. On hit rebind every host and related source identity with verified unchanged exact text, revalidate spans/coverage, rebuild finding key from current source and subject; never return old document instance or action reference.

#### 2. Coherent capture and source acquisition

Capture under existing FrappeEngine publication barrier: engine epoch, store epoch, committed index_seq, coverage and overlay generations, selected scope and Bench identity, registry/parser/build/policy/config fingerprints, canonical authorized roots and trust. Begin worker-owned read transaction and read meta immediately; exact identity match before using rows. Capture policy immutable reference in same barrier. No await/file read under long lock; engine→store lock order, no sync callback into controller. Nested analysis_view lookups use same lease and captured overlay; finally close/rollback and restore context after actual exit. Actual currentness uses unpinned live identity plus typed dependency proof, current roots in addition to captured roots; no expanded authority.

Disk read: reuse/factor `security.safe_read_text` bounded regular-file read into internal byte acquisition with canonical/lexical checks, nonempty roots, size limit 2,000,000 bytes inclusive (P22), fstat before/after read and recheck resolved identity/path after read, raw digest, strict UTF-8 decode for diagnostic identity. Existing `safe_read_text` currently uses replacement decoding; preserve non-diagnostic callers' behavior, diagnostic decoding error is explicit failed outcome, no replacement-character cache alias. No second read solely for origin. Capture source/index expected contribution before read and verify exact current indexed diagnostic digest after read; if different, stale, schedule normal reconciliation. Known change events must refresh digest even when stat unchanged; startup scan must validate diagnostic-relevant indexed payload against raw digest before declaring complete (may require reading bytes, not reparsing unchanged content). Hash once per reconciled content revision, reuse existing index payloads only if digest and parse configuration match. The initial digest pass is a deliberate linear I/O cost, not a full parse; subsequent change events scope the work. P22 measures this cost; stat alone is insufficient for exact identity. If source untracked but authorized open file, allow structural facts with incomplete metadata as applicable, nonpersistable. Source limit applies to encoded text for buffers/snippets, reject unencodable surrogate text; preserve CRLF and code-point coordinates. Source buffer change or open/close while disk acquisition in progress invalidates disk capture. Buffer version-only update increments per-document generation even if parsed contribution unchanged; reuse same parsed facts where valid. Snippet path is context only, no read/substitution/registration of that path; independently authorize context path, respect role uncertainty. No pathless snippet persists. Cancellation checks before/after guarded read and before parse.

Index-read coherence: shared lookup must use immutable captured contribution. If extra target text needed, use same guarded capture and verify digest matches selected indexed contribution; unknown or stale on mismatch, not missing. No new full-file cache or AST duplication. Existing parser memoization keyed by exact text+grammar/options may be reused, never share mutable request facts. Use per-app completeness and per-kind readiness rather than boolean `bool(doctypes)`. Known unreadable/denied roots and invalid metadata mark only relevant scope uncertain; no negative proof from partial scan. Database-only site customizations remain outside static scope. For observed access revocation, drop findings/related locations and cache use before reporting; no secret paths in error messages.

#### 3. Typed dependency keys

Shared `dependency_tracking.py` declares closed `DependencyKind` and typed `DependencyKey(kind, partition, identity)` where partition is stable scope identity (bench identity plus bench/site view and verified site name where relevant; full catalogue keys explicitly bench-scoped), identity a tuple of strings tagged by kind, no arbitrary query strings. Keys use the same normalization as actual lookup: paths canonical authorized path, DocType casefold only when the existing lookup does; Python dotted symbols and hook keys case-sensitive; app/site canonical verified identifiers; no strip or case normalization that turns an invalid target into a valid one. Version identities use actual registry inputs and verified version state. Lookup scopes must not conflate site-filtered absence with bench-wide absence.

| Kind | Identity tuple | Signature material (closed projection) |
|---|---|---|
| `source` | path | authorized content digest, role, owner, availability, related span source identity projection |
| `ownership` | path | app identity/root, relative path, file kind, classified role, completeness |
| `app` | app | root, presence, kind, installed state in selected scope, metadata readiness |
| `catalogue` | facet | discovered apps/custom-app presence or relevant name universe and completeness; separate full catalogue and site view |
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
| `report` | app, indexed report identity | exact relevant ReportInfo/provenance, ambiguity/readiness; action-only when P14 requires |
| `registry` | namespace, exact API/hook key or explicit version facet | requested/resolved version, known/unknown and full declaration semantics (roles, forwarding, flags, replacement certification) |
| `policy` | app/root or trusted scope, source relative path | usable/unusable state, effective P06 source semantics (not raw reason/order) |
| `completeness` | app or catalogue scope, capability family | enumeration/parse/readiness/errors summarized by stable codes; no raw secrets |
| `external` | authorized resolver identity | reproducible fingerprint only if verified; otherwise unstable, no persistence |

Whole-catalogue/hook family keys permitted only where actual semantics depend on whole family (e.g. opaque wildcard, conflict global scope), not default for every query. For lookup affected by unknown metadata contributors record relevant completeness partition(s) in addition to exact key. For P07 link chains record each independent target and negative step; P08/P10 symbol re-export observes every attempted prefix and source, including misses; P11 missing patch file observes app+file absence; P14 path-only detectors do not observe unrelated reports; P17/P18 action-specific proof observations separate from diagnostic observations. Registry/policy applicability observations recorded even for skipped branches if change can make them applicable. A stable negative requires complete relevant static universe; absence does not share signature with unknown.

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

Reasons: `resolved`, `absent-in-complete-scope`, `not-installed`, `incomplete-index`, `incomplete-customizations`, `unknown-membership`, `opaque`, `ambiguous`, `denied`, `unreadable`, `unsupported`, `external-unstable`, `budget-exhausted`. Known not-installed is absent for site membership query with specific reason, present for full bench lookup if indexed. `unknown` may have a stable signature of known coverage state for retry/invalidation, never qualifies for persistent record when it affects required evaluation. `denied` has no sensitive signature/path in transport/cache. Distinct semantic states/reasons encoded in digest, not None-as-negative. For proven absence encode key + completeness projection + state/reason (absence of exact name, not digest of every unrelated name). Record actual read result atomically with value returned; do not compute signature from a later snapshot after evaluating. Duplicate key with equal value merges; conflicting observations within capture mark stale/internal context issue, no publish/cache. Collect request-local immutable observations via ContextVar with nested scopes isolated, restore on error/cancel. A shared lookup memo hit must replay its observations into current collector, not bypass instrumentation. Keep `depend_on` neutral port but require typed key and observation from pinned lookup; migrate all call sites atomically. Existing separate editor consumer may use same key signatures, but retains own reverse map and refresh semantics. Never import diagnostics into lower layer.

#### 4. Fingerprint completeness and currentness

`EditorSchemas.build` hashes canonical diagnostic projection of base/linked schema including app/module, all effective field names/types/options/source/custom flags, default, `fetch_from`, depends/mandatory/read-only expression properties, issingle/istable/is_tree/is_submittable, controller/mixin methods/signatures and whitelist provenance, relevant links, property override/completeness/provenance. Include any additional field actually consumed by P07–P18 evidence; use explicit typed projector with exhaustive field review P23, not `repr(schema)`. Include authorized related source digest where spans originate. Parent linked schema depends on child shape via existing table_parents reverse graph; for arbitrary link traversal independently observe each target, no recursive hashing of cyclic graphs. Stable sort unordered maps; preserve ordered hooks/fields where semantics depend on order. Extend existing snapshot maps with signature projections only; do not clone entire index or recompute all schemas on per-file lookup.

Every accepted index/buffer/config change publishes one neutral `ChangeBatch(epoch, from_seq, to_seq, changed_keys, affected_partitions, source_events)` (P19-B). Per-key change generations track observed changes including ABA, not just final value. To avoid storing every conceivable negative key, use bounded sequence journal of exact changed keys and uncertainty partitions; observations from a capture carry its sequence, currentness checks compare current signatures plus all intersecting intervening journal entries (source lifecycle, ownership, relevant key or uncertain partition). Journal gap/overflow means cannot prove unaffected: reject in-flight capture, requeue currently eligible source once, not reuse old action. Unrelated changes with complete nonintersecting journal and equal current observations preserve publishability. Epoch/root/trust/site lifecycle transitions invalidate corresponding request/action captures regardless of equal content; policy reason-only raw changes invalidate config-edit plans but not ordinary findings unless semantic effective policy changes. P19-B/C define batching and specific scope invalidation. No false proof of atomic filesystem snapshot: observation currentness is relative to accepted reconciled engine state plus authorized source read checks; unobserved external edits remain limitation, P20 watcher delivery/P22 verification required.


The shared `SourceRevision` is the tagged union `DiskRevision | BufferRevision | SnippetRevision | CandidateRevision`, defined in `frappe_engine/models.py` after the variants. Shared patch lookup returns this neutral revision, not `CapturedSourceIdentity`; the diagnostic adapter adds role, origin, canonical path, engine epoch and generation. Shared parser/lookup modules never import diagnostic models. `RawRevision` remains the separate edit-precondition union with host config and absence cases.

#### P19-B-persistence-and-invalidation — operative technical contract

#### 1. Storage design

Reuse `bench_graph.py:CacheStore`, its bench-specific SQLite WAL database under extension storage, existing `files` primary key and `diagnostics_json` column. No second database or diagnostic-result table; SIDX-01 normalized observer rows index stable proof of the existing slot. No per-site copy of workspace index. One persistent diagnostic slot per indexed file is deliberate: last eligible complete context replaces slot; a different site or policy can miss, never reuse incorrect context. This trades multi-site warm-hit rate for bounded storage and simplicity. In-memory controller may retain only current publication context, not per-site result histories.

Use the one SIDX-01 normalized schema at the exact authorized version: v7 only after positive evidence that the incompatible v7 format has not been released, or that the assigned v7 schema is identical to the approved normalized schema and its identity is qualified. If a different incompatible v7 was released, or release history/actual database schema cannot be established, stop before any DDL, open-as-writer, deletion, or rewrite; obtain a separately approved exact replacement-version decision where needed. Never automatically choose a next version or treat any arbitrary mismatch as disposable. Define `diagnostics_json TEXT` directly in current `CREATE TABLE files`; remove `ALTER TABLE` old-column reader. Rebuild only an independently identified extension-owned obsolete cache from authorized source; do not read or migrate legacy payloads or old diagnostic results. Perform the existing SIDX-01 guarded atomic schema transition; preserve unrelated storage and non-index settings. Separate diagnostic record format `1` (new tagged schema, not old version-2 LSP record). Future rule-only codec/semantic change invalidates diagnostic slots without forcing index rebuild; shared payload shape change requires shared schema bump. `clear_all`, deletion, force reindex and app pruning clear affected slots through existing transactions. No old code aliases or automatic downgrade path.

```python
@dataclass(frozen=True, slots=True)
class CacheKey:
    record_format: int  # 1
    analysis_build_digest: Digest
    bench_identity: Digest
    canonical_path: str
    source_role: SourceRole
    language: SourceLanguage
    source_text_digest: Digest
    source_byte_digest: Digest
    parser_identity: Digest
    registry_identity: Digest
    scope_kind: Literal['bench','site']
    site_name: str | None
    authorization_identity: Digest
    effective_policy_identity: Digest

@dataclass(frozen=True, slots=True)
class StableObservation:
    key: DependencyKey
    state: Literal['present','absent']
    signature: Digest
    reason: DependencyReason

@dataclass(frozen=True, slots=True)
class CachedValidation:
    key: CacheKey
    findings: tuple[PersistedFinding, ...]
    coverage: CoverageSummary
    issues: tuple[ValidationIssue, ...]
    dependencies: tuple[StableObservation, ...]
    source_extent: int
    record_digest: Digest
```

`analysis_build_digest` is a deterministic build-time/explicit semantic revision over parser/runtime versions, canonical declarations/branch selectors, runner, policy/suppression, evidence codec, rule/fact algorithms and analysis resource profile. P22 defines how packaged build identity is generated; development changes must invalidate via generated identity or explicit version bump checked by P21. Do not use only extension version or registry major. `bench_identity`: canonical bench root or authorized workspace roots (ordered only where semantic), discovered root identities, not transient engine counters. Avoid adding all app order into every key: relevant membership/order changes are exact observations. Authorization projection includes trusted canonical roots and read permissions/trust domain; actual access checked on every reuse. Site switch can miss due to key identity even for structural rules; current publication can survive unrelated same-site metadata/policy changes; P06 specifically requires app-local invalidation. P14's site-switch optimization permitted only if full site-dependent projection and identity remapping are proven; initial single-slot design conservatively invalidates selected site context on switch, not entire index. This deliberate tradeoff is submitted for approval. A raw reason-only policy change does not change effective policy digest.

`PersistedFinding` is P05 closed Finding schema projected to stable source identities (path, role, text digest, source extent, exact subject/primary/evidence/suppression/related spans, rule/branch/evidence discriminators, effective severity, message parameters/rendered sanitized text). No live version, ephemeral finding/action ref, AST, raw full source, raw config, credentials, arbitrary exception text, external path not authorized. Retain surviving branch evidence and complete 127-branch coverage; use same deterministic sort as fresh result. Reconstruct current finding keys and related identities after matching captured source revisions. Record digest covers all fields except digest itself. Codec rejects unknown fields, malformed values, invalid enum/reason/ID/branch mapping, inconsistent status/coverage/counts, duplicate keys, duplicate observations, out-of-bounds ranges, unrecognized build/version, nonfinite numbers and oversize record. No partially decoded result. P23 must reconcile closed evidence schema before codec registration; no aliases. CR24 A01: validate exact branch allowlists on write and read, not the generic subject superset. All four DT-002/missing-field branches forbid `field_kind` even when text-typed or null. An invalid producer record cannot be encoded as complete; a persisted record containing the forbidden key is rejected in full as an ordinary cache miss, even with valid digest and current build. No stripping, partial recovery or migration. DT-007 retains required proven kind. Include the changed exact declaration in `analysis_build_digest` per existing P19/P22 rules; no new storage schema or compatibility reader. Restrict storage to extension-owned directory; SQLite record is not trusted authority and cannot authorize a path or action. Cryptographic digest detects accidental corruption, not malicious tampering by someone with write access; validation checks schema and authorization, action requires fresh proof.

#### 2. Eligibility and reuse algorithm

| Result or origin | Persistent eligibility |
|---|---|
| Complete, authorized, indexed disk, stable observations | Yes, if exact identity and currentness hold |
| Complete with zero findings | Yes; retain observations and coverage |
| Complete with disabled rules or nonapplicable branches | Yes only when coverage is legitimately complete per P05/P06 and relevant policy/applicability observed |
| Partial, failed, rejected, cancelled, stale or not_applicable | No |
| Live buffer, including saved-but-still-open buffer | No |
| Snippet/context-only source or candidate overlay | No |
| Source unindexed or index digest mismatch | No |
| Required unknown, volatile external, denied or untracked dependency | No |
| Any related location from live-only contribution | No |
| Disk source depending on unsaved metadata/symbol/hook/schema contribution | No; even if result complete for visible view |
| Unverified provenance, dependency collection failure, record cap exceeded | No |

Do not persist a disk source whose dependencies observe any live-only state. Mark a dependency volatile if any contributor is overlay-only, including completeness/negative states changed by unsaved buffers; comparing against the disk projection may prove exact equality and stable provenance only if all relevant contributors and related locations are disk-derived. Do not deep-compare entire visible and disk indexes per lookup. Use exact normalized contribution/source identities plus origin markers. Incomplete/volatile outcomes retain bounded active proof or dirty-scope revalidation/clearing, never persisted, never presented as persistent cache hit; no closed-workspace proof mirror.

Reuse procedure in sole `ValidationService.validate`:

1. Capture authorized source and context with P19-A; resolve effective policy. Do not load or parse an untrusted cache entry to decide authorization. Read exactly one candidate slot by authorized indexed path through injected cache reader (controller/host port, no storage ownership in service). Check cancellation.
2. Decode strictly, reject incompatible key/source digests, wrong scope, incomplete coverage, unstable dependency states or unsupported source. Check full stable signature equality for every recorded observation in captured lookup context, including proven negative and related source observations. Verify source extent and code-point range boundaries against captured texts; related locations need authorized exact source/digest and current extent. Replay accepted observations into request collector so hit has same invalidation edges as fresh run. If dependency validation requires missing, stale, denied or unstable reads, miss or protected outcome according to actual access state, never claim clean.
3. If valid, rehydrate neutral current result (no rule run or parse of primary source on hit, except already required index preparation); recheck currentness under publication gate. Do not reuse action plan or previous confirmation. Actions need current facts and evidence proof via same service/context; if provider needs fresh structural evidence, prepare source through existing parser once, not alternative validator.
4. On miss run current pipeline exactly once. Cache read/decode/SQLite failure is sanitized storage issue, not a successful hit; fresh validation is normal service path, not fallback engine. Never use previous stale result. Storage unavailable disables caching for affected operation/session with status/log, does not disable semantic validation. Reject incompatible old formats without converting.
5. Only controller queues a record after current complete result acceptance; service returns result + internally derived eligibility information without writing. A hit may be republished but need not rewrite identical slot; access timestamps not semantic identity.

#### 3. Conditional write and race handling

`CacheStore` keeps one connection and RLock per store. Proposed narrow new storage operations: `load_file_diagnostics(paths: Sequence[str]) -> dict[str, bytes]` bounded batch for authorized candidate paths (no eager deserializing all records); `save_file_diagnostics(entries: Sequence[DiagnosticWrite]) -> tuple[WriteOutcome, ...]`; `clear_file_diagnostics(paths)` conditional by current expected record digest when needed. No unguarded old signature. `DiagnosticWrite` carries sealed record, captured source raw revision, engine epoch, publication generation, capture sequence and dependencies; engine-level wrapper `commit_diagnostic_records` checks same epoch, source-generation, current policy/scope and dependencies, and current source indexed exact digest under shared publication barrier. No raw text in write queue. Recheck current authorization and digest/observed state; if required filesystem read cannot be performed safely or file changed, skip. Guard changes since capture via P19-A journal, no stat-only check. Do not hold lock during slow disk acquisition; after I/O recheck event sequence and exact identity; if race cannot be proven safe, skip. A guard token expires on relevant lifecycle/dependency changes, including ABA.

Existing SQLite conditional UPDATE uses path/mtime/size. Replace with path + current indexed content identity (new `content_digest TEXT NOT NULL` field in `files` schema containing the P19-A raw byte digest for successfully captured source; non-source/unreadable indexed payloads use an explicit empty sentinel never eligible for diagnostic storage, written atomically with payload and stats; not JSON text substring or mtime-only). In same `BEGIN IMMEDIATE` transaction compare row identity, app/kind and digest, then update slot, count changed rows; missing row is skip, never INSERT an unindexed result. Gate engine epoch and current generation before transaction, hold existing publication lock for short guarded DB commit only, release before any callback. Batches capped (see §6); no long-running parse under lock. Return per-entry `written`, `skipped-stale`, `skipped-ineligible`, `storage-failed`. A queued entry with prior sequence is not retargeted to new capture. If another process uses same DB, record from different valid host scope may replace slot, but reuse always verifies full source/context/dependencies; no cross-process atomic workspace freshness guarantee. SQLite serialization and read-time semantic checks prevent stale record from being treated as current. P22 verifies concurrent-store behavior. Never assert that file-system changes are transactionally locked by SQLite.

When index row changes, clear diagnostics slot unless same exact content digest, role, owner and payload semantic identity; dependency changes elsewhere can leave a stale candidate slot on disk but never a valid hit (full signature check). For active affected paths clear slot best-effort guarded by old record digest; avoid mass rewriting all disk records for policy/site changes. A stale queued clear must not delete newer record. No write retry of stale payload. Record storage failure does not suppress valid current findings. Existing cache table pruning handles removal; current authorization controls reuse after roots change. No persistent reverse dependency database; only current active graph in controller.

#### 4. Change batches and reverse observations

Neutral `ChangeBatch` emitted from shared engine changes after atomic DB commit and identity publication, including metadata-only changes: epoch, before/after seq, exact changed keys (with old/new stable projections where available), affected uncertainty partitions, source lifecycle events (path, generation, created/deleted/renamed/changed/open/close, old/new owner), policy scope deltas and readiness state. For bulk changes compare old/new relevant rows transactionally and emit bounded key pages or dirty partitions; no historical full snapshot references. Events from worker threads post to controller loop in sequence; out-of-order, missing sequence or journal overflow invalidates relevant pending captures and coalesces rescan of affected partition. Changes with no proven semantic difference (e.g. unchanged stat read, identical content, policy reason-only) may preserve findings, but raw revision and lifecycle tokens still update action freshness. Every observed A→B→A change gets distinct generation even if final stable hash equals A.

Reuse existing pure contribution producers and SQL source-owned deltas; enumerate old/new typed keys transactionally rather than scan all schema/symbols/hooks on every source change. `changed_doctypes` + `table_parents`, hook chains by exact key, app ownership and module prefix/export maps, indexed assets/patches and report records supply changed keys. A created name includes exact key for prior negative lookup; deleted name includes old key; rename treated delete+create with new identity. Module export additions/changes include all affected attempted prefix observations; related-source span changes include source key. Hook wildcard change includes affected keys or explicit wildcard partition if opaque. Site metadata-only reconcile must publish change batch even if zero file upserts. Registry or grammar change triggers relevant version/capability/applicability partitions; reprepare relevant facts, no unrelated full reindex unless shared payload semantics actually change. Unknown metadata recovery includes completeness key change even if names unchanged.

C05 indexes durable stable slot observations and source/app/partition membership; C11 owns bounded active/queued jobs, accepted current publication/coverage and active editor observations (no full records_by_path, paths_by_key, paths_by_partition, paths_by_app or published_by_uri map of closed workspace). Stable disk slot replacement/eviction/clear transactionally replaces/removes its observer rows. Nonpersistable current publications use bounded active proof or dirty-scope revalidation/clearing with explicit incomplete status as necessary. Affected source first invalidates old result/offer; indexed reverse query intersects exact key and uncertainty partition; compare current signature and generation. Per-app policy uses indexed scope membership and relative path (no extra read); exact 86-rule gate/vector and suppression semantics, raw reason-only invalidates config plans not findings. Bounded journal retains exact relevant policy transitions or marks affected partition unknown; A→B→A rejects stale affected capture, unaffected partition remains valid. Global registry/master change may require bounded complete census; no task per file. Missing observer is not negative proof. Preserve cap/active proof and P19 publication semantics in SIDX-01.

| Change | Candidate scope and action |
|---|---|
| One Python source | Its own result, module/symbol/binding/source observers; negative observers of newly added names |
| Schema field/flag/fetch edit | Exact DocType observers, table parents and direct child/link observers |
| Hook target/signature/whitelist edit | Exact hook registrations and RPC callers observing symbol/chain; no unrelated hook evaluation |
| Patch file create/delete | App patches key and reverse-registration observers; known absence recovery |
| App policy file change | Affected app paths, current site-app layers, effective policy comparison; no index rebuild |
| Invalid policy repaired | Unavailable affected branch coverage reevaluated; mandatory syntax always eligible |
| Site switch | Clear obsolete site-scoped publication, requeue eligible paths under new scope; retain bench shared index, non-diagnostic editor behavior |
| App installed/removed/order change | Membership/chain/schema completeness and ownership observers; source eligibility changes; only actual discovery changes require existing rediscovery |
| App removed/renamed or path moved | Remove old source/edges, clear publication, new ownership/role evaluation |
| Trust/root revoked | Cancel affected work, clear publication and refs, remove active cache candidates; no read under revoked authority |
| Readiness/opaque unknown becomes known | Retry affected partial/negative results via completeness/keys |
| External unstable lookup | No persistence; relevant known watcher event or explicit refresh retries, no constant polling |

No result remains displayed as current after relevant change if it cannot be revalidated: controller clears affected stale publication and schedules latest eligible request; partial current result may publish proven findings with coverage issue. To avoid flicker, an unchanged valid current result stays; never keep stale findings merely because new work is pending. P20 maps explicit status and clear behavior. Startup bounded workspace cursor covers disk candidates not loaded into graph; no need reverse edges for never-validated unpublished source. If a cached entry is later selected, verify at use against current context. No stale disk record resurrection.

#### 5. Core system and policy dependency details

`FR-SYS-002` records source ownership and catalogue custom presence; do not use current app path prefix heuristic on raw lexical path. Custom app addition/removal updates relevant catalogue keys and invalidates applicable core sources even if their source bytes unchanged. Disabled ordinary app diagnostics do not affect catalogue evidence for other apps. `FR-SYS-001` mandatory syntax continues to evaluate eligible files when all ordinary rules disabled or applicable policy invalid; coverage records ordinary unavailable vs disabled exactly. Security/I/O remain protected outcomes, not cacheable findings. P06 app policy absence observation is tracked separately from file source existence; policy path watcher updates only policy provider (do not index policy as hook or schema), strict JSON editor validation still applies to open config file.

#### 6. Proposed bounds (subject to P22)

| Resource | Initial bound | Over-limit disposition |
|---|---:|---|
| Change journal batches per engine | 2,048 | Drop oldest; affected old captures stale, no silent proof |
| Changed key entries retained in journal | 100,000 | Collapse oversized change into explicit uncertainty partition, never lose invalidation |
| Persistent record encoded bytes | 1 MiB | Skip storage, still return current result |
| Observations per persistent record | 2,048 | Skip storage, retain complete evaluation if proof available |
| Conditional write batch | 64 | Split bounded batches |
| Read candidate batch | 64 | Cursor, no eager load-all |
| Active reverse dependency edges | 1,000,000 | Evict unpublished reusable memory entries first; if published tracking cannot fit, clear affected publication and mark workspace incomplete, resume on explicit refresh/change, never silently drop edges |

Resource caps on cache are not caps on correctness: a nonpersistable result may still be complete; if tracking necessary for currentness cannot fit, mark affected publication/workspace incomplete or withhold, never assume complete. P22 measures real memory, latency and operation counts and obtains approved numeric adjustments. No hidden fallback cache or unbounded parallelism. Persisted storage is one slot per file, bounded by eligible file count and record limit; P22 establishes disk budget and pruning policy before release. No new storage service.


#### Transactional record accounting and writer ownership

In v7 add `diagnostics_size INTEGER NOT NULL DEFAULT 0` and `diagnostics_write_seq INTEGER` in the existing files table. Size is exact UTF-8 encoded diagnostics_json bytes; empty slot has size 0 and null sequence. Store a shared monotonically increasing accepted-write sequence and aggregate diagnostic byte total in existing meta storage. All slot replacements, clears, index changes, deletion and pruning update payload, size, sequence and aggregate in the same SQLite transaction; abort leaves all unchanged. Prune deterministic bounded batches ordered by (diagnostics_write_seq, file_path) until the 512 MiB budget is satisfied, without deleting index metadata. On restart validate aggregate against exact rows before permitting writes. Under BEGIN IMMEDIATE compare canonical file row identity, digest, app/kind, and current context/dependency proof; process-local generations cannot establish another process's currentness. Do not enable a shared writer where authoritative row/context proof cannot be enforced. Read-time complete identity and dependency validation remains required, not a transactional filesystem guarantee.

MCP validation (embedded and standalone) may reuse eligible disk cache records but is read-only with respect to diagnostic persistence. The LSP controller alone owns the accepted write queue. This is not a claim of exclusive process ownership of the shared index; cross-process writer feasibility remains a verification gate.


#### C14 — v7 transactional ownership, accounting and stale-write guard

Actual CacheStore in `python/frappe_engine/bench_graph.py` currently creates `meta` and `files` (503–534), saves diagnostics by mtime/size (567–572), mutates/deletes/prunes app rows in `apply_delta` (574–618), and clears rows in `clear_all` (620–623). All these paths must use the same v7 accounting transaction. No standalone `set_metadata` transaction may publish an authoritative index revision after the associated row transaction.

**Schema and metadata:** retain existing files and meta tables. Existing required `content_digest`, `diagnostics_json`, `diagnostics_size`, `diagnostics_write_seq`; empty slot exactly `(NULL,0,NULL)`. Nonempty slot has exact encoded UTF-8 byte length and positive sequence. Reserve meta keys `diagnostics_total_bytes`, `diagnostics_next_write_seq`, `diagnostics_index_epoch`, `diagnostics_index_revision`; store validated nonnegative decimal integer counters (next sequence initially 1), epoch a fresh opaque rebuild identity. Index revision starts at 0 on v7 creation and increases on every committed authoritative indexed mutation (including deletion, force clear, active-app pruning and any metadata/completeness change used for durable proof); slot-only writes do not increment it. Rebuild creates fresh epoch even if revision/digest repeats. Never reuse sequence within an epoch or wrap; exhaustion blocks further persistence until authorized rebuild. Add ordering index on `(diagnostics_write_seq,file_path)` for nonempty slots only, using existing store schema. No second database. Retain P19 record format and P22 payload budget.

**Before enqueue:** capture the exact committed `(epoch,revision)` associated with the immutable index view, row path/app/kind/digest, complete stable dependencies, eligible scope and current local policy/context/journal proof. A snapshot not demonstrably derived from that committed state cannot enqueue a write. Volatile/live/uncommitted or independently unverified cross-process facts remain nonpersistable. Context inputs not protected by the committed index must be independently captured and current under the local gate; cross-process external filesystem or editor state is not assumed transactionally locked. If authority cannot establish this association, skip persistence (not validation). Standalone/embedded MCP never writes diagnostic slots; their ordinary index changes must still increment authoritative revision and account for slot removal.

**Commit:** hold existing engine currentness gate then store lock, `BEGIN IMMEDIATE`. Compare captured epoch/revision to committed meta and current row path/app/kind/content digest; check local journal/generation, policy/registry/authorization and recorded stable dependency proof. Any mismatch => skip old entry, never rebind to new revision; no INSERT for missing file. Cross-process index revision changes may conservatively reject persistence even if irrelevant to the finding; this is a storage decision only, not broad revalidation. If a durable dependency/metadata update bypasses this shared revision, shared writer capability remains false until fixed and verified. Use P19 batch 64 and existing bounded queue; no parsing under lock.

Compute replacement delta from existing slot size, not stale caller estimate. Before inserting a fitting record, select oldest nonempty victims ordered by sequence then canonical path, excluding the target currently replaced, in bounded batches of at most 64; clear each and decrement aggregate, preserving all indexed rows and active proofs. If bounded safe pruning cannot make room for the record, skip that entry; do not publish oversized aggregate. Each accepted replacement sets payload, exact size and next sequence, increments next sequence, and adjusts total in the same transaction. A clear checks expected previous record digest AND sequence; a concurrent replacement with identical bytes but a different sequence is not the same slot. Every index mutation must update its row and clear/preserve all three slot columns together and update aggregate/revision in the same transaction; deletes and clear_all subtract removed bytes, including app pruning; clear_all does not reset sequence or epoch. No metadata-based recency from mtime. All aborts roll back row, counters, pruning and revision together. Corrupt or inconsistent accounting at startup disables slot writes until authorized bounded reconciliation verifies exact sizes and total; never trust old counter or destructively reset unrelated data. Measure actual physical database/WAL separately; no synchronous forced vacuum.

Read-time P19 full authorization, source digest, context and dependency validation remains mandatory, including when another process changes external state after a commit. This contract does not assert global filesystem atomicity. P19-T38–42/T76, P22-T19/T35: require controlled two-store interleaving (including same digest A→B→A, rebuild epoch, index delete and app prune, same-payload newer write, abort after pruning, restart aggregate, storage busy). No tests executed; release gates remain open.


#### CR09 — Committed index read and mutation transaction boundary (C14)

Baseline CacheStore._ensure_schema performs multiple DDL/meta statements then commit, initialize reads analysis_fingerprint and metadata/nonmetadata rows in separate calls and later apply_delta then set_metadata (bench_graph.py lines 503–534, 952, 1026, 1042–49, 1085–88). A per-instance RLock cannot make those separate reads one cross-process snapshot. Refine the CR08 committed-index guard: schema check, v7 creation/rebuild, fresh epoch and initial accounting metadata are one BEGIN IMMEDIATE transaction under the store lock; no partially published version. Read the authoritative index identity, relevant meta (including analysis_fingerprint) and every needed row partition from one SQLite read transaction, capture epoch/revision in that snapshot; finish transaction before expensive parsing. Do not label independently loaded partitions with a later token. Preserve bounded storage/read budgets and no long parse while locked. If a complete snapshot cannot be loaded under existing bounds, refuse durable proof, not invent a token.

Every update derived from an earlier committed row census, including initialize/force reindex/active-app pruning and reconcile_paths, compares the expected committed epoch/revision inside the mutation transaction before changing rows or proof-relevant metadata. On mismatch abandon stale delta, recapture/reconcile using existing bounded scheduler; do not apply stale deletion census or blindly retry old payload. Update analysis_fingerprint in the same authoritative transaction as the row changes that establish it, not a follow-up set_metadata. Proof-relevant metadata-only change increments revision. Commit returns exact new identity; attach it to in-memory disk view only if view incorporates that committed delta and captured input proofs, never to stale/live-overlay view. Slot writes do not change revision. The CR08 sequence+digest clear guard and aggregate/pruning transactions remain intact. A storage busy/error yields existing explicit cache issue and no durable proof. This is design of transactions, not verified SQLite behavior. P19-T38–42/T76 and P22-T19/T35 must include concurrent schema open, mixed-partition read, stale initialize census, metadata fingerprint interleave and stale same-payload clear within existing families, plus rollback and restart accounting. No additional store, migration or file path.

#### CR22 — C14 persistence boundary for authorized amendments

Exact IssueReason.SUPPRESSION_UNAVAILABLE supported in typed issue codec; no partial, unknown, candidate, receipt or hypothetical resource persistence. P07-A exact evidence schemas and C30 range checks reject unknown/mixed fields; build/codec invalidation not migration. New scaffold parent/absence dependencies and accepted saved registration state captured as dependencies; actual resource observations alone trigger normal invalidation. Retain CR08/CR09 committed-index epoch/revision/fingerprint transaction, size/sequence/prune/atomic initialization and raw revision guards. SQLite lock does not prove host parent containment or buffer versions.


### Additional implementation and test paths

| Path | Narrow responsibility |
|---|---|
| `python/tests/diagnostics/test_service.py` | Original named infrastructure assertion test_shared_snapshot_not_mutated; exact source oracle, test-only. |
| `python/tests/diagnostics/test_cache.py` | Original named infrastructure assertion test_noncomplete_and_external_unstable_results_not_persisted; exact source oracle, test-only.; Original named infrastructure assertion test_delayed_write_cannot_resurrect_invalidated_record; exact source oracle, test-only. |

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

Execute tests assigned to `WP-04-A` in [test bindings](../tracking/readiness-test-bindings.csv) and [acceptance closure](../tracking/readiness-route-closure.csv). The exact fixture/oracle records are in the local [verification ledger](../tracking/verification-ledger.csv); [supplemental assertions](../tracking/acceptance-details.csv) retain additional conditions not duplicated in that ledger or the bindings. Parent joins and later-owner proofs remain mandatory. Historical upstream annotations are differential inputs, not current expected extension findings.

<!-- /task -->

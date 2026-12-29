# Diagnostic testing and performance

Tests cover the complete diagnostic catalogue, all branches and providers, upstream parity, version-specific invocation, and failure and cancellation behavior.

[Diagnostics reference](README.md) · [Architecture](architecture.md) · [Validation and caching](validation.md) · [Quick actions](quick-actions.md) · [Developer guide](../dev.md) · [Publishing guide](../publish.md)

Verify the behavior, integration and distribution described in this guide in an isolated, pinned Docker environment. The rule guides contain the predicates and source-backed examples; this guide defines the verification requirements.

**In this guide**

- [What must be verified](#what-must-be-verified)
- [Verification architecture](#verification-architecture)
- [Coverage and test collection](#coverage-and-test-collection)
- [Upstream rule parity](#upstream-rule-parity)
- [Runtime and host verification](#runtime-and-host-verification)
- [Docker-only verification workflow](#docker-only-verification-workflow)
- [Native dependencies and platform packaging](#native-dependencies-and-platform-packaging)
- [Performance and large repositories](#performance-and-large-repositories)
- [Release gates and evidence](#release-gates-and-evidence)
- [Cache retention and consumer parity](#cache-retention-and-consumer-parity)
- [Cache behavior examples](#cache-behavior-examples)
- [Measuring memory and latency](#measuring-memory-and-latency)
- [SQLite regression tests](#sqlite-regression-tests)


## What must be verified

Test the production catalogue independently of registration. Include the 87 rules and 101 branches (5 mandatory `FR-SYS-001` and 96 ordinary), 47 specific and eight shared action providers, and all 50 unique upstream selectors across 50 branch assignments. Run the 166 upstream annotated parameters (86 positive and 80 negative); the reference-only TODO is not an executable oracle.

Cover version-qualified hook forwarding, negative and incomplete evidence, exact source ranges, policy and suppression, provider eligibility and rejection, runtime equivalence, storage and transport concurrency, installed-host behavior, and all existing regression suites.

Do not infer test success from a declaration, identifier, or empty result.

## Verification architecture

```mermaid
flowchart TD
    C[Independent requirement and case inventory] --> U[Native parser, facts, rule and policy tests]
    C --> A[Action plan and rejection tests]
    C --> R[Existing regression tests]
    U --> T[Real LSP and MCP transport]
    U --> O[Pinned upstream parity oracle]
    A --> F[Pinned Frappe runtime contracts]
    A --> H[Actual installed VS Code host]
    T --> G[Integrated release gate]
    O --> G
    F --> G
    H --> G
    R --> G
    P[Native ABI, packaging and measured scale] --> G
    G --> S[Exact artifact sign-off]
```

The existing Python pytest/unittest and Node built-in test runners are retained. The original Python mixed suites and their sample formatting inputs remain in their existing paths. Focused diagnostic tests use real shared parsers and the same headless `ValidationService`; isolated typed-fact unit cases supplement but do not replace real detector coverage. Node helper tests exercise client ports, not actual VS Code host guarantees.

No production Semgrep dependency, alternative parser or compatibility runner is introduced.

### Test ownership and fixtures

| Layer | test location or mechanism |
|---|---|
| Shared registry, runner, policy, spans and facts | `python/tests/diagnostics/test_*.py` |
| Individual rules | `python/tests/diagnostics/rules/test_<category>.py` |
| Planner and transformations | `test_fix_planner.py`, `test_fix_edits.py`, `test_fix_local.py`, `test_fix_cross_file.py` in diagnostics tests |
| Cache and service | `test_cache.py`, `test_service.py` |
| Real protocol | `python/tests/diagnostics/test_lsp_diagnostics.py`, `python/tests/mcp/test_mcp_validation.py`, `python/tests/lsp/test_server_stdio.py`; existing `python/tests/lsp_test_client/` |
| TypeScript helper tests | `typescript/test/diagnostics/diagnosticsSettings.test.ts` (and feature folders under `typescript/test/<feature>/`) via `typescript/test/run_unit_tests.mjs` |
| Actual host | `typescript/test/e2e/suite/diagnostics/diagnosticsAndFixes.e2e.test.ts` (and sibling feature suites under `typescript/test/e2e/suite/`) via `tsconfig.e2e.json` against the `.devcontainer` Frappe Bench |
| Parity and traceability | `python/tests/diagnostics/fixtures/upstream/`, `python/tests/diagnostics/test_semgrep_parity.py` |
| Packaging and performance | `python/tests/architecture/test_packaging.py`, `python/tests/diagnostics/test_diag_perf.py`, `python/tests/storage/test_perf_smoke.py` |

These are specified test owners, not assertions that the files already exist. Synthetic fixtures use isolated authorized temporary benches, explicit site membership, actual source and index contributions, independent expected ranges and deterministic barriers. Fixture code is parsed, not imported or executed. Mutable fixture state is isolated per case. Original Semgrep fixtures are preserved byte-for-byte under their MIT license and are never treated as runtime code.

Actual runtime probes use separately authorized disposable app/site data, never customer data or destructive operations.

### Assertions must establish semantics, not just counts

For each relevant positive, negative and incomplete case, verify the selected domain, path, role, version and branch; canonical finding identity and surviving supports; exact typed evidence/reasons and source spans; severity and policy; related locations; coverage and sanitized issues. Unknown facts or unavailable grammar are not a clean negative. Native and upstream support may overlap, and each suppression direction must be independently verified. Mandatory syntax remains enabled and unsuppressible.

Expected source ranges are calculated independently of production mapping, including UTF-16, astral characters, CRLF and embedded escapes. See [validation and caching](validation.md) for lifecycle and freshness semantics.

Action tests verify exact provider, surviving evidence, typed choice and proof, plan identity, expected edits, prospective postconditions and no-write rejection. A passing rejection or withholding test is not evidence of an available executable action. Only actual supported host and runtime contracts certify application. See [quick actions](quick-actions.md) for all 55 providers, guarded application and explicit document-only Fix All.

## Coverage and test collection

Keep the expected test inventory independent of the production registry. Map each required behavior to collected test nodes and parameters with explicit expected outcomes. A missing, skipped or blocked test is not a pass. Validate all 87 rules, 101 branches and 55 providers, including shared action rejection and all three permitted Fix All variants.

The local implementation test contracts contain the complete case inventory; do not infer coverage from the number of test functions.
```mermaid
flowchart LR
    F[Stable family ID] --> N[Actual collected test node]
    F --> P[Required parameters]
    P --> N
    N --> E[Exact environment and artifact evidence]
    E --> V{Required result satisfied?}
    V -->|Yes| A[Record pass for that obligation]
    V -->|No or unavailable| B[Fail or block the gate]
```

## Upstream rule parity

The supplied `frappe/semgrep-rules` snapshot is revision `81a6e3d47a328249e8ddf04c586e493dd5553002`, archive SHA-256 `1a649c9b715a44760ba2a16e9285c2fb2418bb57aca8598c1f6746ceb3a59931`. The pinned version of the Semgrep executable and its isolated dependency environment remain unresolved. Use the exact original YAML and annotations, not rewritten fixtures or a moving upstream branch. Preserve the original source path in oracle comparisons, including path-exclusion discrepancies. The single TODO is reference-only.

| Source group | Positive | Negative |
|---|---:|---:|
| Code quality | 2 | 13 |
| Correctness | 30 | 25 |
| Hooks/reports | 4 | 5 |
| Security | 15 | 14 |
| Translation/UX | 35 | 23 |
| Total | 86 | 80 |

```mermaid
flowchart TD
    S[Original hashed upstream inputs] --> O[Isolated pinned Semgrep oracle]
    S --> N[Native authorized fixture context]
    O --> D[Compare exact selector and occurrence]
    N --> D
    D --> A{Difference explicitly authorized?}
    A -->|Yes| R[Record exact intended deviation]
    A -->|No| B[Investigate and block unexplained delta]
```

The native rules are intentionally not a text-pattern clone. Examples of approved differences include lexical identity proof instead of bare spelling, branch-local path filters, verified embedded JSON roles, actual form receiver and report containment, separate native and upstream evidence, and incomplete-coverage semantics. The complete rule parity and runtime contracts/catalogue and upstream reference matrices and category guides govern each difference. Synthetic cases for selectors lacking annotated fixtures remain separate from upstream originals.

The 50 selector assignments must all be exercised. Native parity does not certify runtime equivalence, and original oracle failures must be retained rather than masked.

## Runtime and host verification

The supported release matrix must be established with immutable Frappe/ERPNext/app commits, interpreter, database, client assets and host versions. Synthetic version registry changes test version algebra, not actual released framework behavior. Each required runtime contract has positive and incompatible examples. Unknown equivalence withholds executable actions without erasing independent proven diagnostics.

| Required runtime cases | Dependent family/contracts |
| --- | --- |
| Python grammar accepted/rejected syntax and Parso support; actual Python 3.11–3.14 relevant combinations | shared analysis and parsers, diagnostic rule contracts, performance and packaging contracts |
| DocType flags/Single read/write scalar return, list/map overloads, child metadata, get_doc dict vs kwargs | DocType and field diagnostics, code-quality diagnostics QL-003, quick-action provider contracts single/get-doc |
| Hook signatures, lifecycle events, scheduler modes, effective controller overrides/mixins order and private overrides, static re-export meaning | hook diagnostics, Python diagnostics, JavaScript diagnostics, hook and report diagnostics, quick-action provider contracts |
| Python API availability/deprecation/keyword replacements, forwarding mappings vs framework kwargs, enqueue job args | Python diagnostics, quick-action provider contracts; exact release metadata |
| JS frappe.call/xcall/frm.call positional and options overloads, controller dispatch, app_uses_json lookup only, forwarded keys and args | JavaScript diagnostics, quick-action provider contracts; actual client and Python endpoint |
| Patch registration formats, sections, exact execution key suffix, inline execute grammar, finally/continuation uncertainties, zero-arg execute invocation | patch and fixture contracts, quick-action provider contracts; disposable site or source-only pending |
| Fixture doctype/dt precedence and filters/or_filters semantics, empty collections vs RHS | patch and fixture contracts, quick-action provider contracts |
| in_list vs includes; builtin dict construction evaluation/overload; permission throw semantics | code-quality diagnostics, quick-action provider contracts |
| Lifecycle persistence and db_set/save value identity, commit and enqueue timing, cache/local proxy, query builder ordering | Frappe correctness diagnostics, quick-action provider contracts; harmless fixture docs/intercept side effects |
| Report Select option labels/values, saved/default filter serialization and actual report server payload | hook and report diagnostics, quick-action provider contracts; real client control |
| SQL value parameter binding (per supported DB dialect), format escaping and argument mapping, no identifier rewriting | Python diagnostics/security diagnostics, quick-action provider contracts; read-only harmless query |
| Whitelist decorator forms, annotation conversion, rate-limiter identity and signature, guest handling, safe HTTP method defaults and timing flags, test-only decorator | security diagnostics, quick-action provider contracts; isolated endpoint, no public exposure |
| Translation format placeholders, literal escaping/whitespace, Python/JS evaluation order, label return semantics and embedded JSON source | translation and UX diagnostics, quick-action provider contracts; synthetic catalogue, no mutation of customer translations |
| All three Fix All semantic-equivalence certificates (API/hook/keyword) including negative incompatible version or shape | quick-action architecture/quick-action provider contracts; no action enabled on missing certificate |

### Actual host capabilities

The minimum declared VS Code host is 1.109.0; an additional exact supported host version is still required. Record the actual host executable/commit, OS and architecture, extension-host topology, Node and Python runtime, trust state, and exact installed VSIX hash.

Use isolated profile and extension directories; enable the exact required Python extension. Testing the development checkout or mocking `vscode` does not establish release behavior. Windows UI connected to Linux remote uses the Linux server extension-host payload, not the UI's platform.

The required host checks include actual document instance/version guards and stale/ABA races at the receiving edit boundary; guarded multi-file/resource/config operations where supported; command intent and explicit confirmation; manual Fix All registration with no `source.fixAll` provider; independent scaffold capabilities and receipts. A successful one-buffer `TextEditor.edit` probe is not a certificate for arbitrary atomic multi-file edits. Proving a denial path does not close an unsupported functionality gate.

Unknown or failed capability stays disabled; changes require explicit approval rather than a fallback implementation.

Actual LSP stdio and HTTP/stdio MCP tests establish UTF-16 versus Unicode code-point mapping, structured evidence, response limits, actual session isolation, cancellation, restart, and clean shutdown. Real SQLite tests establish v7 rebuild, conditional writes and consistency; no legacy migration. Controlled event barriers, not sleep-based timing assumptions, verify races. No analyzed workspace code is executed by validation.

## Docker-only verification workflow

All commands are for execution in an isolated pinned Docker service. The existing development Compose service uses moving defaults (`bench:latest`, MariaDB 11.8, Redis alpine and a Frappe branch); that is not an immutable release environment.

Never rerun provisioning against the owner's existing bench volume. Resolve the pin manifest and verify candidate tree, lock hashes, mounts and tool versions first. Installation and lock maintenance are separate authorized activities. Missing pin, host binary, wheel or probe means BLOCKED.

Do not run original setup/build sessions that regenerate locks during exact-verification.

For an already provisioned, verified candidate environment, the existing test runner commands remain:

```bash
# Inside the owner-authorized Docker shell at the candidate checkout.
set -euo pipefail
export PYTHONPATH="$PWD/python${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
EVIDENCE="$(mktemp -d /tmp/frappe-diagnostics-evidence.XXXXXX)"
python -m pytest python/tests --collect-only -q > "$EVIDENCE/pytest-collection.txt"
# Focused example after the corresponding tests exist:
python -m pytest python/tests/diagnostics/test_registry.py python/tests/diagnostics/test_runner.py --junitxml="$EVIDENCE/targeted.xml"
# Final integrated gate on the exact candidate:
python -m pytest python/tests --junitxml="$EVIDENCE/pytest-full.xml"
npm run typecheck
npm run lint
npm test | tee "$EVIDENCE/node-tap.txt"
```

Run baseline regression measurements in the identical pinned environment and the integrated suite once on the exact release candidate; reuse targeted evidence only when candidate/environment and affected dependency scope demonstrably agree. Full oracle, host, native staging and release command contracts are retained in development requirements. No current command is claimed to have executed.

## Native dependencies and platform packaging

The selected candidate pair is `tree-sitter==0.25.2` and `tree-sitter-javascript==0.25.0`; these are conditional pins, not a claim that import, grammar ABI or every target works. Existing pure runtime pins and the existing Node lock remain the baseline. The exact wheel names, artifact hashes, Python SOABI, grammar ABI, Node/npm/build tool patch versions and runtime/host pins must be verified before release.

See the original release metadata for [Tree-sitter binding](https://pypi.org/project/tree-sitter/0.25.2/#files) and [JavaScript grammar](https://pypi.org/project/tree-sitter-javascript/0.25.0/#files); public wheel availability does not prove import compatibility. No dependency installation at activation, no sdist fallback, no environment override of the native pair and no legacy scanner.

| Target | Binding wheel platform family | Grammar platform family | Release disposition |
|---|---|---|---|
| linux-x64 | manylinux x86_64 glibc >=2.17 | manylinux x86_64 | Primary Docker host candidate; four minors required |
| linux-arm64 | manylinux aarch64 glibc >=2.17 | manylinux aarch64 | Candidate, requires actual ARM64 Docker worker and host |
| win32-x64 | win_amd64 | win_amd64 | Candidate, native Windows evidence blocked by current Linux-only Docker verification setup |
| win32-arm64 | win_arm64 | win_arm64 | Candidate, actual Windows ARM64 host required |
| darwin-x64 | macosx x86_64 (3.14 binding minimum 10.13) | macosx x86_64 | Candidate, actual macOS host evidence not available under current Docker scope |
| darwin-arm64 | macosx_11_0_arm64 | macosx_11_0_arm64 | Candidate, actual macOS host evidence not available under current Docker scope |
| alpine-x64 | musllinux_1_2_x86_64 | musllinux_1_2_x86_64 | Metadata candidate only, proposed excluded from first release pending host/bench verification |
| alpine-arm64 | No matching binding wheel in listed 0.25.2 release | musllinux_1_2_aarch64 | Unsupported by selected pair; no sdist fallback |
| linux-armhf / web / 32-bit | No supported selected matrix | Not sufficient | Unsupported, explicit product scope decision |
| PyPy, free-threaded CPython, CPython outside 3.11–3.14 | Not selected | Not sufficient | Unsupported native runtime, no ABI guessing |

For the six mainstream targets, the required matrix is 24 regular CPython binding cells (3.11–3.14) and six compatible grammar wheel selections. Each claimed target requires actual native imports in all four minors and actual host verification. Alpine x64 remains a metadata candidate excluded from the first release pending evidence; Alpine ARM64, 32-bit/web, PyPy, free-threaded or out-of-range CPython are not supported by the selected pair.

A Windows/macOS artifact staged from Linux is not tested native support. Do not release a subset without explicit approval of scope.

```mermaid
flowchart TD
    A[Exact pinned wheel lock and environment pins] --> B[Fresh isolated target staging]
    B --> P[Pure Python runtime bundle]
    B --> N[Four CPython native binding payloads]
    B --> G[One matching grammar payload]
    P --> V[Target-specific VSIX and manifest]
    N --> V
    G --> V
    V --> I[Verify final archive and installed paths]
    I --> H[Actual native and installed host tests]
    H --> S[Retain exact artifact hash for approval]
```

The shared bootstrap uses the actual server interpreter and target manifest, checks selected payload paths and digests, module origin, exact versions and grammar compatibility; do not select a different minor after a failure. Candidate bundle layout: `bundled/libs/` for pure packages, `bundled/native/manifest.json`, target-specific `cp311`, `cp312`, `cp313`, `cp314` and `grammar` roots, including required distribution metadata and licenses. SQLite stays stdlib `sqlite3`; record actual WAL/locking/runtime behavior.

Use verified offline wheel staging and `npm ci --offline` after approved artifact preparation. No lock regeneration during verification. Two fresh stages compare canonical sorted file/content hashes and permissions; raw ZIP hashes are recorded separately. A timestamp difference does not justify claiming byte reproducibility. Check the actual VSIX and installed paths, not only `vsce ls`.

Retain runtime code, compiled extension, existing supported public documentation and skills according to the approved package allowlist, required manifest, registry assets, native and pure dependency metadata and notices. Exclude test and benchmark inputs, Semgrep oracle and fixtures, test dependencies, requirements and implementation plans, build-only tools and raw wheelhouse, unrelated target binaries, caches, workspace data/secrets and dev files.

The existing original developer/publishing documentation remains intact; release staging must implement the performance and packaging contracts target-aware contract rather than blindly invoking the legacy pure-bundle build.

## Performance and large repositories

### Measurement protocol and corpora

The reference profile is Linux x64 native Docker, 4 vCPU quota, 8 GiB memory, local SSD-backed volume, four validation workers and no competing workloads. Record actual CPU, filesystem, cgroup, versions and corpus hash. Compare the exact original source archive and candidate on identical pinned comparable editor operations; legacy diagnostics have different scope, so do not equate finding counts.

Measure cold fresh disposable database and unchanged warm cache separately; do not claim cold OS page cache without evidence. Use three independent cold and warm workspace runs; interactive measurements use five warmups followed by 100 measured requests per language/operation, nearest-rank p95 and maximum. Retain all samples, failure statuses and reasons.

No selective successful reruns.

| Corpus | Deterministic input | Required purpose |
|---|---|---|
| BASE | Exact supplied extension and original fixture trees, same pinned disposable bench where applicable | Existing regression and common feature comparison |
| PARITY | catalogue and upstream reference original fixtures, 166 mandatory annotations; TODO reference only; verification and parity contracts cases | Exact branch and action semantics, never performance-only substitute |
| SMALL | Generator seed 2201, 10 apps × 100 files, same distribution scaled below | Development smoke; not release scale substitute |
| LARGE | Generator seed 2201, 100 apps × 1,000 diagnostic-eligible files exactly | Required 100k operation and resource workload |
| LIMIT | Deterministic generated large source, deep/invalid syntax, high fanout, oversized record and queues | Explicit limit handling, not expected all-complete |
| REAL | Owner-approved immutable Frappe/ERPNext/app corpus, no private data | Representative real workload; unavailable pins => blocked |

LARGE uses seed 2201, exactly 100 apps and 100,000 eligible files: 60,000 Python, 25,000 JavaScript, 14,900 JSON and 100 patch lists. Each app has 100 DocTypes with 12 fields and 49 fixture/metadata JSON files, verified site membership, explicit known missing references, exact selected dependency consumers, and deterministic known-finding/clean expectations. Size distribution is 90,000 files of 1–4 KiB, 9,000 of 4–16 KiB and 1,000 of 16–64 KiB. Non-diagnostic metadata is counted separately.

SMALL has 10 apps and 1,000 files. Preserve separate original 100k patch stress variants; LARGE does not replace them. Pin generated corpus and expected-result manifest before measurement.

### Required operation counts

| Workload | Required bound / outcome |
|---|---|
| Cold LARGE | Exactly one authoritative acquisition per validation capture; no repeated parse for consumers of the same retained prepared revision; shared fact provider once per capture. Count index-stage preparation separately, as explained below. |
| Warm unchanged LARGE | 100k content verification reads as eligible (plus declared metadata reads); zero unchanged source reparse when persistent payload/result compatible; 100% eligible persisted result hits when within disk/edge budgets |
| One app severity policy | Read affected policy once, <=1,000 affected candidate files, zero unrelated parse/revalidation/rebuild |
| Ten schema consumers | Revalidate exact affected dependency consumer closure plus changed schema, zero unrelated consumers; report counts per key |
| Negative lookup recovery | Exact ten consumers revalidated, no full text scan |
| Single buffer edit | One parse per retained live revision across completion/hover/tokens/validation, no per-rule parse; no unrelated file reads |
| Registry-only change | Reuse syntax tree, recompute affected facts/results; no unnecessary syntax parse |
| Workspace queue | <=512 pending, <=4 actual running, one cursor, 64-source batch, reserve interactive slot; max 8 high dispatches before lower eligible dispatch |
| Action candidate | <=8 targets/256 replacements, closure <=64 sources/8 MiB, no global index mutation or persistence |
| Source unchanged size/mtime | Digest change observed, no stale cache hit |
| Journal or edge saturation | Explicit partial/withheld publication, no dropped proof treated as current |

Count index-stage and validation-stage acquisitions/parses independently. Reuse each retained prepared revision; eviction or a separate capture may require reacquisition. Do not retain 100,000 complete syntax trees to meet a global counter. One parse per capture or retained live revision, no per-rule parse, and no unrelated reparse on targeted changes remain controlling. Measure physical reads, digest bytes and logical captures separately. No semantic or coverage compromise to reach latency ceilings.

### Target ceilings - not measurements

| Metric on reference profile | release ceiling |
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

```mermaid
flowchart LR
    C[Fixed corpus and environment] --> B[Baseline common operations]
    C --> I[Cold candidate index]
    I --> V[Cold validation]
    V --> W[Warm unchanged verification]
    W --> T[Targeted change and concurrent load]
    B --> M[Raw samples and operation counts]
    T --> M
    M --> G{All semantic and measured ceilings satisfied?}
    G -->|No| F[Record failure and investigate]
    G -->|Yes| P[ scale evidence]
```

Measure actual process RSS including native allocations and process-tree increment; report queued/running jobs, bytes, parse/fact/rule counts, cache hits/misses and writes, dependency edges, stale/cancelled publications, action closure, DB/WAL/SHM and package sizes. A cancelled worker retains its slot until actual exit. The payload retention budget is 512 MiB per bench, transactionally enforced in the existing SQLite v7 store: prune only diagnostic records in deterministic accepted-write sequence/path order, not index metadata or live proof.

Eviction is a cache miss; persistence saturation or disk failure must not return old records. See [validation and caching](validation.md) for exact identity, concurrency and failure contracts.

### Resource ceilings and failure behavior

| Owner | Bound | Required over-limit behavior |
|---|---|---|
| source acquisition and identity/validation and cache contracts | 2,000,000 UTF-8 source bytes | Explicit resource issue; no truncated analysis |
| python and source coordinates | Existing Python cache 64 entries / 1M characters plus live weak references | Evict unowned entries; retain active captures, measure memory |
| shared analysis and parsers/Python diagnostics | One parse per captured source/grammar; request-local memoization | No repeated per-rule parse or fallback |
| hook diagnostics/security diagnostics | Five-hop static re-export resolution | Unknown/partial, not absent |
| Python diagnostics/Frappe correctness diagnostics/security diagnostics | 4,096 flow transfer steps and 128 tracked identities per function | Partial proof; no speculative resolution |
| JavaScript diagnostics | 128 class identities / 4,096 merge operations | Explicit incomplete controller lookup |
| Frappe correctness diagnostics | 128 pending mutation obligations, one helper depth | Partial; no unbounded traversal |
| Frappe correctness diagnostics/hook and report diagnostics/security diagnostics | 4,096 entries per relevant container | Partial; no silent truncation |
| quick-action architecture/quick-action provider contracts | 64 findings/request, 20 candidates/provider, 100 Fix All findings | Reject over-limit request; no partial Fix All |
| quick-action architecture/quick-action provider contracts | 256 replacements, 8 targets, 2 MiB edited source, 256 references/session | Reject plan or expire bounded reference; no incomplete edit |
| persistence and invalidation | 2,048 journal batches, 100,000 changed keys | Old capture stale/uncertain; no false currentness |
| persistence and invalidation | 1 MiB record, 2,048 observations/record | Nonpersistable result if current proof complete |
| persistence and invalidation | 1,000,000 active reverse edges | Evict reusable unpublished; clear/mark affected coverage if proof cannot fit |
| persistence and invalidation/C | 64 read/write batch, 256 pending persistence writes | Skip storage on saturation; bounded cursor |
| scheduling and prospective validation/LSP and MCP integration contracts | 4 actual workers, one interactive reserve, 512 jobs, 64 workspace batch, one cursor | Coalesce, dirty partition cursor; actual exit releases slot |
| scheduling and prospective validation | 150 ms open-buffer change debounce, save/open 0 ms after reconciliation | Coalesce current revisions, do not publish stale |
| scheduling and prospective validation | 8 consecutive high-priority dispatches | Fair lower-priority dispatch when eligible |
| scheduling and prospective validation | 64 candidate closure sources, 8 MiB closure bytes | Withhold when closure proof unavailable |
| diagnostic publication and events | 512 watcher paths per batch; debounce 250 ms/max delay 1,000 ms; overflow reconciliation; progress ≤4/s | No dropped events, terminal event preserved |
| settings mcp and lifecycle | 2 MiB request body/stdio line and startup settings file, 32 ordinary stdio messages, 64 KiB response text | Reject/drain oversized input, whole-record omission counters |
| performance corpora and budgets new | 512 MiB diagnostics payload per bench | Bounded pruning, skip storage safely |

These ceilings supplement, never replace, the more specific rule, policy, parser, transport and prospective-validation limits in their owning contracts. Reject, withhold or mark affected coverage partial as prescribed; no silent truncation or false completeness. MCP router keeps the transaction-owned payload aggregate, committed revision and exact slot columns. The physical SQLite size budget is measured separately from the logical payload. A changed cross-process revision skips persistence, not validation.

Parser retention follows the authorized captured-revision boundary; missing host and runtime evidence remains a release blocker.

## Release gates and evidence

| Gate | Required evidence | Failure disposition |
|---|---|---|
| V1 Collection and coverage | Every mandatory family mapped to actual collected case(s); earlier contracts and existing suites preserved; no orphan registry entries | Stop before interpreting pass counts |
| V2 Native semantics | Exact matches, evidence, coverage, suppression, source spans, policy and unknown behavior; all 101 branches | Correct implementation or approved spec correction |
| V3 Upstream parity | Original 166 annotated parameters plus every selector's synthetic missing-fixture coverage; pinned oracle differential and approved deviations | No unexplained delta |
| V4 Runtime semantics | Pinned framework and DB/client contracts for every enabled runtime-dependent action or predicate | Withhold action; unresolved obligation not completed |
| V5 Host and transport | Actual LSP/MCP, host race/guard tests, scoped cancellation, config and creation/command support | Keep capability false; resolve required functionality via explicit owner approval |
| V6 Regression and scale | Full existing tests, all mandatory operation-count checks, performance and packaging contracts benchmarks and native packaging | No release with unexplained regression |
| V7 Candidate sign-off | Exact package hash, source and lock pins, complete acceptance manifest, diagnostic evidence contracts and source compatibility and cache retention contracts approved | No implementation/release claim |


Interpret gate status explicitly: collected, pass, fail, blocked, unexecuted or justified not applicable. Skip/xfail, mock-only success and a missing result are not a passed required gate. A changed candidate, lock, runtime, host or artifact invalidates affected certificates until verified again.

Preserve source tree and artifact digests, immutable environment pins, actual node/parameter results, elapsed times, commands and return codes, source/lock/wheel/package manifests, runtime and host certificates, benchmark samples and operation counts, sanitized logs. Store outside the checkout; no secrets or telemetry uploads. An acceptance case that proves safe withholding cannot certify a supported executable operation.

```mermaid
flowchart TD
    C[Exact clean ] --> E[All required test, runtime and host evidence]
    E --> P[Verified target VSIX hash]
    P --> G{Every required gate and scope decision ?}
    G -->|No| B[Block release; retain evidence]
    G -->|Yes| A[Explicit release authorization]
    A --> S[Publish the same verified artifact]
```

CI never publishes; tag/version/channel validation and explicit release authorization remain mandatory. No rebuild inside the publishing job, no universal fallback VSIX, no mixed legacy/native parser and no automatic scope reduction. Verify every claimed target; rollback is a separately approved prior release, not a mixed implementation. Missing immutable framework/host/oracle/toolchain pins, unverified resource/configuration guards and unresolved qualification findings are not completed gates.

The exact correction-specific acceptance subcases are preserved (manual Fix All, evidence/selector and receiver refinements, and guarded independent scaffold).  

## Cache retention and consumer parity

## Cache behavior examples

Exercise these cache-retention and consumer-equivalence cases in addition to the normal rule and provider suites. Verify semantic results and storage behavior independently, with both positive and negative evidence.

| Area | Test setup | Mandatory expected outcome |
| --- | --- | --- |
| cache retention contracts | Cold index known Python, JS, hooks, patches, fixture and metadata samples; inspect persistent encoded records | No full raw source/tree/analysis or duplicated Python symbol representations; retained semantic projection round trips exactly; no live/candidate storage |
| cache retention contracts | Compare old/new symbol resolution, endpoint search, completion, hover, definition and signature help including classes, methods, aliases and package imports | Same public facts/order and verified source locations; parameter kind, decorator, docstring and guest/whitelist semantics preserved |
| cache retention contracts | Resolve module variable with large literal and raw RHS; mutate source during acquisition | Correct raw/value via exact source or honest stale/unknown result; no persistent raw RHS copy |
| cache retention contracts | Base DocType plus ordered multiple-app Custom Fields and Property Setters, duplicates, missing/null, unknown property | Equivalent effective schema, field order, link/child graph, permissions, provenance and compressor output |
| cache retention contracts | Non-Custom Field fixture, envelope default target, invalid JSON/partial fixture and unknown records | Preserve invalidation target census; fixture diagnostics read source; incomplete remains incomplete, not proven absence |
| cache retention contracts | Hook target appears several times with different context keys, custom/unknown hooks, opaque value, overrides and scheduler cron | Equal current navigation locations and ordered merge behavior; exact new diagnostic evidence; no raw hooks text retained; unresolved precedence not guessed |
| cache retention contracts | Patch registration duplicates across phases, suffixes, inline syntax, comments, live buffer edits, scaffold | Shared grammar preserves identity/order/spans; exact authorized raw text used only for guarded scaffold; no text in index; no candidate persistence |
| cache retention contracts | MCP reference search across LARGE and v15 real corpus, repeat with/without field filter and pagination | Existing normalized result set, ordering, total count/paging preserved; use compact references when proof available; no per-path full-analysis accumulation; ambiguous cases bounded scans |
| cache retention contracts | Field usage query with both indexed call and non-indexed textual/controller matches | Preserve existing reference matches; no falsely complete result if projection cannot cover scan; full analysis released after each required source |
| cache retention contracts | New/changed file with same stat size/mtime; parser/registry change; denied path | Exact digest detects changed content; scoped invalidation; no unauthorized read/result; reuse syntax only with proof |
| cache retention contracts | Change function body while exported signature unchanged; unrelated app consumers | Revalidate source itself; only proven dependent consumers, no unrelated reparses for targeted case |
| cache retention contracts | Missing DocType/field/export resolved by new contribution; delete/rename and changed child schema | Prior negative observations recover; correct old/new graph edges and diagnostics; deleted source publication cleared |
| cache retention contracts | Open buffer, edits, save, close, unsaved invalid JSON and delayed work | Correct live/disk lifecycle, no old data labeled current, no persisted live source, release obsolete prepared objects |
| cache retention contracts | Large cold index and warm unchanged index with staged metadata, concurrent store mutation and interrupted read | Bounded encoded/decoded batches; coherent persistence and invalidation epoch/revision; no mixed partitions; no stale deletion census |
| cache retention contracts | LARGE startup with populated diagnostic slots | No eager hydration of all slots or full reusable result dictionaries; lazy verification, required warm eligible hits and publication parity |
| cache retention contracts | Slot eviction, cache disabled by I/O error, oversized record, full disk | Fresh current results with typed cache issue; no metadata eviction or stale reuse; exact aggregate rollback |
| cache retention contracts | Reverse edge limit/unknown graph, journal gaps and dirty partition | Explicit incomplete status/withheld findings where proof unavailable; bounded reconciliation; no silent edge loss or false safety |
| cache retention contracts | Site/app/policy changes, trust revocation, shutdown, repeated editor activity | Correct scoped invalidation; release unauthorized/obsolete cached data; no retained post-close analysis except actual active bounded capture; old worker cannot publish |
| cache retention contracts | Clear diagnostic cache with an in-flight write, another store and existing open documents | Generation/transaction proof rejects stale resurrection; slot count/bytes exact; index and user data intact; no loss of active proof |
| cache retention contracts | Rebuild command with open unsaved buffer, cancellation and DB busy | Existing command path reused; fresh epoch, live overlay preserved, old jobs rejected, honest failure/partial status; no source/site DB deletion |
| cache retention contracts | Index statistics before/after slot write/clear/rebuild; unavailable RSS metric | Exact captured counts/encoded bytes/physical sizes; unknown metric explicit; no raw source or sensitive path disclosure |
| cache retention contracts | Candidate fix that changes shared contribution, unvalidated consumer and over-budget closure | Same validation and cache contracts/quick-action architecture prospective rules and 64-source/8 MiB bound; no executable action without full proof; no disk/cache mutation |
| cache retention contracts | 1,000 edit/close/restart cycles and repeated MCP searches | performance and packaging contracts settled RSS growth and retention limits satisfied; no unbounded maps, stale worker/action/source objects or snapshots |
| cache retention contracts | Compare baseline and compact implementation on identical SMALL/LARGE plus real Frappe/ERPNext v15 inputs | Same authorized inventory, scope and semantic results; report per-kind bytes, db+WAL+SHM, actual memory and latency, no selective omission of partial/failing cases |

## Measuring memory and latency

Use the [target ceilings](#target-ceilings---not-measurements) for both cold and warm workloads, including latency, pending work, memory, disk and persisted-hit requirements. A record that was reparsed is not a warm cache hit.

Collect on the same owner Docker environment, exact source and authorized scope:

- Baseline existing source (actual behavior, not an assumed full raw text store), then approved lean semantic index + lazy disk diagnostic slots. Record cold and warm runs, exact corpus hashes, process tree and build identities. Separate baseline from revised diagnostics rule outputs when semantics differ; use a same-contract candidate comparison for retention experiments.
- Per-kind row count, encoded semantic payload bytes and diagnostic bytes; actual DB/WAL/SHM settled and peak; source reads/bytes and parse counts per phase; memory of engine, workers and extension host; current vs reusable record counts; live and cold prepared-cache entries and retained source volumes; current reverse edges and old snapshot lifetime; MCP reference-search result count/paging and p95 latency.
- Preserve completeness and exact semantic output gates; no claims of speed from skipping scans or lowering coverage. Keep original accepted performance and packaging contracts hit-rate constraints for the persisted profile. Replacing durable slots with memory-only results would require separate mode contract and measured release thresholds; do not implement it as part of this change.

These are acceptance targets, not measurements. Verify retained memory, storage, latency and coverage in the actual environment.


## SQLite regression tests

Preserve original semantic acceptance IDs and independent expected results. Replace historical representation assertions (full Python tree, COW bucket identity, nested all-app DTO) only with exact lookup, ordering, coherent transaction, no-reparse and absence-of-resident-index assertions. Test current policy/evidence independently of storage. The [SQLite qualification](../verification-and-release.md#sqlite-query-and-residency-qualification) describes required fixtures and measured evidence; no runtime pass is implied.

# Verifying and releasing the extension

**In this guide**

- [Scope and navigation](#scope-and-navigation)
- [Verification flow and release independence](#verification-flow-and-release-independence)
- [What tests must prove](#what-tests-must-prove)
- [Runtime, transport and concurrency evidence](#runtime-transport-and-concurrency-evidence)
- [Mandatory release checks](#mandatory-release-checks)
- [Additional release evidence](#additional-release-evidence)
- [Performance and native qualification](#performance-and-native-qualification)
- [Release evidence and documentation](#release-evidence-and-documentation)
- [SQLite query and residency qualification](#sqlite-query-and-residency-qualification)


## Scope and navigation

Use the [diagnostic testing reference](diagnostics/testing.md) for detector, provider, runtime and upstream parity cases; the [architecture](architecture.md), [protocols](protocols.md), [security](security.md) and [source index](source-index.md) guides define shared contracts. Domain guides contain feature-specific examples. The [developer environment](environment.md) describes the isolated verification setup; the [release procedure](release-procedure.md) covers immutable artifact promotion.

Verification requires independent expected results, exact source and environment identities, actual test outputs and installed-host evidence. An equal result from two incorrect adapters does not establish parity. Every claimed platform, framework version and runtime capability requires evidence; do not equate case counts with passing tests.

## Verification flow and release independence

```mermaid
flowchart TD
    Source[Exact source and dependency pins] --> Foundation[Parser, registry, source identity and storage verification]
    Foundation --> Rules[Detector, policy and action tests]
    Rules --> Prospective[Prospective validation and guarded edit checks]
    Prospective --> Transports[LSP and MCP parity and actual host checks]
    Transports --> Diagnostics[Independent diagnostics release gates]
    Diagnostics --> Package[Verified native VSIX and documentation]
    Package --> Decision{Release authorization}
    Decision -->|Approved| Publish[Promote exact immutable artifact]
    Decision -->|Missing evidence| Hold[Hold release]
    Diagnostics --> Later[Separate feature and integrated product qualification]
```

Checkout and feasibility preflight is read-only. Preserve atomic storage cutover before rule implementation, and prove prospective validation after rule implementation and before quick-action integration. Diagnostics release qualification is the first independent verification milestone, not permission to publish; headless CI and later feature delivery are not prerequisites merely because they share the extension. Applicable unresolved gates still block the corresponding release scope.

Final product verification is verification-only; remediation returns to the owning implementation area with authorization.

## What tests must prove

Use independent expected results and the actual test inventory. The diagnostic and domain references describe the relevant behavior and fixtures.

For every branch case: assert selected domain/path/role/version policy and selected BranchRef; compare full result status, exact canonical finding count and surviving BranchRefs, default/effective severity, exact primary/subject/discriminator and suppression spans, related locations and typed reason/fields; ensure absent/unknown and negative dependencies distinct; compare branch coverage, raw/surviving counts, and sanitized issues. A negative case asserts the selected branch does not match; independent canonical findings may be expected.

A partial case cannot pass merely because result is empty. Use exact half-open code-point offsets independently calculated from original fixture text by explicit unique markers/expected substrings; strip markers before parsing; never derive expected ranges from detector output. For duplicate lexemes specify occurrence index. Transport expected UTF-16 offsets independently compute by counting UTF-16 code units on original text; do not re-use production converter to calculate expected result. Include astral/CRLF/escape cases where previously required.

Test the real shared parsers and ValidationService at least once for each recipe/domain; pure rule tests may inject closed typed facts to isolate complex logic but cannot certify parser or integration behavior.

No synthetic RawMatch-only test satisfies an actual detector obligation. For overlapping branches execute native-only, upstream-only, both and neither where applicable; check suppression each direction and independent diagnoses.

Use existing diagnostic configuration selection fixtures; mandatory syntax cannot be disabled, downgraded or suppressed. Rule failure/unsupported grammar must show explicit incomplete/failed coverage. For action case, assert exact ActionId, surviving EvidenceRef, closed choice schema, typed reason, risk, exact edits + expected text, plan digest/currentness, rejection/no writes, prospective neutral validation and postconditions; full host behavior separately. Assertions for blocked host are distinct from actual supported tests.

Parameterize only approved branch examples and predicate alternatives; do not add exhaustive Cartesian product. Existing named test requirements remain authoritative even when one physical function covers multiple IDs.

## Runtime, transport and concurrency evidence

Use real independent oracle inputs, pinned exact source fixture revisions and separate expected ranges. Semgrep is a test oracle only, never an extension runtime dependency. Runtime parity groups bind framework version, execution path, exact expected result and certificate state. A denial-path test cannot qualify an unsupported capability. Test real LSP process stdio and MCP stdio/HTTP with independent sessions; actual encoded byte counts, identity, cancellation, restart, worker exit and cleanup are evidence.

Do not extend validation cancellation semantics to existing non-validation MCP tools. SQLite guarded writes, ABA and exact same-size edits must be exercised with real database and source versions.

Preserve 24 cache retention cases and deeper consumer-equivalence obligations, no guessed field removal or speculative memory saving. See [validation](diagnostics/validation.md) and [protocols](protocols.md) for exact currentness proof.

Installed-host verification includes actual `TextEditor.edit` success, a deterministic receiving-model race, reopen/ABA, no unversioned fallback, creation/multi-target/config guard capability, policy save/watch acknowledgement, structured argv and changed intent, cancellation and replay, lifecycle settings, shared scaffold insertion and the supported platform matrix. Instrument the actual receiving main-thread boundary for the deterministic race; a mock or sleep-based race is not proof.

Missing native guard or instrumentation is BLOCKED and capability false; retain Scaffold Missing Patch File and other unresolved requirements. Never substitute raw file writes, unconditional settings update, sequential subset edits or terminal shell text.

```mermaid
sequenceDiagram
    participant T as Independent test driver
    participant H as Actual extension host
    participant M as Receiving editor model
    participant E as Shared validation engine
    T->>H: Request exact source-bound action
    H->>E: Resolve plan against captured revision
    E-->>H: Guarded plan or refusal
    H->>M: Submit versioned editor edit
    Note over H,M: Deterministic pause at actual receiving boundary
    T->>M: Mutate same model through independent host path
    M-->>H: Reject stale version, no old edit
    H-->>T: Record actual receipt and unchanged-by-old-edit text
    Note over T,M: No workspace.applyEdit or raw-file fallback
```

## Mandatory release checks

| Release check | Required evidence |
|---|---|
| Independent case inventory | Exactly 1,011 distinct diagnostic case families in the primary verification inventory, plus inherited suites and separately tracked integration obligations; exclude deferred configuration verification. |
| Registry and selector completeness | 89 diagnostic rules, 103 branches (5 mandatory `FR-SYS-001` + 98 ordinary), 50 unique `upstream_selectors` mapped 1:1 to upstream `frappe-semgrep-rules`; no aliases or placeholders. |
| Native detector assertions | Each rule case asserts actual native results, exact ranges, coverage and suppression. |
| Upstream parity | Record the original 166 annotated parameters and one TODO reference, missing fixtures and authorized parity differences. |
| Quick-action eligibility and rejection | All 56 action identities have positive and rejection assertions; preserve the 13 original action requirements and independent host-effect verification. |
| Runtime capability certificates | All 14 pinned runtime groups retain exact certificate states; no unverified executable actions. |
| Installed VS Code host effects | Actual editor model version, instance identity and ABA protection; no fallback; resource, configuration and multi-file capability remain unavailable unless proven. |
| Transport and concurrency | Actual transport cancellation, session isolation, exact response bytes, worker accounting and restart. |
| Regression coverage | Preserve baseline and updated regression coverage and existing functionality. |
| Performance and native packaging | Exact release artifact and environment pins, scale and native packaging verification; operation counts alone do not prove performance. |
| Complete release evidence | Signed-off evidence with exact source and dependency lock hashes; no unexplained failures, skips or unauthorized capability gaps. |

**Automated Extension Host & Multi-Platform Packaging:**
- **Real VS Code Extension Host E2E (`python -m nox -s e2e` / `python -m nox -s e2e_docker`):** Configured via [`tsconfig.e2e.json`](../tsconfig.e2e.json), [`typescript/test/e2e/runTest.ts`](../typescript/test/e2e/runTest.ts), and [`.devcontainer/docker-compose.yml`](../.devcontainer/docker-compose.yml) using `@vscode/test-electron` + Mocha. Supports both debuggable dev mode (default locally + `Debug E2E Tests (Extension Host)` F5 launch config) and packaged `.vsix` mode (`--packaged` / `FRAPPE_E2E_VSIX`, installing the verified `.vsix` via VS Code CLI and running strictly against the unpacked archive). Both [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) and [`.github/workflows/release.yml`](../.github/workflows/release.yml) run `python -m nox -s e2e_docker -- --packaged` inside the `.devcontainer` Frappe Bench container (real Frappe, MariaDB 11.8, Redis, `bench` CLI, and `bench serve`) across 10 feature-based suites (`lifecycle`, `editor`, `diagnostics`, `storage`, `explorer`, `bench`, `testing`, `workbench`, `ai`) verifying real packaged VSIX activation, registration of all 58 contributed commands, live LSP language intelligence/diagnostics/quick fixes/cache watcher, Explorer & DocType Inspector, real `bench run-tests` & `bench clear-cache`, `.frappenb` notebooks & real MariaDB/HTTP Live-Site Workbench, authenticated Streamable HTTP + stdio MCP server, and headless CI validation.
- **6-Target Platform VSIX Matrix:** [`.github/workflows/release.yml`](../.github/workflows/release.yml) builds, stages `cp311`–`cp314` + `cp310-abi3` native Tree-sitter wheels, and verifies all 6 platform VSIX targets (`linux-x64`, `linux-arm64`, `darwin-arm64`, `darwin-x64`, `win32-x64`, `win32-arm64`) with `build/verify_package.py --vsix`.

For every check, retain machine-readable raw output and the mapping from test case or parameter to actual result, command, elapsed time, environment pins, package and source hashes, discrepancy and any owner-authorized change. Missing evidence or unauthorized scope changes block release. Reconcile typed evidence and reason fields, branch-case semantics, independent scaffold capability, and source compatibility and cache-retention obligations against the controlling requirements.

## Additional release evidence

| Required criterion | Evidence |
|---|---|
| Missing or changed image, Python minor, Node/npm, actual host/framework/toolchain or wheel/lock hash blocks the affected qualification cell. Six candidate targets × four ABI cells; one grammar per target; no moving downloads or fallback. | Exact support matrix, owner scope, raw wheel and native-import receipts. |
| Two clean isolated stages have equal canonical entry hashes; record raw VSIX hashes separately. Verify actual archive and installed paths; one native target, runtime resources, licenses and skills; exclude tests, planning, cache, secrets and other wheels. | Actual ZIP entries, checksums, sizes and source maps. No unadmitted path. |
| Test the exact installed VSIX on VS Code 1.109.0 and an additional pinned version per claimed topology. Verify real Python origin, native ABI, remote server target and startup. Unsupported cells remain blocked or are explicitly excluded by the owner. | Host and runtime certificates; headless CLI smoke test only if that feature is claimed. |
| Exercise all ten applicable resource workloads and ten cross-feature verification routes; prove semantic correctness before performance, observe exact resource and packaging limits, and do not claim improvement from operation counts. | Raw samples, eligibility and coverage, RSS, disk, worker and transport receipts; evidence specific to the release scope. |
| Verify all applicable documentation topic and destination mappings: source/test/build anchors, commands, settings and tool schemas, successful and negative examples, links and diagrams, dark/light/high contrast, secrets and stale roadmap references. Do not claim an unqualified method inventory or native builder. | Exact documentation destinations and existing feature, diagnostic, action and exclusion requirements. |
| The independent diagnostics release retains its diagnostic documentation, verification, packaging, compatibility and cache-retention gates. Headless CI and later features are not prerequisites merely because they share the extension. Applicable unresolved blockers prevent release. | Diagnostic integration evidence, exact qualification records and owner release-scope decision. Publish documentation only for verified scope. |
| CI never publishes. Match exact tag, package version, channel, verified artifact hash and owner authorization; no fresh rebuild. Missing or failing required cells block release. | Immutable artifact manifest, exact VSIX and separate owner release authorization. |
| Each claimed scope record includes exact source, fixture, command, pins, environment/lock/artifact hashes, actual exit or outcome, raw evidence locator, independent expected result and reviewer disposition: PASS, FAIL, BLOCKED or unexecuted. A not-applicable reason requires authorization. | Complete release evidence and reproducible build evidence; exact canonical identities, no double-counting allocations or reference rows. |

## Performance and native qualification

Use the [performance corpora, operation counts and target ceilings](diagnostics/testing.md#performance-and-large-repositories) and [shared resource limits](architecture.md#resource-contracts-and-qualification). Measure the same authorized SMALL/LARGE and pinned real Frappe/ERPNext corpora against an independent semantic oracle and the exact baseline. Record raw per-run latency and percentiles, memory and disk usage, actual operation counts, and exact installed artifacts.

Do not return partial coverage merely to meet a target. The additional SQLite-specific query and residency tests below apply; no performance claim follows from reducing operation counts alone.

## Release evidence and documentation

Before publication, check all documentation against the installed build: actual command, configuration and tool schemas, successful and negative examples, stable anchors, internal links, diagrams, accessibility and supported capabilities. Remove secrets and stale roadmap claims. Unavailable framework evidence, native-host proof, supported-method inventory or original mockups must not be represented as verified functionality.

```mermaid
flowchart LR
  A[Exact source, lock and environment pins] --> B[Existing verification and parity contracts/performance and packaging contracts and applicable feature tests]
  B --> C[Independent native and installed host proof]
  C --> D[Cross-feature and DOC-01 evidence]
  D --> E{Required gates and exact release scope pass?}
  E -->|No| F[FAIL or BLOCKED; retain evidence]
  E -->|Yes| G[Exact verified artifact and owner authorization]
  G --> H[Existing guarded release workflow]
```

Use [publication](release-procedure.md) for exact target support, artifact allowlist, reproducibility and independent approval. No automatic release.

## SQLite query and residency qualification

Require independent fixture oracles and installed-host parity for current source, scope, exact spans, ordering, negative/unknown lookups, navigation, diagnostics and actions. Compare unchanged parsing, file creation/deletion/rename, directory prefix collision, same-stat replacement, wrapper/import changes, active overlay tombstones, save races, reader/writer barriers, stale page rejection, reverse observations, crash rollback, WAL pressure, cross-process ownership and host/webview paging. Verify that no full-workspace resident object graph is retained, including equivalent renamed containers and TypeScript/renderer mirrors.

Preserve native complete-result semantics and qualify resource use separately from reusable index retention.

Measure fixed active workload at 1k/10k/100k files, cold/warm, after close and ten-minute idle. Record SQL query plans and rows visited, read/parse counts, RSS/PSS, retained semantic heap/object counts, database/WAL/SHM/temp bytes, workers/leases, and exact environment/source/fixture digests. Single-file update, symbol lookup and reverse hits must not scan unrelated inventory; allow actual high-fanout work proportional to matches.

Additional proposed settled retained non-native semantic heap growth target: at most 16 MiB from 10k to 100k with fixed active workload, plus direct absence-of-resident-index proof.

Keep all inherited timing and disk ceilings; no relaxation to pass. Test source/history migration branches and native installed registration; unknown evidence is BLOCKED or NOT RUN, never PASS. Actual original supported-method inventory remains unavailable; no completeness claim. Original UI rendered assets are unavailable; existing wireframes are contract reconstructions, not pixel-identical originals.

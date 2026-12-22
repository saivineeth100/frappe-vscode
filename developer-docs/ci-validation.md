# Headless CI validation — developer reference

[User guide](../docs/ci-validation.md) · [Protocols](protocols.md) · [Verification](verification-and-release.md)

The headless adapter is `python/validate_ci.py`. Its focused tests are in `python/tests/test_ci_validation.py`. It reuses the engine, validation service and diagnostic registry. It does not introduce a second scanner, rules, profiles, cache, privileged tool or effect path.

## Invocation and outcome

Run `python validate_ci.py --workspace /fixture/A --settings /fixture/config.json` with the supported installed interpreter and explicit settings. It uses the same policy, scope and version inputs as standalone LSP/MCP. No inferred site, host, config fallback, arbitrary Python execution or network/site operations. Root and settings acquired only inside explicit trusted authorization; enforce existing byte gates, deny symlink/TOCTOU escape, use a coherent SQLite read capture and the shared validation service and rule runner.

Use current source-ready scope; metadata-only is not complete. No alternate engine or diagnostic persistence writes from CI: validation and cache contracts/cache retention reserve diagnostic result persistence for eligible accepted LSP disk results. Any index/cache lifecycle remains in existing Engine and index storage with isolated test-owned store, no user-cache cleanup. Verify the flags on the installed target. `--help` alone no engine, exit 0; invalid flags/settings exit 2.

No SARIF until separate format/exit/fixture qualification; no runtime dependency install.

Use one UTF-8 NDJSON stream (stdout machine records only, stderr fixed sanitized operational messages). Logical record shape (not change to the LSP/MCP wire format): start `{type:"start",schema_version:1,scope_digest,registry_digest,policy_digest}`; source `{type:"source",sequence,relative_path,result}` (result is MCP-compatible authorized typed projection with code-point ranges and existing canonical evidence; no raw source/config, protected paths, auth tokens or arbitrary dependency graph); terminal `{type:"terminal",status,eligible,completed,partial,failed,not_applicable,cancelled,stale,surviving_findings,omitted_records,exit_code}`. Status is run-level validation and cache contracts outcome, not diagnosis severity.

Normalize relative paths against canonical root without collapsing distinct case-sensitive names or remote identities. Use captured deterministic index order, diagnostic rule contracts finding ordering; no sort/materialize entire workspace. Run-specific generations/digests kept as provenance, normalized parity compares same captured revision and policy.

No additional LSP or MCP wire fields are required. Use the 64 KiB bounded per-source projection (MCP text budget, not a new service limit); stream one record at a time with bounded working set, don't split UTF-8 or evidence, expose omissions and fail completion certification when required evidence omitted. Record and envelope overhead explicitly measured; no new aggregate source/output cap. External consumer writes approved CI artifact only, no auto-upload.

Actual CI consumer output bounds/backpressure to be qualified, no memory claim from streaming design. A protected failed request has no source path; no secret in start/terminal/diagnostic field projection.

Reject malformed or inconsistent stream, missing terminal, wrong count, noncurrent capture or nonmatching exit independently of process status. For accepted scope, terminal appears once after all workers drain; abrupt termination may leave no terminal and is non-success. Count categories disjoint by accepted terminal source outcome; excluded/nonapplicable separate from eligible scan; denied/unavailable required scope explicitly incomplete.

Exit codes: 0 = complete with >=1 eligible, all complete, zero findings and no required omissions; 1 = same completeness with surviving finding(s) of any severity (no new default severity policy); 2 = invalid/incomplete/unsupported/stale/failed, no eligible scope, unknown or missing evidence; 130 = cooperatively handled operator interruption if platform permits. An interrupted stream with any other process code still fails external gate.

No silent partial success; no waiver of qualified exit semantics. Verify exit semantics on each supported installed target.

## Shared capture and parity

```mermaid
flowchart TD
  I[Explicit CI argv and settings] --> G[Authorized scope and capability]
  G --> Engine_and_index_storage[Engine and index storage current bounded index capture]
  Engine_and_index_storage --> Validation_service[Validation service unchanged validation service]
  Validation_service --> Diagnostic_registry_and_runner[Diagnostic registry and runner canonical rule policy and runner]
  Diagnostic_registry_and_runner --> Validation_service
  Validation_service --> V[Currentness and complete coverage gate]
  V --> O[CI adapter bounded stream and terminal evidence]
  L[LSP adapter] --> Validation_service
  M[MCP validation adapter] --> Validation_service
  O --> E[External independent CI consumer]
```

Compare CI to saved-file LSP and MCP file route on same pinned source/config/registry/scope, not unsaved live editor results. Preserve the exact LSP/MCP UTF-16 vs Unicode mappings and transport caps. Independent independent test oracle is normative, equality of two wrong projections is insufficient. Compare neutral complete result, or exact expected bounded projection plus omitted counts when transport truncates.

Do not normalize away suppression, range, unknown, discriminator, branch, version, policy or provenance differences. The shared worker, capture lease, disk, source-scope, fairness, scanning, cache and shutdown limits apply; no new concurrency/persistence, no arbitrary timeout or release of active slot before exit. The final currentness check follows the validation and cache lifecycle, no stale results certified.

Use the shared verification, performance, packaging and diagnostic integration contracts; Headless CI validation qualification is not prerequisite for independent first diagnostic release.

## Verification examples
### Required command arguments

**Input:** Invoke reserved python/validate_ci.py with --workspace /fixture/A --settings /fixture/config.json; repeat omitting either, unknown --site-default, duplicate --workspace, malformed settings file.

**Expected:** Only complete explicit input accepted; invalid invocation gives fixed sanitized stderr/structured failed terminal where output initialized, exit 2; no implicit cwd, site or previous settings fallback. --help alone exits 0 without starting engine.

**Independent witness:** Spy on composition and file acquisition, exact argv, exit and stdout/stderr; assert zero engine calls for rejected arguments.

### Diagnostic policy parity

**Input:** pinned fixture with same accepted diagnostic configuration/LSP and MCP integration contracts settings and source-ready metadata; independently vary app severity and enabled/disabled participation.

**Expected:** Exact effective policy, default severities, mandatory syntax and participation as shared service; no CI-specific defaults.

**Independent witness:** Compare authoritative diagnostic configuration/independent test oracle and neutral result; record raw config digest and normalized policy.

### Invalid policy and mandatory syntax

**Input:** Use malformed JSON, invalid diagnostic configuration rule override, and eligible syntax-error source under invalid policy separately.

**Expected:** Parse/shape errors fail closed; invalid accepted policy gives explicit unavailable ordinary coverage, mandatory syntax only per existing contract; never clean.

**Independent witness:** diagnostic configuration mandatory syntax fixture, exact issues/coverage; no last-good fallback.

### A complete clean scan

**Input:** Independently certified positive clean source set with at least one eligible file, no surviving findings, complete source-ready coverage.

**Expected:** Terminal complete, zero surviving findings, exit 0; no skipped unknown files.

**Independent witness:** Expected manifest of source identities and coverage; actual terminal and process exit.

### Findings and suppression exit codes

**Input:** Run pinned positive rule fixtures with one surviving warning and one surviving error independently; repeat with all applicable findings suppressed using exact diagnostic configuration fixture.

**Expected:** Exit 1 for complete scan with any surviving finding; fully suppressed complete clean exits 0; severity unchanged, no new profile or threshold.

**Independent witness:** known rule/evidence and suppression identities; independent suppression oracle.

### Compare diagnostic evidence across transports

**Input:** Use selected rule/branch fixtures including multi-evidence, duplicate discriminator, related path, suppression span and syntax branch. Run same disk bytes/policy/site/registry through CI, saved LSP and MCP file route.

**Expected:** Exact diagnostic rule contracts neutral rule/branch/evidence, counts, coverage, severity, discriminator, related locations and suppression after normalization. LSP and MCP integration contracts bounded omission is not semantic difference; compare neutral evidence or exact returned prefix plus counts.

**Independent witness:** expected native rule result, raw host/LSP/MCP receipts, independent source maps; compare LSP and MCP integration contracts transport separately.

### Unicode and embedded source ranges

**Input:** Use same Unicode fixture with supplementary scalar, CRLF, embedded JSON escaped expression and approved zero-width syntax span; path with space and non-ASCII.

**Expected:** Canonical half-open code-point ranges in CI; LSP UTF-16 conversion using actual source; no split scalar, lost equal endpoints, case-fold or invented range.

**Independent witness:** Independent raw bytes, index positions and diagnostic publication and events/settings mcp and lifecycle coordinate oracle.

### Unsupported framework versions

**Input:** Replace qualified version evidence with missing or unsupported Frappe/ERPNext/Bench/interpreter version while keeping source.

**Expected:** No unqualified registry or fallback parser; explicit unknown/failed or partial as underlying service permits; exit 2, no clean.

**Independent witness:** Capability receipts, performance and packaging contracts bootstrap and registry proof; no runtime dependency install.

### Source index not ready

**Input:** Hold source indexing at metadata-only barrier; include cross-file reference whose target not yet indexed.

**Expected:** Incomplete scan terminal partial/failed, exit 2; no missing-symbol conclusion from unavailable coverage and no empty success.

**Independent witness:** Deterministic barrier, exact coverage and target source manifest.

### Empty and excluded workspaces

**Input:** A: empty authorized fixture. B: all classified sources not_applicable due to explicit participation. C: known eligible source with complete clean result.

**Expected:** A/B report zero eligible explicitly; exit 2 rather than vacuous clean; C exit 0. Enumerate exclusions without exposing denied paths.

**Independent witness:** Independent enumeration and diagnostic configuration participation fixtures.

### Workspace and symlink authorization

**Input:** Same root via symlink alias; sibling root /fixture/B, symlink escape, ../private, different remote identity, changed symlink after check.

**Expected:** Canonical authorized aliases deduplicate; reject scope escape before content access; recheck at capture, no absolute protected path in output; exit 2 for denied required coverage.

**Independent witness:** Filesystem access spies, canonical root and raw revision receipts.

### Redact secrets

**Input:** Fixture contains synthetic secret CI_ONLY_SECRET in settings, file contents, denied related location and raised dependency exception.

**Expected:** Only allowed typed evidence/sanitized output; no source bodies, config raw, protected paths, token or traceback on stdout/stderr. If required evidence cannot safely serialize, explicit incomplete/failure not silent omission.

**Independent witness:** Byte search all stdout/stderr/diagnostic artifacts; verify read authorization and no external network calls.

### Never execute application source

**Input:** Authorized fixture hooks.py and module contain sentinel top-level file-write/network code, shell metacharacter path and malicious config string.

**Expected:** Static parse only; zero import/eval/Bench/site calls, no shell interpolation or effect authority; invalid settings rejected.

**Independent witness:** Sentinel file absent, process/network audit and filesystem baseline; test isolated fixture only.

### Unavailable native grammar

**Input:** Installed target with corrupted grammar or unavailable pinned dependency; vary mismatched ABI separately.

**Expected:** Typed capability failure, exit 2, no scanner/runtime install/unqualified parser, unrelated qualified domains not misclassified.

**Independent witness:** – receipts and actual child process exit.

### Source and policy changes during a scan

**Input:** During captured scan replace a file with same length and mtime but different digest; also change app policy or registry epoch before final acceptance.

**Expected:** Stale captured result never emitted as current complete; explicit stale/partial terminal exit 2; new invocation independently captures new state.

**Independent witness:** Barrier before acceptance; compare actual digests and changed dependency observations.

### Cooperative cancellation

**Input:** Interrupt before admission, during 64-source partition, during native parse and immediately before terminal commit.

**Expected:** Stop new admission; cooperative cancellation, actual worker accounted until exit; cancelled exit 130 when handler completes, otherwise missing valid terminal non-success. No false successful final record.

**Independent witness:** Signal and actual PID/worker lifecycle, New request CPU fairness/Shutdown and cleanup/validation and cache contracts raw timing; no force-kill unowned process.

### Broken output and abrupt termination

**Input:** Consumer closes pipe during file output, then run with disk full or serialization failure; repeat abrupt process kill before terminal.

**Expected:** Incomplete stream cannot certify success; no rerun, no swallowed exception, cleanup owned cursor/workers; consumer rejects missing terminal regardless exit.

**Independent witness:** Independent output parser and process receipt, FD and worker counts.

### NDJSON framing and ordering

**Input:** Three independently qualified source results emitted in captured deterministic order with Unicode and line breaks in message; logs generated on stderr.

**Expected:** One JSON object per line, exact UTF-8 escaped strings, monotonic sequence; start then per-source records then one terminal. Stdout contains no banners/progress/tracebacks. Consumer checks counts and exit.

**Independent witness:** Byte-level NDJSON reader, known ordered source list; repeat independent captures ignoring run-specific evidence identifiers.

### Bounded source records

**Input:** Use LSP and MCP integration contracts pathological 65,537-byte record, 127 coverage branches and large Unicode field plus partial issues.

**Expected:** Reuse whole-record projection cap 65,536 bytes for per-source envelope as candidate CI limit; no split fields; explicit returned/omitted counts; if required evidence omitted terminal exit 2 even if neutral analysis complete. No transport cap change.

**Independent witness:** LSP and MCP integration contracts independent serializer tests and measured UTF-8 bytes; count neutral vs projected records.

### Large workspace and warm reuse

**Input:** performance corpora and budgets LARGE exact 100k eligible sources, LIMIT separately, then warm unchanged repeat on reference profile; no all-source result list.

**Expected:** 64-source partitions; existing Per-engine worker admission/Retained host snapshots and leases/Aggregate persistent disk qualification/User data and source scope/New request CPU fairness/Read-only source catalogue scan/Cache byte/object budget qualification/Shutdown and cleanup bounds, performance and packaging contracts metrics and exact eligible counts; no new global source cap or unbounded stdout buffer; same canonical ordered results for unchanged captures.

**Independent witness:** Frozen corpus manifest, raw samples, independent expected findings and operation counts; compare neutral results and output counts.

### SQLite contention and disk pressure

**Input:** isolated cache with SQLITE_BUSY/full disk, incompatible schema and two-store contention; no user cache.

**Expected:** Existing validation and cache contracts/cache retention typed storage issue, no unrelated deletion or fallback to stale data; read-only validation no diagnostic persistence eligibility from CI; complete result only if actual current proof/coverage and evidence remain complete.

**Independent witness:** DB/WAL/SHM before/after, transaction and proof receipts, isolated path, resource limits.

### Installed artifact parity

**Input:** Clean pinned CI image and exact installed target VSIX; run CLI route with explicit settings and same pinned fixture via LSP and MCP.

**Expected:** Actual installed path and parser origin match manifest; exact normalized findings, exit code and evidence; no source checkout fallback. Unsupported matrix cell blocked.

**Independent witness:** performance and packaging contracts installed host/target import receipts, source/lock/VSIX digests, external runner exit and oracle.

### Test-only jobs and release authorization

**Input:** Run qualification workflow with test-only environment and no publish token; attempt wrong tag/artifact digest or unsupported target via release gate fixture.

**Expected:** No publishing in CI; mismatch blocks release; no actual publication and no rebuild on publish route.

**Independent witness:**, workflow test witness and external artifact hashes.

### Unsupported output format

**Input:** Request --format sarif before separate SARIF contract approved/qualified; request unknown formatter.

**Expected:** Reject explicitly, exit 2; only proposed NDJSON route; no unapproved formatter/defaults or SARIF parity claim.

**Independent witness:** CLI help and negative argv tests, no formatter invocation.

### Reject incomplete or inconsistent streams

**Input:** Consumer receives complete terminal with eligible=3 but only 2 source records, wrong digest, repeated terminal, or exit 0 with surviving findings.

**Expected:** Reject artifact as malformed/incomplete; exit code alone insufficient. Verify terminal counts against received records and independent eligible manifest.

**Independent witness:** Synthetic stream mutation fixtures; independent decoder assertions.

### Concurrent CI and MCP requests

**Input:** Run Headless CI validation CI while initialized validation MCP and authenticated sessionless non-validation requests execute; cancel CI only.

**Expected:** CI adapter reuses shared service; no new MCP tool, session rule, effect authority or cancellation of non-validation work; actual CPU cap/reserve and independent ownership respected.

**Independent witness:** LSP and MCP integration contracts/ actual HTTP/stdio receipts and worker counters; compare to unchanged contract.

## Shared source query boundary

Use the same authorized SQLite semantic query ports and captured active-source overlays as other consumers. Do not construct a full workspace index or a per-feature database; preserve existing exact roles, ordering, spans, completeness, permissions and feature-specific limits. Query and UI results are request-local or bounded to actual active ownership. See [source index](source-index.md#sqlite-backed-semantic-index-and-query-lifecycle).

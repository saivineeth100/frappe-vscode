# Testing, debugging and log streaming internals

The native Testing, debugging and logs component owns the runner and stream state. The host protocol client, effect gateway and Bench projection provide shared context and process admission.

[Developer home](README.md) · [User guide](../docs/testing-debugging-and-logs.md)

The native VS Code Testing controller owns test discovery, selected runs and results. The debugger and log streamer share host process ownership and guarded command dispatch. The DocType Inspector delegates its Tests view to the same native test identities. Application debugging is separate from extension language-server debugging; all results retain the captured site, source revision and session identity.

**In this guide**

- [Discovery and source context](#discovery-and-source-context)
- [Exact test execution and result attribution](#exact-test-execution-and-result-attribution)
- [Debugger lifecycle and remote mapping](#debugger-lifecycle-and-remote-mapping)
- [Streaming, retention and correlation](#streaming-retention-and-correlation)
- [Feature behavior](#feature-behavior)
- [Verification approach](#verification-approach)
- [Resource and capability limits](#resource-and-capability-limits)
- [Shared source query boundary](#shared-source-query-boundary)


## Discovery and source context

```mermaid
flowchart TD
    Src[Authorized source and captured revision] --> Static[Static declaration and association facts]
    Static --> Classify{Proven declaration and association?}
    Classify -->|Yes| Tree[Testing debugger and logs native Testing identity and hierarchy]
    Classify -->|Ambiguous or incomplete| Unknown[Unbound or incomplete; no runnable guess]
    Cap[Qualified runner capability] --> Tree
    Explicit[Explicit isolated runner enumeration] --> Gate[Host effect gateway admission]
    Gate --> Enum[Qualified inherited and parameter instance receipts]
    Enum --> Tree
    Editor[Active editor and cursor] --> Resolve[Proven declaration or unique association]
    Resolve -->|Current unique target| Reveal[Reveal relevant ancestors only]
    Resolve -->|Ambiguous or stale| NoReveal[Do not guess or change site]
    Tree --> Reveal
    Tree --> Inspector[Inspector read-only Tests projection]
    Tree --> Native[Native profiles and coverage indication]
    Reveal --> Native
    Note[No import or execution during static discovery] -.-> Static
```

## Exact test execution and result attribution

```mermaid
sequenceDiagram
    actor U as Developer
    participant T as Testing, debugger and logs native controller
    participant G as Host effect gateway effect gateway
    participant R as Qualified runner
    participant S as Testing, debugger and logs status projection
    U->>T: Run selected leaves / exclusions
    T->>T: Resolve exact selector and isolated target
    alt Unsupported exact selection or isolation
        T-->>U: Unavailable, no broader run
    else Qualified
        T->>G: Captured run ID, context, revision and argv
        G->>G: Revalidate authorization and conflict budget
        alt Admitted
            G->>R: Dispatch exact selection
            loop Attributable bounded events
                R-->>S: Run / leaf / site / revision / outcome
                S->>S: Redact, correlate, reject stale or contradictory projection
                S-->>T: Native current result or labelled history
            end
            opt Cancel
                U->>T: Cancel run
                T->>G: Stop admission and request owned termination
                G->>R: Qualified owned-tree stop
            end
            R-->>G: Actual terminal evidence
            G-->>T: Release reconciled ownership
        else Rejected
            G-->>T: No dispatch
        end
    end
    Note over R,S: Group exit alone is not per-leaf success
```

## Debugger lifecycle and remote mapping

```mermaid
flowchart TD
    Select[Explicit web / worker / test target] --> Preview[Preview interpreter, adapter, site, recipe, mapping and transport]
    Preview --> Check{Qualified target, isolation and current authorization?}
    Check -->|No| Deny[Unavailable; no config write or dispatch]
    Check -->|Yes| Choice{Configuration choice}
    Choice -->|Ephemeral where supported| Gate[Host effect gateway launch or attach admission]
    Choice -->|Persistent| Write[Separately confirmed exact guarded config write]
    Write --> Gate
    Gate --> Start[Launching or attaching with private qualified transport]
    Start --> Handshake{Actual target handshake?}
    Handshake -->|Valid current identity| Attached[Attached]
    Handshake -->|Failed or stale| Reconcile[Failure / indeterminate; reconcile owned resources]
    Attached --> Ownership{Owned launch or external attach?}
    Ownership -->|Owned| Stop[Stop verified process tree]
    Ownership -->|External| Detach[Detach without killing]
    Stop --> Terminal[Terminal receipt and resource release]
    Detach --> Terminal
    Reconcile --> Terminal
    Attached --> Mapping[Exact host and qualified longest prefix mapping]
    Mapping -->|Current authorized source| Source[Native source location]
    Mapping -->|Wrong host, escape, stale or ambiguous| Block[No source navigation]
```

## Streaming, retention and correlation

```mermaid
flowchart TD
    Intent[Explicit captured stream] --> Admit[Canonical authorization and Log stream lifetime and output stream limit]
    Admit --> Reader[Single incremental reader and bounded chunks]
    Watch[Coalesced watcher / optional poll] --> Reader
    Reader --> Identity{Same qualified file generation?}
    Identity -->|Yes| Decode[Incremental UTF-8 and record framing]
    Identity -->|Rotation / truncation| Reset[Mark gap and reset cursor / decoder]
    Reset --> Reader
    Decode --> Safe{Qualified safe framing and redaction?}
    Safe -->|No| Omit[Omit unsafe frame; count and gap]
    Safe -->|Yes| Redact[Credential and telemetry retention redact before retention]
    Redact --> Ring[Log stream lifetime and output bounded ring; attributed bytes]
    Ring --> Filter[Native presentation filters]
    Filter --> View[Inert view; verified source links]
    Omit --> View
    Opt[Explicit request or worker correlation opt-in] --> Corr{Exact trusted host / site / epoch / correlation ID?}
    Corr -->|Yes| Meta[Bounded redacted timing and SQL metadata]
    Corr -->|No| Partial[Unknown or partial; no automatic Recorder]
    Meta --> View
    Partial --> View
    Close[Dispose / retire epoch] --> Cleanup[Release watcher timer FD decoder subscriber]
    Cleanup -.-> Reader
```

Persistent process groups process-group limits, Finite subprocess output finite output, Log stream lifetime and output stream limits, Credential and telemetry retention redaction, Host metrics and event history local event limits, Additional metadata/renderer lifecycle qualification measurement and Shutdown and cleanup shutdown remain separate controls. The original / clauses below define the exact applicable limits and witnesses. No UI filter changes authority or byte accounting.

## Feature behavior
### Native test discovery

Reuse Testing, debugger and logs native VS Code Testing controller and existing FrappeTestController/Core paths, Host protocol client generation-bound protocol and Host effect gateway effects.

No second panel, index, independent Inspector runner or dynamic module import for discovery. Candidate discovery identity is canonical host/Bench/root/app/module/file/class/method and declaration provenance; parameter instance ID belongs to qualified runner enumeration, not fabricated from a display label. Static declarations, inherited tests with proven concrete test class and qualified inheritance, known non-tests/helpers and dynamic/unknown cases are distinct.

Keep source revision/overlay, site context and qualified runner capability separate; a test file alone proves no runnable leaf. App/module/DocType hierarchy uses actual source association; missing or ambiguous DocType association remains unbound. Incremental discovery must reconcile deletion, renaming, parse errors, duplicate names and out-of-order generations; never retain stale runnable selections.

Existing observed 250-file per-app discovery cap is not a completeness guarantee; no silent truncation, expose coverage/continuation and qualify native Testing representation; prioritize custom apps without excluding eligible core tests. Native profiles reflect exact qualified capability (Run, Debug via One-Click Debug Configurations (`debugpy`), rerun via Granular Execution), not mere presence of a file.

Discovery never runs tests or imports application code; any actual runtime enumeration requires separate explicit authorized runner action, disposable target and Host effect gateway admission, not auto discovery. Additional semantic query queue Tests reveals the same identities and status; no live acquisition or effect when opened.

Respect workspace trust and path checks, and release observers on disposal. Apply the paged-result limits only to supported new paged views; native Testing must not silently truncate. The shared subprocess-output, metadata, renderer and shutdown limits also apply.

### Reveal tests for the active editor

Reuse Separate Test Panel current native tree and proven source-role navigation. Active editor source identity and cursor range resolve to nearest proven test declaration or uniquely correlated DocType/test file; prefer exact method then class/file; multiple eligible candidates remain ambiguous and offer explicit user selection, not automatic guesses. Reveal only relevant ancestors without stealing editor focus, selecting a different site, triggering runs or expanding unrelated nodes.

Preserve explicit user collapse; automatic reveal does not fight it until explicit reveal or a genuinely new context. No match, untitled, excluded/unsafe paths, parse uncertainty and stale generation cause no reveal; user command can use current authorized result only. Coalesce replaceable editor events; discard late results by context/revision/sequence, detach on close/dispose, no new watcher or polling owner.

Native API reveal/expand feasibility and accessibility require qualification; if host cannot support precise no-focus semantics, explicitly unavailable rather than simulated unsafe UI. Additional semantic query queue Tests uses same reveal mechanism. Existing Host metrics and event history/Additional metadata/renderer lifecycle qualification/New source navigation and CodeLens work/Shutdown and cleanup applicable ownership/cleanup; no new numerical cap or native result truncation.

### Exact test selection and execution

Reuse Testing, debugger and logs controller/run handles and Host effect gateway authorization/process gateway, Resident host analysis sessions site capture and Per-engine worker admission process ownership; One-Click Debug Configurations (`debugpy`) owns debug transport/configuration. An explicit run request captures canonical Bench/root/app/site, runner version and capability, source revision, profile, selection and exclusions, run identity.

Normalize app/module/DocType/class/method/parameter selection to exact qualified selectors and independently enumerated leaf set where known; deduplicate overlapping selection, preserve exclusions; never broaden a subset to whole module or app because runner lacks an exact selector.

If exact selection cannot be expressed using one invocation or a qualified series of disjoint invocations, reject with reason; no generic shell fallback or silent all-tests run. Parameterized or inherited leaves require runner-proven concrete IDs/selectors; unsupported granular level unavailable rather than guessed. App-level selection may legitimately cover actual app tests, but no cross-site mixed request or implicit site switch.

Require disposable test site or independently verified isolation and explicit authorization; production/unknown isolation denied, no automatic enable-test flag, migration or cleanup of user data. Capture qualified command arguments as argv and target; recheck before dispatch.

Do not invent CLI flags, debug/coverage capability or test database guarantees. Run, Debug and rerun failed are native Testing intents; Debug delegates One-Click Debug Configurations (`debugpy`), rerun selects only prior proven failed IDs re-resolved at current source/capability, stale/missing excluded with explicit reason. Skip reasons, failures and coverage come only from actual attributable runner output, no assertion-based coverage or exit-only per-test success. Testing, debugger and logs/Inline Status own correlation.

Bench effects conflicting effects, Persistent process groups four owned groups/host and one test/debug group/site by default, Finite subprocess output caps and redaction, Credential and telemetry retention no durable secrets, Shutdown and cleanup actual child exit before release.

Cancellation stops admission and requests qualified owned-tree termination; not-yet-started leaves not reported passed, ambiguous external effects remain indeterminate until reconciliation. Output loss, unsupported flags, spawn failure, remote loss and partial runs report observed status without retry or hidden execution.

No new runner, duplicate test panel, automatic live profiling, production testing or source changes. and preserved.

### Result attribution

Reuse Granular Execution native run handle and Testing, debugger and logs exact event correlation. Project each item by captured run identity plus qualified leaf identity (including class and parameter instance), selected site/root, source revision and event ordering; no method-name-only matching. Separate queued/started, observed pass/fail/error/skip with reason, canceled/not-run, unknown/incomplete and stale history. Terminal outcome requires attributable evidence; exit code alone or a truncated prefix never marks every selected leaf passed/failed.

Duplicate events idempotent; contradictory terminal observations explicit ambiguous/error, not silently overwritten; out-of-order events buffered only within existing bounded output ownership, unresolved outcome unknown. Rerun creates a new run identity; late previous events cannot replace newer current status, nor may old source spans be applied to changed source.

Preserve proven historical results tied to original snapshot where host supports, do not label them current. No false skip reason or fabricated coverage; coverage only actual runner-supplied qualified data via Granular Execution, distinguish unavailable from zero.

Use native Testing results/inline affordances and Additional semantic query queue Inspector same status projection; redacted bounded output and authorized exact source links, no diagnostic publication changes or duplicate decorators with own result authority. Cancellation, transport loss and session disposal preserve actual proven outcomes while preventing late publication; release process and listeners only on actual ownership reconciliation.

The shared subprocess-output, credential, telemetry, metrics, metadata and lifecycle limits apply. Do not add durable or unbounded per-test history.

### Debug session integration

Reuse Testing, debugger and logs native Testing/debug ownership (`frappe-vscode.debugFrappe`) and Host effect gateway effect admission, with Resident host analysis sessions captured remote host/Bench/site/root/epoch, Per-engine worker admission executable and process ownership and New paged projections exact leaf selection. Application debug configuration is separate from existing language-server debug bootstrap; never alter that bootstrap, discover debugpy by installing it, or use desktop interpreter/path fallback.

Candidate launch intent identifies explicit mode (web, worker, test; active method/patch only where exact existing scope and qualified runner support), authorized interpreter and executable identity, argv/cwd, source revision, site, test leaf selection if relevant, transport and source mapping. Plan/preview is not dispatch; capture and revalidate intent immediately before any configuration write, spawn or attach.

Capability discovery must establish debug adapter, debugpy in selected remote environment, supported target/selector, port/address ownership and mapping; unavailable/ambiguous capability is explicit unavailable. No generic arbitrary Python/Bench execution fallback. Test debug delegates the unchanged selection and exclusions to Testing, debugger and logs/Granular Execution; reveal/open Inspector or config preview does not run. Require qualified isolated development/test site; production or unknown isolation denied.

No automatic migration, install, scheduler activation or worker restart. Existing launch config is preserved; prefer an ephemeral native debug configuration if supported; persistent config change requires separate preview and explicit guarded host write, current revision and authorized path; do not overwrite user entries, silently merge duplicate names or write on cancellation.

Session transitions proposed: preview → admitted → launching/attaching → attached → stopping/detaching → terminal, or failed/indeterminate; attach success requires adapter handshake tied to actual process/target, not spawn/port-open.

Use qualified local/private transport or authorized remote tunnel, no broad network listener or exposed credentials; occupied port is reject/reselect with explicit renewed intent, not kill or attach arbitrary listener. Source mapping uses exact remote/local prefix boundaries, canonical authorization and unique longest qualified mapping; reject traversal, mismatched host, symlink escape, ambiguous or stale mapping; path existence alone cannot authorize navigation.

Persistent process groups managed groups and per-site conflict apply to owned launch; separately qualified attach to user-owned process does not transfer ownership or justify termination. Track actual child tree and tunnel/session handles until exits; detach from external process without killing; stop/cancel only owned verified group, recheck process identity; late handshake after cancel/epoch retirement discarded, never launch again automatically. Remote disconnect after possible effect is indeterminate until independent reconciliation, no PID reuse kill.

Finite subprocess output bounded redacted stream, Credential and telemetry retention secret lifetime and Shutdown and cleanup shutdown; do not infer test success from attachment or exit alone. Native Run/Debug/Stop and source links use real adapter capability, preserve existing config/Testing status; no duplicate UI/runner. All target recipes, debug transport/mapping and adapter lifecycles require pinned version/host qualification.

### Log stream behavior

Reuse Testing, debugger and logs existing `log_streamer` and `log_streamer_core` (exposed via `frappe-vscode.streamBenchLogs`) plus Host effect gateway target/authorization, Resident host analysis sessions session, Per-engine worker admission process ownership, Additional semantic query queue source navigation and New paged projections attributable test event status. Native output/detail projection with selected site/process/worker filter, severity if observed and static-asset noise toggle; preserve raw meaning via sanitized presentation, unknown severity/source remains unknown, filtering does not change cursor or collect other streams.

A stream identity binds host, Bench, selected site or explicitly labelled Bench-wide process, authorized log source, file identity, generation, byte cursor and session epoch. Bench-wide log without proven site tag must not be represented as site-specific; site-filtered stream shows only proven attribution, unknown remains separate if user explicitly selects Bench-wide scope.

Opening an allowed read-only log is explicit; no log modification/rotation, background recording, shell tail fallback, unqualified external source or duplicate log store. Recheck canonical authorization at open/reopen and before resolving links; realpath alone does not establish permission. Log stream lifetime and output: four active streams per host; initial tail/read <=64 KiB, ring <=1 MiB redacted bytes per stream, one watcher plus optional poll timer per stream.

Async incremental read advances by actual bytesRead, coalesces watcher/poll events under one reader per stream, never allocates entire delta. Rotation detected by qualified file identity even when replacement is larger; truncation resets generation/cursor; partial reads, missing/replaced file, copy-truncate uncertainty or lost bytes produce explicit gap/currentness metadata, not fabricated complete history.

Do not combine partial UTF-8 decoder or partial record across file generations; incremental decode valid split codepoints within same generation, invalid/partial at end explicitly incomplete. Initial mid-line tail and oversized/unparseable record handled as incomplete/omitted with byte range; do not treat truncated prefix as structured complete.

Bound intermediate decode/redaction/framing and ring; drain in chunks, mark dropped/skipped byte ranges and lag, pause display without unbounded catch-up, explicit skip-to-tail only authorized captured stream, no silent gap. Redaction before retention/render/history/exception, including split secrets; use qualified structured allowlist, redact sensitive fields and SQL parameters, if safe framing/recognition unavailable omit unsafe record with count; no claim perfect arbitrary regex redaction.

Escape hostile markup/control content, navigation only verified path/range and captured context; shared compact source lookup only subject to cache retention equivalence. Structured Multi-Process Log Stream / retains explicit opt-in per captured request/worker timing/log/SQL metadata, bounded redacted metadata and source link only; recording off/denied/unavailable does not start recorder, no automatic profiling or raw SQL trace viewer, no AI export.

Correlation requires trusted exact context and correlation identity from qualified source; timestamp proximity alone or reused ID across sites/epochs not proof; incomplete/truncated trace marked partial, no fabricated SQL/timing. Native Recorder link via Desk Quick-Open only where qualified, not automatic navigation or duplicate dashboard.

Finite command output and the log-stream ring have separate limits. Never persist secrets; local metrics and event recording remain opt-in and bounded. On disposal, close observers, timers, file handles, decoders and subscribers and revoke the view generation. Old callbacks cannot close a replacement or update the current view. Closing a log view never stops Bench or a user-owned process.

Actual capabilities, log format, identity/rotation, safe framing/redaction, Recorder route, attribution, host mapping and resource measurement require qualification.

## Verification approach

The following examples show inputs and expected outcomes for integration and regression tests. They are illustrative, not executed results.

### Worked verification examples

**Example:** T0: parse two concrete classes A and B in same test_invoice.py with same test_ok name

Expected: Two distinct class-qualified IDs and exact declaration spans; one native controller, no import/execute.

**Example:** T0: malformed Python or unqualified syntax in changed file

Expected: Partial/error coverage; old leaf not advertised as current runnable.

**Example:** Installed VSIX disposable qualified app T0 with pass/fail/skip/inherited cases and runner enumeration

Expected: Independent actual test inventory, exact IDs/source ranges/profile availability; run/cancel through Granular Execution only; no production effects.

**Example:** T0 open test_invoice.py at A.test_ok body

Expected: Resolve exact method and ancestors only; no execute or focus change.

**Example:** File revision changes while reveal in flight; selected declaration removed

Expected: Discard stale reveal and do not navigate removed item.

**Example:** Installed VSIX with T0 qualified editor/tree, switch test, controller, no-test and collapse

Expected: Compare actual native expansion/focus and run-spy zero until explicit action; cancel and close cleanly.

**Example:** T0 selection A.test_ok only, capability M exact method selector

Expected: Expected argv intent contains qualified site and exact method selector; no class/module broadening; actual CLI shape qualification required.

**Example:** T0 run pass/fail/skip then explicit rerun failed only

Expected: Exact failed ID(s) revalidated, skip reason from runner, no pass/skip rerun.

**Example:** Installed VSIX on isolated disposable site; pass/fail/skip/parameter/inherited cases as qualified, run selected subset, cancel then rerun

Expected: Compare actual executed leaf receipt and source/output to independent fixture; no unintended test, no production or unrelated data changes.

**Example:** Tevents run R1 A.test_ok pass, B.test_ok fail, A.test_skip skip(reason)

Expected: Separate exact IDs, outcome and reason; same method name never conflated.

**Example:** Source r1 edited to r2 during R1; line shifts

Expected: No current inline marker at old range; historical result labeled with r1 only.

**Example:** Installed VSIX isolated T0 run pass/fail/skip, cancel and rerun; modify source between runs

Expected: Independent runner receipts map to exact native results and current source; old events never overwrite newer outcomes; no production effects.

**Example:** D0 web intent with qualified interpreter I_A and mapping M_A, preview only

Expected: Exact captured tuple and proposed config; zero spawn, attach, writes or site mutation.

**Example:** M_A maps /srv/alpha/apps/sales/invoice.py to authorized A source; /srv/alpha/apps/sales_evil path variant

Expected: Only boundary-matching authorized path resolves; prefix collision not link.

**Example:** Installed VSIX qualified disposable web/worker/test target variants with explicit debug launch/attach, breakpoint and stop

Expected: Independent process/adapter handshake and breakpoint receipt, exact source/leaf identity, actual owned exits, external process survives; no production effects.

**Example:** L0 streams web-A and worker-A with distinct identities, normalized events e1/e2/e3

Expected: Separate event identities and provenance; filter by selected process without rewriting cursor.

**Example:** L0 explicit skip-to-tail while lagged, then stop and reopen

Expected: Show exact skipped range and new cursor, new stream identity; old callbacks cannot update replacement.

**Example:** Installed VSIX disposable Bench web/worker logs, rotate/truncate, split UTF8, opt-in qualified request correlation and verified source link

Expected: Independent actual file byte ranges/identity, expected redacted output and link, bounded ring/streams, cleanup receipts; no site effects, no raw secrets.

## Resource and capability limits

### New paged projections

The complete supported-method inventory is unavailable. Actual native Testing API, installed Bench CLI selectors, inherited and parameterized runner IDs, isolated site guarantees, event and coverage formats, focus behavior, remote cancellation and resource measurements require qualification.  One-Click Debug Configurations (`debugpy`) and Structured Multi-Process Log Stream remain separate feature contracts; debug and log delivery delegate to existing owner. No runtime imports on static discovery and no run when revealing tests. applies unchanged. 

## Shared source query boundary

Use the same authorized SQLite semantic query ports and captured active-source overlays as other consumers. Do not construct a full workspace index or a per-feature database; preserve existing exact roles, ordering, spans, completeness, permissions and feature-specific limits. Query and UI results are request-local or bounded to actual active ownership. See [source index](source-index.md#sqlite-backed-semantic-index-and-query-lifecycle).


### Byte cursor and decoding examples

A requested 8-byte read returning 3 bytes advances an offset of 100 to 103, not 108. Rotation from file identity A1 to A2 resets the generation and cursor even when A2 is larger. Truncation also resets the generation; uncertain copy-truncate continuity or dropped bytes is marked as a gap.

A split UTF-8 character is decoded across chunks within the same file generation: hex `41e2`, `82`, `ac0a` yields `A€` followed by newline. A partial sequence at rotation is not joined to the new file. Oversized, mid-line or malformed fragments are incomplete/omitted, not complete structured events.
